# Phase 0A / Initial executable skeleton

**Status:** Initial skeleton implemented and locally smoke-tested. Assumptions remain provisional; this does not complete the security/product approvals required for VDR feature development.

## Included

- Next.js 15.5.31 + TypeScript landing page and same-origin `/api/health` proxy.
- FastAPI `/health` endpoint and generated OpenAPI schema.
- API tests for health and the current health-only OpenAPI surface.
- No authentication, VDR endpoints, database, file upload/storage, migrations, queue, or analysis-worker implementation.

## Security boundary

The health proxy is not an authentication proxy. The page and API contain no sensitive data. Do not use this service as a VDR or provide confidential documents. Next server-side API URL is configurable through `API_BASE_URL`; browser code calls only same-origin `/api/health`.

## Local setup

From repository root:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e 'services/api[dev]'
python -m pytest services/api/tests
python scripts/export_openapi.py
```

In one terminal, start the API:

```bash
uvicorn services.api.app.main:app --host 0.0.0.0 --port 8000 --reload
```

In a second terminal:

```bash
cd apps/web
npm ci
npm run dev
```

Open forwarded port 3000. For Codespaces, the Next.js server-side proxy reaches the API at `127.0.0.1:8000` within the workspace; browser-facing code never calls localhost.

## Verification performed in the development workspace

- `pytest services/api/tests`: **2 passed**.
- OpenAPI export: generated `packages/contracts/openapi.json`; current API exposes only `/health`.
- Next.js production build: **passed**.
- ESLint: **passed**.
- `npm audit`: **0 vulnerabilities** at the locked dependency versions in `apps/web/package-lock.json`.
- Local HTTP smoke test: web page `200`; same-origin `/api/health` proxy `200` with API status.

These are local scaffold tests only, not a security review or deployment validation. Phase 0A still requires product owner decisions on pilot users, roles, permission matrix, threat model, AI/data policy, and deployment constraints.
