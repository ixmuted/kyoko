# kyoko/web_ui_js_drawers.py — One-liner Hub composer, Search Torrents drawer with
# fixed Search History state machine (commit only on submit/action, individual x delete),
# flat search results, and event wiring.

DASH_JS_DRAWERS = r"""
  /* ---------- Search History State Machine (Never records on keystroke debounce) ---------- */
  var SHIST_KEY = 'kyoko_search_hist_v1';
  var SHIST_MAX = 8;

  function loadSHist() {
    try {
      var raw = JSON.parse(localStorage.getItem(SHIST_KEY) || '[]');
      return Array.isArray(raw) ? raw.filter(function (s) { return typeof s === 'string' && s.trim().length >= 2; }) : [];
    } catch (e) { return []; }
  }
  function saveSHist(list) {
    try { localStorage.setItem(SHIST_KEY, JSON.stringify((list || []).slice(0, SHIST_MAX))); } catch (e) {}
  }
  function commitSHist(query) {
    var clean = String(query || '').trim();
    if (clean.length < 2) return;
    var low = clean.toLowerCase();
    var next = [clean].concat(loadSHist().filter(function (x) { return x.toLowerCase() !== low; }));
    saveSHist(next);
    renderSHist();
  }
  function removeSHistItem(query) {
    var low = String(query || '').trim().toLowerCase();
    saveSHist(loadSHist().filter(function (x) { return x.toLowerCase() !== low; }));
    renderSHist();
  }
  function clearAllSHist() { saveSHist([]); renderSHist(); }
  function renderSHist() {
    var wrap = el('sHistWrap'), box = el('sHistChips');
    if (!box) return;
    var arr = loadSHist();
    if (wrap) wrap.hidden = !arr.length;
    box.innerHTML = arr.map(function (q) {
      return '<div class="shist-chip" role="listitem">' +
        '<button type="button" class="shist-query" data-shist="' + esc(q) + '">' + esc(q) + '</button>' +
        '<button type="button" class="shist-del" data-shist-del="' + esc(q) + '" aria-label="Remove ' + esc(q) + ' from search history">' + I('x', 12) + '</button>' +
      '</div>';
    }).join('');
  }

  /* ---------- One-Liner Composer (Reads Sequential / Start Paused / WebRTC from Settings) ---------- */
  function syncComposerBtn() {
    var inp = el('magnetInput'), btn = el('btnAddTransfer');
    if (inp && btn) btn.disabled = !inp.value.trim();
  }
  function addWebRtcItems(text) {
    var parts = String(text || '').split(/[\r\n,]+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!parts.length) return { ok: false, error: 'Nothing to add' };
    var wr = loadWr(), startPaused = !!(S && S.start_paused);
    parts.forEach(function (p) {
      var m = p.match(/dn=([^&]+)/i), h = extractInfoHash(p);
      var nm = m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : (h ? ('Torrent ' + h.slice(0, 12)) : p.slice(0, 64));
      var mag = /^magnet:/i.test(p) ? p : buildMagnet(h, nm);
      wr.unshift({
        id: 'wr_' + Math.random().toString(36).slice(2, 9), name: nm,
        status: startPaused ? 'paused' : 'webrtc',
        category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0,
        peers: 0, seeders: 0, is_webrtc: true, source: p, info_hash: h, magnet: mag
      });
    });
    saveWr(wr);
    announceActiveWr(wr);
    if (connState === 'offline') enterWebRtcFallback(); else poll();
    toast('Added ' + parts.length + ' transfer(s) in WebRTC Hub', 'success');
    return { ok: true, added: parts.length };
  }
  async function addText(text, extra) {
    var pref = getEnginePref(), startPaused = !!(S && S.start_paused), seqOn = !!(S && S.sequential);
    if (pref === 'webtorrent') return addWebRtcItems(text);
    if (connState === 'offline') {
      if (pref === 'normal') { toast('Local engine is offline (Normal mode)', 'error'); return { ok: false }; }
      return addWebRtcItems(text);
    }
    var r = await api('add', Object.assign({ text: text, category: 'Default', start_paused: startPaused }, extra || {}));
    if (r.offline) {
      if (pref === 'normal') { toast('Local engine is offline', 'error'); return r; }
      return addWebRtcItems(text);
    }
    if (pref === 'both') addWebRtcItems(text);
    if (r.state) apply(r.state);
    if (r.ok) {
      if (seqOn && st && !st.sequential) await act('set_sequential', { enabled: true });
      toast('Added ' + (r.added || 1) + ' transfer(s)' + (r.warning ? ' — ' + r.warning : ''), 'success');
    } else toast(r.error || 'Could not add transfer', 'error');
    return r;
  }
  async function addFromBox() {
    var inp = el('magnetInput'); if (!inp) return;
    var t = inp.value.trim();
    if (!t) { inp.focus(); return; }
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
      toast('Imported ' + files.length + ' .torrent file(s) in WebRTC Hub', 'success'); return;
    }
    var ups = [];
    for (var i = 0; i < files.length; i++) {
      var b64 = await new Promise(function (res) { var fr = new FileReader(); fr.onload = function () { res(String(fr.result || '').split(',')[1] || ''); }; fr.readAsDataURL(files[i]); });
      ups.push({ name: files[i].name, b64: b64 });
    }
    var r = await api('add', { files: ups, category: 'Default', start_paused: !!(S && S.start_paused) });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- Drawers & Search Torrents ---------- */
  function showDrawer(which, title, html) {
    var d = el(which), bg = el('drawerBg'); if (!d) return;
    d.classList.add('open'); d.setAttribute('data-open', 'true');
    if (bg) { bg.classList.add('open'); bg.setAttribute('data-open', 'true'); }
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers() {
    $$('.drawer').forEach(function (d) { d.classList.remove('open'); d.setAttribute('data-open', 'false'); });
    var bg = el('drawerBg');
    if (bg) { bg.classList.remove('open'); bg.setAttribute('data-open', 'false'); }
  }
  window.__escStack.push(function () {
    if (el('drawerBg') && el('drawerBg').classList.contains('open')) { closeDrawers(); return true; }
    if (selecting) { setSelecting(false); return true; }
    return false;
  });

  var sPage = 1, sSeq = 0, sMode = 'index', searchItems = [], added = {};
  function openSearch() { showDrawer('searchDrawer'); renderSHist(); setTimeout(function () { if (el('sInput')) el('sInput').focus(); }, 120); }
  function setSearchBusy(on) { var bar = el('sProgress'); if (bar) bar.classList.toggle('active', !!on); }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = String(it.magnet || '').slice(0, 90), done = !!added[key];
    var meta = [
      it.size ? fmtBytes(it.size) : '--',
      (it.seeders || 0) + ' seeds',
      (it.leechers || 0) + ' peers',
      esc(it.source || 'Web')
    ].join(' <span class="meta-dot">&#183;</span> ');
    return '<div class="sr-item">' +
      '<div class="sr-item-top">' +
        '<div class="sr-title">' + esc(it.name) + '</div>' +
        '<button class="btn sm ' + (done ? 'sr-added' : 'btn-primary') + '" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' +
          I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span>' +
        '</button>' +
      '</div>' +
      '<div class="sr-row">' +
        '<div class="sr-meta mono">' + meta + '</div>' +
        '<div class="sr-acts-hover">' +
          (it.magnet ? '<button class="icon-btn sm" type="button" data-sr-copy="' + esc(it.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('magnet', 14) + '</button>' : '') +
          '<button class="icon-btn sm" type="button" data-qr-idx="' + idx + '" title="Share QR" aria-label="Share QR">' + I('qr-code', 14) + '</button>' +
        '</div>' +
      '</div>' +
    '</div>';
  }
  function syncSourceDropdown() {
    var sel = el('sSource'); if (!sel) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || (S && S.custom_search_urls) || [];
    var opts = [['all', 'All indexes'], ['archive', 'Internet Archive'], ['apibay', 'APIBay'], ['yts', 'YTS Movies']];
    list.forEach(function (c) { opts.push(['custom:' + c.url, 'Custom: ' + c.name]); });
    setOptions(sel, opts, (S && S.search_source_default) || 'all');
  }
  async function runSearch(p, opts) {
    opts = opts || {};
    var q = el('sInput') ? el('sInput').value.trim() : '';
    var box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    var src = el('sSource') ? el('sSource').value : 'all';
    var sort = el('sSort') ? el('sSort').value : 'seeders';
    var seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) {
      setSearchBusy(false); searchItems = [];
      box.innerHTML = '<div class="hub-empty"><div class="hub-empty-title">Search public indexes</div><div class="hub-empty-sub">Type a query and press Enter.</div></div>';
      if (status) status.textContent = '';
      if (pager) pager.classList.add('hidden');
      return;
    }
    if (opts.recordHistory && q) commitSHist(q);
    if (src.indexOf('custom:') === 0) { el('sUrl').value = src.slice(7); return runCustom(); }
    sPage = Math.max(1, p || 1); sMode = 'index';
    setSearchBusy(true); if (status) status.textContent = ''; box.innerHTML = skelHtml(); if (pager) pager.classList.add('hidden');
    var r = await act('search', { query: q, source: src, sort_by: sort, page: sPage, page_size: 12, min_seeders: Number((el('sSeeders') && el('sSeeders').value) || 0) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { searchItems = []; box.innerHTML = '<div class="hub-empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    searchItems = r.results || [];
    var totalPages = Math.max(1, Number(r.total_pages || 1));
    if (status) status.textContent = (r.total || searchItems.length) + ' result(s)';
    box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="hub-empty"><div class="hub-empty-title">No results found</div></div>';
    if (pager) {
      if (totalPages > 1) {
        pager.classList.remove('hidden'); el('sInfo').textContent = 'Page ' + sPage + ' of ' + totalPages;
        el('sPrev').disabled = sPage <= 1; el('sNext').disabled = sPage >= totalPages || !r.has_more;
      } else pager.classList.add('hidden');
    }
    var db = el('searchDrawer').querySelector('.drawer-body'); if (db) db.scrollTop = 0;
  }
  function renderSources() {
    syncSourceDropdown();
    var box = el('sSaved'); if (!box) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || [];
    box.innerHTML = list.map(function (c) {
      return '<span class="chip" title="' + esc(c.url) + '" data-use-src="' + esc(c.url) + '">' + I('globe', 13) + esc(c.name) + '<button type="button" class="x" data-rm-src="' + esc(c.id) + '" aria-label="Remove">' + I('x', 12) + '</button></span>';
    }).join('');
  }
  async function runCustom() {
    var url = el('sUrl').value.trim(), q = el('sInput').value.trim();
    if (!url) { toast('Enter a URL or RSS feed first', 'error'); el('sUrl').focus(); return; }
    var seq = ++sSeq; sMode = 'custom'; setSearchBusy(true);
    el('sResults').innerHTML = skelHtml(); el('sPager').classList.add('hidden'); el('sStatus').textContent = '';
    var r = await act('search_custom_url', { url: url, query: q, save_source: !!(el('sSave') && el('sSave').checked) });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="hub-empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    el('sStatus').textContent = searchItems.length + ' result(s) from custom URL';
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="hub-empty"><div class="hub-empty-title">No torrents found at that URL</div></div>';
    if (el('sSave') && el('sSave').checked) toast('Custom source saved', 'success');
  }

  /* ---------- Event Wiring ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-job],[data-insp],[data-sb-insp],[data-kebab],[data-add-idx],[data-sr-copy],[data-qr-idx],[data-use-src],[data-rm-src],[data-shist],[data-shist-del],[data-i],[data-itab],[data-tab],[data-action="open-search"]');
    if (!t) return;
    if (t.dataset.action === 'open-search') { e.preventDefault(); openSearch(); return; }
    if (t.dataset.sbInsp) { openInspector(t.dataset.sbInsp); return; }
    if (t.dataset.insp) { openInspector(t.dataset.insp); return; }
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast('Source removed', 'success'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; runCustom(); return; }
    if (t.dataset.shistDel) {
      e.stopPropagation();
      var chip = t.closest('.shist-chip');
      if (chip) { chip.style.opacity = '0'; chip.style.transform = 'scale(0.95)'; }
      var val = t.dataset.shistDel;
      setTimeout(function () { removeSHistItem(val); }, 110);
      return;
    }
    if (t.dataset.shist) {
      el('sInput').value = t.dataset.shist;
      if (el('sClearBtn')) el('sClearBtn').hidden = false;
      commitSHist(t.dataset.shist);
      runSearch(1, { recordHistory: false });
      return;
    }
    if (t.dataset.itab) { inspTab = t.dataset.itab; renderInspBody(); return; }
    if (t.dataset.job) return t.dataset.job === 'save' ? saveToDevice([t.dataset.id], 'kyoko_' + t.dataset.id + '.zip') : run(t.dataset.job, t.dataset.id);
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) {
      tab = t.dataset.tab; page = 1;
      $$('[data-tab]').forEach(function (b) { var on = b.dataset.tab === tab; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
      renderQueue(); return;
    }
    if (t.dataset.srCopy) {
      commitSHist(el('sInput') ? el('sInput').value : '');
      copyText(t.dataset.srCopy).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); });
      return;
    }
    if (t.dataset.qrIdx != null) {
      var qit = searchItems[Number(t.dataset.qrIdx)];
      if (qit) openQrModal(qit.name, qit.magnet, qit.info_hash || extractInfoHash(qit.magnet));
      return;
    }
    if (t.dataset.addIdx != null) {
      var item = searchItems[Number(t.dataset.addIdx)];
      if (!item || !item.magnet) { toast('Missing magnet link', 'error'); return; }
      commitSHist(el('sInput') ? el('sInput').value : '');
      t.disabled = true;
      addText(item.magnet).then(function (r) {
        if (r.ok) { added[String(item.magnet).slice(0, 90)] = 1; t.classList.remove('btn-primary'); t.classList.add('sr-added'); t.innerHTML = I('check', 14) + '<span>Added</span>'; }
        else t.disabled = false;
      });
    }
  });
  document.addEventListener('click', function (e) {
    if (!selecting || e.target.closest('button, a, input, select, .menu-pop')) return;
    var row = e.target.closest('.q-row[data-id]');
    if (!row) return;
    var j = jobById(row.dataset.id);
    if (!j || j.is_webrtc) return;
    toggleJobSel(row.dataset.id, e.shiftKey);
  });
  document.addEventListener('change', function (e) { var c = e.target.getAttribute && e.target.getAttribute('data-sel'); if (c) toggleJobSel(c, false); });
  document.addEventListener('kyoko:shortcut', function (e) {
    var a = e.detail && e.detail.action;
    if (a === 'open_search') { e.preventDefault(); openSearch(); }
    else if (a === 'add_magnet' && el('magnetInput')) el('magnetInput').focus();
    else if (a === 'import_torrent' && el('torrentFileInput')) el('torrentFileInput').click();
    else if (a === 'focus_search' && el('qSearch')) el('qSearch').focus();
  });
  document.addEventListener('kyoko:engine-mode', function (e) {
    if (e.detail && e.detail.mode) { S.torrent_engine_mode = e.detail.mode; poll(); }
  });

  if (el('sbNewTransfer')) el('sbNewTransfer').addEventListener('click', function () { if (el('magnetInput')) el('magnetInput').focus(); });
  if (el('addForm')) el('addForm').addEventListener('submit', function (e) { e.preventDefault(); addFromBox(); });
  if (el('magnetInput')) {
    el('magnetInput').addEventListener('input', syncComposerBtn);
    el('magnetInput').addEventListener('paste', function (e) {
      var txt = (e.clipboardData && e.clipboardData.getData('text')) || '';
      if (/[\r\n]/.test(txt)) {
        var lines = txt.split(/[\r\n]+/).map(function (s) { return s.trim(); }).filter(Boolean);
        if (lines.length > 1) { e.preventDefault(); addText(lines.join('\n')); }
      }
    });
  }
  if (el('btnImportFile')) el('btnImportFile').addEventListener('click', function () { if (el('torrentFileInput')) el('torrentFileInput').click(); });
  if (el('torrentFileInput')) el('torrentFileInput').addEventListener('change', function (e) { importFiles(e.target.files); e.target.value = ''; });
  var comp = el('addForm'), origPh = el('magnetInput') ? el('magnetInput').placeholder : '';
  if (comp) {
    ['dragenter', 'dragover'].forEach(function (n) {
      comp.addEventListener(n, function (e) {
        e.preventDefault(); comp.classList.add('is-dragover');
        if (el('magnetInput')) el('magnetInput').placeholder = 'Drop .torrent file to add';
      });
    });
    ['dragleave', 'drop'].forEach(function (n) {
      comp.addEventListener(n, function (e) {
        e.preventDefault(); comp.classList.remove('is-dragover');
        if (el('magnetInput')) el('magnetInput').placeholder = origPh;
      });
    });
    comp.addEventListener('drop', function (e) {
      var f = e.dataTransfer && e.dataTransfer.files;
      if (f && f.length) importFiles(f);
      else if (e.dataTransfer) { var t = e.dataTransfer.getData('text'); if (t && el('magnetInput')) { el('magnetInput').value = t.trim(); syncComposerBtn(); } }
    });
  }
  if (el('qSearchWrap')) bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  if (el('btnQueueMenu')) el('btnQueueMenu').addEventListener('click', function () {
    openKMenu(this, [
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
  if (el('btnSelect')) el('btnSelect').addEventListener('click', function () { setSelecting(!selecting); });
  if (el('bPause')) el('bPause').addEventListener('click', async function () { var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); toast('Paused ' + (r.count || 0), 'success'); });
  if (el('bResume')) el('bResume').addEventListener('click', async function () { var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); toast('Resumed ' + (r.count || 0), 'success'); });
  if (el('bZip')) el('bZip').addEventListener('click', function () { saveToDevice(Array.from(selected), 'kyoko_selected.zip'); });
  if (el('bRemove')) el('bRemove').addEventListener('click', async function () {
    var ok = await dialog({ title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Also delete downloaded files</span></label>' });
    if (!ok) return;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: !!document.getElementById('rmFiles').checked });
    setSelecting(false); toast('Removed ' + (r.count || 0), 'success');
  });
  if (el('btnSearch')) el('btnSearch').addEventListener('click', openSearch);
  if (el('btnColabSearch')) el('btnColabSearch').addEventListener('click', openSearch);
  if (el('btnMount')) el('btnMount').addEventListener('click', async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Drive mount failed', r.ok ? 'success' : 'error'); });
  if (el('colabAutoSync')) el('colabAutoSync').addEventListener('change', async function () { var on = !!this.checked; await act('save_settings', { settings: { drive_auto_sync: on } }); toast(on ? 'Drive auto-sync enabled' : 'Drive auto-sync disabled', 'success'); });
  if (el('btnSyncNow')) el('btnSyncNow').addEventListener('click', async function () { var r = await act('sync_drive_now'); toast(r.ok ? 'Drive sync complete' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); });
  $$('[data-close]').forEach(function (b) { b.addEventListener('click', closeDrawers); });
  if (el('drawerBg')) el('drawerBg').addEventListener('click', closeDrawers);
  if (el('wrReconnect')) el('wrReconnect').addEventListener('click', poll);

  var sTimer = null, sInput = el('sInput'), sClear = el('sClearBtn');
  if (el('torrentSearchForm')) {
    el('torrentSearchForm').addEventListener('submit', function (e) {
      e.preventDefault(); clearTimeout(sTimer);
      var q = sInput ? sInput.value.trim() : '';
      if (!q) return;
      commitSHist(q);
      runSearch(1, { recordHistory: false });
    });
  }
  if (sInput) {
    sInput.addEventListener('input', function () {
      if (sClear) sClear.hidden = sInput.value.length === 0;
      clearTimeout(sTimer);
      var q = sInput.value.trim();
      if (!q) { runSearch(0, { recordHistory: false }); return; }
      if (q.length < 3) return;
      sTimer = setTimeout(function () { runSearch(1, { recordHistory: false }); }, 420);
    });
    sInput.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && sInput.value) {
        clearTimeout(sTimer); sInput.value = '';
        if (sClear) sClear.hidden = true;
        runSearch(0, { recordHistory: false }); e.stopPropagation();
      }
    });
  }
  if (sClear) sClear.addEventListener('click', function () {
    clearTimeout(sTimer); if (sInput) { sInput.value = ''; sInput.focus(); }
    sClear.hidden = true; runSearch(0, { recordHistory: false });
  });
  if (el('sHistClearAll')) el('sHistClearAll').addEventListener('click', clearAllSHist);
  ['sSource', 'sSort', 'sSeeders'].forEach(function (id) {
    if (el(id)) el(id).addEventListener('change', function () {
      if (id === 'sSource' && el('sSource').value.indexOf('custom:') === 0) runSearch(1, { recordHistory: false });
      else if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
    });
  });
  if (el('sPrev')) el('sPrev').addEventListener('click', function () { runSearch(sPage - 1, { recordHistory: false }); });
  if (el('sNext')) el('sNext').addEventListener('click', function () { runSearch(sPage + 1, { recordHistory: false }); });
  if (el('sUrlBtn')) el('sUrlBtn').addEventListener('click', function () {
    var p = el('sCustom'); p.classList.toggle('hidden');
    el('sUrlBtn').classList.toggle('active', !p.classList.contains('hidden'));
    if (!p.classList.contains('hidden') && el('sUrl')) el('sUrl').focus();
  });
  if (el('sCustomForm')) el('sCustomForm').addEventListener('submit', function (e) { e.preventDefault(); runCustom(); });
  if (el('sSeeders')) el('sSeeders').value = String(S.min_seeders_default || 0);

  syncSourceDropdown(); renderSHist(); runSearch(0, { recordHistory: false }); poll(); setInterval(poll, 2000);
  if (new URLSearchParams(location.search).get('search') === '1') openSearch();
"""
