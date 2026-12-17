# kyoko/web_ui_js_drawers.py — One-liner Hub composer (drag-and-drop + multi-line paste),
# simplified Search Torrents drawer with fixed Search History (no keystroke logging, individual x clear),
# and 4-tab Inspect Slide-Over Drawer hosting the 8 relocated power actions.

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

  /* ---------- Drawers & Search ---------- */
  function showDrawer(which, title, html) {
    var d = el(which), bg = el('drawerBg'); if (!d) return;
    d.classList.add('open'); d.setAttribute('data-open', 'true');
    if (bg) { bg.classList.add('open'); bg.setAttribute('data-open', 'true'); }
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers() {
    $$('.drawer').forEach(function (d) { d.classList.remove('open'); d.setAttribute('data-open', 'false'); });
    var bg = el('drawerBg'); if (bg) { bg.classList.remove('open'); bg.setAttribute('data-open', 'false'); }
  }
  window.__escStack.push(function () {
    var bg = el('drawerBg');
    if (bg && (bg.classList.contains('open') || bg.getAttribute('data-open') === 'true')) { closeDrawers(); return true; }
    if (selecting) { setSelecting(false); return true; }
    return false;
  });

  var sPage = 1, sSeq = 0, searchItems = [], added = {};
  function openSearch() { showDrawer('searchDrawer'); renderSHist(); setTimeout(function () { if (el('sInput') && window.safeFocus) safeFocus(el('sInput')); }, 100); }
  function setSearchBusy(on) { var bar = el('sProgress'); if (bar) bar.classList.toggle('active', !!on); }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = String(it.magnet || '').slice(0, 90), done = !!added[key];
    var meta = [it.size ? fmtBytes(it.size) : '--', (it.seeders || 0) + ' seeds', (it.leechers || 0) + ' peers', it.source || 'Web'].map(esc).join(' \u00b7 ');
    return '<div class="sr-item"><div class="sr-row"><div class="grow" style="min-width:0"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-meta">' + meta + '</div></div><div class="sr-acts">' +
      (it.magnet ? '<button class="icon-btn sm" type="button" data-sr-copy="' + esc(it.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('torrent', 14) + '</button>' : '') +
      '<button class="btn sm ' + (done ? '' : 'btn-primary') + '" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button></div></div></div>';
  }
  function syncSourceDropdown() {
    var sel = el('sSource'); if (!sel) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || (S && S.custom_search_urls) || [];
    var opts = [['all', 'All sources'], ['apibay', 'APIBay'], ['archive', 'Internet Archive'], ['yts', 'YTS Movies'], ['torrentscsv', 'Torrents-CSV'], ['nyaa', 'Nyaa'], ['solidtorrents', 'SolidTorrents'], ['knaben', 'Knaben']];
    list.forEach(function (c) { opts.push(['custom:' + c.url, 'Custom: ' + c.name]); });
    setOptions(sel, opts, (S && S.search_source_default) || 'all');
  }
  async function runSearch(p, opts) {
    var q = el('sInput') ? el('sInput').value.trim() : '', box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    var src = el('sSource') ? el('sSource').value : 'all', sort = el('sSort') ? el('sSort').value : 'seeders', seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) {
      setSearchBusy(false); searchItems = [];
      box.innerHTML = '<div class="empty">' + I('search', 28) + '<h3>Search public indexes</h3><p>Type a query and press Enter.</p></div>';
      status.textContent = ''; pager.classList.add('hidden'); return;
    }
    if (opts && opts.recordHistory && q) commitSHist(q);
    if (src.indexOf('custom:') === 0) { el('sUrl').value = src.slice(7); return runCustom(); }
    sPage = Math.max(1, p || 1);
    setSearchBusy(true); status.textContent = ''; box.innerHTML = skelHtml(); pager.classList.add('hidden');
    var r = await act('search', { query: q, source: src, sort_by: sort, page: sPage, page_size: 12, min_seeders: Number((el('sSeeders') && el('sSeeders').value) || 0) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    searchItems = r.results || [];
    var totalPages = Math.max(1, Number(r.total_pages || 1));
    status.textContent = (r.total || searchItems.length) + ' result(s)';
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

  /* ---------- Tabbed Inspect Slide-Over Drawer (Hosts the 8 Relocated Power Actions) ---------- */
  var inspId = null, inspFiles = [], inspInitSel = {}, inspTr = [], inspTab = 'overview', inspData = null, inspScan = null;
  async function openInspector(id) {
    inspId = id; inspTab = 'overview'; inspScan = null; inspInitSel = {};
    showDrawer('insp', 'Transfer details', skelHtml());
    var r = await act('get_details', { job_id: id });
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    inspData = r; inspFiles = r.files || []; inspTr = r.trackers || [];
    inspFiles.forEach(function (f) { inspInitSel[String(f.index)] = !!f.selected; });
    el('insp').querySelector('.drawer-title span').textContent = r.name || 'Transfer details';
    renderInspBody();
  }
  window.openInspect = openInspector;

  function renderInspBody() {
    var r = inspData || {}, j = jobById(inspId) || {};
    var h = jobHash(j) || r.info_hash || '', mag = jobMagnet(j) || r.magnet || '', dir = r.job_dir || j.job_dir || '';
    var tabDefs = [['overview', 'Overview'], ['files', 'Files (' + inspFiles.length + ')'], ['trackers', 'Peers & Trackers'], ['actions', 'Actions & Safety']];
    var tabs = '<div class="insp-tabs">' + tabDefs.map(function (t) {
      return '<button type="button" class="insp-tab' + (inspTab === t[0] ? ' active' : '') + '" data-itab="' + t[0] + '">' + t[1] + '</button>';
    }).join('') + '</div>';
    var content = '';
    if (inspTab === 'overview') {
      var stLabel = (STATUS[r.status] && STATUS[r.status][0]) || r.status || 'Queued';
      content = '<div class="insp-pane">' +
        '<div class="insp-row"><span>Status</span><span class="badge">' + esc(stLabel) + '</span></div>' +
        '<div class="insp-row"><span>Size &amp; progress</span><span class="mono">' + fmtBytes(j.done_bytes) + ' / ' + fmtBytes(j.total_bytes) + ' (' + Number(j.pct || 0).toFixed(1) + '%)</span></div>' +
        '<div class="insp-row"><span>Speed</span><span class="mono">\u2193 ' + fmtRate(j.dl_speed) + ' \u00b7 \u2191 ' + fmtRate(j.ul_speed) + '</span></div>' +
        '<div class="insp-row"><span>Seeders / peers</span><span class="mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + ' \u00b7 ETA ' + fmtEta(j.eta) + '</span></div>' +
        '<div class="insp-row"><span>Folder</span><span class="insp-val-wrap"><span class="mono insp-val-trunc" title="' + esc(dir) + '">' + esc(dir || '--') + '</span>' +
          (dir ? '<button class="icon-btn sm" type="button" data-copy="' + esc(dir) + '" title="Copy folder path" aria-label="Copy folder path">' + I('copy', 14) + '</button>' : '') + '</span></div>' +
        (h ? '<div class="insp-row"><span>Infohash</span><span class="insp-val-wrap"><span class="mono insp-val-trunc" title="' + esc(h) + '">' + esc(h) + '</span><button class="icon-btn sm" type="button" data-copy="' + esc(h) + '" title="Copy Infohash" aria-label="Copy Infohash">' + I('hash', 14) + '</button></span></div>' : '') +
        '</div><div class="insp-btn-grid">' +
        '<button class="btn" data-i="save" type="button">' + I('download', 15) + '<span>Save to device</span></button>' +
        ((K.inColab || /KyokoAndroid/i.test(navigator.userAgent || '') || (window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches)) ? '' : '<button class="btn" data-i="folder" type="button">' + I('folder', 15) + '<span>Open folder</span></button>') +
        (mag || h ? '<button class="btn" data-i="qr" type="button">' + I('qr-code', 15) + '<span>Share QR</span></button>' : '') +
        (mag ? '<button class="btn" type="button" data-copy="' + esc(mag) + '">' + I('torrent', 15) + '<span>Copy magnet</span></button>' : '') + '</div>';
    } else if (inspTab === 'files') {
      content = '<div class="insp-pane"><div class="search-field block" id="iFSearch"><span class="search-ico">' + I('search', 15) + '</span><input type="text" placeholder="Filter files" aria-label="Filter files"><button type="button" class="search-clear-btn clear" aria-label="Clear">' + I('x', 15) + '</button></div>' +
        '<div id="iFiles" style="max-height:340px;overflow-y:auto"></div>' +
        '<div class="insp-files-bar" id="iFilesBar" hidden><button class="btn primary" data-i="apply" id="iBtnApply" type="button" hidden>Apply</button><button class="btn" data-i="all" id="iBtnAll" type="button" hidden>Select all</button><button class="btn" data-i="none" id="iBtnNone" type="button" hidden>None</button><button class="btn" data-i="zipsel" id="iBtnZip" type="button" hidden>' + I('file-archive', 15) + '<span>Zip selected</span></button></div></div>';
    } else if (inspTab === 'trackers') {
      content = '<div class="insp-pane"><div class="insp-row"><span>Swarm</span><span class="mono">' + (j.seeders || 0) + ' seeders \u00b7 ' + (j.peers || 0) + ' peers \u00b7 ' + inspTr.length + ' trackers</span></div>' +
        '<div id="iTr" style="max-height:240px;overflow-y:auto"></div>' +
        '<div class="field" style="padding-top:10px;border-top:1px solid var(--border-hairline)"><textarea id="iAddTr" class="input mono" rows="2" placeholder="Tracker URLs, one per line"></textarea><button class="btn" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 15) + '<span>Add trackers</span></button></div></div>';
    } else {
      var scanHtml = '';
      if (inspScan) {
        var safe = !!inspScan.safe;
        var finds = (inspScan.findings || []).map(function (x) { return '<div class="insp-row"><span class="mono">' + esc(x.file) + '</span><span>' + esc(x.reason) + '</span></div>'; }).join('');
        scanHtml = '<div class="insp-row"><span>Verdict</span><span class="badge ' + (safe ? 'success' : 'bad') + '">' + (safe ? 'Clean' : 'Risk: ' + esc(inspScan.risk || 'warning')) + '</span></div>' +
          '<div class="insp-row"><span>Files scanned</span><span class="mono">' + (inspScan.files_scanned || 0) + '</span></div>' +
          '<div class="field"><label>SHA-512</label><div class="hash">' + esc(inspScan.sha512 || '--') + '</div>' +
          (inspScan.sha512 ? '<button class="btn" type="button" data-copy="' + esc(inspScan.sha512) + '">' + I('copy', 15) + '<span>Copy SHA-512</span></button>' : '') + '</div>' +
          (finds || '<div class="text-muted" style="font-size:12.5px">No suspicious files detected.</div>');
      }
      content = '<div class="insp-pane stack" style="gap:12px">' +
        '<div class="insp-act-card"><div class="row-title">Queue order</div><div class="row-desc">Adjust priority in the active download queue.</div><div class="insp-act-grid"><button class="btn" data-i="move_up" type="button">' + I('arrow-up', 15) + '<span>Move up</span></button><button class="btn" data-i="move_down" type="button">' + I('arrow-down', 15) + '<span>Move down</span></button></div></div>' +
        '<div class="insp-act-card"><div class="row-title">Engine override</div><div class="row-desc">Bypass queue limits or re-verify downloaded pieces.</div><div class="insp-act-grid"><button class="btn" data-i="force_start" type="button">' + I('zap', 15) + '<span>Force start</span></button><button class="btn" data-i="recheck" type="button">' + I('refresh-cw', 15) + '<span>Recheck</span></button></div></div>' +
        '<div class="insp-act-card"><div class="row-title">Safety scan (SHA-512)</div><div class="row-desc">Compute SHA-512 digest and check for suspicious executables.</div><div class="insp-act-grid single"><button class="btn primary" data-i="scan" type="button">' + I('scan-search', 15) + '<span>Run scan</span></button></div></div>' +
        '<div id="iScanOut" class="stack" style="gap:8px">' + scanHtml + '</div></div>';
    }
    el('insp').querySelector('.drawer-body').innerHTML = tabs + content;
    if (inspTab === 'files') { bindSearch(el('iFSearch'), renderFiles, 120); renderFiles(); }
    if (inspTab === 'trackers') renderTr();
  }
  function syncFilesBar() {
    var bar = el('iFilesBar'); if (!bar) return;
    var boxes = $$('.fsel', el('insp')), total = boxes.length, checked = 0, dirty = false;
    boxes.forEach(function (b) {
      if (b.checked) checked++;
      if (!!b.checked !== !!inspInitSel[String(b.value)]) dirty = true;
    });
    var bApply = el('iBtnApply'), bAll = el('iBtnAll'), bNone = el('iBtnNone'), bZip = el('iBtnZip');
    if (bApply) bApply.hidden = !(dirty && checked > 0);
    if (bAll) bAll.hidden = !(total > 0 && checked < total);
    if (bNone) bNone.hidden = !(checked > 0);
    if (bZip) bZip.hidden = !(checked > 0);
    bar.hidden = !((bApply && !bApply.hidden) || (bAll && !bAll.hidden) || (bNone && !bNone.hidden) || (bZip && !bZip.hidden));
  }
  function renderFiles() {
    var s = el('iFSearch'), m = makeMatcher(s ? s.querySelector('input').value : ''), box = el('iFiles'); if (!box) return;
    var list = inspFiles.filter(function (f) { return m(f.rel || f.full || ''); });
    box.innerHTML = list.length ? list.map(function (f) {
      return '<label class="insp-file"><input type="checkbox" class="fsel" value="' + f.index + '" data-path="' + esc(f.full || '') + '"' + (f.selected ? ' checked' : '') + '><span class="nm">' + esc(f.rel || f.full) + '</span><span class="sz">' + fmtBytes(f.size) + '</span></label>';
    }).join('') : '<div class="empty" style="padding:20px">' + (inspFiles.length ? 'No files match.' : 'Waiting for metadata\u2026') + '</div>';
    syncFilesBar();
  }
  function renderTr() {
    var b = el('iTr'); if (!b) return;
    b.innerHTML = inspTr.length ? inspTr.map(function (t) { return '<div class="insp-file"><span class="nm mono" style="font-size:12px">' + esc(typeof t === 'string' ? t : (t.url || '')) + '</span></div>'; }).join('') : '<div class="empty" style="padding:20px">No trackers reported.</div>';
  }
  async function inspAction(a) {
    var id = inspId, boxes = $$('.fsel', el('insp')), j = jobById(id) || {};
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'folder') return openFolder(id);
    if (a === 'qr') return openQrModal(j.name || 'Transfer', jobMagnet(j), jobHash(j));
    if (a === 'move_up') { var ru = await run('move_job', id, { direction: 'up' }); if (ru.ok) toast('Moved up', 'success'); return; }
    if (a === 'move_down') { var rd = await run('move_job', id, { direction: 'down' }); if (rd.ok) toast('Moved down', 'success'); return; }
    if (a === 'force_start') { var rf = await run('force_start', id); if (rf.ok) toast('Force start requested', 'success'); return; }
    if (a === 'recheck') { var rc = await run('recheck', id); if (rc.ok) toast('Recheck started', 'success'); return; }
    if (a === 'scan') {
      toast('Scanning\u2026'); var sr = await act('scan_item', { job_id: id });
      if (!sr.ok) { toast(sr.error || 'Scan failed', 'error'); return; }
      inspScan = sr; inspTab = 'actions'; renderInspBody(); return;
    }
    if (a === 'all' || a === 'none') {
      boxes.forEach(function (b) { b.checked = a === 'all'; var f = inspFiles.find(function (x) { return String(x.index) === String(b.value); }); if (f) f.selected = b.checked; });
      syncFilesBar(); return;
    }
    if (a === 'apply') {
      var idx = boxes.filter(function (b) { return b.checked; }).map(function (b) { return Number(b.value); });
      if (!idx.length) { toast('Select at least one file', 'error'); return; }
      var r = await run('select_files', id, { indices: idx });
      if (r.ok) { boxes.forEach(function (b) { inspInitSel[String(b.value)] = !!b.checked; }); syncFilesBar(); }
      toast(r.ok ? 'Selection updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); return;
    }
    if (a === 'zipsel') {
      var paths = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-path'); }).filter(Boolean);
      if (!paths.length) { toast('Select at least one file', 'error'); return; }
      var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' });
      if (z.ok && z.url) { download(z.url, z.path); toast('Saving archive', 'success'); } else toast(z.error || 'Failed', 'error'); return;
    }
    if (a === 'addtr') { var t = (el('iAddTr').value || '').trim(); if (!t) return; var r2 = await run('add_trackers', id, { trackers: t }); if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; } }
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
  if (el('qSort')) el('qSort').addEventListener('change', function () { QSORT = this.value || 'queue'; page = 1; renderQueue(); });
  document.addEventListener('click', function (e) { if (e.target.closest('[data-empty-search]')) openSearch(); });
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
  ['sSource', 'sSort', 'sSeeders'].forEach(function (id) { if (el(id)) el(id).addEventListener('change', function () { if (id === 'sSource' && el('sSource').value.indexOf('custom:') === 0) runSearch(1, { recordHistory: false }); else if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false }); }); });
  if (el('sPrev')) el('sPrev').addEventListener('click', function () { runSearch(sPage - 1, { recordHistory: false }); });
  if (el('sNext')) el('sNext').addEventListener('click', function () { runSearch(sPage + 1, { recordHistory: false }); });
  if (el('sUrlBtn')) el('sUrlBtn').addEventListener('click', function () { var p = el('sCustom'); p.classList.toggle('hidden'); el('sUrlBtn').classList.toggle('active', !p.classList.contains('hidden')); if (!p.classList.contains('hidden')) safeFocus(el('sUrl')); });
  if (el('sUrl')) el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); runCustom(); } });
  if (el('sCustomFetch')) el('sCustomFetch').addEventListener('click', runCustom);
  if (el('sSeeders')) el('sSeeders').value = String(S.min_seeders_default || 0);

  syncSourceDropdown(); syncComposerBtn(); runSearch(0, { recordHistory: false }); poll(); setInterval(poll, 2000);
  if (location.search.indexOf('search=1') >= 0) setTimeout(openSearch, 250);
  window.openInspector = openInspector;
  var _uq = new URLSearchParams(location.search).get('q');
  if (_uq) { openSearch(); if (el('sInput')) { el('sInput').value = _uq; runSearch(_uq); } }
  else if (new URLSearchParams(location.search).get('search') === '1') openSearch();
"""
