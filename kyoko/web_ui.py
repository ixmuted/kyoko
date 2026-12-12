# kyoko/web_ui.py — KYOKO Home Workspace (Standalone Web & Google Colab)

import json
from kyoko.config import IN_COLAB, CONFIG
from kyoko.ui_tokens import (
    FONT_LINKS,
    FAVICON_TAG,
    BASE_CSS,
    THEME_INIT_SCRIPT,
    THEME_TOGGLE_SCRIPT,
    render_topbar,
    render_footer,
    icon,
)

HOME_CSS = """
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 12px; align-items: stretch; margin-bottom: 16px;
}
.kpi {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: 13px; padding: 14px 16px;
  display: flex; flex-direction: column; justify-content: space-between;
  min-height: 104px;
  transition: border-color 160ms ease, transform 150ms ease;
}
.kpi:hover { border-color: var(--border-medium); }
.kpi-head {
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
  font-size: 11.5px; font-weight: 500; color: var(--fg-3);
}
.kpi-val {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 25px; font-weight: 500; line-height: 1.15;
  color: var(--fg); margin: 6px 0 4px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.kpi-val.accent { color: var(--accent); }
.kpi-val.success { color: var(--success); }
.kpi-sub { font-size: 11.5px; color: var(--fg-3); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.spark-wrap { flex: 1; display: flex; align-items: flex-end; padding-top: 8px; min-height: 44px; }
#spark { width: 100%; height: 42px; display: block; }

.composer {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: 14px; padding: 16px; margin-bottom: 16px;
  transition: border-color 160ms ease, box-shadow 160ms ease;
}
.composer.dragover { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-tint); }
.composer-bar {
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px; flex-wrap: wrap; margin-top: 12px;
}
.composer-left, .composer-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

.toolbar {
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px; flex-wrap: wrap; margin-bottom: 14px;
}
.toolbar-left { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; min-width: 260px; }
.toolbar-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.seg {
  display: inline-flex; align-items: center; gap: 2px;
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  border-radius: 10px; padding: 3px;
}
.seg-btn {
  height: 32px; padding: 0 11px; border-radius: 7px;
  border: none; background: transparent; color: var(--fg-3);
  font-family: inherit; font-size: 12.5px; font-weight: 500;
  cursor: pointer; display: inline-flex; align-items: center; gap: 5px;
  transition: background-color 140ms ease, color 140ms ease;
}
.seg-btn:hover { color: var(--fg); background: var(--surface-1); }
.seg-btn.active { background: var(--accent); color: #fff; font-weight: 600; }
.seg-count { font-size: 10.5px; opacity: 0.78; font-family: 'JetBrains Mono', monospace; }

.bulk-bar {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap;
  background: var(--accent-tint); border: 1px solid var(--accent-border);
  border-radius: 11px; padding: 10px 14px; margin-bottom: 12px;
}
.bulk-left, .bulk-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.queue-list { display: flex; flex-direction: column; gap: 11px; }
.job-card {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: 13px; padding: 16px 18px;
  display: flex; flex-direction: column; gap: 11px;
  overflow: visible; position: relative;
  transition: border-color 150ms ease, background-color 150ms ease;
}
.job-card:hover { border-color: var(--border-medium); }
.job-card.selected { border-color: var(--accent-border); background: color-mix(in srgb, var(--surface-0) 92%, var(--accent)); }
.job-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; }
.job-title-wrap { display: flex; align-items: flex-start; gap: 11px; min-width: 0; flex: 1; }
.job-check { width: 17px; height: 17px; margin-top: 3px; accent-color: var(--accent); cursor: pointer; flex-shrink: 0; }
.job-info { min-width: 0; flex: 1; }
.job-name { font-size: 14.5px; font-weight: 600; color: var(--fg); overflow-wrap: anywhere; word-break: break-word; line-height: 1.38; }
.job-meta-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 6px; font-size: 12px; color: var(--fg-3); }
.job-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.pbar { width: 100%; height: 6px; border-radius: 999px; background: var(--surface-2); overflow: hidden; }
.pbar-fill { height: 100%; border-radius: 999px; background: var(--accent); transition: width 320ms cubic-bezier(.2,.8,.2,1); }
.pbar-fill.done { background: var(--success); }
.pbar-fill.paused { background: var(--warn); }
.pbar-fill.error { background: var(--error); }
.job-stats { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); }
.job-stats-group { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }

.empty-shell {
  background: var(--surface-0);
  border: 1px dashed var(--border-medium);
  border-radius: 16px; padding: 38px 28px; text-align: center;
}
.empty-badge {
  display: inline-flex; align-items: center; gap: 7px;
  padding: 4px 12px; border-radius: 999px;
  background: var(--accent-tint); color: var(--accent);
  border: 1px solid var(--accent-border);
  font-size: 12px; font-weight: 500; margin-bottom: 14px;
}
.empty-title { font-family: 'Newsreader', Georgia, serif; font-size: 26px; font-weight: 500; margin: 0 0 8px; color: var(--fg); }
.empty-sub { font-size: 13.5px; color: var(--fg-3); max-width: 540px; margin: 0 auto 24px; }
.onboard-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; text-align: left; max-width: 1000px; margin: 0 auto; }
.onboard-card {
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  border-radius: 12px; padding: 17px; display: flex; flex-direction: column; gap: 8px; cursor: pointer;
  transition: border-color 160ms ease, transform 160ms ease, background-color 160ms ease;
}
.onboard-card:hover { border-color: var(--accent-border); background: var(--surface-1); transform: translateY(-2px); }
.onboard-ico {
  width: 36px; height: 36px; border-radius: 9px;
  background: var(--accent-tint); color: var(--accent);
  display: inline-flex; align-items: center; justify-content: center;
}
.onboard-card h4 { margin: 0; font-size: 14px; font-weight: 600; color: var(--fg); }
.onboard-card p { margin: 0; font-size: 12.5px; color: var(--fg-3); line-height: 1.48; }

/* Slide-over Drawer */
.drawer-backdrop {
  position: fixed; inset: 0; z-index: 60;
  background: rgba(0, 0, 0, 0.56); backdrop-filter: blur(4px);
  opacity: 0; pointer-events: none; transition: opacity 180ms ease;
}
.drawer-backdrop.open { opacity: 1; pointer-events: auto; }
.drawer {
  position: fixed; top: 0; right: 0; bottom: 0; z-index: 65;
  width: min(580px, 100vw);
  background: var(--surface-0); border-left: 1px solid var(--border-medium);
  box-shadow: var(--shadow-lg); display: flex; flex-direction: column;
  transform: translateX(100%); transition: transform 220ms cubic-bezier(.2,.8,.2,1);
}
.drawer.open { transform: translateX(0); }
.drawer-head {
  padding: 18px 20px; border-bottom: 1px solid var(--border-subtle);
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
}
.drawer-title {
  font-family: 'Newsreader', Georgia, serif; font-size: 21px; font-weight: 500; margin: 0;
  display: inline-flex; align-items: center; gap: 9px;
}
.drawer-body { padding: 16px 20px 24px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; gap: 12px; }

.s-filters-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.s-sources { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.s-pill {
  height: 30px; padding: 0 11px; border-radius: 999px;
  font-size: 12px; font-weight: 500; cursor: pointer;
  background: var(--surface-1); color: var(--fg-3);
  border: 1px solid var(--border-subtle);
  display: inline-flex; align-items: center; gap: 5px;
  transition: all 140ms ease;
}
.s-pill:hover { color: var(--fg); border-color: var(--border-medium); }
.s-pill.active { background: var(--accent-tint); color: var(--accent); border-color: var(--accent-border); }
.s-item {
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  border-radius: 11px; padding: 13px 15px; display: flex; flex-direction: column; gap: 9px;
  min-width: 0; transition: border-color 140ms ease;
}
.s-item:hover { border-color: var(--border-medium); }
.s-title { font-size: 13.5px; font-weight: 600; color: var(--fg); line-height: 1.4; overflow-wrap: anywhere; word-break: break-word; min-width: 0; }
.s-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.s-meta { font-size: 12px; color: var(--fg-3); display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.s-lazy-sentinel { min-height: 32px; display: flex; align-items: center; justify-content: center; }

.insp-list { display: flex; flex-direction: column; gap: 7px; }
.insp-row {
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  border-radius: 9px; padding: 10px 12px;
  display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12.5px;
}
.insp-row label { display: flex; align-items: center; gap: 8px; min-width: 0; flex: 1; cursor: pointer; }
.insp-row span { overflow-wrap: anywhere; word-break: break-word; }

.kbd-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.kbd-item {
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  border-radius: 9px; padding: 10px 12px;
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  font-size: 12.5px; color: var(--fg-2);
}
kbd {
  background: var(--surface-2); border: 1px solid var(--border-medium);
  border-radius: 6px; padding: 2px 7px;
  font-family: 'JetBrains Mono', monospace; font-size: 11.5px; color: var(--fg);
}

@media (max-width: 1200px) { .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 760px) {
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .onboard-grid, .kbd-grid { grid-template-columns: 1fr; }
  .job-top { flex-direction: column; }
  .job-actions { width: 100%; justify-content: flex-start; }
}
"""


def build_ui_html(port, token, standalone=True, default_theme="dark", time_format="12h"):
    cats = CONFIG.get("CATEGORIES") or ["Default", "Movies", "TV", "Anime", "Music", "Games", "Software", "Books", "Other"]
    cat_opts = "".join(f'<option value="{c}">{c}</option>' for c in cats)
    cat_filter_opts = '<option value="all">All categories</option>' + cat_opts

    speed_btn = f'<button class="icon-btn" id="btn-alt" type="button" onclick="toggleAltSpeed()" title="Alternative speed limit (a)" aria-label="Alternative speed limit">{icon("gauge")}</button>'
    extra_right = (
        f'<button class="icon-btn" type="button" onclick="openSearch()" title="Search torrents (/)" aria-label="Search torrents">{icon("search")}</button>'
        f'<button class="icon-btn" type="button" onclick="openShortcuts()" title="Keyboard shortcuts (?)" aria-label="Keyboard shortcuts">{icon("keyboard")}</button>'
    )

    colab_drive_btn = ""
    if IN_COLAB:
        colab_drive_btn = f'<button class="btn btn-sm" id="btn-colab-drive" type="button" onclick="mountColabDrive()">{icon("colab", "ico-sm")}<span>Mount Drive</span></button>'

    html = f"""<!doctype html>
<html lang="en" data-theme="{default_theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KYOKO</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}{HOME_CSS}</style>
<script>{THEME_INIT_SCRIPT}</script>
</head>
<body id="top">
{render_topbar(active="dashboard", standalone=standalone, speed_btn_html=speed_btn, extra_right=extra_right)}

<main class="page">
  <div class="offline-banner" id="offline-banner" role="alert">
    <div class="offline-banner-l">
      {icon("alert", "ico")}
      <span><strong>Local engine disconnected.</strong> Start the daemon to resume transfers: <code>cd ~/kyoko &amp;&amp; python3 kyoko.py --daemon --port {port}</code></span>
    </div>
    <button class="btn btn-sm" type="button" onclick="pollLoop()">Retry</button>
  </div>
  <section class="kpi-grid" aria-label="Live telemetry">
    <div class="kpi">
      <div class="kpi-head"><span>Download</span>{icon("download", "ico-sm")}</div>
      <div class="kpi-val accent" id="k-dl">0.0 B/s</div>
      <div class="kpi-sub" id="k-dl-sub">Peak 0.0 B/s</div>
    </div>
    <div class="kpi">
      <div class="kpi-head"><span>Upload</span>{icon("upload", "ico-sm")}</div>
      <div class="kpi-val" id="k-ul">0.0 B/s</div>
      <div class="kpi-sub" id="k-ul-sub">Limit Unlimited</div>
    </div>
    <div class="kpi">
      <div class="kpi-head"><span>Queue</span>{icon("layers", "ico-sm")}</div>
      <div class="kpi-val" id="k-act">0 Active</div>
      <div class="kpi-sub" id="k-act-sub">0 queued</div>
    </div>
    <div class="kpi">
      <div class="kpi-head"><span>Completed</span>{icon("check_square", "ico-sm")}</div>
      <div class="kpi-val success" id="k-done">0 Ready</div>
      <div class="kpi-sub" id="k-done-sub">0.0 B total</div>
    </div>
    <div class="kpi">
      <div class="kpi-head"><span>Storage</span>{icon("hard_drive", "ico-sm")}</div>
      <div class="kpi-val" id="k-disk">--</div>
      <div class="kpi-sub" id="k-disk-sub">Used 0.0 B &middot; 0 trackers</div>
    </div>
    <div class="kpi">
      <div class="kpi-head"><span>Throughput</span>{icon("zap", "ico-sm")}</div>
      <div class="spark-wrap"><canvas id="spark" width="220" height="42"></canvas></div>
    </div>
  </section>

  <section class="composer" id="composer">
    <textarea id="magnet-in" class="textarea" rows="3" placeholder="Paste magnet URIs, info hashes (SHA-1 / Base32 / BTv2), or .torrent URLs — one per line (or drop .torrent files here)"></textarea>
    <input type="file" id="torrent-file" accept=".torrent" multiple class="hidden">
    <div class="composer-bar">
      <div class="composer-left">
        <button class="btn btn-sm" type="button" onclick="document.getElementById('torrent-file').click()">{icon("upload", "ico-sm")}<span>Import .torrent</span></button>
        <button class="btn btn-sm" type="button" onclick="pasteFromClipboard()">{icon("clipboard", "ico-sm")}<span>Paste</span></button>
        <select id="add-cat" class="select" aria-label="Category">{cat_opts}</select>
        <label class="switch"><input type="checkbox" id="add-seq"><span class="switch-track"></span><span>Sequential</span></label>
        <label class="switch"><input type="checkbox" id="add-paused"><span class="switch-track"></span><span>Start paused</span></label>
        {colab_drive_btn}
      </div>
      <div class="composer-right">
        <button class="btn btn-primary" type="button" onclick="addFromComposer()">{icon("plus")}<span>Add to Queue</span></button>
      </div>
    </div>
  </section>

  <section class="toolbar" aria-label="Queue controls">
    <div class="toolbar-left">
      <div class="seg" role="tablist">
        <button class="seg-btn active" data-st="all" onclick="setStatusFilter('all')">All <span class="seg-count" id="c-all">0</span></button>
        <button class="seg-btn" data-st="active" onclick="setStatusFilter('active')">Active <span class="seg-count" id="c-active">0</span></button>
        <button class="seg-btn" data-st="paused" onclick="setStatusFilter('paused')">Paused <span class="seg-count" id="c-paused">0</span></button>
        <button class="seg-btn" data-st="done" onclick="setStatusFilter('done')">Completed <span class="seg-count" id="c-done">0</span></button>
        <button class="seg-btn" data-st="error" onclick="setStatusFilter('error')">Errors <span class="seg-count" id="c-error">0</span></button>
      </div>
      <select id="cat-filter" class="select" aria-label="Filter by category" onchange="renderQueue()">{cat_filter_opts}</select>
      <select id="sort-by" class="select" aria-label="Sort queue" onchange="renderQueue()">
        <option value="newest">Sort: Newest</option>
        <option value="speed">Sort: Speed</option>
        <option value="progress">Sort: Progress</option>
        <option value="size">Sort: Size</option>
        <option value="name">Sort: Name</option>
      </select>
      <div class="search-field">
        {icon("search", "ico s-ico")}
        <input id="q-filter" class="input" type="search" placeholder="" aria-label="Search queue" oninput="onQueueSearchInput()">
        <button class="regex-btn" id="q-regex" type="button" title="Toggle regex" onclick="toggleQueueRegex()">.*</button>
      </div>
    </div>
    <div class="toolbar-right" id="global-actions">
      <button class="btn btn-sm hidden" id="btn-pause-all" type="button" onclick="runAction('pause_all')">{icon("pause", "ico-sm")}<span>Pause All</span></button>
      <button class="btn btn-sm hidden" id="btn-resume-all" type="button" onclick="runAction('resume_all')">{icon("play", "ico-sm")}<span>Resume All</span></button>
      <button class="btn btn-sm hidden" id="btn-clear-done" type="button" onclick="runAction('clear_finished')">{icon("trash", "ico-sm")}<span>Clear Completed</span></button>
    </div>
  </section>

  <div class="bulk-bar hidden" id="bulk-bar">
    <div class="bulk-left">
      <span id="bulk-count">0 selected</span>
      <button class="btn btn-sm btn-ghost" type="button" onclick="selectAllVisible()">Select all visible</button>
      <button class="btn btn-sm btn-ghost" type="button" onclick="clearSelection()">Clear</button>
    </div>
    <div class="bulk-right">
      <button class="btn btn-sm" type="button" onclick="runBulk('pause')">{icon("pause", "ico-sm")}<span>Pause</span></button>
      <button class="btn btn-sm" type="button" onclick="runBulk('resume')">{icon("play", "ico-sm")}<span>Resume</span></button>
      <button class="btn btn-sm" type="button" onclick="runBulkZip()">{icon("archive", "ico-sm")}<span>Zip &amp; Save</span></button>
      <button class="btn btn-sm btn-danger" type="button" onclick="runBulk('remove')">{icon("trash", "ico-sm")}<span>Remove</span></button>
    </div>
  </div>

  <div id="q-searching" class="hidden"></div>
  <section id="queue-list" class="queue-list"></section>
  <div class="pagination hidden" id="queue-pager">
    <span id="queue-page-info"></span>
    <div class="page-btns">
      <button class="btn btn-sm" id="q-prev" type="button" onclick="changeQueuePage(-1)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
      <button class="btn btn-sm" id="q-next" type="button" onclick="changeQueuePage(1)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
    </div>
  </div>
</main>

{render_footer(standalone=standalone)}

<!-- Multi-Source Live Search Drawer (No Search button — pure Search bar + SVG + Regex + Seeders filter + Jumping 3-dot loader + Lazy Load + Pagination) -->
<div class="drawer-backdrop" id="search-bg" onclick="closeSearch()"></div>
<aside class="drawer" id="search-drawer" aria-label="Search Torrents">
  <div class="drawer-head">
    <h2 class="drawer-title">{icon("torrent", "ico-lg")}<span>Search Torrents</span></h2>
    <button class="icon-btn sm" type="button" onclick="closeSearch()" aria-label="Close">{icon("x")}</button>
  </div>
  <div class="drawer-body" id="search-scroll">
    <div class="search-field" style="flex:none">
      {icon("search", "ico s-ico")}
      <input id="s-input" class="input" type="search" placeholder="" aria-label="Search torrents" oninput="onTorrentSearchInput()" onkeydown="if(event.key==='Enter') runSearch(1,false)">
      <button class="regex-btn" id="s-regex" type="button" title="Toggle regex" onclick="toggleSearchRegex()">.*</button>
    </div>
    <div class="s-filters-row">
      <div class="s-sources" id="s-sources">
        <button class="s-pill active" data-src="all" onclick="setSearchSource('all')">{icon("torrent", "ico-sm")}All</button>
        <button class="s-pill" data-src="apibay" onclick="setSearchSource('apibay')">{icon("zap", "ico-sm")}APIBay</button>
        <button class="s-pill" data-src="archive" onclick="setSearchSource('archive')">{icon("archive", "ico-sm")}Archive</button>
        <button class="s-pill" data-src="yts" onclick="setSearchSource('yts')">{icon("layers", "ico-sm")}YTS</button>
        <button class="s-pill" id="btn-custom-url-pill" type="button" onclick="toggleCustomUrlPanel()">{icon("link", "ico-sm")}Custom URL</button>
      </div>
      <select id="s-seeders" class="select" style="height:32px;line-height:30px;min-width:128px;font-size:12.5px" onchange="runSearch(1,false)" aria-label="Minimum seeders">
        <option value="0">Seeders: Any</option>
        <option value="1">Seeders: 1+</option>
        <option value="5">Seeders: 5+</option>
        <option value="20">Seeders: 20+</option>
        <option value="50">Seeders: 50+</option>
      </select>
    </div>
    <div id="custom-url-panel" class="hidden" style="display:flex;flex-direction:column;gap:8px;padding:10px;border-radius:10px;background:var(--surface-2);border:1px solid var(--border-1)">
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <input id="s-custom-url" class="input mono" type="url" placeholder="https://archive.org or https://site/search?q={{q}}" style="flex:1;min-width:180px;height:34px;font-size:12.5px">
        <button class="btn btn-sm btn-primary" type="button" onclick="runCustomUrlSearch()">{icon("globe", "ico-sm")}<span>Search URL</span></button>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--fg-3)">
        <label style="display:inline-flex;align-items:center;gap:6px;cursor:pointer"><input type="checkbox" id="s-custom-save"><span>Save as persistent source</span></label>
        <span>Auto-detects Archive, RSS, JSON, HTML magnets &amp; .torrent links (SSRF-protected)</span>
      </div>
    </div>
    <div id="s-status" style="font-size:12px;color:var(--fg-3)"></div>
    <div id="s-results" style="display:flex;flex-direction:column;gap:9px"></div>
    <div class="s-lazy-sentinel hidden" id="s-sentinel"></div>
    <div class="pagination hidden" id="s-pager">
      <span id="s-page-info"></span>
      <div class="page-btns">
        <button class="btn btn-sm" id="s-prev" type="button" onclick="runSearch(searchPage-1,false)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
        <button class="btn btn-sm" id="s-next" type="button" onclick="runSearch(searchPage+1,false)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
      </div>
    </div>
  </div>
</aside>

<!-- Job Inspector Drawer -->
<div class="drawer-backdrop" id="insp-bg" onclick="closeInspector()"></div>
<aside class="drawer" id="insp-drawer" aria-label="Torrent Inspector">
  <div class="drawer-head">
    <h2 class="drawer-title">{icon("sliders", "ico-lg")}<span id="insp-title">Inspect</span></h2>
    <button class="icon-btn sm" type="button" onclick="closeInspector()" aria-label="Close">{icon("x")}</button>
  </div>
  <div class="drawer-body" id="insp-body"></div>
</aside>

<!-- Keyboard Shortcuts Modal -->
<div class="modal-backdrop" id="kbd-modal" onclick="if(event.target===this) closeShortcuts()">
  <div class="modal-box">
    <div class="modal-head">
      <h3 class="modal-title">{icon("keyboard", "ico-lg")}<span>Keyboard Shortcuts</span></h3>
      <button class="icon-btn sm" type="button" onclick="closeShortcuts()" aria-label="Close">{icon("x")}</button>
    </div>
    <div class="modal-body">
      <div class="kbd-grid">
        <div class="kbd-item"><span>Search torrents</span><kbd>/</kbd></div>
        <div class="kbd-item"><span>Focus magnet input</span><kbd>n</kbd></div>
        <div class="kbd-item"><span>Filter queue</span><kbd>f</kbd></div>
        <div class="kbd-item"><span>Toggle Alt Speed</span><kbd>a</kbd></div>
        <div class="kbd-item"><span>Open menu</span><kbd>m</kbd></div>
        <div class="kbd-item"><span>Switch theme</span><kbd>t</kbd></div>
        <div class="kbd-item"><span>Go to Home / Upload / History</span><kbd>Alt+1..3</kbd></div>
        <div class="kbd-item"><span>Go to Settings / Help</span><kbd>Alt+4..5</kbd></div>
        <div class="kbd-item"><span>Shortcuts reference</span><kbd>?</kbd></div>
        <div class="kbd-item"><span>Close drawer / menu</span><kbd>Esc</kbd></div>
      </div>
    </div>
    <div class="modal-foot">
      <button class="btn btn-sm" type="button" onclick="closeShortcuts()">Close</button>
    </div>
  </div>
</div>

<div class="toast" id="toast"></div>

<script>
{THEME_TOGGLE_SCRIPT}
window._kyokoCustomKeys = true;
const STANDALONE = {json.dumps(bool(standalone))};
const IN_COLAB = {json.dumps(bool(IN_COLAB))};
const API_TOKEN = {json.dumps(str(token))};
const ICO = {{
  pause: {json.dumps(icon("pause", "ico-sm"))},
  play: {json.dumps(icon("play", "ico-sm"))},
  trash: {json.dumps(icon("trash", "ico-sm"))},
  sliders: {json.dumps(icon("sliders", "ico-sm"))},
  download: {json.dumps(icon("download", "ico-sm"))},
  upload: {json.dumps(icon("upload_cloud", "ico-lg"))},
  plus: {json.dumps(icon("plus", "ico-sm"))},
  sparkle: {json.dumps(icon("sparkle", "ico-sm"))},
  search: {json.dumps(icon("search", "ico-lg"))},
  clipboard: {json.dumps(icon("clipboard", "ico-lg"))},
  copy: {json.dumps(icon("copy", "ico-sm"))},
  colab: {json.dumps(icon("colab", "ico-lg"))},
  arrowUp: {json.dumps(icon("arrow_up", "ico-sm"))},
  arrowDown: {json.dumps(icon("arrow_down", "ico-sm"))},
  kebab: {json.dumps(icon("more_vertical", "ico"))},
  saveDevice: {json.dumps(icon("save_device", "ico-sm"))},
  archive: {json.dumps(icon("archive", "ico-sm"))},
  scanShield: {json.dumps(icon("scan_shield", "ico-sm"))},
  folderOpen: {json.dumps(icon("folder_open", "ico-sm"))},
  zap: {json.dumps(icon("zap", "ico-sm"))},
  refresh: {json.dumps(icon("refresh", "ico-sm"))},
  tag: {json.dumps(icon("tag", "ico-sm"))},
  check: {json.dumps(icon("check", "ico-sm"))},
  alert: {json.dumps(icon("alert", "ico-sm"))},
  globe: {json.dumps(icon("globe", "ico-sm"))}
}};

let appState = null;
let statusFilter = 'all';
let queuePage = 1;
const QUEUE_PAGE_SIZE = 20;
let queueRegex = false;
let queueDeb = null;
let selectedIds = new Set();
let seenDoneIds = new Set();
let initializedDone = false;
let searchSource = 'all';
let searchPage = 1;
let searchHasMore = false;
let searchLoading = false;
let searchRegex = false;
let searchDeb = null;
let searchObserver = null;
let inspJobId = null;

function esc(s) {{
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}

function toast(msg, isErr) {{
  const el = document.getElementById('toast');
  el.innerHTML = (isErr ? ICO.alert : ICO.check) + '<span>' + esc(msg) + '</span>';
  el.classList.toggle('err', !!isErr);
  el.classList.add('show');
  clearTimeout(window._tt);
  window._tt = setTimeout(() => el.classList.remove('show'), 3200);
}}

async function apiCall(endpoint, payload) {{
  if (!STANDALONE && window.google && google.colab && google.colab.kernel) {{
    const fn = 'kyoko.' + endpoint.replace(/^api\\//, '');
    const res = await google.colab.kernel.invokeFunction(fn, payload ? [payload] : [], {{}});
    return res && res.data && res.data['application/json'] ? res.data['application/json'] : {{}};
  }}
  const url = '/' + (endpoint.startsWith('api/') ? endpoint : 'api/' + endpoint);
  const res = await fetch(url, {{
    method: 'POST',
    credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(payload || {{}})
  }});
  const data = await res.json().catch(() => ({{ ok: false, error: 'HTTP ' + res.status }}));
  if (res.status === 429) toast(data.error || 'Rate limit reached — please pause briefly', true);
  else if (res.status === 403 || res.status === 401) toast(data.error || 'Access denied', true);
  return data;
}}

function setStatusFilter(st) {{
  statusFilter = st;
  queuePage = 1;
  document.querySelectorAll('.seg-btn').forEach(b => b.classList.toggle('active', b.dataset.st === st));
  renderQueue();
}}

function toggleQueueRegex() {{
  queueRegex = !queueRegex;
  document.getElementById('q-regex').classList.toggle('active', queueRegex);
  renderQueue();
}}

function onQueueSearchInput() {{
  const loader = document.getElementById('q-searching');
  const val = (document.getElementById('q-filter').value || '').trim();
  if (val.length >= 1) {{
    loader.innerHTML = searchDotsHtml('Filtering queue');
    loader.classList.remove('hidden');
  }}
  clearTimeout(queueDeb);
  queueDeb = setTimeout(() => {{
    loader.classList.add('hidden');
    queuePage = 1;
    renderQueue();
  }}, 140);
}}

function fmtBytes(n) {{
  n = Number(n || 0);
  const u = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) {{ n /= 1024; i++; }}
  return n.toFixed(i === 0 ? 0 : (n < 10 ? 2 : 1)) + ' ' + u[i];
}}

function drawSpark(points) {{
  const c = document.getElementById('spark');
  if (!c) return;
  const ctx = c.getContext('2d');
  const w = c.width, h = c.height;
  ctx.clearRect(0, 0, w, h);
  const arr = (points && points.length) ? points : [0, 0];
  const max = Math.max(1, ...arr);
  const accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#d97757';
  ctx.beginPath();
  arr.forEach((v, idx) => {{
    const x = (idx / Math.max(1, arr.length - 1)) * w;
    const y = h - 4 - (v / max) * (h - 10);
    if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }});
  ctx.strokeStyle = accent;
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.lineTo(w, h);
  ctx.lineTo(0, h);
  ctx.closePath();
  ctx.fillStyle = accent + '26';
  ctx.fill();
}}

function notifyCompleted(jobs) {{
  const notifyOn = appState && appState.settings && appState.settings.notify_on_complete;
  if (!initializedDone) {{
    jobs.forEach(j => {{ if (j.status === 'complete' || j.status === 'seeding') seenDoneIds.add(j.id); }});
    initializedDone = true;
    return;
  }}
  jobs.forEach(j => {{
    if ((j.status === 'complete' || j.status === 'seeding') && !seenDoneIds.has(j.id)) {{
      seenDoneIds.add(j.id);
      if (notifyOn && 'Notification' in window && Notification.permission === 'granted') {{
        try {{ new Notification('KYOKO — Download Complete', {{ body: j.name }}); }} catch (e) {{}}
      }}
    }}
  }});
}}

function updateUI(st) {{
  if (!st) return;
  appState = st;
  if (st.settings && st.settings.time_format) {{
    window.KYOKO_TIME_FORMAT = st.settings.time_format;
    try {{ localStorage.setItem('kyoko-time-format', st.settings.time_format); }} catch (e) {{}}
  }}
  const aggDl = Number(st.agg_dl || 0);
  const aggUl = Number(st.agg_ul || 0);
  const peakDl = Number(st.peak_dl || 0);
  const altOn = !!st.alt_speed_enabled;
  const lim = st.speed_limit || '0';
  document.getElementById('k-dl').textContent = fmtBytes(aggDl) + '/s';
  document.getElementById('k-dl-sub').textContent = 'Peak ' + fmtBytes(peakDl) + '/s';
  document.getElementById('k-ul').textContent = fmtBytes(aggUl) + '/s';
  document.getElementById('k-ul-sub').textContent = 'Limit ' + (altOn ? 'Alt active' : (lim && lim !== '0' ? lim : 'Unlimited'));

  const jobs = st.jobs || [];
  notifyCompleted(jobs);

  const actN = jobs.filter(j => ['downloading', 'metadata', 'seeding', 'queued', 'checking'].includes(j.status)).length;
  const pausedN = jobs.filter(j => j.status === 'paused').length;
  const doneN = jobs.filter(j => j.status === 'complete' || j.status === 'seeding').length;
  const errN = jobs.filter(j => j.status === 'error').length;
  const queuedN = jobs.filter(j => j.status === 'queued').length;

  document.getElementById('k-act').textContent = actN + ' Active';
  document.getElementById('k-act-sub').textContent = queuedN + ' queued';
  document.getElementById('k-done').textContent = doneN + ' Ready';
  document.getElementById('k-done-sub').textContent = fmtBytes(st.session_bytes || 0) + ' total';
  document.getElementById('k-disk').textContent = st.vm_free ? fmtBytes(st.vm_free) : '--';
  document.getElementById('k-disk-sub').textContent = 'Used ' + fmtBytes(st.storage_used || 0) + ' · ' + (st.tracker_count || 0) + ' trackers';

  document.getElementById('c-all').textContent = jobs.length;
  document.getElementById('c-active').textContent = actN;
  document.getElementById('c-paused').textContent = pausedN;
  document.getElementById('c-done').textContent = doneN;
  document.getElementById('c-error').textContent = errN;

  document.getElementById('btn-pause-all').classList.toggle('hidden', actN === 0);
  document.getElementById('btn-resume-all').classList.toggle('hidden', pausedN === 0);
  document.getElementById('btn-clear-done').classList.toggle('hidden', doneN === 0);

  const altBtn = document.getElementById('btn-alt');
  if (altBtn) altBtn.classList.toggle('active', altOn);

  drawSpark(st.sparkline || []);
  syncCustomSearchPills(st.settings && st.settings.custom_search_urls || []);
  // Don't re-render while a kebab menu is open so clicks stay smooth
  if (!document.querySelector('.kebab-menu.open')) renderQueue();
}}

function syncCustomSearchPills(customs) {{
  const wrap = document.getElementById('s-sources');
  if (!wrap) return;
  wrap.querySelectorAll('.s-pill.custom-pill').forEach(e => e.remove());
  (customs || []).forEach(c => {{
    const b = document.createElement('button');
    b.className = 's-pill custom-pill' + (searchSource === 'custom:' + c.id ? ' active' : '');
    b.dataset.src = 'custom:' + c.id;
    b.innerHTML = ICO.globe + '<span>' + esc(c.name) + '</span>';
    b.onclick = () => setSearchSource('custom:' + c.id);
    wrap.appendChild(b);
  }});
}}

function getFilteredJobs() {{
  const jobs = (appState && appState.jobs) ? [...appState.jobs] : [];
  const cat = document.getElementById('cat-filter').value;
  const rawQ = (document.getElementById('q-filter').value || '').trim();
  const q = rawQ.toLowerCase();
  const sort = document.getElementById('sort-by').value;
  let rx = null;
  if (rawQ && queueRegex) {{
    try {{ rx = new RegExp(rawQ, 'i'); }}
    catch (e) {{ toast('Invalid regex pattern', true); return []; }}
  }}

  let out = jobs.filter(j => {{
    if (statusFilter === 'active' && !['downloading', 'metadata', 'seeding', 'queued', 'checking'].includes(j.status)) return false;
    if (statusFilter === 'paused' && j.status !== 'paused') return false;
    if (statusFilter === 'done' && !['complete', 'seeding'].includes(j.status)) return false;
    if (statusFilter === 'error' && j.status !== 'error') return false;
    if (cat !== 'all' && (j.category || 'Default') !== cat) return false;
    const hay = (j.name || '') + ' ' + (j.category || '');
    if (rx) {{ if (!rx.test(hay)) return false; }}
    else if (q && !hay.toLowerCase().includes(q)) return false;
    return true;
  }});

  out.sort((a, b) => {{
    if (sort === 'speed') return (b.dl_speed || 0) - (a.dl_speed || 0);
    if (sort === 'progress') return (b.progress || 0) - (a.progress || 0);
    if (sort === 'size') return (b.total_bytes || 0) - (a.total_bytes || 0);
    if (sort === 'name') return String(a.name || '').localeCompare(String(b.name || ''));
    return (b.added_at || 0) - (a.added_at || 0);
  }});
  return out;
}}

function updateBulkBar() {{
  const valid = new Set((appState && appState.jobs || []).map(j => j.id));
  selectedIds.forEach(id => {{ if (!valid.has(id)) selectedIds.delete(id); }});
  const bar = document.getElementById('bulk-bar');
  bar.classList.toggle('hidden', selectedIds.size === 0);
  document.getElementById('bulk-count').textContent = selectedIds.size + ' selected';
}}

function toggleSelect(id, checked) {{
  if (checked) selectedIds.add(id); else selectedIds.delete(id);
  updateBulkBar();
  const card = document.querySelector('.job-card[data-id="' + id + '"]');
  if (card) card.classList.toggle('selected', checked);
}}

function selectAllVisible() {{ getFilteredJobs().forEach(j => selectedIds.add(j.id)); updateBulkBar(); renderQueue(); }}
function clearSelection() {{ selectedIds.clear(); updateBulkBar(); renderQueue(); }}

function statusPill(st) {{
  const map = {{
    downloading: ['Downloading', 'pill-accent'],
    metadata: ['Metadata', 'pill-info'],
    queued: ['Queued', 'pill'],
    paused: ['Paused', 'pill-warn'],
    complete: ['Completed', 'pill-success'],
    seeding: ['Seeding', 'pill-success'],
    checking: ['Checking', 'pill-info'],
    error: ['Error', 'pill-error']
  }};
  const [label, cls] = map[st] || [st || 'Unknown', 'pill'];
  return '<span class="pill ' + cls + '">' + esc(label) + '</span>';
}}

function renderQueue() {{
  const box = document.getElementById('queue-list');
  const pager = document.getElementById('queue-pager');
  const allJobs = (appState && appState.jobs) ? appState.jobs : [];
  updateBulkBar();

  if (allJobs.length === 0) {{
    pager.classList.add('hidden');
    box.innerHTML = `
      <div class="empty-shell">
        <div class="empty-badge">${{ICO.sparkle}}<span>Ready for your first transfer</span></div>
        <h3 class="empty-title">Your queue is clear</h3>
        <p class="empty-sub">Paste a magnet URI above, drop a .torrent file, search public sources, or publish your own torrent from Upload.</p>
        <div class="onboard-grid">
          <div class="onboard-card" onclick="pasteFromClipboard()">
            <div class="onboard-ico">${{ICO.clipboard}}</div>
            <h4>Quick Paste Magnet</h4>
            <p>Pull a magnet link or info-hash straight from your clipboard into the queue in one click.</p>
          </div>
          <div class="onboard-card" onclick="openSearch()">
            <div class="onboard-ico">${{ICO.search}}</div>
            <h4>Live Multi-Source Search</h4>
            <p>Type even a single letter to search APIBay, Internet Archive, YTS, and custom endpoints with seeder filters.</p>
          </div>
          <div class="onboard-card" onclick="window.location.href='/upload'">
            <div class="onboard-ico">${{ICO.upload}}</div>
            <h4>Create &amp; Share Torrents</h4>
            <p>Package any local file or folder into a real .torrent + Magnet URI and seed it immediately.</p>
          </div>
        </div>
      </div>`;
    return;
  }}

  const list = getFilteredJobs();
  if (list.length === 0) {{
    pager.classList.add('hidden');
    box.innerHTML = '<div class="empty-shell"><h3 class="empty-title">No matching transfers</h3><p class="empty-sub">Try clearing your category or search filter to see all ' + allJobs.length + ' items.</p></div>';
    return;
  }}

  const totalPages = Math.max(1, Math.ceil(list.length / QUEUE_PAGE_SIZE));
  if (queuePage > totalPages) queuePage = totalPages;
  const start = (queuePage - 1) * QUEUE_PAGE_SIZE;
  const slice = list.slice(start, start + QUEUE_PAGE_SIZE);

  box.innerHTML = slice.map(j => {{
    const pct = Math.max(0, Math.min(100, Number(j.progress || 0)));
    const barCls = (j.status === 'complete' || j.status === 'seeding') ? 'done' : (j.status === 'paused' ? 'paused' : (j.status === 'error' ? 'error' : ''));
    const sel = selectedIds.has(j.id);
    const isPaused = j.status === 'paused' || j.status === 'error';
    const primaryBtn = isPaused
      ? `<button class="btn btn-sm" type="button" onclick="runAction('resume','${{j.id}}')">${{ICO.play}}<span>Resume</span></button>`
      : `<button class="btn btn-sm" type="button" onclick="runAction('pause','${{j.id}}')">${{ICO.pause}}<span>Pause</span></button>`;
    const jobPath = j.save_path || j.save_dir || '';
    const showSaveBtn = window.kyokoShouldShowSaveBtn ? window.kyokoShouldShowSaveBtn() : true;
    const saveLbl = window.kyokoSaveBtnLabel ? window.kyokoSaveBtnLabel() : 'Save to Device';
    const dlMenu = !showSaveBtn ? '' : (
      `<button class="kebab-item" type="button" onclick="closeAllPopovers();saveJobToDevice('${{j.id}}')">${{ICO.saveDevice}}<span>${{saveLbl}}</span></button>`
    );
    const copyPathMenu = jobPath
      ? `<button class="kebab-item" type="button" onclick="closeAllPopovers();kyokoCopyPath(${{JSON.stringify(jobPath)}})">${{ICO.copy}}<span>Copy Path</span></button>`
      : '';
    return `
      <article class="job-card ${{sel ? 'selected' : ''}}" data-id="${{j.id}}">
        <div class="job-top">
          <div class="job-title-wrap">
            <input class="job-check" type="checkbox" ${{sel ? 'checked' : ''}} onchange="toggleSelect('${{j.id}}', this.checked)" aria-label="Select transfer">
            ${{window.kyokoThumbHtml ? kyokoThumbHtml(j.name, j.category, j.save_path || j.save_dir || '') : ''}}
            <div class="job-info">
              <div class="job-name">${{esc(j.name)}}</div>
              ${{(j.save_dir || j.save_path) ? `<div class="save-path-hint" title="${{esc(j.save_path || j.save_dir)}}">Saved in: ${{esc(j.save_path || j.save_dir)}}</div>` : ''}}
              <div class="job-meta-row">
                ${{statusPill(j.status)}}
                <span class="pill meta-extra">${{ICO.tag}}${{esc(j.category || 'Default')}}</span>
                <span class="mono">${{pct.toFixed(1)}}%</span>
                <span class="mono">${{esc(j.done_h || '0 B')}} / ${{esc(j.total_h || '--')}}</span>
                ${{j.sequential ? '<span class="pill pill-info meta-extra">Sequential</span>' : ''}}
                ${{j.error ? '<span class="pill pill-error">' + esc(j.error) + '</span>' : ''}}
              </div>
              <div class="job-extra-row">
                <span>DL: ${{esc(j.dl_speed_h || '0 B/s')}}</span>
                <span>UL: ${{esc(j.ul_speed_h || '0 B/s')}}</span>
                <span>Peers: ${{j.peers || 0}} (Seeders: ${{j.seeders || 0}})</span>
                <span>ETA: ${{esc(j.eta_h || '--')}}</span>
                ${{j.ratio != null ? `<span>Ratio: ${{Number(j.ratio).toFixed(2)}}</span>` : ''}}
              </div>
            </div>
          </div>
          <div class="job-actions">
            ${{primaryBtn}}
            <div class="kebab-wrap">
              <button class="icon-btn sm" type="button" onclick="toggleKebab(this, event)" title="More actions" aria-label="More actions">${{ICO.kebab}}</button>
              <div class="kebab-menu" onclick="event.stopPropagation()">
                <button class="kebab-item" type="button" onclick="closeAllPopovers();openInspector('${{j.id}}')">${{ICO.sliders}}<span>Inspect &amp; Files</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();runAction('move_job','${{j.id}}',{{direction:'up'}})">${{ICO.arrowUp}}<span>Move Up</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();runAction('move_job','${{j.id}}',{{direction:'down'}})">${{ICO.arrowDown}}<span>Move Down</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();openInFolder('${{j.id}}')">${{ICO.folderOpen}}<span>Open in Folder</span></button>
                ${{copyPathMenu}}
                ${{dlMenu}}
                <div class="kebab-div"></div>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();runAction('force_start','${{j.id}}')">${{ICO.zap}}<span>Force Start</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();scanJobSecurity('${{j.id}}')">${{ICO.scanShield}}<span>SHA-512 &amp; Malware Scan</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();runAction('recheck','${{j.id}}')">${{ICO.refresh}}<span>Recheck Integrity</span></button>
                <div class="kebab-div"></div>
                <button class="kebab-item danger" type="button" onclick="closeAllPopovers();runAction('remove','${{j.id}}')">${{ICO.trash}}<span>Remove Transfer</span></button>
              </div>
            </div>
          </div>
        </div>
        <div class="pbar"><div class="pbar-fill ${{barCls}}" style="width:${{pct}}%"></div></div>
        <div class="job-stats">
          <div class="job-stats-group mono">
            <span>DL ${{esc(j.dl_speed_h || '0 B/s')}}</span>
            <span>UL ${{esc(j.ul_speed_h || '0 B/s')}}</span>
            <span>Peers ${{j.peers || 0}}</span>
            <span>Seeds ${{j.seeds || 0}}</span>
            <span>Ratio ${{Number(j.ratio || 0).toFixed(2)}}</span>
          </div>
          <div class="mono">ETA ${{esc(j.eta_h || '--')}}</div>
        </div>
      </article>`;
  }}).join('');

  if (list.length > QUEUE_PAGE_SIZE) {{
    pager.classList.remove('hidden');
    document.getElementById('queue-page-info').textContent = 'Page ' + queuePage + ' of ' + totalPages + ' (' + list.length + ' transfers)';
    document.getElementById('q-prev').disabled = queuePage <= 1;
    document.getElementById('q-next').disabled = queuePage >= totalPages;
  }} else {{
    pager.classList.add('hidden');
  }}
}}

function changeQueuePage(delta) {{ queuePage = Math.max(1, queuePage + delta); renderQueue(); }}

async function openInFolder(jid) {{
  const res = await apiCall('action', {{ action: 'open_in_folder', job_id: jid }});
  if (res.ok) toast(res.opened ? ('Opened ' + res.folder) : ('Saved in ' + res.folder));
  else toast(res.error || 'Could not open folder', true);
}}

async function addFromComposer() {{
  const ta = document.getElementById('magnet-in');
  const text = (ta.value || '').trim();
  if (!text) {{ toast('Paste a magnet link, hash, or .torrent URL first', true); return; }}
  const res = await apiCall('add', {{
    text,
    category: document.getElementById('add-cat').value,
    start_paused: document.getElementById('add-paused').checked
  }});
  if (document.getElementById('add-seq').checked) await apiCall('action', {{ action: 'set_sequential', enabled: true }});
  if (res.state) updateUI(res.state);
  if (res.ok) {{ ta.value = ''; toast('Added ' + (res.added || 1) + ' transfer(s) to queue'); }}
  else toast(res.error || 'Could not add transfer', true);
}}

async function pasteFromClipboard() {{
  try {{
    const txt = await navigator.clipboard.readText();
    if (!txt || !txt.trim()) {{ toast('Clipboard is empty', true); return; }}
    const ta = document.getElementById('magnet-in');
    ta.value = (ta.value ? ta.value + '\\n' : '') + txt.trim();
    ta.focus();
    toast('Pasted from clipboard');
  }} catch (e) {{
    toast('Clipboard permission denied — press Ctrl+V in the box', true);
    document.getElementById('magnet-in').focus();
  }}
}}

async function handleTorrentFiles(files) {{
  if (!files || !files.length) return;
  const uploads = [];
  for (const f of files) {{
    const b64 = await new Promise((resolve) => {{
      const r = new FileReader();
      r.onload = () => resolve(String(r.result || '').split(',')[1] || '');
      r.readAsDataURL(f);
    }});
    uploads.push({{ name: f.name, content_b64: b64 }});
  }}
  const res = await apiCall('add', {{
    files: uploads,
    category: document.getElementById('add-cat').value,
    start_paused: document.getElementById('add-paused').checked
  }});
  if (res.state) updateUI(res.state);
  toast(res.ok ? ('Imported ' + uploads.length + ' .torrent file(s)') : (res.error || 'Import failed'), !res.ok);
}}

async function runAction(action, jobId, extra) {{
  const res = await apiCall('action', Object.assign({{ action, job_id: jobId }}, extra || {{}}));
  if (res.state) updateUI(res.state);
  if (!res.ok && res.error) toast(res.error, true);
  return res;
}}

async function runBulk(sub) {{
  if (!selectedIds.size) return;
  const res = await apiCall('action', {{ action: 'bulk_action', sub_action: sub, job_ids: Array.from(selectedIds) }});
  if (res.state) updateUI(res.state);
  clearSelection();
  toast('Updated ' + (res.affected || 0) + ' transfer(s)');
}}

async function toggleAltSpeed() {{
  const cur = !!(appState && appState.alt_speed_enabled);
  const res = await runAction('toggle_alt_speed', null, {{ enabled: !cur }});
  if (res.ok) toast(!cur ? 'Alternative speed limit enabled' : 'Alternative speed limit disabled');
}}

async function mountColabDrive() {{
  const res = await runAction('mount_drive');
  toast(res.ok ? 'Google Drive mounted' : 'Drive mount failed', !res.ok);
}}

/* Live Multi-Source Search (No Search button — triggers from 1st letter with jumping 3-dot loader + Seeders + Regex + Pagination + Lazy Load) */
function openSearch() {{
  document.getElementById('search-bg').classList.add('open');
  document.getElementById('search-drawer').classList.add('open');
  setTimeout(() => document.getElementById('s-input').focus(), 80);
}}
function closeSearch() {{
  document.getElementById('search-bg').classList.remove('open');
  document.getElementById('search-drawer').classList.remove('open');
}}
function setSearchSource(src) {{
  searchSource = src;
  document.querySelectorAll('#s-sources .s-pill').forEach(b => b.classList.toggle('active', b.dataset.src === src));
  const q = document.getElementById('s-input').value.trim();
  if (q) runSearch(1, false);
}}
function toggleSearchRegex() {{
  searchRegex = !searchRegex;
  document.getElementById('s-regex').classList.toggle('active', searchRegex);
  const q = document.getElementById('s-input').value.trim();
  if (q) runSearch(1, false);
}}
function onTorrentSearchInput() {{
  const q = document.getElementById('s-input').value.trim();
  clearTimeout(searchDeb);
  if (!q) {{
    document.getElementById('s-status').textContent = '';
    document.getElementById('s-results').innerHTML = '';
    document.getElementById('s-pager').classList.add('hidden');
    document.getElementById('s-sentinel').classList.add('hidden');
    return;
  }}
  document.getElementById('s-results').innerHTML = searchDotsHtml('Searching sources');
  document.getElementById('s-pager').classList.add('hidden');
  searchDeb = setTimeout(() => runSearch(1, false), 260);
}}

async function runSearch(page, append) {{
  const q = document.getElementById('s-input').value.trim();
  if (!q || searchLoading) return;
  searchLoading = true;
  searchPage = Math.max(1, page || 1);
  const minSeeders = Number(document.getElementById('s-seeders').value || 0);
  const statusEl = document.getElementById('s-status');
  const listEl = document.getElementById('s-results');
  const pagerEl = document.getElementById('s-pager');
  const sentEl = document.getElementById('s-sentinel');

  if (!append) {{
    listEl.innerHTML = searchDotsHtml('Searching sources');
    pagerEl.classList.add('hidden');
  }} else {{
    sentEl.innerHTML = searchDotsHtml('Loading more');
    sentEl.classList.remove('hidden');
  }}

  try {{
    const res = await apiCall('action', {{
      action: 'search', query: q, source: searchSource,
      page: searchPage, page_size: 12,
      min_seeders: minSeeders, regex: searchRegex
    }});
    if (!res.ok) {{
      listEl.innerHTML = '<div style="padding:18px;color:var(--error);font-size:13px">' + esc(res.error || 'Search failed') + '</div>';
      pagerEl.classList.add('hidden');
      sentEl.classList.add('hidden');
      return;
    }}
    const items = res.results || [];
    const total = res.total || 0;
    const totalPages = res.total_pages || 1;
    searchHasMore = !!res.has_more;

    statusEl.textContent = total + ' result(s)' + (minSeeders ? ' · ' + minSeeders + '+ seeders' : '');
    const html = items.map(it => `
      <div class="s-item">
        <div class="s-title">${{esc(it.name)}}</div>
        <div class="s-row">
          <div class="s-meta mono">
            <span>${{esc(it.size_h || fmtBytes(it.size))}}</span>
            <span class="pill pill-success">S:${{it.seeders || 0}}</span>
            <span class="pill">L:${{it.leechers || 0}}</span>
            <span class="pill">${{esc(it.source || 'Web')}}</span>
          </div>
          <button class="btn btn-sm btn-primary" type="button" onclick="addSearchMagnet(${{JSON.stringify(it.magnet || '')}})">${{ICO.plus}}<span>Add</span></button>
        </div>
      </div>`).join('');

    if (append) listEl.insertAdjacentHTML('beforeend', html);
    else listEl.innerHTML = html || '<div style="padding:24px;text-align:center;color:var(--fg-3)">No results found.</div>';

    if (total > 0 && totalPages > 1) {{
      pagerEl.classList.remove('hidden');
      document.getElementById('s-page-info').textContent = 'Page ' + searchPage + ' of ' + totalPages;
      document.getElementById('s-prev').disabled = searchPage <= 1;
      document.getElementById('s-next').disabled = !searchHasMore;
    }} else {{
      pagerEl.classList.add('hidden');
    }}
    sentEl.innerHTML = searchHasMore ? searchDotsHtml('Scroll for more') : '';
    sentEl.classList.toggle('hidden', !searchHasMore);
  }} catch (e) {{
    statusEl.textContent = 'Search failed';
  }} finally {{
    searchLoading = false;
  }}
}}

async function addSearchMagnet(mag) {{
  if (!mag) return;
  const res = await apiCall('add', {{ text: mag, category: document.getElementById('add-cat').value }});
  if (res.state) updateUI(res.state);
  toast(res.ok ? 'Added to queue' : (res.error || 'Failed to add'), !res.ok);
}}

function toggleCustomUrlPanel() {{
  const p = document.getElementById('custom-url-panel');
  const b = document.getElementById('btn-custom-url-pill');
  const show = p.classList.contains('hidden');
  p.classList.toggle('hidden', !show);
  if (b) b.classList.toggle('active', show);
  if (show) document.getElementById('s-custom-url')?.focus();
}}
async function runCustomUrlSearch() {{
  const url = (document.getElementById('s-custom-url')?.value || '').trim();
  const q = (document.getElementById('s-input')?.value || '').trim();
  const save = !!document.getElementById('s-custom-save')?.checked;
  if (!url) {{ toast('Enter a torrent website URL, RSS feed, or template URL', true); return; }}
  const stEl = document.getElementById('s-status');
  const box = document.getElementById('s-results');
  stEl.innerHTML = searchDotsHtml('Auto-detecting & querying custom URL');
  const res = await apiCall('action', {{ action: 'search_custom_url', url, query: q, save_source: save }});
  if (!res.ok) {{
    stEl.textContent = res.error || 'Custom URL search failed';
    toast(res.error || 'Custom URL search failed', true);
    return;
  }}
  const items = res.results || [];
  stEl.textContent = `Found ${{items.length}} result(s) from ${{res.source || 'Custom URL'}} (detected: ${{res.detected_type || 'index'}})`;
  if (!items.length) {{
    box.innerHTML = '<div style="padding:18px;text-align:center;color:var(--fg-3);font-size:13px">No magnets or .torrent links detected on that page. Try a template URL with <code>{{q}}</code> or a direct torrent index.</div>';
    return;
  }}
  box.innerHTML = items.map(it => `
    <div class="s-item">
      <div class="s-item-info">
        <div class="s-item-name">${{esc(it.name)}}</div>
        <div class="s-item-meta"><span>${{esc(it.source || 'Custom')}}</span><span>${{it.size ? fmtBytes(it.size) : '--'}}</span><span>S:${{it.seeders || 0}}</span></div>
      </div>
      <button class="btn btn-sm btn-primary" type="button" onclick="addFromSearch(${{JSON.stringify(it.magnet)}})">${{ICO.plus}}<span>Add</span></button>
    </div>`).join('');
  if (save) toast('Custom URL saved to Settings sources');
}}

/* Multiselect Zip & Save to Device + SHA-512 Malware Scanner */
async function saveJobToDevice(jid) {{
  toast('Preparing file for download...');
  const res = await apiCall('action', {{ action: 'zip_items', job_ids: [jid], archive_name: 'kyoko_' + jid + '.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    toast((res.zipped ? 'Saving archive ' : 'Streaming direct file ') + (res.filename || 'download'));
  }} else if (res.open_inspector) {{
    toast(res.error || 'Opening File Inspector (Never ZIP mode)...');
    openInspector(jid);
  }} else {{
    toast(res.error || 'No completed files found on disk yet', true);
  }}
}}

async function runBulkZip() {{
  if (!selectedIds.size) return;
  toast('Zipping ' + selectedIds.size + ' selected item(s)...');
  const res = await apiCall('action', {{ action: 'zip_items', job_ids: Array.from(selectedIds), archive_name: 'kyoko_selected.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    toast('Downloading ' + (res.filename || 'kyoko_selected.zip') + ' (' + (res.files_count || 0) + ' files)');
  }} else {{
    toast(res.error || 'Could not create zip archive', true);
  }}
}}

async function scanJobSecurity(jid) {{
  toast('Running SHA-512 & malware safety scan...');
  const res = await apiCall('action', {{ action: 'scan_item', job_id: jid }});
  if (!res.ok) {{ toast(res.error || 'Scan failed', true); return; }}
  const badge = res.safe ? 'CLEAN (No threats detected)' : ('RISK: ' + String(res.risk || 'warning').toUpperCase());
  const findingsHtml = (res.findings || []).length
    ? res.findings.map(f => `<div class="insp-row"><span style="color:var(--warn)">${{esc(f.file)}}</span><span style="font-size:12px;color:var(--fg-3)">${{esc(f.reason)}}</span></div>`).join('')
    : '<div style="font-size:12.5px;color:var(--ok)">Zero suspicious extensions, double-extensions, or executable headers detected.</div>';
  document.getElementById('insp-title').textContent = 'SHA-512 & Malware Scan';
  document.getElementById('insp-bg').classList.add('open');
  document.getElementById('insp-drawer').classList.add('open');
  document.getElementById('insp-body').innerHTML = `
    <div class="insp-row"><span>Target</span><span class="mono">${{esc(res.name || '--')}}</span></div>
    <div class="insp-row"><span>Verdict</span><strong style="color:${{res.safe ? 'var(--ok)' : 'var(--error)'}}">${{badge}}</strong></div>
    <div class="insp-row"><span>Files Scanned</span><span class="mono">${{res.files_scanned || 0}}</span></div>
    <div style="margin-top:8px;font-size:12px;color:var(--fg-3)">SHA-512 Checksum</div>
    <div class="mono" style="font-size:11px;word-break:break-all;background:var(--surface-2);padding:8px;border-radius:8px">${{esc(res.sha512 || '--')}}</div>
    <div style="margin-top:8px;font-size:12px;color:var(--fg-3)">RSA-2048 + SHA-512 Signature (Key ${{esc(res.rsa_fingerprint || '')}})</div>
    <div class="mono" style="font-size:10.5px;word-break:break-all;background:var(--surface-2);padding:8px;border-radius:8px;max-height:76px;overflow:auto">${{esc(res.rsa_signature_sha512 || '--')}}</div>
    <h4 style="margin:10px 0 4px;font-size:13px;color:var(--fg-2)">Findings</h4>
    <div class="insp-list">${{findingsHtml}}</div>
  `;
}}

/* Full Torrent Details / Inspector (with Searchable + Paginated Files & Trackers + Multiselect Zip) */
let _inspFiles = [], _inspTrackers = [], _inspFilePage = 1, _inspTrPage = 1, _inspFileRx = false, _inspTrRx = false;
const _INSP_PS = 12;

async function openInspector(jid) {{
  inspJobId = jid;
  _inspFilePage = 1; _inspTrPage = 1; _inspFileRx = false; _inspTrRx = false;
  document.getElementById('insp-bg').classList.add('open');
  document.getElementById('insp-drawer').classList.add('open');
  document.getElementById('insp-body').innerHTML = searchDotsHtml('Loading torrent details');
  const res = await apiCall('action', {{ action: 'get_details', job_id: jid }});
  if (!res.ok) {{
    document.getElementById('insp-body').innerHTML = '<div style="color:var(--error)">' + esc(res.error || 'Not found') + '</div>';
    return;
  }}
  document.getElementById('insp-title').textContent = res.name || 'Torrent Details';
  _inspFiles = res.files || [];
  _inspTrackers = res.trackers || [];
  const jobObj = (lastState.jobs || []).find(x => x.id === jid) || {{}};
  document.getElementById('insp-body').innerHTML = `
    <div class="insp-row"><span>Info-Hash</span><span class="mono" style="font-size:11.5px;color:var(--fg-3)">${{esc(res.info_hash || jobObj.info_hash || '--')}}</span></div>
    <div class="insp-row"><span>Save Path</span><span class="mono" style="font-size:11.5px;color:var(--fg-3)">${{esc(res.save_dir || '--')}}</span></div>
    <div class="insp-row"><span>Size / Progress</span><span class="mono">${{fmtBytes(jobObj.total_size || 0)}} &middot; ${{(jobObj.progress || 0).toFixed(1)}}%</span></div>
    <div class="insp-row"><span>Seeders / Peers</span><span class="mono">${{jobObj.seeders || 0}} seeders &middot; ${{jobObj.peers || 0}} peers</span></div>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">
      <button class="btn btn-sm btn-primary" type="button" onclick="saveJobToDevice('${{jid}}')">${{ICO.saveDevice}}<span>Save to Device</span></button>
      <button class="btn btn-sm" type="button" onclick="scanJobSecurity('${{jid}}')">${{ICO.scanShield}}<span>SHA-512 Scan</span></button>
      <button class="btn btn-sm" type="button" onclick="runAction('force_start','${{jid}}')">${{ICO.zap}}<span>Force Start</span></button>
      <button class="btn btn-sm" type="button" onclick="runAction('recheck','${{jid}}')">${{ICO.refresh}}<span>Recheck</span></button>
      <button class="btn btn-sm" type="button" onclick="openInFolder('${{jid}}')">${{ICO.folderOpen}}<span>Open Folder</span></button>
    </div>

    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin:12px 0 6px">
      <h4 style="margin:0;font-size:13px;color:var(--fg-2)">Files (${{_inspFiles.length}})</h4>
      <div class="search-field" style="max-width:240px;height:32px">
        <svg class="ico s-ico" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <input id="insp-f-q" class="input" type="search" placeholder="" aria-label="Search files" style="height:32px;font-size:12.5px" oninput="_inspFilePage=1;renderInspFiles()">
        <button class="regex-btn" id="insp-f-rx" type="button" title="Toggle regex" onclick="_inspFileRx=!_inspFileRx;this.classList.toggle('active',_inspFileRx);_inspFilePage=1;renderInspFiles()">.*</button>
      </div>
    </div>
    <div class="insp-list" id="insp-files-list"></div>
    <div class="pagination hidden" id="insp-files-pager" style="margin:6px 0">
      <span id="insp-files-pinfo" style="font-size:11.5px"></span>
      <div class="page-btns">
        <button class="btn btn-sm" type="button" onclick="if(_inspFilePage>1){{_inspFilePage--;renderInspFiles();}}">Prev</button>
        <button class="btn btn-sm" type="button" onclick="_inspFilePage++;renderInspFiles();">Next</button>
      </div>
    </div>
    ${{_inspFiles.length ? '<div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:6px"><button class="btn btn-sm btn-primary" type="button" onclick="applySelectedFiles()">Apply File Selection</button><button class="btn btn-sm" type="button" onclick="zipSelectedInspFiles()">Zip Selected (.zip)</button></div>' : ''}}

    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;margin:14px 0 6px">
      <h4 style="margin:0;font-size:13px;color:var(--fg-2)">Trackers &amp; Seeders (${{_inspTrackers.length}})</h4>
      <div class="search-field" style="max-width:240px;height:32px">
        <svg class="ico s-ico" viewBox="0 0 24 24"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <input id="insp-t-q" class="input" type="search" placeholder="" aria-label="Search trackers" style="height:32px;font-size:12.5px" oninput="_inspTrPage=1;renderInspTrackers()">
        <button class="regex-btn" id="insp-t-rx" type="button" title="Toggle regex" onclick="_inspTrRx=!_inspTrRx;this.classList.toggle('active',_inspTrRx);_inspTrPage=1;renderInspTrackers()">.*</button>
      </div>
    </div>
    <div class="insp-list" id="insp-tr-list" style="max-height:150px;overflow-y:auto"></div>
    <div class="pagination hidden" id="insp-tr-pager" style="margin:6px 0">
      <span id="insp-tr-pinfo" style="font-size:11.5px"></span>
      <div class="page-btns">
        <button class="btn btn-sm" type="button" onclick="if(_inspTrPage>1){{_inspTrPage--;renderInspTrackers();}}">Prev</button>
        <button class="btn btn-sm" type="button" onclick="_inspTrPage++;renderInspTrackers();">Next</button>
      </div>
    </div>
    <textarea id="add-tr-in" class="textarea" rows="2" placeholder="Add tracker URLs (one per line)"></textarea>
    <button class="btn btn-sm" type="button" onclick="submitTrackers()">${{ICO.plus}}<span>Add Trackers</span></button>
  `;
  renderInspFiles();
  renderInspTrackers();
  if (window.kyokoAttachSearchHistory) {{
    kyokoAttachSearchHistory(document.getElementById('insp-f-q'), 'inspector_files');
    kyokoAttachSearchHistory(document.getElementById('insp-t-q'), 'inspector_trackers');
  }}
}}

function renderInspFiles() {{
  const q = (document.getElementById('insp-f-q')?.value || '').trim();
  const list = _inspFiles.filter(f => window.kyokoMatch(f.path || '', q, _inspFileRx));
  const totalPages = Math.max(1, Math.ceil(list.length / _INSP_PS));
  if (_inspFilePage > totalPages) _inspFilePage = totalPages;
  const slice = list.slice((_inspFilePage - 1) * _INSP_PS, _inspFilePage * _INSP_PS);
  const el = document.getElementById('insp-files-list');
  el.innerHTML = slice.length
    ? slice.map(f => `<div class="insp-row"><label style="display:flex;align-items:center;gap:8px;min-width:0"><input type="checkbox" class="f-sel" value="${{f.index}}" data-path="${{esc(f.abs_path || f.path || '')}}" ${{f.selected ? 'checked' : ''}}><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${{esc(f.path)}}</span></label><span class="mono" style="color:var(--fg-3)">${{fmtBytes(f.length)}}</span></div>`).join('')
    : '<div style="font-size:12.5px;color:var(--fg-3)">' + (_inspFiles.length ? 'No files match filter.' : 'Waiting for metadata...') + '</div>';
  const pager = document.getElementById('insp-files-pager');
  if (list.length > _INSP_PS) {{
    pager.classList.remove('hidden');
    document.getElementById('insp-files-pinfo').textContent = `Page ${{_inspFilePage}} / ${{totalPages}} (${{list.length}} files)`;
  }} else {{
    pager.classList.add('hidden');
  }}
}}

function renderInspTrackers() {{
  const q = (document.getElementById('insp-t-q')?.value || '').trim();
  const list = _inspTrackers.filter(t => window.kyokoMatch(typeof t === 'string' ? t : (t.url || JSON.stringify(t)), q, _inspTrRx));
  const totalPages = Math.max(1, Math.ceil(list.length / _INSP_PS));
  if (_inspTrPage > totalPages) _inspTrPage = totalPages;
  const slice = list.slice((_inspTrPage - 1) * _INSP_PS, _inspTrPage * _INSP_PS);
  const el = document.getElementById('insp-tr-list');
  el.innerHTML = slice.length
    ? slice.map(t => `<div class="insp-row"><span class="mono" style="font-size:11.5px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${{esc(typeof t === 'string' ? t : (t.url || ''))}}</span></div>`).join('')
    : '<div style="font-size:12.5px;color:var(--fg-3)">No trackers match filter.</div>';
  const pager = document.getElementById('insp-tr-pager');
  if (list.length > _INSP_PS) {{
    pager.classList.remove('hidden');
    document.getElementById('insp-tr-pinfo').textContent = `Page ${{_inspTrPage}} / ${{totalPages}} (${{list.length}} trackers)`;
  }} else {{
    pager.classList.add('hidden');
  }}
}}

async function zipSelectedInspFiles() {{
  const paths = Array.from(document.querySelectorAll('.f-sel:checked')).map(c => c.getAttribute('data-path')).filter(Boolean);
  if (!paths.length) {{ toast('Select at least one file to zip', true); return; }}
  const res = await apiCall('action', {{ action: 'zip_items', paths, job_ids: paths.length ? [] : [inspJobId], archive_name: 'kyoko_files.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    toast('Saving ' + res.filename + ' to device');
  }} else {{
    await saveJobToDevice(inspJobId);
  }}
}}

function closeInspector() {{ document.getElementById('insp-bg').classList.remove('open'); document.getElementById('insp-drawer').classList.remove('open'); }}
async function applySelectedFiles() {{
  const idxs = Array.from(document.querySelectorAll('.f-sel:checked')).map(c => Number(c.value));
  const res = await runAction('select_files', inspJobId, {{ indices: idxs }});
  toast(res.ok ? 'File selection updated' : (res.error || 'Update failed'), !res.ok);
}}
async function submitTrackers() {{
  const txt = (document.getElementById('add-tr-in').value || '').trim();
  if (!txt) return;
  const res = await runAction('add_trackers', inspJobId, {{ trackers: txt }});
  toast(res.ok ? 'Trackers added' : (res.error || 'Failed'), !res.ok);
}}

function openShortcuts() {{ document.getElementById('kbd-modal').classList.add('open'); }}
function closeShortcuts() {{ document.getElementById('kbd-modal').classList.remove('open'); }}

window.KYOKO_TOKEN = TOKEN;
window.KYOKO_TIME_FORMAT = {json.dumps(time_format)};
window.openSearchDrawer = openSearch;
window.kyokoToggleSelectAll = selectAllVisible;

document.addEventListener('DOMContentLoaded', () => {{
  if (window.kyokoAttachSearchHistory) {{
    kyokoAttachSearchHistory(document.getElementById('q-filter'), 'queue', () => onQueueSearchInput());
    kyokoAttachSearchHistory(document.getElementById('s-input'), 'torrents', () => runSearch(1, false));
  }}
  if (new URLSearchParams(location.search).get('search') === '1') openSearch();
}});

const comp = document.getElementById('composer');
comp.addEventListener('dragover', e => {{ e.preventDefault(); comp.classList.add('dragover'); }});
comp.addEventListener('dragleave', () => comp.classList.remove('dragover'));
comp.addEventListener('drop', e => {{ e.preventDefault(); comp.classList.remove('dragover'); handleTorrentFiles(e.dataTransfer.files); }});
document.getElementById('torrent-file').addEventListener('change', e => {{ handleTorrentFiles(e.target.files); e.target.value = ''; }});

(function initLazySearch() {{
  const sent = document.getElementById('s-sentinel');
  const root = document.getElementById('search-scroll');
  if (!sent || !('IntersectionObserver' in window)) return;
  searchObserver = new IntersectionObserver((entries) => {{
    if (entries[0].isIntersecting && searchHasMore && !searchLoading) runSearch(searchPage + 1, true);
  }}, {{ root, threshold: 0.15 }});
  searchObserver.observe(sent);
}})();

let _prevJobStatus = {{}};
let _pollFails = 0;
function setDashOffline(offline) {{
  const b = document.getElementById('offline-banner');
  if (b) b.classList.toggle('show', Boolean(offline));
  if (offline) {{
    const dl = document.getElementById('k-dl');
    const ul = document.getElementById('k-ul');
    const act = document.getElementById('k-act');
    if (dl) dl.textContent = '--';
    if (ul) ul.textContent = '--';
    if (act) act.textContent = 'Offline';
  }}
}}
async function pollLoop() {{
  try {{
    const st = await apiCall('poll', {{}});
    if (!st || !Array.isArray(st.jobs)) throw new Error('Invalid poll state');
    _pollFails = 0;
    setDashOffline(false);
    (st.jobs || []).forEach(j => {{
      const prev = _prevJobStatus[j.id];
      if (prev && prev !== 'complete' && j.status === 'complete' && window.kyokoNotify) {{
        kyokoNotify('KYOKO Download Complete', j.name || 'Transfer finished', 'complete');
      }} else if (prev && prev !== 'error' && j.status === 'error' && window.kyokoNotify) {{
        kyokoNotify('KYOKO Transfer Error', j.name || 'Download error', 'error');
      }}
      _prevJobStatus[j.id] = j.status;
    }});
    if (st && st.settings && window.kyokoApplyDisplayPrefs) window.kyokoApplyDisplayPrefs(st.settings);
    updateUI(st);
  }} catch (e) {{
    _pollFails += 1;
    if (_pollFails >= 2) setDashOffline(true);
  }}
}}
pollLoop();
setInterval(pollLoop, 1800);
</script>
</body>
</html>"""
    return html
