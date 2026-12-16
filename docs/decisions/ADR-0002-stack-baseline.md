# ADR-0002: Provisional monorepo stack baseline

- **Status:** Provisional baseline; implementation and deployment review pending
- **Date:** 2026-11-10
- **Decision owners:** Product owner and engineering owner to confirm

## Context

The actual InvestMatch application repository is not connected to this project, so its framework, identity, deployment, and storage cannot be verified. The product owner asked to proceed under explicit assumptions. The public `VDR-Dev` repository is currently a design scaffold, not the existing application.

## Decision

Use a monorepo with distinct responsibilities:

1. `apps/web`: Next.js + TypeScript for company/investor user interfaces.
2. `services/api`: FastAPI for all VDR business operations and server-side authorization.
3. `services/analysis-worker`: Python asynchronous worker for optional extraction/OCR and due-diligence analysis. It runs separately from the API and uses a distinct least-privilege service identity.
4. `packages/contracts`: OpenAPI source/validation and generated or typed TypeScript API client.
5. PostgreSQL is the provisional system of record. Private S3-compatible object storage is the provisional file-storage interface.
6. A job queue is required for analysis; Redis and a Python queue framework are candidates but not yet locked.

## Authorization and data boundary

FastAPI is the sole authoritative access-control point. The browser does not decide permissions. The worker receives only an immutable, job-scoped set of approved document versions; it cannot enumerate a tenant's object storage. Reports and citations are re-authorized against current document-level permissions whenever read.

## Rationale

- Next.js provides a clear web presentation layer.
- FastAPI/Python supports the future analysis and document-processing ecosystem while allowing VDR APIs to remain independently testable.
- Separating API and worker limits the blast radius and lets VDR ship before AI analysis.
- OpenAPI contracts reduce drift between the Python API and TypeScript UI.

## Trade-offs

- A polyglot monorepo adds build, deployment, monitoring, and API-contract overhead.
- Identity/session integration, CORS/CSRF, service-to-service credentials, queue security, and tracing must be explicitly designed.
- This design is not evidence of compatibility with the actual InvestMatch platform. Revisit before integration.

## Deferred decisions

- Identity provider and session/token strategy; do not build custom password cryptography.
- Cloud/vendor, object storage implementation, KMS/key ownership, retention, and backup policy.
- Queue framework/provider and job execution limits.
- PDF/OCR libraries, malware scanner, preview converter, LLM provider and data-processing terms.
- Deployment topology and CI/CD.

## Consequences

- Scaffold folders and module READMEs may be added now; production service code should wait for Phase 0 assumptions/security review.
- Keep each assumption labeled provisional and record changes in ADRs.
- Never represent VDR or analysis capabilities as implemented until code and tests prove them.
