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
    if (udq) { var uq = findUpload(udq.dataset.upDetQr); if (uq) { var dm = document.querySelector('.modal-scrim.open .modal-close'); if (dm) dm.click(); setTimeout(function () { openQrModal(uq.name, uq.magnet, uq.info_hash || extractInfoHash(uq.magnet || '')); }, 180); } return; }
    var udd = e.target.closest('[data-up-det-dl]');
    if (udd) { var udl = findUpload(udd.dataset.upDetDl); if (udl && udl.download_url) dl(udl.download_url); return; }
    var uds = e.target.closest('[data-up-det-seed]');
    if (uds) {
      var us = findUpload(uds.dataset.upDetSeed);
      if (us) {
        var r = await act('toggle_upload_seed', { upload_id: us.id, enable: !us.seeding, hours: 6 });
        toast(r.ok ? (r.seeding ? 'Seeding for 6 hours' : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error');
        var dm2 = document.querySelector('.modal-scrim.open .modal-close'); if (dm2) dm2.click();
        if (r.ok) loadUploads(upPage);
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
        { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename publication', label: 'Name', value: u.name, maxlength: 180 }); if (n && n.trim()) { var r = await act('rename_upload', { upload_id: u.id, name: n.trim() }); toast(r.ok ? 'Renamed' : (r.error || 'Rename failed'), r.ok ? 'success' : 'error'); if (r.ok) loadUploads(upPage); } } },
        { label: 'Select', icon: 'list-checks', onClick: function () { upSelecting = true; upSel.add(u.id); syncUpToolbar(); renderUploads(); } },
        { label: u.seeding ? 'Stop seeding' : 'Seed (6h)', icon: 'sprout', onClick: async function () { var r = await act('toggle_upload_seed', { upload_id: u.id, enable: !u.seeding, hours: 6 }); toast(r.ok ? (r.seeding ? 'Seeding for 6 hours' : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error'); if (r.ok) loadUploads(upPage); } },
        { sep: true }, { label: 'Delete', icon: 'trash-2', danger: true, onClick: function () { stopSeeding(u); } }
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
        auto_seed: false
      });
    } catch (err) {
      r = { ok: false, error: (err && err.message) || 'Upload interrupted' };
    } finally {
      submitting = false;
      btn.disabled = false;
      btn.innerHTML = I('sprout', 16) + '<span>Create</span>';
    }
    if (!r.ok) { toast(r.error || 'Could not create torrent', 'error'); return; }
    var pubName = (r.upload && r.upload.name) || el('tname').value.trim() || 'Torrent';
    notifyEvent('Torrent published', pubName + (r.seeding_queued ? ' is now seeding.' : ' is ready.'), 'upload');
    picked = [];
    renderPicked();
    if (window.KYOKO_MOBILE && KYOKO_MOBILE.closeCreate) KYOKO_MOBILE.closeCreate();
    toast(pubName + ' created (seeding off)', 'success');
    loadUploads(1);
  });

  async function stopSeeding(u) {
    var ok = await dialog({
      title: 'Delete?',
      text: u.name,
      danger: true,
      confirm: 'Delete',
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
          '<button class="icon-btn sm" type="button" data-udet="' + esc(u.id) + '" data-tip="Transfer details" aria-label="Transfer details">' + I('info', 16) + '</button>' +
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
  el('upBulkCopy').addEventListener('click', function () {
    var lines = upSelected().map(function (u) { return u.magnet; }).filter(Boolean);
    if (!lines.length) { toast('No magnet links on the selected torrents', 'error'); return; }
    copyText(lines.join('\n')).then(function (ok) { toast(ok ? 'Copied ' + lines.length + ' link' + (lines.length === 1 ? '' : 's') : 'Copy failed', ok ? 'success' : 'error'); });
  });
  el('upBulkStop').addEventListener('click', async function () {
    var ids = Array.from(upSel), n = ids.length;
    if (!n) return;
    var ok = await dialog({
      title: 'Delete ' + n + ' torrent' + (n === 1 ? '' : 's') + '?', danger: true, confirm: 'Delete',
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
    from kyoko.page_upload_html import render_upload_body
    from kyoko.ui_details_modal_js import DETAILS_MODAL_JS
    s = dict(manager.settings)
    tr_list = manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8]
    body = render_upload_body("\n".join(tr_list), search_box_fn, pager_fn)
    return page_shell("Upload", "upload", body, DETAILS_MODAL_JS + "\n" + UPLOAD_JS, settings=s, token=token)
