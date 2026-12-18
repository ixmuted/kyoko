# kyoko/ui_settings_widgets.py — Rich widget renderers for Settings sections (Download folder,
# Custom Search Sources, Categories, Cookie Choices, Updates & Version, Danger Zone).

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon

E = html_lib.escape

SHORTCUT_GROUPS = [
    ("Navigation", [
        ("Ctrl K", "Open Command Palette"),
        ("G D", "Go to Workstation"),
        ("G U", "Go to Upload"),
        ("G Y", "Go to Library"),
        ("G S", "Go to Settings"),
    ]),
    ("Workstation", [
        ("N", "Focus New Transfer bar"),
        ("Space", "Pause or resume selected transfer"),
        ("T", "Import .torrent file"),
    ]),
    ("Search & Overlays", [
        ("/", "Focus search or open Search Torrents"),
        ("Esc", "Close modal, drawer, or popover"),
    ]),
]


def _render_engine_table(s, port):
    mode_map = {"auto": "Auto", "normal": "Normal (aria2c)", "webtorrent": "WebRTC", "both": "Normal + WebRTC"}
    mode_lbl = mode_map.get(str(s.get("torrent_engine_mode") or "auto"), "Auto")
    host = "0.0.0.0 (LAN)" if s.get("lan_enabled") and not IN_COLAB else "127.0.0.1 (Loopback)"
    return (
        '<div data-setting-row="engine_status" data-cat="engine" data-label="Local status" data-hay="local hub endpoint mode status port rpc">'
        '<div class="set-section-head" style="margin-top:16px">'
        '<span class="set-section-title">Local endpoint</span>'
        f'<button class="btn btn-ghost sm" type="button" data-do="viewLog">{icon("file-text", 14)}<span>Engine log</span></button>'
        '</div>'
        '<table class="set-table"><thead><tr><th>Endpoint</th><th>Mode</th><th>Status</th><th>Port</th></tr></thead><tbody>'
        f'<tr><td class="mono">{E(host)}</td><td id="engModeCell">{E(mode_lbl)}</td>'
        '<td><span class="badge info">Current</span></td>'
        f'<td class="mono">{E(str(port))}</td></tr>'
        '</tbody></table></div>'
    )


def _render_shortcuts_widget():
    tables = []
    for grp, pairs in SHORTCUT_GROUPS:
        rows = "".join(f'<tr><td><kbd>{E(k)}</kbd></td><td>{E(lbl)}</td></tr>' for k, lbl in pairs)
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
            '<div class="row" data-setting-row="custom_sound" data-cat="notifications" data-label="Custom notification sound" data-hay="custom notification sound audio chime">'
            f'<div class="row-main"><div class="row-title">Custom notification sound</div>'
            f'<div class="row-desc" id="soundStatus">{("Using " + cur_name) if cur_name else "Default chime (upload MP3, WAV, or OGG)"}</div></div>'
            '<div class="row-ctl">'
            f'<button class="btn sm" type="button" id="btnAddSound">{icon("music", 14)}<span>Add sound</span></button>'
            f'<button class="btn sm" type="button" id="btnTestSound">{icon("volume-2", 14)}<span>Preview</span></button>'
            f'<button class="icon-btn sm{" hidden" if not cur_name else ""}" type="button" id="btnClearSound" aria-label="Reset sound">{icon("x", 14)}</button>'
            '</div></div>'
        )
    if kind == "drive":
        if not IN_COLAB:
            return (
                '<div class="row colab-disabled colab-only drive-only" data-setting-row="drive_status" data-cat="general" data-label="Google Drive status" data-hay="google drive colab mount status cloud">'
                '<div class="row-main"><div class="row-title">Google Drive status <span class="badge" title="Only available in Google Colab">Colab only</span></div>'
                '<div class="row-desc" id="driveState">Disabled outside Google Colab.</div></div>'
                '<div class="row-ctl"></div></div>'
            )
        return (
            '<div class="row colab-only drive-only" data-setting-row="drive_status" data-cat="general" data-label="Google Drive status" data-hay="google drive colab mount status cloud">'
            '<div class="row-main"><div class="row-title">Google Drive status</div><div class="row-desc" id="driveState">Checking\u2026</div></div>'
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
            '<div class="row claude-stack-row" data-setting-row="custom_sources" data-cat="general" data-label="Custom search sources" data-hay="custom search sources url site rss">'
            '<div class="row-main"><div class="row-title">Custom search sources</div>'
            '<div class="row-desc">Use <span class="inline-code">{query}</span> or <span class="inline-code">{q}</span> in the URL.</div></div>'
            '<div id="srcList" class="src-list"></div>'
            '<div class="src-form-grid">'
            '<input class="claude-input" id="srcName" placeholder="Source name" aria-label="Source name" autocomplete="off">'
            '<input class="claude-input mono" id="srcUrl" placeholder="https://site/search?q={query}" aria-label="Source URL" autocomplete="off">'
            f'<button class="btn primary src-add-btn" id="srcAdd" type="button">{icon("plus", 15)}<span>Add source</span></button>'
            '</div></div>'
        )
    if kind == "categories":
        return (
            '<div class="row claude-stack-row" data-setting-row="categories" data-cat="downloads" data-label="Categories" data-hay="categories names tags subfolders">'
            '<div class="row-main"><div class="row-title">Categories</div><div class="row-desc">Organize transfers into subfolders.</div></div>'
            '<div class="chips" id="catChips" style="margin:6px 0"></div>'
            f'<div class="claude-inline-add"><input class="claude-input" id="catNew" placeholder="New category" aria-label="New category" autocomplete="off">'
            f'<button class="btn primary" id="catAdd" type="button">{icon("plus", 15)}<span>Add</span></button></div></div>'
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
    if kind == "cookies":
        return (
            '<div class="row" data-setting-row="ck_essential" data-cat="cookies" data-label="Essential storage" data-hay="essential cookies session token auth">'
            '<div class="row-main"><div class="row-title">Essential storage <span class="badge">Always on</span></div>'
            '<div class="row-desc">Required for local loopback auth token, theme, and session state.</div></div>'
            '<div class="row-ctl"><label class="sw"><input type="checkbox" role="switch" checked disabled aria-label="Essential storage"><span class="sw-track"></span><span class="sw-thumb"></span></label></div></div>'
            '<div class="row" data-setting-row="ck_prefs" data-cat="cookies" data-label="UI preferences" data-hay="ui preferences font sort layout cookies">'
            '<div class="row-main"><div class="row-title">UI preferences</div>'
            '<div class="row-desc">Remembers typography choice, sort order, and filter selections.</div></div>'
            '<div class="row-ctl"><label class="sw"><input type="checkbox" role="switch" id="ckPrefSw" checked aria-label="UI preferences"><span class="sw-track"></span><span class="sw-thumb"></span></label></div></div>'
            '<div class="row" data-setting-row="ck_cache" data-cat="cookies" data-label="Search cache and history" data-hay="search cache history localstorage swr">'
            '<div class="row-main"><div class="row-title">Search cache &amp; history</div>'
            '<div class="row-desc">Stores recent search queries and cached results locally for instant loading.</div></div>'
            '<div class="row-ctl"><label class="sw"><input type="checkbox" role="switch" id="ckHistSw" checked aria-label="Search cache and history"><span class="sw-track"></span><span class="sw-thumb"></span></label></div></div>'
            '<div class="cookie-actions">'
            '<button class="btn" type="button" id="ckEssBtn">Essential only</button>'
            '<button class="btn primary" type="button" id="ckSaveBtn">Save choices</button>'
            '</div>'
        )
    if kind == "updates":
        from kyoko.updater import APP_VERSION, RELEASES_URL, detect_platform
        plat_label = {"windows": "Windows", "linux": "Linux", "android": "Android", "colab": "Colab"}.get(detect_platform(), "Web")
        return (
            '<div class="upd-banner hidden" id="updBanner" role="status">'
            f'<div class="upd-banner-ico">{icon("sparkles", 18)}</div>'
            '<div class="upd-banner-text"><div class="upd-banner-title" id="updBannerTitle">Update available</div>'
            '<div class="upd-banner-sub" id="updBannerSub">A new version of KYOKO is ready to install.</div></div>'
            '<button class="btn sm primary" type="button" id="updBannerBtn">Update</button>'
            '</div>'
            '<div class="upd-hero-card" data-setting-row="version_status" data-cat="updates" data-label="Version and updates" data-hay="version update github release auto check download install">'
            '<div class="upd-hero-top">'
            f'<div class="upd-hero-title">KYOKO v<span id="updCurVer">{E(APP_VERSION)}</span></div>'
            f'<div class="upd-badges"><span class="badge" id="updPlatBadge">{E(plat_label)}</span><span class="badge" id="updStatusBadge">Not checked</span></div>'
            '</div>'
            '<div class="row-desc" id="updDesc">Check GitHub Releases for newer builds.</div>'
            '<div class="upd-actions">'
            f'<button class="btn" type="button" id="btnCheckUpd">{icon("refresh-cw", 15)}<span>Check for updates</span></button>'
            f'<button class="btn primary hidden" type="button" id="btnInstallUpd">{icon("download", 15)}<span id="btnInstallUpdLbl">Download &amp; install</span></button>'
            f'<a class="btn btn-ghost" id="updRelLink" href="{E(RELEASES_URL)}" target="_blank" rel="noopener">{icon("external-link", 15)}<span>Releases</span></a>'
            '</div></div>'
            '<div class="row hidden" id="updProgRow" data-setting-row="version_progress" data-cat="updates" data-label="Update progress" data-hay="update progress download">'
            '<div class="row-main" style="width:100%">'
            '<div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--ink-muted);margin-bottom:6px">'
            '<span id="updProgLbl">Downloading update\u2026</span>'
            '<span id="updProgPct" class="mono">0%</span></div>'
            '<div style="height:5px;border-radius:999px;background:var(--bg-hover);overflow:hidden">'
            '<div id="updProgBar" style="height:100%;width:0%;background:var(--accent-toggle);border-radius:999px;transition:width .22s ease"></div>'
            '</div></div></div>'
            '<div class="row hidden" id="updNotesRow" data-setting-row="version_notes" data-cat="updates" data-label="Release notes" data-hay="release notes changelog">'
            '<div class="row-main" style="width:100%">'
            '<div class="row-title" id="updNotesTitle">Release notes</div>'
            '<pre id="updNotesBody" class="hash" style="margin:8px 0 0;padding:12px;max-height:220px;overflow:auto;white-space:pre-wrap;font-size:12px;line-height:1.5;border-radius:10px"></pre>'
            '</div></div>'
        )
    if kind == "danger":
        adv_row = (
            '<div class="row" data-setting-row="advanced_settings" data-cat="danger" data-label="Advanced settings" data-hay="advanced settings expert mode power controls">'
            '<div class="row-main"><div class="row-title">Advanced settings</div>'
            '<div class="row-desc">Unlock low-level engine, network, RSS, and security controls across Settings.</div></div>'
            '<div class="row-ctl"><label class="sw"><input type="checkbox" role="switch" id="advModeSwitch" aria-label="Enable Advanced settings"><span class="sw-track"></span><span class="sw-thumb"></span></label></div></div>'
        )
        rows = [
            ("clear_history", "Clear transfer history", "Remove all past transfer entries. Files remain on disk.", "Clear history", "clearHistory"),
            ("reset_settings", "Reset settings", "Restore every setting to factory defaults.", "Reset settings", "resetSettings"),
            ("delete_all", "Delete all Kyoko data", "Erase history, searches, saved uploads, and temp archives.", "Delete data", "deleteAll"),
            ("panic_wipe", "Panic wipe", "Immediately erase history, logs, and local auth keys.", "Panic wipe", "panic"),
        ]
        return adv_row + "".join(
            f'<div class="row" data-setting-row="{rid}" data-cat="danger" data-label="{E(t)}" data-hay="{E((t + " " + d).lower())}">'
            f'<div class="row-main"><div class="row-title danger">{E(t)}</div><div class="row-desc">{E(d)}</div></div>'
            f'<div class="row-ctl"><button class="btn sm danger" type="button" data-do="{fn}">{E(lbl)}</button></div></div>'
            for rid, t, d, lbl, fn in rows
        )
    return ""
