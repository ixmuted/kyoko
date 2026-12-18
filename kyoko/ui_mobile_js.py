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

  /* ---------- Drawer: swipe from the left edge to open, swipe left or press Back to close ---------- */
  function initDrawer() {
    var shell = $('#appShell');
    if (!shell) return;
    function isOpen() { return shell.getAttribute('data-mobile-sidebar') === 'open'; }
    function setOpen(v) { if (window.toggleSidebar) window.toggleSidebar(!!v); }
    var sx = 0, sy = 0, mode = '';
    document.addEventListener('touchstart', function (e) {
      mode = '';
      if (!isPhone() || !e.touches || e.touches.length !== 1) return;
      sx = e.touches[0].clientX; sy = e.touches[0].clientY;
      if (isOpen()) mode = 'close';
      else if (sx <= 20 && !document.body.classList.contains('add-sheet-open')) mode = 'open';
    }, { passive: true });
    document.addEventListener('touchend', function (e) {
      if (!mode || !e.changedTouches || !e.changedTouches.length) return;
      var dx = e.changedTouches[0].clientX - sx, dy = Math.abs(e.changedTouches[0].clientY - sy);
      if (mode === 'open' && dx > 64 && dy < 56) setOpen(true);
      else if (mode === 'close' && dx < -56 && dy < 70) setOpen(false);
      mode = '';
    }, { passive: true });
    new MutationObserver(function () {
      if (isOpen()) pushLayer('drawer', function () { setOpen(false); });
      else popLayer('drawer');
    }).observe(shell, { attributes: true, attributeFilter: ['data-mobile-sidebar'] });
    shell.addEventListener('click', function (e) {
      if (isPhone() && isOpen() && e.target.closest('.sb-recent-item, .sb-more .sb-item, .sb-view-all, #sbStatusLink, .sb-mobile-settings-btn')) setOpen(false);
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
        if (window.toggleSidebar) window.toggleSidebar(false);
        if (form) open(); else location.href = '/workstation?new=1';
      }, true);
    }
    ['mbNew', 'sbNewFab', 'sbNewTransfer'].forEach(intercept);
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
    initDrawer();
    initAddSheet();
    initProxies();
    initDockBadge();
    initCardTap();
    initKeyboard();
    initMobileSettings();
  });
"""
