use crate::config::{
    count_history_and_bookmarks, save_json_vec, save_settings_file, AppSettings,
    CustomSearchSource, HistoryItem, SearchHistoryEntry, UploadRecord, MAX_BOOKMARKS_ENTRIES,
    MAX_HISTORY_ENTRIES, MAX_UPLOADS_ENTRIES,
};
use crate::engine::stats::build_engine_stats;
use crate::engine::{
    ActionResult, EngineSnapshot, EngineStatsInfo, HistoryPage, JobDetails, KyokoEngine,
    KyokoEventListener, UploadPage,
};
use crate::search::query::execute_search;
use crate::search::SearchResponse;
use crate::security::{
    build_e2ee_bundle_json, create_safe_zip, decrypt_e2ee_vault, encrypt_e2ee_vault,
    parse_decrypted_vault_payload, DecryptedVaultPayload, SecurityScanResult, ZipBundleResult,
};
use crate::torrent::{build_torrent_from_path, TorrentBuildResult};
use crate::uniffi_helpers::{check_search_rate_limit, is_path_within_roots, safe_download_roots};
use crate::util::{generate_qr_matrix, QrMatrix};
use std::path::{Path, PathBuf};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{SystemTime, UNIX_EPOCH};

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
            || prev.enable_utp != next.enable_utp
            || prev.max_peers != next.max_peers
            || prev.connect_timeout != next.connect_timeout
            || prev.disable_dht_anon != next.disable_dht_anon
            || prev.disable_lpd_pex_anon != next.disable_lpd_pex_anon
            || prev.download_dir != next.download_dir;

        let search_net_changed = prev.anonymous_mode != next.anonymous_mode
            || prev.privacy_mask_ip != next.privacy_mask_ip
            || prev.proxy_url != next.proxy_url
            || prev.tor_socks5_proxy != next.tor_socks5_proxy
            || prev.doh_enabled != next.doh_enabled
            || prev.allow_lan_indexers != next.allow_lan_indexers
            || prev.allow_loopback_indexers != next.allow_loopback_indexers
            || prev.safe_search != next.safe_search;

        let anon = next.anonymous_mode || next.privacy_mask_ip;
        let eff_proxy = crate::security::coerce_proxy_for_privacy(&next.effective_proxy_url(), anon);
        crate::search::indexers::set_search_proxy(&eff_proxy);
        crate::search::indexers::set_search_remote_dns(anon);
        crate::search::indexers::set_search_doh(next.doh_enabled);
        if search_net_changed {
            crate::search::indexers::clear_host_health();
            crate::search::invalidate_search_cache();
        }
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
        crate::search::indexers::clear_host_health();
        crate::search::invalidate_search_cache();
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
                risk_score: 0,
                safe: false,
                protection_level: cfg.security_protection_level.clone(),
                summary: "Transfer path is outside the allowed download directory.".to_string(),
                engines_used: vec!["Deep Scan".to_string()],
                checks_run: Vec::new(),
                duration_ms: 0,
                truncated: false,
                total_findings: 0,
                findings: Vec::new(),
                sha256: String::new(),
                sha512: String::new(),
                signature_short: String::new(),
            };
        }
        let (mut res, candidate_digests) = crate::security::scan_path_security_full(
            &target,
            &cfg.blocked_extensions,
            cfg.malware_magic_scan,
            cfg.deep_content_scan,
            &cfg.security_protection_level,
            true,
        );
        // Advanced opt-in hash-only lookup across priority candidate files (off by default, disabled in anonymous/kill-switch mode).
        if res.ok
            && cfg.online_hash_reputation
            && !cfg.anonymous_mode
            && !cfg.privacy_kill_switch
            && !candidate_digests.is_empty()
        {
            let vt_key = cfg.virustotal_api_key.trim().to_string();
            let mb_key = cfg.malwarebazaar_api_key.trim().to_string();
            let proxy_url = cfg.effective_proxy_url();
            let (rep_engines, rep_hits) = self.engine.runtime.block_on(async move {
                lookup_hashes_reputation_async(&candidate_digests, &vt_key, &mb_key, &proxy_url).await
            });
            merge_reputation_into_result(&mut res, rep_engines, rep_hits);
        }
        if res.ok && res.risk == "high" {
            let reason = res
                .findings
                .first()
                .map(|f| f.reason.clone())
                .unwrap_or_else(|| "High-risk threat detected by manual scan".to_string());
            let flagged_files: Vec<String> = res
                .findings
                .iter()
                .map(|f| f.file.clone())
                .filter(|s| !s.is_empty())
                .collect();
            let rq_opt = self
                .engine
                .jobs
                .read()
                .iter()
                .find(|j| j.id == job_id)
                .and_then(|j| j.rqbit_id);
            if let (Some(sess), Some(rq_id)) = (self.engine.session.read().clone(), rq_opt) {
                if let Some(h) = sess.get(rq_id.into()) {
                    let _ = self.engine.runtime.block_on(sess.pause(&h));
                }
            }
            let q_dir = if cfg.malware_guard {
                crate::security::deep_inspect::quarantine_path(
                    &target,
                    &self.engine.state_dir,
                    &flagged_files,
                    &reason,
                )
            } else {
                None
            };
            if let Some(jm) = self.engine.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.malware_detected = true;
                jm.malware_reason = reason.clone();
                jm.user_paused = true;
                jm.last_note = if q_dir.is_some() {
                    format!("Malware quarantined: {reason}")
                } else {
                    format!("Malware detected: {reason}")
                };
            }
            self.engine.persist_queue();
            self.engine
                .log("err", &format!("Manual scan flagged transfer: {reason}"));
        }
        res
    }

    pub fn verify_threat_api_key(&self, provider: String, api_key: String) -> ActionResult {
        let cfg = self.engine.settings.read().clone();
        let proxy_url = cfg.effective_proxy_url();
        let fail_closed = (cfg.privacy_kill_switch || cfg.anonymous_mode || cfg.privacy_mask_ip)
            && proxy_url.trim().is_empty();
        if fail_closed {
            return ActionResult::fail(
                "Proxy/Tor or Kill Switch requires a configured proxy before verifying external threat API keys.",
            );
        }
        self.engine.runtime.block_on(async move {
            verify_threat_api_key_async(&provider, &api_key, &proxy_url).await
        })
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
            let seed_res = self.engine.add_seed_torrent_with_path(
                bytes,
                &target_buf,
                "Uploads".to_string(),
                Some(&res.torrent_path),
                Some(&res.name),
            );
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
                if ups.len() >= MAX_UPLOADS_ENTRIES {
                    res.ok = false;
                    res.error = Some(
                        "Published limit reached (100,000). Delete older items to add more."
                            .to_string(),
                    );
                    return res;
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
                let (non_bm_count, _) = count_history_and_bookmarks(&hist);
                if non_bm_count >= MAX_HISTORY_ENTRIES {
                    self.engine.log(
                        "warn",
                        "History limit reached (100,000). Delete older items to add more.",
                    );
                } else {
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
                            disk_name: res.name.clone(),
                        },
                    );
                    self.engine.save_history_if_persistent(&hist);
                }
            }
        }

        res
    }

    pub fn list_uploads(&self) -> Vec<UploadRecord> {
        self.engine.uploads.read().clone()
    }

    pub fn list_uploads_page(&self, query: String, offset: u32, limit: u32) -> UploadPage {
        let pq = crate::search::fuzzy::PreparedQuery::new(&query);
        let has_q = !pq.is_empty();
        let lim = (limit as usize).clamp(1, 100);
        let guard = self.engine.uploads.read();
        let mut matched: Vec<(i32, usize)> = Vec::new();
        for (idx, u) in guard.iter().enumerate() {
            if !has_q {
                matched.push((0, idx));
            } else {
                let sc = pq.score(&[&u.name, &u.info_hash, &u.target_path]);
                if sc > 0 {
                    matched.push((sc, idx));
                }
            }
        }
        if has_q {
            matched.sort_by(|a, b| b.0.cmp(&a.0).then_with(|| a.1.cmp(&b.1)));
        }
        let total = matched.len();
        let off = (offset as usize).min(total);
        let end = (off + lim).min(total);
        let items: Vec<UploadRecord> = matched[off..end]
            .iter()
            .map(|&(_, idx)| guard[idx].clone())
            .collect();
        UploadPage {
            items,
            total: total as u32,
            offset: off as u32,
            has_more: end < total,
        }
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
        let pq = crate::search::fuzzy::PreparedQuery::new(&query);
        let has_q = !pq.is_empty();
        let guard = self.engine.history.read();
        let mut matched: Vec<(i32, usize)> = Vec::new();
        for (idx, h) in guard.iter().enumerate() {
            let cat_ok = category == "all" || category.is_empty() || h.category.eq_ignore_ascii_case(&category);
            let st_ok = status == "*"
                || ((status == "all" || status.is_empty()) && h.status != "bookmarked")
                || h.status == status;
            if !cat_ok || !st_ok {
                continue;
            }
            if !has_q {
                matched.push((0, idx));
            } else {
                let sc = pq.score(&[&h.name, &h.info_hash, &h.category]);
                if sc > 0 {
                    matched.push((sc, idx));
                }
            }
        }
        let cmp = |a: &(i32, usize), b: &(i32, usize)| -> std::cmp::Ordering {
            b.0.cmp(&a.0)
                .then_with(|| match sort.as_str() {
                    "oldest" => guard[a.1]
                        .finished_at
                        .cmp(&guard[b.1].finished_at)
                        .then_with(|| guard[a.1].added_at.cmp(&guard[b.1].added_at)),
                    "name" => cmp_ascii_ignore_case(&guard[a.1].name, &guard[b.1].name)
                        .then_with(|| guard[b.1].finished_at.cmp(&guard[a.1].finished_at)),
                    "largest" => guard[b.1]
                        .total_bytes
                        .cmp(&guard[a.1].total_bytes)
                        .then_with(|| guard[b.1].finished_at.cmp(&guard[a.1].finished_at)),
                    _ => guard[b.1]
                        .finished_at
                        .cmp(&guard[a.1].finished_at)
                        .then_with(|| guard[b.1].added_at.cmp(&guard[a.1].added_at)),
                })
                .then_with(|| a.1.cmp(&b.1))
        };
        matched.sort_unstable_by(cmp);
        matched.into_iter().map(|(_, idx)| guard[idx].clone()).collect()
    }

    pub fn list_history_page(
        &self,
        query: String,
        category: String,
        status: String,
        sort: String,
        offset: u32,
        limit: u32,
    ) -> HistoryPage {
        let pq = crate::search::fuzzy::PreparedQuery::new(&query);
        let has_q = !pq.is_empty();
        let lim = (limit as usize).clamp(1, 100);
        let guard = self.engine.history.read();
        let (non_bm_count, bm_count) = count_history_and_bookmarks(&guard);
        let mut matched: Vec<(i32, usize)> = Vec::new();
        for (idx, h) in guard.iter().enumerate() {
            let cat_ok = category == "all" || category.is_empty() || h.category.eq_ignore_ascii_case(&category);
            let st_ok = status == "*"
                || ((status == "all" || status.is_empty()) && h.status != "bookmarked")
                || h.status == status;
            if !cat_ok || !st_ok {
                continue;
            }
            if !has_q {
                matched.push((0, idx));
            } else {
                let sc = pq.score(&[&h.name, &h.info_hash, &h.category]);
                if sc > 0 {
                    matched.push((sc, idx));
                }
            }
        }
        let cmp = |a: &(i32, usize), b: &(i32, usize)| -> std::cmp::Ordering {
            b.0.cmp(&a.0)
                .then_with(|| match sort.as_str() {
                    "oldest" => guard[a.1]
                        .finished_at
                        .cmp(&guard[b.1].finished_at)
                        .then_with(|| guard[a.1].added_at.cmp(&guard[b.1].added_at)),
                    "name" => cmp_ascii_ignore_case(&guard[a.1].name, &guard[b.1].name)
                        .then_with(|| guard[b.1].finished_at.cmp(&guard[a.1].finished_at)),
                    "largest" => guard[b.1]
                        .total_bytes
                        .cmp(&guard[a.1].total_bytes)
                        .then_with(|| guard[b.1].finished_at.cmp(&guard[a.1].finished_at)),
                    _ => guard[b.1]
                        .finished_at
                        .cmp(&guard[a.1].finished_at)
                        .then_with(|| guard[b.1].added_at.cmp(&guard[a.1].added_at)),
                })
                .then_with(|| a.1.cmp(&b.1))
        };
        let total = matched.len();
        let off = (offset as usize).min(total);
        let end = (off + lim).min(total);
        if off < end {
            if end < total {
                matched.select_nth_unstable_by(end, &cmp);
            }
            if off > 0 {
                matched[..end].select_nth_unstable_by(off, &cmp);
            }
            matched[off..end].sort_unstable_by(&cmp);
        }
        let items: Vec<HistoryItem> = matched[off..end]
            .iter()
            .map(|&(_, idx)| guard[idx].clone())
            .collect();

        // Only collect bookmark status for the hashes actually present on this small page.
        let page_hashes: std::collections::HashSet<String> = items
            .iter()
            .filter(|h| !h.info_hash.is_empty())
            .map(|h| h.info_hash.to_ascii_lowercase())
            .collect();
        let mut bm_hits: std::collections::HashSet<String> = std::collections::HashSet::new();
        if !page_hashes.is_empty() {
            for h in guard.iter() {
                if h.status == "bookmarked" && !h.info_hash.is_empty() {
                    let low = h.info_hash.to_ascii_lowercase();
                    if page_hashes.contains(&low) {
                        bm_hits.insert(low);
                    }
                }
            }
        }

        HistoryPage {
            items,
            total: total as u32,
            offset: off as u32,
            has_more: end < total,
            history_count: non_bm_count as u32,
            bookmark_count: bm_count as u32,
            bookmarked_hashes: bm_hits.into_iter().collect(),
        }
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
        let (_, bm_count) = count_history_and_bookmarks(&hist);
        if bm_count >= MAX_BOOKMARKS_ENTRIES {
            return ActionResult::fail(
                "Bookmarks limit reached (100,000). Delete older bookmarks to add more.",
            );
        }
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
                disk_name: String::new(),
            },
        );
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
        if cleaned.chars().count() > 120 {
            return ActionResult::fail("Name must be 120 characters or fewer.");
        }
        if cleaned.contains('/') || cleaned.contains('\\') {
            return ActionResult::fail("Name cannot contain slashes.");
        }
        let mut matched_hash = self
            .engine
            .jobs
            .read()
            .iter()
            .find(|j| j.id == entry_id && !j.info_hash.is_empty())
            .map(|j| j.info_hash.clone())
            .unwrap_or_default();
        let mut is_bookmark_match = false;
        let mut updated = false;
        {
            let mut hist = self.engine.history.write();
            for h in hist.iter_mut() {
                if h.id == entry_id
                    || (h.status != "bookmarked"
                        && !h.info_hash.is_empty()
                        && (h.info_hash.eq_ignore_ascii_case(&entry_id)
                            || (!matched_hash.is_empty()
                                && h.info_hash.eq_ignore_ascii_case(&matched_hash))))
                {
                    if h.status.eq_ignore_ascii_case("bookmarked") {
                        is_bookmark_match = true;
                    } else {
                        if h.disk_name.is_empty() {
                            h.disk_name = h.name.clone();
                        }
                        if !h.info_hash.is_empty() {
                            matched_hash = h.info_hash.clone();
                        }
                    }
                    h.name = cleaned.clone();
                    updated = true;
                }
            }
            if updated {
                self.engine.save_history_if_persistent(&hist);
            }
        }
        if !is_bookmark_match && !matched_hash.is_empty() {
            let mut ups_updated = false;
            let mut ups = self.engine.uploads.write();
            for u in ups.iter_mut() {
                if u.info_hash.eq_ignore_ascii_case(&matched_hash) {
                    u.name = cleaned.clone();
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
                    || (!is_bookmark_match
                        && !matched_hash.is_empty()
                        && j.info_hash.eq_ignore_ascii_case(&matched_hash))
                {
                    if j.disk_name.is_empty() && !j.manual_name {
                        j.disk_name = j.name.clone();
                    }
                    j.name = cleaned.clone();
                    j.manual_name = true;
                    job_updated = true;
                }
            }
        }
        if job_updated {
            self.engine.persist_queue();
        }
        if updated || job_updated {
            ActionResult::success("Renamed")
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
        let mut res = ActionResult::success(format!("Polled RSS feeds. Queued {count} item(s)."));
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
        let payload = {
            let settings = self.engine.settings.read();
            let history = self.engine.history.read();
            let uploads = self.engine.uploads.read();
            match build_e2ee_bundle_json(&settings, &history, &uploads) {
                Ok(p) => p,
                Err(e) => {
                    return TextResult {
                        ok: false,
                        text: String::new(),
                        error: Some(e),
                    };
                }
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
                    let (non_bm_count, bm_count) = count_history_and_bookmarks(&items);
                    if non_bm_count > MAX_HISTORY_ENTRIES {
                        return ActionResult::fail(
                            "Backup exceeds the 100,000 history limit. Delete older items first.",
                        );
                    }
                    if bm_count > MAX_BOOKMARKS_ENTRIES {
                        return ActionResult::fail(
                            "Backup exceeds the 100,000 bookmarks limit. Delete older bookmarks first.",
                        );
                    }
                    if let Err(e) = save_json_vec(&self.engine.state_dir, "history.json", &items) {
                        return ActionResult::fail(format!("Failed saving restored history: {e}"));
                    }
                    *self.engine.history.write() = items;
                }
                if let Some(items) = uploads {
                    if items.len() > MAX_UPLOADS_ENTRIES {
                        return ActionResult::fail(
                            "Backup exceeds the 100,000 published limit. Delete older items first.",
                        );
                    }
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

pub(crate) fn merge_reputation_into_result(
    res: &mut SecurityScanResult,
    rep_engines: Vec<String>,
    rep_hits: Vec<crate::security::SecurityFinding>,
) {
    let mut seen_eng: std::collections::HashSet<String> = res.engines_used.iter().cloned().collect();
    let had_engines = !rep_engines.is_empty();
    for eng in rep_engines {
        if seen_eng.insert(eng.clone()) {
            res.engines_used.push(eng);
        }
    }
    if had_engines && !res.checks_run.iter().any(|c| c == "Online hash lookup") {
        res.checks_run.push("Online hash lookup".to_string());
    }
    let mut risk_rank = match res.risk.as_str() {
        "high" => 3,
        "medium" => 2,
        "low" => 1,
        _ => 0,
    };
    for hit in rep_hits {
        let r = match hit.severity.as_str() {
            "high" => 3,
            "medium" => 2,
            "low" => 1,
            _ => 0,
        };
        if r > risk_rank {
            risk_rank = r;
            res.risk = hit.severity.clone();
        }
        res.total_findings = res.total_findings.saturating_add(1);
        if res.findings.len() < 200 {
            res.findings.push(hit);
        }
    }
    res.safe = risk_rank == 0;
    let pairs: Vec<(&str, &str)> = res
        .findings
        .iter()
        .map(|f| (f.severity.as_str(), f.category.as_str()))
        .collect();
    res.risk_score = crate::security::deep_inspect::compute_risk_score(&pairs);
    res.summary = crate::security::deep_inspect::build_summary_text(
        &res.risk,
        &res.protection_level,
        res.total_findings as usize,
        res.files_scanned as usize,
        res.truncated,
    );
}

pub(crate) async fn lookup_hashes_reputation_async(
    digests: &[(String, String)],
    vt_key: &str,
    mb_key: &str,
    proxy_url: &str,
) -> (Vec<String>, Vec<crate::security::SecurityFinding>) {
    let mut all_engines = Vec::new();
    let mut seen_engines = std::collections::HashSet::new();
    let mut all_hits = Vec::new();
    for (cand_name, dig) in digests.iter().take(16) {
        let (engs, hits) = lookup_hash_reputation_async(dig, vt_key, mb_key, proxy_url).await;
        for e in engs {
            if seen_engines.insert(e.clone()) {
                all_engines.push(e);
            }
        }
        for mut h in hits {
            if digests.len() > 1 && !cand_name.is_empty() && matches!(h.severity.as_str(), "high" | "medium") {
                h.file = cand_name.clone();
            }
            all_hits.push(h);
        }
    }
    (all_engines, all_hits)
}

async fn verify_threat_api_key_async(
    provider: &str,
    api_key: &str,
    proxy_url: &str,
) -> ActionResult {
    const PROBE_SHA256: &str = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855";
    let prov = provider.trim().to_ascii_lowercase();
    let key = api_key.trim();
    if key.is_empty() {
        return ActionResult::success("Key cleared");
    }
    if key.len() > 256 || key.bytes().any(|b| !(33..=126).contains(&b)) {
        return ActionResult::fail("Invalid API key format (no spaces or control characters).");
    }
    let mut builder = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(10))
        .user_agent("KYOKO-Security/1.4");
    if !proxy_url.trim().is_empty() {
        let Ok(px) = reqwest::Proxy::all(proxy_url.trim()) else {
            return ActionResult::fail("Invalid configured proxy URL — verification blocked.");
        };
        builder = builder.proxy(px);
    }
    let Ok(client) = builder.build() else {
        return ActionResult::fail("Failed to initialize HTTP client for verification.");
    };

    if matches!(prov.as_str(), "virustotal" | "virustotal_api_key" | "vt") {
        if key.len() < 32 {
            return ActionResult::fail("VirusTotal API key format looks invalid (expected 64-char hex key).");
        }
        match client
            .get(format!("https://www.virustotal.com/api/v3/files/{PROBE_SHA256}"))
            .header("x-apikey", key)
            .header("Accept", "application/json")
            .send()
            .await
        {
            Ok(resp) => match resp.status().as_u16() {
                200 | 404 => ActionResult::success("VirusTotal API key verified"),
                429 => ActionResult::success("VirusTotal API key verified (rate-limited)"),
                401 | 403 => ActionResult::fail("Invalid VirusTotal API key — rejected by VirusTotal."),
                code => ActionResult::fail(format!("VirusTotal verification failed (HTTP {code}).")),
            },
            Err(_) => ActionResult::fail("Could not reach VirusTotal to verify the key."),
        }
    } else if matches!(prov.as_str(), "malwarebazaar" | "malwarebazaar_api_key" | "mb") {
        if key.len() < 16 {
            return ActionResult::fail("MalwareBazaar Auth-Key format looks invalid.");
        }
        match client
            .post("https://mb-api.abuse.ch/api/v1/")
            .header("Auth-Key", key)
            .header("Content-Type", "application/x-www-form-urlencoded")
            .header("Accept", "application/json")
            .body(format!("query=get_info&hash={PROBE_SHA256}"))
            .send()
            .await
        {
            Ok(resp) => {
                let status_code = resp.status().as_u16();
                if status_code == 401 || status_code == 403 {
                    return ActionResult::fail("Invalid MalwareBazaar Auth-Key — rejected by abuse.ch.");
                }
                let qst = resp
                    .json::<serde_json::Value>()
                    .await
                    .ok()
                    .and_then(|v| v.get("query_status").and_then(|s| s.as_str()).map(|s| s.to_ascii_lowercase()))
                    .unwrap_or_default();
                match qst.as_str() {
                    "ok" | "hash_not_found" | "no_results" => ActionResult::success("MalwareBazaar Auth-Key verified"),
                    "unknown_auth_key" | "invalid_auth_key" | "no_auth_key" | "user_blacklisted" => {
                        ActionResult::fail("Invalid MalwareBazaar Auth-Key — rejected by abuse.ch.")
                    }
                    _ if (200..=299).contains(&status_code) && !qst.is_empty() => {
                        ActionResult::success("MalwareBazaar Auth-Key verified")
                    }
                    _ => ActionResult::fail(format!("MalwareBazaar verification failed (HTTP {status_code}).")),
                }
            }
            Err(_) => ActionResult::fail("Could not reach MalwareBazaar to verify the Auth-Key."),
        }
    } else {
        ActionResult::fail("Unknown threat API provider.")
    }
}

async fn lookup_hash_reputation_async(
    sha256_hex: &str,
    vt_key: &str,
    mb_key: &str,
    proxy_url: &str,
) -> (Vec<String>, Vec<crate::security::SecurityFinding>) {
    let mut engines = Vec::new();
    let mut hits = Vec::new();
    if sha256_hex.len() != 64 || !sha256_hex.bytes().all(|b| b.is_ascii_hexdigit()) {
        return (engines, hits);
    }
    let mut builder = reqwest::Client::builder()
        .timeout(std::time::Duration::from_secs(8))
        .user_agent("KYOKO-Security/1.4");
    if !proxy_url.trim().is_empty() {
        let Ok(px) = reqwest::Proxy::all(proxy_url.trim()) else {
            return (engines, hits);
        };
        builder = builder.proxy(px);
    }
    let Ok(client) = builder.build() else {
        return (engines, hits);
    };
    let digest = sha256_hex.to_ascii_lowercase();

    // 1. CIRCL Hashlookup (free, no key, known-good verification)
    if let Ok(resp) = client
        .get(format!("https://hashlookup.circl.lu/lookup/sha256/{digest}"))
        .send()
        .await
    {
        if resp.status().as_u16() == 404 {
            engines.push("CIRCL Hashlookup".to_string());
        } else if resp.status().is_success() {
            if let Ok(val) = resp.json::<serde_json::Value>().await {
                engines.push("CIRCL Hashlookup".to_string());
                if let Some(fname) = val.get("FileName").and_then(|v| v.as_str()) {
                    hits.push(crate::security::SecurityFinding {
                        file: fname.chars().take(80).collect(),
                        severity: "info".to_string(),
                        category: "reputation".to_string(),
                        reason: "Known legitimate file hash confirmed by CIRCL Hashlookup".to_string(),
                    });
                }
            }
        }
    }

    // 2. VirusTotal v3 (user-supplied API key only)
    if !vt_key.is_empty() {
        if let Ok(resp) = client
            .get(format!("https://www.virustotal.com/api/v3/files/{digest}"))
            .header("x-apikey", vt_key)
            .send()
            .await
        {
            if resp.status().as_u16() == 404 {
                engines.push("VirusTotal".to_string());
            } else if resp.status().is_success() {
                if let Ok(val) = resp.json::<serde_json::Value>().await {
                    engines.push("VirusTotal".to_string());
                    let stats = val.pointer("/data/attributes/last_analysis_stats");
                    let mal = stats.and_then(|s| s.get("malicious")).and_then(|v| v.as_u64()).unwrap_or(0);
                    let susp = stats.and_then(|s| s.get("suspicious")).and_then(|v| v.as_u64()).unwrap_or(0);
                    if mal >= 1 {
                        hits.push(crate::security::SecurityFinding {
                            file: digest.chars().take(16).collect(),
                            severity: "high".to_string(),
                            category: "reputation".to_string(),
                            reason: format!("VirusTotal flagged hash ({mal} malicious, {susp} suspicious engines)"),
                        });
                    } else if susp >= 2 {
                        hits.push(crate::security::SecurityFinding {
                            file: digest.chars().take(16).collect(),
                            severity: "medium".to_string(),
                            category: "reputation".to_string(),
                            reason: format!("VirusTotal reported {susp} suspicious engine hits"),
                        });
                    }
                }
            }
        }
    }

    // 3. MalwareBazaar (abuse.ch, user-supplied Auth-Key)
    if !mb_key.is_empty() {
        if let Ok(resp) = client
            .post("https://mb-api.abuse.ch/api/v1/")
            .header("Auth-Key", mb_key)
            .header("Content-Type", "application/x-www-form-urlencoded")
            .body(format!("query=get_info&hash={digest}"))
            .send()
            .await
        {
            if resp.status().is_success() {
                if let Ok(val) = resp.json::<serde_json::Value>().await {
                    let qst = val.get("query_status").and_then(|v| v.as_str()).unwrap_or("");
                    if !matches!(qst, "unknown_auth_key" | "invalid_auth_key" | "no_auth_key") {
                        engines.push("MalwareBazaar".to_string());
                    }
                    if qst == "ok" {
                        let sig = val
                            .pointer("/data/0/signature")
                            .and_then(|v| v.as_str())
                            .unwrap_or("known malware");
                        hits.push(crate::security::SecurityFinding {
                            file: digest.chars().take(16).collect(),
                            severity: "high".to_string(),
                            category: "reputation".to_string(),
                            reason: format!("MalwareBazaar matched known malware ({sig})"),
                        });
                    }
                }
            }
        }
    }

    (engines, hits)
}

#[inline]
fn cmp_ascii_ignore_case(a: &str, b: &str) -> std::cmp::Ordering {
    for (ba, bb) in a.bytes().zip(b.bytes()) {
        let ord = ba.to_ascii_lowercase().cmp(&bb.to_ascii_lowercase());
        if ord != std::cmp::Ordering::Equal {
            return ord;
        }
    }
    a.len().cmp(&b.len())
}
