"""Real PostgreSQL integration checks; skipped unless an isolated test DSN is set."""

import os
from contextlib import contextmanager
from datetime import datetime, timezone
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from services.api.app.modules.identity.contracts import (
    ExternalIdentityKey,
    MfaEvidence,
    MfaMethod,
    ValidatedExternalIdentity,
)
from services.api.app.modules.identity.postgres_repository import PostgresIdentityRepository
from services.api.app.modules.identity.store import (
    AccountStatus,
    IdentityResolutionDenied,
    resolve_identity,
)


TEST_DSN = os.environ.get("VDR_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DSN,
    reason="Set VDR_TEST_DATABASE_URL to the isolated vdr_identity_test database",
)


@contextmanager
def _test_schema():
    assert TEST_DSN is not None
    db_name = conninfo_to_dict(TEST_DSN).get("dbname")
    if db_name != "vdr_identity_test":
        raise RuntimeError(
            "Refusing integration test: VDR_TEST_DATABASE_URL must target "
            "the dedicated vdr_identity_test database"
        )

    schema_name = f"identity_test_{uuid4().hex}"
    with psycopg.connect(TEST_DSN, autocommit=True) as admin_connection:
        admin_connection.execute(
            sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema_name))
        )

    def connect():
        return psycopg.connect(TEST_DSN, options=f"-c search_path={schema_name}")

    try:
        migration = (
            files("app.modules.identity")
            .joinpath("migrations/0001_identity_schema.sql")
            .read_text()
        )
        with connect() as connection:
            for statement in migration.split(";"):
                statement = statement.strip()
                if not statement or statement.upper() in {"BEGIN", "COMMIT"}:
                    continue
                connection.execute(statement)
        yield connect
    finally:
        with psycopg.connect(TEST_DSN, autocommit=True) as admin_connection:
            admin_connection.execute(
                sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema_name))
            )


def test_postgres_identity_lookup_and_unique_subject_constraint() -> None:
    with _test_schema() as connect:
        user_id = uuid4()
        other_user_id = uuid4()
        key = ExternalIdentityKey(
            issuer="https://idp.example.test/realms/vdr-poc",
            subject="Case-Sensitive-Subject",
        )
        with connect() as connection:
            connection.execute(
                "INSERT INTO vdr_users (id, status) VALUES (%s, %s)",
                (user_id, AccountStatus.ACTIVE.value),
            )
            connection.execute(
                "INSERT INTO vdr_users (id, status) VALUES (%s, %s)",
                (other_user_id, AccountStatus.ACTIVE.value),
            )
            connection.execute(
                "INSERT INTO vdr_external_identities (issuer, subject, user_id) "
                "VALUES (%s, %s, %s)",
                (key.issuer, key.subject, user_id),
            )

        repository = PostgresIdentityRepository(connect)
        identity = ValidatedExternalIdentity(
            key=key,
            authenticated_at=datetime.now(timezone.utc),
            mfa=MfaEvidence(verified=True, method=MfaMethod.TOTP),
        )
        principal = resolve_identity(identity, repository)
        assert principal.user_id == user_id

        assert repository.find_link(
            ExternalIdentityKey(key.issuer, key.subject.lower())
        ) is None

        with pytest.raises(psycopg.errors.UniqueViolation):
            with connect() as connection:
                connection.execute(
                    "INSERT INTO vdr_external_identities (issuer, subject, user_id) "
                    "VALUES (%s, %s, %s)",
                    (key.issuer, key.subject, other_user_id),
                )


def test_postgres_disabled_identity_is_denied() -> None:
    with _test_schema() as connect:
        user_id = uuid4()
        key = ExternalIdentityKey(
            issuer="https://idp.example.test/realms/vdr-poc",
            subject="disabled-user",
        )
        with connect() as connection:
            connection.execute(
                "INSERT INTO vdr_users (id, status) VALUES (%s, %s)",
                (user_id, AccountStatus.DISABLED.value),
            )
            connection.execute(
                "INSERT INTO vdr_external_identities (issuer, subject, user_id) "
                "VALUES (%s, %s, %s)",
                (key.issuer, key.subject, user_id),
            )

        identity = ValidatedExternalIdentity(
            key=key,
            authenticated_at=datetime.now(timezone.utc),
            mfa=MfaEvidence(verified=True, method=MfaMethod.TOTP),
        )
        with pytest.raises(IdentityResolutionDenied) as error:
            resolve_identity(identity, PostgresIdentityRepository(connect))

        assert error.value.reason_code == "account_not_active"
