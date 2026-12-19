# kyoko/ui_settings.py — Settings (/settings): page header with the Standard/Advanced mode button, a sticky
# category rail with live search, and one card of rows per section in the right pane.

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_settings_js import SETTINGS_JS
from kyoko.ui_settings_updates_js import SETTINGS_UPDATES_JS
from kyoko.ui_settings_schema import COLAB_ONLY, NAV_GROUPS, SECTIONS, render_row, render_widget
from kyoko.ui_tokens import page_shell

E = html_lib.escape


def _render_nav_rail():
    groups_html = []
    for g_idx, group in enumerate(NAV_GROUPS):
        btns = "".join(
            f'<button type="button" class="set-nav-btn{" active" if (g_idx == 0 and i == 0) else ""}" '
            f'data-cat-btn="{E(cid)}" aria-current="{"true" if (g_idx == 0 and i == 0) else "false"}">'
            f'{icon(ico, 16)}<span class="set-nav-lbl">{E(lbl)}</span><span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
            for i, (cid, lbl, ico) in enumerate(group)
        )
        groups_html.append(btns)
    group3 = (
        f'<button type="button" class="set-nav-btn" data-cat-btn="danger" aria-current="false">'
        f'{icon("triangle-alert", 16)}<span class="set-nav-lbl"><span class="desk-only-lbl">Danger zone</span><span class="mob-only-lbl">Advanced settings</span></span><span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
    )
    links = (("/help", "Help", "help-circle"), ("/terms", "Terms of Service", "file-text"), ("/privacy", "Privacy Policy", "shield"),
             ("/security", "Security", "shield-check"), ("/cookies", "Cookie choices", "cookie"))
    group4 = "".join(
        f'<a class="set-nav-btn set-legal-link" href="{h}">{icon(ico, 16)}<span class="set-nav-lbl">{E(lbl)}</span>'
        f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></a>'
        for h, lbl, ico in links
    ) + (
        f'<a class="set-nav-btn set-info-link" href="/info">{icon("info", 16)}'
        f'<span class="set-nav-lbl">Info</span>'
        f'<span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></a>'
    )
    groups = groups_html + [group3, group4]
    return '<div class="set-nav-sep"></div>'.join(
        f'<div class="set-nav-group{" set-legal-group" if g is group4 else ""}">{g}</div>' for g in groups
    )


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    panes = []
    for idx, sec in enumerate(SECTIONS):
        rows = "".join(
            render_row(sec["id"], k, kind, t, d, ex, s.get(k))
            for k, kind, t, d, ex in sec["rows"]
            if IN_COLAB or k not in COLAB_ONLY
        )
        widgets = "".join(render_widget(w, s, port=port) for w in sec.get("widgets", ()) if IN_COLAB or w != "drive")
        hidden = "" if idx == 0 else " hidden"
        panes.append(
            f'<section class="set-section" id="sec-{E(sec["id"])}" data-cat-pane="{E(sec["id"])}"{hidden}>'
            f'<div class="set-section-head"><div><h2 class="set-section-title">{E(sec["title"])}</h2>'
            f'<p class="row-desc">{E(sec["sub"])}</p></div></div>'
            f'<div class="set-rows">{rows}{widgets}</div></section>'
        )

    colab_banner = (
        f'<div class="banner" style="margin-bottom:20px"><div class="b-l">{icon("colab", 16)}'
        '<span><strong>Google Colab mode active.</strong> Local LAN binding, desktop alerts, and OS folder actions are disabled automatically.</span></div></div>'
    ) if IN_COLAB else ""

    body = f"""
<div class="page wide settings-page">
<header class="page-head">
  <div class="page-head-text">
    <h1 class="page-title">Settings</h1>
    <p class="page-sub">Tune how Kyoko downloads, looks and behaves.</p>
  </div>
  <div class="page-actions">
    <button type="button" class="btn" id="modeBtn" aria-label="Switch settings mode">{icon("sliders-horizontal", 16)}<span>Switch to Advanced settings</span></button>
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
    <div class="set-mobile-back" id="setMobileBack">
      <button type="button" class="btn btn-ghost sm set-back-btn" id="setMobileBackBtn">{icon("chevron-left", 16)}<span>Settings</span></button>
    </div>
    {colab_banner}
    {"".join(panes)}
  </div>
  <input type="file" id="importFile" accept="application/json,.json" class="hidden">
</div>
</div>"""
    return page_shell("Settings", "settings", body, SETTINGS_JS + "\n" + SETTINGS_UPDATES_JS, settings=s, token=token)
