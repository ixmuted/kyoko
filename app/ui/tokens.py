import json
import secrets
import html as html_lib

from app.ui.assets import KYOKO_LOGO_DATA_URI
from app.core.config import IN_COLAB
from app.ui.assets import icon, icon_json_map
from app.ui.styles.bundle import CSS, UI_CSS, UI_TOKENS_CSS
from app.ui.scripts.core import CORE_JS as _RAW_CORE_JS
from app.ui.scripts.recents_cache import apply_recents_cache_patch
from app.ui.scripts.notify_limits import NOTIFY_LIMITS_CSS, NOTIFY_LIMITS_JS

CORE_JS = apply_recents_cache_patch(_RAW_CORE_JS)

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
    "sort-lines", "more-vertical", "sparkles", "arrow-left", "refresh", "trash", "sliders", "help-circle", "shield",
    "force-start", "force-restart", "radio", "share-2", "port-forward", "peer-exchange",
]

APP_ROUTES = ("dashboard", "upload", "history", "settings")
DOCS_ROUTES = ("help", "privacy", "terms", "cookies", "security", "info", "not_found")

BRAND_SVG = f'<img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">'
MOBILE_BRAND_SVG = f'<picture class="brand-pic"><img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO"></picture>'
FAVICON_TAG = f'<link rel="icon" type="image/svg+xml" href="{KYOKO_LOGO_DATA_URI}">'
_GOOGLE_FONTS_URL = (
    'https://fonts.googleapis.com/css2?'
    'family=Bricolage+Grotesque:opsz,wght@12..96,500;600;700'
    '&family=DM+Sans:ital,opsz,wght@0,9..40,400;0,9..40,500;0,9..40,600;0,9..40,700;1,9..40,400'
    '&family=Fraunces:ital,opsz,wght@0,9..144,400;0,9..144,500;0,9..144,600;1,9..144,400'
    '&family=IBM+Plex+Mono:wght@400;500;600'
    '&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap'
)
GOOGLE_FONTS_TAG = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
    '<script>(function(){try{var l=document.createElement("link");l.rel="stylesheet";l.href="'
    + _GOOGLE_FONTS_URL
    + '";document.head.appendChild(l);}catch(e){}})();</script>'
    '<noscript><link rel="stylesheet" href="' + _GOOGLE_FONTS_URL + '"></noscript>'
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
      <input type="text" id="sbRecentSearch" placeholder="Filter recents" aria-label="Search recent transfers" autocomplete="off" spellcheck="false">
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
    <a href="/settings#sec-engine" class="sb-status-pill" id="sbStatusLink" data-tip="Your Desktop engine settings">
      <span class="sb-conn-ico" id="sbConnDot" data-state="ok" aria-hidden="true">{icon("monitor", 16)}</span>
      <span class="sb-status-text"><span id="sbStatusText">Your Desktop</span><small id="sbSpeed">Idle</small></span>
    </a>
    <div class="sb-foot-actions">
      <a href="/help" class="icon-btn" aria-label="Help center" data-tip="Help center" data-kbd="?">{icon("circle-help", 17)}</a>
    </div>
  </div>
</aside>"""

def _kebab_item(label, ico, attrs, cls=""):
    return (f'<button type="button" class="ky-kebab-item{cls}" role="menuitem" {attrs}>'
            f'{icon(ico, 20)}<span class="ky-item-label">{label}</span>'
            f'<span class="ky-dd-check">{icon("check", 16)}</span></button>')

def _ws_menu_html():
    """Mobile Workstation kebab popover (Claude pattern): Pause, Resume, Select transfers, Clear."""
    acts = (
        _kebab_item("Pause", "pause", 'data-qact="pause_all" disabled aria-disabled="true"', " is-disabled")
        + _kebab_item("Resume", "play", 'data-qact="resume_all" disabled aria-disabled="true"', " is-disabled")
        + _kebab_item("Select", "list-checks", 'data-qact="select_mode" disabled aria-disabled="true"', " is-disabled")
    )
    clear_item = _kebab_item("Clear", "trash", 'data-qact="clear_done" disabled aria-disabled="true"', " is-danger is-disabled")
    return (
        '<div class="ky-kebab" id="mbWsMenuWrap">'
        f'<button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="mbWsMenu" aria-haspopup="menu" aria-expanded="false" aria-label="Transfer options">{icon("more-vertical", 20)}</button>'
        '<div class="ky-kebab-menu" role="menu" hidden>'
        f'<div class="ky-menu-header">Transfers</div>{acts}'
        f'<div class="ky-menu-sep"></div>{clear_item}'
        '</div></div>'
    )

def _history_menu_html():
    sorts = (("added_desc", "Newest"), ("added_asc", "Oldest"), ("name", "Name"), ("size_desc", "Largest"))
    sort_items = "".join(
        _kebab_item(lbl, "arrow-up-down", f'data-hsort="{val}"', " is-active" if val == "added_desc" else "")
        for val, lbl in sorts
    )
    filters = (("all", "All", "list"), ("complete", "Completed", "circle-check"))
    filter_items = "".join(
        _kebab_item(lbl, ico, f'data-hfilter="{val}"', " is-active" if val == "all" else "")
        for val, lbl, ico in filters
    )
    return (
        '<div class="ky-kebab" id="hSortWrap">'
        f'<button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="hSortBtn" aria-haspopup="menu" aria-expanded="false" aria-label="Library options">{icon("more-vertical", 20)}</button>'
        '<div class="ky-kebab-menu" role="menu" hidden>'
        f'<div class="ky-menu-header">Sort by</div>{sort_items}'
        '<div class="ky-menu-sep"></div>'
        f'<div class="ky-menu-header">Filter</div>{filter_items}'
        '<div class="ky-menu-sep"></div>'
        f'<button type="button" class="ky-kebab-item" role="menuitem" data-hselect>{icon("list-checks", 20)}<span class="ky-item-label">Select items</span></button>'
        '<button type="button" class="ky-kebab-item is-danger" role="menuitem" id="hClear" data-hclear>'
        f'{icon("eraser", 20)}<span class="ky-item-label">Clear history</span></button>'
        '</div></div>'
    )

def _render_mobile_bar(active="dashboard"):
    """Phone top bar (Claude Android layout). No hamburger: navigation lives in the bottom dock.

    dashboard: brand | [search|add] pair + queue kebab     upload: title | + create
    history:   [search pill] [sort kebab]                   settings: title/search, or back + section title
    """
    back = ""
    actions = ""

    def circle(cid, ico, label, proxy="", cls=""):
        px = f' data-proxy="{proxy}"' if proxy else ""
        return (f'<button type="button" class="icon-btn mb-circle-btn{cls}" id="{cid}" aria-label="{label}"{px}>'
                f'{icon(ico, 20)}</button>')

    if active == "dashboard":
        title = f'<a href="/workstation" class="mb-title mb-brand" aria-label="KYOKO Workstation">{MOBILE_BRAND_SVG}<span class="sb-wordmark">Kyoko</span></a>'
        actions = ('<div class="mb-pair">' + circle("mbSearch", "search", "Search torrents", "#btnSearch")
                   + circle("mbNew", "plus", "New transfer") + '</div>' + _ws_menu_html())
    elif active == "history":
        title = '<span class="mb-title" id="mbTitle">Library</span>'
        actions = (
            '<div class="mb-pair">'
            + circle("mbHistSearch", "search", "Search library")
            + _history_menu_html()
            + '</div>'
        )
    elif active == "upload":
        title = '<span class="mb-title" id="mbTitle">Upload</span>'
        actions = ""
    elif active == "settings":
        back = f'<button type="button" class="icon-btn mb-circle-btn mb-back" id="mbBack" aria-label="Back to settings">{icon("arrow-left", 20)}</button>'
        title = '<span class="mb-title" id="mbTitle" data-root-title="Settings">Settings</span>'
        actions = circle("mbSetSearch", "search", "Search settings")
    else:
        title = f'<span class="mb-title" id="mbTitle">{html_lib.escape("KYOKO")}</span>'
    sel_bar = ""
    if active in ("dashboard", "history"):
        zip_btn = circle("mbSelZip", "file-archive", "Save selected as zip") if active == "dashboard" else ""
        del_btn = circle("mbSelDel", "trash-2", "Delete selected", cls=" is-danger")
        sel_kebab = (
            '<div class="ky-kebab mb-sel-menu" id="mbSelMenuWrap">'
            f'<button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="mbSelMenuBtn" aria-haspopup="menu" aria-expanded="false" aria-label="Selection options">{icon("more-vertical", 20)}</button>'
            '<div class="ky-kebab-menu mb-sel-pill" role="menu" hidden>'
            f'<button type="button" class="ky-kebab-item" role="menuitem" id="mbSelToggleAll">{icon("circle", 18)}<span class="ky-item-label" id="mbSelToggleLbl">Select all</span></button>'
            '</div></div>'
        )
        sel_bar = (
            '<div class="mb-sel-bar" id="mbSelBar">'
            + circle("mbSelClose", "x", "Exit selection")
            + '<span class="mb-title" id="mbSelCount">0 selected</span>'
            + '<div class="mb-actions"><div class="mb-pair">' + zip_btn + del_btn + sel_kebab + '</div></div>'
            + '</div>'
        )
    return f"""
<header class="mobile-bar" data-route-active="{html_lib.escape(active)}">
  {back}{title}
  <div class="mb-actions">{actions}</div>{sel_bar}
</header>"""

def _render_home_nav():
    return f"""
<header class="home-nav" id="homeNav">
  <div class="home-nav-in">
    <a href="/" class="home-brand" aria-label="KYOKO Home">{BRAND_SVG}<span class="sb-wordmark">KYOKO</span></a>
  </div>
</header>"""

DOC_TITLES = {"help": "Help", "privacy": "Privacy Policy", "terms": "Terms of Service", "security": "Security",
              "cookies": "Cookie choices", "info": "Info", "not_found": "Not found"}

def _render_docs_topbar(active):
    sub = "Support" if active in ("help", "not_found") else "Legal"
    pages = (("/help", "Help", "help"), ("/privacy", "Privacy", "privacy"),
             ("/terms", "Terms", "terms"), ("/security", "Security", "security"))
    nav = "".join(
        '<a href="' + h + ('" class="active">' if active == k else '">') + t + "</a>" for h, t, k in pages
    )
    switch_items = "".join(
        f'<a class="ky-kebab-item{" is-active" if active == k else ""}" role="menuitem" href="{h}">'
        f'{icon(ico, 20)}<span class="ky-item-label">{lbl}</span><span class="ky-dd-check">{icon("check", 16)}</span></a>'
        for h, lbl, k, ico in (("/help", "Help", "help", "help-circle"), ("/terms", "Terms of Service", "terms", "file-text"),
                               ("/privacy", "Privacy Policy", "privacy", "shield"), ("/security", "Security", "security", "shield-check"))
    )
    title = html_lib.escape(DOC_TITLES.get(active, "Help"))
    return f"""
<header class="doc-util-bar doc-topbar">
  <button type="button" class="icon-btn doc-back-btn" id="docBackBtn" aria-label="Back">{icon("arrow-left", 20)}</button>
  <div class="doc-util-left">
    <a href="/" class="doc-brand" aria-label="KYOKO Home">{BRAND_SVG}<span class="sb-wordmark">KYOKO</span><span class="doc-brand-sub">{sub}</span></a>
  </div>
  <span class="doc-topbar-title">{title}</span>
  <nav class="doc-nav" aria-label="Documentation">{nav}</nav>
  <div class="ky-kebab doc-switch" id="docSwitchWrap">
    <button type="button" class="icon-btn doc-switch-btn ky-kebab-trigger" id="docSwitchBtn" aria-haspopup="menu" aria-expanded="false" aria-label="Switch page">{icon("more-vertical", 20)}</button>
    <div class="ky-kebab-menu" role="menu" hidden>{switch_items}</div>
  </div>
</header>"""

def render_header(active, standalone=True, right_html=""):
    if not standalone:
        return ""
    skip = '<a class="skip-link" href="#mainContent">Skip to content</a>'
    if active == "home":
        return skip + _render_home_nav()
    if active in APP_ROUTES or active == "info":
        return skip
    return skip + _render_docs_topbar(active)

def render_footer(active, standalone=True):
    if not standalone or active in APP_ROUTES or active == "info":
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

_SERVER_SESSION_ID = secrets.token_hex(8)

def page_shell(title, active, body, script="", settings=None, token="", standalone=True,
               surface_app=True, page_class="", right_html="", head_extra=""):
    s = settings or {}
    theme = s.get("theme", "system")
    if theme not in ("dark", "light", "system"):
        theme = "system"
    ui_font = s.get("ui_font", "editorial")
    if ui_font not in ("editorial", "serif", "sans", "system", "app"):
        ui_font = "editorial"
    cfg = {
        "token": str(token or ""),
        "sessionId": _SERVER_SESSION_ID,
        "standalone": bool(standalone),
        "inColab": bool(IN_COLAB),
        "theme": theme,
        "uiFont": ui_font,
        "timeFormat": s.get("time_format", "12h"),
        "settings": {k: s.get(k) for k in (
            "notify_on_complete", "notify_on_error", "notify_on_upload", "notify_toasts", "notify_sound",
            "notify_custom_sound_name", "notify_custom_sound_b64", "notify_browser_desktop", "notify_badge",
            "show_saved_path_on_cards", "card_detail_level", "start_paused", "sequential",
            "min_seeders_default", "auto_search_as_you_type", "clear_workstation_on_complete", "show_save_to_device_btn", "categories", "custom_search_urls",
            "webtorrent_enabled", "webtorrent_fallback", "torrent_engine_mode", "search_source_default",
            "drive_auto_sync", "drive_folder", "auto_update_check", "auto_update_install",
        )},
    }
    resolved = "light" if theme == "light" else "dark"
    html_attrs = f' data-theme="{resolved}" data-font="{ui_font}" class="{resolved}"'
    theme_color = "#262624" if resolved == "dark" else "#FAF9F5"
    init = (
        "(function(){var t=%s,r=t;if(t==='system'&&window.matchMedia){"
        "r=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark';}"
        "var d=document.documentElement;d.setAttribute('data-theme',r);"
        "d.classList.toggle('dark',r==='dark');d.classList.toggle('light',r==='light');"
        "var mc=document.querySelector('meta[name=theme-color]');if(mc){var ph=window.matchMedia&&matchMedia('(max-width:899px)').matches;mc.setAttribute('content',r==='dark'?(ph?'#0B0B0B':'#262624'):(ph?'#F5F4F0':'#FAF9F5'));}"
        "try{localStorage.setItem('kyoko-font',%s);}catch(e){}"
        "try{if(/[?&]embed=1/.test(location.search||''))d.classList.add('is-embed');"
        "var m=navigator.deviceMemory,c=navigator.hardwareConcurrency,co=window.matchMedia&&matchMedia('(pointer: coarse)').matches;"
        "if(co&&((m&&m<=4)||(c&&c<=4)))d.classList.add('is-low-end');}catch(e){}"
        "try{if(localStorage.getItem('kyoko_sb_collapsed')==='1'){d.setAttribute('data-sb-init','collapsed');d.setAttribute('data-no-anim','1');}}catch(e){}"
        "try{var vt=sessionStorage.getItem('ky_vt_dir');if(vt){d.setAttribute('data-vt',vt);sessionStorage.removeItem('ky_vt_dir');}}catch(e){}})();" % (json.dumps(theme), json.dumps(ui_font))
    )
    body_cls = ("surface-app " if surface_app else "") + (page_class or "")
    icons_json = _json_script(icon_json_map(JS_ICON_NAMES))
    doc_title = "Kyoko" if active == "home" or not title else f"Kyoko - {html_lib.escape(title)}"

    if standalone and active in APP_ROUTES:
        dock_links = []
        for k, href, lbl, ico, _kbd in NAV_ITEMS:
            on = active == k
            cur = ' aria-current="page"' if on else ""
            dock_ico = "upload-nav" if k == "upload" else ico
            fill = dock_ico + "-filled"
            pill = '<span class="mdock-pill" aria-hidden="true"></span>' if on else ""
            dock_links.append(
                f'<a class="mdock-item{" active" if on else ""}" draggable="false" href="{href}" data-route="{href}" data-nav-key="{k}" aria-label="{lbl}"{cur}>'
                f'{pill}<span class="mdock-ico"><span class="ico-line">{icon(dock_ico, 22)}</span><span class="ico-fill">{icon(fill, 22)}</span></span>'
                f'<span class="mdock-lbl">{lbl}</span></a>'
            )
        dock_html = (
            '<nav class="mobile-dock" id="mobileDock" aria-label="Mobile navigation">'
            + "".join(dock_links) + '</nav>'
        )
        shell_html = (
            f'{render_header(active, standalone, right_html)}'
            f'<div class="app-shell" id="appShell" data-sidebar="open">'
            f'{_render_sidebar(active)}'
            f'<main class="app-main" id="mainContent">{_render_mobile_bar(active)}'
            f'<div class="m-sheet-shell" id="mSheetShell"><div class="m-sheet-scroll" id="mSheetScroll">{body}</div></div>'
            f'</main>'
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
<meta name="view-transition" content="same-origin">
<title>{doc_title}</title>
{FAVICON_TAG}
{GOOGLE_FONTS_TAG}
<style>{CSS}{NOTIFY_LIMITS_CSS}</style>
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
<script>{NOTIFY_LIMITS_JS}</script>
</body>
</html>"""
