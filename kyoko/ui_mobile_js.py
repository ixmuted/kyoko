# kyoko/ui_mobile_js.py — Phone controller: back-button aware layers (drawer, add sheet, settings detail),
# edge-swipe drawer, add-transfer bottom sheet, top-bar proxy buttons, dock badge, card tap-to-inspect,
# on-screen keyboard offset, and the Claude-style Settings drill-down with a back arrow in the bar.

MOBILE_UI_JS = r"""
  var mqPhone = window.matchMedia('(max-width: 899px)');
  function isPhone() { return mqPhone.matches; }

  /* ---------- Layers: Android back closes the top-most sheet / drawer / detail before leaving the page ---------- */
  var layers = [], skipPops = 0;
  function pushLayer(id, close) {
    if (layers.some(function (l) { return l.id === id; })) return;
    try { history.pushState({ kl: id }, ''); layers.push({ id: id, close: close }); } catch (e) {}
  }
  function popLayer(id) {
    var i = -1;
    layers.forEach(function (l, n) { if (l.id === id) i = n; });
    if (i < 0) return;
    layers.splice(i, 1);
    if (history.state && history.state.kl === id) { skipPops++; history.back(); }
  }
  window.addEventListener('popstate', function () {
    if (skipPops > 0) { skipPops--; return; }
    var l = layers.pop();
    if (l) l.close(true);
  });

  /* ---------- Modern Collapsible Recents Search ---------- */
  function initRecentSearchToggle() {
    var btn = $('#sbRecentSearchBtn'), wrap = $('#sbRecentSearchWrap'), inp = $('#sbRecentSearch'), clr = $('#sbRecentSearchClear');
    if (!btn || !wrap) return;
    function syncClr() { if (clr && inp) clr.hidden = !inp.value; }
    function setOpen(open) {
      wrap.setAttribute('data-open', open ? 'true' : 'false');
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
      syncClr();
      if (open && inp && window.safeFocus) setTimeout(function () { safeFocus(inp); }, 60);
    }
    btn.addEventListener('click', function () {
      var isOpen = wrap.getAttribute('data-open') === 'true';
      if (isOpen && inp && inp.value) {
        inp.value = '';
        inp.dispatchEvent(new Event('input', { bubbles: true }));
      }
      setOpen(!isOpen);
    });
    if (clr && inp) {
      clr.addEventListener('click', function () {
        inp.value = '';
        inp.dispatchEvent(new Event('input', { bubbles: true }));
        syncClr();
        if (window.safeFocus) safeFocus(inp);
      });
    }
    if (inp) {
      inp.addEventListener('input', syncClr);
      inp.addEventListener('focus', function () { setOpen(true); });
      inp.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') {
          inp.value = '';
          inp.dispatchEvent(new Event('input', { bubbles: true }));
          syncClr();
          setOpen(false);
          btn.focus();
        }
      });
      syncClr();
    }
  }

  /* ---------- Shared menus: custom dropdowns (.ky-dd) and kebab popovers (.ky-kebab) ---------- */
  var menuHideTimer = null;
  function closeAllMenus(fromPop, exceptEl) {
    var any = false;
    $$('.ky-dd.is-open, .ky-kebab.is-open').forEach(function (el) {
      if (exceptEl && el === exceptEl) return;
      any = true;
      el.classList.remove('is-open');
      var btn = el.querySelector('[aria-expanded]');
      if (btn) btn.setAttribute('aria-expanded', 'false');
      var menu = el.querySelector('.ky-dd-menu, .ky-kebab-menu');
      if (menu) setTimeout(function () { if (!el.classList.contains('is-open')) menu.hidden = true; }, 210);
    });
    if (any && !exceptEl && !fromPop) popLayer('menu');
  }
  function openMenu(wrap, trigger) {
    var menu = wrap.querySelector('.ky-dd-menu, .ky-kebab-menu');
    if (!menu) return;
    closeAllMenus(true, wrap);
    menu.hidden = false;
    void menu.offsetWidth; /* flush so the scale/opacity transition animates */
    wrap.classList.add('is-open');
    trigger.setAttribute('aria-expanded', 'true');
    pushLayer('menu', function () { closeAllMenus(true); });
  }
  function initMenus() {
    document.addEventListener('click', function (e) {
      var trigger = e.target.closest('.ky-dd-trigger, .ky-kebab-trigger');
      if (trigger) {
        var wrap = trigger.closest('.ky-dd, .ky-kebab');
        if (!wrap) return;
        e.preventDefault();
        if (wrap.classList.contains('is-open')) closeAllMenus(false); else openMenu(wrap, trigger);
        return;
      }
      var inMenu = e.target.closest('.ky-dd-menu, .ky-kebab-menu');
      if (inMenu) {
        if (e.target.closest('.ky-dd-opt, .ky-kebab-item')) setTimeout(function () { closeAllMenus(false); }, 30);
        return;
      }
      if (document.querySelector('.ky-dd.is-open, .ky-kebab.is-open')) closeAllMenus(false);
    });
    window.__escStack.push(function () {
      if (document.querySelector('.ky-dd.is-open, .ky-kebab.is-open')) { closeAllMenus(false); return true; }
      return false;
    });
  }

  /* ---------- Bottom sheets: 1:1 finger-tracking drag, dismiss on a 110px pull or a downward flick ---------- */
  var animTimer = null;
  function markAnimating(ms) {
    window.KYOKO_ANIMATING = true;
    clearTimeout(animTimer);
    animTimer = setTimeout(function () { window.KYOKO_ANIMATING = false; }, ms || 340);
  }
  /* Transient GPU layer promotion: promoted only while the sheet moves, released right after (no idle VRAM cost) */
  function promoteSheet(el, ms) {
    if (!el) return;
    markAnimating(ms);
    el.style.willChange = 'transform';
    setTimeout(function () { el.style.willChange = 'auto'; }, (ms || 340) + 60);
  }
  function attachSheetDrag(sheetEl, handleEl, onClose) {
    if (!sheetEl || !handleEl || sheetEl.dataset.dragWired) return;
    sheetEl.dataset.dragWired = '1';
    var startY = 0, currentY = 0, startTime = 0, dragging = false;
    handleEl.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 1) return;
      if (e.target.closest('button, a, input, [role="menuitem"]')) return;
      startY = currentY = e.touches[0].clientY;
      startTime = Date.now();
      dragging = true;
      window.KYOKO_ANIMATING = true;
      sheetEl.style.willChange = 'transform';
      sheetEl.setAttribute('data-dragging', 'true');
    }, { passive: true });
    handleEl.addEventListener('touchmove', function (e) {
      if (!dragging) return;
      currentY = e.touches[0].clientY;
      var dy = currentY - startY;
      if (dy < 0) dy = dy * 0.18;
      sheetEl.style.transform = 'translate3d(0, ' + Math.round(dy) + 'px, 0)';
    }, { passive: true });
    function finish() {
      if (!dragging) return;
      dragging = false;
      sheetEl.removeAttribute('data-dragging');
      var dy = currentY - startY, dt = Math.max(1, Date.now() - startTime), v = dy / dt;
      sheetEl.style.transform = '';
      markAnimating(340);
      setTimeout(function () { sheetEl.style.willChange = 'auto'; }, 400);
      if (dy > 110 || (dy > 36 && v > 0.55)) { if (typeof onClose === 'function') onClose(); }
    }
    handleEl.addEventListener('touchend', finish, { passive: true });
    handleEl.addEventListener('touchcancel', finish, { passive: true });
  }
  window.KYOKO_UI = window.KYOKO_UI || {};
  window.KYOKO_UI.attachSheetDrag = attachSheetDrag;
  window.KYOKO_UI.promoteSheet = promoteSheet;
  window.KYOKO_UI.closeAllMenus = function () { closeAllMenus(false); };
  window.KYOKO_UI.pushLayer = pushLayer;
  window.KYOKO_UI.popLayer = popLayer;
  window.KYOKO_UI.isPhone = isPhone;

  /* ---------- Upload: create-torrent bottom sheet (phones) / centred modal (desktop) ---------- */
  function initCreateSheet() {
    var sheet = $('#createTorrentSheet'), scrim = $('#createTorrentScrim');
    if (!sheet || !scrim) return;
    function open() {
      sheet.classList.add('is-open'); sheet.setAttribute('aria-hidden', 'false');
      scrim.setAttribute('data-open', 'true'); scrim.setAttribute('aria-hidden', 'false');
      if (isPhone()) { promoteSheet(sheet, 360); pushLayer('createsheet', function () { close(true); }); }
    }
    function close(fromPop) {
      if (!sheet.classList.contains('is-open')) return;
      if (isPhone()) promoteSheet(sheet, 360);
      sheet.classList.remove('is-open'); sheet.setAttribute('aria-hidden', 'true');
      scrim.setAttribute('data-open', 'false'); scrim.setAttribute('aria-hidden', 'true');
      sheet.style.transform = '';
      if (fromPop !== true && isPhone()) popLayer('createsheet');
    }
    document.addEventListener('click', function (e) {
      if (e.target.closest('#mbCreateTorrent, #btnCreateTorrent')) { e.preventDefault(); open(); }
      else if (e.target.closest('#createClose') || e.target === scrim) close();
    });
    window.__escStack.push(function () { if (sheet.classList.contains('is-open')) { close(); return true; } return false; });
    attachSheetDrag(sheet, $('#createDragZone'), close);
    attachSheetDrag(sheet, $('#createHead'), close);
    window.KYOKO_UI.closeCreateSheet = close;
  }

  /* ---------- Settings: top-bar search button reveals the search field and focuses it ---------- */
  function initSettingsSearch() {
    var btn = $('#mbSetSearch'), inp = $('#settingsSearchInput');
    if (!btn || !inp) return;
    btn.addEventListener('click', function () {
      var open = !document.body.classList.contains('set-search-open');
      document.body.classList.toggle('set-search-open', open);
      if (open) setTimeout(function () { try { inp.focus(); } catch (e) {} }, 40);
    });
  }

  /* ---------- Docs pages: circular back button (history when same-origin, else Settings) ---------- */
  function initDocBack() {
    var b = $('#docBackBtn');
    if (!b) return;
    b.addEventListener('click', function () {
      var same = false;
      try { same = !!document.referrer && new URL(document.referrer).origin === location.origin; } catch (e) {}
      if (same && history.length > 1) history.back(); else location.href = '/settings';
    });
  }

  /* ---------- Add transfer: bottom sheet on phones ---------- */
  function initAddSheet() {
    var form = $('#addForm'), input = $('#magnetInput'), body = document.body;
    function isOpen() { return body.classList.contains('add-sheet-open'); }
    function close(fromPop) {
      if (!isOpen()) return;
      body.classList.remove('add-sheet-open');
      if (input) input.blur();
      if (!fromPop) popLayer('add');
    }
    function open() {
      if (isOpen()) return;
      body.classList.add('add-sheet-open');
      pushLayer('add', function () { close(true); });
      setTimeout(function () { if (input && window.safeFocus) safeFocus(input); }, 340);
    }
    window.openAddSheet = function () { if (form && isPhone()) { open(); return true; } return false; };
    function intercept(id) {
      var b = $('#' + id);
      if (!b) return;
      b.addEventListener('click', function (e) {
        if (!isPhone()) return;
        e.preventDefault(); e.stopImmediatePropagation();
        if (form) open(); else location.href = '/workstation?new=1';
      }, true);
    }
    ['mbNew'].forEach(intercept);
    if (!form) return;
    var scrim = $('#addScrim'), closeBtn = $('#addClose'), fileIn = $('#torrentFileInput');
    if (scrim) scrim.addEventListener('click', function () { close(); });
    if (closeBtn) closeBtn.addEventListener('click', function () { close(); });
    form.addEventListener('submit', function () { setTimeout(function () { if (input && !input.value.trim()) close(); }, 450); });
    if (fileIn) fileIn.addEventListener('change', function () { setTimeout(close, 350); });
    window.__escStack.push(function () { if (isOpen()) { close(); return true; } return false; });
    if (isPhone() && /[?&]new=1/.test(location.search)) {
      if (history.replaceState) history.replaceState(null, '', location.pathname);
      setTimeout(open, 200);
    }
  }

  /* ---------- Top-bar buttons that trigger the page's own (hidden) controls ---------- */
  function initProxies() {
    $$('[data-proxy]').forEach(function (b) {
      var t = $(b.getAttribute('data-proxy'));
      if (!t) { b.hidden = true; return; }
      b.addEventListener('click', function () { t.click(); });
      function sync() { b.hidden = t.classList.contains('hidden') || t.hidden; }
      sync();
      new MutationObserver(sync).observe(t, { attributes: true, attributeFilter: ['class', 'hidden'] });
    });
  }

  /* ---------- Live badge on the Workstation tab ---------- */
  function initDockBadge() {
    var src = $('#sbActiveCount'), dst = $('#mdockActive');
    if (!src || !dst) return;
    function sync() { dst.textContent = src.textContent; dst.hidden = src.hidden || src.textContent === '0'; }
    new MutationObserver(sync).observe(src, { childList: true, characterData: true, subtree: true, attributes: true });
    sync();
  }

  /* ---------- Tap a transfer card to open its details ---------- */
  function initCardTap() {
    document.addEventListener('click', function (e) {
      if (!isPhone()) return;
      var job = e.target.closest('.app-shell .job');
      if (!job || e.target.closest('button, a, input, label, .job-actions') || job.closest('.selecting')) return;
      var btn = job.querySelector('[data-inspect]');
      if (btn) btn.click();
    });
  }

  /* ---------- On-screen keyboard: lift the sheet and tuck the dock away ---------- */
  function initKeyboard() {
    var vv = window.visualViewport;
    if (!vv) return;
    function sync() {
      var kb = Math.max(0, window.innerHeight - vv.height - vv.offsetTop);
      document.documentElement.style.setProperty('--kb', (kb > 80 ? Math.round(kb) : 0) + 'px');
      document.body.classList.toggle('kb-open', kb > 120);
    }
    vv.addEventListener('resize', sync);
    vv.addEventListener('scroll', sync);
    sync();
  }

  /* ---------- Claude-Style Mobile Settings Drill-Down ---------- */
  function initMobileSettings() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    var body = document.body, title = $('#mbTitle'), back = $('#mbBack');
    var rootTitle = title ? (title.getAttribute('data-root-title') || 'Settings') : 'Settings';
    function paneTitle() {
      var t = document.querySelector('.set-section:not([hidden]) .set-section-title');
      return t ? t.textContent.trim() : rootTitle;
    }
    function enterList(fromPop) {
      body.classList.add('mobile-set-list');
      body.classList.remove('mobile-set-detail');
      if (title) title.textContent = rootTitle;
      if (!fromPop) popLayer('set');
      setTimeout(function () {
        if (history.replaceState && location.hash && body.classList.contains('mobile-set-list')) history.replaceState(history.state, '', location.pathname);
      }, 90);
      window.scrollTo({ top: 0 });
      var main = $('#mainContent'); if (main) main.scrollTop = 0;
    }
    function enterDetail(push) {
      body.classList.remove('mobile-set-list');
      body.classList.add('mobile-set-detail');
      if (title) title.textContent = paneTitle();
      if (push) pushLayer('set', function () { enterList(true); });
      var main = $('#mainContent'); if (main) main.scrollTop = 0;
    }
    function syncViewport() {
      if (!isPhone()) {
        body.classList.remove('mobile-set-list', 'mobile-set-detail');
        if (title) title.textContent = rootTitle;
        return;
      }
      if (location.hash && location.hash.length > 1) enterDetail(false);
      else if (!body.classList.contains('mobile-set-detail')) enterList(true);
    }
    document.addEventListener('click', function (e) {
      if (!isPhone() || body.classList.contains('mobile-set-detail')) return;
      if (e.target.closest('[data-cat-btn]') || e.target.closest('.spop-row')) setTimeout(function () { enterDetail(true); }, 10);
    });
    if (back) back.addEventListener('click', function () { enterList(false); });
    window.addEventListener('hashchange', function () {
      if (isPhone() && location.hash && location.hash.length > 1) enterDetail(false);
    });
    window.__escStack.push(function () { if (isPhone() && body.classList.contains('mobile-set-detail')) { enterList(false); return true; } return false; });
    if (mqPhone.addEventListener) mqPhone.addEventListener('change', syncViewport);
    else if (mqPhone.addListener) mqPhone.addListener(syncViewport);
    syncViewport();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initRecentSearchToggle();
    initMenus();
    initDocBack();
    initCreateSheet();
    initSettingsSearch();
    initAddSheet();
    initProxies();
    initDockBadge();
    initCardTap();
    initKeyboard();
    initMobileSettings();
  });
"""
