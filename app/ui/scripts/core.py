CORE_JS_PART1 = r"""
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
  window.makeMatcher = function (q) {
    q = String(q || '').trim();
    if (!q) return function () { return true; };
    var rx = null;
    if (/[.*+?^${}()|[\]\\]/.test(q) && _isSafeRegex(q)) {
      try { rx = new RegExp(q, 'i'); } catch (e) { rx = null; }
    }
    var lowQ = q.toLowerCase();
    var toks = lowQ.split(/[\s._\-\/]+/).filter(Boolean);
    return function (text) {
      var s = String(text == null ? '' : text);
      var low = s.toLowerCase();
      if (low.indexOf(lowQ) !== -1) return true;
      if (rx && s.length <= 4096 && rx.test(s)) return true;
      for (var i = 0; i < toks.length; i++) if (low.indexOf(toks[i]) === -1) return false;
      return true;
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
  var _HIST_MUT_ACTS = { delete_history: 1, bulk_delete_history: 1, delete_history_range: 1, clear_history: 1, panic_wipe: 1, delete_all_user_data: 1 };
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
"""

CORE_JS_PART2 = r"""
  /* ---------- Floating action menu (kebabs) ---------- */
  var menuPop = null;
  function ensureMenu() {
    if (menuPop) return menuPop;
    menuPop = document.createElement('div');
    menuPop.className = 'menu-pop popover-surface';
    menuPop.setAttribute('role', 'menu');
    menuPop.setAttribute('data-open', 'false');
    document.body.appendChild(menuPop);
    return menuPop;
  }
  window.KMenu = {
    anchor: null,
    close: function () {
      if (menuPop) { menuPop.classList.remove('active'); menuPop.setAttribute('data-open', 'false'); }
      if (this.anchor) this.anchor.setAttribute('aria-expanded', 'false');
      this.anchor = null;
    },
    open: function (anchor, items) {
      var pop = ensureMenu();
      if (this.anchor === anchor && pop.getAttribute('data-open') === 'true') { this.close(); return; }
      this.close(); closeAllSelects(); pop.innerHTML = '';
      items.forEach(function (it) {
        if (!it || it.hidden) return;
        if (it.sep) { var s = document.createElement('div'); s.className = 'menu-sep'; pop.appendChild(s); return; }
        var b = document.createElement('button');
        b.type = 'button'; b.className = 'menu-item' + (it.danger ? ' danger' : '') + (it.disabled ? ' is-disabled' : ''); b.setAttribute('role', 'menuitem');
        if (it.disabled) { b.disabled = true; b.setAttribute('aria-disabled', 'true'); }
        b.innerHTML = I(it.icon || 'circle-dot', 15) + '<span>' + esc(it.label) + '</span>';
        b.addEventListener('click', function () { if (it.disabled || b.disabled) return; KMenu.close(); try { it.onClick && it.onClick(); } catch (err) { console.error(err); } });
        pop.appendChild(b);
      });
      pop.classList.add('active'); pop.setAttribute('data-open', 'true');
      this.anchor = anchor; if (anchor) anchor.setAttribute('aria-expanded', 'true'); this.place();
    },
    place: function () {
      var pop = menuPop, anchor = this.anchor; if (!pop || !anchor) return;
      var isMob = !!(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone()), bottomSafe = isMob ? 96 : 12;
      var maxH = Math.max(140, window.innerHeight - bottomSafe - 24); pop.style.maxHeight = maxH + 'px'; pop.style.overflowY = 'auto';
      var r = anchor.getBoundingClientRect(), pw = pop.offsetWidth || 230, ph = Math.min(pop.offsetHeight || 180, maxH);
      var left = Math.min(Math.max(12, r.right - pw), window.innerWidth - pw - (isMob ? 18 : 8));
      var spaceBelow = window.innerHeight - bottomSafe - r.bottom - 6, flipUp = (spaceBelow < ph && (r.top - 18) > spaceBelow);
      var top = Math.min(Math.max(12, flipUp ? (r.top - ph - 6) : (r.bottom + 6)), Math.max(12, window.innerHeight - bottomSafe - ph));
      pop.style.transformOrigin = flipUp ? 'bottom right' : 'top right'; pop.style.left = Math.round(left) + 'px'; pop.style.top = Math.round(top) + 'px';
    }
  };
  /* ---------- Custom dropdown: replaces every native <select> ---------- */
  var selPop = null, selCur = null, valueDesc = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
  function ensureSelPop() {
    if (selPop) return selPop;
    selPop = document.createElement('div'); selPop.className = 'kdd-pop'; selPop.setAttribute('role', 'listbox');
    document.body.appendChild(selPop); return selPop;
  }
  function closeAllSelects() {
    if (selPop) selPop.classList.remove('active');
    if (selCur) { selCur.wrap.classList.remove('open'); selCur.trigger.setAttribute('aria-expanded', 'false'); }
    selCur = null;
  }
  function selSync(st) {
    var sel = st.sel, opt = sel.options[sel.selectedIndex], lab = st.label;
    if (opt && (opt.value !== '' || opt.text)) { lab.textContent = opt.text; lab.classList.toggle('ph', opt.value === '' && !!sel.dataset.placeholder); }
    else { lab.textContent = sel.dataset.placeholder || 'Select'; lab.classList.add('ph'); }
    st.trigger.disabled = sel.disabled;
  }
  function selPosition(st) {
    var pop = selPop, r = st.trigger.getBoundingClientRect();
    var isMob = !!(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone());
    if (isMob) {
      var pw = Math.min(Math.max(220, Math.round(window.innerWidth * 0.56)), window.innerWidth - 36);
      pop.style.width = pw + 'px';
      pop.style.minWidth = pw + 'px';
      pop.style.maxWidth = (window.innerWidth - 36) + 'px';
      var ph = Math.min(pop.offsetHeight || 260, Math.round(window.innerHeight * 0.62));
      var top = r.bottom + 6, flipUp = false;
      if (top + ph > window.innerHeight - 16 && r.top > ph + 16) { top = Math.max(12, r.top - ph - 6); flipUp = true; }
      var left = Math.max(12, Math.min(r.right - pw, window.innerWidth - pw - 18));
      pop.style.transformOrigin = flipUp ? 'bottom right' : 'top right';
      pop.style.right = 'auto'; pop.style.bottom = 'auto';
      pop.style.top = Math.round(Math.max(12, top)) + 'px';
      pop.style.left = Math.round(left) + 'px';
    } else {
      pop.style.width = '';
      pop.style.minWidth = r.width + 'px'; pop.style.maxWidth = Math.max(r.width, 320) + 'px';
      var phD = pop.offsetHeight, topD = r.bottom + 6;
      if (topD + phD > window.innerHeight - 8 && r.top > phD + 12) topD = r.top - phD - 6;
      pop.style.top = Math.max(8, topD) + 'px'; pop.style.left = Math.max(8, Math.min(r.left, window.innerWidth - pop.offsetWidth - 8)) + 'px';
    }
  }
  function selRenderOptions(st, pop) {
    var key = Array.prototype.map.call(st.sel.options, function (o) { return o.value + '|' + o.text + '|' + (o.disabled ? 1 : 0) + '|' + (o.hidden ? 1 : 0); }).join('\n');
    if (pop.__stRef === st && pop.__optsKey === key) {
      Array.prototype.forEach.call(pop.children, function (d) {
        var o = st.sel.options[Number(d.getAttribute('data-i'))];
        if (o) d.classList.toggle('selected', !!o.selected);
      });
      return;
    }
    pop.innerHTML = '';
    pop.__stRef = st; pop.__optsKey = key;
    Array.prototype.forEach.call(st.sel.options, function (o, idx) {
      if (o.hidden) return;
      var d = document.createElement('div'); d.className = 'kdd-opt' + (o.selected ? ' selected' : '');
      d.setAttribute('role', 'option'); d.setAttribute('data-i', idx);
      if (o.disabled) d.setAttribute('aria-disabled', 'true');
      d.innerHTML = '<span>' + esc(o.text) + '</span><span class="ck">' + I('check', 18) + '</span>';
      d.addEventListener('click', function () { if (!o.disabled) selChoose(st, idx); });
      pop.appendChild(d);
    });
  }
  function selOpen(st) {
    if (st.sel.disabled) return;
    if (selCur === st) { closeAllSelects(); return; }
    closeAllSelects(); KMenu.close();
    var pop = ensureSelPop();
    selRenderOptions(st, pop);
    selCur = st;
    st.wrap.classList.add('open'); st.trigger.setAttribute('aria-expanded', 'true');
    selPosition(st);
    pop.classList.add('active');
    var cur = pop.querySelector('.selected'); if (cur) cur.scrollIntoView({ block: 'nearest' });
  }
  function selChoose(st, idx) {
    var changed = st.sel.selectedIndex !== idx;
    st.sel.selectedIndex = idx; selSync(st); closeAllSelects(); st.trigger.focus();
    if (changed) { st.sel.dispatchEvent(new Event('input', { bubbles: true })); st.sel.dispatchEvent(new Event('change', { bubbles: true })); }
  }
  function selKey(st, e) {
    var open = selCur === st;
    if (e.key === 'Escape' && open) { closeAllSelects(); e.stopPropagation(); return; }
    if (['ArrowDown', 'ArrowUp', 'Enter', ' '].indexOf(e.key) === -1) return;
    e.preventDefault(); if (!open) { selOpen(st); return; }
    var opts = $$('.kdd-opt:not([aria-disabled="true"])', selPop); if (!opts.length) return;
    var cur = opts.findIndex(function (o) { return o.classList.contains('kb'); });
    if (cur < 0) cur = opts.findIndex(function (o) { return o.classList.contains('selected'); });
    if (e.key === 'Enter' || e.key === ' ') { if (cur >= 0) selChoose(st, Number(opts[cur].getAttribute('data-i'))); return; }
    cur = e.key === 'ArrowDown' ? Math.min(opts.length - 1, cur + 1) : Math.max(0, cur - 1);
    opts.forEach(function (o) { o.classList.remove('kb'); }); opts[cur].classList.add('kb'); opts[cur].scrollIntoView({ block: 'nearest' });
  }
  window.upgradeSelect = function (sel) {
    if (!sel || sel.__kdd || sel.multiple || sel.size > 1) return;
    var wrap = document.createElement('div'); wrap.className = 'kdd' + (sel.classList.contains('sm') ? ' sm' : '') + (sel.classList.contains('block') ? ' block' : '') + (sel.classList.contains('hidden') ? ' hidden' : '');
    if (sel.dataset.w) { wrap.style.width = sel.dataset.w; wrap.style.minWidth = sel.dataset.w; }
    var trigger = document.createElement('button'); trigger.type = 'button'; trigger.className = 'kdd-trigger';
    trigger.setAttribute('aria-haspopup', 'listbox'); trigger.setAttribute('aria-expanded', 'false');
    if (sel.getAttribute('aria-label')) trigger.setAttribute('aria-label', sel.getAttribute('aria-label'));
    var label = document.createElement('span'); label.className = 'kdd-label';
    var chev = document.createElement('span'); chev.className = 'kdd-chev'; chev.innerHTML = I('chevron-down', 15);
    trigger.appendChild(label); trigger.appendChild(chev);
    sel.parentNode.insertBefore(wrap, sel); wrap.appendChild(trigger); wrap.appendChild(sel);
    sel.classList.add('kdd-native'); sel.tabIndex = -1; sel.setAttribute('aria-hidden', 'true');
    var st = { sel: sel, wrap: wrap, trigger: trigger, label: label }; sel.__kdd = st;
    Object.defineProperty(sel, 'value', { configurable: true, get: function () { return valueDesc.get.call(this); }, set: function (v) { valueDesc.set.call(this, v); selSync(st); } });
    trigger.addEventListener('click', function (e) { e.stopPropagation(); selOpen(st); });
    trigger.addEventListener('keydown', function (e) { selKey(st, e); });
    sel.addEventListener('change', function () { selSync(st); });
    new MutationObserver(function () { wrap.classList.toggle('hidden', sel.classList.contains('hidden')); selSync(st); if (selCur === st && selPop) selRenderOptions(st, selPop); }).observe(sel, { childList: true, subtree: true, attributes: true });
    selSync(st);
  };
  window.refreshSelect = function (sel) { if (sel && sel.__kdd) selSync(sel.__kdd); };
  document.addEventListener('click', function (e) {
    if (selCur && !e.target.closest('.kdd-pop') && !e.target.closest('.kdd')) closeAllSelects();
    if (menuPop && menuPop.getAttribute('data-open') === 'true' && !e.target.closest('.menu-pop')) {
      var a = KMenu.anchor; if (!a || !a.contains(e.target)) KMenu.close();
    }
  });
  window.addEventListener('resize', function () { closeAllSelects(); KMenu.close(); });
  document.addEventListener('scroll', function (e) {
    if (e.target && e.target.closest && e.target.closest('.kdd-pop,.menu-pop')) return;
    if (selCur) { if (document.body.contains(selCur.trigger)) selPosition(selCur); else closeAllSelects(); }
    if (menuPop && menuPop.getAttribute('data-open') === 'true') { if (KMenu.anchor && document.body.contains(KMenu.anchor)) KMenu.place(); else KMenu.close(); }
  }, { capture: true, passive: true });
  function upgradeAll(root) { $$('select', root || document).forEach(window.upgradeSelect); }
  window.upgradeAllSelects = upgradeAll;
  new MutationObserver(function (muts) {
    muts.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) {
      if (n.nodeType !== 1) return; if (n.tagName === 'SELECT') upgradeSelect(n); else if (n.querySelectorAll) upgradeAll(n);
    }); });
  }).observe(document.documentElement, { childList: true, subtree: true });
  /* ---------- Compact Dialogs ---------- */
  window.dialog = function (o) {
    o = o || {}; var prevFocus = document.activeElement;
    return new Promise(function (resolve) {
      var back = document.createElement('div'); back.className = 'modal-backdrop open'; back.setAttribute('role', 'dialog'); back.setAttribute('aria-modal', 'true');
      var cls = 'modal-card' + (o.wide ? ' lg' : '') + (o.flushHead ? ' flush-head' : '');
      back.innerHTML = o.flushHead
        ? '<div class="' + cls + '"><div class="modal-head-bar"><h3 class="modal-title" style="margin:0"></h3><button type="button" class="icon-btn sm" data-dlg-close aria-label="Close">' + I('x', 16) + '</button></div><div class="modal-inner"><p class="modal-text"></p><div class="modal-body"></div><div class="modal-actions"></div></div></div>'
        : '<div class="' + cls + '"><h3 class="modal-title"></h3><p class="modal-text"></p><div class="modal-body"></div><div class="modal-actions"></div></div>';
      var card = back.firstChild; var _mt = card.querySelector('.modal-title'); _mt.textContent = o.title || 'Confirm'; _mt.title = o.title || '';
      var tx = card.querySelector('.modal-text'); if (o.text) tx.textContent = o.text; else tx.remove();
      var body = card.querySelector('.modal-body'); if (o.html) body.innerHTML = o.html; else body.remove();
      var acts = card.querySelector('.modal-actions');
      var cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'btn'; cancel.textContent = o.cancel || 'Cancel';
      var ok = document.createElement('button'); ok.type = 'button'; ok.className = 'btn ' + (o.danger ? 'danger solid' : 'btn-primary primary'); ok.textContent = o.confirm || 'Confirm';
      if (o.hideActions) {
        acts.remove();
      } else {
        if (o.hideCancel) cancel.style.display = 'none';
        acts.appendChild(cancel);
        if (o.extraBtn) {
          var eb = document.createElement('button'); eb.type = 'button'; eb.className = 'btn sm ' + (o.extraBtn.cls || '');
          eb.textContent = o.extraBtn.label || 'Discard';
          eb.addEventListener('click', function () { finish(o.extraBtn.value != null ? o.extraBtn.value : 'extra'); });
          acts.appendChild(eb);
        }
        acts.appendChild(ok);
      }
      var done = false; window.__dlgStack = window.__dlgStack || []; window.__dlgStack.push(back);
      function snapshotValues() {
        var vals = Object.create(null);
        try {
          card.querySelectorAll('input,textarea,select').forEach(function (inp) {
            var k = inp.id || inp.name;
            if (!k) return;
            vals[k] = (inp.type === 'checkbox' || inp.type === 'radio') ? !!inp.checked : inp.value;
          });
        } catch (e) {}
        window.__lastDlgValues = vals;
        return vals;
      }
      function finish(v) {
        if (done) return; done = true; document.removeEventListener('keydown', onKey, true);
        if (v) {
          var vals = snapshotValues();
          if (typeof o.onConfirm === 'function') { try { o.onConfirm(card, v, vals); } catch (e) {} }
        }
        var ix = window.__dlgStack.indexOf(back); if (ix >= 0) window.__dlgStack.splice(ix, 1);
        back.remove(); if (prevFocus && prevFocus.focus) { try { prevFocus.focus(); } catch (e) {} } resolve(v);
      }
      function onKey(e) {
        if (window.__dlgStack[window.__dlgStack.length - 1] !== back) return;
        if (e.key === 'Escape') { e.stopPropagation(); finish(false); }
        else if (e.key === 'Enter') {
          var tgt = e.target;
          if (!tgt) return;
          if (tgt.tagName === 'TEXTAREA' || tgt.tagName === 'SELECT' || tgt.tagName === 'BUTTON' || (tgt.closest && tgt.closest('.kdd-pop,.kdd-trigger,[data-dlg-close]'))) return;
          if (o.danger && tgt.tagName !== 'INPUT') return;
          e.preventDefault(); finish(true);
        }
      }
      cancel.addEventListener('click', function () { finish(false); });
      ok.addEventListener('click', function () { finish(true); });
      var xbtn = card.querySelector('[data-dlg-close]'); if (xbtn) xbtn.addEventListener('click', function () { finish(false); });
      back.addEventListener('mousedown', function (e) { if (e.target === back) finish(false); });
      document.addEventListener('keydown', onKey, true);
      document.body.appendChild(back); upgradeAll(back);
      var f = card.querySelector('input,textarea'); var tgt = (f && !(window.__isTouchDevice && window.__isTouchDevice())) ? f : (o.hideActions ? (xbtn || card) : ok); if (tgt && tgt.focus) tgt.focus();
      if (o.onOpen) o.onOpen(card);
      back.__card = card;
    });
  };
  window.confirmDialog = function (o) { return dialog(o); };
  window.promptDialog = async function (o) {
    var rid = (window.crypto && typeof crypto.randomUUID === 'function') ? crypto.randomUUID().replace(/-/g, '').slice(0, 8) : String(Date.now().toString(36));
    var id = 'pd' + rid, val = null;
    var ml = o.maxlength ? (' maxlength="' + Math.max(1, Number(o.maxlength) || 180) + '"') : '';
    var html = '<div class="field"><label for="' + id + '">' + esc(o.label || 'Value') + '</label><input id="' + id + '" class="input" type="text" value="' + esc(o.value || '') + '" placeholder="' + esc(o.placeholder || '') + '"' + ml + ' autocomplete="off"></div>';
    var ok = await dialog({ title: o.title, text: o.text, html: html, confirm: o.confirm || 'Save', onOpen: function (card) { var i = card.querySelector('input'); i.addEventListener('input', function () { val = i.value; }); val = i.value; i.select(); } });
    return ok ? (val == null ? '' : val).trim() : null;
  };
  /* ---------- Navigation menu, escape handling, theme & sound ---------- */
  window.toggleNav = function (force) {
    var open = typeof force === 'boolean' ? force : !document.body.classList.contains('nav-open');
    document.body.classList.toggle('nav-open', open);
    var b = $('#navToggle'); if (b) { b.setAttribute('aria-expanded', open ? 'true' : 'false'); b.setAttribute('aria-label', open ? 'Close menu' : 'Open menu'); }
  };
  document.addEventListener('DOMContentLoaded', function () {
    var nb = $('#navToggle'); if (nb) nb.addEventListener('click', function (e) { e.stopPropagation(); toggleNav(); });
    var ns = $('#navScrim'); if (ns) ns.addEventListener('click', function () { toggleNav(false); });
  });
  window.__escStack = [];
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (selCur) { closeAllSelects(); return; }
    if (menuPop && menuPop.getAttribute('data-open') === 'true') { KMenu.close(); return; }
    for (var i = window.__escStack.length - 1; i >= 0; i--) { if (window.__escStack[i]()) return; }
  });
  window.applyFont = function (font) {
    var valid = (font === 'editorial' || font === 'serif' || font === 'sans' || font === 'system' || font === 'app') ? font : 'editorial';
    document.documentElement.setAttribute('data-font', valid);
    try {
      if (!window.kyokoConsentAllows || window.kyokoConsentAllows('preferences')) localStorage.setItem('kyoko-font', valid);
      else localStorage.removeItem('kyoko-font');
    } catch (e) {}
    K.uiFont = valid;
    return valid;
  };
  K.applyFont = window.applyFont;
  window.applyTheme = function (mode) {
    var dark = mode === 'dark' || (mode !== 'light' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.classList.toggle('dark', !!dark);
    document.documentElement.classList.toggle('light', !dark);
    document.documentElement.setAttribute('data-theme', dark ? 'dark' : 'light');
    var mc = document.querySelector('meta[name="theme-color"]'); if (mc) { var ph = window.matchMedia && matchMedia('(max-width: 899px)').matches; mc.setAttribute('content', dark ? (ph ? '#0B0B0B' : '#262624') : (ph ? '#F5F4F0' : '#FAF9F5')); }
    K.theme = mode;
  };
  if (window.matchMedia) {
    var mq = matchMedia('(prefers-color-scheme: dark)'), onMq = function () { if (K.theme === 'system') applyTheme('system'); };
    if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
  }
  var _AUDIO_DATA_URI_RE = /^data:audio\/(mpeg|mp3|wav|x-wav|ogg|mp4|aac|flac|opus|webm);base64,[A-Za-z0-9+/=\s]+$/i;
  var _coreAudioCtx = null;
  window.playNotifySound = function (overrideB64) {
    var s = K.settings || {}, b64 = String(overrideB64 !== undefined ? overrideB64 : (s.notify_custom_sound_b64 || '')).trim();
    if (b64 && _AUDIO_DATA_URI_RE.test(b64)) { try { var audio = new Audio(b64); audio.volume = 0.85; var p = audio.play(); if (p && p.catch) p.catch(function () {}); return; } catch (e) {} }
    try {
      var C = window.AudioContext || window.webkitAudioContext; if (!C) return;
      if (!_coreAudioCtx || _coreAudioCtx.state === 'closed') _coreAudioCtx = new C();
      var ctx = _coreAudioCtx;
      if (ctx.state === 'suspended' && ctx.resume) ctx.resume().catch(function () {});
      var t = ctx.currentTime;
      [587.33, 880].forEach(function (f, i) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.type = 'sine'; o.frequency.setValueAtTime(f, t + i * 0.11);
        g.gain.setValueAtTime(0.001, t + i * 0.11); g.gain.exponentialRampToValueAtTime(0.08, t + i * 0.11 + 0.02); g.gain.exponentialRampToValueAtTime(0.001, t + i * 0.11 + 0.22);
        o.connect(g); g.connect(ctx.destination); o.start(t + i * 0.11); o.stop(t + i * 0.11 + 0.24);
      });
    } catch (e2) {}
  };
  window.kyokoHasNativeNotify = function () {
    if (window.KyokoNative && typeof window.KyokoNative.notify === 'function') return 'android';
    if (window.pywebview && window.pywebview.api && typeof window.pywebview.api.notify === 'function') return 'desktop';
    return 'Notification' in window ? 'web' : '';
  };
  window.notifyEvent = function (title, body, kind, opts) {
    var s = K.settings || {}, force = !!(opts && opts.force);
    var k = kind || 'success';
    if (!force) {
      if (k === 'error' && s.notify_on_error === false) return;
      if (k === 'upload' && s.notify_on_upload === false) return;
      if (k !== 'error' && k !== 'upload' && s.notify_on_complete === false) return;
    }
    var toastKind = k === 'error' ? 'error' : 'success';
    if (force || s.notify_toasts !== false) toast(title, toastKind, { body: body || '', important: true });
    if (s.notify_sound === true) playNotifySound();
    var rt = kyokoHasNativeNotify();
    var wantNative = rt === 'android' ? true : (force ? (s.notify_browser_desktop !== false || rt !== 'web') : !!s.notify_browser_desktop);
    if (!wantNative) return;
    if (rt === 'android') {
      try { if (window.KyokoNative.setNotifBadge) window.KyokoNative.setNotifBadge(s.notify_badge === true); window.KyokoNative.notify(String(title || 'Kyoko'), String(body || ''), k); } catch (e1) {}
    } else if (rt === 'desktop') {
      try { window.pywebview.api.notify(String(title || 'Kyoko'), String(body || ''), k); } catch (e2) {}
    } else if (rt === 'web' && Notification.permission === 'granted') {
      try {
        var n = new Notification(String(title || 'Kyoko'), { body: String(body || ''), tag: 'kyoko-' + k, silent: s.notify_sound === true });
        n.onclick = function () { try { window.focus(); } catch (e3) {} n.close(); };
      } catch (e4) {}
    }
  };
  /* ---------- Compact Floating Bottom-Right Consent Card & Privacy Preferences Modal ---------- */
  var COOKIE_KEY = 'kyoko_cookie_consent_v1', ckModal = null, ckPrevFocus = null;
  function ensureCookieStyle() {
    if (document.getElementById('kyokoCookieCss')) return;
    var st = document.createElement('style'); st.id = 'kyokoCookieCss';
    st.textContent =
      '.cookie-notice{position:fixed;right:20px;bottom:20px;z-index:260;width:min(356px,calc(100vw - 24px));display:flex;flex-direction:column;gap:12px;padding:15px 16px;background:var(--bg-surface,var(--bg-surface-0,#1F1F1D));border:1px solid var(--border-subtle,rgba(250,249,245,.14));border-radius:14px;box-shadow:var(--shadow-modal,0 18px 48px rgba(0,0,0,.42));font-size:13px;color:var(--ink-secondary,var(--fg-2));animation:ckSlideIn 220ms cubic-bezier(.16,1,.3,1);transition:opacity 180ms ease,transform 180ms ease}' +
      '@keyframes ckSlideIn{from{opacity:0;transform:translateY(10px) scale(.985)}to{opacity:1;transform:none}}' +
      '.cookie-notice.leaving{opacity:0;transform:translateY(8px) scale(.985);pointer-events:none}' +
      '.ck-card-head{display:flex;align-items:flex-start;gap:10px}' +
      '.ck-card-ico{flex:none;width:28px;height:28px;border-radius:8px;display:inline-grid;place-items:center;background:var(--accent-brand-soft,rgba(217,119,87,.14));color:var(--accent-brand,#D97757)}' +
      '.ck-card-copy{min-width:0;display:flex;flex-direction:column;gap:3px}' +
      '.ck-card-title{font-size:13.5px;font-weight:600;color:var(--ink-primary,var(--fg));line-height:1.25}' +
      '.ck-card-desc{font-size:12.5px;line-height:1.45;color:var(--ink-secondary,var(--fg-2))}' +
      '.ck-card-desc a{color:inherit;text-decoration:underline;text-underline-offset:2px}' +
      '.cookie-notice-acts{display:grid;grid-template-columns:1fr 1fr;gap:8px;width:100%}' +
      '.cookie-notice-acts .btn{width:100%;height:34px;padding:0 12px;justify-content:center;border-radius:999px;font-size:12.5px;font-weight:500}' +
      '.cookie-notice-acts .ck-pref-link{grid-column:1 / -1;height:28px;border:0;background:transparent;color:var(--ink-muted,var(--fg-3));font:inherit;font-size:12px;cursor:pointer;border-radius:8px;transition:color 140ms ease,background 140ms ease}' +
      '.cookie-notice-acts .ck-pref-link:hover{color:var(--ink-primary,var(--fg));background:var(--hover,rgba(127,127,127,.12))}' +
      '@media (max-width:640px){.cookie-notice{left:12px;right:12px;bottom:12px;width:auto}}' +
      '.ck-scrim{position:fixed;inset:0;z-index:320;display:grid;place-items:center;padding:20px;background:var(--bg-scrim,var(--scrim,rgba(10,10,9,.72)));backdrop-filter:blur(6px);opacity:0;visibility:hidden;pointer-events:none;transition:opacity 200ms cubic-bezier(.16,1,.3,1),visibility 200ms}' +
      '.ck-scrim[data-open="true"]{opacity:1;visibility:visible;pointer-events:auto}' +
      '.ck-dialog{width:min(500px,100%);background:var(--bg-surface,var(--bg-surface-0,#1F1F1D));border:1px solid var(--border-subtle);border-radius:16px;box-shadow:var(--shadow-modal,0 24px 64px rgba(0,0,0,.56));overflow:hidden;transform:translateY(8px) scale(.985);transition:transform 220ms cubic-bezier(.16,1,.3,1)}' +
      '.ck-scrim[data-open="true"] .ck-dialog{transform:translateY(0) scale(1)}' +
      '.ck-head{display:flex;align-items:center;justify-content:space-between;padding:18px 22px 14px;border-bottom:1px solid var(--border-hairline,var(--border-subtle))}' +
      '.ck-head h3{margin:0;font-size:17px;font-weight:600;color:var(--ink-primary,var(--fg))}.ck-body{padding:4px 22px 8px}' +
      '.ck-body .row{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:14px 0;border-bottom:1px solid var(--border-hairline,var(--border-subtle))}.ck-body .row:last-child{border-bottom:0}' +
      '.ck-body .row-main{flex:1;min-width:0}.ck-body .row-title{font-size:14px;font-weight:500;color:var(--ink-primary,var(--fg))}.ck-body .row-desc{font-size:12.5px;color:var(--ink-secondary,var(--fg-3));margin-top:3px;line-height:1.45}' +
      '.ck-pill{font-size:12px;color:var(--ink-muted,var(--fg-3));white-space:nowrap}.ck-foot{display:grid;grid-template-columns:1fr 1fr;gap:10px;padding:14px 22px 18px;border-top:1px solid var(--border-hairline,var(--border-subtle))}.ck-foot .btn{width:100%;height:42px;justify-content:center;border-radius:999px;font-size:13.5px}';
    document.head.appendChild(st);
  }
  function getCookiePrefs() { try { var raw = localStorage.getItem(COOKIE_KEY); return raw ? JSON.parse(raw) : null; } catch (e) { return null; } }
  window.kyokoConsentAllows = function (kind) {
    if (kind === 'essential') return true;
    var p = getCookiePrefs();
    if (!p) return true;
    return p[kind] !== false;
  };
  function dismissCookieBanner() {
    var bar = $('#cookieBanner'); if (!bar) return;
    bar.classList.add('leaving'); setTimeout(function () { if (bar.parentNode) bar.parentNode.removeChild(bar); }, 180);
  }
  function saveCookiePrefs(prefs) {
    var next = Object.assign({ essential: true, preferences: true, searchHistory: true, savedAt: Date.now() }, prefs || {});
    try {
      localStorage.setItem(COOKIE_KEY, JSON.stringify(next));
      if (next.preferences === false) {
        localStorage.removeItem('kyoko-font');
        localStorage.removeItem('kyoko_sb_collapsed');
        localStorage.removeItem('kyoko-settings-mode');
        localStorage.removeItem('kyoko_ui_prefs_v1');
      }
      if (next.searchHistory === false) {
        localStorage.removeItem('kyoko_search_hist_v1');
        localStorage.removeItem('kyoko_search_cache_v1');
      }
    } catch (e) {}
    dismissCookieBanner();
  }
  function closeCookieModal() {
    if (!ckModal || ckModal.getAttribute('data-open') !== 'true') return false;
    ckModal.setAttribute('data-open', 'false');
    if (ckPrevFocus && ckPrevFocus.focus) { try { ckPrevFocus.focus(); } catch (e) {} }
    return true;
  }
  function ensureCookieModal() {
    if (ckModal) return ckModal;
    ensureCookieStyle();
    ckModal = document.createElement('div');
    ckModal.id = 'cookiePrefsModal'; ckModal.className = 'ck-scrim modal-scrim';
    ckModal.setAttribute('role', 'dialog'); ckModal.setAttribute('aria-modal', 'true');
    ckModal.setAttribute('aria-labelledby', 'ckModalTitle'); ckModal.setAttribute('data-open', 'false');
    ckModal.innerHTML =
      '<div class="ck-dialog modal-dialog">' +
        '<div class="ck-head"><h3 id="ckModalTitle">Privacy preferences</h3><button type="button" class="icon-btn" id="ckCloseBtn" aria-label="Close">' + I('x', 16) + '</button></div>' +
        '<div class="ck-body">' +
          '<div class="row"><div class="row-main"><div class="row-title">Strictly Necessary Storage</div><div class="row-desc">Required for local authentication, engine session state, and security.</div></div><span class="ck-pill">Always active</span></div>' +
          '<div class="row"><div class="row-main"><div class="row-title">Interface Preferences</div><div class="row-desc">Remembers your theme, sidebar state, filters, and sort order.</div></div><label class="sw" aria-label="Interface Preferences"><input type="checkbox" role="switch" id="ckPrefToggle"><span class="sw-track"></span><span class="sw-thumb"></span></label></div>' +
          '<div class="row"><div class="row-main"><div class="row-title">Search History</div><div class="row-desc">Stores recent torrent searches locally on this device.</div></div><label class="sw" aria-label="Search History"><input type="checkbox" role="switch" id="ckSearchToggle"><span class="sw-track"></span><span class="sw-thumb"></span></label></div>' +
        '</div>' +
        '<div class="ck-foot"><button type="button" class="btn btn-ghost" id="ckRejectBtn">Reject optional</button><button type="button" class="btn btn-primary" id="ckSaveBtn">Save preferences</button></div>' +
      '</div>';
    document.body.appendChild(ckModal);
    ckModal.addEventListener('click', function (e) { if (e.target === ckModal) closeCookieModal(); });
    ckModal.querySelector('#ckCloseBtn').addEventListener('click', closeCookieModal);
    ckModal.querySelector('#ckRejectBtn').addEventListener('click', function () {
      saveCookiePrefs({ essential: true, preferences: false, searchHistory: false }); closeCookieModal();
    });
    ckModal.querySelector('#ckSaveBtn').addEventListener('click', function () {
      saveCookiePrefs({ essential: true, preferences: ckModal.querySelector('#ckPrefToggle').checked, searchHistory: ckModal.querySelector('#ckSearchToggle').checked });
      closeCookieModal();
    });
    window.__escStack.push(closeCookieModal);
    return ckModal;
  }
  window.openCookiePrefs = function () {
    ckPrevFocus = document.activeElement;
    var m = ensureCookieModal(), cur = getCookiePrefs() || { essential: true, preferences: true, searchHistory: true };
    m.querySelector('#ckPrefToggle').checked = cur.preferences !== false;
    m.querySelector('#ckSearchToggle').checked = cur.searchHistory !== false;
    m.setAttribute('data-open', 'true');
    setTimeout(function () { m.querySelector('#ckCloseBtn').focus(); }, 20);
  };
  function maybeShowCookieBanner() {
    var isNativeApp = !!(window.pywebview);
    if (!K.standalone || isNativeApp || getCookiePrefs()) return;
    ensureCookieStyle();
    var bar = document.createElement('div');
    bar.id = 'cookieBanner'; bar.className = 'cookie-notice';
    bar.setAttribute('role', 'region'); bar.setAttribute('aria-label', 'Privacy choices');
    bar.innerHTML =
      '<div class="ck-card-head">' +
        '<span class="ck-card-ico" aria-hidden="true">' + I('cookie', 16) + '</span>' +
        '<div class="ck-card-copy">' +
          '<span class="ck-card-title">Local storage preferences</span>' +
          '<span class="ck-card-desc">Kyoko stores preferences and session data locally on this device. No tracking. <a href="/privacy#cookies">Learn more</a></span>' +
        '</div>' +
      '</div>' +
      '<div class="cookie-notice-acts">' +
        '<button type="button" class="btn btn-ghost" id="ckRejectQuick">Reject optional</button>' +
        '<button type="button" class="btn btn-primary" id="ckAccept">Accept all</button>' +
        '<button type="button" class="ck-pref-link" id="ckCustomize">Manage preferences</button>' +
      '</div>';
    document.body.appendChild(bar);
    bar.querySelector('#ckRejectQuick').addEventListener('click', function () { saveCookiePrefs({ essential: true, preferences: false, searchHistory: false }); });
    bar.querySelector('#ckAccept').addEventListener('click', function () { saveCookiePrefs({ essential: true, preferences: true, searchHistory: true }); });
    bar.querySelector('#ckCustomize').addEventListener('click', function () { window.openCookiePrefs(); });
  }
  /* ---------- Global Keyboard Shortcuts ---------- */
  var DEFAULT_SHORTCUTS = {
    go_home: 'g h', go_hub: 'g w', go_dashboard: 'g d', go_upload: 'g u', go_history: 'g l', go_library_alt: 'g y', go_settings: 'g s',
    focus_search: '/', open_search: 'ctrl+k', add_magnet: 'n', create_torrent: 'c', import_torrent: 't', close_modal: 'escape'
  };
  K.shortcuts = Object.assign({}, DEFAULT_SHORTCUTS);
  var chordKey = '', chordTimer = null;
  function loadShortcuts() {
    if (!K.standalone) return;
    act('get_shortcuts').then(function (r) { if (r && r.ok && r.shortcuts) K.shortcuts = Object.assign({}, DEFAULT_SHORTCUTS, r.shortcuts); }).catch(function () {});
  }
  function isEditable(el) { return !!el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA' || el.tagName === 'SELECT' || el.isContentEditable); }
  function normKeyEvent(e) {
    var parts = []; if (e.ctrlKey || e.metaKey) parts.push('ctrl'); if (e.altKey) parts.push('alt'); if (e.shiftKey && e.key && e.key.length > 1) parts.push('shift');
    var k = (e.key || '').toLowerCase(); if (k === ' ') k = 'space';
    if (['control', 'meta', 'alt', 'shift'].indexOf(k) >= 0) return '';
    parts.push(k); return parts.join('+');
  }
  function triggerShortcut(action, e) {
    var routes = { go_home: '/', go_hub: '/workstation', go_dashboard: '/workstation', go_upload: '/upload', go_history: '/history', go_library_alt: '/history', go_settings: '/settings' };
    if (Object.prototype.hasOwnProperty.call(routes, action)) { e.preventDefault(); location.href = routes[action]; return true; }
    if (action === 'create_torrent') {
      e.preventDefault();
      if (document.dispatchEvent(new CustomEvent('kyoko:shortcut', { detail: { action: action }, cancelable: true }))) {
        location.href = '/upload?create=1';
      }
      return true;
    }
    if (action === 'open_search') {
      e.preventDefault();
      if (window.openPalette) {
        if (window.__kyokoPalOpen && window.__kyokoPalOpen()) window.closePalette();
        else window.openPalette();
      } else if (document.dispatchEvent(new CustomEvent('kyoko:shortcut', { detail: { action: action }, cancelable: true }))) {
        location.href = '/workstation?search=1';
      }
      return true;
    }
    if (action === 'focus_search') { var s = document.querySelector('.search-field input, .search input, #docQ'); if (s) { e.preventDefault(); s.focus(); s.select(); return true; } return false; }
    document.dispatchEvent(new CustomEvent('kyoko:shortcut', { detail: { action: action }, cancelable: true })); return true;
  }
  document.addEventListener('keydown', function (e) {
    if (window.__recordingShortcut || (window.__dlgStack && window.__dlgStack.length)) return;
    var k = (e.key || '').toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === 'k') {
      e.preventDefault();
      if (window.__kyokoPalOpen && window.__kyokoPalOpen()) window.closePalette();
      else if (window.openPalette) window.openPalette();
      return;
    }
    var combo = normKeyEvent(e); if (!combo || isEditable(e.target)) return;
    if (!e.ctrlKey && !e.metaKey && !e.altKey) {
      if (k === '[' && window.toggleSidebar) { e.preventDefault(); window.toggleSidebar(); return; }
      if (e.key === '?' && window.openShortcutsModal) { e.preventDefault(); window.openShortcutsModal(); return; }
    }
    var map = K.shortcuts || DEFAULT_SHORTCUTS, seq = chordKey ? (chordKey + ' ' + combo) : combo, matched = null, isPrefix = false;
    Object.keys(map).forEach(function (actName) {
      var binding = String(map[actName] || '').trim().toLowerCase();
      if (!binding || actName === 'close_modal') return;
      if (binding === seq) matched = actName; else if (binding === combo && !chordKey) matched = actName; else if (binding.indexOf(combo + ' ') === 0) isPrefix = true;
    });
    if (matched) { chordKey = ''; clearTimeout(chordTimer); triggerShortcut(matched, e); }
    else if (isPrefix && !chordKey) { chordKey = combo; clearTimeout(chordTimer); chordTimer = setTimeout(function () { chordKey = ''; }, 750); }
    else { chordKey = ''; clearTimeout(chordTimer); }
  });
  /* ---------- Folder / file picker ---------- */
  window.pickPath = async function (o) {
    o = o || {};
    if (!o.files && window.KyokoNative && typeof window.KyokoNative.pickFolder === 'function') {
      var nativePath = await new Promise(function (resolve) {
        window.__onNativeFolderPicked = function (p) { window.__onNativeFolderPicked = null; resolve(p || ''); };
        try { window.KyokoNative.pickFolder(); } catch (e) { window.__onNativeFolderPicked = null; resolve(''); }
      });
      return nativePath || null;
    }
    var state = { cur: o.start || '', sel: null };
    var ok = await dialog({
      title: o.title || (o.files ? 'Select file or folder' : 'Select download folder'), wide: true, flushHead: true, confirm: o.files ? 'Use selection' : 'Select this folder',
      html: '<div id="pkRoots" class="chips" style="margin-bottom:8px;display:none"></div><div class="cluster" style="flex-wrap:nowrap;margin-bottom:10px"><button type="button" class="icon-btn sm" id="pkUp" aria-label="Up one folder" title="Up one folder">' + I('arrow-up-custom', 16) + '</button><button type="button" class="btn sm" id="pkNew">' + I('folder-plus', 14) + '<span>New folder</span></button><div class="fp-path-pill" id="pkCur" title=""></div></div><div class="fp-list" id="pkList"></div>',
      onOpen: function (card) {
        var list = card.querySelector('#pkList'), cur = card.querySelector('#pkCur'), rootsEl = card.querySelector('#pkRoots'), parent = '';
        async function load(p) {
          list.innerHTML = '<div style="padding:14px"><div class="sr-skel-bar" style="width:55%;margin-bottom:8px"></div><div class="sr-skel-bar" style="width:40%"></div></div>';
          var r = await act('browse_dir', { path: p || '', include_files: !!o.files });
          if (!r.ok) { toast(r.error || 'Cannot read that folder', 'error'); list.innerHTML = '<div class="empty" style="padding:20px">Unable to open folder.</div>'; return; }
          if (rootsEl && r.roots && r.roots.length) {
            rootsEl.style.display = 'flex';
            rootsEl.innerHTML = r.roots.map(function (rt) { return '<button type="button" class="chip" data-root="' + esc(rt.path) + '">' + esc(rt.name) + '</button>'; }).join('');
          }
          state.cur = r.current || ''; state.sel = null; parent = r.parent || ''; cur.textContent = state.cur; cur.title = state.cur;
          var h = (r.dirs || []).map(function (d) { return '<div class="fp-item" data-dir="' + esc(d.path) + '">' + I('folder-page', 16) + '<span class="grow">' + esc(d.name) + '</span>' + I('chevron-right', 14) + '</div>'; }).join('');
          h += (r.files || []).map(function (f) { return '<div class="fp-item" data-file="' + esc(f.path) + '">' + I('file', 16) + '<span class="grow">' + esc(f.name) + '</span><span class="text-muted mono" style="font-size:12px">' + esc(f.size_h || '') + '</span></div>'; }).join('');
          list.innerHTML = h || '<div class="empty" style="padding:24px">No sub-folders here.</div>';
        }
        list.addEventListener('click', function (e) {
          var d = e.target.closest('[data-dir]'), f = e.target.closest('[data-file]');
          if (d) load(d.getAttribute('data-dir'));
          else if (f) { $$('.fp-item', list).forEach(function (x) { x.classList.remove('picked'); }); f.classList.add('picked'); state.sel = f.getAttribute('data-file'); }
        });
        if (rootsEl) rootsEl.addEventListener('click', function (e) { var b = e.target.closest('[data-root]'); if (b) load(b.getAttribute('data-root')); });
        card.querySelector('#pkUp').addEventListener('click', function () { if (parent) load(parent); });
        card.querySelector('#pkNew').addEventListener('click', async function () {
          var n = await promptDialog({ title: 'New folder', label: 'Folder name', confirm: 'Create' }); if (!n) return;
          var r = await act('create_dir', { parent: state.cur, name: n });
          if (r.ok) { toast('Folder created', 'success'); load(r.path); } else toast(r.error || 'Could not create folder', 'error');
        });
        load(state.cur);
      }
    });
    return ok ? (o.files ? (state.sel || state.cur) : state.cur) : null;
  };
  document.addEventListener('DOMContentLoaded', function () { upgradeAll(document); maybeShowCookieBanner(); loadShortcuts(); });
"""

CORE_JS_PART3 = r"""
  /* ---------- Smooth WAAPI <details> Accordions ---------- */
  window.initAccordions = function (root) {
    var reduced = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    $$('details[data-smooth]', root || document).forEach(function (el) {
      if (el.__smoothBound) return;
      el.__smoothBound = true;
      var sum = el.querySelector('summary'), body = el.querySelector('.faq-body');
      if (!sum || !body || reduced || !el.animate) return;
      var anim = null, closing = false, expanding = false;
      sum.addEventListener('click', function (e) {
        e.preventDefault();
        el.style.overflow = 'hidden';
        if (closing || !el.open) {
          el.style.height = el.offsetHeight + 'px'; el.open = true;
          requestAnimationFrame(function () {
            expanding = true;
            var startH = el.offsetHeight + 'px', endH = (sum.offsetHeight + body.offsetHeight) + 'px';
            if (anim) anim.cancel();
            anim = el.animate({ height: [startH, endH] }, { duration: 220, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' });
            anim.onfinish = function () { el.open = true; anim = null; expanding = false; el.style.height = el.style.overflow = ''; };
            anim.oncancel = function () { expanding = false; };
          });
        } else if (expanding || el.open) {
          closing = true;
          var startH2 = el.offsetHeight + 'px', endH2 = sum.offsetHeight + 'px';
          if (anim) anim.cancel();
          anim = el.animate({ height: [startH2, endH2] }, { duration: 180, easing: 'cubic-bezier(0.4, 0, 1, 1)' });
          anim.onfinish = function () { el.open = false; anim = null; closing = false; el.style.height = el.style.overflow = ''; };
          anim.oncancel = function () { closing = false; };
        }
      });
    });
  };

  /* ---------- Real Scannable ISO/IEC 18004 QR Share Modal ---------- */
  window.openQrModal = function (title, magnet, hash) {
    var h = hash || extractInfoHash(magnet), uri = magnet || buildMagnet(h, title);
    if (!uri && !h) { toast('No magnet URI or infohash available', 'info'); return; }
    var mPref = (h && h.length === 64) ? 'urn:btmh:1220' : 'urn:btih:';
    var payload = (uri && uri.length <= 420) ? uri : (h ? ('magnet:?xt=' + mPref + h) : uri);
    var qrSvg = window.makeRealQrSvg ? window.makeRealQrSvg(payload) : '';
    var isMobQr = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    var html =
      '<div class="qr-wrap">' +
        '<div class="qr-box">' + qrSvg + '</div>' +
        (!isMobQr && h ? '<div class="hash" style="width:100%;text-align:left"><strong>BTIH:</strong> ' + esc(h) + '</div>' : '') +
        (!isMobQr && uri ? '<div class="hash" style="width:100%;text-align:left;max-height:84px;overflow:auto">' + esc(uri) + '</div>' : '') +
        '<div class="cluster qr-actions" style="justify-content:center">' +
          (h ? '<button type="button" class="btn sm" data-copy="' + esc(h) + '">' + I('hash', 14) + '<span>Copy Infohash</span></button>' : '') +
          (uri ? '<button type="button" class="btn sm btn-primary" data-copy="' + esc(uri) + '">' + I('torrent', 14) + '<span>Copy Magnet</span></button>' : '') +
        '</div>' +
      '</div>';
    dialog({ title: title || 'Share torrent', flushHead: true, hideActions: true, html: html });
  };

  /* ---------- Keyboard Shortcuts Reference ---------- */
  window.openShortcutsModal = function () {
    var rows = [
      ['Open Command Palette', 'Ctrl+K / ⌘K'],
      ['Focus New Transfer bar', 'N'],
      ['Create torrent', 'C'],
      ['Open Search', '/'],
      ['Toggle left sidebar', '['],
      ['Close modal or drawer', 'Esc'],
      ['Go to Workstation', 'G W'],
      ['Go to Upload', 'G U'],
      ['Go to Library', 'G L'],
      ['Go to Settings', 'G S']
    ];
    var html = rows.map(function (r) {
      return '<div class="insp-row"><span>' + esc(r[0]) + '</span><kbd>' + esc(r[1]) + '</kbd></div>';
    }).join('');
    dialog({ title: 'Keyboard shortcuts', flushHead: true, hideCancel: true, confirm: 'Close', html: html });
  };

  async function setEngineMode(mode) {
    var r = await act('update_settings', { settings: { torrent_engine_mode: mode } });
    if (r && r.ok) {
      K.settings = K.settings || {};
      K.settings.torrent_engine_mode = mode;
      if (window.postExtToken) window.postExtToken();
      document.dispatchEvent(new CustomEvent('kyoko:engine-mode', { detail: { mode: mode } }));
      toast('Engine mode: ' + mode, 'success');
    } else {
      toast((r && r.error) || 'Failed to update engine mode', 'error');
    }
  }
  window.setEngineMode = setEngineMode;

  /* ---------- Claude-Style Command Palette (Ctrl+K / ⌘K) ---------- */
  var PAL_CATS = ['All', 'Transfers', 'Library', 'Pages', 'Settings', 'Actions'];
  var palBg = null, palInput = null, palList = null, palPills = null;
  var palIdx = 0, palCat = 'All', palFiltered = [], palPrevFocus = null, palHist = [], palHistLoaded = false;

  function ensurePaletteStyle() {
    if (document.getElementById('kyokoPalCss')) return;
    var st = document.createElement('style'); st.id = 'kyokoPalCss';
    st.textContent =
      '.pal-scrim{position:fixed;inset:0;z-index:480;padding:10vh 16px 16px;display:flex;align-items:flex-start;justify-content:center;background:var(--bg-scrim,rgba(10,10,9,.68));-webkit-backdrop-filter:blur(8px);backdrop-filter:blur(8px);opacity:0;visibility:hidden;pointer-events:none;transition:opacity 180ms cubic-bezier(.16,1,.3,1),visibility 180ms}' +
      '.pal-scrim[data-open="true"]{opacity:1;visibility:visible;pointer-events:auto}' +
      '.pal-dialog{display:flex;flex-direction:column;width:min(640px,100%);max-height:min(540px,78vh);background:var(--bg-surface,#1F1F1D);border:1px solid var(--border-medium,var(--border-subtle));border-radius:18px;box-shadow:0 24px 64px rgba(0,0,0,.46),0 0 0 1px rgba(255,255,255,.04) inset;overflow:hidden;transform:translateY(8px) scale(.985);transition:transform 200ms cubic-bezier(.16,1,.3,1)}' +
      '.pal-scrim[data-open="true"] .pal-dialog{transform:none}' +
      '.pal-head{display:flex;align-items:center;gap:12px;flex:none;height:54px;padding:0 12px 0 18px;border-bottom:1px solid var(--border-hairline);color:var(--ink-muted)}' +
      '.pal-head input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--ink-primary);font-family:inherit;font-size:15px}' +
      '.pal-head input::placeholder{color:var(--ink-muted)}' +
      '.pal-clear{display:inline-grid;place-items:center;width:26px;height:26px;border:0;border-radius:7px;background:transparent;color:var(--ink-muted);cursor:pointer;transition:background-color 120ms,color 120ms}' +
      '.pal-clear:hover{background:var(--bg-surface-2);color:var(--ink-primary)}' +
      '.pal-clear[hidden]{display:none}' +
      '.pal-pills{display:flex;align-items:center;gap:4px;flex:none;padding:9px 14px;border-bottom:1px solid var(--border-hairline);background:var(--bg-surface-1,var(--bg-surface));overflow-x:auto;scrollbar-width:none}' +
      '.pal-pills::-webkit-scrollbar{display:none}' +
      '.pal-pill{height:28px;padding:0 11px;border:1px solid transparent;border-radius:999px;background:transparent;color:var(--ink-secondary);font-size:12.5px;font-weight:500;cursor:pointer;white-space:nowrap;transition:background-color 140ms,color 140ms,border-color 140ms}' +
      '.pal-pill:hover{background:var(--bg-surface-2);color:var(--ink-primary)}' +
      '.pal-pill[aria-pressed="true"]{background:var(--bg-surface);border-color:var(--border-medium);color:var(--ink-primary);box-shadow:var(--shadow-sm)}' +
      '.pal-list{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden;padding:8px;display:flex;flex-direction:column;gap:2px;scrollbar-width:thin}' +
      '.pal-sec{padding:10px 10px 4px;font-size:11px;font-weight:600;letter-spacing:.03em;text-transform:uppercase;color:var(--ink-muted)}' +
      '.pal-row{width:100%;min-width:0;display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:40px;padding:8px 10px;border:0;border-radius:10px;background:transparent;color:var(--ink-secondary);font-size:13.5px;text-align:left;cursor:pointer;transition:background-color 120ms,color 120ms}' +
      '.pal-row:hover,.pal-row.on{background:var(--bg-surface-2);color:var(--ink-primary)}' +
      '.pal-row-l{display:flex;align-items:center;gap:10px;min-width:0;flex:1}' +
      '.pal-row-l span{min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
      '.pal-row-l svg{opacity:.72;flex-shrink:0}.pal-row.on .pal-row-l svg{opacity:1;color:var(--accent-brand-ink,currentColor)}' +
      '.pal-row-r{display:inline-flex;align-items:center;gap:8px;flex:none}' +
      '.pal-meta{font-size:11.5px;padding:2px 7px;border-radius:6px;background:var(--bg-surface-1,rgba(127,127,127,.1));color:var(--ink-muted);white-space:nowrap}' +
      '.pal-enter{display:none;align-items:center;justify-content:center;width:22px;height:22px;border-radius:6px;background:var(--accent-brand,var(--ink-primary));color:#fff;font-size:11.5px;font-weight:600}' +
      '.pal-row.on .pal-enter{display:inline-flex}' +
      '.pal-foot{display:flex;align-items:center;gap:16px;flex:none;flex-wrap:wrap;min-height:38px;padding:8px 16px;border-top:1px solid var(--border-hairline);background:var(--bg-surface-1,var(--bg-surface));font-size:11.5px;color:var(--ink-muted)}' +
      '.pal-hint{display:inline-flex;align-items:center;gap:5px}' +
      '@media(max-width:640px){.pal-scrim{padding:12px 10px}.pal-row{min-height:44px;font-size:14.5px}.pal-enter{display:none!important}}';
    document.head.appendChild(st);
  }

  function _saveThemeCmd(mode) {
    var prev = K.theme;
    applyTheme(mode);
    act('update_settings', { settings: { theme: mode } }).then(function (r) {
      if (!r || !r.ok) { applyTheme(prev || 'system'); toast((r && r.error) || 'Failed to save theme', 'error'); }
    });
  }
  function getCommands(q) {
    var touch = !!(window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches);
    var cmds = [
      { cat: 'Actions', grp: 'Actions', label: 'New transfer', meta: 'N', icon: 'plus', run: function () { focusComposer(); } },
      { cat: 'Actions', grp: 'Actions', label: 'Create torrent', meta: 'C', icon: 'sprout', run: function () { if (window.focusCreateTorrent) window.focusCreateTorrent(); else location.href = '/upload?create=1'; } },
      { cat: 'Actions', grp: 'Actions', label: 'Search public torrents', meta: '13 indexes', icon: 'search', run: function () { location.href = '/workstation?search=1'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Workstation', meta: 'Queue', icon: 'workstation', run: function () { location.href = '/workstation'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Upload & create torrent', meta: 'Page', icon: 'upload', run: function () { location.href = '/upload'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Library', meta: 'History', icon: 'library', run: function () { location.href = '/history'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Settings', meta: 'Preferences', icon: 'sliders-horizontal', run: function () { location.href = '/settings'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Help Center', meta: 'Docs', icon: 'circle-help', run: function () { location.href = '/help'; } },
      { cat: 'Settings', grp: 'Settings', label: 'Theme: Dark', meta: 'Appearance', icon: 'settings', run: function () { _saveThemeCmd('dark'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Theme: Light', meta: 'Appearance', icon: 'settings', run: function () { _saveThemeCmd('light'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Theme: System', meta: 'Appearance', icon: 'settings', run: function () { _saveThemeCmd('system'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Engine Mode: Auto', meta: 'Engine', icon: 'zap', run: function () { setEngineMode('auto'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Engine Mode: Normal', meta: 'Engine', icon: 'torrent', run: function () { setEngineMode('normal'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Engine Mode: WebRTC', meta: 'Engine', icon: 'globe', run: function () { setEngineMode('webtorrent'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Privacy preferences', meta: 'Security', icon: 'shield-check', run: function () { window.openCookiePrefs && window.openCookiePrefs(); } }
    ];
    if (!touch) {
      cmds.push({ cat: 'Actions', grp: 'Actions', label: 'Toggle sidebar', meta: '[', icon: 'sidebar', run: function () { window.toggleSidebar && window.toggleSidebar(); } });
      cmds.push({ cat: 'Settings', grp: 'Settings', label: 'Keyboard shortcuts', meta: '?', icon: 'keyboard', run: function () { location.href = '/settings#sec-shortcuts'; } });
    }
    var jobs = window.__kyokoJobs || K.jobs || [], seen = Object.create(null);
    if (Array.isArray(jobs)) {
      jobs.slice(0, 15).forEach(function (j) {
        if (!j || !j.name) return;
        seen[j.name] = true;
        cmds.unshift({ cat: 'Transfers', grp: 'Recents', label: j.name, meta: j.status || 'Active', icon: 'torrent', run: function () { if (window.openInspector && j.id) window.openInspector(j.id); else location.href = '/workstation'; } });
      });
    }
    palHist.forEach(function (h) {
      if (!h || !h.name || Object.prototype.hasOwnProperty.call(seen, h.name)) return;
      cmds.push({ cat: 'Library', grp: 'Library', label: h.name, meta: h.status || 'Saved', icon: 'library', run: function () { location.href = '/history?q=' + encodeURIComponent(h.name); } });
    });
    if (q) {
      cmds.push({ cat: 'Actions', grp: 'Actions', label: 'Search torrents for "' + q + '"', meta: 'Public indexes', icon: 'search', run: function () { location.href = '/workstation?q=' + encodeURIComponent(q); } });
    }
    return cmds;
  }

  function ensurePalette() {
    if (palBg) return palBg;
    ensurePaletteStyle();
    palBg = document.createElement('div');
    palBg.className = 'pal-scrim palette-bg';
    palBg.id = 'kyokoPalette';
    palBg.setAttribute('role', 'dialog');
    palBg.setAttribute('aria-modal', 'true');
    palBg.setAttribute('aria-label', 'Search');
    palBg.setAttribute('data-open', 'false');
    var pillsHtml = PAL_CATS.map(function (c) {
      return '<button type="button" class="pal-pill" data-pcat="' + c + '" aria-pressed="' + (c === 'All' ? 'true' : 'false') + '">' + c + '</button>';
    }).join('');
    palBg.innerHTML =
      '<div class="pal-dialog palette-card">' +
        '<div class="pal-head">' +
          I('search', 17) +
          '<input type="text" id="palInput" placeholder="Search transfers, library, pages, or commands" aria-label="Search transfers, library, pages, and settings" autocomplete="off">' +
          '<button type="button" class="pal-clear" id="palClearBtn" aria-label="Clear search" hidden>' + I('x', 14) + '</button>' +
          '<button type="button" class="icon-btn sm" id="palCloseBtn" aria-label="Close">' + I('x', 16) + '</button>' +
        '</div>' +
        '<div class="pal-pills" id="palPills" role="group" aria-label="Filter category">' + pillsHtml + '</div>' +
        '<div class="pal-list" id="palList" role="listbox"></div>' +
        '<div class="pal-foot">' +
          '<span class="pal-hint">Close <kbd>Esc</kbd></span>' +
          '<span class="pal-hint">Change type <kbd>&larr;</kbd><kbd>&rarr;</kbd></span>' +
          '<span class="pal-hint">Navigate <kbd>&uarr;</kbd><kbd>&darr;</kbd></span>' +
          '<span class="pal-hint">Open <kbd>&crarr;</kbd></span>' +
        '</div>' +
      '</div>';
    document.body.appendChild(palBg);
    palInput = palBg.querySelector('#palInput');
    palList = palBg.querySelector('#palList');
    palPills = palBg.querySelector('#palPills');
    palBg.addEventListener('mousedown', function (e) { if (e.target === palBg) closePalette(); });
    palBg.querySelector('#palCloseBtn').addEventListener('click', closePalette);
    palPills.addEventListener('click', function (e) {
      var b = e.target.closest('[data-pcat]'); if (!b) return;
      setPalCat(b.getAttribute('data-pcat')); palInput.focus();
    });
    var palClearBtn = palBg.querySelector('#palClearBtn');
    function syncPalClear() { if (palClearBtn) palClearBtn.hidden = !palInput.value; }
    if (palClearBtn) palClearBtn.addEventListener('click', function () { palInput.value = ''; syncPalClear(); renderPalette(); palInput.focus(); });
    palInput.addEventListener('input', function () { syncPalClear(); renderPalette(); });
    palInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closePalette(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); palIdx = Math.min(Math.max(0, palFiltered.length - 1), palIdx + 1); paintPalActive(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); palIdx = Math.max(0, palIdx - 1); paintPalActive(); }
      else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && (!palInput.value || e.altKey)) {
        e.preventDefault();
        var ci = PAL_CATS.indexOf(palCat);
        setPalCat(PAL_CATS[(ci + (e.key === 'ArrowRight' ? 1 : -1) + PAL_CATS.length) % PAL_CATS.length]);
      } else if (e.key === 'Enter' && palFiltered[palIdx]) {
        e.preventDefault(); var cmd = palFiltered[palIdx]; closePalette(); cmd.run();
      }
    });
    window.__escStack.push(function () {
      if (palBg && palBg.getAttribute('data-open') === 'true') { closePalette(); return true; }
      return false;
    });
    return palBg;
  }
  function setPalCat(cat) {
    palCat = cat || 'All';
    if (palPills) $$('.pal-pill', palPills).forEach(function (p) { p.setAttribute('aria-pressed', p.getAttribute('data-pcat') === palCat ? 'true' : 'false'); });
    renderPalette();
  }
  function paintPalActive() {
    var rows = $$('.pal-row', palList);
    rows.forEach(function (el, i) { el.classList.toggle('on', i === palIdx); });
    if (rows[palIdx]) rows[palIdx].scrollIntoView({ block: 'nearest' });
  }
  function renderPalette() {
    var raw = (palInput.value || '').trim(), q = raw.toLowerCase();
    palFiltered = getCommands(raw).filter(function (c) {
      return (palCat === 'All' || c.cat === palCat) && (!q || c.label.toLowerCase().indexOf(q) >= 0 || (c.meta && c.meta.toLowerCase().indexOf(q) >= 0));
    });
    palIdx = 0;
    if (!palFiltered.length) {
      palList.innerHTML = '<div class="empty" style="padding:28px;text-align:center;color:var(--ink-muted)">No matching results.</div>';
      return;
    }
    var lastGrp = '', out = [];
    palFiltered.forEach(function (c, i) {
      if (palCat === 'All' && c.grp !== lastGrp) { lastGrp = c.grp; out.push('<div class="pal-sec">' + esc(c.grp) + '</div>'); }
      out.push(
        '<button type="button" class="pal-row palette-item' + (i === 0 ? ' on' : '') + '" role="option" data-pi="' + i + '">' +
          '<span class="pal-row-l">' + I(c.icon, 16) + '<span>' + esc(c.label) + '</span></span>' +
          '<span class="pal-row-r">' + (c.meta ? '<span class="pal-meta">' + esc(c.meta) + '</span>' : '') + '<span class="pal-enter" aria-hidden="true">&#8629;</span></span>' +
        '</button>'
      );
    });
    palList.innerHTML = out.join('');
    $$('.pal-row', palList).forEach(function (b) {
      b.addEventListener('click', function () { var c = palFiltered[Number(b.getAttribute('data-pi'))]; closePalette(); if (c) c.run(); });
      b.addEventListener('pointerenter', function () { palIdx = Number(b.getAttribute('data-pi')); paintPalActive(); });
    });
  }
  window.__kyokoPalOpen = function () { return !!(palBg && palBg.getAttribute('data-open') === 'true'); };
  window.openPalette = function (cat) {
    palPrevFocus = document.activeElement;
    ensurePalette();
    palInput.value = '';
    var _pc = palBg.querySelector('#palClearBtn'); if (_pc) _pc.hidden = true;
    setPalCat(cat || 'All');
    palBg.classList.add('open');
    palBg.setAttribute('data-open', 'true');
    if (!palHistLoaded) {
      palHistLoaded = true;
      act('get_history', { query: '', category: 'all', status: 'all', sort: 'newest', page: 1, page_size: 20 }).then(function (r) {
        if (r && Array.isArray(r.items)) { palHist = r.items; if (palBg.getAttribute('data-open') === 'true') renderPalette(); }
      }).catch(function () {});
    }
    setTimeout(function () { if (window.safeFocus) safeFocus(palInput); }, 20);
  };
  window.closePalette = function () {
    if (!palBg) return;
    palBg.classList.remove('open');
    palBg.setAttribute('data-open', 'false');
    if (palPrevFocus && palPrevFocus.focus) { try { palPrevFocus.focus(); } catch (e) {} }
  };

  /* ---------- Persistent left sidebar collapse (desktop only; phones use the dock) ---------- */
  var SB_KEY = 'kyoko_sb_collapsed';
  function isMobileViewport() { return window.innerWidth < 900; }
  function applySidebarState(collapsed, persist) {
    var shell = $('.app-shell');
    if (!shell) return;
    shell.setAttribute('data-sidebar', collapsed ? 'collapsed' : 'open');
    document.documentElement.setAttribute('data-sb-init', collapsed ? 'collapsed' : 'open');
    var btn = $('#sbToggle');
    if (btn) {
      btn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
      btn.setAttribute('aria-label', collapsed ? 'Expand sidebar' : 'Collapse sidebar');
    }
    if (persist) {
      try {
        if (!window.kyokoConsentAllows || window.kyokoConsentAllows('preferences')) localStorage.setItem(SB_KEY, collapsed ? '1' : '0');
        else localStorage.removeItem(SB_KEY);
      } catch (e) {}
    }
  }
  window.toggleSidebar = function (force) {
    var shell = $('.app-shell');
    if (!shell) return;
    if (isMobileViewport()) return; /* phones have no sidebar: navigation lives in the bottom dock */
    var isCol = shell.getAttribute('data-sidebar') === 'collapsed';
    var nextCol = typeof force === 'boolean' ? force : !isCol;
    applySidebarState(nextCol, true);
  };
  function initSidebar() {
    var shell = $('.app-shell');
    if (!shell) return;
    var saved = null;
    try { saved = localStorage.getItem(SB_KEY); } catch (e) {}
    var inColabFrame = !!(K.inColab || (window.self !== window.top));
    var startCollapsed = saved !== null ? (saved === '1') : (inColabFrame && window.innerWidth < 1100);
    applySidebarState(startCollapsed, false);
    requestAnimationFrame(function () { requestAnimationFrame(function () { document.documentElement.removeAttribute('data-no-anim'); }); });

    var sbBtn = $('#sbToggle');
    if (sbBtn) sbBtn.addEventListener('click', function (e) { e.stopPropagation(); window.toggleSidebar(); });
    var newBtn = $('#sbNewTransfer');
    if (newBtn) newBtn.addEventListener('click', function () { focusComposer(); });
    var mbNew = $('#mbNew');
    if (mbNew) mbNew.addEventListener('click', function () { focusComposer(); });
    var srchBtn = $('#sbSearch') || $('[data-action="open-search"]');
    if (srchBtn) srchBtn.addEventListener('click', function () { openPalette(); });
  }

  /* ---------- Sidebar recents search & View all threshold ---------- */
  var sbRecentJobs = [], sbRecentHist = [], SB_RECENT_MAX = 10, sbRecentQuery = '', sbRecentsBound = false, sbHistFetched = false;
  function mergedRecents() {
    var seen = {}, out = [];
    sbRecentJobs.concat(sbRecentHist).forEach(function (j) {
      if (!j || !j.name) return;
      var k = String(j.info_hash || j.name).toLowerCase();
      if (!Object.prototype.hasOwnProperty.call(seen, k)) { seen[k] = true; out.push(j); }
    });
    return out;
  }
  function drawSidebarRecents() {
    var ul = $('#sbRecentsList'), va = $('#sbViewAll'); if (!ul) return;
    var all = mergedRecents(), q = sbRecentQuery.trim().toLowerCase();
    var filtered = q ? all.filter(function (j) { return String(j.name || '').toLowerCase().indexOf(q) >= 0; }) : all;
    if (va) va.hidden = filtered.length <= SB_RECENT_MAX;
    if (!filtered.length) { ul.innerHTML = '<li class="sb-recent-empty">' + (q ? 'No matches' : 'Nothing here yet') + '</li>'; return; }
    ul.innerHTML = filtered.slice(0, SB_RECENT_MAX).map(function (j) {
      var attr = j._hist
        ? ('data-sb-hist="' + esc(j.name) + '" data-sb-hid="' + esc(j.id || '') + '"')
        : ('data-sb-job="' + esc(j.id) + '"');
      return '<li><button type="button" class="sb-recent-item" ' + attr + ' title="' + esc(j.name) + '"><span class="sb-recent-bullet" aria-hidden="true"></span><span class="sb-recent-name">' + esc(j.name) + '</span></button></li>';
    }).join('');
  }
  window.renderSidebarRecents = function (jobs) {
    sbRecentJobs = Array.isArray(jobs) ? jobs : [];
    if (!sbRecentsBound) {
      sbRecentsBound = true;
      var inp = $('#sbRecentSearch'), clr = $('#sbRecentSearchClear'), ul = $('#sbRecentsList');
      function syncSbClear() { if (clr && inp) clr.hidden = !inp.value; }
      if (inp) {
        inp.addEventListener('input', function () { sbRecentQuery = inp.value || ''; syncSbClear(); drawSidebarRecents(); });
        inp.addEventListener('keydown', function (e) {
          if (e.key === 'Escape' && inp.value) {
            e.stopPropagation(); inp.value = ''; sbRecentQuery = ''; syncSbClear(); drawSidebarRecents();
          }
        });
      }
      if (clr && inp) {
        clr.addEventListener('click', function () { inp.value = ''; sbRecentQuery = ''; syncSbClear(); drawSidebarRecents(); inp.focus(); });
      }
      window.scrollToRecentRow = function (rowEl) {
        if (!rowEl || !rowEl.getBoundingClientRect) return false;
        var r = rowEl.getBoundingClientRect();
        var isPhone = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
        var topMargin = isPhone ? 60 : 12;
        var topZone = Math.min(280, Math.max(160, window.innerHeight * 0.38));
        var alreadyAtTop = r.top >= topMargin && r.top <= topZone && r.bottom <= window.innerHeight;
        if (!alreadyAtTop) {
          var targetY = Math.max(0, window.scrollY + r.top - topMargin - 12);
          try { window.scrollTo({ top: targetY, behavior: 'smooth' }); }
          catch (err) { window.scrollTo(0, targetY); }
        }
        rowEl.classList.remove('recent-jump-flash');
        void rowEl.offsetWidth;
        rowEl.classList.add('recent-jump-flash');
        return !alreadyAtTop;
      };
      if (ul) {
        ul.addEventListener('click', function (e) {
          var h = e.target.closest('[data-sb-hist]');
          if (h) {
            var hname = h.getAttribute('data-sb-hist') || '';
            var hid = h.getAttribute('data-sb-hid') || '';
            if (typeof window.__kyFocusHistoryRecent === 'function') {
              e.preventDefault();
              window.__kyFocusHistoryRecent(hid, hname);
              return;
            }
            location.href = '/history?q=' + encodeURIComponent(hname) + (hid ? '&hid=' + encodeURIComponent(hid) : '');
            return;
          }
          var jb = e.target.closest('[data-sb-job]');
          if (jb) {
            var jid = jb.getAttribute('data-sb-job') || '';
            if (typeof window.__kyFocusWorkstationRecent === 'function') {
              e.preventDefault();
              window.__kyFocusWorkstationRecent(jid);
              return;
            }
            if (jid) location.href = '/workstation?job=' + encodeURIComponent(jid);
          }
        });
      }
      if (!sbHistFetched) {
        window.refreshSidebarRecents();
      }
    }
    drawSidebarRecents();
  };
  window.refreshSidebarRecents = function () {
    palHistLoaded = false;
    sbHistFetched = true;
    return act('get_history', { query: '', category: 'all', status: 'all', sort: 'newest', page: 1, page_size: 50 }).then(function (r) {
      sbRecentHist = (r && Array.isArray(r.items)) ? r.items.map(function (x) { return Object.assign({ _hist: true }, x); }) : [];
      drawSidebarRecents();
    }).catch(function () {});
  };
  function initTooltips() {
    if (!window.matchMedia || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    var tip = document.createElement('div'); tip.className = 'k-tip'; tip.id = 'kTip'; tip.setAttribute('role', 'tooltip');
    document.body.appendChild(tip);
    var cur = null;
    function hide() { cur = null; tip.classList.remove('open'); }
    function show(el) {
      var label = el.getAttribute('data-tip'); if (!label) return hide();
      var shell = document.querySelector('.app-shell');
      var inSidebar = !!(el.closest && el.closest('.sidebar'));
      var sbCollapsed = !!(shell && shell.getAttribute('data-sidebar') === 'collapsed');
      /* Expanded sidebar items already display their full label and inline shortcut badge */
      if (inSidebar && !sbCollapsed && (el.classList.contains('sb-item') || el.classList.contains('sb-status-pill'))) {
        return hide();
      }
      var kbd = el.getAttribute('data-kbd') || '';
      tip.innerHTML = '<span>' + esc(label) + '</span>' + (kbd ? '<kbd class="k-tip-kbd">' + esc(kbd) + '</kbd>' : '');
      tip.classList.add('open');
      var r = el.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight;
      var left, top;
      if (inSidebar && sbCollapsed) {
        left = Math.min(window.innerWidth - tw - 8, r.right + 10);
        top = Math.max(8, Math.min(window.innerHeight - th - 8, r.top + (r.height - th) / 2));
      } else {
        left = Math.max(8, Math.min(window.innerWidth - tw - 8, r.left + (r.width - tw) / 2));
        top = r.top - th - 8;
        if (top < 8) top = r.bottom + 8;
      }
      tip.style.left = Math.round(left) + 'px'; tip.style.top = Math.round(top) + 'px';
      cur = el;
    }
    document.addEventListener('pointerover', function (e) {
      var el = e.target.closest ? e.target.closest('[data-tip]') : null;
      if (el && el !== cur) show(el);
    });
    document.addEventListener('pointerout', function (e) {
      if (cur && (!e.relatedTarget || !cur.contains(e.relatedTarget))) hide();
    });
    document.addEventListener('pointerdown', hide, true);
    document.addEventListener('scroll', hide, { capture: true, passive: true });
  }
  function sbDotState(j) { return j.status === 'complete' ? 'ok' : (j.status === 'error' ? 'err' : ((j.status === 'paused' || j.status === 'queued') ? 'warn' : 'active')); }
  function sbRender(r) {
    var jobs = (r && r.jobs) || [];
    window.__kyokoJobs = jobs; K.jobs = jobs;
    var act = jobs.filter(function (j) { return ['downloading', 'resolving', 'syncing_drive', 'packaging'].indexOf(j.status) > -1; }).length;
    var b = $('#sbActiveCount'); if (b) { b.textContent = String(act); b.hidden = act === 0; }
    var d = $('#sbConnDot'); if (d) d.setAttribute('data-state', 'ok');
    var st = $('#sbStatusText'); if (st && st.textContent === 'Engine offline') st.textContent = 'Your Desktop';
    var sp = $('#sbSpeed'); if (sp) sp.textContent = (r.agg_dl > 0 || r.agg_ul > 0) ? '\u2193 ' + fmtRate(r.agg_dl) + '  \u2191 ' + fmtRate(r.agg_ul) : 'Idle';
    window.renderSidebarRecents(jobs);
  }
  function startSidebarSync() {
    if (!$('#sbRecentsList') || $('#addForm')) return;
    var busy = false;
    async function tick() {
      if (busy || document.hidden) return;
      busy = true;
      try {
        var r = await api('poll', {});
        if (r && Array.isArray(r.jobs)) sbRender(r);
        else { var d = $('#sbConnDot'); if (d) d.setAttribute('data-state', 'warn'); var t = $('#sbStatusText'); if (t) t.textContent = 'Engine offline'; }
      } catch (e) {}
      busy = false;
    }
    tick(); setInterval(tick, 4000);
    document.addEventListener('visibilitychange', function () { if (!document.hidden) tick(); });
    document.addEventListener('click', function (e) { if (e.target.closest('[data-sb-job]')) location.href = '/workstation'; });
  }

  function focusComposer() {
    var inp = $('#magnetInput') || $('#addInput');
    if (inp) { if (window.safeFocus) safeFocus(inp); inp.scrollIntoView({ behavior: 'smooth', block: 'center' }); return true; }
    location.href = '/workstation?new=1';
    return false;
  }
  function triggerOpenSearch() {
    var ev = new CustomEvent('kyoko:shortcut', { detail: { action: 'open_search' }, cancelable: true });
    if (document.dispatchEvent(ev)) {
      var s = document.querySelector('.search-field input, .search input, #docQ');
      if (s) { s.focus(); s.select(); }
      else openPalette();
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    initAccordions(document);
    initSidebar();
    initTooltips();
    startSidebarSync();
    document.addEventListener('input', function (e) {
      var box = e.target.closest && e.target.closest('.search-field, .search');
      if (box) box.classList.toggle('has-value', !!e.target.value);
    }, true);
    document.addEventListener('click', function (e) {
      var clr = e.target.closest && e.target.closest('.search-field .clear, .search .clear');
      if (!clr) return;
      var box = clr.closest('.search-field, .search'), inp = box && box.querySelector('input');
      if (inp) { inp.value = ''; box.classList.remove('has-value'); inp.dispatchEvent(new Event('input', { bubbles: true })); inp.focus(); }
    });
    var cb = $('#cmdBtn');
    if (cb) cb.addEventListener('click', function () { openPalette(); });
    if (location.search.indexOf('new=1') >= 0) {
      var inp = $('#magnetInput') || $('#addInput');
      if (inp) setTimeout(function () { if (window.safeFocus) safeFocus(inp); }, 60);
    }
  });
"""

from app.ui.assets import QR_JS

CORE_JS = "(function () {\n" + CORE_JS_PART1 + "\n" + CORE_JS_PART2 + "\n" + QR_JS + "\n" + CORE_JS_PART3 + "\n})();\n"
