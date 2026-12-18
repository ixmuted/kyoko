# kyoko/ui_settings.py — Settings (/settings): Claude-style grouped category rail with live search,
# Resources & Legal links below Danger Zone, no top-level Advanced button (moved into Danger Zone).

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_settings_js import SETTINGS_JS
from kyoko.ui_settings_updates_js import SETTINGS_UPDATES_JS
from kyoko.ui_settings_schema import NAV_GROUPS, SECTIONS, render_row, render_widget
from kyoko.ui_tokens import page_shell

E = html_lib.escape

RESOURCES_LINKS = [
    ("/help", "Help & Documentation", "help-circle"),
    ("/terms", "Terms of Service", "file-text"),
    ("/privacy", "Privacy Policy", "shield"),
    ("/security", "Security", "shield-check"),
]


def _render_nav_rail():
    groups_html = []
    for g_idx, group in enumerate(NAV_GROUPS):
        btns = []
        for i, (cid, lbl, ico) in enumerate(group):
            dot = '<span class="upd-dot" id="updNavDot" hidden aria-label="Update available"></span>' if cid == "updates" else ""
            btns.append(
                f'<button type="button" class="set-nav-btn{" active" if (g_idx == 0 and i == 0) else ""}" '
                f'data-cat-btn="{E(cid)}" aria-current="{"true" if (g_idx == 0 and i == 0) else "false"}">'
                f'{icon(ico, 18)}<span class="set-nav-lbl">{E(lbl)}</span>{dot}'
                f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
            )
        groups_html.append("".join(btns))

    group_danger = (
        f'<button type="button" class="set-nav-btn is-danger-nav" data-cat-btn="danger" aria-current="false">'
        f'{icon("triangle-alert", 18)}<span class="set-nav-lbl">Danger Zone</span>'
        f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
    )
    group_legal = "".join(
        f'<a class="set-nav-btn" href="{E(href)}">'
        f'{icon(ico, 18)}<span class="set-nav-lbl">{E(lbl)}</span>'
        f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></a>'
        for href, lbl, ico in RESOURCES_LINKS
    )

    groups = groups_html + [group_danger, group_legal]
    return '<div class="set-nav-sep"></div>'.join(f'<div class="set-nav-group">{g}</div>' for g in groups)


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    panes = []
    for idx, sec in enumerate(SECTIONS):
        rows = "".join(
            render_row(sec["id"], k, kind, t, d, ex, s.get(k))
            for k, kind, t, d, ex in sec["rows"]
        )
        widgets = "".join(render_widget(w, s, port=port) for w in sec.get("widgets", ()))
        hidden = "" if idx == 0 else " hidden"
        panes.append(
            f'<section class="set-section" id="sec-{E(sec["id"])}" data-cat-pane="{E(sec["id"])}"{hidden}>'
            f'<div class="set-section-head"><div><h2 class="set-section-title">{E(sec["title"])}</h2>'
            f'<p class="row-desc">{E(sec["sub"])}</p></div></div>'
            f'<div class="set-rows">{rows}{widgets}</div></section>'
        )

    colab_banner = (
        f'<div class="banner colab-only" style="margin-bottom:20px"><div class="b-l">{icon("colab", 16)}'
        '<span><strong>Google Colab mode active.</strong> Local LAN binding, desktop alerts, and OS folder actions are disabled automatically.</span></div></div>'
    ) if IN_COLAB else ""

    body = f"""
<div class="page wide settings-page">
<header class="page-head">
  <div class="page-head-text">
    <h1 class="page-title">Settings</h1>
    <p class="page-sub">Tune how Kyoko downloads, looks and behaves.</p>
  </div>
</header>
<div class="set-shell">
  <aside class="set-rail" aria-label="Settings categories">
    <div class="set-search-wrap" id="setSearchWrap">
      <div class="search-field block" id="setSearch">
        <span class="search-ico">{icon("search", 15)}</span>
        <input id="settingsSearchInput" type="text" placeholder="Search settings" aria-label="Search settings" aria-controls="settingsSearchPopover" aria-autocomplete="list" autocomplete="off">
        <button type="button" class="search-clear-btn" id="settingsSearchClear" aria-label="Clear search" hidden>{icon("x", 15)}</button>
      </div>
      <div class="popover-surface spop" id="settingsSearchPopover" role="listbox" data-open="false"></div>
    </div>
    <nav class="set-nav" id="settingsNav">
      {_render_nav_rail()}
    </nav>
  </aside>
  <div class="set-pane" id="panels">
    {colab_banner}
    {"".join(panes)}
  </div>
  <input type="file" id="importFile" accept="application/json,.json" class="hidden">
</div>
</div>"""
    return page_shell("Settings", "settings", body, SETTINGS_JS + "\n" + SETTINGS_UPDATES_JS, settings=s, token=token)
