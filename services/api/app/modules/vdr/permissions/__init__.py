"""Authorization policy primitives for the VDR API.

This module is framework- and database-independent. HTTP routes must call it
with server-resolved identity, membership, room, and document state.
"""

from .policy import (
    Action,
    AuthorizationDecision,
    Document,
    DocumentStatus,
    Membership,
    Principal,
    Role,
    Room,
    authorize,
    authorize_finding,
)

__all__ = [
    "Action",
    "AuthorizationDecision",
    "Document",
    "DocumentStatus",
    "Membership",
    "Principal",
    "Role",
    "Room",
    "authorize",
    "authorize_finding",
]
