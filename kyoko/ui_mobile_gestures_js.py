# kyoko/ui_mobile_gestures_js.py — Mobile tactile gestures & micro-interactions:
# 1. Scroll-safe press-and-hold (420ms) multi-select with progressive press state, haptic pulse & spring pop
# 2. Tap-to-expand Download folder path (.dir-display) without overclipping
# 3. Scroll-aware top bar hairline (.mobile-bar.is-scrolled)
# 4. Settings back-slide transition class for smooth root return

MOBILE_GESTURES_JS = r"""
  /* ---------- Long-press (press & hold) multi-select on Workstation, Library & Upload ---------- */
  function initLongPressSelect() {
    var HOLD_MS = 420, PRESS_MS = 110, MOVE_SLOP = 10;
    var holdTimer = null, pressTimer = null, activeCard = null;
    var startX = 0, startY = 0, triggered = false, suppressClickUntil = 0;

    function clearHold() {
      clearTimeout(holdTimer); holdTimer = null;
      clearTimeout(pressTimer); pressTimer = null;
      if (activeCard) {
        activeCard.classList.remove('is-pressing');
        activeCard = null;
      }
    }

    function cardId(card) {
      if (!card || !card.dataset) return '';
      return card.dataset.id || card.dataset.hid || card.dataset.uid || '';
    }

    document.addEventListener('pointerdown', function (e) {
      if (!isPhone()) return;
      if (e.pointerType === 'mouse' && e.button !== 0) return;
      var card = e.target && e.target.closest ? e.target.closest('.app-shell .job') : null;
      if (!card) return;
      if (card.closest('.selecting')) return;
      if (e.target.closest('button, a, input, label, .job-actions, .menu-pop')) return;
      var id = cardId(card);
      if (!id || typeof window.__kyEnterSelect !== 'function') return;

      clearHold();
      activeCard = card;
      startX = e.clientX;
      startY = e.clientY;
      triggered = false;

      pressTimer = setTimeout(function () {
        if (activeCard) activeCard.classList.add('is-pressing');
      }, PRESS_MS);

      holdTimer = setTimeout(function () {
        if (!activeCard) return;
        var targetId = cardId(activeCard);
        var heldCard = activeCard;
        clearHold();
        triggered = true;
        suppressClickUntil = Date.now() + 450;
        window.__kyEnterSelect(targetId);
        if (typeof pushLayer === 'function' && typeof window.__kyExitSelect === 'function') {
          pushLayer('select', function () { window.__kyExitSelect(); });
        }
        requestAnimationFrame(function () {
          var selAttr = heldCard.dataset.id ? '[data-id="' + targetId + '"]'
            : (heldCard.dataset.hid ? '[data-hid="' + targetId + '"]' : '[data-uid="' + targetId + '"]');
          var fresh = document.querySelector('.app-shell .job' + selAttr);
          if (fresh) {
            fresh.classList.add('is-lp-pop');
            setTimeout(function () { fresh.classList.remove('is-lp-pop'); }, 320);
          }
        });
      }, HOLD_MS);
    }, { passive: true });

    document.addEventListener('pointermove', function (e) {
      if (!activeCard) return;
      if (Math.abs(e.clientX - startX) > MOVE_SLOP || Math.abs(e.clientY - startY) > MOVE_SLOP) {
        clearHold();
      }
    }, { passive: true });

    function endHold() {
      var wasTriggered = triggered;
      clearHold();
      if (wasTriggered) {
        suppressClickUntil = Date.now() + 220;
        setTimeout(function () { triggered = false; }, 240);
      }
    }

    document.addEventListener('pointerup', endHold, { passive: true });
    document.addEventListener('pointercancel', endHold, { passive: true });

    /* Suppress synthetic click immediately following a long-press activation */
    document.addEventListener('click', function (e) {
      if (triggered && Date.now() < suppressClickUntil) {
        triggered = false;
        suppressClickUntil = 0;
        e.preventDefault();
        e.stopPropagation();
        e.stopImmediatePropagation();
      } else {
        triggered = false;
      }
    }, true);

    /* Prevent native Android copy/paste context menu everywhere except input boxes */
    document.addEventListener('contextmenu', function (e) {
      if (!isPhone()) return;
      if (e.target && e.target.closest && e.target.closest('input, textarea, [contenteditable="true"], .selectable')) return;
      e.preventDefault();
    });
  }

  /* ---------- Tap-to-expand Download folder path (.dir-display) ---------- */
  function initDirExpand() {
    document.addEventListener('click', function (e) {
      if (!isPhone()) return;
      var disp = e.target && e.target.closest ? e.target.closest('.dir-display') : null;
      if (!disp) return;
      disp.classList.toggle('is-expanded');
    });
  }

  /* ---------- Scroll-aware top bar hairline & Settings back-slide ---------- */
  function initScrollHairline() {
    var scroller = $('#mSheetScroll'), bar = $('#mobileBar');
    if (!scroller || !bar) return;
    var ticking = false;
    function sync() {
      ticking = false;
      if (!isPhone()) { bar.classList.remove('is-scrolled'); return; }
      bar.classList.toggle('is-scrolled', (scroller.scrollTop || 0) > 8);
    }
    scroller.addEventListener('scroll', function () {
      if (!ticking) { ticking = true; requestAnimationFrame(sync); }
    }, { passive: true });
    sync();
  }

  function initSettingsBackMotion() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    var back = $('#mbBack');
    if (!back) return;
    back.addEventListener('click', function () {
      document.body.classList.add('is-back-nav');
      setTimeout(function () { document.body.classList.remove('is-back-nav'); }, 300);
    }, true);
  }

  function initClearHistoryState() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    var btn = document.querySelector('[data-do="clearHistory"]');
    if (!btn || typeof window.act !== 'function') return;
    btn.disabled = true;
    window.act('get_history', { page: 1, page_size: 1 }).then(function (r) {
      var n = (r && (r.total || (r.items && r.items.length))) || 0;
      btn.disabled = n === 0;
    }).catch(function () {});
  }

  /* ---------- Settings scroll lock (Desktop & Mobile root when nothing overflows) ---------- */
  function syncMobileSettingsScrollLock() {
    var sc = $('#mSheetScroll');
    if (!sc) return;
    if (!isPhone() || document.body.getAttribute('data-page') !== 'settings' || !document.body.classList.contains('mobile-set-list')) {
      sc.classList.remove('no-scroll');
      return;
    }
    sc.classList.remove('no-scroll');
    sc.classList.toggle('no-scroll', sc.scrollHeight <= sc.clientHeight + 2);
  }
  window.syncMobileSettingsScrollLock = syncMobileSettingsScrollLock;
  function syncDesktopScrollLock() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    if (isPhone()) { syncMobileSettingsScrollLock(); return; }
    var pane = document.querySelector('.page.settings-page .set-pane');
    var rail = document.querySelector('.page.settings-page .set-rail');
    if (pane) pane.classList.toggle('no-scroll', pane.scrollHeight <= pane.clientHeight + 2);
    if (rail) rail.classList.toggle('can-scroll', rail.scrollHeight > rail.clientHeight + 2);
  }
  function initDesktopScrollLock() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    window.addEventListener('resize', syncDesktopScrollLock, { passive: true });
    document.addEventListener('click', function (e) {
      if (e.target && e.target.closest && e.target.closest('[data-cat-btn], #modeBtn, #catAdd, #srcAdd, #mbBack, #mbSetSearch')) {
        requestAnimationFrame(syncDesktopScrollLock);
      }
    });
    requestAnimationFrame(syncDesktopScrollLock);
    setTimeout(syncDesktopScrollLock, 250);
  }

  document.addEventListener('DOMContentLoaded', function () {
    initLongPressSelect();
    initDirExpand();
    initClearHistoryState();
    initDesktopScrollLock();
  });
"""
