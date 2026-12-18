# identity module

Resolve a validated external identity to a stable internal principal. Provider-specific token fields and provider SDKs must not enter VDR authorization policy.

## Implemented scaffolding

- Provider-neutral identity and MFA evidence contracts.
- PostgreSQL lookup of exact `(issuer, subject)` links; email matching and automatic provisioning are not used.
- A generic ID-token verifier backed by `joserfc`: it discovers keys only from the configured issuer, checks the discovery issuer exactly, restricts signing algorithms to an explicit asymmetric allowlist, retrieves same-origin or explicitly trusted JWKS over HTTPS, and refreshes once for an unknown key ID with a cooldown.
- A strict claim normalizer that checks issuer, audience/authorized party, time bounds, nonce, subject, authentication time, and an explicitly configured `acr`-to-MFA mapping.

Use `OidcIdTokenVerifier` before `normalize_verified_id_token_claims`. The latter is not a JWT/JWS verifier by itself. Neither component accepts generic `amr` or email as MFA or identity evidence. The provider-specific `acr` mapping must be configured from the selected provider's documentation before login can be enabled.

## Not implemented or approved

- Authorization-code exchange, browser callback and state/PKCE transaction handling, a concrete provider configuration, login routes, sessions, `/api/me`, protected VDR routes, or production authentication approval.
- Provider selection. No actual IdP has been connected or approved for production.

Unknown external identities must continue to fail closed. Account linking/enrollment must be an explicit, separately authorized workflow; it must not match by email.
