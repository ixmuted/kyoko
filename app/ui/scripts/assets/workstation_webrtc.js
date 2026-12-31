
  /* ---------- Real Browser WebRTC / WebTorrent Tracker Signaling ---------- */
  var WR_TRACKERS = [
    'wss://tracker.openwebtorrent.com',
    'wss://tracker.btorrent.xyz',
    'wss://tracker.webtorrent.dev'
  ];
  function _randId(len) {
    var s = (window.crypto && typeof crypto.randomUUID === 'function')
      ? crypto.randomUUID().replace(/-/g, '')
      : String(Date.now().toString(36));
    return s.slice(0, len || 12).padEnd(len || 12, '0');
  }
  var wrSockets = Object.create(null), wrCooldown = Object.create(null), wrPeerId = '-KY0020-' + _randId(12);

  function hexToBinStr(hex) {
    var out = '';
    for (var i = 0; i + 1 < hex.length; i += 2) out += String.fromCharCode(parseInt(hex.slice(i, i + 2), 16));
    return out;
  }

  function _privacyMasksIp() {
    var cfg = (window.KYOKO && window.KYOKO.settings) || {};
    return !!(cfg.anonymous_mode || cfg.privacy_mask_ip || cfg.privacy_kill_switch || (cfg.proxy_url && String(cfg.proxy_url).trim()) || (cfg.tor_socks5_proxy && String(cfg.tor_socks5_proxy).trim()));
  }

  async function makeSdpOffer() {
    if (typeof RTCPeerConnection === 'undefined') return null;
    if (_privacyMasksIp()) return null;
    var pc = null;
    try {
      pc = new RTCPeerConnection({ iceServers: [{ urls: 'stun:stun.l.google.com:19302' }] });
      pc.createDataChannel('kyoko-bt');
      var offer = await pc.createOffer();
      await pc.setLocalDescription(offer);
      setTimeout(function () { try { if (pc) pc.close(); } catch (e) {} }, 12000);
      return { offer_id: _randId(12), offer: { type: offer.type, sdp: offer.sdp } };
    } catch (e) {
      if (pc) { try { pc.close(); } catch (e2) {} }
      return null;
    }
  }

  var _wtClientPromise = null, _wtTorrents = Object.create(null);
  function _getWebTorrentClient() {
    if (_privacyMasksIp()) return Promise.resolve(null);
    if (_wtClientPromise) return _wtClientPromise;
    _wtClientPromise = import('/static/webtorrent.min.js').then(function (mod) {
      var WT = (mod && mod.default) || mod;
      if (typeof WT !== 'function') return null;
      var client = new WT({
        tracker: {
          rtcConfig: {
            iceServers: [
              { urls: 'stun:stun.l.google.com:19302' },
              { urls: 'stun:global.stun.twilio.com:3478' }
            ]
          },
          announce: WR_TRACKERS
        }
      });
      if (client && client.on) client.on('error', function () {});
      return client;
    }).catch(function () { return null; });
    return _wtClientPromise;
  }

  window.KyokoWebRTC = {
    announce: async function (item, onUpdate) {
      if (_privacyMasksIp()) return;
      var h = extractInfoHash(item.info_hash || item.magnet || item.source || '');
      if (!/^[a-fA-F0-9]{40}$/.test(h) || typeof WebSocket === 'undefined') return;
      h = h.toLowerCase();

      if (!_wtTorrents[h]) {
        var wtClient = await _getWebTorrentClient();
        if (wtClient && !_wtTorrents[h]) {
          try {
            var magUri = (item.magnet && /^magnet:\?/i.test(item.magnet))
              ? item.magnet
              : ('magnet:?xt=urn:btih:' + h + WR_TRACKERS.map(function (t) { return '&tr=' + encodeURIComponent(t); }).join(''));
            var tor = wtClient.add(magUri, { announce: WR_TRACKERS });
            var entry = { torrent: tor, timer: null };
            _wtTorrents[h] = entry;
            var pushState = function (overrideStatus) {
              var tot = Math.max(0, Number(tor.length || 0));
              var done = Math.max(0, Number(tor.downloaded || 0));
              if (tor.name) item.name = String(tor.name).slice(0, 220);
              item.total_bytes = tot;
              item.done_bytes = done;
              item.pct = tot > 0 ? Math.max(0, Math.min(100, Number((tor.progress * 100).toFixed(1)))) : 0;
              item.dl_speed = Math.max(0, Math.round(Number(tor.downloadSpeed || 0)));
              item.ul_speed = Math.max(0, Math.round(Number(tor.uploadSpeed || 0)));
              item.peers = Math.max(0, Number(tor.numPeers || 0));
              item.seeders = Math.max(item.seeders || 0, item.peers);
              item.status = overrideStatus || (tor.done ? 'complete' : 'webrtc');
              item.note = tor.done ? 'Completed via WebRTC' : ('WebRTC active (' + item.peers + ' peer' + (item.peers === 1 ? '' : 's') + ')');
              if (onUpdate) onUpdate(item);
            };
            tor.on('metadata', function () { pushState(); });
            tor.on('wire', function () { pushState(); });
            tor.on('done', function () {
              pushState('complete');
              if (entry.timer) { clearInterval(entry.timer); entry.timer = null; }
            });
            tor.on('error', function (err) {
              item.note = String((err && err.message) || 'WebRTC error').slice(0, 120);
              if (onUpdate) onUpdate(item);
            });
            entry.timer = setInterval(function () {
              if (!_wtTorrents[h]) { clearInterval(entry.timer); return; }
              pushState();
            }, 1000);
            return;
          } catch (e) {}
        }
      } else {
        return;
      }

      var now = Date.now();
      var targets = WR_TRACKERS.filter(function (url) {
        var key = h + '@' + url;
        if (wrSockets[key] && wrSockets[key].readyState <= 1) return false;
        if (wrCooldown[key] && wrCooldown[key] > now) return false;
        return true;
      });
      if (!targets.length) return;
      var binHash = hexToBinStr(h);
      var sdp = await makeSdpOffer();
      targets.forEach(function (url) {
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
              var seeds = Math.max(0, Math.floor(Number(msg.complete || 0) || 0));
              var peers = Math.max(0, Math.floor((Number(msg.incomplete || 0) || 0) + (msg.offer ? 1 : 0)));
              if (seeds || peers) {
                item.seeders = Math.max(item.seeders || 0, seeds);
                item.peers = Math.max(item.peers || 0, peers);
                item.note = 'WebRTC tracker connected (' + url.replace('wss://', '') + ')';
                if (onUpdate) onUpdate(item);
              }
            } catch (e) {}
          };
          ws.onerror = function () {
            wrCooldown[key] = Date.now() + 30000;
            try { ws.close(); } catch (e) {}
          };
          ws.onclose = function () {
            if (wrSockets[key] === ws) delete wrSockets[key];
            if (!wrCooldown[key] || wrCooldown[key] < Date.now()) wrCooldown[key] = Date.now() + 15000;
          };
        } catch (e) {
          wrCooldown[key] = Date.now() + 30000;
        }
      });
    },
    addTorrentFile: async function (fileObj, item, onUpdate) {
      if (_privacyMasksIp() || !fileObj) return false;
      var wtClient = await _getWebTorrentClient();
      if (!wtClient) return false;
      try {
        var tor = wtClient.add(fileObj, { announce: WR_TRACKERS });
        var boundKey = '';
        var entry = { torrent: tor, timer: null };
        var bindHash = function () {
          var ih = extractInfoHash(tor.infoHash || '');
          if (ih && !boundKey) {
            boundKey = ih.toLowerCase();
            item.info_hash = boundKey;
            item.magnet = tor.magnetURI || buildMagnet(boundKey, tor.name || item.name);
            _wtTorrents[boundKey] = entry;
          }
        };
        var pushState = function (overrideStatus) {
          bindHash();
          var tot = Math.max(0, Number(tor.length || 0));
          var done = Math.max(0, Number(tor.downloaded || 0));
          if (tor.name) item.name = String(tor.name).slice(0, 220);
          item.total_bytes = tot;
          item.done_bytes = done;
          item.pct = tot > 0 ? Math.max(0, Math.min(100, Number((tor.progress * 100).toFixed(1)))) : 0;
          item.dl_speed = Math.max(0, Math.round(Number(tor.downloadSpeed || 0)));
          item.ul_speed = Math.max(0, Math.round(Number(tor.uploadSpeed || 0)));
          item.peers = Math.max(0, Number(tor.numPeers || 0));
          item.seeders = Math.max(item.seeders || 0, item.peers);
          item.status = overrideStatus || (tor.done ? 'complete' : 'webrtc');
          item.note = tor.done ? 'Completed via WebRTC' : ('WebRTC active (' + item.peers + ' peer' + (item.peers === 1 ? '' : 's') + ')');
          if (onUpdate) onUpdate(item);
        };
        tor.on('infoHash', bindHash);
        tor.on('metadata', function () { pushState(); });
        tor.on('wire', function () { pushState(); });
        tor.on('done', function () {
          pushState('complete');
          if (entry.timer) { clearInterval(entry.timer); entry.timer = null; }
        });
        tor.on('error', function (err) {
          item.status = 'error';
          item.note = String((err && err.message) || 'WebRTC error').slice(0, 120);
          if (onUpdate) onUpdate(item);
        });
        entry.timer = setInterval(function () {
          if (boundKey && !_wtTorrents[boundKey]) { clearInterval(entry.timer); return; }
          pushState();
        }, 1000);
        return true;
      } catch (e) {
        return false;
      }
    },
    saveFile: function (hash, onDone) {
      var h = extractInfoHash(hash || '').toLowerCase();
      var entry = _wtTorrents[h];
      if (!entry || !entry.torrent || !Array.isArray(entry.torrent.files) || !entry.torrent.files.length) {
        if (onDone) onDone(false, 'No downloaded WebRTC files available yet.');
        return;
      }
      var files = entry.torrent.files, doneCount = 0;
      files.forEach(function (f) {
        try {
          if (typeof f.blob === 'function') {
            f.blob().then(function (b) {
              var u = URL.createObjectURL(b);
              var a = document.createElement('a'); a.href = u; a.download = f.name || 'download.bin';
              document.body.appendChild(a); a.click(); a.remove();
              setTimeout(function () { URL.revokeObjectURL(u); }, 4000);
              if (++doneCount === files.length && onDone) onDone(true);
            }).catch(function () { if (++doneCount === files.length && onDone) onDone(false); });
          } else if (typeof f.getBlobURL === 'function') {
            f.getBlobURL(function (err, url) {
              if (!err && url) {
                var a = document.createElement('a'); a.href = url; a.download = f.name || 'download.bin';
                document.body.appendChild(a); a.click(); a.remove();
              }
              if (++doneCount === files.length && onDone) onDone(!err);
            });
          }
        } catch (e) { if (onDone) onDone(false, String(e)); }
      });
    },
    stop: function (hash) {
      var h = extractInfoHash(hash || '').toLowerCase();
      Object.keys(_wtTorrents).forEach(function (k) {
        if (!h || k === h) {
          var ent = _wtTorrents[k];
          if (ent.timer) clearInterval(ent.timer);
          try { if (ent.torrent && ent.torrent.destroy) ent.torrent.destroy(); } catch (e) {}
          delete _wtTorrents[k];
        }
      });
      Object.keys(wrSockets).forEach(function (k) {
        if (!h || k.indexOf(h + '@') === 0) {
          try { wrSockets[k].close(); } catch (e) {}
          delete wrSockets[k];
        }
      });
    }
  };
