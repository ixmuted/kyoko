(function () {
  const $ = (id) => document.getElementById(id);
  let cfg = { port: 6888, token: "" };
  let mode = "offline";
  let jobs = [];
  let webRtcQueue = [];
  let activeTab = "all";

  function fmtBytes(n) {
    n = Number(n || 0);
    if (!isFinite(n) || n <= 0) return "0 B";
    const u = ["B", "KB", "MB", "GB", "TB"];
    let i = 0;
    while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
    return n.toFixed(i === 0 ? 0 : 1) + " " + u[i];
  }
  function fmtRate(n) { return fmtBytes(n) + "/s"; }
  function esc(s) {
    return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  }

  async function initConfig() {
    if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
      const data = await chrome.storage.local.get(["port", "token", "webRtcQueue"]);
      cfg.port = Number(data.port) || 6888;
      cfg.token = String(data.token || "").trim();
      webRtcQueue = Array.isArray(data.webRtcQueue) ? data.webRtcQueue : [];
      if (!cfg.token && chrome.runtime && chrome.runtime.sendMessage) {
        const paired = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: cfg.port }).catch(() => null);
        if (paired && paired.ok && paired.token) {
          cfg.port = paired.port;
          cfg.token = paired.token;
        }
      }
    }
  }

  async function api(ep, payload) {
    if (!cfg.token) return { ok: false, offline: true };
    try {
      const res = await fetch(`http://127.0.0.1:${cfg.port}/api/${ep}`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Kyoko-Token": cfg.token },
        body: JSON.stringify(payload || {}),
      });
      if (!res.ok) return { ok: false, offline: res.status >= 500 };
      return await res.json();
    } catch (_e) {
      return { ok: false, offline: true };
    }
  }

  function groupOf(j) {
    if (j.status === "paused" || j.status === "error") return "paused";
    if (j.status === "complete") return "done";
    return "active";
  }

  function render() {
    const q = $("qSearch").value.trim().toLowerCase();
    const src = mode === "daemon" ? jobs : webRtcQueue;
    const filtered = src.filter((j) => {
      if (activeTab !== "all" && groupOf(j) !== activeTab) return false;
      if (q && String(j.name || "").toLowerCase().indexOf(q) === -1) return false;
      return true;
    });
    const box = $("queue");
    if (!filtered.length) {
      box.innerHTML =
        '<div class="empty"><div class="empty-ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v7"/><path d="m8.5 11.5 3.5 3.5 3.5-3.5"/><path d="M8 17h8"/></svg></div>' +
        `<h3>${src.length ? "No matching transfers" : "Queue is empty"}</h3></div>`;
      return;
    }
    box.innerHTML = filtered.map((j) => {
      const pct = Math.max(0, Math.min(100, Number(j.pct || 0)));
      const paused = j.status === "paused" || j.status === "error";
      const ok = j.status === "complete";
      return (
        `<div class="job">` +
          `<div class="job-top"><div class="job-name">${esc(j.name)}</div>` +
          `<div class="cluster">` +
            (mode === "daemon" ? `<button type="button" class="btn sm" data-act="${paused ? "resume" : "pause"}" data-id="${esc(j.id)}">${paused ? "Resume" : "Pause"}</button>` : "") +
            `<button type="button" class="btn sm danger" data-rm="${esc(j.id)}">Remove</button>` +
          `</div></div>` +
          `<div class="prog${ok ? " ok" : ""}"><i style="width:${pct}%"></i></div>` +
          `<div class="job-meta"><span>${esc(j.status || "queued")} · ${pct.toFixed(1)}% · ${fmtBytes(j.done_bytes)} / ${j.total_bytes ? fmtBytes(j.total_bytes) : "--"}</span><span>DL ${fmtRate(j.dl_speed)} · UL ${fmtRate(j.ul_speed)}</span></div>` +
        `</div>`
      );
    }).join("");
  }

  async function poll() {
    const r = await api("poll", {});
    if (r && Array.isArray(r.jobs)) {
      mode = "daemon";
      jobs = r.jobs;
      $("modeDot").className = "dot";
      $("modeTxt").textContent = "Live";
      const openBtn = $("openLocalBtn");
      openBtn.href = `http://127.0.0.1:${cfg.port}/dashboard`;
      openBtn.classList.remove("hidden");
      $("kDl").textContent = fmtRate(r.agg_dl);
      $("kUl").textContent = fmtRate(r.agg_ul);
      $("kAct").textContent = String(r.active_cnt || 0);
      $("kDone").textContent = String(r.done_cnt || 0);
    } else {
      mode = "webrtc";
      $("modeDot").className = "dot webrtc";
      $("modeTxt").textContent = "WebRTC";
      $("openLocalBtn").classList.add("hidden");
      $("kDl").textContent = "0 B/s";
      $("kUl").textContent = "0 B/s";
      $("kAct").textContent = String(webRtcQueue.length);
      $("kDone").textContent = "0";
    }
    render();
  }

  async function addInputs(text) {
    const parts = String(text || "").split(/[\n,]+/).map((s) => s.trim()).filter(Boolean);
    if (!parts.length) return;
    if (mode === "daemon") {
      const r = await api("add", { text: parts.join("\n"), category: "Default" });
      if (r && r.ok) { $("magnetIn").value = ""; poll(); }
      return;
    }
    for (const p of parts) {
      const m = p.match(/dn=([^&]+)/i);
      const name = m ? decodeURIComponent(m[1].replace(/\+/g, " ")) : p.slice(0, 64);
      webRtcQueue.unshift({ id: "wr_" + Math.random().toString(36).slice(2, 9), name, status: "queued", pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0, source: p });
    }
    if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
      chrome.storage.local.set({ webRtcQueue });
    }
    $("magnetIn").value = "";
    render();
  }

  $("btnAdd").addEventListener("click", () => addInputs($("magnetIn").value));
  $("btnPaste").addEventListener("click", async () => {
    try { const t = await navigator.clipboard.readText(); if (t && t.trim()) $("magnetIn").value = t.trim(); } catch (_e) {}
  });
  $("btnImport").addEventListener("click", () => $("torrentFile").click());
  $("torrentFile").addEventListener("change", async (e) => {
    const files = Array.from(e.target.files || []).filter((f) => /\.torrent$/i.test(f.name));
    e.target.value = "";
    if (!files.length || mode !== "daemon") return;
    const ups = [];
    for (const f of files) {
      const b64 = await new Promise((res) => { const fr = new FileReader(); fr.onload = () => res(String(fr.result || "").split(",")[1] || ""); fr.readAsDataURL(f); });
      ups.push({ name: f.name, b64 });
    }
    await api("add", { files: ups, category: "Default" });
    poll();
  });

  $("queue").addEventListener("click", async (e) => {
    const actBtn = e.target.closest("[data-act]");
    if (actBtn && mode === "daemon") {
      await api("action", { action: actBtn.dataset.act, job_id: actBtn.dataset.id });
      poll();
      return;
    }
    const rmBtn = e.target.closest("[data-rm]");
    if (rmBtn) {
      const id = rmBtn.dataset.rm;
      if (mode === "daemon") {
        await api("action", { action: "remove", job_id: id, delete_files: false });
        poll();
      } else {
        webRtcQueue = webRtcQueue.filter((x) => x.id !== id);
        if (typeof chrome !== "undefined" && chrome.storage && chrome.storage.local) {
          chrome.storage.local.set({ webRtcQueue });
        }
        render();
      }
    }
  });

  document.querySelectorAll("[data-tab]").forEach((b) => {
    b.addEventListener("click", () => {
      activeTab = b.dataset.tab;
      document.querySelectorAll("[data-tab]").forEach((x) => x.classList.toggle("active", x === b));
      render();
    });
  });
  $("qSearch").addEventListener("input", render);


  function localBase() { return "http://" + ["127", "0", "0", "1"].join(".") + ":" + cfg.port; }
  function toggleNav(force) {
    const open = typeof force === "boolean" ? force : !document.body.classList.contains("nav-open");
    document.body.classList.toggle("nav-open", open);
    const btn = $("navToggle");
    if (btn) btn.setAttribute("aria-expanded", open ? "true" : "false");
  }
  const navBtn = $("navToggle");
  if (navBtn) navBtn.addEventListener("click", (e) => { e.stopPropagation(); toggleNav(); });
  const navScrim = $("navScrim");
  if (navScrim) navScrim.addEventListener("click", () => toggleNav(false));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") toggleNav(false); });
  document.querySelectorAll("#sbNav a[data-route]").forEach((a) => {
    a.addEventListener("click", (e) => {
      e.preventDefault();
      toggleNav(false);
      const route = a.getAttribute("data-route");
      if (route === "/dashboard") return;
      window.open(localBase() + route, "_blank", "noopener");
    });
  });
  const brandLink = $("brandLink");
  if (brandLink) brandLink.addEventListener("click", (e) => {
    e.preventDefault();
    window.open(localBase() + "/", "_blank", "noopener");
  });

  initConfig().then(() => {
    poll();
    setInterval(poll, 2200);
  });
})();
