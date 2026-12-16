# VDR-Dev — InvestMatch VDR + Due Diligence Analysis

This repository is a **greenfield design/scaffold** for a virtual data room (VDR) and optional due-diligence document analysis. It is not the actual InvestMatch application repository, and no production compatibility is claimed.

## Provisional stack baseline

- `apps/web`: Next.js + TypeScript user interface
- `services/api`: FastAPI VDR/business API and authoritative server-side authorization
- `services/analysis-worker`: separate Python worker for opt-in document extraction and analysis
- `packages/contracts`: OpenAPI and typed API-client contract
- PostgreSQL and private S3-compatible object storage are provisional infrastructure choices; identity provider, storage vendor, queue framework, deployment, and retention are still open.

See [ADR-0002](docs/decisions/ADR-0002-stack-baseline.md) and the [proposed monorepo tree](docs/architecture/proposed-repository-tree.md). These are working assumptions, not deployed technology facts.

## Product boundary

- **VDR** owns tenant/room membership, invitations and revocation, document versions, private storage, server-side authorization, Q&A, and audit events.
- **Analysis engine** is a separate opt-in worker that receives only explicitly authorized document versions and returns evidence-linked findings for human review.
- The public `due-diligence-agents` repository is a reference for workflow and quality patterns; its code is not imported by this scaffold.
- Existing InvestMatch pitch-deck upload/sharing behavior is **unverified**. Do not assume it exists or is absent. Verify the production path and permissions before integration or reuse.

## Current status

- [x] Bilingual product/technical design and phased roadmap
- [x] Provisional Next.js + FastAPI + Python-worker architecture recorded
- [x] VDR/analysis trust boundary documented
- [ ] Phase 0A product, permission, threat-model, and AI data-policy approvals
- [ ] Phase 0B actual InvestMatch integration discovery (blocked until source/runtime access)
- [ ] Executable services, migrations, storage integration, and deployment are not implemented

## Start here

1. Read the Korean or [English design](docs/design/InvestMatch_DD_VDR_Design_EN.md).
2. Review the [system flow](docs/architecture/system-flow.md) and [monorepo tree](docs/architecture/proposed-repository-tree.md).
3. Complete [Phase 0](docs/phases/phase-0.md) before executable implementation.

## Security baseline

Deny by default. FastAPI is the authoritative authorization boundary; the UI is not. Check every list, preview, download, search, report, and evidence-link request. Matching or pitch-deck access must never implicitly grant VDR membership. The analysis worker receives a bounded job-scoped document-version set and cannot enumerate tenant storage. Use synthetic or explicitly authorized documents in development and tests. Never commit secrets or real customer documents.
