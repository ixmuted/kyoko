# kyoko/page_upload.py — Upload (/upload): stacked layout with a "Create a torrent" card (drop zone, source path,
# advanced options) above the Published list, which supports search, multi-select and bulk stop-seeding.

import html as html_lib
import json

from kyoko.config import CONFIG
from kyoko.ui_icons import icon, illustration
from kyoko.ui_tokens import page_shell

UPLOAD_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); };
  var picked = [], upPage = 1, upQuery = '', loading = false, upSel = new Set(), upSelecting = false;
  var ILL_PUB = __ILL_PUB__;
  var MAX = 2 * 1024 * 1024 * 1024, MAX_FILES = 200, submitting = false;
  var PRESET_PUBLIC = [
    'udp://tracker.opentrackr.org:1337/announce', 'udp://open.stealth.si:80/announce', 'udp://tracker.torrent.eu.org:451/announce',
    'udp://open.demonii.com:1337/announce', 'udp://open.tracker.cl:1337/announce', 'udp://exodus.desync.com:6969/announce',
    'udp://tracker.qu.ax:6969/announce', 'udp://tracker.dler.org:6969/announce', 'udp://explodie.org:6969/announce',
    'http://tracker2.dler.org:80/announce', 'https://tracker.aburaya.live:443/announce', 'https://tracker.tamersunion.org:443/announce'
  ].join('\n');
  var PRESET_WSS = [
    'wss://tracker.openwebtorrent.com',
    'wss://tracker.btorrent.xyz',
    'wss://tracker.webtorrent.dev'
  ].join('\n');

  function dl(url) {
    var a = document.createElement('a'); a.href = url; a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }

  function totalPickedBytes() {
    return picked.reduce(function (acc, f) { return acc + Number(f.size || 0); }, 0);
  }

  function renderPicked() {
    var box = el('picked'), tot = totalPickedBytes(), bm = el('batchMeta'), tn = el('tname');
    if (bm) {
      bm.hidden = !picked.length;
      bm.textContent = picked.length ? ('· ' + picked.length + (picked.length === 1 ? ' file (' : ' files (') + fmtBytes(tot) + ' / 2 GB)') : '';
    }
    box.innerHTML = picked.map(function (f, i) {
      var raw = f.webkitRelativePath || f.name || '';
      var nmCell = i === 0
        ? '<input type="text" class="up-inline-name" id="upInlineName" maxlength="120" value="' + esc((tn && tn.value.trim()) || raw) + '" placeholder="Torrent name" aria-label="Torrent name">'
        : '<span class="nm">' + esc(raw) + '</span>';
      return '<div class="up-chosen">' + I('file', 16) + nmCell +
        '<span class="up-chosen-size text-muted mono">' + fmtBytes(f.size) + '</span>' +
        '<button type="button" class="icon-btn sm" data-rm-pick="' + i + '" aria-label="Remove file">' + I('x', 14) + '</button></div>';
    }).join('');
    var inl = el('upInlineName');
    if (inl && tn) inl.addEventListener('input', function () { tn.value = inl.value; });
    box.classList.toggle('hidden', !picked.length);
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
      if (!picked.some(function (p) { return p.name === f.name && p.size === f.size; })) {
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
      if (next && window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) {
        if (KYOKO_UI.createSheetSnap && KYOKO_UI.createSheetSnap.getMode() !== 'full') {
          KYOKO_UI.createSheetSnap.snapTo('full', true);
        }
        setTimeout(function () {
          var sheetBody = document.querySelector('#createTorrentSheet .ky-sheet-body');
          if (sheetBody) sheetBody.scrollTo({ top: Math.max(0, advBtn.offsetTop - 12), behavior: 'smooth' });
        }, 120);
      }
    });
  }
  if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) {
    if (el('create')) el('create').innerHTML = I('sprout', 16) + '<span>Create</span>'; if (el('trackers')) el('trackers').value = '';
    if (el('tname')) el('tname').placeholder = '';
    if (el('comment')) el('comment').placeholder = '';
  }

  document.addEventListener('click', function (e) {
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
    var ukBtn = e.target.closest('[data-uk]');
    if (ukBtn) {
      var u = (window.__ups || []).filter(function (x) { return x.id === ukBtn.dataset.uk; })[0];
      if (!u) return;
      var ih = u.info_hash || extractInfoHash(u.magnet || '');
      KMenu.open(ukBtn, [
        { label: 'Copy magnet', icon: 'torrent', hidden: !u.magnet, onClick: function () { copyText(u.magnet).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Copy infohash', icon: 'hash', hidden: !ih, onClick: function () { copyText(ih).then(function (ok) { toast(ok ? 'Infohash copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !u.magnet && !ih, onClick: function () { openQrModal(u.name, u.magnet, ih); } },
        { label: 'Download .torrent', icon: 'download', hidden: !u.download_url, onClick: function () { dl(u.download_url); } },
        { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename publication', label: 'Name', value: u.name, maxlength: 180 }); if (n && n.trim()) { var r = await act('rename_upload', { upload_id: u.id, name: n.trim() }); toast(r.ok ? 'Renamed' : (r.error || 'Rename failed'), r.ok ? 'success' : 'error'); if (r.ok) loadUploads(upPage); } } },
        { label: 'Select', icon: 'list-checks', onClick: function () { upSelecting = true; upSel.add(u.id); syncUpToolbar(); renderUploads(); } },
        { label: u.seeding ? 'Stop seeding' : 'Seed (6h)', icon: 'sprout', onClick: async function () { var r = await act('toggle_upload_seed', { upload_id: u.id, enable: !u.seeding, hours: 6 }); toast(r.ok ? (r.seeding ? 'Seeding for 6 hours' : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error'); if (r.ok) loadUploads(upPage); } },
        { sep: true }, { label: (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) ? 'Delete' : 'Stop seeding & remove', icon: 'trash-2', danger: true, onClick: function () { stopSeeding(u); } }
      ]);
      return;
    }
  });

  el('browse').addEventListener('click', async function () {
    var p = await pickPath({ title: 'Select source file or folder', files: true, start: el('path').value.trim() });
    if (p) el('path').value = p;
  });

  function newBatchId() {
    return 'b_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 10);
  }

  async function uploadStreamedFile(batchId, f) {
    var resp = await fetch('/api/upload_file', {
      method: 'POST',
      credentials: 'same-origin',
      headers: {
        'Content-Type': 'application/octet-stream',
        'X-Kyoko-Token': (window.KYOKO && window.KYOKO.token) || '',
        'X-Kyoko-Batch': batchId,
        'X-Kyoko-Filename': encodeURIComponent(f.name || 'file.bin')
      },
      body: f
    });
    var data = await resp.json().catch(function () { return { ok: false, error: 'Upload failed (' + resp.status + ')' }; });
    if (!resp.ok || !data.ok) throw new Error(data.error || ('Upload failed (' + resp.status + ')'));
    return data;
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
        name: el('tname').value.trim(),
        piece_length: Number(el('piece').value || 0),
        trackers: el('trackers').value,
        comment: el('comment').value.trim(),
        private: el('priv').checked,
        auto_seed: !(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone())
      });
    } catch (err) {
      r = { ok: false, error: (err && err.message) || 'Upload interrupted' };
    } finally {
      submitting = false;
      btn.disabled = false;
      btn.innerHTML = I('sprout', 16) + '<span>' + ((window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) ? 'Create' : 'Create &amp; seed') + '</span>';
    }
    if (!r.ok) { toast(r.error || 'Could not create torrent', 'error'); return; }
    var pubName = (r.upload && r.upload.name) || el('tname').value.trim() || 'Torrent';
    notifyEvent('Torrent published', pubName + (r.seeding_queued ? ' is now seeding.' : ' is ready.'), 'upload');
    picked = [];
    renderPicked();
    if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) { el('result').classList.add('hidden'); if (window.KYOKO_MOBILE && KYOKO_MOBILE.closeCreate) KYOKO_MOBILE.closeCreate(); toast(pubName + ' created (seeding off)', 'success'); loadUploads(1); return; }
    el('result').classList.remove('hidden');
    el('resultBody').innerHTML =
      '<div class="insp-row"><span>Name</span><span>' + esc(r.name) + '</span></div>' +
      '<div class="insp-row"><span>Size</span><span class="mono">' + esc(r.total_size_h || fmtBytes(r.total_size)) + ' · ' + (r.file_count || 1) + ' file(s) · ' + (r.piece_count || 0) + ' pieces</span></div>' +
      '<div class="field"><label>Infohash</label><div class="hash" id="resHash">' + esc(r.info_hash) + '</div></div>' +
      '<div class="field"><label>Magnet URI</label><div class="hash" id="resMag">' + esc(r.magnet) + '</div></div>' +
      '<div class="up-res-grid">' +
        '<button class="btn primary" type="button" data-copy-target="resMag">' + I('torrent', 15) + '<span>Copy magnet</span></button>' +
        '<button class="btn" type="button" data-copy-target="resHash">' + I('hash', 15) + '<span>Copy hash</span></button>' +
        '<button class="btn" id="resQr" type="button">' + I('qr-code', 15) + '<span>Share QR</span></button>' +
        '<button class="btn" id="resDl" type="button">' + I('download', 15) + '<span>Download .torrent</span></button>' +
      '</div>';
    el('resDl').addEventListener('click', function () { dl(r.download_url); });
    el('resQr').addEventListener('click', function () { openQrModal(r.name, r.magnet, r.info_hash); });
    loadUploads(1);
  });

  async function stopSeeding(u) {
    var ok = await dialog({
      title: (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) ? 'Delete?' : 'Stop seeding & remove?',
      text: u.name,
      danger: true,
      confirm: (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) ? 'Delete' : 'Stop seeding',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Also delete local .torrent file</span></label>'
    });
    if (!ok) return;
    var delBox = document.getElementById('delFile');
    var r = await act('delete_upload', { upload_id: u.id, delete_file: !!(delBox && delBox.checked) });
    toast(r.ok ? 'Removed from published torrents' : (r.error || 'Could not remove'), r.ok ? 'success' : 'error');
    loadUploads(upPage);
  }

  function upSelected() { return (window.__ups || []).filter(function (u) { return upSel.has(u.id); }); }
  function syncUpToolbar() {
    el('upToolbar').classList.toggle('is-select', upSelecting);
    el('upSelN').textContent = upSel.size + ' selected';
    ['upBulkCopy', 'upBulkStop'].forEach(function (id) { el(id).disabled = upSel.size === 0; });
    el('upSelectMode').classList.toggle('hidden', !(window.__ups || []).length && !upSelecting);
  }
  function setUpSelecting(on) { upSelecting = !!on; if (!on) upSel.clear(); syncUpToolbar(); renderUploads(); }
  window.__kyEnterSelect = function (id) { upSelecting = true; if (id) upSel.add(id); syncUpToolbar(); renderUploads(); };
  window.__kyExitSelect = function () { if (upSelecting) setUpSelecting(false); };
  function toggleUpSel(id) { if (upSel.has(id)) upSel.delete(id); else upSel.add(id); syncUpToolbar(); renderUploads(); }

  function renderUploads() {
    var box = el('list'), items = window.__ups || [];
    document.body.classList.toggle('up-is-empty', !items.length && !upQuery); document.body.classList.toggle('up-has-items', !!(items.length || upQuery));
    if (!items.length) {
      box.className = '';
      var isMob = !!(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone());
      box.innerHTML = isMob && !upQuery
        ? '<div class="empty"><div class="empty-ico-circle">' + I('upload', 24) + '</div><h3>Nothing published yet</h3><p>Package files into a torrent and start seeding in one step.</p><div class="empty-cta-row"><button type="button" class="btn primary" data-open-create>' + I('plus', 16) + '<span>Create torrent</span></button></div></div>'
        : '<div class="empty">' + ILL_PUB + '<h3>' + (upQuery ? 'No matching torrents' : 'Nothing published yet') + '</h3><p>' + (upQuery ? 'Try a different search term.' : 'Torrents you create above will be listed here while they seed.') + '</p></div>';
      return;
    }
    box.className = 'list-card' + (upSelecting ? ' selecting' : '');
    box.innerHTML = items.map(function (u) {
      var h = u.info_hash || extractInfoHash(u.magnet || '');
      var meta = '<span class="m"><b>' + esc(u.size_h || fmtBytes(u.size)) + '</b></span><span class="m">' + esc(fmtDate(u.created_at)) + '</span>' +
        (h ? '<span class="m mono">' + esc(h.slice(0, 6)) + '\u2026' + esc(h.slice(-4)) + '</span>' : '');
      return '<div class="job st-ok' + (upSel.has(u.id) ? ' selected' : '') + '" data-uid="' + esc(u.id) + '">' +
        '<span class="job-check"><input type="checkbox" data-usel="' + esc(u.id) + '"' + (upSel.has(u.id) ? ' checked' : '') + ' aria-label="Select torrent"></span>' +
        '<span class="job-ico">' + I(u.private ? 'lock' : 'package', 18) + '</span>' +
        '<div class="job-info"><div class="job-line"><span class="job-name" title="' + esc(u.name) + '">' + esc(u.name) + '</span>' +
          '<span class="pill ok">Seeding</span>' + (u.private ? '<span class="badge">Private</span>' : '') + '</div><div class="job-meta">' + meta + '</div></div>' +
        '<div class="job-actions">' +
          (u.magnet ? '<button class="icon-btn sm" type="button" data-copy="' + esc(u.magnet) + '" data-tip="Copy magnet" aria-label="Copy magnet">' + I('torrent', 16) + '</button>' : '') +
          '<button class="icon-btn sm" type="button" data-uk="' + esc(u.id) + '" data-tip="More actions" aria-label="More actions">' + I('ellipsis-vertical', 16) + '</button>' +
        '</div></div>';
    }).join('');
  }

  async function loadUploads(p) {
    if (loading) return;
    loading = true;
    upPage = Math.max(1, p || 1);
    var r = await act('get_uploads', { query: upQuery, page: upPage, page_size: 10 });
    loading = false;
    var box = el('list'), pager = el('upPager');
    if (!r.ok) {
      box.className = '';
      box.innerHTML = '<div class="empty"><h3>Could not load published torrents</h3><p>' + esc(r.error || 'Check that the Kyoko engine is running.') + '</p></div>';
      return;
    }
    el('count').textContent = String(r.total || 0);
    if (r.torrents_dir && el('storage')) el('storage').textContent = r.torrents_dir;
    window.__ups = r.items || [];
    var ids = new Set(window.__ups.map(function (u) { return u.id; }));
    upSel.forEach(function (id) { if (!ids.has(id)) upSel.delete(id); });
    renderUploads(); syncUpToolbar();
    if ((r.total_pages || 1) > 1) {
      pager.classList.remove('hidden');
      el('upInfo').textContent = 'Page ' + upPage + ' of ' + r.total_pages;
      el('upPrev').disabled = upPage <= 1;
      el('upNext').disabled = upPage >= r.total_pages;
    } else pager.classList.add('hidden');
  }

  document.addEventListener('change', function (e) { var c = e.target.getAttribute && e.target.getAttribute('data-usel'); if (c) toggleUpSel(c); });
  document.addEventListener('click', function (e) {
    var row = e.target.closest('.job[data-uid]');
    if (row && upSelecting && !e.target.closest('button, a, input')) toggleUpSel(row.dataset.uid);
  });
  el('upSelectMode').addEventListener('click', function () { setUpSelecting(!upSelecting); });
  el('upSelDone').addEventListener('click', function () { setUpSelecting(false); });
  el('upSelAll').addEventListener('click', function () { (window.__ups || []).forEach(function (u) { upSel.add(u.id); }); syncUpToolbar(); renderUploads(); });
  el('upSelNone').addEventListener('click', function () { upSel.clear(); syncUpToolbar(); renderUploads(); });
  el('upBulkCopy').addEventListener('click', function () {
    var lines = upSelected().map(function (u) { return u.magnet; }).filter(Boolean);
    if (!lines.length) { toast('No magnet links on the selected torrents', 'error'); return; }
    copyText(lines.join('\n')).then(function (ok) { toast(ok ? 'Copied ' + lines.length + ' link' + (lines.length === 1 ? '' : 's') : 'Copy failed', ok ? 'success' : 'error'); });
  });
  el('upBulkStop').addEventListener('click', async function () {
    var ids = Array.from(upSel), n = ids.length;
    if (!n) return;
    var ok = await dialog({
      title: ((window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) ? 'Delete ' : 'Stop seeding ') + n + ' torrent' + (n === 1 ? '' : 's') + '?', danger: true, confirm: (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) ? 'Delete' : 'Stop seeding',
      text: 'They are removed from your published list.',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFiles"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Also delete local .torrent files</span></label>'
    });
    if (!ok) return;
    var del = !!(document.getElementById('delFiles') || {}).checked;
    var r = await act('bulk_delete_uploads', { upload_ids: ids, delete_files: del });
    toast(r.ok ? 'Stopped seeding ' + (r.removed != null ? r.removed : n) : (r.error || 'Could not remove'), r.ok ? 'success' : 'error');
    upSel.clear(); upSelecting = false; loadUploads(upPage);
  });
  window.__escStack.push(function () { if (upSelecting) { setUpSelecting(false); return true; } return false; });

  bindSearch(el('upSearch'), function (q) { upQuery = q; loadUploads(1); }, 220);
  el('upPrev').addEventListener('click', function () { loadUploads(upPage - 1); });
  el('upNext').addEventListener('click', function () { loadUploads(upPage + 1); });
  loadUploads(1);
})();
""".replace("__ILL_PUB__", json.dumps(illustration("library")))


def render_upload_page(manager, port, token, search_box_fn, pager_fn):
    s = dict(manager.settings)
    tr_list = manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8]
    trackers = "\n".join(tr_list)
    body = f"""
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

    <div class="panel hidden" id="result">
      <div class="panel-head"><h2 class="panel-title">Torrent ready</h2></div>
      <div id="resultBody" class="stack" style="gap:12px"></div>
    </div>
    </div>
    <div class="ky-sheet-foot form-foot">
      <span class="form-hint">Saved to <span class="mono" id="storage">~/.kyoko/created</span></span>
      <button class="btn primary lg" id="create" type="button">{icon("sprout", 16)}<span>Create &amp; seed</span></button>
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
        <button class="btn sm danger" id="upBulkStop" type="button">{icon("trash-2", 14)}<span>Stop seeding</span></button>
        <button class="btn sm primary" id="upSelDone" type="button">Done</button>
      </div>
    </div>
    <div id="list"></div>
    {pager_fn("upPager", "upPrev", "upNext", "upInfo")}
  </section>
</div>"""
    return page_shell("Upload", "upload", body, UPLOAD_JS, settings=s, token=token)
