# InvestMatch VDR Threat Model (STRIDE Draft)

- **Status:** Design-review draft; some product defaults confirmed; not an implementation audit
- **Scope:** Next.js UI, FastAPI API, PostgreSQL (provisional), private object storage (provisional), candidate job queue, future Python analysis worker, and external model provider
- **Important:** The current implementation is a health-only API and development UI. The following controls are requirements for future VDR development.

## 1. Assets and trust boundaries

| Asset | CIA requirements | Key boundaries |
|---|---|---|
| Company/investor accounts, sessions, room membership | Prevent session theft; integrity of role changes | Browser ↔ API; identity provider ↔ API |
| Original documents, versions, previews | High confidentiality; integrity of version/approval; recoverability | API ↔ object store; converter worker ↔ isolated workspace |
| ACLs, invitations, NDA state | High integrity; prevent unintended grants | Browser input ↔ policy engine ↔ DB |
| Q&A/diligence requests | Room/investor-scoped confidentiality and change history | Investor ↔ API ↔ room-scoped records |
| Extracted text, temporary files, prompts | Same confidentiality as source; bounded retention | VDR API ↔ queue ↔ analysis worker ↔ model provider |
| Findings/summaries/reports/citations | Treat as source-derived sensitive data; enforce current source ACL | Worker output ↔ storage ↔ investor UI/export |
| Audit events, backups, secrets | Tamper resistance, limited access, secure recovery | Operators/CI ↔ logs/backups/secret manager |

## 2. Adversary and misuse assumptions

- A malicious or mistaken investor guesses/replaces object IDs to access another company or investor's data.
- An invitation link, session, browser, or account is compromised.
- A company uploader accidentally publishes a draft or wrong version.
- Malicious/corrupt documents attack PDF/Office converters, OCR, or prompt handling.
- A worker/admin identity or service credential is overprivileged or compromised.
- External LLM providers/gateways, dependencies, or CI pipelines introduce exposure.
- Attackers attempt service/cost exhaustion or bulk downloads.

## 3. STRIDE threats and required controls

| ID / STRIDE | Scenario and impact | Required design controls | Evidence/tests |
|---|---|---|---|
| T-01 Spoofing | Stolen investor account/invite token enters a room | Verified email, safe session/token handling, single-use expiry/revocation, admin MFA, reauthentication for risky actions | Replay expired/revoked token; test fixation/logout/account status |
| T-02 Tampering | Client changes `organization_id`, `room_id`, `role`, or `document_id` to escalate | Never trust client ownership/role inputs; fetch membership/ownership server-side; centralized policy service | Swap all object IDs; deny role-escalation mutations |
| T-03 Repudiation | User denies viewing/publishing; audit tampered | Append-oriented audit with actor/request/object/version/action/result/time; no user edit/delete; audit access itself | Verify view/download/publish/revoke logs and tamper boundaries |
| T-04 Information disclosure | Cross-tenant files, lists, previews, search, caches, or errors leak | Deny-by-default; tenant-scoped DB queries; per-request ACL; private storage; short signed URL/API proxy; cache separation; uniform error responses | Cross-tenant/room/investor tests, cache keys, direct URL tests |
| T-05 Denial of Service | Huge files, archive bombs, parallel OCR/LLM jobs exhaust resources/cost | Size/time/quota limits, malware gate, queue concurrency, per-room budget, timeouts/cancel | Malicious/oversize samples; queue saturation/cancel/cost-cap tests |
| T-06 Elevation of Privilege | Uploader publishes/invites/promotes; support staff gains implicit access | Separation of duties, least privilege, staged approval, reauth/dual approval for high-risk actions; break-glass off by default | Role mutation matrix and negative support-access tests |
| T-07 Cross-tenant derived-data leak | Findings/citations/exports retain text after source access is revoked | Treat derivatives as sensitive; store source IDs/versions; re-check current ACL on every render; hide by default | Before/after ACL revocation regression for report/citation/search/export |
| T-08 Malicious document/parser attack | Office/PDF exploit, HTML/SVG script, archive bomb, path traversal compromises API/worker | Private originals, allowlist and true MIME checks, AV, isolated low-privilege conversion, limited egress, fail-closed | Corrupt docs/macros/SVG/archive test corpus; scanner-failure test |
| T-09 Prompt injection/model exfiltration | Document instructions manipulate model/tools to leak other data or access web | Treat text as untrusted; allowlisted tools/minimum privileges; job-scoped file grant; block external actions; provider consent | Prompt-injection corpus; attempts to read out-of-scope file/network denied |
| T-10 Provider/supply chain | Provider region/retention differs from consent; dependency/CI compromise | Approved providers, pre-transmission disclosure, contracts/retention controls, secret manager, pinned/audited dependencies, SBOM, least-privileged CI | Mock provider egress test, secret scan, dependency audit, build provenance |
| T-11 Workflow/race | Revocation races with signed URL or active analysis job | Expiring job-scoped grants, short URL TTL, documented revocation limits, worker cancel/result reauthorization | Revoke-during-download and revoke-during-worker race tests |
| T-12 Backup/log leakage | Backups, extracted text, or temp files retain documents indefinitely | Encryption/access separation/retention, delete derived caches, restore testing, log redaction | Deletion/restore tests, backup access review, sensitive-log scan |

## 4. Release blockers for confidential-data pilots

Stop a real confidential-data pilot if any of these fail:

- Any unauthorized cross-organization/room/investor response or data leakage.
- Public bucket, permanent file URL, or preview/download/report route without server authorization.
- New API requests still work after invitation revocation/account deactivation.
- Failed scan/conversion/extraction is published or represented as clean/success.
- Reports/citations/search/caches ignore source ACL changes.
- Production credentials, real customer documents, or unauthorized sensitive documents enter tests/logs/repository.
- External AI data recipient/retention/consent policy is unapproved.

## 5. Security gates by implementation phase

1. **Design:** approve identity provider, sessions, roles, inheritance, download, MFA, invitation expiry, data classification.
2. **API/DB:** build central policy, organization/room scoping, and IDOR tests before protected UI features.
3. **Storage:** private bucket, opaque keys, scanning/quarantine, signed URL TTL/revocation approach.
4. **Analysis:** opt-in, job-scoped immutable inputs, isolated worker, provider egress policy, provenance, cancellation/deletion.
5. **Pilot:** synthetic/approved materials → independent security review → limited real materials; include admin MFA, monitoring, support/incident procedures.

## 6. Open decisions

- Actual InvestMatch identity/organization/tenant model (unknown until source is available)
- Identity provider/session design, email-domain verification, invitation expiry
- Object storage/KMS/provider/region and backup retention/deletion
- Malware scanner/Office/PDF sandbox and failure behavior
- LLM provider, data retention/training, cost limit, and consent language
- Retention periods for source/derived/audit records after room closure; NDA wording/effect

**Caveat:** This is a STRIDE planning artifact—not a penetration test, certification, or guarantee that all risk has been removed.
