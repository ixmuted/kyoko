# kyoko/ui_tokens.py — Shared page shell & chrome separation for KYOKO:
# collapsible left sidebar (New transfer, Workstation, Upload, Library, Settings, live recents) for app routes,
# editorial top nav for the home page, a slim support bar for Help & Legal, and one centered minimal footer.

import json
import html as html_lib

from kyoko.assets import KYOKO_LOGO_DATA_URI
from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon, icon_json_map
from kyoko.ui_css import CSS, UI_CSS, UI_TOKENS_CSS
from kyoko.ui_js import CORE_JS
from kyoko.android_mode import is_android_mode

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
    "workstation", "library", "package", "list-checks", "eraser", "arrow-up-down", "inbox", "square", "disc",
    "filter", "sprout", "queue", "check-all", "check-square", "radio-tower", "hard-drive",
    "sort-lines", "more-vertical", "sparkles", "arrow-left", "workstation-android", "library-android",
]

APP_ROUTES = ("dashboard", "upload", "history", "settings")
DOCS_ROUTES = ("help", "privacy", "terms", "cookies", "security", "not_found")

BRAND_SVG = f'<img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">'
FAVICON_TAG = f'<link rel="icon" type="image/jpeg" href="{KYOKO_LOGO_DATA_URI}">'
GOOGLE_FONTS_TAG = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700'
    '&family=JetBrains+Mono:wght@400;500&family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;0,6..72,600;1,6..72,400&display=swap">'
)

NAV_ITEMS = [
    ("dashboard", "/workstation", "Workstation", "workstation", "G W"),
    ("upload", "/upload", "Upload", "upload", "G U"),
    ("history", "/history", "Library", "library", "G L"),
    ("settings", "/settings", "Settings", "settings", "G S"),
]


def _json_script(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\\/")


def _render_sidebar(active):
    cur_attr = ' aria-current="page"'
    active_badge = '<span class="sb-count" id="sbActiveCount" hidden>0</span>'
    nav_links = "".join(
        f'<a class="sb-item{" active" if active == key else ""}" href="{href}" data-route="{href}" data-tip="{label}" data-kbd="{kbd}"'
        f'{cur_attr if active == key else ""}>{icon(ico, 17)}<span class="sb-label">{label}</span>'
        f'<span class="sb-kbd" aria-hidden="true">{kbd}</span>'
        f'{active_badge if key == "dashboard" else ""}</a>'
        for key, href, label, ico, kbd in NAV_ITEMS
    )
    return f"""
<div class="scrim" id="navScrim"></div>
<aside class="sidebar" id="appSidebar" aria-label="Primary navigation">
  <div class="sb-head">
    <a href="/" class="sb-brand" aria-label="KYOKO Home">{BRAND_SVG}<span class="sb-wordmark">KYOKO</span></a>
    <button type="button" class="icon-btn sb-toggle" id="sbToggle" aria-label="Collapse sidebar" aria-expanded="true" aria-controls="appSidebar" data-tip="Toggle sidebar" data-kbd="[">
      {icon("sidebar", 17)}
    </button>
  </div>
  <div class="sb-cta">
    <button type="button" class="sb-item sb-item-primary" id="sbNewTransfer" data-tip="New transfer" data-kbd="N">
      <span class="sb-plus">{icon("plus", 15)}</span><span class="sb-label">New transfer</span><span class="sb-kbd" aria-hidden="true">N</span>
    </button>
  </div>
  <nav class="sb-nav" aria-label="Pages">
    <button type="button" class="sb-item" id="sbSearch" data-action="open-search" data-tip="Search" data-kbd="Ctrl+K">
      {icon("search", 17)}<span class="sb-label">Search</span><span class="sb-kbd" aria-hidden="true">Ctrl+K</span>
    </button>
    {nav_links}
  </nav>
  <div class="sb-section" id="sbRecentsWrap">
    <div class="sb-section-head">
      <span>Recents</span>
      <button type="button" class="sb-recent-filter-btn" id="sbRecentSearchBtn" aria-label="Filter recent transfers" aria-expanded="false" aria-controls="sbRecentSearchWrap">{icon("filter", 14)}</button>
    </div>
    <div class="sb-recents-search" id="sbRecentSearchWrap" data-open="false">
      {icon("search", 13)}
      <input type="text" id="sbRecentSearch" placeholder="Filter recents…" aria-label="Search recent transfers" autocomplete="off" spellcheck="false">
      <button type="button" class="search-clear-btn" id="sbRecentSearchClear" aria-label="Clear filter" hidden>{icon("x", 13)}</button>
    </div>
    <ul class="sb-recents" id="sbRecentsList" role="list"></ul>
    <a class="sb-view-all" id="sbViewAll" href="/history" hidden><span>View all</span>{icon("chevron-right", 14)}</a>
  </div>
  <div class="sb-more" aria-label="More">
    <div class="sb-more-head">More</div>
    <a class="sb-item" href="/help">{icon("circle-help", 18)}<span class="sb-label">Help center</span></a>
    <a class="sb-item" href="/security">{icon("shield-check", 18)}<span class="sb-label">Security</span></a>
    <a class="sb-item" href="/privacy">{icon("eye-off", 18)}<span class="sb-label">Privacy</span></a>
    <a class="sb-item" href="/terms">{icon("file-text", 18)}<span class="sb-label">Terms</span></a>
  </div>
  <div class="sb-foot">
    <a href="/settings" class="icon-btn sb-mobile-settings-btn" aria-label="Settings" data-tip="Settings">{icon("settings", 18)}</a>
    <a href="/settings#sec-engine" class="sb-status-pill" id="sbStatusLink" data-tip="Local engine settings">
      <span class="status-dot" id="sbConnDot" data-state="ok"></span>
      <span class="sb-status-text"><span id="sbStatusText">Local</span><small id="sbSpeed">Idle</small></span>
    </a>
    <button type="button" class="sb-fab" id="sbNewFab" aria-label="New transfer">{icon("plus", 20)}</button>
    <div class="sb-foot-actions">
      <a href="/help" class="icon-btn" aria-label="Help center" data-tip="Help center" data-kbd="?">{icon("circle-help", 17)}</a>
    </div>
  </div>
</aside>"""


def _render_android_mobile_bar(active="dashboard"):
    if active == "dashboard":
        return f"""
<header class="mobile-bar" data-route-active="dashboard">
  <a href="/workstation" class="mb-left-brand" aria-label="KYOKO Workstation">{BRAND_SVG}<span class="sb-wordmark">Kyoko</span></a>
  <div class="mb-right-group">
    <div class="mb-joined-pill">
      <button type="button" class="mb-pill-btn" id="mbSearch" aria-label="Search torrents">{icon("search", 18)}</button>
      <span class="mb-joined-sep" aria-hidden="true"></span>
      <button type="button" class="mb-pill-btn" id="mbNew" aria-label="New transfer">{icon("plus", 19)}</button>
    </div>
    <div class="ky-kebab" id="mbWsMenuWrap">
      <button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="mbWsMenu" aria-label="Queue options" aria-haspopup="menu" aria-expanded="false">{icon("more-vertical", 18)}</button>
      <div class="ky-kebab-menu" role="menu" id="mbWsMenuList" hidden>
        <div class="ky-menu-header">Queue order</div>
        <button type="button" class="ky-dd-opt is-active" role="menuitem" data-ws-sort="queue"><span>Queue order</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        <button type="button" class="ky-dd-opt" role="menuitem" data-ws-sort="added_desc"><span>Newest added</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        <button type="button" class="ky-dd-opt" role="menuitem" data-ws-sort="speed_desc"><span>Fastest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        <button type="button" class="ky-dd-opt" role="menuitem" data-ws-sort="name"><span>Name (A-Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        <button type="button" class="ky-dd-opt" role="menuitem" data-ws-sort="progress"><span>Progress</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        <button type="button" class="ky-dd-opt" role="menuitem" data-ws-sort="size"><span>Size</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        <div class="ky-menu-sep"></div>
        <button type="button" class="ky-kebab-item" role="menuitem" data-ws-qact="pause_all">{icon("pause", 16)}<span>Pause all</span></button>
        <button type="button" class="ky-kebab-item" role="menuitem" data-ws-qact="resume_all">{icon("play", 16)}<span>Resume all</span></button>
        <button type="button" class="ky-kebab-item" role="menuitem" data-ws-qact="select_mode">{icon("check-square", 16)}<span>Select transfers</span></button>
        <div class="ky-menu-sep"></div>
        <button type="button" class="ky-kebab-item is-danger" role="menuitem" data-ws-qact="clear_done">{icon("trash", 16)}<span>Clear completed</span></button>
      </div>
    </div>
  </div>
</header>"""
    if active == "upload":
        return f"""
<header class="mobile-bar" data-route-active="upload">
  <span class="mb-page-title">Upload</span>
  <button type="button" class="icon-btn mb-circle-btn" id="mbCreateTorrent" aria-label="Create torrent">{icon("plus", 20)}</button>
</header>"""
    if active == "history":
        return f"""
<header class="mobile-bar" data-route-active="history">
  <div class="mb-search-pill">
    {icon("search", 16)}
    <input type="search" id="hSearch" placeholder="Search library" autocomplete="off" aria-label="Search library">
  </div>
  <div class="ky-kebab" id="hSortWrap">
    <button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="hSortBtn" aria-label="Sort library" aria-haspopup="menu" aria-expanded="false">{icon("sort-lines", 18)}</button>
    <div class="ky-kebab-menu" role="menu" id="hSortMenu" hidden>
      <div class="ky-menu-header">Sort library</div>
      <button type="button" class="ky-dd-opt is-active" role="menuitem" data-h-sort="added_desc"><span>Newest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
      <button type="button" class="ky-dd-opt" role="menuitem" data-h-sort="added_asc"><span>Oldest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
      <button type="button" class="ky-dd-opt" role="menuitem" data-h-sort="name"><span>Name (A-Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
      <button type="button" class="ky-dd-opt" role="menuitem" data-h-sort="size_desc"><span>Largest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
      <div class="ky-menu-sep"></div>
      <button type="button" class="ky-kebab-item is-danger" role="menuitem" id="hClear" disabled aria-disabled="true">{icon("trash", 16)}<span>Clear history</span></button>
    </div>
  </div>
</header>"""
    # settings
    return f"""
<header class="mobile-bar" data-route-active="settings">
  <div class="mb-right-group">
    <button type="button" class="icon-btn mb-circle-btn set-mobile-back" id="mbBack" aria-label="Back to settings">{icon("arrow-left", 18)}</button>
    <span class="mb-page-title" id="mbTitle">Settings</span>
  </div>
  <button type="button" class="icon-btn mb-circle-btn" id="mbSetSearch" aria-label="Search settings">{icon("search", 18)}</button>
</header>"""


def _render_mobile_bar(active="dashboard"):
    if is_android_mode():
        return _render_android_mobile_bar(active)
    """Phone top bar: menu circle, page title, and page-specific circle actions (all equal size)."""
    menu_svg = (
        '<svg class="ico" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" aria-hidden="true"><line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="14" y2="15"/></svg>'
    )
    menu = f'<button type="button" class="icon-btn mb-circle-btn" id="mobileSbToggle" aria-label="Open navigation" aria-controls="appSidebar">{menu_svg}</button>'
    back = ""
    actions = ""

    def circle(cid, ico, label, proxy="", cls=""):
        px = f' data-proxy="{proxy}"' if proxy else ""
        return (f'<button type="button" class="icon-btn mb-circle-btn{cls}" id="{cid}" aria-label="{label}"{px}>'
                f'{icon(ico, 20)}</button>')

    if active == "dashboard":
        title = f'<a href="/workstation" class="mb-title mb-brand" aria-label="KYOKO Workstation">{BRAND_SVG}<span class="sb-wordmark">KYOKO</span></a>'
        actions = (circle("mbSearch", "search", "Search torrents", "#btnSearch")
                   + circle("mbNew", "plus", "New transfer"))
    elif active == "history":
        title = '<span class="mb-title" id="mbTitle">Library</span>'
        actions = (circle("mbSelect", "list-checks", "Select entries", "#hSelectMode")
                   + circle("mbClear", "eraser", "Clear history", "#hClear", " is-danger"))
    elif active == "settings":
        back = f'<button type="button" class="icon-btn mb-circle-btn mb-back" id="mbBack" aria-label="Back to settings">{icon("chevron-left", 20)}</button>'
        title = '<span class="mb-title" id="mbTitle" data-root-title="Settings">Settings</span>'
        actions = f'<a href="/help" class="icon-btn mb-circle-btn" id="mbHelp" aria-label="Help and info">{icon("info", 19)}</a>'
    else:
        title = f'<span class="mb-title" id="mbTitle">{html_lib.escape({"upload": "Upload"}.get(active, "KYOKO"))}</span>'
    return f"""
<header class="mobile-bar" data-route-active="{html_lib.escape(active)}">
  {menu}{back}
  {title}
  <div class="mb-actions">{actions}</div>
</header>"""


def _render_home_nav():
    return f"""
<header class="home-nav" id="homeNav">
  <div class="home-nav-in">
    <a href="/" class="home-brand" aria-label="KYOKO Home">{BRAND_SVG}<span class="sb-wordmark">KYOKO</span></a>
  </div>
</header>"""


def _render_docs_topbar(active):
    if is_android_mode():
        titles = {"help": "Help", "privacy": "Privacy Policy", "terms": "Terms of Service", "security": "Security", "cookies": "Cookie Choices", "not_found": "Not Found"}
        title_txt = titles.get(active, "Help")
        return f"""
<header class="doc-util-bar">
  <button type="button" class="icon-btn mb-circle-btn" id="docBackBtn" aria-label="Back">{icon("arrow-left", 18)}</button>
  <span class="doc-topbar-title">{html_lib.escape(title_txt)}</span>
  <div class="ky-kebab" id="docSwitchWrap">
    <button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="docSwitchBtn" aria-label="Switch page" aria-haspopup="menu" aria-expanded="false">{icon("more-vertical", 18)}</button>
    <div class="ky-kebab-menu" role="menu" hidden>
      <a class="ky-kebab-item" role="menuitem" href="/help">{icon("help-circle", 16)}<span>Help &amp; Documentation</span></a>
      <a class="ky-kebab-item" role="menuitem" href="/terms">{icon("file-text", 16)}<span>Terms of Service</span></a>
      <a class="ky-kebab-item" role="menuitem" href="/privacy">{icon("shield", 16)}<span>Privacy Policy</span></a>
      <a class="ky-kebab-item" role="menuitem" href="/security">{icon("shield-check", 16)}<span>Security</span></a>
    </div>
  </div>
</header>"""
    sub = "Support" if active in ("help", "not_found") else "Legal"
    nav = "".join(
        '<a href="' + h + ('" class="active">' if active == k else '">') + t + "</a>"
        for h, t, k in (("/help", "Help", "help"), ("/privacy", "Privacy", "privacy"),
                        ("/terms", "Terms", "terms"), ("/security", "Security", "security"))
    )
    return f"""
<header class="doc-util-bar">
  <div class="doc-util-left">
    <a href="/" class="doc-brand" aria-label="KYOKO Home">{BRAND_SVG}<span class="sb-wordmark">KYOKO</span><span class="doc-brand-sub">{sub}</span></a>
  </div>
  <nav class="doc-nav" aria-label="Documentation">{nav}</nav>
  <div class="doc-util-right"><a href="/workstation" class="btn primary sm">Open Workstation</a></div>
</header>"""


def render_header(active, standalone=True, right_html=""):
    if not standalone:
        return ""
    skip = '<a class="skip-link" href="#mainContent">Skip to content</a>'
    if active == "home":
        return skip + _render_home_nav()
    if active in APP_ROUTES:
        return skip
    return skip + _render_docs_topbar(active)


def render_footer(active, standalone=True):
    if not standalone or active in APP_ROUTES:
        return ""
    return (
        '<footer class="page-foot">'
        '<nav class="foot-links" aria-label="Footer">'
        '<a href="/privacy">Privacy</a><a href="/terms">Terms</a><a href="/security">Security</a><a href="/help">Help</a>'
        '<button type="button" class="link-btn" data-open-cookies>Cookie choices</button>'
        '</nav>'
        '<div>&copy; 2026 Kyoko &middot; Open source</div>'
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
            "notify_on_complete", "notify_on_error", "notify_on_upload", "notify_toasts", "notify_sound",
            "notify_custom_sound_name", "notify_custom_sound_b64", "notify_browser_desktop",
            "show_saved_path_on_cards", "card_detail_level", "start_paused", "sequential",
            "min_seeders_default", "show_save_to_device_btn", "categories", "custom_search_urls",
            "webtorrent_enabled", "webtorrent_fallback", "torrent_engine_mode", "search_source_default",
            "drive_auto_sync", "drive_folder", "auto_update_check", "auto_update_install",
        )},
    }
    resolved = "light" if theme == "light" else "dark"
    android = is_android_mode()
    ui_font = s.get("ui_font", "serif" if android else "sans")
    if ui_font not in ("serif", "sans", "system"):
        ui_font = "serif" if android else "sans"
    if android:
        html_attrs = f' data-theme="{resolved}" data-font="{ui_font}" class="{resolved} is-android-app"'
        theme_color = "#0B0B0B" if resolved == "dark" else "#F5F4F0"
    else:
        html_attrs = f' data-theme="{resolved}" class="{resolved}"'
        theme_color = "#262624" if resolved == "dark" else "#FAF9F5"
    init = (
        "(function(){var t=%s,r=t;if(t==='system'&&window.matchMedia){"
        "r=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark';}"
        "var d=document.documentElement;d.setAttribute('data-theme',r);"
        "d.classList.toggle('dark',r==='dark');d.classList.toggle('light',r==='light');try{if(localStorage.getItem('kyoko_sb_collapsed')==='1'){d.setAttribute('data-sb-init','collapsed');d.setAttribute('data-no-anim','1');}}catch(e){}})();" % json.dumps(theme)
    )
    body_cls = ("surface-app " if surface_app else "") + (page_class or "")
    icons_json = _json_script(icon_json_map(JS_ICON_NAMES))
    doc_title = "Kyoko" if active == "home" or not title else f"Kyoko - {html_lib.escape(title)}"

    if standalone and active in APP_ROUTES and android:
        dock_tabs = [
            ("dashboard", "/workstation", "Workstation", "workstation-android", "workstation-filled"),
            ("upload", "/upload", "Upload", "upload", "upload-filled"),
            ("history", "/history", "Library", "library-android", "library-filled"),
            ("settings", "/settings", "Settings", "settings", "settings-filled"),
        ]
        cur_dock = ' aria-current="page"'
        dock_html = (
            '<nav class="mobile-dock" id="mobileDock" aria-label="Mobile navigation">'
            + "".join(
                f'<a class="mdock-item{" active" if active == k else ""}" href="{href}" aria-label="{lbl}"'
                f'{cur_dock if active == k else ""}>'
                f'<span class="mdock-ico">'
                f'<span class="ico-line">{icon(ico_line, 22)}</span>'
                f'<span class="ico-fill">{icon(ico_fill, 22)}</span>'
                f'</span></a>'
                for k, href, lbl, ico_line, ico_fill in dock_tabs
            )
            + '</nav>'
        )
        shell_html = (
            f'{render_header(active, standalone, right_html)}'
            f'<div class="app-shell" id="appShell">'
            f'<main class="app-main" id="mainContent">{_render_mobile_bar(active)}<div class="android-sheet">{body}</div></main>'
            f'{dock_html}'
            f'</div>'
        )
    elif standalone and active in APP_ROUTES:
        dock_links = []
        for k, href, lbl, ico, _kbd in NAV_ITEMS:
            on = active == k
            cur = ' aria-current="page"' if on else ""
            badge = '<span class="mdock-badge" id="mdockActive" hidden>0</span>' if k == "dashboard" else ""
            dock_links.append(
                f'<a class="mdock-item{" active" if on else ""}" href="{href}" data-route="{href}"{cur}>'
                f'<span class="mdock-ico">{icon(ico, 22)}</span><span class="mdock-lbl">{lbl}</span>{badge}</a>'
            )
        dock_html = (
            '<nav class="mobile-dock" id="mobileDock" aria-label="Mobile navigation">'
            + "".join(dock_links) + '</nav>'
        )
        shell_html = (
            f'{render_header(active, standalone, right_html)}'
            f'<div class="app-shell" id="appShell" data-sidebar="open">'
            f'{_render_sidebar(active)}'
            f'<main class="app-main" id="mainContent">{_render_mobile_bar(active)}{body}</main>'
            f'{dock_html}'
            f'</div>'
        )
    else:
        shell_html = (
            f'<div class="app">'
            f'{render_header(active, standalone, right_html)}'
            f'<main class="main" id="mainContent">{body}{render_footer(active, standalone)}</main>'
            f'</div>'
        )

    return f"""<!doctype html>
<html lang="en"{html_attrs}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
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
