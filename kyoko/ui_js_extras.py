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

  /* ---------- Real Scannable ISO/IEC 18004 QR Share Modal ---------- */
  window.openQrModal = function (title, magnet, hash) {
    var h = hash || extractInfoHash(magnet), uri = magnet || buildMagnet(h, title);
    if (!uri && !h) { toast('No magnet URI or infohash available', 'info'); return; }
    var payload = (uri && uri.length <= 420) ? uri : (h ? ('magnet:?xt=urn:btih:' + h) : uri);
    var qrSvg = window.makeRealQrSvg ? window.makeRealQrSvg(payload) : '';
    var html =
      '<div class="qr-wrap">' +
        '<div class="qr-box">' + qrSvg + '</div>' +
        (h ? '<div class="hash" style="width:100%;text-align:left"><strong>BTIH:</strong> ' + esc(h) + '</div>' : '') +
        (uri ? '<div class="hash" style="width:100%;text-align:left;max-height:84px;overflow:auto">' + esc(uri) + '</div>' : '') +
        '<div class="cluster" style="justify-content:center">' +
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
  var PAL_CATS = ['All', 'Transfers', 'Library', 'Pages', 'Settings', 'Actions'];
  var palBg = null, palInput = null, palList = null, palPills = null;
  var palIdx = 0, palCat = 'All', palFiltered = [], palPrevFocus = null, palHist = [], palHistLoaded = false;

  function ensurePaletteStyle() {
    if (document.getElementById('kyokoPalCss')) return;
    var st = document.createElement('style'); st.id = 'kyokoPalCss';
    st.textContent =
      '.pal-scrim{position:fixed;inset:0;z-index:340;padding:12vh 16px 16px;display:flex;align-items:flex-start;justify-content:center;background:var(--bg-scrim,rgba(10,10,9,.72));backdrop-filter:blur(6px);opacity:0;visibility:hidden;pointer-events:none;transition:opacity 180ms cubic-bezier(.16,1,.3,1),visibility 180ms}' +
      '.pal-scrim[data-open="true"]{opacity:1;visibility:visible;pointer-events:auto}' +
      '.pal-dialog{width:min(620px,100%);background:var(--bg-surface,#1F1F1D);border:1px solid var(--border-subtle);border-radius:16px;box-shadow:var(--shadow-modal,0 24px 64px rgba(0,0,0,.58));overflow:hidden;transform:translateY(8px) scale(.98);transition:transform 200ms cubic-bezier(.16,1,.3,1)}' +
      '.pal-scrim[data-open="true"] .pal-dialog{transform:none}' +
      '.pal-head{display:flex;align-items:center;gap:12px;height:52px;padding:0 14px 0 18px;color:var(--ink-muted)}' +
      '.pal-head input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--ink-primary);font-size:15.5px}' +
      '.pal-head input::placeholder{color:var(--ink-muted)}' +
      '.pal-pills{display:flex;align-items:center;gap:4px;padding:0 14px 10px;border-bottom:1px solid var(--border-hairline);overflow-x:auto;scrollbar-width:none}' +
      '.pal-pills::-webkit-scrollbar{display:none}' +
      '.pal-pill{height:28px;padding:0 10px;border:0;border-radius:8px;background:transparent;color:var(--ink-secondary);font-size:12.5px;font-weight:500;cursor:pointer;white-space:nowrap;transition:background-color 140ms,color 140ms}' +
      '.pal-pill:hover{background:var(--bg-surface-2);color:var(--ink-primary)}' +
      '.pal-pill[aria-pressed="true"]{background:var(--bg-surface-3,var(--bg-surface-2));color:var(--ink-primary)}' +
      '.pal-list{max-height:min(380px,56vh);overflow-y:auto;padding:8px 8px 10px;display:flex;flex-direction:column;gap:2px}' +
      '.pal-sec{padding:8px 10px 4px;font-size:11.5px;font-weight:500;color:var(--ink-muted)}' +
      '.pal-row{width:100%;display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:40px;padding:8px 10px;border:0;border-radius:10px;background:transparent;color:var(--ink-secondary);font-size:13.5px;text-align:left;cursor:pointer;transition:background-color 120ms,color 120ms}' +
      '.pal-row:hover,.pal-row.on{background:var(--bg-surface-2);color:var(--ink-primary)}' +
      '.pal-row-l{display:inline-flex;align-items:center;gap:10px;min-width:0;flex:1}' +
      '.pal-row-l span{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}' +
      '.pal-row-l svg{opacity:.72;flex-shrink:0}.pal-row.on .pal-row-l svg{opacity:1}' +
      '.pal-row-r{display:inline-flex;align-items:center;gap:8px;flex:none}' +
      '.pal-meta{font-size:11.5px;color:var(--ink-muted);white-space:nowrap}' +
      '.pal-enter{display:none;align-items:center;justify-content:center;width:24px;height:24px;border-radius:6px;background:var(--ink-primary);color:var(--bg-canvas);font-size:12px;font-weight:600}' +
      '.pal-row.on .pal-enter{display:inline-flex}' +
      '.pal-foot{display:flex;align-items:center;gap:16px;flex-wrap:wrap;min-height:40px;padding:8px 16px;border-top:1px solid var(--border-hairline);font-size:12px;color:var(--ink-muted)}' +
      '.pal-hint{display:inline-flex;align-items:center;gap:5px}' +
      '@media(max-width:640px){.pal-scrim{padding:12px 10px}.pal-row{min-height:44px;font-size:14.5px}.pal-enter{display:none!important}}';
    document.head.appendChild(st);
  }

  function getCommands(q) {
    var touch = !!(window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches);
    var cmds = [
      { cat: 'Actions', grp: 'Actions', label: 'New transfer', meta: 'Paste magnet', icon: 'plus', run: function () { focusComposer(); } },
      { cat: 'Actions', grp: 'Actions', label: 'Search public torrents', meta: '7 indexes', icon: 'search', run: function () { location.href = '/workstation?search=1'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Workstation', meta: 'Queue', icon: 'workstation', run: function () { location.href = '/workstation'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Upload & create torrent', meta: 'Page', icon: 'upload', run: function () { location.href = '/upload'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Library', meta: 'History', icon: 'library', run: function () { location.href = '/history'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Settings', meta: 'Preferences', icon: 'sliders-horizontal', run: function () { location.href = '/settings'; } },
      { cat: 'Pages', grp: 'Pages', label: 'Help Center', meta: 'Docs', icon: 'circle-help', run: function () { location.href = '/help'; } },
      { cat: 'Settings', grp: 'Settings', label: 'Theme: Dark', meta: 'Appearance', icon: 'settings', run: function () { applyTheme('dark'); act('save_settings', { settings: { theme: 'dark' } }); toast('Saved', 'success'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Theme: Light', meta: 'Appearance', icon: 'settings', run: function () { applyTheme('light'); act('save_settings', { settings: { theme: 'light' } }); toast('Saved', 'success'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Theme: System', meta: 'Appearance', icon: 'settings', run: function () { applyTheme('system'); act('save_settings', { settings: { theme: 'system' } }); toast('Saved', 'success'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Engine Mode: Auto', meta: 'Engine', icon: 'zap', run: function () { setEngineMode('auto'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Engine Mode: Normal', meta: 'Engine', icon: 'torrent', run: function () { setEngineMode('normal'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Engine Mode: WebRTC', meta: 'Engine', icon: 'globe', run: function () { setEngineMode('webtorrent'); } },
      { cat: 'Settings', grp: 'Settings', label: 'Privacy preferences', meta: 'Security', icon: 'shield-check', run: function () { window.openCookiePrefs && window.openCookiePrefs(); } }
    ];
    if (!touch) {
      cmds.push({ cat: 'Actions', grp: 'Actions', label: 'Toggle sidebar', meta: '[', icon: 'sidebar', run: function () { window.toggleSidebar && window.toggleSidebar(); } });
      cmds.push({ cat: 'Settings', grp: 'Settings', label: 'Keyboard shortcuts', meta: '?', icon: 'keyboard', run: function () { location.href = '/settings#sec-shortcuts'; } });
    }
    var jobs = window.__kyokoJobs || K.jobs || [], seen = {};
    if (Array.isArray(jobs)) {
      jobs.slice(0, 15).forEach(function (j) {
        if (!j || !j.name) return;
        seen[j.name] = true;
        cmds.unshift({ cat: 'Transfers', grp: 'Recents', label: j.name, meta: j.status || 'Active', icon: 'torrent', run: function () { if (window.openInspector && j.id) window.openInspector(j.id); else location.href = '/workstation'; } });
      });
    }
    palHist.forEach(function (h) {
      if (!h || !h.name || seen[h.name]) return;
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
          '<input type="text" id="palInput" placeholder="Search" aria-label="Search transfers, library, pages, and settings" autocomplete="off">' +
          '<button type="button" class="icon-btn" id="palCloseBtn" aria-label="Close">' + I('x', 16) + '</button>' +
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
    palInput.addEventListener('input', renderPalette);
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
  window.openPalette = function (cat) {
    palPrevFocus = document.activeElement;
    ensurePalette();
    palInput.value = '';
    setPalCat(cat || 'All');
    palBg.classList.add('open');
    palBg.setAttribute('data-open', 'true');
    if (!palHistLoaded) {
      palHistLoaded = true;
      api('history', { page: 1, limit: 20 }).then(function (r) {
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

  /* ---------- Persistent Left Sidebar Collapse & Mobile Off-Canvas Drawer ---------- */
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
      try { localStorage.setItem(SB_KEY, collapsed ? '1' : '0'); } catch (e) {}
    }
  }
  function setMobileSidebar(open) {
    var shell = $('.app-shell'), on = !!open, mobBtn = $('#mobileSbToggle');
    if (!shell) return;
    shell.setAttribute('data-mobile-sidebar', on ? 'open' : 'closed'); shell.classList.toggle('mobile-open', on); document.body.classList.toggle('nav-open', on);
    if (mobBtn) mobBtn.setAttribute('aria-expanded', on ? 'true' : 'false');
  }
  window.toggleSidebar = function (force) {
    var shell = $('.app-shell');
    if (!shell) return;
    if (isMobileViewport()) {
      var curOpen = shell.getAttribute('data-mobile-sidebar') === 'open' || shell.classList.contains('mobile-open');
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
    requestAnimationFrame(function () { requestAnimationFrame(function () { document.documentElement.removeAttribute('data-no-anim'); }); });

    var sbBtn = $('#sbToggle'), mobBtn = $('#mobileSbToggle'), scrim = $('#sbScrim') || $('#navScrim');
    if (sbBtn) sbBtn.addEventListener('click', function (e) { e.stopPropagation(); window.toggleSidebar(); });
    if (mobBtn) mobBtn.addEventListener('click', function (e) { e.stopPropagation(); setMobileSidebar(true); });
    if (scrim) scrim.addEventListener('click', function () { setMobileSidebar(false); });
    var newBtn = $('#sbNewTransfer');
    if (newBtn) newBtn.addEventListener('click', function () { setMobileSidebar(false); focusComposer(); });
    var mbNew = $('#mbNew'), mbSrch = $('#mbSearch');
    if (mbNew) mbNew.addEventListener('click', function () { focusComposer(); });
    if (mbSrch) mbSrch.addEventListener('click', function () { openPalette(); });
    var srchBtn = $('#sbSearch') || $('[data-action="open-search"]');
    if (srchBtn) srchBtn.addEventListener('click', function () { setMobileSidebar(false); openPalette(); });
    window.__escStack.push(function () {
      if (shell.getAttribute('data-mobile-sidebar') === 'open') { setMobileSidebar(false); return true; }
      return false;
    });
  }


  /* ---------- Sidebar recents search & View all threshold ---------- */
  var sbRecentJobs = [], sbRecentHist = [], SB_RECENT_MAX = 10, sbRecentQuery = '', sbRecentsBound = false, sbHistFetched = false;
  function mergedRecents() {
    var seen = {}, out = [];
    sbRecentJobs.concat(sbRecentHist).forEach(function (j) {
      if (!j || !j.name) return;
      var k = String(j.info_hash || j.name).toLowerCase();
      if (!seen[k]) { seen[k] = true; out.push(j); }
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
      var attr = j._hist ? ('data-sb-hist="' + esc(j.name) + '"') : ('data-sb-job="' + esc(j.id) + '"');
      return '<li><button type="button" class="sb-recent-item" ' + attr + ' title="' + esc(j.name) + '"><span class="sb-recent-bullet" aria-hidden="true"></span><span class="sb-recent-name">' + esc(j.name) + '</span></button></li>';
    }).join('');
  }
  window.renderSidebarRecents = function (jobs) {
    sbRecentJobs = Array.isArray(jobs) ? jobs : [];
    if (!sbRecentsBound) {
      sbRecentsBound = true;
      var inp = $('#sbRecentSearch'), ul = $('#sbRecentsList');
      if (inp) inp.addEventListener('input', function () { sbRecentQuery = inp.value || ''; drawSidebarRecents(); });
      if (ul) {
        ul.addEventListener('click', function (e) {
          var h = e.target.closest('[data-sb-hist]'); if (h) location.href = '/history?q=' + encodeURIComponent(h.getAttribute('data-sb-hist') || '');
        });
      }
      if (!sbHistFetched) {
        sbHistFetched = true;
        act('get_history', { query: '', category: 'all', status: 'all', sort: 'newest', page: 1, page_size: 50 }).then(function (r) {
          if (r && Array.isArray(r.items)) { sbRecentHist = r.items.map(function (x) { return Object.assign({ _hist: true }, x); }); drawSidebarRecents(); }
        }).catch(function () {});
      }
    }
    drawSidebarRecents();
  };
  function initTooltips() {
    if (!window.matchMedia || !window.matchMedia('(hover: hover) and (pointer: fine)').matches) return;
    var tip = document.createElement('div'); tip.className = 'k-tip'; tip.id = 'kTip'; tip.setAttribute('role', 'tooltip');
    document.body.appendChild(tip);
    var cur = null;
    function hide() { cur = null; tip.classList.remove('open'); }
    function show(el) {
      var label = el.getAttribute('data-tip'); if (!label) return hide();
      var kbd = el.getAttribute('data-kbd') || '';
      tip.innerHTML = '<span>' + esc(label) + '</span>' + (kbd ? '<span class="k-tip-kbd">' + esc(kbd) + '</span>' : '');
      tip.classList.add('open');
      var r = el.getBoundingClientRect(), tw = tip.offsetWidth, th = tip.offsetHeight;
      var left = Math.max(8, Math.min(window.innerWidth - tw - 8, r.left + (r.width - tw) / 2));
      var top = r.top - th - 8;
      if (top < 8) top = r.bottom + 8;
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
    document.addEventListener('scroll', hide, true);
  }
  function sbDotState(j) { return j.status === 'complete' ? 'ok' : (j.status === 'error' ? 'err' : ((j.status === 'paused' || j.status === 'queued') ? 'warn' : 'active')); }
  function sbRender(r) {
    var jobs = (r && r.jobs) || [];
    window.__kyokoJobs = jobs; K.jobs = jobs;
    var act = jobs.filter(function (j) { return ['downloading', 'resolving', 'syncing_drive', 'packaging'].indexOf(j.status) > -1; }).length;
    var b = $('#sbActiveCount'); if (b) { b.textContent = String(act); b.hidden = act === 0; }
    var d = $('#sbConnDot'); if (d) d.setAttribute('data-state', 'ok');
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
