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
