import html as html_lib

from app.ui.assets import icon, illustration

def render_upload_body(trackers, search_box_fn, pager_fn):
    return f"""
<div class="page">
  <header class="page-head">
    <div class="page-head-text">
      <h1 class="page-title">Upload</h1>
      <p class="page-sub">Package files into a torrent and manage seeding with your auto-stop timer.</p>
    </div>
  </header>

  <section class="form-card up-create-card" id="createTorrentCard" aria-label="Create a torrent">
    <div class="form-card-head">
      <span class="tile">{icon("package", 22)}</span>
      <div>
        <div class="form-card-title">Create a torrent</div>
        <div class="form-card-sub">Choose files or a folder, then Kyoko builds the .torrent and magnet link (seeding starts when you choose).</div>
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
        <input id="path" class="input mono" style="flex:1;min-width:0" placeholder="/path/to/file-or-folder" autocomplete="off">
        <button class="btn" id="browse" type="button">{icon("folder-open", 16)}<span>Browse</span></button>
      </div>
      <div class="form-hint">Use a path for files larger than the browser limit.</div>
    </div>

    <div class="adv-anim-wrap" id="tnameWrap" data-open="false"><div class="adv-anim-inner">
      <div class="field" id="tnameField" style="margin-top:2px">
        <label for="tname">Torrent name (optional)</label>
        <input id="tname" class="input" maxlength="120" placeholder="Defaults to folder name" autocomplete="off">
      </div>
    </div></div>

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
          <label for="webseeds">WebSeed URLs (HTTPS only, optional)</label>
          <textarea id="webseeds" class="input mono" rows="2" placeholder="https://cdn.example.com/files/"></textarea>
          <div class="form-hint">Public HTTPS URLs only (max 8). HTTP, credentials, and private/LAN targets are blocked.</div>
        </div>
        <div class="field">
          <label for="comment">Comment</label>
          <input id="comment" class="input" placeholder="Optional notes or checksum reference">
        </div>
      </div></div>
    </div>

    <div class="form-foot">
      <span class="form-hint">Saved to <span class="mono" id="storage">~/.kyoko/created</span></span>
      <button class="btn primary lg" id="create" type="button">{icon("sprout", 16)}<span>Create torrent</span></button>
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
        <button class="btn sm danger" id="upBulkStop" type="button">{icon("trash-2", 14)}<span>Delete</span></button>
        <button class="btn sm primary" id="upSelDone" type="button">Done</button>
      </div>
    </div>
    <div id="upTopSentinel" class="lib-sentinel hidden" aria-hidden="true"></div>
    <div id="list"></div>
    <div id="upSentinel" class="lib-sentinel hidden" aria-hidden="true"></div>
  </section>
  <button type="button" class="ky-top-btn" id="upTopBtn" aria-label="Back to top" title="Back to top">{icon("arrow-up", 18)}</button>
</div>"""

import html as html_lib
import json

from app.core.config import CONFIG
from app.ui.assets import icon, illustration
from app.ui.tokens import page_shell

UPLOAD_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); };
  var picked = [], upQuery = '', loading = false, upSel = new Set(), upSelecting = false;
  var UP_PAGE_SIZE = 25, UP_MAX_WINDOW = 100, UP_TOP_BTN_THRESHOLD = 100;
  var upStart = 0, upHasMore = false, upTotal = 0;
  function upSkelHtml(n) {
    var out = '';
    for (var i = 0; i < (n || 3); i++) {
      var w1 = 48 + ((i * 17) % 34);
      var w2 = 24 + ((i * 11) % 22);
      out += '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:' + w1 + '%"></div><div class="sr-skel-bar" style="width:' + w2 + '%;height:9px"></div></div>';
    }
    return '<div class="sr-skel" style="padding:12px 0">' + out + '</div>';
  }
  var ILL_PUB = __ILL_PUB__;
  var MAX = 2 * 1024 * 1024 * 1024, MAX_FILES = 200, submitting = false;
  var PRESET_PUBLIC = [
    'udp://tracker.opentrackr.org:1337/announce', 'udp://open.stealth.si:80/announce', 'udp://tracker.torrent.eu.org:451/announce',
    'udp://open.demonii.com:1337/announce', 'udp://open.tracker.cl:1337/announce', 'udp://exodus.desync.com:6969/announce',
    'udp://tracker.qu.ax:6969/announce', 'udp://tracker.dler.org:6969/announce', 'udp://explodie.org:6969/announce',
    'udp://tracker.tiny-vps.com:6969/announce', 'udp://tracker.fnix.net:6969/announce', 'udp://public.popcorn-tracker.org:6969/announce',
    'http://tracker.opentrackr.org:1337/announce', 'http://tracker2.dler.org:80/announce', 'http://bt1.archive.org:6969/announce',
    'https://tracker.aburaya.live:443/announce', 'https://tracker.tamersunion.org:443/announce', 'https://1.tracker.eu.org:443/announce'
  ].join('\n');
  var PRESET_WSS = [
    'wss://tracker.openwebtorrent.com',
    'wss://tracker.btorrent.xyz',
    'wss://tracker.webtorrent.dev'
  ].join('\n');

  function dl(url) {
    var u = String(url || '');
    if (!/^\/download(?:_file)?(?:\?|$|\/)/.test(u)) { toast('Invalid download URL', 'error'); return; }
    var a = document.createElement('a'); a.href = u; a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }
  function sanitizeRelPath(p) {
    return String(p || 'file.bin').replace(/\\/g, '/').split('/').filter(function (seg) {
      return seg && seg !== '.' && seg !== '..';
    }).map(function (seg) { return seg.replace(/[\x00-\x1f]/g, '').trim(); }).filter(Boolean).join('/') || 'file.bin';
  }

  function totalPickedBytes() {
    return picked.reduce(function (acc, f) { return acc + Number(f.size || 0); }, 0);
  }

  function isFolderSelection() {
    if (picked.length > 1) return true;
    if (picked.length === 1) {
      var rel = String(picked[0].webkitRelativePath || '');
      return rel.indexOf('/') !== -1;
    }
    var p = el('path') ? el('path').value.trim() : '';
    if (!p) return false;
    var base = p.replace(/[\/]+$/, '').split(/[\/]/).pop() || '';
    return base.indexOf('.') === -1 || p.endsWith('/') || p.endsWith('\\');
  }

  function syncTorrentNameVisibility() {
    var wrap = el('tnameWrap'), tn = el('tname');
    var show = isFolderSelection();
    if (wrap) {
      wrap.setAttribute('data-open', show ? 'true' : 'false');
      wrap.classList.toggle('is-open', show);
    }
    if (!show && tn) tn.value = '';
  }

  if (el('tname')) {
    el('tname').addEventListener('input', function (e) {
      var clean = String(e.target.value || '').replace(/[\/\x00-\x1f\x7f]/g, '').slice(0, 120);
      if (clean !== e.target.value) e.target.value = clean;
    });
  }
  if (el('path')) {
    el('path').addEventListener('input', syncTorrentNameVisibility);
  }

  function renderPicked() {
    var box = el('picked'), tot = totalPickedBytes(), bm = el('batchMeta');
    if (bm) {
      bm.hidden = !picked.length;
      bm.textContent = picked.length ? ('· ' + picked.length + (picked.length === 1 ? ' file (' : ' files (') + fmtBytes(tot) + ' / 2 GB)') : '';
    }
    box.innerHTML = picked.map(function (f, i) {
      var raw = f.webkitRelativePath || f.name || '';
      var isDirItem = raw.indexOf('/') !== -1;
      return '<div class="up-chosen">' + I(isDirItem ? 'folder' : 'file', 16) +
        '<span class="nm">' + esc(raw) + '</span>' +
        '<span class="up-chosen-size text-muted mono">' + fmtBytes(f.size) + '</span>' +
        '<button type="button" class="icon-btn sm" data-rm-pick="' + i + '" aria-label="Remove file">' + I('x', 14) + '</button></div>';
    }).join('');
    box.classList.toggle('hidden', !picked.length);
    syncTorrentNameVisibility();
  }

  function addFiles(list) {
    var curTotal = totalPickedBytes();
    Array.prototype.forEach.call(list || [], function (f) {
      if (picked.length >= MAX_FILES) {
        toast('Up to ' + MAX_FILES + ' files per batch', 'error');
        return;
      }
      if (curTotal + f.size > MAX) {
        toast('Batch exceeds 2 GB limit', 'error');
        return;
      }
      var fKey = sanitizeRelPath(f.webkitRelativePath || f.name || '');
      if (!picked.some(function (p) { return sanitizeRelPath(p.webkitRelativePath || p.name || '') === fKey && p.size === f.size; })) {
        picked.push(f);
        curTotal += f.size;
      }
    });
    renderPicked();
  }

  var dz = el('drop');
  dz.addEventListener('click', function (e) {
    if (e.target.closest('button')) return;
    el('fileIn').click();
  });
  dz.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); el('fileIn').click(); }
  });
  ['dragenter', 'dragover'].forEach(function (n) {
    dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.add('dragover'); });
  });
  ['dragleave', 'drop'].forEach(function (n) {
    dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.remove('dragover'); });
  });
  dz.addEventListener('drop', function (e) { addFiles(e.dataTransfer.files); });

  el('pickFileBtn').addEventListener('click', function (e) { e.stopPropagation(); el('fileIn').click(); });
  el('pickFolderBtn').addEventListener('click', function (e) { e.stopPropagation(); el('folderIn').click(); });
  el('fileIn').addEventListener('change', function (e) { addFiles(e.target.files); e.target.value = ''; });
  el('folderIn').addEventListener('change', function (e) { addFiles(e.target.files); e.target.value = ''; });

  var advBtn = el('advToggle'), advBody = el('advAccordion');
  if (advBtn && advBody) {
    advBtn.addEventListener('click', function () {
      var open = advBody.getAttribute('data-open') === 'true';
      var next = !open;
      advBody.setAttribute('data-open', next ? 'true' : 'false');
      advBody.classList.toggle('is-open', next);
      advBtn.setAttribute('aria-expanded', next ? 'true' : 'false');
      var wrap = advBtn.closest('.accordion'); if (wrap) wrap.classList.toggle('open', next);

    });
  }
  if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) {
    if (el('create')) el('create').innerHTML = I('sprout', 16) + '<span>Create</span>'; if (el('trackers')) el('trackers').value = '';
    if (el('tname')) el('tname').placeholder = '';
    if (el('comment')) el('comment').placeholder = '';
  }

  function findUpload(id) {
    return (window.__ups || []).filter(function (x) { return x.id === id; })[0];
  }

  function openUploadDetails(u) {
    window.__kyOpenUploadDetails(u, { fmtDate: fmtDate });
  }

  document.addEventListener('click', async function (e) {
    var rm = e.target.closest('[data-rm-pick]');
    if (rm) { picked.splice(Number(rm.dataset.rmPick), 1); renderPicked(); return; }
    var pr = e.target.closest('[data-tr-preset]');
    if (pr) {
      var mode = pr.dataset.trPreset;
      if (mode === 'public') el('trackers').value = PRESET_PUBLIC;
      else if (mode === 'wss') el('trackers').value = PRESET_WSS;
      else if (mode === 'both') el('trackers').value = PRESET_PUBLIC + '\n' + PRESET_WSS;
      else el('trackers').value = '';
      return;
    }
    var udet = e.target.closest('[data-udet]');
    if (udet) { var ud = findUpload(udet.dataset.udet); if (ud) openUploadDetails(ud); return; }
    var udc = e.target.closest('[data-up-det-copy]');
    if (udc) { var uc = findUpload(udc.dataset.upDetCopy); if (uc && uc.magnet) copyText(uc.magnet).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); return; }
    var udq = e.target.closest('[data-up-det-qr]');
    if (udq) { var uq = findUpload(udq.dataset.upDetQr); if (uq) { var dm = document.querySelector('.modal-backdrop [data-dlg-close]'); if (dm) dm.click(); setTimeout(function () { openQrModal(uq.name, uq.magnet, uq.info_hash || extractInfoHash(uq.magnet || '')); }, 180); } return; }
    var udd = e.target.closest('[data-up-det-dl]');
    if (udd) { var udl = findUpload(udd.dataset.upDetDl); if (udl && udl.download_url) dl(udl.download_url); return; }
    var upSeedBtn = e.target.closest('[data-up-seed]');
    if (upSeedBtn) {
      var u0 = findUpload(upSeedBtn.dataset.upSeed);
      if (u0) {
        var r0 = await act('toggle_upload_seed', { upload_id: u0.id, enable: !u0.seeding });
        toast(r0.ok ? (r0.seeding ? (r0.hours ? 'Seeding for ' + r0.hours + 'h' : 'Seeding started') : 'Seeding stopped') : (r0.error || 'Action failed'), r0.ok ? 'success' : 'error');
        if (r0.ok) loadUploads('refresh');
      }
      return;
    }
    var uds = e.target.closest('[data-up-det-seed]');
    if (uds) {
      var us = findUpload(uds.dataset.upDetSeed);
      if (us) {
        var r = await act('toggle_upload_seed', { upload_id: us.id, enable: !us.seeding });
        toast(r.ok ? (r.seeding ? (r.hours ? 'Seeding for ' + r.hours + 'h' : 'Seeding started') : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error');
        if (r.ok) {
          us.seeding = !!r.seeding;
          uds.classList.toggle('primary', !us.seeding);
          uds.innerHTML = I(us.seeding ? 'pause' : 'sprout', 15) + '<span>' + (us.seeding ? 'Stop seeding' : 'Start seeding') + '</span>';
          var sheet = uds.closest('.lib-det-sheet');
          var badge = sheet && sheet.querySelector('.insp-row .pill');
          if (badge) {
            badge.className = 'pill ' + (us.seeding ? 'ok' : 'plain');
            badge.textContent = us.seeding ? 'Seeding' : 'Idle';
          }
          loadUploads('refresh');
        }
      }
      return;
    }
    var ukBtn = e.target.closest('[data-uk]');
    if (ukBtn) {
      var u = findUpload(ukBtn.dataset.uk);
      if (!u) return;
      var ih = u.info_hash || extractInfoHash(u.magnet || '');
      KMenu.open(ukBtn, [
        { label: 'Transfer details', icon: 'info', onClick: function () { openUploadDetails(u); } },
        { sep: true },
        { label: 'Copy magnet', icon: 'torrent', hidden: !u.magnet, onClick: function () { copyText(u.magnet).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Copy infohash', icon: 'hash', hidden: !ih, onClick: function () { copyText(ih).then(function (ok) { toast(ok ? 'Infohash copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !u.magnet && !ih, onClick: function () { openQrModal(u.name, u.magnet, ih); } },
        { label: 'Download .torrent', icon: 'download', hidden: !u.download_url, onClick: function () { dl(u.download_url); } },
        { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename publication', label: 'Name', value: u.name, maxlength: 180 }); if (n && n.trim()) { var r = await act('rename_upload', { upload_id: u.id, name: n.trim() }); toast(r.ok ? 'Renamed' : (r.error || 'Rename failed'), r.ok ? 'success' : 'error'); if (r.ok) loadUploads('refresh'); } } },
        { label: 'Select', icon: 'list-checks', onClick: function () { upSelecting = true; upSel.add(u.id); syncUpToolbar(); renderUploads(); } },
        { label: u.seeding ? 'Stop seeding' : 'Start seeding', icon: u.seeding ? 'pause' : 'sprout', onClick: async function () { var r = await act('toggle_upload_seed', { upload_id: u.id, enable: !u.seeding }); toast(r.ok ? (r.seeding ? (r.hours ? 'Seeding for ' + r.hours + 'h' : 'Seeding started') : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error'); if (r.ok) loadUploads('refresh'); } },
        { sep: true }, { label: 'Delete', icon: 'trash-2', danger: true, onClick: function () { stopSeeding(u); } }
      ]);
      return;
    }
  });

  el('browse').addEventListener('click', async function () {
    var p = await pickPath({ title: 'Select source file or folder', files: true, start: el('path').value.trim() });
    if (p) { el('path').value = p; syncTorrentNameVisibility(); }
  });

  function newBatchId() {
    var rid = (window.crypto && typeof crypto.randomUUID === 'function')
      ? crypto.randomUUID().replace(/-/g, '').slice(0, 12)
      : (Math.floor(Date.now()).toString(36) + 'x');
    return 'b_' + Date.now().toString(36) + '_' + rid;
  }

  async function uploadStreamedFile(batchId, f) {
    var ac = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var timer = ac ? setTimeout(function () { try { ac.abort(); } catch (e) {} }, 120000) : null;
    try {
      var relName = sanitizeRelPath(f.webkitRelativePath || f.name || 'file.bin');
      var resp = await fetch('/api/upload_file', {
        method: 'POST',
        credentials: 'same-origin',
        headers: {
          'Content-Type': 'application/octet-stream',
          'X-Kyoko-Token': (window.KYOKO && window.KYOKO.token) || '',
          'X-Kyoko-Batch': batchId,
          'X-Kyoko-Filename': encodeURIComponent(relName)
        },
        body: f,
        signal: ac ? ac.signal : undefined
      });
      if (timer) clearTimeout(timer);
      var data = await resp.json().catch(function () { return { ok: false, error: 'Upload failed (' + resp.status + ')' }; });
      if (!resp.ok || !data.ok) throw new Error(data.error || ('Upload failed (' + resp.status + ')'));
      return data;
    } catch (e) {
      if (timer) clearTimeout(timer);
      if (e && e.name === 'AbortError') throw new Error('Upload timed out');
      throw e;
    }
  }

  el('create').addEventListener('click', async function () {
    if (submitting) return;
    var path = el('path').value.trim();
    if (!path && !picked.length) {
      toast('Select files or enter a source path first', 'error');
      return;
    }
    var btn = el('create');
    submitting = true;
    btn.disabled = true;
    var batchId = '';
    try {
      if (picked.length) {
        batchId = newBatchId();
        for (var i = 0; i < picked.length; i++) {
          btn.innerHTML = I('refresh-cw', 16) + '<span>Uploading ' + (i + 1) + '/' + picked.length + '\u2026</span>';
          await uploadStreamedFile(batchId, picked[i]);
        }
      }
      btn.innerHTML = I('refresh-cw', 16) + '<span>Packaging\u2026</span>';
      var r = await act('create_torrent', {
        path: path,
        upload_batch: batchId,
        name: isFolderSelection() ? el('tname').value.trim() : '',
        piece_length: Number(el('piece').value || 0),
        trackers: el('trackers').value,
        web_seeds: el('webseeds') ? el('webseeds').value : '',
        comment: el('comment').value.trim(),
        private: el('priv').checked,
        auto_seed: false
      });
    } catch (err) {
      r = { ok: false, error: (err && err.message) || 'Upload interrupted' };
    } finally {
      submitting = false;
      btn.disabled = false;
      btn.innerHTML = I('sprout', 16) + '<span>Create torrent</span>';
    }
    if (!r.ok) { toast(r.error || 'Could not create torrent', 'error'); return; }
    var pubName = (r.upload && r.upload.name) || el('tname').value.trim() || 'Torrent';
    notifyEvent('Torrent published', pubName + (r.seeding_queued ? ' is now seeding.' : ' is ready.'), 'upload');
    picked = [];
    renderPicked();
    if (el('path')) el('path').value = '';
    if (el('tname')) el('tname').value = '';
    if (el('webseeds')) el('webseeds').value = '';
    if (el('comment')) el('comment').value = '';
    syncTorrentNameVisibility();
    toast(pubName + (r.seeding_queued ? ' created and queued for seeding' : ' created (seeding off)'), 'success');
    loadUploads('reset');
  });

  async function stopSeeding(u) {
    var delFile = false;
    var ok = await dialog({
      title: 'Delete?',
      text: u.name,
      danger: true,
      confirm: 'Delete',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Also delete local .torrent file</span></label>',
      onConfirm: function (card) { var cb = card.querySelector('#delFile'); delFile = !!(cb && cb.checked); }
    });
    if (!ok) return;
    var r = await act('delete_upload', { upload_id: u.id, delete_file: delFile });
    toast(r.ok ? 'Removed from published torrents' : (r.error || 'Could not remove'), r.ok ? 'success' : 'error');
    loadUploads('refresh');
  }

  function upSelected() { return (window.__ups || []).filter(function (u) { return upSel.has(u.id); }); }
  function syncUpToolbar() {
    var ups = window.__ups || [];
    el('upToolbar').classList.toggle('is-select', upSelecting);
    document.body.classList.toggle('is-selecting', upSelecting);
    el('upSelN').textContent = upSel.size + ' selected';
    var msc = el('mbSelCount'); if (msc) msc.textContent = upSel.size + ' selected';
    var msd = el('mbSelDel'), mst = el('mbSelToggleLbl');
    if (msd) msd.disabled = upSel.size === 0;
    if (mst) mst.textContent = (ups.length > 0 && upSel.size >= ups.length) ? 'Deselect all' : 'Select all';
    var ubs = el('upBulkStop'); if (ubs) ubs.disabled = upSel.size === 0;
    el('upSelectMode').classList.toggle('hidden', !ups.length && !upSelecting);
  }
  function syncUpSelDom() {
    var box = el('list');
    if (box && (window.__ups || []).length) {
      box.classList.toggle('selecting', upSelecting);
      box.querySelectorAll('.job[data-uid]').forEach(function (row) {
        var on = upSel.has(row.dataset.uid);
        row.classList.toggle('selected', on);
        var cb = row.querySelector('input[data-usel]');
        if (cb && cb.checked !== on) cb.checked = on;
      });
    }
  }
  function setUpSelecting(on) { upSelecting = !!on; if (!on) upSel.clear(); syncUpToolbar(); syncUpSelDom(); }
  window.__kyEnterSelect = function (id) { upSelecting = true; if (id) upSel.add(id); syncUpToolbar(); syncUpSelDom(); };
  window.__kyExitSelect = function () { if (upSelecting) setUpSelecting(false); };
  function toggleUpSel(id) { if (upSel.has(id)) upSel.delete(id); else upSel.add(id); syncUpToolbar(); syncUpSelDom(); }

  function renderUploads() {
    var box = el('list'), items = window.__ups || [];
    document.body.classList.toggle('up-is-empty', !items.length && !upQuery); document.body.classList.toggle('up-has-items', !!(items.length || upQuery));
    if (!items.length) {
      box.className = '';
      box.innerHTML = '<div class="empty">' + ILL_PUB + '<h3>' + (upQuery ? 'No matching torrents' : 'Nothing published yet') + '</h3><p>' + (upQuery ? 'Try a different search term.' : 'Torrents you create above will appear here.') + '</p></div>';
      return;
    }
    box.className = 'list-card' + (upSelecting ? ' selecting' : '');
    box.innerHTML = items.map(function (u) {
      var h = u.info_hash || extractInfoHash(u.magnet || '');
      var meta = '<span class="m"><b>' + esc(u.size_h || fmtBytes(u.size)) + '</b></span><span class="m">' + esc(fmtDate(u.created_at)) + '</span>' +
        (h ? '<span class="m mono">' + esc(h.slice(0, 6)) + '\u2026' + esc(h.slice(-4)) + '</span>' : '');
      var isSeed = !!u.seeding;
      var seedPill = isSeed ? '<span class="pill ok">Seeding</span>' : '<span class="pill">Seeding off</span>';
      return '<div class="job ' + (isSeed ? 'st-ok' : 'st-idle') + (upSel.has(u.id) ? ' selected' : '') + '" data-uid="' + esc(u.id) + '">' +
        '<span class="job-check"><input type="checkbox" data-usel="' + esc(u.id) + '"' + (upSel.has(u.id) ? ' checked' : '') + ' aria-label="Select torrent"></span>' +
        '<span class="job-ico">' + I(u.private ? 'lock' : 'package', 18) + '</span>' +
        '<div class="job-info"><div class="job-line"><span class="job-name" title="' + esc(u.name) + '">' + esc(u.name) + '</span></div><div class="job-meta">' + meta + '</div></div>' +
        '<div class="job-status">' + seedPill + (u.private ? '<span class="badge">Private</span>' : '') + '</div>' +
        '<div class="job-actions">' +
          '<button class="icon-btn sm" type="button" data-up-seed="' + esc(u.id) + '" data-tip="' + (isSeed ? 'Stop seeding' : 'Start seeding') + '" aria-label="' + (isSeed ? 'Stop seeding' : 'Start seeding') + '">' + I(isSeed ? 'pause' : 'sprout', 16) + '</button>' +
          (u.magnet ? '<button class="icon-btn sm" type="button" data-copy="' + esc(u.magnet) + '" data-tip="Copy magnet" aria-label="Copy magnet">' + I('torrent', 16) + '</button>' : '') +
          '<button class="icon-btn sm" type="button" data-uk="' + esc(u.id) + '" data-tip="More actions" aria-label="More actions">' + I('ellipsis-vertical', 16) + '</button>' +
        '</div></div>';
    }).join('');
  }

  function upScrollerEl() {
    var sheet = el('mSheetScroll');
    return (sheet && sheet.offsetParent !== null) ? sheet : null;
  }
  function upFirstRowPos() {
    var box = el('list');
    if (!box) return 0;
    var sheet = upScrollerEl();
    var viewTop = sheet ? sheet.getBoundingClientRect().top : 0;
    var rows = box.querySelectorAll('.job[data-uid]');
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].getBoundingClientRect().bottom > viewTop) return i;
    }
    return 0;
  }
  function syncUpTopBtn() {
    var btn = el('upTopBtn');
    if (!btn) return;
    btn.classList.toggle('is-visible', (upStart + upFirstRowPos()) >= UP_TOP_BTN_THRESHOLD);
  }
  function scrollUpToTopSmooth() {
    var sheet = upScrollerEl();
    if (upStart > 0) {
      loadUploads('reset').then(function () {
        if (sheet) sheet.scrollTo({ top: 0, behavior: 'smooth' });
        else window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    } else {
      if (sheet) sheet.scrollTo({ top: 0, behavior: 'smooth' });
      else window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }
  function syncUpTopSentinel(busy) {
    var s = el('upTopSentinel');
    if (!s) return;
    var len = (window.__ups || []).length;
    if (busy) { s.classList.remove('hidden'); s.innerHTML = upSkelHtml(2); }
    else if (upStart > 0 && len) { s.classList.remove('hidden'); s.innerHTML = ''; }
    else { s.classList.add('hidden'); s.innerHTML = ''; }
  }
  function syncUpSentinel(busy) {
    var s = el('upSentinel');
    if (!s) return;
    var len = (window.__ups || []).length;
    if (busy) { s.classList.remove('hidden'); s.innerHTML = upSkelHtml(2); }
    else if (upHasMore && len) { s.classList.remove('hidden'); s.innerHTML = ''; }
    else { s.classList.add('hidden'); s.innerHTML = ''; }
  }
  function upAnchorById(id) {
    if (!id) return null;
    var rows = document.querySelectorAll('#list .job[data-uid]');
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].getAttribute('data-uid') === id) return rows[i];
    }
    return null;
  }

  var upLoadSeq = 0;
  async function loadUploads(mode) {
    var kind = (mode === 'down') ? 'down' : (mode === 'up' ? 'up' : (mode === 'refresh' ? 'refresh' : 'reset'));
    var cur = window.__ups || [];
    if (kind === 'down' && (loading || !upHasMore)) return;
    if (kind === 'up' && (loading || upStart <= 0)) return;
    var seq = ++upLoadSeq;
    loading = true;
    var fetchOff = 0, fetchSize = UP_PAGE_SIZE;
    var box = el('list');
    if (kind === 'reset') {
      syncUpTopSentinel(false);
      syncUpSentinel(false);
      if (box) { box.className = ''; box.innerHTML = upSkelHtml(5); }
      fetchOff = 0;
    } else if (kind === 'down') {
      syncUpSentinel(true);
      fetchOff = upStart + cur.length;
    } else if (kind === 'up') {
      syncUpTopSentinel(true);
      fetchOff = Math.max(0, upStart - UP_PAGE_SIZE);
      fetchSize = Math.max(1, upStart - fetchOff);
    } else {
      fetchOff = upStart;
      fetchSize = Math.max(UP_PAGE_SIZE, Math.min(UP_MAX_WINDOW, cur.length || UP_PAGE_SIZE));
    }
    var r = await act('get_uploads', { query: upQuery, offset: fetchOff, page_size: fetchSize });
    if (seq !== upLoadSeq) return;
    loading = false;
    if (!r.ok) {
      if (kind === 'down') upHasMore = false;
      syncUpTopSentinel(false);
      syncUpSentinel(false);
      if (kind === 'reset') {
        box.className = '';
        box.innerHTML = '<div class="empty"><h3>Could not load published torrents</h3><p>' + esc(r.error || 'Check that the Kyoko engine is running.') + '</p></div>';
      }
      return;
    }
    upTotal = r.total != null ? Number(r.total) : 0;
    el('count').textContent = String(upTotal);
    if (r.torrents_dir && el('storage')) el('storage').textContent = r.torrents_dir;
    var batch = r.items || [];
    var serverOff = r.offset != null ? Number(r.offset) : fetchOff;
    if (kind === 'reset' || kind === 'refresh') {
      upStart = serverOff;
      window.__ups = batch;
      upHasMore = r.has_more != null ? !!r.has_more : (upStart + batch.length) < upTotal;
      var idsR = new Set(window.__ups.map(function (u) { return u.id; }));
      upSel.forEach(function (id) { if (!idsR.has(id)) upSel.delete(id); });
      renderUploads();
    } else if (kind === 'down') {
      var curIds = new Set(cur.map(function (u) { return u.id; }));
      var freshDown = batch.filter(function (u) { return u && u.id && !curIds.has(u.id); });
      var combinedDown = cur.concat(freshDown);
      var dropTop = combinedDown.length > UP_MAX_WINDOW ? (combinedDown.length - UP_MAX_WINDOW) : 0;
      var prevTopId = null, prevTopY = 0;
      if (dropTop > 0) {
        var keepFirst = combinedDown[dropTop];
        prevTopId = keepFirst && keepFirst.id;
        var elKeep = upAnchorById(prevTopId);
        if (elKeep) prevTopY = elKeep.getBoundingClientRect().top;
        combinedDown = combinedDown.slice(dropTop);
        upStart += dropTop;
      }
      window.__ups = combinedDown;
      upHasMore = r.has_more != null ? !!r.has_more : (upStart + combinedDown.length) < upTotal;
      var idsD = new Set(window.__ups.map(function (u) { return u.id; }));
      upSel.forEach(function (id) { if (!idsD.has(id)) upSel.delete(id); });
      renderUploads();
      if (dropTop > 0 && prevTopId) {
        var elAfter = upAnchorById(prevTopId);
        if (elAfter) {
          var dy = elAfter.getBoundingClientRect().top - prevTopY;
          var sh = upScrollerEl();
          if (sh) sh.scrollTop += dy; else window.scrollBy(0, dy);
        }
      }
    } else if (kind === 'up') {
      var curFirst = cur[0];
      var anchorId = curFirst && curFirst.id;
      var oldEl = upAnchorById(anchorId);
      var oldY = oldEl ? oldEl.getBoundingClientRect().top : 0;
      var curIdsU = new Set(cur.map(function (u) { return u.id; }));
      var freshUp = batch.filter(function (u) { return u && u.id && !curIdsU.has(u.id); });
      if (freshUp.length) {
        upStart = Math.max(0, upStart - freshUp.length);
        var combinedUp = freshUp.concat(cur);
        if (combinedUp.length > UP_MAX_WINDOW) {
          combinedUp = combinedUp.slice(0, UP_MAX_WINDOW);
          upHasMore = true;
        }
        window.__ups = combinedUp;
        var idsU = new Set(window.__ups.map(function (u) { return u.id; }));
        upSel.forEach(function (id) { if (!idsU.has(id)) upSel.delete(id); });
        renderUploads();
        if (anchorId && oldEl) {
          var newEl = upAnchorById(anchorId);
          if (newEl) {
            var dyUp = newEl.getBoundingClientRect().top - oldY;
            var shUp = upScrollerEl();
            if (shUp) shUp.scrollTop += dyUp; else window.scrollBy(0, dyUp);
          }
        }
      } else {
        upStart = 0;
      }
    }
    syncUpToolbar();
    syncUpTopSentinel(false);
    syncUpSentinel(false);
    syncUpTopBtn();
    if (upHasMore && typeof checkUpSentinels === 'function') {
      requestAnimationFrame(checkUpSentinels);
    }
  }

  var upSentinelEl = el('upSentinel');
  var upTopSentinelEl = el('upTopSentinel');
  function checkUpSentinels() {
    syncUpTopBtn();
    if (loading) return;
    var sheet = upScrollerEl();
    var viewTop = sheet ? sheet.getBoundingClientRect().top : 0;
    var viewBottom = sheet ? sheet.getBoundingClientRect().bottom : window.innerHeight;
    if (upHasMore && upSentinelEl && !upSentinelEl.classList.contains('hidden')) {
      if (upSentinelEl.getBoundingClientRect().top <= viewBottom + 280) { loadUploads('down'); return; }
    }
    if (upStart > 0 && upTopSentinelEl && !upTopSentinelEl.classList.contains('hidden')) {
      if (upTopSentinelEl.getBoundingClientRect().bottom >= viewTop - 220) { loadUploads('up'); }
    }
  }
  if (typeof IntersectionObserver !== 'undefined') {
    if (upSentinelEl) {
      var upIoDown = new IntersectionObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) {
          if (entries[i].isIntersecting && upHasMore && !loading) { loadUploads('down'); break; }
        }
      }, { rootMargin: '260px 0px' });
      upIoDown.observe(upSentinelEl);
    }
    if (upTopSentinelEl) {
      var upIoUp = new IntersectionObserver(function (entries) {
        for (var j = 0; j < entries.length; j++) {
          if (entries[j].isIntersecting && upStart > 0 && !loading) { loadUploads('up'); break; }
        }
      }, { rootMargin: '200px 0px' });
      upIoUp.observe(upTopSentinelEl);
    }
  }
  window.addEventListener('scroll', checkUpSentinels, { passive: true });
  var upSheetEl = el('mSheetScroll');
  if (upSheetEl) upSheetEl.addEventListener('scroll', checkUpSentinels, { passive: true });
  var upTopBtnEl = el('upTopBtn');
  if (upTopBtnEl) upTopBtnEl.addEventListener('click', scrollUpToTopSmooth);

  document.addEventListener('change', function (e) { var c = e.target.getAttribute && e.target.getAttribute('data-usel'); if (c) toggleUpSel(c); });
  document.addEventListener('click', function (e) {
    var row = e.target.closest('.job[data-uid]');
    if (row && !e.target.closest('button, a, input, .menu-pop, .job-actions')) {
      if (upSelecting) { toggleUpSel(row.dataset.uid); return; }
      if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) {
        var u = findUpload(row.dataset.uid);
        if (u) openUploadDetails(u);
      }
    }
  });
  el('upSelectMode').addEventListener('click', function () { setUpSelecting(!upSelecting); });
  el('upSelDone').addEventListener('click', function () { setUpSelecting(false); });
  el('upSelAll').addEventListener('click', function () { (window.__ups || []).forEach(function (u) { upSel.add(u.id); }); syncUpToolbar(); syncUpSelDom(); });
  el('upSelNone').addEventListener('click', function () { upSel.clear(); syncUpToolbar(); syncUpSelDom(); });
  if (el('mbSelClose')) el('mbSelClose').addEventListener('click', function () { setUpSelecting(false); });
  if (el('mbSelDel')) el('mbSelDel').addEventListener('click', function () { if (el('upBulkStop')) el('upBulkStop').click(); });
  if (el('mbSelToggleAll')) el('mbSelToggleAll').addEventListener('click', function () {
    var ups = window.__ups || [];
    if (ups.length > 0 && upSel.size >= ups.length) upSel.clear();
    else ups.forEach(function (u) { upSel.add(u.id); });
    syncUpToolbar(); syncUpSelDom();
  });
  el('upBulkStop').addEventListener('click', async function () {
    var ids = Array.from(upSel), n = ids.length;
    if (!n) return;
    var del = false;
    var ok = await dialog({
      title: 'Delete ' + n + ' torrent' + (n === 1 ? '' : 's') + '?', danger: true, confirm: 'Delete',
      text: 'They are removed from your published list.',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFiles"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Also delete local .torrent files</span></label>',
      onConfirm: function (card) { var cb = card.querySelector('#delFiles'); del = !!(cb && cb.checked); }
    });
    if (!ok) return;
    var r = await act('bulk_delete_uploads', { upload_ids: ids, delete_files: del });
    toast(r.ok ? 'Deleted ' + (r.removed != null ? r.removed : n) : (r.error || 'Could not remove'), r.ok ? 'success' : 'error');
    upSel.clear(); upSelecting = false; loadUploads('refresh');
  });
  window.__escStack.push(function () { if (upSelecting) { setUpSelecting(false); return true; } return false; });

  /* Focus inline Create a torrent card on shortcut or ?create=1 */
  function focusCreateTorrent() {
    var card = el('createTorrentCard');
    if (card && card.scrollIntoView) card.scrollIntoView({ behavior: 'smooth', block: 'start' });
    setTimeout(function () {
      var tgt = el('tname') || el('pickFileBtn');
      if (tgt && typeof safeFocus === 'function') safeFocus(tgt);
      else if (tgt && tgt.focus) tgt.focus();
    }, 60);
  }
  window.focusCreateTorrent = focusCreateTorrent;
  document.addEventListener('kyoko:shortcut', function (e) {
    if (e && e.detail && e.detail.action === 'create_torrent') { e.preventDefault(); focusCreateTorrent(); }
  });
  try {
    var usp = new URLSearchParams(location.search || '');
    if (usp.get('create') === '1') {
      focusCreateTorrent();
      if (history.replaceState) history.replaceState(null, '', location.pathname);
    }
  } catch (e) {}

  bindSearch(el('upSearch'), function (q) { upQuery = q; loadUploads('reset'); }, 220);
  loadUploads('reset');
})();
""".replace("__ILL_PUB__", json.dumps(illustration("library")))

def render_upload_page(manager, port, token, search_box_fn, pager_fn):
    from app.ui.pages.upload import render_upload_body
    from app.ui.scripts.details import DETAILS_MODAL_JS
    s = dict(manager.settings)
    tr_list = manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8]
    body = render_upload_body("\n".join(tr_list), search_box_fn, pager_fn)
    return page_shell("Upload", "upload", body, DETAILS_MODAL_JS + "\n" + UPLOAD_JS, settings=s, token=token)
