# kyoko/web_ui_js_queue.py — Hub queue state, 4-mode engine routing (Auto/Normal/WebRTC/Both),
# Copy Hash/Magnet/QR actions, and Colab-safe transfer controls.

DASH_JS_QUEUE = r"""
  var K = window.KYOKO, S = K.settings || {};
  var WR_KEY = 'kyoko_webrtc_queue_v1';
  var st = null, tab = 'all', page = 1, PS = 20, selected = new Set(), selecting = false, lastSelId = null, prevStatus = {}, fails = 0, firstPoll = true;
  var connState = 'connecting'; // 'live' | 'offline'
  var ACTIVE = ['downloading', 'resolving', 'syncing_drive', 'packaging'];
  var STATUS = {
    downloading: ['Downloading', 'acc'], resolving: ['Fetching metadata', 'info'], queued: ['Queued', ''], paused: ['Paused', 'warn'],
    complete: ['Completed', 'success'], error: ['Error', 'bad'], syncing_drive: ['Syncing to Drive', 'info'], packaging: ['Packaging', 'info'],
    webrtc: ['WebRTC', 'acc']
  };
  var MODE_ORDER = ['auto', 'normal', 'webtorrent', 'both'];
  var MODE_META = {
    auto: ['Auto', ''],
    normal: ['Normal', ''],
    webtorrent: ['WebRTC', 'webrtc'],
    both: ['Normal + WebRTC', 'both']
  };
  var el = function (id) { return document.getElementById(id); };

  function getEnginePref() { return String((S && S.torrent_engine_mode) || 'auto').toLowerCase(); }
  function loadWr() { try { return JSON.parse(localStorage.getItem(WR_KEY) || '[]'); } catch (e) { return []; } }
  function saveWr(arr) { try { localStorage.setItem(WR_KEY, JSON.stringify(arr)); } catch (e) {} }

  function updateEnginePill() {
    var pref = getEnginePref(), meta = MODE_META[pref] || MODE_META.auto;
    var dot = el('engineDot'), txt = el('engineTxt');
    if (dot) dot.className = 'live-dot ' + (connState === 'offline' ? (pref === 'normal' ? 'off' : 'webrtc') : meta[1]);
    if (txt) txt.textContent = connState === 'offline' && pref === 'auto' ? 'WebRTC (Offline)' : meta[0];
  }

  function groupOf(j) {
    if (ACTIVE.indexOf(j.status) > -1 || j.status === 'queued' || j.status === 'webrtc') return 'active';
    if (j.status === 'paused') return 'paused';
    if (j.status === 'complete') return 'done';
    if (j.status === 'error') return 'error';
    return 'active';
  }
  function thumbIcon(j) {
    var n = String(j.name || '').toLowerCase(), c = String(j.category || '').toLowerCase();
    if (/\.(mp4|mkv|avi|mov|webm)$/.test(n) || /movie|tv|anime|video/.test(c)) return 'file-video';
    if (/\.(mp3|flac|wav|ogg|m4a)$/.test(n) || /music|audio/.test(c)) return 'file-audio';
    if (/\.(zip|rar|7z|tar|gz|iso)$/.test(n) || /software|game/.test(c)) return 'file-archive';
    if (/\.(png|jpe?g|webp|gif)$/.test(n)) return 'file-image';
    return 'bittorrent';
  }
  function setOptions(sel, items, keep) {
    if (!sel) return;
    var cur = sel.value;
    var html = items.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>'; }).join('');
    if (sel.__sig === html) return;
    sel.__sig = html; sel.innerHTML = html;
    var has = items.some(function (o) { return o[0] === cur; });
    sel.value = has ? cur : (keep || items[0][0]);
  }
  function download(url, path) {
    if (!K.standalone && K.inColab && path && window.colabDownload) { window.colabDownload(path); return; }
    var a = document.createElement('a');
    a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(K.token);
    a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }
  function catOpts() {
    var cats = (st && st.categories) || S.categories || ['Default'];
    var o = cats.map(function (c) { return [c, c]; });
    o.unshift(['all', 'All categories']);
    return o;
  }
  function jobHash(j) { return j.info_hash || extractInfoHash(j.magnet || j.source || ''); }
  function jobMagnet(j) { return j.magnet || (j.source && /^magnet:/i.test(j.source) ? j.source : buildMagnet(jobHash(j), j.name)); }

  function announceActiveWr(list) {
    if (!window.KyokoWebRTC) return;
    (list || []).forEach(function (w) {
      if (w.status === 'webrtc') {
        window.KyokoWebRTC.announce(w, function (updated) {
          var cur = loadWr();
          cur.forEach(function (x) { if (x.id === updated.id) { x.seeders = updated.seeders; x.peers = updated.peers; x.note = updated.note; } });
          saveWr(cur);
        });
      }
    });
  }

  /* ---------- Polling & 4-Mode Engine Routing ---------- */
  async function poll() {
    if (!el('webrtcBanner')) return;
    var r = await api('poll', {});
    if (!r || !Array.isArray(r.jobs)) {
      fails++;
      if (fails >= 1) enterWebRtcFallback();
      return;
    }
    fails = 0; connState = 'live';
    if (r.settings) { K.settings = S = r.settings; }
    el('webrtcBanner').classList.toggle('hidden', getEnginePref() !== 'webtorrent');
    updateEnginePill();
    apply(r);
  }
  function enterWebRtcFallback() {
    connState = 'offline';
    el('webrtcBanner').classList.remove('hidden');
    updateEnginePill();
    var wr = loadWr();
    announceActiveWr(wr);
    var actCnt = wr.filter(function (j) { return j.status !== 'paused' && j.status !== 'complete'; }).length;
    el('kDl').textContent = '0 B/s'; el('kDlSub').textContent = 'Browser WebRTC';
    el('kUl').textContent = '0 B/s'; el('kUlSub').textContent = 'Peer bridge';
    el('kAct').textContent = actCnt + ' active'; el('kActSub').textContent = wr.length + ' in browser';
    el('kDisk').textContent = 'Browser'; el('kDiskSub').textContent = 'Local terminal offline';
    drawSpark([0, 0]);
    st = { jobs: wr, categories: ['Default', 'WebRTC'] };
    setOptions(el('catFilter'), catOpts(), 'all');
    updateTabCounts(wr);
    renderQueue();
  }
  function updateTabCounts(jobs) {
    var c = { all: jobs.length, active: 0, paused: 0, done: 0, error: 0 };
    jobs.forEach(function (j) { c[groupOf(j)]++; });
    Object.keys(c).forEach(function (k) { var n = el('n-' + k); if (n) n.textContent = c[k]; });
    var qm = el('btnQueueMenu');
    if (qm) qm.classList.toggle('hidden', connState !== 'live' || (c.active + c.paused + c.done) === 0);
  }
  function apply(r) {
    var wr = loadWr(), pref = getEnginePref();
    var merged = pref === 'webtorrent' ? [] : r.jobs.slice();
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
    var q = merged.filter(function (j) { return j.status === 'queued'; }).length;
    var done = merged.filter(function (j) { return j.status === 'complete'; }).length;
    el('kDl').textContent = fmtRate(r.agg_dl); el('kDlSub').textContent = 'Peak ' + fmtRate(r.peak_dl);
    el('kUl').textContent = fmtRate(r.agg_ul);
    el('kUlSub').textContent = 'Limit ' + (r.alt_speed_enabled ? 'alt active' : (r.ul_limit && r.ul_limit !== '0' ? r.ul_limit : 'none'));
    el('kAct').textContent = actCnt + ' active'; el('kActSub').textContent = done + ' ready · ' + q + ' queued';
    el('kDisk').textContent = r.vm_free ? fmtBytes(r.vm_free) : '--';
    el('kDiskSub').textContent = fmtBytes(r.storage_used) + ' used · ' + (r.tracker_count || 0) + ' trackers';
    drawSpark(r.sparkline || []);
    updateTabCounts(merged);
    if (el('btnAlt')) el('btnAlt').classList.toggle('active', !!r.alt_speed_enabled);
    if (el('colabStatus')) el('colabStatus').textContent = r.drive_mounted ? 'Google Drive mounted · ready to sync' : 'Cloud runtime active · mount Drive to persist files';
    setOptions(el('catFilter'), catOpts(), 'all');
    if (el('addSeq') && el('addSeq').dataset.init !== '1') {
      el('addSeq').checked = !!S.sequential;
      el('addPaused').checked = !!S.start_paused;
      if (el('addWebRtc')) el('addWebRtc').checked = (pref === 'webtorrent' || pref === 'both');
      el('addSeq').dataset.init = '1';
    }
    renderSources(); renderQueue();
  }
  function drawSpark(pts) {
    var w = 120, h = 34, a = pts.length ? pts : [0, 0], max = Math.max.apply(null, a.concat([1])), d = '';
    a.forEach(function (v, i) { var x = (i / Math.max(1, a.length - 1)) * w, y = h - 3 - (v / max) * (h - 8); d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); });
    if (el('sparkLine')) el('sparkLine').setAttribute('d', d);
    if (el('sparkFill')) el('sparkFill').setAttribute('d', d + 'L' + w + ' ' + h + 'L0 ' + h + 'Z');
  }

  /* ---------- Queue Rendering ---------- */
  function filtered() {
    var jobs = (st && st.jobs) ? st.jobs.slice() : [];
    var cat = el('catFilter').value, m = makeMatcher(el('qSearch').value), sort = el('sortBy').value;
    var out = jobs.filter(function (j) {
      if (tab !== 'all' && groupOf(j) !== tab) return false;
      if (cat && cat !== 'all' && (j.category || 'Default') !== cat) return false;
      return m((j.name || '') + ' ' + (j.category || '') + ' ' + jobHash(j));
    });
    out.sort(function (a, b) {
      if (sort === 'speed') return (b.dl_speed || 0) - (a.dl_speed || 0);
      if (sort === 'progress') return (b.pct || 0) - (a.pct || 0);
      if (sort === 'size') return (b.total_bytes || 0) - (a.total_bytes || 0);
      if (sort === 'name') return String(a.name || '').localeCompare(String(b.name || ''));
      return 0;
    });
    return out;
  }
  function renderQueue() {
    var box = el('queue'), pager = el('qPager'), all = (st && st.jobs) || [];
    var valid = new Set(all.map(function (j) { return j.id; }));
    selected.forEach(function (id) { if (!valid.has(id)) selected.delete(id); });
    var hasLive = all.some(function (j) { return !j.is_webrtc; });
    if (!hasLive && selecting) { selecting = false; selected.clear(); }
    box.classList.toggle('selecting', selecting && connState === 'live');
    if (el('btnSelect')) {
      el('btnSelect').classList.toggle('hidden', !hasLive || connState !== 'live');
      el('btnSelect').classList.toggle('active', selecting);
    }
    el('bulk').classList.toggle('hidden', !selecting || connState !== 'live');
    el('bulkN').textContent = selected.size + ' selected';
    if (!all.length) {
      pager.classList.add('hidden');
      box.innerHTML = '<div class="empty"><span class="tile lg">' + I('bittorrent', 24) + '</span><h3>Queue is empty</h3><p>Paste a magnet link, drop a .torrent file, or open Search to add transfers.</p></div>';
      return;
    }
    var list = filtered();
    if (!list.length) { pager.classList.add('hidden'); box.innerHTML = '<div class="empty"><h3>No matching transfers</h3></div>'; return; }
    var pages = Math.max(1, Math.ceil(list.length / PS)); if (page > pages) page = pages;
    var slice = list.slice((page - 1) * PS, page * PS), level = S.card_detail_level || 'balanced';
    box.innerHTML = slice.map(function (j) {
      var pct = Math.max(0, Math.min(100, Number(j.pct || 0))), s = STATUS[j.status] || [j.status || 'Queued', ''];
      var paused = j.status === 'paused' || j.status === 'error';
      var cls = j.status === 'complete' ? 'ok' : (j.status === 'paused' ? 'warn' : (j.status === 'error' ? 'bad' : ''));
      var h = jobHash(j), mag = jobMagnet(j);
      var parts = ['<span class="badge ' + s[1] + '">' + esc(s[0]) + '</span>'];
      if (j.is_webrtc) parts.push('<span class="badge info">WebRTC</span>');
      else if (level !== 'minimal') parts.push('<span class="hide-sm job-cat">' + I('tag', 12) + ' ' + esc(j.category || 'Default') + '</span>');
      parts.push('<span class="mono">' + (j.indeterminate ? '--' : pct.toFixed(1) + '%') + '</span>');
      parts.push('<span class="mono">' + fmtBytes(j.done_bytes) + ' / ' + (j.total_bytes ? fmtBytes(j.total_bytes) : '--') + '</span>');
      if (h && level !== 'minimal') parts.push('<span class="mono hide-sm" title="Infohash">' + esc(h.slice(0, 10)) + '…</span>');
      var meta = parts.join('<span class="meta-dot">·</span>');
      var note = j.note && j.status !== 'complete' ? '<div class="job-note">' + esc(j.note) + '</div>' : '';
      var path = !j.is_webrtc && (S.show_saved_path_on_cards || level === 'detailed') && j.job_dir ? '<div class="job-note mono">' + esc(j.job_dir) + '</div>' : '';
      var foot = level === 'minimal' ? '' : '<div class="job-foot"><span>DL ' + fmtRate(j.dl_speed) + ' · UL ' + fmtRate(j.ul_speed) + ' · ' + (j.peers || 0) + ' peers · ' + (j.seeders || 0) + ' seeds</span><span>' + (j.status === 'complete' ? 'Finished' : 'ETA ' + fmtEta(j.eta)) + '</span></div>';
      var actBtn = j.status === 'complete'
        ? '<button class="btn sm" type="button" data-job="save" data-id="' + esc(j.id) + '">' + I('hard-drive-download', 14) + '<span class="hide-sm">Save</span></button>'
        : (j.status === 'error'
          ? '<button class="btn sm" type="button" data-job="resume" data-id="' + esc(j.id) + '">' + I('refresh-cw', 14) + '<span class="hide-sm">Retry</span></button>'
          : '<button class="btn sm" type="button" data-job="' + (paused ? 'resume' : 'pause') + '" data-id="' + esc(j.id) + '">' + I(paused ? 'play' : 'pause', 14) + '<span class="hide-sm">' + (paused ? 'Resume' : 'Pause') + '</span></button>');
      var copyMagBtn = mag ? '<button class="icon-btn sm hide-sm" type="button" data-copy="' + esc(mag) + '" title="Copy magnet URI" aria-label="Copy magnet">' + I('magnet', 15) + '</button>' : '';
      return '<div class="job' + (selected.has(j.id) ? ' selected' : '') + '" data-id="' + esc(j.id) + '"><div class="job-top">' +
        (j.is_webrtc ? '' : '<input type="checkbox" data-sel="' + esc(j.id) + '"' + (selected.has(j.id) ? ' checked' : '') + ' aria-label="Select transfer">') +
        '<span class="logo-tile">' + I(thumbIcon(j), 18) + '</span><div class="job-info"><div class="job-name">' + esc(j.name) + '</div><div class="job-meta">' + meta + '</div>' + note + path + '</div>' +
        '<div class="job-actions">' + copyMagBtn + actBtn +
        '<button class="icon-btn sm" type="button" data-kebab="' + esc(j.id) + '" aria-label="More actions">' + I('ellipsis-vertical', 17) + '</button></div></div>' +
        '<div class="progress ' + cls + '"><span style="width:' + pct + '%"></span></div>' + foot + '</div>';
    }).join('');
    if (list.length > PS) {
      pager.classList.remove('hidden');
      el('qInfo').textContent = 'Page ' + page + ' of ' + pages;
      el('qPrev').disabled = page <= 1; el('qNext').disabled = page >= pages;
    } else pager.classList.add('hidden');
  }

  function setSelecting(on) {
    selecting = !!on;
    if (!selecting) { selected.clear(); lastSelId = null; }
    renderQueue();
  }
  function toggleJobSel(id, shift) {
    var list = filtered().filter(function (j) { return !j.is_webrtc; });
    if (shift && lastSelId) {
      var ids = list.map(function (j) { return j.id; });
      var a = ids.indexOf(lastSelId), b = ids.indexOf(id);
      if (a > -1 && b > -1) {
        var lo = Math.min(a, b), hi = Math.max(a, b);
        for (var i = lo; i <= hi; i++) selected.add(ids[i]);
        lastSelId = id; renderQueue(); return;
      }
    }
    if (selected.has(id)) selected.delete(id); else selected.add(id);
    lastSelId = id; renderQueue();
  }

  /* ---------- Transfer Actions ---------- */
  function jobById(id) { return ((st && st.jobs) || []).filter(function (j) { return j.id === id; })[0]; }
  async function run(action, id, extra) {
    var j = jobById(id);
    if (j && j.is_webrtc) {
      var wr = loadWr();
      if (action === 'pause' || action === 'resume') {
        wr.forEach(function (x) { if (x.id === id) x.status = action === 'pause' ? 'paused' : 'webrtc'; });
        saveWr(wr);
        if (action === 'pause' && window.KyokoWebRTC) window.KyokoWebRTC.stop(jobHash(j));
      } else if (action === 'remove') {
        wr = wr.filter(function (x) { return x.id !== id; });
        saveWr(wr);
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
    if (r.ok) toast(r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder, 'success');
    else toast(r.error || 'Could not open folder', 'error');
  }
  async function removeJob(id) {
    var j = jobById(id);
    if (j && j.is_webrtc) {
      var ok0 = await dialog({ title: 'Remove WebRTC item?', text: j.name, danger: true, confirm: 'Remove' });
      if (ok0) { await run('remove', id); toast('Removed', 'success'); }
      return;
    }
    var done = j && j.status === 'complete';
    var ok = await dialog({
      title: 'Remove transfer?', text: j ? j.name : '', danger: true, confirm: 'Remove',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"' + (done ? '' : ' checked') + '><i></i></span><span>Also delete downloaded files</span></label>'
    });
    if (!ok) return;
    var del = !!(document.getElementById('rmFiles') || {}).checked;
    var r = await run('remove', id, { delete_files: del });
    if (r.ok) toast('Transfer removed', 'success');
  }
  async function scan(id) {
    toast('Scanning…');
    var r = await act('scan_item', { job_id: id });
    if (!r.ok) { toast(r.error || 'Scan failed', 'error'); return; }
    var safe = !!r.safe, f = (r.findings || []).map(function (x) { return '<div class="insp-row"><span class="mono">' + esc(x.file) + '</span><span>' + esc(x.reason) + '</span></div>'; }).join('');
    showDrawer('insp', 'Safety scan',
      '<div class="insp-row"><span>Target</span><span class="mono">' + esc(r.name || '--') + '</span></div>' +
      '<div class="insp-row"><span>Verdict</span><span class="badge ' + (safe ? 'success' : 'bad') + '">' + (safe ? 'Clean' : 'Risk: ' + esc(r.risk || 'warning')) + '</span></div>' +
      '<div class="insp-row"><span>Files scanned</span><span class="mono">' + (r.files_scanned || 0) + '</span></div>' +
      '<div class="field"><label>SHA-512</label><div class="hash">' + esc(r.sha512 || '--') + '</div></div>' +
      '<div class="field"><label>Findings</label>' + (f || '<div class="text-muted">No suspicious files found.</div>') + '</div>');
  }
  function kebab(btn, id) {
    var j = jobById(id); if (!j) return;
    var h = jobHash(j), mag = jobMagnet(j);
    if (j.is_webrtc) {
      KMenu.open(btn, [
        { label: 'Send to normal engine', icon: 'zap', hidden: connState !== 'live', onClick: async function () {
          var r = await api('add', { text: mag || j.source || '', category: 'Default' });
          if (r.ok) { await run('remove', id); toast('Moved to local engine', 'success'); poll(); }
        } },
        { label: 'Copy Infohash', icon: 'hash', hidden: !h, onClick: function () { copyText(h).then(function (ok) { toast(ok ? 'Infohash copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Copy Magnet URL', icon: 'magnet', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !mag && !h, onClick: function () { openQrModal(j.name, mag, h); } },
        { sep: true },
        { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
      ]);
      return;
    }
    var canSave = S.show_save_to_device_btn !== 'never' && (j.status === 'complete' || (j.files && j.files.length));
    KMenu.open(btn, [
      { label: selected.has(id) ? 'Deselect' : 'Select', icon: 'check-square', onClick: function () { selecting = true; toggleJobSel(id, false); } },
      { label: 'Inspect & files', icon: 'sliders-horizontal', onClick: function () { openInspector(id); } },
      { label: 'Copy Infohash', icon: 'hash', hidden: !h, onClick: function () { copyText(h).then(function (ok) { toast(ok ? 'Infohash copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Copy Magnet URL', icon: 'magnet', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Share QR', icon: 'qr-code', hidden: !mag && !h, onClick: function () { openQrModal(j.name, mag, h); } },
      { sep: true },
      { label: 'Move up', icon: 'arrow-up', onClick: function () { run('move_job', id, { direction: 'up' }); } },
      { label: 'Move down', icon: 'arrow-down', onClick: function () { run('move_job', id, { direction: 'down' }); } },
      { sep: true },
      { label: 'Save to device', icon: 'hard-drive-download', hidden: !canSave, onClick: function () { saveToDevice([id], 'kyoko_' + id + '.zip'); } },
      { label: 'Open folder', icon: 'folder-open', hidden: !!K.inColab, onClick: function () { openFolder(id); } },
      { label: 'Copy folder path', icon: 'copy', hidden: !j.job_dir, onClick: function () { copyText(j.job_dir).then(function (ok) { toast(ok ? 'Path copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Rename', icon: 'file-text', onClick: async function () { var n = await promptDialog({ title: 'Rename transfer', label: 'Name', value: j.name }); if (n) { var r = await run('rename', id, { name: n }); if (r.ok) toast('Renamed', 'success'); } } },
      { sep: true },
      { label: 'Force start', icon: 'zap', onClick: function () { run('force_start', id); } },
      { label: 'Recheck integrity', icon: 'refresh-cw', onClick: async function () { var r = await run('recheck', id); if (r.ok) toast('Recheck started', 'success'); } },
      { label: 'Safety scan (SHA-512)', icon: 'scan-search', onClick: function () { scan(id); } },
      { sep: true },
      { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
    ]);
  }
"""
