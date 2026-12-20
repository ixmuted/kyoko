# kyoko/web_ui_js_search.py — Search Torrents sheet runtime: history chips, stale-while-revalidate result cache,
# drawer open/close (back-button aware), source dropdown mirror, paged search and custom-URL fetch.

DASH_JS_SEARCH = r"""
  var SHIST_KEY = 'kyoko_search_hist_v1', SHIST_MAX = 8;
  function loadSHist() {
    try {
      var raw = JSON.parse(localStorage.getItem(SHIST_KEY) || '[]');
      return Array.isArray(raw) ? raw.filter(function (s) { return typeof s === 'string' && s.trim().length >= 2; }) : [];
    } catch (e) { return []; }
  }
  function saveSHist(list) { try { localStorage.setItem(SHIST_KEY, JSON.stringify((list || []).slice(0, SHIST_MAX))); } catch (e) {} }
  function commitSHist(query) {
    var clean = String(query || '').trim();
    if (clean.length < 2) return;
    var low = clean.toLowerCase();
    saveSHist([clean].concat(loadSHist().filter(function (item) { return item.toLowerCase() !== low; })).slice(0, 5));
    renderSHist();
  }
  function removeSHistItem(query) {
    var low = String(query || '').trim().toLowerCase();
    saveSHist(loadSHist().filter(function (item) { return item.toLowerCase() !== low; }));
    renderSHist();
  }
  function clearAllSHist() { saveSHist([]); renderSHist(); }

  /* ---------- Stale-while-revalidate search cache (localStorage, 24h TTL, 25 entries, honours cookie choices) ---------- */
  var SCACHE_KEY = 'kyoko_search_cache_v1', SCACHE_TTL = 24 * 3600 * 1000, SCACHE_FRESH = 5 * 60 * 1000, SCACHE_MAX = 25;
  function cacheAllowed() {
    try { var p = JSON.parse(localStorage.getItem('kyoko_cookie_prefs_v1') || '{}'); return p.search_cache !== false && p.searchCache !== false; } catch (e) { return true; }
  }
  function loadSCache() {
    try { var o = JSON.parse(localStorage.getItem(SCACHE_KEY) || '{}'); return (o && typeof o === 'object') ? o : {}; } catch (e) { return {}; }
  }
  function saveSCache(o) {
    try { localStorage.setItem(SCACHE_KEY, JSON.stringify(o)); } catch (e) {
      try { localStorage.removeItem(SCACHE_KEY); } catch (e2) {}
    }
  }
  function sCacheKey(q, src, sort, minSeeds, pg) { return [q.toLowerCase(), src, sort, minSeeds, pg].join('|'); }
  function getSCache(key) {
    if (!cacheAllowed()) return null;
    var e = loadSCache()[key]; if (!e || !e.t) return null;
    var age = Date.now() - e.t; if (age > SCACHE_TTL) return null;
    return { data: e.d, age: age, fresh: age < SCACHE_FRESH };
  }
  function putSCache(key, data) {
    if (!cacheAllowed() || !data || !data.ok) return;
    var o = loadSCache(), keys = Object.keys(o);
    o[key] = { t: Date.now(), q: key.split('|')[0], d: { ok: true, results: (data.results || []).slice(0, 24), page: data.page, total: data.total, total_pages: data.total_pages, loaded_pages: data.loaded_pages || data.total_pages, more_available: !!data.more_available, has_more: !!data.has_more } };
    keys = Object.keys(o);
    if (keys.length > SCACHE_MAX) {
      keys.sort(function (a, b) { return o[a].t - o[b].t; }).slice(0, keys.length - SCACHE_MAX).forEach(function (k) { delete o[k]; });
    }
    saveSCache(o);
  }
  function clearSCache() { try { localStorage.removeItem(SCACHE_KEY); } catch (e) {} }
  function recentViewed() {
    var o = loadSCache(), out = [], seen = {};
    Object.keys(o).sort(function (a, b) { return o[b].t - o[a].t; }).forEach(function (k) {
      ((o[k].d && o[k].d.results) || []).forEach(function (it) {
        var m = String(it.magnet || '').slice(0, 90); if (!m || seen[m] || out.length >= 5) return; seen[m] = 1; out.push(it);
      });
    });
    return out;
  }
  function ageLabel(ms) { var m = Math.round(ms / 60000); return m < 1 ? 'just now' : (m < 60 ? m + ' min ago' : Math.round(m / 60) + ' h ago'); }
  function renderSHist() {
    var wrap = el('sHistWrap'), box = el('sHistChips');
    if (!wrap || !box) return;
    if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone()) { wrap.hidden = true; box.innerHTML = ''; return; }
    var arr = loadSHist().slice(0, 5);
    wrap.hidden = !arr.length;
    box.innerHTML = arr.map(function (q) {
      return '<div class="shist-chip" role="listitem">' +
        '<button type="button" class="shist-query" data-shist="' + esc(q) + '">' + esc(q) + '</button>' +
        '<button type="button" class="shist-del" data-shist-del="' + esc(q) + '" aria-label="Remove ' + esc(q) + ' from search history">' + I('x', 12) + '</button></div>';
    }).join('');
  }

  /* ---------- Drawers & Search ---------- */
  var searchSnapCtrl = null;
  function ensureSearchSnap() {
    var sd = el('searchDrawer');
    if (!sd || searchSnapCtrl || !(window.KYOKO_UI && KYOKO_UI.attachSnapSheet)) return searchSnapCtrl;
    searchSnapCtrl = KYOKO_UI.attachSnapSheet(sd, [el('searchDragZone'), el('searchHead')], sd.querySelector('.drawer-body'), {
      onClose: function () { closeDrawers(false, true); }
    });
    var inp = el('sInput');
    if (inp) {
      inp.addEventListener('focus', function () {
        if (window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone() && searchSnapCtrl && searchSnapCtrl.getMode() !== 'full') {
          searchSnapCtrl.snapTo('full', true);
        }
      });
    }
    return searchSnapCtrl;
  }
  function showDrawer(which, title, html) {
    var d = el(which), bg = el('drawerBg'); if (!d) return;
    d.classList.add('open'); d.setAttribute('data-open', 'true');
    if (bg) { bg.classList.add('open'); bg.setAttribute('data-open', 'true'); }
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    if (isMob) {
      document.body.classList.add('sheet-open');
      if (which === 'searchDrawer') {
        var ctrl = ensureSearchSnap();
        if (ctrl) ctrl.open('half');
      } else {
        KYOKO_UI.promoteSheet(d, 320);
      }
      KYOKO_UI.pushLayer('drawer', function () { closeDrawers(true); });
    }
    if (title != null) { var sp = d.querySelector('.drawer-title span'); if (sp) sp.textContent = title; }
    if (html != null) { var bd = d.querySelector('.drawer-body'); if (bd) bd.innerHTML = html; }
  }
  function closeDrawers(fromPop, alreadySnapped) {
    var wasOpen = false;
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    var sd = el('searchDrawer');
    if (isMob && !alreadySnapped && sd && sd.getAttribute('data-open') === 'true' && searchSnapCtrl && searchSnapCtrl.getMode() !== 'closed') {
      searchSnapCtrl.snapTo('closed', false);
      return;
    }
    $$('.drawer').forEach(function (d) {
      if (d.getAttribute('data-open') === 'true') { wasOpen = true; if (window.KYOKO_UI && KYOKO_UI.promoteSheet) KYOKO_UI.promoteSheet(d, 220); }
      d.classList.remove('open'); d.setAttribute('data-open', 'false');
      if (!isMob || d.id !== 'searchDrawer') d.style.transform = '';
    });
    var bg = el('drawerBg'); if (bg) { bg.classList.remove('open'); bg.setAttribute('data-open', 'false'); }
    if (isMob) document.body.classList.remove('sheet-open');
    if (wasOpen && fromPop !== true && window.KYOKO_UI && KYOKO_UI.popLayer) KYOKO_UI.popLayer('drawer');
  }
  window.__escStack.push(function () {
    var bg = el('drawerBg');
    if (bg && (bg.classList.contains('open') || bg.getAttribute('data-open') === 'true')) { closeDrawers(); return true; }
    if (selecting) { setSelecting(false); return true; }
    return false;
  });

  var sPage = 1, sSeq = 0, searchItems = [], added = {};
  function openSearch() {
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    if (isMob && el('sInput')) el('sInput').value = '';
    if (el('sClearBtn')) el('sClearBtn').hidden = !(el('sInput') && el('sInput').value.length > 0);
    showDrawer('searchDrawer');
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      renderSHist(); buildSourceMenu();
      if (!(el('sInput') && el('sInput').value.trim())) runSearch(0, { recordHistory: false });
    }); });
    if (!isMob) setTimeout(function () { if (el('sInput') && window.safeFocus) safeFocus(el('sInput')); }, 340);
  }
  function setSearchBusy(on) { if (el('sPrev')) el('sPrev').disabled = !!on || sPage <= 1; if (el('sNext') && on) el('sNext').disabled = true; }
  function skelHtml() {
    var one = '<div class="sr-skel-card"><div class="sr-skel-bar" style="width:74%"></div><div class="sr-skel-bar" style="width:40%;height:10px"></div></div>';
    return '<div class="sr-skel">' + one + one + one + one + '</div>';
  }
  function resultHtml(it, idx) {
    var key = String(it.magnet || '').slice(0, 90), done = !!added[key];
    var meta = [it.size ? fmtBytes(it.size) : '--', (it.seeders || 0) + ' seeds', (it.leechers || 0) + ' peers', it.source || 'Web'].map(esc).join(' \u00b7 ');
    return '<div class="sr-item"><div class="sr-row"><div class="grow" style="min-width:0"><div class="sr-title">' + esc(it.name) + '</div><div class="sr-meta">' + meta + '</div></div><div class="sr-acts">' +
      (it.magnet ? '<button class="icon-btn sm" type="button" data-sr-copy="' + esc(it.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('torrent', 14) + '</button>' : '') +
      '<button class="btn sm ' + (done ? '' : 'btn-primary') + '" type="button" data-add-idx="' + idx + '"' + (done ? ' disabled' : '') + '>' + I(done ? 'check' : 'plus', 14) + '<span>' + (done ? 'Added' : 'Add') + '</span></button></div></div></div>';
  }
  function syncSourceDropdown() {
    var sel = el('sSource'); if (!sel) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || (S && S.custom_search_urls) || [];
    var opts = [['all', 'All sources'], ['apibay', 'APIBay'], ['archive', 'Internet Archive'], ['yts', 'YTS Movies'], ['torrentscsv', 'Torrents-CSV'], ['nyaa', 'Nyaa'], ['solidtorrents', 'SolidTorrents'], ['knaben', 'Knaben'], ['bitsearch', 'BitSearch'], ['eztv', 'EZTV'], ['subsplease', 'SubsPlease'], ['tokyotosho', 'TokyoTosho'], ['distrowatch', 'DistroWatch'], ['linuxtracker', 'LinuxTracker']];
    list.forEach(function (c) { opts.push(['custom:' + c.url, 'Custom: ' + c.name]); });
    setOptions(sel, opts, (S && S.search_source_default) || 'all');
    buildSourceMenu();
  }
  function buildSourceMenu() {
    var sel = el('sSource'), menu = el('sSourceMenu'); if (!sel || !menu) return;
    var cur = sel.value || 'all', label = 'All sources';
    menu.innerHTML = Array.prototype.map.call(sel.options, function (o) {
      var on = o.value === cur; if (on) label = o.textContent;
      return '<button type="button" class="ky-dd-opt' + (on ? ' is-active' : '') + '" role="option" aria-selected="' + on + '" data-src-val="' + esc(o.value) + '"><span>' + esc(o.textContent) + '</span><span class="ky-dd-check">' + I('check', 16) + '</span></button>';
    }).join('');
    if (el('sSourceLabel')) el('sSourceLabel').textContent = label;
  }
  function syncCacheBtn(cachedAge) {
    var b = el('sRefreshCacheBtn'); if (!b) return;
    var show = cachedAge != null;
    b.classList.toggle('hidden', !show);
    b.classList.remove('is-spinning');
    if (show) b.title = 'Cached ' + ageLabel(cachedAge) + ' — click to fetch live results';
  }
  async function runSearch(p, opts) {
    var q = el('sInput') ? el('sInput').value.trim() : '', box = el('sResults'), status = el('sStatus'), pager = el('sPager');
    var src = el('sSource') ? el('sSource').value : 'all', sort = el('sSort') ? el('sSort').value : 'seeders', seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) {
      setSearchBusy(false); syncCacheBtn(null); searchItems = [];
      var rv = cacheAllowed() ? recentViewed() : [];
      if (rv.length) { searchItems = rv; box.innerHTML = '<div class="sr-sec-label">Recently viewed</div>' + rv.map(resultHtml).join(''); }
      else box.innerHTML = '<div class="empty">' + I('search', 28) + '<h3>Search public indexes</h3><p>Type a query and press Enter.</p></div>';
      status.textContent = ''; pager.classList.add('hidden'); return;
    }
    if (opts && opts.recordHistory && q) commitSHist(q);
    if (src.indexOf('custom:') === 0) { el('sUrl').value = src.slice(7); return runCustom(); }
    var reqPage = Math.max(1, Number(p) || 1); sPage = reqPage;
    var minSeeds = Number((el('sSeeders') && el('sSeeders').value) || 0), ck = sCacheKey(q, src, sort, minSeeds, reqPage);
    var hit = (opts && opts.force) ? null : getSCache(ck);
    function paint(r, cachedAge) {
      searchItems = r.results || [];
      sPage = Math.max(1, Number(r.page || reqPage || 1));
      var totalPages = Math.max(1, Number(r.loaded_pages || r.total_pages || 1)), moreAvail = !!r.more_available;
      var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
      var loadedTxt = (r.total || searchItems.length) + (moreAvail ? ' loaded · more available' : ' result(s)');
      syncCacheBtn(!isMobP ? cachedAge : null);
      status.textContent = loadedTxt + (!isMobP && cachedAge != null ? (' · Cached ' + ageLabel(cachedAge)) : '');
      box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No results found</h3></div>';
      box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap');
      if (totalPages > 1 || moreAvail) {
        pager.classList.remove('hidden');
        el('sInfo').textContent = (isMobP ? (sPage + ' / ' + totalPages) : ('Page ' + sPage + ' of ' + totalPages)) + (moreAvail ? '+' : '');
        el('sPrev').disabled = sPage <= 1; el('sNext').disabled = !(sPage < totalPages || moreAvail || r.has_more);
      } else pager.classList.add('hidden');
      var db = el('searchDrawer').querySelector('.drawer-body'); if (db) db.scrollTop = 0;
    }
    if (hit && (!hit.data.page || hit.data.page === reqPage)) {
      paint(hit.data, hit.age);
      if (hit.fresh) { setSearchBusy(false); return; }
      setSearchBusy(true); /* stale: keep showing it, revalidate in the background */
    } else { setSearchBusy(true); syncCacheBtn(null); status.textContent = reqPage > 1 ? ('Loading page ' + reqPage + '...') : ''; box.innerHTML = skelHtml(); if (reqPage <= 1) pager.classList.add('hidden'); }
    var r = await act('search', { query: q, source: src, sort_by: sort, page: reqPage, page_size: 12, min_seeders: minSeeds, no_cache: !!(opts && opts.force) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { if (hit) return; searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    if (reqPage > 1 && Number(r.page || 1) < reqPage && !r.more_available) toast('All sources loaded', 'info');
    putSCache(sCacheKey(q, src, sort, minSeeds, Number(r.page || reqPage)), r);
    paint(r, null);
  }
  function renderSources() {
    syncSourceDropdown();
    var box = el('sSaved'); if (!box) return;
    var list = (st && st.settings && st.settings.custom_search_urls) || [];
    box.innerHTML = list.map(function (c) {
      return '<span class="chip" title="' + esc(c.url) + '" data-use-src="' + esc(c.url) + '">' + I('globe', 13) + esc(c.name) + '<button type="button" class="shist-del" data-rm-src="' + esc(c.id) + '" aria-label="Remove">' + I('x', 12) + '</button></span>';
    }).join('');
  }
  async function runCustom() {
    var url = el('sUrl').value.trim(), q = el('sInput').value.trim();
    if (!url) { toast('Enter a URL or RSS feed first', 'error'); safeFocus(el('sUrl')); return; }
    var seq = ++sSeq; setSearchBusy(true); syncCacheBtn(null);
    el('sResults').innerHTML = skelHtml(); el('sPager').classList.add('hidden'); el('sStatus').textContent = '';
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    var r = await act('search_custom_url', { url: url, query: q, save_source: isMob ? true : !!(el('sSave') && el('sSave').checked) });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    el('sStatus').textContent = searchItems.length + ' result(s) from custom URL';
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No torrents found at that URL</h3></div>';
    if (!isMob && el('sSave') && el('sSave').checked) toast('Custom source saved', 'success');
  }

"""
