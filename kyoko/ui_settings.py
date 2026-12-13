# kyoko/ui_settings.py — Settings page. Every control below maps to a setting the engine, server or UI
# actually reads; nothing decorative. Standard/Advanced is one dynamic toggle; changes save from a sticky bar.

import html as html_lib

from kyoko.config import CONFIG, IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

E = html_lib.escape

# (key, kind, title, description, extras)  kind: switch | num | text | mono | select | time
SECTIONS = [
    {"id": "general", "icon": "folder", "title": "General", "sub": "Where files go and how the interface looks.", "adv": False, "rows": [
        ("download_dir", "path", "Download folder", "Finished and in-progress files are stored here.", {}),
        ("theme", "select", "Theme", "System follows your operating system.", {"options": [("light", "Light"), ("dark", "Dark"), ("system", "System")]}),
        ("time_format", "select", "Time format", "Used for dates in history and uploads.", {"options": [("12h", "12-hour"), ("24h", "24-hour")]}),
    ]},
    {"id": "transfers", "icon": "zap", "title": "Transfers", "sub": "How new downloads behave by default.", "adv": False, "rows": [
        ("max_parallel", "num", "Parallel downloads", "How many transfers run at once (1–16).", {"min": 1, "max": 16}),
        ("dl_limit", "mono", "Download speed limit", "0 means unlimited. Examples: 512K, 2M, 10M.", {"ph": "0"}),
        ("ul_limit", "mono", "Upload speed limit", "0 means unlimited. Examples: 512K, 2M.", {"ph": "0"}),
        ("sequential", "switch", "Sequential download", "Fetch pieces in order so media can start playing early.", {}),
        ("start_paused", "switch", "Start paused", "New transfers wait until you resume them.", {}),
        ("first_last_piece", "switch", "Prioritize first and last pieces", "Helps video players read the file index sooner.", {"adv": True}),
        ("seed_ratio", "num", "Stop seeding at ratio", "0 keeps seeding until you stop it.", {"min": 0, "max": 100, "step": "0.1", "adv": True}),
        ("seed_time", "num", "Stop seeding after (minutes)", "0 keeps seeding until you stop it.", {"min": 0, "max": 525600, "adv": True}),
    ]},
    {"id": "speed", "icon": "gauge", "title": "Alternative speed", "sub": "A second set of limits you can switch to at any time or on a schedule.", "adv": False, "rows": [
        ("alt_speed_enabled", "switch", "Use alternative limits now", "Also available from the gauge button on the dashboard.", {}),
        ("alt_dl_limit", "mono", "Alternative download limit", "Examples: 512K, 2M.", {"ph": "2M"}),
        ("alt_ul_limit", "mono", "Alternative upload limit", "Examples: 128K, 512K.", {"ph": "512K"}),
        ("alt_schedule_enabled", "switch", "Switch automatically on a schedule", "Alternative limits apply only inside the window below.", {}),
        ("alt_schedule_start", "time", "Window starts", "Local time.", {}),
        ("alt_schedule_end", "time", "Window ends", "Local time. A window can cross midnight.", {}),
    ]},
    {"id": "display", "icon": "layers", "title": "Display and saving", "sub": "Transfer cards and how files reach your browser.", "adv": False, "rows": [
        ("card_detail_level", "select", "Transfer card detail", "Minimal hides the stats line; detailed also shows the folder.", {"options": [("minimal", "Minimal"), ("balanced", "Balanced"), ("detailed", "Detailed")]}),
        ("show_saved_path_on_cards", "switch", "Show folder path on cards", "Display where each transfer is saved.", {}),
        ("show_save_to_device_btn", "select", "Save to device button", "Auto shows it once a transfer has files.", {"options": [("auto", "Auto"), ("always", "Always"), ("never", "Never")]}),
        ("save_device_zip_mode", "select", "ZIP behavior", "Single files stream directly unless you choose Always ZIP.", {"options": [("multi_only", "ZIP multi-file only"), ("always_zip", "Always ZIP"), ("never_zip", "Never ZIP")]}),
        ("zip_compression_level", "select", "ZIP compression", "Store is fastest; max makes the smallest archives.", {"options": [("store", "Store (no compression)"), ("fast", "Fast"), ("balanced", "Balanced"), ("max", "Maximum")], "adv": True}),
        ("auto_cleanup_temp_zips", "switch", "Delete temporary ZIPs after download", "Frees disk space once the archive is saved.", {"adv": True}),
    ]},
    {"id": "search", "icon": "search", "title": "Search", "sub": "Defaults for torrent search. Patterns like 1080p|720p always work.", "adv": False, "rows": [
        ("min_seeders_default", "select", "Minimum seeders", "Pre-selected in the search panel.", {"options": [("0", "Any"), ("1", "1+"), ("5", "5+"), ("20", "20+"), ("50", "50+")], "int": True}),
    ], "widget": "sources"},
    {"id": "notify", "icon": "bell", "title": "Notifications", "sub": "How Kyoko tells you a transfer finished or failed.", "adv": False, "rows": [
        ("notify_on_complete", "switch", "When a download completes", "", {}),
        ("notify_on_error", "switch", "When a transfer fails", "", {}),
        ("notify_toasts", "switch", "In-page messages", "Short messages at the bottom of the screen.", {}),
        ("notify_sound", "switch", "Play a chime", "A short two-note sound.", {}),
        ("notify_browser_desktop", "switch", "Desktop notifications", "Uses your browser's notification permission.", {}),
    ]},
    {"id": "cloud", "icon": "cloud-sync", "title": "Google Drive", "sub": "Copy finished downloads to Drive when running in Google Colab.", "adv": False, "rows": [
        ("auto_drive", "switch", "Copy finished files to Drive automatically", "Only works in Google Colab. Elsewhere this setting is stored but has no effect.", {}),
    ], "widget": "drive"},
    {"id": "categories", "icon": "tag", "title": "Categories and rules", "sub": "Organize transfers and sort them automatically by file type.", "adv": False, "rows": [], "widget": "categories"},
    {"id": "rss", "icon": "rss", "title": "RSS auto-download", "sub": "Queue items from a feed whose titles match a pattern.", "adv": True, "rows": [
        ("rss_poll_minutes", "num", "Check feeds every (minutes)", "", {"min": 1, "max": 1440}),
    ], "widget": "rss"},
    {"id": "network", "icon": "network", "title": "Network", "sub": "Peer discovery and connection limits. Changes here apply after restarting Kyoko.", "adv": True, "rows": [
        ("bt_port", "num", "BitTorrent port", "Incoming peer connections (1024–65535).", {"min": 1024, "max": 65535, "restart": True}),
        ("max_peers", "num", "Max peers per transfer", "10–500.", {"min": 10, "max": 500}),
        ("enable_dht", "switch", "DHT", "Find peers without a tracker.", {"restart": True}),
        ("enable_dht6", "switch", "DHT over IPv6", "Needs DHT on.", {"restart": True}),
        ("enable_pex", "switch", "Peer exchange", "Learn about peers from other peers.", {"restart": True}),
        ("enable_lpd", "switch", "Local peer discovery", "Find peers on your local network.", {"restart": True}),
        ("require_crypto", "switch", "Require encrypted connections", "Refuse peers that don't support encryption.", {"restart": True}),
        ("proxy_url", "mono", "Proxy", "For example socks5://127.0.0.1:9050. Leave empty for direct connections.", {"ph": "none"}),
        ("net_interface", "mono", "Network interface", "Bind to an interface such as eth0 or wg0. Leave empty for automatic.", {"ph": "automatic", "restart": True}),
        ("disk_cache_mb", "num", "Disk cache (MB)", "16–256.", {"min": 16, "max": 256, "restart": True}),
    ]},
    {"id": "engine", "icon": "cpu", "title": "Engine tuning", "sub": "Passed to aria2 when the engine starts. Restart Kyoko after changing these.", "adv": True, "rows": [
        ("file_allocation", "select", "File allocation", "How disk space is reserved.", {"options": [("none", "None"), ("prealloc", "Preallocate"), ("trunc", "Truncate"), ("falloc", "fallocate")], "restart": True}),
        ("max_connections_per_server", "num", "Connections per server", "1–16.", {"min": 1, "max": 16, "restart": True}),
        ("split_count", "num", "Split count", "Segments per download, 1–64.", {"min": 1, "max": 64, "restart": True}),
        ("min_split_size", "mono", "Minimum split size", "For example 1M, 4M.", {"ph": "1M", "restart": True}),
        ("bt_max_open_files", "num", "Max open files", "16–2048.", {"min": 16, "max": 2048, "restart": True}),
        ("bt_request_peer_speed_limit", "mono", "Peer speed threshold", "Ask for more peers below this speed.", {"ph": "200K", "restart": True}),
        ("max_tries", "num", "Retries", "0 means retry forever.", {"min": 0, "max": 30, "restart": True}),
        ("piece_retry_wait", "num", "Seconds between retries", "", {"min": 0, "max": 60, "restart": True}),
        ("connect_timeout", "num", "Connect timeout (seconds)", "", {"min": 3, "max": 120, "restart": True}),
        ("tracker_timeout", "num", "Tracker timeout (seconds)", "", {"min": 3, "max": 120, "restart": True}),
        ("user_agent", "mono", "User agent", "Sent to HTTP sources.", {"ph": "KYOKO/2.0", "restart": True}),
        ("optimize_concurrent_downloads", "switch", "Optimize concurrent downloads", "Let aria2 balance bandwidth across transfers.", {"restart": True}),
        ("save_metadata", "switch", "Keep .torrent metadata", "Saves the .torrent file for magnet downloads.", {"restart": True}),
        ("check_integrity", "switch", "Verify pieces on resume", "Slower start, safer resume.", {"restart": True}),
        ("allow_overwrite", "switch", "Allow overwriting files", "", {"restart": True}),
        ("reuse_uri", "switch", "Reuse URIs", "", {"restart": True}),
    ]},
    {"id": "security", "icon": "shield-check", "title": "Security and privacy", "sub": "Who can reach Kyoko and what it does with your data.", "adv": True, "rows": [
        ("lan_enabled", "switch", "Allow other devices on my network", "Off keeps Kyoko on 127.0.0.1. Restart required.", {"restart": True}),
        ("lan_allowed_ips", "mono", "Allowed addresses", "Comma-separated IPs or CIDR ranges, for example 192.168.1.0/24.", {"ph": "192.168.1.0/24", "restart": True}),
        ("lan_port", "num", "Network port", "Used after a restart (1024–65535).", {"min": 1024, "max": 65535, "restart": True}),
        ("strict_origin_guard", "switch", "Strict origin check", "Reject requests from unknown web origins.", {}),
        ("csp_strict", "switch", "Strict content security policy", "Blocks scripts and requests from other sites.", {}),
        ("rsa_sign_responses", "switch", "Sign API responses", "Adds an RSA signature header to JSON responses.", {}),
        ("security_audit_enabled", "switch", "Write a security log", "Records blocked requests and token changes.", {}),
        ("search_rate_limit", "num", "Search requests per minute", "0 disables the limit.", {"min": 0, "max": 100000}),
        ("api_rate_limit", "num", "API requests per minute", "0 disables the limit.", {"min": 0, "max": 1000000}),
        ("malware_magic_scan", "switch", "Check file headers during scans", "Detects executables disguised by their name.", {}),
        ("blocked_extensions", "mono", "Flagged extensions", "Comma-separated, shown as risky in scans.", {"ph": ".exe,.bat"}),
        ("dedupe_downloads", "switch", "Skip duplicate transfers", "Don't re-add something already in the queue.", {}),
        ("privacy_mask_ip", "switch", "Route traffic through the proxy below", "Hides your IP from peers. Needs a SOCKS5 proxy.", {}),
        ("tor_socks5_proxy", "mono", "SOCKS5 proxy", "For example socks5://127.0.0.1:9050.", {"ph": "socks5://127.0.0.1:9050"}),
        ("privacy_kill_switch", "switch", "Kill switch", "Block transfers unless the proxy is reachable.", {}),
        ("ephemeral_mode", "switch", "Don't save search history", "Searches stay in memory only.", {}),
    ], "widget": "access"},
]


def _row(key, kind, title, desc, ex, val):
    adv = " adv-only" if ex.get("adv") else ""
    data = f'data-key="{key}" data-kind="{kind}"' + (' data-int="1"' if ex.get("int") else "")
    restart = ' data-restart="1"' if ex.get("restart") else ""
    hay = E(f"{title} {desc} {key.replace('_', ' ')}".lower())
    if kind == "switch":
        ctl = f'<label class="sw"><input type="checkbox" {data}{restart} aria-label="{E(title)}"{" checked" if val else ""}><i></i></label>'
    elif kind == "select":
        opts = "".join(f'<option value="{E(str(v))}"{" selected" if str(val) == str(v) else ""}>{E(l)}</option>' for v, l in ex["options"])
        ctl = f'<select {data}{restart} aria-label="{E(title)}" data-w="200px">{opts}</select>'
    elif kind == "num":
        step = f' step="{ex["step"]}"' if ex.get("step") else ""
        ctl = f'<input class="input" type="number" {data}{restart} min="{ex.get("min", 0)}" max="{ex.get("max", 999999)}"{step} value="{E(str(val if val is not None else ""))}" aria-label="{E(title)}">'
    elif kind == "time":
        ctl = f'<input class="input" type="time" {data}{restart} value="{E(str(val or ""))}" aria-label="{E(title)}">'
    elif kind == "path":
        ctl = (f'<div class="cluster" style="flex-wrap:nowrap;width:100%"><input class="input mono" type="text" {data} value="{E(str(val or ""))}" aria-label="{E(title)}" autocomplete="off">'
               f'<button class="btn" type="button" id="pickDir">{icon("folder-open", 16)}<span>Browse</span></button></div>')
    else:
        ctl = f'<input class="input mono" type="text" {data}{restart} value="{E(str(val if val is not None else ""))}" placeholder="{E(ex.get("ph", ""))}" aria-label="{E(title)}" autocomplete="off">'
    fill = " fill" if kind in ("mono", "path") else ""
    rest = f' <span class="badge warn" title="Applies after restarting Kyoko">restart</span>' if ex.get("restart") else ""
    return (f'<div class="row{adv}" data-hay="{hay}"><div class="row-main"><div class="row-title">{E(title)}{rest}</div>'
            + (f'<div class="row-desc">{E(desc)}</div>' if desc else "") + f'</div><div class="row-ctl{fill}">{ctl}</div></div>')


def _widgets(kind):
    if kind == "sources":
        return ('<div class="row" data-hay="custom search sources url site rss"><div class="row-main"><div class="row-title">Custom sources</div>'
                '<div class="row-desc">Sites or RSS feeds searched together with the built-in indexes. Use <span class="inline-code">{query}</span> where the search words go.</div></div></div>'
                '<div class="rows" id="srcList" style="margin-top:10px"></div>'
                '<div class="cluster" style="margin-top:12px;flex-wrap:nowrap"><input class="input" id="srcName" placeholder="Name" aria-label="Source name" style="max-width:170px"><input class="input mono" id="srcUrl" placeholder="https://site/search?q={query}" aria-label="Source URL"><button class="btn" id="srcAdd" type="button">' + icon("plus", 16) + '<span>Add</span></button></div>')
    if kind == "drive":
        return (f'<div class="row" data-hay="google drive colab mount status cloud"><div class="row-main"><div class="row-title">Status</div><div class="row-desc" id="driveState">Checking…</div></div>'
                f'<div class="row-ctl"><span class="tile sm" id="driveIcon">{icon("cloud-off", 18)}</span><button class="btn hidden" id="driveMount" type="button">{icon("cloud-upload", 16)}<span>Mount Drive</span></button><button class="btn hidden" id="driveSync" type="button">{icon("cloud-sync", 16)}<span>Sync all now</span></button></div></div>')
    if kind == "categories":
        return ('<div class="row" data-hay="categories names tags"><div class="row-main"><div class="row-title">Categories</div><div class="row-desc">Shown when adding transfers. “Default” always exists.</div></div></div>'
                '<div class="chips" id="catChips" style="margin:6px 0 10px"></div>'
                f'<div class="cluster" style="flex-wrap:nowrap"><input class="input" id="catNew" placeholder="New category" aria-label="New category" style="max-width:240px"><button class="btn" id="catAdd" type="button">{icon("plus", 16)}<span>Add</span></button></div>'
                '<div class="row adv-only" style="margin-top:20px;border-top:1px solid var(--border-subtle);padding-top:16px" data-hay="auto category rules file extensions"><div class="row-main"><div class="row-title">Automatic rules</div><div class="row-desc">Move a transfer into a category when it contains these file extensions.</div></div></div>'
                f'<div class="stack adv-only" id="ruleList" style="gap:8px;margin-top:8px"></div><div class="adv-only" style="margin-top:10px"><button class="btn sm" id="ruleAdd" type="button">{icon("plus", 14)}<span>Add rule</span></button></div>')
    if kind == "rss":
        return ('<div class="rows" id="rssList" style="margin-top:12px"></div>'
                '<div class="stack" style="gap:8px;margin-top:12px"><div class="cluster" style="flex-wrap:nowrap"><input class="input" id="rssName" placeholder="Feed name" aria-label="Feed name" style="max-width:190px"><input class="input mono" id="rssUrl" placeholder="https://example.com/feed.xml" aria-label="Feed URL"></div>'
                '<div class="cluster" style="flex-wrap:nowrap"><input class="input mono" id="rssPat" placeholder="Match pattern, e.g. 1080p.*x265 (optional)" aria-label="Match pattern"><select id="rssCat" aria-label="Category" data-w="150px"></select>'
                f'<button class="btn" id="rssAdd" type="button">{icon("plus", 16)}<span>Add feed</span></button><button class="btn" id="rssPoll" type="button">{icon("refresh-cw", 16)}<span>Check now</span></button></div></div>')
    if kind == "access":
        return (f'<div class="row" data-hay="api token extension pairing rotate access" style="margin-top:4px;border-top:1px solid var(--border-subtle);padding-top:14px"><div class="row-main"><div class="row-title">Access token</div><div class="row-desc">Paste this into the browser extension to pair it. Rotating it signs out other tabs and the extension.</div></div>'
                f'<div class="row-ctl fill"><div class="cluster" style="flex-wrap:nowrap;width:100%"><input class="input mono" id="tokVal" type="password" readonly value="" aria-label="Access token"><button class="btn icon" id="tokEye" type="button" aria-label="Show token">{icon("eye", 16)}</button><button class="btn icon" id="tokCopy" type="button" aria-label="Copy token">{icon("copy", 16)}</button><button class="btn" id="tokRot" type="button">{icon("key-round", 16)}<span>Rotate</span></button></div></div></div>'
                f'<div class="row" data-hay="rsa signing key rotate security log audit"><div class="row-main"><div class="row-title">Signing key and log</div><div class="row-desc">Regenerate the RSA key used to sign responses, or read recent security events.</div></div>'
                f'<div class="row-ctl"><button class="btn" id="rsaRot" type="button">{icon("fingerprint", 16)}<span>New signing key</span></button><button class="btn" id="secLog" type="button">{icon("file-text", 16)}<span>Security log</span></button></div></div>')
    return ""


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    panels = []
    for sec in SECTIONS:
        rows = "".join(_row(k, kind, t, d, ex, s.get(k)) for k, kind, t, d, ex in sec["rows"])
        w = _widgets(sec.get("widget"))
        adv = " adv-only" if sec["adv"] else ""
        body = f'<div class="rows">{rows}</div>' if rows else ""
        panels.append(
            f'<section class="panel set-panel{adv}" id="sec-{sec["id"]}"><div class="panel-head"><div><h2 class="panel-title">{icon(sec["icon"], 20)}<span>{E(sec["title"])}</span></h2>'
            f'<p class="panel-sub">{E(sec["sub"])}</p></div></div>{body}{w}</section>')

    data_rows = [
        ("download", "Export settings", "Save your settings as a JSON file.", "Export", "exportSettings", False),
        ("upload", "Import settings", "Load a settings JSON file.", "Import", "importSettings", False),
        ("cloud-backup", "Encrypted backup", "Settings, history and uploads in one passphrase-protected file.", "Back up", "e2eeExport", False),
        ("cloud-download", "Restore encrypted backup", "Load a backup file and enter its passphrase.", "Restore", "e2eeImport", False),
        ("search-x", "Clear search history", "Forget the searches you typed.", "Clear", "clearSearches", False),
        ("scroll-text", "Engine log", "Recent engine messages.", "View log", "viewLog", False),
    ]
    data_html = "".join(
        f'<div class="row" data-hay="{E((t + " " + d).lower())}"><div class="row-main"><div class="row-title">{t}</div><div class="row-desc">{d}</div></div><div class="row-ctl"><button class="btn" type="button" data-do="{fn}">{icon(ic if ic != "scroll-text" else "file-text", 16)}<span>{lbl}</span></button></div></div>'
        for ic, t, d, lbl, fn, _ in data_rows)
    danger = (
        f'<section class="panel danger set-panel" id="sec-danger"><div class="panel-head"><div><h2 class="panel-title">{icon("triangle-alert", 20)}<span>Danger zone</span></h2><p class="panel-sub">These actions can\'t be undone.</p></div></div><div class="rows">'
        f'<div class="row" data-hay="reset settings defaults"><div class="row-main"><div class="row-title">Reset settings</div><div class="row-desc">Restore every setting above to its default. Your transfers and history are kept.</div></div><div class="row-ctl"><button class="btn danger" type="button" data-do="resetSettings">{icon("rotate-ccw", 16)}<span>Reset settings</span></button></div></div>'
        f'<div class="row" data-hay="delete all data history uploads"><div class="row-main"><div class="row-title danger">Delete all Kyoko data</div><div class="row-desc">History, search history, saved uploads and temporary archives.</div></div><div class="row-ctl"><button class="btn danger" type="button" data-do="deleteAll">{icon("trash-2", 16)}<span>Delete data</span></button></div></div>'
        f'<div class="row adv-only" data-hay="panic wipe traces"><div class="row-main"><div class="row-title danger">Panic wipe</div><div class="row-desc">Immediately erase history and local traces, including keys.</div></div><div class="row-ctl"><button class="btn danger" type="button" data-do="panic">{icon("flame", 16)}<span>Wipe now</span></button></div></div>'
        '</div></section>')

    body = f"""
<div class="page">
  <div class="page-head"><div><h1 class="page-title">Settings</h1><p class="page-sub">Folders, speed, notifications and the engine. Changes save from the bar at the bottom.</p></div>
    <div class="page-actions">{'<div class="search" id="setSearch" style="max-width:240px"><span>' + icon("search", 16) + '</span><input id="setQ" type="text" placeholder="Search settings" aria-label="Search settings" autocomplete="off"><button type="button" class="clear" aria-label="Clear search">' + icon("x", 14) + '</button></div>'}
      <button class="btn" id="modeBtn" type="button" aria-label="Switch settings mode">{icon("sliders-horizontal", 16)}<span>Standard</span></button></div></div>
  <div class="stack" id="panels">
    {"".join(panels)}
    <section class="panel set-panel" id="sec-data"><div class="panel-head"><div><h2 class="panel-title">{icon("cloud-backup", 20)}<span>Data and backups</span></h2><p class="panel-sub">Move your setup between machines or clean up.</p></div></div><div class="rows">{data_html}</div></section>
    {danger}
  </div>
  <div class="empty hidden" id="noMatch"><h3>No settings match</h3><p>Try another word, or switch to Advanced to search every setting.</p></div>
  <div class="set-bar" id="saveBar"><span id="dirtyTxt">Unsaved changes</span><div class="cluster"><button class="btn" id="discard" type="button">Discard</button><button class="btn accent" id="save" type="button">{icon("save", 16)}<span>Save changes</span></button></div></div>
  <input type="file" id="importFile" accept="application/json,.json" class="hidden">
</div>"""
    return page_shell("Settings", "settings", body, SETTINGS_JS, settings=s, token=token)


SETTINGS_JS = r"""
(function () {
  var K = window.KYOKO, el = function (id) { return document.getElementById(id); };
  var base = {}, cats = [], rules = [], baseCats = '', baseRules = '', serverSettings = {};

  /* ---------- load / dirty tracking ---------- */
  function readCtl(c) {
    var kind = c.dataset.kind;
    if (kind === 'switch') return c.checked;
    if (kind === 'num') { var n = c.value === '' ? null : Number(c.value); return n; }
    if (kind === 'select' && c.dataset.int) return Number(c.value);
    return c.value;
  }
  function writeCtl(c, v) {
    if (c.dataset.kind === 'switch') c.checked = !!v; else c.value = v == null ? '' : v;
    if (c.tagName === 'SELECT') refreshSelect(c);
  }
  function collect() {
    var out = {};
    $$('[data-key]').forEach(function (c) { out[c.dataset.key] = readCtl(c); });
    return out;
  }
  function snapshotBase() { base = collect(); baseCats = JSON.stringify(cats); baseRules = JSON.stringify(rules); }
  function diff() {
    var cur = collect(), patch = {}, restart = false;
    Object.keys(cur).forEach(function (k) { if (JSON.stringify(cur[k]) !== JSON.stringify(base[k])) { patch[k] = cur[k]; var c = document.querySelector('[data-key="' + k + '"]'); if (c && c.dataset.restart) restart = true; } });
    if (JSON.stringify(cats) !== baseCats) patch.categories = cats.slice();
    if (JSON.stringify(rules) !== baseRules) patch.auto_cat_rules = rules.filter(function (r) { return r.ext.trim(); });
    return { patch: patch, restart: restart };
  }
  function refreshBar() {
    var d = diff(), n = Object.keys(d.patch).length;
    el('saveBar').classList.toggle('show', n > 0); el('dirtyTxt').textContent = n + ' unsaved change' + (n === 1 ? '' : 's');
  }
  document.addEventListener('input', function (e) { if (e.target.closest && e.target.closest('#panels')) refreshBar(); });
  document.addEventListener('change', function (e) {
    var c = e.target; if (!c.dataset || !c.dataset.key) return;
    if (c.dataset.key === 'theme') applyTheme(c.value);
    if (c.dataset.key === 'notify_browser_desktop' && c.checked && 'Notification' in window && Notification.permission === 'default') Notification.requestPermission().then(function (p) { if (p !== 'granted') { toast('Browser notifications are blocked for this site', 'error'); c.checked = false; refreshBar(); } });
    refreshBar();
  });

  async function load() {
    var r = await api('settings', {});
    if (r && r.ok && r.settings) { serverSettings = r.settings; K.settings = Object.assign(K.settings || {}, r.settings); }
    var s = serverSettings;
    $$('[data-key]').forEach(function (c) { if (s[c.dataset.key] !== undefined) writeCtl(c, s[c.dataset.key]); });
    cats = (s.categories || ['Default']).slice(); rules = (s.auto_cat_rules || []).map(function (x) { return { ext: x.ext || '', category: x.category || 'Default' }; });
    renderCats(); renderRules(); renderSources(); renderRss(); fillRssCats(); snapshotBase(); refreshBar(); driveState();
  }

  /* ---------- save / discard ---------- */
  el('save').onclick = async function () {
    var d = diff(); if (!Object.keys(d.patch).length) return;
    var b = el('save'); b.disabled = true;
    var r = await api('settings', d.patch); b.disabled = false;
    if (!r.ok) { toast(r.error || 'Could not save settings', 'error'); return; }
    serverSettings = r.settings || serverSettings; K.settings = Object.assign(K.settings || {}, serverSettings); K.timeFormat = serverSettings.time_format || K.timeFormat;
    snapshotBase(); refreshBar();
    toast(r.restart_needed ? 'Saved. Restart Kyoko for engine and network changes to take effect.' : 'Settings saved', 'success');
  };
  el('discard').onclick = function () {
    $$('[data-key]').forEach(function (c) { writeCtl(c, base[c.dataset.key]); });
    cats = JSON.parse(baseCats); rules = JSON.parse(baseRules); renderCats(); renderRules(); applyTheme(base.theme || 'dark'); refreshBar(); toast('Changes discarded');
  };
  window.__escStack.push(function () { return false; });
  window.addEventListener('beforeunload', function (e) { if (el('saveBar').classList.contains('show')) { e.preventDefault(); e.returnValue = ''; } });

  /* ---------- Standard / Advanced: one dynamic button ---------- */
  var mode = 'standard'; try { mode = localStorage.getItem('kyoko-settings-mode') || 'standard'; } catch (e) { /* storage unavailable */ }
  function setMode(m) {
    mode = m === 'advanced' ? 'advanced' : 'standard';
    document.body.classList.toggle('mode-standard', mode === 'standard');
    var b = el('modeBtn'); b.innerHTML = I(mode === 'standard' ? 'sliders-horizontal' : 'cpu', 16) + '<span>' + (mode === 'standard' ? 'Standard' : 'Advanced') + '</span>';
    b.classList.toggle('active', mode === 'advanced'); b.title = mode === 'standard' ? 'Switch to Advanced settings' : 'Switch to Standard settings';
    try { localStorage.setItem('kyoko-settings-mode', mode); } catch (e) { /* ignore */ }
    filter(el('setQ').value);
  }
  el('modeBtn').onclick = function () { setMode(mode === 'standard' ? 'advanced' : 'standard'); };

  /* ---------- search ---------- */
  function filter(q) {
    var m = makeMatcher(q), any = false, active = !!String(q || '').trim();
    $$('.set-panel').forEach(function (p) {
      var panelHidden = mode === 'standard' && p.classList.contains('adv-only'); var hits = 0;
      $$('.row, .chips, .stack', p).forEach(function () { /* touch for layout */ });
      $$('.row', p).forEach(function (r) {
        var rowAdv = mode === 'standard' && r.classList.contains('adv-only');
        var ok = !active || m(r.dataset.hay || ''); r.style.display = ok ? '' : 'none'; if (ok && !rowAdv) hits++;
      });
      var showPanel = !panelHidden && (!active || hits > 0 || m(p.querySelector('.panel-title').textContent));
      p.style.display = showPanel ? '' : 'none'; if (showPanel) any = true;
    });
    el('noMatch').classList.toggle('hidden', any);
  }
  bindSearch(el('setSearch'), filter, 120);

  /* ---------- folder picker ---------- */
  el('pickDir').onclick = async function () { var i = document.querySelector('[data-key="download_dir"]'); var p = await pickPath({ start: i.value, title: 'Choose download folder' }); if (p) { i.value = p; refreshBar(); } };

  /* ---------- categories & rules ---------- */
  function renderCats() {
    el('catChips').innerHTML = cats.map(function (c) { return '<span class="chip">' + I('tag', 13) + esc(c) + (c === 'Default' ? '' : '<button type="button" class="x" data-rmcat="' + esc(c) + '" aria-label="Remove ' + esc(c) + '">' + I('x', 12) + '</button>') + '</span>'; }).join('');
  }
  function addCat() { var v = el('catNew').value.trim(); if (!v) return; if (cats.indexOf(v) > -1) { toast('That category already exists', 'error'); return; } cats.push(v); el('catNew').value = ''; renderCats(); renderRules(); fillRssCats(); refreshBar(); }
  el('catAdd').onclick = addCat; el('catNew').addEventListener('keydown', function (e) { if (e.key === 'Enter') addCat(); });
  document.addEventListener('click', function (e) {
    var r = e.target.closest('[data-rmcat]'); if (r) { cats = cats.filter(function (c) { return c !== r.dataset.rmcat; }); rules.forEach(function (x) { if (x.category === r.dataset.rmcat) x.category = 'Default'; }); renderCats(); renderRules(); fillRssCats(); refreshBar(); }
    var d = e.target.closest('[data-rmrule]'); if (d) { rules.splice(Number(d.dataset.rmrule), 1); renderRules(); refreshBar(); }
  });
  function renderRules() {
    var box = el('ruleList');
    box.innerHTML = rules.length ? rules.map(function (r, i) {
      return '<div class="rule-row"><input class="input mono" data-rext="' + i + '" value="' + esc(r.ext) + '" placeholder="mkv,mp4,avi" aria-label="File extensions"><select data-rcat="' + i + '" aria-label="Category">' + cats.map(function (c) { return '<option value="' + esc(c) + '"' + (c === r.category ? ' selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select><button class="icon-btn" type="button" data-rmrule="' + i + '" aria-label="Remove rule">' + I('trash-2', 16) + '</button></div>';
    }).join('') : '<div class="text-muted" style="font-size:13px">No rules yet.</div>';
  }
  document.addEventListener('input', function (e) { var i = e.target.dataset && e.target.dataset.rext; if (i != null) { rules[Number(i)].ext = e.target.value; refreshBar(); } });
  document.addEventListener('change', function (e) { var i = e.target.dataset && e.target.dataset.rcat; if (i != null) { rules[Number(i)].category = e.target.value; refreshBar(); } });
  el('ruleAdd').onclick = function () { rules.push({ ext: '', category: cats[0] || 'Default' }); renderRules(); refreshBar(); };

  /* ---------- custom search sources (saved instantly) ---------- */
  function renderSources() {
    var list = serverSettings.custom_search_urls || [], box = el('srcList');
    box.innerHTML = list.length ? list.map(function (c) { return '<div class="row"><div class="row-main"><div class="row-title">' + esc(c.name) + '</div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(c.url) + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmsrc="' + esc(c.id) + '">' + I('trash-2', 14) + '<span>Remove</span></button></div></div>'; }).join('') : '<div class="text-muted" style="font-size:13px;padding:4px 0">No custom sources yet.</div>';
  }
  el('srcAdd').onclick = async function () {
    var r = await act('add_custom_search', { name: el('srcName').value, url: el('srcUrl').value });
    if (!r.ok) { toast(r.error || 'Could not add source', 'error'); return; }
    serverSettings.custom_search_urls = r.custom_search_urls; el('srcName').value = ''; el('srcUrl').value = ''; renderSources(); toast('Source added', 'success');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmsrc]'); if (!b) return;
    var r = await act('remove_custom_search', { id: b.dataset.rmsrc }); if (r.ok) { serverSettings.custom_search_urls = r.custom_search_urls; renderSources(); toast('Source removed', 'success'); }
  });

  /* ---------- RSS (saved instantly) ---------- */
  function fillRssCats() { var s = el('rssCat'); if (s) s.innerHTML = cats.map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join(''); }
  function renderRss() {
    var list = serverSettings.rss_feeds || [], box = el('rssList');
    box.innerHTML = list.length ? list.map(function (f) { return '<div class="row"><div class="row-main"><div class="row-title">' + esc(f.name) + ' <span class="badge">' + esc(f.category || 'Default') + '</span></div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(f.url) + (f.pattern ? ' · ' + esc(f.pattern) : '') + '</div><div class="row-desc">Matched ' + (f.matched || 0) + ' · last checked ' + (f.last_checked ? fmtDate(f.last_checked) : 'never') + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmrss="' + esc(f.id) + '">' + I('trash-2', 14) + '<span>Remove</span></button></div></div>'; }).join('') : '<div class="text-muted" style="font-size:13px;padding:4px 0">No feeds yet.</div>';
  }
  el('rssAdd').onclick = async function () {
    var r = await act('add_rss', { name: el('rssName').value, url: el('rssUrl').value, pattern: el('rssPat').value, category: el('rssCat').value });
    if (!r.ok) { toast(r.error || 'Could not add feed', 'error'); return; }
    var s = await api('settings', {}); serverSettings = s.settings || serverSettings; el('rssName').value = el('rssUrl').value = el('rssPat').value = ''; renderRss(); toast('Feed added', 'success');
  };
  el('rssPoll').onclick = async function () { toast('Checking feeds…'); var r = await act('poll_rss'); var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss(); toast(r.ok ? ((r.added || 0) + ' new item(s) queued') : (r.error || 'Check failed'), r.ok ? 'success' : 'error'); };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmrss]'); if (!b) return;
    var r = await act('remove_rss', { feed_id: b.dataset.rmrss }); if (r.ok) { var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss(); toast('Feed removed', 'success'); }
  });

  /* ---------- Google Drive ---------- */
  async function driveState() {
    var p = await api('poll', {}), box = el('driveState'), ic = el('driveIcon');
    if (!K.inColab) { box.textContent = 'Not running in Google Colab, so Drive copying is unavailable.'; ic.innerHTML = I('cloud', 18).replace('width="16"', 'width="18"'); return; }
    var on = !!(p && p.drive_mounted); box.textContent = on ? 'Drive is mounted' + (p.drive_free ? ' · ' + fmtBytes(p.drive_free) + ' free' : '') : 'Drive is not mounted yet.';
    ic.innerHTML = I(on ? 'cloud-check' : 'cloud-off', 18); el('driveMount').classList.toggle('hidden', on); el('driveSync').classList.toggle('hidden', !on);
  }
  el('driveMount').onclick = async function () { var r = await act('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Could not mount Drive', r.ok ? 'success' : 'error'); driveState(); };
  el('driveSync').onclick = async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Syncing ' + (r.started || 0) + ' item(s) to Drive' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); };

  /* ---------- access token / keys / log ---------- */
  var tokShown = false, tok = '';
  async function loadTok() { var r = await api('security_info', {}); if (r.ok) { tok = r.token_full || ''; el('tokVal').value = tok; } }
  el('tokEye').onclick = function () { tokShown = !tokShown; el('tokVal').type = tokShown ? 'text' : 'password'; el('tokEye').innerHTML = I(tokShown ? 'eye' : 'eye', 16); };
  el('tokCopy').onclick = function () { copyText(tok).then(function (ok) { toast(ok ? 'Token copied' : 'Copy failed', ok ? 'success' : 'error'); }); };
  el('tokRot').onclick = async function () {
    var ok = await dialog({ title: 'Rotate the access token?', text: 'The browser extension and any other open tabs will need the new token.', confirm: 'Rotate', danger: true }); if (!ok) return;
    var r = await api('rotate_token', {}); if (r.ok) { tok = r.token; K.token = r.token; el('tokVal').value = tok; toast('Token rotated', 'success'); } else toast(r.error || 'Could not rotate', 'error');
  };
  el('rsaRot').onclick = async function () { var ok = await dialog({ title: 'Generate a new signing key?', text: 'Responses signed with the old key will no longer verify.', confirm: 'Generate' }); if (!ok) return; var r = await api('rotate_rsa', {}); toast(r.ok ? 'New signing key created' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); };
  el('secLog').onclick = async function () {
    var r = await api('security_logs', {}); var lines = (r.logs || []).slice(-120).reverse();
    dialog({ title: 'Security log', wide: true, hideCancel: true, confirm: 'Close', html: '<div class="codeblock"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.join('\n')) : 'No events recorded yet.') + '</pre></div>' });
  };
  loadTok();

  /* ---------- data & backups ---------- */
  function saveFile(name, obj) { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000); }
  var importMode = 'settings';
  var actions = {
    exportSettings: async function () { var r = await act('export_settings'); if (r.ok) { saveFile('kyoko-settings.json', r.config); toast('Settings exported', 'success'); } else toast(r.error || 'Export failed', 'error'); },
    importSettings: function () { importMode = 'settings'; el('importFile').click(); },
    e2eeImport: function () { importMode = 'vault'; el('importFile').click(); },
    e2eeExport: async function () {
      var ok = await dialog({ title: 'Create encrypted backup', text: 'Choose a passphrase. You need it to restore this file.', confirm: 'Create backup', html: '<div class="field"><label for="bkPass">Passphrase</label><input id="bkPass" class="input" type="password" autocomplete="new-password"></div>' }); if (!ok) return;
      var pass = document.getElementById('bkPass').value; if (pass.length < 8) { toast('Use at least 8 characters', 'error'); return; }
      var r = await act('export_e2ee_backup', { passphrase: pass }); if (r.ok) { saveFile('kyoko-backup.enc.json', r.vault || r); toast('Backup created', 'success'); } else toast(r.error || 'Backup failed', 'error');
    },
    clearSearches: async function () { var r = await act('clear_search_history'); toast(r.ok ? 'Search history cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    viewLog: async function () { var r = await act('get_logs'); var lines = (r.logs || []).map(function (l) { return typeof l === 'string' ? l : ((l.time || l.ts || '') + ' ' + (l.level || '') + ' ' + (l.msg || l.message || JSON.stringify(l))); }); dialog({ title: 'Engine log', wide: true, hideCancel: true, confirm: 'Close', html: '<div class="codeblock"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.slice(-150).join('\n')) : 'No messages yet.') + '</pre></div>' }); },
    resetSettings: async function () { var ok = await dialog({ title: 'Reset all settings?', text: 'Every setting returns to its default. Transfers and history are kept.', danger: true, confirm: 'Reset' }); if (!ok) return; var r = await act('reset_settings'); if (r.ok) { toast('Settings reset', 'success'); setTimeout(function () { location.reload(); }, 600); } else toast(r.error || 'Reset failed', 'error'); },
    deleteAll: async function () { var ok = await dialog({ title: 'Delete all Kyoko data?', text: 'History, search history, saved uploads and temporary archives will be removed.', danger: true, confirm: 'Delete' }); if (!ok) return; var r = await act('delete_all_user_data'); toast(r.ok ? 'Data deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    panic: async function () { var ok = await dialog({ title: 'Wipe local traces now?', text: 'This erases history and local keys immediately.', danger: true, confirm: 'Wipe' }); if (!ok) return; var r = await act('panic_wipe'); toast(r.ok ? 'Local traces wiped' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); }
  };
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-do]'); if (b && actions[b.dataset.do]) actions[b.dataset.do](); });
  el('importFile').addEventListener('change', async function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    var data; try { data = JSON.parse(await f.text()); } catch (err) { toast('That file is not valid JSON', 'error'); return; }
    if (importMode === 'vault') {
      var ok = await dialog({ title: 'Restore encrypted backup', confirm: 'Restore', html: '<div class="field"><label for="rsPass">Passphrase</label><input id="rsPass" class="input" type="password" autocomplete="off"></div>' }); if (!ok) return;
      var r = await act('import_e2ee_backup', { vault: data, passphrase: document.getElementById('rsPass').value }); toast(r.ok ? 'Backup restored' : (r.error || 'Wrong passphrase or damaged file'), r.ok ? 'success' : 'error'); if (r.ok) setTimeout(function () { location.reload(); }, 700);
    } else {
      var r2 = await act('import_settings', { config: data }); toast(r2.ok ? 'Settings imported' : (r2.error || 'Import failed'), r2.ok ? 'success' : 'error'); if (r2.ok) setTimeout(function () { location.reload(); }, 600);
    }
  });

  setMode(mode); load();
})();
"""
