# BFF pre-auth browser binding

`POST /api/auth/preauth` sets an opaque, random `__Host-vdr-preauth` cookie and returns no binding value. The server-only helper validates and reads the cookie for future BFF OIDC start/callback handlers. Repeated bootstrap requests preserve a valid binding so they do not invalidate outstanding OIDC transactions.

Cookie attributes are `Secure`, `HttpOnly`, `SameSite=Lax`, `Path=/`, with no `Domain` attribute. The value is 32 random bytes encoded as canonical base64url and is unauthenticated correlation material only; it is not a session or authorization credential. Future BFF handlers must keep the value server-side, pass it to the API only over the trusted server-to-server boundary, and never log or echo it.

This primitive does not implement a provider, OIDC start/callback, API integration, application session, authorization, or CSRF policy for future state-changing routes. Do not enable external access based on this endpoint alone.
