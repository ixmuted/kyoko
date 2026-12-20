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
    background: var(--bg-scrim) !important;
    transition: opacity var(--m-med-1) var(--m-ease-std);
  }
  #searchDrawer.drawer, #createTorrentSheet.ky-bottom-sheet {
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
    isolation: isolate !important;
    clip-path: border-box !important;
    display: flex !important;
    flex-direction: column !important;
    transform: translate3d(0, 100%, 0);
    visibility: hidden;
    pointer-events: none;
    transition: transform var(--m-short-4) var(--m-ease-emp-acc), visibility 0s linear var(--m-short-4);
  }
  #searchDrawer.drawer.open, #createTorrentSheet.ky-bottom-sheet.is-open {
    visibility: visible;
    pointer-events: auto;
    transition: transform var(--m-med-4) var(--m-ease-emp-dec), visibility 0s;
  }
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
  #searchDrawer .sr-top { gap: 10px; padding: 0 16px 8px; flex: none; }
  #searchDrawer .sr-head { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; align-items: center; gap: 8px; padding: 0 0 6px; touch-action: none; }
  #searchDrawer .sr-head-acts { display: inline-flex; align-items: center; gap: 6px; }
  #searchDrawer .sr-close, #searchDrawer .sr-kebab .ky-kebab-trigger { width: 40px; height: 40px; min-width: 40px; min-height: 40px; border-radius: 50%; background: var(--bg-surface-2); }
  #searchDrawer .drawer-title { text-align: center; font-family: var(--font-ui); font-size: 17.5px; font-weight: 600; letter-spacing: -0.01em; }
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
  #searchDrawer #sCustomFetch,
  #searchDrawer .sr-custom-foot { display: none !important; }

  #searchDrawer .drawer-body {
    flex: 1 1 auto; min-height: 0;
    padding: 8px 16px calc(24px + var(--safe-bottom));
    overflow-y: hidden; overscroll-behavior-y: contain;
  }
  #searchDrawer[data-snap-mode="full"] .drawer-body { overflow-y: auto; }
  #searchDrawer .sr-item { content-visibility: auto; contain-intrinsic-size: auto 74px; border-radius: var(--m-card); background: var(--bg-surface); margin-bottom: 6px; padding: 14px; border: 0; }
  #searchDrawer .sr-custom-card { border-radius: var(--m-card); background: var(--bg-surface); border: 0; padding: 14px; }
  #searchDrawer .sr-custom-card .input { height: 46px; border-radius: 12px; background: var(--bg-surface-2); border: 0; width: 100%; }
  #searchDrawer .sr-sec-label { margin: 8px 0 4px; font-size: 13px; font-weight: 500; color: var(--ink-muted); }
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
  #createTorrentSheet .ky-sheet-title { text-align: center; font-family: var(--font-ui); font-size: 17.5px; font-weight: 600; }
  #createTorrentSheet .ky-sheet-body {
    flex: 1 1 auto; min-height: 0; padding: 8px 16px 20px;
    overflow-y: hidden; overscroll-behavior-y: contain;
  }
  #createTorrentSheet[data-snap-mode="full"] .ky-sheet-body { overflow-y: auto; }
  #createTorrentSheet .ky-sheet-foot {
    flex: none; padding: 12px 16px calc(16px + var(--safe-bottom));
    border-top: 1px solid var(--m-border); background: var(--bg-sheet);
  }
  #createTorrentSheet .ky-sheet-foot .form-hint,
  #createTorrentSheet #storageHint,
  #createTorrentSheet .accordion { display: none !important; }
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

  /* ---------- Add transfer: bottom sheet ---------- */
  .app-shell .sheet-scrim { display: block; position: fixed; inset: 0; z-index: 310; background: var(--bg-scrim); opacity: 0; pointer-events: none; transition: opacity var(--m-med-1) var(--m-ease-std); }
  body.add-sheet-open .app-shell .sheet-scrim { opacity: 1; pointer-events: auto; }
  .app-shell .composer { position: fixed; left: 0; right: 0; bottom: var(--kb, 0px); z-index: 320; display: flex; flex-direction: column; align-items: stretch; gap: 12px; padding: 22px max(16px, env(safe-area-inset-right, 0px)) calc(16px + var(--safe-bottom)) max(16px, env(safe-area-inset-left, 0px)); border: 0; border-radius: 28px 28px 0 0; background: var(--bg-surface); box-shadow: 0 -16px 48px rgba(0, 0, 0, 0.5); transform: translate3d(0, 108%, 0); visibility: hidden; transition: transform var(--m-med-2) var(--m-ease-emp-acc), visibility 0s linear var(--m-med-2); max-height: 88dvh; overflow-y: auto; }
  .app-shell .composer::before { content: ""; position: absolute; top: 10px; left: 50%; width: 32px; height: 4px; margin-left: -16px; border-radius: 999px; background: #555550; }
  body.add-sheet-open .app-shell .composer { transform: translate3d(0, 0, 0); visibility: visible; transition: transform var(--m-med-4) var(--m-ease-emp-dec), visibility 0s; }
  .app-shell .sheet-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .app-shell .sheet-title { margin: 0; font-family: var(--font-ui); font-size: 19px; font-weight: 600; letter-spacing: -0.015em; }
  .app-shell .sheet-close { width: 40px; height: 40px; min-width: 40px; min-height: 40px; border-radius: 50%; background: var(--m-circle); }
  .app-shell .composer-ico { display: none; }
  .app-shell .composer input[type="text"] { flex: none; width: 100%; height: 48px; padding: 0 16px; border: 0; border-radius: 14px; background: var(--bg-surface-2); font-size: 15.5px; }
  .app-shell .composer-actions { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--m-gap); width: 100%; }
  .app-shell .composer-actions .btn { width: 100%; padding: 0 8px; }
  .app-shell .sheet-hint { display: block; margin: 0; text-align: center; font-size: 13px; color: var(--ink-muted); }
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

  .app-shell .toolbar.is-select { position: fixed; left: 12px; right: 12px; bottom: calc(var(--m-dock-total) + 10px); z-index: 46; display: flex; flex-wrap: wrap; align-items: center; gap: var(--m-gap); padding: 12px; border: 0; border-radius: 24px; background: var(--m-pop); box-shadow: 0 16px 44px rgba(0, 0, 0, 0.55); animation: kySheetIn var(--m-med-1) var(--m-ease-std-dec); }
  .app-shell .toolbar.is-select::after { content: ""; order: 2; flex: 0 0 100%; height: 0; margin-top: -8px; }
  .app-shell .toolbar.is-select .tb-group[data-when="select"] { display: contents; }
  .app-shell .toolbar.is-select .sel-count { order: 1; flex: 1 1 auto; padding-left: 6px; font-size: 15px; font-weight: 600; }
  .app-shell .toolbar.is-select .btn.ghost { order: 1; flex: 0 0 auto; height: 38px; min-height: 38px; padding: 0 12px; font-size: 13.5px; color: var(--ink-secondary); }
  .app-shell .toolbar.is-select .btn.sm:not(.ghost):not(.primary) { order: 3; flex: 1 1 0; min-width: 0; flex-direction: column; gap: 5px; height: 58px; min-height: 58px; padding: 0 4px; border-radius: 16px; background: rgba(255, 255, 255, 0.06); font-size: 11.5px; line-height: 1.15; text-align: center; white-space: normal; }
  .app-shell .toolbar.is-select .btn.danger { color: var(--status-danger); }
  .app-shell .toolbar.is-select .btn.primary { order: 4; flex: 1 1 100%; }
  .app-shell:has(.toolbar.is-select) .page { padding-bottom: 180px; }

  /* ---------- Crisp 2-Zone Transfer & Library Cards ---------- */
  .app-shell .list-card { display: flex; flex-direction: column; gap: 6px; border: 0; border-radius: 0; background: transparent; box-shadow: none; overflow: visible; }
  .app-shell .group-head { display: flex; align-items: center; gap: 8px; padding: 10px 6px 4px; border: 0; margin: 0; background: transparent; font-size: 12.5px; font-weight: 500; color: var(--ink-muted); letter-spacing: 0.01em; }
  .app-shell .group-head .n { min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--bg-surface); font-size: 11px; line-height: 19px; text-align: center; }
  .app-shell .job { position: relative; display: grid; grid-template-columns: 38px minmax(0, 1fr) auto; align-items: start; column-gap: 12px; padding: 14px 14px; border: 1px solid transparent; border-radius: var(--m-card); background: var(--bg-surface); transition: transform var(--m-short-2) var(--m-ease-std-acc), background-color var(--m-short-3) var(--m-ease-std); }
  .app-shell .job:last-child { border-bottom: 1px solid transparent; }
  .app-shell .job:active { transform: scale(0.99); background: var(--bg-surface-2); }
  .app-shell .job.selected, .app-shell .job.selected:hover { border-color: var(--m-accent); background: var(--m-accent-tint); }
  .app-shell .job-ico { width: 38px; height: 38px; border-radius: 12px; background: var(--bg-surface-2); }
  .app-shell .job-line { flex-direction: row; align-items: flex-start; gap: 6px; flex-wrap: wrap; }
  .app-shell .job-name { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; flex: 1 1 100%; max-width: 100%; white-space: normal; overflow: hidden; overflow-wrap: anywhere; font-family: var(--font-ui); font-size: 15px; font-weight: 500; line-height: 1.32; color: var(--ink-primary); }
  .app-shell .job-meta { gap: 3px 10px; margin-top: 6px; font-size: 12px; color: var(--ink-muted); }
  .app-shell .job .progress { height: 3.5px; margin-top: 10px; border-radius: 999px; background: var(--bg-surface-2); overflow: hidden; }
  .app-shell .job-time { position: absolute; right: 14px; bottom: 12px; font-size: 11.5px; color: var(--ink-muted); }
  .app-shell .job-actions { opacity: 1; visibility: visible; gap: 6px; align-self: start; }
  .app-shell .job-actions .icon-btn { width: 36px; height: 36px; min-width: 36px; min-height: 36px; border-radius: 50%; background: var(--bg-surface-2); }
  .app-shell .job-actions [data-inspect] { display: none; }
  .app-shell .selecting .job { grid-template-columns: 24px 38px minmax(0, 1fr); }
  .app-shell .selecting .job-actions { display: none; }
  .app-shell .job-check input { width: 22px; height: 22px; accent-color: var(--m-accent); }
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
    position: fixed; inset: 0; z-index: 490; background: var(--bg-scrim);
    display: flex; align-items: center; justify-content: center; padding: 18px;
    opacity: 0; pointer-events: none; visibility: hidden;
    transition: opacity 150ms var(--m-ease-std-acc), visibility 0s linear 150ms;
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
  .upd-modal-title-wrap { display: inline-flex; align-items: center; gap: 10px; font-size: 18px; font-weight: 600; color: var(--ink-primary); }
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
  body[data-page="dashboard"] .toast-container,
  body[data-page="upload"] .toast-container,
  body[data-page="history"] .toast-container,
  body[data-page="settings"] .toast-container { bottom: calc(var(--m-dock-total) + 12px); }
  .cookie-notice, #cookieBanner { display: none !important; }
}
"""
