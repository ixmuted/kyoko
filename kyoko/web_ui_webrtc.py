# kyoko/web_ui_webrtc.py — Browser WebRTC / WebTorrent WebSocket tracker signaling engine.
# Connects to public WebTorrent WSS trackers with RTCPeerConnection SDP offers,
# tracks live peer/seeder counts, and persists the browser WebRTC queue.

DASH_JS_WEBRTC = r"""
  /* ---------- Real Browser WebRTC / WebTorrent Tracker Signaling ---------- */
  var WR_TRACKERS = [
    'wss://tracker.openwebtorrent.com',
    'wss://tracker.btorrent.xyz',
    'wss://tracker.webtorrent.dev'
  ];
  var wrSockets = {}, wrPeerId = '-KY0020-' + Math.random().toString(36).slice(2, 14).padEnd(12, '0');

  function hexToBinStr(hex) {
    var out = '';
    for (var i = 0; i + 1 < hex.length; i += 2) out += String.fromCharCode(parseInt(hex.slice(i, i + 2), 16));
    return out;
  }

  async function makeSdpOffer() {
    if (typeof RTCPeerConnection === 'undefined') return null;
    try {
      var pc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] });
      pc.createDataChannel('kyoko-bt');
      var offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      setTimeout(function () { try { pc.close(); } catch (e) {} }, 12000);
      return { offer_id: Math.random().toString(36).slice(2, 14), offer: { type: offer.type, sdp: offer.sdp } };
    } catch (e) { return null; }
  }

  window.KyokoWebRTC = {
    announce: async function (item, onUpdate) {
      var h = extractInfoHash(item.info_hash || item.magnet || item.source || '');
      if (!h || h.length !== 40 || typeof WebSocket === 'undefined') return;
      var binHash = hexToBinStr(h);
      var sdp = await makeSdpOffer();
      WR_TRACKERS.forEach(function (url) {
        var key = h + '@' + url;
        if (wrSockets[key] && wrSockets[key].readyState <= 1) return;
        try {
          var ws = new WebSocket(url);
          wrSockets[key] = ws;
          ws.onopen = function () {
            var payload = {
              action: 'announce',
              info_hash: binHash,
              peer_id: wrPeerId,
              numwant: 10,
              uploaded: 0,
              downloaded: 0,
              left: item.total_bytes || 1024
            };
            if (sdp) payload.offers = [sdp];
            try { ws.send(JSON.stringify(payload)); } catch (e) {}
          };
          ws.onmessage = function (ev) {
            try {
              var msg = JSON.parse(ev.data);
              var seeds = Number(msg.complete || 0);
              var peers = Number(msg.incomplete || 0) + (msg.offer ? 1 : 0);
              if (seeds || peers) {
                item.seeders = Math.max(item.seeders || 0, seeds);
                item.peers = Math.max(item.peers || 0, peers);
                item.note = 'WebRTC tracker connected (' + url.replace('wss://', '') + ')';
                if (onUpdate) onUpdate(item);
              }
            } catch (e) {}
          };
          ws.onerror = function () { try { ws.close(); } catch (e) {} };
        } catch (e) {}
      });
    },
    stop: function (hash) {
      var h = extractInfoHash(hash || '');
      Object.keys(wrSockets).forEach(function (k) {
        if (!h || k.indexOf(h + '@') === 0) {
          try { wrSockets[k].close(); } catch (e) {}
          delete wrSockets[k];
        }
      });
    }
  };
"""
