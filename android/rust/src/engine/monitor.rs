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
                        !(existing.id == *jid || (!jsum.info_hash.is_empty() && existing.info_hash == jsum.info_hash))
                    });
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
                    if let (Some(ref sess), Some(rq_id)) = (&sess_opt, tid) {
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
