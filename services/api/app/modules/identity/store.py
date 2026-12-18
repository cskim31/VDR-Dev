"""Identity resolution from validated external OIDC identity to internal user.

This module contains no login route, token parser, session store, or user
provisioning path. Unknown external identities fail closed; enrollment/linking
must be performed by a separately authorized invitation or account-link flow.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Protocol
from uuid import UUID

from .contracts import ExternalIdentityKey, MfaMethod, ValidatedExternalIdentity


class AccountStatus(StrEnum):
    PENDING = "pending"
    ACTIVE = "active"
    DISABLED = "disabled"


@dataclass(frozen=True, slots=True)
class IdentityLink:
    internal_user_id: UUID
    account_status: AccountStatus


class IdentityRepository(Protocol):
    """Read-only lookup port; it must not create or link accounts implicitly."""

    def find_link(self, key: ExternalIdentityKey) -> IdentityLink | None:
        ...


@dataclass(frozen=True, slots=True)
class ResolvedPrincipal:
    """Normalized identity context for downstream server-side authorization."""

    user_id: UUID
    mfa_verified: bool
    authenticated_at: datetime
    mfa_method: MfaMethod | None


class IdentityResolutionDenied(Exception):
    """Internal denial reason; HTTP handlers should return a non-enumerating error."""

    def __init__(self, reason_code: str) -> None:
        super().__init__(reason_code)
        self.reason_code = reason_code


def resolve_identity(
    identity: ValidatedExternalIdentity,
    repository: IdentityRepository,
) -> ResolvedPrincipal:
    """Resolve a validated OIDC identity without email-based account matching.

    The caller must only pass an identity produced after OIDC signature, issuer,
    audience, expiry, nonce, and configured MFA assurance checks have succeeded.
    """
    if not identity.mfa.verified:
        raise IdentityResolutionDenied("mfa_required")

    link = repository.find_link(identity.key)
    if link is None:
        raise IdentityResolutionDenied("identity_not_enrolled")
    if link.account_status is not AccountStatus.ACTIVE:
        raise IdentityResolutionDenied("account_not_active")

    return ResolvedPrincipal(
        user_id=link.internal_user_id,
        mfa_verified=True,
        authenticated_at=identity.authenticated_at,
        mfa_method=identity.mfa.method,
    )
