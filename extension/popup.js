const DEFAULT_PORT = 6888;
const statusDot = document.getElementById("statusDot");
const subStats = document.getElementById("subStats");
const countsMeta = document.getElementById("countsMeta");
const settingsPanel = document.getElementById("settingsPanel");
const portInput = document.getElementById("portInput");
const tokenInput = document.getElementById("tokenInput");
const interceptInput = document.getElementById("interceptInput");
const uriInput = document.getElementById("uriInput");
const catSelect = document.getElementById("catSelect");
const altSpeedBtn = document.getElementById("altSpeedBtn");
const jobsList = document.getElementById("jobsList");
const toastEl = document.getElementById("toast");

let cfg = { port: DEFAULT_PORT, token: "", autoIntercept: false };
let activeFilter = "all";
let lastState = null;

function fmtBytes(n) {
  n = Math.max(0, Number(n) || 0);
  const u = ["B", "KB", "MB", "GB", "TB"];
  let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return (i >= 3 ? n.toFixed(2) : n.toFixed(1)) + " " + u[i];
}

function esc(s) {
  return String(s || "").replace(/[&<>"']/g, (m) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[m]));
}

function showToast(msg) {
  toastEl.textContent = msg;
  toastEl.classList.remove("hidden");
  clearTimeout(window.__t);
  window.__t = setTimeout(() => toastEl.classList.add("hidden"), 3000);
}

async function api(endpoint, payload = {}) {
  const res = await fetch(`http://127.0.0.1:${cfg.port}/api/${endpoint}?token=${encodeURIComponent(cfg.token)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return await res.json();
}

function renderState(st) {
  lastState = st;
  statusDot.classList.remove("offline");
  subStats.textContent = `DL ${fmtBytes(st.agg_dl)}/s · UL ${fmtBytes(st.agg_ul)}/s`;
  countsMeta.textContent = `${st.active_cnt} active · ${st.done_cnt} ready`;
  altSpeedBtn.classList.toggle("active", Boolean(st.alt_speed_enabled));

  const cats = Array.isArray(st.categories) && st.categories.length ? st.categories : ["Default"];
  const sig = cats.join("|");
  if (catSelect.dataset.sig !== sig) {
    const prev = catSelect.value || "Default";
    catSelect.dataset.sig = sig;
    catSelect.innerHTML = cats.map((c) => `<option value="${esc(c)}">${esc(c)}</option>`).join("");
    catSelect.value = cats.includes(prev) ? prev : "Default";
  }

  const allJobs = st.jobs || [];
  const jobs = allJobs.filter((j) => {
    if (activeFilter === "active") return ["resolving", "downloading", "queued"].includes(j.status);
    if (activeFilter === "complete") return j.status === "complete";
    return true;
  });

  if (!jobs.length) {
    jobsList.innerHTML = `<div class="empty">${allJobs.length ? "No transfers in this view." : "Queue empty. Paste a magnet above or right-click any magnet link."}</div>`;
    return;
  }

  jobsList.innerHTML = jobs.map((j) => {
    const done = j.status === "complete";
    const paused = j.status === "paused";
    const active = ["downloading", "resolving", "queued"].includes(j.status);
    return `
      <div class="job">
        <div class="job-head">
          <span class="job-name" title="${esc(j.name)}">${esc(j.name)}</span>
          <span class="job-status">${esc(j.status)}</span>
        </div>
        <div class="bar-bg"><div class="bar-fill ${done ? "done" : ""}" style="width:${Math.min(100, j.pct || 0)}%"></div></div>
        <div class="job-foot mono">
          <span>${Number(j.pct || 0).toFixed(1)}% · ${fmtBytes(j.dl_speed)}/s</span>
          <div class="job-btns">
            ${active ? `<button class="mini-btn" data-act="pause" data-id="${esc(j.id)}">Pause</button>` : ""}
            ${paused ? `<button class="mini-btn" data-act="resume" data-id="${esc(j.id)}">Resume</button>` : ""}
            <button class="mini-btn" data-act="remove" data-id="${esc(j.id)}">Remove</button>
          </div>
        </div>
      </div>
    `;
  }).join("");
}

async function poll() {
  if (!cfg.token) {
    statusDot.classList.add("offline");
    subStats.textContent = "Open Settings to pair token";
    countsMeta.textContent = "";
    return;
  }
  try {
    const st = await api("poll");
    if (st && st.jobs) {
      renderState(st);
      chrome.runtime.sendMessage({ type: "REFRESH_BADGE" });
    } else if (st && st.error) {
      statusDot.classList.add("offline");
      subStats.textContent = st.error;
    }
  } catch (_e) {
    statusDot.classList.add("offline");
    subStats.textContent = `Offline on :${cfg.port}`;
    countsMeta.textContent = "";
  }
}

document.getElementById("settingsBtn").addEventListener("click", () => {
  settingsPanel.classList.toggle("hidden");
});

document.getElementById("openWebBtn").addEventListener("click", () => {
  chrome.tabs.create({ url: `http://127.0.0.1:${cfg.port}/` });
});

document.getElementById("openSettingsPageBtn").addEventListener("click", () => {
  chrome.tabs.create({ url: `http://127.0.0.1:${cfg.port}/settings` });
});

altSpeedBtn.addEventListener("click", async () => {
  try {
    const res = await api("action", { action: "toggle_alt_speed" });
    if (res.state) renderState(res.state);
    showToast(res.state && res.state.alt_speed_enabled ? "Alt-Speed enabled." : "Standard speed restored.");
  } catch (_e) {
    showToast("KYOKO engine is offline.");
  }
});

document.getElementById("pauseAllBtn").addEventListener("click", async () => {
  try {
    const res = await api("action", { action: "pause_all" });
    if (res.state) renderState(res.state);
  } catch (_e) {}
});

document.getElementById("resumeAllBtn").addEventListener("click", async () => {
  try {
    const res = await api("action", { action: "resume_all" });
    if (res.state) renderState(res.state);
  } catch (_e) {}
});

document.querySelector(".tabs").addEventListener("click", (e) => {
  const btn = e.target.closest(".tab[data-filter]");
  if (!btn) return;
  activeFilter = btn.dataset.filter;
  document.querySelectorAll(".tab").forEach((b) => b.classList.toggle("active", b === btn));
  if (lastState) renderState(lastState);
});

document.getElementById("saveSettingsBtn").addEventListener("click", async () => {
  cfg.port = Number(portInput.value) || DEFAULT_PORT;
  cfg.token = tokenInput.value.trim();
  cfg.autoIntercept = interceptInput.checked;
  await chrome.storage.local.set(cfg);
  settingsPanel.classList.add("hidden");
  showToast("Settings saved.");
  poll();
});

document.getElementById("addBtn").addEventListener("click", async () => {
  const text = uriInput.value.trim();
  if (!text) return;
  try {
    const res = await api("add", { text, files: [], category: catSelect.value });
    if (res.ok) {
      uriInput.value = "";
      showToast(`Added ${res.added} item(s).`);
      if (res.state) renderState(res.state);
    } else {
      showToast(res.error || "Failed to add.");
    }
  } catch (_e) {
    showToast("KYOKO engine is offline.");
  }
});

jobsList.addEventListener("click", async (e) => {
  const btn = e.target.closest("button[data-act]");
  if (!btn) return;
  try {
    const res = await api("action", { action: btn.dataset.act, job_id: btn.dataset.id });
    if (res.state) renderState(res.state);
  } catch (_e) {}
});

chrome.storage.local.get(["port", "token", "autoIntercept"], (saved) => {
  cfg = {
    port: Number(saved.port) || DEFAULT_PORT,
    token: String(saved.token || "").trim(),
    autoIntercept: Boolean(saved.autoIntercept),
  };
  portInput.value = cfg.port;
  tokenInput.value = cfg.token;
  interceptInput.checked = cfg.autoIntercept;
  if (!cfg.token) settingsPanel.classList.remove("hidden");
  poll();
  setInterval(poll, 1200);
});
