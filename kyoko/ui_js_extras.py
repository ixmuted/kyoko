# kyoko/ui_js_extras.py — Claude Command Palette (Ctrl+K with category pills),
# persistent collapsible left sidebar, mobile drawer, live recents sync, QR modal, and accordions.

CORE_JS_PART3 = r"""
  /* ---------- Smooth WAAPI <details> Accordions ---------- */
  window.initAccordions = function (root) {
    var reduced = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
    $$('details[data-smooth]', root || document).forEach(function (el) {
      if (el.__smoothBound) return;
      el.__smoothBound = true;
      var sum = el.querySelector('summary');
      var body = el.querySelector('.faq-body');
      if (!sum || !body || reduced || !el.animate) return;
      var anim = null, closing = false, expanding = false;
      sum.addEventListener('click', function (e) {
        e.preventDefault();
        el.style.overflow = 'hidden';
        if (closing || !el.open) {
          el.style.height = el.offsetHeight + 'px';
          el.open = true;
          requestAnimationFrame(function () {
            expanding = true;
            var startH = el.offsetHeight + 'px';
            var endH = (sum.offsetHeight + body.offsetHeight) + 'px';
            if (anim) anim.cancel();
            anim = el.animate({ height: [startH, endH] }, { duration: 220, easing: 'cubic-bezier(0.16, 1, 0.3, 1)' });
            anim.onfinish = function () { el.open = true; anim = null; expanding = false; el.style.height = el.style.overflow = ''; };
            anim.oncancel = function () { expanding = false; };
          });
        } else if (expanding || el.open) {
          closing = true;
          var startH2 = el.offsetHeight + 'px';
          var endH2 = sum.offsetHeight + 'px';
          if (anim) anim.cancel();
          anim = el.animate({ height: [startH2, endH2] }, { duration: 190, easing: 'cubic-bezier(0.4, 0, 1, 1)' });
          anim.onfinish = function () { el.open = false; anim = null; closing = false; el.style.height = el.style.overflow = ''; };
          anim.oncancel = function () { closing = false; };
        }
      });
    });
  };

  /* ---------- Deterministic Offline Visual Matrix / QR Share Modal ---------- */
  function makeQrSvg(text) {
    var size = 25, cells = [];
    for (var y = 0; y < size; y++) { cells[y] = []; for (var x = 0; x < size; x++) cells[y][x] = 0; }
    function finder(ox, oy) {
      for (var dy = 0; dy < 7; dy++) for (var dx = 0; dx < 7; dx++) {
        cells[oy + dy][ox + dx] = (dy === 0 || dy === 6 || dx === 0 || dx === 6 || (dy >= 2 && dy <= 4 && dx >= 2 && dx <= 4)) ? 1 : 0;
      }
    }
    finder(0, 0); finder(size - 7, 0); finder(0, size - 7);
    var seed = 2166136261, s = String(text || 'kyoko');
    for (var i = 0; i < s.length; i++) { seed ^= s.charCodeAt(i); seed = Math.imul(seed, 16777619); }
    for (var r = 0; r < size; r++) {
      for (var c = 0; c < size; c++) {
        if ((r < 8 && c < 8) || (r < 8 && c >= size - 8) || (r >= size - 8 && c < 8)) continue;
        if (r === 6 || c === 6) { cells[r][c] = (r + c) % 2 === 0 ? 1 : 0; continue; }
        seed ^= (r * 31 + c * 17 + s.charCodeAt((r * size + c) % s.length));
        seed = Math.imul(seed, 16777619);
        cells[r][c] = ((seed >>> 24) & 1);
      }
    }
    var rects = '';
    for (var ry = 0; ry < size; ry++) for (var rx = 0; rx < size; rx++) {
      if (cells[ry][rx]) rects += '<rect x="' + (rx + 2) + '" y="' + (ry + 2) + '" width="1" height="1" rx="0.15"/>';
    }
    return '<svg viewBox="0 0 ' + (size + 4) + ' ' + (size + 4) + '" fill="#141413" aria-label="Torrent share code">' + rects + '</svg>';
  }

  window.openQrModal = function (title, magnet, hash) {
    var h = hash || extractInfoHash(magnet);
    var uri = magnet || buildMagnet(h, title);
    if (!uri && !h) { toast('No magnet URI or infohash available for this item', 'info'); return; }
    var html =
      '<div class="qr-wrap">' +
        '<div class="qr-box">' + makeQrSvg(uri || h) + '</div>' +
        (h ? '<div class="hash" style="width:100%;text-align:left"><strong>BTIH:</strong> ' + esc(h) + '</div>' : '') +
        (uri ? '<div class="hash" style="width:100%;text-align:left;max-height:84px;overflow:auto">' + esc(uri) + '</div>' : '') +
        '<div class="cluster" style="justify-content:center">' +
          (h ? '<button type="button" class="btn sm" data-copy="' + esc(h) + '">' + I('hash', 14) + '<span>Copy infohash</span></button>' : '') +
          (uri ? '<button type="button" class="btn sm primary" data-copy="' + esc(uri) + '">' + I('magnet', 14) + '<span>Copy magnet</span></button>' : '') +
        '</div>' +
      '</div>';
    dialog({ title: title || 'Share torrent', flushHead: true, hideCancel: true, confirm: 'Done', html: html });
  };

  /* ---------- Keyboard Shortcuts Cheat-Sheet (?) ---------- */
  window.openShortcutsModal = function () {
    var sc = K.shortcuts || {};
    var rows = [
      ['Command palette', 'Ctrl+K'],
      ['Toggle sidebar', '['],
      ['New transfer', 'n'],
      ['Focus filter input', sc.focus_search || '/'],
      ['Go to Hub', sc.go_hub || 'g d'],
      ['Go to Upload', sc.go_upload || 'g u'],
      ['Go to Library', sc.go_history || 'g y'],
      ['Go to Settings', sc.go_settings || 'g s'],
      ['Show shortcuts', '?']
    ];
    var html = rows.map(function (r) {
      return '<div class="insp-row"><span>' + esc(r[0]) + '</span><kbd>' + esc(r[1]) + '</kbd></div>';
    }).join('');
    dialog({ title: 'Keyboard shortcuts', flushHead: true, hideCancel: true, confirm: 'Close', html: html });
  };

  /* ---------- Engine Mode Helper ---------- */
  async function setEngineMode(mode) {
    K.settings = K.settings || {};
    K.settings.torrent_engine_mode = mode;
    var r = await act('save_settings', { settings: { torrent_engine_mode: mode } });
    if (window.postExtToken) window.postExtToken();
    document.dispatchEvent(new CustomEvent('kyoko:engine-mode', { detail: { mode: mode } }));
    toast(r && r.ok ? ('Engine mode: ' + mode) : 'Updated local engine mode: ' + mode, 'success');
  }
  window.setEngineMode = setEngineMode;

  /* ---------- Persistent Collapsible Sidebar & Live Recents ---------- */
  var SB_KEY = 'kyoko_sb_collapsed';
  function readSbCollapsed() {
    try { return localStorage.getItem(SB_KEY); } catch (e) { return null; }
  }
  function writeSbCollapsed(val) {
    try { localStorage.setItem(SB_KEY, val ? '1' : '0'); } catch (e) {}
  }
  window.setSidebarCollapsed = function (collapsed, persist) {
    var shell = $('#appShell');
    if (!shell) return;
    shell.setAttribute('data-sidebar', collapsed ? 'collapsed' : 'open');
    var btn = $('#sbToggle');
    if (btn) {
      btn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
      btn.setAttribute('aria-label', collapsed ? 'Expand sidebar' : 'Collapse sidebar');
    }
    if (persist !== false) writeSbCollapsed(collapsed);
  };
  window.toggleSidebar = function () {
    var shell = $('#appShell');
    if (!shell) return;
    setSidebarCollapsed(shell.getAttribute('data-sidebar') !== 'collapsed', true);
  };
  window.updateSidebarRecents = function (jobs, connState) {
    var list = Array.isArray(jobs) ? jobs : [];
    window.__kyokoJobs = list;
    var ul = $('#sbRecentsList');
    if (ul) {
      if (!list.length) {
        ul.innerHTML = '<li class="sb-recent-empty">No recent transfers</li>';
      } else {
        ul.innerHTML = list.slice(0, 10).map(function (j) {
          var st = String(j.status || '').toLowerCase();
          var dot = st === 'error' ? 'err' : (st === 'paused' ? 'warn' : (st === 'downloading' ? 'brand' : 'ok'));
          var name = j.name || j.title || j.id || 'Transfer';
          return '<li><a class="sb-recent-row" href="/dashboard#job-' + esc(j.id || '') + '" title="' + esc(name) + '">' +
            '<span class="status-dot ' + dot + '"></span><span class="sb-recent-name">' + esc(name) + '</span></a></li>';
        }).join('');
      }
    }
    var cntEl = $('#sbActiveCount');
    if (cntEl) {
      var active = list.filter(function (j) {
        var st = String(j.status || '').toLowerCase();
        return st === 'downloading' || st === 'active' || st === 'metadata';
      }).length;
      cntEl.textContent = String(active);
      cntEl.hidden = active === 0;
    }
    if (connState) {
      var dotEl = $('#sbConnDot'), txtEl = $('#sbStatusText');
      if (dotEl && connState.state) dotEl.setAttribute('data-state', connState.state);
      if (txtEl && connState.label) txtEl.textContent = connState.label;
    }
  };

  /* ---------- Claude-Grade Command Palette (Ctrl+K / Cmd+K) ---------- */
  var PAL_CATS = ['All', 'Transfers', 'Pages', 'Settings', 'Actions'];
  var palBg = null, palInput = null, palList = null, palPills = null;
  var palCat = 'All', palIdx = 0, palFiltered = [];

  function getCommands() {
    var cmds = [
      { cat: 'Pages', label: 'Transfer Hub', meta: 'Page', icon: 'activity', kbd: 'g d', run: function () { location.href = '/dashboard'; } },
      { cat: 'Pages', label: 'Upload & create torrent', meta: 'Page', icon: 'upload-drop', kbd: 'g u', run: function () { location.href = '/upload'; } },
      { cat: 'Pages', label: 'Library & history', meta: 'Page', icon: 'clock', kbd: 'g y', run: function () { location.href = '/history'; } },
      { cat: 'Pages', label: 'Settings', meta: 'Page', icon: 'sliders', kbd: 'g s', run: function () { location.href = '/settings'; } },
      { cat: 'Pages', label: 'Help center', meta: 'Docs', icon: 'circle-help', kbd: '', run: function () { location.href = '/help'; } },
      { cat: 'Pages', label: 'Home', meta: 'Page', icon: 'home', kbd: 'g h', run: function () { location.href = '/'; } },
      { cat: 'Actions', label: 'New transfer', meta: 'Action', icon: 'plus', kbd: 'n', run: function () {
        var inp = $('#magnetInput');
        if (inp) { inp.focus(); inp.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
        else location.href = '/dashboard?focus=add';
      } },
      { cat: 'Actions', label: 'Search public indexes', meta: 'Action', icon: 'search', kbd: '/', run: function () {
        var ev = new CustomEvent('kyoko:shortcut', { detail: { action: 'open_search' }, cancelable: true });
        if (document.dispatchEvent(ev)) location.href = '/dashboard?search=1';
      } },
      { cat: 'Actions', label: 'Toggle sidebar', meta: 'Action', icon: 'sidebar', kbd: '[', run: function () { toggleSidebar(); } },
      { cat: 'Actions', label: 'Keyboard shortcuts', meta: 'Action', icon: 'keyboard', kbd: '?', run: function () { openShortcutsModal(); } },
      { cat: 'Settings', label: 'Theme: Dark', meta: 'Appearance', icon: 'palette', kbd: '', run: function () { applyTheme('dark'); act('save_settings', { settings: { theme: 'dark' } }); toast('Saved', 'success'); } },
      { cat: 'Settings', label: 'Theme: Light', meta: 'Appearance', icon: 'palette', kbd: '', run: function () { applyTheme('light'); act('save_settings', { settings: { theme: 'light' } }); toast('Saved', 'success'); } },
      { cat: 'Settings', label: 'Theme: System', meta: 'Appearance', icon: 'palette', kbd: '', run: function () { applyTheme('system'); act('save_settings', { settings: { theme: 'system' } }); toast('Saved', 'success'); } },
      { cat: 'Settings', label: 'Engine mode: Auto', meta: 'Engine', icon: 'cpu', kbd: '', run: function () { setEngineMode('auto'); } },
      { cat: 'Settings', label: 'Engine mode: Normal (aria2c)', meta: 'Engine', icon: 'cpu', kbd: '', run: function () { setEngineMode('normal'); } },
      { cat: 'Settings', label: 'Engine mode: WebRTC', meta: 'Engine', icon: 'globe', kbd: '', run: function () { setEngineMode('webtorrent'); } },
      { cat: 'Settings', label: 'Engine mode: Both', meta: 'Engine', icon: 'sliders', kbd: '', run: function () { setEngineMode('both'); } },
      { cat: 'Settings', label: 'Privacy preferences', meta: 'Privacy', icon: 'shield', kbd: '', run: function () { openCookiePrefs(); } }
    ];
    (window.__kyokoJobs || []).slice(0, 12).forEach(function (j) {
      var name = j.name || j.title || j.id || 'Transfer';
      cmds.unshift({
        cat: 'Transfers', label: name, meta: String(j.status || 'Active'), icon: 'magnet', kbd: '',
        run: function () {
          if (location.pathname === '/dashboard' && window.openInspect) window.openInspect(j.id);
          else location.href = '/dashboard#job-' + encodeURIComponent(j.id || '');
        }
      });
    });
    return cmds;
  }

  function ensurePalette() {
    if (palBg) return palBg;
    palBg = document.createElement('div');
    palBg.className = 'palette-bg';
    palBg.id = 'kyokoPalette';
    palBg.setAttribute('role', 'dialog');
    palBg.setAttribute('aria-modal', 'true');
    palBg.setAttribute('aria-label', 'Command palette');
    palBg.setAttribute('data-open', 'false');
    palBg.innerHTML =
      '<div class="palette-card">' +
        '<div class="palette-head">' +
          I('search', 16) +
          '<input type="text" id="palInput" placeholder="" aria-label="Search commands and transfers" autocomplete="off">' +
          '<button type="button" class="icon-btn sm" id="palClose" aria-label="Close">' + I('x', 15) + '</button>' +
        '</div>' +
        '<div class="palette-pills" id="palPills" role="tablist"></div>' +
        '<div class="palette-list" id="palList" role="listbox"></div>' +
        '<div class="palette-foot"><div class="palette-hints">' +
          '<span>Close <kbd>Esc</kbd></span>' +
          '<span>Navigate <kbd>↑</kbd><kbd>↓</kbd></span>' +
          '<span>Switch category <kbd>←</kbd><kbd>→</kbd></span>' +
          '<span>Open <kbd>↵</kbd></span>' +
        '</div></div>' +
      '</div>';
    document.body.appendChild(palBg);
    palInput = palBg.querySelector('#palInput');
    palList = palBg.querySelector('#palList');
    palPills = palBg.querySelector('#palPills');
    palBg.addEventListener('mousedown', function (e) { if (e.target === palBg) closePalette(); });
    palBg.querySelector('#palClose').addEventListener('click', closePalette);
    palInput.addEventListener('input', renderPalette);
    palInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closePalette(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); palIdx = Math.min(palFiltered.length - 1, palIdx + 1); paintPalActive(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); palIdx = Math.max(0, palIdx - 1); paintPalActive(); }
      else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && (!palInput.value || e.altKey)) {
        e.preventDefault();
        var ci = PAL_CATS.indexOf(palCat);
        palCat = PAL_CATS[(ci + (e.key === 'ArrowRight' ? 1 : PAL_CATS.length - 1)) % PAL_CATS.length];
        renderPalettePills(); renderPalette();
      } else if (e.key === 'Enter' && palFiltered[palIdx]) {
        e.preventDefault(); var cmd = palFiltered[palIdx]; closePalette(); cmd.run();
      }
    });
    return palBg;
  }

  function renderPalettePills() {
    if (!palPills) return;
    palPills.innerHTML = PAL_CATS.map(function (c) {
      return '<button type="button" role="tab" aria-selected="' + (c === palCat ? 'true' : 'false') + '" class="palette-pill' + (c === palCat ? ' active' : '') + '" data-pcat="' + esc(c) + '">' + esc(c) + '</button>';
    }).join('');
    $$('[data-pcat]', palPills).forEach(function (b) {
      b.addEventListener('click', function () { palCat = b.getAttribute('data-pcat'); renderPalettePills(); renderPalette(); palInput.focus(); });
    });
  }
  function paintPalActive() {
    $$('.palette-item', palList).forEach(function (el, i) { el.classList.toggle('on', i === palIdx); });
    var cur = palList.children[palIdx];
    if (cur) cur.scrollIntoView({ block: 'nearest' });
  }
  function renderPalette() {
    var q = (palInput.value || '').trim().toLowerCase();
    palFiltered = getCommands().filter(function (c) {
      if (palCat !== 'All' && c.cat !== palCat) return false;
      return !q || c.label.toLowerCase().indexOf(q) >= 0 || (c.meta || '').toLowerCase().indexOf(q) >= 0;
    });
    palIdx = 0;
    palList.innerHTML = palFiltered.length ? palFiltered.map(function (c, i) {
      return '<button type="button" role="option" class="palette-item' + (i === 0 ? ' on' : '') + '" data-pi="' + i + '">' +
        '<span class="palette-item-l">' + I(c.icon, 16) + '<span>' + esc(c.label) + '</span></span>' +
        '<span class="palette-item-r">' + (c.meta ? '<span>' + esc(c.meta) + '</span>' : '') + (c.kbd ? '<kbd>' + esc(c.kbd) + '</kbd>' : '') + '</span>' +
      '</button>';
    }).join('') : '<div class="empty" style="padding:28px">No matching commands.</div>';
    $$('.palette-item', palList).forEach(function (b) {
      b.addEventListener('click', function () { var c = palFiltered[Number(b.getAttribute('data-pi'))]; closePalette(); if (c) c.run(); });
    });
  }
  window.openPalette = function (cat) {
    ensurePalette();
    palCat = (cat && PAL_CATS.indexOf(cat) >= 0) ? cat : 'All';
    palInput.value = '';
    renderPalettePills();
    renderPalette();
    palBg.classList.add('open');
    palBg.setAttribute('data-open', 'true');
    setTimeout(function () { palInput.focus(); }, 20);
  };
  window.closePalette = function () {
    if (!palBg) return;
    palBg.classList.remove('open');
    palBg.setAttribute('data-open', 'false');
  };

  /* ---------- DOM Boot: Sidebar, Home Nav Scroll, Search Triggers, Shortcuts ---------- */
  document.addEventListener('DOMContentLoaded', function () {
    initAccordions(document);
    var savedSb = readSbCollapsed();
    var inIframe = false; try { inIframe = window.self !== window.top; } catch (e) { inIframe = true; }
    if (savedSb === '1' || (savedSb === null && (K.inColab || inIframe) && window.innerWidth < 1100)) {
      setSidebarCollapsed(true, false);
    }
    var sbTgl = $('#sbToggle');
    if (sbTgl) sbTgl.addEventListener('click', function () { toggleSidebar(); });
    var sbMob = $('#sbMobileToggle');
    if (sbMob) sbMob.addEventListener('click', function () { toggleNav(); });
    var scrim = $('#navScrim');
    if (scrim) scrim.addEventListener('click', function () { toggleNav(false); });
    var sbNew = $('#sbNewTransfer');
    if (sbNew) sbNew.addEventListener('click', function () {
      toggleNav(false);
      var inp = $('#magnetInput');
      if (inp) { inp.focus(); inp.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
      else location.href = '/dashboard?focus=add';
    });
    var sbSearch = $('#sbSearch');
    if (sbSearch) sbSearch.addEventListener('click', function () { toggleNav(false); openPalette(); });
    var docsSearch = $('#docsSearchBtn');
    if (docsSearch) docsSearch.addEventListener('click', function () { openPalette(); });
    var homeNav = $('#homeNav');
    if (homeNav) {
      var onScroll = function () { homeNav.classList.toggle('scrolled', window.scrollY > 24); };
      window.addEventListener('scroll', onScroll, { passive: true });
      onScroll();
    }
    if (location.search.indexOf('focus=add') >= 0) {
      var mi = $('#magnetInput'); if (mi) setTimeout(function () { mi.focus(); }, 60);
    }
  });

  document.addEventListener('keydown', function (e) {
    if (window.__recordingShortcut) return;
    if ((e.ctrlKey || e.metaKey) && (e.key || '').toLowerCase() === 'k') {
      e.preventDefault();
      if (palBg && palBg.classList.contains('open')) closePalette(); else openPalette();
      return;
    }
    var t = e.target;
    var editing = t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable);
    if (editing || e.ctrlKey || e.metaKey || e.altKey) return;
    if (e.key === '[') { e.preventDefault(); toggleSidebar(); }
    else if (e.key === '?') { e.preventDefault(); openShortcutsModal(); }
  });
"""
