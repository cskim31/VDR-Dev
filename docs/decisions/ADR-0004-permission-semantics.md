# ADR-0004: VDR room-scoped permissions and derived-data authorization

- **Status:** Product policy approved for the initial pilot; API/identity integration pending
- **Date:** 2026-11-10

## Context

`VDR-Dev` is a greenfield scaffold. Current executable code has only health endpoints and no authentication, database, rooms, or documents. The actual InvestMatch application repository is not connected. A conservative authorization model is needed before protected routes are built.

## Approved policy for the initial pilot

1. Roles attach to **room memberships**, not globally to users.
2. FastAPI is the sole authoritative authorization layer; every protected request re-evaluates account, room, membership, invitation, NDA, document publication, and requested action.
3. Deny by default. Inactive/revoked state, quarantined/unpublished document, missing mandatory conditions, or failed policy lookup overrides any role allow.
4. Match/pitch-deck access is separate from DD-room membership.
5. Initial pilot audience is InvestMatch fundraising. Only company-approved/authorized materials may be made available to invited external investors. Actual InvestMatch repository integration remains unverified.
6. Require MFA for every VDR member in the initial pilot.
7. Disable investor downloads of original files by default. A company owner/admin may explicitly permit download per document.
8. Findings, summaries, quotes, citations, and exports are sensitive source-derived data. Store source document/version references and re-authorize against the **current source ACL on every read**.
9. If any cited source is revoked/unpublished or no longer accessible, hide the associated finding/quote by default. Immutable external report snapshots are out of MVP.
10. Folder grants are the initial scope mechanism. Document grants may narrow but cannot widen inherited access in the MVP.
11. Platform support staff have no default customer-document access. Break-glass access remains disabled until separately designed and approved.

## Consequences

- Authorization tests must cover list, preview, download, search, Q&A, reports, citations, invitation expiry/revocation, and source-ACL changes.
- Downloaded/exported files cannot be recalled after delivery. Keep investor downloads disabled by default and document exceptions explicitly.
- A centralized policy service and clear database scope keys must be designed before endpoint implementation.
- Identity provider/session strategy, invitation expiry, retention/deletion, NDA wording/effect, malware scanner, object storage/KMS, and AI data-processing policy remain open.

## Required review before protected routes

The Korean/English permission matrices and STRIDE drafts are in `docs/security/`. Remaining identity, privacy/legal, storage, and AI decisions require approval before protected data routes, migrations, or confidential-data workflows are introduced.
