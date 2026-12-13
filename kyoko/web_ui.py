# kyoko/web_ui.py — Unified Transfer Hub (/dashboard & /hub) HTML builder.
# Removes the LIVE tag, adds Engine Mode pill, first-class Google Colab bar,
# and torrent search source/sort dropdowns.

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell
from kyoko.web_ui_js import DASH_JS


def _kpi_card(label, ico, vid, sub):
    return (
        f'<div class="stat"><div class="stat-label"><span>{label}</span>{icon(ico, 15)}</div>'
        f'<div class="stat-value" id="{vid}">--</div><div class="stat-sub" id="{vid}Sub">{sub}</div></div>'
    )


def _search_drawer_html():
    return f"""
<div class="drawer-bg" id="drawerBg"></div>
<aside class="drawer" id="searchDrawer" aria-label="Search torrents">
  <div class="sr-top">
    <div class="drawer-head" style="padding:0;border:0;background:transparent">
      <h2 class="drawer-title">{icon("bittorrent", 20)}<span>Search torrents</span></h2>
      <button class="icon-btn sm" type="button" data-close aria-label="Close">{icon("x", 18)}</button>
    </div>
    <div class="search block" id="sSearchWrap">
      <span>{icon("search", 16)}</span>
      <input id="sInput" type="text" placeholder="Search torrents or paste a topic..." autocomplete="off" aria-label="Search torrents">
      <button type="button" class="clear" aria-label="Clear">{icon("x", 14)}</button>
    </div>
    <div class="sr-split">
      <select id="sSource" class="sm block" aria-label="Torrent search source">
        <option value="all">Source: All Indexes</option>
        <option value="archive">Internet Archive</option>
        <option value="apibay">APIBay</option>
        <option value="yts">YTS Movies</option>
      </select>
      <select id="sSort" class="sm block" aria-label="Sort search results">
        <option value="seeders">Sort: Seeders</option>
        <option value="size">Sort: Size</option>
        <option value="name">Sort: Name</option>
      </select>
    </div>
    <div class="sr-split">
      <select id="sSeeders" class="sm block" aria-label="Minimum seeders">
        <option value="0">Seeders: Any</option>
        <option value="1">Seeders: 1+</option>
        <option value="5">Seeders: 5+</option>
        <option value="20">Seeders: 20+</option>
        <option value="50">Seeders: 50+</option>
      </select>
      <button class="btn sm" id="sUrlBtn" type="button">{icon("link", 14)}<span>Custom URL</span></button>
    </div>
    <div class="chips hidden" id="sHistChips" aria-label="Recent searches"></div>
    <div class="sr-custom hidden" id="sCustom">
      <div class="cluster" style="flex-wrap:nowrap">
        <input id="sUrl" class="input mono" type="text" placeholder="https://site/search?q={{query}}" aria-label="Custom URL">
        <button class="btn sm primary" id="sUrlGo" type="button">{icon("globe", 14)}<span>Go</span></button>
      </div>
      <label class="sw-label"><span class="sw"><input type="checkbox" id="sSave"><i></i></span><span>Save source (<span class="inline-code">{{query}}</span> or <span class="inline-code">{{q}}</span>)</span></label>
      <div class="chips" id="sSaved"></div>
    </div>
    <div class="sr-progress" id="sProgress"></div>
  </div>
  <div class="drawer-body">
    <div class="text-muted" style="font-size:12.5px" id="sStatus"></div>
    <div id="sResults" style="display:flex;flex-direction:column;gap:10px"></div>
  </div>
  <div class="sr-foot hidden" id="sPager">
    <button class="pager-btn" id="sPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
    <span class="pager-info" id="sInfo">Page 1 of 1</span>
    <button class="pager-btn" id="sNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
  </div>
</aside>
<aside class="drawer" id="insp" aria-label="Transfer details">
  <div class="drawer-head">
    <h2 class="drawer-title">{icon("sliders-horizontal", 20)}<span>Transfer details</span></h2>
    <button class="icon-btn sm" type="button" data-close aria-label="Close">{icon("x", 18)}</button>
  </div>
  <div class="drawer-body"></div>
</aside>"""


def build_ui_html(port, token, standalone=True, default_theme="dark", time_format="12h", settings=None):
    s = dict(settings or {})
    s.setdefault("theme", default_theme)
    s.setdefault("time_format", time_format)
    mode = str(s.get("torrent_engine_mode", "auto")).lower()
    mode_txt = {"auto": "Auto", "normal": "Normal", "webtorrent": "WebRTC", "both": "Normal + WebRTC"}.get(mode, "Auto")
    auto_sync_chk = " checked" if s.get("drive_auto_sync") else ""

    colab_bar = ""
    if IN_COLAB or not standalone:
        colab_bar = f"""
  <div class="colab-bar" id="colabBar">
    <div class="colab-bar-l">
      <span class="badge acc">{icon("colab", 14)}Google Colab</span>
      <span id="colabStatus">Cloud runtime active · desktop folder actions disabled</span>
    </div>
    <div class="colab-bar-r">
      <button class="btn sm" id="btnMount" type="button">{icon("google-drive", 14)}<span>Mount Drive</span></button>
      <label class="sw-label"><span class="sw"><input type="checkbox" id="colabAutoSync"{auto_sync_chk}><i></i></span><span>Auto-sync Drive</span></label>
      <button class="btn sm" id="btnSyncNow" type="button">{icon("cloud-sync", 14)}<span>Sync now</span></button>
      <button class="btn sm" id="btnColabSearch" type="button">{icon("search", 14)}<span>Search</span></button>
    </div>
  </div>"""

    right = (
        f'<button type="button" class="engine-pill hide-sm" id="enginePill" title="Torrent engine mode (click to cycle)">'
        f'<span class="live-dot" id="engineDot"></span><span id="engineTxt">{mode_txt}</span></button>'
        f'<button type="button" class="icon-btn" id="btnAlt" aria-label="Alternative speed limit" title="Alternative speed limit">{icon("gauge", 18)}</button>'
        f'<button type="button" class="icon-btn" id="cmdBtn" aria-label="Command palette" title="Command palette (Ctrl+K)">{icon("command", 17)}</button>'
        f'<button type="button" class="icon-btn" id="btnSearch" aria-label="Search torrents" title="Search torrents">{icon("search", 18)}</button>'
    )
    if not standalone:
        right = ""

    body = f"""
<div class="page wide">
  {colab_bar}
  <div class="banner info hidden" id="webrtcBanner" role="status">
    <div class="b-l">{icon("globe", 17)}<span><strong>WebRTC Hub mode.</strong> Local terminal engine is offline — browser WebRTC swarm is active.</span></div>
    <button class="btn sm" id="wrReconnect" type="button">Reconnect</button>
  </div>

  <section class="kpis" aria-label="Live telemetry">
    <div class="stat stat-dl">
      <div class="stat-label"><span>Download</span>{icon("download", 15)}</div>
      <div class="stat-dl-row">
        <div><div class="stat-value acc" id="kDl">--</div><div class="stat-sub" id="kDlSub">Peak 0 B/s</div></div>
        <svg class="kpi-spark" viewBox="0 0 120 34" preserveAspectRatio="none" aria-hidden="true"><path id="sparkFill" fill="var(--accent-soft)" d="M0 34H120V34Z"/><path id="sparkLine" fill="none" stroke="var(--accent)" stroke-width="1.8" stroke-linejoin="round" vector-effect="non-scaling-stroke" d="M0 34H120"/></svg>
      </div>
    </div>
    {_kpi_card("Upload", "upload", "kUl", "No limit")}
    {_kpi_card("Queue", "layers", "kAct", "0 ready · 0 queued")}
    {_kpi_card("Storage", "hard-drive", "kDisk", "0 B used")}
  </section>

  <section class="composer" id="composer">
    <textarea id="magnetIn" rows="1" maxlength="12000" aria-label="Magnet URLs, info hashes or torrents" placeholder="Paste magnet URLs, info hashes, or drop .torrent files (comma or newline separated)"></textarea>
    <input type="file" id="torrentFile" accept=".torrent" multiple class="hidden">
    <div class="composer-bar">
      <div class="cluster">
        <button class="btn sm" id="btnImport" type="button">{icon("bittorrent", 15)}<span>Import .torrent</span></button>
        <button class="btn sm" id="btnPaste" type="button">{icon("clipboard-paste", 15)}<span>Paste</span></button>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="addSeq"><i></i></span><span>Sequential</span></label>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="addPaused"><i></i></span><span>Start paused</span></label>
        <label class="sw-label" title="Also route through browser WebRTC"><span class="sw"><input type="checkbox" id="addWebRtc"><i></i></span><span>WebRTC</span></label>
      </div>
      <button class="btn primary" id="btnAddQ" type="button">{icon("plus", 15)}<span>Add to queue</span></button>
    </div>
  </section>

  <div class="toolbar">
    <div class="cluster">
      <div class="tabs" role="tablist">
        <button class="nav-pill active" data-tab="all" type="button">All <span class="n" id="n-all">0</span></button>
        <button class="nav-pill" data-tab="active" type="button">Active <span class="n" id="n-active">0</span></button>
        <button class="nav-pill" data-tab="paused" type="button">Paused <span class="n" id="n-paused">0</span></button>
        <button class="nav-pill" data-tab="done" type="button">Completed <span class="n" id="n-done">0</span></button>
        <button class="nav-pill" data-tab="error" type="button">Errors <span class="n" id="n-error">0</span></button>
      </div>
    </div>
    <div class="cluster" style="flex:1;justify-content:flex-end">
      <select id="catFilter" aria-label="Filter by category" class="sm" data-w="142px"></select>
      <select id="sortBy" aria-label="Sort transfers" class="sm" data-w="136px">
        <option value="newest">Sort: Newest</option>
        <option value="speed">Sort: Speed</option>
        <option value="progress">Sort: Progress</option>
        <option value="size">Sort: Size</option>
        <option value="name">Sort: Name</option>
      </select>
      <div class="search" id="qSearchWrap" style="min-width:180px;flex:0 1 240px">
        <span>{icon("search", 15)}</span>
        <input id="qSearch" type="text" placeholder="Filter queue..." aria-label="Search transfers" autocomplete="off">
        <button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button>
      </div>
      <button class="btn sm hidden" id="btnSelect" type="button">{icon("check-square", 14)}<span>Select</span></button>
      <button class="icon-btn sm hidden" id="btnQueueMenu" type="button" aria-label="Queue actions" title="Queue actions">{icon("ellipsis-vertical", 17)}</button>
    </div>
  </div>

  <div class="bulk hidden" id="bulk">
    <div class="cluster"><strong id="bulkN">0 selected</strong><button class="btn sm ghost" id="bAll" type="button">Select all</button><button class="btn sm ghost" id="bNone" type="button">Clear</button></div>
    <div class="cluster">
      <button class="btn sm" id="bPause" type="button">{icon("pause", 14)}<span>Pause</span></button>
      <button class="btn sm" id="bResume" type="button">{icon("play", 14)}<span>Resume</span></button>
      <button class="btn sm" id="bZip" type="button">{icon("file-archive", 14)}<span>Zip &amp; save</span></button>
      <button class="btn sm danger" id="bRemove" type="button">{icon("trash-2", 14)}<span>Remove</span></button>
      <button class="btn sm ghost" id="bDone" type="button">Done</button>
    </div>
  </div>

  <div class="panel flush">
    <div id="queue"><div class="sr-skel" style="padding:18px"><div class="sr-skel-card"><div class="sr-skel-bar" style="width:65%"></div><div class="sr-skel-bar" style="width:35%;height:10px"></div></div></div></div>
    <div class="pager hidden" id="qPager">
      <button class="pager-btn" id="qPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
      <span class="pager-info" id="qInfo">Page 1 of 1</span>
      <button class="pager-btn" id="qNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
    </div>
  </div>
</div>
{_search_drawer_html()}"""
    return page_shell("Hub", "dashboard", body, DASH_JS, settings=s, token=token,
                      standalone=standalone, right_html=right)
