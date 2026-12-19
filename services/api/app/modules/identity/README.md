# identity module

Resolve a validated external identity to a stable internal principal. Provider-specific token fields and provider SDKs must not enter VDR authorization policy.

## Implemented scaffolding

- Provider-neutral identity and MFA evidence contracts.
- PostgreSQL lookup of exact `(issuer, subject)` links; email matching and automatic provisioning are not used.
- A generic ID-token verifier backed by `joserfc`: it discovers keys only from the configured issuer, checks the discovery issuer exactly, restricts signing algorithms to an explicit asymmetric allowlist, retrieves same-origin or explicitly trusted JWKS over HTTPS, and refreshes once for an unknown key ID with a cooldown.
- A strict claim normalizer that checks issuer, audience/authorized party, time bounds, nonce, subject, authentication time, and an explicitly configured `acr`-to-MFA mapping.
- An OIDC login-flow coordinator that creates state/nonce/PKCE transactions and binds each to a pre-auth browser binding.
- An async PostgreSQL transaction store that persists only a hash of state and browser binding, encrypts nonce and PKCE verifier using AES-256-GCM, atomically consumes matching callbacks once, rejects expired transactions, and prunes expired rows in bounded batches.
- A fail-closed FastAPI dependency for authenticating internal BFF service calls with a file-mounted 32-byte base64url token; it is not yet attached to an identity route.

`OidcTransactionSecretProtector` receives a versioned key ring from deployment secret management. Keep old key IDs available for at least the maximum transaction TTL after rotation. Do not commit key material or put it in a database DSN.

The Next.js BFF now provides a server-only `__Host-vdr-preauth` cookie bootstrap with `Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/`, and no `Domain`. Its server-only reader and service-authorization header helper are not yet wired to API login routes. The BFF must pass the opaque binding to `OidcLoginFlow` only over the authenticated private service channel; the flow persists only its SHA-256 digest.

## Not implemented or approved

- BFF-to-FastAPI OIDC start/callback routes, application sessions, `/api/me`, or protected VDR routes. The cookie and service-auth helpers are scaffolding and do not create an authenticated session.
- A concrete OIDC provider adapter/code-exchange implementation, provider-specific MFA configuration, or production identity-provider selection.
- Deployment Compose secret mounts, operational key rotation automation, or production authentication approval.

Unknown external identities must continue to fail closed. Account linking/enrollment must be an explicit, separately authorized workflow; it must not match by email.
