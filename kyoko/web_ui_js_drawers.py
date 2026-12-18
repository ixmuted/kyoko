# kyoko/web_ui_js_drawers.py — One-liner Hub composer, bottom-sheet Search Torrents with SWR cache,
# custom dropdown/kebab wiring, and adaptive battery-friendly polling.

DASH_JS_DRAWERS = r"""
  var SHIST_KEY = 'kyoko_search_hist_v1', SHIST_MAX = 8;
  function loadSHist() {
    try {
      var raw = JSON.parse(localStorage.getItem(SHIST_KEY) || '[]');
      return Array.isArray(raw) ? raw.filter(function (s) { return typeof s === 'string' && s.trim().length >= 2; }) : [];
    } catch (e) { return []; }
  }
  function saveSHist(list) { try { localStorage.setItem(SHIST_KEY, JSON.stringify((list || []).slice(0, SHIST_MAX))); } catch (e) {} }
  function commitSHist(query) {
    var clean = String(query || '').trim();
    if (clean.length < 2) return;
    var low = clean.toLowerCase();
    saveSHist([clean].concat(loadSHist().filter(function (item) { return item.toLowerCase() !== low; })).slice(0, 5));
    renderSHist();
  }
  function removeSHistItem(query) {
    var low = String(query || '').trim().toLowerCase();
    saveSHist(loadSHist().filter(function (item) { return item.toLowerCase() !== low; }));
    renderSHist();
  }
  function clearAllSHist() { saveSHist([]); renderSHist(); }
  function renderSHist() {
    var wrap = el('sHistWrap'), box = el('sHistChips');
    if (!wrap || !box) return;
    var arr = loadSHist().slice(0, 5);
    wrap.hidden = !arr.length;
    box.innerHTML = arr.map(function (q) {
      return '<div class="shist-chip" role="listitem">' +
        '<button type="button" class="shist-query" data-shist="' + esc(q) + '">' + esc(q) + '</button>' +
        '<button type="button" class="shist-del" data-shist-del="' + esc(q) + '" aria-label="Remove ' + esc(q) + ' from search history">' + I('x', 12) + '</button></div>';
    }).join('');
  }

  /* ---------- One-Liner Composer (reads Sequential/Paused/WebRTC defaults from Settings) ---------- */
  function addWebRtcItems(text) {
    var parts = String(text || '').split(/[\r\n,]+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!parts.length) return { ok: false, error: 'Nothing to add' };
    var wr = loadWr();
    parts.forEach(function (p) {
      var m = p.match(/dn=([^&]+)/i), h = extractInfoHash(p);
      var nm = m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : (h ? ('Torrent ' + h.slice(0, 12)) : p.slice(0, 64));
      var mag = /^magnet:/i.test(p) ? p : buildMagnet(h, nm);
      wr.unshift({ id: 'wr_' + Math.random().toString(36).slice(2, 9), name: nm, status: S.start_paused ? 'paused' : 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0, peers: 0, seeders: 0, is_webrtc: true, source: p, info_hash: h, magnet: mag });
    });
    saveWr(wr); announceActiveWr(wr);
    if (connState === 'offline') enterWebRtcFallback(); else poll();
    toast('Queued ' + parts.length + ' item(s) in WebRTC Hub', 'success');
    return { ok: true, added: parts.length };
  }
  async function addText(text, extra) {
    var pref = getEnginePref(), useWr = (pref === 'webtorrent' || pref === 'both' || !!S.webtorrent_enabled);
    if (pref === 'webtorrent') return addWebRtcItems(text);
    if (connState === 'offline') {
      if (pref === 'normal') { toast('Local terminal engine is offline (Normal mode)', 'error'); return { ok: false }; }
      return addWebRtcItems(text);
    }
    var r = await api('add', Object.assign({ text: text, category: 'Default', start_paused: !!S.start_paused }, extra || {}));
    if (r.offline) {
      if (pref === 'normal') { toast('Local terminal engine is offline', 'error'); return r; }
      return addWebRtcItems(text);
    }
    if (pref === 'both' || (useWr && pref !== 'normal' && pref !== 'auto')) addWebRtcItems(text);
    if (r.state) apply(r.state);
    if (r.ok) {
      if (S.sequential && st && !st.sequential) await act('set_sequential', { enabled: true });
      toast('Added ' + (r.added || 1) + ' transfer(s)' + (r.warning ? ' \u2014 ' + r.warning : ''), 'success');
    } else toast(r.error || 'Could not add transfer', 'error');
    return r;
  }
  function syncComposerBtn() { var inp = el('magnetInput'), btn = el('btnAddTransfer'); if (inp && btn) btn.disabled = !inp.value.trim(); }
  async function addFromBox() {
    var inp = el('magnetInput'); if (!inp) return;
    var t = inp.value.trim(); if (!t) { inp.focus(); return; }
    var r = await addText(t);
    if (r.ok) { inp.value = ''; syncComposerBtn(); }
  }
  async function importFiles(files) {
    files = Array.prototype.filter.call(files || [], function (f) { return /\.torrent$/i.test(f.name); });
    if (!files.length) { toast('Choose one or more .torrent files', 'error'); return; }
    if (connState === 'offline' || getEnginePref() === 'webtorrent') {
      var wr = loadWr();
      files.forEach(function (f) { wr.unshift({ id: 'wr_' + Math.random().toString(36).slice(2, 9), name: f.name, status: 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: f.size, dl_speed: 0, ul_speed: 0, is_webrtc: true }); });
      saveWr(wr); if (connState === 'offline') enterWebRtcFallback(); else poll();
      toast('Queued ' + files.length + ' .torrent file(s) in WebRTC Hub', 'success'); return;
    }
    var ups = [];
    for (var i = 0; i < files.length; i++) {
      var b64 = await new Promise(function (res) { var fr = new FileReader(); fr.onload = function () { res(String(fr.result || '').split(',')[1] || ''); }; fr.readAsDataURL(files[i]); });
      ups.push({ name: files[i].name, b64: b64 });
    }
    var r = await api('add', { files: ups, category: 'Default', start_paused: !!S.start_paused });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- Bottom Sheet Search & SWR Cache Engine ---------- */
  var SEARCH_CACHE_KEY = 'kyoko_search_cache_v1', SEARCH_CACHE_MAX = 25;
  var SEARCH_CACHE_FRESH_MS = 180000, SEARCH_CACHE_STALE_MS = 900000;
  var sSourceVal = (S && S.search_source_default) || 'all', sSortVal = 'seeders', sMinSeedsVal = Number((S && S.min_seeders_default) || 0);
  var sPage = 1, sSeq = 0, searchItems = [], added = {}, sRenderCap = 30;

  function _cacheKey(q, src, sort, ms) { return [String(q || '').trim().toLowerCase(), src || 'all', sort || 'seeders', String(ms || 0)].join('|'); }
  function _loadSCache() { try { var r = JSON.parse(localStorage.getItem(SEARCH_CACHE_KEY) || 'null'); return (r && r.items) ? r : { order: [], items: {} }; } catch (e) { return { order: [], items: {} }; } }
  function _saveSCache(st0) { try { while (st0.order.length > SEARCH_CACHE_MAX) { delete st0.items[st0.order.shift()]; } localStorage.setItem(SEARCH_CACHE_KEY, JSON.stringify(st0)); } catch (e) {} }
  function getSCache(key) {
    var st0 = _loadSCache(), e = st0.items[key];
    if (!e) return null;
    var age = Date.now() - (e.ts || 0);
    if (age > SEARCH_CACHE_STALE_MS) return null;
    return { data: e.data, fresh: age <= SEARCH_CACHE_FRESH_MS, ageMs: age };
  }
  function putSCache(key, data) {
    var st0 = _loadSCache();
    st0.order = st0.order.filter(function (k) { return k !== key; });
    st0.order.push(key);
    st0.items[key] = { ts: Date.now(), data: data };
    _saveSCache(st0);
  }
  function clearSCache() { try { localStorage.removeItem(SEARCH_CACHE_KEY); } catch (e) {} }

  function showDrawer(which, title, html) {
    var d = el(which); if (!d) return;
    if (which === 'searchDrawer' && window.KYOKO_UI) {
      d.setAttribute('data-open', 'true');
      window.KYOKO_UI.animateSheet(d, true, el('searchScrim'));
      window.KYOKO_UI.pushLayer('search', function () { closeDrawers(true); });
      return;
    }
    var bg = el('drawerBg');
    d.classList.add('open'); d.setAttribute('data-open', 'true');
    if (bg) { bg.classList.add('open'); bg.setAttribute('data-open', 'true'); }
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers(fromPop) {
    var sd = el('searchDrawer');
    if (sd && sd.getAttribute('data-open') === 'true') {
      sd.setAttribute('data-open', 'false');
      if (window.KYOKO_UI) {
        window.KYOKO_UI.animateSheet(sd, false, el('searchScrim'));
        if (!fromPop) window.KYOKO_UI.popLayer('search');
      }
    }
    $$('.drawer').forEach(function (d) { d.classList.remove('open'); d.setAttribute('data-open', 'false'); });
    var bg = el('drawerBg'); if (bg) { bg.classList.remove('open'); bg.setAttribute('data-open', 'false'); }
  }
  window.__escStack.push(function () {
    var sd = el('searchDrawer'), bg = el('drawerBg');
    if ((sd && sd.getAttribute('data-open') === 'true') || (bg && (bg.classList.contains('open') || bg.getAttribute('data-open') === 'true'))) { closeDrawers(); return true; }
    if (selecting) { setSelecting(false); return true; }
    return false;
  });

  function renderRecentlyViewed() {
    var box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    if (!box) return;
    if (pager) pager.classList.add('hidden');
    var st0 = _loadSCache(), recent = [];
    for (var i = st0.order.length - 1; i >= 0 && recent.length < 6; i--) {
      var ent = st0.items[st0.order[i]];
      if (ent && ent.data && Array.isArray(ent.data.results)) {
        ent.data.results.slice(0, 2).forEach(function (it) { if (recent.length < 6) recent.push(it); });
      }
    }
    if (recent.length) {
      searchItems = recent;
      if (status) status.textContent = 'Recently viewed (instant cache)';
      box.innerHTML = recent.map(resultHtml).join('');
    } else {
      searchItems = [];
      if (status) status.textContent = '';
      box.innerHTML = '<div class="empty">' + I('search', 28) + '<h3>Search public indexes</h3><p>Type a query and press Enter.</p></div>';
    }
  }
  function openSearch() {
    showDrawer('searchDrawer');
    renderSHist();
    if (el('sInput') && !el('sInput').value.trim()) renderRecentlyViewed();
    setTimeout(function () { if (el('sInput') && window.safeFocus) safeFocus(el('sInput')); }, 160);
  }
  function setSearchBusy(on) { var bar = el('sProgress'); if (bar) bar.classList.toggle('active', !!on); }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = String(it.magnet || '').slice(0, 90), done = !!added[key];
    var meta = [it.size ? fmtBytes(it.size) : '--', (it.seeders || 0) + ' seeds', (it.leechers || 0) + ' peers', it.source || 'Web'].map(esc).join(' \u00b7 ');
    return '<div class="sr-item s-item"><div class="sr-row"><div class="grow" style="min-width:0"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-meta">' + meta + '</div></div><div class="sr-acts">' +
      (it.magnet ? '<button class="icon-btn sm" type="button" data-sr-copy="' + esc(it.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('torrent', 14) + '</button>' : '') +
      '<button class="btn sm ' + (done ? '' : 'btn-primary') + '" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button></div></div></div>';
  }
  function syncSourceDropdown() {
    var menu = el('sSourceMenu'), lbl = el('sSourceLabel'); if (!menu) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || (S && S.custom_search_urls) || [];
    var opts = [['all', 'All sources'], ['apibay', 'APIBay'], ['archive', 'Internet Archive'], ['yts', 'YTS Movies'], ['torrentscsv', 'Torrents-CSV'], ['nyaa', 'Nyaa'], ['solidtorrents', 'SolidTorrents'], ['knaben', 'Knaben']];
    list.forEach(function (c) { opts.push(['custom:' + c.url, 'Custom: ' + c.name]); });
    menu.innerHTML = opts.map(function (o) {
      var act = o[0] === sSourceVal;
      if (act && lbl) lbl.textContent = o[1];
      return '<button type="button" class="ky-dd-opt' + (act ? ' is-active' : '') + '" role="option" aria-selected="' + (act ? 'true' : 'false') + '" data-ssrc="' + esc(o[0]) + '"><span>' + esc(o[1]) + '</span><span class="ky-dd-check">' + I('check', 16) + '</span></button>';
    }).join('');
  }
  function paintSearchResults(r, fromCache) {
    var box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    searchItems = r.results || [];
    var totalPages = Math.max(1, Number(r.total_pages || 1));
    if (status) status.textContent = (r.total || searchItems.length) + ' result(s)' + (fromCache ? ' \u00b7 Cached' : '');
    var visible = searchItems.slice(0, sRenderCap);
    box.innerHTML = visible.length ? visible.map(resultHtml).join('') : '<div class="empty"><h3>No results found</h3></div>';
    if (totalPages > 1 && pager) {
      pager.classList.remove('hidden'); el('sInfo').textContent = 'Page ' + sPage + ' of ' + totalPages;
      el('sPrev').disabled = sPage <= 1; el('sNext').disabled = sPage >= totalPages || !r.has_more;
    } else if (pager) pager.classList.add('hidden');
  }
  async function runSearch(p, opts) {
    var q = el('sInput') ? el('sInput').value.trim() : '', box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    var src = sSourceVal || 'all', sort = sSortVal || 'seeders', seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) { setSearchBusy(false); renderRecentlyViewed(); return; }
    if (opts && opts.recordHistory && q) commitSHist(q);
    if (src.indexOf('custom:') === 0) { el('sUrl').value = src.slice(7); return runCustom(); }
    sPage = Math.max(1, p || 1);
    var cKey = _cacheKey(q, src, sort, sMinSeedsVal) + '|p' + sPage;
    var hit = getSCache(cKey);
    if (hit && !(opts && opts.force)) {
      paintSearchResults(hit.data, true);
      if (hit.fresh) { setSearchBusy(false); return; }
      setSearchBusy(true);
    } else {
      setSearchBusy(true); if (status) status.textContent = ''; box.innerHTML = skelHtml(); if (pager) pager.classList.add('hidden');
    }
    var r = await act('search', { query: q, source: src, sort_by: sort, page: sPage, page_size: 12, min_seeders: sMinSeedsVal });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { if (!hit) { searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; } return; }
    putSCache(cKey, r);
    paintSearchResults(r, false);
    var db = el('searchDrawer') && el('searchDrawer').querySelector('.drawer-body'); if (db && !hit) db.scrollTop = 0;
  }
  function renderSources() {
    syncSourceDropdown();
    var box = el('sSaved'); if (!box) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || [];
    box.innerHTML = list.map(function (c) {
      return '<span class="chip" title="' + esc(c.url) + '" data-use-src="' + esc(c.url) + '">' + I('globe', 13) + esc(c.name) + '<button type="button" class="shist-del" data-rm-src="' + esc(c.id) + '" aria-label="Remove">' + I('x', 12) + '</button></span>';
    }).join('');
  }
  async function runCustom() {
    var url = el('sUrl').value.trim(), q = el('sInput').value.trim();
    if (!url) { toast('Enter a URL or RSS feed first', 'error'); safeFocus(el('sUrl')); return; }
    var seq = ++sSeq; setSearchBusy(true);
    el('sResults').innerHTML = skelHtml(); el('sPager').classList.add('hidden'); el('sStatus').textContent = '';
    var r = await act('search_custom_url', { url: url, query: q, save_source: !!(el('sSave') && el('sSave').checked) });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    el('sStatus').textContent = searchItems.length + ' result(s) from custom URL';
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No torrents found at that URL</h3></div>';
    if (el('sSave') && el('sSave').checked) toast('Custom source saved', 'success');
  }

  /* ---------- Event Wiring (Null-Safe for Colab) ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-job],[data-inspect],[data-kebab],[data-sb-job],[data-add-idx],[data-sr-copy],[data-use-src],[data-rm-src],[data-i],[data-itab],[data-tab]');
    if (!t) return;
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast('Source removed', 'success'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; runCustom(); return; }
    if (t.dataset.itab) { inspTab = t.dataset.itab; renderInspBody(); return; }
    if (t.dataset.sbJob) { openInspector(t.dataset.sbJob); return; }
    if (t.dataset.inspect) { openInspector(t.dataset.inspect); return; }
    if (t.dataset.job) return t.dataset.job === 'save' ? saveToDevice([t.dataset.id], 'kyoko_' + t.dataset.id + '.zip') : run(t.dataset.job, t.dataset.id);
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) { tab = t.dataset.tab; page = 1; $$('[data-tab]').forEach(function (b) { var on = b.dataset.tab === tab; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); }); renderQueue(); return; }
    if (t.dataset.srCopy) { if (el('sInput') && el('sInput').value.trim()) commitSHist(el('sInput').value); copyText(t.dataset.srCopy).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); return; }
    if (t.dataset.addIdx != null) {
      var item = searchItems[Number(t.dataset.addIdx)];
      if (!item || !item.magnet) { toast('Missing magnet link', 'error'); return; }
      if (el('sInput') && el('sInput').value.trim()) commitSHist(el('sInput').value);
      t.disabled = true;
      addText(item.magnet).then(function (r) {
        if (r.ok) { added[String(item.magnet).slice(0, 90)] = 1; t.classList.remove('btn-primary'); t.innerHTML = I('check', 14) + '<span>Added</span>'; }
        else t.disabled = false;
      });
    }
  });
  document.addEventListener('click', function (e) {
    if (e.target.closest('button, a, input, select, .menu-pop')) return;
    var row = e.target.closest('.job[data-id]'); if (!row || (!selecting && !e.shiftKey)) return;
    var j = jobById(row.dataset.id); if (!j || j.is_webrtc) return;
    if (!selecting && e.shiftKey) selecting = true;
    toggleJobSel(row.dataset.id, e.shiftKey);
  });
  document.addEventListener('change', function (e) { var c = e.target.getAttribute && e.target.getAttribute('data-sel'); if (c) toggleJobSel(c, false); if (e.target && e.target.classList && e.target.classList.contains('fsel')) { var f = inspFiles.find(function (x) { return String(x.index) === String(e.target.value); }); if (f) f.selected = !!e.target.checked; syncFilesBar(); } });
  document.addEventListener('kyoko:shortcut', function (e) {
    var a = e.detail && e.detail.action;
    if (a === 'open_search') { e.preventDefault(); openSearch(); }
    else if (a === 'add_magnet' && el('magnetInput')) el('magnetInput').focus();
    else if (a === 'import_torrent' && el('torrentFileInput')) el('torrentFileInput').click();
    else if (a === 'focus_search' && el('qSearch')) el('qSearch').focus();
  });
  document.addEventListener('kyoko:engine-mode', function (e) { if (e.detail && e.detail.mode) { S.torrent_engine_mode = e.detail.mode; poll(); } });

  var addForm = el('addForm'), magInp = el('magnetInput'), fileInp = el('torrentFileInput'), DEFAULT_PH = 'Paste a magnet link or infohash';
  if (addForm) addForm.addEventListener('submit', function (e) { e.preventDefault(); addFromBox(); });
  if (magInp) {
    magInp.addEventListener('input', syncComposerBtn);
    magInp.addEventListener('paste', function (e) {
      var txt = (e.clipboardData || window.clipboardData) ? (e.clipboardData || window.clipboardData).getData('text') : '';
      if (txt && /[\r\n]/.test(txt)) { var lines = txt.split(/[\r\n,]+/).map(function (x) { return x.trim(); }).filter(Boolean); if (lines.length > 1) { e.preventDefault(); addText(lines.join('\n')); } }
    });
  }
  if (el('btnImportFile') && fileInp) el('btnImportFile').addEventListener('click', function () { fileInp.click(); });
  if (fileInp) fileInp.addEventListener('change', function (e) { importFiles(e.target.files); e.target.value = ''; });
  var dropTarget = el('mainContent') || addForm;
  if (dropTarget && addForm) {
    ['dragenter', 'dragover'].forEach(function (n) { dropTarget.addEventListener(n, function (e) { e.preventDefault(); addForm.classList.add('is-dragover'); if (magInp) magInp.placeholder = 'Drop .torrent file to add'; }); });
    ['dragleave', 'drop'].forEach(function (n) { dropTarget.addEventListener(n, function (e) { if (n === 'dragleave' && dropTarget.contains(e.relatedTarget)) return; e.preventDefault(); addForm.classList.remove('is-dragover'); if (magInp) magInp.placeholder = DEFAULT_PH; }); });
    dropTarget.addEventListener('drop', function (e) { var f = e.dataTransfer && e.dataTransfer.files; if (f && f.length) importFiles(f); else if (e.dataTransfer) { var t = e.dataTransfer.getData('text'); if (t && magInp) { magInp.value = (magInp.value ? magInp.value + ', ' : '') + t; syncComposerBtn(); } } });
  }

  if (el('qSearchWrap')) bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  if (el('btnQueueMenu')) el('btnQueueMenu').addEventListener('click', function () {
    KMenu.open(this, [
      { label: 'Pause all', icon: 'pause', onClick: function () { run('pause_all'); toast('Paused all'); } },
      { label: 'Resume all', icon: 'play', onClick: function () { run('resume_all'); toast('Resumed all'); } },
      { sep: true },
      { label: 'Clear completed', icon: 'trash-2', danger: true, onClick: async function () { if (await dialog({ title: 'Clear completed?', text: 'Files stay on disk.', confirm: 'Clear' })) run('clear_finished'); } }
    ]);
  });
  if (el('qPrev')) el('qPrev').addEventListener('click', function () { page = Math.max(1, page - 1); renderQueue(); });
  if (el('qNext')) el('qNext').addEventListener('click', function () { page++; renderQueue(); });
  if (el('bAll')) el('bAll').addEventListener('click', function () { filtered().forEach(function (j) { if (!j.is_webrtc) selected.add(j.id); }); renderQueue(); });
  if (el('bNone')) el('bNone').addEventListener('click', function () { selected.clear(); lastSelId = null; renderQueue(); });
  if (el('bDone')) el('bDone').addEventListener('click', function () { setSelecting(false); });
  if (el('bPause')) el('bPause').addEventListener('click', async function () { var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); toast('Paused ' + (r.count || 0), 'success'); });
  if (el('bResume')) el('bResume').addEventListener('click', async function () { var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); toast('Resumed ' + (r.count || 0), 'success'); });
  if (el('bZip')) el('bZip').addEventListener('click', function () { saveToDevice(Array.from(selected), 'kyoko_selected.zip'); });
  if (el('bRemove')) el('bRemove').addEventListener('click', async function () {
    var ok = await dialog({ title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Delete files from disk</span></label>' });
    if (!ok) return;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: !!(document.getElementById('rmFiles') || {}).checked });
    setSelecting(false); toast('Removed ' + (r.count || 0), 'success');
  });
  if (el('btnPaste')) el('btnPaste').addEventListener('click', async function () {
    var inp = el('magnetInput'); if (!inp) return;
    try {
      var t = await (window.readClipboardText ? window.readClipboardText() : navigator.clipboard.readText());
      if (!t || !t.trim()) { toast('Clipboard is empty', 'error'); return; }
      inp.value = t.trim(); syncComposerBtn(); if (window.safeFocus) safeFocus(inp);
      if (/^(magnet:|[a-f0-9]{40}$)/i.test(inp.value) || /[\r\n]/.test(t)) addFromBox();
    } catch (e) { toast('Clipboard is empty or unavailable — tap the field and paste manually', 'error'); }
  });
  if (el('btnSelectMode')) el('btnSelectMode').addEventListener('click', function () { setSelecting(true); });
  if (el('btnSearch')) el('btnSearch').addEventListener('click', openSearch);
  if (el('btnColabSearch')) el('btnColabSearch').addEventListener('click', openSearch);
  if (el('btnMount')) el('btnMount').addEventListener('click', async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Drive mount failed', r.ok ? 'success' : 'error'); });
  if (el('colabAutoSync')) el('colabAutoSync').addEventListener('change', async function () { var on = !!this.checked; await act('save_settings', { settings: { drive_auto_sync: on } }); toast(on ? 'Drive auto-sync enabled' : 'Drive auto-sync disabled', 'success'); });
  if (el('btnSyncNow')) el('btnSyncNow').addEventListener('click', async function () { var r = await act('sync_drive_now'); toast(r.ok ? 'Drive sync complete' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); });
  $$('[data-close]').forEach(function (b) { b.addEventListener('click', closeDrawers); });
  if (el('drawerBg')) el('drawerBg').addEventListener('click', closeDrawers);
  if (el('wrReconnect')) el('wrReconnect').addEventListener('click', poll);

  /* Search Torrents Form & Fixed History Wiring */
  var sTimer = null, sForm = el('torrentSearchForm'), sInput = el('sInput'), sClearBtn = el('sClearBtn'), sHistChips = el('sHistChips');
  if (sForm) sForm.addEventListener('submit', function (e) { e.preventDefault(); clearTimeout(sTimer); var q = sInput ? sInput.value.trim() : ''; if (!q) { if (sInput) safeFocus(sInput); return; } commitSHist(q); runSearch(1, { recordHistory: false }); });
  if (sInput) {
    sInput.addEventListener('input', function () {
      if (sClearBtn) sClearBtn.hidden = sInput.value.length === 0;
      clearTimeout(sTimer); var q = sInput.value.trim();
      if (q.length < 3) { if (!q) runSearch(0, { recordHistory: false }); return; }
      sTimer = setTimeout(function () { runSearch(1, { recordHistory: false }); }, 420);
    });
    sInput.addEventListener('keydown', function (e) { if (e.key === 'Escape' && sInput.value) { clearTimeout(sTimer); sInput.value = ''; if (sClearBtn) sClearBtn.hidden = true; runSearch(0, { recordHistory: false }); e.stopPropagation(); } });
  }
  if (sClearBtn) sClearBtn.addEventListener('click', function () { clearTimeout(sTimer); if (sInput) { sInput.value = ''; safeFocus(sInput); } sClearBtn.hidden = true; runSearch(0, { recordHistory: false }); });
  if (sHistChips) sHistChips.addEventListener('click', function (e) {
    var delBtn = e.target.closest('[data-shist-del]');
    if (delBtn) { e.stopPropagation(); var chip = delBtn.closest('.shist-chip'); if (chip) { chip.style.opacity = '0'; chip.style.transform = 'scale(0.95)'; } setTimeout(function () { removeSHistItem(delBtn.dataset.shistDel); }, 110); return; }
    var qBtn = e.target.closest('[data-shist]');
    if (qBtn && sInput) { sInput.value = qBtn.dataset.shist; if (sClearBtn) sClearBtn.hidden = false; commitSHist(sInput.value); runSearch(1, { recordHistory: false }); }
  });
  if (el('sHistClearAll')) el('sHistClearAll').addEventListener('click', clearAllSHist);
  if (el('searchScrim')) el('searchScrim').addEventListener('click', function () { closeDrawers(); });
  if (window.KYOKO_UI && el('searchDrawer') && el('searchDragZone')) {
    window.KYOKO_UI.attachSheetDrag(el('searchDrawer'), el('searchDragZone'), function () { closeDrawers(); });
    var sh = el('searchDrawer').querySelector('.sheet-head');
    if (sh) window.KYOKO_UI.attachSheetDrag(el('searchDrawer'), sh, function () { closeDrawers(); });
  }
  /* Custom Workstation Filter, Queue Sort & Top-Right Kebab Wiring */
  if (el('wsFilterMenu')) el('wsFilterMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-tab]'); if (!opt) return;
    tab = opt.getAttribute('data-tab') || 'all'; page = 1;
    $$('#wsFilterMenu .ky-dd-opt').forEach(function (o) { var on = o === opt; o.classList.toggle('is-active', on); o.setAttribute('aria-selected', on ? 'true' : 'false'); });
    var lbl = el('wsFilterLabel'); if (lbl) lbl.textContent = opt.querySelector('span') ? opt.querySelector('span').textContent.replace(' transfers', '') : 'All';
    var cnt = opt.querySelector('.ky-dd-opt-count'); if (cnt && el('wsFilterCount')) el('wsFilterCount').textContent = cnt.textContent;
    if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
    renderQueue();
  });
  document.addEventListener('click', function (e) {
    var so = e.target.closest('[data-ws-sort]');
    if (so) {
      QSORT = so.getAttribute('data-ws-sort') || 'queue'; page = 1;
      $$('[data-ws-sort]').forEach(function (o) { var on = o.getAttribute('data-ws-sort') === QSORT; o.classList.toggle('is-active', on); o.setAttribute('aria-checked', on ? 'true' : 'false'); o.setAttribute('aria-selected', on ? 'true' : 'false'); });
      var ql = el('qSortLabel'); if (ql && so.querySelector('span')) ql.textContent = so.querySelector('span').textContent;
      if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
      renderQueue(); return;
    }
    var qa = e.target.closest('[data-ws-qact]');
    if (qa) {
      var a = qa.getAttribute('data-ws-qact');
      if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
      if (a === 'pause_all') { run('pause_all'); toast('Paused all'); }
      else if (a === 'resume_all') { run('resume_all'); toast('Resumed all'); }
      else if (a === 'select_mode') setSelecting(true);
      else if (a === 'clear_done') dialog({ title: 'Clear completed?', text: 'Files stay on disk.', confirm: 'Clear' }).then(function (ok) { if (ok) run('clear_finished'); });
    }
  });
  if (el('sSourceMenu')) el('sSourceMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-ssrc]'); if (!opt) return;
    sSourceVal = opt.getAttribute('data-ssrc') || 'all';
    syncSourceDropdown();
    if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
    if (sSourceVal.indexOf('custom:') === 0 || (sInput && sInput.value.trim())) runSearch(1, { recordHistory: false });
  });
  if (el('sSortMenu')) el('sSortMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-ssort]'); if (!opt) return;
    sSortVal = opt.getAttribute('data-ssort') || 'seeders';
    $$('#sSortMenu .ky-dd-opt').forEach(function (o) { var on = o === opt; o.classList.toggle('is-active', on); o.setAttribute('aria-selected', on ? 'true' : 'false'); });
    if (el('sSortLabel') && opt.querySelector('span')) el('sSortLabel').textContent = opt.querySelector('span').textContent;
    if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
    if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
  });
  if (el('sSeedPills')) el('sSeedPills').addEventListener('click', function (e) {
    var p = e.target.closest('[data-min-seeds]'); if (!p) return;
    sMinSeedsVal = Number(p.getAttribute('data-min-seeds') || 0);
    $$('#sSeedPills .s-seed-pill').forEach(function (x) { x.classList.toggle('is-active', x === p); });
    if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
  });
  if (el('sClearCacheBtn')) el('sClearCacheBtn').addEventListener('click', function () { clearSCache(); if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus(); toast('Search cache cleared', 'success'); });
  if (el('sPrev')) el('sPrev').addEventListener('click', function () { runSearch(sPage - 1, { recordHistory: false }); });
  if (el('sNext')) el('sNext').addEventListener('click', function () { runSearch(sPage + 1, { recordHistory: false }); });
  if (el('sUrlBtn')) el('sUrlBtn').addEventListener('click', function () {
    var p = el('sCustom'); p.classList.toggle('hidden');
    if (window.KYOKO_UI) window.KYOKO_UI.closeAllMenus();
    if (!p.classList.contains('hidden')) safeFocus(el('sUrl'));
  });
  if (el('sUrl')) el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); runCustom(); } });
  if (el('sCustomFetch')) el('sCustomFetch').addEventListener('click', runCustom);

  /* Adaptive Battery-Friendly Polling (pauses when hidden, backs off to 8s when idle) */
  var _pollTimer = null;
  function schedulePoll() {
    clearTimeout(_pollTimer);
    if (document.hidden) return;
    var hasAct = st && Array.isArray(st.jobs) && st.jobs.some(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; });
    _pollTimer = setTimeout(async function () { await poll(); schedulePoll(); }, hasAct ? 1800 : 8000);
  }
  document.addEventListener('visibilitychange', function () { if (document.hidden) clearTimeout(_pollTimer); else { poll().then(schedulePoll); } });
  syncSourceDropdown(); syncComposerBtn(); poll().then(schedulePoll);
  if (location.search.indexOf('search=1') >= 0) setTimeout(openSearch, 250);
  window.openInspector = openInspector;
  var _uq = new URLSearchParams(location.search).get('q');
  if (_uq) { openSearch(); if (el('sInput')) { el('sInput').value = _uq; runSearch(1, { recordHistory: false }); } }
  else if (new URLSearchParams(location.search).get('search') === '1') openSearch();
"""
