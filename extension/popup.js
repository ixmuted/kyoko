// extension/popup.js — KYOKO Extension Popup v2.0
// Zero inline handlers (MV3 CSP-safe), working Auto-Sync, 4-mode engine routing,
// source dropdown search, Copy Hash / Copy Magnet, and equal Light/Dark theme switcher.

const $ = (id) => document.getElementById(id);

const state = {
  port: 6888,
  token: "",
  engineMode: "auto",
  theme: "dark",
  autoIntercept: false,
  online: false,
  localItems: [],
  webrtcQueue: [],
  customSearchUrls: [],
  pollTimer: null,
};

let toastTimer = null;
function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("is-show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("is-show"), 2000);
}

function fmtSpeed(bps) {
  const n = Number(bps) || 0;
  if (n < 1024) return `${Math.round(n)} B/s`;
  if (n < 1048576) return `${(n / 1024).toFixed(1)} KB/s`;
  return `${(n / 1048576).toFixed(2)} MB/s`;
}

function extractHash(uri) {
  const s = String(uri || "").trim();
  const m1 = s.match(/urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})/i);
  if (m1) return m1[1].toLowerCase();
  const m2 = s.match(/urn:btmh:1220([a-fA-F0-9]{64})/i);
  if (m2) return m2[1].toLowerCase();
  return /^[a-fA-F0-9]{40}$/.test(s) ? s.toLowerCase() : "";
}

async function copyText(text, label) {
  if (!text) { showToast(`No ${label} available`); return; }
  try {
    await navigator.clipboard.writeText(text);
    showToast(`Copied ${label}`);
  } catch (_e) {
    showToast("Clipboard blocked");
  }
}

function applyTheme(theme) {
  const t = theme === "light" ? "light" : "dark";
  state.theme = t;
  document.documentElement.setAttribute("data-theme", t);
  document.querySelectorAll(".theme-btn").forEach((b) => {
    b.classList.toggle("is-active", b.dataset.themeVal === t);
  });
}

function renderModeUI() {
  const labels = { auto: "Auto", normal: "Normal", webtorrent: "WebRTC", both: "Both" };
  $("footMode").textContent = `Mode: ${labels[state.engineMode] || "Auto"}`;
  document.querySelectorAll("#modeGrid .seg-btn").forEach((b) => {
    b.classList.toggle("is-active", b.dataset.mode === state.engineMode);
  });
}

function renderStatus() {
  const pill = $("statusPill");
  const text = $("statusText");
  pill.classList.remove("is-online", "is-webrtc", "is-offline");
  if (state.online) {
    pill.classList.add("is-online");
    text.textContent = state.engineMode === "both" ? "Local + WebRTC" : "Local Hub";
  } else if (state.engineMode === "normal") {
    pill.classList.add("is-offline");
    text.textContent = "Offline (Normal)";
  } else {
    pill.classList.add("is-webrtc");
    text.textContent = "WebRTC Ready";
  }
}

function populateCustomSources() {
  const sel = $("searchSource");
  const cur = sel.value;
  sel.querySelectorAll("option[data-saved='1']").forEach((o) => o.remove());
  const customOpt = sel.querySelector("option[value='custom']");
  for (const url of state.customSearchUrls) {
    if (!url) continue;
    const opt = document.createElement("option");
    opt.value = `saved:${url}`;
    opt.dataset.saved = "1";
    try {
      opt.textContent = `Saved: ${new URL(url.replace("{q}", "x").replace("{query}", "x")).hostname}`;
    } catch (_e) {
      opt.textContent = `Saved: ${url.slice(0, 28)}`;
    }
    sel.insertBefore(opt, customOpt);
  }
  if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
}

function makeBtn(label, cls, onClick) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = `btn btn-xs ${cls || ""}`.trim();
  b.textContent = label;
  b.addEventListener("click", onClick);
  return b;
}

function renderQueue() {
  const list = $("queueList");
  list.textContent = "";
  const combined = [
    ...state.localItems.map((it) => ({ ...it, _src: "local" })),
    ...state.webrtcQueue.map((it) => ({ ...it, _src: "webrtc" })),
  ];
  $("queueCount").textContent = String(combined.length);

  if (!combined.length) {
    const empty = document.createElement("div");
    empty.className = "empty";
    empty.innerHTML = `<p class="empty-title">Queue is clear</p><p class="empty-sub">Paste a magnet link above or search public indexes.</p>`;
    list.appendChild(empty);
    return;
  }

  for (const it of combined) {
    const card = document.createElement("div");
    card.className = "item";

    const head = document.createElement("div");
    head.className = "item-head";
    const title = document.createElement("div");
    title.className = "item-title";
    title.textContent = it.name || it.id || "Untitled torrent";

    const badge = document.createElement("span");
    const st = String(it.status || (it._src === "webrtc" ? "webrtc" : "queued")).toLowerCase();
    badge.className = `badge ${st === "seeding" || st === "completed" ? "is-ok" : (st === "webrtc" ? "is-accent" : "")}`.trim();
    badge.textContent = st;
    head.append(title, badge);

    const pct = Math.max(0, Math.min(100, Number(it.pct ?? it.progress ?? 0)));
    const bar = document.createElement("div");
    bar.className = "bar";
    const fill = document.createElement("div");
    fill.className = "bar-fill";
    fill.style.width = `${pct}%`;
    bar.appendChild(fill);

    const meta = document.createElement("div");
    meta.className = "item-meta";
    const left = document.createElement("span");
    left.textContent = `${pct.toFixed(1)}% · ${fmtSpeed(it.dl_speed || 0)}`;
    const right = document.createElement("span");
    right.textContent = `${Number(it.peers || 0)} peers`;
    meta.append(left, right);

    const hash = it.info_hash || extractHash(it.magnet || it.uri || "");
    const magnet = it.magnet || (hash ? `magnet:?xt=urn:btih:${hash}` : "");
    const acts = document.createElement("div");
    acts.className = "item-actions";

    if (it._src === "local" && it.id) {
      const isPaused = st === "paused";
      acts.appendChild(makeBtn(isPaused ? "Resume" : "Pause", "", () => controlLocal(it.id, isPaused ? "resume" : "pause")));
    } else if (it._src === "webrtc") {
      acts.appendChild(makeBtn("Remove", "", () => removeWebRtc(it.id)));
    }
    if (hash) acts.appendChild(makeBtn("Copy Hash", "", () => copyText(hash, "infohash")));
    if (magnet) acts.appendChild(makeBtn("Copy Magnet", "", () => copyText(magnet, "magnet URL")));

    card.append(head, bar, meta, acts);
    list.appendChild(card);
  }
}

async function apiLocal(path, payload) {
  const res = await fetch(`http://127.0.0.1:${state.port}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Kyoko-Token": state.token },
    body: JSON.stringify(payload || {}),
  });
  if (!res.ok) throw new Error(`HTTP ${res.status}`);
  return res.json();
}

async function controlLocal(id, action) {
  try {
    await apiLocal("/api/control", { id, action });
    await pollLocal();
  } catch (_e) {
    showToast("Local Hub unreachable");
  }
}

async function removeWebRtc(id) {
  state.webrtcQueue = state.webrtcQueue.filter((x) => x.id !== id);
  await chrome.storage.local.set({ webrtcQueue: state.webrtcQueue });
  renderQueue();
  chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
}

async function pollLocal() {
  const stored = await chrome.storage.local.get(["port", "token", "engineMode", "theme", "autoIntercept", "webrtcQueue", "customSearchUrls"]);
  state.port = Number(stored.port) || 6888;
  state.token = String(stored.token || "").trim();
  state.engineMode = String(stored.engineMode || "auto").toLowerCase();
  state.autoIntercept = Boolean(stored.autoIntercept);
  state.webrtcQueue = Array.isArray(stored.webrtcQueue) ? stored.webrtcQueue : [];
  state.customSearchUrls = Array.isArray(stored.customSearchUrls) ? stored.customSearchUrls : [];
  populateCustomSources();

  if (!state.token) {
    state.online = false;
    state.localItems = [];
    $("footSpeed").textContent = "↓ 0 B/s · ↑ 0 B/s";
    renderStatus();
    renderModeUI();
    renderQueue();
    return;
  }

  try {
    const st = await apiLocal("/api/poll", {});
    state.online = true;
    state.localItems = Array.isArray(st.items) ? st.items : (Array.isArray(st.downloads) ? st.downloads : []);
    if (st.settings && st.settings.torrent_engine_mode) {
      state.engineMode = String(st.settings.torrent_engine_mode).toLowerCase();
      chrome.storage.local.set({ engineMode: state.engineMode });
    }
    if (st.settings && Array.isArray(st.settings.custom_search_urls)) {
      state.customSearchUrls = st.settings.custom_search_urls;
      chrome.storage.local.set({ customSearchUrls: state.customSearchUrls });
      populateCustomSources();
    }
    $("footSpeed").textContent = `↓ ${fmtSpeed(st.total_dl || 0)} · ↑ ${fmtSpeed(st.total_ul || 0)}`;
  } catch (_e) {
    state.online = false;
    state.localItems = [];
    $("footSpeed").textContent = "↓ 0 B/s · ↑ 0 B/s";
  }
  renderStatus();
  renderModeUI();
  renderQueue();
}

async function runSearch(e) {
  e.preventDefault();
  const q = $("searchQuery").value.trim();
  if (!q) return;
  const srcVal = $("searchSource").value;
  let source = srcVal;
  let customUrl = "";
  if (srcVal === "custom") {
    customUrl = $("customUrlInput").value.trim();
    if (!customUrl) { showToast("Enter a custom search URL"); return; }
  } else if (srcVal.startsWith("saved:")) {
    source = "custom";
    customUrl = srcVal.slice(6);
  }

  const list = $("searchList");
  list.innerHTML = `<div class="empty"><p class="empty-title">Searching…</p></div>`;
  $("btnSearch").disabled = true;

  try {
    let items = [];
    if (state.online && state.token) {
      const data = await apiLocal("/api/search", { query: q, source, custom_url: customUrl });
      items = Array.isArray(data.results) ? data.results : [];
    } else if (source === "archive" || source === "all") {
      const r = await fetch(`https://archive.org/advancedsearch.php?q=${encodeURIComponent(q)}+AND+format:BitTorrent&fl[]=identifier&fl[]=title&rows=12&output=json`);
      const d = await r.json();
      const docs = (d.response && d.response.docs) || [];
      items = docs.map((doc) => ({
        title: doc.title || doc.identifier,
        source: "Internet Archive",
        size: "",
        seeders: 0,
        magnet: `https://archive.org/download/${doc.identifier}/${doc.identifier}_archive.torrent`,
        info_hash: "",
      }));
    } else {
      throw new Error("Start local KYOKO Hub to search this source.");
    }
    renderSearchResults(items);
  } catch (err) {
    list.innerHTML = `<div class="empty"><p class="empty-title">Search unavailable</p><p class="empty-sub">${String(err.message || err)}</p></div>`;
  } finally {
    $("btnSearch").disabled = false;
  }
}

function renderSearchResults(items) {
  const list = $("searchList");
  list.textContent = "";
  if (!items.length) {
    list.innerHTML = `<div class="empty"><p class="empty-title">No results found</p><p class="empty-sub">Try a different keyword or switch search source.</p></div>`;
    return;
  }
  for (const r of items) {
    const card = document.createElement("div");
    card.className = "item";

    const head = document.createElement("div");
    head.className = "item-head";
    const title = document.createElement("div");
    title.className = "item-title";
    title.textContent = r.title || r.name || "Untitled";
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.textContent = r.source || "Index";
    head.append(title, badge);

    const meta = document.createElement("div");
    meta.className = "item-meta";
    meta.textContent = `${r.size || "—"} · ${Number(r.seeders || 0)} seeders`;

    const magnet = r.magnet || r.url || "";
    const hash = r.info_hash || extractHash(magnet);
    const acts = document.createElement("div");
    acts.className = "item-actions";
    acts.appendChild(makeBtn("Add", "btn-primary", async () => {
      const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: magnet });
      showToast(res && res.ok ? `Added (${res.mode || "ok"})` : ((res && res.error) || "Failed to add"));
      await pollLocal();
    }));
    if (hash) acts.appendChild(makeBtn("Copy Hash", "", () => copyText(hash, "infohash")));
    if (magnet) acts.appendChild(makeBtn("Copy Magnet", "", () => copyText(magnet, "magnet URL")));

    card.append(head, meta, acts);
    list.appendChild(card);
  }
}

function switchTab(name) {
  document.querySelectorAll(".tab").forEach((t) => {
    const active = t.dataset.tab === name;
    t.classList.toggle("is-active", active);
    t.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll(".panel").forEach((p) => {
    const active = p.id === `panel-${name}`;
    p.classList.toggle("is-active", active);
    p.hidden = !active;
  });
}

async function init() {
  const stored = await chrome.storage.local.get(["port", "token", "engineMode", "theme", "autoIntercept", "customSearchUrls"]);
  state.port = Number(stored.port) || 6888;
  state.token = String(stored.token || "").trim();
  state.engineMode = String(stored.engineMode || "auto").toLowerCase();
  state.autoIntercept = Boolean(stored.autoIntercept);
  state.customSearchUrls = Array.isArray(stored.customSearchUrls) ? stored.customSearchUrls : [];

  $("cfgPort").value = String(state.port);
  $("cfgToken").value = state.token;
  $("cfgIntercept").checked = state.autoIntercept;
  applyTheme(stored.theme || "dark");
  renderModeUI();
  populateCustomSources();

  // Tabs
  document.querySelectorAll(".tab").forEach((t) => {
    t.addEventListener("click", () => switchTab(t.dataset.tab));
  });

  // Open normal local Hub (no extension web page)
  $("btnOpenHub").addEventListener("click", () => {
    chrome.runtime.sendMessage({ type: "OPEN_HUB" });
  });

  // Quick Add
  $("addForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const url = $("addInput").value.trim();
    if (!url) return;
    $("btnAdd").disabled = true;
    const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url });
    $("btnAdd").disabled = false;
    if (res && res.ok) {
      $("addInput").value = "";
      showToast(`Added via ${res.mode || "KYOKO"}`);
      await pollLocal();
    } else {
      showToast((res && res.error) || "Could not add transfer");
    }
  });

  // Search
  $("searchSource").addEventListener("change", () => {
    $("customUrlRow").hidden = $("searchSource").value !== "custom";
  });
  $("searchForm").addEventListener("submit", runSearch);

  // Auto-Sync button (calls fixed case-insensitive AUTO_PAIR)
  $("btnAutoSync").addEventListener("click", async () => {
    $("btnAutoSync").disabled = true;
    $("syncHint").textContent = "Probing localhost…";
    const port = Number($("cfgPort").value) || 6888;
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port });
    $("btnAutoSync").disabled = false;
    if (res && res.ok) {
      $("cfgPort").value = String(res.port);
      $("cfgToken").value = res.token;
      $("syncHint").textContent = `Synced on port ${res.port}`;
      showToast(`Synced with KYOKO :${res.port}`);
      await pollLocal();
    } else {
      $("syncHint").textContent = "Terminal not detected";
      showToast((res && res.error) || "Local KYOKO not found");
    }
  });

  // Manual Save Connection
  $("btnSaveConn").addEventListener("click", async () => {
    const port = Math.max(1024, Math.min(65535, Number($("cfgPort").value) || 6888));
    const token = $("cfgToken").value.trim();
    await chrome.storage.local.set({ port, token });
    $("syncHint").textContent = "Saved";
    showToast("Connection saved");
    await pollLocal();
  });

  // Token eye toggle
  $("btnToggleToken").addEventListener("click", () => {
    const inp = $("cfgToken");
    const show = inp.type === "password";
    inp.type = show ? "text" : "password";
    $("btnToggleToken").textContent = show ? "Hide" : "Show";
  });

  // Engine Mode selector (syncs to local Hub settings when online)
  document.querySelectorAll("#modeGrid .seg-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const mode = btn.dataset.mode;
      state.engineMode = mode;
      await chrome.storage.local.set({ engineMode: mode });
      renderModeUI();
      renderStatus();
      if (state.online && state.token) {
        try {
          await apiLocal("/api/settings", { torrent_engine_mode: mode });
          showToast(`Engine mode: ${mode} (synced)`);
          return;
        } catch (_e) { /* offline fallback */ }
      }
      showToast(`Engine mode: ${mode}`);
    });
  });

  // Auto-intercept toggle
  $("cfgIntercept").addEventListener("change", async () => {
    state.autoIntercept = $("cfgIntercept").checked;
    await chrome.storage.local.set({ autoIntercept: state.autoIntercept });
    showToast(state.autoIntercept ? "Magnet intercept on" : "Magnet intercept off");
  });

  // Equal Light / Dark theme buttons
  document.querySelectorAll(".theme-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const t = btn.dataset.themeVal;
      applyTheme(t);
      await chrome.storage.local.set({ theme: t });
    });
  });

  // Initial auto-pair if no token yet, then poll
  if (!state.token) {
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: state.port });
    if (res && res.ok) {
      $("cfgPort").value = String(res.port);
      $("cfgToken").value = res.token;
    }
  }
  await pollLocal();
  state.pollTimer = setInterval(pollLocal, 3000);
}

init();
