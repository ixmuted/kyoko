# kyoko/ui_mobile_js.py — Phone & unified UI controller: back-button aware layers,
# 60fps draggable bottom-sheet physics, Claude custom dropdowns & kebab popovers,
# add-transfer sheet, top-bar proxies, card tap-to-inspect, keyboard offset, and Settings drill-down.

MOBILE_UI_JS = r"""
  var mqPhone = window.matchMedia('(max-width: 899px)');
  function isPhone() { return mqPhone.matches; }

  /* ---------- Layers: Android back closes the top-most sheet / menu / detail before leaving ---------- */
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

  /* ---------- 60fps Transient-GPU Bottom Sheet Animation & Drag-to-Dismiss Engine ---------- */
  window.KYOKO_ANIMATING = false;
  function animateSheet(sheetEl, open, scrimEl) {
    if (!sheetEl) return;
    window.KYOKO_ANIMATING = true;
    sheetEl.style.willChange = 'transform';
    if (scrimEl) {
      if (open) { scrimEl.hidden = false; void scrimEl.offsetWidth; scrimEl.classList.add('is-open'); }
      else { scrimEl.classList.remove('is-open'); }
    }
    if (open) {
      sheetEl.hidden = false;
      requestAnimationFrame(function () {
        requestAnimationFrame(function () { sheetEl.classList.add('is-open'); });
      });
    } else {
      sheetEl.classList.remove('is-open');
    }
    var settled = false;
    function done() {
      if (settled) return;
      settled = true;
      sheetEl.style.willChange = 'auto';
      window.KYOKO_ANIMATING = false;
      if (!open && !sheetEl.classList.contains('is-open')) {
        sheetEl.hidden = true;
        if (scrimEl) scrimEl.hidden = true;
      }
      sheetEl.removeEventListener('transitionend', onEnd);
    }
    function onEnd(e) { if (e.target === sheetEl) done(); }
    sheetEl.addEventListener('transitionend', onEnd);
    setTimeout(done, 380);
  }

  function attachSheetDrag(sheetEl, handleEl, onClose) {
    if (!sheetEl || !handleEl || sheetEl.dataset.dragWired) return;
    sheetEl.dataset.dragWired = '1';
    var startY = 0, currentY = 0, startTime = 0, dragging = false;
    handleEl.addEventListener('touchstart', function (e) {
      if (!isPhone() || e.touches.length !== 1) return;
      if (e.target.closest('button, a, input, [role="menuitem"], [role="option"]')) return;
      startY = e.touches[0].clientY; currentY = startY; startTime = Date.now();
      dragging = true; window.KYOKO_ANIMATING = true;
      sheetEl.setAttribute('data-dragging', 'true');
      sheetEl.style.willChange = 'transform';
    }, { passive: true });
    handleEl.addEventListener('touchmove', function (e) {
      if (!dragging) return;
      currentY = e.touches[0].clientY;
      var dy = currentY - startY;
      if (dy < 0) dy = dy * 0.18;
      sheetEl.style.transform = 'translate3d(0, ' + Math.round(dy) + 'px, 0)';
    }, { passive: true });
    function finishDrag() {
      if (!dragging) return;
      dragging = false;
      sheetEl.removeAttribute('data-dragging');
      sheetEl.style.willChange = 'auto';
      window.KYOKO_ANIMATING = false;
      var dy = currentY - startY;
      var dt = Math.max(1, Date.now() - startTime);
      var velocity = dy / dt;
      sheetEl.style.transform = '';
      if (dy > 110 || (dy > 36 && velocity > 0.55)) {
        if (typeof onClose === 'function') onClose();
      }
    }
    handleEl.addEventListener('touchend', finishDrag, { passive: true });
    handleEl.addEventListener('touchcancel', finishDrag, { passive: true });
  }

  /* ---------- Claude Custom Dropdowns & Top-Right Kebab Popovers ---------- */
  function closeAllMenus(exceptEl) {
    var closedAny = false;
    $$('.ky-dd.is-open, .ky-kebab.is-open').forEach(function (el) {
      if (exceptEl && el === exceptEl) return;
      el.classList.remove('is-open');
      closedAny = true;
      var btn = el.querySelector('[aria-expanded]');
      if (btn) btn.setAttribute('aria-expanded', 'false');
      var menu = el.querySelector('.ky-dd-menu, .ky-kebab-menu');
      if (menu) setTimeout(function () { if (!el.classList.contains('is-open')) menu.hidden = true; }, 210);
    });
    if (closedAny && !exceptEl) popLayer('menu');
  }

  function initMenus() {
    document.addEventListener('click', function (e) {
      var trigger = e.target.closest('.ky-dd-trigger, .ky-kebab-trigger');
      if (trigger) {
        e.preventDefault(); e.stopPropagation();
        var wrap = trigger.closest('.ky-dd, .ky-kebab');
        if (!wrap) return;
        var willOpen = !wrap.classList.contains('is-open');
        closeAllMenus(willOpen ? wrap : null);
        if (willOpen) {
          var menu = wrap.querySelector('.ky-dd-menu, .ky-kebab-menu');
          if (menu) menu.hidden = false;
          void wrap.offsetWidth;
          wrap.classList.add('is-open');
          trigger.setAttribute('aria-expanded', 'true');
          pushLayer('menu', function () { closeAllMenus(); });
        } else {
          closeAllMenus();
        }
        return;
      }
      if (!e.target.closest('.ky-dd-menu, .ky-kebab-menu')) closeAllMenus();
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeAllMenus(); });
  }

  window.KYOKO_UI = {
    pushLayer: pushLayer,
    popLayer: popLayer,
    animateSheet: animateSheet,
    attachSheetDrag: attachSheetDrag,
    closeAllMenus: closeAllMenus
  };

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
      setTimeout(function () { if (input && window.safeFocus) safeFocus(input); }, 320);
    }
    window.openAddSheet = function () { if (form && isPhone()) { open(); return true; } return false; };
    var mbNew = $('#mbNew');
    if (mbNew) {
      mbNew.addEventListener('click', function (e) {
        if (!isPhone()) return;
        e.preventDefault(); e.stopImmediatePropagation();
        if (form) open(); else location.href = '/workstation?new=1';
      }, true);
    }
    if (!form) return;
    var scrim = $('#addScrim'), closeBtn = $('#addClose'), fileIn = $('#torrentFileInput');
    if (scrim) scrim.addEventListener('click', function () { close(); });
    if (closeBtn) closeBtn.addEventListener('click', function () { close(); });
    var head = form.querySelector('.sheet-head');
    if (head) attachSheetDrag(form, head, function () { close(); });
    form.addEventListener('submit', function () { setTimeout(function () { if (input && !input.value.trim()) close(); }, 450); });
    if (fileIn) fileIn.addEventListener('change', function () { setTimeout(close, 350); });
    window.__escStack.push(function () { if (isOpen()) { close(); return true; } return false; });
    if (isPhone() && /[?&]new=1/.test(location.search)) {
      if (history.replaceState) history.replaceState(null, '', location.pathname);
      setTimeout(open, 200);
    }
  }

  /* ---------- Top-bar proxy buttons ---------- */
  function initProxies() {
    $$('[data-proxy]').forEach(function (b) {
      var t = $(b.getAttribute('data-proxy'));
      if (!t) { b.hidden = true; return; }
      b.addEventListener('click', function () {
        if (t.tagName === 'INPUT') { t.focus(); t.scrollIntoView({ behavior: 'smooth', block: 'center' }); }
        else t.click();
      });
      function sync() { b.hidden = t.classList.contains('hidden') || t.hidden; }
      sync();
      new MutationObserver(sync).observe(t, { attributes: true, attributeFilter: ['class', 'hidden'] });
    });
  }

  /* ---------- Tap a transfer card to open its details ---------- */
  function initCardTap() {
    document.addEventListener('click', function (e) {
      if (!isPhone()) return;
      var job = e.target.closest('.app-shell .job');
      if (!job || e.target.closest('button, a, input, label, .job-actions') || job.closest('.selecting') || document.body.classList.contains('history-selecting')) return;
      var btn = job.querySelector('[data-inspect]');
      if (btn) btn.click();
    });
  }

  /* ---------- On-screen keyboard: lift sheet & tuck dock ---------- */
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

  /* ---------- Docs Back Button ---------- */
  function initDocBack() {
    var btn = $('#docBackBtn');
    if (!btn) return;
    btn.addEventListener('click', function () {
      try {
        if (document.referrer && new URL(document.referrer).origin === location.origin) { history.back(); return; }
      } catch (e) {}
      location.href = '/settings';
    });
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
    initMenus();
    initAddSheet();
    initProxies();
    initCardTap();
    initKeyboard();
    initDocBack();
    initMobileSettings();
  });
"""
