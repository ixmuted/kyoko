use crate::config::AppSettings;
use crate::engine::{EngineSnapshot, JobSummary};
use std::path::Path;
use std::sync::atomic::Ordering;
use std::sync::OnceLock;
use std::time::Duration;

use super::session::*;

impl KyokoEngine {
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

        let mut missing_reverify_ids: Vec<(String, bool)> = Vec::new();
        let mut prune_deleted_completed_ids: Vec<(String, usize, String)> = Vec::new();
        let mut finished_verify_ids: Vec<String> = Vec::new();
        let mut enforce_pause_tids: Vec<usize> = Vec::new();
        static LAST_MISSING_SCAN: OnceLock<
            std::sync::Mutex<std::collections::HashMap<String, std::time::Instant>>,
        > = OnceLock::new();
        let scan_map = LAST_MISSING_SCAN.get_or_init(|| std::sync::Mutex::new(Default::default()));
        let now_inst = std::time::Instant::now();

        let jobs_snap = self.jobs.read().clone();
        for jm in &jobs_snap {
            let mut status = if !jm.show_verify_status
                && jm.completed_at > 0
                && !jm.is_upload_owned
                && !jm.manual_seed_override
            {
                "complete"
            } else if jm.user_paused || jm.paused_by_battery {
                "paused"
            } else {
                "queued"
            }
            .to_string();
            let mut name = jm.name.clone();
            let mut done_bytes = 0u64;
            let mut total_bytes = 0u64;
            let mut dl_speed = 0u64;
            let mut ul_speed = 0u64;
            let mut peers = 0u32;
            let mut seeders = 0u32;
            let mut eta_seconds = None;
            let mut note = jm.last_note.clone();
            let lower_note = note.to_ascii_lowercase();
            if !jm.show_verify_status
                && (lower_note.starts_with("verifying existing files")
                    || lower_note.starts_with("missing files detected")
                    || lower_note.starts_with("rechecking"))
            {
                note.clear();
            }
            let mut file_count = 0u32;
            let mut uploaded_bytes = 0u64;

            let mut real_name_opt: Option<String> = None;
            if let (Some(sess), Some(tid)) = (sess_opt, jm.rqbit_id) {
                if let Some(mgr) = sess.get(tid.into()) {
                    real_name_opt = mgr.name();
                    if !jm.manual_name {
                        if let Some(ref real_name) = real_name_opt {
                            if !real_name.is_empty()
                                && (name.is_empty() || name.eq_ignore_ascii_case(&jm.info_hash))
                            {
                                name = real_name.clone();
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

                    let now_unix = std::time::SystemTime::now()
                        .duration_since(std::time::UNIX_EPOCH)
                        .map(|d| d.as_secs() as i64)
                        .unwrap_or(0);
                    let past_grace = now_unix.saturating_sub(jm.created_at) >= 10
                        && now_unix.saturating_sub(jm.completed_at) >= 10;
                    if cfg.auto_recheck_missing
                        && !is_initializing
                        && done_bytes > 0
                        && past_grace
                        && st.error.is_none()
                        && !jm.last_note.starts_with("Files missing on disk")
                    {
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
                            let (checked_count, missing_count) = mgr
                                .with_metadata(|m| {
                                    let mut checked = 0usize;
                                    let mut missing = 0usize;
                                    for (idx, fi) in m.file_infos.iter().enumerate() {
                                        let is_sel = selected
                                            .as_ref()
                                            .map(|v| v.contains(&idx))
                                            .unwrap_or(true);
                                        if !is_sel {
                                            continue;
                                        }
                                        let prog = st.file_progress.get(idx).copied().unwrap_or(0);
                                        if prog == 0 {
                                            continue;
                                        }
                                        let Some(full_path) =
                                            safe_job_file_path(&out_dir, &fi.relative_filename)
                                        else {
                                            continue;
                                        };
                                        checked += 1;
                                        let is_missing = match std::fs::metadata(&full_path) {
                                            Ok(md) => fi.len > 0 && md.len() == 0,
                                            Err(_) => true,
                                        };
                                        if is_missing {
                                            missing += 1;
                                        }
                                    }
                                    (checked, missing)
                                })
                                .unwrap_or((0, 0));
                            if missing_count > 0 {
                                let is_seed_job = jm.is_upload_owned || jm.manual_seed_override;
                                let is_completed_download =
                                    (st.finished || jm.completed_at > 0) && !is_seed_job;
                                if is_completed_download {
                                    if checked_count > 0 && missing_count == checked_count {
                                        prune_deleted_completed_ids.push((
                                            jm.id.clone(),
                                            tid,
                                            name.clone(),
                                        ));
                                        continue;
                                    }
                                } else {
                                    missing_reverify_ids.push((jm.id.clone(), is_seed_job));
                                }
                            }
                        }
                    }

                    if let Some(err) = st.error {
                        status = "error".to_string();
                        note = err;
                        if jm.show_verify_status {
                            finished_verify_ids.push(jm.id.clone());
                        }
                    } else if st.finished {
                        if jm.show_verify_status {
                            finished_verify_ids.push(jm.id.clone());
                        }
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
                                let is_paused_state = paused || jm.user_paused || jm.paused_by_battery;
                                if jm.show_verify_status {
                                    status = if is_paused_state {
                                        "paused"
                                    } else {
                                        "resolving"
                                    }
                                    .to_string();
                                    if done_bytes > 0 && note.is_empty() {
                                        note = "Verifying existing files on disk...".to_string();
                                    }
                                } else if jm.completed_at > 0
                                    || jm.is_upload_owned
                                    || jm.manual_seed_override
                                {
                                    let is_seed_job = jm.is_upload_owned || jm.manual_seed_override;
                                    status = if is_seed_job {
                                        if is_paused_state {
                                            "paused"
                                        } else {
                                            "seeding"
                                        }
                                    } else {
                                        "complete"
                                    }
                                    .to_string();
                                } else {
                                    status = if is_paused_state {
                                        "paused"
                                    } else if !jm.disk_name.is_empty() || done_bytes > 0 || !jm.torrent_path.is_empty() {
                                        "downloading"
                                    } else {
                                        "resolving"
                                    }
                                    .to_string();
                                }
                            }
                            librqbit::TorrentStatsState::Paused => {
                                if jm.show_verify_status {
                                    finished_verify_ids.push(jm.id.clone());
                                }
                                status = "paused".to_string();
                            }
                            librqbit::TorrentStatsState::Live => {
                                if jm.show_verify_status {
                                    finished_verify_ids.push(jm.id.clone());
                                }
                                if jm.user_paused || jm.paused_by_battery || jm.malware_detected {
                                    if let Some(tid) = jm.rqbit_id {
                                        enforce_pause_tids.push(tid);
                                    }
                                    status = "paused".to_string();
                                } else {
                                let is_complete_seed = (jm.is_upload_owned || jm.manual_seed_override)
                                    && total_bytes > 0
                                    && done_bytes >= total_bytes;
                                status = if is_complete_seed {
                                    "seeding".to_string()
                                } else {
                                    "downloading".to_string()
                                };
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

            let disk_name = if !jm.disk_name.is_empty() {
                jm.disk_name.clone()
            } else if let Some(rn) = real_name_opt {
                rn
            } else if !jm.manual_name {
                name.clone()
            } else {
                String::new()
            };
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
                disk_name,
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
        let sess_for_bg = sess_guard.clone();
        drop(sess_guard);
        if !enforce_pause_tids.is_empty() {
            if let Some(sess) = sess_for_bg.clone() {
                self.runtime.spawn(async move {
                    for tid in enforce_pause_tids {
                        if let Some(h) = sess.get(tid.into()) {
                            let _ = sess.pause(&h).await;
                        }
                    }
                });
            }
        }
        if !finished_verify_ids.is_empty() {
            let mut note_cleared = false;
            {
                let mut jobs = self.jobs.write();
                for j in jobs.iter_mut() {
                    if finished_verify_ids.iter().any(|id| id == &j.id) {
                        j.show_verify_status = false;
                        if j.last_note.starts_with("Verifying existing files")
                            || j.last_note.starts_with("Missing files detected")
                        {
                            j.last_note.clear();
                            note_cleared = true;
                        }
                    }
                }
            }
            if note_cleared {
                self.persist_queue();
            }
        }
        if !prune_deleted_completed_ids.is_empty() {
            let sess_clone = sess_for_bg;
            let mut pruned_any = false;
            let mut delete_tids = Vec::new();
            for (id, tid, jname) in prune_deleted_completed_ids {
                delete_tids.push(tid);
                let mut jobs = self.jobs.write();
                let before = jobs.len();
                jobs.retain(|j| j.id != id);
                if jobs.len() < before {
                    pruned_any = true;
                    drop(jobs);
                    self.log(
                        "info",
                        &format!("Removed completed transfer from queue (files deleted externally): {jname}"),
                    );
                }
            }
            if let Some(sess) = sess_clone {
                if !delete_tids.is_empty() {
                    self.runtime.spawn(async move {
                        for tid in delete_tids {
                            let _ = sess.delete(tid.into(), false).await;
                        }
                    });
                }
            }
            if pruned_any {
                self.persist_queue();
            }
        }
        if !missing_reverify_ids.is_empty() {
            let in_tokio = tokio::runtime::Handle::try_current().is_ok();
            for (id, is_seed_job) in missing_reverify_ids {
                let note = if is_seed_job {
                    "Files missing on disk"
                } else {
                    "Files missing on disk — tap Resume to re-download missing files"
                };
                if in_tokio {
                    let _ = tokio::task::block_in_place(|| {
                        self.reverify_job_from_disk(&id, Some(note), true)
                    });
                } else {
                    let _ = self.reverify_job_from_disk(&id, Some(note), true);
                }
            }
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
        let should_pause = self.is_low_battery(&cfg);
        let was_paused = self.paused_by_battery.load(Ordering::Relaxed);

        if should_pause {
            self.paused_by_battery.store(true, Ordering::Relaxed);
            let note = format!("Paused: low battery ({clamped}%)");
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
                        &format!("Battery low ({clamped}%). Pausing active transfers."),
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
                &format!("Battery recovered ({clamped}%). Resuming queued transfers."),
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
