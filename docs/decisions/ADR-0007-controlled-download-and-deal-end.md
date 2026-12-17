# ADR-0007: Controlled downloads and deal-end handling

- **Status:** Product-policy direction accepted; legal, platform, storage, and implementation review pending
- **Date:** 2026-11-10
- **Scope:** VDR only. This ADR does not specify or implement integrations with non-VDR application services, AI systems, or private application APIs.

## Context

The VDR must support investor internal-committee (IC) reporting while limiting distribution of confidential source documents. Investors may need approved reporting material before a term sheet is signed; making signed-term-sheet status a universal download prerequisite could obstruct legitimate diligence. At the same time, once a file is downloaded, the VDR cannot reliably recall or erase copies on recipient devices.

The current repository remains a greenfield scaffold. This ADR records product policy only; it does not assert that download, viewer, identity, storage, approval, revocation, or deletion controls are implemented.

## Accepted product-policy direction

### 1. Keep the VDR authorization gate

Before any protected preview, report read, or download, the server must resolve and check current trusted state, including active account, MFA, accepted/non-revoked/non-expired room membership, room and folder scope, document/version publication status, and NDA acceptance where required. Client-provided role, organization, room, or document claims are not authoritative.

### 2. Separate IC reporting material from source documents

- Investors may request a company-curated IC/reporting pack before a term sheet is signed when they have valid room access and have satisfied applicable NDA and membership conditions. A signed term sheet is not a universal prerequisite for requesting such a pack.
- The company approves the contents and intended recipients before the pack is downloadable. Include only information needed for the stated investment-review purpose; redact or omit unnecessary sensitive source details.
- An IC pack is sensitive derived data, not a lower-sensitivity copy by default. Preserve source/version provenance and apply current source ACL/publication checks to every online read and before generating or issuing a download.
- Downloading a report pack does not confer access to its underlying source documents or widen any VDR permissions.

### 3. Default-deny original downloads

- Original source files remain preview-only by default for investor reviewers.
- A download exception is explicit and scoped to an approved document/version and recipient or recipient group; room-wide or bulk permission is not implied.
- The request records the stated purpose and requested scope. A company-authorized approver reviews the request and contents before allowing delivery. The exact approver role and delegation boundary must be finalized before implementation.
- For reports and original files, use visible recipient/date watermarking where technically suitable, short-lived scoped delivery capabilities, and server-side audit records. Every redemption of a not-yet-used delivery capability must re-check current membership and source ACL and fail closed if that check is unavailable. A direct object-storage URL that can be redeemed without this live check is prohibited unless revocation upon membership/source-ACL change is enforced and tested. Use an authorization-enforcing delivery gateway/streaming path when storage cannot provide that guarantee. Do not use covert tracking. A watermark is a deterrent/provenance aid, not copy prevention.
- A protected viewer may disable ordinary download/print controls. Any operating-system screenshot blocking is defense-in-depth only, must be evaluated for supported clients and accessibility, and must not be represented as a universal guarantee. Camera capture remains possible.

### 4. Use clear approval assurance levels

- All VDR members continue to require MFA.
- Use the user-facing labels **Standard approval** and **Enhanced approval**, not terminology that implies Google-style two-step sign-in is a second human approver.
- Enhanced approval requires fresh authentication or equivalent step-up verification, a clear review of the target and effect, and an auditable decision. A company may add an independent human approver for selected actions. Authentication by one person is not equivalent to approval by two distinct people.
- The action-to-level matrix, supported re-authentication method, optional second-approver policy, and applicable company settings remain to be specified.

### 5. Revoke a failed investor relationship narrowly

- When negotiations with an investor firm end, the company may immediately revoke that firm's reviewer memberships in the relevant room. Do not disable the firm's account globally or revoke other investor firms' memberships unless separately instructed.
- Revocation must deny subsequent VDR requests for documents, Q&A, and source-derived findings for that room; make all outstanding, not-yet-redeemed download capabilities unusable; and be recorded as an auditable membership event. A previously issued bearer link must not continue delivering a file after membership or source-ACL revocation. Files already delivered remain outside server-side recall; stopping an in-progress transfer depends on the delivery design.
- Re-check current membership and source ACL on every protected request. Do not rely only on a long-lived session claim or cached derived result.
- Preserve company-owned source records and server-side audit history according to the approved retention policy. Revocation does not mean room-wide closure or automatic destruction of the company's source documents.

### 6. Make post-termination handling contractual, not a false technical promise

- Download authorization must be conditioned on an appropriately reviewed agreement limiting use to the approved investment-review purpose, restricting onward disclosure to authorized recipients, and requiring use to stop when the deal ends.
- The agreement should require return or destruction of controlled copies and relevant derivatives, plus an authorized recipient's written completion confirmation, within a contractually defined period. The period and attestation method are not yet selected.
- Define narrow exceptions for legal/regulatory retention and immutable backup media. Retained copies must be access-restricted, not used or disclosed for another purpose, and deleted when the retention obligation or backup cycle ends, subject to legal review.
- Do not add a punitive or fixed-penalty term by default. Any remedies, damages, indemnities, injunction language, or retention obligations require jurisdiction- and contract-specific legal review.
- A VDR cannot technically verify deletion from unmanaged recipient devices or recall a file already downloaded. The system must not claim otherwise.

## Consequences

- Model IC packs separately from immutable source-document versions and retain provenance for included information.
- A download approval record should be scoped to the room, requesting organization, named recipient(s) or group, object/version set, purpose, decision maker, terms version, and expiry. Avoid logging document contents, secrets, or raw delivery tokens.
- Online reads, delivery issuance, and every delivery-capability redemption require live authorization. Any delivery link must be private, narrowly scoped, and short-lived; it must not bypass authorization at redemption. If storage cannot revoke outstanding direct URLs after authorization changes, use an authorization-checking delivery gateway rather than expose those URLs.
- Deal-end revocation must be per investor firm and room, not a broad room/account shutdown. Already delivered copies remain outside technical revocation.
- Legal wording, retention exceptions, and investor communications require review before confidential-data workflows are enabled.

## Open items before implementation

1. Define which company role may approve IC packs and original-download exceptions, and whether delegation is permitted.
2. Specify request, approval, recipient-acknowledgment, link lifetime, re-download, and bulk-download behavior.
3. Set the contractual destruction/return window and written attestation format; review legal/regulatory backup-retention exceptions.
4. Define the source/version model and how IC-pack sections inherit source ACL and revocation.
5. Evaluate viewer screenshot/print protections, accessibility, browser/device compatibility, and residual capture risk.
6. Define the delivery gateway/storage integration, revocation propagation target, in-progress transfer behavior, and fail-closed response when live authorization cannot be checked.
7. Finalize the Standard/Enhanced action matrix and optional distinct-person approval settings.

## Implementation gate

No protected download, IC-pack, external viewer, approval, or confidential-document route is authorized by this ADR alone. Before implementation, complete the open items, threat-model the delivery path, review terms with counsel, and test with synthetic accounts and documents. This ADR makes no production-readiness or legal-enforceability claim.
