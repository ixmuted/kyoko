# kyoko/page_upload_html.py — HTML body markup template for the Upload (/upload) page.

import html as html_lib

from kyoko.ui_icons import icon, illustration


def render_upload_body(trackers, search_box_fn, pager_fn):
    return f"""
<div class="page">
  <header class="page-head">
    <div class="page-head-text">
      <h1 class="page-title">Upload</h1>
      <p class="page-sub">Package files into a torrent and start seeding in one step.</p>
    </div>
    <div class="page-actions">
      <button type="button" class="btn primary" id="btnCreateTorrent">{icon("plus", 16)}<span>Create torrent</span></button>
    </div>
  </header>

  <div class="ky-scrim" id="createTorrentScrim" aria-hidden="true"></div>
  <section class="form-card ky-bottom-sheet" id="createTorrentSheet" role="dialog" aria-modal="true" aria-label="Create a torrent" aria-hidden="true">
    <div class="sheet-drag-zone" id="createDragZone"><span class="sheet-grabber"></span></div>
    <div class="ky-sheet-head" id="createHead">
      <button type="button" class="icon-btn" id="createClose" aria-label="Close">{icon("x", 20)}</button>
      <h2 class="ky-sheet-title">Create a torrent</h2>
      <button type="button" class="sheet-chevron-btn mb-only" data-sheet-chevron aria-label="Expand or minimize sheet">{icon("chevron-up", 18)}</button>
    </div>
    <div class="ky-sheet-body">
    <div class="form-card-head">
      <span class="tile">{icon("package", 22)}</span>
      <div>
        <div class="form-card-title">Create a torrent</div>
        <div class="form-card-sub">Choose what to share, then Kyoko builds the .torrent and magnet link.</div>
      </div>
    </div>

    <div class="dropzone" id="drop" tabindex="0" role="button" aria-label="Select a file or folder to package">
      {illustration("upload")}
      <div class="dz-title">Drop files here, or choose from your device</div>
      <div class="dz-sub">Up to 2 GB per batch · streamed directly <span id="batchMeta" hidden></span></div>
      <div class="dz-actions">
        <button class="btn" id="pickFileBtn" type="button">{icon("file", 16)}<span>Choose files</span></button>
        <button class="btn desktop-only" id="pickFolderBtn" type="button">{icon("folder", 16)}<span>Choose folder</span></button>
      </div>
      <input type="file" id="fileIn" multiple class="hidden">
      <input type="file" id="folderIn" webkitdirectory directory multiple class="hidden">
    </div>
    <div id="picked" class="stack hidden" style="gap:8px"></div>

    <div class="field desktop-only">
      <label for="path">Or use a path on this machine</label>
      <div class="cluster" style="flex-wrap:nowrap">
        <input id="path" class="input mono" placeholder="/path/to/file-or-folder" autocomplete="off">
        <button class="btn" id="browse" type="button">{icon("folder-open", 16)}<span>Browse</span></button>
      </div>
      <div class="form-hint">Use a path for files larger than the browser limit.</div>
    </div>

    <div class="field" id="tnameField">
      <label for="tname">Torrent Name</label>
      <input id="tname" class="input" maxlength="120" placeholder="Torrent Name">
    </div>

    <div class="accordion">
      <button type="button" class="accordion-head" id="advToggle" aria-expanded="false" aria-controls="advAccordion">
        <span>Advanced options</span><span class="chev">{icon("chevron-down", 16)}</span>
      </button>
      <div class="accordion-body adv-anim-wrap" id="advAccordion" data-open="false"><div class="adv-anim-inner">
        <div class="form-row-2">
          <div class="field">
            <label for="piece">Piece size</label>
            <select id="piece" class="block">
              <option value="0">Automatic</option>
              <option value="262144">256 KB</option>
              <option value="524288">512 KB</option>
              <option value="1048576">1 MB</option>
              <option value="4194304">4 MB</option>
            </select>
          </div>
          <div class="field">
            <label for="priv">Private torrent</label>
            <div class="row" style="padding:4px 0;border:0">
              <div class="row-desc" style="margin:0">Disable DHT and peer exchange</div>
              <label class="sw"><input type="checkbox" id="priv"><span class="sw-track"></span><span class="sw-thumb"></span></label>
            </div>
          </div>
        </div>
        <div class="field">
          <div class="cluster" style="justify-content:space-between">
            <label for="trackers">Tracker announce URLs</label>
            <div class="chips">
              <button type="button" class="chip" data-tr-preset="public">Public</button>
              <button type="button" class="chip" data-tr-preset="wss">WebRTC WSS</button>
              <button type="button" class="chip" data-tr-preset="both">Hybrid</button>
              <button type="button" class="chip" data-tr-preset="clear">Clear</button>
            </div>
          </div>
          <textarea id="trackers" class="input mono" rows="4">{html_lib.escape(trackers)}</textarea>
        </div>
        <div class="field">
          <label for="comment">Comment</label>
          <input id="comment" class="input" placeholder="Optional notes or checksum reference">
        </div>
      </div></div>
    </div>

    </div>
    <div class="ky-sheet-foot form-foot">
      <span class="form-hint">Saved to <span class="mono" id="storage">~/.kyoko/created</span></span>
      <button class="btn primary lg" id="create" type="button">{icon("sprout", 16)}<span>Create</span></button>
    </div>
  </section>

  <section aria-label="Published torrents">
    <div class="sec-head">
      <h2 class="sec-title">Published <span class="badge" id="count">0</span></h2>
    </div>
    <div class="toolbar" id="upToolbar">
      <div class="tb-group" data-when="normal">
        {search_box_fn("upSearch", "upQ", "Search published torrents", "", "Search published torrents")}
      </div>
      <div class="tb-group" data-when="normal">
        <button type="button" class="btn" id="upSelectMode">{icon("list-checks", 16)}<span>Select</span></button>
      </div>
      <div class="tb-group" data-when="select">
        <span class="sel-count" id="upSelN">0 selected</span>
        <button class="btn sm ghost" id="upSelAll" type="button">Select all</button>
        <button class="btn sm ghost" id="upSelNone" type="button">Clear</button>
      </div>
      <div class="tb-group" data-when="select">
        <button class="btn sm" id="upBulkCopy" type="button">{icon("torrent", 14)}<span>Copy links</span></button>
        <button class="btn sm danger" id="upBulkStop" type="button">{icon("trash-2", 14)}<span>Delete</span></button>
        <button class="btn sm primary" id="upSelDone" type="button">Done</button>
      </div>
    </div>
    <div id="list"></div>
    {pager_fn("upPager", "upPrev", "upNext", "upInfo")}
  </section>
</div>"""
