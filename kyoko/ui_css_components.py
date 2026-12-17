# kyoko/ui_css_components.py — App shell, sidebar, popovers, custom dropdown, dialogs, toasts,
# drawers, segmented filters, selection toolbar, list cards, progress and skeletons.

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
.page { width: 100%; max-width: 960px; margin: 0 auto; padding: 40px 32px 96px; }
.page.wide { max-width: 1120px; }
.page.narrow { max-width: 640px; }
.page-head { display: flex; align-items: flex-end; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }
.page-head-text { min-width: 0; }
.page-title { font-family: var(--font-serif); font-size: 32px; font-weight: 500; line-height: 1.15; letter-spacing: -0.02em; color: var(--ink-primary); }
.page-sub { margin-top: 6px; font-size: 14px; color: var(--ink-muted); }
.page-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.mobile-bar { display: none; }
.scrim { display: none; }

/* ============================ Sidebar ============================ */
.sidebar { position: relative; z-index: 20; display: flex; flex-direction: column; height: 100%; min-height: 0; padding: 12px 10px 10px; background: var(--bg-sidebar); border-right: 1px solid var(--border-hairline); overflow: hidden; }
.sb-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; height: 44px; padding: 0 2px 0 8px; margin-bottom: 8px; }
.sb-brand { display: inline-flex; align-items: center; gap: 10px; min-width: 0; text-decoration: none; color: var(--ink-primary); }
.brand-avatar { width: 26px; height: 26px; border-radius: 8px; object-fit: cover; flex: none; }
.sb-wordmark { font-family: var(--font-serif); font-size: 22px; font-weight: 500; letter-spacing: -0.015em; line-height: 1; }
.sb-toggle { flex: none; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; }
.sb-item {
  display: flex; align-items: center; gap: 11px; width: 100%; height: 36px; padding: 0 10px; border: 0; border-radius: var(--rad-md); background: transparent;
  color: var(--ink-secondary); font-size: 14px; font-weight: 450; text-align: left; text-decoration: none; cursor: pointer; transition: background-color 130ms var(--ease), color 130ms var(--ease);
}
.sb-item:hover { background: var(--hover); color: var(--ink-primary); }
.sb-item.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.sb-item.active .ico { color: var(--accent-brand-ink); }
.sb-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sb-count { flex: none; min-width: 20px; height: 20px; padding: 0 6px; border-radius: var(--rad-pill); background: var(--accent-brand-soft); color: var(--accent-brand-ink); font-size: 11.5px; font-weight: 600; line-height: 20px; text-align: center; font-variant-numeric: tabular-nums; }
.sb-cta { margin-bottom: 8px; }
.sb-item-primary {
  height: 40px; padding: 0 10px 0 6px; border: 1px solid var(--border-subtle); background: var(--bg-surface); color: var(--ink-primary); font-weight: 500; border-radius: var(--rad-lg);
}
.sb-item-primary:hover { background: var(--bg-surface-2); border-color: var(--border-medium); }
.sb-item-primary .sb-plus { display: grid; place-items: center; width: 26px; height: 26px; flex: none; border-radius: 50%; background: var(--btn-primary-bg); color: #fff; }
.sb-section { display: flex; flex-direction: column; flex: 1; min-height: 0; margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--border-hairline); }
.sb-section-head { padding: 0 10px 6px; font-size: 12px; font-weight: 500; color: var(--ink-muted); }
.sb-recents-search { display: flex; align-items: center; gap: 7px; height: 30px; margin: 0 4px 8px; padding: 0 9px; border: 1px solid var(--border-hairline); border-radius: var(--rad-sm); background: var(--bg-surface); color: var(--ink-muted); transition: border-color 120ms; }
.sb-recents-search:focus-within { border-color: var(--border-strong); color: var(--ink-primary); }
.sb-recents-search input { width: 100%; min-width: 0; border: 0; background: transparent; color: var(--ink-primary); font-size: 12.5px; outline: none; }
.sb-recents-search input::placeholder { color: var(--ink-muted); }
.sb-recents { flex: 1; min-height: 0; margin: 0; padding: 0; list-style: none; overflow-y: auto; scrollbar-width: thin; }
.sb-view-all { display: block; padding: 7px 10px 2px; font-size: 12.5px; font-weight: 500; color: var(--ink-muted); text-decoration: none; transition: color 120ms; }
.sb-view-all:hover { color: var(--ink-primary); }
.sb-kbd { flex: none; margin-left: auto; font-family: var(--font-mono); font-size: 11px; color: var(--ink-muted); opacity: 0; transition: opacity 130ms var(--ease); pointer-events: none; }
@media (hover: hover) and (pointer: fine) { .sb-item:hover .sb-kbd, .sb-item:focus-visible .sb-kbd { opacity: 0.85; } }
.app-shell[data-sidebar="collapsed"] .sb-kbd { display: none; }
.k-tip { position: fixed; z-index: 600; display: inline-flex; align-items: center; gap: 8px; padding: 6px 10px; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; background: #141413; color: #f4f3ee; font-size: 12px; font-weight: 500; line-height: 1.2; box-shadow: 0 6px 20px rgba(0,0,0,0.35); pointer-events: none; opacity: 0; transform: translateY(3px); transition: opacity 110ms var(--ease), transform 110ms var(--ease); white-space: nowrap; }
.k-tip.open { opacity: 1; transform: none; }
.k-tip-kbd { font-family: var(--font-mono); font-size: 11px; font-weight: 400; color: #9c9a92; }
.sb-recent-item { display: flex; align-items: center; gap: 10px; width: 100%; height: 32px; padding: 0 10px; border: 0; border-radius: var(--rad-sm); background: transparent; color: var(--ink-secondary); font-size: 13.5px; text-align: left; cursor: pointer; transition: background-color 120ms, color 120ms; }
.sb-recent-item:hover { background: var(--hover); color: var(--ink-primary); }
.sb-recent-bullet { width: 5px; height: 5px; flex: none; border-radius: 50%; background: var(--ink-primary); opacity: 0.78; }
.sb-recent-item:hover .sb-recent-bullet { opacity: 1; }
.sb-recent-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sb-recent-empty { padding: 6px 10px; font-size: 13px; color: var(--ink-muted); }
.sb-foot { display: flex; align-items: center; justify-content: space-between; gap: 6px; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border-hairline); }
.sb-status-pill { display: flex; align-items: center; gap: 9px; flex: 1; min-width: 0; height: 40px; padding: 0 10px; border-radius: var(--rad-md); color: var(--ink-secondary); text-decoration: none; transition: background-color 130ms; }
.sb-status-pill:hover { background: var(--hover); color: var(--ink-primary); }
.sb-status-text { min-width: 0; display: flex; flex-direction: column; line-height: 1.25; font-size: 13px; }
.sb-status-text small { font-size: 11.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }
.sb-foot-actions { display: flex; align-items: center; flex: none; }
.link-btn { padding: 0; border: 0; background: none; font: inherit; color: var(--ink-secondary); cursor: pointer; }
.link-btn:hover { color: var(--ink-primary); text-decoration: underline; }

@keyframes kPageIn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
.page, .home > section { animation: kPageIn 220ms var(--ease) both; }
.btn, .icon-btn, .sb-item, .set-nav-btn, .seg-btn, .insp-tab { transition: background-color 150ms var(--ease), border-color 150ms var(--ease), color 150ms var(--ease), transform 120ms var(--ease), box-shadow 150ms var(--ease); }
.btn:active:not(:disabled), .icon-btn:active:not(:disabled) { transform: scale(0.98); }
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
  .sidebar { position: fixed; left: 0; top: 0; bottom: 0; z-index: 210; width: min(86vw, 304px); transform: translateX(-104%); transition: transform 260ms var(--ease); box-shadow: none; }
  .app-shell[data-mobile-sidebar="open"] .sidebar { transform: none; box-shadow: var(--shadow-modal); }
  .scrim { display: block; position: fixed; inset: 0; z-index: 200; background: var(--bg-scrim); opacity: 0; pointer-events: none; transition: opacity 220ms; }
  .app-shell[data-mobile-sidebar="open"] .scrim { opacity: 1; pointer-events: auto; }
  .sb-toggle { display: none; }
  .mobile-bar { display: flex; align-items: center; justify-content: space-between; gap: 8px; position: sticky; top: 0; z-index: 40; height: 54px; padding: 0 10px; background: color-mix(in srgb, var(--bg-canvas) 90%, transparent); -webkit-backdrop-filter: blur(12px); backdrop-filter: blur(12px); border-bottom: 1px solid var(--border-hairline); }
  .mobile-bar .sb-brand { gap: 8px; }
  .page { padding: 24px 16px 96px; }
  .page-title { font-size: 28px; }
}

/* ============================ Popover menus ============================ */
.popover-surface, .menu-pop {
  position: fixed; z-index: 400; min-width: 200px; max-width: 320px; padding: 6px; border-radius: var(--rad-lg); background: var(--bg-surface); box-shadow: var(--shadow-popover);
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px) scale(0.98); transform-origin: top right; transition: opacity 120ms var(--ease), transform 120ms var(--ease), visibility 120ms;
}
.menu-pop.active, .popover-surface[data-open="true"] { opacity: 1; visibility: visible; pointer-events: auto; transform: none; }
.menu-item { display: flex; align-items: center; gap: 10px; width: 100%; height: 34px; padding: 0 10px; border: 0; border-radius: var(--rad-sm); background: transparent; color: var(--ink-secondary); font-size: 13.5px; text-align: left; cursor: pointer; }
.menu-item:hover, .menu-item:focus-visible { background: var(--hover); color: var(--ink-primary); outline: 0; }
.menu-item.danger { color: var(--status-danger); }
.menu-item.danger:hover { background: var(--status-danger-soft); }
.menu-sep { height: 1px; margin: 5px 4px; background: var(--border-hairline); }

/* ============================ Custom dropdown (replaces native select) ============================ */
.kdd { position: relative; display: inline-block; min-width: 150px; max-width: 100%; vertical-align: middle; }
.kdd.block { display: block; width: 100%; }
.kdd-native { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.kdd-trigger {
  display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; height: 38px; padding: 0 10px 0 12px; border: 1px solid var(--border-medium); border-radius: var(--rad-md);
  background: var(--bg-surface-1); color: var(--ink-primary); font-size: 13.5px; text-align: left; cursor: pointer; transition: border-color 130ms, background-color 130ms;
}
.kdd-trigger:hover { border-color: var(--border-strong); }
.kdd.open .kdd-trigger { border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-ring); }
.kdd.sm .kdd-trigger { height: 32px; border-radius: var(--rad-sm); font-size: 12.5px; }
.kdd-trigger:disabled { opacity: 0.5; cursor: not-allowed; }
.kdd-label { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kdd-label.ph { color: var(--ink-muted); }
.kdd-chev { display: inline-flex; color: var(--ink-muted); transition: transform 160ms var(--ease); }
.kdd.open .kdd-chev { transform: rotate(180deg); }
.kdd-pop { position: fixed; z-index: 480; max-height: 300px; overflow: auto; padding: 6px; border-radius: var(--rad-lg); background: var(--bg-surface); box-shadow: var(--shadow-popover); opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px); transition: opacity 120ms, transform 120ms, visibility 120ms; }
.kdd-pop.active { opacity: 1; visibility: visible; pointer-events: auto; transform: none; }
.kdd-opt { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 10px; border-radius: var(--rad-sm); color: var(--ink-secondary); font-size: 13.5px; cursor: pointer; }
.kdd-opt:hover, .kdd-opt.kb { background: var(--hover); color: var(--ink-primary); }
.kdd-opt.selected { color: var(--ink-primary); font-weight: 500; }
.kdd-opt .ck { display: inline-flex; opacity: 0; color: var(--accent-brand-ink); }
.kdd-opt.selected .ck { opacity: 1; }
.kdd-opt[aria-disabled="true"] { opacity: 0.4; pointer-events: none; }

/* ============================ Dialogs ============================ */
.modal-backdrop { position: fixed; inset: 0; z-index: 450; display: grid; place-items: center; padding: 20px; background: var(--bg-scrim); -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); animation: kFade 160ms var(--ease); }
.modal-card { width: min(460px, 100%); max-height: calc(100vh - 40px); overflow: auto; padding: 24px; border-radius: var(--rad-xl); background: var(--bg-surface); box-shadow: var(--shadow-modal); animation: kPop 200ms var(--ease); }
.modal-card.lg { width: min(640px, 100%); }
.modal-card.flush-head { padding: 0; }
.modal-head-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 14px 14px 22px; border-bottom: 1px solid var(--border-hairline); }
.modal-head-bar .modal-title { margin: 0; font-size: 20px; }
.modal-inner { padding: 18px 22px 22px; }
.modal-title { margin: 0 0 6px; font-family: var(--font-serif); font-size: 23px; font-weight: 500; line-height: 1.2; letter-spacing: -0.01em; }
.modal-text { margin: 0 0 12px; font-size: 14px; line-height: 1.55; color: var(--ink-secondary); overflow-wrap: anywhere; }
.modal-body { margin: 14px 0 0; display: flex; flex-direction: column; gap: 12px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 22px; }

/* ============================ Toasts ============================ */
.toast-container { position: fixed; right: 20px; bottom: 20px; z-index: 600; display: flex; flex-direction: column; align-items: flex-end; gap: 10px; pointer-events: none; }
.toast { position: relative; overflow: hidden; pointer-events: auto; display: flex; align-items: flex-start; gap: 11px; min-width: 276px; max-width: 404px; padding: 12px 10px 13px 14px; border-radius: 12px; background: var(--bg-surface); color: var(--ink-primary); border: 1px solid var(--border-subtle); border-left: 3px solid var(--accent-brand); box-shadow: 0 12px 32px rgba(0, 0, 0, 0.24), 0 2px 6px rgba(0, 0, 0, 0.12); font-size: 13.5px; line-height: 1.4; animation: kToast 220ms var(--ease); transition: opacity 180ms var(--ease), transform 180ms var(--ease); }
.toast.success { border-left-color: #3FA878; }
.toast.error { border-left-color: #E5604F; }
.toast.leaving { opacity: 0; transform: translateY(8px) scale(0.98); }
.toast-icon { display: inline-grid; place-items: center; flex: none; width: 24px; height: 24px; margin-top: 1px; border-radius: 50%; background: rgba(217, 119, 87, 0.14); color: var(--accent-brand); }
.toast.success .toast-icon { background: rgba(63, 168, 120, 0.15); color: #3FA878; }
.toast.error .toast-icon { background: rgba(229, 96, 79, 0.15); color: #E5604F; }
.toast-body { flex: 1; min-width: 0; padding-top: 1px; }
.toast-title { font-weight: 500; color: var(--ink-primary); overflow-wrap: anywhere; }
.toast-sub { margin-top: 2px; font-size: 12.5px; color: var(--ink-secondary); overflow-wrap: anywhere; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
.toast-close { display: inline-grid; place-items: center; flex: none; width: 24px; height: 24px; border: 0; border-radius: 6px; background: transparent; color: var(--ink-secondary); opacity: 0.7; cursor: pointer; transition: opacity 140ms, background-color 140ms, color 140ms; }
.toast-close:hover { opacity: 1; color: var(--ink-primary); background: var(--bg-hover, rgba(127, 127, 127, 0.14)); }
.toast-bar { position: absolute; left: 0; right: 0; bottom: 0; height: 2px; background: var(--accent-brand); opacity: 0.45; transform-origin: left center; animation: kToastBar var(--toast-ms, 3400ms) linear forwards; }
.toast.success .toast-bar { background: #3FA878; }
.toast.error .toast-bar { background: #E5604F; }
.toast:hover .toast-bar { animation-play-state: paused; }
@keyframes kToastBar { from { transform: scaleX(1); } to { transform: scaleX(0); } }
@media (max-width: 640px) { .toast-container { left: 12px; right: 12px; bottom: 12px; align-items: stretch; } .toast { min-width: 0; max-width: none; } }

/* ============================ Drawers ============================ */
.drawer-bg { position: fixed; inset: 0; z-index: 300; background: var(--bg-scrim); opacity: 0; visibility: hidden; transition: opacity 220ms var(--ease), visibility 220ms; }
.drawer-bg.open, .drawer-bg[data-open="true"] { opacity: 1; visibility: visible; }
.drawer { position: fixed; top: 0; right: 0; bottom: 0; z-index: 310; display: flex; flex-direction: column; width: min(480px, 100vw); background: var(--bg-canvas); border-left: 1px solid var(--border-subtle); box-shadow: var(--shadow-drawer); transform: translateX(102%); visibility: hidden; transition: transform 260ms var(--ease), visibility 260ms; }
.drawer.open, .drawer[data-open="true"] { transform: none; visibility: visible; }
.drawer-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 14px 14px 20px; border-bottom: 1px solid var(--border-hairline); }
.drawer-title { min-width: 0; font-family: var(--font-serif); font-size: 22px; font-weight: 500; letter-spacing: -0.01em; }
.drawer-title span { display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.drawer-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 20px 24px; }
.sr-top { display: flex; flex-direction: column; gap: 12px; padding: 16px 20px 0; }
.sr-top .drawer-head { padding: 0; border: 0; }
.sr-filters { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.sr-progress { position: relative; height: 2px; margin: 0 -20px; overflow: hidden; background: var(--border-hairline); }
.sr-progress.active::after { content: ""; position: absolute; top: 0; bottom: 0; left: 0; width: 28%; background: var(--accent-brand); animation: kSlide 1s linear infinite; }
.sr-foot { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 12px; border-top: 1px solid var(--border-hairline); }
.sr-item { padding: 12px 0; border-bottom: 1px solid var(--border-hairline); }
.sr-row { display: flex; align-items: center; gap: 12px; }
.sr-title { font-size: 14px; font-weight: 500; line-height: 1.35; overflow-wrap: anywhere; }
.sr-meta { margin-top: 3px; font-size: 12.5px; color: var(--ink-muted); }
.sr-acts { display: flex; align-items: center; gap: 6px; flex: none; }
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
.sr-skel { display: flex; flex-direction: column; gap: 14px; }
.sr-skel-card { display: flex; flex-direction: column; gap: 8px; padding: 12px 0; }
.sr-skel-bar { height: 12px; border-radius: 6px; background: linear-gradient(90deg, var(--bg-surface-2), var(--bg-surface-3), var(--bg-surface-2)); background-size: 200% 100%; animation: kShimmer 1.5s linear infinite; }

.insp-tabs { display: flex; gap: 2px; padding: 3px; margin-bottom: 16px; border-radius: var(--rad-md); background: var(--bg-surface-2); }
.insp-tab { flex: 1; height: 30px; padding: 0 8px; border: 0; border-radius: var(--rad-sm); background: transparent; color: var(--ink-muted); font-size: 12.5px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.insp-tab:hover { color: var(--ink-primary); }
.insp-tab.active { background: var(--bg-surface); color: var(--ink-primary); box-shadow: var(--shadow-sm); }
.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 11px 0; border-bottom: 1px solid var(--border-hairline); font-size: 13.5px; }
.insp-row > span:first-child { color: var(--ink-muted); flex: none; }
.insp-row > span:last-child { min-width: 0; text-align: right; overflow-wrap: anywhere; }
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
.group-head { display: flex; align-items: center; gap: 8px; padding: 10px 18px 8px; border-bottom: 1px solid var(--border-hairline); background: var(--bg-surface-1); font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.group-head .n { font-weight: 500; font-variant-numeric: tabular-nums; }
.list-card > .group-head:not(:first-child) { border-top: 1px solid var(--border-hairline); }

.progress { position: relative; height: 4px; border-radius: 4px; background: var(--bg-surface-3); overflow: hidden; }
.progress > span { display: block; height: 100%; border-radius: 4px; background: var(--accent-brand); transition: width 600ms var(--ease); }
.progress.warn > span { background: var(--status-warn); }
.progress.bad > span { background: var(--status-danger); }
.progress.ok > span { background: var(--status-ok); }
.progress.indet > span { width: 35% !important; animation: kIndet 1.4s ease-in-out infinite; }

.pager { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 18px 0 0; }
.pager-btn { display: inline-grid; place-items: center; width: 32px; height: 32px; border: 1px solid var(--border-subtle); border-radius: var(--rad-sm); background: var(--bg-surface); color: var(--ink-secondary); cursor: pointer; }
.pager-btn:hover:not(:disabled) { background: var(--bg-surface-2); color: var(--ink-primary); }
.pager-btn:disabled { opacity: 0.35; cursor: not-allowed; }
.pager-info { font-size: 13px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }

.panel { padding: 20px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.panel-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.panel-title { font-family: var(--font-serif); font-size: 20px; font-weight: 500; }

.qr-wrap { display: flex; flex-direction: column; align-items: center; gap: 12px; }
.qr-wrap .cluster { width: 100%; }
.qr-wrap .cluster .btn { flex: 1 1 0; min-width: 140px; justify-content: center; }
.qr-box { width: 208px; height: 208px; padding: 10px; border-radius: var(--rad-lg); background: #fff; }
.qr-box svg { width: 100%; height: 100%; }
.fp-list { max-height: 320px; overflow-y: auto; border: 1px solid var(--border-subtle); border-radius: var(--rad-md); background: var(--bg-surface-1); }
.fp-item { display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-bottom: 1px solid var(--border-hairline); font-size: 13.5px; color: var(--ink-secondary); cursor: pointer; }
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
  .sr-progress { margin: 0 -16px; }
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
  .sidebar { transition: transform 300ms cubic-bezier(0.22, 1, 0.36, 1), visibility 300ms; will-change: transform; }
  .drawer { transition: transform 320ms cubic-bezier(0.22, 1, 0.36, 1), visibility 320ms; will-change: transform; }
  .drawer-bg { transition: opacity 260ms cubic-bezier(0.22, 1, 0.36, 1), visibility 260ms; }
  .modal-card { animation: kSheetUp 280ms cubic-bezier(0.22, 1, 0.36, 1); }
  .btn:active:not(:disabled), .icon-btn:active:not(:disabled), .nav-item:active, .utab:active, .insp-tab:active { transform: scale(0.97); }
  .job { transition: background-color 140ms, transform 140ms cubic-bezier(0.22, 1, 0.36, 1); }
  .job:active { transform: scale(0.992); }
}
@keyframes kSheetUp { from { opacity: 0; transform: translateY(22px) scale(0.98); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  .insp-pane, .sr-custom-card, .modal-card { animation: none !important; }
  .sidebar, .drawer, .drawer-bg, .job { transition: none !important; }
}
"""

CSS_COMPONENTS = UI_CSS_COMPONENTS
