# Authorization tests

No protected VDR routes exist yet. Once the identity/session model and permission ADR are approved, required tests include:

- unauthenticated requests; inactive accounts; accepted vs pending/expired/revoked invitations
- owner/admin/uploader/investor/external reviewer/auditor capability matrix
- cross-organization, cross-project, cross-room and investor-to-investor IDOR
- match-only and pitch-deck-only access must not grant room access
- room closure, NDA gate, unpublished/quarantined document, revoked membership
- independent preview vs original-download decisions
- Q&A visibility scopes and role elevation attempts
- findings, quotes, reports, exports, search results and citation links after source ACL changes
- worker job scope escape and unauthorized input-version attempts

Use synthetic fixtures only. Tests must exercise API authorization, not merely hidden UI elements.
