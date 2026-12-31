use crate::config::HistoryItem;
use crate::engine::{
    filtered_default_trackers, is_kill_switch_blocking_unproxied, ActionResult, JobMeta,
    KyokoEngine,
};
use crate::security::{coerce_proxy_for_privacy, fetch_url_bytes_hardened};
use crate::util::{
    build_canonical_magnet, extract_info_hash, extract_magnet_name, is_magnet_uri,
    parse_batch_inputs,
};
use librqbit::{AddTorrent, AddTorrentOptions};
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

fn strip_udp_trackers_from_magnet(uri: &str) -> String {
    if !is_magnet_uri(uri) {
        return uri.to_string();
    }
    let Some((prefix, query)) = uri.split_once('?') else {
        return uri.to_string();
    };
    let kept: Vec<&str> = query
        .split('&')
        .filter(|part| {
            let Some((k, v)) = part.split_once('=') else {
                return true;
            };
            if !k.eq_ignore_ascii_case("tr") {
                return true;
            }
            let dec = urlencoding::decode(v).unwrap_or_else(|_| std::borrow::Cow::Borrowed(v));
            !dec.trim().to_ascii_lowercase().starts_with("udp://")
        })
        .collect();
    format!("{prefix}?{}", kept.join("&"))
}

fn bencode_parse_bytes(buf: &[u8], pos: usize) -> Option<(&[u8], usize)> {
    let colon = buf.get(pos..)?.iter().position(|&b| b == b':')?;
    let len_str = std::str::from_utf8(buf.get(pos..pos + colon)?).ok()?;
    if len_str.is_empty() || (len_str.len() > 1 && len_str.starts_with('0')) {
        return None;
    }
    let len: usize = len_str.parse().ok()?;
    let start = pos + colon + 1;
    let end = start.checked_add(len)?;
    let slice = buf.get(start..end)?;
    Some((slice, end))
}

fn bencode_skip_value(buf: &[u8], pos: usize, depth: usize) -> Option<usize> {
    if depth > 64 {
        return None;
    }
    let b = *buf.get(pos)?;
    match b {
        b'i' => {
            let rel_end = buf.get(pos + 1..)?.iter().position(|&c| c == b'e')?;
            Some(pos + 1 + rel_end + 1)
        }
        b'l' => {
            let mut cur = pos + 1;
            while *buf.get(cur)? != b'e' {
                cur = bencode_skip_value(buf, cur, depth + 1)?;
            }
            Some(cur + 1)
        }
        b'd' => {
            let mut cur = pos + 1;
            while *buf.get(cur)? != b'e' {
                let (_, next) = bencode_parse_bytes(buf, cur)?;
                cur = bencode_skip_value(buf, next, depth + 1)?;
            }
            Some(cur + 1)
        }
        b'0'..=b'9' => {
            let (_, next) = bencode_parse_bytes(buf, pos)?;
            Some(next)
        }
        _ => None,
    }
}

fn bencode_is_udp_tracker(raw_url: &[u8]) -> bool {
    std::str::from_utf8(raw_url)
        .map(|s| s.trim().to_ascii_lowercase().starts_with("udp://"))
        .unwrap_or(false)
}

fn bencode_write_bytes(out: &mut Vec<u8>, data: &[u8]) {
    out.extend_from_slice(data.len().to_string().as_bytes());
    out.push(b':');
    out.extend_from_slice(data);
}

/// Strip `udp://` trackers from top-level `announce` and `announce-list` entries in raw `.torrent`
/// bytes while copying every other top-level value (including the `info` dictionary) byte-for-byte
/// verbatim so the torrent's SHA-1/SHA-256 infohash is guaranteed unchanged.
fn strip_udp_trackers_from_torrent_bytes(raw: &[u8]) -> Vec<u8> {
    if raw.first().copied() != Some(b'd') {
        return raw.to_vec();
    }
    let mut entries: Vec<(&[u8], &[u8])> = Vec::new();
    let mut cur = 1usize;
    while let Some(&b) = raw.get(cur) {
        if b == b'e' {
            cur += 1;
            break;
        }
        let Some((key, val_start)) = bencode_parse_bytes(raw, cur) else {
            return raw.to_vec();
        };
        let Some(val_end) = bencode_skip_value(raw, val_start, 0) else {
            return raw.to_vec();
        };
        entries.push((key, &raw[val_start..val_end]));
        cur = val_end;
    }
    if cur == 1 || entries.is_empty() {
        return raw.to_vec();
    }

    let mut had_udp = false;
    let mut filtered_tiers: Option<Vec<Vec<&[u8]>>> = None;
    let mut first_non_udp: Option<&[u8]> = None;

    for &(k, v) in &entries {
        if k == b"announce-list" && v.first().copied() == Some(b'l') {
            let mut tiers: Vec<Vec<&[u8]>> = Vec::new();
            let mut p = 1usize;
            let mut ok = true;
            while p < v.len() && v[p] != b'e' {
                if v[p] != b'l' {
                    ok = false;
                    break;
                }
                p += 1;
                let mut tier: Vec<&[u8]> = Vec::new();
                while p < v.len() && v[p] != b'e' {
                    if let Some((u, nxt)) = bencode_parse_bytes(v, p) {
                        if bencode_is_udp_tracker(u) {
                            had_udp = true;
                        } else {
                            if first_non_udp.is_none() {
                                first_non_udp = Some(u);
                            }
                            tier.push(u);
                        }
                        p = nxt;
                    } else {
                        ok = false;
                        break;
                    }
                }
                if !ok || p >= v.len() || v[p] != b'e' {
                    ok = false;
                    break;
                }
                p += 1;
                if !tier.is_empty() {
                    tiers.push(tier);
                }
            }
            if ok {
                filtered_tiers = Some(tiers);
            }
        } else if k == b"announce" {
            if let Some((u, _)) = bencode_parse_bytes(v, 0) {
                if bencode_is_udp_tracker(u) {
                    had_udp = true;
                }
            }
        }
    }

    if !had_udp {
        return raw.to_vec();
    }

    let mut out = Vec::with_capacity(raw.len());
    out.push(b'd');
    for &(k, v) in &entries {
        if k == b"announce" {
            if let Some((u, _)) = bencode_parse_bytes(v, 0) {
                if bencode_is_udp_tracker(u) {
                    if let Some(replacement) = first_non_udp {
                        bencode_write_bytes(&mut out, k);
                        bencode_write_bytes(&mut out, replacement);
                    }
                    continue;
                }
            }
            bencode_write_bytes(&mut out, k);
            out.extend_from_slice(v);
        } else if k == b"announce-list" {
            if let Some(ref tiers) = filtered_tiers {
                if !tiers.is_empty() {
                    bencode_write_bytes(&mut out, k);
                    out.push(b'l');
                    for tier in tiers {
                        out.push(b'l');
                        for u in tier {
                            bencode_write_bytes(&mut out, u);
                        }
                        out.push(b'e');
                    }
                    out.push(b'e');
                }
                continue;
            }
            bencode_write_bytes(&mut out, k);
            out.extend_from_slice(v);
        } else {
            // Byte-for-byte copy of every other key/value (including `info`).
            bencode_write_bytes(&mut out, k);
            out.extend_from_slice(v);
        }
    }
    out.push(b'e');
    out
}

const MAX_TORRENT_FILE_BYTES: usize = 20 * 1024 * 1024;
use crate::config::{count_history_and_bookmarks, MAX_HISTORY_ENTRIES};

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
                "Paused: low battery ({}%)",
                self.battery_level.load(std::sync::atomic::Ordering::Relaxed)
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

        const MAGNET_METADATA_TIMEOUT: Duration = Duration::from_secs(45);
        for raw in inputs {
            let is_raw_http = raw
                .as_bytes()
                .get(..7)
                .is_some_and(|b| b.eq_ignore_ascii_case(b"http://"))
                || raw
                    .as_bytes()
                    .get(..8)
                    .is_some_and(|b| b.eq_ignore_ascii_case(b"https://"));
            let uri = if !is_raw_http && !is_magnet_uri(&raw) {
                if let Some(ih) = extract_info_hash(&raw) {
                    build_canonical_magnet(&ih, "", &filtered_default_trackers(proxied_or_anon))
                } else {
                    raw
                }
            } else if proxied_or_anon && is_magnet_uri(&raw) {
                strip_udp_trackers_from_magnet(&raw)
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
                    if self.jobs.read().iter().any(|j| j.info_hash.eq_ignore_ascii_case(ih)) {
                        skipped += 1;
                        continue;
                    }
                }
            }

            let mut used_local_seed = false;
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
                        let safe_bytes = if proxied_or_anon { strip_udp_trackers_from_torrent_bytes(&bytes) } else { bytes };
                        sess.add_torrent(AddTorrent::from_bytes(safe_bytes), Some(make_opts()))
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
                // Reuse a local .torrent manifest when the payload still exists on disk so
                // re-adding a removed published/local torrent works immediately even with 0 peers.
                let local_seed = ih_opt.as_deref().and_then(|ih| {
                    let ih_low = ih.to_ascii_lowercase();
                    let manifest_path = self
                        .state_dir
                        .join("created_torrents")
                        .join(format!("{ih_low}.torrent"));
                    if !manifest_path.is_file() {
                        return None;
                    }
                    let target_str = self
                        .uploads
                        .read()
                        .iter()
                        .find(|u| {
                            u.info_hash.eq_ignore_ascii_case(&ih_low) && !u.target_path.is_empty()
                        })
                        .map(|u| u.target_path.clone())
                        .or_else(|| {
                            self.history
                                .read()
                                .iter()
                                .find(|h| {
                                    h.info_hash.eq_ignore_ascii_case(&ih_low)
                                        && !h.status.eq_ignore_ascii_case("bookmarked")
                                        && !h.job_dir.is_empty()
                                })
                                .map(|h| h.job_dir.clone())
                        })?;
                    let target = Path::new(&target_str);
                    if !target.exists() {
                        return None;
                    }
                    let out_dir = if target.is_dir() {
                        Some(target.to_string_lossy().to_string())
                    } else {
                        target
                            .parent()
                            .map(|p| p.to_string_lossy().to_string())
                            .filter(|s| !s.is_empty())
                    };
                    let bytes = std::fs::read(&manifest_path).ok()?;
                    Some((bytes, out_dir))
                });

                if let Some((bytes, out_dir)) = local_seed {
                    used_local_seed = true;
                    let mut opts = make_opts();
                    opts.overwrite = true;
                    opts.output_folder = out_dir;
                    let safe_bytes = if proxied_or_anon { strip_udp_trackers_from_torrent_bytes(&bytes) } else { bytes };
                    sess.add_torrent(AddTorrent::from_bytes(safe_bytes), Some(opts))
                        .await
                } else {
                    match tokio::time::timeout(
                        MAGNET_METADATA_TIMEOUT,
                        sess.add_torrent(AddTorrent::from_url(&uri), Some(make_opts())),
                    )
                    .await
                    {
                        Ok(inner) => inner,
                        Err(_) => {
                            if let Some(ref ih) = ih_opt {
                                if !self
                                    .jobs
                                    .read()
                                    .iter()
                                    .any(|j| j.info_hash.eq_ignore_ascii_case(ih))
                                {
                                    let orphan_id = sess.with_torrents(|iter| {
                                        for (id, m) in iter {
                                            if m.info_hash().as_string().eq_ignore_ascii_case(ih) {
                                                return Some(id);
                                            }
                                        }
                                        None
                                    });
                                    if let Some(oid) = orphan_id {
                                        let _ = sess.delete(oid.into(), false).await;
                                    }
                                }
                            }
                            last_err = Some(
                                "Timed out fetching torrent metadata. No peers or seeders found."
                                    .to_string(),
                            );
                            self.log(
                                "warn",
                                &format!("Magnet metadata timeout (no peers): {uri}"),
                            );
                            continue;
                        }
                    }
                }
            };

            match res {
                Ok(resp) => {
                    if let Some(handle) = resp.into_handle() {
                        let ih = handle.info_hash().as_string();
                        if self.jobs.read().iter().any(|j| j.info_hash == ih) {
                            skipped += 1;
                            continue;
                        }
                        let real_nm = handle
                            .name()
                            .or_else(|| extract_magnet_name(&uri))
                            .unwrap_or_else(|| ih.clone());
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
                        let (nm, disk_name, keep_manual_name) = match hist_meta {
                            Some((h_name, h_disk)) if !h_disk.is_empty() && !h_name.is_empty() && h_name != h_disk => {
                                (h_name, h_disk, true)
                            }
                            Some((_, h_disk)) if !h_disk.is_empty() => (real_nm.clone(), h_disk, false),
                            _ => (real_nm.clone(), real_nm.clone(), false),
                        };
                        let cat = self.infer_category(&real_nm, &category);
                        let now = SystemTime::now()
                            .duration_since(UNIX_EPOCH)
                            .map(|d| d.as_secs() as i64)
                            .unwrap_or(0);
                        let is_seed_readd = used_local_seed;
                        self.jobs.write().push(JobMeta {
                            id: format!("ky_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                            rqbit_id: Some(handle.id()),
                            name: nm.clone(),
                            category: cat.clone(),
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
                            completed_at: if is_seed_readd { now } else { 0 },
                            manual_seed_override: is_seed_readd,
                            manual_name: keep_manual_name,
                            is_upload_owned: is_seed_readd && cat.eq_ignore_ascii_case("Uploads"),
                            notified_complete: is_seed_readd,
                            notified_error: false,
                            malware_detected: false,
                            malware_reason: String::new(),
                            mw_names_scanned: false,
                            last_mw_scan: 0,
                            last_note: if is_seed_readd {
                                "Seeding".to_string()
                            } else {
                                bat_note.clone()
                            },
                            disk_name,
                            show_verify_status: false,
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
            let safe_bytes = if proxied_or_anon { strip_udp_trackers_from_torrent_bytes(&bytes) } else { bytes };
            let res = sess
                .add_torrent(AddTorrent::from_bytes(safe_bytes), Some(make_opts()))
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
                            disk_name: nm.clone(),
                            show_verify_status: false,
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
                "Queued {added} paused (low battery {}%)",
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
            return ActionResult::fail("Transfer not found.");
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
        ActionResult::fail("Transfer is temporarily unavailable.")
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
            return ActionResult::fail("Transfer not found.");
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
                    || jm.last_note.starts_with("Files missing on disk")
                {
                    jm.last_note.clear();
                }
            }
            self.persist_queue();
            return ActionResult::success("Resumed");
        }
        ActionResult::fail("Transfer is temporarily unavailable.")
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

        if delete_files {
            let dl_root = PathBuf::from(&self.settings.read().download_dir);
            let prune_name = if !jm.disk_name.is_empty() {
                &jm.disk_name
            } else {
                &jm.name
            };
            prune_empty_dirs_after_delete(Path::new(&jm.job_dir), prune_name, &dl_root);
        }

        self.jobs.write().retain(|j| j.id != job_id);

        if !jm.notified_complete {
            let now = SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .map(|d| d.as_secs() as i64)
                .unwrap_or(0);
            let mut hist = self.history.write();
            hist.retain(|existing| {
                existing.status == "bookmarked"
                    || !(existing.id == jm.id
                        || (!jm.info_hash.is_empty()
                            && existing.info_hash.eq_ignore_ascii_case(&jm.info_hash)))
            });
            let (non_bm_count, _) = count_history_and_bookmarks(&hist);
            if non_bm_count >= MAX_HISTORY_ENTRIES {
                self.log(
                    "warn",
                    "History limit reached (100,000). Delete older items to add more.",
                );
            } else {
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
                        magnet: build_canonical_magnet(
                            &jm.info_hash,
                            if !jm.disk_name.is_empty() { &jm.disk_name } else { &jm.name },
                            &[],
                        ),
                        job_dir: jm.job_dir.clone(),
                        added_at: jm.created_at,
                        finished_at: now,
                        note: if delete_files {
                            "Removed (files deleted)"
                        } else {
                            "Removed from queue"
                        }
                        .to_string(),
                        disk_name: if !jm.disk_name.is_empty() {
                            jm.disk_name.clone()
                        } else if !jm.manual_name {
                            jm.name.clone()
                        } else {
                            String::new()
                        },
                    },
                );
                self.save_history_if_persistent(&hist);
            }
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
                || jm.last_note.starts_with("Files missing on disk")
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

    pub fn reverify_job_from_disk(
        &self,
        job_id: &str,
        missing_reason: Option<&str>,
        force_pause: bool,
    ) -> ActionResult {
        let jm = self.jobs.read().iter().find(|j| j.id == job_id).cloned();
        let Some(meta) = jm else {
            return ActionResult::fail("Transfer not found.");
        };
        let Some(sess) = self.session.read().clone() else {
            return ActionResult::fail("BitTorrent session unavailable.");
        };
        let Some(tid) = meta.rqbit_id else {
            return ActionResult::fail("Transfer is temporarily unavailable.");
        };
        let Some(mgr) = sess.get(tid.into()) else {
            return ActionResult::fail("Transfer is temporarily unavailable.");
        };
        let torrent_bytes = mgr.with_metadata(|m| m.torrent_bytes.clone()).ok();
        let only_files = mgr.only_files();
        let out_dir = mgr.output_folder().to_path_buf();
        let is_paused = force_pause || meta.user_paused || meta.paused_by_battery || meta.malware_detected;

        let Some(raw_bytes) = torrent_bytes.filter(|b| !b.is_empty()) else {
            // Metadata not available yet; fall back to pause/unpause cycle.
            let _ = self.runtime.block_on(sess.pause(&mgr));
            if force_pause {
                if let Some(j) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                    j.user_paused = true;
                    j.paused_by_battery = false;
                    if let Some(reason) = missing_reason {
                        j.last_note = reason.to_string();
                    }
                }
                self.persist_queue();
            } else {
                std::thread::sleep(Duration::from_millis(120));
                if !is_paused {
                    let _ = self.runtime.block_on(sess.unpause(&mgr));
                }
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
            .block_on(sess.add_torrent(AddTorrent::from_bytes(if proxied_or_anon { strip_udp_trackers_from_torrent_bytes(&raw_bytes) } else { raw_bytes.to_vec() }), Some(add_opts)))
        {
            Ok(resp) => {
                if let Some(new_h) = resp.into_handle() {
                    if let Some(j) = self.jobs.write().iter_mut().find(|j| j.id == job_id) {
                        j.rqbit_id = Some(new_h.id());
                        j.notified_complete = false;
                        let is_manual = missing_reason.is_none();
                        j.show_verify_status = is_manual;
                        if force_pause {
                            j.user_paused = true;
                            j.paused_by_battery = false;
                        }
                        if is_manual {
                            j.last_note = "Verifying existing files on disk...".to_string();
                        } else if let Some(reason) = missing_reason {
                            j.last_note = reason.to_string();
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
                ActionResult::fail("Unable to start file verification.")
            }
            Err(e) => ActionResult::fail(format!("Recheck re-add failed: {e}")),
        }
    }

    pub fn recheck_job(&self, job_id: &str) -> ActionResult {
        self.reverify_job_from_disk(job_id, None, false)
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
                    if !meta.user_paused && !meta.paused_by_battery && !meta.malware_detected {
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
        ActionResult::fail("Transfer is temporarily unavailable.")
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

}

/// Returns true only for a Kyoko-owned `.../Download/Kyoko` or `.../Downloads/Kyoko` directory.
fn is_prunable_kyoko_download_dir(dir: &Path) -> bool {
    let name = dir.file_name().and_then(|s| s.to_str()).unwrap_or("");
    let parent_name = dir
        .parent()
        .and_then(|p| p.file_name())
        .and_then(|s| s.to_str())
        .unwrap_or("");
    name.eq_ignore_ascii_case("kyoko")
        && (parent_name.eq_ignore_ascii_case("download")
            || parent_name.eq_ignore_ascii_case("downloads"))
}

/// Recursively removes strictly empty subdirectories inside `dir` (never following symlinks,
/// never deleting any folder that contains even a single file).
fn remove_empty_subdirs(dir: &Path, depth: usize) {
    if depth > 8 {
        return;
    }
    let Ok(meta) = std::fs::symlink_metadata(dir) else {
        return;
    };
    if meta.file_type().is_symlink() || !meta.is_dir() {
        return;
    }
    let Ok(entries) = std::fs::read_dir(dir) else {
        return;
    };
    for entry in entries.flatten() {
        let p = entry.path();
        if let Ok(m) = std::fs::symlink_metadata(&p) {
            if !m.file_type().is_symlink() && m.is_dir() {
                remove_empty_subdirs(&p, depth + 1);
                let _ = std::fs::remove_dir(&p);
            }
        }
    }
}

/// After deleting a transfer's files, prunes any strictly empty torrent folders and empty
/// parent folders up to `download_root`. If `download_root` itself is `.../Download/Kyoko`
/// (or `.../Downloads/Kyoko`) and is now 100% empty, removes it too — never touching any
/// folder that holds another file or subfolder.
pub(crate) fn prune_empty_dirs_after_delete(job_dir: &Path, name: &str, download_root: &Path) {
    let root_canon = std::fs::canonicalize(download_root).unwrap_or_else(|_| download_root.to_path_buf());

    // 1. Clean empty torrent subfolder inside job_dir (e.g. Downloads/Kyoko/<TorrentName>/...)
    if !name.is_empty() && !name.contains('/') && !name.contains('\\') && name != "." && name != ".." {
        let candidate = job_dir.join(name);
        if candidate.is_dir() {
            remove_empty_subdirs(&candidate, 0);
            let _ = std::fs::remove_dir(&candidate);
        }
    }

    // 2. Walk upward from job_dir deleting strictly empty directories up to download_root
    let mut cur = Some(job_dir.to_path_buf());
    for _ in 0..10 {
        let Some(dir) = cur else { break };
        let Ok(meta) = std::fs::symlink_metadata(&dir) else { break };
        if meta.file_type().is_symlink() || !meta.is_dir() {
            break;
        }
        let dir_canon = std::fs::canonicalize(&dir).unwrap_or_else(|_| dir.clone());
        let is_root = dir_canon == root_canon;
        if is_root {
            if is_prunable_kyoko_download_dir(&dir) {
                let _ = std::fs::remove_dir(&dir);
            }
            break;
        }
        // Only prune directories inside download_root
        if !dir_canon.starts_with(&root_canon) {
            break;
        }
        remove_empty_subdirs(&dir, 0);
        if std::fs::remove_dir(&dir).is_err() {
            break;
        }
        cur = dir.parent().map(Path::to_path_buf);
    }
}

#[cfg(test)]
mod delete_prune_tests {
    use super::*;

    #[test]
    fn prunes_empty_torrent_and_kyoko_folder_but_keeps_non_empty() {
        let base = std::env::temp_dir().join(format!(
            "kyoko_prune_test_{}",
            SystemTime::now()
                .duration_since(UNIX_EPOCH)
                .unwrap_or_default()
                .as_nanos()
        ));
        let dl_root = base.join("Download").join("Kyoko");
        let movie_dir = dl_root.join("Movie").join("Sub");
        std::fs::create_dir_all(&movie_dir).unwrap();

        // Case 1: another file exists inside Download/Kyoko -> Movie/Sub removed, Kyoko kept!
        let foreign = dl_root.join("my_notes.txt");
        std::fs::write(&foreign, b"keep me").unwrap();
        prune_empty_dirs_after_delete(&dl_root, "Movie", &dl_root);
        assert!(!dl_root.join("Movie").exists());
        assert!(dl_root.exists());
        assert!(foreign.exists());

        // Case 2: foreign file removed -> Download/Kyoko is now 100% empty -> Kyoko removed, Download kept!
        std::fs::remove_file(&foreign).unwrap();
        prune_empty_dirs_after_delete(&dl_root, "Movie", &dl_root);
        assert!(!dl_root.exists());
        assert!(base.join("Download").exists());

        let _ = std::fs::remove_dir_all(&base);
    }
}

#[cfg(test)]
mod udp_strip_tests {
    use super::*;

    #[test]
    fn strips_udp_trackers_while_preserving_info_dict_verbatim() {
        let info_bytes = b"d6:lengthi1234e4:name8:test.bin12:piece lengthi16384e6:pieces20:01234567890123456789e";
        let mut torrent = Vec::new();
        torrent.extend_from_slice(b"d");
        bencode_write_bytes(&mut torrent, b"announce");
        bencode_write_bytes(&mut torrent, b"udp://tracker.opentrackr.org:1337/announce");
        bencode_write_bytes(&mut torrent, b"announce-list");
        torrent.extend_from_slice(b"ll");
        bencode_write_bytes(&mut torrent, b"udp://tracker.opentrackr.org:1337/announce");
        torrent.extend_from_slice(b"el");
        bencode_write_bytes(&mut torrent, b"https://tracker.example.com/announce");
        torrent.extend_from_slice(b"ee");
        torrent.extend_from_slice(b"4:info");
        torrent.extend_from_slice(info_bytes);
        torrent.extend_from_slice(b"e");

        let stripped = strip_udp_trackers_from_torrent_bytes(&torrent);
        let s = String::from_utf8_lossy(&stripped);
        assert!(!s.contains("udp://"), "udp tracker must be stripped: {s}");
        assert!(s.contains("https://tracker.example.com/announce"), "https tracker must remain: {s}");
        assert!(
            stripped.windows(info_bytes.len()).any(|w| w == info_bytes),
            "info dictionary bytes must remain verbatim"
        );
    }

    #[test]
    fn malformed_bytes_pass_through_safely() {
        let raw = b"not-a-bencode-file";
        assert_eq!(strip_udp_trackers_from_torrent_bytes(raw), raw);
    }
}
