# kyoko/ui_settings_js.py — Client runtime for Claude-style 2-pane Settings:
# live search popover with <mark class="hl-match"> & keyboard nav, instant auto-save,
# inline validation, Local Hub RPC status, shortcuts rebinding, and typed-confirm Danger Zone.

SETTINGS_JS = r"""
(function () {
  var K = window.KYOKO, el = function (id) { return document.getElementById(id); };
  var cats = [], rules = [], serverSettings = {}, INDEX = window.__SETTINGS_INDEX || [];
  var DANGEROUS = {
    lan_enabled: { on: true, msg: 'Exposing Kyoko on your LAN lets other devices reach the web UI and API. Keep your RPC token private.' },
    allow_overwrite: { on: true, msg: 'Allowing file overwrites can replace existing files in your download folder without warning.' },
    strict_origin_guard: { on: false, msg: 'Disabling strict origin checks weakens CSRF protection against untrusted sites.' },
    csp_strict: { on: false, msg: 'Disabling strict Content Security Policy relaxes script restrictions.' },
    malware_magic_scan: { on: false, msg: 'Disabling executable header scanning turns off detection for disguised binaries.' }
  };

  function readCtl(c) {
    var k = c.dataset.kind;
    if (k === 'switch') return c.checked;
    if (k === 'num') return c.value === '' ? null : Number(c.value);
    if (k === 'select' && c.dataset.int) return Number(c.value);
    return c.value;
  }
  function writeCtl(c, v) {
    if (c.dataset.kind === 'switch') c.checked = !!v; else c.value = v == null ? '' : v;
    if (c.tagName === 'SELECT') refreshSelect(c);
    if (c.dataset.key === 'theme') syncThemeCards(c.value || 'dark');
  }
  function syncThemeCards(m) { $$('#themePicker .theme-opt').forEach(function (b) { b.classList.toggle('active', b.dataset.themeVal === m); }); }
  function setErr(key, msg) { var b = document.querySelector('[data-err-for="' + key + '"]'); if (b) { b.textContent = msg || ''; b.classList.toggle('show', !!msg); } }
  function validateCtl(c) {
    var key = c.dataset.key, val = readCtl(c);
    if (c.dataset.kind === 'num' && val != null) {
      var mn = c.min !== '' ? Number(c.min) : null, mx = c.max !== '' ? Number(c.max) : null;
      if (isNaN(val) || (mn != null && val < mn) || (mx != null && val > mx)) { setErr(key, 'Enter a value between ' + mn + ' and ' + mx + '.'); return false; }
    }
    setErr(key, ''); return true;
  }
  async function persistPatch(patch, restartHint) {
    var r = await api('settings', patch);
    if (!r.ok) { toast(r.error || 'Could not save setting', 'error'); return false; }
    serverSettings = r.settings || serverSettings;
    K.settings = Object.assign(K.settings || {}, serverSettings);
    K.timeFormat = serverSettings.time_format || K.timeFormat;
    if (window.postExtToken) window.postExtToken();
    toast((r.restart_needed || restartHint) ? 'Saved · Restart Kyoko to apply' : 'Saved', 'success');
    return true;
  }

  /* Category Navigation */
  function activateCategory(catId) {
    if (!document.querySelector('[data-cat-pane="' + catId + '"]')) catId = 'general';
    $$('[data-set-cat]').forEach(function (b) { b.classList.toggle('active', b.dataset.setCat === catId); });
    $$('[data-cat-pane]').forEach(function (p) { p.classList.toggle('active', p.dataset.catPane === catId); });
  }
  document.addEventListener('click', function (e) {
    var nav = e.target.closest('[data-set-cat]');
    if (nav) { activateCategory(nav.dataset.setCat); return; }
    var tb = e.target.closest('[data-theme-val]');
    if (tb) {
      var val = tb.dataset.themeVal, inp = document.querySelector('[data-key="theme"]');
      if (inp) inp.value = val;
      syncThemeCards(val); applyTheme(val); persistPatch({ theme: val }, false);
    }
  });

  /* Live Search Popover (#settingsSearchPopover) */
  var setQ = el('setQ'), setSearch = el('setSearch'), setQClear = el('setQClear'), pop = el('settingsSearchPopover');
  var popMatches = [], popIdx = -1;
  function hl(text, q) {
    var safe = esc(text), t = (q || '').trim();
    return t ? safe.replace(new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'), '<mark class="hl-match">$1</mark>') : safe;
  }
  function closePop() { pop.setAttribute('data-open', 'false'); setQ.setAttribute('aria-expanded', 'false'); popIdx = -1; }
  function renderPop(query) {
    var q = (query || '').trim(), ql = q.toLowerCase();
    setSearch.classList.toggle('has-value', q.length > 0);
    if (!ql) { closePop(); return; }
    popMatches = INDEX.filter(function (it) {
      if (mode === 'standard' && it.adv) return false;
      return it.catLabel.toLowerCase().indexOf(ql) > -1 || it.label.toLowerCase().indexOf(ql) > -1 ||
        (it.desc && it.desc.toLowerCase().indexOf(ql) > -1) || it.field.toLowerCase().indexOf(ql) > -1;
    }).slice(0, 8);
    popIdx = popMatches.length ? 0 : -1;
    pop.innerHTML = popMatches.length ? popMatches.map(function (m, i) {
      return '<button type="button" class="spop-row' + (i === 0 ? ' kb' : '') + '" role="option" data-pop-i="' + i + '">' +
        '<span class="spop-ico">' + m.ico + '</span><span class="spop-text"><span class="spop-cat">' + hl(m.catLabel, q) + '</span>' +
        '<span class="spop-sub">' + hl(m.label, q) + '</span></span></button>';
    }).join('') : '<div class="spop-empty">No matching settings for "' + esc(q) + '"</div>';
    pop.setAttribute('data-open', 'true'); setQ.setAttribute('aria-expanded', 'true');
  }
  function jumpToMatch(m) {
    if (!m) return;
    closePop(); activateCategory(m.cat);
    requestAnimationFrame(function () {
      var row = document.querySelector('[data-setting-row="' + m.field + '"]');
      if (!row) return;
      row.scrollIntoView({ behavior: 'smooth', block: 'center' });
      row.classList.remove('row-flash'); void row.offsetWidth; row.classList.add('row-flash');
      setTimeout(function () { row.classList.remove('row-flash'); }, 1200);
    });
  }
  setQ.addEventListener('input', function () { renderPop(setQ.value); });
  setQ.addEventListener('focus', function () { if (setQ.value.trim()) renderPop(setQ.value); });
  setQClear.addEventListener('click', function () { setQ.value = ''; renderPop(''); setQ.focus(); });
  setQ.addEventListener('keydown', function (e) {
    if (pop.getAttribute('data-open') !== 'true') return;
    if (e.key === 'Escape') { e.preventDefault(); closePop(); return; }
    if (!popMatches.length) return;
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      e.preventDefault();
      popIdx = e.key === 'ArrowDown' ? (popIdx + 1) % popMatches.length : (popIdx - 1 + popMatches.length) % popMatches.length;
      $$('.spop-row', pop).forEach(function (r, i) { r.classList.toggle('kb', i === popIdx); });
      var active = pop.querySelector('.spop-row.kb'); if (active) active.scrollIntoView({ block: 'nearest' });
    } else if (e.key === 'Enter') { e.preventDefault(); jumpToMatch(popMatches[popIdx >= 0 ? popIdx : 0]); }
  });
  pop.addEventListener('click', function (e) { var r = e.target.closest('[data-pop-i]'); if (r) jumpToMatch(popMatches[Number(r.dataset.popI)]); });
  document.addEventListener('click', function (e) { if (!e.target.closest('.set-search-wrap')) closePop(); });

  /* Auto-Save Controls */
  function updateNotifBadge() {
    var b = el('notifPermBadge'); if (!b) return;
    if (!('Notification' in window)) { b.textContent = 'Unsupported'; return; }
    var p = Notification.permission;
    b.textContent = p === 'granted' ? 'Allowed' : (p === 'denied' ? 'Blocked' : 'Needs permission');
    b.className = 'badge ' + (p === 'granted' ? 'success' : (p === 'denied' ? 'bad' : 'warn'));
  }
  document.addEventListener('change', async function (e) {
    var c = e.target; if (!c.dataset || !c.dataset.key || c.disabled) return;
    var key = c.dataset.key;
    if (key === 'notify_browser_desktop' && c.checked) {
      if (!('Notification' in window)) { toast('Desktop notifications not supported', 'error'); c.checked = false; return; }
      if (Notification.permission === 'default') {
        var perm = await Notification.requestPermission(); updateNotifBadge();
        if (perm !== 'granted') { toast('Browser notification permission denied', 'error'); c.checked = false; return; }
      } else if (Notification.permission === 'denied') { toast('Notifications blocked in browser settings', 'error'); c.checked = false; return; }
      updateNotifBadge();
    }
    if (DANGEROUS[key] && c.checked === DANGEROUS[key].on) {
      var ok = await dialog({ title: 'Confirm setting change', text: DANGEROUS[key].msg, danger: true, confirm: c.checked ? 'Enable' : 'Disable' });
      if (!ok) { c.checked = !c.checked; return; }
    }
    if (!validateCtl(c)) return;
    var patch = {}; patch[key] = readCtl(c);
    await persistPatch(patch, !!c.dataset.restart);
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target && e.target.dataset && e.target.dataset.key && e.target.tagName === 'INPUT') e.target.blur(); });

  /* Standard vs Advanced Mode */
  var mode = 'standard';
  try { mode = localStorage.getItem('kyoko-settings-mode') || 'standard'; } catch (e) {}
  function setMode(m) {
    mode = m === 'advanced' ? 'advanced' : 'standard';
    document.body.classList.toggle('mode-standard', mode === 'standard');
    var b = el('modeBtn');
    b.innerHTML = I(mode === 'standard' ? 'sliders-horizontal' : 'cpu', 15) + '<span>' + (mode === 'standard' ? 'Switch to Advanced settings' : 'Switch to Standard settings') + '</span>';
    b.classList.toggle('active', mode === 'advanced');
    try { localStorage.setItem('kyoko-settings-mode', mode); } catch (e) {}
    if (setQ.value.trim()) renderPop(setQ.value);
  }
  el('modeBtn').onclick = function () { setMode(mode === 'standard' ? 'advanced' : 'standard'); };

  /* Sound, Folder Picker, Hub Status */
  function syncSoundUi() {
    var name = el('soundNameVal').value;
    el('soundStatus').textContent = name ? ('Using ' + name) : 'Default chime (MP3, WAV, or OGG)';
    el('btnClearSound').classList.toggle('hidden', !name);
  }
  el('btnAddSound').onclick = function () { el('soundFile').click(); };
  el('soundFile').onchange = function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    if (f.size > 1.5 * 1024 * 1024) { toast('Audio file must be under 1.5 MB', 'error'); return; }
    var fr = new FileReader();
    fr.onload = function () { var b64 = String(fr.result || ''); el('soundNameVal').value = f.name; el('soundB64Val').value = b64; syncSoundUi(); persistPatch({ notify_custom_sound_name: f.name, notify_custom_sound_b64: b64 }, false); };
    fr.readAsDataURL(f);
  };
  el('btnClearSound').onclick = function () { el('soundNameVal').value = ''; el('soundB64Val').value = ''; syncSoundUi(); persistPatch({ notify_custom_sound_name: '', notify_custom_sound_b64: '' }, false); };
  el('btnTestSound').onclick = function () { playNotifySound(el('soundB64Val').value || ''); };
  if (el('pickDir')) el('pickDir').onclick = async function () {
    var i = document.querySelector('[data-key="download_dir"]'), p = await pickPath({ start: i ? i.value : '', title: 'Select download folder' });
    if (p && i) { i.value = p; persistPatch({ download_dir: p }, false); }
  };
  async function refreshHubStatus() {
    var cell = el('hubRpcState'); if (!cell) return;
    var p = await api('poll', {}), online = !!(p && p.ok !== false && p.aria2_online !== false);
    cell.innerHTML = online ? '<span class="badge success">Connected</span>' : '<span class="badge warn">Offline · WebRTC fallback</span>';
  }
  if (el('btnRefreshHub')) el('btnRefreshHub').onclick = function () { refreshHubStatus(); toast('Status refreshed', 'info'); };

  /* Shortcuts Rebinding */
  var SC_LABELS = [
    ['go_home', 'Go to Home'], ['go_hub', 'Go to Hub'], ['go_upload', 'Go to Upload'],
    ['go_history', 'Go to Library'], ['go_settings', 'Go to Settings'], ['focus_search', 'Focus page search'],
    ['open_search', 'Open Search torrents'], ['add_magnet', 'Focus transfer bar (Hub)'], ['import_torrent', 'Import .torrent (Hub)']
  ];
  var shortcuts = {};
  function renderShortcuts() {
    var box = el('scList'); if (!box) return;
    box.innerHTML = SC_LABELS.map(function (pair) {
      var k = pair[0], lbl = pair[1], val = shortcuts[k] || (K.shortcuts && K.shortcuts[k]) || '';
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(lbl) + '</div></div>' +
        '<div class="row-ctl"><button type="button" class="btn sm sc-btn" data-sc-key="' + esc(k) + '">' + esc(val || 'Unset') + '</button></div></div>';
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
        act('save_shortcuts', { shortcuts: shortcuts }).then(function (r) { toast(r.ok ? 'Saved' : (r.error || 'Could not save'), r.ok ? 'success' : 'error'); });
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
      parts.push(k === ' ' ? 'space' : k); finish(parts.join('+'));
    }
    document.addEventListener('keydown', onKey, true);
  });
  if (el('scReset')) el('scReset').onclick = async function () {
    if (!await dialog({ title: 'Reset keyboard shortcuts?', confirm: 'Reset' })) return;
    var r = await act('reset_shortcuts');
    if (r.ok && r.shortcuts) { shortcuts = Object.assign({}, r.shortcuts); K.shortcuts = Object.assign({}, shortcuts); renderShortcuts(); toast('Shortcuts reset', 'success'); }
  };

  /* Categories, Rules, Custom Sources, RSS, Drive */
  function renderCats() {
    if (!el('catChips')) return;
    el('catChips').innerHTML = cats.map(function (c) {
      return '<span class="chip">' + esc(c) + (c === 'Default' ? '' : '<button type="button" class="x" data-rmcat="' + esc(c) + '" aria-label="Remove ' + esc(c) + '">' + I('x', 12) + '</button>') + '</span>';
    }).join('');
  }
  function addCat() {
    var v = el('catNew').value.trim(); if (!v) return;
    if (cats.indexOf(v) > -1) { toast('Category already exists', 'error'); return; }
    cats.push(v); el('catNew').value = ''; renderCats(); renderRules(); fillRssCats(); persistPatch({ categories: cats.slice() }, false);
  }
  if (el('catAdd')) el('catAdd').onclick = addCat;
  if (el('catNew')) el('catNew').addEventListener('keydown', function (e) { if (e.key === 'Enter') addCat(); });
  function renderRules() {
    var box = el('ruleList'); if (!box) return;
    box.innerHTML = rules.length ? rules.map(function (r, i) {
      return '<div class="rule-row"><input class="input mono" data-rext="' + i + '" value="' + esc(r.ext) + '" placeholder="mkv,mp4" aria-label="Extensions">' +
        '<select data-rcat="' + i + '" aria-label="Category">' + cats.map(function (c) { return '<option value="' + esc(c) + '"' + (c === r.category ? ' selected' : '') + '>' + esc(c) + '</option>'; }).join('') + '</select>' +
        '<button class="icon-btn sm" type="button" data-rmrule="' + i + '" aria-label="Remove rule">' + I('trash-2', 15) + '</button></div>';
    }).join('') : '<div class="text-muted" style="font-size:12.5px">No rules yet.</div>';
  }
  function saveRules() { persistPatch({ auto_cat_rules: rules.filter(function (r) { return r.ext.trim(); }) }, false); }
  document.addEventListener('change', function (e) {
    if (e.target.dataset && e.target.dataset.rext != null) { rules[Number(e.target.dataset.rext)].ext = e.target.value; saveRules(); }
    if (e.target.dataset && e.target.dataset.rcat != null) { rules[Number(e.target.dataset.rcat)].category = e.target.value; saveRules(); }
  });
  if (el('ruleAdd')) el('ruleAdd').onclick = function () { rules.push({ ext: '', category: cats[0] || 'Default' }); renderRules(); };
  document.addEventListener('click', function (e) {
    var rc = e.target.closest('[data-rmcat]');
    if (rc) {
      cats = cats.filter(function (c) { return c !== rc.dataset.rmcat; });
      rules.forEach(function (x) { if (x.category === rc.dataset.rmcat) x.category = 'Default'; });
      renderCats(); renderRules(); fillRssCats(); persistPatch({ categories: cats.slice(), auto_cat_rules: rules }, false);
    }
    var rr = e.target.closest('[data-rmrule]');
    if (rr) { rules.splice(Number(rr.dataset.rmrule), 1); renderRules(); saveRules(); }
  });

  function renderSources() {
    var list = serverSettings.custom_search_urls || [], box = el('srcList'); if (!box) return;
    box.innerHTML = list.length ? list.map(function (c) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(c.name) + '</div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(c.url) + '</div></div>' +
        '<div class="row-ctl"><button class="btn sm ghost" type="button" data-rmsrc="' + esc(c.id) + '">Remove</button></div></div>';
    }).join('') : '<div class="text-muted" style="font-size:12.5px;padding:6px 0">No custom sources yet.</div>';
  }
  if (el('srcAdd')) el('srcAdd').onclick = async function () {
    var r = await act('add_custom_search', { name: el('srcName').value, url: el('srcUrl').value });
    if (!r.ok) { toast(r.error || 'Could not add source', 'error'); return; }
    serverSettings.custom_search_urls = r.custom_search_urls; el('srcName').value = ''; el('srcUrl').value = ''; renderSources(); toast('Saved', 'success');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmsrc]'); if (!b) return;
    var r = await act('remove_custom_search', { id: b.dataset.rmsrc });
    if (r.ok) { serverSettings.custom_search_urls = r.custom_search_urls; renderSources(); toast('Source removed', 'success'); }
  });

  function fillRssCats() { var s = el('rssCat'); if (s) s.innerHTML = cats.map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join(''); }
  function renderRss() {
    var list = serverSettings.rss_feeds || [], box = el('rssList'); if (!box) return;
    box.innerHTML = list.length ? list.map(function (f) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(f.name) + ' <span class="badge">' + esc(f.category || 'Default') + '</span></div>' +
        '<div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(f.url) + (f.pattern ? ' · ' + esc(f.pattern) : '') + '</div></div>' +
        '<div class="row-ctl"><button class="btn sm ghost" type="button" data-rmrss="' + esc(f.id) + '">Remove</button></div></div>';
    }).join('') : '<div class="text-muted" style="font-size:12.5px;padding:6px 0">No feeds yet.</div>';
  }
  if (el('rssAdd')) el('rssAdd').onclick = async function () {
    var r = await act('add_rss', { name: el('rssName').value, url: el('rssUrl').value, pattern: el('rssPat').value, category: el('rssCat').value });
    if (!r.ok) { toast(r.error || 'Could not add feed', 'error'); return; }
    var s = await api('settings', {}); serverSettings = s.settings || serverSettings; el('rssName').value = el('rssUrl').value = el('rssPat').value = ''; renderRss(); toast('Saved', 'success');
  };
  if (el('rssPoll')) el('rssPoll').onclick = async function () {
    toast('Checking feeds…'); var r = await act('poll_rss'); var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss();
    toast(r.ok ? ((r.added || 0) + ' new item(s) queued') : (r.error || 'Check failed'), r.ok ? 'success' : 'error');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmrss]'); if (!b) return;
    var r = await act('remove_rss', { feed_id: b.dataset.rmrss });
    if (r.ok) { var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss(); toast('Feed removed', 'success'); }
  });

  async function driveState() {
    var box = el('driveState'); if (!box) return;
    if (!K.inColab) { box.textContent = 'Inactive outside Google Colab.'; return; }
    var p = await api('poll', {}), on = !!(p && p.drive_mounted);
    box.textContent = on ? 'Drive mounted' + (p.drive_free ? ' · ' + fmtBytes(p.drive_free) + ' free' : '') : 'Drive not mounted.';
    el('driveMount').classList.toggle('hidden', on); el('driveSync').classList.toggle('hidden', !on);
  }
  if (el('driveMount')) el('driveMount').onclick = async function () { var r = await act('mount_drive'); toast(r.ok ? 'Drive mounted' : 'Mount failed', r.ok ? 'success' : 'error'); driveState(); };
  if (el('driveSync')) el('driveSync').onclick = async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Syncing ' + (r.started || 0) + ' item(s)' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); };

  /* Token, Backups & Typed-Confirm Danger Zone */
  var tokShown = false, tok = '';
  async function loadTok() { var r = await api('security_info', {}); if (r.ok) { tok = r.token_full || ''; el('tokVal').value = tok; } }
  el('tokEye').onclick = function () { tokShown = !tokShown; el('tokVal').type = tokShown ? 'text' : 'password'; };
  el('tokCopy').onclick = function () { copyText(tok).then(function (ok) { toast(ok ? 'Token copied' : 'Copy failed', ok ? 'success' : 'error'); }); };
  el('tokRot').onclick = async function () {
    if (!await dialog({ title: 'Rotate RPC token?', text: 'Other tabs and the browser extension will need the new token.', confirm: 'Rotate', danger: true })) return;
    var r = await api('rotate_token', {}); if (r.ok) { tok = r.token; K.token = r.token; el('tokVal').value = tok; toast('Token rotated', 'success'); } else toast(r.error || 'Rotate failed', 'error');
  };
  el('rsaRot').onclick = async function () { if (!await dialog({ title: 'Generate new signing key?', confirm: 'Generate' })) return; var r = await api('rotate_rsa', {}); toast(r.ok ? 'New signing key created' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); };
  el('secLog').onclick = async function () {
    var r = await api('security_logs', {}); var lines = (r.logs || []).slice(-120).reverse();
    dialog({ title: 'Security log', wide: true, flushHead: true, hideCancel: true, confirm: 'Close', html: '<div class="codeblock"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.join('\n')) : 'No events recorded yet.') + '</pre></div>' });
  };

  function typedConfirm(opts) {
    var phrase = opts.phrase || 'DELETE';
    return new Promise(function (resolve) {
      var id = 'tc_' + Math.random().toString(36).slice(2, 7);
      dialog({
        title: opts.title, text: opts.text, danger: true, confirm: opts.confirm || 'Confirm',
        html: '<div class="field"><label for="' + id + '">Type <span class="inline-code">' + esc(phrase) + '</span> to confirm</label><input id="' + id + '" class="input mono" type="text" autocomplete="off" spellcheck="false"></div>',
        onOpen: function (card) {
          var inp = card.querySelector('#' + id), btns = card.querySelectorAll('.modal-actions button'), ok = btns[btns.length - 1];
          ok.disabled = true; inp.addEventListener('input', function () { ok.disabled = inp.value.trim() !== phrase; });
        }
      }).then(resolve);
    });
  }
  function saveFile(name, obj) { var a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([JSON.stringify(obj, null, 2)], { type: 'application/json' })); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function () { URL.revokeObjectURL(a.href); }, 1000); }
  var importMode = 'settings';
  var actions = {
    exportSettings: async function () { var r = await act('export_settings'); if (r.ok) { saveFile('kyoko-settings.json', r.config); toast('Settings exported', 'success'); } else toast(r.error || 'Export failed', 'error'); },
    importSettings: function () { importMode = 'settings'; el('importFile').click(); },
    e2eeImport: function () { importMode = 'vault'; el('importFile').click(); },
    e2eeExport: async function () {
      if (!await dialog({ title: 'Create encrypted backup', text: 'Choose a passphrase (at least 8 characters).', confirm: 'Export vault', html: '<div class="field"><label for="bkPass">Passphrase</label><input id="bkPass" class="input" type="password" autocomplete="new-password"></div>' })) return;
      var pass = el('bkPass').value; if (pass.length < 8) { toast('Use at least 8 characters', 'error'); return; }
      var r = await act('export_e2ee_backup', { passphrase: pass }); if (r.ok) { saveFile('kyoko-backup.enc.json', r.vault || r); toast('Backup created', 'success'); } else toast(r.error || 'Backup failed', 'error');
    },
    cookiePrefs: function () { openCookiePrefs(); },
    viewLog: async function () {
      var r = await act('get_logs');
      var lines = (r.logs || []).map(function (l) { return typeof l === 'string' ? l : ((l.time || l.ts || '') + ' ' + (l.level || '') + ' ' + (l.msg || l.message || JSON.stringify(l))); });
      dialog({ title: 'Engine log', wide: true, flushHead: true, hideCancel: true, confirm: 'Close', html: '<div class="codeblock"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.slice(-150).join('\n')) : 'No messages yet.') + '</pre></div>' });
    },
    clearHistory: async function () {
      if (!await typedConfirm({ title: 'Clear transfer history?', text: 'Downloaded files stay on disk.', phrase: 'DELETE', confirm: 'Clear history' })) return;
      var r = await act('clear_history'); toast(r.ok ? 'History cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error');
    },
    clearSearches: async function () {
      if (!await typedConfirm({ title: 'Clear search history?', text: 'Removes all locally saved search queries.', phrase: 'CLEAR', confirm: 'Clear searches' })) return;
      var r = await act('clear_search_history'); toast(r.ok ? 'Search history cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error');
    },
    resetSettings: async function () {
      if (!await typedConfirm({ title: 'Reset all settings?', text: 'Restores every setting to default. Transfers and history stay intact.', phrase: 'RESET', confirm: 'Reset' })) return;
      var r = await act('reset_settings'); if (r.ok) { toast('Settings reset', 'success'); setTimeout(function () { location.reload(); }, 600); } else toast(r.error || 'Reset failed', 'error');
    },
    deleteAll: async function () {
      if (!await typedConfirm({ title: 'Delete all Kyoko data?', text: 'Permanently erases history, searches, uploads, and temp archives.', phrase: 'DELETE', confirm: 'Delete all' })) return;
      var r = await act('delete_all_user_data'); toast(r.ok ? 'Data deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error');
    },
    panic: async function () {
      if (!await typedConfirm({ title: 'Run panic wipe?', text: 'Immediately erases history, logs, and local keys.', phrase: 'WIPE', confirm: 'Wipe now' })) return;
      var r = await act('panic_wipe'); toast(r.ok ? 'Local traces wiped' : (r.error || 'Failed'), r.ok ? 'success' : 'error');
    }
  };
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-do]'); if (b && actions[b.dataset.do]) actions[b.dataset.do](); });
  el('importFile').addEventListener('change', async function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    var data; try { data = JSON.parse(await f.text()); } catch (err) { toast('Invalid JSON file', 'error'); return; }
    if (importMode === 'vault') {
      if (!await dialog({ title: 'Restore encrypted backup', confirm: 'Restore', html: '<div class="field"><label for="rsPass">Passphrase</label><input id="rsPass" class="input" type="password" autocomplete="off"></div>' })) return;
      var r = await act('import_e2ee_backup', { vault: data, passphrase: el('rsPass').value });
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
    driveState(); loadTok(); loadShortcutsPanel(); refreshHubStatus();
    if (location.hash && location.hash.indexOf('#sec-') === 0) activateCategory(location.hash.slice(5));
  }
  setMode(mode); load();
})();
"""
