use crate::config::{save_json_vec, save_settings_file, AppSettings, CustomSearchSource, HistoryItem, SearchHistoryEntry, UploadRecord};
use crate::engine::stats::build_engine_stats;
use crate::engine::{ActionResult, EngineSnapshot, EngineStatsInfo, JobDetails, KyokoEngine, KyokoEventListener};
use crate::search::custom::fetch_custom_url;
use crate::search::query::execute_search;
use crate::search::SearchResponse;
use crate::security::{create_safe_zip, decrypt_e2ee_vault, encrypt_e2ee_vault, scan_path_security, SecurityScanResult, ZipBundleResult};
use crate::torrent::{build_torrent_from_path, TorrentBuildResult};
use crate::util::{generate_qr_matrix, QrMatrix};
use std::path::PathBuf;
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
        Arc::new(Self {
            engine: KyokoEngine::init_new(state_dir, download_dir),
        })
    }

    pub fn set_listener(&self, listener: Box<dyn KyokoEventListener>) {
        *self.engine.listener.write() = Some(Arc::from(listener));
        let snap = self.engine.build_snapshot();
        if let Some(cb) = self.engine.listener.read().as_ref() {
            cb.on_snapshot(snap);
        }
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
        crate::search::indexers::set_search_proxy(&next.effective_proxy_url());
        crate::search::indexers::set_search_doh(next.doh_enabled);
        *self.engine.settings.write() = next;
        self.engine.apply_runtime_limits();

        if restart_engine {
            let queue: Vec<crate::config::PersistedQueueEntry> = crate::config::load_json_vec(&self.engine.state_dir, "queue.json");
            // Release the listen port and files before the replacement session starts.
            let previous = self.engine.session.write().take();
            if let Some(sess) = previous {
                self.engine.runtime.block_on(sess.stop());
            }
            if let Err(e) = self.engine.start_or_restart_session(queue) {
                return ActionResult::fail(e);
            }
        }
        ActionResult::success("Settings updated")
    }

    pub fn reset_settings(&self) -> AppSettings {
        let mut def = AppSettings::default();
        def.sanitize(&self.engine.default_download_dir);
        let _ = save_settings_file(&self.engine.state_dir, &def);
        *self.engine.settings.write() = def.clone();
        self.engine.apply_runtime_limits();
        def
    }

    pub fn add_batch(
        &self,
        raw_text: String,
        torrent_bytes_list: Vec<Vec<u8>>,
        category: String,
        start_paused: bool,
    ) -> ActionResult {
        self.engine.add_batch(raw_text, torrent_bytes_list, category, start_paused)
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
        let target = if details.files.len() == 1 {
            PathBuf::from(&details.files[0].full)
        } else {
            PathBuf::from(&details.job_dir)
        };
        scan_path_security(&target, "", cfg.malware_magic_scan, cfg.security_protection_level == "strict")
    }

    pub fn zip_paths(&self, paths: Vec<String>, archive_name: String) -> ZipBundleResult {
        let cfg = self.engine.settings.read().clone();
        let roots = vec![
            PathBuf::from(&cfg.download_dir),
            PathBuf::from(&self.engine.default_download_dir),
            self.engine.state_dir.clone(),
        ];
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
        let (custom, safe_search) = {
            let s = self.engine.settings.read();
            (s.custom_search_urls.clone(), s.safe_search)
        };
        self.engine.runtime.block_on(execute_search(
            &query,
            &source,
            &sort_by,
            min_seeders,
            page,
            page_size,
            &custom,
            safe_search,
        ))
    }

    pub fn search_custom_url(
        &self,
        url: String,
        query: String,
        name: String,
        save_source: bool,
    ) -> SearchResponse {
        let res = self.engine.runtime.block_on(fetch_custom_url(&url, &query));
        match res {
            Ok(items) => {
                if save_source {
                    let mut cfg = self.engine.settings.write();
                    if !cfg.custom_search_urls.iter().any(|c| c.url == url) {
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
                        let _ = save_settings_file(&self.engine.state_dir, &cfg);
                    }
                }
                SearchResponse {
                    ok: true,
                    error: None,
                    total: items.len() as u32,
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
        let _ = save_json_vec(&self.engine.state_dir, "search_history.json", &*hist);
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

        let res = build_torrent_from_path(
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
            let mut job_id = String::new();
            if let Ok(bytes) = std::fs::read(&res.torrent_path) {
                if !res.info_hash.is_empty() {
                    let hash_path = out_dir.join(format!("{}.torrent", res.info_hash.to_ascii_lowercase()));
                    if hash_path != PathBuf::from(&res.torrent_path) {
                        let _ = std::fs::write(&hash_path, &bytes);
                    }
                }
                let target_buf = PathBuf::from(&target_path);
                let r = self.engine.add_seed_torrent(bytes, &target_buf, "Uploads".to_string());
                if r.ok {
                    if let Some(j) = self.engine.jobs.read().iter().find(|x| x.info_hash == res.info_hash) {
                        job_id = j.id.clone();
                    }
                }
            }
            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
            let up_id = format!("up_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]);
            {
                let mut ups = self.engine.uploads.write();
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
                let _ = save_json_vec(&self.engine.state_dir, "uploads.json", &*ups);
            }
            {
                let mut hist = self.engine.history.write();
                hist.retain(|existing| {
                    !(existing.id == up_id || (!res.info_hash.is_empty() && existing.info_hash == res.info_hash))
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
                if hist.len() > 2000 {
                    hist.truncate(2000);
                }
                let _ = save_json_vec(&self.engine.state_dir, "history.json", &*hist);
            }
        }

        res
    }

    pub fn list_uploads(&self) -> Vec<UploadRecord> {
        self.engine.uploads.read().clone()
    }

    pub fn remove_uploads(&self, ids: Vec<String>) -> ActionResult {
        let mut ups = self.engine.uploads.write();
        let before = ups.len();
        ups.retain(|u| !ids.contains(&u.id));
        let removed = before.saturating_sub(ups.len()) as u32;
        let _ = save_json_vec(&self.engine.state_dir, "uploads.json", &*ups);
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
                    && (status == "all" || status.is_empty() || h.status == status)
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
        let mut matched_hash = String::new();
        let mut updated = false;
        {
            let mut hist = self.engine.history.write();
            for h in hist.iter_mut() {
                if h.id == entry_id || (!h.info_hash.is_empty() && h.info_hash.eq_ignore_ascii_case(&entry_id)) {
                    h.name = cleaned.clone();
                    if !h.info_hash.is_empty() {
                        matched_hash = h.info_hash.clone();
                    }
                    updated = true;
                }
            }
            if updated {
                let _ = save_json_vec(&self.engine.state_dir, "history.json", &*hist);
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
        hist.retain(|h| !ids.contains(&h.id));
        let removed = before.saturating_sub(hist.len()) as u32;
        let _ = save_json_vec(&self.engine.state_dir, "history.json", &*hist);
        let mut res = ActionResult::success(format!("Deleted {removed} item(s)"));
        res.count = removed;
        res
    }

    pub fn delete_history_range(&self, hours: i64) -> ActionResult {
        if hours <= 0 {
            return self.clear_history();
        }
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
        let cutoff = now - hours * 3600;
        let mut hist = self.engine.history.write();
        let before = hist.len();
        hist.retain(|h| h.finished_at < cutoff);
        let removed = before.saturating_sub(hist.len()) as u32;
        let _ = save_json_vec(&self.engine.state_dir, "history.json", &*hist);
        let mut res = ActionResult::success(format!("Cleared {removed} recent item(s)"));
        res.count = removed;
        res
    }

    pub fn clear_history(&self) -> ActionResult {
        let mut hist = self.engine.history.write();
        let n = hist.len() as u32;
        hist.clear();
        let _ = save_json_vec::<HistoryItem>(&self.engine.state_dir, "history.json", &[]);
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
        let payload = self.export_settings_json();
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
        match decrypt_e2ee_vault(&vault_json, &passphrase) {
            Ok(pt) => self.import_settings_json(pt),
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
        let _ = self.delete_all_user_data();
        self.engine.logs.write().clear();
        let _ = std::fs::remove_file(self.engine.state_dir.join("engine.log"));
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
        if let Some(sess) = self.engine.session.read().as_ref() {
            self.engine.runtime.block_on(sess.stop());
        }
    }
}
