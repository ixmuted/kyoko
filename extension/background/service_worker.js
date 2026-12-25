const DEFAULT_PORT = 6888;
const PROBE_PORTS = [6888, 8080, 8000, 8090];

function extractInfoHash(uri) {
  const s = String(uri || "").trim();
  const m1 = s.match(/urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})/i);
  if (m1) return m1[1].toLowerCase();
  const m2 = s.match(/urn:btmh:1220([a-fA-F0-9]{64})/i);
  if (m2) return m2[1].toLowerCase();
  return /^[a-fA-F0-9]{40}$/.test(s) ? s.toLowerCase() : "";
}

async function getConfig() {
  const data = await chrome.storage.local.get([
    "port", "token", "autoIntercept", "theme", "webrtcQueue", "customSearchUrls",
  ]);
  return {
    port: Number(data.port) || DEFAULT_PORT,
    token: String(data.token || "").trim(),
    autoIntercept: Boolean(data.autoIntercept),
    engineMode: "auto",
    theme: String(data.theme || "system"),
    webrtcQueue: Array.isArray(data.webrtcQueue) ? data.webrtcQueue : [],
    customSearchUrls: Array.isArray(data.customSearchUrls) ? data.customSearchUrls : [],
  };
}

async function ensureOffscreen() {
  if (!chrome.offscreen || !chrome.offscreen.createDocument) return false;
  try {
    const has = chrome.offscreen.hasDocument ? await chrome.offscreen.hasDocument() : false;
    if (!has) {
      await chrome.offscreen.createDocument({
        url: "offscreen/offscreen.html",
        reasons: ["WEB_RTC"],
        justification: "Maintain WebRTC BitTorrent tracker signaling when local Kyoko daemon is offline.",
      });
    }
    return true;
  } catch (_e) {
    return false;
  }
}

async function autoPair(preferredPort) {
  const ports = [];
  if (preferredPort) ports.push(Number(preferredPort));
  for (const p of PROBE_PORTS) if (!ports.includes(p)) ports.push(p);

  for (const port of ports) {
    for (const host of ["127.0.0.1", "localhost"]) {
      try {
        const res = await fetch(`http://${host}:${port}/api/ext_pair`, {
          method: "GET",
          cache: "no-store",
          headers: { "X-Kyoko-Ext": "1" },
        });
        if (!res.ok) continue;
        const data = await res.json();
        if (data && data.ok && String(data.app || "").toLowerCase() === "kyoko" && data.token) {
          const finalPort = Number(data.port) || port;
          const token = String(data.token).trim();
          await chrome.storage.local.set({ port: finalPort, token, engineMode: "auto" });
          return { ok: true, port: finalPort, token, engineMode: "auto" };
        }
      } catch (_e) {
      }
    }
  }
  return { ok: false, error: "Local KYOKO terminal not detected on localhost." };
}

async function ensurePaired() {
  const cfg = await getConfig();
  if (cfg.token) return cfg;
  const paired = await autoPair(cfg.port);
  return paired.ok ? { ...cfg, port: paired.port, token: paired.token, engineMode: "auto" } : cfg;
}

const _seenJobStatus = new Map();
let _pollPrimed = false;

function notify(title, message, id) {
  const opts = { type: "basic", iconUrl: "../icons/icon128.png", title, message, contextMessage: "KYOKO" };
  if (id) chrome.notifications.create(id, opts);
  else chrome.notifications.create(opts);
}

if (chrome.notifications && chrome.notifications.onClicked) {
  chrome.notifications.onClicked.addListener((notifId) => {
    chrome.notifications.clear(notifId);
    getConfig().then((cfg) => {
      chrome.tabs.create({ url: `http://127.0.0.1:${cfg.port}/workstation` });
    });
  });
}

async function queueWebRtc(uriText) {
  const cfg = await getConfig();
  const h = extractInfoHash(uriText);
  const m = String(uriText).match(/dn=([^&]+)/i);
  const name = m ? decodeURIComponent(m[1].replace(/\+/g, " ")) : (h ? `Torrent ${h.slice(0, 12)}` : String(uriText).slice(0, 56));
  const item = {
    id: "wr_" + Math.random().toString(36).slice(2, 9),
    name, status: "webrtc", pct: 0, dl_speed: 0, peers: 0, seeders: 0,
    info_hash: h, magnet: /^magnet:/i.test(uriText) ? uriText : (h ? `magnet:?xt=urn:btih:${h}` : uriText),
    is_webrtc: true, created_at: Date.now(),
  };
  const next = [item, ...cfg.webrtcQueue.filter((x) => !h || x.info_hash !== h)].slice(0, 40);
  await chrome.storage.local.set({ webrtcQueue: next });
  if (h && await ensureOffscreen()) {
    chrome.runtime.sendMessage({ type: "OFFSCREEN_ANNOUNCE", hash: h }).catch(() => {});
  }
  const offline = typeof navigator !== "undefined" && navigator.onLine === false;
  notify(
    offline ? "Queued (offline)" : "Queued via WebRTC",
    offline ? `${name} saved — will start automatically when online.` : `${name} added to extension WebRTC queue.`
  );
  return { ok: true, added: 1, mode: "webtorrent", item };
}

async function reannounceWebRtcQueue() {
  const cfg = await getConfig();
  const active = cfg.webrtcQueue.filter((x) => x && x.info_hash && x.status !== "paused");
  if (!active.length) return;
  if (!(await ensureOffscreen())) return;
  for (const it of active) {
    chrome.runtime.sendMessage({ type: "OFFSCREEN_ANNOUNCE", hash: it.info_hash }).catch(() => {});
  }
}

async function sendToLocal(uriText, port, token) {
  let res = await fetch(`http://127.0.0.1:${port}/api/add`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Kyoko-Token": token },
    body: JSON.stringify({ text: uriText, files: [] }),
  });
  if (res.status === 401 || res.status === 403) {
    const re = await autoPair(port);
    if (re.ok) {
      res = await fetch(`http://127.0.0.1:${re.port}/api/add`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Kyoko-Token": re.token },
        body: JSON.stringify({ text: uriText, files: [] }),
      });
    }
  }
  return res.json().catch(() => ({ ok: false, error: `Local Hub returned HTTP ${res.status}` }));
}

async function sendToKyoko(uriText) {
  try {
    const cfg = await ensurePaired();
    if (!cfg.token) {
      return queueWebRtc(uriText);
    }
    const data = await sendToLocal(uriText, cfg.port, cfg.token);
    if (data && data.ok) {
      const offline = typeof navigator !== "undefined" && navigator.onLine === false;
      notify(
        offline ? "Queued in KYOKO (offline)" : "Queued in KYOKO",
        offline ? "Added to queue — will start automatically when online." : `Added ${data.added || 1} transfer(s) to local Hub.`
      );
      return { ...data, mode: "auto" };
    }
    notify("KYOKO Error", (data && data.error) || "Could not add link.");
    return data || { ok: false, error: "Could not add link." };
  } catch (_err) {
    return queueWebRtc(uriText);
  }
}

async function refreshBadge() {
  const cfg = await ensurePaired();
  if (!cfg.token) {
    const wrCnt = cfg.webrtcQueue.filter((x) => x.status === "webrtc").length;
    chrome.action.setBadgeText({ text: wrCnt > 0 ? String(wrCnt) : "" });
    chrome.action.setBadgeBackgroundColor({ color: "#c6613f" });
    return;
  }
  try {
    const res = await fetch(`http://127.0.0.1:${cfg.port}/api/poll`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Kyoko-Token": cfg.token },
      body: "{}",
    });
    if (res.status === 401 || res.status === 403) { await autoPair(cfg.port); return; }
    if (!res.ok) return;
    const st = await res.json();
    if (st.settings && st.settings.theme) {
      await chrome.storage.local.set({ theme: String(st.settings.theme).toLowerCase() });
    }
    const jobs = Array.isArray(st.jobs) ? st.jobs : [];
    const s = st.settings || {};
    const curIds = new Set();
    for (const j of jobs) {
      if (!j || !j.id) continue;
      curIds.add(j.id);
      const prev = _seenJobStatus.get(j.id);
      if (_pollPrimed && prev && prev !== j.status) {
        if (j.status === "complete" && s.notify_on_complete !== false) {
          notify("Download complete", j.name || "Transfer finished", `kyoko-done-${j.id}`);
        } else if (j.status === "error" && s.notify_on_error !== false) {
          notify("Transfer failed", j.name || "Transfer stopped with an error", `kyoko-err-${j.id}`);
        }
      }
      _seenJobStatus.set(j.id, j.status);
    }
    for (const k of Array.from(_seenJobStatus.keys())) {
      if (!curIds.has(k)) _seenJobStatus.delete(k);
    }
    _pollPrimed = true;
    const active = Number(st.active_cnt || 0);
    chrome.action.setBadgeText({ text: active > 0 ? String(active) : "" });
    chrome.action.setBadgeBackgroundColor({ color: "#c6613f" });
  } catch (_e) {
    const wrCnt = cfg.webrtcQueue.filter((x) => x.status === "webrtc").length;
    chrome.action.setBadgeText({ text: wrCnt > 0 ? String(wrCnt) : "" });
  }
}

chrome.runtime.onInstalled.addListener(() => {
  chrome.contextMenus.removeAll(() => {
    chrome.contextMenus.create({ id: "kyoko-download-link", title: "Download with KYOKO", contexts: ["link"] });
  });
  if (chrome.alarms) chrome.alarms.create("kyoko-poll", { periodInMinutes: 1 });
  ensurePaired().then(refreshBadge);
});

chrome.runtime.onStartup.addListener(() => {
  if (chrome.alarms) chrome.alarms.create("kyoko-poll", { periodInMinutes: 1 });
  ensurePaired().then(refreshBadge);
});

if (chrome.alarms) {
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm && alarm.name === "kyoko-poll") refreshBadge();
  });
}

chrome.contextMenus.onClicked.addListener((info) => {
  if (info.menuItemId === "kyoko-download-link" && info.linkUrl) {
    sendToKyoko(info.linkUrl).then(refreshBadge);
  }
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!msg || !msg.type) return;
  if (msg.type === "ADD_TORRENT" && msg.url) {
    sendToKyoko(msg.url).then((res) => { refreshBadge(); sendResponse(res); });
    return true;
  }
  if (msg.type === "REANNOUNCE_WEBRTC") {
    reannounceWebRtcQueue().then(() => sendResponse({ ok: true }));
    return true;
  }
  if (msg.type === "REFRESH_BADGE") {
    refreshBadge().then(() => sendResponse({ ok: true }));
    return true;
  }
  if (msg.type === "AUTO_PAIR") {
    autoPair(msg.port).then((res) => { if (res.ok) refreshBadge(); sendResponse(res); });
    return true;
  }
  if (msg.type === "OPEN_HUB") {
    getConfig().then((cfg) => {
      chrome.tabs.create({ url: `http://127.0.0.1:${cfg.port}/workstation` });
      sendResponse({ ok: true });
    });
    return true;
  }
  if (msg.type === "PAIR_TOKEN" && msg.token) {
    const senderUrl = (_sender && _sender.tab && _sender.tab.url) ? String(_sender.tab.url) : "";
    let senderOk = !_sender || !_sender.tab;
    if (!senderOk && senderUrl) {
      try {
        const u = new URL(senderUrl);
        senderOk = (u.protocol === "http:" || u.protocol === "https:") && (u.hostname === "127.0.0.1" || u.hostname === "localhost");
      } catch (_e) {
        senderOk = false;
      }
    }
    if (!senderOk) {
      sendResponse({ ok: false, error: "Forbidden sender origin for PAIR_TOKEN." });
      return true;
    }
    const patch = { port: Number(msg.port) || DEFAULT_PORT, token: String(msg.token).trim(), engineMode: "auto" };
    if (Array.isArray(msg.customSearchUrls)) patch.customSearchUrls = msg.customSearchUrls;
    chrome.storage.local.set(patch).then(() => { refreshBadge(); sendResponse({ ok: true, ...patch }); });
    return true;
  }
  if (msg.type === "WEBRTC_PEER_UPDATE" && msg.hash) {
    getConfig().then(async (cfg) => {
      const next = cfg.webrtcQueue.map((it) =>
        it.info_hash === msg.hash ? { ...it, seeders: Math.max(it.seeders || 0, msg.seeders), peers: Math.max(it.peers || 0, msg.peers) } : it
      );
      await chrome.storage.local.set({ webrtcQueue: next });
    });
  }
});
