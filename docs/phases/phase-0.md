# Phase 0 — Assumption-based baseline and future integration discovery

**Status:** Provisional stack assumptions documented; an initial non-sensitive health-only web/API skeleton now exists. Actual InvestMatch integration discovery is blocked because its application repository is not connected. No VDR production route, authentication, migration, storage integration, or deployment has been created.

## Phase 0A — Proceed now on the provisional VDR-Dev baseline

- [x] Record the selected provisional split: Next.js/TypeScript web, FastAPI VDR API, separate Python analysis worker.
- [x] Keep VDR authorization and optional analysis as separate trust boundaries.
- [x] Set PostgreSQL and private S3-compatible storage as provisional interface choices; queue/provider and identity strategy remain open.
- [ ] Product owner confirms the first pilot audience, roles, MFA expectations, document classification, and retention policy.
- [ ] Approve a permission matrix and STRIDE-style threat model; define IDOR/cross-tenant release gates.
- [ ] Decide opt-in AI rules, allowed providers/regions, transmission/retention policy, Korean OCR evaluation, human review, and cost limits.
- [ ] Pin the reference OSS commit/version for technical comparison; do not copy its code.

## Phase 0B — Defer until actual InvestMatch source/runtime is available

- [ ] Identify actual app repository, stack, authentication, organization/project model, database, storage, deployment, and test commands.
- [ ] Trace pitch-deck upload, storage, matched-investor sharing, view/download, expiry/revocation, and server-side authorization end-to-end.
- [ ] Classify each behavior verified / partial / not implemented / unknown with file paths and test evidence.
- [ ] Map the provisional VDR API/identity boundary to the real InvestMatch platform; revise ADR-0002 if required.

## Deliverables

- Assumption register and provisional architecture
- Permission matrix and threat model
- AI/data-flow policy and release gates
- Future integration checklist and open decisions

## Exit criteria

Phase 0A approval may authorize stack-specific code scaffolding. It does not authorize production deployment or claim compatibility with InvestMatch. Phase 0B must be completed before integration with real users, data, authentication, or production systems.
