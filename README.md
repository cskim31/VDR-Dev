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
- Pure Python, framework-independent VDR authorization policy primitives with unit tests; not connected to authentication, HTTP routes, or a database
- No authentication integration, room/file routes, database, storage, migrations, queue, or document analysis yet

**Do not use this skeleton with confidential materials or present it as a functioning VDR.** Existing InvestMatch pitch-deck behavior remains unverified. Keep match/pitch-deck access separate from future VDR membership.

## Project attribution and use

- **Project developer:** Changsik Kim
- **Copyright:** Copyright (c) 2026 Changsik Kim. All rights reserved. The original project materials are proprietary; no permission to reproduce or redistribute them is granted without prior written authorization. See [`LICENSE`](LICENSE).
- Third-party components and separately identified contributions remain subject to their respective rights and licenses. This notice does not replace their terms.

See [`docs/phases/phase-0a.md`](docs/phases/phase-0a.md) for the current status, [`docs/phases/phase-0b-readiness.md`](docs/phases/phase-0b-readiness.md) for next-stage approval gates, [`docs/security/README.md`](docs/security/README.md) for security design, and [`docs/architecture/proposed-repository-tree.md`](docs/architecture/proposed-repository-tree.md) for boundaries.
