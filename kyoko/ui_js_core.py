# kyoko/ui_js_core.py — Shared DOM, API, formatters, toasts, clipboard, hash extraction,
# Colab download bridge, and extension auto-pair messaging.

CORE_JS_PART1 = r"""
  'use strict';
  var K = window.KYOKO = window.KYOKO || {};
  var ICONS = window.ICONS || {};

  window.$ = function (s, r) { return (r || document).querySelector(s); };
  window.$$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  window.esc = function (s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  };
  window.I = function (name, size) {
    var s = ICONS[name] || ICONS.info || '';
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
    if (/^[a-fA-F0-9]{40}$/.test(s)) return s.toLowerCase();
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

  /* ---------- Regex search is always on ---------- */
  window.makeMatcher = function (q) {
    q = String(q || '').trim();
    if (!q) return function () { return true; };
    var rx = null;
    try { rx = new RegExp(q, 'i'); } catch (e) { rx = null; }
    var toks = q.toLowerCase().split(/[\s._\-\/]+/).filter(Boolean);
    return function (text) {
      var s = String(text == null ? '' : text);
      if (rx && rx.test(s)) return true;
      var low = s.toLowerCase();
      for (var i = 0; i < toks.length; i++) if (low.indexOf(toks[i]) === -1) return false;
      return true;
    };
  };

  /* ---------- Toasts ---------- */
  window.toast = function (msg, kind, opts) {
    if (kind === true) kind = 'error';
    kind = kind || 'info';
    var box = $('#toasts'); if (!box) return;
    var text = (msg && typeof msg === 'object')
      ? String(msg.title || msg.text || '') + (msg.body ? ' — ' + msg.body : '')
      : String(msg == null ? '' : msg) + (opts && opts.body ? ' — ' + opts.body : '');
    var el = document.createElement('div');
    el.className = 'toast ' + kind;
    el.setAttribute('role', kind === 'error' ? 'alert' : 'status');
    el.innerHTML = '<span class="toast-icon">' + I(kind === 'error' ? 'triangle-alert' : (kind === 'success' ? 'circle-check' : 'info'), 15) + '</span><span class="toast-text"></span><button type="button" class="toast-close" aria-label="Dismiss">' + I('x', 14) + '</button>';
    el.querySelector('.toast-text').textContent = text;
    function kill() { el.classList.add('leaving'); setTimeout(function () { if (el.parentNode) el.parentNode.removeChild(el); }, 180); }
    el.querySelector('.toast-close').addEventListener('click', kill);
    box.appendChild(el);
    while (box.children.length > 4) box.removeChild(box.firstChild);
    setTimeout(kill, kind === 'error' ? 5200 : 3200);
  };

  /* ---------- API ---------- */
  window.api = async function (endpoint, payload) {
    var ep = String(endpoint).replace(/^api\//, '');
    try {
      if (!K.standalone && window.google && google.colab && google.colab.kernel) {
        var r0 = await google.colab.kernel.invokeFunction('kyoko.' + ep, payload ? [payload] : [], {});
        return (r0 && r0.data && r0.data['application/json']) || {};
      }
      var res = await fetch('/api/' + ep, {
        method: 'POST', credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-Kyoko-Token': K.token || '' },
        body: JSON.stringify(payload || {})
      });
      var data = await res.json().catch(function () { return { ok: false, error: 'HTTP ' + res.status }; });
      if (!res.ok && !data.error) data.error = 'HTTP ' + res.status;
      if (res.status === 429 || res.status === 401 || res.status === 403) { data.ok = false; }
      return data;
    } catch (e) {
      return { ok: false, offline: true, error: 'Cannot reach the local Kyoko server.' };
    }
  };
  window.act = function (action, extra) { return api('action', Object.assign({ action: action }, extra || {})); };
  window.colabDownload = async function (path) {
    if (!path) return;
    if (!K.standalone && window.google && google.colab && google.colab.kernel) {
      var r = await api('colab_download', { path: path });
      if (r && r.ok) toast('Browser download triggered', 'success');
      else toast((r && r.error) || 'Could not download file from Colab', 'error');
      return;
    }
    window.open('/download?path=' + encodeURIComponent(path) + '&token=' + encodeURIComponent(K.token || ''), '_blank', 'noopener');
  };

  /* ---------- Extension auto-pair bridge (loopback only) ---------- */
  function postExtToken() {
    if (location.hostname !== '127.0.0.1' && location.hostname !== 'localhost') return;
    if (!K.token) return;
    window.postMessage({
      type: 'KYOKO_EXT_TOKEN',
      token: K.token,
      port: Number(location.port || 6888),
      origin: location.origin,
      engineMode: (K.settings && K.settings.torrent_engine_mode) || 'auto',
      customSearchUrls: (K.settings && K.settings.custom_search_urls) || []
    }, location.origin);
  }
  window.postExtToken = postExtToken;
  window.addEventListener('message', function (ev) {
    if (ev.source !== window || !ev.data) return;
    if (ev.data.type === 'KYOKO_EXT_HELLO') postExtToken();
  });

  /* ---------- Touch Detection & Keyboard-Safe Focus ---------- */
  window.__isTouchDevice = function () {
    return !!(window.KyokoNative || /KyokoAndroid|Android|iPhone|iPad|iPod/i.test(navigator.userAgent || '') ||
      (window.matchMedia && window.matchMedia('(pointer: coarse)').matches));
  };
  window.safeFocus = function (node) {
    if (!node || window.__isTouchDevice()) return;
    try { node.focus(); } catch (e) {}
  };


  /* ---------- Typography (Anthropic Serif default) & Low-End Tier ---------- */
  window.applyFont = K.applyFont = function (font) {
    var valid = (font === 'sans' || font === 'system') ? font : 'serif';
    document.documentElement.setAttribute('data-font', valid);
    try { localStorage.setItem('kyoko-font', valid); } catch (e) {}
    return valid;
  };
  (function initFontAndPerf() {
    try {
      var savedFont = localStorage.getItem('kyoko-font');
      if (savedFont === 'serif' || savedFont === 'sans' || savedFont === 'system') {
        document.documentElement.setAttribute('data-font', savedFont);
      } else if (!document.documentElement.getAttribute('data-font')) {
        document.documentElement.setAttribute('data-font', 'serif');
      }
    } catch (e) {}
    try {
      var lowMem = navigator.deviceMemory && navigator.deviceMemory <= 4;
      var lowCpu = navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4;
      if (lowMem || lowCpu) document.documentElement.classList.add('is-low-end');
    } catch (e) {}
  })();
  K.safeFocus = window.safeFocus;
  K.toast = window.toast;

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
