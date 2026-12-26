"use strict";

const $ = (id) => document.getElementById(id);
const Icons = window.KyokoIcons;
const mk = (tag, cls, text) => {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text != null) el.textContent = text;
  return el;
};

const MAX_TORRENT_FILE_BYTES = 10 * 1024 * 1024;
const MAX_PAIR_BACKOFF_MS = 30000;

function isValidPort(val) {
  const n = Number(val);
  return Number.isInteger(n) && n >= 1024 && n <= 65535;
}

function normalizePort(val) {
  return isValidPort(val) ? Number(val) : 6888;
}

function parseRpcEndpoint(raw) {
  const s = String(raw || "").trim();
  if (!s) return { ok: false, error: "Enter a local port (e.g. 6888) or RPC URL (e.g. http://127.0.0.1:6888)" };
  if (/^\d+$/.test(s)) {
    const p = Number(s);
    if (!isValidPort(p)) return { ok: false, error: "Port must be between 1024 and 65535" };
    return { ok: true, port: p, baseUrl: `http://127.0.0.1:${p}` };
  }
  const withProto = /^https?:\/\//i.test(s) ? s : `http://${s}`;
  try {
    const u = new URL(withProto);
    if (u.protocol !== "http:" && u.protocol !== "https:") {
      return { ok: false, error: "RPC URL must use http:// or https://" };
    }
    const host = (u.hostname || "").toLowerCase();
    if (host !== "127.0.0.1" && host !== "localhost") {
      return { ok: false, error: "Only local loopback RPC endpoints (127.0.0.1 or localhost) are allowed" };
    }
    const p = u.port ? Number(u.port) : 6888;
    if (!isValidPort(p)) return { ok: false, error: "Port must be between 1024 and 65535" };
    return { ok: true, port: p, baseUrl: `${u.protocol}//${host}:${p}` };
  } catch (_e) {
    return { ok: false, error: "Invalid RPC endpoint — use 6888 or http://127.0.0.1:6888" };
  }
}

function formatRpcDisplay(port, rpcBaseUrl) {
  const p = normalizePort(port);
  const base = String(rpcBaseUrl || "").trim().replace(/\/+$/, "");
  if (!base || base === `http://127.0.0.1:${p}`) return String(p);
  return base;
}

function isValidInfoHash(h) {
  const s = String(h || "").trim();
  return /^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64}|[A-Za-z2-7]{32})$/.test(s);
}

function buildMagnetFromHash(h, dn) {
  const clean = String(h || "").trim().toLowerCase();
  if (!isValidInfoHash(clean)) return "";
  const xt = /^[0-9a-f]{64}$/.test(clean) ? `urn:btmh:1220${clean}` : `urn:btih:${clean}`;
  return dn ? `magnet:?xt=${xt}&dn=${encodeURIComponent(dn)}` : `magnet:?xt=${xt}`;
}

function isSafeTorrentUrl(raw) {
  const s = String(raw || "").trim();
  if (!s || s.length > 16384) return false;
  if (/^magnet:\?/i.test(s)) return true;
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

function itemDedupeKey(item) {
  if (!item) return "";
  const h = String(item.info_hash || "").trim().toLowerCase();
  if (isValidInfoHash(h)) return h;
  return String(item.magnet || "").trim();
}

const state = {
  port: 6888, rpcBaseUrl: "http://127.0.0.1:6888", token: "", manualToken: false, engineMode: "auto", theme: "system",
  autoIntercept: false, online: false, localItems: [], webrtcQueue: [],
  pollTimer: null, pollInFlight: false, confirmRmId: null, confirmRmTimer: null,
  addedMagnets: new Set(), searchTimer: null,
  pairingInFlight: false, pairFailCount: 0, pairBackoffUntil: 0,
  searchSeq: 0, pendingOfflineSearch: false,
  searchQuery: "", searchPage: 1, searchItems: [], searchHasMore: false, searchUsingHub: false,
  activeTab: "queue", lastMainTab: "queue",
};

let toastTimer = null;
function kyokoErrorCode(msg, explicit) {
  if (explicit && /^KY-\d{4}$/.test(String(explicit))) return String(explicit);
  var s = String(msg || '').toLowerCase();
  // 5xxx Updater & Integrity
  if (/untrusted update url/.test(s)) return 'KY-5001';
  if (/missing sha-?256/.test(s)) return 'KY-5002';
  if (/checksum.*fail|sha-?256.*fail/.test(s)) return 'KY-5003';
  if (/overlay/.test(s)) return 'KY-5004';
  if (/in-app updates are disabled|colab/.test(s)) return 'KY-5005';
  if (/battery/.test(s)) return 'KY-5006';
  // 1xxx SSRF, Proxy & Network
  if (/own port/.test(s)) return 'KY-1012';
  if (/cross-host redirect/.test(s)) return 'KY-1014';
  if (/too many redirects|redirect missing|invalid redirect/.test(s)) return 'KY-1015';
  if (/only http:\/\/ and https:\/\//.test(s)) return 'KY-1016';
  if (/metadata|internal hostname/.test(s)) return 'KY-1013';
  if (/localhost hostname|loopback/.test(s)) return 'KY-1011';
  if (/ssrf|non-public|\.local hostname/.test(s)) return 'KY-1010';
  if (/kill.?switch/.test(s)) return 'KY-1020';
  if (/socks|pysocks|tor /.test(s)) return 'KY-1022';
  if (/proxy/.test(s)) return 'KY-1021';
  if (/returned http \d{3}/.test(s)) return 'KY-1030';
  if (/daemon/.test(s)) return 'KY-1004';
  if (/no internet|offline/.test(s)) return 'KY-1001';
  if (/timed? out|timeout/.test(s)) return 'KY-1002';
  if (/resolve|dns|unreachable|failed to fetch|network/.test(s)) return 'KY-1003';
  // 2xxx Auth & Limits
  if (/too many failed|locked out|wait \d+s/.test(s)) return 'KY-2002';
  if (/origin|csrf|host header/.test(s)) return 'KY-2003';
  if (/handshake|pairing|pair/.test(s)) return 'KY-2004';
  if (/extension token|master token|scope/.test(s)) return 'KY-2005';
  if (/unauthor|invalid.*token|401|403|forbidden/.test(s)) return 'KY-2001';
  if (/daily search/.test(s)) return 'KY-2011';
  if (/search rate limit/.test(s)) return 'KY-2010';
  if (/active queue limit/.test(s)) return 'KY-2013';
  if (/too many (files|items) in one batch/.test(s)) return 'KY-2014';
  if (/too large|exceeds|safety limit|64 mb|2 gb|length limit/.test(s)) return 'KY-2015';
  if (/rate limit|too many requests|429/.test(s)) return 'KY-2012';
  // 3xxx Security Shield, Storage & Validation
  if (/decryption failed|passphrase|vault/.test(s)) return 'KY-3024';
  if (/zip.?bomb|symlink|traversal/.test(s)) return 'KY-3023';
  if (/blocked opening.*unsafe executable/.test(s)) return 'KY-3022';
  if (/strict protection blocked/.test(s)) return 'KY-3021';
  if (/malware|disguised|lure|security shield|suspicious executable/.test(s)) return 'KY-3020';
  if (/outside allowed|must be inside/.test(s)) return 'KY-3014';
  if (/max.*storage limit|storage limit/.test(s)) return 'KY-3011';
  if (/daily data/.test(s)) return 'KY-3012';
  if (/not enough storage|low storage|disk|space/.test(s)) return 'KY-3010';
  if (/not found|moved or deleted|no existing files/.test(s)) return 'KY-3013';
  if (/rename|permission|read-only|cannot write/.test(s)) return 'KY-3015';
  if (/provide at least|enter a url|empty url|select a local/.test(s)) return 'KY-3001';
  if (/magnet|infohash/.test(s)) return 'KY-3002';
  if (/invalid.*torrent|corrupt/.test(s)) return 'KY-3003';
  if (/invalid (value|theme|url)|24-hour time/.test(s)) return 'KY-3004';
  // 4xxx Engine, Search, WebRTC & ZIP
  if (/too many (items|paths) selected for zip/.test(s)) return 'KY-4007';
  if (/zip/.test(s)) return 'KY-4006';
  if (/webrtc|webtorrent/.test(s)) return 'KY-4008';
  if (/custom search|rss/.test(s)) return 'KY-4009';
  if (/no app can open/.test(s)) return 'KY-4010';
  if (/initializing|not ready/.test(s)) return 'KY-4001';
  if (/handle not found|job not found/.test(s)) return 'KY-4002';
  if (/pause|resume|recheck|force start/.test(s)) return 'KY-4003';
  if (/torrent creation|publish/.test(s)) return 'KY-4004';
  if (/tracker|reannounce/.test(s)) return 'KY-4005';
  return 'KY-9000';
}

function showToast(msg, kind) {
  const el = $("toast"), ico = $("toastIco"), codeEl = $("toastCode"), closeBtn = $("toastClose");
  el.classList.remove("is-ok", "is-err");
  el.setAttribute("role", kind === "err" ? "alert" : "status");
  if (kind === "ok") { el.classList.add("is-ok"); Icons.mountIcon(ico, "check-circle", 14); }
  else if (kind === "err") { el.classList.add("is-err"); Icons.mountIcon(ico, "alert-circle", 14); }
  else ico.textContent = "";
  if (codeEl) {
    if (kind === "err") { codeEl.textContent = kyokoErrorCode(msg); codeEl.hidden = false; }
    else { codeEl.textContent = ""; codeEl.hidden = true; }
  }
  if (closeBtn) {
    closeBtn.hidden = kind !== "err";
    closeBtn.onclick = () => { clearTimeout(toastTimer); el.classList.remove("is-show"); };
  }
  $("toastMsg").textContent = msg;
  el.classList.add("is-show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("is-show"), kind === "err" ? 6500 : 2400);
}

function friendlyError(err, fallback) {
  const raw = String((err && err.message) || err || "").trim();
  if (navigator.onLine === false) return "No internet connection — will resume automatically when online.";
  if (!raw) return fallback || "Something went wrong.";
  if (/failed to fetch|networkerror|load failed|err_internet|err_name_not_resolved/i.test(raw)) {
    return "Network unavailable — please check your connection.";
  }
  if (/timeout|aborted/i.test(raw)) return "Request timed out — please try again.";
  return raw;
}

function fmtSpeed(bps) {
  const n = Number(bps) || 0;
  if (n < 1024) return `${Math.round(n)} B/s`;
  return n < 1048576 ? `${(n / 1024).toFixed(1)} KB/s` : `${(n / 1048576).toFixed(2)} MB/s`;
}

function fmtSize(sz) {
  if (typeof sz === "string") {
    const trimmed = sz.trim();
    if (trimmed && !/^\d+(?:\.\d+)?$/.test(trimmed)) return trimmed;
  }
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

async function hubRequest(path, payload, timeoutMs = 5500) {
  if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage && (!state.token || state.token.startsWith("kye_"))) {
    const resp = await chrome.runtime.sendMessage({ type: "HUB_REQUEST", path, payload: payload || {}, timeoutMs });
    if (resp && resp.ok) return resp.data || {};
    const err = new Error((resp && resp.error) || "Hub unreachable");
    if (resp && resp.status) err.status = resp.status;
    throw err;
  }
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  const base = String(state.rpcBaseUrl || `http://127.0.0.1:${normalizePort(state.port)}`).replace(/\/+$/, "");
  try {
    const res = await fetch(`${base}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(state.token ? { "X-Kyoko-Token": state.token } : {}) },
      body: JSON.stringify(payload || {}),
      signal: ctrl.signal,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) {
      const err = new Error(data.error || `Hub error (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return data;
  } finally {
    clearTimeout(timer);
  }
}

const HubAPI = {
  poll: () => hubRequest("/api/poll", {}),
  add: (payload) => hubRequest("/api/add", payload, 15000),
  controlJob: (jobId, action) => hubRequest("/api/action", { action, job_id: jobId }),
  search: (query, page = 1, opts = {}) => {
    const q = String(query || "").trim();
    if (/^https?:\/\//i.test(q)) {
      return hubRequest("/api/action", { action: "search_custom_url", url: q }, 12000);
    }
    const sMode = ["auto", "min", "max"].includes(opts.seeders_mode) ? opts.seeders_mode : "auto";
    const sVal = Math.max(0, Number(opts.seeders_val) || 0);
    return hubRequest("/api/action", {
      action: "search",
      query: q,
      source: opts.source || "all",
      sort_by: opts.sort_by || "default",
      page,
      page_size: 12,
      seeders_mode: sMode,
      min_seeders: sMode === "min" ? sVal : 0,
      max_seeders: sMode === "max" ? sVal : 0,
    }, 12000);
  },
  updateSettings: (patch) => hubRequest("/api/settings", patch),
};

async function fetchTextWithTimeout(url, opts = {}, ms = 5500) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), ms);
  try {
    const res = await fetch(url, { ...opts, signal: ctrl.signal, cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.text();
  } finally {
    clearTimeout(t);
  }
}

async function fetchJsonWithTimeout(url, ms = 5500, opts = {}) {
  const raw = (await fetchTextWithTimeout(url, opts, ms)).trimStart();
  if (!raw.startsWith("[") && !raw.startsWith("{")) throw new Error("Non-JSON response");
  return JSON.parse(raw);
}

function tokensMatch(text, query) {
  const toks = String(query || "").toLowerCase().split(/[\s._\-/]+/).filter(Boolean);
  if (!toks.length) return true;
  const hay = String(text || "").toLowerCase();
  return toks.every((t) => hay.includes(t));
}

function parseRssItems(xmlText) {
  try {
    const doc = new DOMParser().parseFromString(xmlText, "text/xml");
    if (doc.querySelector("parsererror")) return [];
    return [...doc.querySelectorAll("item")];
  } catch (_e) {
    return [];
  }
}

function xmlChildText(node, localName) {
  for (const el of node.children) {
    if (el.localName === localName || el.tagName === localName) return String(el.textContent || "").trim();
  }
  return "";
}

async function standaloneSearch(query, opts = {}) {
  const q = String(query || "").trim();
  const enc = encodeURIComponent(q);
  const srcFilter = String(opts.source || "all").toLowerCase();
  const sortBy = String(opts.sort_by || "default").toLowerCase();
  const sMode = ["auto", "min", "max"].includes(opts.seeders_mode) ? opts.seeders_mode : "auto";
  const sVal = Math.max(0, Number(opts.seeders_val) || 0);

  const bySource = {
    apibay: async () => {
      const data = await fetchJsonWithTimeout(`https://apibay.org/q.php?q=${enc}`);
      if (!Array.isArray(data)) return [];
      return data.slice(0, 60).map((row) => {
        const ih = String(row.info_hash || "").trim();
        const name = String(row.name || "").trim();
        if (!isValidInfoHash(ih) || ih === "0".repeat(40) || !name) return null;
        return { name, magnet: buildMagnetFromHash(ih, name), info_hash: ih.toLowerCase(), size: Number(row.size) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.leechers) || 0, source: "APIBay" };
      }).filter(Boolean);
    },
    knaben: async () => {
      const data = await fetchJsonWithTimeout("https://api.knaben.org/v1", 6000, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, size: 60, from: 0, order_by: "seeders", order_direction: "desc" }),
      });
      return (Array.isArray(data && data.hits) ? data.hits : []).slice(0, 60).map((row) => {
        const name = String(row.title || "").trim();
        const rawIh = String(row.hash || "").trim();
        const ih = isValidInfoHash(rawIh) ? rawIh.toLowerCase() : "";
        const rawMag = String(row.magnetUrl || "").trim();
        const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
        if (!name || !mag) return null;
        return { name, magnet: mag, info_hash: ih, size: Number(row.bytes) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.peers) || 0, source: "Knaben" };
      }).filter(Boolean);
    },
    torrentscsv: async () => {
      const data = await fetchJsonWithTimeout(`https://torrents-csv.com/service/search?q=${enc}&size=60`);
      const rows = Array.isArray(data && data.torrents) ? data.torrents : (Array.isArray(data) ? data : []);
      return rows.slice(0, 60).map((row) => {
        const ih = String(row.infohash || "").trim();
        const name = String(row.name || "").trim();
        if (!isValidInfoHash(ih) || !name) return null;
        return { name, magnet: buildMagnetFromHash(ih, name), info_hash: ih.toLowerCase(), size: Number(row.size_bytes) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.leechers) || 0, source: "Torrents-CSV" };
      }).filter(Boolean);
    },
    bitsearch: async () => {
      const data = await fetchJsonWithTimeout(`https://bitsearch.eu/api/v1/search?q=${enc}&sort=seeders&limit=60`);
      const rows = Array.isArray(data && data.results) ? data.results : (Array.isArray(data) ? data : []);
      return rows.slice(0, 60).map((row) => {
        const name = String(row.title || row.name || "").trim();
        const rawIh = String(row.infohash || row.info_hash || "").trim();
        const ih = isValidInfoHash(rawIh) ? rawIh.toLowerCase() : "";
        const rawMag = String(row.magnet || "").trim();
        const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
        if (!name || !mag) return null;
        return { name, magnet: mag, info_hash: ih, size: Number(row.size) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.leechers) || 0, source: "BitSearch" };
      }).filter(Boolean);
    },
    solidtorrents: async () => {
      const data = await fetchJsonWithTimeout(`https://solidtorrents.to/api/v1/search?q=${enc}&sort=seeders&page=1`);
      return (Array.isArray(data && data.results) ? data.results : []).slice(0, 50).map((row) => {
        const name = String(row.title || "").trim();
        const rawIh = String(row.infohash || "").trim();
        const ih = isValidInfoHash(rawIh) ? rawIh.toLowerCase() : "";
        const rawMag = String(row.magnet || "").trim();
        const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
        const sw = row.swarm || {};
        if (!name || !mag) return null;
        return { name, magnet: mag, info_hash: ih, size: Number(row.size) || 0, seeders: Number(sw.seeders) || 0, leechers: Number(sw.leechers) || 0, source: "SolidTorrents" };
      }).filter(Boolean);
    },
    archive: async () => {
      const data = await fetchJsonWithTimeout(
        `https://archive.org/advancedsearch.php?q=${enc}+AND+format%3A%22Archive+BitTorrent%22&fl[]=identifier&fl[]=title&fl[]=item_size&fl[]=downloads&rows=40&page=1&output=json`
      );
      const docs = (data && data.response && Array.isArray(data.response.docs)) ? data.response.docs : [];
      return docs.map((d) => {
        const ident = String(d.identifier || "").trim();
        const title = String(d.title || ident).trim();
        if (!ident || ident.includes("/") || ident.includes("..")) return null;
        return { name: title, magnet: `https://archive.org/download/${encodeURIComponent(ident)}/${encodeURIComponent(ident)}_archive.torrent`, info_hash: "", size: Number(d.item_size) || 0, seeders: Math.max(1, Math.floor((Number(d.downloads) || 1) / 50)), leechers: 0, source: "Internet Archive" };
      }).filter(Boolean);
    },
    yts: async () => {
      for (const host of ["yts.lt", "yts.am", "yts.bz", "yts.mx"]) {
        try {
          const data = await fetchJsonWithTimeout(`https://${host}/api/v2/list_movies.json?query_term=${enc}&limit=30`, 4500);
          const movies = (data && data.data && Array.isArray(data.data.movies)) ? data.data.movies : [];
          const out = [];
          for (const mv of movies) {
            const title = `${mv.title || ""} (${mv.year || ""})`.trim();
            for (const t of (Array.isArray(mv.torrents) ? mv.torrents : []).slice(0, 4)) {
              const h = String(t.hash || "").trim();
              if (!isValidInfoHash(h)) continue;
              const qlabel = `${title} [${t.quality || ""} ${t.type || ""}]`.trim();
              out.push({ name: qlabel, magnet: buildMagnetFromHash(h, qlabel), info_hash: h.toLowerCase(), size: Number(t.size_bytes) || 0, seeders: Number(t.seeds) || 0, leechers: Number(t.peers) || 0, source: "YTS" });
            }
          }
          if (out.length || (data && data.status === "ok")) return out;
        } catch (_e) {}
      }
      throw new Error("YTS unreachable");
    },
    nyaa: async () => {
      for (const base of ["https://nyaa.si", "https://nyaa.land"]) {
        try {
          const xml = await fetchTextWithTimeout(`${base}/?page=rss&q=${enc}&c=0_0&f=0&p=1`, {}, 5000);
          const out = [];
          for (const it of parseRssItems(xml).slice(0, 60)) {
            const name = xmlChildText(it, "title");
            const ih = xmlChildText(it, "infoHash");
            if (!isValidInfoHash(ih) || !name) continue;
            out.push({ name, magnet: buildMagnetFromHash(ih, name), info_hash: ih.toLowerCase(), size: 0, seeders: Number(xmlChildText(it, "seeders")) || 0, leechers: Number(xmlChildText(it, "leechers")) || 0, source: "Nyaa" });
          }
          if (out.length) return out;
        } catch (_e) {}
      }
      throw new Error("Nyaa unreachable");
    },
    eztv: async () => {
      for (const base of ["https://eztvx.to", "https://eztv.re"]) {
        try {
          const data = await fetchJsonWithTimeout(`${base}/api/get-torrents?limit=80&page=1`, 5000);
          const rows = Array.isArray(data && data.torrents) ? data.torrents : [];
          const out = [];
          for (const row of rows) {
            const name = String(row.title || row.filename || "").trim();
            if (!name || !tokensMatch(name, q)) continue;
            const ih = String(row.hash || "").trim();
            const rawMag = String(row.magnet_url || "").trim();
            const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
            if (!mag) continue;
            out.push({ name, magnet: mag, info_hash: isValidInfoHash(ih) ? ih.toLowerCase() : "", size: Number(row.size_bytes) || 0, seeders: Number(row.seeds) || 0, leechers: Number(row.peers) || 0, source: "EZTV" });
          }
          return out.slice(0, 40);
        } catch (_e) {}
      }
      throw new Error("EZTV unreachable");
    },
    subsplease: async () => {
      const data = await fetchJsonWithTimeout(`https://subsplease.org/api/?f=search&tz=UTC&s=${enc}`, 5000);
      const out = [];
      if (data && typeof data === "object" && !Array.isArray(data)) {
        for (const [k, entry] of Object.entries(data).slice(0, 40)) {
          if (!entry || typeof entry !== "object") continue;
          const show = String(entry.show || k).trim();
          const ep = String(entry.episode || "").trim();
          for (const dl of (Array.isArray(entry.downloads) ? entry.downloads : []).slice(0, 3)) {
            const mag = String(dl.magnet || "").trim();
            if (!isSafeTorrentUrl(mag)) continue;
            const name = ep ? `[SubsPlease] ${show} - ${ep} (${dl.res || ""}p)` : `[SubsPlease] ${show} (${dl.res || ""}p)`;
            out.push({ name, magnet: mag, info_hash: "", size: 0, seeders: 1, leechers: 0, source: "SubsPlease" });
          }
        }
      }
      return out;
    },
    tokyotosho: async () => {
      const xml = await fetchTextWithTimeout(`https://www.tokyotosho.info/rss.php?terms=${enc}`, {}, 5000);
      const out = [];
      for (const it of parseRssItems(xml).slice(0, 50)) {
        const name = xmlChildText(it, "title");
        const desc = xmlChildText(it, "description");
        const m = desc.match(/magnet:\?xt=urn:btih:[a-zA-Z0-9]{32,40}[^"'<>\s]*/i);
        const mag = m ? m[0] : xmlChildText(it, "link");
        if (name && isSafeTorrentUrl(mag)) out.push({ name, magnet: mag, info_hash: "", size: 0, seeders: 0, leechers: 0, source: "TokyoTosho" });
      }
      return out;
    },
    distrowatch: async () => {
      const xml = await fetchTextWithTimeout("https://distrowatch.com/news/torrents.xml", {}, 5000);
      return parseRssItems(xml).slice(0, 50).map((it) => {
        const name = xmlChildText(it, "title");
        if (!name || !tokensMatch(name, q)) return null;
        const encEl = it.querySelector("enclosure");
        const link = (encEl && encEl.getAttribute("url")) || xmlChildText(it, "link");
        if (!isSafeTorrentUrl(link)) return null;
        return { name, magnet: link, info_hash: "", size: Number(encEl && encEl.getAttribute("length")) || 0, seeders: 1, leechers: 0, source: "DistroWatch" };
      }).filter(Boolean);
    },
    linuxtracker: async () => {
      const xml = await fetchTextWithTimeout("https://linuxtracker.org/rss_torrents.php?feed=dl", {}, 5000);
      return parseRssItems(xml).slice(0, 50).map((it) => {
        const name = xmlChildText(it, "title");
        if (!name || !tokensMatch(name, q)) return null;
        const encEl = it.querySelector("enclosure");
        const link = (encEl && encEl.getAttribute("url")) || xmlChildText(it, "link");
        if (!isSafeTorrentUrl(link)) return null;
        return { name, magnet: link, info_hash: "", size: Number(encEl && encEl.getAttribute("length")) || 0, seeders: 1, leechers: 0, source: "LinuxTracker" };
      }).filter(Boolean);
    },
  };

  const selectedFns = srcFilter !== "all" && bySource[srcFilter]
    ? [bySource[srcFilter]]
    : Object.values(bySource);

  const settled = await Promise.allSettled(selectedFns.map((fn) => fn()));
  const seen = new Set();
  let merged = [];
  let anySucceeded = false;
  for (const s of settled) {
    if (s.status === "fulfilled") {
      anySucceeded = true;
      for (const item of s.value || []) {
        const key = itemDedupeKey(item);
        if (!key || seen.has(key)) continue;
        seen.add(key);
        merged.push(item);
      }
    }
  }
  if (!anySucceeded) {
    throw new Error(navigator.onLine === false ? "No internet connection." : "Public torrent indexes are unreachable right now.");
  }

  // Offline WebRTC mode: scrape public WebTorrent WSS trackers so we only surface
  // WebRTC-compatible torrents (active WSS peers or Archive.org webseeds).
  const WSS_TRACKERS = [
    "wss://tracker.openwebtorrent.com",
    "wss://tracker.btorrent.xyz",
    "wss://tracker.webtorrent.dev",
  ];
  const hex40ToBin = (hex) => {
    let out = "";
    for (let i = 0; i < 40; i += 2) out += String.fromCharCode(parseInt(hex.slice(i, i + 2), 16));
    return out;
  };
  const scrapeWss = (hashes) => new Promise((resolve) => {
    if (!hashes.length || typeof WebSocket === "undefined") { resolve({}); return; }
    let settled = false;
    const counts = Object.create(null);
    const done = () => { if (!settled) { settled = true; resolve(counts); } };
    const timer = setTimeout(done, 2600);
    let openSockets = 0;
    for (const tr of WSS_TRACKERS.slice(0, 2)) {
      try {
        const ws = new WebSocket(tr);
        openSockets += 1;
        ws.addEventListener("open", () => {
          try {
            ws.send(JSON.stringify({ action: "scrape", info_hash: hashes.slice(0, 50).map(hex40ToBin) }));
          } catch (_e) {}
        });
        ws.addEventListener("message", (ev) => {
          try {
            const msg = JSON.parse(String(ev.data || "{}"));
            const files = msg && msg.files;
            if (files && typeof files === "object") {
              for (const [k, v] of Object.entries(files)) {
                let hex = "";
                for (let i = 0; i < k.length; i += 1) hex += k.charCodeAt(i).toString(16).padStart(2, "0");
                if (hex.length === 40 && v && typeof v === "object") {
                  const prev = counts[hex] || { complete: 0, incomplete: 0 };
                  counts[hex] = {
                    complete: Math.max(prev.complete, Number(v.complete) || 0),
                    incomplete: Math.max(prev.incomplete, Number(v.incomplete) || 0),
                  };
                }
              }
            }
          } catch (_e) {}
          try { ws.close(); } catch (_e) {}
        });
        const finishOne = () => {
          openSockets -= 1;
          if (openSockets <= 0) { clearTimeout(timer); done(); }
        };
        ws.addEventListener("close", finishOne);
        ws.addEventListener("error", finishOne);
      } catch (_e) {}
    }
    if (openSockets <= 0) { clearTimeout(timer); done(); }
  });

  const candidateHashes = merged
    .map((x) => String(x.info_hash || "").toLowerCase())
    .filter((h) => /^[0-9a-f]{40}$/.test(h));
  const wssCounts = await scrapeWss(candidateHashes);
  const trQuery = WSS_TRACKERS.map((t) => `&tr=${encodeURIComponent(t)}`).join("");
  const wrFiltered = [];
  for (const item of merged) {
    const h = String(item.info_hash || "").toLowerCase();
    const stat = h ? wssCounts[h] : null;
    const hasWssPeers = !!(stat && (stat.complete > 0 || stat.incomplete > 0));
    const isWebSeed = String(item.source || "").toLowerCase().includes("archive");
    if (!hasWssPeers && !isWebSeed) continue;
    const copy = { ...item, webrtc_only: true };
    if (hasWssPeers) {
      copy.seeders = stat.complete;
      copy.leechers = stat.incomplete;
      copy.source = `${item.source || "WebRTC"} · WebRTC`;
    } else {
      copy.source = `${item.source || "Archive"} · WebSeed`;
    }
    if (copy.magnet && /^magnet:\?/i.test(copy.magnet) && !/wss%3A/i.test(copy.magnet)) {
      copy.magnet += trQuery;
    }
    wrFiltered.push(copy);
  }
  merged = wrFiltered;

  if (sMode === "min") merged = merged.filter((x) => (x.seeders || 0) >= (sVal > 0 ? sVal : 1));
  else if (sMode === "max" && sVal > 0) merged = merged.filter((x) => (x.seeders || 0) <= sVal);

  const sorters = {
    seeders: (a, b) => (b.seeders || 0) - (a.seeders || 0),
    seeders_asc: (a, b) => (a.seeders || 0) - (b.seeders || 0),
    leechers: (a, b) => (b.leechers || 0) - (a.leechers || 0),
    size: (a, b) => (b.size || 0) - (a.size || 0),
    size_asc: (a, b) => (a.size || 0) - (b.size || 0),
    name: (a, b) => String(a.name || "").localeCompare(String(b.name || "")),
  };
  if (sortBy !== "default" && sortBy !== "" && sorters[sortBy]) merged.sort(sorters[sortBy]);
  return { ok: true, results: merged.slice(0, 60), has_more: false, webrtc_only: true };
}

const sysLightMq = window.matchMedia("(prefers-color-scheme: light)");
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
