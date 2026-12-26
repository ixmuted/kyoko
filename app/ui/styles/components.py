UI_CSS_COMPONENTS = r"""
@keyframes kFade { from { opacity: 0; } to { opacity: 1; } }
@keyframes kPop { from { opacity: 0; transform: translateY(8px) scale(0.98); } to { opacity: 1; transform: none; } }
@keyframes kToast { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: none; } }
@keyframes kShimmer { from { background-position: 200% 0; } to { background-position: -200% 0; } }
@keyframes kSlide { from { transform: translateX(-120%); } to { transform: translateX(380%); } }
@keyframes kIndet { from { transform: translateX(-100%); } to { transform: translateX(300%); } }

/* ============================ App shell ============================ */
.app-shell { display: grid; grid-template-columns: var(--sb-w) minmax(0, 1fr); height: 100vh; height: 100dvh; transition: grid-template-columns 220ms var(--ease); }
.app-shell[data-sidebar="collapsed"] { grid-template-columns: var(--sb-w-collapsed) minmax(0, 1fr); }
.app-main { min-width: 0; height: 100%; overflow-y: auto; overflow-x: hidden; position: relative; scroll-behavior: smooth; }
.page { width: 100%; max-width: 1080px; margin: 0 auto; padding: 44px 36px 104px; }
.page.wide { max-width: 1240px; }
.page.narrow { max-width: 640px; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }
.page-head-text { min-width: 0; }
.page-title { font-family: var(--font-display); font-size: 32px; font-weight: 500; line-height: 1.15; letter-spacing: -0.02em; color: var(--ink-primary); }
.page-sub { margin-top: 6px; font-size: 14px; color: var(--ink-muted); }
.page-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.mobile-bar,
.mobile-dock,
.sb-more,
.sb-fab,
.sb-recent-filter-btn,
.sheet-head,
.sheet-hint,
.mb-only,
.set-nav-chev,
.set-mobile-back,
.set-legal-group,
.sheet-scrim,
.info-top,
.hist-mobile-search-wrap,
.m-collapsing-hero { display: none; }
.custom-sources-card, .categories-card { display: contents; }
.scrim { display: none; }

/* ============================ Sidebar ============================ */
.sidebar { position: relative; z-index: 20; display: flex; flex-direction: column; height: 100%; min-height: 0; padding: 12px 10px 10px; background: var(--bg-sidebar); border-right: 1px solid var(--border-hairline); overflow: hidden; }
.sb-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; height: 44px; padding: 0 2px 0 8px; margin-bottom: 8px; }
.sb-brand { display: inline-flex; align-items: center; gap: 10px; min-width: 0; text-decoration: none; color: var(--ink-primary); }
.brand-avatar { width: 26px; height: 26px; border-radius: 8px; object-fit: cover; flex: none; }
.sb-wordmark { font-family: var(--font-display); font-size: 22px; font-weight: 500; letter-spacing: -0.015em; line-height: 1; }
.sb-toggle { flex: none; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; flex: none; }
.sb-item {
  display: flex; align-items: center; gap: 11px; width: 100%; height: 36px; padding: 0 10px; border: 0; border-radius: var(--rad-md); background: transparent;
  color: var(--ink-secondary); font-size: 14px; font-weight: 450; text-align: left; text-decoration: none; cursor: pointer; transition: background-color 130ms var(--ease), color 130ms var(--ease);
}
.sb-item:hover { background: var(--hover); color: var(--ink-primary); }
.sb-item.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.sb-item.active .ico { color: var(--accent-brand-ink); }
.sb-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sb-count { flex: none; min-width: 20px; height: 20px; padding: 0 6px; border-radius: var(--rad-pill); background: var(--accent-brand-soft); color: var(--accent-brand-ink); font-size: 11.5px; font-weight: 600; line-height: 20px; text-align: center; font-variant-numeric: tabular-nums; }
.sb-cta { margin-bottom: 8px; flex: none; }
.sb-item-primary {
  height: 40px; padding: 0 10px 0 6px; border: 1px solid var(--border-subtle); background: var(--bg-surface); color: var(--ink-primary); font-weight: 500; border-radius: var(--rad-lg);
}
.sb-item-primary:hover { background: var(--bg-surface-2); border-color: var(--border-medium); }
.sb-item-primary .sb-plus { display: grid; place-items: center; width: 26px; height: 26px; flex: none; border-radius: 50%; background: var(--btn-primary-bg); color: #fff; }
.sb-section { display: flex; flex-direction: column; flex: 1; min-height: 60px; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border-hairline); overflow: hidden; }
.sb-section-head { display: flex; align-items: center; justify-content: space-between; flex: none; padding: 0 10px 6px; font-size: 12px; font-weight: 500; color: var(--ink-muted); }
.sb-recents-search { display: flex; align-items: center; flex: none; gap: 7px; height: 30px; margin: 0 4px 8px; padding: 0 9px; border: 1px solid var(--border-hairline); border-radius: var(--rad-sm); background: var(--bg-surface); color: var(--ink-muted); transition: border-color 120ms; }
.sb-recents-search:focus-within { border-color: var(--border-strong); color: var(--ink-primary); }
.sb-recents-search input { width: 100%; min-width: 0; border: 0; background: transparent; color: var(--ink-primary); font-size: 12.5px; outline: none; }
.sb-recents-search input::placeholder { color: var(--ink-muted); }
.sb-recents-search .search-clear-btn[hidden] { display: none; }
.sb-recents { flex: 1; min-height: 0; margin: 0; padding: 0; list-style: none; overflow-y: auto; scrollbar-width: thin; }
.sb-view-all { display: flex; align-items: center; justify-content: space-between; flex: none; padding: 7px 10px 2px; font-size: 12.5px; font-weight: 500; color: var(--ink-muted); text-decoration: none; transition: color 120ms; }
.sb-view-all[hidden] { display: none; }
.sb-view-all:hover { color: var(--ink-primary); }
.sb-kbd { flex: none; margin-left: auto; padding: 1px 5px; border: 1px solid var(--border-subtle); border-radius: 5px; background: var(--bg-surface-1); font-family: var(--font-mono); font-size: 10.5px; line-height: 1.3; color: var(--ink-muted); opacity: 0; transition: opacity 130ms var(--ease); pointer-events: none; }
@media (hover: hover) and (pointer: fine) { .sb-item:hover .sb-kbd, .sb-item:focus-visible .sb-kbd { opacity: 0.9; } }
.app-shell[data-sidebar="collapsed"] .sb-kbd { display: none; }
.k-tip { position: fixed; z-index: 600; display: inline-flex; align-items: center; gap: 8px; padding: 6px 10px; border: 1px solid var(--border-medium); border-radius: 9px; background: var(--bg-surface); color: var(--ink-primary); font-size: 12px; font-weight: 500; line-height: 1.2; box-shadow: 0 8px 24px rgba(0,0,0,0.34); pointer-events: none; opacity: 0; transform: translateY(2px); transition: opacity 110ms var(--ease), transform 110ms var(--ease); white-space: nowrap; }
.k-tip.open { opacity: 1; transform: none; }
.k-tip-kbd { padding: 1px 5px; border: 1px solid var(--border-subtle); border-radius: 4px; background: var(--bg-surface-2); font-family: var(--font-mono); font-size: 10.5px; font-weight: 500; color: var(--ink-secondary); }
.sb-recent-item { display: flex; align-items: center; gap: 10px; width: 100%; height: 32px; padding: 0 10px; border: 0; border-radius: var(--rad-sm); background: transparent; color: var(--ink-secondary); font-size: 13.5px; text-align: left; cursor: pointer; transition: background-color 120ms, color 120ms; }
.sb-recent-item:hover { background: var(--hover); color: var(--ink-primary); }
.sb-recent-bullet { width: 5px; height: 5px; flex: none; border-radius: 50%; background: var(--ink-primary); opacity: 0.78; }
.sb-recent-item:hover .sb-recent-bullet { opacity: 1; }
.sb-recent-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sb-recent-empty { padding: 6px 10px; font-size: 13px; color: var(--ink-muted); }
.sb-foot { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border-hairline); }
.sb-status-pill { display: flex; align-items: center; gap: 9px; flex: 1; min-width: 0; height: 40px; padding: 0 10px; border-radius: var(--rad-md); color: var(--ink-secondary); text-decoration: none; transition: background-color 130ms; }
.sb-status-pill:hover { background: var(--hover); color: var(--ink-primary); }
.sb-conn-ico { display: inline-flex; align-items: center; justify-content: center; flex: none; color: var(--status-ok); transition: color 150ms; }
.sb-conn-ico[data-state="active"] { color: var(--accent-brand); }
.sb-conn-ico[data-state="warn"] { color: var(--status-warn); }
.sb-conn-ico[data-state="err"] { color: var(--status-danger); }
.sb-status-text { min-width: 0; display: flex; flex-direction: column; line-height: 1.25; font-size: 13px; }
.sb-status-text small { font-size: 11.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }
.sb-foot-actions { display: flex; align-items: center; flex: none; }
.link-btn { padding: 0; border: 0; background: none; font: inherit; color: var(--ink-secondary); cursor: pointer; }
.link-btn:hover { color: var(--ink-primary); text-decoration: underline; }

@keyframes kPageIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
@keyframes kyPageSwap { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: none; } }
.page, .home > section { animation: kPageIn 240ms var(--ease) both; }
.ky-page-swap { animation: kyPageSwap 200ms var(--ease) both; }
.btn, .icon-btn, .sb-item, .set-nav-btn, .seg-btn, .insp-tab { transition: background-color 180ms var(--ease), border-color 180ms var(--ease), color 180ms var(--ease), opacity 180ms var(--ease), box-shadow 180ms var(--ease); }
.btn:active:not(:disabled), .icon-btn:active:not(:disabled) { opacity: 0.88; }
html[data-no-anim="1"] .app-shell, html[data-no-anim="1"] .sidebar, html[data-no-anim="1"] .page { transition: none !important; animation: none !important; }
@media (prefers-reduced-motion: reduce) { .page, .home > section, .modal-card, .drawer { animation: none !important; transition: none !important; } }
@media (min-width: 900px) {
  html[data-sb-init="collapsed"] .app-shell { grid-template-columns: var(--sb-w-collapsed) minmax(0, 1fr); }
  html[data-sb-init="collapsed"] .sidebar .sb-wordmark, html[data-sb-init="collapsed"] .sidebar .sb-brand,
  html[data-sb-init="collapsed"] .sb-label, html[data-sb-init="collapsed"] .sb-count,
  html[data-sb-init="collapsed"] .sb-section, html[data-sb-init="collapsed"] .sb-status-text,
  html[data-sb-init="collapsed"] .sb-foot-actions, html[data-sb-init="collapsed"] .sb-kbd { display: none; }
  html[data-sb-init="collapsed"] .sb-head, html[data-sb-init="collapsed"] .sb-foot { justify-content: center; padding: 0; }
  html[data-sb-init="collapsed"] .sb-item, html[data-sb-init="collapsed"] .sb-status-pill { justify-content: center; padding: 0; }
  html[data-sb-init="collapsed"] .sb-item-primary { background: transparent; border-color: transparent; }
  .app-shell[data-sidebar="collapsed"] .sb-wordmark,
  .app-shell[data-sidebar="collapsed"] .sb-brand,
  .app-shell[data-sidebar="collapsed"] .sb-label,
  .app-shell[data-sidebar="collapsed"] .sb-count,
  .app-shell[data-sidebar="collapsed"] .sb-section,
  .app-shell[data-sidebar="collapsed"] .sb-status-text,
  .app-shell[data-sidebar="collapsed"] .sb-foot-actions { display: none; }
  .app-shell[data-sidebar="collapsed"] .sb-head { justify-content: center; padding: 0; }
  .app-shell[data-sidebar="collapsed"] .sb-item,
  .app-shell[data-sidebar="collapsed"] .sb-status-pill { justify-content: center; padding: 0; }
  .app-shell[data-sidebar="collapsed"] .sb-item-primary { background: transparent; border-color: transparent; }
  .app-shell[data-sidebar="collapsed"] .sb-foot { justify-content: center; }
}

@media (max-width: 899px) {
  .app-shell, .app-shell[data-sidebar="collapsed"] { grid-template-columns: minmax(0, 1fr); }
  .sidebar, .scrim { display: none !important; }
  .sb-toggle { display: none; }
  .mobile-bar { display: flex; align-items: center; justify-content: space-between; gap: 8px; position: sticky; top: 0; z-index: 40; height: 54px; padding: 0 10px; background: color-mix(in srgb, var(--bg-canvas) 90%, transparent); -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); border-bottom: 1px solid var(--border-hairline); }
  .mobile-bar .sb-brand { gap: 8px; }
  .page { padding: 24px 16px 96px; }
  .page-title { font-size: 28px; }
}

/* ============================ Popover menus ============================ */
.popover-surface, .menu-pop {
  position: fixed; z-index: 400; min-width: 200px; max-width: 320px; padding: 6px; border-radius: var(--rad-lg); background: var(--bg-surface); box-shadow: var(--shadow-popover);
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px); transform-origin: top right; transition: opacity 180ms var(--ease), transform 180ms var(--ease), visibility 0s linear 180ms;
}
.menu-pop.active, .popover-surface[data-open="true"] { opacity: 1; visibility: visible; pointer-events: auto; transform: none; transition: opacity 180ms var(--ease), transform 180ms var(--ease), visibility 0s linear 0s; }
.menu-item { display: flex; align-items: center; gap: 10px; width: 100%; height: 34px; padding: 0 10px; border: 0; border-radius: var(--rad-sm); background: transparent; color: var(--ink-secondary); font-size: 13.5px; text-align: left; cursor: pointer; transition: background-color 140ms var(--ease), color 140ms var(--ease); }
.menu-item:hover, .menu-item:focus-visible { background: var(--hover); color: var(--ink-primary); outline: 0; }
.menu-item.danger { color: var(--status-danger); }
.menu-item.danger:hover { background: var(--status-danger-soft); }
.menu-item:disabled, .menu-item.is-disabled { opacity: 0.42; pointer-events: none; cursor: default; }
.menu-sep { height: 1px; margin: 5px 4px; background: var(--border-hairline); }

/* ============================ Custom dropdown (replaces native select) ============================ */
.kdd { position: relative; display: inline-block; min-width: 150px; max-width: 100%; vertical-align: middle; }
.kdd.block { display: block; width: 100%; }
.kdd-native { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.kdd-trigger {
  display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; height: 38px; padding: 0 10px 0 12px; border: 1px solid var(--border-medium); border-radius: var(--rad-md);
  background: var(--bg-surface-1); color: var(--ink-primary); font-size: 13.5px; text-align: left; cursor: pointer; transition: border-color 160ms var(--ease), background-color 160ms var(--ease), box-shadow 160ms var(--ease);
}
.kdd-trigger:hover { border-color: var(--border-strong); }
.kdd.open .kdd-trigger { border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-ring); }
.kdd.sm .kdd-trigger { height: 32px; border-radius: var(--rad-sm); font-size: 12.5px; }
.kdd-trigger:disabled { opacity: 0.5; cursor: not-allowed; }
.kdd-label { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kdd-label.ph { color: var(--ink-muted); }
.kdd-chev { display: inline-flex; color: var(--ink-muted); transition: transform 200ms var(--ease); }
.kdd.open .kdd-chev { transform: rotate(180deg); }
.kdd-pop { position: fixed; z-index: 480; max-height: 300px; overflow: auto; padding: 6px; border-radius: var(--rad-lg); background: var(--bg-surface); box-shadow: var(--shadow-popover); opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px); transition: opacity 180ms var(--ease), transform 180ms var(--ease), visibility 0s linear 180ms; }
.kdd-pop.active { opacity: 1; visibility: visible; pointer-events: auto; transform: none; transition: opacity 180ms var(--ease), transform 180ms var(--ease), visibility 0s linear 0s; }
.kdd-opt { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 10px; border-radius: var(--rad-sm); color: var(--ink-secondary); font-size: 13.5px; cursor: pointer; transition: background-color 140ms var(--ease), color 140ms var(--ease); }
.kdd-opt:hover, .kdd-opt.kb { background: var(--hover); color: var(--ink-primary); }
.kdd-opt.selected { color: var(--ink-primary); font-weight: 500; }
.kdd-opt .ck { display: inline-flex; opacity: 0; color: var(--accent-brand-ink); }
.kdd-opt.selected .ck { opacity: 1; }
.kdd-opt[aria-disabled="true"] { opacity: 0.4; pointer-events: none; }

/* ============================ Dialogs ============================ */
.modal-backdrop { position: fixed; inset: 0; z-index: 450; display: grid; place-items: center; padding: 20px; background: var(--bg-scrim); -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); animation: kFade 200ms var(--ease); }
.modal-card { display: flex; flex-direction: column; width: min(500px, calc(100vw - 32px)); max-height: calc(100vh - 40px); overflow: hidden; padding: 24px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); box-shadow: var(--shadow-modal); animation: kPop 240ms var(--ease); }
.modal-card.lg { width: min(640px, calc(100vw - 32px)); }
.modal-card.flush-head { padding: 0; }
.modal-head-bar { flex: none; min-width: 0; display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 15px 14px 14px 22px; border-bottom: 1px solid var(--border-hairline); }
.modal-head-bar .modal-title { flex: 1; min-width: 0; margin: 0; font-size: 18.5px; line-height: 1.3; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.modal-head-bar [data-dlg-close] { flex: none; }
.modal-inner { flex: 1; min-height: 0; min-width: 0; overflow-y: auto; overflow-x: hidden; padding: 16px 22px 22px; scrollbar-width: thin; }
.modal-title { margin: 0 0 6px; min-width: 0; font-family: var(--font-display); font-size: 22px; font-weight: 500; line-height: 1.25; letter-spacing: -0.01em; overflow-wrap: anywhere; }
.modal-text { margin: 0 0 12px; font-size: 14px; line-height: 1.55; color: var(--ink-secondary); overflow-wrap: anywhere; }
.modal-body { margin: 0; min-width: 0; display: flex; flex-direction: column; gap: 12px; }
.modal-card:not(.flush-head) .modal-body { flex: 1; min-height: 0; margin-top: 14px; overflow-y: auto; overflow-x: hidden; scrollbar-width: thin; }
.modal-actions { flex: none; display: flex; justify-content: flex-end; gap: 8px; margin-top: 20px; }
.modal-inner::-webkit-scrollbar, .modal-body::-webkit-scrollbar, .drawer-body::-webkit-scrollbar, .ky-sheet-body::-webkit-scrollbar, .pal-list::-webkit-scrollbar { width: 6px; height: 6px; }
.modal-inner::-webkit-scrollbar-track, .modal-body::-webkit-scrollbar-track, .drawer-body::-webkit-scrollbar-track, .ky-sheet-body::-webkit-scrollbar-track, .pal-list::-webkit-scrollbar-track { background: transparent; }
.modal-inner::-webkit-scrollbar-thumb, .modal-body::-webkit-scrollbar-thumb, .drawer-body::-webkit-scrollbar-thumb, .ky-sheet-body::-webkit-scrollbar-thumb, .pal-list::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 999px; }

/* ============================ Toasts ============================ */
.toast-container { position: fixed; right: 20px; bottom: 20px; z-index: 600; display: flex; flex-direction: column; align-items: flex-end; gap: 8px; pointer-events: none; }
.toast { pointer-events: auto; display: flex; align-items: center; gap: 10px; min-width: 240px; max-width: 400px; padding: 10px 8px 10px 14px; border-radius: var(--rad-lg); background: var(--ink-primary); color: var(--bg-canvas); box-shadow: var(--shadow-md); font-size: 13.5px; animation: kToast 220ms var(--ease); transition: opacity 200ms var(--ease), transform 200ms var(--ease); }
.toast.leaving { opacity: 0; transform: translateY(6px); }
.toast-icon { display: inline-flex; flex: none; }
.toast.success .toast-icon { color: #3FA878; }
.toast.error .toast-icon { color: #E5604F; }
.toast-text { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.toast-close { display: inline-grid; place-items: center; flex: none; width: 24px; height: 24px; border: 0; border-radius: 6px; background: transparent; color: inherit; opacity: 0.6; cursor: pointer; }
.toast-close:hover { opacity: 1; background: rgba(127, 127, 127, 0.2); }
@media (max-width: 640px) { .toast-container { left: 12px; right: 12px; bottom: 12px; align-items: stretch; } .toast { max-width: none; } }

/* ============================ Drawers ============================ */
.drawer-bg { position: fixed; inset: 0; z-index: 300; background: var(--bg-scrim); opacity: 0; visibility: hidden; transition: opacity 240ms var(--ease), visibility 0s linear 240ms; }
.drawer-bg.open, .drawer-bg[data-open="true"] { opacity: 1; visibility: visible; transition: opacity 240ms var(--ease), visibility 0s linear 0s; }
.drawer { position: fixed; top: 0; right: 0; bottom: 0; z-index: 310; display: flex; flex-direction: column; width: min(480px, 100vw); background: var(--bg-canvas); border-left: 1px solid var(--border-subtle); box-shadow: var(--shadow-drawer); transform: translateX(102%); visibility: hidden; transition: transform 280ms var(--ease), visibility 0s linear 280ms; }
.drawer.open, .drawer[data-open="true"] { transform: none; visibility: visible; transition: transform 280ms var(--ease), visibility 0s linear 0s; }
.drawer-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 14px 14px 20px; border-bottom: 1px solid var(--border-hairline); }
.drawer-title { min-width: 0; font-family: var(--font-display); font-size: 22px; font-weight: 500; letter-spacing: -0.01em; }
.drawer-title span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.drawer-body { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; padding: 16px 20px 24px; }
.sr-top { display: flex; flex-direction: column; gap: 12px; padding: 16px 20px 0; }
.sr-top .drawer-head { padding: 0; border: 0; }
.sr-filters { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; align-items: stretch; }
.sr-filters > select, .sr-filters > .kdd, .sr-filters > .ky-sel, .sr-filters > .sr-tool-btn { width: 100% !important; min-width: 0; height: 34px; box-sizing: border-box; }
.sr-filters .kdd-label.ph { color: var(--ink-primary); }
.kdd.hidden, .sr-filters .kdd.hidden, .sr-filters .hidden { display: none !important; }
.sr-filters .ky-sel-btn { width: 100%; height: 34px; }
.ws-upd-banner { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px 10px 14px; margin-bottom: 14px; border-radius: var(--rad-md); background: color-mix(in srgb, var(--accent-brand) 10%, var(--bg-surface-1)); border: 1px solid color-mix(in srgb, var(--accent-brand) 30%, var(--border-subtle)); font-size: 13px; color: var(--ink-primary); animation: kToast 220ms var(--ease); }
.ws-upd-banner.hidden { display: none !important; }
.ws-upd-l { display: flex; align-items: center; gap: 10px; min-width: 0; }
.ws-upd-svg { flex: none; width: 28px; height: 28px; border-radius: 8px; display: inline-grid; place-items: center; background: color-mix(in srgb, var(--accent-brand) 16%, transparent); color: var(--accent-brand); }
.ws-upd-copy { min-width: 0; display: flex; flex-direction: column; gap: 1px; }
.ws-upd-title { font-weight: 600; font-size: 13px; line-height: 1.25; color: var(--ink-primary); }
.ws-upd-sub { font-size: 12px; color: var(--ink-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.ws-upd-acts { display: flex; align-items: center; gap: 6px; flex: none; }
@media (max-width: 640px) { .ws-upd-banner { flex-wrap: wrap; } .ws-upd-sub { white-space: normal; } .ws-upd-acts { width: 100%; justify-content: flex-end; } }
.sr-tool-btn { display: inline-flex; align-items: center; justify-content: center; gap: 7px; width: 100%; min-width: 0; height: 34px; padding: 0 12px; border: 1px solid var(--border-medium); border-radius: var(--rad-md); background: var(--bg-surface-1); color: var(--ink-primary); font-family: inherit; font-size: 12.5px; font-weight: 500; line-height: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; cursor: pointer; transition: background-color 150ms var(--ease), border-color 150ms var(--ease), color 150ms var(--ease); }
.sr-tool-btn .ico { flex: none; opacity: 0.85; }
.sr-tool-btn:hover { background: var(--hover); border-color: var(--border-strong); color: var(--ink-primary); }
.sr-tool-btn:focus-visible { outline: none; border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-soft); }
.sr-tool-btn.active { border-color: color-mix(in srgb, var(--accent-brand) 55%, var(--border-subtle)); background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.sr-tool-btn.active .ico { opacity: 1; }
.sr-status-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 7px 11px; margin-bottom: 10px; border: 1px solid var(--border-hairline); border-radius: var(--rad-md); background: var(--bg-surface-1); font-size: 12px; color: var(--ink-muted); }
.sr-status-left { display: flex; align-items: center; gap: 7px; min-width: 0; }
.sr-status-dot { width: 6px; height: 6px; border-radius: 50%; flex: none; background: var(--status-ok); }
.sr-status-dot.is-cached { background: var(--accent-brand); }
.sr-status-dot.is-busy { background: var(--ink-muted); animation: kPulse 1.1s ease-in-out infinite; }
.sr-status-text { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: var(--ink-secondary); font-weight: 500; }
.sr-status-right { display: inline-flex; align-items: center; gap: 6px; flex: none; }
.sr-cache-pill { display: inline-flex; align-items: center; height: 22px; padding: 0 8px; border-radius: var(--rad-pill); background: var(--bg-surface-2); color: var(--ink-muted); font-size: 11px; font-weight: 500; white-space: nowrap; }
.sr-refresh-btn { display: inline-flex; align-items: center; gap: 5px; height: 24px; padding: 0 9px; border: 1px solid var(--border-subtle); border-radius: var(--rad-sm); background: var(--bg-surface); color: var(--ink-secondary); font-family: inherit; font-size: 11.5px; font-weight: 500; cursor: pointer; transition: background-color 140ms var(--ease), border-color 140ms var(--ease), color 140ms var(--ease); }
.sr-refresh-btn:hover { background: var(--hover); border-color: var(--border-strong); color: var(--ink-primary); }
.sr-refresh-btn .sr-refresh-ico { transition: transform 240ms var(--ease); }
.sr-refresh-btn:hover .sr-refresh-ico { transform: rotate(90deg); }
@keyframes kSrSpin { to { transform: rotate(360deg); } }
.sr-refresh-btn.is-spinning .sr-refresh-ico { animation: kSrSpin 720ms linear infinite; }
.sr-foot { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 12px; border-top: 1px solid var(--border-hairline); }
.sr-item { padding: 12px 0; border-bottom: 1px solid var(--border-hairline); }
.sr-row { display: flex; align-items: center; gap: 12px; min-width: 0; }
.sr-row > :first-child { flex: 1; min-width: 0; }
.sr-title { font-size: 14px; font-weight: 500; line-height: 1.35; overflow-wrap: anywhere; }
.sr-meta { margin-top: 3px; font-size: 12.5px; color: var(--ink-muted); }
.sr-acts { display: flex; align-items: center; gap: 6px; flex: none; }
.sr-acts .btn.is-adding { opacity: 0.85; cursor: progress; }
.sr-acts .btn.is-adding .sr-add-spin { width: 13px; height: 13px; border: 2px solid currentColor; border-right-color: transparent; border-radius: 50%; display: inline-block; animation: kSrSpin 680ms linear infinite; }
.sr-acts .btn.is-added { transition: background-color 180ms var(--ease), color 180ms var(--ease), border-color 180ms var(--ease); }
.shist-wrap { display: flex; flex-direction: column; gap: 8px; }
.shist-head { display: flex; align-items: center; justify-content: space-between; }
.shist-label { font-size: 12px; font-weight: 500; color: var(--ink-muted); }
.shist-clear-all { padding: 0; border: 0; background: none; font-size: 12px; color: var(--ink-muted); cursor: pointer; }
.shist-clear-all:hover { color: var(--ink-primary); text-decoration: underline; }
.shist-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.shist-chip { display: inline-flex; align-items: center; height: 28px; border: 1px solid var(--border-subtle); border-radius: var(--rad-pill); background: var(--bg-surface-1); transition: opacity 110ms, transform 110ms; }
.shist-query { max-width: 200px; height: 100%; padding: 0 4px 0 11px; border: 0; background: none; font-size: 12.5px; color: var(--ink-secondary); cursor: pointer; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.shist-query:hover { color: var(--ink-primary); }
.shist-del { display: inline-grid; place-items: center; width: 22px; height: 22px; margin-right: 3px; border: 0; border-radius: 50%; background: none; color: var(--ink-muted); cursor: pointer; }
.shist-del:hover { background: var(--hover); color: var(--ink-primary); }
@keyframes kySkelReveal { from { opacity: 0; } to { opacity: 1; } }
.sr-skel { display: flex; flex-direction: column; gap: 14px; }
.sr-skel-delayed { opacity: 0; animation: kySkelReveal 120ms ease 180ms forwards; }
.sr-skel-card { display: flex; flex-direction: column; gap: 8px; padding: 12px 0; }
.sr-skel-bar { height: 12px; border-radius: 6px; background: linear-gradient(90deg, var(--bg-surface-2), var(--bg-surface-3), var(--bg-surface-2)); background-size: 200% 100%; animation: kShimmer 1.5s linear infinite; }

.insp-tabs { display: flex; gap: 2px; padding: 3px; margin-bottom: 16px; border-radius: var(--rad-md); background: var(--bg-surface-2); }
.insp-tab { flex: 1; height: 30px; padding: 0 8px; border: 0; border-radius: var(--rad-sm); background: transparent; color: var(--ink-muted); font-size: 12.5px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.insp-tab:hover { color: var(--ink-primary); }
.insp-tab.active { background: var(--bg-surface); color: var(--ink-primary); box-shadow: var(--shadow-sm); }
.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 16px; min-width: 0; padding: 11px 0; border-bottom: 1px solid var(--border-hairline); font-size: 13.5px; }
.insp-row > span:first-child { color: var(--ink-muted); flex: none; }
.insp-row > :last-child { min-width: 0; max-width: 68%; text-align: right; overflow-wrap: anywhere; word-break: break-word; }
.insp-finding { display: flex; flex-direction: column; gap: 4px; padding: 10px 12px; border-radius: var(--rad-md); background: var(--bg-surface-1); border: 1px solid var(--border-hairline); min-width: 0; }
.insp-finding-file { font-family: var(--font-mono); font-size: 12px; color: var(--ink-primary); overflow-wrap: anywhere; word-break: break-word; line-height: 1.45; }
.insp-finding-reason { font-size: 12.5px; color: var(--status-err, var(--ink-secondary)); overflow-wrap: anywhere; line-height: 1.4; }
.insp-file { display: flex; align-items: center; gap: 10px; padding: 8px 4px; border-radius: var(--rad-sm); font-size: 13px; cursor: pointer; }
.insp-file:hover { background: var(--hover); }
.insp-file .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.insp-file .sz { flex: none; font-family: var(--font-mono); font-size: 12px; color: var(--ink-muted); }
.insp-pane { animation: kPaneIn 200ms cubic-bezier(0.22, 1, 0.36, 1); }
.insp-row > .insp-val-wrap { flex: 1; min-width: 0; display: flex; align-items: center; justify-content: flex-end; gap: 6px; }
.insp-val-trunc { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 12px; }
.insp-btn-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; margin-top: 16px; }
.insp-btn-grid .btn { width: 100%; height: 42px; font-size: 13.5px; justify-content: center; }
.insp-files-bar { display: flex; flex-wrap: wrap; gap: 8px; padding-top: 12px; margin-top: 8px; border-top: 1px solid var(--border-hairline); }
.insp-files-bar .btn { flex: 1 1 0; min-width: 92px; height: 40px; font-size: 13.5px; justify-content: center; }
@media (hover: none) and (pointer: coarse), (max-width: 899px) { .sb-kbd, kbd, .k-tip, .pal-foot { display: none !important; } }
.insp-act-card { display: flex; flex-direction: column; gap: 6px; padding: 14px; border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface); }
.insp-act-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; margin-top: 6px; }
.insp-act-grid.single { grid-template-columns: minmax(0, 1fr); }
.insp-act-grid .btn { width: 100%; height: 40px; font-size: 13.5px; justify-content: center; }
.sr-custom-card { display: flex; flex-direction: column; gap: 10px; padding: 12px 14px; border: 1px solid var(--border-medium); border-radius: var(--rad-lg); background: var(--bg-surface); box-shadow: var(--shadow-sm); animation: kPaneIn 180ms cubic-bezier(0.22, 1, 0.36, 1); }
.sr-custom-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.sr-custom-title { display: inline-flex; align-items: center; gap: 6px; font-size: 13px; font-weight: 600; color: var(--ink-primary); }
.sr-custom-hint { font-size: 11.5px; color: var(--ink-muted); }
.sr-custom-row { display: flex; align-items: center; gap: 8px; }
.sr-custom-row .input { flex: 1; min-width: 0; height: 36px; font-size: 12.5px; }
.sr-custom-row .btn { height: 36px; flex: none; padding: 0 14px; }
.sr-custom-foot { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
@keyframes kPaneIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }

/* ============================ Filters, selection toolbar, lists ============================ */
.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; min-height: 46px; margin-bottom: 14px; }
.toolbar .tb-group { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; min-width: 0; }
.toolbar .search-field, .toolbar .kdd-trigger, .toolbar .tb-group[data-when="normal"] > .btn { height: 36px; }
@media (max-width: 899px) { .toolbar .search-field, .toolbar .kdd-trigger, .toolbar .tb-group[data-when="normal"] > .btn { min-height: 42px; height: 42px; } }
.toolbar [data-when="select"] { display: none; }
.toolbar.is-select { padding: 6px 8px 6px 14px; border: 1px solid color-mix(in srgb, var(--accent-brand) 35%, transparent); border-radius: var(--rad-lg); background: var(--accent-brand-soft); }
.toolbar.is-select [data-when="normal"] { display: none; }
.toolbar.is-select [data-when="select"] { display: flex; }
.sel-count { font-size: 14px; font-weight: 600; font-variant-numeric: tabular-nums; }
.utabs { display: inline-flex; gap: 2px; max-width: 100%; padding: 3px; overflow-x: auto; border-radius: var(--rad-lg); background: var(--bg-surface-2); scrollbar-width: none; }
.utabs::-webkit-scrollbar { display: none; }
.utab { display: inline-flex; align-items: center; gap: 6px; height: 30px; padding: 0 12px; border: 0; border-radius: var(--rad-md); background: transparent; color: var(--ink-secondary); font-size: 13px; font-weight: 500; white-space: nowrap; cursor: pointer; transition: background-color 130ms, color 130ms; }
.utab:hover { color: var(--ink-primary); }
.utab.active { background: var(--bg-surface); color: var(--ink-primary); box-shadow: var(--shadow-sm); }
.utab .n { font-size: 11.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }
.utab.active .n { color: var(--accent-brand-ink); }

.list-card { border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); overflow: hidden; }
.group-head { display: flex; align-items: center; gap: 6px; padding: 10px 18px 8px; border-bottom: 1px solid var(--border-hairline); background: var(--bg-surface-1); font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.group-head .group-dot { opacity: 0.65; }
.group-head .n { font-weight: 500; font-variant-numeric: tabular-nums; }
.list-card > .group-head:not(:first-child) { border-top: 1px solid var(--border-hairline); }

.progress { position: relative; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.13); overflow: hidden; }
html[data-theme="light"] .progress, html.light .progress { background: rgba(31, 30, 29, 0.13); }
.progress > span { display: block; height: 100%; border-radius: 999px; background: #FFFFFF; transition: width 360ms cubic-bezier(0.22, 1, 0.36, 1); will-change: width; }
html[data-theme="light"] .progress > span, html.light .progress > span { background: #1F1E1D; }
.progress.warn > span { background: var(--status-warn); }
.progress.bad > span { background: var(--status-danger); }
.progress.ok > span { background: var(--status-ok); }
.progress.indet > span { animation: none !important; }

.pager { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 18px 0 0; }
.pager-btn { display: inline-grid; place-items: center; width: 32px; height: 32px; border: 1px solid var(--border-subtle); border-radius: var(--rad-sm); background: var(--bg-surface); color: var(--ink-secondary); cursor: pointer; }
.pager-btn:hover:not(:disabled) { background: var(--bg-surface-2); color: var(--ink-primary); }
.pager-btn:disabled { opacity: 0.35; cursor: not-allowed; }
.pager-info { font-size: 13px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }

.panel { padding: 24px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.panel-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.panel-title { font-family: var(--font-display); font-size: 20px; font-weight: 500; }

.qr-wrap { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.qr-wrap .cluster { width: 100%; }
.qr-wrap .cluster .btn { flex: 1 1 0; min-width: 140px; justify-content: center; }
.qr-box { width: 208px; height: 208px; padding: 10px; border-radius: var(--rad-lg); background: #fff; }
.qr-box svg { width: 100%; height: 100%; }
.fp-list { max-height: 320px; overflow-y: auto; border: 1px solid var(--border-subtle); border-radius: var(--rad-md); background: var(--bg-surface-1); }
.fp-item { display: flex; align-items: center; gap: 10px; min-width: 0; padding: 9px 12px; border-bottom: 1px solid var(--border-hairline); font-size: 13.5px; color: var(--ink-secondary); cursor: pointer; }
.fp-item .grow { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.fp-item:last-child { border-bottom: 0; }
.fp-item:hover { background: var(--hover); color: var(--ink-primary); }
.fp-item.picked { background: var(--accent-brand-soft); color: var(--ink-primary); }
.fp-path-pill { flex: 1; min-width: 0; padding: 7px 10px; border-radius: var(--rad-sm); background: var(--bg-surface-2); font-family: var(--font-mono); font-size: 12px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.colab-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 10px 14px; margin-bottom: 16px; border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface); font-size: 13px; color: var(--ink-secondary); }
.colab-bar-l, .colab-bar-r { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }

@media (max-width: 899px) {
  .mobile-bar {
    height: calc(54px + env(safe-area-inset-top, 0px));
    padding: env(safe-area-inset-top, 0px) max(10px, env(safe-area-inset-right, 0px)) 0 max(10px, env(safe-area-inset-left, 0px));
  }
  .sidebar {
    padding-top: calc(12px + env(safe-area-inset-top, 0px));
    padding-bottom: calc(12px + env(safe-area-inset-bottom, 0px));
  }
  .page {
    padding: 20px max(16px, env(safe-area-inset-right, 0px)) calc(96px + env(safe-area-inset-bottom, 0px)) max(16px, env(safe-area-inset-left, 0px));
  }
}
@media (max-width: 640px) {
  .page-head { align-items: flex-start; gap: 12px; margin-bottom: 18px; }
  .page-actions { width: 100%; }
  .toolbar { gap: 8px; }
  .toolbar .tb-group { width: 100%; }
  .utabs { width: 100%; }
  .kdd-trigger { min-height: 42px; font-size: 15px; }
  .menu-item, .kdd-opt { min-height: 42px; }
  .popover-surface, .menu-pop { max-width: calc(100vw - 24px); }
  .modal-backdrop { padding: 12px 12px max(12px, env(safe-area-inset-bottom, 0px)); align-items: flex-end; }
  .modal-card, .modal-card.lg { width: 100%; max-height: 88dvh; padding: 20px; border-radius: var(--rad-xl) var(--rad-xl) var(--rad-lg) var(--rad-lg); }
  .modal-actions { flex-wrap: wrap; }
  .modal-actions .btn { flex: 1; }
  .drawer { width: 100vw; border-left: 0; padding-top: env(safe-area-inset-top, 0px); padding-bottom: env(safe-area-inset-bottom, 0px); }
  .drawer-head { padding: 14px 12px 12px 16px; }
  .drawer-body { padding: 14px 16px 24px; }
  .sr-top { padding: 14px 16px 0; }
  .insp-tabs { overflow-x: auto; scrollbar-width: none; }
  .insp-tabs::-webkit-scrollbar { display: none; }
  .insp-row { flex-direction: column; align-items: flex-start; gap: 4px; }
  .insp-row > span:last-child { text-align: left; }
  .toast-container { bottom: max(12px, env(safe-area-inset-bottom, 0px)); }
}

/* Smooth mobile motion, native touch targets, and readable mobile typography */
@media (max-width: 899px) {
  html, body { -webkit-tap-highlight-color: transparent; overscroll-behavior-y: none; }
  .btn, .icon-btn, .nav-item, .utab, .insp-tab, .mobile-bar, .sidebar, .set-nav-btn { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; }
  kbd { display: none !important; }
  input, textarea, select, .input { font-size: 16px !important; }
  .btn { min-height: 42px; font-size: 14.5px; }
  .btn.sm { min-height: 38px; padding: 0 13px; font-size: 13.5px; }
  .icon-btn { min-width: 40px; min-height: 40px; }
  .utab, .insp-tab { min-height: 36px; font-size: 13.5px; padding: 0 12px; }
  .nav-item, .set-nav-btn { min-height: 44px; font-size: 15px; }
  .stat-label, .job-meta, .sr-meta, .row-desc, .composer-hint, .shist-label, .shist-clear-all, .group-head { font-size: 13px; }
  .badge, .pill, .sb-count { font-size: 12.5px; min-height: 24px; }
  .insp-row { font-size: 14.5px; padding: 12px 0; }
  .insp-file { min-height: 44px; font-size: 14px; }
  .insp-file .sz, .insp-val-trunc { font-size: 13px; }
  .sr-title { font-size: 15px; }
  .sidebar { transition: transform 300ms cubic-bezier(0.16, 1, 0.3, 1), visibility 0s linear 300ms; }
  .drawer { transition: transform 300ms cubic-bezier(0.16, 1, 0.3, 1), visibility 0s linear 300ms; }
  .drawer-bg { transition: opacity 240ms cubic-bezier(0.16, 1, 0.3, 1), visibility 0s linear 240ms; }
  .modal-card { animation: kSheetUp 280ms cubic-bezier(0.16, 1, 0.3, 1); }
  .btn:active:not(:disabled), .icon-btn:active:not(:disabled), .nav-item:active, .utab:active, .insp-tab:active { opacity: 0.86; }
  .job { transition: background-color 180ms cubic-bezier(0.16, 1, 0.3, 1); }
}
@keyframes kSheetUp { from { opacity: 0; transform: translateY(20px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  .insp-pane, .sr-custom-card, .modal-card { animation: none !important; }
  .sidebar, .drawer, .drawer-bg, .job { transition: none !important; }
}

/* ============================================================================
   Claude-grade primitives: custom dropdown (.ky-dd), kebab popover (.ky-kebab) and bottom sheet (.ky-bottom-sheet).
   Compositor-only motion (transform and opacity), no blur effects. Controllers live in ui_mobile_js.py.
   ============================================================================ */
.ky-dd, .ky-kebab { position: relative; display: inline-flex; }
.ky-dd-trigger { display: inline-flex; align-items: center; gap: 8px; height: 40px; padding: 0 14px; border-radius: 999px; background: var(--bg-surface); border: 1px solid var(--border-hairline); color: var(--ink-primary); font: inherit; font-size: 14px; font-weight: 500; cursor: pointer; transition: background-color 140ms var(--ease-out), border-color 140ms var(--ease-out); }
.ky-dd-trigger:active { background: var(--bg-surface-2); }
.ky-dd-badge { min-width: 20px; padding: 0 6px; border-radius: 10px; background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 12px; line-height: 20px; text-align: center; font-variant-numeric: tabular-nums; }
.ky-dd-chev { display: inline-flex; color: var(--ink-secondary); }
.ky-dd-chev svg { transition: transform 200ms var(--ease-sheet-in); }
.ky-dd.is-open .ky-dd-chev svg { transform: rotate(180deg); }
.ky-dd-menu, .ky-kebab-menu { position: absolute; top: calc(100% + 8px); right: 0; z-index: 1200; min-width: 228px; max-width: min(290px, calc(100vw - 24px)); max-height: 70dvh; overflow-y: auto; padding: 8px; border-radius: 22px; background: var(--m-pop, var(--bg-surface)); border: 1px solid var(--border-subtle); box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55); transform-origin: top right; opacity: 0; transform: scale(0.92) translate3d(0, -6px, 0); pointer-events: none; visibility: hidden; transition: transform 200ms var(--ease-sheet-in), opacity 160ms var(--ease-out), visibility 0s linear 200ms; contain: layout style paint; backface-visibility: hidden; }
html[data-theme="light"] .ky-dd-menu, html[data-theme="light"] .ky-kebab-menu { background: #fff; box-shadow: 0 16px 36px rgba(0, 0, 0, 0.14); }
.ky-dd.is-left .ky-dd-menu { right: auto; left: 0; transform-origin: top left; }
.ky-dd.is-open .ky-dd-menu, .ky-kebab.is-open .ky-kebab-menu { opacity: 1; transform: scale(1) translate3d(0, 0, 0); pointer-events: auto; visibility: visible; transition: transform 200ms var(--ease-sheet-in), opacity 160ms var(--ease-out), visibility 0s linear 0s; }
.ky-menu-header { padding: 10px 14px 8px; font-size: 13px; color: var(--ink-secondary); line-height: 1.35; }
.ky-menu-sep { height: 1px; margin: 6px 8px; background: var(--border-subtle); }
.ky-dd-opt, .ky-kebab-item { width: 100%; display: flex; align-items: center; gap: 12px; padding: 11px 14px; border: 0; border-radius: 14px; background: transparent; color: var(--ink-primary); font: inherit; font-size: 15px; text-align: left; text-decoration: none; cursor: pointer; transition: background-color 120ms var(--ease-out); }
.ky-dd-opt:active, .ky-kebab-item:active { background: rgba(255, 255, 255, 0.08); }
html[data-theme="light"] .ky-dd-opt:active, html[data-theme="light"] .ky-kebab-item:active { background: rgba(20, 20, 19, 0.06); }
.ky-dd-opt.is-active, .ky-kebab-item.is-active { background: rgba(255, 255, 255, 0.06); font-weight: 600; }
.ky-item-label { flex: 1 1 auto; min-width: 0; }
.ky-dd-opt-count { margin-left: auto; color: var(--ink-muted); font-size: 13px; font-variant-numeric: tabular-nums; }
.ky-dd-check { margin-left: auto; display: inline-flex; opacity: 0; color: var(--accent-toggle); }
.ky-dd-opt .ky-dd-opt-count + .ky-dd-check { margin-left: 8px; }
.ky-dd-opt.is-active .ky-dd-check, .ky-kebab-item.is-active .ky-dd-check { opacity: 1; }
.ky-kebab-item.is-danger { color: var(--danger); }
.ky-kebab-item:disabled, .ky-kebab-item.is-disabled { opacity: 0.36; pointer-events: none; }

/* Bottom sheet (phones) / centred modal card (desktop, create-torrent only) */
.tb-group.ws-toolbar { display: none; }
.ky-seg { display: flex; gap: 6px; padding: 4px 8px 8px; }
.ky-seg-btn { flex: 1 1 0; height: 36px; border: 0; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); font: inherit; font-size: 13.5px; font-weight: 500; cursor: pointer; transition: background-color 140ms var(--ease-out), color 140ms var(--ease-out); }
.ky-seg-btn.is-active { background: var(--accent-toggle); color: #fff; }
.ky-badge-dot { position: absolute; top: 6px; right: 6px; width: 8px; height: 8px; border-radius: 50%; background: var(--accent-brand); }
.sr-kebab .ky-kebab-trigger { position: relative; }
.ky-scrim { position: fixed; inset: 0; z-index: 1100; background: rgba(0, 0, 0, 0.62); opacity: 0; pointer-events: none; transition: opacity 220ms var(--ease-out); }
.ky-scrim[data-open="true"] { opacity: 1; pointer-events: auto; }
.ky-bottom-sheet { position: fixed; z-index: 1110; display: flex; flex-direction: column; background: var(--bg-sheet, var(--bg-surface)); contain: layout style paint; backface-visibility: hidden; }
.sheet-drag-zone { display: flex; justify-content: center; align-items: center; height: 28px; flex: none; touch-action: none; cursor: grab; }
.sheet-grabber { width: 36px; height: 4px; border-radius: 2px; background: rgba(255, 255, 255, 0.22); }
html[data-theme="light"] .sheet-grabber { background: rgba(20, 20, 19, 0.2); }
.ky-sheet-head { display: flex; align-items: center; gap: 10px; flex: none; padding: 0 14px 10px; touch-action: none; }
.ky-sheet-title { flex: 1 1 auto; min-width: 0; margin: 0; text-align: center; font-size: 17px; font-weight: 600; color: var(--ink-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ky-sheet-head .icon-btn { width: 38px; height: 38px; min-width: 38px; border-radius: 50%; background: var(--bg-surface-2); }
.ky-sheet-spacer { width: 38px; height: 38px; flex: none; }
.ky-sheet-body { flex: 1 1 auto; min-height: 0; overflow-y: auto; overscroll-behavior: contain; padding: 4px 18px 20px; }
.ky-sheet-foot { flex: none; padding: 12px 18px calc(14px + var(--safe-bottom, 0px)); }
.ky-sheet-foot .btn { width: 100%; }
@media (max-width: 899px) {
  .ky-bottom-sheet, #searchDrawer.drawer { left: 0; right: 0; top: auto; bottom: 0; width: auto; height: 90dvh; max-height: 92dvh; padding: 0; border: 0; border-top: 1px solid var(--border-subtle); border-radius: 28px 28px 0 0; background: var(--bg-sheet, var(--bg-surface)); box-shadow: none; z-index: 1110; contain: layout style paint; transform: translate3d(0, 100%, 0); visibility: hidden; pointer-events: none; transition: transform var(--dur-sheet) var(--ease-sheet-in), visibility 0s linear var(--dur-sheet); }
  .ky-bottom-sheet.is-open, .ky-bottom-sheet[data-open="true"], #searchDrawer.drawer.open, #searchDrawer.drawer[data-open="true"] { transform: translate3d(0, 0, 0); visibility: visible; pointer-events: auto; transition: transform var(--dur-sheet) var(--ease-sheet-in), visibility 0s linear 0s; }
  .ky-bottom-sheet[data-dragging="true"], #searchDrawer.drawer[data-dragging="true"] { transition: none !important; }
  #searchDrawer ~ .drawer-bg, .drawer-bg { transition: opacity 220ms var(--ease-out), visibility 0s linear 220ms; }
  .drawer-bg.open, .drawer-bg[data-open="true"] { transition: opacity 220ms var(--ease-out), visibility 0s linear 0s; }
}
@media (min-width: 900px) {
  #searchDrawer .sheet-drag-zone, #searchDrawer .sr-kebab, #searchDrawer .sheet-filter-row, .tb-group.ws-toolbar, .doc-back-btn, .doc-switch, .doc-topbar-title { display: none; }
}
html.is-low-end .ky-dd-menu, html.is-low-end .ky-kebab-menu, html.is-low-end .ky-bottom-sheet { box-shadow: 0 4px 12px rgba(0, 0, 0, 0.38); }
html.is-low-end * { text-rendering: optimizeSpeed; }
@media (prefers-reduced-motion: reduce) {
  .ky-dd-menu, .ky-kebab-menu, .ky-bottom-sheet, .ky-scrim, .ky-dd-chev svg { transition-duration: 1ms !important; }
}

.ky-scrim { position: fixed; inset: 0; z-index: 1100; background: var(--bg-scrim); -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); opacity: 0; visibility: hidden; pointer-events: none; transition: opacity 180ms var(--ease), visibility 0s linear 180ms; }
.ky-scrim.is-open { opacity: 1; visibility: visible; pointer-events: auto; transition: opacity 180ms var(--ease), visibility 0s linear 0s; }
@media (max-width: 899px) { body[data-page="upload"] .page-actions { display: none; } }

.malware-flag{color:var(--bad,#dc2626);font-weight:600}
.storage-meter{height:6px;width:100%;max-width:360px;border-radius:999px;background:var(--surface2,rgba(128,128,128,.18));overflow:hidden;margin-top:8px}
.storage-meter-fill{height:100%;border-radius:999px;background:var(--accent,#d97757);transition:width .35s ease}
.storage-meter-fill.warn{background:var(--bad,#dc2626)}
"""

CSS_COMPONENTS = UI_CSS_COMPONENTS
