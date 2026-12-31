import WebTorrent from "../lib/webtorrent.min.js";

const TRACKERS = [
  "wss://tracker.openwebtorrent.com",
  "wss://tracker.btorrent.xyz",
  "wss://tracker.webtorrent.dev",
];
const ICE_SERVERS = [
  { urls: "stun:stun.l.google.com:19302" },
  { urls: "stun:global.stun.twilio.com:3478" },
];
const PEER_ID = "-KY0120-" + Math.random().toString(36).slice(2, 14).padEnd(12, "0");
const sockets = new Map();
const activeTorrents = new Map();
let wtClient = null;

function getClient() {
  if (wtClient) return wtClient;
  wtClient = new WebTorrent({
    tracker: {
      rtcConfig: { iceServers: ICE_SERVERS },
      announce: TRACKERS,
    },
  });
  wtClient.on("error", () => {});
  return wtClient;
}

function emitUpdate(payload) {
  chrome.runtime.sendMessage({ type: "WEBRTC_PEER_UPDATE", ...payload }).catch(() => {});
}

function hexToBinary(hex) {
  let out = "";
  for (let i = 0; i + 1 < hex.length; i += 2) {
    out += String.fromCharCode(parseInt(hex.slice(i, i + 2), 16));
  }
  return out;
}

async function createRtcOffer() {
  if (typeof RTCPeerConnection === "undefined") return null;
  try {
    const pc = new RTCPeerConnection({ iceServers: ICE_SERVERS });
    pc.createDataChannel("kyoko-bt");
    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    setTimeout(() => {
      try { pc.close(); } catch (_err) {}
    }, 12000);
    return {
      offer_id: Math.random().toString(36).slice(2, 14),
      offer: { type: offer.type, sdp: offer.sdp },
    };
  } catch (_err) {
    return null;
  }
}

function attachTrackerSocket(hash, url, binHash, sdp) {
  const key = `${hash}@${url}`;
  const existing = sockets.get(key);
  if (existing && existing.readyState <= 1) return;
  try {
    const ws = new WebSocket(url);
    sockets.set(key, ws);
    ws.onopen = () => {
      const payload = {
        action: "announce",
        info_hash: binHash,
        peer_id: PEER_ID,
        numwant: 10,
        uploaded: 0,
        downloaded: 0,
        left: 1024,
      };
      if (sdp) payload.offers = [sdp];
      try { ws.send(JSON.stringify(payload)); } catch (_err) {}
    };
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        const seeders = Number(data.complete || 0);
        const peers = Number(data.incomplete || 0);
        if (seeders || peers) {
          emitUpdate({ hash, seeders, peers });
        }
      } catch (_err) {}
    };
    ws.onerror = () => {
      try { ws.close(); } catch (_err) {}
    };
    ws.onclose = () => {
      if (sockets.get(key) === ws) sockets.delete(key);
    };
  } catch (_err) {}
}

function pushTorrentState(hash, torrent, overrideStatus) {
  if (!torrent) return;
  const totalBytes = Math.max(0, Number(torrent.length || 0));
  const doneBytes = Math.max(0, Number(torrent.downloaded || 0));
  const pct = totalBytes > 0
    ? Math.max(0, Math.min(100, Number((torrent.progress * 100).toFixed(1))))
    : 0;
  const files = Array.isArray(torrent.files)
    ? torrent.files.slice(0, 40).map((f) => ({ name: String(f.name || ""), size: Number(f.length || 0) }))
    : [];
  const status = overrideStatus || (torrent.done ? "complete" : "webrtc");
  emitUpdate({
    hash,
    name: torrent.name || undefined,
    status,
    pct,
    done_bytes: doneBytes,
    total_bytes: totalBytes,
    dl_speed: Math.max(0, Math.round(Number(torrent.downloadSpeed || 0))),
    ul_speed: Math.max(0, Math.round(Number(torrent.uploadSpeed || 0))),
    peers: Math.max(0, Number(torrent.numPeers || 0)),
    seeders: Math.max(0, Number(torrent.numPeers || 0)),
    files,
  });
}

function startWebTorrent(hash, magnetUri) {
  if (activeTorrents.has(hash)) return true;
  try {
    const client = getClient();
    const target = magnetUri && /^magnet:\?/i.test(magnetUri)
      ? magnetUri
      : `magnet:?xt=urn:btih:${hash}${TRACKERS.map((t) => `&tr=${encodeURIComponent(t)}`).join("")}`;
    const torrent = client.add(target, { announce: TRACKERS });
    const entry = { torrent, timer: null };
    activeTorrents.set(hash, entry);

    torrent.on("metadata", () => pushTorrentState(hash, torrent));
    torrent.on("wire", () => pushTorrentState(hash, torrent));
    torrent.on("done", () => {
      pushTorrentState(hash, torrent, "complete");
      if (entry.timer) {
        clearInterval(entry.timer);
        entry.timer = null;
      }
    });
    torrent.on("error", (err) => {
      emitUpdate({ hash, status: "error", note: String((err && err.message) || "WebRTC error").slice(0, 120) });
    });
    entry.timer = setInterval(() => {
      if (!activeTorrents.has(hash)) {
        clearInterval(entry.timer);
        return;
      }
      pushTorrentState(hash, torrent);
    }, 1000);
    return true;
  } catch (_err) {
    return false;
  }
}

async function announceHash(hash, magnet, privacyBlocked = false) {
  if (privacyBlocked) return;
  const cleanHash = String(hash || "").trim().toLowerCase();
  if (!/^[0-9a-f]{40}$/.test(cleanHash)) return;
  // Prefer full WebTorrent P2P WebRTC client; fall back to direct WSS tracker announce if unavailable.
  const startedWt = startWebTorrent(cleanHash, String(magnet || "").trim());
  if (startedWt) return;
  if (TRACKERS.every((u) => { const s = sockets.get(`${cleanHash}@${u}`); return s && s.readyState <= 1; })) return;
  const binHash = hexToBinary(cleanHash);
  const sdp = await createRtcOffer();
  for (const url of TRACKERS) {
    attachTrackerSocket(cleanHash, url, binHash, sdp);
  }
}

function stopSockets(hash) {
  const cleanHash = String(hash || "").trim().toLowerCase();
  for (const [key, entry] of activeTorrents.entries()) {
    if (!cleanHash || key === cleanHash) {
      if (entry.timer) clearInterval(entry.timer);
      try { entry.torrent.destroy(); } catch (_err) {}
      activeTorrents.delete(key);
    }
  }
  for (const [key, ws] of sockets.entries()) {
    if (!cleanHash || key.startsWith(`${cleanHash}@`)) {
      try { ws.close(); } catch (_err) {}
      sockets.delete(key);
    }
  }
}

async function saveTorrentFiles(hash) {
  const cleanHash = String(hash || "").trim().toLowerCase();
  const entry = activeTorrents.get(cleanHash);
  if (!entry || !entry.torrent || !Array.isArray(entry.torrent.files) || !entry.torrent.files.length) {
    return { ok: false, error: "No downloaded WebRTC files available yet." };
  }
  const files = [];
  for (const f of entry.torrent.files.slice(0, 20)) {
    try {
      const blob = typeof f.blob === "function" ? await f.blob() : null;
      if (!blob) continue;
      const url = URL.createObjectURL(blob);
      setTimeout(() => { try { URL.revokeObjectURL(url); } catch (_e) {} }, 60000);
      files.push({ name: String(f.name || "download.bin"), url, size: Number(f.length || blob.size || 0) });
    } catch (_e) {}
  }
  return files.length ? { ok: true, files } : { ok: false, error: "Could not prepare WebRTC files." };
}

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (!_sender || _sender.id !== chrome.runtime.id) return;
  if (!msg || typeof msg.type !== "string") return;
  if (msg.type === "OFFSCREEN_ANNOUNCE" && msg.hash) announceHash(msg.hash, msg.magnet, Boolean(msg.privacyBlocked));
  if (msg.type === "OFFSCREEN_STOP") stopSockets(msg.hash);
  if (msg.type === "OFFSCREEN_SAVE" && msg.hash) {
    saveTorrentFiles(msg.hash).then((res) => sendResponse(res)).catch((err) => sendResponse({ ok: false, error: String((err && err.message) || err) }));
    return true;
  }
});
