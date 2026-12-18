# kyoko/page_history.py — Library (/history): Claude Chats-style top search pill + sort button,
# disabled Clear History when empty, 460ms mobile long-press multiselect + floating action bar,
# and date-grouped rows.

import json

from kyoko.ui_icons import icon, illustration
from kyoko.ui_tokens import page_shell

HISTORY_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); }, K = window.KYOKO;
  var ILL = __ILL_LIB__;
  var hp = 1, q = '', statusFilter = 'all', hSortVal = 'newest', items = [], totalAll = 0, loading = false, sel = new Set(), selecting = false;
  var LIB_ST = {
    complete: ['Completed', 'ok', 'circle-check'],
    error: ['Failed', 'err', 'triangle-alert'],
    removed: ['Removed', 'plain', 'trash-2'],
    added: ['Added', 'active', 'plus'],
    uploaded: ['Published', 'active', 'upload']
  };

  function dl(url) {
    var a = document.createElement('a');
    a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(K.token);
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
    return wk + ' ' + d.getDate() + ' ' + mo + yr;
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
    return fmtFullDate(d) + ' \u00b7 ' + tm;
  }
  function source(h) { return h.source_uri || h.magnet || ''; }
  function itemHash(h) { return h.info_hash || extractInfoHash(source(h)); }
  function find(id) { return items.filter(function (h) { return h.id === id; })[0]; }
  function copied(ok, what) { toast(ok ? what + ' copied' : 'Copy failed', ok ? 'success' : 'error'); }

  function syncClearHistoryState(totalCount) {
    var empty = !totalCount || totalCount <= 0;
    ['hClear', 'hClearInline'].forEach(function (id) {
      var btn = el(id);
      if (!btn) return;
      btn.disabled = empty;
      btn.setAttribute('aria-disabled', empty ? 'true' : 'false');
      btn.classList.toggle('is-disabled', empty);
    });
  }

  async function readd(h) {
    var s = source(h);
    if (!s) { toast('No source link saved for this transfer', 'error'); return; }
    var r = await api('add', { text: s, category: h.category || 'Default' });
    toast(r.ok ? 'Added to Workstation' : (r.error || 'Could not re-add'), r.ok ? 'success' : 'error');
  }
  async function openFolder(h) {
    if (!h.save_path) return;
    var r = await act('open_in_folder', { path: h.save_path });
    toast(r.ok ? (r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder) : (r.error || 'Could not open folder'), r.ok ? 'success' : 'error');
  }

  /* ---------- Selection + Floating Mobile Selection Bar ---------- */
  function selectedItems() { return items.filter(function (h) { return sel.has(h.id); }); }
  function syncToolbar() {
    var tb = el('hToolbar'); if (tb) tb.classList.toggle('is-select', selecting);
    if (el('hSelN')) el('hSelN').textContent = sel.size + ' selected';
    if (el('hFloatCount')) el('hFloatCount').textContent = sel.size + ' selected';
    ['hBulkReadd', 'hBulkCopy', 'hBulkDelete', 'hFloatReadd', 'hFloatCopy', 'hFloatDelete'].forEach(function (id) {
      if (el(id)) el(id).disabled = sel.size === 0;
    });
    if (el('hSelectMode')) el('hSelectMode').classList.toggle('hidden', !items.length && !selecting);
    var fb = el('hFloatBar');
    if (fb) fb.hidden = !selecting;
  }
  function setSelecting(on) {
    selecting = !!on;
    if (!selecting) sel.clear();
    syncToolbar(); renderList();
  }
  function toggleSel(id) {
    if (sel.has(id)) sel.delete(id); else sel.add(id);
    if (selecting && sel.size === 0 && window.innerWidth < 900) selecting = false;
    syncToolbar(); renderList();
  }

  /* ---------- Rendering ---------- */
  function rowHtml(h) {
    var d = itemTs(h), src = source(h);
    var st = LIB_ST[h.status] || [h.status || 'Unknown', 'plain', 'file'];
    var meta = [];
    if (h.size) meta.push('<span class="m"><b>' + esc(fmtBytes(h.size)) + '</b></span>');
    if (h.category && h.category !== 'Default') meta.push('<span class="m">' + esc(h.category) + '</span>');
    if (!meta.length) meta.push('<span class="m">No size recorded</span>');
    var cls = st[1] === 'plain' ? '' : ' st-' + st[1];
    return '<div class="job' + cls + (sel.has(h.id) ? ' selected' : '') + '" data-hid="' + esc(h.id) + '">' +
      '<span class="job-check"><input type="checkbox" data-hsel="' + esc(h.id) + '"' + (sel.has(h.id) ? ' checked' : '') + ' aria-label="Select entry"></span>' +
      '<span class="job-ico">' + I(st[2], 18) + '</span>' +
      '<div class="job-info"><div class="job-line"><span class="job-name" title="' + esc(h.name) + '">' + esc(h.name || 'Untitled transfer') + '</span>' +
        '<span class="pill ' + st[1] + '">' + esc(st[0]) + '</span></div><div class="job-meta">' + meta.join('') + '</div></div>' +
      '<span class="job-time"' + (d ? ' data-tip="' + esc(fmtFullDateTime(d)) + '"' : '') + '>' + esc(fmtTime(d)) + '</span>' +
      '<div class="job-actions">' +
        (src ? '<button class="icon-btn sm" type="button" data-readd="' + esc(h.id) + '" title="Re-add to Workstation" aria-label="Re-add">' + I('plus', 16) + '</button>' : '') +
        (h.save_path && !K.inColab && !/KyokoAndroid/i.test(navigator.userAgent || '') && !(window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches) ? '<button class="icon-btn sm" type="button" data-open-dir="' + esc(h.id) + '" data-tip="Open folder" aria-label="Open folder">' + I('folder-open', 16) + '</button>' : '') +
        '<button class="icon-btn sm" type="button" data-hk="' + esc(h.id) + '" title="More actions" aria-label="More actions">' + I('more-vertical', 16) + '</button>' +
      '</div></div>';
  }
  function renderList() {
    var box = el('libList');
    if (!items.length) {
      box.className = '';
      var filtered = q || statusFilter !== 'all';
      box.innerHTML = '<div class="empty">' + ILL + '<h3>' + (filtered ? 'No matching entries' : 'Your library is empty') + '</h3><p>' +
        (filtered ? 'Try a different filter or search term.' : 'Finished, failed and removed transfers are kept here so you can find or re-add them later.') + '</p></div>';
      return;
    }
    box.className = 'list-card' + (selecting ? ' selecting' : '');
    var groups = [], byKey = {};
    items.slice(0, 40).forEach(function (h) {
      var d = itemTs(h), k = dayKey(d);
      if (!byKey[k]) { byKey[k] = { label: dayLabel(d), tip: fmtFullDate(d), rows: [] }; groups.push(byKey[k]); }
      byKey[k].rows.push(h);
    });
    box.innerHTML = groups.map(function (g) {
      return '<div class="group-head"><span class="group-date"' + (g.tip ? ' data-tip="' + esc(g.tip) + '"' : '') + '>' + esc(g.label) + '</span><span class="n">' + g.rows.length + '</span></div>' + g.rows.map(rowHtml).join('');
    }).join('');
  }

  async function load(p) {
    if (loading) return;
    loading = true;
    hp = Math.max(1, p || 1);
    var r = await act('get_history', { query: q, category: 'all', status: statusFilter, sort: hSortVal, page: hp, page_size: 40 });
    loading = false;
    var pager = el('hPager');
    if (!r.ok) {
      el('libList').className = '';
      el('libList').innerHTML = '<div class="empty"><h3>Could not load the library</h3><p>' + esc(r.error || 'Check that the Kyoko engine is running.') + '</p></div>';
      syncClearHistoryState(0);
      return;
    }
    items = r.items || [];
    totalAll = (r.total != null) ? Number(r.total) : items.length;
    var ids = new Set(items.map(function (h) { return h.id; }));
    sel.forEach(function (id) { if (!ids.has(id)) sel.delete(id); });
    renderList(); syncToolbar(); syncClearHistoryState(totalAll);
    if ((r.total_pages || 1) > 1) {
      pager.classList.remove('hidden');
      el('hInfo').textContent = 'Page ' + hp + ' of ' + r.total_pages;
      el('hPrev').disabled = hp <= 1;
      el('hNext').disabled = hp >= r.total_pages;
    } else pager.classList.add('hidden');
  }

  /* ---------- Mobile Long-Press (460ms) Multiselect ---------- */
  var lpTimer = null, lpStartX = 0, lpStartY = 0, lpFired = false;
  var libEl = el('libList');
  if (libEl) {
    libEl.addEventListener('pointerdown', function (e) {
      if (e.pointerType === 'mouse') return;
      if (e.target.closest('button, a, input')) return;
      var row = e.target.closest('.job[data-hid]');
      if (!row) return;
      lpStartX = e.clientX; lpStartY = e.clientY; lpFired = false;
      clearTimeout(lpTimer);
      lpTimer = setTimeout(function () {
        lpFired = true;
        if (navigator.vibrate) try { navigator.vibrate(18); } catch (er) {}
        selecting = true;
        sel.add(row.dataset.hid);
        syncToolbar(); renderList();
      }, 460);
    }, { passive: true });
    libEl.addEventListener('pointermove', function (e) {
      if (!lpTimer) return;
      if (Math.hypot(e.clientX - lpStartX, e.clientY - lpStartY) > 10) { clearTimeout(lpTimer); lpTimer = null; }
    }, { passive: true });
    ['pointerup', 'pointercancel', 'pointerleave'].forEach(function (ev) {
      libEl.addEventListener(ev, function () { clearTimeout(lpTimer); lpTimer = null; }, { passive: true });
    });
    libEl.addEventListener('contextmenu', function (e) {
      if (e.target.closest('.job[data-hid]') && window.innerWidth < 900) e.preventDefault();
    });
  }

  /* ---------- Events ---------- */
  document.addEventListener('change', function (e) {
    var c = e.target.getAttribute && e.target.getAttribute('data-hsel');
    if (c) toggleSel(c);
  });
  document.addEventListener('click', function (e) {
    if (lpFired) { lpFired = false; e.preventDefault(); return; }
    var hs = e.target.closest('[data-hsort]');
    if (hs) {
      hSortVal = hs.getAttribute('data-hsort') || 'newest';
      $$('[data-hsort]').forEach(function (o) {
        var on = o.getAttribute('data-hsort') === hSortVal;
        o.classList.toggle('is-active', on);
        o.setAttribute('aria-checked', on ? 'true' : 'false');
        o.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      if (el('hSortLabel') && hs.querySelector('span')) el('hSortLabel').textContent = hs.querySelector('span').textContent;
      if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
      load(1); return;
    }
    var tab = e.target.closest('[data-lib-status]');
    if (tab) {
      statusFilter = tab.dataset.libStatus;
      $$('[data-lib-status]').forEach(function (t) {
        var on = t === tab;
        t.classList.toggle('active', on);
        t.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      sel.clear(); load(1);
      return;
    }
    var re = e.target.closest('[data-readd]');
    if (re) { var h1 = find(re.dataset.readd); if (h1) readd(h1); return; }
    var od = e.target.closest('[data-open-dir]');
    if (od) { var h2 = find(od.dataset.openDir); if (h2) openFolder(h2); return; }
    var k = e.target.closest('[data-hk]');
    if (k) {
      var h = find(k.dataset.hk);
      if (!h) return;
      var src = source(h), ih = itemHash(h);
      KMenu.open(k, [
        { label: 'Re-add to Workstation', icon: 'plus', hidden: !src, onClick: function () { readd(h); } },
        { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename entry', label: 'Name', value: h.name, maxlength: 180 }); if (n && n.trim()) { var res = await act('rename_history', { entry_id: h.id, name: n.trim() }); toast(res.ok ? 'Renamed' : (res.error || 'Rename failed'), res.ok ? 'success' : 'error'); if (res.ok) load(hp); } } },
        { label: 'Open folder', icon: 'folder-open', hidden: !h.save_path || !!K.inColab || /KyokoAndroid/i.test(navigator.userAgent || '') || !!(window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches), onClick: function () { openFolder(h); } },
        { label: 'Copy magnet', icon: 'magnet', hidden: !src, onClick: function () { copyText(src).then(function (ok) { copied(ok, 'Magnet'); }); } },
        { label: 'Copy infohash', icon: 'hash', hidden: !ih, onClick: function () { copyText(ih).then(function (ok) { copied(ok, 'Infohash'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !src && !ih, onClick: function () { openQrModal(h.name, src, ih); } },
        { label: 'Download .torrent', icon: 'download', hidden: !h.torrent_path, onClick: function () {
          var b = btoa(unescape(encodeURIComponent(h.torrent_path))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
          dl('/download?p=' + encodeURIComponent(b));
        } },
        { label: 'Select', icon: 'list-checks', onClick: function () { selecting = true; sel.add(h.id); syncToolbar(); renderList(); } },
        { sep: true },
        { label: 'Delete entry', icon: 'trash-2', danger: true, onClick: async function () {
          var ok = await dialog({ title: 'Delete history entry?', text: h.name, danger: true, confirm: 'Delete' });
          if (!ok) return;
          var res = await act('delete_history', { entry_id: h.id });
          toast(res.ok ? 'Entry deleted' : (res.error || 'Delete failed'), res.ok ? 'success' : 'error');
          load(hp);
        } }
      ]);
      return;
    }
    var row = e.target.closest('.job[data-hid]');
    if (row && selecting && !e.target.closest('button, a, input, .menu-pop')) toggleSel(row.dataset.hid);
  });

  async function doBulkReadd() {
    var lines = selectedItems().map(source).filter(Boolean);
    if (!lines.length) { toast('None of the selected entries have a saved link', 'error'); return; }
    var r = await api('add', { text: lines.join('\n'), category: 'Default' });
    toast(r.ok ? 'Added ' + (r.added || lines.length) + ' to Workstation' : (r.error || 'Could not re-add'), r.ok ? 'success' : 'error');
  }
  function doBulkCopy() {
    var lines = selectedItems().map(source).filter(Boolean);
    if (!lines.length) { toast('None of the selected entries have a saved link', 'error'); return; }
    copyText(lines.join('\n')).then(function (ok) { copied(ok, lines.length + ' link' + (lines.length === 1 ? '' : 's')); });
  }
  async function doBulkDelete() {
    var ids = Array.from(sel), n = ids.length;
    if (!n) return;
    var ok = await dialog({
      title: 'Delete ' + n + ' ' + (n === 1 ? 'entry' : 'entries') + '?', danger: true, confirm: 'Delete',
      text: 'They are removed from your library only. Downloaded files stay on disk.'
    });
    if (!ok) return;
    var r = await act('bulk_delete_history', { entry_ids: ids });
    toast(r.ok ? 'Deleted ' + (r.removed != null ? r.removed : n) : (r.error || 'Delete failed'), r.ok ? 'success' : 'error');
    sel.clear(); selecting = false; load(hp);
  }

  if (el('hSelectMode')) el('hSelectMode').addEventListener('click', function () { setSelecting(!selecting); });
  if (el('hSelDone')) el('hSelDone').addEventListener('click', function () { setSelecting(false); });
  if (el('hSelAll')) el('hSelAll').addEventListener('click', function () { items.forEach(function (h) { sel.add(h.id); }); syncToolbar(); renderList(); });
  if (el('hSelNone')) el('hSelNone').addEventListener('click', function () { sel.clear(); syncToolbar(); renderList(); });
  if (el('hBulkReadd')) el('hBulkReadd').addEventListener('click', doBulkReadd);
  if (el('hBulkCopy')) el('hBulkCopy').addEventListener('click', doBulkCopy);
  if (el('hBulkDelete')) el('hBulkDelete').addEventListener('click', doBulkDelete);
  if (el('hFloatReadd')) el('hFloatReadd').addEventListener('click', doBulkReadd);
  if (el('hFloatCopy')) el('hFloatCopy').addEventListener('click', doBulkCopy);
  if (el('hFloatDelete')) el('hFloatDelete').addEventListener('click', doBulkDelete);
  if (el('hFloatDone')) el('hFloatDone').addEventListener('click', function () { setSelecting(false); });

  var CLEAR_RANGES = [['hour', 'Last hour'], ['day', 'Last 24 hours'], ['week', 'Last 7 days'], ['old', 'Older than 30 days'], ['all', 'All time']];
  async function openClearDialog() {
    if (totalAll <= 0) return;
    if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
    var range = 'all', typed = '';
    var opts = CLEAR_RANGES.map(function (o) { return '<option value="' + o[0] + '"' + (o[0] === 'all' ? ' selected' : '') + '>' + o[1] + '</option>'; }).join('');
    var ok = await dialog({
      title: 'Clear history', danger: true, confirm: 'Clear history',
      text: 'Choose how much of your library to remove. Downloaded files stay on disk.',
      html: '<div class="field"><label for="clrRange">Time range</label><select id="clrRange">' + opts + '</select></div>' +
        '<div class="field" id="clrTypeWrap"><label for="clearConfirmIn">Type CLEAR to confirm</label><input id="clearConfirmIn" class="input mono" placeholder="CLEAR" autocomplete="off"></div>',
      onOpen: function (card) {
        var rs = card.querySelector('#clrRange'), inp = card.querySelector('#clearConfirmIn'), wrap = card.querySelector('#clrTypeWrap'), btn = card.querySelector('.modal-actions .danger');
        function sync() {
          range = rs.value; typed = inp.value.trim();
          wrap.classList.toggle('hidden', range !== 'all');
          if (btn) btn.disabled = range === 'all' && typed !== 'CLEAR';
        }
        rs.addEventListener('change', sync); inp.addEventListener('input', sync); sync();
      }
    });
    if (!ok || (range === 'all' && typed !== 'CLEAR')) return;
    var now = Date.now() / 1000, r;
    if (range === 'all') r = await act('clear_history', {});
    else {
      var span = { hour: [now - 3600, now], day: [now - 86400, now], week: [now - 7 * 86400, now], old: [0, now - 30 * 86400] }[range];
      r = await act('delete_history_range', { start_ts: span[0], end_ts: span[1] });
    }
    toast(r.ok ? (range === 'all' ? 'History cleared' : 'Removed ' + (r.removed || 0) + ' entries') : (r.error || 'Could not clear history'), r.ok ? 'success' : 'error');
    sel.clear(); load(1);
  }
  ['hClear', 'hClearInline'].forEach(function (id) {
    if (el(id)) el(id).addEventListener('click', openClearDialog);
  });

  /* Search syncing between mobile topbar pill (#hSearch) and desktop search (#hQ) */
  var qTimer = null;
  function onQuery(val, srcId) {
    q = val;
    if (srcId !== 'hSearch' && el('hSearch')) el('hSearch').value = val;
    if (srcId !== 'hQ' && el('hQ')) el('hQ').value = val;
    if (el('hTopSearchBox')) el('hTopSearchBox').classList.toggle('has-val', !!val);
    clearTimeout(qTimer);
    qTimer = setTimeout(function () { sel.clear(); load(1); }, 200);
  }
  if (el('hSearch')) el('hSearch').addEventListener('input', function () { onQuery(this.value, 'hSearch'); });
  if (el('hSearchClear')) el('hSearchClear').addEventListener('click', function () { onQuery('', 'clear'); if (el('hSearch')) safeFocus(el('hSearch')); });
  if (el('hDesktopSearch')) bindSearch(el('hDesktopSearch'), function (v) { onQuery(v, 'hQ'); }, 200);

  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      e.preventDefault();
      var inp = (window.innerWidth < 900 ? el('hSearch') : el('hQ')) || el('hSearch') || el('hQ');
      if (inp) { inp.focus(); inp.select(); }
    }
  });
  window.__escStack.push(function () { if (selecting) { setSelecting(false); return true; } return false; });
  if (el('hPrev')) el('hPrev').addEventListener('click', function () { load(hp - 1); });
  if (el('hNext')) el('hNext').addEventListener('click', function () { load(hp + 1); });
  syncClearHistoryState(0);
  load(1);
})();
""".replace("__ILL_LIB__", json.dumps(illustration("library")))


def render_history_page(manager, port, token, search_box_fn=None, pager_fn=None):
    s = dict(manager.settings)
    pager_html = (
        pager_fn("hPager", "hPrev", "hNext", "hInfo")
        if pager_fn
        else '<div class="pager hidden" id="hPager"><button class="pager-btn" id="hPrev" type="button">&lsaquo;</button>'
             '<span class="pager-info" id="hInfo">Page 1</span><button class="pager-btn" id="hNext" type="button">&rsaquo;</button></div>'
    )
    body = f"""
<div class="page">
  <header class="page-head lib-head">
    <div class="page-head-text">
      <h1 class="page-title">Library</h1>
      <p class="page-sub desktop-only">Everything Kyoko has transferred, ready to find or re-add.</p>
    </div>
    <div class="page-actions">
      <button type="button" class="btn desktop-only" id="hSelectMode">{icon("list-checks", 16)}<span>Select</span></button>
      <button type="button" class="btn danger is-disabled" id="hClearInline" disabled aria-disabled="true">{icon("eraser", 16)}<span>Clear history</span></button>
    </div>
  </header>

  <div class="toolbar lib-toolbar" id="hToolbar">
    <div class="tb-group" data-when="normal">
      <div class="utabs" role="tablist" aria-label="Filter library">
        <button type="button" class="utab active" role="tab" aria-selected="true" data-lib-status="all">All</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="complete">Completed</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="error">Failed</button>
        <button type="button" class="utab" role="tab" aria-selected="false" data-lib-status="removed">Removed</button>
      </div>
    </div>
    <div class="tb-group desktop-only" data-when="normal">
      <div class="search-field" id="hDesktopSearch">
        <span class="search-ico">{icon("search", 15)}</span>
        <input id="hQ" type="text" placeholder="Search library" aria-label="Search library" autocomplete="off">
        <button type="button" class="clear" aria-label="Clear search">{icon("x-sm", 13)}</button>
      </div>
      <div class="ky-dd" id="hSortDesktopDd">
        <button type="button" class="ky-dd-trigger" aria-haspopup="listbox" aria-expanded="false">
          <span id="hSortLabel">Newest first</span>
          <span class="ky-dd-chev">{icon("chevron-down", 15)}</span>
        </button>
        <div class="ky-dd-menu" role="listbox" hidden>
          <button type="button" class="ky-dd-opt is-active" role="option" aria-selected="true" data-hsort="newest"><span>Newest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-hsort="oldest"><span>Oldest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-hsort="name"><span>Name (A–Z)</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
          <button type="button" class="ky-dd-opt" role="option" aria-selected="false" data-hsort="largest"><span>Largest first</span><span class="ky-dd-check">{icon("check", 16)}</span></button>
        </div>
      </div>
    </div>
    <div class="tb-group" data-when="select">
      <span class="sel-count" id="hSelN">0 selected</span>
      <button class="btn sm ghost" id="hSelAll" type="button">Select all</button>
      <button class="btn sm ghost" id="hSelNone" type="button">Clear</button>
    </div>
    <div class="tb-group" data-when="select">
      <button class="btn sm" id="hBulkReadd" type="button">{icon("plus", 14)}<span>Re-add</span></button>
      <button class="btn sm" id="hBulkCopy" type="button">{icon("magnet", 14)}<span>Copy links</span></button>
      <button class="btn sm danger" id="hBulkDelete" type="button">{icon("trash-2", 14)}<span>Delete</span></button>
      <button class="btn sm primary" id="hSelDone" type="button">Done</button>
    </div>
  </div>

  <div id="libList">
    <div class="sr-skel" style="padding:12px 0">
      <div class="sr-skel-card"><div class="sr-skel-bar" style="width:52%"></div><div class="sr-skel-bar" style="width:28%;height:9px"></div></div>
    </div>
  </div>

  {pager_html}

  <div class="float-sel-bar" id="hFloatBar" hidden>
    <span class="sel-count" id="hFloatCount">0 selected</span>
    <div class="float-sel-acts">
      <button class="btn sm" id="hFloatReadd" type="button">{icon("plus", 14)}<span>Re-add</span></button>
      <button class="btn sm" id="hFloatCopy" type="button">{icon("magnet", 14)}<span>Copy</span></button>
      <button class="btn sm danger" id="hFloatDelete" type="button">{icon("trash-2", 14)}<span>Delete</span></button>
      <button class="btn sm primary" id="hFloatDone" type="button">Done</button>
    </div>
  </div>
</div>"""
    return page_shell("Library", "history", body, HISTORY_JS, settings=s, token=token)
