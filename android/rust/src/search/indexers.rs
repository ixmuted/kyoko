use crate::security::{
    coerce_proxy_for_privacy, format_reqwest_error, is_explicit_private_ip, read_body_limited,
    validate_external_url_no_dns,
};
use crate::util::{build_canonical_magnet, is_magnet_uri};
use serde::{Deserialize, Serialize};
use std::collections::HashMap;
use std::net::{IpAddr, SocketAddr};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::OnceLock;
use std::time::Duration;

const MAX_SEARCH_BODY_BYTES: usize = 4 * 1024 * 1024;
const MAX_DOH_BODY_BYTES: usize = 64 * 1024;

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
static SEARCH_DOH: OnceLock<AtomicBool> = OnceLock::new();
static SEARCH_REMOTE_DNS: OnceLock<AtomicBool> = OnceLock::new();
static SHARED_CLIENT: OnceLock<parking_lot::RwLock<(String, bool, bool, Option<reqwest::Client>)>> =
    OnceLock::new();
static DOH_CLIENT: OnceLock<Option<reqwest::Client>> = OnceLock::new();

pub fn set_search_proxy(proxy: &str) {
    let lock = SEARCH_PROXY.get_or_init(|| parking_lot::RwLock::new(String::new()));
    *lock.write() = proxy.trim().to_string();
}

pub fn set_search_doh(enabled: bool) {
    SEARCH_DOH
        .get_or_init(|| AtomicBool::new(false))
        .store(enabled, Ordering::Relaxed);
}

pub fn set_search_remote_dns(enabled: bool) {
    SEARCH_REMOTE_DNS
        .get_or_init(|| AtomicBool::new(false))
        .store(enabled, Ordering::Relaxed);
}

pub fn is_search_doh_enabled() -> bool {
    SEARCH_DOH
        .get_or_init(|| AtomicBool::new(false))
        .load(Ordering::Relaxed)
}

pub fn is_search_remote_dns() -> bool {
    SEARCH_REMOTE_DNS
        .get_or_init(|| AtomicBool::new(false))
        .load(Ordering::Relaxed)
}

pub fn current_search_proxy() -> String {
    SEARCH_PROXY
        .get_or_init(|| parking_lot::RwLock::new(String::new()))
        .read()
        .clone()
}

fn doh_http_client() -> Option<reqwest::Client> {
    DOH_CLIENT
        .get_or_init(|| {
            reqwest::Client::builder()
                .connect_timeout(Duration::from_secs(3))
                .timeout(Duration::from_secs(3))
                .user_agent("Kyoko/1.2 (+https://github.com/ixmuted/kyoko)")
                .build()
                .ok()
        })
        .clone()
}

async fn doh_query_type(client: &reqwest::Client, clean: &str, qtype: &str, want_type: u64) -> Vec<IpAddr> {
    let url = format!(
        "https://1.1.1.1/dns-query?name={}&type={qtype}",
        urlencoding::encode(clean)
    );
    let Ok(mut resp) = client
        .get(&url)
        .header("Accept", "application/dns-json")
        .send()
        .await
    else {
        return Vec::new();
    };
    if !resp.status().is_success() {
        return Vec::new();
    }
    let Ok(raw) = read_body_limited(&mut resp, MAX_DOH_BODY_BYTES).await else {
        return Vec::new();
    };
    let Ok(body) = serde_json::from_slice::<serde_json::Value>(&raw) else {
        return Vec::new();
    };
    let Some(answers) = body.get("Answer").and_then(|v| v.as_array()) else {
        return Vec::new();
    };
    let mut addrs = Vec::new();
    for ans in answers {
        if ans.get("type").and_then(|v| v.as_u64()) == Some(want_type) {
            if let Some(ip_str) = ans.get("data").and_then(|v| v.as_str()) {
                if let Ok(ip) = ip_str.parse::<IpAddr>() {
                    if !is_explicit_private_ip(ip) && !addrs.contains(&ip) {
                        addrs.push(ip);
                    }
                }
            }
        }
    }
    addrs
}

async fn doh_resolve_host_addrs(host: &str) -> Vec<IpAddr> {
    let clean = host.trim();
    if !is_search_doh_enabled() || clean.is_empty() || !current_search_proxy().is_empty() {
        return Vec::new();
    }
    let Some(client) = doh_http_client() else {
        return Vec::new();
    };
    let (mut v6, v4) = tokio::join!(
        doh_query_type(&client, clean, "AAAA", 28),
        doh_query_type(&client, clean, "A", 1)
    );
    for ip in v4 {
        if !v6.contains(&ip) {
            v6.push(ip);
        }
    }
    v6
}

pub async fn doh_resolve_host(host: &str) -> Option<IpAddr> {
    doh_resolve_host_addrs(host).await.into_iter().next()
}

struct DohDnsResolver;

impl reqwest::dns::Resolve for DohDnsResolver {
    fn resolve(&self, name: reqwest::dns::Name) -> reqwest::dns::Resolving {
        let host = name.as_str().to_string();
        Box::pin(async move {
            let clean = host.trim().trim_matches(|c| c == '[' || c == ']').trim_end_matches('.');
            if let Ok(ip) = clean.parse::<IpAddr>() {
                let iter: reqwest::dns::Addrs =
                    Box::new(std::iter::once(SocketAddr::new(ip, 0)));
                return Ok(iter);
            }
            let doh_ips = doh_resolve_host_addrs(clean).await;
            if !doh_ips.is_empty() {
                let addrs: Vec<SocketAddr> =
                    doh_ips.into_iter().map(|ip| SocketAddr::new(ip, 0)).collect();
                let iter: reqwest::dns::Addrs = Box::new(addrs.into_iter());
                return Ok(iter);
            }
            // Fall back to the platform resolver (e.g. IPv6-only NAT64 where 1.1.1.1 is unreachable).
            let fallback: Vec<SocketAddr> = tokio::net::lookup_host((clean, 0))
                .await
                .map_err(|e| Box::new(e) as Box<dyn std::error::Error + Send + Sync>)?
                .collect();
            let iter: reqwest::dns::Addrs = Box::new(fallback.into_iter());
            Ok(iter)
        })
    }
}

pub fn shared_client() -> Option<reqwest::Client> {
    let raw_proxy = current_search_proxy();
    let remote_dns = is_search_remote_dns();
    let doh_enabled = is_search_doh_enabled();
    let eff_proxy = coerce_proxy_for_privacy(&raw_proxy, remote_dns);
    let cache = SHARED_CLIENT
        .get_or_init(|| parking_lot::RwLock::new((String::new(), false, false, None)));
    {
        let r = cache.read();
        if r.0 == eff_proxy && r.1 == remote_dns && r.2 == doh_enabled && r.3.is_some() {
            return r.3.clone();
        }
    }
    let mut b = reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(8))
        .timeout(Duration::from_secs(14))
        .pool_max_idle_per_host(8)
        .user_agent("Kyoko/1.2 (+https://github.com/ixmuted/kyoko)")
        .redirect(reqwest::redirect::Policy::custom(move |attempt| {
            if attempt.previous().len() >= 5 {
                return attempt.error("Too many redirects (SSRF guard).");
            }
            let target = attempt.url().as_str();
            match validate_external_url_no_dns(target) {
                Ok(_) => attempt.follow(),
                Err(msg) => attempt.error(msg),
            }
        }));
    if !eff_proxy.is_empty() {
        // Fail closed: never fall back to a direct client if the configured proxy is invalid.
        // Skip local DNS resolution when a proxy is active to prevent DNS leaks.
        let px = reqwest::Proxy::all(&eff_proxy).ok()?;
        b = b.proxy(px);
    } else if doh_enabled {
        // Use Cloudflare DoH only when explicitly enabled in Settings, with platform DNS fallback.
        b = b.dns_resolver(std::sync::Arc::new(DohDnsResolver));
    }
    let built = b.build().ok();
    let mut w = cache.write();
    *w = (eff_proxy, remote_dns, doh_enabled, built.clone());
    built
}

async fn read_json_limited(
    resp: &mut reqwest::Response,
    label: &str,
) -> Result<serde_json::Value, String> {
    let raw = read_body_limited(resp, MAX_SEARCH_BODY_BYTES)
        .await
        .map_err(|e| format!("{label}: {e}"))?;
    serde_json::from_slice(&raw).map_err(|e| format!("{label} parse error: {e}"))
}

pub fn format_human_size_to_bytes(s: &str) -> u64 {
    let low = s.trim().to_ascii_uppercase().replace("IB", "B");
    let parts: Vec<&str> = low.split_whitespace().collect();
    if parts.is_empty() {
        return 0;
    }
    let val: f64 = parts[0].replace(',', "").parse().unwrap_or(0.0);
    if !val.is_finite() || val < 0.0 {
        return 0;
    }
    let unit = parts.get(1).copied().unwrap_or("");
    let mult = match unit {
        "TB" | "T" => 1024.0 * 1024.0 * 1024.0 * 1024.0,
        "GB" | "G" => 1024.0 * 1024.0 * 1024.0,
        "MB" | "M" => 1024.0 * 1024.0,
        "KB" | "K" => 1024.0,
        _ => 1.0,
    };
    let prod = val * mult;
    if !prod.is_finite() || prod < 0.0 {
        return 0;
    }
    prod.min(u64::MAX as f64) as u64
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
        "size": 100,
        "from": 0,
        "hide_unsafe": true,
    });
    let mut resp = c
        .post("https://api.knaben.org/v1")
        .json(&payload)
        .send()
        .await
        .map_err(|e| format!("Knaben: {}", format_reqwest_error(&e)))?;
    if !resp.status().is_success() {
        return Err(format!("Knaben returned HTTP {}", resp.status().as_u16()));
    }
    let v = read_json_limited(&mut resp, "Knaben").await?;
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
        if name.is_empty() || (ih.len() != 40 && !is_magnet_uri(&raw_mag)) {
            continue;
        }
        let magnet = if is_magnet_uri(&raw_mag) {
            raw_mag
        } else {
            build_canonical_magnet(&ih, &name, &[])
        };
        let seeders = h
            .get("liveSeeders")
            .or_else(|| h.get("seeders"))
            .and_then(|x| x.as_u64())
            .and_then(|n| u32::try_from(n).ok().or(Some(u32::MAX)))
            .unwrap_or(0);
        let leechers = h
            .get("livePeers")
            .or_else(|| h.get("peers"))
            .and_then(|x| x.as_u64())
            .and_then(|n| u32::try_from(n).ok().or(Some(u32::MAX)))
            .unwrap_or(0);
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
    let mut out = Vec::new();
    let mut after: Option<String> = None;
    let enc = urlencoding::encode(q);
    for page_idx in 0..3 {
        let url = match &after {
            Some(tok) => format!("https://torrents-csv.com/service/search?q={enc}&size=100&after={}", urlencoding::encode(tok)),
            None => format!("https://torrents-csv.com/service/search?q={enc}&size=100"),
        };
        let mut resp = match c.get(url).send().await {
            Ok(r) => r,
            Err(e) if page_idx == 0 => return Err(format!("Torrents-CSV: {}", format_reqwest_error(&e))),
            Err(_) => break,
        };
        if !resp.status().is_success() {
            if page_idx == 0 {
                return Err(format!("Torrents-CSV returned HTTP {}", resp.status().as_u16()));
            }
            break;
        }
        let v = match read_json_limited(&mut resp, "Torrents-CSV").await {
            Ok(val) => val,
            Err(e) if page_idx == 0 => return Err(e),
            Err(_) => break,
        };
        let Some(arr) = v.get("torrents").and_then(|x| x.as_array()) else {
            break;
        };
        if arr.is_empty() {
            break;
        }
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
                seeders: u32::try_from(t.get("seeders").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
                leechers: u32::try_from(t.get("leechers").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
                source: "Torrents-CSV".to_string(),
                category: "General".to_string(),
            });
        }
        let next_tok = v.get("next").and_then(|x| {
            x.as_str().map(String::from).or_else(|| x.as_i64().map(|n| n.to_string())).or_else(|| x.as_u64().map(|n| n.to_string()))
        });
        match next_tok {
            Some(tok) if !tok.is_empty() && Some(tok.as_str()) != after.as_deref() => after = Some(tok),
            _ => break,
        }
    }
    Ok(out)
}

async fn search_bitsearch(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let enc = urlencoding::encode(q);
    let mut out = Vec::new();
    let mut last_err: Option<String> = None;
    let bases = ["https://bitsearch.eu", "https://bitsearch.to"];
    for page in 1u32..=2 {
        let mut resp_opt = None;
        for base in bases {
            let url = format!("{base}/api/v1/search?q={enc}&sort=seeders&limit=100&page={page}");
            match c.get(&url).header("Accept", "application/json").send().await {
                Ok(r) if r.status().is_success() => {
                    resp_opt = Some(r);
                    break;
                }
                Ok(r) => {
                    if last_err.is_none() {
                        last_err = Some(format!("BitSearch returned HTTP {}", r.status().as_u16()));
                    }
                }
                Err(e) => {
                    if last_err.is_none() {
                        last_err = Some(format!("BitSearch: {}", format_reqwest_error(&e)));
                    }
                }
            }
        }
        let Some(mut resp) = resp_opt else {
            break;
        };
        if !resp.status().is_success() {
            last_err = Some(format!("BitSearch returned HTTP {}", resp.status().as_u16()));
            break;
        }
        let v = match read_json_limited(&mut resp, "BitSearch").await {
            Ok(val) => val,
            Err(e) => {
                last_err = Some(e);
                break;
            }
        };
        let arr_opt = v.get("results").and_then(|x| x.as_array()).or_else(|| v.as_array());
        let Some(arr) = arr_opt else {
            break;
        };
        if arr.is_empty() {
            break;
        }
        for t in arr.iter().take(100) {
            let title = t
                .get("title")
                .or_else(|| t.get("name"))
                .and_then(|x| x.as_str())
                .unwrap_or("")
                .trim()
                .to_string();
            let ih = t
                .get("infohash")
                .or_else(|| t.get("info_hash"))
                .and_then(|x| x.as_str())
                .unwrap_or("")
                .trim()
                .to_lowercase();
        let mag = t
            .get("magnet")
            .and_then(|x| x.as_str())
            .map(|s| s.trim().to_string())
            .filter(|s| is_magnet_uri(s))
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
            seeders: u32::try_from(t.get("seeders").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
            leechers: u32::try_from(t.get("leechers").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
                source: "BitSearch".to_string(),
                category: "General".to_string(),
            });
        }
        if arr.len() < 40 {
            break;
        }
    }
    if out.is_empty() {
        if let Some(err) = last_err {
            return Err(err);
        }
    }
    Ok(out)
}

async fn search_archive(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = format!(
        "https://archive.org/advancedsearch.php?q={} AND mediatype:(movies OR audio OR software OR data)&fl[]=identifier,title,item_size,downloads&rows=100&output=json",
        urlencoding::encode(q)
    );
    let mut resp = c.get(url).send().await.map_err(|e| format!("Archive.org: {}", format_reqwest_error(&e)))?;
    if !resp.status().is_success() {
        return Err(format!("Archive.org returned HTTP {}", resp.status().as_u16()));
    }
    let v = read_json_limited(&mut resp, "Archive.org").await?;
    let mut out = Vec::new();
    let Some(docs) = v.pointer("/response/docs").and_then(|x| x.as_array()) else {
        return Ok(out);
    };
    for doc in docs.iter().take(100) {
        let id = doc.get("identifier").and_then(|x| x.as_str()).unwrap_or("").trim();
        let title = doc.get("title").and_then(|x| x.as_str()).unwrap_or(id).trim().to_string();
        if id.is_empty() {
            continue;
        }
        let enc_id = urlencoding::encode(id);
        let torrent_url = format!("https://archive.org/download/{enc_id}/{enc_id}_archive.torrent");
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
    let url = "https://eztvx.to/api/get-torrents?limit=100&page=1";
    let mut resp = c.get(url).send().await.map_err(|e| format!("EZTV: {}", format_reqwest_error(&e)))?;
    if !resp.status().is_success() {
        return Err(format!("EZTV returned HTTP {}", resp.status().as_u16()));
    }
    let v = read_json_limited(&mut resp, "EZTV").await?;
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
        if !is_magnet_uri(&mag) {
            continue;
        }
        out.push(SearchResultItem {
            name: title,
            magnet: mag,
            info_hash: ih,
            size_bytes: t.get("size_bytes").and_then(|x| x.as_str()).and_then(|s| s.parse().ok()).unwrap_or(0),
            seeders: u32::try_from(t.get("seeds").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
            leechers: u32::try_from(t.get("peers").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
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
    let mut resp = c.get(url).send().await.map_err(|e| format!("{source_name}: {}", format_reqwest_error(&e)))?;
    if !resp.status().is_success() {
        return Err(format!("{source_name} returned HTTP {}", resp.status().as_u16()));
    }
    let raw = read_body_limited(&mut resp, MAX_SEARCH_BODY_BYTES)
        .await
        .map_err(|e| format!("{source_name}: {e}"))?;
    let body = String::from_utf8(raw)
        .unwrap_or_else(|e| String::from_utf8_lossy(e.as_bytes()).into_owned());
    Ok(crate::search::custom::extract_torrents_from_feed_or_html(
        &body,
        source_name,
        cat,
        filter_q,
    ))
}

async fn search_apibay(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = format!("https://apibay.org/q.php?q={}", urlencoding::encode(q));
    let mut resp = c.get(url).send().await.map_err(|e| format!("APIBay: {}", format_reqwest_error(&e)))?;
    if !resp.status().is_success() {
        return Err(format!("APIBay returned HTTP {}", resp.status().as_u16()));
    }
    let raw = read_body_limited(&mut resp, MAX_SEARCH_BODY_BYTES).await.map_err(|e| format!("APIBay: {e}"))?;
    let trimmed = String::from_utf8_lossy(&raw);
    let trimmed = trimmed.trim_start();
    if !trimmed.starts_with('[') && !trimmed.starts_with('{') {
        return Ok(vec![]);
    }
    let v: serde_json::Value = serde_json::from_str(trimmed).map_err(|e| format!("APIBay parse: {e}"))?;
    let mut out = Vec::new();
    let Some(arr) = v.as_array() else { return Ok(out); };
    for t in arr.iter().take(100) {
        let name = t.get("name").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = t.get("info_hash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
        if name.is_empty() || ih.len() != 40 || ih.chars().all(|ch| ch == '0') {
            continue;
        }
        let size_bytes = t.get("size").and_then(|x| x.as_u64().or_else(|| x.as_str().and_then(|s| s.parse().ok()))).unwrap_or(0);
        let seeders = t.get("seeders").and_then(|x| x.as_u64().or_else(|| x.as_str().and_then(|s| s.parse().ok()))).and_then(|n| u32::try_from(n).ok()).unwrap_or(0);
        let leechers = t.get("leechers").and_then(|x| x.as_u64().or_else(|| x.as_str().and_then(|s| s.parse().ok()))).and_then(|n| u32::try_from(n).ok()).unwrap_or(0);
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
    Ok(out)
}

async fn search_yts(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let enc = urlencoding::encode(q);
    let mut last_err: Option<String> = None;
    for host in ["yts.lt", "yts.am", "yts.bz", "yts.mx"] {
        let url = format!("https://{host}/api/v2/list_movies.json?query_term={enc}&limit=50&page=1");
        let mut resp = match c.get(url).send().await {
            Ok(r) => r,
            Err(e) => {
                last_err = Some(format!("YTS: {}", format_reqwest_error(&e)));
                continue;
            }
        };
        if !resp.status().is_success() {
            last_err = Some(format!("YTS returned HTTP {}", resp.status().as_u16()));
            continue;
        }
        let v = match read_json_limited(&mut resp, "YTS").await {
            Ok(val) => val,
            Err(e) => {
                last_err = Some(e);
                continue;
            }
        };
        let mut out = Vec::new();
        if let Some(movies) = v.pointer("/data/movies").and_then(|x| x.as_array()) {
            for mv in movies {
                let title = mv.get("title").and_then(|x| x.as_str()).unwrap_or("").trim();
                let year = mv.get("year").and_then(|x| x.as_u64()).map(|y| y.to_string()).unwrap_or_default();
                let base_title = if year.is_empty() { title.to_string() } else { format!("{title} ({year})") };
                if let Some(tors) = mv.get("torrents").and_then(|x| x.as_array()) {
                    for t in tors.iter().take(4) {
                        let ih = t.get("hash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
                        if ih.len() != 40 { continue; }
                        let qual = t.get("quality").and_then(|x| x.as_str()).unwrap_or("");
                        let typ = t.get("type").and_then(|x| x.as_str()).unwrap_or("");
                        let name = format!("{base_title} [{qual} {typ}]").trim().to_string();
                        out.push(SearchResultItem {
                            magnet: build_canonical_magnet(&ih, &name, &[]),
                            name,
                            info_hash: ih,
                            size_bytes: t.get("size_bytes").and_then(|x| x.as_u64()).unwrap_or(0),
                            seeders: u32::try_from(t.get("seeds").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
                            leechers: u32::try_from(t.get("peers").and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
                            source: "YTS".to_string(),
                            category: "Movies".to_string(),
                        });
                    }
                }
            }
        }
        return Ok(out);
    }
    Err(last_err.unwrap_or_else(|| "YTS mirrors unreachable".to_string()))
}

async fn search_solidtorrents(c: &reqwest::Client, q: &str) -> Result<Vec<SearchResultItem>, String> {
    let url = format!("https://solidtorrents.to/api/v1/search?q={}&sort=seeders&page=1", urlencoding::encode(q));
    let mut resp = c.get(url).send().await.map_err(|e| format!("SolidTorrents: {}", format_reqwest_error(&e)))?;
    if !resp.status().is_success() {
        return Err(format!("SolidTorrents returned HTTP {}", resp.status().as_u16()));
    }
    let v = read_json_limited(&mut resp, "SolidTorrents").await?;
    let mut out = Vec::new();
    let Some(arr) = v.get("results").and_then(|x| x.as_array()) else { return Ok(out); };
    for t in arr.iter().take(50) {
        let name = t.get("title").and_then(|x| x.as_str()).unwrap_or("").trim().to_string();
        let ih = t.get("infohash").and_then(|x| x.as_str()).unwrap_or("").trim().to_lowercase();
        let mag = t.get("magnet").and_then(|x| x.as_str()).map(|s| s.trim().to_string()).filter(|s| is_magnet_uri(s)).unwrap_or_else(|| {
            if ih.len() == 40 { build_canonical_magnet(&ih, &name, &[]) } else { String::new() }
        });
        if name.is_empty() || mag.is_empty() { continue; }
        let sw = t.get("swarm");
        out.push(SearchResultItem {
            name,
            magnet: mag,
            info_hash: ih,
            size_bytes: t.get("size").and_then(|x| x.as_u64()).unwrap_or(0),
            seeders: u32::try_from(sw.and_then(|s| s.get("seeders")).or_else(|| t.get("seeders")).and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
            leechers: u32::try_from(sw.and_then(|s| s.get("leechers")).or_else(|| t.get("leechers")).and_then(|x| x.as_u64()).unwrap_or(0)).unwrap_or(u32::MAX),
            source: "SolidTorrents".to_string(),
            category: "General".to_string(),
        });
    }
    Ok(out)
}

pub async fn run_indexer(source: &str, q: &str, sort_by: &str) -> Result<Vec<SearchResultItem>, String> {
    let Some(c) = shared_client() else {
        return Err("Network client unavailable.".to_string());
    };
    let enc = urlencoding::encode(q);
    match source {
        "apibay" => search_apibay(&c, q).await,
        "knaben" => search_knaben(&c, q, sort_by).await,
        "torrentscsv" => search_torrentscsv(&c, q).await,
        "bitsearch" => search_bitsearch(&c, q).await,
        "solidtorrents" => search_solidtorrents(&c, q).await,
        "yts" => search_yts(&c, q).await,
        "archive" => search_archive(&c, q).await,
        "nyaa" => search_rss_or_html(&c, &format!("https://nyaa.si/?page=rss&q={enc}"), "Nyaa", "Anime", q).await,
        "eztv" => search_eztv(&c, q).await,
        "subsplease" => search_rss_or_html(&c, "https://subsplease.org/rss/?t&r=1080", "SubsPlease", "Anime", q).await,
        "tokyotosho" => search_rss_or_html(&c, &format!("https://www.tokyotosho.info/rss.php?terms={enc}"), "TokyoTosho", "Anime", q).await,
        "distrowatch" => search_rss_or_html(&c, "https://distrowatch.com/news/torrents.xml", "DistroWatch", "Linux", q).await,
        "linuxtracker" => search_rss_or_html(&c, "https://linuxtracker.org/rss_torrents.php?feed=dl", "LinuxTracker", "Linux", q).await,
        _ => Ok(vec![]),
    }
}

pub fn available_sources() -> HashMap<&'static str, &'static str> {
    HashMap::from([
        ("all", "All Sources"),
        ("apibay", "APIBay"),
        ("knaben", "Knaben"),
        ("torrentscsv", "Torrents-CSV"),
        ("bitsearch", "BitSearch"),
        ("solidtorrents", "SolidTorrents"),
        ("yts", "YTS Movies"),
        ("nyaa", "Nyaa"),
        ("archive", "Archive.org"),
        ("eztv", "EZTV"),
        ("subsplease", "SubsPlease"),
        ("tokyotosho", "TokyoTosho"),
        ("distrowatch", "DistroWatch"),
        ("linuxtracker", "LinuxTracker"),
    ])
}
