# Phase 0B — Security and product decision readiness

**Status:** Planning only. This document organizes decisions needed before protected VDR routes or confidential-data workflows. It does not approve a vendor, legal term, infrastructure choice, or production control.

## Goal

Turn the approved pilot policy into an implementation-ready security and product design while continuing only with non-sensitive scaffolding and synthetic-data tests. The InvestMatch production repository and runtime remain unavailable; no compatibility or integration is assumed.

## Confirmed pilot constraints

- Initial audience: InvestMatch fundraising; only company-approved/authorized materials may be presented to invited investors.
- MFA is mandatory for every VDR member.
- Investor downloads of original files are disabled by default, with company approval per document as the exception.
- Derived reports, summaries, citations, and quotes are sensitive. Re-check current source ACLs on every read and hide results when a source is no longer accessible.
- AI analysis is a separate opt-in capability and cannot grant access that the VDR ACL denies.
- The policy module is framework-independent scaffolding only. Authentication, HTTP routes, persistence, and file handling are not implemented.

## Decisions to close

Record each decision in an ADR or an approved policy document. Label candidates as proposals until the product owner approves them.

### 1. Identity, MFA, sessions, and browser/API boundary

- The product owner accepted managed OIDC plus a same-origin BFF/server-side session as the provisional baseline, with 15-minute idle / 8-hour absolute session targets and identity-provider-only MFA recovery without an app-side bypass. See [`ADR-0005-identity-session-proposal.md`](../decisions/ADR-0005-identity-session-proposal.md). Provider choice, platform compatibility, final timeout/re-authentication rules, and production implementation remain unapproved.
- Select an identity provider and account lifecycle, including recovery, deactivation, and MFA enrollment/reset.
- Define web-to-API trust boundaries, session/token format, storage, expiry, rotation, revocation, and CSRF protections.
- Define how every VDR role is prevented from accessing protected routes without a current MFA assertion.
- Specify authorization failure behavior, rate limits, and security-event logging without leaking tenant/document existence.

### 2. Invitations and membership lifecycle

- The product owner selected a provisional 7-day single-use invitation link; explicit membership expiry for every room member; maximums of internal 365 days, investor 90 days (or room close, whichever comes first), and external reviewer 30 days; and limited role-specific invite authority. See [`ADR-0006-invitation-and-membership-lifecycle.md`](../decisions/ADR-0006-invitation-and-membership-lifecycle.md).
- Before implementation, resolve dual approval for privileged grants/ownership transfer, when membership duration starts, renewal notices, and precise room-close behavior.
- Define reviewer access start/end and how room closure, company changes, or user deactivation revoke access.
- Specify how external reviewers receive narrow folder scopes and mandatory expiry.

### 3. NDA, privacy, retention, and deletion

- Obtain legal review of NDA text, versioning, acceptance evidence, governing entity, and applicable jurisdictions.
- Set retention/deletion schedules by data category, including closed rooms, audit events, derived artifacts, backups, and legal holds.
- Define data-subject requests, export, deletion verification, and incident notification responsibilities.

### 4. AI and derived-data processing

- Keep analysis off by default until explicit company opt-in and required user notices/consent are designed.
- Approve provider, processing region, subprocessors, retention, model-training use, logging, and deletion terms before sending any document content externally.
- Define human review, citation/source lineage, prompt-injection handling, output release approval, cost limits, and failure behavior.
- Require the same live source-ACL checks for every derived-data read; analysis never widens source permissions.

### 5. File pipeline and storage

- Select private object storage, tenant/room key boundaries, encryption/KMS ownership and rotation, backup, and recovery approach.
- Define upload validation, malware scanning, quarantine, safe preview/conversion sandbox, file-size/type limits, and deletion behavior.
- Prevent public object URLs and ensure download authorization is checked immediately before issuing any short-lived delivery capability.

### 6. Operations, audit, and deployment

- Approve hosting region, network boundaries, secrets management, environment separation, logging redaction, monitoring, and incident response.
- Define append-only audit requirements, access reviews, backup restoration tests, vulnerability management, and independent security review.
- Confirm provisional stack/infrastructure assumptions against the actual deployment target; do not claim production compatibility before this review.

## Phase 0B work products

1. Approved ADRs for identity/session/MFA, invitation lifecycle, retention/deletion, and storage/file pipeline.
2. Legal/privacy sign-off for NDA and AI data-processing terms before those workflows are implemented.
3. Updated permission and STRIDE documents reflecting the chosen controls and residual risks.
4. A threat-informed implementation plan covering tenant scoping, deny-by-default behavior, audit, revocation, and failure cases.
5. Synthetic-data test plan for list/search/preview/download, invitation revocation/expiry, and current-source-ACL checks on derived findings.
6. A production readiness checklist with an explicit owner for each blocking action.

## Exit criteria before protected-data implementation

- Product owner approves the decisions above; legal/privacy review is complete where required.
- Identity, persistence, object-storage, and audit boundaries have been reviewed together, including failure modes.
- Authorization integration design demonstrates that all trusted policy inputs are resolved server-side and that every protected request is checked.
- Security test plan includes cross-room/cross-organization denial, MFA failure, invitation expiry/revocation, download opt-in, and source-ACL revocation for derived data.
- No unresolved critical/high threat is accepted without a named owner and explicit risk sign-off.

## Non-goals and safety gate

Until exit criteria are met, do not add production authentication, protected document routes, confidential-data migrations, uploads, real investor/customer documents, or external AI document transmission. Continue only with design work, policy unit tests, and synthetic fixtures. This readiness plan is not a security audit, legal opinion, or production authorization.
