from datetime import datetime, timezone

import pytest

from services.api.app.modules.identity.contracts import MfaMethod
from services.api.app.modules.identity.oidc_validation import (
    OidcValidationError,
    OidcValidationPolicy,
    normalize_verified_id_token_claims,
)


NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
NOW_TS = NOW.timestamp()
NONCE = "callback-nonce-from-server-session"
POLICY = OidcValidationPolicy(
    issuer="https://idp.example.test/realms/vdr",
    client_id="vdr-web-client",
    accepted_mfa_acr={
        "urn:example:loa:2fa": MfaMethod.TOTP,
        "urn:example:loa:webauthn": MfaMethod.WEBAUTHN,
    },
)


def valid_claims() -> dict[str, object]:
    return {
        "iss": POLICY.issuer,
        "sub": "Opaque-Case-Sensitive-Subject",
        "aud": POLICY.client_id,
        "iat": NOW_TS - 60,
        "exp": NOW_TS + 600,
        "auth_time": NOW_TS - 120,
        "nonce": NONCE,
        "acr": "urn:example:loa:2fa",
        # These must not influence identity resolution or MFA normalization.
        "email": "untrusted@example.test",
        "amr": ["pwd", "otp"],
    }


def test_normalizes_only_exact_issuer_subject_and_configured_mfa_acr() -> None:
    identity = normalize_verified_id_token_claims(
        valid_claims(), expected_nonce=NONCE, policy=POLICY, now=NOW
    )

    assert identity.key.issuer == POLICY.issuer
    assert identity.key.subject == "Opaque-Case-Sensitive-Subject"
    assert identity.authenticated_at == datetime.fromtimestamp(
        NOW_TS - 120, tz=timezone.utc
    )
    assert identity.mfa.verified is True
    assert identity.mfa.method is MfaMethod.TOTP
    assert not hasattr(identity, "email")


def test_maps_provider_configured_webauthn_acr_to_normalized_method() -> None:
    claims = valid_claims()
    claims["acr"] = "urn:example:loa:webauthn"

    identity = normalize_verified_id_token_claims(
        claims, expected_nonce=NONCE, policy=POLICY, now=NOW
    )

    assert identity.mfa.method is MfaMethod.WEBAUTHN


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        (lambda claims: claims.update(iss="https://other.example.test"), "issuer_mismatch"),
        (lambda claims: claims.update(aud="another-client"), "audience_mismatch"),
        (lambda claims: claims.update(nonce="wrong-nonce"), "nonce_mismatch"),
        (lambda claims: claims.update(sub="  "), "invalid_subject"),
        (lambda claims: claims.update(acr="unknown-assurance"), "mfa_assurance_not_accepted"),
        (lambda claims: claims.pop("auth_time"), "invalid_authentication_time"),
        (
            lambda claims: claims.update(iat=NOW_TS - 360, exp=NOW_TS - 120),
            "token_expired",
        ),
        (lambda claims: claims.update(iat=NOW_TS + 120), "issued_at_in_future"),
        (lambda claims: claims.update(nbf=NOW_TS + 120), "token_not_yet_valid"),
    ],
)
def test_rejects_invalid_claims_closed(
    change, reason: str
) -> None:
    claims = valid_claims()
    change(claims)

    with pytest.raises(OidcValidationError) as error:
        normalize_verified_id_token_claims(
            claims, expected_nonce=NONCE, policy=POLICY, now=NOW
        )

    assert error.value.reason_code == reason


def test_requires_authorized_party_for_multiple_audiences() -> None:
    claims = valid_claims()
    claims["aud"] = [POLICY.client_id, "another-audience"]

    with pytest.raises(OidcValidationError) as error:
        normalize_verified_id_token_claims(
            claims, expected_nonce=NONCE, policy=POLICY, now=NOW
        )

    assert error.value.reason_code == "authorized_party_mismatch"

    claims["azp"] = POLICY.client_id
    identity = normalize_verified_id_token_claims(
        claims, expected_nonce=NONCE, policy=POLICY, now=NOW
    )
    assert identity.key.subject == "Opaque-Case-Sensitive-Subject"


def test_does_not_accept_generic_amr_as_mfa_evidence() -> None:
    claims = valid_claims()
    claims.pop("acr")
    claims["amr"] = ["pwd", "otp"]

    with pytest.raises(OidcValidationError) as error:
        normalize_verified_id_token_claims(
            claims, expected_nonce=NONCE, policy=POLICY, now=NOW
        )

    assert error.value.reason_code == "mfa_assurance_not_accepted"


def test_policy_requires_explicit_mfa_mapping_and_freezes_it() -> None:
    with pytest.raises(ValueError, match="explicit non-empty MFA acr mappings"):
        OidcValidationPolicy(
            issuer=POLICY.issuer,
            client_id=POLICY.client_id,
            accepted_mfa_acr={},
        )

    configured = {"urn:example:loa:2fa": MfaMethod.TOTP}
    policy = OidcValidationPolicy(
        issuer=POLICY.issuer,
        client_id=POLICY.client_id,
        accepted_mfa_acr=configured,
    )
    configured["urn:example:loa:2fa"] = MfaMethod.OTHER
    assert policy.accepted_mfa_acr["urn:example:loa:2fa"] is MfaMethod.TOTP


def test_requires_explicit_nonce_and_timezone_aware_clock() -> None:
    with pytest.raises(ValueError, match="expected_nonce"):
        normalize_verified_id_token_claims(
            valid_claims(), expected_nonce="", policy=POLICY, now=NOW
        )

    with pytest.raises(ValueError, match="timezone-aware"):
        normalize_verified_id_token_claims(
            valid_claims(),
            expected_nonce=NONCE,
            policy=POLICY,
            now=datetime(2026, 11, 10, 12, 0),
        )
