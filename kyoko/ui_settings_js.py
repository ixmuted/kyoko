# kyoko/ui_settings_js.py — Client runtime for Claude-style Settings:
# live search popover (hiding Colab rows on mobile), Danger Zone Advanced Settings switch,
# Typography switcher, Cookie Choices, Download Folder reset, and instant auto-save.

SETTINGS_JS = r"""
(function () {
  var K = window.KYOKO, el = function (id) { return document.getElementById(id); };
  var cats = [], rules = [], serverSettings = {}, activeCat = 'general';
  var MODE_LABELS = { auto: 'Auto', normal: 'Normal (aria2c)', webtorrent: 'WebRTC', both: 'Normal + WebRTC' };
  var DANGEROUS = {
    lan_enabled: { on: true, msg: 'Exposing Kyoko on your LAN allows other devices on your network to reach the UI and API.' },
    allow_overwrite: { on: true, msg: 'Allowing overwrites can replace existing files in your download folder without warning.' },
    strict_origin_guard: { on: false, msg: 'Disabling strict origin checks weakens CSRF protection.' },
    csp_strict: { on: false, msg: 'Disabling strict CSP relaxes script and resource restrictions.' },
    malware_magic_scan: { on: false, msg: 'Disabling header inspection turns off disguised binary detection.' }
  };
  /* Category navigation & hash deep links */
  function activateCat(id) {
    if (!document.querySelector('[data-cat-pane="' + id + '"]')) id = 'general';
    activeCat = id;
    $$('[data-cat-pane]').forEach(function (p) { p.hidden = p.dataset.catPane !== id; });
    $$('[data-cat-btn]').forEach(function (b) {
      var on = b.dataset.catBtn === id;
      b.classList.toggle('active', on);
      b.setAttribute('aria-current', on ? 'true' : 'false');
    });
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-cat-btn]'); if (!b) return;
    activateCat(b.dataset.catBtn);
    if (history.replaceState) history.replaceState(null, '', '#sec-' + b.dataset.catBtn);
  });
  function syncHash() {
    var h = (location.hash || '').replace(/^#(?:sec-)?/, '');
    if (h && document.querySelector('[data-cat-pane="' + h + '"]')) activateCat(h);
  }
  window.addEventListener('hashchange', syncHash);
  /* Standard / Advanced mode (hosted in Danger Zone #advModeSwitch) */
  var mode = 'standard';
  try { mode = localStorage.getItem('kyoko-settings-mode') || 'standard'; } catch (e) {}
  function setMode(m) {
    mode = m === 'advanced' ? 'advanced' : 'standard';
    document.body.classList.toggle('mode-standard', mode === 'standard');
    var sw = el('advModeSwitch');
    if (sw) sw.checked = mode === 'advanced';
    try { localStorage.setItem('kyoko-settings-mode', mode); } catch (e) {}
  }
  if (el('advModeSwitch')) el('advModeSwitch').addEventListener('change', async function () {
    var want = !!this.checked;
    if (want) {
      var ok = await (K.confirm ? K.confirm({
        title: 'Enable Advanced settings?',
        text: 'Unlocks low-level engine, network, RSS, and security controls. Misconfigured values can affect stability.',
        confirm: 'Enable Advanced', danger: true
      }) : dialog({ title: 'Enable Advanced settings?', text: 'Unlocks low-level engine, network, RSS, and security controls.', confirm: 'Enable Advanced', danger: true }));
      if (!ok) { this.checked = false; return; }
      setMode('advanced');
      toast('Advanced settings unlocked', 'success');
    } else {
      setMode('standard');
      toast('Switched to Standard settings', 'success');
    }
  });
  /* Live search popover with character-match highlighting (filters Colab rows on mobile) */
  var sInput = el('settingsSearchInput'), sPop = el('settingsSearchPopover'), sClear = el('settingsSearchClear');
  var sIndex = [], sMatches = [], sCursor = -1;
  function isMobileEnv() { return window.innerWidth < 900 || document.documentElement.classList.contains('is-android-app'); }
  function buildSearchIndex() {
    var catMeta = {};
    $$('[data-cat-btn]').forEach(function (b) {
      var svg = b.querySelector('svg');
      catMeta[b.dataset.catBtn] = { label: (b.textContent || '').trim(), icon: svg ? svg.outerHTML : '' };
    });
    sIndex = [];
    $$('[data-setting-row]').forEach(function (row) {
      if (isMobileEnv() && row.classList.contains('colab-only')) return;
      var cid = row.dataset.cat || 'general', meta = catMeta[cid] || { label: cid, icon: '' };
      var descEl = row.querySelector('.row-desc');
      sIndex.push({
        catId: cid, catLabel: meta.label, catIcon: meta.icon,
        fieldId: row.dataset.settingRow, fieldLabel: row.dataset.label || '',
        desc: descEl ? descEl.textContent : '', hay: (row.dataset.hay || '').toLowerCase(),
        adv: row.classList.contains('adv-only')
      });
    });
  }
  function highlightMatch(text, query) {
    var safe = esc(text), q = String(query || '').trim();
    if (!q) return safe;
    return safe.replace(new RegExp('(' + q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi'), '<mark class="hl-match">$1</mark>');
  }
  function closePop() { if (sPop) { sPop.setAttribute('data-open', 'false'); sCursor = -1; } }
  function paintCursor() {
    $$('.spop-row', sPop).forEach(function (r, idx) {
      var on = idx === sCursor; r.classList.toggle('on', on);
      if (on) r.scrollIntoView({ block: 'nearest' });
    });
  }
  function renderPopover(query) {
    var raw = String(query || ''), q = raw.trim().toLowerCase();
    if (sClear) sClear.hidden = !raw.length;
    if (!q) { closePop(); return; }
    sMatches = sIndex.filter(function (it) {
      return it.catLabel.toLowerCase().indexOf(q) >= 0 || it.fieldLabel.toLowerCase().indexOf(q) >= 0 ||
        it.desc.toLowerCase().indexOf(q) >= 0 || it.hay.indexOf(q) >= 0;
    }).slice(0, 8);
    sCursor = sMatches.length ? 0 : -1;
    sPop.innerHTML = sMatches.length ? sMatches.map(function (m, idx) {
      return '<button type="button" class="spop-row' + (idx === 0 ? ' on' : '') + '" role="option" data-idx="' + idx + '" data-cat="' + esc(m.catId) + '" data-field="' + esc(m.fieldId) + '">' +
        '<span class="spop-ico">' + m.catIcon + '</span><span class="spop-text"><span class="spop-cat">' + highlightMatch(m.catLabel, raw) + '</span>' +
        '<span class="spop-sub">' + highlightMatch(m.fieldLabel, raw) + '</span></span></button>';
    }).join('') : '<div class="spop-empty">No matching settings for "' + esc(raw.trim()) + '"</div>';
    sPop.setAttribute('data-open', 'true');
  }
  function jumpToSetting(catId, fieldId) {
    closePop();
    var target = document.querySelector('[data-setting-row="' + fieldId + '"]');
    if (target && target.classList.contains('adv-only') && mode === 'standard') setMode('advanced');
    activateCat(catId);
    if (window.KYOKO_UI && window.innerWidth < 900) {
      var btn = document.querySelector('[data-cat-btn="' + catId + '"]');
      if (btn) btn.click();
    }
    requestAnimationFrame(function () {
      var row = document.querySelector('[data-setting-row="' + fieldId + '"]'); if (!row) return;
      row.scrollIntoView({ behavior: 'smooth', block: 'center' });
      row.classList.remove('row-flash'); void row.offsetWidth; row.classList.add('row-flash');
      setTimeout(function () { row.classList.remove('row-flash'); }, 1200);
    });
  }
  if (sInput) {
    sInput.addEventListener('input', function () { renderPopover(sInput.value); });
    sInput.addEventListener('focus', function () { if (sInput.value.trim()) renderPopover(sInput.value); });
    sInput.addEventListener('keydown', function (e) {
      var open = sPop.getAttribute('data-open') === 'true';
      if (e.key === 'Escape') { closePop(); sInput.blur(); return; }
      if (!open || !sMatches.length) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); sCursor = (sCursor + 1) % sMatches.length; paintCursor(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); sCursor = (sCursor - 1 + sMatches.length) % sMatches.length; paintCursor(); }
      else if (e.key === 'Enter') { e.preventDefault(); var m = sMatches[sCursor >= 0 ? sCursor : 0]; if (m) jumpToSetting(m.catId, m.fieldId); }
    });
  }
  if (sClear) sClear.onclick = function () { sInput.value = ''; sClear.hidden = true; closePop(); safeFocus(sInput); };
  if (sPop) sPop.addEventListener('click', function (e) { var b = e.target.closest('.spop-row'); if (b) jumpToSetting(b.dataset.cat, b.dataset.field); });
  document.addEventListener('click', function (e) { if (sPop && sPop.getAttribute('data-open') === 'true' && !e.target.closest('#setSearchWrap')) closePop(); });
  /* Instant auto-save & field validation */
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
    if (c.dataset.key === 'ui_font') syncFontCards(c.value || 'serif');
  }
  function syncThemeCards(m) { $$('#themePicker .theme-opt').forEach(function (b) { b.classList.toggle('active', b.dataset.themeVal === m); }); }
  function syncFontCards(f) { $$('#fontPicker .font-opt').forEach(function (b) { b.classList.toggle('active', b.dataset.fontVal === f); }); }
  function setFieldErr(c, msg) {
    var row = c && c.closest ? c.closest('[data-setting-row]') : null, err = row ? row.querySelector('[data-err]') : null;
    if (err) { err.textContent = msg || ''; err.hidden = !msg; }
  }
  function validateCtl(c) {
    if (c.dataset.kind === 'num') {
      var v = Number(c.value), mn = c.min !== '' ? Number(c.min) : -Infinity, mx = c.max !== '' ? Number(c.max) : Infinity;
      if (c.value === '' || isNaN(v) || v < mn || v > mx) { setFieldErr(c, 'Enter a value between ' + mn + ' and ' + mx + '.'); return false; }
    }
    if (c.dataset.key === 'download_dir' && !String(c.value || '').trim()) { setFieldErr(c, 'Download folder cannot be empty.'); return false; }
    setFieldErr(c, ''); return true;
  }
  async function savePatch(patch, restartHint) {
    if (!patch || !Object.keys(patch).length) return true;
    var r = await api('settings', patch);
    if (!r.ok) { toast(r.error || 'Could not save setting', 'error'); return false; }
    serverSettings = Object.assign(serverSettings, r.settings || patch);
    K.settings = Object.assign(K.settings || {}, serverSettings);
    K.timeFormat = serverSettings.time_format || K.timeFormat;
    if (patch.torrent_engine_mode && el('engModeCell')) el('engModeCell').textContent = MODE_LABELS[patch.torrent_engine_mode] || patch.torrent_engine_mode;
    if (window.postExtToken) window.postExtToken();
    toast((r.restart_needed || restartHint) ? 'Saved \u00b7 restart Kyoko to apply' : 'Saved', 'success');
    return true;
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-theme-val]');
    if (b) { var val = b.dataset.themeVal, inp = document.querySelector('[data-key="theme"]'); if (inp) inp.value = val; syncThemeCards(val); applyTheme(val); savePatch({ theme: val }); return; }
    var fb = e.target.closest('[data-font-val]');
    if (fb) { var fv = fb.dataset.fontVal, finp = document.querySelector('[data-key="ui_font"]'); if (finp) finp.value = fv; syncFontCards(fv); if (window.applyFont) applyFont(fv); savePatch({ ui_font: fv }); }
  });
  function updateNotifBadge() {
    var badge = el('notifPermBadge'), sw = document.querySelector('[data-key="notify_browser_desktop"]');
    var swRow = sw && sw.closest ? sw.closest('.row') : null;
    var rt = window.kyokoHasNativeNotify ? kyokoHasNativeNotify() : ('Notification' in window ? 'web' : '');
    function setSwState(disabled, tip) { if (!sw) return; sw.disabled = !!disabled; if (swRow) { swRow.style.opacity = disabled ? '0.6' : ''; swRow.title = tip || ''; } }
    if (rt === 'desktop') { if (badge) { badge.textContent = 'Native OS'; badge.className = 'badge success'; } setSwState(false, ''); return; }
    if (rt === 'android') {
      var ok = !(window.KyokoNative && window.KyokoNative.hasNotifyPermission) || !!window.KyokoNative.hasNotifyPermission();
      if (badge) { badge.textContent = ok ? 'Allowed' : 'Permission needed'; badge.className = 'badge ' + (ok ? 'success' : 'warn'); }
      setSwState(false, ok ? '' : 'Enable to request Android notification permission'); return;
    }
    if (!('Notification' in window)) { if (badge) { badge.textContent = 'Unsupported'; badge.className = 'badge'; } if (sw && sw.checked) sw.checked = false; setSwState(true, 'Unsupported'); return; }
    var p = Notification.permission;
    if (badge) { badge.textContent = p === 'granted' ? 'Allowed' : (p === 'denied' ? 'Blocked' : 'Permission needed'); badge.className = 'badge ' + (p === 'granted' ? 'success' : (p === 'denied' ? 'bad' : 'warn')); }
    if (p === 'denied') { if (sw && sw.checked) sw.checked = false; setSwState(true, 'Blocked in browser settings'); } else setSwState(false, '');
  }
  window.__onNotifPermResult = function (granted) {
    updateNotifBadge();
    var sw = document.querySelector('[data-key="notify_browser_desktop"]');
    if (!granted) { if (sw) sw.checked = false; toast('Notification permission not granted', 'error'); savePatch({ notify_browser_desktop: false }); }
    else if (sw && sw.checked) toast('Notifications allowed', 'success');
  };
  document.addEventListener('change', async function (e) {
    var c = e.target; if (!c.dataset || !c.dataset.key || c.disabled) return;
    var key = c.dataset.key, kind = c.dataset.kind;
    if (kind !== 'switch' && kind !== 'select' && kind !== 'time') return;
    if (key === 'notify_browser_desktop' && c.checked) {
      var rt = window.kyokoHasNativeNotify ? kyokoHasNativeNotify() : ('Notification' in window ? 'web' : '');
      if (rt === 'android') { if (window.KyokoNative && window.KyokoNative.hasNotifyPermission && !window.KyokoNative.hasNotifyPermission() && window.KyokoNative.requestNotifyPermission) window.KyokoNative.requestNotifyPermission(); updateNotifBadge(); }
      else if (rt !== 'desktop') {
        if (!('Notification' in window)) { toast('System notifications unsupported', 'error'); c.checked = false; return; }
        if (Notification.permission === 'default') { var perm = await Notification.requestPermission(); updateNotifBadge(); if (perm !== 'granted') { toast('Browser permission not granted', 'error'); c.checked = false; return; } }
        else if (Notification.permission === 'denied') { toast('Notifications blocked in browser settings', 'error'); c.checked = false; return; }
        updateNotifBadge();
      }
    }
    if (DANGEROUS[key] && c.checked === DANGEROUS[key].on) {
      var ok = await dialog({ title: 'Confirm change', text: DANGEROUS[key].msg, danger: true, confirm: c.checked ? 'Enable' : 'Disable' });
      if (!ok) { c.checked = !c.checked; return; }
    }
    var p = {}; p[key] = readCtl(c); savePatch(p, !!c.dataset.restart);
  });
  function commitTextCtl(c) {
    if (!c || !c.dataset || !c.dataset.key || c.disabled) return;
    if (c.dataset.kind === 'switch' || c.dataset.kind === 'select' || c.dataset.kind === 'time') return;
    if (!validateCtl(c)) return;
    var val = readCtl(c), key = c.dataset.key;
    if (JSON.stringify(val) === JSON.stringify(serverSettings[key])) return;
    var p = {}; p[key] = val; savePatch(p, !!c.dataset.restart);
  }
  document.addEventListener('blur', function (e) { if (e.target && e.target.dataset && e.target.dataset.key) commitTextCtl(e.target); }, true);
  document.addEventListener('keydown', function (e) { if (e.key === 'Enter' && e.target && e.target.dataset && e.target.dataset.key && e.target.tagName === 'INPUT') { e.preventDefault(); commitTextCtl(e.target); e.target.blur(); } });
  /* Sound, Download Folder, Cookie Choices, Shortcuts */
  function syncSoundUi() {
    var name = el('soundNameVal') ? el('soundNameVal').value : '';
    if (el('soundStatus')) el('soundStatus').textContent = name ? ('Using ' + name) : 'Default chime (upload MP3, WAV, or OGG)';
    if (el('btnClearSound')) el('btnClearSound').classList.toggle('hidden', !name);
  }
  if (el('btnAddSound')) el('btnAddSound').onclick = function () { el('soundFile').click(); };
  if (el('soundFile')) el('soundFile').onchange = function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    if (f.size > 1.5 * 1024 * 1024) { toast('Audio file must be under 1.5 MB', 'error'); return; }
    var fr = new FileReader();
    fr.onload = function () { var b64 = String(fr.result || ''); el('soundNameVal').value = f.name; el('soundB64Val').value = b64; syncSoundUi(); savePatch({ notify_custom_sound_name: f.name, notify_custom_sound_b64: b64 }); };
    fr.readAsDataURL(f);
  };
  if (el('btnClearSound')) el('btnClearSound').onclick = function () { el('soundNameVal').value = ''; el('soundB64Val').value = ''; syncSoundUi(); savePatch({ notify_custom_sound_name: '', notify_custom_sound_b64: '' }); };
  if (el('btnTestSound')) el('btnTestSound').onclick = function () { playNotifySound(el('soundB64Val').value || ''); };
  if (el('pickDir')) el('pickDir').onclick = async function () {
    var i = document.querySelector('[data-key="download_dir"]');
    var p = await pickPath({ start: i ? i.value : '', title: 'Select download folder' });
    if (p && i) { i.value = p; savePatch({ download_dir: p }); }
  };
  if (el('resetDirBtn')) el('resetDirBtn').onclick = async function () {
    var r = await act('reset_download_dir');
    var i = document.querySelector('[data-key="download_dir"]');
    if (r && r.ok && r.download_dir) { if (i) i.value = r.download_dir; toast('Download folder reset', 'success'); }
    else if (i) { var def = serverSettings.default_download_dir || '~/Downloads/Kyoko'; i.value = def; savePatch({ download_dir: def }); }
  };
  /* Cookie Choices */
  var CK_KEY = 'kyoko_cookie_consent_v1';
  function loadCookiesUi() {
    try {
      var st = JSON.parse(localStorage.getItem(CK_KEY) || 'null');
      if (st && el('ckPrefSw')) el('ckPrefSw').checked = st.prefs !== false;
      if (st && el('ckHistSw')) el('ckHistSw').checked = st.cache !== false;
    } catch (e) {}
  }
  function saveCookiesUi(essOnly) {
    var prefs = essOnly ? false : !!(el('ckPrefSw') && el('ckPrefSw').checked);
    var cache = essOnly ? false : !!(el('ckHistSw') && el('ckHistSw').checked);
    if (el('ckPrefSw')) el('ckPrefSw').checked = prefs;
    if (el('ckHistSw')) el('ckHistSw').checked = cache;
    try {
      localStorage.setItem(CK_KEY, JSON.stringify({ essential: true, prefs: prefs, cache: cache, ts: Date.now() }));
      if (!cache) { localStorage.removeItem('kyoko_search_cache_v1'); localStorage.removeItem('kyoko_search_hist_v1'); }
    } catch (e) {}
    toast('Cookie choices saved', 'success');
  }
  if (el('ckSaveBtn')) el('ckSaveBtn').onclick = function () { saveCookiesUi(false); };
  if (el('ckEssBtn')) el('ckEssBtn').onclick = function () { saveCookiesUi(true); };
  /* Shortcuts */
  var SC_LABELS = [
    ['go_home', 'Go to Home'], ['go_hub', 'Go to Workstation'], ['go_upload', 'Go to Upload'],
    ['go_history', 'Go to Library'], ['go_settings', 'Go to Settings'], ['focus_search', 'Focus page search'],
    ['open_search', 'Open Search Torrents'], ['add_magnet', 'Focus New Transfer bar'], ['import_torrent', 'Import .torrent']
  ];
  var shortcuts = {};
  function renderShortcuts() {
    var box = el('scList'); if (!box) return;
    box.innerHTML = SC_LABELS.map(function (pair) {
      var k = pair[0], label = pair[1], val = shortcuts[k] || (K.shortcuts && K.shortcuts[k]) || '';
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(label) + '</div></div><div class="row-ctl"><button type="button" class="btn sm sc-btn" data-sc-key="' + esc(k) + '">' + esc(val || 'Unset') + '</button></div></div>';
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
    b.classList.add('recording'); b.textContent = 'Press key\u2026'; window.__recordingShortcut = true;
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
      var parts = []; if (ev.ctrlKey || ev.metaKey) parts.push('ctrl'); if (ev.altKey) parts.push('alt'); if (ev.shiftKey && ev.key.length > 1) parts.push('shift');
      var k = (ev.key || '').toLowerCase(); if (['control', 'meta', 'alt', 'shift'].indexOf(k) >= 0) return;
      if (k === ' ') k = 'space'; parts.push(k); finish(parts.join('+'));
    }
    document.addEventListener('keydown', onKey, true);
  });
  if (el('scReset')) el('scReset').onclick = async function () {
    if (!await dialog({ title: 'Reset keyboard shortcuts?', confirm: 'Reset' })) return;
    var r = await act('reset_shortcuts');
    if (r.ok && r.shortcuts) { shortcuts = Object.assign({}, r.shortcuts); K.shortcuts = Object.assign({}, shortcuts); renderShortcuts(); toast('Saved', 'success'); }
  };
  /* Categories, Rules, Sources, RSS, Drive, Token */
  function saveCatsRules() { savePatch({ categories: cats.slice(), auto_cat_rules: rules.filter(function (r) { return r.ext.trim(); }) }); }
  function renderCats() {
    el('catChips').innerHTML = cats.map(function (c) {
      return '<span class="chip">' + I('tag', 13) + esc(c) + (c === 'Default' ? '' : '<button type="button" class="x" data-rmcat="' + esc(c) + '" aria-label="Remove ' + esc(c) + '">' + I('x', 12) + '</button>') + '</span>';
    }).join('');
  }
  function addCat() {
    var v = el('catNew').value.trim(); if (!v) return;
    if (cats.indexOf(v) > -1) { toast('Category already exists', 'error'); return; }
    cats.push(v); el('catNew').value = ''; renderCats(); renderRules(); fillRssCats(); saveCatsRules();
  }
  if (el('catAdd')) el('catAdd').onclick = addCat;
  if (el('catNew')) el('catNew').addEventListener('keydown', function (e) { if (e.key === 'Enter') addCat(); });
  document.addEventListener('click', function (e) {
    var r = e.target.closest('[data-rmcat]');
    if (r) { cats = cats.filter(function (c) { return c !== r.dataset.rmcat; }); rules.forEach(function (x) { if (x.category === r.dataset.rmcat) x.category = 'Default'; }); renderCats(); renderRules(); fillRssCats(); saveCatsRules(); }
    var d = e.target.closest('[data-rmrule]');
    if (d) { rules.splice(Number(d.dataset.rmrule), 1); renderRules(); saveCatsRules(); }
  });
  function renderRules() {
    el('ruleList').innerHTML = rules.length ? rules.map(function (r, i) {
      return '<div class="cluster"><input class="input mono" style="flex:1" data-rext="' + i + '" value="' + esc(r.ext) + '" placeholder="mkv,mp4,avi" aria-label="File extensions"><select data-rcat="' + i + '" aria-label="Category">' +
        cats.map(function (c) { return '<option value="' + esc(c) + '"' + (c === r.category ? ' selected' : '') + '>' + esc(c) + '</option>'; }).join('') +
        '</select><button class="icon-btn sm" type="button" data-rmrule="' + i + '" aria-label="Remove rule">' + I('trash-2', 15) + '</button></div>';
    }).join('') : '<div class="row-desc">No automatic rules yet.</div>';
  }
  document.addEventListener('blur', function (e) { var i = e.target.dataset && e.target.dataset.rext; if (i != null) { rules[Number(i)].ext = e.target.value; saveCatsRules(); } }, true);
  document.addEventListener('change', function (e) { var i = e.target.dataset && e.target.dataset.rcat; if (i != null) { rules[Number(i)].category = e.target.value; saveCatsRules(); } });
  if (el('ruleAdd')) el('ruleAdd').onclick = function () { rules.push({ ext: '', category: cats[0] || 'Default' }); renderRules(); };
  function renderSources() {
    var list = serverSettings.custom_search_urls || [];
    el('srcList').innerHTML = list.length ? list.map(function (c) {
      return '<div class="src-item"><div class="row-main"><div class="row-title">' + esc(c.name) + '</div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(c.url) + '</div></div><button class="btn sm danger" type="button" data-rmsrc="' + esc(c.id) + '">Remove</button></div>';
    }).join('') : '';
  }
  if (el('srcAdd')) el('srcAdd').onclick = async function () {
    var r = await act('add_custom_search', { name: el('srcName').value, url: el('srcUrl').value });
    if (!r.ok) { toast(r.error || 'Could not add source', 'error'); return; }
    serverSettings.custom_search_urls = r.custom_search_urls; el('srcName').value = ''; el('srcUrl').value = ''; renderSources(); toast('Saved', 'success');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmsrc]'); if (!b) return;
    var r = await act('remove_custom_search', { id: b.dataset.rmsrc });
    if (r.ok) { serverSettings.custom_search_urls = r.custom_search_urls; renderSources(); toast('Saved', 'success'); }
  });
  function fillRssCats() { var s = el('rssCat'); if (s) s.innerHTML = cats.map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join(''); }
  function renderRss() {
    var list = serverSettings.rss_feeds || [];
    el('rssList').innerHTML = list.length ? list.map(function (f) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(f.name) + ' <span class="badge">' + esc(f.category || 'Default') + '</span></div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(f.url) + (f.pattern ? ' \u00b7 ' + esc(f.pattern) : '') + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmrss="' + esc(f.id) + '">Remove</button></div></div>';
    }).join('') : '';
  }
  if (el('rssAdd')) el('rssAdd').onclick = async function () {
    var r = await act('add_rss', { name: el('rssName').value, url: el('rssUrl').value, pattern: el('rssPat').value, category: el('rssCat').value });
    if (!r.ok) { toast(r.error || 'Could not add feed', 'error'); return; }
    var s = await api('settings', {}); serverSettings = s.settings || serverSettings; el('rssName').value = el('rssUrl').value = el('rssPat').value = ''; renderRss(); toast('Saved', 'success');
  };
  if (el('rssPoll')) el('rssPoll').onclick = async function () {
    toast('Checking feeds\u2026'); var r = await act('poll_rss'); var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss();
    toast(r.ok ? ((r.added || 0) + ' new item(s) queued') : (r.error || 'Check failed'), r.ok ? 'success' : 'error');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmrss]'); if (!b) return;
    var r = await act('remove_rss', { feed_id: b.dataset.rmrss });
    if (r.ok) { var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss(); toast('Saved', 'success'); }
  });
  async function driveState() {
    var p = await api('poll', {}), box = el('driveState'); if (!box) return;
    if (!K.inColab) { box.textContent = 'Disabled outside Google Colab.'; return; }
    var on = !!(p && p.drive_mounted);
    box.textContent = on ? ('Mounted' + (p.drive_free ? ' \u00b7 ' + fmtBytes(p.drive_free) + ' free' : '')) : 'Not mounted yet.';
    if (el('driveMount')) el('driveMount').classList.toggle('hidden', on);
    if (el('driveSync')) el('driveSync').classList.toggle('hidden', !on);
  }
  if (el('driveMount')) el('driveMount').onclick = async function () { var r = await act('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Could not mount Drive', r.ok ? 'success' : 'error'); driveState(); };
  if (el('driveSync')) el('driveSync').onclick = async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Syncing ' + (r.started || 0) + ' item(s)' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); };
  var tokShown = false, tok = '';
  async function loadTok() { var r = await api('security_info', {}); if (r.ok) { tok = r.token_full || ''; el('tokVal').value = tok; } }
  if (el('tokEye')) el('tokEye').onclick = function () { tokShown = !tokShown; el('tokVal').type = tokShown ? 'text' : 'password'; };
  if (el('tokCopy')) el('tokCopy').onclick = function () { copyText(tok).then(function (ok) { toast(ok ? 'Copied' : 'Copy failed', ok ? 'success' : 'error'); }); };
  if (el('tokRot')) el('tokRot').onclick = async function () {
    if (!await dialog({ title: 'Rotate RPC Auth Token?', text: 'Extensions and open tabs will reconnect with the new token.', confirm: 'Rotate', danger: true })) return;
    var r = await api('rotate_token', {}); if (r.ok) { tok = r.token; K.token = r.token; el('tokVal').value = tok; toast('Token rotated', 'success'); } else toast(r.error || 'Failed', 'error');
  };
  if (el('rsaRot')) el('rsaRot').onclick = async function () { if (!await dialog({ title: 'Generate new signing key?', confirm: 'Generate' })) return; var r = await api('rotate_rsa', {}); toast(r.ok ? 'Signing key updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); };
  if (el('secLog')) el('secLog').onclick = async function () {
    var r = await api('security_logs', {}); var lines = (r.logs || []).slice(-120).reverse();
    dialog({ title: 'Security log', wide: true, flushHead: true, hideCancel: true, confirm: 'Close', html: '<div class="hash"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.join('\n')) : 'No events recorded yet.') + '</pre></div>' });
  };
  /* Typed confirmation modal for Danger Zone & Data actions */
  async function typedConfirm(o) {
    var word = String(o.word || 'CONFIRM').toUpperCase(), typed = '';
    var ok = await dialog({
      title: o.title, text: o.text, danger: true, confirm: o.confirm || 'Confirm',
      html: '<div class="field"><label for="tcIn">Type <span class="inline-code">' + esc(word) + '</span> to confirm</label><input id="tcIn" class="input mono" type="text" placeholder="' + esc(word) + '" autocomplete="off"></div>',
      onOpen: function (card) {
        var inp = card.querySelector('#tcIn'), btn = card.querySelector('.modal-actions .danger');
        if (btn) btn.disabled = true;
        inp.addEventListener('input', function () { typed = inp.value.trim().toUpperCase(); if (btn) btn.disabled = typed !== word; });
      }
    });
    return ok && typed === word;
  }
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
    clearSearches: async function () { if (!await dialog({ title: 'Clear search history?', danger: true, confirm: 'Clear' })) return; var r = await act('clear_search_history'); toast(r.ok ? 'Search history cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    viewLog: async function () {
      var r = await act('get_logs');
      var lines = (r.logs || []).map(function (l) { return typeof l === 'string' ? l : ((l.time || l.ts || '') + ' ' + (l.level || '') + ' ' + (l.msg || l.message || JSON.stringify(l))); });
      dialog({ title: 'Engine log', wide: true, flushHead: true, hideCancel: true, confirm: 'Close', html: '<div class="hash"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.slice(-150).join('\n')) : 'No messages yet.') + '</pre></div>' });
    },
    clearHistory: async function () { if (!await typedConfirm({ title: 'Clear transfer history?', text: 'Removes all past transfer entries. Files remain on disk.', word: 'CLEAR', confirm: 'Clear history' })) return; var r = await act('clear_history'); toast(r.ok ? 'History cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    resetSettings: async function () { if (!await typedConfirm({ title: 'Reset all settings?', text: 'Restores factory defaults. Transfers and history remain intact.', word: 'RESET', confirm: 'Reset settings' })) return; var r = await act('reset_settings'); if (r.ok) { toast('Settings reset', 'success'); setTimeout(function () { location.reload(); }, 600); } else toast(r.error || 'Reset failed', 'error'); },
    deleteAll: async function () { if (!await typedConfirm({ title: 'Delete all Kyoko data?', text: 'History, searches, uploads, and temp archives will be permanently deleted.', word: 'DELETE', confirm: 'Delete data' })) return; var r = await act('delete_all_user_data'); toast(r.ok ? 'Data deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    panic: async function () { if (!await typedConfirm({ title: 'Run panic wipe?', text: 'Immediately erases history, logs, and local auth keys.', word: 'WIPE', confirm: 'Panic wipe' })) return; var r = await act('panic_wipe'); toast(r.ok ? 'Local traces wiped' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); }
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
    renderCats(); renderRules(); renderSources(); renderRss(); fillRssCats(); syncSoundUi(); updateNotifBadge(); loadCookiesUi();
    driveState(); loadTok(); loadShortcutsPanel();
  }
  function initShortcutRow() { var r = el('desktopShortcutRow'), b = el('btnAddShortcut'), api = window.pywebview && window.pywebview.api; if (!r || !b || !api || !api.create_shortcut) return; r.classList.remove('hidden'); b.onclick = async function () { b.disabled = true; try { var res = await api.create_shortcut(); toast(res && res.ok ? (res.msg || 'Shortcut created') : ((res && res.error) || 'Failed to create shortcut'), res && res.ok ? 'success' : 'error'); } catch (e) { toast('Failed to create shortcut', 'error'); } b.disabled = false; }; }
  window.addEventListener('pywebviewready', initShortcutRow);
  buildSearchIndex(); setMode(mode); syncHash(); load(); initShortcutRow();
})();
"""
