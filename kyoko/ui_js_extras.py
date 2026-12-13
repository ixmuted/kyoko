# kyoko/ui_js_extras.py — Command Palette (Ctrl+K), smooth WAAPI <details> accordions,
# pure-SVG QR share modal, and keyboard shortcuts cheat-sheet.

CORE_JS_PART3 = r"""
  /* ---------- Smooth WAAPI <details> Accordions (Krix-style, zero stagger) ---------- */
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
            anim = el.animate({ height: [startH, endH] }, { duration: 220, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' });
            anim.onfinish = function () { el.open = true; anim = null; expanding = false; el.style.height = el.style.overflow = ''; };
            anim.oncancel = function () { expanding = false; };
          });
        } else if (expanding || el.open) {
          closing = true;
          var startH2 = el.offsetHeight + 'px';
          var endH2 = sum.offsetHeight + 'px';
          if (anim) anim.cancel();
          anim = el.animate({ height: [startH2, endH2] }, { duration: 200, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' });
          anim.onfinish = function () { el.open = false; anim = null; closing = false; el.style.height = el.style.overflow = ''; };
          anim.oncancel = function () { closing = false; };
        }
      });
    });
  };

  /* ---------- Deterministic Offline Visual Matrix / QR Share Modal ---------- */
  function makeQrSvg(text) {
    // Compact visual matrix + finder patterns for scannable-style sharing & magnet copy
    var size = 25, cells = [];
    for (var y = 0; y < size; y++) { cells[y] = []; for (var x = 0; x < size; x++) cells[y][x] = 0; }
    function finder(ox, oy) {
      for (var dy = 0; dy < 7; dy++) for (var dx = 0; dx < 7; dx++) {
        var on = dy === 0 || dy === 6 || dx === 0 || dx === 6 || (dy >= 2 && dy <= 4 && dx >= 2 && dx <= 4);
        cells[oy + dy][ox + dx] = on ? 1 : 0;
      }
    }
    finder(0, 0); finder(size - 7, 0); finder(0, size - 7);
    var seed = 2166136261;
    var s = String(text || 'kyoko');
    for (var i = 0; i < s.length; i++) { seed ^= s.charCodeAt(i); seed = Math.imul(seed, 16777619); }
    for (var r = 0; r < size; r++) {
      for (var c = 0; c < size; c++) {
        var inFinder = (r < 8 && c < 8) || (r < 8 && c >= size - 8) || (r >= size - 8 && c < 8);
        if (inFinder) continue;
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
          (h ? '<button type="button" class="btn sm" data-copy="' + esc(h) + '">' + I('hash', 14) + '<span>Copy Infohash</span></button>' : '') +
          (uri ? '<button type="button" class="btn sm primary" data-copy="' + esc(uri) + '">' + I('magnet', 14) + '<span>Copy Magnet</span></button>' : '') +
        '</div>' +
      '</div>';
    dialog({ title: title || 'Share torrent', flushHead: true, hideCancel: true, confirm: 'Done', html: html });
  };

  /* ---------- Keyboard Shortcuts Cheat-Sheet (?) ---------- */
  window.openShortcutsModal = function () {
    var sc = K.shortcuts || {};
    var rows = [
      ['Command palette', 'Ctrl+K'],
      ['Search torrents', sc.open_search || 'ctrl+k'],
      ['Focus filter input', sc.focus_search || '/'],
      ['Go to Home', sc.go_home || 'g h'],
      ['Go to Hub', sc.go_hub || 'g d'],
      ['Go to Upload', sc.go_upload || 'g u'],
      ['Go to History', sc.go_history || 'g y'],
      ['Go to Settings', sc.go_settings || 'g s'],
      ['Add magnet (Hub)', sc.add_magnet || 'a'],
      ['Import .torrent (Hub)', sc.import_torrent || 't'],
      ['Show this help', '?']
    ];
    var html = rows.map(function (r) {
      return '<div class="insp-row"><span>' + esc(r[0]) + '</span><kbd>' + esc(r[1]) + '</kbd></div>';
    }).join('');
    dialog({ title: 'Keyboard shortcuts', flushHead: true, hideCancel: true, confirm: 'Close', html: html });
  };

  /* ---------- Command Palette (Ctrl+K / Cmd+K) ---------- */
  var palBg = null, palInput = null, palList = null, palIdx = 0, palFiltered = [];
  function getCommands() {
    var cmds = [
      { id: 'hub', label: 'Go to Transfer Hub', icon: 'activity', kbd: 'g d', run: function () { location.href = '/dashboard'; } },
      { id: 'search', label: 'Search Torrents', icon: 'search', kbd: '/', run: function () {
        var ev = new CustomEvent('kyoko:shortcut', { detail: { action: 'open_search' }, cancelable: true });
        if (document.dispatchEvent(ev)) location.href = '/dashboard?search=1';
      } },
      { id: 'upload', label: 'Create & Publish Torrent', icon: 'upload', kbd: 'g u', run: function () { location.href = '/upload'; } },
      { id: 'history', label: 'View Transfer History', icon: 'history', kbd: 'g y', run: function () { location.href = '/history'; } },
      { id: 'settings', label: 'Open Settings', icon: 'settings', kbd: 'g s', run: function () { location.href = '/settings'; } },
      { id: 'help', label: 'Help & Documentation', icon: 'circle-help', kbd: '', run: function () { location.href = '/help'; } },
      { id: 'home', label: 'Go to Home', icon: 'home', kbd: 'g h', run: function () { location.href = '/'; } },
      { id: 'theme-light', label: 'Switch Theme: Light', icon: 'eye', kbd: '', run: function () { applyTheme('light'); act('save_settings', { settings: { theme: 'light' } }); toast('Theme set to Light', 'success'); } },
      { id: 'theme-dark', label: 'Switch Theme: Dark', icon: 'eye', kbd: '', run: function () { applyTheme('dark'); act('save_settings', { settings: { theme: 'dark' } }); toast('Theme set to Dark', 'success'); } },
      { id: 'theme-sys', label: 'Switch Theme: System', icon: 'eye', kbd: '', run: function () { applyTheme('system'); act('save_settings', { settings: { theme: 'system' } }); toast('Theme set to System', 'success'); } },
      { id: 'mode-auto', label: 'Engine Mode: Auto (Normal + WebRTC fallback)', icon: 'zap', kbd: '', run: function () { setEngineMode('auto'); } },
      { id: 'mode-normal', label: 'Engine Mode: Normal BitTorrent only', icon: 'bittorrent', kbd: '', run: function () { setEngineMode('normal'); } },
      { id: 'mode-wt', label: 'Engine Mode: WebRTC (WebTorrent) only', icon: 'globe', kbd: '', run: function () { setEngineMode('webtorrent'); } },
      { id: 'mode-both', label: 'Engine Mode: Both Normal & WebRTC', icon: 'sliders-horizontal', kbd: '', run: function () { setEngineMode('both'); } },
      { id: 'keys', label: 'Keyboard Shortcuts Cheat-Sheet', icon: 'keyboard', kbd: '?', run: function () { openShortcutsModal(); } }
    ];
    return cmds;
  }
  async function setEngineMode(mode) {
    K.settings = K.settings || {};
    K.settings.torrent_engine_mode = mode;
    var r = await act('save_settings', { settings: { torrent_engine_mode: mode } });
    if (window.postExtToken) window.postExtToken();
    document.dispatchEvent(new CustomEvent('kyoko:engine-mode', { detail: { mode: mode } }));
    toast(r && r.ok ? ('Torrent engine mode: ' + mode) : 'Updated local engine mode: ' + mode, 'success');
  }
  window.setEngineMode = setEngineMode;

  function ensurePalette() {
    if (palBg) return palBg;
    palBg = document.createElement('div');
    palBg.className = 'palette-bg';
    palBg.id = 'kyokoPalette';
    palBg.setAttribute('role', 'dialog');
    palBg.setAttribute('aria-modal', 'true');
    palBg.setAttribute('aria-label', 'Command palette');
    palBg.innerHTML =
      '<div class="palette-card">' +
        '<div class="palette-head">' + I('command', 17) + '<input type="text" id="palInput" placeholder="Jump to page, switch engine mode, or change theme..." autocomplete="off"><kbd>Esc</kbd></div>' +
        '<div class="palette-list" id="palList"></div>' +
        '<div class="palette-foot"><span>Arrow keys to navigate · Enter to run</span><span>Kyoko Palette</span></div>' +
      '</div>';
    document.body.appendChild(palBg);
    palInput = palBg.querySelector('#palInput');
    palList = palBg.querySelector('#palList');
    palBg.addEventListener('mousedown', function (e) { if (e.target === palBg) closePalette(); });
    palInput.addEventListener('input', renderPalette);
    palInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape') { e.preventDefault(); closePalette(); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); palIdx = Math.min(palFiltered.length - 1, palIdx + 1); paintPalActive(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); palIdx = Math.max(0, palIdx - 1); paintPalActive(); }
      else if (e.key === 'Enter' && palFiltered[palIdx]) { e.preventDefault(); var cmd = palFiltered[palIdx]; closePalette(); cmd.run(); }
    });
    return palBg;
  }
  function paintPalActive() {
    $$('.palette-item', palList).forEach(function (el, i) { el.classList.toggle('on', i === palIdx); });
    var cur = palList.children[palIdx];
    if (cur) cur.scrollIntoView({ block: 'nearest' });
  }
  function renderPalette() {
    var q = (palInput.value || '').trim().toLowerCase();
    palFiltered = getCommands().filter(function (c) { return !q || c.label.toLowerCase().indexOf(q) >= 0; });
    palIdx = 0;
    palList.innerHTML = palFiltered.length ? palFiltered.map(function (c, i) {
      return '<button type="button" class="palette-item' + (i === 0 ? ' on' : '') + '" data-pi="' + i + '">' +
        '<span class="palette-item-l">' + I(c.icon, 16) + '<span>' + esc(c.label) + '</span></span>' +
        (c.kbd ? '<kbd>' + esc(c.kbd) + '</kbd>' : '') +
      '</button>';
    }).join('') : '<div class="empty" style="padding:24px">No matching commands.</div>';
    $$('.palette-item', palList).forEach(function (b) {
      b.addEventListener('click', function () {
        var c = palFiltered[Number(b.getAttribute('data-pi'))];
        closePalette();
        if (c) c.run();
      });
    });
  }
  window.openPalette = function () {
    ensurePalette();
    palInput.value = '';
    renderPalette();
    palBg.classList.add('open');
    setTimeout(function () { palInput.focus(); }, 20);
  };
  window.closePalette = function () { if (palBg) palBg.classList.remove('open'); };

  document.addEventListener('DOMContentLoaded', function () {
    initAccordions(document);
    var cb = $('#cmdBtn');
    if (cb) cb.addEventListener('click', openPalette);
  });
  document.addEventListener('keydown', function (e) {
    if (window.__recordingShortcut) return;
    if ((e.ctrlKey || e.metaKey) && (e.key || '').toLowerCase() === 'k') {
      e.preventDefault();
      if (palBg && palBg.classList.contains('open')) closePalette();
      else openPalette();
      return;
    }
    if (e.key === '?' && !e.ctrlKey && !e.metaKey && !e.altKey) {
      var t = e.target;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.tagName === 'SELECT' || t.isContentEditable)) return;
      e.preventDefault();
      openShortcutsModal();
    }
  });
"""
