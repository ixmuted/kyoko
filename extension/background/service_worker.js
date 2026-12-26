const DEFAULT_PORT = 6888;
const PROBE_PORTS = [6888, 8080, 8000, 8090];
const MAX_URI_LEN = 16384;
const MAX_TOKEN_LEN = 512;
const MAX_CUSTOM_URLS = 20;
const MAX_CUSTOM_URL_LEN = 2048;
const POP_DB_NAME = "kyoko_ext_crypto";
const POP_STORE_NAME = "keys";
const POP_KEY_ID = "session_pop_hmac";
const ALLOWED_POP_PATHS = new Set(["/api/add", "/api/poll", "/api/action", "/api/settings"]);

function randomHex(byteLen = 32) {
  const bytes = new Uint8Array(byteLen);
  crypto.getRandomValues(bytes);
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
}

function bytesToB64(bytes) {
  let bin = "";
  const arr = bytes instanceof Uint8Array ? bytes : new Uint8Array(bytes);
  for (let i = 0; i < arr.length; i += 1) bin += String.fromCharCode(arr[i]);
  return btoa(bin);
}

function b64ToBytes(b64) {
  const bin = atob(String(b64 || ""));
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i += 1) out[i] = bin.charCodeAt(i);
  return out;
}

async function sha256Bytes(text) {
  const enc = new TextEncoder().encode(String(text || ""));
  return new Uint8Array(await crypto.subtle.digest("SHA-256", enc));
}

async function sha256Hex(text) {
  const digest = await sha256Bytes(text);
  return Array.from(digest, (b) => b.toString(16).padStart(2, "0")).join("");
}

function openPopDb() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open(POP_DB_NAME, 1);
    req.onupgradeneeded = () => {
      if (!req.result.objectStoreNames.contains(POP_STORE_NAME)) {
        req.result.createObjectStore(POP_STORE_NAME);
      }
    };
    req.onsuccess = () => resolve(req.result);
    req.onerror = () => reject(req.error);
  });
}

let _cachedPopKey = null;

async function savePopKey(cryptoKey) {
  _cachedPopKey = cryptoKey;
  try {
    const db = await openPopDb();
    await new Promise((resolve, reject) => {
      const tx = db.transaction(POP_STORE_NAME, "readwrite");
      tx.objectStore(POP_STORE_NAME).put(cryptoKey, POP_KEY_ID);
      tx.oncomplete = () => { db.close(); resolve(); };
      tx.onerror = () => { db.close(); reject(tx.error); };
    });
  } catch (_e) {
  }
}

async function loadPopKey() {
  if (_cachedPopKey) return _cachedPopKey;
  try {
    const db = await openPopDb();
    const key = await new Promise((resolve, reject) => {
      const tx = db.transaction(POP_STORE_NAME, "readonly");
      const req = tx.objectStore(POP_STORE_NAME).get(POP_KEY_ID);
      req.onsuccess = () => { db.close(); resolve(req.result || null); };
      req.onerror = () => { db.close(); reject(req.error); };
    });
    _cachedPopKey = key || null;
    return _cachedPopKey;
  } catch (_e) {
    return null;
  }
}

async function clearPopKey() {
  _cachedPopKey = null;
  try {
    const db = await openPopDb();
    await new Promise((resolve) => {
      const tx = db.transaction(POP_STORE_NAME, "readwrite");
      tx.objectStore(POP_STORE_NAME).delete(POP_KEY_ID);
      tx.oncomplete = () => { db.close(); resolve(); };
      tx.onerror = () => { db.close(); resolve(); };
    });
  } catch (_e) {
  }
}

async function buildSignedHeaders(method, path, bodyStr, token) {
  const headers = { "Content-Type": "application/json", "X-Kyoko-Token": token };
  const popKey = await loadPopKey();
  if (popKey && token && token.startsWith("kye_")) {
    const ts = String(Math.floor(Date.now() / 1000));
    const nonce = randomHex(16);
    const bodyHash = await sha256Hex(bodyStr || "");
    const canonical = `${String(method).toUpperCase()}\n${path}\n${ts}\n${nonce}\n${bodyHash}`;
    const sigBuf = await crypto.subtle.sign("HMAC", popKey, new TextEncoder().encode(canonical));
    const sigHex = Array.from(new Uint8Array(sigBuf), (b) => b.toString(16).padStart(2, "0")).join("");
    headers["X-Kyoko-Ts"] = ts;
    headers["X-Kyoko-Nonce"] = nonce;
    headers["X-Kyoko-Sig"] = sigHex;
  }
  return headers;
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
  if (m === "local") return "normal";
  return (m === "auto" || m === "normal" || m === "webtorrent") ? m : "auto";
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
  const enc = new TextEncoder();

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
          typeof ch.challenge_mac !== "string" ||
          typeof ch.server_pub !== "string"
        ) {
          continue;
        }
        const chPort = isValidPort(Number(ch.port)) ? Number(ch.port) : port;
        if (chPort !== port) continue;

        // Ephemeral ECDH P-256 keypair inside Web Crypto
        const clientKp = await crypto.subtle.generateKey({ name: "ECDH", namedCurve: "P-256" }, false, ["deriveBits"]);
        const clientPubRaw = new Uint8Array(await crypto.subtle.exportKey("raw", clientKp.publicKey));
        const clientPubB64 = bytesToB64(clientPubRaw);
        const clientNonce = randomHex(32);
        const proof = await sha256Hex(`${ch.challenge_mac}:${clientNonce}:${extOrigin}:${port}:${clientPubB64}`);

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
            client_pub: clientPubB64,
            proof,
          }),
        }, 3000);
        if (!verRes.ok) continue;
        const env = await verRes.json();
        if (!env || !env.ok || typeof env.iv !== "string" || typeof env.ciphertext !== "string") continue;
        const reportedPort = Number(env.port);
        const finalPort = isValidPort(reportedPort) ? reportedPort : port;
        if (finalPort !== port) continue;

        // Derive AES-256-GCM wrapping key via ECDH + HKDF-SHA256 and decrypt bundle
        const serverPubRaw = b64ToBytes(ch.server_pub);
        const serverPubKey = await crypto.subtle.importKey(
          "raw",
          serverPubRaw,
          { name: "ECDH", namedCurve: "P-256" },
          false,
          []
        );
        const sharedBits = await crypto.subtle.deriveBits(
          { name: "ECDH", public: serverPubKey },
          clientKp.privateKey,
          256
        );
        const hkdfBase = await crypto.subtle.importKey("raw", sharedBits, "HKDF", false, ["deriveKey"]);
        const salt = await sha256Bytes(`${ch.nonce}:${clientNonce}`);
        const info = enc.encode(`KYOKO-EXT-HANDSHAKE-V2|${extOrigin}|${port}`);
        const aesKey = await crypto.subtle.deriveKey(
          { name: "HKDF", hash: "SHA-256", salt, info },
          hkdfBase,
          { name: "AES-GCM", length: 256 },
          false,
          ["decrypt"]
        );
        const aad = enc.encode(`KYOKO-EXT-V2|${extOrigin}|${port}|${ch.nonce}|${clientNonce}`);
        const ptBuf = await crypto.subtle.decrypt(
          { name: "AES-GCM", iv: b64ToBytes(env.iv), additionalData: aad },
          aesKey,
          b64ToBytes(env.ciphertext)
        );
        const bundle = JSON.parse(new TextDecoder().decode(ptBuf));
        const rawTok = (bundle && typeof bundle.token === "string") ? bundle.token.trim() : "";
        const rawPopB64 = (bundle && typeof bundle.pop_key === "string") ? bundle.pop_key.trim() : "";
        if (!rawTok.startsWith("kye_") || rawTok.length > MAX_TOKEN_LEN || !rawPopB64) continue;

        // Import PoP HMAC key as NON-EXTRACTABLE CryptoKey in IndexedDB
        const popKey = await crypto.subtle.importKey(
          "raw",
          b64ToBytes(rawPopB64),
          { name: "HMAC", hash: "SHA-256" },
          false,
          ["sign"]
        );
        await savePopKey(popKey);

        const stored = await chrome.storage.local.get(["engineMode"]);
        const engineMode = normalizeEngineMode(stored.engineMode);
        await chrome.storage.local.set({ port: finalPort, token: rawTok, engineMode });
        return { ok: true, port: finalPort, token: rawTok, engineMode };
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
  const MAX_WEBRTC_QUEUE = 100;
  const MAX_URI_LEN = 16384;
  if (typeof uriText === "string" && uriText.length > MAX_URI_LEN) {
    return { ok: false, error: "Magnet or URI exceeds safety length limit." };
  }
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
  ].slice(0, MAX_WEBRTC_QUEUE);
  await chrome.storage.local.set({ webrtcQueue: next });
  if (/^[0-9a-f]{40}$/.test(h) && await ensureOffscreen()) {
    chrome.runtime.sendMessage({ type: "OFFSCREEN_ANNOUNCE", hash: h, magnet }).catch(() => {});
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
  const active = cfg.webrtcQueue.filter((x) => x && /^[0-9a-f]{40}$/.test(String(x.info_hash || "")) && x.status !== "paused" && x.status !== "complete");
  if (!active.length) return;
  if (!(await ensureOffscreen())) return;
  for (const it of active) {
    chrome.runtime.sendMessage({ type: "OFFSCREEN_ANNOUNCE", hash: it.info_hash, magnet: it.magnet }).catch(() => {});
  }
}

async function signedLocalPost(path, payload, port, token, timeoutMs = 6000) {
  const safePort = normalizePort(port);
  const bodyStr = JSON.stringify(payload || {});
  const headers = await buildSignedHeaders("POST", path, bodyStr, token);
  let res = await fetchWithTimeout(`http://127.0.0.1:${safePort}${path}`, {
    method: "POST",
    headers,
    body: bodyStr,
  }, timeoutMs);
  if (res.status === 401 || res.status === 403) {
    const re = await autoPair(safePort);
    if (re.ok && re.port === safePort) {
      const retryHeaders = await buildSignedHeaders("POST", path, bodyStr, re.token);
      res = await fetchWithTimeout(`http://127.0.0.1:${safePort}${path}`, {
        method: "POST",
        headers: retryHeaders,
        body: bodyStr,
      }, timeoutMs);
    }
  }
  return res;
}

async function sendToLocal(uriText, port, token) {
  const res = await signedLocalPost("/api/add", { text: uriText, files: [] }, port, token, 6000);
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
    const bodyStr = "{}";
    const headers = await buildSignedHeaders("POST", "/api/poll", bodyStr, cfg.token);
    const res = await fetchWithTimeout(`http://127.0.0.1:${normalizePort(cfg.port)}/api/poll`, {
      method: "POST",
      headers,
      body: bodyStr,
    }, 5000);
    if (res.status === 401 || res.status === 403) { await autoPair(cfg.port); return; }
    if (!res.ok) return;
    const st = await res.json();
    if (st.settings) {
      const patch = {};
      if (st.settings.theme) patch.theme = String(st.settings.theme).toLowerCase();
      if (st.settings.torrent_engine_mode) {
        const em = String(st.settings.torrent_engine_mode).toLowerCase();
        patch.engineMode = (em === "normal" || em === "webtorrent") ? em : "auto";
      }
      if (Object.keys(patch).length) await chrome.storage.local.set(patch);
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


const EXT_COMMITS_API = "https://api.github.com/repos/ixmuted/kyoko/commits?path=extension&per_page=1";
const EXT_RELEASES_URL = "https://github.com/ixmuted/kyoko/releases";
const EXT_UPDATE_TTL_MS = 6 * 60 * 60 * 1000;

async function checkExtensionUpdate(force = false) {
  const version = (chrome.runtime.getManifest && chrome.runtime.getManifest().version) || "1.2.0";
  const st = await chrome.storage.local.get(["extInstalledCommit", "extUpdateCache"]);
  const cached = st.extUpdateCache || null;
  if (!force && cached && cached.ts && (Date.now() - cached.ts) < EXT_UPDATE_TTL_MS) {
    return { ok: true, ...cached, current_version: version };
  }
  try {
    const resp = await fetch(EXT_COMMITS_API, {
      headers: { Accept: "application/vnd.github+json" },
      cache: "no-store",
    });
    if (!resp.ok) return { ok: false, error: "Could not reach GitHub right now.", current_version: version };
    const list = await resp.json();
    const head = Array.isArray(list) && list[0] ? list[0] : null;
    const latestSha = String((head && head.sha) || "").trim().toLowerCase();
    const message = String((head && head.commit && head.commit.message) || "").split("\n")[0].trim();
    const htmlUrl = String((head && head.html_url) || EXT_RELEASES_URL);
    let installedSha = String(st.extInstalledCommit || "").trim().toLowerCase();
    if (!installedSha && latestSha) {
      installedSha = latestSha;
      await chrome.storage.local.set({ extInstalledCommit: installedSha });
    }
    const hasUpdate = Boolean(latestSha && installedSha && latestSha !== installedSha);
    const result = {
      ts: Date.now(),
      current_version: version,
      installed_commit: installedSha.slice(0, 7),
      latest_commit: latestSha.slice(0, 7),
      latest_commit_full: latestSha,
      has_update: hasUpdate,
      notes: message,
      html_url: htmlUrl,
      releases_url: EXT_RELEASES_URL,
    };
    await chrome.storage.local.set({ extUpdateCache: result });
    return { ok: true, ...result };
  } catch (e) {
    return { ok: false, error: "Offline — cannot check extension updates right now.", current_version: version };
  }
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!_sender || _sender.id !== chrome.runtime.id) return;
  if (!msg || typeof msg.type !== "string") return;

  if (msg.type === "CHECK_EXT_UPDATE") {
    checkExtensionUpdate(Boolean(msg.force)).then(sendResponse);
    return true;
  }

  if (msg.type === "APPLY_EXT_UPDATE") {
    (async () => {
      const latestFull = String(msg.latest_commit_full || "").trim().toLowerCase();
      try {
        const res = await hubRequest("/api/action", { action: "apply_update" });
        if (res && res.ok) {
          if (latestFull) await chrome.storage.local.set({ extInstalledCommit: latestFull, extUpdateCache: null });
          sendResponse({ ok: true, reloaded: true, msg: res.msg || "Extension updated — reloading…" });
          setTimeout(() => { try { chrome.runtime.reload(); } catch {} }, 1200);
          return;
        }
        sendResponse({ ok: false, manual: true, open_url: EXT_RELEASES_URL, error: (res && res.error) || "Connect local Kyoko daemon or download updated extension from GitHub." });
      } catch {
        sendResponse({ ok: false, manual: true, open_url: EXT_RELEASES_URL, error: "Local daemon offline — download updated extension from GitHub." });
      }
    })();
    return true;
  }

  if (msg.type === "HUB_REQUEST") {
    if (_sender.tab || !ALLOWED_POP_PATHS.has(msg.path)) {
      sendResponse({ ok: false, error: "Forbidden request." });
      return true;
    }
    (async () => {
      try {
        const cfg = await ensurePaired();
        if (!cfg.token) {
          sendResponse({ ok: false, error: "Local Hub not paired." });
          return;
        }
        const timeoutMs = Math.max(2000, Math.min(20000, Number(msg.timeoutMs) || 6000));
        let res = await signedLocalPost(msg.path, msg.payload || {}, cfg.port, cfg.token, timeoutMs);
        if (res.status === 401 || res.status === 403) {
          const repaired = await autoPair(cfg.port);
          if (repaired && repaired.ok && repaired.token) {
            res = await signedLocalPost(msg.path, msg.payload || {}, repaired.port || cfg.port, repaired.token, timeoutMs);
          }
        }
        const data = await res.json().catch(() => ({}));
        if (!res.ok || data.ok === false) {
          sendResponse({ ok: false, status: res.status, error: data.error || `Hub error (${res.status})` });
          return;
        }
        sendResponse({ ok: true, data });
      } catch (e) {
        sendResponse({ ok: false, error: String((e && e.message) || "Hub unreachable") });
      }
    })();
    return true;
  }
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
    (async () => {
      const cur = await getConfig();
      const hasPop = Boolean(await loadPopKey());
      if (cur.token && cur.token.startsWith("kye_") && hasPop && cur.port === targetPort && rawToken.startsWith("kye_")) {
        if (patch.customSearchUrls) await chrome.storage.local.set({ customSearchUrls: patch.customSearchUrls });
        sendResponse({ ok: true, port: targetPort, keptPop: true });
        return;
      }
      await clearPopKey();
      await chrome.storage.local.set(patch);
      refreshBadge();
      sendResponse({ ok: true, port: targetPort });
    })();
    return true;
  }
  if (msg.type === "STOP_WEBRTC") {
    if (_sender.tab) {
      sendResponse({ ok: false, error: "Forbidden sender." });
      return true;
    }
    const cleanHash = String(msg.hash || "").trim().toLowerCase();
    chrome.runtime.sendMessage({ type: "OFFSCREEN_STOP", hash: cleanHash }).catch(() => {});
    sendResponse({ ok: true });
    return true;
  }
  if (msg.type === "WEBRTC_PEER_UPDATE") {
    const offscreenUrl = chrome.runtime.getURL("offscreen/offscreen.html");
    if (_sender.tab || String(_sender.url || "") !== offscreenUrl) return;
    const cleanHash = String(msg.hash || "").trim().toLowerCase();
    if (!/^(?:[0-9a-f]{40}|[0-9a-f]{64})$/.test(cleanHash)) return;
    const clampNum = (v, max = 1e15) => {
      const n = Number(v);
      return Number.isFinite(n) ? Math.max(0, Math.min(max, n)) : 0;
    };
    const seeders = Math.floor(clampNum(msg.seeders, 1000000));
    const peers = Math.floor(clampNum(msg.peers, 1000000));
    getConfig().then(async (cfg) => {
      const next = cfg.webrtcQueue.map((it) => {
        if (!it || it.info_hash !== cleanHash) return it;
        const patch = {
          ...it,
          seeders: Math.max(it.seeders || 0, seeders),
          peers: msg.dl_speed != null ? peers : Math.max(it.peers || 0, peers),
        };
        if (typeof msg.name === "string" && msg.name.trim()) patch.name = msg.name.trim().slice(0, 220);
        if (typeof msg.status === "string" && ["webrtc", "complete", "paused", "error"].includes(msg.status)) patch.status = msg.status;
        if (msg.pct != null) patch.pct = Math.max(0, Math.min(100, Number(msg.pct) || 0));
        if (msg.done_bytes != null) patch.done_bytes = Math.floor(clampNum(msg.done_bytes));
        if (msg.total_bytes != null) patch.total_bytes = Math.floor(clampNum(msg.total_bytes));
        if (msg.dl_speed != null) patch.dl_speed = Math.floor(clampNum(msg.dl_speed));
        if (msg.ul_speed != null) patch.ul_speed = Math.floor(clampNum(msg.ul_speed));
        if (typeof msg.note === "string") patch.note = msg.note.slice(0, 140);
        if (Array.isArray(msg.files)) patch.files = msg.files.slice(0, 40);
        return patch;
      });
      await chrome.storage.local.set({ webrtcQueue: next });
      refreshBadge();
    });
  }
});
