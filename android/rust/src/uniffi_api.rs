use crate::config::{save_json_vec, save_settings_file, AppSettings, CustomSearchSource, HistoryItem, SearchHistoryEntry, UploadRecord};
use crate::engine::stats::build_engine_stats;
use crate::engine::{ActionResult, EngineSnapshot, EngineStatsInfo, JobDetails, KyokoEngine, KyokoEventListener};
use crate::search::query::execute_search;
use crate::search::SearchResponse;
use crate::security::{
    build_e2ee_bundle_json, create_safe_zip, decrypt_e2ee_vault, encrypt_e2ee_vault,
    parse_decrypted_vault_payload, scan_path_security, DecryptedVaultPayload, SecurityScanResult,
    ZipBundleResult,
};
use crate::torrent::{build_torrent_from_path, TorrentBuildResult};
use crate::uniffi_helpers::{check_search_rate_limit, is_path_within_roots, safe_download_roots};
use crate::util::{generate_qr_matrix, QrMatrix};
use std::path::{Path, PathBuf};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{SystemTime, UNIX_EPOCH};

const MAX_UPLOADS_ENTRIES: usize = 500;
const MAX_HISTORY_ENTRIES: usize = 2000;

#[derive(Debug, Clone, uniffi::Record)]
pub struct TextResult {
    pub ok: bool,
    pub text: String,
    pub error: Option<String>,
}

#[derive(uniffi::Object)]
pub struct KyokoCore {
    engine: Arc<KyokoEngine>,
}

#[uniffi::export]
pub fn install_at_rest_key(state_dir: String, key_bytes: Vec<u8>) -> bool {
    crate::security::register_keystore_at_rest_key(std::path::Path::new(&state_dir), &key_bytes)
}

#[uniffi::export]
impl KyokoCore {
    #[uniffi::constructor]
    pub fn new(state_dir: String, download_dir: String) -> Arc<Self> {
        #[cfg(target_os = "android")]
        {
            let _ = android_logger::init_once(
                android_logger::Config::default()
                    .with_max_level(log::LevelFilter::Info)
                    .with_tag("KyokoRust"),
            );
        }
        crate::security::install_sanitized_panic_hook();
        Arc::new(Self {
            engine: KyokoEngine::init_new(state_dir, download_dir),
        })
    }

    pub fn set_listener(&self, listener: Box<dyn KyokoEventListener>) {
        let cb: Arc<dyn KyokoEventListener> = Arc::from(listener);
        *self.engine.listener.write() = Some(Arc::clone(&cb));
        let snap = self.engine.build_snapshot();
        cb.on_snapshot(snap);
    }

    pub fn clear_listener(&self) {
        *self.engine.listener.write() = None;
    }

    pub fn set_battery_state(&self, level: u32, charging: bool) {
        self.engine.set_battery_state(level, charging);
    }

    pub fn set_power_network_state(&self, battery_saver: bool, metered: bool) {
        let prev_b = self.engine.battery_saver.swap(battery_saver, Ordering::Relaxed);
        let prev_m = self.engine.metered_net.swap(metered, Ordering::Relaxed);
        if prev_b != battery_saver || prev_m != metered {
            self.engine.apply_runtime_limits();
        }
    }

    pub fn snapshot(&self) -> EngineSnapshot {
        self.engine.build_snapshot()
    }

    pub fn engine_stats(&self) -> EngineStatsInfo {
        let sess = self.engine.session.read();
        let cfg = self.engine.settings.read();
        build_engine_stats(sess.as_deref(), &cfg)
    }

    pub fn get_settings(&self) -> AppSettings {
        self.engine.settings.read().clone()
    }

    pub fn update_settings(&self, mut next: AppSettings, restart_engine: bool) -> ActionResult {
        next.sanitize(&self.engine.default_download_dir);
        let _ = std::fs::create_dir_all(&next.download_dir);
        if let Err(e) = save_settings_file(&self.engine.state_dir, &next) {
            return ActionResult::fail(format!("Failed saving settings: {e}"));
        }

        let prev = self.engine.settings.read().clone();
        let session_changed = prev.anonymous_mode != next.anonymous_mode
            || prev.privacy_mask_ip != next.privacy_mask_ip
            || prev.privacy_kill_switch != next.privacy_kill_switch
            || prev.proxy_url != next.proxy_url
            || prev.tor_socks5_proxy != next.tor_socks5_proxy
            || prev.bt_port != next.bt_port
            || prev.enable_dht != next.enable_dht
            || prev.enable_dht6 != next.enable_dht6
            || prev.enable_lpd != next.enable_lpd
            || prev.enable_upnp != next.enable_upnp
            || prev.disable_dht_anon != next.disable_dht_anon
            || prev.disable_lpd_pex_anon != next.disable_lpd_pex_anon
            || prev.download_dir != next.download_dir;

        let anon = next.anonymous_mode || next.privacy_mask_ip;
        let eff_proxy = crate::security::coerce_proxy_for_privacy(&next.effective_proxy_url(), anon);
        crate::search::indexers::set_search_proxy(&eff_proxy);
        crate::search::indexers::set_search_remote_dns(anon);
        crate::search::indexers::set_search_doh(next.doh_enabled);
        *self.engine.settings.write() = next;
        self.engine.apply_runtime_limits();
        self.engine.reconcile_battery_pause();

        if restart_engine || session_changed {
            let queue = self.engine.snapshot_queue_entries();
            // Release the listen port and files before the replacement session starts.
            let previous = self.engine.session.write().take();
            if let Some(sess) = previous {
                self.engine.runtime.block_on(sess.stop());
            }
            if let Err(e) = self.engine.start_or_restart_session(queue) {
                self.engine.log("error", &format!("Engine restart failed: {e}"));
                return ActionResult::fail(e);
            }
        }
        ActionResult::success("Settings updated")
    }

    pub fn reset_settings(&self) -> AppSettings {
        let mut def = AppSettings::default();
        def.sanitize(&self.engine.default_download_dir);
        let _ = save_settings_file(&self.engine.state_dir, &def);
        let anon = def.anonymous_mode || def.privacy_mask_ip;
        let eff_proxy = crate::security::coerce_proxy_for_privacy(&def.effective_proxy_url(), anon);
        crate::search::indexers::set_search_proxy(&eff_proxy);
        crate::search::indexers::set_search_remote_dns(anon);
        crate::search::indexers::set_search_doh(def.doh_enabled);
        *self.engine.settings.write() = def.clone();
        self.engine.apply_runtime_limits();
        self.engine.reconcile_battery_pause();

        let queue = self.engine.snapshot_queue_entries();
        let previous = self.engine.session.write().take();
        if let Some(sess) = previous {
            self.engine.runtime.block_on(sess.stop());
        }
        if let Err(e) = self.engine.start_or_restart_session(queue) {
            self.engine.log("error", &format!("Engine restart after reset failed: {e}"));
        }
        def
    }

    pub fn add_batch(
        &self,
        raw_text: String,
        torrent_bytes_list: Vec<Vec<u8>>,
        category: String,
        start_paused: bool,
    ) -> ActionResult {
        self.engine
            .add_batch(raw_text, torrent_bytes_list, category, start_paused)
    }

    pub fn pause_job(&self, job_id: String) -> ActionResult {
        self.engine.pause_job(&job_id)
    }

    pub fn resume_job(&self, job_id: String) -> ActionResult {
        self.engine.resume_job(&job_id)
    }

    pub fn pause_all(&self) -> ActionResult {
        self.engine.pause_all()
    }

    pub fn resume_all(&self) -> ActionResult {
        self.engine.resume_all()
    }

    pub fn remove_job(&self, job_id: String, delete_files: bool) -> ActionResult {
        self.engine.remove_job(&job_id, delete_files)
    }

    pub fn clear_finished(&self) -> ActionResult {
        self.engine.clear_finished()
    }

    pub fn bulk_action(&self, sub_action: String, job_ids: Vec<String>, delete_files: bool) -> ActionResult {
        self.engine.bulk_action(&sub_action, job_ids, delete_files)
    }

    pub fn move_job(&self, job_id: String, direction: String) -> ActionResult {
        self.engine.move_job(&job_id, &direction)
    }

    pub fn force_start(&self, job_id: String) -> ActionResult {
        self.engine.force_start(&job_id)
    }

    pub fn recheck(&self, job_id: String) -> ActionResult {
        self.engine.recheck_job(&job_id)
    }

    pub fn force_reannounce(&self, job_id: String) -> ActionResult {
        self.engine.force_reannounce(&job_id)
    }

    pub fn toggle_super_seeding(&self, job_id: String) -> ActionResult {
        self.engine.toggle_super_seeding(&job_id)
    }

    pub fn set_seeding_for_hash(&self, info_hash: String, enable: bool) -> ActionResult {
        self.engine.set_seeding_for_hash(&info_hash, enable)
    }

    pub fn select_files(&self, job_id: String, indices: Vec<u32>) -> ActionResult {
        self.engine.select_files(&job_id, indices)
    }

    pub fn add_trackers(&self, job_id: String, trackers_raw: String) -> ActionResult {
        self.engine.add_trackers(&job_id, &trackers_raw)
    }

    pub fn get_job_details(&self, job_id: String) -> JobDetails {
        self.engine.get_job_details(&job_id)
    }

    pub fn scan_job_security(&self, job_id: String) -> SecurityScanResult {
        let details = self.engine.get_job_details(&job_id);
        let cfg = self.engine.settings.read().clone();
        let target = if details.files.len() == 1 && !details.files[0].full.is_empty() {
            PathBuf::from(&details.files[0].full)
        } else {
            PathBuf::from(&details.job_dir)
        };
        let mut roots = safe_download_roots(&cfg, &self.engine.default_download_dir, &self.engine.state_dir);
        // Also allow scanning user-published upload targets (strictly disjoint from state_dir).
        if !details.info_hash.is_empty() {
            let canon_state = std::fs::canonicalize(&self.engine.state_dir)
                .unwrap_or_else(|_| self.engine.state_dir.clone());
            let uploads = self.engine.uploads.read().clone();
            for up in uploads {
                if up.info_hash.eq_ignore_ascii_case(&details.info_hash) && !up.target_path.trim().is_empty() {
                    if let Ok(canon) = std::fs::canonicalize(&up.target_path) {
                        if canon != Path::new("/")
                            && canon != canon_state
                            && !canon_state.starts_with(&canon)
                            && !canon.starts_with(&canon_state)
                            && !roots.contains(&canon)
                        {
                            roots.push(canon);
                        }
                    }
                }
            }
        }
        if !is_path_within_roots(&target, &roots) {
            return SecurityScanResult {
                ok: false,
                error: Some("Transfer path is outside the allowed download directory.".to_string()),
                name: details.name,
                path: target.to_string_lossy().to_string(),
                files_scanned: 0,
                risk: "clean".to_string(),
                safe: false,
                findings: Vec::new(),
                sha512: String::new(),
                signature_short: String::new(),
            };
        }
        scan_path_security(&target, "", cfg.malware_magic_scan, cfg.security_protection_level == "strict")
    }

    pub fn zip_paths(&self, paths: Vec<String>, archive_name: String) -> ZipBundleResult {
        if paths.len() > 10_000 {
            return ZipBundleResult {
                ok: false,
                error: Some("Too many paths selected for zip (max 10,000).".to_string()),
                zip_path: String::new(),
                filename: String::new(),
                files_count: 0,
                size: 0,
            };
        }
        let cfg = self.engine.settings.read().clone();
        let roots = safe_download_roots(&cfg, &self.engine.default_download_dir, &self.engine.state_dir);
        let tmp_dir = self.engine.state_dir.join("tmp_zips");
        create_safe_zip(&paths, &roots, &tmp_dir, &archive_name, &cfg.zip_compression_level)
    }

    pub fn search_torrents(
        &self,
        query: String,
        source: String,
        sort_by: String,
        min_seeders: i32,
        page: u32,
        page_size: u32,
    ) -> SearchResponse {
        if let Err(err) = check_search_rate_limit() {
            return SearchResponse {
                ok: false,
                error: Some(err),
                results: Vec::new(),
                total: 0,
                page: 1,
                total_pages: 1,
                more_available: false,
            };
        }
        let query: String = query.chars().take(512).collect();
        let force_refresh = page == 0;
        let page = page.clamp(1, 10_000);
        let page_size = page_size.clamp(1, 100);
        let (custom, safe_search, custom_policy) = {
            let s = self.engine.settings.read();
            (
                s.custom_search_urls.clone(),
                s.safe_search,
                crate::security::SsrfPolicy {
                    allow_lan: s.allow_lan_indexers,
                    allow_loopback: s.allow_loopback_indexers,
                },
            )
        };
        let resp = self.engine.runtime.block_on(execute_search(
            &query,
            &source,
            &sort_by,
            min_seeders,
            page,
            page_size,
            &custom,
            safe_search,
            custom_policy,
            force_refresh,
        ));
        if !resp.ok {
            if let Some(ref e) = resp.error {
                self.engine.log("warn", &format!("Search ({source}) failed: {e}"));
            }
        }
        resp
    }

    pub fn search_custom_url(
        &self,
        url: String,
        query: String,
        name: String,
        save_source: bool,
    ) -> SearchResponse {
        let policy = {
            let s = self.engine.settings.read();
            crate::security::SsrfPolicy {
                allow_lan: s.allow_lan_indexers,
                allow_loopback: s.allow_loopback_indexers,
            }
        };
        let res = self
            .engine
            .runtime
            .block_on(crate::search::custom::fetch_custom_url_with_policy(&url, &query, policy));
        match res {
            Ok(items) => {
                if save_source {
                    let mut cfg = self.engine.settings.write();
                    if cfg.custom_search_urls.len() < 100
                        && !cfg.custom_search_urls.iter().any(|c| c.url == url)
                    {
                        let label = if name.trim().is_empty() {
                            url::Url::parse(&url)
                                .ok()
                                .and_then(|u| u.host_str().map(String::from))
                                .unwrap_or_else(|| "Custom".to_string())
                        } else {
                            name.trim().to_string()
                        };
                        cfg.custom_search_urls.push(CustomSearchSource {
                            id: uuid::Uuid::new_v4().simple().to_string()[..8].to_string(),
                            name: label,
                            url,
                        });
                        if !cfg.ephemeral_mode {
                            let _ = save_settings_file(&self.engine.state_dir, &cfg);
                        }
                    }
                }
                SearchResponse {
                    ok: true,
                    error: None,
                    total: u32::try_from(items.len()).unwrap_or(u32::MAX),
                    page: 1,
                    total_pages: 1,
                    more_available: false,
                    results: items,
                }
            }
            Err(e) => SearchResponse {
                ok: false,
                error: Some(e),
                results: vec![],
                total: 0,
                page: 1,
                total_pages: 1,
                more_available: false,
            },
        }
    }

    pub fn get_search_history(&self) -> Vec<SearchHistoryEntry> {
        self.engine.search_history.read().clone()
    }

    pub fn add_search_history(&self, query: String) {
        if self.engine.settings.read().ephemeral_mode {
            return;
        }
        let clean = query.trim().to_string();
        if clean.is_empty() {
            return;
        }
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
        let mut hist = self.engine.search_history.write();
        if hist.len() >= 5_000 {
            hist.truncate(4_999);
        }
        hist.retain(|h| !h.query.eq_ignore_ascii_case(&clean));
        hist.insert(0, SearchHistoryEntry { query: clean, ts: now });
        if hist.len() > 25 {
            hist.truncate(25);
        }
        let _ = save_json_vec(&self.engine.state_dir, "search_history.json", &*hist);
    }

    pub fn remove_search_history(&self, query: String) {
        let mut hist = self.engine.search_history.write();
        hist.retain(|h| !h.query.eq_ignore_ascii_case(query.trim()));
        if !self.engine.settings.read().ephemeral_mode {
            let _ = save_json_vec(&self.engine.state_dir, "search_history.json", &*hist);
        }
    }

    pub fn clear_search_history(&self) {
        self.engine.search_history.write().clear();
        let _ = save_json_vec::<SearchHistoryEntry>(&self.engine.state_dir, "search_history.json", &[]);
    }

    pub fn create_and_seed_torrent(
        &self,
        target_path: String,
        name: String,
        trackers: Vec<String>,
        comment: String,
        piece_length: u64,
        private: bool,
        web_seeds: Vec<String>,
    ) -> TorrentBuildResult {
        let out_dir = self.engine.state_dir.join("created_torrents");
        // A single-file torrent's name is its file name on disk, so renaming it would break seeding.
        let keep_file_name = name.trim().is_empty() || PathBuf::from(&target_path).is_file();
        let name_opt = if keep_file_name { None } else { Some(name.as_str()) };
        let listener = self.engine.listener.read().clone();

        let mut res = build_torrent_from_path(
            &PathBuf::from(&target_path),
            &out_dir,
            name_opt,
            &trackers,
            &comment,
            piece_length,
            private,
            &web_seeds,
            |done, total| {
                if let Some(ref cb) = listener {
                    cb.on_torrent_build_progress(done, total);
                }
            },
        );

        if res.ok {
            let bytes = match std::fs::read(&res.torrent_path) {
                Ok(b) => b,
                Err(e) => {
                    res.ok = false;
                    res.error = Some(format!("Failed reading generated .torrent: {e}"));
                    return res;
                }
            };
            if !res.info_hash.is_empty() {
                let hash_path = out_dir.join(format!("{}.torrent", res.info_hash.to_ascii_lowercase()));
                if hash_path != PathBuf::from(&res.torrent_path) {
                    if let Err(e) = std::fs::write(&hash_path, &bytes) {
                        res.ok = false;
                        res.error = Some(format!("Failed saving .torrent manifest: {e}"));
                        return res;
                    }
                }
            }
            let target_buf = PathBuf::from(&target_path);
            let seed_res = self.engine.add_seed_torrent(bytes, &target_buf, "Uploads".to_string());
            if !seed_res.ok {
                res.ok = false;
                res.error = Some(
                    seed_res
                        .error
                        .unwrap_or_else(|| "Torrent created, but seeding failed to start.".to_string()),
                );
                return res;
            }
            let job_id = self
                .engine
                .jobs
                .read()
                .iter()
                .find(|x| x.info_hash == res.info_hash)
                .map(|j| j.id.clone())
                .unwrap_or_default();
            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
            let up_id = format!("up_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]);
            {
                let mut ups = self.engine.uploads.write();
                if !res.info_hash.is_empty() {
                    ups.retain(|existing| !existing.info_hash.eq_ignore_ascii_case(&res.info_hash));
                }
                ups.insert(
                    0,
                    UploadRecord {
                        id: up_id.clone(),
                        name: res.name.clone(),
                        info_hash: res.info_hash.clone(),
                        magnet: res.magnet.clone(),
                        torrent_path: res.torrent_path.clone(),
                        target_path: target_path.clone(),
                        total_size: res.total_size,
                        piece_length: res.piece_length,
                        piece_count: res.piece_count,
                        file_count: res.file_count,
                        files: res.files.clone(),
                        trackers: res.trackers.clone(),
                        comment: res.comment.clone(),
                        private: res.private,
                        created_at: now,
                        job_id,
                    },
                );
                if ups.len() > MAX_UPLOADS_ENTRIES {
                    ups.truncate(MAX_UPLOADS_ENTRIES);
                }
                self.engine.save_uploads_if_persistent(&ups);
            }
            {
                let mut hist = self.engine.history.write();
                hist.retain(|existing| {
                    existing.status == "bookmarked"
                        || !(existing.id == up_id
                            || (!res.info_hash.is_empty()
                                && existing.info_hash.eq_ignore_ascii_case(&res.info_hash)))
                });
                hist.insert(
                    0,
                    HistoryItem {
                        id: up_id,
                        name: res.name.clone(),
                        category: "Uploads".to_string(),
                        status: "uploaded".to_string(),
                        total_bytes: res.total_size,
                        done_bytes: res.total_size,
                        info_hash: res.info_hash.clone(),
                        magnet: res.magnet.clone(),
                        job_dir: target_path,
                        added_at: now,
                        finished_at: now,
                        note: "Published".to_string(),
                    },
                );
                if hist.len() > MAX_HISTORY_ENTRIES {
                    hist.truncate(MAX_HISTORY_ENTRIES);
                }
                self.engine.save_history_if_persistent(&hist);
            }
        }

        res
    }

    pub fn list_uploads(&self) -> Vec<UploadRecord> {
        self.engine.uploads.read().clone()
    }

    pub fn remove_uploads(&self, ids: Vec<String>) -> ActionResult {
        let created_dir = self.engine.state_dir.join("created_torrents");
        let canon_created = std::fs::canonicalize(&created_dir).ok();
        let mut removed_paths = Vec::new();
        let mut ups = self.engine.uploads.write();
        let before = ups.len();
        ups.retain(|u| {
            if ids.contains(&u.id) {
                if !u.torrent_path.is_empty() {
                    removed_paths.push(PathBuf::from(&u.torrent_path));
                }
                if !u.info_hash.is_empty() {
                    removed_paths.push(created_dir.join(format!("{}.torrent", u.info_hash.to_ascii_lowercase())));
                }
                false
            } else {
                true
            }
        });
        let removed = before.saturating_sub(ups.len()) as u32;
        self.engine.save_uploads_if_persistent(&ups);
        let still_referenced: std::collections::HashSet<String> = ups
            .iter()
            .flat_map(|u| {
                vec![
                    u.torrent_path.clone(),
                    created_dir
                        .join(format!("{}.torrent", u.info_hash.to_ascii_lowercase()))
                        .to_string_lossy()
                        .to_string(),
                ]
            })
            .collect();
        drop(ups);

        let history_referenced: std::collections::HashSet<String> = self
            .engine
            .history
            .read()
            .iter()
            .filter(|h| {
                !h.info_hash.is_empty()
                    && !h.status.eq_ignore_ascii_case("bookmarked")
                    && !h.job_dir.is_empty()
                    && PathBuf::from(&h.job_dir).exists()
            })
            .map(|h| {
                created_dir
                    .join(format!("{}.torrent", h.info_hash.to_ascii_lowercase()))
                    .to_string_lossy()
                    .to_string()
            })
            .collect();

        if let Some(ref cdir) = canon_created {
            for p in removed_paths {
                let p_str = p.to_string_lossy().to_string();
                if still_referenced.contains(&p_str) || history_referenced.contains(&p_str) {
                    continue;
                }
                if let Ok(real) = std::fs::canonicalize(&p) {
                    if real.starts_with(cdir) && real.is_file() {
                        let _ = std::fs::remove_file(&real);
                    }
                }
            }
        }

        let mut res = ActionResult::success(format!("Removed {removed} published entry(s)"));
        res.count = removed;
        res
    }

    pub fn list_history(
        &self,
        query: String,
        category: String,
        status: String,
        sort: String,
    ) -> Vec<HistoryItem> {
        let q = query.trim().to_ascii_lowercase();
        let mut out: Vec<HistoryItem> = self
            .engine
            .history
            .read()
            .iter()
            .filter(|h| {
                (q.is_empty() || h.name.to_ascii_lowercase().contains(&q) || h.info_hash.contains(&q))
                    && (category == "all" || category.is_empty() || h.category == category)
                    && (status == "*"
                        || ((status == "all" || status.is_empty()) && h.status != "bookmarked")
                        || h.status == status)
            })
            .cloned()
            .collect();
        match sort.as_str() {
            "oldest" => out.sort_by_key(|h| h.finished_at),
            "name" => out.sort_by(|a, b| a.name.to_ascii_lowercase().cmp(&b.name.to_ascii_lowercase())),
            "largest" => out.sort_by(|a, b| b.total_bytes.cmp(&a.total_bytes)),
            _ => out.sort_by(|a, b| b.finished_at.cmp(&a.finished_at)),
        }
        out
    }

    pub fn toggle_bookmark(
        &self,
        name: String,
        magnet: String,
        info_hash: String,
        size_bytes: u64,
        category: String,
        source: String,
    ) -> ActionResult {
        let mut mag = magnet.trim().to_string();
        let mut ih = info_hash.trim().to_ascii_lowercase();
        if ih.is_empty() && !mag.is_empty() {
            if let Some(pos) = mag.to_ascii_lowercase().find("btih:") {
                let tail = &mag[pos + 5..];
                let end = tail.find('&').unwrap_or(tail.len());
                ih = tail[..end].trim().to_ascii_lowercase();
            }
        }
        if !ih.is_empty() && mag.is_empty() {
            mag = format!("magnet:?xt=urn:btih:{ih}");
        }
        if mag.is_empty() && ih.is_empty() {
            return ActionResult::fail("Missing magnet link or infohash.");
        }
        let clean_name: String = name
            .trim()
            .chars()
            .filter(|c| !c.is_control())
            .take(180)
            .collect();
        let display_name = if clean_name.is_empty() {
            "Bookmarked torrent".to_string()
        } else {
            clean_name
        };
        let cat = if category.trim().is_empty() {
            "Default".to_string()
        } else {
            category.trim().to_string()
        };
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs() as i64)
            .unwrap_or(0);
        let mag_low = mag.to_ascii_lowercase();
        let mut hist = self.engine.history.write();
        if let Some(pos) = hist.iter().position(|h| {
            h.status == "bookmarked"
                && ((!ih.is_empty() && h.info_hash.eq_ignore_ascii_case(&ih))
                    || (!mag_low.is_empty() && h.magnet.eq_ignore_ascii_case(&mag_low)))
        }) {
            hist.remove(pos);
            self.engine.save_history_if_persistent(&hist);
            let mut res = ActionResult::success("Removed from Bookmarks");
            res.count = 0;
            return res;
        }
        let id_suffix = if ih.len() >= 8 {
            ih[..8].to_string()
        } else {
            format!("{:x}", now)
        };
        hist.insert(
            0,
            HistoryItem {
                id: format!("bm_{id_suffix}_{}", now & 0xffff),
                name: display_name,
                category: cat,
                status: "bookmarked".to_string(),
                total_bytes: size_bytes,
                done_bytes: 0,
                info_hash: ih,
                magnet: mag,
                job_dir: String::new(),
                added_at: now,
                finished_at: now,
                note: source.trim().to_string(),
            },
        );
        if hist.len() > 500 {
            hist.truncate(500);
        }
        self.engine.save_history_if_persistent(&hist);
        let mut res = ActionResult::success("Saved to Bookmarks");
        res.count = 1;
        res
    }

    pub fn rename_history_entry(&self, entry_id: String, new_name: String) -> ActionResult {
        let cleaned: String = new_name
            .trim()
            .chars()
            .filter(|c| !c.is_control())
            .collect();
        if cleaned.is_empty() {
            return ActionResult::fail("Name cannot be empty.");
        }
        if cleaned == "." || cleaned == ".." {
            return ActionResult::fail("Invalid file name.");
        }
        if cleaned.chars().count() > 120 {
            return ActionResult::fail("Name must be 120 characters or fewer.");
        }
        if cleaned.contains('/') || cleaned.contains('\\') {
            return ActionResult::fail("Name cannot contain slashes.");
        }

        // Snapshot matching non-bookmark entry metadata before touching disk.
        let hist_snap = {
            let hist = self.engine.history.read();
            hist.iter()
                .find(|h| {
                    h.id == entry_id
                        || (h.status != "bookmarked"
                            && !h.info_hash.is_empty()
                            && h.info_hash.eq_ignore_ascii_case(&entry_id))
                })
                .cloned()
        };
        let is_bookmark = hist_snap
            .as_ref()
            .map(|h| h.status.eq_ignore_ascii_case("bookmarked"))
            .unwrap_or(false);

        let mut matched_hash = hist_snap
            .as_ref()
            .filter(|h| !is_bookmark && !h.info_hash.is_empty())
            .map(|h| h.info_hash.to_ascii_lowercase())
            .unwrap_or_default();

        if matched_hash.is_empty() {
            if let Some(jm) = self.engine.jobs.read().iter().find(|j| j.id == entry_id) {
                if !jm.info_hash.is_empty() {
                    matched_hash = jm.info_hash.to_ascii_lowercase();
                }
            }
        }

        // Rename actual file/folder on disk for non-bookmark entries when present.
        let mut renamed_src: Option<PathBuf> = None;
        let mut renamed_dst: Option<PathBuf> = None;
        let mut renamed_job_dir: Option<String> = None;
        if !is_bookmark {
            let dl_root = self.engine.settings.read().download_dir.clone();
            let dl_root_canon = std::fs::canonicalize(&dl_root).ok();
            let staging_root_canon = self
                .engine
                .state_dir
                .parent()
                .map(|p| p.join("upload_staging"))
                .and_then(|p| std::fs::canonicalize(p).ok());
            let protected_roots: Vec<PathBuf> = [dl_root_canon, staging_root_canon]
                .into_iter()
                .flatten()
                .collect();

            let old_name = hist_snap
                .as_ref()
                .map(|h| h.name.clone())
                .or_else(|| {
                    self.engine
                        .jobs
                        .read()
                        .iter()
                        .find(|j| j.id == entry_id || (!matched_hash.is_empty() && j.info_hash.eq_ignore_ascii_case(&matched_hash)))
                        .map(|j| j.name.clone())
                })
                .unwrap_or_default();

            let job_dir_str = hist_snap
                .as_ref()
                .map(|h| h.job_dir.clone())
                .filter(|s| !s.is_empty())
                .or_else(|| {
                    self.engine
                        .uploads
                        .read()
                        .iter()
                        .find(|u| !matched_hash.is_empty() && u.info_hash.eq_ignore_ascii_case(&matched_hash))
                        .map(|u| u.target_path.clone())
                        .filter(|s| !s.is_empty())
                })
                .or_else(|| {
                    self.engine
                        .jobs
                        .read()
                        .iter()
                        .find(|j| j.id == entry_id || (!matched_hash.is_empty() && j.info_hash.eq_ignore_ascii_case(&matched_hash)))
                        .map(|j| j.job_dir.clone())
                        .filter(|s| !s.is_empty())
                })
                .unwrap_or_default();

            let candidate = find_rename_target(&job_dir_str, &old_name, &protected_roots);
            if let Some((src, is_self_path)) = candidate {
                let Some(parent) = src.parent() else {
                    return ActionResult::fail("Cannot determine parent folder for rename.");
                };
                let dst = parent.join(&cleaned);
                if src != dst {
                    if dst.exists() || std::fs::symlink_metadata(&dst).is_ok() {
                        return ActionResult::fail("A file or folder with that name already exists.");
                    }
                    // Release any live torrent handle pointing at the old path before renaming on disk.
                    let live_ids: Vec<String> = self
                        .engine
                        .jobs
                        .read()
                        .iter()
                        .filter(|j| {
                            j.id == entry_id
                                || (!matched_hash.is_empty()
                                    && j.info_hash.eq_ignore_ascii_case(&matched_hash))
                        })
                        .map(|j| j.id.clone())
                        .collect();
                    for lid in live_ids {
                        let _ = self.engine.pause_job(&lid);
                    }
                    if let Err(e) = std::fs::rename(&src, &dst) {
                        return ActionResult::fail(format!("Could not rename file on disk: {e}"));
                    }
                    if is_self_path {
                        renamed_job_dir = Some(dst.to_string_lossy().to_string());
                    }
                    renamed_src = Some(src);
                    renamed_dst = Some(dst);
                }
            }
        }

        let mut updated = false;
        {
            let mut hist = self.engine.history.write();
            for h in hist.iter_mut() {
                if h.id == entry_id
                    || (!is_bookmark
                        && h.status != "bookmarked"
                        && !matched_hash.is_empty()
                        && h.info_hash.eq_ignore_ascii_case(&matched_hash))
                {
                    h.name = cleaned.clone();
                    if let Some(ref new_dir) = renamed_job_dir {
                        h.job_dir = new_dir.clone();
                    }
                    updated = true;
                }
            }
            if updated {
                self.engine.save_history_if_persistent(&hist);
            }
        }

        if !is_bookmark && !matched_hash.is_empty() {
            let mut ups_updated = false;
            let mut ups = self.engine.uploads.write();
            for u in ups.iter_mut() {
                if u.info_hash.eq_ignore_ascii_case(&matched_hash) {
                    u.name = cleaned.clone();
                    if let Some(ref new_dir) = renamed_job_dir {
                        u.target_path = new_dir.clone();
                    } else if let (Some(src), Some(dst)) = (&renamed_src, &renamed_dst) {
                        if Path::new(&u.target_path) == src.as_path() {
                            u.target_path = dst.to_string_lossy().to_string();
                        }
                    }
                    ups_updated = true;
                }
            }
            if ups_updated {
                self.engine.save_uploads_if_persistent(&ups);
            }
        }

        let mut job_updated = false;
        {
            let mut jobs = self.engine.jobs.write();
            for j in jobs.iter_mut() {
                if j.id == entry_id
                    || (!matched_hash.is_empty() && j.info_hash.eq_ignore_ascii_case(&matched_hash))
                {
                    j.name = cleaned.clone();
                    j.manual_name = true;
                    if let Some(ref new_dir) = renamed_job_dir {
                        j.job_dir = new_dir.clone();
                    }
                    job_updated = true;
                }
            }
        }
        if job_updated {
            self.engine.persist_queue();
        }
        if updated || job_updated {
            ActionResult::success(if renamed_dst.is_some() {
                "Renamed file on disk"
            } else {
                "Renamed"
            })
        } else {
            ActionResult::fail("Entry not found.")
        }
    }

    pub fn delete_history_items(&self, ids: Vec<String>) -> ActionResult {
        let mut hist = self.engine.history.write();
        let before = hist.len();
        let mut removed_hashes = Vec::new();
        hist.retain(|h| {
            if ids.contains(&h.id) {
                if !h.info_hash.is_empty() {
                    removed_hashes.push(h.info_hash.to_ascii_lowercase());
                }
                false
            } else {
                true
            }
        });
        let removed = before.saturating_sub(hist.len()) as u32;
        self.engine.save_history_if_persistent(&hist);
        drop(hist);
        prune_orphan_manifests(&self.engine, &removed_hashes);
        let mut res = ActionResult::success(format!("Deleted {removed} item(s)"));
        res.count = removed;
        res
    }

    pub fn delete_history_range(&self, hours: i64) -> ActionResult {
        if hours <= 0 {
            return self.clear_history();
        }
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
        let cutoff = now.saturating_sub(hours.saturating_mul(3600));
        let mut hist = self.engine.history.write();
        let before = hist.len();
        let mut removed_hashes = Vec::new();
        hist.retain(|h| {
            if h.finished_at < cutoff {
                true
            } else {
                if !h.info_hash.is_empty() {
                    removed_hashes.push(h.info_hash.to_ascii_lowercase());
                }
                false
            }
        });
        let removed = before.saturating_sub(hist.len()) as u32;
        self.engine.save_history_if_persistent(&hist);
        drop(hist);
        prune_orphan_manifests(&self.engine, &removed_hashes);
        let mut res = ActionResult::success(format!("Cleared {removed} recent item(s)"));
        res.count = removed;
        res
    }

    pub fn clear_history(&self) -> ActionResult {
        let mut hist = self.engine.history.write();
        let removed_hashes: Vec<String> = hist
            .iter()
            .filter(|h| !h.info_hash.is_empty())
            .map(|h| h.info_hash.to_ascii_lowercase())
            .collect();
        let n = hist.len() as u32;
        hist.clear();
        self.engine.save_history_if_persistent(&[]);
        drop(hist);
        prune_orphan_manifests(&self.engine, &removed_hashes);
        let mut res = ActionResult::success("Library cleared");
        res.count = n;
        res
    }

    pub fn poll_rss_now(&self) -> ActionResult {
        let feeds = self.engine.settings.read().rss_feeds.clone();
        let count = self.engine.runtime.block_on(crate::engine::monitor::poll_rss_list(&self.engine, feeds));
        let mut res = ActionResult::success(format!("Polled RSS feeds — queued {count} item(s)"));
        res.count = count;
        res
    }

    pub fn get_logs(&self) -> Vec<String> {
        let logs = self.engine.logs.read();
        let skip = logs.len().saturating_sub(100);
        logs.iter().skip(skip).cloned().collect()
    }

    pub fn export_settings_json(&self) -> String {
        let cfg = self.engine.settings.read().clone();
        serde_json::to_string_pretty(&cfg).unwrap_or_else(|_| "{}".to_string())
    }

    pub fn import_settings_json(&self, raw: String) -> ActionResult {
        match serde_json::from_str::<AppSettings>(&raw) {
            Ok(s) => self.update_settings(s, true),
            Err(e) => ActionResult::fail(format!("Invalid settings JSON: {e}")),
        }
    }

    pub fn export_e2ee_backup(&self, passphrase: String) -> TextResult {
        let settings = self.engine.settings.read().clone();
        let history = self.engine.history.read().clone();
        let uploads = self.engine.uploads.read().clone();
        let payload = match build_e2ee_bundle_json(&settings, &history, &uploads) {
            Ok(p) => p,
            Err(e) => {
                return TextResult {
                    ok: false,
                    text: String::new(),
                    error: Some(e),
                };
            }
        };
        match encrypt_e2ee_vault(&payload, &passphrase) {
            Ok(vault) => TextResult {
                ok: true,
                text: vault,
                error: None,
            },
            Err(e) => TextResult {
                ok: false,
                text: String::new(),
                error: Some(e),
            },
        }
    }

    pub fn import_e2ee_backup(&self, vault_json: String, passphrase: String) -> ActionResult {
        let pt = match decrypt_e2ee_vault(&vault_json, &passphrase) {
            Ok(pt) => pt,
            Err(e) => return ActionResult::fail(e),
        };
        match parse_decrypted_vault_payload(&pt) {
            Ok(DecryptedVaultPayload::Bundle {
                settings,
                history,
                uploads,
            }) => {
                let settings_res = self.update_settings(settings, true);
                if !settings_res.ok {
                    return settings_res;
                }
                if let Some(items) = history {
                    if let Err(e) = save_json_vec(&self.engine.state_dir, "history.json", &items) {
                        return ActionResult::fail(format!("Failed saving restored history: {e}"));
                    }
                    *self.engine.history.write() = items;
                }
                if let Some(items) = uploads {
                    if let Err(e) = save_json_vec(&self.engine.state_dir, "uploads.json", &items) {
                        return ActionResult::fail(format!("Failed saving restored uploads: {e}"));
                    }
                    *self.engine.uploads.write() = items;
                }
                ActionResult::success("Encrypted backup restored")
            }
            Ok(DecryptedVaultPayload::LegacySettings(raw)) => self.import_settings_json(raw),
            Err(e) => ActionResult::fail(e),
        }
    }

    pub fn delete_all_user_data(&self) -> ActionResult {
        self.engine.history.write().clear();
        self.engine.search_history.write().clear();
        self.engine.uploads.write().clear();
        let _ = save_json_vec::<HistoryItem>(&self.engine.state_dir, "history.json", &[]);
        let _ = save_json_vec::<SearchHistoryEntry>(&self.engine.state_dir, "search_history.json", &[]);
        let _ = save_json_vec::<UploadRecord>(&self.engine.state_dir, "uploads.json", &[]);
        let _ = std::fs::remove_dir_all(self.engine.state_dir.join("tmp_zips"));
        let _ = std::fs::remove_dir_all(self.engine.state_dir.join("created_torrents"));
        ActionResult::success("All Kyoko data deleted")
    }

    pub fn panic_wipe(&self) -> ActionResult {
        let previous = self.engine.session.write().take();
        if let Some(sess) = previous {
            self.engine.runtime.block_on(sess.stop());
        }
        self.engine.jobs.write().clear();
        let _ = self.delete_all_user_data();
        let _ = save_json_vec::<crate::config::PersistedQueueEntry>(
            &self.engine.state_dir,
            "queue.json",
            &[],
        );
        let _ = std::fs::remove_dir_all(self.engine.state_dir.join("fastresume"));
        self.engine.logs.write().clear();
        self.engine.dl_sparkline.write().clear();
        self.engine.ul_sparkline.write().clear();
        self.engine.peak_dl.store(0, Ordering::Relaxed);
        self.engine.daily_data_used.store(0, Ordering::Relaxed);
        self.engine.last_total_transferred.store(0, Ordering::Relaxed);
        let _ = std::fs::remove_file(self.engine.state_dir.join("engine.log"));
        // Re-encrypt persisted settings under the rotated master key after panic wipe.
        let cfg = self.engine.settings.read().clone();
        let _ = save_settings_file(&self.engine.state_dir, &cfg);
        ActionResult::success("Local traces wiped")
    }

    pub fn generate_qr(&self, text: String) -> QrMatrix {
        generate_qr_matrix(&text).unwrap_or(QrMatrix {
            size: 0,
            modules: vec![],
        })
    }

    pub fn shutdown(&self) {
        self.engine.shutdown_flag.store(true, Ordering::Relaxed);
        self.engine.persist_queue();
        let previous = self.engine.session.write().take();
        if let Some(sess) = previous {
            self.engine.runtime.block_on(sess.stop());
        }
    }
}

fn prune_orphan_manifests(engine: &KyokoEngine, candidate_hashes: &[String]) {
    if candidate_hashes.is_empty() {
        return;
    }
    let created_dir = engine.state_dir.join("created_torrents");
    let Some(cdir) = std::fs::canonicalize(&created_dir).ok() else {
        return;
    };
    let keep_uploads: std::collections::HashSet<String> = engine
        .uploads
        .read()
        .iter()
        .filter(|u| !u.info_hash.is_empty())
        .map(|u| u.info_hash.to_ascii_lowercase())
        .collect();
    let keep_history: std::collections::HashSet<String> = engine
        .history
        .read()
        .iter()
        .filter(|h| !h.info_hash.is_empty() && !h.status.eq_ignore_ascii_case("bookmarked"))
        .map(|h| h.info_hash.to_ascii_lowercase())
        .collect();
    for ih in candidate_hashes {
        if ih.is_empty() || keep_uploads.contains(ih) || keep_history.contains(ih) {
            continue;
        }
        let p = created_dir.join(format!("{ih}.torrent"));
        if let Ok(real) = std::fs::canonicalize(&p) {
            if real.starts_with(&cdir) && real.is_file() {
                let _ = std::fs::remove_file(&real);
            }
        }
    }
}

fn find_rename_target(
    job_dir_str: &str,
    old_name: &str,
    protected_roots: &[PathBuf],
) -> Option<(PathBuf, bool)> {
    if job_dir_str.is_empty() || job_dir_str.contains('\0') {
        return None;
    }
    let dir = PathBuf::from(job_dir_str);
    let dir_meta = std::fs::symlink_metadata(&dir).ok()?;
    if dir_meta.file_type().is_symlink() {
        return None;
    }
    let dir_canon = std::fs::canonicalize(&dir).ok()?;
    let is_protected = |p: &Path| {
        let Ok(c) = std::fs::canonicalize(p) else {
            return true;
        };
        protected_roots.iter().any(|r| r == &c)
    };

    // Single-file torrent whose job_dir points directly to the file.
    if dir_meta.is_file() {
        if !is_protected(&dir) {
            return Some((dir, true));
        }
        return None;
    }

    // Standard case: job_dir/<old_name> exists inside job_dir.
    if !old_name.is_empty()
        && old_name != "."
        && old_name != ".."
        && !old_name.contains('/')
        && !old_name.contains('\\')
    {
        let child = dir.join(old_name);
        if let Ok(cm) = std::fs::symlink_metadata(&child) {
            if !cm.file_type().is_symlink() {
                if let Ok(child_canon) = std::fs::canonicalize(&child) {
                    if child_canon.starts_with(&dir_canon) && !is_protected(&child) {
                        return Some((child, false));
                    }
                }
            }
        }
        // Multi-file torrent whose job_dir itself is named <old_name>.
        if dir.file_name().and_then(|n| n.to_str()) == Some(old_name) && !is_protected(&dir) {
            return Some((dir, true));
        }
    }
    None
}
