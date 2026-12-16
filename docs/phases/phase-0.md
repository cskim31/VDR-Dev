# Phase 0 — Baseline verification and design approval

**Implementation status: NOT STARTED.** This phase is read-only until findings and design decisions are approved.

## Tasks

- [ ] Identify the actual InvestMatch repository, stack, authentication, organization/project model, database, storage, deployment, and test commands.
- [ ] Trace pitch-deck upload, storage, matching-investor delivery, view/download, expiry/revocation, and server-side authorization end-to-end.
- [ ] Label each behavior verified / partial / not implemented / unknown with file paths and test evidence.
- [ ] Define user roles, tenant boundaries, document classification, retention/deletion, investor MFA, and first pilot group.
- [ ] Create a permission matrix and STRIDE-style threat model; plan cross-tenant/IDOR tests.
- [ ] Decide AI opt-in rules, allowed providers/regions, document transmission/retention policy, Korean OCR evaluation, human review, and cost limits.
- [ ] Pin the reference repository version/commit for technical comparison; do not copy code in this phase.

## Deliverables

- Baseline architecture report with evidence
- Existing pitch-deck status matrix
- Approved data flow and permission model
- Threat model and release gates
- Open decisions and proposed implementation plan

## Exit criteria

No new application code or migrations are created. Product owner approves the findings and implementation boundary before Phase 1 begins.
