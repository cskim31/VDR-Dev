# identity module

Resolve a validated external identity to a stable internal principal. Provider-specific token fields and provider SDKs must not enter VDR authorization policy.

## Implemented scaffolding

- Provider-neutral identity and MFA evidence contracts.
- PostgreSQL lookup of exact `(issuer, subject)` links; email matching and automatic provisioning are not used.
- A generic ID-token verifier backed by `joserfc`: it discovers keys only from the configured issuer, checks the discovery issuer exactly, restricts signing algorithms to an explicit asymmetric allowlist, retrieves same-origin or explicitly trusted JWKS over HTTPS, and refreshes once for an unknown key ID with a cooldown.
- A strict claim normalizer that checks issuer, audience/authorized party, time bounds, nonce, subject, authentication time, and an explicitly configured `acr`-to-MFA mapping.
- A login-flow coordinator that creates server-side state/nonce/PKCE transactions, binds them to a pre-auth browser-session secret, and atomically consumes the transaction before code exchange. Its store contract requires constant-time binding comparison and one-time consume semantics.

Use `OidcIdTokenVerifier` before `normalize_verified_id_token_claims`. The latter is not a JWT/JWS verifier by itself. Neither component accepts generic `amr` or email as MFA or identity evidence. The provider-specific `acr` mapping must come from the selected provider's documentation before login can be enabled.

`OidcLoginFlow` requires the BFF to supply a random pre-auth browser binding held in a host-only `Secure`, `HttpOnly`, `SameSite=Lax` cookie and server-side session. The flow stores only its SHA-256 digest. The transaction-store implementation must be shared and atomic across API workers; the in-memory test fake is not suitable for deployment.

## Not implemented or approved

- A production transaction-store implementation, FastAPI login/callback routes, pre-auth/session cookie issuance, application sessions, `/api/me`, or protected VDR routes.
- A concrete OIDC provider adapter/code-exchange implementation, provider-specific MFA configuration, or production identity-provider selection.
- Production authentication approval.

Unknown external identities must continue to fail closed. Account linking/enrollment must be an explicit, separately authorized workflow; it must not match by email.
