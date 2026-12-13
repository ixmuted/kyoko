# kyoko/page_history.py — History page with pinning, CSV/JSON export, Copy Infohash/Magnet/QR,
# and mobile-visible dates.

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

HISTORY_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); }, K = window.KYOKO;
  var PIN_KEY = 'kyoko_pinned_history_v1';
  var hp = 1, q = '', sel = new Set(), selecting = false, lastSelId = null, items = [], loading = false;
  var LABEL = { complete: ['Completed', 'success'], added: ['Added', 'info'], removed: ['Removed', ''], error: ['Error', 'bad'], uploaded: ['Uploaded', 'acc'] };

  function getPinned() { try { return JSON.parse(localStorage.getItem(PIN_KEY) || '[]'); } catch (e) { return []; } }
  function savePinned(arr) { try { localStorage.setItem(PIN_KEY, JSON.stringify(arr)); } catch (e) {} }
  function isPinned(id) { return getPinned().indexOf(id) >= 0; }
  function togglePin(id) {
    var list = getPinned(), ix = list.indexOf(id);
    if (ix >= 0) { list.splice(ix, 1); toast('Unpinned', 'info'); }
    else { list.unshift(id); toast('Pinned', 'success'); }
    savePinned(list); renderLists();
  }
  function dl(url) {
    var a = document.createElement('a');
    a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(K.token);
    a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }
  function dlBlob(name, mime, text) {
    var b = new Blob([text], { type: mime }), u = URL.createObjectURL(b), a = document.createElement('a');
    a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(u); }, 2000);
  }
  function when(h) { return h.finished_at ? fmtShortDate(h.finished_at) : (h.ts ? fmtShortDate(h.ts) : '--'); }
  function source(h) { return h.source_uri || h.magnet || ''; }
  function itemHash(h) { return h.info_hash || extractInfoHash(source(h)); }

  function syncSelUi() {
    var shell = document.querySelector('.hist-shell');
    if (shell) shell.classList.toggle('selecting', selecting);
    if (el('hSelect')) {
      el('hSelect').classList.toggle('hidden', !items.length);
      el('hSelect').classList.toggle('active', selecting);
    }
    el('hBulk').classList.toggle('hidden', !selecting);
    el('hBulkN').textContent = sel.size + ' selected';
    el('hBulkDel').disabled = !sel.size;
    el('hBulkPin').disabled = !sel.size;
  }
  function setSelecting(on) {
    selecting = !!on;
    if (!selecting) { sel.clear(); lastSelId = null; }
    renderLists(); syncSelUi();
  }
  function toggleSel(id, shift) {
    if (shift && lastSelId) {
      var ids = items.map(function (h) { return h.id; });
      var a = ids.indexOf(lastSelId), b = ids.indexOf(id);
      if (a > -1 && b > -1) {
        var lo = Math.min(a, b), hi = Math.max(a, b);
        for (var i = lo; i <= hi; i++) sel.add(ids[i]);
        lastSelId = id; renderLists(); syncSelUi(); return;
      }
    }
    if (sel.has(id)) sel.delete(id); else sel.add(id);
    lastSelId = id; renderLists(); syncSelUi();
  }
  function rowHtml(h) {
    var s = LABEL[h.status] || [h.status || 'Unknown', ''];
    var pinned = isPinned(h.id), isSel = sel.has(h.id), src = source(h), ih = itemHash(h);
    return '<div class="proj-row' + (isSel ? ' selected' : '') + '" data-hid="' + esc(h.id) + '">' +
      '<div class="proj-row-left">' +
        '<input type="checkbox" data-hsel="' + esc(h.id) + '"' + (isSel ? ' checked' : '') + ' aria-label="Select item">' +
        '<span class="logo-tile" style="width:32px;height:32px">' + I(h.status === 'uploaded' ? 'upload' : 'bittorrent', 16) + '</span>' +
        '<div style="min-width:0;flex:1">' +
          '<div class="list-name">' + (pinned ? I('pin', 12) + ' ' : '') + esc(h.name) + '</div>' +
          '<div class="list-meta"><span class="badge ' + s[1] + '">' + esc(s[0]) + '</span><span>' + esc(h.category || 'Default') + '</span>' +
            (h.size ? '<span class="mono">' + fmtBytes(h.size) + '</span>' : '') +
            '<span class="proj-date">' + esc(when(h)) + '</span>' +
          '</div>' +
        '</div>' +
      '</div>' +
      '<div class="proj-row-right">' +
        (ih ? '<button class="icon-btn sm hide-sm" type="button" data-copy="' + esc(ih) + '" title="Copy Infohash" aria-label="Copy Infohash">' + I('hash', 14) + '</button>' : '') +
        (src ? '<button class="icon-btn sm hide-sm" type="button" data-copy="' + esc(src) + '" title="Copy Magnet URL" aria-label="Copy Magnet">' + I('magnet', 14) + '</button>' : '') +
        '<button class="icon-btn sm" type="button" data-hk="' + esc(h.id) + '" aria-label="More actions">' + I('ellipsis-vertical', 17) + '</button>' +
      '</div>' +
    '</div>';
  }
  function renderLists() {
    var pinBox = el('pinBox'), allBox = el('allBox');
    var pinnedIds = getPinned();
    var pinnedItems = items.filter(function (h) { return pinnedIds.indexOf(h.id) >= 0; });
    pinBox.innerHTML = pinnedItems.length
      ? '<div class="proj-list">' + pinnedItems.map(rowHtml).join('') + '</div>'
      : '<div class="proj-pin-empty">Pin transfers you use often. They\'ll show here.</div>';
    allBox.innerHTML = items.length
      ? '<div class="proj-list">' + items.map(rowHtml).join('') + '</div>'
      : '<div class="proj-pin-empty">' + (q ? 'No matching items.' : 'No history yet.') + '</div>';
  }
  async function load(p) {
    if (loading) return; loading = true; hp = Math.max(1, p || 1);
    var r = await act('get_history', {
      query: q, category: el('cat').value, status: el('status').value,
      sort: el('hSort').value, page: hp, page_size: 16
    });
    loading = false;
    var pager = el('hPager');
    if (!r.ok) { el('allBox').innerHTML = '<div class="empty">' + esc(r.error || 'Could not load history') + '</div>'; return; }
    items = r.items || [];
    el('total').textContent = (r.total || 0) + ' items';
    if (!items.length && selecting) { selecting = false; sel.clear(); }
    renderLists(); syncSelUi();
    if ((r.total_pages || 1) > 1) {
      pager.classList.remove('hidden');
      el('hInfo').textContent = 'Page ' + hp + ' of ' + r.total_pages;
      el('hPrev').disabled = hp <= 1; el('hNext').disabled = hp >= r.total_pages;
    } else pager.classList.add('hidden');
  }
  function find(id) { return items.filter(function (h) { return h.id === id; })[0]; }
  async function redo(h) {
    var s = source(h);
    if (!s) { toast('No source link saved for this item', 'error'); return; }
    var r = await api('add', { text: s, category: h.category || 'Default' });
    toast(r.ok ? 'Added to queue' : (r.error || 'Could not add'), r.ok ? 'success' : 'error');
  }

  window.__escStack.push(function () { if (selecting) { setSelecting(false); return true; } return false; });
  document.addEventListener('click', function (e) {
    var k = e.target.closest('[data-hk]');
    if (k) {
      var h2 = find(k.dataset.hk); if (!h2) return;
      var pinned = isPinned(h2.id), src = source(h2), ih = itemHash(h2);
      KMenu.open(k, [
        { label: sel.has(h2.id) ? 'Deselect' : 'Select', icon: 'check-square', onClick: function () { selecting = true; toggleSel(h2.id, false); } },
        { label: pinned ? 'Unpin' : 'Pin', icon: 'pin', onClick: function () { togglePin(h2.id); } },
        { label: 'Re-download', icon: 'download', onClick: function () { redo(h2); } },
        { label: 'Copy Infohash', icon: 'hash', hidden: !ih, onClick: function () { copyText(ih).then(function (ok) { toast(ok ? 'Infohash copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Copy Magnet URL', icon: 'magnet', hidden: !src, onClick: function () { copyText(src).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !src && !ih, onClick: function () { openQrModal(h2.name, src, ih); } },
        { label: 'Download .torrent', icon: 'download', hidden: !h2.torrent_path, onClick: function () {
          var b = btoa(unescape(encodeURIComponent(h2.torrent_path))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
          dl('/download?p=' + encodeURIComponent(b));
        } },
        { label: 'Open folder', icon: 'folder-open', hidden: !h2.save_path || !!K.inColab, onClick: async function () {
          var r = await act('open_in_folder', { path: h2.save_path });
          toast(r.ok ? (r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder) : (r.error || 'Could not open'), r.ok ? 'success' : 'error');
        } },
        { sep: true },
        { label: 'Delete', icon: 'trash-2', danger: true, onClick: async function () {
          var ok = await dialog({ title: 'Delete entry?', text: h2.name, danger: true, confirm: 'Delete' });
          if (!ok) return;
          var r = await act('delete_history', { entry_id: h2.id });
          toast(r.ok ? 'Deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error');
          sel.delete(h2.id); load(hp);
        } }
      ]);
      return;
    }
    if (selecting && !e.target.closest('button, a, input, select, .menu-pop')) {
      var row = e.target.closest('.proj-row[data-hid]');
      if (row) toggleSel(row.dataset.hid, e.shiftKey);
    }
  });
  document.addEventListener('change', function (e) {
    var id = e.target.getAttribute && e.target.getAttribute('data-hsel'); if (!id) return;
    toggleSel(id, false);
  });
  el('hExport').addEventListener('click', function () {
    KMenu.open(this, [
      { label: 'Export as JSON', icon: 'file-text', onClick: function () { dlBlob('kyoko-history.json', 'application/json', JSON.stringify(items, null, 2)); toast('Exported JSON', 'success'); } },
      { label: 'Export as CSV', icon: 'download', onClick: function () {
        var hdr = 'Name,Status,Category,Size,Date,Infohash,Magnet\n';
        var rows = items.map(function (h) {
          return [h.name, h.status, h.category || 'Default', h.size || 0, when(h), itemHash(h), source(h)]
            .map(function (v) { return '"' + String(v || '').replace(/"/g, '""') + '"'; }).join(',');
        }).join('\n');
        dlBlob('kyoko-history.csv', 'text/csv', hdr + rows); toast('Exported CSV', 'success');
      } }
    ]);
  });
  el('hSelect').addEventListener('click', function () { setSelecting(!selecting); });
  el('hBulkAll').addEventListener('click', function () { items.forEach(function (h) { sel.add(h.id); }); renderLists(); syncSelUi(); });
  el('hBulkNone').addEventListener('click', function () { sel.clear(); lastSelId = null; renderLists(); syncSelUi(); });
  el('hBulkDone').addEventListener('click', function () { setSelecting(false); });
  el('hBulkPin').addEventListener('click', function () {
    var list = getPinned();
    Array.from(sel).forEach(function (id) { if (list.indexOf(id) < 0) list.unshift(id); });
    savePinned(list); toast('Pinned ' + sel.size + ' item(s)', 'success'); setSelecting(false);
  });
  el('hBulkDel').addEventListener('click', async function () {
    var ok = await dialog({ title: 'Delete ' + sel.size + ' item(s)?', danger: true, confirm: 'Delete' });
    if (!ok) return;
    var r = await act('bulk_delete_history', { entry_ids: Array.from(sel) });
    toast('Deleted ' + (r.removed != null ? r.removed : sel.size), 'success');
    setSelecting(false); load(1);
  });
  bindSearch(el('hSearch'), function (v) { q = v; load(1); }, 220);
  ['cat', 'status', 'hSort'].forEach(function (id) { el(id).addEventListener('change', function () { load(1); }); });
  el('hPrev').addEventListener('click', function () { load(hp - 1); });
  el('hNext').addEventListener('click', function () { load(hp + 1); });
  var cats = (K.settings || {}).categories || ['Default'];
  el('cat').innerHTML = '<option value="all">Categories</option>' + cats.concat(['Uploads']).filter(function (c, i, a) { return a.indexOf(c) === i; }).map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join('');
  load(1);
})();
"""


def render_history_page(manager, port, token, search_box_fn, pager_fn):
    s = dict(manager.settings)
    body = f"""
<div class="page wide">
  <div class="hist-shell">
    <div class="hist-head">
      <div class="hist-bar-top">
        <div class="hist-filters">
          <select id="cat" class="sm" aria-label="Categories" data-w="140px"></select>
          <select id="status" class="sm" aria-label="Statuses" data-w="136px">
            <option value="all">Statuses</option>
            <option value="complete">Completed</option>
            <option value="added">Added</option>
            <option value="removed">Removed</option>
            <option value="error">Error</option>
            <option value="uploaded">Uploaded</option>
          </select>
          <select id="hSort" class="sm" aria-label="Sort" data-w="132px">
            <option value="newest">Sort: Newest</option>
            <option value="oldest">Sort: Oldest</option>
            <option value="largest">Sort: Largest</option>
            <option value="name">Sort: Name</option>
          </select>
        </div>
        <div class="cluster">
          <button class="btn sm" id="hExport" type="button">{icon("download", 14)}<span>Export</span></button>
          <button class="btn sm hidden" id="hSelect" type="button">{icon("check-square", 14)}<span>Select</span></button>
          <span class="badge" id="total">0 items</span>
        </div>
      </div>
      <div class="hist-bar-search">
        {search_box_fn("hSearch", "hQ", "Search history", "block")}
      </div>
    </div>
    <div class="hist-body">
      <div class="bulk hidden" id="hBulk" style="margin-bottom:0">
        <div class="cluster"><strong id="hBulkN">0 selected</strong><button class="btn sm ghost" id="hBulkAll" type="button">Select all</button><button class="btn sm ghost" id="hBulkNone" type="button">Clear</button></div>
        <div class="cluster">
          <button class="btn sm" id="hBulkPin" type="button">{icon("pin", 14)}<span>Pin</span></button>
          <button class="btn sm danger" id="hBulkDel" type="button">{icon("trash-2", 14)}<span>Delete</span></button>
          <button class="btn sm ghost" id="hBulkDone" type="button">Done</button>
        </div>
      </div>
      <div>
        <div class="proj-sec-label">Pinned</div>
        <div id="pinBox"><div class="proj-pin-empty">Pin transfers you use often. They'll show here.</div></div>
      </div>
      <div>
        <div class="proj-sec-label">All</div>
        <div id="allBox"><div class="sr-skel"><div class="sr-skel-card"><div class="sr-skel-bar" style="width:55%"></div><div class="sr-skel-bar" style="width:30%;height:10px"></div></div></div></div>
      </div>
      {pager_fn("hPager", "hPrev", "hNext", "hInfo")}
    </div>
  </div>
</div>"""
    return page_shell("History", "history", body, HISTORY_JS, settings=s, token=token)
