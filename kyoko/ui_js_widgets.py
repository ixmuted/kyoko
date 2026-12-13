# kyoko/ui_js_widgets.py — Floating kebab menus, custom selects, dialogs, theme, sound, cookies, shortcuts, and folder picker.

CORE_JS_PART2 = r"""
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

  /* ---------- Compact Dialogs (confirm / prompt / black-header modal) ---------- */
  window.dialog = function (o) {
    o = o || {};
    return new Promise(function (resolve) {
      var back = document.createElement('div'); back.className = 'modal-backdrop open'; back.setAttribute('role', 'dialog'); back.setAttribute('aria-modal', 'true');
      var cls = 'modal-card' + (o.wide ? ' lg' : '') + (o.flushHead ? ' flush-head' : '');
      if (o.flushHead) {
        back.innerHTML =
          '<div class="' + cls + '">' +
            '<div class="modal-head-bar"><h3 class="modal-title" style="margin:0"></h3><button type="button" class="icon-btn sm" data-dlg-close aria-label="Close">' + I('x', 16) + '</button></div>' +
            '<div class="modal-inner"><p class="modal-text"></p><div class="modal-body"></div><div class="modal-actions"></div></div>' +
          '</div>';
      } else {
        back.innerHTML = '<div class="' + cls + '"><h3 class="modal-title"></h3><p class="modal-text"></p><div class="modal-body"></div><div class="modal-actions"></div></div>';
      }
      var card = back.firstChild;
      card.querySelector('.modal-title').textContent = o.title || 'Confirm';
      var tx = card.querySelector('.modal-text'); if (o.text) tx.textContent = o.text; else tx.remove();
      var body = card.querySelector('.modal-body'); if (o.html) body.innerHTML = o.html; else body.remove();
      var acts = card.querySelector('.modal-actions');
      var cancel = document.createElement('button'); cancel.type = 'button'; cancel.className = 'btn sm'; cancel.textContent = o.cancel || 'Cancel';
      var ok = document.createElement('button'); ok.type = 'button'; ok.className = 'btn sm ' + (o.danger ? 'danger solid' : 'primary'); ok.textContent = o.confirm || 'Confirm';
      if (o.hideCancel) cancel.style.display = 'none';
      acts.appendChild(cancel);
      if (o.extraBtn) {
        var eb = document.createElement('button'); eb.type = 'button';
        eb.className = 'btn sm ' + (o.extraBtn.cls || '');
        eb.textContent = o.extraBtn.label || 'Discard';
        eb.addEventListener('click', function () { finish(o.extraBtn.value != null ? o.extraBtn.value : 'extra'); });
        acts.appendChild(eb);
      }
      acts.appendChild(ok);
      var done = false; window.__dlgStack = window.__dlgStack || []; window.__dlgStack.push(back);
      function finish(v) { if (done) return; done = true; document.removeEventListener('keydown', onKey, true); var ix = window.__dlgStack.indexOf(back); if (ix >= 0) window.__dlgStack.splice(ix, 1); back.remove(); resolve(v); }
      function onKey(e) { if (window.__dlgStack[window.__dlgStack.length - 1] !== back) return; if (e.key === 'Escape') { e.stopPropagation(); finish(false); } else if (e.key === 'Enter' && e.target.tagName !== 'TEXTAREA' && !e.target.closest('.kdd-pop')) { e.preventDefault(); finish(true); } }
      cancel.addEventListener('click', function () { finish(false); });
      ok.addEventListener('click', function () { finish(true); });
      var xbtn = card.querySelector('[data-dlg-close]');
      if (xbtn) xbtn.addEventListener('click', function () { finish(false); });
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
  document.addEventListener('DOMContentLoaded', function () {
    var nb = $('#navToggle');
    if (nb) nb.addEventListener('click', function (e) { e.stopPropagation(); toggleNav(); });
    var ns = $('#navScrim');
    if (ns) ns.addEventListener('click', function () { toggleNav(false); });
  });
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

  /* ---------- Theme (dark / light / system) ---------- */
  window.applyTheme = function (mode) {
    var dark = mode === 'dark' || (mode !== 'light' && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    document.documentElement.classList.toggle('dark', !!dark);
    var mc = document.querySelector('meta[name="theme-color"]');
    if (mc) mc.setAttribute('content', dark ? '#262624' : '#faf9f5');
    K.theme = mode;
  };
  if (window.matchMedia) {
    var mq = matchMedia('(prefers-color-scheme: dark)');
    var onMq = function () { if (K.theme === 'system') applyTheme('system'); };
    if (mq.addEventListener) mq.addEventListener('change', onMq); else if (mq.addListener) mq.addListener(onMq);
  }

  /* ---------- Notification sound & desktop notifications ---------- */
  window.playNotifySound = function (overrideB64) {
    var s = K.settings || {};
    var b64 = overrideB64 !== undefined ? overrideB64 : (s.notify_custom_sound_b64 || '');
    if (b64) {
      try {
        var audio = new Audio(b64);
        audio.volume = 0.85;
        var p = audio.play();
        if (p && p.catch) p.catch(function () {});
        return;
      } catch (e) { /* fallback to chime */ }
    }
    try {
      var C = window.AudioContext || window.webkitAudioContext; if (C) {
        var ctx = new C(), t = ctx.currentTime;
        [587.33, 880].forEach(function (f, i) {
          var o = ctx.createOscillator(), g = ctx.createGain();
          o.type = 'sine'; o.frequency.setValueAtTime(f, t + i * 0.11);
          g.gain.setValueAtTime(0.001, t + i * 0.11);
          g.gain.exponentialRampToValueAtTime(0.08, t + i * 0.11 + 0.02);
          g.gain.exponentialRampToValueAtTime(0.001, t + i * 0.11 + 0.22);
          o.connect(g); g.connect(ctx.destination);
          o.start(t + i * 0.11); o.stop(t + i * 0.11 + 0.24);
        });
      }
    } catch (e2) { /* audio unavailable */ }
  };

  window.notifyEvent = function (title, body, kind) {
    var s = K.settings || {};
    var on = kind === 'error' ? s.notify_on_error !== false : s.notify_on_complete !== false;
    if (!on) return;
    if (s.notify_toasts !== false) toast(title + (body ? ' — ' + body : ''), kind === 'error' ? 'error' : 'success');
    if (s.notify_sound === true) playNotifySound();
    if (s.notify_browser_desktop && 'Notification' in window && Notification.permission === 'granted') {
      try { new Notification(title, { body: body || '' }); } catch (e2) { /* blocked */ }
    }
  };

  /* ---------- Cookie Banner & Preferences ---------- */
  var COOKIE_KEY = 'kyoko_cookie_consent_v1';
  function getCookiePrefs() {
    try { var raw = localStorage.getItem(COOKIE_KEY); return raw ? JSON.parse(raw) : null; } catch (e) { return null; }
  }
  function saveCookiePrefs(prefs) {
    try { localStorage.setItem(COOKIE_KEY, JSON.stringify(Object.assign({ essential: true, preferences: true, savedAt: Date.now() }, prefs || {}))); } catch (e) {}
    var bar = $('#cookieBanner'); if (bar) bar.remove();
  }
  window.openCookiePrefs = async function () {
    var cur = getCookiePrefs() || { essential: true, preferences: true };
    var prefChecked = cur.preferences !== false;
    var ok = await dialog({
      title: 'Cookie preferences',
      flushHead: true,
      confirm: 'Save preferences',
      html:
        '<div class="stack" style="gap:10px">' +
          '<div class="row" style="padding:10px 0"><div class="row-label"><strong>Essential local storage</strong><small>Required for your local session token, security guards, and navigation.</small></div><label class="switch"><input type="checkbox" checked disabled><i></i></label></div>' +
          '<div class="row" style="padding:10px 0"><div class="row-label"><strong>UI preferences</strong><small>Remembers pinned history items, sort order, and local view preferences.</small></div><label class="switch"><input type="checkbox" id="ckPrefToggle"' + (prefChecked ? ' checked' : '') + '><i></i></label></div>' +
        '</div>',
      onOpen: function (card) {
        var inp = card.querySelector('#ckPrefToggle');
        inp.addEventListener('change', function () { prefChecked = inp.checked; });
      }
    });
    if (ok) {
      saveCookiePrefs({ essential: true, preferences: prefChecked });
      toast('Cookie preferences saved', 'success');
    }
  };
  function maybeShowCookieBanner() {
    if (!K.standalone || getCookiePrefs()) return;
    var bar = document.createElement('div');
    bar.id = 'cookieBanner';
    bar.className = 'cookie-bar';
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Cookie notice');
    bar.innerHTML =
      '<div class="cookie-bar-main">' +
        I('cookie', 18) +
        '<span>Kyoko uses local storage strictly for your session, theme, and pinned items. Zero third-party tracking.</span>' +
      '</div>' +
      '<div class="cookie-bar-acts">' +
        '<button type="button" class="btn sm ghost" id="ckCustomize">Preferences</button>' +
        '<button type="button" class="btn sm" id="ckEssential">Essential only</button>' +
        '<button type="button" class="btn sm primary" id="ckAccept">Accept</button>' +
      '</div>';
    document.body.appendChild(bar);
    bar.querySelector('#ckAccept').addEventListener('click', function () { saveCookiePrefs({ essential: true, preferences: true }); });
    bar.querySelector('#ckEssential').addEventListener('click', function () { saveCookiePrefs({ essential: true, preferences: false }); });
    bar.querySelector('#ckCustomize').addEventListener('click', function () { openCookiePrefs(); });
  }

  /* ---------- Global Keyboard Shortcuts ---------- */
  var DEFAULT_SHORTCUTS = {
    go_home: 'g h', go_hub: 'g d', go_upload: 'g u', go_history: 'g y', go_settings: 'g s',
    focus_search: '/', open_search: 'ctrl+k', add_magnet: 'a', import_torrent: 't', close_modal: 'escape'
  };
  K.shortcuts = Object.assign({}, DEFAULT_SHORTCUTS);
  var chordKey = '', chordTimer = null;

  function loadShortcuts() {
    if (!K.standalone) return;
    act('get_shortcuts').then(function (r) {
      if (r && r.ok && r.shortcuts) {
        K.shortcuts = Object.assign({}, DEFAULT_SHORTCUTS, r.shortcuts);
      }
    }).catch(function () {});
  }
  function isEditable(el) {
    if (!el) return false;
    var tag = el.tagName;
    return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.isContentEditable;
  }
  function normKeyEvent(e) {
    var parts = [];
    if (e.ctrlKey || e.metaKey) parts.push('ctrl');
    if (e.altKey) parts.push('alt');
    if (e.shiftKey && e.key && e.key.length > 1) parts.push('shift');
    var k = (e.key || '').toLowerCase();
    if (k === ' ') k = 'space';
    if (['control', 'meta', 'alt', 'shift'].indexOf(k) >= 0) return '';
    parts.push(k);
    return parts.join('+');
  }
  function triggerShortcut(action, e) {
    if (action === 'go_home') { e.preventDefault(); location.href = '/'; return true; }
    if (action === 'go_hub' || action === 'go_dashboard') { e.preventDefault(); location.href = '/dashboard'; return true; }
    if (action === 'go_upload') { e.preventDefault(); location.href = '/upload'; return true; }
    if (action === 'go_history') { e.preventDefault(); location.href = '/history'; return true; }
    if (action === 'go_settings') { e.preventDefault(); location.href = '/settings'; return true; }
    if (action === 'open_search') {
      e.preventDefault();
      var ev = new CustomEvent('kyoko:shortcut', { detail: { action: action }, cancelable: true });
      if (document.dispatchEvent(ev)) location.href = '/dashboard?search=1';
      return true;
    }
    if (action === 'focus_search') {
      var s = document.querySelector('.search input');
      if (s) { e.preventDefault(); s.focus(); s.select(); return true; }
      return false;
    }
    var ev2 = new CustomEvent('kyoko:shortcut', { detail: { action: action }, cancelable: true });
    document.dispatchEvent(ev2);
    return true;
  }
  document.addEventListener('keydown', function (e) {
    if (window.__recordingShortcut) return;
    if (window.__dlgStack && window.__dlgStack.length) return;
    var combo = normKeyEvent(e);
    if (!combo) return;
    var editing = isEditable(e.target);
    var map = K.shortcuts || DEFAULT_SHORTCUTS;
    // Allow ctrl+k / meta+k even when inside inputs
    if (editing && combo !== 'ctrl+k') return;
    var seq = chordKey ? (chordKey + ' ' + combo) : combo;
    var matched = null, isPrefix = false;
    Object.keys(map).forEach(function (actName) {
      var binding = String(map[actName] || '').trim().toLowerCase();
      if (!binding || actName === 'close_modal') return;
      if (binding === seq) matched = actName;
      else if (binding === combo && !chordKey) matched = actName;
      else if (binding.indexOf(combo + ' ') === 0) isPrefix = true;
    });
    if (matched) {
      chordKey = ''; clearTimeout(chordTimer);
      triggerShortcut(matched, e);
    } else if (isPrefix && !chordKey) {
      chordKey = combo;
      clearTimeout(chordTimer);
      chordTimer = setTimeout(function () { chordKey = ''; }, 750);
    } else {
      chordKey = ''; clearTimeout(chordTimer);
    }
  });

  /* ---------- Folder / file picker (Claude black header + custom SVGs) ---------- */
  window.pickPath = async function (o) {
    o = o || {};
    var state = { cur: o.start || '', sel: null };
    var ok = await dialog({
      title: o.title || (o.files ? 'Select file or folder' : 'Select download folder'),
      wide: true,
      flushHead: true,
      confirm: o.files ? 'Use selection' : 'Select this folder',
      html:
        '<div class="cluster" style="flex-wrap:nowrap;margin-bottom:10px">' +
          '<button type="button" class="icon-btn sm" id="pkUp" aria-label="Up one folder" title="Up one folder">' + I('arrow-up-custom', 16) + '</button>' +
          '<button type="button" class="btn sm" id="pkNew">' + I('folder-plus', 14) + '<span>New folder</span></button>' +
          '<div class="fp-path-pill" id="pkCur" title=""></div>' +
        '</div>' +
        '<div class="fp-list" id="pkList"></div>',
      onOpen: function (card) {
        var list = card.querySelector('#pkList'), cur = card.querySelector('#pkCur'), parent = '';
        async function load(p) {
          list.innerHTML = '<div style="padding:14px"><div class="sr-skel-bar" style="width:55%;margin-bottom:8px"></div><div class="sr-skel-bar" style="width:40%"></div></div>';
          var r = await act('browse_dir', { path: p || '', include_files: !!o.files });
          if (!r.ok) { toast(r.error || 'Cannot read that folder', 'error'); list.innerHTML = '<div class="empty" style="padding:20px">Unable to open folder.</div>'; return; }
          state.cur = r.current || ''; state.sel = null; parent = r.parent || '';
          cur.textContent = state.cur; cur.title = state.cur;
          var h = (r.dirs || []).map(function (d) {
            return '<div class="fp-item" data-dir="' + esc(d.path) + '">' + I('folder-page', 16) + '<span class="grow">' + esc(d.name) + '</span>' + I('chevron-right', 14) + '</div>';
          }).join('');
          h += (r.files || []).map(function (f) {
            return '<div class="fp-item" data-file="' + esc(f.path) + '">' + I('file', 16) + '<span class="grow">' + esc(f.name) + '</span><span class="text-muted mono" style="font-size:12px">' + esc(f.size_h || '') + '</span></div>';
          }).join('');
          list.innerHTML = h || '<div class="empty" style="padding:24px">No sub-folders here.</div>';
        }
        list.addEventListener('click', function (e) {
          var d = e.target.closest('[data-dir]'), f = e.target.closest('[data-file]');
          if (d) load(d.getAttribute('data-dir'));
          else if (f) {
            $$('.fp-item', list).forEach(function (x) { x.classList.remove('picked'); });
            f.classList.add('picked');
            state.sel = f.getAttribute('data-file');
          }
        });
        card.querySelector('#pkUp').addEventListener('click', function () { if (parent) load(parent); });
        card.querySelector('#pkNew').addEventListener('click', async function () {
          var n = await promptDialog({ title: 'New folder', label: 'Folder name', confirm: 'Create' });
          if (!n) return;
          var r = await act('create_dir', { parent: state.cur, name: n });
          if (r.ok) { toast('Folder created', 'success'); load(r.path); }
          else toast(r.error || 'Could not create folder', 'error');
        });
        load(state.cur);
      }
    });
    return ok ? (o.files ? (state.sel || state.cur) : state.cur) : null;
  };

  document.addEventListener('DOMContentLoaded', function () {
    upgradeAll(document);
    maybeShowCookieBanner();
    loadShortcuts();
  });
"""
