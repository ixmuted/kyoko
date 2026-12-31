use data_encoding::BASE32_NOPAD;
use regex::Regex;
use std::sync::OnceLock;

pub const DEFAULT_TRACKERS: &[&str] = &[
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.demonii.com:1337/announce",
    "udp://open.tracker.cl:1337/announce",
    "udp://exodus.desync.com:6969/announce",
    "udp://tracker.qu.ax:6969/announce",
    "udp://tracker-udp.gbitt.info:80/announce",
    "udp://tracker.theoks.net:6969/announce",
    "udp://tracker.corpscorp.online:80/announce",
    "udp://tracker.startwork.cv:1337/announce",
    "udp://tracker.bittor.pw:1337/announce",
    "udp://tracker.dler.org:6969/announce",
    "udp://explodie.org:6969/announce",
    "udp://tracker.t-rb.org:6969/announce",
    "udp://tracker.ixuexi.click:6969/announce",
    "udp://tracker.edkj.club:6969/announce",
    "udp://tracker.tiny-vps.com:6969/announce",
    "udp://tracker.fnix.net:6969/announce",
    "udp://retracker01-msk-virt.corbina.net:80/announce",
    "udp://public.popcorn-tracker.org:6969/announce",
    "http://tracker.opentrackr.org:1337/announce",
    "http://tracker2.dler.org:80/announce",
    "http://tracker.dler.com:6969/announce",
    "http://bt1.archive.org:6969/announce",
    "http://bt2.archive.org:6969/announce",
    "https://tracker.aburaya.live:443/announce",
    "https://track3r.site:443/announce",
    "https://tracker.tamersunion.org:443/announce",
    "https://1.tracker.eu.org:443/announce",
    "https://tracker.bt4g.com:443/announce",
    "wss://tracker.openwebtorrent.com",
    "wss://tracker.btorrent.xyz",
    "wss://tracker.webtorrent.dev",
];

fn re_btih() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)urn:btih:([a-f0-9]{40}|[a-z2-7]{32})").unwrap())
}

fn re_btmh() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)urn:btmh:1220([a-f0-9]{64})").unwrap())
}

fn re_bare_hex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^[a-f0-9]{40}$").unwrap())
}

fn re_bare_base32() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^[a-z2-7]{32}$").unwrap())
}

fn re_bare_sha256() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^[a-f0-9]{64}$").unwrap())
}

pub fn extract_info_hash(raw: &str) -> Option<String> {
    let s = raw.trim();
    if s.is_empty() {
        return None;
    }
    if let Some(cap) = re_btih().captures(s) {
        let h = cap[1].to_string();
        if h.len() == 40 {
            return Some(h.to_lowercase());
        }
        if h.len() == 32 {
            let up = h.to_ascii_uppercase();
            if let Ok(bytes) = BASE32_NOPAD.decode(up.as_bytes()) {
                return Some(hex::encode(bytes));
            }
        }
    }
    if let Some(cap) = re_btmh().captures(s) {
        return Some(cap[1].to_lowercase());
    }
    if re_bare_hex().is_match(s) || re_bare_sha256().is_match(s) {
        return Some(s.to_lowercase());
    }
    if re_bare_base32().is_match(s) {
        let up = s.to_ascii_uppercase();
        if let Ok(bytes) = BASE32_NOPAD.decode(up.as_bytes()) {
            return Some(hex::encode(bytes));
        }
    }
    None
}

pub fn is_magnet_uri(raw: &str) -> bool {
    raw.trim()
        .as_bytes()
        .get(..8)
        .is_some_and(|b| b.eq_ignore_ascii_case(b"magnet:?"))
}

pub fn extract_magnet_name(uri: &str) -> Option<String> {
    let s = uri.trim();
    if !is_magnet_uri(s) {
        return None;
    }
    let query = s.split_once('?')?.1;
    for pair in query.split('&') {
        if let Some((k, v)) = pair.split_once('=') {
            if k.eq_ignore_ascii_case("dn") {
                return urlencoding::decode(v.replace('+', " ").as_str())
                    .ok()
                    .map(|s| s.trim().to_string())
                    .filter(|s| !s.is_empty());
            }
        }
    }
    None
}

pub fn build_canonical_magnet(hash: &str, name: &str, extra_trackers: &[String]) -> String {
    let h = extract_info_hash(hash).unwrap_or_else(|| hash.trim().to_lowercase());
    if h.is_empty() {
        return String::new();
    }
    let xt = if h.len() == 64 {
        format!("urn:btmh:1220{h}")
    } else {
        format!("urn:btih:{h}")
    };
    let mut parts = vec![format!("xt={xt}")];
    if !name.trim().is_empty() {
        parts.push(format!("dn={}", urlencoding::encode(name.trim())));
    }
    let mut seen = std::collections::HashSet::new();
    let mut added = 0usize;
    for tr in extra_trackers
        .iter()
        .map(|s| s.as_str())
        .chain(DEFAULT_TRACKERS.iter().copied())
    {
        if added >= 16 {
            break;
        }
        let t = tr.trim();
        if !t.is_empty() && seen.insert(t.to_string()) {
            parts.push(format!("tr={}", urlencoding::encode(t)));
            added += 1;
        }
    }
    format!("magnet:?{}", parts.join("&"))
}

fn can_contain_comma(raw: &str) -> bool {
    let t = raw.trim();
    is_magnet_uri(t)
        || t.as_bytes().get(..7).is_some_and(|b| b.eq_ignore_ascii_case(b"http://"))
        || t.as_bytes().get(..8).is_some_and(|b| b.eq_ignore_ascii_case(b"https://"))
}

fn looks_like_transfer_start(raw: &str) -> bool {
    let t = raw.trim();
    if t.is_empty() {
        return false;
    }
    if can_contain_comma(t)
        || t.as_bytes().get(..9).is_some_and(|b| b.eq_ignore_ascii_case(b"urn:btih:"))
        || t.as_bytes().get(..9).is_some_and(|b| b.eq_ignore_ascii_case(b"urn:btmh:"))
    {
        return true;
    }
    re_bare_hex().is_match(t) || re_bare_base32().is_match(t) || re_bare_sha256().is_match(t)
}

pub fn parse_batch_inputs(raw_text: &str) -> Vec<String> {
    let mut out = Vec::new();
    for line in raw_text.split(|c| c == '\n' || c == '\r') {
        let trimmed = line.trim();
        if trimmed.is_empty() {
            continue;
        }
        let mut current = String::new();
        for seg in trimmed.split(',') {
            let seg_trimmed = seg.trim();
            if current.is_empty() {
                current.push_str(seg_trimmed);
            } else if !can_contain_comma(&current) || looks_like_transfer_start(seg_trimmed) {
                let done = current.trim();
                if !done.is_empty() {
                    out.push(done.to_string());
                }
                current = seg_trimmed.to_string();
            } else {
                current.push(',');
                current.push_str(seg);
            }
        }
        let final_item = current.trim();
        if !final_item.is_empty() {
            out.push(final_item.to_string());
        }
    }
    out
}

pub fn parse_speed_bytes(raw: &str) -> Option<u64> {
    let s = raw.trim().to_ascii_uppercase();
    if s.is_empty() || s == "0" || s == "UNLIMITED" || s == "NONE" {
        return Some(0);
    }
    let (num_part, mult): (&str, u64) = if let Some(n) = s.strip_suffix("MB/S").or_else(|| s.strip_suffix('M')) {
        (n.trim(), 1024 * 1024)
    } else if let Some(n) = s.strip_suffix("KB/S").or_else(|| s.strip_suffix('K')) {
        (n.trim(), 1024)
    } else if let Some(n) = s.strip_suffix("GB/S").or_else(|| s.strip_suffix('G')) {
        (n.trim(), 1024 * 1024 * 1024)
    } else if let Some(n) = s.strip_suffix('B') {
        (n.trim(), 1)
    } else {
        (s.as_str(), 1)
    };
    let val: f64 = num_part.parse().ok()?;
    if val < 0.0 || !val.is_finite() {
        return None;
    }
    const MAX_SPEED_BPS: u64 = 10 * 1024 * 1024 * 1024; // 10 GB/s hard anti-overflow ceiling
    let bps = val * (mult as f64);
    if !bps.is_finite() || bps >= (MAX_SPEED_BPS as f64) {
        return Some(MAX_SPEED_BPS);
    }
    Some(bps as u64)
}

pub fn format_eta(seconds: Option<u64>) -> String {
    match seconds {
        None => "--".to_string(),
        Some(s) if s > 604_800 => "--".to_string(),
        Some(sec) => {
            let h = sec / 3600;
            let m = (sec % 3600) / 60;
            let s = sec % 60;
            if h > 0 {
                format!("{h}h {m:02}m")
            } else if m > 0 {
                format!("{m}m {s:02}s")
            } else {
                format!("{s}s")
            }
        }
    }
}
