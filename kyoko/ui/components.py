"""Shared HTML shell components (topbar, sidebar, footer, custom dropdowns, page frame)."""

import html as _html
import json
from kyoko.assets import KYOKO_LOGO_DATA_URI
from kyoko.ui.icons import icon
from kyoko.ui.styles import BASE_CSS, PAGES_CSS
from kyoko.ui.scripts import THEME_INIT_SCRIPT, THEME_TOGGLE_SCRIPT

FONT_LINKS = ""

FAVICON_TAG = f'<link rel="icon" type="image/png" href="{KYOKO_LOGO_DATA_URI}">'


def render_custom_dropdown(
    id_str,
    options,
    selected_value=None,
    onchange="",
    aria_label="",
    class_name="",
    style="",
):
    """Krix custom dropdown (.krix-custom-dropdown) backed by a hidden native select."""
    opts = []
    for item in options:
        if isinstance(item, (tuple, list)):
            val, lbl = str(item[0]), str(item[1])
        else:
            val = str(item.get("value", ""))
            lbl = str(item.get("label", val))
        opts.append((val, lbl))

    active_val, active_lbl = (opts[0] if opts else ("", "Select..."))
    if selected_value is not None:
        sv = str(selected_value)
        for v, l in opts:
            if v == sv:
                active_val, active_lbl = v, l
                break

    safe_id = _html.escape(str(id_str))
    safe_aria = _html.escape(str(aria_label or active_lbl))
    safe_cls = _html.escape(str(class_name or ""))
    safe_style = f' style="{_html.escape(style)}"' if style else ""
    safe_onchange = f' onchange="{_html.escape(onchange)}"' if onchange else ""

    pop_items = []
    native_opts = []
    for v, l in opts:
        is_sel = v == active_val
        ev = _html.escape(v)
        el = _html.escape(l)
        js_v = v.replace("\\", "\\\\").replace("'", "\\'")
        js_l = l.replace("\\", "\\\\").replace("'", "\\'")
        pop_items.append(
            f'<div class="krix-dropdown-option{" selected" if is_sel else ""}" '
            f'role="option" aria-selected="{"true" if is_sel else "false"}" '
            f'data-value="{ev}" '
            f'onclick="window.selectCustomDropdownOption(\'{safe_id}\', \'{_html.escape(js_v)}\', \'{_html.escape(js_l)}\')">'
            f'<span class="krix-dropdown-option-label">{el}</span>'
            f'{icon("check", "ico-sm krix-dropdown-check")}'
            f"</div>"
        )
        native_opts.append(
            f'<option value="{ev}"{" selected" if is_sel else ""}>{el}</option>'
        )

    return (
        f'<div class="krix-custom-dropdown {safe_cls}" id="{safe_id}_wrapper"{safe_style}>'
        f'<button type="button" class="krix-dropdown-trigger" id="{safe_id}_trigger" '
        f'onclick="window.toggleCustomDropdown(\'{safe_id}\')" aria-haspopup="listbox" '
        f'aria-expanded="false" aria-label="{safe_aria}">'
        f'<span class="krix-dropdown-label" id="{safe_id}_label">{_html.escape(active_lbl)}</span>'
        f'<span class="krix-dropdown-chevron" aria-hidden="true">{icon("chevron_down", "ico-sm")}</span>'
        f"</button>"
        f'<div class="krix-dropdown-popover" id="{safe_id}_popover" role="listbox">'
        f'{"".join(pop_items)}'
        f"</div>"
        f'<select id="{safe_id}" class="krix-dropdown-native" aria-hidden="true" tabindex="-1"{safe_onchange}>'
        f'{"".join(native_opts)}'
        f"</select>"
        f"</div>"
    )


def render_topbar(active="home", standalone=True, speed_btn_html="", extra_right=""):
    # Hamburger menu: ONLY web pages and Help
    nav_items = [
        ("home", "/", "Home", "home"),
        ("hub", "/hub", "Hub", "activity"),
        ("upload", "/upload", "Upload", "upload_cloud"),
        ("history", "/history", "History", "history"),
        ("settings", "/settings", "Settings", "settings"),
        ("help", "/help", "Help", "help"),
    ]
    sidebar_html = ""
    left_html = ""
    if standalone:
        links = []
        for key, href, label, ico_name in nav_items:
            cls = "sb-link active" if active == key else "sb-link"
            aria = ' aria-current="page"' if active == key else ""
            links.append(
                f'<a class="{cls}" href="{href}"{aria}><span class="sb-link-l">{icon(ico_name, "ico")}<span>{label}</span></span></a>'
            )
        left_html = (
            f'<button type="button" id="topbarNavToggle" class="icon-btn topbar-menu-btn" '
            f'onclick="event.stopPropagation();toggleNav()" aria-label="Open menu" title="Menu" '
            f'aria-expanded="false" aria-controls="appSidebar">'
            f'<span class="icon-menu">{icon("sidebar", "ico-lg")}</span>'
            f'<span class="icon-close">{icon("x", "ico-lg")}</span>'
            f"</button>"
        )
        sidebar_html = f"""
<aside class="krix-sidebar" id="appSidebar" aria-label="Primary navigation" onclick="event.stopPropagation()">
  <nav class="sb-nav">
    {"".join(links)}
  </nav>
</aside>
<div class="krix-scrim" onclick="toggleNav(false)"></div>"""

    href_brand = "/" if standalone else "#top"
    return f"""{sidebar_html}
<header class="topbar">
  <div class="tb-left">{left_html}</div>
  <div class="tb-center">
    <a class="brand" href="{href_brand}">
      <img class="brand-avatar" src="{KYOKO_LOGO_DATA_URI}" alt="KYOKO">
      <span>KYOKO</span>
    </a>
  </div>
  <div class="tb-right">
    {speed_btn_html}
    {extra_right}
  </div>
</header>
"""


def render_cookie_banner(standalone=True):
    if not standalone:
        return ""
    return f"""
<aside class="cookie-banner" id="cookie-banner" role="dialog" aria-label="Local security and cookies">
  <div class="cookie-head">
    <span style="display:inline-flex;align-items:center;gap:8px"><span class="cookie-icon">{icon("cookie", "ico-sm")}</span><span>Local Session</span></span>
    <button class="icon-btn sm" type="button" onclick="dismissCookieBanner()" aria-label="Close" style="color:#a09d96">{icon("x", "ico-sm")}</button>
  </div>
  <p class="cookie-body">KYOKO binds to <code class="mono">127.0.0.1</code> using a single <code class="mono">HttpOnly; SameSite=Strict</code> session cookie. No tracking.</p>
  <div class="cookie-foot">
    <a class="btn sm" href="/privacy">Privacy</a>
    <button class="btn sm primary" type="button" onclick="dismissCookieBanner()">Got it</button>
  </div>
</aside>
"""


def render_footer(standalone=True):
    if not standalone:
        return ""
    return f"""
<footer class="page-foot">
  <a href="/privacy">Privacy</a>
  <a href="/terms">Terms</a>
  <a href="/help">Help</a>
</footer>
{render_cookie_banner(standalone=standalone)}
"""


def render_home_footer():
    return render_footer(standalone=True)


def render_shell(
    title,
    active,
    body_html,
    extra_script="",
    default_theme="system",
    time_format="12h",
    page_cls="",
    surface_app=False,
):
    body_cls = ' class="surface-app"' if surface_app else ""
    wrap_cls = f"page {page_cls}".strip()
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_html.escape(title)} — KYOKO</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}\n{PAGES_CSS}</style>
<script>window.KYOKO_DEFAULT_THEME = {json.dumps(default_theme)}; window.KYOKO_TIME_FORMAT = {json.dumps(time_format)};{THEME_INIT_SCRIPT}</script>
</head>
<body{body_cls} data-tab="{_html.escape(active)}" id="top">
{render_topbar(active=active, standalone=True)}
<main class="main">
  <div class="{wrap_cls}">
    {body_html}
  </div>
  {render_footer(standalone=True)}
</main>
<script>
{THEME_TOGGLE_SCRIPT}
{extra_script}
</script>
</body>
</html>"""

