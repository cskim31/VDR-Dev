# Security design artifacts

These are proposed controls and acceptance criteria, not implemented behavior or a security audit.

- [Korean permission model](permission-model-ko.md)
- [English permission model](permission-model-en.md)
- [Korean STRIDE threat model](threat-model-ko.md)
- [English STRIDE threat model](threat-model-en.md)
- [ADR-0004 authorization and derived-data rules](../decisions/ADR-0004-permission-semantics.md)

**Approval gate:** Do not implement production authentication, document routes, file delivery, or database ACLs until the product owner confirms pilot audience, MFA/download policy, and derived-report revocation behavior. Any real confidential-data pilot additionally requires security/legal/privacy review.
