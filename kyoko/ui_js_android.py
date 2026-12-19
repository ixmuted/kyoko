# kyoko/ui_js_android.py — Android-only interactive runtime:
# GPU transient sheet animator, touch drag-to-dismiss, custom dropdown/kebab menus,
# SWR search cache, History long-press multiselect, Danger Zone Advanced toggle,
# font switcher, Cookie Choices, Updates banner, and Docs navigation.
# Guarded at runtime so non-Android web browsers return immediately.

ANDROID_UI_JS = r"""
  /* ---------- Android-Only Interactive Runtime ---------- */
  (function initKyokoAndroid() {
    var root = document.documentElement;
    var isAndroid = root.classList.contains('is-android-app') ||
      window.KYOKO_ANDROID === true ||
      /KyokoAndroid/i.test(navigator.userAgent || '');
    if (!isAndroid) return;

    root.classList.add('is-android-app');
    root.style.setProperty('--safe-bottom', '0px');

    /* Low-end hardware detection */
    try {
      if ((navigator.deviceMemory && navigator.deviceMemory <= 4) ||
          (navigator.hardwareConcurrency && navigator.hardwareConcurrency <= 4)) {
        root.classList.add('is-low-end');
      }
    } catch (_) {}

    /* Font switcher (Anthropic Serif default, Inter Sans, System) */
    function applyFont(font) {
      var valid = (font === 'sans' || font === 'system') ? font : 'serif';
      root.setAttribute('data-font', valid);
      try { localStorage.setItem('kyoko-font', valid); } catch (_) {}
      document.querySelectorAll('[data-font-choice]').forEach(function (btn) {
        btn.classList.toggle('is-active', btn.getAttribute('data-font-choice') === valid);
      });
      return valid;
    }
    try {
      var savedFont = localStorage.getItem('kyoko-font');
      if (savedFont) applyFont(savedFont);
    } catch (_) {}

    /* Layer back-stack for Android hardware back button */
    var layerStack = [];
    function pushLayer(name, onClose) {
      layerStack.push({ name: name, onClose: onClose });
      try { history.pushState({ kyokoLayer: name }, '', location.href); } catch (_) {}
    }
    window.addEventListener('popstate', function () {
      if (layerStack.length) {
        var top = layerStack.pop();
        if (top && typeof top.onClose === 'function') top.onClose();
      }
    });

    /* Transient GPU layer promotion helper (zero idle VRAM cost) */
    window.KYOKO_ANIMATING = false;
    function animateSheet(sheetEl, scrimEl, open) {
      if (!sheetEl) return;
      window.KYOKO_ANIMATING = true;
      sheetEl.style.willChange = 'transform';
      if (open) {
        sheetEl.hidden = false;
        if (scrimEl) { scrimEl.hidden = false; }
        requestAnimationFrame(function () {
          requestAnimationFrame(function () {
            sheetEl.classList.add('is-open');
            if (scrimEl) scrimEl.classList.add('is-open');
          });
        });
      } else {
        sheetEl.classList.remove('is-open');
        if (scrimEl) scrimEl.classList.remove('is-open');
      }
      var finished = false;
      function done() {
        if (finished) return;
        finished = true;
        sheetEl.style.willChange = 'auto';
        window.KYOKO_ANIMATING = false;
        if (!open) {
          sheetEl.hidden = true;
          if (scrimEl) scrimEl.hidden = true;
        }
      }
      var onEnd = function (e) {
        if (e.target !== sheetEl) return;
        sheetEl.removeEventListener('transitionend', onEnd);
        done();
      };
      sheetEl.addEventListener('transitionend', onEnd);
      setTimeout(done, 380);
    }

    /* Touch drag-to-dismiss physics */
    function attachSheetDrag(sheetEl, handleEl, onClose) {
      if (!sheetEl || !handleEl || sheetEl.dataset.dragWired) return;
      sheetEl.dataset.dragWired = '1';
      var startY = 0, currentY = 0, startTime = 0, dragging = false;

      handleEl.addEventListener('touchstart', function (e) {
        if (e.touches.length !== 1) return;
        if (e.target.closest('button, a, input, [role="menuitem"]')) return;
        startY = e.touches[0].clientY;
        currentY = startY;
        startTime = Date.now();
        dragging = true;
        window.KYOKO_ANIMATING = true;
        sheetEl.setAttribute('data-dragging', 'true');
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
        window.KYOKO_ANIMATING = false;
        sheetEl.removeAttribute('data-dragging');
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

    /* Shared Custom Dropdown & Claude Kebab Menu Controller */
    function closeAllMenus(exceptEl) {
      document.querySelectorAll('.ky-dd.is-open, .ky-kebab.is-open').forEach(function (el) {
        if (exceptEl && el === exceptEl) return;
        el.classList.remove('is-open');
        var btn = el.querySelector('[aria-expanded]');
        if (btn) btn.setAttribute('aria-expanded', 'false');
        var menu = el.querySelector('.ky-dd-menu, .ky-kebab-menu');
        if (menu) menu.hidden = true;
      });
    }

    function initMenus() {
      document.addEventListener('click', function (e) {
        var trigger = e.target.closest('.ky-dd-trigger, .ky-kebab-trigger');
        if (trigger) {
          e.preventDefault();
          e.stopPropagation();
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
        if (!e.target.closest('.ky-dd-menu, .ky-kebab-menu')) {
          closeAllMenus();
        }
      });
      document.addEventListener('keydown', function (e) {
        if (e.key === 'Escape') closeAllMenus();
      });
    }

    /* 2-tier Stale-While-Revalidate Search Cache (instant recently viewed) */
    var SEARCH_CACHE_KEY = 'kyoko_search_cache_v1';
    var SEARCH_CACHE_MAX = 25;
    var SEARCH_CACHE_FRESH_MS = 180000;
    var SEARCH_CACHE_STALE_MS = 900000;

    function _cacheKey(q, src, sort, minSeeds) {
      return [
        String(q || '').trim().toLowerCase(),
        String(src || 'all'),
        String(sort || 'seeders'),
        String(minSeeds || '0')
      ].join('|');
    }
    function _loadSearchCache() {
      try {
        var raw = localStorage.getItem(SEARCH_CACHE_KEY);
        return raw ? JSON.parse(raw) : { order: [], items: {} };
      } catch (_) {
        return { order: [], items: {} };
      }
    }
    function _saveSearchCache(store) {
      try {
        while (store.order.length > SEARCH_CACHE_MAX) {
          var oldest = store.order.shift();
          delete store.items[oldest];
        }
        localStorage.setItem(SEARCH_CACHE_KEY, JSON.stringify(store));
      } catch (_) {}
    }
    function getCachedSearch(key) {
      var store = _loadSearchCache();
      var entry = store.items[key];
      if (!entry) return null;
      var age = Date.now() - entry.ts;
      if (age > SEARCH_CACHE_STALE_MS) return null;
      return { data: entry.data, fresh: age <= SEARCH_CACHE_FRESH_MS, ageMs: age };
    }
    function putCachedSearch(key, data) {
      var store = _loadSearchCache();
      store.order = store.order.filter(function (k) { return k !== key; });
      store.order.push(key);
      store.items[key] = { ts: Date.now(), data: data };
      _saveSearchCache(store);
    }
    function clearSearchCache() {
      try { localStorage.removeItem(SEARCH_CACHE_KEY); } catch (_) {}
    }

    /* Native Save-to-Device callback & quarantine warning gate */
    window.__onNativeSaveResult = function (ok, msg) {
      if (typeof toast === 'function') {
        toast(ok ? ('Saved: ' + msg) : ('Save failed: ' + msg), ok ? 'success' : 'error');
      }
    };
    window.__onBatteryStatus = function (pct, isLow, charging) {
      if (isLow && !charging && window.KYOKO && window.KYOKO.settings &&
          window.KYOKO.settings.android_pause_low_battery !== false) {
        if (typeof api === 'function') {
          api('pause_all', {}).catch(function () {});
        }
        if (typeof toast === 'function') {
          toast('Low battery (' + pct + '%): paused transfers', 'warn');
        }
      }
    };

    /* Adaptive background visibility flag for polling */
    window.KYOKO_IS_HIDDEN = document.hidden;
    document.addEventListener('visibilitychange', function () {
      window.KYOKO_IS_HIDDEN = document.hidden;
    });

    /* Sync Clear History disabled state */
    function syncClearHistoryState(totalCount) {
      var isEmpty = !totalCount || totalCount <= 0;
      ['hClear', 'hClearInline'].forEach(function (id) {
        var btn = document.getElementById(id);
        if (!btn) return;
        btn.disabled = isEmpty;
        btn.setAttribute('aria-disabled', isEmpty ? 'true' : 'false');
        btn.classList.toggle('is-disabled', isEmpty);
      });
    }

    /* Mobile Long-Press Multiselect for History / Library */
    function wireHistoryLongPress() {
      var listEl = document.getElementById('hList');
      if (!listEl || listEl.dataset.lpWired) return;
      listEl.dataset.lpWired = '1';
      var HOLD_MS = 460, MOVE_TOL = 10;
      var timer = null, sx = 0, sy = 0, activeRow = null, triggered = false;
      function clearHold() {
        if (timer) { clearTimeout(timer); timer = null; }
        if (activeRow) { activeRow.classList.remove('is-holding'); activeRow = null; }
      }
      listEl.addEventListener('touchstart', function (e) {
        if (e.touches.length !== 1) return;
        var row = e.target.closest('.job[data-hid]');
        if (!row || e.target.closest('button, a')) return;
        triggered = false;
        activeRow = row;
        sx = e.touches[0].clientX;
        sy = e.touches[0].clientY;
        row.classList.add('is-holding');
        timer = setTimeout(function () {
          timer = null;
          triggered = true;
          row.classList.remove('is-holding');
          if (navigator.vibrate) { try { navigator.vibrate(18); } catch (_) {} }
          var hid = row.getAttribute('data-hid');
          if (typeof window.__kyokoEnterHistorySelect === 'function') {
            window.__kyokoEnterHistorySelect(hid);
          }
        }, HOLD_MS);
      }, { passive: true });
      listEl.addEventListener('touchmove', function (e) {
        if (!timer || !e.touches.length) return;
        if (Math.abs(e.touches[0].clientX - sx) > MOVE_TOL ||
            Math.abs(e.touches[0].clientY - sy) > MOVE_TOL) {
          clearHold();
        }
      }, { passive: true });
      listEl.addEventListener('touchend', clearHold, { passive: true });
      listEl.addEventListener('touchcancel', clearHold, { passive: true });
      listEl.addEventListener('contextmenu', function (e) {
        if (e.target.closest('.job[data-hid]')) e.preventDefault();
      });
      listEl.addEventListener('click', function (e) {
        if (triggered) {
          e.preventDefault();
          e.stopPropagation();
          triggered = false;
        }
      }, true);
    }

    /* Wire Create Torrent bottom sheet on Upload page */
    function initUploadSheet() {
      var btn = document.getElementById('mbCreateTorrent');
      var sheet = document.getElementById('createTorrentSheet');
      var scrim = document.getElementById('createTorrentScrim');
      var closeBtn = document.getElementById('createSheetClose');
      var drag = document.getElementById('createSheetDrag');
      if (!btn || !sheet) return;
      function openCreate() {
        animateSheet(sheet, scrim, true);
        pushLayer('create-torrent', closeCreate);
      }
      function closeCreate() {
        animateSheet(sheet, scrim, false);
      }
      btn.addEventListener('click', openCreate);
      if (closeBtn) closeBtn.addEventListener('click', closeCreate);
      if (scrim) scrim.addEventListener('click', closeCreate);
      attachSheetDrag(sheet, drag, closeCreate);
      window.__kyokoCloseCreateSheet = closeCreate;
    }

    /* Wire Docs back button & switcher */
    function initDocsChrome() {
      var back = document.getElementById('docBackBtn');
      if (back) {
        back.addEventListener('click', function () {
          try {
            if (document.referrer && new URL(document.referrer).origin === location.origin) {
              history.back();
              return;
            }
          } catch (_) {}
          location.href = '/settings';
        });
      }
    }

    /* Wire Settings font picker & Danger Zone Advanced toggle */
    function initAndroidSettings() {
      document.addEventListener('click', function (e) {
        var fbtn = e.target.closest('[data-font-choice]');
        if (fbtn) {
          var val = fbtn.getAttribute('data-font-choice');
          applyFont(val);
          if (typeof api === 'function') {
            api('settings', { ui_font: val }).catch(function () {});
          }
          if (typeof toast === 'function') toast('Typography updated', 'success');
        }
      });

      var advSw = document.getElementById('advModeSwitch');
      if (advSw) {
        var curMode = 'standard';
        try { curMode = localStorage.getItem('kyoko_settings_mode') || 'standard'; } catch (_) {}
        advSw.checked = (curMode === 'advanced');
        advSw.addEventListener('change', function () {
          if (advSw.checked) {
            advSw.checked = false;
            var ask = (typeof dialog === 'function')
              ? dialog({
                  title: 'Enable Advanced Settings?',
                  text: 'Advanced settings expose low-level BitTorrent engine, port, proxy, and disk-allocation options. Misconfiguring these can break connectivity or degrade performance.',
                  confirm: 'Enable Advanced',
                  cancel: 'Keep Standard',
                  danger: true
                })
              : Promise.resolve(confirm('Enable Advanced Settings?'));
            ask.then(function (ok) {
              if (!ok) return;
              advSw.checked = true;
              try { localStorage.setItem('kyoko_settings_mode', 'advanced'); } catch (_) {}
              document.body.classList.remove('mode-standard');
              document.body.classList.add('mode-advanced');
              if (typeof toast === 'function') toast('Advanced settings enabled', 'success');
            });
          } else {
            try { localStorage.setItem('kyoko_settings_mode', 'standard'); } catch (_) {}
            document.body.classList.remove('mode-advanced');
            document.body.classList.add('mode-standard');
            if (typeof toast === 'function') toast('Switched back to Standard settings', 'success');
          }
        });
      }

      /* Battery prefs sync to native KyokoService */
      var autoCloseSw = document.querySelector('[data-key="android_auto_close_idle"]');
      if (autoCloseSw) {
        autoCloseSw.addEventListener('change', function () {
          if (window.KyokoNative && window.KyokoNative.setBatteryPrefs) {
            window.KyokoNative.setBatteryPrefs(!!autoCloseSw.checked);
          }
        });
      }
    }

    window.KYOKO_ANDROID_UI = {
      applyFont: applyFont,
      pushLayer: pushLayer,
      animateSheet: animateSheet,
      attachSheetDrag: attachSheetDrag,
      closeAllMenus: closeAllMenus,
      cacheKey: _cacheKey,
      getCachedSearch: getCachedSearch,
      putCachedSearch: putCachedSearch,
      clearSearchCache: clearSearchCache,
      syncClearHistoryState: syncClearHistoryState
    };

    if (window.KYOKO) window.KYOKO.applyFont = applyFont;

    document.addEventListener('DOMContentLoaded', function () {
      initMenus();
      wireHistoryLongPress();
      initUploadSheet();
      initDocsChrome();
      initAndroidSettings();
    });
  })();
"""
