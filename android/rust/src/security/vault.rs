use aes_gcm::{
    aead::{Aead, KeyInit, Payload},
    Aes256Gcm, Nonce,
};
use base64::{engine::general_purpose::STANDARD as B64, Engine as _};
use pbkdf2::pbkdf2_hmac;
use rand::Rng;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha512};

const VAULT_FORMAT: &str = "KYOKO-E2EE-VAULT-1";
const AAD: &[u8] = b"KYOKO-E2EE-V1";
const KDF_ITERS: u32 = 200_000;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct E2eeVault {
    pub format: String,
    pub algorithm: String,
    pub kdf_iterations: u32,
    pub salt_b64: String,
    pub nonce_b64: String,
    pub ciphertext_b64: String,
    pub sha512: String,
}

pub fn encrypt_e2ee_vault(json_payload: &str, passphrase: &str) -> Result<String, String> {
    if passphrase.len() < 6 {
        return Err("Passphrase must be at least 6 characters.".to_string());
    }
    let mut salt = [0u8; 16];
    let mut nonce_bytes = [0u8; 12];
    let mut rng = rand::rng();
    rng.fill_bytes(&mut salt);
    rng.fill_bytes(&mut nonce_bytes);

    let mut key = [0u8; 32];
    pbkdf2_hmac::<Sha512>(passphrase.as_bytes(), &salt, KDF_ITERS, &mut key);

    let cipher = Aes256Gcm::new_from_slice(&key).map_err(|e| e.to_string())?;
    let nonce = Nonce::from(nonce_bytes);
    let ct = cipher
        .encrypt(
            &nonce,
            Payload {
                msg: json_payload.as_bytes(),
                aad: AAD,
            },
        )
        .map_err(|e| format!("Encryption error: {e}"))?;

    let mut h = Sha512::new();
    h.update(&ct);
    let sha = hex::encode(h.finalize());

    let vault = E2eeVault {
        format: VAULT_FORMAT.to_string(),
        algorithm: "AES-256-GCM+PBKDF2-SHA512".to_string(),
        kdf_iterations: KDF_ITERS,
        salt_b64: B64.encode(salt),
        nonce_b64: B64.encode(nonce_bytes),
        ciphertext_b64: B64.encode(ct),
        sha512: sha,
    };
    serde_json::to_string_pretty(&vault).map_err(|e| e.to_string())
}

pub fn decrypt_e2ee_vault(vault_json: &str, passphrase: &str) -> Result<String, String> {
    let vault: E2eeVault = serde_json::from_str(vault_json).map_err(|_| "Invalid E2EE vault file.".to_string())?;
    if vault.ciphertext_b64.is_empty() {
        return Err("Invalid E2EE vault object.".to_string());
    }
    let salt = B64.decode(&vault.salt_b64).map_err(|_| "Corrupted vault salt.".to_string())?;
    let nonce_bytes = B64.decode(&vault.nonce_b64).map_err(|_| "Corrupted vault nonce.".to_string())?;
    let ct = B64.decode(&vault.ciphertext_b64).map_err(|_| "Corrupted ciphertext.".to_string())?;
    let nonce_arr: [u8; 12] = nonce_bytes
        .try_into()
        .map_err(|_| "Invalid nonce length.".to_string())?;

    let iters = vault.kdf_iterations.clamp(10_000, 1_000_000);
    let mut key = [0u8; 32];
    pbkdf2_hmac::<Sha512>(passphrase.as_bytes(), &salt, iters, &mut key);

    let cipher = Aes256Gcm::new_from_slice(&key).map_err(|e| e.to_string())?;
    let nonce = Nonce::from(nonce_arr);
    let pt = cipher
        .decrypt(&nonce, Payload { msg: &ct, aad: AAD })
        .map_err(|_| "Decryption failed: wrong passphrase or tampered vault.".to_string())?;
    String::from_utf8(pt).map_err(|_| "Vault payload is not valid UTF-8 JSON.".to_string())
}
