use crate::config::CustomSearchSource;
use crate::search::custom::fetch_custom_url_with_policy;
use crate::search::indexers::{
    clear_host_health, run_indexer_step, search_torrentscsv_page, SearchResultItem,
};
use crate::search::smart::{analyze_smart_query, score_result_relevance, SmartQueryPlan};
use serde::{Deserialize, Serialize};
use std::collections::{HashMap, HashSet};
use std::sync::{Arc, OnceLock};
use std::time::{Duration, Instant};
use tokio::task::JoinSet;

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct SearchResponse {
    pub ok: bool,
    pub error: Option<String>,
    pub results: Vec<SearchResultItem>,
    pub total: u32,
    pub page: u32,
    pub total_pages: u32,
    pub more_available: bool,
}

const SESSION_TTL: Duration = Duration::from_secs(180);
const MAX_CACHED_SESSIONS: usize = 40;
const WAVE_SOFT_DEADLINE: Duration = Duration::from_millis(2800);
const WAVE_GRACE_WINDOW: Duration = Duration::from_millis(450);
const STRAGGLER_WAIT_CAP: Duration = Duration::from_millis(1400);

#[derive(Clone)]
enum WaveTask {
    Indexer { source: String, page: u32 },
    TorrentsCsv { step: u32 },
    Custom { url: String, policy: crate::security::SsrfPolicy },
}

struct SearchSession {
    ts: Instant,
    items: Vec<SearchResultItem>,
    seen: HashSet<String>,
    next_wave: usize,
    done: bool,
    in_flight: usize,
    tcsv_cursor: Option<String>,
    tcsv_done: bool,
    ok_count: usize,
    errors: Vec<String>,
}

impl SearchSession {
    fn new() -> Self {
        Self {
            ts: Instant::now(),
            items: Vec::new(),
            seen: HashSet::new(),
            next_wave: 0,
            done: false,
            in_flight: 0,
            tcsv_cursor: None,
            tcsv_done: false,
            ok_count: 0,
            errors: Vec::new(),
        }
    }

    fn merge_items(&mut self, new_items: Vec<SearchResultItem>) {
        for item in new_items {
            let key = if !item.info_hash.is_empty() {
                item.info_hash.to_ascii_lowercase()
            } else if !item.magnet.is_empty() {
                item.magnet.clone()
            } else {
                item.name.to_ascii_lowercase()
            };
            if self.seen.insert(key) {
                self.items.push(item);
            }
        }
    }
}

static SEARCH_CACHE: OnceLock<parking_lot::Mutex<HashMap<String, Arc<parking_lot::Mutex<SearchSession>>>>> =
    OnceLock::new();

fn search_cache() -> &'static parking_lot::Mutex<HashMap<String, Arc<parking_lot::Mutex<SearchSession>>>> {
    SEARCH_CACHE.get_or_init(|| parking_lot::Mutex::new(HashMap::new()))
}

pub fn invalidate_search_cache() {
    search_cache().lock().clear();
}

pub fn is_unsafe_or_inappropriate(item: &SearchResultItem) -> bool {
    let cat = item.category.to_ascii_lowercase();
    const ADULT_CATS: &[&str] = &[
        "xxx", "adult", "porn", "hentai", "erotica", "nsfw", "18+", "jav", "onlyfans", "doujin",
    ];
    if ADULT_CATS.iter().any(|c| cat.contains(c)) {
        return true;
    }
    let name = item.name.to_ascii_lowercase();
    let tokens: Vec<&str> = name
        .split(|c: char| !c.is_ascii_alphanumeric() && c != '+')
        .filter(|t| !t.is_empty())
        .collect();
    const NSFW_TOKENS: &[&str] = &[
        "xxx", "porn", "porno", "hentai", "nsfw", "jav", "brazzers", "bangbros",
        "naughtyamerica", "realitykings", "blacked", "tushy", "vixen", "onlyfans",
        "chaturbate", "myfreecams", "manyvids", "playboy", "penthouse", "erotica",
        "hardcore", "milf", "bdsm", "fap", "18+", "uncensored",
    ];
    if tokens.iter().any(|t| NSFW_TOKENS.contains(t)) {
        return true;
    }
    const UNSAFE_LURE_TOKENS: &[&str] = &[
        "keygen", "crack", "cracked", "activator", "kmspico", "kmsauto",
        "patcher", "loader", "hacktool", "stealer", "trojan", "ransomware",
        "passwordprotected", "passprotected",
    ];
    if tokens.iter().any(|t| UNSAFE_LURE_TOKENS.contains(t)) {
        return true;
    }
    const LURE_EXTS: &[&str] = &[
        ".exe", ".scr", ".bat", ".cmd", ".vbs", ".vbe", ".ps1", ".psm1", ".lnk", ".hta", ".pif",
        ".com", ".msi", ".msp", ".jse", ".wsf", ".wsh", ".apk", ".apks", ".xapk", ".apkm", ".dex",
        ".jar",
    ];
    let clean_name = name.trim_end_matches([' ', '.']);
    if LURE_EXTS.iter().any(|e| clean_name.ends_with(e)) {
        return true;
    }
    let claims_hd_video = tokens.iter().any(|t| {
        matches!(
            *t,
            "1080p" | "2160p" | "720p" | "bluray" | "webrip" | "hdrip" | "mkv" | "mp4"
        )
    });
    if claims_hd_video && item.size_bytes > 0 && item.size_bytes < 5 * 1024 * 1024 {
        return true;
    }
    false
}

fn build_waves(
    source: &str,
    custom_sources: &[CustomSearchSource],
    custom_policy: crate::security::SsrfPolicy,
) -> Vec<Vec<WaveTask>> {
    let idx = |s: &str, page: u32| WaveTask::Indexer {
        source: s.to_string(),
        page,
    };
    let src = source.trim().to_ascii_lowercase();
    if src.is_empty() || src == "all" {
        let wave0 = vec![
            idx("apibay", 1),
            WaveTask::TorrentsCsv { step: 0 },
            idx("knaben", 1),
            idx("yts", 1),
            idx("nyaa", 1),
            idx("solidtorrents", 1),
            idx("bitsearch", 1),
        ];
        let mut wave1 = vec![
            idx("archive", 1),
            idx("eztv", 1),
            idx("subsplease", 1),
            idx("tokyotosho", 1),
            idx("distrowatch", 1),
            idx("linuxtracker", 1),
            idx("knaben", 2),
            WaveTask::TorrentsCsv { step: 1 },
            idx("bitsearch", 2),
            idx("solidtorrents", 2),
            idx("nyaa", 2),
            idx("yts", 2),
        ];
        for cs in custom_sources.iter().take(4) {
            if !cs.url.trim().is_empty() {
                wave1.push(WaveTask::Custom {
                    url: cs.url.clone(),
                    policy: custom_policy,
                });
            }
        }
        let wave2 = vec![
            idx("knaben", 3),
            WaveTask::TorrentsCsv { step: 2 },
            idx("bitsearch", 3),
            idx("solidtorrents", 3),
            idx("nyaa", 3),
            idx("archive", 2),
            idx("eztv", 2),
        ];
        vec![wave0, wave1, wave2]
    } else {
        match src.as_str() {
            "torrentscsv" => vec![
                vec![WaveTask::TorrentsCsv { step: 0 }],
                vec![WaveTask::TorrentsCsv { step: 1 }],
                vec![WaveTask::TorrentsCsv { step: 2 }],
            ],
            "knaben" | "bitsearch" | "solidtorrents" | "nyaa" | "archive" => vec![
                vec![idx(&src, 1)],
                vec![idx(&src, 2)],
                vec![idx(&src, 3)],
            ],
            "yts" | "eztv" => vec![vec![idx(&src, 1)], vec![idx(&src, 2)]],
            _ => vec![vec![idx(&src, 1)]],
        }
    }
}

fn count_filtered(items: &[SearchResultItem], min_seeders: i32, safe_search: bool) -> usize {
    items
        .iter()
        .filter(|i| {
            if safe_search && is_unsafe_or_inappropriate(i) {
                return false;
            }
            if min_seeders > 0 && i64::from(i.seeders) < i64::from(min_seeders) {
                return false;
            }
            true
        })
        .count()
}

async fn run_wave_parallel(
    wave: Vec<WaveTask>,
    sess: Arc<parking_lot::Mutex<SearchSession>>,
    q: &str,
    sort_by: &str,
    min_seeders: i32,
    safe_search: bool,
    need: usize,
) {
    if wave.is_empty() {
        return;
    }
    let mut set: JoinSet<(Result<Vec<SearchResultItem>, String>, Option<Option<String>>)> = JoinSet::new();
    let q_owned = q.to_string();
    let sort_owned = sort_by.to_string();
    let tcsv_cursor_snapshot = {
        let s = sess.lock();
        (s.tcsv_cursor.clone(), s.tcsv_done)
    };

    for task in wave {
        let q_c = q_owned.clone();
        let s_c = sort_owned.clone();
        let tcsv_snap = tcsv_cursor_snapshot.clone();
        set.spawn(async move {
            match task {
                WaveTask::Indexer { source, page } => {
                    (run_indexer_step(&source, &q_c, &s_c, page).await, None)
                }
                WaveTask::TorrentsCsv { step } => {
                    let (cursor, tcsv_done) = tcsv_snap;
                    if step > 0 && (tcsv_done || cursor.is_none()) {
                        return (Ok(vec![]), None);
                    }
                    let after_arg = if step > 0 { cursor.as_deref() } else { None };
                    match search_torrentscsv_page(&q_c, after_arg).await {
                        Ok((items, next_tok)) => (Ok(items), Some(next_tok)),
                        Err(e) => (Err(e), None),
                    }
                }
                WaveTask::Custom { url, policy } => {
                    let res = tokio::time::timeout(
                        Duration::from_secs(5),
                        fetch_custom_url_with_policy(&url, &q_c, policy),
                    )
                    .await
                    .unwrap_or_else(|_| Err("Custom source timed out".to_string()));
                    (res, None)
                }
            }
        });
    }

    let spawned = set.len();
    {
        let mut s = sess.lock();
        s.in_flight += spawned;
    }

    let start = Instant::now();
    let mut first_hit_at: Option<Instant> = None;
    let mut done_cnt = 0usize;

    while !set.is_empty() {
        let elapsed = start.elapsed();
        if elapsed >= WAVE_SOFT_DEADLINE {
            break;
        }
        let mut rem = WAVE_SOFT_DEADLINE - elapsed;
        let cur_count = {
            let s = sess.lock();
            count_filtered(&s.items, min_seeders, safe_search)
        };
        if let Some(hit_t) = first_hit_at {
            if cur_count >= need {
                if done_cnt >= 3 || hit_t.elapsed() >= WAVE_GRACE_WINDOW {
                    break;
                }
                let grace_rem = WAVE_GRACE_WINDOW.saturating_sub(hit_t.elapsed());
                rem = rem.min(grace_rem);
            }
        }
        match tokio::time::timeout(rem.max(Duration::from_millis(50)), set.join_next()).await {
            Ok(Some(joined)) => {
                done_cnt += 1;
                let mut s = sess.lock();
                s.in_flight = s.in_flight.saturating_sub(1);
                match joined {
                    Ok((Ok(list), tcsv_meta)) => {
                        s.ok_count += 1;
                        if let Some(next_tok) = tcsv_meta {
                            if next_tok.is_none() {
                                s.tcsv_done = true;
                            }
                            s.tcsv_cursor = next_tok;
                        }
                        let had_any = !list.is_empty();
                        s.merge_items(list);
                        if had_any && first_hit_at.is_none() {
                            first_hit_at = Some(Instant::now());
                        }
                    }
                    Ok((Err(e), _)) => s.errors.push(e),
                    Err(e) => s.errors.push(e.to_string()),
                }
                s.ts = Instant::now();
            }
            Ok(None) => break,
            Err(_) => break,
        }
    }

    // Detach remaining stragglers so they finish in background and merge into session cache
    if !set.is_empty() {
        let sess_bg = Arc::clone(&sess);
        tokio::spawn(async move {
            while let Some(joined) = set.join_next().await {
                let mut s = sess_bg.lock();
                s.in_flight = s.in_flight.saturating_sub(1);
                match joined {
                    Ok((Ok(list), tcsv_meta)) => {
                        s.ok_count += 1;
                        if let Some(next_tok) = tcsv_meta {
                            if next_tok.is_none() {
                                s.tcsv_done = true;
                            }
                            s.tcsv_cursor = next_tok;
                        }
                        s.merge_items(list);
                    }
                    Ok((Err(e), _)) => s.errors.push(e),
                    Err(e) => s.errors.push(e.to_string()),
                }
                s.ts = Instant::now();
            }
        });
    }
}

pub async fn execute_search(
    query: &str,
    source: &str,
    sort_by: &str,
    min_seeders: i32,
    page: u32,
    page_size: u32,
    custom_sources: &[CustomSearchSource],
    safe_search: bool,
    custom_policy: crate::security::SsrfPolicy,
    force_refresh: bool,
) -> SearchResponse {
    let q = query.trim();
    if q.is_empty() {
        return SearchResponse {
            ok: true,
            error: None,
            results: vec![],
            total: 0,
            page: 1,
            total_pages: 1,
            more_available: false,
        };
    }

    let plan = analyze_smart_query(q);
    let primary_q = if plan.primary.is_empty() {
        q
    } else {
        plan.primary.as_str()
    };

    if let Some(cid) = source.strip_prefix("custom:") {
        if let Some(cs) = custom_sources.iter().find(|c| c.id == cid || c.url == cid) {
            return match fetch_custom_url_with_policy(&cs.url, primary_q, custom_policy).await {
                Ok(mut items) => {
                    sort_and_filter(&mut items, sort_by, min_seeders, safe_search, Some(&plan));
                    paginate(items, page, page_size, false)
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
            };
        }
        return SearchResponse {
            ok: false,
            error: Some("Unknown custom search source.".to_string()),
            results: vec![],
            total: 0,
            page: 1,
            total_pages: 1,
            more_available: false,
        };
    }

    let src_norm = if source.trim().is_empty() {
        "all".to_string()
    } else {
        source.trim().to_ascii_lowercase()
    };
    let cache_key = format!("{}|{}", q.to_ascii_lowercase(), src_norm);

    if force_refresh {
        clear_host_health();
    }

    let sess = {
        let mut cache = search_cache().lock();
        if force_refresh {
            cache.remove(&cache_key);
        }
        let existing = cache.get(&cache_key).cloned().filter(|s| {
            let guard = s.lock();
            guard.ts.elapsed() < SESSION_TTL
        });
        if let Some(s) = existing {
            s
        } else {
            if cache.len() >= MAX_CACHED_SESSIONS {
                if let Some(oldest_k) = cache
                    .iter()
                    .min_by_key(|(_, v)| v.lock().ts)
                    .map(|(k, _)| k.clone())
                {
                    cache.remove(&oldest_k);
                }
            }
            let fresh = Arc::new(parking_lot::Mutex::new(SearchSession::new()));
            cache.insert(cache_key.clone(), Arc::clone(&fresh));
            fresh
        }
    };

    let waves = build_waves(&src_norm, custom_sources, custom_policy);
    let ps = page_size.clamp(5, 50) as usize;
    let pg = page.max(1) as usize;
    let need = pg * ps;

    // 1. If stragglers from a previous wave are still in-flight and we need more items, wait briefly
    let wait_start = Instant::now();
    loop {
        let (have, in_flight) = {
            let s = sess.lock();
            (count_filtered(&s.items, min_seeders, safe_search), s.in_flight)
        };
        if have >= need || in_flight == 0 || wait_start.elapsed() >= STRAGGLER_WAIT_CAP {
            break;
        }
        tokio::time::sleep(Duration::from_millis(50)).await;
    }

    // 2. Lazily launch additional waves only if cached results aren't enough for this page
    loop {
        let (have, next_wave, done) = {
            let s = sess.lock();
            (
                count_filtered(&s.items, min_seeders, safe_search),
                s.next_wave,
                s.done,
            )
        };
        if done || have >= need {
            break;
        }
        if next_wave >= waves.len() {
            sess.lock().done = true;
            break;
        }
        let wave_tasks = waves[next_wave].clone();
        {
            let mut s = sess.lock();
            s.next_wave = next_wave + 1;
            if s.next_wave >= waves.len() {
                s.done = true;
            }
        }
        run_wave_parallel(
            wave_tasks,
            Arc::clone(&sess),
            primary_q,
            sort_by,
            min_seeders,
            safe_search,
            need,
        )
        .await;
    }

    // Smart multi-variant fallback for long/descriptive queries when primary returns sparse results
    if plan.variants.len() > 1 {
        let cur_relevant = {
            let s = sess.lock();
            s.items
                .iter()
                .filter(|i| {
                    (!safe_search || !is_unsafe_or_inappropriate(i))
                        && (min_seeders <= 0 || i64::from(i.seeders) >= i64::from(min_seeders))
                        && score_result_relevance(i, &plan) > 0.0
                })
                .count()
        };
        if cur_relevant < 3 {
            let fb_wave = vec![
                WaveTask::Indexer { source: "knaben".to_string(), page: 1 },
                WaveTask::Indexer { source: "apibay".to_string(), page: 1 },
                WaveTask::Indexer { source: "bitsearch".to_string(), page: 1 },
                WaveTask::Indexer { source: "yts".to_string(), page: 1 },
                WaveTask::Indexer { source: "nyaa".to_string(), page: 1 },
            ];
            for alt_q in plan.variants.iter().skip(1) {
                run_wave_parallel(
                    fb_wave.clone(),
                    Arc::clone(&sess),
                    alt_q,
                    sort_by,
                    min_seeders,
                    safe_search,
                    need,
                )
                .await;
                let now_cnt = {
                    let s = sess.lock();
                    count_filtered(&s.items, min_seeders, safe_search)
                };
                if now_cnt >= 6 {
                    break;
                }
            }
        }
    }

    let (mut snapshot_items, ok_count, errors, has_unloaded_more) = {
        let s = sess.lock();
        (
            s.items.clone(),
            s.ok_count,
            s.errors.clone(),
            !s.done || s.in_flight > 0,
        )
    };

    if ok_count == 0 && snapshot_items.is_empty() && !errors.is_empty() && !has_unloaded_more {
        return SearchResponse {
            ok: false,
            error: Some(if errors.len() == 1 {
                errors[0].clone()
            } else {
                "Search unavailable. Check your connection and try again.".to_string()
            }),
            results: vec![],
            total: 0,
            page: 1,
            total_pages: 1,
            more_available: false,
        };
    }

    sort_and_filter(&mut snapshot_items, sort_by, min_seeders, safe_search, Some(&plan));
    paginate(snapshot_items, page, page_size, has_unloaded_more)
}

fn sort_and_filter(
    items: &mut Vec<SearchResultItem>,
    sort_by: &str,
    min_seeders: i32,
    safe_search: bool,
    plan: Option<&SmartQueryPlan>,
) {
    if safe_search {
        items.retain(|i| !is_unsafe_or_inappropriate(i));
    }
    if min_seeders > 0 {
        items.retain(|i| i64::from(i.seeders) >= i64::from(min_seeders));
    }
    if let Some(p) = plan {
        if !p.tokens.is_empty() {
            let filtered_smart: Vec<SearchResultItem> = items
                .iter()
                .filter(|i| score_result_relevance(i, p) > 0.0)
                .cloned()
                .collect();
            if !filtered_smart.is_empty() {
                *items = filtered_smart;
            }
        }
    }
    match sort_by {
        "size" => items.sort_by(|a, b| b.size_bytes.cmp(&a.size_bytes).then(b.seeders.cmp(&a.seeders))),
        "size_asc" => items.sort_by(|a, b| a.size_bytes.cmp(&b.size_bytes).then(b.seeders.cmp(&a.seeders))),
        "seeders" => items.sort_by(|a, b| b.seeders.cmp(&a.seeders).then(b.size_bytes.cmp(&a.size_bytes))),
        "seeders_asc" => items.sort_by(|a, b| a.seeders.cmp(&b.seeders).then(b.size_bytes.cmp(&a.size_bytes))),
        "leechers" => items.sort_by(|a, b| b.leechers.cmp(&a.leechers).then(b.seeders.cmp(&a.seeders))),
        "name" => items.sort_by(|a, b| a.name.to_ascii_lowercase().cmp(&b.name.to_ascii_lowercase())),
        _ => {
            if let Some(p) = plan {
                items.sort_by(|a, b| {
                    let sa = score_result_relevance(a, p);
                    let sb = score_result_relevance(b, p);
                    sb.partial_cmp(&sa)
                        .unwrap_or(std::cmp::Ordering::Equal)
                        .then(b.seeders.cmp(&a.seeders))
                        .then(b.size_bytes.cmp(&a.size_bytes))
                });
            } else {
                items.sort_by(|a, b| b.seeders.cmp(&a.seeders).then(b.size_bytes.cmp(&a.size_bytes)));
            }
        }
    }
}

fn paginate(
    items: Vec<SearchResultItem>,
    page: u32,
    page_size: u32,
    has_unloaded_more: bool,
) -> SearchResponse {
    let ps = page_size.clamp(5, 50) as usize;
    let total = items.len();
    let total_pages = total.div_ceil(ps).max(1);
    let cur = (page.max(1) as usize).min(total_pages);
    let start = (cur - 1) * ps;
    let end = (start + ps).min(total);
    let slice = if start < total {
        items[start..end].to_vec()
    } else {
        vec![]
    };
    SearchResponse {
        ok: true,
        error: None,
        results: slice,
        total: u32::try_from(total).unwrap_or(u32::MAX),
        page: u32::try_from(cur).unwrap_or(u32::MAX),
        total_pages: u32::try_from(total_pages).unwrap_or(u32::MAX),
        more_available: (cur < total_pages) || (total > 0 && has_unloaded_more),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::search::indexers::{clear_host_health, host_is_cooling, record_host_fail, record_host_ok};

    fn dummy_item(n: usize) -> SearchResultItem {
        SearchResultItem {
            name: format!("Ubuntu 24.04 ISO #{n}"),
            magnet: format!("magnet:?xt=urn:btih:{:040x}", n + 1),
            info_hash: format!("{:040x}", n + 1),
            size_bytes: 1_000_000 * (n as u64 + 1),
            seeders: (100 - n as u32).max(1),
            leechers: 5,
            source: "Knaben".to_string(),
            category: "General".to_string(),
        }
    }

    #[test]
    fn host_circuit_breaker_trips_and_resets() {
        clear_host_health();
        assert!(!host_is_cooling("slow-test.invalid"));
        record_host_fail("slow-test.invalid");
        assert!(!host_is_cooling("slow-test.invalid"));
        record_host_fail("slow-test.invalid");
        assert!(host_is_cooling("slow-test.invalid"));
        record_host_ok("slow-test.invalid");
        assert!(!host_is_cooling("slow-test.invalid"));
    }

    #[test]
    fn paginate_reports_more_available_when_unloaded_waves_exist() {
        let items: Vec<_> = (0..12).map(dummy_item).collect();
        let resp = paginate(items, 1, 12, true);
        assert_eq!(resp.total, 12);
        assert_eq!(resp.total_pages, 1);
        assert!(resp.more_available);
    }

    #[test]
    fn build_waves_all_has_three_lazy_waves() {
        let policy = crate::security::SsrfPolicy {
            allow_lan: false,
            allow_loopback: false,
        };
        let waves = build_waves("all", &[], policy);
        assert_eq!(waves.len(), 3);
        assert_eq!(waves[0].len(), 7);
    }
}
