"""Provider-neutral identity contracts for a future OIDC integration.

This module does not validate JWTs, create sessions, or authenticate requests.
Only a provider adapter that has validated the OIDC response (signature, issuer,
audience, expiry, nonce, and the configured MFA assurance signal) may construct
``ValidatedExternalIdentity``. HTTP routes must resolve its issuer/subject pair
to a stable internal user ID using trusted server-side storage.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol


class MfaMethod(StrEnum):
    """Provider-neutral MFA method labels; never store raw provider claim names."""

    TOTP = "totp"
    WEBAUTHN = "webauthn"
    RECOVERY_CODE = "recovery_code"
    OTHER = "other"


@dataclass(frozen=True, slots=True)
class ExternalIdentityKey:
    """Stable external key. OIDC ``sub`` is opaque and case-sensitive."""

    issuer: str
    subject: str

    def __post_init__(self) -> None:
        if not self.issuer or self.issuer.strip() != self.issuer:
            raise ValueError("issuer must be a non-empty exact OIDC issuer")
        if not self.subject or self.subject.strip() != self.subject:
            raise ValueError("subject must be a non-empty opaque OIDC subject")


@dataclass(frozen=True, slots=True)
class MfaEvidence:
    """Normalized MFA result produced only after provider-specific validation."""

    verified: bool
    method: MfaMethod | None = None

    def __post_init__(self) -> None:
        if not self.verified and self.method is not None:
            raise ValueError("an MFA method cannot be asserted when MFA is unverified")


@dataclass(frozen=True, slots=True)
class ValidatedExternalIdentity:
    """Minimal validated authentication result crossing into the VDR domain.

    Email and provider-specific token/claim data are intentionally excluded.
    The adapter must validate the configured, provider-documented MFA signal;
    generic ``amr`` values must not be treated as proof without that mapping.
    """

    key: ExternalIdentityKey
    authenticated_at: datetime
    mfa: MfaEvidence

    def __post_init__(self) -> None:
        if self.authenticated_at.tzinfo is None or self.authenticated_at.utcoffset() is None:
            raise ValueError("authenticated_at must be timezone-aware")


class OidcProviderAdapter(Protocol):
    """Replaceable OIDC boundary; implementations own provider-specific details."""

    @property
    def issuer(self) -> str:
        """Exact issuer identifier configured for this provider."""
        ...

    def authorization_url(
        self,
        *,
        redirect_uri: str,
        state: str,
        nonce: str,
        code_challenge: str,
        scopes: tuple[str, ...],
    ) -> str:
        """Build an Authorization Code + PKCE request; never enable password grant."""
        ...

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        expected_nonce: str,
    ) -> ValidatedExternalIdentity:
        """Validate the OIDC response and return only normalized identity evidence."""
        ...
