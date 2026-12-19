# BFF-to-FastAPI service secret (deployment note)

The BFF and FastAPI use one random service credential only for private server-to-server identity calls. It is not an end-user session, OIDC transaction-encryption key, database password, or authorization grant.

## Provisioning

1. Generate 32 random bytes and encode them as unpadded base64url (43 characters), for example with `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'`. Run this locally in a trusted environment; never paste the generated value into chat, source control, a ticket, or an ordinary terminal transcript.
2. Save the single-line value in a host file outside the repository. Restrict access to the deployment operator and Docker daemon (for a single-user host, start with mode `0600`). Protect backups of this file as a secret.
3. In the application Compose file, declare it as a file-backed Compose secret and grant it only to the `web` and `api` services. Mount it read-only as `/run/secrets/vdr_bff_shared_secret`. Do not publish the API, database, or storage ports. Keep any host source path in an untracked deployment environment file; never place the actual path in this repository.
4. Both services may set `VDR_BFF_SHARED_SECRET_FILE` to the in-container path if a non-default mount location is needed. The default is `/run/secrets/vdr_bff_shared_secret`.

Example Compose shape (adapt service names in the deployment file; no host path or secret value belongs here):

```yaml
secrets:
  vdr_bff_shared_secret:
    file: ${VDR_BFF_SHARED_SECRET_SOURCE:?Set in an untracked deployment environment file}

services:
  web:
    secrets:
      - source: vdr_bff_shared_secret
        target: vdr_bff_shared_secret
        mode: 0400
  api:
    secrets:
      - source: vdr_bff_shared_secret
        target: vdr_bff_shared_secret
        mode: 0400
    # No public `ports:` mapping for FastAPI.
```

## Rotation and failure behavior

For the initial single-host deployment, replace the protected source file and restart both BFF and API together so they use the same token. If the file is missing, unreadable, malformed, or not exactly a canonical 32-byte base64url token, internal identity requests fail closed. Plan dual-key overlap before rolling/multi-instance deployment; it is not implemented.

Do not log `Authorization`, `browser_binding`, OIDC `code`/`state`, or token contents. The service token does not replace transaction binding, one-time consume, OIDC verification, MFA evidence, or authorization checks.
