const DEFAULT_PORT = 6888;
const PROBE_PORTS = [6888, 8080, 8000, 8090];
const MAX_URI_LEN = 16384;
const MAX_TOKEN_LEN = 512;
const MAX_CUSTOM_URLS = 20;
const MAX_CUSTOM_URL_LEN = 2048;

function randomHex(byteLen = 32) {
  const bytes = new Uint8Array(byteLen);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

async function sha256Hex(text) {
  const enc = new TextEncoder().encode(String(text || ""));
  const digest = await crypto.subtle.digest("SHA-256", enc);
  return Array.from(new Uint8Array(digest), (b) => b.toString(16).padStart(2, "0")).join("");
}

function getExtOrigin() {
  try {
    return chrome.runtime.getURL("").replace(/\/$/, "");
  } catch (_e) {
    return "";
  }
}

function isValidPort(val) {
  const n = Number(val);
  return Number.isInteger(n) && n >= 1024 && n <= 65535;
}

function normalizePort(val) {
  return isValidPort(val) ? Number(val) : DEFAULT_PORT;
}

function safeDecode(str) {
  try {
    return decodeURIComponent(str);
  } catch (_e) {
    return String(str || "");
  }
}

function extractInfoHash(uri) {
  const s = String(uri || "").trim();
  const m1 = s.match(/urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})/i);
  if (m1) return m1[1].toLowerCase();
  const m2 = s.match(/urn:btmh:1220([a-fA-F0-9]{64})/i);
  if (m2) return m2[1].toLowerCase();
  return /^[a-fA-F0-9]{40}$/.test(s) ? s.toLowerCase() : "";
}

function buildMagnetFromHash(h) {
  const clean = String(h || "").trim().toLowerCase();
  if (/^[0-9a-f]{64}$/.test(clean)) return `magnet:?xt=urn:btmh:1220${clean}`;
  if (/^[0-9a-f]{40}$/.test(clean) || /^[a-z2-7]{32}$/.test(clean)) return `magnet:?xt=urn:btih:${clean}`;
  return "";
}

function isValidTorrentInput(raw) {
  if (typeof raw !== "string") return false;
  const s = raw.trim();
  if (!s || s.length > MAX_URI_LEN) return false;
  if (/^magnet:\?/i.test(s)) return true;
  if (/^[0-9a-fA-F]{40}$/.test(s)) return true;
  if (/^https?:\/\//i.test(s)) {
    try {
      const u = new URL(s);
      return u.protocol === "http:" || u.protocol === "https:";
    } catch (_e) {
      return false;
    }
  }
  return false;
}

function sanitizeCustomSearchUrls(rawList) {
  if (!Array.isArray(rawList)) return [];
  const out = [];
  const seen = new Set();
  for (const item of rawList) {
    if (typeof item !== "string") continue;
    const trimmed = item.trim();
    if (!trimmed || trimmed.length > MAX_CUSTOM_URL_LEN) continue;
    try {
      const u = new URL(trimmed);
      if (u.protocol !== "http:" && u.protocol !== "https:") continue;
      const href = u.href;
      if (seen.has(href)) continue;
      seen.add(href);
      out.push(href);
      if (out.length >= MAX_CUSTOM_URLS) break;
    } catch (_e) {
    }
  }
  return out;
}

function makeQueueId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return "wr_" + crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  crypto.getRandomValues(bytes);
  return "wr_" + Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

async function fetchWithTimeout(url, options, timeoutMs = 4000) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  try {
    return await fetch(url, { ...(options || {}), signal: ctrl.signal });
  } finally {
    clearTimeout(timer);
  }
}

function isLoopbackHttpOrigin(urlStr, expectedPort) {
  try {
    const u = new URL(String(urlStr || ""));
    if (u.protocol !== "http:" && u.protocol !== "https:") return false;
    if (u.hostname !== "127.0.0.1" && u.hostname !== "localhost") return false;
    const p = u.port ? Number(u.port) : (u.protocol === "https:" ? 443 : 80);
    return isValidPort(p) && p === expectedPort;
  } catch (_e) {
    return false;
  }
}

function normalizeEngineMode(val) {
  const m = String(val || "").toLowerCase();
  return (m === "auto" || m === "local" || m === "webtorrent") ? m : "auto";
}

async function getConfig() {
  const data = await chrome.storage.local.get([
    "port", "token", "autoIntercept", "engineMode", "theme", "webrtcQueue", "customSearchUrls",
  ]);
  return {
    port: normalizePort(data.port),
    token: String(data.token || "").trim(),
    autoIntercept: Boolean(data.autoIntercept),
    engineMode: normalizeEngineMode(data.engineMode),
    theme: String(data.theme || "system"),
    webrtcQueue: Array.isArray(data.webrtcQueue) ? data.webrtcQueue : [],
    customSearchUrls: sanitizeCustomSearchUrls(data.customSearchUrls),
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
  if (isValidPort(preferredPort)) ports.push(Number(preferredPort));
  for (const p of PROBE_PORTS) if (!ports.includes(p)) ports.push(p);
  const extOrigin = getExtOrigin();

  for (const port of ports) {
    for (const host of ["127.0.0.1", "localhost"]) {
      try {
        const chRes = await fetchWithTimeout(`http://${host}:${port}/api/ext_pair?step=challenge`, {
          method: "GET",
          cache: "no-store",
          headers: { "X-Kyoko-Ext": "1" },
        }, 2500);
        if (!chRes.ok) continue;
        const ch = await chRes.json();
        if (
          !ch ||
          !ch.ok ||
          ch.step !== "challenge" ||
          String(ch.app || "").toLowerCase() !== "kyoko" ||
          typeof ch.nonce !== "string" ||
          typeof ch.challenge_mac !== "string"
        ) {
          continue;
        }
        const chPort = isValidPort(Number(ch.port)) ? Number(ch.port) : port;
        if (chPort !== port) continue;
        const clientNonce = randomHex(32);
        const proof = await sha256Hex(`${ch.challenge_mac}:${clientNonce}:${extOrigin}:${port}`);
        const verRes = await fetchWithTimeout(`http://${host}:${port}/api/ext_pair`, {
          method: "POST",
          cache: "no-store",
          headers: { "Content-Type": "application/json", "X-Kyoko-Ext": "1" },
          body: JSON.stringify({
            step: "verify",
            nonce: ch.nonce,
            ts: ch.ts,
            challenge_mac: ch.challenge_mac,
            client_nonce: clientNonce,
            proof,
          }),
        }, 3000);
        if (!verRes.ok) continue;
        const data = await verRes.json();
        const rawTok = (data && typeof data.token === "string") ? data.token.trim() : "";
        const reportedPort = Number(data && data.port);
        const finalPort = isValidPort(reportedPort) ? reportedPort : port;
        if (
          data &&
          data.ok &&
          String(data.app || "").toLowerCase() === "kyoko" &&
          rawTok.startsWith("kye_") &&
          rawTok.length <= MAX_TOKEN_LEN &&
          finalPort === port
        ) {
          const stored = await chrome.storage.local.get(["engineMode"]);
          const engineMode = normalizeEngineMode(stored.engineMode);
          await chrome.storage.local.set({ port: finalPort, token: rawTok, engineMode });
          return { ok: true, port: finalPort, token: rawTok, engineMode };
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
  return paired.ok ? { ...cfg, port: paired.port, token: paired.token, engineMode: paired.engineMode } : cfg;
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
      chrome.tabs.create({ url: `http://127.0.0.1:${normalizePort(cfg.port)}/workstation` });
    });
  });
}

async function queueWebRtc(uriText) {
  if (!isValidTorrentInput(uriText)) {
    return { ok: false, error: "Invalid magnet or torrent URL." };
  }
  const cleanUri = uriText.trim();
  const cfg = await getConfig();
  const h = extractInfoHash(cleanUri);
  const m = cleanUri.match(/dn=([^&]+)/i);
  const name = m ? safeDecode(m[1].replace(/\+/g, " ")) : (h ? `Torrent ${h.slice(0, 12)}` : cleanUri.slice(0, 56));
  const magnet = /^magnet:\?/i.test(cleanUri) ? cleanUri : (buildMagnetFromHash(h) || cleanUri);
  const item = {
    id: makeQueueId(),
    name, status: "webrtc", pct: 0, dl_speed: 0, peers: 0, seeders: 0,
    info_hash: h, magnet,
    is_webrtc: true, created_at: Date.now(),
  };
  const next = [
    item,
    ...cfg.webrtcQueue.filter((x) => {
      if (!x) return false;
      if (h) return x.info_hash !== h;
      return x.magnet !== magnet;
    }),
  ].slice(0, 40);
  await chrome.storage.local.set({ webrtcQueue: next });
  if (/^[0-9a-f]{40}$/.test(h) && await ensureOffscreen()) {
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
  const active = cfg.webrtcQueue.filter((x) => x && /^[0-9a-f]{40}$/.test(String(x.info_hash || "")) && x.status !== "paused");
  if (!active.length) return;
  if (!(await ensureOffscreen())) return;
  for (const it of active) {
    chrome.runtime.sendMessage({ type: "OFFSCREEN_ANNOUNCE", hash: it.info_hash }).catch(() => {});
  }
}

async function sendToLocal(uriText, port, token) {
  const safePort = normalizePort(port);
  let res = await fetchWithTimeout(`http://127.0.0.1:${safePort}/api/add`, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Kyoko-Token": token },
    body: JSON.stringify({ text: uriText, files: [] }),
  }, 6000);
  if (res.status === 401 || res.status === 403) {
    const re = await autoPair(safePort);
    if (re.ok && re.port === safePort) {
      res = await fetchWithTimeout(`http://127.0.0.1:${safePort}/api/add`, {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-Kyoko-Token": re.token },
        body: JSON.stringify({ text: uriText, files: [] }),
      }, 6000);
    }
  }
  return res.json().catch(() => ({ ok: false, error: `Local Hub returned HTTP ${res.status}` }));
}

async function sendToKyoko(uriText) {
  if (!isValidTorrentInput(uriText)) {
    return { ok: false, error: "Unsupported or invalid link." };
  }
  const cleanUri = uriText.trim();
  try {
    const cfg = await ensurePaired();
    if (cfg.engineMode === "webtorrent" || !cfg.token) {
      return queueWebRtc(cleanUri);
    }
    const data = await sendToLocal(cleanUri, cfg.port, cfg.token);
    if (data && data.ok) {
      const offline = typeof navigator !== "undefined" && navigator.onLine === false;
      notify(
        offline ? "Queued in KYOKO (offline)" : "Queued in KYOKO",
        offline ? "Added to queue — will start automatically when online." : `Added ${data.added || 1} transfer(s) to local Hub.`
      );
      return { ...data, mode: cfg.engineMode };
    }
    notify("KYOKO Error", (data && data.error) || "Could not add link.");
    return data || { ok: false, error: "Could not add link." };
  } catch (_err) {
    return queueWebRtc(cleanUri);
  }
}

async function refreshBadge() {
  const cfg = await ensurePaired();
  if (!cfg.token) {
    const wrCnt = cfg.webrtcQueue.filter((x) => x && x.status === "webrtc").length;
    chrome.action.setBadgeText({ text: wrCnt > 0 ? String(wrCnt) : "" });
    chrome.action.setBadgeBackgroundColor({ color: "#c6613f" });
    return;
  }
  try {
    const res = await fetchWithTimeout(`http://127.0.0.1:${normalizePort(cfg.port)}/api/poll`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Kyoko-Token": cfg.token },
      body: "{}",
    }, 5000);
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
    const wrCnt = cfg.webrtcQueue.filter((x) => x && x.status === "webrtc").length;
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
  if (info.menuItemId === "kyoko-download-link" && info.linkUrl && isValidTorrentInput(info.linkUrl)) {
    sendToKyoko(info.linkUrl).then(refreshBadge);
  }
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!_sender || _sender.id !== chrome.runtime.id) return;
  if (!msg || typeof msg.type !== "string") return;

  if (msg.type === "ADD_TORRENT") {
    if (!isValidTorrentInput(msg.url)) {
      sendResponse({ ok: false, error: "Invalid magnet or torrent URL." });
      return true;
    }
    sendToKyoko(msg.url).then((res) => { refreshBadge(); sendResponse(res); });
    return true;
  }
  if (msg.type === "REANNOUNCE_WEBRTC") {
    reannounceWebRtcQueue().then(() => sendResponse({ ok: true }));
    return true;
  }
  if (msg.type === "REFRESH_BADGE") {
    if (_sender.tab) {
      sendResponse({ ok: false, error: "Forbidden sender." });
      return true;
    }
    refreshBadge().then(() => sendResponse({ ok: true }));
    return true;
  }
  if (msg.type === "AUTO_PAIR") {
    if (_sender.tab) {
      sendResponse({ ok: false, error: "Forbidden sender." });
      return true;
    }
    autoPair(msg.port).then((res) => { if (res.ok) refreshBadge(); sendResponse(res); });
    return true;
  }
  if (msg.type === "OPEN_HUB") {
    if (_sender.tab) {
      sendResponse({ ok: false, error: "Forbidden sender." });
      return true;
    }
    getConfig().then((cfg) => {
      chrome.tabs.create({ url: `http://127.0.0.1:${normalizePort(cfg.port)}/workstation` });
      sendResponse({ ok: true });
    });
    return true;
  }
  if (msg.type === "PAIR_TOKEN") {
    const rawToken = typeof msg.token === "string" ? msg.token.trim() : "";
    if (!rawToken || rawToken.length > MAX_TOKEN_LEN) {
      sendResponse({ ok: false, error: "Invalid pairing token." });
      return true;
    }
    if (!isValidPort(msg.port)) {
      sendResponse({ ok: false, error: "Invalid local port." });
      return true;
    }
    const targetPort = Number(msg.port);
    let senderOk = false;
    if (!_sender.tab) {
      senderOk = true;
    } else if (_sender.frameId === 0) {
      const senderUrl = _sender.url || (_sender.tab && _sender.tab.url) || "";
      const originOk = !_sender.origin || isLoopbackHttpOrigin(_sender.origin, targetPort);
      senderOk = Boolean(senderUrl) && originOk && isLoopbackHttpOrigin(senderUrl, targetPort);
    }
    if (!senderOk) {
      sendResponse({ ok: false, error: "Forbidden sender origin for PAIR_TOKEN." });
      return true;
    }
    const patch = { port: targetPort, token: rawToken };
    if (Array.isArray(msg.customSearchUrls)) {
      patch.customSearchUrls = sanitizeCustomSearchUrls(msg.customSearchUrls);
    }
    chrome.storage.local.set(patch).then(() => {
      refreshBadge();
      sendResponse({ ok: true, port: targetPort });
    });
    return true;
  }
  if (msg.type === "WEBRTC_PEER_UPDATE") {
    const offscreenUrl = chrome.runtime.getURL("offscreen/offscreen.html");
    if (_sender.tab || String(_sender.url || "") !== offscreenUrl) return;
    const cleanHash = String(msg.hash || "").trim().toLowerCase();
    if (!/^(?:[0-9a-f]{40}|[0-9a-f]{64})$/.test(cleanHash)) return;
    const clampCount = (v) => {
      const n = Number(v);
      return Number.isFinite(n) ? Math.max(0, Math.min(1000000, Math.floor(n))) : 0;
    };
    const seeders = clampCount(msg.seeders);
    const peers = clampCount(msg.peers);
    getConfig().then(async (cfg) => {
      const next = cfg.webrtcQueue.map((it) =>
        it && it.info_hash === cleanHash
          ? { ...it, seeders: Math.max(it.seeders || 0, seeders), peers: Math.max(it.peers || 0, peers) }
          : it
      );
      await chrome.storage.local.set({ webrtcQueue: next });
    });
  }
});
