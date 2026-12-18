"""PostgreSQL read adapter for provider-neutral identity links.

Connection-pool ownership and lifespan belong to the API composition root. Pass
its connection context-manager factory here; this repository opens no global
connections and never provisions users as a side effect of login.
"""

from collections.abc import Callable
from typing import ContextManager, Protocol
from uuid import UUID

from .contracts import ExternalIdentityKey
from .store import AccountStatus, IdentityLink


class _Cursor(Protocol):
    def fetchone(self) -> tuple[object, ...] | None:
        ...


class _Connection(Protocol):
    def execute(self, query: str, parameters: tuple[str, str]) -> _Cursor:
        ...


_FIND_LINK_SQL = """
SELECT u.id, u.status
FROM vdr_external_identities AS i
JOIN vdr_users AS u ON u.id = i.user_id
WHERE i.issuer = %s AND i.subject = %s
"""


class PostgresIdentityRepository:
    def __init__(
        self,
        connection_factory: Callable[[], ContextManager[_Connection]],
    ) -> None:
        self._connection_factory = connection_factory

    def find_link(self, key: ExternalIdentityKey) -> IdentityLink | None:
        with self._connection_factory() as connection:
            cursor = connection.execute(_FIND_LINK_SQL, (key.issuer, key.subject))
            row = cursor.fetchone()

        if row is None:
            return None

        return IdentityLink(
            internal_user_id=UUID(str(row[0])),
            account_status=AccountStatus(str(row[1])),
        )
