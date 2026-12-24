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
        if self.download_dir.trim().is_empty() {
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
            if s.len() >= 2 && (s.ends_with('K') || s.ends_with('M')) {
                let num = &s[..s.len() - 1];
                if !num.starts_with('0') && num.chars().all(|c| c.is_ascii_digit()) {
                    return s;
                }
            }
            fallback.to_string()
        }
        self.dl_limit = sanitize_speed(&self.dl_limit, "0");
        self.ul_limit = sanitize_speed(&self.ul_limit, "0");
        self.dl_ul_limit = sanitize_speed(&self.dl_ul_limit, "64K");
        fn sanitize_size_limit(val: &str) -> String {
            let s = val.trim().to_ascii_uppercase();
            if s.is_empty() || s == "0" || s == "OFF" || s == "NONE" || s == "UNLIMITED" {
                return "0".to_string();
            }
            if s.len() >= 2 && (s.ends_with('M') || s.ends_with('G') || s.ends_with('T')) {
                let num = &s[..s.len() - 1];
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
        }
        self.min_battery_percent = self.min_battery_percent.min(50);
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
        let px = self.proxy_url.trim();
        let px_ok = px.is_empty()
            || (!px.chars().any(|c| c.is_whitespace())
                && ["http://", "https://", "socks4://", "socks4a://", "socks5://", "socks5h://"]
                    .iter()
                    .any(|scheme| {
                        px.len() > scheme.len()
                            && px[..scheme.len()].eq_ignore_ascii_case(scheme)
                            && !px[scheme.len()..].is_empty()
                    }));
        if !px_ok {
            self.proxy_url.clear();
        } else {
            self.proxy_url = px.to_string();
        }
        let tpx = self.tor_socks5_proxy.trim();
        let tpx_ok = tpx.is_empty()
            || (!tpx.chars().any(|c| c.is_whitespace())
                && ["http://", "https://", "socks4://", "socks4a://", "socks5://", "socks5h://"]
                    .iter()
                    .any(|scheme| {
                        tpx.len() > scheme.len()
                            && tpx[..scheme.len()].eq_ignore_ascii_case(scheme)
                            && !tpx[scheme.len()..].is_empty()
                    }));
        if !tpx_ok {
            self.tor_socks5_proxy.clear();
        } else {
            self.tor_socks5_proxy = tpx.to_string();
        }
        let mut seen = std::collections::HashSet::new();
        self.categories.retain(|c| {
            let trimmed = c.trim();
            !trimmed.is_empty() && trimmed != "Default" && seen.insert(trimmed.to_ascii_lowercase())
        });
        for c in &mut self.categories {
            *c = c.trim().to_string();
        }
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
            return n.saturating_mul(mult);
        }
    }
    0
}

pub fn atomic_write_json<T: Serialize>(path: &Path, val: &T) -> anyhow::Result<()> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent)?;
    }
    let tmp = path.with_extension("json.tmp");
    let raw = serde_json::to_vec_pretty(val)?;
    fs::write(&tmp, raw)?;
    fs::rename(&tmp, path)?;
    Ok(())
}

pub fn load_settings_file(state_dir: &Path, default_download_dir: &str) -> AppSettings {
    let path = state_dir.join("settings.json");
    let mut s = fs::read_to_string(&path)
        .ok()
        .and_then(|txt| serde_json::from_str::<AppSettings>(&txt).ok())
        .unwrap_or_default();
    s.sanitize(default_download_dir);
    s
}

pub fn save_settings_file(state_dir: &Path, settings: &AppSettings) -> anyhow::Result<()> {
    atomic_write_json(&state_dir.join("settings.json"), settings)
}
