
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
