
  /* ---------- One-Liner Composer (reads Sequential/Paused/WebRTC defaults from Settings) ---------- */
  var MAX_TORRENT_BYTES = 10 * 1024 * 1024;
  function addWebRtcItems(text) {
    var parts = String(text || '').split(/[\r\n]+/).map(function (s) { return s.trim(); }).filter(Boolean);
    if (!parts.length) return { ok: false, error: 'Nothing to add' };
    var wr = loadWr();
    parts.forEach(function (p) {
      var m = p.match(/dn=([^&]+)/i), h = extractInfoHash(p);
      var nm = m ? safeDecode(m[1].replace(/\+/g, ' ')) : (h ? ('Torrent ' + h.slice(0, 12)) : p.slice(0, 64));
      var mag = /^magnet:/i.test(p) ? p : buildMagnet(h, nm);
      wr.unshift({ id: 'wr_' + _randId(10), name: nm, status: S.start_paused ? 'paused' : 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: 0, dl_speed: 0, ul_speed: 0, peers: 0, seeders: 0, is_webrtc: true, source: p, info_hash: h, magnet: mag });
    });
    saveWr(wr); announceActiveWr(wr);
    if (connState === 'offline') enterWebRtcFallback(); else poll();
    toast('Queued ' + parts.length + ' item(s) in WebRTC Hub', 'success');
    return { ok: true, added: parts.length };
  }
  async function addText(text, extra) {
    var pref = getEnginePref(), useWr = (pref === 'webtorrent');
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
    var oversized = files.filter(function (f) { return Number(f.size || 0) > MAX_TORRENT_BYTES; });
    if (oversized.length) { toast('Skipped .torrent file(s) over 10 MB', 'error'); }
    files = files.filter(function (f) { return Number(f.size || 0) <= MAX_TORRENT_BYTES; });
    if (!files.length) return;
    if (connState === 'offline' || getEnginePref() === 'webtorrent') {
      var wr = loadWr();
      files.forEach(function (f) {
        var wrItem = { id: 'wr_' + _randId(10), name: f.name, status: 'webrtc', category: 'WebRTC', pct: 0, done_bytes: 0, total_bytes: f.size, dl_speed: 0, ul_speed: 0, peers: 0, seeders: 0, is_webrtc: true, note: 'Starting WebRTC\u2026' };
        wr.unshift(wrItem);
        if (window.KyokoWebRTC && typeof window.KyokoWebRTC.addTorrentFile === 'function') {
          window.KyokoWebRTC.addTorrentFile(f, wrItem, _persistWrUpdate);
        }
      });
      saveWr(wr); if (connState === 'offline') enterWebRtcFallback(); else poll();
      toast('Queued ' + files.length + ' .torrent file(s) in WebRTC Hub', 'success'); return;
    }
    var ups = [];
    for (var i = 0; i < files.length; i++) {
      var b64 = await new Promise(function (res) { var fr = new FileReader(); fr.onerror = function () { res(''); }; fr.onload = function () { res(String(fr.result || '').split(',')[1] || ''); }; fr.readAsDataURL(files[i]); });
      if (b64) ups.push({ name: files[i].name, b64: b64 });
    }
    if (!ups.length) { toast('Could not read .torrent file(s)', 'error'); return; }
    var r = await api('add', { files: ups, category: 'Default', start_paused: !!S.start_paused });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- Tabbed Inspect Slide-Over Drawer (Hosts the 8 Relocated Power Actions) ---------- */
  var inspId = null, inspSeq = 0, inspFiles = [], inspInitSel = {}, inspTr = [], inspTab = 'overview', inspData = null, inspScan = null;
  var inspScanMap = Object.create(null), inspScanOpen = Object.create(null), inspScanPoll = null;
  function _scanBadgeInfo(sr) {
    var risk = String((sr && sr.risk) || 'clean').toLowerCase();
    if (risk === 'high') return { cls: 'bad', card: 'is-high', lbl: 'High risk', bar: 'high' };
    if (risk === 'medium') return { cls: 'warn', card: 'is-warn', lbl: 'Caution', bar: 'medium' };
    if (risk === 'low') return { cls: 'info', card: 'is-warn', lbl: 'Minor notes', bar: '' };
    return { cls: 'success', card: 'is-clean', lbl: 'Clean', bar: '' };
  }
  function _catSvg(cat) {
    var c = String(cat || '').toLowerCase();
    if (c === 'archive') return I('file-archive', 12);
    if (c === 'reputation') return I('globe', 12);
    if (c === 'antivirus') return I('shield-alert', 12);
    if (c === 'magic' || c === 'content' || c === 'entropy') return I('fingerprint', 12);
    if (c === 'bait') return I('triangle-alert', 12);
    return I('file-text', 12);
  }
  function _renderScanBlock(id) {
    var entry = inspScanMap[id];
    if (!entry) return '';
    if (entry.status === 'running') {
      var secs = Math.max(0, Math.round((Date.now() - (entry.startedAt || Date.now())) / 1000));
      return '<div class="insp-scan-pulse" data-scan-running="' + esc(id) + '">' +
        '<div class="insp-scan-pulse-row">' +
          '<div class="insp-radar" aria-hidden="true">' +
            '<span class="insp-radar-ring"></span>' +
            '<svg class="insp-radar-sweep" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9" opacity="0.22"/><path d="M12 3a9 9 0 0 1 9 9"/><circle cx="12" cy="12" r="2.2" fill="currentColor" stroke="none"/></svg>' +
          '</div>' +
          '<div style="min-width:0;flex:1">' +
            '<div style="font-size:13.5px;font-weight:600;color:var(--ink-primary)">Inspecting files offline</div>' +
            '<div class="text-muted" style="font-size:12px;margin-top:2px">Checking signatures, archives &amp; heuristics \u00b7 <span id="iScanElapsed" class="mono">' + secs + 's</span></div>' +
          '</div>' +
        '</div>' +
        '<div class="insp-scan-bar" aria-hidden="true"><div class="insp-scan-bar-indet"></div></div>' +
      '</div>';
    }
    var sr = entry.result;
    if (!sr || !sr.ok) {
      return '<div class="insp-scan-card is-high"><div class="insp-scan-head"><span class="insp-scan-verdict is-high">' + I('shield-alert', 16) + '<span>Scan failed</span></span><span class="badge bad">Error</span></div>' +
        '<div class="insp-scan-summary">' + esc((sr && sr.error) || 'Could not scan files.') + '</div></div>';
    }
    var bi = _scanBadgeInfo(sr);
    var score = Math.max(0, Math.min(100, Number(sr.risk_score != null ? sr.risk_score : (sr.safe ? 100 : 40))));
    var ringCls = score >= 85 ? 'is-clean' : (score >= 60 ? 'is-warn' : 'is-high');
    var barCls = score >= 85 ? '' : (score >= 60 ? 'medium' : 'high');
    var verdictIco = bi.card === 'is-high' ? 'shield-alert' : (bi.card === 'is-warn' ? 'triangle-alert' : 'shield-check');
    var lvlRaw = String(sr.protection_level || 'normal').toLowerCase();
    var lvlLbl = lvlRaw === 'off' ? 'Off' : (lvlRaw === 'strict' ? 'Strict' : 'Normal');
    var durTxt = sr.duration_ms != null ? (Number(sr.duration_ms) >= 1000 ? (Number(sr.duration_ms) / 1000).toFixed(1) + 's' : Number(sr.duration_ms) + 'ms') : '--';
    var engines = Array.isArray(sr.engines_used) && sr.engines_used.length ? sr.engines_used : ['Offline Deep Scan'];
    var checks = Array.isArray(sr.checks_run) ? sr.checks_run : [];
    var finds = Array.isArray(sr.findings) ? sr.findings : [];
    var totalFinds = Number(sr.total_findings != null ? sr.total_findings : finds.length);
    var summaryTxt = sr.summary || (sr.safe ? 'No threats found across ' + (sr.files_scanned || 0) + ' file(s).' : totalFinds + ' finding(s) require review.');
    var isOpen = !!inspScanOpen[id];
    var r = 25, circ = 2 * Math.PI * r, dashOff = (circ * (1 - score / 100)).toFixed(2);
    var findsHtml = finds.length
      ? '<div><div class="insp-sec-sub">' + I('shield-alert', 12) + '<span>Findings (' + totalFinds + ')</span></div>' +
        '<div class="insp-find-table-wrap"><table class="insp-find-table"><thead><tr><th>Severity</th><th>File &amp; Type</th><th>Details</th></tr></thead><tbody>' +
        finds.map(function (x) {
          var sev = String((x && x.severity) || 'medium').toLowerCase();
          var pill = sev === 'high' ? 'bad' : (sev === 'medium' ? 'warn' : 'info');
          var cat = x && x.category ? '<div class="insp-find-cat">' + _catSvg(x.category) + '<span>' + esc(x.category) + '</span></div>' : '';
          return '<tr><td><span class="badge ' + pill + '">' + esc(sev) + '</span></td>' +
            '<td><div class="insp-find-file" title="' + esc((x && x.file) || 'item') + '">' + esc((x && x.file) || 'item') + '</div>' + cat + '</td>' +
            '<td>' + esc((x && x.reason) || '') + '</td></tr>';
        }).join('') +
        '</tbody></table></div></div>'
      : '<div class="insp-clean-box">' + I('circle-check', 16) + '<span>All offline checks passed with no suspicious indicators detected.</span></div>';
    var truncHtml = sr.truncated ? '<div class="insp-trunc-note">' + I('triangle-alert', 14) + '<span>Scan stopped at the safety limit (10,000 files or 45s budget). Showing ' + (sr.files_scanned || 0) + ' scanned file(s)' + (totalFinds > finds.length ? ' and ' + finds.length + ' of ' + totalFinds + ' findings.' : '.') + '</span></div>' : '';
    var checksHtml = checks.length ? '<div><div class="insp-sec-sub">' + I('list-checks', 12) + '<span>Verification Layers</span></div><div class="insp-chip-row">' + checks.map(function (c) { return '<span class="insp-chip">' + I('check', 11) + '<span>' + esc(c) + '</span></span>'; }).join('') + '</div></div>' : '';
    var hashBlock = '';
    if (sr.sha256 || sr.sha512) {
      hashBlock = '<div><div class="insp-sec-sub">' + I('fingerprint', 12) + '<span>Cryptographic Digests</span></div><div class="insp-hash-table">' +
        (sr.sha256 ? '<div class="insp-hash-row"><span class="insp-hash-tag">SHA-256</span><span class="insp-hash-val" title="' + esc(sr.sha256) + '">' + esc(sr.sha256) + '</span><button class="icon-btn sm" type="button" data-copy="' + esc(sr.sha256) + '" title="Copy SHA-256" aria-label="Copy SHA-256">' + I('copy', 13) + '</button></div>' : '') +
        (sr.sha512 ? '<div class="insp-hash-row"><span class="insp-hash-tag">SHA-512</span><span class="insp-hash-val" title="' + esc(sr.sha512) + '">' + esc(sr.sha512) + '</span><button class="icon-btn sm" type="button" data-copy="' + esc(sr.sha512) + '" title="Copy SHA-512" aria-label="Copy SHA-512">' + I('copy', 13) + '</button></div>' : '') +
        '</div></div>';
    }
    return '<div class="insp-scan-fade"><div class="insp-scan-card ' + bi.card + '">' +
      '<div class="insp-scan-hero">' +
        '<div class="insp-score-ring-wrap" aria-label="Safety score ' + score + ' out of 100">' +
          '<svg class="insp-score-ring" viewBox="0 0 62 62">' +
            '<circle class="insp-score-track" cx="31" cy="31" r="' + r + '"/>' +
            '<circle class="insp-score-arc ' + ringCls + '" cx="31" cy="31" r="' + r + '" stroke-dasharray="' + circ.toFixed(2) + '" stroke-dashoffset="' + dashOff + '"/>' +
          '</svg>' +
          '<div class="insp-score-num"><strong>' + score + '</strong><small>/100</small></div>' +
        '</div>' +
        '<div class="insp-scan-hero-body">' +
          '<div class="insp-scan-head"><span class="insp-scan-verdict ' + ringCls + '">' + I(verdictIco, 16) + '<span>' + esc(bi.lbl) + '</span></span><span class="badge ' + bi.cls + '">' + esc(lvlLbl) + '</span></div>' +
          '<div class="insp-scan-summary">' + esc(summaryTxt) + '</div>' +
        '</div>' +
      '</div>' +
      '<div class="insp-scan-metrics">' +
        '<div class="insp-metric-cell"><span class="insp-metric-lbl">' + I('files', 11) + 'Files</span><span class="insp-metric-val">' + (sr.files_scanned || 0) + ' scanned</span></div>' +
        '<div class="insp-metric-cell"><span class="insp-metric-lbl">' + I('hourglass', 11) + 'Duration</span><span class="insp-metric-val mono">' + esc(durTxt) + '</span></div>' +
        '<div class="insp-metric-cell"><span class="insp-metric-lbl">' + I('shield', 11) + 'Engines</span><span class="insp-metric-val" title="' + esc(engines.join(', ')) + '">' + esc(engines.join(', ')) + '</span></div>' +
        '<div class="insp-metric-cell"><span class="insp-metric-lbl">' + I('activity', 11) + 'Findings</span><span class="insp-metric-val">' + totalFinds + (totalFinds === 1 ? ' item' : ' items') + '</span></div>' +
      '</div>' +
      '<button type="button" class="insp-analysis-toggle" data-scan-toggle="' + esc(id) + '" aria-expanded="' + (isOpen ? 'true' : 'false') + '"><span class="insp-analysis-toggle-l">' + I('scan-search', 14) + '<span>Detailed analysis (' + totalFinds + ')</span></span><span class="insp-analysis-chev">' + I('chevron-down', 15) + '</span></button>' +
      '<div class="insp-analysis-wrap' + (isOpen ? ' is-open' : '') + '" data-scan-panel="' + esc(id) + '"><div class="insp-analysis-inner"><div class="insp-analysis-pad">' +
      '<div class="insp-risk-meter"><div class="insp-scan-head" style="font-size:12px"><span class="text-muted">Safety score (100 = clean)</span><span class="mono">' + score + ' / 100</span></div><div class="insp-risk-track"><div class="insp-risk-fill ' + barCls + '" style="transform:scaleX(' + (score / 100).toFixed(3) + ')"></div></div></div>' +
      truncHtml + checksHtml + findsHtml + hashBlock +
      '</div></div></div></div></div>';
  }
  function _paintScanOut(id) {
    if (inspId !== id || inspTab !== 'actions') return;
    var out = el('iScanOut');
    var entry = inspScanMap[id];
    var running = !!(entry && entry.status === 'running');
    if (out) {
      var runningNode = out.querySelector('[data-scan-running="' + String(id).replace(/"/g, '\\"') + '"]');
      if (running && runningNode) {
        var elap = el('iScanElapsed');
        if (elap) elap.textContent = Math.max(0, Math.round((Date.now() - (entry.startedAt || Date.now())) / 1000)) + 's';
      } else {
        out.innerHTML = _renderScanBlock(id);
      }
    }
    var sBtn = el('insp') && el('insp').querySelector('[data-i="scan"]');
    if (sBtn) { sBtn.disabled = running; sBtn.classList.toggle('is-busy', running); var sp = sBtn.querySelector('span'); if (sp) sp.textContent = running ? 'Scanning\u2026' : 'Run scan'; }
  }
  function _ensureScanPoller() {
    if (inspScanPoll) return;
    inspScanPoll = setInterval(async function () {
      var activeIds = Object.keys(inspScanMap).filter(function (k) { return inspScanMap[k] && inspScanMap[k].status === 'running'; });
      if (!activeIds.length) { clearInterval(inspScanPoll); inspScanPoll = null; return; }
      for (var i = 0; i < activeIds.length; i++) {
        var sid = activeIds[i];
        try {
          var stRes = await act('get_scan_status', { job_id: sid });
          if (stRes && stRes.ok && (stRes.status === 'done' || stRes.status === 'error')) {
            inspScanMap[sid] = { status: stRes.status, result: stRes.result, startedAt: inspScanMap[sid].startedAt };
            if (sid === inspId) inspScan = stRes.result;
            _paintScanOut(sid);
          } else if (inspId === sid) {
            _paintScanOut(sid);
          }
        } catch (e) {}
      }
    }, 900);
  }
  async function _syncScanStatusForJob(id) {
    try {
      var stRes = await act('get_scan_status', { job_id: id });
      if (stRes && stRes.ok && stRes.status && stRes.status !== 'idle') {
        inspScanMap[id] = { status: stRes.status, result: stRes.result, startedAt: (stRes.started_at ? stRes.started_at * 1000 : Date.now()) };
        if (stRes.status === 'running') _ensureScanPoller();
        if (stRes.result && id === inspId) inspScan = stRes.result;
        _paintScanOut(id);
      }
    } catch (e) {}
  }
  function isPhoneInsp() { return !!(window.matchMedia && window.matchMedia('(max-width: 899px)').matches); }
  function syncInspHead() {
    var head = el('insp') && el('insp').querySelector('.drawer-head'); if (!head) return;
    var titleEl = head.querySelector('.drawer-title span');
    var backBtn = el('inspBackBtn');
    var mob = isPhoneInsp(), isSub = mob && inspTab !== 'menu';
    if (isSub && !backBtn) {
      backBtn = document.createElement('button'); backBtn.type = 'button'; backBtn.id = 'inspBackBtn';
      backBtn.className = 'icon-btn insp-back-btn'; backBtn.setAttribute('data-iback', '1'); backBtn.setAttribute('aria-label', 'Back');
      backBtn.innerHTML = I('arrow-left', 18); head.insertBefore(backBtn, head.firstChild);
    } else if (!isSub && backBtn) backBtn.remove();
    var subNames = { overview: 'Overview', files: 'Files (' + inspFiles.length + ')', trackers: 'Peers & Trackers', actions: 'Actions & Safety' };
    if (titleEl) titleEl.textContent = isSub ? (subNames[inspTab] || 'Transfer details') : ((inspData && inspData.name) || 'Transfer details');
  }
  async function openInspector(id) {
    var d = el('insp'), seq = ++inspSeq;
    inspId = id; inspTab = isPhoneInsp() ? 'menu' : 'overview'; inspScan = (inspScanMap[id] && inspScanMap[id].result) || null; inspInitSel = {};
    if (d && isPhoneInsp()) {
      d.setAttribute('data-insp-mode', 'menu');
      if (window.KYOKO_UI && KYOKO_UI.attachInspectSheet) KYOKO_UI.attachInspectSheet(d, function () { closeDrawers(false); });
    }
    showDrawer('insp', 'Transfer details', skelHtml());
    _syncScanStatusForJob(id);
    var r = await act('get_details', { job_id: id });
    if (seq !== inspSeq || inspId !== id) return;
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    inspData = r; inspFiles = r.files || []; inspTr = r.trackers || [];
    inspFiles.forEach(function (f) { inspInitSel[String(f.index)] = !!f.selected; });
    renderInspBody();
  }
  window.openInspect = openInspector;

  function renderInspBody() {
    var r = inspData || {}, j = jobById(inspId) || {}, mob = isPhoneInsp();
    var h = jobHash(j) || r.info_hash || '', mag = jobMagnet(j) || r.magnet || '', dir = r.job_dir || j.job_dir || '';
    syncInspHead();
    var inspEl = el('insp');
    if (inspEl && mob) inspEl.setAttribute('data-insp-mode', inspTab === 'menu' ? 'menu' : 'detail');
    var tabDefs = [['overview', 'Overview', 'info'], ['files', 'Files (' + inspFiles.length + ')', 'folder'], ['trackers', 'Peers & Trackers', 'radio-tower'], ['actions', 'Actions & Safety', 'sliders-horizontal']];
    var tabs = mob ? '' : ('<div class="insp-tabs">' + tabDefs.map(function (t) {
      return '<button type="button" class="insp-tab' + (inspTab === t[0] ? ' active' : '') + '" data-itab="' + t[0] + '">' + t[1] + '</button>';
    }).join('') + '</div>');
    var content = '';
    if (mob && inspTab === 'menu') {
      content = '<div class="insp-menu-list">' + tabDefs.map(function (t) {
        return '<button type="button" class="insp-menu-row" data-itab="' + t[0] + '">' +
          '<span class="insp-menu-ico">' + I(t[2], 19) + '</span>' +
          '<span class="insp-menu-lbl">' + t[1] + '</span>' +
          '<span class="insp-menu-chev">' + I('chevron-right', 16) + '</span></button>';
      }).join('') + '</div>';
    } else if (inspTab === 'overview') {
      var stLabel = (STATUS[j.status || r.status] && STATUS[j.status || r.status][0]) || j.status || r.status || 'Queued';
      var topCards = mob
        ? '<div class="insp-stats-grid">' +
            '<div class="insp-stat"><div class="insp-stat-k">Status</div><div class="insp-stat-v">' + esc(stLabel) + '</div><div class="insp-stat-s">' + esc(j.category || 'Default') + '</div></div>' +
            '<div class="insp-stat"><div class="insp-stat-k">Progress</div><div class="insp-stat-v mono">' + Number(j.pct || 0).toFixed(1) + '%</div><div class="insp-stat-s mono">' + fmtBytes(j.done_bytes) + ' / ' + fmtBytes(j.total_bytes) + '</div></div>' +
            '<div class="insp-stat"><div class="insp-stat-k">Speed</div><div class="insp-stat-v mono">\u2193 ' + fmtRate(j.dl_speed) + '</div><div class="insp-stat-s mono">\u2191 ' + fmtRate(j.ul_speed) + '</div></div>' +
            '<div class="insp-stat"><div class="insp-stat-k">Peers</div><div class="insp-stat-v mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + '</div><div class="insp-stat-s">ETA ' + fmtEta(j.eta) + '</div></div>' +
          '</div>'
        : '<div class="insp-row"><span>Status</span><span class="badge">' + esc(stLabel) + '</span></div>' +
          '<div class="insp-row"><span>Size &amp; progress</span><span class="mono">' + fmtBytes(j.done_bytes) + ' / ' + fmtBytes(j.total_bytes) + ' (' + Number(j.pct || 0).toFixed(1) + '%)</span></div>' +
          '<div class="insp-row"><span>Speed</span><span class="mono">\u2193 ' + fmtRate(j.dl_speed) + ' \u00b7 \u2191 ' + fmtRate(j.ul_speed) + '</span></div>' +
          '<div class="insp-row"><span>Seeders / peers</span><span class="mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + ' \u00b7 ETA ' + fmtEta(j.eta) + '</span></div>';
      content = topCards + '<div class="insp-pane">' +
        '<div class="insp-row"><span>Folder</span><span class="insp-val-wrap"><span class="mono insp-val-trunc" title="' + esc(dir) + '">' + esc(dir || '--') + '</span>' +
          (dir ? '<button class="icon-btn sm" type="button" data-copy="' + esc(dir) + '" title="Copy folder path" aria-label="Copy folder path">' + I('copy', 14) + '</button>' : '') + '</span></div>' +
        (h ? '<div class="insp-row"><span>Infohash</span><span class="insp-val-wrap"><span class="mono insp-val-trunc" title="' + esc(h) + '">' + esc(h) + '</span><button class="icon-btn sm" type="button" data-copy="' + esc(h) + '" title="Copy Infohash" aria-label="Copy Infohash">' + I('hash', 14) + '</button></span></div>' : '') +
        '</div><div class="insp-btn-grid">' +
        ((mob && (j.status === 'complete' || j.status === 'seeding')) ? '<button class="btn' + (j.status === 'seeding' ? '' : ' primary') + '" data-i="seed" type="button">' + I(j.status === 'seeding' ? 'pause' : 'sprout', 15) + '<span>' + (j.status === 'seeding' ? 'Stop seeding' : 'Start seeding') + '</span></button>' : '') +
        '<button class="btn" data-i="save" type="button">' + I('download', 15) + '<span>Save to device</span></button>' +
        ((K.inColab) ? '' : '<button class="btn" data-i="folder" type="button">' + I('folder', 15) + '<span>Open folder</span></button>') +
        (mag || h ? '<button class="btn" data-i="qr" type="button">' + I('qr-code', 15) + '<span>Share QR</span></button>' : '') +
        (!mob && mag ? '<button class="btn" type="button" data-copy="' + esc(mag) + '">' + I('torrent', 15) + '<span>Copy magnet</span></button>' : '') + '</div>';
    } else if (inspTab === 'files') {
      content = '<div class="insp-pane"><div class="search-field block" id="iFSearch"><span class="search-ico">' + I('search', 15) + '</span><input type="text" placeholder="Filter files" aria-label="Filter files"><button type="button" class="search-clear-btn clear" aria-label="Clear">' + I('x', 15) + '</button></div>' +
        '<div id="iFiles" style="max-height:340px;overflow-y:auto"></div>' +
        '<div class="insp-files-bar" id="iFilesBar" hidden><button class="btn primary" data-i="apply" id="iBtnApply" type="button" hidden>' + I('check', 15) + '<span>Apply</span></button><button class="btn" data-i="all" id="iBtnAll" type="button" hidden>' + I('check-all', 15) + '<span>Select all</span></button><button class="btn" data-i="none" id="iBtnNone" type="button" hidden>' + I('circle-x', 15) + '<span>Clear</span></button><button class="btn" data-i="zipsel" id="iBtnZip" type="button" hidden>' + I('file-archive', 15) + '<span>Zip selected</span></button></div></div>';
    } else if (inspTab === 'trackers') {
      content = '<div class="insp-pane insp-tr-stack' + (inspTr.length ? ' has-tr' : '') + '"><div class="insp-row insp-swarm-row"><span>Swarm</span><span class="mono">' + (j.seeders || 0) + ' seeders \u00b7 ' + (j.peers || 0) + ' peers \u00b7 ' + inspTr.length + ' trackers</span></div>' +
        '<div id="iTr" style="max-height:240px;overflow-y:auto"></div>' +
        '<div class="field" style="padding-top:10px;border-top:1px solid var(--border-hairline)"><textarea id="iAddTr" class="input mono" rows="2" placeholder="Tracker URLs, one per line"></textarea><button class="btn" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 15) + '<span>Add trackers</span></button></div></div>';
    } else {
      var scanEntry = inspScanMap[inspId];
      var scanRunning = !!(scanEntry && scanEntry.status === 'running');
      var scanHtml = _renderScanBlock(inspId);
      var advMode = false;
      try { advMode = localStorage.getItem('kyoko-settings-mode') === 'advanced'; } catch (e) {}
      var stLow = String(j.status || '').toLowerCase();
      var isFinished = stLow === 'complete' || stLow === 'completed' || stLow === 'uploaded' || stLow === 'removed';
      var isSeeding = stLow === 'seeding';
      var isSeedJob = String(j.id || '').indexOf('seed:') === 0;
      var isChecking = !!(j.is_checking || stLow === 'checking' || stLow === 'verifying' || stLow === 'resolving' || /^(verifying|rechecking)/i.test(String(j.note || '')));
      var activeQ = (st && Array.isArray(st.jobs) ? st.jobs : []).filter(function (x) {
        var xs = String((x && x.status) || '').toLowerCase();
        return xs !== 'complete' && xs !== 'completed' && xs !== 'seeding' && xs !== 'uploaded' && xs !== 'removed';
      });
      var qIdx = activeQ.findIndex(function (x) { return x && x.id === j.id; });
      var canMoveUp = !isChecking && !isSeedJob && qIdx > 0;
      var canMoveDown = !isChecking && !isSeedJob && qIdx >= 0 && qIdx < activeQ.length - 1;
      var canForceStart = !isFinished && !isSeeding && !isChecking && !isSeedJob;
      var canRecheck = !isChecking;
      var canReannounce = !isChecking && (isSeeding || stLow === 'downloading' || stLow === 'active' || stLow === 'metadata');
      var canSuperSeed = isSeeding;
      var advControlsHtml = advMode
        ? '<div class="insp-act-card" data-adv-controls="true"><div class="row-title">Advanced engine controls</div><div class="row-desc">libtorrent tracker reannounce, super-seeding, and live DHT/UPnP status.</div>' +
          '<div class="insp-act-grid"><button class="btn" data-i="reannounce" type="button"' + (canReannounce ? '' : ' disabled') + '>' + I('force-restart', 15) + '<span>Force reannounce</span></button><button class="btn" data-i="super_seed" type="button"' + (canSuperSeed ? '' : ' disabled') + '>' + I('share-2', 15) + '<span>' + (j.super_seeding ? 'Super-seed: ON' : 'Super-seed: OFF') + '</span></button></div>' +
          '<div class="insp-act-grid single"><button class="btn" data-i="eng_stats" type="button">' + I('activity', 15) + '<span>Engine &amp; DHT status</span></button></div>' +
          '<div id="iEngOut" class="text-muted" style="font-size:12px;margin-top:4px"></div></div>'
        : '';
      content = '<div class="insp-pane stack" style="gap:12px">' +
        '<div class="insp-act-card"><div class="row-title">Queue order</div><div class="row-desc">Adjust priority in the active download queue.</div><div class="insp-act-grid"><button class="btn" data-i="move_up" type="button"' + (canMoveUp ? '' : ' disabled') + '>' + I('arrow-up', 15) + '<span>Move up</span></button><button class="btn" data-i="move_down" type="button"' + (canMoveDown ? '' : ' disabled') + '>' + I('arrow-down', 15) + '<span>Move down</span></button></div></div>' +
        '<div class="insp-act-card"><div class="row-title">Engine override</div><div class="row-desc">Bypass queue limits or re-verify downloaded pieces.</div><div class="insp-act-grid"><button class="btn" data-i="force_start" type="button"' + (canForceStart ? '' : ' disabled') + '>' + I('force-start', 15) + '<span>Force start</span></button><button class="btn" data-i="recheck" type="button"' + (canRecheck ? '' : ' disabled') + '>' + I('refresh-cw', 15) + '<span>' + (isChecking ? 'Rechecking\u2026' : 'Recheck') + '</span></button></div></div>' +
        '<div class="insp-act-card"><div class="row-title">Safety scan (Offline + SHA-256/512)</div><div class="row-desc">Inspect up to 10,000 files for disguised binaries, macros, PDF exploits, APK risks, scripts, and zip bombs.</div><div class="insp-act-grid single"><button class="btn primary' + (scanRunning ? ' is-busy' : '') + '" data-i="scan" type="button"' + (scanRunning ? ' disabled' : '') + '>' + I('scan-search', 15) + '<span>' + (scanRunning ? 'Scanning\u2026' : 'Run scan') + '</span></button></div></div>' +
        advControlsHtml +
        '<div id="iScanOut" class="stack" style="gap:8px">' + scanHtml + '</div></div>';
    }
    var bodyEl = el('insp').querySelector('.drawer-body');
    bodyEl.innerHTML = tabs + content;
    if (mob) { bodyEl.scrollTop = 0; bodyEl.classList.remove('insp-sub-enter'); void bodyEl.offsetWidth; bodyEl.classList.add('insp-sub-enter'); }
    if (inspTab === 'files') { bindSearch(el('iFSearch'), renderFiles, 120); renderFiles(); }
    if (inspTab === 'trackers') renderTr();
  }
  function syncFilesBar() {
    var bar = el('iFilesBar'); if (!bar) return;
    var boxes = $$('.fsel', el('insp')), total = boxes.length, checked = 0, readyChecked = 0, dirty = false;
    boxes.forEach(function (b) {
      if (b.checked) {
        checked++;
        if (b.getAttribute('data-path')) readyChecked++;
      }
      if (!!b.checked !== !!inspInitSel[String(b.value)]) dirty = true;
    });
    var bApply = el('iBtnApply'), bAll = el('iBtnAll'), bNone = el('iBtnNone'), bZip = el('iBtnZip');
    if (bApply) bApply.hidden = !(dirty && checked > 0);
    if (bAll) bAll.hidden = !(total > 0 && checked < total);
    if (bNone) bNone.hidden = !(checked > 0);
    if (bZip) {
      bZip.disabled = readyChecked === 0;
      bZip.hidden = !(readyChecked > 0);
    }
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
    if (a === 'seed') { var rs = await run('toggle_job_seed', id, { enable: j.status !== 'seeding' }); if (rs.ok) { toast(rs.seeding ? (rs.hours ? 'Seeding for ' + rs.hours + 'h' : 'Seeding started') : 'Seeding stopped', 'success'); if (jobById(id)) renderInspBody(); else closeDrawers(); } return; }
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'folder') return openFolder(id);
    if (a === 'qr') return openQrModal(j.name || 'Transfer', jobMagnet(j), jobHash(j));
    if (a === 'move_up') { var ru = await run('move_job', id, { direction: 'up' }); if (ru.ok) toast('Moved up', 'success'); return; }
    if (a === 'move_down') { var rd = await run('move_job', id, { direction: 'down' }); if (rd.ok) toast('Moved down', 'success'); return; }
    if (a === 'force_start') { var rf = await run('force_start', id); if (rf.ok) toast('Force start requested', 'success'); return; }
    if (a === 'recheck') { var rc = await run('recheck', id); if (rc.ok) toast('Recheck started', 'success'); return; }
    if (a === 'reannounce') { var ra = await run('force_reannounce', id); toast(ra.ok ? 'Reannounce sent to trackers' : (ra.error || 'Unavailable'), ra.ok ? 'success' : 'error'); return; }
    if (a === 'super_seed') { var ss = await run('toggle_super_seeding', id); if (ss.ok) { toast('Super-seeding ' + (ss.super_seeding ? 'ON' : 'OFF'), 'success'); renderInspBody(); } else toast(ss.error || 'Unavailable', 'error'); return; }
    if (a === 'eng_stats') { var es = await act('engine_stats', {}); var o = el('iEngOut'); if (es.ok && es.stats && o) { var st = es.stats; o.textContent = 'Engine: ' + (st.engine || 'aria2') + (st.dht_nodes != null ? ' · DHT nodes: ' + st.dht_nodes : '') + (st.has_incoming_connections != null ? ' · Incoming: ' + (st.has_incoming_connections ? 'Open' : 'Firewalled') : ''); } return; }
    if (a === 'scan') {
      inspScanMap[id] = { status: 'running', startedAt: Date.now(), result: null };
      inspTab = 'actions';
      _paintScanOut(id);
      var sr = await act('start_scan', { job_id: id });
      if (!sr || !sr.ok) {
        inspScanMap[id] = { status: 'error', startedAt: Date.now(), result: sr || { ok: false, error: 'Could not start scan' } };
        _paintScanOut(id);
        toast((sr && sr.error) || 'Scan failed to start', 'error');
        return;
      }
      _ensureScanPoller();
      return;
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
      var zBtn = el('iBtnZip');
      var prevZipHtml = zBtn ? zBtn.innerHTML : '';
      if (zBtn) { zBtn.classList.add('is-zipping'); zBtn.disabled = true; zBtn.innerHTML = I('file-archive', 15) + '<span>Zipping…</span>'; }
      try {
        var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' });
        if (z.ok && z.url) { download(z.url, z.path, z.filename); toast('Saving archive', 'success'); } else toast(z.error || 'Failed', 'error');
      } finally {
        if (zBtn) { zBtn.classList.remove('is-zipping'); zBtn.innerHTML = prevZipHtml; syncFilesBar(); }
      }
      return;
    }
    if (a === 'addtr') { var t = (el('iAddTr').value || '').trim(); if (!t) return; var r2 = await run('add_trackers', id, { trackers: t }); if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; } }
  }

  /* ---------- Event Wiring (Null-Safe for Colab) ---------- */
  document.addEventListener('click', function (e) {
    var stg = e.target.closest('[data-scan-toggle]');
    if (stg) {
      var sid = stg.dataset.scanToggle;
      var openNow = !inspScanOpen[sid];
      inspScanOpen[sid] = openNow;
      stg.setAttribute('aria-expanded', openNow ? 'true' : 'false');
      var pnl = document.querySelector('[data-scan-panel="' + sid.replace(/"/g, '\\"') + '"]');
      if (pnl) pnl.classList.toggle('is-open', openNow);
      return;
    }
    var t = e.target.closest('[data-job],[data-inspect],[data-kebab],[data-add-idx],[data-bm-idx],[data-sr-copy],[data-use-src],[data-rm-src],[data-i],[data-itab],[data-iback],[data-tab]');
    if (!t) return;
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast(r && r.ok ? 'Source removed' : ((r && r.error) || 'Failed to remove source'), r && r.ok ? 'success' : 'error'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; runCustom(); return; }
    if (t.dataset.iback) { inspTab = 'menu'; renderInspBody(); return; }
    if (t.dataset.itab) { inspTab = t.dataset.itab; renderInspBody(); return; }
    if (t.dataset.inspect) { openInspector(t.dataset.inspect); return; }
    if (t.dataset.job) {
      if (t.dataset.job === 'save') {
        var sj = jobById(t.dataset.id);
        if (sj && sj.is_webrtc && window.KyokoWebRTC && typeof window.KyokoWebRTC.saveFile === 'function') {
          window.KyokoWebRTC.saveFile(jobHash(sj), function (ok, err) {
            toast(ok ? 'Saving downloaded WebRTC file(s)' : (err || 'No WebRTC files available yet'), ok ? 'success' : 'error');
          });
          return;
        }
        return saveToDevice([t.dataset.id], 'kyoko_' + t.dataset.id + '.zip');
      }
      return run(t.dataset.job, t.dataset.id);
    }
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) { tab = t.dataset.tab; page = 1; $$('[data-tab]').forEach(function (b) { var on = b.dataset.tab === tab; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); }); renderQueue(); return; }
    if (t.dataset.srCopy) { if (el('sInput') && el('sInput').value.trim()) commitSHist(el('sInput').value); copyText(t.dataset.srCopy).then(function (ok) { toast(ok ? 'Magnet copied' : 'Copy failed', ok ? 'success' : 'error'); }); return; }
    if (t.dataset.bmIdx != null) {
      if (t.disabled) return;
      var bmItem = searchItems[Number(t.dataset.bmIdx)];
      if (!bmItem || (!bmItem.magnet && !bmItem.info_hash)) { toast('Missing magnet link', 'error'); return; }
      t.disabled = true;
      act('bookmark_torrent', {
        name: bmItem.name || '',
        magnet: bmItem.magnet || '',
        info_hash: bmItem.info_hash || '',
        size: bmItem.size || 0,
        category: bmItem.category || 'Default',
        source: bmItem.source || ''
      }).then(function (r) {
        t.disabled = false;
        if (!r || !r.ok) { toast((r && r.error) || 'Could not update bookmark', 'error'); return; }
        var k = _itemDedupeKey(bmItem);
        if (r.bookmarked) bookmarked[k] = 1; else delete bookmarked[k];
        var on = !!r.bookmarked;
        t.classList.toggle('is-bookmarked', on);
        t.setAttribute('aria-pressed', on ? 'true' : 'false');
        t.title = on ? 'Remove bookmark' : 'Bookmark torrent';
        t.setAttribute('aria-label', on ? 'Remove bookmark' : 'Bookmark torrent');
        var ico = t.querySelector('.sr-bm-ico'); if (ico) ico.innerHTML = I(on ? 'bookmark-filled' : 'bookmark', 15);
        t.classList.remove('sr-bm-pop'); void t.offsetWidth; t.classList.add('sr-bm-pop');
        toast(on ? 'Saved to Bookmarks' : 'Removed from Bookmarks', 'success');
      }).catch(function () {
        t.disabled = false;
        toast('Could not update bookmark', 'error');
      });
      return;
    }
    if (t.dataset.addIdx != null) {
      if (t.disabled || t.classList.contains('is-adding') || t.classList.contains('is-added')) return;
      var item = searchItems[Number(t.dataset.addIdx)];
      if (!item || !item.magnet) { toast('Missing magnet link', 'error'); return; }
      var origHtml = t.innerHTML;
      recordSessionViewed([item]);
      if (el('sInput') && el('sInput').value.trim()) commitSHist(el('sInput').value);
      t.disabled = true; t.classList.add('is-adding');
      t.innerHTML = '<span class="sr-add-spin" aria-hidden="true"></span><span>Adding…</span>';
      addText(item.magnet).then(function (r) {
        t.classList.remove('is-adding');
        if (r && r.ok) {
          added[_itemDedupeKey(item)] = 1;
          t.classList.remove('btn-primary'); t.classList.add('is-added');
          t.innerHTML = I('check', 14) + '<span>Added</span>';
        } else {
          t.disabled = false;
          t.innerHTML = origHtml;
        }
      }).catch(function () {
        t.classList.remove('is-adding');
        t.disabled = false;
        t.innerHTML = origHtml;
        toast('Failed to add transfer', 'error');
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
  document.addEventListener('kyoko:engine-mode', function (e) { if (e.detail && e.detail.mode) { S.torrent_engine_mode = e.detail.mode; poll(); if (el('sInput') && el('sInput').value.trim()) runSearch(1, { recordHistory: false }); } });

  var addForm = el('addForm'), magInp = el('magnetInput'), fileInp = el('torrentFileInput'), DEFAULT_PH = 'Paste a magnet link or infohash';
  if (addForm) addForm.addEventListener('submit', function (e) { e.preventDefault(); addFromBox(); });
  if (magInp) {
    magInp.addEventListener('input', syncComposerBtn);
    magInp.addEventListener('paste', function (e) {
      var txt = (e.clipboardData || window.clipboardData) ? (e.clipboardData || window.clipboardData).getData('text') : '';
      if (txt && /[\r\n]/.test(txt)) { var lines = txt.split(/[\r\n]+/).map(function (x) { return x.trim(); }).filter(Boolean); if (lines.length > 1) { e.preventDefault(); addText(lines.join('\n')); } }
    });
  }
  if (el('btnImportFile') && fileInp) el('btnImportFile').addEventListener('click', function () { fileInp.click(); });
  if (fileInp) fileInp.addEventListener('change', function (e) { importFiles(e.target.files); e.target.value = ''; });
  var dropTarget = el('mainContent') || addForm;
  if (dropTarget && addForm) {
    ['dragenter', 'dragover'].forEach(function (n) { dropTarget.addEventListener(n, function (e) { e.preventDefault(); addForm.classList.add('is-dragover'); if (magInp) magInp.placeholder = 'Drop .torrent file to add'; }); });
    ['dragleave', 'drop'].forEach(function (n) { dropTarget.addEventListener(n, function (e) { if (n === 'dragleave' && dropTarget.contains(e.relatedTarget)) return; e.preventDefault(); addForm.classList.remove('is-dragover'); if (magInp) magInp.placeholder = DEFAULT_PH; }); });
    dropTarget.addEventListener('drop', function (e) { var f = e.dataTransfer && e.dataTransfer.files; if (f && f.length) importFiles(f); else if (e.dataTransfer) { var t = e.dataTransfer.getData('text'); if (t && magInp) { magInp.value = (magInp.value ? magInp.value + '\n' : '') + t; syncComposerBtn(); } } });
  }

  if (el('qSearchWrap')) bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  if (el('btnQueueMenu')) el('btnQueueMenu').addEventListener('click', function () {
    var c = { active: 0, paused: 0, done: 0 };
    ((st && st.jobs) || []).forEach(function (j) { var g = groupOf(j); if (Object.prototype.hasOwnProperty.call(c, g)) c[g]++; });
    KMenu.open(this, [
      { label: 'Pause all', icon: 'pause', disabled: c.active === 0, onClick: async function () { var r = await run('pause_all'); if (r && r.ok) toast('Paused all', 'success'); } },
      { label: 'Resume all', icon: 'play', disabled: c.paused === 0, onClick: async function () { var r = await run('resume_all'); if (r && r.ok) toast('Resumed all', 'success'); } },
      { sep: true },
      { label: 'Clear completed', icon: 'trash-2', danger: true, disabled: c.done === 0, onClick: async function () { if (await dialog({ title: 'Clear completed?', text: 'Files stay on disk.', confirm: 'Clear' })) { var r = await run('clear_finished'); if (r && r.ok) toast('Cleared completed', 'success'); } } }
    ]);
  });
  function swapQueuePage(delta) { page = Math.max(1, page + delta); renderQueue(); var ql = el('queue'); if (ql) { ql.classList.remove('ky-page-swap'); void ql.offsetWidth; ql.classList.add('ky-page-swap'); } }
  if (el('qPrev')) el('qPrev').addEventListener('click', function () { swapQueuePage(-1); });
  if (el('qNext')) el('qNext').addEventListener('click', function () { swapQueuePage(1); });
  if (el('bAll')) el('bAll').addEventListener('click', function () { filtered().forEach(function (j) { if (!j.is_webrtc) selected.add(j.id); }); renderQueue(); });
  if (el('bNone')) el('bNone').addEventListener('click', function () { selected.clear(); lastSelId = null; renderQueue(); });
  if (el('bDone')) el('bDone').addEventListener('click', function () { setSelecting(false); });
  if (el('bPause')) el('bPause').addEventListener('click', async function () { if (!selected.size) return; var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); poll(); setSelecting(false); toast(r.ok ? ('Paused ' + (r.count || 0) + ' transfer(s)') : (r.error || 'Could not pause'), r.ok ? 'success' : 'error'); });
  if (el('bResume')) el('bResume').addEventListener('click', async function () { if (!selected.size) return; var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); if (r && r.cancelled) return; poll(); setSelecting(false); toast(r.ok ? ('Resumed ' + (r.count || 0) + ' transfer(s)') : (r.error || 'Could not resume'), r.ok ? 'success' : 'error'); });
  if (el('bZip')) el('bZip').addEventListener('click', async function () {
    if (!selected.size) return;
    var btn = el('bZip');
    var prevHtml = btn.innerHTML;
    btn.classList.add('is-zipping'); btn.disabled = true;
    btn.innerHTML = I('file-archive', 15) + '<span>Zipping…</span>';
    try { await saveToDevice(Array.from(selected), 'kyoko_selected.zip'); setSelecting(false); }
    finally { btn.classList.remove('is-zipping'); btn.innerHTML = prevHtml; syncBulk(); }
  });
  if (el('bRemove')) el('bRemove').addEventListener('click', async function () {
    var del = false;
    var ok = await dialog({
      title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove',
      html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><span class="sw-track"></span><span class="sw-thumb"></span></span><span>Delete files from disk</span></label>',
      onConfirm: function (card) { var cb = card.querySelector('#rmFiles'); del = !!(cb && cb.checked); }
    });
    if (!ok) return;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: del });
    setSelecting(false);
    if (r && r.ok) toast('Removed ' + (r.count || 0), 'success');
  });
  if (el('btnPaste')) el('btnPaste').addEventListener('click', async function () {
    var inp = el('magnetInput'); if (!inp) return;
    try {
      var t = await (window.readClipboardText ? window.readClipboardText() : navigator.clipboard.readText());
      if (!t || !t.trim()) { toast('Clipboard is empty', 'error'); return; }
      inp.value = t.trim(); syncComposerBtn(); if (window.safeFocus) safeFocus(inp);
      if (/^(magnet:|[a-f0-9]{40}$|[a-f0-9]{64}$)/i.test(inp.value) || /[\r\n]/.test(t)) addFromBox();
    } catch (e) { toast('Clipboard is empty or unavailable — tap the field and paste manually', 'error'); }
  });
  if (el('btnSelectMode')) el('btnSelectMode').addEventListener('click', function () { setSelecting(true); });
  if (el('qSort')) el('qSort').addEventListener('change', function () { QSORT = this.value || 'queue'; page = 1; renderQueue(); });
  if (el('btnSearch')) el('btnSearch').addEventListener('click', openSearch);
  if (el('btnColabSearch')) el('btnColabSearch').addEventListener('click', openSearch);
  if (el('btnMount')) el('btnMount').addEventListener('click', async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : (r.error || 'Drive mount failed'), r.ok ? 'success' : 'error'); });
  if (el('colabAutoSync')) el('colabAutoSync').addEventListener('change', async function () { var cb = this, on = !!cb.checked; var r = await act('update_settings', { settings: { drive_auto_sync: on } }); if (r && r.ok) toast(on ? 'Drive auto-sync enabled' : 'Drive auto-sync disabled', 'success'); else { cb.checked = !on; toast((r && r.error) || 'Failed to update setting', 'error'); } });
  if (el('btnSyncNow')) el('btnSyncNow').addEventListener('click', async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Drive sync complete' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); });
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
      if (!q) { runSearch(0, { recordHistory: false }); return; }
      if (!(S && S.auto_search_as_you_type)) return;
      if (q.length < 3) return;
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
  function syncSeedersModeUi() {
    var modeSel = el('sSeedersMode');
    var mode = (modeSel && modeSel.value) || 'auto';
    var seg = el('sSeedSeg');
    if (seg) seg.querySelectorAll('[data-seeds-mode]').forEach(function (b) {
      b.classList.toggle('is-active', b.getAttribute('data-seeds-mode') === mode);
    });
    var dot = el('sKebabDot');
    if (dot) dot.hidden = (mode === 'auto');
  }
  function closeSearchMenus() {
    ['sSourceMenu', 'sSortMenu', 'sKebabMenu'].forEach(function (id) { var m = el(id); if (m) m.hidden = true; });
    ['sSourceBtn', 'sSortBtn', 'sKebabBtn'].forEach(function (id) { var b = el(id); if (b) b.setAttribute('aria-expanded', 'false'); });
  }
  [['sSourceBtn', 'sSourceMenu'], ['sSortBtn', 'sSortMenu'], ['sKebabBtn', 'sKebabMenu']].forEach(function (pair) {
    var btn = el(pair[0]), menu = el(pair[1]);
    if (btn && menu) btn.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = menu.hidden;
      closeSearchMenus();
      menu.hidden = !open;
      btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('#sSourceDd, #sSortDd, #sKebabWrap')) closeSearchMenus();
  });
  if (el('sSourceMenu')) el('sSourceMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-src-val]');
    if (!opt || !el('sSource')) return;
    el('sSource').value = opt.getAttribute('data-src-val');
    if (el('sSourceLabel')) el('sSourceLabel').textContent = opt.textContent.trim();
    if (typeof saveUiPrefs === 'function') saveUiPrefs({ sSource: el('sSource').value });
    syncSourceDropdown();
    closeSearchMenus();
    if (el('sSource').value.indexOf('custom:') === 0 || (sInput && sInput.value.trim())) runSearch(1, { recordHistory: false });
  });
  var sActiveSort = 'default';
  var PEER_SORTS = ['seeders', 'seeders_asc', 'leechers'];
  var SIZE_NAME_SORTS = ['size', 'size_asc', 'name'];
  var SORT_LABELS = {
    default: 'Default',
    seeders: 'Most seeders',
    seeders_asc: 'Fewest seeders',
    leechers: 'Most peers',
    size: 'Largest first',
    size_asc: 'Smallest first',
    name: 'Name (A-Z)'
  };
  function getActiveSearchSort() {
    if (SORT_LABELS[sActiveSort]) return sActiveSort;
    var pv = el('sPeerSort') ? el('sPeerSort').value : '';
    if (pv === 'default' || PEER_SORTS.indexOf(pv) > -1) return pv;
    var sv = el('sSort') ? el('sSort').value : '';
    if (sv === 'default' || SIZE_NAME_SORTS.indexOf(sv) > -1) return sv;
    return 'default';
  }
  function applySearchSort(val) {
    var clean = SORT_LABELS[val] ? val : 'default';
    sActiveSort = clean;
    var isDefault = clean === 'default';
    var isPeer = PEER_SORTS.indexOf(clean) > -1;
    if (el('sPeerSort')) {
      el('sPeerSort').value = isDefault ? 'default' : (isPeer ? clean : '');
      if (window.refreshSelect) window.refreshSelect(el('sPeerSort'));
    }
    if (el('sSort')) {
      el('sSort').value = (isDefault || isPeer) ? '' : clean;
      if (window.refreshSelect) window.refreshSelect(el('sSort'));
    }
    if (el('sSortLabel')) el('sSortLabel').textContent = SORT_LABELS[clean] || 'Default';
    if (el('sSortMenu')) el('sSortMenu').querySelectorAll('[data-sort-val]').forEach(function (o) {
      var on = o.getAttribute('data-sort-val') === clean;
      o.classList.toggle('is-active', on);
      o.setAttribute('aria-selected', on ? 'true' : 'false');
    });
  }
  if (el('sSortMenu')) el('sSortMenu').addEventListener('click', function (e) {
    var opt = e.target.closest('[data-sort-val]');
    if (!opt) return;
    var val = opt.getAttribute('data-sort-val');
    applySearchSort(val);
    closeSearchMenus();
    if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
  });
  if (el('sKebabMenu')) el('sKebabMenu').addEventListener('click', function (e) {
    var segBtn = e.target.closest('[data-seeds-mode]');
    if (segBtn && el('sSeedersMode')) {
      el('sSeedersMode').value = segBtn.getAttribute('data-seeds-mode');
      syncSeedersModeUi();
      if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
      return;
    }
    var item = e.target.closest('[data-skebab]');
    if (!item) return;
    var action = item.getAttribute('data-skebab');
    closeSearchMenus();
    if (action === 'refresh' && sInput && sInput.value.trim()) runSearch(sPage || 1, { force: true });
    else if (action === 'custom' && el('sUrlBtn')) el('sUrlBtn').click();
    else if (action === 'clear-cache') { sMemPages = Object.create(null); toast('Search cache cleared', 'success'); }
    else if (action === 'clear-history') clearAllSHist();
  });
  if (el('sSeedRangeMenu')) el('sSeedRangeMenu').addEventListener('change', function () {
    if (el('sSeeders')) el('sSeeders').value = this.value;
    if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
  });
  ['sSource', 'sSort', 'sPeerSort', 'sSeedersMode', 'sSeeders'].forEach(function (id) {
    if (el(id)) el(id).addEventListener('change', function () {
      if (id === 'sSeedersMode' || id === 'sSeeders') syncSeedersModeUi();
      if ((id === 'sSort' || id === 'sPeerSort') && this.value) applySearchSort(this.value);
      if (id === 'sSource' && el('sSource').value.indexOf('custom:') === 0) runSearch(1, { recordHistory: false });
      else if (sInput && sInput.value.trim()) runSearch(1, { recordHistory: false });
    });
  });
  if (el('sPrev')) el('sPrev').addEventListener('click', function () { runSearch(sPage - 1, { recordHistory: false }); });
  if (el('sNext')) el('sNext').addEventListener('click', function () { runSearch(sPage + 1, { recordHistory: false }); });
  if (el('sUrlBtn')) el('sUrlBtn').addEventListener('click', function () { var p = el('sCustom'); if (!p) return; var hid = p.classList.toggle('hidden'); el('sUrlBtn').classList.toggle('active', !hid); if (!hid) safeFocus(el('sUrl')); else if (el('sUrl')) el('sUrl').blur(); });
  if (el('sRefreshCacheBtn')) el('sRefreshCacheBtn').addEventListener('click', function () { var b = el('sRefreshCacheBtn'); b.classList.add('is-spinning'); runSearch(sPage || 1, { force: true }); });
  if (el('sUrl')) el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); runCustom(); } });
  if (el('sCustomFetch')) el('sCustomFetch').addEventListener('click', runCustom);
  if (Number(S.min_seeders_default || 0) > 0 && el('sSeedersMode') && el('sSeeders')) {
    el('sSeedersMode').value = 'min';
    el('sSeeders').value = String(S.min_seeders_default);
  }
  /* Persist Workstation filter/sort/search prefs (honors Preferences consent) */
  var UI_PREFS_KEY = 'kyoko_ui_prefs_v1';
  function uiPrefsAllowed() { return !window.kyokoConsentAllows || window.kyokoConsentAllows('preferences'); }
  function loadUiPrefs() {
    if (!uiPrefsAllowed()) return {};
    try { var o = JSON.parse(localStorage.getItem(UI_PREFS_KEY) || '{}'); return (o && typeof o === 'object' && !Array.isArray(o)) ? o : {}; } catch (e) { return {}; }
  }
  function saveUiPrefs(patch) {
    if (!uiPrefsAllowed()) { try { localStorage.removeItem(UI_PREFS_KEY); } catch (e) {} return; }
    try {
      var cur = loadUiPrefs();
      Object.assign(cur, patch || {});
      localStorage.setItem(UI_PREFS_KEY, JSON.stringify(cur));
    } catch (e) {}
  }
  var savedUi = loadUiPrefs();
  if (savedUi.qSort && el('qSort')) { QSORT = savedUi.qSort; el('qSort').value = savedUi.qSort; if (window.refreshSelect) window.refreshSelect(el('qSort')); }
  if (savedUi.tab && ['all', 'active', 'paused', 'done', 'error'].indexOf(savedUi.tab) > -1) {
    tab = savedUi.tab;
    $$('[data-tab]').forEach(function (b) { var on = b.dataset.tab === tab; b.classList.toggle('active', on); b.setAttribute('aria-selected', on ? 'true' : 'false'); });
  }
  applySearchSort(savedUi.sSort || 'default');
  if (savedUi.sSeedersMode && ['auto', 'min', 'max'].indexOf(savedUi.sSeedersMode) > -1 && el('sSeedersMode')) el('sSeedersMode').value = savedUi.sSeedersMode;
  if (savedUi.sSeeders && el('sSeeders')) el('sSeeders').value = String(savedUi.sSeeders);
  document.addEventListener('click', function (e) {
    var tb = e.target.closest && e.target.closest('[data-tab]');
    if (tb && tb.dataset.tab) saveUiPrefs({ tab: tb.dataset.tab });
    var sm = e.target.closest && e.target.closest('[data-sort-val]');
    if (sm) saveUiPrefs({ sSort: sm.getAttribute('data-sort-val') });
    var sg = e.target.closest && e.target.closest('[data-seeds-mode]');
    if (sg) saveUiPrefs({ sSeedersMode: sg.getAttribute('data-seeds-mode') });
  });
  if (el('qSort')) el('qSort').addEventListener('change', function () { saveUiPrefs({ qSort: this.value || 'queue' }); });
  if (el('sSort')) el('sSort').addEventListener('change', function () { if (this.value) saveUiPrefs({ sSort: this.value }); });
  if (el('sPeerSort')) el('sPeerSort').addEventListener('change', function () { if (this.value) saveUiPrefs({ sSort: this.value }); });
  if (el('sSource')) el('sSource').addEventListener('change', function () { saveUiPrefs({ sSource: this.value || 'all' }); });
  if (el('sSeedRangeMenu')) el('sSeedRangeMenu').addEventListener('change', function () { saveUiPrefs({ sSeeders: this.value }); });
  syncSeedersModeUi();
  syncSourceDropdown();
  if (savedUi.sSource && el('sSource') && Array.prototype.some.call(el('sSource').options, function (o) { return o.value === savedUi.sSource; })) {
    el('sSource').value = savedUi.sSource;
    buildSourceMenu();
  }
  syncComposerBtn(); runSearch(0, { recordHistory: false });

  /* Soft Workstation Update Banner (respects auto_update_check and session dismissal) */
  function initWsUpdateBanner() {
    var banner = el('wsUpdateBanner'), titleEl = el('wsUpdTitle'), subEl = el('wsUpdSub'), disBtn = el('wsUpdDismiss');
    if (!banner || (S && S.auto_update_check === false)) return;
    if (!K.standalone || navigator.onLine === false) return;
    act('check_update', { force: false }).then(function (res) {
      if (!res || !res.ok || !res.has_update) return;
      var verKey = 'ky_upd_dismissed_' + String(res.latest || res.latest_commit || 'new');
      try { if (sessionStorage.getItem(verKey) === '1') return; } catch (e) {}
      var isCm = res.update_channel === 'commit';
      if (titleEl) titleEl.textContent = isCm ? ('Update available · ' + res.latest) : ('Kyoko v' + res.latest + ' is available');
      if (subEl) subEl.textContent = isCm
        ? ('A newer commit is ready on main' + (res.current_commit ? ' (current: ' + res.current_commit + ')' : '') + '.')
        : ('Open Settings → Updates to review release notes and install.');
      banner.classList.remove('hidden');
      if (disBtn) disBtn.onclick = function () {
        banner.classList.add('hidden');
        try { sessionStorage.setItem(verKey, '1'); } catch (e) {}
      };
    }).catch(function () {});
  }
  setTimeout(initWsUpdateBanner, 1200);

  /* Sidebar recent transfer clicks scroll up to that transfer (unless already visible at top) and open Inspector */
  window.__kyFocusWorkstationRecent = function (jid) {
    if (!jid) return;
    var findRow = function () {
      var rows = document.querySelectorAll('.job[data-id]');
      for (var i = 0; i < rows.length; i++) {
        if (rows[i].getAttribute('data-id') === jid) return rows[i];
      }
      return null;
    };
    var row = findRow();
    if (!row && tab !== 'all') {
      var allTab = document.querySelector('[data-tab="all"]');
      if (allTab) allTab.click();
      row = findRow();
    }
    if (row && typeof window.scrollToRecentRow === 'function') {
      window.scrollToRecentRow(row);
    }
    if (typeof openInspector === 'function') openInspector(jid);
  };

  /* Keyboard shortcuts on Workstation */
  document.addEventListener('kyoko:shortcut', function (e) {
    var actName = e && e.detail && e.detail.action;
    if (actName === 'open_search') { e.preventDefault(); openSearch(); }
    else if (actName === 'import_torrent' && fileInp) { e.preventDefault(); fileInp.click(); }
  });

  /* Handle ?search=1 or ?q=... deep links from Command Palette / Search */
  try {
    var usp = new URLSearchParams(location.search || '');
    var initJob = (usp.get('job') || '').trim();
    if (initJob) {
      setTimeout(function () {
        if (typeof window.__kyFocusWorkstationRecent === 'function') window.__kyFocusWorkstationRecent(initJob);
      }, 450);
      if (history.replaceState) history.replaceState(null, '', location.pathname);
    }
    var initQ = (usp.get('q') || '').trim();
    if (usp.get('search') === '1' || initQ) {
      openSearch();
      if (initQ && sInput) {
        sInput.value = initQ;
        if (sClearBtn) sClearBtn.hidden = false;
        commitSHist(initQ);
        runSearch(1, { recordHistory: false });
      }
      if (history.replaceState) history.replaceState(null, '', location.pathname);
    }
  } catch (e) {}

  /* Initial poll + live polling loop (also populates Sidebar Recents on Workstation) */
  poll();
  var _wsPollTimer = setInterval(function () { if (!document.hidden) poll(); }, 1500);
  document.addEventListener('visibilitychange', function () { if (!document.hidden) poll(true); });
  window.addEventListener('focus', function () { if (!document.hidden) poll(true); });
  window.addEventListener('beforeunload', function () { clearInterval(_wsPollTimer); });

