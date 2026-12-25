use crate::config::HistoryItem;
use crate::engine::{ActionResult, FileEntry, JobDetails, JobMeta, KyokoEngine, PeerEntry};
use crate::util::{build_canonical_magnet, extract_info_hash, extract_magnet_name, parse_batch_inputs, DEFAULT_TRACKERS};
use librqbit::{AddTorrent, AddTorrentOptions};
use std::collections::HashSet;
use std::path::Path;
use std::time::{SystemTime, UNIX_EPOCH};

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

    pub fn add_batch(
        &self,
        raw_text: String,
        torrent_bytes_list: Vec<Vec<u8>>,
        category: String,
        start_paused: bool,
    ) -> ActionResult {
        let cfg = self.settings.read().clone();
        let sess_opt = self.session.read().clone();
        let Some(sess) = sess_opt else {
            return ActionResult::fail("BitTorrent session is initializing.");
        };

        let inputs = parse_batch_inputs(&raw_text);
        let mut added = 0u32;
        let mut skipped = 0u32;
        let mut last_err: Option<String> = None;

        for raw in inputs {
            let uri = if raw.len() == 40 && raw.bytes().all(|b| b.is_ascii_hexdigit()) {
                build_canonical_magnet(&raw, "", &[])
            } else {
                raw
            };
            let is_http = uri.starts_with("http://") || uri.starts_with("https://");
            if is_http {
                if let Err(e) = crate::security::validate_safe_external_url(&uri) {
                    last_err = Some(e);
                    continue;
                }
            } else if !uri.starts_with("magnet:?") {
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
            let paused = start_paused || cfg.start_paused;
            let make_opts = || AddTorrentOptions {
                paused,
                overwrite: cfg.allow_overwrite,
                trackers: if cfg.announce_to_all_trackers {
                    Some(DEFAULT_TRACKERS.iter().map(|s| (*s).to_string()).collect())
                } else {
                    None
                },
                ..Default::default()
            };
            let mut res = self.runtime.block_on(sess.add_torrent(
                AddTorrent::from_url(&uri),
                Some(make_opts()),
            ));
            if res.is_err() && is_http {
                if let Ok((safe_uri, host, addrs)) = crate::security::validate_and_resolve_external_url(&uri) {
                    let mut builder = reqwest::Client::builder();
                    let active_px = crate::search::indexers::current_search_proxy();
                    if !active_px.is_empty() {
                        if let Ok(px) = reqwest::Proxy::all(&active_px) {
                            builder = builder.proxy(px);
                        }
                    }
                    builder = builder
                        .timeout(std::time::Duration::from_secs(12))
                        .user_agent("Kyoko/1.2")
                        .redirect(reqwest::redirect::Policy::custom(|attempt| {
                            if attempt.previous().len() >= 5 {
                                attempt.error("Too many redirects (SSRF guard).")
                            } else if let Err(msg) = crate::security::validate_safe_external_url(attempt.url().as_str()) {
                                attempt.error(msg)
                            } else {
                                attempt.follow()
                            }
                        }));
                    if !host.is_empty() && !addrs.is_empty() && active_px.is_empty() {
                        builder = builder.resolve_to_addrs(&host, &addrs);
                    }
                    if let Ok(c) = builder.build() {
                        if let Ok(resp) = self.runtime.block_on(c.get(&safe_uri).send()) {
                            if resp.status().is_success() {
                                if let Ok(bytes) = self.runtime.block_on(resp.bytes()) {
                                    if bytes.len() > 2 && bytes.len() <= 20 * 1024 * 1024 {
                                        res = self.runtime.block_on(sess.add_torrent(
                                            AddTorrent::from_bytes(bytes.to_vec()),
                                            Some(make_opts()),
                                        ));
                                    }
                                }
                            }
                        }
                    }
                }
            }
            match res {
                Ok(resp) => {
                    if let Some(handle) = resp.into_handle() {
                        let ih = handle.info_hash().as_string();
                        if !self.jobs.read().iter().any(|j| j.info_hash == ih) {
                            let nm = handle
                                .name()
                                .or_else(|| extract_magnet_name(&uri))
                                .unwrap_or_else(|| ih.clone());
                            let cat = self.infer_category(&nm, &category);
                            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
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
                                user_paused: paused,
                                created_at: now,
                                completed_at: 0,
                                manual_seed_override: false,
                                notified_complete: false,
                                notified_error: false,

                                malware_detected: false,

                                malware_reason: String::new(),

                                mw_names_scanned: false,

                                last_mw_scan: 0,
                                last_note: String::new(),
                            });
                            self.log("info", &format!("Added transfer: {nm}"));
                        }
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
            let paused = start_paused || cfg.start_paused;
            let res = self.runtime.block_on(sess.add_torrent(
                AddTorrent::from_bytes(bytes),
                Some(AddTorrentOptions {
                    paused,
                    overwrite: cfg.allow_overwrite,
                    ..Default::default()
                }),
            ));
            match res {
                Ok(resp) => {
                    if let Some(handle) = resp.into_handle() {
                        let ih = handle.info_hash().as_string();
                        if !self.jobs.read().iter().any(|j| j.info_hash == ih) {
                            let nm = handle.name().unwrap_or_else(|| ih.clone());
                            let cat = self.infer_category(&nm, &category);
                            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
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
                                user_paused: paused,
                                created_at: now,
                                completed_at: 0,
                                manual_seed_override: false,
                                notified_complete: false,
                                notified_error: false,

                                malware_detected: false,

                                malware_reason: String::new(),

                                mw_names_scanned: false,

                                last_mw_scan: 0,
                                last_note: String::new(),
                            });
                            self.log("info", &format!("Imported .torrent: {nm}"));
                        }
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
        let mut out = ActionResult::success(if skipped > 0 {
            format!("Added {added}, skipped {skipped} duplicate(s)")
        } else {
            format!("Added {added} transfer(s)")
        });
        out.count = added;
        out
    }

    pub fn pause_job(&self, job_id: &str) -> ActionResult {
        let tid = self.jobs.read().iter().find(|j| j.id == job_id).and_then(|j| j.rqbit_id);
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
            }
            self.persist_queue();
            return ActionResult::success("Paused");
        }
        ActionResult::fail("Transfer handle unavailable.")
    }

    pub fn resume_job(&self, job_id: &str) -> ActionResult {
        let tid = self.jobs.read().iter().find(|j| j.id == job_id).and_then(|j| j.rqbit_id);
        let (Some(sess), Some(id)) = (self.session.read().clone(), tid) else {
            return ActionResult::fail("Transfer handle not found.");
        };
        if let Some(handle) = sess.get(id.into()) {
            if let Err(e) = self.runtime.block_on(sess.unpause(&handle)) {
                return ActionResult::fail(format!("Resume failed: {e}"));
            }
            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.user_paused = false;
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
        let sess_opt = self.session.read().clone();
        let ids: Vec<String> = self
            .jobs
            .read()
            .iter()
            .filter(|j| {
                let allow_seed = j.category.eq_ignore_ascii_case("Uploads") || j.manual_seed_override;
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
        let removed_meta = {
            let mut guard = self.jobs.write();
            if let Some(pos) = guard.iter().position(|j| j.id == job_id) {
                Some(guard.remove(pos))
            } else {
                None
            }
        };
        let Some(jm) = removed_meta else {
            return ActionResult::fail("Transfer not found.");
        };

        if let (Some(sess), Some(tid)) = (self.session.read().clone(), jm.rqbit_id) {
            let _ = self.runtime.block_on(sess.delete(tid.into(), delete_files));
        }

        if !jm.notified_complete {
            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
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
                    note: if delete_files { "Removed (files deleted)" } else { "Removed from queue" }.to_string(),
                },
            );
            let _ = crate::config::save_json_vec(&self.state_dir, "history.json", &*hist);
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

    pub fn bulk_action(&self, sub_action: &str, job_ids: Vec<String>, delete_files: bool) -> ActionResult {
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
        ActionResult::success(if direction == "up" { "Moved up in queue" } else { "Moved down in queue" })
    }

    pub fn force_start(&self, job_id: &str) -> ActionResult {
        let tid = {
            let mut guard = self.jobs.write();
            let Some(jm) = guard.iter_mut().find(|j| j.id == job_id) else {
                return ActionResult::fail("Transfer not found.");
            };
            jm.user_paused = false;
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

    pub fn recheck_job(&self, job_id: &str) -> ActionResult {
        // Re-verify existing files cleanly via librqbit pause/unpause cycle
        let jm = self.jobs.read().iter().find(|j| j.id == job_id).cloned();
        let Some(meta) = jm else {
            return ActionResult::fail("Transfer not found.");
        };
        if let Some(sess) = self.session.read().clone() {
            if let Some(tid) = meta.rqbit_id {
                if let Some(mgr) = sess.get(tid.into()) {
                    let was_paused = meta.user_paused;
                    let _ = self.runtime.block_on(sess.pause(&mgr));
                    std::thread::sleep(std::time::Duration::from_millis(120));
                    if !was_paused {
                        let _ = self.runtime.block_on(sess.unpause(&mgr));
                    }
                    self.log("info", &format!("Piece verification requested for {}", meta.name));
                    return ActionResult::success("Piece recheck triggered");
                }
            }
        }
        ActionResult::fail("Transfer handle unavailable.")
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
                    std::thread::sleep(std::time::Duration::from_millis(120));
                    if !meta.user_paused {
                        let _ = self.runtime.block_on(sess.unpause(&mgr));
                    }
                    self.log("info", &format!("Tracker reannounce triggered for {}", meta.name));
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
        self.log("info", &format!("Super-seeding {} for {}", if state { "ON" } else { "OFF" }, name));
        let mut res = ActionResult::success(if state { "Super-seeding ON" } else { "Super-seeding OFF" });
        res.value_flag = state;
        res
    }

    pub fn add_seed_torrent(&self, torrent_bytes: Vec<u8>, target_path: &std::path::Path, category: String) -> ActionResult {
        let Some(sess) = self.session.read().clone() else {
            return ActionResult::fail("Engine session not initialized.");
        };
        // With an explicit folder librqbit adds no sub-folder: a shared folder is its own
        // output folder, a shared file lives in its parent.
        let base = if target_path.is_dir() { Some(target_path) } else { target_path.parent() };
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
                    let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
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
                            created_at: now,
                            completed_at: now,
                            manual_seed_override: false,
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
                .find(|u| !target_hash.is_empty() && u.info_hash.to_ascii_lowercase() == target_hash)
                .cloned();
            if let Some(up) = upload_match {
                let tpath = std::path::Path::new(&up.torrent_path);
                let target = std::path::Path::new(&up.target_path);
                if tpath.is_file() && target.exists() {
                    if let Ok(bytes) = std::fs::read(tpath) {
                        let res = self.add_seed_torrent(bytes, target, "Uploads".to_string());
                        if res.ok {
                            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
                            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.info_hash.to_ascii_lowercase() == target_hash) {
                                jm.manual_seed_override = true;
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
                .find(|h| !target_hash.is_empty() && h.info_hash.to_ascii_lowercase() == target_hash)
                .cloned();
            if let Some(hist) = hist_match {
                let jdir = std::path::Path::new(&hist.job_dir);
                if !jdir.exists() {
                    return ActionResult::fail("Files were moved or deleted — use Add again to re-download.");
                }
                // Prefer the local .torrent manifest so published torrents can re-seed immediately even with 0 peers.
                let created_dir = self.state_dir.join("created_torrents");
                let safe_fn: String = hist
                    .name
                    .chars()
                    .map(|c| if c.is_ascii_alphanumeric() || matches!(c, '.' | '_' | '-' | ' ') { c } else { '_' })
                    .collect::<String>()
                    .trim()
                    .to_string();
                let manifest_candidates = [
                    created_dir.join(format!("{target_hash}.torrent")),
                    created_dir.join(format!("{safe_fn}.torrent")),
                ];
                for mpath in &manifest_candidates {
                    if mpath.is_file() {
                        if let Ok(bytes) = std::fs::read(mpath) {
                            let cat = if hist.category.is_empty() { "Uploads".to_string() } else { hist.category.clone() };
                            let res = self.add_seed_torrent(bytes, jdir, cat);
                            if res.ok {
                                let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
                                if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.info_hash.to_ascii_lowercase() == target_hash) {
                                    jm.manual_seed_override = true;
                                    jm.completed_at = now;
                                }
                                self.persist_queue();
                            }
                            return res;
                        }
                    }
                }
                if hist.status.eq_ignore_ascii_case("uploaded") || hist.category.eq_ignore_ascii_case("uploads") {
                    return ActionResult::fail("Original .torrent manifest was deleted — re-publish the file from Upload to seed again.");
                }
                if !hist.magnet.trim().is_empty() && jdir.is_dir() {
                    if let Some(sess) = self.session.read().clone() {
                        let add_res = self.runtime.block_on(sess.add_torrent(
                            AddTorrent::from_url(hist.magnet.trim()),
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
                                    let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
                                    if !self.jobs.read().iter().any(|j| j.info_hash.eq_ignore_ascii_case(&ih)) {
                                        self.jobs.write().push(JobMeta {
                                            id: format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                                            rqbit_id: Some(handle.id()),
                                            name: nm,
                                            category: hist.category.clone(),
                                            source_uri: hist.magnet.clone(),
                                            torrent_path: String::new(),
                                            info_hash: ih,
                                            job_dir: handle.output_folder().to_string_lossy().to_string(),
                                            sequential: false,
                                            super_seeding: false,
                                            dl_limit: "0".to_string(),
                                            ul_limit: "0".to_string(),
                                            user_paused: false,
                                            created_at: now,
                                            completed_at: now,
                                            manual_seed_override: true,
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
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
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
        let tid = self.jobs.read().iter().find(|j| j.id == job_id).and_then(|j| j.rqbit_id);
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
        let wanted: HashSet<String> = trackers_raw
            .split_whitespace()
            .filter_map(|t| url::Url::parse(t).ok())
            .filter(|u| matches!(u.scheme(), "http" | "https" | "udp") && u.host_str().is_some())
            .map(|u| u.to_string())
            .collect();
        if wanted.is_empty() {
            return ActionResult::fail("No valid tracker URLs provided");
        }
        let (Some(sess), Some(tid)) = (self.session.read().clone(), meta.rqbit_id) else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let Some(handle) = sess.get(tid.into()) else {
            return ActionResult::fail("Transfer handle unavailable.");
        };
        let Ok((private, bytes)) = handle.with_metadata(|m| (m.info.info().private, m.torrent_bytes.clone())) else {
            return ActionResult::fail("Wait until the torrent details have loaded.");
        };
        if private {
            return ActionResult::fail("Private torrents only use their own tracker.");
        }

        let existing: HashSet<String> = handle.shared().trackers.iter().map(|u| u.to_string()).collect();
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
            Err(e) => {
                failure = Some(e.to_string());
                attach(&existing).ok()
            }
        };
        let new_id = response.and_then(|r| r.into_handle()).map(|h| h.id());
        if let Some(job) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
            job.rqbit_id = new_id;
        }
        self.persist_queue();

        if let Some(e) = failure {
            return ActionResult::fail(format!("Could not update trackers: {e}"));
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

        if let (Some(sess), Some(tid)) = (self.session.read().as_ref(), jm.rqbit_id) {
            if let Some(mgr) = sess.get(tid.into()) {
                if let Some(rn) = mgr.name() {
                    name = rn;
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
                        let full = Path::new(&out_dir).join(&fi.relative_filename).to_string_lossy().to_string();
                        files.push(FileEntry {
                            index: idx as u32,
                            rel,
                            full,
                            size: sz,
                            done,
                            pct: if sz > 0 { ((done as f64 / sz as f64) * 100.0).min(100.0) } else { 100.0 },
                            selected,
                        });
                    }
                });

                trackers = mgr.shared().trackers.iter().map(|u| u.to_string()).collect();
                if trackers.is_empty() {
                    trackers = DEFAULT_TRACKERS.iter().map(|s| (*s).to_string()).collect();
                }

                if let Some(live) = mgr.live() {
                    let ps = live.per_peer_stats_snapshot(Default::default());
                    for (ip, p) in ps.peers.into_iter().take(60) {
                        peers.push(PeerEntry {
                            ip,
                            client: p.client_name.unwrap_or_else(|| "BitTorrent peer".to_string()),
                            state: p.state.to_string(),
                            conn_kind: p.conn_kind.map(|k| k.to_string()).unwrap_or_else(|| "tcp".to_string()),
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
