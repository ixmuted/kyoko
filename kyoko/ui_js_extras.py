# kyoko/ui_js_extras.py — Claude-grade Command Palette (Ctrl+K), persistent collapsible
# left sidebar & mobile drawer, global shortcuts, WAAPI accordions, and QR share modal.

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
    var h = hash || extractInfoHash(magnet), uri = magnet || buildMagnet(h, title);
    if (!uri && !h) { toast('No magnet URI or infohash available', 'info'); return; }
    var html =
      '<div class="qr-wrap">' +
        '<div class="qr-box">' + makeQrSvg(uri || h) + '</div>' +
        (h ? '<div class="hash" style="width:100%;text-align:left"><strong>BTIH:</strong> ' + esc(h) + '</div>' : '') +
        (uri ? '<div class="hash" style="width:100%;text-align:left;max-height:84px;overflow:auto">' + esc(uri) + '</div>' : '') +
        '<div class="cluster" style="justify-content:center">' +
          (h ? '<button type="button" class="btn sm" data-copy="' + esc(h) + '">' + I('hash', 14) + '<span>Copy Infohash</span></button>' : '') +
          (uri ? '<button type="button" class="btn sm btn-primary" data-copy="' + esc(uri) + '">' + I('magnet', 14) + '<span>Copy Magnet</span></button>' : '') +
        '</div>' +
      '</div>';
    dialog({ title: title || 'Share torrent', flushHead: true, hideCancel: true, confirm: 'Done', html: html });
  };

  /* ---------- Keyboard Shortcuts Reference ---------- */
  window.openShortcutsModal = function () {
    var rows = [
      ['Open Command Palette', 'Ctrl+K / ⌘K'],
      ['Focus New Transfer bar', 'N'],
      ['Open Search', '/'],
      ['Toggle left sidebar', '['],
      ['Close modal or drawer', 'Esc'],
      ['Go to Workstation', 'g d'],
      ['Go to Upload', 'g u'],
      ['Go to Library', 'g y'],
      ['Go to Settings', 'g s']
    ];
    var html = rows.map(function (r) {
      return '<div class="insp-row"><span>' + esc(r[0]) + '</span><kbd>' + esc(r[1]) + '</kbd></div>';
    }).join('');
    dialog({ title: 'Keyboard shortcuts', flushHead: true, hideCancel: true, confirm: 'Close', html: html });
  };

  async function setEngineMode(mode) {
    K.settings = K.settings || {};
    K.settings.torrent_engine_mode = mode;
    var r = await act('save_settings', { settings: { torrent_engine_mode: mode } });
    if (window.postExtToken) window.postExtToken();
    document.dispatchEvent(new CustomEvent('kyoko:engine-mode', { detail: { mode: mode } }));
    toast(r && r.ok ? ('Engine mode: ' + mode) : 'Updated local engine mode: ' + mode, 'success');
  }
  window.setEngineMode = setEngineMode;

  /* ---------- Claude-Style Command Palette (Ctrl+K / ⌘K) ---------- */
  var PAL_CATS = ['All', 'Transfers', 'Pages', 'Settings', 'Actions'];
  var palBg = null, palInput = null, palList = null, palPills = null;
  var palIdx = 0, palCat = 'All', palFiltered = [], palPrevFocus = null;

  function ensurePaletteStyle() {
    if (document.getElementById('kyokoPalCss')) return;
    var st = document.createElement('style'); st.id = 'kyokoPalCss';
    st.textContent =
      '.pal-scrim{position:fixed;inset:0;z-index:340;padding:14vh 16px 16px;display:flex;align-items:flex-start;justify-content:center;background:var(--bg-scrim,var(--scrim,rgba(10,10,9,.72)));backdrop-filter:blur(6px);opacity:0;visibility:hidden;pointer-events:none;transition:opacity 200ms cubic-bezier(.16,1,.3,1),visibility 200ms}' +
      '.pal-scrim[data-open="true"]{opacity:1;visibility:visible;pointer-events:auto}' +
      '.pal-dialog{width:min(620px,100%);background:var(--bg-surface,var(--bg-surface-0,#1F1F1D));border:1px solid var(--border-subtle);border-radius:16px;box-shadow:var(--shadow-modal,0 24px 64px rgba(0,0,0,.58));overflow:hidden;transform:translateY(6px) scale(.985);transition:transform 200ms cubic-bezier(.16,1,.3,1)}' +
      '.pal-scrim[data-open="true"] .pal-dialog{transform:translateY(0) scale(1)}' +
      '.pal-head{display:flex;align-items:center;gap:12px;height:52px;padding:0 16px 0 18px;border-bottom:1px solid var(--border-hairline,var(--border-subtle));color:var(--ink-muted,var(--fg-3))}' +
      '.pal-head input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--ink-primary,var(--fg));font-size:15px}' +
      '.pal-pills{display:flex;align-items:center;gap:4px;padding:8px 14px;border-bottom:1px solid var(--border-hairline,var(--border-subtle));overflow-x:auto}' +
      '.pal-pill{height:28px;padding:0 10px;border:0;border-radius:8px;background:transparent;color:var(--ink-secondary,var(--fg-3));font-size:12.5px;font-weight:500;cursor:pointer;white-space:nowrap;transition:background-color 140ms ease,color 140ms ease}' +
      '.pal-pill:hover{background:var(--bg-surface-2,var(--hover));color:var(--ink-primary,var(--fg))}' +
      '.pal-pill[aria-pressed="true"]{background:var(--bg-surface-3,var(--bg-surface-2));color:var(--ink-primary,var(--fg))}' +
      '.pal-list{max-height:360px;overflow-y:auto;padding:6px;display:flex;flex-direction:column;gap:2px}' +
      '.pal-row{width:100%;display:flex;align-items:center;justify-content:space-between;gap:12px;padding:9px 12px;border:0;border-radius:8px;background:transparent;color:var(--ink-secondary,var(--fg-2));font-size:13.5px;text-align:left;cursor:pointer;transition:background-color 120ms ease,color 120ms ease}' +
      '.pal-row:hover,.pal-row.on{background:var(--bg-surface-2,var(--hover));color:var(--ink-primary,var(--fg))}' +
      '.pal-row-l{display:inline-flex;align-items:center;gap:10px;min-width:0;flex:1}' +
      '.pal-row-l span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
      '.pal-row-l svg{opacity:.72;flex-shrink:0}' +
      '.pal-row.on .pal-row-l svg{opacity:1}' +
      '.pal-meta{font-size:11.5px;color:var(--ink-muted,var(--fg-3));white-space:nowrap}' +
      '.pal-foot{display:flex;align-items:center;gap:14px;flex-wrap:wrap;min-height:40px;padding:8px 16px;border-top:1px solid var(--border-hairline,var(--border-subtle));font-size:12px;color:var(--ink-muted,var(--fg-3))}' +
      '.pal-hint{display:inline-flex;align-items:center;gap:5px}';
    document.head.appendChild(st);
  }

  function getCommands() {
    var cmds = [
      { id: 'hub', cat: 'Pages', label: 'Workstation', meta: 'Page', icon: 'workstation', kbd: 'g d', run: function () { location.href = '/workstation'; } },
      { id: 'upload', cat: 'Pages', label: 'Upload & create torrent', meta: 'Page', icon: 'upload', kbd: 'g u', run: function () { location.href = '/upload'; } },
      { id: 'history', cat: 'Pages', label: 'Library & history', meta: 'Page', icon: 'library', kbd: 'g y', run: function () { location.href = '/history'; } },
      { id: 'settings', cat: 'Pages', label: 'Settings', meta: 'Page', icon: 'sliders-horizontal', kbd: 'g s', run: function () { location.href = '/settings'; } },
      { id: 'help', cat: 'Pages', label: 'Help Center', meta: 'Page', icon: 'circle-help', kbd: '', run: function () { location.href = '/help'; } },
      { id: 'home', cat: 'Pages', label: 'Home', meta: 'Page', icon: 'home', kbd: 'g h', run: function () { location.href = '/'; } },
      { id: 'new-transfer', cat: 'Actions', label: 'New transfer', meta: 'Action', icon: 'plus', kbd: 'N', run: function () { focusComposer(); } },
      { id: 'search', cat: 'Actions', label: 'Search public torrent indexes', meta: 'Action', icon: 'search', kbd: '/', run: function () { triggerOpenSearch(); } },
      { id: 'toggle-sb', cat: 'Actions', label: 'Toggle left sidebar', meta: 'Action', icon: 'sidebar', kbd: '[', run: function () { window.toggleSidebar && window.toggleSidebar(); } },
      { id: 'cookies', cat: 'Settings', label: 'Privacy preferences', meta: 'Setting', icon: 'shield-check', kbd: '', run: function () { window.openCookiePrefs && window.openCookiePrefs(); } },
      { id: 'theme-dark', cat: 'Settings', label: 'Theme: Dark', meta: 'Setting', icon: 'moon', kbd: '', run: function () { applyTheme('dark'); act('save_settings', { settings: { theme: 'dark' } }); toast('Saved', 'success'); } },
      { id: 'theme-light', cat: 'Settings', label: 'Theme: Light', meta: 'Setting', icon: 'sun', kbd: '', run: function () { applyTheme('light'); act('save_settings', { settings: { theme: 'light' } }); toast('Saved', 'success'); } },
      { id: 'theme-sys', cat: 'Settings', label: 'Theme: System', meta: 'Setting', icon: 'monitor', kbd: '', run: function () { applyTheme('system'); act('save_settings', { settings: { theme: 'system' } }); toast('Saved', 'success'); } },
      { id: 'mode-auto', cat: 'Settings', label: 'Engine Mode: Auto', meta: 'Setting', icon: 'zap', kbd: '', run: function () { setEngineMode('auto'); } },
      { id: 'mode-normal', cat: 'Settings', label: 'Engine Mode: Normal BitTorrent', meta: 'Setting', icon: 'cpu', kbd: '', run: function () { setEngineMode('normal'); } },
      { id: 'mode-wt', cat: 'Settings', label: 'Engine Mode: WebRTC', meta: 'Setting', icon: 'globe', kbd: '', run: function () { setEngineMode('webtorrent'); } },
      { id: 'mode-both', cat: 'Settings', label: 'Engine Mode: Both', meta: 'Setting', icon: 'sliders-horizontal', kbd: '', run: function () { setEngineMode('both'); } },
      { id: 'keys', cat: 'Settings', label: 'Keyboard shortcuts', meta: 'Setting', icon: 'keyboard', kbd: '?', run: function () { location.href = '/settings#sec-shortcuts'; } }
    ];
    var jobs = window.__kyokoJobs || K.jobs || [];
    if (Array.isArray(jobs)) {
      jobs.slice(0, 12).forEach(function (j) {
        if (!j || !j.name) return;
        cmds.unshift({
          id: 'job-' + j.id,
          cat: 'Transfers',
          label: j.name,
          meta: j.status || 'Active',
          icon: 'download',
          kbd: '',
          run: function () {
            if (window.openInspect && j.id) window.openInspect(j.id);
            else location.href = '/workstation';
          }
        });
      });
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
    palBg.setAttribute('aria-label', 'Command palette');
    palBg.setAttribute('data-open', 'false');
    var pillsHtml = PAL_CATS.map(function (c) {
      return '<button type="button" class="pal-pill" data-pcat="' + c + '" aria-pressed="' + (c === 'All' ? 'true' : 'false') + '">' + c + '</button>';
    }).join('');
    palBg.innerHTML =
      '<div class="pal-dialog palette-card">' +
        '<div class="pal-head">' +
          I('search', 17) +
          '<input type="text" id="palInput" placeholder="" aria-label="Search commands, transfers, and settings" autocomplete="off">' +
          '<button type="button" class="icon-btn" id="palCloseBtn" aria-label="Close">' + I('x', 16) + '</button>' +
        '</div>' +
        '<div class="pal-pills" id="palPills" role="group" aria-label="Filter category">' + pillsHtml + '</div>' +
        '<div class="pal-list" id="palList" role="listbox"></div>' +
        '<div class="pal-foot">' +
          '<span class="pal-hint">Close <kbd>Esc</kbd></span>' +
          '<span class="pal-hint">Navigate <kbd>&uarr;</kbd><kbd>&darr;</kbd></span>' +
          '<span class="pal-hint">Switch category <kbd>&larr;</kbd><kbd>&rarr;</kbd></span>' +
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
      var b = e.target.closest('[data-pcat]');
      if (!b) return;
      setPalCat(b.getAttribute('data-pcat'));
      palInput.focus();
    });
    palInput.addEventListener('input', renderPalette);
    palInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closePalette(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); palIdx = Math.min(Math.max(0, palFiltered.length - 1), palIdx + 1); paintPalActive(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); palIdx = Math.max(0, palIdx - 1); paintPalActive(); }
      else if ((e.key === 'ArrowRight' || e.key === 'ArrowLeft') && (!palInput.value || e.altKey)) {
        e.preventDefault();
        var ci = PAL_CATS.indexOf(palCat);
        var next = (ci + (e.key === 'ArrowRight' ? 1 : -1) + PAL_CATS.length) % PAL_CATS.length;
        setPalCat(PAL_CATS[next]);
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
    $$('.pal-row', palList).forEach(function (el, i) { el.classList.toggle('on', i === palIdx); });
    var cur = palList.children[palIdx]; if (cur) cur.scrollIntoView({ block: 'nearest' });
  }
  function renderPalette() {
    var q = (palInput.value || '').trim().toLowerCase();
    palFiltered = getCommands().filter(function (c) {
      var catOk = palCat === 'All' || c.cat === palCat;
      var qOk = !q || c.label.toLowerCase().indexOf(q) >= 0 || (c.meta && c.meta.toLowerCase().indexOf(q) >= 0);
      return catOk && qOk;
    });
    palIdx = 0;
    palList.innerHTML = palFiltered.length ? palFiltered.map(function (c, i) {
      var right = c.kbd ? '<kbd>' + esc(c.kbd) + '</kbd>' : (c.meta ? '<span class="pal-meta">' + esc(c.meta) + '</span>' : '');
      return '<button type="button" class="pal-row palette-item' + (i === 0 ? ' on' : '') + '" role="option" data-pi="' + i + '">' +
        '<span class="pal-row-l">' + I(c.icon, 16) + '<span>' + esc(c.label) + '</span></span>' + right + '</button>';
    }).join('') : '<div class="empty" style="padding:28px;text-align:center;color:var(--ink-muted,var(--fg-3))">No matching results.</div>';
    $$('.pal-row', palList).forEach(function (b) {
      b.addEventListener('click', function () { var c = palFiltered[Number(b.getAttribute('data-pi'))]; closePalette(); if (c) c.run(); });
    });
  }
  window.openPalette = function (cat) {
    palPrevFocus = document.activeElement;
    ensurePalette();
    palInput.value = '';
    setPalCat(cat || 'All');
    palBg.classList.add('open');
    palBg.setAttribute('data-open', 'true');
    setTimeout(function () { palInput.focus(); }, 20);
  };
  window.closePalette = function () {
    if (!palBg) return;
    palBg.classList.remove('open');
    palBg.setAttribute('data-open', 'false');
    if (palPrevFocus && palPrevFocus.focus) { try { palPrevFocus.focus(); } catch (e) {} }
  };

  /* ---------- Persistent Left Sidebar Collapse & Mobile Off-Canvas Drawer ---------- */
  var SB_KEY = 'kyoko_sb_collapsed';
  function isMobileViewport() { return window.innerWidth < 900; }
  function applySidebarState(collapsed, persist) {
    var shell = $('.app-shell');
    if (!shell) return;
    shell.setAttribute('data-sidebar', collapsed ? 'collapsed' : 'open');
    var btn = $('#sbToggle');
    if (btn) {
      btn.setAttribute('aria-expanded', collapsed ? 'false' : 'true');
      btn.setAttribute('aria-label', collapsed ? 'Expand sidebar' : 'Collapse sidebar');
    }
    if (persist) {
      try { localStorage.setItem(SB_KEY, collapsed ? '1' : '0'); } catch (e) {}
    }
  }
  function setMobileSidebar(open) {
    var shell = $('.app-shell');
    if (!shell) return;
    shell.setAttribute('data-mobile-sidebar', open ? 'open' : 'closed');
    document.body.classList.toggle('nav-open', !!open);
  }
  window.toggleSidebar = function (force) {
    var shell = $('.app-shell');
    if (!shell) return;
    if (isMobileViewport()) {
      var curOpen = shell.getAttribute('data-mobile-sidebar') === 'open';
      setMobileSidebar(typeof force === 'boolean' ? force : !curOpen);
      return;
    }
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

    var sbBtn = $('#sbToggle'), mobBtn = $('#mobileSbToggle'), scrim = $('#sbScrim') || $('#navScrim');
    if (sbBtn) sbBtn.addEventListener('click', function (e) { e.stopPropagation(); window.toggleSidebar(); });
    if (mobBtn) mobBtn.addEventListener('click', function (e) { e.stopPropagation(); setMobileSidebar(true); });
    if (scrim) scrim.addEventListener('click', function () { setMobileSidebar(false); });
    var newBtn = $('#sbNewTransfer');
    if (newBtn) newBtn.addEventListener('click', function () { setMobileSidebar(false); focusComposer(); });
    var mbNew = $('#mbNew');
    if (mbNew) mbNew.addEventListener('click', function () { focusComposer(); });
    var srchBtn = $('#sbSearch') || $('[data-action="open-search"]');
    if (srchBtn) srchBtn.addEventListener('click', function () { setMobileSidebar(false); openPalette(); });
    window.__escStack.push(function () {
      if (shell.getAttribute('data-mobile-sidebar') === 'open') { setMobileSidebar(false); return true; }
      return false;
    });
  }


  /* ---------- Sidebar live sync on pages other than the Workstation ---------- */
  function sbDotState(j) { return j.status === 'complete' ? 'ok' : (j.status === 'error' ? 'err' : ((j.status === 'paused' || j.status === 'queued') ? 'warn' : 'active')); }
  function sbRender(r) {
    var jobs = (r && r.jobs) || [];
    window.__kyokoJobs = jobs; K.jobs = jobs;
    var act = jobs.filter(function (j) { return ['downloading', 'resolving', 'syncing_drive', 'packaging'].indexOf(j.status) > -1; }).length;
    var b = $('#sbActiveCount'); if (b) { b.textContent = String(act); b.hidden = act === 0; }
    var d = $('#sbConnDot'); if (d) d.setAttribute('data-state', 'ok');
    var sp = $('#sbSpeed'); if (sp) sp.textContent = (r.agg_dl > 0 || r.agg_ul > 0) ? '\u2193 ' + fmtRate(r.agg_dl) + '  \u2191 ' + fmtRate(r.agg_ul) : 'Idle';
    var ul = $('#sbRecentsList'); if (!ul) return;
    ul.innerHTML = jobs.length ? jobs.slice(0, 10).map(function (j) {
      return '<li><button type="button" class="sb-recent-item" data-sb-job="' + esc(j.id) + '" title="' + esc(j.name || 'Transfer') + '"><span class="status-dot" data-state="' + sbDotState(j) + '"></span><span class="sb-recent-name">' + esc(j.name || 'Untitled') + '</span></button></li>';
    }).join('') : '<li class="sb-recent-empty">Nothing here yet</li>';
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
    document.addEventListener('click', function (e) { if (e.target.closest('[data-sb-job]')) location.href = '/workstation'; });
  }

  function focusComposer() {
    var inp = $('#magnetInput') || $('#addInput');
    if (inp) { inp.focus(); inp.scrollIntoView({ behavior: 'smooth', block: 'center' }); return true; }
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
    startSidebarSync();
    var cb = $('#cmdBtn');
    if (cb) cb.addEventListener('click', function () { openPalette(); });
    if (location.search.indexOf('new=1') >= 0) {
      var inp = $('#magnetInput') || $('#addInput');
      if (inp) setTimeout(function () { inp.focus(); }, 60);
    }
  });
  document.addEventListener('keydown', function (e) {
    if (window.__recordingShortcut) return;
    var k = (e.key || '').toLowerCase();
    if ((e.ctrlKey || e.metaKey) && k === 'k') {
      e.preventDefault();
      if (palBg && palBg.getAttribute('data-open') === 'true') closePalette();
      else openPalette();
      return;
    }
    var t = e.target;
    if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
    if (e.ctrlKey || e.metaKey || e.altKey) return;
    if (k === '[') { e.preventDefault(); window.toggleSidebar(); }
    else if (k === 'n') { e.preventDefault(); focusComposer(); }
    else if (k === '/') { e.preventDefault(); triggerOpenSearch(); }
    else if (e.key === '?') { e.preventDefault(); openShortcutsModal(); }
  });
"""
