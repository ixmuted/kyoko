use crate::config::{
    load_json_vec, load_logs, load_settings_file, AppSettings, HistoryItem, PersistedQueueEntry,
    SearchHistoryEntry, UploadRecord,
};
use crate::engine::{EngineSnapshot, JobSummary};
use crate::security::{coerce_proxy_for_privacy, fetch_url_bytes_hardened};
use crate::util::{is_magnet_uri, parse_speed_bytes, DEFAULT_TRACKERS};
use librqbit::limits::LimitsConfig;
use librqbit::{
    AddTorrent, AddTorrentOptions, ConnectionOptions, DhtSessionConfig, ListenerMode,
    ListenerOptions, PeerConnectionOptions, Session, SessionOptions, SessionPersistenceConfig,
};
use parking_lot::RwLock;
use std::collections::{HashSet, VecDeque};
use std::net::SocketAddr;
use std::num::NonZeroU32;
use std::path::{Component, Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicU32, AtomicU64, Ordering};
use std::sync::{Arc, OnceLock};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

#[uniffi::export(callback_interface)]
pub trait KyokoEventListener: Send + Sync {
    fn on_snapshot(&self, snapshot: EngineSnapshot);
    fn on_transfer_completed(&self, job_id: String, name: String, output_dir: String);
    fn on_transfer_error(&self, job_id: String, name: String, message: String);
    fn on_torrent_build_progress(&self, hashed_bytes: u64, total_bytes: u64);
}

#[derive(Debug, Clone)]
pub struct JobMeta {
    pub id: String,
    pub rqbit_id: Option<usize>,
    pub name: String,
    pub category: String,
    pub source_uri: String,
    pub torrent_path: String,
    pub info_hash: String,
    pub job_dir: String,
    pub sequential: bool,
    pub super_seeding: bool,
    pub dl_limit: String,
    pub ul_limit: String,
    pub user_paused: bool,
    pub paused_by_battery: bool,
    pub battery_override: bool,
    pub created_at: i64,
    pub completed_at: i64,
    pub manual_seed_override: bool,
    pub manual_name: bool,
    pub is_upload_owned: bool,
    pub notified_complete: bool,
    pub notified_error: bool,
    pub malware_detected: bool,
    pub malware_reason: String,
    pub mw_names_scanned: bool,
    pub last_mw_scan: i64,
    pub last_note: String,
}

static STATE_DIR_CACHE: OnceLock<PathBuf> = OnceLock::new();

pub fn kyoko_state_dir() -> &'static PathBuf {
    STATE_DIR_CACHE.get_or_init(|| PathBuf::from("/tmp/kyoko_state"))
}

pub(crate) fn filtered_default_trackers(proxied_or_anon: bool) -> Vec<String> {
    DEFAULT_TRACKERS
        .iter()
        .copied()
        .filter(|t| {
            let low = t.to_ascii_lowercase();
            if low.starts_with("wss://") || low.starts_with("ws://") {
                return false;
            }
            if proxied_or_anon && low.starts_with("udp://") {
                return false;
            }
            true
        })
        .map(String::from)
        .collect()
}

pub(crate) fn is_kill_switch_blocking_unproxied(cfg: &AppSettings) -> bool {
    (cfg.privacy_mask_ip || cfg.anonymous_mode)
        && cfg.privacy_kill_switch
        && cfg.effective_proxy_url().is_empty()
}

/// Resolves a torrent-supplied relative filename strictly inside `out_dir`.
/// Rejects absolute paths, parent-dir traversal (`..`), and symlink escapes.
pub(crate) fn safe_job_file_path(out_dir: &Path, rel: &Path) -> Option<PathBuf> {
    if rel.as_os_str().is_empty() {
        return None;
    }
    let mut clean_rel = PathBuf::new();
    for comp in rel.components() {
        match comp {
            Component::Normal(s) => clean_rel.push(s),
            _ => return None,
        }
    }
    let joined = out_dir.join(&clean_rel);
    if let Ok(canon_out) = std::fs::canonicalize(out_dir) {
        if let Ok(meta) = std::fs::symlink_metadata(&joined) {
            if meta.file_type().is_symlink() {
                return None;
            }
            if let Ok(canon_joined) = std::fs::canonicalize(&joined) {
                if !canon_joined.starts_with(&canon_out) {
                    return None;
                }
                return Some(canon_joined);
            }
            return None;
        }
    }
    Some(joined)
}

pub struct KyokoEngine {
    pub runtime: tokio::runtime::Runtime,
    pub state_dir: PathBuf,
    pub default_download_dir: String,
    pub settings: Arc<RwLock<AppSettings>>,
    pub session: Arc<RwLock<Option<Arc<Session>>>>,
    pub jobs: Arc<RwLock<Vec<JobMeta>>>,
    pub history: Arc<RwLock<Vec<HistoryItem>>>,
    pub uploads: Arc<RwLock<Vec<UploadRecord>>>,
    pub search_history: Arc<RwLock<Vec<SearchHistoryEntry>>>,
    pub logs: Arc<RwLock<VecDeque<String>>>,
    pub dl_sparkline: Arc<RwLock<VecDeque<u64>>>,
    pub ul_sparkline: Arc<RwLock<VecDeque<u64>>>,
    pub peak_dl: Arc<AtomicU64>,
    pub storage_used_cache: Arc<AtomicU64>,
    pub last_total_transferred: Arc<AtomicU64>,
    pub battery_saver: Arc<AtomicBool>,
    pub metered_net: Arc<AtomicBool>,
    pub battery_level: Arc<AtomicU32>,
    pub battery_charging: Arc<AtomicBool>,
    pub paused_by_battery: Arc<AtomicBool>,
    pub kill_switch_tripped: Arc<AtomicBool>,
    pub daily_data_used: Arc<AtomicU64>,
    pub daily_data_day: Arc<AtomicU64>,
    pub shutdown_flag: Arc<AtomicBool>,
    pub listener: Arc<RwLock<Option<Arc<dyn KyokoEventListener>>>>,
}

impl KyokoEngine {
    pub fn init_new(state_dir: String, download_dir: String) -> Arc<Self> {
        let sdir = PathBuf::from(&state_dir);
        let _ = STATE_DIR_CACHE.set(sdir.clone());
        let _ = std::fs::create_dir_all(&sdir);
        let _ = std::fs::create_dir_all(&download_dir);

        let settings = load_settings_file(&sdir, &download_dir);
        let _ = std::fs::create_dir_all(&settings.download_dir);

        let history: Vec<HistoryItem> = load_json_vec(&sdir, "history.json");
        let uploads: Vec<UploadRecord> = load_json_vec(&sdir, "uploads.json");
        let search_history: Vec<SearchHistoryEntry> = load_json_vec(&sdir, "search_history.json");
        let persisted_queue: Vec<PersistedQueueEntry> = load_json_vec(&sdir, "queue.json");
        let prev_logs = if settings.ephemeral_mode {
            Vec::new()
        } else {
            load_logs(&sdir)
        };

        let mut logs = VecDeque::with_capacity(100);
        for l in prev_logs
            .into_iter()
            .rev()
            .take(100)
            .collect::<Vec<_>>()
            .into_iter()
            .rev()
        {
            logs.push_back(l);
        }

        let runtime = tokio::runtime::Builder::new_multi_thread()
            .worker_threads(4)
            .enable_all()
            .build()
            .expect("Tokio runtime init failed");

        let core = Arc::new(Self {
            runtime,
            state_dir: sdir,
            default_download_dir: download_dir,
            settings: Arc::new(RwLock::new(settings)),
            session: Arc::new(RwLock::new(None)),
            jobs: Arc::new(RwLock::new(Vec::new())),
            history: Arc::new(RwLock::new(history)),
            uploads: Arc::new(RwLock::new(uploads)),
            search_history: Arc::new(RwLock::new(search_history)),
            logs: Arc::new(RwLock::new(logs)),
            dl_sparkline: Arc::new(RwLock::new(VecDeque::from(vec![0u64; 40]))),
            ul_sparkline: Arc::new(RwLock::new(VecDeque::from(vec![0u64; 40]))),
            peak_dl: Arc::new(AtomicU64::new(0)),
            storage_used_cache: Arc::new(AtomicU64::new(0)),
            last_total_transferred: Arc::new(AtomicU64::new(0)),
            battery_saver: Arc::new(AtomicBool::new(false)),
            metered_net: Arc::new(AtomicBool::new(false)),
            battery_level: Arc::new(AtomicU32::new(100)),
            battery_charging: Arc::new(AtomicBool::new(true)),
            paused_by_battery: Arc::new(AtomicBool::new(false)),
            kill_switch_tripped: Arc::new(AtomicBool::new(false)),
            daily_data_used: Arc::new(AtomicU64::new(0)),
            daily_data_day: Arc::new(AtomicU64::new(0)),
            shutdown_flag: Arc::new(AtomicBool::new(false)),
            listener: Arc::new(RwLock::new(None)),
        });

        core.log("info", "Kyoko engine initialized");
        let _ = core.start_or_restart_session(persisted_queue);
        crate::engine::monitor::spawn_monitor(Arc::clone(&core));
        core
    }

    pub fn log(&self, level: &str, msg: &str) {
        let secs = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs())
            .unwrap_or(0);
        let line = format!("[{secs}] [{level}] {msg}");
        {
            let mut l = self.logs.write();
            while l.len() >= 100 {
                l.pop_front();
            }
            l.push_back(line.clone());
        }
        if !self.settings.read().ephemeral_mode {
            crate::config::append_log_line(&self.state_dir, "engine.log", &line);
        }
    }

    pub fn effective_limits(&self, cfg: &AppSettings) -> LimitsConfig {
        let dl_str = if cfg.alt_speed_enabled {
            &cfg.alt_dl_limit
        } else {
            &cfg.dl_limit
        };
        let ul_str = if cfg.alt_speed_enabled {
            &cfg.alt_ul_limit
        } else {
            &cfg.ul_limit
        };

        let mut dl_bps = parse_speed_bytes(dl_str).unwrap_or(0);
        let mut ul_bps = parse_speed_bytes(ul_str).unwrap_or(0);

        let (has_downloading, has_publishing_or_seeding) = {
            let jobs = self.jobs.read();
            let mut dl_any = false;
            let mut pub_any = false;
            for jm in jobs.iter() {
                if jm.user_paused {
                    continue;
                }
                if jm.is_upload_owned || jm.manual_seed_override {
                    pub_any = true;
                } else if jm.completed_at == 0 {
                    dl_any = true;
                }
            }
            (dl_any, pub_any)
        };
        if has_downloading && !has_publishing_or_seeding {
            let dl_ul_bps = parse_speed_bytes(&cfg.dl_ul_limit).unwrap_or(0);
            if dl_ul_bps > 0 {
                ul_bps = if ul_bps == 0 {
                    dl_ul_bps
                } else {
                    ul_bps.min(dl_ul_bps)
                };
            }
        }

        let saver = (cfg.battery_saver_throttle && self.battery_saver.load(Ordering::Relaxed))
            || (cfg.metered_throttle && self.metered_net.load(Ordering::Relaxed));
        if saver {
            let cap = 2 * 1024 * 1024u64;
            dl_bps = if dl_bps == 0 { cap } else { dl_bps.min(cap) };
            let ul_cap = 512 * 1024u64;
            ul_bps = if ul_bps == 0 {
                ul_cap
            } else {
                ul_bps.min(ul_cap)
            };
        }

        LimitsConfig {
            download_bps: NonZeroU32::new(dl_bps.min(u32::MAX as u64) as u32),
            upload_bps: NonZeroU32::new(ul_bps.min(u32::MAX as u64) as u32),
        }
    }

    pub fn apply_runtime_limits(&self) {
        let cfg = self.settings.read().clone();
        let lim = self.effective_limits(&cfg);
        if let Some(sess) = self.session.read().as_ref() {
            sess.ratelimits.set_download_bps(lim.download_bps);
            sess.ratelimits.set_upload_bps(lim.upload_bps);
        }
    }

    pub fn snapshot_queue_entries(&self) -> Vec<PersistedQueueEntry> {
        self.jobs
            .read()
            .iter()
            .map(|j| PersistedQueueEntry {
                id: j.id.clone(),
                name: j.name.clone(),
                category: j.category.clone(),
                source_uri: j.source_uri.clone(),
                torrent_path: j.torrent_path.clone(),
                info_hash: j.info_hash.clone(),
                job_dir: j.job_dir.clone(),
                status: if j.user_paused {
                    "paused".to_string()
                } else {
                    "active".to_string()
                },
                sequential: j.sequential,
                dl_limit: j.dl_limit.clone(),
                ul_limit: j.ul_limit.clone(),
                created_at: j.created_at,
                completed_at: j.completed_at,
                manual_seed_override: j.manual_seed_override,
                malware_detected: j.malware_detected,
                malware_reason: j.malware_reason.clone(),
                manual_name: j.manual_name,
                is_upload_owned: j.is_upload_owned,
            })
            .collect()
    }

    pub fn persist_queue(&self) {
        if self.settings.read().ephemeral_mode {
            return;
        }
        let items = self.snapshot_queue_entries();
        let _ = crate::config::save_json_vec(&self.state_dir, "queue.json", &items);
    }

    pub fn save_history_if_persistent(&self, hist: &[HistoryItem]) {
        if self.settings.read().ephemeral_mode {
            return;
        }
        let _ = crate::config::save_json_vec(&self.state_dir, "history.json", hist);
    }

    pub fn save_uploads_if_persistent(&self, ups: &[UploadRecord]) {
        if self.settings.read().ephemeral_mode {
            return;
        }
        let _ = crate::config::save_json_vec(&self.state_dir, "uploads.json", ups);
    }

    pub fn start_or_restart_session(
        &self,
        restore_queue: Vec<PersistedQueueEntry>,
    ) -> Result<(), String> {
        let cfg = self.settings.read().clone();
        let dl_dir = PathBuf::from(&cfg.download_dir);
        let _ = std::fs::create_dir_all(&dl_dir);

        let persist_dir = self.state_dir.join("fastresume");
        let _ = std::fs::create_dir_all(&persist_dir);

        let anon = cfg.anonymous_mode || cfg.privacy_mask_ip;
        let raw_eff_proxy = cfg.effective_proxy_url();
        let eff_proxy = coerce_proxy_for_privacy(&raw_eff_proxy, anon);
        let proxied_or_anon = !eff_proxy.is_empty() || anon;

        crate::search::indexers::set_search_proxy(&eff_proxy);
        crate::search::indexers::set_search_remote_dns(anon);
        crate::search::indexers::set_search_doh(cfg.doh_enabled);

        if is_kill_switch_blocking_unproxied(&cfg) {
            self.kill_switch_tripped.store(true, Ordering::Relaxed);
            self.log(
                "warn",
                "Proxy Kill-Switch: refusing to start unproxied session without a configured proxy.",
            );
            // Keep restored job metadata paused so nothing is lost.
            let mut paused_jobs = Vec::new();
            for prev in restore_queue {
                paused_jobs.push(JobMeta {
                    id: prev.id,
                    rqbit_id: None,
                    name: prev.name,
                    category: prev.category,
                    source_uri: prev.source_uri,
                    torrent_path: prev.torrent_path,
                    info_hash: prev.info_hash,
                    job_dir: prev.job_dir,
                    sequential: prev.sequential,
                    super_seeding: false,
                    dl_limit: prev.dl_limit,
                    ul_limit: prev.ul_limit,
                    user_paused: true,
                    paused_by_battery: false,
                    battery_override: false,
                    created_at: prev.created_at,
                    completed_at: prev.completed_at,
                    manual_seed_override: prev.manual_seed_override,
                    manual_name: prev.manual_name,
                    is_upload_owned: prev.is_upload_owned,
                    notified_complete: prev.completed_at > 0,
                    notified_error: false,
                    malware_detected: prev.malware_detected,
                    malware_reason: prev.malware_reason,
                    mw_names_scanned: false,
                    last_mw_scan: 0,
                    last_note: "Proxy Kill-Switch: configure a proxy before starting transfers."
                        .to_string(),
                });
            }
            *self.jobs.write() = paused_jobs;
            return Err(
                "Proxy Kill-Switch: configure a proxy before starting transfers.".to_string(),
            );
        }
        self.kill_switch_tripped.store(false, Ordering::Relaxed);

        let mut trackers = HashSet::new();
        for t in filtered_default_trackers(proxied_or_anon) {
            if let Ok(u) = url::Url::parse(&t) {
                trackers.insert(u);
            }
        }

        let peer_cap = match cfg.max_peers.trim().to_ascii_lowercase().as_str() {
            "auto" | "" => {
                if self.battery_saver.load(Ordering::Relaxed) && cfg.battery_saver_throttle {
                    Some(60)
                } else {
                    Some(200)
                }
            }
            other => other.parse::<usize>().ok().map(|n| n.clamp(10, 500)),
        };

        let eff_dht = cfg.enable_dht && !(anon && cfg.disable_dht_anon);
        let eff_lpd = cfg.enable_lpd && !(anon && cfg.disable_lpd_pex_anon);

        let opts = SessionOptions {
            dht: if eff_dht {
                Some(DhtSessionConfig {
                    bootstrap_addrs: None,
                    port: None,
                    persistence: Default::default(),
                })
            } else {
                None
            },
            fastresume: true,
            persistence: Some(SessionPersistenceConfig::Json {
                folder: Some(persist_dir),
            }),
            listen: if anon {
                None
            } else {
                Some(ListenerOptions {
                    mode: ListenerMode::TcpAndUtp,
                    listen_addr: SocketAddr::from(([0, 0, 0, 0], cfg.bt_port)),
                    enable_upnp_port_forwarding: cfg.enable_upnp,
                    ipv4_only: !cfg.enable_dht6,
                    ..Default::default()
                })
            },
            connect: Some(ConnectionOptions {
                enable_tcp: true,
                proxy_url: if eff_proxy.is_empty() {
                    None
                } else {
                    Some(eff_proxy.clone())
                },
                peer_opts: Some(PeerConnectionOptions {
                    connect_timeout: Some(Duration::from_secs(cfg.connect_timeout as u64)),
                    ..Default::default()
                }),
            }),
            ratelimits: self.effective_limits(&cfg),
            peer_limit: peer_cap,
            trackers,
            disable_local_service_discovery: !eff_lpd,
            ipv4_only: !cfg.enable_dht6,
            client_name_and_version: if anon {
                None
            } else {
                Some("Kyoko/1.3.0".to_string())
            },
            ..Default::default()
        };

        let sess = self
            .runtime
            .block_on(Session::new_with_opts(dl_dir, opts))
            .map_err(|e| format!("Session startup error: {e}"))?;

        self.last_total_transferred.store(0, Ordering::Relaxed);
        *self.session.write() = Some(Arc::clone(&sess));

        // Reconcile torrents already restored by librqbit JSON persistence + custom metadata queue
        let existing_torrents: Vec<(usize, String, Option<String>, String)> =
            sess.with_torrents(|iter| {
                iter.map(|(id, mgr)| {
                    (
                        id,
                        mgr.info_hash().as_string(),
                        mgr.name(),
                        mgr.output_folder().to_string_lossy().to_string(),
                    )
                })
                .collect()
            });

        let low_bat = self.is_low_battery(&cfg);
        let bat_note = format!(
            "Paused: low battery ({}% \u{2264} {}%)",
            self.battery_level.load(Ordering::Relaxed),
            cfg.min_battery_percent
        );
        let mut new_jobs = Vec::new();
        for (tid, ih, opt_name, out_dir) in existing_torrents {
            let match_prev = restore_queue.iter().find(|q| q.info_hash == ih);
            let now = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map(|d| d.as_secs() as i64)
                .unwrap_or(0);
            let mw_detected = match_prev.map(|p| p.malware_detected).unwrap_or(false);
            let mw_reason = match_prev
                .map(|p| p.malware_reason.clone())
                .unwrap_or_default();
            let user_paused = mw_detected
                || match_prev.map(|p| p.status == "paused").unwrap_or(false);
            let bat_paused = low_bat && !user_paused && !mw_detected;
            if mw_detected || bat_paused {
                if let Some(h) = sess.get(tid.into()) {
                    let _ = self.runtime.block_on(sess.pause(&h));
                }
            }
            let manual_name = match_prev.map(|p| p.manual_name).unwrap_or(false);
            let name = if manual_name {
                match_prev
                    .map(|p| p.name.clone())
                    .filter(|n| !n.is_empty())
                    .or(opt_name)
                    .unwrap_or_else(|| ih.clone())
            } else {
                opt_name
                    .or_else(|| match_prev.map(|p| p.name.clone()))
                    .unwrap_or_else(|| ih.clone())
            };
            let category = match_prev.map(|p| p.category.clone()).unwrap_or_default();
            let is_upload_owned = match_prev
                .map(|p| p.is_upload_owned || p.category.eq_ignore_ascii_case("Uploads"))
                .unwrap_or(false);
            new_jobs.push(JobMeta {
                id: match_prev.map(|p| p.id.clone()).unwrap_or_else(|| {
                    format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8])
                }),
                rqbit_id: Some(tid),
                name,
                category,
                source_uri: match_prev.map(|p| p.source_uri.clone()).unwrap_or_default(),
                torrent_path: match_prev
                    .map(|p| p.torrent_path.clone())
                    .unwrap_or_default(),
                info_hash: ih,
                job_dir: out_dir,
                sequential: match_prev.map(|p| p.sequential).unwrap_or(cfg.sequential),
                super_seeding: false,
                dl_limit: match_prev
                    .map(|p| p.dl_limit.clone())
                    .unwrap_or_else(|| "0".to_string()),
                ul_limit: match_prev
                    .map(|p| p.ul_limit.clone())
                    .unwrap_or_else(|| "0".to_string()),
                user_paused,
                paused_by_battery: bat_paused,
                battery_override: false,
                created_at: match_prev.map(|p| p.created_at).unwrap_or(now),
                completed_at: match_prev.map(|p| p.completed_at).unwrap_or(0),
                manual_seed_override: match_prev
                    .map(|p| p.manual_seed_override)
                    .unwrap_or(false),
                manual_name,
                is_upload_owned,
                notified_complete: match_prev.map(|p| p.completed_at > 0).unwrap_or(false),
                notified_error: false,
                malware_detected: mw_detected,
                malware_reason: mw_reason.clone(),
                mw_names_scanned: false,
                last_mw_scan: 0,
                last_note: if mw_detected {
                    format!("Malware detected: {mw_reason}")
                } else if bat_paused {
                    bat_note.clone()
                } else {
                    String::new()
                },
            });
        }

        // Also re-queue persisted queue items that weren't in librqbit persistence yet
        for prev in restore_queue {
            if !new_jobs
                .iter()
                .any(|j| !prev.info_hash.is_empty() && j.info_hash == prev.info_hash)
                && !prev.source_uri.is_empty()
            {
                let src_uri = prev.source_uri.trim();
                let is_http = src_uri
                    .as_bytes()
                    .get(..7)
                    .is_some_and(|b| b.eq_ignore_ascii_case(b"http://"))
                    || src_uri
                        .as_bytes()
                        .get(..8)
                        .is_some_and(|b| b.eq_ignore_ascii_case(b"https://"));
                let user_paused = prev.malware_detected || prev.status == "paused";
                let bat_paused = low_bat && !user_paused && !prev.malware_detected;
                let paused = user_paused || bat_paused;
                let add_opts = AddTorrentOptions {
                    paused,
                    overwrite: cfg.allow_overwrite,
                    trackers: if cfg.announce_to_all_trackers {
                        Some(filtered_default_trackers(proxied_or_anon))
                    } else {
                        None
                    },
                    ..Default::default()
                };
                let add_res = if is_magnet_uri(src_uri) {
                    self.runtime
                        .block_on(sess.add_torrent(AddTorrent::from_url(src_uri), Some(add_opts)))
                } else if is_http {
                    match self.runtime.block_on(fetch_url_bytes_hardened(
                        src_uri,
                        &eff_proxy,
                        anon,
                        Duration::from_secs(12),
                        "Kyoko/1.2",
                        20 * 1024 * 1024,
                    )) {
                        Ok(bytes) if bytes.len() > 2 => self.runtime.block_on(
                            sess.add_torrent(AddTorrent::from_bytes(bytes), Some(add_opts)),
                        ),
                        _ => continue,
                    }
                } else {
                    continue;
                };
                if let Ok(resp) = add_res {
                    if let Some(handle) = resp.into_handle() {
                        let name = if prev.manual_name && !prev.name.is_empty() {
                            prev.name.clone()
                        } else {
                            handle.name().unwrap_or_else(|| prev.name.clone())
                        };
                        let is_upload_owned =
                            prev.is_upload_owned || prev.category.eq_ignore_ascii_case("Uploads");
                        new_jobs.push(JobMeta {
                            id: prev.id,
                            rqbit_id: Some(handle.id()),
                            name,
                            category: prev.category,
                            source_uri: prev.source_uri,
                            torrent_path: prev.torrent_path,
                            info_hash: handle.info_hash().as_string(),
                            job_dir: handle.output_folder().to_string_lossy().to_string(),
                            sequential: prev.sequential,
                            super_seeding: false,
                            dl_limit: prev.dl_limit,
                            ul_limit: prev.ul_limit,
                            user_paused,
                            paused_by_battery: bat_paused,
                            battery_override: false,
                            created_at: prev.created_at,
                            completed_at: prev.completed_at,
                            manual_seed_override: prev.manual_seed_override,
                            manual_name: prev.manual_name,
                            is_upload_owned,
                            notified_complete: prev.completed_at > 0,
                            notified_error: false,
                            last_note: if prev.malware_detected {
                                format!("Malware detected: {}", prev.malware_reason)
                            } else if bat_paused {
                                bat_note.clone()
                            } else {
                                String::new()
                            },
                            malware_detected: prev.malware_detected,
                            malware_reason: prev.malware_reason,
                            mw_names_scanned: false,
                            last_mw_scan: 0,
                        });
                    }
                }
            }
        }

        *self.jobs.write() = new_jobs;
        self.reconcile_battery_pause();
        self.persist_queue();
        Ok(())
    }

    pub fn build_snapshot(&self) -> EngineSnapshot {
        let cfg = self.settings.read().clone();
        let sess_guard = self.session.read();
        let sess_opt = sess_guard.as_ref();

        let mut agg_dl = 0u64;
        let mut agg_ul = 0u64;
        let mut active_cnt = 0u32;
        let mut queued_cnt = 0u32;
        let mut done_cnt = 0u32;
        let mut paused_cnt = 0u32;
        let mut error_cnt = 0u32;
        let mut session_bytes = 0u64;
        let mut summaries = Vec::new();

        let mut missing_reverify_ids: Vec<String> = Vec::new();
        static LAST_MISSING_SCAN: OnceLock<
            std::sync::Mutex<std::collections::HashMap<String, std::time::Instant>>,
        > = OnceLock::new();
        let scan_map = LAST_MISSING_SCAN.get_or_init(|| std::sync::Mutex::new(Default::default()));
        let now_inst = std::time::Instant::now();

        let jobs_snap = self.jobs.read().clone();
        for jm in &jobs_snap {
            let mut status = if jm.user_paused || jm.paused_by_battery { "paused" } else { "queued" }.to_string();
            let mut name = jm.name.clone();
            let mut done_bytes = 0u64;
            let mut total_bytes = 0u64;
            let mut dl_speed = 0u64;
            let mut ul_speed = 0u64;
            let mut peers = 0u32;
            let mut seeders = 0u32;
            let mut eta_seconds = None;
            let mut note = jm.last_note.clone();
            let mut file_count = 0u32;
            let mut uploaded_bytes = 0u64;

            if let (Some(sess), Some(tid)) = (sess_opt, jm.rqbit_id) {
                if let Some(mgr) = sess.get(tid.into()) {
                    if !jm.manual_name {
                        if let Some(real_name) = mgr.name() {
                            if !real_name.is_empty()
                                && (name.is_empty() || name.eq_ignore_ascii_case(&jm.info_hash))
                            {
                                name = real_name;
                            }
                        }
                    }
                    let st = mgr.stats();
                    done_bytes = st.progress_bytes;
                    total_bytes = st.total_bytes;
                    uploaded_bytes = st.uploaded_bytes;
                    file_count = mgr
                        .with_metadata(|m| m.file_infos.len() as u32)
                        .unwrap_or(0);
                    let is_initializing = matches!(st.state, librqbit::TorrentStatsState::Initializing { .. });

                    if cfg.auto_recheck_missing && !is_initializing && done_bytes > 0 && st.error.is_none() {
                        let should_scan = scan_map
                            .lock()
                            .map(|mut m| {
                                let due = m
                                    .get(&jm.id)
                                    .map(|t| now_inst.duration_since(*t) >= Duration::from_secs(6))
                                    .unwrap_or(true);
                                if due {
                                    m.insert(jm.id.clone(), now_inst);
                                }
                                due
                            })
                            .unwrap_or(false);
                        if should_scan {
                            let selected = mgr.only_files();
                            let out_dir = mgr.output_folder().to_path_buf();
                            let missing = mgr
                                .with_metadata(|m| {
                                    m.file_infos.iter().enumerate().any(|(idx, fi)| {
                                        let is_sel = selected
                                            .as_ref()
                                            .map(|v| v.contains(&idx))
                                            .unwrap_or(true);
                                        if !is_sel {
                                            return false;
                                        }
                                        let prog = st.file_progress.get(idx).copied().unwrap_or(0);
                                        if prog == 0 {
                                            return false;
                                        }
                                        let Some(full_path) =
                                            safe_job_file_path(&out_dir, &fi.relative_filename)
                                        else {
                                            return false;
                                        };
                                        match std::fs::metadata(&full_path) {
                                            Ok(md) => fi.len > 0 && md.len() == 0,
                                            Err(_) => true,
                                        }
                                    })
                                })
                                .unwrap_or(false);
                            if missing {
                                missing_reverify_ids.push(jm.id.clone());
                                note = "Missing file(s) detected — rechecking & re-downloading missing parts.".to_string();
                            }
                        }
                    }

                    if let Some(err) = st.error {
                        status = "error".to_string();
                        note = err;
                    } else if st.finished {
                        if matches!(st.state, librqbit::TorrentStatsState::Paused) {
                            let is_seed_job = jm.is_upload_owned || jm.manual_seed_override;
                            status = if is_seed_job {
                                "paused".to_string()
                            } else {
                                "complete".to_string()
                            };
                        } else {
                            status = "seeding".to_string();
                            if let Some(live) = st.live {
                                ul_speed = live.upload_speed.as_bytes();
                                peers = live.snapshot.peer_stats.live;
                                seeders = live.snapshot.peer_stats.live_seeders;
                            }
                        }
                    } else {
                        match st.state {
                            librqbit::TorrentStatsState::Initializing { paused } => {
                                status = if paused || jm.user_paused || jm.paused_by_battery {
                                    "paused"
                                } else {
                                    "resolving"
                                }
                                .to_string();
                                if done_bytes > 0 && note.is_empty() {
                                    note = "Verifying existing files on disk...".to_string();
                                }
                            }
                            librqbit::TorrentStatsState::Paused => {
                                status = "paused".to_string();
                            }
                            librqbit::TorrentStatsState::Live => {
                                status = "downloading".to_string();
                                if let Some(live) = st.live {
                                    dl_speed = live.download_speed.as_bytes();
                                    ul_speed = live.upload_speed.as_bytes();
                                    peers = live.snapshot.peer_stats.live;
                                    seeders = live.snapshot.peer_stats.live_seeders;
                                    if dl_speed > 0 && total_bytes > done_bytes {
                                        eta_seconds = Some((total_bytes - done_bytes) / dl_speed);
                                    }
                                }
                            }
                            librqbit::TorrentStatsState::Error => {
                                status = "error".to_string();
                            }
                        }
                    }
                }
            }

            let pct = if total_bytes > 0 {
                ((done_bytes as f64 / total_bytes as f64) * 100.0).clamp(0.0, 100.0)
            } else if status == "complete" || status == "seeding" {
                100.0
            } else {
                0.0
            };
            let ratio = if done_bytes > 0 {
                uploaded_bytes as f64 / done_bytes as f64
            } else {
                0.0
            };
            session_bytes = session_bytes.saturating_add(done_bytes);

            match status.as_str() {
                "downloading" | "resolving" => {
                    active_cnt += 1;
                    agg_dl = agg_dl.saturating_add(dl_speed);
                    agg_ul = agg_ul.saturating_add(ul_speed);
                }
                "queued" => queued_cnt += 1,
                "complete" | "seeding" => {
                    done_cnt += 1;
                    agg_ul = agg_ul.saturating_add(ul_speed);
                }
                "paused" => paused_cnt += 1,
                "error" => error_cnt += 1,
                _ => {}
            }

            summaries.push(JobSummary {
                id: jm.id.clone(),
                name,
                category: jm.category.clone(),
                status,
                done_bytes,
                total_bytes,
                pct,
                dl_speed,
                ul_speed,
                dl_limit: jm.dl_limit.clone(),
                ul_limit: jm.ul_limit.clone(),
                sequential: jm.sequential,
                super_seeding: jm.super_seeding,
                peers,
                seeders,
                ratio,
                eta_seconds,
                info_hash: jm.info_hash.clone(),
                magnet: crate::util::build_canonical_magnet(&jm.info_hash, &jm.name, &[]),
                job_dir: jm.job_dir.clone(),
                malware_detected: jm.malware_detected,
                malware_reason: jm.malware_reason.clone(),
                note,
                file_count,
                created_at: jm.created_at,
            });
        }

        let dl_path = Path::new(&cfg.download_dir);
        let vm_free = crate::engine::stats::free_disk_bytes(dl_path);
        let storage_used = self.storage_used_cache.load(Ordering::Relaxed);
        let anon = cfg.anonymous_mode || cfg.privacy_mask_ip;
        let proxied_or_anon = anon || !cfg.effective_proxy_url().is_empty();

        let snap = EngineSnapshot {
            work_dir: cfg.download_dir.clone(),
            max_parallel: cfg.max_parallel,
            speed_limit: if cfg.alt_speed_enabled {
                cfg.alt_dl_limit.clone()
            } else {
                cfg.dl_limit.clone()
            },
            ul_limit: if cfg.alt_speed_enabled {
                cfg.alt_ul_limit.clone()
            } else {
                cfg.ul_limit.clone()
            },
            alt_speed_enabled: cfg.alt_speed_enabled,
            battery_saver_active: self.battery_saver.load(Ordering::Relaxed),
            metered_active: self.metered_net.load(Ordering::Relaxed),
            sequential: cfg.sequential,
            tracker_count: filtered_default_trackers(proxied_or_anon).len() as u32,
            vm_free,
            storage_used,
            storage_limit_bytes: crate::config::parse_size_limit_bytes(&cfg.max_storage_limit),
            daily_data_used: self.daily_data_used.load(Ordering::Relaxed),
            daily_data_limit_bytes: crate::config::parse_size_limit_bytes(&cfg.daily_data_limit),
            low_battery_paused: self.paused_by_battery.load(Ordering::Relaxed),
            history_count: self.history.read().len() as u32,
            agg_dl,
            agg_ul,
            peak_dl: self.peak_dl.load(Ordering::Relaxed),
            session_bytes,
            active_cnt,
            queued_cnt,
            done_cnt,
            paused_cnt,
            error_cnt,
            sparkline: self.dl_sparkline.read().iter().copied().collect(),
            ul_sparkline: self.ul_sparkline.read().iter().copied().collect(),
            jobs: summaries,
            settings: cfg,
        };
        drop(sess_guard);
        for id in missing_reverify_ids {
            let _ = self.reverify_job_from_disk(
                &id,
                Some("Missing file(s) detected — rechecking & re-downloading missing parts."),
            );
        }
        snap
    }

    pub fn is_low_battery(&self, cfg: &AppSettings) -> bool {
        let threshold = cfg.min_battery_percent;
        threshold > 0
            && !self.battery_charging.load(Ordering::Relaxed)
            && self.battery_level.load(Ordering::Relaxed) <= threshold
    }

    pub fn reconcile_battery_pause(&self) {
        let cfg = self.settings.read().clone();
        let clamped = self.battery_level.load(Ordering::Relaxed);
        let threshold = cfg.min_battery_percent;
        let should_pause = self.is_low_battery(&cfg);
        let was_paused = self.paused_by_battery.load(Ordering::Relaxed);

        if should_pause {
            self.paused_by_battery.store(true, Ordering::Relaxed);
            let note = format!("Paused: low battery ({clamped}% \u{2264} {threshold}%)");
            let ids: Vec<usize> = {
                let mut jobs = self.jobs.write();
                let mut out = Vec::new();
                for j in jobs.iter_mut() {
                    if !j.user_paused && !j.battery_override && !j.malware_detected {
                        j.paused_by_battery = true;
                        j.last_note = note.clone();
                        if let Some(tid) = j.rqbit_id {
                            out.push(tid);
                        }
                    }
                }
                out
            };
            if !was_paused || !ids.is_empty() {
                if !was_paused {
                    self.log(
                        "warn",
                        &format!("Battery at {clamped}% (<= {threshold}%) — pausing active transfers."),
                    );
                }
                if let Some(sess) = self.session.read().clone() {
                    for rq_id in ids {
                        if let Some(h) = sess.get(rq_id.into()) {
                            if !matches!(h.stats().state, librqbit::TorrentStatsState::Paused) {
                                let _ = self.runtime.block_on(sess.pause(&h));
                            }
                        }
                    }
                }
            }
            return;
        }

        // Battery recovered, plugged in, or threshold disabled.
        self.paused_by_battery.store(false, Ordering::Relaxed);
        let ids_to_resume: Vec<usize> = {
            let mut jobs = self.jobs.write();
            let mut out = Vec::new();
            for j in jobs.iter_mut() {
                j.battery_override = false;
                if j.paused_by_battery && !j.user_paused && !j.malware_detected {
                    j.paused_by_battery = false;
                    if j.last_note.starts_with("Paused: low battery")
                        || j.last_note.starts_with("Queued (paused): low battery")
                    {
                        j.last_note.clear();
                    }
                    if let Some(tid) = j.rqbit_id {
                        out.push(tid);
                    }
                }
            }
            out
        };
        if !was_paused && ids_to_resume.is_empty() {
            return;
        }
        if self.kill_switch_tripped.load(Ordering::Relaxed)
            || is_kill_switch_blocking_unproxied(&cfg)
        {
            self.log(
                "warn",
                "Battery recovered, but Proxy Kill-Switch keeps transfers paused.",
            );
            return;
        }
        if !ids_to_resume.is_empty() {
            self.log(
                "info",
                &format!("Battery recovered ({clamped}%) — resuming queued transfers."),
            );
            if let Some(sess) = self.session.read().clone() {
                for rq_id in ids_to_resume {
                    if let Some(h) = sess.get(rq_id.into()) {
                        let _ = self.runtime.block_on(sess.unpause(&h));
                    }
                }
            }
        }
    }

    pub fn set_battery_state(&self, level: u32, charging: bool) {
        self.battery_level.store(level.min(100), Ordering::Relaxed);
        self.battery_charging.store(charging, Ordering::Relaxed);
        self.reconcile_battery_pause();
    }
}
