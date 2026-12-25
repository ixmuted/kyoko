const TRACKERS = [
  "wss://tracker.openwebtorrent.com",
  "wss://tracker.btorrent.xyz",
  "wss://tracker.webtorrent.dev",
];
const PEER_ID = "-KY0120-" + Math.random().toString(36).slice(2, 14).padEnd(12, "0");
const sockets = new Map();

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
    const pc = new RTCPeerConnection({ iceServers: [{ urls: "stun:stun.l.google.com:19302" }] });
    pc.createDataChannel("kyoko-bt");
    const offer = await pc.createOffer();
    await pc.setLocalDescription(offer);
    setTimeout(() => {
      try {
        pc.close();
      } catch (_err) {}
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
        numwant: 8,
        uploaded: 0,
        downloaded: 0,
        left: 1024,
      };
      if (sdp) payload.offers = [sdp];
      try {
        ws.send(JSON.stringify(payload));
      } catch (_err) {}
    };
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data);
        const seeders = Number(data.complete || 0);
        const peers = Number(data.incomplete || 0);
        if (seeders || peers) {
          chrome.runtime.sendMessage({ type: "WEBRTC_PEER_UPDATE", hash, seeders, peers }).catch(() => {});
        }
      } catch (_err) {}
    };
    ws.onerror = () => {
      try {
        ws.close();
      } catch (_err) {}
    };
    ws.onclose = () => {
      if (sockets.get(key) === ws) sockets.delete(key);
    };
  } catch (_err) {}
}

async function announceHash(hash) {
  const cleanHash = String(hash || "").trim().toLowerCase();
  if (!/^[0-9a-f]{40}$/.test(cleanHash)) return;
  if (TRACKERS.every((u) => { const s = sockets.get(`${cleanHash}@${u}`); return s && s.readyState <= 1; })) return;
  const binHash = hexToBinary(cleanHash);
  const sdp = await createRtcOffer();
  for (const url of TRACKERS) {
    attachTrackerSocket(cleanHash, url, binHash, sdp);
  }
}

function stopSockets(hash) {
  for (const [key, ws] of sockets.entries()) {
    if (!hash || key.startsWith(`${hash}@`)) {
      try {
        ws.close();
      } catch (_err) {}
      sockets.delete(key);
    }
  }
}

chrome.runtime.onMessage.addListener((msg, _sender) => {
  if (!_sender || _sender.id !== chrome.runtime.id) return;
  if (!msg || typeof msg.type !== "string") return;
  if (msg.type === "OFFSCREEN_ANNOUNCE" && msg.hash) announceHash(msg.hash);
  if (msg.type === "OFFSCREEN_STOP") stopSockets(msg.hash);
});
