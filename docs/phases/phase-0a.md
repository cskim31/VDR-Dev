# Phase 0A / Initial executable skeleton and security design

**Status:** Health-only web/API skeleton is implemented and locally smoke-tested. Bilingual permission matrices and STRIDE threat models are drafted. Framework-independent authorization policy primitives and unit tests are present, but are not connected to authentication, HTTP routes, or a database. Product owner confirmed initial pilot audience, all-member MFA, disabled-by-default downloads, and live ACL enforcement for derived reports. Identity/session, retention, NDA and AI data policy remain open; no protected VDR capability is implemented.

## Implemented executable scope

- Next.js 15.5.31 + TypeScript landing page and same-origin `/api/health` proxy.
- FastAPI `/health` endpoint and generated OpenAPI schema.
- Health/API tests and a pure policy unit-test suite; the OpenAPI surface remains health-only.
- No authentication integration, protected VDR endpoints, database, file upload/storage, migrations, queue, or analysis-worker implementation.

## Security design artifacts (proposed, not code)

- `docs/security/permission-model-ko.md` and `permission-model-en.md` — room roles, capability matrix, deny-by-default rules, request-time checks, and derived-report access.
- `docs/security/threat-model-ko.md` and `threat-model-en.md` — assets, trust boundaries, STRIDE scenarios, controls, tests, and pilot blockers.
- `docs/decisions/ADR-0004-permission-semantics.md` — concise proposed authorization and source-derived data decisions.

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

- `PYTHONPATH=. python -m pytest -q services/api/tests`: **21 passed** (2 health/API tests and 19 pure authorization-policy tests).
- OpenAPI export: generated `packages/contracts/openapi.json`; current API exposes only `/health`.
- Next.js production build: **passed**.
- ESLint: **passed**.
- `npm audit`: **0 vulnerabilities** at the locked dependency versions in `apps/web/package-lock.json`.
- Local HTTP smoke test: web page `200`; same-origin `/api/health` proxy `200` with API status.

These are local scaffold tests only, not a security review or deployment validation.

## Remaining product-owner/legal/technical decisions before protected routes

1. Identity provider and session/token/CSRF strategy.
2. Invitation expiry and post-close retention/deletion periods.
3. NDA wording/versioning and legal review.
4. AI provider/data region, external transmission/retention/training, consent, human review, and cost limits.
5. Malware scanning, file conversion sandbox, storage/KMS, and deployment constraints.

Until these are confirmed, proceed only with additional non-sensitive scaffolding and tests; do not add production auth, protected document routes, data migrations, or confidential-data workflows.
