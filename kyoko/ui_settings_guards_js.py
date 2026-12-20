# kyoko/ui_settings_guards_js.py — Platform capability guards and notification permission helpers for Settings.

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
        if (!old && !titleEl.querySelector('.badge[title]')) {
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
  function applyPlatformCapabilityGuards() {
    var desktop = !!(window.pywebview && window.pywebview.api);
    var androidApp = !!(window.KyokoNative || /KyokoAndroid/i.test(navigator.userAgent || ''));
    var touchMobile = isPhone() || !!(window.matchMedia && window.matchMedia('(hover: none) and (pointer: coarse)').matches);
    var inColab = !!(K && K.inColab);
    toggleRowDisabled('notify_badge', !androidApp, 'Android only', 'Available in the KYOKO Android app');
    toggleRowDisabled('keep_running_in_background', inColab || (!androidApp && !desktop), inColab ? 'Colab unavailable' : 'App only', 'Requires the installed desktop or Android app');
    if (!window.RTCPeerConnection && !window.webkitRTCPeerConnection) {
      toggleRowDisabled('webtorrent_enabled', true, 'Unsupported', 'Browser does not support WebRTC');
    }
    var scBox = el('scList'), scRes = el('scReset');
    if (touchMobile && !desktop) {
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
})();
"""
