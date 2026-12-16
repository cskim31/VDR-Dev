# Worker modules

All modules run under a separate service identity. A worker job must carry a bounded grant for specific document IDs and immutable versions, plus a run ID and provenance metadata. It must never receive broad storage credentials.
