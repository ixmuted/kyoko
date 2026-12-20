# kyoko/web_ui_js_phone.py — Workstation phone chrome: adaptive polling (active/idle/hidden), queue filter dropdown,
# top-bar kebab (queue order + bulk actions), search-sheet dropdown/kebab wiring and sheet drag-to-dismiss.

DASH_JS_PHONE = r"""
  /* ---------- Adaptive polling: 1.5s while transfers are active, 8s when idle, paused while the app is hidden ---------- */
  var pollTimer = null;
  function pollDelay() {
    var jobs = (st && st.jobs) || [];
    return jobs.some(function (j) { return ACTIVE.indexOf(j.status) > -1 || j.status === 'webrtc'; }) ? 1500 : 8000;
  }
  async function pollLoop() {
    clearTimeout(pollTimer); pollTimer = null;
    if (document.hidden) return;
    try { await poll(); } catch (e) {}
    pollTimer = setTimeout(pollLoop, pollDelay());
  }
  document.addEventListener('visibilitychange', function () { if (document.hidden) { clearTimeout(pollTimer); pollTimer = null; } else if (!pollTimer) pollLoop(); });
  pollLoop();

  /* ---------- Phone chrome wiring: filter dropdown, queue kebab, search sheet dropdowns + kebab + drag ---------- */
  function setDd(wrapId, labelId, text) { if (el(labelId)) el(labelId).textContent = text; }
  function markActive(root, attr, val) {
    $$('[' + attr + ']', root).forEach(function (b) { var on = b.getAttribute(attr) === String(val); b.classList.toggle('is-active', on); if (b.getAttribute('role') === 'option') b.setAttribute('aria-selected', on ? 'true' : 'false'); });
  }
  var wsFilterMenu = el('wsFilterMenu');
  if (wsFilterMenu) wsFilterMenu.addEventListener('click', function (e) {
    var o = e.target.closest('[data-filter]'); if (!o) return;
    var f = o.dataset.filter, src = document.querySelector('.utab[data-tab="' + f + '"]');
    if (src) src.click();
    markActive(wsFilterMenu, 'data-filter', f);
    if (el('wsFilterLabel')) el('wsFilterLabel').textContent = o.querySelector('span').textContent.replace(' transfers', '');
    var c = o.querySelector('[data-count-for]'); if (c && el('wsFilterCount')) el('wsFilterCount').textContent = c.textContent;
  });
  var wsMenu = el('mbWsMenuWrap');
  if (wsMenu) wsMenu.addEventListener('click', async function (e) {
    var srt = e.target.closest('[data-sort]'), act2 = e.target.closest('[data-qact]');
    if (srt) {
      var sel = el('qSort'); if (sel) { sel.value = srt.dataset.sort; sel.dispatchEvent(new Event('change', { bubbles: true })); }
      markActive(wsMenu, 'data-sort', srt.dataset.sort); return;
    }
    if (!act2 || act2.disabled) return;
    var a = act2.dataset.qact;
    if (a === 'pause_all') { run('pause_all'); toast('Paused all'); }
    else if (a === 'resume_all') { run('resume_all'); toast('Resumed all'); }
    else if (a === 'select_mode') setSelecting(true);
    else if (a === 'clear_done') { if (await dialog({ title: 'Clear completed?', text: 'Files stay on disk.', confirm: 'Clear' })) run('clear_finished'); }
  });

  function setSelectValue(id, v) { var sel = el(id); if (!sel) return; sel.value = v; sel.dispatchEvent(new Event('change', { bubbles: true })); }
  if (el('sSourceMenu')) el('sSourceMenu').addEventListener('click', function (e) {
    var o = e.target.closest('[data-src-val]'); if (!o) return;
    setSelectValue('sSource', o.dataset.srcVal); buildSourceMenu();
  });
  if (el('sSortMenu')) el('sSortMenu').addEventListener('click', function (e) {
    var o = e.target.closest('[data-sort-val]'); if (!o) return;
    setSelectValue('sSort', o.dataset.sortVal); markActive(el('sSortMenu'), 'data-sort-val', o.dataset.sortVal);
    if (el('sSortLabel')) el('sSortLabel').textContent = o.querySelector('span').textContent;
  });
  function syncSeedUi() {
    var v = String((el('sSeeders') && el('sSeeders').value) || '0');
    markActive(el('sSeedSeg'), 'data-seeds', v);
    if (el('sKebabDot')) el('sKebabDot').hidden = v === '0';
  }
  if (el('sSeedSeg')) el('sSeedSeg').addEventListener('click', function (e) {
    var b = e.target.closest('[data-seeds]'); if (!b) return;
    e.stopPropagation(); setSelectValue('sSeeders', b.dataset.seeds); syncSeedUi();
  });
  if (el('sKebabMenu')) el('sKebabMenu').addEventListener('click', function (e) {
    var b = e.target.closest('[data-skebab]'); if (!b) return;
    var k = b.dataset.skebab;
    if (k === 'refresh') {
      var src = el('sSource') ? el('sSource').value : 'all';
      var qv = el('sInput') ? el('sInput').value.trim() : '';
      if (src.indexOf('custom:') === 0) { runCustom(); return; }
      if (!qv) { toast('Enter a search query first', 'info'); return; }
      runSearch(sPage, { recordHistory: false, force: true });
    }
    else if (k === 'custom') { var p = el('sCustom'); if (p) { var hid = p.classList.toggle('hidden'); b.classList.toggle('is-active', !hid); if (!hid) safeFocus(el('sUrl')); else if (el('sUrl')) el('sUrl').blur(); } }
    else if (k === 'clear-cache') { clearSCache(); toast('Cached searches cleared', 'success'); runSearch(0, { recordHistory: false }); }
    else if (k === 'clear-history') { clearAllSHist(); toast('Search history cleared', 'success'); }
  });
  document.addEventListener('click', function (e) {
    var r = e.target.closest('[data-sr-refresh]'); if (r) runSearch(sPage, { recordHistory: false, force: true });
  });
  syncSeedUi();
  if (window.KYOKO_UI && KYOKO_UI.attachSheetDrag) {
    KYOKO_UI.attachSheetDrag(el('searchDrawer'), el('searchDragZone'), function () { closeDrawers(); });
    KYOKO_UI.attachSheetDrag(el('searchDrawer'), el('searchHead'), function () { closeDrawers(); });
  }
  if (location.search.indexOf('search=1') >= 0) setTimeout(openSearch, 250);
  window.openInspector = openInspector;
  var _uq = new URLSearchParams(location.search).get('q');
  if (_uq) { openSearch(); if (el('sInput')) { el('sInput').value = _uq; runSearch(1); } }
  else if (new URLSearchParams(location.search).get('search') === '1') openSearch();
"""
