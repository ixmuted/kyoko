use std::net::{IpAddr, Ipv4Addr, SocketAddr, ToSocketAddrs};
use std::time::Duration;
use url::Url;

pub fn is_non_public_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => {
            let oct = v4.octets();
            let this_net = oct[0] == 0; // 0.0.0.0/8
            let cgnat = oct[0] == 100 && (64..=127).contains(&oct[1]); // 100.64.0.0/10
            let ietf_proto = oct[0] == 192 && oct[1] == 0 && oct[2] == 0; // 192.0.0.0/24
            let test_net_1 = oct[0] == 192 && oct[1] == 0 && oct[2] == 2; // 192.0.2.0/24
            let benchmark = oct[0] == 198 && (18..=19).contains(&oct[1]); // 198.18.0.0/15
            let test_net_2 = oct[0] == 198 && oct[1] == 51 && oct[2] == 100; // 198.51.100.0/24
            let test_net_3 = oct[0] == 203 && oct[1] == 0 && oct[2] == 113; // 203.0.113.0/24
            let reserved = oct[0] >= 240; // 240.0.0.0/4 (includes 255.255.255.255)
            v4.is_private()
                || v4.is_loopback()
                || v4.is_link_local()
                || v4.is_multicast()
                || v4.is_broadcast()
                || v4.is_unspecified()
                || this_net
                || cgnat
                || ietf_proto
                || test_net_1
                || benchmark
                || test_net_2
                || test_net_3
                || reserved
        }
        IpAddr::V6(v6) => {
            if let Some(v4) = v6.to_ipv4_mapped() {
                return is_non_public_ip(IpAddr::V4(v4));
            }
            let seg = v6.segments();
            // ::/96 (deprecated IPv4-compatible embedded IPv4, includes :: and ::1)
            if seg[0] == 0 && seg[1] == 0 && seg[2] == 0 && seg[3] == 0 && seg[4] == 0 && seg[5] == 0
            {
                let embedded = Ipv4Addr::new(
                    (seg[6] >> 8) as u8,
                    (seg[6] & 0xff) as u8,
                    (seg[7] >> 8) as u8,
                    (seg[7] & 0xff) as u8,
                );
                let _ = embedded;
                return true;
            }
            // 64:ff9b::/96 (RFC 6052 NAT64 well-known prefix, used by IPv6-only 5G/LTE networks):
            // allow when embedded IPv4 is public; block when embedded IPv4 is private/loopback/metadata.
            if seg[0] == 0x0064
                && seg[1] == 0xff9b
                && seg[2] == 0
                && seg[3] == 0
                && seg[4] == 0
                && seg[5] == 0
            {
                let embedded = Ipv4Addr::new(
                    (seg[6] >> 8) as u8,
                    (seg[6] & 0xff) as u8,
                    (seg[7] >> 8) as u8,
                    (seg[7] & 0xff) as u8,
                );
                return is_non_public_ip(IpAddr::V4(embedded));
            }
            // 64:ff9b:1::/48 (RFC 8215 NAT64 local-use, used by mobile 5G/LTE DNS64):
            // allow when embedded IPv4 (last 32 bits) is public; block private/loopback/metadata.
            if seg[0] == 0x0064 && seg[1] == 0xff9b && seg[2] == 0x0001 {
                let embedded = Ipv4Addr::new(
                    (seg[6] >> 8) as u8,
                    (seg[6] & 0xff) as u8,
                    (seg[7] >> 8) as u8,
                    (seg[7] & 0xff) as u8,
                );
                return is_non_public_ip(IpAddr::V4(embedded));
            }
            let nat64_wk = false;
            let nat64_local = false;
            // 100::/64 (discard-only)
            let discard = seg[0] == 0x0100 && seg[1] == 0 && seg[2] == 0 && seg[3] == 0;
            // 2001:0000::/32 (Teredo)
            let teredo = seg[0] == 0x2001 && seg[1] == 0x0000;
            // 2001:2::/48 (benchmarking)
            let bench6 = seg[0] == 0x2001 && seg[1] == 0x0002 && seg[2] == 0x0000;
            // 2001:10::/28 (ORCHID)
            let orchid = seg[0] == 0x2001 && (seg[1] & 0xfff0) == 0x0010;
            // 2001:20::/28 (ORCHIDv2)
            let orchid2 = seg[0] == 0x2001 && (seg[1] & 0xfff0) == 0x0020;
            // 2001:db8::/32 (documentation)
            let doc6 = seg[0] == 0x2001 && seg[1] == 0x0db8;
            // 2002::/16 (6to4)
            let six_to_four = seg[0] == 0x2002;
            // fc00::/7 (ULA)
            let ula = (seg[0] & 0xfe00) == 0xfc00;
            // fe80::/10 (link-local)
            let link_local = (seg[0] & 0xffc0) == 0xfe80;
            // fec0::/10 (deprecated site-local)
            let site_local = (seg[0] & 0xffc0) == 0xfec0;

            v6.is_loopback()
                || v6.is_multicast()
                || v6.is_unspecified()
                || nat64_wk
                || nat64_local
                || discard
                || teredo
                || bench6
                || orchid
                || orchid2
                || doc6
                || six_to_four
                || ula
                || link_local
                || site_local
        }
    }
}

pub fn has_disallowed_scheme_prefix(s: &str) -> bool {
    if s.contains("://") {
        return false;
    }
    let Some((prefix, rest)) = s.split_once(':') else {
        return false;
    };
    let mut chars = prefix.chars();
    let valid_scheme = chars.next().is_some_and(|c| c.is_ascii_alphabetic())
        && chars.all(|c| c.is_ascii_alphanumeric() || matches!(c, '+' | '-' | '.'));
    if !valid_scheme {
        return false;
    }
    if prefix.eq_ignore_ascii_case("http") || prefix.eq_ignore_ascii_case("https") {
        return false;
    }
    // Allow bare host:port (e.g. example.com:8080/path) while rejecting file:, javascript:, data:, ftp:, etc.
    let authority_tail = rest.split(['/', '?', '#']).next().unwrap_or("");
    let looks_like_port = !authority_tail.is_empty()
        && authority_tail.chars().all(|c| c.is_ascii_digit())
        && authority_tail.parse::<u16>().is_ok();
    !looks_like_port
}

/// Checks only explicit SSRF-dangerous ranges without blocking carrier NAT64/DNS64/464XLAT
/// translation addresses (e.g. `100.64.0.0/10`, `192.0.0.0/24`, or public NAT64-wrapped IPv4).
pub fn is_explicit_private_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => {
            let oct = v4.octets();
            v4.is_loopback()
                || v4.is_private()
                || v4.is_link_local()
                || v4.is_unspecified()
                || oct[0] == 0
                || v4.is_multicast()
                || v4.is_broadcast()
        }
        IpAddr::V6(v6) => {
            if let Some(v4) = v6.to_ipv4_mapped() {
                return is_explicit_private_ip(IpAddr::V4(v4));
            }
            let seg = v6.segments();
            // 64:ff9b::/96 (RFC 6052 NAT64 well-known prefix)
            if seg[0] == 0x0064
                && seg[1] == 0xff9b
                && seg[2] == 0
                && seg[3] == 0
                && seg[4] == 0
                && seg[5] == 0
            {
                let embedded = Ipv4Addr::new(
                    (seg[6] >> 8) as u8,
                    (seg[6] & 0xff) as u8,
                    (seg[7] >> 8) as u8,
                    (seg[7] & 0xff) as u8,
                );
                return is_explicit_private_ip(IpAddr::V4(embedded));
            }
            // 64:ff9b:1::/48 (RFC 8215 NAT64 local-use prefix)
            if seg[0] == 0x0064 && seg[1] == 0xff9b && seg[2] == 0x0001 {
                let embedded = Ipv4Addr::new(
                    (seg[6] >> 8) as u8,
                    (seg[6] & 0xff) as u8,
                    (seg[7] >> 8) as u8,
                    (seg[7] & 0xff) as u8,
                );
                return is_explicit_private_ip(IpAddr::V4(embedded));
            }
            let ula = (seg[0] & 0xfe00) == 0xfc00;
            let link_local = (seg[0] & 0xffc0) == 0xfe80;
            let imds_v6 = seg[0] == 0xfd00 && seg[1] == 0x0ec2;
            v6.is_loopback()
                || v6.is_unspecified()
                || v6.is_multicast()
                || link_local
                || imds_v6
                || ula
        }
    }
}

/// Formats a `reqwest::Error` with its underlying source chain (DNS, TLS, connect, reset, timeout)
/// so callers and error UIs never lose the true failure reason behind "error sending request".
pub fn format_reqwest_error(err: &reqwest::Error) -> String {
    use std::error::Error;
    let mut parts: Vec<String> = Vec::new();
    let top = err.to_string();
    if !top.is_empty() {
        parts.push(top);
    }
    let mut cur = err.source();
    while let Some(src) = cur {
        let s = src.to_string();
        if !s.is_empty() && !parts.iter().any(|p| p == &s || p.ends_with(&s)) {
            parts.push(s);
        }
        cur = src.source();
    }
    let joined = parts.join(": ");
    if joined.chars().count() > 260 {
        let mut out: String = joined.chars().take(257).collect();
        out.push_str("...");
        out
    } else {
        joined
    }
}

fn is_blocked_hostname(host: &str) -> bool {
    host.is_empty()
        || host == "localhost"
        || host == "localhost.localdomain"
        || host == "metadata"
        || host == "instance-data"
        || host == "metadata.google.internal"
        || host.ends_with(".local")
        || host.ends_with(".internal")
        || host.ends_with(".localhost")
}

pub fn normalize_host_for_check(raw_host: &str) -> String {
    raw_host
        .trim()
        .trim_matches(|c| c == '[' || c == ']')
        .trim_end_matches('.')
        .to_ascii_lowercase()
}


#[derive(Debug, Clone, Copy, Default)]
pub struct SsrfPolicy {
    pub allow_lan: bool,
    pub allow_loopback: bool,
}

fn is_rfc1918_or_ula(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => {
            let [a, b, _, _] = v4.octets();
            a == 10 || (a == 172 && (16..=31).contains(&b)) || (a == 192 && b == 168)
        }
        IpAddr::V6(v6) => {
            if let Some(v4) = v6.to_ipv4_mapped() {
                return is_rfc1918_or_ula(IpAddr::V4(v4));
            }
            let segs = v6.segments();
            // Exclude AWS IMDSv2 fd00:ec2::/32 even when allow_lan is enabled
            if segs[0] == 0xfd00 && segs[1] == 0x0ec2 {
                return false;
            }
            (segs[0] & 0xfe00) == 0xfc00
        }
    }
}

fn is_loopback_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => v4.is_loopback(),
        IpAddr::V6(v6) => {
            if let Some(v4) = v6.to_ipv4_mapped() {
                v4.is_loopback()
            } else {
                v6.is_loopback()
            }
        }
    }
}

fn is_always_blocked_ip(ip: IpAddr) -> bool {
    match ip {
        IpAddr::V4(v4) => {
            let [a, b, _, _] = v4.octets();
            v4.is_link_local()
                || v4.is_unspecified()
                || v4.is_broadcast()
                || v4.is_multicast()
                || (a == 100 && (64..=127).contains(&b)) // CGNAT
                || (a == 198 && (b == 18 || b == 19))    // benchmark
                || a >= 240
        }
        IpAddr::V6(v6) => {
            if let Some(v4) = v6.to_ipv4_mapped() {
                return is_always_blocked_ip(IpAddr::V4(v4));
            }
            let segs = v6.segments();
            if segs[0] == 0x0064
                && segs[1] == 0xff9b
                && ((segs[2] == 0 && segs[3] == 0 && segs[4] == 0 && segs[5] == 0)
                    || segs[2] == 0x0001)
            {
                let v4 = Ipv4Addr::new(
                    (segs[6] >> 8) as u8,
                    (segs[6] & 0xff) as u8,
                    (segs[7] >> 8) as u8,
                    (segs[7] & 0xff) as u8,
                );
                return is_always_blocked_ip(IpAddr::V4(v4));
            }
            v6.is_unspecified()
                || v6.is_multicast()
                || (segs[0] & 0xffc0) == 0xfe80 // link-local
                || (segs[0] == 0xfd00 && segs[1] == 0x0ec2) // AWS IMDSv2
        }
    }
}

pub fn is_ip_allowed_for_policy(ip: IpAddr, policy: SsrfPolicy) -> bool {
    if is_always_blocked_ip(ip) {
        return false;
    }
    if is_loopback_ip(ip) {
        return policy.allow_loopback;
    }
    if is_rfc1918_or_ula(ip) {
        return policy.allow_lan;
    }
    !is_non_public_ip(ip)
}

pub fn validate_external_url_with_policy(raw_url: &str, policy: SsrfPolicy) -> Result<Url, String> {
    let mut s = raw_url.trim().to_string();
    if s.is_empty() {
        return Err("Empty URL.".to_string());
    }
    if has_disallowed_scheme_prefix(&s) {
        return Err("Only http:// and https:// URLs are allowed.".to_string());
    }
    if !s.contains("://") {
        s = format!("https://{s}");
    }
    let parsed = Url::parse(&s).map_err(|e| format!("Invalid URL: {e}"))?;
    let scheme = parsed.scheme().to_ascii_lowercase();
    if scheme != "http" && scheme != "https" {
        return Err("Only http:// and https:// URLs are allowed.".to_string());
    }
    let host = normalize_host_for_check(parsed.host_str().unwrap_or(""));
    if host.is_empty() || host.ends_with(".internal") || host == "metadata.google.internal" || host == "metadata" || host == "instance-data" {
        return Err("Blocked internal/metadata hostname (SSRF protection).".to_string());
    }
    let is_loop_host = host == "localhost" || host == "localhost.localdomain" || host.ends_with(".localhost");
    let is_mdns_host = host.ends_with(".local");
    if is_loop_host && !policy.allow_loopback {
        return Err("Blocked localhost hostname (SSRF protection).".to_string());
    }
    if is_mdns_host && !policy.allow_lan {
        return Err("Blocked .local hostname (SSRF protection).".to_string());
    }
    if let Ok(ip) = host.parse::<IpAddr>() {
        if !is_ip_allowed_for_policy(ip, policy) {
            return Err(format!("Blocked non-public IP ({ip}) by SSRF guard."));
        }
    }
    Ok(parsed)
}

pub fn validate_and_resolve_external_url_with_policy(
    raw_url: &str,
    policy: SsrfPolicy,
) -> Result<(String, String, Vec<SocketAddr>), String> {
    let s = raw_url.trim();
    if s.is_empty() {
        return Err("Empty URL.".to_string());
    }
    if s.as_bytes()
        .get(..8)
        .is_some_and(|b| b.eq_ignore_ascii_case(b"magnet:?"))
    {
        return Ok((s.to_string(), String::new(), Vec::new()));
    }
    let parsed = validate_external_url_with_policy(s, policy)?;
    let host = normalize_host_for_check(parsed.host_str().unwrap_or(""));
    let port = parsed.port_or_known_default().unwrap_or(443);
    let resolved = if let Ok(ip) = host.parse::<IpAddr>() {
        if !is_ip_allowed_for_policy(ip, policy) {
            return Err(format!("Blocked non-public IP ({ip}) by SSRF guard."));
        }
        vec![SocketAddr::new(ip, port)]
    } else {
        let addrs: Vec<_> = (host.as_str(), port)
            .to_socket_addrs()
            .map_err(|_| "Could not resolve hostname (SSRF protection).".to_string())?
            .collect();
        if addrs.is_empty() {
            return Err("Could not resolve hostname (SSRF protection).".to_string());
        }
        let allowed: Vec<_> = addrs
            .iter()
            .copied()
            .filter(|a| is_ip_allowed_for_policy(a.ip(), policy))
            .collect();
        if allowed.is_empty() {
            return Err(format!("Blocked non-public IP ({}) by SSRF guard.", addrs[0].ip()));
        }
        allowed
    };
    Ok((parsed.as_str().to_string(), host, resolved))
}

pub fn validate_external_url_no_dns(raw_url: &str) -> Result<Url, String> {
    let mut s = raw_url.trim().to_string();
    if s.is_empty() {
        return Err("Empty URL.".to_string());
    }
    if has_disallowed_scheme_prefix(&s) {
        return Err("Only http:// and https:// URLs are allowed.".to_string());
    }
    if !s.contains("://") {
        s = format!("https://{s}");
    }
    let parsed = Url::parse(&s).map_err(|e| format!("Invalid URL: {e}"))?;
    let scheme = parsed.scheme().to_ascii_lowercase();
    if scheme != "http" && scheme != "https" {
        return Err("Only http:// and https:// URLs are allowed.".to_string());
    }
    let host = normalize_host_for_check(parsed.host_str().unwrap_or(""));
    if is_blocked_hostname(&host) {
        return Err("Blocked local/internal hostname (SSRF protection).".to_string());
    }
    if let Ok(ip) = host.parse::<IpAddr>() {
        if is_non_public_ip(ip) {
            return Err(format!("Blocked non-public IP ({ip}) by SSRF guard."));
        }
    }
    Ok(parsed)
}

pub fn validate_and_resolve_external_url(
    raw_url: &str,
) -> Result<(String, String, Vec<SocketAddr>), String> {
    let s = raw_url.trim();
    if s.is_empty() {
        return Err("Empty URL.".to_string());
    }
    if s.as_bytes()
        .get(..8)
        .is_some_and(|b| b.eq_ignore_ascii_case(b"magnet:?"))
    {
        return Ok((s.to_string(), String::new(), Vec::new()));
    }
    let parsed = validate_external_url_no_dns(s)?;
    let host = normalize_host_for_check(parsed.host_str().unwrap_or(""));
    let port = parsed.port_or_known_default().unwrap_or(443);
    let resolved = if let Ok(ip) = host.parse::<IpAddr>() {
        if is_non_public_ip(ip) {
            return Err(format!("Blocked non-public IP ({ip}) by SSRF guard."));
        }
        vec![SocketAddr::new(ip, port)]
    } else {
        let addrs: Vec<_> = (host.as_str(), port)
            .to_socket_addrs()
            .map_err(|_| "Could not resolve hostname (SSRF protection).".to_string())?
            .collect();
        if addrs.is_empty() {
            return Err("Could not resolve hostname (SSRF protection).".to_string());
        }
        let allowed: Vec<_> = addrs
            .iter()
            .copied()
            .filter(|a| !is_non_public_ip(a.ip()))
            .collect();
        if allowed.is_empty() {
            return Err(format!("Blocked non-public IP ({}) by SSRF guard.", addrs[0].ip()));
        }
        allowed
    };
    Ok((parsed.as_str().to_string(), host, resolved))
}

pub fn validate_safe_external_url(raw_url: &str) -> Result<String, String> {
    validate_and_resolve_external_url(raw_url).map(|(s, _, _)| s)
}

/// Validates a tracker or web-seed URL without issuing DNS queries.
pub fn is_safe_endpoint_url(raw_url: &str, allowed_schemes: &[&str]) -> bool {
    let trimmed = raw_url.trim();
    if trimmed.is_empty() || trimmed.len() > 1024 {
        return false;
    }
    let Ok(parsed) = Url::parse(trimmed) else {
        return false;
    };
    if !parsed.username().is_empty() || parsed.password().is_some() {
        return false;
    }
    let scheme = parsed.scheme().to_ascii_lowercase();
    if !allowed_schemes.iter().any(|s| *s == scheme) {
        return false;
    }
    let host = normalize_host_for_check(parsed.host_str().unwrap_or(""));
    if is_blocked_hostname(&host) {
        return false;
    }
    if let Ok(ip) = host.parse::<IpAddr>() {
        if is_non_public_ip(ip) {
            return false;
        }
    }
    true
}

/// Rewrites `socks5://` / `socks4://` to remote-DNS variants when privacy/anon mode is enabled.
pub fn coerce_proxy_for_privacy(proxy: &str, force_remote_dns: bool) -> String {
    let trimmed = proxy.trim();
    if trimmed.is_empty() || !force_remote_dns {
        return trimmed.to_string();
    }
    if trimmed
        .as_bytes()
        .get(..9)
        .is_some_and(|b| b.eq_ignore_ascii_case(b"socks5://"))
    {
        return format!("socks5h://{}", &trimmed[9..]);
    }
    if trimmed
        .as_bytes()
        .get(..9)
        .is_some_and(|b| b.eq_ignore_ascii_case(b"socks4://"))
    {
        return format!("socks4a://{}", &trimmed[9..]);
    }
    trimmed.to_string()
}

pub async fn read_body_limited(resp: &mut reqwest::Response, max_bytes: usize) -> Result<Vec<u8>, String> {
    if let Some(cl) = resp.content_length() {
        if cl > max_bytes as u64 {
            return Err(format!("Response exceeds maximum allowed size ({max_bytes} bytes)."));
        }
    }
    let mut out = Vec::new();
    while let Some(chunk) = resp
        .chunk()
        .await
        .map_err(|e| format!("Read failed: {}", format_reqwest_error(&e)))?
    {
        if out.len().saturating_add(chunk.len()) > max_bytes {
            return Err(format!("Response exceeds maximum allowed size ({max_bytes} bytes)."));
        }
        out.extend_from_slice(&chunk);
    }
    Ok(out)
}

/// Hardened HTTP(S) fetch helper:
/// - When `active_proxy` is set, skips local DNS resolution, coerces SOCKS schemes to remote-DNS
///   variants if `force_remote_dns` is set, and fails closed if the proxy URL is invalid.
/// - Validates every hop strictly without DNS (scheme, blocked internal/metadata hostnames, and
///   literal non-public IPs) and disables automatic redirects (manual loop, max 5 hops).
/// - Lets `reqwest`'s native platform resolver / Happy Eyeballs connect (avoiding Android
///   5G/IPv6/NAT64 breakage from `resolve_to_addrs`), and checks `remote_addr()` before following
///   redirects or reading the body to block explicit loopback/RFC1918/link-local/metadata/ULA IPs.
/// - Enforces an upfront Content-Length check and streaming cumulative byte limit.
pub async fn fetch_url_bytes_hardened(
    raw_url: &str,
    active_proxy: &str,
    force_remote_dns: bool,
    timeout: Duration,
    user_agent: &str,
    max_bytes: usize,
) -> Result<Vec<u8>, String> {
    const MAX_HOPS: usize = 5;
    let eff_proxy = coerce_proxy_for_privacy(active_proxy, force_remote_dns);
    let mut current_url = raw_url.trim().to_string();

    for hop in 0..=MAX_HOPS {
        if current_url
            .as_bytes()
            .get(..8)
            .is_some_and(|b| b.eq_ignore_ascii_case(b"magnet:?"))
        {
            return Err("Only http:// and https:// URLs can be fetched.".to_string());
        }
        let parsed_for_join = validate_external_url_no_dns(&current_url)?;
        let send_url = parsed_for_join.as_str().to_string();

        let mut builder = reqwest::Client::builder()
            .connect_timeout(timeout.min(Duration::from_secs(10)))
            .timeout(timeout)
            .user_agent(user_agent)
            .redirect(reqwest::redirect::Policy::none());

        if !eff_proxy.is_empty() {
            let px = reqwest::Proxy::all(&eff_proxy)
                .map_err(|e| format!("Invalid proxy configuration (fail-closed): {e}"))?;
            builder = builder.proxy(px);
        }

        let client = builder
            .build()
            .map_err(|e| format!("Network client error: {}", format_reqwest_error(&e)))?;
        let mut resp = client
            .get(&send_url)
            .send()
            .await
            .map_err(|e| format!("Fetch failed: {}", format_reqwest_error(&e)))?;

        if eff_proxy.is_empty() {
            if let Some(addr) = resp.remote_addr() {
                if is_explicit_private_ip(addr.ip()) {
                    return Err(format!(
                        "Blocked non-public IP ({}) by SSRF guard.",
                        addr.ip()
                    ));
                }
            }
        }

        if resp.status().is_redirection() {
            if hop >= MAX_HOPS {
                return Err("Too many redirects (SSRF guard).".to_string());
            }
            let loc = resp
                .headers()
                .get(reqwest::header::LOCATION)
                .and_then(|v| v.to_str().ok())
                .ok_or_else(|| "Redirect missing Location header.".to_string())?;
            let next = parsed_for_join
                .join(loc.trim())
                .map_err(|e| format!("Invalid redirect URL: {e}"))?;
            current_url = next.as_str().to_string();
            continue;
        }

        if !resp.status().is_success() {
            return Err(format!("Source returned HTTP {}", resp.status().as_u16()));
        }

        return read_body_limited(&mut resp, max_bytes).await;
    }

    Err("Too many redirects (SSRF guard).".to_string())
}

pub async fn fetch_url_text_hardened(
    raw_url: &str,
    active_proxy: &str,
    force_remote_dns: bool,
    timeout: Duration,
    user_agent: &str,
    max_bytes: usize,
) -> Result<String, String> {
    let bytes = fetch_url_bytes_hardened(
        raw_url,
        active_proxy,
        force_remote_dns,
        timeout,
        user_agent,
        max_bytes,
    )
    .await?;
    Ok(String::from_utf8(bytes)
        .unwrap_or_else(|e| String::from_utf8_lossy(e.as_bytes()).into_owned()))
}


pub async fn fetch_url_bytes_hardened_with_policy(
    raw_url: &str,
    active_proxy: &str,
    force_remote_dns: bool,
    timeout: Duration,
    user_agent: &str,
    max_bytes: usize,
    policy: SsrfPolicy,
) -> Result<Vec<u8>, String> {
    if !policy.allow_lan && !policy.allow_loopback {
        return fetch_url_bytes_hardened(raw_url, active_proxy, force_remote_dns, timeout, user_agent, max_bytes).await;
    }
    const MAX_HOPS: usize = 5;
    let eff_proxy = coerce_proxy_for_privacy(active_proxy, force_remote_dns);
    let mut current_url = raw_url.trim().to_string();
    let mut initial_origin: Option<(String, u16)> = None;
    let mut started_local = false;

    for hop in 0..=MAX_HOPS {
        let hop_policy = if hop == 0 || started_local { policy } else { SsrfPolicy::default() };
        let mut builder = reqwest::Client::builder()
            .redirect(reqwest::redirect::Policy::none())
            .timeout(timeout)
            .user_agent(user_agent);

        let parsed_for_join: Url;
        let send_url: String;

        if !eff_proxy.is_empty() && !started_local && hop > 0 {
            let parsed = validate_external_url_with_policy(&current_url, hop_policy)?;
            let px = reqwest::Proxy::all(&eff_proxy)
                .map_err(|e| format!("Invalid proxy configuration (fail-closed): {e}"))?;
            builder = builder.proxy(px);
            send_url = parsed.as_str().to_string();
            parsed_for_join = parsed;
        } else {
            let candidate = current_url.clone();
            let (safe, host, addrs) = tokio::task::spawn_blocking(move || {
                validate_and_resolve_external_url_with_policy(&candidate, hop_policy)
            })
            .await
            .map_err(|e| format!("Resolver task failed: {e}"))??;
            if safe.as_bytes().get(..8).is_some_and(|b| b.eq_ignore_ascii_case(b"magnet:?")) {
                return Err("Only http:// and https:// URLs can be fetched.".to_string());
            }
            parsed_for_join = Url::parse(&safe).map_err(|e| format!("Invalid URL: {e}"))?;
            let hop_host = host.clone();
            let hop_port = parsed_for_join.port_or_known_default().unwrap_or(443);
            let is_local_now = addrs.iter().any(|a| is_non_public_ip(a.ip()));
            if hop == 0 {
                initial_origin = Some((hop_host.clone(), hop_port));
                started_local = is_local_now;
            } else if started_local && initial_origin.as_ref() != Some(&(hop_host.clone(), hop_port)) {
                return Err("Blocked cross-host redirect from local/LAN custom indexer (SSRF protection).".to_string());
            }
            if !started_local && !eff_proxy.is_empty() {
                let px = reqwest::Proxy::all(&eff_proxy)
                    .map_err(|e| format!("Invalid proxy configuration (fail-closed): {e}"))?;
                builder = builder.proxy(px);
            } else if !host.is_empty() && !addrs.is_empty() {
                builder = builder.resolve_to_addrs(&host, &addrs);
            }
            send_url = safe;
        }

        let client = builder
            .build()
            .map_err(|e| format!("Network client error: {}", format_reqwest_error(&e)))?;
        let mut resp = client
            .get(&send_url)
            .send()
            .await
            .map_err(|e| format!("Fetch failed: {}", format_reqwest_error(&e)))?;

        if resp.status().is_redirection() {
            if hop >= MAX_HOPS {
                return Err("Too many redirects (SSRF guard).".to_string());
            }
            let loc = resp
                .headers()
                .get(reqwest::header::LOCATION)
                .and_then(|v| v.to_str().ok())
                .ok_or_else(|| "Redirect missing Location header.".to_string())?;
            let next = parsed_for_join.join(loc.trim()).map_err(|e| format!("Invalid redirect URL: {e}"))?;
            current_url = next.as_str().to_string();
            continue;
        }
        if !resp.status().is_success() {
            return Err(format!("Source returned HTTP {}", resp.status().as_u16()));
        }
        return read_body_limited(&mut resp, max_bytes).await;
    }
    Err("Too many redirects (SSRF guard).".to_string())
}

pub async fn fetch_url_text_hardened_with_policy(
    raw_url: &str,
    active_proxy: &str,
    force_remote_dns: bool,
    timeout: Duration,
    user_agent: &str,
    max_bytes: usize,
    policy: SsrfPolicy,
) -> Result<String, String> {
    let bytes = fetch_url_bytes_hardened_with_policy(
        raw_url,
        active_proxy,
        force_remote_dns,
        timeout,
        user_agent,
        max_bytes,
        policy,
    )
    .await?;
    Ok(String::from_utf8(bytes)
        .unwrap_or_else(|e| String::from_utf8_lossy(e.as_bytes()).into_owned()))
}

/// Filter resolved socket addresses to public IPs only (preserving RFC 6052 / RFC 8215 NAT64
/// support and mixed-IP filtering) and reject blocked internal hostnames.
pub fn filter_public_socket_addrs<I>(addrs: I, host: &str) -> Result<Vec<SocketAddr>, String>
where
    I: IntoIterator<Item = SocketAddr>,
{
    let norm = normalize_host_for_check(host);
    if is_blocked_hostname(&norm) {
        return Err(format!("Blocked internal hostname: {host}"));
    }
    let mut saw_any = false;
    let mut public_addrs: Vec<SocketAddr> = Vec::new();
    for addr in addrs {
        saw_any = true;
        if !is_non_public_ip(addr.ip()) && !public_addrs.contains(&addr) {
            public_addrs.push(addr);
        }
    }
    if !saw_any {
        return Err(format!("Could not resolve host '{host}'."));
    }
    if public_addrs.is_empty() {
        return Err(format!(
            "Blocked non-public address for {host} (SSRF protection)."
        ));
    }
    Ok(public_addrs)
}

/// Async reqwest DNS resolver that enforces SSRF protection on every direct connection
/// and every redirect hop without blocking Tokio worker threads.
pub struct SafePublicDnsResolver;

impl reqwest::dns::Resolve for SafePublicDnsResolver {
    fn resolve(&self, name: reqwest::dns::Name) -> reqwest::dns::Resolving {
        let host = name.as_str().to_string();
        Box::pin(async move {
            let norm = normalize_host_for_check(&host);
            if is_blocked_hostname(&norm) {
                return Err(Box::new(std::io::Error::new(
                    std::io::ErrorKind::PermissionDenied,
                    format!("Blocked internal hostname: {host}"),
                )) as Box<dyn std::error::Error + Send + Sync>);
            }
            if let Ok(ip) = norm.parse::<IpAddr>() {
                if is_non_public_ip(ip) {
                    return Err(Box::new(std::io::Error::new(
                        std::io::ErrorKind::PermissionDenied,
                        format!("Blocked non-public IP address: {ip} (SSRF protection)."),
                    )) as Box<dyn std::error::Error + Send + Sync>);
                }
                let iter: reqwest::dns::Addrs =
                    Box::new(std::iter::once(SocketAddr::new(ip, 0)));
                return Ok(iter);
            }
            let resolved: Vec<SocketAddr> = tokio::net::lookup_host((norm.as_str(), 0))
                .await
                .map_err(|e| {
                    Box::new(std::io::Error::new(
                        e.kind(),
                        format!("Could not resolve host '{host}': {e}"),
                    )) as Box<dyn std::error::Error + Send + Sync>
                })?
                .collect();
            let public_addrs = filter_public_socket_addrs(resolved, &host).map_err(|msg| {
                Box::new(std::io::Error::new(
                    std::io::ErrorKind::PermissionDenied,
                    msg,
                )) as Box<dyn std::error::Error + Send + Sync>
            })?;
            let iter: reqwest::dns::Addrs = Box::new(public_addrs.into_iter());
            Ok(iter)
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::net::{Ipv4Addr, Ipv6Addr};

    #[test]
    fn filter_public_socket_addrs_rejects_private_loopback_and_link_local() {
        let private_only = vec![
            SocketAddr::new(IpAddr::V4(Ipv4Addr::new(127, 0, 0, 1)), 443),
            SocketAddr::new(IpAddr::V4(Ipv4Addr::new(10, 0, 0, 1)), 443),
            SocketAddr::new(IpAddr::V4(Ipv4Addr::new(169, 254, 169, 254)), 80),
        ];
        let err = filter_public_socket_addrs(private_only, "rebind.example.com").unwrap_err();
        assert!(err.contains("SSRF"), "unexpected error: {err}");
    }

    #[test]
    fn filter_public_socket_addrs_keeps_only_public_ips_from_mixed_results() {
        let mixed = vec![
            SocketAddr::new(IpAddr::V4(Ipv4Addr::new(127, 0, 0, 1)), 443),
            SocketAddr::new(IpAddr::V4(Ipv4Addr::new(1, 1, 1, 1)), 443),
            SocketAddr::new(IpAddr::V4(Ipv4Addr::new(192, 168, 1, 10)), 443),
            SocketAddr::new(IpAddr::V6("64:ff9b:1::101:101".parse::<Ipv6Addr>().unwrap()), 443),
            SocketAddr::new(IpAddr::V6("64:ff9b:1::a9fe:a9fe".parse::<Ipv6Addr>().unwrap()), 443),
        ];
        let kept = filter_public_socket_addrs(mixed, "indexer.example.org").unwrap();
        assert_eq!(kept.len(), 2);
        assert_eq!(kept[0].ip(), IpAddr::V4(Ipv4Addr::new(1, 1, 1, 1)));
        assert_eq!(
            kept[1].ip(),
            IpAddr::V6("64:ff9b:1::101:101".parse::<Ipv6Addr>().unwrap())
        );
    }

    #[test]
    fn nat64_rfc6052_and_rfc8215_unwrapping() {
        assert!(!is_non_public_ip(IpAddr::V6("64:ff9b::1.1.1.1".parse().unwrap())));
        assert!(is_non_public_ip(IpAddr::V6("64:ff9b::127.0.0.1".parse().unwrap())));
        assert!(is_non_public_ip(IpAddr::V6("64:ff9b::169.254.169.254".parse().unwrap())));
        assert!(!is_non_public_ip(IpAddr::V6("64:ff9b:1::1.1.1.1".parse().unwrap())));
        assert!(is_non_public_ip(IpAddr::V6("64:ff9b:1::10.0.0.1".parse().unwrap())));
        assert!(is_non_public_ip(IpAddr::V6("64:ff9b:1::169.254.169.254".parse().unwrap())));
    }

    #[test]
    fn explicit_private_ip_blocks_local_metadata_and_allows_carrier_translation() {
        // Explicit blocked ranges
        assert!(is_explicit_private_ip("127.0.0.1".parse().unwrap()));
        assert!(is_explicit_private_ip("10.0.0.1".parse().unwrap()));
        assert!(is_explicit_private_ip("172.16.5.4".parse().unwrap()));
        assert!(is_explicit_private_ip("192.168.1.1".parse().unwrap()));
        assert!(is_explicit_private_ip("169.254.169.254".parse().unwrap()));
        assert!(is_explicit_private_ip("::1".parse().unwrap()));
        assert!(is_explicit_private_ip("fe80::1".parse().unwrap()));
        assert!(is_explicit_private_ip("fd00:ec2::254".parse().unwrap()));
        assert!(is_explicit_private_ip("fc00::1".parse().unwrap()));
        assert!(is_explicit_private_ip("64:ff9b::127.0.0.1".parse().unwrap()));
        assert!(is_explicit_private_ip("64:ff9b:1::169.254.169.254".parse().unwrap()));
        // Public and carrier-translated addresses allowed
        assert!(!is_explicit_private_ip("1.1.1.1".parse().unwrap()));
        assert!(!is_explicit_private_ip("100.64.0.1".parse().unwrap()));
        assert!(!is_explicit_private_ip("192.0.0.1".parse().unwrap()));
        assert!(!is_explicit_private_ip("64:ff9b::1.1.1.1".parse().unwrap()));
        assert!(!is_explicit_private_ip("64:ff9b:1::8.8.8.8".parse().unwrap()));
    }

    #[test]
    fn validate_external_url_no_dns_blocks_internal_and_allows_public() {
        for bad in [
            "file:///etc/passwd",
            "ftp://example.com/a.torrent",
            "http://localhost/a.torrent",
            "http://sub.localhost/a.torrent",
            "http://router.local/a.torrent",
            "http://service.internal/a.torrent",
            "http://metadata.google.internal/computeMetadata/v1/",
            "http://metadata/latest/",
            "http://instance-data/latest/",
            "http://127.0.0.1/a.torrent",
            "http://10.0.0.1/a.torrent",
            "http://192.168.1.1/a.torrent",
            "http://169.254.169.254/latest/meta-data/",
            "http://[::1]/a.torrent",
            "http://[fd00:ec2::254]/latest/api/token",
        ] {
            assert!(
                validate_external_url_no_dns(bad).is_err(),
                "expected URL to be blocked: {bad}"
            );
        }
        assert!(validate_external_url_no_dns("https://archive.org/download/x/x_archive.torrent").is_ok());
        assert!(validate_external_url_no_dns("https://bitsearch.eu/api/v1/search?q=ubuntu").is_ok());
    }
}
