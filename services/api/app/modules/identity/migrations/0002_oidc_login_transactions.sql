BEGIN;

-- Raw state is never stored. The nonce and PKCE verifier are AES-GCM encrypted
-- by the application; the browser binding is persisted only as a SHA-256 digest.
CREATE TABLE vdr_oidc_login_transactions (
    state_hash BYTEA PRIMARY KEY CHECK (octet_length(state_hash) = 32),
    browser_binding_hash BYTEA NOT NULL CHECK (octet_length(browser_binding_hash) = 32),
    key_id TEXT NOT NULL CHECK (length(key_id) BETWEEN 1 AND 64),
    aead_nonce BYTEA NOT NULL CHECK (octet_length(aead_nonce) = 12),
    encrypted_secrets BYTEA NOT NULL CHECK (octet_length(encrypted_secrets) >= 16),
    redirect_uri TEXT NOT NULL CHECK (redirect_uri LIKE 'https://%'),
    issued_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CHECK (expires_at > issued_at),
    CHECK (expires_at <= issued_at + INTERVAL '10 minutes')
);

CREATE INDEX vdr_oidc_login_transactions_expires_at_idx
    ON vdr_oidc_login_transactions (expires_at);

COMMIT;
