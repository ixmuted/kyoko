use crate::engine::{
    filtered_default_trackers, is_kill_switch_blocking_unproxied, safe_job_file_path, ActionResult,
    FileEntry, JobDetails, JobMeta, KyokoEngine, PeerEntry,
};
use crate::security::is_safe_endpoint_url;
use crate::util::{build_canonical_magnet, is_magnet_uri};
use librqbit::{AddTorrent, AddTorrentOptions};
use std::collections::HashSet;
use std::path::Path;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

impl KyokoEngine {
    pub fn add_seed_torrent(
        &self,
        torrent_bytes: Vec<u8>,
        target_path: &Path,
        category: String,
    ) -> ActionResult {
        self.add_seed_torrent_inner(torrent_bytes, target_path, category, false, None)
    }

    pub fn add_seed_torrent_with_path(
        &self,
        torrent_bytes: Vec<u8>,
        target_path: &Path,
        category: String,
        torrent_path: Option<&str>,
    ) -> ActionResult {
        self.add_seed_torrent_inner(torrent_bytes, target_path, category, false, torrent_path)
    }

    fn add_seed_torrent_inner(
        &self,
        torrent_bytes: Vec<u8>,
        target_path: &Path,
        category: String,
        bypass_battery: bool,
        torrent_path: Option<&str>,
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
        let low_bat = self.is_low_battery(&cfg);
        let bat_paused = low_bat && !bypass_battery;
        let bat_level = self.battery_level.load(std::sync::atomic::Ordering::Relaxed);
        let res = self.runtime.block_on(sess.add_torrent(
            AddTorrent::from_bytes(torrent_bytes),
            Some(AddTorrentOptions {
                paused: bat_paused,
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
                        let hist_meta = self
                            .history
                            .read()
                            .iter()
                            .find(|h| {
                                !h.status.eq_ignore_ascii_case("bookmarked")
                                    && !ih.is_empty()
                                    && h.info_hash.eq_ignore_ascii_case(&ih)
                            })
                            .map(|h| (h.name.clone(), h.disk_name.clone()));
                        let (display_nm, disk_name, manual_name) = match hist_meta {
                            Some((h_name, h_disk)) if !h_disk.is_empty() && !h_name.is_empty() && h_name != h_disk => {
                                (h_name, h_disk, true)
                            }
                            _ => (nm.clone(), nm.clone(), false),
                        };
                        self.jobs.write().push(JobMeta {
                            id: format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                            rqbit_id: Some(handle.id()),
                            name: display_nm.clone(),
                            category,
                            source_uri: String::new(),
                            torrent_path: torrent_path.unwrap_or_default().to_string(),
                            info_hash: ih,
                            job_dir: handle.output_folder().to_string_lossy().to_string(),
                            sequential: false,
                            super_seeding: false,
                            dl_limit: "0".to_string(),
                            ul_limit: "0".to_string(),
                            user_paused: false,
                            paused_by_battery: bat_paused,
                            battery_override: low_bat && bypass_battery,
                            created_at: now,
                            completed_at: now,
                            manual_seed_override: false,
                            manual_name,
                            is_upload_owned,
                            notified_complete: true,
                            notified_error: false,
                            malware_detected: false,
                            malware_reason: String::new(),
                            mw_names_scanned: false,
                            last_mw_scan: 0,
                            last_note: if bat_paused {
                                format!("Paused: low battery ({bat_level}%)")
                            } else {
                                "Seeding".to_string()
                            },
                            disk_name,
                            show_verify_status: false,
                        });
                        self.log("info", &format!("Seeding created torrent: {display_nm}"));
                    } else if let Some(existing) = self.jobs.write().iter_mut().find(|j| j.info_hash == ih) {
                        existing.rqbit_id = Some(handle.id());
                        existing.job_dir = handle.output_folder().to_string_lossy().to_string();
                        if let Some(tp) = torrent_path.filter(|s| !s.is_empty()) {
                            existing.torrent_path = tp.to_string();
                        }
                        existing.is_upload_owned = existing.is_upload_owned || is_upload_owned;
                        existing.user_paused = false;
                        existing.paused_by_battery = bat_paused;
                        existing.battery_override = low_bat && bypass_battery;
                        existing.completed_at = now;
                        existing.notified_error = false;
                        existing.show_verify_status = false;
                        existing.last_note = if bat_paused {
                            format!("Paused: low battery ({bat_level}%)")
                        } else {
                            "Seeding".to_string()
                        };
                    }
                    self.persist_queue();
                    if bat_paused {
                        ActionResult::success(format!("Published (paused: low battery {bat_level}%)"))
                    } else {
                        ActionResult::success("Seeding started")
                    }
                } else {
                    ActionResult::fail("Unable to start seeding.")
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
                        let res = self.add_seed_torrent_inner(
                            bytes,
                            target,
                            "Uploads".to_string(),
                            true,
                            Some(&up.torrent_path),
                        );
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
                        "Files were moved or deleted. Use Add again to re-download.",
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
                            let tp_str = mpath.to_string_lossy().to_string();
                            let res = self.add_seed_torrent_inner(bytes, jdir, cat, true, Some(&tp_str));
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
                        "Original .torrent manifest was deleted. Re-publish from Upload to seed again.",
                    );
                }
                let mag_trim = hist.magnet.trim();
                if is_magnet_uri(mag_trim) && jdir.is_dir() {
                    if let Some(sess) = self.session.read().clone() {
                        let timed_res = self.runtime.block_on(async {
                            tokio::time::timeout(
                                Duration::from_secs(20),
                                sess.add_torrent(
                                    AddTorrent::from_url(mag_trim),
                                    Some(AddTorrentOptions {
                                        paused: false,
                                        overwrite: true,
                                        output_folder: Some(hist.job_dir.clone()),
                                        ..Default::default()
                                    }),
                                ),
                            )
                            .await
                        });
                        let add_res = match timed_res {
                            Ok(inner) => inner,
                            Err(_) => {
                                if !self
                                    .jobs
                                    .read()
                                    .iter()
                                    .any(|j| j.info_hash.eq_ignore_ascii_case(&target_hash))
                                {
                                    let orphan_id = sess.with_torrents(|iter| {
                                        for (id, m) in iter {
                                            if m.info_hash()
                                                .as_string()
                                                .eq_ignore_ascii_case(&target_hash)
                                            {
                                                return Some(id);
                                            }
                                        }
                                        None
                                    });
                                    if let Some(oid) = orphan_id {
                                        let _ = self.runtime.block_on(sess.delete(oid.into(), false));
                                    }
                                }
                                return ActionResult::fail(
                                    "Timed out fetching torrent metadata. No peers or seeders found.",
                                );
                            }
                        };
                        match add_res {
                            Ok(resp) => {
                                if let Some(handle) = resp.into_handle() {
                                    let ih = handle.info_hash().as_string();
                                    let real_nm = handle.name().unwrap_or_else(|| hist.name.clone());
                                    let disk_name = if !hist.disk_name.is_empty() {
                                        hist.disk_name.clone()
                                    } else {
                                        real_nm.clone()
                                    };
                                    let keep_manual = !hist.disk_name.is_empty()
                                        && !hist.name.is_empty()
                                        && hist.name != hist.disk_name;
                                    let nm = if keep_manual { hist.name.clone() } else { real_nm };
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
                                            battery_override: self.is_low_battery(&self.settings.read().clone()),
                                            created_at: now,
                                            completed_at: now,
                                            manual_seed_override: true,
                                            manual_name: keep_manual,
                                            is_upload_owned: false,
                                            notified_complete: true,
                                            notified_error: false,
                                            malware_detected: false,
                                            malware_reason: String::new(),
                                            mw_names_scanned: false,
                                            last_mw_scan: 0,
                                            last_note: "Seeding".to_string(),
                                            disk_name,
                                            show_verify_status: false,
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
            return ActionResult::fail("Files not found on disk. Re-add to seed.");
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
            if let Err(e) = self.runtime.block_on(sess.unpause(&handle)) {
                if matches!(handle.stats().state, librqbit::TorrentStatsState::Paused) {
                    return ActionResult::fail(format!("Start seeding failed: {e}"));
                }
            }
            let low_bat = self.is_low_battery(&self.settings.read().clone());
            if let Some(jm) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                jm.user_paused = false;
                jm.paused_by_battery = false;
                jm.battery_override = low_bat;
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
            return ActionResult::fail("Transfer is temporarily unavailable.");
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
            return ActionResult::fail("Transfer is temporarily unavailable.");
        };
        let Some(handle) = sess.get(tid.into()) else {
            return ActionResult::fail("Transfer is temporarily unavailable.");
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
