# VDR/API service — FastAPI

Intended authoritative API for identity context, organization/project scope, data rooms, memberships, ACLs, files, invitations, Q&A, audit, and report access. Every protected route must call centralized server-side authorization.

**Implemented now:** non-sensitive `/health` endpoint only. No authentication, VDR routes, database, migrations, or storage. Authentication provider and session/token model remain unselected. Run from repository root with `uvicorn services.api.app.main:app --host 0.0.0.0 --port 8000 --reload`.
