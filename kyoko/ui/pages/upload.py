"""Upload & Seed page (/upload) renderer."""

import html as _html
import json
from kyoko.config import CONFIG
from kyoko.ui.components import render_custom_dropdown, render_shell as _shell
from kyoko.ui.icons import icon

def render_upload_page(manager, port, token):
    s = manager.get_settings() if hasattr(manager, "get_settings") else {}
    theme = s.get("theme", "system")
    t_fmt = s.get("time_format", "12h")
    cats = CONFIG.get("categories", ["Default", "Movies", "TV", "Games", "Software", "Music", "Anime", "Books"])

    cat_dd = render_custom_dropdown(
        "up-cat", [(c, c) for c in cats], selected_value=cats[0], aria_label="Category", style="min-width:170px"
    )
    piece_dd = render_custom_dropdown(
        "up-piece",
        [
            ("0", "Auto (recommended)"),
            ("262144", "256 KB"),
            ("524288", "512 KB"),
            ("1048576", "1 MB"),
            ("2097152", "2 MB"),
            ("4194304", "4 MB"),
        ],
        selected_value="0",
        aria_label="Piece size",
        style="min-width:170px",
    )
    sort_dd = render_custom_dropdown(
        "up-sort",
        [("newest", "Newest first"), ("name", "Name (A–Z)"), ("size", "Largest first")],
        selected_value="newest",
        onchange="upPage=1;loadUploads()",
        aria_label="Sort published torrents",
        class_name="align-right",
        style="min-width:146px",
    )

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">Upload &amp; Seed</h1>
    <p class="page-sub">Create a standard .torrent file and Magnet URI from local files and seed them directly.</p>
  </div>
</div>

<section class="stats" aria-label="Upload summary">
  <div class="stat"><div class="stat-label">{icon("upload_cloud", "ico-sm")}<span>Published</span></div><div class="stat-value" id="up-st-count">0</div></div>
  <div class="stat"><div class="stat-label">{icon("hard_drive", "ico-sm")}<span>Total Size</span></div><div class="stat-value" id="up-st-size">0 B</div></div>
  <div class="stat"><div class="stat-label">{icon("file_plus", "ico-sm")}<span>Staged Files</span></div><div class="stat-value" id="up-st-staged">0</div></div>
  <div class="stat"><div class="stat-label">{icon("check_circle", "ico-sm")}<span>Status</span></div><div class="stat-value sm ok" id="up-st-status">Ready</div></div>
</section>

<section class="panel" style="margin-top:16px" aria-label="Create torrent">
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Create New Torrent</h2>
      <p class="panel-sub">Select one or more files to package into a .torrent and magnet link.</p>
    </div>
    <button class="btn sm" type="button" onclick="document.getElementById('up-files').click()">{icon("file_plus", "ico-sm")}<span>Choose Files</span></button>
  </div>

  <input type="file" id="up-files" multiple hidden>
  <div class="dropzone" id="up-dropzone" onclick="document.getElementById('up-files').click()">
    <div class="dropzone-icon">{icon("upload_cloud", "ico-lg")}</div>
    <div class="dropzone-title">Drop files here or click to browse</div>
    <div class="dropzone-sub">Files stay on your machine; KYOKO hashes pieces locally to generate the .torrent</div>
  </div>
  <div class="upload-file-chips" id="up-chips"></div>

  <div class="rows" style="margin-top:18px">
    <div class="row">
      <div class="row-info">
        <div class="row-title">Torrent Name</div>
        <div class="row-desc">Optional display name for the generated torrent package.</div>
      </div>
      <div class="row-control"><input id="up-name" class="input input-md" type="text" placeholder="Auto from file name"></div>
    </div>
    <div class="row">
      <div class="row-info">
        <div class="row-title">Category</div>
        <div class="row-desc">Assign a category when seeding in the queue.</div>
      </div>
      <div class="row-control">{cat_dd}</div>
    </div>
    <div class="row">
      <div class="row-info">
        <div class="row-title">Piece Size</div>
        <div class="row-desc">Larger piece sizes keep .torrent metadata compact for big archives.</div>
      </div>
      <div class="row-control">{piece_dd}</div>
    </div>
    <div class="row">
      <div class="row-info">
        <div class="row-title">Private Torrent</div>
        <div class="row-desc">Disable DHT and PEX for private trackers.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="up-private"><span class="krix-slider"></span></label></div>
    </div>
    <div class="row">
      <div class="row-info">
        <div class="row-title">Start Seeding Immediately</div>
        <div class="row-desc">Automatically add the new torrent to the Hub queue.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="up-seed" checked><span class="krix-slider"></span></label></div>
    </div>
    <div class="row">
      <div class="row-info">
        <div class="row-title">Custom Trackers</div>
        <div class="row-desc">Optional announce URLs (one per line). Leave blank for default public trackers.</div>
      </div>
      <div class="row-control" style="width:100%;max-width:340px">
        <textarea id="up-trackers" class="input" rows="2" placeholder="udp://tracker.opentrackr.org:1337/announce"></textarea>
      </div>
    </div>
  </div>

  <div class="cluster" style="justify-content:flex-end;margin-top:18px">
    <button class="btn" type="button" onclick="clearStaged()">Clear</button>
    <button class="btn primary" id="btn-create-torrent" type="button" onclick="createTorrent()">{icon("file_plus", "ico-sm")}<span>Create &amp; Publish</span></button>
  </div>
</section>

<section class="panel flush" style="margin-top:16px" aria-label="Published torrents">
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Published Torrents</h2>
      <p class="panel-sub">Previously generated .torrent files and magnet links.</p>
    </div>
    <div class="cluster">
      <div class="search" style="max-width:240px">
        {icon("search", "ico-sm")}
        <input id="up-search" type="search" placeholder="Filter uploads (regex)..." oninput="upPage=1;loadUploads()">
      </div>
      {sort_dd}
    </div>
  </div>
  <div id="up-bulk" class="bulk-bar" hidden>
    <span id="up-bulk-cnt">0 selected</span>
    <button class="btn sm danger" type="button" onclick="bulkDeleteUploads()">{icon("trash", "ico-sm")}<span>Delete Selected</span></button>
  </div>
  <div id="up-list" class="list"></div>
  <div class="pager" id="up-pager" hidden>
    <span id="up-pinfo"></span>
    <div class="cluster">
      <button class="pager-btn" id="up-prev" type="button" onclick="if(upPage>1){{upPage--;loadUploads();}}">Previous</button>
      <button class="pager-btn" id="up-next" type="button" onclick="upPage++;loadUploads();">Next</button>
    </div>
  </div>
</section>
"""

    script = f"""
const TOKEN = {json.dumps(str(token))};
let stagedFiles = [];
let upPage = 1;
let upSel = new Set();

function esc(s) {{ return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])); }}
function fmtBytes(n) {{
  n = Number(n || 0); const u = ['B','KB','MB','GB','TB']; let i = 0;
  while (n >= 1024 && i < u.length - 1) {{ n /= 1024; i++; }}
  return n.toFixed(i === 0 ? 0 : 1) + ' ' + u[i];
}}
async function api(ep, body) {{
  const r = await fetch('/api/' + ep, {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': TOKEN }},
    body: JSON.stringify(body || {{}})
  }});
  return r.json().catch(() => ({{ ok: false, error: 'HTTP ' + r.status }}));
}}

function renderStaged() {{
  document.getElementById('up-st-staged').textContent = stagedFiles.length;
  const box = document.getElementById('up-chips');
  box.innerHTML = stagedFiles.map((f, i) => `
    <span class="file-chip">
      <span>${{esc(f.name)}} (${{fmtBytes(f.size)}})</span>
      <button type="button" onclick="removeStaged(${{i}})" aria-label="Remove">&times;</button>
    </span>`).join('');
}}
function removeStaged(i) {{ stagedFiles.splice(i, 1); renderStaged(); }}
function clearStaged() {{ stagedFiles = []; document.getElementById('up-name').value = ''; renderStaged(); }}

function addFiles(files) {{
  for (const f of files) stagedFiles.push(f);
  renderStaged();
}}
document.getElementById('up-files').addEventListener('change', e => {{ addFiles(e.target.files); e.target.value = ''; }});
const dz = document.getElementById('up-dropzone');
dz.addEventListener('dragover', e => {{ e.preventDefault(); dz.classList.add('dragover'); }});
dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
dz.addEventListener('drop', e => {{ e.preventDefault(); dz.classList.remove('dragover'); addFiles(e.dataTransfer.files); }});

async function createTorrent() {{
  if (!stagedFiles.length) {{ window.showToast('Choose at least one file first', true); return; }}
  const btn = document.getElementById('btn-create-torrent');
  const stEl = document.getElementById('up-st-status');
  btn.disabled = true;
  stEl.textContent = 'Hashing...';
  try {{
    const filesPayload = [];
    for (const f of stagedFiles) {{
      const b64 = await new Promise(resolve => {{
        const r = new FileReader();
        r.onload = () => resolve(String(r.result || '').split(',')[1] || '');
        r.readAsDataURL(f);
      }});
      filesPayload.push({{ name: f.name, content_b64: b64 }});
    }}
    const res = await api('action', {{
      action: 'create_torrent',
      name: (document.getElementById('up-name').value || '').trim(),
      category: document.getElementById('up-cat').value,
      piece_size: Number(document.getElementById('up-piece').value || 0),
      private: document.getElementById('up-private').checked,
      auto_seed: document.getElementById('up-seed').checked,
      trackers: (document.getElementById('up-trackers').value || '').trim(),
      files: filesPayload
    }});
    if (res.ok) {{
      window.showToast('Torrent created and published');
      clearStaged();
      loadUploads();
    }} else {{
      window.showToast(res.error || 'Failed to create torrent', true);
    }}
  }} finally {{
    btn.disabled = false;
    stEl.textContent = 'Ready';
  }}
}}

async function loadUploads() {{
  const q = (document.getElementById('up-search').value || '').trim();
  const sort = document.getElementById('up-sort').value;
  const res = await api('action', {{ action: 'get_uploads', query: q, regex: true, sort, page: upPage, page_size: 15 }});
  const items = res.items || [];
  const total = res.total || items.length;
  const totalPages = res.total_pages || 1;
  document.getElementById('up-st-count').textContent = total;
  const sumBytes = items.reduce((a, b) => a + Number(b.total_size || b.size || 0), 0);
  document.getElementById('up-st-size').textContent = fmtBytes(res.total_bytes || sumBytes);

  const box = document.getElementById('up-list');
  if (!items.length) {{
    box.innerHTML = '<div class="empty">No published torrents yet.</div>';
    document.getElementById('up-pager').hidden = true;
    return;
  }}
  box.innerHTML = items.map(it => {{
    const id = it.id || it.info_hash || '';
    const checked = upSel.has(id) ? 'checked' : '';
    return `
      <div class="list-item">
        <div class="list-main">
          <input type="checkbox" ${{checked}} onchange="toggleUpSel('${{esc(id)}}', this.checked)">
          <div style="min-width:0;flex:1">
            <div class="list-name">${{esc(it.name || 'Untitled')}}</div>
            <div class="list-meta mono">${{fmtBytes(it.total_size || it.size || 0)}} · ${{esc(it.category || 'Default')}} · ${{window.kyokoFmtTime(it.created_at)}}</div>
          </div>
        </div>
        <div class="cluster">
          ${{it.magnet ? `<button class="btn sm" type="button" onclick="kyokoCopyPath(${{JSON.stringify(it.magnet)}})">Copy Magnet</button>` : ''}}
          <button class="btn sm danger" type="button" onclick="deleteUpload('${{esc(id)}}')">Delete</button>
        </div>
      </div>`;
  }}).join('');

  const pager = document.getElementById('up-pager');
  pager.hidden = totalPages <= 1;
  if (!pager.hidden) {{
    document.getElementById('up-pinfo').textContent = 'Page ' + upPage + ' of ' + totalPages;
    document.getElementById('up-prev').disabled = upPage <= 1;
    document.getElementById('up-next').disabled = upPage >= totalPages;
  }}
}}

function toggleUpSel(id, on) {{
  if (on) upSel.add(id); else upSel.delete(id);
  document.getElementById('up-bulk').hidden = upSel.size === 0;
  document.getElementById('up-bulk-cnt').textContent = upSel.size + ' selected';
}}
async function deleteUpload(id) {{
  const r = await api('action', {{ action: 'delete_upload', id }});
  if (r.ok) {{ upSel.delete(id); loadUploads(); window.showToast('Deleted upload'); }}
  else window.showToast(r.error || 'Delete failed', true);
}}
async function bulkDeleteUploads() {{
  if (!upSel.size) return;
  const r = await api('action', {{ action: 'bulk_delete_uploads', ids: Array.from(upSel) }});
  if (r.ok) {{ upSel.clear(); document.getElementById('up-bulk').hidden = true; loadUploads(); window.showToast('Deleted selected uploads'); }}
  else window.showToast(r.error || 'Bulk delete failed', true);
}}
loadUploads();
"""
    return _shell("Upload & Seed", "upload", body, script, default_theme=theme, time_format=t_fmt, page_cls="wide", surface_app=True)

