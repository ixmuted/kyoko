use crate::config::{
    load_json_vec, load_logs, load_settings_file, AppSettings, HistoryItem, PersistedQueueEntry,
    SearchHistoryEntry, UploadRecord,
};
use crate::engine::EngineSnapshot;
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
    pub disk_name: String,
    pub show_verify_status: bool,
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
                disk_name: j.disk_name.clone(),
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
                    disk_name: prev.disk_name,
                    show_verify_status: false,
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

        let eff_dht = cfg.enable_dht && !proxied_or_anon && !(anon && cfg.disable_dht_anon);
        let eff_lpd = cfg.enable_lpd && !proxied_or_anon && !(anon && cfg.disable_lpd_pex_anon);
        // Never allow uTP (UDP) when proxy, Tor, anonymous mode, or kill-switch is active.
        let eff_utp = cfg.enable_utp && !proxied_or_anon && !cfg.privacy_kill_switch;

        let ipv6_supported = cfg.enable_dht6
            && std::net::TcpListener::bind(SocketAddr::from(([0u16; 8], 0))).is_ok();

        let build_opts = |use_ipv6: bool| -> SessionOptions {
            let listen_addr = if use_ipv6 {
                SocketAddr::from(([0u16; 8], cfg.bt_port))
            } else {
                SocketAddr::from(([0, 0, 0, 0], cfg.bt_port))
            };
            SessionOptions {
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
                    folder: Some(persist_dir.clone()),
                }),
                listen: if proxied_or_anon {
                    None
                } else {
                    Some(ListenerOptions {
                        mode: if eff_utp {
                            ListenerMode::TcpAndUtp
                        } else {
                            ListenerMode::TcpOnly
                        },
                        listen_addr,
                        enable_upnp_port_forwarding: cfg.enable_upnp,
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
                trackers: trackers.clone(),
                disable_local_service_discovery: !eff_lpd,
                ipv4_only: !use_ipv6,
                client_name_and_version: if anon {
                    None
                } else {
                    Some("Kyoko/1.4.0".to_string())
                },
                ..Default::default()
            }
        };

        let sess = match self
            .runtime
            .block_on(Session::new_with_opts(dl_dir.clone(), build_opts(ipv6_supported)))
        {
            Ok(s) => s,
            Err(first_err) if ipv6_supported => {
                self.log(
                    "warn",
                    &format!("IPv6 listener failed ({first_err}); falling back to IPv4 0.0.0.0"),
                );
                self.runtime
                    .block_on(Session::new_with_opts(dl_dir, build_opts(false)))
                    .map_err(|e| format!("Session startup error: {e}"))?
            }
            Err(e) => return Err(format!("Session startup error: {e}")),
        };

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
            "Paused: low battery ({}%)",
            self.battery_level.load(Ordering::Relaxed)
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
            if let Some(h) = sess.get(tid.into()) {
                if mw_detected || bat_paused || user_paused {
                    let _ = self.runtime.block_on(sess.pause(&h));
                } else if matches!(
                    h.stats().state,
                    librqbit::TorrentStatsState::Paused
                        | librqbit::TorrentStatsState::Initializing { paused: true }
                ) {
                    let _ = self.runtime.block_on(sess.unpause(&h));
                }
            }
            let manual_name = match_prev.map(|p| p.manual_name).unwrap_or(false);
            let disk_name = match_prev
                .map(|p| p.disk_name.clone())
                .filter(|d| !d.is_empty())
                .or_else(|| opt_name.clone())
                .unwrap_or_default();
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
                disk_name,
                show_verify_status: false,
            });
        }

        // Also re-queue persisted queue items that weren't in librqbit persistence yet
        for prev in restore_queue {
            let already_restored = new_jobs
                .iter()
                .any(|j| !prev.info_hash.is_empty() && j.info_hash == prev.info_hash);
            if already_restored {
                continue;
            }
            if prev.source_uri.is_empty() {
                let ih_low = prev.info_hash.trim().to_ascii_lowercase();
                let manifest_candidates = [
                    PathBuf::from(&prev.torrent_path),
                    self.state_dir.join("created_torrents").join(format!("{ih_low}.torrent")),
                    self.state_dir.join("torrent_cache").join(format!("{ih_low}.torrent")),
                ];
                let local_bytes = manifest_candidates
                    .iter()
                    .find(|p| p.is_file())
                    .and_then(|p| std::fs::read(p).ok())
                    .filter(|b| !b.is_empty());
                if let Some(bytes) = local_bytes {
                    let out_dir = if !prev.job_dir.is_empty() && Path::new(&prev.job_dir).exists() {
                        Some(prev.job_dir.clone())
                    } else {
                        None
                    };
                    if out_dir.is_some() {
                        let user_paused = prev.malware_detected || prev.status == "paused";
                        let bat_paused = low_bat && !user_paused && !prev.malware_detected;
                        let paused = user_paused || bat_paused;
                        let add_opts = AddTorrentOptions {
                            paused,
                            overwrite: true,
                            output_folder: out_dir,
                            ..Default::default()
                        };
                        if let Ok(resp) = self
                            .runtime
                            .block_on(sess.add_torrent(AddTorrent::from_bytes(bytes), Some(add_opts)))
                        {
                            if let Some(handle) = resp.into_handle() {
                                if !paused
                                    && matches!(
                                        handle.stats().state,
                                        librqbit::TorrentStatsState::Paused
                                            | librqbit::TorrentStatsState::Initializing { paused: true }
                                    )
                                {
                                    let _ = self.runtime.block_on(sess.unpause(&handle));
                                }
                                let real_name = handle.name();
                                let disk_name = if !prev.disk_name.is_empty() {
                                    prev.disk_name.clone()
                                } else {
                                    real_name.clone().unwrap_or_default()
                                };
                                let name = if prev.manual_name && !prev.name.is_empty() {
                                    prev.name.clone()
                                } else {
                                    real_name.unwrap_or_else(|| prev.name.clone())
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
                                    disk_name,
                                    show_verify_status: false,
                                });
                            }
                        }
                    }
                }
                continue;
            }
            if !prev.source_uri.is_empty()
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
                    match self.runtime.block_on(async {
                        tokio::time::timeout(
                            Duration::from_secs(15),
                            sess.add_torrent(AddTorrent::from_url(src_uri), Some(add_opts)),
                        )
                        .await
                    }) {
                        Ok(inner) => inner,
                        Err(_) => {
                            if !prev.info_hash.is_empty() {
                                let ih_low = prev.info_hash.to_ascii_lowercase();
                                let orphan_id = sess.with_torrents(|iter| {
                                    for (id, m) in iter {
                                        if m.info_hash().as_string().eq_ignore_ascii_case(&ih_low) {
                                            return Some(id);
                                        }
                                    }
                                    None
                                });
                                if let Some(oid) = orphan_id {
                                    let _ = self.runtime.block_on(sess.delete(oid.into(), false));
                                }
                            }
                            continue;
                        }
                    }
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
                        let real_name = handle.name();
                        let disk_name = if !prev.disk_name.is_empty() {
                            prev.disk_name.clone()
                        } else {
                            real_name.clone().unwrap_or_default()
                        };
                        let name = if prev.manual_name && !prev.name.is_empty() {
                            prev.name.clone()
                        } else {
                            real_name.unwrap_or_else(|| prev.name.clone())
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
                            disk_name,
                            show_verify_status: false,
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

}
