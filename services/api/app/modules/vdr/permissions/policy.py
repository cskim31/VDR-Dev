"""Pure, deny-by-default VDR authorization policy.

No HTTP route, identity provider, or database integration is present yet. Callers
must resolve all inputs from trusted server-side state; never construct these
objects directly from client-supplied role/tenant/document claims.
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import StrEnum


class Role(StrEnum):
    COMPANY_OWNER = "company_owner"
    ROOM_ADMIN = "room_admin"
    UPLOADER = "uploader"
    INVESTOR_REVIEWER = "investor_reviewer"
    EXTERNAL_REVIEWER = "external_reviewer"
    AUDITOR = "auditor"


class Action(StrEnum):
    VIEW_ROOM = "view_room"
    MANAGE_ROOM = "manage_room"
    MANAGE_MEMBERS = "manage_members"
    CREATE_FOLDER = "create_folder"
    UPLOAD_DRAFT = "upload_draft"
    ADD_VERSION = "add_version"
    PUBLISH_DOCUMENT = "publish_document"
    PREVIEW_DOCUMENT = "preview_document"
    DOWNLOAD_DOCUMENT = "download_document"
    CREATE_QNA = "create_qna"
    READ_QNA = "read_qna"
    READ_AUDIT = "read_audit"
    REQUEST_ANALYSIS = "request_analysis"
    READ_FINDING = "read_finding"


class DocumentStatus(StrEnum):
    QUARANTINED = "quarantined"
    DRAFT = "draft"
    INTERNAL_REVIEW = "internal_review"
    PUBLISHED = "published"
    WITHDRAWN = "withdrawn"
    ARCHIVED = "archived"


@dataclass(frozen=True, slots=True)
class Principal:
    user_id: str
    active: bool = True
    mfa_verified: bool = False


@dataclass(frozen=True, slots=True)
class Room:
    room_id: str
    organization_id: str
    active: bool = True
    nda_required_for_external: bool = True


@dataclass(frozen=True, slots=True)
class Membership:
    user_id: str
    room_id: str
    role: Role
    accepted: bool = False
    revoked: bool = False
    expires_at: datetime | None = None
    nda_accepted: bool = False
    # None means all folders within this room; an empty set grants none.
    allowed_folder_ids: frozenset[str] | None = None


@dataclass(frozen=True, slots=True)
class Document:
    document_id: str
    room_id: str
    folder_id: str
    status: DocumentStatus
    download_enabled: bool = False


@dataclass(frozen=True, slots=True)
class AuthorizationDecision:
    allowed: bool
    reason_code: str


ROLE_ACTIONS: dict[Role, frozenset[Action]] = {
    Role.COMPANY_OWNER: frozenset(Action),
    Role.ROOM_ADMIN: frozenset(Action),
    Role.UPLOADER: frozenset(
        {
            Action.VIEW_ROOM,
            Action.CREATE_FOLDER,
            Action.UPLOAD_DRAFT,
            Action.ADD_VERSION,
            Action.PREVIEW_DOCUMENT,
            Action.CREATE_QNA,
            Action.READ_QNA,
            Action.READ_FINDING,
        }
    ),
    Role.INVESTOR_REVIEWER: frozenset(
        {
            Action.VIEW_ROOM,
            Action.PREVIEW_DOCUMENT,
            Action.DOWNLOAD_DOCUMENT,
            Action.CREATE_QNA,
            Action.READ_QNA,
            Action.READ_FINDING,
        }
    ),
    Role.EXTERNAL_REVIEWER: frozenset(
        {
            Action.VIEW_ROOM,
            Action.PREVIEW_DOCUMENT,
            Action.DOWNLOAD_DOCUMENT,
            Action.CREATE_QNA,
            Action.READ_QNA,
            Action.READ_FINDING,
        }
    ),
    Role.AUDITOR: frozenset({Action.VIEW_ROOM, Action.READ_AUDIT}),
}

# Pilot policy selected by the product owner: all VDR members must use MFA.
MFA_REQUIRED_ROLES = frozenset(Role)
EXTERNAL_ROLES = frozenset({Role.INVESTOR_REVIEWER, Role.EXTERNAL_REVIEWER})
DOCUMENT_ACTIONS = frozenset(
    {
        Action.ADD_VERSION,
        Action.PUBLISH_DOCUMENT,
        Action.PREVIEW_DOCUMENT,
        Action.DOWNLOAD_DOCUMENT,
    }
)


def _deny(reason_code: str) -> AuthorizationDecision:
    return AuthorizationDecision(allowed=False, reason_code=reason_code)


def _allow() -> AuthorizationDecision:
    return AuthorizationDecision(allowed=True, reason_code="allowed")


def _current_time(now: datetime | None) -> datetime:
    current = now if now is not None else datetime.now(timezone.utc)
    if current.tzinfo is None or current.utcoffset() is None:
        raise ValueError("now must be timezone-aware")
    return current


def authorize(
    principal: Principal,
    membership: Membership | None,
    room: Room,
    action: Action,
    *,
    document: Document | None = None,
    folder_id: str | None = None,
    now: datetime | None = None,
) -> AuthorizationDecision:
    """Evaluate a single room-scoped action using trusted server-resolved state.

    The function intentionally returns stable reason codes rather than details
    about another tenant's objects. Request handlers may map most denial codes
    to a uniform 404/403 policy to minimize existence disclosure.
    """
    current = _current_time(now)

    if not principal.active:
        return _deny("account_inactive")
    if membership is None:
        return _deny("membership_required")
    if membership.user_id != principal.user_id or membership.room_id != room.room_id:
        return _deny("scope_mismatch")
    if membership.revoked:
        return _deny("membership_revoked")
    if not membership.accepted:
        return _deny("invitation_not_accepted")
    if membership.expires_at is not None and current >= membership.expires_at:
        return _deny("membership_expired")
    if not room.active:
        return _deny("room_inactive")
    if membership.role in MFA_REQUIRED_ROLES and not principal.mfa_verified:
        return _deny("mfa_required")
    if membership.role in EXTERNAL_ROLES and room.nda_required_for_external and not membership.nda_accepted:
        return _deny("nda_required")
    if membership.role == Role.EXTERNAL_REVIEWER:
        if membership.expires_at is None:
            return _deny("membership_expiry_required")
        if not membership.allowed_folder_ids:
            return _deny("folder_scope_required")
    if action not in ROLE_ACTIONS.get(membership.role, frozenset()):
        return _deny("action_not_permitted")

    if action in DOCUMENT_ACTIONS and document is None:
        return _deny("document_required")
    if document is not None:
        if document.room_id != room.room_id:
            return _deny("scope_mismatch")
        if membership.allowed_folder_ids is not None and document.folder_id not in membership.allowed_folder_ids:
            return _deny("folder_scope_denied")
        if document.status == DocumentStatus.QUARANTINED:
            return _deny("document_unavailable")
        if document.status in {DocumentStatus.WITHDRAWN, DocumentStatus.ARCHIVED}:
            return _deny("document_unavailable")
        if membership.role in EXTERNAL_ROLES and document.status != DocumentStatus.PUBLISHED:
            return _deny("document_not_published")
        if action == Action.PUBLISH_DOCUMENT and document.status != DocumentStatus.INTERNAL_REVIEW:
            return _deny("document_not_ready_to_publish")
        if (
            action == Action.DOWNLOAD_DOCUMENT
            and membership.role in EXTERNAL_ROLES
            and not document.download_enabled
        ):
            return _deny("download_disabled")

    if action in {Action.UPLOAD_DRAFT, Action.CREATE_FOLDER}:
        if membership.role == Role.UPLOADER and not membership.allowed_folder_ids:
            return _deny("folder_scope_required")
        if membership.role == Role.UPLOADER and folder_id is None:
            return _deny("folder_required")
        if folder_id is not None and membership.allowed_folder_ids is not None:
            if folder_id not in membership.allowed_folder_ids:
                return _deny("folder_scope_denied")

    return _allow()


def authorize_finding(
    principal: Principal,
    membership: Membership | None,
    room: Room,
    source_documents: tuple[Document, ...],
    *,
    company_released: bool,
    now: datetime | None = None,
) -> AuthorizationDecision:
    """Authorize derived analysis content against current source-document ACLs.

    External room members see findings only after company release and only while
    they can still preview every cited source document. Empty/unresolved source
    sets fail closed to avoid uncited disclosure.
    """
    if not source_documents:
        return _deny("source_documents_required")

    base = authorize(principal, membership, room, Action.READ_FINDING, now=now)
    if not base.allowed:
        return base
    assert membership is not None

    if membership.role in EXTERNAL_ROLES and not company_released:
        return _deny("finding_not_released")

    for source in source_documents:
        source_access = authorize(
            principal,
            membership,
            room,
            Action.PREVIEW_DOCUMENT,
            document=source,
            now=now,
        )
        if not source_access.allowed:
            return _deny("source_access_denied")

    return _allow()
