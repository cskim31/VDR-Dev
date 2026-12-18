BEGIN;

CREATE TABLE vdr_users (
    id UUID PRIMARY KEY,
    status TEXT NOT NULL CHECK (status IN ('pending', 'active', 'disabled')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- OIDC identity is the exact (issuer, subject) pair. Do not add email as a
-- lookup or uniqueness key: email changes and is not a stable account identity.
CREATE TABLE vdr_external_identities (
    issuer TEXT COLLATE "C" NOT NULL,
    subject TEXT COLLATE "C" NOT NULL,
    user_id UUID NOT NULL REFERENCES vdr_users(id) ON DELETE RESTRICT,
    linked_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (issuer, subject),
    CHECK (issuer <> '' AND issuer = btrim(issuer)),
    CHECK (subject <> '' AND subject = btrim(subject))
);

CREATE INDEX vdr_external_identities_user_id_idx
    ON vdr_external_identities (user_id);

COMMIT;
