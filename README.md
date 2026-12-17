# VDR-Dev — InvestMatch VDR + Due Diligence Analysis

Greenfield scaffold for a virtual data room and optional document analysis. It is not the actual InvestMatch application repository, and no production compatibility is claimed.

## Provisional architecture

- `apps/web`: Next.js + TypeScript presentation layer
- `services/api`: FastAPI API and future authoritative VDR authorization boundary
- `services/analysis-worker`: planned separate Python analysis worker (not implemented)
- `packages/contracts`: FastAPI-generated OpenAPI contract
- PostgreSQL/private object storage/queue are provisional and not wired up

## Current executable scope

- Next.js development page with a same-origin health-status proxy
- FastAPI `/health` endpoint and OpenAPI schema
- API tests for the current health-only API
- No authentication, room/file routes, database, storage, migrations, queue, or document analysis yet

**Do not use this skeleton with confidential materials or present it as a functioning VDR.** Existing InvestMatch pitch-deck behavior remains unverified. Keep match/pitch-deck access separate from future VDR membership.

See [`docs/phases/phase-0a.md`](docs/phases/phase-0a.md) for setup, [`docs/security/README.md`](docs/security/README.md) for the proposed permission/threat model awaiting approval, and [`docs/architecture/proposed-repository-tree.md`](docs/architecture/proposed-repository-tree.md) for boundaries.
