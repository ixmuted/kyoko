import json

from app.ui.scripts.details import DETAILS_MODAL_JS
from app.ui.assets import icon, illustration
from app.ui.tokens import page_shell

HISTORY_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); }, K = window.KYOKO;
  var ILL = __ILL_LIB__;
  var hp = 1, hasMore = true, loadSeq = 0, hasLoadedOnce = false, q = '', statusFilter = 'all', items = [], seenIds = new Set(), loading = false, sel = new Set(), selecting = false;
  var LIB_ST = {
    complete: ['Completed', 'ok', 'circle-check'],
    error: ['Failed', 'err', 'triangle-alert'],
    removed: ['Removed', 'plain', 'trash-2'],
    added: ['Added', 'active', 'plus'],
    uploaded: ['Published', 'active', 'upload'],
    bookmarked: ['Bookmarked', 'active', 'bookmark-filled']
  };
  var KEBAB_ICO = '<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">' +
    '<circle cx="5" cy="12" r="1.25" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.25" fill="currentColor" stroke="none"/>' +
    '<circle cx="19" cy="12" r="1.25" fill="currentColor" stroke="none"/></svg>';

  function libSkelHtml(n) {
    var out = '';
    for (var i = 0; i < (n || 3); i++) {
      var w1 = 48 + ((i * 17) % 34);
      var w2 = 24 + ((i * 11) % 22);
      out += '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:' + w1 + '%"></div><div class="sr-skel-bar" style="width:' + w2 + '%;height:9px"></div></div>';
    }
    return '<div class="sr-skel" style="padding:12px 0">' + out + '</div>';
  }
  function dl(url) {
    var u = String(url || '');
    if (!/^\/download(?:_file)?(?:\?|$|\/)/.test(u)) { toast('Invalid download URL', 'error'); return; }
    var a = document.createElement('a');
    a.href = u;
    a.download = '';
    document.body.appendChild(a); a.click(); a.remove();
  }
  function itemTs(h) {
    var v = h.finished_at || h.ts || 0;
    if (!v) return null;
    var n = Number(v);
    if (!isNaN(n) && n > 0) return new Date(n < 1e12 ? n * 1000 : n);
    var d = new Date(v);
    return isNaN(d.getTime()) ? null : d;
  }
  function dayKey(d) {
    if (!d) return 'unknown';
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  }
  function dayLabel(d) {
    if (!d) return 'Earlier';
    var now = new Date();
    var today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var target = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    var diff = Math.round((today - target) / 86400000);
    if (diff === 0) return 'Today';
    if (diff === 1) return 'Yesterday';
    var wk = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'][d.getDay()];
    var mo = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][d.getMonth()];
    var yr = d.getFullYear() !== now.getFullYear() ? (' ' + d.getFullYear()) : '';
    return wk + ', ' + d.getDate() + ' ' + mo + yr;
  }
  function fmtTime(d) {
    if (!d) return '';
    var h = d.getHours(), m = String(d.getMinutes()).padStart(2, '0');
    if ((K.timeFormat || '12h') === '24h') return String(h).padStart(2, '0') + ':' + m;
    return (h % 12 || 12) + ':' + m + ' ' + (h >= 12 ? 'PM' : 'AM');
  }
  function fmtFullDate(d) {
    if (!d) return '';
    try { return d.toLocaleDateString(undefined, { weekday: 'long', year: 'numeric', month: 'short', day: 'numeric' }); }
    catch (e) { return d.toDateString(); }
  }
  function fmtFullDateTime(d) {
    if (!d) return '';
    var s = String(d.getSeconds()).padStart(2, '0'), h = d.getHours(), m = String(d.getMinutes()).padStart(2, '0');
    var tm = (K.timeFormat || '12h') === '24h' ? (String(h).padStart(2, '0') + ':' + m + ':' + s) : ((h % 12 || 12) + ':' + m + ':' + s + ' ' + (h >= 12 ? 'PM' : 'AM'));
    return fmtFullDate(d) + ' · ' + tm;
  }
  function source(h) { return h.source_uri || h.magnet || ''; }
  function itemHash(h) { return h.info_hash || extractInfoHash(source(h)); }
  function find(id) { return items.filter(function (h) { return h.id === id; })[0]; }
  function copied(ok, what) { toast(ok ? what + ' copied' : 'Copy failed', ok ? 'success' : 'error'); }

  var readdBusy = new Set();
  async function readd(h) {
    var s = source(h);
    if (!s) { toast('No source link saved for this transfer', 'error'); return; }
    var key = (itemHash(h) || h.id || s).toLowerCase();
    if (readdBusy.has(key)) return;
    readdBusy.add(key);
    try {
      var r = await api('add', { text: s, category: h.category || 'Default' });
      if (r.ok) {
        if ((r.duplicates || 0) > 0 && !(r.added > 0)) {
          toast('Already in Workstation', 'info');
        } else {
          toast(navigator.onLine === false ? 'Added to queue' : 'Added to Workstation', 'success');
        }
      } else {
        toast(r.error || 'Could not add transfer', 'error');
      }
    } finally {
      readdBusy.delete(key);
    }
  }
  async function openFolder(h) {
    if (!h.save_path) return;
    var r = await act('open_in_folder', { path: h.save_path });
    toast(r.ok ? (r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder) : (r.error || 'Could not open folder'), r.ok ? 'success' : 'error');
  }

  /* ---------- Selection ---------- */
  function syncToolbar() {
    var emptyAll = !items.length && !q && statusFilter === 'all';
    el('hToolbar').classList.toggle('is-select', selecting);
    document.body.classList.toggle('is-selecting', selecting);
    el('hSelN').textContent = sel.size + ' selected';
    var msc = el('mbSelCount'); if (msc) msc.textContent = sel.size + ' selected';
    var msd = el('mbSelDel'), mst = el('mbSelToggleLbl');
    if (msd) msd.disabled = sel.size === 0;
    if (mst) mst.textContent = (items.length > 0 && sel.size >= items.length) ? 'Deselect all' : 'Select all';
    var hbd = el('hBulkDelete'); if (hbd) hbd.disabled = sel.size === 0;
    var smDis = !items.length && !selecting; el('hSelectMode').disabled = smDis; el('hSelectMode').classList.toggle('is-disabled', smDis); el('hSelectMode').setAttribute('aria-disabled', smDis ? 'true' : 'false');
    ['hClear', 'hClearInline'].forEach(function (id) {
      var b = el(id); if (b) { b.disabled = emptyAll; b.classList.toggle('is-disabled', emptyAll); b.setAttribute('aria-disabled', emptyAll ? 'true' : 'false'); }
    });
    var hs = document.querySelector('[data-hselect]');
    if (hs) { hs.disabled = !items.length; hs.classList.toggle('is-disabled', !items.length); hs.setAttribute('aria-disabled', !items.length ? 'true' : 'false'); }
  }
  function syncSelDom() {
    var box = el('libList');
    if (box && items.length) {
      box.classList.toggle('selecting', selecting);
      box.querySelectorAll('.job[data-hid]').forEach(function (row) {
        var on = sel.has(row.dataset.hid);
        row.classList.toggle('selected', on);
        var cb = row.querySelector('input[data-hsel]');
        if (cb && cb.checked !== on) cb.checked = on;
      });
    }
  }
  function setSelecting(on) {
    selecting = !!on;
    if (!selecting) sel.clear();
    syncToolbar(); syncSelDom();
  }
  window.__kyEnterSelect = function (id) {
    selecting = true;
    if (id) sel.add(id);
    syncToolbar(); syncSelDom();
  };
  window.__kyExitSelect = function () { if (selecting) setSelecting(false); };
  if (el('mbSelClose')) el('mbSelClose').addEventListener('click', function () { setSelecting(false); });
  if (el('mbSelDel')) el('mbSelDel').addEventListener('click', function () { if (el('hBulkDelete')) el('hBulkDelete').click(); });
  if (el('mbSelToggleAll')) el('mbSelToggleAll').addEventListener('click', function () {
    if (items.length > 0 && sel.size >= items.length) sel.clear();
    else items.forEach(function (h) { sel.add(h.id); });
    syncToolbar(); syncSelDom();
  });
  function toggleSel(id) {
    if (sel.has(id)) sel.delete(id); else sel.add(id);
    syncToolbar(); syncSelDom();
  }

  /* ---------- Rendering ---------- */
  function rowHtml(h) {
    var d = itemTs(h), src = source(h);
    var st = Object.prototype.hasOwnProperty.call(LIB_ST, h.status) ? LIB_ST[h.status] : [h.status || 'Unknown', 'plain', 'file'];
    var meta = [];
    if (h.category && h.category !== 'Default') meta.push('<span class="m">' + esc(h.category) + '</span>');
    if (h.size) meta.push('<span class="m lib-mob-size"><b>' + esc(fmtBytes(h.size)) + '</b></span>');
    var isBm = h.status === 'bookmarked';
    var cls = st[1] === 'plain' ? '' : ' st-' + st[1];
    return '<div class="job lib-row' + cls + (isBm ? ' bm-row' : '') + (sel.has(h.id) ? ' selected' : '') + '" data-hid="' + esc(h.id) + '">' +
      '<span class="job-check"><input type="checkbox" data-hsel="' + esc(h.id) + '"' + (sel.has(h.id) ? ' checked' : '') + ' aria-label="Select entry"></span>' +
      '<span class="job-ico" data-tip="' + esc(st[0]) + '" aria-label="' + esc(st[0]) + '">' + I(st[2], 18) + '</span>' +
      '<div class="job-info"><div class="job-line"><span class="job-name" title="' + esc(h.name) + '">' + esc(h.name || 'Untitled transfer') + '</span></div>' +
        (meta.length ? '<div class="job-meta">' + meta.join('') + '</div>' : '') + '</div>' +
      '<span class="job-sel-size">' + esc(h.size ? fmtBytes(h.size) : '--') + '</span>' +
      '<span class="job-time"' + (d ? ' data-tip="' + esc(fmtFullDateTime(d)) + '"' : '') + '>' + esc(fmtTime(d)) + '</span>' +
      '<div class="job-actions">' +
        (!isBm && src && !(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone()) ? '<button class="icon-btn sm" type="button" data-readd="' + esc(h.id) + '" title="' + (h.files_present === false ? 'Add again' : 'Restore') + '" aria-label="' + (h.files_present === false ? 'Add again' : 'Restore') + '">' + I(h.files_present === false ? 'download' : 'refresh-cw', 16) + '</button>' : '') +
        (!isBm && h.files_present !== false && h.save_path && !K.inColab ? '<button class="icon-btn sm" type="button" data-open-dir="' + esc(h.id) + '" data-tip="Open folder" aria-label="Open folder">' + I('folder-open', 16) + '</button>' : '') +
        '<button class="icon-btn sm" type="button" data-hk="' + esc(h.id) + '" title="More actions" aria-label="More actions">' + KEBAB_ICO + '</button>' +
      '</div></div>';
  }
  function renderList(animate) {
    var box = el('libList');
    var filtered = q || statusFilter !== 'all';
    document.body.classList.toggle('lib-is-empty', !items.length && !filtered); document.body.classList.toggle('lib-has-items', !!(items.length || filtered));
    if (!items.length) {
      box.className = '';
      var isMob = !!(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone());
      if (statusFilter === 'bookmarked' && !q) {
        box.innerHTML = '<div class="empty">' + (isMob ? '<div class="empty-ico-circle">' + I('bookmark', 24) + '</div>' : ILL) + '<h3>No bookmarked torrents</h3><p>Bookmark torrents from Search to save them here without starting a download.</p></div>';
        return;
      }
      box.innerHTML = isMob && !filtered
        ? '<div class="empty"><div class="empty-ico-circle">' + I('library', 24) + '</div><h3>Your library is empty</h3><p>Finished and past transfers will appear here.</p></div>'
        : '<div class="empty">' + ILL + '<h3>' + (filtered ? 'No matching entries' : 'Your library is empty') + '</h3><p>' + (filtered ? 'Try a different filter or search term.' : 'Finished, failed and removed transfers are kept here so you can find or re-add them later.') + '</p></div>';
      return;
    }
    if (statusFilter === 'bookmarked') {
      box.className = 'list-card' + (selecting ? ' selecting' : '');
      if (animate) { box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap'); }
      box.innerHTML = items.map(rowHtml).join('');
      return;
    }
    box.className = 'list-card' + (selecting ? ' selecting' : '');
    var groups = [], byKey = Object.create(null);
    items.forEach(function (h) {
      var d = itemTs(h), k = dayKey(d);
      if (!byKey[k]) { byKey[k] = { label: dayLabel(d), tip: fmtFullDate(d), rows: [] }; groups.push(byKey[k]); }
      byKey[k].rows.push(h);
    });
    if (animate) { box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap'); }
    box.innerHTML = groups.map(function (g) {
      var n = g.rows.length;
      return '<div class="group-head"><span class="group-date"' + (g.tip ? ' data-tip="' + esc(g.tip) + '"' : '') + '>' + esc(g.label) + '</span><span class="group-dot" aria-hidden="true">·</span><span class="n">' + n + (n === 1 ? ' item' : ' items') + '</span></div>' + g.rows.map(rowHtml).join('');
    }).join('');
  }

  var PAGE_SIZE = 25, WINDOW_MAX = 100, TOP_BTN_THRESHOLD = 100;
  var windowStart = 0, totalCount = 0;

  function scrollerEl() {
    var sheet = el('mSheetScroll');
    return (sheet && sheet.offsetParent !== null) ? sheet : null;
  }
  function firstRowPos() {
    var box = el('libList');
    if (!box) return 0;
    var sheet = scrollerEl();
    var viewTop = sheet ? sheet.getBoundingClientRect().top : 0;
    var rows = box.querySelectorAll('.job[data-hid]');
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].getBoundingClientRect().bottom > viewTop) return i;
    }
    return 0;
  }
  function syncTopBtn() {
    var btn = el('libTopBtn');
    if (!btn) return;
    var show = (windowStart + firstRowPos()) >= TOP_BTN_THRESHOLD;
    btn.classList.toggle('is-visible', show);
  }
  function scrollToTopSmooth() {
    var sheet = scrollerEl();
    if (windowStart > 0) {
      load('reset').then(function () {
        if (sheet) sheet.scrollTo({ top: 0, behavior: 'smooth' });
        else window.scrollTo({ top: 0, behavior: 'smooth' });
      });
    } else {
      if (sheet) sheet.scrollTo({ top: 0, behavior: 'smooth' });
      else window.scrollTo({ top: 0, behavior: 'smooth' });
    }
  }
  function syncTopSentinel(busy) {
    var s = el('libTopSentinel');
    if (!s) return;
    if (busy) {
      s.classList.remove('hidden');
      s.innerHTML = libSkelHtml(2);
    } else if (windowStart > 0 && items.length) {
      s.classList.remove('hidden');
      s.innerHTML = '';
    } else {
      s.classList.add('hidden');
      s.innerHTML = '';
    }
  }
  function syncSentinel(busy) {
    var s = el('libSentinel');
    if (!s) return;
    if (busy) {
      s.classList.remove('hidden');
      s.innerHTML = libSkelHtml(2);
    } else if (hasMore && items.length) {
      s.classList.remove('hidden');
      s.innerHTML = '';
    } else {
      s.classList.add('hidden');
      s.innerHTML = '';
    }
  }

  function anchorById(id) {
    if (!id) return null;
    var rows = document.querySelectorAll('#libList .job[data-hid]');
    for (var i = 0; i < rows.length; i++) {
      if (rows[i].getAttribute('data-hid') === id) return rows[i];
    }
    return null;
  }

  async function load(mode) {
    var kind = (mode === false || mode === 'down') ? 'down' : (mode === 'up' ? 'up' : (mode === 'refresh' ? 'refresh' : 'reset'));
    if (kind === 'down' && (loading || !hasMore)) return;
    if (kind === 'up' && (loading || windowStart <= 0)) return;
    var seq = ++loadSeq;
    loading = true;
    var fetchOff = 0, fetchSize = PAGE_SIZE;
    if (kind === 'reset') {
      syncTopSentinel(false);
      syncSentinel(false);
      var box0 = el('libList');
      if (box0 && !hasLoadedOnce) { box0.className = ''; box0.innerHTML = libSkelHtml(5); }
      fetchOff = 0;
    } else if (kind === 'down') {
      syncSentinel(true);
      fetchOff = windowStart + items.length;
    } else if (kind === 'up') {
      syncTopSentinel(true);
      fetchOff = Math.max(0, windowStart - PAGE_SIZE);
      fetchSize = Math.max(1, windowStart - fetchOff);
    } else {
      fetchOff = windowStart;
      fetchSize = Math.max(PAGE_SIZE, Math.min(WINDOW_MAX, items.length || PAGE_SIZE));
    }
    var r = await act('get_history', {
      query: q,
      category: 'all',
      status: statusFilter,
      sort: el('hSort').value,
      offset: fetchOff,
      page_size: fetchSize
    });
    if (seq !== loadSeq) return;
    loading = false;
    if (r.ok) hasLoadedOnce = true;
    if (!r.ok) {
      if (kind === 'down') hasMore = false;
      syncTopSentinel(false);
      syncSentinel(false);
      if (kind === 'reset') {
        el('libList').className = '';
        el('libList').innerHTML = '<div class="empty"><h3>Could not load the library</h3><p>' + esc(r.error || 'Check that the Kyoko engine is running.') + '</p></div>';
      }
      return;
    }
    var batch = r.items || [];
    totalCount = r.total != null ? Number(r.total) : batch.length;
    var serverOff = r.offset != null ? Number(r.offset) : fetchOff;
    if (kind === 'reset' || kind === 'refresh') {
      windowStart = serverOff;
      items = [];
      seenIds = new Set();
      batch.forEach(function (h) {
        if (h && h.id && !seenIds.has(h.id)) {
          seenIds.add(h.id);
          items.push(h);
        }
      });
      hasMore = r.has_more != null ? !!r.has_more : (windowStart + items.length) < totalCount;
      sel.forEach(function (id) { if (!seenIds.has(id)) sel.delete(id); });
      renderList(kind === 'reset');
    } else if (kind === 'down') {
      var prevTopId = null, prevTopY = 0;
      var freshDown = batch.filter(function (h) { return h && h.id && !seenIds.has(h.id); });
      var combinedDown = items.concat(freshDown);
      var dropTop = combinedDown.length > WINDOW_MAX ? (combinedDown.length - WINDOW_MAX) : 0;
      if (dropTop > 0) {
        var keepFirst = combinedDown[dropTop];
        prevTopId = keepFirst && keepFirst.id;
        var elKeep = anchorById(prevTopId);
        if (elKeep) prevTopY = elKeep.getBoundingClientRect().top;
        combinedDown = combinedDown.slice(dropTop);
        windowStart += dropTop;
      }
      items = combinedDown;
      seenIds = new Set(items.map(function (h) { return h.id; }));
      hasMore = r.has_more != null ? !!r.has_more : (windowStart + items.length) < totalCount;
      sel.forEach(function (id) { if (!seenIds.has(id)) sel.delete(id); });
      renderList(false);
      if (dropTop > 0 && prevTopId) {
        var elAfter = anchorById(prevTopId);
        if (elAfter) {
          var dy = elAfter.getBoundingClientRect().top - prevTopY;
          var sh = scrollerEl();
          if (sh) sh.scrollTop += dy; else window.scrollBy(0, dy);
        }
      }
    } else if (kind === 'up') {
      var curFirst = items[0];
      var anchorId = curFirst && curFirst.id;
      var oldEl = anchorById(anchorId);
      var oldY = oldEl ? oldEl.getBoundingClientRect().top : 0;
      var curIds = new Set(items.map(function (h) { return h.id; }));
      var freshUp = batch.filter(function (h) { return h && h.id && !curIds.has(h.id); });
      if (freshUp.length) {
        windowStart = Math.max(0, windowStart - freshUp.length);
        var combinedUp = freshUp.concat(items);
        if (combinedUp.length > WINDOW_MAX) {
          combinedUp = combinedUp.slice(0, WINDOW_MAX);
          hasMore = true;
        }
        items = combinedUp;
        seenIds = new Set(items.map(function (h) { return h.id; }));
        sel.forEach(function (id) { if (!seenIds.has(id)) sel.delete(id); });
        renderList(false);
        if (anchorId && oldEl) {
          var newEl = anchorById(anchorId);
          if (newEl) {
            var dyUp = newEl.getBoundingClientRect().top - oldY;
            var shUp = scrollerEl();
            if (shUp) shUp.scrollTop += dyUp; else window.scrollBy(0, dyUp);
          }
        }
      } else {
        windowStart = 0;
      }
    }
    syncToolbar();
    syncTopSentinel(false);
    syncSentinel(false);
    syncTopBtn();
    if (hasMore && typeof checkLazySentinel === 'function') {
      requestAnimationFrame(checkLazySentinel);
    }
  }

  /* Infinite lazy loading observers + back-to-top visibility */
  var sentinelEl = el('libSentinel');
  var topSentinelEl = el('libTopSentinel');
  function checkLazySentinel() {
    syncTopBtn();
    if (loading) return;
    var sheet = scrollerEl();
    var viewTop = sheet ? sheet.getBoundingClientRect().top : 0;
    var viewBottom = sheet ? sheet.getBoundingClientRect().bottom : window.innerHeight;
    if (hasMore && sentinelEl && !sentinelEl.classList.contains('hidden')) {
      if (sentinelEl.getBoundingClientRect().top <= viewBottom + 280) {
        load('down');
        return;
      }
    }
    if (windowStart > 0 && topSentinelEl && !topSentinelEl.classList.contains('hidden')) {
      if (topSentinelEl.getBoundingClientRect().bottom >= viewTop - 220) {
        load('up');
      }
    }
  }
  if (typeof IntersectionObserver !== 'undefined') {
    if (sentinelEl) {
      var ioDown = new IntersectionObserver(function (entries) {
        for (var i = 0; i < entries.length; i++) {
          if (entries[i].isIntersecting && hasMore && !loading) { load('down'); break; }
        }
      }, { rootMargin: '260px 0px' });
      ioDown.observe(sentinelEl);
    }
    if (topSentinelEl) {
      var ioUp = new IntersectionObserver(function (entries) {
        for (var j = 0; j < entries.length; j++) {
          if (entries[j].isIntersecting && windowStart > 0 && !loading) { load('up'); break; }
        }
      }, { rootMargin: '200px 0px' });
      ioUp.observe(topSentinelEl);
    }
  }
  window.addEventListener('scroll', checkLazySentinel, { passive: true });
  var mSheetEl = el('mSheetScroll');
  if (mSheetEl) mSheetEl.addEventListener('scroll', checkLazySentinel, { passive: true });
  var topBtnEl = el('libTopBtn');
  if (topBtnEl) topBtnEl.addEventListener('click', scrollToTopSmooth);

  function openLibraryDetails(h) {
    window.__kyOpenLibraryDetails(h, { source: source, hash: itemHash, ts: itemTs, fmtDate: fmtFullDateTime, states: LIB_ST });
  }

  async function toggleBookmark(h) {
    var src = source(h), ih = itemHash(h);
    if (!src && !ih) { toast('No magnet link or infohash saved for this entry', 'error'); return null; }
    var res = await act('bookmark_torrent', {
      name: h.name || 'Torrent',
      magnet: src,
      info_hash: ih,
      size: h.size || 0,
      category: h.category || 'Default',
      source: 'Library'
    });
    if (res && res.ok) {
      h.bookmarked = !!res.bookmarked;
      toast(res.bookmarked ? 'Saved to Bookmarks' : 'Removed from Bookmarks', 'success');
      load(true);
      if (window.refreshSidebarRecents) window.refreshSidebarRecents();
    } else {
      toast((res && res.error) || 'Could not update bookmark', 'error');
    }
    return res;
  }

  /* ---------- Events ---------- */
  document.addEventListener('change', function (e) {
    var c = e.target.getAttribute && e.target.getAttribute('data-hsel');
    if (c) toggleSel(c);
  });
  document.addEventListener('click', function (e) {
    var mbHistBtn = e.target.closest('#mbHistSearch');
    if (mbHistBtn) {
      var openS = !document.body.classList.contains('hist-search-open');
      document.body.classList.toggle('hist-search-open', openS);
      mbHistBtn.setAttribute('aria-expanded', openS ? 'true' : 'false');
      var hsi = el('hSearch');
      if (openS) {
        var sc = el('mSheetScroll');
        if (sc && sc.scrollTop > 4) sc.scrollTop = 0;
        if (hsi) requestAnimationFrame(function () { try { hsi.focus({ preventScroll: true }); } catch (err) { try { hsi.focus(); } catch (e2) {} } });
      } else if (hsi) {
        try { hsi.blur(); } catch (err) {}
      }
      return;
    }
    var hfilt = e.target.closest('[data-hfilter]');
    if (hfilt) {
      statusFilter = hfilt.getAttribute('data-hfilter') || 'all';
      $$('[data-hfilter]').forEach(function (x) { x.classList.toggle('is-active', x === hfilt); });
      $$('[data-lib-status]').forEach(function (t) {
        var on = t.dataset.libStatus === statusFilter;
        t.classList.toggle('active', on);
        t.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      sel.clear(); load(true);
      return;
    }
    var tab = e.target.closest('[data-lib-status]');
    if (tab) {
      if (tab.dataset.libStatus === statusFilter) return;
      statusFilter = tab.dataset.libStatus;
      $$('[data-lib-status]').forEach(function (t) {
        var on = t === tab;
        t.classList.toggle('active', on);
        t.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      sel.clear(); load(true);
      return;
    }
    var sdL = e.target.closest('[data-lib-det-seed]');
    if (sdL) {
      var hs = find(sdL.dataset.libDetSeed);
      if (hs) {
        (async function () {
          var r = await act('toggle_history_seed', { entry_id: hs.id, enable: !hs.seeding });
          toast(r.ok ? (r.seeding ? 'Seeding started' : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error');
          if (r.ok) {
            hs.seeding = !!r.seeding;
            sdL.classList.toggle('primary', !hs.seeding);
            sdL.innerHTML = I(hs.seeding ? 'pause' : 'sprout', 15) + '<span>' + (hs.seeding ? 'Stop seeding' : 'Start seeding') + '</span>';
            load(true);
          }
        })();
      }
      return;
    }
    var re = e.target.closest('[data-readd], [data-lib-det-readd]');
    if (re) { var h1 = find(re.dataset.readd || re.dataset.libDetReadd); if (h1) { var dm = document.querySelector('.modal-backdrop [data-dlg-close]'); if (dm) dm.click(); readd(h1); } return; }
    var bmL = e.target.closest('[data-lib-det-bm]');
    if (bmL) {
      var hbm = find(bmL.dataset.libDetBm);
      if (hbm) {
        toggleBookmark(hbm).then(function (r) {
          if (r && r.ok) {
            var on = !!r.bookmarked;
            bmL.classList.toggle('is-bookmarked', on);
            bmL.innerHTML = I(on ? 'bookmark-filled' : 'bookmark', 15) + '<span>' + (on ? 'Remove bookmark' : 'Bookmark') + '</span>';
          }
        });
      }
      return;
    }
    var cpL = e.target.closest('[data-lib-det-copy]');
    if (cpL) { var hc = find(cpL.dataset.libDetCopy); if (hc) copyText(source(hc)).then(function (ok) { copied(ok, 'Magnet'); }); return; }
    var odL = e.target.closest('[data-lib-det-open]');
    if (odL) { var ho = find(odL.dataset.libDetOpen); if (ho) openFolder(ho); return; }
    var qrB = e.target.closest('[data-lib-det-qr]');
    if (qrB) { var hq = find(qrB.dataset.libDetQr); if (hq) { var dm2 = document.querySelector('.modal-backdrop [data-dlg-close]'); if (dm2) dm2.click(); setTimeout(function () { openQrModal(hq.name, source(hq), itemHash(hq)); }, 180); } return; }
    var shB = e.target.closest('[data-lib-det-share]');
    if (shB) { var hsh = find(shB.dataset.libDetShare); if (hsh) { var shSrc = source(hsh); if (shSrc) { if (navigator.share) { navigator.share({ title: hsh.name || 'Torrent', text: shSrc }).catch(function () {}); } else { copyText(shSrc).then(function (ok) { copied(ok, 'Link'); }); } } } return; }
    var rnB = e.target.closest('[data-lib-det-rename]');
    if (rnB) { var hrn = find(rnB.dataset.libDetRename); if (hrn) { var dm3 = document.querySelector('.modal-backdrop [data-dlg-close]'); if (dm3) dm3.click(); setTimeout(async function () { var n = await promptDialog({ title: 'Rename bookmark', label: 'Name', value: hrn.name, maxlength: 180 }); if (n && n.trim()) { var res = await act('rename_history', { entry_id: hrn.id, name: n.trim() }); toast(res.ok ? 'Renamed' : (res.error || 'Rename failed'), res.ok ? 'success' : 'error'); if (res.ok) { load(true); if (window.refreshSidebarRecents) window.refreshSidebarRecents(); } } }, 180); } return; }
    var detBtn = e.target.closest('[data-hdet]');
    if (detBtn) { var hd = find(detBtn.dataset.hdet); if (hd) openLibraryDetails(hd); return; }
    var od = e.target.closest('[data-open-dir]');
    if (od) { var h2 = find(od.dataset.openDir); if (h2) openFolder(h2); return; }
    var k = e.target.closest('[data-hk]');
    if (k) {
      var h = find(k.dataset.hk);
      if (!h) return;
      var src = source(h), ih = itemHash(h), hasFiles = h.files_present !== false;
      if (h.status === 'bookmarked') {
        KMenu.open(k, [
          { label: 'Add', icon: 'download', hidden: !src, onClick: function () { readd(h); } },
          { label: 'Copy magnet', icon: 'torrent', hidden: !src, onClick: function () { copyText(src).then(function (ok) { copied(ok, 'Magnet'); }); } },
          { label: 'Share link', icon: 'link', hidden: !src, onClick: function () {
            if (navigator.share) { navigator.share({ title: h.name || 'Torrent', text: src }).catch(function () {}); }
            else { copyText(src).then(function (ok) { copied(ok, 'Link'); }); }
          } },
          { label: 'QR code', icon: 'qr-code', hidden: !src && !ih, onClick: function () { openQrModal(h.name, src, ih); } },
          { label: 'Rename', icon: 'edit', onClick: async function () {
            var n = await promptDialog({ title: 'Rename bookmark', label: 'Name', value: h.name, maxlength: 180 });
            if (n && n.trim()) {
              var res = await act('rename_history', { entry_id: h.id, name: n.trim() });
              toast(res.ok ? 'Renamed' : (res.error || 'Rename failed'), res.ok ? 'success' : 'error');
              if (res.ok) { load(true); if (window.refreshSidebarRecents) window.refreshSidebarRecents(); }
            }
          } },
          { sep: true },
          { label: 'Delete', icon: 'trash-2', danger: true, onClick: async function () {
            var ok = await dialog({ title: 'Delete bookmark?', text: h.name + ' will be removed from your bookmarks.', danger: true, confirm: 'Delete' });
            if (!ok) return;
            var res = await act('delete_history', { entry_id: h.id });
            toast(res.ok ? 'Bookmark deleted' : (res.error || 'Delete failed'), res.ok ? 'success' : 'error');
            load(true);
            if (window.refreshSidebarRecents) window.refreshSidebarRecents();
          } }
        ]);
        return;
      }
      KMenu.open(k, [
        { label: 'Transfer details', icon: 'info', onClick: function () { openLibraryDetails(h); } },
        { sep: true },
        { label: h.seeding ? 'Stop seeding' : 'Start seeding', icon: h.seeding ? 'pause' : 'sprout', hidden: !src || (!hasFiles && !h.seeding), onClick: async function () {
          var r = await act('toggle_history_seed', { entry_id: h.id, enable: !h.seeding });
          toast(r.ok ? (r.seeding ? 'Seeding started' : 'Seeding stopped') : (r.error || 'Action failed'), r.ok ? 'success' : 'error');
          if (r.ok) load(true);
        } },
        { label: hasFiles ? 'Restore' : 'Add again', icon: hasFiles ? 'refresh-cw' : 'download', hidden: !src, onClick: function () { readd(h); } },
        { label: h.bookmarked ? 'Remove bookmark' : 'Bookmark', icon: h.bookmarked ? 'bookmark-filled' : 'bookmark', hidden: !src && !ih, onClick: function () { toggleBookmark(h); } },
        { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename entry', label: 'Name', value: h.name, maxlength: 180 }); if (n && n.trim()) { var res = await act('rename_history', { entry_id: h.id, name: n.trim() }); toast(res.ok ? 'Renamed' : (res.error || 'Rename failed'), res.ok ? 'success' : 'error'); if (res.ok) { load(true); if (window.refreshSidebarRecents) window.refreshSidebarRecents(); } } } },
        { label: 'Open folder', icon: 'folder-open', hidden: !hasFiles || !h.save_path || !!K.inColab, onClick: function () { openFolder(h); } },
        { label: 'Copy magnet', icon: 'torrent', hidden: !src, onClick: function () { copyText(src).then(function (ok) { copied(ok, 'Magnet'); }); } },
        { label: 'Copy infohash', icon: 'hash', hidden: !ih, onClick: function () { copyText(ih).then(function (ok) { copied(ok, 'Infohash'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !src && !ih, onClick: function () { openQrModal(h.name, src, ih); } },
        { label: 'Download .torrent', icon: 'download', hidden: !h.torrent_path, onClick: function () {
          var b = btoa(unescape(encodeURIComponent(h.torrent_path))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
          dl('/download?p=' + encodeURIComponent(b));
        } },
        { label: 'Select', icon: 'list-checks', onClick: function () { selecting = true; sel.add(h.id); syncToolbar(); renderList(false); syncSelDom(); } },
        { sep: true },
        { label: 'Delete', icon: 'trash-2', danger: true, onClick: async function () {
          var delText = h.seeding
            ? (h.name + ' will be removed from your library and stop seeding.')
            : (h.name + ' will be removed from your library. Downloaded files stay on disk.');
          var ok = await dialog({ title: 'Delete history entry?', text: delText, danger: true, confirm: 'Delete' });
          if (!ok) return;
          var res = await act('delete_history', { entry_id: h.id });
          toast(res.ok ? 'Entry deleted' : (res.error || 'Delete failed'), res.ok ? 'success' : 'error');
          load(true);
          if (window.refreshSidebarRecents) window.refreshSidebarRecents();
        } }
      ]);
      return;
    }
    var row = e.target.closest('.job[data-hid]');
    if (row && !e.target.closest('button, a, input, .menu-pop, .job-actions')) {
      if (selecting) { toggleSel(row.dataset.hid); return; }
      if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) {
        var item = find(row.dataset.hid);
        if (item) openLibraryDetails(item);
      }
    }
  });

  el('hSelectMode').addEventListener('click', function () { setSelecting(!selecting); });
  el('hSelDone').addEventListener('click', function () { setSelecting(false); });
  el('hSelAll').addEventListener('click', function () { items.forEach(function (h) { sel.add(h.id); }); syncToolbar(); syncSelDom(); });
  el('hSelNone').addEventListener('click', function () { sel.clear(); syncToolbar(); syncSelDom(); });
  el('hBulkDelete').addEventListener('click', async function () {
    var ids = Array.from(sel), n = ids.length;
    if (!n) return;
    var allBm = ids.every(function (id) { var it = find(id); return it && it.status === 'bookmarked'; });
    var ok = await dialog({
      title: allBm
        ? ('Delete ' + n + ' ' + (n === 1 ? 'bookmark' : 'bookmarks') + '?')
        : ('Delete ' + n + ' ' + (n === 1 ? 'entry' : 'entries') + '?'),
      danger: true, confirm: 'Delete',
      text: allBm
        ? 'They will be removed from your bookmarks.'
        : 'They are removed from your library only. Downloaded files stay on disk.'
    });
    if (!ok) return;
    var r = await act('bulk_delete_history', { entry_ids: ids });
    toast(r.ok ? 'Deleted ' + (r.removed != null ? r.removed : n) : (r.error || 'Delete failed'), r.ok ? 'success' : 'error');
    sel.clear(); selecting = false; load(true);
    if (window.refreshSidebarRecents) window.refreshSidebarRecents();
  });

  var CLEAR_RANGES = [['hour', 'Last hour'], ['day', 'Last 24 hours'], ['week', 'Last 7 days'], ['old', 'Older than 30 days'], ['all', 'All time']];
  async function clearHistoryFlow() {
    var range = 'all', typed = '';
    var opts = CLEAR_RANGES.map(function (o) { return '<option value="' + o[0] + '"' + (o[0] === 'all' ? ' selected' : '') + '>' + o[1] + '</option>'; }).join('');
    var ok = await dialog({
      title: 'Clear history', danger: true, confirm: 'Clear history',
      text: 'Choose how much of your library (including bookmarks) to remove. Downloaded files stay on disk.',
      html: '<div class="field"><label for="clrRange">Time range</label><select id="clrRange">' + opts + '</select></div>' +
        '<div class="field" id="clrTypeWrap"><label for="clearConfirmIn">Type CLEAR to confirm</label><input id="clearConfirmIn" class="input mono" placeholder="CLEAR" autocomplete="off"></div>',
      onOpen: function (card) {
        var rs = card.querySelector('#clrRange'), inp = card.querySelector('#clearConfirmIn'), btn = card.querySelector('.modal-actions .danger');
        function sync() {
          range = rs.value; typed = inp.value.trim();
          if (btn) btn.disabled = typed.toUpperCase() !== 'CLEAR';
        }
        rs.addEventListener('change', sync); inp.addEventListener('input', sync); sync();
      }
    });
    if (!ok || typed.toUpperCase() !== 'CLEAR') return;
    var now = Date.now() / 1000, r;
    if (range === 'all') r = await act('clear_history', {});
    else {
      var span = { hour: [now - 3600, now], day: [now - 86400, now], week: [now - 7 * 86400, now], old: [0, now - 30 * 86400] }[range];
      r = await act('delete_history_range', { start_ts: span[0], end_ts: span[1] });
    }
    toast(r.ok ? (range === 'all' ? 'History cleared' : 'Removed ' + (r.removed || 0) + ' entries') : (r.error || 'Could not clear history'), r.ok ? 'success' : 'error');
    sel.clear(); load(true);
    if (window.refreshSidebarRecents) window.refreshSidebarRecents();
  }
  ['hClearInline', 'hClear'].forEach(function (id) { if (el(id)) el(id).addEventListener('click', clearHistoryFlow); });

  var searchIn = el('hQ');
  var barQ = el('hSearch'), barClr = el('hSearchClear'), barTimer = null;
  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      var tgt = (searchIn && searchIn.offsetParent !== null) ? searchIn : ((barQ && barQ.offsetParent !== null) ? barQ : null);
      if (tgt) { e.preventDefault(); tgt.focus(); tgt.select(); }
    }
  });
  window.__escStack.push(function () { if (selecting) { setSelecting(false); return true; } return false; });
  bindSearch(el('hSearchDesk'), function (v) { q = v; sel.clear(); load(true); }, 220);
  /* phone top bar: search pill, sort/clear/select kebab (drives the same state as the desktop toolbar) */
  if (barQ) {
    barQ.addEventListener('input', function () {
      if (barClr) barClr.hidden = !barQ.value;
      clearTimeout(barTimer); barTimer = setTimeout(function () { q = barQ.value.trim(); sel.clear(); load(true); }, 220);
    });
    if (barClr) barClr.addEventListener('click', function () { barQ.value = ''; barClr.hidden = true; q = ''; sel.clear(); load(true); barQ.focus(); });
  }
  var HSORT = { added_desc: 'newest', added_asc: 'oldest', name: 'name', size_desc: 'largest' };
  var sortWrap = el('hSortWrap');
  if (sortWrap) sortWrap.addEventListener('click', function (e) {
    var b = e.target.closest('[data-hsort]');
    if (b) {
      el('hSort').value = HSORT[b.dataset.hsort] || 'newest'; el('hSort').dispatchEvent(new Event('change', { bubbles: true }));
      $$('[data-hsort]', sortWrap).forEach(function (x) { x.classList.toggle('is-active', x === b); });
      return;
    }
    if (e.target.closest('[data-hselect]')) setSelecting(true);
  });
  el('hSort').addEventListener('change', function () { load(true); });

  function findHistoryRow(hid, name) {
    if (hid) {
      var rows = document.querySelectorAll('.job[data-hid]');
      for (var i = 0; i < rows.length; i++) {
        if (rows[i].getAttribute('data-hid') === hid) return rows[i];
      }
    }
    if (name) {
      var low = String(name).trim().toLowerCase();
      for (var j = 0; j < items.length; j++) {
        if (String(items[j].name || '').trim().toLowerCase() === low) {
          var byId = document.querySelectorAll('.job[data-hid]');
          for (var k = 0; k < byId.length; k++) {
            if (byId[k].getAttribute('data-hid') === items[j].id) return byId[k];
          }
        }
      }
    }
    return null;
  }

  window.__kyFocusHistoryRecent = function (hid, name) {
    var row = findHistoryRow(hid, name);
    if (row) {
      if (typeof window.scrollToRecentRow === 'function') window.scrollToRecentRow(row);
      return;
    }
    q = String(name || '').trim();
    if (searchIn) searchIn.value = q;
    if (barQ) { barQ.value = q; if (barClr) barClr.hidden = !q; }
    sel.clear();
    load(true).then(function () {
      var target = findHistoryRow(hid, name);
      if (target && typeof window.scrollToRecentRow === 'function') window.scrollToRecentRow(target);
    });
  };

  var initHid = '';
  try {
    var husp = new URLSearchParams(location.search || '');
    var hqParam = (husp.get('q') || '').trim();
    initHid = (husp.get('hid') || '').trim();
    if (hqParam) {
      q = hqParam;
      if (searchIn) searchIn.value = q;
      if (barQ) { barQ.value = q; if (barClr) barClr.hidden = !q; }
    }
    if ((hqParam || initHid) && history.replaceState) {
      history.replaceState(null, '', location.pathname);
    }
  } catch (e) {}

  load(true).then(function () {
    if (initHid || q) {
      var target = findHistoryRow(initHid, q);
      if (target && typeof window.scrollToRecentRow === 'function') window.scrollToRecentRow(target);
    }
  });
})();
""".replace("__ILL_LIB__", json.dumps(illustration("library")))

def render_history_page(manager, port, token, search_box_fn=None, pager_fn=None):
    s = dict(manager.settings)
    try:
        with manager.lock:
            has_hist = len(manager.history) > 0
    except Exception:
        has_hist = len(getattr(manager, "history", None) or ()) > 0
    if has_hist:
        lib_initial = (
            '<div class="sr-skel sr-skel-delayed" style="padding:12px 0">'
            '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:52%"></div><div class="sr-skel-bar" style="width:28%;height:9px"></div></div>'
            '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:68%"></div><div class="sr-skel-bar" style="width:36%;height:9px"></div></div>'
            '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:44%"></div><div class="sr-skel-bar" style="width:22%;height:9px"></div></div>'
            '</div>'
        )
    else:
        lib_initial = f'<div class="empty">{illustration("library")}<h3>Your library is empty</h3><p>Completed and removed transfers will appear here.</p></div>'
    body = f"""
<div class="page">
  <header class="page-head">
    <div class="page-head-text">
      <h1 class="page-title">Library</h1>
      <p class="page-sub">Everything Kyoko has transferred, ready to find or re-add.</p>
    </div>
    <div class="page-actions">
      <button type="button" class="btn" id="hSelectMode">{icon("list-checks", 16)}<span>Select</span></button>
      <button type="button" class="btn danger" id="hClearInline">{icon("eraser", 16)}<span>Clear history</span></button>
    </div>
  </header>

  <div class="hist-mobile-search-wrap" id="hMobSearchWrap">
    <label class="mb-search" for="hSearch">
      <span class="mb-search-ico" aria-hidden="true">{icon("search", 18)}</span>
      <input type="search" id="hSearch" placeholder="Search library" aria-label="Search library" autocomplete="off" spellcheck="false">
      <button type="button" class="mb-search-clear" id="hSearchClear" aria-label="Clear search" hidden>{icon("x", 16)}</button>
    </label>
  </div>
  <div class="toolbar" id="hToolbar">
    <div class="tb-group" data-when="normal">
      <div class="utabs" role="tablist" aria-label="Filter library">
        <button type="button" class="utab active" role="tab" aria-selected="true" data-lib-status="all">All</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="bookmarked">Bookmarks</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="complete">Completed</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="error">Failed</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="removed">Removed</button>
      </div>
    </div>
    <div class="tb-group hist-desk-only" data-when="normal">
      <div class="search-field" id="hSearchDesk">
        <span class="search-ico">{icon("search", 15)}</span>
        <input id="hQ" type="text" placeholder="Search library" aria-label="Search library" autocomplete="off">
        <button type="button" class="clear" aria-label="Clear search">{icon("x-sm", 13)}</button>
      </div>
      <select id="hSort" aria-label="Sort library" data-w="150px">
        <option value="newest">Newest first</option>
        <option value="oldest">Oldest first</option>
        <option value="largest">Largest first</option>
        <option value="name">Name</option>
      </select>
    </div>
    <div class="tb-group" data-when="select">
      <span class="sel-count" id="hSelN">0 selected</span>
      <button class="btn sm ghost" id="hSelAll" type="button">Select all</button>
      <button class="btn sm ghost" id="hSelNone" type="button">Clear</button>
    </div>
    <div class="tb-group" data-when="select">
      <button class="btn sm danger" id="hBulkDelete" type="button">{icon("trash-2", 14)}<span>Delete</span></button>
      <button class="btn sm primary" id="hSelDone" type="button">Done</button>
    </div>
  </div>

  <div id="libTopSentinel" class="lib-sentinel hidden" aria-hidden="true"></div>
  <div id="libList" data-sel-heading="Library">
    {lib_initial}
  </div>
  <div id="libSentinel" class="lib-sentinel hidden" aria-hidden="true"></div>
  <button type="button" class="ky-top-btn" id="libTopBtn" aria-label="Back to top" title="Back to top">{icon("arrow-up", 18)}</button>
</div>"""
    return page_shell("Library", "history", body, DETAILS_MODAL_JS + "\n" + HISTORY_JS, settings=s, token=token)
