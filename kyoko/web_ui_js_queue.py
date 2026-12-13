# kyoko/web_ui_js_queue.py — Hub queue state, quiet flat rows, simplified 7-item kebab menu,
# 4-tab Inspect slide-over drawer (hosting relocated power actions), and sidebar live sync.

DASH_JS_QUEUE = r"""
  var K = window.KYOKO, S = K.settings || {}, WR_KEY = 'kyoko_webrtc_queue_v1';
  var st = null, tab = 'all', page = 1, PS = 20, selected = new Set(), selecting = false, lastSelId = null, prevStatus = {}, fails = 0, firstPoll = true;
  var connState = 'connecting', ACTIVE = ['downloading', 'resolving', 'syncing_drive', 'packaging'];
  var STATUS = {
    downloading: ['Downloading', 'brand'], resolving: ['Fetching metadata', 'brand'], queued: ['Queued', 'warn'],
    paused: ['Paused', 'warn'], complete: ['Completed', 'ok'], error: ['Error', 'danger'],
    syncing_drive: ['Syncing to Drive', 'brand'], packaging: ['Packaging', 'brand'], webrtc: ['WebRTC', 'brand']
  };
  var KEBAB_SVG = '<svg viewBox="0 0 24 24" width="16" height="16" fill="currentColor" aria-hidden="true"><circle cx="5" cy="12" r="1.4"/><circle cx="12" cy="12" r="1.4"/><circle cx="19" cy="12" r="1.4"/></svg>';
  var el = function (id) { return document.getElementById(id); };

  function getEnginePref() { return String((S && S.torrent_engine_mode) || 'auto').toLowerCase(); }
  function loadWr() { try { return JSON.parse(localStorage.getItem(WR_KEY) || '[]'); } catch (e) { return []; } }
  function saveWr(arr) { try { localStorage.setItem(WR_KEY, JSON.stringify(arr)); } catch (e) {} }
  function groupOf(j) {
    if (ACTIVE.indexOf(j.status) > -1 || j.status === 'queued' || j.status === 'webrtc') return 'active';
    return j.status === 'paused' ? 'paused' : (j.status === 'complete' ? 'done' : (j.status === 'error' ? 'error' : 'active'));
  }
  function dotState(j) { return (STATUS[j.status] || ['', 'warn'])[1] || 'warn'; }
  function setOptions(sel, items, keep) {
    if (!sel) return;
    var cur = sel.value, html = items.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>'; }).join('');
    if (sel.__sig === html) return;
    sel.__sig = html; sel.innerHTML = html;
    sel.value = items.some(function (o) { return o[0] === cur; }) ? cur : (keep || items[0][0]);
  }
  function download(url, path) {
    if (!K.standalone && K.inColab && path && window.colabDownload) { window.colabDownload(path); return; }
    var a = document.createElement('a');
    a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(K.token);
    a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }
  function jobHash(j) { return j.info_hash || extractInfoHash(j.magnet || j.source || ''); }
  function jobMagnet(j) { return j.magnet || (j.source && /^magnet:/i.test(j.source) ? j.source : buildMagnet(jobHash(j), j.name)); }
  function announceActiveWr(list) {
    if (!window.KyokoWebRTC) return;
    (list || []).forEach(function (w) {
      if (w.status === 'webrtc') window.KyokoWebRTC.announce(w, function (u) {
        var cur = loadWr();
        cur.forEach(function (x) { if (x.id === u.id) { x.seeders = u.seeders; x.peers = u.peers; x.note = u.note; } });
        saveWr(cur);
      });
    });
  }

  /* ---------- Sidebar Live Sync ---------- */
  function syncSidebar(jobs, actCnt) {
    var cntEl = el('sbActiveCount');
    if (cntEl) { cntEl.textContent = String(actCnt || 0); cntEl.hidden = !actCnt; }
    var dot = el('sbConnDot'), txt = el('sbStatusText'), pref = getEnginePref();
    if (dot) dot.setAttribute('data-state', connState === 'offline' ? 'warn' : 'ok');
    if (txt) txt.textContent = connState === 'offline' ? 'Offline · WebRTC' : (pref === 'webtorrent' ? 'WebRTC Hub' : 'Local Hub');
    var ul = el('sbRecentsList'); if (!ul) return;
    var recent = (jobs || []).slice(0, 10), wrap = el('sbRecentsWrap');
    if (wrap) wrap.hidden = !recent.length;
    ul.innerHTML = recent.map(function (j) {
      var stLabel = (STATUS[j.status] || [j.status || 'Queued'])[0];
      return '<li class="sb-recent-item"><button type="button" class="sb-recent-btn" data-sb-insp="' + esc(j.id) + '" title="' + esc(j.name || 'Transfer') + '">' +
        '<span class="status-dot" data-state="' + dotState(j) + '" aria-label="' + esc(stLabel) + '"></span>' +
        '<span class="sb-recent-name">' + esc(j.name || 'Transfer') + '</span></button></li>';
    }).join('');
  }

  /* ---------- Polling & Telemetry ---------- */
  async function poll() {
    if (!el('webrtcBanner')) return;
    var r = await api('poll', {});
    if (!r || !Array.isArray(r.jobs)) { if (++fails >= 1) enterWebRtcFallback(); return; }
    fails = 0; connState = 'live';
    if (r.settings) { K.settings = S = r.settings; }
    el('webrtcBanner').classList.toggle('hidden', getEnginePref() !== 'webtorrent');
    apply(r);
  }
  function enterWebRtcFallback() {
    connState = 'offline';
    el('webrtcBanner').classList.remove('hidden');
    var wr = loadWr(); announceActiveWr(wr);
    var actCnt = wr.filter(function (j) { return j.status !== 'paused' && j.status !== 'complete'; }).length;
    var peers = wr.reduce(function (a, j) { return a + Number(j.peers || 0); }, 0);
    if (el('kDl')) el('kDl').textContent = '0 B/s';
    if (el('kUl')) el('kUl').textContent = '0 B/s';
    if (el('kAct')) el('kAct').textContent = actCnt + ' active · ' + peers + ' peers';
    drawSpark([0, 0]);
    st = { jobs: wr, categories: ['Default', 'WebRTC'] };
    updateTabCounts(wr); syncSidebar(wr, actCnt); renderQueue();
  }
  function updateTabCounts(jobs) {
    var c = { all: jobs.length, active: 0, paused: 0, done: 0, error: 0 };
    jobs.forEach(function (j) { c[groupOf(j)]++; });
    Object.keys(c).forEach(function (k) { var n = el('n-' + k); if (n) n.textContent = c[k]; });
    var qm = el('btnQueueMenu');
    if (qm) qm.classList.toggle('hidden', connState !== 'live' || (c.active + c.paused + c.done) === 0);
  }
  function apply(r) {
    var wr = loadWr(), pref = getEnginePref(), merged = pref === 'webtorrent' ? [] : r.jobs.slice();
    if (pref !== 'normal' && wr.length) {
      announceActiveWr(wr);
      wr.forEach(function (w) { merged.push(Object.assign({ is_webrtc: true }, w)); });
    }
    st = Object.assign({}, r, { jobs: merged });
    r.jobs.forEach(function (j) {
      var p = prevStatus[j.id];
      if (!firstPoll && p && p !== 'complete' && j.status === 'complete') notifyEvent('Download complete', j.name, 'success');
      else if (!firstPoll && p && p !== 'error' && j.status === 'error') notifyEvent('Transfer failed', j.name, 'error');
      prevStatus[j.id] = j.status;
    });
    firstPoll = false;
    var actCnt = merged.filter(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; }).length;
    var peers = merged.reduce(function (a, j) { return a + Number(j.peers || 0); }, 0);
    if (el('kDl')) el('kDl').textContent = fmtRate(r.agg_dl);
    if (el('kUl')) el('kUl').textContent = fmtRate(r.agg_ul);
    if (el('kAct')) el('kAct').textContent = actCnt + ' active · ' + peers + ' peers';
    drawSpark(r.sparkline || []);
    updateTabCounts(merged); syncSidebar(merged, actCnt);
    if (el('colabStatus')) el('colabStatus').textContent = r.drive_mounted ? 'Google Drive mounted · ready to sync' : 'Cloud runtime active · mount Drive to persist files';
    renderSources(); renderQueue();
  }
  function drawSpark(pts) {
    var line = el('sparkLine'); if (!line) return;
    var w = 48, h = 14, a = pts.length ? pts : [0, 0], peak = Math.max.apply(null, a.concat([0]));
    if (peak <= 0) { line.setAttribute('d', 'M0 13H48'); line.setAttribute('stroke', 'var(--border-subtle)'); return; }
    var d = '';
    a.forEach(function (v, i) { d += (i ? 'L' : 'M') + ((i / Math.max(1, a.length - 1)) * w).toFixed(1) + ' ' + (h - 1.5 - (v / peak) * (h - 3)).toFixed(1); });
    line.setAttribute('d', d); line.setAttribute('stroke', 'var(--accent-brand, var(--accent))');
  }

  /* ---------- Flat Quiet Queue Rows ---------- */
  function filtered() {
    var jobs = (st && st.jobs) ? st.jobs.slice() : [], m = makeMatcher(el('qSearch') ? el('qSearch').value : '');
    return jobs.filter(function (j) { return (tab === 'all' || groupOf(j) === tab) && m((j.name || '') + ' ' + (j.category || '') + ' ' + jobHash(j)); });
  }
  function renderQueue() {
    var box = el('queue'), pager = el('qPager'), all = (st && st.jobs) || [];
    var valid = new Set(all.map(function (j) { return j.id; }));
    selected.forEach(function (id) { if (!valid.has(id)) selected.delete(id); });
    var hasLive = all.some(function (j) { return !j.is_webrtc; });
    if (!hasLive && selecting) { selecting = false; selected.clear(); }
    box.classList.toggle('selecting', selecting && connState === 'live');
    if (el('btnSelect')) { el('btnSelect').classList.toggle('hidden', !hasLive || connState !== 'live'); el('btnSelect').classList.toggle('active', selecting); }
    if (el('bulk')) el('bulk').classList.toggle('hidden', !selecting || connState !== 'live');
    if (el('bulkN')) el('bulkN').textContent = selected.size + ' selected';
    if (!all.length) {
      if (pager) pager.classList.add('hidden');
      box.innerHTML = '<div class="hub-empty"><div class="hub-empty-title">No transfers yet</div><div class="hub-empty-sub">Paste a magnet link above or press <kbd>&#8984;K</kbd> to search.</div></div>';
      return;
    }
    var list = filtered();
    if (!list.length) { if (pager) pager.classList.add('hidden'); box.innerHTML = '<div class="hub-empty"><div class="hub-empty-title">No matching transfers</div></div>'; return; }
    var pages = Math.max(1, Math.ceil(list.length / PS)); if (page > pages) page = pages;
    box.innerHTML = list.slice((page - 1) * PS, page * PS).map(function (j) {
      var pct = Math.max(0, Math.min(100, Number(j.pct || 0))), stMeta = STATUS[j.status] || [j.status || 'Queued', 'warn'];
      var paused = j.status === 'paused' || j.status === 'error', isDone = j.status === 'complete';
      var metaParts = [j.indeterminate ? '--' : pct.toFixed(1) + '%', fmtBytes(j.done_bytes) + (j.total_bytes ? ' / ' + fmtBytes(j.total_bytes) : '')];
      if (!isDone) {
        metaParts.push('&#8595; ' + fmtRate(j.dl_speed));
        if (j.eta != null && j.status === 'downloading') metaParts.push('ETA ' + fmtEta(j.eta));
        metaParts.push((j.peers || 0) + ' peers');
      } else metaParts.push('Completed');
      if (j.is_webrtc) metaParts.push('WebRTC');
      var tAct = isDone ? 'save' : (paused ? 'resume' : 'pause');
      var tIco = isDone ? 'hard-drive-download' : (paused ? 'play' : 'pause');
      var tLab = isDone ? 'Save to device' : (paused ? 'Resume' : 'Pause');
      var prog = isDone ? '' : '<div class="q-row-prog" aria-hidden="true"><span style="width:' + pct.toFixed(1) + '%"></span></div>';
      return '<div class="q-row' + (selected.has(j.id) ? ' selected' : '') + '" data-id="' + esc(j.id) + '">' +
        '<div class="q-row-top">' +
          (j.is_webrtc ? '' : '<input type="checkbox" class="q-row-chk" data-sel="' + esc(j.id) + '"' + (selected.has(j.id) ? ' checked' : '') + ' aria-label="Select transfer">') +
          '<span class="status-dot" data-state="' + stMeta[1] + '" title="' + esc(stMeta[0]) + '" aria-label="' + esc(stMeta[0]) + '"></span>' +
          '<span class="q-row-title" title="' + esc(j.name) + '">' + esc(j.name) + '</span>' +
          '<div class="q-row-actions">' +
            '<button class="icon-btn sm" type="button" data-job="' + tAct + '" data-id="' + esc(j.id) + '" aria-label="' + tLab + '" title="' + tLab + '">' + I(tIco, 15) + '</button>' +
            '<button class="icon-btn sm" type="button" data-insp="' + esc(j.id) + '" aria-label="Inspect &amp; files" title="Inspect &amp; files">' + I('sliders-horizontal', 15) + '</button>' +
            '<button class="icon-btn sm" type="button" data-kebab="' + esc(j.id) + '" aria-label="More actions" aria-haspopup="menu" title="More actions">' + KEBAB_SVG + '</button>' +
          '</div></div>' +
        '<div class="q-row-meta mono">' + metaParts.join(' <span class="meta-dot">&#183;</span> ') + '</div>' + prog + '</div>';
    }).join('');
    if (pager) {
      pager.classList.toggle('hidden', list.length <= PS);
      if (list.length > PS) { el('qInfo').textContent = 'Page ' + page + ' of ' + pages; el('qPrev').disabled = page <= 1; el('qNext').disabled = page >= pages; }
    }
  }
  function setSelecting(on) { selecting = !!on; if (!selecting) { selected.clear(); lastSelId = null; } renderQueue(); }
  function toggleJobSel(id, shift) {
    var list = filtered().filter(function (j) { return !j.is_webrtc; });
    if (shift && lastSelId) {
      var ids = list.map(function (j) { return j.id; }), a = ids.indexOf(lastSelId), b = ids.indexOf(id);
      if (a > -1 && b > -1) { for (var i = Math.min(a, b); i <= Math.max(a, b); i++) selected.add(ids[i]); lastSelId = id; renderQueue(); return; }
    }
    if (selected.has(id)) selected.delete(id); else selected.add(id);
    lastSelId = id; renderQueue();
  }

  /* ---------- Transfer Actions & Simplified 7-Item Kebab Menu ---------- */
  function jobById(id) { return ((st && st.jobs) || []).filter(function (j) { return j.id === id; })[0]; }
  async function run(action, id, extra) {
    var j = jobById(id);
    if (j && j.is_webrtc) {
      var wr = loadWr();
      if (action === 'pause' || action === 'resume') {
        wr.forEach(function (x) { if (x.id === id) x.status = action === 'pause' ? 'paused' : 'webrtc'; });
        saveWr(wr); if (action === 'pause' && window.KyokoWebRTC) window.KyokoWebRTC.stop(jobHash(j));
      } else if (action === 'remove') {
        saveWr(wr.filter(function (x) { return x.id !== id; }));
        if (window.KyokoWebRTC) window.KyokoWebRTC.stop(jobHash(j));
      }
      if (connState === 'offline') enterWebRtcFallback(); else poll();
      return { ok: true };
    }
    var r = await act(action, Object.assign({ job_id: id }, extra || {}));
    if (r.state) apply(r.state);
    if (!r.ok && r.error) toast(r.error, 'error');
    return r;
  }
  async function saveToDevice(ids, name) {
    toast('Preparing download…');
    var r = await act('zip_items', { job_ids: ids, archive_name: name || 'kyoko_download.zip' });
    if (r.ok && r.url) { download(r.url, r.path); toast('Saving ' + (r.filename || 'file'), 'success'); }
    else if (r.open_inspector) { toast(r.error, 'error'); openInspector(ids[0]); }
    else toast(r.error || 'No finished files found yet', 'error');
  }
  async function openFolder(id) {
    var r = await act('open_in_folder', { job_id: id });
    toast(r.ok ? (r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder) : (r.error || 'Could not open folder'), r.ok ? 'success' : 'error');
  }
  async function removeJob(id) {
    var j = jobById(id);
    if (j && j.is_webrtc) {
      if (await dialog({ title: 'Remove "' + (j.name || 'transfer') + '"?', danger: true, confirm: 'Remove' })) { await run('remove', id); toast('Removed', 'success'); }
      return;
    }
    var done = j && j.status === 'complete';
    var ok = await dialog({
      title: 'Remove "' + (j ? j.name : 'transfer') + '"?', danger: true, confirm: 'Remove',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"' + (done ? '' : ' checked') + '><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Also delete downloaded files from disk</span></label>'
    });
    if (!ok) return;
    var r = await run('remove', id, { delete_files: !!(document.getElementById('rmFiles') || {}).checked });
    if (r.ok) toast('Transfer removed', 'success');
  }
  function openKMenu(btn, items) {
    KMenu.open(btn, items);
    var pop = document.querySelector('.menu-pop');
    if (pop) pop.setAttribute('data-open', pop.classList.contains('active') ? 'true' : 'false');
  }
  function kebab(btn, id) {
    var j = jobById(id); if (!j) return;
    var mag = jobMagnet(j);
    if (j.is_webrtc) {
      openKMenu(btn, [
        { label: 'Inspect & files', icon: 'sliders-horizontal', onClick: function () { openInspector(id); } },
        { label: 'Send to local engine', icon: 'zap', hidden: connState !== 'live', onClick: async function () {
          var r = await api('add', { text: mag || j.source || '', category: 'Default' });
          if (r.ok) { await run('remove', id); toast('Moved to local engine', 'success'); poll(); }
        } },
        { label: 'Copy magnet', icon: 'magnet', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { sep: true },
        { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
      ]);
      return;
    }
    var canSave = S.show_save_to_device_btn !== 'never' && (j.status === 'complete' || (j.files && j.files.length));
    openKMenu(btn, [
      { label: 'Inspect & files', icon: 'sliders-horizontal', onClick: function () { openInspector(id); } },
      { label: 'Open folder', icon: 'folder-open', hidden: !!K.inColab, onClick: function () { openFolder(id); } },
      { label: 'Save to device', icon: 'hard-drive-download', hidden: !canSave, onClick: function () { saveToDevice([id], 'kyoko_' + id + '.zip'); } },
      { sep: true },
      { label: 'Copy magnet', icon: 'magnet', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename transfer', label: 'Name', value: j.name }); if (n) { var r = await run('rename', id, { name: n }); if (r.ok) toast('Renamed', 'success'); } } },
      { label: 'Recheck integrity', icon: 'refresh-cw', onClick: async function () { var r = await run('recheck', id); if (r.ok) toast('Recheck started', 'success'); } },
      { sep: true },
      { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
    ]);
  }

  /* ---------- Inspect Slide-Over Drawer (Overview / Files / Peers & Trackers / Actions & Safety) ---------- */
  var inspId = null, inspFiles = [], inspTr = [], inspTab = 'overview', inspData = null, inspScan = null;
  async function openInspector(id) {
    inspId = id; inspTab = 'overview'; inspScan = null;
    var j = jobById(id) || {};
    showDrawer('insp', j.name || 'Transfer details', skelHtml());
    if (j.is_webrtc) { inspData = j; inspFiles = []; inspTr = []; renderInspBody(); return; }
    var r = await act('get_details', { job_id: id });
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="hub-empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    inspData = r; inspFiles = r.files || []; inspTr = r.trackers || [];
    el('insp').querySelector('.drawer-title span').textContent = r.name || j.name || 'Transfer details';
    renderInspBody();
  }
  function renderInspBody() {
    var r = inspData || {}, j = jobById(inspId) || {}, h = jobHash(j) || r.info_hash || '', mag = jobMagnet(j) || r.magnet || '';
    var pct = Math.max(0, Math.min(100, Number(j.pct || 0)));
    var tabs = '<div class="insp-tabs" role="tablist">' +
      [['overview', 'Overview'], ['files', 'Files (' + inspFiles.length + ')'], ['peers', 'Peers & Trackers'], ['safety', 'Actions & Safety']].map(function (t) {
        return '<button type="button" class="insp-tab' + (inspTab === t[0] ? ' active' : '') + '" data-itab="' + t[0] + '" role="tab" aria-selected="' + (inspTab === t[0] ? 'true' : 'false') + '">' + t[1] + '</button>';
      }).join('') + '</div>';
    var content = '';
    if (inspTab === 'overview') {
      var stMeta = STATUS[r.status || j.status] || [r.status || 'Queued', 'warn'];
      content =
        '<div class="q-row-prog" style="margin-bottom:14px"><span style="width:' + pct.toFixed(1) + '%"></span></div>' +
        '<div class="insp-row"><span>Status</span><span class="mono">' + esc(stMeta[0]) + ' · ' + pct.toFixed(1) + '%</span></div>' +
        '<div class="insp-row"><span>Size</span><span class="mono">' + fmtBytes(j.done_bytes) + ' / ' + fmtBytes(j.total_bytes) + '</span></div>' +
        '<div class="insp-row"><span>Speed · ETA</span><span class="mono">&#8595; ' + fmtRate(j.dl_speed) + ' · &#8593; ' + fmtRate(j.ul_speed) + ' · ' + fmtEta(j.eta) + '</span></div>' +
        '<div class="insp-row"><span>Folder path</span><span class="insp-val mono">' + esc(r.job_dir || '--') + (r.job_dir ? ' <button class="icon-btn sm" type="button" data-copy="' + esc(r.job_dir) + '" aria-label="Copy folder path" title="Copy folder path">' + I('copy', 14) + '</button>' : '') + '</span></div>' +
        '<div class="insp-row"><span>Infohash</span><span class="insp-val mono">' + esc(h ? (h.slice(0, 18) + '…') : '--') + (h ? ' <button class="icon-btn sm" type="button" data-copy="' + esc(h) + '" aria-label="Copy Infohash" title="Copy Infohash">' + I('copy', 14) + '</button>' : '') + '</span></div>' +
        '<div class="cluster" style="margin-top:16px">' +
          (mag ? '<button class="btn sm" type="button" data-copy="' + esc(mag) + '">' + I('magnet', 14) + '<span>Copy magnet</span></button>' : '') +
          (mag || h ? '<button class="btn sm" type="button" data-i="qr">' + I('qr-code', 14) + '<span>Share QR</span></button>' : '') +
          (!K.inColab && !j.is_webrtc ? '<button class="btn sm" type="button" data-i="folder">' + I('folder-open', 14) + '<span>Open folder</span></button>' : '') +
          '<button class="btn sm" type="button" data-i="save">' + I('hard-drive-download', 14) + '<span>Save to device</span></button></div>';
    } else if (inspTab === 'files') {
      content =
        '<div class="search-field" id="iFSearch" style="margin-bottom:10px"><span class="search-ico">' + I('search', 14) + '</span><input type="search" placeholder="" aria-label="Filter files"><button type="button" class="clear" aria-label="Clear">' + I('x', 13) + '</button></div>' +
        '<div id="iFiles" style="max-height:320px;overflow-y:auto"></div>' +
        '<div class="cluster" style="padding-top:12px;border-top:1px solid var(--border-hairline,var(--border-subtle))">' +
          '<button class="btn btn-primary sm" data-i="apply" type="button">Apply selection</button><button class="btn btn-ghost sm" data-i="all" type="button">All</button><button class="btn btn-ghost sm" data-i="none" type="button">None</button>' +
          '<button class="btn sm" data-i="zipsel" type="button">' + I('file-archive', 14) + '<span>Save selected</span></button></div>';
    } else if (inspTab === 'peers') {
      content =
        '<div class="insp-row"><span>Connected peers</span><span class="mono">' + (j.peers || 0) + ' peers · ' + (j.seeders || 0) + ' seeders</span></div>' +
        '<div id="iTr" style="max-height:240px;overflow-y:auto;margin:8px 0"></div>' +
        '<div class="field" style="padding-top:10px;border-top:1px solid var(--border-hairline,var(--border-subtle))"><textarea id="iAddTr" class="input mono" rows="2" placeholder="Add tracker URLs (one per line)"></textarea>' +
        '<button class="btn sm" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 14) + '<span>Add tracker</span></button></div>';
    } else {
      var scanBlock = inspScan
        ? '<div class="insp-row"><span>Verdict</span><span class="badge ' + (inspScan.safe ? 'success' : 'bad') + '">' + (inspScan.safe ? 'Clean' : 'Risk: ' + esc(inspScan.risk || 'warning')) + '</span></div>' +
          '<div class="insp-row"><span>Files scanned</span><span class="mono">' + (inspScan.files_scanned || 0) + '</span></div>' +
          '<div class="field"><label>SHA-512</label><div class="hash">' + esc(inspScan.sha512 || '--') + '</div>' +
          (inspScan.sha512 ? '<button class="btn sm" type="button" data-copy="' + esc(inspScan.sha512) + '" style="align-self:flex-start">' + I('copy', 14) + '<span>Copy SHA-512</span></button>' : '') + '</div>' +
          ((inspScan.findings || []).length ? inspScan.findings.map(function (x) { return '<div class="insp-row"><span class="mono">' + esc(x.file) + '</span><span>' + esc(x.reason) + '</span></div>'; }).join('') : '<div class="text-muted" style="font-size:12.5px">No suspicious files found.</div>')
        : '<div class="text-muted" style="font-size:12.5px">Compute SHA-512 digest and check for risky file types.</div>';
      content =
        '<div class="insp-row"><span>Queue position</span><div class="cluster"><button class="btn sm" data-i="up" type="button">' + I('arrow-up', 14) + '<span>Move up</span></button><button class="btn sm" data-i="down" type="button">' + I('arrow-down', 14) + '<span>Move down</span></button></div></div>' +
        '<div class="insp-row"><span>Engine override</span><div class="cluster"><button class="btn sm" data-i="force" type="button">' + I('zap', 14) + '<span>Force start</span></button><button class="btn sm" data-i="recheck" type="button">' + I('refresh-cw', 14) + '<span>Recheck</span></button></div></div>' +
        '<div class="insp-row"><span>Safety scan (SHA-512)</span><button class="btn btn-primary sm" data-i="scan" type="button">' + I('scan-search', 14) + '<span>Run scan</span></button></div>' +
        '<div id="iScanOut" style="margin-top:10px">' + scanBlock + '</div>';
    }
    el('insp').querySelector('.drawer-body').innerHTML = tabs + content;
    if (inspTab === 'files') { bindSearch(el('iFSearch'), renderFiles, 120); renderFiles(); }
    if (inspTab === 'peers') renderTr();
  }
  function renderFiles() {
    var s = el('iFSearch'), m = makeMatcher(s ? s.querySelector('input').value : ''), box = el('iFiles'); if (!box) return;
    var list = inspFiles.filter(function (f) { return m(f.rel || f.full || ''); });
    box.innerHTML = list.length ? list.map(function (f) {
      return '<label class="insp-file"><input type="checkbox" class="fsel" value="' + f.index + '" data-path="' + esc(f.full || '') + '"' + (f.selected ? ' checked' : '') + '><span class="nm">' + esc(f.rel || f.full) + '</span><span class="sz">' + fmtBytes(f.size) + '</span></label>';
    }).join('') : '<div class="hub-empty" style="padding:20px">' + (inspFiles.length ? 'No files match.' : 'Waiting for metadata…') + '</div>';
  }
  function renderTr() {
    var b = el('iTr'); if (!b) return;
    b.innerHTML = inspTr.length ? inspTr.map(function (t) { return '<div class="insp-file"><span class="nm mono" style="font-size:12px">' + esc(typeof t === 'string' ? t : (t.url || '')) + '</span></div>'; }).join('') : '<div class="hub-empty" style="padding:18px">No trackers reported.</div>';
  }
  async function runSafetyScan(id) {
    toast('Scanning…');
    var r = await act('scan_item', { job_id: id });
    if (!r.ok) { toast(r.error || 'Scan failed', 'error'); return; }
    inspScan = r; inspTab = 'safety'; renderInspBody();
  }
  async function inspAction(a) {
    var id = inspId, boxes = $$('.fsel', el('insp')), j = jobById(id) || {};
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'scan') return runSafetyScan(id);
    if (a === 'folder') return openFolder(id);
    if (a === 'qr') return openQrModal(j.name || 'Transfer', jobMagnet(j), jobHash(j));
    if (a === 'up' || a === 'down') { var rm = await run('move_job', id, { direction: a }); if (rm.ok) toast('Moved ' + a, 'success'); return; }
    if (a === 'force') { var rf = await run('force_start', id); if (rf.ok) toast('Force started', 'success'); return; }
    if (a === 'recheck') { var rr = await run('recheck', id); if (rr.ok) toast('Recheck started', 'success'); return; }
    if (a === 'all' || a === 'none') { boxes.forEach(function (b) { b.checked = a === 'all'; }); return; }
    if (a === 'apply') {
      var idx = boxes.filter(function (b) { return b.checked; }).map(function (b) { return Number(b.value); });
      if (!idx.length) { toast('Select at least one file', 'error'); return; }
      var r = await run('select_files', id, { indices: idx });
      toast(r.ok ? 'Selection updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); return;
    }
    if (a === 'zipsel') {
      var paths = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-path'); }).filter(Boolean);
      if (!paths.length) { toast('Select at least one file', 'error'); return; }
      var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' });
      if (z.ok && z.url) { download(z.url, z.path); toast('Saving archive', 'success'); } else toast(z.error || 'Failed', 'error'); return;
    }
    if (a === 'addtr') {
      var t = (el('iAddTr').value || '').trim(); if (!t) return;
      var r2 = await run('add_trackers', id, { trackers: t });
      if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; }
    }
  }
"""
