"""Transfer History page (/history) renderer."""

import json
from kyoko.config import CONFIG
from kyoko.ui.components import render_custom_dropdown, render_shell as _shell
from kyoko.ui.icons import icon

def render_history_page(port, token, default_theme="system", time_format="12h"):
    cats = CONFIG.get("categories", ["Default", "Movies", "TV", "Games", "Software", "Music", "Anime", "Books"])
    cat_dd = render_custom_dropdown(
        "h-cat", [("all", "All Categories")] + [(c, c) for c in cats],
        selected_value="all", onchange="hPage=1;loadHistory()", aria_label="Filter category", style="min-width:146px"
    )
    st_dd = render_custom_dropdown(
        "h-status",
        [("all", "All Statuses"), ("complete", "Completed"), ("seeding", "Seeding"), ("error", "Errors"), ("removed", "Removed")],
        selected_value="all", onchange="hPage=1;loadHistory()", aria_label="Filter status", style="min-width:136px"
    )
    sort_dd = render_custom_dropdown(
        "h-sort",
        [("newest", "Newest first"), ("oldest", "Oldest first"), ("size", "Largest first"), ("name", "Name (A–Z)")],
        selected_value="newest", onchange="hPage=1;loadHistory()", aria_label="Sort history", class_name="align-right", style="min-width:142px"
    )

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">History</h1>
    <p class="page-sub">Searchable ledger of completed, seeded, and removed transfers.</p>
  </div>
  <div class="page-actions">
    <button class="btn" type="button" onclick="openPruneModal()">{icon("calendar", "ico-sm")}<span>Prune Range</span></button>
    <button class="btn danger" type="button" onclick="clearAllHistory()">{icon("trash", "ico-sm")}<span>Clear All</span></button>
  </div>
</div>

<section class="panel flush" aria-label="History records">
  <div class="hist-subhead">
    <div class="hist-filters">
      <div class="search">
        {icon("search", "ico-sm")}
        <input id="h-search" type="search" placeholder="Search history (regex active)..." oninput="hPage=1;loadHistory()">
      </div>
      {cat_dd}
      {st_dd}
      {sort_dd}
    </div>
  </div>

  <div id="h-bulk" class="bulk-bar" hidden>
    <span id="h-bulk-cnt">0 selected</span>
    <div class="cluster">
      <button class="btn sm ghost" type="button" onclick="hSel.clear();loadHistory()">Clear</button>
      <button class="btn sm danger" type="button" onclick="bulkDeleteHistory()">{icon("trash", "ico-sm")}<span>Delete Selected</span></button>
    </div>
  </div>

  <div id="h-list" class="list"></div>

  <div class="pager" id="h-pager" hidden>
    <span id="h-pinfo"></span>
    <div class="cluster">
      <button class="pager-btn" id="h-prev" type="button" onclick="if(hPage>1){{hPage--;loadHistory();}}">Previous</button>
      <button class="pager-btn" id="h-next" type="button" onclick="hPage++;loadHistory();">Next</button>
    </div>
  </div>
</section>

<div class="modal-backdrop" id="prune-modal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-card">
    <div class="modal-head">
      <h3 class="modal-title">Prune History by Date</h3>
      <button class="icon-btn sm" type="button" onclick="document.getElementById('prune-modal').classList.remove('open')">{icon("x", "ico")}</button>
    </div>
    <p class="modal-text">Remove history records recorded between two dates. Downloaded files on disk are not deleted.</p>
    <div class="modal-body">
      <div class="field"><label for="prune-from">From</label><input id="prune-from" class="input" type="date"></div>
      <div class="field"><label for="prune-to">To</label><input id="prune-to" class="input" type="date"></div>
    </div>
    <div class="modal-actions">
      <button class="btn" type="button" onclick="document.getElementById('prune-modal').classList.remove('open')">Cancel</button>
      <button class="btn danger" type="button" onclick="confirmPruneRange()">Prune Records</button>
    </div>
  </div>
</div>
"""

    script = f"""
const TOKEN = {json.dumps(str(token))};
let hPage = 1;
let hSel = new Set();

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

async function loadHistory() {{
  const q = (document.getElementById('h-search').value || '').trim();
  const cat = document.getElementById('h-cat').value;
  const st = document.getElementById('h-status').value;
  const sort = document.getElementById('h-sort').value;
  const res = await api('action', {{ action: 'get_history', query: q, regex: true, category: cat, status: st, sort, page: hPage, page_size: 20 }});
  const items = res.items || [];
  const totalPages = res.total_pages || 1;
  const box = document.getElementById('h-list');
  document.getElementById('h-bulk').hidden = hSel.size === 0;
  document.getElementById('h-bulk-cnt').textContent = hSel.size + ' selected';

  if (!items.length) {{
    box.innerHTML = '<div class="empty"><h3>No history records</h3><p class="muted">Completed or removed transfers will appear here.</p></div>';
    document.getElementById('h-pager').hidden = true;
    return;
  }}
  box.innerHTML = items.map(it => {{
    const id = String(it.id || '');
    const cls = (it.status === 'complete' || it.status === 'seeding') ? 'success' : (it.status === 'error' ? 'bad' : '');
    return `
      <div class="list-item">
        <div class="list-main">
          <input type="checkbox" ${{hSel.has(id) ? 'checked' : ''}} onchange="toggleHSel('${{esc(id)}}', this.checked)">
          <div style="min-width:0;flex:1">
            <div class="list-name">${{esc(it.name || 'Unnamed')}}</div>
            <div class="list-meta">
              <span class="badge ${{cls}}">${{esc(it.status || 'done')}}</span>
              <span class="badge">${{esc(it.category || 'Default')}}</span>
              <span class="mono">${{fmtBytes(it.total_bytes || it.size || 0)}}</span>
              <span>${{window.kyokoFmtTime(it.finished_at || it.added_at)}}</span>
            </div>
          </div>
        </div>
        <div class="cluster">
          ${{it.magnet ? `<button class="btn sm" type="button" onclick="requeueItem(${{JSON.stringify(it.magnet)}}, ${{JSON.stringify(it.category || 'Default')}})">Re-queue</button>` : ''}}
          <button class="btn sm danger" type="button" onclick="deleteHistoryItem('${{esc(id)}}')">Delete</button>
        </div>
      </div>`;
  }}).join('');

  const pager = document.getElementById('h-pager');
  pager.hidden = totalPages <= 1;
  if (!pager.hidden) {{
    document.getElementById('h-pinfo').textContent = 'Page ' + hPage + ' of ' + totalPages;
    document.getElementById('h-prev').disabled = hPage <= 1;
    document.getElementById('h-next').disabled = hPage >= totalPages;
  }}
}}

function toggleHSel(id, on) {{
  if (on) hSel.add(id); else hSel.delete(id);
  document.getElementById('h-bulk').hidden = hSel.size === 0;
  document.getElementById('h-bulk-cnt').textContent = hSel.size + ' selected';
}}
async function requeueItem(magnet, category) {{
  const r = await api('add', {{ text: magnet, category }});
  window.showToast(r.ok ? 'Added back to Hub queue' : (r.error || 'Failed'), !r.ok);
}}
async function deleteHistoryItem(id) {{
  const r = await api('action', {{ action: 'delete_history', id }});
  if (r.ok) {{ hSel.delete(id); loadHistory(); window.showToast('Removed record'); }}
}}
async function bulkDeleteHistory() {{
  const r = await api('action', {{ action: 'bulk_delete_history', ids: Array.from(hSel) }});
  if (r.ok) {{ hSel.clear(); loadHistory(); window.showToast('Deleted selected records'); }}
}}
async function clearAllHistory() {{
  if (!confirm('Clear all history records? Downloaded files on disk are kept.')) return;
  const r = await api('action', {{ action: 'clear_history' }});
  if (r.ok) {{ hSel.clear(); loadHistory(); window.showToast('History cleared'); }}
}}
function openPruneModal() {{ document.getElementById('prune-modal').classList.add('open'); }}
async function confirmPruneRange() {{
  const from = document.getElementById('prune-from').value;
  const to = document.getElementById('prune-to').value;
  if (!from || !to) {{ window.showToast('Select both start and end dates', true); return; }}
  const r = await api('action', {{ action: 'delete_history_range', start_date: from, end_date: to }});
  if (r.ok) {{
    document.getElementById('prune-modal').classList.remove('open');
    loadHistory();
    window.showToast('Pruned ' + (r.deleted || 0) + ' record(s)');
  }} else window.showToast(r.error || 'Prune failed', true);
}}
loadHistory();
"""
    return _shell("History", "history", body, script, default_theme=default_theme, time_format=time_format, page_cls="wide", surface_app=True)

