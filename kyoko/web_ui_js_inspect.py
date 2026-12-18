# kyoko/web_ui_js_inspect.py — 4-tab Inspect Slide-Over Drawer hosting the 8 relocated power actions.

DASH_JS_INSPECT = r"""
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
"""
