# kyoko/ui_settings_schema.py — Claude-style Settings schema, row templates (including
# Anthropic Serif/Sans/System font picker & stacked Download Folder card), and category metadata.

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon, theme_preview_svg
from kyoko.ui_settings_widgets import SHORTCUT_GROUPS, render_widget

E = html_lib.escape

COLAB_ONLY = frozenset({"auto_drive"})

COLAB_UNSUPPORTED = frozenset({
    "lan_enabled", "lan_allowed_ips", "lan_port", "bt_port",
    "enable_lpd", "enable_dht6", "net_interface", "notify_browser_desktop",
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
        ("cookies", "Cookie Choices", "sliders"),
        ("updates", "Updates & Version", "refresh-cw"),
    ],
]

SECTIONS = [
    {
        "id": "general", "icon": "sliders", "title": "General",
        "sub": "Download folder, time format, and default search index.",
        "rows": [
            ("download_dir", "path", "Download folder", "Finished and active transfers are saved here.", {}),
            ("time_format", "select", "Time format", "Used for timestamps across the workspace.", {"options": [("12h", "12-hour"), ("24h", "24-hour")]}),
            ("search_source_default", "select", "Default search index", "Pre-selected in Search Torrents and the extension.", {
                "options": [("all", "All Indexes"), ("apibay", "APIBay"), ("archive", "Internet Archive"), ("yts", "YTS Movies"), ("torrentscsv", "Torrents-CSV"), ("nyaa", "Nyaa"), ("solidtorrents", "SolidTorrents"), ("knaben", "Knaben")]
            }),
            ("min_seeders_default", "select", "Minimum seeders", "Default filter in Search Torrents.", {
                "options": [("0", "Any"), ("1", "1+"), ("5", "5+"), ("20", "20+"), ("50", "50+")], "int": True
            }),
            ("auto_drive", "switch", "Copy finished files to Google Drive", "Automatically sync completed transfers in Colab.", {}),
        ],
        "widgets": ["drive", "desktop_shortcut", "sources"],
    },
    {
        "id": "appearance", "icon": "palette", "title": "Appearance",
        "sub": "Theme, typography, and transfer row density.",
        "rows": [
            ("theme", "theme", "Theme", "Choose dark, light, or match your system.", {}),
            ("ui_font", "font", "Typography", "Switch between Anthropic Serif, Inter Sans, or System UI.", {}),
            ("card_detail_level", "select", "Transfer row detail", "Minimal hides stats; detailed shows folder paths.", {
                "options": [("minimal", "Minimal"), ("balanced", "Balanced"), ("detailed", "Detailed")]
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
        "sub": "Default transfer behavior, battery & background controls, and organization.",
        "rows": [
            ("sequential", "switch", "Sequential download by default", "Fetch pieces in order so media can play early.", {}),
            ("start_paused", "switch", "Start new transfers paused", "Queue new transfers without starting them immediately.", {}),
            ("max_parallel", "num", "Parallel downloads", "Maximum concurrent active transfers (1–16).", {"min": 1, "max": 16}),
            ("auto_close_idle", "switch", "Auto-close engine when idle", "Stop background service after 2 minutes of inactivity to save battery.", {}),
            ("pause_on_low_battery", "switch", "Pause on low battery", "Automatically pause active transfers below 15% battery.", {}),
            ("wifi_only_downloads", "switch", "Wi-Fi only downloads", "Pause transfers automatically on metered cellular networks.", {}),
            ("save_device_zip_mode", "select", "ZIP archive behavior", "Single files stream directly unless set to Always ZIP.", {
                "options": [("multi_only", "ZIP multi-file only"), ("always_zip", "Always ZIP"), ("never_zip", "Never ZIP")]
            }),
            ("first_last_piece", "switch", "Prioritize first and last pieces", "Helps media players read headers sooner.", {"adv": True}),
            ("seed_ratio", "num", "Stop seeding at ratio", "0 keeps seeding until stopped manually.", {"min": 0, "max": 100, "step": "0.1", "adv": True}),
            ("seed_time", "num", "Stop seeding after (minutes)", "0 keeps seeding until stopped manually.", {"min": 0, "max": 525600, "adv": True}),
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
            ("torrent_engine_mode", "select", "Engine mode", "Auto uses aria2c online and switches to WebRTC offline.", {
                "options": [
                    ("auto", "Auto (Normal online, WebRTC offline)"),
                    ("normal", "Normal (aria2c)"),
                    ("webtorrent", "WebRTC / Browser Hub"),
                    ("both", "Both Normal & WebRTC"),
                ]
            }),
            ("webtorrent_enabled", "switch", "Prefer WebRTC / Browser Hub", "Enable in-browser WebTorrent peers alongside local hub.", {"id": "addWebRtc"}),
            ("file_allocation", "select", "File allocation", "How disk space is reserved on start.", {
                "options": [("none", "None"), ("prealloc", "Preallocate"), ("trunc", "Truncate"), ("falloc", "fallocate")],
                "restart": True, "adv": True,
            }),
            ("max_connections_per_server", "num", "Connections per server", "HTTP/FTP connections per host (1–16).", {"min": 1, "max": 16, "restart": True, "adv": True}),
            ("split_count", "num", "Split count", "Segments per HTTP transfer (1–64).", {"min": 1, "max": 64, "restart": True, "adv": True}),
            ("min_split_size", "mono", "Minimum split size", "Examples: 1M, 4M.", {"ph": "1M", "restart": True, "adv": True}),
            ("bt_max_open_files", "num", "Max open files", "Open file descriptors for BitTorrent (16–2048).", {"min": 16, "max": 2048, "restart": True, "adv": True}),
            ("bt_request_peer_speed_limit", "mono", "Peer speed threshold", "Request more peers below this speed.", {"ph": "200K", "restart": True, "adv": True}),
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
            ("dl_limit", "mono", "Download speed limit", "0 means unlimited. Examples: 512K, 2M, 10M.", {"ph": "0"}),
            ("ul_limit", "mono", "Upload speed limit", "0 means unlimited. Examples: 512K, 2M.", {"ph": "0"}),
            ("alt_speed_enabled", "switch", "Use alternative speed limits", "Apply secondary bandwidth caps immediately.", {}),
            ("alt_dl_limit", "mono", "Alternative download limit", "Examples: 512K, 2M.", {"ph": "2M"}),
            ("alt_ul_limit", "mono", "Alternative upload limit", "Examples: 128K, 512K.", {"ph": "512K"}),
            ("alt_schedule_enabled", "switch", "Schedule alternative limits", "Switch automatically during the window below.", {}),
            ("alt_schedule_start", "time", "Schedule starts", "Local time.", {}),
            ("alt_schedule_end", "time", "Schedule ends", "Local time (may cross midnight).", {}),
            ("bt_port", "num", "BitTorrent port", "Incoming peer port (1024–65535).", {"min": 1024, "max": 65535, "restart": True, "adv": True}),
            ("max_peers", "num", "Max peers per transfer", "Peer cap per torrent (10–500).", {"min": 10, "max": 500, "adv": True}),
            ("enable_dht", "switch", "DHT", "Discover peers without a central tracker.", {"restart": True, "adv": True}),
            ("enable_dht6", "switch", "DHT over IPv6", "Requires DHT enabled.", {"restart": True, "adv": True}),
            ("enable_pex", "switch", "Peer exchange (PEX)", "Exchange peer lists directly with connected peers.", {"restart": True, "adv": True}),
            ("enable_lpd", "switch", "Local peer discovery", "Find peers on your local network.", {"restart": True, "adv": True}),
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
            ("notify_browser_desktop", "switch", "System notifications", "Native OS alerts on desktop, Android, or browser.", {}),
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
        "sub": "Loopback auth token, backups, and network hardening.",
        "rows": [
            ("ephemeral_mode", "switch", "Don't save search history", "Keep torrent searches in memory only.", {}),
            ("dedupe_downloads", "switch", "Skip duplicate transfers", "Ignore magnets already present in the queue.", {}),
            ("lan_enabled", "switch", "Allow LAN network access", "Off keeps Kyoko bound to 127.0.0.1 only.", {"restart": True, "adv": True}),
            ("lan_allowed_ips", "mono", "Allowed LAN addresses", "Comma-separated IPs or CIDRs.", {"ph": "192.168.1.0/24", "restart": True, "adv": True}),
            ("lan_port", "num", "Network port", "Listening port after restart (1024–65535).", {"min": 1024, "max": 65535, "restart": True, "adv": True}),
            ("strict_origin_guard", "switch", "Strict origin check", "Reject requests from unknown web origins.", {"adv": True}),
            ("csp_strict", "switch", "Strict content security policy", "Block scripts and requests from external origins.", {"adv": True}),
            ("rsa_sign_responses", "switch", "Sign API responses", "Attach an RSA signature header to JSON responses.", {"adv": True}),
            ("security_audit_enabled", "switch", "Write security audit log", "Record blocked requests and token rotations.", {"adv": True}),
            ("search_rate_limit", "num", "Search requests per minute", "0 disables rate limiting.", {"min": 0, "max": 100000, "adv": True}),
            ("api_rate_limit", "num", "API requests per minute", "0 disables rate limiting.", {"min": 0, "max": 1000000, "adv": True}),
            ("malware_magic_scan", "switch", "Inspect file headers during scans", "Detect executables disguised by extension.", {"adv": True}),
            ("blocked_extensions", "mono", "Flagged extensions", "Comma-separated extensions flagged in safety scans.", {"ph": ".exe,.bat", "adv": True}),
            ("privacy_mask_ip", "switch", "Route traffic through SOCKS5 proxy", "Mask your IP address from peers.", {"adv": True}),
            ("tor_socks5_proxy", "mono", "SOCKS5 proxy", "Example: socks5://127.0.0.1:9050.", {"ph": "socks5://127.0.0.1:9050", "adv": True}),
            ("privacy_kill_switch", "switch", "Proxy kill switch", "Block transfers unless the proxy is reachable.", {"adv": True}),
        ],
        "widgets": ["access", "backups"],
    },
    {
        "id": "cookies", "icon": "sliders", "title": "Cookie Choices",
        "sub": "Control local storage used for preferences and search caching.",
        "rows": [],
        "widgets": ["cookies"],
    },
    {
        "id": "updates", "icon": "refresh-cw", "title": "Updates & Version",
        "sub": "Check GitHub Releases, review changes, and update Windows, Linux, or Android.",
        "rows": [
            ("auto_update_check", "switch", "Check for updates automatically", "Quietly check GitHub Releases when Settings opens.", {}),
            ("include_prereleases", "switch", "Include pre-releases", "Receive beta and release-candidate builds from GitHub.", {}),
            ("auto_update_install", "switch", "Auto-install desktop updates", "Automatically download and install new releases on Windows and Linux.", {}),
        ],
        "widgets": ["updates"],
    },
    {
        "id": "danger", "icon": "triangle-alert", "title": "Danger Zone",
        "sub": "Advanced mode and irreversible actions protected by confirmation.",
        "rows": [],
        "widgets": ["danger"],
    },
]


def render_row(sec_id, key, kind, title, desc, ex, val):
    if IN_COLAB and key in ("auto_update_check", "auto_update_install", "include_prereleases"):
        return ""
    if key == "auto_update_install":
        from kyoko.updater import detect_platform
        if detect_platform() not in ("windows", "linux"):
            return ""
    adv = " adv-only" if ex.get("adv") else ""
    colab_off = bool(IN_COLAB and key in COLAB_UNSUPPORTED)
    colab_only_off = bool((not IN_COLAB) and key in COLAB_ONLY)
    row_disabled = colab_off or colab_only_off
    dis = " disabled" if row_disabled else ""
    colab_tag = " colab-only drive-only" if key in COLAB_ONLY else ""
    row_cls = f"row{adv}{colab_tag}{' colab-disabled' if row_disabled else ''}"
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
    elif kind == "font":
        cur = str(val or "serif")
        if cur not in ("serif", "sans", "system"):
            cur = "serif"
        font_opts = [
            ("serif", "Anthropic Serif", "Aa", "Editorial serif"),
            ("sans", "Inter Sans", "Aa", "Clean geometric"),
            ("system", "System", "Aa", "Device default"),
        ]
        cards = "".join(
            f'<button type="button" class="font-opt{" active" if cur == fid else ""}" data-font-val="{fid}" aria-label="{E(flbl)}">'
            f'<span class="font-sample font-sample-{fid}">{E(fsamp)}</span>'
            f'<span class="font-opt-name">{E(flbl)}</span>'
            f'<span class="font-opt-sub">{E(fsub)}</span></button>'
            for fid, flbl, fsamp, fsub in font_opts
        )
        ctl = f'<input type="hidden" {data} value="{E(cur)}"><div class="font-picker" id="fontPicker">{cards}</div>'
    elif kind == "select":
        opts = "".join(f'<option value="{E(str(v))}"{" selected" if str(val) == str(v) else ""}>{E(l)}</option>' for v, l in ex["options"])
        ctl = f'<select {data}{restart}{dis} aria-label="{E(title)}" data-w="220px">{opts}</select>'
    elif kind == "num":
        step = f' step="{ex["step"]}"' if ex.get("step") else ""
        ctl = f'<input class="input mono" type="number" style="width:140px" {data}{restart}{dis} min="{ex.get("min", 0)}" max="{ex.get("max", 999999)}"{step} value="{E(str(val if val is not None else ""))}" aria-label="{E(title)}">'
    elif kind == "time":
        ctl = f'<input class="input mono" type="time" style="width:140px" {data}{restart}{dis} value="{E(str(val or ""))}" aria-label="{E(title)}">'
    elif kind == "path":
        ctl = (
            '<div class="dl-folder-card">'
            f'<div class="dl-folder-path">{icon("folder", 16)}'
            f'<input class="claude-input mono dl-folder-input" type="text" {data} value="{E(str(val or ""))}" aria-label="{E(title)}" autocomplete="off"></div>'
            '<div class="dl-folder-actions">'
            f'<button class="btn sm" type="button" id="pickDir">{icon("folder-open", 15)}<span>Change folder</span></button>'
            f'<button class="btn sm ghost" type="button" id="resetDirBtn">{icon("rotate-ccw", 14)}<span>Reset default</span></button>'
            '</div></div>'
        )
    else:
        ctl = f'<input class="input mono" type="text" style="width:220px" {data}{restart}{dis} value="{E(str(val if val is not None else ""))}" placeholder="{E(ex.get("ph", ""))}" aria-label="{E(title)}" autocomplete="off">'

    fill = " fill" if kind in ("path", "font", "theme") else ""
    rest = ' <span class="badge warn" title="Applies after restarting Kyoko">restart</span>' if ex.get("restart") and not colab_off else ""
    colab_badge = (' <span class="badge" title="Disabled in Google Colab">Colab unavailable</span>' if colab_off else (' <span class="badge" title="Only available in Google Colab">Colab only</span>' if colab_only_off else ''))
    extra = ' <span class="badge" id="notifPermBadge"></span>' if (key == "notify_browser_desktop" and not colab_off) else ""
    err_slot = '<div class="row-desc" data-err style="color:var(--status-danger)" hidden></div>'
    return (
        f'<div class="{row_cls}" data-setting-row="{E(key)}" data-cat="{E(sec_id)}" data-label="{E(title)}" data-hay="{hay}">'
        f'<div class="row-main"><div class="row-title">{E(title)}{rest}{colab_badge}{extra}</div>'
        + (f'<div class="row-desc">{E(desc)}</div>' if desc else "")
        + err_slot
        + f'</div><div class="row-ctl{fill}">{ctl}</div></div>'
    )
