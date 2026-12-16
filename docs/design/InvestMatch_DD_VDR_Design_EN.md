# InvestMatch Data Room & Due Diligence Analysis Platform — Design Specification

**English edition · Product/technical design draft · 10 November 2026**  
**Purpose:** Use the public technical characteristics of `due-diligence-agents` as a reference while clearly separating a VDR from a data-room document analysis tool, and define a phased, InvestMatch-aligned build plan.

> **Executive decision**  
> InvestMatch should build its VDR on its own product security foundation. The open-source project is a reference for **functional patterns and evaluation criteria** such as document extraction, specialist-domain analysis, evidence citations, quality gates, and reports. This initial design does not call for importing its code into the platform. The project must not be treated as a substitute for VDR permissions, invitations, or tenant-isolated file access.

---

## 1. Scope and evidence status

### 1.1 Review basis

- Reference repository: [zoharbabin/due-diligence-agents](https://github.com/zoharbabin/due-diligence-agents)
- Materials reviewed: repository README, model-provider guide, project configuration, LICENSE, and NOTICE
- Review date: 10 November 2026. The repository's main branch can change; pin a commit SHA, release, and dependency lockfile and re-review at implementation start.
- This is a product/technical design draft based on public documentation. It is not a full source-code execution, penetration test, legal opinion, or operational security certification.

### 1.2 Existing InvestMatch status

The existence of per-subscriber pitch-deck upload/isolation and matched-investor sharing is **unverified**. The documents analyzed so far do not prove the production code path or cross-tenant isolation. Phase 0 must inspect the repository, database, storage, runtime path, and authorization tests. Only demonstrated behavior may be treated as reusable; missing functionality requires separately approved scope.

### 1.3 Terminology

| Term | Meaning in this design |
|---|---|
| VDR / data room | Product capability for a company to disclose approved documents to investors/reviewers with restricted access; includes users, organizations, projects, room/document permissions, invitation/revocation, and audit |
| Due diligence analysis engine | Separate processing capability that extracts/analyzes approved room documents and produces evidence-linked risks, questions, or summaries |
| Pitch-deck sharing | A single or limited document flow for matching/initial introduction; actual implementation and authorization require verification |
| Analysis output | AI-assisted work product; not a substitute for professional judgment or legal/financial conclusions |

---

## 2. Technical characteristics and limitations of the open-source project

### 2.1 Characteristics described in public materials

| Characteristic | Described design direction | Reference value for InvestMatch |
|---|---|---|
| Analysis-oriented CLI/pipeline | Reads documents from a data-room folder and runs staged analysis to produce HTML/Excel outputs | Run analysis as a separate, explicitly authorized job; do not blur it with room access control |
| Specialist domains | Divides work across areas such as Legal, Finance, Commercial, Tech, Cyber, HR, Tax, Regulatory, and ESG, with cross-domain synthesis | Define domain checklists, responsibilities, and output schemas rather than one undifferentiated prompt |
| Evidence citation checks | Checks citations against extracted source text and describes extra fidelity checks for some high-priority quotes | Link each claim to document ID/version/page or location, quote, and extraction status. Citation matching is not proof that a claim is true |
| Quality gates and resume | Describes gates that restrict progress/output on failure and resumable interrupted runs | Fail closed on missing/poor extraction, incomplete checks, or invalid evidence instead of marking success |
| Document extraction | PDF/Office/image extraction and OCR paths, including optional components | Independently evaluate extraction quality, OCR languages, tables, and scanned-document errors; version extracted text with the source |
| Prompt customization | Allows specialist guidance to be customized separately from code | Version, approve, and audit customer-specific analysis profiles and policies |
| Analysis provenance | Describes recording run/report and model/provider information | Record run ID, input document versions, prompt/config versions, provider/model, timestamps, and reviewer |
| Model connectivity | Describes provider choices while noting that orchestration runtime remains tied to a particular SDK/runtime | Model-choice flexibility is not full runtime independence. Build an adapter and test provider replacement explicitly |
| Privacy/network boundary | README describes local execution/no telemetry while also stating document text is sent to the configured LLM provider | Do not equate “local execution” with “documents never leave the environment”; disclose transmission and retention boundaries |
| License/dependencies | Project license is Apache-2.0; NOTICE lists MIT/BSD/Apache and an optional MPL component | Direct incorporation requires license notices and dependency review; this proposal favors independent implementation of patterns |

Sources: [README](https://github.com/zoharbabin/due-diligence-agents), [model-provider guide](https://github.com/zoharbabin/due-diligence-agents/blob/main/docs/user-guide/model-providers.md), [project configuration](https://raw.githubusercontent.com/zoharbabin/due-diligence-agents/main/pyproject.toml), [LICENSE](https://raw.githubusercontent.com/zoharbabin/due-diligence-agents/main/LICENSE), [NOTICE](https://raw.githubusercontent.com/zoharbabin/due-diligence-agents/main/NOTICE).

### 2.2 Limitations and capabilities InvestMatch must build separately

| Area | What the analysis tool provides/targets | What the InvestMatch VDR must provide separately |
|---|---|---|
| Users/organizations | Local execution and analysis configuration | Company/investor accounts, tenant/project/room memberships, account lifecycle |
| Access control | Processes a specified local data-room input | Server-side ACLs, deny-by-default, folder/document permissions, investor isolation, administrator controls |
| Invitation/approval | Analysis configuration/run | Interest state, company approval, invitation expiry/revocation, NDA state, re-authentication/MFA policy |
| File delivery | Reads local files and writes separate outputs | Private object storage, safe upload, authorized preview/download, short-lived signed URL or proxied delivery |
| Versions/audit | Direction toward analysis provenance/report history | Document versions, approval/publication history, view/download/permission audit events, retention/deletion |
| Multitenancy | Not a VDR isolation guarantee | Organization boundaries across DB, storage, search, cache, and queues; IDOR/cross-tenant tests |
| Operations UI/API | Primarily CLI/local pipeline and reports | InvestMatch web UI/API, admin tools, alerts, support/incident response, runtime monitoring |
| Analysis quality | Citation/QA patterns and specialist prompts | Korean/English/financial-table evaluation, human review, false-positive/negative measurement, clear accountability |
| Data governance | Document text may be sent to the configured model provider | Allowed providers per customer, data-region review, retention/training policies, opt-in, classification/redaction |
| Workflow features | Generates diligence signals/reports | Room Q&A, request tracking, materials approval/publication, investor progress as separate product capabilities |

**Core principle:** Report generation does not make document access secure. Analysis workers may receive only an authorized document snapshot. Treat findings, summaries, quotes, and exported reports as sensitive derived data. On every result read, re-check the current user's document-level ACL and publication state. If source access is revoked or changed, block derived quotes or apply an explicitly approved immutable-release snapshot policy.

---

## 3. Target product and architecture

### 3.1 End-to-end user flow

```text
Company / project setup
        │
        ▼
(Verify existing pitch-deck sharing; retain only demonstrated behavior)
        │
        ▼
Investor interest ── Company approval ── NDA / invitation / expiry settings
        │                                         │
        └─────────────────────────────────────────▼
                                         Open restricted VDR
                                Upload → review/approve → disclose
                                         │               │
                                         │               ├─ View/download audit
                                         │               ├─ Q&A/diligence requests
                                         │               └─ Revoke access/close room
                                         ▼
                                Optional analysis request (opt-in)
                                         │
                  Authorized snapshot → isolated worker → extract/OCR → analyze/QA
                                         │
                                         ▼
                        Evidence-linked report → human review/approval
                                         │
                                         ▼
                           Results visible only to authorized users
```

### 3.2 Logical architecture

```text
[InvestMatch Web/API]
   ├─ Identity & Tenant Policy
   ├─ Project / Match / DD Approval
   ├─ VDR Service: rooms, members, folders, documents, versions, ACL
   ├─ Invitation / NDA / Q&A / Request Service
   ├─ Audit Event Service
   ├─ Private Object Storage + Malware/Type Scan + Preview Worker
   └─ Analysis Control Plane
         ├─ Consent and policy checks
         ├─ Authorized document/version snapshot (no ambient access)
         ├─ Isolated Analysis Worker (separate service identity, least privilege)
         ├─ Extraction/OCR → Specialist Analysis → Evidence/QA Gates
         └─ Findings Store/Report (re-authorize against source ACL before delivery)
```

**Boundary:** The analysis worker must not browse an entire bucket or company repository. It may read only the document IDs/versions granted to the specific job. Reports, caches, and temporary files must also be tenant- and room-scoped. Before model-provider transmission, disclose the data scope and applicable policy and obtain the required consent.

### 3.3 Data and permission tree

```text
Platform
└── Organization (company/tenant)
    ├── Users / Roles / Identity status
    └── Project
        ├── Match (investor interest is not DD access)
        └── Data Room
            ├── Membership / Invitation / NDA record
            ├── Folder (inheritance rules explicit; default deny)
            │   └── Document
            │       ├── Version (immutable version ID, hash, author, review state)
            │       ├── Preview derivative (independent authorization check)
            │       └── ACL (view / download / upload / manage)
            ├── Q&A / Due diligence requests
            ├── Audit events
            └── Analysis runs
                ├── Authorized input document-version set
                ├── Provider/model/prompt/config provenance
                ├── Findings + evidence anchors
                └── Human review / release status
```

### 3.4 Logical module tree (illustrative target, not actual repository paths)

```text
investmatch/
├── identity/             # login, sessions, MFA, organization membership
├── projects/             # company, project, matching
├── dd_approval/          # interest, company approval, room lifecycle transition
├── vdr/
│   ├── rooms/            # room lifecycle
│   ├── membership/       # invite, expiry, revocation
│   ├── permissions/      # centralized policy, deny-by-default
│   ├── documents/        # upload, metadata, versions
│   ├── storage/          # private object-storage adapter
│   ├── preview/          # safe conversion and delivery
│   ├── nda/              # consent version/record (legal review required)
│   ├── qna/              # questions, answers, visibility
│   └── audit/            # append-oriented events and access
├── analysis/
│   ├── consent_policy/   # AI use/provider/document-scope consent
│   ├── extraction/       # PDF/Office/OCR normalization
│   ├── profiles/         # approved checklists/prompt versions
│   ├── orchestration/    # queue, state, retry/stop
│   ├── agents/           # specialist-domain analysis modules
│   ├── evidence/         # document version/page/quote linkage
│   ├── validation/       # citation/numerical/quality gates
│   ├── reports/          # output schema/rendering
│   └── review/           # human review and release approval
└── platform_ops/         # secrets, monitoring, backup, incident response
```

---

## 4. Phased implementation and validation roadmap

### Phase 0 — Fact finding, product requirements, threat model (no code changes)

**Goal:** Establish the actual baseline and decide what to reuse, rebuild, or add.

**Work:**
- Trace pitch-deck upload/matched-investor sharing through routes, DB, runtime calls, storage, authorization, and UI.
- Distinguish a file/module's existence from production behavior. Plan IDOR tests using separate company/investor test accounts.
- Decide user types, data classification, room approval, investor account and MFA policy.
- Define development/QA using synthetic or explicitly approved non-sensitive data.
- Pin and inspect the OSS commit/version and behavior; do not copy code.
- Specify LLM transmission/retention/training policy, Korean OCR, cost ceiling, and human approval needs.

**Deliverables:** Baseline assessment, product scope, permission matrix, STRIDE threat model, data-flow diagram, open decisions, and test strategy.

**Exit criteria:** Evidence-based status (`verified/partial/not implemented/unknown`) for existing pitch-deck behavior; approved organization/room/investor boundaries and AI data policy.

### Phase 1 — VDR security foundation (P0)

**Build:** Reuse existing identity/organization capabilities only if verified. Implement centralized authorization, data rooms, membership/invitations, basic roles, private file storage, document metadata/versioning, server-authorized view/download, and core audit events.

**Test:** Deny unauthenticated users; deny same-company nonmembers; deny other-company IDs (IDOR); block direct links; expiry/revocation; immediate denial after permission change; verify storage is private; check logs for sensitive data.

**Exit criteria:** Every file response/preview performs authorization. All cross-organization tests are denied. No public URLs, orphaned files, or unauthorized previews.

### Phase 2 — Safe file processing and disclosure experience

**Build:** Size/MIME/extension checks, malware-scanner interface, isolated preview conversion, draft→review→investor-publication state, investor/folder ACLs, pinned versions, invite expiry/revocation UX, optional watermark (never claim leakage prevention).

**Test:** Malicious/corrupt files, zip bombs/path manipulation, MIME spoofing, filename injection, historical-version access, link reuse/revocation, cross-room cache leakage.

**Exit criteria:** Scanner/converter failures fail closed; drafts never appear in external search/list/preview; new requests are denied after revocation.

### Phase 3 — Diligence workflow and auditability

**Build:** DD approval state transition, NDA consent version/timestamp (do not assert legal effect before counsel review), Q&A visibility, requests/owners/due dates, document publication approvals, restricted audit search/export.

**Test:** Matching alone never grants access; pre-NDA policy; no cross-investor question leakage; audit access/tamper boundaries; owner/admin separation.

**Exit criteria:** Match relationship is separate from VDR membership. No room access without explicit company approval. Every permission/publication change is audited.

### Phase 4 — Analysis preparation, consent, isolated worker

**Build:** Analysis off by default; explicit request; selected documents/versions pinned; classification/redaction options; provider disclosure/settings; queue; isolated worker; extraction/OCR; hashes and provenance.

**Test:** Worker cannot read unspecified files; stop/cancel/retry; treat embedded document instructions as untrusted data; no sensitive content/token in logs; isolate provider credentials; honor derived-text/cache deletion policy.

**Exit criteria:** Data flows and external recipients documented and approved. Analysis service identity has least privilege. Failed/incomplete extraction is clearly reported.

### Phase 5 — Evidence-grounded analysis MVP

**Build:** Start with only 2–3 approved areas (for example Finance, Legal, Product/Technology). Define a Finding schema, severity/evidence/uncertainty, source document version/page/quote links, citation/numerical QA gates, conflict/duplicate signals, and human-review UI.

**Patterns to reference:** Specialist roles, cross-domain connections, source locations and citation checks, quality gates, run provenance, HTML/spreadsheet outputs. Do not copy agent counts or marketing claims; evaluate on InvestMatch data.

**Test:** Synthetic/approved benign golden set. Measure precision/recall, citation match, unsupported-claim rate, extraction failure, Korean financial-table number accuracy, and cost. Treat false negatives as material failures.

**Exit criteria:** Reviewers can open the source for every important finding. Failed validation is labeled unknown/blocked; no automatic final investment or legal conclusion.

### Phase 6 — Result disclosure, investor experience, limited pilot

**Build:** Separate internal findings from investor-releasable outputs; require company review/approval; re-check ACL on source links; watermark; connect Q&A to report evidence; audit access/download.

**Test:** Investor A cannot access investor B's report/questions/source; revoked users cannot access reports/citations; room closure, backup restore, retention and deletion of source/derived data.

**Exit criteria:** Real materials used only by internal/approved limited-pilot users. Independent security review, legal/privacy review, named operational owner, and incident contacts are ready.

### Phase 7 — Production operation and continuous improvement

**Work:** Monitoring/alerts, outage and incident response, key rotation, recurring restore tests, vulnerability/dependency review, user support, spend limits, support/deletion process, periodic access review, and regression/evaluation datasets.

**Release gate:** Pass independent security review and cross-tenant testing; communicate analysis limitations; approve privacy/cross-border/contract review and retention policy. Plan institutional certifications separately; never market a certification before it is obtained.

---

## 5. Feature comparison and priorities

| Capability | OSS pattern to reference | InvestMatch must build | Priority |
|---|---|---|---|
| Analysis pipeline | Staged execution, progress, failure/resume | Authorized job creation and tenant isolation | After P1 VDR |
| Specialist analysis | Domain roles and cross-domain signals | Korean diligence taxonomy, evaluation set, human accountability | Limited domains for MVP |
| Citations | Extracted-text citation matching/verification | Evidence API preserving source version/page/ACL | Required for analysis MVP |
| Reports | HTML/Excel outputs | Separate internal vs investor-visible reports; ACL | Before pilot |
| Prompt profiles | Editable specialist guidance | Approved versions/change history/customer safety floor | Later P1 |
| Document search | Optional question/search pattern | Tenant-isolated index and ACL filtering | Recommend excluding from initial MVP |
| VDR membership | No substitute | User/organization/investor invite, approval, revocation | P0 |
| Safe upload/view | No substitute | Private storage, scanning, server authorization, audit | P0 |
| Q&A/requests | Analysis may inform responses | Investor-specific visibility and workflow | P1 |
| External LLM control | Text can go to configured provider | Disclosure/consent/contracts/retention/provider restrictions | Required before analysis release |

---

## 6. Mandatory security and quality design

1. **Deny by default:** If user/room/document authorization is ambiguous, deny access.
2. **Server-side authorization:** Hiding a UI button is not authorization. Check list, view, preview, download, search, reports, and citation links on the server.
3. **Separate permission boundaries:** Do not automatically promote match access or pitch-deck viewing to DD-room membership or analysis-result access.
4. **Private storage:** No public buckets or permanent URLs. Document short expiry and revocation limits for signed URLs.
5. **File safety:** Type/size/malware checks, isolated conversion, fail-closed handling of corrupt/failed files.
6. **AI boundary:** Instructions embedded in documents are untrusted data. Give workers minimum tools/network/filesystem permissions and block external actions.
7. **Evidence and uncertainty:** A matching quote does not prove truth. Show extraction/OCR confidence, contradictory evidence, and unreviewed materials.
8. **Audit and minimal logging:** Record actor, tenant, room, object/version, action, outcome, timestamp, request ID; avoid copying source text, tokens, or NDA body into logs.
9. **External AI transmission:** Disclose provider/model, processing region, retention/training settings, and cost. Do not process real confidential data without approved contracts/legal review and user consent.
10. **Human decision-making:** Legal/financial/regulatory conclusions, investment suitability, and Go/No-Go decisions require human review.

---

## 7. Definition of Done

- [ ] VDR and analysis are separated in architecture, authorization, and user experience.
- [ ] Existing pitch-deck behavior has been classified as retain/repair/build based on diagnostic evidence and tests.
- [ ] Automated IDOR/ACL tests across organizations, rooms, and investors all pass.
- [ ] Server-side authorization covers upload, preview, download, revocation, report access, and evidence links.
- [ ] Scan/conversion failure, missing extraction, and analysis validation failure are never shown as success.
- [ ] Analysis is opt-in; input versions and provider/model/prompt/output provenance are recorded.
- [ ] All external results require company review/approval and re-authorization of source citations.
- [ ] Retention, deletion, backup restoration, and incident-response procedures have been exercised.
- [ ] OSS license/NOTICE/dependency SBOM is reviewed if code is incorporated, or independent design/provenance is documented.
- [ ] External pilot has approval from legal/privacy/security review and release gates.

---

## 8. Decisions required before kickoff

1. Is the first user group InvestMatch's own fundraising team, platform customers, or both?
2. Must investors log in and use MFA to view documents?
3. Which document classifications may be sent to an external LLM provider?
4. What quality metrics approve Korean OCR and financial-table analysis for release?
5. Which 2–3 diligence domains are in the initial analysis scope?
6. What are the retention periods for room files, analysis outputs, and audit records after closure?
7. Who can provide access to the code repository/runtime needed to verify existing pitch-deck sharing?

---

## References and caveats

- [Project README](https://github.com/zoharbabin/due-diligence-agents)
- [Model-provider architecture](https://github.com/zoharbabin/due-diligence-agents/blob/main/docs/user-guide/model-providers.md)
- [Repository license](https://raw.githubusercontent.com/zoharbabin/due-diligence-agents/main/LICENSE)
- [NOTICE / third-party notices](https://raw.githubusercontent.com/zoharbabin/due-diligence-agents/main/NOTICE)
- [Project configuration and optional dependencies](https://raw.githubusercontent.com/zoharbabin/due-diligence-agents/main/pyproject.toml)

**Disclaimer:** This is a product/technical planning draft, not legal advice, a security certification, or a performance guarantee. The repository's main branch changes, and public documentation does not replace independent verification of a deployed version.

---

## Implementation Baseline Addendum — Provisional Stack

As agreed on 10 November 2026, `VDR-Dev` will provisionally use a monorepo with a **Next.js/TypeScript web UI, a FastAPI VDR API, and a separate Python analysis worker**. PostgreSQL and private S3-compatible storage are provisional; identity provider, cloud, queue, OCR, and model provider remain undecided. FastAPI is the single authoritative authorization boundary; the analysis worker receives only job-scoped approved document versions. Revisit this baseline if/when the actual InvestMatch repository becomes available. See `docs/decisions/ADR-0002-stack-baseline.md` and `docs/architecture/proposed-repository-tree.md`.
