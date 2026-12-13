# kyoko/ui_tokens.py — Shared page shell with strict chrome separation:
# Claude persistent left sidebar for app routes, borderless editorial nav + dark footer
# for homepage only, and minimal 60px docs utility bar for help/legal/404 routes.

import html as html_lib
import json

from kyoko.assets import KYOKO_LOGO_DATA_URI
from kyoko.config import IN_COLAB
from kyoko.ui_css import CSS
from kyoko.ui_icons import icon, icon_json_map
from kyoko.ui_js import CORE_JS

APP_ROUTES = ("dashboard", "upload", "history", "settings")

JS_ICON_NAMES = [
    "x", "x-sm", "check", "plus", "info", "triangle-alert", "circle-check", "circle-x", "chevron-down", "chevron-up",
    "chevron-left", "chevron-right", "ellipsis-vertical", "ellipsis-horizontal", "kebab", "pause", "play", "trash-2",
    "folder", "folder-open", "folder-up", "folder-plus", "folder-page", "file", "file-text", "file-video",
    "file-audio", "file-image", "file-archive", "download", "upload", "upload-drop", "upload-logo", "archive-box",
    "copy", "refresh-cw", "arrow-up", "arrow-down", "arrow-up-custom", "zap", "scan-search", "hard-drive-download",
    "sliders", "sliders-horizontal", "magnet", "search", "tag", "link", "globe", "clipboard-paste", "cloud-upload",
    "cloud", "cloud-check", "cloud-sync", "history", "clock", "rotate-ccw", "circle-dot", "files", "eye", "eye-off",
    "key-round", "save", "fingerprint", "calendar", "hourglass", "shield", "shield-check", "list", "torrent",
    "bittorrent", "google-drive", "colab", "pin", "cookie", "music", "wifi-off", "bell", "volume-2", "keyboard",
    "shield-alert", "qr-code", "hash", "command", "sidebar", "menu", "home", "activity", "settings", "circle-help",
    "book", "edit", "paperclip", "external-link", "palette", "cpu", "inspect",
]

BRAND_SVG = f'<img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">'
FAVICON_TAG = f'<link rel="icon" type="image/jpeg" href="{KYOKO_LOGO_DATA_URI}">'
GOOGLE_FONTS_TAG = (
    '<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>'
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/gh/devchauhann/fonts@v1.1.0/cdn/v1/css/all.css">'
)

NAV_ITEMS = [
    ("home", "/", "Home", "home"),
    ("dashboard", "/dashboard", "Transfers", "activity"),
    ("upload", "/upload", "Upload", "upload-drop"),
    ("history", "/history", "Library", "clock"),
    ("settings", "/settings", "Settings", "sliders"),
    ("help", "/help", "Help", "circle-help"),
]


def _json_script(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def _render_app_sidebar(active):
    cur = ' aria-current="page"'
    links = [
        ("dashboard", "/dashboard", "Transfers", "activity", '<span class="sb-count" id="sbActiveCount" hidden>0</span>'),
        ("upload", "/upload", "Upload", "upload-drop", ""),
        ("history", "/history", "Library", "clock", ""),
        ("settings", "/settings", "Settings", "sliders", ""),
    ]
    nav_html = "".join(
        f'<a href="{href}" class="sb-item{" active" if active == key else ""}" '
        f'data-route="{href}"{cur if active == key else ""}>'
        f'{icon(ico, 16)}<span class="sb-label">{label}</span>{extra}</a>'
        for key, href, label, ico, extra in links
    )
    return f"""
<button type="button" class="icon-btn sb-mobile-btn" id="sbMobileToggle" aria-label="Open navigation" aria-expanded="false" aria-controls="appSidebar">
  {icon("sidebar", 18)}
</button>
<div class="scrim" id="navScrim"></div>
<aside class="sidebar" id="appSidebar" aria-label="Primary navigation">
  <div class="sb-head">
    <button type="button" class="icon-btn sb-toggle" id="sbToggle" aria-label="Collapse sidebar" aria-expanded="true" aria-controls="appSidebar" title="Toggle sidebar ([)">
      {icon("sidebar", 17)}
    </button>
    <a href="/" class="sb-brand" aria-label="KYOKO Home">
      {BRAND_SVG}
      <span class="sb-wordmark">KYOKO</span>
    </a>
  </div>
  <nav class="sb-nav" aria-label="Workspace">
    <button type="button" class="sb-item sb-item-primary" id="sbNewTransfer">
      {icon("plus", 16)}
      <span class="sb-label">New transfer</span>
    </button>
    <button type="button" class="sb-item" id="sbSearch" data-action="open-search">
      {icon("search", 16)}
      <span class="sb-label">Search</span>
      <kbd class="sb-kbd">⌘K</kbd>
    </button>
    {nav_html}
  </nav>
  <div class="sb-section" id="sbRecentsWrap">
    <div class="sb-section-head"><span>Recent transfers</span></div>
    <ul class="sb-recents" id="sbRecentsList" role="list"></ul>
  </div>
  <div class="sb-foot">
    <a href="/settings" class="sb-status-pill" id="sbStatusLink" title="Open Engine &amp; Network settings">
      <span class="status-dot" id="sbConnDot" data-state="ok"></span>
      <span class="sb-label sb-status-text" id="sbStatusText">Local Hub</span>
    </a>
    <div class="sb-foot-actions">
      <a href="/help" class="icon-btn sm" aria-label="Help center" title="Help">{icon("circle-help", 16)}</a>
    </div>
  </div>
</aside>"""


def _render_home_nav():
    return f"""
<header class="home-nav" id="homeNav">
  <div class="home-nav-inner">
    <a href="/" class="home-nav-brand" aria-label="KYOKO Home">
      {BRAND_SVG}
      <span>KYOKO</span>
    </a>
    <nav class="home-nav-links" aria-label="Primary">
      <a href="/dashboard">Hub</a>
      <a href="/upload">Upload</a>
      <a href="/history">Library</a>
      <a href="/help">Help</a>
    </nav>
    <div class="home-nav-right">
      <a href="/dashboard" class="btn primary home-nav-cta">Open Hub</a>
    </div>
  </div>
</header>"""


def _render_docs_nav(active):
    label = "KYOKO Support" if active == "help" else "KYOKO"
    return f"""
<header class="docs-topbar">
  <div class="docs-topbar-inner">
    <div class="docs-topbar-l">
      <a href="/" class="docs-back">{icon("chevron-left", 15)}<span>Back to Kyoko</span></a>
      <span class="docs-sep" aria-hidden="true">/</span>
      <span class="docs-brand-tag">{label}</span>
    </div>
    <div class="docs-topbar-r">
      <a href="/dashboard" class="btn sm ghost">Open Hub</a>
      <button type="button" class="btn sm docs-search-btn" id="docsSearchBtn" aria-label="Search">
        {icon("search", 14)}<span>Search</span><kbd>⌘K</kbd>
      </button>
    </div>
  </div>
</header>"""


def render_header(active, standalone=True, right_html=""):
    if not standalone:
        return ""
    if active in APP_ROUTES:
        return '<a class="skip-link" href="#mainContent">Skip to content</a>'
    if active == "home":
        return '<a class="skip-link" href="#mainContent">Skip to content</a>' + _render_home_nav()
    return '<a class="skip-link" href="#mainContent">Skip to content</a>' + _render_docs_nav(active)


def render_footer(active, standalone=True):
    if not standalone:
        return ""
    if active in APP_ROUTES:
        return ""
    if active == "home":
        return f"""
<footer class="home-foot page-foot">
  <div class="home-foot-inner">
    <div class="home-foot-cols">
      <div class="home-foot-col home-foot-brandcol">
        <div class="home-foot-wordmark">{BRAND_SVG}<span>KYOKO</span></div>
        <p class="home-foot-copy">Local-first BitTorrent &amp; WebRTC transfer workspace. Zero telemetry, loopback-only API.</p>
        <div class="home-foot-legal-copy">&copy; 2026 KYOKO</div>
      </div>
      <div class="home-foot-col">
        <h4>Workspace</h4>
        <ul>
          <li><a href="/dashboard">Transfer Hub</a></li>
          <li><a href="/upload">Upload</a></li>
          <li><a href="/history">Library</a></li>
          <li><a href="/settings">Settings</a></li>
        </ul>
      </div>
      <div class="home-foot-col">
        <h4>Help &amp; Docs</h4>
        <ul>
          <li><a href="/help">Help center</a></li>
          <li><a href="/settings#sec-shortcuts">Keyboard shortcuts</a></li>
          <li><a href="/help#extension">Browser extension</a></li>
          <li><a href="/help#colab">Google Colab guide</a></li>
        </ul>
      </div>
      <div class="home-foot-col">
        <h4>Legal &amp; Privacy</h4>
        <ul>
          <li><a href="/terms">Terms of service</a></li>
          <li><a href="/privacy">Privacy policy</a></li>
          <li><a href="/security">Security architecture</a></li>
          <li><button type="button" data-open-cookies>Privacy choices</button></li>
        </ul>
      </div>
    </div>
  </div>
</footer>"""
    return (
        '<footer class="docs-foot">'
        '<div class="docs-foot-inner">'
        '<span class="docs-foot-brand">KYOKO</span>'
        '<nav class="docs-foot-links" aria-label="Legal and support">'
        '<a href="/privacy">Privacy</a>'
        '<a href="/terms">Terms</a>'
        '<a href="/security">Security</a>'
        '<a href="/help">Help</a>'
        '<button type="button" data-open-cookies>Privacy choices</button>'
        '</nav>'
        '</div>'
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
    is_dark_init = theme == "dark"
    html_attrs = ' class="dark" data-theme="dark"' if is_dark_init else ' data-theme="light"'
    theme_color = "#141413" if is_dark_init else "#faf9f5"
    init = (
        "(function(){var t=%s;var d=t==='dark'||(t==='system'&&window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches);"
        "document.documentElement.classList.toggle('dark',!!d);"
        "document.documentElement.setAttribute('data-theme',d?'dark':'light');})();" % json.dumps(theme)
    )
    body_cls = ("surface-app " if surface_app else "") + (page_class or "")
    icons_json = _json_script(icon_json_map(JS_ICON_NAMES))
    doc_title = "Kyoko" if active == "home" or not title else f"Kyoko - {html_lib.escape(title)}"

    if standalone and active in APP_ROUTES:
        shell_html = (
            f'{render_header(active, standalone, right_html)}'
            f'<div class="app-shell" id="appShell" data-sidebar="open">'
            f'{_render_app_sidebar(active)}'
            f'<main class="app-main" id="mainContent">{body}</main>'
            f'</div>'
        )
    else:
        main_cls = "main"
        if standalone and active == "home":
            main_cls = "main home-main"
        elif standalone:
            main_cls = "main docs-main"
        shell_html = (
            f'<div class="app">'
            f'{render_header(active, standalone, right_html)}'
            f'<main class="{main_cls}" id="mainContent">'
            f'{body}'
            f'{render_footer(active, standalone)}'
            f'</main>'
            f'</div>'
        )

    return f"""<!doctype html>
<html lang="en"{html_attrs}>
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
{shell_html}
<div id="toasts" class="toast-container" aria-live="polite"></div>
<script>window.KYOKO={_json_script(cfg)};window.ICONS={icons_json};</script>
<script>{CORE_JS}</script>
<script>
{script}
</script>
</body>
</html>"""
