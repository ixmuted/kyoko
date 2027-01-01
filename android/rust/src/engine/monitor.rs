use crate::config::HistoryItem;
use crate::engine::{safe_job_file_path, KyokoEngine};
use crate::search::custom::fetch_custom_url_with_policy;
use crate::util::build_canonical_magnet;
use regex::RegexBuilder;
use std::path::{Path, PathBuf};
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn current_local_hhmm() -> Option<(u32, u32)> {
    unsafe {
        let mut t: libc::time_t = 0;
        libc::time(&mut t);
        let mut tm: libc::tm = std::mem::zeroed();
        if libc::localtime_r(&t, &mut tm).is_null() {
            return None;
        }
        Some((tm.tm_hour.clamp(0, 23) as u32, tm.tm_min.clamp(0, 59) as u32))
    }
}

fn parse_hhmm(s: &str) -> Option<u32> {
    let (h, m) = s.trim().split_once(':')?;
    let hh: u32 = h.parse().ok()?;
    let mm: u32 = m.parse().ok()?;
    if hh <= 23 && mm <= 59 { Some(hh * 60 + mm) } else { None }
}

fn is_in_alt_schedule(start_s: &str, end_s: &str) -> bool {
    let Some((h, m)) = current_local_hhmm() else { return false; };
    let (Some(start), Some(end)) = (parse_hhmm(start_s), parse_hhmm(end_s)) else { return false; };
    let now_m = h * 60 + m;
    if start <= end {
        now_m >= start && now_m < end
    } else {
        now_m >= start || now_m < end
    }
}

const RSS_REGEX_SIZE_LIMIT: usize = 64 * 1024;

async fn check_proxy_reachable(eff_px: &str) -> bool {
    if eff_px.is_empty() {
        return false;
    }
    let Ok(u) = url::Url::parse(eff_px) else {
        return false;
    };
    let Some(host) = u.host_str() else {
        return false;
    };
    let clean_host = host.trim_matches(|c| c == '[' || c == ']').to_string();
    let port = u.port_or_known_default().unwrap_or(9050);
    let lookup_res = tokio::time::timeout(
        Duration::from_millis(1200),
        tokio::net::lookup_host((clean_host.as_str(), port)),
    )
    .await;
    let Ok(Ok(addrs)) = lookup_res else {
        return false;
    };
    for addr in addrs.take(4) {
        if let Ok(Ok(_stream)) = tokio::time::timeout(
            Duration::from_millis(1200),
            tokio::net::TcpStream::connect(addr),
        )
        .await
        {
            return true;
        }
    }
    false
}

fn collect_job_actual_files(core: &KyokoEngine, rq_opt: Option<usize>) -> Vec<PathBuf> {
    let sess_opt = core.session.read().clone();
    let (Some(sess), Some(rq_id)) = (sess_opt, rq_opt) else {
        return Vec::new();
    };
    let Some(h) = sess.get(rq_id.into()) else {
        return Vec::new();
    };
    let out_dir = h.output_folder().to_path_buf();
    h.with_metadata(|m| {
        m.file_infos
            .iter()
            .filter_map(|fi| safe_job_file_path(&out_dir, &fi.relative_filename))
            .filter(|p| p.exists())
            .collect()
    })
    .unwrap_or_default()
}

pub fn spawn_monitor(core: Arc<KyokoEngine>) {
    let worker = Arc::clone(&core);
    core.runtime.spawn(async move {
        let core = worker;
        let mut rss_elapsed = 0u64;
        let mut guard_elapsed = 0u64;
        let mut interval = tokio::time::interval(Duration::from_secs(1));

        loop {
            interval.tick().await;
            if core.shutdown_flag.load(Ordering::Relaxed) {
                break;
            }

            let cfg = core.settings.read().clone();

            // Enforce Scheduled alt speed window (every 15s)
            if cfg.alt_schedule_enabled && (guard_elapsed == 0 || guard_elapsed % 15 == 0) {
                let want_alt = is_in_alt_schedule(&cfg.alt_schedule_start, &cfg.alt_schedule_end);
                if want_alt != cfg.alt_speed_enabled {
                    let mut updated = cfg.clone();
                    updated.alt_speed_enabled = want_alt;
                    *core.settings.write() = updated;
                    core.apply_runtime_limits();
                }
            }

            // Refresh storage_used off the async runtime every 15s (and on the first tick).
            if guard_elapsed == 0 || guard_elapsed % 15 == 0 {
                let dl_dir = PathBuf::from(&cfg.download_dir);
                let cache = Arc::clone(&core.storage_used_cache);
                if let Ok(bytes) = tokio::task::spawn_blocking(move || {
                    crate::engine::stats::scan_dir_bytes(&dl_dir, 10_000)
                })
                .await
                {
                    cache.store(bytes, Ordering::Relaxed);
                }
            }

            let snap = core.build_snapshot();

            // Update 60-sample sparklines & peak DL
            {
                let mut dl_sp = core.dl_sparkline.write();
                if dl_sp.len() >= 60 {
                    dl_sp.pop_front();
                }
                dl_sp.push_back(snap.agg_dl);

                let mut ul_sp = core.ul_sparkline.write();
                if ul_sp.len() >= 60 {
                    ul_sp.pop_front();
                }
                ul_sp.push_back(snap.agg_ul);

                let prev_peak = core.peak_dl.load(Ordering::Relaxed);
                if snap.agg_dl > prev_peak {
                    core.peak_dl.store(snap.agg_dl, Ordering::Relaxed);
                }
            }

            // Detect completion / error events + enforce seed_ratio / seed_time auto-stop
            let mut completed_events = Vec::new();
            let mut error_events = Vec::new();
            let mut auto_pause_ids = Vec::new();
            let now = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map(|d| d.as_secs() as i64)
                .unwrap_or(0);

            {
                let mut jobs_w = core.jobs.write();
                for jsum in &snap.jobs {
                    if let Some(jm) = jobs_w.iter_mut().find(|m| m.id == jsum.id) {
                        if !jm.manual_name {
                            jm.name = jsum.name.clone();
                        }
                        let is_finished = jsum.status == "complete" || jsum.status == "seeding";
                        if is_finished && jm.completed_at == 0 {
                            jm.completed_at = now;
                        }
                        if is_finished && !jm.notified_complete {
                            jm.notified_complete = true;
                            completed_events.push((
                                jm.id.clone(),
                                jm.rqbit_id,
                                jm.name.clone(),
                                jm.job_dir.clone(),
                                jsum.clone(),
                            ));
                        }
                        if jsum.status == "error" && !jm.notified_error {
                            jm.notified_error = true;
                            error_events.push((
                                jm.id.clone(),
                                jm.name.clone(),
                                jsum.note.clone(),
                            ));
                        }
                        if is_finished {
                            let allow_seed = jm.is_upload_owned || jm.manual_seed_override;
                            if !allow_seed {
                                // Strictly block background seeding for completed downloads, retrying
                                // even if user_paused is already set while the live handle still reports seeding.
                                if !jm.user_paused || jsum.status == "seeding" {
                                    auto_pause_ids.push(jm.id.clone());
                                }
                            } else if !jm.user_paused {
                                let seed_start = if jm.completed_at > 0 {
                                    jm.completed_at
                                } else {
                                    jm.created_at
                                };
                                if !jm.manual_seed_override
                                    && cfg.seed_ratio > 0.0
                                    && jsum.ratio >= cfg.seed_ratio
                                {
                                    jm.manual_seed_override = false;
                                    auto_pause_ids.push(jm.id.clone());
                                } else if cfg.seed_time > 0
                                    && (now - seed_start) >= (cfg.seed_time as i64 * 60)
                                {
                                    jm.manual_seed_override = false;
                                    auto_pause_ids.push(jm.id.clone());
                                }
                            }
                        }
                    }
                }
            }

            if !completed_events.is_empty() {
                if cfg.security_protection_level != "off" {
                    let mut files_to_harden = Vec::new();
                    let mut final_scans = Vec::new();
                    for (jid, rq_opt, name, _, _) in &completed_events {
                        if core
                            .jobs
                            .read()
                            .iter()
                            .any(|j| j.id == *jid && j.is_upload_owned)
                        {
                            continue;
                        }
                        let actual = collect_job_actual_files(&core, *rq_opt);
                        if !actual.is_empty() {
                            files_to_harden.extend(actual.clone());
                            if cfg.malware_guard {
                                final_scans.push((jid.clone(), *rq_opt, name.clone(), actual));
                            }
                        }
                    }
                    if !files_to_harden.is_empty() {
                        let _ = tokio::task::spawn_blocking(move || {
                            harden_downloaded_files(&files_to_harden);
                        })
                        .await;
                    }
                    if !final_scans.is_empty() {
                        let magic_scan = cfg.malware_magic_scan;
                        let deep_scan = cfg.deep_content_scan;
                        let blocked_exts = cfg.blocked_extensions.clone();
                        let prot_level = cfg.security_protection_level.clone();
                        let online_hash = cfg.online_hash_reputation
                            && !cfg.anonymous_mode
                            && !cfg.privacy_kill_switch;
                        let vt_key = cfg.virustotal_api_key.trim().to_string();
                        let mb_key = cfg.malwarebazaar_api_key.trim().to_string();
                        let proxy_url = cfg.effective_proxy_url();
                        let sess_opt = core.session.read().clone();
                        let mut flagged_done = false;
                        for (jid, rq_opt, jname, actual) in final_scans {
                            let already = core
                                .jobs
                                .read()
                                .iter()
                                .any(|j| j.id == jid && j.malware_detected);
                            if already {
                                continue;
                            }
                            let lvl_c = prot_level.clone();
                            let blk_c = blocked_exts.clone();
                            let files_for_q = actual.clone();
                            if let Ok((mut res, digests)) = tokio::task::spawn_blocking(move || {
                                crate::security::scan_files_security_full(
                                    &actual,
                                    &jname,
                                    "",
                                    &blk_c,
                                    magic_scan,
                                    deep_scan,
                                    &lvl_c,
                                    online_hash,
                                )
                            })
                            .await
                            {
                                if res.ok && online_hash && !digests.is_empty() {
                                    let (rep_engines, rep_hits) = crate::uniffi_api::lookup_hashes_reputation_async(
                                        &digests,
                                        &vt_key,
                                        &mb_key,
                                        &proxy_url,
                                    )
                                    .await;
                                    crate::uniffi_api::merge_reputation_into_result(
                                        &mut res,
                                        rep_engines,
                                        rep_hits,
                                    );
                                }
                                if res.ok && res.risk == "high" {
                                    let reason = res
                                        .findings
                                        .first()
                                        .map(|f| f.reason.clone())
                                        .unwrap_or_else(|| {
                                            "High-risk malware indicator".to_string()
                                        });
                                    let flagged_files: Vec<String> = res
                                        .findings
                                        .iter()
                                        .map(|f| f.file.clone())
                                        .filter(|s| !s.is_empty())
                                        .collect();
                                    if let (Some(sess), Some(rq_id)) = (&sess_opt, rq_opt) {
                                        if let Some(h) = sess.get(rq_id.into()) {
                                            let _ = sess.pause(&h).await;
                                        }
                                    }
                                    let q_dir = crate::security::deep_inspect::quarantine_threat_files(
                                        &files_for_q,
                                        &core.state_dir,
                                        &flagged_files,
                                        &reason,
                                    );
                                    if let Some(jm) =
                                        core.jobs.write().iter_mut().find(|j| j.id == jid)
                                    {
                                        jm.malware_detected = true;
                                        jm.malware_reason = reason.clone();
                                        jm.user_paused = true;
                                        jm.last_note = if q_dir.is_some() {
                                            format!("Malware quarantined: {reason}")
                                        } else {
                                            format!("Malware detected: {reason}")
                                        };
                                        flagged_done = true;
                                    }
                                    core.log(
                                        "err",
                                        &format!(
                                            "Safety scan flagged completed download: {reason}"
                                        ),
                                    );
                                }
                            }
                        }
                        if flagged_done {
                            core.persist_queue();
                        }
                    }
                }
                if !cfg.ephemeral_mode {
                    let cache_dir = core.state_dir.join("torrent_cache");
                    let _ = std::fs::create_dir_all(&cache_dir);
                    if let Some(sess) = core.session.read().clone() {
                        for (_, rq_opt, _, _, jsum) in &completed_events {
                            let ih_low = jsum.info_hash.trim().to_ascii_lowercase();
                            if ih_low.is_empty() {
                                continue;
                            }
                            let cpath = cache_dir.join(format!("{ih_low}.torrent"));
                            if cpath.is_file() {
                                continue;
                            }
                            if let Some(rq_id) = rq_opt {
                                if let Some(h) = sess.get((*rq_id).into()) {
                                    if let Ok(raw) = h.with_metadata(|m| m.torrent_bytes.clone()) {
                                        if !raw.is_empty() {
                                            let _ = std::fs::write(&cpath, &raw);
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                let mut hist = core.history.write();
                for (jid, _, name, out_dir, jsum) in &completed_events {
                    let prev_disk_name = hist
                        .iter()
                        .find(|existing| {
                            existing.status != "bookmarked"
                                && (existing.id == *jid
                                    || (!jsum.info_hash.is_empty()
                                        && existing.info_hash.eq_ignore_ascii_case(&jsum.info_hash)))
                                && !existing.disk_name.is_empty()
                        })
                        .map(|e| e.disk_name.clone())
                        .or_else(|| {
                            if !jsum.disk_name.is_empty() {
                                Some(jsum.disk_name.clone())
                            } else {
                                None
                            }
                        })
                        .unwrap_or_else(|| name.clone());
                    hist.retain(|existing| {
                        existing.status == "bookmarked"
                            || !(existing.id == *jid
                                || (!jsum.info_hash.is_empty()
                                    && existing.info_hash.eq_ignore_ascii_case(&jsum.info_hash)))
                    });
                    let (non_bm_count, _) = crate::config::count_history_and_bookmarks(&hist);
                    if non_bm_count >= crate::config::MAX_HISTORY_ENTRIES {
                        core.log(
                            "warn",
                            "History limit reached (100,000). Delete older items to record new completions.",
                        );
                        continue;
                    }
                    hist.insert(
                        0,
                        HistoryItem {
                            id: jid.clone(),
                            name: name.clone(),
                            category: jsum.category.clone(),
                            status: "complete".to_string(),
                            total_bytes: jsum.total_bytes,
                            done_bytes: jsum.done_bytes,
                            info_hash: jsum.info_hash.clone(),
                            magnet: build_canonical_magnet(
                                &jsum.info_hash,
                                if !prev_disk_name.is_empty() { &prev_disk_name } else { name },
                                &[],
                            ),
                            job_dir: out_dir.clone(),
                            added_at: jsum.created_at,
                            finished_at: now,
                            note: "Completed".to_string(),
                            disk_name: prev_disk_name,
                        },
                    );
                }
                core.save_history_if_persistent(&hist);
            }

            if !auto_pause_ids.is_empty() {
                let sess_opt = core.session.read().clone();
                let mut paused_any = false;
                for id in auto_pause_ids {
                    let tid = core
                        .jobs
                        .read()
                        .iter()
                        .find(|j| j.id == id)
                        .and_then(|j| j.rqbit_id);
                    if let (Some(sess), Some(rq_id)) = (&sess_opt, tid) {
                        if let Some(handle) = sess.get(rq_id.into()) {
                            let pause_res = if matches!(
                                handle.stats().state,
                                librqbit::TorrentStatsState::Paused
                            ) {
                                Ok(())
                            } else {
                                sess.pause(&handle).await
                            };
                            match pause_res {
                                Ok(()) => {
                                    if let Some(jm) =
                                        core.jobs.write().iter_mut().find(|j| j.id == id)
                                    {
                                        jm.user_paused = true;
                                    }
                                    paused_any = true;
                                }
                                Err(e) => {
                                    core.log(
                                        "warn",
                                        &format!("Auto-stop seeding retry pending for {id}: {e}"),
                                    );
                                }
                            }
                        }
                    }
                }
                if paused_any {
                    core.persist_queue();
                }
            }

            // Daily data tracking via monotonic session counters (resets every UTC day)
            guard_elapsed += 1;
            let day_num = (now.max(0) as u64) / 86_400;
            if core.daily_data_day.load(Ordering::Relaxed) != day_num {
                core.daily_data_day.store(day_num, Ordering::Relaxed);
                core.daily_data_used.store(0, Ordering::Relaxed);
            }
            if let Some(sess) = core.session.read().clone() {
                let s = sess.stats_snapshot();
                let cur_total = s
                    .counters
                    .fetched_bytes
                    .saturating_add(s.counters.uploaded_bytes);
                let prev_total = core
                    .last_total_transferred
                    .swap(cur_total, Ordering::Relaxed);
                if cur_total > prev_total && prev_total > 0 {
                    core.daily_data_used
                        .fetch_add(cur_total - prev_total, Ordering::Relaxed);
                } else if cur_total > 0 && prev_total == 0 {
                    core.daily_data_used
                        .fetch_add(cur_total, Ordering::Relaxed);
                }
            }

            let mut guard_pause_reason: Option<String> = None;
            let daily_lim = crate::config::parse_size_limit_bytes(&cfg.daily_data_limit);
            if daily_lim > 0 && core.daily_data_used.load(Ordering::Relaxed) >= daily_lim {
                guard_pause_reason =
                    Some(format!("Daily data limit reached ({})", cfg.daily_data_limit));
            }
            if guard_pause_reason.is_none() && guard_elapsed % 10 == 0 {
                let stor_lim = crate::config::parse_size_limit_bytes(&cfg.max_storage_limit);
                if stor_lim > 0 && snap.storage_used >= stor_lim {
                    guard_pause_reason = Some(format!(
                        "Maximum storage limit reached ({})",
                        cfg.max_storage_limit
                    ));
                }
            }
            let ks_armed = (cfg.privacy_mask_ip || cfg.anonymous_mode) && cfg.privacy_kill_switch;
            let mut ks_tripped_now = false;
            if ks_armed && guard_elapsed % 5 == 0 {
                let eff_px = cfg.effective_proxy_url();
                let reachable = check_proxy_reachable(&eff_px).await;
                if !reachable {
                    ks_tripped_now = true;
                    core.kill_switch_tripped.store(true, Ordering::Relaxed);
                    if guard_pause_reason.is_none() {
                        guard_pause_reason = Some(
                            "Proxy Kill-Switch: proxy unreachable. Transfers paused.".to_string(),
                        );
                    }
                } else {
                    core.kill_switch_tripped.store(false, Ordering::Relaxed);
                }
            } else if !ks_armed {
                core.kill_switch_tripped.store(false, Ordering::Relaxed);
            }

            if let Some(reason) = guard_pause_reason {
                let sess_opt = core.session.read().clone();
                let mut paused_any = false;
                if let Some(ref sess) = sess_opt {
                    let active_ids: Vec<(String, usize)> = core
                        .jobs
                        .read()
                        .iter()
                        .filter_map(|j| {
                            if !j.user_paused && !j.malware_detected {
                                j.rqbit_id.map(|r| (j.id.clone(), r))
                            } else {
                                None
                            }
                        })
                        .collect();
                    for (jid, rq_id) in active_ids {
                        if let Some(h) = sess.get(rq_id.into()) {
                            let _ = sess.pause(&h).await;
                        }
                        if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                            jm.user_paused = true;
                            jm.last_note = reason.clone();
                            paused_any = true;
                        }
                    }
                }
                if paused_any || ks_tripped_now {
                    core.persist_queue();
                }
            }

            // Live malware protection: scan torrent's own file names + disk magic bytes off the runtime
            let strict_shield = cfg.security_protection_level == "strict";
            if cfg.malware_guard && cfg.security_protection_level != "off" && guard_elapsed % 3 == 0
            {
                let sess_opt = core.session.read().clone();
                let candidates: Vec<(String, Option<usize>, String, bool, i64)> = core
                    .jobs
                    .read()
                    .iter()
                    .filter_map(|j| {
                        if !j.malware_detected && !j.user_paused && !j.is_upload_owned {
                            Some((
                                j.id.clone(),
                                j.rqbit_id,
                                j.name.clone(),
                                j.mw_names_scanned,
                                j.last_mw_scan,
                            ))
                        } else {
                            None
                        }
                    })
                    .collect();
                let mut flagged_any = false;
                for (jid, rq_opt, jname, names_scanned, last_scan) in candidates {
                    let mut detected_reason: Option<String> = None;
                    if !names_scanned {
                        if let (Some(sess), Some(rq_id)) = (&sess_opt, rq_opt) {
                            if let Some(h) = sess.get(rq_id.into()) {
                                let fnames: Vec<String> = h
                                    .with_metadata(|m| {
                                        m.file_infos
                                            .iter()
                                            .map(|fi| {
                                                fi.relative_filename.to_string_lossy().to_string()
                                            })
                                            .collect()
                                    })
                                    .unwrap_or_default();
                                if !fnames.is_empty() {
                                    if let Some(jm) =
                                        core.jobs.write().iter_mut().find(|j| j.id == jid)
                                    {
                                        jm.mw_names_scanned = true;
                                    }
                                    let (risk, reason) = crate::security::scan_filenames_security(
                                        &fnames,
                                        &cfg.blocked_extensions,
                                        strict_shield,
                                    );
                                    if risk == "high" {
                                        detected_reason = Some(reason);
                                    }
                                }
                            }
                        }
                    }
                    let mut flagged_files_live: Vec<String> = Vec::new();
                    let mut disk_files_live: Vec<std::path::PathBuf> = Vec::new();
                    if detected_reason.is_none() && (now - last_scan >= 6) {
                        let actual_files = collect_job_actual_files(&core, rq_opt);
                        if !actual_files.is_empty() {
                            if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                                jm.last_mw_scan = now;
                            }
                            let magic_scan = cfg.malware_magic_scan;
                            let deep_scan = cfg.deep_content_scan;
                            let blocked_exts = cfg.blocked_extensions.clone();
                            let prot_level = cfg.security_protection_level.clone();
                            let jname_clone = jname.clone();
                            disk_files_live = actual_files.clone();
                            if let Ok((res, _)) = tokio::task::spawn_blocking(move || {
                                crate::security::scan_files_security_full(
                                    &actual_files,
                                    &jname_clone,
                                    "",
                                    &blocked_exts,
                                    magic_scan,
                                    deep_scan,
                                    &prot_level,
                                    false,
                                )
                            })
                            .await
                            {
                                if res.ok && res.risk == "high" {
                                    let reason = res
                                        .findings
                                        .first()
                                        .map(|f| f.reason.clone())
                                        .unwrap_or_else(|| {
                                            "High-risk malware indicator".to_string()
                                        });
                                    flagged_files_live = res
                                        .findings
                                        .iter()
                                        .map(|f| f.file.clone())
                                        .filter(|s| !s.is_empty())
                                        .collect();
                                    detected_reason = Some(reason);
                                }
                            }
                        }
                    }
                    if let Some(reason) = detected_reason {
                        if let (Some(sess), Some(rq_id)) = (&sess_opt, rq_opt) {
                            if let Some(h) = sess.get(rq_id.into()) {
                                let _ = sess.pause(&h).await;
                            }
                        }
                        let q_dir = if !disk_files_live.is_empty() {
                            crate::security::deep_inspect::quarantine_threat_files(
                                &disk_files_live,
                                &core.state_dir,
                                &flagged_files_live,
                                &reason,
                            )
                        } else {
                            None
                        };
                        if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                            jm.malware_detected = true;
                            jm.malware_reason = reason.clone();
                            jm.user_paused = true;
                            jm.last_note = if q_dir.is_some() {
                                format!("Malware quarantined: {reason}")
                            } else {
                                format!("Malware detected: {reason}")
                            };
                            flagged_any = true;
                        }
                        core.log(
                            "err",
                            &format!("Malware detected. Transfer paused: {reason}"),
                        );
                    }
                }
                if flagged_any {
                    core.persist_queue();
                }
            }

            core.apply_runtime_limits();

            if let Some(cb) = core.listener.read().clone() {
                cb.on_snapshot(snap.clone());
                for (jid, _, name, out_dir, _) in completed_events {
                    cb.on_transfer_completed(jid, name, out_dir);
                }
                for (jid, name, err) in error_events {
                    cb.on_transfer_error(jid, name, err);
                }
            }

            // Periodic RSS poll
            rss_elapsed += 1;
            let poll_secs = (cfg.rss_poll_minutes.max(1) as u64) * 60;
            if rss_elapsed >= poll_secs && !cfg.rss_feeds.is_empty() {
                rss_elapsed = 0;
                let feeds = cfg.rss_feeds.clone();
                let c2 = Arc::clone(&core);
                tokio::spawn(async move {
                    poll_rss_list(&c2, feeds).await;
                });
            }
        }
    });
}

pub async fn poll_rss_list(core: &KyokoEngine, feeds: Vec<crate::config::RssFeed>) -> u32 {
    {
        let cfg = core.settings.read().clone();
        if core.kill_switch_tripped.load(Ordering::Relaxed)
            || crate::engine::is_kill_switch_blocking_unproxied(&cfg)
        {
            return 0;
        }
    }
    let mut queued = 0u32;
    for feed in feeds {
        if !feed.enabled || feed.url.trim().is_empty() {
            continue;
        }
        let rss_policy = {
            let s = core.settings.read();
            crate::security::SsrfPolicy {
                allow_lan: s.allow_lan_indexers,
                allow_loopback: s.allow_loopback_indexers,
            }
        };
                    let Ok(items) = fetch_custom_url_with_policy(&feed.url, "", rss_policy).await else {
            continue;
        };
        let rx = if feed.filter_regex.trim().is_empty() {
            None
        } else {
            RegexBuilder::new(feed.filter_regex.trim())
                .size_limit(RSS_REGEX_SIZE_LIMIT)
                .dfa_size_limit(RSS_REGEX_SIZE_LIMIT)
                .build()
                .ok()
        };
        for item in items.into_iter().take(15) {
            if let Some(ref re) = rx {
                if !re.is_match(&item.name) {
                    continue;
                }
            }
            if item.magnet.trim().is_empty() {
                continue;
            }
            let r = core
                .add_batch_async(item.magnet, vec![], feed.category.clone(), false)
                .await;
            queued += r.count;
        }
    }
    queued
}

#[cfg(unix)]
fn harden_downloaded_files(files: &[PathBuf]) {
    use std::os::unix::fs::PermissionsExt;
    for path in files {
        let Ok(meta) = std::fs::symlink_metadata(path) else {
            continue;
        };
        if meta.file_type().is_symlink() || !meta.is_file() {
            continue;
        }
        let mode = meta.permissions().mode();
        let safe_mode = mode & !0o111;
        if safe_mode != mode {
            let _ = std::fs::set_permissions(path, std::fs::Permissions::from_mode(safe_mode));
        }
    }
    let _ = Path::new("");
}

#[cfg(not(unix))]
fn harden_downloaded_files(_files: &[PathBuf]) {}
