# kyoko/ui_settings_schema.py — Standardized Claude-style Settings schema, 5-template row renderer,
# inline Local Hub endpoint/session table, remade keyboard SVG, and search index builder.

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon, theme_preview_svg

E = html_lib.escape

KEYBOARD_SVG = (
    '<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false">'
    '<rect x="2" y="5" width="20" height="14" rx="2.5"/>'
    '<path d="M6 9h.01M10 9h.01M14 9h.01M18 9h.01"/>'
    '<path d="M6 12.5h.01M10 12.5h.01M14 12.5h.01M18 12.5h.01"/>'
    '<path d="M8 16h8"/></svg>'
)

COLAB_UNSUPPORTED = frozenset({
    "lan_enabled", "lan_allowed_ips", "lan_port", "bt_port",
    "enable_lpd", "enable_dht6", "net_interface", "notify_browser_desktop",
})

SECTIONS = [
    {"id": "general", "group": 1, "icon": "sliders-horizontal", "title": "General",
     "sub": "Time format, search defaults, categories, and cloud sync.", "adv": False, "rows": [
        ("time_format", "select", "Time format", "Used for timestamps across the workspace.", {"options": [("12h", "12-hour"), ("24h", "24-hour")]}),
        ("search_source_default", "select", "Default search index", "Pre-selected in Search torrents and the browser extension.", {"options": [("all", "All Indexes"), ("archive", "Internet Archive"), ("apibay", "APIBay"), ("yts", "YTS Movies")]}),
        ("min_seeders_default", "select", "Minimum seeders", "Default seeder threshold for search results.", {"options": [("0", "Any"), ("1", "1+"), ("5", "5+"), ("20", "20+"), ("50", "50+")], "int": True}),
        ("auto_drive", "switch", "Copy finished files to Drive", "Automatically copy completed downloads in Google Colab.", {}),
        ("rss_poll_minutes", "num", "RSS check interval (minutes)", "How often to poll RSS feeds.", {"min": 1, "max": 1440, "adv": True}),
     ], "widgets": ["sources", "categories", "drive", "rss"]},
    {"id": "appearance", "group": 1, "icon": "sun", "title": "Appearance",
     "sub": "Theme preference and transfer list density.", "adv": False, "rows": [
        ("theme", "theme", "Theme", "Choose Light, Dark, or follow your system.", {}),
        ("card_detail_level", "select", "Transfer row detail", "Minimal hides extra metrics; detailed shows paths.", {"options": [("minimal", "Minimal"), ("balanced", "Balanced"), ("detailed", "Detailed")]}),
        ("show_saved_path_on_cards", "switch", "Show folder path on rows", "Display where each transfer is saved.", {}),
     ], "widgets": []},
    {"id": "downloads", "group": 1, "icon": "download", "title": "Downloads",
     "sub": "Default transfer behavior, download folder, concurrency, and speed limits.", "adv": False, "rows": [
        ("download_dir", "path", "Download folder", "Finished and active files are stored here.", {}),
        ("sequential", "switch", "Sequential download by default", "Fetch pieces in order so media can play early.", {}),
        ("start_paused", "switch", "Start new transfers paused", "Queue newly added transfers without starting them.", {}),
        ("max_parallel", "num", "Max concurrent downloads", "How many transfers run at once (1–16).", {"min": 1, "max": 16}),
        ("dl_limit", "mono", "Download speed limit", "0 means unlimited. Examples: 512K, 2M, 10M.", {"ph": "0"}),
        ("ul_limit", "mono", "Upload speed limit", "0 means unlimited. Examples: 512K, 2M.", {"ph": "0"}),
        ("show_save_to_device_btn", "select", "Save to device button", "Auto shows it once files exist.", {"options": [("auto", "Auto"), ("always", "Always"), ("never", "Never")]}),
        ("save_device_zip_mode", "select", "ZIP behavior", "Single files stream directly unless set to Always ZIP.", {"options": [("multi_only", "ZIP multi-file only"), ("always_zip", "Always ZIP"), ("never_zip", "Never ZIP")]}),
        ("alt_speed_enabled", "switch", "Use alternative speed limits", "Switch to secondary download and upload caps.", {}),
        ("alt_dl_limit", "mono", "Alternative download limit", "Examples: 512K, 2M.", {"ph": "2M"}),
        ("alt_ul_limit", "mono", "Alternative upload limit", "Examples: 128K, 512K.", {"ph": "512K"}),
        ("alt_schedule_enabled", "switch", "Schedule alternative limits", "Apply secondary limits inside the window below.", {"adv": True}),
        ("alt_schedule_start", "time", "Schedule starts", "Local time.", {"adv": True}),
        ("alt_schedule_end", "time", "Schedule ends", "Local time. Can cross midnight.", {"adv": True}),
        ("first_last_piece", "switch", "Prioritize first and last pieces", "Helps media players read headers sooner.", {"adv": True}),
        ("seed_ratio", "num", "Stop seeding at ratio", "0 keeps seeding until stopped.", {"min": 0, "max": 100, "step": "0.1", "adv": True}),
        ("seed_time", "num", "Stop seeding after (minutes)", "0 keeps seeding until stopped.", {"min": 0, "max": 525600, "adv": True}),
        ("zip_compression_level", "select", "ZIP compression", "Store is fastest; max makes smallest archives.", {"options": [("store", "Store (fastest)"), ("fast", "Fast"), ("balanced", "Balanced"), ("max", "Maximum")], "adv": True}),
        ("auto_cleanup_temp_zips", "switch", "Delete temporary ZIPs", "Frees disk space after browser download finishes.", {"adv": True}),
     ], "widgets": []},
    {"id": "engine", "group": 1, "icon": "cpu", "title": "Engine",
     "sub": "BitTorrent and WebRTC routing, local hub status, and aria2 tuning.", "adv": False, "rows": [
        ("torrent_engine_mode", "select", "Engine mode", "Auto uses Normal BitTorrent online and falls back to WebRTC offline.", {
            "options": [("auto", "Auto"), ("normal", "Normal (aria2c)"), ("webtorrent", "WebRTC"), ("both", "Both")]
        }),
        ("webtorrent_enabled", "switch", "Prefer WebRTC / Browser Hub", "Enable WebTorrent peer support in the browser.", {"id": "addWebRtc"}),
        ("file_allocation", "select", "File allocation", "How disk space is reserved.", {"options": [("none", "None"), ("prealloc", "Preallocate"), ("trunc", "Truncate"), ("falloc", "fallocate")], "restart": True, "adv": True}),
        ("max_connections_per_server", "num", "Connections per server", "1–16.", {"min": 1, "max": 16, "restart": True, "adv": True}),
        ("split_count", "num", "Split count", "Segments per download (1–64).", {"min": 1, "max": 64, "restart": True, "adv": True}),
        ("min_split_size", "mono", "Minimum split size", "Example: 1M, 4M.", {"ph": "1M", "restart": True, "adv": True}),
        ("bt_max_open_files", "num", "Max open files", "16–2048.", {"min": 16, "max": 2048, "restart": True, "adv": True}),
        ("bt_request_peer_speed_limit", "mono", "Peer speed threshold", "Request more peers below this speed.", {"ph": "200K", "restart": True, "adv": True}),
        ("max_tries", "num", "Retries", "0 retries forever.", {"min": 0, "max": 30, "restart": True, "adv": True}),
        ("piece_retry_wait", "num", "Seconds between retries", "", {"min": 0, "max": 60, "restart": True, "adv": True}),
        ("connect_timeout", "num", "Connect timeout (seconds)", "", {"min": 3, "max": 120, "restart": True, "adv": True}),
        ("tracker_timeout", "num", "Tracker timeout (seconds)", "", {"min": 3, "max": 120, "restart": True, "adv": True}),
        ("user_agent", "mono", "User agent", "Sent to HTTP sources.", {"ph": "KYOKO/2.0", "restart": True, "adv": True}),
        ("optimize_concurrent_downloads", "switch", "Optimize concurrent downloads", "Balance bandwidth across transfers.", {"restart": True, "adv": True}),
        ("save_metadata", "switch", "Keep .torrent metadata", "Saves .torrent files for magnet downloads.", {"restart": True, "adv": True}),
        ("check_integrity", "switch", "Verify pieces on resume", "Slower start, safer resume.", {"restart": True, "adv": True}),
        ("allow_overwrite", "switch", "Allow overwriting files", "Existing files with the same name will be overwritten.", {"restart": True, "adv": True}),
        ("reuse_uri", "switch", "Reuse URIs", "", {"restart": True, "adv": True}),
     ], "widgets": ["hub_table"]},
    {"id": "network", "group": 2, "icon": "network", "title": "Network",
     "sub": "Peer discovery, incoming ports, encryption, and proxy routing.", "adv": False, "rows": [
        ("bt_port", "num", "BitTorrent port", "Incoming peer connections (1024–65535).", {"min": 1024, "max": 65535, "restart": True}),
        ("max_peers", "num", "Max peers per transfer", "10–500.", {"min": 10, "max": 500}),
        ("enable_dht", "switch", "DHT", "Find peers without a tracker.", {"restart": True}),
        ("enable_pex", "switch", "Peer exchange (PEX)", "Learn about peers from other peers.", {"restart": True}),
        ("require_crypto", "switch", "Require encrypted connections", "Refuse unencrypted peer connections.", {"restart": True}),
        ("enable_dht6", "switch", "DHT over IPv6", "Requires DHT enabled.", {"restart": True, "adv": True}),
        ("enable_lpd", "switch", "Local peer discovery", "Find peers on your local network.", {"restart": True, "adv": True}),
        ("proxy_url", "mono", "Proxy URL", "Example: socks5://127.0.0.1:9050.", {"ph": "none", "adv": True}),
        ("net_interface", "mono", "Network interface", "Bind to eth0, wg0, etc. Blank for auto.", {"ph": "automatic", "restart": True, "adv": True}),
        ("disk_cache_mb", "num", "Disk cache (MB)", "16–256.", {"min": 16, "max": 256, "restart": True, "adv": True}),
     ], "widgets": []},
    {"id": "notifications", "group": 2, "icon": "bell", "title": "Notifications",
     "sub": "Alerts and audio cues when transfers finish or fail.", "adv": False, "rows": [
        ("notify_on_complete", "switch", "When a download completes", "", {}),
        ("notify_on_error", "switch", "When a transfer fails", "", {}),
        ("notify_toasts", "switch", "In-page messages", "Quiet status toasts in the corner of the workspace.", {}),
        ("notify_browser_desktop", "switch", "Desktop notifications", "Prompts for browser permission when enabled.", {}),
        ("notify_sound", "switch", "Notification sound", "Play a chime or custom audio file on completion.", {}),
     ], "widgets": ["sound"]},
    {"id": "shortcuts", "group": 2, "icon": "keyboard", "title": "Shortcuts",
     "sub": "Keyboard navigation and customizable bindings.", "adv": False, "rows": [], "widgets": ["shortcuts"]},
    {"id": "security", "group": 2, "icon": "shield-check", "title": "Privacy & Security",
     "sub": "RPC authentication, local network access, cookie storage, and backups.", "adv": False, "rows": [
        ("lan_enabled", "switch", "Allow LAN access", "Off binds Kyoko to 127.0.0.1 only. Restart required.", {"restart": True}),
        ("lan_allowed_ips", "mono", "Allowed LAN addresses", "Comma-separated IPs or CIDRs, e.g. 192.168.1.0/24.", {"ph": "192.168.1.0/24", "restart": True, "adv": True}),
        ("lan_port", "num", "Web UI port", "Used after a restart (1024–65535).", {"min": 1024, "max": 65535, "restart": True, "adv": True}),
        ("ephemeral_mode", "switch", "Don't save search history", "Keep searches in memory for this session only.", {}),
        ("dedupe_downloads", "switch", "Skip duplicate transfers", "Ignore magnets already present in the queue.", {}),
        ("malware_magic_scan", "switch", "Check file headers during scans", "Detect executables disguised by extension.", {}),
        ("strict_origin_guard", "switch", "Strict origin check", "Reject requests from unknown web origins.", {"adv": True}),
        ("csp_strict", "switch", "Strict content security policy", "Block scripts and requests from other sites.", {"adv": True}),
        ("rsa_sign_responses", "switch", "Sign API responses", "Attach an RSA signature header to JSON responses.", {"adv": True}),
        ("security_audit_enabled", "switch", "Write security log", "Record blocked requests and token rotations.", {"adv": True}),
        ("search_rate_limit", "num", "Search requests / minute", "0 disables the limit.", {"min": 0, "max": 100000, "adv": True}),
        ("api_rate_limit", "num", "API requests / minute", "0 disables the limit.", {"min": 0, "max": 1000000, "adv": True}),
        ("blocked_extensions", "mono", "Flagged extensions", "Comma-separated extensions flagged in scans.", {"ph": ".exe,.bat", "adv": True}),
        ("privacy_mask_ip", "switch", "Route traffic through SOCKS5 proxy", "Hides your IP from peers.", {"adv": True}),
        ("tor_socks5_proxy", "mono", "SOCKS5 proxy", "Example: socks5://127.0.0.1:9050.", {"ph": "socks5://127.0.0.1:9050", "adv": True}),
        ("privacy_kill_switch", "switch", "Kill switch", "Block transfers unless proxy is reachable.", {"adv": True}),
     ], "widgets": ["access", "data"]},
]

SHORTCUT_REF_GROUPS = [
    ("Navigation", [("Ctrl K", "Open Command Palette"), ("[", "Toggle sidebar"), ("G H", "Go to Home"), ("G U", "Go to Upload")]),
    ("Transfers", [("N", "Focus New Transfer bar"), ("Space", "Pause or resume selected transfer"), ("Esc", "Close modal, drawer, or popover")]),
    ("Search", [("/", "Open Search Torrents"), ("Ctrl F", "Filter current list")]),
]


def section_icon(name, size=16):
    if name == "keyboard":
        return KEYBOARD_SVG
    return icon(name, size)


def render_row(key, kind, title, desc, ex, val):
    adv = " adv-only" if ex.get("adv") else ""
    colab_off = bool(IN_COLAB and key in COLAB_UNSUPPORTED)
    dis = " disabled" if colab_off else ""
    row_cls = f"row{adv}{' colab-disabled' if colab_off else ''}"
    id_attr = f' id="{E(ex["id"])}"' if ex.get("id") else ""
    data = f'data-key="{key}" data-kind="{kind}"' + (' data-int="1"' if ex.get("int") else "")
    restart = ' data-restart="1"' if ex.get("restart") else ""

    if kind == "switch":
        ctl = (
            f'<label class="sw"><input type="checkbox"{id_attr} role="switch" {data}{restart}{dis} '
            f'aria-label="{E(title)}"{" checked" if (val and not colab_off) else ""}><i></i></label>'
        )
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
        ctl = f'<select {data}{restart}{dis} aria-label="{E(title)}" data-w="180px">{opts}</select>'
    elif kind == "num":
        step = f' step="{ex["step"]}"' if ex.get("step") else ""
        ctl = (
            f'<input class="input mono set-ctl-in" type="number" {data}{restart}{dis} '
            f'min="{ex.get("min", 0)}" max="{ex.get("max", 999999)}"{step} '
            f'value="{E(str(val if val is not None else ""))}" aria-label="{E(title)}">'
        )
    elif kind == "time":
        ctl = f'<input class="input mono set-ctl-in" type="time" {data}{restart}{dis} value="{E(str(val or ""))}" aria-label="{E(title)}">'
    elif kind == "path":
        ctl = (
            f'<div class="cluster" style="flex-wrap:nowrap;width:100%">'
            f'<input class="input mono" type="text" {data} value="{E(str(val or ""))}" aria-label="{E(title)}" autocomplete="off">'
            f'<button class="btn sm ghost" type="button" id="pickDir">{icon("folder-open", 14)}<span>Browse</span></button></div>'
        )
    else:
        ctl = (
            f'<input class="input mono set-ctl-in" type="text" {data}{restart}{dis} '
            f'value="{E(str(val if val is not None else ""))}" placeholder="{E(ex.get("ph", ""))}" '
            f'aria-label="{E(title)}" autocomplete="off">'
        )

    fill = " fill" if kind == "path" else ""
    rest = ' <span class="badge warn" title="Applies after restarting Kyoko">restart</span>' if ex.get("restart") and not colab_off else ""
    colab_badge = ' <span class="badge" title="Disabled in Google Colab runtime">Colab</span>' if colab_off else ""
    extra_badge = ' <span class="badge" id="notifPermBadge"></span>' if (key == "notify_browser_desktop" and not colab_off) else ""
    return (
        f'<div class="{row_cls}" data-setting-row="{E(key)}"><div class="row-main">'
        f'<div class="row-title">{E(title)}{rest}{colab_badge}{extra_badge}</div>'
        + (f'<div class="row-desc">{E(desc)}</div>' if desc else "")
        + f'<div class="set-err" data-err-for="{E(key)}"></div>'
        + f'</div><div class="row-ctl{fill}">{ctl}</div></div>'
    )


def render_widget(kind, s, port=6888):
    if kind == "hub_table":
        mode_lbl = str(s.get("torrent_engine_mode") or "auto").title()
        bind = "0.0.0.0 (LAN)" if s.get("lan_enabled") else "127.0.0.1 (Loopback)"
        return (
            '<div class="set-subhead" data-setting-row="hub_status"><h3>Local Hub &amp; active sessions</h3>'
            '<button type="button" class="btn sm ghost" id="btnRefreshHub">Refresh</button></div>'
            '<div class="set-table-wrap"><table class="set-table" aria-label="Local Hub endpoints">'
            '<thead><tr><th>Endpoint</th><th>Mode</th><th>Status</th><th>Port</th></tr></thead>'
            f'<tbody id="hubTableBody">'
            f'<tr><td class="mono">{E(bind)}</td><td>{E(mode_lbl)}</td>'
            f'<td><span class="pill-cur">Current</span></td><td class="mono">{int(port or 6888)}</td></tr>'
            f'<tr><td class="mono">aria2c JSON-RPC</td><td>BitTorrent</td>'
            f'<td id="hubRpcState"><span class="text-muted">Checking…</span></td><td class="mono">{int(s.get("bt_port") or 6881)}</td></tr>'
            '</tbody></table></div>'
        )
    if kind == "sound":
        cur_name = E(str(s.get("notify_custom_sound_name") or ""))
        cur_b64 = E(str(s.get("notify_custom_sound_b64") or ""))
        return (
            f'<input type="hidden" data-key="notify_custom_sound_name" data-kind="text" id="soundNameVal" value="{cur_name}">'
            f'<input type="hidden" data-key="notify_custom_sound_b64" data-kind="text" id="soundB64Val" value="{cur_b64}">'
            f'<input type="file" id="soundFile" accept="audio/*" class="hidden">'
            f'<div class="row" data-setting-row="custom_sound"><div class="row-main"><div class="row-title">Custom notification sound</div>'
            f'<div class="row-desc" id="soundStatus">{("Using " + cur_name) if cur_name else "Default chime (MP3, WAV, or OGG)"}</div></div>'
            f'<div class="row-ctl">'
            f'<button class="btn sm" type="button" id="btnAddSound">{icon("music", 14)}<span>Add sound</span></button>'
            f'<button class="btn sm" type="button" id="btnTestSound">{icon("volume-2", 14)}<span>Test</span></button>'
            f'<button class="btn sm ghost{" hidden" if not cur_name else ""}" type="button" id="btnClearSound" aria-label="Reset sound">{icon("x", 14)}</button>'
            f'</div></div>'
        )
    if kind == "shortcuts":
        ref_html = ""
        for grp, pairs in SHORTCUT_REF_GROUPS:
            rows = "".join(
                f'<tr><td>{E(desc)}</td><td class="sc-ref-k"><kbd>{E(keys)}</kbd></td></tr>'
                for keys, desc in pairs
            )
            ref_html += f'<div class="sc-grp-title">{E(grp)}</div><table class="set-table"><tbody>{rows}</tbody></table>'
        return (
            f'<div class="set-table-wrap" data-setting-row="shortcuts_ref">{ref_html}</div>'
            '<div class="set-subhead" style="margin-top:26px"><h3>Custom bindings</h3>'
            f'<button class="btn sm ghost" type="button" id="scReset">{icon("rotate-ccw", 14)}<span>Reset defaults</span></button></div>'
            '<div class="rows" id="scList"></div>'
        )
    if kind == "access":
        return (
            '<div class="row" data-setting-row="rpc_token"><div class="row-main"><div class="row-title">RPC Auth Token</div>'
            '<div class="row-desc">Used by the browser extension on localhost. Keep this private.</div></div>'
            '<div class="row-ctl"><div class="cluster" style="flex-wrap:nowrap">'
            '<input class="input mono set-ctl-in" id="tokVal" type="password" readonly value="" aria-label="RPC Auth Token">'
            f'<button class="icon-btn sm" id="tokEye" type="button" aria-label="Show token">{icon("eye", 15)}</button>'
            f'<button class="icon-btn sm" id="tokCopy" type="button" aria-label="Copy token">{icon("copy", 15)}</button>'
            f'<button class="btn sm ghost" id="tokRot" type="button">Rotate</button></div></div></div>'
            '<div class="row" data-setting-row="cookie_prefs"><div class="row-main"><div class="row-title">Cookie preferences</div>'
            '<div class="row-desc">Manage local UI preference and search history storage.</div></div>'
            '<div class="row-ctl"><button class="btn sm" type="button" data-do="cookiePrefs">Manage preferences</button></div></div>'
            '<div class="row adv-only" data-setting-row="signing_key"><div class="row-main"><div class="row-title">Signing key &amp; audit log</div>'
            '<div class="row-desc">Rotate RSA response signing key or view recent security events.</div></div>'
            '<div class="row-ctl"><button class="btn sm ghost" id="rsaRot" type="button">New key</button>'
            '<button class="btn sm ghost" id="secLog" type="button">Security log</button></div></div>'
        )
    if kind == "data":
        items = [
            ("export_settings", "Export settings", "Save current configuration as JSON.", "Export", "exportSettings"),
            ("import_settings", "Import settings", "Load a previously exported JSON file.", "Import", "importSettings"),
            ("e2ee_backup", "Encrypted backup", "Export or restore a passphrase-protected vault.", "Export vault", "e2eeExport"),
            ("engine_log", "Engine log", "Inspect recent aria2c and daemon messages.", "View log", "viewLog"),
        ]
        html = '<div class="set-subhead" style="margin-top:26px"><h3>Data &amp; backups</h3></div>'
        for rid, t, d, lbl, fn in items:
            extra = ' <button class="btn sm ghost" type="button" data-do="e2eeImport">Restore</button>' if fn == "e2eeExport" else ""
            html += (
                f'<div class="row" data-setting-row="{rid}"><div class="row-main">'
                f'<div class="row-title">{t}</div><div class="row-desc">{d}</div></div>'
                f'<div class="row-ctl"><button class="btn sm" type="button" data-do="{fn}">{lbl}</button>{extra}</div></div>'
            )
        return html
    if kind == "sources":
        return (
            '<div class="set-subhead" style="margin-top:24px" data-setting-row="custom_sources"><h3>Custom search sources</h3></div>'
            '<div class="rows" id="srcList"></div>'
            '<div class="cluster" style="margin-top:10px;flex-wrap:wrap">'
            '<input class="input" id="srcName" placeholder="Name" aria-label="Source name" style="max-width:160px">'
            '<input class="input mono" id="srcUrl" placeholder="https://site/search?q={query}" aria-label="Source URL" style="flex:1;min-width:180px">'
            f'<button class="btn sm" id="srcAdd" type="button">{icon("plus", 14)}<span>Add</span></button></div>'
        )
    if kind == "categories":
        return (
            '<div class="set-subhead" style="margin-top:24px" data-setting-row="categories"><h3>Categories</h3></div>'
            '<div class="chips" id="catChips" style="margin:6px 0 10px"></div>'
            '<div class="cluster" style="flex-wrap:wrap">'
            '<input class="input" id="catNew" placeholder="New category" aria-label="New category" style="max-width:200px">'
            f'<button class="btn sm" id="catAdd" type="button">{icon("plus", 14)}<span>Add</span></button></div>'
            '<div class="adv-only" style="margin-top:18px"><div class="set-subhead"><h3>Automatic extension rules</h3>'
            f'<button class="btn sm ghost" id="ruleAdd" type="button">{icon("plus", 14)}<span>Add rule</span></button></div>'
            '<div class="stack" id="ruleList" style="gap:8px;margin-top:8px"></div></div>'
        )
    if kind == "drive":
        return (
            '<div class="row" data-setting-row="drive_status" style="margin-top:14px"><div class="row-main">'
            '<div class="row-title">Google Drive status</div><div class="row-desc" id="driveState">Checking…</div></div>'
            '<div class="row-ctl"><button class="btn sm hidden" id="driveMount" type="button">Mount Drive</button>'
            '<button class="btn sm hidden" id="driveSync" type="button">Sync now</button></div></div>'
        )
    if kind == "rss":
        return (
            '<div class="adv-only" style="margin-top:24px" data-setting-row="rss_feeds"><div class="set-subhead"><h3>RSS feeds</h3>'
            '<button class="btn sm ghost" id="rssPoll" type="button">Check now</button></div>'
            '<div class="rows" id="rssList"></div>'
            '<div class="cluster" style="margin-top:10px;flex-wrap:wrap">'
            '<input class="input" id="rssName" placeholder="Feed name" aria-label="Feed name" style="max-width:150px">'
            '<input class="input mono" id="rssUrl" placeholder="https://example.com/feed.xml" aria-label="Feed URL" style="flex:1;min-width:180px">'
            '<input class="input mono" id="rssPat" placeholder="Pattern" aria-label="Match pattern" style="max-width:140px">'
            '<select id="rssCat" class="sm" aria-label="Category" data-w="120px"></select>'
            f'<button class="btn sm" id="rssAdd" type="button">{icon("plus", 14)}<span>Add</span></button></div></div>'
        )
    return ""


def build_search_index():
    idx = []
    for sec in SECTIONS:
        ico_html = section_icon(sec["icon"], 15)
        for key, _kind, title, desc, ex in sec["rows"]:
            idx.append({
                "cat": sec["id"], "catLabel": sec["title"], "ico": ico_html,
                "field": key, "label": title, "desc": desc,
                "adv": bool(sec.get("adv") or ex.get("adv")),
            })
    extras = [
        ("engine", "Engine", section_icon("cpu", 15), "hub_status", "Local Hub & active sessions", "Endpoint port status", False),
        ("notifications", "Notifications", section_icon("bell", 15), "custom_sound", "Custom notification sound", "Audio chime upload test", False),
        ("shortcuts", "Shortcuts", KEYBOARD_SVG, "shortcuts_ref", "Keyboard shortcuts", "Keybindings hotkeys", False),
        ("security", "Privacy & Security", section_icon("shield-check", 15), "rpc_token", "RPC Auth Token", "Copy rotate extension token", False),
        ("security", "Privacy & Security", section_icon("shield-check", 15), "cookie_prefs", "Cookie preferences", "Local storage privacy", False),
        ("danger", "Danger Zone", section_icon("triangle-alert", 15), "reset_settings", "Reset settings", "Restore defaults", False),
        ("danger", "Danger Zone", section_icon("triangle-alert", 15), "delete_all", "Delete all Kyoko data", "Erase history uploads", False),
        ("danger", "Danger Zone", section_icon("triangle-alert", 15), "panic_wipe", "Panic wipe", "Erase logs keys traces", False),
    ]
    for cat, cl, ico, fld, lbl, desc, adv in extras:
        idx.append({"cat": cat, "catLabel": cl, "ico": ico, "field": fld, "label": lbl, "desc": desc, "adv": adv})
    return idx
