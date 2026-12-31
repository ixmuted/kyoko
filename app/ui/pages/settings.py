import html as html_lib

from app.core.config import IN_COLAB
from app.ui.assets import icon, theme_preview_svg

E = html_lib.escape

COLAB_ONLY = frozenset({"auto_drive"})

COLAB_UNSUPPORTED = frozenset({
    "lan_enabled", "lan_allowed_ips", "lan_port", "bt_port", "allow_lan_indexers", "allow_loopback_indexers",
    "enable_lpd", "enable_dht6", "net_interface", "notify_browser_desktop",
    "keep_running_in_background", "notify_badge",
})

NAV_GROUPS = [
    [
        ("general", "General", "sliders"),
        ("appearance", "Appearance", "palette"),
        ("downloads", "Downloads", "download"),
        ("engine", "Engine", "cpu"),
    ],
    [
        ("network", "Network", "network"),
        ("notifications", "Notifications", "bell"),
        ("shortcuts", "Shortcuts", "keyboard"),
        ("privacy", "Privacy & Security", "shield"),
        ("updates", "Updates", "refresh-cw"),
    ],
]

SHORTCUT_GROUPS = [
    ("Navigation", [
        ("Ctrl K", "Open Command Palette"),
        ("[", "Toggle sidebar"),
        ("G W", "Go to Workstation"),
        ("G U", "Go to Upload"),
        ("G L", "Go to Library"),
        ("G S", "Go to Settings"),
    ]),
    ("Transfers & Upload", [
        ("N", "Focus New Transfer bar"),
        ("C", "Create torrent"),
        ("T", "Import .torrent file"),
        ("Space", "Pause or resume selected transfer"),
    ]),
    ("Search & Overlays", [
        ("/", "Focus search or open Search Torrents"),
        ("Esc", "Close modal, drawer, or popover"),
    ]),
]

SECTIONS = [
    {
        "id": "general", "icon": "sliders", "title": "General",
        "sub": "Download folder, time format, and default search index.",
        "rows": [
            ("download_dir", "path", "Download folder", "Finished and active transfers are saved here.", {}),
            ("time_format", "select", "Time format", "Used for timestamps across the workspace.", {"options": [("12h", "12-hour"), ("24h", "24-hour")]}),
            ("search_source_default", "select", "Default search index", "Pre-selected in Search Torrents and the extension.", {
                "options": [("all", "All Indexes"), ("apibay", "APIBay"), ("archive", "Internet Archive"), ("yts", "YTS Movies"), ("torrentscsv", "Torrents-CSV"), ("nyaa", "Nyaa"), ("solidtorrents", "SolidTorrents"), ("knaben", "Knaben"), ("bitsearch", "BitSearch"), ("eztv", "EZTV"), ("subsplease", "SubsPlease"), ("tokyotosho", "TokyoTosho"), ("distrowatch", "DistroWatch"), ("linuxtracker", "LinuxTracker")]
            }),
            ("min_seeders_default", "select", "Seeders filter default", "Default mode in Search Torrents (Auto = no hard cutoff).", {
                "options": [("0", "Auto"), ("5", "Min 5"), ("10", "Min 10"), ("25", "Min 25"), ("50", "Min 50"), ("100", "Min 100"), ("250", "Min 250"), ("500", "Min 500")], "int": True
            }),
            ("auto_search_as_you_type", "switch", "Auto-search torrents as you type", "Start searching automatically while typing; turn off to search only when you press Enter.", {}),
            ("clear_workstation_on_complete", "switch", "Clear workstation when downloaded", "Automatically clear finished transfers from Workstation once downloaded; files stay on disk and in History.", {}),
            ("keep_running_in_background", "switch", "Run in background", "Keep downloads and seeding running when app is closed.", {}),
            ("auto_drive", "switch", "Copy finished files to Google Drive", "Automatically sync completed transfers in Colab.", {}),
        ],
        "widgets": ["drive", "desktop_shortcut", "sources"],
    },
    {
        "id": "appearance", "icon": "palette", "title": "Appearance",
        "sub": "Theme and transfer row density.",
        "rows": [
            ("theme", "theme", "Theme", "Choose dark, light, or match your system.", {}),
            ("ui_font", "select", "Typography", "Choose the typeface used across headings and labels.", {"options": [("editorial", "Atelier"), ("sans", "Modern"), ("serif", "Classic Serif"), ("system", "System")]}),
            ("card_detail_level", "select", "Transfer row detail", "Compact hides stats; detailed shows peers and folder paths.", {
                "options": [("minimal", "Compact"), ("balanced", "Balanced"), ("detailed", "Detailed")]
            }),
            ("show_saved_path_on_cards", "switch", "Show folder path on rows", "Display where each transfer is saved.", {}),
            ("show_save_to_device_btn", "select", "Save to device button", "Auto shows the action once files exist.", {
                "options": [("auto", "Auto"), ("always", "Always"), ("never", "Never")]
            }),
        ],
        "widgets": [],
    },
    {
        "id": "downloads", "icon": "download", "title": "Downloads",
        "sub": "Storage limits, default transfer behavior, concurrency, and organization.",
        "top_widgets": ["storage_usage"],
        "rows": [
            ("max_storage_limit", "mono", "Maximum storage limit", "Cap disk space for downloads (0 = Off). e.g. 10 GB, 50 GB, 1 TB.", {"ph": "0", "presets": [("10G", "10 GB"), ("25G", "25 GB"), ("50G", "50 GB"), ("100G", "100 GB"), ("0", "Off")]}),
            ("sequential", "switch", "Sequential download by default", "Fetch pieces in order so media can play early.", {}),
            ("start_paused", "switch", "Start new transfers paused", "Queue new transfers without starting them immediately.", {}),
            ("auto_recheck_missing", "switch", "Auto-recheck missing files", "Detect deleted or cleared download files, recheck disk, and re-download missing parts.", {}),
            ("max_parallel", "num", "Parallel downloads", "Maximum concurrent active transfers (1–16).", {"min": 1, "max": 16, "placeholder": "3"}),
            ("save_device_zip_mode", "select", "ZIP archive behavior", "Single files stream directly unless set to Always ZIP.", {
                "options": [("multi_only", "ZIP multi-file only"), ("always_zip", "Always ZIP"), ("never_zip", "Never ZIP")]
            }),
            ("first_last_piece", "switch", "Prioritize first and last pieces", "Helps media players read headers sooner.", {"adv": True}),
            ("seed_ratio", "num", "Stop seeding at ratio", "0 keeps seeding until stopped manually.", {"min": 0, "max": 100, "step": "0.1", "adv": True}),
            ("seed_time", "select", "Auto-stop seeding", "Downloads do not seed automatically (use Start seeding). Published torrents and manual seeding stop after this limit.", {
                "options": [("60", "1 hour"), ("180", "3 hours"), ("360", "6 hours (Default)"), ("720", "12 hours"), ("1440", "24 hours"), ("0", "Off (Unlimited)")], "int": True
            }),
            ("zip_compression_level", "select", "ZIP compression", "Store is fastest; max produces smaller archives.", {
                "options": [("store", "Store"), ("fast", "Fast"), ("balanced", "Balanced"), ("max", "Maximum")], "adv": True
            }),
            ("auto_cleanup_temp_zips", "switch", "Delete temporary ZIPs after download", "Frees disk space once streaming completes.", {"adv": True}),
            ("rss_poll_minutes", "num", "RSS check interval (minutes)", "How often to poll configured feeds.", {"min": 1, "max": 1440, "adv": True}),
        ],
        "widgets": ["categories", "rss"],
    },
    {
        "id": "engine", "icon": "cpu", "title": "Engine",
        "sub": "BitTorrent and WebRTC routing, local hub status, and aria2 tuning.",
        "rows": [
            ("engine_backend", "select", "Torrent engine", "libtorrent is faster with UPnP, uTP, and fastresume; aria2c is classic fallback.", {
                "options": [("libtorrent", "libtorrent (Fast)"), ("aria2", "aria2c (Classic)"), ("auto", "Auto")],
                "restart": True,
            }),
            ("torrent_engine_mode", "select", "Engine mode", "Auto uses Normal online and switches to WebRTC offline.", {
                "options": [
                    ("auto", "Auto"),
                    ("normal", "Normal"),
                    ("webtorrent", "WebRTC"),
                ]
            }),
            ("file_allocation", "select", "File allocation", "How disk space is reserved on start.", {
                "options": [("none", "None"), ("prealloc", "Preallocate"), ("trunc", "Truncate"), ("falloc", "fallocate")],
                "restart": True, "adv": True,
            }),
            ("max_connections_per_server", "num", "Connections per server", "HTTP/FTP connections per host (1–16).", {"min": 1, "max": 16, "restart": True, "adv": True}),
            ("split_count", "num", "Split count", "Segments per HTTP transfer (1–64).", {"min": 1, "max": 64, "restart": True, "adv": True}),
            ("min_split_size", "mono", "Minimum split size", "Examples: 1 MB, 4 MB.", {"ph": "1 MB", "restart": True, "adv": True}),
            ("bt_max_open_files", "num", "Max open files", "Open file descriptors for BitTorrent (16–2048).", {"min": 16, "max": 2048, "restart": True, "adv": True}),
            ("bt_request_peer_speed_limit", "mono", "Peer speed threshold", "Request more peers below this speed. Type auto to adapt automatically (e.g. auto, 15 MB/s, 50 MB/s).", {"ph": "auto", "adv": True}),
            ("max_tries", "num", "Retries", "0 retries indefinitely.", {"min": 0, "max": 30, "restart": True, "adv": True}),
            ("piece_retry_wait", "num", "Seconds between retries", "Delay before retrying failed pieces.", {"min": 0, "max": 60, "restart": True, "adv": True}),
            ("connect_timeout", "num", "Connect timeout (seconds)", "TCP connect timeout (3–120).", {"min": 3, "max": 120, "restart": True, "adv": True}),
            ("tracker_timeout", "num", "Tracker timeout (seconds)", "Tracker announce timeout (3–120).", {"min": 3, "max": 120, "restart": True, "adv": True}),
            ("user_agent", "mono", "User agent", "Sent to HTTP sources.", {"ph": "KYOKO/2.0", "restart": True, "adv": True}),
            ("optimize_concurrent_downloads", "switch", "Optimize concurrent downloads", "Balance bandwidth dynamically across transfers.", {"restart": True, "adv": True}),
            ("save_metadata", "switch", "Keep .torrent metadata", "Save .torrent files for magnet transfers.", {"restart": True, "adv": True}),
            ("check_integrity", "switch", "Verify pieces on resume", "Slower start, safer resume verification.", {"restart": True, "adv": True}),
            ("allow_overwrite", "switch", "Allow overwriting files", "Replace existing files with the same name.", {"restart": True, "adv": True}),
            ("reuse_uri", "switch", "Reuse URIs", "Reuse mirrors when connections remain.", {"restart": True, "adv": True}),
        ],
        "widgets": ["engine_table"],
    },
    {
        "id": "network", "icon": "network", "title": "Network",
        "sub": "Bandwidth limits, alternative speed schedule, and peer discovery.",
        "rows": [
            ("dl_limit", "mono", "Download speed limit", "0 means unlimited (up to 10 GB/s). Examples: 512 KB/s, 10 MB/s, 1 GB/s.", {"ph": "0"}),
            ("ul_limit", "mono", "Upload speed limit", "0 means unlimited (up to 10 GB/s). Examples: 512 KB/s, 2 MB/s, 1 GB/s.", {"ph": "0"}),
            ("dl_ul_limit", "mono", "Upload limit while downloading", "Caps upload during downloads without slowing down downloads; published/seeding torrents stay unlimited (0 = Off).", {"ph": "64K", "presets": [("32K", "32 KB/s"), ("64K", "64 KB/s"), ("128K", "128 KB/s"), ("256K", "256 KB/s"), ("0", "Off")]}),
            ("daily_data_limit", "mono", "Daily data limit", "Pauses at daily cap; resets at midnight (0 = Off).", {"ph": "0", "presets": [("2G", "2 GB"), ("5G", "5 GB"), ("10G", "10 GB"), ("25G", "25 GB"), ("0", "Off")]}),
            ("min_battery_percent", "mono", "Low-battery auto-pause (%)", "Pause when unplugged battery is low (0 = Off, max 20%).", {"ph": "0", "presets": [("0", "Off"), ("5", "5%"), ("10", "10%"), ("15", "15%"), ("20", "20%")]}),
            ("battery_saver_on_battery", "switch", "Power optimization", "Throttle transfer speeds to save power and battery.", {}),
            ("alt_speed_enabled", "switch", "Use alternative speed limits", "Apply secondary bandwidth caps immediately.", {"adv": True}),
            ("alt_dl_limit", "mono", "Alternative download limit", "Examples: 512 KB/s, 2 MB/s, 1 GB/s.", {"ph": "2 MB/s", "adv": True}),
            ("alt_ul_limit", "mono", "Alternative upload limit", "Examples: 128 KB/s, 512 KB/s, 1 GB/s.", {"ph": "512 KB/s", "adv": True}),
            ("alt_schedule_enabled", "switch", "Schedule alternative limits", "Switch automatically during the window below.", {"adv": True}),
            ("alt_schedule_start", "time", "Schedule starts", "Local time.", {"adv": True}),
            ("alt_schedule_end", "time", "Schedule ends", "Local time (may cross midnight).", {"adv": True}),
            ("bt_port", "num", "BitTorrent port", "Incoming peer port (1024–65535).", {"min": 1024, "max": 65535, "restart": True, "adv": True}),
            ("max_peers", "mono", "Max peers per transfer", "Peer cap per torrent (10–500, or auto to scale up/down with connection speed).", {"ph": "auto", "adv": True}),
            ("enable_dht", "switch", "DHT", "Discover peers without a central tracker.", {"restart": True, "adv": True}),
            ("enable_dht6", "switch", "DHT over IPv6", "Requires DHT enabled.", {"restart": True, "adv": True}),
            ("enable_pex", "switch", "Peer exchange (PEX)", "Exchange peer lists directly with connected peers.", {"restart": True, "adv": True}),
            ("enable_lpd", "switch", "Local peer discovery", "Find peers on your local network.", {"restart": True, "adv": True}),
            ("enable_upnp", "switch", "UPnP port forwarding", "Automatically open your BitTorrent port on compatible routers.", {"restart": True, "adv": True}),
            ("enable_natpmp", "switch", "NAT-PMP port forwarding", "Automatic port mapping for NAT-PMP routers.", {"restart": True, "adv": True}),
            ("enable_utp", "switch", "uTP transport (BEP 29)", "UDP NAT traversal & congestion control (auto-disabled under proxy/anonymous mode).", {"restart": True, "adv": True}),
            ("announce_to_all_trackers", "switch", "Announce to all trackers", "Contact every tracker and tier at once for faster peer discovery.", {"restart": True, "adv": True}),
            ("require_crypto", "switch", "Require encrypted peer connections", "Refuse unencrypted BitTorrent handshakes.", {"restart": True, "adv": True}),
            ("proxy_url", "mono", "Proxy URL", "Example: socks5://127.0.0.1:9050.", {"ph": "none", "adv": True}),
            ("net_interface", "mono", "Network interface", "Bind to eth0, wg0, etc. Blank for auto.", {"ph": "automatic", "restart": True, "adv": True}),
            ("disk_cache_mb", "num", "Disk cache (MB)", "In-memory write buffer (16–256).", {"min": 16, "max": 256, "restart": True, "adv": True}),
        ],
        "widgets": [],
    },
    {
        "id": "notifications", "icon": "bell", "title": "Notifications",
        "sub": "Alerts and audio cues when transfers finish or fail.",
        "rows": [
            ("notify_on_complete", "switch", "On download completion", "Notify when a transfer reaches 100%.", {}),
            ("notify_on_error", "switch", "On transfer error", "Notify if a transfer stops with an error.", {}),
            ("notify_on_upload", "switch", "On torrent published", "Notify when a created torrent starts seeding.", {}),
            ("notify_toasts", "switch", "In-page toast notices", "Quiet status cards in the bottom-right corner.", {}),
            ("notify_browser_desktop", "switch", "System notifications", "Native OS alerts on desktop or browser.", {}),
            ("notify_badge", "switch", "App icon badge", "Show the +1/+2 notification badge on the Android app icon.", {}),
            ("notify_sound", "switch", "Notification sound", "Play a subtle chime or custom audio clip.", {}),
        ],
        "widgets": ["sound"],
    },
    {
        "id": "shortcuts", "icon": "keyboard", "title": "Shortcuts",
        "sub": "Keyboard reference and customizable key bindings.",
        "rows": [],
        "widgets": ["shortcuts"],
    },
    {
        "id": "privacy", "icon": "shield", "title": "Privacy & Security",
        "sub": "Offline malware scanning, auth token, backups, and network hardening.",
        "rows": [
            ("ephemeral_mode", "switch", "Ephemeral mode", "Keep searches, logs, and session traces in memory only without writing them to disk.", {}),
            ("dedupe_downloads", "switch", "Skip duplicate transfers", "Ignore magnets already present in the queue.", {}),
            ("safe_search", "switch", "Safe Search & unsafe torrent filter", "Hide inappropriate/NSFW results and suspicious malware-lure torrents in search. Off by default.", {}),
            ("security_protection_level", "select", "Security protection level", "Off disables scanning (unsafe). Normal catches disguised binaries, risky scripts, Office macros, PDF exploits, APK lures, and zip bombs. Strict also flags installers, archives with passwords, and lower-entropy anomalies.", {
                "options": [("off", "Off (Disabled)"), ("normal", "Normal (Default)"), ("strict", "Strict (Extra Protection)")],
            }),
            ("malware_magic_scan", "switch", "Deep header (magic-byte) inspection", "Detect disguised executables hidden behind media or document extensions. Runs 100% offline.", {}),
            ("deep_content_scan", "switch", "Deep offline structure scan", "Inspect PE sections/entropy, APK permissions, Office/OLE2 macros, PDF active content, scripts, TAR/ZIP bombs, and bait lures. Zero data leaves your device.", {}),
            ("native_av_scan", "switch", "Local antivirus integration", "On desktop, run Windows Defender (with quarantine on high-risk detection) or local ClamAV when installed. Never uploads files.", {}),
            ("online_hash_reputation", "switch", "Online hash-only reputation lookup", "Optional. Sends only SHA-256 hashes (never files or filenames) to CIRCL Hashlookup, and VirusTotal or MalwareBazaar if you add API keys. Auto-disabled in Anonymous or Kill Switch mode.", {"adv": True}),
            ("virustotal_api_key", "secret", "VirusTotal API key", "Optional key for SHA-256 lookups via virustotal.com. Encrypted at rest and never exported.", {"ph": "Paste VirusTotal API key", "adv": True}),
            ("malwarebazaar_api_key", "secret", "MalwareBazaar Auth-Key", "Optional key for abuse.ch SHA-256 malware checks (routes through proxy/Tor when configured). Encrypted at rest.", {"ph": "Paste MalwareBazaar Auth-Key", "adv": True}),
            ("anonymous_mode", "switch", "Anonymous mode (strict)", "Hides client identity, disables incoming ports, and routes swarms strictly through your proxy. Off by default.", {"restart": True, "adv": True}),
            ("privacy_mask_ip", "switch", "Route traffic through proxy / Tor", "Routes transfers and torrent search through Proxy URL or Tor SOCKS5 proxy. Off by default.", {"restart": True, "adv": True}),
            ("privacy_kill_switch", "switch", "Proxy kill switch", "Blocks new transfers and pauses active downloads if your configured proxy becomes unreachable.", {"adv": True}),
            ("tor_socks5_proxy", "mono", "Tor / VPN SOCKS5 proxy", "Fallback SOCKS5 proxy used when IP masking is enabled (e.g. socks5://127.0.0.1:9050).", {"ph": "socks5://127.0.0.1:9050", "restart": True, "adv": True}),
            ("disable_dht_anon", "switch", "Disable DHT in anonymous mode", "Prevents DHT peer announcements when anonymous mode or IP masking is active.", {"restart": True, "adv": True}),
            ("disable_lpd_pex_anon", "switch", "Disable LPD & PEX in anonymous mode", "Prevents local peer discovery and peer exchange when anonymous mode or IP masking is active.", {"restart": True, "adv": True}),
            ("doh_enabled", "switch", "DNS-over-HTTPS for search", "Resolves torrent search indexer domains over encrypted HTTPS DNS.", {"adv": True}),
            ("ip_blocklist_enabled", "switch", "Peer IP blocklist filter", "Blocks bogon, link-local, and multicast peer ranges in libtorrent.", {"restart": True, "adv": True}),
            ("lan_enabled", "switch", "Allow LAN network access", "Off keeps Kyoko bound to 127.0.0.1 only.", {"restart": True, "adv": True}),
            ("allow_lan_indexers", "switch", "Allow LAN custom indexers", "Let custom search/RSS URLs reach private LAN servers (e.g. Jackett/Prowlarr). Still blocks cloud metadata and public-to-LAN redirects.", {"adv": True}),
            ("allow_loopback_indexers", "switch", "Allow localhost custom indexers", "Let custom search/RSS URLs reach 127.0.0.1 / localhost (excluding Kyoko's own port). Only enable for local indexers.", {"adv": True}),
            ("lan_tls", "switch", "Encrypt LAN access (self-signed HTTPS)", "Generates a local TLS certificate in state storage for LAN mode.", {"restart": True, "adv": True}),
            ("lan_allowed_ips", "mono", "Allowed LAN addresses", "Comma-separated IPs or CIDRs.", {"ph": "192.168.1.0/24", "restart": True, "adv": True}),
            ("lan_port", "num", "Network port", "Listening port after restart (1024–65535).", {"min": 1024, "max": 65535, "restart": True, "adv": True}),
            ("strict_origin_guard", "switch", "Strict origin check", "Reject requests from unknown web origins.", {"adv": True}),
            ("csp_strict", "switch", "Strict content security policy", "Block scripts and requests from external origins.", {"adv": True}),
            ("rsa_sign_responses", "switch", "Sign API responses", "Attach an RSA signature header to JSON responses.", {"adv": True}),
            ("security_audit_enabled", "switch", "Write security audit log", "Record blocked requests and token rotations.", {"adv": True}),
            ("search_rate_limit", "num", "Search requests per minute", "0 disables rate limiting (up to 100,000/day ceiling).", {"min": 0, "max": 100000, "adv": True}),
            ("api_rate_limit", "num", "API requests per minute", "0 disables rate limiting (up to 1,000,000/day ceiling).", {"min": 0, "max": 1000000, "adv": True}),
            ("blocked_extensions", "mono", "Flagged extensions", "Comma-separated extensions flagged in safety scans.", {"ph": ".exe,.bat", "adv": True}),
        ],
        "widgets": ["access", "backups"],
    },
    {
        "id": "updates", "icon": "refresh-cw", "title": "Updates & Version",
        "sub": "Check GitHub Releases, review changes, and update Windows, Linux, or Web.",
        "rows": [
            ("auto_update_check", "switch", "Check for updates automatically", "Quietly check GitHub Releases when Settings opens.", {}),
            ("auto_update_install", "switch", "Auto-install desktop updates", "Automatically download and install new releases on Windows and Linux.", {}),
        ],
        "widgets": ["updates"],
    },
    {
        "id": "danger", "icon": "triangle-alert", "title": "Danger Zone",
        "sub": "Irreversible actions protected by typed confirmation.",
        "rows": [],
        "widgets": ["danger"],
    },
]

ROW_ICONS = {
    "download_dir": "folder",
    "time_format": "clock",
    "search_source_default": "search",
    "min_seeders_default": "sprout",
    "auto_search_as_you_type": "search",
    "clear_workstation_on_complete": "eraser",
    "keep_running_in_background": "activity",
    "auto_drive": "cloud-upload",
    "theme": "palette",
    "ui_font": "type",
    "card_detail_level": "list",
    "show_saved_path_on_cards": "folder-open",
    "show_save_to_device_btn": "download",
    "sequential": "layers",
    "start_paused": "pause",
    "auto_recheck_missing": "refresh-cw",
    "max_parallel": "gauge",
    "save_device_zip_mode": "file-archive",
    "first_last_piece": "zap",
    "seed_ratio": "share-2",
    "seed_time": "hourglass",
    "zip_compression_level": "package",
    "auto_cleanup_temp_zips": "trash",
    "rss_poll_minutes": "rss",
    "engine_backend": "cpu",
    "torrent_engine_mode": "sliders",
    "file_allocation": "hard-drive",
    "max_connections_per_server": "network",
    "split_count": "layers",
    "min_split_size": "hard-drive-download",
    "bt_max_open_files": "files",
    "bt_request_peer_speed_limit": "gauge",
    "max_tries": "refresh-cw",
    "piece_retry_wait": "clock",
    "connect_timeout": "hourglass",
    "tracker_timeout": "radio",
    "user_agent": "terminal",
    "optimize_concurrent_downloads": "sparkles",
    "save_metadata": "save",
    "check_integrity": "shield-check",
    "allow_overwrite": "file-text",
    "reuse_uri": "link",
    "dl_limit": "arrow-down",
    "ul_limit": "arrow-up",
    "dl_ul_limit": "arrow-up",
    "max_storage_limit": "hard-drive",
    "daily_data_limit": "activity",
    "min_battery_percent": "battery-low",
    "battery_saver_on_battery": "power-saver",
    "alt_speed_enabled": "gauge",
    "alt_dl_limit": "arrow-down",
    "alt_ul_limit": "arrow-up",
    "alt_schedule_enabled": "calendar",
    "alt_schedule_start": "clock",
    "alt_schedule_end": "clock",
    "bt_port": "port-forward",
    "max_peers": "peer-exchange",
    "enable_dht": "radio-tower",
    "enable_dht6": "radio",
    "enable_pex": "peer-exchange",
    "enable_lpd": "wifi",
    "enable_upnp": "port-forward",
    "enable_natpmp": "port-forward",
    "enable_utp": "activity",
    "announce_to_all_trackers": "radio",
    "require_crypto": "lock",
    "proxy_url": "globe",
    "net_interface": "network",
    "disk_cache_mb": "hard-drive",
    "notify_on_complete": "circle-check",
    "notify_on_error": "triangle-alert",
    "notify_on_upload": "upload",
    "notify_toasts": "bell",
    "notify_browser_desktop": "monitor",
    "notify_badge": "circle-dot",
    "notify_sound": "volume-2",
    "ephemeral_mode": "eye-off",
    "safe_search": "globe",
    "dedupe_downloads": "filter",
    "lan_enabled": "network",
    "allow_lan_indexers": "network",
    "allow_loopback_indexers": "network",
    "lan_allowed_ips": "shield",
    "lan_port": "port-forward",
    "strict_origin_guard": "shield-check",
    "csp_strict": "lock",
    "rsa_sign_responses": "key-round",
    "security_audit_enabled": "file-text",
    "search_rate_limit": "gauge",
    "api_rate_limit": "activity",
    "malware_magic_scan": "scan-search",
    "deep_content_scan": "shield-check",
    "native_av_scan": "cpu",
    "online_hash_reputation": "globe",
    "virustotal_api_key": "key-round",
    "malwarebazaar_api_key": "key-round",
    "blocked_extensions": "shield-alert",
    "privacy_mask_ip": "eye-off",
    "tor_socks5_proxy": "globe",
    "privacy_kill_switch": "shield-alert",
    "auto_update_check": "refresh-cw",
    "auto_update_install": "download",
}

def render_row(sec_id, key, kind, title, desc, ex, val):
    if IN_COLAB and key in ("auto_update_check", "auto_update_install"):
        return ""
    if key == "auto_update_install":
        from app.core.updater import detect_platform
        if detect_platform() not in ("windows", "linux"):
            return ""
    adv = " adv-only" if ex.get("adv") else ""
    from app.core.updater import detect_platform
    _plat = detect_platform()
    # Hide options that are unsupported on the current platform
    if IN_COLAB and key in COLAB_UNSUPPORTED:
        return ""
    if (not IN_COLAB) and key in COLAB_ONLY:
        return ""
    if key == "notify_badge" and _plat != "android":
        return ""
    if key == "native_av_scan" and _plat == "android":
        return ""
    if key == "keep_running_in_background" and (IN_COLAB or _plat not in ("windows", "linux")):
        return ""
    _bat_hidden = False
    if key in ("min_battery_percent", "battery_saver_on_battery"):
        if IN_COLAB:
            return ""
        try:
            from app.engine.helpers import get_system_battery_status
            if not (get_system_battery_status() or {}).get("has_battery"):
                _bat_hidden = True
        except Exception:
            _bat_hidden = True
    plat_off_badge = ""
    plat_off_tip = ""
    row_disabled = False
    dis = ""
    row_cls = f"row{adv}"
    id_attr = f' id="{E(ex["id"])}"' if ex.get("id") else ""
    data = f'data-key="{key}" data-kind="{kind}"' + (' data-int="1"' if ex.get("int") else "")
    restart = ' data-restart="1"' if ex.get("restart") else ""
    hay = E(f"{title} {desc} {key.replace('_', ' ')}".lower())

    if kind == "switch":
        chk = " checked" if (val and not row_disabled) else ""
        ctl = (
            f'<label class="sw"><input type="checkbox" role="switch"{id_attr} {data}{restart}{dis} '
            f'aria-label="{E(title)}"{chk}><span class="sw-track"></span><span class="sw-thumb"></span></label>'
        )
    elif kind == "theme":
        cur = str(val or "dark")
        if cur not in ("light", "dark", "system"):
            cur = "dark"
        cards = "".join(
            f'<button type="button" class="theme-opt{" active" if cur == m else ""}" data-theme-val="{m}" aria-label="{m.title()} theme">'
            f'{theme_preview_svg(m)}<span>{m.title()}</span></button>'
            for m in ("dark", "light", "system")
        )
        ctl = f'<input type="hidden" {data} value="{E(cur)}"><div class="theme-picker" id="themePicker">{cards}</div>'
    elif kind == "select":
        opts = "".join(f'<option value="{E(str(v))}"{" selected" if str(val) == str(v) else ""}>{E(l)}</option>' for v, l in ex["options"])
        ctl = f'<select {data}{restart}{dis} aria-label="{E(title)}" data-w="240px">{opts}</select>'
    elif kind == "num":
        step = f' step="{ex["step"]}"' if ex.get("step") else ""
        ctl = f'<input class="input mono" type="number" style="width:240px" {data}{restart}{dis} min="{ex.get("min", 0)}" max="{ex.get("max", 999999)}"{step} value="{E(str(val if val is not None else ""))}" aria-label="{E(title)}">'
    elif kind == "time":
        ctl = f'<input class="input mono" type="time" style="width:132px" {data}{restart}{dis} value="{E(str(val or ""))}" aria-label="{E(title)}">'
    elif kind == "secret":
        masked = "********" if str(val or "").strip() else ""
        ph = "Saved (clear to remove)" if masked else ex.get("ph", "")
        ctl = f'<input class="input mono" type="password" style="width:240px" {data}{restart}{dis} value="{masked}" placeholder="{E(ph)}" aria-label="{E(title)}" autocomplete="new-password">'
    elif kind == "path":
        p_val = E(str(val or ""))
        ctl = (
            f'<div class="cluster dir-path-wrap">'
            f'<input class="input mono dir-path-input" type="text" {data} value="{p_val}" title="{p_val}" placeholder="/path/to/downloads" aria-label="{E(title)}" autocomplete="off">'
            f'<button class="btn sm" type="button" id="pickDir">{icon("folder", 16)}<span>Browse</span></button></div>'
        )
    else:
        presets = ex.get("presets")
        if presets:
            cur_up = str(val if val is not None else "").strip().upper()
            pbtns = "".join(
                f'<button type="button" class="btn sm speed-preset-btn{" active" if cur_up == pv.upper() else ""}" data-speed-preset="{E(pv)}" data-preset-key="{E(key)}"{dis}>{E(pl)}</button>'
                for pv, pl in presets
            )
            ctl = (
                f'<div class="speed-preset-ctl">'
                f'<input class="input mono" type="text" {data}{restart}{dis} value="{E(str(val if val is not None else ""))}" placeholder="{E(ex.get("ph", ""))}" aria-label="{E(title)}" autocomplete="off">'
                f'<div class="speed-presets" role="group" aria-label="{E(title)} presets">{pbtns}</div>'
                f'</div>'
            )
        else:
            ctl = f'<input class="input mono" type="text" style="width:240px" {data}{restart}{dis} value="{E(str(val if val is not None else ""))}" placeholder="{E(ex.get("ph", ""))}" aria-label="{E(title)}" autocomplete="off">'

    fill = " fill" if (kind == "path" or ex.get("presets")) else ""
    rest = ' <span class="badge warn" title="Applies after restarting Kyoko">restart</span>' if ex.get("restart") and not row_disabled else ""
    plat_badge_html = f' <span class="badge" title="{E(plat_off_tip)}">{E(plat_off_badge)}</span>' if plat_off_badge else ""
    extra = ' <span class="badge" id="notifPermBadge"></span>' if (key == "notify_browser_desktop" and not row_disabled) else ""
    err_slot = '<div class="row-desc" data-err style="color:var(--status-danger)" hidden></div>'
    row_ico = ROW_ICONS.get(key) or "sliders"
    return (
        f'<div class="{row_cls}" data-setting-row="{E(key)}" data-cat="{E(sec_id)}" data-label="{E(title)}" data-hay="{hay}"' + (' data-battery-only="1" hidden style="display:none"' if _bat_hidden else '') + '>'
        f'<span class="row-ico" aria-hidden="true">{icon(row_ico, 17)}</span>'
        f'<div class="row-main"><div class="row-title">{E(title)}{rest}{plat_badge_html}{extra}</div>'
        + (f'<div class="row-desc">{E(desc)}</div>' if desc else "")
        + err_slot
        + f'</div><div class="row-ctl{fill}">{ctl}</div></div>'
    )

def _render_engine_table(s, port):
    mode_map = {"auto": "Auto", "normal": "Normal", "webtorrent": "WebRTC"}
    mode_lbl = mode_map.get(str(s.get("torrent_engine_mode") or "auto"), "Auto")
    host = "0.0.0.0 (LAN)" if s.get("lan_enabled") and not IN_COLAB else "127.0.0.1 (Loopback)"
    return (
        '<div data-setting-row="engine_status" data-cat="engine" data-label="Local status" data-hay="local hub endpoint mode status port rpc">'
        '<div class="set-section-head" style="margin-top:16px">'
        '<span class="set-section-title">Local endpoint</span>'
        f'<button class="btn btn-ghost sm" type="button" data-do="viewLog">{icon("file-text", 14)}<span>Engine log</span></button>'
        '</div>'
        '<table class="set-table ep-table"><colgroup><col style="width:42%"><col style="width:20%"><col style="width:22%"><col style="width:16%"></colgroup><thead><tr><th>Endpoint</th><th>Mode</th><th>Status</th><th>Port</th></tr></thead><tbody>'
        f'<tr><td class="mono">{E(host)}</td><td id="engModeCell">{E(mode_lbl)}</td>'
        '<td><span class="badge info">Current</span></td>'
        f'<td class="mono">{E(str(port))}</td></tr>'
        '</tbody></table></div>'
    )

def _render_shortcuts_widget():
    tables = []
    for grp, pairs in SHORTCUT_GROUPS:
        rows = "".join(
            f'<tr><td><kbd>{E(k)}</kbd></td><td>{E(lbl)}</td></tr>'
            for k, lbl in pairs
        )
        tables.append(
            f'<div style="margin-top:12px"><div class="row-desc" style="font-weight:500;color:var(--ink-muted);margin-bottom:4px">{E(grp)}</div>'
            f'<table class="set-table"><thead><tr><th style="width:140px">Shortcut</th><th>Action</th></tr></thead><tbody>{rows}</tbody></table></div>'
        )
    return (
        '<div data-setting-row="shortcuts_ref" data-cat="shortcuts" data-label="Keyboard shortcuts reference" data-hay="keyboard shortcuts navigation transfers search command palette">'
        + "".join(tables)
        + '</div>'
        '<div class="set-section-head" style="margin-top:24px"><span class="set-section-title">Custom bindings</span>'
        f'<button class="btn btn-ghost sm" type="button" id="scReset">{icon("rotate-ccw", 14)}<span>Reset defaults</span></button></div>'
        '<div id="scList"></div>'
    )

def render_widget(kind, s, port=6888):
    if kind == "engine_table":
        return _render_engine_table(s, port)
    if kind == "shortcuts":
        return _render_shortcuts_widget()
    if kind == "sound":
        cur_name = E(str(s.get("notify_custom_sound_name") or ""))
        cur_b64 = E(str(s.get("notify_custom_sound_b64") or ""))
        return (
            f'<input type="hidden" data-key="notify_custom_sound_name" data-kind="text" id="soundNameVal" value="{cur_name}">'
            f'<input type="hidden" data-key="notify_custom_sound_b64" data-kind="text" id="soundB64Val" value="{cur_b64}">'
            '<input type="file" id="soundFile" accept="audio/*" class="hidden">'
            '<div class="row" data-setting-row="custom_sound" data-cat="notifications" data-label="Custom notification sound" data-hay="custom notification sound audio test chime">'
            f'<div class="row-main"><div class="row-title">Custom notification sound</div>'
            f'<div class="row-desc" id="soundStatus">{("Using " + cur_name) if cur_name else "Default chime (upload MP3, WAV, or OGG)"}</div></div>'
            '<div class="row-ctl sound-actions">'
            f'<button class="btn sm" type="button" id="btnAddSound">{icon("music", 16)}<span>Add sound</span></button>'
            f'<button class="btn sm" type="button" id="btnTestSound">{icon("volume-2", 16)}<span>Test sound</span></button>'
            f'<button class="btn sm" type="button" id="btnTestNotif">{icon("bell", 16)}<span>Test alert</span></button>'
            f'<button class="btn sm{" hidden" if not cur_name else ""}" type="button" id="btnClearSound" aria-label="Reset sound">{icon("rotate-ccw", 16)}<span>Reset sound</span></button>'
            '</div></div>'
        )
    if kind == "storage_usage":
        return (
            '<div class="row" id="storageUsageRow" data-cat="downloads" data-label="Storage usage" data-hay="storage disk space used free quota limit">'
            '<div class="row-main" style="width:100%">'
            '<div class="row-title">Storage usage</div>'
            '<div class="row-desc" id="storageUsageDesc">Calculating Kyoko storage usage...</div>'
            '<div class="storage-meter" aria-hidden="true"><div class="storage-meter-fill" id="storageUsageFill" style="width:0%"></div></div>'
            '</div>'
            '</div>'
        )
    if kind == "drive":
        if not IN_COLAB:
            return ""
        return (
            '<div class="row" data-setting-row="drive_status" data-cat="general" data-label="Google Drive status" data-hay="google drive colab mount status cloud">'
            '<div class="row-main"><div class="row-title">Google Drive status</div><div class="row-desc" id="driveState">Checking…</div></div>'
            '<div class="row-ctl">'
            f'<button class="btn sm hidden" id="driveMount" type="button">{icon("google-drive", 14)}<span>Mount Drive</span></button>'
            f'<button class="btn sm hidden" id="driveSync" type="button">{icon("cloud-sync", 14)}<span>Sync now</span></button></div></div>'
        )
    if kind == "desktop_shortcut":
        return (
            '<div class="row hidden" id="desktopShortcutRow" data-setting-row="desktop_shortcut" data-cat="general" data-label="Desktop shortcut" data-hay="desktop shortcut launcher start menu app icon magnet">'
            '<div class="row-main"><div class="row-title">Desktop shortcut</div>'
            '<div class="row-desc">Add a KYOKO launcher shortcut to your desktop.</div></div>'
            f'<div class="row-ctl"><button class="btn sm" type="button" id="btnAddShortcut">{icon("plus", 14)}<span>Add shortcut</span></button></div></div>'
        )
    if kind == "sources":
        return (
            '<div class="custom-sources-card">'
            '<div class="row" data-setting-row="custom_sources" data-cat="general" data-label="Custom search sources" data-hay="custom search sources url site rss">'
            '<div class="row-main"><div class="row-title">Custom search sources</div>'
            '<div class="row-desc">Use <span class="inline-code">{query}</span> or <span class="inline-code">{q}</span> in the URL.</div></div></div>'
            '<div id="srcList"></div>'
            '<div class="cluster src-form" style="margin-top:10px"><input class="input" id="srcName" placeholder="Name" aria-label="Source name" style="max-width:160px" autocomplete="off">'
            '<input class="input mono" id="srcUrl" placeholder="https://site/search?q={query}" aria-label="Source URL" style="flex:1;min-width:180px" autocomplete="off">'
            f'<button class="btn sm" id="srcAdd" type="button">{icon("plus", 16)}<span>Add</span></button></div>'
            '</div>'
        )
    if kind == "categories":
        return (
            '<div class="categories-card">'
            '<div class="row" data-setting-row="categories" data-cat="downloads" data-label="Categories" data-hay="categories names tags subfolders">'
            '<div class="row-main"><div class="row-title">Categories</div><div class="row-desc">Organize transfers into subfolders.</div></div></div>'
            '<div class="chips" id="catChips" style="margin:8px 0"></div>'
            f'<div class="cluster cat-add-row"><input class="input" id="catNew" placeholder="New category" aria-label="New category" style="max-width:220px" autocomplete="off"><button class="btn sm" id="catAdd" type="button">{icon("plus", 16)}<span>Add</span></button></div>'
            '</div>'
            '<div class="row adv-only" data-setting-row="auto_rules" data-cat="downloads" data-label="Automatic category rules" data-hay="auto category rules file extensions">'
            '<div class="row-main"><div class="row-title">Automatic rules</div><div class="row-desc">Route transfers into a category by file extension.</div></div>'
            f'<div class="row-ctl"><button class="btn sm" id="ruleAdd" type="button">{icon("plus", 14)}<span>Add rule</span></button></div></div>'
            '<div class="stack adv-only" id="ruleList" style="gap:8px;margin-top:8px"></div>'
        )
    if kind == "rss":
        return (
            '<div class="adv-only" data-setting-row="rss_feeds" data-cat="downloads" data-label="RSS feeds" data-hay="rss feeds auto download">'
            '<div id="rssList" style="margin-top:8px"></div>'
            '<div class="stack" style="gap:8px;margin-top:10px"><div class="cluster"><input class="input" id="rssName" placeholder="Feed name" aria-label="Feed name" style="max-width:180px">'
            '<input class="input mono" id="rssUrl" placeholder="https://example.com/feed.xml" aria-label="Feed URL" style="flex:1;min-width:180px"></div>'
            '<div class="cluster"><input class="input mono" id="rssPat" placeholder="Pattern, e.g. 1080p.*x265" aria-label="Match pattern" style="flex:1;min-width:160px">'
            '<select id="rssCat" aria-label="Category" data-w="140px"></select>'
            f'<button class="btn sm" id="rssAdd" type="button">{icon("plus", 14)}<span>Add feed</span></button>'
            f'<button class="btn sm" id="rssPoll" type="button">{icon("refresh-cw", 14)}<span>Check now</span></button></div></div></div>'
        )
    if kind == "access":
        return (
            '<div class="row" data-setting-row="rpc_token" data-cat="privacy" data-label="RPC Auth Token" data-hay="rpc auth access token extension pairing rotate copy">'
            '<div class="row-main"><div class="row-title">RPC Auth Token</div><div class="row-desc">Used by the browser extension and local API calls.</div></div>'
            '<div class="row-ctl fill"><div class="cluster" style="flex-wrap:nowrap;width:100%">'
            '<input class="input mono" id="tokVal" type="password" readonly value="" aria-label="RPC Auth Token">'
            f'<button class="icon-btn sm" id="tokEye" type="button" aria-label="Show token">{icon("eye", 15)}</button>'
            f'<button class="icon-btn sm" id="tokCopy" type="button" aria-label="Copy token">{icon("copy", 15)}</button>'
            f'<button class="btn sm" id="tokRot" type="button">{icon("key-round", 14)}<span>Rotate</span></button></div></div></div>'
            '<div class="row" data-setting-row="privacy_prefs" data-cat="privacy" data-label="Privacy preferences" data-hay="privacy preferences cookies storage consent">'
            '<div class="row-main"><div class="row-title">Privacy preferences</div><div class="row-desc">Manage local session and UI preference storage.</div></div>'
            '<div class="row-ctl"><button class="btn sm" type="button" data-open-cookies>Privacy preferences</button></div></div>'
            '<div class="row adv-only" data-setting-row="signing_key" data-cat="privacy" data-label="Signing key and audit log" data-hay="rsa signing key rotate security log audit">'
            '<div class="row-main"><div class="row-title">Signing key and audit log</div><div class="row-desc">Regenerate RSA key or inspect security events.</div></div>'
            f'<div class="row-ctl"><button class="btn sm" id="rsaRot" type="button">{icon("fingerprint", 14)}<span>New key</span></button>'
            f'<button class="btn sm" id="secLog" type="button">{icon("file-text", 14)}<span>Security log</span></button></div></div>'
        )
    if kind == "backups":
        rows = [
            ("export_settings", "Export settings", "Save current preferences as JSON.", "Export", "exportSettings"),
            ("import_settings", "Import settings", "Restore preferences from a JSON file.", "Import", "importSettings"),
            ("e2ee_export", "Encrypted backup", "Passphrase-protected settings and history vault.", "Export vault", "e2eeExport"),
            ("e2ee_import", "Restore encrypted backup", "Load a vault file with its passphrase.", "Restore", "e2eeImport"),
            ("clear_searches", "Clear search history", "Remove saved local torrent search queries.", "Clear", "clearSearches"),
        ]
        return "".join(
            f'<div class="row" data-setting-row="{rid}" data-cat="privacy" data-label="{E(t)}" data-hay="{E((t + " " + d).lower())}">'
            f'<div class="row-main"><div class="row-title">{E(t)}</div><div class="row-desc">{E(d)}</div></div>'
            f'<div class="row-ctl"><button class="btn sm" type="button" data-do="{fn}">{E(lbl)}</button></div></div>'
            for rid, t, d, lbl, fn in rows
        )
    if kind == "updates":
        from app.core.updater import detect_platform
        from app.ui.scripts.settings import render_updates_widget
        plat_label = {"windows": "Windows", "linux": "Linux", "colab": "Colab"}.get(detect_platform(), "Web")
        return render_updates_widget(plat_label)
    if kind == "danger":
        mode_row = ('<div class="row" data-setting-row="settings_mode" data-cat="danger" data-label="Advanced settings mode" data-hay="advanced standard normal settings mode expert"><div class="row-main"><div class="row-title">Settings mode</div><div class="row-desc">Show or hide advanced engine, network, and security controls.</div></div>' + f'<div class="row-ctl"><button type="button" class="btn sm" id="modeBtn" aria-label="Switch settings mode">{icon("sliders-horizontal", 15)}<span>Switch to Advanced settings</span></button></div></div>')
        rows = [
            ("clear_history", "Clear transfer history", "Remove all past transfer entries. Files remain on disk.", "Clear history", "clearHistory"),
            ("reset_settings", "Reset settings", "Restore every setting to factory defaults.", "Reset settings", "resetSettings"),
            ("clear_downloaded_files", "Clear downloaded files", "Delete all stored files in your downloads folder. Settings and library history are kept.", "Clear files", "clearDownloadedFiles"),
            ("delete_all", "Delete all Kyoko data", "Erase history, searches, saved uploads, and temp archives.", "Delete data", "deleteAll"),
            ("panic_wipe", "Panic wipe", "Immediately erase history, logs, and local auth keys.", "Panic wipe", "panic"),
        ]
        return mode_row + "".join(
            f'<div class="row" data-setting-row="{rid}" data-cat="danger" data-label="{E(t)}" data-hay="{E((t + " " + d).lower())}">'
            f'<div class="row-main"><div class="row-title danger">{E(t)}</div><div class="row-desc">{E(d)}</div></div>'
            f'<div class="row-ctl"><button class="btn sm danger" type="button" data-do="{fn}">{E(lbl)}</button></div></div>'
            for rid, t, d, lbl, fn in rows
        )
    return ""

import html as html_lib

from app.core.config import IN_COLAB
from app.ui.assets import icon
from app.ui.scripts.settings import SETTINGS_JS
from app.ui.scripts.settings import SETTINGS_GUARDS_JS
from app.ui.scripts.settings import SETTINGS_UPDATES_JS
from app.ui.tokens import page_shell

E = html_lib.escape

def _render_nav_rail():
    groups_html = []
    for g_idx, group in enumerate(NAV_GROUPS):
        btns = "".join(
            f'<button type="button" class="set-nav-btn{" active" if (g_idx == 0 and i == 0) else ""}" '
            f'data-cat-btn="{E(cid)}" aria-current="{"true" if (g_idx == 0 and i == 0) else "false"}">'
            f'{icon(ico, 16)}<span class="set-nav-lbl">{E(lbl)}</span><span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
            for i, (cid, lbl, ico) in enumerate(group)
        )
        groups_html.append(btns)
    group3 = (
        f'<button type="button" class="set-nav-btn" data-cat-btn="danger" aria-current="false">'
        f'{icon("triangle-alert", 16)}<span class="set-nav-lbl">Danger zone</span><span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
    )
    links = (("/help", "Help", "help-circle"), ("/terms", "Terms of Service", "file-text"), ("/privacy", "Privacy Policy", "shield"),
             ("/security", "Security", "shield-check"), ("/cookies", "Cookie choices", "cookie"))
    group4 = "".join(
        f'<a class="set-nav-btn set-legal-link" href="{h}">{icon(ico, 16)}<span class="set-nav-lbl">{E(lbl)}</span>'
        f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></a>'
        for h, lbl, ico in links
    ) + (
        f'<a class="set-nav-btn set-info-link" href="/info">{icon("info", 16)}'
        f'<span class="set-nav-lbl">Info</span>'
        f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></a>'
    )
    groups = groups_html + [group3, group4]
    return '<div class="set-nav-sep"></div>'.join(
        f'<div class="set-nav-group{" set-legal-group" if g is group4 else ""}">{g}</div>' for g in groups
    )

def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    panes = []
    for idx, sec in enumerate(SECTIONS):
        rows = "".join(
            render_row(sec["id"], k, kind, t, d, ex, s.get(k))
            for k, kind, t, d, ex in sec["rows"]
            if IN_COLAB or k not in COLAB_ONLY
        )
        top_widgets = "".join(render_widget(w, s, port=port) for w in sec.get("top_widgets", ()))
        widgets = "".join(render_widget(w, s, port=port) for w in sec.get("widgets", ()) if IN_COLAB or w != "drive")
        hidden = "" if idx == 0 else " hidden"
        panes.append(
            f'<section class="set-section" id="sec-{E(sec["id"])}" data-cat-pane="{E(sec["id"])}"{hidden}>'
            f'<div class="set-section-head"><div><h2 class="set-section-title">{E(sec["title"])}</h2>'
            f'<p class="row-desc">{E(sec["sub"])}</p></div></div>'
            f'<div class="set-rows">{top_widgets}{rows}{widgets}</div></section>'
        )

    colab_banner = (
        f'<div class="banner" style="margin-bottom:20px"><div class="b-l">{icon("colab", 16)}'
        '<span><strong>Google Colab mode active.</strong> Local LAN binding, desktop alerts, and OS folder actions are disabled automatically.</span></div></div>'
    ) if IN_COLAB else ""

    body = f"""
<div class="page wide settings-page">
<header class="page-head">
  <div class="page-head-text">
    <h1 class="page-title">Settings</h1>
    <p class="page-sub">Tune how Kyoko downloads, looks and behaves.</p>
  </div>

</header>
<div class="set-shell">
  <aside class="set-rail" aria-label="Settings categories">
    <div class="set-search-wrap" id="setSearchWrap">
      <div class="search-field block" id="setSearch">
        <span class="search-ico">{icon("search", 15)}</span>
        <input id="settingsSearchInput" type="text" placeholder="Search settings" aria-label="Search settings" aria-controls="settingsSearchPopover" aria-autocomplete="list" autocomplete="off">
        <button type="button" class="search-clear-btn" id="settingsSearchClear" aria-label="Clear search" hidden>{icon("x", 15)}</button>
      </div>
      <div class="popover-surface spop" id="settingsSearchPopover" role="listbox" data-open="false"></div>
    </div>
    <nav class="set-nav" id="settingsNav">
      {_render_nav_rail()}
    </nav>
  </aside>
  <div class="set-pane" id="panels">
    <div class="set-mobile-back" id="setMobileBack">
      <button type="button" class="btn btn-ghost sm set-back-btn" id="setMobileBackBtn">{icon("chevron-left", 16)}<span>Settings</span></button>
    </div>
    {colab_banner}
    {"".join(panes)}
  </div>
  <input type="file" id="importFile" accept="application/json,.json" class="hidden">
</div>
</div>"""
    return page_shell("Settings", "settings", body, SETTINGS_JS + "\n" + SETTINGS_GUARDS_JS + "\n" + SETTINGS_UPDATES_JS, settings=s, token=token, page_class="mobile-set-list")
