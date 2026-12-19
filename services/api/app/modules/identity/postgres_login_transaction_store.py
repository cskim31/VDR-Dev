"""PostgreSQL-backed, one-time OIDC transaction store with AEAD secret storage.

The caller owns the async connection pool. Only SHA-256(state), the browser
binding digest, and AES-GCM ciphertext are persisted. ``consume`` is a single
conditional DELETE ... RETURNING so one matching browser can win exactly once;
a mismatched binding leaves the transaction available to its rightful browser.
"""

from __future__ import annotations

import hashlib
import json
import re
import secrets
from collections.abc import Callable, Mapping
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime, timezone
from types import MappingProxyType
from typing import Any, Protocol
from urllib.parse import urlsplit

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .oidc_login_flow import OidcLoginTransaction


_KEY_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
_STATE_ALPHABET = frozenset(
    "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
)
_PRIVATE_AAD_VERSION = b"vdr-oidc-login-transaction-v1\x00"


class OidcTransactionStoreError(RuntimeError):
    """Non-sensitive transaction persistence or decryption failure."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True, slots=True)
class EncryptedTransactionSecrets:
    key_id: str
    aead_nonce: bytes
    ciphertext: bytes


class OidcTransactionSecretProtector:
    """AES-256-GCM envelope for short-lived OIDC nonce and PKCE verifier.

    Keep previous key IDs available for at least the maximum transaction TTL
    after rotation. Key material must be provided by deployment secret
    management; never commit it or place it in the DSN or source tree.
    """

    def __init__(self, *, keys: Mapping[str, bytes], active_key_id: str) -> None:
        copied = dict(keys)
        if not _KEY_ID_PATTERN.fullmatch(active_key_id) or active_key_id not in copied:
            raise ValueError("active transaction key ID is missing or invalid")
        if not copied:
            raise ValueError("at least one transaction encryption key is required")
        for key_id, key in copied.items():
            if not _KEY_ID_PATTERN.fullmatch(key_id):
                raise ValueError("transaction key IDs must be short URL-safe identifiers")
            if not isinstance(key, bytes) or len(key) != 32:
                raise ValueError("each transaction encryption key must contain 32 bytes")

        self._keys = MappingProxyType(copied)
        self._active_key_id = active_key_id

    def encrypt(
        self,
        *,
        nonce: str,
        code_verifier: str,
        associated_data: bytes,
    ) -> EncryptedTransactionSecrets:
        if not nonce or not code_verifier:
            raise ValueError("OIDC transaction secrets must be non-empty")
        payload = json.dumps(
            {"nonce": nonce, "code_verifier": code_verifier},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        aead_nonce = secrets.token_bytes(12)
        ciphertext = AESGCM(self._keys[self._active_key_id]).encrypt(
            aead_nonce,
            payload,
            associated_data,
        )
        return EncryptedTransactionSecrets(
            key_id=self._active_key_id,
            aead_nonce=aead_nonce,
            ciphertext=ciphertext,
        )

    def decrypt(
        self,
        *,
        key_id: str,
        aead_nonce: bytes,
        ciphertext: bytes,
        associated_data: bytes,
    ) -> tuple[str, str]:
        key = self._keys.get(key_id)
        if key is None:
            raise OidcTransactionStoreError("transaction_encryption_key_unavailable")
        try:
            plaintext = AESGCM(key).decrypt(aead_nonce, ciphertext, associated_data)
            payload = json.loads(plaintext)
        except (InvalidTag, UnicodeDecodeError, json.JSONDecodeError) as error:
            raise OidcTransactionStoreError("transaction_secret_integrity_failure") from error
        if (
            not isinstance(payload, dict)
            or not isinstance(payload.get("nonce"), str)
            or not isinstance(payload.get("code_verifier"), str)
            or not payload["nonce"]
            or not payload["code_verifier"]
        ):
            raise OidcTransactionStoreError("transaction_secret_payload_invalid")
        return payload["nonce"], payload["code_verifier"]


class _AsyncCursor(Protocol):
    async def fetchone(self) -> tuple[object, ...] | None:
        ...


class _AsyncConnection(Protocol):
    async def execute(
        self,
        query: str,
        parameters: tuple[object, ...] | None = None,
    ) -> _AsyncCursor:
        ...


_AsyncConnectionFactory = Callable[[], AbstractAsyncContextManager[_AsyncConnection]]


_PRUNE_EXPIRED_SQL = """
WITH expired AS (
    SELECT state_hash
    FROM vdr_oidc_login_transactions
    WHERE expires_at <= CURRENT_TIMESTAMP
    ORDER BY expires_at
    LIMIT 100
    FOR UPDATE SKIP LOCKED
)
DELETE FROM vdr_oidc_login_transactions AS transaction_row
USING expired
WHERE transaction_row.state_hash = expired.state_hash
"""

_INSERT_SQL = """
INSERT INTO vdr_oidc_login_transactions (
    state_hash,
    browser_binding_hash,
    key_id,
    aead_nonce,
    encrypted_secrets,
    redirect_uri,
    issued_at,
    expires_at
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""

_CONSUME_SQL = """
DELETE FROM vdr_oidc_login_transactions
WHERE state_hash = %s
  AND browser_binding_hash = %s
  AND expires_at > CURRENT_TIMESTAMP
RETURNING key_id, aead_nonce, encrypted_secrets, redirect_uri, issued_at, expires_at
"""


class PostgresOidcLoginTransactionStore:
    """Async PostgreSQL adapter implementing the login-flow store contract.

    ``connection_factory`` should yield a transaction-scoped connection from a
    shared pool and commit on successful context exit. ``consume`` does not
    delete a row if its browser-binding digest is wrong or the row has expired.
    """

    def __init__(
        self,
        connection_factory: _AsyncConnectionFactory,
        *,
        secret_protector: OidcTransactionSecretProtector,
    ) -> None:
        self._connection_factory = connection_factory
        self._secret_protector = secret_protector

    async def save(self, transaction: OidcLoginTransaction, *, ttl_seconds: int) -> None:
        _validate_transaction(transaction)
        if not 60 <= ttl_seconds <= 600:
            raise ValueError("OIDC transaction TTL must be between 60 and 600 seconds")
        state_hash = _hash_state(transaction.state)
        binding_hash = _decode_binding_hash(transaction.browser_binding_hash)
        issued_at = _utc(transaction.issued_at)
        expires_at = _utc(transaction.expires_at)
        lifetime = (expires_at - issued_at).total_seconds()
        if (
            not 0 < lifetime <= 600
            or ttl_seconds != int(lifetime)
            or expires_at <= datetime.now(timezone.utc)
        ):
            raise ValueError("OIDC transaction TTL or expiry is invalid")
        associated_data = _associated_data(
            state_hash=state_hash,
            browser_binding_hash=binding_hash,
            redirect_uri=transaction.redirect_uri,
            issued_at=issued_at,
            expires_at=expires_at,
        )
        protected = self._secret_protector.encrypt(
            nonce=transaction.nonce,
            code_verifier=transaction.code_verifier,
            associated_data=associated_data,
        )

        async with self._connection_factory() as connection:
            await connection.execute(_PRUNE_EXPIRED_SQL)
            await connection.execute(
                _INSERT_SQL,
                (
                    state_hash,
                    binding_hash,
                    protected.key_id,
                    protected.aead_nonce,
                    protected.ciphertext,
                    transaction.redirect_uri,
                    issued_at,
                    expires_at,
                ),
            )

    async def consume(
        self,
        state: str,
        *,
        browser_binding_hash: str,
    ) -> OidcLoginTransaction | None:
        try:
            state_hash = _hash_state(state)
            binding_hash = _decode_binding_hash(browser_binding_hash)
        except (UnicodeEncodeError, ValueError):
            return None

        async with self._connection_factory() as connection:
            cursor = await connection.execute(
                _CONSUME_SQL,
                (state_hash, binding_hash),
            )
            row = await cursor.fetchone()

        if row is None:
            return None

        key_id = str(row[0])
        aead_nonce = bytes(row[1])
        ciphertext = bytes(row[2])
        redirect_uri = str(row[3])
        issued_at = _utc(row[4])
        expires_at = _utc(row[5])
        associated_data = _associated_data(
            state_hash=state_hash,
            browser_binding_hash=binding_hash,
            redirect_uri=redirect_uri,
            issued_at=issued_at,
            expires_at=expires_at,
        )
        nonce, code_verifier = self._secret_protector.decrypt(
            key_id=key_id,
            aead_nonce=aead_nonce,
            ciphertext=ciphertext,
            associated_data=associated_data,
        )
        return OidcLoginTransaction(
            state=state,
            nonce=nonce,
            code_verifier=code_verifier,
            browser_binding_hash=browser_binding_hash,
            redirect_uri=redirect_uri,
            issued_at=issued_at,
            expires_at=expires_at,
        )


def _validate_transaction(transaction: OidcLoginTransaction) -> None:
    _hash_state(transaction.state)
    if transaction.state == transaction.nonce or not _valid_opaque_value(transaction.nonce):
        raise ValueError("invalid OIDC transaction nonce")
    if not _valid_opaque_value(transaction.code_verifier):
        raise ValueError("invalid OIDC PKCE verifier")
    _decode_binding_hash(transaction.browser_binding_hash)
    try:
        parsed = urlsplit(transaction.redirect_uri)
        _ = parsed.port
    except (TypeError, ValueError) as error:
        raise ValueError("invalid configured redirect URI") from error
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("invalid configured redirect URI")
    _utc(transaction.issued_at)
    _utc(transaction.expires_at)


def _valid_opaque_value(value: object) -> bool:
    return (
        isinstance(value, str)
        and 43 <= len(value) <= 128
        and all(character in _STATE_ALPHABET for character in value)
    )


def _hash_state(state: str) -> bytes:
    if (
        not isinstance(state, str)
        or not 43 <= len(state) <= 128
        or any(character not in _STATE_ALPHABET for character in state)
    ):
        raise ValueError("invalid OIDC state")
    return hashlib.sha256(state.encode("ascii")).digest()


def _decode_binding_hash(value: str) -> bytes:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("invalid browser-binding digest")
    try:
        decoded = bytes.fromhex(value)
    except ValueError as error:
        raise ValueError("invalid browser-binding digest") from error
    if len(decoded) != 32:
        raise ValueError("invalid browser-binding digest")
    return decoded


def _utc(value: object) -> datetime:
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("transaction timestamps must be timezone-aware")
    return value.astimezone(timezone.utc)


def _associated_data(
    *,
    state_hash: bytes,
    browser_binding_hash: bytes,
    redirect_uri: str,
    issued_at: datetime,
    expires_at: datetime,
) -> bytes:
    timestamp_pair = (
        issued_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
        + "\x00"
        + expires_at.astimezone(timezone.utc).isoformat(timespec="microseconds")
    ).encode("ascii")
    return (
        _PRIVATE_AAD_VERSION
        + state_hash
        + browser_binding_hash
        + redirect_uri.encode("utf-8")
        + b"\x00"
        + timestamp_pair
    )
