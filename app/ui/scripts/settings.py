SETTINGS_GUARDS_JS = r"""
(function () {
  var K = window.KYOKO || {}, el = function (id) { return document.getElementById(id); };
  function isPhone() { return window.matchMedia && window.matchMedia('(max-width: 899px)').matches; }
  function updateNotifBadge() {
    var badge = el('notifPermBadge');
    var sw = document.querySelector('[data-key="notify_browser_desktop"]');
    var swRow = sw && sw.closest ? sw.closest('.row') : null;
    var rt = window.kyokoHasNativeNotify ? kyokoHasNativeNotify() : ('Notification' in window ? 'web' : '');
    function setSwState(disabled, tip) {
      if (!sw) return;
      sw.disabled = !!disabled;
      if (swRow) { swRow.style.opacity = disabled ? '0.6' : ''; swRow.title = tip || ''; }
    }
    if (rt === 'desktop') { if (badge) { badge.textContent = 'Native OS'; badge.className = 'badge success'; } setSwState(false, ''); return; }
    if (rt === 'android') {
      var ok = !(window.KyokoNative && window.KyokoNative.hasNotifyPermission) || !!window.KyokoNative.hasNotifyPermission();
      if (badge) { badge.textContent = ok ? 'Allowed' : 'Permission needed'; badge.className = 'badge ' + (ok ? 'success' : 'warn'); }
      setSwState(false, ok ? '' : 'Enable to request Android notification permission');
      return;
    }
    if (!('Notification' in window)) {
      if (badge) { badge.textContent = 'Unsupported'; badge.className = 'badge'; }
      if (sw && sw.checked) sw.checked = false;
      setSwState(true, 'System notifications are not supported in this browser');
      return;
    }
    var p = Notification.permission;
    if (badge) {
      badge.textContent = p === 'granted' ? 'Allowed' : (p === 'denied' ? 'Blocked' : 'Permission needed');
      badge.className = 'badge ' + (p === 'granted' ? 'success' : (p === 'denied' ? 'bad' : 'warn'));
    }
    if (p === 'denied') { if (sw && sw.checked) sw.checked = false; setSwState(true, 'Blocked in browser site settings — allow notifications to enable'); }
    else setSwState(false, '');
  }
  function toggleRowDisabled(key, disabled, badgeText, reason) {
    var row = document.querySelector('[data-setting-row="' + key + '"]');
    if (!row) return;
    row.classList.toggle('colab-disabled', !!disabled);
    if (reason && disabled) row.title = reason; else if (!disabled) row.removeAttribute('title');
    row.querySelectorAll('input, select, button').forEach(function (ctl) { ctl.disabled = !!disabled; });
    row.querySelectorAll('.kdd-trigger').forEach(function (ctl) { ctl.disabled = !!disabled; });
    var titleEl = row.querySelector('.row-title');
    if (titleEl) {
      var old = titleEl.querySelector('.ky-plat-badge');
      if (disabled && badgeText) {
        if (old) {
          old.textContent = badgeText;
          if (reason) old.title = reason; else old.removeAttribute('title');
        } else if (!titleEl.querySelector('.badge[title]')) {
          var sp = document.createElement('span');
          sp.className = 'badge ky-plat-badge';
          sp.textContent = badgeText;
          if (reason) sp.title = reason;
          titleEl.appendChild(document.createTextNode(' '));
          titleEl.appendChild(sp);
        }
      } else if (old) {
        old.remove();
      }
    }
  }
  function setRowHidden(key, hidden) {
    var row = document.querySelector('[data-setting-row="' + key + '"]');
    if (!row) return;
    row.hidden = !!hidden;
    row.style.display = hidden ? 'none' : '';
  }
  var ARIA2_UNSUPPORTED_KEYS = ['enable_upnp', 'enable_natpmp', 'announce_to_all_trackers', 'ip_blocklist_enabled'];
  var LIBTORRENT_UNSUPPORTED_KEYS = [
    'file_allocation', 'max_connections_per_server', 'split_count', 'min_split_size',
    'bt_request_peer_speed_limit', 'max_tries', 'piece_retry_wait', 'tracker_timeout',
    'optimize_concurrent_downloads', 'save_metadata', 'check_integrity', 'allow_overwrite', 'reuse_uri'
  ];
  var WEBRTC_LOCAL_ONLY_KEYS = [
    'engine_backend', 'bt_max_open_files', 'connect_timeout', 'user_agent',
    'sequential', 'max_parallel', 'first_last_piece', 'auto_recheck_missing', 'seed_ratio', 'seed_time', 'max_storage_limit',
    'dl_limit', 'ul_limit', 'dl_ul_limit', 'daily_data_limit', 'min_battery_percent', 'battery_saver_on_battery',
    'alt_speed_enabled', 'alt_dl_limit', 'alt_ul_limit', 'alt_schedule_enabled', 'alt_schedule_start', 'alt_schedule_end',
    'bt_port', 'max_peers', 'enable_dht', 'enable_dht6', 'enable_pex', 'enable_lpd',
    'enable_upnp', 'enable_natpmp', 'announce_to_all_trackers', 'require_crypto', 'net_interface', 'disk_cache_mb', 'ip_blocklist_enabled'
  ];
  var WEBRTC_PRIVACY_CONFLICT_KEYS = [
    'anonymous_mode', 'privacy_mask_ip', 'privacy_kill_switch', 'tor_socks5_proxy',
    'disable_dht_anon', 'disable_lpd_pex_anon', 'proxy_url'
  ];
  function applyEngineBackendGuards(overrideBackend, overrideMode) {
    var bCtl = document.querySelector('[data-key="engine_backend"]');
    var mCtl = document.querySelector('[data-key="torrent_engine_mode"]');
    var backend = String(overrideBackend || (bCtl && bCtl.value) || (K.settings && K.settings.engine_backend) || 'libtorrent').toLowerCase();
    var mode = String(overrideMode || (mCtl && mCtl.value) || (K.settings && K.settings.torrent_engine_mode) || 'auto').toLowerCase();
    var isWr = mode === 'webtorrent';
    var isAria2 = backend === 'aria2';
    var isLt = backend === 'libtorrent';
    WEBRTC_LOCAL_ONLY_KEYS.forEach(function (k) {
      if (isWr) toggleRowDisabled(k, true, 'Local engine only', 'Not used in WebRTC-only mode — switch Engine mode to Normal or Auto');
      else toggleRowDisabled(k, false);
    });
    WEBRTC_PRIVACY_CONFLICT_KEYS.forEach(function (k) {
      if (isWr) toggleRowDisabled(k, true, 'Conflicts with WebRTC', 'Cannot be combined with WebRTC mode — browsers bypass proxies for WebRTC');
      else toggleRowDisabled(k, false);
    });
    if (!isWr) {
      ARIA2_UNSUPPORTED_KEYS.forEach(function (k) {
        toggleRowDisabled(k, isAria2, 'libtorrent only', 'Not supported by aria2c — switch Torrent engine to libtorrent to enable');
      });
    }
    LIBTORRENT_UNSUPPORTED_KEYS.forEach(function (k) {
      if (isWr) toggleRowDisabled(k, true, 'Local engine only', 'Not used in WebRTC-only mode — switch Engine mode to Normal or Auto');
      else toggleRowDisabled(k, isLt, 'aria2c only', 'Only used by aria2c — switch Torrent engine to aria2c to configure');
    });
  }
  window.kyApplyEngineBackendGuards = applyEngineBackendGuards;
  function applyPlatformCapabilityGuards() {
    applyEngineBackendGuards();
    var desktop = !!(window.pywebview && window.pywebview.api);
    var android = !!window.KyokoNative;
    var inColab = !!(K && K.inColab);
    setRowHidden('notify_badge', !android && !desktop);
    setRowHidden('keep_running_in_background', inColab || !desktop);
    if (!window.RTCPeerConnection && !window.webkitRTCPeerConnection) {
      setRowHidden('webtorrent_enabled', true);
    }
    if (!inColab && navigator.getBattery) {
      try {
        navigator.getBattery().then(function (b) {
          if (!b) return;
          var hasRealBattery = (!b.charging) || (b.level < 1) || (isFinite(b.dischargingTime) && b.dischargingTime > 0) || (isFinite(b.chargingTime) && b.chargingTime > 0);
          if (hasRealBattery) {
            setRowHidden('min_battery_percent', false);
            setRowHidden('battery_saver_on_battery', false);
            applyEngineBackendGuards();
          }
        }).catch(function () {});
      } catch (e) {}
    }
    var scBox = el('scList'), scRes = el('scReset');
    if (false) {
      if (scBox) scBox.querySelectorAll('button').forEach(function (b) { b.disabled = true; b.title = 'Requires a physical keyboard'; });
      if (scRes) scRes.disabled = true;
    } else {
      if (scBox) scBox.querySelectorAll('button').forEach(function (b) { b.disabled = false; b.removeAttribute('title'); });
      if (scRes) scRes.disabled = false;
    }
  }
  window.kyUpdateNotifBadge = updateNotifBadge;
  window.kyApplyPlatformCapabilityGuards = applyPlatformCapabilityGuards;
  window.__onNotifPermResult = function (granted) {
    updateNotifBadge();
    var sw = document.querySelector('[data-key="notify_browser_desktop"]');
    if (!granted) {
      if (sw) sw.checked = false;
      toast('Notification permission not granted', 'error');
      api('settings', { notify_browser_desktop: false });
    } else if (sw && sw.checked) {
      toast('Notifications allowed', 'success');
    }
  };

  async function refreshStorageAndUsage() {
    try {
      var st = await api('poll', { refresh_storage: true });
      var desc = el('storageUsageDesc'), fill = el('storageUsageFill');
      if (desc && fill && st && st.ok !== false) {
        var used = Number(st.storage_used || 0);
        var free = Number(st.vm_free || 0);
        var lim = Number(st.storage_limit_bytes || 0);
        var denom = lim > 0 ? lim : Math.max(1, used + free);
        var pct = used <= 0 ? 0 : Math.min(100, Math.max(2, Math.round((used / denom) * 100)));
        var limText = lim > 0 ? (' / ' + fmtBytes(lim) + ' limit') : ' (Off)';
        desc.textContent = 'Using ' + fmtBytes(used) + limText + ' \u2022 ' + fmtBytes(free) + ' free';
        fill.style.width = pct + '%';
        fill.classList.toggle('warn', lim > 0 && pct >= 85);
      }
      var dailyRow = document.querySelector('[data-setting-row="daily_data_limit"] .row-desc');
      if (dailyRow && st && st.ok !== false) {
        var du = Number(st.daily_data_used || 0);
        var dl = Number(st.daily_data_limit_bytes || 0);
        dailyRow.textContent = 'Daily cap (0 = Off) \u2022 Today: ' + fmtBytes(du) + (dl > 0 ? (' / ' + fmtBytes(dl)) : '');
      }
      var batRow = document.querySelector('[data-setting-row="min_battery_percent"] .row-desc');
      if (batRow && st && st.battery_status) {
        var bs = st.battery_status;
        if (bs.has_battery && bs.percent != null) {
          var stateTxt = bs.charging ? 'Charging' : 'On battery';
          var pausedTxt = st.low_battery_paused ? ' \u2022 Paused' : '';
          batRow.textContent = 'Max 20% (0 = Off) \u2022 Now: ' + bs.percent + '% (' + stateTxt + ')' + pausedTxt;
        }
      }
    } catch (_) {}
  }
  window.kyRefreshStorageAndUsage = refreshStorageAndUsage;
  refreshStorageAndUsage();
  var _storagePollTimer = setInterval(refreshStorageAndUsage, 15000);
  window.addEventListener('beforeunload', function () { clearInterval(_storagePollTimer); });
})();
"""

SETTINGS_UPDATES_JS = r"""
(function () {
  var btnCheck = document.getElementById('btnCheckUpd');
  var btnInstall = document.getElementById('btnInstallUpd');
  var btnInstallLbl = document.getElementById('btnInstallUpdLbl');
  var badge = document.getElementById('updStatusBadge');
  var platBadge = document.getElementById('updPlatBadge');
  var desc = document.getElementById('updDesc');
  var relLink = document.getElementById('updRelLink');
  var notesRow = document.getElementById('updNotesRow');
  var notesTitle = document.getElementById('updNotesTitle');
  var notesBody = document.getElementById('updNotesBody');
  var progRow = document.getElementById('updProgRow');
  var progBar = document.getElementById('updProgBar');
  var progLbl = document.getElementById('updProgLbl');
  var progPct = document.getElementById('updProgPct');
  var progTimer = null;
  if (!btnCheck || !badge) return;

  var K = window.KYOKO || {};
  var latestData = null;
  var busy = false;
  var restartingNow = false;
  var autoTriggered = false;
  var pendingAutoInstall = false;

  function fmtSize(bytes) {
    var b = Math.max(0, Number(bytes || 0));
    if (b === 0) return '0 B';
    if (b < 1024) return Math.round(b) + ' B';
    return b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB' : (b / 1024).toFixed(1) + ' KB';
  }

  function postAction(action, payload) {
    var hdrs = { 'Content-Type': 'application/json' };
    if (K.token) hdrs['X-Kyoko-Token'] = K.token;
    return fetch('/api/action', {
      method: 'POST',
      headers: hdrs,
      body: JSON.stringify(Object.assign({ action: action }, payload || {}))
    }).then(function (r) { return r.json(); });
  }

  function setBadge(text, cls) {
    var nextCls = 'badge' + (cls ? ' ' + cls : '');
    if (badge.textContent === text && badge.className === nextCls) return;
    badge.textContent = text;
    badge.className = nextCls;
    if (typeof syncModalUi === 'function') syncModalUi();
  }

  function ensureAnimStyle() {
    if (document.getElementById('kyUpdAnimStyle')) return;
    var st = document.createElement('style');
    st.id = 'kyUpdAnimStyle';
    st.textContent = '@keyframes kyUpdSpin{to{transform:rotate(360deg)}}#updStatusBadge{transition:background-color .2s ease,color .2s ease,opacity .2s ease}#btnCheckUpd .ico,#btnInstallUpd .ico{transform-origin:center;transition:transform .2s ease}';
    document.head.appendChild(st);
  }
  ensureAnimStyle();

  function setSpin(on) {
    var ico = btnCheck.querySelector('.ico');
    if (ico) ico.style.animation = on ? 'kyUpdSpin 0.85s linear infinite' : '';
    btnCheck.disabled = !!on;
    if (typeof syncModalUi === 'function') syncModalUi();
  }

  function renderStatus(res, manual) {
    if (!res || !res.ok) {
      setBadge('Check failed', 'warn');
      desc.textContent = (res && res.error) ? res.error : 'Unable to reach GitHub Releases.';
      btnInstall.classList.add('hidden');
      notesRow.classList.add('hidden');
      if (manual && window.toast) window.toast(desc.textContent, 'error');
      return;
    }
    latestData = res;
    if (res.releases_url && relLink) relLink.href = res.releases_url;
    var pMap = { windows: 'Windows', linux: 'Linux', colab: 'Colab', web: 'Web' };
    if (platBadge && res.platform) platBadge.textContent = pMap[res.platform] || 'Web';
    var pv = document.getElementById('updPlatVal'); if (pv && res.platform) pv.textContent = pMap[res.platform] || 'Web';
    var cv = document.getElementById('updChanVal'); if (cv) cv.textContent = res.update_channel === 'commit' ? ('main (' + (res.current_commit || res.latest_commit || 'git') + ')') : 'GitHub Releases';

    var isCm = res.update_channel === 'commit';
    if (res.has_update) {
      var sz = fmtSize(res.asset_size);
      setBadge(isCm ? ('Commit ' + res.latest + ' available') : ('v' + res.latest + ' available'), 'ok');
      desc.textContent = isCm
        ? ('Latest commit ' + res.latest + ' ready on main' + (res.current_commit ? ' (current: ' + res.current_commit + ')' : '') + '.')
        : ('New release ready' + (res.asset_name ? ' · ' + res.asset_name + (sz ? ' (' + sz + ')' : '') : '') + '.');
      if (res.platform === 'colab') {
        btnInstall.classList.add('hidden');
        if (res.colab_cmd) desc.textContent = 'Update available (' + res.latest + ') — run ' + res.colab_cmd + ' or restart your Colab runtime.';
      } else {
        if (res.platform === 'android') btnInstallLbl.textContent = 'Download APK';
        else if (res.can_self_update && !res.frozen) btnInstallLbl.textContent = 'Update & restart';
        else if (res.frozen && (res.platform === 'windows' || res.platform === 'linux')) btnInstallLbl.textContent = 'Download & install';
        else btnInstallLbl.textContent = 'Open release';
        btnInstall.classList.remove('hidden');
      }
      if (res.notes) {
        notesTitle.textContent = isCm ? ('Latest commit (' + res.latest + ')') : ('What\'s new in v' + res.latest);
        notesBody.textContent = res.notes;
        notesRow.classList.remove('hidden');
      } else {
        notesRow.classList.add('hidden');
      }
      if (manual && window.toast) window.toast(isCm ? ('Commit ' + res.latest + ' available') : ('Update v' + res.latest + ' available'), 'success');
      var s = (window.KYOKO && window.KYOKO.settings) || {};
      if (!manual && !autoTriggered && s.auto_update_install && res.frozen && (res.platform === 'windows' || res.platform === 'linux')) {
        autoTriggered = true;
        pendingAutoInstall = true;
      }
    } else {
      setBadge('Up to date', '');
      desc.textContent = isCm ? ('Up to date with latest commit' + (res.latest_commit ? ' (' + res.latest_commit + ')' : '') + '.') : ('You are running the latest release (v' + (res.current || '1.2.0') + ').');
      btnInstall.classList.add('hidden');
      notesRow.classList.add('hidden');
      if (manual && window.toast) window.toast('KYOKO is up to date', 'success');
    }
    if (typeof syncModalUi === 'function') syncModalUi();
  }

  function runCheck(force, manual) {
    if (busy) return;
    busy = true;
    setSpin(true);
    setBadge('Checking…', '');
    postAction('check_update', { force: !!force })
      .then(function (res) { renderStatus(res, manual); })
      .catch(function () { renderStatus({ ok: false, error: 'Network error while checking for updates.' }, manual); })
      .finally(function () { busy = false; setSpin(false); if (pendingAutoInstall) { pendingAutoInstall = false; runInstall(); } });
  }

  function stopProgPoll(hide) {
    if (progTimer) { clearInterval(progTimer); progTimer = null; }
    if (hide && progRow) progRow.classList.add('hidden');
  }

  function startProgPoll() {
    if (!progRow) return;
    stopProgPoll(false);
    var shown = false;
    progTimer = setInterval(function () {
      postAction('update_progress', {}).then(function (p) {
        if (!p || !p.ok) return;
        var ph = p.phase || 'idle';
        if (ph === 'idle') return;
        if (!shown) {
          shown = true;
          progRow.classList.remove('hidden');
        }
        var doneNum = Number(p.done || 0);
        var totNum = Number(p.total || 0);
        var bytesDone = Number(p.bytes_done != null ? p.bytes_done : (p.unit === 'files' ? 0 : doneNum));
        var isFiles = p.unit === 'files' || (totNum > 0 && totNum < 512 && /file/i.test(String(p.msg || '')));
        var indet = (ph === 'downloading' && !isFiles && totNum <= 0);
        progRow.classList.toggle('is-indeterminate', indet);
        progRow.classList.toggle('is-restarting', ph === 'restarting' || ph === 'extracting');
        var pct = Math.max(0, Math.min(100, Number(p.pct || 0)));
        if (ph === 'restarting' || ph === 'done') pct = 100;
        var wStr = indet ? '38%' : (pct + '%');
        if (progBar.style.width !== wStr) progBar.style.width = wStr;
        var pctLbl = indet ? (bytesDone > 0 ? fmtSize(bytesDone) : '…') : (pct + '%');
        var txt = p.msg || 'Updating…';
        if (ph === 'downloading') {
          if (isFiles) {
            txt = p.msg || ('Downloading ' + doneNum + ' / ' + totNum + ' files' + (bytesDone > 0 ? ' (' + fmtSize(bytesDone) + ')' : '') + '…');
          } else if (totNum > 0) {
            txt = fmtSize(doneNum) + ' / ' + fmtSize(totNum);
          } else if (bytesDone > 0) {
            txt = 'Downloading ' + fmtSize(bytesDone) + '…';
          } else {
            txt = p.msg || 'Downloading update…';
          }
        }
        var changed = false;
        if (progLbl.textContent !== txt) { progLbl.textContent = txt; changed = true; }
        if (progPct.textContent !== pctLbl) { progPct.textContent = pctLbl; changed = true; }
        if (changed && typeof syncModalUi === 'function') syncModalUi();
      }).catch(function () {});
    }, 350);
  }

  function setActionButtonsHidden(hidden) {
    if (btnCheck) btnCheck.classList.toggle('hidden', !!hidden);
    if (btnInstall) btnInstall.classList.toggle('hidden', !!hidden);
    if (relLink) relLink.classList.toggle('hidden', !!hidden);
    if (typeof syncModalUi === 'function') syncModalUi();
  }

  function runInstall() {
    if (!latestData || busy || restartingNow) return;
    if (latestData.platform === 'colab') {
      if (window.toast) window.toast('In-app updates are disabled in Google Colab.', 'info');
      return;
    }
    if (latestData.platform === 'android' || !latestData.can_self_update) {
      var target = latestData.asset_url || latestData.html_url || latestData.releases_url;
      if (target) {
        if (window.KyokoNative && window.KyokoNative.openExternal) window.KyokoNative.openExternal(target);
        else window.open(target, '_blank', 'noopener');
      }
      if (window.toast) window.toast(latestData.platform === 'android' ? 'Downloading latest APK…' : 'Opening GitHub release…', 'info');
      return;
    }
    busy = true;
    restartingNow = false;
    setActionButtonsHidden(true);
    btnInstall.disabled = true;
    if (progRow) {
      progRow.classList.remove('hidden');
      progRow.classList.remove('is-restarting');
      progRow.classList.add('is-indeterminate');
    }
    if (progLbl) progLbl.textContent = latestData.is_git ? 'Pulling latest update…' : 'Preparing update…';
    if (progPct) progPct.textContent = '…';
    if (progBar) progBar.style.width = '38%';
    setBadge(latestData.is_git ? 'Updating…' : 'Downloading…', '');
    if (typeof syncModalUi === 'function') syncModalUi();
    startProgPoll();
    postAction('apply_update', { asset_url: latestData.asset_url || '', asset_name: latestData.asset_name || '' })
      .then(function (res) {
        if (res && res.restarting) {
          restartingNow = true;
          stopProgPoll(false);
          setActionButtonsHidden(true);
          if (progRow) {
            progRow.classList.remove('hidden', 'is-indeterminate');
            progRow.classList.add('is-restarting');
          }
          if (progBar) progBar.style.width = '100%';
          if (progPct) progPct.textContent = '100%';
          if (progLbl) progLbl.textContent = 'Restarting KYOKO… please wait';
          setBadge('Restarting…', 'ok');
          desc.textContent = 'Update applied. Restarting KYOKO — this page will reload automatically once ready.';
          if (window.toast) window.toast('Update applied. Restarting KYOKO…', 'success');
          if (typeof syncModalUi === 'function') syncModalUi();
          if (!latestData.frozen) {
            var attempts = 0;
            var sawDown = false;
            var showManualReload = function () {
              restartingNow = false;
              busy = false;
              stopProgPoll(true);
              if (progRow) {
                progRow.classList.add('hidden');
                progRow.classList.remove('is-restarting', 'is-indeterminate');
              }
              setBadge('Restart complete', 'ok');
              desc.textContent = 'Update installed — please refresh this page.';
              if (btnInstall && btnInstallLbl) {
                btnInstallLbl.textContent = 'Reload page';
                btnInstall.classList.remove('hidden');
                btnInstall.disabled = false;
                btnInstall.onclick = function () { window.location.reload(); };
              }
              if (typeof syncModalUi === 'function') syncModalUi();
            };
            setTimeout(function waitUp() {
              attempts += 1;
              fetch('/health', { cache: 'no-store' })
                .then(function (r) {
                  if (r.ok && (sawDown || attempts >= 2)) {
                    if (progLbl) progLbl.textContent = 'Update complete — reloading…';
                    setBadge('Reloading…', 'ok');
                    if (typeof syncModalUi === 'function') syncModalUi();
                    setTimeout(function () { window.location.reload(); }, 400);
                  } else if (attempts < 25) {
                    setTimeout(waitUp, 1000);
                  } else {
                    showManualReload();
                  }
                })
                .catch(function () {
                  sawDown = true;
                  if (attempts < 25) setTimeout(waitUp, 1000);
                  else showManualReload();
                });
            }, 1800);
          } else {
            setTimeout(function () { try { window.close(); } catch (e) {} }, 1200);
          }
        } else if (res && res.manual && res.open_url) {
          stopProgPoll(true);
          window.open(res.open_url, '_blank', 'noopener');
          if (window.toast) window.toast(res.msg || 'Opening release download…', 'info');
        } else if (res && res.ok) {
          stopProgPoll(true);
          setBadge('Up to date', 'ok');
          desc.textContent = res.msg || 'KYOKO is already up to date.';
          if (window.toast) window.toast(desc.textContent, 'success');
        } else {
          stopProgPoll(true);
          var errMsg = (res && res.error) || 'Update failed';
          desc.textContent = errMsg;
          setBadge('Update failed', 'warn');
          if (window.toast) window.toast(errMsg, 'error');
        }
      })
      .catch(function () {
        stopProgPoll(true);
        desc.textContent = 'Failed to apply update.';
        setBadge('Update failed', 'warn');
        if (window.toast) window.toast('Failed to apply update', 'error');
      })
      .finally(function () {
        if (restartingNow) return;
        busy = false;
        if (btnCheck) btnCheck.classList.remove('hidden');
        if (relLink) relLink.classList.remove('hidden');
        btnInstall.disabled = false;
        if (latestData && latestData.has_update) {
          btnInstall.classList.remove('hidden');
          btnInstallLbl.textContent = (latestData.can_self_update && !latestData.frozen) ? 'Update & restart' : 'Download & install';
        }
        if (typeof syncModalUi === 'function') syncModalUi();
      });
  }

  /* Mobile Updates Popup Modal sync */
  var btnOpenModal = document.getElementById('btnOpenUpdModal');
  var btnCloseModal = document.getElementById('btnCloseUpdModal');
  var modalScrim = document.getElementById('updModalScrim');
  var mobileSummary = document.getElementById('updMobileSummary');
  var mPlat = document.getElementById('updModalPlat');
  var mStatus = document.getElementById('updModalStatus');
  var mDesc = document.getElementById('updModalDesc');
  var mProgWrap = document.getElementById('updModalProgWrap');
  var mProgBar = document.getElementById('updModalProgBar');
  var mProgLbl = document.getElementById('updModalProgLbl');
  var mProgPct = document.getElementById('updModalProgPct');
  var mNotes = document.getElementById('updModalNotes');
  var btnMCheck = document.getElementById('btnModalCheckUpd');
  var btnMInstall = document.getElementById('btnModalInstallUpd');
  var btnMInstallLbl = document.getElementById('btnModalInstallLbl');
  var mRelLink = document.getElementById('updModalRelLink');

  function syncModalUi() {
    if (mPlat && platBadge) mPlat.textContent = platBadge.textContent;
    if (mStatus && badge) { mStatus.textContent = badge.textContent; mStatus.className = badge.className; }
    if (mDesc && desc) mDesc.textContent = desc.textContent;
    if (mobileSummary && badge) {
      mobileSummary.textContent = badge.textContent.trim();
    }
    if (btnMCheck && btnCheck) { btnMCheck.classList.toggle('hidden', btnCheck.classList.contains('hidden')); btnMCheck.disabled = btnCheck.disabled; }
    if (btnMInstall && btnInstall) {
      btnMInstall.classList.toggle('hidden', btnInstall.classList.contains('hidden'));
      btnMInstall.disabled = btnInstall.disabled;
      if (btnMInstallLbl && btnInstallLbl) btnMInstallLbl.textContent = btnInstallLbl.textContent;
    }
    if (mRelLink && relLink) { mRelLink.href = relLink.href; mRelLink.classList.toggle('hidden', relLink.classList.contains('hidden')); }
    if (mNotes && notesRow && notesBody) {
      mNotes.classList.toggle('hidden', notesRow.classList.contains('hidden'));
      mNotes.textContent = notesBody.textContent || '';
    }
    if (mProgWrap && progRow) {
      mProgWrap.classList.toggle('hidden', progRow.classList.contains('hidden'));
      mProgWrap.classList.toggle('is-indeterminate', progRow.classList.contains('is-indeterminate'));
      mProgWrap.classList.toggle('is-restarting', progRow.classList.contains('is-restarting'));
      if (mProgBar && progBar) mProgBar.style.width = progBar.style.width;
      if (mProgLbl && progLbl) mProgLbl.textContent = progLbl.textContent;
      if (mProgPct && progPct) mProgPct.textContent = progPct.textContent;
    }
  }
  function openUpdModal() {
    if (!modalScrim) return;
    syncModalUi();
    modalScrim.classList.add('is-open');
    document.body.classList.add('modal-open');
  }
  function closeUpdModal() {
    if (!modalScrim) return;
    modalScrim.classList.remove('is-open');
    document.body.classList.remove('modal-open');
  }
  if (btnOpenModal) btnOpenModal.addEventListener('click', openUpdModal);
  if (btnCloseModal) btnCloseModal.addEventListener('click', closeUpdModal);
  if (modalScrim) modalScrim.addEventListener('click', function (e) { if (e.target === modalScrim) closeUpdModal(); });
  if (btnMCheck) btnMCheck.addEventListener('click', function () { runCheck(true, true); });
  if (btnMInstall) btnMInstall.addEventListener('click', runInstall);
  if (window.__escStack) {
    window.__escStack.push(function () {
      if (modalScrim && modalScrim.classList.contains('is-open')) { closeUpdModal(); return true; }
      return false;
    });
  }

  btnCheck.addEventListener('click', function () { runCheck(true, true); });
  btnInstall.addEventListener('click', runInstall);

  var initCheck = function () {
    if ((window.KYOKO && window.KYOKO.inColab) || (platBadge && platBadge.textContent.trim().toLowerCase() === 'colab')) {
      btnCheck.disabled = true;
      btnCheck.title = 'In-app updates are disabled in Google Colab';
      if (btnMCheck) btnMCheck.disabled = true;
      setBadge('Colab', '');
      desc.textContent = 'In-app updates are disabled in Google Colab.';
      return;
    }
    var s = (window.KYOKO && window.KYOKO.settings) || {};
    if (s.auto_update_check !== false) runCheck(false, false);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initCheck);
  else setTimeout(initCheck, 250);
})();
"""

def render_updates_widget(plat_label):
    import html as _hl
    from app.ui.assets import icon as _ic
    from app.core.updater import APP_VERSION, RELEASES_URL
    E = _hl.escape
    return (
        '<div class="upd-panel" data-setting-row="version_status" data-cat="updates" data-label="Version and updates" data-hay="version update github release auto check download install">'
        '<div class="upd-head">'
        '<div class="upd-head-main">'
        f'<div class="upd-title-row"><span class="upd-ver">KYOKO <span class="mono">v<span id="updCurVer">{E(APP_VERSION)}</span></span></span>'
        f'<span class="badge" id="updPlatBadge">{E(plat_label)}</span>'
        '<span class="badge" id="updStatusBadge">Not checked</span></div>'
        '<div class="row-desc" id="updDesc">Check GitHub Releases for newer builds and fixes.</div>'
        '</div>'
        '<div class="upd-actions">'
        f'<button class="btn sm" type="button" id="btnCheckUpd">{_ic("refresh-cw", 14)}<span>Check for updates</span></button>'
        f'<button class="btn sm primary hidden" type="button" id="btnInstallUpd">{_ic("download", 14)}<span id="btnInstallUpdLbl">Download &amp; install</span></button>'
        f'<a class="btn btn-ghost sm" id="updRelLink" href="{E(RELEASES_URL)}" target="_blank" rel="noopener noreferrer">{_ic("external-link", 14)}<span>Releases</span></a>'
        '</div></div>'
        '<div class="upd-meta-grid">'
        f'<div class="upd-meta-cell"><span class="upd-meta-k">Installed version</span><span class="upd-meta-v mono">v{E(APP_VERSION)}</span></div>'
        f'<div class="upd-meta-cell"><span class="upd-meta-k">Platform</span><span class="upd-meta-v" id="updPlatVal">{E(plat_label)}</span></div>'
        '<div class="upd-meta-cell"><span class="upd-meta-k">Channel</span><span class="upd-meta-v" id="updChanVal">GitHub Releases</span></div>'
        '</div>'
        '<div class="upd-prog hidden" id="updProgRow" data-setting-row="version_progress" data-cat="updates" data-label="Update progress" data-hay="update progress download">'
        '<div class="upd-prog-top"><span id="updProgLbl">Downloading update…</span><span id="updProgPct" class="mono">0%</span></div>'
        '<div class="progress"><span id="updProgBar" style="width:0%"></span></div></div>'
        '<div class="upd-notes hidden" id="updNotesRow" data-setting-row="version_notes" data-cat="updates" data-label="Release notes" data-hay="release notes changelog">'
        '<div class="upd-notes-head" id="updNotesTitle">Release notes</div>'
        '<pre id="updNotesBody" class="upd-notes-body"></pre>'
        '</div></div>'
    )

SETTINGS_JS = r"""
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
    malware_magic_scan: { on: false, msg: 'Disabling header inspection turns off disguised binary detection.' }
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
    sMatches = sIndex.filter(function (it) {
      return it.catLabel.toLowerCase().indexOf(q) >= 0 || it.fieldLabel.toLowerCase().indexOf(q) >= 0 ||
        it.desc.toLowerCase().indexOf(q) >= 0 || it.hay.indexOf(q) >= 0;
    }).slice(0, isPhone() ? 5 : 8);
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
  function writeCtl(c, v) {
    if (c.dataset.kind === 'switch') c.checked = !!v; else c.value = v == null ? '' : v;
    if (c.tagName === 'SELECT') refreshSelect(c);
    if (c.dataset.key === 'theme') syncThemeCards(c.value || 'system');
    if (c.dataset.key === 'download_dir') c.title = String(v || '');
    if (c.dataset.key) syncSpeedPresets(c.dataset.key, v);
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
      if (!/^(0|[1-9]\d*[KM])$/.test(sp)) return { ok: false, error: 'Enter 0 or a speed like 64K, 512K, 2M, 10M.' };
      return { ok: true, value: sp };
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
    var r = await api('settings', patch);
    if (!r.ok) {
      if (sourceCtl) reportInvalidCtl(sourceCtl, r.error || 'Could not save setting');
      else if (!isMobileUi()) toast(r.error || 'Could not save setting', 'error');
      return false;
    }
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
      if (inp) inp.value = pv;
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
"""
