# identity module

Resolve a validated external identity to a stable internal principal. Provider-specific token fields and provider SDKs must not enter VDR authorization policy.

## Implemented scaffolding

- Provider-neutral identity and MFA evidence contracts.
- PostgreSQL lookup of exact `(issuer, subject)` links; email matching and automatic provisioning are not used.
- A strict claim normalizer that checks issuer, audience/authorized party, time bounds, nonce, subject, authentication time, and an explicitly configured `acr`-to-MFA mapping.

The claim normalizer is **not** a JWT/JWS verifier. Call it only after a vetted OIDC library has verified the ID-token signature using trusted issuer/JWKS configuration. It intentionally does not accept generic `amr` or email as MFA or identity evidence.

## Not implemented or approved

- OIDC discovery/JWKS retrieval, signature verification, authorization-code exchange, callback/state handling, concrete provider adapter, MFA claim mapping, login routes, sessions, `/api/me`, or protected VDR routes.
- Production identity-provider selection or production authentication approval.

Unknown external identities must continue to fail closed. Account linking/enrollment must be an explicit, separately authorized workflow; it must not match by email.
