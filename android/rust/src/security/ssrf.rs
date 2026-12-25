use std::net::{IpAddr, ToSocketAddrs};
use url::Url;

pub fn is_non_public_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => {
            let oct = v4.octets();
            let cgnat = oct[0] == 100 && (64..=127).contains(&oct[1]);
            v4.is_private()
                || v4.is_loopback()
                || v4.is_link_local()
                || v4.is_multicast()
                || v4.is_broadcast()
                || v4.is_unspecified()
                || cgnat
        }
        IpAddr::V6(v6) => {
            if let Some(v4) = v6.to_ipv4_mapped() {
                return is_non_public_ip(IpAddr::V4(v4));
            }
            let seg = v6.segments();
            let ula = (seg[0] & 0xfe00) == 0xfc00;
            let link_local = (seg[0] & 0xffc0) == 0xfe80;
            v6.is_loopback() || v6.is_multicast() || v6.is_unspecified() || ula || link_local
        }
    }
}

pub fn validate_and_resolve_external_url(
    raw_url: &str,
) -> Result<(String, String, Vec<std::net::SocketAddr>), String> {
    let mut s = raw_url.trim().to_string();
    if s.is_empty() {
        return Err("Empty URL.".to_string());
    }
    if s.to_ascii_lowercase().starts_with("magnet:?") {
        return Ok((s, String::new(), Vec::new()));
    }
    if !s.contains("://") {
        s = format!("https://{s}");
    }
    let parsed = Url::parse(&s).map_err(|e| format!("Invalid URL: {e}"))?;
    let scheme = parsed.scheme().to_ascii_lowercase();
    if scheme != "http" && scheme != "https" {
        return Err("Only http:// and https:// URLs are allowed.".to_string());
    }
    let host = parsed
        .host_str()
        .unwrap_or("")
        .trim()
        .trim_matches(|c| c == '[' || c == ']')
        .to_ascii_lowercase();
    if host.is_empty()
        || host == "localhost"
        || host == "localhost.localdomain"
        || host.ends_with(".local")
        || host.ends_with(".internal")
        || host.ends_with(".localhost")
    {
        return Err("Blocked local/internal hostname (SSRF protection).".to_string());
    }
    let port = parsed.port_or_known_default().unwrap_or(443);
    let resolved = if let Ok(ip) = host.parse::<IpAddr>() {
        if is_non_public_ip(ip) {
            return Err(format!("Blocked non-public IP ({ip}) by SSRF guard."));
        }
        vec![std::net::SocketAddr::new(ip, port)]
    } else {
        let addrs: Vec<_> = (host.as_str(), port)
            .to_socket_addrs()
            .map_err(|_| "Could not resolve hostname (SSRF protection).".to_string())?
            .collect();
        if addrs.is_empty() {
            return Err("Could not resolve hostname (SSRF protection).".to_string());
        }
        for addr in &addrs {
            if is_non_public_ip(addr.ip()) {
                return Err(format!("Blocked non-public IP ({}) by SSRF guard.", addr.ip()));
            }
        }
        addrs
    };
    Ok((s, host, resolved))
}

pub fn validate_safe_external_url(raw_url: &str) -> Result<String, String> {
    validate_and_resolve_external_url(raw_url).map(|(s, _, _)| s)
}
