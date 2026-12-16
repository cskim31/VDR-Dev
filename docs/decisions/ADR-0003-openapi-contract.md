# ADR-0003: OpenAPI contract between Next.js and FastAPI

- **Status:** Provisional; validate in Phase 0A

## Decision

FastAPI defines the HTTP API and publishes an OpenAPI schema. The Next.js application consumes generated/typed TypeScript client contracts from `packages/contracts`. Authorization remains exclusively server-side in FastAPI; generated types do not confer access.

## Rationale

This keeps Python API and TypeScript UI aligned while making VDR authorization testable in one service. It also provides a stable future integration boundary if the actual InvestMatch platform becomes available.

## Consequences / open points

- Select code-generation tooling after framework versions are pinned.
- Specify cookie/session, CSRF, CORS, and service-to-service authentication before implementation.
- Add contract compatibility tests to CI.
