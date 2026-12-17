# Security design artifacts

These documents describe proposed or provisional controls, not implemented behavior or a security audit.

- [Korean permission model](permission-model-ko.md)
- [English permission model](permission-model-en.md)
- [Korean STRIDE threat model](threat-model-ko.md)
- [English STRIDE threat model](threat-model-en.md)
- [Distribution and vulnerability monitoring proposal](disclosure-monitoring.md) — transparent event/public-source monitoring only; no covert client tracking
- [Security reporting policy](../../SECURITY.md) — no blanket security-research authorization; private-reporting guidance
- [ADR-0004 authorization and derived-data rules](../decisions/ADR-0004-permission-semantics.md)
- [Phase 0B decision gates](../phases/phase-0b-readiness.md)

**Approval gate:** Pilot access, all-member MFA, download defaults, and derived-report ACL behavior are documented. Do not implement production authentication, protected document routes, file delivery, or database ACLs until the remaining Phase 0B identity, invitation, legal/privacy, storage, AI-processing, deployment, and security-review gates are closed. A real confidential-data pilot additionally requires security/legal/privacy review.
