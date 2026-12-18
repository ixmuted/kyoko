# kyoko/ui_css_mobile_pages.py — Phone layouts (<= 899px) for Workstation, Library, Upload, and Settings.
# Zero backdrop-filter and zero will-change: transform for Android WebView GPU performance.

UI_CSS_MOBILE_PAGES = r"""
@media (max-width: 899px) {
  /* ---------- Route Headers ---------- */
  body[data-page="dashboard"] .page-head { display: none; }
  body[data-page="upload"] .page-head { margin: 4px 0 12px; }
  body[data-page="upload"] .page-title { font-size: 26px; }
  body[data-page="upload"] .page-sub { font-size: 13.5px; }
  body[data-page="history"] .lib-head { display: flex; align-items: center; justify-content: space-between; margin: 4px 0 12px; gap: 10px; }
  body[data-page="history"] .lib-head .page-title { font-size: 28px; margin: 0; }
  body[data-page="history"] .lib-head #hClearInline { height: 34px; padding: 0 12px; border-radius: 999px; font-size: 12.5px; }

  /* ---------- Notices ---------- */
  .app-shell .banner { display: flex; flex-direction: column; align-items: stretch; gap: 12px; margin: 4px 0 14px; padding: 14px 16px; border-radius: var(--m-card); font-size: 14px; line-height: 1.45; }
  .app-shell .banner .btn { width: 100%; }

  /* ---------- Add Transfer Bottom Sheet ---------- */
  .app-shell .composer { position: fixed; left: 0; right: 0; bottom: var(--kb, 0px); z-index: 320; display: flex; flex-direction: column; align-items: stretch; gap: 12px; padding: 22px max(16px, env(safe-area-inset-right, 0px)) calc(18px + var(--safe-bottom, 0px)) max(16px, env(safe-area-inset-left, 0px)); border: 0; border-radius: 26px 26px 0 0; background: var(--bg-sheet, #161616); box-shadow: 0 -20px 60px rgba(0, 0, 0, 0.6); transform: translateY(108%); visibility: hidden; transition: transform 280ms var(--m-ease), visibility 0s linear 280ms; max-height: 88dvh; overflow-y: auto; }
  .app-shell .composer::before { content: ""; position: absolute; top: 8px; left: 50%; width: 38px; height: 4px; margin-left: -19px; border-radius: 2px; background: var(--border-strong); }
  body.add-sheet-open .app-shell .composer { transform: none; visibility: visible; transition-delay: 0s; }
  .app-shell .composer-ico, .app-shell .composer-hint { display: none; }
  .app-shell .composer input[type="text"] { flex: none; width: 100%; height: 50px; padding: 0 16px; border: 1px solid var(--border-subtle); border-radius: 14px; background: var(--bg-surface-2); font-size: 16px; }
  .app-shell .composer-actions { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: var(--m-gap); width: 100%; }
  .app-shell .composer-actions .btn { width: 100%; padding: 0 8px; }
  .app-shell .sheet-hint { display: block; margin: 0; text-align: center; font-size: 13px; color: var(--ink-muted); }

  /* ---------- Live Stats Tiles ---------- */
  .app-shell .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: var(--m-gap); margin: 4px 0 14px; border: 0; border-radius: 0; background: transparent; overflow: visible; }
  .app-shell .stat { padding: 14px 16px; border: 0; border-radius: var(--m-card); background: var(--bg-surface); }
  .app-shell .stat:nth-child(n) { border: 0; }
  .app-shell .stat .spark { display: none; }
  .app-shell .stat-label { font-size: 12.5px; }
  .app-shell .stat-val { margin-top: 6px; font-size: 22px; }
  .app-shell .stat-sub { margin-top: 3px; font-size: 12px; }

  /* ---------- Workstation & Library Toolbars ---------- */
  .app-shell .ws-toolbar { display: grid; grid-template-columns: auto minmax(0, 1fr); gap: 8px; align-items: center; }
  .app-shell .ws-toolbar-left { display: flex; }
  .app-shell .ws-toolbar-right { min-width: 0; justify-content: stretch; }
  .app-shell .ws-toolbar-right .search-field { width: 100%; }

  .app-shell .toolbar { display: grid; grid-template-columns: minmax(0, 1fr) auto; gap: var(--m-gap); align-items: stretch; min-height: 0; margin: 0 0 12px; padding: 0; border: 0; }
  .app-shell .toolbar:not(.is-select) .tb-group[data-when="normal"] { display: contents; }
  .app-shell .toolbar.is-select .tb-group[data-when="normal"], .app-shell .toolbar:not(.is-select) .tb-group[data-when="select"] { display: none; }
  .app-shell .toolbar .utabs { grid-column: 1 / -1; display: flex; gap: 6px; width: auto; max-width: none; margin: 0 calc(var(--m-pad) * -1); padding: 0 var(--m-pad); overflow-x: auto; border-radius: 0; background: transparent; scrollbar-width: none; }
  .app-shell .toolbar .utabs::-webkit-scrollbar { display: none; }
  .app-shell .utab { flex: none; height: 36px; min-height: 36px; padding: 0 14px; border: 0; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 13.5px; box-shadow: none; }
  .app-shell .utab.active { background: var(--btn-primary-bg); color: var(--btn-primary-ink); }
  #upToolbar .search-field { grid-column: 1 / 2; }
  #upToolbar #upSelectMode { grid-column: 2 / 3; }

  /* ---------- Floating Selection Action Bar ---------- */
  .float-sel-bar { left: 12px; right: 12px; transform: none; bottom: calc(var(--m-dock-total) + 10px); border-radius: 22px; flex-wrap: wrap; justify-content: space-between; padding: 10px 12px; }
  .float-sel-acts { width: 100%; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 6px; }
  .float-sel-acts .btn { width: 100%; justify-content: center; padding: 0 6px; font-size: 12.5px; }

  .app-shell .toolbar.is-select { position: fixed; left: 12px; right: 12px; bottom: calc(var(--m-dock-total) + 10px); z-index: 46; display: flex; flex-wrap: wrap; align-items: center; gap: 8px; padding: 12px; border: 0; border-radius: 24px; background: var(--m-pop); box-shadow: 0 16px 44px rgba(0, 0, 0, 0.6); }
  .app-shell .toolbar.is-select .tb-group[data-when="select"] { display: contents; }
  .app-shell .toolbar.is-select .sel-count { flex: 1 1 auto; padding-left: 6px; font-size: 14.5px; font-weight: 600; }
  .app-shell .toolbar.is-select .btn.sm:not(.ghost):not(.primary) { flex: 1 1 0; min-width: 0; height: 42px; border-radius: 14px; font-size: 12.5px; }
  .app-shell .toolbar.is-select .btn.primary { flex: 1 1 100%; }

  /* ---------- Transfer Cards ---------- */
  .app-shell .list-card { display: flex; flex-direction: column; gap: var(--m-gap); border: 0; border-radius: 0; background: transparent; box-shadow: none; overflow: visible; }
  .app-shell .group-head { display: flex; align-items: center; gap: 8px; padding: 12px 4px 2px; border: 0; margin: 0; background: transparent; font-size: 13px; font-weight: 500; color: var(--ink-muted); }
  .app-shell .group-head .n { min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--bg-surface); font-size: 11.5px; line-height: 20px; text-align: center; }
  .app-shell .job { position: relative; display: grid; grid-template-columns: 42px minmax(0, 1fr) auto; align-items: start; column-gap: 12px; padding: 14px; border: 1px solid transparent; border-radius: var(--m-card); background: var(--bg-surface); -webkit-user-select: none; user-select: none; }
  .app-shell .job:last-child { border-bottom: 1px solid transparent; }
  .app-shell .job.selected, .app-shell .job.selected:hover { border-color: color-mix(in srgb, var(--accent-brand) 55%, transparent); background: var(--accent-brand-soft); }
  .app-shell .job-ico { width: 42px; height: 42px; border-radius: 14px; }
  .app-shell .job-line { flex-direction: column; align-items: flex-start; gap: 6px; }
  .app-shell .job-name { display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; max-width: 100%; white-space: normal; overflow: hidden; overflow-wrap: anywhere; font-size: 15px; line-height: 1.3; }
  .app-shell .job-meta { gap: 3px 12px; margin-top: 6px; font-size: 12.5px; }
  .app-shell .job .progress { height: 6px; margin-top: 10px; border-radius: 3px; }
  .app-shell .job-time { display: none; }
  .app-shell .job-actions { opacity: 1; visibility: visible; gap: 6px; align-self: start; }
  .app-shell .job-actions .icon-btn { width: 38px; height: 38px; min-width: 38px; min-height: 38px; border-radius: 50%; background: var(--m-circle); }
  .app-shell .job-actions [data-inspect] { display: none; }
  .app-shell .selecting .job { grid-template-columns: 24px 42px minmax(0, 1fr); }
  .app-shell .selecting .job-actions { display: none; }
  .app-shell .job-check input { width: 22px; height: 22px; accent-color: var(--accent-toggle, #2F7CF6); }
  .app-shell .pager { justify-content: center; gap: 12px; margin-top: 14px; }
  .app-shell .pager-btn { width: var(--m-ctl); height: var(--m-ctl); border-radius: 50%; }

  /* ---------- Settings Mobile Overrides (Claude Stacked Cards + Curved Top Scroll) ---------- */
  body[data-page="settings"] .set-shell { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  body[data-page="settings"] .set-pane { border-radius: 22px 22px 0 0; overflow: hidden; }
  body[data-page="settings"] .set-rows { padding: 0 16px; border-radius: 20px; border: 0; background: var(--bg-surface); }
  body[data-page="settings"] .row { flex-direction: column; align-items: stretch; gap: 10px; padding: 14px 0; }
  body[data-page="settings"] .row:has(.sw) { flex-direction: row; align-items: center; justify-content: space-between; gap: 14px; }
  body[data-page="settings"] .row:has(.sw) .row-ctl { width: auto; flex: none; }
  body[data-page="settings"] .row-ctl, body[data-page="settings"] .row-ctl.fill { width: 100%; max-width: none; justify-content: flex-start; flex-wrap: wrap; }
  body[data-page="settings"] .dl-folder-actions { display: grid; grid-template-columns: 1fr 1fr; width: 100%; }
  body[data-page="settings"] .dl-folder-actions .btn { width: 100%; justify-content: center; }
  body[data-page="settings"] .src-form-grid { grid-template-columns: minmax(0, 1fr); gap: 10px; }
  body[data-page="settings"] .src-add-btn { width: 100%; justify-content: center; }
  body[data-page="settings"] .upd-actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); width: 100%; }
  body[data-page="settings"] .upd-actions .btn { width: 100%; justify-content: center; }
  body[data-page="settings"] .cookie-actions { display: grid; grid-template-columns: 1fr 1fr; width: 100%; }
  body[data-page="settings"] .cookie-actions .btn { width: 100%; justify-content: center; }

  /* ---------- Upload Sheet ---------- */
  .form-row-2 { grid-template-columns: minmax(0, 1fr); gap: 12px; }
  .form-foot { flex-direction: column; align-items: stretch; }
  .form-foot .btn { width: 100%; justify-content: center; }

  /* ---------- Toasts & Modals ---------- */
  body .modal-card { border-radius: 26px 26px 0 0; background: var(--bg-sheet, #161616); }
  body .modal-actions { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  body .modal-actions .btn { width: 100%; }
  body[data-page="dashboard"] .toast-container, body[data-page="upload"] .toast-container, body[data-page="history"] .toast-container, body[data-page="settings"] .toast-container { bottom: calc(var(--m-dock-total) + 12px); }
}
@media (prefers-reduced-motion: reduce) {
  .app-shell .composer, .app-shell .sheet-scrim, .app-shell .job { animation: none; transition: none; }
}
"""
