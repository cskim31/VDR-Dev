from __future__ import annotations

import asyncio
import base64
from datetime import datetime, timezone

import httpx
import pytest
from joserfc import jwt
from joserfc.jwk import OctKey, RSAKey

from services.api.app.modules.identity.contracts import MfaMethod
from services.api.app.modules.identity.oidc_token_verifier import (
    OidcIdTokenVerifier,
    OidcTokenVerificationError,
)
from services.api.app.modules.identity.oidc_validation import OidcValidationPolicy


ISSUER = "https://idp.example.test/realms/vdr"
CLIENT_ID = "vdr-web-client"
NONCE = "nonce-kept-in-server-transaction"
NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
NOW_TS = NOW.timestamp()
POLICY = OidcValidationPolicy(
    issuer=ISSUER,
    client_id=CLIENT_ID,
    accepted_mfa_acr={"urn:example:loa:2fa": MfaMethod.TOTP},
)


class SigningKeys:
    def __init__(self, kid: str):
        self.kid = kid
        self.private = RSAKey.generate_key(2048, auto_kid=False)

    def public_jwk(self) -> dict[str, object]:
        return self.private.as_dict(
            private=False,
            kid=self.kid,
            alg="RS256",
            use="sig",
            key_ops=["verify"],
        )


def valid_claims() -> dict[str, object]:
    return {
        "iss": ISSUER,
        "sub": "Opaque-Subject-CaseSensitive",
        "aud": CLIENT_ID,
        "iat": NOW_TS - 60,
        "exp": NOW_TS + 600,
        "auth_time": NOW_TS - 120,
        "nonce": NONCE,
        "acr": "urn:example:loa:2fa",
    }


def make_id_token(key: SigningKeys, claims: dict[str, object] | None = None) -> str:
    return jwt.encode(
        {"alg": "RS256", "kid": key.kid, "typ": "JWT"},
        claims or valid_claims(),
        key.private,
        algorithms=["RS256"],
    )


def make_handler(jwks: dict[str, object], *, metadata_issuer: str = ISSUER):
    discovery_path = "/realms/vdr/.well-known/openid-configuration"

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == discovery_path:
            return httpx.Response(
                200,
                json={
                    "issuer": metadata_issuer,
                    "jwks_uri": f"{ISSUER}/protocol/openid-connect/certs",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        if request.url.path == "/realms/vdr/protocol/openid-connect/certs":
            return httpx.Response(200, json=jwks)
        return httpx.Response(404)

    return handler


def run_verification(handler, token: str):
    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            verifier = OidcIdTokenVerifier(policy=POLICY, http_client=client)
            return await verifier.verify(token, expected_nonce=NONCE, now=NOW)

    return asyncio.run(run())


def test_verifies_signature_from_configured_issuer_jwks_then_normalizes() -> None:
    key = SigningKeys("key-1")
    token = make_id_token(key)
    handler = make_handler({"keys": [key.public_jwk()]})

    identity = run_verification(handler, token)

    assert identity.key.issuer == ISSUER
    assert identity.key.subject == "Opaque-Subject-CaseSensitive"
    assert identity.mfa.verified is True
    assert identity.mfa.method is MfaMethod.TOTP


def test_rejects_tampered_signature() -> None:
    key = SigningKeys("key-1")
    token = make_id_token(key)
    header, payload, signature = token.split(".")
    signature_bytes = bytearray(base64.urlsafe_b64decode(signature + "=="))
    signature_bytes[0] ^= 0x01
    tampered = ".".join(
        [
            header,
            payload,
            base64.urlsafe_b64encode(bytes(signature_bytes)).rstrip(b"=").decode(),
        ]
    )

    with pytest.raises(OidcTokenVerificationError) as error:
        run_verification(make_handler({"keys": [key.public_jwk()]}), tampered)

    assert error.value.reason_code == "id_token_signature_invalid"


def test_rejects_hmac_algorithm_even_with_valid_hmac_signature() -> None:
    key = SigningKeys("key-1")
    token = jwt.encode(
        {"alg": "HS256", "kid": "key-1"},
        valid_claims(),
        OctKey.import_key("not-an-idp-signing-key"),
        algorithms=["HS256"],
    )

    with pytest.raises(OidcTokenVerificationError) as error:
        run_verification(make_handler({"keys": [key.public_jwk()]}), token)

    assert error.value.reason_code == "id_token_signature_invalid"


@pytest.mark.parametrize(
    ("change", "expected_reason"),
    [
        (lambda claims: claims.update(aud="other-client"), "audience_mismatch"),
        (lambda claims: claims.update(nonce="wrong"), "nonce_mismatch"),
        (
            lambda claims: claims.update(exp=NOW_TS - 120, iat=NOW_TS - 360),
            "token_expired",
        ),
    ],
)
def test_rejects_wrong_audience_nonce_and_expired_claims(change, expected_reason: str) -> None:
    key = SigningKeys("key-1")
    claims = valid_claims()
    change(claims)

    with pytest.raises(OidcTokenVerificationError) as error:
        run_verification(
            make_handler({"keys": [key.public_jwk()]}),
            make_id_token(key, claims),
        )

    assert error.value.reason_code == expected_reason


def test_rejects_discovery_document_for_different_issuer() -> None:
    key = SigningKeys("key-1")

    with pytest.raises(OidcTokenVerificationError) as error:
        run_verification(
            make_handler(
                {"keys": [key.public_jwk()]},
                metadata_issuer="https://attacker.example.test/realms/vdr",
            ),
            make_id_token(key),
        )

    assert error.value.reason_code == "discovery_issuer_mismatch"


def test_unknown_kid_refreshes_configured_jwks_once_for_key_rotation() -> None:
    old_key = SigningKeys("old-key")
    new_key = SigningKeys("new-key")
    jwks_requests = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal jwks_requests
        if request.url.path == "/realms/vdr/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "jwks_uri": f"{ISSUER}/protocol/openid-connect/certs",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        if request.url.path == "/realms/vdr/protocol/openid-connect/certs":
            jwks_requests += 1
            keys = [old_key.public_jwk()] if jwks_requests == 1 else [new_key.public_jwk()]
            return httpx.Response(200, json={"keys": keys})
        return httpx.Response(404)

    identity = run_verification(handler, make_id_token(new_key))

    assert identity.key.subject == "Opaque-Subject-CaseSensitive"
    assert jwks_requests == 2


def test_rejects_jwks_origin_outside_configured_issuer_origin() -> None:
    key = SigningKeys("key-1")

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/realms/vdr/.well-known/openid-configuration":
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "jwks_uri": "https://untrusted.example.test/keys",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        return httpx.Response(200, json={"keys": [key.public_jwk()]})

    with pytest.raises(OidcTokenVerificationError) as error:
        run_verification(handler, make_id_token(key))

    assert error.value.reason_code == "jwks_origin_not_trusted"


def test_rejects_private_key_material_in_remote_jwks() -> None:
    key = SigningKeys("key-1")
    leaked_jwk = key.private.as_dict(
        private=True,
        kid=key.kid,
        alg="RS256",
        use="sig",
    )

    with pytest.raises(OidcTokenVerificationError) as error:
        run_verification(make_handler({"keys": [leaked_jwk]}), make_id_token(key))

    assert error.value.reason_code == "private_key_material_in_jwks"


def test_unknown_kid_refresh_is_rate_limited() -> None:
    published_key = SigningKeys("published-key")
    unknown_one = SigningKeys("unknown-one")
    unknown_two = SigningKeys("unknown-two")
    requests = {"discovery": 0, "jwks": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/realms/vdr/.well-known/openid-configuration":
            requests["discovery"] += 1
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "jwks_uri": f"{ISSUER}/protocol/openid-connect/certs",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        requests["jwks"] += 1
        return httpx.Response(200, json={"keys": [published_key.public_jwk()]})

    async def run_twice():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            verifier = OidcIdTokenVerifier(policy=POLICY, http_client=client)
            for key in (unknown_one, unknown_two):
                with pytest.raises(OidcTokenVerificationError):
                    await verifier.verify(make_id_token(key), expected_nonce=NONCE, now=NOW)

    asyncio.run(run_twice())

    # Initial load plus one refresh for the first unknown kid; the next
    # attacker-controlled kid is denied from cache during the cooldown.
    assert requests == {"discovery": 2, "jwks": 2}


def test_cached_jwks_are_reused_between_verifications() -> None:
    key = SigningKeys("key-1")
    counts = {"discovery": 0, "jwks": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/realms/vdr/.well-known/openid-configuration":
            counts["discovery"] += 1
            return httpx.Response(
                200,
                json={
                    "issuer": ISSUER,
                    "jwks_uri": f"{ISSUER}/protocol/openid-connect/certs",
                    "id_token_signing_alg_values_supported": ["RS256"],
                },
            )
        counts["jwks"] += 1
        return httpx.Response(200, json={"keys": [key.public_jwk()]})

    async def run_twice():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            verifier = OidcIdTokenVerifier(policy=POLICY, http_client=client)
            first = await verifier.verify(make_id_token(key), expected_nonce=NONCE, now=NOW)
            second = await verifier.verify(make_id_token(key), expected_nonce=NONCE, now=NOW)
            return first, second

    first, second = asyncio.run(run_twice())

    assert first.key.subject == second.key.subject
    assert counts == {"discovery": 1, "jwks": 1}
