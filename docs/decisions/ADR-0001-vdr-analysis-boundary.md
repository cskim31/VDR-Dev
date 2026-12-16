# ADR-0001: Separate VDR authorization from document analysis

- **Status:** Accepted for scaffold; validate in Phase 0
- **Date:** 2026-11-10

## Context

The referenced open-source project is a document-analysis workflow, not a complete VDR. InvestMatch needs private document storage, investor/room authorization, revocation, and audit controls independently of AI analysis. Existing pitch-deck sharing is not yet verified.

## Decision

Build the VDR as the system of record for rooms, memberships, document versions, permissions, and audit. Treat analysis as an optional, isolated downstream service. Give each analysis job only the explicitly authorized document-version set. Re-check original room authorization whenever a report or evidence link is read.

## Consequences

- VDR access control can be tested and released independently of AI analysis.
- Analysis can be disabled without disabling the VDR.
- Adds job snapshot, provenance, and result-authorization responsibilities.
- No code from the referenced repository is included by this scaffold.
