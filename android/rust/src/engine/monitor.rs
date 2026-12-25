use crate::config::HistoryItem;
use crate::engine::KyokoEngine;
use crate::search::custom::fetch_custom_url;
use crate::util::build_canonical_magnet;
use regex::Regex;
use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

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
            let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs() as i64).unwrap_or(0);
            let cfg = core.settings.read().clone();

            {
                let mut jobs_w = core.jobs.write();
                for jsum in &snap.jobs {
                    if let Some(jm) = jobs_w.iter_mut().find(|m| m.id == jsum.id) {
                        jm.name = jsum.name.clone();
                        let is_finished = jsum.status == "complete" || jsum.status == "seeding";
                        if is_finished && jm.completed_at == 0 {
                            jm.completed_at = now;
                        }
                        if is_finished && !jm.notified_complete {
                            jm.notified_complete = true;
                            completed_events.push((jm.id.clone(), jsum.name.clone(), jm.job_dir.clone(), jsum.clone()));
                        }
                        if jsum.status == "error" && !jm.notified_error {
                            jm.notified_error = true;
                            error_events.push((jm.id.clone(), jsum.name.clone(), jsum.note.clone()));
                        }
                        if is_finished {
                            let is_published = jm.category.eq_ignore_ascii_case("Uploads");
                            let allow_seed = is_published || jm.manual_seed_override;
                            if !allow_seed {
                                // Strictly block background seeding for completed downloads, retrying
                                // even if user_paused is already set while the live handle still reports seeding.
                                if !jm.user_paused || jsum.status == "seeding" {
                                    auto_pause_ids.push(jm.id.clone());
                                }
                            } else if !jm.user_paused {
                                let seed_start = if jm.completed_at > 0 { jm.completed_at } else { jm.created_at };
                                if cfg.seed_ratio > 0.0 && jsum.ratio >= cfg.seed_ratio {
                                    jm.manual_seed_override = false;
                                    auto_pause_ids.push(jm.id.clone());
                                } else if cfg.seed_time > 0 && (now - seed_start) >= (cfg.seed_time as i64 * 60) {
                                    jm.manual_seed_override = false;
                                    auto_pause_ids.push(jm.id.clone());
                                }
                            }
                        }
                    }
                }
            }

            if !completed_events.is_empty() {
                let mut hist = core.history.write();
                for (jid, name, out_dir, jsum) in &completed_events {
                    hist.retain(|existing| {
                        !(existing.id == *jid
                            || (!jsum.info_hash.is_empty()
                                && existing.info_hash.eq_ignore_ascii_case(&jsum.info_hash)))
                    });
                    if cfg.security_protection_level != "off" {
                        harden_downloaded_files(&out_dir);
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
                            magnet: build_canonical_magnet(&jsum.info_hash, name, &[]),
                            job_dir: out_dir.clone(),
                            added_at: jsum.created_at,
                            finished_at: now,
                            note: "Completed".to_string(),
                        },
                    );
                }
                if hist.len() > 2000 {
                    hist.truncate(2000);
                }
                let _ = crate::config::save_json_vec(&core.state_dir, "history.json", &*hist);
            }

            if !auto_pause_ids.is_empty() {
                let sess_opt = core.session.read().clone();
                let mut paused_any = false;
                for id in auto_pause_ids {
                    let tid = core.jobs.read().iter().find(|j| j.id == id).and_then(|j| j.rqbit_id);
                    if let (Some(sess), Some(rq_id)) = (&sess_opt, tid) {
                        if let Some(handle) = sess.get(rq_id.into()) {
                            let pause_res = if matches!(handle.stats().state, librqbit::TorrentStatsState::Paused) {
                                Ok(())
                            } else {
                                sess.pause(&handle).await
                            };
                            match pause_res {
                                Ok(()) => {
                                    if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == id) {
                                        jm.user_paused = true;
                                    }
                                    paused_any = true;
                                }
                                Err(e) => {
                                    core.log("warn", &format!("Auto-stop seeding retry pending for {id}: {e}"));
                                }
                            }
                        }
                    }
                }
                if paused_any {
                    core.persist_queue();
                }
            }
            // Daily data tracking (resets every UTC day) + quotas + kill switch + live malware scan
            guard_elapsed += 1;
            let day_num = (now.max(0) as u64) / 86_400;
            if core.daily_data_day.load(Ordering::Relaxed) != day_num {
                core.daily_data_day.store(day_num, Ordering::Relaxed);
                core.daily_data_used.store(0, Ordering::Relaxed);
            }
            let tick_bytes = snap.agg_dl.saturating_add(snap.agg_ul);
            if tick_bytes > 0 {
                core.daily_data_used.fetch_add(tick_bytes, Ordering::Relaxed);
            }

            let mut guard_pause_reason: Option<String> = None;
            let daily_lim = crate::config::parse_size_limit_bytes(&cfg.daily_data_limit);
            if daily_lim > 0 && core.daily_data_used.load(Ordering::Relaxed) >= daily_lim {
                guard_pause_reason = Some(format!("Daily data limit reached ({})", cfg.daily_data_limit));
            }
            if guard_pause_reason.is_none() && guard_elapsed % 10 == 0 {
                let stor_lim = crate::config::parse_size_limit_bytes(&cfg.max_storage_limit);
                if stor_lim > 0 && snap.storage_used >= stor_lim {
                    guard_pause_reason = Some(format!("Maximum storage limit reached ({})", cfg.max_storage_limit));
                }
            }
            if guard_pause_reason.is_none() && cfg.privacy_mask_ip && cfg.privacy_kill_switch && guard_elapsed % 5 == 0 {
                let eff_px = cfg.effective_proxy_url();
                let reachable = if eff_px.is_empty() {
                    false
                } else if let Ok(u) = url::Url::parse(&eff_px) {
                    if let Some(host) = u.host_str() {
                        let port = u.port_or_known_default().unwrap_or(9050);
                        std::net::TcpStream::connect_timeout(
                            &format!("{host}:{port}").parse().unwrap_or_else(|_| std::net::SocketAddr::from(([127, 0, 0, 1], port))),
                            Duration::from_millis(1200),
                        ).is_ok()
                    } else { false }
                } else { false };
                if !reachable {
                    guard_pause_reason = Some("Proxy Kill-Switch: proxy unreachable — transfers paused".to_string());
                }
            }
            if let Some(reason) = guard_pause_reason {
                let sess_opt = core.session.read().clone();
                if let Some(ref sess) = sess_opt {
                    let active_ids: Vec<(String, usize)> = core.jobs.read().iter().filter_map(|j| {
                        if !j.user_paused && !j.malware_detected { j.rqbit_id.map(|r| (j.id.clone(), r)) } else { None }
                    }).collect();
                    for (jid, rq_id) in active_ids {
                        if let Some(h) = sess.get(rq_id.into()) {
                            let _ = sess.pause(&h).await;
                        }
                        if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                            jm.user_paused = true;
                            jm.last_note = reason.clone();
                        }
                    }
                }
            }

            // Live malware protection: scan file names + disk magic bytes and auto-pause
            let strict_shield = cfg.security_protection_level == "strict";
            if cfg.malware_guard && cfg.security_protection_level != "off" && guard_elapsed % 3 == 0 {
                let sess_opt = core.session.read().clone();
                let candidates: Vec<(String, Option<usize>, String, bool, i64)> = core.jobs.read().iter().filter_map(|j| {
                    if !j.malware_detected && !j.user_paused {
                        Some((j.id.clone(), j.rqbit_id, j.job_dir.clone(), j.mw_names_scanned, j.last_mw_scan))
                    } else { None }
                }).collect();
                for (jid, rq_opt, jdir, names_scanned, last_scan) in candidates {
                    let mut detected_reason: Option<String> = None;
                    if !names_scanned {
                        if let (Some(sess), Some(rq_id)) = (&sess_opt, rq_opt) {
                            if let Some(h) = sess.get(rq_id.into()) {
                                let fnames: Vec<String> = h.with_metadata(|m| {
                                    m.file_infos.iter().map(|fi| fi.relative_filename.to_string_lossy().to_string()).collect()
                                }).unwrap_or_default();
                                if !fnames.is_empty() {
                                    if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                                        jm.mw_names_scanned = true;
                                    }
                                    let (risk, reason) = crate::security::scan_filenames_security(&fnames, "", strict_shield);
                                    if risk == "high" {
                                        detected_reason = Some(reason);
                                    }
                                }
                            }
                        }
                    }
                    if detected_reason.is_none() && !jdir.is_empty() && (now - last_scan >= 6) {
                        let p = std::path::Path::new(&jdir);
                        if p.exists() {
                            if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                                jm.last_mw_scan = now;
                            }
                            let res = crate::security::scan_path_security(p, "", cfg.malware_magic_scan, strict_shield);
                            if res.ok && res.risk == "high" {
                                let reason = res.findings.first().map(|f| f.reason.clone()).unwrap_or_else(|| "High-risk malware indicator".to_string());
                                detected_reason = Some(reason);
                            }
                        }
                    }
                    if let Some(reason) = detected_reason {
                        if let (Some(sess), Some(rq_id)) = (&sess_opt, rq_opt) {
                            if let Some(h) = sess.get(rq_id.into()) {
                                let _ = sess.pause(&h).await;
                            }
                        }
                        if let Some(jm) = core.jobs.write().iter_mut().find(|j| j.id == jid) {
                            jm.malware_detected = true;
                            jm.malware_reason = reason.clone();
                            jm.user_paused = true;
                            jm.last_note = format!("Malware detected: {reason}");
                        }
                        core.log("err", &format!("Malware detected — paused transfer: {reason}"));
                    }
                }
            }

            core.apply_runtime_limits();

            if let Some(cb) = core.listener.read().clone() {
                cb.on_snapshot(snap.clone());
                for (jid, name, out_dir, _) in completed_events {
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
    let mut queued = 0u32;
    for feed in feeds {
        if !feed.enabled || feed.url.trim().is_empty() {
            continue;
        }
        let Ok(items) = fetch_custom_url(&feed.url, "").await else {
            continue;
        };
        let rx = if feed.filter_regex.trim().is_empty() {
            None
        } else {
            Regex::new(feed.filter_regex.trim()).ok()
        };
        for item in items.into_iter().take(15) {
            if let Some(ref re) = rx {
                if !re.is_match(&item.name) {
                    continue;
                }
            }
            let r = core.add_batch(item.magnet, vec![], feed.category.clone(), false);
            queued += r.count;
        }
    }
    queued
}


#[cfg(unix)]
fn harden_downloaded_files(dir: &str) {
    use std::os::unix::fs::PermissionsExt;
    fn walk_strip(path: &std::path::Path, depth: usize) {
        if depth > 24 {
            return;
        }
        let Ok(meta) = std::fs::symlink_metadata(path) else { return };
        if meta.file_type().is_symlink() {
            return;
        }
        if meta.is_file() {
            let mode = meta.permissions().mode();
            let safe_mode = mode & !0o111;
            if safe_mode != mode {
                let _ = std::fs::set_permissions(path, std::fs::Permissions::from_mode(safe_mode));
            }
        } else if meta.is_dir() {
            if let Ok(entries) = std::fs::read_dir(path) {
                for entry in entries.flatten() {
                    walk_strip(&entry.path(), depth + 1);
                }
            }
        }
    }
    walk_strip(std::path::Path::new(dir), 0);
}

#[cfg(not(unix))]
fn harden_downloaded_files(_dir: &str) {}
