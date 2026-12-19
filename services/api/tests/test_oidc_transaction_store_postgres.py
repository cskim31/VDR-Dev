"""Real PostgreSQL transaction-store checks, isolated by random schema."""

import asyncio
import hashlib
import os
from contextlib import asynccontextmanager, contextmanager
from datetime import datetime, timedelta, timezone
from importlib.resources import files
from uuid import uuid4

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict

from services.api.app.modules.identity.oidc_login_flow import OidcLoginTransaction
from services.api.app.modules.identity.postgres_login_transaction_store import (
    OidcTransactionSecretProtector,
    PostgresOidcLoginTransactionStore,
)


TEST_DSN = os.environ.get("VDR_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(
    not TEST_DSN,
    reason="Set VDR_TEST_DATABASE_URL to the isolated vdr_identity_test database",
)


@contextmanager
def _test_schema():
    assert TEST_DSN is not None
    if conninfo_to_dict(TEST_DSN).get("dbname") != "vdr_identity_test":
        raise RuntimeError(
            "Refusing integration test: VDR_TEST_DATABASE_URL must target "
            "the dedicated vdr_identity_test database"
        )

    schema_name = f"oidc_tx_test_{uuid4().hex}"
    with psycopg.connect(TEST_DSN, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(schema_name)))

    def connect():
        return psycopg.connect(TEST_DSN, options=f"-c search_path={schema_name}")

    @asynccontextmanager
    async def async_connect():
        connection = await psycopg.AsyncConnection.connect(
            TEST_DSN,
            options=f"-c search_path={schema_name}",
        )
        try:
            yield connection
            await connection.commit()
        except Exception:
            await connection.rollback()
            raise
        finally:
            await connection.close()

    try:
        migration_directory = files("app.modules.identity").joinpath("migrations")
        migrations = sorted(
            (item for item in migration_directory.iterdir() if item.name.endswith(".sql")),
            key=lambda item: item.name,
        )
        with connect() as connection:
            for migration_file in migrations:
                migration = "\n".join(
                    line
                    for line in migration_file.read_text().splitlines()
                    if not line.lstrip().startswith("--")
                )
                for statement in migration.split(";"):
                    statement = statement.strip()
                    if not statement or statement.upper() in {"BEGIN", "COMMIT"}:
                        continue
                    connection.execute(statement)
        yield connect, async_connect
    finally:
        with psycopg.connect(TEST_DSN, autocommit=True) as admin:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(schema_name)))


def _transaction(*, now: datetime | None = None, ttl_seconds: int = 300) -> OidcLoginTransaction:
    issued_at = now or datetime.now(timezone.utc)
    binding = "browser-binding-from-a-random-pre-auth-cookie-0001"
    return OidcLoginTransaction(
        state="s" * 43,
        nonce="n" * 43,
        code_verifier="v" * 43,
        browser_binding_hash=hashlib.sha256(binding.encode("ascii")).hexdigest(),
        redirect_uri="https://vdr.example.test/auth/oidc/callback",
        issued_at=issued_at,
        expires_at=issued_at + timedelta(seconds=ttl_seconds),
    )


def _store(async_connect):
    protector = OidcTransactionSecretProtector(
        keys={"test-key-1": b"t" * 32},
        active_key_id="test-key-1",
    )
    return PostgresOidcLoginTransactionStore(
        async_connect,
        secret_protector=protector,
    )


def test_postgres_store_encrypts_secrets_and_consumes_only_for_matching_binding() -> None:
    with _test_schema() as (connect, async_connect):
        transaction = _transaction()
        store = _store(async_connect)
        wrong_binding = hashlib.sha256(b"different-browser-binding").hexdigest()

        async def run():
            await store.save(transaction, ttl_seconds=300)
            wrong_result = await store.consume(
                transaction.state,
                browser_binding_hash=wrong_binding,
            )
            correct_result = await store.consume(
                transaction.state,
                browser_binding_hash=transaction.browser_binding_hash,
            )
            replay_result = await store.consume(
                transaction.state,
                browser_binding_hash=transaction.browser_binding_hash,
            )
            return wrong_result, correct_result, replay_result

        wrong_result, correct_result, replay_result = asyncio.run(run())

        assert wrong_result is None
        assert correct_result == transaction
        assert replay_result is None
        with connect() as connection:
            row = connection.execute(
                "SELECT state_hash, encrypted_secrets FROM vdr_oidc_login_transactions"
            ).fetchone()
        assert row is None  # one-time consume deleted the record

        # A second row lets the test inspect the persisted representation.
        asyncio.run(store.save(transaction, ttl_seconds=300))
        with connect() as connection:
            row = connection.execute(
                "SELECT state_hash, browser_binding_hash, encrypted_secrets "
                "FROM vdr_oidc_login_transactions"
            ).fetchone()
        assert row is not None
        assert bytes(row[0]) == hashlib.sha256(transaction.state.encode("ascii")).digest()
        assert bytes(row[1]) == bytes.fromhex(transaction.browser_binding_hash)
        assert transaction.nonce.encode() not in bytes(row[2])
        assert transaction.code_verifier.encode() not in bytes(row[2])
        assert transaction.state.encode() not in bytes(row[0])


def test_postgres_consume_is_atomic_for_concurrent_callbacks() -> None:
    with _test_schema() as (_, async_connect):
        transaction = _transaction()
        store = _store(async_connect)

        async def run():
            await store.save(transaction, ttl_seconds=300)
            return await asyncio.gather(
                store.consume(
                    transaction.state,
                    browser_binding_hash=transaction.browser_binding_hash,
                ),
                store.consume(
                    transaction.state,
                    browser_binding_hash=transaction.browser_binding_hash,
                ),
            )

        results = asyncio.run(run())

        assert sum(result is not None for result in results) == 1
        assert sum(result is None for result in results) == 1


def test_expired_transactions_are_denied_and_pruned_on_later_save() -> None:
    with _test_schema() as (connect, async_connect):
        now = datetime.now(timezone.utc)
        expired = _transaction(now=now - timedelta(seconds=120), ttl_seconds=60)
        fresh = _transaction(now=now, ttl_seconds=300)
        store = _store(async_connect)
        with connect() as connection:
            connection.execute(
                "INSERT INTO vdr_oidc_login_transactions "
                "(state_hash, browser_binding_hash, key_id, aead_nonce, encrypted_secrets, "
                "redirect_uri, issued_at, expires_at) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                (
                    hashlib.sha256(expired.state.encode("ascii")).digest(),
                    bytes.fromhex(expired.browser_binding_hash),
                    "test-key-1",
                    b"x" * 12,
                    b"y" * 16,
                    expired.redirect_uri,
                    expired.issued_at,
                    expired.expires_at,
                ),
            )

        async def run():
            denied = await store.consume(
                expired.state,
                browser_binding_hash=expired.browser_binding_hash,
            )
            await store.save(fresh, ttl_seconds=300)
            return denied

        assert asyncio.run(run()) is None
        with connect() as connection:
            states = connection.execute(
                "SELECT state_hash FROM vdr_oidc_login_transactions"
            ).fetchall()
        assert len(states) == 1
        assert bytes(states[0][0]) == hashlib.sha256(fresh.state.encode("ascii")).digest()
