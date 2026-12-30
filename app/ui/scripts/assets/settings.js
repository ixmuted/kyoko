
(function () {
  var K = window.KYOKO, el = function (id) { return document.getElementById(id); };
  function cssEsc(v) { return (window.CSS && CSS.escape) ? CSS.escape(String(v || '')) : String(v || '').replace(/["\\\]\[]/g, '\\$&'); }
  function isPhone() { return window.matchMedia && window.matchMedia('(max-width: 899px)').matches; }
  var cats = [], rules = [], serverSettings = {}, activeCat = 'general';
  var MODE_LABELS = { auto: 'Auto', normal: 'Normal', webtorrent: 'WebRTC' };
  var DANGEROUS = {
    lan_enabled: { on: true, msg: 'Exposing Kyoko on your LAN allows other devices on your network to reach the UI and API.' },
    allow_lan_indexers: { on: true, msg: 'Allows your custom search/RSS URLs to query private LAN IPs (10.x / 172.16.x / 192.168.x). Cloud metadata, link-local, and public-to-LAN redirects remain strictly blocked.' },
    allow_loopback_indexers: { on: true, msg: 'Allows your custom search/RSS URLs to query localhost (127.0.0.1 / ::1), excluding Kyoko\'s own port. Only enable if you run Jackett/Prowlarr locally.' },
    allow_overwrite: { on: true, msg: 'Allowing overwrites can replace existing files in your download folder without warning.' },
    strict_origin_guard: { on: false, msg: 'Disabling strict origin checks weakens CSRF protection.' },
    csp_strict: { on: false, msg: 'Disabling strict CSP relaxes script and resource restrictions.' },
    malware_magic_scan: { on: false, msg: 'Disabling header inspection turns off disguised binary detection.' },
    deep_content_scan: { on: false, msg: 'Disabling deep offline inspection skips PE entropy, Office macro, PDF exploit, APK permission, and archive bomb checks.' },
    online_hash_reputation: { on: true, msg: 'When enabled, only SHA-256 hashes (never files or filenames) are checked against CIRCL Hashlookup, plus VirusTotal or MalwareBazaar if you added API keys.' }
  };
  /* Category navigation & hash deep links */
  function activateCat(id) {
    if (!id || !document.querySelector('[data-cat-pane="' + cssEsc(id) + '"]')) id = 'general';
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
    if (h && document.querySelector('[data-cat-pane="' + cssEsc(h) + '"]')) activateCat(h);
  }
  window.addEventListener('hashchange', syncHash);
  /* Standard / Advanced mode */
  var mode = 'standard';
  try {
    if (!window.kyokoConsentAllows || window.kyokoConsentAllows('preferences')) {
      mode = localStorage.getItem('kyoko-settings-mode') || 'standard';
    }
  } catch (e) {}
  function setMode(m) {
    mode = m === 'advanced' ? 'advanced' : 'standard';
    document.body.classList.toggle('mode-standard', mode === 'standard');
    var b = el('modeBtn');
    if (b) {
      b.innerHTML = I('sliders-horizontal', 15) + '<span>' + (mode === 'standard' ? 'Switch to Advanced settings' : 'Switch to Standard settings') + '</span>';
      b.classList.toggle('active', mode === 'advanced');
    }
    try {
      if (!window.kyokoConsentAllows || window.kyokoConsentAllows('preferences')) {
        localStorage.setItem('kyoko-settings-mode', mode);
      } else {
        localStorage.removeItem('kyoko-settings-mode');
      }
    } catch (e) {}
  }
  if (el('modeBtn')) el('modeBtn').onclick = async function () {
    if (mode === 'standard') {
      var ok = await dialog({
        title: 'Switch to Advanced settings?',
        text: 'Advanced settings expose low-level BitTorrent, proxy, anonymity, and network controls. Changing them incorrectly can slow down or block transfers.',
        confirm: 'Enable Advanced',
        cancel: 'Stay in Standard'
      });
      if (!ok) return;
      setMode('advanced');
    } else {
      setMode('standard');
    }
  };
  /* Live search popover with blue character-match highlighting */
  var sInput = el('settingsSearchInput'), sPop = el('settingsSearchPopover'), sClear = el('settingsSearchClear');
  var sIndex = [], sMatches = [], sCursor = -1;
  function buildSearchIndex() {
    var catMeta = Object.create(null);
    $$('[data-cat-btn]').forEach(function (b) {
      var svg = b.querySelector('svg');
      catMeta[b.dataset.catBtn] = { label: (b.textContent || '').trim(), icon: svg ? svg.outerHTML : '' };
    });
    sIndex = [];
    $$('[data-setting-row]').forEach(function (row) {
      if (row.hidden || row.style.display === 'none') return;
      if (isPhone() && (row.dataset.settingRow === 'rpc_token' || row.dataset.settingRow === 'privacy_prefs')) return;
      var cid = row.dataset.cat || 'general', meta = catMeta[cid] || { label: cid, icon: '' };
      var descEl = row.querySelector('.row-desc');
      sIndex.push({
        catId: cid, catLabel: meta.label, catIcon: meta.icon,
        fieldId: row.dataset.settingRow, fieldLabel: row.dataset.label || '',
        desc: descEl ? descEl.textContent : '', hay: (row.dataset.hay || '').toLowerCase(),
        adv: row.classList.contains('adv-only') || (isPhone() && cid === 'danger')
      });
    });
  }
  function highlightMatch(text, query) {
    var raw = String(text == null ? '' : text), q = String(query || '').trim();
    if (!q) return esc(raw);
    var re = new RegExp(q.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'), 'gi');
    var out = '', last = 0, m;
    while ((m = re.exec(raw)) !== null) {
      if (!m[0].length) break;
      out += esc(raw.slice(last, m.index)) + '<mark class="hl-match">' + esc(m[0]) + '</mark>';
      last = m.index + m[0].length;
    }
    return out + esc(raw.slice(last));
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
    sMatches = sIndex.map(function (it, idx) {
      var sc = 0;
      if (typeof window.fuzzyScore === 'function') {
        var sField = window.fuzzyScore(raw, it.fieldLabel);
        var sCat = window.fuzzyScore(raw, it.catLabel);
        var sDesc = window.fuzzyScore(raw, it.desc);
        var sHay = window.fuzzyScore(raw, it.hay);
        sc = Math.max(sField * 1.15, sCat * 1.05, sDesc, sHay * 0.9);
      } else if (it.catLabel.toLowerCase().indexOf(q) >= 0 || it.fieldLabel.toLowerCase().indexOf(q) >= 0 || it.desc.toLowerCase().indexOf(q) >= 0 || it.hay.indexOf(q) >= 0) {
        sc = 500;
      }
      return { it: it, sc: sc, idx: idx };
    }).filter(function (x) { return x.sc > 0; })
      .sort(function (a, b) { return (b.sc - a.sc) || (a.idx - b.idx); })
      .slice(0, isPhone() ? 5 : 8)
      .map(function (x) { return x.it; });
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
    var target = document.querySelector('[data-setting-row="' + cssEsc(fieldId) + '"]');
    if (target && target.classList.contains('adv-only') && mode === 'standard') setMode('advanced');
    activateCat(catId);
    requestAnimationFrame(function () {
      var row = document.querySelector('[data-setting-row="' + cssEsc(fieldId) + '"]'); if (!row) return;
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
  if (sClear) sClear.onclick = function () { sInput.value = ''; sClear.hidden = true; closePop(); sInput.focus(); };
  if (sPop) sPop.addEventListener('click', function (e) { var b = e.target.closest('.spop-row'); if (b) jumpToSetting(b.dataset.cat, b.dataset.field); });
  document.addEventListener('click', function (e) { if (sPop && sPop.getAttribute('data-open') === 'true' && !e.target.closest('#setSearchWrap')) closePop(); });
  /* Instant auto-save & strict field validation */
  function isMobileUi() { return isPhone() || !!window.KyokoNative; }
  function readCtl(c) {
    var k = c.dataset.kind;
    if (k === 'switch') return c.checked;
    if (k === 'num') return c.value === '' ? null : Number(c.value);
    if (k === 'select' && c.dataset.int) return Number(c.value);
    return c.value;
  }
  var SPEED_KEYS = { dl_limit: 1, ul_limit: 1, dl_ul_limit: 1, alt_dl_limit: 1, alt_ul_limit: 1 };
  var SIZE_KEYS = { max_storage_limit: 1, daily_data_limit: 1 };
  function fmtHumanSpeed(v) {
    var s = String(v == null ? '' : v).trim().toUpperCase();
    if (!s || s === '0' || s === 'OFF') return '0';
    var m = s.match(/^([1-9]\d*)\s*(KB\/S|MB\/S|GB\/S|KB|MB|GB|K|M|G)$/);
    if (!m) return String(v == null ? '' : v);
    var u = m[2][0];
    return m[1] + (u === 'K' ? ' KB/s' : (u === 'G' ? ' GB/s' : ' MB/s'));
  }
  function fmtHumanSize(v) {
    var s = String(v == null ? '' : v).trim().toUpperCase();
    if (!s || s === '0' || s === 'OFF') return '0';
    var m = s.match(/^([1-9]\d*)\s*(MB|GB|TB|M|G|T)$/);
    if (!m) return String(v == null ? '' : v);
    var u = m[2][0];
    return m[1] + (u === 'M' ? ' MB' : (u === 'G' ? ' GB' : ' TB'));
  }
  function writeCtl(c, v) {
    var k = c.dataset.key || '';
    if (c.dataset.kind === 'switch') c.checked = !!v;
    else if (SPEED_KEYS[k]) c.value = fmtHumanSpeed(v);
    else if (SIZE_KEYS[k]) c.value = fmtHumanSize(v);
    else c.value = v == null ? '' : v;
    if (c.tagName === 'SELECT') refreshSelect(c);
    if (k === 'theme') syncThemeCards(c.value || 'system');
    if (k === 'download_dir') c.title = String(v || '');
    if (k) syncSpeedPresets(k, v);
  }
  function syncThemeCards(m) { $$('#themePicker .theme-opt').forEach(function (b) { b.classList.toggle('active', b.dataset.themeVal === m); }); }
  var fieldErrTimers = new WeakMap();
  function setFieldErr(c, msg) {
    var row = c && c.closest ? c.closest('[data-setting-row]') : null, err = row ? row.querySelector('[data-err]') : null;
    if (!err) return;
    if (fieldErrTimers.has(err)) { clearTimeout(fieldErrTimers.get(err)); fieldErrTimers.delete(err); }
    err.textContent = msg || '';
    err.hidden = !msg;
    if (msg) {
      fieldErrTimers.set(err, setTimeout(function () { err.textContent = ''; err.hidden = true; fieldErrTimers.delete(err); }, 4500));
    }
  }
  function revertCtl(c) {
    if (!c || !c.dataset || !c.dataset.key) return;
    var key = c.dataset.key;
    var prev = serverSettings[key];
    if (prev === undefined && K.settings && K.settings[key] !== undefined) prev = K.settings[key];
    if (prev === undefined) prev = c.defaultValue != null ? c.defaultValue : '';
    writeCtl(c, prev);
  }
  function reportInvalidCtl(c, msg) {
    revertCtl(c);
    if (isMobileUi()) {
      setFieldErr(c, '');
      return;
    }
    setFieldErr(c, msg);
    if (window.toast) toast(msg, 'error');
  }
  function isValidProxyUrl(v) {
    if (!v) return true;
    if (/\s/.test(v)) return false;
    try {
      var u = new URL(v);
      var okProto = ['http:', 'https:', 'socks4:', 'socks4a:', 'socks5:', 'socks5h:'].indexOf(u.protocol.toLowerCase()) >= 0;
      if (!okProto || !u.hostname) return false;
      if (u.port) {
        var pn = Number(u.port);
        if (!Number.isInteger(pn) || pn < 1 || pn > 65535) return false;
      }
      return true;
    } catch (e) { return false; }
  }
  function isValidIpOrCidr(tok) {
    var parts = tok.split('/');
    if (parts.length > 2) return false;
    var addr = parts[0], prefix = parts.length === 2 ? parts[1] : null;
    if (/^\d{1,3}(\.\d{1,3}){3}$/.test(addr)) {
      var octs = addr.split('.');
      for (var i = 0; i < 4; i++) { var n = Number(octs[i]); if (n < 0 || n > 255) return false; }
      if (prefix !== null) {
        if (!/^\d{1,2}$/.test(prefix)) return false;
        var p4 = Number(prefix); if (p4 < 0 || p4 > 32) return false;
      }
      return true;
    }
    if (addr.indexOf(':') >= 0 && /^[0-9a-fA-F:]+$/.test(addr) && addr.indexOf(':::') < 0) {
      if (prefix !== null) {
        if (!/^\d{1,3}$/.test(prefix)) return false;
        var p6 = Number(prefix); if (p6 < 0 || p6 > 128) return false;
      }
      return true;
    }
    return false;
  }
  function validateCtl(c) {
    var key = c.dataset.key || '', kind = c.dataset.kind || '';
    var raw = String(c.value == null ? '' : c.value).trim();
    if (kind === 'num') {
      var mn = c.min !== '' ? Number(c.min) : -Infinity, mx = c.max !== '' ? Number(c.max) : Infinity;
      var allowDecimal = c.step && String(c.step).indexOf('.') >= 0;
      if ((c.validity && c.validity.badInput) || raw === '') {
        return { ok: false, error: 'Enter a valid number between ' + mn + ' and ' + mx + '.' };
      }
      var v = Number(raw);
      if (!isFinite(v) || v < mn || v > mx || (!allowDecimal && !Number.isInteger(v))) {
        return { ok: false, error: 'Enter a ' + (allowDecimal ? 'number' : 'whole number') + ' between ' + mn + ' and ' + mx + '.' };
      }
      return { ok: true, value: v };
    }
    if (kind === 'time') {
      var mt = raw.match(/^([01]?\d|2[0-3]):([0-5]\d)$/);
      if (!mt) return { ok: false, error: 'Enter a valid time in HH:MM format.' };
      var normT = (mt[1].length === 1 ? '0' + mt[1] : mt[1]) + ':' + mt[2];
      return { ok: true, value: normT };
    }
    if (key === 'download_dir') {
      if (!raw || /[\x00\r\n]/.test(raw)) return { ok: false, error: 'Download folder cannot be empty.' };
      if (!/^(\/|~|[A-Za-z]:[\\/]|\\\\)/.test(raw)) return { ok: false, error: 'Enter a valid folder path (e.g. /path/to/downloads).' };
      var checkPart = raw.replace(/^[A-Za-z]:/, '');
      if (/[<>"|?*]/.test(checkPart)) return { ok: false, error: 'Download folder contains invalid path characters.' };
      return { ok: true, value: raw };
    }
    if (key === 'dl_limit' || key === 'ul_limit' || key === 'dl_ul_limit' || key === 'alt_dl_limit' || key === 'alt_ul_limit') {
      var sp = raw.toUpperCase();
      if (!sp || sp === '0' || sp === 'OFF' || sp === 'NONE' || sp === 'UNLIMITED') return { ok: true, value: '0' };
      var sm = sp.match(/^([1-9]\d*)\s*(KB\/S|MB\/S|GB\/S|KB|MB|GB|K|M|G)$/);
      if (!sm) return { ok: false, error: 'Enter 0 (Off) or a speed like 64 KB/s, 10 MB/s, or 1 GB/s (max 10 GB/s).' };
      var n = Number(sm[1]), u = sm[2][0];
      var mult = u === 'K' ? 1024 : (u === 'G' ? 1024 * 1024 * 1024 : 1024 * 1024);
      if (n * mult > 10 * 1024 * 1024 * 1024) return { ok: false, error: 'Speed limit cannot exceed 10 GB/s.' };
      return { ok: true, value: sm[1] + u };
    }
    if (key === 'max_storage_limit' || key === 'daily_data_limit') {
      var sz = raw.toUpperCase();
      if (!sz || sz === '0' || sz === 'OFF' || sz === 'NONE' || sz === 'UNLIMITED') return { ok: true, value: '0' };
      var zm = sz.match(/^([1-9]\d*)\s*(MB|GB|TB|M|G|T)$/);
      if (!zm) return { ok: false, error: 'Enter 0 (Off) or a size like 500 MB, 5 GB, 10 GB, or 1 TB.' };
      return { ok: true, value: zm[1] + zm[2][0] };
    }
    if (key === 'min_split_size') {
      var ms = raw.toUpperCase();
      var mm = ms.match(/^([1-9]\d{0,3})M$/);
      if (!mm || Number(mm[1]) < 1 || Number(mm[1]) > 1024) return { ok: false, error: 'Minimum split size must be between 1M and 1024M.' };
      return { ok: true, value: ms };
    }
    if (key === 'bt_request_peer_speed_limit') {
      if (raw.toLowerCase() === 'auto') return { ok: true, value: 'auto' };
      var psl = raw.toUpperCase();
      if (!/^[1-9]\d*[KM]$/.test(psl)) return { ok: false, error: 'Use auto or a speed like 200K, 15M, 50M.' };
      return { ok: true, value: psl };
    }
    if (key === 'max_peers') {
      if (raw.toLowerCase() === 'auto') return { ok: true, value: 'auto' };
      if (!/^\d+$/.test(raw)) return { ok: false, error: 'Max peers must be auto or a whole number between 10 and 500.' };
      var mp = Number(raw);
      if (mp < 10 || mp > 500) return { ok: false, error: 'Max peers must be auto or a whole number between 10 and 500.' };
      return { ok: true, value: mp };
    }
    if (key === 'proxy_url' || key === 'tor_socks5_proxy') {
      if (!isValidProxyUrl(raw)) return { ok: false, error: 'Enter a valid proxy URL (e.g. socks5://127.0.0.1:9050) or leave blank.' };
      return { ok: true, value: raw };
    }
    if (key === 'net_interface') {
      if (raw && !/^[A-Za-z0-9][A-Za-z0-9._:@-]{0,63}$/.test(raw)) return { ok: false, error: 'Enter a valid network interface (e.g. eth0, wg0) or leave blank.' };
      return { ok: true, value: raw };
    }
    if (key === 'lan_allowed_ips') {
      if (!raw) return { ok: true, value: '' };
      var toks = raw.split(','), cleaned = [];
      for (var ti = 0; ti < toks.length; ti++) {
        var tk = toks[ti].trim();
        if (!tk || !isValidIpOrCidr(tk)) return { ok: false, error: 'Enter comma-separated IPs or CIDRs (e.g. 192.168.1.0/24).' };
        cleaned.push(tk);
      }
      return { ok: true, value: cleaned.join(',') };
    }
    if (key === 'blocked_extensions') {
      if (!raw) return { ok: true, value: '' };
      var exts = raw.split(','), cleanExts = [];
      for (var ei = 0; ei < exts.length; ei++) {
        var ex = exts[ei].trim().toLowerCase();
        if (!/^\.?[a-z0-9]{1,15}$/.test(ex)) return { ok: false, error: 'Enter comma-separated file extensions (e.g. .exe,.bat).' };
        cleanExts.push(ex.charAt(0) === '.' ? ex : '.' + ex);
      }
      return { ok: true, value: cleanExts.join(',') };
    }
    if (key === 'virustotal_api_key' || key === 'malwarebazaar_api_key') {
      if (!raw || raw === '********') return { ok: true, value: raw };
      if (raw.length > 256 || /[\x00-\x20\x7f]/.test(raw)) {
        return { ok: false, error: 'Enter a valid API key with no spaces or control characters (max 256 chars).' };
      }
      return { ok: true, value: raw };
    }
    if (key === 'user_agent') {
      if (!raw || raw.length > 120 || /[\x00-\x1f]/.test(raw) || !/[A-Za-z0-9]/.test(raw)) {
        return { ok: false, error: 'Enter a valid user agent (e.g. KYOKO/2.0).' };
      }
      return { ok: true, value: raw };
    }
    return { ok: true, value: readCtl(c) };
  }
  async function savePatch(patch, restartHint, sourceCtl) {
    if (!patch || !Object.keys(patch).length) return true;
    var verifyingApiKey = ('virustotal_api_key' in patch && patch.virustotal_api_key && patch.virustotal_api_key !== '********') ||
      ('malwarebazaar_api_key' in patch && patch.malwarebazaar_api_key && patch.malwarebazaar_api_key !== '********');
    if (verifyingApiKey) toast('Verifying API key\u2026', 'info');
    var r = await api('settings', patch);
    if (!r.ok) {
      var errCtl = sourceCtl || (r.invalid_key ? document.querySelector('[data-key="' + r.invalid_key + '"]') : null);
      if (errCtl) reportInvalidCtl(errCtl, r.error || 'Could not save setting');
      if (verifyingApiKey || r.invalid_key || (!errCtl && !isMobileUi())) toast(r.error || 'Could not save setting', 'error');
      return false;
    }
    if (verifyingApiKey) toast('API key verified and saved', 'success');
    serverSettings = Object.assign(serverSettings, r.settings || patch);
    K.settings = Object.assign(K.settings || {}, serverSettings);
    K.timeFormat = serverSettings.time_format || K.timeFormat;
    if (patch.torrent_engine_mode && el('engModeCell')) el('engModeCell').textContent = MODE_LABELS[patch.torrent_engine_mode] || patch.torrent_engine_mode;
    if (('engine_backend' in patch || 'torrent_engine_mode' in patch || 'anonymous_mode' in patch || 'privacy_mask_ip' in patch || 'proxy_url' in patch) && window.kyApplyEngineBackendGuards) window.kyApplyEngineBackendGuards(serverSettings.engine_backend, serverSettings.torrent_engine_mode);
    if (window.postExtToken) window.postExtToken();
    if (window.kyRefreshStorageAndUsage && (
      'max_storage_limit' in patch || 'daily_data_limit' in patch ||
      'min_battery_percent' in patch || 'battery_saver_on_battery' in patch ||
      'dl_limit' in patch || 'ul_limit' in patch || 'alt_dl_limit' in patch || 'alt_ul_limit' in patch
    )) {
      window.kyRefreshStorageAndUsage();
    }
    if (r.restart_needed || restartHint) toast('Restart Kyoko to apply', 'info');
    return true;
  }
  function syncSpeedPresets(key, val) {
    var cur = String(val || '').trim().toUpperCase();
    $$('[data-preset-key="' + key + '"]').forEach(function (btn) {
      btn.classList.toggle('active', String(btn.dataset.speedPreset || '').toUpperCase() === cur);
    });
  }
  document.addEventListener('click', function (e) {
    var pb = e.target.closest('[data-speed-preset]');
    if (pb && !pb.disabled) {
      var pk = pb.dataset.presetKey, pv = pb.dataset.speedPreset;
      var inp = document.querySelector('[data-key="' + pk + '"]');
      if (inp) inp.value = SPEED_KEYS[pk] ? fmtHumanSpeed(pv) : (SIZE_KEYS[pk] ? fmtHumanSize(pv) : pv);
      syncSpeedPresets(pk, pv);
      var patch = {}; patch[pk] = pv;
      savePatch(patch);
      return;
    }
    var b = e.target.closest('[data-theme-val]'); if (!b) return;
    var val = b.dataset.themeVal, inp = document.querySelector('[data-key="theme"]');
    if (inp) inp.value = val; syncThemeCards(val); applyTheme(val); savePatch({ theme: val });
  });
  function updateNotifBadge() { if (window.kyUpdateNotifBadge) window.kyUpdateNotifBadge(); }
  function applyPlatformCapabilityGuards() { if (window.kyApplyPlatformCapabilityGuards) window.kyApplyPlatformCapabilityGuards(); }
  document.addEventListener('change', async function (e) {
    var c = e.target; if (!c.dataset || !c.dataset.key || c.disabled) return;
    var key = c.dataset.key, kind = c.dataset.kind;
    if (kind !== 'switch' && kind !== 'select' && kind !== 'time') return;
    if (key === 'notify_browser_desktop' && c.checked) {
      var rt = window.kyokoHasNativeNotify ? kyokoHasNativeNotify() : ('Notification' in window ? 'web' : '');
      if (rt === 'android') {
        if (window.KyokoNative && window.KyokoNative.hasNotifyPermission && !window.KyokoNative.hasNotifyPermission()) {
          if (window.KyokoNative.requestNotifyPermission) window.KyokoNative.requestNotifyPermission();
        }
        updateNotifBadge();
      } else if (rt !== 'desktop') {
        if (!('Notification' in window)) { toast('System notifications unsupported', 'error'); c.checked = false; return; }
        if (Notification.permission === 'default') {
          var perm = await Notification.requestPermission(); updateNotifBadge();
          if (perm !== 'granted') { toast('Browser permission not granted', 'error'); c.checked = false; return; }
        } else if (Notification.permission === 'denied') { toast('Notifications blocked in browser settings', 'error'); c.checked = false; return; }
        updateNotifBadge();
      }
    }
    if (DANGEROUS[key] && c.checked === DANGEROUS[key].on) {
      var ok = await dialog({ title: 'Confirm change', text: DANGEROUS[key].msg, danger: true, confirm: c.checked ? 'Enable' : 'Disable' });
      if (!ok) { c.checked = !c.checked; return; }
    }
    if (key === 'security_protection_level' && String(c.value) === 'off') {
      var okOff = await dialog({
        title: 'Disable security protection?',
        text: 'This turns off real-time malware scanning, executable download hardening, and extra safety checks. Only disable protection if you trust every torrent you download.',
        danger: true,
        confirm: 'Disable',
      });
      if (!okOff) {
        c.value = String((serverSettings && serverSettings.security_protection_level) || 'normal');
        if (c.tagName === 'SELECT') refreshSelect(c);
        return;
      }
    }
    if (kind === 'time') {
      var tv = validateCtl(c);
      if (!tv.ok) { reportInvalidCtl(c, tv.error); return; }
      c.value = tv.value;
      setFieldErr(c, '');
    }
    var p = {}; p[key] = readCtl(c); var okF = await savePatch(p, !!c.dataset.restart, c); if (key === 'notify_badge' && okF && window.KyokoNative && window.KyokoNative.setNotifBadge) { try { window.KyokoNative.setNotifBadge(!!p[key]); } catch (e) {} } if (key === 'ui_font' && okF) { var isNative = !!(window.KyokoNative || (window.pywebview && window.pywebview.api)); if (isNative) toast('Font saved — restart Kyoko to apply', 'info'); else { if (window.applyFont) applyFont(c.value); location.reload(); } }
  });
  function commitTextCtl(c) {
    if (!c || !c.dataset || !c.dataset.key || c.disabled) return;
    if (c.dataset.kind === 'switch' || c.dataset.kind === 'select') return;
    var chk = validateCtl(c);
    if (!chk.ok) { reportInvalidCtl(c, chk.error); return; }
    setFieldErr(c, '');
    var val = chk.value, key = c.dataset.key;
    if (String(c.value) !== String(val)) c.value = val;
    if (JSON.stringify(val) === JSON.stringify(serverSettings[key])) { syncSpeedPresets(key, val); return; }
    var p = {}; p[key] = val; syncSpeedPresets(key, val); savePatch(p, !!c.dataset.restart, c);
  }
  document.addEventListener('focus', function (e) { if (e.target && e.target.dataset && e.target.dataset.key) setFieldErr(e.target, ''); }, true);
  document.addEventListener('blur', function (e) { if (e.target && e.target.dataset && e.target.dataset.key) commitTextCtl(e.target); }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && e.target && e.target.dataset && e.target.dataset.key && e.target.tagName === 'INPUT') { e.preventDefault(); commitTextCtl(e.target); e.target.blur(); }
  });
  /* Sound, Folder Picker, Shortcuts */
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
    fr.onload = function () {
      var b64 = String(fr.result || ''); el('soundNameVal').value = f.name; el('soundB64Val').value = b64; syncSoundUi();
      savePatch({ notify_custom_sound_name: f.name, notify_custom_sound_b64: b64 });
    };
    fr.readAsDataURL(f);
  };
  el('btnClearSound').onclick = function () { el('soundNameVal').value = ''; el('soundB64Val').value = ''; syncSoundUi(); savePatch({ notify_custom_sound_name: '', notify_custom_sound_b64: '' }); };
  el('btnTestSound').onclick = function () { playNotifySound(el('soundB64Val').value || ''); };
  if (el('btnTestNotif')) el('btnTestNotif').onclick = function () { notifyEvent('Kyoko notification test', 'Alerts are active on this device.', 'success', { force: true }); };
  if (el('pickDir')) el('pickDir').onclick = async function () {
    var i = document.querySelector('[data-key="download_dir"]');
    var p = await pickPath({ start: i ? i.value : '', title: 'Select download folder' });
    if (p && i) { i.value = p; i.title = p; savePatch({ download_dir: p }); }
  };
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
  var _activeScFinish = null;
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-sc-key]'); if (!b) return;
    if (_activeScFinish) { _activeScFinish(null); _activeScFinish = null; }
    var key = b.dataset.scKey;
    $$('.sc-btn.recording').forEach(function (x) { x.classList.remove('recording'); });
    b.classList.add('recording'); b.textContent = 'Press key…'; window.__recordingShortcut = true;
    function finish(combo) {
      if (_activeScFinish === finish) _activeScFinish = null;
      window.__recordingShortcut = false; document.removeEventListener('keydown', onKey, true); b.classList.remove('recording');
      if (combo) {
        var prev = shortcuts[key];
        shortcuts[key] = combo; K.shortcuts = Object.assign(K.shortcuts || {}, shortcuts); b.textContent = combo;
        act('save_shortcuts', { shortcuts: shortcuts }).then(function (r) {
          if (!r.ok) {
            shortcuts[key] = prev;
            if (K.shortcuts) K.shortcuts[key] = prev;
            b.textContent = prev || 'Unset';
            toast(r.error || 'Could not save', 'error');
          }
        });
      } else b.textContent = shortcuts[key] || 'Unset';
    }
    _activeScFinish = finish;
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
    if (r.ok && r.shortcuts) { shortcuts = Object.assign({}, r.shortcuts); K.shortcuts = Object.assign(K.shortcuts || {}, shortcuts); renderShortcuts(); }
  };
  /* Categories, Rules, Sources, RSS, Drive, Token */
  function saveCatsRules() { savePatch({ categories: cats.slice(), auto_cat_rules: rules.filter(function (r) { return r.ext.trim(); }) }); }
  function renderCats() {
    var phone = isPhone();
    el('catChips').innerHTML = cats.map(function (c) {
      var canRm = phone ? (cats.length > 1 || c !== 'Default') : (c !== 'Default');
      var icoSz = phone ? 17 : 15;
      return '<span class="chip"><span class="chip-lbl">' + I('tag', phone ? 15 : 13) + '<span>' + esc(c) + '</span></span>' +
        (canRm ? '<button type="button" class="x" data-rmcat="' + esc(c) + '" aria-label="Remove ' + esc(c) + '">' + I('x', icoSz) + '</button>' : '') + '</span>';
    }).join('');
  }
  function addCat() {
    var inp = el('catNew');
    var v = inp.value.trim(); if (!v) return;
    var invalidMsg = '';
    if (v.length > 32 || /[\/\\]|\.\.|[\x00-\x1f]/.test(v)) invalidMsg = 'Category name cannot contain slashes or control characters.';
    else if (cats.some(function (c) { return c.toLowerCase() === v.toLowerCase(); })) invalidMsg = 'Category already exists';
    if (invalidMsg) {
      inp.value = '';
      if (!isMobileUi()) toast(invalidMsg, 'error');
      return;
    }
    cats.push(v); inp.value = ''; renderCats(); renderRules(); fillRssCats(); saveCatsRules();
  }
  el('catAdd').onclick = addCat; el('catNew').addEventListener('keydown', function (e) { if (e.key === 'Enter') addCat(); });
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
  document.addEventListener('blur', function (e) {
    var i = e.target.dataset && e.target.dataset.rext;
    if (i == null) return;
    var idx = Number(i), raw = String(e.target.value || '').trim();
    if (!raw) {
      e.target.value = rules[idx] ? (rules[idx].ext || '') : '';
      return;
    }
    var toks = raw.split(','), clean = [], ok = true;
    for (var ti = 0; ti < toks.length; ti++) {
      var tk = toks[ti].trim().replace(/^\.+/, '').toLowerCase();
      if (!/^[a-z0-9]{1,15}$/.test(tk)) { ok = false; break; }
      if (clean.indexOf(tk) < 0) clean.push(tk);
    }
    if (!ok || !clean.length) {
      e.target.value = rules[idx] ? (rules[idx].ext || '') : '';
      if (!isMobileUi()) toast('Enter comma-separated file extensions (e.g. mkv,mp4).', 'error');
      return;
    }
    var joined = clean.join(',');
    e.target.value = joined;
    rules[idx].ext = joined;
    saveCatsRules();
  }, true);
  document.addEventListener('change', function (e) { var i = e.target.dataset && e.target.dataset.rcat; if (i != null) { rules[Number(i)].category = e.target.value; saveCatsRules(); } });
  el('ruleAdd').onclick = function () { rules.push({ ext: '', category: cats[0] || 'Default' }); renderRules(); };
  function renderSources() {
    var list = serverSettings.custom_search_urls || [];
    var box = el('srcList'); if (!box) return;
    box.hidden = !list.length;
    box.innerHTML = list.length ? list.map(function (c) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(c.name) + '</div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(c.url) + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmsrc="' + esc(c.id) + '">Remove</button></div></div>';
    }).join('') : '';
  }
  el('srcAdd').onclick = async function () {
    var nm = el('srcName').value.trim(), url = el('srcUrl').value.trim();
    var validUrl = false;
    try {
      var pu = new URL(url.replace(/\{(?:query|q)\}/g, 'test'));
      validUrl = (pu.protocol === 'http:' || pu.protocol === 'https:') && !!pu.hostname && (/\{query\}|\{q\}/.test(url));
    } catch (e) {}
    if (!nm || !validUrl) {
      el('srcName').value = ''; el('srcUrl').value = '';
      if (!isMobileUi()) toast(!nm ? 'Enter a source name' : 'Enter a valid http(s) URL containing {query} or {q}', 'error');
      return;
    }
    var r = await act('add_custom_search', { name: nm, url: url });
    if (!r.ok) {
      el('srcName').value = ''; el('srcUrl').value = '';
      if (!isMobileUi()) toast(r.error || 'Could not add source', 'error');
      return;
    }
    serverSettings.custom_search_urls = r.custom_search_urls; el('srcName').value = ''; el('srcUrl').value = ''; renderSources();
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmsrc]'); if (!b) return;
    var r = await act('remove_custom_search', { id: b.dataset.rmsrc });
    if (r.ok) { serverSettings.custom_search_urls = r.custom_search_urls; renderSources(); }
  });
  function fillRssCats() { var s = el('rssCat'); if (s) s.innerHTML = cats.map(function (c) { return '<option value="' + esc(c) + '">' + esc(c) + '</option>'; }).join(''); }
  function renderRss() {
    var list = serverSettings.rss_feeds || [];
    el('rssList').innerHTML = list.length ? list.map(function (f) {
      return '<div class="row"><div class="row-main"><div class="row-title">' + esc(f.name) + ' <span class="badge">' + esc(f.category || 'Default') + '</span></div><div class="row-desc mono" style="overflow-wrap:anywhere">' + esc(f.url) + (f.pattern ? ' · ' + esc(f.pattern) : '') + '</div></div><div class="row-ctl"><button class="btn sm danger" type="button" data-rmrss="' + esc(f.id) + '">Remove</button></div></div>';
    }).join('') : '';
  }
  el('rssAdd').onclick = async function () {
    var rName = el('rssName').value.trim(), rUrl = el('rssUrl').value.trim(), rPat = el('rssPat').value.trim();
    var urlOk = false;
    try { var ru = new URL(rUrl); urlOk = (ru.protocol === 'http:' || ru.protocol === 'https:') && !!ru.hostname; } catch (e) {}
    var patOk = true;
    if (rPat) { try { new RegExp(rPat); } catch (e) { patOk = false; } }
    if (!urlOk || !patOk) {
      el('rssName').value = el('rssUrl').value = el('rssPat').value = '';
      if (!isMobileUi()) toast(!urlOk ? 'Enter a valid http(s) RSS feed URL' : 'Enter a valid match pattern (regex)', 'error');
      return;
    }
    var r = await act('add_rss', { name: rName, url: rUrl, pattern: rPat, category: el('rssCat').value });
    if (!r.ok) {
      el('rssName').value = el('rssUrl').value = el('rssPat').value = '';
      if (!isMobileUi()) toast(r.error || 'Could not add feed', 'error');
      return;
    }
    var s = await api('settings', {}); serverSettings = s.settings || serverSettings; el('rssName').value = el('rssUrl').value = el('rssPat').value = ''; renderRss();
  };
  el('rssPoll').onclick = async function () {
    toast('Checking feeds…'); var r = await act('poll_rss'); var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss();
    toast(r.ok ? ((r.added || 0) + ' new item(s) queued') : (r.error || 'Check failed'), r.ok ? 'success' : 'error');
  };
  document.addEventListener('click', async function (e) {
    var b = e.target.closest('[data-rmrss]'); if (!b) return;
    var r = await act('remove_rss', { feed_id: b.dataset.rmrss });
    if (r.ok) { var s = await api('settings', {}); serverSettings = s.settings || serverSettings; renderRss(); }
  });
  async function driveState() {
    var p = await api('poll', {}), box = el('driveState'); if (!box) return;
    if (!K.inColab) { box.textContent = 'Disabled outside Google Colab.'; return; }
    var on = !!(p && p.drive_mounted);
    box.textContent = on ? ('Mounted' + (p.drive_free ? ' · ' + fmtBytes(p.drive_free) + ' free' : '')) : 'Not mounted yet.';
    if (el('driveMount')) el('driveMount').classList.toggle('hidden', on);
    if (el('driveSync')) el('driveSync').classList.toggle('hidden', !on);
  }
  if (el('driveMount')) el('driveMount').onclick = async function () { var r = await act('mount_drive'); toast(r.ok ? 'Google Drive mounted' : 'Could not mount Drive', r.ok ? 'success' : 'error'); driveState(); };
  if (el('driveSync')) el('driveSync').onclick = async function () { var r = await act('sync_all_drive'); toast(r.ok ? 'Syncing ' + (r.started || 0) + ' item(s)' : (r.error || 'Sync failed'), r.ok ? 'success' : 'error'); };
  var tokShown = false, tok = '', tokIsFull = false;
  async function loadTok() {
    var r = await api('security_info', {});
    if (r.ok) {
      tok = r.token_preview || '';
      tokIsFull = false;
      el('tokVal').value = tok;
      el('tokVal').type = 'text';
      if (el('tokEye')) el('tokEye').title = 'Full token hidden for security — rotate to reveal a new one';
      if (el('tokCopy')) el('tokCopy').disabled = true;
    }
  }
  el('tokEye').onclick = function () {
    if (!tokIsFull) { toast('Full token hidden for security. Rotate token to generate and copy a new one.', 'info'); return; }
    tokShown = !tokShown; el('tokVal').type = tokShown ? 'text' : 'password';
  };
  el('tokCopy').onclick = function () {
    if (!tokIsFull) { toast('Rotate token to copy a fresh full token.', 'info'); return; }
    copyText(tok).then(function (ok) { toast(ok ? 'Copied' : 'Copy failed', ok ? 'success' : 'error'); });
  };
  el('tokRot').onclick = async function () {
    if (!await dialog({ title: 'Rotate RPC Auth Token?', text: 'Extensions and open tabs will reconnect with the new token.', confirm: 'Rotate', danger: true })) return;
    var r = await api('rotate_token', {}); if (r.ok) { tok = r.token; tokIsFull = true; tokShown = false; K.token = r.token; el('tokVal').value = tok; el('tokVal').type = 'password'; if (el('tokCopy')) el('tokCopy').disabled = false; toast('Token rotated — copy it now if needed', 'success'); } else toast(r.error || 'Failed', 'error');
  };
  el('rsaRot').onclick = async function () { if (!await dialog({ title: 'Generate new signing key?', confirm: 'Generate' })) return; var r = await api('rotate_rsa', {}); toast(r.ok ? 'Signing key updated' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); };
  el('secLog').onclick = async function () {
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
      if (!await dialog({ title: 'Create encrypted backup', text: 'Choose a passphrase (12+ characters) to protect this vault.', confirm: 'Create backup', html: '<div class="field"><label for="bkPass">Passphrase</label><input id="bkPass" class="input" type="password" autocomplete="new-password"></div>' })) return;
      var pass = document.getElementById('bkPass').value; if (pass.length < 12) { toast('Use at least 12 characters', 'error'); return; }
      var r = await act('export_e2ee_backup', { passphrase: pass }); if (r.ok) { saveFile('kyoko-backup.enc.json', r.vault || r); toast('Backup created', 'success'); } else toast(r.error || 'Backup failed', 'error');
    },
    clearSearches: async function () { if (!await dialog({ title: 'Clear search history?', danger: true, confirm: 'Clear' })) return; var r = await act('clear_search_history'); toast(r.ok ? 'Search history cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    viewLog: async function () {
      var r = await act('get_logs');
      var lines = (r.logs || []).map(function (l) { return typeof l === 'string' ? l : ((l.time || l.ts || '') + ' ' + (l.level || '') + ' ' + (l.msg || l.message || JSON.stringify(l))); });
      dialog({ title: 'Engine log', wide: true, flushHead: true, hideActions: true, html: '<div class="hash"><pre style="max-height:340px;overflow:auto;font-size:12px">' + (lines.length ? esc(lines.slice(-100).join('\n')) : 'No messages yet.') + '</pre></div>' });
    },
    clearDownloadedFiles: async function () { if (!await typedConfirm({ title: 'Clear downloaded files?', text: 'Permanently deletes all stored files inside your downloads folder. Your app settings and library history remain intact.', word: 'DELETE', confirm: 'Clear files' })) return; var r = await act('clear_downloaded_files'); toast(r.ok ? (r.message || 'Downloaded files cleared') : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    clearHistory: async function () { if (!await typedConfirm({ title: 'Clear transfer history?', text: 'Removes all past transfer entries. Files remain on disk.', word: 'CLEAR', confirm: 'Clear history' })) return; var r = await act('clear_history'); if (r.ok) { var cb = document.querySelector('[data-do="clearHistory"]'); if (cb) cb.disabled = true; } toast(r.ok ? 'History cleared' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    resetSettings: async function () { if (!await typedConfirm({ title: 'Reset all settings?', text: 'Restores factory defaults. Transfers and history remain intact.', word: 'RESET', confirm: 'Reset settings' })) return; var r = await act('reset_settings'); if (r.ok) { toast('Settings reset', 'success'); setTimeout(function () { location.reload(); }, 600); } else toast(r.error || 'Reset failed', 'error'); },
    deleteAll: async function () { if (!await typedConfirm({ title: 'Delete all Kyoko data?', text: 'History, searches, uploads, and temp archives will be permanently deleted.', word: 'DELETE', confirm: 'Delete data' })) return; var r = await act('delete_all_user_data'); toast(r.ok ? 'Data deleted' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); },
    panic: async function () { if (!await typedConfirm({ title: 'Run panic wipe?', text: 'Immediately erases history, logs, and local auth keys.', word: 'WIPE', confirm: 'Panic wipe' })) return; var r = await act('panic_wipe'); toast(r.ok ? 'Local traces wiped' : (r.error || 'Failed'), r.ok ? 'success' : 'error'); }
  };
  document.addEventListener('click', function (e) { var b = e.target.closest('[data-do]'); if (b && actions[b.dataset.do]) actions[b.dataset.do](); });
  function verifyKyokoVaultEnvelope(data) {
    if (!data || typeof data !== 'object' || Array.isArray(data)) return { ok: false, error: 'Not a valid Kyoko encrypted vault file.' };
    var fmt = data.format;
    if (fmt !== 'KYOKO-E2EE-VAULT-2' && fmt !== 'KYOKO-E2EE-VAULT-1') {
      return { ok: false, error: 'Not a genuine Kyoko vault file.' };
    }
    if (!data.salt_b64 || !data.nonce_b64 || !data.ciphertext_b64) {
      return { ok: false, error: 'Incomplete or corrupted Kyoko vault.' };
    }
    if (fmt === 'KYOKO-E2EE-VAULT-2') {
      if (data.kyoko_origin !== 'kyoko.vault') return { ok: false, error: 'Vault origin check failed: not created by Kyoko.' };
      if (!/^KYK-[0-9A-Fa-f]{16}$/.test(String(data.feature_code || ''))) return { ok: false, error: 'Invalid Kyoko vault feature code.' };
      if (!/^[0-9a-fA-F]{128}$/.test(String(data.kyoko_seal || '')) || !/^[0-9a-fA-F]{128}$/.test(String(data.vault_mac || ''))) {
        return { ok: false, error: 'Missing or invalid Kyoko authenticity seal.' };
      }
      return { ok: true, badge: 'Verified Kyoko Vault (' + data.feature_code + ')' };
    }
    return { ok: true, badge: 'Kyoko Vault (Legacy v1)' };
  }
  el('importFile').addEventListener('change', async function (e) {
    var f = e.target.files[0]; e.target.value = ''; if (!f) return;
    if (!/\.json$/i.test(f.name || '')) { toast('Only .json backup files are accepted', 'error'); return; }
    if (f.size > 1048576) { toast('Backup file exceeds 1 MB limit', 'error'); return; }
    var data; try { data = JSON.parse(await f.text()); } catch (err) { toast('Invalid JSON file', 'error'); return; }
    if (importMode === 'vault') {
      var check = verifyKyokoVaultEnvelope(data);
      if (!check.ok) { toast(check.error, 'error'); return; }
      if (!await dialog({ title: 'Restore encrypted backup', text: check.badge, confirm: 'Restore', html: '<div class="field"><label for="rsPass">Passphrase</label><input id="rsPass" class="input" type="password" autocomplete="off"></div>' })) return;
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
    renderCats(); renderRules(); renderSources(); renderRss(); fillRssCats(); syncSoundUi(); updateNotifBadge(); applyPlatformCapabilityGuards();
    driveState(); if (!isPhone()) loadTok(); loadShortcutsPanel().then(applyPlatformCapabilityGuards);
    if (isPhone()) {
      if (el('srcName')) { el('srcName').value = ''; el('srcName').placeholder = 'Name'; }
      if (el('srcUrl')) { el('srcUrl').value = ''; el('srcUrl').placeholder = 'URL'; }
      if (el('catNew')) { el('catNew').value = ''; }
    }
  }
  function initShortcutRow() { var r = el('desktopShortcutRow'), b = el('btnAddShortcut'), api = window.pywebview && window.pywebview.api; applyPlatformCapabilityGuards(); if (!r || !b || !api || !api.create_shortcut) return; r.classList.remove('hidden'); b.onclick = async function () { b.disabled = true; try { var res = await api.create_shortcut(); toast(res && res.ok ? (res.msg || 'Shortcut created') : ((res && res.error) || 'Failed to create shortcut'), res && res.ok ? 'success' : 'error'); } catch (e) { toast('Failed to create shortcut', 'error'); } b.disabled = false; }; }
  window.addEventListener('pywebviewready', initShortcutRow);
  buildSearchIndex(); setMode(mode); syncHash(); load(); initShortcutRow(); applyPlatformCapabilityGuards();
})();
