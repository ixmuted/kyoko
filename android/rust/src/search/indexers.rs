use crate::util::build_canonical_magnet;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::sync::OnceLock;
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

static SEARCH_PROXY: OnceLock<parking_lot::RwLock<String>> = OnceLock::new();
static SEARCH_DOH: OnceLock<std::sync::atomic::AtomicBool> = OnceLock::new();
static SHARED_CLIENT: OnceLock<parking_lot::RwLock<(String, Option<reqwest::Client>)>> = OnceLock::new();

pub fn set_search_proxy(proxy: &str) {
    let lock = SEARCH_PROXY.get_or_init(|| parking_lot::RwLock::new(String::new()));
    *lock.write() = proxy.trim().to_string();
}

pub fn set_search_doh(enabled: bool) {
    SEARCH_DOH
        .get_or_init(|| std::sync::atomic::AtomicBool::new(false))
        .store(enabled, std::sync::atomic::Ordering::Relaxed);
}

pub fn is_search_doh_enabled() -> bool {
    SEARCH_DOH
        .get_or_init(|| std::sync::atomic::AtomicBool::new(false))
        .load(std::sync::atomic::Ordering::Relaxed)
}

pub fn current_search_proxy() -> String {
    SEARCH_PROXY
        .get_or_init(|| parking_lot::RwLock::new(String::new()))
        .read()
        .clone()
}

pub async fn doh_resolve_host(host: &str) -> Option<std::net::IpAddr> {
    if !is_search_doh_enabled() || host.is_empty() {
        return None;
    }
    let client = shared_client()?;
    let url = format!("https://1.1.1.1/dns-query?name={host}&type=A");
    let resp = client
        .get(&url)
        .header("Accept", "application/dns-json")
        .timeout(Duration::from_secs(3))
        .send()
        .await
        .ok()?;
    let body: serde_json::Value = resp.json().await.ok()?;
    let answers = body.get("Answer")?.as_array()?;
    for ans in answers {
        if ans.get("type").and_then(|v| v.as_u64()) == Some(1) {
            if let Some(ip_str) = ans.get("data").and_then(|v| v.as_str()) {
                if let Ok(ip) = ip_str.parse::<std::net::IpAddr>() {
                    return Some(ip);
                }
            }
        }
    }
    None
}

pub fn shared_client() -> Option<reqwest::Client> {
    let wanted = current_search_proxy();
    let cache = SHARED_CLIENT.get_or_init(|| parking_lot::RwLock::new((String::new(), None)));
    {
        let r = cache.read();
        if r.0 == wanted && r.1.is_some() {
            return r.1.clone();
        }
    }
    let mut b = reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(6))
        .timeout(Duration::from_secs(10))
        .pool_max_idle_per_host(8)
        .user_agent("Kyoko/1.2 (+https://github.com/ixmuted/kyoko)");
    if !wanted.is_empty() {
        if let Ok(px) = reqwest::Proxy::all(&wanted) {
            b = b.proxy(px);
        }
    }
    let built = b.build().ok();
    let mut w = cache.write();
    *w = (wanted, built.clone());
    built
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

async fn search_knaben(
    c: &reqwest::Client,
    q: &str,
    sort_by: &str,
) -> Result<Vec<SearchResultItem>, String> {
    let (order_by, order_dir) = match sort_by {
        "size" => ("bytes", "desc"),
        "name" => ("title", "asc"),
        _ => ("seeders", "desc"),
    };
    let payload = serde_json::json!({
        "query": q,
        "search_field": "title",
        "order_by": order_by,
        "order_direction": order_dir,
        "size": 30,
        "from": 0,
        "hide_unsafe": true,
    });
    let resp = c
        .post("https://api.knaben.org/v1")
        .json(&payload)
        .send()
        .await
        .map_err(|e| format!("Knaben: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("Knaben returned HTTP {}", resp.status().as_u16()));
    }
    let v = resp
        .json::<serde_json::Value>()
        .await
        .map_err(|e| format!("Knaben parse error: {e}"))?;
    let mut out = Vec::new();
    let Some(hits) = v.get("hits").and_then(|x| x.as_array()) else {
        return Ok(out);
    };
    for h in hits {
        let virus_score = h.get("virusDetection").and_then(|x| x.as_f64()).unwrap_or(0.0);
        if virus_score >= 0.9 {
            continue;
        }
        let name = h.get("title").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = h.get("hash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
        let raw_mag = h.get("magnetUrl").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        if name.is_empty() || (ih.len() != 40 && raw_mag.is_empty()) {
            continue;
        }
        let magnet = if raw_mag.starts_with("magnet:?") {
            raw_mag
        } else {
            build_canonical_magnet(&ih, &name, &[])
        };
        let seeders = h
            .get("liveSeeders")
            .or_else(|| h.get("seeders"))
            .and_then(|x| x.as_u64())
            .unwrap_or(0) as u32;
        let leechers = h
            .get("livePeers")
            .or_else(|| h.get("peers"))
            .and_then(|x| x.as_u64())
            .unwrap_or(0) as u32;
        let tracker = h
            .get("tracker")
            .and_then(|x| x.as_str())
            .map(|s| s.trim())
            .filter(|s| !s.is_empty())
            .unwrap_or("Knaben");
        out.push(SearchResultItem {
            name,
            magnet,
            info_hash: ih,
            size_bytes: h.get("bytes").and_then(|x| x.as_u64()).unwrap_or(0),
            seeders,
            leechers,
            source: tracker.to_string(),
            category: h
                .get("category")
                .and_then(|x| x.as_str())
                .unwrap_or("General")
                .to_string(),
        });
    }
    Ok(out)
}

async fn search_torrentscsv(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = format!("https://torrents-csv.com/service/search?q={}&size=30", urlencoding::encode(q));
    let resp = c.get(url).send().await.map_err(|e| format!("Torrents-CSV: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("Torrents-CSV returned HTTP {}", resp.status().as_u16()));
    }
    let v = resp
        .json::<serde_json::Value>()
        .await
        .map_err(|e| format!("Torrents-CSV parse error: {e}"))?;
    let mut out = Vec::new();
    let Some(arr) = v.get("torrents").and_then(|x| x.as_array()) else {
        return Ok(out);
    };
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
    Ok(out)
}

async fn search_bitsearch(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = format!("https://bitsearch.eu/api/v1/search?q={}", urlencoding::encode(q));
    let resp = c.get(url).send().await.map_err(|e| format!("BitSearch: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("BitSearch returned HTTP {}", resp.status().as_u16()));
    }
    let v = resp
        .json::<serde_json::Value>()
        .await
        .map_err(|e| format!("BitSearch parse error: {e}"))?;
    let mut out = Vec::new();
    let Some(arr) = v.get("results").and_then(|x| x.as_array()) else {
        return Ok(out);
    };
    for t in arr.iter().take(25) {
        let title = t.get("title").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = t.get("infohash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
        let mag = t
            .get("magnet")
            .and_then(|x| x.as_str())
            .map(|s| s.trim().to_string())
            .filter(|s| s.starts_with("magnet:?"))
            .unwrap_or_else(|| {
                if ih.len() == 40 {
                    build_canonical_magnet(&ih, &title, &[])
                } else {
                    String::new()
                }
            });
        if title.is_empty() || mag.is_empty() {
            continue;
        }
        let size_bytes = t
            .get("size")
            .and_then(|x| x.as_u64().or_else(|| x.as_str().and_then(|s| s.parse().ok())))
            .unwrap_or(0);
        out.push(SearchResultItem {
            name: title,
            magnet: mag,
            info_hash: ih,
            size_bytes,
            seeders: t.get("seeders").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            leechers: t.get("leechers").and_then(|x| x.as_u64()).unwrap_or(0) as u32,
            source: "BitSearch".to_string(),
            category: "General".to_string(),
        });
    }
    Ok(out)
}

async fn search_archive(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = format!(
        "https://archive.org/advancedsearch.php?q={} AND mediatype:(movies OR audio OR software OR data)&fl[]=identifier,title,item_size,downloads&rows=18&output=json",
        urlencoding::encode(q)
    );
    let resp = c.get(url).send().await.map_err(|e| format!("Archive.org: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("Archive.org returned HTTP {}", resp.status().as_u16()));
    }
    let v = resp
        .json::<serde_json::Value>()
        .await
        .map_err(|e| format!("Archive.org parse error: {e}"))?;
    let mut out = Vec::new();
    let Some(docs) = v.pointer("/response/docs").and_then(|x| x.as_array()) else {
        return Ok(out);
    };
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
            source: "Archive.org".to_string(),
            category: "Archive".to_string(),
        });
    }
    Ok(out)
}

async fn search_eztv(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = "https://eztvx.to/api/get-torrents?limit=40&page=1";
    let resp = c.get(url).send().await.map_err(|e| format!("EZTV: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("EZTV returned HTTP {}", resp.status().as_u16()));
    }
    let v = resp
        .json::<serde_json::Value>()
        .await
        .map_err(|e| format!("EZTV parse error: {e}"))?;
    let q_low = q.to_ascii_lowercase();
    let mut out = Vec::new();
    let Some(arr) = v.get("torrents").and_then(|x| x.as_array()) else {
        return Ok(out);
    };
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
    Ok(out)
}

async fn search_rss_or_html(
    c: &reqwest::Client,
    url: &str,
    source_name: &str,
    cat: &str,
    filter_q: &str,
) -> Result<Vec<SearchResultItem>, String> {
    let resp = c.get(url).send().await.map_err(|e| format!("{source_name}: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("{source_name} returned HTTP {}", resp.status().as_u16()));
    }
    let body = resp.text().await.map_err(|e| format!("{source_name}: {e}"))?;
    Ok(crate::search::custom::extract_torrents_from_feed_or_html(
        &body,
        source_name,
        cat,
        filter_q,
    ))
}

pub async fn run_indexer(source: &str, q: &str, sort_by: &str) -> Result<Vec<SearchResultItem>, String> {
    let Some(c) = shared_client() else {
        return Err("Network client unavailable.".to_string());
    };
    let enc = urlencoding::encode(q);
    match source {
        "knaben" => search_knaben(&c, q, sort_by).await,
        "torrentscsv" => search_torrentscsv(&c, q).await,
        "bitsearch" | "solidtorrents" => search_bitsearch(&c, q).await,
        "archive" => search_archive(&c, q).await,
        "nyaa" => search_rss_or_html(&c, &format!("https://nyaa.si/?page=rss&q={enc}"), "Nyaa", "Anime", q).await,
        "eztv" => search_eztv(&c, q).await,
        "subsplease" => search_rss_or_html(&c, "https://subsplease.org/rss/?t&r=1080", "SubsPlease", "Anime", q).await,
        "tokyotosho" => search_rss_or_html(&c, &format!("https://www.tokyotosho.info/rss.php?terms={enc}"), "TokyoTosho", "Anime", q).await,
        "distrowatch" => search_rss_or_html(&c, "https://distrowatch.com/news/torrents.xml", "DistroWatch", "Linux", q).await,
        "linuxtracker" => search_rss_or_html(&c, "https://linuxtracker.org/rss.php", "LinuxTracker", "Linux", q).await,
        _ => Ok(vec![]),
    }
}

pub fn available_sources() -> HashMap<&'static str, &'static str> {
    HashMap::from([
        ("all", "All Sources"),
        ("knaben", "Knaben"),
        ("torrentscsv", "Torrents-CSV"),
        ("bitsearch", "BitSearch"),
        ("nyaa", "Nyaa"),
        ("archive", "Archive.org"),
        ("eztv", "EZTV"),
        ("distrowatch", "Linux Distros"),
    ])
}
