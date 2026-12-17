# ADR-0005: Provider-neutral identity, MFA, and web-session proposal

- **Status:** Updated provisional baseline; the product owner prefers a no-license-cost, self-hostable OIDC deployment for on-premises use. No provider has been selected or approved for production.
- **Date:** 2026-11-10 (updated after the on-premises / zero-license-cost preference)
- **Scope:** Architecture decision only. No identity provider, production session, authentication route, or protected data flow is implemented or approved by this document.

## Context

ADR-0004 makes MFA mandatory for every VDR member and assigns FastAPI the authoritative authorization role. The repository currently contains health endpoints plus framework-independent policy primitives. The InvestMatch production repository, identity provider, deployment topology, and hosting constraints have not been inspected. A concrete provider integration would therefore be premature.

The product owner requires the VDR to operate on-premises without a required paid managed-identity subscription. The identity component must also be replaceable later without changing VDR membership, authorization, or audit semantics.

## Accepted provisional direction

1. **Use OIDC with Authorization Code flow and PKCE.** Keep provider credentials and token exchange server-side. Do not put long-lived access or refresh tokens in browser local storage.
2. **Prefer a self-hosted, no-license-cost OIDC provider for the initial deployment.** Keycloak is a candidate for evaluation, not a final provider selection. Existing platform identity may be inspected as an option, but the VDR must not depend on platform APIs at runtime. Do not introduce a paid managed IdP as a prerequisite.
3. **Keep the provider replaceable behind a provider-neutral identity boundary.** The VDR authorization domain consumes a normalized internal principal and trusted MFA assurance result, not provider-specific token fields or SDK types. OIDC issuer, client, and claim mappings belong in configuration/adapter code rather than VDR policy logic.
4. **Use a stable internal user identifier.** Store the external identity link as the pair `(issuer, subject)` and map it to an internal immutable user ID. Do not use email address as the authorization or account-linking key. Memberships, approvals, and audit events reference the internal ID so a provider change does not rewrite VDR history.
5. **Prefer a same-origin Next.js backend-for-frontend (BFF) session.** Give the browser only an opaque, host-only session cookie marked `Secure`, `HttpOnly`, and `SameSite=Lax`; keep session state server-side. Provisional pilot targets remain a **15-minute idle timeout** and **8-hour absolute session lifetime**. Require re-authentication for security-sensitive administrative changes. Session-store technology, rotation details, exact triggers, and final timeout approval remain subject to platform and security review.
6. **Protect cookie-authenticated state changes against CSRF.** Use an anti-CSRF mechanism plus Origin/Referer validation as appropriate; do not treat `SameSite` alone as the complete control. Validate OIDC callback `state`, `nonce`, and PKCE.
7. **Keep FastAPI as the authorization authority.** It must resolve the principal, room membership, role, MFA status, current ACL, and requested action from trusted server-side state on every protected request. Never accept browser-supplied user IDs, role names, organization IDs, or MFA assertions as authority. Secure the BFF-to-API identity assertion for the actual network topology.
8. **Require MFA for every VDR role.** Prefer TOTP or WebAuthn/passkeys to avoid per-message SMS charges. Normalize a documented provider assurance signal server-side; do not assume a generic `amr` value or ID-token field has equivalent meaning across providers.
9. **Fail closed for recovery and provider outages.** Use the chosen provider's documented strong account/MFA recovery process; do not add an app-side helpdesk MFA bypass. Audit recovery and factor re-enrollment events. Deactivation, session revocation, provider outage, invalid assurance claims, and unavailable membership/ACL lookups must never silently downgrade access.

## Provider-change requirements

- Keep provider-specific discovery, claim interpretation, login/callback handling, and logout behind a replaceable adapter boundary.
- Preserve internal user IDs, room memberships, approval history, and audit actor references when changing providers.
- Link a replacement provider identity only through an explicit, verified migration or account-linking flow. Never auto-link accounts solely because email addresses match.
- Invalidate all active sessions and provider-derived assertions during a provider migration; require users to authenticate again and verify MFA before restoring access.
- Test login, MFA assurance mapping, logout/revocation, recovery, and deactivation against the replacement provider before cutover. Maintain a rollback plan that does not weaken MFA or authorization.

## Cost and operational note

A self-hosted OIDC provider and the OIDC/BFF patterns can avoid a mandatory identity-provider subscription or per-user license. This does **not** mean zero total cost: server resources, updates, backups, monitoring, security operations, and implementation effort remain. Avoid SMS-based MFA if zero per-message charges are required. Email delivery for invitations or recovery is a separate operational choice and is not implied by OIDC.

## Alternatives considered

- **Managed OIDC provider:** technically viable, but not the preferred baseline because it may create a recurring subscription and external runtime dependency.
- **Build and store application passwords:** not recommended; it adds password storage, reset, MFA, abuse prevention, breach response, and recovery responsibilities.
- **Give the browser bearer tokens and let it call FastAPI directly:** not recommended as the default because token theft and browser storage/XSS risks become harder to contain.
- **Select Keycloak immediately:** deferred until the actual platform/deployment, account lifecycle, supported assurance claims, recovery behavior, upgrade path, and resource requirements are checked. Keycloak remains an evaluation candidate, not an approved dependency.

## Decisions and verification still required

- Inspect the actual on-premises deployment and existing identity/account lifecycle before selecting a provider.
- Verify the candidate provider's MFA assurance claims, recovery controls, logout/revocation behavior, account deactivation, outage behavior, data persistence, backup/restore, and resource requirements.
- Confirm the provisional 15-minute idle / 8-hour absolute session targets and precise re-authentication triggers with the security reviewer.
- Define the server-side session store, key rotation, BFF-to-API assertion, provider migration runbook, and cookie/CSRF controls.
- Test missing/invalid/expired/revoked session, failed MFA, CSRF, cross-room membership, user deactivation, and revocation propagation using synthetic accounts.
- Do not add protected data routes or claim production authentication is implemented until the provider and deployment boundary have been selected and the security gates have passed.

## Consequences and gate

This ADR records a provider-neutral, self-hosted preference; it does not authorize production authentication or protected routes. Until provider selection and the verification above are approved, continue only with non-sensitive scaffolding and synthetic-data tests. No paid managed IdP is required by this design, and provider replacement must not alter VDR authorization policy or audit history.
