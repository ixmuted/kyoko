def apply_recents_cache_patch(core_js):
    """Cache sidebar recents in sessionStorage and only redraw/update cache when items change."""
    js = core_js

    old_recents = r"""  /* ---------- Sidebar recents search & View all threshold ---------- */
  var sbRecentJobs = [], sbRecentHist = [], SB_RECENT_MAX = 10, sbRecentQuery = '', sbRecentsBound = false, sbHistFetched = false;
  function mergedRecents() {
    var seen = {}, out = [];
    sbRecentJobs.concat(sbRecentHist).forEach(function (j) {
      if (!j || !j.name) return;
      var k = String(j.info_hash || j.name).toLowerCase();
      if (!Object.prototype.hasOwnProperty.call(seen, k)) { seen[k] = true; out.push(j); }
    });
    return out;
  }
  function drawSidebarRecents() {
    var ul = $('#sbRecentsList'), va = $('#sbViewAll'); if (!ul) return;
    var all = mergedRecents(), q = sbRecentQuery.trim().toLowerCase();
    var filtered = q ? all.filter(function (j) { return String(j.name || '').toLowerCase().indexOf(q) >= 0; }) : all;
    if (va) va.hidden = filtered.length <= SB_RECENT_MAX;
    if (!filtered.length) { ul.innerHTML = '<li class="sb-recent-empty">' + (q ? 'No matches' : 'Nothing here yet') + '</li>'; return; }
    ul.innerHTML = filtered.slice(0, SB_RECENT_MAX).map(function (j) {
      var attr = j._hist
        ? ('data-sb-hist="' + esc(j.name) + '" data-sb-hid="' + esc(j.id || '') + '"')
        : ('data-sb-job="' + esc(j.id) + '"');
      return '<li><button type="button" class="sb-recent-item" ' + attr + ' title="' + esc(j.name) + '"><span class="sb-recent-bullet" aria-hidden="true"></span><span class="sb-recent-name">' + esc(j.name) + '</span></button></li>';
    }).join('');
  }
  window.renderSidebarRecents = function (jobs) {
    sbRecentJobs = Array.isArray(jobs) ? jobs : [];
    if (!sbRecentsBound) {
      sbRecentsBound = true;
      var inp = $('#sbRecentSearch'), clr = $('#sbRecentSearchClear'), ul = $('#sbRecentsList');
      function syncSbClear() { if (clr && inp) clr.hidden = !inp.value; }
      if (inp) {
        inp.addEventListener('input', function () { sbRecentQuery = inp.value || ''; syncSbClear(); drawSidebarRecents(); });
        inp.addEventListener('keydown', function (e) {
          if (e.key === 'Escape' && inp.value) {
            e.stopPropagation(); inp.value = ''; sbRecentQuery = ''; syncSbClear(); drawSidebarRecents();
          }
        });
      }
      if (clr && inp) {
        clr.addEventListener('click', function () { inp.value = ''; sbRecentQuery = ''; syncSbClear(); drawSidebarRecents(); inp.focus(); });
      }
      window.scrollToRecentRow = function (rowEl) {
        if (!rowEl || !rowEl.getBoundingClientRect) return false;
        var r = rowEl.getBoundingClientRect();
        var isPhone = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
        var topMargin = isPhone ? 60 : 12;
        var topZone = Math.min(280, Math.max(160, window.innerHeight * 0.38));
        var alreadyAtTop = r.top >= topMargin && r.top <= topZone && r.bottom <= window.innerHeight;
        if (!alreadyAtTop) {
          var targetY = Math.max(0, window.scrollY + r.top - topMargin - 12);
          try { window.scrollTo({ top: targetY, behavior: 'smooth' }); }
          catch (err) { window.scrollTo(0, targetY); }
        }
        rowEl.classList.remove('recent-jump-flash');
        void rowEl.offsetWidth;
        rowEl.classList.add('recent-jump-flash');
        return !alreadyAtTop;
      };
      if (ul) {
        ul.addEventListener('click', function (e) {
          var h = e.target.closest('[data-sb-hist]');
          if (h) {
            var hname = h.getAttribute('data-sb-hist') || '';
            var hid = h.getAttribute('data-sb-hid') || '';
            if (typeof window.__kyFocusHistoryRecent === 'function') {
              e.preventDefault();
              window.__kyFocusHistoryRecent(hid, hname);
              return;
            }
            location.href = '/history?q=' + encodeURIComponent(hname) + (hid ? '&hid=' + encodeURIComponent(hid) : '');
            return;
          }
          var jb = e.target.closest('[data-sb-job]');
          if (jb) {
            var jid = jb.getAttribute('data-sb-job') || '';
            if (typeof window.__kyFocusWorkstationRecent === 'function') {
              e.preventDefault();
              window.__kyFocusWorkstationRecent(jid);
              return;
            }
            if (jid) location.href = '/workstation?job=' + encodeURIComponent(jid);
          }
        });
      }
      if (!sbHistFetched) {
        window.refreshSidebarRecents();
      }
    }
    drawSidebarRecents();
  };
  window.refreshSidebarRecents = function () {
    palHistLoaded = false;
    sbHistFetched = true;
    return act('get_history', { query: '', category: 'all', status: 'all', sort: 'newest', page: 1, page_size: 50 }).then(function (r) {
      sbRecentHist = (r && Array.isArray(r.items)) ? r.items.map(function (x) { return Object.assign({ _hist: true }, x); }) : [];
      drawSidebarRecents();
    }).catch(function () {});
  };"""

    new_recents = r"""  /* ---------- Sidebar recents search, sessionStorage cache & View all threshold ---------- */
  var SB_RECENTS_CACHE_KEY = 'kyoko-sb-recents-v1';
  var sbRecentJobs = [], sbRecentHist = [], SB_RECENT_MAX = 10, sbRecentQuery = '', sbRecentsBound = false, sbHistFetched = false;
  var sbLastJobsSig = '', sbLastHistSig = '', sbLastRenderSig = '';
  function trimSbList(arr, isHist) {
    return (Array.isArray(arr) ? arr : []).slice(0, 30).map(function (x) {
      if (!x || !x.name) return null;
      return { id: x.id || '', name: String(x.name), info_hash: x.info_hash || '', _hist: !!isHist };
    }).filter(Boolean);
  }
  function sbListSig(arr) {
    return (Array.isArray(arr) ? arr : []).map(function (x) { return (x.id || '') + '|' + (x.name || '') + '|' + (x._hist ? 'h' : 'j'); }).join('\n');
  }
  function loadSbRecentsCache() {
    try {
      var raw = sessionStorage.getItem(SB_RECENTS_CACHE_KEY);
      if (!raw) return false;
      var parsed = JSON.parse(raw);
      if (!parsed || typeof parsed !== 'object') return false;
      if (Array.isArray(parsed.jobs)) { sbRecentJobs = trimSbList(parsed.jobs, false); sbLastJobsSig = sbListSig(sbRecentJobs); }
      if (Array.isArray(parsed.hist)) { sbRecentHist = trimSbList(parsed.hist, true); sbLastHistSig = sbListSig(sbRecentHist); }
      return true;
    } catch (e) { return false; }
  }
  function saveSbRecentsCache() {
    try {
      sessionStorage.setItem(SB_RECENTS_CACHE_KEY, JSON.stringify({
        jobs: trimSbList(sbRecentJobs, false),
        hist: trimSbList(sbRecentHist, true),
        ts: Date.now()
      }));
    } catch (e) {}
  }
  function mergedRecents() {
    var seen = Object.create(null), out = [];
    sbRecentJobs.concat(sbRecentHist).forEach(function (j) {
      if (!j || !j.name) return;
      var k = String(j.info_hash || j.name).toLowerCase();
      if (!Object.prototype.hasOwnProperty.call(seen, k)) { seen[k] = true; out.push(j); }
    });
    return out;
  }
  function drawSidebarRecents(force) {
    var ul = $('#sbRecentsList'), va = $('#sbViewAll'); if (!ul) return;
    var all = mergedRecents(), q = sbRecentQuery.trim().toLowerCase();
    var filtered = q ? all.filter(function (j) { return String(j.name || '').toLowerCase().indexOf(q) >= 0; }) : all;
    var slice = filtered.slice(0, SB_RECENT_MAX);
    var renderSig = q + '::' + (filtered.length > SB_RECENT_MAX ? '1' : '0') + '::' + sbListSig(slice);
    if (!force && renderSig === sbLastRenderSig && ul.childNodes.length > 0) return;
    sbLastRenderSig = renderSig;
    if (va) va.hidden = filtered.length <= SB_RECENT_MAX;
    if (!filtered.length) { ul.innerHTML = '<li class="sb-recent-empty">' + (q ? 'No matches' : 'Nothing here yet') + '</li>'; return; }
    ul.innerHTML = slice.map(function (j) {
      var attr = j._hist
        ? ('data-sb-hist="' + esc(j.name) + '" data-sb-hid="' + esc(j.id || '') + '"')
        : ('data-sb-job="' + esc(j.id) + '"');
      return '<li><button type="button" class="sb-recent-item" ' + attr + ' title="' + esc(j.name) + '"><span class="sb-recent-bullet" aria-hidden="true"></span><span class="sb-recent-name">' + esc(j.name) + '</span></button></li>';
    }).join('');
  }
  function bindSidebarRecentsUi() {
    if (sbRecentsBound) return;
    sbRecentsBound = true;
    var inp = $('#sbRecentSearch'), clr = $('#sbRecentSearchClear'), ul = $('#sbRecentsList');
    function syncSbClear() { if (clr && inp) clr.hidden = !inp.value; }
    if (inp) {
      inp.addEventListener('input', function () { sbRecentQuery = inp.value || ''; syncSbClear(); drawSidebarRecents(true); });
      inp.addEventListener('keydown', function (e) {
        if (e.key === 'Escape' && inp.value) {
          e.stopPropagation(); inp.value = ''; sbRecentQuery = ''; syncSbClear(); drawSidebarRecents(true);
        }
      });
    }
    if (clr && inp) {
      clr.addEventListener('click', function () { inp.value = ''; sbRecentQuery = ''; syncSbClear(); drawSidebarRecents(true); inp.focus(); });
    }
    window.scrollToRecentRow = function (rowEl) {
      if (!rowEl || !rowEl.getBoundingClientRect) return false;
      var r = rowEl.getBoundingClientRect();
      var isPhone = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
      var topMargin = isPhone ? 60 : 12;
      var topZone = Math.min(280, Math.max(160, window.innerHeight * 0.38));
      var alreadyAtTop = r.top >= topMargin && r.top <= topZone && r.bottom <= window.innerHeight;
      if (!alreadyAtTop) {
        var targetY = Math.max(0, window.scrollY + r.top - topMargin - 12);
        try { window.scrollTo({ top: targetY, behavior: 'smooth' }); }
        catch (err) { window.scrollTo(0, targetY); }
      }
      rowEl.classList.remove('recent-jump-flash');
      void rowEl.offsetWidth;
      rowEl.classList.add('recent-jump-flash');
      return !alreadyAtTop;
    };
    if (ul) {
      ul.addEventListener('click', function (e) {
        var h = e.target.closest('[data-sb-hist]');
        if (h) {
          var hname = h.getAttribute('data-sb-hist') || '';
          var hid = h.getAttribute('data-sb-hid') || '';
          if (typeof window.__kyFocusHistoryRecent === 'function') {
            e.preventDefault();
            window.__kyFocusHistoryRecent(hid, hname);
            return;
          }
          location.href = '/history?q=' + encodeURIComponent(hname) + (hid ? '&hid=' + encodeURIComponent(hid) : '');
          return;
        }
        var jb = e.target.closest('[data-sb-job]');
        if (jb) {
          var jid = jb.getAttribute('data-sb-job') || '';
          if (typeof window.__kyFocusWorkstationRecent === 'function') {
            e.preventDefault();
            window.__kyFocusWorkstationRecent(jid);
            return;
          }
          if (jid) location.href = '/workstation?job=' + encodeURIComponent(jid);
        }
      });
    }
  }
  window.renderSidebarRecents = function (jobs) {
    bindSidebarRecentsUi();
    var nextJobs = trimSbList(jobs, false);
    var nextSig = sbListSig(nextJobs);
    if (nextSig !== sbLastJobsSig) {
      sbRecentJobs = nextJobs;
      sbLastJobsSig = nextSig;
      saveSbRecentsCache();
    }
    if (!sbHistFetched) {
      window.refreshSidebarRecents();
    }
    drawSidebarRecents(false);
  };
  window.refreshSidebarRecents = function () {
    palHistLoaded = false;
    sbHistFetched = true;
    return act('get_history', { query: '', category: 'all', status: 'all', sort: 'newest', page: 1, page_size: 50 }).then(function (r) {
      var nextHist = (r && Array.isArray(r.items)) ? trimSbList(r.items, true) : [];
      var nextSig = sbListSig(nextHist);
      if (nextSig !== sbLastHistSig) {
        sbRecentHist = nextHist;
        sbLastHistSig = nextSig;
        saveSbRecentsCache();
        drawSidebarRecents(false);
      } else if ($('#sbRecentsList') && !$('#sbRecentsList').childNodes.length) {
        drawSidebarRecents(true);
      }
    }).catch(function () {});
  };
  document.addEventListener('DOMContentLoaded', function () {
    if ($('#sbRecentsList')) {
      bindSidebarRecentsUi();
      if (loadSbRecentsCache()) drawSidebarRecents(true);
    }
  });"""

    if old_recents in js:
        js = js.replace(old_recents, new_recents, 1)

    # Remove duplicate click listener that clobbered ?job= deep linking
    dup_click = "    document.addEventListener('click', function (e) { if (e.target.closest('[data-sb-job]')) location.href = '/workstation'; });\n"
    if dup_click in js:
        js = js.replace(dup_click, "", 1)

    return js
