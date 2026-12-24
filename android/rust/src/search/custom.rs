use crate::search::indexers::SearchResultItem;
use crate::util::{build_canonical_magnet, extract_info_hash, extract_magnet_name};
use quick_xml::events::Event;
use quick_xml::Reader;
use regex::Regex;
use std::collections::HashSet;
use std::sync::OnceLock;

fn re_magnet() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r#"magnet:\?xt=urn:(?:btih:[a-fA-F0-9]{40}|btih:[a-zA-Z2-7]{32}|btmh:1220[a-fA-F0-9]{64})[^\s"'<>]*"#).unwrap())
}

fn re_torrent_link() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r#"https?://[^\s"'<>]+\.torrent(?:\?[^\s"'<>]*)?"#).unwrap())
}

pub fn extract_torrents_from_feed_or_html(
    body: &str,
    source_name: &str,
    category: &str,
    filter_q: &str,
) -> Vec<SearchResultItem> {
    let mut items = Vec::new();
    let tokens: Vec<String> = filter_q
        .split_whitespace()
        .map(|s| s.to_ascii_lowercase())
        .filter(|s| !s.is_empty())
        .collect();

    if body.contains("<rss") || body.contains("<feed") || body.contains("<item>") {
        let mut reader = Reader::from_str(body);
        reader.config_mut().trim_text(true);
        let mut in_item = false;
        let mut cur_tag = String::new();
        let mut title = String::new();
        let mut link = String::new();
        let mut info_hash = String::new();
        let mut seeders = 0u32;
        let mut leechers = 0u32;
        let mut size_bytes = 0u64;

        let mut buf = Vec::new();
        while let Ok(ev) = reader.read_event_into(&mut buf) {
            match ev {
                Event::Start(e) => {
                    let name = e.name().local_name().as_ref().to_string();
                    cur_tag = name.clone();
                    if name == "item" || name == "entry" {
                        in_item = true;
                        title.clear();
                        link.clear();
                        info_hash.clear();
                        seeders = 0;
                        leechers = 0;
                        size_bytes = 0;
                    }
                    if in_item && name == "enclosure" {
                        for attr in e.attributes().flatten() {
                            let k = attr.key.as_ref();
                            let v = attr.value.to_string();
                            if k == "url" && (link.is_empty() || v.starts_with("magnet:")) {
                                link = v;
                            } else if k == "length" {
                                size_bytes = v.parse().unwrap_or(size_bytes);
                            }
                        }
                    }
                    if in_item && name == "link" {
                        for attr in e.attributes().flatten() {
                            let k = attr.key.as_ref();
                            let v = attr.value.to_string();
                            if k == "href" && link.is_empty() {
                                link = v;
                            }
                        }
                    }
                }
                Event::Text(e) if in_item => {
                    let txt = e.as_ref().to_string();
                    match cur_tag.as_str() {
                        "title" => title.push_str(&txt),
                        "link" if link.is_empty() => link.push_str(&txt),
                        "infoHash" => info_hash = txt.trim().to_lowercase(),
                        "seeders" => seeders = txt.trim().parse().unwrap_or(0),
                        "leechers" => leechers = txt.trim().parse().unwrap_or(0),
                        "size" | "contentLength" => {
                            size_bytes = txt.trim().parse().unwrap_or_else(|_| crate::search::indexers::format_human_size_to_bytes(&txt));
                        }
                        _ => {}
                    }
                }
                Event::End(e) => {
                    let name = e.name().local_name().as_ref().to_string();
                    if (name == "item" || name == "entry") && in_item {
                        in_item = false;
                        let ih = if !info_hash.is_empty() {
                            info_hash.clone()
                        } else {
                            extract_info_hash(&link).unwrap_or_default()
                        };
                        let magnet = if link.starts_with("magnet:") {
                            link.clone()
                        } else if !ih.is_empty() {
                            build_canonical_magnet(&ih, &title, &[])
                        } else {
                            link.clone()
                        };
                        let match_ok = tokens.is_empty()
                            || tokens.iter().all(|t| title.to_ascii_lowercase().contains(t));
                        if match_ok && !title.trim().is_empty() && !magnet.is_empty() {
                            items.push(SearchResultItem {
                                name: title.trim().to_string(),
                                magnet,
                                info_hash: ih,
                                size_bytes,
                                seeders,
                                leechers,
                                source: source_name.to_string(),
                                category: category.to_string(),
                            });
                        }
                    }
                    cur_tag.clear();
                }
                Event::Eof => break,
                _ => {}
            }
            buf.clear();
        }
        if !items.is_empty() {
            return items;
        }
    }

    // Fallback HTML/text magnet & .torrent extraction (handles v1 + v2 hashes)
    let mut seen = HashSet::new();
    for m in re_magnet().find_iter(body) {
        let mag = m.as_str().replace("&amp;", "&");
        let ih = extract_info_hash(&mag).unwrap_or_default();
        let key = if ih.is_empty() { mag.clone() } else { ih.clone() };
        if !seen.insert(key) {
            continue;
        }
        let nm = extract_magnet_name(&mag).unwrap_or_else(|| format!("Torrent {}", &ih.chars().take(12).collect::<String>()));
        let match_ok = tokens.is_empty() || tokens.iter().all(|t| nm.to_ascii_lowercase().contains(t));
        if match_ok {
            items.push(SearchResultItem {
                name: nm,
                magnet: mag,
                info_hash: ih,
                size_bytes: 0,
                seeders: 0,
                leechers: 0,
                source: source_name.to_string(),
                category: category.to_string(),
            });
        }
    }
    for m in re_torrent_link().find_iter(body) {
        let url = m.as_str().to_string();
        if !seen.insert(url.clone()) {
            continue;
        }
        let nm = url.rsplit('/').next().unwrap_or("torrent").split('?').next().unwrap_or("torrent").to_string();
        let match_ok = tokens.is_empty() || tokens.iter().all(|t| nm.to_ascii_lowercase().contains(t));
        if match_ok {
            items.push(SearchResultItem {
                name: nm,
                magnet: url,
                info_hash: String::new(),
                size_bytes: 0,
                seeders: 0,
                leechers: 0,
                source: source_name.to_string(),
                category: category.to_string(),
            });
        }
    }
    items
}

pub async fn fetch_custom_url(url: &str, filter_q: &str) -> Result<Vec<SearchResultItem>, String> {
    let (safe, host, addrs) = crate::security::validate_and_resolve_external_url(url)?;
    let mut builder = reqwest::Client::builder();
    let active_px = crate::search::indexers::current_search_proxy();
    if !active_px.is_empty() {
        if let Ok(px) = reqwest::Proxy::all(&active_px) {
            builder = builder.proxy(px);
        }
    }
    builder = builder
        .timeout(std::time::Duration::from_secs(12))
        .user_agent("Kyoko/1.2")
        .redirect(reqwest::redirect::Policy::custom(|attempt| {
            if attempt.previous().len() >= 5 {
                attempt.error("Too many redirects (SSRF guard).")
            } else if let Err(msg) = crate::security::validate_safe_external_url(attempt.url().as_str()) {
                attempt.error(msg)
            } else {
                attempt.follow()
            }
        }));
    if !host.is_empty() && !addrs.is_empty() {
        builder = builder.resolve_to_addrs(&host, &addrs);
    }
    let client = builder.build().map_err(|e| format!("Network client error: {e}"))?;
    let resp = client.get(&safe).send().await.map_err(|e| format!("Fetch failed: {e}"))?;
    if !resp.status().is_success() {
        return Err(format!("Source returned HTTP {}", resp.status().as_u16()));
    }
    let body = resp.text().await.map_err(|e| format!("Read failed: {e}"))?;
    Ok(extract_torrents_from_feed_or_html(&body, "Custom", "Custom", filter_q))
}
