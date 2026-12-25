use crate::config::CustomSearchSource;
use crate::search::custom::fetch_custom_url_with_policy;
use crate::search::indexers::{run_indexer, SearchResultItem};
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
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

const DEFAULT_ALL_SOURCES: &[&str] = &[
    "apibay",
    "knaben",
    "torrentscsv",
    "bitsearch",
    "solidtorrents",
    "yts",
    "nyaa",
    "archive",
    "eztv",
    "subsplease",
    "tokyotosho",
    "distrowatch",
    "linuxtracker",
];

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
    let claims_hd_video = tokens.iter().any(|t| matches!(*t, "1080p" | "2160p" | "720p" | "bluray" | "webrip" | "hdrip" | "mkv" | "mp4"));
    if claims_hd_video && item.size_bytes > 0 && item.size_bytes < 5 * 1024 * 1024 {
        return true;
    }
    false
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

    if let Some(cid) = source.strip_prefix("custom:") {
        if let Some(cs) = custom_sources.iter().find(|c| c.id == cid || c.url == cid) {
            return match fetch_custom_url_with_policy(&cs.url, q, custom_policy).await {
                Ok(mut items) => {
                    sort_and_filter(&mut items, sort_by, min_seeders, safe_search);
                    paginate(items, page, page_size)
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

    let sources: Vec<String> = if source == "all" || source.is_empty() {
        DEFAULT_ALL_SOURCES.iter().map(|s| (*s).to_string()).collect()
    } else {
        vec![source.to_string()]
    };

    let mut set = JoinSet::new();
    let q_owned = q.to_string();
    let sort_owned = sort_by.to_string();
    for src in sources {
        let q_clone = q_owned.clone();
        let s_clone = sort_owned.clone();
        set.spawn(async move { run_indexer(&src, &q_clone, &s_clone).await });
    }

    let mut raw_items = Vec::new();
    let mut ok_count = 0usize;
    let mut errors = Vec::new();
    while let Some(res) = set.join_next().await {
        match res {
            Ok(Ok(list)) => {
                ok_count += 1;
                raw_items.extend(list);
            }
            Ok(Err(e)) => errors.push(e),
            Err(e) => errors.push(e.to_string()),
        }
    }

    if ok_count == 0 && !errors.is_empty() {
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

    let mut seen = HashSet::new();
    let mut deduped = Vec::new();
    for item in raw_items {
        let key = if !item.info_hash.is_empty() {
            item.info_hash.to_ascii_lowercase()
        } else if !item.magnet.is_empty() {
            item.magnet.clone()
        } else {
            item.name.to_ascii_lowercase()
        };
        if seen.insert(key) {
            deduped.push(item);
        }
    }

    sort_and_filter(&mut deduped, sort_by, min_seeders, safe_search);
    paginate(deduped, page, page_size)
}

fn sort_and_filter(items: &mut Vec<SearchResultItem>, sort_by: &str, min_seeders: i32, safe_search: bool) {
    if safe_search {
        items.retain(|i| !is_unsafe_or_inappropriate(i));
    }
    if min_seeders > 0 {
        items.retain(|i| i64::from(i.seeders) >= i64::from(min_seeders));
    }
    match sort_by {
        "size" => items.sort_by(|a, b| b.size_bytes.cmp(&a.size_bytes).then(b.seeders.cmp(&a.seeders))),
        "size_asc" => items.sort_by(|a, b| a.size_bytes.cmp(&b.size_bytes).then(b.seeders.cmp(&a.seeders))),
        "seeders_asc" => items.sort_by(|a, b| a.seeders.cmp(&b.seeders).then(b.size_bytes.cmp(&a.size_bytes))),
        "leechers" => items.sort_by(|a, b| b.leechers.cmp(&a.leechers).then(b.seeders.cmp(&a.seeders))),
        "name" => items.sort_by(|a, b| a.name.to_ascii_lowercase().cmp(&b.name.to_ascii_lowercase())),
        _ => items.sort_by(|a, b| b.seeders.cmp(&a.seeders).then(b.size_bytes.cmp(&a.size_bytes))),
    }
}

fn paginate(items: Vec<SearchResultItem>, page: u32, page_size: u32) -> SearchResponse {
    let ps = page_size.clamp(5, 50) as usize;
    let total = items.len();
    let total_pages = total.div_ceil(ps).max(1);
    let cur = (page.max(1) as usize).min(total_pages);
    let start = (cur - 1) * ps;
    let end = (start + ps).min(total);
    let slice = if start < total { items[start..end].to_vec() } else { vec![] };
    SearchResponse {
        ok: true,
        error: None,
        results: slice,
        total: u32::try_from(total).unwrap_or(u32::MAX),
        page: u32::try_from(cur).unwrap_or(u32::MAX),
        total_pages: u32::try_from(total_pages).unwrap_or(u32::MAX),
        more_available: cur < total_pages,
    }
}
