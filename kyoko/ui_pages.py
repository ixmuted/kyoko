# kyoko/ui_pages.py — Full-page Upload, History, Settings (30+ Advanced & 10-Tier Security), Help, Privacy, Terms, and 404

import json
import html as html_lib
from kyoko.config import CONFIG
from kyoko.ui_tokens import (
    FONT_LINKS,
    FAVICON_TAG,
    BASE_CSS,
    THEME_INIT_SCRIPT,
    THEME_TOGGLE_SCRIPT,
    render_topbar,
    render_footer,
    render_home_footer,
    icon,
)

PAGES_CSS = """
.page-head {
  display: flex; align-items: flex-end; justify-content: space-between;
  gap: 16px; flex-wrap: wrap;
  padding-bottom: 18px; margin-bottom: 20px;
  border-bottom: 1px solid var(--border-subtle);
}
.page-title {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 30px; font-weight: 500; line-height: 1.15;
  margin: 0 0 6px; display: inline-flex; align-items: center; gap: 11px;
}
.page-sub { margin: 0; font-size: 13.5px; color: var(--fg-3); max-width: 740px; }
.head-actions { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

/* Settings 2-column full-page layout with aligned buttons */
.settings-layout {
  display: grid; grid-template-columns: 264px minmax(0, 1fr);
  gap: 24px; align-items: start;
}
.settings-nav {
  position: sticky; top: 76px;
  display: flex; flex-direction: column; gap: 4px;
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  border-radius: 13px; padding: 10px;
}
.s-nav-btn {
  display: flex; align-items: center; gap: 9px;
  width: 100%; height: 38px; padding: 0 12px; border-radius: 8px;
  border: 1px solid transparent; background: transparent;
  color: var(--fg-3); font-family: inherit; font-size: 13px; font-weight: 500;
  cursor: pointer; text-align: left; transition: all 140ms ease;
}
.s-nav-btn:hover { color: var(--fg); background: var(--surface-1); }
.s-nav-btn.active { color: var(--fg); background: var(--surface-1); border-color: var(--border-medium); }
.settings-main { display: flex; flex-direction: column; gap: 18px; min-width: 0; }
.s-section {
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  border-radius: 16px; padding: 26px 28px; transition: border-color 160ms ease, box-shadow 180ms ease;
}
.s-section:hover { border-color: var(--border-medium); }
.s-sec-head {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; flex-wrap: wrap;
  margin-bottom: 18px; padding-bottom: 12px;
  border-bottom: 1px solid var(--border-subtle);
}
.s-sec-title {
  font-family: 'Newsreader', Georgia, serif;
  font-size: 20px; font-weight: 500; margin: 0;
  display: inline-flex; align-items: center; gap: 9px;
}
.s-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px 20px; align-items: start; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.field.full { grid-column: 1 / -1; }
.field-label { font-size: 13px; font-weight: 500; color: var(--fg-2); display: inline-flex; align-items: center; gap: 6px; }
.field-hint { font-size: 11.5px; color: var(--fg-3); line-height: 1.45; }
.input-row { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.input-row .input { flex: 1; min-width: 180px; }

.save-bar {
  position: fixed; left: 50%; bottom: 22px; z-index: 70;
  transform: translateX(-50%) translateY(90px);
  background: var(--surface-0); border: 1px solid var(--accent-border);
  border-radius: 13px; padding: 10px 16px; box-shadow: var(--shadow-lg);
  display: flex; align-items: center; gap: 14px;
  opacity: 0; pointer-events: none;
  transition: transform 180ms cubic-bezier(.2,.8,.2,1), opacity 160ms ease;
}
.save-bar.visible { transform: translateX(-50%) translateY(0); opacity: 1; pointer-events: auto; }

/* Folder / File Browser Modal */
.dir-path {
  font-family: 'JetBrains Mono', monospace; font-size: 12px;
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  border-radius: 8px; padding: 8px 11px; color: var(--fg-2);
  overflow-wrap: anywhere; margin-bottom: 12px;
}
.dir-list { display: flex; flex-direction: column; gap: 5px; max-height: 310px; overflow-y: auto; }
.dir-item {
  display: flex; align-items: center; justify-content: space-between; gap: 9px;
  padding: 9px 12px; border-radius: 8px;
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  color: var(--fg-2); font-size: 13px; cursor: pointer;
  transition: border-color 120ms ease, background-color 120ms ease;
}
.dir-item:hover { border-color: var(--accent-border); background: var(--surface-1); color: var(--fg); }
.dir-item-l { display: inline-flex; align-items: center; gap: 9px; min-width: 0; overflow-wrap: anywhere; }

/* Upload Dropzone & Result */
.upload-grid { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(0, 1fr); gap: 20px; align-items: start; }
.dropzone {
  border: 1.5px dashed var(--border-strong); border-radius: 14px;
  background: var(--bg-side); padding: 28px 20px; text-align: center;
  cursor: pointer; transition: border-color 150ms ease, background-color 150ms ease;
}
.dropzone:hover, .dropzone.dragover { border-color: var(--accent); background: var(--accent-tint); }

/* History */
.hist-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 16px; }
.hist-left { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; min-width: 240px; }
.hist-list { display: flex; flex-direction: column; gap: 10px; }
.hist-card {
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  border-radius: 12px; padding: 14px 16px;
  display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  overflow: visible; position: relative;
  transition: border-color 140ms ease;
}
.hist-card:hover { border-color: var(--border-medium); }
.hist-info { min-width: 0; flex: 1; }
.hist-name { font-size: 14px; font-weight: 600; color: var(--fg); overflow-wrap: anywhere; word-break: break-word; }
.hist-meta { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; margin-top: 6px; font-size: 12px; color: var(--fg-3); }
.hist-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

/* Docs & Security Cards */
.doc-tabs { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-bottom: 18px; }
.s-pill {
  height: 30px; padding: 0 11px; border-radius: 999px;
  font-size: 12px; font-weight: 500; cursor: pointer;
  background: var(--surface-1); color: var(--fg-3);
  border: 1px solid var(--border-subtle);
  display: inline-flex; align-items: center; gap: 5px; transition: all 140ms ease;
}
.s-pill:hover { color: var(--fg); border-color: var(--border-medium); }
.s-pill.active { background: var(--accent-tint); color: var(--accent); border-color: var(--accent-border); }
.doc-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; align-items: stretch; }
.doc-grid.two { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.doc-card {
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  border-radius: 13px; padding: 18px 20px; display: flex; flex-direction: column; gap: 9px;
  transition: border-color 150ms ease, transform 150ms ease, box-shadow 150ms ease;
}
.doc-card:hover { border-color: var(--accent-border); transform: translateY(-2px); box-shadow: var(--shadow-sm); }
.doc-card-head { display: flex; align-items: center; gap: 10px; }
.doc-ico {
  width: 34px; height: 34px; border-radius: 9px; flex-shrink: 0;
  background: var(--accent-tint); color: var(--accent); border: 1px solid var(--accent-border);
  display: inline-flex; align-items: center; justify-content: center;
}
.doc-card h3 { margin: 0; font-size: 15px; font-weight: 600; color: var(--fg); }
.doc-card p { margin: 0; font-size: 13px; color: var(--fg-3); line-height: 1.55; }
.code-box {
  background: var(--bg-side); border: 1px solid var(--border-medium);
  border-radius: 10px; padding: 12px 14px;
  font-family: 'JetBrains Mono', monospace; font-size: 12.5px; color: var(--fg-2);
  overflow-x: auto; display: flex; align-items: center; justify-content: space-between; gap: 10px;
}
.code-box pre { margin: 0; white-space: pre-wrap; word-break: break-all; }

.err-wrap { min-height: 62vh; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; gap: 14px; }
.err-code { font-family: 'Newsreader', Georgia, serif; font-size: 84px; font-weight: 500; line-height: 1; color: var(--accent); margin: 0; }

@media (max-width: 980px) {
  .settings-layout, .upload-grid { grid-template-columns: 1fr; }
  .settings-nav { position: static; flex-direction: row; overflow-x: auto; }
  .s-nav-btn { width: auto; white-space: nowrap; }
  .doc-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 680px) {
  .s-grid, .doc-grid, .doc-grid.two { grid-template-columns: 1fr; }
}
"""


def _shell(title, active, body_html, extra_script="", default_theme="dark", time_format="12h"):
    return f"""<!doctype html>
<html lang="en" data-theme="{default_theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html_lib.escape(title)}</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}{PAGES_CSS}</style>
<script>{THEME_INIT_SCRIPT}</script>
</head>
<body>
{render_topbar(active=active, standalone=True)}
<main class="page">
{body_html}
</main>
{render_footer(standalone=True)}
<div class="toast" id="toast"></div>
<script>
window.KYOKO_TIME_FORMAT = {json.dumps(str(time_format or "12h"))};
try {{ localStorage.setItem('kyoko-time-format', window.KYOKO_TIME_FORMAT); }} catch (e) {{}}
{THEME_TOGGLE_SCRIPT}
function esc(s) {{
  return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));
}}
function toast(msg, isErr) {{
  const el = document.getElementById('toast');
  if (!el) return;
  el.innerHTML = (isErr ? {json.dumps(icon("alert", "ico-sm"))} : {json.dumps(icon("check", "ico-sm"))}) + '<span>' + esc(msg) + '</span>';
  el.classList.toggle('err', !!isErr);
  el.classList.add('show');
  clearTimeout(window._tt);
  window._tt = setTimeout(() => el.classList.remove('show'), 3200);
}}
{extra_script}
</script>
</body>
</html>"""


def render_upload_page(manager, port, token):
    s = dict(manager.settings)
    theme = s.get("theme", "dark")
    tf = s.get("time_format", "12h")
    default_trackers = "\n".join((manager.trackers[:10] if getattr(manager, "trackers", None) else CONFIG["FALLBACK_TRACKERS"][:8]))

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">{icon("upload_cloud", "ico-xl")}<span>Upload &amp; Create Torrent</span></h1>
    <p class="page-sub">Package any local file or folder into a standards-compliant <code class="mono">.torrent</code> + Magnet URI with public trackers and start seeding immediately.</p>
  </div>
</div>

<div class="upload-grid">
  <section class="s-section">
    <div class="s-sec-head">
      <h2 class="s-sec-title">{icon("layers", "ico-lg")}<span>Source &amp; Metadata</span></h2>
    </div>
    <div class="s-grid">
      <div class="field full">
        <div class="dropzone" id="up-drop" onclick="document.getElementById('up-file').click()">
          <div style="color:var(--accent);margin-bottom:8px">{icon("upload_cloud", "ico-xl")}</div>
          <div style="font-weight:600;margin-bottom:4px">Drop files here or click to select</div>
          <div class="field-hint" id="up-file-label">Or choose any local path/folder below without copying files</div>
          <input type="file" id="up-file" multiple class="hidden" onchange="onPickedUploadFiles(this.files)">
        </div>
      </div>

      <div class="field full">
        <label class="field-label" for="up-path">{icon("folder", "ico-sm")}Local File or Folder Path</label>
        <div class="input-row">
          <input id="up-path" class="input mono" placeholder="/path/to/file_or_folder">
          <button class="btn" type="button" onclick="openUploadPicker()">{icon("folder_open", "ico-sm")}<span>Browse</span></button>
        </div>
      </div>

      <div class="field">
        <label class="field-label" for="up-name">Torrent Display Name (optional)</label>
        <input id="up-name" class="input" placeholder="Defaults to file/folder name">
      </div>

      <div class="field">
        <label class="field-label" for="up-piece">Piece Size</label>
        <select id="up-piece" class="select">
          <option value="0">Auto (Recommended)</option>
          <option value="262144">256 KB</option>
          <option value="524288">512 KB</option>
          <option value="1048576">1 MB</option>
          <option value="4194304">4 MB</option>
        </select>
      </div>

      <div class="field full">
        <label class="field-label" for="up-trackers">{icon("globe", "ico-sm")}Public Trackers (one per line)</label>
        <textarea id="up-trackers" class="textarea" rows="4">{html_lib.escape(default_trackers)}</textarea>
      </div>

      <div class="field full">
        <label class="field-label" for="up-comment">Comment (optional)</label>
        <input id="up-comment" class="input" placeholder="Description, checksums, or license note">
      </div>

      <div class="field">
        <label class="switch"><input type="checkbox" id="up-private"><span class="switch-track"></span><span>Private torrent (disable DHT/PEX)</span></label>
      </div>
      <div class="field">
        <label class="switch"><input type="checkbox" id="up-seed" checked><span class="switch-track"></span><span>Start seeding in queue immediately</span></label>
      </div>

      <div class="field full" style="display:flex;flex-direction:row;justify-content:flex-end;gap:10px;margin-top:4px">
        <button class="btn btn-primary" id="btn-create-tor" type="button" onclick="createTorrent()">{icon("upload_cloud", "ico-sm")}<span>Create &amp; Package Torrent</span></button>
      </div>
    </div>
  </section>

  <section class="s-section" id="up-result-card">
    <div class="s-sec-head">
      <h2 class="s-sec-title">{icon("link", "ico-lg")}<span>Generated Output</span></h2>
    </div>
    <div id="up-output" style="color:var(--fg-3);font-size:13px">
      Select a file or folder and click <strong>Create &amp; Package Torrent</strong> to generate a downloadable <code class="mono">.torrent</code> file, SHA-1 info-hash, and shareable Magnet URI.
    </div>
  </section>
</div>

<section class="s-section" style="margin-top:20px" id="saved-uploads-sec">
  <div class="s-sec-head" style="flex-wrap:wrap;gap:10px">
    <div>
      <h2 class="s-sec-title">{icon("archive", "ico-lg")}<span>Saved Uploads &amp; Created Torrents</span></h2>
      <div class="save-path-hint" id="up-storage-hint">Deduplicated by SHA-256 (zero duplicate copies). Also synced to History.</div>
    </div>
    <div class="search-field" style="width:260px">
      {icon("search", "ico s-ico")}
      <input id="up-search" class="input" type="search" placeholder="" aria-label="Search saved uploads" oninput="onUpSearchInput()">
      <button class="regex-btn" id="up-regex" type="button" title="Toggle regex" onclick="toggleUpRegex()">.*</button>
    </div>
  </div>
  <div id="up-loading" class="hidden"></div>
  <div id="up-saved-list" style="display:flex;flex-direction:column;gap:10px"></div>
  <div class="pagination hidden" id="up-pager" style="margin-top:12px">
    <span id="up-page-info"></span>
    <div class="page-btns">
      <button class="btn btn-sm" id="up-prev" type="button" onclick="loadUploads(upPage-1)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
      <button class="btn btn-sm" id="up-next" type="button" onclick="loadUploads(upPage+1)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
    </div>
  </div>
</section>

<div class="bulk-float" id="up-bulk-bar">
  <span class="bulk-cnt" id="up-bulk-cnt">0 selected</span>
  <button class="btn btn-sm btn-ghost" type="button" onclick="selectAllUploads()">Select Visible</button>
  <button class="btn btn-sm btn-primary" type="button" onclick="zipSelectedUploads()">{icon("archive", "ico-sm")}<span>Zip &amp; Save</span></button>
  <button class="btn btn-sm btn-danger" type="button" onclick="bulkDeleteUploads()">{icon("trash", "ico-sm")}<span>Delete Selected</span></button>
  <button class="btn btn-sm btn-ghost" type="button" onclick="clearUpSel()">Clear</button>
</div>

<!-- Local File & Folder Picker Modal -->
<div class="modal-backdrop" id="up-modal" onclick="if(event.target===this) closeUploadPicker()">
  <div class="modal-box">
    <div class="modal-head">
      <h3 class="modal-title">{icon("folder_open", "ico-lg")}<span>Select File or Folder</span></h3>
      <button class="icon-btn sm" type="button" onclick="closeUploadPicker()" aria-label="Close">{icon("x")}</button>
    </div>
    <div class="modal-body">
      <div class="dir-path" id="up-cur">--</div>
      <div class="input-row" style="margin-bottom:10px">
        <button class="btn btn-sm" id="up-up-btn" type="button" onclick="browseUploadDir(upParent)">{icon("arrow_up", "ico-sm")}<span>Parent</span></button>
        <button class="btn btn-sm btn-primary" type="button" onclick="selectUploadPath(upCurrent)">{icon("check", "ico-sm")}<span>Use This Folder</span></button>
      </div>
      <div class="dir-list" id="up-dir-list"></div>
    </div>
  </div>
</div>
"""

    script = f"""
const API_TOKEN = {json.dumps(str(token))};
let pickedFiles = [];
let upCurrent = '';
let upParent = '';

async function api(ep, body) {{
  const res = await fetch('/api/' + ep, {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(body || {{}})
  }});
  return await res.json();
}}

function onPickedUploadFiles(files) {{
  pickedFiles = Array.from(files || []);
  document.getElementById('up-file-label').textContent = pickedFiles.length
    ? (pickedFiles.length + ' file(s) staged: ' + pickedFiles.map(f => f.name).join(', '))
    : 'Or choose any local path/folder below';
}}

const dz = document.getElementById('up-drop');
dz.addEventListener('dragover', e => {{ e.preventDefault(); dz.classList.add('dragover'); }});
dz.addEventListener('dragleave', () => dz.classList.remove('dragover'));
dz.addEventListener('drop', e => {{ e.preventDefault(); dz.classList.remove('dragover'); onPickedUploadFiles(e.dataTransfer.files); }});

async function openUploadPicker() {{
  document.getElementById('up-modal').classList.add('open');
  await browseUploadDir(document.getElementById('up-path').value.trim());
}}
function closeUploadPicker() {{ document.getElementById('up-modal').classList.remove('open'); }}
function selectUploadPath(p) {{ document.getElementById('up-path').value = p; pickedFiles = []; closeUploadPicker(); }}

async function browseUploadDir(path) {{
  const res = await api('action', {{ action: 'browse_dir', path: path || '', include_files: true }});
  if (!res.ok) {{ toast(res.error || 'Cannot read folder', true); return; }}
  upCurrent = res.current || '';
  upParent = res.parent || '';
  document.getElementById('up-cur').textContent = upCurrent;
  document.getElementById('up-up-btn').disabled = !upParent || upParent === upCurrent;
  const dirs = (res.dirs || []).map(d => `<div class="dir-item" onclick="browseUploadDir(${{JSON.stringify(d.path)}})"><span class="dir-item-l">{icon("folder", "ico-sm")}<span>${{esc(d.name)}}</span></span><span class="pill">Folder</span></div>`);
  const files = (res.files || []).map(f => `<div class="dir-item" onclick="selectUploadPath(${{JSON.stringify(f.path)}})"><span class="dir-item-l">{icon("file_text", "ico-sm")}<span>${{esc(f.name)}}</span></span><span class="mono" style="font-size:11.5px;color:var(--fg-3)">${{esc(f.size_h)}}</span></div>`);
  document.getElementById('up-dir-list').innerHTML = dirs.concat(files).join('') || '<div class="field-hint">Empty directory</div>';
}}

async function createTorrent() {{
  const out = document.getElementById('up-output');
  out.innerHTML = searchDotsHtml('Hashing pieces & building .torrent');
  const uploads = [];
  for (const f of pickedFiles) {{
    const b64 = await new Promise((resolve) => {{
      const r = new FileReader();
      r.onload = () => resolve(String(r.result || '').split(',')[1] || '');
      r.readAsDataURL(f);
    }});
    uploads.push({{ name: f.name, content_b64: b64 }});
  }}
  const res = await api('action', {{
    action: 'create_torrent',
    path: document.getElementById('up-path').value.trim(),
    files: uploads.length ? uploads : null,
    name: document.getElementById('up-name').value.trim(),
    trackers: document.getElementById('up-trackers').value,
    comment: document.getElementById('up-comment').value.trim(),
    piece_length: Number(document.getElementById('up-piece').value || 0),
    private: document.getElementById('up-private').checked,
    auto_seed: document.getElementById('up-seed').checked
  }});
  if (!res.ok) {{
    out.innerHTML = '<div style="color:var(--error)">' + esc(res.error || 'Failed to build torrent') + '</div>';
    toast(res.error || 'Failed to build torrent', true);
    return;
  }}
  toast('Torrent created successfully');
  out.innerHTML = `
    <div style="display:flex;flex-direction:column;gap:12px">
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">
        <span class="pill pill-success">${{esc(res.total_size_h)}}</span>
        <span class="pill">${{res.file_count}} file(s)</span>
        <span class="pill">${{res.piece_count}} pieces</span>
        ${{res.seeding_queued ? '<span class="pill pill-accent">Queued for seeding</span>' : ''}}
      </div>
      <div class="field">
        <span class="field-label">Info Hash (SHA-1)</span>
        <div class="code-box"><pre>${{esc(res.info_hash)}}</pre><button class="icon-btn sm" type="button" onclick="copyStr(${{JSON.stringify(res.info_hash)}})">{icon("copy", "ico-sm")}</button></div>
      </div>
      <div class="field">
        <span class="field-label">Magnet URI</span>
        <div class="code-box"><pre style="max-height:110px;overflow:auto">${{esc(res.magnet)}}</pre><button class="icon-btn sm" type="button" onclick="copyStr(${{JSON.stringify(res.magnet)}})">{icon("copy", "ico-sm")}</button></div>
      </div>
      <div style="display:flex;gap:8px;flex-wrap:wrap">
        <a class="btn btn-primary btn-sm" href="${{esc(res.download_url)}}">{icon("download", "ico-sm")}<span>Download .torrent</span></a>
        <button class="btn btn-sm" type="button" onclick="copyStr(${{JSON.stringify(res.magnet)}})">{icon("copy", "ico-sm")}<span>Copy Magnet</span></button>
      </div>
    </div>`;
  loadUploads(1);
  if (window.kyokoNotify) kyokoNotify('KYOKO Torrent Created', res.name || 'Torrent ready', 'upload');
}}

async function copyStr(s) {{
  try {{ await navigator.clipboard.writeText(s); toast('Copied to clipboard'); }}
  catch (e) {{ toast('Copy failed', true); }}
}}

window.KYOKO_TOKEN = API_TOKEN;
let upPage = 1, upTotalPages = 1, upRegex = false, upDebounce = null;
const upSel = new Set();
const UP_ICO = {{
  kebab: {json.dumps(icon("more_vertical", "ico"))},
  saveDevice: {json.dumps(icon("save_device", "ico-sm"))},
  folderOpen: {json.dumps(icon("folder_open", "ico-sm"))},
  copy: {json.dumps(icon("copy", "ico-sm"))},
  scanShield: {json.dumps(icon("scan_shield", "ico-sm"))},
  trash: {json.dumps(icon("trash", "ico-sm"))},
}};

function toggleUpRegex() {{
  upRegex = !upRegex;
  document.getElementById('up-regex').classList.toggle('active', upRegex);
  loadUploads(1);
}}
function onUpSearchInput() {{
  clearTimeout(upDebounce);
  document.getElementById('up-loading').classList.remove('hidden');
  document.getElementById('up-loading').innerHTML = searchDotsHtml('Searching uploads');
  upDebounce = setTimeout(() => loadUploads(1), 160);
}}
function syncUpBulk() {{
  const bar = document.getElementById('up-bulk-bar');
  document.getElementById('up-bulk-cnt').textContent = upSel.size + ' selected';
  bar.classList.toggle('show', upSel.size > 0);
}}
function toggleUpSel(id, checked) {{
  if (checked) upSel.add(String(id)); else upSel.delete(String(id));
  syncUpBulk();
}}
function selectAllUploads() {{
  document.querySelectorAll('.up-chk').forEach(c => {{ c.checked = true; upSel.add(String(c.value)); }});
  syncUpBulk();
}}
function clearUpSel() {{
  upSel.clear();
  document.querySelectorAll('.up-chk').forEach(c => c.checked = false);
  syncUpBulk();
}}
window.kyokoToggleSelectAll = selectAllUploads;

async function loadUploads(page) {{
  upPage = Math.max(1, page || 1);
  const q = (document.getElementById('up-search')?.value || '').trim();
  const res = await api('action', {{ action: 'get_uploads', query: q, page: upPage, page_size: 12, regex: upRegex }});
  document.getElementById('up-loading').classList.add('hidden');
  if (!res.ok) {{ toast(res.error || 'Failed to load uploads', true); return; }}
  if (res.uploads_dir) {{
    document.getElementById('up-storage-hint').textContent = 'Saved in: ' + res.uploads_dir + ' | .torrents: ' + (res.torrents_dir || '') + ' (SHA-256 deduplicated)';
  }}
  const items = res.items || [];
  upTotalPages = res.total_pages || 1;
  const box = document.getElementById('up-saved-list');
  if (!items.length) {{
    box.innerHTML = '<div style="padding:22px;text-align:center;color:var(--fg-3);font-size:13px">No saved uploads yet. Package a file or folder above to see it here.</div>';
    document.getElementById('up-pager').classList.add('hidden');
    return;
  }}
  box.innerHTML = items.map(u => `
    <article class="hist-card">
      <input type="checkbox" class="sel-chk up-chk" value="${{u.id}}" ${{upSel.has(String(u.id)) ? 'checked' : ''}} onchange="toggleUpSel('${{u.id}}', this.checked)" aria-label="Select upload">
      ${{window.kyokoThumbHtml ? kyokoThumbHtml(u.name, 'Uploads', u.source_path || '') : ''}}
      <div class="hist-info" style="min-width:0;flex:1">
        <div class="hist-name">${{esc(u.name)}}</div>
        <div class="hist-meta">
          <span class="pill pill-success">Uploaded</span>
          <span class="mono">${{esc(u.size_h || '0 B')}}</span>
          <span>${{esc(fmtTimestamp(u.created_at))}}</span>
        </div>
        <div class="save-path-hint" title="${{esc(u.source_path || '')}}">Source: ${{esc(u.source_path || '--')}}</div>
      </div>
      <div class="hist-actions">
        <a class="btn btn-sm" href="${{esc(u.download_url || '#')}}" download>${{UP_ICO.saveDevice}}<span>.torrent</span></a>
        <div class="kebab-wrap">
          <button class="icon-btn sm" type="button" onclick="toggleKebab(this, event)" aria-label="Actions">${{UP_ICO.kebab}}</button>
          <div class="kebab-menu" onclick="event.stopPropagation()">
            <a class="kebab-item" href="${{esc(u.download_url || '#')}}" download onclick="closeAllPopovers()">${{UP_ICO.saveDevice}}<span>Save .torrent to Device</span></a>
            ${{u.source_path ? `<button class="kebab-item" type="button" onclick="closeAllPopovers();saveUpSourceToDevice(${{JSON.stringify(u.source_path)}}, ${{JSON.stringify(u.name || 'upload')}})">${{UP_ICO.saveDevice}}<span>Save File to Device</span></button>` : ''}}
            ${{u.source_path ? `<button class="kebab-item" type="button" onclick="closeAllPopovers();kyokoCopyPath(${{JSON.stringify(u.source_path)}})">${{UP_ICO.copy}}<span>Copy Path</span></button>` : ''}}
            <button class="kebab-item" type="button" onclick="closeAllPopovers();openUpFolder(${{JSON.stringify(u.source_path || '')}})">${{UP_ICO.folderOpen}}<span>Open in Folder</span></button>
            <button class="kebab-item" type="button" onclick="closeAllPopovers();copyStr(${{JSON.stringify(u.magnet || '')}})">${{UP_ICO.copy}}<span>Copy Magnet</span></button>
            <button class="kebab-item" type="button" onclick="closeAllPopovers();scanUpFile(${{JSON.stringify(u.source_path || '')}})">${{UP_ICO.scanShield}}<span>SHA-512 &amp; Malware Scan</span></button>
            <div class="kebab-div"></div>
            <button class="kebab-item danger" type="button" onclick="closeAllPopovers();deleteUploadItem('${{u.id}}')">${{UP_ICO.trash}}<span>Delete Saved Upload</span></button>
          </div>
        </div>
      </div>
    </article>`).join('');
  const pager = document.getElementById('up-pager');
  if ((res.total || 0) > 0 && upTotalPages > 1) {{
    pager.classList.remove('hidden');
    document.getElementById('up-page-info').textContent = 'Page ' + upPage + ' of ' + upTotalPages;
    document.getElementById('up-prev').disabled = upPage <= 1;
    document.getElementById('up-next').disabled = upPage >= upTotalPages;
  }} else pager.classList.add('hidden');
}}

async function saveUpSourceToDevice(srcPath, name) {{
  toast('Preparing file for download...');
  const res = await api('action', {{ action: 'zip_items', paths: [srcPath], archive_name: (name || 'upload') + '.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    toast((res.zipped ? 'Saving archive ' : 'Streaming direct file ') + (res.filename || 'download'));
  }} else {{
    toast(res.error || 'Source file not found on disk', true);
  }}
}}
async function openUpFolder(p) {{
  const res = await api('action', {{ action: 'open_in_folder', path: p }});
  if (res.ok) toast(res.opened ? ('Opened ' + res.folder) : ('Path: ' + res.folder));
  else toast(res.error || 'Folder not found', true);
}}
async function scanUpFile(p) {{
  const res = await api('action', {{ action: 'scan_item', path: p }});
  if (!res.ok) {{ toast(res.error || 'Scan failed', true); return; }}
  toast((res.safe ? 'CLEAN' : ('RISK: ' + String(res.risk).toUpperCase())) + ' | SHA-512: ' + (res.sha512 || '').slice(0, 20) + '...', !res.safe);
}}
async function deleteUploadItem(id) {{
  if (!confirm('Delete this saved upload and its .torrent file?')) return;
  const res = await api('action', {{ action: 'delete_upload', upload_id: id, delete_file: true }});
  if (res.ok) {{ upSel.delete(String(id)); syncUpBulk(); toast('Saved upload deleted'); loadUploads(upPage); }}
  else toast(res.error || 'Delete failed', true);
}}
async function bulkDeleteUploads() {{
  if (!upSel.size || !confirm('Delete ' + upSel.size + ' selected upload(s) and their .torrent files?')) return;
  const res = await api('action', {{ action: 'bulk_delete_uploads', upload_ids: Array.from(upSel), delete_files: true }});
  if (res.ok) {{ clearUpSel(); toast('Deleted ' + (res.removed || 0) + ' upload(s)'); loadUploads(1); }}
  else toast(res.error || 'Bulk delete failed', true);
}}
async function zipSelectedUploads() {{
  if (!upSel.size) return;
  const res = await api('action', {{ action: 'zip_items', history_ids: Array.from(upSel), archive_name: 'kyoko_uploads.zip' }});
  if (res.ok && res.url) {{ window.location.href = res.url + '&token=' + encodeURIComponent(API_TOKEN); toast('Saving ' + res.filename); }}
  else toast(res.error || 'Zip failed', true);
}}

if (window.kyokoAttachSearchHistory) kyokoAttachSearchHistory(document.getElementById('up-search'), 'uploads', () => loadUploads(1));
loadUploads(1);
"""
    return _shell("KYOKO — Upload", "upload", body, script, default_theme=theme, time_format=tf)


def render_history_page(port, token, default_theme="dark", time_format="12h"):
    cats = CONFIG.get("CATEGORIES") or ["Default", "Movies", "TV", "Anime", "Music", "Games", "Software", "Books", "Other"]
    cat_opts = '<option value="all">All categories</option>' + "".join(f'<option value="{c}">{c}</option>' for c in cats)

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">{icon("history", "ico-xl")}<span>Transfer History</span></h1>
    <p class="page-sub">Search with regex, lazy-scroll through past transfers, reveal files in folder, or prune by custom date &amp; time range.</p>
  </div>
  <div class="head-actions">
    <button class="btn btn-sm hidden" id="btn-range-del" type="button" onclick="openRangeModal()">{icon("calendar", "ico-sm")}<span>Delete Time Range</span></button>
    <button class="btn btn-sm btn-danger hidden" id="btn-clear-hist" type="button" onclick="clearHistory()">{icon("trash", "ico-sm")}<span>Delete Entire History</span></button>
  </div>
</div>

<div class="hist-bar">
  <div class="hist-left">
    <div class="search-field">
      {icon("search", "ico s-ico")}
      <input id="h-search" class="input" type="search" placeholder="" aria-label="Search history" oninput="onHistSearchInput()">
      <button class="regex-btn" id="h-regex" type="button" title="Toggle regex" onclick="toggleHistRegex()">.*</button>
    </div>
    <select id="h-cat" class="select" onchange="loadHistory(1,false)">{cat_opts}</select>
    <select id="h-status" class="select" onchange="loadHistory(1,false)">
      <option value="all">All statuses</option>
      <option value="complete">Completed</option>
      <option value="removed">Removed</option>
      <option value="error">Error</option>
    </select>
  </div>
  <span id="h-total" class="pill mono">0 entries</span>
</div>

<section id="hist-list" class="hist-list"></section>
<div id="h-sentinel" class="hidden" style="min-height:36px;display:flex;align-items:center;justify-content:center"></div>

<div class="pagination hidden" id="h-pager">
  <span id="h-page-info"></span>
  <div class="page-btns">
    <button class="btn btn-sm" id="h-prev" type="button" onclick="loadHistory(curPage-1,false)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
    <button class="btn btn-sm" id="h-next" type="button" onclick="loadHistory(curPage+1,false)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
  </div>
</div>

<!-- Custom Date/Time Range Delete Modal -->
<div class="bulk-float" id="h-bulk-bar">
  <span class="bulk-cnt" id="h-bulk-cnt">0 selected</span>
  <button class="btn btn-sm btn-ghost" type="button" onclick="selectAllHist()">Select Visible</button>
  <button class="btn btn-sm btn-primary" type="button" onclick="zipSelectedHist()">{icon("archive", "ico-sm")}<span>Zip &amp; Save</span></button>
  <button class="btn btn-sm btn-danger" type="button" onclick="bulkDeleteHist()">{icon("trash", "ico-sm")}<span>Delete Selected</span></button>
  <button class="btn btn-sm btn-ghost" type="button" onclick="clearHistSel()">Clear</button>
</div>
<div class="modal-backdrop" id="range-modal" onclick="if(event.target===this) closeRangeModal()">
  <div class="modal-box">
    <div class="modal-head">
      <h3 class="modal-title">{icon("calendar", "ico-lg")}<span>Delete History by Date &amp; Time</span></h3>
      <button class="icon-btn sm" type="button" onclick="closeRangeModal()" aria-label="Close">{icon("x")}</button>
    </div>
    <div class="modal-body">
      <div class="s-grid">
        <div class="field">
          <label class="field-label" for="r-start">From (Date &amp; Time)</label>
          <input id="r-start" class="input mono" type="datetime-local">
        </div>
        <div class="field">
          <label class="field-label" for="r-end">To (Date &amp; Time)</label>
          <input id="r-end" class="input mono" type="datetime-local">
        </div>
      </div>
      <p class="field-hint" style="margin-top:12px">All history entries recorded within this timestamp window will be permanently removed.</p>
    </div>
    <div class="modal-foot">
      <button class="btn btn-sm" type="button" onclick="closeRangeModal()">Cancel</button>
      <button class="btn btn-sm btn-danger" type="button" onclick="submitRangeDelete()">{icon("trash", "ico-sm")}<span>Delete Matching Entries</span></button>
    </div>
  </div>
</div>
"""

    script = f"""
const API_TOKEN = {json.dumps(str(token))};
const ICO = {{
  play: {json.dumps(icon("play", "ico-sm"))},
  eye: {json.dumps(icon("eye", "ico-sm"))},
  folderOpen: {json.dumps(icon("folder_open", "ico-sm"))},
  copy: {json.dumps(icon("copy", "ico-sm"))},
  trash: {json.dumps(icon("trash", "ico-sm"))},
  tag: {json.dumps(icon("tag", "ico-sm"))},
  kebab: {json.dumps(icon("more_vertical", "ico"))},
  saveDevice: {json.dumps(icon("save_device", "ico-sm"))},
  scanShield: {json.dumps(icon("scan_shield", "ico-sm"))},
  history: {json.dumps(icon("history", "ico-xl"))}
}};
let curPage = 1;
let totalPages = 1;
let histLoading = false;
let histRegex = false;
let debTimer = null;

async function api(ep, body) {{
  const res = await fetch('/api/' + ep, {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(body || {{}})
  }});
  return await res.json();
}}

function toggleHistRegex() {{
  histRegex = !histRegex;
  document.getElementById('h-regex').classList.toggle('active', histRegex);
  const histSel = new Set();
window.KYOKO_TOKEN = TOKEN;
function syncHistBulkBar() {{
  const bar = document.getElementById('h-bulk-bar');
  if (!bar) return;
  document.getElementById('h-bulk-cnt').textContent = histSel.size + ' selected';
  bar.classList.toggle('show', histSel.size > 0);
}}
function toggleHistSel(id, checked) {{
  if (checked) histSel.add(String(id)); else histSel.delete(String(id));
  syncHistBulkBar();
}}
function selectAllHist() {{
  document.querySelectorAll('.h-chk').forEach(c => {{ c.checked = true; histSel.add(String(c.value)); }});
  syncHistBulkBar();
}}
function clearHistSel() {{
  histSel.clear();
  document.querySelectorAll('.h-chk').forEach(c => c.checked = false);
  syncHistBulkBar();
}}
window.kyokoToggleSelectAll = selectAllHist;
async function saveHistToDevice(id) {{
  toast('Preparing file for download...');
  const res = await api('action', {{ action: 'zip_items', history_ids: [id], archive_name: 'kyoko_history_' + id + '.zip' }});
  if (res.ok && res.url) {{
    window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN);
    toast((res.zipped ? 'Saving archive ' : 'Streaming direct file ') + (res.filename || 'download'));
  }} else {{
    toast(res.error || 'File no longer on disk', true);
  }}
}}
async function zipSelectedHist() {{
  if (!histSel.size) return;
  toast('Zipping ' + histSel.size + ' selected item(s)...');
  const res = await api('action', {{ action: 'zip_items', history_ids: Array.from(histSel), archive_name: 'kyoko_history_bundle.zip' }});
  if (res.ok && res.url) {{ window.location.href = res.url + '&token=' + encodeURIComponent(TOKEN); toast('Saving ' + res.filename + ' (' + (res.files_count || 0) + ' files)'); }}
  else toast(res.error || 'No accessible files found on disk', true);
}}
async function bulkDeleteHist() {{
  if (!histSel.size || !confirm('Delete ' + histSel.size + ' selected history entries?')) return;
  const res = await api('action', {{ action: 'bulk_delete_history', entry_ids: Array.from(histSel) }});
  if (res.ok) {{ clearHistSel(); toast('Deleted ' + (res.removed || 0) + ' entries'); loadHistory(1, false); }}
  else toast(res.error || 'Bulk delete failed', true);
}}
async function scanHistSecurity(id) {{
  toast('Scanning SHA-512 & malware signatures...');
  const res = await api('action', {{ action: 'scan_item', history_id: id }});
  if (!res.ok) {{ toast(res.error || 'File not found on disk', true); return; }}
  toast((res.safe ? 'CLEAN' : ('RISK: ' + String(res.risk).toUpperCase())) + ' | SHA-512: ' + (res.sha512 || '').slice(0, 20) + '...', !res.safe);
}}
if (window.kyokoAttachSearchHistory) kyokoAttachSearchHistory(document.getElementById('h-search'), 'history', () => loadHistory(1, false));
loadHistory(1, false);
}}

function onHistSearchInput() {{
  const box = document.getElementById('hist-list');
  box.innerHTML = searchDotsHtml('Searching history');
  clearTimeout(debTimer);
  debTimer = setTimeout(() => loadHistory(1, false), 170);
}}

async function loadHistory(page, append) {{
  if (histLoading) return;
  histLoading = true;
  curPage = Math.max(1, page || 1);
  const box = document.getElementById('hist-list');
  const sent = document.getElementById('h-sentinel');
  if (!append) box.innerHTML = searchDotsHtml('Loading history');
  else {{ sent.innerHTML = searchDotsHtml('Loading more'); sent.classList.remove('hidden'); }}

  try {{
    const res = await api('action', {{
      action: 'get_history',
      query: document.getElementById('h-search').value.trim(),
      category: document.getElementById('h-cat').value,
      status: document.getElementById('h-status').value,
      regex: histRegex,
      page: curPage,
      page_size: 15
    }});
    if (!res.ok) {{
      toast(res.error || 'Invalid query', true);
      box.innerHTML = '<div class="card" style="padding:24px;color:var(--error)">' + esc(res.error || 'Error') + '</div>';
      document.getElementById('h-pager').classList.add('hidden');
      return;
    }}
    const items = res.items || [];
    const total = res.total || 0;
    totalPages = res.total_pages || 1;

    document.getElementById('h-total').textContent = total + ' entries';
    document.getElementById('btn-clear-hist').classList.toggle('hidden', total === 0);
    document.getElementById('btn-range-del').classList.toggle('hidden', total === 0);

    if (!append && !items.length) {{
      box.innerHTML = '<div class="card" style="padding:36px;text-align:center;color:var(--fg-3)">' + ICO.history + '<h3 style="margin:10px 0 4px;color:var(--fg)">No history entries</h3><p style="margin:0;font-size:13px">Completed and removed transfers will appear here automatically.</p></div>';
      document.getElementById('h-pager').classList.add('hidden');
      sent.classList.add('hidden');
      return;
    }}

    const html = items.map(e => {{
      const stCls = e.status === 'complete' ? 'pill-success' : (e.status === 'error' ? 'pill-error' : 'pill');
      const hasMag = !!(e.magnet && e.magnet.trim());
      const savePath = e.save_path || e.save_dir || '';
      return `
        <article class="hist-card" data-hid="${{e.id}}">
          <input type="checkbox" class="sel-chk h-chk" value="${{e.id}}" ${{histSel.has(String(e.id)) ? 'checked' : ''}} onchange="toggleHistSel('${{e.id}}', this.checked)" aria-label="Select history item">
          ${{window.kyokoThumbHtml ? kyokoThumbHtml(e.name, e.category, savePath) : ''}}
          <div class="hist-info" style="min-width:0;flex:1">
            <div class="hist-name">${{esc(e.name)}}</div>
            ${{savePath ? `<div class="save-path-hint" title="${{esc(savePath)}}">Saved in: ${{esc(savePath)}}</div>` : ''}}
            <div class="hist-meta">
              <span class="pill ${{stCls}}">${{esc(e.status || 'saved')}}</span>
              <span class="pill meta-extra">${{ICO.tag}}${{esc(e.category || 'Default')}}</span>
              <span class="mono">${{esc(e.size_h || '0 B')}}</span>
              <span>${{esc(fmtTimestamp(e.finished_at || e.added_at))}}</span>
            </div>
          </div>
          <div class="hist-actions">
            ${{hasMag ? `<button class="btn btn-sm" type="button" onclick="redownload(${{JSON.stringify(e.magnet)}}, ${{JSON.stringify(e.category || 'Default')}})">${{ICO.play}}<span>Re-download</span></button>` : ''}}
            <div class="kebab-wrap">
              <button class="icon-btn sm" type="button" onclick="toggleKebab(this, event)" title="Actions" aria-label="Actions">${{ICO.kebab}}</button>
              <div class="kebab-menu" onclick="event.stopPropagation()">
                ${{(window.kyokoShouldShowSaveBtn ? window.kyokoShouldShowSaveBtn() : true) ? `<button class="kebab-item" type="button" onclick="closeAllPopovers();saveHistToDevice('${{e.id}}')">${{ICO.saveDevice}}<span>${{window.kyokoSaveBtnLabel ? window.kyokoSaveBtnLabel() : 'Save to Device'}}</span></button>` : ''}}
                ${{savePath ? `<button class="kebab-item" type="button" onclick="closeAllPopovers();kyokoCopyPath(${{JSON.stringify(savePath)}})">${{ICO.copy}}<span>Copy Path</span></button>` : ''}}
                <button class="kebab-item" type="button" onclick="closeAllPopovers();scanHistSecurity('${{e.id}}')">${{ICO.scanShield}}<span>SHA-512 &amp; Malware Scan</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();viewHistFile(${{JSON.stringify(savePath)}})">${{ICO.eye}}<span>View File</span></button>
                <button class="kebab-item" type="button" onclick="closeAllPopovers();openHistFolder(${{JSON.stringify(savePath)}})">${{ICO.folderOpen}}<span>Open in Folder</span></button>
                ${{hasMag ? `<button class="kebab-item" type="button" onclick="closeAllPopovers();copyMagnet(${{JSON.stringify(e.magnet)}})">${{ICO.copy}}<span>Copy Magnet</span></button>` : ''}}
                <div class="kebab-div"></div>
                <button class="kebab-item danger" type="button" onclick="closeAllPopovers();delEntry('${{e.id}}')">${{ICO.trash}}<span>Delete Entry</span></button>
              </div>
            </div>
          </div>
        </article>`;
    }}).join('');

    if (append) box.insertAdjacentHTML('beforeend', html);
    else box.innerHTML = html;

    const pager = document.getElementById('h-pager');
    if (total > 0 && totalPages > 1) {{
      pager.classList.remove('hidden');
      document.getElementById('h-page-info').textContent = 'Page ' + curPage + ' of ' + totalPages;
      document.getElementById('h-prev').disabled = curPage <= 1;
      document.getElementById('h-next').disabled = curPage >= totalPages;
    }} else {{
      pager.classList.add('hidden');
    }}
    const hasMore = curPage < totalPages;
    sent.innerHTML = hasMore ? searchDotsHtml('Scroll for more') : '';
    sent.classList.toggle('hidden', !hasMore);
  }} finally {{
    histLoading = false;
  }}
}}

async function viewHistFile(p) {{
  const res = await api('action', {{ action: 'open_in_folder', path: p }});
  if (res.ok && res.download_url) window.open(res.download_url, '_blank');
  else if (res.ok) toast('Folder path: ' + res.folder);
  else toast(res.error || 'File no longer exists on disk', true);
}}
async function openHistFolder(p) {{
  const res = await api('action', {{ action: 'open_in_folder', path: p }});
  if (res.ok) toast(res.opened ? ('Opened ' + res.folder) : ('Path: ' + res.folder));
  else toast(res.error || 'Could not open folder', true);
}}
async function redownload(mag, cat) {{
  const res = await api('add', {{ text: mag, category: cat }});
  toast(res.ok ? 'Re-queued transfer' : (res.error || 'Failed'), !res.ok);
}}
async function copyMagnet(mag) {{
  try {{ await navigator.clipboard.writeText(mag); toast('Magnet copied'); }}
  catch (e) {{ toast('Clipboard unavailable', true); }}
}}
async function delEntry(id) {{
  await api('action', {{ action: 'delete_history', entry_id: id }});
  toast('Entry deleted');
  loadHistory(curPage, false);
}}
async function clearHistory() {{
  if (!confirm('Delete your entire transfer history?')) return;
  await api('action', {{ action: 'clear_history' }});
  toast('Entire history deleted');
  loadHistory(1, false);
}}
function openRangeModal() {{ document.getElementById('range-modal').classList.add('open'); }}
function closeRangeModal() {{ document.getElementById('range-modal').classList.remove('open'); }}
async function submitRangeDelete() {{
  const sVal = document.getElementById('r-start').value;
  const eVal = document.getElementById('r-end').value;
  if (!sVal && !eVal) {{ toast('Pick a start or end date/time', true); return; }}
  const sTs = sVal ? Math.floor(new Date(sVal).getTime() / 1000) : 0;
  const eTs = eVal ? Math.floor(new Date(eVal).getTime() / 1000) : Math.floor(Date.now() / 1000);
  const res = await api('action', {{ action: 'delete_history_range', start_ts: sTs, end_ts: eTs }});
  if (res.ok) {{
    closeRangeModal();
    toast('Deleted ' + (res.removed || 0) + ' matching entry(s)');
    loadHistory(1, false);
  }} else toast(res.error || 'Delete failed', true);
}}

(function initLazyHist() {{
  const sent = document.getElementById('h-sentinel');
  if (!sent || !('IntersectionObserver' in window)) return;
  new IntersectionObserver((entries) => {{
    if (entries[0].isIntersecting && curPage < totalPages && !histLoading) loadHistory(curPage + 1, true);
  }}, {{ threshold: 0.15 }}).observe(sent);
}})();

loadHistory(1, false);
"""
    return _shell("KYOKO — History", "history", body, script, default_theme=default_theme, time_format=time_format)


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    theme = s.get("theme", "dark")
    tf = s.get("time_format", "12h")
    dev_on = bool(s.get("developer_mode", False))
    auto_cat_json = json.dumps(s.get("auto_cat_rules") or [], indent=2)
    custom_urls = s.get("custom_search_urls") or []
    rss_feeds = s.get("rss_feeds") or []

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">{icon("settings", "ico-xl")}<span>Settings</span></h1>
    <p class="page-sub">Configure downloads, 12h/24h timestamps, 10-tier security, LAN device allowlists, and 30+ advanced engine parameters.</p>
  </div>
  <div class="head-actions">
    <div class="search-field" style="width:260px">
      {icon("search", "ico s-ico")}
      <input id="set-search" class="input" type="search" placeholder="" aria-label="Search settings" oninput="filterSettings()">
      <button class="regex-btn" id="set-regex" type="button" title="Toggle regex" onclick="toggleSetRegex()">.*</button>
    </div>
    <div class="seg-tabs" id="settings-complexity-toggle" style="margin:0;padding:3px" role="group" aria-label="Settings mode">
      <button class="seg-tab active" type="button" id="mode-btn-standard" onclick="setSettingsMode('standard')">{icon("sliders", "ico-sm")}<span>Standard</span></button>
      <button class="seg-tab" type="button" id="mode-btn-advanced" onclick="setSettingsMode('advanced')">{icon("code", "ico-sm")}<span>Advanced</span></button>
    </div>
    <button class="btn btn-sm btn-danger" type="button" onclick="openDangerConfirm('reset')">{icon("rotate_ccw", "ico-sm")}<span>Reset Settings</span></button>
  </div>
</div>

<div class="seg-tabs" id="set-mode-tabs" role="tablist">
  <button class="seg-tab active" type="button" data-tab="normal" onclick="switchSettingsTab('normal', this)">{icon("sliders", "ico-sm")}<span>Normal Settings</span></button>
  <button class="seg-tab" type="button" data-tab="notifications" onclick="switchSettingsTab('notifications', this)">{icon("bell", "ico-sm")}<span>Notifications</span></button>
  <button class="seg-tab" type="button" data-tab="shortcuts" onclick="switchSettingsTab('shortcuts', this)">{icon("keyboard", "ico-sm")}<span>Keyboard Shortcuts</span></button>
  <button class="seg-tab adv-only" type="button" data-tab="advanced" data-adv="1" onclick="switchSettingsTab('advanced', this)">{icon("shield", "ico-sm")}<span>Advanced &amp; Security</span></button>
</div>
<div class="settings-layout">
  <aside class="settings-nav" aria-label="Settings sections">
    <button class="s-nav-btn active" onclick="scrollToSec('sec-general', this)">{icon("folder")}<span>General &amp; Storage</span></button>
    <button class="s-nav-btn" onclick="scrollToSec('sec-packaging', this)">{icon("archive")}<span>Display &amp; ZIP</span></button>
    <button class="s-nav-btn" onclick="scrollToSec('sec-speed', this)">{icon("gauge")}<span>Speed &amp; Queue</span></button>
    <button class="s-nav-btn adv-only" data-adv="1" onclick="scrollToSec('sec-auto', this)">{icon("rss")}<span>Automation &amp; RSS</span></button>
    <button class="s-nav-btn" onclick="switchSettingsTab('normal');scrollToSec('sec-danger', this)">{icon("trash")}<span>Data &amp; Reset</span></button>
    <button class="s-nav-btn" onclick="switchSettingsTab('notifications');scrollToSec('sec-notifications', this)">{icon("bell")}<span>Notifications</span></button>
    <button class="s-nav-btn" onclick="switchSettingsTab('shortcuts');scrollToSec('sec-shortcuts', this)">{icon("keyboard")}<span>Shortcuts</span></button>
    <button class="s-nav-btn adv-only" data-adv="1" onclick="switchSettingsTab('advanced');scrollToSec('sec-dev-toggle', this)">{icon("code")}<span>Advanced &amp; Security</span></button>
  </aside>

  <div class="settings-main">
    <!-- General & Storage -->
    <section class="s-section" id="sec-general">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("folder", "ico-lg")}<span>General &amp; Storage</span></h2>
      </div>
      <div class="s-grid">
        <div class="field full" data-k="download directory folder path save location">
          <label class="field-label" for="s-dir">{icon("folder", "ico-sm")}Download Directory</label>
          <div class="input-row">
            <input id="s-dir" class="input mono" value="{html_lib.escape(str(s.get('download_dir', CONFIG['WORK_DIR'])))}">
            <button class="btn" type="button" onclick="openFolderPicker()">{icon("folder_plus", "ico-sm")}<span>Browse</span></button>
          </div>
          <span class="field-hint">Type any path manually or click Browse to navigate and create folders interactively.</span>
        </div>

        <div class="field" data-k="theme dark light appearance">
          <label class="field-label" for="s-theme">{icon("sun", "ico-sm")}Theme</label>
          <select id="s-theme" class="select">
            <option value="dark" {"selected" if theme == "dark" else ""}>Dark Charcoal</option>
            <option value="light" {"selected" if theme == "light" else ""}>Warm Light</option>
          </select>
        </div>

        <div class="field" data-k="timestamp time format 12h 24h clock">
          <label class="field-label" for="s-tf">{icon("clock", "ico-sm")}Timestamp Format</label>
          <select id="s-tf" class="select">
            <option value="12h" {"selected" if tf != "24h" else ""}>12-hour (AM / PM)</option>
            <option value="24h" {"selected" if tf == "24h" else ""}>24-hour (Military)</option>
          </select>
        </div>

        <div class="field" data-k="extension landing page default route">
          <label class="field-label" for="s-ext-page">{icon("home", "ico-sm")}Extension Landing Page</label>
          <select id="s-ext-page" class="select">
            <option value="/" {"selected" if s.get("ext_landing_page") == "/" else ""}>Home (/)</option>
            <option value="/upload" {"selected" if s.get("ext_landing_page") == "/upload" else ""}>Upload (/upload)</option>
            <option value="/history" {"selected" if s.get("ext_landing_page") == "/history" else ""}>History (/history)</option>
            <option value="/settings" {"selected" if s.get("ext_landing_page") == "/settings" else ""}>Settings (/settings)</option>
          </select>
        </div>

        <div class="field" data-k="default sort order queue">
          <label class="field-label" for="s-sort">{icon("sort", "ico-sm")}Default Queue Sort</label>
          <select id="s-sort" class="select">
            <option value="added_desc" {"selected" if s.get("default_sort") in ("added_desc", "newest") else ""}>Newest first</option>
            <option value="speed" {"selected" if s.get("default_sort") == "speed" else ""}>Highest speed</option>
            <option value="progress" {"selected" if s.get("default_sort") == "progress" else ""}>Progress</option>
            <option value="size" {"selected" if s.get("default_sort") == "size" else ""}>Largest size</option>
            <option value="name" {"selected" if s.get("default_sort") == "name" else ""}>Alphabetical</option>
          </select>
        </div>

        <div class="field" data-k="notifications desktop alert complete">
          <label class="switch"><input type="checkbox" id="s-notify" {"checked" if s.get("notify_on_complete") else ""} onchange="maybeRequestNotify(this.checked)"><span class="switch-track"></span><span>Desktop completion notifications</span></label>
        </div>
        <div class="field" data-k="sequential download stream">
          <label class="switch"><input type="checkbox" id="s-seq" {"checked" if s.get("sequential") else ""}><span class="switch-track"></span><span>Sequential piece download by default</span></label>
        </div>
      </div>
    </section>

    <!-- Speed & Queue -->
    <section class="s-section" id="sec-packaging">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("archive", "ico-lg")}<span>Display Density, ZIP Packaging &amp; Deduplication</span></h2>
        <span class="pill">Customizable</span>
      </div>
      <div class="s-grid">
        <div class="field" data-k="card detail density minimal clean balanced detailed home history upload ui">
          <label class="field-label" for="s-card-density">Card Detail Density (Home, History, Upload)</label>
          <select id="s-card-density" class="input">
            <option value="minimal" {"selected" if s.get("card_detail_level") == "minimal" else ""}>Minimal — Clean (Title, status &amp; progress only)</option>
            <option value="balanced" {"selected" if s.get("card_detail_level", "balanced") == "balanced" else ""}>Balanced — Default (Compact metadata, path hidden)</option>
            <option value="detailed" {"selected" if s.get("card_detail_level") == "detailed" else ""}>Detailed — Full Info (Paths, speeds, peers, ETA &amp; ratio)</option>
          </select>
        </div>
        <div class="field" data-k="save to device zip packaging mode direct single multi never always">
          <label class="field-label" for="s-save-zip-mode">Save to Device Packaging / ZIP Mode</label>
          <select id="s-save-zip-mode" class="input">
            <option value="multi_only" {"selected" if s.get("save_device_zip_mode", "multi_only") == "multi_only" else ""}>Smart Auto — Single file streams directly, Multi-file = ZIP</option>
            <option value="always_zip" {"selected" if s.get("save_device_zip_mode") == "always_zip" else ""}>Always ZIP — Package every Save to Device as .zip</option>
            <option value="never_zip" {"selected" if s.get("save_device_zip_mode") == "never_zip" else ""}>Never ZIP — Direct files only; open Inspector for folders</option>
          </select>
        </div>
        <div class="field" data-k="zip compression level store fast balanced maximum speed cpu">
          <label class="field-label" for="s-zip-comp">ZIP Compression Level</label>
          <select id="s-zip-comp" class="input">
            <option value="store" {"selected" if s.get("zip_compression_level", "store") == "store" else ""}>Store (0 — Fastest, zero CPU, best for video/archives)</option>
            <option value="fast" {"selected" if s.get("zip_compression_level") == "fast" else ""}>Fast (Level 1)</option>
            <option value="balanced" {"selected" if s.get("zip_compression_level") == "balanced" else ""}>Balanced (Level 6)</option>
            <option value="max" {"selected" if s.get("zip_compression_level") == "max" else ""}>Maximum (Level 9 — Smallest archive size)</option>
          </select>
        </div>
        <div class="field" data-k="save to device button visibility localhost remote colab hide">
          <label class="field-label" for="s-save-btn-mode">"Save to Device" Button Visibility</label>
          <select id="s-save-btn-mode" class="input">
            <option value="auto" {"selected" if s.get("show_save_to_device_btn", "auto") == "auto" else ""}>Auto ("Save Copy to Browser" locally, "Save to Device" remotely)</option>
            <option value="remote_only" {"selected" if s.get("show_save_to_device_btn") == "remote_only" else ""}>Remote / Colab Only (Hide on localhost; files already save to disk)</option>
            <option value="always" {"selected" if s.get("show_save_to_device_btn") == "always" else ""}>Always Show</option>
          </select>
        </div>
        <div class="field full" data-k="show saved in path on cards copy path kebab">
          <label class="switch"><input type="checkbox" id="s-show-path" {"checked" if s.get("show_saved_path_on_cards", False) else ""}><span class="switch-track"></span><span>Show "Saved in:" path directly on cards (Copy Path is always in the Kebab menu)</span></label>
        </div>
        <div class="field full" data-k="auto delete temp temporary zips zero disk duplication cleanup">
          <label class="switch"><input type="checkbox" id="s-auto-clean-zip" {"checked" if s.get("auto_cleanup_temp_zips", True) else ""}><span class="switch-track"></span><span>Auto-delete temporary ZIP archives immediately after browser download finishes (Zero disk duplication)</span></label>
        </div>
        <div class="field full" data-k="deduplicate downloads skip duplicate info hash already on disk">
          <label class="switch"><input type="checkbox" id="s-dedupe-dl" {"checked" if s.get("dedupe_downloads", True) else ""}><span class="switch-track"></span><span>Deduplicate downloads (Skip re-downloading torrents already completed &amp; present on disk)</span></label>
        </div>
      </div>
    </section>

<section class="s-section" id="sec-speed">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("gauge", "ico-lg")}<span>Speed &amp; Alternative Limits</span></h2>
      </div>
      <div class="toggle-pair">
        <label class="toggle-row" data-k="alt speed active turtle mode limit">
          <input type="checkbox" id="s-alt-enabled" {"checked" if s.get("alt_speed_enabled") else ""}>
          <span><strong>Alt-Speed Active</strong><small>Apply alternative download/upload speed limits right now.</small></span>
        </label>
        <label class="toggle-row" data-k="daily alt speed bandwidth scheduler">
          <input type="checkbox" id="s-alt-sched" {"checked" if s.get("alt_schedule_enabled") else ""}>
          <span><strong>Enable daily Alt-Speed bandwidth scheduler</strong><small>Automatically switch to Alt-Speed during scheduled hours.</small></span>
        </label>
      </div>
      <div class="s-grid">
        <div class="field" data-k="max parallel concurrent downloads queue">
          <label class="field-label" for="s-parallel">Max Concurrent Downloads (1-16)</label>
          <input id="s-parallel" class="input mono" type="number" min="1" max="16" value="{int(s.get('max_parallel', 4))}">
        </div>
        <div class="field" data-k="global download speed limit throttle">
          <label class="field-label" for="s-dl">Global Download Limit (0 = Unlimited)</label>
          <input id="s-dl" class="input mono" value="{html_lib.escape(str(s.get('dl_limit', '0')))}">
        </div>
        <div class="field" data-k="global upload speed limit throttle">
          <label class="field-label" for="s-ul">Global Upload Limit (0 = Unlimited)</label>
          <input id="s-ul" class="input mono" value="{html_lib.escape(str(s.get('ul_limit', '0')))}">
        </div>
        <div class="field" data-k="alternative alt download limit">
          <label class="field-label" for="s-alt-dl">Alt-Speed Download Limit</label>
          <input id="s-alt-dl" class="input mono" value="{html_lib.escape(str(s.get('alt_dl_limit', '2M')))}">
        </div>
        <div class="field" data-k="alternative alt upload limit">
          <label class="field-label" for="s-alt-ul">Alt-Speed Upload Limit</label>
          <input id="s-alt-ul" class="input mono" value="{html_lib.escape(str(s.get('alt_ul_limit', '512K')))}">
        </div>
        <div class="field" data-k="seed ratio share limit">
          <label class="field-label" for="s-ratio">Seed Ratio Limit (0 = No seeding)</label>
          <input id="s-ratio" class="input mono" type="number" step="0.1" min="0" value="{float(s.get('seed_ratio', 0.0))}">
        </div>
      </div>
    </section>

    <!-- Automation & RSS -->
    <section class="s-section" id="sec-auto">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("rss", "ico-lg")}<span>Automation &amp; RSS</span></h2>
        <button class="btn btn-sm" type="button" onclick="pollRssNow()">{icon("refresh", "ico-sm")}<span>Poll RSS Now</span></button>
      </div>
      <div class="s-grid">
        <div class="field full" data-k="auto categorization rules keywords tags">
          <label class="field-label" for="s-autocat">{icon("tag", "ico-sm")}Auto-Categorization Rules (JSON)</label>
          <textarea id="s-autocat" class="textarea" rows="4">{html_lib.escape(auto_cat_json)}</textarea>
        </div>
        <div class="field full" data-k="rss feed subscription auto download">
          <label class="field-label">{icon("rss", "ico-sm")}RSS Feed Subscriptions</label>
          <div class="input-row">
            <input id="rss-name" class="input" placeholder="Feed name">
            <input id="rss-url" class="input mono" placeholder="https://example.com/feed.xml">
            <input id="rss-pat" class="input mono" placeholder="Regex filter (optional)">
            <button class="btn btn-primary btn-sm" type="button" onclick="addRss()">{icon("plus", "ico-sm")}<span>Add Feed</span></button>
          </div>
          <div id="rss-list" style="display:flex;flex-direction:column;gap:6px;margin-top:8px"></div>
        </div>
      </div>
    </section>

    <!-- Developer / Advanced Gate -->
        <!-- Notifications -->
        <!-- Data Management & Reset (Type-to-Confirm) -->
    <section class="s-section" id="sec-danger">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("trash", "ico-lg")}<span>Data Management &amp; Reset</span></h2>
        <span class="pill pill-error">Protected</span>
      </div>
      <div class="s-grid">
        <div class="field full" data-k="reset settings factory defaults confirm type">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding:12px 14px;border:1px solid var(--border);border-radius:10px;background:var(--bg-2)">
            <div>
              <div style="font-weight:600;font-size:13.5px">Reset All Settings to Defaults</div>
              <div style="font-size:12px;color:var(--fg-3);margin-top:2px">Restores all KYOKO preferences, speed limits, density, and ZIP packaging back to factory defaults. Requires typing <code>RESET SETTINGS</code>.</div>
            </div>
            <button class="btn btn-sm btn-danger" type="button" onclick="openDangerConfirm('reset')">{icon("rotate_ccw", "ico-sm")}<span>Reset Settings</span></button>
          </div>
        </div>
        <div class="field full" data-k="delete all user data wipe history uploads search logs traces confirm type">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;padding:12px 14px;border:1px solid rgba(239,68,68,.35);border-radius:10px;background:rgba(239,68,68,.06)">
            <div>
              <div style="font-weight:600;font-size:13.5px;color:#f87171">Delete All User Data</div>
              <div style="font-size:12px;color:var(--fg-3);margin-top:2px">Permanently deletes transfer history, search history, saved uploads, temp ZIP archives, and session logs (your completed downloads in your Download Folder stay untouched). Requires typing <code>DELETE USER DATA</code>.</div>
            </div>
            <button class="btn btn-sm btn-danger" type="button" onclick="openDangerConfirm('delete_data')">{icon("trash", "ico-sm")}<span>Delete User Data</span></button>
          </div>
        </div>
      </div>
    </section>

    <section class="s-section hidden" id="sec-notifications" data-tab-group="notifications">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("bell", "ico-lg")}<span>Notifications &amp; Alerts</span></h2>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn btn-sm" type="button" onclick="requestDesktopNotif()">{icon("bell", "ico-sm")}<span>Enable &amp; Test Desktop Alert</span></button>
          <button class="btn btn-sm" type="button" onclick="kyokoPlayChime()">{icon("volume", "ico-sm")}<span>Test Chime</span></button>
        </div>
      </div>
      <div class="s-grid">
        <label class="toggle-row" data-k="desktop browser notification permission alert">
          <input type="checkbox" id="s-notify-desktop" {"checked" if s.get("notify_browser_desktop") else ""}>
          <span><strong>Browser Desktop Notifications</strong><small>Show native OS alerts when downloads finish or error.</small></span>
        </label>
        <label class="toggle-row" data-k="sound audio chime notification alert">
          <input type="checkbox" id="s-notify-sound" {"checked" if s.get("notify_sound") else ""}>
          <span><strong>Audio Completion Chime</strong><small>Play a gentle Web Audio chime on completion (zero external files).</small></span>
        </label>
        <label class="toggle-row" data-k="notify download error alert">
          <input type="checkbox" id="s-notify-err" {"checked" if s.get("notify_on_error", True) else ""}>
          <span><strong>Notify on Transfer Errors</strong><small>Alert immediately if a transfer encounters an error.</small></span>
        </label>
        <label class="toggle-row" data-k="notify upload torrent created">
          <input type="checkbox" id="s-notify-upload" {"checked" if s.get("notify_on_upload", True) else ""}>
          <span><strong>Notify on Torrent Created</strong><small>Show confirmation when /upload finishes building a .torrent.</small></span>
        </label>
      </div>
    </section>

    <!-- Customizable Keyboard Shortcuts -->
    <section class="s-section hidden" id="sec-shortcuts" data-tab-group="shortcuts">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("keyboard", "ico-lg")}<span>Keyboard Shortcuts</span></h2>
        <div style="display:flex;gap:8px;flex-wrap:wrap">
          <button class="btn btn-sm" type="button" onclick="resetShortcuts()">{icon("rotate_ccw", "ico-sm")}<span>Reset Defaults</span></button>
          <button class="btn btn-sm btn-primary" type="button" onclick="saveShortcuts()">{icon("save", "ico-sm")}<span>Save Shortcuts</span></button>
        </div>
      </div>
      <p class="field-hint" style="margin:0 0 12px">Click <strong>Record</strong> on any action and press your preferred key or combo. Persisted to disk &amp; browser.</p>
      <div id="shortcuts-list" class="s-grid"></div>
    </section>

    <section class="s-section" id="sec-dev-toggle">
      <div class="s-sec-head" style="margin-bottom:0;padding-bottom:0;border-bottom:none">
        <div>
          <h2 class="s-sec-title">{icon("shield", "ico-lg")}<span>Developer Options, 10-Tier Security &amp; 30+ Advanced Settings</span></h2>
          <p class="field-hint" style="margin:4px 0 0">Unlock LAN device allowlists, malware extension guard, generous API rate limits, engine speed tuning, custom search endpoints, and audit logs.</p>
        </div>
        <label class="switch">
          <input type="checkbox" id="s-dev" {"checked" if dev_on else ""} onchange="toggleDevMode(this.checked)">
          <span class="switch-track"></span>
        </label>
      </div>
    </section>

    <!-- Advanced Panel (30+ settings) -->
    <section class="s-section {"" if dev_on else "hidden"}" id="dev-panel">
      <div class="s-sec-head">
        <h2 class="s-sec-title">{icon("wifi", "ico-lg")}<span>10-Tier Security &amp; Cross-Device LAN Access</span></h2>
      </div>
      <div class="s-grid">
        <div class="field full" data-k="lan wifi allow other devices local access security">
          <label class="switch"><input type="checkbox" id="s-lan" {"checked" if s.get("lan_enabled") else ""}><span class="switch-track"></span><span>Allow specific other devices on Wi-Fi / LAN (Disabled = 127.0.0.1 loopback only)</span></label>
          <span class="field-hint">When disabled, KYOKO is invisible to every other device on your Wi-Fi. Restart KYOKO after changing bind mode.</span>
        </div>
        <div class="field" data-k="lan allowed ips cidr allowlist devices">
          <label class="field-label" for="s-lan-ips">Allowed Device IPs / CIDRs (comma-separated)</label>
          <input id="s-lan-ips" class="input mono" value="{html_lib.escape(str(s.get('lan_allowed_ips', '')))}" placeholder="192.168.1.42, 192.168.1.0/24">
        </div>
        <div class="field" data-k="lan share port">
          <label class="field-label" for="s-lan-port">Dedicated Share Port</label>
          <input id="s-lan-port" class="input mono" type="number" min="1024" max="65535" value="{int(s.get('lan_port', 6888))}">
        </div>
        <div class="field" data-k="malware guard executable filter security">
          <label class="switch"><input type="checkbox" id="s-malware" {"checked" if s.get("malware_guard", True) else ""}><span class="switch-track"></span><span>Malware Extension Guard</span></label>
        </div>
        <div class="field" data-k="blocked extensions exe bat ps1">
          <label class="field-label" for="s-blocked-ext">Blocked Dangerous Extensions</label>
          <input id="s-blocked-ext" class="input mono" value="{html_lib.escape(str(s.get('blocked_extensions', '.exe,.bat,.cmd,.scr,.vbs,.ps1,.msi')))}">
        </div>
        <div class="field" data-k="strict origin csrf guard">
          <label class="switch"><input type="checkbox" id="s-origin" {"checked" if s.get("strict_origin_guard", True) else ""}><span class="switch-track"></span><span>Strict Origin CSRF Guard</span></label>
        </div>
        <div class="field" data-k="csp content security policy header">
          <label class="switch"><input type="checkbox" id="s-csp" {"checked" if s.get("csp_strict", True) else ""}><span class="switch-track"></span><span>Strict Content-Security-Policy (CSP)</span></label>
        </div>
        <div class="field" data-k="security audit log">
          <label class="switch"><input type="checkbox" id="s-audit" {"checked" if s.get("security_audit_enabled", True) else ""}><span class="switch-track"></span><span>Write Security Audit Log (~/.kyoko/security.log)</span></label>
        </div>
        <div class="field" data-k="https trackers only">
          <label class="switch"><input type="checkbox" id="s-https-tr" {"checked" if s.get("https_trackers_only") else ""}><span class="switch-track"></span><span>Prefer HTTPS Trackers Only</span></label>
        </div>
        <div class="field" data-k="search rate limit api generous">
          <label class="field-label" for="s-rate-search">Search API Rate Limit (req/min)</label>
          <input id="s-rate-search" class="input mono" type="number" min="10" max="600" value="{int(s.get('search_rate_limit', 60))}">
        </div>
        <div class="field" data-k="general api rate limit">
          <label class="field-label" for="s-rate-api">General API Rate Limit (req/min)</label>
          <input id="s-rate-api" class="input mono" type="number" min="30" max="3000" value="{int(s.get('api_rate_limit', 300))}">
        </div>
      </div>

      <div class="s-sec-head" style="margin-top:24px">
        <h2 class="s-sec-title">{icon("zap", "ico-lg")}<span>Engine Speed, Seeders &amp; Protocol Tuning</span></h2>
      </div>
      <div class="s-grid">
        <div class="field" data-k="disk cache ram mb"><label class="field-label" for="s-cache">Disk Cache (MB)</label><input id="s-cache" class="input mono" type="number" min="8" max="1024" value="{int(s.get('disk_cache_mb', 64))}"></div>
        <div class="field" data-k="max peers connections"><label class="field-label" for="s-peers">Max Peers Per Torrent</label><input id="s-peers" class="input mono" type="number" min="10" max="500" value="{int(s.get('max_peers', 200))}"></div>
        <div class="field" data-k="listen port bt"><label class="field-label" for="s-port">BitTorrent Listen Port</label><input id="s-port" class="input mono" type="number" min="1024" max="65535" value="{int(s.get('bt_port', 6881))}"></div>
        <div class="field" data-k="file allocation falloc prealloc"><label class="field-label" for="s-alloc">File Allocation</label><select id="s-alloc" class="select"><option value="falloc" {"selected" if s.get("file_allocation") == "falloc" else ""}>falloc (Fast)</option><option value="prealloc" {"selected" if s.get("file_allocation") == "prealloc" else ""}>prealloc</option><option value="none" {"selected" if s.get("file_allocation") == "none" else ""}>none</option></select></div>
        <div class="field" data-k="max connections per server"><label class="field-label" for="s-max-conn">Max Connections / Server</label><input id="s-max-conn" class="input mono" type="number" min="1" max="16" value="{int(s.get('max_connections_per_server', 16))}"></div>
        <div class="field" data-k="split count parallel"><label class="field-label" for="s-split">Split Count</label><input id="s-split" class="input mono" type="number" min="1" max="32" value="{int(s.get('split_count', 16))}"></div>
        <div class="field" data-k="min split size"><label class="field-label" for="s-min-split">Min Split Size</label><input id="s-min-split" class="input mono" value="{html_lib.escape(str(s.get('min_split_size', '1M')))}"></div>
        <div class="field" data-k="piece retry wait"><label class="field-label" for="s-retry">Piece Retry Wait (s)</label><input id="s-retry" class="input mono" type="number" min="1" max="60" value="{int(s.get('piece_retry_wait', 2))}"></div>
        <div class="field" data-k="max tries"><label class="field-label" for="s-tries">Max Tries</label><input id="s-tries" class="input mono" type="number" min="1" max="50" value="{int(s.get('max_tries', 8))}"></div>
        <div class="field" data-k="connect timeout"><label class="field-label" for="s-ctimeout">Connect Timeout (s)</label><input id="s-ctimeout" class="input mono" type="number" min="5" max="120" value="{int(s.get('connect_timeout', 15))}"></div>
        <div class="field" data-k="tracker timeout"><label class="field-label" for="s-ttimeout">Tracker Timeout (s)</label><input id="s-ttimeout" class="input mono" type="number" min="5" max="120" value="{int(s.get('tracker_timeout', 15))}"></div>
        <div class="field" data-k="peer speed request limit"><label class="field-label" for="s-peer-speed">Peer Request Speed Threshold</label><input id="s-peer-speed" class="input mono" value="{html_lib.escape(str(s.get('bt_request_peer_speed_limit', '200K')))}"></div>
        <div class="field" data-k="max open files"><label class="field-label" for="s-open-files">BT Max Open Files</label><input id="s-open-files" class="input mono" type="number" min="16" max="2048" value="{int(s.get('bt_max_open_files', 256))}"></div>
        <div class="field" data-k="metadata timeout"><label class="field-label" for="s-meta-to">Magnet Metadata Timeout (s)</label><input id="s-meta-to" class="input mono" type="number" min="15" max="600" value="{int(s.get('bt_metadata_timeout', 90))}"></div>
        <div class="field" data-k="proxy url http socks"><label class="field-label" for="s-proxy">Proxy URL (optional)</label><input id="s-proxy" class="input mono" value="{html_lib.escape(str(s.get('proxy_url', '')))}" placeholder="http://127.0.0.1:8080"></div>
        <div class="field" data-k="network interface bind"><label class="field-label" for="s-iface">Network Interface</label><input id="s-iface" class="input mono" value="{html_lib.escape(str(s.get('net_interface', '')))}" placeholder="Auto"></div>
        <div class="field" data-k="user agent"><label class="field-label" for="s-ua">User Agent</label><input id="s-ua" class="input mono" value="{html_lib.escape(str(s.get('user_agent', 'KYOKO/2.0')))}"></div>
        <div class="field" data-k="seed time minutes"><label class="field-label" for="s-seed-time">Seed Time Limit (min, 0=none)</label><input id="s-seed-time" class="input mono" type="number" min="0" max="10080" value="{int(s.get('seed_time', 0))}"></div>

        <div class="field" data-k="require encryption crypto"><label class="switch"><input type="checkbox" id="s-crypto" {"checked" if s.get("require_crypto") else ""}><span class="switch-track"></span><span>Require BitTorrent Encryption</span></label></div>
        <div class="field" data-k="dht"><label class="switch"><input type="checkbox" id="s-dht" {"checked" if s.get("enable_dht", True) else ""}><span class="switch-track"></span><span>Enable IPv4 DHT</span></label></div>
        <div class="field" data-k="dht6 ipv6"><label class="switch"><input type="checkbox" id="s-dht6" {"checked" if s.get("enable_dht6", True) else ""}><span class="switch-track"></span><span>Enable IPv6 DHT</span></label></div>
        <div class="field" data-k="pex peer exchange"><label class="switch"><input type="checkbox" id="s-pex" {"checked" if s.get("enable_pex", True) else ""}><span class="switch-track"></span><span>Enable Peer Exchange (PEX)</span></label></div>
        <div class="field" data-k="lpd local peer discovery"><label class="switch"><input type="checkbox" id="s-lpd" {"checked" if s.get("enable_lpd", True) else ""}><span class="switch-track"></span><span>Enable Local Peer Discovery (LPD)</span></label></div>
        <div class="field" data-k="auto refresh trackers"><label class="switch"><input type="checkbox" id="s-auto-tr" {"checked" if s.get("auto_refresh_trackers", True) else ""}><span class="switch-track"></span><span>Auto-Refresh High-Seeder Trackers</span></label></div>
        <div class="field" data-k="optimize concurrent downloads"><label class="switch"><input type="checkbox" id="s-opt-conc" {"checked" if s.get("optimize_concurrent_downloads", True) else ""}><span class="switch-track"></span><span>Optimize Concurrent Downloads</span></label></div>
        <div class="field" data-k="save metadata"><label class="switch"><input type="checkbox" id="s-save-meta" {"checked" if s.get("save_metadata", True) else ""}><span class="switch-track"></span><span>Save .torrent Metadata</span></label></div>
        <div class="field" data-k="check integrity hash"><label class="switch"><input type="checkbox" id="s-check-int" {"checked" if s.get("check_integrity") else ""}><span class="switch-track"></span><span>Verify Piece Integrity on Start</span></label></div>
        <div class="field" data-k="first last piece priority"><label class="switch"><input type="checkbox" id="s-flp" {"checked" if s.get("first_last_piece") else ""}><span class="switch-track"></span><span>Prioritize First &amp; Last Pieces</span></label></div>

        <!-- Custom Search URLs -->
        <div class="field full" data-k="custom search url source endpoint api">
          <label class="field-label">{icon("globe", "ico-sm")}Custom Search Endpoints</label>
          <div class="input-row">
            <input id="cs-name" class="input" placeholder="Source label">
            <input id="cs-url" class="input mono" placeholder="https://example.org/search?q={{query}}">
            <button class="btn btn-sm btn-primary" type="button" onclick="addCustomSearch()">{icon("plus", "ico-sm")}<span>Add Source</span></button>
          </div>
          <div id="cs-list" style="display:flex;flex-direction:column;gap:6px;margin-top:8px"></div>
        </div>

        <!-- Backup & Portability -->
        <div class="field full" data-k="export import json backup config">
          <label class="field-label">{icon("file_text", "ico-sm")}Configuration Backup</label>
          <div class="input-row">
            <button class="btn btn-sm" type="button" onclick="exportSettings()">{icon("download", "ico-sm")}<span>Export JSON</span></button>
            <button class="btn btn-sm" type="button" onclick="document.getElementById('import-file').click()">{icon("upload", "ico-sm")}<span>Import JSON</span></button>
            <input type="file" id="import-file" accept=".json" class="hidden" onchange="importSettings(this.files[0])">
          </div>
        </div>

        <!-- 128-Char Token + RSA-2048 SHA-512 + Signed Backup -->
        <div class="field full" data-k="security api token 128 char cookie rotate extension">
          <label class="field-label">{icon("key", "ico-sm")}128-Character Persistent API Token (512-bit Entropy)</label>
          <div class="input-row">
            <input id="api-tok-view" class="input mono" readonly value="{html_lib.escape(str(token))}">
            <button class="btn btn-sm" type="button" onclick="copyToken()">{icon("copy", "ico-sm")}<span>Copy Token</span></button>
            <button class="btn btn-sm btn-danger" type="button" onclick="rotateToken()">{icon("refresh", "ico-sm")}<span>Rotate 128-Char Token</span></button>
          </div>
          <span class="field-hint">Persisted in <code class="mono">~/.kyoko/auth_token</code> (0600) so closing the terminal keeps your session &amp; extension paired.</span>
        </div>

                <!-- Privacy, IP Masking & WebTorrent (OFF by default) -->
        <div class="field full" data-k="privacy mask ip anonymous mode vpn tor socks5 webtorrent webrtc">
          <label class="field-label">{icon("shield", "ico-sm")}Privacy, IP Masking &amp; WebTorrent (Off by Default)</label>
          <div class="toggle-pair">
            <label class="toggle-row">
              <input type="checkbox" id="s-mask-ip" {"checked" if s.get("privacy_mask_ip") else ""}>
              <span><strong>1. IP Masking &amp; Anonymous Mode</strong><small>Routes BitTorrent via your VPN/Tor SOCKS5 proxy, forces RC4 encryption, and strips client fingerprints.</small></span>
            </label>
            <label class="toggle-row">
              <input type="checkbox" id="s-kill-switch" {"checked" if s.get("privacy_kill_switch") else ""}>
              <span><strong>2. Proxy Kill-Switch (Zero-Leak Guard)</strong><small>Blocks starting transfers if IP Masking is ON without a configured SOCKS5/VPN proxy URL.</small></span>
            </label>
          </div>
          <div class="toggle-pair">
            <label class="toggle-row">
              <input type="checkbox" id="s-disable-dht-anon" {"checked" if s.get("disable_dht_anon", True) else ""}>
              <span><strong>3. Disable Public DHT in Anon Mode</strong><small>Prevents publishing your IP &amp; info-hash to public DHT tables when IP Masking is enabled.</small></span>
            </label>
            <label class="toggle-row">
              <input type="checkbox" id="s-ephemeral" {"checked" if s.get("ephemeral_mode") else ""}>
              <span><strong>4. Ephemeral No-Trace Mode</strong><small>Skips saving new search queries &amp; transfer traces to disk until turned off.</small></span>
            </label>
          </div>
          <div class="toggle-pair">
            <label class="toggle-row">
              <input type="checkbox" id="s-doh" {"checked" if s.get("doh_enabled") else ""}>
              <span><strong>5. DNS-over-HTTPS (DoH) Privacy</strong><small>Protects outbound hostname lookups from plaintext ISP DNS snooping.</small></span>
            </label>
            <label class="toggle-row">
              <input type="checkbox" id="s-webtorrent" {"checked" if s.get("webtorrent_enabled") else ""}>
              <span><strong>6. Enable Browser WebTorrent (WebRTC)</strong><small>Allows browser-native WebRTC torrent peers inside the Chrome Extension Workspace.</small></span>
            </label>
          </div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0">
            <button class="btn btn-sm btn-primary" type="button" onclick="exportE2eeVault()">{icon("shield", "ico-sm")}<span>Export E2EE AES-256-GCM Vault</span></button>
            <button class="btn btn-sm btn-danger" type="button" onclick="triggerPanicWipe()">{icon("trash", "ico-sm")}<span>Panic Wipe History &amp; Logs</span></button>
          </div>
          <div class="s-grid" style="margin-top:8px">
            <div class="field">
              <label class="field-label" for="s-tor-proxy">VPN / Tor SOCKS5 or HTTP Proxy URL</label>
              <input id="s-tor-proxy" class="input mono" placeholder="socks5://127.0.0.1:9050" value="{html_lib.escape(str(s.get('tor_socks5_proxy', '')))}">
              <span class="field-hint">Required to mask your public IP from BitTorrent swarm peers.</span>
            </div>
            <div class="field">
              <label class="field-label">Persistent Disk Storage Locations</label>
              <div class="code-box" style="font-size:11px;white-space:pre-wrap">State: {html_lib.escape(str(CONFIG['STATE_DIR']))}
Uploads: {html_lib.escape(str(CONFIG.get('UPLOADS_DIR', '')))}</div>
            </div>
          </div>
        </div>

        <div class="field full" data-k="rsa 2048 sha 512 cryptographic signing key fingerprint malware backup">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
            <label class="field-label">{icon("fingerprint", "ico-sm")}RSA-2048 + SHA-512 Cryptographic Identity</label>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
              <button class="btn btn-sm" type="button" onclick="exportSignedBackup()">{icon("download", "ico-sm")}<span>Export Signed Backup</span></button>
              <button class="btn btn-sm btn-danger" type="button" onclick="rotateRsa()">{icon("refresh", "ico-sm")}<span>Regenerate RSA-2048</span></button>
            </div>
          </div>
          <div id="rsa-info-box" class="code-box" style="font-size:11.5px;white-space:pre-wrap">Loading RSA-2048 + SHA-512 key info...</div>
        </div>

        <div class="field full" data-k="logs debug security audit console">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap">
            <label class="field-label">{icon("terminal", "ico-sm")}Engine &amp; Security Audit Logs</label>
            <div style="display:flex;gap:8px">
              <button class="btn btn-sm" type="button" onclick="loadLogs()">{icon("refresh", "ico-sm")}<span>Engine Logs</span></button>
              <button class="btn btn-sm" type="button" onclick="loadSecLogs()">{icon("shield", "ico-sm")}<span>Security Audit</span></button>
            </div>
          </div>
          <pre id="dev-logs" class="code-box" style="max-height:220px;overflow:auto;display:block;white-space:pre-wrap">Click Engine Logs or Security Audit to inspect live events.</pre>
        </div>
      </div>
    </section>
  </div>
</div>

<!-- Dirty-State Floating Save Bar -->
<!-- Type-to-Confirm Danger Modal -->
<div class="modal-backdrop hidden" id="danger-confirm-modal" onclick="if(event.target===this)closeDangerConfirm()" style="position:fixed;inset:0;background:rgba(0,0,0,.68);backdrop-filter:blur(4px);z-index:1200;display:flex;align-items:center;justify-content:center;padding:16px">
  <div class="card" style="width:100%;max-width:460px;padding:20px;border:1px solid rgba(239,68,68,.45);box-shadow:0 20px 50px rgba(0,0,0,.55)">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:10px">
      <h3 id="dc-title" style="margin:0;font-size:16px;font-weight:700;display:flex;align-items:center;gap:8px;color:#f87171">{icon("alert", "ico-md")}<span>Confirm Action</span></h3>
      <button class="icon-btn sm" type="button" onclick="closeDangerConfirm()" aria-label="Close">{icon("x", "ico-sm")}</button>
    </div>
    <p id="dc-desc" style="font-size:13px;color:var(--fg-2);line-height:1.5;margin:0 0 12px"></p>
    <div style="font-size:12.5px;color:var(--fg-3);margin-bottom:8px">Type <strong id="dc-phrase" class="mono" style="color:var(--fg-1);background:var(--bg-3);padding:2px 6px;border-radius:5px"></strong> below to confirm:</div>
    <input id="dc-input" class="input mono" type="text" autocomplete="off" spellcheck="false" style="width:100%;margin-bottom:14px" oninput="checkDangerInput()" onkeydown="if(event.key==='Enter')executeDangerConfirm();if(event.key==='Escape')closeDangerConfirm();">
    <div style="display:flex;justify-content:flex-end;gap:8px">
      <button class="btn btn-sm" type="button" onclick="closeDangerConfirm()">Cancel</button>
      <button class="btn btn-sm btn-danger" id="dc-confirm-btn" type="button" disabled onclick="executeDangerConfirm()">{icon("trash", "ico-sm")}<span id="dc-btn-label">Confirm</span></button>
    </div>
  </div>
</div>

<div class="save-bar" id="save-bar">
  <span style="font-size:13px;font-weight:500;color:var(--fg)">You have unsaved changes</span>
  <button class="btn btn-sm btn-ghost" type="button" onclick="window.location.reload()">{icon("x", "ico-sm")}<span>Discard</span></button>
  <button class="btn btn-sm btn-primary" type="button" onclick="saveSettings()">{icon("save", "ico-sm")}<span>Save Changes</span></button>
</div>

<!-- Interactive Folder Picker Modal -->
<div class="modal-backdrop" id="dir-modal" onclick="if(event.target===this) closeFolderPicker()">
  <div class="modal-box">
    <div class="modal-head">
      <h3 class="modal-title">{icon("folder", "ico-lg")}<span>Select Download Folder</span></h3>
      <button class="icon-btn sm" type="button" onclick="closeFolderPicker()" aria-label="Close">{icon("x")}</button>
    </div>
    <div class="modal-body">
      <div class="dir-path" id="dir-cur">--</div>
      <div class="input-row" style="margin-bottom:10px">
        <button class="btn btn-sm" id="dir-up-btn" type="button" onclick="browseDir(dirParent)">{icon("arrow_up", "ico-sm")}<span>Parent</span></button>
        <input id="new-dir-name" class="input" placeholder="New folder name...">
        <button class="btn btn-sm" type="button" onclick="createSubDir()">{icon("folder_plus", "ico-sm")}<span>Create</span></button>
      </div>
      <div class="dir-list" id="dir-list"></div>
    </div>
    <div class="modal-foot">
      <button class="btn btn-sm" type="button" onclick="closeFolderPicker()">Cancel</button>
      <button class="btn btn-sm btn-primary" type="button" onclick="confirmFolder()">{icon("check", "ico-sm")}<span>Use This Folder</span></button>
    </div>
  </div>
</div>
"""

    script = f"""
let API_TOKEN = {json.dumps(str(token))};
let customSearchUrls = {json.dumps(custom_urls)};
let rssFeeds = {json.dumps(rss_feeds)};
let dirCurrent = '';
let dirParent = '';
let setRegex = false;
const TRACK_IDS = [
  's-dir','s-theme','s-tf','s-ext-page','s-sort','s-notify','s-seq',
  's-parallel','s-dl','s-ul','s-alt-dl','s-alt-ul','s-alt-enabled','s-alt-sched','s-mask-ip','s-kill-switch','s-disable-dht-anon','s-ephemeral','s-doh','s-webtorrent','s-tor-proxy','s-ratio','s-autocat','s-dev',
  's-lan','s-lan-ips','s-lan-port','s-malware','s-blocked-ext','s-origin','s-csp',
  's-audit','s-https-tr','s-rate-search','s-rate-api','s-cache','s-peers','s-port',
  's-alloc','s-max-conn','s-split','s-min-split','s-retry','s-tries','s-ctimeout',
  's-ttimeout','s-peer-speed','s-open-files','s-meta-to','s-proxy','s-iface','s-ua',
  's-seed-time','s-crypto','s-dht','s-dht6','s-pex','s-lpd','s-auto-tr','s-opt-conc',
  's-save-meta','s-check-int','s-flp'
];
let initialSnap = '';

async function api(ep, body) {{
  const res = await fetch('/api/' + ep, {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(body || {{}})
  }});
  return await res.json();
}}

function readForm() {{
  const out = {{}};
  TRACK_IDS.forEach(id => {{
    const el = document.getElementById(id);
    if (!el) return;
    out[id] = el.type === 'checkbox' ? el.checked : el.value;
  }});
  return out;
}}
function checkDirty() {{
  document.getElementById('save-bar').classList.toggle('visible', JSON.stringify(readForm()) !== initialSnap);
}}
function bindDirtyTracking() {{
  initialSnap = JSON.stringify(readForm());
  TRACK_IDS.forEach(id => {{
    const el = document.getElementById(id);
    if (!el) return;
    el.addEventListener('input', checkDirty);
    el.addEventListener('change', checkDirty);
  }});
}}
function scrollToSec(id, btn) {{
  document.querySelectorAll('.s-nav-btn').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  const el = document.getElementById(id);
  if (el) el.scrollIntoView({{ behavior: 'smooth', block: 'start' }});
}}
function toggleSetRegex() {{
  setRegex = !setRegex;
  document.getElementById('set-regex').classList.toggle('active', setRegex);
  filterSettings();
}}
function filterSettings() {{
  const raw = (document.getElementById('set-search').value || '').trim();
  let rx = null;
  if (raw && setRegex) {{
    try {{ rx = new RegExp(raw, 'i'); }} catch (e) {{ toast('Invalid regex', true); return; }}
  }}
  const low = raw.toLowerCase();
  document.querySelectorAll('.field[data-k]').forEach(f => {{
    const hay = f.dataset.k + ' ' + f.textContent;
    const match = !raw || (rx ? rx.test(hay) : hay.toLowerCase().includes(low));
    f.classList.toggle('hidden', !match);
  }});
}}
function toggleDevMode(on) {{ document.getElementById('dev-panel').classList.toggle('hidden', !on); checkDirty(); }}
function maybeRequestNotify(on) {{ if (on && 'Notification' in window && Notification.permission === 'default') Notification.requestPermission(); }}

async function saveSettings() {{
  let rules = [];
  try {{ rules = JSON.parse(document.getElementById('s-autocat').value || '[]'); }}
  catch (e) {{ toast('Auto-categorization rules must be valid JSON', true); return; }}

  const payload = {{
    download_dir: document.getElementById('s-dir').value.trim(),
    theme: document.getElementById('s-theme').value,
    time_format: document.getElementById('s-tf').value,
    ext_landing_page: document.getElementById('s-ext-page').value,
    default_sort: document.getElementById('s-sort').value,
    notify_on_complete: document.getElementById('s-notify').checked,
    sequential: document.getElementById('s-seq').checked,
    max_parallel: Number(document.getElementById('s-parallel').value || 4),
    dl_limit: document.getElementById('s-dl').value.trim() || '0',
    ul_limit: document.getElementById('s-ul').value.trim() || '0',
    alt_dl_limit: document.getElementById('s-alt-dl').value.trim() || '2M',
    alt_ul_limit: document.getElementById('s-alt-ul').value.trim() || '512K',
    seed_ratio: Number(document.getElementById('s-ratio').value || 0),
    auto_cat_rules: rules,
    developer_mode: document.getElementById('s-dev').checked,
    lan_enabled: document.getElementById('s-lan').checked,
    lan_allowed_ips: document.getElementById('s-lan-ips').value.trim(),
    lan_port: Number(document.getElementById('s-lan-port').value || 6888),
    malware_guard: document.getElementById('s-malware').checked,
    blocked_extensions: document.getElementById('s-blocked-ext').value.trim(),
    strict_origin_guard: document.getElementById('s-origin').checked,
    csp_strict: document.getElementById('s-csp').checked,
    security_audit_enabled: document.getElementById('s-audit').checked,
    https_trackers_only: document.getElementById('s-https-tr').checked,
    search_rate_limit: Number(document.getElementById('s-rate-search').value || 60),
    api_rate_limit: Number(document.getElementById('s-rate-api').value || 300),
    disk_cache_mb: Number(document.getElementById('s-cache').value || 64),
    max_peers: Number(document.getElementById('s-peers').value || 200),
    bt_port: Number(document.getElementById('s-port').value || 6881),
    file_allocation: document.getElementById('s-alloc').value,
    max_connections_per_server: Number(document.getElementById('s-max-conn').value || 16),
    split_count: Number(document.getElementById('s-split').value || 16),
    min_split_size: document.getElementById('s-min-split').value.trim() || '1M',
    piece_retry_wait: Number(document.getElementById('s-retry').value || 2),
    max_tries: Number(document.getElementById('s-tries').value || 8),
    connect_timeout: Number(document.getElementById('s-ctimeout').value || 15),
    tracker_timeout: Number(document.getElementById('s-ttimeout').value || 15),
    bt_request_peer_speed_limit: document.getElementById('s-peer-speed').value.trim() || '200K',
    bt_max_open_files: Number(document.getElementById('s-open-files').value || 256),
    bt_metadata_timeout: Number(document.getElementById('s-meta-to').value || 90),
    proxy_url: document.getElementById('s-proxy').value.trim(),
    net_interface: document.getElementById('s-iface').value.trim(),
    user_agent: document.getElementById('s-ua').value.trim() || 'KYOKO/2.0',
    seed_time: Number(document.getElementById('s-seed-time').value || 0),
    require_crypto: document.getElementById('s-crypto').checked,
    enable_dht: document.getElementById('s-dht').checked,
    enable_dht6: document.getElementById('s-dht6').checked,
    enable_pex: document.getElementById('s-pex').checked,
    enable_lpd: document.getElementById('s-lpd').checked,
    auto_refresh_trackers: document.getElementById('s-auto-tr').checked,
    optimize_concurrent_downloads: document.getElementById('s-opt-conc').checked,
    save_metadata: document.getElementById('s-save-meta').checked,
    check_integrity: document.getElementById('s-check-int').checked,
    first_last_piece: document.getElementById('s-flp').checked,
    card_detail_level: document.getElementById('s-card-density').value,
    save_device_zip_mode: document.getElementById('s-save-zip-mode').value,
    zip_compression_level: document.getElementById('s-zip-comp').value,
    show_save_to_device_btn: document.getElementById('s-save-btn-mode').value,
    show_saved_path_on_cards: document.getElementById('s-show-path').checked,
    auto_cleanup_temp_zips: document.getElementById('s-auto-clean-zip').checked,
    dedupe_downloads: document.getElementById('s-dedupe-dl').checked
  }};

  const res = await api('settings', payload);
  if (res.ok) {{
    document.documentElement.setAttribute('data-theme', payload.theme);
    window.KYOKO_TIME_FORMAT = payload.time_format;
    try {{
      localStorage.setItem('kyoko-theme', payload.theme);
      localStorage.setItem('kyoko-time-format', payload.time_format);
      localStorage.setItem('kyoko-density', payload.card_detail_level);
      localStorage.setItem('kyoko-show-path', payload.show_saved_path_on_cards ? '1' : '0');
      localStorage.setItem('kyoko-save-btn-mode', payload.show_save_to_device_btn);
    }} catch (e) {{}}
    if (window.kyokoApplyDisplayPrefs) window.kyokoApplyDisplayPrefs(payload);
    initialSnap = JSON.stringify(readForm());
    checkDirty();
    toast('Settings saved');
  }} else toast(res.error || 'Could not save settings', true);
}}

let _dangerKind = null;
let _dangerPhrase = '';

function openDangerConfirm(kind) {{
  _dangerKind = kind;
  const modal = document.getElementById('danger-confirm-modal');
  const titleEl = document.getElementById('dc-title').querySelector('span');
  const descEl = document.getElementById('dc-desc');
  const phraseEl = document.getElementById('dc-phrase');
  const inp = document.getElementById('dc-input');
  const btn = document.getElementById('dc-confirm-btn');
  const btnLbl = document.getElementById('dc-btn-label');
  if (kind === 'delete_data') {{
    _dangerPhrase = 'DELETE USER DATA';
    titleEl.textContent = 'Delete All User Data';
    descEl.textContent = 'This permanently deletes your transfer history, search history, saved uploads, temporary ZIPs, and session logs. Your completed files inside your Download Folder will NOT be deleted.';
    btnLbl.textContent = 'Delete User Data';
  }} else {{
    _dangerPhrase = 'RESET SETTINGS';
    titleEl.textContent = 'Reset Settings to Defaults';
    descEl.textContent = 'This restores every KYOKO setting (speed limits, display density, ZIP packaging, shortcuts, and security options) back to factory defaults.';
    btnLbl.textContent = 'Reset Settings';
  }}
  phraseEl.textContent = _dangerPhrase;
  inp.value = '';
  btn.disabled = true;
  modal.classList.remove('hidden');
  setTimeout(() => inp.focus(), 40);
}}

function closeDangerConfirm() {{
  const modal = document.getElementById('danger-confirm-modal');
  if (modal) modal.classList.add('hidden');
  _dangerKind = null;
}}

function checkDangerInput() {{
  const inp = document.getElementById('dc-input');
  const btn = document.getElementById('dc-confirm-btn');
  if (!inp || !btn) return;
  btn.disabled = (inp.value.trim() !== _dangerPhrase);
}}

async function executeDangerConfirm() {{
  const inp = document.getElementById('dc-input');
  if (!inp || inp.value.trim() !== _dangerPhrase) return;
  const kind = _dangerKind;
  closeDangerConfirm();
  if (kind === 'delete_data') {{
    const res = await api('action', {{ action: 'delete_all_user_data' }});
    if (res.ok) {{ toast(res.message || 'All user data deleted'); setTimeout(() => window.location.reload(), 650); }}
    else toast(res.error || 'Could not delete user data', true);
  }} else {{
    const res = await api('action', {{ action: 'reset_settings' }});
    if (res.ok) {{ toast('Settings reset to defaults'); setTimeout(() => window.location.reload(), 550); }}
    else toast(res.error || 'Reset failed', true);
  }}
}}

function resetDefaults() {{ openDangerConfirm('reset'); }}

(function initSettingsMode() {{
  let saved = 'standard';
  try {{ saved = localStorage.getItem('kyoko-settings-mode') || (document.getElementById('s-dev') && document.getElementById('s-dev').checked ? 'advanced' : 'standard'); }} catch (e) {{}}
  setSettingsMode(saved === 'advanced' ? 'advanced' : 'standard');
  initialSnap = JSON.stringify(readForm());
  checkDirty();
}})();

async function openFolderPicker() {{ document.getElementById('dir-modal').classList.add('open'); await browseDir(document.getElementById('s-dir').value.trim()); }}
function closeFolderPicker() {{ document.getElementById('dir-modal').classList.remove('open'); }}
async function browseDir(path) {{
  const res = await api('action', {{ action: 'browse_dir', path: path || '' }});
  if (!res.ok) {{ toast(res.error || 'Cannot read directory', true); return; }}
  dirCurrent = res.current || res.path || '';
  dirParent = res.parent || '';
  document.getElementById('dir-cur').textContent = dirCurrent;
  document.getElementById('dir-up-btn').disabled = !dirParent || dirParent === dirCurrent;
  const dirs = res.dirs || [];
  document.getElementById('dir-list').innerHTML = dirs.length
    ? dirs.map(d => `<div class="dir-item" onclick="browseDir(${{JSON.stringify(d.path)}})"><span class="dir-item-l">{icon("folder", "ico-sm")}<span>${{esc(d.name)}}</span></span></div>`).join('')
    : '<div class="field-hint" style="padding:12px">No subdirectories here.</div>';
}}
async function createSubDir() {{
  const name = (document.getElementById('new-dir-name').value || '').trim();
  if (!name) return;
  const res = await api('action', {{ action: 'create_dir', parent: dirCurrent, name }});
  if (res.ok) {{ document.getElementById('new-dir-name').value = ''; await browseDir(res.path); toast('Folder created'); }}
  else toast(res.error || 'Failed to create folder', true);
}}
function confirmFolder() {{ if (dirCurrent) {{ document.getElementById('s-dir').value = dirCurrent; checkDirty(); }} closeFolderPicker(); }}

function renderCustomSearch() {{
  const box = document.getElementById('cs-list');
  if (!box) return;
  box.innerHTML = customSearchUrls.length
    ? customSearchUrls.map(c => `<div class="dir-item" style="cursor:default"><div><strong>${{esc(c.name)}}</strong> <span class="mono" style="color:var(--fg-3);font-size:11.5px">${{esc(c.url)}}</span></div><button class="icon-btn sm btn-danger" type="button" onclick="removeCustomSearch('${{c.id}}')">{icon("trash", "ico-sm")}</button></div>`).join('')
    : '<div class="field-hint">No custom endpoints configured.</div>';
}}
async function addCustomSearch() {{
  const name = document.getElementById('cs-name').value.trim();
  const url = document.getElementById('cs-url').value.trim();
  if (!url) {{ toast('Enter a URL containing {{query}}', true); return; }}
  const res = await api('action', {{ action: 'add_custom_search', name, url }});
  if (res.ok) {{ customSearchUrls = res.custom_search_urls || []; document.getElementById('cs-name').value = ''; document.getElementById('cs-url').value = ''; renderCustomSearch(); toast('Custom search source added'); }}
  else toast(res.error || 'Could not add source', true);
}}
async function removeCustomSearch(id) {{
  const res = await api('action', {{ action: 'remove_custom_search', id }});
  if (res.ok) {{ customSearchUrls = res.custom_search_urls || []; renderCustomSearch(); toast('Source removed'); }}
}}

function renderRss() {{
  const box = document.getElementById('rss-list');
  if (!box) return;
  box.innerHTML = rssFeeds.length
    ? rssFeeds.map(f => `<div class="dir-item" style="cursor:default"><div><strong>${{esc(f.name)}}</strong> <span class="mono" style="color:var(--fg-3);font-size:11.5px">${{esc(f.url)}}</span></div><button class="icon-btn sm btn-danger" type="button" onclick="removeRss('${{f.id}}')">{icon("trash", "ico-sm")}</button></div>`).join('')
    : '<div class="field-hint">No RSS feeds subscribed.</div>';
}}
async function addRss() {{
  const res = await api('action', {{ action: 'add_rss', name: document.getElementById('rss-name').value.trim(), url: document.getElementById('rss-url').value.trim(), pattern: document.getElementById('rss-pat').value.trim() }});
  if (res.ok) {{ rssFeeds = (res.state && res.state.settings && res.state.settings.rss_feeds) || rssFeeds; document.getElementById('rss-name').value = ''; document.getElementById('rss-url').value = ''; document.getElementById('rss-pat').value = ''; renderRss(); toast('RSS feed added'); }}
  else toast(res.error || 'Could not add RSS feed', true);
}}
async function removeRss(id) {{
  const res = await api('action', {{ action: 'remove_rss', feed_id: id }});
  if (res.ok) {{ rssFeeds = (res.state && res.state.settings && res.state.settings.rss_feeds) || []; renderRss(); toast('RSS feed removed'); }}
}}
async function pollRssNow() {{
  const res = await api('action', {{ action: 'poll_rss' }});
  toast(res.ok ? ('RSS polled (' + (res.added || 0) + ' new)') : (res.error || 'RSS poll failed'), !res.ok);
}}

async function exportSettings() {{
  const res = await api('action', {{ action: 'export_settings' }});
  if (!res.ok) {{ toast(res.error || 'Export failed', true); return; }}
  const blob = new Blob([JSON.stringify(res.config || {{}}, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'kyoko-settings.json';
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
  toast('Exported kyoko-settings.json');
}}
async function importSettings(file) {{
  if (!file) return;
  try {{
    const cfg = JSON.parse(await file.text());
    const res = await api('action', {{ action: 'import_settings', config: cfg }});
    if (res.ok) {{ toast('Settings imported'); setTimeout(() => window.location.reload(), 500); }}
    else toast(res.error || 'Import failed', true);
  }} catch (e) {{ toast('Invalid JSON file', true); }}
}}

async function copyToken() {{ try {{ await navigator.clipboard.writeText(API_TOKEN); toast('API token copied'); }} catch (e) {{ toast('Copy failed', true); }} }}
async function rotateToken() {{
  if (!confirm('Rotate the local API token? Browser extensions will need the new token.')) return;
  const res = await api('rotate_token', {{}});
  if (res.ok && res.token) {{ API_TOKEN = res.token; document.getElementById('api-tok-view').value = API_TOKEN; toast('Token rotated & session cookie updated'); }}
  else toast(res.error || 'Rotation failed', true);
}}
async function loadLogs() {{
  const res = await api('action', {{ action: 'get_logs' }});
  const lines = res.logs || [];
  document.getElementById('dev-logs').textContent = lines.length ? lines.join('\\n') : 'No engine log entries recorded yet.';
}}
async function loadSecLogs() {{
  const res = await api('security_logs', {{}});
  const lines = res.logs || [];
  document.getElementById('dev-logs').textContent = lines.length ? lines.join('\\n') : 'No security events recorded yet.';
}}

window.KYOKO_TOKEN = API_TOKEN;

let currentSettingsMode = 'standard';
let currentSettingsTab = 'normal';

function setSettingsMode(mode) {{
  currentSettingsMode = (mode === 'advanced') ? 'advanced' : 'standard';
  try {{ localStorage.setItem('kyoko-settings-mode', currentSettingsMode); }} catch (e) {{}}
  const bStd = document.getElementById('mode-btn-standard');
  const bAdv = document.getElementById('mode-btn-advanced');
  if (bStd) bStd.classList.toggle('active', currentSettingsMode === 'standard');
  if (bAdv) bAdv.classList.toggle('active', currentSettingsMode === 'advanced');
  document.querySelectorAll('[data-adv="1"]').forEach(el => {{
    el.classList.toggle('hidden', currentSettingsMode !== 'advanced');
  }});
  const devChk = document.getElementById('s-dev');
  if (devChk && currentSettingsMode === 'advanced' && !devChk.checked) {{
    const wasClean = (typeof initialSnap !== 'undefined' && JSON.stringify(readForm()) === initialSnap);
    devChk.checked = true;
    if (wasClean) initialSnap = JSON.stringify(readForm());
  }}
  if (currentSettingsMode === 'standard' && currentSettingsTab === 'advanced') {{
    switchSettingsTab('normal');
  }} else {{
    switchSettingsTab(currentSettingsTab);
  }}
}}

function switchSettingsTab(tab, btnEl) {{
  if (tab === 'advanced' && currentSettingsMode !== 'advanced') {{
    setSettingsMode('advanced');
  }}
  currentSettingsTab = tab;
  document.querySelectorAll('#set-mode-tabs .seg-tab').forEach(b => b.classList.toggle('active', b.dataset.tab === tab));
  const stdNormalSecs = ['sec-general', 'sec-packaging', 'sec-speed', 'sec-danger'];
  stdNormalSecs.forEach(id => {{ const el = document.getElementById(id); if (el) el.classList.toggle('hidden', tab !== 'normal'); }});
  const autoEl = document.getElementById('sec-auto');
  if (autoEl) autoEl.classList.toggle('hidden', tab !== 'normal' || currentSettingsMode !== 'advanced');
  const nEl = document.getElementById('sec-notifications'); if (nEl) nEl.classList.toggle('hidden', tab !== 'notifications');
  const kEl = document.getElementById('sec-shortcuts'); if (kEl) kEl.classList.toggle('hidden', tab !== 'shortcuts');
  const dtEl = document.getElementById('sec-dev-toggle'); if (dtEl) dtEl.classList.toggle('hidden', tab !== 'advanced' || currentSettingsMode !== 'advanced');
  const dpEl = document.getElementById('dev-panel'); if (dpEl) dpEl.classList.toggle('hidden', tab !== 'advanced' || currentSettingsMode !== 'advanced');
  if (tab === 'advanced') loadSecurityInfo();
  if (tab === 'shortcuts') loadShortcutsUI();
}}

async function requestDesktopNotif() {{
  if (!('Notification' in window)) {{ toast('Browser does not support Desktop Notifications', true); return; }}
  const perm = await Notification.requestPermission();
  if (perm === 'granted') {{
    document.getElementById('s-notify-desktop').checked = true;
    syncNotifLocal();
    new Notification('KYOKO Notifications Active', {{ body: 'You will be alerted when transfers complete.' }});
    toast('Desktop notifications enabled');
  }} else {{
    toast('Notification permission: ' + perm, true);
  }}
}}

function syncNotifLocal() {{
  const prefs = {{
    notify_browser_desktop: !!document.getElementById('s-notify-desktop')?.checked,
    notify_sound: !!document.getElementById('s-notify-sound')?.checked,
    notify_on_error: !!document.getElementById('s-notify-err')?.checked,
    notify_on_upload: !!document.getElementById('s-notify-upload')?.checked
  }};
  try {{ localStorage.setItem('kyoko-notif-prefs', JSON.stringify(prefs)); }} catch (e) {{}}
  api('action', {{ action: 'update_settings', settings: prefs }});
}}
['s-notify-desktop','s-notify-sound','s-notify-err','s-notify-upload'].forEach(id => {{
  const el = document.getElementById(id);
  if (el) el.addEventListener('change', () => {{ syncNotifLocal(); toast('Notification preference saved'); }});
}});

let _scMap = Object.assign({{}}, window.kyokoShortcuts || window.KYOKO_DEFAULT_SHORTCUTS);
const _SC_LABELS = {{
  focus_search: 'Focus Search Bar',
  command_palette: 'Command Palette',
  open_torrent_search: 'Open Torrent Search',
  add_torrent: 'Focus Add Torrent',
  toggle_alt_speed: 'Toggle Alt-Speed',
  toggle_theme: 'Switch Theme',
  select_all: 'Select All Items',
  go_home: 'Go to Home',
  go_upload: 'Go to Upload',
  go_history: 'Go to History',
  go_settings: 'Go to Settings',
  go_help: 'Go to Help',
  close_modal: 'Close Modal / Popover'
}};
async function loadShortcutsUI() {{
  const res = await api('action', {{ action: 'get_shortcuts' }});
  if (res.ok && res.shortcuts) _scMap = res.shortcuts;
  renderShortcutsList();
}}
function renderShortcutsList() {{
  const box = document.getElementById('shortcuts-list');
  if (!box) return;
  box.innerHTML = Object.keys(_SC_LABELS).map(k => `
    <div class="field" style="display:flex;flex-direction:row;align-items:center;justify-content:space-between;gap:10px;padding:10px 12px;background:var(--surface-2);border-radius:10px;border:1px solid var(--border-1)">
      <span style="font-size:13px;font-weight:500">${{_SC_LABELS[k]}}</span>
      <div style="display:flex;align-items:center;gap:8px">
        <kbd class="mono" id="sc-val-${{k}}" style="padding:4px 8px;border-radius:6px;background:var(--surface-1);border:1px solid var(--border-2);font-size:12px">${{_scMap[k] || ''}}</kbd>
        <button class="btn btn-sm" type="button" onclick="recordShortcut('${{k}}', this)">Record</button>
      </div>
    </div>`).join('');
}}
function recordShortcut(keyName, btn) {{
  btn.textContent = 'Press key...';
  const handler = (ev) => {{
    ev.preventDefault(); ev.stopPropagation();
    if (['Control','Shift','Alt','Meta'].includes(ev.key)) return;
    const parts = [];
    if (ev.ctrlKey || ev.metaKey) parts.push('ctrl');
    if (ev.altKey) parts.push('alt');
    if (ev.shiftKey && ev.key.length > 1) parts.push('shift');
    parts.push(String(ev.key).toLowerCase());
    _scMap[keyName] = parts.join('+');
    document.getElementById('sc-val-' + keyName).textContent = _scMap[keyName];
    btn.textContent = 'Record';
    window.removeEventListener('keydown', handler, true);
  }};
  window.addEventListener('keydown', handler, true);
}}
async function saveShortcuts() {{
  const res = await api('action', {{ action: 'save_shortcuts', shortcuts: _scMap }});
  if (res.ok) {{
    window.kyokoShortcuts = res.shortcuts;
    try {{ localStorage.setItem('kyoko-shortcuts', JSON.stringify(res.shortcuts)); }} catch (e) {{}}
    toast('Keyboard shortcuts saved to disk');
  }} else toast(res.error || 'Failed to save shortcuts', true);
}}
async function resetShortcuts() {{
  const res = await api('action', {{ action: 'reset_shortcuts' }});
  if (res.ok) {{
    _scMap = res.shortcuts;
    window.kyokoShortcuts = res.shortcuts;
    try {{ localStorage.setItem('kyoko-shortcuts', JSON.stringify(res.shortcuts)); }} catch (e) {{}}
    renderShortcutsList();
    toast('Keyboard shortcuts reset to defaults');
  }}
}}

async function loadSecurityInfo() {{
  const box = document.getElementById('rsa-info-box');
  if (!box) return;
  const res = await api('security_info', {{}});
  if (res.ok && res.crypto) {{
    const c = res.crypto;
    box.textContent = [
      'Algorithm:    ' + c.algorithm + ' (' + c.key_bits + '-bit, ' + c.hash + ')',
      'Fingerprint:  ' + (c.fingerprint_sha512 || '').slice(0, 64) + '...',
      'Token Length: ' + res.token_length + ' hex chars (512-bit)',
      'Bind Host:    ' + res.bind_host + ':' + res.port + ' | Rate Limits: ' + res.search_rate_limit + ' search/min, ' + res.api_rate_limit + ' API/min'
    ].join(String.fromCharCode(10));
  }}
}}
async function rotateRsa() {{
  if (!confirm('Generate a new RSA-2048 + SHA-512 keypair?')) return;
  const res = await api('rotate_rsa', {{}});
  if (res.ok) {{ toast('New RSA-2048 keypair generated'); loadSecurityInfo(); }}
  else toast(res.error || 'RSA rotation failed', true);
}}
async function exportE2eeVault() {{
  const pw = prompt('Enter a passphrase (min 6 chars) to encrypt your workspace end-to-end with AES-256-GCM + PBKDF2-SHA512:');
  if (!pw) return;
  const res = await api('action', {{ action: 'export_e2ee_backup', passphrase: pw }});
  if (!res.ok) {{ toast(res.error || 'E2EE export failed', true); return; }}
  const blob = new Blob([JSON.stringify(res, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'kyoko_e2ee_vault.json';
  a.click();
  toast('Exported AES-256-GCM + RSA-2048 SHA-512 encrypted vault');
}}
async function triggerPanicWipe() {{
  if (!confirm('Panic Wipe: permanently erase transfer history, search history, temp zips, and security audit logs?')) return;
  const res = await api('action', {{ action: 'panic_wipe' }});
  if (res.ok) {{
    try {{ localStorage.removeItem('kyoko-search-history'); }} catch (e) {{}}
    toast('Panic Wipe complete (' + (res.wiped || []).length + ' store(s) erased)');
  }} else toast(res.error || 'Wipe failed', true);
}}
async function exportSignedBackup() {{
  const res = await api('action', {{ action: 'export_backup' }});
  if (!res.ok) {{ toast(res.error || 'Export failed', true); return; }}
  const blob = new Blob([JSON.stringify(res, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'kyoko_signed_backup.json';
  a.click();
  toast('Exported RSA-2048 + SHA-512 signed workspace backup');
}}

if (window.kyokoAttachSearchHistory) kyokoAttachSearchHistory(document.getElementById('set-search'), 'settings', () => filterSettings());
bindDirtyTracking();
renderCustomSearch();
renderRss();
"""
    return _shell("KYOKO — Settings", "settings", body, script, default_theme=theme, time_format=tf)


def render_help_page(default_theme="dark"):
    colab_cmd = "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py"
    daemon_cmd = "cd ~/kyoko && python3 kyoko.py --daemon --port 6888"

    help_items = [
        ("home", "zap", "Telemetry KPI Strip", "Six equal-height cards showing live download & upload speeds, active/queued counts, completed transfers, free disk vs. storage used, and a live sparkline."),
        ("home", "more_vertical", "Kebab Action Menu", "Every transfer card includes a Pause/Resume button and a clean, non-clipping Kebab menu with labeled Inspect, Move Up/Down, Open Folder, Force Start, Recheck, and Remove actions."),
        ("home", "search", "Live Multi-Source Search & Regex", "Type even a single letter to search APIBay, Internet Archive, YTS, and custom endpoints with regex toggle (.*), minimum seeder filter, 3-dot loader, lazy scroll, and pagination."),
        ("home", "upload_cloud", "Upload & Create Torrents (/upload)", "Package any local file or folder into a real BEncode .torrent file and shareable Magnet URI with public trackers and optional instant seeding."),
        ("home", "history", "History & Custom Time Range Prune", "Lazy-loaded transfer history with regex search, Kebab menu (View File, Open in Folder, Re-download, Copy, Delete), and custom date/time range deletion."),
        ("home", "keyboard", "Keyboard Shortcuts Everywhere", "Press / to search, n for composer, f to filter queue, a for Alt-Speed, m for menu, t for theme, Alt+1..5 to jump between pages, and ? for all shortcuts."),
        ("settings", "shield", "10-Tier Local & LAN Security", "Loopback-only by default (127.0.0.1) so Wi-Fi neighbors cannot reach KYOKO. Opt-in LAN sharing requires explicit device IP/CIDR allowlisting, plus CSP, Origin guard, rate limits, and malware guard."),
        ("settings", "clock", "12h / 24h Timestamps & Folder Picker", "Switch between 12-hour AM/PM and 24-hour timestamps across the entire workspace, and use the interactive Folder Picker to browse or create download directories."),
        ("settings", "code", "30+ Advanced Settings", "Enable Developer Options in Settings to tune disk cache, split counts, DHT/DHT6/PEX/LPD, protocol encryption, custom search URLs, JSON backup, token rotation, and security audit logs."),
        ("setup", "colab", "Google Colab Mode", "Run KYOKO inside Google Colab with zero local bandwidth usage and one-click Google Drive mounting."),
        ("setup", "terminal", "Terminal TUI & Headless Daemon", "Use python3 kyoko.py for the terminal interface, --web for the browser workspace, or --daemon for the background extension server."),
        ("settings", "fingerprint", "RSA-2048 + SHA-512 & 128-Char Token", "Every API response and backup export is signed with a persistent RSA-2048 + SHA-512 keypair and protected by a 128-character (512-bit) persistent token."),
        ("home", "archive", "Multiselect Zip & Save to Device", "Select multiple transfers, history entries, or individual files inside Torrent Details to create a jailed .zip archive and save it straight to your device."),
        ("settings", "bell", "Desktop Notifications & Audio Chime", "Enable native browser desktop notifications and optional Web Audio chimes in Settings -> Notifications."),
        ("home", "upload_cloud", "Saved Uploads, Deduplication & Deletion", "Every torrent created on /upload is deduplicated by SHA-256 (zero duplicate disk copies), logged with timestamps and exact save paths, and can be searched with regex, zipped, or deleted from both /upload and /history."),
        ("settings", "shield", "IP Masking & Anonymous Mode (Off by Default)", "Enable IP Masking in Settings -> Advanced & Security with a VPN or Tor SOCKS5 proxy to disable LPD/PEX peer leaks, enforce RC4 encryption, and strip client fingerprints."),
        ("setup", "globe", "Chrome-Native Workspace & WebTorrent Mode", "Open KYOKO natively inside Chrome via the Extension Workspace without starting a terminal for UI, Settings, History, Search, and WebRTC WebTorrent peers. Terminal-only features (raw UDP/TCP aria2, Open in Folder, local disk scan) are clearly marked and disabled until the daemon starts."),
        ("home", "google", "Custom URL Auto-Detector & Google Torrent Search", "Click Custom URL in the Search drawer to paste any website URL (like archive.org or nyaa.si), RSS feed, JSON template ({q}), or direct .torrent link — KYOKO auto-detects and extracts torrents with SSRF protection. Or click the Google SVG pill for zero-referrer Google torrent web search."),
        ("settings", "shield", "12-Feature Privacy & End-to-End Encryption", "Includes VPN/Tor SOCKS5 IP Masking, Proxy Kill-Switch, Forced RC4 Stream Encryption, AES-256-GCM + PBKDF2-SHA512 E2EE Vault backups, RSA-2048 + SHA-512 signing, 128-char token, LPD/PEX/DHT leak blocks, Fingerprint Stripping, Ephemeral Mode, DoH, SSRF Guard, and 1-Click Panic Wipe."),
        ("setup", "external_link", "QuickWitty Companion (quickwitty.onrender.com)", "Visit quickwitty.onrender.com for companion tools, fast indexing references, and workspace utilities."),
        ("setup", "key", "Browser Extension Pairing", "Run the daemon, paste the Ext Token into the extension popup, and choose your preferred landing page (Home, Upload, History, or Settings)."),
        ("home", "torrent", "Custom URL Auto-Detector & Torrent Search", "Inside the Torrent Search drawer, search APIBay, Internet Archive, YTS, or click Custom URL to paste any magnet, .torrent link, known index root (archive.org, nyaa.si, apibay.org), {q} template, JSON/RSS feed, or HTML page—KYOKO auto-detects and parses it safely through the SSRF guard."),
        ("home", "copy", "Copy Path & Kebab Actions Everywhere", "Every card on Home, History, and Upload includes a Kebab menu with Copy Path (1-click clipboard copy), Open in Folder, Inspect & Files, SHA-512 & Malware Scan, Save to Device, and Delete."),
        ("settings", "sliders", "Card Detail Density (Minimal / Balanced / Detailed)", "Switch between Minimal (ultra-clean title, status & progress), Balanced (compact metadata with Saved in: paths hidden by default), and Detailed (full paths, live DL/UL speeds, peers, seeders, ETA & ratio) under Settings -> Display & ZIP."),
        ("settings", "archive", "Smart ZIP Packaging & Compression Levels", "Customize Save to Device under Settings -> Display & ZIP: Smart Auto streams single files directly with zero zipping and zips only multi-file folders/batches; Always ZIP forces .zip; Never ZIP opens the File Inspector for multi-file jobs. Pick Store (0, fastest/zero CPU), Fast (1), Balanced (6), or Max (9) compression."),
        ("settings", "check_circle", "Zero-Duplication & Auto-Cleanup Temp ZIPs", "Download Deduplication checks both active queue and completed History on disk by canonical info-hash so identical files are never downloaded twice. Auto-delete Temp ZIPs removes temporary archives immediately after streaming, and Save to Device visibility can be set to Remote / Colab Only on localhost."),
        ("settings", "lock", "12+ Privacy & End-to-End Security Layers", "All restrictive privacy modes are OFF by default in Settings -> Advanced & Security: VPN/Tor SOCKS5 IP Masking, Live TCP Proxy Kill-Switch, Forced RC4 Stream Encryption, Disable LPD/PEX/DHT in Anonymous Mode, Strip Peer-Agent Fingerprint, HTTPS-Only Trackers, DNS-over-HTTPS (DoH), Ephemeral No-Trace Mode, AES-256-GCM + PBKDF2-SHA512 (200k) E2EE Vault Backup, RSA-2048-PSS + SHA-512 signing, 128-char API token, SSRF Guard, and 1-Click Panic Wipe."),
        ("extension", "chrome", "Chrome-Native Extension Workspace & Offline Guards", "Click the KYOKO extension icon to open the full browser workspace even without the local terminal daemon running. Optional WebTorrent mode is OFF by default; features requiring the local engine clearly disable themselves with honest guidance instead of failing silently."),
        ("settings", "rotate_ccw", "Standard vs. Advanced Mode & Type-to-Confirm Reset", "Switch Settings between Standard Mode (clean everyday controls for Storage, Display Density, ZIP Packaging, Speed, Notifications, Shortcuts & Data) and Advanced Mode (reveals Automation & RSS, 30+ engine settings, 10-Tier Security & LAN, and 12+ Privacy/E2EE controls). Reset Settings and Delete All User Data both require typing a confirmation phrase (RESET SETTINGS / DELETE USER DATA) in a custom confirmation modal.")
    ]
    cards_json = json.dumps([{"sec": sec, "ico": icon(ico_n, "ico"), "title": t, "desc": d} for sec, ico_n, t, d in help_items])

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">{icon("help", "ico-xl")}<span>Help &amp; Documentation</span></h1>
    <p class="page-sub">Reference for every Home component, Upload workflow, Setting, 10-Tier Security model, and Extension setup.</p>
  </div>
  <div class="search-field" style="width:280px">
    {icon("search", "ico s-ico")}
    <input id="help-search" class="input" type="search" placeholder="" aria-label="Search help" oninput="renderHelp(1)">
    <button class="regex-btn" id="help-regex" type="button" title="Toggle regex" onclick="toggleHelpRegex()">.*</button>
  </div>
</div>

<div class="doc-tabs">
  <button class="s-pill active" data-sec="all" onclick="setHelpSec('all', this)">{icon("layers", "ico-sm")}All Topics</button>
  <button class="s-pill" data-sec="home" onclick="setHelpSec('home', this)">{icon("home", "ico-sm")}Workspace</button>
  <button class="s-pill" data-sec="settings" onclick="setHelpSec('settings', this)">{icon("settings", "ico-sm")}Settings &amp; Security</button>
  <button class="s-pill" data-sec="setup" onclick="setHelpSec('setup', this)">{icon("colab", "ico-sm")}Colab &amp; Extension</button>
</div>

<section id="help-grid" class="doc-grid"></section>

<div class="pagination hidden" id="help-pager">
  <span id="help-page-info"></span>
  <div class="page-btns">
    <button class="btn btn-sm" id="hp-prev" type="button" onclick="renderHelp(hPage-1)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
    <button class="btn btn-sm" id="hp-next" type="button" onclick="renderHelp(hPage+1)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
  </div>
</div>

<section class="doc-grid two" style="margin-top:22px">
  <div class="doc-card">
    <div class="doc-card-head"><div class="doc-ico">{icon("colab", "ico-lg")}</div><h3>Launch in Google Colab</h3></div>
    <p>Paste these two lines into a Google Colab cell and run:</p>
    <div class="code-box"><pre id="colab-cmd">{html_lib.escape(colab_cmd)}</pre><button class="icon-btn sm" type="button" onclick="copyText('colab-cmd')">{icon("copy", "ico-sm")}</button></div>
  </div>
  <div class="doc-card">
    <div class="doc-card-head"><div class="doc-ico">{icon("external_link", "ico-lg")}</div><h3>QuickWitty Companion</h3></div>
    <p>Explore companion utilities and quick-access web tools at <strong>quickwitty.onrender.com</strong>:</p>
    <a class="btn btn-sm btn-primary" href="https://quickwitty.onrender.com" target="_blank" rel="noopener">{icon("external_link", "ico-sm")}<span>Open quickwitty.onrender.com</span></a>
  </div>
  <div class="doc-card">
    <div class="doc-card-head"><div class="doc-ico">{icon("terminal", "ico-lg")}</div><h3>Connect Browser Extension</h3></div>
    <p>Run the background daemon in your terminal, then paste the token into the extension popup:</p>
    <div class="code-box"><pre id="daemon-cmd">{html_lib.escape(daemon_cmd)}</pre><button class="icon-btn sm" type="button" onclick="copyText('daemon-cmd')">{icon("copy", "ico-sm")}</button></div>
  </div>
</section>
"""

    script = f"""
const HELP_ITEMS = {cards_json};
let hSec = 'all';
let hPage = 1;
let hRegex = false;
const H_SIZE = 9;

function toggleHelpRegex() {{ hRegex = !hRegex; document.getElementById('help-regex').classList.toggle('active', hRegex); if (window.kyokoAttachSearchHistory) kyokoAttachSearchHistory(document.getElementById('help-search'), 'help', () => renderHelp(1));
renderHelp(1); }}
function setHelpSec(sec, btn) {{
  hSec = sec;
  document.querySelectorAll('.doc-tabs .s-pill').forEach(b => b.classList.remove('active'));
  if (btn) btn.classList.add('active');
  renderHelp(1);
}}
function renderHelp(page) {{
  hPage = Math.max(1, page || 1);
  const raw = (document.getElementById('help-search').value || '').trim();
  let rx = null;
  if (raw && hRegex) {{ try {{ rx = new RegExp(raw, 'i'); }} catch (e) {{ toast('Invalid regex', true); return; }} }}
  const low = raw.toLowerCase();
  const filtered = HELP_ITEMS.filter(it => {{
    if (hSec !== 'all' && it.sec !== hSec) return false;
    const hay = it.title + ' ' + it.desc;
    if (rx) return rx.test(hay);
    if (low && !hay.toLowerCase().includes(low)) return false;
    return true;
  }});

  const totalPages = Math.max(1, Math.ceil(filtered.length / H_SIZE));
  if (hPage > totalPages) hPage = totalPages;
  const slice = filtered.slice((hPage - 1) * H_SIZE, hPage * H_SIZE);
  document.getElementById('help-grid').innerHTML = slice.length
    ? slice.map(it => `<article class="doc-card"><div class="doc-card-head"><div class="doc-ico">${{it.ico}}</div><h3>${{esc(it.title)}}</h3></div><p>${{esc(it.desc)}}</p></article>`).join('')
    : '<div class="card" style="grid-column:1/-1;padding:30px;text-align:center;color:var(--fg-3)">No documentation entries match your search.</div>';

  const pager = document.getElementById('help-pager');
  if (filtered.length > 0 && totalPages > 1) {{
    pager.classList.remove('hidden');
    document.getElementById('help-page-info').textContent = 'Page ' + hPage + ' of ' + totalPages;
    document.getElementById('hp-prev').disabled = hPage <= 1;
    document.getElementById('hp-next').disabled = hPage >= totalPages;
  }} else pager.classList.add('hidden');
}}
async function copyText(id) {{ try {{ await navigator.clipboard.writeText(document.getElementById(id).textContent); toast('Copied to clipboard'); }} catch (e) {{ toast('Copy failed', true); }} }}
renderHelp(1);
"""
    return _shell("KYOKO — Help", "help", body, script, default_theme=default_theme)


def render_privacy_page(default_theme="dark"):
    tiers = [
        ("lock", "Tier 1 — Loopback-Only Binding", "Binds strictly to 127.0.0.1 by default so no other device on your Wi-Fi or LAN can detect or connect to KYOKO."),
        ("wifi", "Tier 2 — Opt-in LAN IP Allowlist", "When cross-device sharing is enabled in Advanced Settings, only explicitly allowlisted IP addresses or CIDRs can connect; all others receive 403 Forbidden."),
        ("key", "Tier 3 — HttpOnly Cookie & Timing-Safe Auth", "Uses a single functional HttpOnly; SameSite=Strict cookie (kyoko_session) paired with constant-time hmac.compare_digest token checks."),
        ("shield", "Tier 4 — Strict Origin CSRF Guard", "Rejects cross-site POST requests from untrusted web origins while permitting local tabs and paired browser extensions."),
        ("gauge", "Tier 5 — Sliding-Window Rate Limiting", "Generous per-IP token buckets (default 60 search/min, 300 API/min) protect against runaway scripts or local abuse with structured 429 errors."),
        ("file_text", "Tier 6 — CSP & Hardened HTTP Headers", "Sends Content-Security-Policy, X-Content-Type-Options: nosniff, X-Frame-Options: SAMEORIGIN, Referrer-Policy: no-referrer, CORP, and Permissions-Policy."),
        ("folder", "Tier 7 — Realpath Symlink & Traversal Jail", "Every download and folder reveal resolves canonical os.path.realpath paths and blocks directory traversal outside KYOKO's workspace."),
        ("alert", "Tier 8 — Malware Extension Guard", "Configurable dangerous extension filter (.exe, .bat, .cmd, .scr, .vbs, .ps1, .msi) warns against risky executable payloads."),
        ("globe", "Tier 9 — BitTorrent Encryption & Tracker Safety", "Supports enforced MSE/PE protocol encryption and HTTPS tracker preference to shield swarm traffic."),
        ("terminal", "Tier 10 — Security Audit Log & Token Rotation", "Records blocked IPs, forbidden origins, and rate-limit events to ~/.kyoko/security.log with instant one-click token rotation."),
    ]
    cards = "".join(
        f'<article class="doc-card"><div class="doc-card-head"><div class="doc-ico">{icon(ic, "ico")}</div><h3>{t}</h3></div><p>{d}</p></article>'
        for ic, t, d in tiers
    )
    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">{icon("shield", "ico-xl")}<span>Privacy &amp; 10-Tier Security</span></h1>
    <p class="page-sub">Zero telemetry, zero cloud accounts, and 10 layers of local &amp; network defense built into every request.</p>
  </div>
</div>
<section class="doc-grid">{cards}</section>
"""
    return _shell("KYOKO — Privacy & Security", "privacy", body, default_theme=default_theme)


def render_terms_page(default_theme="dark"):
    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">{icon("file_text", "ico-xl")}<span>Terms of Service</span></h1>
    <p class="page-sub">Plain-language terms for using the open-source KYOKO software.</p>
  </div>
</div>
<section class="doc-grid two">
  <article class="doc-card"><div class="doc-card-head"><div class="doc-ico">{icon("shield", "ico-lg")}</div><h3>Lawful &amp; Responsible Use</h3></div><p>KYOKO is a general-purpose BitTorrent workspace for open-source distributions, public-domain archives, research datasets, and content you have the right to share. You are responsible for complying with applicable laws.</p></article>
  <article class="doc-card"><div class="doc-card-head"><div class="doc-ico">{icon("code", "ico-lg")}</div><h3>Open-Source License</h3></div><p>KYOKO is distributed as open-source software. You may inspect, modify, self-host, and redistribute the code under its repository license.</p></article>
  <article class="doc-card"><div class="doc-card-head"><div class="doc-ico">{icon("globe", "ico-lg")}</div><h3>Third-Party Sources</h3></div><p>External search endpoints and trackers are independently operated. KYOKO does not host, index, or endorse external content.</p></article>
  <article class="doc-card"><div class="doc-card-head"><div class="doc-ico">{icon("alert", "ico-lg")}</div><h3>No Warranty</h3></div><p>Provided "as is", without warranty of any kind. Authors are not liable for data loss, bandwidth charges, or damages arising from use.</p></article>
</section>
"""
    return _shell("KYOKO — Terms", "terms", body, default_theme=default_theme)


def render_not_found_page(bad_path="", default_theme="dark"):
    body = f"""
<div class="err-wrap">
  <p class="err-code">404</p>
  <h1 style="margin:0;font-family:'Newsreader',Georgia,serif;font-size:28px;font-weight:500">Page not found</h1>
  <p style="margin:0;color:var(--fg-3);max-width:460px">The route <code class="mono">{html_lib.escape(str(bad_path or '/'))}</code> does not exist in this KYOKO workspace.</p>
  <div style="display:flex;gap:10px;flex-wrap:wrap;justify-content:center;margin-top:8px">
    <a class="btn btn-primary" href="/">{icon("home", "ico-sm")}<span>Home</span></a>
    <a class="btn" href="/upload">{icon("upload_cloud", "ico-sm")}<span>Upload</span></a>
    <a class="btn" href="/history">{icon("history", "ico-sm")}<span>History</span></a>
    <a class="btn" href="/settings">{icon("settings", "ico-sm")}<span>Settings</span></a>
  </div>
</div>
"""
    return _shell("KYOKO — 404", "", body, default_theme=default_theme)


def render_home_page(manager, port, token):
    s = dict(manager.settings)
    theme = s.get("theme", "dark")
    tf = s.get("time_format", "12h")
    dl_dir = html_lib.escape(str(s.get("download_dir", CONFIG["WORK_DIR"])))
    local_url = f"http://127.0.0.1:{port}"
    daemon_cmd = f"cd ~/kyoko && python3 kyoko.py --daemon --port {port}"
    colab_cmd = "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py"
    lan_state = "LAN Allowlist Enabled" if s.get("lan_enabled") else "Loopback-Only (127.0.0.1)"
    priv_state = "SOCKS5 IP Masking ON" if s.get("privacy_mask_ip") else "Direct Local Mode"

    features = [
        ("zap", "Parallel aria2 Engine", "Runs concurrent BitTorrent and magnet transfers with real-time speed graphs and adaptive limits."),
        ("torrent", "Multi-Source Search & URL Detector", "Search public indexes or paste any custom torrent page URL to auto-extract magnets inline."),
        ("upload_cloud", "BEncode Torrent Creator", "Package any local file or folder into a real .torrent file and shareable Magnet URI with zero disk duplication."),
        ("shield", "12+ Privacy & E2EE Layers", "AES-256-GCM encrypted local vault, SSRF guard, live TCP proxy kill-switch, and 1-click Panic Wipe."),
        ("scan_shield", "SHA-512 Verification & Scan", "Verify downloaded payloads against SHA-512 checksums and flag risky executables before opening."),
        ("archive", "Smart ZIP Packaging", "Stream single files directly without re-zipping, or auto-zip multi-file folders with configurable compression."),
        ("sliders", "Standard & Advanced Settings", "Clean everyday defaults out of the box, with full engine, RSS, and security controls one toggle away."),
        ("history", "Searchable Transfer History", "Filter past transfers with regex, copy exact disk paths, and prune records by custom date or time range."),
        ("terminal", "Terminal, Web & Colab Ready", "Use the interactive terminal TUI, standalone local web workspace, Chrome extension, or Google Colab."),
    ]
    features_html = "".join(
        f'<div class="feature-card"><span class="feature-icon">{icon(ico, "ico")}</span><div class="feature-title">{title}</div><div class="feature-desc">{desc}</div></div>'
        for ico, title, desc in features
    )

    body_html = f"""
  <div class="offline-banner" id="home-offline-banner" role="alert">
    <div class="offline-banner-l">
      {icon("alert", "ico")}
      <span><strong>Local daemon disconnected.</strong> Restart it in your terminal: <code>{html_lib.escape(daemon_cmd)}</code></span>
    </div>
    <button class="btn btn-sm" type="button" onclick="pollHome()">Retry</button>
  </div>

  <div class="hm">
    <section class="hm-hero">
      <div class="hm-hero-text">
        <h1 class="hm-title"><strong>One workspace for your transfers.</strong> Parallel BitTorrent, search, and verification, running locally.</h1>
        <p class="hm-lead">KYOKO gives you a fast, local-first transfer engine with multi-source torrent search, custom URL magnet extraction, and encrypted vaults—without leaving your machine.</p>
        <div class="hm-endpoint">
          <code id="kyokoEndpointVal">{html_lib.escape(local_url)}</code>
          <button type="button" class="btn btn-primary btn-sm" onclick="copyHomeText('kyokoEndpointVal', this)">{icon("copy", "ico-sm")}<span>Copy</span></button>
        </div>
        <div class="hm-cta">
          <a href="/dashboard" class="btn btn-primary">{icon("activity", "ico-sm")}<span>Open Dashboard</span></a>
          <a href="/upload" class="btn">{icon("upload_cloud", "ico-sm")}<span>Upload &amp; Create</span></a>
          <a href="/help" class="btn btn-ghost">{icon("help", "ico-sm")}<span>Setup guide</span></a>
        </div>
      </div>
      <div class="hm-art" aria-label="Live runtime preview">
        <div class="hm-term">
          <div class="hm-term-head"><span class="hm-dots"><span></span><span></span><span></span></span><span>kyoko-daemon &middot; local</span></div>
          <div class="hm-term-body">
            <div class="hm-dim">$ cd ~/kyoko &amp;&amp; python3 kyoko.py --daemon --port {port}</div>
            <div class="hm-dim">Bind: 127.0.0.1:{port} &middot; Dir: {dl_dir}</div>
            <div class="hm-line"><span class="hm-prompt">$</span><span id="termCmdText">kyoko add "magnet:?xt=urn:btih:..." --sequential</span><span class="hm-cur" aria-hidden="true"></span></div>
            <div id="termOutText" class="hm-out">&check; Queued &middot; 48 peers connected &middot; SHA-512 verified</div>
          </div>
        </div>
      </div>
    </section>

    <section class="hm-stats" aria-label="Live engine telemetry">
      <div class="hm-stat"><div class="hm-stat-n accent" id="hk-dl">--</div><div class="hm-stat-l">Live download speed</div></div>
      <div class="hm-stat"><div class="hm-stat-n" id="hk-ul">--</div><div class="hm-stat-l">Live upload speed</div></div>
      <div class="hm-stat"><div class="hm-stat-n" id="hk-cnt">--</div><div class="hm-stat-l">Active / completed transfers</div></div>
      <div class="hm-stat"><div class="hm-stat-n ok" id="hk-free">--</div><div class="hm-stat-l">Free storage in workspace</div></div>
    </section>

    <section>
      <div class="hm-sec-head">
        <div class="hm-eyebrow">How it works</div>
        <h2 class="hm-h2">From magnet link to verified files in three steps</h2>
      </div>
      <div class="hm-steps">
        <div class="hm-step"><div class="hm-step-n">01</div><h3>Start locally</h3><p>Launch KYOKO in your terminal, Chrome extension, or Google Colab. Everything binds strictly to loopback by default.</p></div>
        <div class="hm-step"><div class="hm-step-n">02</div><h3>Search or queue</h3><p>Paste magnets, drop .torrent files, search built-in indexes, or drop any webpage URL into the Custom URL Auto-Detector.</p></div>
        <div class="hm-step"><div class="hm-step-n">03</div><h3>Verify and save</h3><p>Inspect individual files, run SHA-512 checks, copy the saved disk path, or stream single files directly to your browser.</p></div>
      </div>
    </section>

    <section id="platform">
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Platform</div>
        <h2 class="hm-h2">Everything you need for fast, clean transfers</h2>
      </div>
      <div class="hm-caps">
        <article class="hm-cap">
          <div class="hm-cap-text">
            <span class="pill">Engine</span>
            <h3>Parallel transfers with live control</h3>
            <p>Manage multiple concurrent downloads with per-torrent file selection, sequential streaming mode, alternative speed limits, and automatic deduplication against your queue and history.</p>
            <a href="/dashboard" class="btn">Open Transfer Dashboard {icon("chevron_right", "ico-sm")}</a>
          </div>
          <div class="hm-specs">
            <div class="hm-spec"><span>Backend</span><strong>aria2c JSON-RPC &middot; Multi-connection</strong></div>
            <div class="hm-spec"><span>Save directory</span><strong class="mono" style="font-size:12.5px;overflow-wrap:anywhere">{dl_dir}</strong></div>
            <div class="hm-spec"><span>Packaging</span><strong>Smart Auto &middot; Direct single-file / ZIP folders</strong></div>
          </div>
        </article>
        <article class="hm-cap">
          <div class="hm-cap-text">
            <span class="pill">Creator</span>
            <h3>Package and seed your own torrents</h3>
            <p>Build spec-compliant BEncode .torrent files and instant Magnet URIs from any local file or directory, with SHA-256 deduplication so you never waste disk space on duplicate copies.</p>
            <a href="/upload" class="btn">Open Upload &amp; Creator {icon("chevron_right", "ico-sm")}</a>
          </div>
          <div class="hm-specs">
            <div class="hm-spec"><span>Format</span><strong>BitTorrent v1 BEncode (.torrent + Magnet)</strong></div>
            <div class="hm-spec"><span>Deduplication</span><strong>SHA-256 content-addressed index</strong></div>
            <div class="hm-spec"><span>Trackers</span><strong>Live public tracker list auto-injected</strong></div>
          </div>
        </article>
      </div>
    </section>

    <section>
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Features</div>
        <h2 class="hm-h2">Everything included</h2>
      </div>
      <div class="features-grid">
        {features_html}
      </div>
    </section>

    <section id="security" class="hm-secure">
      <div>
        <div class="hm-eyebrow">Security</div>
        <h2 class="hm-h2">Built to stay strictly under your control</h2>
        <p class="hm-sub">Zero telemetry, loopback-first networking, and layered cryptographic protection keep your workspace private by default.</p>
      </div>
      <div class="hm-secure-list">
        <div><h3>{lan_state}</h3><p>Bound to 127.0.0.1 with strict CORS and HttpOnly SameSite=Strict session cookies unless you explicitly allowlist LAN peers.</p></div>
        <div><h3>128-Char Token &amp; RSA-2048-PSS</h3><p>Every API request is authenticated with a persistent 128-character token and signed integrity headers.</p></div>
        <div><h3>AES-256-GCM Local Vault</h3><p>Encrypt sensitive history and vault state at rest using PBKDF2-HMAC-SHA512 (200,000 iterations).</p></div>
        <div><h3>{priv_state}</h3><p>Optional SOCKS5 IP masking, live TCP proxy kill-switch, SSRF URL blocking, and 1-click Panic Wipe when you need them.</p></div>
      </div>
    </section>

    <section id="quickstart">
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Quick start</div>
        <h2 class="hm-h2">Run anywhere in seconds</h2>
        <p class="hm-sub">Start the local daemon on Linux, macOS, Windows, or ChromeOS Linux—or launch directly inside Google Colab.</p>
      </div>
      <div class="hm-code-grid">
        <div class="hm-code-card">
          <div class="hm-code-head">
            <span>terminal</span>
            <button type="button" class="btn btn-sm btn-ghost" onclick="copyHomeText('qs-daemon', this)">{icon("copy", "ico-sm")}<span>Copy</span></button>
          </div>
          <pre id="qs-daemon">{html_lib.escape(daemon_cmd)}</pre>
        </div>
        <div class="hm-code-card">
          <div class="hm-code-head">
            <span>google-colab.ipynb</span>
            <button type="button" class="btn btn-sm btn-ghost" onclick="copyHomeText('qs-colab', this)">{icon("copy", "ico-sm")}<span>Copy</span></button>
          </div>
          <pre id="qs-colab">{html_lib.escape(colab_cmd)}</pre>
        </div>
      </div>
    </section>

    <section>
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Workspace</div>
        <h2 class="hm-h2">Jump straight into your tools</h2>
      </div>
      <div class="ws-grid">
        <a href="/dashboard" class="ws-card"><span class="ws-icon">{icon("activity", "ico-lg")}</span><div class="ws-body"><div class="ws-title">Dashboard <code class="mono" style="font-size:12px;color:var(--fg-3)">/dashboard</code></div><div class="ws-desc">Live transfer queue, search drawer, and file inspector.</div></div><span class="ws-go">{icon("chevron_right", "ico")}</span></a>
        <a href="/upload" class="ws-card"><span class="ws-icon">{icon("upload_cloud", "ico-lg")}</span><div class="ws-body"><div class="ws-title">Upload <code class="mono" style="font-size:12px;color:var(--fg-3)">/upload</code></div><div class="ws-desc">Create real .torrent files and magnets from local files.</div></div><span class="ws-go">{icon("chevron_right", "ico")}</span></a>
        <a href="/history" class="ws-card"><span class="ws-icon">{icon("history", "ico-lg")}</span><div class="ws-body"><div class="ws-title">History <code class="mono" style="font-size:12px;color:var(--fg-3)">/history</code></div><div class="ws-desc">Search completed transfers, copy paths, or save copies.</div></div><span class="ws-go">{icon("chevron_right", "ico")}</span></a>
      </div>
    </section>

    <section id="faq">
      <div class="hm-sec-head">
        <div class="hm-eyebrow">FAQ</div>
        <h2 class="hm-h2">Questions, answered</h2>
      </div>
      <div class="hm-faq">
        <details class="hm-faq-item"><summary>Where are downloaded files saved by default?</summary><p>On Linux, macOS, Windows, and ChromeOS Linux, KYOKO saves downloads to <code class="mono">~/Downloads/KYOKO</code> and state to <code class="mono">~/.kyoko</code>. You can change the download directory anytime in Settings.</p></details>
        <details class="hm-faq-item"><summary>Why does the web UI need the local daemon running?</summary><p>Browsers cannot open raw UDP/TCP BitTorrent sockets or write directly to your filesystem. The lightweight Python daemon runs locally on <code class="mono">127.0.0.1:{port}</code> to power aria2 transfers and local file operations.</p></details>
        <details class="hm-faq-item"><summary>Does KYOKO collect telemetry or send data to external servers?</summary><p>No. All queue state, settings, and encrypted vaults stay strictly on your own machine. Outbound requests happen only when you explicitly run a search, fetch trackers, or start a transfer.</p></details>
        <details class="hm-faq-item"><summary>How do I switch between clean and detailed transfer cards?</summary><p>Open Settings &rarr; Display &amp; ZIP to choose Minimal, Balanced, or Detailed card density, and configure whether single files download directly or as ZIP archives.</p></details>
      </div>
    </section>

    <section class="hm-final">
      <h2 class="hm-h2">Ready to start downloading?</h2>
      <p class="hm-sub">Open the live transfer dashboard or customize your engine settings.</p>
      <div class="hm-cta" style="justify-content:center;">
        <a href="/dashboard" class="btn btn-primary">{icon("activity", "ico-sm")}<span>Open Dashboard</span></a>
        <a href="/settings" class="btn">{icon("settings", "ico-sm")}<span>Settings</span></a>
      </div>
    </section>
  </div>
"""

    script = f"""
const API_TOKEN = {json.dumps(token)};
window.KYOKO_TIME_FORMAT = {json.dumps(tf)};

function fmtB(n) {{
  n = Number(n || 0);
  const u = ['B', 'KB', 'MB', 'GB', 'TB'];
  let i = 0; while (n >= 1024 && i < u.length - 1) {{ n /= 1024; i++; }}
  return n.toFixed(i ? 1 : 0) + ' ' + u[i];
}}

function copyHomeText(id, btn) {{
  const el = document.getElementById(id);
  if (!el) return;
  const text = el.textContent || '';
  const done = () => {{
    if (btn) {{
      const sp = btn.querySelector('span');
      const prev = sp ? sp.textContent : '';
      if (sp) sp.textContent = 'Copied';
      setTimeout(() => {{ if (sp) sp.textContent = prev || 'Copy'; }}, 1400);
    }}
  }};
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(done).catch(() => {{}});
  }}
}}

(function cyclePreview() {{
  const demos = [
    {{ cmd: 'kyoko add "magnet:?xt=urn:btih:..." --sequential', out: '\u2713 Queued \u00b7 48 peers connected \u00b7 SHA-512 verified' }},
    {{ cmd: 'kyoko search "ubuntu 24.04 lts" --min-seeders 50', out: '\u2713 18 verified results across 4 sources in 0.6s' }},
    {{ cmd: 'kyoko create ./release-v2 --dedupe sha256', out: '\u2713 Built release-v2.torrent \u00b7 Magnet URI ready' }},
    {{ cmd: 'kyoko vault verify --cipher aes-256-gcm', out: '\u2713 Vault integrity OK \u00b7 Loopback-only guard active' }}
  ];
  let idx = 0;
  setInterval(() => {{
    idx = (idx + 1) % demos.length;
    const c = document.getElementById('termCmdText');
    const o = document.getElementById('termOutText');
    if (c) c.textContent = demos[idx].cmd;
    if (o) o.textContent = demos[idx].out;
  }}, 3800);
}})();

let _homeFails = 0;
function setHomeOffline(offline) {{
  const b = document.getElementById('home-offline-banner');
  if (b) b.classList.toggle('show', Boolean(offline));
  if (offline) {{
    const dl = document.getElementById('hk-dl');
    const ul = document.getElementById('hk-ul');
    const cnt = document.getElementById('hk-cnt');
    const fr = document.getElementById('hk-free');
    if (dl) dl.textContent = 'Offline';
    if (ul) ul.textContent = '--';
    if (cnt) cnt.textContent = '--';
    if (fr) fr.textContent = '--';
  }}
}}

async function pollHome() {{
  try {{
    const res = await fetch('/api/poll', {{
      method: 'POST', credentials: 'same-origin',
      headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
      body: '{{}}'
    }});
    if (!res.ok) throw new Error('HTTP ' + res.status);
    const st = await res.json();
    if (!st || !Array.isArray(st.jobs)) throw new Error('Invalid state');
    _homeFails = 0;
    setHomeOffline(false);
    const dl = document.getElementById('hk-dl');
    const ul = document.getElementById('hk-ul');
    const cnt = document.getElementById('hk-cnt');
    const fr = document.getElementById('hk-free');
    if (dl) dl.textContent = fmtB(st.agg_dl) + '/s';
    if (ul) ul.textContent = fmtB(st.agg_ul) + '/s';
    if (cnt) cnt.textContent = (st.active_cnt || 0) + ' / ' + (st.done_cnt || 0);
    if (fr) fr.textContent = fmtB(st.vm_free);
  }} catch (e) {{
    _homeFails += 1;
    if (_homeFails >= 2) setHomeOffline(true);
  }}
}}
pollHome();
setInterval(pollHome, 2500);
"""
    return f"""<!doctype html>
<html lang="en" data-theme="{theme}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KYOKO</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}</style>
<script>{THEME_INIT_SCRIPT}</script>
</head>
<body>
{render_topbar(active="home", standalone=True)}
<main class="page hm-page">
{body_html}
</main>
{render_home_footer()}
<div class="toast" id="toast"></div>
<script>{THEME_TOGGLE_SCRIPT}</script>
<script>{script}</script>
</body>
</html>"""
