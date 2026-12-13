# kyoko/ui_settings_js.py — Client runtime for the Settings page.

SETTINGS_JS = r"""
(function () {
  var K = window.KYOKO, el = function (id) { return document.getElementById(id); };
  var base = {}, cats = [], rules = [], baseCats = '', baseRules = '', serverSettings = {};

  var DANGEROUS = {
    lan_enabled: { on: true, msg: 'Exposing Kyoko on your local network lets other devices on your LAN reach the web UI and API. Keep your access token private.' },
    allow_overwrite: { on: true, msg: 'Allowing file overwrites can replace existing files in your download folder without warning.' },
    strict_origin_guard: { on: false, msg: 'Disabling strict origin checks weakens CSRF protection against malicious websites.' },
    csp_strict: { on: false, msg: 'Disabling strict Content Security Policy relaxes script and resource restrictions.' },
    malware_magic_scan: { on: false, msg: 'Disabling executable header scanning turns off detection for disguised binaries.' }
  };

  function readCtl(c) {
    var kind = c.dataset.kind;
    if (kind === 'switch') return c.checked;
    if (kind === 'num') { return c.value === '' ? null : Number(c.value); }
    if (kind === 'select' && c.dataset.int) return Number(c.value);
    return c.value;
  }
  function writeCtl(c, v) {
    if (c.dataset.kind === 'switch') c.checked = !!v;
    else c.value = v == null ? '' : v;
    if (c.tagName === 'SELECT') refreshSelect(c);
    if (c.dataset.key === 'theme') syncThemeCards(c.value || 'dark');
  }
  function syncThemeCards(mode) {
    $$('#themePicker .theme-opt').forEach(function (b) { b.classList.toggle('active', b.dataset.themeVal === mode); });
  }
  function collect() {
    var out = {};
    $$('[data-key]').forEach(function (c) { if (!c.disabled) out[c.dataset.key] = readCtl(c); });
    return out;
  }
  function snapshotBase() { base = collect(); baseCats = JSON.stringify(cats); baseRules = JSON.stringify(rules); }
  function diff() {
    var cur = collect(), patch = {}, restart = false;
    Object.keys(cur).forEach(function (k) {
      if (JSON.stringify(cur[k]) !== JSON.stringify(base[k])) {
        patch[k] = cur[k];
        var c = document.querySelector('[data-key="' + k + '"]');
        if (c && c.dataset.restart) restart = true;
      }
    });
    if (JSON.stringify(cats) !== baseCats) patch.categories = cats.slice();
    if (JSON.stringify(rules) !== baseRules) patch.auto_cat_rules = rules.filter(function (r) { return r.ext.trim(); });
    return { patch: patch, restart: restart };
  }
  function isDirty() { return Object.keys(diff().patch).length > 0; }
  function refreshBar() {
    var d = diff(), n = Object.keys(d.patch).length;
    el('saveBar').classList.toggle('show', n > 0);
    el('dirtyTxt').textContent = n + ' unsaved change' + (n === 1 ? '' : 's');
  }

  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-theme-val]'); if (!b) return;
    var val = b.dataset.themeVal, inp = document.querySelector('[data-key="theme"]');
    if (inp) inp.value = val;
    syncThemeCards(val); applyTheme(val); refreshBar();
  });

  function updateNotifBadge() {
    var badge = el('notifPermBadge'); if (!badge) return;
    if (!('Notification' in window)) { badge.textContent = 'Unsupported'; return; }
    var p = Notification.permission;
    badge.textContent = p === 'granted' ? 'Allowed' : (p === 'denied' ? 'Blocked' : 'Permission needed');
    badge.className = 'badge ' + (p === 'granted' ? 'success' : (p === 'denied' ? 'bad' : 'warn'));
  }

  document.addEventListener('input', function (e) { if (e.target.closest && e.target.closest('#panels')) refreshBar(); });
  document.addEventListener('change', async function (e) {
    var c = e.target; if (!c.dataset || !c.dataset.key || c.disabled) return;
    var key = c.dataset.key;
    if (key === 'notify_browser_desktop' && c.checked) {
      if (!('Notification' in window)) { toast('Desktop notifications are not supported in this browser', 'error'); c.checked = false; }
      else if (Notification.permission === 'default') {
        var perm = await Notification.requestPermission();
        updateNotifBadge();
        if (perm !== 'granted') { toast('Browser notification permission was not granted', 'error'); c.checked = false; }
        else toast('Browser notifications enabled', 'success');
      } else if (Notification.permission === 'denied') { toast('Notifications are blocked in your browser site settings', 'error'); c.checked = false; }
      updateNotifBadge();
    }
    if (DANGEROUS[key] && c.checked === DANGEROUS[key].on) {
      var ok = await dialog({ title: 'Dangerous setting', text: DANGEROUS[key].msg, danger: true, confirm: c.checked ? 'Enable anyway' : 'Disable anyway' });
      if (!ok) c.checked = !c.checked;
    }
    refreshBar();
  });

  function syncSoundUi() {
    var name = el('soundNameVal').value;
    el('soundStatus').textContent = name ? ('Using ' + name) : 'Default chime (upload MP3, WAV, or OGG)';
    el('btnClearSound').classList.toggle('hidden', !name);
  }
  el('btnAddSound').onclick = function () { el('soundFile').click(); };
  el('soundFile').onchange = function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    if (f.size > 1.5 * 1024 * 1024) { toast('Audio file must be under 1.5 MB', 'error'); return; }
    var fr = new FileReader();
    fr.onload = function () { el('soundNameVal').value = f.name; el('soundB64Val').value = String(fr.result || ''); syncSoundUi(); refreshBar(); toast('Custom sound loaded — save changes to keep it', 'success'); };
    fr.readAsDataURL(f);
  };
  el('btnClearSound').onclick = function () { el('soundNameVal').value = ''; el('soundB64Val').value = ''; syncSoundUi(); refreshBar(); };
  el('btnTestSound').onclick = function () { playNotifySound(el('soundB64Val').value || ''); };

  async function saveChanges() {
    var d = diff(); if (!Object.keys(d.patch).length) return true;
    var b = el('save'); b.disabled = true;
    var r = await api('settings', d.patch); b.disabled = false;
    if (!r.ok) { toast(r.error || 'Could not save settings', 'error'); return false; }
    serverSettings = r.settings || serverSettings;
    K.settings = Object.assign(K.settings || {}, serverSettings);
    K.timeFormat = serverSettings.time_format || K.timeFormat;
    if (window.postExtToken) window.postExtToken();
    snapshotBase(); refreshBar();
    toast(r.restart_needed ? 'Saved. Restart Kyoko for engine/network changes.' : 'Settings saved', 'success');
    return true;
  }
  function discardChanges() {
    $$('[data-key]').forEach(function (c) { if (!c.disabled) writeCtl(c, base[c.dataset.key]); });
    cats = JSON.parse(baseCats); rules = JSON.parse(baseRules);
    renderCats(); renderRules(); syncSoundUi(); applyTheme(base.theme || 'dark'); refreshBar();
  }
  el('save').onclick = saveChanges;
  el('discard').onclick = function () { discardChanges(); toast('Changes discarded'); };

  window.addEventListener('beforeunload', function (e) { if (isDirty()) { e.preventDefault(); e.returnValue = ''; } });
  document.addEventListener('click', function (e) {
    var a = e.target.closest('a[href]');
    if (!a || !isDirty()) return;
    var href = a.getAttribute('href');
    if (!href || href.charAt(0) === '#' || a.target === '_blank' || e.metaKey || e.ctrlKey || e.shiftKey) return;
    e.preventDefault();
    dialog({ title: 'Unsaved changes', text: 'Save or discard your settings before leaving this page.', cancel: 'Stay', confirm: 'Save & leave', extraBtn: { label: 'Discard & leave', cls: 'danger', value: 'discard' } })
      .then(async function (res) {
        if (res === true) { if (await saveChanges()) location.href = href; }
        else if (res === 'discard') { discardChanges(); location.href = href; }
      });
  }, true);

  var mode = 'standard';
  try { mode = localStorage.getItem('kyoko-settings-mode') || 'standard'; } catch (e) {}
  function setMode(m) {
    mode = m === 'advanced' ? 'advanced' : 'standard';
    document.body.classList.toggle('mode-standard', mode === 'standard');
    var b = el('modeBtn');
    b.innerHTML = I(mode === 'standard' ? 'sliders-horizontal' : 'cpu', 16) + '<span>' + (mode === 'standard' ? 'Switch to Advanced settings' : 'Switch to Standard settings') + '</span>';
    b.classList.toggle('active', mode === 'advanced');
    try { localStorage.setItem('kyoko-settings-mode', mode); } catch (e) {}
    filter(el('setQ').value);
  }
  el('modeBtn').onclick = function () { setMode(mode === 'standard' ? 'advanced' : 'standard'); };

  function filter(q) {
    var m = makeMatcher(q), any = false, active = !!String(q || '').trim();
    $$('.set-panel').forEach(function (p) {
      var panelHidden = mode === 'standard' && p.classList.contains('adv-only'), hits = 0;
      $$('.row', p).forEach(function (r) {
        var rowAdv = mode === 'standard' && r.classList.contains('adv-only');
        var ok = !active || m(r.dataset.hay || '');
        r.style.display = ok ? '' : 'none';
        if (ok && !rowAdv) hits++;
      });
      var showPanel = !panelHidden && (!active || hits > 0 || m(p.querySelector('.panel-title').textContent));
      p.style.display = showPanel ? '' : 'none';
      if (showPanel) any = true;
    });
    el('noMatch').classList.toggle('hidden', any);
  }
  bindSearch(el('setSearch'), filter, 120);

  el('pickDir').onclick = async function () {
    var i = document.querySelector('[data-key="download_dir"]');
    var p = await pickPath({ start: i ? i.value : '', title: 'Select download folder' });
    if (p && i) { i.value = p; refreshBar(); }
  };

  var SC_LABELS = [
    ['go_home', 'Go to Home'], ['go_hub', 'Go to Hub'], ['go_upload', 'Go to Upload'],
    ['go_history', 'Go to History'], ['go_settings', 'Go to Settings'], ['focus_search', 'Focus page search'],
    ['open_search', 'Open Search torrents'], ['add_magnet', 'Focus magnet input (Hub)'], ['import_torrent', 'Import .torrent (Hub)']
  ];
  var shortcuts = {};
  function renderShortcuts() {
    var box = el('scList'); if (!box) return;
    box.innerHTML = SC_LABELS.map(function (pair) {
      var k = pair[0], label = pair[1], val = shortcuts[k] || (K.shortcuts && K.shortcuts[k]) || '';
      return '<div class="row" data-hay="keyboard shortcut ' + esc(label.toLowerCase()) + ' ' + esc(val.toLowerCase()) + '"><div class="row-main"><div class="row-title">' + esc(label) + '</div></div><div class="row-ctl"><button type="button" class="btn sm sc-btn" data-sc-key="' + esc(k) + '">' + esc(val || 'Unset') + '</button></div></div>';
    }).join('');
  }
  async function loadShortcutsPanel() {
    var r = await act('get_shortcuts');
    if (r && r.ok && r.shortcuts) { shortcuts = Object.assign({}, r.shortcuts); K.shortcuts = Object.assign(K.shortcuts || {}, shortcuts); }
    renderShortcuts();
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-sc-key]'); if (!b) return;
    var key = b.dataset.scKey;
    $$('.sc-btn.recording').forEach(function (x) { x.classList.remove('recording'); });
    b.classList.add('recording'); b.textContent = 'Press key…'; window.__recordingShortcut = true;
    function finish(combo) {
      window.__recordingShortcut = false; document.removeEventListener('keydown', onKey, true); b.classList.remove('recording');
      if (combo) {
        shortcuts[key] = combo; K.shortcuts = Object.assign(K.shortcuts || {}, shortcuts); b.textContent = combo;
        act('save_shortcuts', { shortcuts: shortcuts }).then(function (r) { toast(r.ok ? 'Shortcut updated' : (r.error || 'Could not save shortcut'), r.ok ? 'success' : 'error'); });
      } else b.textContent = shortcuts[key] || 'Unset';
    }
    function onKey(ev) {
      ev.preventDefault(); ev.stopPropagation();
      if (ev.key === 'Escape') { finish(null); return; }
      var parts = [];
      if (ev.ctrlKey || ev.metaKey) parts.push('ctrl');
      if (ev.altKey) parts.push('alt');
      if (ev.shiftKey && ev.key.length > 1) parts.push('shift');
      var k = (ev.key || '').toLowerCase();
      if (['control', 'meta', 'alt', 'shift'].indexOf(k) >= 0) return;
      if (k === ' ') k = 'space';
      parts.push(k); finish(parts.join('+'));
    }
    document.addEventListener('keydown', onKey, true);
  });
  el('scReset').onclick = async function () {
    if (!await dialog({ title: 'Reset keyboard shortcuts?', confirm: 'Reset' })) return;
    var r = await act('reset_shortcuts');
    if (r.ok && r.shortcuts) { shortcuts = Object.assign({}, r.shortcuts); K.shortcuts = Object.assign({}, shortcuts); renderShortcuts(); toast('Shortcuts reset to defaults', 'success'); }
  };

  function renderCats() {
    el('catChips').innerHTML = cats.map(function (c) {
      return '<span class="chip">' + I('tag', 13) + esc(c) + (c === 'Default' ? '' : '<button type="button" class="x" data-rmcat="' + esc(c) + '" aria-label="Remove ' + esc(c) + '">' + I('x', 12) + '</button>') + '</span>';
    }).join('');
  }
  function addCat() {
    var v = el('catNew').value.trim(); if (!v) return;
    if (cats.indexOf(v) > -1) { toast('Category already exists', 'error'); return; }
    cats.push(v); el('catNew').value = ''; renderCats(); renderRules(); fillRssCats(); refreshBar();
  }
  el('catAdd').onclick = addCat; el('catNew').addEventListener('keydown', function (e) { if (e.key === 'Enter') addCat(); });
  document.addEventListener('click', function (e) {
    var r = e.target.closest('[data-rmcat]'); if (r) { cats = cats.filter(function (c) { return c !== r.dataset.rmcat; }); rules.forEach(function (x) { if (x.category === r.dataset.rmcat) x.category = 'Default'; }); renderCats(); renderRules(); fillRssCats(); refreshBar(); }
    var d = e.target.closest('[data-rmrule]'); if (d) { rules.splice(Number(d.dataset.rmrule), 1); renderRules(); refreshBar(); }
  });
  function renderRules() {
    var box = el('ruleList');
    box.innerHTML = rules.length ? rules.map(function (r, i) {
      return '<div class="rule-row"><input class="input mono" data-rext="' + i + '" value="' + esc(r.ext) + '" placeholder="mkv,mp4,avi" aria-label="File extensions"><select data-rcat="' + i + '" aria-label="Category">' + cats.map(function (c) { return '<option value="' + esc(c) + '"' + (c === r.category ? ' selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select><button class="icon-btn sm" type="button" data-rmrule="' + i + '" aria-label="Remove rule">' + I('trash-2', 16) + '</button></div>';
    }).join('') : '<div class="text-muted" style="font-size:13px">No rules yet.</div>';
  }
  document.addEventListener('input', function (e) { var i = e.target.dataset && e.target.dataset.rext; if (i != null) { rules[Number(i)].ext = e.target.value; refreshBar(); } });
  document.addEventListener('change', function (e) { var i = e.target.dataset && e.target.dataset.rcat; if (i != null) { rules[Number(i)].category = e.target.value; refreshBar(); } });
  el('ruleAdd').onclick = function () { rules.push({ ext: '', category: cats[0] || 'Default' }); renderRules(); refreshBar(); };

  function renderSources() {
    var list = serverSettings.custom_search_urls || [], box = el('srcList');
    box.innerHTML = list.length ? list.map(function (c) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(c.name) + '</div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(c.url) + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmsrc="' + esc(c.id) + '">' + I('trash-2', 14) + '<span>Remove</span></button></div></div>';
    }).join('') : '<div class="text-muted" style="font-size:13px;padding:4px 0">No custom sources yet.</div>';
  }
  el('srcAdd').onclick = async function () {
    var r = await act('add_custom_search', { name: el('srcName').value, url: el('srcUrl').value });
    if (!r.ok) { toast(r.error || 'Could not add source', 'error'); return; }
    serverSettings.custom_search_urls = r.custom_search_urls; el('srcName').value = ''; el('srcUrl').value = ''; renderSources(); toast('Source added', 'success');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmsrc]'); if (!b) return;
    var r = await act('remove_custom_search', { id: b.dataset.rmsrc });
    if (r.ok) { serverSettings.custom_search_urls = r.custom_search_urls; renderSources(); toast('Source removed', 'success'); }
  });

  function fillRssCats() { var s = el('rssCat'); if (s) s.innerHTML = cats.map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join(''); }
  function renderRss() {
    var list = serverSettings.rss_feeds || [], box = el('rssList');
    box.innerHTML = list.length ? list.map(function (f) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(f.name) + ' <span class="badge">' + esc(f.category || 'Default') + '</span></div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(f.url) + (f.pattern ? ' · ' + esc(f.pattern) : '') + '</div><div class="row-desc">Matched ' + (f.matched || 0) + ' · last checked ' + (f.last_checked ? fmtDate(f.last_checked) : 'never') + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmrss="' + esc(f.id) + '">' + I('trash-2', 14) + '<span>Remove</span></button></div></div>';
    }).join('') : '<div class="text-muted" style="font-size:13px;padding:4px 0">No feeds yet.</div>';
  }
  el('rssAdd').onclick = async function () {
    var r = await act('add_rss', { name: el('rssName').value, url: el('rssUrl').value, pattern: el('rssPat').value, category: el('rssCat').value });
    if (!r.ok) { toast(r.error || 'Could not add feed', 'error'); return; }
    var s = await api('settings', {}); serverSettings = s.settings || serverSettings; el('rssName').value = el('rssUrl').value = el('rssPat').value = ''; renderRss(); toast('Feed added', 'success');
  };
  el('rssPoll').onclick = async function () {
    toast('Checking feeds…'); var r = await act('poll_rss'); var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss();
    toast(r.ok ? ((r.added || 0) + ' new item(s) queued') : (r.error || 'Check failed'), r.ok ? 'success' : 'error');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmrss]'); if (!b) return;
    var r = await act('remove_rss', { feed_id: b.dataset.rmrss });
    if (r.ok) { var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss(); toast('Feed removed', 'success'); }
  });

  async function driveState() {
    var p = await api('poll', {}), box = el('driveState');
    if (!K.inColab) { box.textContent = 'Not running in Google Colab, so Drive copying is inactive.'; return; }
    var on = !!(p && p.drive_mounted);
    box.textContent = on ? 'Drive is mounted' + (p.drive_free ? ' · ' + fmtBytes(p.drive_free) + ' free' : '') : 'Drive is not mounted yet.';
    el('driveMount').classList.toggle('hidden', on);
    el('driveSync').classList.toggle('hidden', !on);
  }
  el('driveMount').onclick = async function () { var r = await act('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Could not mount Drive', r.ok ? 'success' : 'error'); driveState(); };
  el('driveSync').onclick = async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Syncing ' + (r.started || 0) + ' item(s) to Drive' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); };

  var tokShown = false, tok = '';
  async function loadTok() { var r = await api('security_info', {}); if (r.ok) { tok = r.token_full || ''; el('tokVal').value = tok; } }
  el('tokEye').onclick = function () { tokShown = !tokShown; el('tokVal').type = tokShown ? 'text' : 'password'; };
  el('tokCopy').onclick = function () { copyText(tok).then(function (ok) { toast(ok ? 'Token copied' : 'Copy failed', ok ? 'success' : 'error'); }); };
  el('tokRot').onclick = async function () {
    if (!await dialog({ title: 'Rotate access token?', text: 'Other tabs and extensions will reconnect with the new token.', confirm: 'Rotate', danger: true })) return;
    var r = await api('rotate_token', {}); if (r.ok) { tok = r.token; K.token = r.token; el('tokVal').value = tok; toast('Token rotated', 'success'); } else toast(r.error || 'Could not rotate', 'error');
  };
  el('rsaRot').onclick = async function () { if (!await dialog({ title: 'Generate new signing key?', confirm: 'Generate' })) return; var r = await api('rotate_rsa', {}); toast(r.ok ? 'New signing key created' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); };
  el('secLog').onclick = async function () {
    var r = await api('security_logs', {}); var lines = (r.logs || []).slice(-120).reverse();
    dialog({ title: 'Security log', wide: true, flushHead: true, hideCancel: true, confirm: 'Close', html: '<div class="codeblock"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.join('\n')) : 'No events recorded yet.') + '</pre></div>' });
  };

  function saveFile(name, obj) { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000); }
  var importMode = 'settings';
  var actions = {
    exportSettings: async function () { var r = await act('export_settings'); if (r.ok) { saveFile('kyoko-settings.json', r.config); toast('Settings exported', 'success'); } else toast(r.error || 'Export failed', 'error'); },
    importSettings: function () { importMode = 'settings'; el('importFile').click(); },
    e2eeImport: function () { importMode = 'vault'; el('importFile').click(); },
    e2eeExport: async function () {
      if (!await dialog({ title: 'Create encrypted backup', text: 'Choose a passphrase to protect this vault.', confirm: 'Create backup', html: '<div class="field"><label for="bkPass">Passphrase</label><input id="bkPass" class="input" type="password" autocomplete="new-password"></div>' })) return;
      var pass = document.getElementById('bkPass').value; if (pass.length < 8) { toast('Use at least 8 characters', 'error'); return; }
      var r = await act('export_e2ee_backup', { passphrase: pass }); if (r.ok) { saveFile('kyoko-backup.enc.json', r.vault || r); toast('Backup created', 'success'); } else toast(r.error || 'Backup failed', 'error');
    },
    clearHistory: async function () { if (!await dialog({ title: 'Clear transfer history?', text: 'Downloaded files stay on disk.', danger: true, confirm: 'Clear history' })) return; var r = await act('clear_history'); toast(r.ok ? 'History cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    clearSearches: async function () { if (!await dialog({ title: 'Clear search history?', danger: true, confirm: 'Clear' })) return; var r = await act('clear_search_history'); toast(r.ok ? 'Search history cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    cookiePrefs: function () { openCookiePrefs(); },
    viewLog: async function () {
      var r = await act('get_logs');
      var lines = (r.logs || []).map(function (l) { return typeof l === 'string' ? l : ((l.time || l.ts || '') + ' ' + (l.level || '') + ' ' + (l.msg || l.message || JSON.stringify(l))); });
      dialog({ title: 'Engine log', wide: true, flushHead: true, hideCancel: true, confirm: 'Close', html: '<div class="codeblock"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.slice(-150).join('\n')) : 'No messages yet.') + '</pre></div>' });
    },
    resetSettings: async function () { if (!await dialog({ title: 'Reset all settings?', text: 'Transfers and history stay intact.', danger: true, confirm: 'Reset' })) return; var r = await act('reset_settings'); if (r.ok) { toast('Settings reset', 'success'); setTimeout(function () { location.reload(); }, 600); } else toast(r.error || 'Reset failed', 'error'); },
    deleteAll: async function () { if (!await dialog({ title: 'Delete all Kyoko data?', text: 'History, searches, uploads, and temp archives will be deleted.', danger: true, confirm: 'Delete' })) return; var r = await act('delete_all_user_data'); toast(r.ok ? 'Data deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    panic: async function () { if (!await dialog({ title: 'Run panic wipe?', text: 'Erases history, logs, and local keys immediately.', danger: true, confirm: 'Wipe now' })) return; var r = await act('panic_wipe'); toast(r.ok ? 'Local traces wiped' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); }
  };
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-do]'); if (b && actions[b.dataset.do]) actions[b.dataset.do](); });
  el('importFile').addEventListener('change', async function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    var data; try { data = JSON.parse(await f.text()); } catch (err) { toast('Invalid JSON file', 'error'); return; }
    if (importMode === 'vault') {
      if (!await dialog({ title: 'Restore encrypted backup', confirm: 'Restore', html: '<div class="field"><label for="rsPass">Passphrase</label><input id="rsPass" class="input" type="password" autocomplete="off"></div>' })) return;
      var r = await act('import_e2ee_backup', { vault: data, passphrase: document.getElementById('rsPass').value });
      toast(r.ok ? 'Backup restored' : (r.error || 'Wrong passphrase or damaged file'), r.ok ? 'success' : 'error');
      if (r.ok) setTimeout(function () { location.reload(); }, 700);
    } else {
      var r2 = await act('import_settings', { config: data });
      toast(r2.ok ? 'Settings imported' : (r2.error || 'Import failed'), r2.ok ? 'success' : 'error');
      if (r2.ok) setTimeout(function () { location.reload(); }, 600);
    }
  });

  async function load() {
    var r = await api('settings', {});
    if (r && r.ok && r.settings) { serverSettings = r.settings; K.settings = Object.assign(K.settings || {}, r.settings); }
    var s = serverSettings;
    $$('[data-key]').forEach(function (c) { if (!c.disabled && s[c.dataset.key] !== undefined) writeCtl(c, s[c.dataset.key]); });
    cats = (s.categories || ['Default']).slice();
    rules = (s.auto_cat_rules || []).map(function (x) { return { ext: x.ext || '', category: x.category || 'Default' }; });
    renderCats(); renderRules(); renderSources(); renderRss(); fillRssCats(); syncSoundUi(); updateNotifBadge();
    snapshotBase(); refreshBar(); driveState(); loadTok(); loadShortcutsPanel();
  }

  setMode(mode); load();
})();
"""
