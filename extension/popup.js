(function () {
  const $ = (id) => document.getElementById(id);
  let cfg = { port: 6888, token: "", autoIntercept: false };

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
  function showMsg(id, text, kind) {
    const el = $(id);
    el.textContent = text;
    el.className = "notice " + (kind || "");
    el.classList.remove("hidden");
    setTimeout(() => el.classList.add("hidden"), 3200);
  }
  function setStatus(online, label) {
    $("statusDot").classList.toggle("off", !online);
    $("statusTxt").textContent = label || (online ? "Connected" : "Offline");
  }

  async function loadConfig() {
    const data = await chrome.storage.local.get(["port", "token", "autoIntercept"]);
    cfg.port = Number(data.port) || 6888;
    cfg.token = String(data.token || "").trim();
    cfg.autoIntercept = Boolean(data.autoIntercept);
    $("portIn").value = cfg.port;
    $("tokIn").value = cfg.token;
    $("interceptIn").checked = cfg.autoIntercept;
    if (!cfg.token) {
      const paired = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: cfg.port }).catch(() => null);
      if (paired && paired.ok && paired.token) {
        cfg.port = paired.port;
        cfg.token = paired.token;
        $("portIn").value = cfg.port;
        $("tokIn").value = cfg.token;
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
      if (res.status === 401 || res.status === 403) {
        const paired = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: cfg.port }).catch(() => null);
        if (paired && paired.ok && paired.token) {
          cfg.token = paired.token; cfg.port = paired.port;
          $("tokIn").value = cfg.token;
          return api(ep, payload);
        }
      }
      return await res.json();
    } catch (_e) {
      return { ok: false, offline: true };
    }
  }

  async function poll() {
    const r = await api("poll", {});
    if (!r || !Array.isArray(r.jobs)) {
      setStatus(false, cfg.token ? "Offline" : "Not paired");
      return;
    }
    setStatus(true, "Live");
    $("kDl").textContent = fmtRate(r.agg_dl);
    $("kUl").textContent = fmtRate(r.agg_ul);
    $("kAct").textContent = String(r.active_cnt || 0);
    const list = $("jobList");
    if (!r.jobs.length) {
      list.innerHTML =
        '<div class="empty-box"><div class="empty-ic"><svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v7"/><path d="m8.5 11.5 3.5 3.5 3.5-3.5"/><path d="M8 17h8"/></svg></div>' +
        '<div class="empty-t">Queue is empty</div><div class="empty-s">Add a magnet link or open Hub to manage transfers.</div></div>';
      return;
    }
    list.innerHTML = r.jobs.slice(0, 12).map((j) => {
      const pct = Math.max(0, Math.min(100, Number(j.pct || 0)));
      const paused = j.status === "paused" || j.status === "error";
      const ok = j.status === "complete";
      return (
        `<div class="job">` +
          `<div class="job-top"><div class="job-name" title="${esc(j.name)}">${esc(j.name)}</div>` +
          `<button type="button" class="mini-btn" data-act="${paused ? "resume" : "pause"}" data-id="${esc(j.id)}">${paused ? "Resume" : "Pause"}</button></div>` +
          `<div class="prog${ok ? " ok" : ""}"><i style="width:${pct}%"></i></div>` +
          `<div class="job-meta"><span>${pct.toFixed(1)}% · ${fmtBytes(j.done_bytes)}</span><span>${fmtRate(j.dl_speed)}</span></div>` +
        `</div>`
      );
    }).join("");
  }

  document.querySelectorAll(".tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = btn.dataset.tab;
      document.querySelectorAll(".tab").forEach((b) => {
        const on = b === btn;
        b.classList.toggle("active", on);
        b.setAttribute("aria-selected", on ? "true" : "false");
      });
      document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + target));
    });
  });

  $("jobList").addEventListener("click", async (e) => {
    const b = e.target.closest("[data-act]");
    if (!b) return;
    await api("action", { action: b.dataset.act, job_id: b.dataset.id });
    poll();
  });

  $("openHubBtn").addEventListener("click", async () => {
    const r = await api("poll", {});
    if (r && Array.isArray(r.jobs)) {
      chrome.tabs.create({ url: `http://127.0.0.1:${cfg.port}/dashboard` });
    } else {
      chrome.tabs.create({ url: chrome.runtime.getURL("workspace.html") });
    }
  });

  $("pasteBtn").addEventListener("click", async () => {
    try {
      const t = await navigator.clipboard.readText();
      if (t && t.trim()) $("magInput").value = t.trim();
    } catch (_e) {
      showMsg("addMsg", "Press Ctrl+V to paste", "err");
    }
  });

  $("addBtn").addEventListener("click", async () => {
    const txt = $("magInput").value.trim();
    if (!txt) { showMsg("addMsg", "Paste a magnet URL or info hash first", "err"); return; }
    const res = await chrome.runtime.sendMessage({ type: "ADD_TORRENT", url: txt });
    if (res && res.ok) {
      $("magInput").value = "";
      showMsg("addMsg", `Added ${res.added || 1} transfer(s)`, "ok");
      poll();
    } else {
      showMsg("addMsg", (res && res.error) || "Could not add transfer", "err");
    }
  });

  $("autoPairBtn").addEventListener("click", async () => {
    const p = Number($("portIn").value) || 6888;
    const res = await chrome.runtime.sendMessage({ type: "AUTO_PAIR", port: p });
    if (res && res.ok && res.token) {
      cfg.port = res.port; cfg.token = res.token;
      $("portIn").value = cfg.port; $("tokIn").value = cfg.token;
      showMsg("setMsg", "Paired automatically", "ok");
      poll();
    } else {
      showMsg("setMsg", "Local Kyoko server not found", "err");
    }
  });

  $("saveBtn").addEventListener("click", async () => {
    cfg.port = Number($("portIn").value) || 6888;
    cfg.token = $("tokIn").value.trim();
    cfg.autoIntercept = $("interceptIn").checked;
    await chrome.storage.local.set(cfg);
    chrome.runtime.sendMessage({ type: "REFRESH_BADGE" });
    showMsg("setMsg", "Settings saved", "ok");
    poll();
  });

  let lastTab = "hub";
  document.querySelectorAll(".tab").forEach((b) => {
    b.addEventListener("click", () => {
      lastTab = b.dataset.tab;
      $("guideBtn").classList.remove("active");
    });
  });

  function showGuide(open) {
    const isOpen = typeof open === "boolean" ? open : !$("view-guide").classList.contains("active");
    if (isOpen) {
      $("daemonCmd").textContent = `python3 kyoko.py --daemon --port ${cfg.port}`;
      document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-guide"));
      document.querySelectorAll(".tab").forEach((t) => { t.classList.remove("active"); t.setAttribute("aria-selected", "false"); });
      $("guideBtn").classList.add("active");
    } else {
      $("guideBtn").classList.remove("active");
      document.querySelectorAll(".view").forEach((v) => v.classList.toggle("active", v.id === "view-" + lastTab));
      document.querySelectorAll(".tab").forEach((t) => {
        const on = t.dataset.tab === lastTab;
        t.classList.toggle("active", on);
        t.setAttribute("aria-selected", on ? "true" : "false");
      });
    }
  }

  $("guideBtn").addEventListener("click", () => showGuide());
  $("guideCloseBtn").addEventListener("click", () => showGuide(false));
  $("copyCmdBtn").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText($("daemonCmd").textContent);
      showMsg("guideMsg", "Command copied", "ok");
    } catch (_e) {
      showMsg("guideMsg", "Could not copy command", "err");
    }
  });

  loadConfig().then(() => {
    poll();
    setInterval(poll, 2200);
  });
})();
