use crate::config::atomic_write_json;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

pub const MAX_HISTORY_ENTRIES: usize = 100_000;
pub const MAX_BOOKMARKS_ENTRIES: usize = 100_000;
pub const MAX_UPLOADS_ENTRIES: usize = 100_000;
pub const MAX_HISTORY_NAME_CHARS: usize = 120;

pub fn clamp_history_name(raw: &str) -> String {
    let cleaned = raw.replace(['\r', '\n'], " ");
    let trimmed = cleaned.trim();
    if trimmed.chars().count() <= MAX_HISTORY_NAME_CHARS {
        return trimmed.to_string();
    }
    let mut out: String = trimmed.chars().take(MAX_HISTORY_NAME_CHARS - 1).collect();
    while out.ends_with(' ') {
        out.pop();
    }
    out.push('…');
    out
}

pub fn count_history_and_bookmarks(hist: &[HistoryItem]) -> (usize, usize) {
    let mut non_bm = 0usize;
    let mut bm = 0usize;
    for h in hist {
        if h.status == "bookmarked" {
            bm += 1;
        } else {
            non_bm += 1;
        }
    }
    (non_bm, bm)
}

fn deserialize_history_name<'de, D>(deserializer: D) -> Result<String, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let s = String::deserialize(deserializer)?;
    Ok(clamp_history_name(&s))
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct HistoryItem {
    pub id: String,
    #[serde(default, deserialize_with = "deserialize_history_name")]
    pub name: String,
    pub category: String,
    pub status: String,
    pub total_bytes: u64,
    pub done_bytes: u64,
    pub info_hash: String,
    pub magnet: String,
    pub job_dir: String,
    pub added_at: i64,
    pub finished_at: i64,
    pub note: String,
    pub disk_name: String,
}

impl Default for HistoryItem {
    fn default() -> Self {
        Self {
            id: String::new(),
            name: String::new(),
            category: String::new(),
            status: "complete".to_string(),
            total_bytes: 0,
            done_bytes: 0,
            info_hash: String::new(),
            magnet: String::new(),
            job_dir: String::new(),
            added_at: 0,
            finished_at: 0,
            note: String::new(),
            disk_name: String::new(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct UploadRecord {
    pub id: String,
    pub name: String,
    pub info_hash: String,
    pub magnet: String,
    pub torrent_path: String,
    pub target_path: String,
    pub total_size: u64,
    pub piece_length: u64,
    pub piece_count: u64,
    pub file_count: u64,
    pub files: Vec<String>,
    pub trackers: Vec<String>,
    pub comment: String,
    pub private: bool,
    pub created_at: i64,
    pub job_id: String,
}

impl Default for UploadRecord {
    fn default() -> Self {
        Self {
            id: String::new(),
            name: String::new(),
            info_hash: String::new(),
            magnet: String::new(),
            torrent_path: String::new(),
            target_path: String::new(),
            total_size: 0,
            piece_length: 0,
            piece_count: 0,
            file_count: 0,
            files: Vec::new(),
            trackers: Vec::new(),
            comment: String::new(),
            private: false,
            created_at: 0,
            job_id: String::new(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct SearchHistoryEntry {
    pub query: String,
    pub ts: i64,
}

impl Default for SearchHistoryEntry {
    fn default() -> Self {
        Self {
            query: String::new(),
            ts: 0,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
pub struct PersistedQueueEntry {
    pub id: String,
    pub name: String,
    pub category: String,
    pub source_uri: String,
    pub torrent_path: String,
    pub info_hash: String,
    pub job_dir: String,
    pub status: String,
    pub sequential: bool,
    pub dl_limit: String,
    pub ul_limit: String,
    pub created_at: i64,
    #[serde(default)]
    pub completed_at: i64,
    #[serde(default)]
    pub manual_seed_override: bool,
    #[serde(default)]
    pub malware_detected: bool,
    #[serde(default)]
    pub malware_reason: String,
    #[serde(default)]
    pub manual_name: bool,
    #[serde(default)]
    pub is_upload_owned: bool,
    #[serde(default)]
    pub disk_name: String,
}

pub fn load_json_vec<T: for<'de> Deserialize<'de>>(state_dir: &Path, filename: &str) -> Vec<T> {
    let p = state_dir.join(filename);
    fs::read_to_string(p)
        .ok()
        .and_then(|s| crate::security::decrypt_json_at_rest::<Vec<T>>(state_dir, filename, &s).ok())
        .unwrap_or_default()
}

pub fn save_json_vec<T: Serialize>(state_dir: &Path, filename: &str, items: &[T]) -> anyhow::Result<()> {
    let envelope = crate::security::encrypt_json_at_rest(state_dir, filename, &items)?;
    atomic_write_json(&state_dir.join(filename), &envelope)
}

pub fn load_logs(state_dir: &Path) -> Vec<String> {
    let p = state_dir.join("engine.log");
    fs::read_to_string(p)
        .map(|s| s.lines().map(String::from).collect())
        .unwrap_or_default()
}

pub fn append_log_line(state_dir: &Path, filename: &str, line: &str) {
    use std::io::Write;
    use std::sync::OnceLock;

    static LOG_LOCK: OnceLock<parking_lot::Mutex<()>> = OnceLock::new();
    let _guard = LOG_LOCK.get_or_init(|| parking_lot::Mutex::new(())).lock();

    let p = state_dir.join(filename);
    if let Some(parent) = p.parent() {
        let _ = fs::create_dir_all(parent);
    }
    const MAX_LOG_BYTES: u64 = 512 * 1024;
    const KEEP_LOG_BYTES: usize = 128 * 1024;
    if let Ok(meta) = fs::metadata(&p) {
        if meta.len() > MAX_LOG_BYTES {
            if let Ok(bytes) = fs::read(&p) {
                let mut start = bytes.len().saturating_sub(KEEP_LOG_BYTES);
                if start > 0 {
                    if let Some(nl_off) = bytes[start..].iter().position(|&b| b == b'\n') {
                        start = start.saturating_add(nl_off + 1);
                    } else {
                        while start < bytes.len() && (bytes[start] & 0b1100_0000) == 0b1000_0000 {
                            start += 1;
                        }
                    }
                }
                let mut opts = fs::OpenOptions::new();
                opts.write(true).create(true).truncate(true);
                #[cfg(unix)]
                {
                    use std::os::unix::fs::OpenOptionsExt;
                    opts.mode(0o600);
                }
                if let Ok(mut f) = opts.open(&p) {
                    let _ = f.write_all(&bytes[start..]);
                }
            }
        }
    }
    let mut opts = fs::OpenOptions::new();
    opts.create(true).append(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        opts.mode(0o600);
    }
    if let Ok(mut f) = opts.open(&p) {
        let _ = writeln!(f, "{line}");
    }
}
