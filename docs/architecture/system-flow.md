# Target system flow

```text
Investor interest
      │
      ▼
Company approval ── NDA/invite/expiry policy
      │
      ▼
VDR membership (separate from match and pitch-deck access)
      │
      ├── Upload → malware/type scan → internal review → approved publication
      ├── Investor view/download → server authorization → audit event
      ├── Q&A / diligence request → room-scoped visibility
      └── Optional analysis request (off by default)
                │
                ▼
        Consent + authorized version snapshot
                │
                ▼
        Isolated worker: extraction/OCR → analysis → evidence/QA gates
                │
                ▼
        Human review → company release approval
                │
                ▼
        Authorized report view; every citation re-checks source ACL
```

## Non-negotiable boundary

- A match is not VDR membership.
- A pitch-deck viewing permission is not a DD-room permission.
- Analysis is opt-in and is not part of file upload or investor access by default.
- A report or citation link must not bypass the original document authorization.
