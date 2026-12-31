use crate::config::{AppSettings, HistoryItem, UploadRecord};
use aes_gcm::{
    aead::{Aead, KeyInit, Payload},
    Aes256Gcm, Nonce,
};
use argon2::{Algorithm, Argon2, Params, Version};
use base64::{engine::general_purpose::STANDARD as B64, Engine as _};
use flate2::read::ZlibDecoder;
use flate2::write::ZlibEncoder;
use flate2::Compression;
use std::io::{Read, Write};
use pbkdf2::pbkdf2_hmac;
use rand::Rng;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha512};
use std::sync::atomic::{compiler_fence, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

const VAULT_FORMAT_V1: &str = "KYOKO-E2EE-VAULT-1";
const VAULT_FORMAT_V2: &str = "KYOKO-E2EE-VAULT-2";
const VAULT_ORIGIN_V2: &str = "kyoko.vault";
pub const VAULT_BUNDLE_VERSION: &str = "1.4.0";
const ALG_ARGON2ID: &str = "AES-256-GCM+ARGON2ID";
const ALG_PBKDF2: &str = "AES-256-GCM+PBKDF2-SHA512";
const AAD_V1: &[u8] = b"KYOKO-E2EE-V1";

const FEATURE_PROFILE_KEY: &[u8] = b"KYOKO::FEATURE-PROFILE::V2";
const KYOKO_ENVELOPE_SEAL_KEY: &[u8] = b"KYOKO::VAULT-ORIGIN-SEAL::V2";
const KYOKO_APP_DOMAIN_TAG: &[u8] = b"KYOKO-TORRENT-E2EE-V2";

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
pub const MAX_VAULT_JSON_BYTES: usize = 16 * 1024 * 1024;
pub const MAX_VAULT_PLAINTEXT_BYTES: usize = 32 * 1024 * 1024;
pub const MAX_VAULT_HISTORY_ENTRIES: usize = 10_000;
pub const MAX_VAULT_UPLOAD_ENTRIES: usize = 10_000;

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
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kyoko_origin: Option<String>,
    pub algorithm: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kdf: Option<String>,
    pub kdf_iterations: u32,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kdf_memory_kib: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kdf_parallelism: Option<u32>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub feature_code: Option<String>,
    pub salt_b64: String,
    pub nonce_b64: String,
    pub ciphertext_b64: String,
    pub sha512: String,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub kyoko_seal: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub vault_mac: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub compression: Option<String>,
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

/// RFC 2104 HMAC-SHA512 implemented directly over `sha2::Sha512` (128-byte block size),
/// wiping intermediate key pads from stack memory before returning.
fn hmac_sha512(key: &[u8], parts: &[&[u8]]) -> [u8; 64] {
    const BLOCK_SIZE: usize = 128;
    let mut key_block = [0u8; BLOCK_SIZE];
    if key.len() > BLOCK_SIZE {
        let mut kh = Sha512::new();
        kh.update(key);
        let digest = kh.finalize();
        key_block[..64].copy_from_slice(&digest);
    } else {
        key_block[..key.len()].copy_from_slice(key);
    }

    let mut ipad = [0x36u8; BLOCK_SIZE];
    let mut opad = [0x5cu8; BLOCK_SIZE];
    for i in 0..BLOCK_SIZE {
        ipad[i] ^= key_block[i];
        opad[i] ^= key_block[i];
    }
    wipe_bytes(&mut key_block);

    let mut inner = Sha512::new();
    inner.update(&ipad);
    for p in parts {
        inner.update(p);
    }
    let inner_digest = inner.finalize();
    wipe_bytes(&mut ipad);

    let mut outer = Sha512::new();
    outer.update(&opad);
    outer.update(&inner_digest);
    let final_digest = outer.finalize();
    wipe_bytes(&mut opad);

    let mut out = [0u8; 64];
    out.copy_from_slice(&final_digest);
    out
}

/// Builds a deterministic, privacy-preserving Kyoko feature-combination code (`KYK-<16-HEX>`)
/// from the settings object inside `json_payload` combined with the per-export random `salt`.
/// Every unique combination of enabled Kyoko features + salt yields a unique feature code that
/// is cryptographically bound into the derived encryption/MAC subkeys and AEAD AAD.
#[derive(Deserialize)]
struct FeatureSettingsEnvelope {
    #[serde(default)]
    settings: Option<serde_json::Map<String, serde_json::Value>>,
}

fn compute_feature_code(json_payload: &str, salt: &[u8]) -> String {
    let mut canonical = String::from("kyoko.features.v2:");
    // Fast path: deserialize only the `settings` object and skip large `history`/`uploads` arrays.
    let settings_map = serde_json::from_str::<FeatureSettingsEnvelope>(json_payload)
        .ok()
        .and_then(|env| env.settings)
        .or_else(|| {
            if json_payload.len() <= 65_536 {
                serde_json::from_str::<serde_json::Map<String, serde_json::Value>>(json_payload).ok()
            } else {
                None
            }
        });
    if let Some(obj) = settings_map.as_ref() {
            const FEATURE_KEYS: &[&str] = &[
                "auto_update_check",
                "deep_content_scan",
                "dht",
                "e2ee_backup_enabled",
                "ephemeral_mode",
                "malware_guard",
                "malware_magic_scan",
                "pex",
                "proxy_enabled",
                "rss_enabled",
                "safe_search",
                "security_protection_level",
                "theme",
                "upnp",
            ];
            for k in FEATURE_KEYS {
                canonical.push_str(k);
                canonical.push('=');
                match obj.get(*k) {
                    Some(serde_json::Value::Bool(b)) => canonical.push(if *b { '1' } else { '0' }),
                    Some(serde_json::Value::String(s)) => {
                        canonical.push_str(&s.trim().to_ascii_lowercase());
                    }
                    Some(serde_json::Value::Number(n)) => canonical.push_str(&n.to_string()),
                    _ => canonical.push('-'),
                }
            canonical.push(';');
        }
    }
    let digest = hmac_sha512(FEATURE_PROFILE_KEY, &[canonical.as_bytes(), b"|", salt]);
    format!("KYK-{}", hex::encode(&digest[..8]).to_ascii_uppercase())
}

fn is_valid_feature_code(code: &str) -> bool {
    let Some(rest) = code.strip_prefix("KYK-") else {
        return false;
    };
    rest.len() == 16 && rest.bytes().all(|b| b.is_ascii_hexdigit())
}

fn derive_v2_subkeys(base_key: &[u8; 32], feature_code: &str) -> ([u8; 32], [u8; 32]) {
    let enc_full = hmac_sha512(
        base_key,
        &[
            b"KYOKO-VAULT-V2::ENC-KEY::",
            feature_code.as_bytes(),
            b"::",
            KYOKO_APP_DOMAIN_TAG,
        ],
    );
    let auth_full = hmac_sha512(
        base_key,
        &[
            b"KYOKO-VAULT-V2::AUTH-KEY::",
            feature_code.as_bytes(),
            b"::",
            KYOKO_APP_DOMAIN_TAG,
        ],
    );
    let mut enc_key = [0u8; 32];
    let mut auth_key = [0u8; 32];
    enc_key.copy_from_slice(&enc_full[..32]);
    auth_key.copy_from_slice(&auth_full[..32]);
    (enc_key, auth_key)
}

fn compute_kyoko_seal(algorithm: &str, feature_code: &str, salt: &[u8], nonce: &[u8], ct: &[u8]) -> String {
    let seal = hmac_sha512(
        KYOKO_ENVELOPE_SEAL_KEY,
        &[
            VAULT_FORMAT_V2.as_bytes(),
            b"|",
            algorithm.as_bytes(),
            b"|",
            feature_code.as_bytes(),
            b"|",
            salt,
            nonce,
            ct,
        ],
    );
    hex::encode(seal)
}

fn compute_vault_mac(
    auth_key: &[u8; 32],
    feature_code: &str,
    salt: &[u8],
    nonce: &[u8],
    ct: &[u8],
    kyoko_seal: &str,
) -> String {
    let mac = hmac_sha512(
        auth_key,
        &[
            b"KYOKO-VAULT-MAC-V2|",
            feature_code.as_bytes(),
            b"|",
            salt,
            nonce,
            ct,
            kyoko_seal.as_bytes(),
        ],
    );
    hex::encode(mac)
}

fn build_v2_aad(feature_code: &str, algorithm: &str, compression: Option<&str>) -> Vec<u8> {
    match compression {
        Some(c) if !c.is_empty() && c != "none" => {
            format!("KYOKO-E2EE-V2|{feature_code}|{algorithm}|{c}").into_bytes()
        }
        _ => format!("KYOKO-E2EE-V2|{feature_code}|{algorithm}").into_bytes(),
    }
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

    let feature_code = compute_feature_code(json_payload, &salt);

    let mut base_key = [0u8; 32];
    if let Err(e) = derive_argon2id_key(
        passphrase,
        &salt,
        ARGON2_MEM_KIB,
        ARGON2_TIME,
        ARGON2_PAR,
        &mut base_key,
    ) {
        wipe_bytes(&mut base_key);
        return Err(e);
    }

    let (mut enc_key, mut auth_key) = derive_v2_subkeys(&base_key, &feature_code);
    wipe_bytes(&mut base_key);

    let cipher = Aes256Gcm::new_from_slice(&enc_key).map_err(|e| {
        wipe_bytes(&mut enc_key);
        wipe_bytes(&mut auth_key);
        e.to_string()
    })?;
    let mut compressed_buf: Option<Vec<u8>> = None;
    let compression: Option<String> = if json_payload.len() >= 256 {
        let mut encoder = ZlibEncoder::new(Vec::with_capacity(json_payload.len() / 4), Compression::fast());
        if encoder.write_all(json_payload.as_bytes()).is_ok() {
            if let Ok(comp) = encoder.finish() {
                if comp.len() < json_payload.len() {
                    compressed_buf = Some(comp);
                    Some("zlib".to_string())
                } else {
                    None
                }
            } else {
                None
            }
        } else {
            None
        }
    } else {
        None
    };
    let aad = build_v2_aad(&feature_code, ALG_ARGON2ID, compression.as_deref());
    let nonce = Nonce::from(nonce_bytes);
    let plaintext_bytes: &[u8] = compressed_buf
        .as_deref()
        .unwrap_or_else(|| json_payload.as_bytes());
    let ct_res = cipher.encrypt(
        &nonce,
        Payload {
            msg: plaintext_bytes,
            aad: &aad,
        },
    );
    if let Some(mut buf) = compressed_buf {
        wipe_bytes(&mut buf);
    }
    wipe_bytes(&mut enc_key);
    let ct = match ct_res {
        Ok(c) => c,
        Err(e) => {
            wipe_bytes(&mut auth_key);
            return Err(format!("Encryption error: {e}"));
        }
    };

    let mut h = Sha512::new();
    h.update(&ct);
    let sha = hex::encode(h.finalize());

    let kyoko_seal = compute_kyoko_seal(ALG_ARGON2ID, &feature_code, &salt, &nonce_bytes, &ct);
    let vault_mac = compute_vault_mac(&auth_key, &feature_code, &salt, &nonce_bytes, &ct, &kyoko_seal);
    wipe_bytes(&mut auth_key);

    let vault = E2eeVault {
        format: VAULT_FORMAT_V2.to_string(),
        kyoko_origin: Some(VAULT_ORIGIN_V2.to_string()),
        algorithm: ALG_ARGON2ID.to_string(),
        kdf: Some("argon2id".to_string()),
        kdf_iterations: ARGON2_TIME,
        kdf_memory_kib: Some(ARGON2_MEM_KIB),
        kdf_parallelism: Some(ARGON2_PAR),
        feature_code: Some(feature_code),
        salt_b64: B64.encode(salt),
        nonce_b64: B64.encode(nonce_bytes),
        ciphertext_b64: B64.encode(ct),
        sha512: sha,
        kyoko_seal: Some(kyoko_seal),
        vault_mac: Some(vault_mac),
        compression,
    };
    let out = serde_json::to_string_pretty(&vault).map_err(|e| e.to_string())?;
    if out.len() > MAX_VAULT_JSON_BYTES {
        return Err("Encrypted backup exceeds the 16 MB vault size limit.".to_string());
    }
    Ok(out)
}

#[derive(Serialize)]
struct E2eeBackupBundleRef<'a> {
    version: &'a str,
    exported_at: u64,
    settings: &'a AppSettings,
    history: &'a [HistoryItem],
    uploads: &'a [UploadRecord],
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
    let bundle = E2eeBackupBundleRef {
        version: VAULT_BUNDLE_VERSION,
        exported_at,
        settings,
        history: &history[..hist_end],
        uploads: &uploads[..up_end],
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
        serde_json::from_str(vault_json).map_err(|_| "Not a valid Kyoko encrypted vault file.".to_string())?;
    let is_v2 = match vault.format.as_str() {
        VAULT_FORMAT_V2 => true,
        VAULT_FORMAT_V1 => false,
        _ => return Err("Unsupported or unrecognized vault format. Only Kyoko vaults are accepted.".to_string()),
    };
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
    if ct.len() < 16 {
        return Err("Corrupted vault ciphertext.".to_string());
    }

    if !vault.sha512.is_empty() {
        let mut h = Sha512::new();
        h.update(&ct);
        let actual = hex::encode(h.finalize());
        if !ct_eq(actual.as_bytes(), vault.sha512.to_ascii_lowercase().as_bytes()) {
            return Err("Vault verification failed: checksum mismatch.".to_string());
        }
    } else if is_v2 {
        return Err("Vault verification failed: missing SHA-512 digest.".to_string());
    }

    let v2_feature_code = if is_v2 {
        if vault.kyoko_origin.as_deref() != Some(VAULT_ORIGIN_V2) {
            return Err("Vault verification failed: file was not created by Kyoko.".to_string());
        }
        let fc = vault
            .feature_code
            .as_deref()
            .filter(|c| is_valid_feature_code(c))
            .ok_or_else(|| "Vault verification failed: missing or invalid Kyoko feature code.".to_string())?;
        let seal = vault
            .kyoko_seal
            .as_deref()
            .filter(|s| s.len() == 128)
            .ok_or_else(|| "Vault verification failed: missing Kyoko origin seal.".to_string())?;
        let expected_seal = compute_kyoko_seal(&vault.algorithm, fc, &salt, &nonce_arr, &ct);
        if !ct_eq(expected_seal.as_bytes(), seal.to_ascii_lowercase().as_bytes()) {
            return Err("Vault verification failed: invalid Kyoko authenticity seal.".to_string());
        }
        if vault.vault_mac.as_deref().map(|m| m.len()) != Some(128) {
            return Err("Vault verification failed: missing vault authentication MAC.".to_string());
        }
        Some((fc.to_string(), seal.to_ascii_lowercase()))
    } else {
        None
    };

    let mut base_key = [0u8; 32];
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
            if let Err(e) = derive_argon2id_key(passphrase, &salt, mem_kib, time_cost, par, &mut base_key) {
                wipe_bytes(&mut base_key);
                return Err(e);
            }
        }
        ALG_PBKDF2 | "" => {
            if !(MIN_PBKDF2_ITERS..=MAX_PBKDF2_ITERS).contains(&vault.kdf_iterations) {
                return Err("Invalid E2EE vault KDF iteration count.".to_string());
            }
            pbkdf2_hmac::<Sha512>(passphrase.as_bytes(), &salt, vault.kdf_iterations, &mut base_key);
        }
        _ => return Err("Unsupported E2EE vault algorithm.".to_string()),
    }

    let (mut dec_key, aad_vec): ([u8; 32], Vec<u8>) = if let Some((fc, seal_low)) = v2_feature_code {
        let (enc_k, mut auth_k) = derive_v2_subkeys(&base_key, &fc);
        wipe_bytes(&mut base_key);
        let expected_mac = compute_vault_mac(&auth_k, &fc, &salt, &nonce_arr, &ct, &seal_low);
        wipe_bytes(&mut auth_k);
        let actual_mac = vault.vault_mac.as_deref().unwrap_or("").to_ascii_lowercase();
        if !ct_eq(expected_mac.as_bytes(), actual_mac.as_bytes()) {
            let mut k = enc_k;
            wipe_bytes(&mut k);
            return Err("Decryption failed: wrong passphrase or tampered vault.".to_string());
        }
        (enc_k, build_v2_aad(&fc, &vault.algorithm, vault.compression.as_deref()))
    } else {
        let k = base_key;
        wipe_bytes(&mut base_key);
        (k, AAD_V1.to_vec())
    };

    let cipher = Aes256Gcm::new_from_slice(&dec_key).map_err(|e| {
        wipe_bytes(&mut dec_key);
        e.to_string()
    })?;
    let nonce = Nonce::from(nonce_arr);
    let pt_res = cipher.decrypt(&nonce, Payload { msg: &ct, aad: &aad_vec });
    wipe_bytes(&mut dec_key);

    let mut pt = pt_res
        .map_err(|_| "Decryption failed: wrong passphrase or tampered vault.".to_string())?;
    let mut final_bytes = match vault.compression.as_deref() {
        None | Some("") | Some("none") => {
            if pt.len() > MAX_VAULT_PLAINTEXT_BYTES {
                wipe_bytes(&mut pt);
                return Err("Vault payload exceeds maximum allowed size.".to_string());
            }
            pt
        }
        Some("zlib") => {
            let decoder = ZlibDecoder::new(pt.as_slice());
            let mut bounded = decoder.take((MAX_VAULT_PLAINTEXT_BYTES + 1) as u64);
            let mut decompressed = Vec::new();
            let read_res = bounded.read_to_end(&mut decompressed);
            wipe_bytes(&mut pt);
            if read_res.is_err() {
                wipe_bytes(&mut decompressed);
                return Err("Corrupted compressed vault payload.".to_string());
            }
            if decompressed.len() > MAX_VAULT_PLAINTEXT_BYTES {
                wipe_bytes(&mut decompressed);
                return Err("Vault payload exceeds maximum allowed decompressed size.".to_string());
            }
            decompressed
        }
        Some(_) => {
            wipe_bytes(&mut pt);
            return Err("Unsupported vault compression format.".to_string());
        }
    };
    match std::str::from_utf8(&final_bytes) {
        Ok(s) => {
            let owned = s.to_owned();
            wipe_bytes(&mut final_bytes);
            Ok(owned)
        }
        Err(_) => {
            wipe_bytes(&mut final_bytes);
            Err("Vault payload is not valid UTF-8 JSON.".to_string())
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn argon2id_v2_roundtrip_seal_mac_and_wrong_passphrase() {
        let payload = r#"{"settings":{"theme":"dark","malware_guard":true,"safe_search":true},"items":["ubuntu"]}"#;
        let pass = "correct-horse-battery-staple";
        let enc = encrypt_e2ee_vault(payload, pass).unwrap();
        assert!(enc.contains("KYOKO-E2EE-VAULT-2"));
        assert!(enc.contains("AES-256-GCM+ARGON2ID"));
        assert!(enc.contains("kyoko.vault"));
        assert!(enc.contains("KYK-"));
        let dec = decrypt_e2ee_vault(&enc, pass).unwrap();
        assert_eq!(dec, payload);
        assert!(decrypt_e2ee_vault(&enc, "wrong-passphrase-1234").is_err());

        // Tampering with feature_code or kyoko_seal must fail verification
        let mut parsed: E2eeVault = serde_json::from_str(&enc).unwrap();
        parsed.feature_code = Some("KYK-0000000000000000".to_string());
        let tampered = serde_json::to_string(&parsed).unwrap();
        assert!(decrypt_e2ee_vault(&tampered, pass).is_err());

        // Foreign / fake JSON must fail verification
        assert!(decrypt_e2ee_vault(r#"{"hello":"world"}"#, pass).is_err());
    }

    #[test]
    fn legacy_pbkdf2_v1_vault_still_decrypts() {
        let payload = r#"{"legacy":true}"#;
        let pass = "legacy-passphrase-123456";
        let salt = [7u8; 16];
        let nonce_bytes = [9u8; 12];
        let mut key = [0u8; 32];
        pbkdf2_hmac::<Sha512>(pass.as_bytes(), &salt, 210_000, &mut key);
        let cipher = Aes256Gcm::new_from_slice(&key).unwrap();
        let ct = cipher
            .encrypt(&Nonce::from(nonce_bytes), Payload { msg: payload.as_bytes(), aad: AAD_V1 })
            .unwrap();
        let mut h = Sha512::new();
        h.update(&ct);
        let legacy_vault = E2eeVault {
            format: VAULT_FORMAT_V1.to_string(),
            kyoko_origin: None,
            algorithm: ALG_PBKDF2.to_string(),
            kdf: None,
            kdf_iterations: 210_000,
            kdf_memory_kib: None,
            kdf_parallelism: None,
            feature_code: None,
            salt_b64: B64.encode(salt),
            nonce_b64: B64.encode(nonce_bytes),
            ciphertext_b64: B64.encode(ct),
            sha512: hex::encode(h.finalize()),
            kyoko_seal: None,
            vault_mac: None,
            compression: None,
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
        let history: Vec<HistoryItem> = (0..10_020)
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
        assert_eq!(parsed_raw["history"].as_array().unwrap().len(), 10_000);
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
                assert_eq!(h.len(), 10_000);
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
            "history": (0..10_005).map(|i| serde_json::json!({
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
                assert_eq!(h.len(), 10_000);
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
