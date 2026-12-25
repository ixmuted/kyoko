use crate::search::indexers::SearchResultItem;
use crate::util::{build_canonical_magnet, extract_info_hash, extract_magnet_name, is_magnet_uri};
use quick_xml::events::{BytesStart, Event};
use quick_xml::Reader;
use regex::Regex;
use std::collections::HashSet;
use std::sync::OnceLock;
use std::time::Duration;

const MAX_FEED_BODY_BYTES: usize = 5 * 1024 * 1024;

fn re_magnet() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?i)magnet:\?xt=urn:(?:btih:[a-fA-F0-9]{40}|btih:[a-zA-Z2-7]{32}|btmh:1220[a-fA-F0-9]{64})[^\s"'<>]*"#).unwrap()
    })
}

fn re_torrent_link() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r#"(?i)https?://[^\s"'<>]+\.torrent(?:\?[^\s"'<>]*)?"#).unwrap())
}

fn is_allowed_result_link(raw: &str) -> bool {
    let s = raw.trim();
    if s.is_empty() {
        return false;
    }
    if is_magnet_uri(s) {
        return true;
    }
    s.as_bytes()
        .get(..7)
        .is_some_and(|b| b.eq_ignore_ascii_case(b"http://"))
        || s.as_bytes()
            .get(..8)
            .is_some_and(|b| b.eq_ignore_ascii_case(b"https://"))
}

pub fn unescape_html_entities(input: &str) -> String {
    if !input.contains('&') {
        return input.to_string();
    }
    let mut out = String::with_capacity(input.len());
    let mut rest = input;
    while let Some(amp) = rest.find('&') {
        out.push_str(&rest[..amp]);
        let after = &rest[amp + 1..];
        if let Some(semi) = after.find(';') {
            if semi <= 12 {
                let ent = &after[..semi];
                let decoded = match ent {
                    "amp" => Some('&'),
                    "lt" => Some('<'),
                    "gt" => Some('>'),
                    "quot" => Some('"'),
                    "apos" => Some('\''),
                    _ if ent.starts_with("#x") || ent.starts_with("#X") => {
                        u32::from_str_radix(&ent[2..], 16).ok().and_then(char::from_u32)
                    }
                    _ if ent.starts_with('#') => {
                        ent[1..].parse::<u32>().ok().and_then(char::from_u32)
                    }
                    _ => None,
                };
                if let Some(ch) = decoded {
                    out.push(ch);
                    rest = &after[semi + 1..];
                    continue;
                }
            }
        }
        out.push('&');
        rest = after;
    }
    out.push_str(rest);
    out
}

fn handle_start_or_empty_attrs(
    name: &str,
    e: &BytesStart<'_>,
    link: &mut String,
    size_bytes: &mut u64,
) {
    if name.eq_ignore_ascii_case("enclosure") {
        for attr in e.attributes().flatten() {
            let k = attr.key.as_ref();
            let v = unescape_html_entities(&attr.value);
            if k.eq_ignore_ascii_case("url")
                && is_allowed_result_link(&v)
                && (link.is_empty() || is_magnet_uri(&v))
            {
                *link = v.trim().to_string();
            } else if k.eq_ignore_ascii_case("length") {
                *size_bytes = v.trim().parse().unwrap_or(*size_bytes);
            }
        }
    } else if name.eq_ignore_ascii_case("link") {
        for attr in e.attributes().flatten() {
            let k = attr.key.as_ref();
            let v = unescape_html_entities(&attr.value);
            if k.eq_ignore_ascii_case("href") && link.is_empty() && is_allowed_result_link(&v) {
                *link = v.trim().to_string();
            }
        }
    }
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

    let head: String = body.chars().take(4096).collect();
    let head_low = head.to_ascii_lowercase();
    if head_low.contains("<rss")
        || head_low.contains("<feed")
        || head_low.contains("<item")
        || head_low.contains("<entry")
    {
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
                    cur_tag = name.to_ascii_lowercase();
                    if cur_tag == "item" || cur_tag == "entry" {
                        in_item = true;
                        title.clear();
                        link.clear();
                        info_hash.clear();
                        seeders = 0;
                        leechers = 0;
                        size_bytes = 0;
                    }
                    if in_item {
                        handle_start_or_empty_attrs(&name, &e, &mut link, &mut size_bytes);
                    }
                }
                Event::Empty(e) if in_item => {
                    let name = e.name().local_name().as_ref().to_string();
                    handle_start_or_empty_attrs(&name, &e, &mut link, &mut size_bytes);
                }
                Event::Text(e) if in_item => {
                    let txt = unescape_html_entities(e.as_ref());
                    match cur_tag.as_str() {
                        "title" => title.push_str(&txt),
                        "link" if link.is_empty() && is_allowed_result_link(&txt) => {
                            link.push_str(txt.trim());
                        }
                        "infohash" => info_hash = txt.trim().to_lowercase(),
                        "seeders" => seeders = txt.trim().parse().unwrap_or(0),
                        "leechers" => leechers = txt.trim().parse().unwrap_or(0),
                        "size" | "contentlength" => {
                            size_bytes = txt.trim().parse().unwrap_or_else(|_| {
                                crate::search::indexers::format_human_size_to_bytes(&txt)
                            });
                        }
                        _ => {}
                    }
                }
                Event::CData(e) if in_item => {
                    let txt = e.as_ref();
                    match cur_tag.as_str() {
                        "title" => title.push_str(txt),
                        "link" if link.is_empty() && is_allowed_result_link(txt) => {
                            link.push_str(txt.trim());
                        }
                        "infohash" => info_hash = txt.trim().to_lowercase(),
                        "seeders" => seeders = txt.trim().parse().unwrap_or(0),
                        "leechers" => leechers = txt.trim().parse().unwrap_or(0),
                        "size" | "contentlength" => {
                            size_bytes = txt.trim().parse().unwrap_or_else(|_| {
                                crate::search::indexers::format_human_size_to_bytes(txt)
                            });
                        }
                        _ => {}
                    }
                }
                Event::End(e) => {
                    let name = e.name().local_name().as_ref().to_ascii_lowercase();
                    if (name == "item" || name == "entry") && in_item {
                        in_item = false;
                        let ih = if !info_hash.is_empty() {
                            info_hash.clone()
                        } else {
                            extract_info_hash(&link).unwrap_or_default()
                        };
                        let magnet = if is_magnet_uri(&link) {
                            link.clone()
                        } else if !ih.is_empty() {
                            build_canonical_magnet(&ih, &title, &[])
                        } else if is_allowed_result_link(&link) {
                            link.clone()
                        } else {
                            String::new()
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
        let mag = unescape_html_entities(m.as_str());
        if !is_magnet_uri(&mag) {
            continue;
        }
        let ih = extract_info_hash(&mag).unwrap_or_default();
        let key = if ih.is_empty() { mag.clone() } else { ih.clone() };
        if !seen.insert(key) {
            continue;
        }
        let nm = extract_magnet_name(&mag)
            .unwrap_or_else(|| format!("Torrent {}", &ih.chars().take(12).collect::<String>()));
        let match_ok =
            tokens.is_empty() || tokens.iter().all(|t| nm.to_ascii_lowercase().contains(t));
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
        let url = unescape_html_entities(m.as_str());
        if !is_allowed_result_link(&url) || !seen.insert(url.clone()) {
            continue;
        }
        let nm = url
            .rsplit('/')
            .next()
            .unwrap_or("torrent")
            .split('?')
            .next()
            .unwrap_or("torrent")
            .to_string();
        let match_ok =
            tokens.is_empty() || tokens.iter().all(|t| nm.to_ascii_lowercase().contains(t));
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

pub async fn fetch_custom_url_with_policy(
    url: &str,
    filter_q: &str,
    policy: crate::security::SsrfPolicy,
) -> Result<Vec<SearchResultItem>, String> {
    let active_px = crate::search::indexers::current_search_proxy();
    let remote_dns = crate::search::indexers::is_search_remote_dns();
    let body = crate::security::fetch_url_text_hardened_with_policy(
        url,
        &active_px,
        remote_dns,
        Duration::from_secs(12),
        "Kyoko/1.2",
        MAX_FEED_BODY_BYTES,
        policy,
    )
    .await?;
    Ok(extract_torrents_from_feed_or_html(&body, "Custom", "Custom", filter_q))
}

pub async fn fetch_custom_url(url: &str, filter_q: &str) -> Result<Vec<SearchResultItem>, String> {
    fetch_custom_url_with_policy(url, filter_q, crate::security::SsrfPolicy::default()).await
}
