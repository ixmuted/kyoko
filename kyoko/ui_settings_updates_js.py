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
        var pct = Math.max(0, Math.min(100, Number(p.pct || 0)));
        if (ph === 'restarting' || ph === 'done') pct = 100;
        var wStr = pct + '%';
        if (progBar.style.width !== wStr) progBar.style.width = wStr;
        var txt = p.msg || 'Updating…';
        if (p.total > 0 && ph === 'downloading') {
          txt = fmtSize(p.done) + ' / ' + fmtSize(p.total);
        }
        var changed = false;
        if (progLbl.textContent !== txt) { progLbl.textContent = txt; changed = true; }
        if (progPct.textContent !== wStr) { progPct.textContent = wStr; changed = true; }
        if (changed && typeof syncModalUi === 'function') syncModalUi();
      }).catch(function () {});
    }, 350);
  }

  function runInstall() {
    if (!latestData || busy) return;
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
    btnInstall.disabled = true;
    btnInstallLbl.textContent = latestData.is_git ? 'Updating…' : 'Downloading…';
    setBadge(latestData.is_git ? 'Updating…' : 'Downloading…', '');
    startProgPoll();
    postAction('apply_update', { asset_url: latestData.asset_url || '', asset_name: latestData.asset_name || '' })
      .then(function (res) {
        if (res && res.restarting) {
          stopProgPoll(false);
          if (progRow) progRow.classList.remove('hidden');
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
        busy = false;
        btnInstall.disabled = false;
        if (latestData && latestData.has_update) btnInstallLbl.textContent = latestData.is_git ? 'Update & restart' : 'Download & install';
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
    from kyoko.ui_icons import icon as _ic
    from kyoko.updater import APP_VERSION, RELEASES_URL
    E = _hl.escape
    return (
        f'<button type="button" class="upd-mobile-trigger-card" id="btnOpenUpdModal" aria-haspopup="dialog">'
        f'<div class="row-main"><div class="row-title">Version &amp; Status</div>'
        f'<div class="upd-meta-lines"><div class="upd-meta-line"><span>Version</span><span class="mono">v{E(APP_VERSION)}</span></div>'
        f'<div class="upd-meta-line"><span>Platform</span><span>{E(plat_label)}</span></div><div class="upd-meta-line"><span>Status</span><span id="updMobileSummary">Up to date</span></div></div></div>'
        f'<span class="set-nav-chev" aria-hidden="true">{_ic("chevron-right", 18)}</span></button>'
        '<div class="upd-inline-desktop">'
        '<div class="row" data-setting-row="version_status" data-cat="updates" data-label="Version and updates" data-hay="version update github release auto check download install">'
        '<div class="row-main">'
        f'<div class="row-title" style="display:flex;align-items:center;gap:8px;flex-wrap:wrap">'
        f'<span>KYOKO v<span id="updCurVer">{E(APP_VERSION)}</span></span>'
        f'<span class="badge" id="updPlatBadge">{E(plat_label)}</span>'
        f'<span class="badge" id="updStatusBadge">Not checked</span></div>'
        '<div class="row-desc" id="updDesc">Check GitHub Releases for newer builds.</div></div>'
        '<div class="row-ctl" style="display:flex;gap:8px;flex-wrap:wrap">'
        f'<button class="btn sm" type="button" id="btnCheckUpd">{_ic("refresh-cw", 14)}<span>Check for updates</span></button>'
        f'<button class="btn sm primary hidden" type="button" id="btnInstallUpd">{_ic("download", 14)}<span id="btnInstallUpdLbl">Download &amp; install</span></button>'
        f'<a class="btn btn-ghost sm" id="updRelLink" href="{E(RELEASES_URL)}" target="_blank" rel="noopener">{_ic("external-link", 14)}<span>Releases</span></a>'
        '</div></div>'
        '<div class="row hidden" id="updProgRow" data-setting-row="version_progress" data-cat="updates" data-label="Update progress" data-hay="update progress download">'
        '<div class="row-main" style="width:100%">'
        '<div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--ink-muted);margin-bottom:6px">'
        '<span id="updProgLbl">Downloading update…</span><span id="updProgPct" class="mono">0%</span></div>'
        '<div style="height:4px;border-radius:999px;background:var(--bg-hover);overflow:hidden">'
        '<div id="updProgBar" style="height:100%;width:0%;background:var(--accent);border-radius:999px;transition:width .22s ease"></div></div></div></div>'
        '<div class="row hidden" id="updNotesRow" data-setting-row="version_notes" data-cat="updates" data-label="Release notes" data-hay="release notes changelog">'
        '<div class="row-main" style="width:100%">'
        '<div class="row-title" id="updNotesTitle">Release notes</div>'
        '<pre id="updNotesBody" class="hash" style="margin:8px 0 0;padding:12px;max-height:220px;overflow:auto;white-space:pre-wrap;font-size:12px;line-height:1.5;border-radius:10px"></pre>'
        '</div></div></div>'
        '<div class="upd-modal-scrim" id="updModalScrim" role="dialog" aria-modal="true" aria-label="Updates and Version"><div class="upd-modal-card">'
        f'<div class="upd-modal-head"><div class="upd-modal-title-wrap">{_ic("refresh-cw", 20)}<span>Updates</span></div><button type="button" class="upd-modal-close" id="btnCloseUpdModal" aria-label="Close">{_ic("x", 18)}</button></div>'
        '<p class="upd-modal-desc" id="updModalDesc">Check GitHub Releases for newer builds.</p>'
        '<div class="hidden" id="updModalProgWrap"><div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;color:var(--ink-muted);margin-bottom:6px"><span id="updModalProgLbl">Downloading update…</span><span id="updModalProgPct" class="mono">0%</span></div><div style="height:4px;border-radius:999px;background:var(--bg-surface-2);overflow:hidden"><div id="updModalProgBar" style="height:100%;width:0%;background:var(--m-accent);border-radius:999px;transition:width .22s ease"></div></div></div>'
        '<div class="upd-modal-notes hidden" id="updModalNotes"></div>'
        f'<div class="upd-modal-actions"><button class="btn" type="button" id="btnModalCheckUpd">{_ic("refresh-cw", 18)}<span>Check for updates</span></button><button class="btn primary hidden" type="button" id="btnModalInstallUpd">{_ic("download", 18)}<span id="btnModalInstallLbl">Download &amp; install</span></button><a class="btn btn-ghost" id="updModalRelLink" href="{E(RELEASES_URL)}" target="_blank" rel="noopener">{_ic("external-link", 18)}<span>View Releases</span></a></div></div></div>'
    )
