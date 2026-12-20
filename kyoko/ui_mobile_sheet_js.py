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

  /* ---------- Claude-Style Cross-Document View Transitions, Gliding Dock Pill & Swipe Nav ---------- */
  function initMobilePageNav() {
    var ROUTES = ['/workstation', '/upload', '/history', '/settings'];
    function routeIdx(url) {
      try {
        var p = new URL(url, location.origin).pathname;
        return ROUTES.indexOf(p);
      } catch (e) { return -1; }
    }
    /* Skip cross-document View Transitions on desktop (>= 900px) */
    window.addEventListener('pageswap', function (e) {
      if (!e.viewTransition) return;
      if (!isPhone()) { e.viewTransition.skipTransition(); return; }
      if (e.activation && e.activation.from && e.activation.entry) {
        var f = routeIdx(e.activation.from.url), t = routeIdx(e.activation.entry.url);
        if (f >= 0 && t >= 0 && f !== t) {
          var dir = t > f ? 'forward' : 'back';
          document.documentElement.setAttribute('data-vt', dir);
          try { sessionStorage.setItem('ky_vt_dir', dir); } catch (err) {}
        }
      }
    });
    window.addEventListener('pagereveal', function (e) {
      if (!e.viewTransition) return;
      if (!isPhone()) { e.viewTransition.skipTransition(); return; }
      if (e.activation && e.activation.from && e.activation.entry) {
        var f = routeIdx(e.activation.from.url), t = routeIdx(e.activation.entry.url);
        if (f >= 0 && t >= 0 && f !== t) {
          document.documentElement.setAttribute('data-vt', t > f ? 'forward' : 'back');
        }
      }
      e.viewTransition.finished.finally(function () {
        document.documentElement.removeAttribute('data-vt');
      });
    });

    if (!isPhone()) return;
    var sheet = document.getElementById('mSheetShell') || document.getElementById('mainContent');
    var curIdx = ROUTES.indexOf(location.pathname);

    function popDockIcon(link) {
      if (!link) return;
      link.classList.remove('is-tap-pop');
      void link.offsetWidth;
      link.classList.add('is-tap-pop');
      setTimeout(function () { link.classList.remove('is-tap-pop'); }, 380);
    }

    function goRoute(href, targetIdx) {
      if (!href) return;
      var dir = (curIdx >= 0 && targetIdx >= 0 && targetIdx !== curIdx)
        ? (targetIdx > curIdx ? 'forward' : 'back')
        : 'fade';
      document.documentElement.setAttribute('data-vt', dir);
      try { sessionStorage.setItem('ky_vt_dir', dir); } catch (e) {}
      window.location.href = href;
    }

    /* 1. Dynamic bottom dock: instant 0ms navigation + GPU gliding pill; active tab scrolls top + bounces */
    var dock = document.querySelector('.app-shell .mobile-dock');
    if (dock) {
      dock.addEventListener('click', function (e) {
        var a = e.target.closest('a.mdock-item');
        if (!a || !isPhone()) return;
        var href = a.getAttribute('href') || '';
        if (a.classList.contains('active') || href === location.pathname) {
          e.preventDefault();
          popDockIcon(a);
          var sc = document.getElementById('mSheetScroll');
          if (sc && sc.scrollTop > 4) sc.scrollTo({ top: 0, behavior: 'smooth' });
          else if (window.scrollY > 4) window.scrollTo({ top: 0, behavior: 'smooth' });
          return;
        }
        e.preventDefault();
        a.classList.add('is-tapping');
        goRoute(href, ROUTES.indexOf(href));
      });
    }

    /* 2. Horizontal swipe between the 4 top-level pages (live finger tracking + pill nudge + instant VT handoff) */
    if (curIdx < 0 || !sheet) return;
    var activePill = dock ? dock.querySelector('.mdock-item.active .mdock-pill') : null;
    var sx = 0, sy = 0, st = 0, swiping = false, lockedAxis = 0, dx = 0, sRaf = 0;

    function canSwipe(target) {
      if (!isPhone()) return false;
      var b = document.body;
      if (b.classList.contains('sheet-open') || b.classList.contains('add-sheet-open') ||
          b.classList.contains('is-selecting') || b.classList.contains('mobile-set-detail') ||
          b.classList.contains('kb-open')) return false;
      if (document.querySelector('.drawer.open, .ky-bottom-sheet.is-open, .modal-scrim.open, .ky-kebab.is-open, .ky-dd.is-open, .kdd.open')) return false;
      if (target && target.closest && target.closest('input, textarea, select, [contenteditable="true"], .no-swipe, .mobile-dock, .mobile-bar')) return false;
      return true;
    }

    document.addEventListener('touchstart', function (e) {
      if (e.touches.length !== 1 || !canSwipe(e.target)) { swiping = false; return; }
      var t = e.touches[0];
      if (t.clientX < 22 || t.clientX > window.innerWidth - 22) { swiping = false; return; }
      sx = t.clientX; sy = t.clientY; st = Date.now(); dx = 0; lockedAxis = 0; swiping = true;
    }, { passive: true });

    document.addEventListener('touchmove', function (e) {
      if (!swiping || e.touches.length !== 1) return;
      var t = e.touches[0], mx = t.clientX - sx, my = t.clientY - sy;
      if (!lockedAxis) {
        if (Math.abs(mx) < 12 && Math.abs(my) < 12) return;
        lockedAxis = (Math.abs(mx) > Math.abs(my) * 1.35) ? 1 : 2;
      }
      if (lockedAxis !== 1) { swiping = false; return; }
      var nextIdx = mx < 0 ? curIdx + 1 : curIdx - 1;
      var hasTarget = nextIdx >= 0 && nextIdx < ROUTES.length;
      dx = hasTarget ? mx * 0.42 : mx * 0.14;
      if (!sRaf) {
        sRaf = requestAnimationFrame(function () {
          sRaf = 0;
          if (!swiping) return;
          sheet.style.transform = 'translate3d(' + Math.round(dx) + 'px, 0, 0)';
          if (activePill && hasTarget) {
            var nudge = Math.max(-18, Math.min(18, -dx * 0.24));
            activePill.style.transition = 'none';
            activePill.style.transform = 'translate3d(calc(-50% + ' + Math.round(nudge) + 'px), -50%, 0)';
          }
        });
      }
    }, { passive: true });

    function endSwipe() {
      if (!swiping) return;
      swiping = false;
      if (sRaf) { cancelAnimationFrame(sRaf); sRaf = 0; }
      if (lockedAxis !== 1) return;
      var rawDx = dx / 0.42;
      var vx = Math.abs(rawDx) / Math.max(1, Date.now() - st);
      var targetIdx = rawDx < 0 ? curIdx + 1 : curIdx - 1;
      if (targetIdx >= 0 && targetIdx < ROUTES.length && (Math.abs(rawDx) > 64 || (Math.abs(rawDx) > 32 && vx > 0.42))) {
        goRoute(ROUTES[targetIdx], targetIdx);
      } else {
        sheet.style.transition = 'transform 220ms cubic-bezier(0.22, 1, 0.36, 1)';
        sheet.style.transform = 'translate3d(0, 0, 0)';
        if (activePill) {
          activePill.style.transition = 'transform 220ms cubic-bezier(0.22, 1, 0.36, 1)';
          activePill.style.transform = 'translate3d(-50%, -50%, 0)';
        }
        setTimeout(function () {
          sheet.style.transition = '';
          sheet.style.transform = '';
          if (activePill) { activePill.style.transition = ''; activePill.style.transform = ''; }
        }, 230);
      }
    }
    document.addEventListener('touchend', endSwipe, { passive: true });
    document.addEventListener('touchcancel', endSwipe, { passive: true });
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
