use crate::config::{AppSettings, HistoryItem, UploadRecord};
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct JobSummary {
    pub id: String,
    pub name: String,
    pub category: String,
    pub status: String,
    pub done_bytes: u64,
    pub total_bytes: u64,
    pub pct: f64,
    pub dl_speed: u64,
    pub ul_speed: u64,
    pub dl_limit: String,
    pub ul_limit: String,
    pub sequential: bool,
    pub super_seeding: bool,
    pub peers: u32,
    pub seeders: u32,
    pub ratio: f64,
    pub eta_seconds: Option<u64>,
    pub info_hash: String,
    pub magnet: String,
    pub job_dir: String,
    pub malware_detected: bool,
    pub malware_reason: String,
    pub note: String,
    pub file_count: u32,
    pub created_at: i64,
    #[serde(default)]
    pub disk_name: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct FileEntry {
    pub index: u32,
    pub rel: String,
    pub full: String,
    pub size: u64,
    pub done: u64,
    pub pct: f64,
    pub selected: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct PeerEntry {
    pub ip: String,
    pub client: String,
    pub state: String,
    pub conn_kind: String,
    pub fetched_bytes: u64,
    pub uploaded_bytes: u64,
    pub pieces: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct JobDetails {
    pub ok: bool,
    pub error: Option<String>,
    pub id: String,
    pub name: String,
    pub status: String,
    pub category: String,
    pub dl_limit: String,
    pub ul_limit: String,
    pub sequential: bool,
    pub super_seeding: bool,
    pub info_hash: String,
    pub magnet: String,
    pub job_dir: String,
    pub piece_length: u64,
    pub num_pieces: u32,
    pub have_pieces: u32,
    pub files: Vec<FileEntry>,
    pub peers: Vec<PeerEntry>,
    pub trackers: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct EngineStatsInfo {
    pub engine: String,
    pub dht_nodes: u64,
    pub dht_nodes_v6: u64,
    pub dht_outstanding: u64,
    pub has_incoming_connections: bool,
    pub upnp_enabled: bool,
    pub natpmp_enabled: bool,
    pub announce_all_enabled: bool,
    pub listen_port: u16,
    pub uptime_seconds: u64,
    pub fetched_bytes: u64,
    pub uploaded_bytes: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct EngineSnapshot {
    pub work_dir: String,
    pub max_parallel: u32,
    pub speed_limit: String,
    pub ul_limit: String,
    pub alt_speed_enabled: bool,
    pub battery_saver_active: bool,
    pub metered_active: bool,
    pub sequential: bool,
    pub tracker_count: u32,
    pub vm_free: u64,
    pub storage_used: u64,
    pub storage_limit_bytes: u64,
    pub daily_data_used: u64,
    pub daily_data_limit_bytes: u64,
    pub low_battery_paused: bool,
    pub history_count: u32,
    pub agg_dl: u64,
    pub agg_ul: u64,
    pub peak_dl: u64,
    pub session_bytes: u64,
    pub active_cnt: u32,
    pub queued_cnt: u32,
    pub done_cnt: u32,
    pub paused_cnt: u32,
    pub error_cnt: u32,
    pub sparkline: Vec<u64>,
    pub ul_sparkline: Vec<u64>,
    pub jobs: Vec<JobSummary>,
    pub settings: AppSettings,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct HistoryPage {
    pub items: Vec<HistoryItem>,
    pub total: u32,
    pub offset: u32,
    pub has_more: bool,
    pub history_count: u32,
    pub bookmark_count: u32,
    pub bookmarked_hashes: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct UploadPage {
    pub items: Vec<UploadRecord>,
    pub total: u32,
    pub offset: u32,
    pub has_more: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct ActionResult {
    pub ok: bool,
    pub error: Option<String>,
    pub message: Option<String>,
    pub count: u32,
    pub value_flag: bool,
}

impl ActionResult {
    pub fn success(msg: impl Into<String>) -> Self {
        Self {
            ok: true,
            error: None,
            message: Some(msg.into()),
            count: 0,
            value_flag: false,
        }
    }

    pub fn fail(err: impl Into<String>) -> Self {
        Self {
            ok: false,
            error: Some(err.into()),
            message: None,
            count: 0,
            value_flag: false,
        }
    }
}
