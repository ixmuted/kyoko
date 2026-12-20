# kyoko/ui_css_mobile_pages.py — Phone layouts (<= 899px) for Workstation, Search Torrents,
# Upload / Create Seed, Library, Settings widgets, and Updates modal popup.
# Strictly scoped under @media (max-width: 899px) so desktop UI is 100% untouched.

UI_CSS_MOBILE_PAGES = r"""
@media (max-width: 899px) {
  /* ---------- Workstation header & toolbar ---------- */
  body[data-page="dashboard"] .page-head { height: 0; min-height: 0; margin: 0; padding: 0; overflow: visible; }
  body[data-page="dashboard"] .page-head-text, body[data-page="dashboard"] #btnSearch { display: none; }
  body[data-page="dashboard"] .page-actions { width: 0; height: 0; }
  body[data-page="dashboard"] #btnQueueMenu { display: none; }
  body[data-page="history"] .page-head, body[data-page="upload"] .page-head { display: none; }
  body[data-page="history"] .hist-desk-only { display: none !important; }
  body[data-page="history"] .utabs { display: none !important; }

  #queueToolbar { grid-template-columns: auto minmax(0, 1fr); align-items: center; }
  #queueToolbar .utabs, #queueToolbar .kdd, #queueToolbar #btnSelectMode { display: none; }
  #queueToolbar .search-field { grid-column: auto; }
  .ws-filter .ky-dd-trigger { height: var(--m-ctl); padding: 0 14px 0 16px; background: var(--bg-surface-2); border: 0; border-radius: 999px; }
  .app-shell .toolbar:not(.is-select) .tb-group.ws-toolbar[data-when="normal"] { display: contents; }
  body[data-page="dashboard"] #colabBar, .colab-only, .drive-only, [data-setting-key="auto_drive"], [data-setting-kind="drive_status"] { display: none !important; }

  /* ---------- Library collapsible Search bar ---------- */
  .hist-mobile-search-wrap { display: none; margin: 0 0 12px; }
  body[data-page="history"].hist-search-open .hist-mobile-search-wrap {
    display: block;
    animation: kySheetIn var(--m-short-4) var(--m-ease-std-dec);
  }
  .hist-mobile-search-wrap .mb-search { width: 100%; height: var(--m-ctl); }

  /* ---------- 3-Mode Bottom Sheet (Search Torrents & Create Seed/Publish ONLY) ---------- */
  #searchScrim, #createTorrentScrim {
    z-index: 510 !important;
    background: var(--bg-scrim) !important;
    transition: opacity var(--m-med-1) var(--m-ease-std);
  }
  #searchDrawer.drawer {
    position: fixed !important;
    left: 0 !important;
    right: 0 !important;
    top: 0 !important;
    bottom: 0 !important;
    width: 100% !important;
    max-width: 100% !important;
    height: 100dvh !important;
    max-height: 100dvh !important;
    margin: 0 !important;
    border: 0 !important;
    border-top: 1px solid var(--m-border) !important;
    border-radius: 28px 28px 0 0 !important;
    background: var(--bg-sheet) !important;
    overflow: hidden !important;
    contain: none !important;
    display: flex !important;
    flex-direction: column !important;
    z-index: 520 !important;
    transform: translate3d(0, 100%, 0);
    visibility: hidden;
    pointer-events: none;
    transition: transform 220ms cubic-bezier(.3, 0, .8, .15), visibility 0s linear 220ms;
  }
  #searchDrawer.drawer.open {
    visibility: visible;
    pointer-events: auto;
    transition: transform 300ms cubic-bezier(.22, 1, .36, 1), visibility 0s;
  }
  /* Create a Torrent sheet: locked at its natural compact height, bottom-anchored, zero black bar */
  #createTorrentSheet.ky-bottom-sheet {
    position: fixed !important;
    left: 0 !important;
    right: 0 !important;
    top: auto !important;
    bottom: 0 !important;
    width: 100% !important;
    max-width: 100% !important;
    height: auto !important;
    max-height: 82dvh !important;
    margin: 0 !important;
    border: 0 !important;
    border-top: 1px solid var(--m-border) !important;
    border-radius: 28px 28px 0 0 !important;
    background: var(--bg-sheet) !important;
    overflow: hidden !important;
    contain: none !important;
    display: flex !important;
    flex-direction: column !important;
    z-index: 520 !important;
    transform: translate3d(0, 104%, 0);
    visibility: hidden;
    pointer-events: none;
    transition: transform 220ms cubic-bezier(.3, 0, .8, .15), visibility 0s linear 220ms;
  }
  #createTorrentSheet.ky-bottom-sheet.is-open {
    visibility: visible;
    pointer-events: auto;
    transform: translate3d(0, 0, 0);
    transition: transform 300ms cubic-bezier(.22, 1, .36, 1), visibility 0s;
  }
  #createTorrentSheet [data-sheet-chevron] { display: none !important; }
  #searchDrawer.drawer[data-snapping="true"], #createTorrentSheet.ky-bottom-sheet[data-snapping="true"] {
    transition: transform 320ms var(--m-ease-std), visibility 0s;
  }
  #searchDrawer.drawer[data-dragging="true"], #createTorrentSheet.ky-bottom-sheet[data-dragging="true"] {
    transition: none !important;
  }
  #searchDrawer .sheet-drag-zone, #createTorrentSheet .sheet-drag-zone {
    flex: none;
    height: 44px;
    min-height: 44px;
    display: flex;
    align-items: center;
    justify-content: center;
    touch-action: none;
    cursor: grab;
  }
  #searchDrawer .sheet-grabber, #createTorrentSheet .sheet-grabber {
    width: 32px;
    height: 4px;
    border-radius: 999px;
    background: #555550;
    transition: transform var(--m-short-3) var(--m-ease-std);
  }
  #searchDrawer[data-dragging="true"] .sheet-grabber,
  #createTorrentSheet[data-dragging="true"] .sheet-grabber {
    transform: scaleX(1.25);
  }
  .sheet-chevron-btn {
    width: 40px; height: 40px; min-width: 40px; min-height: 40px;
    border-radius: 50%; background: var(--bg-surface-2); color: var(--ink-primary);
    display: inline-flex; align-items: center; justify-content: center; border: 0;
  }
  .sheet-chevron-btn svg { transition: transform var(--m-short-4) var(--m-ease-std); }
  [data-snap-mode="full"] .sheet-chevron-btn svg { transform: rotate(180deg); }

  /* ---------- Search Torrents Sheet ---------- */
  #searchDrawer .sr-top { position: relative; z-index: 5; gap: 10px; padding: 0 16px 6px; flex: none; border-bottom: 0 !important; }
  #searchDrawer .sr-head { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; align-items: center; gap: 8px; padding: 0 0 6px; touch-action: none; }
  #searchDrawer .sr-head-acts { display: inline-flex; align-items: center; gap: 6px; }
  #searchDrawer .sr-close, #searchDrawer .sr-kebab .ky-kebab-trigger { width: 40px; height: 40px; min-width: 40px; min-height: 40px; border-radius: 50%; background: var(--bg-surface-2); }
  #searchDrawer .drawer-title { text-align: center; font-family: var(--m-font-display); font-size: 18.5px; font-weight: 500; letter-spacing: -0.02em; }
  #searchDrawer .search-field.block { height: 50px; border-radius: 999px; background: var(--bg-surface-2); border: 0; padding: 0 16px; }
  #searchDrawer .search-field.block input { font-size: 15.5px; }
  #searchDrawer .search-field.block kbd { display: none !important; }
  #searchDrawer .sr-filters,
  #searchDrawer .sheet-filter-row,
  #searchDrawer #sSourceDd,
  #searchDrawer #sSortDd,
  #searchDrawer #sSeedSeg,
  #searchDrawer .sr-seed-header,
  #searchDrawer #sHistWrap,
  #searchDrawer .shist-wrap,
  #searchDrawer [data-skebab="clear-history"],
  #searchDrawer [data-skebab="clear-cache"],
  #searchDrawer .ky-menu-sep,
  #searchDrawer #sCustomFetch,
  #searchDrawer .sr-custom-foot { display: none !important; }

  #searchDrawer .drawer-body {
    flex: 1 1 auto; min-height: 0;
    padding: 8px 16px calc(24px + var(--safe-bottom));
    overflow-y: hidden; overscroll-behavior-y: contain;
  }
  #searchDrawer[data-snap-mode="full"] .drawer-body { overflow-y: auto; }
  #searchDrawer .sr-item { content-visibility: auto; contain-intrinsic-size: auto 92px; height: 92px; min-height: 92px; box-sizing: border-box; display: flex; align-items: center; border-radius: var(--m-card); background: var(--bg-surface); margin-bottom: 6px; border: 0; padding: 12px 14px; }
  #searchDrawer .sr-row { width: 100%; align-items: center; gap: 10px; }
  #searchDrawer .sr-title { display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; line-height: 1.32; max-height: 2.64em; word-break: break-word; }
  #searchDrawer .sr-meta { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; margin-top: 4px; }
  #searchDrawer .sr-custom-card { border-radius: var(--m-card); background: var(--bg-surface); border: 0; padding: 14px; min-width: 0; overflow: hidden; }
  #searchDrawer .sr-custom-row { min-width: 0; }
  #searchDrawer .sr-custom-card .input { box-sizing: border-box; height: 44px; border-radius: 12px; background: var(--bg-surface-2); border: 0; width: 100%; min-width: 0; max-width: 100%; font-size: 13px; padding: 0 12px; overflow-x: auto; white-space: nowrap; text-overflow: clip; }
  #searchDrawer .sr-sec-label { margin: 4px 0 8px; padding: 0; border: 0 !important; text-align: center; font-size: 13px; font-weight: 500; color: var(--ink-muted); }
  #searchDrawer #sPager { display: flex; align-items: center; justify-content: center; gap: 14px; padding: 14px 0 8px; }
  #searchDrawer #sPager[hidden] { display: none; }
  #searchDrawer #sPager .pager-btn {
    width: 44px; height: 44px; min-width: 44px; min-height: 44px;
    border-radius: 50%; background: var(--bg-surface-2); color: var(--ink-primary);
    display: inline-flex; align-items: center; justify-content: center; border: 0;
  }
  #searchDrawer #sPager .pager-btn:disabled { opacity: 0.35; }
  #searchDrawer #sPageInfo {
    padding: 6px 14px; border-radius: 999px; background: var(--bg-surface-2);
    font-size: 13px; font-weight: 500; color: var(--ink-secondary); font-variant-numeric: tabular-nums;
  }

  /* ---------- Create Seed / Publish 3-Mode Sheet ---------- */
  #createTorrentSheet .ky-sheet-head {
    display: grid; grid-template-columns: 40px minmax(0, 1fr) 40px; align-items: center;
    gap: 8px; padding: 0 16px 10px; flex: none; touch-action: none;
  }
  #createTorrentSheet .ky-sheet-title { text-align: center; font-family: var(--m-font-display); font-size: 18.5px; font-weight: 500; letter-spacing: -0.02em; }
  #createTorrentSheet .ky-sheet-body {
    flex: 0 1 auto; min-height: 0; max-height: calc(76dvh - 150px); padding: 8px 16px 12px;
    overflow-y: auto; overscroll-behavior-y: contain;
  }
  #createTorrentSheet .ky-sheet-foot {
    flex: none; padding: 10px 16px calc(22px + var(--safe-bottom));
    border-top: 0; background: var(--bg-sheet);
  }
  #createTorrentSheet .btn {
    height: 46px; min-height: 46px; padding: 0 18px; border-radius: 999px; border: 0;
    background: var(--bg-surface-2); color: var(--ink-primary); font-family: var(--font-ui);
    font-size: 14.5px; font-weight: 500; -webkit-tap-highlight-color: transparent;
  }
  #createTorrentSheet .ky-sheet-foot #create {
    width: 100%; height: 50px; min-height: 50px; border: 0 !important; border-radius: 999px !important;
    background: var(--btn-primary-bg) !important; color: var(--btn-primary-ink) !important;
    box-shadow: none !important; -webkit-tap-highlight-color: transparent !important;
    transition: transform 150ms cubic-bezier(0.22, 1, 0.36, 1), opacity 150ms ease;
  }
  #createTorrentSheet .ky-sheet-foot #create:hover,
  #createTorrentSheet .ky-sheet-foot #create:focus { background: var(--btn-primary-bg) !important; color: var(--btn-primary-ink) !important; }
  #createTorrentSheet .ky-sheet-foot #create:active { transform: scale(0.97); opacity: 0.88; background: var(--btn-primary-bg) !important; }
  .sr-acts .btn { transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1), background-color 200ms ease, color 200ms ease, opacity 180ms ease; }
  .sr-acts .btn.is-adding { opacity: 0.65; transform: scale(0.95); }
  @keyframes kyAddedPop { 0% { transform: scale(0.88); } 60% { transform: scale(1.06); } 100% { transform: scale(1); } }
  .sr-acts .btn.is-added { animation: kyAddedPop 280ms cubic-bezier(0.22, 1, 0.36, 1); background: rgba(89, 193, 115, 0.16) !important; color: var(--status-ok) !important; }
  #createTorrentSheet .ky-sheet-foot .form-hint,
  #createTorrentSheet #storageHint,
  #createTorrentSheet #tnameField,
  #createTorrentSheet .accordion { display: none !important; }
  #createTorrentSheet .up-chosen {
    display: flex; align-items: center; gap: 10px; padding: 10px 10px 10px 14px;
    border-radius: 16px; background: var(--bg-surface); border: 1px solid var(--m-border);
    animation: kySheetIn 180ms var(--m-ease-std) both;
  }
  #createTorrentSheet .up-chosen > svg { flex: none; color: var(--ink-muted); }
  #createTorrentSheet .up-inline-name {
    flex: 1 1 auto; min-width: 0; height: 34px; padding: 0 8px;
    border: 1px solid transparent; border-radius: 10px; background: transparent;
    color: var(--ink-primary); font-family: var(--font-ui); font-size: 14.5px;
    text-overflow: ellipsis; outline: none;
    transition: background-color 150ms var(--m-ease-std), border-color 150ms var(--m-ease-std);
  }
  #createTorrentSheet .up-inline-name:focus { background: var(--bg-surface-2); border-color: var(--m-accent); }
  #createTorrentSheet .up-chosen-size {
    flex: none; white-space: nowrap; font-size: 12.5px; font-variant-numeric: tabular-nums;
  }
  #createTorrentSheet .up-chosen .icon-btn { flex: none; width: 34px; height: 34px; min-width: 34px; min-height: 34px; }
  #createTorrentSheet .accordion-head {
    min-height: 50px; padding: 0 16px; border-radius: 16px; background: var(--bg-surface);
    display: flex; align-items: center; justify-content: space-between; width: 100%; border: 0;
    transition: background-color var(--m-short-3) var(--m-ease-std);
  }
  #createTorrentSheet .accordion-head .chev { transition: transform var(--m-med-1) var(--m-ease-std); }
  #createTorrentSheet .accordion-head[aria-expanded="true"] .chev { transform: rotate(180deg); }
  #createTorrentSheet .adv-anim-wrap {
    display: grid; grid-template-rows: 0fr; opacity: 0;
    transition: grid-template-rows var(--m-med-1) var(--m-ease-std), opacity var(--m-short-4) var(--m-ease-std);
  }
  #createTorrentSheet .adv-anim-wrap.is-open { grid-template-rows: 1fr; opacity: 1; }
  #createTorrentSheet .adv-anim-inner { overflow: hidden; }
  #createTorrentSheet .chips { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
  #createTorrentSheet .chips .chip {
    height: 44px; min-height: 44px; width: 100%; justify-content: center;
    border-radius: 999px; background: var(--bg-surface-2); border: 0;
    font-family: var(--font-ui); font-size: 14px; font-weight: 500;
    transition: transform var(--m-short-2) var(--m-ease-std-acc), background-color var(--m-short-3) var(--m-ease-std);
  }
  #createTorrentSheet .chips .chip:active { transform: scale(0.96); }

  /* ---------- Slim Inline Notice Banner (WebRTC offline pill) ---------- */
  .app-shell .banner {
    display: flex; flex-direction: row; align-items: center; justify-content: space-between;
    gap: 10px; margin: 2px 0 12px; padding: 10px 14px;
    border-radius: 16px; background: var(--bg-surface); border: 1px solid var(--m-border);
    font-size: 13px; line-height: 1.35;
  }
  .app-shell .banner .b-l { min-width: 0; flex: 1 1 auto; }
  .app-shell .banner .btn { width: auto; flex: none; height: 36px; min-height: 36px; padding: 0 14px; font-size: 13px; }

  /* ---------- Add transfer: bottom sheet (supports portaled #addScrim/#addForm on document.body) ---------- */
  #addScrim, .app-shell .sheet-scrim { display: block; position: fixed; inset: 0; z-index: 510; background: var(--bg-scrim); opacity: 0; pointer-events: none; transition: opacity var(--m-med-1) var(--m-ease-std); }
  body.add-sheet-open #addScrim, body.add-sheet-open .app-shell .sheet-scrim { opacity: 1; pointer-events: auto; }
  #addForm, .app-shell .composer { position: fixed; left: 0; right: 0; bottom: var(--kb, 0px); z-index: 520; display: flex; flex-direction: column; align-items: stretch; gap: 12px; padding: 22px max(16px, env(safe-area-inset-right, 0px)) calc(16px + var(--safe-bottom)) max(16px, env(safe-area-inset-left, 0px)); border: 0; border-radius: 28px 28px 0 0; background: var(--bg-surface); box-shadow: 0 -16px 48px rgba(0, 0, 0, 0.5); transform: translate3d(0, 108%, 0); visibility: hidden; pointer-events: none; transition: transform var(--m-med-2) var(--m-ease-emp-acc), visibility 0s linear var(--m-med-2); max-height: 88dvh; overflow-y: auto; }
  #addForm::before, .app-shell .composer::before { content: ""; position: absolute; top: 10px; left: 50%; width: 32px; height: 4px; margin-left: -16px; border-radius: 999px; background: #555550; }
  body.add-sheet-open #addForm, body.add-sheet-open .app-shell .composer { transform: translate3d(0, 0, 0); visibility: visible; pointer-events: auto; transition: transform var(--m-med-4) var(--m-ease-emp-dec), visibility 0s; }
  #addForm .sheet-head, .app-shell .sheet-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  #addForm .sheet-title, .app-shell .sheet-title { margin: 0; font-family: var(--m-font-display); font-size: 19px; font-weight: 500; letter-spacing: -0.02em; }
  #addForm .sheet-close, .app-shell .sheet-close { width: 40px; height: 40px; min-width: 40px; min-height: 40px; border-radius: 50%; background: var(--m-circle); }
  #addForm .composer-ico, .app-shell .composer-ico { display: none; }
  #addForm input[type="text"], .app-shell .composer input[type="text"] { flex: none; width: 100%; height: 48px; padding: 0 16px; border: 0; border-radius: 14px; background: var(--bg-surface-2); color: var(--ink-primary); font-size: 15.5px; }
  #addForm .composer-actions, .app-shell .composer-actions { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--m-gap); width: 100%; }
  #addForm .composer-actions .btn, .app-shell .composer-actions .btn { width: 100%; height: 46px; min-height: 46px; padding: 0 8px; gap: 8px; border: 0; border-radius: 999px; justify-content: center; background: var(--bg-surface-2); color: var(--ink-primary); font-family: var(--font-ui); font-size: 14.5px; font-weight: 500; white-space: nowrap; }
  #addForm .composer-actions .btn.primary { background: var(--btn-primary-bg); color: var(--btn-primary-ink); }
  #addForm .composer-actions .btn:disabled { opacity: 0.38; pointer-events: none; }
  #addForm .sheet-hint, .app-shell .sheet-hint { display: block; margin: 0; text-align: center; font-size: 13px; color: var(--ink-muted); }
  .app-shell .composer-hint { display: none; }

  /* ---------- 2x2 M3E Stat Cards (Speed, Active, Storage) ---------- */
  .app-shell .stats {
    display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px;
    margin: 0 0 12px; border: 0; border-radius: 0; background: transparent; overflow: visible;
  }
  .app-shell .stat {
    padding: 13px 15px; border: 0; border-radius: var(--m-card);
    background: var(--bg-surface); min-width: 0;
  }
  .app-shell .stat:nth-child(n) { border: 0; }
  .app-shell .stat .spark { display: none; }
  .app-shell .stat-label { font-size: 12px; font-weight: 500; color: var(--ink-muted); gap: 5px; }
  .app-shell .stat-label svg { width: 13px; height: 13px; flex: none; }
  .app-shell .stat-val { margin-top: 6px; font-size: 20px; font-weight: 600; letter-spacing: -0.02em; color: var(--ink-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .app-shell .stat-val small { font-size: 13px; font-weight: 400; color: var(--ink-muted); }
  .app-shell .stat-sub { display: block; margin-top: 3px; font-size: 11.5px; color: var(--ink-muted); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

  /* ---------- Toolbars & Select mode floating action bar ---------- */
  .app-shell .toolbar { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: var(--m-gap); align-items: stretch; min-height: 0; margin: 0 0 10px; padding: 0; border: 0; }
  .app-shell .toolbar:not(.is-select) .tb-group[data-when="normal"] { display: contents; }
  .app-shell .toolbar.is-select .tb-group[data-when="normal"], .app-shell .toolbar:not(.is-select) .tb-group[data-when="select"] { display: none; }
  .app-shell .toolbar .search-field { grid-column: 1 / -1; width: 100%; }
  .app-shell .toolbar .kdd { grid-column: 1 / -1; }
  #upToolbar { grid-template-columns: minmax(0, 1fr) auto; }
  #upToolbar .search-field { grid-column: auto; }

  /* Claude-style Contextual Selection Top Bar (ditch bottom floating panel) */
  .app-shell .toolbar.is-select { display: none !important; }
  .mb-sel-bar { display: none; align-items: center; gap: 12px; width: 100%; }
  body.is-selecting .app-shell .mobile-bar > :not(.mb-sel-bar) { display: none !important; }
  body.is-selecting .app-shell .mb-sel-bar { display: flex; }
  .mb-sel-pill { min-width: 176px !important; padding: 6px !important; border-radius: 28px !important; }
  .mb-sel-pill .ky-kebab-item { min-height: 44px; border-radius: 22px; padding: 0 14px; font-size: 15px; }
  .app-shell .mb-sel-bar .mb-circle-btn:disabled { opacity: 0.38; pointer-events: none; }

  /* ---------- Crisp 2-Zone Transfer & Library Cards ---------- */
  .app-shell .list-card { display: flex; flex-direction: column; gap: 6px; border: 0; border-radius: 0; background: transparent; box-shadow: none; overflow: visible; }
  .app-shell .group-head { display: flex; align-items: center; gap: 8px; padding: 10px 6px 4px; border: 0; margin: 0; background: transparent; font-size: 12.5px; font-weight: 500; color: var(--ink-muted); letter-spacing: 0.01em; }
  .app-shell .group-head .n { min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--bg-surface); font-size: 11px; line-height: 19px; text-align: center; }
  .app-shell .job { position: relative; display: grid; grid-template-columns: 38px minmax(0, 1fr) auto; align-items: start; column-gap: 12px; padding: 14px 14px; border: 1px solid transparent; border-radius: var(--m-card); background: var(--bg-surface); transition: transform var(--m-short-2) var(--m-ease-std-acc), background-color var(--m-short-3) var(--m-ease-std); }
  .app-shell .job:last-child { border-bottom: 1px solid transparent; }
  .app-shell .job { -webkit-tap-highlight-color: transparent; }
  .app-shell .job.is-card-tap { transform: scale(0.985); background: var(--bg-surface-2); }
  .app-shell .job.selected, .app-shell .job.selected:hover { border-color: var(--m-accent); background: var(--m-accent-tint); }
  .app-shell .job-ico { width: 38px; height: 38px; border-radius: 12px; background: var(--bg-surface-2); }
  .app-shell .job-line { flex-direction: row; align-items: flex-start; gap: 6px; flex-wrap: wrap; }
  .app-shell .job-name { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; flex: 1 1 100%; max-width: 100%; white-space: normal; overflow: hidden; overflow-wrap: anywhere; font-family: var(--font-ui); font-size: 15px; font-weight: 500; line-height: 1.32; color: var(--ink-primary); }
  .app-shell .job-meta { gap: 3px 10px; margin-top: 6px; font-size: 12px; color: var(--ink-muted); }
  .app-shell .job .progress { position: relative; height: 4px; margin-top: 10px; border-radius: 999px; background: var(--bg-surface-2); overflow: hidden; }
  .app-shell .job .progress > span { display: block; height: 100%; border-radius: 999px; background: var(--m-accent); transition: width 420ms cubic-bezier(.22, 1, .36, 1); }
  .app-shell .job .progress.warn > span { background: #E5A93B; }
  .app-shell .job .progress.bad > span { background: var(--status-danger); }
  .app-shell .job .progress.indet > span { width: 38% !important; background: linear-gradient(90deg, transparent 0%, var(--m-accent) 42%, #8AB4F8 58%, transparent 100%); animation: kyIndetSlide 1.35s cubic-bezier(.4, 0, .2, 1) infinite; transition: none; }
  /* Clean high-contrast status pills (fixes Fetching metadata clashing blue+brown) */
  .app-shell .pill.active { background: rgba(76, 141, 246, 0.16); color: #8AB4F8; border-color: rgba(76, 141, 246, 0.28); }
  .app-shell .pill.warn { background: rgba(229, 169, 59, 0.16); color: #F5C26B; border-color: rgba(229, 169, 59, 0.28); }
  .app-shell .pill.ok { background: rgba(74, 222, 128, 0.14); color: #6EE7A0; border-color: rgba(74, 222, 128, 0.26); }
  .app-shell .pill.err { background: rgba(232, 87, 77, 0.16); color: #F28B82; border-color: rgba(232, 87, 77, 0.28); }
  html[data-theme="light"] .app-shell .pill.active { background: rgba(26, 115, 232, 0.12); color: #1967D2; border-color: rgba(26, 115, 232, 0.22); }
  html[data-theme="light"] .app-shell .pill.warn { background: rgba(180, 83, 9, 0.12); color: #9A4A06; border-color: rgba(180, 83, 9, 0.22); }
  html[data-theme="light"] .app-shell .pill.ok { background: rgba(22, 128, 61, 0.12); color: #15803D; border-color: rgba(22, 128, 61, 0.22); }
  html[data-theme="light"] .app-shell .pill.err { background: rgba(217, 48, 37, 0.12); color: #C5221F; border-color: rgba(217, 48, 37, 0.22); }
  .app-shell .job-time { position: absolute; right: 14px; bottom: 12px; font-size: 11.5px; color: var(--ink-muted); }
  .app-shell .job-actions { opacity: 1; visibility: visible; gap: 6px; align-self: start; align-items: center; }
  .app-shell .job-actions .icon-btn { width: 36px; height: 36px; min-width: 36px; min-height: 36px; border-radius: 50%; background: transparent; color: var(--ink-muted); }
  .app-shell .job-actions [data-job="pause"] { width: 38px; height: 38px; min-width: 38px; min-height: 38px; border-radius: 12px; background: var(--m-accent-tint); color: var(--m-accent); border: 1px solid rgba(76, 141, 246, 0.24); }
  .app-shell .job-actions [data-job="resume"] { width: 38px; height: 38px; min-width: 38px; min-height: 38px; border-radius: 12px; background: var(--m-accent); color: #fff; }
  .app-shell .job-actions [data-job="save"] { width: 38px; height: 38px; min-width: 38px; min-height: 38px; border-radius: 12px; background: var(--bg-surface-2); color: var(--ink-primary); }
  .app-shell .job-actions [data-inspect] { display: none; }
  .job-sel-size { display: none; }
  .app-shell .selecting { gap: 2px; }
  .app-shell .selecting .group-head { display: none; }
  .app-shell .selecting .job { grid-template-columns: 22px minmax(0, 1fr) auto; align-items: center; column-gap: 14px; padding: 13px 10px; border: 0; border-radius: 12px; background: transparent; box-shadow: none; }
  .app-shell .selecting .job.selected, .app-shell .selecting .job.selected:hover { border-color: transparent; background: rgba(255, 255, 255, 0.04); }
  html.light .app-shell .selecting .job.selected, html[data-theme="light"] .app-shell .selecting .job.selected { background: rgba(0, 0, 0, 0.04); }
  .app-shell .selecting .job-ico, .app-shell .selecting .job-actions, .app-shell .selecting .job-time, .app-shell .selecting .job .pill, .app-shell .selecting .job-meta, .app-shell .selecting .job .progress, .app-shell .selecting .job-note { display: none !important; }
  .app-shell .selecting .job-name { -webkit-line-clamp: 1; white-space: nowrap; text-overflow: ellipsis; font-size: 15.5px; font-weight: 450; line-height: 1.3; }
  .app-shell .selecting .job-sel-size { display: inline-block; flex: none; font-size: 13.5px; color: var(--ink-muted); white-space: nowrap; font-variant-numeric: tabular-nums; }
  .app-shell .job-check input { width: 20px; height: 20px; border-radius: 6px; accent-color: var(--m-accent); }
  .app-shell .pager { justify-content: center; gap: 12px; margin-top: 14px; }
  .app-shell .pager-btn { width: 44px; height: 44px; border-radius: 50%; }

  /* ---------- Upload ---------- */
  .app-shell .form-card { padding: 18px 16px; border-radius: var(--m-card); background: var(--bg-surface); border: 0; overflow: hidden; }
  .app-shell .form-card-head { align-items: center; gap: 12px; margin-bottom: 14px; }
  .app-shell .form-card-head .tile { flex: none; width: 44px; height: 44px; border-radius: 14px; }
  .app-shell .form-card-title { font-family: var(--font-ui); font-size: 18px; font-weight: 600; }
  .app-shell .form-card-sub, .app-shell .dz-sub, .app-shell .form-hint { font-size: 13px; overflow-wrap: anywhere; color: var(--ink-muted); }
  .app-shell .dropzone { padding: 20px 14px; gap: 8px; border-radius: 18px; background: var(--bg-surface-1); }
  .app-shell .dropzone .il { width: 76px; }
  .app-shell .dz-actions { display: grid; grid-template-columns: minmax(0, 1fr); width: 100%; gap: var(--m-gap); }
  .app-shell .dz-actions .btn { width: 100%; }
  .app-shell .up-chosen { display: flex; align-items: center; gap: 8px; width: 100%; border-radius: 12px; }
  .app-shell .up-chosen .nm { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .app-shell .form-row-2 { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .app-shell .field label { font-size: 13px; color: var(--ink-muted); }
  .app-shell .form-foot { display: flex; flex-direction: column; align-items: stretch; gap: 12px; padding-top: 14px; }
  .app-shell .form-foot .btn { width: 100%; }
  .app-shell #resultBody .cluster { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--m-gap); width: 100%; }
  .app-shell #resultBody .cluster .btn { width: 100%; }
  .app-shell .sec-head { margin: 14px 4px 10px; }
  .app-shell .sec-title { font-family: var(--font-ui); font-size: 18px; font-weight: 600; }

  /* ---------- Settings Specific Widgets ---------- */
  body[data-page="settings"] [data-setting-row="download_dir"] .dir-path-input { display: none !important; }
  body[data-page="settings"] [data-setting-row="download_dir"] .dir-path-wrap { display: flex; flex-direction: column; align-items: stretch; gap: 10px; width: 100%; }
  body[data-page="settings"] [data-setting-row="download_dir"] .dir-display { display: block; width: 100%; padding: 12px 14px; border-radius: 12px; background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 13px; overflow-wrap: anywhere; }
  body[data-page="settings"] [data-setting-row="download_dir"] #pickDir { width: 100%; }

  body[data-page="settings"] .custom-sources-card { display: flex; flex-direction: column; align-items: stretch; gap: 10px; background: var(--bg-surface); padding: 15px 16px; border-radius: var(--m-inner-r); }
  body[data-page="settings"] .custom-sources-card.is-first { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  body[data-page="settings"] .custom-sources-card.is-last { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  body[data-page="settings"] .custom-sources-card.is-only { border-radius: var(--m-card); }
  body[data-page="settings"] .custom-sources-card > .row { padding: 0 !important; background: transparent !important; border-radius: 0 !important; margin: 0 !important; }
  body[data-page="settings"] .custom-sources-card #srcList { display: flex; flex-direction: column; gap: 6px; width: 100%; }
  body[data-page="settings"] .custom-sources-card #srcList:empty,
  body[data-page="settings"] .custom-sources-card #srcList[hidden] { display: none !important; }
  body[data-page="settings"] .custom-sources-card #srcList .row { background: var(--bg-surface-2); border-radius: 14px; padding: 12px 14px; margin: 0; }
  body[data-page="settings"] .custom-sources-card .src-form { display: flex; flex-direction: column; gap: 8px; width: 100%; margin: 0; }
  body[data-page="settings"] .custom-sources-card .src-form .input,
  body[data-page="settings"] .custom-sources-card .src-form .btn { width: 100% !important; max-width: none !important; min-width: 0 !important; height: 46px; min-height: 46px; }

  body[data-page="settings"] .categories-card { display: flex; flex-direction: column; align-items: stretch; gap: 10px; background: var(--bg-surface); padding: 15px 16px; border-radius: var(--m-inner-r); }
  body[data-page="settings"] .categories-card.is-first { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  body[data-page="settings"] .categories-card.is-last { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  body[data-page="settings"] .categories-card.is-only { border-radius: var(--m-card); }
  body[data-page="settings"] .categories-card > .row { padding: 0 !important; background: transparent !important; border-radius: 0 !important; margin: 0 !important; }
  body[data-page="settings"] .categories-card #catChips { display: flex; flex-direction: column; gap: 6px; margin: 0; width: 100%; }
  body[data-page="settings"] .categories-card #catChips:empty { display: none; }
  body[data-page="settings"] .categories-card #catChips .chip {
    display: flex; align-items: center; justify-content: space-between;
    width: 100%; min-height: 46px; padding: 0 4px 0 16px;
    border-radius: 14px; background: var(--bg-surface-2); color: var(--ink-primary); font-size: 14.5px;
  }
  body[data-page="settings"] .categories-card #catChips .chip .x {
    display: inline-flex; align-items: center; justify-content: center;
    width: 44px; height: 44px; min-width: 44px; min-height: 44px;
    margin: 0; padding: 0; border-radius: 50%; flex: none;
    color: var(--ink-muted); background: transparent;
  }
  body[data-page="settings"] .categories-card #catChips .chip .x:active { background: rgba(255, 255, 255, 0.08); color: var(--status-danger); }
  body[data-page="settings"] .categories-card .cat-add-row { display: flex; gap: 8px; width: 100%; align-items: center; }
  body[data-page="settings"] .categories-card #catNew { flex: 1 1 auto; min-width: 0; max-width: none !important; height: 46px; }
  body[data-page="settings"] .categories-card #catAdd { flex: none; min-width: 80px; height: 46px; }

  body[data-page="settings"] [data-setting-row="custom_sound"] { display: flex; flex-direction: column; align-items: stretch; gap: 10px; }
  body[data-page="settings"] [data-setting-row="custom_sound"] .sound-actions {
    display: flex !important; flex-direction: column !important; align-items: stretch !important;
    gap: 8px !important; width: 100% !important;
  }
  body[data-page="settings"] [data-setting-row="custom_sound"] .sound-actions .btn {
    width: 100% !important; flex: none !important; height: 46px; min-height: 46px;
    justify-content: flex-start; padding: 0 16px; gap: 12px;
    border-radius: 14px; background: var(--bg-surface-2);
  }
  body[data-page="settings"] [data-setting-row="custom_sound"] .sound-actions .btn svg { width: 19px; height: 19px; flex: none; stroke-width: 1.75; }
  body[data-page="settings"] [data-setting-row="custom_sound"] #btnClearSound { justify-content: center; color: var(--status-danger); }

  /* Updates popup modal */
  body[data-page="settings"] .upd-inline-desktop { display: none !important; }
  body[data-page="settings"] .upd-mobile-trigger-card {
    display: flex; align-items: center; justify-content: space-between; gap: 12px;
    width: 100%; padding: 16px 18px; border-radius: var(--m-card); background: var(--bg-surface);
    border: 0; color: var(--ink-primary); text-align: left;
  }
  body[data-page="settings"] .upd-mobile-trigger-card:active { background: var(--bg-surface-2); }
  .upd-modal-scrim {
    position: fixed !important; inset: 0 !important; width: 100vw !important; height: 100dvh !important;
    z-index: 600 !important; background: var(--bg-scrim);
    display: flex; align-items: center; justify-content: center; padding: 20px;
    opacity: 0; pointer-events: none; visibility: hidden;
    transition: opacity 160ms cubic-bezier(.3, 0, .8, .15), visibility 0s linear 160ms;
  }
  .upd-modal-scrim.is-open { opacity: 1; pointer-events: auto; visibility: visible; transition: opacity var(--m-med-1) var(--m-ease-std-dec), visibility 0s; }
  .upd-modal-card {
    width: min(92vw, 380px); max-height: 82dvh; overflow-y: auto;
    border-radius: 28px; background: var(--bg-surface); border: 1px solid var(--m-border);
    padding: 20px; display: flex; flex-direction: column; gap: 14px;
    transform: scale(0.94); transition: transform var(--m-med-1) var(--m-ease-std-dec);
  }
  .upd-modal-scrim.is-open .upd-modal-card { transform: scale(1); }
  .upd-modal-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
  .upd-modal-title-wrap { display: inline-flex; align-items: center; gap: 10px; font-family: var(--m-font-display); font-size: 18px; font-weight: 500; letter-spacing: -0.015em; color: var(--ink-primary); }
  .upd-modal-title-wrap svg { width: 20px; height: 20px; flex: none; color: var(--m-accent); }
  .upd-modal-close { width: 38px; height: 38px; min-width: 38px; min-height: 38px; border-radius: 50%; background: var(--bg-surface-2); color: var(--ink-primary); border: 0; display: inline-flex; align-items: center; justify-content: center; }
  .upd-modal-badges { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
  .upd-modal-desc { margin: 0; font-size: 14px; line-height: 1.45; color: var(--ink-muted); overflow-wrap: anywhere; }
  .upd-modal-actions { display: flex; flex-direction: column; gap: 8px; width: 100%; }
  .upd-modal-actions .btn { width: 100% !important; min-height: 46px; height: auto; padding: 11px 16px; border-radius: 999px; white-space: normal; text-align: center; justify-content: center; }
  .upd-modal-actions .btn svg { width: 18px; height: 18px; flex: none; }
  .upd-modal-notes { max-height: 30dvh; overflow-y: auto; padding: 12px; border-radius: 14px; background: var(--bg-surface-2); font-size: 13px; line-height: 1.5; color: var(--ink-secondary); white-space: pre-wrap; word-break: break-word; }

  /* ---------- Dialogs & Toasts ---------- */
  body .modal-card { border-radius: 28px; background: var(--bg-surface); animation: kyModalPop var(--m-med-1) var(--m-ease-std-dec); }
  body .modal-actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  body .modal-actions .btn { width: 100%; }
  .brand-pic { display: inline-flex; flex: none; line-height: 0; }
  .toast-container { left: 16px; right: 16px; bottom: 20px; align-items: center; justify-content: center; }
  body[data-page="dashboard"] .toast-container, body[data-page="upload"] .toast-container, body[data-page="history"] .toast-container, body[data-page="settings"] .toast-container { bottom: calc(var(--m-dock-total) + 14px); }
  .toast { min-width: 0; width: auto; max-width: min(340px, calc(100vw - 32px)); padding: 10px 16px; gap: 9px; border-radius: 999px; background: #282826; color: #F5F4EF; border: 1px solid rgba(255, 255, 255, 0.11); box-shadow: 0 10px 30px rgba(0, 0, 0, 0.48), 0 1px 2px rgba(0, 0, 0, 0.30); font-size: 13.5px; font-weight: 500; line-height: 1.35; letter-spacing: -0.005em; animation: kyMobToastIn 210ms cubic-bezier(0.2, 0, 0, 1); transition: opacity 160ms ease, transform 160ms ease; cursor: pointer; }
  .toast.leaving { opacity: 0; transform: translateY(6px) scale(0.97); }
  .toast.error { border-color: rgba(229, 96, 79, 0.42); }
  .toast.success .toast-icon { color: #4ADE80; }
  .toast.error .toast-icon { color: #F07167; }
  .toast.info .toast-icon { color: #A6A39B; }
  .toast .toast-text { overflow-wrap: break-word; }
  .toast .toast-close { display: none; }
  html[data-theme="light"] .toast { background: #1F1E1C; color: #FAF9F5; border-color: rgba(255, 255, 255, 0.08); box-shadow: 0 10px 28px rgba(20, 20, 19, 0.24), 0 1px 2px rgba(20, 20, 19, 0.14); }
  @keyframes kyMobToastIn { from { opacity: 0; transform: translateY(10px) scale(0.96); } to { opacity: 1; transform: translateY(0) scale(1); } }
  .cookie-notice, #cookieBanner { display: none !important; }
}
"""
