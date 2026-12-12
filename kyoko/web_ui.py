# KYOKO Full-Page Dashboard

import json
import uuid
from .assets import KYOKO_LOGO_DATA_URI
from .ui_tokens import (
    get_kyoko_css,
    render_svg,
    render_topbar,
    render_footer,
    render_theme_boot_script,
)


def build_ui_html(dl_port, dl_token, standalone=False, default_theme="dark"):
    root_id = f"kyoko_{uuid.uuid4().hex[:8]}"

    extra_css = """
    /* ---------- Full-Page Dashboard Layout ---------- */
    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(5, minmax(0, 1fr)) minmax(200px, 1.4fr);
      gap: 12px;
    }
    .kpi {
      background: var(--surface-0);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-lg);
      padding: 13px 15px;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
      min-width: 0;
    }
    .kpi-label { font-size: 11.5px; color: var(--fg-3); letter-spacing: 0.02em; }
    .kpi-val {
      font-family: var(--font-serif);
      font-size: 24px;
      line-height: 1.2;
      margin-top: 3px;
      font-variant-numeric: tabular-nums;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .kpi-val.accent { color: var(--accent); }
    .kpi-val.ok { color: var(--success); }
    .kpi-sub { font-size: 12px; color: var(--fg-3); margin-top: 3px; font-variant-numeric: tabular-nums; }
    .spark-wrap { width: 100%; height: 42px; margin-top: 4px; }

    /* ---------- Add Panel ---------- */
    .add-panel {
      background: var(--surface-0);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-xl);
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 11px;
    }
    .add-panel.drag { border-color: var(--accent); background: var(--accent-soft); }
    .add-textarea {
      width: 100%;
      min-height: 54px;
      max-height: 140px;
      resize: vertical;
      background: var(--surface-1);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-md);
      padding: 10px 12px;
      font-family: var(--font-mono);
      font-size: 13px;
      color: var(--fg);
      transition: border-color 0.14s ease;
    }
    .add-textarea:focus { border-color: var(--accent); background: var(--surface-0); outline: none; }
    .add-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }
    .add-left, .add-right { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
    .staged-chips { display: flex; gap: 6px; flex-wrap: wrap; }
    .chip {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 3px 10px;
      border-radius: var(--radius-full);
      background: var(--surface-2);
      border: 1px solid var(--border-subtle);
      font-size: 12px;
      color: var(--fg-2);
    }

    /* ---------- Queue Toolbar ---------- */
    .toolbar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }
    .pill-group {
      display: inline-flex;
      align-items: center;
      gap: 4px;
      padding: 3px;
      border-radius: var(--radius-lg);
      background: var(--surface-0);
      border: 1px solid var(--border-subtle);
      flex-wrap: wrap;
    }
    .pill-btn {
      height: 28px;
      padding: 0 11px;
      border-radius: var(--radius-md);
      font-size: 12.5px;
      color: var(--fg-3);
      transition: background-color 0.14s ease, color 0.14s ease;
    }
    .pill-btn:hover { background: var(--hover); color: var(--fg); }
    .pill-btn.active { background: var(--accent); color: var(--accent-fg); font-weight: 500; }
    .filter-input {
      height: 34px;
      width: 220px;
      padding: 0 12px;
      font-size: 13px;
    }

    /* ---------- Queue List ---------- */
    .queue-wrap {
      display: flex;
      flex-direction: column;
      gap: 10px;
      flex: 1;
    }
    .job-card {
      background: var(--surface-0);
      border: 1px solid var(--border-subtle);
      border-radius: var(--radius-xl);
      padding: 15px 18px;
      display: flex;
      flex-direction: column;
      gap: 10px;
      transition: border-color 0.15s ease;
    }
    .job-card:hover { border-color: var(--border-medium); }
    .job-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .job-title-group {
      display: flex;
      align-items: center;
      gap: 9px;
      min-width: 0;
      flex: 1;
    }
    .job-id {
      font-family: var(--font-mono);
      font-size: 11.5px;
      padding: 2px 7px;
      border-radius: var(--radius-sm);
      background: var(--surface-2);
      color: var(--fg-3);
      flex-shrink: 0;
    }
    .job-name {
      font-size: 14.5px;
      font-weight: 500;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .cat-tag {
      font-size: 11px;
      padding: 2px 8px;
      border-radius: var(--radius-full);
      background: var(--surface-2);
      color: var(--fg-2);
      flex-shrink: 0;
    }
    .state-badge {
      font-size: 11.5px;
      font-weight: 500;
      padding: 2px 9px;
      border-radius: var(--radius-full);
      flex-shrink: 0;
    }
    .state-badge.downloading, .state-badge.resolving { background: var(--accent-soft); color: var(--accent); }
    .state-badge.complete { background: var(--success-soft); color: var(--success); }
    .state-badge.paused, .state-badge.queued { background: var(--warning-soft); color: var(--warning); }
    .state-badge.error { background: var(--error-soft); color: var(--error); }
    .state-badge.syncing_drive, .state-badge.packaging { background: var(--accent-soft); color: var(--accent); }

    .pbar {
      width: 100%;
      height: 6px;
      border-radius: var(--radius-full);
      background: var(--surface-2);
      overflow: hidden;
    }
    .pbar-fill {
      height: 100%;
      border-radius: var(--radius-full);
      background: var(--accent);
      transition: width 0.25s ease;
    }
    .pbar-fill.done { background: var(--success-dot); }
    .pbar-fill.err { background: var(--error-dot); }

    .job-bottom {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    .job-metrics {
      display: flex;
      align-items: center;
      gap: 14px;
      font-size: 12.5px;
      color: var(--fg-3);
      flex-wrap: wrap;
    }
    .job-metrics strong { color: var(--fg-2); font-weight: 500; }
    .job-actions { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
    .job-note { font-size: 12px; color: var(--fg-3); }
    .job-note.err { color: var(--error); }
    .job-note.ok { color: var(--success); }

    .empty-state {
      background: var(--surface-0);
      border: 1px dashed var(--border-medium);
      border-radius: var(--radius-xl);
      padding: 48px 20px;
      text-align: center;
      color: var(--fg-3);
    }
    .empty-state h3 { font-family: var(--font-serif); font-size: 20px; font-weight: 400; color: var(--fg); margin-bottom: 6px; }

    /* ---------- Slide-Over Drawer (Inspector & Search) ---------- */
    .drawer-scrim {
      position: fixed;
      inset: 0;
      background: var(--scrim);
      z-index: 400;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.18s ease;
    }
    .drawer-scrim.open { opacity: 1; pointer-events: auto; }
    .drawer {
      position: fixed;
      top: 0;
      right: 0;
      bottom: 0;
      width: min(560px, 100vw);
      background: var(--bg);
      border-left: 1px solid var(--border-subtle);
      box-shadow: var(--shadow-lg);
      z-index: 410;
      display: flex;
      flex-direction: column;
      transform: translateX(100%);
      transition: transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
    }
    .drawer.open { transform: translateX(0); }
    .drawer-head {
      padding: 16px 20px;
      border-bottom: 1px solid var(--border-subtle);
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
    }
    .drawer-title {
      font-family: var(--font-serif);
      font-size: 20px;
      font-weight: 400;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
    .drawer-tabs {
      display: flex;
      gap: 4px;
      padding: 10px 20px;
      border-bottom: 1px solid var(--border-subtle);
      background: var(--bg-side);
    }
    .drawer-body {
      flex: 1;
      overflow-y: auto;
      padding: 18px 20px;
      display: flex;
      flex-direction: column;
      gap: 14px;
    }
    .file-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 10px;
      border-radius: var(--radius-md);
      background: var(--surface-0);
      border: 1px solid var(--border-subtle);
      font-size: 13px;
    }
    .file-row label { display: flex; align-items: center; gap: 9px; min-width: 0; flex: 1; cursor: pointer; }
    .file-row span.fname { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .mini-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
    .mini-table th, .mini-table td { padding: 8px 8px; text-align: left; border-bottom: 1px solid var(--border-subtle); }
    .mini-table th { color: var(--fg-3); font-weight: 500; }

    @media (max-width: 1120px) {
      .kpi-grid { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    }
    @media (max-width: 680px) {
      .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .filter-input { width: 100%; }
    }
    """

    extra_right = f"""
      <button type="button" id="altSpeedBtn" class="icon-btn" title="Toggle Alternative Speed Limits (Turtle Mode)" aria-label="Toggle Alt Speed">
        {render_svg("gauge", 16)}
      </button>
      <button type="button" id="openSearchBtn" class="icon-btn" title="Search Torrents" aria-label="Search Torrents">
        {render_svg("search", 16)}
      </button>
    """

    colab_drive_controls = ""
    if not standalone:
        colab_drive_controls = f"""
          <label class="switch">
            <input id="autoDriveChk" type="checkbox">
            <span>Auto-Sync Drive</span>
          </label>
          <button type="button" id="mountDriveBtn" class="btn sm">{render_svg("cloud", 14)}<span>Connect Drive</span></button>
        """

    dashboard_body = f"""
    <div id="{root_id}" class="workspace">
      <section class="kpi-grid" aria-label="Live telemetry">
        <div class="kpi">
          <div class="kpi-label">Download</div>
          <div id="kpiDl" class="kpi-val accent mono">0.0 B/s</div>
          <div id="kpiPeak" class="kpi-sub mono">Peak 0.0 B/s</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Upload</div>
          <div id="kpiUl" class="kpi-val mono">0.0 B/s</div>
          <div id="kpiAltBadge" class="kpi-sub">Standard limits</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Queue</div>
          <div id="kpiActive" class="kpi-val">0 Active</div>
          <div id="kpiQueued" class="kpi-sub">0 queued</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Completed</div>
          <div id="kpiDone" class="kpi-val ok">0 Ready</div>
          <div id="kpiTotalBytes" class="kpi-sub mono">0.0 B total</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Storage Free</div>
          <div id="kpiFree" class="kpi-val mono">--</div>
          <div id="kpiTrackers" class="kpi-sub">0 trackers</div>
        </div>
        <div class="kpi">
          <div class="kpi-label">Throughput</div>
          <div id="sparkBox" class="spark-wrap"></div>
        </div>
      </section>

      <section id="addPanel" class="add-panel">
        <textarea id="uriInput" class="add-textarea" placeholder="Paste magnet URIs, info hashes (SHA-1 / Base32 / BTv2), or .torrent URLs — one per line (or drop .torrent files here)"></textarea>
        <div id="stagedFiles" class="staged-chips" hidden></div>
        <div class="add-bar">
          <div class="add-left">
            <input id="torrentFileInput" type="file" accept=".torrent" multiple hidden>
            <button type="button" id="importTorrentBtn" class="btn sm">{render_svg("file", 14)}<span>Import .torrent</span></button>
            <select id="addCatSelect" class="select" style="height:30px;padding:0 10px;font-size:12.5px;" aria-label="Category">
              <option value="Default">Default</option>
            </select>
            <label class="switch" style="font-size:12.5px;">
              <input id="seqChk" type="checkbox">
              <span>Sequential</span>
            </label>
            <label class="switch" style="font-size:12.5px;">
              <input id="startPausedChk" type="checkbox">
              <span>Start paused</span>
            </label>
            {colab_drive_controls}
          </div>
          <div class="add-right">
            <button type="button" id="addQueueBtn" class="btn primary">{render_svg("plus", 15)}<span>Add to Queue</span></button>
          </div>
        </div>
      </section>

      <section class="toolbar">
        <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
          <div id="statusPills" class="pill-group" role="tablist" aria-label="Status filter">
            <button type="button" class="pill-btn active" data-status="all">All</button>
            <button type="button" class="pill-btn" data-status="active">Active</button>
            <button type="button" class="pill-btn" data-status="paused">Paused</button>
            <button type="button" class="pill-btn" data-status="complete">Completed</button>
            <button type="button" class="pill-btn" data-status="error">Errors</button>
          </div>
          <select id="catFilterSelect" class="select" style="height:34px;padding:0 10px;font-size:13px;" aria-label="Filter by category">
            <option value="all">All categories</option>
          </select>
          <input id="queueSearch" class="input filter-input" type="search" placeholder="Filter queue" aria-label="Filter queue">
        </div>
        <div style="display:flex;align-items:center;gap:6px;flex-wrap:wrap;">
          <button type="button" id="pauseAllBtn" class="btn sm">{render_svg("pause", 13)}<span>Pause All</span></button>
          <button type="button" id="resumeAllBtn" class="btn sm">{render_svg("play", 13)}<span>Resume All</span></button>
          <button type="button" id="clearDoneBtn" class="btn sm">{render_svg("trash", 13)}<span>Clear Completed</span></button>
        </div>
      </section>

      <section id="jobsList" class="queue-wrap" aria-live="polite">
        <div class="empty-state">
          <h3>Queue is empty</h3>
          <p>Paste a magnet link, drop a <code class="inline-code">.torrent</code> file, or open Search in the top bar.</p>
        </div>
      </section>
    </div>

    <div id="drawerScrim" class="drawer-scrim"></div>

    <aside id="inspectorDrawer" class="drawer" aria-label="Torrent Inspector">
      <div class="drawer-head">
        <div id="inspTitle" class="drawer-title">Torrent Inspector</div>
        <button type="button" id="closeInspBtn" class="icon-btn" aria-label="Close inspector">{render_svg("x", 18)}</button>
      </div>
      <div id="inspTabs" class="drawer-tabs">
        <button type="button" class="pill-btn active" data-tab="files">Files</button>
        <button type="button" class="pill-btn" data-tab="peers">Peers</button>
        <button type="button" class="pill-btn" data-tab="trackers">Trackers</button>
        <button type="button" class="pill-btn" data-tab="options">Options</button>
      </div>
      <div id="inspBody" class="drawer-body"></div>
    </aside>

    <aside id="searchDrawer" class="drawer" aria-label="Torrent Search">
      <div class="drawer-head">
        <div class="drawer-title">Search Torrents</div>
        <button type="button" id="closeSearchBtn" class="icon-btn" aria-label="Close search">{render_svg("x", 18)}</button>
      </div>
      <div class="drawer-body">
        <div style="display:flex;gap:8px;">
          <input id="torrentSearchInput" class="input" style="flex:1;" type="text" placeholder="Search Linux ISOs, anime, media...">
          <button type="button" id="runSearchBtn" class="btn primary">Search</button>
        </div>
        <div id="searchResults" style="display:flex;flex-direction:column;gap:8px;">
          <div style="font-size:13px;color:var(--fg-3);">Search public open-index torrent feeds and add results with one click.</div>
        </div>
      </div>
    </aside>

    <iframe id="dlFrame" style="display:none;width:0;height:0;border:0;" title="Download stream"></iframe>
    """

    js = f"""
    <script>
    (function() {{
      const ROOT_ID = {json.dumps(root_id)};
      const DL_PORT = {int(dl_port)};
      const DL_TOKEN = {json.dumps(dl_token)};
      const STANDALONE = {"true" if standalone else "false"};
      window.__KYOKO_ACTIVE_INSTANCE__ = ROOT_ID;

      let state = null;
      let statusFilter = "all";
      let catFilter = "all";
      let searchQuery = "";
      let stagedUploads = [];
      let isBusy = false;
      let proxyBaseUrl = null;
      const recentDlGuard = new Map();
      const consumedZips = new Set();

      let activeInspJobId = null;
      let activeInspTab = "files";
      let inspData = null;

      const $ = (id) => document.getElementById(id);
      const toastEl = $("kyokoToast");

      function toast(msg, level) {{
        if (!toastEl) return;
        toastEl.textContent = msg;
        toastEl.className = "toast show " + (level || "");
        clearTimeout(window.__kyokoToastTimer);
        window.__kyokoToastTimer = setTimeout(() => toastEl.classList.remove("show"), 3200);
      }}

      function esc(s) {{
        return String(s || "").replace(/[&<>"']/g, m => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[m]));
      }}

      function fmtBytes(n) {{
        n = Math.max(0, Number(n) || 0);
        const u = ["B", "KB", "MB", "GB", "TB"];
        let i = 0;
        while (n >= 1024 && i < u.length - 1) {{ n /= 1024; i++; }}
        return (i >= 3 ? n.toFixed(2) : n.toFixed(1)) + " " + u[i];
      }}

      function fmtEta(sec) {{
        if (sec === null || sec === undefined || sec < 0 || sec > 604800) return "--";
        sec = Math.floor(sec);
        const h = Math.floor(sec / 3600);
        const m = Math.floor((sec % 3600) / 60);
        const s = sec % 60;
        if (h > 0) return h + "h " + String(m).padStart(2, "0") + "m";
        if (m > 0) return m + "m " + String(s).padStart(2, "0") + "s";
        return s + "s";
      }}

      function toUrlSafeBase64(str) {{
        const bytes = new TextEncoder().encode(str);
        let bin = "";
        for (let i = 0; i < bytes.length; i++) bin += String.fromCharCode(bytes[i]);
        return btoa(bin).replace(/\\+/g, "-").replace(/\\//g, "_").replace(/=+$/, "");
      }}

      async function resolveDownloadBase() {{
        if (STANDALONE) return "";
        if (proxyBaseUrl) return proxyBaseUrl;
        try {{
          if (window.google && google.colab && google.colab.kernel && google.colab.kernel.proxyPort) {{
            const raw = await google.colab.kernel.proxyPort(DL_PORT, {{ cache: true }});
            proxyBaseUrl = String(raw).replace(/\\/+$/, "");
            return proxyBaseUrl;
          }}
        }} catch (_e) {{}}
        return null;
      }}
      resolveDownloadBase();

      async function invoke(ep, payload) {{
        if (STANDALONE) {{
          const res = await fetch("/api/" + ep + "?token=" + encodeURIComponent(DL_TOKEN), {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify(payload || {{}}),
          }});
          return await res.json();
        }}
        const args = ep === "poll" ? [] : [payload || {{}}];
        const out = await google.colab.kernel.invokeFunction("kyoko." + ep, args, {{}});
        const raw = out && out.data && out.data["application/json"];
        return typeof raw === "string" ? JSON.parse(raw) : (raw || {{}});
      }}

      async function runAction(payload) {{
        isBusy = true;
        try {{
          const res = await invoke("action", payload);
          if (res && res.state) applyState(res.state);
          return res;
        }} finally {{
          isBusy = false;
        }}
      }}

      async function triggerLocalDownload(filePath) {{
        const now = Date.now();
        if (now - (recentDlGuard.get(filePath) || 0) < 2500) return false;
        recentDlGuard.set(filePath, now);
        const base = await resolveDownloadBase();
        if (base === null) {{
          toast("Local download stream unavailable in this environment.", "err");
          return false;
        }}
        const url = `${{base}}/download?token=${{encodeURIComponent(DL_TOKEN)}}&p=${{encodeURIComponent(toUrlSafeBase64(filePath))}}`;
        $("dlFrame").src = url;
        const fname = filePath.split("/").pop().split("\\\\").pop() || "file";
        toast(`Downloading "${{fname}}" to device...`, "ok");
        return true;
      }}

      function renderSparkline(samples) {{
        const w = 220, h = 40;
        if (!samples || samples.length < 2) {{
          return `<svg width="100%" height="${{h}}" viewBox="0 0 ${{w}} ${{h}}" preserveAspectRatio="none"><line x1="0" y1="${{h-2}}" x2="${{w}}" y2="${{h-2}}" stroke="var(--border-subtle)" stroke-width="2"/></svg>`;
        }}
        const peak = Math.max(...samples, 1);
        const step = w / (samples.length - 1);
        const pts = samples.map((v, i) => `${{(i * step).toFixed(1)}},${{(h - 3 - (v / peak) * (h - 7)).toFixed(1)}}`).join(" ");
        return `<svg width="100%" height="${{h}}" viewBox="0 0 ${{w}} ${{h}}" preserveAspectRatio="none">
          <polygon points="0,${{h}} ${{pts}} ${{w}},${{h}}" fill="var(--accent-soft)"/>
          <polyline points="${{pts}}" fill="none" stroke="var(--accent)" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>
        </svg>`;
      }}

      function syncCategorySelects(categories) {{
        const cats = Array.isArray(categories) && categories.length ? categories : ["Default"];
        const addSel = $("addCatSelect");
        const curAdd = addSel.value || "Default";
        const newAddHtml = cats.map(c => `<option value="${{esc(c)}}">${{esc(c)}}</option>`).join("");
        if (addSel.dataset.sig !== newAddHtml) {{
          addSel.dataset.sig = newAddHtml;
          addSel.innerHTML = newAddHtml;
          addSel.value = cats.includes(curAdd) ? curAdd : "Default";
        }}
        const filtSel = $("catFilterSelect");
        const curFilt = filtSel.value || "all";
        const newFiltHtml = `<option value="all">All categories</option>` + newAddHtml;
        if (filtSel.dataset.sig !== newFiltHtml) {{
          filtSel.dataset.sig = newFiltHtml;
          filtSel.innerHTML = newFiltHtml;
          filtSel.value = curFilt;
        }}
      }}

      function renderJobs(st) {{
        const listEl = $("jobsList");
        const allJobs = st.jobs || [];
        const q = searchQuery.toLowerCase();
        const filtered = allJobs.filter(j => {{
          if (statusFilter === "active" && !["resolving","downloading","queued","syncing_drive","packaging"].includes(j.status)) return false;
          if (statusFilter === "paused" && j.status !== "paused") return false;
          if (statusFilter === "complete" && j.status !== "complete") return false;
          if (statusFilter === "error" && j.status !== "error") return false;
          if (catFilter !== "all" && (j.category || "Default") !== catFilter) return false;
          if (q && !(j.name || "").toLowerCase().includes(q) && !(j.id || "").toLowerCase().includes(q)) return false;
          return true;
        }});

        if (!filtered.length) {{
          listEl.innerHTML = `<div class="empty-state"><h3>${{allJobs.length ? "No matching transfers" : "Queue is empty"}}</h3><p>${{allJobs.length ? "Try clearing your category or search filter." : "Paste a magnet link, drop a .torrent file, or open Search in the top bar."}}</p></div>`;
          return;
        }}

        const labels = {{
          resolving: "Metadata", downloading: "Downloading", queued: "Queued",
          paused: "Paused", complete: "Completed", error: "Error",
          syncing_drive: "Syncing Drive", packaging: "Archiving"
        }};

        listEl.innerHTML = filtered.map(j => {{
          const done = j.status === "complete";
          const paused = j.status === "paused";
          const active = ["resolving","downloading","queued"].includes(j.status);
          const barCls = done ? "done" : (j.status === "error" ? "err" : "");
          const sizeStr = j.total_bytes ? `${{fmtBytes(j.done_bytes)}} / ${{fmtBytes(j.total_bytes)}}` : fmtBytes(j.done_bytes);
          const saveBtn = done && j.files && j.files.length
            ? `<button type="button" class="btn sm primary" data-act="save_local" data-id="${{esc(j.id)}}">Save to Device</button>`
            : "";
          const driveBtn = (!STANDALONE && done && j.files && j.files.length)
            ? `<button type="button" class="btn sm" data-act="sync_drive" data-id="${{esc(j.id)}}">${{j.drive_path ? "Synced" : "Upload Drive"}}</button>`
            : "";
          return `
            <article class="job-card" data-job-id="${{esc(j.id)}}">
              <div class="job-top">
                <div class="job-title-group">
                  <span class="job-id">${{esc(j.id)}}</span>
                  <span class="job-name" title="${{esc(j.name)}}">${{esc(j.name)}}</span>
                  <span class="cat-tag">${{esc(j.category || "Default")}}</span>
                </div>
                <span class="state-badge ${{esc(j.status)}}">${{labels[j.status] || esc(j.status)}}</span>
              </div>
              <div class="pbar"><div class="pbar-fill ${{barCls}}" style="width:${{Math.min(100, j.pct || 0)}}%"></div></div>
              <div class="job-bottom">
                <div class="job-metrics mono">
                  <span><strong>${{Number(j.pct || 0).toFixed(1)}}%</strong> (${{sizeStr}})</span>
                  <span>DL <strong>${{fmtBytes(j.dl_speed)}}/s</strong></span>
                  <span>UL ${{fmtBytes(j.ul_speed)}}/s</span>
                  <span>Peers <strong>${{j.peers}}</strong> (${{j.seeders}}s)</span>
                  <span>Ratio ${{Number(j.ratio || 0).toFixed(2)}}</span>
                  <span>ETA <strong>${{fmtEta(j.eta)}}</strong></span>
                </div>
                <div class="job-actions">
                  ${{active ? `<button type="button" class="btn sm" data-act="pause" data-id="${{esc(j.id)}}">Pause</button>` : ""}}
                  ${{paused ? `<button type="button" class="btn sm primary" data-act="resume" data-id="${{esc(j.id)}}">Resume</button>` : ""}}
                  ${{saveBtn}}
                  ${{driveBtn}}
                  <button type="button" class="btn sm" data-act="inspect" data-id="${{esc(j.id)}}">Inspect</button>
                  <button type="button" class="btn sm ghost" data-act="move_up" data-id="${{esc(j.id)}}" title="Move up" aria-label="Move up">↑</button>
                  <button type="button" class="btn sm ghost" data-act="move_down" data-id="${{esc(j.id)}}" title="Move down" aria-label="Move down">↓</button>
                  <button type="button" class="btn sm danger" data-act="remove" data-id="${{esc(j.id)}}">Remove</button>
                </div>
              </div>
              ${{j.note ? `<div class="job-note ${{esc(j.note_level || "")}}">${{esc(j.note)}}</div>` : ""}}
            </article>
          `;
        }}).join("");
      }}

      function applyState(st) {{
        state = st;
        const dot = $("kyokoStatusDot");
        if (dot) dot.classList.remove("offline");

        $("kpiDl").textContent = fmtBytes(st.agg_dl) + "/s";
        $("kpiPeak").textContent = "Peak " + fmtBytes(st.peak_dl) + "/s";
        $("kpiUl").textContent = fmtBytes(st.agg_ul) + "/s";
        $("kpiAltBadge").textContent = st.alt_speed_enabled ? "Alt-Speed active" : ("Limit " + (st.speed_limit === "0" ? "Unlimited" : st.speed_limit + "/s"));
        $("kpiActive").textContent = st.active_cnt + " Active";
        $("kpiQueued").textContent = st.queued_cnt + " queued";
        $("kpiDone").textContent = st.done_cnt + " Ready";
        $("kpiTotalBytes").textContent = fmtBytes(st.session_bytes) + " total";
        $("kpiFree").textContent = fmtBytes(st.vm_free);
        $("kpiTrackers").textContent = st.tracker_count + " trackers";
        $("sparkBox").innerHTML = renderSparkline(st.sparkline);

        const altBtn = $("altSpeedBtn");
        if (altBtn) altBtn.classList.toggle("active", Boolean(st.alt_speed_enabled));
        $("seqChk").checked = Boolean(st.sequential);
        const adChk = $("autoDriveChk");
        if (adChk) adChk.checked = Boolean(st.auto_drive);

        syncCategorySelects(st.categories);
        renderJobs(st);

        // One-shot ZIP ready auto-download
        const readyZip = (st.jobs || []).find(j => j.zip_just_ready && !consumedZips.has(j.id));
        if (readyZip) {{
          consumedZips.add(readyZip.id);
          runAction({{ action: "consume_zip_ready", job_id: readyZip.id }}).then(r => {{
            if (r && r.ok && r.path) triggerLocalDownload(r.path);
          }});
        }}
      }}

      // ---------- Drawer Helpers ----------
      function closeDrawers() {{
        $("drawerScrim").classList.remove("open");
        $("inspectorDrawer").classList.remove("open");
        $("searchDrawer").classList.remove("open");
        activeInspJobId = null;
      }}
      $("drawerScrim").addEventListener("click", closeDrawers);
      $("closeInspBtn").addEventListener("click", closeDrawers);
      $("closeSearchBtn").addEventListener("click", closeDrawers);
      document.addEventListener("keydown", (e) => {{ if (e.key === "Escape") closeDrawers(); }});

      async function openInspector(jobId) {{
        activeInspJobId = jobId;
        $("drawerScrim").classList.add("open");
        $("inspectorDrawer").classList.add("open");
        $("inspBody").innerHTML = '<div style="color:var(--fg-3);font-size:13px;">Loading torrent details...</div>';
        const res = await runAction({{ action: "get_details", job_id: jobId }});
        if (!res || !res.ok) {{
          $("inspBody").innerHTML = `<div style="color:var(--error);">${{esc((res && res.error) || "Could not load details.")}}</div>`;
          return;
        }}
        inspData = res;
        $("inspTitle").textContent = res.job.name || jobId;
        renderInspectorTab();
      }}

      function renderInspectorTab() {{
        if (!inspData) return;
        const body = $("inspBody");
        if (activeInspTab === "files") {{
          const files = inspData.files || [];
          if (!files.length) {{
            body.innerHTML = '<div style="color:var(--fg-3);font-size:13px;">Waiting for torrent metadata to list files...</div>';
            return;
          }}
          body.innerHTML = `
            <div style="display:flex;justify-content:space-between;align-items:center;">
              <span style="font-size:13px;color:var(--fg-3);">${{files.length}} file(s) — uncheck files to skip downloading</span>
              <button type="button" id="applyFilesBtn" class="btn sm primary">Apply Selection</button>
            </div>
            <div style="display:flex;flex-direction:column;gap:6px;">
              ${{files.map(f => `
                <div class="file-row">
                  <label>
                    <input type="checkbox" class="file-pick-chk" value="${{f.index}}" ${{f.selected ? "checked" : ""}}>
                    <span class="fname" title="${{esc(f.rel)}}">${{esc(f.rel)}}</span>
                  </label>
                  <span class="mono" style="font-size:12px;color:var(--fg-3);flex-shrink:0;">${{fmtBytes(f.size)}} · ${{f.pct}}%</span>
                </div>
              `).join("")}}
            </div>
          `;
          $("applyFilesBtn").addEventListener("click", async () => {{
            const checked = Array.from(body.querySelectorAll(".file-pick-chk:checked")).map(el => Number(el.value));
            const r = await runAction({{ action: "select_files", job_id: activeInspJobId, indices: checked }});
            toast(r.ok ? `Updated selection (${{checked.length}} file(s)).` : (r.error || "Selection failed."), r.ok ? "ok" : "err");
          }});
        }} else if (activeInspTab === "peers") {{
          const peers = inspData.peers || [];
          if (!peers.length) {{
            body.innerHTML = '<div style="color:var(--fg-3);font-size:13px;">No active peers connected right now.</div>';
            return;
          }}
          body.innerHTML = `
            <table class="mini-table mono">
              <thead><tr><th>Address</th><th>DL</th><th>UL</th><th>Role</th></tr></thead>
              <tbody>
                ${{peers.map(p => `<tr><td>${{esc(p.ip)}}:${{esc(p.port)}}</td><td>${{fmtBytes(p.dl_speed)}}/s</td><td>${{fmtBytes(p.ul_speed)}}/s</td><td>${{p.seeder ? "Seed" : "Peer"}}</td></tr>`).join("")}}
              </tbody>
            </table>
          `;
        }} else if (activeInspTab === "trackers") {{
          const trs = inspData.trackers || [];
          body.innerHTML = `
            <div style="display:flex;flex-direction:column;gap:8px;">
              <textarea id="addTrackersInput" class="add-textarea" style="min-height:66px;" placeholder="Add tracker URLs (udp:// or https://), one per line"></textarea>
              <button type="button" id="addTrackersBtn" class="btn sm primary" style="align-self:flex-start;">Add Trackers</button>
            </div>
            <div style="font-size:12.5px;color:var(--fg-3);margin-top:6px;">Active Trackers (${{trs.length}})</div>
            <div class="mono" style="font-size:12px;display:flex;flex-direction:column;gap:4px;">
              ${{trs.length ? trs.map(t => `<div style="padding:5px 8px;background:var(--surface-0);border:1px solid var(--border-subtle);border-radius:6px;overflow-wrap:anywhere;">${{esc(t)}}</div>`).join("") : '<div style="color:var(--fg-3);">Using DHT / default tracker pool.</div>'}}
            </div>
          `;
          $("addTrackersBtn").addEventListener("click", async () => {{
            const txt = $("addTrackersInput").value;
            const r = await runAction({{ action: "add_trackers", job_id: activeInspJobId, trackers: txt }});
            toast(r.ok ? `Added ${{r.added}} tracker(s).` : (r.error || "Failed to add trackers."), r.ok ? "ok" : "err");
            if (r.ok) $("addTrackersInput").value = "";
          }});
        }} else {{
          const j = inspData.job;
          const cats = (state && state.categories) || ["Default"];
          body.innerHTML = `
            <div class="field"><label>Category</label>
              <select id="optCat" class="select">${{cats.map(c => `<option value="${{esc(c)}}" ${{c === j.category ? "selected" : ""}}>${{esc(c)}}</option>`).join("")}}</select>
            </div>
            <div class="field"><label>Tags (comma-separated)</label>
              <input id="optTags" class="input" type="text" value="${{esc((j.tags || []).join(", "))}}">
            </div>
            <div class="field"><label>Per-Torrent Download Limit (e.g., 0, 2M, 5M)</label>
              <input id="optDl" class="input mono" type="text" value="${{esc(j.dl_limit || "0")}}">
            </div>
            <div class="field"><label>Per-Torrent Upload Limit (e.g., 0, 512K, 1M)</label>
              <input id="optUl" class="input mono" type="text" value="${{esc(j.ul_limit || "0")}}">
            </div>
            <label class="switch"><input id="optSeq" type="checkbox" ${{j.sequential ? "checked" : ""}}><span>Sequential download</span></label>
            <button type="button" id="saveOptBtn" class="btn primary" style="align-self:flex-start;">Save Torrent Options</button>
          `;
          $("saveOptBtn").addEventListener("click", async () => {{
            await runAction({{ action: "set_job_meta", job_id: activeInspJobId, category: $("optCat").value, tags: $("optTags").value, sequential: $("optSeq").checked }});
            const r = await runAction({{ action: "set_job_limits", job_id: activeInspJobId, dl_limit: $("optDl").value, ul_limit: $("optUl").value }});
            toast(r.ok ? "Torrent options updated." : (r.error || "Update failed."), r.ok ? "ok" : "err");
          }});
        }}
      }}

      $("inspTabs").addEventListener("click", (e) => {{
        const btn = e.target.closest("button[data-tab]");
        if (!btn) return;
        activeInspTab = btn.dataset.tab;
        $("inspTabs").querySelectorAll("button").forEach(b => b.classList.toggle("active", b === btn));
        renderInspectorTab();
      }});

      // ---------- Search Drawer ----------
      $("openSearchBtn").addEventListener("click", () => {{
        $("drawerScrim").classList.add("open");
        $("searchDrawer").classList.add("open");
        $("torrentSearchInput").focus();
      }});

      async function doSearch() {{
        const q = $("torrentSearchInput").value.trim();
        if (!q) return;
        const box = $("searchResults");
        box.innerHTML = '<div style="color:var(--fg-3);font-size:13px;">Searching public indexes...</div>';
        const res = await runAction({{ action: "search", query: q }});
        const items = (res && res.results) || [];
        if (!items.length) {{
          box.innerHTML = '<div style="color:var(--fg-3);font-size:13px;">No results found. Try a broader query.</div>';
          return;
        }}
        box.innerHTML = items.map((it, idx) => `
          <div class="file-row" style="align-items:flex-start;flex-direction:column;gap:6px;">
            <div style="font-weight:500;font-size:13.5px;line-height:1.35;">${{esc(it.name)}}</div>
            <div style="display:flex;justify-content:space-between;align-items:center;width:100%;gap:8px;">
              <span class="mono" style="font-size:12px;color:var(--fg-3);">${{it.size ? fmtBytes(it.size) : esc(it.size_label || "")}} · S:${{it.seeders}} L:${{it.leechers}} · ${{esc(it.source)}}</span>
              <button type="button" class="btn sm primary" data-add-idx="${{idx}}">+ Add</button>
            </div>
          </div>
        `).join("");
        box.querySelectorAll("button[data-add-idx]").forEach(btn => {{
          btn.addEventListener("click", async () => {{
            const item = items[Number(btn.dataset.addIdx)];
            const r = await invoke("add", {{ text: item.magnet, files: [], category: $("addCatSelect").value }});
            if (r && r.state) applyState(r.state);
            toast(r.ok ? "Added to KYOKO queue." : (r.error || "Could not add."), r.ok ? "ok" : "err");
          }});
        }});
      }}
      $("runSearchBtn").addEventListener("click", doSearch);
      $("torrentSearchInput").addEventListener("keydown", (e) => {{ if (e.key === "Enter") doSearch(); }});

      // ---------- Add & Drag-Drop ----------
      function renderStaged() {{
        const box = $("stagedFiles");
        if (!stagedUploads.length) {{ box.hidden = true; box.innerHTML = ""; return; }}
        box.hidden = false;
        box.innerHTML = stagedUploads.map((f, i) => `<span class="chip">${{esc(f.name)}} <button type="button" data-rm-file="${{i}}" aria-label="Remove">×</button></span>`).join("");
      }}
      $("stagedFiles").addEventListener("click", (e) => {{
        const b = e.target.closest("[data-rm-file]");
        if (!b) return;
        stagedUploads.splice(Number(b.dataset.rmFile), 1);
        renderStaged();
      }});
      function stageFiles(fileList) {{
        Array.from(fileList || []).forEach(f => {{
          const rd = new FileReader();
          rd.onload = () => {{ stagedUploads.push({{ name: f.name, b64: rd.result }}); renderStaged(); }};
          rd.readAsDataURL(f);
        }});
      }}
      $("importTorrentBtn").addEventListener("click", () => $("torrentFileInput").click());
      $("torrentFileInput").addEventListener("change", (e) => {{ stageFiles(e.target.files); e.target.value = ""; }});
      const addPanel = $("addPanel");
      addPanel.addEventListener("dragover", (e) => {{ e.preventDefault(); addPanel.classList.add("drag"); }});
      addPanel.addEventListener("dragleave", () => addPanel.classList.remove("drag"));
      addPanel.addEventListener("drop", (e) => {{ e.preventDefault(); addPanel.classList.remove("drag"); stageFiles(e.dataTransfer.files); }});

      $("addQueueBtn").addEventListener("click", async () => {{
        const text = $("uriInput").value.trim();
        if (!text && !stagedUploads.length) {{ toast("Paste a magnet URI or import a .torrent file.", "err"); return; }}
        isBusy = true;
        try {{
          const res = await invoke("add", {{
            text,
            files: stagedUploads,
            category: $("addCatSelect").value,
            start_paused: $("startPausedChk").checked,
            auto_drive: $("autoDriveChk") ? $("autoDriveChk").checked : undefined,
          }});
          if (res && res.state) applyState(res.state);
          if (res && res.ok) {{
            $("uriInput").value = "";
            stagedUploads = [];
            renderStaged();
            toast(res.warning || `Added ${{res.added}} item(s) to queue.`, "ok");
          }} else {{
            toast((res && res.error) || "Could not add torrent.", "err");
          }}
        }} finally {{
          isBusy = false;
        }}
      }});

      // ---------- Toolbar & Job Actions ----------
      $("statusPills").addEventListener("click", (e) => {{
        const btn = e.target.closest("button[data-status]");
        if (!btn) return;
        statusFilter = btn.dataset.status;
        $("statusPills").querySelectorAll("button").forEach(b => b.classList.toggle("active", b === btn));
        if (state) renderJobs(state);
      }});
      $("catFilterSelect").addEventListener("change", (e) => {{ catFilter = e.target.value; if (state) renderJobs(state); }});
      $("queueSearch").addEventListener("input", (e) => {{ searchQuery = e.target.value.trim(); if (state) renderJobs(state); }});

      $("altSpeedBtn").addEventListener("click", async () => {{
        const r = await runAction({{ action: "toggle_alt_speed" }});
        if (r && r.ok) toast(r.state.alt_speed_enabled ? "Alt-Speed (Turtle Mode) enabled." : "Standard speed limits restored.", "ok");
      }});
      $("seqChk").addEventListener("change", (e) => runAction({{ action: "set_sequential", enabled: e.target.checked }}));
      if ($("autoDriveChk")) $("autoDriveChk").addEventListener("change", (e) => runAction({{ action: "set_auto_drive", enabled: e.target.checked }}));
      if ($("mountDriveBtn")) $("mountDriveBtn").addEventListener("click", () => runAction({{ action: "mount_drive" }}));
      $("pauseAllBtn").addEventListener("click", () => runAction({{ action: "pause_all" }}));
      $("resumeAllBtn").addEventListener("click", () => runAction({{ action: "resume_all" }}));
      $("clearDoneBtn").addEventListener("click", () => runAction({{ action: "clear_finished" }}));

      $("jobsList").addEventListener("click", async (e) => {{
        const btn = e.target.closest("button[data-act]");
        if (!btn) return;
        const act = btn.dataset.act;
        const jid = btn.dataset.id;
        if (act === "inspect") {{ openInspector(jid); return; }}
        if (act === "move_up") {{ await runAction({{ action: "move_job", job_id: jid, direction: "up" }}); return; }}
        if (act === "move_down") {{ await runAction({{ action: "move_job", job_id: jid, direction: "down" }}); return; }}
        if (act === "save_local") {{
          const job = state && (state.jobs || []).find(x => x.id === jid);
          if (!job || !job.files || !job.files.length) return;
          if (job.files.length === 1) {{
            triggerLocalDownload(job.files[0].full);
          }} else {{
            const zr = await runAction({{ action: "prepare_zip", job_id: jid }});
            if (zr && zr.ok && zr.ready && zr.path) triggerLocalDownload(zr.path);
            else if (zr && zr.ok) toast("Preparing Zip64 archive — download will start automatically.", "ok");
            else toast((zr && zr.error) || "Archive failed.", "err");
          }}
          return;
        }}
        await runAction({{ action: act, job_id: jid }});
      }});

      async function pollLoop() {{
        if (window.__KYOKO_ACTIVE_INSTANCE__ !== ROOT_ID) return;
        if (!isBusy) {{
          try {{
            const st = await invoke("poll");
            if (st && st.jobs) applyState(st);
          }} catch (_err) {{
            const dot = $("kyokoStatusDot");
            if (dot) dot.classList.add("offline");
          }}
        }}
        setTimeout(pollLoop, 900);
      }}
      pollLoop();
    }})();
    </script>
    """

    if not standalone:
        return f"""
        <div class="kyoko-colab-host">
          <style>{get_kyoko_css()}{extra_css}</style>
          {render_theme_boot_script(default_theme)}
          {render_topbar(active="dashboard", is_online=True, extra_right_html=extra_right)}
          {dashboard_body}
          {render_footer()}
          <div id="kyokoToast" class="toast" role="status" aria-live="polite"></div>
          {js}
        </div>
        """

    return f"""<!DOCTYPE html>
<html lang="en" class="{"dark" if default_theme == "dark" else ""}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>KYOKO</title>
  <link rel="icon" href="{KYOKO_LOGO_DATA_URI}">
  <style>{get_kyoko_css()}{extra_css}</style>
  {render_theme_boot_script(default_theme)}
</head>
<body>
  {render_topbar(active="dashboard", is_online=True, extra_right_html=extra_right)}
  {dashboard_body}
  {render_footer()}
  <div id="kyokoToast" class="toast" role="status" aria-live="polite"></div>
  {js}
</body>
</html>"""
