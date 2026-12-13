# kyoko/page_upload.py — Create & publish torrent page with 4 even KPI cards,
# redesigned upload-logo SVG (zero Drive icons), folder upload, tracker presets,
# total-batch 24 MB meter, and Copy Infohash / Magnet / QR result card.

import html as html_lib

from kyoko.config import CONFIG
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

UPLOAD_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); };
  var picked = [], upPage = 1, upQuery = '', selected = new Set(), loading = false;
  var MAX = 24 * 1024 * 1024;
  var PRESET_PUBLIC = [
    'udp://tracker.opentrackr.org:1337/announce',
    'udp://open.stealth.si:80/announce',
    'udp://tracker.torrent.eu.org:451/announce',
    'udp://exodus.desync.com:6969/announce',
    'https://tracker.tamersunion.org:443/announce'
  ].join('\n');
  var PRESET_WSS = [
    'wss://tracker.openwebtorrent.com',
    'wss://tracker.btorrent.xyz',
    'wss://tracker.webtorrent.dev'
  ].join('\n');

  function dl(url) {
    var a = document.createElement('a');
    a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(window.KYOKO.token);
    a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }
  function updateTrackerStat() {
    var lines = (el('trackers').value || '').split(/\n+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (el('statTrackers')) el('statTrackers').textContent = String(lines.length);
  }
  function totalPickedBytes() {
    return picked.reduce(function (acc, f) { return acc + Number(f.size || 0); }, 0);
  }
  function renderPicked() {
    var box = el('picked'), tot = totalPickedBytes();
    if (el('statBatch')) el('statBatch').textContent = fmtBytes(tot) + ' / 24 MB';
    box.innerHTML = picked.map(function (f, i) {
      return '<div class="up-file">' + I('file', 16) + '<span class="nm">' + esc(f.webkitRelativePath || f.name) + '</span><span class="sz">' + fmtBytes(f.size) + '</span><button type="button" class="icon-btn sm" data-rm-pick="' + i + '" aria-label="Remove file">' + I('x', 14) + '</button></div>';
    }).join('');
    box.classList.toggle('hidden', !picked.length);
  }
  function addFiles(list) {
    var curTotal = totalPickedBytes();
    Array.prototype.forEach.call(list || [], function (f) {
      if (curTotal + f.size > MAX) { toast('Batch exceeds 24 MB — use a local path for larger files', 'error'); return; }
      if (!picked.some(function (p) { return p.name === f.name && p.size === f.size; })) {
        picked.push(f);
        curTotal += f.size;
      }
    });
    renderPicked();
  }
  var dz = el('drop');
  dz.addEventListener('click', function () { el('fileIn').click(); });
  dz.addEventListener('keydown', function (e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); el('fileIn').click(); } });
  ['dragenter', 'dragover'].forEach(function (n) { dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.add('dragover'); }); });
  ['dragleave', 'drop'].forEach(function (n) { dz.addEventListener(n, function (e) { e.preventDefault(); dz.classList.remove('dragover'); }); });
  dz.addEventListener('drop', function (e) { addFiles(e.dataTransfer.files); });
  el('fileIn').addEventListener('change', function (e) { addFiles(e.target.files); e.target.value = ''; });
  if (el('pickFolderBtn')) el('pickFolderBtn').addEventListener('click', function () { el('folderIn').click(); });
  if (el('folderIn')) el('folderIn').addEventListener('change', function (e) { addFiles(e.target.files); e.target.value = ''; });
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-rm-pick]');
    if (b) { picked.splice(Number(b.dataset.rmPick), 1); renderPicked(); }
    var pr = e.target.closest('[data-tr-preset]');
    if (pr) {
      var mode = pr.dataset.trPreset;
      if (mode === 'public') el('trackers').value = PRESET_PUBLIC;
      else if (mode === 'wss') el('trackers').value = PRESET_WSS;
      else if (mode === 'both') el('trackers').value = PRESET_PUBLIC + '\n' + PRESET_WSS;
      else el('trackers').value = '';
      updateTrackerStat();
    }
  });
  el('trackers').addEventListener('input', updateTrackerStat);
  if (el('resetForm')) el('resetForm').addEventListener('click', function () {
    picked = []; renderPicked();
    ['path', 'tname', 'webseeds', 'comment'].forEach(function (id) { if (el(id)) el(id).value = ''; });
    el('priv').checked = false; el('seed').checked = true;
    toast('Form cleared', 'info');
  });
  el('browse').addEventListener('click', async function () {
    var p = await pickPath({ title: 'Select file or folder', files: true, start: el('path').value.trim() });
    if (p) el('path').value = p;
  });

  function readB64(f) { return new Promise(function (res) { var r = new FileReader(); r.onload = function () { res(String(r.result || '').split(',')[1] || ''); }; r.readAsDataURL(f); }); }
  el('create').addEventListener('click', async function () {
    var path = el('path').value.trim();
    if (!path && !picked.length) { toast('Choose files, or enter a local file or folder path', 'error'); return; }
    var btn = el('create'); btn.disabled = true; btn.querySelector('span').textContent = 'Creating…';
    var files = []; for (var i = 0; i < picked.length; i++) files.push({ name: picked[i].name, content_b64: await readB64(picked[i]) });
    var r = await act('create_torrent', {
      path: path, files: files.length ? files : null, name: el('tname').value.trim(),
      piece_length: Number(el('piece').value || 0), trackers: el('trackers').value,
      comment: el('comment').value.trim(), private: el('priv').checked,
      web_seeds: el('webseeds').value, auto_seed: el('seed').checked
    });
    btn.disabled = false; btn.querySelector('span').textContent = 'Create torrent';
    if (!r.ok) { toast(r.error || 'Could not create the torrent', 'error'); return; }
    toast('Torrent created' + (r.seeding_queued ? ' and queued for seeding' : ''), 'success');
    picked = []; renderPicked();
    el('result').classList.remove('hidden');
    el('resultBody').innerHTML =
      '<div class="insp-row"><span>Name</span><span>' + esc(r.name) + '</span></div>' +
      '<div class="insp-row"><span>Size</span><span class="mono">' + esc(r.total_size_h || fmtBytes(r.total_size)) + ' · ' + (r.file_count || 1) + ' file(s) · ' + (r.piece_count || 0) + ' pieces</span></div>' +
      '<div class="field"><label>Info hash (BTIH)</label><div class="hash" id="resHash">' + esc(r.info_hash) + '</div></div>' +
      '<div class="field"><label>Magnet link</label><div class="hash" id="resMag">' + esc(r.magnet) + '</div></div>' +
      '<div class="cluster">' +
        '<button class="btn sm primary" type="button" data-copy-target="resMag">' + I('magnet', 14) + '<span>Copy magnet</span></button>' +
        '<button class="btn sm" type="button" data-copy-target="resHash">' + I('hash', 14) + '<span>Copy hash</span></button>' +
        '<button class="btn sm" id="resQr" type="button">' + I('qr-code', 14) + '<span>QR</span></button>' +
        '<button class="btn sm" id="resDl" type="button">' + I('download', 14) + '<span>.torrent</span></button>' +
      '</div>';
    el('resDl').addEventListener('click', function () { dl(r.download_url); });
    el('resQr').addEventListener('click', function () { openQrModal(r.name, r.magnet, r.info_hash); });
    loadUploads(1);
  });

  async function loadUploads(p) {
    if (loading) return; loading = true; upPage = Math.max(1, p || 1);
    var r = await act('get_uploads', { query: upQuery, page: upPage, page_size: 8 }); loading = false;
    var box = el('list'), pager = el('upPager');
    if (!r.ok) { box.innerHTML = '<div class="empty">' + esc(r.error || 'Could not load published torrents') + '</div>'; return; }
    el('count').textContent = (r.total || 0) + ' published'; el('statCount').textContent = r.total || 0;
    var items = r.items || [];
    el('bulkDel').classList.toggle('hidden', selected.size === 0);
    el('bulkDel').querySelector('span').textContent = 'Delete ' + selected.size;
    if (!items.length) {
      box.innerHTML = '<div class="empty"><span class="tile lg">' + I('bittorrent', 24) + '</span><h3>' + (upQuery ? 'No matches' : 'No published torrents') + '</h3></div>';
      pager.classList.add('hidden'); return;
    }
    box.innerHTML = items.map(function (u) {
      var h = u.info_hash || extractInfoHash(u.magnet || '');
      return '<div class="list-item"><div class="list-main"><input type="checkbox" data-usel="' + esc(u.id) + '"' + (selected.has(u.id) ? ' checked' : '') + ' aria-label="Select"><span class="logo-tile">' + I('bittorrent', 18) + '</span><div style="min-width:0"><div class="list-name">' + esc(u.name) + '</div><div class="list-meta">' + esc(u.size_h || fmtBytes(u.size)) + ' · ' + fmtDate(u.created_at) + (u.private ? ' · private' : '') + (h ? ' · <span class="mono">' + esc(h.slice(0, 10)) + '…</span>' : '') + '</div></div></div>' +
        '<div class="cluster" style="gap:5px;flex-shrink:0">' +
        (u.magnet ? '<button class="icon-btn sm hide-sm" type="button" data-copy="' + esc(u.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('magnet', 15) + '</button>' : '') +
        '<button class="icon-btn sm" type="button" data-ukebab="' + esc(u.id) + '" aria-label="More actions">' + I('ellipsis-vertical', 17) + '</button></div></div>';
    }).join('');
    window.__ups = items;
    if ((r.total_pages || 1) > 1) {
      pager.classList.remove('hidden');
      el('upInfo').textContent = 'Page ' + upPage + ' of ' + r.total_pages;
      el('upPrev').disabled = upPage <= 1; el('upNext').disabled = upPage >= r.total_pages;
    } else pager.classList.add('hidden');
    if (r.torrents_dir) el('storage').textContent = r.torrents_dir;
  }
  document.addEventListener('change', function (e) {
    var id = e.target.getAttribute && e.target.getAttribute('data-usel'); if (!id) return;
    if (e.target.checked) selected.add(id); else selected.delete(id);
    el('bulkDel').classList.toggle('hidden', selected.size === 0);
    el('bulkDel').querySelector('span').textContent = 'Delete ' + selected.size;
  });
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-ukebab]'); if (!b) return;
    var u = (window.__ups || []).filter(function (x) { return x.id === b.dataset.ukebab; })[0]; if (!u) return;
    var h = u.info_hash || extractInfoHash(u.magnet || '');
    KMenu.open(b, [
      { label: 'Copy Infohash', icon: 'hash', hidden: !h, onClick: function () { copyText(h).then(function (ok) { toast(ok ? 'Infohash copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Copy Magnet URL', icon: 'magnet', hidden: !u.magnet, onClick: function () { copyText(u.magnet).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Share QR', icon: 'qr-code', hidden: !u.magnet && !h, onClick: function () { openQrModal(u.name, u.magnet, h); } },
      { label: 'Download .torrent', icon: 'download', hidden: !u.download_url, onClick: function () { dl(u.download_url); } },
      { label: 'Seed again', icon: 'upload', onClick: async function () { var r = await api('add', { text: u.magnet, category: 'Uploads' }); toast(r.ok ? 'Added to the queue' : (r.error || 'Could not add'), r.ok ? 'success' : 'error'); } },
      { sep: true },
      { label: 'Delete', icon: 'trash-2', danger: true, onClick: async function () {
        var ok = await dialog({ title: 'Delete torrent?', text: u.name, danger: true, confirm: 'Delete', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile" checked><i></i></span><span>Also delete .torrent file</span></label>' });
        if (!ok) return;
        var r = await act('delete_upload', { upload_id: u.id, delete_file: !!document.getElementById('delFile').checked });
        toast(r.ok ? 'Deleted' : (r.error || 'Delete failed'), r.ok ? 'success' : 'error');
        selected.delete(u.id); loadUploads(upPage);
      } }
    ]);
  });
  el('bulkDel').addEventListener('click', async function () {
    var ok = await dialog({ title: 'Delete ' + selected.size + ' torrent(s)?', danger: true, confirm: 'Delete', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile2" checked><i></i></span><span>Also delete .torrent files</span></label>' });
    if (!ok) return;
    var r = await act('bulk_delete_uploads', { upload_ids: Array.from(selected), delete_files: !!document.getElementById('delFile2').checked });
    toast('Deleted ' + (r.removed || 0), 'success'); selected.clear(); loadUploads(1);
  });
  bindSearch(el('upSearch'), function (q) { upQuery = q; loadUploads(1); }, 220);
  el('upPrev').addEventListener('click', function () { loadUploads(upPage - 1); });
  el('upNext').addEventListener('click', function () { loadUploads(upPage + 1); });
  updateTrackerStat(); loadUploads(1);
})();
"""


def render_upload_page(manager, port, token, search_box_fn, pager_fn):
    s = dict(manager.settings)
    tr_list = manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8]
    trackers = "\n".join(tr_list)
    body = f"""
<div class="page wide">
  <div class="upload-stats" aria-label="Upload overview">
    <div class="stat"><div class="stat-label"><span>Published torrents</span>{icon("bittorrent", 15)}</div><div class="stat-value" id="statCount">0</div><div class="stat-sub">Saved locally</div></div>
    <div class="stat"><div class="stat-label"><span>Browser batch limit</span>{icon("upload", 15)}</div><div class="stat-value sm" id="statBatch">0 B / 24 MB</div><div class="stat-sub">Use local path for larger files</div></div>
    <div class="stat"><div class="stat-label"><span>Active trackers</span>{icon("globe", 15)}</div><div class="stat-value" id="statTrackers">{len(tr_list)}</div><div class="stat-sub">Announce URLs configured</div></div>
    <div class="stat"><div class="stat-label"><span>Torrents folder</span>{icon("folder-page", 15)}</div><div class="stat-value sm mono" id="storage" style="font-size:12.5px">~/.kyoko/created</div><div class="stat-sub">Output directory</div></div>
  </div>
  <div class="up-grid">
    <div class="panel">
      <div class="panel-head">
        <h2 class="panel-title">{icon("bittorrent", 19)}<span>Create torrent</span></h2>
        <button class="btn sm ghost" id="resetForm" type="button">{icon("rotate-ccw", 14)}<span>Reset</span></button>
      </div>
      <div class="stack">
        <div class="dropzone" id="drop" tabindex="0" role="button" aria-label="Choose files to package">
          <span class="tile lg">{icon("upload-logo", 28)}</span>
          <div class="row-title" style="color:var(--fg)">Drag files here, or click to choose</div>
          <div class="row-desc">Package local files into a clean .torrent and magnet URI</div>
          <input type="file" id="fileIn" multiple class="hidden">
          <input type="file" id="folderIn" webkitdirectory directory multiple class="hidden">
        </div>
        <div class="cluster">
          <button class="btn sm" id="pickFolderBtn" type="button">{icon("folder-open", 14)}<span>Choose folder</span></button>
          <span class="text-muted" style="font-size:12px">Or enter any local path below for files over 24 MB</span>
        </div>
        <div id="picked" class="stack hidden" style="gap:8px"></div>
        <div class="field"><label for="path">Or select a file or folder on this device</label>
          <div class="cluster" style="flex-wrap:nowrap"><input id="path" class="input mono" placeholder="/path/to/file-or-folder" autocomplete="off"><button class="btn" id="browse" type="button">{icon("folder-page", 16)}<span>Browse</span></button></div></div>
        <div class="field"><label for="tname">Torrent name</label><input id="tname" class="input" placeholder="Defaults to the file or folder name"></div>
        <div class="field"><label for="piece">Piece size</label><select id="piece" class="block"><option value="0">Automatic (recommended)</option><option value="262144">256 KB</option><option value="524288">512 KB</option><option value="1048576">1 MB</option><option value="4194304">4 MB</option></select></div>
        <div class="field">
          <div class="cluster" style="justify-content:space-between"><label for="trackers">Trackers, one per line</label>
            <div class="chips">
              <button type="button" class="chip" data-tr-preset="public">Public</button>
              <button type="button" class="chip" data-tr-preset="wss">WebRTC WSS</button>
              <button type="button" class="chip" data-tr-preset="both">Hybrid</button>
              <button type="button" class="chip" data-tr-preset="clear">Clear</button>
            </div>
          </div>
          <textarea id="trackers" class="input" rows="4">{html_lib.escape(trackers)}</textarea>
        </div>
        <div class="field"><label for="webseeds">Web seeds, one per line (optional)</label><textarea id="webseeds" class="input" rows="2" placeholder="https://example.com/files/"></textarea></div>
        <div class="field"><label for="comment">Comment (optional)</label><input id="comment" class="input" placeholder="Licence, checksums or notes"></div>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="priv"><i></i></span><span>Private torrent (no DHT or PEX)</span></label>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="seed" checked><i></i></span><span>Start seeding right away</span></label>
        <button class="btn primary block" id="create" type="button">{icon("bittorrent", 16)}<span>Create torrent</span></button>
      </div>
    </div>
    <div class="up-col stack" style="gap:16px">
      <div class="panel hidden" id="result"><div class="panel-head"><h2 class="panel-title">{icon("circle-check", 19)}<span>Torrent ready</span></h2></div><div id="resultBody" class="stack" style="gap:12px"></div></div>
      <div class="panel flush">
        <div class="panel-head"><div class="cluster"><h2 class="panel-title">Published torrents</h2><span class="badge" id="count">0 published</span></div><button class="btn sm danger hidden" id="bulkDel" type="button">{icon("trash-2", 14)}<span>Delete</span></button></div>
        <div style="padding:12px 18px;border-bottom:1px solid var(--border-subtle)">{search_box_fn("upSearch", "upQ", "Search published torrents", "block")}</div>
        <div id="list" class="list"><div class="sr-skel" style="padding:16px"><div class="sr-skel-card"><div class="sr-skel-bar" style="width:60%"></div><div class="sr-skel-bar" style="width:35%;height:10px"></div></div></div></div>
        {pager_fn("upPager", "upPrev", "upNext", "upInfo")}
      </div>
    </div>
  </div>
</div>"""
    return page_shell("Upload", "upload", body, UPLOAD_JS, settings=s, token=token)
