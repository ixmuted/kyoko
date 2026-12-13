# kyoko/ui_tokens.py — Shared page shell for every Kyoko page:
# adaptive Krix-style topbar & compact popover nav, old Kyoko logo preserved,
# Anthropic Sans/Serif/Mono fonts, Command Palette (Ctrl+K), and 5-column dark homepage footer.

import json
import html as html_lib

from kyoko.assets import KYOKO_LOGO_DATA_URI
from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon, icon_json_map
from kyoko.ui_css import CSS
from kyoko.ui_js import CORE_JS

JS_ICON_NAMES = [
    "x", "check", "plus", "info", "triangle-alert", "circle-check", "circle-x", "chevron-down", "chevron-up",
    "chevron-left", "chevron-right", "ellipsis-vertical", "pause", "play", "trash-2", "folder", "folder-open",
    "folder-up", "folder-plus", "folder-page", "file", "file-text", "file-video", "file-audio", "file-image",
    "file-archive", "download", "upload", "upload-logo", "copy", "refresh-cw", "arrow-up", "arrow-down",
    "arrow-up-custom", "zap", "scan-search", "hard-drive-download", "sliders-horizontal", "magnet", "search",
    "tag", "link", "globe", "clipboard-paste", "cloud-upload", "cloud", "cloud-check", "cloud-sync", "history",
    "rotate-ccw", "circle-dot", "files", "eye", "eye-off", "key-round", "save", "fingerprint", "calendar",
    "hourglass", "shield-check", "list", "torrent", "bittorrent", "google-drive", "colab", "pin", "cookie",
    "music", "wifi-off", "bell", "volume-2", "keyboard", "shield-alert", "qr-code", "hash", "command",
    "sidebar", "menu", "home", "activity", "settings", "circle-help", "book", "edit",
]

BRAND_SVG = f'<img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">'
FAVICON_TAG = f'<link rel="icon" type="image/jpeg" href="{KYOKO_LOGO_DATA_URI}">'
GOOGLE_FONTS_TAG = (
    '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>'
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/devchauhann/fonts@v1.1.0/cdn/v1/css/all.css">'
)

NAV_ITEMS = [
    ("home", "/", "Home", "home"),
    ("dashboard", "/dashboard", "Hub", "activity"),
    ("upload", "/upload", "Upload", "upload"),
    ("history", "/history", "History", "history"),
    ("settings", "/settings", "Settings", "settings"),
    ("help", "/help", "Help", "circle-help"),
]


def _json_script(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def render_header(active, standalone=True, right_html=""):
    if not standalone:
        return ""
    cur_attr = ' aria-current="page"'
    links = "".join(
        f'<a class="sb-link{" active" if active == key else ""}" href="{href}"'
        f'{cur_attr if active == key else ""}>{icon(ico, 17)}<span>{label}</span></a>'
        for key, href, label, ico in NAV_ITEMS
    )
    if not right_html:
        right_html = (
            f'<button type="button" class="icon-btn" id="cmdBtn" aria-label="Command palette" '
            f'title="Command palette (Ctrl+K)">{icon("command", 17)}</button>'
            f'<a class="icon-btn" href="/dashboard?search=1" aria-label="Search torrents" '
            f'title="Search torrents">{icon("search", 18)}</a>'
        )
    return f"""
<a class="skip-link" href="#mainContent">Skip to content</a>
<aside class="sidebar" id="appSidebar" aria-label="Primary"><nav class="sb-nav">{links}</nav></aside>
<div class="scrim" id="navScrim"></div>
<header class="topbar">
  <div class="tb-side">
    <button type="button" id="navToggle" class="icon-btn topbar-menu-btn" aria-label="Open menu" aria-expanded="false" aria-controls="appSidebar">
      <span class="icon-menu">{icon("sidebar", 20)}</span>
      <span class="icon-close">{icon("x", 20)}</span>
    </button>
  </div>
  <a href="/" class="sb-brand">{BRAND_SVG}<span>KYOKO</span></a>
  <div class="tb-side right">{right_html}</div>
</header>"""


def render_footer(active, standalone=True):
    if not standalone:
        return ""
    if active == "home":
        return f"""
<footer class="home-foot">
  <div class="home-foot-inner">
    <div class="home-foot-cols">
      <div class="home-foot-col">
        <h4>Workspace</h4>
        <ul>
          <li><a href="/dashboard">Transfer Hub</a></li>
          <li><a href="/dashboard?search=1">Search torrents</a></li>
          <li><a href="/upload">Create &amp; publish</a></li>
          <li><a href="/history">History</a></li>
          <li><a href="/settings">Settings</a></li>
        </ul>
      </div>
      <div class="home-foot-col">
        <h4>Engine</h4>
        <ul>
          <li><a href="/dashboard">Normal BitTorrent (aria2c)</a></li>
          <li><a href="/dashboard">WebRTC Browser Swarm</a></li>
          <li><a href="/settings#sec-engine">Engine mode routing</a></li>
          <li><a href="/settings#sec-drive">Google Drive sync</a></li>
          <li><a href="/settings#sec-shortcuts">Keyboard shortcuts</a></li>
        </ul>
      </div>
      <div class="home-foot-col">
        <h4>Documentation</h4>
        <ul>
          <li><a href="/help#quickstart">Quickstart guide</a></li>
          <li><a href="/help#extension">Browser extension</a></li>
          <li><a href="/help#colab">Google Colab mode</a></li>
          <li><a href="/help#webrtc">WebRTC &amp; Normal mode</a></li>
          <li><a href="/help#troubleshooting">Troubleshooting</a></li>
        </ul>
      </div>
      <div class="home-foot-col">
        <h4>Trust &amp; Legal</h4>
        <ul>
          <li><a href="/privacy">Privacy policy</a></li>
          <li><a href="/terms">Terms of service</a></li>
          <li><a href="/security">Security architecture</a></li>
          <li><a href="/settings#sec-security">Data &amp; panic wipe</a></li>
          <li><button type="button" data-open-cookies>Cookie preferences</button></li>
        </ul>
      </div>
    </div>
    <div class="home-foot-bottom">
      <div>
        <div class="home-foot-wordmark">{BRAND_SVG}<span>KYOKO</span></div>
        <div class="home-foot-copy">Local-first BitTorrent &amp; WebRTC transfer suite. Zero telemetry, loopback-only API.</div>
      </div>
      <div class="home-foot-icons">
        <a href="/dashboard" aria-label="Open Hub" title="Hub">{icon("activity", 16)}</a>
        <a href="/upload" aria-label="Upload" title="Upload">{icon("upload", 16)}</a>
        <a href="/settings" aria-label="Settings" title="Settings">{icon("settings", 16)}</a>
        <a href="/help" aria-label="Help" title="Help">{icon("circle-help", 16)}</a>
      </div>
    </div>
  </div>
</footer>"""
    return (
        '<footer class="page-foot">'
        '<a href="/privacy">Privacy</a>'
        '<a href="/terms">Terms</a>'
        '<a href="/security">Security</a>'
        '<a href="/help">Help</a>'
        '<button type="button" data-open-cookies>Cookies</button>'
        '</footer>'
    )


def page_shell(title, active, body, script="", settings=None, token="", standalone=True,
               surface_app=True, page_class="", right_html="", head_extra=""):
    s = settings or {}
    theme = s.get("theme", "dark")
    if theme not in ("dark", "light", "system"):
        theme = "dark"
    cfg = {
        "token": str(token or ""),
        "standalone": bool(standalone),
        "inColab": bool(IN_COLAB),
        "theme": theme,
        "timeFormat": s.get("time_format", "12h"),
        "settings": {k: s.get(k) for k in (
            "notify_on_complete", "notify_on_error", "notify_toasts", "notify_sound",
            "notify_custom_sound_name", "notify_custom_sound_b64", "notify_browser_desktop",
            "show_saved_path_on_cards", "card_detail_level", "start_paused", "sequential",
            "min_seeders_default", "show_save_to_device_btn", "categories", "custom_search_urls",
            "webtorrent_enabled", "webtorrent_fallback", "torrent_engine_mode", "search_source_default",
            "drive_auto_sync", "drive_folder",
        )},
    }
    html_cls = ' class="dark"' if theme == "dark" else ""
    theme_color = "#262624" if theme == "dark" else "#faf9f5"
    init = (
        "(function(){var t=%s;if(t==='system'&&window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches)"
        "document.documentElement.classList.add('dark');})();" % json.dumps(theme)
    )
    body_cls = ("surface-app " if surface_app else "") + (page_class or "")
    icons_json = _json_script(icon_json_map(JS_ICON_NAMES))
    doc_title = "Kyoko" if active == "home" or not title else f"Kyoko - {html_lib.escape(title)}"
    return f"""<!doctype html>
<html lang="en"{html_cls}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="{theme_color}">
<title>{doc_title}</title>
{FAVICON_TAG}
{GOOGLE_FONTS_TAG}
<style>{CSS}</style>
<script>{init}</script>
{head_extra}
</head>
<body class="{body_cls.strip()}" data-page="{html_lib.escape(active)}">
<div class="app">
{render_header(active, standalone, right_html)}
<main class="main" id="mainContent">
{body}
{render_footer(active, standalone)}
</main>
</div>
<div id="toasts" class="toast-container" aria-live="polite"></div>
<script>window.KYOKO={_json_script(cfg)};window.ICONS={icons_json};</script>
<script>{CORE_JS}</script>
<script>
{script}
</script>
</body>
</html>"""
