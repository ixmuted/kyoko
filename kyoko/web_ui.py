# kyoko/web_ui.py — Transfer dashboard (/dashboard): live telemetry, queue, torrent search drawer, inspector.

import html as html_lib

from kyoko.config import CONFIG, IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

DASH_JS = r"""
(function () {
  var K = window.KYOKO, S = K.settings || {};
  var st = null, tab = 'all', page = 1, PS = 20, selected = new Set(), prevStatus = {}, fails = 0, firstPoll = true;
  var ACTIVE = ['downloading', 'resolving', 'syncing_drive', 'packaging'];
  var STATUS = {
    downloading: ['Downloading', 'acc'], resolving: ['Fetching metadata', 'info'], queued: ['Queued', ''], paused: ['Paused', 'warn'],
    complete: ['Completed', 'success'], error: ['Error', 'bad'], syncing_drive: ['Syncing to Drive', 'info'], packaging: ['Packaging', 'info']
  };
  var el = function (id) { return document.getElementById(id); };

  /* ---------- helpers ---------- */
  function groupOf(j) {
    if (ACTIVE.indexOf(j.status) > -1 || j.status === 'queued') return 'active';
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
    return 'magnet';
  }
  function setOptions(sel, items, keep) {
    var cur = sel.value; var html = items.map(function (o) { return '<option value="' + esc(o[0]) + '">' + esc(o[1]) + '</option>'; }).join('');
    if (sel.__sig === html) return; sel.__sig = html; sel.innerHTML = html;
    var has = items.some(function (o) { return o[0] === cur; }); sel.value = has ? cur : (keep || items[0][0]);
  }
  function download(url) {
    var a = document.createElement('a'); a.href = url + (url.indexOf('?') > -1 ? '&' : '?') + 'token=' + encodeURIComponent(K.token); a.download = ''; document.body.appendChild(a); a.click(); a.remove();
  }
  function catOpts(withAll) {
    var cats = (st && st.categories) || S.categories || ['Default'];
    var o = cats.map(function (c) { return [c, c]; }); if (withAll) o.unshift(['all', 'All categories']); return o;
  }

  /* ---------- state ---------- */
  async function poll() {
    var r = await api('poll', {});
    if (!r || !Array.isArray(r.jobs)) {
      fails++; if (fails >= 2) setOffline(true); return;
    }
    fails = 0; setOffline(false); apply(r);
  }
  function setOffline(off) {
    el('offline').classList.toggle('hidden', !off);
    var d = el('liveDot'); d.classList.toggle('off', off); el('liveTxt').textContent = off ? 'Offline' : 'Live';
  }
  function apply(r) {
    st = r; if (r.settings) { K.settings = S = r.settings; }
    r.jobs.forEach(function (j) {
      var p = prevStatus[j.id];
      if (!firstPoll && p && p !== 'complete' && j.status === 'complete') notifyEvent('Download complete', j.name, 'success');
      else if (!firstPoll && p && p !== 'error' && j.status === 'error') notifyEvent('Transfer failed', j.name, 'error');
      prevStatus[j.id] = j.status;
    });
    firstPoll = false;
    var jobs = r.jobs, act = jobs.filter(function (j) { return ACTIVE.indexOf(j.status) > -1; }).length;
    var q = jobs.filter(function (j) { return j.status === 'queued'; }).length;
    var done = jobs.filter(function (j) { return j.status === 'complete'; }).length;
    el('kDl').textContent = fmtRate(r.agg_dl); el('kDlSub').textContent = 'Peak ' + fmtRate(r.peak_dl);
    el('kUl').textContent = fmtRate(r.agg_ul);
    el('kUlSub').textContent = 'Limit ' + (r.alt_speed_enabled ? 'alt active' : (r.ul_limit && r.ul_limit !== '0' ? r.ul_limit : 'none'));
    el('kAct').textContent = act + ' active'; el('kActSub').textContent = q + ' queued';
    el('kDone').textContent = done + ' ready'; el('kDoneSub').textContent = fmtBytes(r.session_bytes) + ' this session';
    el('kDisk').textContent = r.vm_free ? fmtBytes(r.vm_free) : '--'; el('kDiskSub').textContent = fmtBytes(r.storage_used) + ' used · ' + (r.tracker_count || 0) + ' trackers';
    drawSpark(r.sparkline || []);
    var c = { all: jobs.length, active: 0, paused: 0, done: 0, error: 0 };
    jobs.forEach(function (j) { c[groupOf(j)]++; });
    Object.keys(c).forEach(function (k) { var n = el('n-' + k); if (n) n.textContent = c[k]; });
    el('btnPauseAll').classList.toggle('hidden', act + q === 0);
    el('btnResumeAll').classList.toggle('hidden', c.paused === 0);
    el('btnClear').classList.toggle('hidden', done === 0);
    el('btnAlt').classList.toggle('active', !!r.alt_speed_enabled);
    setOptions(el('addCat'), catOpts(false), 'Default'); setOptions(el('catFilter'), catOpts(true), 'all');
    if (el('addSeq').dataset.init !== '1') { el('addSeq').checked = !!S.sequential; el('addPaused').checked = !!S.start_paused; el('addSeq').dataset.init = '1'; }
    renderSources(); renderQueue();
  }
  function drawSpark(pts) {
    var w = 120, h = 34, a = pts.length ? pts : [0, 0], max = Math.max.apply(null, a.concat([1])), d = '';
    a.forEach(function (v, i) { var x = (i / Math.max(1, a.length - 1)) * w, y = h - 3 - (v / max) * (h - 8); d += (i ? 'L' : 'M') + x.toFixed(1) + ' ' + y.toFixed(1); });
    el('sparkLine').setAttribute('d', d); el('sparkFill').setAttribute('d', d + 'L' + w + ' ' + h + 'L0 ' + h + 'Z');
  }

  /* ---------- queue ---------- */
  function filtered() {
    var jobs = (st && st.jobs) ? st.jobs.slice() : [];
    var cat = el('catFilter').value, m = makeMatcher(el('qSearch').value), sort = el('sortBy').value;
    var out = jobs.filter(function (j) {
      if (tab !== 'all' && groupOf(j) !== tab) return false;
      if (cat && cat !== 'all' && (j.category || 'Default') !== cat) return false;
      return m((j.name || '') + ' ' + (j.category || ''));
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
    var valid = new Set(all.map(function (j) { return j.id; })); selected.forEach(function (id) { if (!valid.has(id)) selected.delete(id); });
    el('bulk').classList.toggle('hidden', selected.size === 0); el('bulkN').textContent = selected.size + ' selected';
    if (!all.length) {
      pager.classList.add('hidden');
      box.innerHTML = '<div class="empty"><span class="tile lg">' + I('cloud-upload', 26) + '</span><h3>Your queue is empty</h3><p>Paste a magnet link above, import a .torrent file, or search public sources to start your first transfer.</p><div class="cluster"><button class="btn accent" type="button" data-do="openSearch">' + I('search') + '<span>Search torrents</span></button><button class="btn" type="button" data-do="paste">' + I('clipboard-paste') + '<span>Paste magnet</span></button></div></div>';
      return;
    }
    var list = filtered();
    if (!list.length) { pager.classList.add('hidden'); box.innerHTML = '<div class="empty"><h3>No matching transfers</h3><p>Clear the filters to see all ' + all.length + ' transfers.</p></div>'; return; }
    var pages = Math.max(1, Math.ceil(list.length / PS)); if (page > pages) page = pages;
    var slice = list.slice((page - 1) * PS, page * PS), level = S.card_detail_level || 'balanced';
    box.innerHTML = slice.map(function (j) {
      var pct = Math.max(0, Math.min(100, Number(j.pct || 0))), s = STATUS[j.status] || [j.status, ''];
      var paused = j.status === 'paused' || j.status === 'error';
      var cls = j.status === 'complete' ? 'ok' : (j.status === 'paused' ? 'warn' : (j.status === 'error' ? 'bad' : '')) + (j.indeterminate ? ' ind' : '');
      var meta = '<span class="badge ' + s[1] + '">' + esc(s[0]) + '</span>';
      if (level !== 'minimal') meta += '<span class="hide-sm">' + I('tag', 13) + ' ' + esc(j.category || 'Default') + '</span>';
      meta += '<span class="mono">' + (j.indeterminate ? '--' : pct.toFixed(1) + '%') + '</span><span class="mono">' + fmtBytes(j.done_bytes) + ' / ' + (j.total_bytes ? fmtBytes(j.total_bytes) : '--') + '</span>';
      if (j.sequential) meta += '<span class="badge info">Sequential</span>';
      var note = j.note && j.status !== 'complete' ? '<div class="job-note ' + esc(j.note_level || '') + '">' + esc(j.note) + '</div>' : '';
      var path = (S.show_saved_path_on_cards || level === 'detailed') && j.job_dir ? '<div class="job-note mono" title="' + esc(j.job_dir) + '">' + esc(j.job_dir) + '</div>' : '';
      var foot = level === 'minimal' ? '' : '<div class="job-foot"><span>DL ' + fmtRate(j.dl_speed) + ' · UL ' + fmtRate(j.ul_speed) + ' · Peers ' + (j.peers || 0) + ' · Seeds ' + (j.seeders || 0) + ' · Ratio ' + Number(j.ratio || 0).toFixed(2) + '</span><span>ETA ' + fmtEta(j.eta) + '</span></div>';
      return '<div class="job' + (selected.has(j.id) ? ' selected' : '') + '" data-id="' + esc(j.id) + '"><div class="job-top">' +
        '<input type="checkbox" data-sel="' + esc(j.id) + '"' + (selected.has(j.id) ? ' checked' : '') + ' aria-label="Select transfer">' +
        '<span class="logo-tile">' + I(thumbIcon(j), 18) + '</span><div class="job-info"><div class="job-name">' + esc(j.name) + '</div><div class="job-meta">' + meta + '</div>' + note + path + '</div>' +
        '<div class="job-actions"><button class="btn sm" type="button" data-job="' + (paused ? 'resume' : 'pause') + '" data-id="' + esc(j.id) + '">' + I(paused ? 'play' : 'pause', 14) + '<span class="hide-sm">' + (paused ? 'Resume' : 'Pause') + '</span></button>' +
        '<button class="icon-btn" type="button" data-kebab="' + esc(j.id) + '" aria-label="More actions">' + I('ellipsis-vertical', 18) + '</button></div></div>' +
        '<div class="progress ' + cls + '"><span style="width:' + pct + '%"></span></div>' + foot + '</div>';
    }).join('');
    if (list.length > PS) { pager.classList.remove('hidden'); el('qInfo').textContent = 'Page ' + page + ' of ' + pages + ' · ' + list.length + ' transfers'; el('qPrev').disabled = page <= 1; el('qNext').disabled = page >= pages; }
    else pager.classList.add('hidden');
  }

  /* ---------- actions ---------- */
  async function run(action, id, extra) {
    var r = await act(action, Object.assign({ job_id: id }, extra || {}));
    if (r.state) apply(r.state);
    if (!r.ok && r.error) toast(r.error, 'error');
    return r;
  }
  function jobById(id) { return ((st && st.jobs) || []).filter(function (j) { return j.id === id; })[0]; }
  async function saveToDevice(ids, name) {
    toast('Preparing download…');
    var r = await act('zip_items', { job_ids: ids, archive_name: name || 'kyoko_download.zip' });
    if (r.ok && r.url) { download(r.url); toast('Saving ' + (r.filename || 'file'), 'success'); }
    else if (r.open_inspector) { toast(r.error, 'error'); openInspector(ids[0]); }
    else toast(r.error || 'No finished files found on disk yet', 'error');
  }
  async function openFolder(id) {
    var r = await act('open_in_folder', { job_id: id });
    if (r.ok) toast(r.opened ? 'Opened ' + r.folder : 'Saved in ' + r.folder, 'success'); else toast(r.error || 'Could not open the folder', 'error');
  }
  async function removeJob(id) {
    var j = jobById(id); var done = j && j.status === 'complete';
    var ok = await dialog({ title: 'Remove transfer?', text: j ? j.name : '', danger: true, confirm: 'Remove', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"' + (done ? '' : ' checked') + '><i></i></span><span>Also delete downloaded files from disk</span></label>' });
    if (!ok) return;
    var del = !!(document.getElementById('rmFiles') || {}).checked;
    var r = await run('remove', id, { delete_files: del }); if (r.ok) toast('Transfer removed', 'success');
  }
  async function scan(id) {
    toast('Scanning…');
    var r = await act('scan_item', { job_id: id });
    if (!r.ok) { toast(r.error || 'Scan failed', 'error'); return; }
    var safe = !!r.safe, f = (r.findings || []).map(function (x) { return '<div class="insp-row"><span class="mono">' + esc(x.file) + '</span><span>' + esc(x.reason) + '</span></div>'; }).join('');
    showDrawer('insp', 'Safety scan', 'scan-search',
      '<div class="insp-row"><span>Target</span><span class="mono">' + esc(r.name || '--') + '</span></div>' +
      '<div class="insp-row"><span>Verdict</span><span class="badge ' + (safe ? 'success' : 'bad') + '">' + (safe ? 'Clean' : 'Risk: ' + esc(r.risk || 'warning')) + '</span></div>' +
      '<div class="insp-row"><span>Files scanned</span><span class="mono">' + (r.files_scanned || 0) + '</span></div>' +
      '<div class="field"><label>SHA-512</label><div class="hash">' + esc(r.sha512 || '--') + '</div></div>' +
      '<div class="field"><label>Findings</label>' + (f || '<div class="text-muted">No suspicious extensions or executable headers found.</div>') + '</div>');
  }
  function kebab(btn, id) {
    var j = jobById(id); if (!j) return;
    var canSave = S.show_save_to_device_btn !== 'never' && (j.status === 'complete' || (j.files && j.files.length));
    KMenu.open(btn, [
      { label: 'Inspect & files', icon: 'sliders-horizontal', onClick: function () { openInspector(id); } },
      { label: 'Move up', icon: 'arrow-up', onClick: function () { run('move_job', id, { direction: 'up' }); } },
      { label: 'Move down', icon: 'arrow-down', onClick: function () { run('move_job', id, { direction: 'down' }); } },
      { sep: true },
      { label: 'Save to device', icon: 'hard-drive-download', hidden: !canSave, onClick: function () { saveToDevice([id], 'kyoko_' + id + '.zip'); } },
      { label: 'Open folder', icon: 'folder-open', onClick: function () { openFolder(id); } },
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

  /* ---------- composer ---------- */
  async function addText(text, extra) {
    var r = await api('add', Object.assign({ text: text, category: el('addCat').value, start_paused: el('addPaused').checked }, extra || {}));
    if (r.state) apply(r.state);
    if (r.ok) { if (el('addSeq').checked && st && !st.sequential) await act('set_sequential', { enabled: true }); toast('Added ' + (r.added || 1) + ' transfer(s)' + (r.warning ? ' — ' + r.warning : ''), 'success'); }
    else toast(r.error || 'Could not add transfer', 'error');
    return r;
  }
  async function addFromBox() {
    var t = el('magnetIn').value.trim(); if (!t) { toast('Paste a magnet link, info hash or .torrent URL first', 'error'); el('magnetIn').focus(); return; }
    var r = await addText(t); if (r.ok) el('magnetIn').value = '';
  }
  async function pasteClip() {
    try {
      var t = await navigator.clipboard.readText(); if (!t || !t.trim()) { toast('Clipboard is empty', 'error'); return; }
      var ta = el('magnetIn'); ta.value = (ta.value ? ta.value.replace(/\s+$/, '') + '\n' : '') + t.trim(); ta.focus(); toast('Pasted from clipboard', 'success');
    } catch (e) { toast('Clipboard blocked by the browser — press Ctrl+V in the box instead', 'error'); el('magnetIn').focus(); }
  }
  async function importFiles(files) {
    files = Array.prototype.filter.call(files || [], function (f) { return /\.torrent$/i.test(f.name); });
    if (!files.length) { toast('Choose one or more .torrent files', 'error'); return; }
    var ups = [];
    for (var i = 0; i < files.length; i++) {
      var b64 = await new Promise(function (res) { var fr = new FileReader(); fr.onload = function () { res(String(fr.result || '').split(',')[1] || ''); }; fr.readAsDataURL(files[i]); });
      ups.push({ name: files[i].name, content_b64: b64 });
    }
    var r = await api('add', { files: ups, category: el('addCat').value, start_paused: el('addPaused').checked });
    if (r.state) apply(r.state);
    toast(r.ok ? 'Imported ' + ups.length + ' .torrent file(s)' : (r.error || 'Import failed'), r.ok ? 'success' : 'error');
  }

  /* ---------- drawers ---------- */
  function showDrawer(which, title, ico, html) {
    var d = el(which); d.classList.add('open'); el('drawerBg').classList.add('open');
    if (title != null) { d.querySelector('.drawer-title span').textContent = title; }
    if (html != null) d.querySelector('.drawer-body').innerHTML = html;
  }
  function closeDrawers() { $$('.drawer').forEach(function (d) { d.classList.remove('open'); }); el('drawerBg').classList.remove('open'); }
  window.__escStack.push(function () { if (el('drawerBg').classList.contains('open')) { closeDrawers(); return true; } return false; });

  /* ---------- torrent search ---------- */
  var sPage = 1, sLoading = false, sMode = 'index', added = {};
  function openSearch() { showDrawer('searchDrawer'); setTimeout(function () { el('sInput').focus(); }, 120); }
  function sDots(t) { return '<div class="loader"><span class="dots"><i></i><i></i><i></i></span><span>' + t + '</span></div>'; }
  function resultHtml(it) {
    var key = String(it.magnet || '').slice(0, 90), done = added[key];
    return '<div class="sr-item"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-row"><div class="sr-meta"><span class="mono">' + (it.size ? fmtBytes(it.size) : '--') + '</span><span class="badge success">S ' + (it.seeders || 0) + '</span><span class="badge">L ' + (it.leechers || 0) + '</span><span class="badge">' + esc(it.source || 'Web') + '</span></div>' +
      '<button class="btn sm accent" type="button" data-add-mag="' + esc(it.magnet) + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button></div></div>';
  }
  async function runSearch(p) {
    var q = el('sInput').value.trim(), box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    if (!q) { box.innerHTML = '<div class="empty"><span class="tile lg">' + I('search', 24) + '</span><h3>Search torrents</h3><p>Results from APIBay, Internet Archive, YTS and your saved custom sources appear here.</p></div>'; status.textContent = ''; pager.classList.add('hidden'); return; }
    if (sLoading) return; sLoading = true; sPage = Math.max(1, p || 1); sMode = 'index';
    box.innerHTML = sDots('Searching sources…'); pager.classList.add('hidden');
    var r = await act('search', { query: q, source: 'all', page: sPage, page_size: 12, min_seeders: Number(el('sSeeders').value || 0) });
    sLoading = false;
    if (!r.ok) { box.innerHTML = '<div class="empty">' + esc(r.error || 'Search failed') + '</div>'; return; }
    var items = r.results || [];
    status.textContent = (r.total || 0) + ' result(s)' + (Number(el('sSeeders').value) ? ' · ' + el('sSeeders').value + '+ seeders' : '');
    box.innerHTML = items.length ? items.map(resultHtml).join('') : '<div class="empty"><h3>No results</h3><p>Try fewer words, lower the seeders filter, or search a custom URL.</p></div>';
    if ((r.total_pages || 1) > 1) { pager.classList.remove('hidden'); el('sInfo').textContent = 'Page ' + sPage + ' of ' + r.total_pages; el('sPrev').disabled = sPage <= 1; el('sNext').disabled = !r.has_more; }
    box.scrollTop = 0; el('searchDrawer').querySelector('.drawer-body').scrollTop = 0;
  }
  function renderSources() {
    var box = el('sSaved'); if (!box) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || [];
    box.innerHTML = list.length ? list.map(function (c) { return '<span class="chip" title="' + esc(c.url) + '" data-use-src="' + esc(c.url) + '">' + I('globe', 13) + esc(c.name) + '<button type="button" class="x" data-rm-src="' + esc(c.id) + '" aria-label="Remove source">' + I('x', 12) + '</button></span>'; }).join('') : '';
  }
  async function runCustom() {
    var url = el('sUrl').value.trim(), q = el('sInput').value.trim();
    if (!url) { toast('Enter a website, RSS feed or a URL containing {query}', 'error'); el('sUrl').focus(); return; }
    el('sResults').innerHTML = sDots('Reading that page…'); el('sPager').classList.add('hidden'); sMode = 'custom';
    var r = await act('search_custom_url', { url: url, query: q, save_source: el('sSave').checked });
    if (r.state) apply(r.state);
    if (!r.ok) { el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read that URL') + '</div>'; el('sStatus').textContent = ''; return; }
    var items = r.results || []; el('sStatus').textContent = items.length + ' result(s) from custom URL';
    el('sResults').innerHTML = items.length ? items.map(resultHtml).join('') : '<div class="empty"><h3>No magnets found</h3><p>Use a URL with <span class="inline-code">{query}</span> for the search words, or a page that lists magnet links.</p></div>';
    if (el('sSave').checked) toast('Source saved', 'success');
  }

  /* ---------- inspector ---------- */
  var inspId = null, inspFiles = [], inspTr = [];
  async function openInspector(id) {
    inspId = id; showDrawer('insp', 'Transfer details', 'sliders-horizontal', sDots('Loading details…'));
    var r = await act('get_details', { job_id: id });
    if (!r.ok) { el('insp').querySelector('.drawer-body').innerHTML = '<div class="empty">' + esc(r.error || 'Not found') + '</div>'; return; }
    var j = jobById(id) || {}; inspFiles = r.files || []; inspTr = r.trackers || [];
    el('insp').querySelector('.drawer-title span').textContent = r.name || 'Transfer details';
    el('insp').querySelector('.drawer-body').innerHTML =
      '<div><div class="insp-row"><span>Status</span><span class="badge ' + ((STATUS[r.status] || [0, ''])[1]) + '">' + esc((STATUS[r.status] || [r.status])[0]) + '</span></div>' +
      '<div class="insp-row"><span>Folder</span><span class="mono">' + esc(r.job_dir || '--') + '</span></div>' +
      '<div class="insp-row"><span>Size</span><span class="mono">' + fmtBytes(j.total_bytes) + ' · ' + Number(j.pct || 0).toFixed(1) + '%</span></div>' +
      '<div class="insp-row"><span>Seeders / peers</span><span class="mono">' + (j.seeders || 0) + ' / ' + (j.peers || 0) + '</span></div></div>' +
      '<div class="cluster"><button class="btn sm" data-i="save" type="button">' + I('hard-drive-download', 14) + '<span>Save to device</span></button><button class="btn sm" data-i="scan" type="button">' + I('scan-search', 14) + '<span>Scan</span></button><button class="btn sm" data-i="folder" type="button">' + I('folder-open', 14) + '<span>Open folder</span></button></div>' +
      '<div class="panel flush"><div class="panel-head"><div class="panel-title">Files <span class="badge">' + inspFiles.length + '</span></div><div class="search" id="iFSearch"><span>' + I('search', 15) + '</span><input type="text" placeholder="Search files" aria-label="Search files"><button type="button" class="clear" aria-label="Clear">' + I('x', 13) + '</button></div></div><div id="iFiles" style="max-height:280px;overflow-y:auto;padding:0 16px"></div>' +
      '<div class="cluster" style="padding:12px 16px;border-top:1px solid var(--border-subtle)"><button class="btn sm accent" data-i="apply" type="button">Apply selection</button><button class="btn sm" data-i="all" type="button">Select all</button><button class="btn sm" data-i="none" type="button">None</button><button class="btn sm" data-i="zipsel" type="button">' + I('file-archive', 14) + '<span>Zip selected</span></button></div></div>' +
      '<div class="panel flush"><div class="panel-head"><div class="panel-title">Trackers <span class="badge">' + inspTr.length + '</span></div></div><div id="iTr" style="max-height:170px;overflow-y:auto;padding:0 16px"></div>' +
      '<div class="field" style="padding:12px 16px;border-top:1px solid var(--border-subtle)"><textarea id="iAddTr" class="input" rows="2" placeholder="Add tracker URLs, one per line"></textarea><button class="btn sm" data-i="addtr" type="button" style="align-self:flex-start">' + I('plus', 14) + '<span>Add trackers</span></button></div></div>';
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
    var id = inspId; var boxes = $$('.fsel', el('insp'));
    if (a === 'save') return saveToDevice([id], 'kyoko_' + id + '.zip');
    if (a === 'scan') return scan(id);
    if (a === 'folder') return openFolder(id);
    if (a === 'all' || a === 'none') { boxes.forEach(function (b) { b.checked = a === 'all'; }); return; }
    if (a === 'apply') { var idx = boxes.filter(function (b) { return b.checked; }).map(function (b) { return Number(b.value); }); if (!idx.length) { toast('Select at least one file', 'error'); return; } var r = await run('select_files', id, { indices: idx }); toast(r.ok ? 'File selection updated' : (r.error || 'Update failed'), r.ok ? 'success' : 'error'); return; }
    if (a === 'zipsel') { var paths = boxes.filter(function (b) { return b.checked; }).map(function (b) { return b.getAttribute('data-path'); }).filter(Boolean); if (!paths.length) { toast('Select at least one file', 'error'); return; } var z = await act('zip_items', { paths: paths, archive_name: 'kyoko_files.zip' }); if (z.ok && z.url) { download(z.url); toast('Saving ' + (z.filename || 'archive'), 'success'); } else toast(z.error || 'Could not prepare files', 'error'); return; }
    if (a === 'addtr') { var t = (el('iAddTr').value || '').trim(); if (!t) return; var r2 = await run('add_trackers', id, { trackers: t }); if (r2.ok) { toast('Trackers added', 'success'); el('iAddTr').value = ''; } }
  }

  /* ---------- events ---------- */
  document.addEventListener('click', function (e) {
    var t = e.target.closest('[data-do],[data-job],[data-kebab],[data-add-mag],[data-use-src],[data-rm-src],[data-i],[data-tab]'); if (!t) return;
    if (t.dataset.rmSrc) { e.stopPropagation(); act('remove_custom_search', { id: t.dataset.rmSrc }).then(function (r) { if (r.state) apply(r.state); toast('Source removed', 'success'); }); return; }
    if (t.dataset.useSrc) { el('sUrl').value = t.dataset.useSrc; return; }
    if (t.dataset.do === 'openSearch') return openSearch();
    if (t.dataset.do === 'paste') return pasteClip();
    if (t.dataset.job) return run(t.dataset.job, t.dataset.id);
    if (t.dataset.kebab) return kebab(t, t.dataset.kebab);
    if (t.dataset.i) return inspAction(t.dataset.i);
    if (t.dataset.tab) { tab = t.dataset.tab; page = 1; $$('[data-tab]').forEach(function (b) { b.classList.toggle('active', b.dataset.tab === tab); }); renderQueue(); }
    if (t.dataset.addMag) {
      var mag = t.dataset.addMag; t.disabled = true;
      addText(mag).then(function (r) { if (r.ok) { added[mag.slice(0, 90)] = 1; t.innerHTML = I('check', 14) + '<span>Added</span>'; } else t.disabled = false; });
    }
  });
  document.addEventListener('change', function (e) {
    var c = e.target.getAttribute && e.target.getAttribute('data-sel');
    if (c) { if (e.target.checked) selected.add(c); else selected.delete(c); var row = e.target.closest('.job'); if (row) row.classList.toggle('selected', e.target.checked); el('bulk').classList.toggle('hidden', selected.size === 0); el('bulkN').textContent = selected.size + ' selected'; }
  });
  el('btnAddQ').onclick = addFromBox;
  el('btnPaste').onclick = pasteClip;
  el('btnImport').onclick = function () { el('torrentFile').click(); };
  el('torrentFile').onchange = function (e) { importFiles(e.target.files); e.target.value = ''; };
  var comp = el('composer');
  ['dragenter', 'dragover'].forEach(function (n) { comp.addEventListener(n, function (e) { e.preventDefault(); comp.classList.add('dragover'); }); });
  ['dragleave', 'drop'].forEach(function (n) { comp.addEventListener(n, function (e) { e.preventDefault(); comp.classList.remove('dragover'); }); });
  comp.addEventListener('drop', function (e) { var f = e.dataTransfer.files; if (f && f.length) importFiles(f); else { var t = e.dataTransfer.getData('text'); if (t) { el('magnetIn').value += (el('magnetIn').value ? '\n' : '') + t; } } });
  el('magnetIn').addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) addFromBox(); });
  bindSearch(el('qSearchWrap'), function () { page = 1; renderQueue(); }, 120);
  ['catFilter', 'sortBy'].forEach(function (id) { el(id).addEventListener('change', function () { page = 1; renderQueue(); }); });
  el('btnPauseAll').onclick = function () { run('pause_all'); };
  el('btnResumeAll').onclick = function () { run('resume_all'); };
  el('btnClear').onclick = async function () { var ok = await dialog({ title: 'Clear completed transfers?', text: 'Finished transfers leave the queue. Files stay on disk.', confirm: 'Clear' }); if (ok) run('clear_finished'); };
  el('qPrev').onclick = function () { page = Math.max(1, page - 1); renderQueue(); };
  el('qNext').onclick = function () { page++; renderQueue(); };
  el('bAll').onclick = function () { filtered().forEach(function (j) { selected.add(j.id); }); renderQueue(); };
  el('bNone').onclick = function () { selected.clear(); renderQueue(); };
  el('bPause').onclick = async function () { var r = await run('bulk_action', null, { sub_action: 'pause', job_ids: Array.from(selected) }); toast('Paused ' + (r.count || 0) + ' transfer(s)', 'success'); };
  el('bResume').onclick = async function () { var r = await run('bulk_action', null, { sub_action: 'resume', job_ids: Array.from(selected) }); toast('Resumed ' + (r.count || 0) + ' transfer(s)', 'success'); };
  el('bZip').onclick = function () { saveToDevice(Array.from(selected), 'kyoko_selected.zip'); };
  el('bRemove').onclick = async function () {
    var ok = await dialog({ title: 'Remove ' + selected.size + ' transfer(s)?', danger: true, confirm: 'Remove', html: '<label class="sw-label"><span class="sw"><input type="checkbox" id="rmFiles"><i></i></span><span>Also delete downloaded files from disk</span></label>' });
    if (!ok) return; var del = !!document.getElementById('rmFiles').checked;
    var r = await run('bulk_action', null, { sub_action: 'remove', job_ids: Array.from(selected), delete_files: del }); selected.clear(); toast('Removed ' + (r.count || 0) + ' transfer(s)', 'success');
  };
  el('btnAlt').onclick = async function () { var cur = !!(st && st.alt_speed_enabled); var r = await run('toggle_alt_speed', null, { enabled: !cur }); if (r.ok) toast(!cur ? 'Alternative speed limit on' : 'Alternative speed limit off', 'success'); };
  el('btnSearch').onclick = openSearch;
  var mount = el('btnMount'); if (mount) mount.onclick = async function () { var r = await run('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Drive mount failed', r.ok ? 'success' : 'error'); };
  $$('[data-close]').forEach(function (b) { b.onclick = closeDrawers; }); el('drawerBg').onclick = closeDrawers;
  el('offRetry').onclick = poll;
  bindSearch(el('sSearchWrap'), function () { runSearch(1); }, 320);
  el('sInput').addEventListener('keydown', function (e) { if (e.key === 'Enter') runSearch(1); });
  el('sSeeders').addEventListener('change', function () { if (el('sInput').value.trim() && sMode === 'index') runSearch(1); });
  el('sPrev').onclick = function () { runSearch(sPage - 1); }; el('sNext').onclick = function () { runSearch(sPage + 1); };
  el('sUrlBtn').onclick = function () { var p = el('sCustom'); p.classList.toggle('hidden'); el('sUrlBtn').classList.toggle('active', !p.classList.contains('hidden')); if (!p.classList.contains('hidden')) el('sUrl').focus(); };
  el('sUrlGo').onclick = runCustom;
  el('sUrl').addEventListener('keydown', function (e) { if (e.key === 'Enter') runCustom(); });
  el('sSeeders').value = String(S.min_seeders_default || 0);

  runSearch(0);
  poll(); setInterval(poll, 1800);
  if (new URLSearchParams(location.search).get('search') === '1') openSearch();
})();
"""


def build_ui_html(port, token, standalone=True, default_theme="dark", time_format="12h", settings=None):
    s = dict(settings or {})
    s.setdefault("theme", default_theme)
    s.setdefault("time_format", time_format)
    daemon_cmd = f"python3 kyoko.py --daemon --port {port}"
    colab_btn = (
        f'<button class="btn" id="btnMount" type="button">{icon("colab", 16)}<span>Mount Drive</span></button>'
        if IN_COLAB else ""
    )
    right = (
        f'<button type="button" class="icon-btn" id="btnAlt" aria-label="Alternative speed limit" title="Alternative speed limit">{icon("gauge", 19)}</button>'
        f'<button type="button" class="icon-btn" id="btnSearch" aria-label="Search torrents" title="Search torrents">{icon("search", 19)}</button>'
    )
    if not standalone:
        right = f'<button class="hidden" id="btnAlt"></button><button class="hidden" id="btnSearch"></button>'

    def kpi(label, ico, vid, sub):
        return (f'<div class="stat"><div class="stat-label"><span>{label}</span>{icon(ico, 15)}</div>'
                f'<div class="stat-value" id="{vid}">--</div><div class="stat-sub" id="{vid}Sub">{sub}</div></div>')

    body = f"""
<div class="page wide">
  <div class="page-head">
    <div><h1 class="page-title">Dashboard</h1><p class="page-sub">Live transfers, search and file control for your local engine.</p></div>
    <div class="page-actions"><span class="badge"><span class="live-dot" id="liveDot"></span><span id="liveTxt">Live</span></span></div>
  </div>
  <div class="banner err hidden" id="offline" role="alert"><div class="b-l">{icon("triangle-alert", 18)}<span><strong>Local engine unreachable.</strong> Start it with <code>{html_lib.escape(daemon_cmd)}</code></span></div><button class="btn sm" id="offRetry" type="button">Retry</button></div>

  <section class="kpis" aria-label="Live telemetry">
    {kpi("Download", "download", "kDl", "Peak 0 B/s")}
    {kpi("Upload", "upload", "kUl", "No limit")}
    {kpi("Queue", "layers", "kAct", "0 queued")}
    {kpi("Completed", "circle-check", "kDone", "0 B this session")}
    {kpi("Free space", "hard-drive", "kDisk", "")}
    <div class="stat"><div class="stat-label"><span>Throughput</span>{icon("zap", 15)}</div>
      <svg class="kpi-spark" viewBox="0 0 120 34" preserveAspectRatio="none" aria-hidden="true"><path id="sparkFill" fill="var(--accent-soft)" d="M0 34H120V34Z"/><path id="sparkLine" fill="none" stroke="var(--accent)" stroke-width="1.8" stroke-linejoin="round" vector-effect="non-scaling-stroke" d="M0 34H120"/></svg></div>
  </section>

  <section class="composer" id="composer">
    <textarea id="magnetIn" rows="3" aria-label="Magnet links, info hashes or .torrent URLs" placeholder="Paste magnet links, info hashes or .torrent URLs — one per line. You can also drop .torrent files here."></textarea>
    <input type="file" id="torrentFile" accept=".torrent" multiple class="hidden">
    <div class="composer-bar">
      <div class="cluster">
        <button class="btn" id="btnImport" type="button">{icon("file-up", 16)}<span>Import .torrent</span></button>
        <button class="btn" id="btnPaste" type="button">{icon("clipboard-paste", 16)}<span>Paste</span></button>
        <select id="addCat" aria-label="Category" data-w="140px"></select>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="addSeq"><i></i></span><span>Sequential</span></label>
        <label class="sw-label"><span class="sw"><input type="checkbox" id="addPaused"><i></i></span><span>Start paused</span></label>
        {colab_btn}
      </div>
      <button class="btn accent" id="btnAddQ" type="button">{icon("plus", 16)}<span>Add to queue</span></button>
    </div>
  </section>

  <div class="toolbar">
    <div class="cluster">
      <div class="tabs" role="tablist">
        <button class="nav-pill active" data-tab="all" type="button">All <span class="n" id="n-all">0</span></button>
        <button class="nav-pill" data-tab="active" type="button">Active <span class="n" id="n-active">0</span></button>
        <button class="nav-pill" data-tab="paused" type="button">Paused <span class="n" id="n-paused">0</span></button>
        <button class="nav-pill" data-tab="done" type="button">Completed <span class="n" id="n-done">0</span></button>
        <button class="nav-pill" data-tab="error" type="button">Errors <span class="n" id="n-error">0</span></button>
      </div>
    </div>
    <div class="cluster">
      <select id="catFilter" aria-label="Filter by category" class="sm" data-w="150px"></select>
      <select id="sortBy" aria-label="Sort transfers" class="sm" data-w="140px"><option value="newest">Newest first</option><option value="speed">Speed</option><option value="progress">Progress</option><option value="size">Size</option><option value="name">Name</option></select>
      <div class="search" id="qSearchWrap"><span>{icon("search", 16)}</span><input id="qSearch" type="text" placeholder="Search transfers" aria-label="Search transfers" autocomplete="off"><button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button></div>
    </div>
  </div>
  <div class="cluster" style="margin-bottom:12px">
    <button class="btn sm hidden" id="btnPauseAll" type="button">{icon("pause", 14)}<span>Pause all</span></button>
    <button class="btn sm hidden" id="btnResumeAll" type="button">{icon("play", 14)}<span>Resume all</span></button>
    <button class="btn sm hidden" id="btnClear" type="button">{icon("trash-2", 14)}<span>Clear completed</span></button>
  </div>

  <div class="bulk hidden" id="bulk">
    <div class="cluster"><strong id="bulkN">0 selected</strong><button class="btn sm ghost" id="bAll" type="button">Select all visible</button><button class="btn sm ghost" id="bNone" type="button">Clear</button></div>
    <div class="cluster">
      <button class="btn sm" id="bPause" type="button">{icon("pause", 14)}<span>Pause</span></button>
      <button class="btn sm" id="bResume" type="button">{icon("play", 14)}<span>Resume</span></button>
      <button class="btn sm" id="bZip" type="button">{icon("file-archive", 14)}<span>Zip &amp; save</span></button>
      <button class="btn sm danger" id="bRemove" type="button">{icon("trash-2", 14)}<span>Remove</span></button>
    </div>
  </div>

  <div class="panel flush"><div id="queue"><div class="loader"><span class="dots"><i></i><i></i><i></i></span><span>Connecting to the engine…</span></div></div>
    <div class="pager hidden" id="qPager"><span id="qInfo"></span><div class="cluster"><button class="pager-btn" id="qPrev" type="button">{icon("chevron-left", 15)}<span>Previous</span></button><button class="pager-btn" id="qNext" type="button"><span>Next</span>{icon("chevron-right", 15)}</button></div></div>
  </div>
</div>

<div class="drawer-bg" id="drawerBg"></div>
<aside class="drawer" id="searchDrawer" aria-label="Search torrents">
  <div class="drawer-head"><h2 class="drawer-title">{icon("search", 20)}<span>Search torrents</span></h2><button class="icon-btn" type="button" data-close aria-label="Close">{icon("x", 19)}</button></div>
  <div class="drawer-body">
    <div class="sr-field"><label for="sInput">Search torrent</label>
      <div class="search block" id="sSearchWrap"><span>{icon("search", 16)}</span><input id="sInput" type="text" placeholder="Search torrent, e.g. ubuntu 24.04" autocomplete="off" aria-label="Search torrent"><button type="button" class="clear" aria-label="Clear">{icon("x", 14)}</button></div></div>
    <div class="sr-filters">
      <button class="btn sm" id="sUrlBtn" type="button">{icon("link", 14)}<span>Custom URL</span></button>
      <select id="sSeeders" class="sm" aria-label="Minimum seeders" data-w="150px"><option value="0">Seeders: any</option><option value="1">Seeders: 1+</option><option value="5">Seeders: 5+</option><option value="20">Seeders: 20+</option><option value="50">Seeders: 50+</option></select>
    </div>
    <div class="sr-custom hidden" id="sCustom">
      <div class="cluster" style="flex-wrap:nowrap"><input id="sUrl" class="input mono" type="text" placeholder="https://site/search?q={{query}} or a page with magnets" aria-label="Custom URL"><button class="btn sm accent" id="sUrlGo" type="button">{icon("globe", 14)}<span>Search URL</span></button></div>
      <label class="sw-label"><span class="sw"><input type="checkbox" id="sSave"><i></i></span><span>Save as a source (needs <span class="inline-code">{{query}}</span> in the URL)</span></label>
      <div class="chips" id="sSaved"></div>
    </div>
    <div class="text-muted" style="font-size:12.5px" id="sStatus"></div>
    <div id="sResults" style="display:flex;flex-direction:column;gap:10px"></div>
    <div class="pager hidden" id="sPager" style="padding-top:4px"><span id="sInfo"></span><div class="cluster"><button class="pager-btn" id="sPrev" type="button">{icon("chevron-left", 15)}<span>Previous</span></button><button class="pager-btn" id="sNext" type="button"><span>Next</span>{icon("chevron-right", 15)}</button></div></div>
  </div>
</aside>
<aside class="drawer" id="insp" aria-label="Transfer details">
  <div class="drawer-head"><h2 class="drawer-title">{icon("sliders-horizontal", 20)}<span>Transfer details</span></h2><button class="icon-btn" type="button" data-close aria-label="Close">{icon("x", 19)}</button></div>
  <div class="drawer-body"></div>
</aside>
"""
    return page_shell("Dashboard", "dashboard", body, DASH_JS, settings=s, token=token,
                      standalone=standalone, right_html=right)
