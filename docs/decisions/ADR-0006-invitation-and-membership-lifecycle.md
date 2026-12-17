# ADR-0006: Invitation and room-membership lifecycle

- **Status:** Provisional pilot direction accepted by the product owner; implementation and legal/platform review pending
- **Date:** 2026-11-10
- **Scope:** Product-policy proposal. No invitation endpoint, email delivery, token store, database schema, or membership workflow is implemented.

## Context

The VDR policy requires room-scoped membership, mandatory MFA for every VDR member, NDA acceptance for external members when required, narrow folder grants and short access periods for external reviewers, and deny-by-default authorization. Invitation and membership lifetimes must be defined before protected routes are designed. The actual InvestMatch identity/email platform and deployment are not connected or verified.

## Accepted provisional pilot direction

1. **Invitation-link lifetime:** A single-use invitation link expires **7 calendar days** after issuance. Store only a cryptographic hash of a high-entropy random token; never log or persist the raw token in audit records.
2. **Scope binding:** Resolve the token only to the server-side invitation record. Bind that record to the intended verified email, organization, room, role, folder scope, inviter, issue time, expiry, and current state. Do not trust role, room, or organization values carried in client-editable URL fields.
3. **Acceptance gates:** Accept only after authenticating through the selected IdP, verifying the account email matches the invitation, confirming mandatory MFA, and recording NDA acceptance when required. Activate membership only after all required checks succeed.
4. **Single-use and resend:** Acceptance, expiry, or revocation permanently invalidates the pending token. Resending an invitation revokes the previous token and creates a fresh token with a fresh 7-day validity period. A company owner/admin with the relevant room permission may revoke a pending invitation.
5. **Explicit membership expiry and provisional maximums:** Every room membership must have a server-side expiration timestamp selected by the authorized company owner/admin when access is granted; no membership is open-ended by default. The product owner selected provisional maximums of **365 days for internal company members**, **90 days for investor reviewers**, and **30 days for external reviewers**. Investor access must end no later than the fundraising room's close date. External reviewers require narrow folder scope and an explicitly set, shorter access window. Time origin and notice timing remain subject to platform and security review.
6. **Expiry, revocation, and renewal:** Membership expiry and revocation must be re-checked on every protected request and take effect immediately in authorization. Revoke associated sessions and stop issuing new download capabilities. Renewal requires an explicit new company decision and an auditable event; it must not silently extend an expired membership.
7. **Audit and privacy:** Record inviter, invitee identity, room/scope, role, issue/expiry/accept/revoke/renew events, and the policy result. Never record raw invitation tokens. Keep email contents minimal and do not include confidential document names or data.
8. **Enumeration resistance:** Responses and rate limits must not reveal whether an email, room, or invitation exists to an unauthenticated requester. Invitation acceptance failures should be safe, generic, and auditable without storing secrets.

### Role-specific invitation authority (provisional)

- Company owners and room admins may invite only within their authorized room scope.
- Room admins may invite Uploader, Investor Reviewer, and External Reviewer memberships. They may not grant or invite Company Owner or Room Admin privileges.
- Only a Company Owner may grant/change Room Admin privileges. Ownership transfer is a separate, explicitly authorized and audited process—not a regular invite.
- Uploaders, investors, external reviewers, auditors, and platform support staff have no invite authority by default.
- All grants and renewals are subject to existing room, role, folder-scope, MFA, NDA, and expiry policy checks.

## Decisions still open

- Verify whether the selected managed OIDC provider supports reliable verified-email, MFA assurance, deactivation, and recovery signals required for invite acceptance.
- Decide whether dual approval is required for privileged role grants or ownership transfer.
- Define whether membership duration starts at invitation issuance or acceptance, renewal-notice timing, and precise behavior when the fundraising room closes.
- Confirm invitation email provider, delivery-region/privacy terms, abuse controls, and message-retention requirements.
- Review NDA wording, versioning, and required acceptance evidence with legal counsel.
- Decide the exact session invalidation mechanism and propagation SLA after revocation; no implementation or numeric SLA is approved.

## Required tests before implementation

Use synthetic accounts and mail sinks to test: expired/replayed/revoked token denial; resend invalidating the old token; mismatched or unverified email; missing MFA; required NDA not accepted; tampered room/role/scope values; expired or revoked membership; renewal audit; immediate session/revocation behavior; and non-disclosing rate-limited responses. Assert that raw invitation tokens never appear in logs or audit records.

## Consequences and gate

The proposal favors short-lived, single-use invitations and explicit membership end dates, increasing administrative work in exchange for bounded access. Before implementation, review these provisional rules against the actual platform and legal requirements, resolve the remaining questions above, update the threat model, and design trusted server-side persistence. This ADR does not authorize production invitations, protected routes, or real investor/customer data.
