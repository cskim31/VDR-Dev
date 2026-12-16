# Proposed monorepo tree and service boundaries

**Working baseline selected with the product owner; provisional until deployment constraints and actual InvestMatch integration requirements are known.** This tree adds no executable application code yet.

```text
VDR-Dev/
├── apps/
│   └── web/                         # Next.js + TypeScript investor/company UI
│       ├── src/app/                 # routes and page composition
│       ├── src/features/            # VDR views, Q&A, approvals
│       └── src/lib/api-client/      # generated/typed FastAPI client
├── services/
│   ├── api/                         # FastAPI: authz, VDR and business API
│   │   ├── app/modules/
│   │   │   ├── identity/            # session identity and organization context
│   │   │   ├── projects/            # company/project/matching boundary
│   │   │   ├── dd_approval/         # interest → company approval → room access
│   │   │   └── vdr/
│   │   │       ├── rooms/
│   │   │       ├── membership/      # invites, expiry, revocation
│   │   │       ├── permissions/     # centralized deny-by-default policy
│   │   │       ├── documents/       # metadata, versions, publication state
│   │   │       ├── storage/         # private object-storage adapter
│   │   │       ├── preview/         # isolated conversion and authorized delivery
│   │   │       ├── nda/             # versioned consent records (legal review)
│   │   │       ├── qna/
│   │   │       └── audit/
│   │   └── tests/                   # API unit and integration tests
│   └── analysis-worker/             # Python worker; separate process/service identity
│       ├── app/
│       │   ├── consent_policy/      # opt-in, provider, document-scope policy
│       │   ├── extraction/          # PDF/Office/OCR normalization
│       │   ├── profiles/            # approved profiles and prompt versions
│       │   ├── orchestration/       # queue jobs, retries, cancel, provenance
│       │   ├── agents/              # specialist-domain analysis
│       │   ├── evidence/            # source document/version/page/quote anchors
│       │   ├── validation/          # citation, numerical, quality gates
│       │   ├── reports/             # internal and releasable output schemas
│       │   └── review/              # human review/release state
│       └── tests/                   # worker unit and evaluation tests
├── packages/
│   └── contracts/                   # OpenAPI source and generated TS API types
├── infra/
│   └── local/                       # local-only Postgres/Redis/MinIO orchestration
├── docs/
│   ├── design/                      # Korean and English specifications
│   ├── architecture/                # flow, data boundaries, repository tree
│   ├── decisions/                   # ADRs and assumptions
│   └── phases/                      # staged implementation and release gates
└── tests/
    ├── authorization/               # IDOR, tenant/room/investor scope
    ├── integration/                 # API ↔ DB/storage/worker contracts
    └── security/                    # abuse cases and regression tests
```

## Responsibility split

- **Next.js web app:** presentation and client-side form handling only. Hiding a button is never the authorization boundary.
- **FastAPI API:** single source of truth for user context, policy evaluation, tenant/room/document authorization, VDR writes, signed/proxied file access, and report access.
- **Python analysis worker:** asynchronous, opt-in processing. Receives an immutable, job-scoped list of authorized document versions; cannot list or browse tenant storage.
- **PostgreSQL:** system of record for membership, ACL, document metadata/version, job provenance, findings, and audit references.
- **Private object storage:** original files and derived previews; provider is not selected. Local development may use an S3-compatible emulator.
- **Queue:** asynchronous analysis dispatch; implementation/provider remains a reversible decision.
- **OpenAPI contracts:** API schema drives/validates the TypeScript client to avoid duplicated or divergent authorization logic.

## Data flow

```text
Browser → Next.js UI → FastAPI authorization/API → PostgreSQL + private object storage
                                         │
                                         └─ approved job + bounded document-version grant
                                                   ↓
                                      Python analysis worker → queue/status/results
                                                   ↓
                                    FastAPI re-authorizes report/evidence reads
```

## Working technology assumptions

| Area | Provisional baseline | Still to decide/verify |
|---|---|---|
| Web UI | Next.js + TypeScript | UI component system, deployment target |
| VDR API | Python FastAPI | identity provider, API deployment/runtime |
| Analysis | Separate Python worker | queue library, OCR engines, model/provider routing |
| Database | PostgreSQL | managed service, migration tooling |
| File storage | Private S3-compatible object storage | cloud/provider, KMS/key ownership, retention |
| Local development | Docker Compose candidate | exact service versions and developer environment |
| API contract | OpenAPI + generated TypeScript client | code generation tooling |

These are working assumptions, not deployed facts. Do not add secrets, real customer documents, public buckets, or production credentials to this repository.

## Release boundary

The VDR may be piloted before AI analysis is implemented. Analysis must remain disabled by default and cannot grant or expand document access. Existing InvestMatch pitch-deck behavior remains unverified until the actual product repository/runtime can be inspected.
