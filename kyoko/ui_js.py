# kyoko/ui_js.py — Shared client runtime injected into every page.
# Provides: api(), toasts, custom <select> replacement (no native dropdowns anywhere), floating menus,
# confirm/prompt dialogs, clipboard helpers, formatters and an always-on regex matcher.
# Plain (non-f) string: braces are literal JS.

CORE_JS = r"""
(function () {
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

  /* ---------- Regex search is always on: a valid pattern matches as regex, anything else falls back to words ---------- */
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
  window.toast = function (msg, kind) {
    if (kind === true) kind = 'error';
    kind = kind || 'info';
    var box = $('#toasts'); if (!box) return;
    var el = document.createElement('div');
    el.className = 'toast ' + kind;
    el.setAttribute('role', kind === 'error' ? 'alert' : 'status');
    el.innerHTML = '<span class="toast-icon">' + I(kind === 'error' ? 'triangle-alert' : (kind === 'success' ? 'circle-check' : 'info'), 15) + '</span><span class="toast-text"></span><button type="button" class="toast-close" aria-label="Dismiss">' + I('x', 14) + '</button>';
    el.querySelector('.toast-text').textContent = String(msg == null ? '' : msg);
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

  /* ---------- Clipboard ---------- */
  window.copyText = async function (text) {
    text = String(text == null ? '' : text);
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
  document.addEventListener('click', function (e) {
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

  /* ---------- Search inputs: clear button + has-value state ---------- */
  window.bindSearch = function (root, onChange, wait) {
    var input = root.querySelector('input'); var clr = root.querySelector('.clear');
    var fire = debounce(function () { onChange(input.value.trim()); }, wait == null ? 180 : wait);
    function sync() { root.classList.toggle('has-value', !!input.value); }
    input.addEventListener('input', function () { sync(); fire(); });
    input.addEventListener('keydown', function (e) { if (e.key === 'Escape' && input.value) { input.value = ''; sync(); onChange(''); e.stopPropagation(); } });
    if (clr) clr.addEventListener('click', function () { input.value = ''; sync(); onChange(''); input.focus(); });
    sync();
    return { input: input, sync: sync };
  };

  /* ---------- Floating action menu (kebabs) ---------- */
  var menuPop = null;
  function ensureMenu() {
    if (menuPop) return menuPop;
    menuPop = document.createElement('div'); menuPop.className = 'menu-pop'; menuPop.setAttribute('role', 'menu');
    document.body.appendChild(menuPop); return menuPop;
  }
  window.KMenu = {
    anchor: null,
    close: function () { if (menuPop) menuPop.classList.remove('active'); this.anchor = null; },
    open: function (anchor, items) {
      var pop = ensureMenu();
      if (this.anchor === anchor && pop.classList.contains('active')) { this.close(); return; }
      this.close(); closeAllSelects();
      pop.innerHTML = '';
      items.forEach(function (it) {
        if (!it || it.hidden) return;
        if (it.sep) { var s = document.createElement('div'); s.className = 'menu-sep'; pop.appendChild(s); return; }
        var b = document.createElement('button'); b.type = 'button'; b.className = 'menu-item' + (it.danger ? ' danger' : ''); b.setAttribute('role', 'menuitem');
        b.innerHTML = I(it.icon || 'circle-dot', 16) + '<span>' + esc(it.label) + '</span>';
        b.addEventListener('click', function () { KMenu.close(); try { it.onClick && it.onClick(); } catch (err) { console.error(err); } });
        pop.appendChild(b);
      });
      pop.classList.add('active'); this.anchor = anchor; this.place();
    },
    place: function () {
      var pop = menuPop, anchor = this.anchor; if (!pop || !anchor) return;
      var r = anchor.getBoundingClientRect(); var pw = pop.offsetWidth, ph = pop.offsetHeight;
      var left = Math.min(Math.max(8, r.right - pw), window.innerWidth - pw - 8);
      var top = r.bottom + 6; if (top + ph > window.innerHeight - 8) top = Math.max(8, r.top - ph - 6);
      pop.style.left = left + 'px'; pop.style.top = top + 'px';
    }
  };

  /* ---------- Custom dropdown: replaces every native <select> ---------- */
  var selPop = null, selCur = null;
  var valueDesc = Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value');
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
    var sel = st.sel; var opt = sel.options[sel.selectedIndex];
    var lab = st.label;
    if (opt && (opt.value !== '' || opt.text)) { lab.textContent = opt.text; lab.classList.toggle('ph', opt.value === '' && !!sel.dataset.placeholder); }
    else { lab.textContent = sel.dataset.placeholder || 'Select'; lab.classList.add('ph'); }
    st.trigger.disabled = sel.disabled;
  }
  function selPosition(st) {
    var pop = selPop, r = st.trigger.getBoundingClientRect();
    pop.style.minWidth = r.width + 'px'; pop.style.maxWidth = Math.max(r.width, 320) + 'px';
    var ph = pop.offsetHeight; var top = r.bottom + 6;
    if (top + ph > window.innerHeight - 8 && r.top > ph + 12) top = r.top - ph - 6;
    var left = Math.min(r.left, window.innerWidth - pop.offsetWidth - 8);
    pop.style.top = Math.max(8, top) + 'px'; pop.style.left = Math.max(8, left) + 'px';
  }
  function selOpen(st) {
    if (st.sel.disabled) return;
    if (selCur === st) { closeAllSelects(); return; }
    closeAllSelects(); KMenu.close();
    var pop = ensureSelPop(); pop.innerHTML = '';
    Array.prototype.forEach.call(st.sel.options, function (o, idx) {
      var d = document.createElement('div'); d.className = 'kdd-opt' + (o.selected ? ' selected' : '');
      d.setAttribute('role', 'option'); d.setAttribute('data-i', idx);
      if (o.disabled) d.setAttribute('aria-disabled', 'true');
      d.innerHTML = '<span>' + esc(o.text) + '</span><span class="ck">' + I('check', 15) + '</span>';
      d.addEventListener('click', function () { if (o.disabled) return; selChoose(st, idx); });
      pop.appendChild(d);
    });
    pop.classList.add('active'); st.wrap.classList.add('open'); st.trigger.setAttribute('aria-expanded', 'true'); selCur = st;
    selPosition(st);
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
    e.preventDefault();
    if (!open) { selOpen(st); return; }
    var opts = $$('.kdd-opt:not([aria-disabled="true"])', selPop); if (!opts.length) return;
    var cur = opts.findIndex(function (o) { return o.classList.contains('kb'); });
    if (cur < 0) cur = opts.findIndex(function (o) { return o.classList.contains('selected'); });
    if (e.key === 'Enter' || e.key === ' ') { if (cur >= 0) selChoose(st, Number(opts[cur].getAttribute('data-i'))); return; }
    cur = e.key === 'ArrowDown' ? Math.min(opts.length - 1, cur + 1) : Math.max(0, cur - 1);
    opts.forEach(function (o) { o.classList.remove('kb'); }); opts[cur].classList.add('kb'); opts[cur].scrollIntoView({ block: 'nearest' });
  }
  window.upgradeSelect = function (sel) {
    if (!sel || sel.__kdd || sel.multiple || sel.size > 1) return;
    var wrap = document.createElement('div'); wrap.className = 'kdd' + (sel.classList.contains('sm') ? ' sm' : '') + (sel.classList.contains('block') ? ' block' : '');
    if (sel.dataset.w) wrap.style.minWidth = sel.dataset.w;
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
    new MutationObserver(function () { selSync(st); if (selCur === st) selOpen(st), selOpen(st); }).observe(sel, { childList: true, subtree: true, attributes: true });
    selSync(st);
  };
  window.refreshSelect = function (sel) { if (sel && sel.__kdd) selSync(sel.__kdd); };
  document.addEventListener('click', function (e) {
    if (selCur && !e.target.closest('.kdd-pop') && !e.target.closest('.kdd')) closeAllSelects();
    if (menuPop && menuPop.classList.contains('active') && !e.target.closest('.menu-pop')) { var a = KMenu.anchor; if (!a || !a.contains(e.target)) KMenu.close(); }
  });
  window.addEventListener('resize', function () { closeAllSelects(); KMenu.close(); });
  document.addEventListener('scroll', function (e) {
    if (e.target && e.target.closest && e.target.closest('.kdd-pop,.menu-pop')) return;
    if (selCur) { if (document.body.contains(selCur.trigger)) selPosition(selCur); else closeAllSelects(); }
    if (menuPop && menuPop.classList.contains('active')) { if (KMenu.anchor && document.body.contains(KMenu.anchor)) KMenu.place(); else KMenu.close(); }
  }, true);
  function upgradeAll(root) { $$('select', root || document).forEach(window.upgradeSelect); }
  window.upgradeAllSelects = upgradeAll;
  new MutationObserver(function (muts) {
    muts.forEach(function (m) { Array.prototype.forEach.call(m.addedNodes, function (n) {
      if (n.nodeType !== 1) return; if (n.tagName === 'SELECT') upgradeSelect(n); else if (n.querySelectorAll) upgradeAll(n);
    }); });
  }).observe(document.documentElement, { childList: true, subtree: true });

  /* ---------- Dialogs (confirm / prompt) ---------- */
  window.dialog = function (o) {
    return new Promise(function (resolve) {
      var back = document.createElement('div'); back.className = 'modal-backdrop open'; back.setAttribute('role', 'dialog'); back.setAttribute('aria-modal', 'true');
      back.innerHTML = '<div class="modal-card' + (o.wide ? ' lg' : '') + '"><h3 class="modal-title"></h3><p class="modal-text"></p><div class="modal-body"></div><div class="modal-actions"></div></div>';
      var card = back.firstChild;
      card.querySelector('.modal-title').textContent = o.title || 'Confirm';
      var tx = card.querySelector('.modal-text'); if (o.text) tx.textContent = o.text; else tx.remove();
      var body = card.querySelector('.modal-body'); if (o.html) body.innerHTML = o.html; else body.remove();
      var acts = card.querySelector('.modal-actions');
      var cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'btn'; cancel.textContent = o.cancel || 'Cancel';
      var ok = document.createElement('button'); ok.type = 'button'; ok.className = 'btn ' + (o.danger ? 'danger solid' : 'primary'); ok.textContent = o.confirm || 'Confirm';
      if (o.hideCancel) cancel.style.display = 'none';
      acts.appendChild(cancel); acts.appendChild(ok);
      var done = false; window.__dlgStack = window.__dlgStack || []; window.__dlgStack.push(back);
      function finish(v) { if (done) return; done = true; document.removeEventListener('keydown', onKey, true); window.__dlgStack.splice(window.__dlgStack.indexOf(back), 1); back.remove(); resolve(v); }
      function onKey(e) { if (window.__dlgStack[window.__dlgStack.length - 1] !== back) return; if (e.key === 'Escape') { e.stopPropagation(); finish(false); } else if (e.key === 'Enter' && e.target.tagName !== 'TEXTAREA' && !e.target.closest('.kdd-pop')) { e.preventDefault(); finish(true); } }
      cancel.addEventListener('click', function () { finish(false); }); ok.addEventListener('click', function () { finish(true); });
      back.addEventListener('mousedown', function (e) { if (e.target === back) finish(false); });
      document.addEventListener('keydown', onKey, true);
      document.body.appendChild(back); upgradeAll(back);
      var f = card.querySelector('input,textarea'); (f || ok).focus();
      if (o.onOpen) o.onOpen(card);
      back.__card = card;
    });
  };
  window.confirmDialog = function (o) { return dialog(o); };
  window.promptDialog = async function (o) {
    var id = 'pd' + Math.random().toString(36).slice(2, 7);
    var html = '<div class="field"><label for="' + id + '">' + esc(o.label || 'Value') + '</label><input id="' + id + '" class="input" type="text" value="' + esc(o.value || '') + '" placeholder="' + esc(o.placeholder || '') + '" autocomplete="off"></div>';
    var val = null;
    var ok = await dialog({ title: o.title, text: o.text, html: html, confirm: o.confirm || 'Save', onOpen: function (card) { var i = card.querySelector('input'); i.addEventListener('input', function () { val = i.value; }); val = i.value; i.select(); } });
    return ok ? (val == null ? '' : val).trim() : null;
  };

  /* ---------- Navigation menu, escape handling ---------- */
  window.toggleNav = function (force) {
    var open = typeof force === 'boolean' ? force : !document.body.classList.contains('nav-open');
    document.body.classList.toggle('nav-open', open);
    var b = $('#navToggle'); if (b) { b.setAttribute('aria-expanded', open ? 'true' : 'false'); b.setAttribute('aria-label', open ? 'Close menu' : 'Open menu'); }
  };
  document.addEventListener('click', function (e) {
    if (document.body.classList.contains('nav-open') && !e.target.closest('#appSidebar') && !e.target.closest('#navToggle')) toggleNav(false);
  });
  window.__escStack = [];
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    if (selCur) { closeAllSelects(); return; }
    if (menuPop && menuPop.classList.contains('active')) { KMenu.close(); return; }
    for (var i = window.__escStack.length - 1; i >= 0; i--) { if (window.__escStack[i]()) return; }
    if (document.body.classList.contains('nav-open')) toggleNav(false);
  });

  /* ---------- Theme (set in Settings; 'system' follows the OS) ---------- */
  window.applyTheme = function (mode) {
    var dark = mode === 'dark' || (mode !== 'light' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.classList.toggle('dark', !!dark);
    K.theme = mode;
  };
  if (window.matchMedia) {
    var mq = matchMedia('(prefers-color-scheme: dark)');
    var onMq = function () { if (K.theme === 'system') applyTheme('system'); };
    if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
  }

  /* ---------- Notifications for finished / failed transfers (driven by Settings) ---------- */
  window.notifyEvent = function (title, body, kind) {
    var s = K.settings || {};
    var on = kind === 'error' ? s.notify_on_error !== false : s.notify_on_complete !== false;
    if (!on) return;
    if (s.notify_toasts !== false) toast(title + (body ? ' — ' + body : ''), kind === 'error' ? 'error' : 'success');
    if (s.notify_sound) {
      try {
        var C = window.AudioContext || window.webkitAudioContext; if (C) {
          var ctx = new C(), t = ctx.currentTime;
          [587.33, 880].forEach(function (f, i) {
            var o = ctx.createOscillator(), g = ctx.createGain(); o.type = 'sine'; o.frequency.setValueAtTime(f, t + i * 0.11);
            g.gain.setValueAtTime(0.001, t + i * 0.11); g.gain.exponentialRampToValueAtTime(0.08, t + i * 0.11 + 0.02); g.gain.exponentialRampToValueAtTime(0.001, t + i * 0.11 + 0.22);
            o.connect(g); g.connect(ctx.destination); o.start(t + i * 0.11); o.stop(t + i * 0.11 + 0.24);
          });
        }
      } catch (e) { /* audio unavailable */ }
    }
    if (s.notify_browser_desktop && 'Notification' in window && Notification.permission === 'granted') {
      try { new Notification(title, { body: body || '' }); } catch (e2) { /* blocked */ }
    }
  };


  /* ---------- Folder / file picker (server-side browse_dir) ---------- */
  window.pickPath = async function (o) {
    o = o || {}; var state = { cur: o.start || '', sel: null };
    var ok = await dialog({
      title: o.title || (o.files ? 'Choose a file or folder' : 'Choose a folder'), wide: true, confirm: o.files ? 'Use selection' : 'Select this folder',
      html: '<div class="cluster" style="flex-wrap:nowrap"><button type="button" class="btn sm" id="pkUp">' + I('folder-up', 14) + '<span>Up</span></button><button type="button" class="btn sm" id="pkNew">' + I('folder-plus', 14) + '<span>New folder</span></button><code class="inline-code grow" id="pkCur" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap"></code></div><div class="fp-list" id="pkList"></div>',
      onOpen: function (card) {
        var list = card.querySelector('#pkList'), cur = card.querySelector('#pkCur'), parent = '';
        async function load(p) {
          list.innerHTML = '<div class="loader"><span class="dots"><i></i><i></i><i></i></span></div>';
          var r = await act('browse_dir', { path: p, include_files: !!o.files });
          if (!r.ok) { toast(r.error || 'Cannot read that folder', 'error'); list.innerHTML = ''; return; }
          state.cur = r.current; state.sel = null; parent = r.parent || ''; cur.textContent = r.current; cur.title = r.current;
          var h = (r.dirs || []).map(function (d) { return '<div class="fp-item" data-dir="' + esc(d.path) + '">' + I('folder', 16) + '<span>' + esc(d.name) + '</span></div>'; }).join('');
          h += (r.files || []).map(function (f) { return '<div class="fp-item" data-file="' + esc(f.path) + '">' + I('file', 16) + '<span class="grow">' + esc(f.name) + '</span><span class="text-muted mono" style="font-size:12px">' + esc(f.size_h || '') + '</span></div>'; }).join('');
          list.innerHTML = h || '<div class="empty" style="padding:24px">No sub-folders here.</div>';
        }
        list.addEventListener('click', function (e) {
          var d = e.target.closest('[data-dir]'), f = e.target.closest('[data-file]');
          if (d) load(d.getAttribute('data-dir'));
          else if (f) { $$('.fp-item', list).forEach(function (x) { x.style.background = ''; }); f.style.background = 'var(--accent-soft)'; state.sel = f.getAttribute('data-file'); }
        });
        card.querySelector('#pkUp').addEventListener('click', function () { if (parent) load(parent); });
        card.querySelector('#pkNew').addEventListener('click', async function () {
          var n = await promptDialog({ title: 'New folder', label: 'Folder name', confirm: 'Create' }); if (!n) return;
          var r = await act('create_dir', { parent: state.cur, name: n }); if (r.ok) { toast('Folder created', 'success'); load(r.path); } else toast(r.error || 'Could not create folder', 'error');
        });
        load(state.cur);
      }
    });
    return ok ? (o.files ? (state.sel || state.cur) : state.cur) : null;
  };

  document.addEventListener('DOMContentLoaded', function () { upgradeAll(document); });
})();
"""
