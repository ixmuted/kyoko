# kyoko/ui_css_mobile_pages.py — Phone layouts (<= 899px) for Workstation, Library and Upload:
# empty-home scroll lock, half/full minimizable Search & Create Seed sheets, mobile pagination,
# smooth grid-row Advanced accordion, and Claude-parity Library/Workstation chrome.

UI_CSS_MOBILE_PAGES = r"""
@media (max-width: 899px) {
  /* ---------- Workstation header & empty-state scroll lock ---------- */
  body[data-page="dashboard"] .page-head { height: 0; min-height: 0; margin: 0; padding: 0; overflow: visible; }
  body[data-page="dashboard"] .page-head-text, body[data-page="dashboard"] #btnSearch { display: none; }
  body[data-page="dashboard"] .page-actions { width: 0; height: 0; }
  body[data-page="dashboard"] #btnQueueMenu { display: none; }
  body[data-page="history"] .page-head, body[data-page="upload"] .page-head { display: none; }
  body[data-page="history"] .hist-desk-only { display: none !important; }
  body[data-page="history"] #hToolbar:not(.is-select) { display: none; }

  @media (min-height: 640px) {
    body[data-page="dashboard"].ws-is-empty .app-main { overflow-y: hidden; touch-action: none; }
  }
  body[data-page="dashboard"].ws-is-empty .page { min-height: 0; height: 100%; display: flex; flex-direction: column; padding-bottom: calc(var(--m-dock-total) + 12px); }
  body[data-page="dashboard"].ws-is-empty #queue { flex: 1 1 auto; display: flex; align-items: center; justify-content: center; min-height: 0; }
  body[data-page="dashboard"].ws-is-empty .empty { padding: 16px 12px; }

  /* ---------- Workstation toolbar ---------- */
  #queueToolbar { grid-template-columns: auto minmax(0, 1fr); align-items: center; }
  #queueToolbar .utabs, #queueToolbar .kdd, #queueToolbar #btnSelectMode { display: none; }
  #queueToolbar .search-field { grid-column: auto; }
  .ws-filter .ky-dd-trigger { height: var(--m-ctl); padding: 0 14px 0 16px; background: var(--bg-surface-2); border: 0; border-radius: 999px; }
  .ws-filter .ky-dd-menu { min-width: 240px; }
  .app-shell .toolbar:not(.is-select) .tb-group.ws-toolbar[data-when="normal"] { display: contents; }
  body[data-page="dashboard"] #colabBar, .colab-only, .drive-only, [data-setting-key="auto_drive"], [data-setting-kind="drive_status"] { display: none !important; }

  /* ---------- Search torrents: clean mobile sheet (half <-> full 60fps snap) ---------- */
  #searchDrawer[data-open="true"][data-snap="half"],
  #createTorrentSheet.is-open[data-snap="half"] { transform: translate3d(0, 44%, 0); }
  #searchDrawer[data-open="true"][data-snap="half"] .drawer-body,
  #createTorrentSheet.is-open[data-snap="half"] .ky-sheet-body { padding-bottom: 42dvh; }
  #searchDrawer[data-open="true"][data-snap="full"],
  #createTorrentSheet.is-open[data-snap="full"] { transform: translate3d(0, 0, 0); }
  #searchDrawer .sr-top { gap: 10px; padding: 0 16px 6px; }
  #searchDrawer .sr-head { display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px; align-items: center; gap: 10px; padding: 0 0 4px; touch-action: none; }
  #searchDrawer .sr-close, #searchDrawer .sr-kebab .ky-kebab-trigger { width: 44px; height: 44px; min-width: 44px; min-height: 44px; border-radius: 9999px; background: var(--bg-surface-2); }
  #searchDrawer .drawer-title { text-align: center; font-family: inherit; font-size: 17px; font-weight: 600; letter-spacing: -0.01em; }
  #searchDrawer .sr-kebab .ky-kebab-menu { max-width: min(260px, calc(100vw - 24px)); }
  #searchDrawer .search-field.block { height: 50px; padding: 0 16px; border-radius: 999px; background: var(--bg-surface-2); border: 0; font-size: 16px; }
  #searchDrawer #torrentSearchForm kbd { display: none; }
  /* Remove All sources, Most seeders, Minimum seeders, Cache, Save to source list, and Fetch on mobile */
  #searchDrawer .sr-filters,
  #searchDrawer .sheet-filter-row,
  #sKebabMenu .ky-menu-header,
  #sKebabMenu #sSeedSeg,
  #sKebabMenu [data-skebab="clear-cache"],
  #sKebabMenu .ky-menu-sep:first-of-type,
  #sKebabDot,
  #searchDrawer .sr-custom-foot,
  #searchDrawer #sCustomFetch { display: none !important; }
  #searchDrawer .sr-custom-row { display: block; }
  #searchDrawer .drawer-body { padding: 8px 16px calc(24px + var(--safe-bottom)); }
  #searchDrawer .sr-item { content-visibility: auto; contain-intrinsic-size: auto 74px; }
  #searchDrawer .sr-custom-card { border-radius: 18px; background: var(--bg-surface-2); border: 0; padding: 12px; }
  #searchDrawer .sr-custom-card .input { width: 100%; height: 46px; border-radius: 14px; background: var(--bg-surface); border: 0; }
  #searchDrawer .sr-cache-chip { display: inline-flex; align-items: center; gap: 6px; padding: 0 4px 0 10px; height: 26px; border-radius: 13px; background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 12px; }
  #searchDrawer .sr-cache-chip button { display: inline-grid; place-items: center; width: 24px; height: 24px; border: 0; border-radius: 50%; background: transparent; color: var(--ink-secondary); }
  #searchDrawer .sr-sec-label { margin: 6px 0 2px; font-size: 13px; font-weight: 500; color: var(--ink-muted); }
  /* Mobile-professional pagination */
  #searchDrawer .sr-foot { display: flex; align-items: center; justify-content: center; gap: 16px; padding: 12px 16px calc(12px + var(--safe-bottom)); border-top: 1px solid var(--border-hairline); background: var(--bg-sheet); }
  #searchDrawer .sr-foot.hidden { display: none; }
  #searchDrawer .sr-foot .pager-btn { width: 44px; height: 44px; min-width: 44px; min-height: 44px; border-radius: 9999px; border: 0; background: var(--bg-surface-2); color: var(--ink-primary); display: inline-grid; place-items: center; }
  #searchDrawer .sr-foot .pager-btn:disabled { opacity: 0.34; }
  #searchDrawer .sr-foot .pager-info { min-width: 100px; text-align: center; font-size: 14px; font-weight: 500; color: var(--ink-secondary); font-variant-numeric: tabular-nums; }

  /* ---------- Notices ---------- */
  .app-shell .banner { display: flex; flex-direction: column; align-items: stretch; gap: 12px; margin: 4px 0 14px; padding: 14px 16px; border-radius: var(--m-card); font-size: 14px; line-height: 1.45; }
  .app-shell .banner .btn { width: 100%; }
  .app-shell .colab-bar { flex-direction: column; align-items: stretch; gap: 12px; margin: 4px 0 14px; padding: 14px; border-radius: var(--m-card); }
  .app-shell .colab-bar-r { display: grid; grid-template-columns: 1fr 1fr; gap: var(--m-gap); }
  .app-shell .colab-bar-r .sw-label { justify-content: center; }

  /* ---------- Add transfer: bottom sheet ---------- */
  .app-shell .sheet-scrim { display: block; position: fixed; inset: 0; z-index: 310; background: var(--bg-scrim); opacity: 0; pointer-events: none; transition: opacity 240ms var(--m-ease); }
  body.add-sheet-open .app-shell .sheet-scrim { opacity: 1; pointer-events: auto; }
  .app-shell .composer { position: fixed; left: 0; right: 0; bottom: var(--kb, 0px); z-index: 320; display: flex; flex-direction: column; align-items: stretch; gap: 12px; padding: 22px max(16px, env(safe-area-inset-right, 0px)) calc(16px + var(--safe-bottom)) max(16px, env(safe-area-inset-left, 0px)); border: 0; border-radius: 26px 26px 0 0; background: var(--bg-surface); box-shadow: 0 -20px 60px rgba(0, 0, 0, 0.6); transform: translate3d(0, 108%, 0); visibility: hidden; transition: transform 320ms var(--m-ease), visibility 0s linear 320ms; max-height: 88dvh; overflow-y: auto; }
  .app-shell .composer::before { content: ""; position: absolute; top: 8px; left: 50%; width: 38px; height: 4px; margin-left: -19px; border-radius: 2px; background: var(--border-strong); }
  body.add-sheet-open .app-shell .composer { transform: translate3d(0, 0, 0); visibility: visible; transition-delay: 0s; }
  .app-shell .composer:focus-within { box-shadow: 0 -24px 70px rgba(0, 0, 0, 0.6); border-color: var(--border-subtle); }
  .app-shell .sheet-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
  .app-shell .sheet-title { margin: 0; font-family: inherit; font-size: 21px; font-weight: 600; letter-spacing: -0.015em; }
  .app-shell .sheet-close { width: 44px; height: 44px; border-radius: 9999px; background: var(--m-circle); }
  .app-shell .composer-ico { display: none; }
  .app-shell .composer input[type="text"] { flex: none; width: 100%; height: 50px; padding: 0 18px; border: 0; border-radius: 999px; background: var(--bg-surface-2); font-size: 16px; }
  .app-shell .composer-actions { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--m-gap); width: 100%; }
  .app-shell .composer-actions .btn { width: 100%; padding: 0 8px; }
  .app-shell .sheet-hint { display: block; margin: 0; text-align: center; font-size: 13px; color: var(--ink-muted); }
  .app-shell .composer-hint { display: none; }

  /* ---------- Live tiles ---------- */
  .app-shell .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--m-gap); margin: 4px 0 18px; border: 0; border-radius: 0; background: transparent; overflow: visible; }
  .app-shell .stat { padding: 14px 16px; border: 0; border-radius: var(--m-card); background: var(--bg-surface); }
  .app-shell .stat:nth-child(n) { border: 0; }
  .app-shell .stat .spark { display: none; }
  .app-shell .stat-label { font-size: 12.5px; }
  .app-shell .stat-val { margin-top: 6px; font-size: 23px; }
  .app-shell .stat-sub { margin-top: 3px; font-size: 12px; }

  /* ---------- Toolbars ---------- */
  .app-shell .toolbar { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: var(--m-gap); align-items: stretch; min-height: 0; margin: 0 0 12px; padding: 0; border: 0; }
  .app-shell .toolbar:not(.is-select) .tb-group[data-when="normal"] { display: contents; }
  .app-shell .toolbar.is-select .tb-group[data-when="normal"], .app-shell .toolbar:not(.is-select) .tb-group[data-when="select"] { display: none; }
  .app-shell .toolbar .utabs { grid-column: 1 / -1; display: flex; gap: var(--m-gap); width: auto; max-width: none; margin: 0 calc(var(--m-pad) * -1); padding: 0 var(--m-pad); overflow-x: auto; border-radius: 0; background: transparent; scroll-snap-type: x proximity; scroll-padding: 0 var(--m-pad); }
  .app-shell .utab { flex: none; height: 40px; min-height: 40px; padding: 0 16px; border: 0; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 14px; scroll-snap-align: start; box-shadow: none; }
  .app-shell .utab.active { background: var(--btn-primary-bg); color: var(--btn-primary-ink); box-shadow: none; }
  .app-shell .utab .n, .app-shell .utab.active .n { color: inherit; opacity: 0.6; }
  .app-shell .toolbar .search-field { grid-column: 1 / -1; width: 100%; }
  .app-shell .toolbar .kdd { grid-column: 1 / -1; }
  #queueToolbar .kdd { grid-column: 1 / 2; }
  #queueToolbar #btnSelectMode { grid-column: 2 / 3; width: 100%; }
  #queueToolbar:has(#btnSelectMode.hidden) .kdd { grid-column: 1 / -1; }
  #upToolbar { grid-template-columns: minmax(0, 1fr) auto; }
  #upToolbar .search-field { grid-column: auto; }

  /* ---------- Select mode: floating action bar above dock ---------- */
  .app-shell .toolbar.is-select { position: fixed; left: 12px; right: 12px; bottom: calc(var(--m-dock-total) + 10px); z-index: 46; display: flex; flex-wrap: wrap; align-items: center; gap: var(--m-gap); padding: 12px; border: 0; border-radius: 24px; background: var(--m-pop); border: 1px solid var(--border-subtle); box-shadow: 0 16px 44px rgba(0, 0, 0, 0.6); animation: kySheetIn 220ms var(--m-ease); }
  .app-shell .toolbar.is-select::after { content: ""; order: 2; flex: 0 0 100%; height: 0; margin-top: -8px; }
  .app-shell .toolbar.is-select .tb-group[data-when="select"] { display: contents; }
  .app-shell .toolbar.is-select .sel-count { order: 1; flex: 1 1 auto; padding-left: 6px; font-size: 15px; font-weight: 600; }
  .app-shell .toolbar.is-select .btn.ghost { order: 1; flex: 0 0 auto; height: 38px; min-height: 38px; padding: 0 12px; font-size: 13.5px; color: var(--ink-secondary); }
  .app-shell .toolbar.is-select .btn.sm:not(.ghost):not(.primary) { order: 3; flex: 1 1 0; min-width: 0; flex-direction: column; gap: 5px; height: 58px; min-height: 58px; padding: 0 4px; border-radius: 16px; background: rgba(255, 255, 255, 0.07); font-size: 11.5px; line-height: 1.15; text-align: center; white-space: normal; }
  .app-shell .toolbar.is-select .btn.danger { color: var(--status-danger); }
  .app-shell .toolbar.is-select .btn.primary { order: 4; flex: 1 1 100%; }
  .app-shell:has(.toolbar.is-select) .page { padding-bottom: calc(var(--m-dock-total) + 210px); }

  /* ---------- Transfer cards ---------- */
  .app-shell .list-card { display: flex; flex-direction: column; gap: var(--m-gap); border: 0; border-radius: 0; background: transparent; box-shadow: none; overflow: visible; }
  .app-shell .group-head { display: flex; align-items: center; gap: 8px; padding: 14px 4px 2px; border: 0; border-top: 0; margin: 0; background: transparent; font-size: 13px; font-weight: 500; color: var(--ink-muted); }
  .app-shell .group-head .n { min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--bg-surface); font-size: 11.5px; line-height: 20px; text-align: center; }
  .app-shell .job { position: relative; display: grid; grid-template-columns: 42px minmax(0, 1fr) auto; align-items: start; column-gap: 12px; padding: 14px; border: 1px solid transparent; border-radius: var(--m-card); background: var(--bg-surface); transition: transform 140ms var(--m-ease), background-color 160ms ease, border-color 160ms ease; }
  .app-shell .job:last-child { border-bottom: 1px solid transparent; }
  .app-shell .job:active { transform: scale(0.99); }
  .app-shell .job.selected, .app-shell .job.selected:hover { border-color: color-mix(in srgb, var(--accent-toggle) 55%, transparent); background: var(--accent-blue-soft); }
  .app-shell .job-ico { width: 42px; height: 42px; border-radius: 14px; }
  .app-shell .job-line { flex-direction: column; align-items: flex-start; gap: 7px; }
  .app-shell .job-name { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; flex: none; max-width: 100%; white-space: normal; overflow: hidden; overflow-wrap: anywhere; font-size: 15px; line-height: 1.3; }
  .app-shell .job-meta { gap: 3px 12px; margin-top: 8px; font-size: 12.5px; }
  .app-shell .job .progress { height: 6px; margin-top: 12px; border-radius: 3px; }
  .app-shell .job-time { position: absolute; right: 16px; bottom: 12px; font-size: 12px; color: var(--ink-muted); }
  .app-shell .job-actions { opacity: 1; visibility: visible; gap: 6px; align-self: start; }
  .app-shell .job-actions .icon-btn { width: 44px; height: 44px; min-width: 44px; min-height: 44px; border-radius: 9999px; background: var(--m-circle); }
  .app-shell .job-actions [data-inspect] { display: none; }
  .app-shell .selecting .job { grid-template-columns: 24px 42px minmax(0, 1fr); }
  .app-shell .selecting .job-actions { display: none; }
  .app-shell .job-check input { width: 22px; height: 22px; accent-color: var(--accent-toggle); }
  .app-shell .pager { justify-content: center; gap: 14px; margin-top: 16px; }
  .app-shell .pager-btn { width: 44px; height: 44px; border-radius: 9999px; background: var(--bg-surface-2); border: 0; }

  /* ---------- Upload / Create Seed ---------- */
  .app-shell .form-card { padding: 18px 16px; border-radius: 24px; background: var(--bg-surface); border: 0; overflow: hidden; }
  .app-shell .form-card-head { align-items: center; gap: 12px; margin-bottom: 14px; }
  .app-shell .form-card-head .tile { flex: none; width: 44px; height: 44px; border-radius: 14px; }
  .app-shell .form-card-title { font-family: inherit; font-size: 20px; font-weight: 600; }
  .app-shell .form-card-sub, .app-shell .dz-sub, .app-shell .form-hint { font-size: 13px; overflow-wrap: anywhere; }
  #createTorrentSheet .ky-sheet-foot .form-hint { display: none; }
  .field-label-row { display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
  .char-count { font-size: 12px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }
  .char-count.is-near { color: var(--accent-brand); font-weight: 600; }
  .app-shell .dropzone { padding: 20px 14px; gap: 8px; border-radius: 20px; background: var(--bg-surface-1); }
  .app-shell .dropzone .il { width: 76px; }
  .app-shell .dz-actions { display: grid; grid-template-columns: minmax(0, 1fr); width: 100%; gap: var(--m-gap); }
  .app-shell .dz-actions .btn { width: 100%; }
  .app-shell .up-chosen { display: flex; align-items: center; gap: 8px; width: 100%; border-radius: 14px; }
  .app-shell .up-chosen .nm { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .app-shell .form-row-2 { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .app-shell .field label { font-size: 13.5px; }
  /* Equal-sized smooth Advanced toggle & 2-col preset chips */
  .app-shell .accordion-head { width: 100%; height: 48px; min-height: 48px; padding: 0 16px; border-radius: 16px; background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; transition: background-color 160ms ease, transform 120ms ease; }
  .app-shell .accordion-head:active { transform: scale(0.985); }
  .app-shell .accordion-head .chev svg { transition: transform 240ms var(--m-ease); }
  .app-shell .accordion.open .accordion-head .chev svg { transform: rotate(180deg); }
  #createTorrentSheet .accordion-body { display: grid; grid-template-rows: 0fr; padding: 0 12px; border-top: 0; overflow: hidden; transition: grid-template-rows 260ms var(--m-ease), padding 260ms var(--m-ease); }
  #createTorrentSheet .accordion-body[data-open="true"] { grid-template-rows: 1fr; padding: 14px 12px 16px; border-top: 1px solid var(--border-hairline); }
  #createTorrentSheet .accordion-body > .acc-inner { min-height: 0; overflow: hidden; display: flex; flex-direction: column; gap: 12px; }
  #createTorrentSheet .chips { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; width: 100%; }
  #createTorrentSheet .chips .chip { width: 100%; height: 44px; min-height: 44px; padding: 0 12px; display: inline-flex; align-items: center; justify-content: center; border-radius: 999px; font-size: 13.5px; }
  .app-shell .form-foot { display: flex; flex-direction: column; align-items: stretch; gap: 12px; padding-top: 14px; }
  .app-shell .form-foot .btn { width: 100%; }
  .app-shell #resultBody .cluster { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--m-gap); width: 100%; }
  .app-shell #resultBody .cluster .btn { width: 100%; }
  .app-shell .sec-head { margin: 20px 4px 12px; }
  .app-shell .sec-title { font-family: inherit; font-size: 21px; font-weight: 600; }

  /* ---------- Drawers, dialogs, toasts ---------- */
  .app-shell .sr-filters { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--m-gap); }
  .app-shell .sr-filters .kdd { width: 100% !important; }
  .app-shell .sr-filters .btn { width: 100%; }
  body .modal-card { border-radius: 24px; background: var(--bg-surface); border: 1px solid var(--border-subtle); }
  .app-shell .drawer, body .drawer { background: var(--bg-sheet); }
  body .modal-actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  body .modal-actions .btn { width: 100%; }
  body[data-page="dashboard"] .toast-container, body[data-page="upload"] .toast-container, body[data-page="history"] .toast-container, body[data-page="settings"] .toast-container { bottom: calc(var(--m-dock-total) + 12px); }
  .cookie-notice { display: none !important; }
}
@media (prefers-reduced-motion: reduce) {
  .app-shell .composer, .app-shell .sheet-scrim, .app-shell .job, .app-shell .toolbar.is-select, #createTorrentSheet .accordion-body { animation: none; transition: none; }
}
"""
