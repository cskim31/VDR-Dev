# ADR-0005: Identity, MFA, and web-session proposal

- **Status:** Provisional design baseline accepted by the product owner; vendor selection and production integration remain pending platform/security review
- **Date:** 2026-11-10
- **Scope:** Decision proposal only. No identity provider, production session, authentication route, or protected data flow is implemented or approved by this document.

## Context

ADR-0004 makes MFA mandatory for every VDR member and assigns FastAPI the authoritative authorization role. The repository currently contains only health endpoints plus framework-independent policy primitives. The InvestMatch production repository, identity provider, deployment topology, and hosting constraints have not been inspected. A concrete vendor or production integration would therefore be premature.

## Accepted provisional direction

The product owner selected the managed-OIDC and same-origin BFF/session direction as the provisional design baseline. This is not approval to implement production authentication or protected routes. Vendor choice, platform compatibility, exact session controls, and security/legal review remain open.

1. **Use managed OpenID Connect (OIDC), not a bespoke password store.** Select the provider only after checking the actual InvestMatch platform, account lifecycle, tenant model, MFA assurance signals, recovery requirements, regional/privacy constraints, and commercial terms.
2. **Use OIDC Authorization Code flow with PKCE.** Keep provider credentials and token exchange on the server side where the chosen topology permits. Do not put long-lived access or refresh tokens in browser local storage.
3. **Prefer a same-origin Next.js backend-for-frontend (BFF) session.** Give the browser only an opaque, host-only session cookie marked `Secure`, `HttpOnly`, and `SameSite=Lax`; keep session state server-side. The product owner selected provisional pilot targets of a **15-minute idle timeout** and **8-hour absolute session lifetime**. Require re-authentication for security-sensitive administrative changes. Session-store technology, rotation details, exact triggers, and final timeout approval remain subject to platform and security review.
4. **Protect cookie-authenticated state changes against CSRF.** Use an anti-CSRF mechanism plus Origin/Referer validation as appropriate; do not treat `SameSite` alone as the complete control. OIDC callback protections (`state`, `nonce`, and PKCE) must be validated.
5. **Keep FastAPI as the authorization authority.** It must resolve the principal, room membership, role, MFA status, current ACL, and requested action from trusted server-side state on every protected request. Never accept browser-supplied user IDs, role names, organization IDs, or “MFA verified” booleans as authority. Define and secure the BFF-to-API identity assertion after the actual network topology is known.
6. **Require MFA for every VDR role.** Enforce this through the chosen identity provider and have the backend validate a provider-documented, trustworthy assurance signal. Normalize that signal server-side; do not assume that a generic `amr` value or an ID-token field has the same meaning across providers.
7. **Fail closed for recovery and provider outages.** Use the chosen identity provider's documented strong account/MFA recovery process; do not add an app-side helpdesk MFA bypass. Audit recovery and factor re-enrollment events. If recovery cannot establish the required assurance, keep VDR access blocked until an approved recovery path succeeds. Deactivation, session revocation, provider outage, invalid assurance claims, and unavailable membership/ACL lookups must never silently downgrade access. There is no support-staff bypass in the current policy.

## Alternatives considered

- **Build and store application passwords:** not recommended for this stage because it adds password storage, reset, MFA, abuse prevention, breach response, and account-recovery responsibilities before the platform context is known.
- **Give the browser bearer tokens and let it call FastAPI directly:** not recommended as the default because token theft and browser storage/XSS risks become harder to contain. Reconsider only if the existing platform topology requires it and a threat review approves the design.
- **Select a specific identity vendor now:** deferred. No actual InvestMatch identity integration or deployment constraints have been verified.

## Product-owner decisions still required

- Confirm the selected direction against the actual platform and deployment topology before implementation; no provider has been selected.
- The product owner selected provisional pilot targets of 15 minutes idle / 8 hours absolute, with re-authentication for security-sensitive administrative changes. Security review must validate the final values and precise trigger list before implementation.
- The product owner prefers recovery through the managed identity provider only, with no app-side MFA bypass and auditable recovery/re-enrollment. Verify that the chosen provider's recovery process meets the required identity-assurance standard before selection.
- Which identity provider, data region, and contractual/privacy conditions are acceptable after the actual platform and legal requirements are reviewed?

## Required verification before implementation

- Document the browser, Next.js server, FastAPI, identity provider, and data-store trust boundaries for the real deployment target.
- Verify supported MFA assurance claims, logout/revocation behavior, recovery controls, account deactivation, and provider outage handling.
- Validate the provisional 15-minute idle / 8-hour absolute session targets and precise re-authentication triggers with the security reviewer before implementation.
- Test missing/invalid/expired/revoked session, failed MFA, CSRF, cross-room membership, user deactivation, and revocation propagation using synthetic accounts.
- Confirm that every route and data-access path invokes the authoritative FastAPI policy and cannot trust client-selected scope.

## Consequences and gate

This proposal does not authorize production authentication or protected routes. Until the open decisions and verification above are approved, continue only with design artifacts, threat models, and synthetic-data tests. Provider selection, deployment design, legal/privacy review, and production readiness remain separate gates.
