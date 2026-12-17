from datetime import datetime, timezone

import pytest

from services.api.app.modules.identity.contracts import (
    ExternalIdentityKey,
    MfaEvidence,
    MfaMethod,
    ValidatedExternalIdentity,
)


NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)


def test_external_identity_uses_exact_issuer_and_case_sensitive_subject() -> None:
    key = ExternalIdentityKey(
        issuer="https://idp.internal/realms/vdr",
        subject="User-AbC-01",
    )

    assert key.issuer == "https://idp.internal/realms/vdr"
    assert key.subject == "User-AbC-01"
    assert key != ExternalIdentityKey(
        issuer="https://idp.internal/realms/vdr/",
        subject="User-AbC-01",
    )
    assert key != ExternalIdentityKey(
        issuer="https://idp.internal/realms/vdr",
        subject="user-abc-01",
    )


def test_external_identity_rejects_empty_or_whitespace_keys() -> None:
    with pytest.raises(ValueError):
        ExternalIdentityKey(issuer="", subject="subject")
    with pytest.raises(ValueError):
        ExternalIdentityKey(issuer="issuer", subject="  ")
    with pytest.raises(ValueError):
        ExternalIdentityKey(issuer=" issuer ", subject="subject")


def test_mfa_evidence_is_normalized_and_requires_verified_assurance() -> None:
    evidence = MfaEvidence(verified=True, method=MfaMethod.TOTP)

    assert evidence.verified is True
    assert evidence.method is MfaMethod.TOTP

    with pytest.raises(ValueError):
        MfaEvidence(verified=False, method=MfaMethod.WEBAUTHN)


def test_validated_identity_requires_timezone_aware_authentication_time() -> None:
    identity = ValidatedExternalIdentity(
        key=ExternalIdentityKey(issuer="issuer", subject="subject"),
        authenticated_at=NOW,
        mfa=MfaEvidence(verified=True, method=MfaMethod.WEBAUTHN),
    )

    assert identity.authenticated_at == NOW
    assert identity.mfa.verified is True

    with pytest.raises(ValueError):
        ValidatedExternalIdentity(
            key=ExternalIdentityKey(issuer="issuer", subject="subject"),
            authenticated_at=datetime(2026, 11, 10, 12, 0),
            mfa=MfaEvidence(verified=False),
        )
