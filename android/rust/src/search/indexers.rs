use crate::util::build_canonical_magnet;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::time::Duration;

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
pub struct SearchResultItem {
    pub name: String,
    pub magnet: String,
    pub info_hash: String,
    pub size_bytes: u64,
    pub seeders: u32,
    pub leechers: u32,
    pub source: String,
    pub category: String,
}

fn client() -> Option<reqwest::Client> {
    reqwest::Client::builder()
        .timeout(Duration::from_secs(12))
        .user_agent("KYOKO/1.2 (+https://github.com/ixmuted/kyoko)")
        .build()
        .ok()
}

pub fn format_human_size_to_bytes(s: &str) -> u64 {
    let low = s.trim().to_ascii_uppercase().replace("IB", "B");
    let parts: Vec<&str> = low.split_whitespace().collect();
    if parts.is_empty() {
        return 0;
    }
    let val: f64 = parts[0].replace(',', "").parse().unwrap_or(0.0);
    let unit = parts.get(1).copied().unwrap_or("");
    let mult = match unit {
        "TB" | "T" => 1024.0 * 1024.0 * 1024.0 * 1024.0,
        "GB" | "G" => 1024.0 * 1024.0 * 1024.0,
        "MB" | "M" => 1024.0 * 1024.0,
        "KB" | "K" => 1024.0,
        _ => 1.0,
    };
    (val * mult) as u64
}

async fn search_apibay(c: &reqwest::Client, q: &str) -> Vec<SearchResultItem> {
    let url = format!("https://apibay.org/q.php?q={}", urlencoding::encode(q));
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(arr) = resp.json::<Vec<serde_json::Value>>().await else { return vec![] };
    let mut out = Vec::new();
    for item in arr {
        let name = item.get("name").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
        let ih = item.get("info_hash").and_then(|v| v.as_str()).unwrap_or("").trim().to_lowercase();
        if name.is_empty() || ih.len() != 40 || ih == "0000000000000000000000000000000000000000" {
            continue;
        }
        let seeders = item.get("seeders").and_then(|v| v.as_str()).and_then(|s| s.parse().ok()).unwrap_or(0);
        let leechers = item.get("leechers").and_then(|v| v.as_str()).and_then(|s| s.parse().ok()).unwrap_or(0);
        let size_bytes = item.get("size").and_then(|v| v.as_str()).and_then(|s| s.parse().ok()).unwrap_or(0);
        out.push(SearchResultItem {
            magnet: build_canonical_magnet(&ih, &name, &[]),
            name,
            info_hash: ih,
            size_bytes,
            seeders,
            leechers,
            source: "APIBay".to_string(),
            category: "General".to_string(),
        });
    }
    out
}

async fn search_yts(c: &reqwest::Client, q: &str) -> Vec<SearchResultItem> {
    let url = format!("https://yts.mx/api/v2/list_movies.json?query_term={}&limit=20", urlencoding::encode(q));
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(v) = resp.json::<serde_json::Value>().await else { return vec![] };
    let mut out = Vec::new();
    let Some(movies) = v.pointer("/data/movies").and_then(|x| x.as_array()) else { return out };
    for mv in movies {
        let title = mv.get("title_long").or_else(|| mv.get("title")).and_then(|x| x.as_str()).unwrap_or("").trim();
        let Some(torrents) = mv.get("torrents").and_then(|x| x.as_array()) else { continue };
        for t in torrents {
            let ih = t.get("hash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
            let qual = t.get("quality").and_then(|x| x.as_str()).unwrap_or("");
            let typ = t.get("type").and_then(|x| x.as_str()).unwrap_or("");
            if ih.len() != 40 || title.is_empty() {
                continue;
            }
            let full_name = format!("{title} [{qual} {typ}]").trim().to_string();
            out.push(SearchResultItem {
                magnet: build_canonical_magnet(&ih, &full_name, &[]),
                name: full_name,
                info_hash: ih,
                size_bytes: t.get("size_bytes").and_then(|x| x.as_u64()).unwrap_or(0),
                seeders: t.get("seeds").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
                leechers: t.get("peers").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
                source: "YTS Movies".to_string(),
                category: "Movies".to_string(),
            });
        }
    }
    out
}

async fn search_torrentscsv(c: &reqwest::Client, q: &str) -> Vec<SearchResultItem> {
    let url = format!("https://torrents-csv.com/service/search?q={}&size=30", urlencoding::encode(q));
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(v) = resp.json::<serde_json::Value>().await else { return vec![] };
    let mut out = Vec::new();
    let Some(arr) = v.get("torrents").and_then(|x| x.as_array()) else { return out };
    for t in arr {
        let name = t.get("name").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = t.get("infohash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
        if name.is_empty() || ih.len() != 40 {
            continue;
        }
        out.push(SearchResultItem {
            magnet: build_canonical_magnet(&ih, &name, &[]),
            name,
            info_hash: ih,
            size_bytes: t.get("size_bytes").and_then(|x| x.as_u64()).unwrap_or(0),
            seeders: t.get("seeders").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            leechers: t.get("leechers").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            source: "Torrents-CSV".to_string(),
            category: "General".to_string(),
        });
    }
    out
}

async fn search_solidtorrents(c: &reqwest::Client, q: &str) -> Vec<SearchResultItem> {
    let url = format!("https://solidtorrents.to/api/v1/search?q={}&sort=seeders", urlencoding::encode(q));
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(v) = resp.json::<serde_json::Value>().await else { return vec![] };
    let mut out = Vec::new();
    let Some(arr) = v.get("results").and_then(|x| x.as_array()) else { return out };
    for t in arr {
        let title = t.get("title").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let mag = t.get("magnet").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = crate::util::extract_info_hash(&mag).unwrap_or_default();
        if title.is_empty() || mag.is_empty() {
            continue;
        }
        out.push(SearchResultItem {
            name: title,
            magnet: mag,
            info_hash: ih,
            size_bytes: t.get("size").and_then(|x| x.as_u64()).unwrap_or(0),
            seeders: t.pointer("/swarm/seeders").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            leechers: t.pointer("/swarm/leechers").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            source: "SolidTorrents".to_string(),
            category: t.get("category").and_then(|x| x.as_str()).unwrap_or("General").to_string(),
        });
    }
    out
}

async fn search_archive(c: &reqwest::Client, q: &str) -> Vec<SearchResultItem> {
    let url = format!(
        "https://archive.org/advancedsearch.php?q={} AND mediatype:(movies OR audio OR software OR data)&fl[]=identifier,title,item_size,downloads&rows=20&output=json",
        urlencoding::encode(q)
    );
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(v) = resp.json::<serde_json::Value>().await else { return vec![] };
    let mut out = Vec::new();
    let Some(docs) = v.pointer("/response/docs").and_then(|x| x.as_array()) else { return out };
    for doc in docs.iter().take(12) {
        let id = doc.get("identifier").and_then(|x| x.as_str()).unwrap_or("").trim();
        let title = doc.get("title").and_then(|x| x.as_str()).unwrap_or(id).trim().to_string();
        if id.is_empty() {
            continue;
        }
        let torrent_url = format!("https://archive.org/download/{id}/{id}_archive.torrent");
        out.push(SearchResultItem {
            name: format!("{title} (Archive.org)"),
            magnet: torrent_url,
            info_hash: String::new(),
            size_bytes: doc.get("item_size").and_then(|x| x.as_u64()).unwrap_or(0),
            seeders: (doc.get("downloads").and_then(|x| x.as_u64()).unwrap_or(1) / 100).clamp(1, 500) as u32,
            leechers: 0,
            source: "Internet Archive".to_string(),
            category: "Archive".to_string(),
        });
    }
    out
}

async fn search_eztv(c: &reqwest::Client, q: &str) -> Vec<SearchResultItem> {
    let url = "https://eztvx.to/api/get-torrents?limit=40&page=1";
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(v) = resp.json::<serde_json::Value>().await else { return vec![] };
    let q_low = q.to_ascii_lowercase();
    let mut out = Vec::new();
    let Some(arr) = v.get("torrents").and_then(|x| x.as_array()) else { return out };
    for t in arr {
        let title = t.get("title").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        if !title.to_ascii_lowercase().contains(&q_low) {
            continue;
        }
        let mag = t.get("magnet_url").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = t.get("hash").and_then(|x| x.as_str()).unwrap_or("").to_lowercase();
        if mag.is_empty() {
            continue;
        }
        out.push(SearchResultItem {
            name: title,
            magnet: mag,
            info_hash: ih,
            size_bytes: t.get("size_bytes").and_then(|x| x.as_str()).and_then(|s| s.parse().ok()).unwrap_or(0),
            seeders: t.get("seeds").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            leechers: t.get("peers").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            source: "EZTV".to_string(),
            category: "TV".to_string(),
        });
    }
    out
}

async fn search_rss_or_html(
    c: &reqwest::Client,
    url: &str,
    source_name: &str,
    cat: &str,
    filter_q: &str,
) -> Vec<SearchResultItem> {
    let Ok(resp) = c.get(url).send().await else { return vec![] };
    let Ok(body) = resp.text().await else { return vec![] };
    crate::search::custom::extract_torrents_from_feed_or_html(&body, source_name, cat, filter_q)
}

pub async fn run_indexer(source: &str, q: &str) -> Vec<SearchResultItem> {
    let Some(c) = client() else { return vec![] };
    let enc = urlencoding::encode(q);
    match source {
        "apibay" => search_apibay(&c, q).await,
        "archive" => search_archive(&c, q).await,
        "yts" => search_yts(&c, q).await,
        "torrentscsv" => search_torrentscsv(&c, q).await,
        "nyaa" => search_rss_or_html(&c, &format!("https://nyaa.si/?page=rss&q={enc}"), "Nyaa", "Anime", q).await,
        "solidtorrents" => search_solidtorrents(&c, q).await,
        "knaben" => search_rss_or_html(&c, &format!("https://knaben.eu/rss/{enc}"), "Knaben", "General", q).await,
        "bitsearch" => search_rss_or_html(&c, &format!("https://bitsearch.to/search?q={enc}&sort=seeders"), "BitSearch", "General", q).await,
        "eztv" => search_eztv(&c, q).await,
        "subsplease" => search_rss_or_html(&c, "https://subsplease.org/rss/?t&r=1080", "SubsPlease", "Anime", q).await,
        "tokyotosho" => search_rss_or_html(&c, &format!("https://www.tokyotosho.info/rss.php?terms={enc}"), "TokyoTosho", "Anime", q).await,
        "distrowatch" => search_rss_or_html(&c, "https://distrowatch.com/news/torrents.xml", "DistroWatch", "Linux", q).await,
        "linuxtracker" => search_rss_or_html(&c, "https://linuxtracker.org/rss.php", "LinuxTracker", "Linux", q).await,
        _ => vec![],
    }
}

pub fn available_sources() -> HashMap<&'static str, &'static str> {
    HashMap::from([
        ("all", "All Indexes"),
        ("apibay", "APIBay"),
        ("archive", "Internet Archive"),
        ("yts", "YTS Movies"),
        ("torrentscsv", "Torrents-CSV"),
        ("nyaa", "Nyaa"),
        ("solidtorrents", "SolidTorrents"),
        ("knaben", "Knaben"),
        ("bitsearch", "BitSearch"),
        ("eztv", "EZTV"),
        ("subsplease", "SubsPlease"),
        ("tokyotosho", "TokyoTosho"),
        ("distrowatch", "DistroWatch"),
        ("linuxtracker", "LinuxTracker"),
    ])
}
