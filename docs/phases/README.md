# Implementation phases

- [x] Initial executable skeleton: Next.js UI, FastAPI health endpoint, same-origin health proxy, health/API tests, and OpenAPI export. This is not a VDR.
- [x] Phase 0A — pilot permission decisions documented; bilingual permission and STRIDE drafts plus framework-independent policy primitives and unit tests merged. No auth, database, protected route, or file handling integration exists.
- [ ] Phase 0B — close identity/session/MFA, invitation, retention, NDA/privacy, AI-processing, storage/file-pipeline, and deployment decisions. See [phase-0b-readiness.md](phase-0b-readiness.md). Actual InvestMatch source/runtime discovery remains blocked until access is provided; do not assume compatibility.
- [ ] Phase 1 — implement the approved VDR security foundation: identity integration, rooms, membership, ACL, private storage, versions, and audit, only after Phase 0B exit criteria are met.
- [ ] Phase 2 — safe file processing, preview, publication, granular permissions.
- [ ] Phase 3 — DD approval, NDA records, Q&A, requests, audit workflows.
- [ ] Phase 4 — opt-in analysis consent, authorized snapshots, isolated worker, extraction/OCR.
- [ ] Phase 5 — evidence-grounded analysis MVP and human review.
- [ ] Phase 6 — controlled result sharing and limited pilot.
- [ ] Phase 7 — production operations, independent review, continuous evaluation.

A feature is complete only with code review and test evidence; documentation alone is not completion evidence.
