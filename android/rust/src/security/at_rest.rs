use aes_gcm::{
    aead::{Aead, KeyInit, Payload},
    Aes256Gcm, Nonce,
};
use base64::{engine::general_purpose::STANDARD as B64, Engine as _};
use rand::Rng;
use serde::{de::DeserializeOwned, Deserialize, Serialize};
use std::fs;
use std::io::Write;
use std::path::{Path, PathBuf};
use std::collections::HashMap;
use std::sync::atomic::{compiler_fence, Ordering};
use std::sync::{Mutex, OnceLock};

static KEYSTORE_KEYS: OnceLock<Mutex<HashMap<PathBuf, [u8; 32]>>> = OnceLock::new();

fn canonical_state_key(state_dir: &Path) -> PathBuf {
    fs::canonicalize(state_dir).unwrap_or_else(|_| state_dir.to_path_buf())
}

/// Register a 256-bit at-rest master key unsealed from a hardware-backed OS keystore
/// (e.g. Android Keystore / StrongBox) so the raw key never touches disk.
pub fn register_keystore_at_rest_key(state_dir: &Path, key_bytes: &[u8]) -> bool {
    if key_bytes.len() != 32 {
        return false;
    }
    let mut key = [0u8; 32];
    key.copy_from_slice(key_bytes);
    let canon = canonical_state_key(state_dir);
    let raw_path = state_dir.to_path_buf();
    let map = KEYSTORE_KEYS.get_or_init(|| Mutex::new(HashMap::new()));
    if let Ok(mut guard) = map.lock() {
        if let Some(mut prev) = guard.insert(canon, key) {
            wipe_bytes(&mut prev);
        }
        if let Some(mut prev) = guard.insert(raw_path, key) {
            wipe_bytes(&mut prev);
        }
        wipe_bytes(&mut key);
        return true;
    }
    wipe_bytes(&mut key);
    false
}

const ENVELOPE_VERSION: u8 = 1;
const ENVELOPE_ALG: &str = "AES-256-GCM";

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EncryptedStateEnvelope {
    pub _kyoko_enc: u8,
    pub alg: String,
    pub ctx: String,
    pub nonce_b64: String,
    pub ct_b64: String,
}

#[inline]
fn wipe_bytes(buf: &mut [u8]) {
    for b in buf.iter_mut() {
        unsafe { std::ptr::write_volatile(b, 0) };
    }
    compiler_fence(Ordering::SeqCst);
}

fn data_aad(context: &str) -> Vec<u8> {
    let ctx = context.trim();
    let label = if ctx.is_empty() { "state" } else { ctx };
    format!("KYOKO-DATA-V1:{label}").into_bytes()
}

fn key_file_path(state_dir: &Path) -> PathBuf {
    state_dir.join("security").join("keys").join(".kyoko_aes256.key")
}

fn sealed_key_file_path(state_dir: &Path) -> PathBuf {
    state_dir.join("security").join("keys").join(".kyoko_aes256.key.sealed")
}

fn load_or_create_at_rest_key(state_dir: &Path) -> anyhow::Result<[u8; 32]> {
    if let Some(map) = KEYSTORE_KEYS.get() {
        if let Ok(guard) = map.lock() {
            if let Some(k) = guard
                .get(&canonical_state_key(state_dir))
                .or_else(|| guard.get(state_dir))
            {
                return Ok(*k);
            }
        }
    }
    if sealed_key_file_path(state_dir).is_file() {
        return Err(anyhow::anyhow!(
            "Hardware-sealed at-rest key exists but is not unlocked in memory; refusing plaintext fallback"
        ));
    }
    let path = key_file_path(state_dir);
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let _ = fs::set_permissions(parent, fs::Permissions::from_mode(0o700));
        }
    }
    if path.is_file() {
        let meta = fs::symlink_metadata(&path)?;
        if !meta.file_type().is_symlink() {
            let bytes = fs::read(&path)?;
            if bytes.len() == 32 {
                let mut key = [0u8; 32];
                key.copy_from_slice(&bytes);
                #[cfg(unix)]
                {
                    use std::os::unix::fs::PermissionsExt;
                    let _ = fs::set_permissions(&path, fs::Permissions::from_mode(0o600));
                }
                return Ok(key);
            }
        }
    }
    let mut key = [0u8; 32];
    rand::rng().fill_bytes(&mut key);
    let mut opts = fs::OpenOptions::new();
    opts.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        opts.mode(0o600);
    }
    match opts.open(&path) {
        Ok(mut f) => {
            f.write_all(&key)?;
            f.sync_all()?;
            Ok(key)
        }
        Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => {
            // Concurrent initializer won the race; read the persisted key.
            let bytes = fs::read(&path)?;
            wipe_bytes(&mut key);
            if bytes.len() == 32 {
                let mut existing = [0u8; 32];
                existing.copy_from_slice(&bytes);
                Ok(existing)
            } else {
                Err(anyhow::anyhow!(
                    "Existing at-rest key file has invalid length ({} bytes)",
                    bytes.len()
                ))
            }
        }
        Err(e) => {
            wipe_bytes(&mut key);
            Err(e.into())
        }
    }
}

/// Encrypt any serializable user state into an authenticated AES-256-GCM envelope
/// bound to `context` via AAD.
pub fn encrypt_json_at_rest<T: Serialize>(
    state_dir: &Path,
    context: &str,
    val: &T,
) -> anyhow::Result<EncryptedStateEnvelope> {
    let mut key = load_or_create_at_rest_key(state_dir)?;
    let mut pt = serde_json::to_vec(val)?;
    let mut nonce_bytes = [0u8; 12];
    rand::rng().fill_bytes(&mut nonce_bytes);

    let ctx = if context.trim().is_empty() {
        "state".to_string()
    } else {
        context.trim().to_string()
    };
    let aad = data_aad(&ctx);

    let cipher_res = Aes256Gcm::new_from_slice(&key);
    let cipher = match cipher_res {
        Ok(c) => c,
        Err(e) => {
            wipe_bytes(&mut key);
            wipe_bytes(&mut pt);
            return Err(anyhow::anyhow!("AES-256-GCM init failed: {e}"));
        }
    };
    let nonce = Nonce::from(nonce_bytes);
    let ct_res = cipher.encrypt(&nonce, Payload { msg: &pt, aad: &aad });
    wipe_bytes(&mut key);
    wipe_bytes(&mut pt);

    let ct = ct_res.map_err(|e| anyhow::anyhow!("AES-256-GCM encrypt failed: {e}"))?;
    Ok(EncryptedStateEnvelope {
        _kyoko_enc: ENVELOPE_VERSION,
        alg: ENVELOPE_ALG.to_string(),
        ctx,
        nonce_b64: B64.encode(nonce_bytes),
        ct_b64: B64.encode(ct),
    })
}

/// Decrypt an AES-256-GCM user state envelope, or seamlessly parse legacy plaintext JSON.
pub fn decrypt_json_at_rest<T: DeserializeOwned>(
    state_dir: &Path,
    context: &str,
    raw: &str,
) -> anyhow::Result<T> {
    if let Ok(env) = serde_json::from_str::<EncryptedStateEnvelope>(raw) {
        if env._kyoko_enc == ENVELOPE_VERSION {
            if env.alg != ENVELOPE_ALG {
                return Err(anyhow::anyhow!("Unsupported encryption algorithm"));
            }
            let expected_ctx = if context.trim().is_empty() {
                "state"
            } else {
                context.trim()
            };
            if env.ctx != expected_ctx {
                return Err(anyhow::anyhow!("Encrypted state context mismatch"));
            }
            let nonce_vec = B64
                .decode(&env.nonce_b64)
                .map_err(|_| anyhow::anyhow!("Invalid nonce encoding"))?;
            let nonce_arr: [u8; 12] = nonce_vec
                .try_into()
                .map_err(|_| anyhow::anyhow!("Invalid nonce length"))?;
            let ct = B64
                .decode(&env.ct_b64)
                .map_err(|_| anyhow::anyhow!("Invalid ciphertext encoding"))?;
            let mut key = load_or_create_at_rest_key(state_dir)?;
            let cipher = Aes256Gcm::new_from_slice(&key).map_err(|e| {
                wipe_bytes(&mut key);
                anyhow::anyhow!("AES-256-GCM init failed: {e}")
            })?;
            let aad = data_aad(expected_ctx);
            let pt_res = cipher.decrypt(&Nonce::from(nonce_arr), Payload { msg: &ct, aad: &aad });
            wipe_bytes(&mut key);
            let mut pt = pt_res.map_err(|_| anyhow::anyhow!("AES-256-GCM authentication failed"))?;
            let parsed = serde_json::from_slice::<T>(&pt);
            wipe_bytes(&mut pt);
            return parsed.map_err(Into::into);
        }
    }
    // Seamless legacy plaintext migration (v1.3.0 and earlier)
    serde_json::from_str::<T>(raw).map_err(Into::into)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::time::{SystemTime, UNIX_EPOCH};

    fn tmp_state_dir(tag: &str) -> PathBuf {
        let nanos = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .unwrap()
            .as_nanos();
        let p = std::env::temp_dir().join(format!("kyoko_atrest_{tag}_{nanos}"));
        fs::create_dir_all(&p).unwrap();
        p
    }

    #[test]
    fn roundtrip_encrypts_and_authenticates_state() {
        let dir = tmp_state_dir("roundtrip");
        let payload = vec!["ubuntu-24.04".to_string(), "fedora-41".to_string()];
        let env = encrypt_json_at_rest(&dir, "history.json", &payload).unwrap();
        let serialized = serde_json::to_string(&env).unwrap();
        assert!(!serialized.contains("ubuntu-24.04"));
        let decoded: Vec<String> = decrypt_json_at_rest(&dir, "history.json", &serialized).unwrap();
        assert_eq!(decoded, payload);
        // Wrong context must fail AAD verification
        assert!(decrypt_json_at_rest::<Vec<String>>(&dir, "uploads.json", &serialized).is_err());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn legacy_plaintext_migrates_cleanly() {
        let dir = tmp_state_dir("legacy");
        let legacy_raw = r#"["alpha","beta"]"#;
        let decoded: Vec<String> = decrypt_json_at_rest(&dir, "history.json", legacy_raw).unwrap();
        assert_eq!(decoded, vec!["alpha".to_string(), "beta".to_string()]);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn registered_keystore_key_never_writes_plaintext_key_file() {
        let dir = tmp_state_dir("keystore_mem");
        let hw_key = [0x42u8; 32];
        assert!(register_keystore_at_rest_key(&dir, &hw_key));
        let payload = vec!["secret-item".to_string()];
        let env = encrypt_json_at_rest(&dir, "settings.json", &payload).unwrap();
        let serialized = serde_json::to_string(&env).unwrap();
        assert!(!key_file_path(&dir).exists());
        let decoded: Vec<String> = decrypt_json_at_rest(&dir, "settings.json", &serialized).unwrap();
        assert_eq!(decoded, payload);
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn sealed_key_file_refuses_plaintext_fallback_when_unregistered() {
        let dir = tmp_state_dir("sealed_fail_closed");
        let sealed = sealed_key_file_path(&dir);
        fs::create_dir_all(sealed.parent().unwrap()).unwrap();
        fs::write(&sealed, b"KYOKO-AKS-V1:dummysealedbytes").unwrap();
        let payload = vec!["secret".to_string()];
        assert!(encrypt_json_at_rest(&dir, "settings.json", &payload).is_err());
        assert!(!key_file_path(&dir).exists());
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn rotating_keystore_key_invalidates_prior_ciphertext() {
        let dir = tmp_state_dir("keystore_rotate");
        let key_v1 = [0x11u8; 32];
        let key_v2 = [0x22u8; 32];
        assert!(register_keystore_at_rest_key(&dir, &key_v1));
        let payload = vec!["before-wipe".to_string()];
        let env = encrypt_json_at_rest(&dir, "history.json", &payload).unwrap();
        let serialized = serde_json::to_string(&env).unwrap();
        assert!(register_keystore_at_rest_key(&dir, &key_v2));
        assert!(decrypt_json_at_rest::<Vec<String>>(&dir, "history.json", &serialized).is_err());
        let _ = fs::remove_dir_all(&dir);
    }
}
