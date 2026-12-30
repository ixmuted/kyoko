
  var K = window.KYOKO, S = K.settings || {};
  var ILL_WS = __ILL_WS__;
  var QSORT = 'queue';
  var WR_KEY = 'kyoko_webrtc_queue_v1';
  var st = null, tab = 'all', page = 1, PS = 20, selected = new Set(), selecting = false, lastSelId = null;
  var prevStatus = Object.create(null), fails = 0, firstPoll = true, connState = 'connecting';
  var ACTIVE = ['downloading', 'resolving', 'syncing_drive', 'packaging'];
  var STATUS = {
    downloading: ['Downloading', 'active'], resolving: ['Fetching metadata', 'active'],
    queued: ['Queued', 'warn'], paused: ['Paused', 'warn'],
    complete: ['Completed', 'ok'], seeding: ['Seeding', 'ok'], error: ['Error', 'err'],
    syncing_drive: ['Syncing to Drive', 'active'], packaging: ['Packaging', 'active'],
    webrtc: ['WebRTC', 'active']
  };
  var KEBAB_SVG = '<svg class="ico" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><circle cx="5" cy="12" r="1.25" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.25" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.25" fill="currentColor" stroke="none"/></svg>';
  var el = function (id) { return document.getElementById(id); };

  function safeDecode(s) {
    try { return decodeURIComponent(String(s || '')); } catch (e) { return String(s || ''); }
  }
  function getEnginePref() { return String((S && S.torrent_engine_mode) || 'auto').toLowerCase(); }
  function loadWr() { try { return JSON.parse(localStorage.getItem(WR_KEY) || '[]'); } catch (e) { return []; } }
  function saveWr(arr) { try { localStorage.setItem(WR_KEY, JSON.stringify(arr)); } catch (e) {} }

  function groupOf(j) {
    if (j.status === 'paused') return 'paused';
    if (j.status === 'complete' || j.status === 'seeding') return 'done';
    return j.status === 'error' ? 'error' : 'active';
  }
  function dotState(j) { return (STATUS[j.status] && STATUS[j.status][1]) || 'warn'; }
  function setOptions(sel, items, keep) {
    if (!sel) return;
    var cur = sel.value;
    var html = items.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>'; }).join('');
    if (sel.__sig === html) return;
    sel.__sig = html; sel.innerHTML = html;
    var has = items.some(function (o) { return o[0] === cur; });
    sel.value = has ? cur : (keep || items[0][0]);
  }
  function download(url, path, filename) {
    if (!K.standalone && K.inColab && path && window.colabDownload) { window.colabDownload(path); return; }
    var parsed;
    try { parsed = new URL(String(url || ''), location.origin); } catch (e) { toast('Invalid download URL', 'error'); return; }
    if (parsed.origin !== location.origin) { toast('Blocked external download URL', 'error'); return; }
    var absUrl = parsed.href;
    var nm = filename || String(path || '').split(/[\\/]/).pop() || 'kyoko_download';
    if (window.KyokoNative && typeof window.KyokoNative.saveToDevice === 'function') {
      /* Android: stream in-process into MediaStore.Downloads using same-origin loopback URL */
      window.__onNativeSaveResult = function (ok, msg) { toast(ok ? 'Saved to Downloads: ' + msg : 'Save failed: ' + msg, ok ? 'success' : 'error'); };
      try { window.KyokoNative.saveToDevice(absUrl, nm, ''); return; } catch (e) {}
    }
    var a = document.createElement('a'); a.href = absUrl; a.download = nm; document.body.appendChild(a); a.click(); a.remove();
  }
  function jobHash(j) { return j.info_hash || extractInfoHash(j.magnet || j.source || ''); }
  function jobMagnet(j) { return j.magnet || (j.source && /^magnet:/i.test(j.source) ? j.source : buildMagnet(jobHash(j), j.name)); }

  var _wrUiSyncTimer = null;
  function _persistWrUpdate(updated) {
    var cur = loadWr(), changed = false;
    cur.forEach(function (x) {
      if (x.id === updated.id) {
        if (updated.name) x.name = updated.name;
        if (updated.info_hash) x.info_hash = updated.info_hash;
        if (updated.magnet) x.magnet = updated.magnet;
        if (updated.status) x.status = updated.status;
        if (updated.pct != null) x.pct = updated.pct;
        if (updated.done_bytes != null) x.done_bytes = updated.done_bytes;
        if (updated.total_bytes != null) x.total_bytes = updated.total_bytes;
        if (updated.dl_speed != null) x.dl_speed = updated.dl_speed;
        if (updated.ul_speed != null) x.ul_speed = updated.ul_speed;
        x.seeders = updated.seeders; x.peers = updated.peers; x.note = updated.note;
        changed = true;
      }
    });
    if (changed) {
      saveWr(cur);
      if (!_wrUiSyncTimer) {
        _wrUiSyncTimer = setTimeout(function () {
          _wrUiSyncTimer = null;
          if (connState === 'offline') enterWebRtcFallback();
          else if (st && Array.isArray(st.jobs)) {
            var latest = loadWr(), map = Object.create(null);
            latest.forEach(function (w) { map[w.id] = w; });
            var nextJobs = st.jobs.map(function (j) { return j.is_webrtc && map[j.id] ? Object.assign({ is_webrtc: true }, map[j.id]) : j; });
            st = Object.assign({}, st, { jobs: nextJobs });
            updateTabCounts(nextJobs); syncSidebar(nextJobs, st); renderQueue();
          }
        }, 250);
      }
    }
  }
  function announceActiveWr(list) {
    if (!window.KyokoWebRTC) return;
    (list || []).forEach(function (w) {
      if (w.status === 'webrtc') {
        window.KyokoWebRTC.announce(w, _persistWrUpdate);
      }
    });
  }

  /* ---------- Live Sidebar Recents & Active Count Sync ---------- */
  function syncSidebar(jobs, r) {
    var list = Array.isArray(jobs) ? jobs : [];
    window.__kyokoJobs = list;
    K.jobs = list;
    var actCnt = list.filter(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; }).length;
    var badge = el('sbActiveCount');
    if (badge) { badge.textContent = String(actCnt); badge.hidden = actCnt === 0; }
    var dot = el('sbConnDot'), stxt = el('sbStatusText'), sp = el('sbSpeed');
    if (dot) dot.setAttribute('data-state', connState === 'offline' ? 'warn' : 'ok');
    if (stxt) stxt.textContent = connState === 'offline' ? 'Offline \u00b7 WebRTC' : (getEnginePref() === 'webtorrent' ? 'WebRTC' : 'Your Desktop');
    if (sp) sp.textContent = (r && (r.agg_dl > 0 || r.agg_ul > 0)) ? '\u2193 ' + fmtRate(r.agg_dl) + '  \u2191 ' + fmtRate(r.agg_ul) : 'Idle';
    if (window.renderSidebarRecents) window.renderSidebarRecents(list);
  }

  /* ---------- Polling & 4-Mode Engine Routing ---------- */
  var _wsNeedStorageRefresh = true, _pollBusy = false;
  async function poll(refreshStorage) {
    if (!el('webrtcBanner') || _pollBusy) return;
    _pollBusy = true;
    try {
      var body = (refreshStorage || _wsNeedStorageRefresh) ? { refresh_storage: true } : {};
      _wsNeedStorageRefresh = false;
      var r = await api('poll', body);
      if (!r || !Array.isArray(r.jobs)) {
        fails++;
        if (fails >= 3) enterWebRtcFallback();
        return;
      }
      fails = 0; connState = 'live';
      if (r.settings) { K.settings = S = r.settings; }
      el('webrtcBanner').classList.add('hidden');
      apply(r);
    } finally {
      _pollBusy = false;
    }
  }
  function enterWebRtcFallback() {
    connState = 'offline';
    el('webrtcBanner').classList.remove('hidden');
    var wr = loadWr();
    announceActiveWr(wr);
    var actCnt = wr.filter(function (j) { return j.status !== 'paused' && j.status !== 'complete'; }).length;
    var peers = wr.reduce(function (a, j) { return a + Number(j.peers || 0); }, 0);
    var aggDl = wr.reduce(function (a, j) { return a + Number(j.dl_speed || 0); }, 0);
    var aggUl = wr.reduce(function (a, j) { return a + Number(j.ul_speed || 0); }, 0);
    if (el('kDl')) el('kDl').textContent = fmtRate(aggDl); if (el('kUl')) el('kUl').textContent = fmtRate(aggUl);
    if (el('kAct')) el('kAct').textContent = peers + ' peers \u00b7 ' + wr.filter(function (j) { return j.status === 'queued'; }).length + ' queued';
    if (el('kActN')) el('kActN').textContent = actCnt; if (el('kActOf')) el('kActOf').textContent = 'of ' + wr.length;
    drawSpark([0, aggDl]); st = { jobs: wr, agg_dl: aggDl, agg_ul: aggUl, categories: ['Default', 'WebRTC'] };
    updateTabCounts(wr); syncSidebar(wr, st); renderQueue();
  }
  function updateTabCounts(jobs) {
    var c = { all: jobs.length, active: 0, paused: 0, done: 0, error: 0 };
    jobs.forEach(function (j) { c[groupOf(j)]++; });
    Object.keys(c).forEach(function (k) { var n = el('n-' + k); if (n) n.textContent = c[k]; });
    $$('[data-count-for]').forEach(function (n) { n.textContent = c[n.dataset.countFor] != null ? c[n.dataset.countFor] : 0; });
    var act0 = document.querySelector('#wsFilterMenu .is-active [data-count-for]'); if (act0 && el('wsFilterCount')) el('wsFilterCount').textContent = act0.textContent;
    var qm = el('btnQueueMenu');
    if (qm) {
      var qEmpty = (c.active + c.paused + c.done) === 0;
      qm.classList.toggle('hidden', connState !== 'live');
      qm.disabled = qEmpty; qm.classList.toggle('is-disabled', qEmpty); qm.setAttribute('aria-disabled', qEmpty ? 'true' : 'false');
    }
    function setQAct(act, dis) {
      var b = document.querySelector('#mbWsMenuWrap [data-qact="' + act + '"]');
      if (b) { b.disabled = dis; b.classList.toggle('is-disabled', dis); b.setAttribute('aria-disabled', dis ? 'true' : 'false'); }
    }
    setQAct('pause_all', c.active === 0); setQAct('resume_all', c.paused === 0);
    setQAct('select_mode', c.all === 0); setQAct('clear_done', c.done === 0);
  }
  var pendingApply = null, pendingTimer = null;
  function apply(r) {
    /* never rebuild the queue DOM while a sheet/menu animation is running (keeps 60fps on low-end phones) */
    if (window.KYOKO_ANIMATING) {
      pendingApply = r;
      if (!pendingTimer) pendingTimer = setTimeout(function () { pendingTimer = null; var x = pendingApply; pendingApply = null; if (x) apply(x); }, 380);
      return;
    }
    var wr = loadWr(), pref = getEnginePref();
    var visibleJobs = r.jobs.filter(function (j) { return !(j.is_published_seed || j.category === 'Uploads'); });
    var merged = pref === 'webtorrent' ? [] : visibleJobs.slice();
    if (pref !== 'normal' && wr.length) {
      announceActiveWr(wr);
      wr.forEach(function (w) { merged.push(Object.assign({ is_webrtc: true }, w)); });
    }
    st = Object.assign({}, r, { jobs: merged });
    visibleJobs.forEach(function (j) {
      var p = prevStatus[j.id];
      if (!firstPoll && p && p !== 'complete' && j.status === 'complete') notifyEvent('Download complete', j.name, 'success');
      else if (!firstPoll && p && p !== 'error' && j.status === 'error') notifyEvent('Transfer failed', j.name, 'error');
      prevStatus[j.id] = j.status;
    });
    firstPoll = false;
    var actCnt = merged.filter(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; }).length;
    var peers = merged.reduce(function (a, j) { return a + Number(j.peers || 0); }, 0);
    var queuedCnt = merged.filter(function (j) { return j.status === 'queued'; }).length;
    var kMap = {
      kDl: fmtRate(r.agg_dl), kUl: fmtRate(r.agg_ul), kAct: peers + ' peers \u00b7 ' + queuedCnt + ' queued',
      kActN: actCnt, kActOf: 'of ' + merged.length, kPeak: r.peak_dl ? fmtRate(r.peak_dl) : '--',
      kSessionDl: r.session_dl_bytes != null ? fmtBytes(r.session_dl_bytes) : (r.session_bytes != null ? fmtBytes(r.session_bytes) : '0 B'),
      kSessionUl: r.session_ul_bytes != null ? fmtBytes(r.session_ul_bytes) : '0 B',
      kDisk: r.vm_free != null ? fmtBytes(r.vm_free) : '--',
      kDiskSub: r.storage_used != null ? fmtBytes(r.storage_used) + ' used by Kyoko' : 'Downloads folder'
    };
    Object.keys(kMap).forEach(function (k) { if (el(k)) el(k).textContent = kMap[k]; });
    drawSpark(r.sparkline || []);
    updateTabCounts(merged);
    syncSidebar(merged, r);
    if (el('colabStatus')) el('colabStatus').textContent = r.drive_mounted ? 'Google Drive mounted \u00b7 ready to sync' : 'Cloud runtime active \u00b7 mount Drive to persist files';
    renderSources(); renderQueue();
  }
  function drawSpark(pts) {
    var line = el('sparkLine'); if (!line) return;
    var w = 72, h = 28, a = pts.length ? pts : [0, 0];
    var peak = Math.max.apply(null, a.concat([0]));
    if (peak <= 0) { line.setAttribute('d', 'M0 24H72'); line.setAttribute('opacity', '0.35'); return; }
    var d = '';
    a.forEach(function (v, i) {
      var x = (i / Math.max(1, a.length - 1)) * w, y = h - 2 - (v / peak) * (h - 4);
      d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1);
    });
    line.setAttribute('d', d); line.setAttribute('opacity', '1');
  }

  /* ---------- Grouped queue rendering ---------- */
  var GROUPS = [['active', 'Downloading'], ['seeding', 'Seeding'], ['waiting', 'Waiting'], ['done', 'Completed'], ['error', 'Needs attention']];
  function groupKey(j) {
    if (j.status === 'seeding') return 'seeding';
    if (j.status === 'queued' || j.status === 'paused') return 'waiting';
    if (j.status === 'complete') return 'done';
    return j.status === 'error' ? 'error' : 'active';
  }
  function groupRank(j) { for (var i = 0; i < GROUPS.length; i++) if (GROUPS[i][0] === groupKey(j)) return i; return 0; }
  function kindIcon(j) {
    var n = String(j.name || '').toLowerCase();
    if (/\.(iso|img|dmg)$|\b(ubuntu|debian|fedora|distro|netinst)\b/.test(n)) return 'disc';
    if (/\.(mkv|mp4|avi|mov|webm)$|\b(1080p|720p|2160p|4k|bluray|webrip|x264|x265|hevc|hdr)\b/.test(n)) return 'file-video';
    if (/\.(mp3|flac|wav|m4a|ogg|opus)$|\b(flac|mp3|album|discography|audio)\b/.test(n)) return 'file-audio';
    if (/\.(zip|rar|7z|tar|gz|xz|bz2)$|\b(archive|dump|pack)\b/.test(n)) return 'file-archive';
    if (/\.(jpe?g|png|gif|webp)$/.test(n)) return 'file-image';
    if (/\.(pdf|epub|txt|md|docx?)$/.test(n)) return 'file-text';
    return 'folder';
  }
  function filtered() {
    var jobs = (st && st.jobs) ? st.jobs.slice() : [];
    var m = makeMatcher(el('qSearch') ? el('qSearch').value : '');
    var out = jobs.filter(function (j) {
      if (tab !== 'all' && groupOf(j) !== tab) return false;
      return m((j.name || '') + ' ' + (j.category || '') + ' ' + jobHash(j));
    });
    if (QSORT === 'name') out.sort(function (a, b) { return String(a.name || '').localeCompare(String(b.name || '')); });
    else if (QSORT === 'progress') out.sort(function (a, b) { return (b.pct || 0) - (a.pct || 0); });
    else if (QSORT === 'size') out.sort(function (a, b) { return (b.total_bytes || 0) - (a.total_bytes || 0); });
    else if (QSORT === 'speed') out.sort(function (a, b) { return (b.dl_speed || 0) - (a.dl_speed || 0); });
    else if (tab === 'all') out.sort(function (a, b) { return groupRank(a) - groupRank(b); });
    return out;
  }
  function cardDetailLevel() {
    var lv = String((S && S.card_detail_level) || 'balanced').toLowerCase();
    return (lv === 'minimal' || lv === 'balanced' || lv === 'detailed') ? lv : 'balanced';
  }
  function shouldShowPath(j, lv) {
    if (lv === 'minimal') return false;
    return !!(j && j.job_dir && (lv === 'detailed' || (S && S.show_saved_path_on_cards)));
  }
  function jobMetaHtml(j, pct) {
    var lv = cardDetailLevel(), isMin = lv === 'minimal', isDet = lv === 'detailed';
    var m = [];
    function add(t, strong) { m.push('<span class="m">' + (strong ? '<b>' + t + '</b>' : t) + '</span>'); }
    if (j.status === 'complete') {
      add(esc(fmtBytes(j.total_bytes || j.done_bytes)), true);
      if (j.malware_detected) {
        m.push('<span class="m malware-flag" title="' + esc(j.malware_reason || 'Malware detected') + '"><b>Malware detected</b></span>');
      } else {
        if (!isMin && j.ul_speed > 0) add('\u2191 ' + esc(fmtRate(j.ul_speed)));
        if (!isMin && j.peers) add(esc(j.peers) + (isDet && j.seeders != null ? ' peers (' + esc(j.seeders) + ' seeds)' : ' peers'));
      }
    } else if (j.status === 'error') {
      add(esc(fmtBytes(j.done_bytes)) + ' downloaded');
      if (j.malware_detected) {
        m.push('<span class="m malware-flag" title="' + esc(j.malware_reason || 'Malware detected') + '"><b>Malware detected</b></span>');
      }
    } else {
      add(j.indeterminate ? '--' : pct.toFixed(1) + '%', true);
      if (!isMin) add(esc(fmtBytes(j.done_bytes)) + ' / ' + (j.total_bytes ? esc(fmtBytes(j.total_bytes)) : '--'));
      if (j.malware_detected) {
        m.push('<span class="m malware-flag" title="' + esc(j.malware_reason || 'Malware detected') + '"><b>Malware detected</b></span>');
      } else if (j.dl_speed > 0) add('\u2193 ' + esc(fmtRate(j.dl_speed)), true);
      else if (j.ul_speed > 0) add('\u2191 ' + esc(fmtRate(j.ul_speed)));
      if (!isMin && j.status !== 'paused' && j.eta != null && j.eta >= 0 && j.eta < 604800) add('ETA ' + esc(fmtEta(j.eta)));
      if (!isMin) add(esc(j.peers || 0) + (isDet && j.seeders != null ? ' peers (' + esc(j.seeders) + ' seeds)' : ' peers'));
      if (isDet && j.dl_speed > 0 && j.ul_speed > 0) add('\u2191 ' + esc(fmtRate(j.ul_speed)));
    }
    if (!isMin && j.category && j.category !== 'Default') add(esc(j.category));
    if (j.is_webrtc) add('WebRTC');
    return m.join('');
  }
  function visibleJobNote(j) {
    if (!j || !j.note) return null;
    var n = String(j.note).trim();
    if (!n) return null;
    var lvl = String(j.note_level || '').toLowerCase();
    if (j.status === 'error' || lvl === 'err') return { text: n, cls: 'job-note' };
    if (j.is_webrtc) return { text: n, cls: 'job-note info' };
    if (j.is_checking || /^(verifying|resuming|missing file|rechecking|resolving metadata)/i.test(n)) {
      return { text: n, cls: lvl === 'warn' ? 'job-note warn' : 'job-note info' };
    }
    if (lvl === 'warn' && !/^paused\.?$/i.test(n)) return { text: n, cls: 'job-note warn' };
    return null;
  }
  function jobRowHtml(j) {
    var lv = cardDetailLevel(), isMin = lv === 'minimal';
    var pct = Math.max(0, Math.min(100, Number(j.pct || 0)));
    var stt = STATUS[j.status] || ['Queued', 'warn'];
    var paused = j.status === 'paused' || j.status === 'error';
    var pCls = (j.malware_detected || j.status === 'error') ? 'bad' : (j.status === 'paused' ? 'warn' : '');
    var toggleBtn = j.status === 'complete'
      ? '<button class="icon-btn sm" type="button" data-job="save" data-id="' + esc(j.id) + '" title="Save to device" aria-label="Save to device">' + I('download', 16) + '</button>'
      : '<button class="icon-btn sm" type="button" data-job="' + (paused ? 'resume' : 'pause') + '" data-id="' + esc(j.id) + '" title="' + (paused ? 'Resume' : 'Pause') + '" aria-label="' + (paused ? 'Resume' : 'Pause') + '">' + I(paused ? 'play' : 'pause', 16) + '</button>';
    var inspBtn = j.is_webrtc ? '' : '<button class="icon-btn sm" type="button" data-inspect="' + esc(j.id) + '" title="Transfer details" aria-label="Transfer details">' + I('sliders-horizontal', 16) + '</button>';
    var prog = (j.status === 'complete' || isMin) ? '' : '<div class="progress ' + pCls + '"><span style="width:' + pct + '%"></span></div>';
    var pathHtml = shouldShowPath(j, lv) ? '<div class="job-path" title="' + esc(j.job_dir) + '">' + esc(j.job_dir) + '</div>' : '';
    var vn = visibleJobNote(j);
    var note = vn ? '<div class="' + vn.cls + '">' + esc(vn.text) + '</div>' : '';
    var dCls = lv !== 'balanced' ? ' detail-' + lv : '';
    return '<div class="job st-' + stt[1] + dCls + (selected.has(j.id) ? ' selected' : '') + '" data-id="' + esc(j.id) + '">' +
      (j.is_webrtc ? '' : '<span class="job-check"><input type="checkbox" data-sel="' + esc(j.id) + '"' + (selected.has(j.id) ? ' checked' : '') + ' aria-label="Select transfer"></span>') +
      '<span class="job-ico">' + I(kindIcon(j), 18) + '</span>' +
      '<div class="job-info">' +
        '<div class="job-line"><span class="job-name" title="' + esc(j.name) + '">' + esc(j.name) + '</span></div>' +
        '<div class="job-meta">' + jobMetaHtml(j, pct) + '</div>' + prog + pathHtml + note +
      '</div>' +
      '<div class="job-status"><span class="pill ' + stt[1] + '">' + esc(stt[0]) + '</span></div>' +
      '<span class="job-sel-size">' + esc(j.total_bytes ? fmtBytes(j.total_bytes) : (j.done_bytes ? fmtBytes(j.done_bytes) : '--')) + '</span>' +
      '<div class="job-actions">' + toggleBtn + inspBtn +
        '<button class="icon-btn sm" type="button" data-kebab="' + esc(j.id) + '" aria-label="More actions" aria-expanded="false">' + KEBAB_SVG + '</button>' +
      '</div></div>';
  }
  var __qTapBusy = false, __qRenderPending = false;
  function __clearTapBusy() { __qTapBusy = false; if (__qRenderPending) { __qRenderPending = false; renderQueue(true); } }
  document.addEventListener('pointerdown', function (e) { if (e.target && e.target.closest && e.target.closest('#queue')) __qTapBusy = true; }, true);
  document.addEventListener('pointerup', function () { setTimeout(__clearTapBusy, 90); }, true);
  document.addEventListener('pointercancel', __clearTapBusy, true);

  function patchJobRow(rowEl, j) {
    var lv = cardDetailLevel(), isMin = lv === 'minimal';
    var pct = Math.max(0, Math.min(100, Number(j.pct || 0))), stt = STATUS[j.status] || ['Queued', 'warn'];
    var paused = j.status === 'paused' || j.status === 'error';
    var pCls = (j.malware_detected || j.status === 'error') ? 'bad' : (j.status === 'paused' ? 'warn' : '');
    var dCls = lv !== 'balanced' ? ' detail-' + lv : '';
    var on = selected.has(j.id), nextCls = 'job st-' + stt[1] + dCls + (on ? ' selected' : '');
    if (rowEl.className !== nextCls) rowEl.className = nextCls;
    var cb = rowEl.querySelector('input[data-sel]'); if (cb && cb.checked !== on) cb.checked = on;
    var nameEl = rowEl.querySelector('.job-name');
    if (nameEl && nameEl.textContent !== String(j.name || '')) { nameEl.textContent = j.name || ''; nameEl.setAttribute('title', j.name || ''); }
    var pill = rowEl.querySelector('.job-status .pill');
    if (pill) { var pC = 'pill ' + stt[1]; if (pill.className !== pC) pill.className = pC; if (pill.textContent !== stt[0]) pill.textContent = stt[0]; }
    var metaEl = rowEl.querySelector('.job-meta');
    if (metaEl) { var mh = jobMetaHtml(j, pct); if (metaEl._lastHtml !== mh) { metaEl.innerHTML = mh; metaEl._lastHtml = mh; } }
    var infoEl = rowEl.querySelector('.job-info');
    if (infoEl) {
      var progEl = infoEl.querySelector('.progress');
      if (j.status === 'complete' || isMin) { if (progEl) progEl.remove(); }
      else if (!progEl) {
        progEl = document.createElement('div'); progEl.className = ('progress ' + pCls).trim();
        var sp0 = document.createElement('span'); sp0.style.width = pct + '%'; progEl.appendChild(sp0);
        infoEl.insertBefore(progEl, infoEl.querySelector('.job-path') || infoEl.querySelector('.job-note') || null);
      } else {
        var wc = ('progress ' + pCls).trim(); if (progEl.className !== wc) progEl.className = wc;
        var sp = progEl.querySelector('span'); if (sp && sp.style.width !== pct + '%') sp.style.width = pct + '%';
      }
      var pathEl = infoEl.querySelector('.job-path');
      if (shouldShowPath(j, lv)) {
        if (!pathEl) { pathEl = document.createElement('div'); pathEl.className = 'job-path'; infoEl.insertBefore(pathEl, infoEl.querySelector('.job-note') || null); }
        if (pathEl.textContent !== String(j.job_dir)) { pathEl.textContent = j.job_dir; pathEl.setAttribute('title', j.job_dir); }
      } else if (pathEl) pathEl.remove();
      var noteEl = infoEl.querySelector('.job-note');
      var vn = visibleJobNote(j);
      if (vn) {
        if (!noteEl) { noteEl = document.createElement('div'); infoEl.appendChild(noteEl); }
        if (noteEl.className !== vn.cls) noteEl.className = vn.cls;
        if (noteEl.textContent !== vn.text) noteEl.textContent = vn.text;
      } else if (noteEl) noteEl.remove();
    }
    var sz = rowEl.querySelector('.job-sel-size');
    if (sz) { var tSz = j.total_bytes ? fmtBytes(j.total_bytes) : (j.done_bytes ? fmtBytes(j.done_bytes) : '--'); if (sz.textContent !== tSz) sz.textContent = tSz; }
    var actBtn = rowEl.querySelector('.job-actions button[data-job]');
    if (actBtn) {
      var wa = j.status === 'complete' ? 'save' : (paused ? 'resume' : 'pause');
      if (actBtn.getAttribute('data-job') !== wa) {
        var lbl = wa === 'save' ? 'Save to device' : (wa === 'resume' ? 'Resume' : 'Pause');
        actBtn.setAttribute('data-job', wa); actBtn.setAttribute('title', lbl); actBtn.setAttribute('aria-label', lbl);
        actBtn.innerHTML = I(wa === 'save' ? 'download' : (wa === 'resume' ? 'play' : 'pause'), 16);
      }
    }
  }

  function renderQueue(force) {
    if (__qTapBusy && !force) { __qRenderPending = true; return; }
    __qRenderPending = false;
    var box = el('queue'), pager = el('qPager'), all = (st && st.jobs) || [];
    document.body.classList.toggle('ws-is-empty', !all.length); document.body.classList.toggle('ws-has-items', !!all.length);
    var valid = new Set(all.map(function (j) { return j.id; }));
    selected.forEach(function (id) { if (!valid.has(id)) selected.delete(id); });
    var hasLive = all.some(function (j) { return !j.is_webrtc; });
    if (!hasLive && selecting) { selecting = false; selected.clear(); }
    var selOn = selecting && connState === 'live';
    var tb = el('queueToolbar'); if (tb) tb.classList.toggle('is-select', selOn);
    document.body.classList.toggle('is-selecting', selOn);
    var msc = el('mbSelCount'); if (msc) msc.textContent = selected.size + ' selected';
    var msz = el('mbSelZip'), msd = el('mbSelDel'), mst = el('mbSelToggleLbl');
    var selJobsPre = all.filter(function (j) { return selected.has(j.id); });
    var canZipSel = selJobsPre.some(function (j) { return (j.files && j.files.length > 0) || Number(j.done_bytes || 0) > 0; });
    if (msz) msz.disabled = selected.size === 0 || !canZipSel; if (msd) msd.disabled = selected.size === 0;
    var liveList = filtered().filter(function (j) { return !j.is_webrtc; });
    if (mst) mst.textContent = (liveList.length > 0 && selected.size >= liveList.length) ? 'Deselect all' : 'Select all';
    var smb = el('btnSelectMode');
    if (smb) { var smDis = !hasLive || connState !== 'live'; smb.classList.toggle('hidden', connState !== 'live'); smb.disabled = smDis; smb.classList.toggle('is-disabled', smDis); smb.setAttribute('aria-disabled', smDis ? 'true' : 'false'); }
    if (el('bulkN')) el('bulkN').textContent = selected.size + ' selected';
    var selJobs = all.filter(function (j) { return selected.has(j.id); });
    if (el('bPause')) el('bPause').disabled = !selJobs.some(function (j) { return groupOf(j) === 'active'; });
    if (el('bResume')) el('bResume').disabled = !selJobs.some(function (j) { return groupOf(j) === 'paused'; });
    if (el('bZip')) el('bZip').disabled = selected.size === 0 || !canZipSel;
    if (el('bRemove')) el('bRemove').disabled = selected.size === 0;
    var base = 'queue-list' + (selOn ? ' selecting' : '');
    if (!all.length) {
      pager.classList.add('hidden');
      box.className = base;
      var isMob = !!(window.KYOKO_UI && window.KYOKO_UI.isPhone && window.KYOKO_UI.isPhone());
      var emptyKey = isMob ? 'empty-mob' : 'empty-desk';
      if (box.dataset.renderKey !== emptyKey) {
        box.dataset.renderKey = emptyKey;
        box.innerHTML = isMob
          ? '<div class="empty"><div class="empty-ico-circle">' + I('inbox', 24) + '</div><h3>No active transfers</h3><p>Tap + or Search above to begin.</p></div>'
          : '<div class="empty">' + ILL_WS + '<h3>Your workstation is clear</h3><p>Add a magnet link or .torrent file, or use the search button to find public torrents.</p></div>';
      }
      return;
    }
    var list = filtered();
    if (!list.length) {
      pager.classList.add('hidden');
      box.className = base;
      if (box.dataset.renderKey !== 'empty-filter') {
        box.dataset.renderKey = 'empty-filter';
        box.innerHTML = '<div class="empty"><h3>No matching transfers</h3><p>Try another filter, or clear the search box.</p></div>';
      }
      return;
    }
    box.className = base + ' list-card';
    var pages = Math.max(1, Math.ceil(list.length / PS)); if (page > pages) page = pages;
    var slice = list.slice((page - 1) * PS, page * PS);
    var grouped = tab === 'all' && QSORT === 'queue';
    var counts = Object.create(null); list.forEach(function (j) { var g = groupKey(j); counts[g] = (counts[g] || 0) + 1; });
    function syncPager() {
      if (list.length > PS) { pager.classList.remove('hidden'); el('qInfo').textContent = 'Page ' + page + ' of ' + pages; el('qPrev').disabled = page <= 1; el('qNext').disabled = page >= pages; }
      else pager.classList.add('hidden');
    }
    var sigParts = ['D:' + cardDetailLevel() + ':' + (S && S.show_saved_path_on_cards ? '1' : '0')], lastSigG = null;
    for (var si = 0; si < slice.length; si++) {
      var sj = slice[si];
      if (grouped) { var sg = groupKey(sj); if (sg !== lastSigG) { sigParts.push('G:' + sg + ':' + counts[sg]); lastSigG = sg; } }
      sigParts.push('J:' + sj.id + ':' + (sj.is_webrtc ? '1' : '0'));
    }
    var sig = sigParts.join('|');
    if (box.dataset.renderKey === sig) {
      var prevNodes = box.querySelectorAll('.job[data-id]');
      if (prevNodes.length === slice.length) { for (var ui = 0; ui < slice.length; ui++) patchJobRow(prevNodes[ui], slice[ui]); syncPager(); return; }
    }
    box.dataset.renderKey = sig;
    var html = '', lastG = null;
    slice.forEach(function (j) {
      if (grouped) {
        var g = groupKey(j);
        if (g !== lastG) { var gl = GROUPS.filter(function (x) { return x[0] === g; })[0]; html += '<div class="group-head">' + esc(gl ? gl[1] : g) + '<span class="n">' + counts[g] + '</span></div>'; lastG = g; }
      }
      html += jobRowHtml(j);
    });
    box.innerHTML = html; syncPager();
  }

  function setSelecting(on) { __qTapBusy = false; selecting = !!on; if (!selecting) { selected.clear(); lastSelId = null; } renderQueue(true); }
  window.__kyEnterSelect = function (id) { __qTapBusy = false; selecting = true; if (id) { selected.add(id); lastSelId = id; } renderQueue(true); };
  window.__kyExitSelect = function () { if (selecting) setSelecting(false); };
  if (el('mbSelClose')) el('mbSelClose').addEventListener('click', function () { setSelecting(false); });
  if (el('mbSelZip')) el('mbSelZip').addEventListener('click', function () { if (el('bZip')) el('bZip').click(); });
  if (el('mbSelDel')) el('mbSelDel').addEventListener('click', function () { if (el('bRemove')) el('bRemove').click(); });
  if (el('mbSelToggleAll')) el('mbSelToggleAll').addEventListener('click', function () {
    __qTapBusy = false;
    var live = filtered().filter(function (j) { return !j.is_webrtc; });
    if (live.length > 0 && selected.size >= live.length) { selected.clear(); lastSelId = null; }
    else { live.forEach(function (j) { selected.add(j.id); }); }
    renderQueue(true);
  });
  function toggleJobSel(id, shift) {
    __qTapBusy = false;
    var list = filtered().filter(function (j) { return !j.is_webrtc; });
    if (shift && lastSelId) {
      var ids = list.map(function (j) { return j.id; });
      var a = ids.indexOf(lastSelId), b = ids.indexOf(id);
      if (a > -1 && b > -1) {
        var lo = Math.min(a, b), hi = Math.max(a, b);
        for (var i = lo; i <= hi; i++) selected.add(ids[i]);
        lastSelId = id; renderQueue(true); return;
      }
    }
    if (selected.has(id)) selected.delete(id); else selected.add(id);
    lastSelId = id; renderQueue(true);
  }

  /* ---------- Transfer Actions & Simplified 7-Item Kebab Menu ---------- */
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
    if (action === 'resume' && getEnginePref() === 'webtorrent') {
      toast('WebRTC mode is enabled — switch to Normal or Auto mode to resume local transfers', 'error');
      return { ok: false, webrtc_blocked: true };
    }
    __qTapBusy = false;
    var r = await act(action, Object.assign({ job_id: id }, extra || {}));
    __qTapBusy = false;
    if (r.state) apply(r.state);
    if (!r.ok && r.needs_malware_confirm && !(extra && extra.force_malware)) {
      var okMw = await dialog({
        title: 'Malware detected',
        text: (r.malware_reason || 'This transfer was flagged as potentially dangerous.') + ' Resume anyway? Only continue if you trust this source.',
        danger: true,
        confirm: 'Resume anyway'
      });
      if (!okMw) return { ok: false, cancelled: true };
      return run(action, id, Object.assign({}, extra || {}, { force_malware: true }));
    }
    if (!r.ok && r.needs_battery_confirm && !(extra && extra.force_battery)) {
      var okBat = await dialog({
        title: 'Low battery (' + r.battery_percent + '%)',
        text: 'Battery is at or below your ' + r.min_battery_percent + '% limit. Start anyway?',
        confirm: 'Start anyway'
      });
      if (!okBat) return { ok: false, cancelled: true };
      return run(action, id, Object.assign({}, extra || {}, { force_battery: true }));
    }
    if (!r.ok && r.error) toast(r.error, 'error');
    return r;
  }
  async function saveToDevice(ids, name) {
    toast('Preparing download\u2026');
    var r = await act('zip_items', { job_ids: ids, archive_name: name || 'kyoko_download.zip' });
    if (r.ok && r.url) { download(r.url, r.path, r.filename); toast('Saving ' + (r.filename || 'file'), 'success'); }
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
      var ok0 = await dialog({ title: 'Remove WebRTC item?', text: j.name, danger: true, confirm: 'Remove' });
      if (ok0) { await run('remove', id); toast('Removed', 'success'); }
      return;
    }
    var done = j && j.status === 'complete', del = !done;
    var ok = await dialog({
      title: 'Remove transfer?', text: j ? j.name : '', danger: true, confirm: 'Remove',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"' + (done ? '' : ' checked') + '><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Delete files from disk</span></label>',
      onConfirm: function (card) { var cb = card.querySelector('#rmFiles'); del = !!(cb && cb.checked); }
    });
    if (!ok) return;
    var r = await run('remove', id, { delete_files: del });
    if (r.ok) toast('Transfer removed', 'success');
  }
  function kebab(btn, id) {
    var j = jobById(id); if (!j) return;
    var h = jobHash(j), mag = jobMagnet(j);
    if (j.is_webrtc) {
      KMenu.open(btn, [
        { label: 'Send to local engine', icon: 'send-local', hidden: connState !== 'live', onClick: async function () {
          var wasWrMode = getEnginePref() === 'webtorrent';
          if (wasWrMode) {
            var sw = await act('update_settings', { settings: { torrent_engine_mode: 'normal' } });
            if (!sw || !sw.ok) { toast((sw && sw.error) || 'Could not switch to Normal engine', 'error'); return; }
            S.torrent_engine_mode = 'normal';
            if (K.settings) K.settings.torrent_engine_mode = 'normal';
            document.dispatchEvent(new CustomEvent('kyoko:engine-mode', { detail: { mode: 'normal' } }));
          }
          var r = await api('add', { text: mag || j.source || '', category: 'Default' });
          if (r.ok) {
            await run('remove', id);
            toast(wasWrMode ? 'Moved to local engine · Switched to Normal mode' : 'Moved to local engine queue', 'success');
            poll();
          } else {
            toast((r && r.error) || 'Could not send to local engine', 'error');
          }
        } },
        { label: 'Copy magnet', icon: 'torrent', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
        { label: 'Share QR', icon: 'qr-code', hidden: !mag && !h, onClick: function () { openQrModal(j.name, mag, h); } },
        { sep: true },
        { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
      ]);
      return;
    }
    var hasDiskFiles = !j.files_missing && (j.status === 'complete' || (j.files && j.files.length));
    var canSave = S.show_save_to_device_btn !== 'never' && hasDiskFiles;
    KMenu.open(btn, [
      { label: 'Transfer details', icon: 'sliders-horizontal', onClick: function () { openInspector(id); } },
      { label: 'Open folder', icon: 'folder', hidden: !!(K.inColab), onClick: function () { openFolder(id); } },
      { label: 'Save to device', icon: 'download', hidden: !canSave, onClick: function () { saveToDevice([id], 'kyoko_' + id + '.zip'); } },
      { label: j.status === 'seeding' ? 'Stop seeding' : 'Start seeding', icon: j.status === 'seeding' ? 'pause' : 'sprout', hidden: !(j.status === 'complete' || j.status === 'seeding'), onClick: async function () { var rs = await run('toggle_job_seed', id, { enable: j.status !== 'seeding' }); if (rs.ok) toast(rs.seeding ? (rs.hours ? 'Seeding for ' + rs.hours + 'h' : 'Seeding started') : 'Seeding stopped', 'success'); } },
      { sep: true },
      { label: 'Copy magnet', icon: 'torrent', hidden: !mag, onClick: function () { copyText(mag).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); } },
      { label: 'Rename', icon: 'edit', onClick: async function () { var n = await promptDialog({ title: 'Rename transfer', label: 'Name', value: j.name, maxlength: 180 }); if (n) { var r = await run('rename', id, { name: n }); if (r.ok) toast('Renamed', 'success'); } } },
      { sep: true },
      { label: 'Remove', icon: 'trash-2', danger: true, onClick: function () { removeJob(id); } }
    ]);
  }
