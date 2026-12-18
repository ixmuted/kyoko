# kyoko/web_ui.py — Workstation (/workstation, legacy /dashboard) HTML builder.
# Page header with actions, add-transfer composer (Paste / Import / Add), live stats strip,
# filter tabs + sort + Select mode toolbar, grouped transfer list, Search torrents drawer and Inspect drawer.

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell
from kyoko.web_ui_js import DASH_JS


def _drawers_html():
    return f"""
<div class="drawer-bg" id="drawerBg" data-open="false"></div>
<aside class="drawer" id="searchDrawer" data-open="false" aria-label="Search torrents">
  <div class="sr-top">
    <div class="drawer-head">
      <h2 class="drawer-title"><span>Search torrents</span></h2>
      <button class="icon-btn sm" type="button" data-close aria-label="Close">{icon("x", 18)}</button>
    </div>
    <form class="search-field block" id="torrentSearchForm" role="search">
      <span class="search-ico" aria-hidden="true">{icon("search", 16)}</span>
      <input type="search" id="sInput" placeholder="Search torrents" aria-label="Search public torrent indexes" autocomplete="off" spellcheck="false">
      <button type="button" class="search-clear-btn" id="sClearBtn" aria-label="Clear search" hidden>{icon("x", 15)}</button>
      <kbd aria-hidden="true">&crarr;</kbd>
    </form>
    <div class="sr-filters">
      <select id="sSource" class="sm" aria-label="Torrent search source" data-w="164px">
        <option value="all">All sources</option>
        <option value="apibay">APIBay</option>
        <option value="archive">Internet Archive</option>
        <option value="yts">YTS Movies</option>
        <option value="torrentscsv">Torrents-CSV</option>
        <option value="nyaa">Nyaa</option>
        <option value="solidtorrents">SolidTorrents</option>
        <option value="knaben">Knaben</option>
      </select>
      <select id="sSort" class="sm" aria-label="Sort search results" data-w="136px">
        <option value="seeders">Sort: Seeders</option>
        <option value="size">Sort: Size</option>
        <option value="name">Sort: Name</option>
      </select>
      <select id="sSeeders" class="sm" aria-label="Minimum seeders" data-w="118px">
        <option value="0">Seeders: Any</option>
        <option value="1">Seeders: 1+</option>
        <option value="5">Seeders: 5+</option>
        <option value="20">Seeders: 20+</option>
        <option value="50">Seeders: 50+</option>
      </select>
      <button class="btn btn-ghost sm" id="sUrlBtn" type="button">{icon("link", 14)}<span>Custom URL</span></button>
    </div>
    <div class="shist-wrap" id="sHistWrap" hidden>
      <div class="shist-head">
        <span class="shist-label">Recent</span>
        <button type="button" class="shist-clear-all" id="sHistClearAll">Clear all</button>
      </div>
      <div class="shist-chips" id="sHistChips" role="list"></div>
    </div>
    <div class="sr-custom-card hidden" id="sCustom">
      <div class="sr-custom-head">
        <span class="sr-custom-title">{icon("globe", 14)}<span>Custom index or RSS feed</span></span>
        <span class="sr-custom-hint">Use <span class="inline-code">{{query}}</span> or <span class="inline-code">{{q}}</span></span>
      </div>
      <div class="sr-custom-row">
        <input id="sUrl" class="input mono" type="url" placeholder="https://index.example/search?q={{query}}" aria-label="Custom search URL" spellcheck="false">
        <button class="btn primary sm" id="sCustomFetch" type="button">{icon("search", 14)}<span>Fetch</span></button>
      </div>
      <div class="sr-custom-foot">
        <label class="sw-label"><span class="sw"><input type="checkbox" id="sSave"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Save to source list</span></label>
      </div>
      <div class="chips" id="sSaved"></div>
    </div>
    <div class="sr-progress" id="sProgress"></div>
  </div>
  <div class="drawer-body">
    <div class="text-muted" style="font-size:12.5px" id="sStatus"></div>
    <div id="sResults"></div>
  </div>
  <div class="sr-foot hidden" id="sPager">
    <button class="pager-btn" id="sPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
    <span class="pager-info" id="sInfo">Page 1 of 1</span>
    <button class="pager-btn" id="sNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
  </div>
</aside>
<aside class="drawer" id="insp" data-open="false" aria-label="Transfer details">
  <div class="drawer-head">
    <h2 class="drawer-title"><span>Transfer details</span></h2>
    <button class="icon-btn sm" type="button" data-close aria-label="Close">{icon("x", 18)}</button>
  </div>
  <div class="drawer-body"></div>
</aside>"""


def _colab_bar_html(auto_sync_chk):
    return f"""
  <div class="colab-bar" id="colabBar">
    <div class="colab-bar-l">
      <span class="badge acc">{icon("colab", 14)}Google Colab</span>
      <span id="colabStatus">Cloud runtime active &middot; desktop folder actions disabled</span>
    </div>
    <div class="colab-bar-r">
      <button class="btn sm" id="btnMount" type="button">{icon("google-drive", 14)}<span>Mount Drive</span></button>
      <label class="sw-label"><span class="sw"><input type="checkbox" id="colabAutoSync"{auto_sync_chk}><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Auto-sync Drive</span></label>
      <button class="btn sm" id="btnSyncNow" type="button">{icon("cloud-sync", 14)}<span>Sync now</span></button>
      <button class="btn sm" id="btnColabSearch" type="button">{icon("search", 14)}<span>Search</span></button>
    </div>
  </div>"""


def build_ui_html(port, token, standalone=True, default_theme="dark", time_format="12h", settings=None):
    s = dict(settings or {})
    s.setdefault("theme", default_theme)
    s.setdefault("time_format", time_format)
    auto_sync_chk = " checked" if s.get("drive_auto_sync") else ""
    colab_bar = _colab_bar_html(auto_sync_chk) if (IN_COLAB or not standalone) else ""

    body = f"""
<div class="page wide">
  {colab_bar}
  <header class="page-head">
    <div class="page-head-text">
      <h1 class="page-title">Workstation</h1>
      <p class="page-sub">Queue, files and peers for every transfer, in one place.</p>
    </div>
    <div class="page-actions">
      <button type="button" class="btn" id="btnSearch">{icon("search", 16)}<span>Search torrents</span></button>
      <button class="icon-btn hidden" id="btnQueueMenu" type="button" aria-label="Queue actions" title="Queue actions">{icon("kebab", 18)}</button>
    </div>
  </header>

  <div class="banner hidden" id="webrtcBanner" role="status">
    <div class="b-l">{icon("globe", 16)}<span><strong>WebRTC Hub mode.</strong> Local terminal engine is offline &mdash; browser WebRTC swarm is active.</span></div>
    <button class="btn sm" id="wrReconnect" type="button">Retry connection</button>
  </div>

  <div class="sheet-scrim" id="addScrim" aria-hidden="true"></div>
  <form class="composer" id="addForm" autocomplete="off" aria-label="Add transfer">
    <div class="sheet-head">
      <h2 class="sheet-title">Add transfer</h2>
      <button type="button" class="icon-btn sheet-close" id="addClose" aria-label="Close">{icon("x", 18)}</button>
    </div>
    <span class="composer-ico" aria-hidden="true">{icon("torrent", 18)}</span>
    <input type="text" id="magnetInput" placeholder="Paste a magnet link or infohash" aria-label="Paste magnet link, infohash, or drop .torrent file" spellcheck="false">
    <input type="file" id="torrentFileInput" accept=".torrent" multiple hidden>
    <div class="composer-actions">
      <button type="button" class="btn" id="btnPaste">{icon("clipboard-paste", 16)}<span>Paste</span></button>
      <button type="button" class="btn" id="btnImportFile" title="Import .torrent files">{icon("file-archive", 16)}<span>Import</span></button>
      <button type="submit" class="btn primary" id="btnAddTransfer" disabled>{icon("plus", 16)}<span>Add</span></button>
    </div>
    <p class="sheet-hint">Paste one link or many, or import .torrent files.</p>
  </form>
  <p class="composer-hint">Add several links at once, or drop .torrent files anywhere on this page.</p>

  <section class="stats" aria-label="Live activity">
    <div class="stat">
      <div class="stat-label">{icon("arrow-down", 13)}Download</div>
      <div class="stat-val" id="kDl">0 B/s</div>
      <div class="stat-sub">Peak <span id="kPeak">--</span></div>
      <svg class="spark" viewBox="0 0 72 28" preserveAspectRatio="none" aria-hidden="true"><path id="sparkLine" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke" d="M0 24H72" opacity="0.35"/></svg>
    </div>
    <div class="stat">
      <div class="stat-label">{icon("arrow-up", 13)}Upload</div>
      <div class="stat-val" id="kUl">0 B/s</div>
      <div class="stat-sub">Session <span id="kSession">--</span></div>
    </div>
    <div class="stat">
      <div class="stat-label">{icon("workstation", 13)}Active</div>
      <div class="stat-val"><span id="kActN">0</span> <small id="kActOf">of 0</small></div>
      <div class="stat-sub" id="kAct">0 active &middot; 0 peers</div>
    </div>
    <div class="stat">
      <div class="stat-label">{icon("hard-drive", 13)}Disk free</div>
      <div class="stat-val" id="kDisk">--</div>
      <div class="stat-sub" id="kDiskSub">Downloads folder</div>
    </div>
  </section>

  <div class="toolbar" id="queueToolbar">
    <div class="tb-group" data-when="normal">
      <div class="utabs" role="tablist" aria-label="Filter transfers">
        <button class="utab active" data-tab="all" role="tab" aria-selected="true" type="button">All <span class="n" id="n-all">0</span></button>
        <button class="utab" data-tab="active" role="tab" aria-selected="false" type="button">Active <span class="n" id="n-active">0</span></button>
        <button class="utab" data-tab="paused" role="tab" aria-selected="false" type="button">Paused <span class="n" id="n-paused">0</span></button>
        <button class="utab" data-tab="done" role="tab" aria-selected="false" type="button">Completed <span class="n" id="n-done">0</span></button>
        <button class="utab" data-tab="error" role="tab" aria-selected="false" type="button">Errors <span class="n" id="n-error">0</span></button>
      </div>
    </div>
    <div class="tb-group" data-when="normal">
      <div class="search-field" id="qSearchWrap">
        <span class="search-ico" aria-hidden="true">{icon("search", 15)}</span>
        <input id="qSearch" type="text" placeholder="Filter transfers" aria-label="Filter transfers" autocomplete="off">
        <button type="button" class="search-clear-btn clear" aria-label="Clear filter">{icon("x", 15)}</button>
      </div>
      <select id="qSort" aria-label="Sort transfers" data-w="150px">
        <option value="queue">Queue order</option>
        <option value="name">Name</option>
        <option value="progress">Progress</option>
        <option value="size">Size</option>
        <option value="speed">Speed</option>
      </select>
      <button type="button" class="btn" id="btnSelectMode">{icon("list-checks", 16)}<span>Select</span></button>
    </div>
    <div class="tb-group" data-when="select">
      <span class="sel-count" id="bulkN">0 selected</span>
      <button class="btn sm ghost" id="bAll" type="button">Select all</button>
      <button class="btn sm ghost" id="bNone" type="button">Clear</button>
    </div>
    <div class="tb-group" data-when="select">
      <button class="btn sm" id="bPause" type="button">{icon("pause", 14)}<span>Pause</span></button>
      <button class="btn sm" id="bResume" type="button">{icon("play", 14)}<span>Resume</span></button>
      <button class="btn sm" id="bZip" type="button">{icon("file-archive", 14)}<span>Save as zip</span></button>
      <button class="btn sm danger" id="bRemove" type="button">{icon("trash-2", 14)}<span>Remove</span></button>
      <button class="btn sm primary" id="bDone" type="button">Done</button>
    </div>
  </div>

  <div class="queue-list list-card" id="queue">
    <div class="sr-skel" style="padding:18px"><div class="sr-skel-card"><div class="sr-skel-bar" style="width:62%"></div><div class="sr-skel-bar" style="width:32%;height:9px"></div></div></div>
  </div>
  <div class="pager hidden" id="qPager">
    <button class="pager-btn" id="qPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
    <span class="pager-info" id="qInfo">Page 1 of 1</span>
    <button class="pager-btn" id="qNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
  </div>
</div>
{_drawers_html()}"""
    return page_shell("Workstation", "dashboard", body, DASH_JS, settings=s, token=token, standalone=standalone)
