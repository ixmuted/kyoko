from app.core.config import IN_COLAB
from app.ui.assets import icon, illustration
from app.ui.tokens import page_shell
from app.ui.scripts.workstation import DASH_JS
from app.ui.scripts.workstation_offline import apply_workstation_patches

def _drawers_html():
    return f"""
<div class="drawer-bg" id="drawerBg" data-open="false"></div>
<aside class="drawer" id="searchDrawer" data-open="false" aria-label="Search torrents">
  <div class="sheet-drag-zone" id="searchDragZone"><span class="sheet-grabber"></span></div>
  <div class="sr-top">
    <div class="drawer-head sr-head" id="searchHead">
      <button class="icon-btn sm sr-close" type="button" id="sClose" data-close aria-label="Close">{icon("x", 20)}</button>
      <h2 class="drawer-title"><span>Search torrents</span></h2>
      <div class="sr-head-acts">
        <button type="button" class="sheet-chevron-btn mb-only" data-sheet-chevron aria-label="Expand or minimize sheet">{icon("chevron-up", 18)}</button>
        <div class="ky-kebab sr-kebab" id="sKebabWrap">
          <button type="button" class="icon-btn sm ky-kebab-trigger" id="sKebabBtn" aria-haspopup="menu" aria-expanded="false" aria-label="Search options">{icon("more-vertical", 20)}<span class="ky-badge-dot" id="sKebabDot" hidden></span></button>
          <div class="ky-kebab-menu" id="sKebabMenu" role="menu" hidden>
            <button type="button" class="ky-kebab-item" role="menuitem" data-skebab="refresh">{icon("refresh-cw", 20)}<span class="ky-item-label">Refresh search</span></button>
            <button type="button" class="ky-kebab-item" role="menuitem" data-skebab="custom">{icon("globe", 20)}<span class="ky-item-label">Custom</span></button>
            <div class="ky-menu-header sr-seed-header">Seeders filter</div>
          <div class="ky-seg" id="sSeedSeg" role="group" aria-label="Seeders filter mode">
            <button type="button" class="ky-seg-btn is-active" data-seeds-mode="auto">Auto</button>
            <button type="button" class="ky-seg-btn" data-seeds-mode="min">Min</button>
            <button type="button" class="ky-seg-btn" data-seeds-mode="max">Max</button>
          </div>
          <div class="sr-seed-range hidden" id="sSeedRangeWrap" style="padding:6px 4px 2px">
            <select id="sSeedRangeMenu" class="sm" aria-label="Seeders limit value" style="width:100%">
              <option value="5">5</option>
              <option value="10">10</option>
              <option value="25" selected>25</option>
              <option value="50">50</option>
              <option value="100">100</option>
              <option value="250">250</option>
              <option value="500">500</option>
              <option value="1000">1000</option>
            </select>
          </div>
          <div class="ky-menu-sep"></div>
          <button type="button" class="ky-kebab-item" role="menuitem" data-skebab="clear-cache">{icon("refresh", 20)}<span class="ky-item-label">Clear cached searches</span></button>
          <button type="button" class="ky-kebab-item is-danger" role="menuitem" data-skebab="clear-history">{icon("trash", 20)}<span class="ky-item-label">Clear search history</span></button>
          </div>
        </div>
      </div>
    </div>
    <form class="search-field block" id="torrentSearchForm" role="search">
      <span class="search-ico" aria-hidden="true">{icon("search", 16)}</span>
      <input type="search" id="sInput" placeholder="Search torrents" aria-label="Search public torrent indexes" autocomplete="off" spellcheck="false">
      <button type="button" class="search-clear-btn" id="sClearBtn" aria-label="Clear search" hidden>{icon("x", 15)}</button>
      <kbd aria-hidden="true">&crarr;</kbd>
    </form>
    <div class="sheet-filter-row" id="sFilterRow">
      <div class="ky-dd is-left" id="sSourceDd">
        <button type="button" class="ky-dd-trigger" id="sSourceBtn" aria-haspopup="listbox" aria-expanded="false"><span class="ky-dd-label" id="sSourceLabel">All sources</span><span class="ky-dd-chev">{icon("chevron-down", 15)}</span></button>
        <div class="ky-dd-menu" id="sSourceMenu" role="listbox" hidden></div>
      </div>
      <div class="ky-dd" id="sSortDd">
        <button type="button" class="ky-dd-trigger" id="sSortBtn" aria-haspopup="listbox" aria-expanded="false"><span class="ky-dd-label" id="sSortLabel">Most seeders</span><span class="ky-dd-chev">{icon("chevron-down", 15)}</span></button>
        <div class="ky-dd-menu" id="sSortMenu" role="listbox" hidden>
          <button type="button" class="ky-dd-opt is-active" role="option" aria-selected="true" data-sort-val="seeders"><span>Most seeders</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-sort-val="seeders_asc"><span>Fewest seeders</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-sort-val="leechers"><span>Most peers</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-sort-val="size"><span>Largest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-sort-val="size_asc"><span>Smallest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-sort-val="name"><span>Name (A-Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        </div>
      </div>
    </div>
    <div class="sr-filters">
      <select id="sSource" class="sm" aria-label="Torrent search source">
        <option value="all">All sources</option>
        <option value="apibay">APIBay</option>
        <option value="archive">Internet Archive</option>
        <option value="yts">YTS Movies</option>
        <option value="torrentscsv">Torrents-CSV</option>
        <option value="nyaa">Nyaa</option>
        <option value="solidtorrents">SolidTorrents</option>
        <option value="knaben">Knaben</option>
        <option value="bitsearch">BitSearch</option>
        <option value="eztv">EZTV</option>
        <option value="subsplease">SubsPlease</option>
        <option value="tokyotosho">TokyoTosho</option>
        <option value="distrowatch">DistroWatch</option>
        <option value="linuxtracker">LinuxTracker</option>
      </select>
      <select id="sSort" class="sm" aria-label="Sort search results">
        <option value="seeders">Sort: Most seeders</option>
        <option value="seeders_asc">Sort: Fewest seeders</option>
        <option value="leechers">Sort: Most peers</option>
        <option value="size">Sort: Largest</option>
        <option value="size_asc">Sort: Smallest</option>
        <option value="name">Sort: Name (A-Z)</option>
      </select>
      <input type="hidden" id="sSeedersMode" value="auto">
      <input type="hidden" id="sSeeders" value="25">
      <button class="sr-tool-btn" id="sUrlBtn" type="button" title="Search a custom index or RSS feed">{icon("link", 14)}<span>Custom URL</span></button>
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
        <input id="sUrl" class="input mono" type="url" placeholder="https://site.org/search?q={{query}}" aria-label="Custom search URL" spellcheck="false">
        <button class="btn primary sm" id="sCustomFetch" type="button">{icon("search", 14)}<span>Fetch</span></button>
      </div>
      <div class="sr-custom-foot">
        <label class="sw-label"><span class="sw"><input type="checkbox" id="sSave"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Save to source list</span></label>
      </div>
      <div class="chips" id="sSaved"></div>
    </div>
  </div>
  <div class="drawer-body">
    <div class="sr-status-bar hidden" id="sStatusBar">
      <div class="sr-status-left">
        <span class="sr-status-dot" id="sStatusDot" aria-hidden="true"></span>
        <span class="sr-status-text" id="sStatus"></span>
      </div>
      <div class="sr-status-right">
        <span class="sr-cache-pill hidden" id="sCachePill"></span>
        <button class="sr-refresh-btn hidden" id="sRefreshCacheBtn" type="button" title="Fetch fresh live results" aria-label="Refresh cached results"><svg class="ico sr-refresh-ico" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12a9 9 0 0 0-9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M3 12a9 9 0 0 0 9 9 9.75 9.75 0 0 0 6.74-2.74L21 16"/><path d="M16 16h5v5"/></svg><span>Refresh</span></button>
      </div>
    </div>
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

def build_ui_html(port, token, standalone=True, default_theme="system", time_format="12h", settings=None, initial_job_count=0):
    s = dict(settings or {})
    s.setdefault("theme", default_theme)
    s.setdefault("time_format", time_format)
    auto_sync_chk = " checked" if s.get("drive_auto_sync") else ""
    colab_bar = _colab_bar_html(auto_sync_chk) if (IN_COLAB or not standalone) else ""
    has_initial_jobs = int(initial_job_count or 0) > 0
    if has_initial_jobs:
        queue_cls = "queue-list list-card"
        queue_rk = ""
        queue_inner = '<div class="sr-skel sr-skel-delayed" style="padding:18px"><div class="sr-skel-card"><div class="sr-skel-bar" style="width:62%"></div><div class="sr-skel-bar" style="width:32%;height:9px"></div></div></div>'
    else:
        queue_cls = "queue-list"
        queue_rk = ' data-render-key="empty-desk"'
        queue_inner = f'<div class="empty">{illustration("workstation")}<h3>Your workstation is clear</h3><p>Add a magnet link or .torrent file, or use the search button to find public torrents.</p></div>'

    body = f"""
<div class="page wide">
  {colab_bar}
  <header class="page-head">
    <div class="page-head-text">
      <h1 class="page-title">Workstation<span id="wsOfflineIco" class="ws-offline-ico hidden" title="No internet connection" aria-label="No internet connection">{icon("wifi-off", 20)}</span></h1>
      <p class="page-sub">Queue, files and peers for every transfer, in one place.</p>
    </div>
    <div class="page-actions">
      <button type="button" class="btn" id="btnSearch">{icon("search", 16)}<span>Search torrents</span></button>
      <button class="icon-btn hidden" id="btnQueueMenu" type="button" aria-label="Queue actions" title="Queue actions">{icon("kebab", 18)}</button>
    </div>
  </header>

  <div class="ws-upd-banner hidden" id="wsUpdateBanner" role="status" aria-live="polite">
    <div class="ws-upd-l">
      <span class="ws-upd-svg" aria-hidden="true">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 3v10"/>
          <path d="m8 9 4 4 4-4"/>
          <path d="M5 17a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2"/>
          <circle cx="19" cy="5" r="2.2" fill="currentColor" stroke="none"/>
        </svg>
      </span>
      <div class="ws-upd-copy">
        <span class="ws-upd-title" id="wsUpdTitle">Update available</span>
        <span class="ws-upd-sub" id="wsUpdSub">A newer version of Kyoko is ready to install.</span>
      </div>
    </div>
    <div class="ws-upd-acts">
      <a class="btn sm primary" id="wsUpdGo" href="/settings#updates">View update</a>
      <button class="icon-btn sm" id="wsUpdDismiss" type="button" aria-label="Dismiss update notice" title="Dismiss">{icon("x", 15)}</button>
    </div>
  </div>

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
    <div class="tb-group ws-toolbar" data-when="normal">
      <div class="ky-dd is-left ws-filter" id="wsFilterDd" data-value="all">
        <button type="button" class="ky-dd-trigger" id="wsFilterBtn" aria-haspopup="listbox" aria-expanded="false">
          <span class="ky-dd-label" id="wsFilterLabel">All</span>
          <span class="ky-dd-badge" id="wsFilterCount">0</span>
          <span class="ky-dd-chev">{icon("chevron-down", 15)}</span>
        </button>
        <div class="ky-dd-menu" role="listbox" id="wsFilterMenu" hidden>
          <div class="ky-menu-header">Filter queue</div>
          <button type="button" class="ky-dd-opt is-active" role="option" aria-selected="true" data-filter="all"><span>All transfers</span><span class="ky-dd-opt-count" data-count-for="all">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-filter="active"><span>Active</span><span class="ky-dd-opt-count" data-count-for="active">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-filter="paused"><span>Paused</span><span class="ky-dd-opt-count" data-count-for="paused">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-filter="done"><span>Completed</span><span class="ky-dd-opt-count" data-count-for="done">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-filter="error"><span>Errors</span><span class="ky-dd-opt-count" data-count-for="error">0</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        </div>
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

  <div class="{queue_cls}" id="queue" data-sel-heading="Transfers"{queue_rk}>
    {queue_inner}
  </div>
  <div class="pager hidden" id="qPager">
    <button class="pager-btn" id="qPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
    <span class="pager-info" id="qInfo">Page 1 of 1</span>
    <button class="pager-btn" id="qNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
  </div>
</div>
{_drawers_html()}"""
    return page_shell("Workstation", "dashboard", body, apply_workstation_patches(DASH_JS), settings=s, token=token, standalone=standalone)
