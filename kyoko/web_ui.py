# kyoko/web_ui.py — Workstation (/workstation, legacy /dashboard) HTML builder.
# Claude-aligned Workstation: custom status filter dropdown, top-right Queue Order menu,
# draggable Search Torrents bottom sheet with kebab menu, and zero redundant empty-state buttons.

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell
from kyoko.web_ui_js import DASH_JS


def _drawers_html():
    return f"""
<div class="sheet-scrim" id="searchScrim" hidden></div>
<aside class="ky-bottom-sheet search-sheet" id="searchDrawer" role="dialog" aria-modal="true" aria-label="Search torrents" data-open="false" hidden>
  <div class="sheet-drag-zone" id="searchDragZone"><span class="sheet-grabber"></span></div>
  <div class="sheet-head">
    <button class="icon-btn sheet-close" id="sClose" type="button" data-close aria-label="Close">{icon("x", 20)}</button>
    <h2 class="sheet-title">Search torrents</h2>
    <div class="ky-kebab" id="sKebabWrap">
      <button type="button" class="icon-btn ky-kebab-trigger" id="sKebabBtn" aria-label="Search options" aria-haspopup="menu" aria-expanded="false">{icon("more-vertical", 20)}</button>
      <div class="ky-kebab-menu" id="sKebabMenu" role="menu" hidden>
        <div class="ky-menu-header">Search options</div>
        <button type="button" class="ky-kebab-item" id="sUrlBtn" role="menuitem">{icon("globe", 16)}<span>Add custom URL / feed</span></button>
        <div class="ky-menu-sep"></div>
        <div class="ky-menu-header">Minimum seeders</div>
        <div class="s-seed-pills" id="sSeedPills" role="group" aria-label="Minimum seeders">
          <button type="button" class="s-seed-pill is-active" data-min-seeds="0">Any</button>
          <button type="button" class="s-seed-pill" data-min-seeds="5">5+</button>
          <button type="button" class="s-seed-pill" data-min-seeds="20">20+</button>
          <button type="button" class="s-seed-pill" data-min-seeds="50">50+</button>
        </div>
        <div class="ky-menu-sep"></div>
        <button type="button" class="ky-kebab-item" id="sClearCacheBtn" role="menuitem">{icon("refresh", 16)}<span>Clear cached searches</span></button>
        <button type="button" class="ky-kebab-item is-danger" id="sHistClearAll" role="menuitem">{icon("trash", 16)}<span>Clear search history</span></button>
      </div>
    </div>
  </div>
  <div class="sr-top">
    <form class="sheet-search-bar" id="torrentSearchForm" role="search">
      <span class="search-ico" aria-hidden="true">{icon("search", 17)}</span>
      <input type="search" id="sInput" placeholder="Search public torrents" aria-label="Search public torrent indexes" autocomplete="off" spellcheck="false">
      <button type="button" class="search-clear-btn" id="sClearBtn" aria-label="Clear search" hidden>{icon("x", 15)}</button>
    </form>
    <div class="sheet-filter-row">
      <div class="ky-dd is-left" id="sSourceDd" data-value="all">
        <button type="button" class="ky-dd-trigger" id="sSourceBtn" aria-haspopup="listbox" aria-expanded="false">
          <span class="ky-dd-label" id="sSourceLabel">All sources</span>
          <span class="ky-dd-chev">{icon("chevron-down", 15)}</span>
        </button>
        <div class="ky-dd-menu" id="sSourceMenu" role="listbox" hidden></div>
      </div>
      <div class="ky-dd" id="sSortDd" data-value="seeders">
        <button type="button" class="ky-dd-trigger" id="sSortBtn" aria-haspopup="listbox" aria-expanded="false">
          <span class="ky-dd-label" id="sSortLabel">Most seeders</span>
          <span class="ky-dd-chev">{icon("chevron-down", 15)}</span>
        </button>
        <div class="ky-dd-menu" id="sSortMenu" role="listbox" hidden>
          <button type="button" class="ky-dd-opt is-active" role="option" aria-selected="true" data-ssort="seeders"><span>Most seeders</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ssort="size"><span>Largest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ssort="name"><span>Name (A–Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        </div>
      </div>
    </div>
    <div class="shist-wrap" id="sHistWrap" hidden>
      <div class="shist-chips" id="sHistChips" role="list"></div>
    </div>
    <div class="sr-custom-card hidden" id="sCustom">
      <div class="sr-custom-head">
        <span class="sr-custom-title">{icon("globe", 14)}<span>Custom index or RSS feed</span></span>
        <span class="sr-custom-hint">Use <span class="inline-code">{{query}}</span> or <span class="inline-code">{{q}}</span></span>
      </div>
      <div class="sr-custom-row">
        <input id="sUrl" class="claude-input mono" type="url" placeholder="https://index.example/search?q={{query}}" aria-label="Custom search URL" spellcheck="false">
        <button class="btn primary sm" id="sCustomFetch" type="button">{icon("search", 14)}<span>Fetch</span></button>
      </div>
      <div class="sr-custom-foot">
        <label class="sw-label"><span class="sw"><input type="checkbox" id="sSave"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Save to source list</span></label>
      </div>
      <div class="chips" id="sSaved"></div>
    </div>
    <div class="sr-progress" id="sProgress"></div>
  </div>
  <div class="sheet-body drawer-body">
    <div class="sr-status-bar" id="sStatus"></div>
    <div id="sResults"></div>
  </div>
  <div class="sr-foot hidden" id="sPager">
    <button class="pager-btn" id="sPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
    <span class="pager-info" id="sInfo">Page 1 of 1</span>
    <button class="pager-btn" id="sNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
  </div>
</aside>
<div class="drawer-bg" id="drawerBg" data-open="false"></div>
<aside class="drawer" id="insp" data-open="false" aria-label="Transfer details">
  <div class="drawer-head">
    <h2 class="drawer-title"><span>Transfer details</span></h2>
    <button class="icon-btn sm" type="button" data-close aria-label="Close">{icon("x", 18)}</button>
  </div>
  <div class="drawer-body"></div>
</aside>"""


def _colab_bar_html(auto_sync_chk):
    return f"""
  <div class="colab-bar colab-only desktop-only" id="colabBar">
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

  <div class="toolbar ws-toolbar" id="queueToolbar">
    <div class="tb-group ws-tb-main" data-when="normal">
      <div class="ky-dd is-left" id="wsFilterDd" data-value="all">
        <button type="button" class="ky-dd-trigger" id="wsFilterBtn" aria-haspopup="listbox" aria-expanded="false">
          <span class="ky-dd-label" id="wsFilterLabel">All</span>
          <span class="ky-dd-badge" id="wsFilterCount">0</span>
          <span class="ky-dd-chev">{icon("chevron-down", 15)}</span>
        </button>
        <div class="ky-dd-menu" id="wsFilterMenu" role="listbox" hidden>
          <div class="ky-menu-header">Filter queue</div>
          <button type="button" class="ky-dd-opt is-active" role="option" aria-selected="true" data-tab="all"><span>All transfers</span><span class="ky-dd-opt-count" id="n-all">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-tab="active"><span>Active</span><span class="ky-dd-opt-count" id="n-active">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-tab="paused"><span>Paused</span><span class="ky-dd-opt-count" id="n-paused">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-tab="done"><span>Completed</span><span class="ky-dd-opt-count" id="n-done">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-tab="error"><span>Errors</span><span class="ky-dd-opt-count" id="n-error">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        </div>
      </div>
      <div class="search-field ws-search-wrap" id="qSearchWrap">
        <span class="search-ico" aria-hidden="true">{icon("search", 15)}</span>
        <input id="qSearch" type="search" placeholder="Filter transfers" aria-label="Filter transfers" autocomplete="off">
        <button type="button" class="search-clear-btn clear" aria-label="Clear filter">{icon("x", 15)}</button>
      </div>
      <div class="ky-dd desktop-only" id="qSortDd" data-value="queue">
        <button type="button" class="ky-dd-trigger" id="qSortBtn" aria-haspopup="listbox" aria-expanded="false">
          <span class="ky-dd-label" id="qSortLabel">Queue order</span>
          <span class="ky-dd-chev">{icon("chevron-down", 15)}</span>
        </button>
        <div class="ky-dd-menu" id="qSortMenu" role="listbox" hidden>
          <div class="ky-menu-header">Queue order</div>
          <button type="button" class="ky-dd-opt is-active" role="option" aria-selected="true" data-ws-sort="queue"><span>Queue order</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ws-sort="added_desc"><span>Newest added</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ws-sort="speed_desc"><span>Fastest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ws-sort="name"><span>Name (A–Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ws-sort="progress"><span>Progress</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-ws-sort="size"><span>Size</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        </div>
      </div>
      <button type="button" class="btn desktop-only" id="btnSelectMode">{icon("list-checks", 16)}<span>Select</span></button>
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
