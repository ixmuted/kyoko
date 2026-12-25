"""Notification truncation, custom sound layout fix, and generous sound limits (5 MB, first 10s playback)."""

NOTIFY_LIMITS_CSS = (
    '\n[data-setting-row="custom_sound"] { flex-direction: column; align-items: stretch; gap: 12px; }\n'
    '[data-setting-row="custom_sound"] .row-main { width: 100%; min-width: 0; }\n'
    '[data-setting-row="custom_sound"] #soundStatus { display: block; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }\n'
    '[data-setting-row="custom_sound"] .sound-actions { flex-wrap: wrap; justify-content: flex-start; width: 100%; }\n'
    '[data-setting-row="custom_sound"] .sound-actions > .btn { min-width: 0; }\n'
)

NOTIFY_LIMITS_JS = r"""
(function () {
  var K = window.KYOKO || {};
  var MAX_SOUND_BYTES = 5 * 1024 * 1024;
  var MAX_SOUND_MS = 10000;
  var DEFAULT_SOUND_HINT = 'Default chime (MP3, WAV, or OGG · up to 5 MB · plays first 10s)';
  var _activeNotifyAudio = null, _activeNotifyTimer = null;

  function stopActiveNotifyAudio() {
    if (_activeNotifyTimer) { clearTimeout(_activeNotifyTimer); _activeNotifyTimer = null; }
    if (_activeNotifyAudio) {
      try {
        _activeNotifyAudio.pause();
        _activeNotifyAudio.currentTime = 0;
        _activeNotifyAudio.removeAttribute('src');
        _activeNotifyAudio.load();
      } catch (e) {}
      _activeNotifyAudio = null;
    }
  }

  window.truncateNotifText = function (text, maxLen) {
    var clean = String(text || '').replace(/\s+/g, ' ').trim();
    var limit = maxLen || 80;
    if (clean.length <= limit) return clean;
    return clean.slice(0, Math.max(1, limit - 1)).trimEnd() + '…';
  };

  var _AUDIO_DATA_URI_RE = /^data:audio\/(mpeg|mp3|wav|x-wav|ogg|mp4|aac|flac|opus|webm);base64,[A-Za-z0-9+/=\s]+$/i;
  var _notifyAudioCtx = null;

  window.playNotifySound = function (overrideB64) {
    var s = K.settings || {}, b64 = String(overrideB64 !== undefined ? overrideB64 : (s.notify_custom_sound_b64 || '')).trim();
    stopActiveNotifyAudio();
    if (b64 && _AUDIO_DATA_URI_RE.test(b64)) {
      try {
        var audio = new Audio(b64);
        audio.volume = 0.85;
        _activeNotifyAudio = audio;
        var cleanup = function () { if (_activeNotifyAudio === audio) stopActiveNotifyAudio(); };
        audio.addEventListener('ended', cleanup);
        audio.addEventListener('error', cleanup);
        audio.addEventListener('timeupdate', function () { if (audio.currentTime >= 10) cleanup(); });
        _activeNotifyTimer = setTimeout(cleanup, MAX_SOUND_MS);
        var p = audio.play();
        if (p && p.catch) p.catch(cleanup);
        return;
      } catch (e) { stopActiveNotifyAudio(); }
    }
    try {
      var C = window.AudioContext || window.webkitAudioContext; if (!C) return;
      if (!_notifyAudioCtx || _notifyAudioCtx.state === 'closed') _notifyAudioCtx = new C();
      var ctx = _notifyAudioCtx;
      if (ctx.state === 'suspended' && ctx.resume) ctx.resume().catch(function () {});
      var t = ctx.currentTime;
      [587.33, 880].forEach(function (f, i) {
        var o = ctx.createOscillator(), g = ctx.createGain();
        o.type = 'sine'; o.frequency.setValueAtTime(f, t + i * 0.11);
        g.gain.setValueAtTime(0.001, t + i * 0.11);
        g.gain.exponentialRampToValueAtTime(0.08, t + i * 0.11 + 0.02);
        g.gain.exponentialRampToValueAtTime(0.001, t + i * 0.11 + 0.22);
        o.connect(g); g.connect(ctx.destination);
        o.start(t + i * 0.11); o.stop(t + i * 0.11 + 0.24);
      });
    } catch (e2) {}
  };

  window.notifyEvent = function (title, body, kind, opts) {
    var s = K.settings || {}, force = !!(opts && opts.force);
    var k = kind || 'success';
    if (!force) {
      if (k === 'error' && s.notify_on_error === false) return;
      if (k === 'upload' && s.notify_on_upload === false) return;
      if (k !== 'error' && k !== 'upload' && s.notify_on_complete === false) return;
    }
    var safeTitle = window.truncateNotifText(title || 'Kyoko', 64);
    var safeBody = window.truncateNotifText(body || '', 96);
    var toastKind = k === 'error' ? 'error' : 'success';
    if (force || s.notify_toasts !== false) toast(safeTitle, toastKind, { body: safeBody, important: true });
    if (s.notify_sound === true) window.playNotifySound();
    var rt = window.kyokoHasNativeNotify ? window.kyokoHasNativeNotify() : '';
    var wantNative = rt === 'android' ? true : (force ? (s.notify_browser_desktop !== false || rt !== 'web') : !!s.notify_browser_desktop);
    if (!wantNative) return;
    if (rt === 'android') {
      try {
        if (window.KyokoNative.setNotifBadge) window.KyokoNative.setNotifBadge(s.notify_badge === true);
        window.KyokoNative.notify(safeTitle, safeBody, k);
      } catch (e1) {}
    } else if (rt === 'desktop') {
      try { window.pywebview.api.notify(safeTitle, safeBody, k); } catch (e2) {}
    } else if (rt === 'web' && typeof Notification !== 'undefined' && Notification.permission === 'granted') {
      try {
        var n = new Notification(safeTitle, { body: safeBody, tag: 'kyoko-' + k, silent: s.notify_sound === true });
        n.onclick = function () { try { window.focus(); } catch (e3) {} n.close(); };
      } catch (e4) {}
    }
  };

  /* Settings page: custom sound upload limits (5 MB) + single-line truncated status with tooltip */
  var soundFile = document.getElementById('soundFile');
  var soundNameVal = document.getElementById('soundNameVal');
  var soundB64Val = document.getElementById('soundB64Val');
  var soundStatus = document.getElementById('soundStatus');
  var btnClearSound = document.getElementById('btnClearSound');

  function syncSoundStatus() {
    if (!soundNameVal || !soundStatus) return;
    var name = soundNameVal.value || '';
    soundStatus.textContent = name ? ('Using ' + name) : DEFAULT_SOUND_HINT;
    soundStatus.title = name ? ('Using ' + name) : '';
    if (btnClearSound) btnClearSound.classList.toggle('hidden', !name);
  }

  if (soundStatus) syncSoundStatus();

  if (soundFile && soundNameVal && soundB64Val) {
    soundFile.onchange = function (e) {
      var f = e.target.files && e.target.files[0];
      e.target.value = '';
      if (!f) return;
      var okAudio = (f.type && f.type.indexOf('audio/') === 0) || /\.(mp3|wav|ogg|m4a|aac|flac|opus|webm)$/i.test(f.name || '');
      if (!okAudio) { toast('Please choose an audio file (MP3, WAV, OGG, M4A)', 'error'); return; }
      if (f.size > MAX_SOUND_BYTES) { toast('Audio file must be under 5 MB (plays first 10s)', 'error'); return; }
      var safeName = String(f.name || 'custom-sound').slice(0, 180);
      var fr = new FileReader();
      fr.onerror = function () { toast('Could not read audio file', 'error'); };
      fr.onload = async function () {
        var b64 = String(fr.result || '');
        soundNameVal.value = safeName;
        soundB64Val.value = b64;
        syncSoundStatus();
        var r = await api('settings', { notify_custom_sound_name: safeName, notify_custom_sound_b64: b64 });
        if (r && r.ok) {
          K.settings = Object.assign(K.settings || {}, r.settings || { notify_custom_sound_name: safeName, notify_custom_sound_b64: b64 });
        } else {
          toast((r && r.error) || 'Could not save custom sound', 'error');
        }
      };
      fr.readAsDataURL(f);
    };
  }

  if (btnClearSound && soundNameVal && soundB64Val) {
    btnClearSound.onclick = async function () {
      stopActiveNotifyAudio();
      soundNameVal.value = '';
      soundB64Val.value = '';
      syncSoundStatus();
      var r = await api('settings', { notify_custom_sound_name: '', notify_custom_sound_b64: '' });
      if (r && r.ok) {
        K.settings = Object.assign(K.settings || {}, r.settings || { notify_custom_sound_name: '', notify_custom_sound_b64: '' });
      }
    };
  }
})();
"""
