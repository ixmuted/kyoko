"""Hub workspace (/hub) renderer."""

import json
from kyoko.config import IN_COLAB, CONFIG
from kyoko.ui.components import (
    FONT_LINKS,
    FAVICON_TAG,
    render_topbar,
    render_footer,
    render_custom_dropdown,
)
from kyoko.ui.icons import icon
from kyoko.ui.scripts import THEME_INIT_SCRIPT, THEME_TOGGLE_SCRIPT
from kyoko.ui.styles import BASE_CSS, HUB_CSS

def build_ui_html(port, token, standalone=True, default_theme="system", time_format="12h"):
    cats = CONFIG.get("categories", ["Default", "Movies", "TV", "Games", "Software", "Music", "Anime", "Books"])
    add_cat_dd = render_custom_dropdown(
        "add-cat",
        [(c, c) for c in cats],
        selected_value=cats[0] if cats else "Default",
        aria_label="Category for new transfer",
        style="min-width:132px",
    )
    cat_filter_dd = render_custom_dropdown(
        "cat-filter",
        [("all", "All Categories")] + [(c, c) for c in cats],
        selected_value="all",
        onchange="queuePage=1;renderQueue()",
        aria_label="Filter by category",
        style="min-width:150px",
    )
    sort_dd = render_custom_dropdown(
        "sort-by",
        [
            ("added", "Newest first"),
            ("speed", "Download speed"),
            ("progress", "Progress"),
            ("size", "Total size"),
            ("name", "Name (A–Z)"),
        ],
        selected_value="added",
        onchange="queuePage=1;renderQueue()",
        aria_label="Sort transfers",
        style="min-width:146px",
    )
    seeder_dd = render_custom_dropdown(
        "s-seeders",
        [
            ("0", "Seeders: Any"),
            ("5", "Seeders: 5+"),
            ("20", "Seeders: 20+"),
            ("50", "Seeders: 50+"),
            ("100", "Seeders: 100+"),
        ],
        selected_value="0",
        onchange="if(document.getElementById('s-input').value.trim()) runSearch(1,false)",
        aria_label="Minimum seeders",
        class_name="align-right",
        style="min-width:146px",
    )
    colab_drive_btn = (
        f'<button class="btn" type="button" onclick="mountColabDrive()">{icon("colab", "ico-sm")}<span>Mount Drive</span></button>'
        if IN_COLAB
        else ""
    )

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hub — KYOKO</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}\n{HUB_CSS}</style>
<script>window.KYOKO_DEFAULT_THEME = {json.dumps(default_theme)};{THEME_INIT_SCRIPT}</script>
</head>
<body class="surface-app" data-tab="hub" id="top">
{render_topbar(active="hub", standalone=standalone)}
<main class="main">
  <div class="page wide">
    <div class="offline-banner" id="offline-banner" role="alert">
      {icon("alert", "ico")}<span>Engine unreachable — retrying connection to local server...</span>
    </div>

    <div class="page-head">
      <div>
        <h1 class="page-title">Hub</h1>
        <p class="page-sub">Manage active transfers, monitor throughput, and search public or custom torrent sources.</p>
      </div>
      <div class="page-actions">
        <button class="btn" id="btn-alt" type="button" onclick="toggleAltSpeed()" title="Toggle alternative speed limit (A)">{icon("gauge", "ico-sm")}<span>Alt Speed</span></button>
        <button class="btn primary" type="button" onclick="openSearch()" title="Search torrents (Ctrl+Shift+F)">{icon("search", "ico-sm")}<span>Search Torrents</span></button>
      </div>
    </div>

    <section class="stats" aria-label="Live telemetry">
      <div class="stat">
        <div class="stat-label">{icon("arrow_down", "ico-sm")}<span>Download</span></div>
        <div class="stat-value accent" id="k-dl">0 B/s</div>
        <div class="stat-sub" id="k-dl-sub">Peak 0 B/s</div>
        <canvas id="spark" class="stat-spark" width="220" height="28" aria-hidden="true"></canvas>
      </div>
      <div class="stat">
        <div class="stat-label">{icon("arrow_up", "ico-sm")}<span>Upload</span></div>
        <div class="stat-value" id="k-ul">0 B/s</div>
        <div class="stat-sub" id="k-ul-sub">Limit Unlimited</div>
      </div>
      <div class="stat">
        <div class="stat-label">{icon("activity", "ico-sm")}<span>Queue</span></div>
        <div class="stat-value" id="k-act">0 Active</div>
        <div class="stat-sub" id="k-act-sub">0 queued</div>
      </div>
      <div class="stat">
        <div class="stat-label">{icon("hard_drive", "ico-sm")}<span>Completed &amp; Disk</span></div>
        <div class="stat-value ok" id="k-done">0 Ready</div>
        <div class="stat-sub" id="k-disk-sub">Free --</div>
      </div>
    </section>

    <section class="composer" id="composer" style="margin-top:16px" aria-label="Add transfer">
      <input type="file" id="torrent-file" accept=".torrent" multiple hidden>
      <textarea id="magnet-in" class="composer-input" rows="2" placeholder="Paste magnet:? URI, 40-char info-hash, or .torrent URL — or drop .torrent files here..." aria-label="Magnet link or torrent URL"></textarea>
      <div class="composer-bar">
        <div class="composer-left">
          <button class="btn" type="button" onclick="document.getElementById('torrent-file').click()">{icon("upload_cloud", "ico-sm")}<span>Import .torrent</span></button>
          <button class="btn" type="button" onclick="pasteFromClipboard()">{icon("clipboard", "ico-sm")}<span>Paste</span></button>
          {add_cat_dd}
          {colab_drive_btn}
        </div>
        <div class="composer-right">
          <button class="btn primary" type="button" onclick="addFromComposer()">{icon("plus", "ico-sm")}<span>Add to Queue</span></button>
        </div>
      </div>
    </section>

    <section class="panel flush" style="margin-top:16px" aria-label="Transfer queue">
      <div class="panel-head">
        <div class="tabs" role="tablist">
          <button class="nav-pill active" data-st="all" type="button" onclick="setStatusFilter('all')">All <span class="pill-count" id="c-all">0</span></button>
          <button class="nav-pill" data-st="active" type="button" onclick="setStatusFilter('active')">Active <span class="pill-count" id="c-active">0</span></button>
          <button class="nav-pill" data-st="paused" type="button" onclick="setStatusFilter('paused')">Paused <span class="pill-count" id="c-paused">0</span></button>
          <button class="nav-pill" data-st="done" type="button" onclick="setStatusFilter('done')">Completed <span class="pill-count" id="c-done">0</span></button>
          <button class="nav-pill" data-st="error" type="button" onclick="setStatusFilter('error')">Errors <span class="pill-count" id="c-error">0</span></button>
        </div>
        <div class="queue-global-actions">
          <button class="btn sm" id="btn-pause-all" type="button" hidden onclick="runAction('pause_all')">{icon("pause", "ico-sm")}<span>Pause All</span></button>
          <button class="btn sm" id="btn-resume-all" type="button" hidden onclick="runAction('resume_all')">{icon("play", "ico-sm")}<span>Resume All</span></button>
          <button class="btn sm" id="btn-clear-done" type="button" hidden onclick="runAction('clear_finished')">{icon("trash", "ico-sm")}<span>Clear Completed</span></button>
        </div>
      </div>

      <div class="queue-subhead">
        <div class="queue-filters">
          <div class="search">
            {icon("search", "ico-sm")}
            <input id="q-filter" type="search" placeholder="Filter queue (regex active)..." aria-label="Filter queue" oninput="onQueueSearchInput()">
          </div>
          {cat_filter_dd}
          {sort_dd}
        </div>
      </div>

      <div class="bulk-bar" id="bulk-bar" hidden>
        <div class="bulk-left">
          <strong id="bulk-count">0 selected</strong>
          <button class="btn sm ghost" type="button" onclick="selectAllVisible()">Select all visible</button>
          <button class="btn sm ghost" type="button" onclick="clearSelection()">Clear</button>
        </div>
        <div class="bulk-right">
          <button class="btn sm" type="button" onclick="runBulk('pause')">{icon("pause", "ico-sm")}<span>Pause</span></button>
          <button class="btn sm" type="button" onclick="runBulk('resume')">{icon("play", "ico-sm")}<span>Resume</span></button>
          <button class="btn sm" type="button" onclick="runBulkZip()">{icon("archive", "ico-sm")}<span>Zip &amp; Save</span></button>
          <button class="btn sm danger" type="button" onclick="runBulk('remove')">{icon("trash", "ico-sm")}<span>Remove</span></button>
        </div>
      </div>

      <div id="queue-list" class="list"></div>

      <div class="pager" id="queue-pager" hidden>
        <span id="queue-page-info"></span>
        <div class="cluster">
          <button class="pager-btn" id="q-prev" type="button" onclick="changeQueuePage(-1)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
          <button class="pager-btn" id="q-next" type="button" onclick="changeQueuePage(1)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
        </div>
      </div>
    </section>
  </div>
  {render_footer(standalone=standalone)}
</main>

<!-- Search Torrents Drawer (Bordered title + Custom URL & Seeders only) -->
<div class="drawer-backdrop" id="search-bg" onclick="closeSearch()"></div>
<aside class="drawer" id="search-drawer" aria-label="Search Torrents">
  <div class="drawer-head">
    <span class="search-drawer-badge">{icon("torrent", "ico")}<span>Search Torrents</span></span>
    <button class="icon-btn sm" type="button" onclick="closeSearch()" aria-label="Close">{icon("x", "ico")}</button>
  </div>
  <div class="drawer-body" id="search-scroll">
    <div class="search block">
      {icon("search", "ico-sm")}
      <input id="s-input" type="search" placeholder="Search torrents (regex active)..." aria-label="Search torrents" oninput="onTorrentSearchInput()" onkeydown="if(event.key==='Enter') runSearch(1,false)">
    </div>
    <div class="s-controls">
      <button class="btn" id="btn-custom-url-pill" type="button" onclick="toggleCustomUrlPanel()">{icon("link", "ico-sm")}<span>Custom URL</span></button>
      {seeder_dd}
    </div>
    <div id="custom-url-panel" class="s-custom-box" hidden>
      <div class="cluster">
        <input id="s-custom-url" class="input mono grow" type="url" placeholder="https://archive.org or https://site/search?q={{q}}">
        <button class="btn primary sm" type="button" onclick="runCustomUrlSearch()">{icon("globe", "ico-sm")}<span>Search</span></button>
      </div>
      <label class="cluster" style="font-size:12.5px;color:var(--fg-3);cursor:pointer">
        <input type="checkbox" id="s-custom-save">
        <span>Save as persistent source in Settings</span>
      </label>
    </div>
    <div id="s-status" class="muted" style="font-size:12.5px"></div>
    <div id="s-results" class="stack" style="gap:8px"></div>
    <div id="s-sentinel" hidden></div>
    <div class="pager" id="s-pager" hidden style="padding:12px 0 0">
      <span id="s-page-info"></span>
      <div class="cluster">
        <button class="pager-btn" id="s-prev" type="button" onclick="runSearch(searchPage-1,false)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
        <button class="pager-btn" id="s-next" type="button" onclick="runSearch(searchPage+1,false)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
      </div>
    </div>
  </div>
</aside>

<!-- Torrent Inspector Drawer -->
<div class="drawer-backdrop" id="insp-bg" onclick="closeInspector()"></div>
<aside class="drawer" id="insp-drawer" aria-label="Torrent Inspector">
  <div class="drawer-head">
    <h2 class="panel-title" id="insp-title" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">Torrent Details</h2>
    <button class="icon-btn sm" type="button" onclick="closeInspector()" aria-label="Close">{icon("x", "ico")}</button>
  </div>
  <div class="drawer-body" id="insp-body"></div>
</aside>

<script>
{THEME_TOGGLE_SCRIPT}
const STANDALONE = {json.dumps(bool(standalone))};
const IN_COLAB = {json.dumps(bool(IN_COLAB))};
const API_TOKEN = {json.dumps(str(token))};
const TOKEN = API_TOKEN;
const ICO = {{
  pause: {json.dumps(icon("pause", "ico-sm"))},
  play: {json.dumps(icon("play", "ico-sm"))},
  trash: {json.dumps(icon("trash", "ico-sm"))},
  sliders: {json.dumps(icon("sliders", "ico-sm"))},
  upload: {json.dumps(icon("upload_cloud", "ico"))},
  plus: {json.dumps(icon("plus", "ico-sm"))},
  search: {json.dumps(icon("search", "ico"))},
  searchSm: {json.dumps(icon("search", "ico-sm"))},
  clipboard: {json.dumps(icon("clipboard", "ico"))},
  copy: {json.dumps(icon("copy", "ico-sm"))},
  arrowUp: {json.dumps(icon("arrow_up", "ico-sm"))},
  arrowDown: {json.dumps(icon("arrow_down", "ico-sm"))},
  kebab: {json.dumps(icon("more_vertical", "ico"))},
  saveDevice: {json.dumps(icon("save_device", "ico-sm"))},
  scanShield: {json.dumps(icon("scan_shield", "ico-sm"))},
  folderOpen: {json.dumps(icon("folder_open", "ico-sm"))},
  zap: {json.dumps(icon("zap", "ico-sm"))},
  refresh: {json.dumps(icon("refresh", "ico-sm"))},
  tag: {json.dumps(icon("tag", "ico-sm"))},
  torrent: {json.dumps(icon("torrent", "ico"))}
}};

let appState = null;
let statusFilter = 'all';
let queuePage = 1;
const QUEUE_PAGE_SIZE = 20;
let queueDeb = null;
let selectedIds = new Set();
let seenDoneIds = new Set();
let initializedDone = false;
let searchPage = 1;
let searchHasMore = false;
let searchLoading = false;
let searchDeb = null;
let searchObserver = null;
let inspJobId = null;
let _inspFiles = [], _inspTrackers = [], _inspFilePage = 1, _inspTrPage = 1;
const _INSP_PS = 12;

function esc(s) {{
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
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
  if (res.status === 429) window.showToast(data.error || 'Rate limit reached', true);
  else if (res.status === 403 || res.status === 401) window.showToast(data.error || 'Access denied', true);
  return data;
}}

function setStatusFilter(st) {{
  statusFilter = st;
  queuePage = 1;
  document.querySelectorAll('.nav-pill[data-st]').forEach(b => b.classList.toggle('active', b.dataset.st === st));
  renderQueue();
}}

function onQueueSearchInput() {{
  clearTimeout(queueDeb);
  queueDeb = setTimeout(() => {{ queuePage = 1; renderQueue(); }}, 120);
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
  const accent = getComputedStyle(document.documentElement).getPropertyValue('--accent').trim() || '#c6613f';
  ctx.beginPath();
  arr.forEach((v, idx) => {{
    const x = (idx / Math.max(1, arr.length - 1)) * w;
    const y = h - 3 - (v / max) * (h - 6);
    if (idx === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }});
  ctx.strokeStyle = accent;
  ctx.lineWidth = 1.75;
  ctx.stroke();
  ctx.lineTo(w, h);
  ctx.lineTo(0, h);
  ctx.closePath();
  ctx.fillStyle = accent + '20';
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
  document.getElementById('k-act-sub').textContent = queuedN + ' queued · ' + (st.tracker_count || 0) + ' trackers';
  document.getElementById('k-done').textContent = doneN + ' Ready';
  document.getElementById('k-disk-sub').textContent = (st.vm_free ? fmtBytes(st.vm_free) + ' free' : 'Disk --') + ' · ' + fmtBytes(st.session_bytes || 0) + ' session';

  document.getElementById('c-all').textContent = jobs.length;
  document.getElementById('c-active').textContent = actN;
  document.getElementById('c-paused').textContent = pausedN;
  document.getElementById('c-done').textContent = doneN;
  document.getElementById('c-error').textContent = errN;

  document.getElementById('btn-pause-all').hidden = (actN === 0);
  document.getElementById('btn-resume-all').hidden = (pausedN === 0);
  document.getElementById('btn-clear-done').hidden = (doneN === 0);

  const altBtn = document.getElementById('btn-alt');
  if (altBtn) altBtn.classList.toggle('active-alt', altOn);

  drawSpark(st.sparkline || []);
  if (!document.querySelector('.krix-dropdown-menu.active')) renderQueue();
}}

function getFilteredJobs() {{
  const jobs = (appState && appState.jobs) ? [...appState.jobs] : [];
  const cat = document.getElementById('cat-filter').value;
  const rawQ = (document.getElementById('q-filter').value || '').trim();
  const sort = document.getElementById('sort-by').value;
  const rx = rawQ ? window.kyokoMakeRegex(rawQ) : null;

  let out = jobs.filter(j => {{
    if (statusFilter === 'active' && !['downloading', 'metadata', 'seeding', 'queued', 'checking'].includes(j.status)) return false;
    if (statusFilter === 'paused' && j.status !== 'paused') return false;
    if (statusFilter === 'done' && !['complete', 'seeding'].includes(j.status)) return false;
    if (statusFilter === 'error' && j.status !== 'error') return false;
    if (cat !== 'all' && (j.category || 'Default') !== cat) return false;
    if (rx && !rx.test((j.name || '') + ' ' + (j.category || ''))) return false;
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
  bar.hidden = (selectedIds.size === 0);
  document.getElementById('bulk-count').textContent = selectedIds.size + ' selected';
}}

function toggleSelect(id, checked) {{
  if (checked) selectedIds.add(id); else selectedIds.delete(id);
  updateBulkBar();
  const row = document.querySelector('.job-row[data-id="' + id + '"]');
  if (row) row.classList.toggle('selected', checked);
}}

function selectAllVisible() {{ getFilteredJobs().forEach(j => selectedIds.add(j.id)); updateBulkBar(); renderQueue(); }}
function clearSelection() {{ selectedIds.clear(); updateBulkBar(); renderQueue(); }}

function statusBadge(st) {{
  const map = {{
    downloading: ['Downloading', 'accent'],
    metadata: ['Metadata', ''],
    queued: ['Queued', ''],
    paused: ['Paused', 'warn'],
    complete: ['Completed', 'success'],
    seeding: ['Seeding', 'success'],
    checking: ['Checking', ''],
    error: ['Error', 'bad']
  }};
  const [label, cls] = map[st] || [st || 'Unknown', ''];
  return '<span class="badge ' + cls + '">' + esc(label) + '</span>';
}}

function renderQueue() {{
  const box = document.getElementById('queue-list');
  const pager = document.getElementById('queue-pager');
  const allJobs = (appState && appState.jobs) ? appState.jobs : [];
  updateBulkBar();

  if (allJobs.length === 0) {{
    pager.hidden = true;
    box.innerHTML = `
      <div class="empty">
        <div class="empty-icon">${{ICO.torrent}}</div>
        <h3>Your queue is clear</h3>
        <p class="muted">Paste a magnet URI above, drop a .torrent file, or pick a quick action below.</p>
        <div class="empty-actions">
          <div class="quick-card" onclick="pasteFromClipboard()">
            <div class="quick-card-ico">${{ICO.clipboard}}</div>
            <h4>Paste from clipboard</h4>
            <p>Pull a magnet link or info-hash directly into the composer.</p>
          </div>
          <div class="quick-card" onclick="openSearch()">
            <div class="quick-card-ico">${{ICO.search}}</div>
            <h4>Search torrents</h4>
            <p>Query public sources or custom URLs with seeder filters.</p>
          </div>
          <div class="quick-card" onclick="window.location.href='/upload'">
            <div class="quick-card-ico">${{ICO.upload}}</div>
            <h4>Create &amp; seed</h4>
            <p>Build a .torrent and magnet link from local files.</p>
          </div>
        </div>
      </div>`;
    return;
  }}

  const list = getFilteredJobs();
  if (list.length === 0) {{
    pager.hidden = true;
    box.innerHTML = '<div class="empty"><h3>No matching transfers</h3><p class="muted">Clear your search or category filter to see all ' + allJobs.length + ' transfers.</p></div>';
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
      ? `<button class="btn sm" type="button" onclick="runAction('resume','${{j.id}}')">${{ICO.play}}<span>Resume</span></button>`
      : `<button class="btn sm" type="button" onclick="runAction('pause','${{j.id}}')">${{ICO.pause}}<span>Pause</span></button>`;
    const jobPath = j.save_path || j.save_dir || '';
    const showSaveBtn = window.kyokoShouldShowSaveBtn ? window.kyokoShouldShowSaveBtn() : true;
    const saveLbl = window.kyokoSaveBtnLabel ? window.kyokoSaveBtnLabel() : 'Save to Device';
    const menuId = 'kebab_' + j.id.replace(/[^a-zA-Z0-9_-]/g, '');

    return `
      <article class="job-row ${{sel ? 'selected' : ''}}" data-id="${{j.id}}">
        <div class="job-top">
          <div class="job-left">
            <input class="job-check" type="checkbox" ${{sel ? 'checked' : ''}} onchange="toggleSelect('${{j.id}}', this.checked)" aria-label="Select transfer">
            <div class="job-info">
              <div class="job-name">${{esc(j.name)}}</div>
              ${{jobPath ? `<div class="save-path-hint" title="${{esc(jobPath)}}">${{esc(jobPath)}}</div>` : ''}}
              <div class="job-meta">
                ${{statusBadge(j.status)}}
                <span class="badge meta-extra">${{ICO.tag}}${{esc(j.category || 'Default')}}</span>
                <span class="mono">${{pct.toFixed(1)}}%</span>
                <span class="mono">${{esc(j.done_h || '0 B')}} / ${{esc(j.total_h || '--')}}</span>
                ${{j.sequential ? '<span class="badge meta-extra">Sequential</span>' : ''}}
                ${{j.error ? '<span class="badge bad">' + esc(j.error) + '</span>' : ''}}
              </div>
            </div>
          </div>
          <div class="job-actions">
            ${{primaryBtn}}
            <div class="krix-dropdown">
              <button class="icon-btn sm" type="button" onclick="window.toggleKebabMenu(event, '${{menuId}}')" title="More actions" aria-label="More actions">${{ICO.kebab}}</button>
              <div class="krix-dropdown-menu" id="${{menuId}}" onclick="event.stopPropagation()">
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();openInspector('${{j.id}}')">${{ICO.sliders}}<span>Inspect &amp; Files</span></button>
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();runAction('move_job','${{j.id}}',{{direction:'up'}})">${{ICO.arrowUp}}<span>Move Up</span></button>
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();runAction('move_job','${{j.id}}',{{direction:'down'}})">${{ICO.arrowDown}}<span>Move Down</span></button>
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();openInFolder('${{j.id}}')">${{ICO.folderOpen}}<span>Open in Folder</span></button>
                ${{jobPath ? `<button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();kyokoCopyPath(${{JSON.stringify(jobPath)}})">${{ICO.copy}}<span>Copy Path</span></button>` : ''}}
                ${{showSaveBtn ? `<button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();saveJobToDevice('${{j.id}}')">${{ICO.saveDevice}}<span>${{saveLbl}}</span></button>` : ''}}
                <div class="krix-dropdown-divider"></div>
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();runAction('force_start','${{j.id}}')">${{ICO.zap}}<span>Force Start</span></button>
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();scanJobSecurity('${{j.id}}')">${{ICO.scanShield}}<span>SHA-512 Scan</span></button>
                <button class="krix-dropdown-item" type="button" onclick="window.closeAllPopovers();runAction('recheck','${{j.id}}')">${{ICO.refresh}}<span>Recheck Integrity</span></button>
                <div class="krix-dropdown-divider"></div>
                <button class="krix-dropdown-item danger" type="button" onclick="window.closeAllPopovers();runAction('remove','${{j.id}}')">${{ICO.trash}}<span>Remove</span></button>
              </div>
            </div>
          </div>
        </div>
        <div class="progress"><span class="${{barCls}}" style="width:${{pct}}%"></span></div>
        <div class="job-foot">
          <div class="job-foot-l">
            <span>DL ${{esc(j.dl_speed_h || '0 B/s')}}</span>
            <span>UL ${{esc(j.ul_speed_h || '0 B/s')}}</span>
            <span>Peers ${{j.peers || 0}}</span>
            <span>Seeds ${{j.seeds || j.seeders || 0}}</span>
            <span>Ratio ${{Number(j.ratio || 0).toFixed(2)}}</span>
          </div>
          <span>ETA ${{esc(j.eta_h || '--')}}</span>
        </div>
      </article>`;
  }}).join('');

  if (list.length > QUEUE_PAGE_SIZE) {{
    pager.hidden = false;
    document.getElementById('queue-page-info').textContent = 'Page ' + queuePage + ' of ' + totalPages + ' (' + list.length + ' transfers)';
    document.getElementById('q-prev').disabled = queuePage <= 1;
    document.getElementById('q-next').disabled = queuePage >= totalPages;
  }} else {{
    pager.hidden = true;
  }}
}}

function changeQueuePage(delta) {{ queuePage = Math.max(1, queuePage + delta); renderQueue(); }}

async function openInFolder(jid) {{
  const res = await apiCall('action', {{ action: 'open_in_folder', job_id: jid }});
  if (res.ok) window.showToast(res.opened ? ('Opened ' + res.folder) : ('Saved in ' + res.folder));
  else window.showToast(res.error || 'Could not open folder', true);
}}

async function addFromComposer() {{
  const ta = document.getElementById('magnet-in');
  const text = (ta.value || '').trim();
  if (!text) {{ window.showToast('Paste a magnet link, hash, or .torrent URL first', true); return; }}
  const res = await apiCall('add', {{ text, category: document.getElementById('add-cat').value }});
  if (res.state) updateUI(res.state);
  if (res.ok) {{ ta.value = ''; window.showToast('Added ' + (res.added || 1) + ' transfer(s)'); }}
  else window.showToast(res.error || 'Could not add transfer', true);
}}

async function pasteFromClipboard() {{
  try {{
    const txt = await navigator.clipboard.readText();
    if (!txt || !txt.trim()) {{ window.showToast('Clipboard is empty', true); return; }}
    const ta = document.getElementById('magnet-in');
    ta.value = (ta.value ? ta.value + '\\n' : '') + txt.trim();
    ta.focus();
    window.showToast('Pasted from clipboard');
  }} catch (e) {{
    window.showToast('Press Ctrl+V in the box to paste', true);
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
  const res = await apiCall('add', {{ files: uploads, category: document.getElementById('add-cat').value }});
  if (res.state) updateUI(res.state);
  window.showToast(res.ok ? ('Imported ' + uploads.length + ' .torrent file(s)') : (res.error || 'Import failed'), !res.ok);
}}

async function runAction(action, jobId, extra) {{
  const res = await apiCall('action', Object.assign({{ action, job_id: jobId }}, extra || {{}}));
  if (res.state) updateUI(res.state);
  if (!res.ok && res.error) window.showToast(res.error, true);
  return res;
}}

async function runBulk(sub) {{
  if (!selectedIds.size) return;
  const res = await apiCall('action', {{ action: 'bulk_action', sub_action: sub, job_ids: Array.from(selectedIds) }});
  if (res.state) updateUI(res.state);
  clearSelection();
  window.showToast('Updated ' + (res.affected || 0) + ' transfer(s)');
}}

async function toggleAltSpeed() {{
  const cur = !!(appState && appState.alt_speed_enabled);
  const res = await runAction('toggle_alt_speed', null, {{ enabled: !cur }});
  if (res.ok) window.showToast(!cur ? 'Alternative speed limit enabled' : 'Alternative speed limit disabled');
}}

async function mountColabDrive() {{
  const res = await runAction('mount_drive');
  window.showToast(res.ok ? 'Google Drive mounted' : 'Drive mount failed', !res.ok);
}}

/* Search Torrents Drawer */
function openSearch() {{
  document.getElementById('search-bg').classList.add('open');
  document.getElementById('search-drawer').classList.add('open');
  setTimeout(() => document.getElementById('s-input').focus(), 80);
}}
function closeSearch() {{
  document.getElementById('search-bg').classList.remove('open');
  document.getElementById('search-drawer').classList.remove('open');
}}

function onTorrentSearchInput() {{
  const q = document.getElementById('s-input').value.trim();
  clearTimeout(searchDeb);
  if (!q) {{
    document.getElementById('s-status').textContent = '';
    document.getElementById('s-results').innerHTML = '';
    document.getElementById('s-pager').hidden = true;
    document.getElementById('s-sentinel').hidden = true;
    return;
  }}
  document.getElementById('s-results').innerHTML = '<div class="search-loader">Searching sources...</div>';
  document.getElementById('s-pager').hidden = true;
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

  if (!append) {{ listEl.innerHTML = '<div class="search-loader">Searching sources...</div>'; pagerEl.hidden = true; }}
  else {{ sentEl.innerHTML = '<div class="search-loader">Loading more...</div>'; sentEl.hidden = false; }}

  try {{
    const res = await apiCall('action', {{
      action: 'search', query: q, source: 'all',
      page: searchPage, page_size: 12,
      min_seeders: minSeeders, regex: true
    }});
    if (!res.ok) {{
      listEl.innerHTML = '<div class="muted" style="color:var(--error);padding:12px">' + esc(res.error || 'Search failed') + '</div>';
      pagerEl.hidden = true; sentEl.hidden = true; return;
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
            <span class="badge success">S:${{it.seeders || 0}}</span>
            <span class="badge">L:${{it.leechers || 0}}</span>
            <span class="badge">${{esc(it.source || 'Web')}}</span>
          </div>
          <button class="btn sm primary" type="button" onclick="addSearchMagnet(${{JSON.stringify(it.magnet || '')}})">${{ICO.plus}}<span>Add</span></button>
        </div>
      </div>`).join('');

    if (append) listEl.insertAdjacentHTML('beforeend', html);
    else listEl.innerHTML = html || '<div class="empty">No results found.</div>';

    if (total > 0 && totalPages > 1) {{
      pagerEl.hidden = false;
      document.getElementById('s-page-info').textContent = 'Page ' + searchPage + ' of ' + totalPages;
      document.getElementById('s-prev').disabled = searchPage <= 1;
      document.getElementById('s-next').disabled = !searchHasMore;
    }} else {{
      pagerEl.hidden = true;
    }}
    sentEl.hidden = !searchHasMore;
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
  window.showToast(res.ok ? 'Added to queue' : (res.error || 'Failed to add'), !res.ok);
}}

function toggleCustomUrlPanel() {{
  const p = document.getElementById('custom-url-panel');
  const b = document.getElementById('btn-custom-url-pill');
  const show = p.hidden;
  p.hidden = !show;
  if (b) b.classList.toggle('active-alt', show);
  if (show) document.getElementById('s-custom-url')?.focus();
}}

async function runCustomUrlSearch() {{
  const url = (document.getElementById('s-custom-url')?.value || '').trim();
  const q = (document.getElementById('s-input')?.value || '').trim();
  const save = !!document.getElementById('s-custom-save')?.checked;
  if (!url) {{ window.showToast('Enter a torrent URL, RSS feed, or search template', true); return; }}
  const stEl = document.getElementById('s-status');
  const box = document.getElementById('s-results');
  stEl.textContent = 'Querying custom URL...';
  const res = await apiCall('action', {{ action: 'search_custom_url', url, query: q, save_source: save }});
  if (!res.ok) {{
    stEl.textContent = res.error || 'Custom URL search failed';
    window.showToast(res.error || 'Custom URL search failed', true);
    return;
  }}
  const items = res.results || [];
  stEl.textContent = items.length + ' result(s) from ' + (res.source || 'Custom URL');
  box.innerHTML = items.length ? items.map(it => `
    <div class="s-item">
      <div class="s-title">${{esc(it.name)}}</div>
      <div class="s-row">
        <div class="s-meta mono">
          <span>${{esc(it.source || 'Custom')}}</span>
          <span>${{it.size ? fmtBytes(it.size) : '--'}}</span>
          <span class="badge success">S:${{it.seeders || 0}}</span>
        </div>
        <button class="btn sm primary" type="button" onclick="addSearchMagnet(${{JSON.stringify(it.magnet || '')}})">${{ICO.plus}}<span>Add</span></button>
      </div>
    </div>`).join('') : '<div class="empty">No magnets or .torrent links found at that URL.</div>';
  if (save) window.showToast('Saved custom source to Settings');
}}

async function saveJobToDevice(jid) {{
  window.showToast('Preparing download...');
  const res = await apiCall('action', {{ action: 'zip_items', job_ids: [jid], archive_name: 'kyoko_' + jid + '.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    window.showToast('Downloading ' + (res.filename || 'file'));
  }} else if (res.open_inspector) {{
    openInspector(jid);
  }} else {{
    window.showToast(res.error || 'No completed files on disk yet', true);
  }}
}}

async function runBulkZip() {{
  if (!selectedIds.size) return;
  window.showToast('Creating archive...');
  const res = await apiCall('action', {{ action: 'zip_items', job_ids: Array.from(selectedIds), archive_name: 'kyoko_selected.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    window.showToast('Downloading ' + (res.filename || 'kyoko_selected.zip'));
  }} else {{
    window.showToast(res.error || 'Could not create archive', true);
  }}
}}

async function scanJobSecurity(jid) {{
  window.showToast('Running SHA-512 & safety scan...');
  const res = await apiCall('action', {{ action: 'scan_item', job_id: jid }});
  if (!res.ok) {{ window.showToast(res.error || 'Scan failed', true); return; }}
  const badge = res.safe ? '<span class="badge success">Clean</span>' : '<span class="badge bad">' + esc(res.risk || 'Risk') + '</span>';
  const findingsHtml = (res.findings || []).length
    ? res.findings.map(f => `<div class="insp-row"><span>${{esc(f.file)}}</span><span class="muted">${{esc(f.reason)}}</span></div>`).join('')
    : '<div class="insp-row"><span style="color:var(--success)">No suspicious files or headers detected.</span></div>';
  document.getElementById('insp-title').textContent = 'SHA-512 Security Scan';
  document.getElementById('insp-bg').classList.add('open');
  document.getElementById('insp-drawer').classList.add('open');
  document.getElementById('insp-body').innerHTML = `
    <div class="insp-list">
      <div class="insp-row"><span class="muted">Target</span><span class="mono">${{esc(res.name || '--')}}</span></div>
      <div class="insp-row"><span class="muted">Verdict</span>${{badge}}</div>
      <div class="insp-row"><span class="muted">Files Scanned</span><span class="mono">${{res.files_scanned || 0}}</span></div>
    </div>
    <div class="field"><label>SHA-512 Checksum</label><div class="codeblock"><pre>${{esc(res.sha512 || '--')}}</pre></div></div>
    <div class="field"><label>Findings</label><div class="insp-list">${{findingsHtml}}</div></div>`;
}}

async function openInspector(jid) {{
  inspJobId = jid;
  _inspFilePage = 1; _inspTrPage = 1;
  document.getElementById('insp-bg').classList.add('open');
  document.getElementById('insp-drawer').classList.add('open');
  document.getElementById('insp-body').innerHTML = '<div class="search-loader">Loading details...</div>';
  const res = await apiCall('action', {{ action: 'get_details', job_id: jid }});
  if (!res.ok) {{
    document.getElementById('insp-body').innerHTML = '<div style="color:var(--error)">' + esc(res.error || 'Not found') + '</div>';
    return;
  }}
  document.getElementById('insp-title').textContent = res.name || 'Torrent Details';
  _inspFiles = res.files || [];
  _inspTrackers = res.trackers || [];
  const jobObj = ((appState && appState.jobs) || []).find(x => x.id === jid) || {{}};
  document.getElementById('insp-body').innerHTML = `
    <div class="insp-list">
      <div class="insp-row"><span class="muted">Info-Hash</span><span class="mono" style="font-size:12px">${{esc(res.info_hash || jobObj.info_hash || '--')}}</span></div>
      <div class="insp-row"><span class="muted">Save Path</span><span class="mono" style="font-size:12px">${{esc(res.save_dir || '--')}}</span></div>
      <div class="insp-row"><span class="muted">Size / Progress</span><span class="mono">${{fmtBytes(jobObj.total_bytes || jobObj.total_size || 0)}} · ${{(jobObj.progress || 0).toFixed(1)}}%</span></div>
      <div class="insp-row"><span class="muted">Swarm</span><span class="mono">${{jobObj.seeders || 0}} seeders · ${{jobObj.peers || 0}} peers</span></div>
    </div>
    <div class="cluster">
      <button class="btn sm primary" type="button" onclick="saveJobToDevice('${{jid}}')">${{ICO.saveDevice}}<span>Save</span></button>
      <button class="btn sm" type="button" onclick="scanJobSecurity('${{jid}}')">${{ICO.scanShield}}<span>Scan</span></button>
      <button class="btn sm" type="button" onclick="runAction('force_start','${{jid}}')">${{ICO.zap}}<span>Force Start</span></button>
      <button class="btn sm" type="button" onclick="runAction('recheck','${{jid}}')">${{ICO.refresh}}<span>Recheck</span></button>
      <button class="btn sm" type="button" onclick="openInFolder('${{jid}}')">${{ICO.folderOpen}}<span>Folder</span></button>
    </div>
    <div class="panel-head" style="margin:6px 0 0">
      <span class="row-title">Files (${{_inspFiles.length}})</span>
      <div class="search" style="max-width:220px;height:32px">${{ICO.searchSm}}<input id="insp-f-q" type="search" placeholder="Filter files..." oninput="_inspFilePage=1;renderInspFiles()"></div>
    </div>
    <div class="insp-list" id="insp-files-list"></div>
    <div class="pager" id="insp-files-pager" hidden style="padding:8px 0 0;border:0">
      <span id="insp-files-pinfo"></span>
      <div class="cluster">
        <button class="pager-btn" type="button" onclick="if(_inspFilePage>1){{_inspFilePage--;renderInspFiles();}}">Prev</button>
        <button class="pager-btn" type="button" onclick="_inspFilePage++;renderInspFiles();">Next</button>
      </div>
    </div>
    ${{_inspFiles.length ? '<div class="cluster"><button class="btn sm primary" type="button" onclick="applySelectedFiles()">Apply Selection</button><button class="btn sm" type="button" onclick="zipSelectedInspFiles()">Zip Selected</button></div>' : ''}}
    <div class="panel-head" style="margin:8px 0 0">
      <span class="row-title">Trackers (${{_inspTrackers.length}})</span>
      <div class="search" style="max-width:220px;height:32px">${{ICO.searchSm}}<input id="insp-t-q" type="search" placeholder="Filter trackers..." oninput="_inspTrPage=1;renderInspTrackers()"></div>
    </div>
    <div class="insp-list" id="insp-tr-list"></div>
    <div class="pager" id="insp-tr-pager" hidden style="padding:8px 0 0;border:0">
      <span id="insp-tr-pinfo"></span>
      <div class="cluster">
        <button class="pager-btn" type="button" onclick="if(_inspTrPage>1){{_inspTrPage--;renderInspTrackers();}}">Prev</button>
        <button class="pager-btn" type="button" onclick="_inspTrPage++;renderInspTrackers();">Next</button>
      </div>
    </div>
    <textarea id="add-tr-in" class="input" rows="2" placeholder="Add tracker URLs (one per line)"></textarea>
    <button class="btn sm" type="button" onclick="submitTrackers()">${{ICO.plus}}<span>Add Trackers</span></button>`;
  renderInspFiles();
  renderInspTrackers();
}}

function renderInspFiles() {{
  const q = (document.getElementById('insp-f-q')?.value || '').trim();
  const list = _inspFiles.filter(f => window.kyokoMatch(f.path || '', q));
  const totalPages = Math.max(1, Math.ceil(list.length / _INSP_PS));
  if (_inspFilePage > totalPages) _inspFilePage = totalPages;
  const slice = list.slice((_inspFilePage - 1) * _INSP_PS, _inspFilePage * _INSP_PS);
  document.getElementById('insp-files-list').innerHTML = slice.length
    ? slice.map(f => `<div class="insp-row"><label class="cluster" style="min-width:0;flex:1"><input type="checkbox" class="f-sel" value="${{f.index}}" data-path="${{esc(f.abs_path || f.path || '')}}" ${{f.selected ? 'checked' : ''}}><span style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${{esc(f.path)}}</span></label><span class="mono muted">${{fmtBytes(f.length)}}</span></div>`).join('')
    : '<div class="insp-row"><span class="muted">' + (_inspFiles.length ? 'No files match filter.' : 'Waiting for metadata...') + '</span></div>';
  const pager = document.getElementById('insp-files-pager');
  pager.hidden = (list.length <= _INSP_PS);
  if (!pager.hidden) document.getElementById('insp-files-pinfo').textContent = 'Page ' + _inspFilePage + ' / ' + totalPages;
}}

function renderInspTrackers() {{
  const q = (document.getElementById('insp-t-q')?.value || '').trim();
  const list = _inspTrackers.filter(t => window.kyokoMatch(typeof t === 'string' ? t : (t.url || ''), q));
  const totalPages = Math.max(1, Math.ceil(list.length / _INSP_PS));
  if (_inspTrPage > totalPages) _inspTrPage = totalPages;
  const slice = list.slice((_inspTrPage - 1) * _INSP_PS, _inspTrPage * _INSP_PS);
  document.getElementById('insp-tr-list').innerHTML = slice.length
    ? slice.map(t => `<div class="insp-row"><span class="mono" style="font-size:12px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap">${{esc(typeof t === 'string' ? t : (t.url || ''))}}</span></div>`).join('')
    : '<div class="insp-row"><span class="muted">No trackers match filter.</span></div>';
  const pager = document.getElementById('insp-tr-pager');
  pager.hidden = (list.length <= _INSP_PS);
  if (!pager.hidden) document.getElementById('insp-tr-pinfo').textContent = 'Page ' + _inspTrPage + ' / ' + totalPages;
}}

async function zipSelectedInspFiles() {{
  const paths = Array.from(document.querySelectorAll('.f-sel:checked')).map(c => c.getAttribute('data-path')).filter(Boolean);
  if (!paths.length) {{ window.showToast('Select at least one file', true); return; }}
  const res = await apiCall('action', {{ action: 'zip_items', paths, job_ids: [], archive_name: 'kyoko_files.zip' }});
  if (res.ok && res.url) {{ window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN); window.showToast('Downloading ' + res.filename); }}
  else await saveJobToDevice(inspJobId);
}}

function closeInspector() {{ document.getElementById('insp-bg').classList.remove('open'); document.getElementById('insp-drawer').classList.remove('open'); }}
async function applySelectedFiles() {{
  const idxs = Array.from(document.querySelectorAll('.f-sel:checked')).map(c => Number(c.value));
  const res = await runAction('select_files', inspJobId, {{ indices: idxs }});
  window.showToast(res.ok ? 'File selection updated' : (res.error || 'Update failed'), !res.ok);
}}
async function submitTrackers() {{
  const txt = (document.getElementById('add-tr-in').value || '').trim();
  if (!txt) return;
  const res = await runAction('add_trackers', inspJobId, {{ trackers: txt }});
  window.showToast(res.ok ? 'Trackers added' : (res.error || 'Failed'), !res.ok);
}}

window.KYOKO_TOKEN = TOKEN;
window.KYOKO_TIME_FORMAT = {json.dumps(time_format)};
window.openSearchDrawer = openSearch;
window.toggleAltSpeed = toggleAltSpeed;
window.kyokoToggleSelectAll = selectAllVisible;

document.addEventListener('DOMContentLoaded', () => {{
  if (new URLSearchParams(location.search).get('search') === '1') openSearch();
}});

const comp = document.getElementById('composer');
comp.addEventListener('dragover', e => {{ e.preventDefault(); comp.classList.add('dragover'); }});
comp.addEventListener('dragleave', () => comp.classList.remove('dragover'));
comp.addEventListener('drop', e => {{ e.preventDefault(); comp.classList.remove('dragover'); handleTorrentFiles(e.dataTransfer.files); }});
document.getElementById('torrent-file').addEventListener('change', e => {{ handleTorrentFiles(e.target.files); e.target.value = ''; }});

let _pollFails = 0;
function setDashOffline(offline) {{
  const b = document.getElementById('offline-banner');
  if (b) b.classList.toggle('show', Boolean(offline));
}}
async function pollLoop() {{
  try {{
    const st = await apiCall('poll', {{}});
    if (!st || !Array.isArray(st.jobs)) throw new Error('Invalid state');
    _pollFails = 0;
    setDashOffline(false);
    if (st.settings && window.kyokoApplyDisplayPrefs) window.kyokoApplyDisplayPrefs(st.settings);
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

