# VDR-Dev — InvestMatch VDR + Due Diligence Analysis

This repository starts as a **design and scaffold only** for InvestMatch's virtual data room (VDR) and optional due-diligence document analysis capabilities.

## Product boundary

- **VDR**: tenant/room membership, invitations and revocation, document versions, private storage, server-side authorization, Q&A, and audit events.
- **Analysis engine**: a separate opt-in worker that processes only explicitly authorized document versions and returns evidence-linked findings for human review.
- The public `due-diligence-agents` repository is used as a reference for workflow and quality patterns, not imported as executable code in this scaffold.
- Existing InvestMatch pitch-deck upload/sharing behavior is **unverified**. Do not assume it exists or is absent; verify the production path and permissions before reusing or rebuilding it.

## Current status

- [x] Design documents and proposed module boundaries added
- [x] Phase roadmap and acceptance gates documented
- [ ] Phase 0 repository/runtime discovery and threat model
- [ ] Technology stack and deployment decisions
- [ ] No production code, database migration, storage integration, or deployment is included yet

## Start here

1. Read [`docs/design/InvestMatch_DD_VDR_설계서_KR.md`](docs/design/InvestMatch_DD_VDR_설계서_KR.md) or the [English edition](docs/design/InvestMatch_DD_VDR_Design_EN.md).
2. Review [`docs/architecture/proposed-repository-tree.md`](docs/architecture/proposed-repository-tree.md).
3. Complete [Phase 0](docs/phases/phase-0.md) before selecting a framework or implementing modules.
4. See [`docs/decisions/ADR-0001-vdr-analysis-boundary.md`](docs/decisions/ADR-0001-vdr-analysis-boundary.md).

## Security baseline

Deny by default. Enforce authorization server-side on every list, preview, download, search, report, and evidence-link request. Matching or pitch-deck access must never implicitly grant VDR membership. Use synthetic or explicitly authorized documents in development and tests. Never put secrets or real customer documents in this repository.
