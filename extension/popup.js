// extension/popup.js — KYOKO Extension Popup (MV3 CSP-safe, Workstation parity)
"use strict";
const $ = (id) => document.getElementById(id);
const Icons = window.KyokoIcons;
const mk = (tag, cls, text) => {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text != null) el.textContent = text;
  return el;
};
const state = {
  port: 6888, token: "", engineMode: "auto", theme: "dark",
  autoIntercept: false, online: false, localItems: [], webrtcQueue: [],
  customSearchUrls: [], pollTimer: null, confirmRmId: null, confirmRmTimer: null,
  addedMagnets: new Set(),
};
let toastTimer = null;
function showToast(msg, kind) {
  const el = $("toast"), ico = $("toastIco");
  el.classList.remove("is-ok", "is-err");
  if (kind === "ok") { el.classList.add("is-ok"); Icons.mountIcon(ico, "check-circle", 14); }
  else if (kind === "err") { el.classList.add("is-err"); Icons.mountIcon(ico, "alert-circle", 14); }
  else ico.textContent = "";
  $("toastMsg").textContent = msg;
  el.classList.add("is-show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("is-show"), 2200);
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
  if (n <= 0) return "--";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let v = n, i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
  return `${v.toFixed(i >= 3 ? 2 : 1)} ${units[i]}`;
}
async function copyWithFeedback(text, btn, label) {
  if (!text) { showToast(`No ${label} available`, "err"); return; }
  try {
    await navigator.clipboard.writeText(text);
    showToast(`Copied ${label}`, "ok");
    if (btn) {
      btn.classList.add("is-ok");
      Icons.mountIcon(btn, "check", 14);
      setTimeout(() => { btn.classList.remove("is-ok"); Icons.mountIcon(btn, "copy", 14); }, 1400);
    }
  } catch (_e) { showToast("Clipboard blocked", "err"); }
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
  add: (payload) => hubRequest("/api/add", payload),
  controlJob: (jobId, action) => hubRequest("/api/action", { action, job_id: jobId }),
  search: (query, src) => {
    const q = String(query || "").trim();
    if (/^https?:\/\//i.test(q)) return hubRequest("/api/action", { action: "search_custom_url", url: q });
    if (src.startsWith("saved:")) return hubRequest("/api/action", { action: "search_custom_url", url: src.slice(6), query: q });
    return hubRequest("/api/action", { action: "search", query: q, source: src });
  },
  updateSettings: (patch) => hubRequest("/api/settings", patch),
};
const sysLightMq = window.matchMedia("(prefers-color-scheme: light)");
function applyTheme(mode) {
  const m = mode === "light" || mode === "system" ? mode : "dark";
  state.theme = m;
  const resolved = m === "system" ? (sysLightMq.matches ? "light" : "dark") : m;
  document.documentElement.setAttribute("data-theme", resolved);
  document.querySelectorAll("#themePicker .theme-btn").forEach((b) => b.classList.toggle("is-active", b.dataset.themeVal === m));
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
/* ---------- Custom .kdd Source Dropdown ---------- */
function closeDropdown() {
  $("sourceDropdown").classList.remove("is-open");
  $("kddMenu").hidden = true;
  $("kddTrigger").setAttribute("aria-expanded", "false");
}
function renderSourceDropdown() {
  const sel = $("searchSource"), menu = $("kddMenu"), cur = sel.value || "all";
  menu.textContent = "";
  let activeText = "All sources";
  for (const opt of sel.options) {
    if (opt.value === cur) activeText = opt.textContent;
    const btn = mk("button", `kdd-opt${opt.value === cur ? " is-selected" : ""}`);
    btn.type = "button";
    btn.setAttribute("role", "option");
    btn.setAttribute("aria-selected", opt.value === cur ? "true" : "false");
    btn.appendChild(mk("span", "", opt.textContent));
    if (opt.value === cur) btn.appendChild(Icons.iconEl("check", 13));
    btn.addEventListener("click", () => { sel.value = opt.value; renderSourceDropdown(); closeDropdown(); });
    menu.appendChild(btn);
  }
  $("kddLabel").textContent = activeText;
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
    try { opt.textContent = `Saved: ${(entry && entry.name) || new URL(url.replace("{q}", "x").replace("{query}", "x")).hostname}`; }
    catch (_e) { opt.textContent = `Saved: ${url.slice(0, 26)}`; }
    sel.appendChild(opt);
  }
  if ([...sel.options].some((o) => o.value === cur)) sel.value = cur;
  renderSourceDropdown();
}
function buildEmptyState(ilName, title, sub, ctaLabel, ctaIcon, onCta) {
  const wrap = mk("div", "empty");
  wrap.append(Icons.illustrationEl(ilName), mk("h3", "empty-title", title), mk("p", "empty-sub", sub));
  if (ctaLabel && onCta) {
    const btn = mk("button", "btn btn-primary sm");
    btn.type = "button";
    if (ctaIcon) btn.appendChild(Icons.iconEl(ctaIcon, 14));
    btn.appendChild(mk("span", "", ctaLabel));
    btn.addEventListener("click", onCta);
    wrap.appendChild(btn);
  }
  return wrap;
}
function statusMeta(st, isWr) {
  if (isWr) return { cls: "is-active", ico: "globe", label: st === "paused" ? "Paused" : "WebRTC" };
  if (st === "complete" || st === "completed" || st === "seeding") return { cls: "is-ok", ico: "check", label: st === "seeding" ? "Seeding" : "Complete" };
  if (st === "downloading" || st === "resolving" || st === "active") return { cls: "is-active", ico: "download", label: st === "resolving" ? "Resolving" : "Downloading" };
  if (st === "error" || st === "failed") return { cls: "is-err", ico: "alert-circle", label: "Error" };
  if (st === "paused") return { cls: "is-warn", ico: "pause", label: "Paused" };
  return { cls: "", ico: "clock", label: "Queued" };
}
function makeIconAction(iconName, title, onClick) {
  const b = mk("button", "icon-btn sm");
  b.type = "button";
  b.title = title;
  b.setAttribute("aria-label", title);
  b.appendChild(Icons.iconEl(iconName, 14));
  b.addEventListener("click", (e) => { e.stopPropagation(); onClick(b); });
  return b;
}
/* ---------- Queue Rendering ---------- */
function renderQueue() {
  const wrap = $("queueList");
  wrap.textContent = "";
  const combined = [
    ...state.localItems.map((it) => ({ ...it, _src: "local" })),
    ...state.webrtcQueue.map((it) => ({ ...it, _src: "webrtc" })),
  ];
  $("queueCount").textContent = String(combined.length);
  if (!combined.length) {
    wrap.appendChild(buildEmptyState("queue", "Your queue is clear", "Paste a magnet link above, drop a .torrent file, or search public indexes.", "Search torrents", "search", () => switchTab("search")));
    return;
  }
  const card = mk("div", "list-card");
  for (const it of combined) {
    const isWr = it._src === "webrtc";
    const st = String(it.status || (isWr ? "webrtc" : "queued")).toLowerCase();
    const sm = statusMeta(st, isWr);
    const pct = Math.max(0, Math.min(100, Number(it.pct ?? it.progress ?? 0)));
    const rowId = `${it._src}:${it.id}`;
    const row = mk("div", "job");
    const top = mk("div", "job-top");
    const icoBox = mk("div", `job-ico ${sm.cls}`.trim());
    icoBox.appendChild(Icons.iconEl(sm.ico, 14));
    const body = mk("div", "job-body");
    const nameEl = mk("div", "job-name", it.name || "Untitled transfer");
    nameEl.title = it.name || "";
    const meta = mk("div", "job-meta");
    meta.appendChild(mk("span", `pill ${sm.cls}`.trim(), sm.label));
    const parts = [`${pct.toFixed(1)}%`];
    if (it.dl_speed > 0) parts.push(fmtSpeed(it.dl_speed));
    else if (it.total_bytes > 0) parts.push(fmtSize(it.total_bytes));
    if (it.peers > 0) parts.push(`${it.peers}p`);
    meta.appendChild(mk("span", "mono", parts.join(" · ")));
    body.append(nameEl, meta);
    const acts = mk("div", "job-acts");
    if (!isWr && st !== "complete" && st !== "completed") {
      const paused = st === "paused";
      acts.appendChild(makeIconAction(paused ? "play" : "pause", paused ? "Resume" : "Pause", () => controlTransfer(it, paused ? "resume" : "pause")));
    }
    const mag = it.magnet || it.source_uri || (it.info_hash ? `magnet:?xt=urn:btih:${it.info_hash}` : "");
    if (mag) acts.appendChild(makeIconAction("copy", "Copy magnet", (btn) => copyWithFeedback(mag, btn, "magnet")));
    if (state.confirmRmId === rowId) {
      const cbtn = mk("button", "btn-confirm-rm", "Confirm?");
      cbtn.type = "button";
      cbtn.addEventListener("click", (e) => { e.stopPropagation(); state.confirmRmId = null; clearTimeout(state.confirmRmTimer); removeTransfer(it); });
      acts.appendChild(cbtn);
    } else {
      acts.appendChild(makeIconAction("trash", "Remove transfer", () => {
        state.confirmRmId = rowId;
        clearTimeout(state.confirmRmTimer);
        state.confirmRmTimer = setTimeout(() => { state.confirmRmId = null; renderQueue(); }, 3000);
        renderQueue();
      }));
    }
    top.append(icoBox, body, acts);
    const prog = mk("div", "progress");
    const bar = mk("div", `progress-bar ${sm.cls}`.trim());
    bar.style.width = `${pct}%`;
    prog.appendChild(bar);
    row.append(top, prog);
    card.appendChild(row);
  }
  wrap.appendChild(card);
}
async function controlTransfer(it, action) {
  try { await HubAPI.controlJob(it.id, action); showToast(action === "pause" ? "Transfer paused" : "Transfer resumed", "ok"); pollHub(); }
  catch (e) { showToast(e.message || "Action failed", "err"); }
}
async function removeTransfer(it) {
  if (it._src === "webrtc") {
    state.webrtcQueue = state.webrtcQueue.filter((x) => x.id !== it.id);
    await chrome.storage.local.set({ webrtcQueue: state.webrtcQueue });
    chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
    renderQueue();
    showToast("Removed WebRTC item", "ok");
    return;
  }
  try { await HubAPI.controlJob(it.id, "remove"); showToast("Transfer removed", "ok"); pollHub(); }
  catch (e) { showToast(e.message || "Remove failed", "err"); }
}
async function pollHub() {
  try {
    const st = await HubAPI.poll();
    state.online = true;
    state.localItems = Array.isArray(st.jobs) ? st.jobs : [];
    if (st.settings && st.settings.torrent_engine_mode) { state.engineMode = String(st.settings.torrent_engine_mode).toLowerCase(); renderModeUI(); }
    if (st.settings && Array.isArray(st.settings.custom_search_urls)) { state.customSearchUrls = st.settings.custom_search_urls; populateCustomSources(); }
    $("footDl").textContent = fmtSpeed(st.total_dl || 0);
    $("footUl").textContent = fmtSpeed(st.total_ul || 0);
  } catch (_e) {
    state.online = false;
    state.localItems = [];
    $("footDl").textContent = "0 B/s";
    $("footUl").textContent = "0 B/s";
  }
  renderStatus();
  renderQueue();
}
async function addMagnetText(rawText) {
  const txt = String(rawText || "").trim();
  if (!txt) return false;
  try {
    const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: txt });
    if (res && res.ok) {
      showToast(res.mode === "webtorrent" ? "Queued via WebRTC" : "Added to Kyoko", "ok");
      const data = await chrome.storage.local.get(["webrtcQueue"]);
      state.webrtcQueue = Array.isArray(data.webrtcQueue) ? data.webrtcQueue : [];
      pollHub();
      return true;
    }
    showToast((res && res.error) || "Could not add link", "err");
    return false;
  } catch (e) { showToast(e.message || "Could not add link", "err"); return false; }
}
async function importTorrentFiles(fileList) {
  const files = [...(fileList || [])].filter((f) => /\.torrent$/i.test(f.name));
  if (!files.length) { showToast("Select a .torrent file", "err"); return; }
  if (!state.online) { showToast("Connect to local Kyoko Hub to import .torrent files", "err"); return; }
  const uploads = [];
  for (const f of files) {
    const b64 = await new Promise((resolve) => {
      const fr = new FileReader();
      fr.onload = () => resolve(String(fr.result || "").split(",")[1] || "");
      fr.readAsDataURL(f);
    });
    uploads.push({ name: f.name, b64 });
  }
  try { const res = await HubAPI.add({ text: "", files: uploads }); showToast(`Imported ${res.added || uploads.length} .torrent file(s)`, "ok"); pollHub(); }
  catch (e) { showToast(e.message || "Import failed", "err"); }
}
/* ---------- Search ---------- */
function renderSearchSkeleton() {
  const box = $("searchResults"), wrap = mk("div", "sr-skel");
  box.textContent = "";
  for (let i = 0; i < 4; i += 1) {
    const c = mk("div", "sr-skel-card");
    const b1 = mk("div", "sr-skel-bar"); b1.style.width = `${65 + (i % 3) * 10}%`;
    const b2 = mk("div", "sr-skel-bar"); b2.style.width = "42%"; b2.style.height = "9px";
    c.append(b1, b2);
    wrap.appendChild(c);
  }
  box.appendChild(wrap);
}
function renderSearchIdle() {
  const box = $("searchResults");
  box.textContent = "";
  $("searchStatus").hidden = true;
  box.appendChild(buildEmptyState("search", "Search public indexes", "Enter a title or paste a custom search/RSS URL to find torrents."));
}
async function runSearch() {
  const q = $("searchQuery").value.trim(), src = $("searchSource").value || "all";
  if (!q && !src.startsWith("saved:")) { renderSearchIdle(); return; }
  if (!state.online) {
    $("searchResults").textContent = ""; $("searchStatus").hidden = true;
    $("searchResults").appendChild(buildEmptyState("offline", "Local Hub is offline", "Start kyoko.py on your machine to search torrent indexes.", "Auto-pair", "refresh", doAutoPair));
    return;
  }
  $("searchStatus").hidden = true;
  renderSearchSkeleton();
  try {
    const res = await HubAPI.search(q, src);
    const items = Array.isArray(res.results) ? res.results : [];
    $("searchStatus").textContent = `${items.length} result(s)`;
    $("searchStatus").hidden = false;
    const box = $("searchResults");
    box.textContent = "";
    if (!items.length) { box.appendChild(buildEmptyState("search", "No results found", "Try different keywords or switch source.")); return; }
    const card = mk("div", "list-card");
    for (const it of items.slice(0, 20)) {
      const row = mk("div", "sr-item"), body = mk("div", "sr-body"), acts = mk("div", "sr-acts");
      body.append(mk("div", "sr-title", it.name || "Untitled"), mk("div", "sr-meta mono", `${fmtSize(it.size)} · ${it.seeders || 0} seeds · ${it.source || "Web"}`));
      if (it.magnet) acts.appendChild(makeIconAction("copy", "Copy magnet", (btn) => copyWithFeedback(it.magnet, btn, "magnet")));
      const key = String(it.magnet || "").slice(0, 80), isAdded = key && state.addedMagnets.has(key);
      const addBtn = mk("button", `btn sm${isAdded ? "" : " btn-primary"}`);
      addBtn.type = "button"; addBtn.disabled = Boolean(isAdded || !it.magnet);
      addBtn.append(Icons.iconEl(isAdded ? "check" : "plus", 13), mk("span", "", isAdded ? "Added" : "Add"));
      addBtn.addEventListener("click", async () => {
        addBtn.disabled = true;
        if (await addMagnetText(it.magnet)) {
          state.addedMagnets.add(key); addBtn.classList.remove("btn-primary");
          addBtn.textContent = ""; addBtn.append(Icons.iconEl("check", 13), mk("span", "", "Added"));
        } else addBtn.disabled = false;
      });
      acts.appendChild(addBtn);
      row.append(body, acts);
      card.appendChild(row);
    }
    box.appendChild(card);
  } catch (e) {
    $("searchResults").textContent = "";
    $("searchResults").appendChild(buildEmptyState("offline", "Search failed", e.message || "Could not query Hub."));
  }
}
/* ---------- Navigation, Auto-Pair & Boot ---------- */
function switchTab(name) {
  document.querySelectorAll(".utab").forEach((b) => {
    const on = b.dataset.tab === name;
    b.classList.toggle("is-active", on);
    b.setAttribute("aria-selected", on ? "true" : "false");
  });
  ["queue", "search", "settings"].forEach((t) => {
    const p = $(`panel-${t}`), on = t === name;
    p.hidden = !on;
    p.classList.toggle("is-active", on);
  });
  if (name === "search") setTimeout(() => $("searchQuery").focus(), 40);
}
async function doAutoPair() {
  $("btnAutoSync").classList.add("is-spin");
  try {
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: state.port });
    if (res && res.ok) {
      state.port = res.port; state.token = res.token;
      if (res.engineMode) state.engineMode = res.engineMode;
      $("cfgPort").value = String(state.port); $("cfgToken").value = state.token;
      renderModeUI(); showToast(`Paired on port ${res.port}`, "ok"); await pollHub();
    } else showToast((res && res.error) || "Local Kyoko Hub not found", "err");
  } finally { $("btnAutoSync").classList.remove("is-spin"); }
}
async function init() {
  Icons.hydrateAll(document);
  const stored = await chrome.storage.local.get(["port", "token", "autoIntercept", "engineMode", "theme", "webrtcQueue", "customSearchUrls"]);
  state.port = Number(stored.port) || 6888;
  state.token = String(stored.token || "").trim();
  state.autoIntercept = Boolean(stored.autoIntercept);
  state.engineMode = String(stored.engineMode || "auto").toLowerCase();
  state.theme = String(stored.theme || "dark");
  state.webrtcQueue = Array.isArray(stored.webrtcQueue) ? stored.webrtcQueue : [];
  state.customSearchUrls = Array.isArray(stored.customSearchUrls) ? stored.customSearchUrls : [];
  $("cfgPort").value = String(state.port); $("cfgToken").value = state.token; $("cfgIntercept").checked = state.autoIntercept;
  applyTheme(state.theme); renderModeUI(); populateCustomSources(); renderSearchIdle();
  sysLightMq.addEventListener("change", () => { if (state.theme === "system") applyTheme("system"); });
  document.querySelectorAll(".utab").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
  $("btnAutoSync").addEventListener("click", doAutoPair);
  $("btnOpenHub").addEventListener("click", () => chrome.runtime.sendMessage({ type: "OPEN_HUB" }).catch(() => {}));
  const qInp = $("quickAddInput"), qBtn = $("btnQuickAdd"), qForm = $("quickAddForm");
  const syncAddBtn = () => { qBtn.disabled = !qInp.value.trim(); };
  qInp.addEventListener("input", syncAddBtn);
  qForm.addEventListener("submit", async (e) => {
    e.preventDefault(); const val = qInp.value.trim(); if (!val) return;
    qBtn.disabled = true; if (await addMagnetText(val)) qInp.value = ""; syncAddBtn();
  });
  $("btnImportTorrent").addEventListener("click", () => $("torrentFilePicker").click());
  $("torrentFilePicker").addEventListener("change", (e) => { importTorrentFiles(e.target.files); e.target.value = ""; });
  ["dragenter", "dragover"].forEach((ev) => qForm.addEventListener(ev, (e) => { e.preventDefault(); qForm.classList.add("is-dragover"); }));
  ["dragleave", "drop"].forEach((ev) => qForm.addEventListener(ev, (e) => { e.preventDefault(); qForm.classList.remove("is-dragover"); }));
  qForm.addEventListener("drop", (e) => {
    if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) importTorrentFiles(e.dataTransfer.files);
    else if (e.dataTransfer) { const t = e.dataTransfer.getData("text"); if (t) { qInp.value = t; syncAddBtn(); } }
  });
  $("searchForm").addEventListener("submit", (e) => { e.preventDefault(); runSearch(); });
  $("searchQuery").addEventListener("input", () => { $("btnSearchClear").hidden = !$("searchQuery").value; });
  $("btnSearchClear").addEventListener("click", () => { $("searchQuery").value = ""; $("btnSearchClear").hidden = true; renderSearchIdle(); $("searchQuery").focus(); });
  $("kddTrigger").addEventListener("click", (e) => {
    e.stopPropagation();
    const open = !$("sourceDropdown").classList.contains("is-open");
    $("sourceDropdown").classList.toggle("is-open", open); $("kddMenu").hidden = !open; $("kddTrigger").setAttribute("aria-expanded", open ? "true" : "false");
  });
  document.addEventListener("click", (e) => { if (!e.target.closest("#sourceDropdown")) closeDropdown(); });
  let tokVis = false;
  $("btnToggleToken").addEventListener("click", () => { tokVis = !tokVis; $("cfgToken").type = tokVis ? "text" : "password"; Icons.mountIcon($("btnToggleToken"), tokVis ? "eye-off" : "eye", 14); });
  $("btnPairNow").addEventListener("click", doAutoPair);
  $("btnSaveCfg").addEventListener("click", async () => {
    state.port = Math.max(1024, Math.min(65535, Number($("cfgPort").value) || 6888));
    state.token = $("cfgToken").value.trim();
    await chrome.storage.local.set({ port: state.port, token: state.token });
    chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
    showToast("Connection saved", "ok"); pollHub();
  });
  document.querySelectorAll("#modeGrid .seg-btn").forEach((b) => b.addEventListener("click", async () => {
    state.engineMode = b.dataset.mode; renderModeUI(); await chrome.storage.local.set({ engineMode: state.engineMode });
    if (state.online) HubAPI.updateSettings({ torrent_engine_mode: state.engineMode }).catch(() => {});
    showToast(`Engine mode: ${b.textContent}`, "ok");
  }));
  $("cfgIntercept").addEventListener("change", async () => {
    state.autoIntercept = $("cfgIntercept").checked; await chrome.storage.local.set({ autoIntercept: state.autoIntercept });
    showToast(state.autoIntercept ? "Magnet interception enabled" : "Magnet interception disabled", "ok");
  });
  document.querySelectorAll("#themePicker .theme-btn").forEach((b) => b.addEventListener("click", async () => {
    const val = b.dataset.themeVal; applyTheme(val); await chrome.storage.local.set({ theme: val });
    if (state.online) HubAPI.updateSettings({ theme: val }).catch(() => {});
  }));
  if (!state.token) await doAutoPair();
  else await pollHub();
  state.pollTimer = setInterval(pollHub, 2500);
}
document.addEventListener("DOMContentLoaded", init);
