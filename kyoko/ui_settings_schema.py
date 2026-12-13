# kyoko/ui_settings_schema.py — Settings schema with 4-mode torrent engine routing,
# default search source selector, equal 3-column theme picker, and Colab guards.

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon, theme_preview_svg

E = html_lib.escape

COLAB_UNSUPPORTED = frozenset({
    "lan_enabled",
    "lan_allowed_ips",
    "lan_port",
    "bt_port",
    "enable_lpd",
    "enable_dht6",
    "net_interface",
    "notify_browser_desktop",
})

SECTIONS = [
    {"id": "general", "icon": "folder-page", "title": "General", "sub": "Download folder, appearance, and time format.", "adv": False, "rows": [
        ("download_dir", "path", "Download folder", "Finished and active files are stored here.", {}),
        ("theme", "theme", "Appearance", "Light, dark, or match your system.", {}),
        ("time_format", "select", "Time format", "Used for timestamps across the app.", {"options": [("12h", "12-hour"), ("24h", "24-hour")]}),
    ]},
    {"id": "transfers", "icon": "bittorrent", "title": "Transfers & Engine Mode", "sub": "Choose between Normal BitTorrent, WebRTC, or both, and set queue defaults.", "adv": False, "rows": [
        ("torrent_engine_mode", "select", "Torrent engine mode", "Auto uses Normal BitTorrent when your local terminal is connected and switches to WebRTC when offline. Synced with the extension.", {
            "options": [
                ("auto", "Auto (Normal online, WebRTC offline)"),
                ("normal", "Normal BitTorrent only (aria2c)"),
                ("webtorrent", "WebRTC / WebTorrent only"),
                ("both", "Both Normal & WebRTC enabled"),
            ]
        }),
        ("max_parallel", "num", "Parallel downloads", "How many transfers run at once (1–16).", {"min": 1, "max": 16}),
        ("dl_limit", "mono", "Download speed limit", "0 means unlimited. Examples: 512K, 2M, 10M.", {"ph": "0"}),
        ("ul_limit", "mono", "Upload speed limit", "0 means unlimited. Examples: 512K, 2M.", {"ph": "0"}),
        ("sequential", "switch", "Sequential download", "Fetch pieces in order so media can play early.", {}),
        ("start_paused", "switch", "Start paused", "Queue new transfers without starting them.", {}),
        ("webtorrent_enabled", "switch", "WebRTC browser swarm", "Allow WebTorrent / WebRTC peer support inside Hub.", {}),
        ("first_last_piece", "switch", "Prioritize first and last pieces", "Helps media players read headers sooner.", {"adv": True}),
        ("seed_ratio", "num", "Stop seeding at ratio", "0 keeps seeding until stopped.", {"min": 0, "max": 100, "step": "0.1", "adv": True}),
        ("seed_time", "num", "Stop seeding after (minutes)", "0 keeps seeding until stopped.", {"min": 0, "max": 525600, "adv": True}),
    ]},
    {"id": "speed", "icon": "gauge", "title": "Alternative speed", "sub": "Secondary speed limits toggled manually or by schedule.", "adv": False, "rows": [
        ("alt_speed_enabled", "switch", "Use alternative limits now", "Also toggled from the gauge button in Hub.", {}),
        ("alt_dl_limit", "mono", "Alternative download limit", "Examples: 512K, 2M.", {"ph": "2M"}),
        ("alt_ul_limit", "mono", "Alternative upload limit", "Examples: 128K, 512K.", {"ph": "512K"}),
        ("alt_schedule_enabled", "switch", "Switch automatically on a schedule", "Apply limits inside the window below.", {}),
        ("alt_schedule_start", "time", "Window starts", "Local time.", {}),
        ("alt_schedule_end", "time", "Window ends", "Local time. Can cross midnight.", {}),
    ]},
    {"id": "display", "icon": "layers", "title": "Display and saving", "sub": "Transfer cards and browser file saving.", "adv": False, "rows": [
        ("card_detail_level", "select", "Transfer card detail", "Minimal hides stats; detailed shows folder paths.", {"options": [("minimal", "Minimal"), ("balanced", "Balanced"), ("detailed", "Detailed")]}),
        ("show_saved_path_on_cards", "switch", "Show folder path on cards", "Display where each transfer is saved.", {}),
        ("show_save_to_device_btn", "select", "Save to device button", "Auto shows it once files exist.", {"options": [("auto", "Auto"), ("always", "Always"), ("never", "Never")]}),
        ("save_device_zip_mode", "select", "ZIP behavior", "Single files stream directly unless set to Always ZIP.", {"options": [("multi_only", "ZIP multi-file only"), ("always_zip", "Always ZIP"), ("never_zip", "Never ZIP")]}),
        ("zip_compression_level", "select", "ZIP compression", "Store is fastest; max makes smallest archives.", {"options": [("store", "Store (no compression)"), ("fast", "Fast"), ("balanced", "Balanced"), ("max", "Maximum")], "adv": True}),
        ("auto_cleanup_temp_zips", "switch", "Delete temporary ZIPs after download", "Frees disk space after download completes.", {"adv": True}),
    ]},
    {"id": "search", "icon": "search", "title": "Search", "sub": "Default torrent search index and custom search URLs.", "adv": False, "rows": [
        ("search_source_default", "select", "Default search index", "Pre-selected in Search torrents and the browser extension.", {"options": [("all", "All Indexes"), ("archive", "Internet Archive"), ("apibay", "APIBay"), ("yts", "YTS Movies")]}),
        ("min_seeders_default", "select", "Minimum seeders", "Pre-selected in Search torrents.", {"options": [("0", "Any"), ("1", "1+"), ("5", "5+"), ("20", "20+"), ("50", "50+")], "int": True}),
    ], "widget": "sources"},
    {"id": "notify", "icon": "bell", "title": "Notifications", "sub": "Alerts when transfers finish or fail.", "adv": False, "rows": [
        ("notify_on_complete", "switch", "When a download completes", "", {}),
        ("notify_on_error", "switch", "When a transfer fails", "", {}),
        ("notify_toasts", "switch", "In-page messages", "Short notifications at the bottom of the screen.", {}),
        ("notify_browser_desktop", "switch", "Desktop notifications", "Prompts for browser permission when enabled.", {}),
        ("notify_sound", "switch", "Notification sound", "Off by default. Play a chime or custom audio.", {}),
    ], "widget": "sound"},
    {"id": "shortcuts", "icon": "keyboard", "title": "Keyboard shortcuts", "sub": "Click any shortcut to record a new key binding.", "adv": False, "rows": [], "widget": "shortcuts"},
    {"id": "drive", "icon": "google-drive", "title": "Google Drive", "sub": "Copy finished downloads to Drive when running in Google Colab.", "adv": False, "rows": [
        ("auto_drive", "switch", "Copy finished files to Drive automatically", "Active in Google Colab.", {}),
    ], "widget": "drive"},
    {"id": "categories", "icon": "tag", "title": "Categories and rules", "sub": "Organize transfers and auto-sort by file extension.", "adv": False, "rows": [], "widget": "categories"},
    {"id": "rss", "icon": "rss", "title": "RSS auto-download", "sub": "Queue items from feeds matching your pattern.", "adv": True, "rows": [
        ("rss_poll_minutes", "num", "Check feeds every (minutes)", "", {"min": 1, "max": 1440}),
    ], "widget": "rss"},
    {"id": "network", "icon": "network", "title": "Network", "sub": "Peer discovery and connection limits. Restart required.", "adv": True, "rows": [
        ("bt_port", "num", "BitTorrent port", "Incoming peer connections (1024–65535).", {"min": 1024, "max": 65535, "restart": True}),
        ("max_peers", "num", "Max peers per transfer", "10–500.", {"min": 10, "max": 500}),
        ("enable_dht", "switch", "DHT", "Find peers without a tracker.", {"restart": True}),
        ("enable_dht6", "switch", "DHT over IPv6", "Requires DHT enabled.", {"restart": True}),
        ("enable_pex", "switch", "Peer exchange", "Learn about peers from other peers.", {"restart": True}),
        ("enable_lpd", "switch", "Local peer discovery", "Find peers on your local network.", {"restart": True}),
        ("require_crypto", "switch", "Require encrypted connections", "Refuse unencrypted peer connections.", {"restart": True}),
        ("proxy_url", "mono", "Proxy", "Example: socks5://127.0.0.1:9050.", {"ph": "none"}),
        ("net_interface", "mono", "Network interface", "Bind to eth0, wg0, etc. Blank for auto.", {"ph": "automatic", "restart": True}),
        ("disk_cache_mb", "num", "Disk cache (MB)", "16–256.", {"min": 16, "max": 256, "restart": True}),
    ]},
    {"id": "engine", "icon": "cpu", "title": "Engine tuning", "sub": "Passed to aria2 at startup. Restart after changes.", "adv": True, "rows": [
        ("file_allocation", "select", "File allocation", "How disk space is reserved.", {"options": [("none", "None"), ("prealloc", "Preallocate"), ("trunc", "Truncate"), ("falloc", "fallocate")], "restart": True}),
        ("max_connections_per_server", "num", "Connections per server", "1–16.", {"min": 1, "max": 16, "restart": True}),
        ("split_count", "num", "Split count", "Segments per download, 1–64.", {"min": 1, "max": 64, "restart": True}),
        ("min_split_size", "mono", "Minimum split size", "Example: 1M, 4M.", {"ph": "1M", "restart": True}),
        ("bt_max_open_files", "num", "Max open files", "16–2048.", {"min": 16, "max": 2048, "restart": True}),
        ("bt_request_peer_speed_limit", "mono", "Peer speed threshold", "Request more peers below this speed.", {"ph": "200K", "restart": True}),
        ("max_tries", "num", "Retries", "0 retries forever.", {"min": 0, "max": 30, "restart": True}),
        ("piece_retry_wait", "num", "Seconds between retries", "", {"min": 0, "max": 60, "restart": True}),
        ("connect_timeout", "num", "Connect timeout (seconds)", "", {"min": 3, "max": 120, "restart": True}),
        ("tracker_timeout", "num", "Tracker timeout (seconds)", "", {"min": 3, "max": 120, "restart": True}),
        ("user_agent", "mono", "User agent", "Sent to HTTP sources.", {"ph": "KYOKO/2.0", "restart": True}),
        ("optimize_concurrent_downloads", "switch", "Optimize concurrent downloads", "Balance bandwidth across transfers.", {"restart": True}),
        ("save_metadata", "switch", "Keep .torrent metadata", "Saves .torrent files for magnet downloads.", {"restart": True}),
        ("check_integrity", "switch", "Verify pieces on resume", "Slower start, safer resume.", {"restart": True}),
        ("allow_overwrite", "switch", "Allow overwriting files", "Existing files with the same name will be overwritten.", {"restart": True}),
        ("reuse_uri", "switch", "Reuse URIs", "", {"restart": True}),
    ]},
    {"id": "security", "icon": "shield-check", "title": "Security and privacy", "sub": "Network access, origin checks, and encryption.", "adv": True, "rows": [
        ("lan_enabled", "switch", "Allow other devices on my network", "Off keeps Kyoko on 127.0.0.1. Restart required.", {"restart": True}),
        ("lan_allowed_ips", "mono", "Allowed addresses", "Comma-separated IPs or CIDRs, e.g. 192.168.1.0/24.", {"ph": "192.168.1.0/24", "restart": True}),
        ("lan_port", "num", "Network port", "Used after a restart (1024–65535).", {"min": 1024, "max": 65535, "restart": True}),
        ("strict_origin_guard", "switch", "Strict origin check", "Reject requests from unknown web origins.", {}),
        ("csp_strict", "switch", "Strict content security policy", "Blocks scripts and requests from other sites.", {}),
        ("rsa_sign_responses", "switch", "Sign API responses", "Adds an RSA signature header to JSON responses.", {}),
        ("security_audit_enabled", "switch", "Write a security log", "Records blocked requests and token changes.", {}),
        ("search_rate_limit", "num", "Search requests per minute", "0 disables the limit.", {"min": 0, "max": 100000}),
        ("api_rate_limit", "num", "API requests per minute", "0 disables the limit.", {"min": 0, "max": 1000000}),
        ("malware_magic_scan", "switch", "Check file headers during scans", "Detects executables disguised by name.", {}),
        ("blocked_extensions", "mono", "Flagged extensions", "Comma-separated extensions flagged in scans.", {"ph": ".exe,.bat"}),
        ("dedupe_downloads", "switch", "Skip duplicate transfers", "Don't re-add transfers already in queue.", {}),
        ("privacy_mask_ip", "switch", "Route traffic through SOCKS5 proxy", "Hides your IP from peers.", {}),
        ("tor_socks5_proxy", "mono", "SOCKS5 proxy", "Example: socks5://127.0.0.1:9050.", {"ph": "socks5://127.0.0.1:9050"}),
        ("privacy_kill_switch", "switch", "Kill switch", "Block transfers unless proxy is reachable.", {}),
        ("ephemeral_mode", "switch", "Don't save search history", "Searches stay in memory only.", {}),
    ], "widget": "access"},
]


def render_row(key, kind, title, desc, ex, val):
    adv = " adv-only" if ex.get("adv") else ""
    colab_off = bool(IN_COLAB and key in COLAB_UNSUPPORTED)
    dis = " disabled" if colab_off else ""
    row_cls = f"row{adv}{' colab-disabled' if colab_off else ''}"
    data = f'data-key="{key}" data-kind="{kind}"' + (' data-int="1"' if ex.get("int") else "")
    restart = ' data-restart="1"' if ex.get("restart") else ""
    hay = E(f"{title} {desc} {key.replace('_', ' ')}".lower())

    if kind == "switch":
        ctl = f'<label class="sw"><input type="checkbox" {data}{restart}{dis} aria-label="{E(title)}"{" checked" if (val and not colab_off) else ""}><i></i></label>'
    elif kind == "theme":
        cur = str(val or "dark")
        if cur not in ("light", "dark", "system"):
            cur = "dark"
        cards = "".join(
            f'<button type="button" class="theme-opt{" active" if cur == m else ""}" data-theme-val="{m}" aria-label="{m.title()} theme">'
            f'{theme_preview_svg(m)}<span>{m.title()}</span></button>'
            for m in ("light", "dark", "system")
        )
        ctl = f'<input type="hidden" {data} value="{E(cur)}"><div class="theme-picker" id="themePicker">{cards}</div>'
    elif kind == "select":
        opts = "".join(f'<option value="{E(str(v))}"{" selected" if str(val) == str(v) else ""}>{E(l)}</option>' for v, l in ex["options"])
        ctl = f'<select {data}{restart}{dis} aria-label="{E(title)}" data-w="220px">{opts}</select>'
    elif kind == "num":
        step = f' step="{ex["step"]}"' if ex.get("step") else ""
        ctl = f'<input class="input" type="number" {data}{restart}{dis} min="{ex.get("min", 0)}" max="{ex.get("max", 999999)}"{step} value="{E(str(val if val is not None else ""))}" aria-label="{E(title)}">'
    elif kind == "time":
        ctl = f'<input class="input" type="time" {data}{restart}{dis} value="{E(str(val or ""))}" aria-label="{E(title)}">'
    elif kind == "path":
        ctl = (
            f'<div class="cluster" style="flex-wrap:nowrap;width:100%">'
            f'<input class="input mono" type="text" {data} value="{E(str(val or ""))}" aria-label="{E(title)}" autocomplete="off">'
            f'<button class="btn eq" type="button" id="pickDir">{icon("folder-page", 16)}<span>Select folder</span></button></div>'
        )
    else:
        ctl = f'<input class="input mono" type="text" {data}{restart}{dis} value="{E(str(val if val is not None else ""))}" placeholder="{E(ex.get("ph", ""))}" aria-label="{E(title)}" autocomplete="off">'

    fill = " fill" if kind in ("mono", "path") else ""
    rest = ' <span class="badge warn" title="Applies after restarting Kyoko">restart</span>' if ex.get("restart") and not colab_off else ""
    colab_badge = ' <span class="badge" title="Disabled in Google Colab runtime">Colab unavailable</span>' if colab_off else ""
    extra_badge = ' <span class="badge" id="notifPermBadge" style="margin-left:6px"></span>' if (key == "notify_browser_desktop" and not colab_off) else ""
    return (
        f'<div class="{row_cls}" data-hay="{hay}"><div class="row-main"><div class="row-title">{E(title)}{rest}{colab_badge}{extra_badge}</div>'
        + (f'<div class="row-desc">{E(desc)}</div>' if desc else "")
        + f'</div><div class="row-ctl{fill}">{ctl}</div></div>'
    )


def render_widget(kind, s):
    if kind == "sources":
        return (
            '<div class="row" data-hay="custom search sources url site rss"><div class="row-main"><div class="row-title">Custom sources</div>'
            '<div class="row-desc">Sites or RSS feeds searched alongside built-in indexes. Use <span class="inline-code">{query}</span> or <span class="inline-code">{q}</span> for search terms.</div></div></div>'
            '<div class="rows" id="srcList" style="margin-top:10px"></div>'
            '<div class="cluster" style="margin-top:12px;flex-wrap:wrap"><input class="input" id="srcName" placeholder="Name" aria-label="Source name" style="max-width:170px">'
            '<input class="input mono" id="srcUrl" placeholder="https://site/search?q={query}" aria-label="Source URL" style="flex:1;min-width:200px">'
            '<button class="btn eq" id="srcAdd" type="button">' + icon("plus", 16) + '<span>Add source</span></button></div>'
        )
    if kind == "sound":
        cur_name = E(str(s.get("notify_custom_sound_name") or ""))
        cur_b64 = E(str(s.get("notify_custom_sound_b64") or ""))
        return (
            f'<input type="hidden" data-key="notify_custom_sound_name" data-kind="text" id="soundNameVal" value="{cur_name}">'
            f'<input type="hidden" data-key="notify_custom_sound_b64" data-kind="text" id="soundB64Val" value="{cur_b64}">'
            f'<input type="file" id="soundFile" accept="audio/*" class="hidden">'
            f'<div class="row" data-hay="custom notification sound audio test chime">'
            f'<div class="row-main"><div class="row-title">Custom notification sound</div>'
            f'<div class="row-desc" id="soundStatus">{("Using " + cur_name) if cur_name else "Default chime (upload MP3, WAV, or OGG)"}</div></div>'
            f'<div class="row-ctl">'
            f'<button class="btn eq" type="button" id="btnAddSound">{icon("music", 16)}<span>Add custom sound</span></button>'
            f'<button class="btn eq" type="button" id="btnTestSound">{icon("volume-2", 16)}<span>Test sound</span></button>'
            f'<button class="btn sm ghost{" hidden" if not cur_name else ""}" type="button" id="btnClearSound" aria-label="Reset sound">{icon("x", 14)}</button>'
            f'</div></div>'
        )
    if kind == "shortcuts":
        return (
            '<div class="rows" id="scList"></div>'
            '<div class="cluster" style="margin-top:14px;justify-content:flex-end">'
            f'<button class="btn eq" type="button" id="scReset">{icon("rotate-ccw", 16)}<span>Reset shortcuts</span></button>'
            '</div>'
        )
    if kind == "drive":
        return (
            f'<div class="row" data-hay="google drive colab mount status cloud"><div class="row-main"><div class="row-title">Status</div><div class="row-desc" id="driveState">Checking…</div></div>'
            f'<div class="row-ctl"><span class="tile sm" id="driveIcon">{icon("google-drive", 18)}</span>'
            f'<button class="btn eq hidden" id="driveMount" type="button">{icon("google-drive", 16)}<span>Mount Drive</span></button>'
            f'<button class="btn eq hidden" id="driveSync" type="button">{icon("cloud-sync", 16)}<span>Sync all now</span></button></div></div>'
        )
    if kind == "categories":
        return (
            '<div class="row" data-hay="categories names tags"><div class="row-main"><div class="row-title">Categories</div><div class="row-desc">Organize transfers into subfolders. “Default” always exists.</div></div></div>'
            '<div class="chips" id="catChips" style="margin:6px 0 10px"></div>'
            f'<div class="cluster" style="flex-wrap:wrap"><input class="input" id="catNew" placeholder="New category" aria-label="New category" style="max-width:240px"><button class="btn eq" id="catAdd" type="button">{icon("plus", 16)}<span>Add category</span></button></div>'
            '<div class="row adv-only" style="margin-top:20px;border-top:1px solid var(--border-subtle);padding-top:16px" data-hay="auto category rules file extensions"><div class="row-main"><div class="row-title">Automatic rules</div><div class="row-desc">Move transfers into a category based on file extensions.</div></div></div>'
            f'<div class="stack adv-only" id="ruleList" style="gap:8px;margin-top:8px"></div><div class="adv-only" style="margin-top:10px"><button class="btn sm eq" id="ruleAdd" type="button">{icon("plus", 14)}<span>Add rule</span></button></div>'
        )
    if kind == "rss":
        return (
            '<div class="rows" id="rssList" style="margin-top:12px"></div>'
            '<div class="stack" style="gap:8px;margin-top:12px"><div class="cluster" style="flex-wrap:wrap"><input class="input" id="rssName" placeholder="Feed name" aria-label="Feed name" style="max-width:190px"><input class="input mono" id="rssUrl" placeholder="https://example.com/feed.xml" aria-label="Feed URL" style="flex:1;min-width:200px"></div>'
            '<div class="cluster" style="flex-wrap:wrap"><input class="input mono" id="rssPat" placeholder="Match pattern, e.g. 1080p.*x265" aria-label="Match pattern" style="flex:1;min-width:180px"><select id="rssCat" aria-label="Category" data-w="150px"></select>'
            f'<button class="btn eq" id="rssAdd" type="button">{icon("plus", 16)}<span>Add feed</span></button><button class="btn eq" id="rssPoll" type="button">{icon("refresh-cw", 16)}<span>Check now</span></button></div></div>'
        )
    if kind == "access":
        return (
            f'<div class="row" data-hay="api token extension pairing rotate access" style="margin-top:4px;border-top:1px solid var(--border-subtle);padding-top:14px"><div class="row-main"><div class="row-title">Access token</div><div class="row-desc">Used automatically by the browser extension on localhost, or copy manually.</div></div>'
            f'<div class="row-ctl fill"><div class="cluster" style="flex-wrap:nowrap;width:100%"><input class="input mono" id="tokVal" type="password" readonly value="" aria-label="Access token"><button class="btn icon" id="tokEye" type="button" aria-label="Show token">{icon("eye", 16)}</button><button class="btn icon" id="tokCopy" type="button" aria-label="Copy token">{icon("copy", 16)}</button><button class="btn eq" id="tokRot" type="button">{icon("key-round", 16)}<span>Rotate token</span></button></div></div></div>'
            f'<div class="row" data-hay="rsa signing key rotate security log audit"><div class="row-main"><div class="row-title">Signing key and log</div><div class="row-desc">Regenerate RSA signing key or view recent security events.</div></div>'
            f'<div class="row-ctl"><button class="btn eq" id="rsaRot" type="button">{icon("fingerprint", 16)}<span>New signing key</span></button><button class="btn eq" id="secLog" type="button">{icon("file-text", 16)}<span>Security log</span></button></div></div>'
        )
    return ""
