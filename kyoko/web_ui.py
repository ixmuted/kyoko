# kyoko/web_ui.py — Unified Transfer Hub (/dashboard & /hub) HTML builder.
# Editorial quiet header + flat inline telemetry, one-liner Hub composer,
# underlined filter tabs, clean Search Torrents drawer, and Inspect slide-over.

from kyoko.config import IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell
from kyoko.web_ui_js import DASH_JS

_PAPERCLIP_SVG = (
    '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" '
    'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="m21.44 11.05-9.19 9.19a6 6 0 0 1-8.49-8.49l8.57-8.57A4 4 0 1 1 18 8.84'
    'l-8.59 8.57a2 2 0 0 1-2.83-2.83l8.49-8.48"/></svg>'
)


def _search_drawer_html():
    return f"""
<div class="drawer-bg" id="drawerBg" data-open="false"></div>
<aside class="drawer" id="searchDrawer" data-open="false" aria-label="Search torrents">
  <div class="sr-top">
    <div class="drawer-head sr-head">
      <h2 class="drawer-title"><span>Search</span></h2>
      <button class="icon-btn sm" type="button" data-close aria-label="Close search">{icon("x", 18)}</button>
    </div>
    <form class="search-bar-clean" id="torrentSearchForm" role="search" autocomplete="off">
      <span class="search-ico" aria-hidden="true">{icon("search", 16)}</span>
      <input id="sInput" class="search-input-clean" type="search" placeholder="" aria-label="Search public torrent indexes" autocomplete="off" spellcheck="false">
      <button type="button" class="search-clear-btn" id="sClearBtn" aria-label="Clear search" hidden>{icon("x", 14)}</button>
      <kbd class="search-enter-hint" aria-hidden="true">&#8629;</kbd>
    </form>
    <div class="sr-filters">
      <select id="sSource" class="sm" aria-label="Torrent search source">
        <option value="all">All indexes</option>
        <option value="archive">Internet Archive</option>
        <option value="apibay">APIBay</option>
        <option value="yts">YTS Movies</option>
      </select>
      <select id="sSort" class="sm" aria-label="Sort search results">
        <option value="seeders">Sort: Seeders</option>
        <option value="size">Sort: Size</option>
        <option value="name">Sort: Name</option>
      </select>
      <select id="sSeeders" class="sm" aria-label="Minimum seeders">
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
      <div class="shist-chips" id="sHistChips" role="list" aria-label="Recent searches"></div>
    </div>
    <div class="sr-custom hidden" id="sCustom">
      <form class="search-bar-clean" id="sCustomForm" autocomplete="off">
        <span class="search-ico" aria-hidden="true">{icon("globe", 15)}</span>
        <input id="sUrl" class="search-input-clean mono" type="text" placeholder="https://site/search?q={{query}}" aria-label="Custom index URL" spellcheck="false">
        <kbd class="search-enter-hint" aria-hidden="true">&#8629;</kbd>
      </form>
      <label class="sw-label"><span class="sw"><input type="checkbox" id="sSave"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Save source (<span class="inline-code">{{query}}</span> or <span class="inline-code">{{q}}</span>)</span></label>
      <div class="chips" id="sSaved"></div>
    </div>
    <div class="sr-progress" id="sProgress"></div>
  </div>
  <div class="drawer-body sr-body">
    <div class="sr-status" id="sStatus"></div>
    <div id="sResults" class="sr-list"></div>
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
    <button class="icon-btn sm" type="button" data-close aria-label="Close details">{icon("x", 18)}</button>
  </div>
  <div class="drawer-body"></div>
</aside>"""


def build_ui_html(port, token, standalone=True, default_theme="dark", time_format="12h", settings=None):
    s = dict(settings or {})
    s.setdefault("theme", default_theme)
    s.setdefault("time_format", time_format)
    auto_sync_chk = " checked" if s.get("drive_auto_sync") else ""

    colab_bar = ""
    if IN_COLAB or not standalone:
        colab_bar = f"""
  <div class="colab-bar" id="colabBar">
    <div class="colab-bar-l">
      <span class="badge">{icon("colab", 14)}Google Colab</span>
      <span id="colabStatus">Cloud runtime active · desktop folder actions disabled</span>
    </div>
    <div class="colab-bar-r">
      <button class="btn sm" id="btnMount" type="button">{icon("google-drive", 14)}<span>Mount Drive</span></button>
      <label class="sw-label"><span class="sw"><input type="checkbox" id="colabAutoSync"{auto_sync_chk}><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Auto-sync Drive</span></label>
      <button class="btn sm" id="btnSyncNow" type="button">{icon("cloud-sync", 14)}<span>Sync now</span></button>
      <button class="btn sm" id="btnColabSearch" type="button">{icon("search", 14)}<span>Search</span></button>
    </div>
  </div>"""

    body = f"""
<div class="hub-page">
  {colab_bar}
  <header class="hub-head">
    <h1 class="hub-title">Transfers</h1>
    <div class="hub-telem" aria-label="Live transfer telemetry">
      <span class="telem-item mono" title="Download speed">
        <span class="telem-arrow" aria-hidden="true">&#8595;</span>
        <span id="kDl">0 B/s</span>
        <svg class="telem-spark" viewBox="0 0 48 14" width="48" height="14" preserveAspectRatio="none" aria-hidden="true"><path id="sparkLine" fill="none" stroke="var(--accent-brand, var(--accent))" stroke-width="1.4" stroke-linejoin="round" d="M0 13H48"/></svg>
      </span>
      <span class="telem-sep" aria-hidden="true"></span>
      <span class="telem-item mono" title="Upload speed">
        <span class="telem-arrow" aria-hidden="true">&#8593;</span>
        <span id="kUl">0 B/s</span>
      </span>
      <span class="telem-sep" aria-hidden="true"></span>
      <span class="telem-item mono" id="kAct">0 active · 0 peers</span>
      <span class="telem-sep" aria-hidden="true"></span>
      <button type="button" class="btn btn-ghost sm hub-search-btn" id="btnSearch" aria-label="Search torrents">{icon("search", 15)}<span>Search</span></button>
    </div>
  </header>

  <div class="hub-banner hidden" id="webrtcBanner" role="status">
    <div class="hub-banner-l">{icon("globe", 15)}<span><strong>WebRTC Hub</strong> — Local engine offline; browser peer fallback active.</span></div>
    <button class="btn btn-ghost sm" id="wrReconnect" type="button">Reconnect</button>
  </div>

  <form class="hub-composer" id="addForm" autocomplete="off">
    <button type="button" class="composer-icon-btn icon-btn" id="btnImportFile" aria-label="Import .torrent file" title="Import .torrent file">{_PAPERCLIP_SVG}</button>
    <input type="file" id="torrentFileInput" accept=".torrent" multiple hidden>
    <input type="text" id="magnetInput" class="composer-input" placeholder="Paste magnet link, infohash, or drop .torrent" aria-label="Paste magnet link, infohash, or drop .torrent file" spellcheck="false" maxlength="12000">
    <button type="submit" class="composer-submit" id="btnAddTransfer" aria-label="Add transfer" title="Add transfer (Enter)" disabled>{icon("arrow-up", 16)}</button>
  </form>

  <div class="hub-toolbar">
    <div class="u-tabs" role="tablist" aria-label="Filter by status">
      <button class="u-tab active" data-tab="all" role="tab" aria-selected="true" type="button">All <span class="n" id="n-all">0</span></button>
      <button class="u-tab" data-tab="active" role="tab" aria-selected="false" type="button">Active <span class="n" id="n-active">0</span></button>
      <button class="u-tab" data-tab="paused" role="tab" aria-selected="false" type="button">Paused <span class="n" id="n-paused">0</span></button>
      <button class="u-tab" data-tab="done" role="tab" aria-selected="false" type="button">Completed <span class="n" id="n-done">0</span></button>
      <button class="u-tab" data-tab="error" role="tab" aria-selected="false" type="button">Errors <span class="n" id="n-error">0</span></button>
    </div>
    <div class="hub-toolbar-r">
      <div class="search-field hub-filter" id="qSearchWrap">
        <span class="search-ico" aria-hidden="true">{icon("search", 15)}</span>
        <input id="qSearch" type="search" placeholder="" aria-label="Filter transfers" autocomplete="off" spellcheck="false">
        <button type="button" class="clear" aria-label="Clear filter">{icon("x", 13)}</button>
      </div>
      <button class="btn btn-ghost sm hidden" id="btnSelect" type="button">{icon("check-square", 14)}<span>Select</span></button>
      <button class="icon-btn sm hidden" id="btnQueueMenu" type="button" aria-label="Queue actions" title="Queue actions">{icon("ellipsis-vertical", 16)}</button>
    </div>
  </div>

  <div class="bulk hidden" id="bulk">
    <div class="cluster"><strong id="bulkN">0 selected</strong><button class="btn btn-ghost sm" id="bAll" type="button">Select all</button><button class="btn btn-ghost sm" id="bNone" type="button">Clear</button></div>
    <div class="cluster">
      <button class="btn sm" id="bPause" type="button">{icon("pause", 14)}<span>Pause</span></button>
      <button class="btn sm" id="bResume" type="button">{icon("play", 14)}<span>Resume</span></button>
      <button class="btn sm" id="bZip" type="button">{icon("file-archive", 14)}<span>Zip &amp; save</span></button>
      <button class="btn btn-danger-ghost sm" id="bRemove" type="button">{icon("trash-2", 14)}<span>Remove</span></button>
      <button class="btn btn-ghost sm" id="bDone" type="button">Done</button>
    </div>
  </div>

  <section class="hub-queue-wrap" aria-label="Transfer queue">
    <div id="queue" class="hub-queue-list"></div>
    <div class="pager hidden" id="qPager">
      <button class="pager-btn" id="qPrev" type="button" aria-label="Previous page">{icon("chevron-left", 15)}</button>
      <span class="pager-info" id="qInfo">Page 1 of 1</span>
      <button class="pager-btn" id="qNext" type="button" aria-label="Next page">{icon("chevron-right", 15)}</button>
    </div>
  </section>
</div>
{_search_drawer_html()}"""
    return page_shell("Hub", "dashboard", body, DASH_JS, settings=s, token=token, standalone=standalone)
