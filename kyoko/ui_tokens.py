# kyoko/ui_tokens.py — Shared page shell & chrome separation for KYOKO:
# clean desktop topbar + flush 4-tab Claude mobile dock (zero sidebar),
# editorial top nav for home, and modern mobile-first doc topbar for Help & Legal.

import json
import html as html_lib

from kyoko.assets import KYOKO_LOGO_DATA_URI
from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon, icon_json_map
from kyoko.ui_css import CSS, UI_CSS, UI_TOKENS_CSS
from kyoko.ui_js import CORE_JS

JS_ICON_NAMES = [
    "x", "check", "plus", "info", "triangle-alert", "alert-triangle", "circle-check", "circle-x",
    "chevron-down", "chevron-up", "chevron-left", "chevron-right", "arrow-left", "ellipsis-vertical",
    "more-vertical", "sort-lines", "sparkles", "pause", "play", "trash-2", "trash", "folder",
    "folder-open", "folder-up", "folder-plus", "folder-page", "file", "file-text", "file-video",
    "file-audio", "file-image", "file-archive", "download", "upload", "upload-logo", "copy",
    "refresh", "refresh-cw", "arrow-up", "arrow-down", "arrow-up-custom", "zap", "scan-search",
    "hard-drive-download", "sliders", "sliders-horizontal", "magnet", "search", "tag", "link",
    "globe", "clipboard-paste", "cloud-upload", "cloud", "cloud-check", "cloud-sync", "history",
    "rotate-ccw", "circle-dot", "files", "eye", "eye-off", "key-round", "save", "fingerprint",
    "calendar", "hourglass", "shield", "shield-check", "lock", "list", "torrent", "bittorrent",
    "google-drive", "colab", "pin", "cookie", "music", "wifi-off", "bell", "volume-2", "keyboard",
    "shield-alert", "qr-code", "hash", "command", "home", "activity", "settings", "circle-help",
    "help-circle", "book", "edit", "workstation", "library", "package", "list-checks", "eraser",
    "arrow-up-down", "inbox", "square", "disc", "filter", "sprout", "queue", "check-all",
    "check-square", "radio-tower", "hard-drive",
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
    ("dashboard", "/workstation", "Workstation", "workstation", "workstation-filled"),
    ("upload", "/upload", "Upload", "upload", "upload-filled"),
    ("history", "/history", "Library", "library", "library-filled"),
    ("settings", "/settings", "Settings", "settings", "settings-filled"),
]


def _json_script(obj):
    return json.dumps(obj, separators=(",", ":")).replace("</", "<\/")


def _render_desktop_topbar(active):
    cur_attr = ' aria-current="page"'
    links = "".join(
        f'<a class="dt-link{" active" if active == key else ""}" href="{href}" data-route="{href}"'
        f'{cur_attr if active == key else ""}>{icon(ico, 16)}<span>{label}</span></a>'
        for key, href, label, ico, _fill in NAV_ITEMS
    )
    return (
        '<header class="desktop-topbar" id="desktopTopbar" aria-label="Primary navigation">'
        f'<div class="dt-left"><a href="/" class="dt-brand" aria-label="KYOKO Home">{BRAND_SVG}<span class="dt-wordmark">KYOKO</span></a></div>'
        f'<nav class="dt-nav" aria-label="Pages">{links}</nav>'
        '<div class="dt-right">'
        f'<button type="button" class="icon-btn" id="dtSearchBtn" data-action="open-search" aria-label="Search">{icon("search", 17)}</button>'
        f'<button type="button" class="btn primary sm" id="dtNewTransfer">{icon("plus", 15)}<span>New transfer</span></button>'
        '</div>'
        '</header>'
    )


def _render_mobile_bar(active="dashboard"):
    """Phone top bar without sidebar hamburger; purpose-built per route like Claude Android."""
    back = ""
    actions = ""

    def circle(cid, ico, label, proxy="", cls=""):
        px = f' data-proxy="{proxy}"' if proxy else ""
        return (
            f'<button type="button" class="icon-btn mb-circle-btn{cls}" id="{cid}" aria-label="{label}"{px}>'
            f'{icon(ico, 20)}</button>'
        )

    if active == "dashboard":
        title = f'<a href="/workstation" class="mb-title mb-brand" aria-label="KYOKO Workstation">{BRAND_SVG}<span class="sb-wordmark">Kyoko</span></a>'
        ws_menu = (
            '<div class="ky-kebab" id="mbWsMenuWrap">'
            f'<button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="mbWsMenu" aria-label="Queue sort and actions" aria-haspopup="menu" aria-expanded="false">{icon("more-vertical", 20)}</button>'
            '<div class="ky-kebab-menu" id="wsKebabMenu" role="menu" hidden>'
            '<div class="ky-menu-header">Queue order</div>'
            f'<button type="button" class="ky-dd-opt is-active" role="menuitemradio" aria-checked="true" data-ws-sort="queue"><span>Queue order</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-ws-sort="added_desc"><span>Newest added</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-ws-sort="speed_desc"><span>Fastest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-ws-sort="name"><span>Name (A–Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-ws-sort="progress"><span>Progress</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-ws-sort="size"><span>Size</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            '<div class="ky-menu-sep"></div>'
            f'<button type="button" class="ky-kebab-item" role="menuitem" data-ws-qact="pause_all">{icon("pause", 16)}<span>Pause all</span></button>'
            f'<button type="button" class="ky-kebab-item" role="menuitem" data-ws-qact="resume_all">{icon("play", 16)}<span>Resume all</span></button>'
            f'<button type="button" class="ky-kebab-item" role="menuitem" data-ws-qact="select_mode">{icon("list-checks", 16)}<span>Select transfers</span></button>'
            '<div class="ky-menu-sep"></div>'
            f'<button type="button" class="ky-kebab-item is-danger" role="menuitem" data-ws-qact="clear_done">{icon("trash", 16)}<span>Clear completed</span></button>'
            '</div></div>'
        )
        actions = (
            '<div class="mb-pair">'
            + circle("mbSearch", "search", "Search torrents", "#btnSearch")
            + circle("mbNew", "plus", "New transfer")
            + '</div>'
            + ws_menu
        )
    elif active == "upload":
        title = '<span class="mb-title" id="mbTitle">Upload</span>'
        actions = circle("mbCreateTorrent", "plus", "Create a torrent")
    elif active == "history":
        title = (
            '<div class="mb-search-pill" id="hTopSearchBox">'
            f'<span class="mb-search-ico">{icon("search", 17)}</span>'
            '<input type="search" id="hSearch" placeholder="Search library" aria-label="Search library" autocomplete="off">'
            f'<button type="button" class="search-clear-btn clear" id="hSearchClear" aria-label="Clear search">{icon("x", 15)}</button>'
            '</div>'
        )
        actions = (
            '<div class="ky-dd" id="hSortDd">'
            f'<button type="button" class="icon-btn mb-circle-btn ky-dd-trigger" id="hSortBtn" aria-label="Sort library" aria-haspopup="menu" aria-expanded="false">{icon("sort-lines", 20)}</button>'
            '<div class="ky-dd-menu" id="hSortMenu" role="menu" hidden>'
            '<div class="ky-menu-header">Sort library</div>'
            f'<button type="button" class="ky-dd-opt is-active" role="menuitemradio" aria-checked="true" data-hsort="newest"><span>Newest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-hsort="oldest"><span>Oldest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-hsort="name"><span>Name (A–Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            f'<button type="button" class="ky-dd-opt" role="menuitemradio" aria-checked="false" data-hsort="largest"><span>Largest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>'
            '<div class="ky-menu-sep"></div>'
            f'<button type="button" class="ky-kebab-item is-danger" role="menuitem" id="hClear" disabled aria-disabled="true">{icon("trash", 16)}<span>Clear history</span></button>'
            '</div></div>'
        )
    elif active == "settings":
        back = f'<button type="button" class="icon-btn mb-circle-btn mb-back" id="mbBack" aria-label="Back to settings">{icon("arrow-left", 20)}</button>'
        title = '<span class="mb-title" id="mbTitle" data-root-title="Settings">Settings</span>'
        actions = circle("mbSetSearch", "search", "Search settings", "#setSearch")
    else:
        title = '<span class="mb-title" id="mbTitle">Kyoko</span>'

    return f"""
<header class="mobile-bar" data-route-active="{html_lib.escape(active)}">
  {back}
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
    titles = {
        "help": "Help & Documentation",
        "terms": "Terms of Service",
        "privacy": "Privacy Policy",
        "security": "Security",
        "not_found": "Not Found",
    }
    page_label = titles.get(active, "Documentation")
    nav_links = (
        ("/help", "Help & Documentation", "help", "help-circle"),
        ("/terms", "Terms of Service", "terms", "file-text"),
        ("/privacy", "Privacy Policy", "privacy", "shield"),
        ("/security", "Security", "security", "shield-check"),
    )
    menu_items = "".join(
        f'<a class="ky-kebab-item{" is-active" if active == k else ""}" href="{h}">'
        f'{icon(ico, 16)}<span>{lbl}</span></a>'
        for h, lbl, k, ico in nav_links
    )
    return f"""
<header class="doc-topbar" id="docTopbar">
  <button type="button" class="icon-btn mb-circle-btn doc-back-btn" id="docBackBtn" aria-label="Go back">{icon("arrow-left", 20)}</button>
  <span class="doc-topbar-title">{html_lib.escape(page_label)}</span>
  <div class="ky-kebab" id="docSwitchWrap">
    <button type="button" class="icon-btn mb-circle-btn ky-kebab-trigger" id="docSwitchBtn" aria-label="Switch documentation page" aria-haspopup="menu" aria-expanded="false">{icon("more-vertical", 20)}</button>
    <div class="ky-kebab-menu" role="menu" hidden>
      <div class="ky-menu-header">Resources &amp; Legal</div>
      {menu_items}
    </div>
  </div>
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
    ui_font = s.get("ui_font", "serif")
    if ui_font not in ("serif", "sans", "system"):
        ui_font = "serif"
    cfg = {
        "token": str(token or ""),
        "standalone": bool(standalone),
        "inColab": bool(IN_COLAB),
        "theme": theme,
        "uiFont": ui_font,
        "timeFormat": s.get("time_format", "12h"),
        "settings": {k: s.get(k) for k in (
            "notify_on_complete", "notify_on_error", "notify_on_upload", "notify_toasts", "notify_sound",
            "notify_custom_sound_name", "notify_custom_sound_b64", "notify_browser_desktop",
            "show_saved_path_on_cards", "card_detail_level", "start_paused", "sequential",
            "min_seeders_default", "show_save_to_device_btn", "categories", "custom_search_urls",
            "webtorrent_enabled", "webtorrent_fallback", "torrent_engine_mode", "search_source_default",
            "drive_auto_sync", "drive_folder", "auto_update_check", "auto_update_install",
            "ui_font", "auto_close_idle", "pause_on_low_battery", "wifi_only_downloads", "include_prereleases",
        )},
    }
    resolved = "light" if theme == "light" else "dark"
    html_attrs = f' data-theme="{resolved}" data-font="{ui_font}" class="{resolved}"'
    theme_color = "#0B0B0B" if resolved == "dark" else "#FAF9F5"
    init = (
        "(function(){var t=%s,f=%s,r=t;if(t==='system'&&window.matchMedia){"
        "r=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark';}"
        "var d=document.documentElement;d.setAttribute('data-theme',r);"
        "d.classList.toggle('dark',r==='dark');d.classList.toggle('light',r==='light');"
        "try{var sf=localStorage.getItem('kyoko-font');if(sf==='serif'||sf==='sans'||sf==='system')f=sf;}catch(e){}"
        "d.setAttribute('data-font',f);"
        "if(window.KyokoNative||/KyokoAndroid/i.test(navigator.userAgent||'')){d.classList.add('is-android-app');d.style.setProperty('--safe-bottom','0px');}"
        "})();" % (json.dumps(theme), json.dumps(ui_font))
    )
    body_cls = ("surface-app " if surface_app else "") + (page_class or "")
    icons_json = _json_script(icon_json_map(JS_ICON_NAMES))
    doc_title = "Kyoko" if active == "home" or not title else f"Kyoko - {html_lib.escape(title)}"

    if standalone and active in APP_ROUTES:
        dock_links = []
        for k, href, lbl, ico_line, ico_fill in NAV_ITEMS:
            on = active == k
            cur = ' aria-current="page"' if on else ""
            badge = '<span class="mdock-badge" id="mdockActive" hidden>0</span>' if k == "dashboard" else ""
            dock_links.append(
                f'<a class="mdock-item{" active" if on else ""}" href="{href}" data-route="{href}" aria-label="{lbl}"{cur}>'
                f'<span class="mdock-ico"><span class="ico-line">{icon(ico_line, 22)}</span><span class="ico-fill">{icon(ico_fill, 22)}</span></span>'
                f'<span class="mdock-lbl">{lbl}</span>{badge}</a>'
            )
        dock_html = (
            '<nav class="mobile-dock" id="mobileDock" aria-label="Mobile navigation">'
            + "".join(dock_links) + '</nav>'
        )
        shell_html = (
            f'{render_header(active, standalone, right_html)}'
            f'<div class="app-shell" id="appShell">'
            f'{_render_desktop_topbar(active)}'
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
