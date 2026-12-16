# Target system flow — Next.js + FastAPI + Python worker

```text
Company/investor browser
        │
        ▼
Next.js web UI (presentation; never authoritative for permission)
        │ typed OpenAPI client
        ▼
FastAPI VDR API ── identity context + centralized server-side authorization
   │        │        │
   │        │        ├── PostgreSQL: org/project/room/membership/ACL/versions/audit
   │        └────────┴── Private object storage: original files and previews
   │
   ├── Upload → type/size/malware gate → internal review → approved publication
   ├── Preview/download → authorize every request → stream/short-lived access → audit
   ├── Q&A/requests → room- and investor-scoped visibility
   └── Optional analysis request (off by default)
                │
                ▼
        Consent + authorized immutable document-version snapshot
                │ queue message: job ID and bounded grant, no broad storage credential
                ▼
        Python worker (separate process/service identity, isolated workspace)
                │
                ├── extract/OCR → specialist analysis → evidence/QA gates
                └── provenance: input versions, prompt/config, provider/model, run status
                │
                ▼
        Findings/results stored under tenant/room scope
                │
                ▼
FastAPI re-authorizes current document-level ACL → human review → release approval
                │
                ▼
Next.js renders only authorized report portions; each citation re-checks its source ACL
```

## Non-negotiable boundaries

- A match is not VDR membership.
- A pitch-deck viewing permission is not a DD-room permission.
- Next.js UI is not the authorization boundary; FastAPI checks every operation.
- The analysis worker has no ambient ability to enumerate tenant storage.
- An analysis report or quoted citation is derived sensitive content: current document-level policy and revocation rules apply at read time.
- Analysis is opt-in and does not run automatically on upload or investor access.
