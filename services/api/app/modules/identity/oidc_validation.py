"""Strict normalization of already-verified OIDC ID-token claims.

This module is deliberately not a JWT/JWS verifier and does not perform
Discovery, JWKS retrieval, authorization-code exchange, or callback handling.
Call it only after a vetted OIDC library has verified the signature against the
configured issuer's keys. It then enforces this application's exact issuer,
audience, time, nonce, subject, authentication-time, and explicitly configured
MFA-context policy before emitting provider-neutral identity evidence.

Do not treat generic ``amr`` values, email, or an unverified decoded JWT as
proof of identity or MFA. No HTTP route or session is created here.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from types import MappingProxyType

from .contracts import (
    ExternalIdentityKey,
    MfaEvidence,
    MfaMethod,
    ValidatedExternalIdentity,
)


class OidcValidationError(ValueError):
    """Non-sensitive validation failure for a verified OIDC claims mapping."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


@dataclass(frozen=True, slots=True)
class OidcValidationPolicy:
    """Relying-party expectations and explicit MFA assurance mapping.

    ``accepted_mfa_acr`` must be populated from the selected provider's
    documentation and configuration. A generic ``amr`` claim is intentionally
    not accepted as a substitute. These settings are adapter configuration,
    not VDR authorization policy.
    """

    issuer: str
    client_id: str
    accepted_mfa_acr: Mapping[str, MfaMethod]
    clock_skew_seconds: int = 60

    def __post_init__(self) -> None:
        if not self.issuer or self.issuer.strip() != self.issuer:
            raise ValueError("issuer must be the exact non-empty configured issuer")
        if not self.client_id or self.client_id.strip() != self.client_id:
            raise ValueError("client_id must be non-empty")
        if not 0 <= self.clock_skew_seconds <= 300:
            raise ValueError("clock skew must be between 0 and 300 seconds")

        mapping = dict(self.accepted_mfa_acr)
        if not mapping or any(not key or key.strip() != key for key in mapping):
            raise ValueError("explicit non-empty MFA acr mappings are required")
        if any(not isinstance(method, MfaMethod) for method in mapping.values()):
            raise ValueError("MFA acr mappings must use normalized MfaMethod values")
        object.__setattr__(self, "accepted_mfa_acr", MappingProxyType(mapping))


def normalize_verified_id_token_claims(
    claims: Mapping[str, object],
    *,
    expected_nonce: str,
    policy: OidcValidationPolicy,
    now: datetime | None = None,
) -> ValidatedExternalIdentity:
    """Normalize claims only after signature verification by a vetted OIDC lib.

    Enforces exact issuer, audience (and ``azp`` where relevant), expiry,
    not-before/issued-at bounds, exact nonce, opaque subject, authentication
    time, and an exact configured ``acr`` MFA value. It never reads email or
    generic ``amr`` values. This function does not establish that ``claims``
    came from a valid signature; that is the caller's responsibility.
    """
    current_time = now or datetime.now(timezone.utc)
    if current_time.tzinfo is None or current_time.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    if not expected_nonce:
        raise ValueError("expected_nonce must be non-empty")

    if claims.get("iss") != policy.issuer:
        raise OidcValidationError("issuer_mismatch")

    audience = _audiences(claims.get("aud"))
    if policy.client_id not in audience:
        raise OidcValidationError("audience_mismatch")
    authorized_party = claims.get("azp")
    if len(audience) > 1 and authorized_party != policy.client_id:
        raise OidcValidationError("authorized_party_mismatch")
    if authorized_party is not None and authorized_party != policy.client_id:
        raise OidcValidationError("authorized_party_mismatch")

    now_timestamp = current_time.timestamp()
    skew = policy.clock_skew_seconds
    issued_at = _numeric_date(claims.get("iat"), "invalid_issued_at")
    expires_at = _numeric_date(claims.get("exp"), "invalid_expiration")
    if expires_at <= issued_at:
        raise OidcValidationError("invalid_token_time_range")
    if now_timestamp > expires_at + skew:
        raise OidcValidationError("token_expired")
    if issued_at > now_timestamp + skew:
        raise OidcValidationError("issued_at_in_future")

    not_before = claims.get("nbf")
    if not_before is not None and _numeric_date(not_before, "invalid_not_before") > now_timestamp + skew:
        raise OidcValidationError("token_not_yet_valid")

    if claims.get("nonce") != expected_nonce:
        raise OidcValidationError("nonce_mismatch")

    subject = claims.get("sub")
    if not isinstance(subject, str) or not subject or subject.strip() != subject:
        raise OidcValidationError("invalid_subject")

    auth_time = _numeric_date(claims.get("auth_time"), "invalid_authentication_time")
    if auth_time > issued_at + skew or auth_time > now_timestamp + skew:
        raise OidcValidationError("authentication_time_in_future")

    acr = claims.get("acr")
    if not isinstance(acr, str) or acr not in policy.accepted_mfa_acr:
        raise OidcValidationError("mfa_assurance_not_accepted")

    try:
        key = ExternalIdentityKey(issuer=policy.issuer, subject=subject)
    except ValueError as error:
        raise OidcValidationError("invalid_identity_key") from error

    return ValidatedExternalIdentity(
        key=key,
        authenticated_at=datetime.fromtimestamp(auth_time, tz=timezone.utc),
        mfa=MfaEvidence(verified=True, method=policy.accepted_mfa_acr[acr]),
    )


def _audiences(value: object) -> tuple[str, ...]:
    if isinstance(value, str) and value:
        return (value,)
    if (
        isinstance(value, (list, tuple))
        and value
        and all(isinstance(item, str) and item for item in value)
    ):
        return tuple(value)
    raise OidcValidationError("invalid_audience")


def _numeric_date(value: object, reason_code: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise OidcValidationError(reason_code)
    result = float(value)
    if not math.isfinite(result):
        raise OidcValidationError(reason_code)
    return result
