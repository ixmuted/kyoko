DASH_JS_WEBRTC = r"""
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
    return !!(cfg.anonymous_mode || cfg.privacy_mask_ip || (cfg.proxy_url && String(cfg.proxy_url).trim()));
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
"""

DASH_JS_QUEUE = r"""
  var K = window.KYOKO, S = K.settings || {};
  var ILL_WS = __ILL_WS__;
  var QSORT = 'queue';
  var WR_KEY = 'kyoko_webrtc_queue_v1';
  var st = null, tab = 'all', page = 1, PS = 20, selected = new Set(), selecting = false, lastSelId = null;
  var prevStatus = Object.create(null), fails = 0, firstPoll = true, connState = 'connecting';
  var ACTIVE = ['downloading', 'resolving', 'syncing_drive', 'packaging'];
  var STATUS = {
    downloading: ['Downloading', 'active'], resolving: ['Fetching metadata', 'active'],
    queued: ['Queued', 'warn'], paused: ['Paused', 'warn'],
    complete: ['Completed', 'ok'], seeding: ['Seeding', 'ok'], error: ['Error', 'err'],
    syncing_drive: ['Syncing to Drive', 'active'], packaging: ['Packaging', 'active'],
    webrtc: ['WebRTC', 'active']
  };
  var KEBAB_SVG = '<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="5" cy="12" r="1.25" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.25" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.25" fill="currentColor" stroke="none"/></svg>';
  var el = function (id) { return document.getElementById(id); };

  function safeDecode(s) {
    try { return decodeURIComponent(String(s || '')); } catch (e) { return String(s || ''); }
  }
  function getEnginePref() { return String((S && S.torrent_engine_mode) || 'auto').toLowerCase(); }
  function loadWr() { try { return JSON.parse(localStorage.getItem(WR_KEY) || '[]'); } catch (e) { return []; } }
  function saveWr(arr) { try { localStorage.setItem(WR_KEY, JSON.stringify(arr)); } catch (e) {} }

  function groupOf(j) {
    if (j.status === 'paused') return 'paused';
    if (j.status === 'complete' || j.status === 'seeding') return 'done';
    return j.status === 'error' ? 'error' : 'active';
  }
  function dotState(j) { return (STATUS[j.status] && STATUS[j.status][1]) || 'warn'; }
  function setOptions(sel, items, keep) {
    if (!sel) return;
    var cur = sel.value;
    var html = items.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>'; }).join('');
    if (sel.__sig === html) return;
    sel.__sig = html; sel.innerHTML = html;
    var has = items.some(function (o) { return o[0] === cur; });
    sel.value = has ? cur : (keep || items[0][0]);
  }
  function download(url, path, filename) {
    if (!K.standalone && K.inColab && path && window.colabDownload) { window.colabDownload(path); return; }
    var parsed;
    try { parsed = new URL(String(url || ''), location.origin); } catch (e) { toast('Invalid download URL', 'error'); return; }
    if (parsed.origin !== location.origin) { toast('Blocked external download URL', 'error'); return; }
    var absUrl = parsed.href;
    var nm = filename || String(path || '').split(/[\\/]/).pop() || 'kyoko_download';
    if (window.KyokoNative && typeof window.KyokoNative.saveToDevice === 'function') {
      /* Android: stream in-process into MediaStore.Downloads using same-origin loopback URL */
      window.__onNativeSaveResult = function (ok, msg) { toast(ok ? 'Saved to Downloads: ' + msg : 'Save failed: ' + msg, ok ? 'success' : 'error'); };
      try { window.KyokoNative.saveToDevice(absUrl, nm, ''); return; } catch (e) {}
    }
    var a = document.createElement('a'); a.href = absUrl; a.download = nm; document.body.appendChild(a); a.click(); a.remove();
  }
  function jobHash(j) { return j.info_hash || extractInfoHash(j.magnet || j.source || ''); }
  function jobMagnet(j) { return j.magnet || (j.source && /^magnet:/i.test(j.source) ? j.source : buildMagnet(jobHash(j), j.name)); }

  var _wrUiSyncTimer = null;
  function _persistWrUpdate(updated) {
    var cur = loadWr(), changed = false;
    cur.forEach(function (x) {
      if (x.id === updated.id) {
        if (updated.name) x.name = updated.name;
        if (updated.info_hash) x.info_hash = updated.info_hash;
        if (updated.magnet) x.magnet = updated.magnet;
        if (updated.status) x.status = updated.status;
        if (updated.pct != null) x.pct = updated.pct;
        if (updated.done_bytes != null) x.done_bytes = updated.done_bytes;
        if (updated.total_bytes != null) x.total_bytes = updated.total_bytes;
        if (updated.dl_speed != null) x.dl_speed = updated.dl_speed;
        if (updated.ul_speed != null) x.ul_speed = updated.ul_speed;
        x.seeders = updated.seeders; x.peers = updated.peers; x.note = updated.note;
        changed = true;
      }
    });
    if (changed) {
      saveWr(cur);
      if (!_wrUiSyncTimer) {
        _wrUiSyncTimer = setTimeout(function () {
          _wrUiSyncTimer = null;
          if (connState === 'offline') enterWebRtcFallback();
          else if (st && Array.isArray(st.jobs)) {
            var latest = loadWr(), map = Object.create(null);
            latest.forEach(function (w) { map[w.id] = w; });
            var nextJobs = st.jobs.map(function (j) { return j.is_webrtc && map[j.id] ? Object.assign({ is_webrtc: true }, map[j.id]) : j; });
            st = Object.assign({}, st, { jobs: nextJobs });
            updateTabCounts(nextJobs); syncSidebar(nextJobs, st); renderQueue();
          }
        }, 250);
      }
    }
  }
  function announceActiveWr(list) {
    if (!window.KyokoWebRTC) return;
    (list || []).forEach(function (w) {
      if (w.status === 'webrtc') {
        window.KyokoWebRTC.announce(w, _persistWrUpdate);
      }
    });
  }

  /* ---------- Live Sidebar Recents & Active Count Sync ---------- */
  function syncSidebar(jobs, r) {
    var list = Array.isArray(jobs) ? jobs : [];
    window.__kyokoJobs = list;
    K.jobs = list;
    var actCnt = list.filter(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; }).length;
    var badge = el('sbActiveCount');
    if (badge) { badge.textContent = String(actCnt); badge.hidden = actCnt === 0; }
    var dot = el('sbConnDot'), stxt = el('sbStatusText'), sp = el('sbSpeed');
    if (dot) dot.setAttribute('data-state', connState === 'offline' ? 'warn' : 'ok');
    if (stxt) stxt.textContent = connState === 'offline' ? 'Offline \u00b7 WebRTC' : (getEnginePref() === 'webtorrent' ? 'WebRTC' : 'Your Desktop');
    if (sp) sp.textContent = (r && (r.agg_dl > 0 || r.agg_ul > 0)) ? '\u2193 ' + fmtRate(r.agg_dl) + '  \u2191 ' + fmtRate(r.agg_ul) : 'Idle';
    if (window.renderSidebarRecents) window.renderSidebarRecents(list);
  }

  /* ---------- Polling & 4-Mode Engine Routing ---------- */
  var _wsNeedStorageRefresh = true, _pollBusy = false;
  async function poll(refreshStorage) {
    if (!el('webrtcBanner') || _pollBusy) return;
    _pollBusy = true;
    try {
      var body = (refreshStorage || _wsNeedStorageRefresh) ? { refresh_storage: true } : {};
      _wsNeedStorageRefresh = false;
      var r = await api('poll', body);
      if (!r || !Array.isArray(r.jobs)) {
        fails++;
        if (fails >= 3) enterWebRtcFallback();
        return;
      }
      fails = 0; connState = 'live';
      if (r.settings) { K.settings = S = r.settings; }
      el('webrtcBanner').classList.add('hidden');
      apply(r);
    } finally {
      _pollBusy = false;
    }
  }
  function enterWebRtcFallback() {
    connState = 'offline';
    el('webrtcBanner').classList.remove('hidden');
    var wr = loadWr();
    announceActiveWr(wr);
    var actCnt = wr.filter(function (j) { return j.status !== 'paused' && j.status !== 'complete'; }).length;
    var peers = wr.reduce(function (a, j) { return a + Number(j.peers || 0); }, 0);
    var aggDl = wr.reduce(function (a, j) { return a + Number(j.dl_speed || 0); }, 0);
    var aggUl = wr.reduce(function (a, j) { return a + Number(j.ul_speed || 0); }, 0);
    if (el('kDl')) el('kDl').textContent = fmtRate(aggDl); if (el('kUl')) el('kUl').textContent = fmtRate(aggUl);
    if (el('kAct')) el('kAct').textContent = peers + ' peers \u00b7 ' + wr.filter(function (j) { return j.status === 'queued'; }).length + ' queued';
    if (el('kActN')) el('kActN').textContent = actCnt; if (el('kActOf')) el('kActOf').textContent = 'of ' + wr.length;
    drawSpark([0, aggDl]); st = { jobs: wr, agg_dl: aggDl, agg_ul: aggUl, categories: ['Default', 'WebRTC'] };
    updateTabCounts(wr); syncSidebar(wr, st); renderQueue();
  }
  function updateTabCounts(jobs) {
    var c = { all: jobs.length, active: 0, paused: 0, done: 0, error: 0 };
    jobs.forEach(function (j) { c[groupOf(j)]++; });
    Object.keys(c).forEach(function (k) { var n = el('n-' + k); if (n) n.textContent = c[k]; });
    $$('[data-count-for]').forEach(function (n) { n.textContent = c[n.dataset.countFor] != null ? c[n.dataset.countFor] : 0; });
    var act0 = document.querySelector('#wsFilterMenu .is-active [data-count-for]'); if (act0 && el('wsFilterCount')) el('wsFilterCount').textContent = act0.textContent;
    var qm = el('btnQueueMenu');
    if (qm) {
      var qEmpty = (c.active + c.paused + c.done) === 0;
      qm.classList.toggle('hidden', connState !== 'live');
      qm.disabled = qEmpty; qm.classList.toggle('is-disabled', qEmpty); qm.setAttribute('aria-disabled', qEmpty ? 'true' : 'false');
    }
    function setQAct(act, dis) {
      var b = document.querySelector('#mbWsMenuWrap [data-qact="' + act + '"]');
      if (b) { b.disabled = dis; b.classList.toggle('is-disabled', dis); b.setAttribute('aria-disabled', dis ? 'true' : 'false'); }
    }
    setQAct('pause_all', c.active === 0); setQAct('resume_all', c.paused === 0);
    setQAct('select_mode', c.all === 0); setQAct('clear_done', c.done === 0);
  }
  var pendingApply = null, pendingTimer = null;
  function apply(r) {
    /* never rebuild the queue DOM while a sheet/menu animation is running (keeps 60fps on low-end phones) */
    if (window.KYOKO_ANIMATING) {
      pendingApply = r;
      if (!pendingTimer) pendingTimer = setTimeout(function () { pendingTimer = null; var x = pendingApply; pendingApply = null; if (x) apply(x); }, 380);
      return;
    }
    var wr = loadWr(), pref = getEnginePref();
    var merged = pref === 'webtorrent' ? [] : r.jobs.slice();
    if (pref !== 'normal' && wr.length) {
      announceActiveWr(wr);
      wr.forEach(function (w) { merged.push(Object.assign({ is_webrtc: true }, w)); });
    }
    st = Object.assign({}, r, { jobs: merged });
    r.jobs.forEach(function (j) {
      var p = prevStatus[j.id];
      if (!firstPoll && p && p !== 'complete' && j.status === 'complete') notifyEvent('Download complete', j.name, 'success');
      else if (!firstPoll && p && p !== 'error' && j.status === 'error') notifyEvent('Transfer failed', j.name, 'error');
      prevStatus[j.id] = j.status;
    });
    firstPoll = false;
    var actCnt = merged.filter(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; }).length;
    var peers = merged.reduce(function (a, j) { return a + Number(j.peers || 0); }, 0);
    var queuedCnt = merged.filter(function (j) { return j.status === 'queued'; }).length;
    var kMap = {
      kDl: fmtRate(r.agg_dl), kUl: fmtRate(r.agg_ul), kAct: peers + ' peers \u00b7 ' + queuedCnt + ' queued',
      kActN: actCnt, kActOf: 'of ' + merged.length, kPeak: r.peak_dl ? fmtRate(r.peak_dl) : '--',
      kSessionDl: r.session_dl_bytes != null ? fmtBytes(r.session_dl_bytes) : (r.session_bytes != null ? fmtBytes(r.session_bytes) : '0 B'),
      kSessionUl: r.session_ul_bytes != null ? fmtBytes(r.session_ul_bytes) : '0 B',
      kDisk: r.vm_free != null ? fmtBytes(r.vm_free) : '--',
      kDiskSub: r.storage_used != null ? fmtBytes(r.storage_used) + ' used by Kyoko' : 'Downloads folder'
    };
    Object.keys(kMap).forEach(function (k) { if (el(k)) el(k).textContent = kMap[k]; });
    drawSpark(r.sparkline || []);
    updateTabCounts(merged);
    syncSidebar(merged, r);
    if (el('colabStatus')) el('colabStatus').textContent = r.drive_mounted ? 'Google Drive mounted \u00b7 ready to sync' : 'Cloud runtime active \u00b7 mount Drive to persist files';
    renderSources(); renderQueue();
  }
  function drawSpark(pts) {
    var line = el('sparkLine'); if (!line) return;
    var w = 72, h = 28, a = pts.length ? pts : [0, 0];
    var peak = Math.max.apply(null, a.concat([0]));
    if (peak <= 0) { line.setAttribute('d', 'M0 24H72'); line.setAttribute('opacity', '0.35'); return; }
    var d = '';
    a.forEach(function (v, i) {
      var x = (i / Math.max(1, a.length - 1)) * w, y = h - 2 - (v / peak) * (h - 4);
      d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
    });
    line.setAttribute('d', d); line.setAttribute('opacity', '1');
  }

  /* ---------- Grouped queue rendering ---------- */
  var GROUPS = [['active', 'Downloading'], ['seeding', 'Seeding'], ['waiting', 'Waiting'], ['done', 'Completed'], ['error', 'Needs attention']];
  function groupKey(j) {
    if (j.status === 'seeding') return 'seeding';
    if (j.status === 'queued' || j.status === 'paused') return 'waiting';
    if (j.status === 'complete') return 'done';
    return j.status === 'error' ? 'error' : 'active';
  }
  function groupRank(j) { for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i][0] === groupKey(j)) return i; return 0; }
  function kindIcon(j) {
    var n = String(j.name || '').toLowerCase();
    if (/\.(iso|img|dmg)$|\b(ubuntu|debian|fedora|distro|netinst)\b/.test(n)) return 'disc';
    if (/\.(mkv|mp4|avi|mov|webm)$|\b(1080p|720p|2160p|4k|bluray|webrip|x264|x265|hevc|hdr)\b/.test(n)) return 'file-video';
    if (/\.(mp3|flac|wav|m4a|ogg|opus)$|\b(flac|mp3|album|discography|audio)\b/.test(n)) return 'file-audio';
    if (/\.(zip|rar|7z|tar|gz|xz|bz2)$|\b(archive|dump|pack)\b/.test(n)) return 'file-archive';
    if (/\.(jpe?g|png|gif|webp)$/.test(n)) return 'file-image';
    if (/\.(pdf|epub|txt|md|docx?)$/.test(n)) return 'file-text';
    return 'folder';
  }
  function filtered() {
    var jobs = (st && st.jobs) ? st.jobs.slice() : [];
    var m = makeMatcher(el('qSearch') ? el('qSearch').value : '');
    var out = jobs.filter(function (j) {
      if (tab !== 'all' && groupOf(j) !== tab) return false;
      return m((j.name || '') + ' ' + (j.category || '') + ' ' + jobHash(j));
    });
    if (QSORT === 'name') out.sort(function (a, b) { return String(a.name || '').localeCompare(String(b.name || '')); });
    else if (QSORT === 'progress') out.sort(function (a, b) { return (b.pct || 0) - (a.pct || 0); });
    else if (QSORT === 'size') out.sort(function (a, b) { return (b.total_bytes || 0) - (a.total_bytes || 0); });
    else if (QSORT === 'speed') out.sort(function (a, b) { return (b.dl_speed || 0) - (a.dl_speed || 0); });
    else if (tab === 'all') out.sort(function (a, b) { return groupRank(a) - groupRank(b); });
    return out;
  }
  function cardDetailLevel() {
    var lv = String((S && S.card_detail_level) || 'balanced').toLowerCase();
    return (lv === 'minimal' || lv === 'balanced' || lv === 'detailed') ? lv : 'balanced';
  }
  function shouldShowPath(j, lv) {
    if (lv === 'minimal') return false;
    return !!(j && j.job_dir && (lv === 'detailed' || (S && S.show_saved_path_on_cards)));
  }
  function jobMetaHtml(j, pct) {
    var lv = cardDetailLevel(), isMin = lv === 'minimal', isDet = lv === 'detailed';
    var m = [];
    function add(t, strong) { m.push('<span class="m">' + (strong ? '<b>' + t + '</b>' : t) + '</span>'); }
    if (j.status === 'complete') {
      add(esc(fmtBytes(j.total_bytes || j.done_bytes)), true);
      if (!isMin && j.ul_speed > 0) add('\u2191 ' + esc(fmtRate(j.ul_speed)));
      if (!isMin && j.peers) add(esc(j.peers) + (isDet && j.seeders != null ? ' peers (' + esc(j.seeders) + ' seeds)' : ' peers'));
    } else if (j.status === 'error') {
      add(esc(fmtBytes(j.done_bytes)) + ' downloaded');
    } else {
      add(j.indeterminate ? '--' : pct.toFixed(1) + '%', true);
      if (!isMin) add(esc(fmtBytes(j.done_bytes)) + ' / ' + (j.total_bytes ? esc(fmtBytes(j.total_bytes)) : '--'));
      if (j.malware_detected) {
        m.push('<span class="m malware-flag" title="' + esc(j.malware_reason || 'Malware detected') + '"><b>Malware detected</b></span>');
      } else if (j.dl_speed > 0) add('\u2193 ' + esc(fmtRate(j.dl_speed)), true);
      else if (j.ul_speed > 0) add('\u2191 ' + esc(fmtRate(j.ul_speed)));
      if (!isMin && j.status !== 'paused' && j.eta != null && j.eta >= 0 && j.eta < 604800) add('ETA ' + esc(fmtEta(j.eta)));
      if (!isMin) add(esc(j.peers || 0) + (isDet && j.seeders != null ? ' peers (' + esc(j.seeders) + ' seeds)' : ' peers'));
      if (isDet && j.dl_speed > 0 && j.ul_speed > 0) add('\u2191 ' + esc(fmtRate(j.ul_speed)));
    }
    if (!isMin && j.category && j.category !== 'Default') add(esc(j.category));
    if (j.is_webrtc) add('WebRTC');
    return m.join('');
  }
  function visibleJobNote(j) {
    if (!j || !j.note) return null;
    var n = String(j.note).trim();
    if (!n) return null;
    var lvl = String(j.note_level || '').toLowerCase();
    if (j.status === 'error' || lvl === 'err') return { text: n, cls: 'job-note' };
    if (j.is_webrtc) return { text: n, cls: 'job-note info' };
    if (j.is_checking || /^(verifying|resuming|missing file|rechecking|resolving metadata)/i.test(n)) {
      return { text: n, cls: lvl === 'warn' ? 'job-note warn' : 'job-note info' };
    }
    if (lvl === 'warn' && !/^paused\.?$/i.test(n)) return { text: n, cls: 'job-note warn' };
    return null;
  }
  function jobRowHtml(j) {
    var lv = cardDetailLevel(), isMin = lv === 'minimal';
    var pct = Math.max(0, Math.min(100, Number(j.pct || 0)));
    var stt = STATUS[j.status] || ['Queued', 'warn'];
    var paused = j.status === 'paused' || j.status === 'error';
    var pCls = (j.malware_detected || j.status === 'error') ? 'bad' : (j.status === 'paused' ? 'warn' : '');
    var toggleBtn = j.status === 'complete'
      ? '<button class="icon-btn sm" type="button" data-job="save" data-id="' + esc(j.id) + '" title="Save to device" aria-label="Save to device">' + I('download', 16) + '</button>'
      : '<button class="icon-btn sm" type="button" data-job="' + (paused ? 'resume' : 'pause') + '" data-id="' + esc(j.id) + '" title="' + (paused ? 'Resume' : 'Pause') + '" aria-label="' + (paused ? 'Resume' : 'Pause') + '">' + I(paused ? 'play' : 'pause', 16) + '</button>';
    var inspBtn = j.is_webrtc ? '' : '<button class="icon-btn sm" type="button" data-inspect="' + esc(j.id) + '" title="Transfer details" aria-label="Transfer details">' + I('sliders-horizontal', 16) + '</button>';
    var prog = (j.status === 'complete' || isMin) ? '' : '<div class="progress ' + pCls + '"><span style="width:' + pct + '%"></span></div>';
    var pathHtml = shouldShowPath(j, lv) ? '<div class="job-path" title="' + esc(j.job_dir) + '">' + esc(j.job_dir) + '</div>' : '';
    var vn = visibleJobNote(j);
    var note = vn ? '<div class="' + vn.cls + '">' + esc(vn.text) + '</div>' : '';
    var dCls = lv !== 'balanced' ? ' detail-' + lv : '';
    return '<div class="job st-' + stt[1] + dCls + (selected.has(j.id) ? ' selected' : '') + '" data-id="' + esc(j.id) + '">' +
      (j.is_webrtc ? '' : '<span class="job-check"><input type="checkbox" data-sel="' + esc(j.id) + '"' + (selected.has(j.id) ? ' checked' : '') + ' aria-label="Select transfer"></span>') +
      '<span class="job-ico">' + I(kindIcon(j), 18) + '</span>' +
      '<div class="job-info">' +
        '<div class="job-line"><span class="job-name" title="' + esc(j.name) + '">' + esc(j.name) + '</span><span class="pill ' + stt[1] + '">' + esc(stt[0]) + '</span></div>' +
        '<div class="job-meta">' + jobMetaHtml(j, pct) + '</div>' + prog + pathHtml + note +
      '</div>' +
      '<span class="job-sel-size">' + esc(j.total_bytes ? fmtBytes(j.total_bytes) : (j.done_bytes ? fmtBytes(j.done_bytes) : '--')) + '</span>' +
      '<div class="job-actions">' + toggleBtn + inspBtn +
        '<button class="icon-btn sm" type="button" data-kebab="' + esc(j.id) + '" aria-label="More actions" aria-expanded="false">' + KEBAB_SVG + '</button>' +
      '</div></div>';
  }
  var __qTapBusy = false, __qRenderPending = false;
  function __clearTapBusy() { __qTapBusy = false; if (__qRenderPending) { __qRenderPending = false; renderQueue(true); } }
  document.addEventListener('pointerdown', function (e) { if (e.target && e.target.closest && e.target.closest('#queue')) __qTapBusy = true; }, true);
  document.addEventListener('pointerup', function () { setTimeout(__clearTapBusy, 90); }, true);
  document.addEventListener('pointercancel', __clearTapBusy, true);

  function patchJobRow(rowEl, j) {
    var lv = cardDetailLevel(), isMin = lv === 'minimal';
    var pct = Math.max(0, Math.min(100, Number(j.pct || 0))), stt = STATUS[j.status] || ['Queued', 'warn'];
    var paused = j.status === 'paused' || j.status === 'error';
    var pCls = (j.malware_detected || j.status === 'error') ? 'bad' : (j.status === 'paused' ? 'warn' : '');
    var dCls = lv !== 'balanced' ? ' detail-' + lv : '';
    var on = selected.has(j.id), nextCls = 'job st-' + stt[1] + dCls + (on ? ' selected' : '');
    if (rowEl.className !== nextCls) rowEl.className = nextCls;
    var cb = rowEl.querySelector('input[data-sel]'); if (cb && cb.checked !== on) cb.checked = on;
    var nameEl = rowEl.querySelector('.job-name');
    if (nameEl && nameEl.textContent !== String(j.name || '')) { nameEl.textContent = j.name || ''; nameEl.setAttribute('title', j.name || ''); }
    var pill = rowEl.querySelector('.job-line .pill');
    if (pill) { var pC = 'pill ' + stt[1]; if (pill.className !== pC) pill.className = pC; if (pill.textContent !== stt[0]) pill.textContent = stt[0]; }
    var metaEl = rowEl.querySelector('.job-meta');
    if (metaEl) { var mh = jobMetaHtml(j, pct); if (metaEl._lastHtml !== mh) { metaEl.innerHTML = mh; metaEl._lastHtml = mh; } }
    var infoEl = rowEl.querySelector('.job-info');
    if (infoEl) {
      var progEl = infoEl.querySelector('.progress');
      if (j.status === 'complete' || isMin) { if (progEl) progEl.remove(); }
      else if (!progEl) {
        progEl = document.createElement('div'); progEl.className = ('progress ' + pCls).trim();
        var sp0 = document.createElement('span'); sp0.style.width = pct + '%'; progEl.appendChild(sp0);
        infoEl.insertBefore(progEl, infoEl.querySelector('.job-path') || infoEl.querySelector('.job-note') || null);
      } else {
        var wc = ('progress ' + pCls).trim(); if (progEl.className !== wc) progEl.className = wc;
        var sp = progEl.querySelector('span'); if (sp && sp.style.width !== pct + '%') sp.style.width = pct + '%';
      }
      var pathEl = infoEl.querySelector('.job-path');
      if (shouldShowPath(j, lv)) {
        if (!pathEl) { pathEl = document.createElement('div'); pathEl.className = 'job-path'; infoEl.insertBefore(pathEl, infoEl.querySelector('.job-note') || null); }
        if (pathEl.textContent !== String(j.job_dir)) { pathEl.textContent = j.job_dir; pathEl.setAttribute('title', j.job_dir); }
      } else if (pathEl) pathEl.remove();
      var noteEl = infoEl.querySelector('.job-note');
      var vn = visibleJobNote(j);
      if (vn) {
        if (!noteEl) { noteEl = document.createElement('div'); infoEl.appendChild(noteEl); }
        if (noteEl.className !== vn.cls) noteEl.className = vn.cls;
        if (noteEl.textContent !== vn.text) noteEl.textContent = vn.text;
      } else if (noteEl) noteEl.remove();
    }
    var sz = rowEl.querySelector('.job-sel-size');
    if (sz) { var tSz = j.total_bytes ? fmtBytes(j.total_bytes) : (j.done_bytes ? fmtBytes(j.done_bytes) : '--'); if (sz.textContent !== tSz) sz.textContent = tSz; }
    var actBtn = rowEl.querySelector('.job-actions button[data-job]');
    if (actBtn) {
      var wa = j.status === 'complete' ? 'save' : (paused ? 'resume' : 'pause');
      if (actBtn.getAttribute('data-job') !== wa) {
        var lbl = wa === 'save' ? 'Save to device' : (wa === 'resume' ? 'Resume' : 'Pause');
        actBtn.setAttribute('data-job', wa); actBtn.setAttribute('title', lbl); actBtn.setAttribute('aria-label', lbl);
        actBtn.innerHTML = I(wa === 'save' ? 'download' : (wa === 'resume' ? 'play' : 'pause'), 16);
      }
    }
  }

  function renderQueue(force) {
    if (__qTapBusy && !force) { __qRenderPending = true; return; }
    __qRenderPending = false;
    var box = el('queue'), pager = el('qPager'), all = (st && st.jobs) || [];
    document.body.classList.toggle('ws-is-empty', !all.length); document.body.classList.toggle('ws-has-items', !!all.length);
    var valid = new Set(all.map(function (j) { return j.id; }));
    selected.forEach(function (id) { if (!valid.has(id)) selected.delete(id); });
    var hasLive = all.some(function (j) { return !j.is_webrtc; });
    if (!hasLive && selecting) { selecting = false; selected.clear(); }
    var selOn = selecting && connState === 'live';
    var tb = el('queueToolbar'); if (tb) tb.classList.toggle('is-select', selOn);
    document.body.classList.toggle('is-selecting', selOn);
    var msc = el('mbSelCount'); if (msc) msc.textContent = selected.size + ' selected';
    var msz = el('mbSelZip'), msd = el('mbSelDel'), mst = el('mbSelToggleLbl');
    if (msz) msz.disabled = selected.size === 0; if (msd) msd.disabled = selected.size === 0;
    var liveList = filtered().filter(function (j) { return !j.is_webrtc; });
    if (mst) mst.textContent = (liveList.length > 0 && selected.size >= liveList.length) ? 'Deselect all' : 'Select all';
    var smb = el('btnSelectMode');
    if (smb) { var smDis = !hasLive || connState !== 'live'; smb.classList.toggle('hidden', connState !== 'live'); smb.disabled = smDis; smb.classList.toggle('is-disabled', smDis); smb.setAttribute('aria-disabled', smDis ? 'true' : 'false'); }
    if (el('bulkN')) el('bulkN').textContent = selected.size + ' selected';
    var selJobs = all.filter(function (j) { return selected.has(j.id); });
    if (el('bPause')) el('bPause').disabled = !selJobs.some(function (j) { return groupOf(j) === 'active'; });
    if (el('bResume')) el('bResume').disabled = !selJobs.some(function (j) { return groupOf(j) === 'paused'; });
    ['bZip', 'bRemove'].forEach(function (id) { var b = el(id); if (b) b.disabled = selected.size === 0; });
    var base = 'queue-list' + (selOn ? ' selecting' : '');
    if (!all.length) {
      pager.classList.add('hidden');
      box.className = base;
      var isMob = !!(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone());
      var emptyKey = isMob ? 'empty-mob' : 'empty-desk';
      if (box.dataset.renderKey !== emptyKey) {
        box.dataset.renderKey = emptyKey;
        box.innerHTML = isMob
          ? '<div class="empty"><div class="empty-ico-circle">' + I('inbox', 24) + '</div><h3>No active transfers</h3><p>Tap + or Search above to begin.</p></div>'
          : '<div class="empty">' + ILL_WS + '<h3>Your workstation is clear</h3><p>Add a magnet link or .torrent file, or use the search button to find public torrents.</p></div>';
      }
      return;
    }
    var list = filtered();
    if (!list.length) {
      pager.classList.add('hidden');
      box.className = base;
      if (box.dataset.renderKey !== 'empty-filter') {
        box.dataset.renderKey = 'empty-filter';
        box.innerHTML = '<div class="empty"><h3>No matching transfers</h3><p>Try another filter, or clear the search box.</p></div>';
      }
      return;
    }
    box.className = base + ' list-card';
    var pages = Math.max(1, Math.ceil(list.length / PS)); if (page > pages) page = pages;
    var slice = list.slice((page - 1) * PS, page * PS);
    var grouped = tab === 'all' && QSORT === 'queue';
    var counts = Object.create(null); list.forEach(function (j) { var g = groupKey(j); counts[g] = (counts[g] || 0) + 1; });
    function syncPager() {
      if (list.length > PS) { pager.classList.remove('hidden'); el('qInfo').textContent = 'Page ' + page + ' of ' + pages; el('qPrev').disabled = page <= 1; el('qNext').disabled = page >= pages; }
      else pager.classList.add('hidden');
    }
    var sigParts = ['D:' + cardDetailLevel() + ':' + (S && S.show_saved_path_on_cards ? '1' : '0')], lastSigG = null;
    for (var si = 0; si < slice.length; si++) {
      var sj = slice[si];
      if (grouped) { var sg = groupKey(sj); if (sg !== lastSigG) { sigParts.push('G:' + sg + ':' + counts[sg]); lastSigG = sg; } }
      sigParts.push('J:' + sj.id + ':' + (sj.is_webrtc ? '1' : '0'));
    }
    var sig = sigParts.join('|');
    if (box.dataset.renderKey === sig) {
      var prevNodes = box.querySelectorAll('.job[data-id]');
      if (prevNodes.length === slice.length) { for (var ui = 0; ui < slice.length; ui++) patchJobRow(prevNodes[ui], slice[ui]); syncPager(); return; }
    }
    box.dataset.renderKey = sig;
    var html = '', lastG = null;
    slice.forEach(function (j) {
      if (grouped) {
        var g = groupKey(j);
        if (g !== lastG) { var gl = GROUPS.filter(function (x) { return x[0] === g; })[0]; html += '<div class="group-head">' + esc(gl ? gl[1] : g) + '<span class="n">' + counts[g] + '</span></div>'; lastG = g; }
      }
      html += jobRowHtml(j);
    });
    box.innerHTML = html; syncPager();
  }

  function setSelecting(on) { __qTapBusy = false; selecting = !!on; if (!selecting) { selected.clear(); lastSelId = null; } renderQueue(true); }
  window.__kyEnterSelect = function (id) { __qTapBusy = false; selecting = true; if (id) { selected.add(id); lastSelId = id; } renderQueue(true); };
  window.__kyExitSelect = function () { if (selecting) setSelecting(false); };
  if (el('mbSelClose')) el('mbSelClose').addEventListener('click', function () { setSelecting(false); });
  if (el('mbSelZip')) el('mbSelZip').addEventListener('click', function () { if (el('bZip')) el('bZip').click(); });
  if (el('mbSelDel')) el('mbSelDel').addEventListener('click', function () { if (el('bRemove')) el('bRemove').click(); });
  if (el('mbSelToggleAll')) el('mbSelToggleAll').addEventListener('click', function () {
    __qTapBusy = false;
    var live = filtered().filter(function (j) { return !j.is_webrtc; });
    if (live.length > 0 && selected.size >= live.length) { selected.clear(); lastSelId = null; }
    else { live.forEach(function (j) { selected.add(j.id); }); }
    renderQueue(true);
  });
  function toggleJobSel(id, shift) {
    __qTapBusy = false;
    var list = filtered().filter(function (j) { return !j.is_webrtc; });
    if (shift && lastSelId) {
      var ids = list.map(function (j) { return j.id; });
      var a = ids.indexOf(lastSelId), b = ids.indexOf(id);
      if (a > -1 && b > -1) {
        var lo = Math.min(a, b), hi = Math.max(a, b);
        for (var i = lo; i <= hi; i++) selected.add(ids[i]);
        lastSelId = id; renderQueue(true); return;
      }
    }
    if (selected.has(id)) selected.delete(id); else selected.add(id);
    lastSelId = id; renderQueue(true);
  }

  /* ---------- Transfer Actions & Simplified 7-Item Kebab Menu ---------- */
  function jobById(id) { return ((st && st.jobs) || []).filter(function (j) { return j.id === id; })[0]; }
  async function run(action, id, extra) {
    var j = jobById(id);
    if (j && j.is_webrtc) {
      var wr = loadWr();
      if (action === 'pause' || action === 'resume') {
        wr.forEach(function (x) { if (x.id === id) x.status = action === 'pause' ? 'paused' : 'webrtc'; });
        saveWr(wr);
        if (action === 'pause' && window.KyokoWebRTC) window.KyokoWebRTC.stop(jobHash(j));
      } else if (action === 'remove') {
        wr = wr.filter(function (x) { return x.id !== id; });
        saveWr(wr);
        if (window.KyokoWebRTC) window.KyokoWebRTC.stop(jobHash(j));
      }
      if (connState === 'offline') enterWebRtcFallback(); else poll();
      return { ok: true };
    }
    if (action === 'resume' && getEnginePref() === 'webtorrent') {
      toast('WebRTC mode is enabled — switch to Normal or Auto mode to resume local transfers', 'error');
      return { ok: false, webrtc_blocked: true };
    }
    __qTapBusy = false;
    var r = await act(action, Object.assign({ job_id: id }, extra || {}));
    __qTapBusy = false;
    if (r.state) apply(r.state);
    if (!r.ok && r.needs_malware_confirm && !(extra && extra.force_malware)) {
      var okMw = await dialog({
        title: 'Malware detected',
        text: (r.malware_reason || 'This transfer was flagged as potentially dangerous.') + ' Resume anyway? Only continue if you trust this source.',
        danger: true,
        confirm: 'Resume anyway'
      });
      if (!okMw) return { ok: false, cancelled: true };
      return run(action, id, Object.assign({}, extra || {}, { force_malware: true }));
    }
    if (!r.ok && r.needs_battery_confirm && !(extra && extra.force_battery)) {
      var okBat = await dialog({
        title: 'Low battery (' + r.battery_percent + '%)',
        text: 'Battery is at or below your ' + r.min_battery_percent + '% limit. Start anyway?',
        confirm: 'Start anyway'
      });
      if (!okBat) return { ok: false, cancelled: true };
      return run(action, id, Object.assign({}, extra || {}, { force_battery: true }));
    }
    if (!r.ok && r.error) toast(r.error, 'error');
    return r;
  }
  async function saveToDevice(ids, name) {
    toast('Preparing download\u2026');
    var r = await act('zip_items', { job_ids: ids, archive_name: name || 'kyoko_download.zip' });
    if (r.ok && r.url) { download(r.url, r.path, r.filename); toast('Saving ' + (r.filename || 'file'), 'success'); }
    else if (r.open_inspector) { toast(r.error, 'error'); openInspector(ids[0]); }
    else toast(r.error || 'No finished files found yet', 'error');
  }
  async function openFolder(id) {
    var r = await act('open_in_folder', { job_id: id });
    toast(r.ok ? (r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder) : (r.error || 'Could not open folder'), r.ok ? 'success' : 'error');
  }
  async function removeJob(id) {
    var j = jobById(id);
    if (j && j.is_webrtc) {
      var ok0 = await dialog({ title: 'Remove WebRTC item?', text: j.name, danger: true, confirm: 'Remove' });
      if (ok0) { await run('remove', id); toast('Removed', 'success'); }
      return;
    }
    var done = j && j.status === 'complete', del = !done;
    var ok = await dialog({
      title: 'Remove transfer?', text: j ? j.name : '', danger: true, confirm: 'Remove',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"' + (done ? '' : ' checked') + '><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Delete files from disk</span></label>',
      onConfirm: function (card) { var cb = card.querySelector('#rmFiles'); del = !!(cb && cb.checked); }
    });
    if (!ok) return;
    var r = await run('remove', id, { delete_files: del });
    if (r.ok) toast('Transfer removed', 'success');
  }
  function kebab(btn, id) {
    var j = jobById(id); if (!j) return;
    var h = jobHash(j), mag = jobMagnet(j);
    if (j.is_webrtc) {
      KMenu.open(btn, [
        { label: 'Send to local engine', icon: 'send-local', hidden: connState !== 'live', onClick: async function () {
          var wasWrMode = getEnginePref() === 'webtorrent';
          if (wasWrMode) {
            var sw = await act('update_settings', { settings: { torrent_engine_mode: 'normal' } });
            if (!sw || !sw.ok) { toast((sw && sw.error) || 'Could not switch to Normal engine', 'error'); return; }
            S.torrent_engine_mode = 'normal';
            if (K.settings) K.settings.torrent_engine_mode = 'normal';
            document.dispatchEvent(new CustomEvent('kyoko:engine-mode', { detail: { mode: 'normal' } }));
          }
          var r = await api('add', { text: mag || j.source || '', category: 'Default' });
          if (r.ok) {
            await run('remove', id);
            toast(wasWrMode ? 'Moved to local engine · Switched to Normal mode' : 'Moved to local engine queue', 'success');
            poll();
          } else {
            toast((r && r.error) || 'Could not send to local engine', 'error');
          }
        } },
        { label: 'Copy magnet', icon: 'torrent', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !mag && !h, onClick: function () { openQrModal(j.name, mag, h); } },
        { sep: true },
        { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
      ]);
      return;
    }
    var canSave = S.show_save_to_device_btn !== 'never' && (j.status === 'complete' || (j.files && j.files.length));
    KMenu.open(btn, [
      { label: 'Transfer details', icon: 'sliders-horizontal', onClick: function () { openInspector(id); } },
      { label: 'Open folder', icon: 'folder', hidden: !!(K.inColab), onClick: function () { openFolder(id); } },
      { label: 'Save to device', icon: 'download', hidden: !canSave, onClick: function () { saveToDevice([id], 'kyoko_' + id + '.zip'); } },
      { label: j.status === 'seeding' ? 'Stop seeding' : 'Start seeding', icon: j.status === 'seeding' ? 'pause' : 'sprout', hidden: !(j.status === 'complete' || j.status === 'seeding'), onClick: async function () { var rs = await run('toggle_job_seed', id, { enable: j.status !== 'seeding' }); if (rs.ok) toast(rs.seeding ? (rs.hours ? 'Seeding for ' + rs.hours + 'h' : 'Seeding started') : 'Seeding stopped', 'success'); } },
      { sep: true },
      { label: 'Copy magnet', icon: 'torrent', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename transfer', label: 'Name', value: j.name, maxlength: 180 }); if (n) { var r = await run('rename', id, { name: n }); if (r.ok) toast('Renamed', 'success'); } } },
      { sep: true },
      { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
    ]);
  }
"""

DASH_JS_SEARCH = r"""
  var SHIST_KEY = 'kyoko_search_hist_v1', SHIST_MAX = 8;
  function searchHistAllowed() {
    return window.kyokoConsentAllows ? window.kyokoConsentAllows('searchHistory') : true;
  }
  function loadSHist() {
    if (!searchHistAllowed()) return [];
    try {
      var raw = JSON.parse(localStorage.getItem(SHIST_KEY) || '[]');
      return Array.isArray(raw) ? raw.filter(function (s) { return typeof s === 'string' && s.trim().length >= 2; }) : [];
    } catch (e) { return []; }
  }
  function saveSHist(list) {
    try {
      if (!searchHistAllowed()) { localStorage.removeItem(SHIST_KEY); return; }
      localStorage.setItem(SHIST_KEY, JSON.stringify((list || []).slice(0, SHIST_MAX)));
    } catch (e) {}
  }
  function commitSHist(query) {
    if (!searchHistAllowed()) return;
    var clean = String(query || '').trim();
    if (clean.length < 2) return;
    var low = clean.toLowerCase();
    saveSHist([clean].concat(loadSHist().filter(function (item) { return item.toLowerCase() !== low; })).slice(0, 5));
    renderSHist();
  }
  function removeSHistItem(query) {
    var low = String(query || '').trim().toLowerCase();
    saveSHist(loadSHist().filter(function (item) { return item.toLowerCase() !== low; }));
    renderSHist();
  }
  function clearAllSHist() {
    try {
      localStorage.removeItem(SHIST_KEY);
      localStorage.removeItem(SCACHE_KEY);
    } catch (e) {}
    sMemPages = Object.create(null);
    renderSHist();
  }

  /* ---------- Stale-while-revalidate search cache (localStorage, 24h TTL, 25 entries, honours cookie choices) ---------- */
  var SCACHE_KEY = 'kyoko_search_cache_v1', SCACHE_TTL = 24 * 3600 * 1000, SCACHE_FRESH = 5 * 60 * 1000, SCACHE_MAX = 25;
  function cacheAllowed() {
    return window.kyokoConsentAllows ? window.kyokoConsentAllows('searchHistory') : true;
  }
  function loadSCache() {
    try { var o = JSON.parse(localStorage.getItem(SCACHE_KEY) || '{}'); return (o && typeof o === 'object' && !Array.isArray(o)) ? Object.assign(Object.create(null), o) : Object.create(null); } catch (e) { return Object.create(null); }
  }
  function saveSCache(o) {
    try {
      if (!cacheAllowed()) { localStorage.removeItem(SCACHE_KEY); return; }
      localStorage.setItem(SCACHE_KEY, JSON.stringify(o));
    } catch (e) {
      try { localStorage.removeItem(SCACHE_KEY); } catch (e2) {}
    }
  }
  function sCacheKey(q, src, sort, minSeeds, pg) { return [q.toLowerCase(), src, sort, minSeeds, pg].join('|'); }
  function getSCache(key) {
    if (!cacheAllowed()) return null;
    var map = loadSCache();
    var e = Object.prototype.hasOwnProperty.call(map, key) ? map[key] : null;
    if (!e || !e.t) return null;
    var age = Date.now() - e.t; if (age > SCACHE_TTL) return null;
    return { data: e.d, age: age, fresh: age < SCACHE_FRESH };
  }
  function putSCache(key, data) {
    if (!cacheAllowed() || !data || !data.ok) return;
    var o = loadSCache(), keys = Object.keys(o);
    o[key] = { t: Date.now(), q: key.split('|')[0], d: { ok: true, results: (data.results || []).slice(0, 24), page: data.page, total: data.total, total_pages: data.total_pages, loaded_pages: data.loaded_pages || data.total_pages, more_available: !!data.more_available, has_more: !!data.has_more } };
    keys = Object.keys(o);
    if (keys.length > SCACHE_MAX) {
      keys.sort(function (a, b) { return o[a].t - o[b].t; }).slice(0, keys.length - SCACHE_MAX).forEach(function (k) { delete o[k]; });
    }
    saveSCache(o);
  }
  function clearSCache() { try { localStorage.removeItem(SCACHE_KEY); } catch (e) {} }
  var SVIEW_KEY = 'kyoko_session_viewed_v1:' + String((K && K.sessionId) || 'local');
  function loadSessionViewed() {
    try { var arr = JSON.parse(sessionStorage.getItem(SVIEW_KEY) || '[]'); return Array.isArray(arr) ? arr : []; } catch (e) { return []; }
  }
  function saveSessionViewed(list) {
    try { sessionStorage.setItem(SVIEW_KEY, JSON.stringify((list || []).slice(0, 5))); } catch (e) {}
  }
  function _itemDedupeKey(it) {
    var h = extractInfoHash((it && (it.info_hash || it.magnet)) || '');
    if (h) return h;
    return String((it && (it.magnet || it.name)) || '');
  }
  function recordSessionViewed(items) {
    if (!Array.isArray(items) || !items.length) return;
    var cur = loadSessionViewed(), merged = [], seen = Object.create(null);
    items.concat(cur).forEach(function (it) {
      if (!it || typeof it !== 'object') return;
      var k = _itemDedupeKey(it);
      if (!k || Object.prototype.hasOwnProperty.call(seen, k) || merged.length >= 5) return;
      seen[k] = 1; merged.push(it);
    });
    saveSessionViewed(merged);
  }
  function recentViewed() {
    return loadSessionViewed();
  }
  function ageLabel(ms) { var m = Math.round(ms / 60000); return m < 1 ? 'just now' : (m < 60 ? m + ' min ago' : Math.round(m / 60) + ' h ago'); }
  function renderSHist() {
    var wrap = el('sHistWrap'), box = el('sHistChips');
    if (!wrap || !box) return;
    if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) { wrap.hidden = true; box.innerHTML = ''; return; }
    var arr = loadSHist().slice(0, 5);
    wrap.hidden = !arr.length;
    box.innerHTML = arr.map(function (q) {
      return '<div class="shist-chip" role="listitem">' +
        '<button type="button" class="shist-query" data-shist="' + esc(q) + '">' + esc(q) + '</button>' +
        '<button type="button" class="shist-del" data-shist-del="' + esc(q) + '" aria-label="Remove ' + esc(q) + ' from search history">' + I('x', 12) + '</button></div>';
    }).join('');
  }

  /* ---------- Drawers & Search ---------- */
  var searchSnapCtrl = null;
  function ensureSearchSnap() {
    var sd = el('searchDrawer');
    if (!sd || searchSnapCtrl || !(window.KYOKO_UI && KYOKO_UI.attachSnapSheet)) return searchSnapCtrl;
    searchSnapCtrl = KYOKO_UI.attachSnapSheet(sd, [el('searchDragZone'), el('searchHead')], sd.querySelector('.drawer-body'), {
      onClose: function () { closeDrawers(false, true); }
    });
    var inp = el('sInput');
    if (inp) {
      inp.addEventListener('focus', function () {
        if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone() && searchSnapCtrl && searchSnapCtrl.getMode() !== 'full') {
          searchSnapCtrl.snapTo('full', true);
        }
      });
    }
    return searchSnapCtrl;
  }
  function showDrawer(which, title, html) {
    var d = el(which), bg = el('drawerBg'); if (!d) return;
    d.classList.add('open'); d.setAttribute('data-open', 'true');
    if (bg) { bg.classList.add('open'); bg.setAttribute('data-open', 'true'); }
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    if (isMob) {
      document.body.classList.add('sheet-open');
      if (which === 'searchDrawer') {
        var ctrl = ensureSearchSnap();
        if (ctrl) ctrl.open('half');
      } else {
        KYOKO_UI.promoteSheet(d, 320);
      }
      KYOKO_UI.pushLayer('drawer', function () { closeDrawers(true); });
    }
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers(fromPop, alreadySnapped) {
    var wasOpen = false;
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    var sd = el('searchDrawer');
    if (isMob && !alreadySnapped && sd && sd.getAttribute('data-open') === 'true' && searchSnapCtrl && searchSnapCtrl.getMode() !== 'closed') {
      searchSnapCtrl.snapTo('closed', false);
      return;
    }
    $$('.drawer').forEach(function (d) {
      if (d.getAttribute('data-open') === 'true') { wasOpen = true; if (window.KYOKO_UI && KYOKO_UI.promoteSheet) KYOKO_UI.promoteSheet(d, 220); }
      d.classList.remove('open'); d.setAttribute('data-open', 'false');
      if (!isMob || d.id !== 'searchDrawer') d.style.transform = '';
    });
    var bg = el('drawerBg'); if (bg) { bg.classList.remove('open'); bg.setAttribute('data-open', 'false'); }
    if (isMob) document.body.classList.remove('sheet-open');
    if (wasOpen && fromPop !== true && window.KYOKO_UI && KYOKO_UI.popLayer) KYOKO_UI.popLayer('drawer');
  }
  window.__escStack.push(function () {
    var bg = el('drawerBg');
    if (bg && (bg.classList.contains('open') || bg.getAttribute('data-open') === 'true')) { closeDrawers(); return true; }
    if (selecting) { setSelecting(false); return true; }
    return false;
  });

  var sPage = 1, sSeq = 0, searchItems = [], added = Object.create(null), sMemPages = Object.create(null), sPrefetching = Object.create(null);
  function sQueryBaseKey(q, src, sort, minSeeds) { return [q.toLowerCase(), src, sort, minSeeds].join('|'); }
  function getMemPage(baseKey, pg) {
    var bucket = Object.prototype.hasOwnProperty.call(sMemPages, baseKey) ? sMemPages[baseKey] : null;
    if (!bucket || !bucket.pages || !bucket.pages[pg]) return null;
    var pgData = bucket.pages[pg];
    return {
      data: Object.assign({}, pgData, {
        total: Math.max(Number(pgData.total || 0), Number(bucket.total || 0)),
        total_pages: Math.max(Number(pgData.total_pages || 1), Number(bucket.total_pages || 1)),
        loaded_pages: Math.max(Number(pgData.loaded_pages || 1), Number(bucket.loaded_pages || 1)),
        more_available: !!bucket.more_available,
        has_more: (pg < Math.max(Number(pgData.total_pages || 1), Number(bucket.total_pages || 1))) || !!bucket.more_available
      }),
      age: Math.max(0, Date.now() - (bucket.ts || Date.now())),
      fresh: true
    };
  }
  function putMemPage(baseKey, pg, data) {
    if (!data || !data.ok) return;
    var bucket = Object.prototype.hasOwnProperty.call(sMemPages, baseKey) ? sMemPages[baseKey] : null;
    if (!bucket) { bucket = { ts: Date.now(), pages: Object.create(null), total: 0, total_pages: 1, loaded_pages: 1, more_available: false }; sMemPages[baseKey] = bucket; }
    bucket.ts = bucket.ts || Date.now();
    bucket.total = Math.max(bucket.total || 0, Number(data.total || 0));
    bucket.total_pages = Math.max(bucket.total_pages || 1, Number(data.total_pages || 1));
    bucket.loaded_pages = Math.max(bucket.loaded_pages || 1, Number(data.loaded_pages || data.total_pages || 1));
    bucket.more_available = !!data.more_available;
    bucket.pages[pg] = {
      ok: true,
      results: (data.results || []).slice(0, 40),
      page: pg,
      total: bucket.total,
      total_pages: bucket.total_pages,
      loaded_pages: bucket.loaded_pages,
      more_available: bucket.more_available,
      has_more: !!data.has_more
    };
  }
  function openSearch() {
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    if (isMob && el('sInput')) el('sInput').value = '';
    if (el('sClearBtn')) el('sClearBtn').hidden = !(el('sInput') && el('sInput').value.length > 0);
    showDrawer('searchDrawer');
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      renderSHist(); buildSourceMenu();
      if (!(el('sInput') && el('sInput').value.trim())) runSearch(0, { recordHistory: false });
    }); });
    if (!isMob) setTimeout(function () { if (el('sInput') && window.safeFocus) safeFocus(el('sInput')); }, 340);
  }
  function setSearchBusy(on) { if (el('sPrev')) el('sPrev').disabled = !!on || sPage <= 1; if (el('sNext') && on) el('sNext').disabled = true; }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = _itemDedupeKey(it), done = !!added[key];
    var meta = [it.size ? fmtBytes(it.size) : '--', (it.seeders || 0) + ' seeds', (it.leechers || 0) + ' peers', it.source || 'Web'].map(esc).join(' \u00b7 ');
    return '<div class="sr-item"><div class="sr-row"><div class="grow" style="min-width:0"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-meta">' + meta + '</div></div><div class="sr-acts">' +
      (it.magnet ? '<button class="icon-btn sm" type="button" data-sr-copy="' + esc(it.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('torrent', 14) + '</button>' : '') +
      '<button class="btn sm ' + (done ? '' : 'btn-primary') + '" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button></div></div></div>';
  }
  function syncSourceDropdown() {
    var sel = el('sSource'); if (!sel) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || (S && S.custom_search_urls) || [];
    var opts = [['all', 'All sources'], ['apibay', 'APIBay'], ['archive', 'Internet Archive'], ['yts', 'YTS Movies'], ['torrentscsv', 'Torrents-CSV'], ['nyaa', 'Nyaa'], ['solidtorrents', 'SolidTorrents'], ['knaben', 'Knaben'], ['bitsearch', 'BitSearch'], ['eztv', 'EZTV'], ['subsplease', 'SubsPlease'], ['tokyotosho', 'TokyoTosho'], ['distrowatch', 'DistroWatch'], ['linuxtracker', 'LinuxTracker']];
    list.forEach(function (c) { opts.push(['custom:' + c.url, 'Custom: ' + c.name]); });
    setOptions(sel, opts, (S && S.search_source_default) || 'all');
    buildSourceMenu();
  }
  function buildSourceMenu() {
    var sel = el('sSource'), menu = el('sSourceMenu'); if (!sel || !menu) return;
    var cur = sel.value || 'all', label = 'All sources';
    menu.innerHTML = Array.prototype.map.call(sel.options, function (o) {
      var on = o.value === cur; if (on) label = o.textContent;
      return '<button type="button" class="ky-dd-opt' + (on ? ' is-active' : '') + '" role="option" aria-selected="' + on + '" data-src-val="' + esc(o.value) + '"><span>' + esc(o.textContent) + '</span><span class="ky-dd-check">' + I('check', 16) + '</span></button>';
    }).join('');
    if (el('sSourceLabel')) el('sSourceLabel').textContent = label;
  }
  function syncStatusBar(text, cachedAge, busy) {
    var bar = el('sStatusBar'), stEl = el('sStatus'), dot = el('sStatusDot'), pill = el('sCachePill'), btn = el('sRefreshCacheBtn');
    if (stEl) stEl.textContent = text || '';
    if (!bar) return;
    var showBar = !!(text || cachedAge != null || busy);
    bar.classList.toggle('hidden', !showBar);
    if (dot) {
      dot.classList.toggle('is-busy', !!busy);
      dot.classList.toggle('is-cached', !busy && cachedAge != null);
    }
    var showCache = !busy && cachedAge != null;
    if (pill) {
      pill.classList.toggle('hidden', !showCache);
      if (showCache) pill.textContent = 'Cached · ' + ageLabel(cachedAge);
    }
    if (btn) {
      btn.classList.toggle('hidden', !showCache);
      btn.classList.remove('is-spinning');
      if (showCache) btn.title = 'Cached ' + ageLabel(cachedAge) + ' — click to fetch live results';
    }
  }
  function syncCacheBtn(cachedAge) { syncStatusBar(el('sStatus') ? el('sStatus').textContent : '', cachedAge, false); }
  async function runSearch(p, opts) {
    var q = el('sInput') ? el('sInput').value.trim() : '', box = el('sResults'), pager = el('sPager');
    var src = el('sSource') ? el('sSource').value : 'all', sort = getActiveSearchSort(), seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) {
      setSearchBusy(false); syncStatusBar('', null, false); searchItems = [];
      var rv = cacheAllowed() ? recentViewed() : [];
      if (rv.length) { searchItems = rv; box.innerHTML = '<div class="sr-sec-label">Recently viewed</div>' + rv.map(resultHtml).join(''); }
      else box.innerHTML = '<div class="empty">' + I('search', 28) + '<h3>Search public indexes</h3><p>Type a query and press Enter.</p></div>';
      pager.classList.add('hidden'); return;
    }
    if (opts && opts.recordHistory && q) commitSHist(q);
    if (src.indexOf('custom:') === 0) { el('sUrl').value = src.slice(7); return runCustom(); }
    var reqPage = Math.max(1, Number(p) || 1); sPage = reqPage;
    var sMode = (el('sSeedersMode') && el('sSeedersMode').value) || 'auto';
    var minSeeds = 0;
    var maxSeeds = 0;
    var isWrSearch = (getEnginePref() === 'webtorrent' || connState === 'offline');
    var seedCacheTag = (isWrSearch ? 'webrtc:' : 'normal:') + sMode;
    var baseKey = sQueryBaseKey(q, src, sort, seedCacheTag);
    var ck = sCacheKey(q, src, sort, seedCacheTag, reqPage);
    if (opts && opts.force) { delete sMemPages[baseKey]; }
    var memHit = (opts && opts.force) ? null : getMemPage(baseKey, reqPage);
    var hit = memHit || ((opts && opts.force) ? null : getSCache(ck));
    function adaptWebRtcSearchResults(items) {
      return (items || []).reduce(function (acc, it) {
        if (!it) return acc;
        var raw = String(it.magnet || '').trim();
        var ih = String(it.info_hash || extractInfoHash(raw) || '').trim().toLowerCase();
        if (!/^magnet:/i.test(raw) && !/^[a-f0-9]{40}$/i.test(ih)) return acc;
        var mag = /^magnet:/i.test(raw) ? raw : buildMagnet(ih, it.name || 'Torrent');
        WR_TRACKERS.forEach(function (tr) {
          var encTr = encodeURIComponent(tr);
          if (mag.indexOf(encTr) === -1 && mag.indexOf(tr) === -1) mag += '&tr=' + encTr;
        });
        acc.push(Object.assign({}, it, { magnet: mag, info_hash: ih || it.info_hash || '', webrtc_ready: true }));
        return acc;
      }, []);
    }
    function paint(r, cachedAge) {
      var rawItems = r.results || [];
      searchItems = isWrSearch ? adaptWebRtcSearchResults(rawItems) : rawItems;
      if (searchItems.length) recordSessionViewed(searchItems.slice(0, 5));
      sPage = Math.max(1, Number(r.page || reqPage || 1));
      var totalPages = Math.max(1, Number(r.loaded_pages || r.total_pages || 1)), moreAvail = !!r.more_available;
      var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
      var cnt = r.total || searchItems.length;
      var loadedTxt = (isWrSearch ? 'WebRTC · ' : '') + cnt + (cnt === 1 ? ' result' : ' results') + (moreAvail ? ' · more available' : '');
      syncStatusBar(loadedTxt, cachedAge, false);
      box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No results found</h3></div>';
      box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap');
      if (totalPages > 1 || moreAvail) {
        pager.classList.remove('hidden');
        el('sInfo').textContent = (isMobP ? (sPage + ' / ' + totalPages) : ('Page ' + sPage + ' of ' + totalPages)) + (moreAvail ? '+' : '');
        el('sPrev').disabled = sPage <= 1;
        el('sNext').disabled = !(sPage < totalPages || moreAvail || r.has_more);
      } else {
        pager.classList.add('hidden');
      }
      var db = el('searchDrawer').querySelector('.drawer-body'); if (db) db.scrollTop = 0;
    }
    function prefetchNextPage(curPg, resData) {
      if (!resData || !resData.ok || navigator.onLine === false) return;
      var tp = Math.max(1, Number(resData.loaded_pages || resData.total_pages || 1));
      var more = !!(resData.more_available || resData.has_more || curPg < tp);
      if (!more) return;
      var nextPg = curPg + 1;
      if (getMemPage(baseKey, nextPg)) return;
      var pKey = baseKey + '#' + nextPg;
      if (sPrefetching[pKey]) return;
      sPrefetching[pKey] = true;
      act('search', { query: q, source: src, sort_by: sort, page: nextPg, page_size: 12, seeders_mode: sMode, min_seeders: minSeeds, max_seeders: maxSeeds, no_cache: false }).then(function (nr) {
        delete sPrefetching[pKey];
        if (!nr || !nr.ok) return;
        var np = Math.max(1, Number(nr.page || nextPg));
        if (np === nextPg) {
          putMemPage(baseKey, np, nr);
          putSCache(sCacheKey(q, src, sort, seedCacheTag, np), nr);
        }
        if (seq === sSeq && sPage === curPg) {
          var b = Object.prototype.hasOwnProperty.call(sMemPages, baseKey) ? sMemPages[baseKey] : null;
          if (b) {
            var ntp = Math.max(1, Number(b.loaded_pages || b.total_pages || 1));
            var nMore = !!(b.more_available && (b.total || 0) > 0);
            var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
            if ((b.total || 0) > 0 && (ntp > 1 || nMore)) {
              pager.classList.remove('hidden');
              if (el('sInfo')) el('sInfo').textContent = (isMobP ? (sPage + ' / ' + ntp) : ('Page ' + sPage + ' of ' + ntp)) + (nMore ? '+' : '');
              if (el('sNext')) el('sNext').disabled = !(sPage < ntp || nMore);
            }
          }
        }
      }).catch(function () { delete sPrefetching[pKey]; });
    }
    if (hit && (!hit.data.page || Number(hit.data.page) === reqPage)) {
      if (!memHit) putMemPage(baseKey, reqPage, hit.data);
      paint(hit.data, hit.age);
      if (hit.fresh) { prefetchNextPage(reqPage, hit.data); return; }
      setSearchBusy(true); /* stale: keep showing it, revalidate in the background */
    } else {
      setSearchBusy(true);
      syncStatusBar(reqPage > 1 ? ('Loading page ' + reqPage + '...') : 'Searching indexes...', null, true);
      box.innerHTML = skelHtml();
      if (reqPage <= 1) pager.classList.add('hidden');
    }
    var r = await act('search', { query: q, source: src, sort_by: sort, page: reqPage, page_size: 12, seeders_mode: sMode, min_seeders: minSeeds, max_seeders: maxSeeds, no_cache: !!(opts && opts.force) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { if (hit) return; syncStatusBar('', null, false); searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    var actualPage = Math.max(1, Number(r.page || reqPage));
    if (reqPage > 1 && actualPage < reqPage && !r.more_available) toast('All sources loaded', 'info');
    putMemPage(baseKey, actualPage, r);
    putSCache(sCacheKey(q, src, sort, seedCacheTag, actualPage), r);
    paint(r, null);
    prefetchNextPage(actualPage, r);
  }
  function renderSources() {
    syncSourceDropdown();
    var box = el('sSaved'); if (!box) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || [];
    box.innerHTML = list.map(function (c) {
      return '<span class="chip" title="' + esc(c.url) + '" data-use-src="' + esc(c.url) + '">' + I('globe', 13) + esc(c.name) + '<button type="button" class="shist-del" data-rm-src="' + esc(c.id) + '" aria-label="Remove">' + I('x', 12) + '</button></span>';
    }).join('');
  }
  async function runCustom() {
    var url = el('sUrl').value.trim(), q = el('sInput').value.trim();
    if (!url) { toast('Enter a URL or RSS feed first', 'error'); safeFocus(el('sUrl')); return; }
    var seq = ++sSeq; setSearchBusy(true); syncCacheBtn(null);
    el('sResults').innerHTML = skelHtml(); el('sPager').classList.add('hidden'); syncStatusBar('Fetching custom URL...', null, true);
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    var r = await act('search_custom_url', { url: url, query: q, save_source: isMob ? true : !!(el('sSave') && el('sSave').checked) });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    if (searchItems.length) recordSessionViewed(searchItems.slice(0, 5));
    syncStatusBar(searchItems.length + (searchItems.length === 1 ? ' result' : ' results') + ' from custom URL', null, false);
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No torrents found at that URL</h3></div>';
    if (!isMob && el('sSave') && el('sSave').checked) toast('Custom source saved', 'success');
  }

"""

DASH_JS_DRAWERS = r"""
  /* ---------- One-Liner Composer (reads Sequential/Paused/WebRTC defaults from Settings) ---------- */
  var MAX_TORRENT_BYTES = 10 * 1024 * 1024;
  function addWebRtcItems(text) {
    var parts = String(text || '').split(/[\r\n]+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!parts.length) return { ok: false, error: 'Nothing to add' };
    var wr = loadWr();
    parts.forEach(function (p) {
      var m = p.match(/dn=([^&]+)/i), h = extractInfoHash(p);
      var nm = m ? safeDecode(m[1].replace(/\+/g, ' ')) : (h ? ('Torrent ' + h.slice(0, 12)) : p.slice(0, 64));
      var mag = /^magnet:/i.test(p) ? p : buildMagnet(h, nm);
      wr.unshift({ id: 'wr_' + _randId(10), name: nm, status: S.start_paused ? 'paused' : 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0, peers: 0, seeders: 0, is_webrtc: true, source: p, info_hash: h, magnet: mag });
    });
    saveWr(wr); announceActiveWr(wr);
    if (connState === 'offline') enterWebRtcFallback(); else poll();
    toast('Queued ' + parts.length + ' item(s) in WebRTC Hub', 'success');
    return { ok: true, added: parts.length };
  }
  async function addText(text, extra) {
    var pref = getEnginePref(), useWr = (pref === 'webtorrent');
    if (pref === 'webtorrent') return addWebRtcItems(text);
    if (connState === 'offline') {
      if (pref === 'normal') { toast('Local terminal engine is offline (Normal mode)', 'error'); return { ok: false }; }
      return addWebRtcItems(text);
    }
    var r = await api('add', Object.assign({ text: text, category: 'Default', start_paused: !!S.start_paused }, extra || {}));
    if (r.offline) {
      if (pref === 'normal') { toast('Local terminal engine is offline', 'error'); return r; }
      return addWebRtcItems(text);
    }
    if (r.state) apply(r.state);
    if (r.ok) {
      if (S.sequential && st && !st.sequential) await act('set_sequential', { enabled: true });
      toast('Added ' + (r.added || 1) + ' transfer(s)' + (r.warning ? ' \u2014 ' + r.warning : ''), 'success');
    } else toast(r.error || 'Could not add transfer', 'error');
    return r;
  }
  function syncComposerBtn() { var inp = el('magnetInput'), btn = el('btnAddTransfer'); if (inp && btn) btn.disabled = !inp.value.trim(); }
  async function addFromBox() {
    var inp = el('magnetInput'); if (!inp) return;
    var t = inp.value.trim(); if (!t) { inp.focus(); return; }
    var r = await addText(t);
    if (r.ok) { inp.value = ''; syncComposerBtn(); }
  }
  async function importFiles(files) {
    files = Array.prototype.filter.call(files || [], function (f) { return /\.torrent$/i.test(f.name); });
    if (!files.length) { toast('Choose one or more .torrent files', 'error'); return; }
    var oversized = files.filter(function (f) { return Number(f.size || 0) > MAX_TORRENT_BYTES; });
    if (oversized.length) { toast('Skipped .torrent file(s) over 10 MB', 'error'); }
    files = files.filter(function (f) { return Number(f.size || 0) <= MAX_TORRENT_BYTES; });
    if (!files.length) return;
    if (connState === 'offline' || getEnginePref() === 'webtorrent') {
      var wr = loadWr();
      files.forEach(function (f) {
        var wrItem = { id: 'wr_' + _randId(10), name: f.name, status: 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: f.size, dl_speed: 0, ul_speed: 0, peers: 0, seeders: 0, is_webrtc: true, note: 'Starting WebRTC\u2026' };
        wr.unshift(wrItem);
        if (window.KyokoWebRTC && typeof window.KyokoWebRTC.addTorrentFile === 'function') {
          window.KyokoWebRTC.addTorrentFile(f, wrItem, _persistWrUpdate);
        }
      });
      saveWr(wr); if (connState === 'offline') enterWebRtcFallback(); else poll();
      toast('Queued ' + files.length + ' .torrent file(s) in WebRTC Hub', 'success'); return;
    }
    var ups = [];
    for (var i = 0; i < files.length; i++) {
      var b64 = await new Promise(function (res) { var fr = new FileReader(); fr.onerror = function () { res(''); }; fr.onload = function () { res(String(fr.result || '').split(',')[1] || ''); }; fr.readAsDataURL(files[i]); });
      if (b64) ups.push({ name: files[i].name, b64: b64 });
    }
    if (!ups.length) { toast('Could not read .torrent file(s)', 'error'); return; }
    var r = await api('add', { files: ups, category: 'Default', start_paused: !!S.start_paused });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- Tabbed Inspect Slide-Over Drawer (Hosts the 8 Relocated Power Actions) ---------- */
  var inspId = null, inspSeq = 0, inspFiles = [], inspInitSel = {}, inspTr = [], inspTab = 'overview', inspData = null, inspScan = null;
  function isPhoneInsp() { return !!(window.matchMedia && window.matchMedia('(max-width: 899px)').matches); }
  function syncInspHead() {
    var head = el('insp') && el('insp').querySelector('.drawer-head'); if (!head) return;
    var titleEl = head.querySelector('.drawer-title span');
    var backBtn = el('inspBackBtn');
    var mob = isPhoneInsp(), isSub = mob && inspTab !== 'menu';
    if (isSub && !backBtn) {
      backBtn = document.createElement('button'); backBtn.type = 'button'; backBtn.id = 'inspBackBtn';
      backBtn.className = 'icon-btn insp-back-btn'; backBtn.setAttribute('data-iback', '1'); backBtn.setAttribute('aria-label', 'Back');
      backBtn.innerHTML = I('arrow-left', 18); head.insertBefore(backBtn, head.firstChild);
    } else if (!isSub && backBtn) backBtn.remove();
    var subNames = { overview: 'Overview', files: 'Files (' + inspFiles.length + ')', trackers: 'Peers & Trackers', actions: 'Actions & Safety' };
    if (titleEl) titleEl.textContent = isSub ? (subNames[inspTab] || 'Transfer details') : ((inspData && inspData.name) || 'Transfer details');
  }
  async function openInspector(id) {
    var d = el('insp'), seq = ++inspSeq;
    inspId = id; inspTab = isPhoneInsp() ? 'menu' : 'overview'; inspScan = null; inspInitSel = {};
    if (d && isPhoneInsp()) {
      d.setAttribute('data-insp-mode', 'menu');
      if (window.KYOKO_UI && KYOKO_UI.attachInspectSheet) KYOKO_UI.attachInspectSheet(d, function () { closeDrawers(false); });
    }
    showDrawer('insp', 'Transfer details', skelHtml());
    var r = await act('get_details', { job_id: id });
    if (seq !== inspSeq || inspId !== id) return;
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    inspData = r; inspFiles = r.files || []; inspTr = r.trackers || [];
    inspFiles.forEach(function (f) { inspInitSel[String(f.index)] = !!f.selected; });
    renderInspBody();
  }
  window.openInspect = openInspector;

  function renderInspBody() {
    var r = inspData || {}, j = jobById(inspId) || {}, mob = isPhoneInsp();
    var h = jobHash(j) || r.info_hash || '', mag = jobMagnet(j) || r.magnet || '', dir = r.job_dir || j.job_dir || '';
    syncInspHead();
    var inspEl = el('insp');
    if (inspEl && mob) inspEl.setAttribute('data-insp-mode', inspTab === 'menu' ? 'menu' : 'detail');
    var tabDefs = [['overview', 'Overview', 'info'], ['files', 'Files (' + inspFiles.length + ')', 'folder'], ['trackers', 'Peers & Trackers', 'radio-tower'], ['actions', 'Actions & Safety', 'sliders-horizontal']];
    var tabs = mob ? '' : ('<div class="insp-tabs">' + tabDefs.map(function (t) {
      return '<button type="button" class="insp-tab' + (inspTab === t[0] ? ' active' : '') + '" data-itab="' + t[0] + '">' + t[1] + '</button>';
    }).join('') + '</div>');
    var content = '';
    if (mob && inspTab === 'menu') {
      content = '<div class="insp-menu-list">' + tabDefs.map(function (t) {
        return '<button type="button" class="insp-menu-row" data-itab="' + t[0] + '">' +
          '<span class="insp-menu-ico">' + I(t[2], 19) + '</span>' +
          '<span class="insp-menu-lbl">' + t[1] + '</span>' +
          '<span class="insp-menu-chev">' + I('chevron-right', 16) + '</span></button>';
      }).join('') + '</div>';
    } else if (inspTab === 'overview') {
      var stLabel = (STATUS[j.status || r.status] && STATUS[j.status || r.status][0]) || j.status || r.status || 'Queued';
      var topCards = mob
        ? '<div class="insp-stats-grid">' +
            '<div class="insp-stat"><div class="insp-stat-k">Status</div><div class="insp-stat-v">' + esc(stLabel) + '</div><div class="insp-stat-s">' + esc(j.category || 'Default') + '</div></div>' +
            '<div class="insp-stat"><div class="insp-stat-k">Progress</div><div class="insp-stat-v mono">' + Number(j.pct || 0).toFixed(1) + '%</div><div class="insp-stat-s mono">' + fmtBytes(j.done_bytes) + ' / ' + fmtBytes(j.total_bytes) + '</div></div>' +
            '<div class="insp-stat"><div class="insp-stat-k">Speed</div><div class="insp-stat-v mono">\u2193 ' + fmtRate(j.dl_speed) + '</div><div class="insp-stat-s mono">\u2191 ' + fmtRate(j.ul_speed) + '</div></div>' +
            '<div class="insp-stat"><div class="insp-stat-k">Peers</div><div class="insp-stat-v mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + '</div><div class="insp-stat-s">ETA ' + fmtEta(j.eta) + '</div></div>' +
          '</div>'
        : '<div class="insp-row"><span>Status</span><span class="badge">' + esc(stLabel) + '</span></div>' +
          '<div class="insp-row"><span>Size &amp; progress</span><span class="mono">' + fmtBytes(j.done_bytes) + ' / ' + fmtBytes(j.total_bytes) + ' (' + Number(j.pct || 0).toFixed(1) + '%)</span></div>' +
          '<div class="insp-row"><span>Speed</span><span class="mono">\u2193 ' + fmtRate(j.dl_speed) + ' \u00b7 \u2191 ' + fmtRate(j.ul_speed) + '</span></div>' +
          '<div class="insp-row"><span>Seeders / peers</span><span class="mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + ' \u00b7 ETA ' + fmtEta(j.eta) + '</span></div>';
      content = topCards + '<div class="insp-pane">' +
        '<div class="insp-row"><span>Folder</span><span class="insp-val-wrap"><span class="mono insp-val-trunc" title="' + esc(dir) + '">' + esc(dir || '--') + '</span>' +
          (dir ? '<button class="icon-btn sm" type="button" data-copy="' + esc(dir) + '" title="Copy folder path" aria-label="Copy folder path">' + I('copy', 14) + '</button>' : '') + '</span></div>' +
        (h ? '<div class="insp-row"><span>Infohash</span><span class="insp-val-wrap"><span class="mono insp-val-trunc" title="' + esc(h) + '">' + esc(h) + '</span><button class="icon-btn sm" type="button" data-copy="' + esc(h) + '" title="Copy Infohash" aria-label="Copy Infohash">' + I('hash', 14) + '</button></span></div>' : '') +
        '</div><div class="insp-btn-grid">' +
        ((mob && (j.status === 'complete' || j.status === 'seeding')) ? '<button class="btn' + (j.status === 'seeding' ? '' : ' primary') + '" data-i="seed" type="button">' + I(j.status === 'seeding' ? 'pause' : 'sprout', 15) + '<span>' + (j.status === 'seeding' ? 'Stop seeding' : 'Start seeding') + '</span></button>' : '') +
        '<button class="btn" data-i="save" type="button">' + I('download', 15) + '<span>Save to device</span></button>' +
        ((K.inColab) ? '' : '<button class="btn" data-i="folder" type="button">' + I('folder', 15) + '<span>Open folder</span></button>') +
        (mag || h ? '<button class="btn" data-i="qr" type="button">' + I('qr-code', 15) + '<span>Share QR</span></button>' : '') +
        (!mob && mag ? '<button class="btn" type="button" data-copy="' + esc(mag) + '">' + I('torrent', 15) + '<span>Copy magnet</span></button>' : '') + '</div>';
    } else if (inspTab === 'files') {
      content = '<div class="insp-pane"><div class="search-field block" id="iFSearch"><span class="search-ico">' + I('search', 15) + '</span><input type="text" placeholder="Filter files" aria-label="Filter files"><button type="button" class="search-clear-btn clear" aria-label="Clear">' + I('x', 15) + '</button></div>' +
        '<div id="iFiles" style="max-height:340px;overflow-y:auto"></div>' +
        '<div class="insp-files-bar" id="iFilesBar" hidden><button class="btn primary" data-i="apply" id="iBtnApply" type="button" hidden>' + I('check', 15) + '<span>Apply</span></button><button class="btn" data-i="all" id="iBtnAll" type="button" hidden>' + I('check-all', 15) + '<span>Select all</span></button><button class="btn" data-i="none" id="iBtnNone" type="button" hidden>' + I('circle-x', 15) + '<span>Clear</span></button><button class="btn" data-i="zipsel" id="iBtnZip" type="button" hidden>' + I('file-archive', 15) + '<span>Zip selected</span></button></div></div>';
    } else if (inspTab === 'trackers') {
      content = '<div class="insp-pane insp-tr-stack' + (inspTr.length ? ' has-tr' : '') + '"><div class="insp-row insp-swarm-row"><span>Swarm</span><span class="mono">' + (j.seeders || 0) + ' seeders \u00b7 ' + (j.peers || 0) + ' peers \u00b7 ' + inspTr.length + ' trackers</span></div>' +
        '<div id="iTr" style="max-height:240px;overflow-y:auto"></div>' +
        '<div class="field" style="padding-top:10px;border-top:1px solid var(--border-hairline)"><textarea id="iAddTr" class="input mono" rows="2" placeholder="Tracker URLs, one per line"></textarea><button class="btn" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 15) + '<span>Add trackers</span></button></div></div>';
    } else {
      var scanHtml = '';
      if (inspScan) {
        var safe = !!inspScan.safe;
        var finds = (inspScan.findings || []).map(function (x) { return '<div class="insp-finding"><div class="insp-finding-file">' + esc(x.file) + '</div><div class="insp-finding-reason">' + esc(x.reason) + '</div></div>'; }).join('');
        scanHtml = '<div class="insp-row"><span>Verdict</span><span class="badge ' + (safe ? 'success' : 'bad') + '">' + (safe ? 'Clean' : 'Risk: ' + esc(inspScan.risk || 'warning')) + '</span></div>' +
          '<div class="insp-row"><span>Files scanned</span><span class="mono">' + (inspScan.files_scanned || 0) + '</span></div>' +
          '<div class="field"><label>SHA-512</label><div class="hash">' + esc(inspScan.sha512 || '--') + '</div>' +
          (inspScan.sha512 ? '<button class="btn" type="button" data-copy="' + esc(inspScan.sha512) + '">' + I('copy', 15) + '<span>Copy SHA-512</span></button>' : '') + '</div>' +
          (finds || '<div class="text-muted" style="font-size:12.5px">No suspicious files detected.</div>');
      }
      var advMode = false;
      try { advMode = localStorage.getItem('kyoko-settings-mode') === 'advanced'; } catch (e) {}
      var stLow = String(j.status || '').toLowerCase();
      var isFinished = stLow === 'complete' || stLow === 'completed' || stLow === 'uploaded' || stLow === 'removed';
      var isSeeding = stLow === 'seeding';
      var activeQ = (st && Array.isArray(st.jobs) ? st.jobs : []).filter(function (x) {
        var xs = String((x && x.status) || '').toLowerCase();
        return xs !== 'complete' && xs !== 'completed' && xs !== 'seeding' && xs !== 'uploaded' && xs !== 'removed';
      });
      var qIdx = activeQ.findIndex(function (x) { return x && x.id === j.id; });
      var canMoveUp = qIdx > 0;
      var canMoveDown = qIdx >= 0 && qIdx < activeQ.length - 1;
      var canForceStart = !isFinished && !isSeeding;
      var canReannounce = isSeeding || stLow === 'downloading' || stLow === 'active' || stLow === 'metadata';
      var canSuperSeed = isSeeding;
      var advControlsHtml = advMode
        ? '<div class="insp-act-card" data-adv-controls="true"><div class="row-title">Advanced engine controls</div><div class="row-desc">libtorrent tracker reannounce, super-seeding, and live DHT/UPnP status.</div>' +
          '<div class="insp-act-grid"><button class="btn" data-i="reannounce" type="button"' + (canReannounce ? '' : ' disabled') + '>' + I('force-restart', 15) + '<span>Force reannounce</span></button><button class="btn" data-i="super_seed" type="button"' + (canSuperSeed ? '' : ' disabled') + '>' + I('share-2', 15) + '<span>' + (j.super_seeding ? 'Super-seed: ON' : 'Super-seed: OFF') + '</span></button></div>' +
          '<div class="insp-act-grid single"><button class="btn" data-i="eng_stats" type="button">' + I('activity', 15) + '<span>Engine &amp; DHT status</span></button></div>' +
          '<div id="iEngOut" class="text-muted" style="font-size:12px;margin-top:4px"></div></div>'
        : '';
      content = '<div class="insp-pane stack" style="gap:12px">' +
        '<div class="insp-act-card"><div class="row-title">Queue order</div><div class="row-desc">Adjust priority in the active download queue.</div><div class="insp-act-grid"><button class="btn" data-i="move_up" type="button"' + (canMoveUp ? '' : ' disabled') + '>' + I('arrow-up', 15) + '<span>Move up</span></button><button class="btn" data-i="move_down" type="button"' + (canMoveDown ? '' : ' disabled') + '>' + I('arrow-down', 15) + '<span>Move down</span></button></div></div>' +
        '<div class="insp-act-card"><div class="row-title">Engine override</div><div class="row-desc">Bypass queue limits or re-verify downloaded pieces.</div><div class="insp-act-grid"><button class="btn" data-i="force_start" type="button"' + (canForceStart ? '' : ' disabled') + '>' + I('force-start', 15) + '<span>Force start</span></button><button class="btn" data-i="recheck" type="button">' + I('refresh-cw', 15) + '<span>Recheck</span></button></div></div>' +
        '<div class="insp-act-card"><div class="row-title">Safety scan (SHA-512)</div><div class="row-desc">Scan files for suspicious extensions &amp; headers.</div><div class="insp-act-grid single"><button class="btn primary" data-i="scan" type="button">' + I('scan-search', 15) + '<span>Run scan</span></button></div></div>' +
        advControlsHtml +
        '<div id="iScanOut" class="stack" style="gap:8px">' + scanHtml + '</div></div>';
    }
    var bodyEl = el('insp').querySelector('.drawer-body');
    bodyEl.innerHTML = tabs + content;
    if (mob) { bodyEl.scrollTop = 0; bodyEl.classList.remove('insp-sub-enter'); void bodyEl.offsetWidth; bodyEl.classList.add('insp-sub-enter'); }
    if (inspTab === 'files') { bindSearch(el('iFSearch'), renderFiles, 120); renderFiles(); }
    if (inspTab === 'trackers') renderTr();
  }
  function syncFilesBar() {
    var bar = el('iFilesBar'); if (!bar) return;
    var boxes = $$('.fsel', el('insp')), total = boxes.length, checked = 0, dirty = false;
    boxes.forEach(function (b) {
      if (b.checked) checked++;
      if (!!b.checked !== !!inspInitSel[String(b.value)]) dirty = true;
    });
    var bApply = el('iBtnApply'), bAll = el('iBtnAll'), bNone = el('iBtnNone'), bZip = el('iBtnZip');
    if (bApply) bApply.hidden = !(dirty && checked > 0);
    if (bAll) bAll.hidden = !(total > 0 && checked < total);
    if (bNone) bNone.hidden = !(checked > 0);
    if (bZip) bZip.hidden = !(checked > 0);
    bar.hidden = !((bApply && !bApply.hidden) || (bAll && !bAll.hidden) || (bNone && !bNone.hidden) || (bZip && !bZip.hidden));
  }
  function renderFiles() {
    var s = el('iFSearch'), m = makeMatcher(s ? s.querySelector('input').value : ''), box = el('iFiles'); if (!box) return;
    var list = inspFiles.filter(function (f) { return m(f.rel || f.full || ''); });
    box.innerHTML = list.length ? list.map(function (f) {
      return '<label class="insp-file"><input type="checkbox" class="fsel" value="' + f.index + '" data-path="' + esc(f.full || '') + '"' + (f.selected ? ' checked' : '') + '><span class="nm">' + esc(f.rel || f.full) + '</span><span class="sz">' + fmtBytes(f.size) + '</span></label>';
    }).join('') : '<div class="empty" style="padding:20px">' + (inspFiles.length ? 'No files match.' : 'Waiting for metadata\u2026') + '</div>';
    syncFilesBar();
  }
  function renderTr() {
    var b = el('iTr'); if (!b) return;
    b.innerHTML = inspTr.length ? inspTr.map(function (t) { return '<div class="insp-file"><span class="nm mono" style="font-size:12px">' + esc(typeof t === 'string' ? t : (t.url || '')) + '</span></div>'; }).join('') : '<div class="empty" style="padding:20px">No trackers reported.</div>';
  }
  async function inspAction(a) {
    var id = inspId, boxes = $$('.fsel', el('insp')), j = jobById(id) || {};
    if (a === 'seed') { var rs = await run('toggle_job_seed', id, { enable: j.status !== 'seeding' }); if (rs.ok) { toast(rs.seeding ? (rs.hours ? 'Seeding for ' + rs.hours + 'h' : 'Seeding started') : 'Seeding stopped', 'success'); if (jobById(id)) renderInspBody(); else closeDrawers(); } return; }
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'folder') return openFolder(id);
    if (a === 'qr') return openQrModal(j.name || 'Transfer', jobMagnet(j), jobHash(j));
    if (a === 'move_up') { var ru = await run('move_job', id, { direction: 'up' }); if (ru.ok) toast('Moved up', 'success'); return; }
    if (a === 'move_down') { var rd = await run('move_job', id, { direction: 'down' }); if (rd.ok) toast('Moved down', 'success'); return; }
    if (a === 'force_start') { var rf = await run('force_start', id); if (rf.ok) toast('Force start requested', 'success'); return; }
    if (a === 'recheck') { var rc = await run('recheck', id); if (rc.ok) toast('Recheck started', 'success'); return; }
    if (a === 'reannounce') { var ra = await run('force_reannounce', id); toast(ra.ok ? 'Reannounce sent to trackers' : (ra.error || 'Unavailable'), ra.ok ? 'success' : 'error'); return; }
    if (a === 'super_seed') { var ss = await run('toggle_super_seeding', id); if (ss.ok) { toast('Super-seeding ' + (ss.super_seeding ? 'ON' : 'OFF'), 'success'); renderInspBody(); } else toast(ss.error || 'Unavailable', 'error'); return; }
    if (a === 'eng_stats') { var es = await act('engine_stats', {}); var o = el('iEngOut'); if (es.ok && es.stats && o) { var st = es.stats; o.textContent = 'Engine: ' + (st.engine || 'aria2') + (st.dht_nodes != null ? ' · DHT nodes: ' + st.dht_nodes : '') + (st.has_incoming_connections != null ? ' · Incoming: ' + (st.has_incoming_connections ? 'Open' : 'Firewalled') : ''); } return; }
    if (a === 'scan') {
      var sBtn = el('insp') && el('insp').querySelector('[data-i="scan"]');
      if (sBtn) { sBtn.disabled = true; sBtn.classList.add('is-busy'); }
      toast('Scanning\u2026'); var sr = await act('scan_item', { job_id: id });
      if (sBtn) { sBtn.disabled = false; sBtn.classList.remove('is-busy'); }
      if (!sr.ok) { toast(sr.error || 'Scan failed', 'error'); return; }
      inspScan = sr; inspTab = 'actions';
      var out = el('iScanOut');
      if (out) {
        var safe = !!sr.safe;
        var finds = (sr.findings || []).map(function (x) { return '<div class="insp-finding"><div class="insp-finding-file">' + esc(x.file) + '</div><div class="insp-finding-reason">' + esc(x.reason) + '</div></div>'; }).join('');
        out.innerHTML = '<div class="insp-scan-fade">' +
          '<div class="insp-row"><span>Verdict</span><span class="badge ' + (safe ? 'success' : 'bad') + '">' + (safe ? 'Clean' : 'Risk: ' + esc(sr.risk || 'warning')) + '</span></div>' +
          '<div class="insp-row"><span>Files scanned</span><span class="mono">' + (sr.files_scanned || 0) + '</span></div>' +
          '<div class="field"><label>SHA-512</label><div class="hash">' + esc(sr.sha512 || '--') + '</div>' +
          (sr.sha512 ? '<button class="btn" type="button" data-copy="' + esc(sr.sha512) + '">' + I('copy', 15) + '<span>Copy SHA-512</span></button>' : '') + '</div>' +
          (finds || '<div class="text-muted" style="font-size:12.5px">No suspicious files detected.</div>') + '</div>';
      } else renderInspBody();
      return;
    }
    if (a === 'all' || a === 'none') {
      boxes.forEach(function (b) { b.checked = a === 'all'; var f = inspFiles.find(function (x) { return String(x.index) === String(b.value); }); if (f) f.selected = b.checked; });
      syncFilesBar(); return;
    }
    if (a === 'apply') {
      var idx = boxes.filter(function (b) { return b.checked; }).map(function (b) { return Number(b.value); });
      if (!idx.length) { toast('Select at least one file', 'error'); return; }
      var r = await run('select_files', id, { indices: idx });
      if (r.ok) { boxes.forEach(function (b) { inspInitSel[String(b.value)] = !!b.checked; }); syncFilesBar(); }
      toast(r.ok ? 'Selection updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); return;
    }
    if (a === 'zipsel') {
      var paths = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-path'); }).filter(Boolean);
      if (!paths.length) { toast('Select at least one file', 'error'); return; }
      var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' });
      if (z.ok && z.url) { download(z.url, z.path, z.filename); toast('Saving archive', 'success'); } else toast(z.error || 'Failed', 'error'); return;
    }
    if (a === 'addtr') { var t = (el('iAddTr').value || '').trim(); if (!t) return; var r2 = await run('add_trackers', id, { trackers: t }); if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; } }
  }

  /* ---------- Event Wiring (Null-Safe for Colab) ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-job],[data-inspect],[data-kebab],[data-add-idx],[data-sr-copy],[data-use-src],[data-rm-src],[data-i],[data-itab],[data-iback],[data-tab]');
    if (!t) return;
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast(r && r.ok ? 'Source removed' : ((r && r.error) || 'Failed to remove source'), r && r.ok ? 'success' : 'error'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; runCustom(); return; }
    if (t.dataset.iback) { inspTab = 'menu'; renderInspBody(); return; }
    if (t.dataset.itab) { inspTab = t.dataset.itab; renderInspBody(); return; }
    if (t.dataset.inspect) { openInspector(t.dataset.inspect); return; }
    if (t.dataset.job) {
      if (t.dataset.job === 'save') {
        var sj = jobById(t.dataset.id);
        if (sj && sj.is_webrtc && window.KyokoWebRTC && typeof window.KyokoWebRTC.saveFile === 'function') {
          window.KyokoWebRTC.saveFile(jobHash(sj), function (ok, err) {
            toast(ok ? 'Saving downloaded WebRTC file(s)' : (err || 'No WebRTC files available yet'), ok ? 'success' : 'error');
          });
          return;
        }
        return saveToDevice([t.dataset.id], 'kyoko_' + t.dataset.id + '.zip');
      }
      return run(t.dataset.job, t.dataset.id);
    }
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) { tab = t.dataset.tab; page = 1; $$('[data-tab]').forEach(function (b) { var on = b.dataset.tab === tab; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); }); renderQueue(); return; }
    if (t.dataset.srCopy) { if (el('sInput') && el('sInput').value.trim()) commitSHist(el('sInput').value); copyText(t.dataset.srCopy).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); return; }
    if (t.dataset.addIdx != null) {
      if (t.disabled || t.classList.contains('is-adding') || t.classList.contains('is-added')) return;
      var item = searchItems[Number(t.dataset.addIdx)];
      if (!item || !item.magnet) { toast('Missing magnet link', 'error'); return; }
      var origHtml = t.innerHTML;
      recordSessionViewed([item]);
      if (el('sInput') && el('sInput').value.trim()) commitSHist(el('sInput').value);
      t.disabled = true; t.classList.add('is-adding');
      t.innerHTML = '<span class="sr-add-spin" aria-hidden="true"></span><span>Adding…</span>';
      addText(item.magnet).then(function (r) {
        t.classList.remove('is-adding');
        if (r && r.ok) {
          added[_itemDedupeKey(item)] = 1;
          t.classList.remove('btn-primary'); t.classList.add('is-added');
          t.innerHTML = I('check', 14) + '<span>Added</span>';
        } else {
          t.disabled = false;
          t.innerHTML = origHtml;
        }
      }).catch(function () {
        t.classList.remove('is-adding');
        t.disabled = false;
        t.innerHTML = origHtml;
        toast('Failed to add transfer', 'error');
      });
    }
  });
  document.addEventListener('click', function (e) {
    if (e.target.closest('button, a, input, select, .menu-pop')) return;
    var row = e.target.closest('.job[data-id]'); if (!row || (!selecting && !e.shiftKey)) return;
    var j = jobById(row.dataset.id); if (!j || j.is_webrtc) return;
    if (!selecting && e.shiftKey) selecting = true;
    toggleJobSel(row.dataset.id, e.shiftKey);
  });
  document.addEventListener('change', function (e) { var c = e.target.getAttribute && e.target.getAttribute('data-sel'); if (c) toggleJobSel(c, false); if (e.target && e.target.classList && e.target.classList.contains('fsel')) { var f = inspFiles.find(function (x) { return String(x.index) === String(e.target.value); }); if (f) f.selected = !!e.target.checked; syncFilesBar(); } });
  document.addEventListener('kyoko:shortcut', function (e) {
    var a = e.detail && e.detail.action;
    if (a === 'open_search') { e.preventDefault(); openSearch(); }
    else if (a === 'add_magnet' && el('magnetInput')) el('magnetInput').focus();
    else if (a === 'import_torrent' && el('torrentFileInput')) el('torrentFileInput').click();
    else if (a === 'focus_search' && el('qSearch')) el('qSearch').focus();
  });
  document.addEventListener('kyoko:engine-mode', function (e) { if (e.detail && e.detail.mode) { S.torrent_engine_mode = e.detail.mode; poll(); if (el('sInput') && el('sInput').value.trim()) runSearch(1, { recordHistory: false }); } });

  var addForm = el('addForm'), magInp = el('magnetInput'), fileInp = el('torrentFileInput'), DEFAULT_PH = 'Paste a magnet link or infohash';
  if (addForm) addForm.addEventListener('submit', function (e) { e.preventDefault(); addFromBox(); });
  if (magInp) {
    magInp.addEventListener('input', syncComposerBtn);
    magInp.addEventListener('paste', function (e) {
      var txt = (e.clipboardData || window.clipboardData) ? (e.clipboardData || window.clipboardData).getData('text') : '';
      if (txt && /[\r\n]/.test(txt)) { var lines = txt.split(/[\r\n]+/).map(function (x) { return x.trim(); }).filter(Boolean); if (lines.length > 1) { e.preventDefault(); addText(lines.join('\n')); } }
    });
  }
  if (el('btnImportFile') && fileInp) el('btnImportFile').addEventListener('click', function () { fileInp.click(); });
  if (fileInp) fileInp.addEventListener('change', function (e) { importFiles(e.target.files); e.target.value = ''; });
  var dropTarget = el('mainContent') || addForm;
  if (dropTarget && addForm) {
    ['dragenter', 'dragover'].forEach(function (n) { dropTarget.addEventListener(n, function (e) { e.preventDefault(); addForm.classList.add('is-dragover'); if (magInp) magInp.placeholder = 'Drop .torrent file to add'; }); });
    ['dragleave', 'drop'].forEach(function (n) { dropTarget.addEventListener(n, function (e) { if (n === 'dragleave' && dropTarget.contains(e.relatedTarget)) return; e.preventDefault(); addForm.classList.remove('is-dragover'); if (magInp) magInp.placeholder = DEFAULT_PH; }); });
    dropTarget.addEventListener('drop', function (e) { var f = e.dataTransfer && e.dataTransfer.files; if (f && f.length) importFiles(f); else if (e.dataTransfer) { var t = e.dataTransfer.getData('text'); if (t && magInp) { magInp.value = (magInp.value ? magInp.value + '\n' : '') + t; syncComposerBtn(); } } });
  }

  if (el('qSearchWrap')) bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  if (el('btnQueueMenu')) el('btnQueueMenu').addEventListener('click', function () {
    var c = { active: 0, paused: 0, done: 0 };
    ((st && st.jobs) || []).forEach(function (j) { var g = groupOf(j); if (Object.prototype.hasOwnProperty.call(c, g)) c[g]++; });
    KMenu.open(this, [
      { label: 'Pause all', icon: 'pause', disabled: c.active === 0, onClick: async function () { var r = await run('pause_all'); if (r && r.ok) toast('Paused all', 'success'); } },
      { label: 'Resume all', icon: 'play', disabled: c.paused === 0, onClick: async function () { var r = await run('resume_all'); if (r && r.ok) toast('Resumed all', 'success'); } },
      { sep: true },
      { label: 'Clear completed', icon: 'trash-2', danger: true, disabled: c.done === 0, onClick: async function () { if (await dialog({ title: 'Clear completed?', text: 'Files stay on disk.', confirm: 'Clear' })) { var r = await run('clear_finished'); if (r && r.ok) toast('Cleared completed', 'success'); } } }
    ]);
  });
  function swapQueuePage(delta) { page = Math.max(1, page + delta); renderQueue(); var ql = el('queue'); if (ql) { ql.classList.remove('ky-page-swap'); void ql.offsetWidth; ql.classList.add('ky-page-swap'); } }
  if (el('qPrev')) el('qPrev').addEventListener('click', function () { swapQueuePage(-1); });
  if (el('qNext')) el('qNext').addEventListener('click', function () { swapQueuePage(1); });
  if (el('bAll')) el('bAll').addEventListener('click', function () { filtered().forEach(function (j) { if (!j.is_webrtc) selected.add(j.id); }); renderQueue(); });
  if (el('bNone')) el('bNone').addEventListener('click', function () { selected.clear(); lastSelId = null; renderQueue(); });
  if (el('bDone')) el('bDone').addEventListener('click', function () { setSelecting(false); });
  if (el('bPause')) el('bPause').addEventListener('click', async function () { if (!selected.size) return; var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); poll(); setSelecting(false); toast(r.ok ? ('Paused ' + (r.count || 0) + ' transfer(s)') : (r.error || 'Could not pause'), r.ok ? 'success' : 'error'); });
  if (el('bResume')) el('bResume').addEventListener('click', async function () { if (!selected.size) return; var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); poll(); setSelecting(false); toast(r.ok ? ('Resumed ' + (r.count || 0) + ' transfer(s)') : (r.error || 'Could not resume'), r.ok ? 'success' : 'error'); });
  if (el('bZip')) el('bZip').addEventListener('click', async function () { if (!selected.size) return; await saveToDevice(Array.from(selected), 'kyoko_selected.zip'); setSelecting(false); });
  if (el('bRemove')) el('bRemove').addEventListener('click', async function () {
    var del = false;
    var ok = await dialog({
      title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Delete files from disk</span></label>',
      onConfirm: function (card) { var cb = card.querySelector('#rmFiles'); del = !!(cb && cb.checked); }
    });
    if (!ok) return;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: del });
    setSelecting(false);
    if (r && r.ok) toast('Removed ' + (r.count || 0), 'success');
  });
  if (el('btnPaste')) el('btnPaste').addEventListener('click', async function () {
    var inp = el('magnetInput'); if (!inp) return;
    try {
      var t = await (window.readClipboardText ? window.readClipboardText() : navigator.clipboard.readText());
      if (!t || !t.trim()) { toast('Clipboard is empty', 'error'); return; }
      inp.value = t.trim(); syncComposerBtn(); if (window.safeFocus) safeFocus(inp);
      if (/^(magnet:|[a-f0-9]{40}$|[a-f0-9]{64}$)/i.test(inp.value) || /[\r\n]/.test(t)) addFromBox();
    } catch (e) { toast('Clipboard is empty or unavailable — tap the field and paste manually', 'error'); }
  });
  if (el('btnSelectMode')) el('btnSelectMode').addEventListener('click', function () { setSelecting(true); });
  if (el('qSort')) el('qSort').addEventListener('change', function () { QSORT = this.value || 'queue'; page = 1; renderQueue(); });
  if (el('btnSearch')) el('btnSearch').addEventListener('click', openSearch);
  if (el('btnColabSearch')) el('btnColabSearch').addEventListener('click', openSearch);
  if (el('btnMount')) el('btnMount').addEventListener('click', async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : (r.error || 'Drive mount failed'), r.ok ? 'success' : 'error'); });
  if (el('colabAutoSync')) el('colabAutoSync').addEventListener('change', async function () { var cb = this, on = !!cb.checked; var r = await act('update_settings', { settings: { drive_auto_sync: on } }); if (r && r.ok) toast(on ? 'Drive auto-sync enabled' : 'Drive auto-sync disabled', 'success'); else { cb.checked = !on; toast((r && r.error) || 'Failed to update setting', 'error'); } });
  if (el('btnSyncNow')) el('btnSyncNow').addEventListener('click', async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Drive sync complete' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); });
  $$('[data-close]').forEach(function (b) { b.addEventListener('click', closeDrawers); });
  if (el('drawerBg')) el('drawerBg').addEventListener('click', closeDrawers);
  if (el('wrReconnect')) el('wrReconnect').addEventListener('click', poll);

  /* Search Torrents Form & Fixed History Wiring */
  var sTimer = null, sForm = el('torrentSearchForm'), sInput = el('sInput'), sClearBtn = el('sClearBtn'), sHistChips = el('sHistChips');
  if (sForm) sForm.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(sTimer); var q = sInput ? sInput.value.trim() : ''; if (!q) { if (sInput) safeFocus(sInput); return; } commitSHist(q); runSearch(1, { recordHistory: false }); });
  if (sInput) {
    sInput.addEventListener('input', function () {
      if (sClearBtn) sClearBtn.hidden = sInput.value.length === 0;
      clearTimeout(sTimer); var q = sInput.value.trim();
      if (!q) { runSearch(0, { recordHistory: false }); return; }
      if (!(S && S.auto_search_as_you_type)) return;
      if (q.length < 3) return;
      sTimer = setTimeout(function () { runSearch(1, { recordHistory: false }); }, 420);
    });
    sInput.addEventListener('keydown', function (e) { if (e.key === 'Escape' && sInput.value) { clearTimeout(sTimer); sInput.value = ''; if (sClearBtn) sClearBtn.hidden = true; runSearch(0, { recordHistory: false }); e.stopPropagation(); } });
  }
  if (sClearBtn) sClearBtn.addEventListener('click', function () { clearTimeout(sTimer); if (sInput) { sInput.value = ''; safeFocus(sInput); } sClearBtn.hidden = true; runSearch(0, { recordHistory: false }); });
  if (sHistChips) sHistChips.addEventListener('click', function (e) {
    var delBtn = e.target.closest('[data-shist-del]');
    if (delBtn) { e.stopPropagation(); var chip = delBtn.closest('.shist-chip'); if (chip) { chip.style.opacity = '0'; chip.style.transform = 'scale(0.95)'; } setTimeout(function () { removeSHistItem(delBtn.dataset.shistDel); }, 110); return; }
    var qBtn = e.target.closest('[data-shist]');
    if (qBtn && sInput) { sInput.value = qBtn.dataset.shist; if (sClearBtn) sClearBtn.hidden = false; commitSHist(sInput.value); runSearch(1, { recordHistory: false }); }
  });
  if (el('sHistClearAll')) el('sHistClearAll').addEventListener('click', clearAllSHist);
  function syncSeedersModeUi() {
    var modeSel = el('sSeedersMode');
    var mode = (modeSel && modeSel.value) || 'auto';
    var seg = el('sSeedSeg');
    if (seg) seg.querySelectorAll('[data-seeds-mode]').forEach(function (b) {
      b.classList.toggle('is-active', b.getAttribute('data-seeds-mode') === mode);
    });
    var dot = el('sKebabDot');
    if (dot) dot.hidden = (mode === 'auto');
  }
  function closeSearchMenus() {
    ['sSourceMenu', 'sSortMenu', 'sKebabMenu'].forEach(function (id) { var m = el(id); if (m) m.hidden = true; });
    ['sSourceBtn', 'sSortBtn', 'sKebabBtn'].forEach(function (id) { var b = el(id); if (b) b.setAttribute('aria-expanded', 'false'); });
  }
  [['sSourceBtn', 'sSourceMenu'], ['sSortBtn', 'sSortMenu'], ['sKebabBtn', 'sKebabMenu']].forEach(function (pair) {
    var btn = el(pair[0]), menu = el(pair[1]);
    if (btn && menu) btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = menu.hidden;
      closeSearchMenus();
      menu.hidden = !open;
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('#sSourceDd, #sSortDd, #sKebabWrap')) closeSearchMenus();
  });
  if (el('sSourceMenu')) el('sSourceMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-src-val]');
    if (!opt || !el('sSource')) return;
    el('sSource').value = opt.getAttribute('data-src-val');
    if (el('sSourceLabel')) el('sSourceLabel').textContent = opt.textContent.trim();
    if (typeof saveUiPrefs === 'function') saveUiPrefs({ sSource: el('sSource').value });
    syncSourceDropdown();
    closeSearchMenus();
    if (el('sSource').value.indexOf('custom:') === 0 || (sInput && sInput.value.trim())) runSearch(1, { recordHistory: false });
  });
  var sActiveSort = 'default';
  var PEER_SORTS = ['seeders', 'seeders_asc', 'leechers'];
  var SIZE_NAME_SORTS = ['size', 'size_asc', 'name'];
  var SORT_LABELS = {
    default: 'Default',
    seeders: 'Most seeders',
    seeders_asc: 'Fewest seeders',
    leechers: 'Most peers',
    size: 'Largest first',
    size_asc: 'Smallest first',
    name: 'Name (A-Z)'
  };
  function getActiveSearchSort() {
    if (SORT_LABELS[sActiveSort]) return sActiveSort;
    var pv = el('sPeerSort') ? el('sPeerSort').value : '';
    if (pv === 'default' || PEER_SORTS.indexOf(pv) > -1) return pv;
    var sv = el('sSort') ? el('sSort').value : '';
    if (sv === 'default' || SIZE_NAME_SORTS.indexOf(sv) > -1) return sv;
    return 'default';
  }
  function applySearchSort(val) {
    var clean = SORT_LABELS[val] ? val : 'default';
    sActiveSort = clean;
    var isDefault = clean === 'default';
    var isPeer = PEER_SORTS.indexOf(clean) > -1;
    if (el('sPeerSort')) {
      el('sPeerSort').value = isDefault ? 'default' : (isPeer ? clean : '');
      if (window.refreshSelect) window.refreshSelect(el('sPeerSort'));
    }
    if (el('sSort')) {
      el('sSort').value = (isDefault || isPeer) ? '' : clean;
      if (window.refreshSelect) window.refreshSelect(el('sSort'));
    }
    if (el('sSortLabel')) el('sSortLabel').textContent = SORT_LABELS[clean] || 'Default';
    if (el('sSortMenu')) el('sSortMenu').querySelectorAll('[data-sort-val]').forEach(function (o) {
      var on = o.getAttribute('data-sort-val') === clean;
      o.classList.toggle('is-active', on);
      o.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }
  if (el('sSortMenu')) el('sSortMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-sort-val]');
    if (!opt) return;
    var val = opt.getAttribute('data-sort-val');
    applySearchSort(val);
    closeSearchMenus();
    if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
  });
  if (el('sKebabMenu')) el('sKebabMenu').addEventListener('click', function (e) {
    var segBtn = e.target.closest('[data-seeds-mode]');
    if (segBtn && el('sSeedersMode')) {
      el('sSeedersMode').value = segBtn.getAttribute('data-seeds-mode');
      syncSeedersModeUi();
      if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
      return;
    }
    var item = e.target.closest('[data-skebab]');
    if (!item) return;
    var action = item.getAttribute('data-skebab');
    closeSearchMenus();
    if (action === 'refresh' && sInput && sInput.value.trim()) runSearch(sPage || 1, { force: true });
    else if (action === 'custom' && el('sUrlBtn')) el('sUrlBtn').click();
    else if (action === 'clear-cache') { sMemPages = Object.create(null); toast('Search cache cleared', 'success'); }
    else if (action === 'clear-history') clearAllSHist();
  });
  if (el('sSeedRangeMenu')) el('sSeedRangeMenu').addEventListener('change', function () {
    if (el('sSeeders')) el('sSeeders').value = this.value;
    if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
  });
  ['sSource', 'sSort', 'sPeerSort', 'sSeedersMode', 'sSeeders'].forEach(function (id) {
    if (el(id)) el(id).addEventListener('change', function () {
      if (id === 'sSeedersMode' || id === 'sSeeders') syncSeedersModeUi();
      if ((id === 'sSort' || id === 'sPeerSort') && this.value) applySearchSort(this.value);
      if (id === 'sSource' && el('sSource').value.indexOf('custom:') === 0) runSearch(1, { recordHistory: false });
      else if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
    });
  });
  if (el('sPrev')) el('sPrev').addEventListener('click', function () { runSearch(sPage - 1, { recordHistory: false }); });
  if (el('sNext')) el('sNext').addEventListener('click', function () { runSearch(sPage + 1, { recordHistory: false }); });
  if (el('sUrlBtn')) el('sUrlBtn').addEventListener('click', function () { var p = el('sCustom'); if (!p) return; var hid = p.classList.toggle('hidden'); el('sUrlBtn').classList.toggle('active', !hid); if (!hid) safeFocus(el('sUrl')); else if (el('sUrl')) el('sUrl').blur(); });
  if (el('sRefreshCacheBtn')) el('sRefreshCacheBtn').addEventListener('click', function () { var b = el('sRefreshCacheBtn'); b.classList.add('is-spinning'); runSearch(sPage || 1, { force: true }); });
  if (el('sUrl')) el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); runCustom(); } });
  if (el('sCustomFetch')) el('sCustomFetch').addEventListener('click', runCustom);
  if (Number(S.min_seeders_default || 0) > 0 && el('sSeedersMode') && el('sSeeders')) {
    el('sSeedersMode').value = 'min';
    el('sSeeders').value = String(S.min_seeders_default);
  }
  /* Persist Workstation filter/sort/search prefs (honors Preferences consent) */
  var UI_PREFS_KEY = 'kyoko_ui_prefs_v1';
  function uiPrefsAllowed() { return !window.kyokoConsentAllows || window.kyokoConsentAllows('preferences'); }
  function loadUiPrefs() {
    if (!uiPrefsAllowed()) return {};
    try { var o = JSON.parse(localStorage.getItem(UI_PREFS_KEY) || '{}'); return (o && typeof o === 'object' && !Array.isArray(o)) ? o : {}; } catch (e) { return {}; }
  }
  function saveUiPrefs(patch) {
    if (!uiPrefsAllowed()) { try { localStorage.removeItem(UI_PREFS_KEY); } catch (e) {} return; }
    try {
      var cur = loadUiPrefs();
      Object.assign(cur, patch || {});
      localStorage.setItem(UI_PREFS_KEY, JSON.stringify(cur));
    } catch (e) {}
  }
  var savedUi = loadUiPrefs();
  if (savedUi.qSort && el('qSort')) { QSORT = savedUi.qSort; el('qSort').value = savedUi.qSort; if (window.refreshSelect) window.refreshSelect(el('qSort')); }
  if (savedUi.tab && ['all', 'active', 'paused', 'done', 'error'].indexOf(savedUi.tab) > -1) {
    tab = savedUi.tab;
    $$('[data-tab]').forEach(function (b) { var on = b.dataset.tab === tab; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
  }
  applySearchSort(savedUi.sSort || 'default');
  if (savedUi.sSeedersMode && ['auto', 'min', 'max'].indexOf(savedUi.sSeedersMode) > -1 && el('sSeedersMode')) el('sSeedersMode').value = savedUi.sSeedersMode;
  if (savedUi.sSeeders && el('sSeeders')) el('sSeeders').value = String(savedUi.sSeeders);
  document.addEventListener('click', function (e) {
    var tb = e.target.closest && e.target.closest('[data-tab]');
    if (tb && tb.dataset.tab) saveUiPrefs({ tab: tb.dataset.tab });
    var sm = e.target.closest && e.target.closest('[data-sort-val]');
    if (sm) saveUiPrefs({ sSort: sm.getAttribute('data-sort-val') });
    var sg = e.target.closest && e.target.closest('[data-seeds-mode]');
    if (sg) saveUiPrefs({ sSeedersMode: sg.getAttribute('data-seeds-mode') });
  });
  if (el('qSort')) el('qSort').addEventListener('change', function () { saveUiPrefs({ qSort: this.value || 'queue' }); });
  if (el('sSort')) el('sSort').addEventListener('change', function () { if (this.value) saveUiPrefs({ sSort: this.value }); });
  if (el('sPeerSort')) el('sPeerSort').addEventListener('change', function () { if (this.value) saveUiPrefs({ sSort: this.value }); });
  if (el('sSource')) el('sSource').addEventListener('change', function () { saveUiPrefs({ sSource: this.value || 'all' }); });
  if (el('sSeedRangeMenu')) el('sSeedRangeMenu').addEventListener('change', function () { saveUiPrefs({ sSeeders: this.value }); });
  syncSeedersModeUi();
  syncSourceDropdown();
  if (savedUi.sSource && el('sSource') && Array.prototype.some.call(el('sSource').options, function (o) { return o.value === savedUi.sSource; })) {
    el('sSource').value = savedUi.sSource;
    buildSourceMenu();
  }
  syncComposerBtn(); runSearch(0, { recordHistory: false });

  /* Soft Workstation Update Banner (respects auto_update_check and session dismissal) */
  function initWsUpdateBanner() {
    var banner = el('wsUpdateBanner'), titleEl = el('wsUpdTitle'), subEl = el('wsUpdSub'), disBtn = el('wsUpdDismiss');
    if (!banner || (S && S.auto_update_check === false)) return;
    if (!K.standalone || navigator.onLine === false) return;
    act('check_update', { force: false }).then(function (res) {
      if (!res || !res.ok || !res.has_update) return;
      var verKey = 'ky_upd_dismissed_' + String(res.latest || res.latest_commit || 'new');
      try { if (sessionStorage.getItem(verKey) === '1') return; } catch (e) {}
      var isCm = res.update_channel === 'commit';
      if (titleEl) titleEl.textContent = isCm ? ('Update available · ' + res.latest) : ('Kyoko v' + res.latest + ' is available');
      if (subEl) subEl.textContent = isCm
        ? ('A newer commit is ready on main' + (res.current_commit ? ' (current: ' + res.current_commit + ')' : '') + '.')
        : ('Open Settings → Updates to review release notes and install.');
      banner.classList.remove('hidden');
      if (disBtn) disBtn.onclick = function () {
        banner.classList.add('hidden');
        try { sessionStorage.setItem(verKey, '1'); } catch (e) {}
      };
    }).catch(function () {});
  }
  setTimeout(initWsUpdateBanner, 1200);

  /* Sidebar recent transfer clicks scroll up to that transfer (unless already visible at top) and open Inspector */
  window.__kyFocusWorkstationRecent = function (jid) {
    if (!jid) return;
    var findRow = function () {
      var rows = document.querySelectorAll('.job[data-id]');
      for (var i = 0; i < rows.length; i++) {
        if (rows[i].getAttribute('data-id') === jid) return rows[i];
      }
      return null;
    };
    var row = findRow();
    if (!row && tab !== 'all') {
      var allTab = document.querySelector('[data-tab="all"]');
      if (allTab) allTab.click();
      row = findRow();
    }
    if (row && typeof window.scrollToRecentRow === 'function') {
      window.scrollToRecentRow(row);
    }
    if (typeof openInspector === 'function') openInspector(jid);
  };

  /* Keyboard shortcuts on Workstation */
  document.addEventListener('kyoko:shortcut', function (e) {
    var actName = e && e.detail && e.detail.action;
    if (actName === 'open_search') { e.preventDefault(); openSearch(); }
    else if (actName === 'import_torrent' && fileInp) { e.preventDefault(); fileInp.click(); }
  });

  /* Handle ?search=1 or ?q=... deep links from Command Palette / Search */
  try {
    var usp = new URLSearchParams(location.search || '');
    var initJob = (usp.get('job') || '').trim();
    if (initJob) {
      setTimeout(function () {
        if (typeof window.__kyFocusWorkstationRecent === 'function') window.__kyFocusWorkstationRecent(initJob);
      }, 450);
      if (history.replaceState) history.replaceState(null, '', location.pathname);
    }
    var initQ = (usp.get('q') || '').trim();
    if (usp.get('search') === '1' || initQ) {
      openSearch();
      if (initQ && sInput) {
        sInput.value = initQ;
        if (sClearBtn) sClearBtn.hidden = false;
        commitSHist(initQ);
        runSearch(1, { recordHistory: false });
      }
      if (history.replaceState) history.replaceState(null, '', location.pathname);
    }
  } catch (e) {}

  /* Initial poll + live polling loop (also populates Sidebar Recents on Workstation) */
  poll();
  var _wsPollTimer = setInterval(function () { if (!document.hidden) poll(); }, 1500);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) poll(true); });
  window.addEventListener('focus', function () { if (!document.hidden) poll(true); });
  window.addEventListener('beforeunload', function () { clearInterval(_wsPollTimer); });

"""

import json as _json
from app.ui.assets import illustration as _illustration

DASH_JS = (
    "(function () {\n" + DASH_JS_WEBRTC + "\n" + DASH_JS_QUEUE + "\n" + DASH_JS_SEARCH + "\n" + DASH_JS_DRAWERS + "\n})();\n"
).replace("__ILL_WS__", _json.dumps(_illustration("workstation")))
