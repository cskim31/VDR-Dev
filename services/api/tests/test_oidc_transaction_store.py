import pytest

from services.api.app.modules.identity.postgres_login_transaction_store import (
    OidcTransactionSecretProtector,
    OidcTransactionStoreError,
)


AAD = b"binding-to-state-redirect-and-expiry"


def test_aes_gcm_round_trip_keeps_oidc_secrets_out_of_plaintext() -> None:
    protector = OidcTransactionSecretProtector(
        keys={"k1": b"a" * 32},
        active_key_id="k1",
    )

    encrypted = protector.encrypt(
        nonce="oidc-nonce-value",
        code_verifier="pkce-verifier-value",
        associated_data=AAD,
    )

    assert encrypted.key_id == "k1"
    assert len(encrypted.aead_nonce) == 12
    assert b"oidc-nonce-value" not in encrypted.ciphertext
    assert b"pkce-verifier-value" not in encrypted.ciphertext
    assert protector.decrypt(
        key_id=encrypted.key_id,
        aead_nonce=encrypted.aead_nonce,
        ciphertext=encrypted.ciphertext,
        associated_data=AAD,
    ) == ("oidc-nonce-value", "pkce-verifier-value")


def test_aes_gcm_rejects_tampering_and_associated_data_swaps() -> None:
    protector = OidcTransactionSecretProtector(
        keys={"k1": b"a" * 32},
        active_key_id="k1",
    )
    encrypted = protector.encrypt(
        nonce="nonce",
        code_verifier="verifier",
        associated_data=AAD,
    )
    changed_ciphertext = bytearray(encrypted.ciphertext)
    changed_ciphertext[-1] ^= 1

    with pytest.raises(OidcTransactionStoreError) as tamper_error:
        protector.decrypt(
            key_id="k1",
            aead_nonce=encrypted.aead_nonce,
            ciphertext=bytes(changed_ciphertext),
            associated_data=AAD,
        )
    assert tamper_error.value.reason_code == "transaction_secret_integrity_failure"

    with pytest.raises(OidcTransactionStoreError) as aad_error:
        protector.decrypt(
            key_id="k1",
            aead_nonce=encrypted.aead_nonce,
            ciphertext=encrypted.ciphertext,
            associated_data=b"different transaction",
        )
    assert aad_error.value.reason_code == "transaction_secret_integrity_failure"


def test_key_rotation_can_decrypt_short_lived_records_with_previous_key() -> None:
    old_protector = OidcTransactionSecretProtector(
        keys={"old": b"o" * 32},
        active_key_id="old",
    )
    encrypted = old_protector.encrypt(
        nonce="nonce",
        code_verifier="verifier",
        associated_data=AAD,
    )
    rotated_protector = OidcTransactionSecretProtector(
        keys={"old": b"o" * 32, "new": b"n" * 32},
        active_key_id="new",
    )

    assert rotated_protector.decrypt(
        key_id=encrypted.key_id,
        aead_nonce=encrypted.aead_nonce,
        ciphertext=encrypted.ciphertext,
        associated_data=AAD,
    ) == ("nonce", "verifier")
    assert rotated_protector.encrypt(
        nonce="next-nonce",
        code_verifier="next-verifier",
        associated_data=AAD,
    ).key_id == "new"


def test_requires_active_32_byte_key_and_valid_key_id() -> None:
    with pytest.raises(ValueError, match="32 bytes"):
        OidcTransactionSecretProtector(
            keys={"k1": b"short"},
            active_key_id="k1",
        )
    with pytest.raises(ValueError, match="key ID"):
        OidcTransactionSecretProtector(
            keys={"not a valid key id": b"k" * 32},
            active_key_id="not a valid key id",
        )
