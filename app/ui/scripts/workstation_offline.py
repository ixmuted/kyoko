def apply_workstation_patches(dash_js):
    """Apply search zero-result, offline indicator, offline skeleton retry, and non-blocking offline queuing patches."""
    js = dash_js

    # 1. Fix "0 results · more available" and hide pager on 0 results
    old_paint = (
        "      var totalPages = Math.max(1, Number(r.loaded_pages || r.total_pages || 1)), moreAvail = !!r.more_available;\n"
        "      var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());\n"
        "      var cnt = r.total || searchItems.length;\n"
        "      var loadedTxt = cnt + (cnt === 1 ? ' result' : ' results') + (moreAvail ? ' · more available' : '');\n"
        "      syncStatusBar(loadedTxt, cachedAge, false);\n"
        "      box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class=\"empty\"><h3>No results found</h3></div>';\n"
        "      box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap');\n"
        "      if (totalPages > 1 || moreAvail) {"
    )
    new_paint = (
        "      var cnt = r.total || searchItems.length;\n"
        "      var totalPages = Math.max(1, Number(r.loaded_pages || r.total_pages || 1));\n"
        "      var moreAvail = !!(r.more_available && searchItems.length > 0 && cnt > 0);\n"
        "      var isMobP = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());\n"
        "      var loadedTxt = cnt + (cnt === 1 ? ' result' : ' results') + (moreAvail ? ' · more available' : '');\n"
        "      syncStatusBar(loadedTxt, cachedAge, false);\n"
        "      box.innerHTML = searchItems.length ? searchItems.map(resultHtml).join('') : '<div class=\"empty\"><h3>No results found</h3></div>';\n"
        "      box.classList.remove('ky-page-swap'); void box.offsetWidth; box.classList.add('ky-page-swap');\n"
        "      if (searchItems.length > 0 && (totalPages > 1 || moreAvail)) {"
    )
    if old_paint in js:
        js = js.replace(old_paint, new_paint, 1)

    # 2. Clear pending offline search when query is cleared
    old_clear = "    if (!q && src.indexOf('custom:') !== 0) {\n      setSearchBusy(false); syncStatusBar('', null, false); searchItems = [];"
    new_clear = "    if (!q && src.indexOf('custom:') !== 0) {\n      window.__kyOfflineSearchPending = null;\n      setSearchBusy(false); syncStatusBar('', null, false); searchItems = [];"
    if old_clear in js:
        js = js.replace(old_clear, new_clear, 1)

    # 3. Keep skeleton animation while offline and auto-retry when internet returns
    old_search_net = (
        "      setSearchBusy(true);\n"
        "      syncStatusBar(reqPage > 1 ? ('Loading page ' + reqPage + '...') : 'Searching indexes...', null, true);\n"
        "      box.innerHTML = skelHtml();\n"
        "      if (reqPage <= 1) pager.classList.add('hidden');\n"
        "    }\n"
        "    var r = await act('search', { query: q, source: src, sort_by: sort, page: reqPage, page_size: 12, min_seeders: minSeeds, no_cache: !!(opts && opts.force) });\n"
        "    if (seq !== sSeq) return;\n"
        "    setSearchBusy(false);\n"
        "    if (!r.ok) { if (hit) return; syncStatusBar('', null, false); searchItems = []; box.innerHTML = '<div class=\"empty\">' + esc(r.error || 'Search unavailable offline') + '</div>'; return; }"
    )
    new_search_net = (
        "      setSearchBusy(true);\n"
        "      syncStatusBar(navigator.onLine === false ? 'Waiting for internet...' : (reqPage > 1 ? ('Loading page ' + reqPage + '...') : 'Searching indexes...'), null, true);\n"
        "      box.innerHTML = skelHtml();\n"
        "      if (reqPage <= 1) pager.classList.add('hidden');\n"
        "    }\n"
        "    if (navigator.onLine === false) {\n"
        "      window.__kyOfflineSearchPending = { kind: 'search', page: reqPage, opts: opts || {} };\n"
        "      setSearchBusy(true);\n"
        "      syncStatusBar('Waiting for internet...', null, true);\n"
        "      box.innerHTML = skelHtml();\n"
        "      pager.classList.add('hidden');\n"
        "      return;\n"
        "    }\n"
        "    window.__kyOfflineSearchPending = null;\n"
        "    var r = await act('search', { query: q, source: src, sort_by: sort, page: reqPage, page_size: 12, min_seeders: minSeeds, no_cache: !!(opts && opts.force) });\n"
        "    if (seq !== sSeq) return;\n"
        "    if (!r.ok && navigator.onLine === false) {\n"
        "      window.__kyOfflineSearchPending = { kind: 'search', page: reqPage, opts: opts || {} };\n"
        "      setSearchBusy(true);\n"
        "      syncStatusBar('Waiting for internet...', null, true);\n"
        "      box.innerHTML = skelHtml();\n"
        "      pager.classList.add('hidden');\n"
        "      return;\n"
        "    }\n"
        "    setSearchBusy(false);\n"
        "    if (!r.ok) { if (hit) return; syncStatusBar('', null, false); searchItems = []; box.innerHTML = '<div class=\"empty\">' + esc(r.error || 'Search unavailable right now') + '</div>'; return; }"
    )
    if old_search_net in js:
        js = js.replace(old_search_net, new_search_net, 1)

    # 4. Same offline skeleton-until-online behavior for custom URL search
    old_custom = (
        "    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());\n"
        "    var r = await act('search_custom_url', { url: url, query: q, save_source: isMob ? true : !!(el('sSave') && el('sSave').checked) });\n"
        "    if (seq !== sSeq) return;\n"
        "    setSearchBusy(false); if (r.state) apply(r.state);\n"
        "    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class=\"empty\">' + esc(r.error || 'Could not read URL') + '</div>'; return; }"
    )
    new_custom = (
        "    if (navigator.onLine === false) {\n"
        "      window.__kyOfflineSearchPending = { kind: 'custom' };\n"
        "      syncStatusBar('Waiting for internet...', null, true);\n"
        "      el('sResults').innerHTML = skelHtml();\n"
        "      return;\n"
        "    }\n"
        "    window.__kyOfflineSearchPending = null;\n"
        "    var isMob = !!(window.KYOKO_UI && KYOKO_UI.isPhone && KYOKO_UI.isPhone());\n"
        "    var r = await act('search_custom_url', { url: url, query: q, save_source: isMob ? true : !!(el('sSave') && el('sSave').checked) });\n"
        "    if (seq !== sSeq) return;\n"
        "    if (!r.ok && navigator.onLine === false) {\n"
        "      window.__kyOfflineSearchPending = { kind: 'custom' };\n"
        "      syncStatusBar('Waiting for internet...', null, true);\n"
        "      el('sResults').innerHTML = skelHtml();\n"
        "      return;\n"
        "    }\n"
        "    setSearchBusy(false); if (r.state) apply(r.state);\n"
        "    if (!r.ok) { searchItems = []; el('sResults').innerHTML = '<div class=\"empty\">' + esc(r.error || 'Could not read URL') + '</div>'; return; }"
    )
    if old_custom in js:
        js = js.replace(old_custom, new_custom, 1)

    # 5. Allow queuing magnets and .torrent files while offline; inform user it will start automatically when online
    old_add_text = "  async function addText(text, extra) {\n    var pref = getEnginePref(), useWr = (pref === 'webtorrent' || pref === 'both' || !!S.webtorrent_enabled);"
    new_add_text = (
        "  async function addText(text, extra) {\n"
        "    if (navigator.onLine === false) { toast('Offline — queued and will start when internet returns'); }\n"
        "    var pref = getEnginePref(), useWr = (pref === 'webtorrent' || pref === 'both' || !!S.webtorrent_enabled);"
    )
    if old_add_text in js:
        js = js.replace(old_add_text, new_add_text, 1)

    old_import = "  async function importFiles(files) {\n    files = Array.prototype.filter.call(files || [], function (f) { return /\\.torrent$/i.test(f.name); });"
    new_import = (
        "  async function importFiles(files) {\n"
        "    if (navigator.onLine === false) { toast('Offline — queued and will start when internet returns'); }\n"
        "    files = Array.prototype.filter.call(files || [], function (f) { return /\\.torrent$/i.test(f.name); });"
    )
    if old_import in js:
        js = js.replace(old_import, new_import, 1)

    # 6. Live wifi-off icon next to Workstation title + auto-retry pending search & refresh queue on reconnect
    old_poll_boot = "  /* Initial poll + live polling loop (also populates Sidebar Recents on Workstation) */\n  poll();"
    new_poll_boot = (
        "  /* Live offline wifi-off icon next to Workstation title + auto-retry pending search on reconnect */\n"
        "  function syncWsOnlineUi() {\n"
        "    var ico = el('wsOfflineIco');\n"
        "    if (ico) ico.classList.toggle('hidden', navigator.onLine !== false);\n"
        "  }\n"
        "  syncWsOnlineUi();\n"
        "  window.addEventListener('offline', syncWsOnlineUi);\n"
        "  window.addEventListener('online', function () {\n"
        "    syncWsOnlineUi();\n"
        "    poll();\n"
        "    var pending = window.__kyOfflineSearchPending;\n"
        "    if (pending) {\n"
        "      window.__kyOfflineSearchPending = null;\n"
        "      if (pending.kind === 'custom') runCustom();\n"
        "      else runSearch(pending.page, pending.opts);\n"
        "    }\n"
        "  });\n\n"
        "  /* Initial poll + live polling loop (also populates Sidebar Recents on Workstation) */\n"
        "  poll();"
    )
    if old_poll_boot in js:
        js = js.replace(old_poll_boot, new_poll_boot, 1)

    return js
