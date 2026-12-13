# kyoko/ui_settings.py — Settings page renderer composing ui_settings_schema and ui_settings_js.

import html as html_lib

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_settings_js import SETTINGS_JS
from kyoko.ui_settings_schema import SECTIONS, render_row, render_widget
from kyoko.ui_tokens import page_shell

E = html_lib.escape


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    panels = []
    for sec in SECTIONS:
        rows = "".join(render_row(k, kind, t, d, ex, s.get(k)) for k, kind, t, d, ex in sec["rows"])
        w = render_widget(sec.get("widget"), s)
        adv = " adv-only" if sec["adv"] else ""
        body = f'<div class="rows">{rows}</div>' if rows else ""
        panels.append(
            f'<section class="panel set-panel{adv}" id="sec-{sec["id"]}"><div class="panel-head"><div><h2 class="panel-title">{icon(sec["icon"], 19)}<span>{E(sec["title"])}</span></h2>'
            f'<p class="panel-sub">{E(sec["sub"])}</p></div></div>{body}{w}</section>'
        )

    data_rows = [
        ("download", "Export settings", "Save your settings as a JSON file.", "Export JSON", "exportSettings"),
        ("upload", "Import settings", "Load a settings JSON file.", "Import JSON", "importSettings"),
        ("cloud-backup", "Encrypted backup", "Settings, history and uploads in a passphrase-protected file.", "Export vault", "e2eeExport"),
        ("cloud-download", "Restore encrypted backup", "Load a vault file and enter its passphrase.", "Restore vault", "e2eeImport"),
        ("history", "Clear transfer history", "Remove all past transfer entries. Files stay on disk.", "Clear history", "clearHistory"),
        ("search-x", "Clear search history", "Forget saved search queries.", "Clear searches", "clearSearches"),
        ("cookie", "Cookie preferences", "Manage local session and UI preference storage.", "Preferences", "cookiePrefs"),
        ("file-text", "Engine log", "Inspect recent aria2 and daemon messages.", "View log", "viewLog"),
    ]
    data_html = "".join(
        f'<div class="row" data-hay="{E((t + " " + d).lower())}"><div class="row-main"><div class="row-title">{t}</div><div class="row-desc">{d}</div></div><div class="row-ctl"><button class="btn eq" type="button" data-do="{fn}">{icon(ic, 16)}<span>{lbl}</span></button></div></div>'
        for ic, t, d, lbl, fn in data_rows
    )
    danger = (
        f'<section class="panel danger set-panel" id="sec-danger"><div class="panel-head"><div><h2 class="panel-title">{icon("triangle-alert", 19)}<span>Danger zone</span></h2><p class="panel-sub">Irreversible actions.</p></div></div><div class="rows">'
        f'<div class="row" data-hay="reset settings defaults"><div class="row-main"><div class="row-title">Reset settings</div><div class="row-desc">Restore every setting to default. Transfers and history stay.</div></div><div class="row-ctl"><button class="btn eq danger" type="button" data-do="resetSettings">{icon("rotate-ccw", 16)}<span>Reset settings</span></button></div></div>'
        f'<div class="row" data-hay="delete all data history uploads"><div class="row-main"><div class="row-title danger">Delete all Kyoko data</div><div class="row-desc">History, search history, saved uploads and temporary archives.</div></div><div class="row-ctl"><button class="btn eq danger" type="button" data-do="deleteAll">{icon("trash-2", 16)}<span>Delete data</span></button></div></div>'
        f'<div class="row" data-hay="panic wipe traces keys"><div class="row-main"><div class="row-title danger">Panic wipe</div><div class="row-desc">Immediately erase history, logs, and local keys.</div></div><div class="row-ctl"><button class="btn eq danger" type="button" data-do="panic">{icon("flame", 16)}<span>Panic wipe</span></button></div></div>'
        '</div></section>'
    )
    colab_banner = (
        f'<div class="banner info" style="margin-bottom:16px"><div class="b-l">{icon("colab", 18)}'
        '<span><strong>Google Colab mode active.</strong> Local LAN binding, desktop notifications, and OS folder actions are disabled automatically; use Google Drive sync or Save to device.</span></div></div>'
    ) if IN_COLAB else ""

    body = f"""
<div class="page">
  {colab_banner}
  <div style="margin-bottom:16px">
    <div class="search block" id="setSearch"><span>{icon("search", 16)}</span><input id="setQ" type="text" placeholder="Filter settings..." aria-label="Search settings" autocomplete="off"><button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button></div>
  </div>
  <div class="stack" id="panels">
    {"".join(panels)}
    <section class="panel set-panel" id="sec-data"><div class="panel-head"><div><h2 class="panel-title">{icon("cloud-backup", 19)}<span>Data and backups</span></h2><p class="panel-sub">Export, restore, or clear local data.</p></div></div><div class="rows">{data_html}</div></section>
    {danger}
  </div>
  <div class="empty hidden" id="noMatch"><h3>No settings match</h3><p>Try another term or switch to Advanced settings below.</p></div>
  <div class="set-adv-footer">
    <button class="btn eq" id="modeBtn" type="button" aria-label="Switch settings mode">{icon("sliders-horizontal", 16)}<span>Switch to Advanced settings</span></button>
  </div>
  <div class="set-bar" id="saveBar" role="region" aria-label="Unsaved changes">
    <span id="dirtyTxt" style="font-size:13.5px;font-weight:500">Unsaved changes</span>
    <div class="cluster">
      <button class="btn sm" id="discard" type="button">Discard</button>
      <button class="btn sm primary" id="save" type="button">{icon("save", 15)}<span>Save changes</span></button>
    </div>
  </div>
  <input type="file" id="importFile" accept="application/json,.json" class="hidden">
</div>"""
    return page_shell("Settings", "settings", body, SETTINGS_JS, settings=s, token=token)
