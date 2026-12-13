# kyoko/page_history.py — Claude "Your library"-inspired History page:
# editorial serif heading, empty magnifying-glass search with Ctrl F hint,
# underlined status tabs, date-grouped flat borderless list, and hover-reveal actions.

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

HISTORY_CSS = """<style>
.lib-page{max-width:860px;margin:0 auto;padding:36px 24px 72px}
.lib-top{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.lib-title{font-family:var(--font-serif);font-size:26px;font-weight:500;line-height:1.22;letter-spacing:-.015em;color:var(--ink-primary,var(--fg))}
.lib-search{position:relative;display:flex;align-items:center;gap:8px;width:240px;height:36px;padding:0 10px;border-radius:8px;background:var(--bg-surface,var(--bg-surface-0));border:1px solid var(--border-hairline,var(--border-subtle));transition:border-color .15s ease,box-shadow .15s ease}
.lib-search:focus-within{border-color:var(--border-strong,var(--border-medium));box-shadow:0 0 0 3px rgba(255,255,255,.03)}
.lib-search > span{display:inline-flex;color:var(--ink-muted,var(--fg-3));flex-shrink:0}
.lib-search input{flex:1;min-width:0;border:0;outline:0;background:transparent;color:var(--ink-primary,var(--fg));font-size:13.5px}
.lib-search .lib-kbd{transition:opacity .12s ease}
.lib-search:focus-within .lib-kbd,.lib-search.has-value .lib-kbd{opacity:0;pointer-events:none;display:none}
.lib-search .clear{display:none;width:22px;height:22px;border-radius:99px;align-items:center;justify-content:center;color:var(--ink-muted,var(--fg-3))}
.lib-search.has-value .clear{display:inline-flex}
.lib-search .clear:hover{background:var(--hover);color:var(--ink-primary,var(--fg))}
.lib-subbar{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--border-hairline,var(--border-subtle));margin-bottom:8px}
.lib-tabs{display:flex;align-items:center;gap:20px;overflow-x:auto}
.lib-tab{position:relative;padding:10px 2px;font-size:13.5px;font-weight:500;color:var(--ink-secondary,var(--fg-3));white-space:nowrap;border-bottom:2px solid transparent;margin-bottom:-1px;transition:color .14s ease,border-color .14s ease}
.lib-tab:hover{color:var(--ink-primary,var(--fg))}
.lib-tab.active{color:var(--ink-primary,var(--fg));border-bottom-color:var(--ink-primary,var(--fg))}
.lib-tools{display:flex;align-items:center;gap:8px;padding-bottom:6px}
.lib-group-hd{font-size:12px;font-weight:500;color:var(--ink-muted,var(--fg-3));margin:26px 0 8px;padding-left:14px}
.lib-group:first-child .lib-group-hd{margin-top:16px}
.lib-row{display:flex;align-items:center;justify-content:space-between;gap:14px;padding:12px 14px;border-radius:10px;transition:background-color .14s ease}
.lib-row:hover,.lib-row:focus-within{background:var(--bg-surface,var(--bg-surface-0))}
.lib-row-main{min-width:0;flex:1}
.lib-row-title{font-size:14px;font-weight:500;color:var(--ink-primary,var(--fg));overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.lib-row-meta{display:flex;align-items:center;gap:8px;flex-wrap:wrap;margin-top:3px;font-size:12.5px;color:var(--ink-muted,var(--fg-3));font-variant-numeric:tabular-nums}
.lib-dot{width:6px;height:6px;border-radius:50%;flex-shrink:0;background:var(--ink-muted,var(--fg-3))}
.lib-dot.complete{background:var(--status-ok,var(--ok))}
.lib-dot.error{background:var(--status-danger,var(--bad))}
.lib-dot.uploaded{background:var(--accent-brand,var(--accent))}
.lib-row-acts{display:flex;align-items:center;gap:4px;flex-shrink:0;opacity:0;transform:translateX(4px);transition:opacity .14s ease,transform .14s ease}
.lib-row:hover .lib-row-acts,.lib-row:focus-within .lib-row-acts{opacity:1;transform:none}
@media (hover:none){.lib-row-acts{opacity:1;transform:none}}
.lib-empty{padding:48px 14px;font-size:13.5px;color:var(--ink-muted,var(--fg-3))}
.lib-pager{margin-top:16px;border-top:1px solid var(--border-hairline,var(--border-subtle))}
@media (max-width:640px){.lib-page{padding:24px 16px 56px}.lib-search{width:100%}}
</style>"""

HISTORY_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); }, K = window.KYOKO;
  var hp = 1, q = '', statusFilter = 'all', items = [], loading = false;
  var STATUS_LABEL = {
    complete: 'Completed',
    added: 'Added',
    removed: 'Removed',
    error: 'Failed',
    uploaded: 'Uploaded'
  };

  function source(h) { return h.source_uri || h.magnet || ''; }
  function itemHash(h) { return h.info_hash || extractInfoHash(source(h)); }
  function itemTs(h) {
    var raw = h.finished_at || h.ts || 0;
    if (!raw) return 0;
    var n = Number(raw);
    if (!isNaN(n) && n > 0) return n < 1e12 ? n * 1000 : n;
    var d = Date.parse(raw);
    return isNaN(d) ? 0 : d;
  }
  function dateGroupLabel(ms) {
    if (!ms) return 'Earlier';
    var d = new Date(ms), now = new Date();
    var today = new Date(now.getFullYear(), now.getMonth(), now.getDate());
    var target = new Date(d.getFullYear(), d.getMonth(), d.getDate());
    var diffDays = Math.round((today - target) / 86400000);
    if (diffDays === 0) return 'Today';
    if (diffDays === 1) return 'Yesterday';
    var opts = { weekday: 'long', day: 'numeric', month: 'short' };
    if (d.getFullYear() !== now.getFullYear()) opts.year = 'numeric';
    return d.toLocaleDateString(undefined, opts);
  }
  function fmtTimeOnly(ms) {
    if (!ms) return '';
    var d = new Date(ms), h24 = (K.timeFormat === '24h');
    return d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit', hour12: !h24 });
  }
  function dlBlob(name, mime, text) {
    var b = new Blob([text], { type: mime }), u = URL.createObjectURL(b), a = document.createElement('a');
    a.href = u; a.download = name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(u); }, 2000);
  }

  function typedConfirm(opts) {
    var phrase = opts.phrase || 'DELETE';
    return new Promise(function (resolve) {
      var inpId = 'tc_' + Math.random().toString(36).slice(2, 7);
      dialog({
        title: opts.title,
        text: opts.text,
        danger: true,
        confirm: opts.confirm || 'Confirm',
        html: '<div class="field"><label for="' + inpId + '">Type <span class="inline-code">' + esc(phrase) + '</span> to confirm</label>' +
          '<input id="' + inpId + '" class="input mono" type="text" autocomplete="off" spellcheck="false"></div>',
        onOpen: function (card) {
          var inp = card.querySelector('#' + inpId);
          var btns = card.querySelectorAll('.modal-actions button');
          var okBtn = btns[btns.length - 1];
          okBtn.disabled = true;
          inp.addEventListener('input', function () {
            okBtn.disabled = inp.value.trim() !== phrase;
          });
        }
      }).then(resolve);
    });
  }

  function renderGroups() {
    var box = el('libList');
    if (!items.length) {
      box.innerHTML = '<div class="lib-empty">' + (q ? 'No matching items.' : 'No history yet.') + '</div>';
      return;
    }
    var groups = [], byKey = {};
    items.forEach(function (h) {
      var ms = itemTs(h), lbl = dateGroupLabel(ms);
      if (!byKey[lbl]) { byKey[lbl] = { label: lbl, rows: [] }; groups.push(byKey[lbl]); }
      byKey[lbl].rows.push({ h: h, ms: ms });
    });
    box.innerHTML = groups.map(function (g) {
      var rowsHtml = g.rows.map(function (entry) {
        var h = entry.h, src = source(h), st = h.status || 'unknown';
        var parts = [];
        var tm = fmtTimeOnly(entry.ms);
        if (tm) parts.push('<span class="mono">' + esc(tm) + '</span>');
        if (h.size) parts.push('<span class="mono">' + fmtBytes(h.size) + '</span>');
        parts.push('<span>' + esc(STATUS_LABEL[st] || st) + '</span>');
        var acts = '';
        if (src) {
          acts += '<button class="icon-btn sm" type="button" data-hreadd="' + esc(h.id) + '" title="Re-add magnet" aria-label="Re-add magnet">' + I('magnet', 15) + '</button>';
        }
        if (h.save_path && !K.inColab) {
          acts += '<button class="icon-btn sm" type="button" data-hopen="' + esc(h.id) + '" title="Open folder" aria-label="Open folder">' + I('folder-open', 15) + '</button>';
        }
        acts += '<button class="icon-btn sm" type="button" data-hdel="' + esc(h.id) + '" title="Delete" aria-label="Delete">' + I('trash-2', 15) + '</button>';
        return '<div class="lib-row" data-hid="' + esc(h.id) + '">' +
          '<div class="lib-row-main">' +
            '<div class="lib-row-title" title="' + esc(h.name) + '">' + esc(h.name) + '</div>' +
            '<div class="lib-row-meta"><span class="lib-dot ' + esc(st) + '" aria-hidden="true"></span>' + parts.join('<span>·</span>') + '</div>' +
          '</div>' +
          '<div class="lib-row-acts">' + acts + '</div>' +
        '</div>';
      }).join('');
      return '<section class="lib-group"><div class="lib-group-hd">' + esc(g.label) + '</div>' + rowsHtml + '</section>';
    }).join('');
  }

  async function load(p) {
    if (loading) return; loading = true; hp = Math.max(1, p || 1);
    var r = await act('get_history', {
      query: q, category: 'all', status: statusFilter,
      sort: el('hSort').value, page: hp, page_size: 24
    });
    loading = false;
    var pager = el('hPager');
    if (!r.ok) { el('libList').innerHTML = '<div class="lib-empty">' + esc(r.error || 'Could not load library.') + '</div>'; return; }
    items = r.items || [];
    renderGroups();
    if ((r.total_pages || 1) > 1) {
      pager.classList.remove('hidden');
      el('hInfo').textContent = 'Page ' + hp + ' of ' + r.total_pages;
      el('hPrev').disabled = hp <= 1; el('hNext').disabled = hp >= r.total_pages;
    } else pager.classList.add('hidden');
  }

  function find(id) { return items.filter(function (h) { return h.id === id; })[0]; }

  document.addEventListener('click', async function (e) {
    var tab = e.target.closest('[data-ltab]');
    if (tab) {
      statusFilter = tab.dataset.ltab;
      $$('[data-ltab]').forEach(function (t) {
        var on = t === tab;
        t.classList.toggle('active', on);
        t.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      load(1); return;
    }
    var readd = e.target.closest('[data-hreadd]');
    if (readd) {
      var h1 = find(readd.dataset.hreadd); if (!h1) return;
      var src = source(h1);
      if (!src) { toast('No magnet link saved for this item', 'error'); return; }
      var r1 = await api('add', { text: src, category: h1.category || 'Default' });
      toast(r1.ok ? 'Added to transfers' : (r1.error || 'Could not add'), r1.ok ? 'success' : 'error');
      return;
    }
    var opn = e.target.closest('[data-hopen]');
    if (opn) {
      var h2 = find(opn.dataset.hopen); if (!h2 || !h2.save_path) return;
      var r2 = await act('open_in_folder', { path: h2.save_path });
      toast(r2.ok ? (r2.opened ? 'Opened ' + r2.folder : 'Saved in ' + r2.folder) : (r2.error || 'Could not open'), r2.ok ? 'success' : 'error');
      return;
    }
    var del = e.target.closest('[data-hdel]');
    if (del) {
      var h3 = find(del.dataset.hdel); if (!h3) return;
      var ok = await dialog({ title: 'Delete entry?', text: h3.name, danger: true, confirm: 'Delete' });
      if (!ok) return;
      var r3 = await act('delete_history', { entry_id: h3.id });
      toast(r3.ok ? 'Deleted' : (r3.error || 'Delete failed'), r3.ok ? 'success' : 'error');
      load(hp);
    }
  });

  el('hClearAll').addEventListener('click', async function () {
    var ok = await typedConfirm({
      title: 'Clear history?',
      text: 'This permanently removes all transfer history from this device. Downloaded files stay on disk.',
      phrase: 'DELETE',
      confirm: 'Clear history'
    });
    if (!ok) return;
    var r = await act('clear_history');
    toast(r.ok ? 'History cleared' : (r.error || 'Could not clear history'), r.ok ? 'success' : 'error');
    load(1);
  });

  el('hExport').addEventListener('click', function () {
    KMenu.open(this, [
      { label: 'Export JSON', icon: 'file-text', onClick: function () { dlBlob('kyoko-library.json', 'application/json', JSON.stringify(items, null, 2)); toast('Exported JSON', 'success'); } },
      { label: 'Export CSV', icon: 'download', onClick: function () {
        var hdr = 'Name,Status,Size,Date,Infohash,Magnet\n';
        var rows = items.map(function (h) {
          return [h.name, h.status, h.size || 0, dateGroupLabel(itemTs(h)), itemHash(h), source(h)]
            .map(function (v) { return '"' + String(v || '').replace(/"/g, '""') + '"'; }).join(',');
        }).join('\n');
        dlBlob('kyoko-library.csv', 'text/csv', hdr + rows); toast('Exported CSV', 'success');
      } }
    ]);
  });

  bindSearch(el('hSearch'), function (v) { q = v; load(1); }, 200);
  el('hSort').addEventListener('change', function () { load(1); });
  el('hPrev').addEventListener('click', function () { load(hp - 1); });
  el('hNext').addEventListener('click', function () { load(hp + 1); });

  document.addEventListener('keydown', function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'f') {
      var inp = el('hQ');
      if (inp) { e.preventDefault(); inp.focus(); inp.select(); }
    }
  });

  load(1);
})();
"""


def render_history_page(manager, port, token, search_box_fn, pager_fn):
    s = dict(manager.settings)
    body = f"""
<div class="lib-page">
  <header class="lib-top">
    <h1 class="lib-title">Library</h1>
    <div class="lib-search" id="hSearch">
      <span>{icon("search", 15)}</span>
      <input id="hQ" type="text" placeholder="" aria-label="Filter library" autocomplete="off">
      <kbd class="lib-kbd" aria-hidden="true">Ctrl F</kbd>
      <button type="button" class="clear" aria-label="Clear search">{icon("x", 13)}</button>
    </div>
  </header>

  <div class="lib-subbar">
    <div class="lib-tabs" role="tablist" aria-label="Filter by status">
      <button type="button" class="lib-tab active" role="tab" aria-selected="true" data-ltab="all">All</button>
      <button type="button" class="lib-tab" role="tab" aria-selected="false" data-ltab="complete">Completed</button>
      <button type="button" class="lib-tab" role="tab" aria-selected="false" data-ltab="removed">Removed</button>
      <button type="button" class="lib-tab" role="tab" aria-selected="false" data-ltab="error">Failed</button>
    </div>
    <div class="lib-tools">
      <select id="hSort" class="sm" aria-label="Sort" data-w="120px">
        <option value="newest">Newest</option>
        <option value="oldest">Oldest</option>
        <option value="largest">Largest</option>
        <option value="name">Name</option>
      </select>
      <button class="btn sm ghost" id="hExport" type="button" title="Export library">{icon("download", 14)}<span>Export</span></button>
      <button class="btn sm ghost" id="hClearAll" type="button"><span>Clear history</span></button>
    </div>
  </div>

  <div id="libList"><div class="lib-empty">Loading…</div></div>
  <div class="lib-pager">{pager_fn("hPager", "hPrev", "hNext", "hInfo")}</div>
</div>"""
    return page_shell("History", "history", body, HISTORY_JS, settings=s, token=token, head_extra=HISTORY_CSS)
