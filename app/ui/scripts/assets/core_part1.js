
  'use strict';
  var K = window.KYOKO = window.KYOKO || {};
  window.KYOKO_UI = window.KYOKO_UI || {
    isPhone: function () { return !!(window.matchMedia && window.matchMedia('(max-width: 899px)').matches); }
  };
  var ICONS = Object.assign(Object.create(null), window.ICONS || {});

  window.clearKyokoClientStorage = function () {
    try {
      var lkeys = [];
      for (var i = 0; i < localStorage.length; i++) {
        var lk = localStorage.key(i);
        if (lk && /^kyoko[_-]/i.test(lk)) lkeys.push(lk);
      }
      lkeys.forEach(function (k) { try { localStorage.removeItem(k); } catch (e) {} });
    } catch (e1) {}
    try {
      var skeys = [];
      for (var j = 0; j < sessionStorage.length; j++) {
        var sk = sessionStorage.key(j);
        if (sk && /^(kyoko[_-]|ky_)/i.test(sk)) skeys.push(sk);
      }
      skeys.forEach(function (k) { try { sessionStorage.removeItem(k); } catch (e) {} });
    } catch (e2) {}
  };

  window.$ = function (s, r) { return (r || document).querySelector(s); };
  window.$$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  window.esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  window.I = function (name, size) {
    var k = String(name || '');
    var s = Object.prototype.hasOwnProperty.call(ICONS, k) ? ICONS[k] : (ICONS.info || '');
    if (size && size !== 16) s = s.replace(/width="\d+" height="\d+"/, 'width="' + size + '" height="' + size + '"');
    return s;
  };
  window.debounce = function (fn, ms) {
    var t; return function () { var a = arguments, c = this; clearTimeout(t); t = setTimeout(function () { fn.apply(c, a); }, ms || 200); };
  };

  /* ---------- Formatters ---------- */
  window.fmtBytes = function (n) {
    n = Number(n || 0); if (!isFinite(n) || n <= 0) return '0 B';
    var u = ['B', 'KB', 'MB', 'GB', 'TB', 'PB'], i = 0;
    while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
    return n.toFixed(i === 0 ? 0 : (n < 10 ? 2 : 1)) + ' ' + u[i];
  };
  window.fmtRate = function (n) { return fmtBytes(n) + '/s'; };
  window.fmtEta = function (sec) {
    if (sec == null || !isFinite(sec) || sec < 0 || sec > 604800) return '--';
    sec = Math.floor(sec);
    var h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    if (h > 0) return h + 'h ' + String(m).padStart(2, '0') + 'm';
    if (m > 0) return m + 'm ' + String(s).padStart(2, '0') + 's';
    return s + 's';
  };
  window.fmtDate = function (ts) {
    if (!ts) return '--';
    try {
      var d = new Date(Number(ts) * 1000);
      return d.toLocaleString(undefined, { year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit', hour12: (K.timeFormat || '12h') !== '24h' });
    } catch (e) { return '--'; }
  };
  window.fmtShortDate = function (ts) {
    if (!ts) return '--';
    try {
      var d = new Date(Number(ts) * 1000);
      return d.toLocaleDateString(undefined, { day: 'numeric', month: 'short', year: 'numeric' });
    } catch (e) { return '--'; }
  };

  /* ---------- Infohash & Magnet helpers ---------- */
  window.extractInfoHash = function (val) {
    var s = String(val || '').trim();
    if (!s) return '';
    var m = s.match(/urn:btih:([a-fA-F0-9]{40}|[A-Za-z2-7]{32})/i);
    if (m) return m[1].toLowerCase();
    var m2 = s.match(/urn:btmh:1220([a-fA-F0-9]{64})/i);
    if (m2) return m2[1].toLowerCase();
    if (/^[a-fA-F0-9]{40}$/.test(s) || /^[a-fA-F0-9]{64}$/.test(s)) return s.toLowerCase();
    return '';
  };
  window.buildMagnet = function (hash, name) {
    var h = extractInfoHash(hash);
    if (!h) return '';
    var prefix = h.length === 64 ? 'urn:btmh:1220' : 'urn:btih:';
    var uri = 'magnet:?xt=' + prefix + h;
    if (name) uri += '&dn=' + encodeURIComponent(name);
    return uri;
  };

  /* ---------- Safe search matcher (literal default, ReDoS-guarded regex) ---------- */
  function _isSafeRegex(pat) {
    if (!pat || pat.length > 100) return false;
    // Reject obvious nested quantifiers and excessive grouping
    if (/\([^)]*[+*][^)]*\)[+*{]/.test(pat)) return false;
    if (/(\.\*){2,}/.test(pat) || /([+*?])\1+/.test(pat)) return false;
    return true;
  }
  window._isSafeRegex = _isSafeRegex;
  function _fuzzyNorm(str) {
    var s = String(str == null ? '' : str);
    if (s.normalize) {
      try { s = s.normalize('NFKD').replace(/[\u0300-\u036f]/g, ''); } catch (e) {}
    }
    return s.toLowerCase();
  }
  function _osaDist(a, b, maxD) {
    var la = a.length, lb = b.length;
    if (Math.abs(la - lb) > maxD) return maxD + 1;
    if (a === b) return 0;
    if (!la) return lb;
    if (!lb) return la;
    var prev2 = null, prev = new Array(lb + 1);
    for (var j = 0; j <= lb; j++) prev[j] = j;
    for (var i = 1; i <= la; i++) {
      var curr = new Array(lb + 1);
      curr[0] = i;
      var ai = a.charCodeAt(i - 1), rowMin = i;
      for (var k = 1; k <= lb; k++) {
        var cost = ai === b.charCodeAt(k - 1) ? 0 : 1;
        var v = prev[k] + 1;
        if (curr[k - 1] + 1 < v) v = curr[k - 1] + 1;
        if (prev[k - 1] + cost < v) v = prev[k - 1] + cost;
        if (i > 1 && k > 1 && ai === b.charCodeAt(k - 2) && a.charCodeAt(i - 2) === b.charCodeAt(k - 1)) {
          var tv = prev2[k - 2] + 1;
          if (tv < v) v = tv;
        }
        curr[k] = v;
        if (v < rowMin) rowMin = v;
      }
      if (rowMin > maxD) return maxD + 1;
      prev2 = prev;
      prev = curr;
    }
    return prev[lb];
  }
  function _maxTyposFor(len) {
    if (len <= 2) return 0;
    if (len <= 4) return 1;
    if (len <= 8) return 2;
    return Math.min(3, Math.floor(len / 3));
  }
  function _bigramDice(a, b) {
    if (a.length < 2 || b.length < 2) return 0;
    var map = Object.create(null);
    for (var i = 0; i < a.length - 1; i++) {
      var g = a.slice(i, i + 2);
      map[g] = (map[g] || 0) + 1;
    }
    var inter = 0;
    for (var j = 0; j < b.length - 1; j++) {
      var bg = b.slice(j, j + 2);
      if (map[bg] > 0) { inter++; map[bg]--; }
    }
    return (2 * inter) / (a.length - 1 + b.length - 1);
  }
  function _tokFuzzyScore(qt, tToks, tNorm) {
    if (!qt) return 100;
    var best = 0;
    for (var i = 0; i < tToks.length; i++) {
      var tt = tToks[i];
      if (tt === qt) return 100;
      if (tt.indexOf(qt) === 0) { if (92 > best) best = 92; continue; }
      if (tt.indexOf(qt) !== -1) { if (84 > best) best = 84; continue; }
      if (qt.length >= 3 && tt.length >= 3) {
        var budget = _maxTyposFor(Math.max(qt.length, Math.min(tt.length, qt.length)));
        if (budget > 0) {
          var d = _osaDist(qt, tt, budget);
          if (d <= budget) { var s1 = Math.max(45, 80 - d * 14); if (s1 > best) best = s1; continue; }
          if (tt.length > qt.length) {
            var dp = _osaDist(qt, tt.slice(0, qt.length + budget), budget);
            if (dp <= budget) { var s2 = Math.max(42, 76 - dp * 14); if (s2 > best) best = s2; continue; }
            var de = _osaDist(qt, tt.slice(0, qt.length), budget);
            if (de <= budget) { var s3 = Math.max(44, 78 - de * 14); if (s3 > best) best = s3; continue; }
          }
          if (qt.length >= 4 && tt.length >= 4) {
            var dice = _bigramDice(qt, tt);
            if (dice >= 0.58) { var s4 = Math.floor(35 + dice * 35); if (s4 > best) best = s4; }
          }
        }
      }
    }
    if (best === 0 && tNorm.indexOf(qt) !== -1) return 80;
    return best;
  }
  window.fuzzyScore = function (query, text) {
    var qNorm = _fuzzyNorm(query).trim();
    if (!qNorm) return 1000;
    var tNorm = _fuzzyNorm(text);
    if (!tNorm) return 0;
    if (qNorm === tNorm) return 1000;
    var idx = tNorm.indexOf(qNorm);
    if (idx !== -1) return idx === 0 ? 940 : Math.max(860, 920 - Math.min(idx, 60));
    var qComp = qNorm.replace(/[^a-z0-9]+/g, '');
    var tComp = tNorm.replace(/[^a-z0-9]+/g, '');
    if (qComp.length >= 2 && tComp.indexOf(qComp) !== -1) return 840;
    var qToks = qNorm.split(/[\s._\-\/\\:+()\[\]{},|]+/).filter(Boolean);
    if (!qToks.length) return 1000;
    var tToks = tNorm.split(/[\s._\-\/\\:+()\[\]{},|]+/).filter(Boolean);
    var total = 0, matched = 0;
    for (var i = 0; i < qToks.length; i++) {
      var sc = _tokFuzzyScore(qToks[i], tToks, tNorm);
      if (sc > 0) { matched++; total += sc; }
    }
    if (matched === qToks.length) return Math.max(100, Math.floor((total / qToks.length) * 7.5));
    if (qToks.length >= 3 && matched >= qToks.length - 1 && (matched / qToks.length) >= 0.75) {
      return Math.max(60, Math.floor((total / qToks.length) * 5.0));
    }
    if (qComp.length >= 3 && tComp.length >= 3) {
      var budget = _maxTyposFor(qComp.length);
      if (budget > 0) {
        if (tComp.length <= qComp.length + budget) {
          var d = _osaDist(qComp, tComp, budget);
          if (d <= budget) return Math.max(80, 420 - d * 90);
        } else {
          var dp = _osaDist(qComp, tComp.slice(0, qComp.length), budget);
          if (dp <= budget) return Math.max(70, 380 - dp * 90);
        }
      }
    }
    return 0;
  };
  window.makeMatcher = function (q) {
    q = String(q || '').trim();
    if (!q) return function () { return true; };
    var rx = null;
    if (/[.*+?^${}()|[\]\\]/.test(q) && _isSafeRegex(q)) {
      try { rx = new RegExp(q, 'i'); } catch (e) { rx = null; }
    }
    return function (text) {
      var s = String(text == null ? '' : text);
      if (rx && s.length <= 4096 && rx.test(s)) return true;
      return window.fuzzyScore(q, s) > 0;
    };
  };

  /* ---------- Toasts ---------- */
  var _MOB_NOISY_RX = /^(paused all|resumed all|moved up|moved down|force start|recheck started|selection updated|trackers added|renamed|source removed|custom source saved|engine mode:|updated local engine mode:|drive auto-sync|cached searches cleared|search history cleared|notifications allowed|no magnet uri|preparing download|scanning|checking feeds|opening github release|opening release download)/i;
  window.kyokoErrorCode = function (msg, explicit) {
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
  };
  window.toast = function (msg, kind, opts) {
    if (kind === true) kind = 'error';
    kind = kind || 'info';
    opts = opts || {};
    var box = $('#toasts'); if (!box) return;
    var text = (msg && typeof msg === 'object')
      ? String(msg.title || msg.text || '') + (msg.body ? ' — ' + msg.body : '')
      : String(msg == null ? '' : msg) + (opts.body ? ' — ' + opts.body : '');
    if (!text.trim()) return;
    var isMob = !!(window.KyokoNative || (window.matchMedia && window.matchMedia('(max-width: 899px)').matches));
    if (isMob && kind !== 'error' && !opts.important) {
      if (_MOB_NOISY_RX.test(text.trim())) return;
    }
    var el = document.createElement('div');
    el.className = 'toast ' + kind + (isMob ? ' toast-mobile' : '');
    el.setAttribute('role', kind === 'error' ? 'alert' : 'status');
    var codeHtml = kind === 'error' ? '<span class="toast-code">' + window.kyokoErrorCode(text, opts.code) + '</span>' : '';
    el.innerHTML = '<span class="toast-icon">' + I(kind === 'error' ? 'triangle-alert' : (kind === 'success' ? 'circle-check' : 'info'), 15) + '</span>' + codeHtml + '<span class="toast-text"></span><button type="button" class="toast-close" aria-label="Dismiss">' + I('x', 14) + '</button>';
    el.querySelector('.toast-text').textContent = text;
    var dead = false;
    function kill() {
      if (dead) return;
      dead = true;
      el.classList.add('leaving');
      setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 180);
    }
    el.querySelector('.toast-close').addEventListener('click', kill);
    if (isMob) {
      el.addEventListener('click', kill);
      while (box.firstChild) box.removeChild(box.firstChild);
    }
    box.appendChild(el);
    while (box.children.length > (isMob ? 1 : 4)) box.removeChild(box.firstChild);
    setTimeout(kill, kind === 'error' ? (isMob ? 4200 : 5200) : (isMob ? 2400 : 3200));
  };

  /* ---------- API ---------- */
  window.api = async function (endpoint, payload, opts) {
    var ep = String(endpoint || '').replace(/^\/?api\//, '').replace(/^\/+/, '');
    var timeoutMs = (opts && opts.timeoutMs) || 20000;
    var ac = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var timer = ac ? setTimeout(function () { try { ac.abort(); } catch (e) {} }, timeoutMs) : null;
    try {
      if (!K.standalone && window.google && google.colab && google.colab.kernel) {
        if (timer) clearTimeout(timer);
        var r0 = await google.colab.kernel.invokeFunction('kyoko.' + ep, payload ? [payload] : [], {});
        return (r0 && r0.data && r0.data['application/json']) || {};
      }
      var res = await fetch('/api/' + ep, {
        method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-Kyoko-Token': K.token || '' },
        body: JSON.stringify(payload || {}),
        signal: ac ? ac.signal : undefined
      });
      if (timer) clearTimeout(timer);
      var data = await res.json().catch(function () { return { ok: false, error: 'HTTP ' + res.status }; });
      if (!res.ok && !data.error) data.error = 'HTTP ' + res.status;
      if (res.status === 429 || res.status === 401 || res.status === 403) { data.ok = false; }
      return data;
    } catch (e) {
      if (timer) clearTimeout(timer);
      if (e && e.name === 'AbortError') return { ok: false, timeout: true, error: 'Request timed out.' };
      return { ok: false, offline: true, error: 'Cannot reach the local Kyoko server.' };
    }
  };
  var _HIST_MUT_ACTS = { delete_history: 1, bulk_delete_history: 1, delete_history_range: 1, clear_history: 1, rename_history: 1, panic_wipe: 1, delete_all_user_data: 1 };
  window.act = function (action, extra, opts) {
    return api('action', Object.assign({ action: action }, extra || {}), opts).then(function (r) {
      if ((action === 'delete_all_user_data' || action === 'panic_wipe') && r && r.ok && window.clearKyokoClientStorage) {
        window.clearKyokoClientStorage();
      }
      if (Object.prototype.hasOwnProperty.call(_HIST_MUT_ACTS, action) && r && r.ok && typeof window.refreshSidebarRecents === 'function') window.refreshSidebarRecents();
      return r;
    });
  };
  window.colabDownload = async function (path) {
    if (!path) return;
    if (!K.standalone && window.google && google.colab && google.colab.kernel) {
      var r = await api('colab_download', { path: path });
      if (r && r.ok) toast('Browser download triggered', 'success');
      else toast((r && r.error) || 'Could not download file from Colab', 'error');
      return;
    }
    window.open('/download_file?path=' + encodeURIComponent(path), '_blank', 'noopener,noreferrer');
  };

  /* ---------- Extension auto-pair bridge (loopback only, scoped token) ---------- */
  var _extPairInFlight = false;
  function postExtToken() {
    if (location.hostname !== '127.0.0.1' && location.hostname !== 'localhost') return;
    if (_extPairInFlight) return;
    _extPairInFlight = true;
    api('ext_token', {}).then(function (r) {
      if (!r || !r.ok || !r.token) return;
      window.postMessage({
        type: 'KYOKO_EXT_TOKEN',
        token: r.token,
        port: Number(r.port || location.port || 6888),
        origin: location.origin,
        engineMode: (K.settings && K.settings.torrent_engine_mode) || 'auto',
        customSearchUrls: (K.settings && K.settings.custom_search_urls) || []
      }, location.origin);
    }).catch(function () {}).finally(function () { _extPairInFlight = false; });
  }
  window.postExtToken = postExtToken;
  window.addEventListener('message', function (ev) {
    if (ev.source !== window || ev.origin !== location.origin || location.origin === 'null' || !ev.data) return;
    if (ev.data.type === 'KYOKO_EXT_HELLO') postExtToken();
  });

  /* ---------- Touch Detection & Keyboard-Safe Focus ---------- */
  window.__isTouchDevice = function () {
    return !!((window.innerWidth <= 899) ||
      (window.matchMedia && window.matchMedia('(pointer: coarse)').matches));
  };
  window.safeFocus = function (node) {
    if (!node || window.__isTouchDevice()) return;
    try { node.focus(); } catch (e) {}
  };

  /* ---------- Clipboard (Native Android Bridge + Web API + Fallback) ---------- */
  window.copyText = async function (text) {
    text = String(text == null ? '' : text);
    try {
      if (window.KyokoNative && typeof window.KyokoNative.copyText === 'function') {
        if (window.KyokoNative.copyText(text)) return true;
      }
    } catch (e0) {}
    try {
      if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
    } catch (e) { /* fall through */ }
    try {
      var ta = document.createElement('textarea');
      ta.value = text; ta.setAttribute('readonly', ''); ta.style.cssText = 'position:fixed;left:-9999px;top:0;opacity:0';
      document.body.appendChild(ta); ta.select(); var ok = document.execCommand('copy'); document.body.removeChild(ta);
      return !!ok;
    } catch (e2) { return false; }
  };
  window.readClipboardText = async function () {
    try {
      if (window.KyokoNative && typeof window.KyokoNative.readClipboard === 'function') {
        return String(window.KyokoNative.readClipboard() || '');
      }
    } catch (e0) {}
    if (navigator.clipboard && navigator.clipboard.readText) {
      return String(await navigator.clipboard.readText() || '');
    }
    throw new Error('Clipboard read unavailable');
  };
  document.addEventListener('click', function (e) {
    if (e.target.closest && e.target.closest('[data-open-cookies]')) {
      e.preventDefault();
      if (window.openCookiePrefs) window.openCookiePrefs();
      return;
    }
    var b = e.target.closest ? e.target.closest('[data-copy],[data-copy-target]') : null;
    if (!b) return;
    var txt = b.getAttribute('data-copy');
    if (txt == null) { var t = document.getElementById(b.getAttribute('data-copy-target')); txt = t ? (t.value != null && t.tagName !== 'PRE' && t.tagName !== 'CODE' ? t.value : t.textContent) : ''; }
    copyText(txt).then(function (ok) {
      var sp = b.querySelector('span');
      if (sp) { var prev = sp.getAttribute('data-prev') || sp.textContent; sp.setAttribute('data-prev', prev); sp.textContent = ok ? 'Copied' : 'Copy failed'; setTimeout(function () { sp.textContent = prev; }, 1500); }
      else toast(ok ? 'Copied to clipboard' : 'Copy failed', ok ? 'success' : 'error');
    });
  });

  /* ---------- Search inputs ---------- */
  window.bindSearch = function (root, onChange, wait) {
    var input = root.querySelector('input'); var clr = root.querySelector('.clear');
    var fire = debounce(function () { onChange(input.value.trim()); }, wait == null ? 180 : wait);
    function sync() { root.classList.toggle('has-value', !!input.value); }
    input.addEventListener('input', function () { sync(); fire(); });
    input.addEventListener('keydown', function (e) { if (e.key === 'Escape' && input.value) { input.value = ''; sync(); onChange(''); e.stopPropagation(); } });
    if (clr) clr.addEventListener('click', function () { input.value = ''; sync(); onChange(''); safeFocus(input); });
    sync();
    return { input: input, sync: sync };
  };
