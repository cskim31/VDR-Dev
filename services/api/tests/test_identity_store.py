from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import UUID

import pytest

from services.api.app.modules.identity.contracts import (
    ExternalIdentityKey,
    MfaEvidence,
    MfaMethod,
    ValidatedExternalIdentity,
)
from services.api.app.modules.identity.postgres_repository import PostgresIdentityRepository
from services.api.app.modules.identity.store import (
    AccountStatus,
    IdentityLink,
    IdentityResolutionDenied,
    resolve_identity,
)


NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)
USER_ID = UUID("e1d190c8-3fda-4b10-8de0-a2a6b52756f1")
KEY = ExternalIdentityKey(
    issuer="https://idp.example.test/realms/vdr-poc",
    subject="Case-Sensitive-Subject",
)


class FakeIdentityRepository:
    def __init__(self, link: IdentityLink | None) -> None:
        self.link = link
        self.lookups: list[ExternalIdentityKey] = []

    def find_link(self, key: ExternalIdentityKey) -> IdentityLink | None:
        self.lookups.append(key)
        return self.link


def _identity(*, mfa_verified: bool = True) -> ValidatedExternalIdentity:
    return ValidatedExternalIdentity(
        key=KEY,
        authenticated_at=NOW,
        mfa=MfaEvidence(
            verified=mfa_verified,
            method=MfaMethod.TOTP if mfa_verified else None,
        ),
    )


def test_active_link_resolves_to_stable_internal_user_id() -> None:
    repository = FakeIdentityRepository(IdentityLink(USER_ID, AccountStatus.ACTIVE))

    principal = resolve_identity(_identity(), repository)

    assert principal.user_id == USER_ID
    assert principal.mfa_verified is True
    assert principal.mfa_method is MfaMethod.TOTP
    assert principal.authenticated_at == NOW
    assert repository.lookups == [KEY]


def test_mfa_is_rejected_before_identity_lookup() -> None:
    repository = FakeIdentityRepository(IdentityLink(USER_ID, AccountStatus.ACTIVE))

    with pytest.raises(IdentityResolutionDenied) as error:
        resolve_identity(_identity(mfa_verified=False), repository)

    assert error.value.reason_code == "mfa_required"
    assert repository.lookups == []


def test_unknown_external_identity_is_not_auto_provisioned() -> None:
    repository = FakeIdentityRepository(None)

    with pytest.raises(IdentityResolutionDenied) as error:
        resolve_identity(_identity(), repository)

    assert error.value.reason_code == "identity_not_enrolled"
    assert repository.lookups == [KEY]


@pytest.mark.parametrize("status", [AccountStatus.PENDING, AccountStatus.DISABLED])
def test_non_active_account_is_denied(status: AccountStatus) -> None:
    repository = FakeIdentityRepository(IdentityLink(USER_ID, status))

    with pytest.raises(IdentityResolutionDenied) as error:
        resolve_identity(_identity(), repository)

    assert error.value.reason_code == "account_not_active"


class FakeCursor:
    def __init__(self, row: tuple[object, object] | None) -> None:
        self.row = row

    def fetchone(self) -> tuple[object, object] | None:
        return self.row


class FakeConnection:
    def __init__(self, row: tuple[object, object] | None) -> None:
        self.row = row
        self.statement: str | None = None
        self.parameters: tuple[str, str] | None = None

    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        return None

    def execute(self, statement: str, parameters: tuple[str, str]) -> FakeCursor:
        self.statement = statement
        self.parameters = parameters
        return FakeCursor(self.row)


@contextmanager
def _connection_factory(connection: FakeConnection):
    yield connection


def test_postgres_repository_uses_parameterized_exact_issuer_subject_lookup() -> None:
    connection = FakeConnection((USER_ID, "active"))
    repository = PostgresIdentityRepository(lambda: _connection_factory(connection))

    result = repository.find_link(KEY)

    assert result == IdentityLink(USER_ID, AccountStatus.ACTIVE)
    assert connection.parameters == (KEY.issuer, KEY.subject)
    assert connection.statement is not None
    assert "%s" in connection.statement
    assert "email" not in connection.statement.lower()


def test_postgres_repository_returns_none_for_unlinked_identity() -> None:
    connection = FakeConnection(None)
    repository = PostgresIdentityRepository(lambda: _connection_factory(connection))

    assert repository.find_link(KEY) is None
