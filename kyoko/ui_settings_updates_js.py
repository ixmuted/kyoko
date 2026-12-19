# kyoko/ui_settings_updates_js.py — Client-side controller for Settings -> Updates & Version panel.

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
  var autoTriggered = false;
  var pendingAutoInstall = false;

  function fmtSize(bytes) {
    var b = Number(bytes || 0);
    if (!b) return '';
    return b >= 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.round(b / 1024) + ' KB';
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
    badge.textContent = text;
    badge.className = 'badge' + (cls ? ' ' + cls : '');
  }

  function ensureAnimStyle() {
    if (document.getElementById('kyUpdAnimStyle')) return;
    var st = document.createElement('style');
    st.id = 'kyUpdAnimStyle';
    st.textContent = '@keyframes kyUpdSpin{to{transform:rotate(360deg)}}#updStatusBadge{transition:background-color .2s ease,color .2s ease,opacity .2s ease}#btnCheckUpd svg,#btnInstallUpd svg{width:16px;height:16px;flex:none;transform-origin:50% 50%}.upd-modal-card{display:flex;flex-direction:column;gap:14px}.upd-modal-hero{display:flex;align-items:center;gap:12px;padding:12px 14px;border-radius:16px;background:var(--bg-surface-1)}.upd-modal-ico{width:42px;height:42px;border-radius:9999px;background:var(--accent-blue-soft,rgba(45,127,249,.16));color:var(--accent-blue-ink,#6AA8FF);display:grid;place-items:center;flex:none}.upd-modal-notes{max-height:36dvh;overflow-y:auto;padding:12px;border-radius:14px;background:var(--bg-surface-1);font-size:13px;line-height:1.5;white-space:pre-wrap;margin:0}.upd-modal-acts{display:flex;flex-direction:column;gap:8px}.upd-modal-acts .btn{width:100%}';
    document.head.appendChild(st);
  }
  ensureAnimStyle();

  function setSpin(on) {
    var ico = btnCheck.querySelector('svg') || btnCheck.querySelector('.ico');
    if (ico) ico.style.animation = on ? 'kyUpdSpin 0.85s linear infinite' : '';
    btnCheck.disabled = !!on;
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
    if (res.html_url && relLink) relLink.href = res.html_url;
    var pMap = { windows: 'Windows', linux: 'Linux', android: 'Android', colab: 'Colab', web: 'Web' };
    if (platBadge && res.platform) platBadge.textContent = pMap[res.platform] || 'Web';

    if (res.has_update) {
      var sz = fmtSize(res.asset_size);
      setBadge('v' + res.latest + ' available', 'ok');
      desc.textContent = 'New release ready' + (res.asset_name ? ' · ' + res.asset_name + (sz ? ' (' + sz + ')' : '') : '') + '.';
      if (res.platform === 'colab') {
        btnInstall.classList.add('hidden');
      } else {
        if (res.platform === 'android') btnInstallLbl.textContent = 'Download APK';
        else if (res.can_self_update && !res.frozen) btnInstallLbl.textContent = 'Update & restart';
        else if (res.frozen && (res.platform === 'windows' || res.platform === 'linux')) btnInstallLbl.textContent = 'Download & install';
        else btnInstallLbl.textContent = 'Open release';
        btnInstall.classList.remove('hidden');
      }
      if (res.notes) {
        notesTitle.textContent = 'What\'s new in v' + res.latest;
        notesBody.textContent = res.notes;
        notesRow.classList.remove('hidden');
      } else {
        notesRow.classList.add('hidden');
      }
      if (manual) openUpdatePopup(res);
      var s = (window.KYOKO && window.KYOKO.settings) || {};
      if (!manual && !autoTriggered && s.auto_update_install && res.frozen && (res.platform === 'windows' || res.platform === 'linux')) {
        autoTriggered = true;
        pendingAutoInstall = true;
      }
    } else {
      setBadge('Up to date', '');
      desc.textContent = 'You are running the latest release (v' + (res.current || '1.0.0') + ').';
      btnInstall.classList.add('hidden');
      notesRow.classList.add('hidden');
      if (manual) openUpdatePopup(res);
    }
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
    progRow.classList.remove('hidden');
    progBar.style.width = '0%';
    progPct.textContent = '0%';
    progLbl.textContent = latestData && latestData.is_git ? 'Pulling changes…' : 'Starting download…';
    stopProgPoll(false);
    progTimer = setInterval(function () {
      postAction('update_progress', {}).then(function (p) {
        if (!p || !p.ok) return;
        var pct = Math.max(0, Math.min(100, Number(p.pct || 0)));
        if (p.phase === 'restarting' || p.phase === 'done') pct = 100;
        progBar.style.width = pct + '%';
        var txt = p.msg || 'Updating…';
        if (p.total > 0 && p.phase === 'downloading') {
          txt = fmtSize(p.done) + ' / ' + fmtSize(p.total);
        }
        progLbl.textContent = txt;
        progPct.textContent = pct + '%';
      }).catch(function () {});
    }, 300);
  }

  function runInstall() {
    if (!latestData || busy) return;
    if (latestData.platform === 'android' || !latestData.can_self_update) {
      var target = latestData.asset_url || latestData.html_url || latestData.releases_url;
      if (target) window.open(target, '_blank', 'noopener');
      if (window.toast) window.toast(latestData.platform === 'android' ? 'Downloading latest APK…' : 'Opening GitHub release…', 'info');
      return;
    }
    busy = true;
    btnInstall.disabled = true;
    btnInstallLbl.textContent = latestData.is_git ? 'Updating…' : 'Downloading…';
    setBadge(latestData.is_git ? 'Pulling…' : 'Downloading…', '');
    startProgPoll();
    postAction('apply_update', { asset_url: latestData.asset_url || '', asset_name: latestData.asset_name || '' })
      .then(function (res) {
        if (res && res.restarting) {
          stopProgPoll(false);
          if (progBar) progBar.style.width = '100%';
          if (progPct) progPct.textContent = '100%';
          if (progLbl) progLbl.textContent = 'Restarting KYOKO…';
          setBadge('Restarting…', 'ok');
          desc.textContent = res.msg || 'Update applied. Restarting KYOKO…';
          if (window.toast) window.toast(desc.textContent, 'success');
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
          setBadge('Update failed', 'warn');
          if (window.toast) window.toast((res && res.error) || 'Update failed', 'error');
        }
      })
      .catch(function () {
        stopProgPoll(true);
        setBadge('Update failed', 'warn');
        if (window.toast) window.toast('Failed to apply update', 'error');
      })
      .finally(function () {
        busy = false;
        btnInstall.disabled = false;
        if (latestData && latestData.has_update) btnInstallLbl.textContent = latestData.is_git ? 'Update & restart' : 'Download & install';
      });
  }

  function openUpdatePopup(res) {
    if (!window.dialog || !(window.matchMedia && matchMedia('(max-width: 899px)').matches)) return;
    var cur = (res && res.current) || (document.getElementById('updCurVer') ? document.getElementById('updCurVer').textContent : '1.0.0');
    var has = !!(res && res.has_update), latest = (res && res.latest) || cur;
    var notes = (res && res.notes) ? '<pre class="upd-modal-notes">' + String(res.notes).replace(/</g, '&lt;') + '</pre>' : '';
    var relHref = (res && res.html_url) || (relLink ? relLink.href : '#');
    var html = '<div class="upd-modal-card"><div class="upd-modal-hero"><div class="upd-modal-ico">' + (window.I ? I(has ? 'download' : 'check-circle', 20) : '') + '</div>' +
      '<div style="min-width:0"><div style="font-weight:600;font-size:15.5px">' + (has ? ('Update v' + latest + ' ready') : ('Kyoko v' + cur + ' is up to date')) + '</div>' +
      '<div style="font-size:13px;color:var(--ink-secondary);margin-top:2px">' + String(desc.textContent || '').replace(/</g, '&lt;') + '</div></div></div>' + notes +
      '<div class="upd-modal-acts">' + (has ? '<button type="button" class="btn primary" id="mUpdInstall">' + (window.I ? I('download', 16) : '') + '<span>' + String(btnInstallLbl ? btnInstallLbl.textContent : 'Download update') + '</span></button>' : '') +
      '<a class="btn" href="' + relHref + '" target="_blank" rel="noopener">' + (window.I ? I('external-link', 16) : '') + '<span>View releases</span></a></div></div>';
    dialog({ title: 'Updates', html: html, confirm: 'Done', cancel: '' });
    setTimeout(function () { var b = document.getElementById('mUpdInstall'); if (b) b.onclick = function () { runInstall(); }; }, 40);
  }
  btnCheck.addEventListener('click', function () { runCheck(true, true); });
  btnInstall.addEventListener('click', runInstall);

  var initCheck = function () {
    if (platBadge && platBadge.textContent.trim().toLowerCase() === 'colab') return;
    var s = (window.KYOKO && window.KYOKO.settings) || {};
    if (s.auto_update_check !== false) runCheck(false, false);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initCheck);
  else setTimeout(initCheck, 250);
})();
"""
