# kyoko/page_upload.py — Single-column centered Upload page with quiet inline stats,
# clean upward-arrow dropzone, collapsible Advanced options accordion, and flat Published list.

import html as html_lib

from kyoko.config import CONFIG
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

UPLOAD_DROP_SVG = (
    '<svg class="ico up-drop-ico" width="28" height="28" viewBox="0 0 24 24" fill="none" '
    'stroke="currentColor" stroke-width="1.35" stroke-linecap="round" stroke-linejoin="round" '
    'aria-hidden="true" focusable="false">'
    '<path d="M12 16V5"/><path d="M7.5 9.5 12 5l4.5 4.5"/>'
    '<path d="M4 15.5v2A2.5 2.5 0 0 0 6.5 20h11a2.5 2.5 0 0 0 2.5-2.5v-2"/></svg>'
)

UPLOAD_CSS = """<style>
.upload-stack{max-width:720px;margin:0 auto;padding:36px 24px 72px}
.up-head{margin-bottom:24px}
.up-title{font-family:var(--font-serif);font-size:26px;font-weight:500;line-height:1.22;letter-spacing:-.015em;color:var(--ink-primary,var(--fg))}
.up-sub{margin-top:6px;font-size:13.5px;color:var(--ink-secondary,var(--fg-3))}
.upload-stats{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:10px 0 0;padding:0;font-size:12.5px;color:var(--ink-muted,var(--fg-3))}
.upload-stats .dot{opacity:.5}
.up-sec-head{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.up-sec-title{font-size:15px;font-weight:600;letter-spacing:-.01em;color:var(--ink-primary,var(--fg));display:inline-flex;align-items:center;gap:8px}
.up-count{font-size:12.5px;font-weight:400;color:var(--ink-muted,var(--fg-3));font-variant-numeric:tabular-nums}
.up-drop{padding:32px 24px;border:1px dashed var(--border-subtle,var(--border-medium));border-radius:12px;background:var(--bg-surface,var(--bg-surface-0));text-align:center;cursor:pointer;display:flex;flex-direction:column;align-items:center;gap:10px;transition:border-color .15s ease,background-color .15s ease}
.up-drop:hover,.up-drop.dragover{border-color:var(--accent-brand,var(--accent));background:var(--accent-brand-soft,var(--accent-soft))}
.up-drop-ico{color:var(--ink-secondary,var(--fg-2));opacity:.65}
.up-drop-lbl{font-size:14px;font-weight:500;color:var(--ink-primary,var(--fg))}
.up-drop-acts{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:2px}
.up-picked{display:flex;flex-direction:column;gap:6px;margin-top:12px}
.up-file-row{display:flex;align-items:center;gap:10px;padding:8px 12px;border-radius:8px;background:var(--bg-surface,var(--bg-surface-0));border:1px solid var(--border-hairline,var(--border-subtle));font-size:13px}
.up-file-row .nm{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.up-file-row .sz{font-family:var(--font-mono);font-size:12px;color:var(--ink-muted,var(--fg-3))}
.up-form{display:flex;flex-direction:column;gap:14px;margin-top:18px}
.up-acc-btn{display:inline-flex;align-items:center;gap:6px;padding:6px 0;font-size:13px;font-weight:500;color:var(--ink-secondary,var(--fg-2));transition:color .14s ease}
.up-acc-btn:hover{color:var(--ink-primary,var(--fg))}
.up-acc-btn svg{transition:transform .2s ease}
.up-acc-btn[aria-expanded="true"] svg{transform:rotate(180deg)}
.accordion-body{display:grid;grid-template-rows:0fr;opacity:0;transition:grid-template-rows .24s cubic-bezier(.16,1,.3,1),opacity .2s cubic-bezier(.16,1,.3,1)}
.accordion-body[data-open="true"]{grid-template-rows:1fr;opacity:1}
.accordion-inner{overflow:hidden;display:flex;flex-direction:column;gap:14px}
.accordion-body[data-open="true"] .accordion-inner{padding-top:10px}
.up-cta-row{display:flex;align-items:center;justify-content:flex-end;gap:10px;margin-top:6px}
.hairline{border:0;border-top:1px solid var(--border-hairline,var(--border-subtle));margin:36px 0 28px}
.up-result{margin-top:18px;padding:16px 18px;border-radius:12px;background:var(--bg-surface,var(--bg-surface-0));border:1px solid var(--border-hairline,var(--border-subtle));display:flex;flex-direction:column;gap:12px}
.up-pub-bar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.up-pub-tools{display:flex;align-items:center;gap:8px;flex-wrap:wrap}
.up-search{width:220px;height:34px}
.up-row{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:12px 12px;border-bottom:1px solid var(--border-hairline,var(--border-subtle));border-radius:8px;transition:background-color .14s ease}
.up-row:last-child{border-bottom:0}
.up-row:hover,.up-row:focus-within{background:var(--bg-surface,var(--bg-surface-0))}
.up-row-main{display:flex;align-items:center;gap:10px;min-width:0;flex:1}
.up-row-title{font-size:14px;font-weight:500;color:var(--ink-primary,var(--fg));overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.up-row-meta{font-size:12.5px;color:var(--ink-muted,var(--fg-3));margin-top:2px;font-family:var(--font-mono);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.up-row-acts{display:flex;align-items:center;gap:4px;flex-shrink:0;opacity:0;transform:translateX(4px);transition:opacity .14s ease,transform .14s ease}
.up-row:hover .up-row-acts,.up-row:focus-within .up-row-acts{opacity:1;transform:none}
@media (hover:none){.up-row-acts{opacity:1;transform:none}}
.up-empty{padding:24px 0;font-size:13.5px;color:var(--ink-muted,var(--fg-3))}
@media (max-width:640px){.upload-stack{padding:24px 16px 56px}.up-search{width:100%}}
</style>"""

UPLOAD_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); };
  var picked = [], upPage = 1, upQuery = '', loading = false;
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
  function totalPickedBytes() {
    return picked.reduce(function (acc, f) { return acc + Number(f.size || 0); }, 0);
  }
  function renderPicked() {
    var box = el('picked'), tot = totalPickedBytes();
    if (el('statBatch')) {
      el('statBatch').textContent = tot > 0 ? (fmtBytes(tot) + ' / 24 MB browser batch') : '24 MB browser batch limit';
    }
    box.innerHTML = picked.map(function (f, i) {
      return '<div class="up-file-row">' + I('file', 15) +
        '<span class="nm">' + esc(f.webkitRelativePath || f.name) + '</span>' +
        '<span class="sz">' + fmtBytes(f.size) + '</span>' +
        '<button type="button" class="icon-btn sm" data-rm-pick="' + i + '" aria-label="Remove file">' + I('x', 14) + '</button></div>';
    }).join('');
    box.classList.toggle('hidden', !picked.length);
  }
  function addFiles(list) {
    var cur = totalPickedBytes();
    Array.prototype.forEach.call(list || [], function (f) {
      if (cur + f.size > MAX) { toast('Batch exceeds 24 MB — enter a local path for larger files', 'error'); return; }
      if (!picked.some(function (p) { return p.name === f.name && p.size === f.size; })) {
        picked.push(f); cur += f.size;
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
  el('fileIn').addEventListener('change', function (e) { addFiles(e.target.files); e.target.value = ''; });
  el('pickFileBtn').addEventListener('click', function (e) { e.stopPropagation(); el('fileIn').click(); });
  el('pickFolderBtn').addEventListener('click', function (e) { e.stopPropagation(); el('folderIn').click(); });
  el('folderIn').addEventListener('change', function (e) { addFiles(e.target.files); e.target.value = ''; });

  el('advToggle').addEventListener('click', function () {
    var body = el('advBody'), open = body.getAttribute('data-open') === 'true';
    body.setAttribute('data-open', open ? 'false' : 'true');
    this.setAttribute('aria-expanded', open ? 'false' : 'true');
  });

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
    var dlBtn = e.target.closest('[data-udl]');
    if (dlBtn) { dl(dlBtn.dataset.udl); return; }
    var qrBtn = e.target.closest('[data-uqr]');
    if (qrBtn) {
      var u1 = (window.__ups || []).filter(function (x) { return x.id === qrBtn.dataset.uqr; })[0];
      if (u1) openQrModal(u1.name, u1.magnet, u1.info_hash || extractInfoHash(u1.magnet || ''));
      return;
    }
    var delBtn = e.target.closest('[data-udel]');
    if (delBtn) {
      var u2 = (window.__ups || []).filter(function (x) { return x.id === delBtn.dataset.udel; })[0];
      if (!u2) return;
      dialog({
        title: 'Remove published torrent?', text: u2.name, danger: true, confirm: 'Remove',
        html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile" checked><i></i></span><span>Also delete .torrent file</span></label>'
      }).then(async function (ok) {
        if (!ok) return;
        var r = await act('delete_upload', { upload_id: u2.id, delete_file: !!(el('delFile') && el('delFile').checked) });
        toast(r.ok ? 'Removed' : (r.error || 'Remove failed'), r.ok ? 'success' : 'error');
        loadUploads(upPage);
      });
    }
  });

  el('resetForm').addEventListener('click', function () {
    picked = []; renderPicked();
    ['path', 'tname', 'webseeds', 'comment'].forEach(function (id) { if (el(id)) el(id).value = ''; });
    el('priv').checked = false; el('seed').checked = true;
    toast('Form cleared', 'info');
  });
  el('browse').addEventListener('click', async function () {
    var p = await pickPath({ title: 'Select file or folder', files: true, start: el('path').value.trim() });
    if (p) el('path').value = p;
  });

  function readB64(f) {
    return new Promise(function (res) {
      var r = new FileReader();
      r.onload = function () { res(String(r.result || '').split(',')[1] || ''); };
      r.readAsDataURL(f);
    });
  }
  el('create').addEventListener('click', async function () {
    var path = el('path').value.trim();
    if (!path && !picked.length) { toast('Choose files or enter a local source path', 'error'); return; }
    var btn = el('create'); btn.disabled = true; btn.querySelector('span').textContent = 'Creating…';
    var files = [];
    for (var i = 0; i < picked.length; i++) files.push({ name: picked[i].name, content_b64: await readB64(picked[i]) });
    var r = await act('create_torrent', {
      path: path, files: files.length ? files : null, name: el('tname').value.trim(),
      piece_length: Number(el('piece').value || 0), trackers: el('trackers').value,
      comment: el('comment').value.trim(), private: el('priv').checked,
      web_seeds: el('webseeds').value, auto_seed: el('seed').checked
    });
    btn.disabled = false; btn.querySelector('span').textContent = 'Create & seed';
    if (!r.ok) { toast(r.error || 'Could not create the torrent', 'error'); return; }
    toast('Torrent created' + (r.seeding_queued ? ' and seeding' : ''), 'success');
    picked = []; renderPicked();
    el('result').classList.remove('hidden');
    el('resultBody').innerHTML =
      '<div class="insp-row"><span>Name</span><span>' + esc(r.name) + '</span></div>' +
      '<div class="insp-row"><span>Size</span><span class="mono">' + esc(r.total_size_h || fmtBytes(r.total_size)) + ' · ' + (r.file_count || 1) + ' file(s) · ' + (r.piece_count || 0) + ' pieces</span></div>' +
      '<div class="field"><label>Info hash</label><div class="hash" id="resHash">' + esc(r.info_hash) + '</div></div>' +
      '<div class="field"><label>Magnet link</label><div class="hash" id="resMag">' + esc(r.magnet) + '</div></div>' +
      '<div class="cluster">' +
        '<button class="btn sm primary" type="button" data-copy-target="resMag">' + I('magnet', 14) + '<span>Copy magnet</span></button>' +
        '<button class="btn sm" type="button" data-copy-target="resHash">' + I('hash', 14) + '<span>Copy hash</span></button>' +
        '<button class="btn sm" id="resQr" type="button">' + I('qr-code', 14) + '<span>QR</span></button>' +
        '<button class="btn sm" id="resDl" type="button">' + I('download', 14) + '<span>Download .torrent</span></button>' +
      '</div>';
    el('resDl').addEventListener('click', function () { dl(r.download_url); });
    el('resQr').addEventListener('click', function () { openQrModal(r.name, r.magnet, r.info_hash); });
    loadUploads(1);
  });

  async function loadUploads(p) {
    if (loading) return; loading = true; upPage = Math.max(1, p || 1);
    var r = await act('get_uploads', { query: upQuery, page: upPage, page_size: 10 }); loading = false;
    var box = el('list'), pager = el('upPager');
    if (!r.ok) { box.innerHTML = '<div class="up-empty">' + esc(r.error || 'Could not load published torrents.') + '</div>'; return; }
    var tot = r.total || 0;
    el('count').textContent = String(tot);
    if (el('statCount')) el('statCount').textContent = String(tot);
    if (r.torrents_dir && el('storage')) el('storage').textContent = r.torrents_dir;
    var items = r.items || [];
    window.__ups = items;
    if (!items.length) {
      box.innerHTML = '<div class="up-empty">' + (upQuery ? 'No matching published torrents.' : 'Torrents you create will appear here.') + '</div>';
      pager.classList.add('hidden'); return;
    }
    box.innerHTML = items.map(function (u) {
      var h = u.info_hash || extractInfoHash(u.magnet || '');
      var meta = [esc(u.size_h || fmtBytes(u.size)), esc(fmtDate(u.created_at))];
      if (u.private) meta.push('private');
      if (h) meta.push(esc(h.slice(0, 10)) + '…');
      return '<div class="up-row"><div class="up-row-main"><div style="min-width:0;flex:1">' +
        '<div class="up-row-title">' + esc(u.name) + '</div>' +
        '<div class="up-row-meta">' + meta.join(' · ') + '</div></div></div>' +
        '<div class="up-row-acts">' +
        (u.magnet ? '<button class="icon-btn sm" type="button" data-copy="' + esc(u.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('magnet', 15) + '</button>' : '') +
        (u.download_url ? '<button class="icon-btn sm" type="button" data-udl="' + esc(u.download_url) + '" title="Download .torrent" aria-label="Download .torrent">' + I('download', 15) + '</button>' : '') +
        ((u.magnet || h) ? '<button class="icon-btn sm" type="button" data-uqr="' + esc(u.id) + '" title="Share QR" aria-label="Share QR">' + I('qr-code', 15) + '</button>' : '') +
        '<button class="icon-btn sm" type="button" data-udel="' + esc(u.id) + '" title="Remove" aria-label="Remove">' + I('trash-2', 15) + '</button>' +
        '</div></div>';
    }).join('');
    if ((r.total_pages || 1) > 1) {
      pager.classList.remove('hidden');
      el('upInfo').textContent = 'Page ' + upPage + ' of ' + r.total_pages;
      el('upPrev').disabled = upPage <= 1; el('upNext').disabled = upPage >= r.total_pages;
    } else pager.classList.add('hidden');
  }

  bindSearch(el('upSearch'), function (q) { upQuery = q; loadUploads(1); }, 200);
  el('upPrev').addEventListener('click', function () { loadUploads(upPage - 1); });
  el('upNext').addEventListener('click', function () { loadUploads(upPage + 1); });
  loadUploads(1);
})();
"""


def render_upload_page(manager, port, token, search_box_fn, pager_fn):
    s = dict(manager.settings)
    tr_list = manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8]
    trackers = "\n".join(tr_list)
    body = f"""
<div class="upload-stack">
  <header class="up-head">
    <h1 class="up-title">Upload</h1>
    <p class="up-sub">Create a .torrent file and seed directly from your local machine.</p>
    <div class="upload-stats" aria-label="Upload overview">
      <span><span id="statCount">0</span> published</span>
      <span class="dot" aria-hidden="true">·</span>
      <span id="statBatch">24 MB browser batch limit</span>
      <span class="dot" aria-hidden="true">·</span>
      <span class="mono" id="storage">~/.kyoko/created</span>
    </div>
  </header>

  <section aria-labelledby="createHeading">
    <div class="up-sec-head">
      <h2 class="up-sec-title" id="createHeading">Create torrent</h2>
      <button class="btn sm ghost" id="resetForm" type="button">{icon("rotate-ccw", 14)}<span>Reset</span></button>
    </div>

    <div class="up-drop" id="drop" tabindex="0" role="button" aria-label="Select a file or folder to package">
      {UPLOAD_DROP_SVG}
      <div class="up-drop-lbl">Select a file or folder to package</div>
      <div class="up-drop-acts">
        <button class="btn sm ghost" id="pickFileBtn" type="button">{icon("file", 14)}<span>Choose file</span></button>
        <button class="btn sm ghost" id="pickFolderBtn" type="button">{icon("folder-open", 14)}<span>Choose folder</span></button>
      </div>
      <input type="file" id="fileIn" multiple class="hidden">
      <input type="file" id="folderIn" webkitdirectory directory multiple class="hidden">
    </div>
    <div id="picked" class="up-picked hidden"></div>

    <div class="up-form">
      <div class="field">
        <label for="path">Source path</label>
        <div class="cluster" style="flex-wrap:nowrap">
          <input id="path" class="input mono" placeholder="/path/to/file-or-folder" autocomplete="off">
          <button class="btn ghost" id="browse" type="button">{icon("folder-open", 15)}<span>Browse</span></button>
        </div>
      </div>
      <div class="field">
        <label for="tname">Name</label>
        <input id="tname" class="input" placeholder="Optional override (defaults to file or folder name)">
      </div>

      <div>
        <button type="button" class="up-acc-btn" id="advToggle" aria-expanded="false" aria-controls="advBody">
          <span>Advanced options</span>{icon("chevron-down", 15)}
        </button>
        <div class="accordion-body" id="advBody" data-open="false">
          <div class="accordion-inner">
            <div class="field">
              <label for="piece">Piece size</label>
              <select id="piece" class="block">
                <option value="0">Automatic (recommended)</option>
                <option value="262144">256 KB</option>
                <option value="524288">512 KB</option>
                <option value="1048576">1 MB</option>
                <option value="4194304">4 MB</option>
              </select>
            </div>
            <label class="sw-label"><span class="sw"><input type="checkbox" id="priv"><i></i></span><span>Private torrent (disable DHT &amp; PEX)</span></label>
            <label class="sw-label"><span class="sw"><input type="checkbox" id="seed" checked><i></i></span><span>Start seeding right away</span></label>
            <div class="field">
              <div class="cluster" style="justify-content:space-between">
                <label for="trackers">Trackers (one per line)</label>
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
              <label for="webseeds">Web seeds (optional, one per line)</label>
              <textarea id="webseeds" class="input mono" rows="2" placeholder="https://example.com/files/"></textarea>
            </div>
            <div class="field">
              <label for="comment">Comment (optional)</label>
              <input id="comment" class="input" placeholder="License, checksums, or notes">
            </div>
          </div>
        </div>
      </div>

      <div class="up-cta-row">
        <button class="btn primary" id="create" type="button"><span>Create &amp; seed</span></button>
      </div>
    </div>

    <div class="up-result hidden" id="result">
      <div class="up-sec-title">{icon("circle-check", 16)}<span>Torrent ready</span></div>
      <div id="resultBody" class="stack" style="gap:10px"></div>
    </div>
  </section>

  <hr class="hairline">

  <section aria-labelledby="publishedHeading">
    <div class="up-pub-bar">
      <h2 class="up-sec-title" id="publishedHeading">Published torrents <span class="up-count" id="count">0</span></h2>
      <div class="up-pub-tools">
        {search_box_fn("upSearch", "upQ", "Filter published torrents", "up-search")}
      </div>
    </div>
    <div id="list"><div class="up-empty">Loading…</div></div>
    {pager_fn("upPager", "upPrev", "upNext", "upInfo")}
  </section>
</div>"""
    return page_shell("Upload", "upload", body, UPLOAD_JS, settings=s, token=token, head_extra=UPLOAD_CSS)
