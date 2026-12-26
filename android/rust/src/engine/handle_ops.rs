use crate::config::HistoryItem;
use crate::engine::{
    filtered_default_trackers, is_kill_switch_blocking_unproxied, safe_job_file_path, ActionResult,
    FileEntry, JobDetails, JobMeta, KyokoEngine, PeerEntry,
};
use crate::security::{
    coerce_proxy_for_privacy, fetch_url_bytes_hardened, is_safe_endpoint_url,
};
use crate::util::{
    build_canonical_magnet, extract_info_hash, extract_magnet_name, is_magnet_uri,
    parse_batch_inputs,
};
use librqbit::{AddTorrent, AddTorrentOptions};
use std::collections::HashSet;
use std::path::Path;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

const MAX_TORRENT_FILE_BYTES: usize = 20 * 1024 * 1024;
const MAX_HISTORY_ENTRIES: usize = 2000;

impl KyokoEngine {
    fn infer_category(&self, name: &str, requested: &str) -> String {
        let req = requested.trim();
        if !req.is_empty() && req != "Default" {
            return req.to_string();
        }
        let cfg = self.settings.read();
        let low = name.to_ascii_lowercase();
        for rule in &cfg.auto_cat_rules {
            let cat = rule.category.trim();
            if cat.is_empty() || cat == "Default" {
                continue;
            }
            for ext in rule.ext.split(',') {
                let clean = ext.trim().trim_start_matches('.').to_ascii_lowercase();
                if !clean.is_empty() && low.ends_with(&format!(".{clean}")) {
                    return cat.to_string();
                }
            }
        }
        String::new()
    }

    pub async fn add_batch_async(
        &self,
        raw_text: String,
        torrent_bytes_list: Vec<Vec<u8>>,
        category: String,
        start_paused: bool,
    ) -> ActionResult {
        let cfg = self.settings.read().clone();
        let sess_opt = self.session.read().clone();
        let Some(sess) = sess_opt else {
            if is_kill_switch_blocking_unproxied(&cfg) {
                return ActionResult::fail(
                    "Proxy Kill-Switch: configure a proxy before starting transfers.",
                );
            }
            return ActionResult::fail("BitTorrent session is initializing.");
        };

        let anon = cfg.anonymous_mode || cfg.privacy_mask_ip;
        let eff_proxy = coerce_proxy_for_privacy(&cfg.effective_proxy_url(), anon);
        let proxied_or_anon = anon || !eff_proxy.is_empty();
        let user_start_paused = start_paused || cfg.start_paused;
        let low_bat = self.is_low_battery(&cfg);
        let bat_paused = low_bat && !user_start_paused;
        let paused = user_start_paused || bat_paused;
        let bat_note = if bat_paused {
            format!(
                "Queued (paused): low battery ({}% \u{2264} {}%)",
                self.battery_level.load(std::sync::atomic::Ordering::Relaxed),
                cfg.min_battery_percent
            )
        } else {
            String::new()
        };

        if !paused
            && (is_kill_switch_blocking_unproxied(&cfg)
                || self
                    .kill_switch_tripped
                    .load(std::sync::atomic::Ordering::Relaxed))
        {
            return ActionResult::fail(
                "Proxy Kill-Switch: configure/restore proxy before starting transfers.",
            );
        }

        const MAX_ACTIVE_JOBS: usize = 500;
        const MAX_BATCH_ITEMS: usize = 200;
        const MAX_RAW_BATCH_BYTES: usize = 256 * 1024;
        const MAX_TORRENT_BYTES: usize = 64 * 1024 * 1024;
        if raw_text.len() > MAX_RAW_BATCH_BYTES {
            return ActionResult::fail("Input batch is too large.");
        }
        if torrent_bytes_list.len() > MAX_BATCH_ITEMS {
            return ActionResult::fail("Too many torrent files in one batch (max 200).");
        }
        if torrent_bytes_list.iter().any(|b| b.len() > MAX_TORRENT_BYTES) {
            return ActionResult::fail("A .torrent file exceeds the 64 MB safety limit.");
        }
        if self.jobs.read().len() >= MAX_ACTIVE_JOBS {
            return ActionResult::fail("Active queue limit reached (500 transfers). Clear finished items first.");
        }
        let inputs = parse_batch_inputs(&raw_text);
        if inputs.len() > MAX_BATCH_ITEMS {
            return ActionResult::fail("Too many items in one batch (max 200).");
        }
        let mut added = 0u32;
        let mut skipped = 0u32;
        let mut last_err: Option<String> = None;

        let make_opts = || AddTorrentOptions {
            paused,
            overwrite: cfg.allow_overwrite,
            trackers: if cfg.announce_to_all_trackers {
                Some(filtered_default_trackers(proxied_or_anon))
            } else {
                None
            },
            ..Default::default()
        };

        for raw in inputs {
            let uri = if raw.len() == 40 && raw.bytes().all(|b| b.is_ascii_hexdigit()) {
                build_canonical_magnet(&raw, "", &filtered_default_trackers(proxied_or_anon))
            } else {
                raw
            };
            let is_http = uri
                .as_bytes()
                .get(..7)
                .is_some_and(|b| b.eq_ignore_ascii_case(b"http://"))
                || uri
                    .as_bytes()
                    .get(..8)
                    .is_some_and(|b| b.eq_ignore_ascii_case(b"https://"));
            let is_mag = is_magnet_uri(&uri);
            if !is_http && !is_mag {
                last_err = Some("Enter a valid magnet link, info-hash, or .torrent URL.".to_string());
                continue;
            }
            let ih_opt = extract_info_hash(&uri);
            if cfg.dedupe_downloads {
                if let Some(ref ih) = ih_opt {
                    if self.jobs.read().iter().any(|j| &j.info_hash == ih) {
                        skipped += 1;
                        continue;
                    }
                }
            }

            // NEVER pass HTTP(S) URLs to AddTorrent::from_url; fetch through our hardened SSRF/proxy helper.
            let res = if is_http {
                match fetch_url_bytes_hardened(
                    &uri,
                    &eff_proxy,
                    anon,
                    Duration::from_secs(12),
                    "Kyoko/1.2",
                    MAX_TORRENT_FILE_BYTES,
                )
                .await
                {
                    Ok(bytes) if bytes.len() > 2 => {
                        sess.add_torrent(AddTorrent::from_bytes(bytes), Some(make_opts()))
                            .await
                    }
                    Ok(_) => {
                        last_err = Some("Downloaded .torrent file was empty or invalid.".to_string());
                        continue;
                    }
                    Err(e) => {
                        self.log("warn", &format!("Torrent URL fetch failed ({uri}): {e}"));
                        last_err = Some(e);
                        continue;
                    }
                }
            } else {
                sess.add_torrent(AddTorrent::from_url(&uri), Some(make_opts()))
                    .await
            };

            match res {
                Ok(resp) => {
                    if let Some(handle) = resp.into_handle() {
                        let ih = handle.info_hash().as_string();
                        if self.jobs.read().iter().any(|j| j.info_hash == ih) {
                            skipped += 1;
                            continue;
                        }
                        let nm = handle
                            .name()
                            .or_else(|| extract_magnet_name(&uri))
                            .unwrap_or_else(|| ih.clone());
                        let cat = self.infer_category(&nm, &category);
                        let now = SystemTime::now()
                            .duration_since(UNIX_EPOCH)
                            .map(|d| d.as_secs() as i64)
                            .unwrap_or(0);
                        self.jobs.write().push(JobMeta {
                            id: format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                            rqbit_id: Some(handle.id()),
                            name: nm.clone(),
                            category: cat,
                            source_uri: uri,
                            torrent_path: String::new(),
                            info_hash: ih,
                            job_dir: handle.output_folder().to_string_lossy().to_string(),
                            sequential: cfg.sequential,
                            super_seeding: false,
                            dl_limit: "0".to_string(),
                            ul_limit: "0".to_string(),
                            user_paused: user_start_paused,
                            paused_by_battery: bat_paused,
                            battery_override: false,
                            created_at: now,
                            completed_at: 0,
                            manual_seed_override: false,
                            manual_name: false,
                            is_upload_owned: false,
                            notified_complete: false,
                            notified_error: false,
                            malware_detected: false,
                            malware_reason: String::new(),
                            mw_names_scanned: false,
                            last_mw_scan: 0,
                            last_note: bat_note.clone(),
                        });
                        self.log("info", &format!("Added transfer: {nm}"));
                        added += 1;
                    }
                }
                Err(e) => {
                    last_err = Some(format!("{e}"));
                    self.log("error", &format!("Add failed: {e}"));
                }
            }
        }

        for bytes in torrent_bytes_list {
            if bytes.len() <= 2 || bytes.len() > MAX_TORRENT_FILE_BYTES {
                last_err = Some("Invalid .torrent file size.".to_string());
                continue;
            }
            let res = sess
                .add_torrent(AddTorrent::from_bytes(bytes), Some(make_opts()))
                .await;
            match res {
                Ok(resp) => {
                    if let Some(handle) = resp.into_handle() {
                        let ih = handle.info_hash().as_string();
                        if self.jobs.read().iter().any(|j| j.info_hash == ih) {
                            skipped += 1;
                            continue;
                        }
                        let nm = handle.name().unwrap_or_else(|| ih.clone());
                        let cat = self.infer_category(&nm, &category);
                        let now = SystemTime::now()
                            .duration_since(UNIX_EPOCH)
                            .map(|d| d.as_secs() as i64)
                            .unwrap_or(0);
                        self.jobs.write().push(JobMeta {
                            id: format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                            rqbit_id: Some(handle.id()),
                            name: nm.clone(),
                            category: cat,
                            source_uri: String::new(),
                            torrent_path: String::new(),
                            info_hash: ih,
                            job_dir: handle.output_folder().to_string_lossy().to_string(),
                            sequential: cfg.sequential,
                            super_seeding: false,
                            dl_limit: "0".to_string(),
                            ul_limit: "0".to_string(),
                            user_paused: user_start_paused,
                            paused_by_battery: bat_paused,
                            battery_override: false,
                            created_at: now,
                            completed_at: 0,
                            manual_seed_override: false,
                            manual_name: false,
                            is_upload_owned: false,
                            notified_complete: false,
                            notified_error: false,
                            malware_detected: false,
                            malware_reason: String::new(),
                            mw_names_scanned: false,
                            last_mw_scan: 0,
                            last_note: bat_note.clone(),
                        });
                        self.log("info", &format!("Imported .torrent: {nm}"));
                        added += 1;
                    }
                }
                Err(e) => {
                    last_err = Some(format!("{e}"));
                }
            }
        }

        self.persist_queue();
        if added == 0 && skipped == 0 {
            return ActionResult::fail(last_err.unwrap_or_else(|| "Nothing valid to add.".to_string()));
        }
        let mut out = ActionResult::success(if bat_paused {
            format!(
                "Queued {added} paused (low battery {}%) — will start when charged",
                self.battery_level.load(std::sync::atomic::Ordering::Relaxed)
            )
        } else if skipped > 0 {
            format!("Added {added}, skipped {skipped} duplicate(s)")
        } else {
            format!("Added {added} transfer(s)")
        });
        out.count = added;
        out
    }

    pub fn add_batch(
        &self,
        raw_text: String,
        torrent_bytes_list: Vec<Vec<u8>>,
        category: String,
        start_paused: bool,
    ) -> ActionResult {
        self.runtime.block_on(self.add_batch_async(
            raw_text,
            torrent_bytes_list,
            category,
            start_paused,
        ))
    }

    pub fn pause_job(&self, job_id: &str) -> ActionResult {
        let tid = self
            .jobs
            .read()
            .iter()
            .find(|j| j.id == job_id)
            .and_then(|j| j.rqbit_id);
        let (Some(sess), Some(id)) = (self.session.read().clone(), tid) else {
            return ActionResult::fail("Transfer handle not found.");
        };
        if let Some(handle) = sess.get(id.into()) {
            if !matches!(handle.stats().state, librqbit::TorrentStatsState::Paused) {
                if let Err(e) = self.runtime.block_on(sess.pause(&handle)) {
                    return ActionResult::fail(format!("Pause failed: {e}"));
                }
            }
            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.user_paused = true;
                jm.paused_by_battery = false;
                jm.battery_override = false;
            }
            self.persist_queue();
            return ActionResult::success("Paused");
        }
        ActionResult::fail("Transfer handle unavailable.")
    }

    pub fn resume_job(&self, job_id: &str) -> ActionResult {
        let cfg = self.settings.read().clone();
        if is_kill_switch_blocking_unproxied(&cfg)
            || self
                .kill_switch_tripped
                .load(std::sync::atomic::Ordering::Relaxed)
        {
            return ActionResult::fail(
                "Proxy Kill-Switch: configure/restore proxy before resuming transfers.",
            );
        }
        let low_bat = self.is_low_battery(&cfg);
        let tid = self
            .jobs
            .read()
            .iter()
            .find(|j| j.id == job_id)
            .and_then(|j| j.rqbit_id);
        let (Some(sess), Some(id)) = (self.session.read().clone(), tid) else {
            return ActionResult::fail("Transfer handle not found.");
        };
        if let Some(handle) = sess.get(id.into()) {
            if let Err(e) = self.runtime.block_on(sess.unpause(&handle)) {
                return ActionResult::fail(format!("Resume failed: {e}"));
            }
            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.user_paused = false;
                jm.paused_by_battery = false;
                jm.battery_override = low_bat;
                if jm.last_note.starts_with("Paused: low battery")
                    || jm.last_note.starts_with("Queued (paused): low battery")
                {
                    jm.last_note.clear();
                }
            }
            self.persist_queue();
            return ActionResult::success("Resumed");
        }
        ActionResult::fail("Transfer handle unavailable.")
    }

    pub fn pause_all(&self) -> ActionResult {
        let ids: Vec<String> = self.jobs.read().iter().map(|j| j.id.clone()).collect();
        let mut count = 0u32;
        for id in ids {
            if self.pause_job(&id).ok {
                count += 1;
            }
        }
        let mut res = ActionResult::success(format!("Paused {count} transfer(s)"));
        res.count = count;
        res
    }

    pub fn resume_all(&self) -> ActionResult {
        let cfg = self.settings.read().clone();
        if is_kill_switch_blocking_unproxied(&cfg)
            || self
                .kill_switch_tripped
                .load(std::sync::atomic::Ordering::Relaxed)
        {
            return ActionResult::fail(
                "Proxy Kill-Switch: configure/restore proxy before resuming transfers.",
            );
        }
        let sess_opt = self.session.read().clone();
        let ids: Vec<String> = self
            .jobs
            .read()
            .iter()
            .filter(|j| {
                if j.malware_detected {
                    return false;
                }
                let allow_seed = j.is_upload_owned || j.manual_seed_override;
                if allow_seed {
                    return true;
                }
                if let (Some(sess), Some(tid)) = (&sess_opt, j.rqbit_id) {
                    if let Some(h) = sess.get(tid.into()) {
                        if h.stats().finished {
                            return false;
                        }
                    }
                }
                true
            })
            .map(|j| j.id.clone())
            .collect();
        let mut count = 0u32;
        for id in ids {
            if self.resume_job(&id).ok {
                count += 1;
            }
        }
        let mut res = ActionResult::success(format!("Resumed {count} transfer(s)"));
        res.count = count;
        res
    }

    pub fn remove_job(&self, job_id: &str, delete_files: bool) -> ActionResult {
        let jm_opt = self.jobs.read().iter().find(|j| j.id == job_id).cloned();
        let Some(jm) = jm_opt else {
            return ActionResult::fail("Transfer not found.");
        };

        if let (Some(sess), Some(tid)) = (self.session.read().clone(), jm.rqbit_id) {
            if let Err(e) = self.runtime.block_on(sess.delete(tid.into(), delete_files)) {
                return ActionResult::fail(format!("Failed removing transfer: {e}"));
            }
        }

        self.jobs.write().retain(|j| j.id != job_id);

        if !jm.notified_complete {
            let now = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map(|d| d.as_secs() as i64)
                .unwrap_or(0);
            let mut hist = self.history.write();
            hist.retain(|existing| {
                !(existing.id == jm.id
                    || (!jm.info_hash.is_empty()
                        && existing.info_hash.eq_ignore_ascii_case(&jm.info_hash)))
            });
            hist.insert(
                0,
                HistoryItem {
                    id: jm.id.clone(),
                    name: jm.name.clone(),
                    category: jm.category.clone(),
                    status: "removed".to_string(),
                    total_bytes: 0,
                    done_bytes: 0,
                    info_hash: jm.info_hash.clone(),
                    magnet: build_canonical_magnet(&jm.info_hash, &jm.name, &[]),
                    job_dir: jm.job_dir.clone(),
                    added_at: jm.created_at,
                    finished_at: now,
                    note: if delete_files {
                        "Removed (files deleted)"
                    } else {
                        "Removed from queue"
                    }
                    .to_string(),
                },
            );
            if hist.len() > MAX_HISTORY_ENTRIES {
                hist.truncate(MAX_HISTORY_ENTRIES);
            }
            self.save_history_if_persistent(&hist);
        }

        self.persist_queue();
        ActionResult::success("Transfer removed")
    }

    pub fn clear_finished(&self) -> ActionResult {
        let snap = self.build_snapshot();
        let done_ids: Vec<String> = snap
            .jobs
            .into_iter()
            .filter(|j| j.status == "complete" || j.status == "error")
            .map(|j| j.id)
            .collect();
        let mut count = 0u32;
        for id in done_ids {
            if self.remove_job(&id, false).ok {
                count += 1;
            }
        }
        let mut res = ActionResult::success(format!("Cleared {count} transfer(s)"));
        res.count = count;
        res
    }

    pub fn bulk_action(
        &self,
        sub_action: &str,
        job_ids: Vec<String>,
        delete_files: bool,
    ) -> ActionResult {
        let mut count = 0u32;
        for id in job_ids {
            let ok = match sub_action {
                "pause" => self.pause_job(&id).ok,
                "resume" => self.resume_job(&id).ok,
                "remove" => self.remove_job(&id, delete_files).ok,
                _ => false,
            };
            if ok {
                count += 1;
            }
        }
        let mut res = ActionResult::success(format!("Updated {count} transfer(s)"));
        res.count = count;
        res
    }

    pub fn move_job(&self, job_id: &str, direction: &str) -> ActionResult {
        let mut guard = self.jobs.write();
        let Some(pos) = guard.iter().position(|j| j.id == job_id) else {
            return ActionResult::fail("Transfer not found.");
        };
        let moved = if direction == "up" && pos > 0 {
            guard.swap(pos, pos - 1);
            true
        } else if direction == "down" && pos + 1 < guard.len() {
            guard.swap(pos, pos + 1);
            true
        } else {
            false
        };
        drop(guard);
        if !moved {
            return ActionResult::success(if direction == "up" {
                "Already at top of queue"
            } else {
                "Already at bottom of queue"
            });
        }
        self.persist_queue();
        ActionResult::success(if direction == "up" {
            "Moved up in queue"
        } else {
            "Moved down in queue"
        })
    }

    pub fn force_start(&self, job_id: &str) -> ActionResult {
        let cfg = self.settings.read().clone();
        if is_kill_switch_blocking_unproxied(&cfg)
            || self
                .kill_switch_tripped
                .load(std::sync::atomic::Ordering::Relaxed)
        {
            return ActionResult::fail(
                "Proxy Kill-Switch: configure/restore proxy before starting transfers.",
            );
        }
        let low_bat = self.is_low_battery(&cfg);
        let tid = {
            let mut guard = self.jobs.write();
            let Some(jm) = guard.iter_mut().find(|j| j.id == job_id) else {
                return ActionResult::fail("Transfer not found.");
            };
            jm.user_paused = false;
            jm.paused_by_battery = false;
            jm.battery_override = low_bat;
            if jm.last_note.starts_with("Paused: low battery")
                || jm.last_note.starts_with("Queued (paused): low battery")
            {
                jm.last_note.clear();
            }
            jm.manual_seed_override = true;
            jm.rqbit_id
        };
        self.persist_queue();
        if let (Some(sess), Some(id)) = (self.session.read().clone(), tid) {
            if let Some(mgr) = sess.get(id.into()) {
                let _ = self.runtime.block_on(sess.unpause(&mgr));
                self.log("info", &format!("Force-started transfer {job_id}"));
                return ActionResult::success("Force-started transfer");
            }
        }
        self.resume_job(job_id)
    }

    pub fn reverify_job_from_disk(&self, job_id: &str, missing_reason: Option<&str>) -> ActionResult {
        let jm = self.jobs.read().iter().find(|j| j.id == job_id).cloned();
        let Some(meta) = jm else {
            return ActionResult::fail("Transfer not found.");
        };
        let Some(sess) = self.session.read().clone() else {
            return ActionResult::fail("BitTorrent session unavailable.");
        };
        let Some(tid) = meta.rqbit_id else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let Some(mgr) = sess.get(tid.into()) else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let torrent_bytes = mgr.with_metadata(|m| m.torrent_bytes.clone()).ok();
        let only_files = mgr.only_files();
        let out_dir = mgr.output_folder().to_path_buf();
        let is_paused = meta.user_paused || meta.paused_by_battery;

        let Some(raw_bytes) = torrent_bytes.filter(|b| !b.is_empty()) else {
            // Metadata not available yet; fall back to pause/unpause cycle.
            let _ = self.runtime.block_on(sess.pause(&mgr));
            std::thread::sleep(Duration::from_millis(120));
            if !is_paused {
                let _ = self.runtime.block_on(sess.unpause(&mgr));
            }
            return ActionResult::success("Piece recheck triggered");
        };

        let cfg = self.settings.read().clone();
        let anon = cfg.anonymous_mode || cfg.privacy_mask_ip;
        let eff_proxy = coerce_proxy_for_privacy(&cfg.effective_proxy_url(), anon);
        let proxied_or_anon = anon || !eff_proxy.is_empty();

        // Remove handle without deleting intact files, then re-add with overwrite so librqbit
        // verifies disk state and re-downloads only missing/corrupt pieces.
        if let Err(e) = self.runtime.block_on(sess.delete(tid.into(), false)) {
            return ActionResult::fail(format!("Recheck failed: {e}"));
        }
        let add_opts = AddTorrentOptions {
            paused: is_paused,
            overwrite: true,
            only_files,
            output_folder: Some(out_dir.to_string_lossy().to_string()),
            trackers: if cfg.announce_to_all_trackers {
                Some(filtered_default_trackers(proxied_or_anon))
            } else {
                None
            },
            ..Default::default()
        };
        match self
            .runtime
            .block_on(sess.add_torrent(AddTorrent::from_bytes(raw_bytes), Some(add_opts)))
        {
            Ok(resp) => {
                if let Some(new_h) = resp.into_handle() {
                    if let Some(j) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                        j.rqbit_id = Some(new_h.id());
                        j.notified_complete = false;
                        if let Some(reason) = missing_reason {
                            j.last_note = reason.to_string();
                        } else {
                            j.last_note = "Verifying existing files on disk...".to_string();
                        }
                    }
                    self.persist_queue();
                    self.log(
                        if missing_reason.is_some() { "warn" } else { "info" },
                        &format!(
                            "{} for {}",
                            missing_reason.unwrap_or("Piece verification triggered"),
                            meta.name
                        ),
                    );
                    return ActionResult::success("Piece recheck triggered");
                }
                ActionResult::fail("Unable to re-mount transfer for verification.")
            }
            Err(e) => ActionResult::fail(format!("Recheck re-add failed: {e}")),
        }
    }

    pub fn recheck_job(&self, job_id: &str) -> ActionResult {
        self.reverify_job_from_disk(job_id, None)
    }

    pub fn force_reannounce(&self, job_id: &str) -> ActionResult {
        let jm = self.jobs.read().iter().find(|j| j.id == job_id).cloned();
        let Some(meta) = jm else {
            return ActionResult::fail("Transfer not found.");
        };
        if let Some(sess) = self.session.read().clone() {
            if let Some(tid) = meta.rqbit_id {
                if let Some(mgr) = sess.get(tid.into()) {
                    let _ = self.runtime.block_on(sess.pause(&mgr));
                    std::thread::sleep(Duration::from_millis(120));
                    if !meta.user_paused {
                        let _ = self.runtime.block_on(sess.unpause(&mgr));
                    }
                    self.log(
                        "info",
                        &format!("Tracker reannounce triggered for {}", meta.name),
                    );
                    return ActionResult::success("Reannounce sent to trackers");
                }
            }
        }
        ActionResult::fail("Transfer handle unavailable.")
    }

    pub fn toggle_super_seeding(&self, job_id: &str) -> ActionResult {
        let mut guard = self.jobs.write();
        let Some(jm) = guard.iter_mut().find(|j| j.id == job_id) else {
            return ActionResult::fail("Transfer not found.");
        };
        jm.super_seeding = !jm.super_seeding;
        let state = jm.super_seeding;
        let name = jm.name.clone();
        drop(guard);
        self.persist_queue();
        self.log(
            "info",
            &format!("Super-seeding {} for {}", if state { "ON" } else { "OFF" }, name),
        );
        let mut res = ActionResult::success(if state {
            "Super-seeding ON"
        } else {
            "Super-seeding OFF"
        });
        res.value_flag = state;
        res
    }

    pub fn add_seed_torrent(
        &self,
        torrent_bytes: Vec<u8>,
        target_path: &Path,
        category: String,
    ) -> ActionResult {
        let cfg = self.settings.read().clone();
        if is_kill_switch_blocking_unproxied(&cfg)
            || self
                .kill_switch_tripped
                .load(std::sync::atomic::Ordering::Relaxed)
        {
            return ActionResult::fail(
                "Proxy Kill-Switch: configure/restore proxy before seeding.",
            );
        }
        let Some(sess) = self.session.read().clone() else {
            return ActionResult::fail("Engine session not initialized.");
        };
        // With an explicit folder librqbit adds no sub-folder: a shared folder is its own
        // output folder, a shared file lives in its parent.
        let base = if target_path.is_dir() {
            Some(target_path)
        } else {
            target_path.parent()
        };
        let output_dir = base
            .map(|p| p.to_string_lossy().to_string())
            .filter(|s| !s.is_empty());
        let res = self.runtime.block_on(sess.add_torrent(
            AddTorrent::from_bytes(torrent_bytes),
            Some(AddTorrentOptions {
                paused: false,
                // The files already exist; this opens and verifies them, it does not truncate.
                overwrite: true,
                output_folder: output_dir,
                ..Default::default()
            }),
        ));
        match res {
            Ok(resp) => {
                if let Some(handle) = resp.into_handle() {
                    let ih = handle.info_hash().as_string();
                    let nm = handle.name().unwrap_or_else(|| ih.clone());
                    let now = SystemTime::now()
                        .duration_since(UNIX_EPOCH)
                        .map(|d| d.as_secs() as i64)
                        .unwrap_or(0);
                    let is_upload_owned = category.eq_ignore_ascii_case("Uploads");
                    if !self.jobs.read().iter().any(|j| j.info_hash == ih) {
                        self.jobs.write().push(JobMeta {
                            id: format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                            rqbit_id: Some(handle.id()),
                            name: nm.clone(),
                            category,
                            source_uri: String::new(),
                            torrent_path: String::new(),
                            info_hash: ih,
                            job_dir: handle.output_folder().to_string_lossy().to_string(),
                            sequential: false,
                            super_seeding: false,
                            dl_limit: "0".to_string(),
                            ul_limit: "0".to_string(),
                            user_paused: false,
                            paused_by_battery: false,
                            battery_override: false,
                            created_at: now,
                            completed_at: now,
                            manual_seed_override: false,
                            manual_name: false,
                            is_upload_owned,
                            notified_complete: true,
                            notified_error: false,
                            malware_detected: false,
                            malware_reason: String::new(),
                            mw_names_scanned: false,
                            last_mw_scan: 0,
                            last_note: "Seeding".to_string(),
                        });
                        self.log("info", &format!("Seeding created torrent: {nm}"));
                    }
                    self.persist_queue();
                    ActionResult::success("Seeding started")
                } else {
                    ActionResult::fail("Unable to mount torrent for seeding.")
                }
            }
            Err(e) => ActionResult::fail(format!("Seed start failed: {e}")),
        }
    }

    pub fn set_seeding_for_hash(&self, info_hash: &str, enable: bool) -> ActionResult {
        if enable {
            let cfg = self.settings.read().clone();
            if is_kill_switch_blocking_unproxied(&cfg)
                || self
                    .kill_switch_tripped
                    .load(std::sync::atomic::Ordering::Relaxed)
            {
                return ActionResult::fail(
                    "Proxy Kill-Switch: configure/restore proxy before seeding.",
                );
            }
        }
        let target_hash = info_hash.trim().to_ascii_lowercase();
        let entry = self
            .jobs
            .read()
            .iter()
            .find(|j| !target_hash.is_empty() && j.info_hash.to_ascii_lowercase() == target_hash)
            .map(|j| (j.id.clone(), j.rqbit_id));
        let Some((job_id, tid)) = entry else {
            if !enable {
                return ActionResult::fail("Transfer not active.");
            }
            // Re-mount from Published uploads if the .torrent & payload still exist on disk.
            let upload_match = self
                .uploads
                .read()
                .iter()
                .find(|u| {
                    !target_hash.is_empty() && u.info_hash.to_ascii_lowercase() == target_hash
                })
                .cloned();
            if let Some(up) = upload_match {
                let tpath = Path::new(&up.torrent_path);
                let target = Path::new(&up.target_path);
                if tpath.is_file() && target.exists() {
                    if let Ok(bytes) = std::fs::read(tpath) {
                        let res = self.add_seed_torrent(bytes, target, "Uploads".to_string());
                        if res.ok {
                            let now = SystemTime::now()
                                .duration_since(UNIX_EPOCH)
                                .map(|d| d.as_secs() as i64)
                                .unwrap_or(0);
                            if let Some(jm) = self
                                .jobs
                                .write()
                                .iter_mut()
                                .find(|j| j.info_hash.to_ascii_lowercase() == target_hash)
                            {
                                jm.manual_seed_override = true;
                                jm.is_upload_owned = true;
                                jm.completed_at = now;
                            }
                            self.persist_queue();
                        }
                        return res;
                    }
                }
            }
            // Re-mount from Library history if its files still exist on disk.
            let hist_match = self
                .history
                .read()
                .iter()
                .find(|h| {
                    !target_hash.is_empty() && h.info_hash.to_ascii_lowercase() == target_hash
                })
                .cloned();
            if let Some(hist) = hist_match {
                let jdir = Path::new(&hist.job_dir);
                if !jdir.exists() {
                    return ActionResult::fail(
                        "Files were moved or deleted — use Add again to re-download.",
                    );
                }
                // Prefer the local .torrent manifest so published torrents can re-seed immediately even with 0 peers.
                let created_dir = self.state_dir.join("created_torrents");
                let mut safe_fn: String = hist
                    .name
                    .chars()
                    .map(|c| {
                        if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-' | ' ') {
                            c
                        } else {
                            '_'
                        }
                    })
                    .collect::<String>()
                    .trim()
                    .to_string();
                if safe_fn.len() > 120 {
                    safe_fn.truncate(120);
                }
                let manifest_candidates = [
                    created_dir.join(format!("{target_hash}.torrent")),
                    created_dir.join(format!("{safe_fn}.torrent")),
                ];
                for mpath in &manifest_candidates {
                    if mpath.is_file() {
                        if let Ok(bytes) = std::fs::read(mpath) {
                            let cat = if hist.category.is_empty() {
                                "Uploads".to_string()
                            } else {
                                hist.category.clone()
                            };
                            let is_up = hist.status.eq_ignore_ascii_case("uploaded")
                                || cat.eq_ignore_ascii_case("Uploads");
                            let res = self.add_seed_torrent(bytes, jdir, cat);
                            if res.ok {
                                let now = SystemTime::now()
                                    .duration_since(UNIX_EPOCH)
                                    .map(|d| d.as_secs() as i64)
                                    .unwrap_or(0);
                                if let Some(jm) = self
                                    .jobs
                                    .write()
                                    .iter_mut()
                                    .find(|j| j.info_hash.to_ascii_lowercase() == target_hash)
                                {
                                    jm.manual_seed_override = true;
                                    if is_up {
                                        jm.is_upload_owned = true;
                                    }
                                    jm.completed_at = now;
                                }
                                self.persist_queue();
                            }
                            return res;
                        }
                    }
                }
                if hist.status.eq_ignore_ascii_case("uploaded")
                    || hist.category.eq_ignore_ascii_case("uploads")
                {
                    return ActionResult::fail(
                        "Original .torrent manifest was deleted — re-publish the file from Upload to seed again.",
                    );
                }
                let mag_trim = hist.magnet.trim();
                if is_magnet_uri(mag_trim) && jdir.is_dir() {
                    if let Some(sess) = self.session.read().clone() {
                        let add_res = self.runtime.block_on(sess.add_torrent(
                            AddTorrent::from_url(mag_trim),
                            Some(AddTorrentOptions {
                                paused: false,
                                overwrite: true,
                                output_folder: Some(hist.job_dir.clone()),
                                ..Default::default()
                            }),
                        ));
                        match add_res {
                            Ok(resp) => {
                                if let Some(handle) = resp.into_handle() {
                                    let ih = handle.info_hash().as_string();
                                    let nm = handle.name().unwrap_or_else(|| hist.name.clone());
                                    let now = SystemTime::now()
                                        .duration_since(UNIX_EPOCH)
                                        .map(|d| d.as_secs() as i64)
                                        .unwrap_or(0);
                                    if !self
                                        .jobs
                                        .read()
                                        .iter()
                                        .any(|j| j.info_hash.eq_ignore_ascii_case(&ih))
                                    {
                                        self.jobs.write().push(JobMeta {
                                            id: format!(
                                                "ky_{}",
                                                &uuid::Uuid::new_v4().simple().to_string()[..8]
                                            ),
                                            rqbit_id: Some(handle.id()),
                                            name: nm,
                                            category: hist.category.clone(),
                                            source_uri: hist.magnet.clone(),
                                            torrent_path: String::new(),
                                            info_hash: ih,
                                            job_dir: handle
                                                .output_folder()
                                                .to_string_lossy()
                                                .to_string(),
                                            sequential: false,
                                            super_seeding: false,
                                            dl_limit: "0".to_string(),
                                            ul_limit: "0".to_string(),
                                            user_paused: false,
                                            paused_by_battery: false,
                                            battery_override: false,
                                            created_at: now,
                                            completed_at: now,
                                            manual_seed_override: true,
                                            manual_name: false,
                                            is_upload_owned: false,
                                            notified_complete: true,
                                            notified_error: false,
                                            malware_detected: false,
                                            malware_reason: String::new(),
                                            mw_names_scanned: false,
                                            last_mw_scan: 0,
                                            last_note: "Seeding".to_string(),
                                        });
                                    }
                                    self.persist_queue();
                                    return ActionResult::success("Seeding started");
                                }
                            }
                            Err(e) => return ActionResult::fail(format!("Seed start failed: {e}")),
                        }
                    }
                }
            }
            return ActionResult::fail("Files not found on disk — re-add to seed.");
        };
        let now = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_secs() as i64)
            .unwrap_or(0);
        if !enable {
            if let (Some(sess), Some(id)) = (self.session.read().clone(), tid) {
                if let Some(handle) = sess.get(id.into()) {
                    if let Err(e) = self.runtime.block_on(sess.pause(&handle)) {
                        if !matches!(handle.stats().state, librqbit::TorrentStatsState::Paused) {
                            return ActionResult::fail(format!("Stop seeding failed: {e}"));
                        }
                    }
                    if !matches!(handle.stats().state, librqbit::TorrentStatsState::Paused) {
                        return ActionResult::fail("Stop seeding failed: engine remained active.");
                    }
                }
            }
            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.user_paused = true;
                jm.manual_seed_override = false;
                jm.last_note = "Seeding stopped".to_string();
            }
            self.persist_queue();
            return ActionResult::success("Seeding stopped");
        }
        let (Some(sess), Some(id)) = (self.session.read().clone(), tid) else {
            return ActionResult::fail("Engine session unavailable.");
        };
        if let Some(handle) = sess.get(id.into()) {
            let _ = self.runtime.block_on(sess.unpause(&handle));
            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.user_paused = false;
                jm.manual_seed_override = true;
                jm.completed_at = now;
                jm.last_note = "Seeding".to_string();
            }
            self.persist_queue();
            ActionResult::success("Seeding started")
        } else {
            ActionResult::fail("Torrent handle unavailable.")
        }
    }

    pub fn select_files(&self, job_id: &str, indices: Vec<u32>) -> ActionResult {
        let tid = self
            .jobs
            .read()
            .iter()
            .find(|j| j.id == job_id)
            .and_then(|j| j.rqbit_id);
        let (Some(sess), Some(id)) = (self.session.read().clone(), tid) else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let Some(mgr) = sess.get(id.into()) else {
            return ActionResult::fail("Torrent not found.");
        };
        let set: HashSet<usize> = indices.into_iter().map(|i| i as usize).collect();
        match self.runtime.block_on(sess.update_only_files(&mgr, &set)) {
            Ok(_) => ActionResult::success("Selection updated"),
            Err(e) => ActionResult::fail(format!("File selection error: {e}")),
        }
    }

    /// librqbit fixes a torrent's trackers when it is added, so new ones are applied by
    /// re-attaching the same torrent (same folder, selection and pause state, files kept).
    pub fn add_trackers(&self, job_id: &str, trackers_raw: &str) -> ActionResult {
        let jm = self.jobs.read().iter().find(|j| j.id == job_id).cloned();
        let Some(meta) = jm else {
            return ActionResult::fail("Transfer not found.");
        };
        let cfg = self.settings.read().clone();
        let proxied_or_anon =
            cfg.anonymous_mode || cfg.privacy_mask_ip || !cfg.effective_proxy_url().is_empty();
        let allowed_schemes: &[&str] = if proxied_or_anon {
            &["http", "https"]
        } else {
            &["http", "https", "udp"]
        };
        let wanted: HashSet<String> = trackers_raw
            .split_whitespace()
            .filter(|t| is_safe_endpoint_url(t, allowed_schemes))
            .filter_map(|t| url::Url::parse(t).ok())
            .map(|u| u.to_string())
            .collect();
        if wanted.is_empty() {
            return ActionResult::fail(if proxied_or_anon {
                "No valid HTTP/HTTPS tracker URLs provided (UDP disabled in privacy/proxy mode)"
            } else {
                "No valid tracker URLs provided"
            });
        }
        let (Some(sess), Some(tid)) = (self.session.read().clone(), meta.rqbit_id) else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let Some(handle) = sess.get(tid.into()) else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let Ok((private, bytes)) =
            handle.with_metadata(|m| (m.info.info().private, m.torrent_bytes.clone()))
        else {
            return ActionResult::fail("Wait until the torrent details have loaded.");
        };
        if private {
            return ActionResult::fail("Private torrents only use their own tracker.");
        }

        let existing: HashSet<String> = handle
            .shared()
            .trackers
            .iter()
            .map(|u| u.to_string())
            .collect();
        let added = wanted.difference(&existing).count() as u32;
        if added == 0 {
            return ActionResult::fail("Those trackers are already added.");
        }

        let paused = handle.is_paused();
        let only_files = handle.only_files();
        let output = handle.output_folder().to_string_lossy().to_string();
        drop(handle);

        let attach = |trackers: &HashSet<String>| {
            self.runtime.block_on(sess.add_torrent(
                AddTorrent::from_bytes(bytes.to_vec()),
                Some(AddTorrentOptions {
                    paused,
                    overwrite: true,
                    only_files: only_files.clone(),
                    output_folder: Some(output.clone()),
                    trackers: Some(trackers.iter().cloned().collect()),
                    ..Default::default()
                }),
            ))
        };

        if let Err(e) = self.runtime.block_on(sess.delete(tid.into(), false)) {
            return ActionResult::fail(format!("Could not update trackers: {e}"));
        }
        let all: HashSet<String> = existing.union(&wanted).cloned().collect();
        let mut failure = None;
        let response = match attach(&all) {
            Ok(response) => Some(response),
            Err(e) => match attach(&existing) {
                Ok(rb) => {
                    failure = Some(format!("Could not update trackers: {e}"));
                    Some(rb)
                }
                Err(rb_err) => {
                    failure = Some(format!(
                        "Could not update trackers: {e} (rollback also failed: {rb_err})"
                    ));
                    None
                }
            },
        };
        let new_id = response.and_then(|r| r.into_handle()).map(|h| h.id());
        if let Some(job) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
            job.rqbit_id = new_id;
        }
        self.persist_queue();

        if let Some(msg) = failure {
            return ActionResult::fail(msg);
        }
        self.log("info", &format!("Added {added} tracker(s) to {}", meta.name));
        let mut res = ActionResult::success(format!("Added {added} tracker(s)"));
        res.count = added;
        res
    }

    pub fn get_job_details(&self, job_id: &str) -> JobDetails {
        let Some(jm) = self.jobs.read().iter().find(|j| j.id == job_id).cloned() else {
            return JobDetails {
                ok: false,
                error: Some("Transfer not found.".to_string()),
                id: job_id.to_string(),
                name: String::new(),
                status: String::new(),
                category: String::new(),
                dl_limit: "0".to_string(),
                ul_limit: "0".to_string(),
                sequential: false,
                super_seeding: false,
                info_hash: String::new(),
                magnet: String::new(),
                job_dir: String::new(),
                piece_length: 0,
                num_pieces: 0,
                have_pieces: 0,
                files: Vec::new(),
                peers: Vec::new(),
                trackers: Vec::new(),
            };
        };

        let mut files = Vec::new();
        let mut peers = Vec::new();
        let mut trackers = Vec::new();
        let mut piece_length = 0u64;
        let mut num_pieces = 0u32;
        let mut have_pieces = 0u32;
        let mut status = if jm.user_paused { "paused" } else { "queued" }.to_string();
        let mut name = jm.name.clone();
        let cfg = self.settings.read().clone();
        let proxied_or_anon =
            cfg.anonymous_mode || cfg.privacy_mask_ip || !cfg.effective_proxy_url().is_empty();

        if let (Some(sess), Some(tid)) = (self.session.read().as_ref(), jm.rqbit_id) {
            if let Some(mgr) = sess.get(tid.into()) {
                if !jm.manual_name {
                    if let Some(rn) = mgr.name() {
                        name = rn;
                    }
                }
                let st = mgr.stats();
                status = if st.error.is_some() {
                    "error".to_string()
                } else if st.finished {
                    "complete".to_string()
                } else {
                    match st.state {
                        librqbit::TorrentStatsState::Live => "downloading".to_string(),
                        librqbit::TorrentStatsState::Paused => "paused".to_string(),
                        librqbit::TorrentStatsState::Initializing { .. } => "resolving".to_string(),
                        librqbit::TorrentStatsState::Error => "error".to_string(),
                    }
                };
                if let Some(live) = st.live {
                    have_pieces = live.snapshot.downloaded_and_checked_pieces as u32;
                }

                let only = mgr.only_files();
                let out_dir = mgr.output_folder().to_path_buf();
                let _ = mgr.with_metadata(|meta| {
                    piece_length = meta.lengths().default_piece_length() as u64;
                    num_pieces = meta.lengths().total_pieces();
                    for (idx, fi) in meta.file_infos.iter().enumerate() {
                        let done = st.file_progress.get(idx).copied().unwrap_or(0);
                        let sz = fi.len;
                        let selected = only.as_ref().map(|v| v.contains(&idx)).unwrap_or(true);
                        let rel = fi.relative_filename.to_string_lossy().to_string();
                        let full = safe_job_file_path(&out_dir, &fi.relative_filename)
                            .map(|p| p.to_string_lossy().to_string())
                            .unwrap_or_default();
                        files.push(FileEntry {
                            index: idx as u32,
                            rel,
                            full,
                            size: sz,
                            done,
                            pct: if sz > 0 {
                                ((done as f64 / sz as f64) * 100.0).min(100.0)
                            } else {
                                100.0
                            },
                            selected,
                        });
                    }
                });

                trackers = mgr.shared().trackers.iter().map(|u| u.to_string()).collect();
                if trackers.is_empty() {
                    trackers = filtered_default_trackers(proxied_or_anon);
                }

                if let Some(live) = mgr.live() {
                    let ps = live.per_peer_stats_snapshot(Default::default());
                    for (ip, p) in ps.peers.into_iter().take(60) {
                        peers.push(PeerEntry {
                            ip,
                            client: p
                                .client_name
                                .unwrap_or_else(|| "BitTorrent peer".to_string()),
                            state: p.state.to_string(),
                            conn_kind: p
                                .conn_kind
                                .map(|k| k.to_string())
                                .unwrap_or_else(|| "tcp".to_string()),
                            fetched_bytes: p.counters.fetched_bytes,
                            uploaded_bytes: p.counters.uploaded_bytes,
                            pieces: p.counters.downloaded_and_checked_pieces,
                        });
                    }
                }
            }
        }

        JobDetails {
            ok: true,
            error: None,
            id: jm.id.clone(),
            name: name.clone(),
            status,
            category: jm.category.clone(),
            dl_limit: jm.dl_limit.clone(),
            ul_limit: jm.ul_limit.clone(),
            sequential: jm.sequential,
            super_seeding: jm.super_seeding,
            info_hash: jm.info_hash.clone(),
            magnet: build_canonical_magnet(&jm.info_hash, &name, &trackers),
            job_dir: jm.job_dir.clone(),
            piece_length,
            num_pieces,
            have_pieces,
            files,
            peers,
            trackers,
        }
    }
}
