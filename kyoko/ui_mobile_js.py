from kyoko.ui_mobile_sheet_js import MOBILE_SHEET_JS
# kyoko/ui_mobile_js.py — Phone controller: back-button aware layers, 60fps anchored menus,
# 3-mode snap bottom sheet (Search Torrents & Create Seed/Publish), scroll-linked collapsing header,
# sliding dock pill + SVG animations, M3E visible-row corner sync, keyboard offset, and Settings drill-down.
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
  window.__kyHandleBack = function () {
    var m = document.querySelector('#updModalScrim.is-open #updModalClose, #modalOverlay.open [data-modal-close], #insp.open #inspClose');
    if (m) { m.click(); return true; }
    var st = window.__escStack || [];
    for (var i = st.length - 1; i >= 0; i--) { try { if (st[i]()) return true; } catch (e) {} }
    if (layers.length) { var l = layers.pop(); try { l.close(true); } catch (e) {} return true; }
    return false;
  };
  /* ---------- M3E Visible-Item Corner Radius Sync (prevents square outer corners when rows are hidden) ---------- */
  function syncGroupCorners() {
    if (!isPhone()) return;
    $$('.set-nav-group, .set-rows').forEach(function (group) {
      var selector = group.classList.contains('set-rows') ? ':scope > .row, :scope > .upd-mobile-trigger-card, :scope > .custom-sources-card, :scope > .categories-card' : ':scope > .set-nav-btn';
      var kids = Array.prototype.slice.call(group.querySelectorAll(selector));
      var visible = kids.filter(function (el) {
        if (el.hidden) return false;
        var st = window.getComputedStyle(el);
        return st.display !== 'none' && st.visibility !== 'hidden';
      });
      kids.forEach(function (el) { el.classList.remove('is-first', 'is-last', 'is-only', 'is-mid'); });
      if (visible.length === 1) {
        visible[0].classList.add('is-only');
      } else if (visible.length > 1) {
        visible[0].classList.add('is-first');
        visible[visible.length - 1].classList.add('is-last');
        for (var i = 1; i < visible.length - 1; i++) visible[i].classList.add('is-mid');
      }
    });
  }
  window.syncGroupCorners = syncGroupCorners;
  /* ---------- Modern Collapsible Recents Search (Desktop sidebar) ---------- */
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
  /* ---------- Shared menus: 60fps anchored dropdowns (.ky-dd) and kebab popovers (.ky-kebab) ---------- */
  function closeAllMenus(fromPop, exceptEl) {
    var any = false;
    $$('.ky-dd.is-open, .ky-kebab.is-open').forEach(function (el) {
      if (exceptEl && el === exceptEl) return;
      any = true;
      el.classList.remove('is-open');
      var btn = el.querySelector('[aria-expanded]');
      if (btn) btn.setAttribute('aria-expanded', 'false');
      var menu = el.querySelector('.ky-dd-menu, .ky-kebab-menu');
      if (menu) {
        clearTimeout(menu.__hideT);
        menu.__hideT = setTimeout(function () { if (!el.classList.contains('is-open')) menu.hidden = true; }, 140);
      }
    });
    if (any && !exceptEl && !fromPop) popLayer('menu');
  }
  function openMenu(wrap, trigger) {
    var menu = wrap.querySelector('.ky-dd-menu, .ky-kebab-menu');
    if (!menu) return;
    closeAllMenus(true, wrap);
    clearTimeout(menu.__hideT);
    menu.hidden = false;
    requestAnimationFrame(function () {
      wrap.classList.add('is-open');
      trigger.setAttribute('aria-expanded', 'true');
    });
    pushLayer('menu', function () { closeAllMenus(true); });
  }
  function initMenus() {
    document.addEventListener('click', function (e) {
      var trigger = e.target.closest('.ky-dd-trigger, .ky-kebab-trigger');
      if (trigger) {
        var wrap = trigger.closest('.ky-dd, .ky-kebab');
        if (!wrap) return;
        e.preventDefault();
        e.stopPropagation();
        if (wrap.classList.contains('is-open')) closeAllMenus(false); else openMenu(wrap, trigger);
        return;
      }
      var inMenu = e.target.closest('.ky-dd-menu, .ky-kebab-menu');
      if (inMenu) {
        if (e.target.closest('.ky-dd-opt, .ky-kebab-item')) closeAllMenus(false);
        return;
      }
      if (document.querySelector('.ky-dd.is-open, .ky-kebab.is-open')) closeAllMenus(false);
    });
    window.__escStack.push(function () {
      if (document.querySelector('.ky-dd.is-open, .ky-kebab.is-open')) { closeAllMenus(false); return true; }
      return false;
    });
  }
  /* ---------- 3-Mode Snap Bottom Sheet (Half 45%, Large 75%, Full 100%) ---------- */
  var animTimer = null;
  function markAnimating(ms) {
    window.KYOKO_ANIMATING = true;
    clearTimeout(animTimer);
    animTimer = setTimeout(function () { window.KYOKO_ANIMATING = false; }, ms || 360);
  }
  function promoteSheet(el, ms) {
    if (!el) return;
    markAnimating(ms);
  }
""" + MOBILE_SHEET_JS + r"""
  /* Static flicker-free header and pure-CSS dock pill (zero JS layout jump on load/scroll) */

  /* ---------- Portal Fixed Overlays to document.body on Mobile ---------- */
  function portalOverlays() {
    if (!isPhone()) return;
    ['#searchScrim', '#searchDrawer', '#createTorrentScrim', '#createTorrentSheet', '#updModalScrim', '#drawerBg', '#insp', '#addScrim', '#addForm'].forEach(function (sel) {
      var node = $(sel);
      if (node && node.parentNode !== document.body) document.body.appendChild(node);
    });
  }

  /* ---------- Upload / Create Seed: Locked Natural-Height Bottom Sheet (drag-down to dismiss) ---------- */
  function initCreateSheet() {
    var sheet = $('#createTorrentSheet'), scrim = $('#createTorrentScrim');
    if (!sheet || !scrim) return;
    var dragZone = $('#createDragZone'), head = $('#createHead');
    var dragging = false, startY = 0, dy = 0, raf = 0;

    function open() {
      sheet.style.transform = '';
      sheet.removeAttribute('data-dragging');
      sheet.classList.add('is-open'); sheet.setAttribute('aria-hidden', 'false');
      scrim.setAttribute('data-open', 'true'); scrim.setAttribute('aria-hidden', 'false');
      if (isPhone()) {
        document.body.classList.add('sheet-open');
        promoteSheet(sheet, 320);
        pushLayer('createsheet', function () { close(true); });
      }
    }
    function close(fromPop) {
      if (!sheet.classList.contains('is-open')) return;
      sheet.style.transform = '';
      sheet.removeAttribute('data-dragging');
      sheet.classList.remove('is-open'); sheet.setAttribute('aria-hidden', 'true');
      scrim.setAttribute('data-open', 'false'); scrim.setAttribute('aria-hidden', 'true');
      if (isPhone()) document.body.classList.remove('sheet-open');
      if (fromPop !== true && isPhone()) popLayer('createsheet');
    }
    [dragZone, head].forEach(function (h) {
      if (!h) return;
      h.addEventListener('touchstart', function (e) {
        if (!isPhone() || !sheet.classList.contains('is-open') || e.touches.length !== 1) return;
        if (e.target.closest('button, a, input')) return;
        dragging = true; startY = e.touches[0].clientY; dy = 0;
        sheet.setAttribute('data-dragging', 'true');
      }, { passive: true });
      h.addEventListener('touchmove', function (e) {
        if (!dragging) return;
        var next = Math.max(0, e.touches[0].clientY - startY);
        dy = next;
        if (!raf) {
          raf = requestAnimationFrame(function () {
            raf = 0;
            if (dragging) sheet.style.transform = 'translate3d(0, ' + Math.round(dy) + 'px, 0)';
          });
        }
      }, { passive: true });
      function endTouch() {
        if (!dragging) return;
        dragging = false;
        if (raf) { cancelAnimationFrame(raf); raf = 0; }
        sheet.removeAttribute('data-dragging');
        if (dy > 90) close(false);
        else sheet.style.transform = '';
      }
      h.addEventListener('touchend', endTouch, { passive: true });
      h.addEventListener('touchcancel', endTouch, { passive: true });
    });
    document.addEventListener('click', function (e) {
      if (e.target.closest('#mbCreateTorrent, #btnCreateTorrent, [data-open-create]')) { e.preventDefault(); open(); }
      else if (e.target.closest('#createClose') || e.target === scrim) close();
    });
    window.__escStack.push(function () { if (sheet.classList.contains('is-open')) { close(); return true; } return false; });
    window.KYOKO_UI.openCreateSheet = open;
    window.KYOKO_UI.closeCreateSheet = close;
  }

  /* ---------- Settings: top-bar search button ---------- */
  function initSettingsSearch() {
    var btn = $('#mbSetSearch'), inp = $('#settingsSearchInput');
    if (!btn || !inp) return;
    btn.addEventListener('click', function () {
      var open = !document.body.classList.contains('set-search-open');
      document.body.classList.toggle('set-search-open', open);
      if (open) setTimeout(function () { try { inp.focus(); } catch (e) {} }, 40);
    });
  }

  /* ---------- Docs pages: circular back button ---------- */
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
    }
    window.openAddSheet = function () { if (form && isPhone()) { open(); return true; } return false; };
    document.addEventListener('click', function (e) {
      if (!isPhone()) return;
      if (e.target.closest('[data-open-add]')) { e.preventDefault(); if (form) open(); else if (window.parent && window.parent !== window && window.parent.__kyShell) window.parent.__kyShell.goRoute('/workstation?new=1'); else location.href = '/workstation?new=1'; return; }
      if (e.target.closest('[data-open-search-empty]')) { e.preventDefault(); var sb = $('#btnSearch'); if (sb) sb.click(); return; }
    });
    var mbNew = $('#mbNew');
    if (mbNew) {
      mbNew.addEventListener('click', function (e) {
        if (!isPhone()) return;
        e.preventDefault(); e.stopImmediatePropagation();
        if (form) open(); else if (window.parent && window.parent !== window && window.parent.__kyShell) window.parent.__kyShell.goRoute('/workstation?new=1'); else location.href = '/workstation?new=1';
      }, true);
    }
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

  /* ---------- Top-bar proxy buttons ---------- */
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
      if (btn) { job.classList.add('is-card-tap'); setTimeout(function () { job.classList.remove('is-card-tap'); }, 150); btn.click(); }
    });
  }

  /* ---------- On-screen keyboard offset ---------- */
  function initKeyboard() {
    var blurT = null, vv = window.visualViewport, kbWasOpen = false;
    var baseH = Math.max(window.innerHeight || 0, (vv && vv.height) || 0);
    function isTextField(el) {
      if (!el) return false;
      var tag = (el.tagName || '').toUpperCase();
      if (tag === 'TEXTAREA') return true;
      if (tag === 'INPUT') return ['checkbox', 'radio', 'button', 'submit', 'reset', 'file', 'range', 'color', 'hidden'].indexOf((el.type || 'text').toLowerCase()) < 0;
      return el.isContentEditable === true;
    }
    document.addEventListener('focusin', function (e) {
      if (!isPhone() || !isTextField(e.target)) return;
      clearTimeout(blurT); document.body.classList.add('kb-open');
    });
    document.addEventListener('focusout', function () {
      if (!isPhone()) return;
      clearTimeout(blurT);
      blurT = setTimeout(function () {
        if (!isTextField(document.activeElement)) { kbWasOpen = false; document.body.classList.remove('kb-open'); }
      }, 120);
    });
    function sync() {
      var curH = (vv && vv.height) || window.innerHeight || 0;
      if (curH > baseH) baseH = curH;
      var kb = Math.max(0, window.innerHeight - curH - ((vv && vv.offsetTop) || 0), baseH - curH);
      document.documentElement.style.setProperty('--kb', (kb > 80 ? Math.round(kb) : 0) + 'px');
      if (kb > 120) { kbWasOpen = true; document.body.classList.add('kb-open'); }
      else if (kbWasOpen) { kbWasOpen = false; document.body.classList.remove('kb-open'); if (isTextField(document.activeElement)) { try { document.activeElement.blur(); } catch (e) {} } }
      else if (!isTextField(document.activeElement)) document.body.classList.remove('kb-open');
    }
    if (vv) { vv.addEventListener('resize', sync); vv.addEventListener('scroll', sync); }
    window.addEventListener('resize', sync);
    window.addEventListener('orientationchange', function () { baseH = 0; setTimeout(sync, 250); });
    sync();
  }

  /* ---------- Claude-Style Mobile Settings Drill-Down ---------- */
  function initMobileSettings() {
    if (document.body.getAttribute('data-page') !== 'settings') return;
    var body = document.body, title = $('#mbTitle'), back = $('#mbBack');
    var rootTitle = title ? (title.getAttribute('data-root-title') || 'Settings') : 'Settings';

    function resetScroll() {
      var sc = $('#mSheetScroll'), main = $('#mainContent');
      if (sc) sc.scrollTop = 0;
      if (main) main.scrollTop = 0;
      window.scrollTo({ top: 0 });
    }
    function paneTitle() {
      var t = document.querySelector('.set-section:not([hidden]) .set-section-title');
      return t ? t.textContent.trim() : rootTitle;
    }
    function enterList(fromPop) {
      if (document.activeElement && document.activeElement.blur) { try { document.activeElement.blur(); } catch (e) {} }
      body.classList.add('mobile-set-list', 'is-back-nav');
      body.classList.remove('mobile-set-detail', 'kb-open');
      setTimeout(function () { body.classList.remove('is-back-nav'); }, 220);
      if (title) title.textContent = rootTitle;
      if (!fromPop) popLayer('set');
      setTimeout(function () {
        if (history.replaceState && location.hash && body.classList.contains('mobile-set-list')) history.replaceState(history.state, '', location.pathname);
      }, 90);
      resetScroll();
      syncGroupCorners();
      if (window.syncMobileSettingsScrollLock) requestAnimationFrame(window.syncMobileSettingsScrollLock);
    }
    function enterDetail(push) {
      body.classList.remove('mobile-set-list', 'is-back-nav');
      body.classList.add('mobile-set-detail');
      if (title) title.textContent = paneTitle();
      if (push) pushLayer('set', function () { enterList(true); });
      resetScroll();
      syncGroupCorners();
      if (window.syncMobileSettingsScrollLock) requestAnimationFrame(window.syncMobileSettingsScrollLock);
    }
    function syncViewport() {
      if (!isPhone()) {
        body.classList.remove('mobile-set-list', 'mobile-set-detail');
        if (title) title.textContent = rootTitle;
        return;
      }
      if (location.hash && location.hash.length > 1) enterDetail(false);
      else if (!body.classList.contains('mobile-set-detail')) enterList(true);
      requestAnimationFrame(syncGroupCorners);
    }
    document.addEventListener('click', function (e) {
      if (!isPhone()) return;
      if (e.target.closest('#modeBtn')) { setTimeout(syncGroupCorners, 20); return; }
      if (e.target.closest('[data-cat-btn]') || e.target.closest('.spop-row')) {
        var wasDetail = body.classList.contains('mobile-set-detail');
        enterDetail(!wasDetail);
      }
    });
    if (back) back.addEventListener('click', function () { enterList(false); });
    window.addEventListener('hashchange', function () {
      if (isPhone() && location.hash && location.hash.length > 1) enterDetail(false);
    });
    window.__kySettingsRoot = function () { if (body.classList.contains('mobile-set-detail')) enterList(false); };
    window.__escStack.push(function () { if (isPhone() && body.classList.contains('mobile-set-detail')) { enterList(false); return true; } return false; });
    if (mqPhone.addEventListener) mqPhone.addEventListener('change', syncViewport);
    else if (mqPhone.addListener) mqPhone.addListener(syncViewport);
    syncViewport();
  }

  /* ---------- Mobile-Only Settings Polish: Concise 1-2 Word Subtitles & 2-Font Picker ---------- */
  function initMobileSettingsPolish() {
    if (!isPhone() || document.body.getAttribute('data-page') !== 'settings') return;
    var shortSubs = {
      general: 'Core defaults',
      appearance: 'Theme & font',
      downloads: 'Queue & limits',
      engine: 'Core engine',
      network: 'Speed & peers',
      notifications: 'Alert cues',
      shortcuts: 'Key bindings',
      privacy: 'Access & safety',
      updates: 'App updates',
      danger: 'Reset & wipe'
    };
    Object.keys(shortSubs).forEach(function (id) {
      var desc = document.querySelector('.set-section[data-cat-pane="' + id + '"] .set-section-head .row-desc');
      if (desc) desc.textContent = shortSubs[id];
    });
    var fontRow = document.querySelector('[data-setting-row="ui_font"]');
    if (fontRow) {
      var fDesc = fontRow.querySelector('.row-desc');
      if (fDesc) fDesc.textContent = 'App or System.';
      var kdd = fontRow.querySelector('.kdd');
      if (kdd) {
        var cur = (document.documentElement.getAttribute('data-font') === 'system') ? 'system' : 'serif';
        var opts = kdd.querySelectorAll('.kdd-opt');
        opts.forEach(function (o) {
          var v = o.getAttribute('data-val');
          if (v === 'sans') { o.remove(); return; }
          if (v === 'serif') {
            var sp = o.querySelector('span:first-child');
            if (sp) sp.textContent = 'App';
          }
          o.setAttribute('aria-selected', v === cur ? 'true' : 'false');
        });
        var trig = kdd.querySelector('.kdd-trigger > span:first-child');
        if (trig) trig.textContent = cur === 'system' ? 'System' : 'App';
      }
    }
  }

  document.addEventListener('DOMContentLoaded', function () {
    portalOverlays();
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
    initMobileSettingsPolish();
    if (typeof initMobilePageNav === 'function') initMobilePageNav();
    syncGroupCorners();
  });
"""
