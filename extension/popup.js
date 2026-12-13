// extension/popup.js — KYOKO Extension Popup (MV3 CSP-safe, unified /api/action adapter)
const $ = (id) => document.getElementById(id);

const state = {
  port: 6888, token: "", engineMode: "auto", theme: "dark",
  autoIntercept: false, online: false, localItems: [], webrtcQueue: [], customSearchUrls: [], pollTimer: null,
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

function fmtSize(sz) {
  if (typeof sz === "string" && sz.trim()) return sz.trim();
  const n = Number(sz) || 0;
  if (n <= 0) return "—";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let v = n, i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
  return `${v.toFixed(i >= 3 ? 2 : 1)} ${units[i]}`;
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
  try { await navigator.clipboard.writeText(text); showToast(`Copied ${label}`); }
  catch (_e) { showToast("Clipboard blocked"); }
}

async function hubRequest(path, payload) {
  const res = await fetch(`http://127.0.0.1:${state.port}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...(state.token ? { "X-Kyoko-Token": state.token } : {}) },
    body: JSON.stringify(payload || {}),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.ok === false) throw new Error(data.error || `Hub error (${res.status})`);
  return data;
}

const HubAPI = {
  poll: () => hubRequest("/api/poll", {}),
  controlJob: (jobId, action) => hubRequest("/api/action", { action, job_id: jobId }),
  search: (query, sourceVal) => {
    const trimmed = String(query || "").trim();
    if (/^https?:\/\//i.test(trimmed)) return hubRequest("/api/action", { action: "search_custom_url", url: trimmed });
    if (sourceVal.startsWith("saved:")) return hubRequest("/api/action", { action: "search_custom_url", url: sourceVal.slice(6), query: trimmed });
    return hubRequest("/api/action", { action: "search", query: trimmed, source: sourceVal });
  },
  updateEngineMode: (mode) => hubRequest("/api/settings", { torrent_engine_mode: mode }),
};

function applyTheme(theme) {
  const t = theme === "light" ? "light" : "dark";
  state.theme = t;
  document.documentElement.setAttribute("data-theme", t);
  document.querySelectorAll(".theme-btn").forEach((b) => b.classList.toggle("is-active", b.dataset.themeVal === t));
}

function renderModeUI() {
  const labels = { auto: "Auto", normal: "Normal", webtorrent: "WebRTC", both: "Both" };
  $("footMode").textContent = `Mode: ${labels[state.engineMode] || "Auto"}`;
  document.querySelectorAll("#modeGrid .seg-btn").forEach((b) => b.classList.toggle("is-active", b.dataset.mode === state.engineMode));
}

function renderStatus() {
  const pill = $("statusPill"), text = $("statusText");
  pill.classList.remove("is-online", "is-webrtc", "is-offline");
  if (state.online) {
    pill.classList.add("is-online");
    text.textContent = state.engineMode === "both" ? "Local + WebRTC" : "Local Hub";
  } else if (state.engineMode === "normal") {
    pill.classList.add("is-offline");
    text.textContent = "Offline";
  } else {
    pill.classList.add("is-webrtc");
    text.textContent = "WebRTC";
  }
}

function populateCustomSources() {
  const sel = $("searchSource"), cur = sel.value;
  sel.querySelectorAll("option[data-saved='1']").forEach((o) => o.remove());
  for (const entry of state.customSearchUrls) {
    const url = typeof entry === "string" ? entry : (entry && entry.url);
    if (!url) continue;
    const opt = document.createElement("option");
    opt.value = `saved:${url}`;
    opt.dataset.saved = "1";
    try {
      opt.textContent = `Saved: ${(entry && entry.name) || new URL(url.replace("{q}", "x").replace("{query}", "x")).hostname}`;
    } catch (_e) {
      opt.textContent = `Saved: ${url.slice(0, 26)}`;
    }
    sel.appendChild(opt);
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

function statusDotClass(st) {
  if (st === "complete" || st === "completed" || st === "seeding") return "is-ok";
  if (st === "downloading" || st === "resolving" || st === "active") return "is-active";
  if (st === "error" || st === "failed") return "is-err";
  return "is-warn";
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
    list.innerHTML = `<div class="empty"><p class="empty-title">No active transfers</p><p class="empty-sub">Paste a magnet link above or switch to Search.</p></div>`;
    return;
  }

  for (const it of combined) {
    const row = document.createElement("div");
    row.className = "row-item";
    const st = String(it.status || (it._src === "webrtc" ? "webrtc" : "queued")).toLowerCase();
    const pct = Math.max(0, Math.min(100, Number(it.pct ?? it.progress ?? 0)));

    const top = document.createElement("div");
    top.className = "row-top";
    const titleWrap = document.createElement("div");
    titleWrap.className = "row-title-wrap";
    const dot = document.createElement("span");
    dot.className = `row-dot ${statusDotClass(st)}`;
    const title = document.createElement("span");
    title.className = "row-title";
    title.textContent = it.name || it.id || "Untitled torrent";
    title.title = title.textContent;
    titleWrap.append(dot, title);

    const acts = document.createElement("div");
    acts.className = "row-actions";
    if (it._src === "local" && it.id) {
      const isPaused = st === "paused";
      acts.appendChild(makeBtn(isPaused ? "Resume" : "Pause", "", (e) => controlLocal(it.id, isPaused ? "resume" : "pause", e.currentTarget)));
      acts.appendChild(makeBtn("Remove", "btn-danger", (e) => controlLocal(it.id, "remove", e.currentTarget)));
    } else if (it._src === "webrtc") {
      acts.appendChild(makeBtn("Remove", "btn-danger", () => removeWebRtc(it.id)));
    }
    top.append(titleWrap, acts);

    const meta = document.createElement("div");
    meta.className = "row-meta mono";
    const left = document.createElement("span");
    left.textContent = `${pct.toFixed(1)}% · ${fmtSpeed(it.dl_speed || 0)} · ${st}`;
    const right = document.createElement("span");
    const hash = it.info_hash || extractHash(it.magnet || it.source_uri || it.uri || "");
    const magnet = it.magnet || (hash ? `magnet:?xt=urn:btih:${hash}` : "");
    if (magnet) right.appendChild(makeBtn("Copy", "", () => copyText(magnet, "magnet URL")));
    else right.textContent = `${Number(it.peers || 0)} peers`;
    meta.append(left, right);

    row.append(top, meta);
    if (pct < 100) {
      const bar = document.createElement("div");
      bar.className = "bar";
      const fill = document.createElement("div");
      fill.className = "bar-fill";
      fill.style.width = `${pct}%`;
      bar.appendChild(fill);
      row.appendChild(bar);
    }
    list.appendChild(row);
  }
}

async function controlLocal(id, action, btnEl) {
  if (btnEl) btnEl.disabled = true;
  try { await HubAPI.controlJob(id, action); await pollLocal(); }
  catch (err) { showToast(err.message || "Action failed"); }
  finally { if (btnEl) btnEl.disabled = false; }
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
    state.online = false; state.localItems = [];
    $("footSpeed").textContent = "↓ 0 B/s · ↑ 0 B/s";
    renderStatus(); renderModeUI(); renderQueue();
    return;
  }

  try {
    const st = await HubAPI.poll();
    state.online = true;
    state.localItems = Array.isArray(st.jobs) ? st.jobs : (Array.isArray(st.items) ? st.items : (Array.isArray(st.downloads) ? st.downloads : []));
    if (st.settings && st.settings.torrent_engine_mode) {
      state.engineMode = String(st.settings.torrent_engine_mode).toLowerCase();
      chrome.storage.local.set({ engineMode: state.engineMode });
    }
    if (st.settings && Array.isArray(st.settings.custom_search_urls)) {
      state.customSearchUrls = st.settings.custom_search_urls;
      chrome.storage.local.set({ customSearchUrls: state.customSearchUrls });
      populateCustomSources();
    }
    const dl = Number(st.agg_dl ?? st.total_dl ?? 0);
    const ul = Number(st.agg_ul ?? st.total_ul ?? 0);
    $("footSpeed").textContent = `↓ ${fmtSpeed(dl)} · ↑ ${fmtSpeed(ul)}`;
  } catch (_e) {
    state.online = false; state.localItems = [];
    $("footSpeed").textContent = "↓ 0 B/s · ↑ 0 B/s";
  }
  renderStatus(); renderModeUI(); renderQueue();
}

async function runSearch(e) {
  e.preventDefault();
  const q = $("searchQuery").value.trim();
  if (!q) return;
  const srcVal = $("searchSource").value, isCustomUrl = /^https?:\/\//i.test(q);
  const list = $("searchList");
  list.innerHTML = `<div class="empty"><p class="empty-title">Searching…</p></div>`;

  try {
    let items = [];
    if (state.online && state.token) {
      const data = await HubAPI.search(q, srcVal);
      items = Array.isArray(data.results) ? data.results : [];
    } else if (!isCustomUrl && (srcVal === "archive" || srcVal === "all")) {
      const r = await fetch(`https://archive.org/advancedsearch.php?q=${encodeURIComponent(q)}+AND+format:BitTorrent&fl[]=identifier&fl[]=title&rows=12&output=json`);
      const d = await r.json();
      items = ((d.response && d.response.docs) || []).map((doc) => ({
        title: doc.title || doc.identifier, source: "Internet Archive", size: "", seeders: 0,
        magnet: `https://archive.org/download/${doc.identifier}/${doc.identifier}_archive.torrent`, info_hash: "",
      }));
    } else {
      throw new Error("Local Hub offline — open Hub or switch to WebRTC to add magnets directly.");
    }
    renderSearchResults(items);
  } catch (err) {
    list.innerHTML = `<div class="empty"><p class="empty-title">Search unavailable</p><p class="empty-sub">${String(err.message || err)}</p></div>`;
  }
}

function renderSearchResults(items) {
  const list = $("searchList");
  list.textContent = "";
  if (!items.length) {
    list.innerHTML = `<div class="empty"><p class="empty-title">No results</p><p class="empty-sub">Try another query or switch index source.</p></div>`;
    return;
  }
  for (const r of items) {
    const row = document.createElement("div");
    row.className = "row-item";
    const top = document.createElement("div");
    top.className = "row-top";
    const title = document.createElement("span");
    title.className = "row-title";
    title.textContent = r.title || r.name || "Untitled";
    title.title = title.textContent;

    const magnet = r.magnet || r.url || "", hash = r.info_hash || extractHash(magnet);
    const acts = document.createElement("div");
    acts.className = "row-actions";
    const addBtn = makeBtn("+ Add", "btn-primary", async () => {
      addBtn.disabled = true;
      const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: magnet });
      if (res && res.ok) { addBtn.textContent = "Added"; showToast(`Added (${res.mode || "ok"})`); await pollLocal(); }
      else { addBtn.disabled = false; showToast((res && res.error) || "Failed to add"); }
    });
    acts.appendChild(addBtn);
    if (magnet) acts.appendChild(makeBtn("Copy", "", () => copyText(magnet, "magnet URL")));
    else if (hash) acts.appendChild(makeBtn("Hash", "", () => copyText(hash, "infohash")));
    top.append(title, acts);

    const meta = document.createElement("div");
    meta.className = "row-meta mono";
    meta.textContent = `${fmtSize(r.size)} · ${Number(r.seeders || 0)} seeds · ${r.source || "Index"}`;
    row.append(top, meta);
    list.appendChild(row);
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
  $("panels").scrollTop = 0;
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

  document.querySelectorAll(".tab").forEach((t) => t.addEventListener("click", () => switchTab(t.dataset.tab)));
  $("btnOpenHub").addEventListener("click", () => chrome.runtime.sendMessage({ type: "OPEN_HUB" }));

  $("addInput").addEventListener("input", () => { $("btnAdd").disabled = !$("addInput").value.trim(); });
  $("btnAdd").disabled = true;
  $("addForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const url = $("addInput").value.trim();
    if (!url) return;
    $("btnAdd").disabled = true;
    const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url });
    if (res && res.ok) { $("addInput").value = ""; showToast(`Added via ${res.mode || "KYOKO"}`); await pollLocal(); }
    else { $("btnAdd").disabled = false; showToast((res && res.error) || "Could not add transfer"); }
  });

  const qInput = $("searchQuery"), clearBtn = $("btnSearchClear");
  qInput.addEventListener("input", () => { clearBtn.hidden = !qInput.value.length; });
  clearBtn.addEventListener("click", () => { qInput.value = ""; clearBtn.hidden = true; qInput.focus(); });
  $("searchForm").addEventListener("submit", runSearch);

  $("btnAutoSync").addEventListener("click", async () => {
    $("btnAutoSync").disabled = true; $("syncHint").textContent = "Probing localhost…";
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: Number($("cfgPort").value) || 6888 });
    $("btnAutoSync").disabled = false;
    if (res && res.ok) {
      $("cfgPort").value = String(res.port); $("cfgToken").value = res.token;
      $("syncHint").textContent = `Synced :${res.port}`; showToast(`Synced with KYOKO :${res.port}`);
      await pollLocal();
    } else {
      $("syncHint").textContent = "Hub not detected"; showToast((res && res.error) || "Local KYOKO not found");
    }
  });

  $("btnSaveConn").addEventListener("click", async () => {
    const port = Math.max(1024, Math.min(65535, Number($("cfgPort").value) || 6888));
    const token = $("cfgToken").value.trim();
    await chrome.storage.local.set({ port, token });
    $("syncHint").textContent = "Saved"; showToast("Saved");
    await pollLocal();
  });

  $("btnToggleToken").addEventListener("click", () => {
    const inp = $("cfgToken"), show = inp.type === "password";
    inp.type = show ? "text" : "password"; $("btnToggleToken").textContent = show ? "Hide" : "Show";
  });

  document.querySelectorAll("#modeGrid .seg-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const mode = btn.dataset.mode;
      state.engineMode = mode;
      await chrome.storage.local.set({ engineMode: mode });
      renderModeUI(); renderStatus();
      if (state.online && state.token) {
        try { await HubAPI.updateEngineMode(mode); showToast(`Mode: ${mode} (synced)`); return; } catch (_e) {}
      }
      showToast(`Mode: ${mode}`);
    });
  });

  $("cfgIntercept").addEventListener("change", async () => {
    state.autoIntercept = $("cfgIntercept").checked;
    await chrome.storage.local.set({ autoIntercept: state.autoIntercept });
    showToast(state.autoIntercept ? "Magnet intercept on" : "Magnet intercept off");
  });

  document.querySelectorAll(".theme-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const t = btn.dataset.themeVal;
      applyTheme(t); await chrome.storage.local.set({ theme: t });
    });
  });

  if (!state.token) {
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: state.port });
    if (res && res.ok) { $("cfgPort").value = String(res.port); $("cfgToken").value = res.token; }
  }
  await pollLocal();
  state.pollTimer = setInterval(pollLocal, 3000);
}

init();
