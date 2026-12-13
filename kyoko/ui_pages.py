# kyoko/ui_pages.py — Home, Upload, History and 404 pages (Krix-style). Settings and docs live in
# ui_settings.py / ui_docs.py and are re-exported here so kyoko.py has a single import point.

import html as html_lib

from kyoko.config import CONFIG, IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

SEARCH_BOX = lambda wid, inp, ph, extra="": (
    f'<div class="search {extra}" id="{wid}"><span>{icon("search", 16)}</span>'
    f'<input id="{inp}" type="text" placeholder="{html_lib.escape(ph)}" aria-label="{html_lib.escape(ph)}" autocomplete="off">'
    f'<button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button></div>'
)


def _pager(pid, prev, nxt, info):
    return (f'<div class="pager hidden" id="{pid}"><span id="{info}"></span><div class="cluster">'
            f'<button class="pager-btn" id="{prev}" type="button">{icon("chevron-left", 15)}<span>Previous</span></button>'
            f'<button class="pager-btn" id="{nxt}" type="button"><span>Next</span>{icon("chevron-right", 15)}</button></div></div>')


# ============================================================================== HOME
HOME_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); }, fails = 0;
  async function poll() {
    var r = await api('poll', {});
    if (!r || !Array.isArray(r.jobs)) { fails++; if (fails >= 2) { el('hOffline').classList.remove('hidden'); ['hDl', 'hUl', 'hCnt', 'hFree'].forEach(function (i) { el(i).textContent = '--'; }); } return; }
    fails = 0; el('hOffline').classList.add('hidden');
    el('hDl').textContent = fmtRate(r.agg_dl); el('hUl').textContent = fmtRate(r.agg_ul);
    el('hCnt').textContent = (r.active_cnt || 0) + ' / ' + (r.done_cnt || 0); el('hFree').textContent = r.vm_free ? fmtBytes(r.vm_free) : '--';
  }
  el('hAdd').onclick = async function () {
    var t = el('hMagnet').value.trim(); if (!t) { toast('Paste a magnet link, info hash or .torrent URL first', 'error'); el('hMagnet').focus(); return; }
    var r = await api('add', { text: t, category: 'Default', start_paused: !!(K.settings || {}).start_paused });
    if (r.ok) { el('hMagnet').value = ''; toast('Added ' + (r.added || 1) + ' transfer(s) — open the dashboard to watch it', 'success'); poll(); }
    else toast(r.error || 'Could not add transfer', 'error');
  };
  var K = window.KYOKO;
  el('hMagnet').addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) el('hAdd').click(); });
  el('hPaste').onclick = async function () {
    try { var t = await navigator.clipboard.readText(); if (!t.trim()) { toast('Clipboard is empty', 'error'); return; } el('hMagnet').value = t.trim(); el('hMagnet').focus(); }
    catch (e) { toast('Clipboard blocked by the browser — press Ctrl+V in the box instead', 'error'); el('hMagnet').focus(); }
  };
  poll(); setInterval(poll, 2500);
})();
"""


def render_home_page(manager, port, token):
    s = dict(manager.settings)
    dl_dir = html_lib.escape(str(s.get("download_dir", CONFIG["WORK_DIR"])))
    daemon_cmd = f"python3 kyoko.py --daemon --port {port}"
    colab_cmd = "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py"
    lan = "LAN allowlist on" if s.get("lan_enabled") else "Loopback only (127.0.0.1)"

    def card(href, ico, title, desc):
        return (f'<a class="ws-card" href="{href}"><span class="tile">{icon(ico, 20)}</span><div><div class="ws-title">{title}</div>'
                f'<div class="ws-desc">{desc}</div></div><span class="ws-go">{icon("chevron-right", 18)}</span></a>')

    feats = [
        ("zap", "Parallel engine", "Runs several magnet and torrent transfers at once on aria2, with speed limits, an alternative speed mode and a bandwidth schedule."),
        ("search", "Multi-source search", "Searches APIBay, Internet Archive and YTS together, plus any custom site or RSS feed you add. Regex patterns work in every search box."),
        ("cloud-upload", "Torrent creator", "Turns a local file or folder into a real .torrent file and magnet link, then starts seeding it."),
        ("scan-search", "SHA-512 safety scan", "Hashes finished downloads and flags risky extensions, double extensions and executable headers."),
        ("file-archive", "Smart ZIP saving", "Streams a single file straight to your browser, or zips multi-file folders. Choose the behavior in Settings."),
        ("history", "Searchable history", "Filter past transfers by name, category or status, re-download in one click, and prune by date range."),
        ("rss", "RSS auto-download", "Follow a feed and queue anything that matches your pattern, polled on a schedule you choose."),
        ("shield-check", "Local by default", "Binds to 127.0.0.1, checks a token and the request origin on every call, and sets one HttpOnly session cookie."),
        ("cloud-check", "Colab and Drive", "Runs inside Google Colab and can copy finished files to Google Drive."),
    ]
    feats_html = "".join(
        f'<div class="feature-card"><span class="tile sm">{icon(i, 18)}</span><div class="feature-title">{t}</div><div class="feature-desc">{d}</div></div>'
        for i, t, d in feats)
    faqs = [
        ("Where are my downloads saved?", f"In <code class=\"inline-code\">{dl_dir}</code> unless you change it in Settings. App state lives in <code class=\"inline-code\">~/.kyoko</code>."),
        ("Why does the page need the local engine running?", "Browsers can't open BitTorrent sockets or write to your disk, so a small Python process does that and serves this interface."),
        ("Does Kyoko send my data anywhere?", "No telemetry. Network requests happen only when you search, add a transfer or refresh the public tracker list."),
        ("How do I change the look of transfer cards?", "Open Settings, then Display, and pick minimal, balanced or detailed cards."),
    ]
    faq_html = "".join(f'<details><summary>{q}{icon("chevron-down", 16)}</summary><p>{a}</p></details>' for q, a in faqs)

    body = f"""
<div class="page">
  <div class="banner err hidden" id="hOffline" role="alert"><div class="b-l">{icon("triangle-alert", 18)}<span><strong>Local engine unreachable.</strong> Start it with <code>{html_lib.escape(daemon_cmd)}</code></span></div></div>
  <section class="hero">
    <div class="hero-greeting-row"><span class="hero-spark">{icon("sparkles", 26)}</span></div>
    <h1 class="hero-title">What would you like to download?</h1>
    <p class="hero-sub">Paste a magnet link, search public sources, or package your own files into a torrent.</p>
  </section>
  <section class="composer" aria-label="Quick add">
    <textarea id="hMagnet" rows="3" aria-label="Magnet links, info hashes or .torrent URLs" placeholder="Paste magnet links, info hashes or .torrent URLs — one per line"></textarea>
    <div class="composer-bar">
      <div class="cluster"><button class="btn" id="hPaste" type="button">{icon("clipboard-paste", 16)}<span>Paste</span></button><a class="btn" href="/dashboard?search=1">{icon("search", 16)}<span>Search torrents</span></a></div>
      <button class="btn accent" id="hAdd" type="button">{icon("plus", 16)}<span>Add to queue</span></button>
    </div>
  </section>

  <div class="stats" style="margin-top:22px" aria-label="Live telemetry">
    <div class="stat"><div class="stat-label"><span>Download</span>{icon("download", 15)}</div><div class="stat-value acc" id="hDl">--</div></div>
    <div class="stat"><div class="stat-label"><span>Upload</span>{icon("upload", 15)}</div><div class="stat-value" id="hUl">--</div></div>
    <div class="stat"><div class="stat-label"><span>Active / completed</span>{icon("layers", 15)}</div><div class="stat-value" id="hCnt">--</div></div>
    <div class="stat"><div class="stat-label"><span>Free space</span>{icon("hard-drive", 15)}</div><div class="stat-value ok" id="hFree">--</div></div>
  </div>

  <div class="sec-head"><h2 class="sec-title">Jump in</h2></div>
  <div class="ws-grid">
    {card("/dashboard", "activity", "Dashboard", "Live queue, speeds, search and file control.")}
    {card("/upload", "cloud-upload", "Upload", "Create a .torrent and magnet link from your files.")}
    {card("/history", "history", "History", "Search past transfers and re-download them.")}
    {card("/settings", "settings", "Settings", "Folders, speed, notifications, privacy and the engine.")}
    {card("/help", "circle-help", "Help", "Setup guides, search tips and troubleshooting.")}
    {card("/dashboard?search=1", "search", "Search", "Find torrents across several indexes.")}
  </div>

  <section id="platform"><div class="sec-head"><h2 class="sec-title">What's inside</h2><p class="sec-sub">Everything below is built in and works out of the box.</p></div>
    <div class="features-grid">{feats_html}</div></section>

  <section id="security"><div class="sec-head"><h2 class="sec-title">Access</h2></div>
    <div class="stats">
      <div class="stat"><div class="stat-label">Network</div><div class="stat-value sm">{lan}</div></div>
      <div class="stat"><div class="stat-label">Save folder</div><div class="stat-value sm mono" style="font-size:12.5px">{dl_dir}</div></div>
      <div class="stat"><div class="stat-label">Address</div><div class="stat-value sm mono">127.0.0.1:{port}</div></div>
    </div></section>

  <section id="quickstart"><div class="sec-head"><h2 class="sec-title">Run it anywhere</h2><p class="sec-sub">Start the local engine in a terminal, or open it inside Google Colab.</p></div>
    <div class="stack">
      <div class="codeblock"><div class="codeblock-head"><span>terminal</span><button class="btn sm ghost" type="button" data-copy-target="qsTerm">{icon("copy", 14)}<span>Copy</span></button></div><pre id="qsTerm">{html_lib.escape(daemon_cmd)}</pre></div>
      <div class="codeblock"><div class="codeblock-head"><span>google colab</span><button class="btn sm ghost" type="button" data-copy-target="qsColab">{icon("copy", 14)}<span>Copy</span></button></div><pre id="qsColab">{html_lib.escape(colab_cmd)}</pre></div>
    </div></section>

  <section id="faq"><div class="sec-head"><h2 class="sec-title">Questions</h2></div><div class="faq">{faq_html}</div></section>
</div>"""
    return page_shell("Home", "home", body, HOME_JS, settings=s, token=token, surface_app=False)


# ============================================================================== UPLOAD
UPLOAD_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); };
  var picked = [], upPage = 1, upQuery = '', selected = new Set(), loading = false;
  var MAX = 24 * 1024 * 1024;
  function dl(url) { var a = document.createElement('a'); a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(window.KYOKO.token); a.download = ''; document.body.appendChild(a); a.click(); a.remove(); }
  function renderPicked() {
    var box = el('picked');
    box.innerHTML = picked.map(function (f, i) { return '<div class="up-file">' + I('file', 16) + '<span class="nm">' + esc(f.name) + '</span><span class="sz">' + fmtBytes(f.size) + '</span><button type="button" class="icon-btn" data-rm-pick="' + i + '" aria-label="Remove file" style="width:26px;height:26px">' + I('x', 14) + '</button></div>'; }).join('');
    box.classList.toggle('hidden', !picked.length);
  }
  function addFiles(list) {
    Array.prototype.forEach.call(list || [], function (f) {
      if (f.size > MAX) { toast(f.name + ' is over 24 MB — use a local path instead', 'error'); return; }
      if (!picked.some(function (p) { return p.name === f.name && p.size === f.size; })) picked.push(f);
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
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-rm-pick]'); if (b) { picked.splice(Number(b.dataset.rmPick), 1); renderPicked(); } });
  el('browse').onclick = async function () { var p = await pickPath({ files: true, start: el('path').value.trim() }); if (p) el('path').value = p; };

  function readB64(f) { return new Promise(function (res) { var r = new FileReader(); r.onload = function () { res(String(r.result || '').split(',')[1] || ''); }; r.readAsDataURL(f); }); }
  el('create').onclick = async function () {
    var path = el('path').value.trim();
    if (!path && !picked.length) { toast('Choose files, or enter a local file or folder path', 'error'); return; }
    var btn = el('create'); btn.disabled = true; btn.querySelector('span').textContent = 'Creating…';
    var files = []; for (var i = 0; i < picked.length; i++) files.push({ name: picked[i].name, content_b64: await readB64(picked[i]) });
    var r = await act('create_torrent', { path: path, files: files.length ? files : null, name: el('tname').value.trim(), piece_length: Number(el('piece').value || 0), trackers: el('trackers').value, comment: el('comment').value.trim(), private: el('priv').checked, web_seeds: el('webseeds').value, auto_seed: el('seed').checked });
    btn.disabled = false; btn.querySelector('span').textContent = 'Create torrent';
    if (!r.ok) { toast(r.error || 'Could not create the torrent', 'error'); return; }
    toast('Torrent created' + (r.seeding_queued ? ' and queued for seeding' : ''), 'success');
    picked = []; renderPicked();
    el('result').classList.remove('hidden');
    el('resultBody').innerHTML =
      '<div class="insp-row"><span>Name</span><span>' + esc(r.name) + '</span></div><div class="insp-row"><span>Size</span><span class="mono">' + esc(r.total_size_h || fmtBytes(r.total_size)) + ' · ' + (r.file_count || 1) + ' file(s) · ' + (r.piece_count || 0) + ' pieces</span></div>' +
      '<div class="field"><label>Info hash</label><div class="hash">' + esc(r.info_hash) + '</div></div><div class="field"><label>Magnet link</label><div class="hash" id="resMag">' + esc(r.magnet) + '</div></div>' +
      '<div class="cluster"><button class="btn sm primary" type="button" data-copy-target="resMag">' + I('copy', 14) + '<span>Copy magnet</span></button><button class="btn sm" id="resDl" type="button">' + I('download', 14) + '<span>Download .torrent</span></button><a class="btn sm" href="/dashboard">' + I('activity', 14) + '<span>Open dashboard</span></a></div>';
    el('resDl').onclick = function () { dl(r.download_url); };
    loadUploads(1);
  };

  /* ---------- saved list ---------- */
  async function loadUploads(p) {
    if (loading) return; loading = true; upPage = Math.max(1, p || 1);
    var r = await act('get_uploads', { query: upQuery, page: upPage, page_size: 8 }); loading = false;
    var box = el('list'), pager = el('upPager');
    if (!r.ok) { box.innerHTML = '<div class="empty">' + esc(r.error || 'Could not load saved torrents') + '</div>'; return; }
    el('count').textContent = (r.total || 0) + ' saved'; el('statCount').textContent = r.total || 0;
    var items = r.items || [];
    el('bulkDel').classList.toggle('hidden', selected.size === 0); el('bulkDel').querySelector('span').textContent = 'Delete ' + selected.size;
    if (!items.length) { box.innerHTML = '<div class="empty"><span class="tile lg">' + I('files', 24) + '</span><h3>' + (upQuery ? 'No matches' : 'No torrents yet') + '</h3><p>' + (upQuery ? 'Try a different search.' : 'Torrents you create appear here with their magnet links.') + '</p></div>'; pager.classList.add('hidden'); return; }
    box.innerHTML = items.map(function (u) {
      return '<div class="list-item"><div class="list-main"><input type="checkbox" data-usel="' + esc(u.id) + '"' + (selected.has(u.id) ? ' checked' : '') + ' aria-label="Select"><span class="logo-tile">' + I('magnet', 18) + '</span><div style="min-width:0"><div class="list-name">' + esc(u.name) + '</div><div class="list-meta">' + esc(u.size_h || fmtBytes(u.size)) + ' · ' + fmtDate(u.created_at) + (u.private ? ' · private' : '') + '</div></div></div>' +
        '<button class="icon-btn" type="button" data-ukebab="' + esc(u.id) + '" aria-label="More actions">' + I('ellipsis-vertical', 18) + '</button></div>';
    }).join('');
    window.__ups = items;
    if ((r.total_pages || 1) > 1) { pager.classList.remove('hidden'); el('upInfo').textContent = 'Page ' + upPage + ' of ' + r.total_pages; el('upPrev').disabled = upPage <= 1; el('upNext').disabled = upPage >= r.total_pages; } else pager.classList.add('hidden');
    el('storage').textContent = r.torrents_dir || '';
  }
  document.addEventListener('change', function (e) {
    var id = e.target.getAttribute && e.target.getAttribute('data-usel'); if (!id) return;
    if (e.target.checked) selected.add(id); else selected.delete(id);
    el('bulkDel').classList.toggle('hidden', selected.size === 0); el('bulkDel').querySelector('span').textContent = 'Delete ' + selected.size;
  });
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-ukebab]'); if (!b) return;
    var u = (window.__ups || []).filter(function (x) { return x.id === b.dataset.ukebab; })[0]; if (!u) return;
    KMenu.open(b, [
      { label: 'Copy magnet link', icon: 'copy', onClick: function () { copyText(u.magnet).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Download .torrent', icon: 'download', hidden: !u.download_url, onClick: function () { dl(u.download_url); } },
      { label: 'Seed again', icon: 'upload', onClick: async function () { var r = await api('add', { text: u.magnet, category: 'Uploads' }); toast(r.ok ? 'Added to the queue' : (r.error || 'Could not add'), r.ok ? 'success' : 'error'); } },
      { sep: true },
      { label: 'Delete', icon: 'trash-2', danger: true, onClick: async function () {
        var ok = await dialog({ title: 'Delete this torrent?', text: u.name, danger: true, confirm: 'Delete', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile" checked><i></i></span><span>Also delete the .torrent file</span></label>' });
        if (!ok) return; var r = await act('delete_upload', { upload_id: u.id, delete_file: !!document.getElementById('delFile').checked }); toast(r.ok ? 'Deleted' : (r.error || 'Delete failed'), r.ok ? 'success' : 'error'); selected.delete(u.id); loadUploads(upPage);
      } }
    ]);
  });
  el('bulkDel').onclick = async function () {
    var ok = await dialog({ title: 'Delete ' + selected.size + ' torrent(s)?', danger: true, confirm: 'Delete', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="delFile2" checked><i></i></span><span>Also delete the .torrent files</span></label>' });
    if (!ok) return; var r = await act('bulk_delete_uploads', { upload_ids: Array.from(selected), delete_files: !!document.getElementById('delFile2').checked });
    toast('Deleted ' + (r.removed || 0), 'success'); selected.clear(); loadUploads(1);
  };
  bindSearch(el('upSearch'), function (q) { upQuery = q; loadUploads(1); }, 220);
  el('upPrev').onclick = function () { loadUploads(upPage - 1); }; el('upNext').onclick = function () { loadUploads(upPage + 1); };
  loadUploads(1);
})();
"""


def render_upload_page(manager, port, token):
    s = dict(manager.settings)
    trackers = "\n".join(manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8])
    body = f"""
<div class="page wide">
  <div class="page-head"><div><h1 class="page-title">Upload</h1><p class="page-sub">Turn files or folders into a .torrent and magnet link, then seed them straight from your queue.</p></div>
    <div class="page-actions"><a class="btn" href="/history">{icon("history", 16)}<span>History</span></a></div></div>
  <div class="stats" style="margin-bottom:16px">
    <div class="stat"><div class="stat-label"><span>Saved torrents</span>{icon("magnet", 15)}</div><div class="stat-value" id="statCount">0</div></div>
    <div class="stat"><div class="stat-label"><span>Browser upload limit</span>{icon("cloud-upload", 15)}</div><div class="stat-value sm">24 MB per batch</div><div class="stat-sub">Use a local path for larger files</div></div>
    <div class="stat"><div class="stat-label"><span>Torrents saved in</span>{icon("folder", 15)}</div><div class="stat-value sm mono" id="storage" style="font-size:12.5px">~/.kyoko/created</div></div>
  </div>
  <div class="up-grid">
    <div class="panel">
      <div class="panel-head"><h2 class="panel-title">{icon("cloud-upload", 20)}<span>Create a torrent</span></h2></div>
      <div class="stack">
        <div class="dropzone" id="drop" tabindex="0" role="button" aria-label="Choose files to package"><span class="tile lg">{icon("cloud-upload", 28)}</span>
          <div class="row-title" style="color:var(--fg)">Drag files here, or click to choose</div><div class="row-desc">Files are packaged exactly as they are</div>
          <input type="file" id="fileIn" multiple class="hidden"></div>
        <div id="picked" class="stack hidden" style="gap:8px"></div>
        <div class="field"><label for="path">Or use a file or folder on this computer</label>
          <div class="cluster" style="flex-wrap:nowrap"><input id="path" class="input mono" placeholder="/path/to/file-or-folder" autocomplete="off"><button class="btn" id="browse" type="button">{icon("folder-open", 16)}<span>Browse</span></button></div></div>
        <div class="field"><label for="tname">Torrent name</label><input id="tname" class="input" placeholder="Defaults to the file or folder name"></div>
        <div class="field"><label for="piece">Piece size</label><select id="piece" class="block"><option value="0">Automatic (recommended)</option><option value="262144">256 KB</option><option value="524288">512 KB</option><option value="1048576">1 MB</option><option value="4194304">4 MB</option></select></div>
        <div class="field"><label for="trackers">Trackers, one per line</label><textarea id="trackers" class="input" rows="4">{html_lib.escape(trackers)}</textarea></div>
        <div class="field"><label for="webseeds">Web seeds, one per line (optional)</label><textarea id="webseeds" class="input" rows="2" placeholder="https://example.com/files/"></textarea></div>
        <div class="field"><label for="comment">Comment (optional)</label><input id="comment" class="input" placeholder="Licence, checksums or notes"></div>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="priv"><i></i></span><span>Private torrent (no DHT or peer exchange)</span></label>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="seed" checked><i></i></span><span>Start seeding right away</span></label>
        <button class="btn accent block" id="create" type="button">{icon("magnet", 16)}<span>Create torrent</span></button>
      </div>
    </div>
    <div class="stack">
      <div class="panel hidden" id="result"><div class="panel-head"><h2 class="panel-title">{icon("circle-check", 20)}<span>Torrent ready</span></h2></div><div id="resultBody" class="stack" style="gap:12px"></div></div>
      <div class="panel flush">
        <div class="panel-head"><div class="cluster"><h2 class="panel-title">Saved torrents</h2><span class="badge" id="count">0 saved</span></div><button class="btn sm danger hidden" id="bulkDel" type="button">{icon("trash-2", 14)}<span>Delete</span></button></div>
        <div style="padding:12px 20px;border-bottom:1px solid var(--border-subtle)">{SEARCH_BOX("upSearch", "upQ", "Search saved torrents", "block")}</div>
        <div id="list" class="list"><div class="loader"><span class="dots"><i></i><i></i><i></i></span></div></div>
        {_pager("upPager", "upPrev", "upNext", "upInfo")}
      </div>
    </div>
  </div>
</div>"""
    return page_shell("Upload", "upload", body, UPLOAD_JS, settings=s, token=token)


# ============================================================================== HISTORY
HISTORY_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); };
  var hp = 1, q = '', sel = new Set(), items = [], loading = false;
  var LABEL = { complete: ['Completed', 'success'], added: ['Added', 'info'], removed: ['Removed', ''], error: ['Error', 'bad'], uploaded: ['Uploaded', 'acc'] };
  function dl(url) { var a = document.createElement('a'); a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(window.KYOKO.token); a.download = ''; document.body.appendChild(a); a.click(); a.remove(); }
  function when(h) { return h.finished_at ? fmtDate(h.finished_at) : (h.ts ? fmtDate(h.ts) : (h.updated_at || '--')); }
  async function load(p) {
    if (loading) return; loading = true; hp = Math.max(1, p || 1);
    var r = await act('get_history', { query: q, category: el('cat').value, status: el('status').value, page: hp, page_size: 12 }); loading = false;
    var box = el('list'), pager = el('hPager');
    if (!r.ok) { box.innerHTML = '<div class="empty">' + esc(r.error || 'Could not load history') + '</div>'; return; }
    items = r.items || []; el('total').textContent = (r.total || 0) + ' entries';
    el('clear').classList.toggle('hidden', !r.total && !q); el('range').classList.toggle('hidden', !r.total && !q);
    el('bulkDel').classList.toggle('hidden', !sel.size); el('bulkDel').querySelector('span').textContent = 'Delete ' + sel.size;
    if (!items.length) { box.innerHTML = '<div class="empty"><span class="tile lg">' + I('history', 24) + '</span><h3>' + (q ? 'No matches' : 'No history yet') + '</h3><p>' + (q ? 'Try fewer words or another filter.' : 'Finished and removed transfers are listed here.') + '</p></div>'; pager.classList.add('hidden'); return; }
    box.innerHTML = items.map(function (h) {
      var s = LABEL[h.status] || [h.status || 'Unknown', ''];
      return '<div class="list-item"><div class="list-main"><input type="checkbox" data-hsel="' + esc(h.id) + '"' + (sel.has(h.id) ? ' checked' : '') + ' aria-label="Select entry"><span class="logo-tile">' + I(h.status === 'uploaded' ? 'cloud-upload' : 'magnet', 18) + '</span><div style="min-width:0"><div class="list-name">' + esc(h.name) + '</div><div class="list-meta"><span class="badge ' + s[1] + '">' + esc(s[0]) + '</span> ' + esc(h.category || 'Default') + ' · ' + (h.size ? fmtBytes(h.size) : '--') + ' · ' + esc(when(h)) + '</div></div></div>' +
        '<div class="cluster" style="flex-wrap:nowrap"><button class="btn sm hide-sm" type="button" data-hre="' + esc(h.id) + '">' + I('download', 14) + '<span>Re-download</span></button><button class="icon-btn" type="button" data-hk="' + esc(h.id) + '" aria-label="More actions">' + I('ellipsis-vertical', 18) + '</button></div></div>';
    }).join('');
    if ((r.total_pages || 1) > 1) { pager.classList.remove('hidden'); el('hInfo').textContent = 'Page ' + hp + ' of ' + r.total_pages; el('hPrev').disabled = hp <= 1; el('hNext').disabled = hp >= r.total_pages; } else pager.classList.add('hidden');
  }
  function find(id) { return items.filter(function (h) { return h.id === id; })[0]; }
  function source(h) { return h.source_uri || h.magnet || ''; }
  async function redo(h) {
    var s = source(h); if (!s) { toast('No source link was saved for this entry', 'error'); return; }
    var r = await api('add', { text: s, category: h.category || 'Default' }); toast(r.ok ? 'Added to the queue' : (r.error || 'Could not add'), r.ok ? 'success' : 'error');
  }
  document.addEventListener('click', function (e) {
    var re = e.target.closest('[data-hre]'); if (re) { var h = find(re.dataset.hre); if (h) redo(h); return; }
    var k = e.target.closest('[data-hk]'); if (!k) return; var h2 = find(k.dataset.hk); if (!h2) return;
    KMenu.open(k, [
      { label: 'Re-download', icon: 'download', onClick: function () { redo(h2); } },
      { label: 'Copy source link', icon: 'copy', hidden: !source(h2), onClick: function () { copyText(source(h2)).then(function (ok) { toast(ok ? 'Link copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Download .torrent', icon: 'file-down', hidden: !h2.torrent_path, onClick: async function () { var b = btoa(unescape(encodeURIComponent(h2.torrent_path))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, ''); dl('/download?p=' + encodeURIComponent(b)); } },
      { label: 'Open folder', icon: 'folder-open', hidden: !(h2.save_path), onClick: async function () { var r = await act('open_in_folder', { path: h2.save_path }); toast(r.ok ? (r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder) : (r.error || 'Could not open'), r.ok ? 'success' : 'error'); } },
      { sep: true },
      { label: 'Delete entry', icon: 'trash-2', danger: true, onClick: async function () { var r = await act('delete_history', { entry_id: h2.id }); toast(r.ok ? 'Entry deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); sel.delete(h2.id); load(hp); } }
    ]);
  });
  document.addEventListener('change', function (e) {
    var id = e.target.getAttribute && e.target.getAttribute('data-hsel'); if (!id) return;
    if (e.target.checked) sel.add(id); else sel.delete(id);
    el('bulkDel').classList.toggle('hidden', !sel.size); el('bulkDel').querySelector('span').textContent = 'Delete ' + sel.size;
  });
  el('bulkDel').onclick = async function () { var ok = await dialog({ title: 'Delete ' + sel.size + ' entries?', text: 'This removes them from history only.', danger: true, confirm: 'Delete' }); if (!ok) return; var r = await act('bulk_delete_history', { entry_ids: Array.from(sel) }); toast('Deleted ' + (r.removed != null ? r.removed : sel.size) + ' entries', 'success'); sel.clear(); load(1); };
  el('clear').onclick = async function () { var ok = await dialog({ title: 'Delete all history?', text: 'Every past transfer entry is removed. Downloaded files stay on disk.', danger: true, confirm: 'Delete everything' }); if (!ok) return; var r = await act('clear_history'); toast(r.ok ? 'History cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); sel.clear(); load(1); };
  el('range').onclick = async function () {
    var now = new Date(), pad = function (n) { return String(n).padStart(2, '0'); };
    var fmt = function (d) { return d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate()) + 'T' + pad(d.getHours()) + ':' + pad(d.getMinutes()); };
    var wk = new Date(now.getTime() - 7 * 86400000);
    var ok = await dialog({ title: 'Delete a time range', text: 'Entries finished or added between these times are removed.', danger: true, confirm: 'Delete range',
      html: '<div class="field"><label for="rFrom">From</label><input id="rFrom" type="datetime-local" class="input" value="' + fmt(wk) + '"></div><div class="field"><label for="rTo">To</label><input id="rTo" type="datetime-local" class="input" value="' + fmt(now) + '"></div>' });
    if (!ok) return;
    var a = new Date(document.getElementById('rFrom').value).getTime() / 1000, b = new Date(document.getElementById('rTo').value).getTime() / 1000;
    if (!isFinite(a) || !isFinite(b)) { toast('Choose a valid start and end time', 'error'); return; }
    var r = await act('delete_history_range', { start_ts: a, end_ts: b }); toast(r.ok ? 'Deleted ' + (r.removed != null ? r.removed : (r.deleted || 0)) + ' entries' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); load(1);
  };
  bindSearch(el('hSearch'), function (v) { q = v; load(1); }, 220);
  ['cat', 'status'].forEach(function (id) { el(id).addEventListener('change', function () { load(1); }); });
  el('hPrev').onclick = function () { load(hp - 1); }; el('hNext').onclick = function () { load(hp + 1); };
  var cats = (window.KYOKO.settings || {}).categories || ['Default'];
  el('cat').innerHTML = '<option value="all">All categories</option>' + cats.concat(['Uploads']).filter(function (c, i, a) { return a.indexOf(c) === i; }).map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join('');
  load(1);
})();
"""


def render_history_page(manager, port, token):
    s = dict(manager.settings)
    body = f"""
<div class="page wide">
  <div class="page-head"><div><h1 class="page-title">History</h1><p class="page-sub">Every transfer you added, finished or removed. Search by name, category or status.</p></div>
    <div class="page-actions"><button class="btn hidden" id="range" type="button">{icon("calendar", 16)}<span>Delete time range</span></button><button class="btn danger hidden" id="clear" type="button">{icon("trash-2", 16)}<span>Delete all</span></button></div></div>
  <div class="panel flush">
    <div class="panel-head"><div class="cluster">{SEARCH_BOX("hSearch", "hQ", "Search history")}
        <select id="cat" class="sm" aria-label="Category" data-w="160px"></select>
        <select id="status" class="sm" aria-label="Status" data-w="150px"><option value="all">All statuses</option><option value="complete">Completed</option><option value="added">Added</option><option value="removed">Removed</option><option value="error">Error</option><option value="uploaded">Uploaded</option></select></div>
      <div class="cluster"><button class="btn sm danger hidden" id="bulkDel" type="button">{icon("trash-2", 14)}<span>Delete</span></button><span class="badge" id="total">0 entries</span></div></div>
    <div id="list" class="list"><div class="loader"><span class="dots"><i></i><i></i><i></i></span></div></div>
    {_pager("hPager", "hPrev", "hNext", "hInfo")}
  </div>
</div>"""
    return page_shell("History", "history", body, HISTORY_JS, settings=s, token=token)


# ============================================================================== 404
def render_not_found_page(bad_path="", settings=None):
    p = html_lib.escape(bad_path or "")
    body = f"""
<div class="page narrow"><div class="nf"><div class="code">404</div><h1 class="page-title">Page not found</h1>
<p class="page-sub">{('<span class="inline-code">' + p + '</span> doesn\'t exist.') if p else 'That page doesn\'t exist.'}</p>
<div class="cluster" style="justify-content:center"><a class="btn accent" href="/">{icon("home", 16)}<span>Go home</span></a><a class="btn" href="/dashboard">{icon("activity", 16)}<span>Dashboard</span></a></div></div></div>"""
    return page_shell("Not found", "", body, "", settings=settings, surface_app=False)


from kyoko.ui_settings import render_settings_page  # noqa: E402,F401
from kyoko.ui_docs import render_help_page, render_privacy_page, render_terms_page  # noqa: E402,F401
