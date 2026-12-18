"""Server-side OIDC login transaction and callback coordination primitives.

This module binds state, nonce, the PKCE verifier, a pre-auth browser-session
binding, and the exact configured redirect URI in a server-side one-time
transaction. The store implementation must atomically verify the binding and
consume by state, and protect transaction secrets. Only the provider adapter
performs code exchange and ID-token verification.

No HTTP route, persistent transaction-store implementation, application
session, cookie, or protected VDR endpoint is created here.
"""

from __future__ import annotations

import base64
import hashlib
import secrets
import string
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol
from urllib.parse import urlsplit

from .contracts import OidcProviderAdapter, ValidatedExternalIdentity


_STATE_ALPHABET = frozenset(string.ascii_letters + string.digits + "-_")


class OidcLoginFlowError(ValueError):
    """Non-sensitive denial reason for an invalid or replayed login callback."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True, slots=True)
class OidcLoginSettings:
    """Trusted callback and short-lived transaction settings from server config."""

    redirect_uri: str
    scopes: tuple[str, ...] = ("openid",)
    transaction_ttl_seconds: int = 300

    def __post_init__(self) -> None:
        _validate_redirect_uri(self.redirect_uri)
        if not isinstance(self.scopes, tuple) or not self.scopes or "openid" not in self.scopes:
            raise ValueError("OIDC scopes must be a tuple and include openid")
        if any(not isinstance(scope, str) or not scope or scope.strip() != scope for scope in self.scopes):
            raise ValueError("scopes must be non-empty exact values")
        if len(set(self.scopes)) != len(self.scopes):
            raise ValueError("scopes must not contain duplicates")
        if not 60 <= self.transaction_ttl_seconds <= 600:
            raise ValueError("login transaction TTL must be between 60 and 600 seconds")


@dataclass(frozen=True, slots=True)
class OidcLoginTransaction:
    """Secrets kept only in the server-side transaction store until callback."""

    state: str
    nonce: str
    code_verifier: str
    browser_binding_hash: str
    redirect_uri: str
    issued_at: datetime
    expires_at: datetime


class OidcLoginTransactionStore(Protocol):
    """Server-side, TTL-backed store with atomic one-time callback consumption.

    Implementations must not log transaction values. ``consume`` must atomically
    compare the stored browser-binding digest with the supplied digest and
    return-and-delete only on a match. A mismatched browser must not consume the
    transaction. Use constant-time digest comparison. Production storage choice
    is intentionally left to the composition root.
    """

    async def save(self, transaction: OidcLoginTransaction, *, ttl_seconds: int) -> None:
        ...

    async def consume(
        self,
        state: str,
        *,
        browser_binding_hash: str,
    ) -> OidcLoginTransaction | None:
        ...


class OidcLoginFlow:
    """Create Authorization Code + PKCE requests and consume callbacks once."""

    def __init__(
        self,
        *,
        adapter: OidcProviderAdapter,
        store: OidcLoginTransactionStore,
        settings: OidcLoginSettings,
    ) -> None:
        self._adapter = adapter
        self._store = store
        self._settings = settings

    async def begin(
        self,
        *,
        browser_binding: str,
        now: datetime | None = None,
    ) -> str:
        """Persist transaction bound to the initiating pre-auth browser session.

        ``browser_binding`` must be a random opaque ID from a server-managed,
        host-only Secure/HttpOnly/SameSite=Lax pre-auth cookie. The cookie/session
        issuance and persistence are owned by the BFF composition root.
        """
        if not _valid_state(browser_binding):
            raise OidcLoginFlowError("browser_binding_invalid")
        issued_at = _now_utc(now)
        state = secrets.token_urlsafe(32)
        nonce = secrets.token_urlsafe(32)
        verifier = secrets.token_urlsafe(32)
        transaction = OidcLoginTransaction(
            state=state,
            nonce=nonce,
            code_verifier=verifier,
            browser_binding_hash=_binding_digest(browser_binding),
            redirect_uri=self._settings.redirect_uri,
            issued_at=issued_at,
            expires_at=issued_at + timedelta(seconds=self._settings.transaction_ttl_seconds),
        )
        challenge = _pkce_s256_challenge(verifier)
        authorization_url = self._adapter.authorization_url(
            redirect_uri=self._settings.redirect_uri,
            state=state,
            nonce=nonce,
            code_challenge=challenge,
            scopes=self._settings.scopes,
        )
        if not _valid_authorization_url(authorization_url):
            raise OidcLoginFlowError("authorization_url_invalid")

        await self._store.save(
            transaction,
            ttl_seconds=self._settings.transaction_ttl_seconds,
        )
        return authorization_url

    async def complete(
        self,
        *,
        state: str,
        code: str,
        browser_binding: str,
        now: datetime | None = None,
    ) -> ValidatedExternalIdentity:
        """Consume callback state once, exchange code, and return verified identity."""
        if not _valid_state(state):
            raise OidcLoginFlowError("state_invalid")
        if not isinstance(code, str) or not code or len(code) > 4096 or code.strip() != code:
            raise OidcLoginFlowError("authorization_code_invalid")
        if not _valid_state(browser_binding):
            raise OidcLoginFlowError("browser_binding_invalid")

        # The store atomically compares the browser binding and consumes the
        # transaction only on a match. Consumption precedes code exchange, so a
        # failed exchange cannot make the callback replayable.
        transaction = await self._store.consume(
            state,
            browser_binding_hash=_binding_digest(browser_binding),
        )
        if transaction is None:
            raise OidcLoginFlowError("transaction_not_found_or_replayed")
        if transaction.state != state:
            raise OidcLoginFlowError("transaction_state_mismatch")
        if transaction.redirect_uri != self._settings.redirect_uri:
            raise OidcLoginFlowError("transaction_redirect_uri_mismatch")
        if not _valid_transaction(transaction):
            raise OidcLoginFlowError("transaction_invalid")

        current_time = _now_utc(now)
        if current_time < transaction.issued_at - timedelta(seconds=30):
            raise OidcLoginFlowError("transaction_not_yet_valid")
        if current_time >= transaction.expires_at:
            raise OidcLoginFlowError("transaction_expired")

        return await self._adapter.exchange_code(
            code=code,
            redirect_uri=transaction.redirect_uri,
            code_verifier=transaction.code_verifier,
            expected_nonce=transaction.nonce,
        )


def _binding_digest(binding: str) -> str:
    return hashlib.sha256(binding.encode("ascii")).hexdigest()


def _pkce_s256_challenge(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def _valid_state(value: object) -> bool:
    return (
        isinstance(value, str)
        and 43 <= len(value) <= 128
        and all(character in _STATE_ALPHABET for character in value)
    )


def _valid_transaction(transaction: OidcLoginTransaction) -> bool:
    if (
        not _valid_state(transaction.state)
        or not _valid_state(transaction.nonce)
        or transaction.state == transaction.nonce
    ):
        return False
    if not isinstance(transaction.code_verifier, str):
        return False
    if not 43 <= len(transaction.code_verifier) <= 128:
        return False
    if any(character not in _STATE_ALPHABET for character in transaction.code_verifier):
        return False
    if (
        not isinstance(transaction.browser_binding_hash, str)
        or len(transaction.browser_binding_hash) != 64
        or any(character not in string.hexdigits for character in transaction.browser_binding_hash)
    ):
        return False
    if not isinstance(transaction.issued_at, datetime) or not isinstance(transaction.expires_at, datetime):
        return False
    if not _is_aware(transaction.issued_at) or not _is_aware(transaction.expires_at):
        return False
    lifetime = (transaction.expires_at - transaction.issued_at).total_seconds()
    return 0 < lifetime <= 600


def _valid_authorization_url(value: object) -> bool:
    if not isinstance(value, str) or len(value) > 8192:
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except ValueError:
        return False
    return (
        parsed.scheme == "https"
        and bool(parsed.hostname)
        and parsed.username is None
        and parsed.password is None
        and not parsed.fragment
    )


def _validate_redirect_uri(value: str) -> None:
    try:
        parsed = urlsplit(value)
        _ = parsed.port
    except (TypeError, ValueError) as error:
        raise ValueError("redirect_uri must be a valid configured HTTPS URL") from error
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("redirect_uri must be HTTPS without credentials, query, or fragment")


def _is_aware(value: datetime) -> bool:
    return value.tzinfo is not None and value.utcoffset() is not None


def _now_utc(value: datetime | None) -> datetime:
    if value is not None and not isinstance(value, datetime):
        raise ValueError("clock must be a datetime")
    current = value or datetime.now(timezone.utc)
    if not _is_aware(current):
        raise ValueError("clock must be timezone-aware")
    return current.astimezone(timezone.utc)
