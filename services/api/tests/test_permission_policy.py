from dataclasses import replace
from datetime import datetime, timedelta, timezone

import pytest

from services.api.app.modules.vdr.permissions import (
    Action,
    Document,
    DocumentStatus,
    Membership,
    Principal,
    Role,
    Room,
    authorize,
    authorize_finding,
)

NOW = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def room() -> Room:
    return Room(room_id="room-a", organization_id="company-a", active=True)


@pytest.fixture
def investor() -> Principal:
    return Principal(user_id="investor-1", active=True, mfa_verified=True)


@pytest.fixture
def investor_membership() -> Membership:
    return Membership(
        user_id="investor-1",
        room_id="room-a",
        role=Role.INVESTOR_REVIEWER,
        accepted=True,
        nda_accepted=True,
    )


@pytest.fixture
def published_document() -> Document:
    return Document(
        document_id="doc-a",
        room_id="room-a",
        folder_id="finance",
        status=DocumentStatus.PUBLISHED,
        download_enabled=False,
    )


def test_investor_can_preview_published_document_with_current_grant(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
    published_document: Document,
) -> None:
    decision = authorize(
        investor,
        investor_membership,
        room,
        Action.PREVIEW_DOCUMENT,
        document=published_document,
        now=NOW,
    )

    assert decision.allowed
    assert decision.reason_code == "allowed"


def test_mfa_is_required_for_every_room_member(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
) -> None:
    decision = authorize(
        replace(investor, mfa_verified=False),
        investor_membership,
        room,
        Action.VIEW_ROOM,
        now=NOW,
    )

    assert not decision.allowed
    assert decision.reason_code == "mfa_required"


def test_download_is_denied_by_default_but_explicit_document_allow_works(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
    published_document: Document,
) -> None:
    denied = authorize(
        investor,
        investor_membership,
        room,
        Action.DOWNLOAD_DOCUMENT,
        document=published_document,
        now=NOW,
    )
    allowed = authorize(
        investor,
        investor_membership,
        room,
        Action.DOWNLOAD_DOCUMENT,
        document=replace(published_document, download_enabled=True),
        now=NOW,
    )

    assert denied.reason_code == "download_disabled"
    assert allowed.allowed


def test_match_only_or_missing_room_membership_is_denied(
    investor: Principal,
    room: Room,
) -> None:
    decision = authorize(investor, None, room, Action.VIEW_ROOM, now=NOW)

    assert decision.reason_code == "membership_required"


def test_membership_for_another_room_is_denied(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
) -> None:
    decision = authorize(
        investor,
        replace(investor_membership, room_id="room-b"),
        room,
        Action.VIEW_ROOM,
        now=NOW,
    )

    assert decision.reason_code == "scope_mismatch"


def test_unaccepted_expired_or_revoked_membership_is_denied(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
) -> None:
    cases = [
        (replace(investor_membership, accepted=False), "invitation_not_accepted"),
        (replace(investor_membership, revoked=True), "membership_revoked"),
        (replace(investor_membership, expires_at=NOW), "membership_expired"),
    ]

    for membership, expected in cases:
        decision = authorize(investor, membership, room, Action.VIEW_ROOM, now=NOW)
        assert decision.reason_code == expected


def test_required_nda_is_checked_before_external_access(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
) -> None:
    decision = authorize(
        investor,
        replace(investor_membership, nda_accepted=False),
        room,
        Action.VIEW_ROOM,
        now=NOW,
    )

    assert decision.reason_code == "nda_required"


def test_non_published_and_quarantined_documents_are_not_visible_to_investors(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
    published_document: Document,
) -> None:
    for status in (DocumentStatus.DRAFT, DocumentStatus.INTERNAL_REVIEW, DocumentStatus.QUARANTINED):
        decision = authorize(
            investor,
            investor_membership,
            room,
            Action.PREVIEW_DOCUMENT,
            document=replace(published_document, status=status),
            now=NOW,
        )
        assert not decision.allowed


def test_uploader_cannot_publish_or_manage_members() -> None:
    uploader = Principal(user_id="uploader", active=True, mfa_verified=True)
    membership = Membership(
        user_id="uploader",
        room_id="room-a",
        role=Role.UPLOADER,
        accepted=True,
    )
    room = Room(room_id="room-a", organization_id="company-a")
    document = Document(
        document_id="doc-draft",
        room_id="room-a",
        folder_id="finance",
        status=DocumentStatus.INTERNAL_REVIEW,
    )

    publish = authorize(
        uploader,
        membership,
        room,
        Action.PUBLISH_DOCUMENT,
        document=document,
        now=NOW,
    )
    invite = authorize(uploader, membership, room, Action.MANAGE_MEMBERS, now=NOW)

    assert publish.reason_code == "action_not_permitted"
    assert invite.reason_code == "action_not_permitted"


def test_uploader_requires_an_assigned_folder_for_upload_and_folder_creation() -> None:
    principal = Principal(user_id="uploader", active=True, mfa_verified=True)
    base = Membership(
        user_id="uploader",
        room_id="room-a",
        role=Role.UPLOADER,
        accepted=True,
        allowed_folder_ids=frozenset({"finance"}),
    )
    room = Room(room_id="room-a", organization_id="company-a")

    allowed = authorize(
        principal,
        base,
        room,
        Action.UPLOAD_DRAFT,
        folder_id="finance",
        now=NOW,
    )
    missing_scope = authorize(
        principal,
        replace(base, allowed_folder_ids=None),
        room,
        Action.UPLOAD_DRAFT,
        folder_id="finance",
        now=NOW,
    )
    missing_folder = authorize(
        principal, base, room, Action.UPLOAD_DRAFT, now=NOW
    )
    out_of_scope = authorize(
        principal,
        base,
        room,
        Action.CREATE_FOLDER,
        folder_id="legal",
        now=NOW,
    )

    assert allowed.allowed
    assert missing_scope.reason_code == "folder_scope_required"
    assert missing_folder.reason_code == "folder_required"
    assert out_of_scope.reason_code == "folder_scope_denied"


def test_external_reviewer_requires_expiry_and_narrow_folder_scope(
    room: Room,
    published_document: Document,
) -> None:
    principal = Principal(user_id="counsel", active=True, mfa_verified=True)
    base = Membership(
        user_id="counsel",
        room_id="room-a",
        role=Role.EXTERNAL_REVIEWER,
        accepted=True,
        nda_accepted=True,
    )

    missing_expiry = authorize(principal, base, room, Action.VIEW_ROOM, now=NOW)
    missing_folder_scope = authorize(
        principal,
        replace(base, expires_at=NOW + timedelta(days=3)),
        room,
        Action.VIEW_ROOM,
        now=NOW,
    )
    scoped = authorize(
        principal,
        replace(
            base,
            expires_at=NOW + timedelta(days=3),
            allowed_folder_ids=frozenset({"finance"}),
        ),
        room,
        Action.PREVIEW_DOCUMENT,
        document=published_document,
        now=NOW,
    )

    assert missing_expiry.reason_code == "membership_expiry_required"
    assert missing_folder_scope.reason_code == "folder_scope_required"
    assert scoped.allowed


def test_folder_scoped_membership_cannot_escape_assigned_folders(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
    published_document: Document,
) -> None:
    scoped = replace(investor_membership, allowed_folder_ids=frozenset({"legal"}))
    decision = authorize(
        investor,
        scoped,
        room,
        Action.PREVIEW_DOCUMENT,
        document=published_document,
        now=NOW,
    )

    assert decision.reason_code == "folder_scope_denied"


def test_external_reviewer_requires_explicit_narrow_folder_scope(
    room: Room,
    published_document: Document,
) -> None:
    principal = Principal(user_id="counsel", active=True, mfa_verified=True)
    base = Membership(
        user_id="counsel",
        room_id="room-a",
        role=Role.EXTERNAL_REVIEWER,
        accepted=True,
        nda_accepted=True,
        expires_at=NOW + timedelta(days=3),
    )
    unscoped = authorize(principal, base, room, Action.VIEW_ROOM, now=NOW)
    scoped = authorize(
        principal,
        replace(base, allowed_folder_ids=frozenset({"finance"})),
        room,
        Action.PREVIEW_DOCUMENT,
        document=published_document,
        now=NOW,
    )

    assert unscoped.reason_code == "folder_scope_required"
    assert scoped.allowed


def test_document_from_another_room_is_denied(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
    published_document: Document,
) -> None:
    decision = authorize(
        investor,
        investor_membership,
        room,
        Action.PREVIEW_DOCUMENT,
        document=replace(published_document, room_id="room-b"),
        now=NOW,
    )

    assert decision.reason_code == "scope_mismatch"


def test_company_owner_must_have_matching_membership_and_mfa() -> None:
    owner = Principal(user_id="owner", active=True, mfa_verified=True)
    membership = Membership(
        user_id="owner",
        room_id="room-a",
        role=Role.COMPANY_OWNER,
        accepted=True,
    )
    room = Room(room_id="room-a", organization_id="company-a")

    assert authorize(owner, membership, room, Action.MANAGE_ROOM, now=NOW).allowed
    assert authorize(
        replace(owner, mfa_verified=False), membership, room, Action.MANAGE_ROOM, now=NOW
    ).reason_code == "mfa_required"


def test_inactive_account_or_room_fails_closed(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
) -> None:
    assert authorize(
        replace(investor, active=False), investor_membership, room, Action.VIEW_ROOM, now=NOW
    ).reason_code == "account_inactive"
    assert authorize(
        investor, investor_membership, replace(room, active=False), Action.VIEW_ROOM, now=NOW
    ).reason_code == "room_inactive"


def test_external_findings_require_company_release_and_current_source_access(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
    published_document: Document,
) -> None:
    unreleased = authorize_finding(
        investor,
        investor_membership,
        room,
        (published_document,),
        company_released=False,
        now=NOW,
    )
    released = authorize_finding(
        investor,
        investor_membership,
        room,
        (published_document,),
        company_released=True,
        now=NOW,
    )
    revoked_source = authorize_finding(
        investor,
        investor_membership,
        room,
        (replace(published_document, status=DocumentStatus.WITHDRAWN),),
        company_released=True,
        now=NOW,
    )

    assert unreleased.reason_code == "finding_not_released"
    assert released.allowed
    assert revoked_source.reason_code == "source_access_denied"


def test_findings_without_resolved_sources_fail_closed(
    investor: Principal,
    investor_membership: Membership,
    room: Room,
) -> None:
    decision = authorize_finding(
        investor,
        investor_membership,
        room,
        (),
        company_released=True,
        now=NOW,
    )

    assert decision.reason_code == "source_documents_required"


def test_naive_clock_values_are_rejected() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        authorize(
            Principal(user_id="user", mfa_verified=True),
            Membership(user_id="user", room_id="room-a", role=Role.COMPANY_OWNER, accepted=True),
            Room(room_id="room-a", organization_id="company-a"),
            Action.VIEW_ROOM,
            now=NOW.replace(tzinfo=None),
        )
