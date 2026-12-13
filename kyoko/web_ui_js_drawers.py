# kyoko/web_ui_js_drawers.py — Hub composer, Search drawer, Inspector drawer, and event wiring.

DASH_JS_DRAWERS = r"""
  /* ---------- composer ---------- */
  function addWebRtcItems(text) {
    var parts = String(text || '').split(/[\n,]+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!parts.length) return { ok: false, error: 'Nothing to add' };
    var wr = loadWr();
    parts.forEach(function (p) {
      var m = p.match(/dn=([^&]+)/i);
      var nm = m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : p.slice(0, 64);
      wr.unshift({ id: 'wr_' + Math.random().toString(36).slice(2, 9), name: nm, status: el('addPaused').checked ? 'paused' : 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0, peers: 0, seeders: 0, is_webrtc: true, source: p });
    });
    saveWr(wr);
    if (engineMode === 'webrtc') enterWebRtcFallback(); else poll();
    toast('Queued ' + parts.length + ' item(s) in WebRTC Hub', 'success');
    return { ok: true, added: parts.length };
  }
  async function addText(text, extra) {
    if (engineMode === 'webrtc') return addWebRtcItems(text);
    var r = await api('add', Object.assign({ text: text, category: 'Default', start_paused: el('addPaused').checked }, extra || {}));
    if (r.offline) return addWebRtcItems(text);
    if (r.state) apply(r.state);
    if (r.ok) {
      if (el('addSeq').checked && st && !st.sequential) await act('set_sequential', { enabled: true });
      toast('Added ' + (r.added || 1) + ' transfer(s)' + (r.warning ? ' — ' + r.warning : ''), 'success');
    } else toast(r.error || 'Could not add transfer', 'error');
    return r;
  }
  async function addFromBox() {
    var t = el('magnetIn').value.trim();
    if (!t) { toast('Paste magnet URLs or info hashes first', 'error'); el('magnetIn').focus(); return; }
    var r = await addText(t);
    if (r.ok) el('magnetIn').value = '';
  }
  async function pasteClip() {
    try {
      var t = await navigator.clipboard.readText();
      if (!t || !t.trim()) { toast('Clipboard is empty', 'error'); return; }
      var ta = el('magnetIn');
      ta.value = (ta.value ? ta.value.replace(/\s+$/, '') + ', ' : '') + t.trim();
      ta.focus(); toast('Pasted from clipboard', 'success');
    } catch (e) { toast('Clipboard blocked — press Ctrl+V', 'error'); el('magnetIn').focus(); }
  }
  async function importFiles(files) {
    files = Array.prototype.filter.call(files || [], function (f) { return /\.torrent$/i.test(f.name); });
    if (!files.length) { toast('Choose one or more .torrent files', 'error'); return; }
    if (engineMode === 'webrtc') {
      var wr = loadWr();
      files.forEach(function (f) { wr.unshift({ id: 'wr_' + Math.random().toString(36).slice(2, 9), name: f.name, status: 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: f.size, dl_speed: 0, ul_speed: 0, is_webrtc: true }); });
      saveWr(wr); enterWebRtcFallback(); toast('Queued ' + files.length + ' .torrent file(s) in WebRTC Hub', 'success'); return;
    }
    var ups = [];
    for (var i = 0; i < files.length; i++) {
      var b64 = await new Promise(function (res) { var fr = new FileReader(); fr.onload = function () { res(String(fr.result || '').split(',')[1] || ''); }; fr.readAsDataURL(files[i]); });
      ups.push({ name: files[i].name, b64: b64 });
    }
    var r = await api('add', { files: ups, category: 'Default', start_paused: el('addPaused').checked });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- drawers & search ---------- */
  function showDrawer(which, title, html) {
    var d = el(which); d.classList.add('open'); el('drawerBg').classList.add('open');
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers() { $$('.drawer').forEach(function (d) { d.classList.remove('open'); }); el('drawerBg').classList.remove('open'); }
  window.__escStack.push(function () { if (el('drawerBg').classList.contains('open')) { closeDrawers(); return true; } if (selecting) { setSelecting(false); return true; } return false; });

  var sPage = 1, sSeq = 0, sMode = 'index', searchItems = [], added = {};
  function openSearch() { showDrawer('searchDrawer'); setTimeout(function () { el('sInput').focus(); }, 120); }
  function setSearchBusy(on) { var bar = el('sProgress'); if (bar) bar.classList.toggle('active', !!on); }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = String(it.magnet || '').slice(0, 90), done = !!added[key];
    return '<div class="sr-item"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-row">' +
      '<div class="sr-meta"><span class="mono">' + (it.size ? fmtBytes(it.size) : '--') + '</span>' +
      '<span class="badge success">S ' + (it.seeders || 0) + '</span><span class="badge">L ' + (it.leechers || 0) + '</span><span class="badge">' + esc(it.source || 'Web') + '</span></div>' +
      '<button class="btn sm primary" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button></div></div>';
  }
  async function runSearch(p) {
    var q = el('sInput').value.trim(), box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    var seq = ++sSeq;
    if (!q) {
      setSearchBusy(false); searchItems = [];
      box.innerHTML = '<div class="empty"><span class="tile lg">' + I('torrent', 24) + '</span><h3>Search torrents</h3></div>';
      status.textContent = ''; pager.classList.add('hidden'); return;
    }
    sPage = Math.max(1, p || 1); sMode = 'index';
    setSearchBusy(true); status.textContent = ''; box.innerHTML = skelHtml(); pager.classList.add('hidden');
    var r = await act('search', { query: q, source: 'all', page: sPage, page_size: 12, min_seeders: Number(el('sSeeders').value || 0) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    searchItems = r.results || [];
    var totalPages = Math.max(1, Number(r.total_pages || 1));
    status.textContent = (r.total || searchItems.length) + ' result(s)';
    box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No results</h3></div>';
    if (totalPages > 1) {
      pager.classList.remove('hidden'); el('sInfo').textContent = 'Page ' + sPage + ' of ' + totalPages;
      el('sPrev').disabled = sPage <= 1; el('sNext').disabled = sPage >= totalPages || !r.has_more;
    } else pager.classList.add('hidden');
    var db = el('searchDrawer').querySelector('.drawer-body'); if (db) db.scrollTop = 0;
  }
  function renderSources() {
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
    var r = await act('search_custom_url', { url: url, query: q, save_source: el('sSave').checked });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    el('sStatus').textContent = searchItems.length + ' result(s)';
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No magnets found</h3></div>';
    if (el('sSave').checked) toast('Source saved', 'success');
  }

  /* ---------- inspector ---------- */
  var inspId = null, inspFiles = [], inspTr = [];
  async function openInspector(id) {
    inspId = id; showDrawer('insp', 'Transfer details', skelHtml());
    var r = await act('get_details', { job_id: id });
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    var j = jobById(id) || {}; inspFiles = r.files || []; inspTr = r.trackers || [];
    el('insp').querySelector('.drawer-title span').textContent = r.name || 'Transfer details';
    var openBtn = K.inColab ? '' : '<button class="btn sm" data-i="folder" type="button">' + I('folder-open', 14) + '<span>Open folder</span></button>';
    el('insp').querySelector('.drawer-body').innerHTML =
      '<div><div class="insp-row"><span>Status</span><span class="badge ' + ((STATUS[r.status] || [0, ''])[1]) + '">' + esc((STATUS[r.status] || [r.status])[0]) + '</span></div>' +
      '<div class="insp-row"><span>Folder</span><span class="mono">' + esc(r.job_dir || '--') + '</span></div>' +
      '<div class="insp-row"><span>Size</span><span class="mono">' + fmtBytes(j.total_bytes) + ' · ' + Number(j.pct || 0).toFixed(1) + '%</span></div>' +
      '<div class="insp-row"><span>Seeders / peers</span><span class="mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + '</span></div></div>' +
      '<div class="cluster"><button class="btn sm" data-i="save" type="button">' + I('hard-drive-download', 14) + '<span>Save to device</span></button><button class="btn sm" data-i="scan" type="button">' + I('scan-search', 14) + '<span>Scan</span></button>' + openBtn + '</div>' +
      '<div class="panel flush"><div class="panel-head"><div class="panel-title">Files <span class="badge">' + inspFiles.length + '</span></div><div class="search" id="iFSearch"><span>' + I('search', 15) + '</span><input type="text" placeholder="" aria-label="Search files"><button type="button" class="clear" aria-label="Clear">' + I('x', 13) + '</button></div></div><div id="iFiles" style="max-height:260px;overflow-y:auto;padding:0 16px"></div>' +
      '<div class="cluster" style="padding:12px 16px;border-top:1px solid var(--border-subtle)"><button class="btn sm primary" data-i="apply" type="button">Apply</button><button class="btn sm" data-i="all" type="button">All</button><button class="btn sm" data-i="none" type="button">None</button><button class="btn sm" data-i="zipsel" type="button">' + I('file-archive', 14) + '<span>Zip selected</span></button></div></div>' +
      '<div class="panel flush"><div class="panel-head"><div class="panel-title">Trackers <span class="badge">' + inspTr.length + '</span></div></div><div id="iTr" style="max-height:160px;overflow-y:auto;padding:0 16px"></div>' +
      '<div class="field" style="padding:12px 16px;border-top:1px solid var(--border-subtle)"><textarea id="iAddTr" class="input" rows="2" placeholder="Tracker URLs, one per line"></textarea><button class="btn sm" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 14) + '<span>Add trackers</span></button></div></div>';
    bindSearch(el('iFSearch'), renderFiles, 120); renderFiles(); renderTr();
  }
  function renderFiles() {
    var s = el('iFSearch'); var m = makeMatcher(s ? s.querySelector('input').value : ''); var box = el('iFiles'); if (!box) return;
    var list = inspFiles.filter(function (f) { return m(f.rel || f.full || ''); });
    box.innerHTML = list.length ? list.map(function (f) {
      return '<label class="insp-file"><input type="checkbox" class="fsel" value="' + f.index + '" data-path="' + esc(f.full || '') + '"' + (f.selected ? ' checked' : '') + '><span class="nm">' + esc(f.rel || f.full) + '</span><span class="sz">' + fmtBytes(f.size) + '</span></label>';
    }).join('') : '<div class="empty" style="padding:20px">' + (inspFiles.length ? 'No files match.' : 'Waiting for metadata…') + '</div>';
  }
  function renderTr() { var b = el('iTr'); if (b) b.innerHTML = inspTr.length ? inspTr.map(function (t) { return '<div class="insp-file"><span class="nm mono" style="font-size:12px">' + esc(typeof t === 'string' ? t : (t.url || '')) + '</span></div>'; }).join('') : '<div class="empty" style="padding:20px">No trackers reported.</div>'; }
  async function inspAction(a) {
    var id = inspId, boxes = $$('.fsel', el('insp'));
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'scan') return scan(id);
    if (a === 'folder') return openFolder(id);
    if (a === 'all' || a === 'none') { boxes.forEach(function (b) { b.checked = a === 'all'; }); return; }
    if (a === 'apply') { var idx = boxes.filter(function (b) { return b.checked; }).map(function (b) { return Number(b.value); }); if (!idx.length) { toast('Select at least one file', 'error'); return; } var r = await run('select_files', id, { indices: idx }); toast(r.ok ? 'Selection updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); return; }
    if (a === 'zipsel') { var paths = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-path'); }).filter(Boolean); if (!paths.length) { toast('Select at least one file', 'error'); return; } var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' }); if (z.ok && z.url) { download(z.url); toast('Saving archive', 'success'); } else toast(z.error || 'Failed', 'error'); return; }
    if (a === 'addtr') { var t = (el('iAddTr').value || '').trim(); if (!t) return; var r2 = await run('add_trackers', id, { trackers: t }); if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; } }
  }

  /* ---------- event wiring ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-job],[data-kebab],[data-add-idx],[data-use-src],[data-rm-src],[data-i],[data-tab]'); if (!t) return;
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast('Source removed', 'success'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; return; }
    if (t.dataset.job) return t.dataset.job === 'save' ? saveToDevice([t.dataset.id], 'kyoko_' + t.dataset.id + '.zip') : run(t.dataset.job, t.dataset.id);
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) { tab = t.dataset.tab; page = 1; $$('[data-tab]').forEach(function (b) { b.classList.toggle('active', b.dataset.tab === tab); }); renderQueue(); return; }
    if (t.dataset.addIdx != null) {
      var item = searchItems[Number(t.dataset.addIdx)];
      if (!item || !item.magnet) { toast('Missing magnet link', 'error'); return; }
      t.disabled = true;
      addText(item.magnet).then(function (r) {
        if (r.ok) { added[String(item.magnet).slice(0, 90)] = 1; t.innerHTML = I('check', 14) + '<span>Added</span>'; }
        else t.disabled = false;
      });
    }
  });
  document.addEventListener('click', function (e) {
    if (!selecting) return;
    if (e.target.closest('button, a, input, select, .menu-pop')) return;
    var row = e.target.closest('.job[data-id]');
    if (!row) return;
    var j = jobById(row.dataset.id);
    if (!j || j.is_webrtc) return;
    toggleJobSel(row.dataset.id, e.shiftKey);
  });
  document.addEventListener('change', function (e) {
    var c = e.target.getAttribute && e.target.getAttribute('data-sel');
    if (c) toggleJobSel(c, false);
  });
  document.addEventListener('kyoko:shortcut', function (e) {
    var a = e.detail && e.detail.action;
    if (a === 'open_search') { e.preventDefault(); openSearch(); }
    else if (a === 'add_magnet') { el('magnetIn').focus(); }
    else if (a === 'import_torrent') { el('torrentFile').click(); }
    else if (a === 'focus_search') { el('qSearch').focus(); }
  });

  el('btnAddQ').onclick = addFromBox; el('btnPaste').onclick = pasteClip;
  el('btnImport').onclick = function () { el('torrentFile').click(); };
  el('torrentFile').onchange = function (e) { importFiles(e.target.files); e.target.value = ''; };
  if (el('addWebRtc')) el('addWebRtc').addEventListener('change', async function () { var on = !!el('addWebRtc').checked; S.webtorrent_enabled = on; await api('settings', { webtorrent_enabled: on }); toast(on ? 'WebRTC hybrid on' : 'WebRTC hybrid off', 'success'); poll(); });
  var comp = el('composer');
  ['dragenter', 'dragover'].forEach(function (n) { comp.addEventListener(n, function (e) { e.preventDefault(); comp.classList.add('dragover'); }); });
  ['dragleave', 'drop'].forEach(function (n) { comp.addEventListener(n, function (e) { e.preventDefault(); comp.classList.remove('dragover'); }); });
  comp.addEventListener('drop', function (e) { var f = e.dataTransfer.files; if (f && f.length) importFiles(f); else { var t = e.dataTransfer.getData('text'); if (t) el('magnetIn').value += (el('magnetIn').value ? ', ' : '') + t; } });
  el('magnetIn').addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) addFromBox(); });
  bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  ['catFilter', 'sortBy'].forEach(function (id) { el(id).addEventListener('change', function () { page = 1; renderQueue(); }); });
  if (el('btnQueueMenu')) el('btnQueueMenu').onclick = function () {
    KMenu.open(this, [
      { label: 'Pause all', icon: 'pause', onClick: function () { run('pause_all'); toast('Paused all'); } },
      { label: 'Resume all', icon: 'play', onClick: function () { run('resume_all'); toast('Resumed all'); } },
      { sep: true },
      { label: 'Clear completed', icon: 'trash-2', danger: true, onClick: async function () { if (await dialog({ title: 'Clear completed?', text: 'Files stay on disk.', confirm: 'Clear' })) run('clear_finished'); } }
    ]);
  };
  el('magnetIn').addEventListener('input', function () {
    this.style.height = 'auto';
    this.style.height = Math.min(112, Math.max(44, this.scrollHeight)) + 'px';
  });
  el('qPrev').onclick = function () { page = Math.max(1, page - 1); renderQueue(); }; el('qNext').onclick = function () { page++; renderQueue(); };
  el('bAll').onclick = function () { filtered().forEach(function (j) { if (!j.is_webrtc) selected.add(j.id); }); renderQueue(); };
  el('bNone').onclick = function () { selected.clear(); lastSelId = null; renderQueue(); };
  if (el('bDone')) el('bDone').onclick = function () { setSelecting(false); };
  if (el('btnSelect')) el('btnSelect').onclick = function () { setSelecting(!selecting); };
  el('bPause').onclick = async function () { var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); toast('Paused ' + (r.count || 0), 'success'); };
  el('bResume').onclick = async function () { var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); toast('Resumed ' + (r.count || 0), 'success'); };
  el('bZip').onclick = function () { saveToDevice(Array.from(selected), 'kyoko_selected.zip'); };
  el('bRemove').onclick = async function () {
    var ok = await dialog({ title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><i></i></span><span>Also delete downloaded files</span></label>' });
    if (!ok) return;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: !!document.getElementById('rmFiles').checked });
    setSelecting(false); toast('Removed ' + (r.count || 0), 'success');
  };
  el('btnAlt').onclick = async function () { var cur = !!(st && st.alt_speed_enabled); var r = await run('toggle_alt_speed', null, { enabled: !cur }); if (r.ok) toast(!cur ? 'Alt speed on' : 'Alt speed off', 'success'); };
  el('btnSearch').onclick = openSearch;
  var mount = el('btnMount'); if (mount) mount.onclick = async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Drive mount failed', r.ok ? 'success' : 'error'); };
  $$('[data-close]').forEach(function (b) { b.onclick = closeDrawers; }); el('drawerBg').onclick = closeDrawers;
  el('wrReconnect').onclick = poll;

  var sTimer = null, sInput = el('sInput'), sWrap = el('sSearchWrap');
  function syncS() { sWrap.classList.toggle('has-value', !!sInput.value); }
  sInput.addEventListener('input', function () { syncS(); clearTimeout(sTimer); sTimer = setTimeout(function () { runSearch(1); }, 340); });
  sInput.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') { clearTimeout(sTimer); runSearch(1); }
    else if (e.key === 'Escape' && sInput.value) { clearTimeout(sTimer); sInput.value = ''; syncS(); runSearch(0); e.stopPropagation(); }
  });
  sWrap.querySelector('.clear').addEventListener('click', function () { clearTimeout(sTimer); sInput.value = ''; syncS(); runSearch(0); sInput.focus(); });
  el('sSeeders').addEventListener('change', function () { if (el('sInput').value.trim() && sMode === 'index') runSearch(1); });
  el('sPrev').onclick = function () { runSearch(sPage - 1); }; el('sNext').onclick = function () { runSearch(sPage + 1); };
  el('sUrlBtn').onclick = function () { var p = el('sCustom'); p.classList.toggle('hidden'); el('sUrlBtn').classList.toggle('active', !p.classList.contains('hidden')); if (!p.classList.contains('hidden')) el('sUrl').focus(); };
  el('sUrlGo').onclick = runCustom; el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') runCustom(); });
  el('sSeeders').value = String(S.min_seeders_default || 0);

  runSearch(0); poll(); setInterval(poll, 2000);
  if (new URLSearchParams(location.search).get('search') === '1') openSearch();
"""
