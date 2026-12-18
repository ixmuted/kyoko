# kyoko/ui_mobile_js.py — Mobile UI controller: collapsible Recents filter, swipe-to-close drawer,
# and Claude-style Settings category drill-down on narrow screens.

MOBILE_UI_JS = r"""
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

  /* ---------- Smooth Touch Swipe-to-Close for Mobile Sidebar ---------- */
  function initDrawerSwipe() {
    var sb = $('#appSidebar'), shell = $('#appShell');
    if (!sb || !shell) return;
    var sx = 0, sy = 0, tracking = false;
    sb.addEventListener('touchstart', function (e) {
      var isOpen = shell.classList.contains('mobile-open') || shell.getAttribute('data-mobile-sidebar') === 'open';
      if (!isOpen || !e.touches || !e.touches.length) return;
      sx = e.touches[0].clientX;
      sy = e.touches[0].clientY;
      tracking = true;
    }, { passive: true });
    sb.addEventListener('touchend', function (e) {
      if (!tracking || !e.changedTouches || !e.changedTouches.length) return;
      tracking = false;
      var dx = e.changedTouches[0].clientX - sx;
      var dy = Math.abs(e.changedTouches[0].clientY - sy);
      if (dx < -50 && dy < 80) {
        if (window.toggleSidebar) window.toggleSidebar(false);
        else {
          shell.classList.remove('mobile-open');
          shell.setAttribute('data-mobile-sidebar', 'closed');
          document.body.classList.remove('nav-open');
        }
      }
    }, { passive: true });
  }

  /* ---------- Claude-Style Mobile Settings Drill-Down ---------- */
  function initMobileSettings() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    var backBtn = $('#setMobileBackBtn');
    var mq = window.matchMedia('(max-width: 820px)');

    function enterList() {
      document.body.classList.add('mobile-set-list');
      document.body.classList.remove('mobile-set-detail');
      if (history.replaceState && location.hash) history.replaceState(null, '', location.pathname);
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    function enterDetail() {
      document.body.classList.remove('mobile-set-list');
      document.body.classList.add('mobile-set-detail');
      window.scrollTo({ top: 0, behavior: 'smooth' });
    }
    function syncViewport() {
      if (!mq.matches) {
        document.body.classList.remove('mobile-set-list', 'mobile-set-detail');
        return;
      }
      var hasHash = !!(location.hash && location.hash.length > 1);
      if (hasHash) enterDetail();
      else if (!document.body.classList.contains('mobile-set-detail')) enterList();
    }

    document.addEventListener('click', function (e) {
      if (!mq.matches) return;
      if (e.target.closest('[data-cat-btn]') || e.target.closest('.spop-row')) {
        setTimeout(enterDetail, 10);
      }
    });
    if (backBtn) backBtn.addEventListener('click', enterList);
    window.addEventListener('hashchange', function () {
      if (mq.matches && location.hash && location.hash.length > 1) enterDetail();
    });
    if (mq.addEventListener) mq.addEventListener('change', syncViewport);
    else if (mq.addListener) mq.addListener(syncViewport);
    syncViewport();
  }

  document.addEventListener('DOMContentLoaded', function () {
    initRecentSearchToggle();
    initDrawerSwipe();
    initMobileSettings();
  });
"""
