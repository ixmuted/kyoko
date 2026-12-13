# kyoko/ui_tokens.py — Page shell shared by every Kyoko page (Krix-style frame):
# fixed top bar, hamburger dropdown menu (pages + Help), centred footer (Privacy / Terms / Help).

import json
import html as html_lib
import urllib.parse

from kyoko.config import CONFIG, IN_COLAB
from kyoko.ui_icons import icon, icon_json_map, LUCIDE
from kyoko.ui_css import CSS
from kyoko.ui_js import CORE_JS

# Icons available to client-side templates through window.I(name, size)
JS_ICON_NAMES = [
    "x", "check", "plus", "info", "triangle-alert", "circle-check", "circle-x", "chevron-down", "chevron-up",
    "chevron-left", "chevron-right", "ellipsis-vertical", "pause", "play", "trash-2", "folder", "folder-open",
    "folder-up", "folder-plus", "file", "file-text", "file-video", "file-audio", "file-image", "file-archive",
    "download", "upload", "copy", "refresh-cw", "arrow-up", "arrow-down", "zap", "scan-search", "hard-drive-download",
    "sliders-horizontal", "magnet", "search", "tag", "link", "globe", "clipboard-paste", "cloud-upload", "cloud",
    "cloud-check", "cloud-sync", "history", "rotate-ccw", "circle-dot", "files", "eye", "key-round", "save",
    "fingerprint", "calendar", "hourglass", "shield-check", "list",
]

_MAGNET = LUCIDE["magnet"]
BRAND_SVG = (
    '<svg viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="8" fill="#c6613f"/>'
    f'<g transform="translate(4 4)" fill="none" stroke="#fff" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{_MAGNET}</g></svg>'
)
FAVICON_TAG = '<link rel="icon" type="image/svg+xml" href="data:image/svg+xml,' + urllib.parse.quote(BRAND_SVG.replace("aria-hidden=\"true\"", "xmlns=\"http://www.w3.org/2000/svg\"")) + '">'

NAV_ITEMS = [
    ("home", "/", "Home", "home"),
    ("dashboard", "/dashboard", "Dashboard", "activity"),
    ("upload", "/upload", "Upload", "cloud-upload"),
    ("history", "/history", "History", "history"),
    ("settings", "/settings", "Settings", "settings"),
    ("help", "/help", "Help", "circle-help"),
]


def _json_script(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def render_header(active, standalone=True, right_html=""):
    if not standalone:
        return ""
    links = "".join(
        f'<a class="sb-link{" active" if active == key else ""}" href="{href}"{" aria-current=\"page\"" if active == key else ""}>{icon(ico, 18)}<span>{label}</span></a>'
        for key, href, label, ico in NAV_ITEMS
    )
    if not right_html:
        right_html = f'<a class="icon-btn" href="/dashboard?search=1" aria-label="Search torrents" title="Search torrents">{icon("search", 19)}</a>'
    return f"""
<aside class="sidebar" id="appSidebar" aria-label="Primary"><nav class="sb-nav">{links}</nav></aside>
<div class="scrim" onclick="toggleNav(false)"></div>
<header class="topbar">
  <div class="tb-side"><button type="button" id="navToggle" class="icon-btn topbar-menu-btn" onclick="toggleNav()" aria-label="Open menu" aria-expanded="false" aria-controls="appSidebar"><span class="icon-menu">{icon("menu", 21)}</span><span class="icon-close">{icon("x", 21)}</span></button></div>
  <a href="/" class="sb-brand">{BRAND_SVG}<span>Kyoko</span></a>
  <div class="tb-side right">{right_html}</div>
</header>"""


def render_footer(standalone=True):
    if not standalone:
        return ""
    return '<footer class="page-foot"><a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/help">Help</a></footer>'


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
            "notify_on_complete", "notify_on_error", "notify_toasts", "notify_sound", "notify_browser_desktop",
            "show_saved_path_on_cards", "card_detail_level", "start_paused", "sequential", "min_seeders_default",
            "show_save_to_device_btn", "categories", "custom_search_urls",
        )},
    }
    html_cls = ' class="dark"' if theme == "dark" else ""
    init = (
        "(function(){var t=%s;if(t==='system'&&window.matchMedia&&matchMedia('(prefers-color-scheme: dark)').matches)"
        "document.documentElement.classList.add('dark');})();" % json.dumps(theme)
    )
    body_cls = ("surface-app " if surface_app else "") + (page_class or "")
    icons_json = _json_script(icon_json_map(JS_ICON_NAMES))
    return f"""<!doctype html>
<html lang="en"{html_cls}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html_lib.escape(title)} · Kyoko</title>
{FAVICON_TAG}
<style>{CSS}</style>
<script>{init}</script>
{head_extra}
</head>
<body class="{body_cls.strip()}" data-page="{html_lib.escape(active)}">
<div class="app">
{render_header(active, standalone, right_html)}
<main class="main">
{body}
{render_footer(standalone)}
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
