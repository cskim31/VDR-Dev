# Documentation index

- `design/`: Korean and English product/technical design specifications.
- `architecture/`: system boundaries, flows, data tree, and provisional monorepo structure.
- `security/`: permission/threat design and a proposed transparent distribution/vulnerability monitoring plan; not implemented behavior.
- `decisions/`: architecture decision records (ADRs).
- `phases/`: implementation status, setup, and release gates.
- `LICENSE` (repository root): proprietary rights notice for original project materials; third-party licenses remain separate.

This repository is a greenfield scaffold. Documentation and module folders do not imply that production features are implemented or deployed.

## Start here

1. `phases/phase-0a.md` — current executable skeleton, pure policy scaffolding, and local run instructions.
2. `phases/phase-0b-readiness.md` — decisions and exit criteria before protected-data work.
3. `security/README.md` — permission model and threat-model drafts; not a production security guarantee.
4. `architecture/proposed-repository-tree.md` — service and trust boundaries.
5. `decisions/ADR-0002-stack-baseline.md` — provisional technology baseline.
6. `decisions/ADR-0007-controlled-download-and-deal-end.md` — VDR-only download, IC-pack, revocation, and post-deal handling policy; legal and implementation review remain pending.
7. `decisions/ADR-0008-on-prem-vdr-delivery-and-late-api-integration.md` — on-premises VDR-only delivery scope and API-integration sequence; deployment and interface details remain pending.
