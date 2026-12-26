/* UI rendering, queue actions, and init (helpers & search in popup_search.js) */
function applyTheme(mode) {
  const m = mode === "light" || mode === "system" ? mode : "dark";
  state.theme = m;
  document.documentElement.setAttribute("data-theme", m === "system" ? (sysLightMq.matches ? "light" : "dark") : m);
  document.querySelectorAll("#themePicker .theme-btn").forEach((b) => {
    const active = b.dataset.themeVal === m;
    b.classList.toggle("is-active", active);
    b.setAttribute("aria-checked", active ? "true" : "false");
  });
}

function normalizeEngineMode(val) {
  const m = String(val || "auto").toLowerCase();
  return (m === "normal" || m === "webtorrent") ? m : "auto";
}

function renderModeUI() {
  renderTokenStatus();
  const foot = $("footMode");
  if (!foot) return;
  if (!state.online) {
    foot.textContent = "WebRTC · Offline";
    return;
  }
  const m = normalizeEngineMode(state.engineMode);
  if (m === "normal") foot.textContent = "Normal";
  else if (m === "webtorrent") foot.textContent = "WebRTC";
  else foot.textContent = "Auto · Local";
}

function syncOnlineUi() {
  const ico = $("extOfflineIco");
  if (ico) ico.hidden = navigator.onLine !== false;
}

function renderTokenStatus() {
  const st = $("tokStatus");
  if (!st) return;
  if (state.token) {
    if (state.manualToken || !state.token.startsWith("kye_")) {
      st.textContent = state.online ? "Manual token · Connected" : "Manual token · Saved";
    } else {
      st.textContent = state.online ? "Auto-paired · Encrypted" : "Paired · Waiting for daemon";
    }
  } else {
    st.textContent = "Not paired — start local Kyoko";
  }
}
function syncConnSaveVisibility() {
  const typedTok = $("cfgToken") ? $("cfgToken").value.trim() : "";
  const curRpc = $("cfgPort") ? $("cfgPort").value.trim() : "";
  const savedRpc = formatRpcDisplay(state.port, state.rpcBaseUrl);
  const dirty = curRpc !== savedRpc || typedTok.length > 0;
  $("connSaveRow").hidden = !dirty;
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
  if (isWr) {
    if (st === "complete") return { cls: "is-ok", ico: "check", label: "WebRTC Done" };
    if (st === "error") return { cls: "is-err", ico: "alert-circle", label: "WebRTC Error" };
    if (st === "paused") return { cls: "is-warn", ico: "pause", label: "Paused" };
    return { cls: "is-active", ico: "globe", label: "WebRTC" };
  }
  if (st === "complete" || st === "completed" || st === "seeding") return { cls: "is-ok", ico: "check", label: st === "seeding" ? "Seeding" : "Complete" };
  if (st === "downloading" || st === "resolving" || st === "active") return { cls: "is-active", ico: "download", label: st === "resolving" ? "Resolving" : "Downloading" };
  if (st === "error" || st === "failed") return { cls: "is-err", ico: "alert-circle", label: "Error" };
  if (st === "paused") return { cls: "is-warn", ico: "pause", label: "Paused" };
  return { cls: "", ico: "clock", label: "Queued" };
}

function makeIconAction(iconName, title, onClick) {
  const b = mk("button", "icon-btn sm");
  b.type = "button"; b.title = title; b.setAttribute("aria-label", title);
  b.appendChild(Icons.iconEl(iconName, 14));
  b.addEventListener("click", (e) => { e.stopPropagation(); onClick(b); });
  return b;
}

async function saveWebRtcFiles(it) {
  if (!it || !it.info_hash) { showToast("Missing infohash", "err"); return; }
  try {
    const res = await chrome.runtime.sendMessage({ type: "OFFSCREEN_SAVE", hash: it.info_hash });
    if (!res || !res.ok || !Array.isArray(res.files) || !res.files.length) {
      showToast((res && res.error) || "No downloaded WebRTC files available yet.", "err");
      return;
    }
    for (const f of res.files) {
      const a = document.createElement("a");
      a.href = f.url;
      a.download = f.name || "download.bin";
      document.body.appendChild(a);
      a.click();
      a.remove();
    }
    showToast(`Saving ${res.files.length} file(s)`, "ok");
  } catch (e) {
    showToast(friendlyError(e, "Could not save WebRTC files"), "err");
  }
}

function renderQueue() {
  const wrap = $("queueList");
  wrap.textContent = "";
  const activeLocal = state.online
    ? state.localItems.filter((it) => { const s = String(it.status || "").toLowerCase(); return s !== "complete" && s !== "completed" && s !== "finished" && s !== "removed"; })
    : [];
  const showWr = !state.online || state.engineMode === "webtorrent";
  const combined = [
    ...activeLocal.map((it) => ({ ...it, _src: "local" })),
    ...(showWr ? state.webrtcQueue.map((it) => ({ ...it, _src: "webrtc" })) : []),
  ];
  $("queueCount").textContent = String(combined.length);

  if (!combined.length) {
    wrap.appendChild(buildEmptyState("queue", "Your queue is clear", "Add a magnet link above, drop a .torrent file, or search public indexes.", "Search torrents", "search", () => switchTab("search")));
    return;
  }

  const card = mk("div", "list-card");
  for (const it of combined) {
    const isWr = it._src === "webrtc";
    const st = String(it.status || (isWr ? "webrtc" : "queued")).toLowerCase();
    const sm = statusMeta(st, isWr);
    const pct = Math.max(0, Math.min(100, Number(it.pct ?? it.progress ?? 0)));
    const rowId = `${it._src}:${it.id}`;

    const row = mk("div", "job"), top = mk("div", "job-top"), icoBox = mk("div", `job-ico ${sm.cls}`.trim());
    icoBox.appendChild(Icons.iconEl(sm.ico, 14));

    const body = mk("div", "job-body"), nameEl = mk("div", "job-name", it.name || "Untitled transfer");
    nameEl.title = it.name || "";
    const meta = mk("div", "job-meta");
    meta.appendChild(mk("span", `pill ${sm.cls}`.trim(), sm.label));
    const parts = [`${pct.toFixed(1)}%`];
    if (it.dl_speed > 0) parts.push(fmtSpeed(it.dl_speed));
    else if (it.total_bytes > 0) parts.push(fmtSize(it.total_bytes));
    if (it.peers > 0) parts.push(`${it.peers}p`);
    meta.appendChild(mk("span", "mono", parts.join(" · ")));
    body.append(nameEl, meta);
    if (isWr && it.note) {
      const nEl = mk("div", "job-note", String(it.note));
      nEl.title = String(it.note);
      body.appendChild(nEl);
    }

    const acts = mk("div", "job-acts");
    if (isWr && st === "complete") {
      acts.appendChild(makeIconAction("download", "Save files", () => saveWebRtcFiles(it)));
    }
    if (!isWr && st !== "complete" && st !== "completed") {
      const paused = st === "paused";
      acts.appendChild(makeIconAction(paused ? "play" : "pause", paused ? "Resume" : "Pause", () => controlTransfer(it, paused ? "resume" : "pause")));
    }
    const mag = it.magnet || it.source_uri || buildMagnetFromHash(it.info_hash);
    acts.appendChild(makeIconAction("more-vertical", "More actions", (btn) => openRowKebab(btn, it, mag)));

    top.append(icoBox, body, acts);
    const prog = mk("div", "progress"), bar = mk("div", `progress-bar ${sm.cls}`.trim());
    bar.style.width = `${pct}%`;
    prog.appendChild(bar);
    row.append(top, prog);
    card.appendChild(row);
  }
  wrap.appendChild(card);
}

async function controlTransfer(it, action) {
  try { await HubAPI.controlJob(it.id, action); showToast(action === "pause" ? "Transfer paused" : "Transfer resumed", "ok"); pollHub(); }
  catch (e) { showToast(friendlyError(e, "Action failed"), "err"); }
}

async function removeTransfer(it) {
  if (it._src === "webrtc") {
    state.webrtcQueue = state.webrtcQueue.filter((x) => x.id !== it.id);
    await chrome.storage.local.set({ webrtcQueue: state.webrtcQueue });
    if (it.info_hash) {
      chrome.runtime.sendMessage({ type: "STOP_WEBRTC", hash: it.info_hash }).catch(() => {});
    }
    chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
    renderQueue();
    showToast("Removed WebRTC item", "ok");
    return;
  }
  try { await HubAPI.controlJob(it.id, "remove"); showToast("Transfer removed", "ok"); pollHub(); }
  catch (e) { showToast(friendlyError(e, "Remove failed"), "err"); }
}

async function trySilentAutoPair(force = false) {
  if (state.pairingInFlight) return false;
  if (!force && Date.now() < state.pairBackoffUntil) return false;
  state.pairingInFlight = true;
  try {
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: state.port });
    if (res && res.ok) {
      state.pairFailCount = 0;
      state.pairBackoffUntil = 0;
      const wasDirty = !$("connSaveRow").hidden;
      state.port = normalizePort(res.port);
      state.rpcBaseUrl = String(res.rpcBaseUrl || `http://127.0.0.1:${state.port}`);
      state.token = String(res.token || "").trim();
      state.manualToken = false;
      if (!wasDirty) { $("cfgPort").value = formatRpcDisplay(state.port, state.rpcBaseUrl); if ($("cfgToken")) $("cfgToken").value = ""; syncConnSaveVisibility(); } renderTokenStatus();
      return true;
    }
  } catch (_e) {
  } finally {
    state.pairingInFlight = false;
  }
  state.pairFailCount = Math.min(state.pairFailCount + 1, 6);
  const delay = Math.min(MAX_PAIR_BACKOFF_MS, 2000 * (2 ** (state.pairFailCount - 1)));
  state.pairBackoffUntil = Date.now() + delay;
  return false;
}

async function pollHub() {
  if (state.pollInFlight) return;
  state.pollInFlight = true;
  try {
    if (!state.token) await trySilentAutoPair();
    try {
      const st = await HubAPI.poll();
      state.online = true;
      state.pairFailCount = 0;
      state.pairBackoffUntil = 0;
      state.localItems = Array.isArray(st.jobs) ? st.jobs : [];
      if (st.settings && st.settings.torrent_engine_mode) {
        state.engineMode = normalizeEngineMode(st.settings.torrent_engine_mode);
        chrome.storage.local.set({ engineMode: state.engineMode }).catch(() => {});
      }
      $("footDl").textContent = fmtSpeed(st.agg_dl ?? st.total_dl ?? 0);
      $("footUl").textContent = fmtSpeed(st.agg_ul ?? st.total_ul ?? 0);
    } catch (_e) {
      state.online = false; state.localItems = [];
      const wrDl = state.webrtcQueue.reduce((a, x) => a + (Number(x && x.dl_speed) || 0), 0);
      const wrUl = state.webrtcQueue.reduce((a, x) => a + (Number(x && x.ul_speed) || 0), 0);
      $("footDl").textContent = fmtSpeed(wrDl); $("footUl").textContent = fmtSpeed(wrUl);
      if (!(state.manualToken && state.token) && await trySilentAutoPair()) {
        try {
          const st = await HubAPI.poll();
          state.online = true; state.localItems = Array.isArray(st.jobs) ? st.jobs : [];
          if (st.settings && st.settings.torrent_engine_mode) {
            state.engineMode = normalizeEngineMode(st.settings.torrent_engine_mode);
            chrome.storage.local.set({ engineMode: state.engineMode }).catch(() => {});
          }
          $("footDl").textContent = fmtSpeed(st.agg_dl ?? st.total_dl ?? 0);
          $("footUl").textContent = fmtSpeed(st.agg_ul ?? st.total_ul ?? 0);
        } catch (_e2) {}
      }
    }
    renderModeUI();
    renderQueue();
  } finally {
    state.pollInFlight = false;
  }
}

let activeKebab = null;
function closeRowKebab() {
  if (activeKebab) { activeKebab.remove(); activeKebab = null; }
}
function openDeleteConfirm(it) {
  const modal = $("confirmModal"), nameEl = $("confirmName"), okBtn = $("confirmOk"), cancelBtn = $("confirmCancel");
  if (!modal || !okBtn || !cancelBtn) { removeTransfer(it); return; }
  if (nameEl) nameEl.textContent = it.name || "Untitled transfer";
  modal.hidden = false;
  const close = () => { modal.hidden = true; okBtn.onclick = null; cancelBtn.onclick = null; modal.onclick = null; };
  cancelBtn.onclick = close;
  modal.onclick = (e) => { if (e.target === modal) close(); };
  okBtn.onclick = () => { close(); removeTransfer(it); };
}
function openRowKebab(anchorBtn, it, mag) {
  closeRowKebab();
  const menu = mk("div", "kebab-menu");
  menu.setAttribute("role", "menu");
  if (mag) {
    const cp = mk("button", "kebab-item");
    cp.type = "button"; cp.setAttribute("role", "menuitem");
    cp.append(Icons.iconEl("copy", 13), mk("span", "", "Copy magnet"));
    cp.addEventListener("click", (e) => { e.stopPropagation(); closeRowKebab(); copyWithFeedback(mag, anchorBtn, "magnet"); });
    menu.appendChild(cp);
  }
  const del = mk("button", "kebab-item danger");
  del.type = "button"; del.setAttribute("role", "menuitem");
  del.append(Icons.iconEl("trash", 13), mk("span", "", "Delete"));
  del.addEventListener("click", (e) => { e.stopPropagation(); closeRowKebab(); openDeleteConfirm(it); });
  menu.appendChild(del);
  document.body.appendChild(menu);
  const r = anchorBtn.getBoundingClientRect();
  const mw = menu.offsetWidth || 148, mh = menu.offsetHeight || 72;
  const left = Math.max(8, Math.min(window.innerWidth - mw - 8, r.right - mw));
  const top = (r.bottom + mh + 8 > window.innerHeight) ? Math.max(8, r.top - mh - 4) : (r.bottom + 4);
  menu.style.left = `${left}px`;
  menu.style.top = `${top}px`;
  activeKebab = menu;
}
document.addEventListener("click", () => closeRowKebab());
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape") {
    closeRowKebab();
    const modal = $("confirmModal");
    if (modal && !modal.hidden) modal.hidden = true;
  }
});

async function addMagnetText(rawText) {
  const txt = String(rawText || "").trim();
  if (!txt) return false;
  const offline = navigator.onLine === false;
  try {
    // When connected to the local daemon (Normal or Auto mode), send directly to /api/add
    // so the transfer appears immediately in both the extension and the terminal/browser daemon.
    if (state.online && state.engineMode !== "webtorrent") {
      const res = await HubAPI.add({ text: txt, files: [] });
      if (res && res.ok !== false) {
        if (res.state && Array.isArray(res.state.jobs)) {
          state.localItems = res.state.jobs;
          renderQueue();
        }
        chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
        showToast(res.queued_paused_webrtc ? "Added to queue (paused)" : "Added to local queue", "ok");
        pollHub();
        return true;
      }
      showToast(friendlyError(res && res.error, "Could not add link"), "err");
      return false;
    }
    const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: txt });
    if (res && res.ok) {
      if (offline) showToast("Added to queue", "ok");
      else showToast(res.mode === "webtorrent" ? "Queued via WebRTC" : "Added to queue", "ok");
      const data = await chrome.storage.local.get(["webrtcQueue"]);
      state.webrtcQueue = Array.isArray(data.webrtcQueue) ? data.webrtcQueue : [];
      pollHub();
      return true;
    }
    showToast(friendlyError(res && res.error, "Could not add link"), "err");
    return false;
  } catch (e) { showToast(friendlyError(e, "Could not add link"), "err"); return false; }
}

async function importTorrentFiles(fileList) {
  const files = [...(fileList || [])].filter((f) => /\.torrent$/i.test(f.name));
  if (!files.length) { showToast("Select a .torrent file", "err"); return; }
  const tooLarge = files.find((f) => f.size > MAX_TORRENT_FILE_BYTES);
  if (tooLarge) { showToast(`${tooLarge.name} exceeds 10 MB limit`, "err"); return; }
  if (!state.online) { await trySilentAutoPair(true); try { await HubAPI.poll(); state.online = true; renderModeUI(); } catch (_e) {} }
  if (!state.online) { showToast("Start local Kyoko to import .torrent files", "err"); return; }
  const uploads = [];
  for (const f of files) {
    const b64 = await new Promise((resolve) => {
      const fr = new FileReader();
      fr.onload = () => resolve(String(fr.result || "").split(",")[1] || "");
      fr.onerror = () => resolve("");
      fr.readAsDataURL(f);
    });
    if (b64) uploads.push({ name: f.name, b64 });
  }
  if (!uploads.length) { showToast("Could not read selected .torrent file", "err"); return; }
  try {
    const res = await HubAPI.add({ text: "", files: uploads });
    showToast(
      navigator.onLine === false
        ? "Added to queue"
        : `Imported ${res.added || uploads.length} .torrent file(s)`,
      "ok"
    );
    pollHub();
  } catch (e) { showToast(friendlyError(e, "Import failed"), "err"); }
}

function renderSearchSkeleton() {
  const box = $("searchResults"), wrap = mk("div", "sr-skel");
  box.textContent = "";
  for (let i = 0; i < 4; i += 1) {
    const c = mk("div", "sr-skel-card"), b1 = mk("div", "sr-skel-bar"), b2 = mk("div", "sr-skel-bar");
    b1.style.width = `${65 + (i % 3) * 10}%`; b2.style.width = "42%"; b2.style.height = "9px";
    c.append(b1, b2); wrap.appendChild(c);
  }
  box.appendChild(wrap);
}

function renderSearchIdle() {
  state.pendingOfflineSearch = false;
  state.searchItems = [];
  state.searchPage = 1;
  state.searchHasMore = false;
  const box = $("searchResults");
  box.textContent = ""; $("searchStatus").hidden = true;
  box.appendChild(buildEmptyState("search", "Search public indexes", "Type a title or paste a search/RSS URL and press Enter."));
}

function renderSearchResultsList() {
  const items = state.searchItems;
  const cnt = items.length;
  const moreSuffix = state.searchHasMore && cnt > 0 ? " · more available" : "";
  $("searchStatus").textContent = `${cnt} ${cnt === 1 ? "result" : "results"}${moreSuffix}`;
  $("searchStatus").hidden = false;

  const box = $("searchResults");
  box.textContent = "";
  if (!cnt) {
    box.appendChild(buildEmptyState("search", "No results found", "Try different keywords."));
    return;
  }

  const card = mk("div", "list-card");
  for (const it of items) {
    const row = mk("div", "sr-item"), body = mk("div", "sr-body"), acts = mk("div", "sr-acts");
    body.append(mk("div", "sr-title", it.name || "Untitled"), mk("div", "sr-meta mono", `${fmtSize(it.size)} · ${it.seeders || 0} seeds · ${it.leechers || 0} peers · ${it.source || "Web"}`));
    if (it.magnet) acts.appendChild(makeIconAction("copy", "Copy magnet", (btn) => copyWithFeedback(it.magnet, btn, "magnet")));
    const key = itemDedupeKey(it), isAdded = key && state.addedMagnets.has(key);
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
    acts.appendChild(addBtn); row.append(body, acts); card.appendChild(row);
  }
  box.appendChild(card);

  if (state.searchHasMore && state.searchUsingHub) {
    const moreWrap = mk("div", "sr-more-wrap");
    const moreBtn = mk("button", "btn sm sr-more-btn", "View more");
    moreBtn.type = "button";
    moreBtn.addEventListener("click", async () => {
      moreBtn.disabled = true;
      moreBtn.textContent = "Loading...";
      await runSearch(state.searchPage + 1);
    });
    moreWrap.appendChild(moreBtn);
    box.appendChild(moreWrap);
  }
}

function getSearchOpts() {
  return { source: "all", sort_by: "default", seeders_mode: "auto", seeders_val: 0 };
}

async function runSearch(page = 1) {
  const q = $("searchQuery").value.trim();
  const sOpts = getSearchOpts();
  const seq = ++state.searchSeq;
  if (!q) { renderSearchIdle(); return; }
  const isUrlOrMagnet = /^(?:https?:\/\/|magnet:\?)/i.test(q);
  const isAppend = page > 1 && q === state.searchQuery && state.searchUsingHub;

  if (!isAppend) {
    state.searchQuery = q;
    state.searchPage = 1;
    state.searchItems = [];
    state.searchHasMore = false;
    $("searchStatus").hidden = true;
    renderSearchSkeleton();
  }

  if (navigator.onLine === false) {
    state.pendingOfflineSearch = true;
    $("searchStatus").textContent = "Waiting for internet...";
    $("searchStatus").hidden = false;
    if (!isAppend) renderSearchSkeleton();
    return;
  }
  state.pendingOfflineSearch = false;

  // Always verify local terminal/daemon connection first so connected mode uses the exact browser search engine.
  if (!state.online) {
    await trySilentAutoPair(true);
    try {
      const st = await HubAPI.poll();
      state.online = true;
      if (st && st.settings && typeof st.settings.torrent_engine_mode === "string") {
        const daemonMode = normalizeEngineMode(st.settings.torrent_engine_mode);
        if (daemonMode !== state.engineMode) {
          state.engineMode = daemonMode;
          chrome.storage.local.set({ engineMode: daemonMode }).catch(() => {});
        }
      }
      renderModeUI();
    } catch (_e) {
      state.online = false;
    }
  }

  let res = null;
  let usedHub = false;
  if (state.online) {
    try {
      res = await HubAPI.search(q, page, sOpts);
      usedHub = true;
    } catch (hubErr) {
      // Check if local terminal actually disconnected; only fall back to standalone if unreachable.
      let stillOnline = false;
      try { await HubAPI.poll(); stillOnline = true; } catch (_pe) { stillOnline = false; }
      state.online = stillOnline;
      renderModeUI();
      if (stillOnline) {
        if (seq !== state.searchSeq) return;
        if (!isAppend) {
          $("searchResults").textContent = "";
          $("searchStatus").hidden = true;
          $("searchResults").appendChild(buildEmptyState("offline", "Search unavailable", friendlyError(hubErr, "Could not reach search indexes."), "Retry", "refresh-cw", () => runSearch(1)));
        } else {
          showToast(friendlyError(hubErr, "Could not load more results"), "err");
          renderSearchResultsList();
        }
        return;
      }
    }
  }

  if (!res) {
    if (isUrlOrMagnet) {
      if (seq !== state.searchSeq) return;
      $("searchResults").textContent = "";
      $("searchStatus").hidden = true;
      $("searchResults").appendChild(
        buildEmptyState("offline", "Connect local Kyoko", "Start the local Kyoko daemon to search custom RSS or page URLs.", "Retry", "refresh-cw", () => runSearch(1))
      );
      return;
    }
    try {
      res = await standaloneSearch(q, sOpts);
      usedHub = false;
    } catch (e) {
      if (seq !== state.searchSeq) return;
      if (navigator.onLine === false) {
        state.pendingOfflineSearch = true;
        $("searchStatus").textContent = "Waiting for internet...";
        $("searchStatus").hidden = false;
        renderSearchSkeleton();
        return;
      }
      $("searchResults").textContent = "";
      $("searchStatus").hidden = true;
      $("searchResults").appendChild(buildEmptyState("offline", "Search unavailable", friendlyError(e, "Could not reach search indexes."), "Retry", "refresh-cw", () => runSearch(1)));
      return;
    }
  }

  if (seq !== state.searchSeq) return;
  const fresh = Array.isArray(res.results) ? res.results : [];
  state.searchUsingHub = usedHub;
  state.searchPage = page;
  if (isAppend) {
    const seen = new Set(state.searchItems.map((x) => itemDedupeKey(x)));
    for (const item of fresh) {
      const k = itemDedupeKey(item);
      if (k && !seen.has(k)) {
        seen.add(k);
        state.searchItems.push(item);
      }
    }
  } else {
    state.searchItems = fresh;
  }
  state.searchHasMore = Boolean(usedHub && fresh.length > 0 && (res.has_more || res.more_available));
  renderSearchResultsList();
}

function switchTab(name) {
  state.activeTab = name;
  if (name === "queue" || name === "search") state.lastMainTab = name;
  document.querySelectorAll(".utab").forEach((b) => {
    const on = b.dataset.tab === name;
    b.classList.toggle("is-active", on); b.setAttribute("aria-selected", on ? "true" : "false");
  });
  const setBtn = $("btnOpenSettings");
  if (setBtn) {
    const setOn = name === "settings";
    setBtn.classList.toggle("is-active", setOn);
    setBtn.setAttribute("aria-pressed", setOn ? "true" : "false");
  }
  ["queue", "search", "settings"].forEach((t) => {
    const p = $(`panel-${t}`), on = t === name;
    p.hidden = !on; p.classList.toggle("is-active", on);
  });
  if (name === "search") setTimeout(() => $("searchQuery").focus(), 40);
}

function openWorkstation() {
  const url = `http://127.0.0.1:${normalizePort(state.port)}/workstation`;
  if (typeof chrome !== "undefined" && chrome.tabs && chrome.tabs.create) chrome.tabs.create({ url });
  else window.open(url, "_blank", "noopener");
}

async function init() {
  Icons.hydrateAll(document);
  syncOnlineUi();
  window.addEventListener("offline", syncOnlineUi);
  window.addEventListener("online", () => {
    syncOnlineUi();
    chrome.runtime.sendMessage({ type: "REANNOUNCE_WEBRTC" }).catch(() => {});
    chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
    pollHub();
    if (state.pendingOfflineSearch) {
      state.pendingOfflineSearch = false;
      runSearch(1);
    }
  });

  const stored = await chrome.storage.local.get(["port", "rpcBaseUrl", "token", "manualToken", "autoIntercept", "theme", "webrtcQueue", "engineMode"]);
  state.port = normalizePort(stored.port);
  state.rpcBaseUrl = String(stored.rpcBaseUrl || `http://127.0.0.1:${state.port}`);
  state.token = String(stored.token || "").trim();
  state.manualToken = Boolean(stored.manualToken) || (Boolean(state.token) && !state.token.startsWith("kye_"));
  state.autoIntercept = Boolean(stored.autoIntercept);
  state.engineMode = normalizeEngineMode(stored.engineMode);
  state.theme = String(stored.theme || "system");
  state.webrtcQueue = Array.isArray(stored.webrtcQueue) ? stored.webrtcQueue : [];

  $("cfgPort").value = formatRpcDisplay(state.port, state.rpcBaseUrl); if ($("cfgToken")) $("cfgToken").value = ""; $("cfgIntercept").checked = state.autoIntercept; renderTokenStatus();
  syncConnSaveVisibility(); applyTheme(state.theme); renderModeUI(); renderSearchIdle();
  sysLightMq.addEventListener("change", () => { if (state.theme === "system") applyTheme("system"); });

  if (chrome.storage && chrome.storage.onChanged) {
    chrome.storage.onChanged.addListener((changes, area) => {
      if (area !== "local") return;
      let queueChanged = false;
      const wasDirty = !$("connSaveRow").hidden;
      if (changes.port || changes.rpcBaseUrl) {
        if (changes.port) state.port = normalizePort(changes.port.newValue);
        if (changes.rpcBaseUrl) state.rpcBaseUrl = String(changes.rpcBaseUrl.newValue || `http://127.0.0.1:${state.port}`);
        if (!wasDirty) $("cfgPort").value = formatRpcDisplay(state.port, state.rpcBaseUrl);
      }
      if (changes.manualToken) {
        state.manualToken = Boolean(changes.manualToken.newValue);
      }
      if (changes.token) {
        state.token = String(changes.token.newValue || "").trim();
        if (!changes.manualToken && state.token && !state.token.startsWith("kye_")) state.manualToken = true;
        renderTokenStatus();
      }
      if (changes.autoIntercept) {
        state.autoIntercept = Boolean(changes.autoIntercept.newValue);
        $("cfgIntercept").checked = state.autoIntercept;
      }
      if (changes.theme && changes.theme.newValue) {
        applyTheme(String(changes.theme.newValue));
      }
      if (changes.engineMode && changes.engineMode.newValue) {
        state.engineMode = normalizeEngineMode(changes.engineMode.newValue);
        renderModeUI();
        queueChanged = true;
      }
      if (changes.webrtcQueue) {
        state.webrtcQueue = Array.isArray(changes.webrtcQueue.newValue) ? changes.webrtcQueue.newValue : [];
        queueChanged = true;
      }
      syncConnSaveVisibility();
      if (queueChanged) renderQueue();
    });
  }

  document.querySelectorAll(".utab").forEach((b) => b.addEventListener("click", () => switchTab(b.dataset.tab)));
  $("btnOpenSettings").addEventListener("click", () => {
    switchTab(state.activeTab === "settings" ? state.lastMainTab : "settings");
  });
  $("btnOpenHub").addEventListener("click", openWorkstation);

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

  $("searchForm").addEventListener("submit", (e) => { e.preventDefault(); clearTimeout(state.searchTimer); runSearch(1); });
  $("searchQuery").addEventListener("input", () => {
    clearTimeout(state.searchTimer);
    const q = $("searchQuery").value.trim();
    if (!q) { renderSearchIdle(); return; }
    if (/^(?:https?:\/\/|magnet:\?)/i.test(q)) return;
    if (q.length >= 3) state.searchTimer = setTimeout(() => runSearch(1), 400);
  });

  if ($("cfgToken")) $("cfgToken").type = "password";
  if ($("btnManualTok")) $("btnManualTok").addEventListener("click", () => {
    const w = $("tokEditWrap");
    const btn = $("btnManualTok");
    if (!w) return;
    w.hidden = !w.hidden;
    if (btn) btn.classList.toggle("is-open", !w.hidden);
    if (!w.hidden && $("cfgToken")) { $("cfgToken").value = ""; $("cfgToken").focus(); }
    else if ($("cfgToken")) { $("cfgToken").value = ""; syncConnSaveVisibility(); }
  });
  if ($("btnRepairTok")) $("btnRepairTok").addEventListener("click", async () => {
    const b = $("btnRepairTok");
    b.disabled = true;
    b.classList.add("is-busy");
    const ok = await trySilentAutoPair(true);
    b.classList.remove("is-busy");
    b.disabled = false;
    renderTokenStatus();
    if (ok) { showToast("Re-paired with local Kyoko", "ok"); pollHub(); }
    else showToast("Local Kyoko not detected on port " + state.port, "err");
  });
  $("cfgPort").addEventListener("input", syncConnSaveVisibility);
  $("cfgToken").addEventListener("input", syncConnSaveVisibility);
  [$("cfgPort"), $("cfgToken")].forEach((inp) => {
    if (!inp) return;
    inp.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !$("connSaveRow").hidden) {
        e.preventDefault();
        $("btnSaveCfg").click();
      }
    });
  });
  if ($("btnCancelCfg")) {
    $("btnCancelCfg").addEventListener("click", () => {
      $("cfgPort").value = formatRpcDisplay(state.port, state.rpcBaseUrl);
      if ($("cfgToken")) $("cfgToken").value = "";
      if ($("tokEditWrap")) $("tokEditWrap").hidden = true;
      if ($("btnManualTok")) $("btnManualTok").classList.remove("is-open");
      syncConnSaveVisibility();
    });
  }
  $("btnSaveCfg").addEventListener("click", async () => {
    const parsedRpc = parseRpcEndpoint($("cfgPort").value);
    if (!parsedRpc.ok) {
      showToast(parsedRpc.error, "err");
      $("cfgPort").value = formatRpcDisplay(state.port, state.rpcBaseUrl);
      return;
    }
    const saveBtn = $("btnSaveCfg");
    saveBtn.disabled = true;
    state.port = parsedRpc.port;
    state.rpcBaseUrl = parsedRpc.baseUrl;
    const newTok = $("cfgToken") ? $("cfgToken").value.trim() : "";
    if (newTok) {
      state.token = newTok;
      state.manualToken = !newTok.startsWith("kye_");
    }
    $("cfgPort").value = formatRpcDisplay(state.port, state.rpcBaseUrl);
    if ($("cfgToken")) $("cfgToken").value = "";
    if ($("tokEditWrap")) $("tokEditWrap").hidden = true;
    if ($("btnManualTok")) $("btnManualTok").classList.remove("is-open");
    state.pairFailCount = 0; state.pairBackoffUntil = 0;
    await chrome.storage.local.set({
      port: state.port,
      rpcBaseUrl: state.rpcBaseUrl,
      token: state.token,
      manualToken: state.manualToken,
    });
    syncConnSaveVisibility();
    try {
      const st = await HubAPI.poll();
      state.online = true;
      state.localItems = Array.isArray(st.jobs) ? st.jobs : [];
      if (st.settings && st.settings.torrent_engine_mode) {
        state.engineMode = normalizeEngineMode(st.settings.torrent_engine_mode);
        chrome.storage.local.set({ engineMode: state.engineMode }).catch(() => {});
      }
      renderTokenStatus();
      renderModeUI();
      renderQueue();
      showToast("Connected & saved", "ok");
    } catch (err) {
      state.online = false;
      renderTokenStatus();
      renderModeUI();
      const status = err && err.status;
      if (status === 401 || status === 403) {
        showToast("Saved, but RPC token was rejected", "err");
      } else {
        showToast("Saved — waiting for local Kyoko", "ok");
      }
    } finally {
      saveBtn.disabled = false;
      chrome.runtime.sendMessage({ type: "REFRESH_BADGE" }).catch(() => {});
    }
  });

  $("cfgIntercept").addEventListener("change", async () => {
    state.autoIntercept = $("cfgIntercept").checked; await chrome.storage.local.set({ autoIntercept: state.autoIntercept });
    showToast(state.autoIntercept ? "Magnet interception enabled" : "Magnet interception disabled", "ok");
  });
  document.querySelectorAll("#themePicker .theme-btn").forEach((b) => b.addEventListener("click", async () => {
    const val = b.dataset.themeVal; applyTheme(val); await chrome.storage.local.set({ theme: val });
    if (state.online) HubAPI.updateSettings({ theme: val }).catch(() => {});
  }));

  await pollHub();
  state.pollTimer = setInterval(pollHub, 3000);
}

document.addEventListener("DOMContentLoaded", init);
