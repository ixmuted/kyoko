# kyoko/ui_settings.py — Settings (/settings): page header with the Standard/Advanced mode button, a sticky
# category rail with live search, and one card of rows per section in the right pane.

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.android_mode import is_android_mode
from kyoko.ui_settings_js import SETTINGS_JS
from kyoko.ui_settings_updates_js import SETTINGS_UPDATES_JS
from kyoko.ui_settings_schema import NAV_GROUPS, SECTIONS, render_row, render_widget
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
        f'{icon("triangle-alert", 16)}<span class="set-nav-lbl">Danger zone</span><span class="set-nav-chev" aria-hidden="true">{icon("chevron-right", 15)}</span></button>'
    )
    groups = groups_html + [group3]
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
        f'<div class="banner" style="margin-bottom:20px"><div class="b-l">{icon("colab", 16)}'
        '<span><strong>Google Colab mode active.</strong> Local LAN binding, desktop alerts, and OS folder actions are disabled automatically.</span></div></div>'
    ) if IN_COLAB else ""

    android_nav_extras = ""
    if is_android_mode():
        android_nav_extras = (
            '<div class="claude-group-label" style="margin-top:14px">Android App</div>'
            '<div class="claude-group">'
            '<div class="claude-card" data-sec="appearance-font">'
            '<div style="font-weight:500;font-size:15px">Typography</div>'
            '<div style="font-size:13px;color:var(--ink-secondary);margin-top:2px">Choose Anthropic Serif (default), Inter Sans, or System.</div>'
            '<div class="font-picker-grid">'
            '<button type="button" class="font-choice-card is-active" data-font-choice="serif"><span class="font-choice-sample" style="font-family:var(--font-serif)">Aa</span><span class="font-choice-label">Serif</span></button>'
            '<button type="button" class="font-choice-card" data-font-choice="sans"><span class="font-choice-sample" style="font-family:var(--font-sans)">Aa</span><span class="font-choice-label">Inter</span></button>'
            '<button type="button" class="font-choice-card" data-font-choice="system"><span class="font-choice-sample" style="font-family:var(--font-system)">Aa</span><span class="font-choice-label">System</span></button>'
            '</div></div>'
            '<div class="claude-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px">'
            '<div><div style="font-weight:500;font-size:15px">Auto-close when idle</div><div style="font-size:13px;color:var(--ink-secondary)">Shut down engine when backgrounded with no transfers.</div></div>'
            '<label class="sw"><input type="checkbox" data-key="android_auto_close_idle" checked><span class="sw-track"></span><span class="sw-thumb"></span></label>'
            '</div>'
            '<div class="claude-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px">'
            '<div><div style="font-weight:500;font-size:15px">Pause on low battery</div><div style="font-size:13px;color:var(--ink-secondary)">Pause transfers automatically below 15%.</div></div>'
            '<label class="sw"><input type="checkbox" data-key="android_pause_low_battery" checked><span class="sw-track"></span><span class="sw-thumb"></span></label>'
            '</div>'
            '<div class="claude-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px">'
            '<div><div style="font-weight:500;font-size:15px">Wi-Fi only downloads</div><div style="font-size:13px;color:var(--ink-secondary)">Avoid mobile data for torrent transfers.</div></div>'
            '<label class="sw"><input type="checkbox" data-key="android_wifi_only"><span class="sw-track"></span><span class="sw-thumb"></span></label>'
            '</div></div>'
            '<div class="claude-group-label">Cookie Choices</div>'
            '<div class="claude-group" data-sec="cookies">'
            '<div class="claude-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px">'
            '<div><div style="font-weight:500;font-size:15px">Essential storage</div><div style="font-size:13px;color:var(--ink-secondary)">Required for session token, theme, and queue state.</div></div>'
            '<label class="sw"><input type="checkbox" checked disabled><span class="sw-track"></span><span class="sw-thumb"></span></label>'
            '</div>'
            '<div class="claude-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px">'
            '<div><div style="font-weight:500;font-size:15px">Search &amp; UI cache</div><div style="font-size:13px;color:var(--ink-secondary)">Instant load for recently viewed torrent searches.</div></div>'
            '<label class="sw"><input type="checkbox" id="ckSearchCache" checked><span class="sw-track"></span><span class="sw-thumb"></span></label>'
            '</div></div>'
            '<div class="claude-group-label" style="color:var(--danger)">Danger Zone</div>'
            '<div class="claude-group">'
            '<div class="claude-card" style="display:flex;align-items:center;justify-content:space-between;gap:12px">'
            '<div><div style="font-weight:500;font-size:15px;color:var(--danger)">Advanced settings</div><div style="font-size:13px;color:var(--ink-secondary)">Reveal low-level engine, port, and proxy controls.</div></div>'
            '<label class="sw"><input type="checkbox" id="advModeSwitch"><span class="sw-track"></span><span class="sw-thumb"></span></label>'
            '</div></div>'
            '<div class="claude-group-label">Resources &amp; Legal</div>'
            '<div class="claude-group set-legal-group">'
            f'<a class="claude-card" href="/help" style="display:flex;align-items:center;gap:12px">{icon("help-circle", 18)}<span>Help &amp; Documentation</span></a>'
            f'<a class="claude-card" href="/terms" style="display:flex;align-items:center;gap:12px">{icon("file-text", 18)}<span>Terms of Service</span></a>'
            f'<a class="claude-card" href="/privacy" style="display:flex;align-items:center;gap:12px">{icon("shield", 18)}<span>Privacy Policy</span></a>'
            f'<a class="claude-card" href="/security" style="display:flex;align-items:center;gap:12px">{icon("shield-check", 18)}<span>Security</span></a>'
            '</div>'
        )

    body = f"""
<div class="page wide settings-page">
<header class="page-head">
  <div class="page-head-text">
    <h1 class="page-title">Settings</h1>
    <p class="page-sub">Tune how Kyoko downloads, looks and behaves.</p>
  </div>
  {"" if is_android_mode() else f'<div class="page-actions"><button type="button" class="btn" id="modeBtn" aria-label="Switch settings mode">{icon("sliders-horizontal", 16)}<span>Switch to Advanced settings</span></button></div>'}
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
      {android_nav_extras}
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
