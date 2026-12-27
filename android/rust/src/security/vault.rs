use crate::config::{AppSettings, HistoryItem, UploadRecord};
use aes_gcm::{
    aead::{Aead, KeyInit, Payload},
    Aes256Gcm, Nonce,
};
use argon2::{Algorithm, Argon2, Params, Version};
use base64::{engine::general_purpose::STANDARD as B64, Engine as _};
use pbkdf2::pbkdf2_hmac;
use rand::Rng;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha512};
use std::sync::atomic::{compiler_fence, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

const VAULT_FORMAT: &str = "KYOKO-E2EE-VAULT-1";
pub const VAULT_BUNDLE_VERSION: &str = "1.4.0";
const ALG_ARGON2ID: &str = "AES-256-GCM+ARGON2ID";
const ALG_PBKDF2: &str = "AES-256-GCM+PBKDF2-SHA512";
const AAD: &[u8] = b"KYOKO-E2EE-V1";

const ARGON2_MEM_KIB: u32 = 65_536;
const ARGON2_TIME: u32 = 3;
const ARGON2_PAR: u32 = 4;
const MIN_ARGON2_MEM_KIB: u32 = 16_384;
const MAX_ARGON2_MEM_KIB: u32 = 262_144;
const MIN_ARGON2_TIME: u32 = 2;
const MAX_ARGON2_TIME: u32 = 10;
const MIN_ARGON2_PAR: u32 = 1;
const MAX_ARGON2_PAR: u32 = 8;

const MIN_PBKDF2_ITERS: u32 = 100_000;
const MAX_PBKDF2_ITERS: u32 = 500_000;
pub const MAX_VAULT_JSON_BYTES: usize = 1_048_576;
pub const MAX_VAULT_HISTORY_ENTRIES: usize = 500;
pub const MAX_VAULT_UPLOAD_ENTRIES: usize = 500;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct E2eeBackupBundle {
    pub version: String,
    pub exported_at: u64,
    pub settings: AppSettings,
    #[serde(default)]
    pub history: Vec<HistoryItem>,
    #[serde(default)]
    pub uploads: Vec<UploadRecord>,
}

#[derive(Debug)]
pub enum DecryptedVaultPayload {
    Bundle {
        settings: AppSettings,
        history: Option<Vec<HistoryItem>>,
        uploads: Option<Vec<UploadRecord>>,
    },
    LegacySettings(String),
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct E2eeVault {
    pub format: String,
    pub algorithm: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kdf: Option<String>,
    pub kdf_iterations: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kdf_memory_kib: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kdf_parallelism: Option<u32>,
    pub salt_b64: String,
    pub nonce_b64: String,
    pub ciphertext_b64: String,
    pub sha512: String,
}

#[inline]
fn wipe_bytes(buf: &mut [u8]) {
    for b in buf.iter_mut() {
        unsafe { std::ptr::write_volatile(b, 0) };
    }
    compiler_fence(Ordering::SeqCst);
}

fn ct_eq(a: &[u8], b: &[u8]) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut diff = 0u8;
    for (x, y) in a.iter().zip(b.iter()) {
        diff |= x ^ y;
    }
    diff == 0
}

fn derive_argon2id_key(
    passphrase: &str,
    salt: &[u8],
    mem_kib: u32,
    time_cost: u32,
    parallelism: u32,
    out: &mut [u8; 32],
) -> Result<(), String> {
    let params = Params::new(mem_kib, time_cost, parallelism, Some(32))
        .map_err(|e| format!("Invalid Argon2id parameters: {e}"))?;
    let a2 = Argon2::new(Algorithm::Argon2id, Version::V0x13, params);
    a2.hash_password_into(passphrase.as_bytes(), salt, out)
        .map_err(|e| format!("Argon2id key derivation failed: {e}"))
}

pub fn encrypt_e2ee_vault(json_payload: &str, passphrase: &str) -> Result<String, String> {
    if passphrase.chars().count() < 12 {
        return Err("Passphrase must be at least 12 characters.".to_string());
    }
    let mut salt = [0u8; 16];
    let mut nonce_bytes = [0u8; 12];
    let mut rng = rand::rng();
    rng.fill_bytes(&mut salt);
    rng.fill_bytes(&mut nonce_bytes);

    let mut key = [0u8; 32];
    if let Err(e) = derive_argon2id_key(passphrase, &salt, ARGON2_MEM_KIB, ARGON2_TIME, ARGON2_PAR, &mut key) {
        wipe_bytes(&mut key);
        return Err(e);
    }

    let cipher = Aes256Gcm::new_from_slice(&key).map_err(|e| {
        wipe_bytes(&mut key);
        e.to_string()
    })?;
    let nonce = Nonce::from(nonce_bytes);
    let ct_res = cipher.encrypt(
        &nonce,
        Payload {
            msg: json_payload.as_bytes(),
            aad: AAD,
        },
    );
    wipe_bytes(&mut key);
    let ct = ct_res.map_err(|e| format!("Encryption error: {e}"))?;

    let mut h = Sha512::new();
    h.update(&ct);
    let sha = hex::encode(h.finalize());

    let vault = E2eeVault {
        format: VAULT_FORMAT.to_string(),
        algorithm: ALG_ARGON2ID.to_string(),
        kdf: Some("argon2id".to_string()),
        kdf_iterations: ARGON2_TIME,
        kdf_memory_kib: Some(ARGON2_MEM_KIB),
        kdf_parallelism: Some(ARGON2_PAR),
        salt_b64: B64.encode(salt),
        nonce_b64: B64.encode(nonce_bytes),
        ciphertext_b64: B64.encode(ct),
        sha512: sha,
    };
    let out = serde_json::to_string_pretty(&vault).map_err(|e| e.to_string())?;
    if out.len() > MAX_VAULT_JSON_BYTES {
        return Err("Encrypted backup exceeds the 1 MB vault size limit.".to_string());
    }
    Ok(out)
}

pub fn build_e2ee_bundle_json(
    settings: &AppSettings,
    history: &[HistoryItem],
    uploads: &[UploadRecord],
) -> Result<String, String> {
    let exported_at = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0);
    let hist_end = history.len().min(MAX_VAULT_HISTORY_ENTRIES);
    let up_end = uploads.len().min(MAX_VAULT_UPLOAD_ENTRIES);
    let bundle = E2eeBackupBundle {
        version: VAULT_BUNDLE_VERSION.to_string(),
        exported_at,
        settings: settings.clone(),
        history: history[..hist_end].to_vec(),
        uploads: uploads[..up_end].to_vec(),
    };
    serde_json::to_string(&bundle).map_err(|e| format!("Failed serializing backup bundle: {e}"))
}

pub fn parse_decrypted_vault_payload(plaintext: &str) -> Result<DecryptedVaultPayload, String> {
    let value: serde_json::Value =
        serde_json::from_str(plaintext).map_err(|e| format!("Invalid vault payload JSON: {e}"))?;
    let obj = value
        .as_object()
        .ok_or_else(|| "Invalid vault payload: expected JSON object.".to_string())?;
    if let Some(settings_val) = obj.get("settings").filter(|v| v.is_object()) {
        let settings: AppSettings = serde_json::from_value(settings_val.clone())
            .map_err(|e| format!("Invalid settings in backup bundle: {e}"))?;
        let history = match obj.get("history") {
            Some(serde_json::Value::Null) | None => None,
            Some(serde_json::Value::Array(arr)) => {
                let mut items = Vec::with_capacity(arr.len().min(MAX_VAULT_HISTORY_ENTRIES));
                for entry in arr.iter().take(MAX_VAULT_HISTORY_ENTRIES) {
                    items.push(crate::security::vault_compat::normalize_history_item(entry)?);
                }
                Some(items)
            }
            Some(_) => {
                return Err("Invalid history in backup bundle: expected array.".to_string());
            }
        };
        let uploads = match obj.get("uploads") {
            Some(serde_json::Value::Null) | None => None,
            Some(serde_json::Value::Array(arr)) => {
                let mut items = Vec::with_capacity(arr.len().min(MAX_VAULT_UPLOAD_ENTRIES));
                for entry in arr.iter().take(MAX_VAULT_UPLOAD_ENTRIES) {
                    items.push(crate::security::vault_compat::normalize_upload_record(entry)?);
                }
                Some(items)
            }
            Some(_) => {
                return Err("Invalid uploads in backup bundle: expected array.".to_string());
            }
        };
        Ok(DecryptedVaultPayload::Bundle {
            settings,
            history,
            uploads,
        })
    } else {
        Ok(DecryptedVaultPayload::LegacySettings(plaintext.to_string()))
    }
}

pub fn decrypt_e2ee_vault(vault_json: &str, passphrase: &str) -> Result<String, String> {
    if vault_json.len() > MAX_VAULT_JSON_BYTES {
        return Err("Vault file exceeds maximum allowed size.".to_string());
    }
    let vault: E2eeVault =
        serde_json::from_str(vault_json).map_err(|_| "Invalid E2EE vault file.".to_string())?;
    if vault.format != VAULT_FORMAT {
        return Err("Unsupported E2EE vault format.".to_string());
    }
    if vault.ciphertext_b64.is_empty() {
        return Err("Invalid E2EE vault object.".to_string());
    }
    let salt = B64
        .decode(&vault.salt_b64)
        .map_err(|_| "Corrupted vault salt.".to_string())?;
    if salt.len() != 16 {
        return Err("Invalid vault salt length.".to_string());
    }
    let nonce_bytes = B64
        .decode(&vault.nonce_b64)
        .map_err(|_| "Corrupted vault nonce.".to_string())?;
    let nonce_arr: [u8; 12] = nonce_bytes
        .try_into()
        .map_err(|_| "Invalid nonce length.".to_string())?;
    let ct = B64
        .decode(&vault.ciphertext_b64)
        .map_err(|_| "Corrupted ciphertext.".to_string())?;

    if !vault.sha512.is_empty() {
        let mut h = Sha512::new();
        h.update(&ct);
        let actual = hex::encode(h.finalize());
        if !ct_eq(actual.as_bytes(), vault.sha512.to_ascii_lowercase().as_bytes()) {
            return Err("Decryption failed: vault checksum mismatch.".to_string());
        }
    }

    let mut key = [0u8; 32];
    match vault.algorithm.as_str() {
        ALG_ARGON2ID => {
            let mem_kib = vault.kdf_memory_kib.unwrap_or(ARGON2_MEM_KIB);
            let time_cost = vault.kdf_iterations;
            let par = vault.kdf_parallelism.unwrap_or(ARGON2_PAR);
            if !(MIN_ARGON2_MEM_KIB..=MAX_ARGON2_MEM_KIB).contains(&mem_kib)
                || !(MIN_ARGON2_TIME..=MAX_ARGON2_TIME).contains(&time_cost)
                || !(MIN_ARGON2_PAR..=MAX_ARGON2_PAR).contains(&par)
            {
                return Err("Invalid E2EE vault Argon2id parameters.".to_string());
            }
            if let Err(e) = derive_argon2id_key(passphrase, &salt, mem_kib, time_cost, par, &mut key) {
                wipe_bytes(&mut key);
                return Err(e);
            }
        }
        ALG_PBKDF2 | "" => {
            if !(MIN_PBKDF2_ITERS..=MAX_PBKDF2_ITERS).contains(&vault.kdf_iterations) {
                return Err("Invalid E2EE vault KDF iteration count.".to_string());
            }
            pbkdf2_hmac::<Sha512>(passphrase.as_bytes(), &salt, vault.kdf_iterations, &mut key);
        }
        _ => return Err("Unsupported E2EE vault algorithm.".to_string()),
    }

    let cipher = Aes256Gcm::new_from_slice(&key).map_err(|e| {
        wipe_bytes(&mut key);
        e.to_string()
    })?;
    let nonce = Nonce::from(nonce_arr);
    let pt_res = cipher.decrypt(&nonce, Payload { msg: &ct, aad: AAD });
    wipe_bytes(&mut key);

    let mut pt = pt_res
        .map_err(|_| "Decryption failed: wrong passphrase or tampered vault.".to_string())?;
    match std::str::from_utf8(&pt) {
        Ok(s) => {
            let owned = s.to_owned();
            wipe_bytes(&mut pt);
            Ok(owned)
        }
        Err(_) => {
            wipe_bytes(&mut pt);
            Err("Vault payload is not valid UTF-8 JSON.".to_string())
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn argon2id_roundtrip_and_wrong_passphrase() {
        let payload = r#"{"ok":true,"items":["ubuntu"]}"#;
        let pass = "correct-horse-battery-staple";
        let enc = encrypt_e2ee_vault(payload, pass).unwrap();
        assert!(enc.contains("AES-256-GCM+ARGON2ID"));
        let dec = decrypt_e2ee_vault(&enc, pass).unwrap();
        assert_eq!(dec, payload);
        assert!(decrypt_e2ee_vault(&enc, "wrong-passphrase-1234").is_err());
    }

    #[test]
    fn legacy_pbkdf2_vault_still_decrypts() {
        let payload = r#"{"legacy":true}"#;
        let pass = "legacy-passphrase-123456";
        let salt = [7u8; 16];
        let nonce_bytes = [9u8; 12];
        let mut key = [0u8; 32];
        pbkdf2_hmac::<Sha512>(pass.as_bytes(), &salt, 210_000, &mut key);
        let cipher = Aes256Gcm::new_from_slice(&key).unwrap();
        let ct = cipher
            .encrypt(&Nonce::from(nonce_bytes), Payload { msg: payload.as_bytes(), aad: AAD })
            .unwrap();
        let mut h = Sha512::new();
        h.update(&ct);
        let legacy_vault = E2eeVault {
            format: VAULT_FORMAT.to_string(),
            algorithm: ALG_PBKDF2.to_string(),
            kdf: None,
            kdf_iterations: 210_000,
            kdf_memory_kib: None,
            kdf_parallelism: None,
            salt_b64: B64.encode(salt),
            nonce_b64: B64.encode(nonce_bytes),
            ciphertext_b64: B64.encode(ct),
            sha512: hex::encode(h.finalize()),
        };
        let raw = serde_json::to_string(&legacy_vault).unwrap();
        let dec = decrypt_e2ee_vault(&raw, pass).unwrap();
        assert_eq!(dec, payload);
    }

    #[test]
    fn full_bundle_roundtrip_caps_history_and_rejects_wrong_passphrase() {
        let mut settings = AppSettings::default();
        settings.theme = "light".to_string();
        settings.safe_search = false;
        let history: Vec<HistoryItem> = (0..520)
            .map(|i| HistoryItem {
                id: format!("h_{i}"),
                name: format!("item-{i}"),
                ..HistoryItem::default()
            })
            .collect();
        let uploads = vec![UploadRecord {
            id: "up_1".to_string(),
            name: "sample.iso".to_string(),
            info_hash: "a".repeat(40),
            ..UploadRecord::default()
        }];

        let payload = build_e2ee_bundle_json(&settings, &history, &uploads).unwrap();
        let parsed_raw: serde_json::Value = serde_json::from_str(&payload).unwrap();
        assert_eq!(parsed_raw["version"], VAULT_BUNDLE_VERSION);
        assert!(parsed_raw["exported_at"].as_u64().unwrap() > 0);
        assert_eq!(parsed_raw["history"].as_array().unwrap().len(), 500);
        assert_eq!(parsed_raw["uploads"].as_array().unwrap().len(), 1);

        let pass = "strong-vault-passphrase-123";
        let vault = encrypt_e2ee_vault(&payload, pass).unwrap();
        assert!(decrypt_e2ee_vault(&vault, "wrong-passphrase-999").is_err());

        let dec = decrypt_e2ee_vault(&vault, pass).unwrap();
        match parse_decrypted_vault_payload(&dec).unwrap() {
            DecryptedVaultPayload::Bundle {
                settings: s,
                history: Some(h),
                uploads: Some(u),
            } => {
                assert_eq!(s.theme, "light");
                assert!(!s.safe_search);
                assert_eq!(h.len(), 500);
                assert_eq!(h[0].id, "h_0");
                assert_eq!(u.len(), 1);
                assert_eq!(u[0].id, "up_1");
            }
            other => panic!("unexpected payload variant: {other:?}"),
        }
    }

    #[test]
    fn bundle_parser_handles_web_extras_and_legacy_settings_only() {
        let web_bundle = serde_json::json!({
            "version": "1.4.0",
            "exported_at": 1735324000.5,
            "shortcuts": { "toggle": "Ctrl+K" },
            "settings": { "theme": "dark" },
            "history": (0..505).map(|i| serde_json::json!({
                "id": format!("w_{i}"),
                "name": format!("web-{i}")
            })).collect::<Vec<_>>(),
            "uploads": [{ "id": "wu_1", "name": "web.mkv" }]
        });
        match parse_decrypted_vault_payload(&web_bundle.to_string()).unwrap() {
            DecryptedVaultPayload::Bundle {
                settings,
                history: Some(h),
                uploads: Some(u),
            } => {
                assert_eq!(settings.theme, "dark");
                assert_eq!(h.len(), 500);
                assert_eq!(u.len(), 1);
                assert_eq!(u[0].id, "wu_1");
            }
            other => panic!("expected bundle, got {other:?}"),
        }

        let legacy = serde_json::to_string(&AppSettings {
            theme: "light".to_string(),
            ..AppSettings::default()
        })
        .unwrap();
        let pass = "legacy-settings-only-pass";
        let vault = encrypt_e2ee_vault(&legacy, pass).unwrap();
        let dec = decrypt_e2ee_vault(&vault, pass).unwrap();
        match parse_decrypted_vault_payload(&dec).unwrap() {
            DecryptedVaultPayload::LegacySettings(raw) => {
                let s: AppSettings = serde_json::from_str(&raw).unwrap();
                assert_eq!(s.theme, "light");
            }
            other => panic!("expected legacy settings, got {other:?}"),
        }
    }
}
