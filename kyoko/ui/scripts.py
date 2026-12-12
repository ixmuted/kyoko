"""Shared client-side runtime scripts (theme, sidebar, dropdowns, toasts, regex, shortcuts)."""

THEME_INIT_SCRIPT = """
(function(){
  try {
    var pref = localStorage.getItem('kyoko-theme') || window.KYOKO_DEFAULT_THEME || 'system';
    var resolved = pref;
    if (pref === 'system' || !pref) {
      resolved = (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
    }
    var isDark = (resolved === 'dark');
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
    document.documentElement.classList.toggle('dark', isDark);
  } catch (e) {}
})();
"""


THEME_TOGGLE_SCRIPT = """
(function(){
  function applyTheme(pref) {
    var resolved = pref;
    if (pref === 'system' || !pref) {
      resolved = (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) ? 'dark' : 'light';
    }
    var isDark = (resolved === 'dark');
    document.documentElement.setAttribute('data-theme', isDark ? 'dark' : 'light');
    document.documentElement.classList.toggle('dark', isDark);
    document.querySelectorAll('[data-theme-btn]').forEach(function(b) {
      b.classList.toggle('active', b.getAttribute('data-theme-btn') === pref);
      b.setAttribute('aria-pressed', b.getAttribute('data-theme-btn') === pref ? 'true' : 'false');
    });
  }

  window.kyokoSetTheme = function(pref, persist) {
    var v = (pref === 'light' || pref === 'dark' || pref === 'system') ? pref : 'system';
    try { localStorage.setItem('kyoko-theme', v); } catch (e) {}
    applyTheme(v);
    if (persist && typeof window.kyokoPersistTheme === 'function') {
      window.kyokoPersistTheme(v);
    }
  };

  window.kyokoGetThemePref = function() {
    try { return localStorage.getItem('kyoko-theme') || window.KYOKO_DEFAULT_THEME || 'system'; }
    catch (e) { return 'system'; }
  };

  if (window.matchMedia) {
    var mq = window.matchMedia('(prefers-color-scheme: dark)');
    var onMq = function() {
      if (window.kyokoGetThemePref() === 'system') applyTheme('system');
    };
    if (mq.addEventListener) mq.addEventListener('change', onMq);
  }

  /* Sidebar toggle */
  window.toggleNav = function(force) {
    var open = typeof force === 'boolean' ? force : !document.documentElement.classList.contains('nav-open');
    document.documentElement.classList.toggle('nav-open', open);
    var btn = document.getElementById('topbarNavToggle');
    if (btn) btn.setAttribute('aria-expanded', open ? 'true' : 'false');
  };

  /* Custom Dropdowns */
  function closeDropdowns(exceptId) {
    document.querySelectorAll('.krix-custom-dropdown.open').forEach(function(w) {
      if (exceptId && w.id === exceptId + '_wrapper') return;
      w.classList.remove('open');
      var t = w.querySelector('.krix-dropdown-trigger');
      if (t) t.setAttribute('aria-expanded', 'false');
    });
  }

  window.toggleCustomDropdown = function(id) {
    var wrap = document.getElementById(id + '_wrapper');
    if (!wrap) return;
    var opening = !wrap.classList.contains('open');
    closeDropdowns(opening ? id : null);
    window.closeAllPopovers(null);
    wrap.classList.toggle('open', opening);
    var trig = document.getElementById(id + '_trigger');
    if (trig) trig.setAttribute('aria-expanded', opening ? 'true' : 'false');
  };

  window.selectCustomDropdownOption = function(id, val, label) {
    var sel = document.getElementById(id);
    var lbl = document.getElementById(id + '_label');
    var pop = document.getElementById(id + '_popover');
    if (lbl) lbl.textContent = label;
    if (pop) {
      pop.querySelectorAll('.krix-dropdown-option').forEach(function(opt) {
        var match = opt.getAttribute('data-value') === String(val);
        opt.classList.toggle('selected', match);
        opt.setAttribute('aria-selected', match ? 'true' : 'false');
      });
    }
    if (sel) {
      sel.value = val;
      sel.dispatchEvent(new Event('change', { bubbles: true }));
    }
    closeDropdowns(null);
  };

  window.syncCustomDropdown = function(id, val) {
    var sel = document.getElementById(id);
    var lbl = document.getElementById(id + '_label');
    var pop = document.getElementById(id + '_popover');
    if (!sel) return;
    if (val !== undefined && val !== null) sel.value = String(val);
    var cur = sel.value;
    var curLabel = cur;
    if (pop) {
      pop.querySelectorAll('.krix-dropdown-option').forEach(function(opt) {
        var match = opt.getAttribute('data-value') === cur;
        opt.classList.toggle('selected', match);
        opt.setAttribute('aria-selected', match ? 'true' : 'false');
        if (match) {
          var s = opt.querySelector('.krix-dropdown-option-label');
          if (s) curLabel = s.textContent;
        }
      });
    }
    if (lbl) lbl.textContent = curLabel;
  };

  window.rebuildCustomDropdown = function(id, options, selectedVal) {
    var sel = document.getElementById(id);
    var pop = document.getElementById(id + '_popover');
    if (!sel || !pop) return;
    sel.innerHTML = '';
    pop.innerHTML = '';
    var chosen = selectedVal !== undefined ? String(selectedVal) : (options[0] ? String(options[0].value) : '');
    options.forEach(function(o) {
      var v = String(o.value);
      var l = String(o.label);
      var optEl = document.createElement('option');
      optEl.value = v; optEl.textContent = l;
      if (v === chosen) optEl.selected = true;
      sel.appendChild(optEl);

      var div = document.createElement('div');
      div.className = 'krix-dropdown-option' + (v === chosen ? ' selected' : '');
      div.setAttribute('role', 'option');
      div.setAttribute('aria-selected', v === chosen ? 'true' : 'false');
      div.setAttribute('data-value', v);
      div.onclick = function() { window.selectCustomDropdownOption(id, v, l); };
      div.innerHTML = '<span class="krix-dropdown-option-label"></span><svg class="ico-sm krix-dropdown-check" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>';
      div.querySelector('.krix-dropdown-option-label').textContent = l;
      pop.appendChild(div);
    });
    window.syncCustomDropdown(id, chosen);
  };

  /* Kebab menus */
  window.closeAllPopovers = function(exceptId) {
    document.querySelectorAll('.krix-dropdown-menu.active').forEach(function(m) {
      if (exceptId && m.id === exceptId) return;
      m.classList.remove('active');
    });
  };

  window.toggleKebabMenu = function(ev, menuId) {
    if (ev) ev.stopPropagation();
    var m = document.getElementById(menuId);
    if (!m) return;
    var opening = !m.classList.contains('active');
    closeDropdowns(null);
    window.closeAllPopovers(opening ? menuId : null);
    m.classList.toggle('active', opening);
  };

  document.addEventListener('click', function(e) {
    if (!e.target.closest('.krix-custom-dropdown')) closeDropdowns(null);
    if (!e.target.closest('.krix-dropdown')) window.closeAllPopovers(null);
  });

  /* Toast system */
  window.showToast = function(msg, isErr) {
    var box = document.getElementById('krixToastContainer');
    if (!box) {
      box = document.createElement('div');
      box.id = 'krixToastContainer';
      document.body.appendChild(box);
    }
    var el = document.createElement('div');
    el.className = 'krix-toast ' + (isErr ? 'error' : 'success');
    var ico = isErr
      ? '<svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
      : '<svg class="ico-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M20 6 9 17l-5-5"/></svg>';
    el.innerHTML = '<span class="krix-toast-icon">' + ico + '</span><span class="krix-toast-text"></span><button type="button" class="krix-toast-close" aria-label="Dismiss">&times;</button>';
    el.querySelector('.krix-toast-text').textContent = String(msg || '');
    var close = function() {
      el.classList.add('leaving');
      setTimeout(function() { if (el.parentNode) el.parentNode.removeChild(el); }, 160);
    };
    el.querySelector('.krix-toast-close').onclick = close;
    box.appendChild(el);
    setTimeout(close, isErr ? 4500 : 2800);
  };
  window.toast = window.showToast;

  /* WAAPI smooth details accordions (Krix pattern) */
  window.kyokoInitSmoothDetails = function() {
    document.querySelectorAll('details.hm-faq-item').forEach(function(det) {
      if (det.dataset.waapi) return;
      det.dataset.waapi = '1';
      var sum = det.querySelector('summary');
      var body = det.querySelector('.hlp-details-body');
      if (!sum || !body) return;
      sum.addEventListener('click', function(e) {
        if (!body.animate) return;
        e.preventDefault();
        if (det.open) {
          var anim = body.animate(
            [{ height: body.offsetHeight + 'px', opacity: 1 }, { height: '0px', opacity: 0 }],
            { duration: 180, easing: 'ease-out' }
          );
          anim.onfinish = function() { det.open = false; };
        } else {
          det.open = true;
          var h = body.scrollHeight;
          body.animate(
            [{ height: '0px', opacity: 0 }, { height: h + 'px', opacity: 1 }],
            { duration: 200, easing: 'ease-out' }
          );
        }
      });
    });
  };

  /* Sticky TOC scrollspy for Legal pages */
  window.kyokoInitTocSpy = function() {
    var toc = document.querySelector('.docs-toc');
    if (!toc || !window.IntersectionObserver) return;
    var links = Array.from(toc.querySelectorAll('a[href^="#"]'));
    var secs = links.map(function(a) { return document.getElementById(a.getAttribute('href').slice(1)); }).filter(Boolean);
    if (!secs.length) return;
    var io = new IntersectionObserver(function(entries) {
      entries.forEach(function(en) {
        if (en.isIntersecting) {
          links.forEach(function(a) { a.classList.toggle('active', a.getAttribute('href') === '#' + en.target.id); });
        }
      });
    }, { rootMargin: '-80px 0px -65% 0px' });
    secs.forEach(function(s) { io.observe(s); });
  };

  /* Global Keyboard Shortcuts */
  window.KYOKO_DEFAULT_SHORTCUTS = {
    focus_search: '/',
    open_torrent_search: 'ctrl+shift+f',
    add_torrent: 'n',
    toggle_alt_speed: 'a',
    toggle_theme: 't',
    go_home: 'alt+1',
    go_hub: 'alt+2',
    go_upload: 'alt+3',
    go_history: 'alt+4',
    go_settings: 'alt+5',
    go_help: 'alt+6',
    close_modal: 'escape'
  };
  window.kyokoShortcuts = Object.assign({}, window.KYOKO_DEFAULT_SHORTCUTS);
  try {
    var savedSc = JSON.parse(localStorage.getItem('kyoko-shortcuts') || '{}');
    if (savedSc && typeof savedSc === 'object') Object.assign(window.kyokoShortcuts, savedSc);
  } catch (e) {}

  function _eventCombo(e) {
    var parts = [];
    if (e.ctrlKey || e.metaKey) parts.push('ctrl');
    if (e.altKey) parts.push('alt');
    if (e.shiftKey && e.key && e.key.length > 1) parts.push('shift');
    parts.push(String(e.key || '').toLowerCase());
    return parts.join('+');
  }

  document.addEventListener('keydown', function(e) {
    if (window._kyokoRecordingShortcut) return;
    var tag = (e.target && e.target.tagName || '').toLowerCase();
    var inInput = (tag === 'input' || tag === 'textarea' || tag === 'select' || (e.target && e.target.isContentEditable));
    var combo = _eventCombo(e);
    var sc = window.kyokoShortcuts || window.KYOKO_DEFAULT_SHORTCUTS;

    if (e.key === 'Escape' || combo === (sc.close_modal || 'escape')) {
      closeDropdowns(null);
      window.closeAllPopovers(null);
      window.toggleNav(false);
      document.querySelectorAll('.modal-backdrop.open').forEach(function(m) { m.classList.remove('open'); });
      document.querySelectorAll('.drawer.open, .drawer-backdrop.open').forEach(function(d) { d.classList.remove('open'); });
      return;
    }
    if (inInput) return;

    if (combo === (sc.focus_search || '/')) {
      var sf = document.querySelector('#q-filter, #up-search, #h-search, #set-search, #help-search');
      if (sf) { e.preventDefault(); sf.focus(); }
    } else if (combo === (sc.open_torrent_search || 'ctrl+shift+f')) {
      e.preventDefault();
      if (typeof window.openSearchDrawer === 'function') window.openSearchDrawer();
      else window.location.href = '/hub?search=1';
    } else if (combo === (sc.add_torrent || 'n')) {
      var mi = document.getElementById('magnet-in');
      if (mi) { e.preventDefault(); mi.focus(); }
    } else if (combo === (sc.toggle_alt_speed || 'a')) {
      if (typeof window.toggleAltSpeed === 'function') { e.preventDefault(); window.toggleAltSpeed(); }
    } else if (combo === (sc.toggle_theme || 't')) {
      e.preventDefault();
      var cur = document.documentElement.getAttribute('data-theme') === 'light' ? 'dark' : 'light';
      window.kyokoSetTheme(cur);
    } else if (combo === (sc.go_home || 'alt+1')) {
      e.preventDefault(); window.location.href = '/';
    } else if (combo === (sc.go_hub || 'alt+2')) {
      e.preventDefault(); window.location.href = '/hub';
    } else if (combo === (sc.go_upload || 'alt+3')) {
      e.preventDefault(); window.location.href = '/upload';
    } else if (combo === (sc.go_history || 'alt+4')) {
      e.preventDefault(); window.location.href = '/history';
    } else if (combo === (sc.go_settings || 'alt+5')) {
      e.preventDefault(); window.location.href = '/settings';
    } else if (combo === (sc.go_help || 'alt+6')) {
      e.preventDefault(); window.location.href = '/help';
    }
  });

  /* Always-on regex with safe literal fallback (never throws on *, [, (, etc.) */
  window.kyokoMakeRegex = function(q) {
    var raw = String(q || '').trim();
    if (!raw) return null;
    try { return new RegExp(raw, 'i'); }
    catch (e) {
      var esc = raw.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
      return new RegExp(esc, 'i');
    }
  };
  window.kyokoMatch = function(text, q) {
    var rx = window.kyokoMakeRegex(q);
    if (!rx) return true;
    return rx.test(String(text || ''));
  };

  /* Formatting & Display Helpers */
  window.kyokoFmtTime = function(ts) {
    if (!ts) return '--';
    var d = new Date(Number(ts) * 1000);
    if (isNaN(d.getTime())) return '--';
    var fmt = window.KYOKO_TIME_FORMAT || '12h';
    try {
      return d.toLocaleString([], {
        year: 'numeric', month: 'short', day: 'numeric',
        hour: '2-digit', minute: '2-digit', hour12: fmt !== '24h'
      });
    } catch (e) { return d.toLocaleString(); }
  };

  window.kyokoCopyPath = async function(pathStr) {
    if (!pathStr) return;
    try {
      await navigator.clipboard.writeText(pathStr);
      window.showToast('Copied to clipboard');
    } catch (e) {
      var ta = document.createElement('textarea');
      ta.value = pathStr;
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy'); window.showToast('Copied to clipboard'); }
      catch (_) { window.showToast('Copy failed', true); }
      document.body.removeChild(ta);
    }
  };

  window.kyokoApplyDisplayPrefs = function(s) {
    var density = (s && s.card_detail_level) || localStorage.getItem('kyoko-density') || 'balanced';
    var showPath = (s && typeof s.show_saved_path_on_cards === 'boolean')
      ? s.show_saved_path_on_cards
      : (localStorage.getItem('kyoko-show-path') === '1');
    var saveBtnMode = (s && s.show_save_to_device_btn) || localStorage.getItem('kyoko-save-btn-mode') || 'auto';
    window.KYOKO_CARD_DENSITY = density;
    window.KYOKO_SHOW_PATH = showPath;
    window.KYOKO_SAVE_BTN_MODE = saveBtnMode;
    if (document.body) {
      document.body.dataset.density = density;
      document.body.dataset.showPath = (density === 'detailed' || showPath) ? '1' : '0';
    }
  };

  window.kyokoShouldShowSaveBtn = function() {
    var mode = window.KYOKO_SAVE_BTN_MODE || 'auto';
    if (mode === 'always') return true;
    var host = (window.location.hostname || '').toLowerCase();
    var isLocal = (host === '127.0.0.1' || host === 'localhost' || host === '::1');
    if (mode === 'remote_only') return !isLocal;
    return true;
  };

  window.kyokoSaveBtnLabel = function() {
    var host = (window.location.hostname || '').toLowerCase();
    var isLocal = (host === '127.0.0.1' || host === 'localhost' || host === '::1');
    return isLocal ? 'Save Copy' : 'Save to Device';
  };

  window.dismissCookieBanner = function() {
    var el = document.getElementById('cookie-banner');
    if (el) el.classList.remove('show');
    try { localStorage.setItem('kyoko-cookie-ack', '1'); } catch (e) {}
  };

  document.addEventListener('DOMContentLoaded', function() {
    applyTheme(window.kyokoGetThemePref());
    window.kyokoApplyDisplayPrefs();
    window.kyokoInitSmoothDetails();
    window.kyokoInitTocSpy();
    try {
      if (!localStorage.getItem('kyoko-cookie-ack')) {
        var b = document.getElementById('cookie-banner');
        if (b) setTimeout(function() { b.classList.add('show'); }, 350);
      }
    } catch (e) {}
  });
})();
"""

