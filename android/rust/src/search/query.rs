use crate::config::CustomSearchSource;
use crate::search::custom::fetch_custom_url;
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
    "knaben",
    "torrentscsv",
    "bitsearch",
    "nyaa",
    "archive",
    "eztv",
    "distrowatch",
];

pub async fn execute_search(
    query: &str,
    source: &str,
    sort_by: &str,
    min_seeders: i32,
    page: u32,
    page_size: u32,
    custom_sources: &[CustomSearchSource],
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
            return match fetch_custom_url(&cs.url, q).await {
                Ok(mut items) => {
                    sort_and_filter(&mut items, sort_by, min_seeders);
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

    sort_and_filter(&mut deduped, sort_by, min_seeders);
    paginate(deduped, page, page_size)
}

fn sort_and_filter(items: &mut Vec<SearchResultItem>, sort_by: &str, min_seeders: i32) {
    if min_seeders > 0 {
        items.retain(|i| (i.seeders as i32) >= min_seeders);
    }
    match sort_by {
        "size" => items.sort_by(|a, b| b.size_bytes.cmp(&a.size_bytes).then(b.seeders.cmp(&a.seeders))),
        "name" => items.sort_by(|a, b| a.name.to_ascii_lowercase().cmp(&b.name.to_ascii_lowercase())),
        _ => items.sort_by(|a, b| b.seeders.cmp(&a.seeders).then(b.size_bytes.cmp(&a.size_bytes))),
    }
}

fn paginate(items: Vec<SearchResultItem>, page: u32, page_size: u32) -> SearchResponse {
    let ps = page_size.clamp(5, 50) as usize;
    let total = items.len();
    let total_pages = ((total + ps - 1) / ps).max(1);
    let cur = (page.max(1) as usize).min(total_pages);
    let start = (cur - 1) * ps;
    let end = (start + ps).min(total);
    let slice = if start < total { items[start..end].to_vec() } else { vec![] };
    SearchResponse {
        ok: true,
        error: None,
        results: slice,
        total: total as u32,
        page: cur as u32,
        total_pages: total_pages as u32,
        more_available: cur < total_pages,
    }
}
