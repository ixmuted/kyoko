# kyoko/ui_css_mobile.py — Phone layer (<= 899px) for the app shell, matched to the Claude Android app:
# black canvas with a persistently curved clipping sheet, circular buttons (joined capsules for related actions),
# icon-only dock with pill indicator, Claude grouped settings cards, and compact anchored kebab popovers.
# No blur or will-change (kept off for smooth 60fps scrolling on Android WebView). Page layouts: ui_css_mobile_pages.py.

UI_CSS_MOBILE = r"""
/* ============================================================================
   ALL WIDTHS: shared pieces (phone-only elements start hidden on desktop)
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; }
html.is-android-app body { font-family: var(--font-ui); font-optical-sizing: auto; }
:root { --bg-sheet: var(--bg-canvas); --m-circle: var(--bg-surface-2); }
.m-sheet-frame { display: contents; }
.m-large-title, .mobile-only, .m-radio-group, .m-path-readonly, .mb-h-back, .mb-h-search { display: none; }
.mobile-dock, .sb-more, .sb-fab, .sheet-head, .sheet-hint, .sheet-scrim, .mb-back { display: none; }
.set-nav-group, .m-group-card { display: contents; }
.set-nav-lbl { flex: 1; text-align: left; }
.set-nav-chev, .set-mobile-back { display: none; }
.set-legal-group { display: none; }
.sb-section-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.sb-recent-filter-btn { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 999px; border: 0; background: transparent; color: var(--ink-muted); cursor: pointer; }
.sb-recents-search { max-height: 0; opacity: 0; overflow: hidden; margin: 0 4px; padding: 0 12px; border: 1px solid transparent; border-radius: 999px; background: var(--bg-surface-2); pointer-events: none; transition: max-height 220ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease, margin 200ms ease, border-color 160ms ease; }
.sb-recents-search[data-open="true"] { max-height: 40px; height: 36px; opacity: 1; margin: 4px 4px 10px; border-color: var(--border-subtle); pointer-events: auto; }
.sb-recents-search .search-clear-btn { width: 22px; height: 22px; flex: none; margin-right: -4px; }
input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
.sb-view-all { display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; border-radius: 10px; }
.sb-view-all[hidden] { display: none; }
@media (hover: hover) and (pointer: fine) {
  .sb-recent-filter-btn:hover, .sb-recent-filter-btn[aria-expanded="true"] { background: var(--bg-surface-2); color: var(--ink-primary); }
  .sb-view-all:hover { background: var(--bg-surface-2); }
}
.modal-actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.modal-actions .btn { width: 100%; min-height: 44px; justify-content: center; border-radius: 999px; }
.sw-thumb { transition: transform 220ms cubic-bezier(0.34, 1.56, 0.64, 1), background-color 180ms ease; }
@keyframes kySlideInRight { from { opacity: 0; transform: translate3d(14px, 0, 0); } to { opacity: 1; transform: none; } }
@keyframes kySheetIn { from { opacity: 0; transform: translate3d(0, 12px, 0) scale(0.96); } to { opacity: 1; transform: none; } }

/* ============================================================================
   PHONE LAYER
   ============================================================================ */
@media (max-width: 899px) {
  /* Colours sampled from the Claude Android app (dark): canvas, sheet, cards, pills, circles, popover */
  html.dark, html[data-theme="dark"] {
    --bg-canvas: #0B0B0B; --bg-sheet: #161616; --bg-sidebar: #111111; --bg-surface: #1C1C1C; --bg-surface-1: #181818; --bg-surface-2: #262626; --bg-surface-3: #303030; --m-circle: #2A2A2A; --bg-scrim: rgba(0, 0, 0, 0.64);
    --border-hairline: rgba(255, 255, 255, 0.06); --border-subtle: rgba(255, 255, 255, 0.10); --border-medium: rgba(255, 255, 255, 0.15); --border-strong: rgba(255, 255, 255, 0.24);
    --ink-primary: #F4F4F4; --ink-secondary: #A6A6A6; --ink-muted: #7C7C7C; --ink-subtle: #555555;
    --btn-primary-bg: #EFEFEF; --btn-primary-hover: #FFFFFF; --btn-primary-ink: #111111; --btn-primary-fg: #111111;
    --accent-brand: #D97757; --accent-toggle: #2D7FF9; --accent-blue-soft: rgba(45, 127, 249, 0.16); --accent-blue-ink: #6AA8FF; --m-pop: #242424;
  }
  :root {
    --m-ctl: 44px; --m-pad: 16px; --m-gap: 8px; --m-card: 20px; --m-sheet-r: 24px; --m-bar: 56px; --m-dock: 58px; --m-pair-w: 44px; --kb: 0px; --safe-bottom: env(safe-area-inset-bottom, 0px);
    --m-bar-total: calc(var(--m-bar) + env(safe-area-inset-top, 0px));
    --m-dock-total: calc(var(--m-dock) + var(--safe-bottom));
    --m-ease: cubic-bezier(0.22, 1, 0.36, 1); --m-pop: #242424;
  }
  html[data-theme="light"] { --m-pop: #FFFFFF; --accent-blue-soft: rgba(45, 127, 249, 0.12); --accent-blue-ink: #1A66DB; }
  html.is-android-app { --safe-bottom: 0px; }
  html, body { overscroll-behavior-y: none; background: var(--bg-canvas); overflow: hidden; height: 100dvh; }

  /* ---------- Typography: System font by default on mobile; switchable in Settings -> Appearance ---------- */
  body { font-family: var(--font-ui); font-optical-sizing: auto; }
  html:not([data-font="serif"]):not([data-font="sans"]) body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  .mono, code, pre, .stat-val, .job-speed, .job-pct, .job-meta { font-variant-numeric: tabular-nums; }
  .mono, code, pre, kbd, .inline-code { font-family: var(--font-mono); }

  /* ---------- Toggle switch: Claude blue track (#2D7FF9), 50x30 pill, compositor-only glide thumb ---------- */
  .sw { display: inline-flex; align-items: center; width: 50px; height: 30px; flex: 0 0 auto; -webkit-tap-highlight-color: transparent; }
  .sw-track { background: var(--accent-toggle-off); border: 0; transition: background-color 200ms var(--ease-out); }
  .sw-thumb { top: 3px; left: 3px; width: 24px; height: 24px; background: #fff; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.32); transition: transform 240ms var(--ease-spring); }
  .sw input:checked + .sw-track { background: var(--accent-toggle); border: 0; }
  .sw input:checked ~ .sw-thumb { transform: translate3d(20px, 0, 0); background: #fff; }
  .sw input:active ~ .sw-thumb { transform: scaleX(1.12); transform-origin: left center; }
  .sw input:checked:active ~ .sw-thumb { transform: translate3d(20px, 0, 0) scaleX(1.12); transform-origin: right center; }
  .sw input:focus-visible + .sw-track { outline: 2px solid var(--accent-toggle); outline-offset: 2px; }
  * { scrollbar-width: none; -ms-overflow-style: none; }
  *::-webkit-scrollbar { display: none; width: 0; height: 0; }

  /* ---------- Persistently curved sheet shell (NEVER flattens to square when scrolled) ---------- */
  .app-shell, .app { display: flex; flex-direction: column; height: 100vh; height: 100dvh; overflow: hidden; background: var(--bg-canvas); }
  .m-sheet-frame { flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; border-radius: var(--m-sheet-r) var(--m-sheet-r) 0 0; overflow: hidden; background: var(--bg-sheet); border-top: 1px solid var(--border-hairline); }
  body[data-page="info"] .m-sheet-frame, body[data-page="help"] .m-sheet-frame, body[data-page="privacy"] .m-sheet-frame, body[data-page="terms"] .m-sheet-frame, body[data-page="security"] .m-sheet-frame { background: transparent; border-top: 0; border-radius: 0; overflow: visible; }
  .app-main, .app .main { flex: 1 1 0; min-height: 0; overflow-y: auto; overflow-x: hidden; overscroll-behavior-y: contain; -webkit-overflow-scrolling: touch; scroll-behavior: auto; background: transparent; }
  .app-shell .page, .app-shell .page.wide { max-width: none; margin: 0; min-height: 100%; padding: 18px max(var(--m-pad), env(safe-area-inset-right, 0px)) calc(var(--m-dock-total) + 26px) max(var(--m-pad), env(safe-area-inset-left, 0px)); border-radius: 0; background: transparent; animation: none; transform: none; }
  .app-shell .page, .app-shell .ws-shell, .app-shell .panel, .app-shell .form-card, .app-shell .row, .app-shell .row-main { min-width: 0; }
  .app-shell .page-head { margin-bottom: 14px; }
  .app-shell .empty { padding: 36px 12px; min-height: 0; }
  .app-shell .empty h3 { font-size: 20px; font-family: inherit; font-weight: 600; }

  /* ---------- Subtle Claude scroll-collapse large title ---------- */
  .m-large-title { display: block; flex: 0 0 auto; padding: 0 18px 12px; font-size: 30px; font-weight: 700; line-height: 1.12; letter-spacing: -0.025em; color: var(--ink-primary); background: var(--bg-canvas); overflow: hidden; max-height: 50px; opacity: 1; transform: translate3d(0, 0, 0); transition: max-height 200ms var(--m-ease), opacity 160ms ease, padding-bottom 200ms var(--m-ease), transform 200ms var(--m-ease); }
  .app-shell .mb-collapse-title { opacity: 0; transform: translate3d(0, 6px, 0); transition: opacity 160ms ease, transform 200ms var(--m-ease); }
  .app-shell.is-scrolled .m-large-title,
  body[data-page="settings"].mobile-set-detail .m-large-title,
  body[data-page="history"].hist-search-open .m-large-title { max-height: 0; padding-bottom: 0; opacity: 0; transform: translate3d(0, -10px, 0); pointer-events: none; }
  .app-shell.is-scrolled .mb-collapse-title,
  body[data-page="settings"].mobile-set-detail .mb-collapse-title { opacity: 1; transform: translate3d(0, 0, 0); }

  /* ---------- Top bar: fixed outside curved sheet so popovers never clip ---------- */
  .app-shell .mobile-bar { display: flex; align-items: center; gap: var(--m-gap); flex: 0 0 auto; position: relative; z-index: 40; height: var(--m-bar-total); padding: env(safe-area-inset-top, 0px) max(12px, env(safe-area-inset-right, 0px)) 0 max(12px, env(safe-area-inset-left, 0px)); background: var(--bg-canvas); border: 0; }
  .app-shell .mobile-bar [hidden] { display: none; }
  .app-shell .mb-circle-btn { display: inline-flex; align-items: center; justify-content: center; flex: 0 0 var(--m-ctl); width: var(--m-ctl); height: var(--m-ctl); min-width: var(--m-ctl); min-height: var(--m-ctl); aspect-ratio: 1 / 1; padding: 0; border-radius: 9999px; background: var(--m-circle); border: 0; color: var(--ink-primary); text-decoration: none; }
  .app-shell .mb-circle-btn.is-danger { color: var(--status-danger); }
  .app-shell .mb-actions { display: flex; align-items: center; gap: 8px; flex: none; margin-left: auto; }
  /* Claude joined pill pair & triple capsule */
  .app-shell .mb-pair { display: inline-flex; align-items: center; gap: 3px; }
  .app-shell .mb-pair .mb-circle-btn { flex: 0 0 var(--m-ctl); width: var(--m-ctl); height: var(--m-ctl); aspect-ratio: auto; border-radius: 8px; }
  .app-shell .mb-pair > .mb-circle-btn:first-child { border-radius: 22px 8px 8px 22px; }
  .app-shell .mb-pair > .mb-circle-btn:last-child,
  .app-shell .mb-pair > .ky-kebab:last-child > .mb-circle-btn { border-radius: 8px 22px 22px 8px; }
  /* History expandable Claude search bar */
  .app-shell .mb-search { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 10px; height: 44px; padding: 0 8px 0 14px; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); }
  body[data-page="history"]:not(.hist-search-open) .mb-h-back,
  body[data-page="history"]:not(.hist-search-open) .mb-h-search { display: none; }
  body[data-page="history"].hist-search-open .mb-h-back { display: inline-flex; }
  body[data-page="history"].hist-search-open .mb-h-search { display: flex; }
  body[data-page="history"].hist-search-open #mbTitle,
  body[data-page="history"].hist-search-open .mb-actions { display: none; }
  .app-shell .mb-search input { flex: 1 1 auto; min-width: 0; height: 100%; padding: 0; border: 0; outline: none; background: transparent; color: var(--ink-primary); font: inherit; font-size: 16px; }
  .app-shell .mb-search input::placeholder { color: var(--ink-muted); }
  .app-shell .mb-search-ico { display: inline-flex; flex: none; }
  .app-shell .mb-search-clear { display: inline-flex; align-items: center; justify-content: center; flex: none; width: 32px; height: 32px; aspect-ratio: 1 / 1; border: 0; border-radius: 9999px; background: transparent; color: var(--ink-secondary); }
  .app-shell .mb-search:focus-within { box-shadow: inset 0 0 0 1px var(--border-strong); }
  .app-shell .mb-actions .ky-kebab { display: inline-flex; position: relative; }
  .app-shell .mb-title { flex: 1 1 auto; min-width: 0; margin: 0 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 20px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary); }
  .app-shell .mb-title.mb-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; }
  .app-shell .mb-brand .brand-avatar { width: 36px; height: 36px; aspect-ratio: 1 / 1; border-radius: 50%; flex: none; object-fit: cover; }
  .app-shell .mb-brand .sb-wordmark { font-size: 22px; font-weight: 600; letter-spacing: -0.02em; }
  .app-shell .mb-back { display: none; }
  body[data-page="settings"].mobile-set-detail .app-shell .mb-back { display: inline-flex; }
  body[data-page="settings"].mobile-set-detail #mbSetSearch { display: none; }
  @media (max-width: 380px) { .app-shell .mb-brand .sb-wordmark { display: none; } }

  /* ---------- True circular normalization across all icon buttons ---------- */
  .icon-btn:not(.mb-circle-btn), .search-clear-btn, .search .clear, .search-field .clear,
  .pager-btn, .sb-recent-filter-btn, .sheet-close, .doc-back-btn, .doc-switch-btn,
  #searchDrawer .sr-close, #searchDrawer .sr-kebab .ky-kebab-trigger,
  .ky-sheet-head .icon-btn, .app-shell .job-actions .icon-btn {
    aspect-ratio: 1 / 1; border-radius: 9999px; flex-shrink: 0;
  }

  /* ---------- Dock: flush 58px bar matching sheet tone, pill + filled icon on active tab ---------- */
  .app-shell .mobile-dock { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); align-items: center; position: fixed; left: 0; right: 0; bottom: 0; z-index: 45; height: var(--m-dock-total); padding: 6px 14px calc(6px + var(--safe-bottom)); background: var(--bg-sheet); border-top: 1px solid var(--border-hairline); }
  body.kb-open .app-shell .mobile-dock { display: none; }
  .mdock-item { position: relative; display: flex; align-items: center; justify-content: center; height: 46px; min-width: 0; color: var(--ink-secondary); text-decoration: none; -webkit-tap-highlight-color: transparent; transition: color var(--dur-fast) var(--ease-out); }
  .mdock-ico { display: grid; place-items: center; width: 62px; height: 38px; border-radius: 999px; background: transparent; transition: background-color 200ms var(--ease-sheet-in), transform 140ms var(--ease-out); }
  .mdock-ico svg { width: 22px; height: 22px; }
  .mdock-item:active .mdock-ico { transform: scale(0.92); }
  .mdock-item.active { color: var(--ink-primary); }
  .mdock-item.active .mdock-ico { background: var(--bg-surface-2); color: #fff; }
  html[data-theme="light"] .mdock-item.active .mdock-ico { background: #E8E5DF; color: #141413; }
  .mdock-ico .ico-fill { display: none; }
  .mdock-ico .ico-line { display: inline-flex; }
  .mdock-item.active .ico-fill { display: inline-flex; }
  .mdock-item.active .ico-line { display: none; }
  .mdock-lbl { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  .mdock-badge { position: absolute; top: 3px; left: calc(50% + 9px); min-width: 17px; height: 17px; padding: 0 5px; display: grid; place-items: center; border-radius: 9px; background: var(--accent-brand); color: #fff; font-size: 10.5px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; box-sizing: border-box; }
  .mdock-badge[hidden] { display: none; }

  /* ---------- Equal-height controls & consistent radius hierarchy ---------- */
  .app-shell .btn, .app-shell .btn.sm, .app-shell .btn.lg { height: var(--m-ctl); min-height: var(--m-ctl); padding: 0 18px; gap: 8px; border: 0; border-radius: 999px; justify-content: center; background: var(--bg-surface-2); color: var(--ink-primary); font-size: 15px; font-weight: 500; white-space: nowrap; }
  .app-shell .btn.lg { height: 50px; min-height: 50px; font-size: 16px; }
  .app-shell .btn.primary, .app-shell .btn-primary { background: var(--btn-primary-bg); color: var(--btn-primary-ink); }
  .app-shell .btn.danger { color: var(--status-danger); }
  .app-shell .btn:disabled { opacity: 0.42; }
  .app-shell .btn.ghost, .app-shell .btn-ghost { background: transparent; }
  .app-shell .icon-btn { min-width: 44px; min-height: 44px; }
  .app-shell .search-field { height: var(--m-ctl); padding: 0 16px; border-radius: 999px; background: var(--bg-surface); border: 1px solid var(--border-subtle); }
  .app-shell .search-field.block { width: 100%; }
  .app-shell .input, .app-shell .kdd-trigger { height: var(--m-ctl); border-radius: 16px; background: var(--bg-surface-2); border: 1px solid var(--border-subtle); }
  .app-shell textarea.input { height: auto; padding-top: 12px; }
  .app-shell .kdd { display: block; width: 100%; min-width: 0; }
  .app-shell .kdd-trigger { width: 100%; padding: 0 16px; border-radius: 16px; }
  .app-shell .pill, .app-shell .badge { min-height: 24px; font-size: 12px; }
  .btn:active:not(:disabled), .icon-btn:active:not(:disabled), .mb-circle-btn:active { transform: scale(0.95); }

  /* ---------- Unified Claude kebab/floating popovers (NO full-screen bottom sheet for dropdowns!) ---------- */
  .menu-pop, .ky-dd-menu, .ky-kebab-menu, .kdd-pop.active {
    min-width: 216px; max-width: min(296px, calc(100vw - 24px)); padding: 8px; border-radius: 22px;
    background: var(--m-pop); border: 1px solid var(--border-subtle); box-shadow: 0 16px 40px rgba(0, 0, 0, 0.56);
  }
  .menu-pop .menu-item, .kdd-pop .kdd-opt, .ky-dd-opt, .ky-kebab-item {
    min-height: 46px; padding: 0 14px; gap: 12px; border-radius: 14px; font-size: 15px; color: var(--ink-primary);
  }
  .menu-pop .menu-item svg, .ky-kebab-item svg { width: 20px; height: 20px; flex: none; }
  .menu-pop .menu-item:active, .kdd-pop .kdd-opt:active, .ky-kebab-item:active { background: rgba(255, 255, 255, 0.08); }
  .menu-pop .menu-item.danger { color: var(--status-danger); }
  .menu-pop .menu-sep { height: 1px; margin: 6px 12px; background: var(--border-hairline); }
  .ky-dd-opt.is-active, .ky-kebab-item.is-active, .kdd-pop .kdd-opt.selected {
    background: var(--accent-blue-soft); color: var(--accent-blue-ink);
  }
  .ky-dd-opt.is-active .ky-dd-check, .ky-kebab-item.is-active .ky-dd-check,
  .ky-dd-opt.is-active svg, .ky-kebab-item.is-active svg,
  .kdd-pop .kdd-opt.selected .ck { color: var(--accent-blue-ink); opacity: 1; }
  .kdd-pop.active { position: fixed; max-height: 54dvh; overflow-y: auto; z-index: 420; transform-origin: top right; animation: kySheetIn 180ms var(--m-ease); }
  /* Greyed disabled Clear completed in dashboard kebab */
  #mbWsMenuWrap .ky-kebab-item:disabled, #mbWsMenuWrap .ky-kebab-item.is-disabled,
  #mbWsMenuWrap .ky-kebab-item.is-danger:disabled, #mbWsMenuWrap .ky-kebab-item.is-danger.is-disabled {
    color: var(--ink-muted); opacity: 0.42; pointer-events: none; cursor: default;
  }
  #mbWsMenuWrap .ky-kebab-item:disabled svg, #mbWsMenuWrap .ky-kebab-item.is-disabled svg { color: var(--ink-muted); }

  /* ---------- Settings: Claude grouped cards inside persistently curved sheet ---------- */
  .mobile-only { display: flex; }
  body[data-page="settings"] .app-shell .page, body[data-page="settings"] .app-shell .page.wide { min-height: 100%; padding-top: 14px; border-radius: 0; background: transparent; }
  body[data-page="settings"] .page-head { display: none; }
  body[data-page="settings"] .set-shell { display: block; }
  body[data-page="settings"] .set-rail { position: static; margin: 0; padding: 0; gap: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-search-wrap { margin-bottom: 14px; }
  body[data-page="settings"] .set-nav { display: flex; flex-direction: column; gap: 14px; padding: 0; overflow: visible; }
  body[data-page="settings"] .set-nav-sep { display: none; }
  body[data-page="settings"] .set-nav-group.set-legal-group { display: flex; }
  body[data-page="settings"] .set-nav-group { display: flex; flex-direction: column; gap: 2px; border: 0; background: transparent; }
  body[data-page="settings"] .set-nav-btn { display: flex; align-items: center; gap: 16px; width: 100%; height: 58px; padding: 0 18px; border: 0; border-radius: 4px; background: var(--bg-surface); color: var(--ink-primary); font-size: 16.5px; }
  body[data-page="settings"] .set-nav-btn:first-child { border-radius: 20px 20px 4px 4px; }
  body[data-page="settings"] .set-nav-btn:last-child { border-radius: 4px 4px 20px 20px; }
  body[data-page="settings"] .set-nav-btn:only-child { border-radius: 20px; }
  body[data-page="settings"] .set-nav-btn svg { width: 22px; height: 22px; }
  body[data-page="settings"] .set-nav-btn:active { background: var(--bg-surface-2); }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger); }
  body[data-page="settings"] .set-nav-chev { display: inline-flex; color: var(--ink-subtle); }
  body[data-page="settings"].mobile-set-list .set-pane { display: none; }
  body[data-page="settings"].mobile-set-detail .page-head, body[data-page="settings"].mobile-set-detail .set-rail, body[data-page="settings"].mobile-set-detail .set-mobile-back { display: none; }
  body[data-page="settings"].mobile-set-detail .set-pane { display: block; animation: kySlideInRight 220ms var(--m-ease); }
  body[data-page="settings"] .set-section-head { margin: 2px 4px 12px; }
  body[data-page="settings"] .set-section-title { display: none; }
  body[data-page="settings"] .set-section-head .row-desc { margin: 0; font-size: 14px; color: var(--ink-secondary); }
  body[data-page="settings"] .set-rows { display: flex; flex-direction: column; gap: 2px; padding: 0; border-radius: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-rows .row { display: flex; flex-direction: row; align-items: center; justify-content: space-between; gap: 14px; padding: 15px 18px; border: 0; border-radius: 4px; background: var(--bg-surface); }
  body[data-page="settings"] .set-rows > .row:first-child, body[data-page="settings"] .set-rows .row.is-first { border-radius: 20px 20px 4px 4px; }
  body[data-page="settings"] .set-rows > .row:last-child, body[data-page="settings"] .set-rows .row.is-last { border-radius: 4px 4px 20px 20px; }
  body[data-page="settings"] .set-rows > .row:only-child, body[data-page="settings"] .set-rows .row.is-only { border-radius: 20px; }
  body[data-page="settings"] .set-rows .row .row-ctl { width: auto; flex: 0 0 auto; justify-content: flex-end; flex-wrap: nowrap; }
  body[data-page="settings"] .set-rows .row.m-stack { flex-direction: column; align-items: stretch; gap: 12px; }
  body[data-page="settings"] .set-rows .row.m-stack .row-ctl { width: 100%; justify-content: flex-start; }
  body[data-page="settings"] .set-rows .row.adv-only[hidden] { display: none; }
  body[data-page="settings"] [data-setting-row="rpc_token"] { display: none !important; }
  body[data-page="settings"] .set-search-wrap { display: none; }
  body[data-page="settings"].set-search-open:not(.mobile-set-detail) .set-search-wrap { display: block; }
  body[data-page="settings"] .set-legal-group { margin-top: 6px; }
  body[data-page="settings"] .set-legal-link { text-decoration: none; color: var(--ink-primary); }
  /* Inline Claude radio option panel (like Tool access in Claude Settings) */
  body[data-page="settings"] .row.has-m-radio { flex-direction: column; align-items: stretch; gap: 10px; padding: 14px 16px; }
  body[data-page="settings"] .row.has-m-radio .row-ctl { display: none; }
  .m-radio-group { display: flex; flex-direction: column; gap: 2px; width: 100%; margin-top: 2px; }
  .m-radio-opt { display: flex; align-items: center; justify-content: space-between; gap: 12px; width: 100%; min-height: 52px; padding: 10px 14px; border: 0; border-radius: 12px; background: var(--bg-surface-1); color: var(--ink-primary); text-align: left; cursor: pointer; transition: background-color 150ms ease, transform 120ms ease; }
  .m-radio-opt:active { transform: scale(0.985); }
  .m-radio-opt .m-radio-text { display: flex; flex-direction: column; gap: 2px; min-width: 0; }
  .m-radio-opt .m-radio-title { font-size: 15px; font-weight: 500; color: var(--ink-primary); }
  .m-radio-opt .m-radio-sub { font-size: 13px; color: var(--ink-secondary); line-height: 1.35; }
  .m-radio-opt .m-radio-ck { width: 20px; height: 20px; flex: none; color: var(--accent-blue-ink); opacity: 0; transform: scale(0.6); transition: opacity 160ms ease, transform 200ms var(--ease-spring); }
  .m-radio-opt.is-selected { background: var(--accent-blue-soft); }
  .m-radio-opt.is-selected .m-radio-title, .m-radio-opt.is-selected .m-radio-sub { color: var(--accent-blue-ink); }
  .m-radio-opt.is-selected .m-radio-ck { opacity: 1; transform: scale(1); }
  /* Unified single-card containers for Custom Searches & Categories */
  .m-group-card { display: flex; flex-direction: column; gap: 12px; padding: 16px 18px; border-radius: 20px; background: var(--bg-surface); }
  .m-group-card > .row { padding: 0 !important; background: transparent !important; border-radius: 0 !important; }
  #srcCard #srcName, #srcCard #srcUrl { width: 100% !important; max-width: none !important; min-width: 0 !important; flex: none; }
  #srcCard .m-src-form { display: flex; flex-direction: column; gap: 10px; width: 100%; }
  #srcCard .m-form-foot { display: flex; justify-content: flex-end; }
  #srcCard #srcAdd { min-width: 112px; }
  #catCard .chips { display: flex; flex-wrap: wrap; gap: 8px; margin: 0; }
  #catCard .chip { min-height: 44px; padding: 0 4px 0 14px; gap: 8px; border-radius: 999px; background: var(--bg-surface-2); }
  #catCard .chip .x { width: 36px; height: 36px; min-width: 36px; min-height: 36px; aspect-ratio: 1 / 1; margin-right: 0; border-radius: 9999px; background: var(--bg-surface-3); color: var(--ink-primary); display: inline-flex; align-items: center; justify-content: center; font-size: 16px; }
  #catCard .cluster { display: flex; flex-wrap: nowrap; gap: 8px; width: 100%; }
  #catCard #catNew { flex: 1 1 auto; max-width: none !important; min-width: 0; }
  #catCard #catAdd { flex: 0 0 auto; min-width: 84px; }
  /* Download folder: Browse-only + clean read-only path */
  [data-setting-row="download_dir"] input[data-key="download_dir"] { display: none; }
  [data-setting-row="download_dir"] .m-path-readonly { display: block; font-size: 13px; color: var(--ink-secondary); overflow-wrap: anywhere; margin-top: 6px; }
  /* Custom notification sounds: 1 full-width button per row */
  [data-setting-row="custom_sound"] { flex-direction: column !important; align-items: stretch !important; gap: 14px; }
  [data-setting-row="custom_sound"] .m-sound-ctl { display: flex !important; flex-direction: column; gap: 10px; width: 100% !important; }
  [data-setting-row="custom_sound"] .m-sound-ctl > .btn { width: 100%; min-height: 48px; justify-content: flex-start; padding: 0 18px; gap: 12px; border-radius: 14px; background: var(--bg-surface-2); }
  [data-setting-row="custom_sound"] .m-sound-ctl svg { width: 18px; height: 18px; flex: none; stroke-width: 1.85; }
}
@media (prefers-reduced-motion: reduce) {
  .sb-recents-search, .btn, .icon-btn, .sw-thumb, .mdock-ico, .kdd-pop, .menu-pop, .m-large-title, .mb-collapse-title, .m-radio-opt { animation: none; transition: none; }
}
"""
