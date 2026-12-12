const DEFAULT_PORT = 6888;
const SVG_PAUSE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="6" y="4" width="4" height="16" rx="1"/><rect x="14" y="4" width="4" height="16" rx="1"/></svg>';
const SVG_PLAY = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="6 4 20 12 6 20 6 4"/></svg>';
const SVG_TRASH = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M3 6h18"/><path d="M8 6V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v2"/><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6"/></svg>';

const ALLOWED_PAGES = ["/", "/home", "/dashboard", "/upload", "/history", "/settings"];
let cfg = { port: DEFAULT_PORT, token: "", autoIntercept: false, landingPage: "/" };
let lastState = null;

function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function showToast(msg) {
  const el = document.getElementById("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(window._t);
  window._t = setTimeout(() => el.classList.remove("show"), 2200);
}

function showView(name) {
  ["main", "guide", "settings"].forEach((v) => {
    document.getElementById("view-" + v).classList.toggle("hidden", v !== name);
  });
}

async function loadCfg() {
  const data = await chrome.storage.local.get(["port", "token", "autoIntercept", "landingPage"]);
  cfg = {
    port: Number(data.port) || DEFAULT_PORT,
    token: String(data.token || "").trim(),
    autoIntercept: Boolean(data.autoIntercept),
    landingPage: ALLOWED_PAGES.includes(data.landingPage) ? data.landingPage : "/",
  };
  document.getElementById("cfg-port").value = cfg.port;
  document.getElementById("cfg-token").value = cfg.token;
  document.getElementById("cfg-intercept").checked = cfg.autoIntercept;
  document.getElementById("cfg-landing").value = cfg.landingPage;
}

async function api(endpoint, body) {
  const url = `http://127.0.0.1:${cfg.port}/api/${endpoint}?token=${encodeURIComponent(cfg.token)}`;
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Kyoko-Token": cfg.token },
    body: JSON.stringify(body || {}),
  });
  if (!res.ok) throw new Error("HTTP " + res.status);
  return await res.json();
}

let isDaemonOnline = false;
function setOnline(ok) {
  isDaemonOnline = Boolean(ok);
  const dot = document.getElementById("status-dot");
  dot.classList.toggle("offline", !ok);
  dot.title = ok ? "Connected to KYOKO" : "Offline — click ? for daemon setup";
}

function fmtBytes(n) {
  n = Number(n || 0);
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return n.toFixed(i === 0 ? 0 : (n < 10 ? 2 : 1)) + " " + u[i];
}

function renderState(st) {
  lastState = st;
  document.getElementById("st-dl").textContent = fmtBytes(st.agg_dl || 0) + "/s";
  document.getElementById("st-ul").textContent = fmtBytes(st.agg_ul || 0) + "/s";

  const jobs = st.jobs || [];
  const actN = jobs.filter((j) => ["downloading", "metadata", "seeding", "queued", "checking"].includes(j.status)).length;
  const pausedN = jobs.filter((j) => j.status === "paused").length;

  document.getElementById("st-act").textContent = String(actN);
  document.getElementById("btn-pause-all").classList.toggle("hidden", actN === 0);
  document.getElementById("btn-resume-all").classList.toggle("hidden", pausedN === 0);
  document.getElementById("btn-alt").classList.toggle("active", Boolean(st.alt_speed_enabled));

  const box = document.getElementById("jobs");
  if (!jobs.length) {
    box.innerHTML = '<div class="empty"><strong>Queue is empty</strong>Paste a magnet URI above or right-click any link to send it to KYOKO.</div>';
    return;
  }

  box.innerHTML = jobs.map((j) => {
    const pct = Math.max(0, Math.min(100, Number(j.progress || 0)));
    const isPaused = j.status === "paused" || j.status === "error";
    const fillCls = j.status === "complete" || j.status === "seeding" ? "done" : (j.status === "paused" ? "paused" : "");
    return `
      <div class="job">
        <div class="job-top">
          <div class="job-name">${esc(j.name)}</div>
          <div class="job-btns">
            <button class="ico-btn sm" data-act="${isPaused ? "resume" : "pause"}" data-id="${esc(j.id)}" title="${isPaused ? "Resume" : "Pause"}" aria-label="${isPaused ? "Resume" : "Pause"}">${isPaused ? SVG_PLAY : SVG_PAUSE}</button>
            <button class="ico-btn sm danger" data-act="remove" data-id="${esc(j.id)}" title="Remove" aria-label="Remove">${SVG_TRASH}</button>
          </div>
        </div>
        <div class="bar"><div class="bar-fill ${fillCls}" style="width:${pct}%"></div></div>
        <div class="job-meta mono">
          <span>${pct.toFixed(1)}% · ${esc(j.dl_speed_h || "0 B/s")}</span>
          <span>ETA ${esc(j.eta_h || "--")}</span>
        </div>
      </div>`;
  }).join("");
}

async function poll() {
  if (!cfg.token) {
    setOnline(false);
    document.getElementById("jobs").innerHTML = '<div class="empty"><strong>Not paired yet</strong>Click the ? button for the 3-step daemon guide, then paste your token in Settings.</div>';
    return;
  }
  try {
    const st = await api("poll", {});
    if (!st || typeof st !== "object" || !Array.isArray(st.jobs)) {
      throw new Error("Invalid KYOKO response");
    }
    setOnline(true);
    renderState(st);
    chrome.runtime.sendMessage({ type: "REFRESH_BADGE" });
  } catch (_e) {
    setOnline(false);
    document.getElementById("st-dl").textContent = "--";
    document.getElementById("st-ul").textContent = "--";
    document.getElementById("st-act").textContent = "0";
    document.getElementById("jobs").innerHTML = '<div class="empty"><strong>Daemon unreachable</strong>Start KYOKO on port ' + cfg.port + ' or click ? for setup steps.</div>';
  }
}

document.getElementById("jobs").addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  try {
    const res = await api("action", { action: btn.dataset.act, job_id: btn.dataset.id });
    if (res.state) renderState(res.state);
  } catch (_e) {
    showToast("Action failed");
  }
});

document.getElementById("btn-add").addEventListener("click", async () => {
  const inp = document.getElementById("magnet-in");
  const text = inp.value.trim();
  if (!text) return;
  try {
    const res = await api("add", { text });
    if (res.state) renderState(res.state);
    if (res.ok) { inp.value = ""; showToast("Added to queue"); }
    else showToast(res.error || "Could not add");
  } catch (_e) {
    showToast("Cannot reach KYOKO");
  }
});

document.getElementById("magnet-in").addEventListener("keydown", (e) => {
  if (e.key === "Enter") document.getElementById("btn-add").click();
});

document.getElementById("btn-pause-all").addEventListener("click", async () => {
  const res = await api("action", { action: "pause_all" });
  if (res.state) renderState(res.state);
});

document.getElementById("btn-resume-all").addEventListener("click", async () => {
  const res = await api("action", { action: "resume_all" });
  if (res.state) renderState(res.state);
});

document.getElementById("btn-alt").addEventListener("click", async () => {
  const cur = Boolean(lastState && lastState.alt_speed_enabled);
  const res = await api("action", { action: "toggle_alt_speed", enabled: !cur });
  if (res.state) renderState(res.state);
  showToast(!cur ? "Alt-Speed enabled" : "Alt-Speed disabled");
});

function openKyokoPage() {
  if (isDaemonOnline) {
    const safePath = ALLOWED_PAGES.includes(cfg.landingPage) ? cfg.landingPage : "/";
    chrome.tabs.create({ url: `http://127.0.0.1:${cfg.port}${safePath}` });
  } else {
    const wsUrl = (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.getURL)
      ? chrome.runtime.getURL("workspace.html")
      : "workspace.html";
    chrome.tabs.create({ url: wsUrl });
    showToast("Terminal offline — opened Chrome-Native Workspace");
  }
}

document.getElementById("btn-open-web").addEventListener("click", openKyokoPage);

document.getElementById("btn-guide").addEventListener("click", () => {
  const visible = !document.getElementById("view-guide").classList.contains("hidden");
  showView(visible ? "main" : "guide");
});
document.getElementById("btn-guide-close").addEventListener("click", () => showView("main"));

document.getElementById("btn-settings").addEventListener("click", () => {
  const visible = !document.getElementById("view-settings").classList.contains("hidden");
  showView(visible ? "main" : "settings");
});
document.getElementById("btn-set-close").addEventListener("click", () => showView("main"));

document.getElementById("btn-copy-cmd").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(document.getElementById("daemon-cmd").textContent);
    showToast("Command copied");
  } catch (_e) {
    showToast("Copy failed");
  }
});

document.getElementById("btn-save-cfg").addEventListener("click", async () => {
  cfg.port = Number(document.getElementById("cfg-port").value) || DEFAULT_PORT;
  cfg.token = document.getElementById("cfg-token").value.trim();
  cfg.autoIntercept = document.getElementById("cfg-intercept").checked;
  const lp = document.getElementById("cfg-landing").value;
  cfg.landingPage = ALLOWED_PAGES.includes(lp) ? lp : "/";
  await chrome.storage.local.set(cfg);
  showToast("Saved");
  showView("main");
  poll();
});

loadCfg().then(() => {
  poll();
  setInterval(poll, 2200);
});

;(() => { const b = document.getElementById('btn-chrome-ws'); if (b) b.addEventListener('click', () => { const url = (typeof chrome !== 'undefined' && chrome.runtime && chrome.runtime.getURL) ? chrome.runtime.getURL('workspace.html') : 'workspace.html'; if (typeof chrome !== 'undefined' && chrome.tabs && chrome.tabs.create) chrome.tabs.create({ url }); else window.open(url, '_blank'); }); })();
