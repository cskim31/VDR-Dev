# InvestMatch VDR Permission Model (Proposal)

- **Status:** Product decisions confirmed; unit policy implementation in progress; auth/DB/HTTP integration not implemented
- **Scope:** Future restricted VDR pilot
- **Principles:** deny by default, server-side authorization on every request, separate organization/room/document boundaries

> This document does not describe live authorization behavior. The current API has only a health endpoint. Do not treat this matrix as a security guarantee until identity, storage, runtime, and tests exist.

## 1. Users and roles

Roles attach to a **room membership**, not globally to a user. A person may hold different roles in different rooms. Platform operators/support staff have no default customer-document access; do not add break-glass access until approval, time limit, reason, and audit procedures are designed.

| Role | Scope/responsibility | Default restrictions |
|---|---|---|
| Company Owner | Create/close rooms for the company's projects; assign admins; manage members/permissions; approve materials | Ownership transfer requires explicit confirmation/reauthentication; all changes audited |
| Room Admin | Manage room folders, members, materials, and Q&A | Cannot transfer company ownership or delete audit records |
| Uploader | Upload drafts and add versions in assigned folders; add internal notes | Cannot publish externally, invite users, elevate roles, or alter audit settings |
| Investor Reviewer | View explicitly published materials, download only when permitted, submit questions | Cannot upload/invite/change permissions; cannot see other investors' private activity/materials |
| External Reviewer | Review narrow legal/accounting folders for a short period | Narrow scope and expiry required; no other-investor information |
| Auditor | Read-only review of configuration/access events | No document body/preview/download by default |

## 2. Permission matrix (MVP proposal)

`✓` allow, `Conditional` allow only for an assigned scope/after approval, `—` deny by default. Every allow remains subject to account/room state and publication state.

| Action | Company Owner | Room Admin | Uploader | Investor Reviewer | External Reviewer | Auditor |
|---|---:|---:|---:|---:|---:|---:|
| View room summary/settings | ✓ | ✓ | Conditional | Conditional | Conditional | Conditional (metadata only) |
| Create/close room | ✓ | Conditional (close restricted) | — | — | — | — |
| Invite/revoke/assign role | ✓ | ✓ | — | — | — | — |
| Create/edit folder | ✓ | ✓ | Conditional (assigned folders) | — | — | — |
| Upload draft | ✓ | ✓ | ✓ (assigned folder) | — | — | — |
| Add document version | ✓ | ✓ | ✓ (assigned document) | — | — | — |
| Approve publish/unpublish | ✓ | ✓ | — | — | — | — |
| Preview published document | ✓ | ✓ | ✓ | Conditional (permitted document) | Conditional (assigned document) | — |
| Download original | ✓ | ✓ | Conditional | Conditional (per-document) | Conditional (per-document) | — |
| Create Q&A question | ✓ | ✓ | ✓ | ✓ (as room member) | ✓ (as room member) | — |
| Read Q&A | ✓ | ✓ | ✓ | Conditional (visibility scope) | Conditional (visibility scope) | — |
| Read audit events | ✓ | ✓ (room scope) | — | — | — | Conditional (read-only) |
| Delete/alter audit events | — | — | — | — | — | — |
| Request/access analysis | Conditional (explicit request/consent) | Conditional (explicit request/consent) | — | — (only approved released findings) | — | — |

## 3. Authorization checks on every request

The API re-evaluates current state for every list, metadata, preview, download, search, Q&A, report, and citation request. A previously successful request or known URL is not a permission.

```text
Authenticate principal
  → check active account / required MFA
  → verify room exists and is active (minimize existence disclosure to unauthorized callers)
  → verify accepted, unexpired, unrevoked membership
  → verify NDA version acceptance if required by room policy
  → verify organization/project/room/document ownership relationships
  → verify document version is reviewed and published
  → verify explicit action grant (view/download/upload/manage)
  → re-check source-document permissions when derived content is requested
  → allow and record audit event; otherwise deny
```

### Precedence and inheritance rules

1. **Deny by default:** no explicit permission or inability to resolve policy means deny.
2. Inactive account, closed room, expired/revoked invitation, missing required NDA, unpublished/quarantined/scanner-failed document overrides any role allow.
3. If organization/room boundaries fail, do not evaluate folder/document ACLs.
4. For MVP, prefer room membership plus folder-scoped grants over broad ACL exceptions. Document grants may **narrow** parent-folder access but cannot expand it.
5. Investor cohorts require membership/visibility history. Q&A defaults to the asker and company staff; sharing with all investors requires explicit company approval.
6. Matching, profile visibility, or pitch-deck access never upgrades to DD-room membership.

## 4. Session, invitation, and document state policy (pilot defaults)

- Investors must sign in with a verified email; no public-link-only document delivery.
- Require MFA for every VDR member in the initial pilot (company owners, admins, uploaders, investors, external reviewers, and auditors). The identity provider and session mechanism remain a separate decision.
- Invitations should use single-use, expiring, revocable tokens and be bound to the invited account/email where feasible. Never store or log the raw token.
- Suggested file states: `quarantined → draft → internal_review → published → withdrawn/archived`. Failed or processing files remain unavailable to outsiders.
- Revocation/room closure denies subsequent API requests immediately. Since signed URLs can be hard to revoke instantly, begin with downloads disabled by default and evaluate API-proxied delivery.

## 5. Derived permissions for reports, summaries, and citations

AI findings, summaries, quotes, and exports are sensitive derivatives of the source documents.

- Store source document IDs and immutable version IDs on each finding.
- On every investor render of a finding/quote, the API re-checks current access to **all cited source documents**.
- If any source is revoked, unpublished, or narrowed, hide the associated finding/quote by default (minimize even existence disclosure).
- Investor downloads of original files are disabled by default. A company owner/admin must explicitly enable downloads for a specific document. Downloaded copies cannot be recalled; communicate that limitation.
- Product decision: the initial pilot re-checks current source ACLs. If source access is revoked or a source is unpublished, hide the associated finding/quote by default. Immutable released report snapshots are out of MVP.

## 6. Required authorization tests

- Deny unauthenticated users on every protected route.
- Deny cross-company IDs for list/view/preview/download/search/Q&A/report.
- Deny same-company users without room membership.
- Deny investors who are matched but not invited to the room.
- Deny before invite acceptance and after expiry, revocation, account deactivation, room closure, or required NDA omission.
- Uploader may upload but cannot publish, invite, or elevate permissions.
- Independently test preview vs original download permission.
- Investor B cannot access Investor A's Q&A or report by changing URL/object IDs.
- After source ACL revocation, re-authorize reports, summaries, quotes, and search results.
- Audit view/permission changes without logging document body, invitation secrets, or NDA text.

## 7. Confirmed pilot decisions and remaining questions

1. First pilot: InvestMatch fundraising; only company-approved/authorized materials may be invited to external investors.
2. Require MFA for all VDR members.
3. Default investor original-file downloads to disabled; allow only by explicit per-document company approval.
4. Re-check live source ACLs on every report/finding/citation read; hide derived content when source access is revoked. No immutable report snapshots in MVP.
5. Invitation expiry, post-close retention/deletion, NDA wording/effect, and identity provider remain open.

**Confirmed pilot defaults:** InvestMatch fundraising; MFA for all room members; approved/authorized materials only; original-file downloads disabled by default with per-document exceptions; no external analysis release before company approval; live ACL checks for every derived finding/quote. Invitation expiry, retention, NDA, and identity-provider details remain undecided.
