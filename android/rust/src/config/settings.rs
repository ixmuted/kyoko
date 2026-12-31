use serde::{Deserialize, Serialize};
use std::fs;
use std::path::Path;

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct CustomSearchSource {
    pub id: String,
    pub name: String,
    pub url: String,
}

impl Default for CustomSearchSource {
    fn default() -> Self {
        Self {
            id: String::new(),
            name: String::new(),
            url: String::new(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct RssFeed {
    pub id: String,
    pub url: String,
    pub category: String,
    pub filter_regex: String,
    pub enabled: bool,
}

impl Default for RssFeed {
    fn default() -> Self {
        Self {
            id: String::new(),
            url: String::new(),
            category: String::new(),
            filter_regex: String::new(),
            enabled: true,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct AutoCatRule {
    pub ext: String,
    pub category: String,
}

impl Default for AutoCatRule {
    fn default() -> Self {
        Self {
            ext: String::new(),
            category: String::new(),
        }
    }
}

fn default_true() -> bool {
    true
}

#[derive(Debug, Clone, Serialize, Deserialize, uniffi::Record)]
#[serde(default)]
pub struct AppSettings {
    pub download_dir: String,
    pub theme: String,
    pub ui_font: String,
    pub time_format: String,
    pub card_detail_level: String,
    pub show_saved_path_on_cards: bool,
    pub show_save_to_device_btn: String,

    pub search_source_default: String,
    pub min_seeders_default: i32,
    pub keep_running_in_background: bool,
    pub battery_saver_throttle: bool,
    pub metered_throttle: bool,

    pub sequential: bool,
    pub start_paused: bool,
    pub first_last_piece: bool,
    pub auto_recheck_missing: bool,
    pub max_parallel: u32,
    pub save_device_zip_mode: String,
    pub zip_compression_level: String,
    pub auto_cleanup_temp_zips: bool,
    pub seed_ratio: f64,
    pub seed_time: u32,
    pub rss_poll_minutes: u32,

    pub dl_limit: String,
    pub ul_limit: String,
    pub dl_ul_limit: String,
    pub max_storage_limit: String,
    pub daily_data_limit: String,
    pub min_battery_percent: u32,
    pub alt_speed_enabled: bool,
    pub alt_dl_limit: String,
    pub alt_ul_limit: String,
    pub alt_schedule_enabled: bool,
    pub alt_schedule_start: String,
    pub alt_schedule_end: String,

    pub bt_port: u16,
    pub max_peers: String,
    pub enable_dht: bool,
    pub enable_dht6: bool,
    pub enable_pex: bool,
    pub enable_lpd: bool,
    pub enable_upnp: bool,
    pub enable_natpmp: bool,
    #[serde(default = "default_true")]
    pub enable_utp: bool,
    pub announce_to_all_trackers: bool,
    pub require_crypto: bool,
    pub proxy_url: String,
    pub anonymous_mode: bool,
    pub privacy_mask_ip: bool,
    pub privacy_kill_switch: bool,
    pub tor_socks5_proxy: String,
    pub disable_dht_anon: bool,
    pub disable_lpd_pex_anon: bool,
    pub doh_enabled: bool,
    #[serde(default)]
    pub allow_lan_indexers: bool,
    #[serde(default)]
    pub allow_loopback_indexers: bool,
    pub ip_blocklist_enabled: bool,
    pub disk_cache_mb: u32,
    pub file_allocation: String,
    pub save_metadata: bool,
    pub check_integrity: bool,
    pub allow_overwrite: bool,
    pub connect_timeout: u32,
    pub tracker_timeout: u32,

    pub notify_on_complete: bool,
    pub notify_on_error: bool,
    pub notify_on_upload: bool,
    pub notify_toasts: bool,
    pub notify_browser_desktop: bool,
    pub notify_badge: bool,
    pub notify_sound: bool,
    pub haptics_enabled: bool,

    pub ephemeral_mode: bool,
    pub dedupe_downloads: bool,
    pub safe_search: bool,
    pub security_protection_level: String,
    pub malware_guard: bool,
    pub malware_magic_scan: bool,
    #[serde(default = "default_true")]
    pub deep_content_scan: bool,
    #[serde(default)]
    pub blocked_extensions: String,
    #[serde(default)]
    pub online_hash_reputation: bool,
    #[serde(default)]
    pub virustotal_api_key: String,
    #[serde(default)]
    pub malwarebazaar_api_key: String,
    pub auto_update_check: bool,

    pub categories: Vec<String>,
    pub auto_cat_rules: Vec<AutoCatRule>,
    pub custom_search_urls: Vec<CustomSearchSource>,
    pub rss_feeds: Vec<RssFeed>,
}

impl Default for AppSettings {
    fn default() -> Self {
        Self {
            download_dir: String::new(),
            theme: "system".to_string(),
            ui_font: "editorial".to_string(),
            time_format: "12h".to_string(),
            card_detail_level: "balanced".to_string(),
            show_saved_path_on_cards: false,
            show_save_to_device_btn: "auto".to_string(),
            search_source_default: "all".to_string(),
            min_seeders_default: 0,
            keep_running_in_background: true,
            battery_saver_throttle: true,
            metered_throttle: true,
            sequential: false,
            start_paused: false,
            first_last_piece: false,
            auto_recheck_missing: true,
            max_parallel: 4,
            save_device_zip_mode: "multi_only".to_string(),
            zip_compression_level: "store".to_string(),
            auto_cleanup_temp_zips: true,
            seed_ratio: 0.0,
            seed_time: 360,
            rss_poll_minutes: 15,
            dl_limit: "0".to_string(),
            ul_limit: "0".to_string(),
            dl_ul_limit: "64K".to_string(),
            max_storage_limit: "0".to_string(),
            daily_data_limit: "0".to_string(),
            min_battery_percent: 5,
            alt_speed_enabled: false,
            alt_dl_limit: "2M".to_string(),
            alt_ul_limit: "512K".to_string(),
            alt_schedule_enabled: false,
            alt_schedule_start: "09:00".to_string(),
            alt_schedule_end: "23:00".to_string(),
            bt_port: 6881,
            max_peers: "auto".to_string(),
            enable_dht: true,
            enable_dht6: true,
            enable_pex: true,
            enable_lpd: true,
            enable_upnp: true,
            enable_natpmp: true,
            enable_utp: true,
            announce_to_all_trackers: true,
            require_crypto: false,
            proxy_url: String::new(),
            anonymous_mode: false,
            privacy_mask_ip: false,
            privacy_kill_switch: false,
            tor_socks5_proxy: String::new(),
            disable_dht_anon: true,
            disable_lpd_pex_anon: true,
            doh_enabled: false,
            allow_lan_indexers: false,
            allow_loopback_indexers: false,
            ip_blocklist_enabled: false,
            disk_cache_mb: 64,
            file_allocation: "trunc".to_string(),
            save_metadata: true,
            check_integrity: false,
            allow_overwrite: true,
            connect_timeout: 15,
            tracker_timeout: 15,
            notify_on_complete: true,
            notify_on_error: true,
            notify_on_upload: true,
            notify_toasts: true,
            notify_browser_desktop: true,
            notify_badge: false,
            notify_sound: false,
            haptics_enabled: false,
            ephemeral_mode: false,
            dedupe_downloads: true,
            safe_search: false,
            security_protection_level: "normal".to_string(),
            malware_guard: true,
            malware_magic_scan: true,
            deep_content_scan: true,
            blocked_extensions: String::new(),
            online_hash_reputation: false,
            virustotal_api_key: String::new(),
            malwarebazaar_api_key: String::new(),
            auto_update_check: true,
            categories: Vec::new(),
            auto_cat_rules: Vec::new(),
            custom_search_urls: Vec::new(),
            rss_feeds: Vec::new(),
        }
    }
}

impl AppSettings {
    pub fn sanitize(&mut self, default_download_dir: &str) {
        fn is_safe_download_dir(raw: &str) -> bool {
            let trimmed = raw.trim();
            if trimmed.is_empty() || trimmed.contains('\0') {
                return false;
            }
            let p = Path::new(trimmed);
            if p == Path::new("/") {
                return false;
            }
            if p.components().any(|c| matches!(c, std::path::Component::ParentDir)) {
                return false;
            }
            true
        }
        if !is_safe_download_dir(&self.download_dir) {
            self.download_dir = default_download_dir.to_string();
        }
        if !matches!(self.theme.as_str(), "dark" | "light" | "system") {
            self.theme = "system".to_string();
        }
        if !matches!(self.ui_font.as_str(), "editorial" | "sans" | "serif" | "system" | "app") {
            self.ui_font = "editorial".to_string();
        }
        if self.ui_font == "app" {
            self.ui_font = "editorial".to_string();
        }
        if !matches!(self.time_format.as_str(), "12h" | "24h") {
            self.time_format = "12h".to_string();
        }
        if !matches!(self.card_detail_level.as_str(), "minimal" | "balanced" | "detailed") {
            self.card_detail_level = "balanced".to_string();
        }
        if !matches!(self.show_save_to_device_btn.as_str(), "auto" | "always" | "never") {
            self.show_save_to_device_btn = "auto".to_string();
        }
        self.max_parallel = self.max_parallel.clamp(1, 16);
        self.bt_port = self.bt_port.clamp(1024, 65535);
        self.rss_poll_minutes = self.rss_poll_minutes.clamp(1, 1440);
        self.disk_cache_mb = self.disk_cache_mb.clamp(16, 256);
        self.connect_timeout = self.connect_timeout.clamp(3, 120);
        self.tracker_timeout = self.tracker_timeout.clamp(3, 120);
        if !self.seed_ratio.is_finite() {
            self.seed_ratio = 0.0;
        }
        self.seed_ratio = self.seed_ratio.clamp(0.0, 100.0);
        self.seed_time = self.seed_time.min(525_600);
        fn sanitize_speed(val: &str, fallback: &str) -> String {
            let s = val.trim().to_ascii_uppercase();
            if s == "0" {
                return s;
            }
            let (num_part, suffix, mult): (&str, &str, u64) = if let Some(n) = s.strip_suffix("GB/S") {
                (n.trim(), "GB/S", 1024 * 1024 * 1024)
            } else if let Some(n) = s.strip_suffix("MB/S") {
                (n.trim(), "MB/S", 1024 * 1024)
            } else if let Some(n) = s.strip_suffix("KB/S") {
                (n.trim(), "KB/S", 1024)
            } else if let Some(n) = s.strip_suffix("GB") {
                (n.trim(), "G", 1024 * 1024 * 1024)
            } else if let Some(n) = s.strip_suffix("MB") {
                (n.trim(), "M", 1024 * 1024)
            } else if let Some(n) = s.strip_suffix("KB") {
                (n.trim(), "K", 1024)
            } else if let Some(n) = s.strip_suffix('G') {
                (n.trim(), "G", 1024 * 1024 * 1024)
            } else if let Some(n) = s.strip_suffix('M') {
                (n.trim(), "M", 1024 * 1024)
            } else if let Some(n) = s.strip_suffix('K') {
                (n.trim(), "K", 1024)
            } else if let Some(n) = s.strip_suffix('B') {
                (n.trim(), "B", 1)
            } else {
                ("", "", 0)
            };
            const MAX_BPS: u64 = 10 * 1024 * 1024 * 1024;
            if !suffix.is_empty()
                && !num_part.is_empty()
                && !num_part.starts_with('0')
                && num_part.bytes().all(|b| b.is_ascii_digit())
            {
                if let Ok(n) = num_part.parse::<u64>() {
                    if n.checked_mul(mult).map(|b| b <= MAX_BPS).unwrap_or(false) {
                        return format!("{num_part}{suffix}");
                    }
                }
            }
            fallback.to_string()
        }
        self.dl_limit = sanitize_speed(&self.dl_limit, "0");
        self.ul_limit = sanitize_speed(&self.ul_limit, "0");
        self.dl_ul_limit = sanitize_speed(&self.dl_ul_limit, "64K");
        fn sanitize_size_limit(val: &str) -> String {
            let raw_up = val.trim().to_ascii_uppercase();
            let s = raw_up
                .strip_suffix("TB").map(|n| format!("{}T", n.trim()))
                .or_else(|| raw_up.strip_suffix("GB").map(|n| format!("{}G", n.trim())))
                .or_else(|| raw_up.strip_suffix("MB").map(|n| format!("{}M", n.trim())))
                .unwrap_or(raw_up);
            if s.is_empty() || s == "0" || s == "OFF" || s == "NONE" || s == "UNLIMITED" {
                return "0".to_string();
            }
            if s.len() >= 2 && (s.ends_with('M') || s.ends_with('G') || s.ends_with('T')) {
                let num = s[..s.len() - 1].trim();
                if !num.starts_with('0') && num.chars().all(|c| c.is_ascii_digit()) {
                    if let Ok(n) = num.parse::<u64>() {
                        let mult: u64 = match s.as_bytes()[s.len() - 1] {
                            b'M' => 1024 * 1024,
                            b'G' => 1024 * 1024 * 1024,
                            _ => 1024 * 1024 * 1024 * 1024,
                        };
                        if let Some(total) = n.checked_mul(mult) {
                            if total >= 10 * 1024 * 1024 && total <= 100 * 1024 * 1024 * 1024 * 1024 {
                                return s;
                            }
                        }
                    }
                }
            }
            "0".to_string()
        }
        self.max_storage_limit = sanitize_size_limit(&self.max_storage_limit);
        self.daily_data_limit = sanitize_size_limit(&self.daily_data_limit);
        self.security_protection_level = self.security_protection_level.trim().to_ascii_lowercase();
        if !matches!(self.security_protection_level.as_str(), "off" | "normal" | "strict") {
            self.security_protection_level = if self.malware_guard { "normal".to_string() } else { "off".to_string() };
        }
        if self.security_protection_level == "off" {
            self.malware_guard = false;
        } else if self.security_protection_level == "strict" {
            self.malware_guard = true;
            self.malware_magic_scan = true;
            self.deep_content_scan = true;
        }
        self.blocked_extensions = self
            .blocked_extensions
            .trim()
            .chars()
            .filter(|c| !c.is_control())
            .take(500)
            .collect();
        self.min_battery_percent = self.min_battery_percent.min(20);
        self.alt_dl_limit = sanitize_speed(&self.alt_dl_limit, "2M");
        self.alt_ul_limit = sanitize_speed(&self.alt_ul_limit, "512K");
        let mp = self.max_peers.trim().to_ascii_lowercase();
        self.max_peers = if mp == "auto" {
            "auto".to_string()
        } else if let Ok(n) = mp.parse::<u32>() {
            if (10..=500).contains(&n) { n.to_string() } else { "auto".to_string() }
        } else {
            "auto".to_string()
        };
        fn normalize_proxy(raw: &str, allow_bare_socks5h: bool) -> String {
            const SCHEMES: &[&str] = &[
                "http://",
                "https://",
                "socks4://",
                "socks4a://",
                "socks5://",
                "socks5h://",
            ];
            let trimmed = raw.trim();
            if trimmed.is_empty() || trimmed.chars().any(|c| c.is_whitespace()) {
                return String::new();
            }
            let has_allowed_scheme = SCHEMES.iter().any(|scheme| {
                trimmed
                    .as_bytes()
                    .get(..scheme.len())
                    .is_some_and(|b| b.eq_ignore_ascii_case(scheme.as_bytes()))
                    && trimmed.len() > scheme.len()
            });
            let candidate = if has_allowed_scheme {
                trimmed.to_string()
            } else if allow_bare_socks5h
                && !trimmed.contains("://")
                && trimmed.contains(':')
            {
                format!("socks5h://{trimmed}")
            } else {
                return String::new();
            };
            let Ok(parsed) = url::Url::parse(&candidate) else {
                return String::new();
            };
            if !matches!(
                parsed.scheme(),
                "http" | "https" | "socks4" | "socks4a" | "socks5" | "socks5h"
            ) {
                return String::new();
            }
            if parsed.host_str().is_none_or(|h| h.is_empty()) {
                return String::new();
            }
            if allow_bare_socks5h && !has_allowed_scheme && parsed.port().is_none() {
                return String::new();
            }
            parsed.as_str().to_string()
        }
        self.proxy_url = normalize_proxy(&self.proxy_url, false);
        self.tor_socks5_proxy = normalize_proxy(&self.tor_socks5_proxy, true);
        let mut seen = std::collections::HashSet::new();
        self.categories.retain(|c| {
            let trimmed = c.trim();
            !trimmed.is_empty() && trimmed != "Default" && seen.insert(trimmed.to_ascii_lowercase())
        });
        for c in &mut self.categories {
            *c = c.trim().to_string();
        }
        self.categories.truncate(50);
        self.custom_search_urls.truncate(100);
        self.rss_feeds.truncate(100);
        self.auto_cat_rules.truncate(100);
    }
    pub fn effective_proxy_url(&self) -> String {
        let px = self.proxy_url.trim();
        if !px.is_empty() {
            return px.to_string();
        }
        if self.privacy_mask_ip || self.anonymous_mode {
            let tor = self.tor_socks5_proxy.trim();
            if !tor.is_empty() {
                return tor.to_string();
            }
        }
        String::new()
    }
}

pub fn parse_size_limit_bytes(raw: &str) -> u64 {
    let s = raw.trim().to_ascii_uppercase();
    if s.is_empty() || s == "0" {
        return 0;
    }
    if s.len() >= 2 && (s.ends_with('M') || s.ends_with('G') || s.ends_with('T')) {
        if let Ok(n) = s[..s.len() - 1].parse::<u64>() {
            let mult: u64 = match s.as_bytes()[s.len() - 1] {
                b'M' => 1024 * 1024,
                b'G' => 1024 * 1024 * 1024,
                _ => 1024 * 1024 * 1024 * 1024,
            };
            const MAX_SIZE_LIMIT_BYTES: u64 = 100 * 1024 * 1024 * 1024 * 1024; // 100 TB ceiling
            return n.saturating_mul(mult).min(MAX_SIZE_LIMIT_BYTES);
        }
    }
    0
}

pub fn atomic_write_json<T: Serialize>(path: &Path, val: &T) -> anyhow::Result<()> {
    use std::io::Write;
    use std::sync::atomic::{AtomicU64, Ordering};
    use std::time::{SystemTime, UNIX_EPOCH};

    static TMP_SEQ: AtomicU64 = AtomicU64::new(0);

    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    let raw = serde_json::to_vec_pretty(val)?;
    let fname = path
        .file_name()
        .map(|s| s.to_string_lossy().to_string())
        .unwrap_or_else(|| "data.json".to_string());
    let pid = std::process::id();
    let nanos = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_nanos())
        .unwrap_or(0);
    let seq = TMP_SEQ.fetch_add(1, Ordering::Relaxed);
    let tmp = path.with_file_name(format!(".{fname}.{pid}.{nanos}.{seq}.tmp"));

    let mut opts = fs::OpenOptions::new();
    opts.write(true).create_new(true);
    #[cfg(unix)]
    {
        use std::os::unix::fs::OpenOptionsExt;
        opts.mode(0o600);
    }
    let mut file = opts.open(&tmp)?;
    if let Err(e) = file.write_all(&raw).and_then(|_| file.sync_all()) {
        drop(file);
        let _ = fs::remove_file(&tmp);
        return Err(e.into());
    }
    drop(file);
    if let Err(e) = fs::rename(&tmp, path) {
        let _ = fs::remove_file(&tmp);
        return Err(e.into());
    }
    Ok(())
}

pub fn load_settings_file(state_dir: &Path, default_download_dir: &str) -> AppSettings {
    let path = state_dir.join("settings.json");
    let mut s = match fs::read_to_string(&path) {
        Ok(txt) => match crate::security::decrypt_json_at_rest::<AppSettings>(state_dir, "settings.json", &txt) {
            Ok(parsed) => parsed,
            Err(_) => {
                let ts = std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .map(|d| d.as_secs())
                    .unwrap_or(0);
                let backup = state_dir.join(format!("settings.json.corrupt.{ts}"));
                let _ = fs::copy(&path, &backup);
                AppSettings::default()
            }
        },
        Err(_) => {
            if path.exists() {
                let ts = std::time::SystemTime::now()
                    .duration_since(std::time::UNIX_EPOCH)
                    .map(|d| d.as_secs())
                    .unwrap_or(0);
                let backup = state_dir.join(format!("settings.json.corrupt.{ts}"));
                let _ = fs::copy(&path, &backup);
            }
            AppSettings::default()
        }
    };
    s.sanitize(default_download_dir);
    s
}

pub fn save_settings_file(state_dir: &Path, settings: &AppSettings) -> anyhow::Result<()> {
    let envelope = crate::security::encrypt_json_at_rest(state_dir, "settings.json", settings)?;
    atomic_write_json(&state_dir.join("settings.json"), &envelope)
}
