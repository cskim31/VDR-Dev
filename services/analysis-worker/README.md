# Due diligence analysis worker — Python, separate process

Opt-in async processor for explicitly authorized, immutable document versions. The worker must not enumerate tenant storage, inherit investor permissions, or publish its own results directly to investors. Results return to the API for current document-level authorization and human release approval.

**Status:** documentation scaffold only; no model provider, OCR package, queue framework, or worker runtime selected.
