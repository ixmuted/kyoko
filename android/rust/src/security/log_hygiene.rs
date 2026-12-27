use regex::Regex;
use std::sync::{Once, OnceLock};

fn proxy_creds_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?i)\b(https?|socks5h?|socks4a?|ftp)://([^/\s:@"<>']+):([^/\s@"<>']+)@"#)
            .expect("valid proxy_creds_re")
    })
}

fn proxy_url_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?i)\b(socks5h?|socks4a?)://[^\s"'<>]+"#).expect("valid proxy_url_re")
    })
}

fn proxy_field_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?i)(\b(?:proxy_url|tor_socks5_proxy|http_proxy|https_proxy|all_proxy)\s*[:=]\s*)([^\s,;'"&}]+)"#)
            .expect("valid proxy_field_re")
    })
}

fn token_field_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?i)(\b(?:kyoko_session|x-kyoko-token|authorization|bearer|api[_-]?token|ext[_-]?token|passphrase|password|secret(?:_key)?|access_token|refresh_token)\s*[:=]\s*)(?:bearer\s+)?([^\s,;'"&}]+)"#)
            .expect("valid token_field_re")
    })
}

fn query_param_re() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r#"(?i)([?&](?:q|query|search|search_query|keyword|token|key|secret|pass|password|auth|dn)=)([^&#\s"']+)"#)
            .expect("valid query_param_re")
    })
}

/// Redact sensitive proxy URLs, search queries, and auth/session tokens from log or crash strings.
pub fn sanitize_log_message(input: &str) -> String {
    if input.is_empty() {
        return String::new();
    }
    let s = proxy_creds_re().replace_all(input, "$1://[REDACTED]@");
    let s = proxy_url_re().replace_all(&s, "$1://[REDACTED_PROXY]");
    let s = proxy_field_re().replace_all(&s, "${1}[REDACTED_PROXY]");
    let s = token_field_re().replace_all(&s, "${1}[REDACTED]");
    let s = query_param_re().replace_all(&s, "${1}[REDACTED]");
    s.into_owned()
}

/// Install a process-wide panic hook that redacts sensitive values before emitting crash logs.
pub fn install_sanitized_panic_hook() {
    static ONCE: Once = Once::new();
    ONCE.call_once(|| {
        std::panic::set_hook(Box::new(|info| {
            let loc = info
                .location()
                .map(|l| format!("{}:{}", l.file(), l.line()))
                .unwrap_or_else(|| "unknown".to_string());
            let raw_msg = if let Some(s) = info.payload().downcast_ref::<&str>() {
                (*s).to_string()
            } else if let Some(s) = info.payload().downcast_ref::<String>() {
                s.clone()
            } else {
                "panic".to_string()
            };
            let safe_msg = sanitize_log_message(&raw_msg);
            tracing::error!("KyokoCore panic at {loc}: {safe_msg}");
            #[cfg(target_os = "android")]
            log::error!("KyokoCore panic at {loc}: {safe_msg}");
        }));
    });
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn redacts_proxy_urls_queries_and_tokens() {
        let raw = "connect failed via socks5h://alice:hunter2@proxy.internal:1080 for https://idx.example/api?q=secret+movie&token=abc12345 authorization=Bearer mytoken999";
        let clean = sanitize_log_message(raw);
        assert!(!clean.contains("alice"));
        assert!(!clean.contains("hunter2"));
        assert!(!clean.contains("proxy.internal"));
        assert!(!clean.contains("secret+movie"));
        assert!(!clean.contains("abc12345"));
        assert!(!clean.contains("mytoken999"));
        assert!(clean.contains("[REDACTED]"));
    }
}
