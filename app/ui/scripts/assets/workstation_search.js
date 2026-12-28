
  var SHIST_KEY = 'kyoko_search_hist_v1', SHIST_MAX = 8;
  function searchHistAllowed() {
    return window.kyokoConsentAllows ? window.kyokoConsentAllows('searchHistory') : true;
  }
  function loadSHist() {
    if (!searchHistAllowed()) return [];
    try {
      var raw = JSON.parse(localStorage.getItem(SHIST_KEY) || '[]');
      return Array.isArray(raw) ? raw.filter(function (s) { return typeof s === 'string' && s.trim().length >= 2; }) : [];
    } catch (e) { return []; }
  }
  function saveSHist(list) {
    try {
      if (!searchHistAllowed()) { localStorage.removeItem(SHIST_KEY); return; }
      localStorage.setItem(SHIST_KEY, JSON.stringify((list || []).slice(0, SHIST_MAX)));
    } catch (e) {}
  }
  function commitSHist(query) {
    if (!searchHistAllowed()) return;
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
  function clearAllSHist() {
    try {
      localStorage.removeItem(SHIST_KEY);
      localStorage.removeItem(SCACHE_KEY);
    } catch (e) {}
    sMemPages = Object.create(null);
    renderSHist();
  }

  /* ---------- Stale-while-revalidate search cache (localStorage, 24h TTL, 25 entries, honours cookie choices) ---------- */
  var SCACHE_KEY = 'kyoko_search_cache_v1', SCACHE_TTL = 24 * 3600 * 1000, SCACHE_FRESH = 5 * 60 * 1000, SCACHE_MAX = 25;
  function cacheAllowed() {
    return window.kyokoConsentAllows ? window.kyokoConsentAllows('searchHistory') : true;
  }
  function loadSCache() {
    try { var o = JSON.parse(localStorage.getItem(SCACHE_KEY) || '{}'); return (o && typeof o === 'object' && !Array.isArray(o)) ? Object.assign(Object.create(null), o) : Object.create(null); } catch (e) { return Object.create(null); }
  }
  function saveSCache(o) {
    try {
      if (!cacheAllowed()) { localStorage.removeItem(SCACHE_KEY); return; }
      localStorage.setItem(SCACHE_KEY, JSON.stringify(o));
    } catch (e) {
      try { localStorage.removeItem(SCACHE_KEY); } catch (e2) {}
    }
  }
  function sCacheKey(q, src, sort, minSeeds, pg) { return [q.toLowerCase(), src, sort, minSeeds, pg].join('|'); }
  function getSCache(key) {
    if (!cacheAllowed()) return null;
    var map = loadSCache();
    var e = Object.prototype.hasOwnProperty.call(map, key) ? map[key] : null;
    if (!e || !e.t) return null;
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
  var SVIEW_KEY = 'kyoko_session_viewed_v1:' + String((K && K.sessionId) || 'local');
  function loadSessionViewed() {
    try { var arr = JSON.parse(sessionStorage.getItem(SVIEW_KEY) || '[]'); return Array.isArray(arr) ? arr : []; } catch (e) { return []; }
  }
  function saveSessionViewed(list) {
    try { sessionStorage.setItem(SVIEW_KEY, JSON.stringify((list || []).slice(0, 5))); } catch (e) {}
  }
  function _itemDedupeKey(it) {
    var h = extractInfoHash((it && (it.info_hash || it.magnet)) || '');
    if (h) return h;
    return String((it && (it.magnet || it.name)) || '');
  }
  function recordSessionViewed(items) {
    if (!Array.isArray(items) || !items.length) return;
    var cur = loadSessionViewed(), merged = [], seen = Object.create(null);
    items.concat(cur).forEach(function (it) {
      if (!it || typeof it !== 'object') return;
      var k = _itemDedupeKey(it);
      if (!k || Object.prototype.hasOwnProperty.call(seen, k) || merged.length >= 5) return;
      seen[k] = 1; merged.push(it);
    });
    saveSessionViewed(merged);
  }
  function recentViewed() {
    return loadSessionViewed();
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

  var sPage = 1, sSeq = 0, searchItems = [], added = Object.create(null), bookmarked = Object.create(null), bmHydrated = false, sMemPages = Object.create(null), sPrefetching = Object.create(null);
  function syncBookmarkButtons() {
    var box = el('sResults'); if (!box) return;
    box.querySelectorAll('[data-bm-idx]').forEach(function (btn) {
      var it = searchItems[Number(btn.dataset.bmIdx)]; if (!it) return;
      var on = !!bookmarked[_itemDedupeKey(it)];
      btn.classList.toggle('is-bookmarked', on);
      btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      btn.title = on ? 'Remove bookmark' : 'Bookmark torrent';
      btn.setAttribute('aria-label', on ? 'Remove bookmark' : 'Bookmark torrent');
      var ico = btn.querySelector('.sr-bm-ico'); if (ico) ico.innerHTML = I(on ? 'bookmark-filled' : 'bookmark', 15);
    });
  }
  function hydrateBookmarks() {
    if (bmHydrated) return;
    bmHydrated = true;
    act('get_history', { query: '', category: 'all', status: 'bookmarked', sort: 'newest', page: 1, page_size: 100 }).then(function (r) {
      if (!r || !r.ok || !Array.isArray(r.items)) return;
      r.items.forEach(function (h) { var k = _itemDedupeKey(h); if (k) bookmarked[k] = 1; });
      syncBookmarkButtons();
    }).catch(function () { bmHydrated = false; });
  }
  function sQueryBaseKey(q, src, sort, minSeeds) { return [q.toLowerCase(), src, sort, minSeeds].join('|'); }
  function getMemPage(baseKey, pg) {
    var bucket = Object.prototype.hasOwnProperty.call(sMemPages, baseKey) ? sMemPages[baseKey] : null;
    if (!bucket || !bucket.pages || !bucket.pages[pg]) return null;
    var pgData = bucket.pages[pg];
    return {
      data: Object.assign({}, pgData, {
        total: Math.max(Number(pgData.total || 0), Number(bucket.total || 0)),
        total_pages: Math.max(Number(pgData.total_pages || 1), Number(bucket.total_pages || 1)),
        loaded_pages: Math.max(Number(pgData.loaded_pages || 1), Number(bucket.loaded_pages || 1)),
        more_available: !!bucket.more_available,
        has_more: (pg < Math.max(Number(pgData.total_pages || 1), Number(bucket.total_pages || 1))) || !!bucket.more_available
      }),
      age: Math.max(0, Date.now() - (bucket.ts || Date.now())),
      fresh: true
    };
  }
  function putMemPage(baseKey, pg, data) {
    if (!data || !data.ok) return;
    var bucket = Object.prototype.hasOwnProperty.call(sMemPages, baseKey) ? sMemPages[baseKey] : null;
    if (!bucket) { bucket = { ts: Date.now(), pages: Object.create(null), total: 0, total_pages: 1, loaded_pages: 1, more_available: false }; sMemPages[baseKey] = bucket; }
    bucket.ts = bucket.ts || Date.now();
    bucket.total = Math.max(bucket.total || 0, Number(data.total || 0));
    bucket.total_pages = Math.max(bucket.total_pages || 1, Number(data.total_pages || 1));
    bucket.loaded_pages = Math.max(bucket.loaded_pages || 1, Number(data.loaded_pages || data.total_pages || 1));
    bucket.more_available = !!data.more_available;
    bucket.pages[pg] = {
      ok: true,
      results: (data.results || []).slice(0, 40),
      page: pg,
      total: bucket.total,
      total_pages: bucket.total_pages,
      loaded_pages: bucket.loaded_pages,
      more_available: bucket.more_available,
      has_more: !!data.has_more
    };
  }
  function openSearch() {
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    if (isMob && el('sInput')) el('sInput').value = '';
    if (el('sClearBtn')) el('sClearBtn').hidden = !(el('sInput') && el('sInput').value.length > 0);
    showDrawer('searchDrawer');
    requestAnimationFrame(function () { requestAnimationFrame(function () {
      renderSHist(); buildSourceMenu(); hydrateBookmarks();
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
    var key = _itemDedupeKey(it), done = !!added[key], isBm = !!bookmarked[key];
    var meta = [it.size ? fmtBytes(it.size) : '--', (it.seeders || 0) + ' seeds', (it.leechers || 0) + ' peers', it.source || 'Web'].map(esc).join(' \u00b7 ');
    return '<div class="sr-item"><div class="sr-row"><div class="grow" style="min-width:0"><div class="sr-title" title="' + esc(it.name) + '">' + esc(it.name) + '</div><div class="sr-meta">' + meta + '</div></div><div class="sr-acts">' +
      (it.magnet ? '<button class="icon-btn sm" type="button" data-sr-copy="' + esc(it.magnet) + '" title="Copy magnet" aria-label="Copy magnet">' + I('torrent', 14) + '</button>' : '') +
      '<button class="icon-btn sm sr-bm-btn' + (isBm ? ' is-bookmarked' : '') + '" type="button" data-bm-idx="' + idx + '" aria-pressed="' + (isBm ? 'true' : 'false') + '" title="' + (isBm ? 'Remove bookmark' : 'Bookmark torrent') + '" aria-label="' + (isBm ? 'Remove bookmark' : 'Bookmark torrent') + '"><span class="sr-bm-ico">' + I(isBm ? 'bookmark-filled' : 'bookmark', 15) + '</span></button>' +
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
  function syncStatusBar(text, cachedAge, busy) {
    var bar = el('sStatusBar'), stEl = el('sStatus'), dot = el('sStatusDot'), pill = el('sCachePill'), btn = el('sRefreshCacheBtn');
    if (stEl) stEl.textContent = text || '';
    if (!bar) return;
    var showBar = !!(text || cachedAge != null || busy);
    bar.classList.toggle('hidden', !showBar);
    if (dot) {
      dot.classList.toggle('is-busy', !!busy);
      dot.classList.toggle('is-cached', !busy && cachedAge != null);
    }
    var showCache = !busy && cachedAge != null;
    if (pill) {
      pill.classList.toggle('hidden', !showCache);
      if (showCache) pill.textContent = 'Cached · ' + ageLabel(cachedAge);
    }
    if (btn) {
      btn.classList.toggle('hidden', !showCache);
      btn.classList.remove('is-spinning');
      if (showCache) btn.title = 'Cached ' + ageLabel(cachedAge) + ' — click to fetch live results';
    }
  }
  function syncCacheBtn(cachedAge) { syncStatusBar(el('sStatus') ? el('sStatus').textContent : '', cachedAge, false); }
  async function runSearch(p, opts) {
    var q = el('sInput') ? el('sInput').value.trim() : '', box = el('sResults'), pager = el('sPager');
    var src = el('sSource') ? el('sSource').value : 'all', sort = getActiveSearchSort(), seq = ++sSeq;
    if (!q && src.indexOf('custom:') !== 0) {
      setSearchBusy(false); syncStatusBar('', null, false); searchItems = [];
      var rv = cacheAllowed() ? recentViewed() : [];
      if (rv.length) { searchItems = rv; box.innerHTML = '<div class="sr-sec-label">Recently viewed</div>' + rv.map(resultHtml).join(''); }
      else box.innerHTML = '<div class="empty">' + I('search', 28) + '<h3>Search public indexes</h3><p>Type a query and press Enter.</p></div>';
      pager.classList.add('hidden'); return;
    }
    if (opts && opts.recordHistory && q) commitSHist(q);
    if (src.indexOf('custom:') === 0) { el('sUrl').value = src.slice(7); return runCustom(); }
    var reqPage = Math.max(1, Number(p) || 1); sPage = reqPage;
    var sMode = (el('sSeedersMode') && el('sSeedersMode').value) || 'auto';
    var minSeeds = 0;
    var maxSeeds = 0;
    var isWrSearch = (getEnginePref() === 'webtorrent' || connState === 'offline');
    var seedCacheTag = (isWrSearch ? 'webrtc:' : 'normal:') + sMode;
    var baseKey = sQueryBaseKey(q, src, sort, seedCacheTag);
    var ck = sCacheKey(q, src, sort, seedCacheTag, reqPage);
    if (opts && opts.force) { delete sMemPages[baseKey]; }
    var memHit = (opts && opts.force) ? null : getMemPage(baseKey, reqPage);
    var hit = memHit || ((opts && opts.force) ? null : getSCache(ck));
    function adaptWebRtcSearchResults(items) {
      return (items || []).reduce(function (acc, it) {
        if (!it) return acc;
        var raw = String(it.magnet || '').trim();
        var ih = String(it.info_hash || extractInfoHash(raw) || '').trim().toLowerCase();
        if (!/^magnet:/i.test(raw) && !/^[a-f0-9]{40}$/i.test(ih)) return acc;
        var mag = /^magnet:/i.test(raw) ? raw : buildMagnet(ih, it.name || 'Torrent');
        WR_TRACKERS.forEach(function (tr) {
          var encTr = encodeURIComponent(tr);
          if (mag.indexOf(encTr) === -1 && mag.indexOf(tr) === -1) mag += '&tr=' + encTr;
        });
        acc.push(Object.assign({}, it, { magnet: mag, info_hash: ih || it.info_hash || '', webrtc_ready: true }));
        return acc;
      }, []);
    }
    function noResultsHtml(queryText, titleText) {
      var cleanQ = String(queryText || '').trim();
      var svgIcon = '<svg class="sr-empty-svg" viewBox="0 0 64 64" width="52" height="52" fill="none" aria-hidden="true">'
        + '<circle cx="29" cy="29" r="19" stroke="currentColor" stroke-width="2.2" opacity="0.22"/>'
        + '<ellipse cx="29" cy="29" rx="9" ry="19" stroke="currentColor" stroke-width="1.8" opacity="0.32"/>'
        + '<path d="M11 29h36M14 20h30M14 38h30" stroke="currentColor" stroke-width="1.6" opacity="0.26"/>'
        + '<circle cx="29" cy="29" r="19" stroke="currentColor" stroke-width="2.2"/>'
        + '<path d="M43 43l11 11" stroke="currentColor" stroke-width="3.2" stroke-linecap="round"/>'
        + '</svg>';
      var btnHtml = cleanQ
        ? '<button type="button" class="btn btn-primary sr-web-btn" data-web-look-q="' + esc(cleanQ) + '">'
          + I('globe', 15) + '<span>Look for it</span>'
          + '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 17L17 7M9 7h8v8"/></svg>'
          + '</button>'
        : '';
      var dispQ = cleanQ.length > 48 ? cleanQ.slice(0, 48).trimEnd() + '\u2026' : cleanQ;
      var subHtml = cleanQ
        ? '<p class="sr-empty-sub">No matches across active indexes for <strong title="' + esc(cleanQ) + '">' + esc(dispQ) + '</strong>. Search the web directly instead.</p>'
        : '<p class="sr-empty-sub">Try broadening your keywords or switching sources.</p>';
      return '<div class="empty sr-empty-card"><div class="sr-empty-ico">' + svgIcon + '</div><h3>' + esc(titleText || 'No results found') + '</h3>' + subHtml + btnHtml + '</div>';
    }
    function paint(r, cachedAge) {
      var rawItems = r.results || [];
      searchItems = isWrSearch ? adaptWebRtcSearchResults(rawItems) : rawItems;
      if (searchItems.length) recordSessionViewed(searchItems.slice(0, 5));
      sPage = Math.max(1, Number(r.page || reqPage || 1));
      var totalPages = Math.max(1, Number(r.loaded_pages || r.total_pages || 1)), moreAvail = !!r.more_available;
      var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
      var cnt = r.total || searchItems.length;
      var loadedTxt = (isWrSearch ? 'WebRTC · ' : '') + cnt + (cnt === 1 ? ' result' : ' results') + (moreAvail ? ' · more available' : '');
      syncStatusBar(loadedTxt, cachedAge, false);
      box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : noResultsHtml(q, 'No results found');
      box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap');
      if (totalPages > 1 || moreAvail) {
        pager.classList.remove('hidden');
        el('sInfo').textContent = (isMobP ? (sPage + ' / ' + totalPages) : ('Page ' + sPage + ' of ' + totalPages)) + (moreAvail ? '+' : '');
        el('sPrev').disabled = sPage <= 1;
        el('sNext').disabled = !(sPage < totalPages || moreAvail || r.has_more);
      } else {
        pager.classList.add('hidden');
      }
      var db = el('searchDrawer').querySelector('.drawer-body'); if (db) db.scrollTop = 0;
    }
    function prefetchNextPage(curPg, resData) {
      if (!resData || !resData.ok || navigator.onLine === false) return;
      var tp = Math.max(1, Number(resData.loaded_pages || resData.total_pages || 1));
      var more = !!(resData.more_available || resData.has_more || curPg < tp);
      if (!more) return;
      var nextPg = curPg + 1;
      if (getMemPage(baseKey, nextPg)) return;
      var pKey = baseKey + '#' + nextPg;
      if (sPrefetching[pKey]) return;
      sPrefetching[pKey] = true;
      act('search', { query: q, source: src, sort_by: sort, page: nextPg, page_size: 12, seeders_mode: sMode, min_seeders: minSeeds, max_seeders: maxSeeds, no_cache: false }).then(function (nr) {
        delete sPrefetching[pKey];
        if (!nr || !nr.ok) return;
        var np = Math.max(1, Number(nr.page || nextPg));
        if (np === nextPg) {
          putMemPage(baseKey, np, nr);
          putSCache(sCacheKey(q, src, sort, seedCacheTag, np), nr);
        }
        if (seq === sSeq && sPage === curPg) {
          var b = Object.prototype.hasOwnProperty.call(sMemPages, baseKey) ? sMemPages[baseKey] : null;
          if (b) {
            var ntp = Math.max(1, Number(b.loaded_pages || b.total_pages || 1));
            var nMore = !!(b.more_available && (b.total || 0) > 0);
            var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
            if ((b.total || 0) > 0 && (ntp > 1 || nMore)) {
              pager.classList.remove('hidden');
              if (el('sInfo')) el('sInfo').textContent = (isMobP ? (sPage + ' / ' + ntp) : ('Page ' + sPage + ' of ' + ntp)) + (nMore ? '+' : '');
              if (el('sNext')) el('sNext').disabled = !(sPage < ntp || nMore);
            }
          }
        }
      }).catch(function () { delete sPrefetching[pKey]; });
    }
    if (hit && (!hit.data.page || Number(hit.data.page) === reqPage)) {
      if (!memHit) putMemPage(baseKey, reqPage, hit.data);
      paint(hit.data, hit.age);
      if (hit.fresh) { prefetchNextPage(reqPage, hit.data); return; }
      setSearchBusy(true); /* stale: keep showing it, revalidate in the background */
    } else {
      setSearchBusy(true);
      syncStatusBar(reqPage > 1 ? ('Loading page ' + reqPage + '...') : 'Searching indexes...', null, true);
      box.innerHTML = skelHtml();
      if (reqPage <= 1) pager.classList.add('hidden');
    }
    var r = await act('search', { query: q, source: src, sort_by: sort, page: reqPage, page_size: 12, seeders_mode: sMode, min_seeders: minSeeds, max_seeders: maxSeeds, no_cache: !!(opts && opts.force) });
    if (seq !== sSeq) return;
    setSearchBusy(false);
    if (!r.ok) { if (hit) return; syncStatusBar('', null, false); searchItems = []; box.innerHTML = '<div class="empty">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }
    var actualPage = Math.max(1, Number(r.page || reqPage));
    if (reqPage > 1 && actualPage < reqPage && !r.more_available) toast('All sources loaded', 'info');
    putMemPage(baseKey, actualPage, r);
    putSCache(sCacheKey(q, src, sort, seedCacheTag, actualPage), r);
    paint(r, null);
    prefetchNextPage(actualPage, r);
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
    el('sResults').innerHTML = skelHtml(); el('sPager').classList.add('hidden'); syncStatusBar('Fetching custom URL...', null, true);
    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());
    var r = await act('search_custom_url', { url: url, query: q, save_source: isMob ? true : !!(el('sSave') && el('sSave').checked) });
    if (seq !== sSeq) return;
    setSearchBusy(false); if (r.state) apply(r.state);
    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class="empty">' + esc(r.error || 'Could not read URL') + '</div>'; return; }
    searchItems = r.results || [];
    if (searchItems.length) recordSessionViewed(searchItems.slice(0, 5));
    syncStatusBar(searchItems.length + (searchItems.length === 1 ? ' result' : ' results') + ' from custom URL', null, false);
    el('sResults').innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class="empty"><h3>No torrents found at that URL</h3></div>';
    if (!isMob && el('sSave') && el('sSave').checked) toast('Custom source saved', 'success');
  }


  if (typeof document !== 'undefined') {
    document.addEventListener('click', function (ev) {
      var btn = ev.target && ev.target.closest ? ev.target.closest('[data-web-look-q]') : null;
      if (!btn) return;
      var rawQ = String(btn.getAttribute('data-web-look-q') || '').trim().replace(/\s+/g, ' ');
      if (!rawQ) return;
      var webQ = /\b(torrent|magnet)\b/i.test(rawQ) ? rawQ : (rawQ + ' torrent');
      var url = 'https://www.google.com/search?q=' + encodeURIComponent(webQ);
      try {
        window.open(url, '_blank', 'noopener,noreferrer');
      } catch (e) {
        window.location.href = url;
      }
    });
  }
