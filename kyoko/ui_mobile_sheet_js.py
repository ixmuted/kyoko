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
      sheetEl.style.willChange = 'transform';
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
      sheetEl.style.willChange = 'transform'; sheetEl.setAttribute('data-dragging', 'true');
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

  window.KYOKO_UI = window.KYOKO_UI || {};
  window.KYOKO_UI.attachSheetDrag = attachSheetDrag;
  window.KYOKO_UI.attachSnapSheet = attachSnapSheet;
  window.KYOKO_UI.promoteSheet = promoteSheet;
  window.KYOKO_UI.closeAllMenus = function () { closeAllMenus(false); };
  window.KYOKO_UI.pushLayer = pushLayer;
  window.KYOKO_UI.popLayer = popLayer;
  window.KYOKO_UI.isPhone = isPhone;

  /* ---------- Section 2.8: Scroll-Linked Collapsing Header (transform + opacity only) ---------- */
"""
