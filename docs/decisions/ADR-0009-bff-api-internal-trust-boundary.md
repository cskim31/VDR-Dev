# ADR-0009: BFF–API internal identity trust boundary

- Status: Accepted for the internal service-authentication pattern and file-backed Compose secret; endpoint contract remains provisional
- Date: 2026-11-10
- Decision owners: VDR project
- Related: ADR-0003 (OpenAPI contract), ADR-0005 (identity/session proposal), ADR-0008 (on-prem delivery boundary)

## Context

The Next.js BFF owns browser-facing routes and the `__Host-vdr-preauth` cookie. FastAPI owns OIDC transaction coordination, identity validation/resolution, and the PostgreSQL transaction store. The browser must not call FastAPI directly, receive the pre-auth binding, or receive provider tokens. The deployment target is a single on-premises host running containers behind a public reverse proxy; actual host details and proxy policy remain deployment configuration, not public repository data.

The pre-auth cookie bootstrap now exists, but there is no OIDC start/callback route or BFF-to-FastAPI identity endpoint. A private container network alone identifies a network location, not the calling service. The API therefore needs an explicit server-to-server caller check before identity routes are added.

## Decision

### Network boundary

1. The public reverse proxy routes browser traffic only to the Next.js BFF.
2. FastAPI, PostgreSQL, and VDR storage have no public host-published ports. FastAPI is reachable only on a private container network shared with the BFF and the required data services.
3. The BFF-to-FastAPI identity calls use server-side HTTP requests. CORS is not an authentication control and is not used as a substitute for service authentication.
4. `/health` remains a non-sensitive liveness endpoint. It must not expose identity, database, or secret state.

### BFF service authentication

1. Identity endpoints require `Authorization: Bearer <service-secret>` in addition to private-network reachability.
2. Generate exactly 32 random bytes and encode them as canonical unpadded base64url (43 characters). Store the one-line token in a host file outside the repository, restrict its permissions, and mount it read-only into both containers as the Compose secret `vdr_bff_shared_secret` at `/run/secrets/vdr_bff_shared_secret`. `VDR_BFF_SHARED_SECRET_FILE` may override that in-container path. Never commit the token or host source path, place the token in the database DSN, return it to a browser, or log it.
3. The BFF and API compare the configured secret using a constant-time comparison. Missing or invalid configuration fails closed; identity routes return a generic 401/503 without revealing which credential check failed.
4. This credential authenticates the BFF service only. It is not an end-user session, MFA proof, authorization grant, or substitute for the browser-binding check.
5. The BFF service secret is independent of PostgreSQL credentials and the AES-GCM OIDC transaction key ring. For the initial single-host setup, rotate by replacing the protected source file and restarting both services together; zero-downtime multi-key overlap is not implemented and must be designed before a multi-instance production rollout.
6. Request/response logging and tracing must redact the authorization header, `browser_binding`, authorization `code`, `state`, and all OIDC tokens/secrets.

### Proposed internal request contract (not implemented by this ADR)

All routes below are private API routes, not public browser endpoints. They require the service bearer credential and JSON content type. Exact route names may be aligned with the API router when implementation begins.

#### Start

- `POST /internal/v1/identity/oidc/start`
- Request body: `{ "browser_binding": "<opaque-cookie-value>" }`
- The BFF reads `__Host-vdr-preauth` server-side and sends the value only over this authenticated server-to-server request. It must never return or log the value.
- FastAPI validates the request, starts the provider-neutral `OidcLoginFlow`, and stores a transaction bound to the digest of the browser binding.
- Proposed response: `{ "authorization_url": "<validated-provider-authorization-url>" }`. The BFF issues a redirect; it does not expose an arbitrary URL as a client-controlled redirect. The adapter must constrain the URL to the configured provider origin.
- Do not automatically retry a start request unless an idempotency policy is designed; a retry can create another transaction.

#### Callback

- Browser callback terminates at the BFF, not at a public FastAPI route.
- BFF calls `POST /internal/v1/identity/oidc/callback` with `{ "state": "...", "code": "...", "browser_binding": "..." }` using the service bearer credential.
- FastAPI atomically consumes the transaction only when state, expiry, and binding match, then performs provider-adapter code exchange and verification. The callback must not be retried blindly because consumption is one-time.
- The API response must never contain ID/access/refresh tokens, nonce, PKCE verifier, or the raw browser binding. The normalized identity/session hand-off shape is intentionally deferred to a separate session decision; no application session is defined here.

### Error and logging rules

- Missing/invalid BFF service credential: generic `401` (or startup failure for missing server configuration).
- Invalid, expired, mismatched, or replayed transaction: generic client-safe denial; do not reveal whether a state exists.
- Provider/network failure: sanitized server error with a correlation ID; do not include tokens, authorization codes, or secret values.
- No request body containing `code`, `state`, or `browser_binding` may be captured in ordinary access logs or traces.

## Consequences

- The public reverse proxy can remain pointed at the BFF while API/data services remain unpublished.
- The pre-auth cookie is only an unauthenticated browser-binding value. Service authentication and atomic transaction consumption are separate controls.
- A single-host private network plus a rotated service secret is the initial on-premises design. If services move across hosts or trust zones, revisit transport protection and consider mTLS.
- No concrete OIDC provider, login/callback implementation, application session, protected route, production secret-loader, or production approval is selected or implemented by this ADR.

## Follow-up gates before endpoint implementation

1. Add the application Compose deployment wiring and verify that only the BFF/API containers receive the read-only secret mount; keep its host source path outside Git.
2. Confirm the private container-network topology and ensure API, database, and storage ports are not published.
3. Decide the callback/session hand-off in a separate ADR; preserve provider neutrality and fail-closed identity resolution.
4. Select and document a provider only in a later, explicitly approved phase.
