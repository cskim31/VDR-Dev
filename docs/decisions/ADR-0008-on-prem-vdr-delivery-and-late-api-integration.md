# ADR-0008: On-premises VDR delivery and late platform-API integration

- **Status:** Product delivery direction accepted; deployment topology and integration contract pending
- **Date:** 2026-11-10
- **Scope:** VDR deliverable and its eventual on-premises installation only. This ADR does not authorize inclusion of private application source or non-VDR services in this repository.

## Context

The product owner clarified that the VDR is intended to run on premises as a separately delivered system and be connected to the actual platform API only at a later integration stage. The private application source and runtime are not available in this repository. A prior source listing and excerpts must not be copied into public Git or treated as a complete architecture review.

The repository remains a design scaffold. Existing technology choices and deployment notes are provisional and do not establish compatibility with the target on-premises environment.

## Decision

### 1. Keep the deliverable limited to the VDR

The VDR scope includes its own room and membership policy, document/version lifecycle, private storage boundary, safe preview, download-approval flow, and audit requirements. Do not add or copy private platform API implementation, unrelated application modules, or AI/financial/ESG/crawler service logic into this deliverable. Analysis remains outside this VDR scope and cannot expand VDR permissions.

### 2. Treat Git as source/version management, not a production dependency

- The on-premises VDR must not require a live GitHub connection to start or serve VDR requests.
- Deliver and install a versioned VDR artifact through an explicitly approved deployment process. Production secrets, customer data, model caches, runtime datasets, and credentials are not part of the source artifact or public Git history.
- The deployment is on premises, but this alone does not imply an air-gapped environment. Outbound network dependencies must be enumerated and approved before deployment; none are assumed by this ADR.

### 3. Defer actual platform-API connection until the VDR passes its own gates

- Design a technology-neutral integration boundary early enough to avoid coupling the VDR UI to private API implementation details.
- Implement and test the VDR's own room/document authorization, membership revocation, download approval, and audit behavior with synthetic identities and documents before connecting the actual platform API.
- Add the actual API integration as a later adapter/integration stage. Its endpoint mapping, identity claims, session trust, and lifecycle events must be verified in the private environment; none may be guessed from partial source excerpts.
- The VDR must enforce its own server-side room, folder, document/version, and download policy. An identity or membership assertion from another service may establish a principal only after trusted server-side validation; it must not bypass or widen VDR ACLs.
- Do not put private API code, secrets, production identifiers, or internal business logic into this repository or a public patch. Use synthetic examples and abstract interface contracts here.

### 4. Validate the on-premises target before claiming deployability

Before packaging for a real host, confirm the target operating system/runtime, network boundaries, reverse proxy/TLS, identity path, database, private object storage, key management, backups, preview isolation, malware scanning, logging, monitoring, and update/rollback process. These choices remain provisional until reviewed against the actual environment.

### 5. Preserve an evolvable and hardenable design

- Keep deployment and integration choices replaceable through explicit, versioned interfaces; do not bake the current single-server development profile, a specific provider, or an unverified private-API detail into VDR policy.
- Design the development deployment so it can later move to stronger host, network, and storage isolation without changing the meaning of room membership or document ACLs.
- Version configuration and data schemas; provide reviewed migrations, recovery, and rollback procedures before storing confidential data.
- Preserve security invariants as the system evolves: deny-by-default authorization, live ACL/revocation checks, fail-closed delivery, least privilege, and auditable changes. Improvements may strengthen these controls; weakening them requires an explicit product-owner decision, threat review, and tests.
- Future extensibility is not a reason to defer the minimum controls required for the current deployment stage.

## Consequences

- VDR policy and tests can advance without access to the private application source or large runtime/cache directories.
- UI and workflow demonstrations must use synthetic data until server-side authorization and storage are integrated and reviewed.
- A stable API contract and adapter boundary are design prerequisites, but the actual private API connection remains deferred.
- No statement in this ADR establishes production readiness, deployment compatibility, or approval to use confidential data.

## Open items before on-premises implementation

1. Specify the target host topology, OS/runtime, container or service-management approach, network zones, and inbound/outbound rules.
2. Define the technology-neutral identity and lifecycle contract and decide which service is authoritative for each identity attribute; validate this only in the private environment.
3. Select and threat-model database, private object storage, tenant/room key boundaries, backup/restore, malware scanning, and preview isolation.
4. Define artifact provenance, integrity verification, dependency inventory, secret injection, update, rollback, and vulnerability-response processes.
5. Complete VDR-only authorization and delivery tests before integration, including per-investor revocation and denial of outstanding unredeemed download capabilities.
6. Approve any required external dependencies (such as identity, email, or scanning services) and their privacy/network implications; do not silently add them.

## Implementation gate

Do not connect confidential production data or the private API until the VDR-only policy, authorization tests, storage/delivery design, and on-premises deployment review are complete. This ADR records scope and sequencing only; it does not approve production integration.
