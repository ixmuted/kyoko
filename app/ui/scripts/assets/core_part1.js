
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
    if (explicit != null) {
      var ex = String(explicit).trim().match(/^(?:ERROR:\s*)?(\d{6})$/i);
      if (ex) return 'ERROR: ' + ex[1];
    }
    var s = String(msg || '').toLowerCase();
    var inlineCode = s.match(/\berror:\s*(\d{6})\b/i);
    if (inlineCode) return 'ERROR: ' + inlineCode[1];
    if (/daemon/.test(s)) return 'ERROR: 100004';
    if (/localhost hostname|loopback|127\.0\.0\.1|::1/.test(s)) return 'ERROR: 100011';
    if (/own port|self-referential port/.test(s)) return 'ERROR: 100012';
    if (/cloud metadata|169\.254\.169\.254|link-local|internal hostname|\.internal\b/.test(s)) return 'ERROR: 100013';
    if (/cross-host redirect/.test(s)) return 'ERROR: 100014';
    if (/too many redirects|redirect missing|invalid redirect/.test(s)) return 'ERROR: 100015';
    if (/only http:\/\/ and https:\/\/|unsupported scheme|unsafe scheme/.test(s)) return 'ERROR: 100016';
    if (/kill.?switch/.test(s)) return 'ERROR: 100020';
    if (/socks|pysocks|tor proxy|tor /.test(s)) return 'ERROR: 100022';
    if (/certificate verify failed|ssl cert|invalid certificate|self-signed/.test(s)) return 'ERROR: 100031';
    if (/tls handshake|ssl handshake|handshake failure/.test(s)) return 'ERROR: 100032';
    if (/http 404|404 not found/.test(s)) return 'ERROR: 100033';
    if (/http 408|request timeout/.test(s)) return 'ERROR: 100034';
    if (/http 500|internal server error/.test(s)) return 'ERROR: 100035';
    if (/http 502|bad gateway/.test(s)) return 'ERROR: 100036';
    if (/http 503|service unavailable/.test(s)) return 'ERROR: 100037';
    if (/http 504|gateway timeout/.test(s)) return 'ERROR: 100038';
    if (/connection refused|econnrefused/.test(s)) return 'ERROR: 100039';
    if (/connection reset|econnreset/.test(s)) return 'ERROR: 100040';
    if (/broken pipe|epipe/.test(s)) return 'ERROR: 100041';
    if (/ipv6 unavailable|ipv6 not supported|address family not supported/.test(s)) return 'ERROR: 100042';
    if (/dual-stack.*fail|ipv4 fallback failed/.test(s)) return 'ERROR: 100043';
    if (/utp.*bind|udp.*bind.*fail/.test(s)) return 'ERROR: 100044';
    if (/utp.*proxy|utp.*disabled.*anon|utp.*leak/.test(s)) return 'ERROR: 100045';
    if (/utp.*timeout|utp.*handshake/.test(s)) return 'ERROR: 100046';
    if (/webseed.*https|web seed.*https|insecure webseed/.test(s)) return 'ERROR: 100047';
    if (/webseed.*ssrf|webseed.*private|web seed.*blocked/.test(s)) return 'ERROR: 100048';
    if (/webseed.*credential|webseed.*username|webseed.*password/.test(s)) return 'ERROR: 100049';
    if (/too many webseeds|webseed.*limit/.test(s)) return 'ERROR: 100050';
    if (/webseed.*unreachable|webseed.*fail/.test(s)) return 'ERROR: 100051';
    if (/webseed.*hash|webseed.*corrupt/.test(s)) return 'ERROR: 100052';
    if (/upnp.*discover|no upnp gateway|igd not found/.test(s)) return 'ERROR: 100053';
    if (/upnp.*reject|upnp.*mapping.*fail/.test(s)) return 'ERROR: 100054';
    if (/nat-?pmp/.test(s)) return 'ERROR: 100055';
    if (/dht.*bootstrap|dht.*init/.test(s)) return 'ERROR: 100056';
    if (/dht.*anonymous|dht disabled/.test(s)) return 'ERROR: 100057';
    if (/lpd.*anonymous|lsd.*disabled/.test(s)) return 'ERROR: 100058';
    if (/pex.*private|private torrent.*pex/.test(s)) return 'ERROR: 100059';
    if (/doh.*fail|dns-over-https/.test(s)) return 'ERROR: 100060';
    if (/dns rebind|rebind/.test(s)) return 'ERROR: 100061';
    if (/net_interface|interface.*bind|no such device/.test(s)) return 'ERROR: 100062';
    if (/407|proxy auth/.test(s)) return 'ERROR: 100063';
    if (/dns leak|remote dns/.test(s)) return 'ERROR: 100064';
    if (/address already in use|eaddrinuse|port.*in use/.test(s)) return 'ERROR: 100065';
    if (/too many failed|locked out|wait \d+s/.test(s)) return 'ERROR: 200002';
    if (/origin|csrf|host header/.test(s)) return 'ERROR: 200003';
    if (/handshake|pairing|pair/.test(s)) return 'ERROR: 200004';
    if (/extension token|master token|scope/.test(s)) return 'ERROR: 200005';
    if (/search rate limit/.test(s)) return 'ERROR: 200010';
    if (/daily search/.test(s)) return 'ERROR: 200011';
    if (/active queue limit/.test(s)) return 'ERROR: 200013';
    if (/too many (files|items|torrent files) in one batch/.test(s)) return 'ERROR: 200014';
    if (/session.*expired|token expired/.test(s)) return 'ERROR: 200016';
    if (/token revoked|revoked token/.test(s)) return 'ERROR: 200017';
    if (/max.*extension tokens|32 active tokens/.test(s)) return 'ERROR: 200018';
    if (/missing.*token|x-kyoko-token/.test(s)) return 'ERROR: 200019';
    if (/invalid host|disallowed host/.test(s)) return 'ERROR: 200020';
    if (/lan.*disabled|lan_enabled/.test(s)) return 'ERROR: 200021';
    if (/not in.*allowlist|lan_allowed_ips|ip not allowed/.test(s)) return 'ERROR: 200022';
    if (/lan.*tls.*cert|tls certificate.*missing/.test(s)) return 'ERROR: 200023';
    if (/tls.*key.*unreadable|private key.*fail/.test(s)) return 'ERROR: 200024';
    if (/nonce expired|pairing.*expired/.test(s)) return 'ERROR: 200025';
    if (/pairing.*signature|hmac.*mismatch/.test(s)) return 'ERROR: 200026';
    if (/daily api|api.*daily.*limit/.test(s)) return 'ERROR: 200027';
    if (/burst.*limit|slow down/.test(s)) return 'ERROR: 200028';
    if (/concurrent upload|too many uploads/.test(s)) return 'ERROR: 200029';
    if (/concurrent search|search already running/.test(s)) return 'ERROR: 200030';
    if (/daily data.*cap|daily data.*reached/.test(s)) return 'ERROR: 200031';
    if (/storage quota|max_storage_limit.*reached/.test(s)) return 'ERROR: 200032';
    if (/invalid.*speed|invalid.*bandwidth|speed limit/.test(s)) return 'ERROR: 200033';
    if (/alt.*schedule|schedule.*time/.test(s)) return 'ERROR: 200034';
    if (/invalid.*api key|api key.*format/.test(s)) return 'ERROR: 200035';
    if (/virustotal.*quota|virustotal.*429/.test(s)) return 'ERROR: 200036';
    if (/malwarebazaar.*auth|malwarebazaar.*401/.test(s)) return 'ERROR: 200037';
    if (/colab.*auth|colab.*proxy/.test(s)) return 'ERROR: 200038';
    if (/webhook.*auth|webhook.*401/.test(s)) return 'ERROR: 200039';
    if (/token.*rotat/.test(s)) return 'ERROR: 200040';
    if (/read-only scope|write not permitted/.test(s)) return 'ERROR: 200041';
    if (/malformed json|invalid json|json decode/.test(s)) return 'ERROR: 200042';
    if (/json.*depth|nesting depth/.test(s)) return 'ERROR: 200043';
    if (/json.*node|too many json/.test(s)) return 'ERROR: 200044';
    if (/header.*too large|431/.test(s)) return 'ERROR: 200045';
    if (/405|method not allowed/.test(s)) return 'ERROR: 200046';
    if (/provide at least|enter a url|empty url|select a local/.test(s)) return 'ERROR: 300001';
    if (/invalid category|category.*name/.test(s)) return 'ERROR: 300005';
    if (/max.*storage limit|storage limit/.test(s)) return 'ERROR: 300011';
    if (/daily data/.test(s)) return 'ERROR: 300012';
    if (/outside allowed|must be inside|outside download workspace/.test(s)) return 'ERROR: 300014';
    if (/strict protection blocked/.test(s)) return 'ERROR: 300021';
    if (/blocked opening.*unsafe executable/.test(s)) return 'ERROR: 300022';
    if (/zip.?bomb|symlink|traversal/.test(s)) return 'ERROR: 300023';
    if (/infohash.*length|invalid hash length/.test(s)) return 'ERROR: 300025';
    if (/base32.*invalid|invalid base32/.test(s)) return 'ERROR: 300026';
    if (/btmh.*invalid|invalid.*multihash/.test(s)) return 'ERROR: 300027';
    if (/pure.*v2.*not.*support|btv2.*unsupported|bep 52.*unsupported/.test(s)) return 'ERROR: 300028';
    if (/invalid bencode|bencode.*syntax|unterminated (list|dict)/.test(s)) return 'ERROR: 300029';
    if (/non-canonical bencode|non-canonical string/.test(s)) return 'ERROR: 300030';
    if (/strictly sorted|duplicate.*key|unsorted.*dict/.test(s)) return 'ERROR: 300031';
    if (/bencode.*depth/.test(s)) return 'ERROR: 300032';
    if (/trailing bytes/.test(s)) return 'ERROR: 300033';
    if (/infohash.*mismatch|digest.*mismatch/.test(s)) return 'ERROR: 300034';
    if (/null byte|\\x00/.test(s)) return 'ERROR: 300035';
    if (/bidi|bidirectional|rtlo/.test(s)) return 'ERROR: 300036';
    if (/reserved.*name|reserved filename/.test(s)) return 'ERROR: 300037';
    if (/hidden files and folders are blocked|dotfile/.test(s)) return 'ERROR: 300038';
    if (/state directory is blocked|state dir/.test(s)) return 'ERROR: 300039';
    if (/root escape|escapes.*root/.test(s)) return 'ERROR: 300040';
    if (/read-only file system|erofs/.test(s)) return 'ERROR: 300041';
    if (/file.*locked|sharing violation|ebusy/.test(s)) return 'ERROR: 300042';
    if (/i\/o error|read error|eio/.test(s)) return 'ERROR: 300043';
    if (/write error|failed writing/.test(s)) return 'ERROR: 300044';
    if (/pre-?allocat|fallocate/.test(s)) return 'ERROR: 300045';
    if (/partial.*missing|missing.*disk/.test(s)) return 'ERROR: 300046';
    if (/magic.?byte|spoofed extension|disguised executable/.test(s)) return 'ERROR: 300047';
    if (/disguised archive|polyglot/.test(s)) return 'ERROR: 300048';
    if (/double extension/.test(s)) return 'ERROR: 300049';
    if (/script payload|shebang/.test(s)) return 'ERROR: 300050';
    if (/deep content scan|threat detected/.test(s)) return 'ERROR: 300051';
    if (/reputation match|flagged by virustotal|flagged by malwarebazaar/.test(s)) return 'ERROR: 300052';
    if (/blocked extension|blocked_extensions/.test(s)) return 'ERROR: 300053';
    if (/unsupported vault|unknown vault format/.test(s)) return 'ERROR: 300054';
    if (/aad.*mismatch|context mismatch/.test(s)) return 'ERROR: 300055';
    if (/kdf.*bound|argon2.*bound|pbkdf2.*bound/.test(s)) return 'ERROR: 300056';
    if (/sha-?512.*mismatch|vault.*integrity/.test(s)) return 'ERROR: 300057';
    if (/vault.*corrupt|vault.*truncat/.test(s)) return 'ERROR: 300058';
    if (/key derivation|argon2.*fail|pbkdf2.*fail/.test(s)) return 'ERROR: 300059';
    if (/no valid.*items|batch.*empty/.test(s)) return 'ERROR: 300060';
    if (/timed out fetching torrent metadata|metadata.*timed? out|fetching.*metadata.*timeout/.test(s)) return 'ERROR: 400012';
    if (/initializing|not ready/.test(s)) return 'ERROR: 400001';
    if (/handle not found|job not found|transfer not found/.test(s)) return 'ERROR: 400002';
    if (/too many (items|paths) selected for zip|10,?000/.test(s)) return 'ERROR: 400007';
    if (/no app can open/.test(s)) return 'ERROR: 400010';
    if (/google drive|drive upload|drive is not connected/.test(s)) return 'ERROR: 400011';
    if (/no peers|0 peers|no seeders/.test(s)) return 'ERROR: 400013';
    if (/tracker.*failure|tracker returned error/.test(s)) return 'ERROR: 400014';
    if (/all trackers.*failed|no working tracker/.test(s)) return 'ERROR: 400015';
    if (/peer handshake|protocol error/.test(s)) return 'ERROR: 400016';
    if (/encryption required|require_crypto/.test(s)) return 'ERROR: 400017';
    if (/already in queue/.test(s)) return 'ERROR: 400018';
    if (/already on disk|dedupe/.test(s)) return 'ERROR: 400019';
    if (/piece.*hash.*fail|hash check fail/.test(s)) return 'ERROR: 400020';
    if (/recheck.*fail/.test(s)) return 'ERROR: 400021';
    if (/invalid file index|select-file/.test(s)) return 'ERROR: 400022';
    if (/select at least one file/.test(s)) return 'ERROR: 400023';
    if (/sequential.*unsupported/.test(s)) return 'ERROR: 400024';
    if (/super-?seeding.*unsupported/.test(s)) return 'ERROR: 400025';
    if (/engine restart failed|session restart/.test(s)) return 'ERROR: 400026';
    if (/shutdown.*timeout/.test(s)) return 'ERROR: 400027';
    if (/libtorrent.*init|libtorrent.*import/.test(s)) return 'ERROR: 400028';
    if (/aria2.*rpc|aria2\./.test(s)) return 'ERROR: 400029';
    if (/aria2.*exit|aria2.*stopped/.test(s)) return 'ERROR: 400030';
    if (/rqbit.*init|session::new/.test(s)) return 'ERROR: 400031';
    if (/fastresume.*corrupt/.test(s)) return 'ERROR: 400032';
    if (/queue.*corrupt|settings\.json\.corrupt/.test(s)) return 'ERROR: 400033';
    if (/restore.*partial|could not restore/.test(s)) return 'ERROR: 400034';
    if (/archiving cancelled/.test(s)) return 'ERROR: 400035';
    if (/decompression.*limit|gzip.*limit|bomb/.test(s)) return 'ERROR: 400036';
    if (/zip.*64 gb|zip.*size.*limit/.test(s)) return 'ERROR: 400037';
    if (/zip.*write.*fail/.test(s)) return 'ERROR: 400038';
    if (/drive.*not mounted|mount.*drive/.test(s)) return 'ERROR: 400039';
    if (/drive upload cancelled/.test(s)) return 'ERROR: 400040';
    if (/insufficient drive storage/.test(s)) return 'ERROR: 400041';
    if (/wss:\/\/.*disconnect|webrtc.*tracker/.test(s)) return 'ERROR: 400042';
    if (/rtcpeerconnection|ice.*fail/.test(s)) return 'ERROR: 400043';
    if (/webrtc mode is enabled/.test(s)) return 'ERROR: 400044';
    if (/search query.*empty|search query.*too long/.test(s)) return 'ERROR: 400045';
    if (/indexer.*timed? out/.test(s)) return 'ERROR: 400046';
    if (/indexer.*parse|malformed.*results/.test(s)) return 'ERROR: 400047';
    if (/rss.*parse|invalid.*feed|xml.*error/.test(s)) return 'ERROR: 400048';
    if (/too many rss|rss.*limit/.test(s)) return 'ERROR: 400049';
    if (/rss.*poll.*fail/.test(s)) return 'ERROR: 400050';
    if (/regex.*error|invalid regular expression/.test(s)) return 'ERROR: 400051';
    if (/no source uri/.test(s)) return 'ERROR: 400052';
    if (/untrusted update url/.test(s)) return 'ERROR: 500001';
    if (/missing sha-?256/.test(s)) return 'ERROR: 500002';
    if (/checksum.*fail|sha-?256.*fail/.test(s)) return 'ERROR: 500003';
    if (/in-app updates are disabled|colab/.test(s)) return 'ERROR: 500005';
    if (/apk.*signature|signing.*mismatch/.test(s)) return 'ERROR: 500007';
    if (/tamper/.test(s)) return 'ERROR: 500008';
    if (/release.*unavailable|no releases found/.test(s)) return 'ERROR: 500009';
    if (/github.*rate limit/.test(s)) return 'ERROR: 500010';
    if (/update.*interrupt|download.*aborted/.test(s)) return 'ERROR: 500011';
    if (/update.*corrupt|bad zip file/.test(s)) return 'ERROR: 500012';
    if (/overlay_manifest\.json.*missing/.test(s)) return 'ERROR: 500013';
    if (/overlay.*escape|overlay.*traversal/.test(s)) return 'ERROR: 500014';
    if (/rollback.*fail/.test(s)) return 'ERROR: 500015';
    if (/storage permission|manage_external_storage/.test(s)) return 'ERROR: 500016';
    if (/notification permission|post_notifications/.test(s)) return 'ERROR: 500017';
    if (/foreground service|background.*restrict/.test(s)) return 'ERROR: 500018';
    if (/battery saver/.test(s)) return 'ERROR: 500019';
    if (/metered/.test(s)) return 'ERROR: 500020';
    if (/thermal/.test(s)) return 'ERROR: 500021';
    if (/out of memory|oom|low memory/.test(s)) return 'ERROR: 500022';
    if (/uniffi|native library|unsatisfiedlinkerror/.test(s)) return 'ERROR: 500023';
    if (/worker cancelled|coroutine.*cancel/.test(s)) return 'ERROR: 500024';
    if (/copy failed|clipboard/.test(s)) return 'ERROR: 500025';
    if (/qr.*fail|qr.*too long/.test(s)) return 'ERROR: 500026';
    if (/share intent|could not read shared/.test(s)) return 'ERROR: 500027';
    if (/content:\/\/|content uri/.test(s)) return 'ERROR: 500028';
    if (/saf.*permission|persisted uri/.test(s)) return 'ERROR: 500029';
    if (/file picker.*unavailable|tkinter/.test(s)) return 'ERROR: 500030';
    if (/browser.*open.*fail|xdg-open/.test(s)) return 'ERROR: 500031';
    if (/reveal.*fail|open folder.*fail/.test(s)) return 'ERROR: 500032';
    if (/lock.*timeout|mutex.*poison/.test(s)) return 'ERROR: 500033';
    if (/clock skew|system time/.test(s)) return 'ERROR: 500034';
    if (/path not found|source.*not found/.test(s)) return 'ERROR: 600001';
    if (/refusing to build torrent from a symbolic link/.test(s)) return 'ERROR: 600002';
    if (/no files to package|directory is empty|empty folder/.test(s)) return 'ERROR: 600003';
    if (/invalid piece|piece_length/.test(s)) return 'ERROR: 600004';
    if (/hashing failed|sha1.*read.*fail/.test(s)) return 'ERROR: 600005';
    if (/hashing cancelled/.test(s)) return 'ERROR: 600006';
    if (/bencode.*write|serialize.*torrent/.test(s)) return 'ERROR: 600007';
    if (/write.*\.torrent|save.*\.torrent/.test(s)) return 'ERROR: 600008';
    if (/invalid.*torrent name/.test(s)) return 'ERROR: 600009';
    if (/no valid trackers/.test(s)) return 'ERROR: 600010';
    if (/invalid tracker/.test(s)) return 'ERROR: 600011';
    if (/invalid webseed|invalid web seed/.test(s)) return 'ERROR: 600012';
    if (/invalid.*batch|batch_id/.test(s)) return 'ERROR: 600013';
    if (/batch.*expired|staging.*expired/.test(s)) return 'ERROR: 600014';
    if (/batch.*missing|no staged files/.test(s)) return 'ERROR: 600015';
    if (/chunk.*write|upload failed \(5/.test(s)) return 'ERROR: 600016';
    if (/upload timed out|upload interrupted/.test(s)) return 'ERROR: 600017';
    if (/batch exceeds 2 gb/.test(s)) return 'ERROR: 600018';
    if (/up to 200 files per batch/.test(s)) return 'ERROR: 600019';
    if (/published torrent not found|upload.*not found/.test(s)) return 'ERROR: 600020';
    if (/rename failed/.test(s)) return 'ERROR: 600021';
    if (/could not remove|delete.*upload.*fail/.test(s)) return 'ERROR: 600022';
    if (/start seeding.*fail|could not seed/.test(s)) return 'ERROR: 600023';
    if (/stop seeding.*fail/.test(s)) return 'ERROR: 600024';
    if (/source.*missing|seed.*source/.test(s)) return 'ERROR: 600025';
    if (/seed.*timer|seed_time/.test(s)) return 'ERROR: 600026';
    if (/seed ratio.*reached/.test(s)) return 'ERROR: 600027';
    if (/private torrent.*tracker/.test(s)) return 'ERROR: 600028';
    if (/preview.*unsupported|cannot preview/.test(s)) return 'ERROR: 600029';
    if (/416|range not satisfiable/.test(s)) return 'ERROR: 600030';
    if (/external file.*delete|failed.*deleting.*files/.test(s)) return 'ERROR: 600031';
    if (/no internet|offline|network is unreachable/.test(s)) return 'ERROR: 100001';
    if (/timed? out|timeout/.test(s)) return 'ERROR: 100002';
    if (/resolve|dns|unreachable|failed to fetch|network error/.test(s)) return 'ERROR: 100003';
    if (/ssrf|non-public|\.local hostname|private ip|lan address/.test(s)) return 'ERROR: 100010';
    if (/proxy/.test(s)) return 'ERROR: 100021';
    if (/returned http \d{3}/.test(s)) return 'ERROR: 100030';
    if (/unauthor|invalid.*token|401|403|forbidden/.test(s)) return 'ERROR: 200001';
    if (/rate limit|too many requests|429/.test(s)) return 'ERROR: 200012';
    if (/too large|exceeds|safety limit|64 mb|2 gb|length limit/.test(s)) return 'ERROR: 200015';
    if (/unrecognized input|invalid magnet|invalid infohash|magnet|infohash/.test(s)) return 'ERROR: 300002';
    if (/invalid.*torrent|corrupt.*torrent|corrupt/.test(s)) return 'ERROR: 300003';
    if (/invalid (value|theme|url)|24-hour time/.test(s)) return 'ERROR: 300004';
    if (/not enough storage|low storage|insufficient.*storage|disk.*full|no space|space/.test(s)) return 'ERROR: 300010';
    if (/not found|moved or deleted|no existing files/.test(s)) return 'ERROR: 300013';
    if (/rename|permission denied|read-only|cannot write/.test(s)) return 'ERROR: 300015';
    if (/malware|disguised|lure|security shield|suspicious executable/.test(s)) return 'ERROR: 300020';
    if (/decryption failed|passphrase|vault/.test(s)) return 'ERROR: 300024';
    if (/cannot be paused|cannot be resumed|pause|resume|recheck|force start/.test(s)) return 'ERROR: 400003';
    if (/torrent creation|could not create torrent|publish/.test(s)) return 'ERROR: 400004';
    if (/tracker|reannounce/.test(s)) return 'ERROR: 400005';
    if (/archive error|zip.*error|zip/.test(s)) return 'ERROR: 400006';
    if (/webrtc|webtorrent/.test(s)) return 'ERROR: 400008';
    if (/custom search|rss|invalid regex/.test(s)) return 'ERROR: 400009';
    if (/overlay/.test(s)) return 'ERROR: 500004';
    if (/low battery|battery/.test(s)) return 'ERROR: 500006';
    return 'ERROR: 900000';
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
