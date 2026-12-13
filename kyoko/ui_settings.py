# kyoko/ui_settings.py — Claude-style 2-pane Settings page:
# 224px sticky left category rail with #settingsSearchPopover live match highlighting,
# hairline-grouped categories, standardized inline right-pane rows, and Danger Zone.

import html as html_lib
import json

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_settings_js import SETTINGS_JS
from kyoko.ui_settings_schema import (
    SECTIONS,
    build_search_index,
    render_row,
    render_widget,
    section_icon,
)
from kyoko.ui_tokens import page_shell

E = html_lib.escape

SETTINGS_CSS = """<style>
.set-shell{max-width:960px;margin:0 auto;padding:32px 24px 72px;display:grid;grid-template-columns:224px minmax(0,1fr);gap:44px;align-items:start}
.set-rail{position:sticky;top:32px;display:flex;flex-direction:column;gap:4px}
.set-rail-title{font-family:var(--font-serif);font-size:24px;font-weight:500;letter-spacing:-.015em;color:var(--ink-primary,var(--fg));margin:0 0 14px 4px}
.set-search-wrap{position:relative;margin-bottom:12px}
.set-search{display:flex;align-items:center;gap:8px;height:36px;padding:0 10px;border-radius:8px;background:var(--bg-surface,var(--bg-surface-0));border:1px solid var(--border-subtle,var(--border-medium));transition:border-color .15s ease,box-shadow .15s ease}
.set-search:focus-within{border-color:var(--accent-focus,var(--info,#5B9CF6));box-shadow:0 0 0 3px rgba(91,156,246,.14)}
.set-search > span{display:inline-flex;color:var(--ink-muted,var(--fg-3));flex-shrink:0}
.set-search input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--ink-primary,var(--fg));font-size:13.5px}
.set-search .clear{display:none;width:20px;height:20px;border-radius:99px;align-items:center;justify-content:center;color:var(--ink-muted,var(--fg-3))}
.set-search.has-value .clear{display:inline-flex}
.set-pop{position:absolute;top:calc(100% + 6px);left:0;width:296px;max-height:360px;overflow-y:auto;padding:6px;border-radius:12px;background:var(--bg-surface,var(--bg-surface-0));border:1px solid var(--border-subtle,var(--border-medium));box-shadow:var(--shadow-popover,var(--shadow-pop));z-index:260;opacity:0;visibility:hidden;pointer-events:none;transform:translateY(-4px) scale(.98);transition:opacity .15s ease,transform .15s cubic-bezier(.16,1,.3,1),visibility .15s}
.set-pop[data-open="true"]{opacity:1;visibility:visible;pointer-events:auto;transform:none}
.spop-row{width:100%;display:flex;align-items:flex-start;gap:10px;padding:8px 10px;border-radius:8px;text-align:left;transition:background-color .12s ease}
.spop-row:hover,.spop-row.kb{background:var(--bg-surface-2,var(--hover))}
.spop-ico{color:var(--ink-muted,var(--fg-3));margin-top:2px;flex-shrink:0;display:inline-flex}
.spop-text{display:flex;flex-direction:column;gap:1px;min-width:0}
.spop-cat{font-size:13px;font-weight:500;color:var(--ink-primary,var(--fg))}
.spop-sub{font-size:12px;color:var(--ink-secondary,var(--fg-3));overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.hl-match{background:transparent;color:var(--accent-focus,#5B9CF6);font-weight:600}
.spop-empty{padding:12px 10px;font-size:12.5px;color:var(--ink-muted,var(--fg-3))}
.set-nav-grp{display:flex;flex-direction:column;gap:2px}
.set-rail-div{border:0;border-top:1px solid var(--border-hairline,var(--border-subtle));margin:10px 4px}
.set-nav-item{display:flex;align-items:center;gap:9px;height:34px;padding:0 10px;border-radius:8px;font-size:13.5px;font-weight:450;color:var(--ink-secondary,var(--fg-2));text-align:left;white-space:nowrap;transition:background-color .14s ease,color .14s ease}
.set-nav-item svg{flex-shrink:0;opacity:.72;transition:opacity .14s ease}
.set-nav-item:hover{background:var(--bg-surface-2,var(--hover));color:var(--ink-primary,var(--fg))}
.set-nav-item:hover svg,.set-nav-item.active svg{opacity:1}
.set-nav-item.active{background:var(--bg-surface-2,var(--active));color:var(--ink-primary,var(--fg));font-weight:500}
.set-nav-item.danger-nav{color:var(--status-danger,var(--bad))}
.set-nav-item.danger-nav:hover,.set-nav-item.danger-nav.active{background:var(--status-danger-soft,var(--bad-soft))}
.set-pane-head{padding-bottom:16px;border-bottom:1px solid var(--border-hairline,var(--border-subtle));margin-bottom:4px}
.set-pane-title{font-size:18px;font-weight:600;letter-spacing:-.015em;color:var(--ink-primary,var(--fg));display:inline-flex;align-items:center;gap:9px}
.set-pane-sub{font-size:13px;color:var(--ink-secondary,var(--fg-3));margin-top:4px}
.set-cat-pane{display:none}
.set-cat-pane.active{display:block}
.set-pane .row{padding:14px 0;border-bottom:1px solid var(--border-hairline,var(--border-subtle));border-radius:6px;transition:background-color .2s ease,box-shadow .2s ease}
.set-pane .row:last-child{border-bottom:0}
.set-pane .row.row-flash{background:rgba(91,156,246,.10);box-shadow:0 0 0 1px var(--accent-focus,#5B9CF6);padding-left:10px;padding-right:10px}
.set-ctl-in{width:220px;height:36px}
.set-err{font-size:12px;color:var(--status-danger,var(--bad));margin-top:4px;display:none}
.set-err.show{display:block}
.set-subhead{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:20px 0 10px}
.set-subhead h3{font-size:14px;font-weight:600;color:var(--ink-primary,var(--fg))}
.set-table-wrap{overflow-x:auto}
.set-table{width:100%;border-collapse:collapse;font-size:13px}
.set-table th{text-align:left;font-size:11.5px;font-weight:500;color:var(--ink-muted,var(--fg-3));padding:8px 10px 8px 0;border-bottom:1px solid var(--border-hairline,var(--border-subtle))}
.set-table td{padding:10px 10px 10px 0;border-bottom:1px solid var(--border-hairline,var(--border-subtle));color:var(--ink-primary,var(--fg))}
.set-table tr:last-child td{border-bottom:0}
.pill-cur{display:inline-flex;align-items:center;padding:2px 8px;border-radius:99px;font-size:11.5px;font-weight:500;background:rgba(91,156,246,.16);color:var(--accent-focus,#5B9CF6)}
.sc-grp-title{font-size:11.5px;font-weight:600;text-transform:uppercase;letter-spacing:.05em;color:var(--ink-muted,var(--fg-3));margin:16px 0 4px}
.sc-grp-title:first-child{margin-top:6px}
.sc-ref-k{text-align:right;white-space:nowrap}
@media (max-width:780px){
  .set-shell{grid-template-columns:1fr;gap:20px;padding:24px 16px 56px}
  .set-rail{position:static}
  .set-nav-grp{flex-direction:row;flex-wrap:wrap;gap:4px}
  .set-pop{width:100%}
  .set-ctl-in{width:100%}
}
</style>"""


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    g1_nav, g2_nav, panes = [], [], []
    for idx, sec in enumerate(SECTIONS):
        active_cls = " active" if idx == 0 else ""
        nav_btn = (
            f'<button type="button" class="set-nav-item{active_cls}" data-set-cat="{sec["id"]}">'
            f'{section_icon(sec["icon"], 15)}<span>{E(sec["title"])}</span></button>'
        )
        (g1_nav if sec["group"] == 1 else g2_nav).append(nav_btn)

        rows_html = "".join(render_row(k, kind, t, d, ex, s.get(k)) for k, kind, t, d, ex in sec["rows"])
        widgets_html = "".join(render_widget(w, s, port=port) for w in sec.get("widgets", []))
        panes.append(
            f'<section class="set-cat-pane{active_cls}" id="sec-{sec["id"]}" data-cat-pane="{sec["id"]}">'
            f'<header class="set-pane-head">'
            f'<h2 class="set-pane-title">{section_icon(sec["icon"], 18)}<span>{E(sec["title"])}</span></h2>'
            f'<p class="set-pane-sub">{E(sec["sub"])}</p></header>'
            f'<div class="rows">{rows_html}</div>{widgets_html}</section>'
        )

    danger_rows = [
        ("reset_settings", "Reset settings", "Restore every setting to default. Transfers and history stay intact.", "Reset settings", "resetSettings"),
        ("clear_history", "Clear transfer history", "Permanently remove all transfer history entries. Files stay on disk.", "Clear history", "clearHistory"),
        ("clear_searches", "Clear search history", "Forget all locally saved torrent search queries.", "Clear searches", "clearSearches"),
        ("delete_all", "Delete all Kyoko data", "Erase history, search history, saved uploads, and temporary archives.", "Delete data", "deleteAll"),
        ("panic_wipe", "Panic wipe", "Immediately erase history, logs, and local keys.", "Panic wipe", "panic"),
    ]
    danger_html = "".join(
        f'<div class="row" data-setting-row="{rid}"><div class="row-main">'
        f'<div class="row-title danger">{t}</div><div class="row-desc">{d}</div></div>'
        f'<div class="row-ctl"><button class="btn sm danger" type="button" data-do="{fn}">{lbl}</button></div></div>'
        for rid, t, d, lbl, fn in danger_rows
    )
    panes.append(
        f'<section class="set-cat-pane" id="sec-danger" data-cat-pane="danger">'
        f'<header class="set-pane-head">'
        f'<h2 class="set-pane-title">{icon("triangle-alert", 18)}<span>Danger Zone</span></h2>'
        f'<p class="set-pane-sub">Irreversible actions. Each action requires typed confirmation.</p></header>'
        f'<div class="rows">{danger_html}</div></section>'
    )

    colab_banner = (
        f'<div class="banner info" style="margin-bottom:18px"><div class="b-l">{icon("colab", 16)}'
        '<span><strong>Google Colab mode active.</strong> Local LAN binding, desktop notifications, and OS folder actions are disabled automatically.</span></div></div>'
    ) if IN_COLAB else ""

    search_index_json = json.dumps(build_search_index(), separators=(",", ":")).replace("</", "<\\/")

    body = f"""
<div class="set-shell">
  <aside class="set-rail" aria-label="Settings categories">
    <h1 class="set-rail-title">Settings</h1>
    <div class="set-search-wrap">
      <div class="set-search" id="setSearch">
        <span>{icon("search", 15)}</span>
        <input id="setQ" type="text" placeholder="" aria-label="Search settings" autocomplete="off" role="combobox" aria-expanded="false" aria-controls="settingsSearchPopover">
        <button type="button" class="clear" id="setQClear" aria-label="Clear search">{icon("x", 13)}</button>
      </div>
      <div class="set-pop" id="settingsSearchPopover" role="listbox" data-open="false"></div>
    </div>
    <nav class="set-nav-grp">{"".join(g1_nav)}</nav>
    <hr class="set-rail-div">
    <nav class="set-nav-grp">{"".join(g2_nav)}</nav>
    <hr class="set-rail-div">
    <div class="set-nav-grp">
      <button type="button" class="set-nav-item" id="modeBtn" aria-label="Switch settings mode">{icon("sliders-horizontal", 15)}<span>Switch to Advanced settings</span></button>
      <button type="button" class="set-nav-item danger-nav" data-set-cat="danger">{icon("triangle-alert", 15)}<span>Danger Zone</span></button>
    </div>
  </aside>

  <div class="set-pane" id="panels">
    {colab_banner}
    {"".join(panes)}
  </div>
  <input type="file" id="importFile" accept="application/json,.json" class="hidden">
</div>"""
    script = f"window.__SETTINGS_INDEX={search_index_json};\n" + SETTINGS_JS
    return page_shell("Settings", "settings", body, script, settings=s, token=token, head_extra=SETTINGS_CSS)
