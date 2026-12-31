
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
  var ARIA2_UNSUPPORTED_KEYS = ['enable_upnp', 'enable_natpmp', 'enable_utp', 'announce_to_all_trackers', 'ip_blocklist_enabled'];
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
    'enable_upnp', 'enable_natpmp', 'enable_utp', 'announce_to_all_trackers', 'require_crypto', 'net_interface', 'disk_cache_mb', 'ip_blocklist_enabled'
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
