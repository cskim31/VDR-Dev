import asyncio
import base64
import hashlib
import hmac
from dataclasses import replace
from datetime import datetime, timezone
from urllib.parse import parse_qs, urlsplit

import pytest

from services.api.app.modules.identity.contracts import (
    ExternalIdentityKey,
    MfaEvidence,
    MfaMethod,
    ValidatedExternalIdentity,
)
from services.api.app.modules.identity.oidc_login_flow import (
    OidcLoginFlow,
    OidcLoginFlowError,
    OidcLoginSettings,
    OidcLoginTransaction,
)


NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
CALLBACK = "https://vdr.example.test/auth/oidc/callback"
BROWSER_BINDING = "B" * 43


class FakeStore:
    def __init__(self):
        self.transactions: dict[str, OidcLoginTransaction] = {}
        self.lock = asyncio.Lock()

    async def save(self, transaction: OidcLoginTransaction, *, ttl_seconds: int) -> None:
        assert 60 <= ttl_seconds <= 600
        self.transactions[transaction.state] = transaction

    async def consume(
        self,
        state: str,
        *,
        browser_binding_hash: str,
    ) -> OidcLoginTransaction | None:
        async with self.lock:
            transaction = self.transactions.get(state)
            if transaction is None or not hmac.compare_digest(
                transaction.browser_binding_hash, browser_binding_hash
            ):
                return None
            return self.transactions.pop(state)


class FakeAdapter:
    issuer = "https://idp.example.test/realms/vdr"

    def __init__(self):
        self.authorization_arguments = None
        self.exchange_arguments = None
        self.exchange_calls = 0
        self.identity = ValidatedExternalIdentity(
            key=ExternalIdentityKey(issuer=self.issuer, subject="opaque-subject"),
            authenticated_at=NOW,
            mfa=MfaEvidence(verified=True, method=MfaMethod.TOTP),
        )

    def authorization_url(
        self,
        *,
        redirect_uri: str,
        state: str,
        nonce: str,
        code_challenge: str,
        scopes: tuple[str, ...],
    ) -> str:
        self.authorization_arguments = {
            "redirect_uri": redirect_uri,
            "state": state,
            "nonce": nonce,
            "code_challenge": code_challenge,
            "scopes": scopes,
        }
        return (
            "https://idp.example.test/authorize?"
            f"state={state}&nonce={nonce}&code_challenge={code_challenge}"
            "&code_challenge_method=S256"
        )

    async def exchange_code(
        self,
        *,
        code: str,
        redirect_uri: str,
        code_verifier: str,
        expected_nonce: str,
    ) -> ValidatedExternalIdentity:
        self.exchange_calls += 1
        self.exchange_arguments = {
            "code": code,
            "redirect_uri": redirect_uri,
            "code_verifier": code_verifier,
            "expected_nonce": expected_nonce,
        }
        return self.identity


def setup_flow(settings: OidcLoginSettings | None = None):
    store = FakeStore()
    adapter = FakeAdapter()
    flow = OidcLoginFlow(
        adapter=adapter,
        store=store,
        settings=settings or OidcLoginSettings(redirect_uri=CALLBACK),
    )
    return flow, store, adapter


def test_begin_creates_server_transaction_and_s256_authorization_request() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        authorization_url = await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        return authorization_url, transaction, adapter.authorization_arguments

    authorization_url, transaction, arguments = asyncio.run(run())
    query = parse_qs(urlsplit(authorization_url).query)
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(transaction.code_verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")

    assert transaction.redirect_uri == CALLBACK
    assert transaction.issued_at == NOW
    assert transaction.expires_at > NOW
    assert transaction.browser_binding_hash == hashlib.sha256(
        BROWSER_BINDING.encode("ascii")
    ).hexdigest()
    assert transaction.browser_binding_hash != BROWSER_BINDING
    assert transaction.state == arguments["state"] == query["state"][0]
    assert transaction.nonce == arguments["nonce"] == query["nonce"][0]
    assert transaction.state != transaction.nonce
    assert len(transaction.code_verifier) >= 43
    assert arguments["code_challenge"] == query["code_challenge"][0] == challenge
    assert "code_verifier" not in authorization_url
    assert "code_challenge_method" in query
    assert arguments["scopes"] == ("openid",)


def test_callback_consumes_transaction_and_exchanges_with_matching_pkce_and_nonce() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        identity = await flow.complete(
            state=transaction.state,
            code="auth-code",
            browser_binding=BROWSER_BINDING,
            now=NOW,
        )
        return identity, transaction, adapter.exchange_arguments, store

    identity, transaction, exchange_arguments, store = asyncio.run(run())

    assert identity is not None
    assert exchange_arguments == {
        "code": "auth-code",
        "redirect_uri": CALLBACK,
        "code_verifier": transaction.code_verifier,
        "expected_nonce": transaction.nonce,
    }
    assert store.transactions == {}


def test_wrong_browser_binding_does_not_consume_or_exchange_transaction() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        with pytest.raises(OidcLoginFlowError) as error:
            await flow.complete(
                state=transaction.state,
                code="auth-code",
                browser_binding="C" * 43,
                now=NOW,
            )
        still_stored = transaction.state in store.transactions
        exchange_calls_before_rightful_callback = adapter.exchange_calls
        identity = await flow.complete(
            state=transaction.state,
            code="auth-code",
            browser_binding=BROWSER_BINDING,
            now=NOW,
        )
        return error.value, still_stored, exchange_calls_before_rightful_callback, identity

    error, still_stored, exchange_calls, identity = asyncio.run(run())

    assert error.reason_code == "transaction_not_found_or_replayed"
    assert still_stored is True
    assert exchange_calls == 0
    assert identity is not None


def test_callback_state_is_one_time_and_replay_is_denied() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        await flow.complete(
            state=transaction.state,
            code="auth-code",
            browser_binding=BROWSER_BINDING,
            now=NOW,
        )
        with pytest.raises(OidcLoginFlowError) as error:
            await flow.complete(
                state=transaction.state,
                code="auth-code",
                browser_binding=BROWSER_BINDING,
                now=NOW,
            )
        return error.value, adapter

    error, adapter = asyncio.run(run())

    assert error.reason_code == "transaction_not_found_or_replayed"
    assert adapter.exchange_calls == 1


def test_expired_transaction_is_consumed_and_never_exchanged() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        with pytest.raises(OidcLoginFlowError) as error:
            await flow.complete(
                state=transaction.state,
                code="auth-code",
                browser_binding=BROWSER_BINDING,
                now=transaction.expires_at,
            )
        return error.value, adapter, store

    error, adapter, store = asyncio.run(run())

    assert error.reason_code == "transaction_expired"
    assert adapter.exchange_calls == 0
    assert store.transactions == {}


@pytest.mark.parametrize(
    ("state", "code", "expected_reason"),
    [
        ("", "auth-code", "state_invalid"),
        ("!" * 43, "auth-code", "state_invalid"),
        ("A" * 43, "", "authorization_code_invalid"),
        ("A" * 43, " code ", "authorization_code_invalid"),
    ],
)
def test_rejects_malformed_callback_inputs_before_store_access(
    state: str, code: str, expected_reason: str
) -> None:
    async def run():
        flow, store, adapter = setup_flow()
        with pytest.raises(OidcLoginFlowError) as error:
            await flow.complete(
                state=state,
                code=code,
                browser_binding=BROWSER_BINDING,
                now=NOW,
            )
        return error.value, store, adapter

    error, store, adapter = asyncio.run(run())

    assert error.reason_code == expected_reason
    assert store.transactions == {}
    assert adapter.exchange_calls == 0


def test_rejects_redirect_uri_tampering_in_stored_transaction() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        store.transactions[transaction.state] = replace(
            transaction,
            redirect_uri="https://attacker.example.test/callback",
        )
        with pytest.raises(OidcLoginFlowError) as error:
            await flow.complete(
                state=transaction.state,
                code="auth-code",
                browser_binding=BROWSER_BINDING,
                now=NOW,
            )
        return error.value, store, adapter

    error, store, adapter = asyncio.run(run())

    assert error.reason_code == "transaction_redirect_uri_mismatch"
    assert store.transactions == {}
    assert adapter.exchange_calls == 0


def test_concurrent_callback_replay_has_exactly_one_winner() -> None:
    async def run():
        flow, store, adapter = setup_flow()
        await flow.begin(browser_binding=BROWSER_BINDING, now=NOW)
        transaction = next(iter(store.transactions.values()))
        results = await asyncio.gather(
            flow.complete(
                state=transaction.state,
                code="auth-code",
                browser_binding=BROWSER_BINDING,
                now=NOW,
            ),
            flow.complete(
                state=transaction.state,
                code="auth-code",
                browser_binding=BROWSER_BINDING,
                now=NOW,
            ),
            return_exceptions=True,
        )
        return results, adapter

    results, adapter = asyncio.run(run())

    assert sum(not isinstance(result, Exception) for result in results) == 1
    assert sum(isinstance(result, OidcLoginFlowError) for result in results) == 1
    assert adapter.exchange_calls == 1


def test_invalid_login_settings_fail_closed() -> None:
    with pytest.raises(ValueError, match="HTTPS"):
        OidcLoginSettings(redirect_uri="http://vdr.example.test/callback")
    with pytest.raises(ValueError, match="include openid"):
        OidcLoginSettings(redirect_uri=CALLBACK, scopes=("profile",))
    with pytest.raises(ValueError, match="TTL"):
        OidcLoginSettings(redirect_uri=CALLBACK, transaction_ttl_seconds=30)
