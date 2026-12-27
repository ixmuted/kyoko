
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
      desc.textContent = isCm ? ('Up to date with latest commit' + (res.latest_commit ? ' (' + res.latest_commit + ')' : '') + '.') : ('You are running the latest release (v' + (res.current || '1.4.0') + ').');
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
