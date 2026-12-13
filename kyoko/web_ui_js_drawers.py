# kyoko/web_ui_js_drawers.py — Hub composer, Search drawer (with Source & Sort dropdowns,
# Copy Hash/Magnet/QR, Search History), Tabbed Inspector, and Colab-safe event wiring.

DASH_JS_DRAWERS = r"""
  var SHIST_KEY = 'kyoko_search_hist_v1';
  function loadSHist() { try { return JSON.parse(localStorage.getItem(SHIST_KEY) || '[]'); } catch (e) { return []; } }
  function pushSHist(q) {
    q = String(q || '').trim(); if (!q) return;
    var arr = loadSHist().filter(function (x) { return x.toLowerCase() !== q.toLowerCase(); });
    arr.unshift(q); if (arr.length > 6) arr = arr.slice(0, 6);
    try { localStorage.setItem(SHIST_KEY, JSON.stringify(arr)); } catch (e) {}
    renderSHist();
  }
  function renderSHist() {
    var box = el('sHistChips'); if (!box) return;
    var arr = loadSHist();
    box.classList.toggle('hidden', !arr.length);
    box.innerHTML = arr.map(function (q) {
      return '<button type="button" class="chip" data-shist="' + esc(q) + '">' + I('history', 12) + '<span>' + esc(q) + '</span></button>';
    }).join('');
  }

  /* ---------- Composer (respects Auto / Normal / WebRTC / Both) ---------- */
  function addWebRtcItems(text) {
    var parts = String(text || '').split(/[\n,]+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!parts.length) return { ok: false, error: 'Nothing to add' };
    var wr = loadWr();
    parts.forEach(function (p) {
      var m = p.match(/dn=([^&]+)/i);
      var h = extractInfoHash(p);
      var nm = m ? decodeURIComponent(m[1].replace(/\+/g, ' ')) : (h ? ('Torrent ' + h.slice(0, 12)) : p.slice(0, 64));
      var mag = /^magnet:/i.test(p) ? p : buildMagnet(h, nm);
      wr.unshift({
        id: 'wr_' + Math.random().toString(36).slice(2, 9), name: nm,
        status: (el('addPaused') && el('addPaused').checked) ? 'paused' : 'webrtc',
        category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0,
        peers: 0, seeders: 0, is_webrtc: true, source: p, info_hash: h, magnet: mag
      });
    });
    saveWr(wr);
    announceActiveWr(wr);
    if (connState === 'offline') enterWebRtcFallback(); else poll();
    toast('Queued ' + parts.length + ' item(s) in WebRTC Hub', 'success');
    return { ok: true, added: parts.length };
  }
  async function addText(text, extra) {
    var pref = getEnginePref(), useWrBox = !!(el('addWebRtc') && el('addWebRtc').checked);
    if (pref === 'webtorrent') return addWebRtcItems(text);
    if (connState === 'offline') {
      if (pref === 'normal') { toast('Local terminal engine is offline (Normal mode)', 'error'); return { ok: false }; }
      return addWebRtcItems(text);
    }
    var r = await api('add', Object.assign({ text: text, category: 'Default', start_paused: !!(el('addPaused') && el('addPaused').checked) }, extra || {}));
    if (r.offline) {
      if (pref === 'normal') { toast('Local terminal engine is offline', 'error'); return r; }
      return addWebRtcItems(text);
    }
    if (pref === 'both' || useWrBox) addWebRtcItems(text);
    if (r.state) apply(r.state);
    if (r.ok) {
      if (el('addSeq') && el('addSeq').checked && st && !st.sequential) await act('set_sequential', { enabled: true });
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
    var r = await api('add', { files: ups, category: 'Default', start_paused: !!(el('addPaused') && el('addPaused').checked) });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- Drawers & Search ---------- */
  function showDrawer(which, title, html) {
    var d = el(which); if (!d) return;
    d.classList.add('open'); el('drawerBg').classList.add('open');
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers() { $$('.drawer').forEach(function (d) { d.classList.remove('open'); }); el('drawerBg').classList.remove('open'); }
  window.__escStack.push(function () { if (el('drawerBg').classList.contains('open')) { closeDrawers(); return true; } if (selecting) { setSelecting(false); return true; } return false; });

  var sPage = 1, sSeq = 0, sMode = 'index', searchItems = [], added = {};
  function openSearch() { showDrawer('searchDrawer'); renderSHist(); setTimeout(function () { if (el('sInput')) el('sInput').focus(); }, 120); }
  function setSearchBusy(on) { var bar = el('sProgress'); if (bar) bar.classList.toggle('active', !!on); }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = String(it.magnet || '').slice(0, 90), done = !!added[key];
    var h = it.info_hash || extractInfoHash(it.magnet || '');
    return '<div class="sr-item"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-row">' +
      '<div class="sr-meta"><span class="mono">' + (it.size ? fmtBytes(it.size) : '--') + '</span>' +
      '<span class="badge success">S ' + (it.seeders || 0) + '</span><span class="badge">L ' + (it.leechers || 0) + '</span><span class="badge">' + esc(it.source || 'Web') + '</span></div>' +
      '<div class="sr-acts">' +
        (h ? '<button class="icon-btn sm" type="button" data-copy="' + esc(h) + '" title="Copy Infohash" aria-label="Copy Infohash">' + I('hash', 14) + '</button>' : '') +
        (it.magnet ? '<button class="icon-btn sm" type="button" data-copy="' + esc(it.magnet) + '" title="Copy Magnet URL" aria-label="Copy Magnet">' + I('magnet', 14) + '</button>' : '') +
        '<button class="icon-btn sm" type="button" data-qr-idx="' + idx + '" title="Share QR" aria-label="Share QR">' + I('qr-code', 14) + '</button>' +
        '<button class="btn sm primary" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button>' +
      '</div></div></div>';
  }
  function syncSourceDropdown() {
    var sel = el('sSource'); if (!sel) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || (S && S.custom_search_urls) || [];
    var opts = [
      ['all', 'Source: All Indexes'],
      ['archive', 'Internet Archive'],
      ['apibay', 'APIBay'],
      ['yts', 'YTS Movies']
    ];
    list.forEach(function (c) { opts.push(['custom:' + c.url, 'Custom: ' + c.name]); });
    setOptions(sel, opts, (S && S.search_source_default) || 'all');
  }
  async function runSearch(p) {
    var q = el('sInput').value.trim(), box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    var src = el('sSource') ? el('sSource').value : 'all';
    var sort = el('sSort') ? el('sSort').value : 'seeders';
    var seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) {
      setSearchBusy(false); searchItems = [];
      box.innerHTML = '<div class="empty"><span class="tile lg">' + I('bittorrent', 24) + '</span><h3>Search torrents</h3><p>Choose an index above or enter a custom RSS/HTML/JSON URL.</p></div>';
      status.textContent = ''; pager.classList.add('hidden'); return;
    }
    if (q) pushSHist(q);
    if (src.indexOf('custom:') === 0) {
      el('sUrl').value = src.slice(7);
      return runCustom();
    }
    sPage = Math.max(1, p || 1); sMode = 'index';
    setSearchBusy(true); status.textContent = ''; box.innerHTML = skelHtml(); pager.classList.add('hidden');
    var r = await act('search', { query: q, source: src, sort_by: sort, page: sPage, page_size: 12, min_seeders: Number(el('sSeeders').value || 0) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    searchItems = r.results || [];
    var totalPages = Math.max(1, Number(r.total_pages || 1));
    status.textContent = (r.total || searchItems.length) + ' result(s) · ' + (el('sSource') ? el('sSource').options[el('sSource').selectedIndex].text : 'All');
    box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No results found</h3></div>';
    if (totalPages > 1) {
      pager.classList.remove('hidden'); el('sInfo').textContent = 'Page ' + sPage + ' of ' + totalPages;
      el('sPrev').disabled = sPage <= 1; el('sNext').disabled = sPage >= totalPages || !r.has_more;
    } else pager.classList.add('hidden');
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
    var r = await act('search_custom_url', { url: url, query: q, save_source: el('sSave').checked });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    el('sStatus').textContent = searchItems.length + ' result(s) from custom URL';
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No torrents or magnets found at that URL</h3></div>';
    if (el('sSave').checked) toast('Custom source saved to dropdown', 'success');
  }

  /* ---------- Tabbed Transfer Inspector ---------- */
  var inspId = null, inspFiles = [], inspTr = [], inspTab = 'overview', inspData = null;
  async function openInspector(id) {
    inspId = id; inspTab = 'overview'; showDrawer('insp', 'Transfer details', skelHtml());
    var r = await act('get_details', { job_id: id });
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    inspData = r; inspFiles = r.files || []; inspTr = r.trackers || [];
    el('insp').querySelector('.drawer-title span').textContent = r.name || 'Transfer details';
    renderInspBody();
  }
  function renderInspBody() {
    var r = inspData || {}, j = jobById(inspId) || {};
    var h = jobHash(j) || r.info_hash || '', mag = jobMagnet(j) || r.magnet || '';
    var openBtn = K.inColab ? '' : '<button class="btn sm" data-i="folder" type="button">' + I('folder-open', 14) + '<span>Open folder</span></button>';
    var tabs = '<div class="insp-tabs">' +
      ['overview', 'files', 'trackers', 'magnet'].map(function (t) {
        var lab = t === 'overview' ? 'Overview' : (t === 'files' ? 'Files (' + inspFiles.length + ')' : (t === 'trackers' ? 'Trackers (' + inspTr.length + ')' : 'Magnet & Hash'));
        return '<button type="button" class="insp-tab' + (inspTab === t ? ' active' : '') + '" data-itab="' + t + '">' + lab + '</button>';
      }).join('') + '</div>';
    var content = '';
    if (inspTab === 'overview') {
      content =
        '<div><div class="insp-row"><span>Status</span><span class="badge ' + ((STATUS[r.status] || [0, ''])[1]) + '">' + esc((STATUS[r.status] || [r.status])[0]) + '</span></div>' +
        '<div class="insp-row"><span>Folder</span><span class="mono" style="font-size:12px">' + esc(r.job_dir || '--') + '</span></div>' +
        '<div class="insp-row"><span>Size &amp; progress</span><span class="mono">' + fmtBytes(j.total_bytes) + ' · ' + Number(j.pct || 0).toFixed(1) + '%</span></div>' +
        '<div class="insp-row"><span>Seeders / peers</span><span class="mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + '</span></div>' +
        (h ? '<div class="insp-row"><span>Infohash</span><span class="mono" style="font-size:12px">' + esc(h.slice(0, 16)) + '…</span></div>' : '') + '</div>' +
        '<div class="cluster"><button class="btn sm" data-i="save" type="button">' + I('hard-drive-download', 14) + '<span>Save</span></button>' +
        '<button class="btn sm" data-i="scan" type="button">' + I('scan-search', 14) + '<span>Scan</span></button>' + openBtn +
        (mag || h ? '<button class="btn sm" data-i="qr" type="button">' + I('qr-code', 14) + '<span>QR</span></button>' : '') + '</div>';
    } else if (inspTab === 'files') {
      content =
        '<div class="panel flush"><div class="panel-head"><div class="search block" id="iFSearch"><span>' + I('search', 15) + '</span><input type="text" placeholder="Filter files..." aria-label="Search files"><button type="button" class="clear" aria-label="Clear">' + I('x', 13) + '</button></div></div>' +
        '<div id="iFiles" style="max-height:300px;overflow-y:auto;padding:0 16px"></div>' +
        '<div class="cluster" style="padding:12px 16px;border-top:1px solid var(--border-subtle)"><button class="btn sm primary" data-i="apply" type="button">Apply</button><button class="btn sm" data-i="all" type="button">All</button><button class="btn sm" data-i="none" type="button">None</button><button class="btn sm" data-i="zipsel" type="button">' + I('file-archive', 14) + '<span>Zip selected</span></button></div></div>';
    } else if (inspTab === 'trackers') {
      content =
        '<div class="panel flush"><div id="iTr" style="max-height:240px;overflow-y:auto;padding:0 16px"></div>' +
        '<div class="field" style="padding:12px 16px;border-top:1px solid var(--border-subtle)"><textarea id="iAddTr" class="input" rows="2" placeholder="Tracker URLs, one per line"></textarea><button class="btn sm" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 14) + '<span>Add trackers</span></button></div></div>';
    } else {
      content =
        '<div class="field"><label>Infohash (BTIH)</label><div class="hash">' + esc(h || 'Not available yet') + '</div>' +
        (h ? '<button class="btn sm" type="button" data-copy="' + esc(h) + '" style="align-self:flex-start">' + I('hash', 14) + '<span>Copy Infohash</span></button>' : '') + '</div>' +
        '<div class="field"><label>Magnet URI</label><div class="hash">' + esc(mag || 'Not available yet') + '</div>' +
        (mag ? '<div class="cluster"><button class="btn sm primary" type="button" data-copy="' + esc(mag) + '">' + I('magnet', 14) + '<span>Copy Magnet</span></button><button class="btn sm" type="button" data-i="qr">' + I('qr-code', 14) + '<span>Show QR</span></button></div>' : '') + '</div>';
    }
    el('insp').querySelector('.drawer-body').innerHTML = tabs + content;
    if (inspTab === 'files') { bindSearch(el('iFSearch'), renderFiles, 120); renderFiles(); }
    if (inspTab === 'trackers') renderTr();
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
    var id = inspId, boxes = $$('.fsel', el('insp')), j = jobById(id) || {};
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'scan') return scan(id);
    if (a === 'folder') return openFolder(id);
    if (a === 'qr') return openQrModal(j.name || 'Transfer', jobMagnet(j), jobHash(j));
    if (a === 'all' || a === 'none') { boxes.forEach(function (b) { b.checked = a === 'all'; }); return; }
    if (a === 'apply') { var idx = boxes.filter(function (b) { return b.checked; }).map(function (b) { return Number(b.value); }); if (!idx.length) { toast('Select at least one file', 'error'); return; } var r = await run('select_files', id, { indices: idx }); toast(r.ok ? 'Selection updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); return; }
    if (a === 'zipsel') { var paths = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-path'); }).filter(Boolean); if (!paths.length) { toast('Select at least one file', 'error'); return; } var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' }); if (z.ok && z.url) { download(z.url, z.path); toast('Saving archive', 'success'); } else toast(z.error || 'Failed', 'error'); return; }
    if (a === 'addtr') { var t = (el('iAddTr').value || '').trim(); if (!t) return; var r2 = await run('add_trackers', id, { trackers: t }); if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; } }
  }

  /* ---------- Event Wiring (Null-Safe for Colab) ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-job],[data-kebab],[data-add-idx],[data-qr-idx],[data-use-src],[data-rm-src],[data-shist],[data-i],[data-itab],[data-tab]'); if (!t) return;
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast('Source removed', 'success'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; runCustom(); return; }
    if (t.dataset.shist) { el('sInput').value = t.dataset.shist; syncS(); runSearch(1); return; }
    if (t.dataset.itab) { inspTab = t.dataset.itab; renderInspBody(); return; }
    if (t.dataset.job) return t.dataset.job === 'save' ? saveToDevice([t.dataset.id], 'kyoko_' + t.dataset.id + '.zip') : run(t.dataset.job, t.dataset.id);
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) { tab = t.dataset.tab; page = 1; $$('[data-tab]').forEach(function (b) { b.classList.toggle('active', b.dataset.tab === tab); }); renderQueue(); return; }
    if (t.dataset.qrIdx != null) {
      var qit = searchItems[Number(t.dataset.qrIdx)];
      if (qit) openQrModal(qit.name, qit.magnet, qit.info_hash || extractInfoHash(qit.magnet));
      return;
    }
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
    if (!selecting || e.target.closest('button, a, input, select, .menu-pop')) return;
    var row = e.target.closest('.job[data-id]');
    if (!row) return;
    var j = jobById(row.dataset.id);
    if (!j || j.is_webrtc) return;
    toggleJobSel(row.dataset.id, e.shiftKey);
  });
  document.addEventListener('change', function (e) { var c = e.target.getAttribute && e.target.getAttribute('data-sel'); if (c) toggleJobSel(c, false); });
  document.addEventListener('kyoko:shortcut', function (e) {
    var a = e.detail && e.detail.action;
    if (a === 'open_search') { e.preventDefault(); openSearch(); }
    else if (a === 'add_magnet' && el('magnetIn')) el('magnetIn').focus();
    else if (a === 'import_torrent' && el('torrentFile')) el('torrentFile').click();
    else if (a === 'focus_search' && el('qSearch')) el('qSearch').focus();
  });
  document.addEventListener('kyoko:engine-mode', function (e) {
    if (e.detail && e.detail.mode) { S.torrent_engine_mode = e.detail.mode; updateEnginePill(); poll(); }
  });

  if (el('enginePill')) el('enginePill').addEventListener('click', function () {
    var cur = getEnginePref(), next = MODE_ORDER[(MODE_ORDER.indexOf(cur) + 1) % MODE_ORDER.length];
    if (window.setEngineMode) window.setEngineMode(next);
  });
  if (el('btnAddQ')) el('btnAddQ').addEventListener('click', addFromBox);
  if (el('btnPaste')) el('btnPaste').addEventListener('click', pasteClip);
  if (el('btnImport')) el('btnImport').addEventListener('click', function () { el('torrentFile').click(); });
  if (el('torrentFile')) el('torrentFile').addEventListener('change', function (e) { importFiles(e.target.files); e.target.value = ''; });
  if (el('addWebRtc')) el('addWebRtc').addEventListener('change', async function () {
    var on = !!el('addWebRtc').checked;
    var nextMode = on ? 'both' : 'auto';
    if (window.setEngineMode) window.setEngineMode(nextMode);
  });
  var comp = el('composer');
  if (comp) {
    ['dragenter', 'dragover'].forEach(function (n) { comp.addEventListener(n, function (e) { e.preventDefault(); comp.classList.add('dragover'); }); });
    ['dragleave', 'drop'].forEach(function (n) { comp.addEventListener(n, function (e) { e.preventDefault(); comp.classList.remove('dragover'); }); });
    comp.addEventListener('drop', function (e) { var f = e.dataTransfer.files; if (f && f.length) importFiles(f); else { var t = e.dataTransfer.getData('text'); if (t) el('magnetIn').value += (el('magnetIn').value ? ', ' : '') + t; } });
  }
  if (el('magnetIn')) {
    el('magnetIn').addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) addFromBox(); });
    el('magnetIn').addEventListener('input', function () { this.style.height = 'auto'; this.style.height = Math.min(112, Math.max(44, this.scrollHeight)) + 'px'; });
  }
  if (el('qSearchWrap')) bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  ['catFilter', 'sortBy'].forEach(function (id) { if (el(id)) el(id).addEventListener('change', function () { page = 1; renderQueue(); }); });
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
  if (el('btnSelect')) el('btnSelect').addEventListener('click', function () { setSelecting(!selecting); });
  if (el('bPause')) el('bPause').addEventListener('click', async function () { var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); toast('Paused ' + (r.count || 0), 'success'); });
  if (el('bResume')) el('bResume').addEventListener('click', async function () { var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); toast('Resumed ' + (r.count || 0), 'success'); });
  if (el('bZip')) el('bZip').addEventListener('click', function () { saveToDevice(Array.from(selected), 'kyoko_selected.zip'); });
  if (el('bRemove')) el('bRemove').addEventListener('click', async function () {
    var ok = await dialog({ title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><i></i></span><span>Also delete downloaded files</span></label>' });
    if (!ok) return;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: !!document.getElementById('rmFiles').checked });
    setSelecting(false); toast('Removed ' + (r.count || 0), 'success');
  });
  if (el('btnAlt')) el('btnAlt').addEventListener('click', async function () { var cur = !!(st && st.alt_speed_enabled); var r = await run('toggle_alt_speed', null, { enabled: !cur }); if (r.ok) toast(!cur ? 'Alt speed on' : 'Alt speed off', 'success'); });
  if (el('btnSearch')) el('btnSearch').addEventListener('click', openSearch);
  if (el('btnColabSearch')) el('btnColabSearch').addEventListener('click', openSearch);
  if (el('btnMount')) el('btnMount').addEventListener('click', async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Drive mount failed', r.ok ? 'success' : 'error'); });
  if (el('colabAutoSync')) el('colabAutoSync').addEventListener('change', async function () { var on = !!this.checked; await act('save_settings', { settings: { drive_auto_sync: on } }); toast(on ? 'Drive auto-sync enabled' : 'Drive auto-sync disabled', 'success'); });
  if (el('btnSyncNow')) el('btnSyncNow').addEventListener('click', async function () { var r = await act('sync_drive_now'); toast(r.ok ? 'Drive sync complete' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); });
  $$('[data-close]').forEach(function (b) { b.addEventListener('click', closeDrawers); });
  if (el('drawerBg')) el('drawerBg').addEventListener('click', closeDrawers);
  if (el('wrReconnect')) el('wrReconnect').addEventListener('click', poll);

  var sTimer = null, sInput = el('sInput'), sWrap = el('sSearchWrap');
  function syncS() { if (sWrap && sInput) sWrap.classList.toggle('has-value', !!sInput.value); }
  if (sInput) {
    sInput.addEventListener('input', function () { syncS(); clearTimeout(sTimer); sTimer = setTimeout(function () { runSearch(1); }, 340); });
    sInput.addEventListener('keydown', function (e) {
      if (e.key === 'Enter') { clearTimeout(sTimer); runSearch(1); }
      else if (e.key === 'Escape' && sInput.value) { clearTimeout(sTimer); sInput.value = ''; syncS(); runSearch(0); e.stopPropagation(); }
    });
  }
  if (sWrap) sWrap.querySelector('.clear').addEventListener('click', function () { clearTimeout(sTimer); sInput.value = ''; syncS(); runSearch(0); sInput.focus(); });
  ['sSource', 'sSort', 'sSeeders'].forEach(function (id) {
    if (el(id)) el(id).addEventListener('change', function () {
      if (id === 'sSource' && el('sSource').value.indexOf('custom:') === 0) runSearch(1);
      else if (el('sInput').value.trim()) runSearch(1);
    });
  });
  if (el('sPrev')) el('sPrev').addEventListener('click', function () { runSearch(sPage - 1); });
  if (el('sNext')) el('sNext').addEventListener('click', function () { runSearch(sPage + 1); });
  if (el('sUrlBtn')) el('sUrlBtn').addEventListener('click', function () { var p = el('sCustom'); p.classList.toggle('hidden'); el('sUrlBtn').classList.toggle('active', !p.classList.contains('hidden')); if (!p.classList.contains('hidden')) el('sUrl').focus(); });
  if (el('sUrlGo')) el('sUrlGo').addEventListener('click', runCustom);
  if (el('sUrl')) el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') runCustom(); });
  if (el('sSeeders')) el('sSeeders').value = String(S.min_seeders_default || 0);

  syncSourceDropdown(); runSearch(0); poll(); setInterval(poll, 2000);
  if (new URLSearchParams(location.search).get('search') === '1') openSearch();
"""
