# Proposed repository tree and module boundaries

This is a **language/framework-neutral logical structure**, not a commitment to a stack. Phase 0 must inspect the actual InvestMatch codebase before deciding where these modules belong.

```text
VDR-Dev/
├── docs/
│   ├── design/                 # Korean/English approved design
│   ├── architecture/           # flows, boundaries, data model
│   ├── decisions/              # ADRs; record tradeoffs
│   └── phases/                 # implementation and release gates
├── apps/                       # choose only after Phase 0 (web/API if needed)
├── src/
│   ├── identity/                # identity, sessions, MFA, tenant membership
│   ├── projects/                # organization/project/matching domain
│   ├── dd_approval/             # interest → company approval → room lifecycle
│   ├── vdr/
│   │   ├── rooms/               # room lifecycle
│   │   ├── membership/          # invitations, expiry, revocation
│   │   ├── permissions/         # centralized authorization, deny-by-default
│   │   ├── documents/           # metadata, immutable versions, publication state
│   │   ├── storage/             # private object storage adapter
│   │   ├── preview/             # safe conversion and authorized delivery
│   │   ├── nda/                 # versioned consent records; legal review required
│   │   ├── qna/                 # questions, answers, visibility rules
│   │   └── audit/               # append-oriented security/business events
│   ├── analysis/
│   │   ├── consent_policy/      # opt-in, provider and document-scope policy
│   │   ├── extraction/          # PDF/Office/OCR normalization
│   │   ├── profiles/            # approved analysis profiles/prompt versions
│   │   ├── orchestration/       # isolated jobs, state, retry/cancel
│   │   ├── agents/              # specialist-domain analyzers
│   │   ├── evidence/            # source document/version/page/quote anchors
│   │   ├── validation/          # citation, numerical, quality gates
│   │   ├── reports/             # internal and releasable report views
│   │   └── review/              # human review and release approval
│   └── platform_ops/            # secrets, monitoring, backup, incident response
└── tests/
    ├── unit/
    ├── authorization/           # IDOR, tenant/room/investor boundary tests
    ├── integration/
    ├── security/
    └── evaluation/               # synthetic/approved golden-set analysis tests
```

## Key architecture boundary

VDR owns authorization and document lifecycle. The analysis worker receives a job-scoped, immutable set of authorized document versions. It cannot enumerate a tenant bucket. Reports and citations are re-authorized against the source room ACL at read time.

## Stack decision

Pending Phase 0. Do not add framework, ORM, storage vendor, queue, or model SDK before inspecting the existing product repository and approved deployment constraints.
