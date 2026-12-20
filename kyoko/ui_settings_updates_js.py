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
    if (res.html_url && relLink) relLink.href = res.html_url;
    var pMap = { windows: 'Windows', linux: 'Linux', android: 'Android', colab: 'Colab', web: 'Web' };
    if (platBadge && res.platform) platBadge.textContent = pMap[res.platform] || 'Web';

    var isCm = res.update_channel === 'commit';
    if (res.has_update) {
      var sz = fmtSize(res.asset_size);
      setBadge(isCm ? ('Commit ' + res.latest + ' available') : ('v' + res.latest + ' available'), 'ok');
      desc.textContent = isCm
        ? ('Latest commit ' + res.latest + ' ready on main' + (res.current_commit ? ' (current: ' + res.current_commit + ')' : '') + '.')
        : ('New release ready' + (res.asset_name ? ' · ' + res.asset_name + (sz ? ' (' + sz + ')' : '') : '') + '.');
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
        if (typeof syncModalUi === 'function') syncModalUi();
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
          if (!latestData.frozen) {
            setTimeout(function waitUp() {
              fetch('/api/state', { cache: 'no-store' }).then(function (r) { if (r.ok) window.location.reload(); else setTimeout(waitUp, 1200); }).catch(function () { setTimeout(waitUp, 1200); });
            }, 1800);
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
    if (btnMCheck) btnMCheck.disabled = btnCheck.disabled;
    if (btnMInstall && btnInstall) {
      btnMInstall.classList.toggle('hidden', btnInstall.classList.contains('hidden'));
      btnMInstall.disabled = btnInstall.disabled;
      if (btnMInstallLbl && btnInstallLbl) btnMInstallLbl.textContent = btnInstallLbl.textContent;
    }
    if (mRelLink && relLink) mRelLink.href = relLink.href;
    if (mNotes && notesRow && notesBody) {
      mNotes.classList.toggle('hidden', notesRow.classList.contains('hidden'));
      mNotes.textContent = notesBody.textContent || '';
    }
    if (mProgWrap && progRow) {
      mProgWrap.classList.toggle('hidden', progRow.classList.contains('hidden'));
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
    if (platBadge && platBadge.textContent.trim().toLowerCase() === 'colab') return;
    var s = (window.KYOKO && window.KYOKO.settings) || {};
    if (s.auto_update_check !== false) runCheck(false, false);
  };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', initCheck);
  else setTimeout(initCheck, 250);
})();
"""
