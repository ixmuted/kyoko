# kyoko/ui_mobile_sheet_js.py — 3-mode snap sheet & drag-to-dismiss physics.

MOBILE_SHEET_JS = r"""
  function attachSnapSheet(sheetEl, handleEls, bodyEl, opts) {
    if (!sheetEl || sheetEl.__snapCtrl) return sheetEl && sheetEl.__snapCtrl;
    opts = opts || {};
    var mode = 'closed';
    var dragging = false, startY = 0, startOffset = 0, curOffset = 0, lastY = 0, lastT = 0, prevY = 0, prevT = 0, rafId = 0;

    function getVh() {
      return Math.round((window.visualViewport && window.visualViewport.height) || window.innerHeight || 720);
    }
    function offsets() {
      var vh = getVh();
      return {
        full: 0,
        large: Math.round(vh * 0.25),
        half: Math.round(vh * 0.45),
        closed: vh
      };
    }
    function applyY(y, instant) {
      curOffset = y;
      if (instant) sheetEl.setAttribute('data-dragging', 'true');
      else sheetEl.removeAttribute('data-dragging');
      sheetEl.style.transform = 'translate3d(0, ' + Math.round(y) + 'px, 0)';
    }
    function snapTo(targetMode, isSnapBetween) {
      var o = offsets();
      mode = targetMode;
      sheetEl.setAttribute('data-snap-mode', targetMode);
      if (isSnapBetween) sheetEl.setAttribute('data-snapping', 'true');
      else sheetEl.removeAttribute('data-snapping');
      promoteSheet(sheetEl, targetMode === 'closed' ? 220 : 400);
      if (targetMode === 'closed') {
        applyY(o.closed, false);
        if (typeof opts.onClose === 'function') opts.onClose();
      } else {
        applyY(o[targetMode] != null ? o[targetMode] : o.half, false);
      }
      setTimeout(function () { sheetEl.removeAttribute('data-snapping'); }, 360);
    }
    function open(initialMode) {
      if (!isPhone()) return;
      var target = initialMode || 'half';
      var o = offsets();
      sheetEl.setAttribute('data-dragging', 'true');
      sheetEl.style.transform = 'translate3d(0, ' + o.closed + 'px, 0)';
      requestAnimationFrame(function () {
        sheetEl.removeAttribute('data-dragging');
        snapTo(target, false);
      });
    }
    function cycleMode() {
      if (mode === 'half') snapTo('large', true);
      else if (mode === 'large') snapTo('full', true);
      else snapTo('half', true);
    }

    function beginDrag(clientY) {
      dragging = true;
      startY = lastY = prevY = clientY;
      lastT = prevT = performance.now();
      var o = offsets();
      startOffset = o[mode] != null ? o[mode] : o.half;
      curOffset = startOffset;
      sheetEl.setAttribute('data-dragging', 'true');
      window.KYOKO_ANIMATING = true;
    }
    function moveDrag(clientY) {
      if (!dragging) return;
      prevY = lastY; prevT = lastT;
      lastY = clientY; lastT = performance.now();
      var o = offsets();
      var next = startOffset + (clientY - startY);
      if (next < 0) next = next * 0.12;
      if (next > o.closed) next = o.closed;
      curOffset = next;
      if (!rafId) {
        rafId = requestAnimationFrame(function () {
          rafId = 0;
          if (dragging) sheetEl.style.transform = 'translate3d(0, ' + Math.round(curOffset) + 'px, 0)';
        });
      }
    }
    function endDrag() {
      if (!dragging) return;
      dragging = false;
      if (rafId) { cancelAnimationFrame(rafId); rafId = 0; }
      sheetEl.removeAttribute('data-dragging');
      var o = offsets();
      var dt = Math.max(8, lastT - prevT);
      var vy = (lastY - prevY) / dt; // px per ms (positive = downward)
      var order = ['full', 'large', 'half', 'closed'];
      var curIdx = order.indexOf(mode);
      if (curIdx < 0) curIdx = 2;

      var vh = getVh();
      var pulled = curOffset - startOffset;
      if (vy < -0.55) {
        snapTo(order[Math.max(0, curIdx - 1)], true);
        return;
      }
      if (mode === 'full' && (vy > 0.55 || pulled > vh * 0.28)) {
        snapTo('closed', false);
        return;
      }
      if (vy > 0.55) {
        snapTo(order[Math.min(order.length - 1, curIdx + 1)], true);
        return;
      }
      // Nearest snap point by position
      if (curOffset > o.half + (o.closed - o.half) * 0.35) {
        snapTo('closed', false);
        return;
      }
      var candidates = ['full', 'large', 'half'];
      var best = 'half', bestDist = Infinity;
      candidates.forEach(function (m) {
        var d = Math.abs(curOffset - o[m]);
        if (d < bestDist) { bestDist = d; best = m; }
      });
      snapTo(best, true);
    }

    (handleEls || []).forEach(function (h) {
      if (!h) return;
      h.addEventListener('pointerdown', function (e) {
        if (!isPhone()) return;
        if (e.target.closest('button, a, input, select, textarea, [role="menuitem"]')) return;
        try { h.setPointerCapture(e.pointerId); } catch (err) {}
        beginDrag(e.clientY);
      });
      h.addEventListener('pointermove', function (e) {
        if (dragging) { e.preventDefault(); moveDrag(e.clientY); }
      });
      h.addEventListener('pointerup', endDrag);
      h.addEventListener('pointercancel', endDrag);
    });

    /* Scroll handoff on sheet body: at Half/Large drag expands first; at Full scroll-top pull collapses */
    if (bodyEl) {
      var bodyStartY = 0, bodyHandoff = false;
      bodyEl.addEventListener('touchstart', function (e) {
        if (!isPhone() || e.touches.length !== 1) return;
        bodyStartY = e.touches[0].clientY;
        bodyHandoff = false;
      }, { passive: true });
      bodyEl.addEventListener('touchmove', function (e) {
        if (!isPhone() || e.touches.length !== 1) return;
        var y = e.touches[0].clientY;
        var dy = y - bodyStartY;
        if (mode !== 'full') {
          if (!bodyHandoff && Math.abs(dy) > 6) { bodyHandoff = true; beginDrag(y); }
          if (bodyHandoff) { e.preventDefault(); moveDrag(y); }
        } else if (bodyEl.scrollTop <= 0 && dy > 8) {
          if (!bodyHandoff) { bodyHandoff = true; beginDrag(y); }
          if (bodyHandoff) { e.preventDefault(); moveDrag(y); }
        }
      }, { passive: false });
      bodyEl.addEventListener('touchend', function () { if (bodyHandoff) { bodyHandoff = false; endDrag(); } }, { passive: true });
      bodyEl.addEventListener('touchcancel', function () { if (bodyHandoff) { bodyHandoff = false; endDrag(); } }, { passive: true });
    }

    var chev = sheetEl.querySelector('[data-sheet-chevron]');
    if (chev) chev.addEventListener('click', function (e) { e.stopPropagation(); cycleMode(); });

    if (window.visualViewport) {
      window.visualViewport.addEventListener('resize', function () {
        if (isPhone() && mode !== 'closed' && !dragging) {
          var o = offsets();
          applyY(o[mode] != null ? o[mode] : o.half, true);
        }
      });
    }

    var ctrl = { open: open, snapTo: snapTo, cycleMode: cycleMode, getMode: function () { return mode; } };
    sheetEl.__snapCtrl = ctrl;
    return ctrl;
  }

  /* Legacy single-mode drag kept for Add-Transfer sheet */
  function attachSheetDrag(sheetEl, handleEl, onClose) {
    if (!sheetEl || !handleEl || sheetEl.dataset.dragWired) return;
    sheetEl.dataset.dragWired = '1';
    var startY = 0, currentY = 0, startTime = 0, dragging = false;
    handleEl.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 1 || e.target.closest('button, a, input, [role="menuitem"]')) return;
      startY = currentY = e.touches[0].clientY; startTime = Date.now(); dragging = true;
      sheetEl.setAttribute('data-dragging', 'true');
    }, { passive: true });
    handleEl.addEventListener('touchmove', function (e) {
      if (!dragging) return;
      currentY = e.touches[0].clientY;
      var dy = currentY - startY; if (dy < 0) dy = dy * 0.18;
      sheetEl.style.transform = 'translate3d(0, ' + Math.round(dy) + 'px, 0)';
    }, { passive: true });
    function finish() {
      if (!dragging) return;
      dragging = false; sheetEl.removeAttribute('data-dragging');
      var dy = currentY - startY, dt = Math.max(1, Date.now() - startTime), v = dy / dt;
      sheetEl.style.transform = '';
      promoteSheet(sheetEl, 340);
      if (dy > 110 || (dy > 36 && v > 0.55)) { if (typeof onClose === 'function') onClose(); }
    }
    handleEl.addEventListener('touchend', finish, { passive: true });
    handleEl.addEventListener('touchcancel', finish, { passive: true });
  }

  /* ---------- Uniform Swipe-Down-to-Close for Inspect Sheet (#insp) ---------- */
  function attachInspectSheet(sheetEl, onClose) {
    if (!sheetEl || sheetEl.__inspAttached) return;
    sheetEl.__inspAttached = true;
    if (!sheetEl.querySelector('.insp-drag-zone')) {
      var dz = document.createElement('div');
      dz.className = 'insp-drag-zone sheet-drag-zone';
      dz.setAttribute('aria-hidden', 'true');
      dz.innerHTML = '<span class="sheet-grabber"></span>';
      sheetEl.insertBefore(dz, sheetEl.firstChild);
    }
    var dragZone = sheetEl.querySelector('.insp-drag-zone');
    var head = sheetEl.querySelector('.drawer-head');
    var body = sheetEl.querySelector('.drawer-body');
    var dragging = false, startY = 0, startT = 0, dy = 0, raf = 0;

    function startDrag(y) {
      dragging = true; startY = y; startT = Date.now(); dy = 0;
      sheetEl.setAttribute('data-dragging', 'true');
    }
    function moveDrag(y) {
      if (!dragging) return;
      dy = Math.max(0, y - startY);
      if (!raf) {
        raf = requestAnimationFrame(function () {
          raf = 0;
          if (dragging) sheetEl.style.transform = 'translate3d(0, ' + Math.round(dy) + 'px, 0)';
        });
      }
    }
    function endDrag() {
      if (!dragging) return;
      dragging = false;
      if (raf) { cancelAnimationFrame(raf); raf = 0; }
      sheetEl.removeAttribute('data-dragging');
      var v = dy / Math.max(1, Date.now() - startT);
      sheetEl.style.transform = '';
      if (dy > 90 || (dy > 32 && v > 0.5)) {
        if (typeof onClose === 'function') onClose();
      }
    }
    [dragZone, head].forEach(function (h) {
      if (!h) return;
      h.addEventListener('touchstart', function (e) {
        if (!isPhone() || !sheetEl.classList.contains('open') || e.touches.length !== 1) return;
        if (e.target.closest('button, a, input')) return;
        startDrag(e.touches[0].clientY);
      }, { passive: true });
      h.addEventListener('touchmove', function (e) { if (dragging) moveDrag(e.touches[0].clientY); }, { passive: true });
      h.addEventListener('touchend', endDrag, { passive: true });
      h.addEventListener('touchcancel', endDrag, { passive: true });
    });
    if (body) {
      var bStartY = 0, bArmed = false;
      body.addEventListener('touchstart', function (e) {
        bArmed = isPhone() && sheetEl.classList.contains('open') && e.touches.length === 1 && (body.scrollTop || 0) <= 1;
        bStartY = bArmed ? e.touches[0].clientY : 0;
      }, { passive: true });
      body.addEventListener('touchmove', function (e) {
        if (!bArmed) return;
        var delta = e.touches[0].clientY - bStartY;
        if (!dragging && delta > 14 && (body.scrollTop || 0) <= 1) startDrag(e.touches[0].clientY);
        if (dragging) moveDrag(e.touches[0].clientY);
      }, { passive: true });
      body.addEventListener('touchend', function () { bArmed = false; endDrag(); }, { passive: true });
      body.addEventListener('touchcancel', function () { bArmed = false; endDrag(); }, { passive: true });
    }
  }

  /* ---------- Persistent Mobile Shell Bridge (1:1 Swipe, Zero Flicker) & Fallback Nav ---------- */
  function initMobilePageNav() {
    var ROUTES = ['/workstation', '/upload', '/history', '/settings'];
    var shell = null;
    try { if (window.parent && window.parent !== window && window.parent.__kyShell) shell = window.parent.__kyShell; } catch (e) {}

    if (isPhone()) {
      document.addEventListener('contextmenu', function (e) {
        if (!e.target.closest('input, textarea, [contenteditable="true"], .selectable')) e.preventDefault();
      });
    }

    if (!isPhone()) return;
    var sheet = document.getElementById('mSheetShell') || document.getElementById('mainContent');
    var curIdx = ROUTES.indexOf(location.pathname);

    /* Overlay-aware dock hiding (covers all drawers, bottom sheets, modals, and keyboard) */
    var body = document.body;
    var OVERLAY_OPEN_SEL = '.drawer.open, .drawer[data-open="true"], .drawer-bg.open, .drawer-bg[data-open="true"], ' +
      '.ky-bottom-sheet.is-open, .ky-bottom-sheet[data-open="true"], ' +
      '.modal-backdrop.open, .modal-scrim.open, .modal-scrim[data-open="true"], ' +
      '#updModalScrim.is-open, #cookiePrefsModal[data-open="true"], #palBg[data-open="true"]';
    var OVERLAY_WATCH_SEL = '.drawer, .drawer-bg, .ky-bottom-sheet, .modal-backdrop, .modal-scrim, #updModalScrim, #cookiePrefsModal, #palBg';

    function hasOpenOverlay() {
      if (body.classList.contains('sheet-open') || body.classList.contains('add-sheet-open') || body.classList.contains('kb-open')) return true;
      return !!document.querySelector(OVERLAY_OPEN_SEL);
    }

    var lastDockHide = null;
    function syncDock() {
      var hide = hasOpenOverlay();
      if (hide !== lastDockHide) {
        body.classList.toggle('dock-hidden', hide);
      }
      if (shell) {
        shell.setDockHidden(hide, curIdx);
      }
      lastDockHide = hide;
    }

    var attrObs = new MutationObserver(syncDock);
    function watchOverlayNode(node) {
      if (!node || node.nodeType !== 1 || node.__kyDockWatched) return;
      if (node.matches && node.matches(OVERLAY_WATCH_SEL)) {
        node.__kyDockWatched = true;
        attrObs.observe(node, { attributes: true, attributeFilter: ['class', 'data-open'] });
      }
    }
    document.querySelectorAll(OVERLAY_WATCH_SEL).forEach(watchOverlayNode);
    new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        if (m.type === 'childList') {
          Array.prototype.forEach.call(m.addedNodes, function (n) {
            watchOverlayNode(n);
            if (n && n.querySelectorAll) n.querySelectorAll(OVERLAY_WATCH_SEL).forEach(watchOverlayNode);
          });
        }
      });
      syncDock();
    }).observe(body, { attributes: true, attributeFilter: ['class'], childList: true });
    window.addEventListener('kyoko-tab-active', syncDock);
    window.addEventListener('kyoko-tab-reselect', function () {
      if (!isPhone()) return;
      if (typeof closeAllMenus === 'function') closeAllMenus(false);
      if (typeof window.__kySettingsRoot === 'function') window.__kySettingsRoot();
      if (body.classList.contains('set-search-open')) {
        body.classList.remove('set-search-open');
        var si = $('#settingsSearchInput'); if (si) { try { si.blur(); } catch (e) {} }
      }
      if (body.classList.contains('hist-search-open')) {
        body.classList.remove('hist-search-open');
        var hb = $('#mbHistSearch'); if (hb) hb.setAttribute('aria-expanded', 'false');
        var hi = $('#hSearch'); if (hi) { try { hi.blur(); } catch (e) {} }
      }
      if (body.classList.contains('add-sheet-open')) {
        var ac = $('#addClose'); if (ac) ac.click(); else body.classList.remove('add-sheet-open');
      }
      if (window.KYOKO_UI && window.KYOKO_UI.closeCreateSheet) window.KYOKO_UI.closeCreateSheet();
      if (typeof window.__kyExitSelect === 'function') window.__kyExitSelect();
      var sc = $('#mSheetScroll');
      if (sc && sc.scrollTop > 4) sc.scrollTo({ top: 0, behavior: 'smooth' });
      else window.scrollTo({ top: 0, behavior: 'smooth' });
    });
    document.addEventListener('click', function (e) {
      var actDock = e.target.closest('.mobile-dock .mdock-item.active');
      if (!actDock || !isPhone()) return;
      e.preventDefault();
      window.dispatchEvent(new Event('kyoko-tab-reselect'));
    });
    syncDock();

    /* Embedded inside /m persistent ViewPager shell */
    if (shell) {
      var root = document.documentElement;
      new MutationObserver(function () {
        if (shell.getIndex && shell.getIndex() === curIdx) {
          shell.syncAppearance(root.getAttribute('data-theme') || 'dark', root.getAttribute('data-font') || '');
        }
      }).observe(root, { attributes: true, attributeFilter: ['data-theme', 'data-font'] });

      document.addEventListener('click', function (e) {
        var a = e.target.closest('a[href]');
        if (!a) return;
        var href = a.getAttribute('href') || '';
        if (shell.goRoute(href)) e.preventDefault();
      });
    } else {
      var dock = document.querySelector('.app-shell .mobile-dock');
      if (dock) {
        dock.addEventListener('click', function (e) {
          var a = e.target.closest('a.mdock-item');
          if (!a || !isPhone()) return;
          var href = a.getAttribute('href') || '';
          if (a.classList.contains('active') || href === location.pathname) {
            e.preventDefault();
            var sc = document.getElementById('mSheetScroll');
            if (sc && sc.scrollTop > 4) sc.scrollTo({ top: 0, behavior: 'smooth' });
            else if (window.scrollY > 4) window.scrollTo({ top: 0, behavior: 'smooth' });
            return;
          }
          e.preventDefault();
          a.classList.add('is-tapping');
          window.location.href = href;
        });
      }
    }
  }

  window.KYOKO_UI = window.KYOKO_UI || {};
  window.KYOKO_UI.attachSheetDrag = attachSheetDrag;
  window.KYOKO_UI.attachSnapSheet = attachSnapSheet;
  window.KYOKO_UI.attachInspectSheet = attachInspectSheet;
  window.KYOKO_UI.promoteSheet = promoteSheet;
  window.KYOKO_UI.closeAllMenus = function () { closeAllMenus(false); };
  window.KYOKO_UI.pushLayer = pushLayer;
  window.KYOKO_UI.popLayer = popLayer;
  window.KYOKO_UI.isPhone = isPhone;
"""
