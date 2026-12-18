"""Signature-verifying OIDC ID-token boundary backed by joserfc.

The verifier discovers JWKS only from the configured issuer, validates the
OIDC discovery issuer exactly, limits signing algorithms to an explicit
asymmetric allowlist, and passes cryptographically verified claims to the
provider-neutral policy normalizer. It never discovers an issuer from token
claims, follows HTTP redirects, or accepts private JWK material.

This is not an authorization-code callback, state/PKCE transaction store,
provider-specific MFA configuration, session implementation, or login route.
"""

from __future__ import annotations

import asyncio
import json
import time
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

import httpx
from joserfc import jwt
from joserfc.errors import InvalidKeyIdError, JoseError
from joserfc.jwk import KeySet

from .oidc_validation import (
    OidcValidationError,
    OidcValidationPolicy,
    normalize_verified_id_token_claims,
)
from .contracts import ValidatedExternalIdentity


# Deliberately exclude "none" and all symmetric MAC algorithms. Deployments
# should configure the narrowest algorithms actually supported by their IdP.
ASYMMETRIC_ID_TOKEN_ALGORITHMS = frozenset(
    {
        "RS256",
        "RS384",
        "RS512",
        "PS256",
        "PS384",
        "PS512",
        "ES256",
        "ES384",
        "ES512",
        "EdDSA",
    }
)
_PRIVATE_JWK_MEMBERS = frozenset({"d", "p", "q", "dp", "dq", "qi", "oth", "k"})


class OidcTokenVerificationError(ValueError):
    """Non-sensitive failure while obtaining keys or verifying an ID token."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True, slots=True)
class _CachedKeys:
    key_set: KeySet
    algorithms: tuple[str, ...]
    expires_at: float


class OidcIdTokenVerifier:
    """Verify ID-token signatures using discovery/JWKS from a configured issuer.

    The caller owns the injected ``httpx.AsyncClient`` lifecycle. ``policy``
    must contain exact issuer/client ID and an explicit provider-documented
    ``acr`` MFA mapping. JWKS is cached per verifier instance; an unknown ``kid``
    causes one bounded refresh for key rotation.
    """

    def __init__(
        self,
        *,
        policy: OidcValidationPolicy,
        http_client: httpx.AsyncClient,
        allowed_algorithms: tuple[str, ...] = ("RS256",),
        trusted_jwks_origins: tuple[str, ...] = (),
        cache_ttl_seconds: int = 300,
        max_document_bytes: int = 1_048_576,
    ) -> None:
        issuer_origin = _https_origin(policy.issuer)
        if not allowed_algorithms or len(set(allowed_algorithms)) != len(allowed_algorithms):
            raise ValueError("allowed_algorithms must be a non-empty unique tuple")
        if not set(allowed_algorithms) <= ASYMMETRIC_ID_TOKEN_ALGORITHMS:
            raise ValueError("only explicitly allowed asymmetric OIDC algorithms are supported")
        if not 1 <= cache_ttl_seconds <= 3600:
            raise ValueError("JWKS cache TTL must be between 1 and 3600 seconds")
        if not 1024 <= max_document_bytes <= 4 * 1024 * 1024:
            raise ValueError("document size limit must be between 1 KiB and 4 MiB")

        allowed_origins = {issuer_origin}
        allowed_origins.update(_https_origin(value) for value in trusted_jwks_origins)

        self._policy = policy
        self._http_client = http_client
        self._configured_algorithms = allowed_algorithms
        self._allowed_jwks_origins = frozenset(allowed_origins)
        self._cache_ttl_seconds = cache_ttl_seconds
        self._max_document_bytes = max_document_bytes
        self._cache: _CachedKeys | None = None
        self._cache_lock = asyncio.Lock()
        self._last_forced_refresh_at: float | None = None
        self._forced_refresh_cooldown_seconds = 30
        self._discovery_url = _discovery_url(policy.issuer)

    async def verify(
        self,
        id_token: str,
        *,
        expected_nonce: str,
        now: datetime | None = None,
    ) -> ValidatedExternalIdentity:
        """Verify JWS signature and normalize claims; never accept decoded-only JWTs."""
        if not isinstance(id_token, str) or not id_token or len(id_token) > 65_536:
            raise OidcTokenVerificationError("invalid_id_token")

        cached = await self._get_cached_keys()
        try:
            verified = self._decode(id_token, cached)
        except InvalidKeyIdError:
            # Key rotation may publish a new kid. Refresh exactly once; do not
            # derive a discovery/JWKS URL from the untrusted token.
            cached = await self._get_cached_keys(force_refresh=True)
            try:
                verified = self._decode(id_token, cached)
            except (JoseError, ValueError) as error:
                raise OidcTokenVerificationError("id_token_signature_invalid") from error
        except (JoseError, ValueError) as error:
            raise OidcTokenVerificationError("id_token_signature_invalid") from error

        try:
            return normalize_verified_id_token_claims(
                verified.claims,
                expected_nonce=expected_nonce,
                policy=self._policy,
                now=now,
            )
        except OidcValidationError as error:
            raise OidcTokenVerificationError(error.reason_code) from error

    def _decode(self, id_token: str, cached: _CachedKeys):
        return jwt.decode(
            id_token,
            cached.key_set,
            algorithms=cached.algorithms,
        )

    async def _get_cached_keys(self, *, force_refresh: bool = False) -> _CachedKeys:
        current = self._cache
        if not force_refresh and current is not None and current.expires_at > time.monotonic():
            return current

        async with self._cache_lock:
            current = self._cache
            now = time.monotonic()
            if not force_refresh and current is not None and current.expires_at > now:
                return current
            if (
                force_refresh
                and current is not None
                and self._last_forced_refresh_at is not None
                and now - self._last_forced_refresh_at < self._forced_refresh_cooldown_seconds
            ):
                return current
            if force_refresh:
                # Rate-limit unknown-kid refreshes so arbitrary invalid tokens
                # cannot turn JWKS rollover handling into a network DoS.
                self._last_forced_refresh_at = now

            try:
                document = await self._get_json(self._discovery_url)
                if not isinstance(document, Mapping) or document.get("issuer") != self._policy.issuer:
                    raise OidcTokenVerificationError("discovery_issuer_mismatch")
                jwks_uri = document.get("jwks_uri")
                if not isinstance(jwks_uri, str):
                    raise OidcTokenVerificationError("discovery_invalid")
                if _https_origin(jwks_uri) not in self._allowed_jwks_origins:
                    raise OidcTokenVerificationError("jwks_origin_not_trusted")

                metadata_algorithms = document.get("id_token_signing_alg_values_supported")
                if (
                    not isinstance(metadata_algorithms, list)
                    or not metadata_algorithms
                    or not all(isinstance(value, str) for value in metadata_algorithms)
                ):
                    raise OidcTokenVerificationError("discovery_algorithms_invalid")
                effective_algorithms = tuple(
                    algorithm
                    for algorithm in self._configured_algorithms
                    if algorithm in metadata_algorithms
                )
                if not effective_algorithms:
                    raise OidcTokenVerificationError("no_common_signing_algorithm")

                jwks = await self._get_json(jwks_uri)
                key_set = _import_public_signing_keys(jwks, effective_algorithms)
            except OidcTokenVerificationError:
                raise
            except (httpx.HTTPError, json.JSONDecodeError, TypeError, ValueError, JoseError) as error:
                raise OidcTokenVerificationError("oidc_metadata_unavailable_or_invalid") from error

            refreshed = _CachedKeys(
                key_set=key_set,
                algorithms=effective_algorithms,
                expires_at=time.monotonic() + self._cache_ttl_seconds,
            )
            self._cache = refreshed
            return refreshed

    async def _get_json(self, url: str) -> Mapping[str, Any]:
        chunks: list[bytes] = []
        total = 0
        async with self._http_client.stream(
            "GET",
            url,
            follow_redirects=False,
        ) as response:
            if response.is_redirect:
                raise OidcTokenVerificationError("metadata_redirect_rejected")
            response.raise_for_status()
            content_type = response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
            if content_type not in {"application/json", "application/jwk-set+json"}:
                raise OidcTokenVerificationError("metadata_content_type_invalid")
            content_length = response.headers.get("content-length")
            if content_length is not None:
                try:
                    if int(content_length) > self._max_document_bytes:
                        raise OidcTokenVerificationError("metadata_document_too_large")
                except ValueError as error:
                    raise OidcTokenVerificationError("metadata_content_length_invalid") from error
            async for chunk in response.aiter_bytes():
                total += len(chunk)
                if total > self._max_document_bytes:
                    raise OidcTokenVerificationError("metadata_document_too_large")
                chunks.append(chunk)

        document = json.loads(b"".join(chunks))
        if not isinstance(document, Mapping):
            raise OidcTokenVerificationError("metadata_document_invalid")
        return document


def _import_public_signing_keys(jwks: object, algorithms: tuple[str, ...]) -> KeySet:
    if not isinstance(jwks, Mapping):
        raise OidcTokenVerificationError("jwks_invalid")
    raw_keys = jwks.get("keys")
    if not isinstance(raw_keys, list) or not raw_keys:
        raise OidcTokenVerificationError("jwks_invalid")

    accepted: list[dict[str, Any]] = []
    seen_kids: set[str] = set()
    for raw_key in raw_keys:
        if not isinstance(raw_key, Mapping):
            raise OidcTokenVerificationError("jwks_invalid")
        if _PRIVATE_JWK_MEMBERS.intersection(raw_key):
            raise OidcTokenVerificationError("private_key_material_in_jwks")

        kid = raw_key.get("kid")
        if not isinstance(kid, str) or not kid:
            raise OidcTokenVerificationError("jwks_key_id_missing")
        use = raw_key.get("use")
        if use not in (None, "sig"):
            continue
        key_ops = raw_key.get("key_ops")
        if key_ops is not None and (
            not isinstance(key_ops, list) or "verify" not in key_ops
        ):
            continue
        algorithm = raw_key.get("alg")
        if algorithm is not None and algorithm not in algorithms:
            continue
        if kid in seen_kids:
            raise OidcTokenVerificationError("jwks_duplicate_key_id")
        seen_kids.add(kid)
        accepted.append(dict(raw_key))

    if not accepted:
        raise OidcTokenVerificationError("jwks_has_no_usable_signing_keys")
    return KeySet.import_key_set({"keys": accepted})


def _https_origin(value: str) -> str:
    try:
        parsed = urlsplit(value)
        port = parsed.port
    except ValueError as error:
        raise ValueError("OIDC endpoints must be valid HTTPS URLs") from error
    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("OIDC endpoints must be HTTPS URLs without credentials, queries, or fragments")
    host = parsed.hostname.lower()
    netloc = host if port is None else f"{host}:{port}"
    return f"https://{netloc}"


def _discovery_url(issuer: str) -> str:
    # Validate the operator-configured issuer once; never use an untrusted token
    # claim to construct a network request.
    _https_origin(issuer)
    parsed = urlsplit(issuer)
    if parsed.query or parsed.fragment:
        raise ValueError("issuer must not contain a query or fragment")
    return issuer.rstrip("/") + "/.well-known/openid-configuration"
