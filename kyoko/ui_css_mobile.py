# kyoko/ui_css_mobile.py — Complete Claude Android App dark design system:
# #0B0B0B outer chrome, #191919 rounded main sheet, #111111 drawer sidebar, #1F1F1F grouped cards,
# #2F2F2F / #2B2B2B pills, #303030 popovers, #D77757 terracotta accent, #F5F4F0 primary actions,
# zero wasted bottom space, flat matte rendering (no GPU blur), equal-sized full-width divided buttons.
UI_CSS_MOBILE = r"""
/* ============================================================================
   GLOBAL POLISH: MOTION, COLLAPSIBLE RECENTS, EQUAL MODALS & OVERFLOW GUARDS
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; overscroll-behavior-y: contain; }
.mobile-dock,
.sb-mobile-settings-btn { display: none; }
.app-sheet { display: contents; }
.btn, .icon-btn, .sb-item, .set-nav-btn, .mb-circle-btn, .mb-pill-btn,
.sb-recent-filter-btn, .mdock-item, .chip, .utab, .pager-btn {
  transition: transform 140ms cubic-bezier(0.22, 1, 0.36, 1), background-color 150ms ease,
              border-color 150ms ease, color 150ms ease, opacity 150ms ease;
}
.btn:active:not(:disabled),
.icon-btn:active:not(:disabled),
.mb-circle-btn:active:not(:disabled),
.mb-pill-btn:active:not(:disabled),
.mdock-item:active,
.utab:active,
.pager-btn:active:not(:disabled) { transform: scale(0.96); }
.sw-thumb { transition: transform 220ms cubic-bezier(0.34, 1.56, 0.64, 1), background-color 180ms ease !important; }
/* Modern Recents header + collapsible pill filter */
.sb-section-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.sb-recent-filter-btn { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 999px; border: 0; background: transparent; color: var(--ink-muted); cursor: pointer; }
.sb-recent-filter-btn:hover,
.sb-recent-filter-btn[aria-expanded="true"] { background: var(--bg-surface-2); color: var(--ink-primary); }
.sb-recents-search { max-height: 0; opacity: 0; overflow: hidden; margin: 0 4px; padding: 0 12px; border: 1px solid transparent; border-radius: 999px; background: var(--bg-surface-2); pointer-events: none; transition: max-height 220ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease, margin 200ms ease, border-color 160ms ease; }
.sb-recents-search[data-open="true"] { max-height: 40px; height: 36px; opacity: 1; margin: 4px 4px 10px; border-color: var(--border-subtle); pointer-events: auto; }
.sb-recents-search .search-clear-btn { width: 22px; height: 22px; flex: none; margin-right: -4px; }
input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
.sb-view-all { display: flex !important; align-items: center; justify-content: space-between; padding: 8px 10px !important; border-radius: 10px; }
.sb-view-all:hover { background: var(--bg-surface-2); }
.set-nav-lbl { flex: 1; text-align: left; }
.set-nav-chev { display: none; color: var(--ink-muted); }
.set-mobile-back { display: none; }
/* Equalized modal action buttons everywhere */
.modal-actions { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px !important; }
.modal-actions .btn { width: 100%; min-height: 44px; height: 44px; justify-content: center; border-radius: 999px; }
@keyframes kySlideInRight {
  from { opacity: 0; transform: translate3d(14px, 0, 0); }
  to { opacity: 1; transform: translate3d(0, 0, 0); }
}
/* ============================================================================
   MOBILE & ANDROID COMPLETE REDESIGN (<= 820px) — EXACT CLAUDE APP SYSTEM
   ============================================================================ */
@media (max-width: 820px) {
  :root,
  [data-theme="dark"],
  html.dark {
    --bg-canvas: #0B0B0B;
    --bg-sheet: #191919;
    --bg-sidebar: #111111;
    --bg-surface: #1F1F1F;
    --bg-surface-1: #1A1A1A;
    --bg-surface-2: #2B2B2B;
    --bg-surface-3: #303030;
    --bg-btn-circle: #2F2F2F;
    --bg-scrim: rgba(0, 0, 0, 0.72);
    --border-hairline: rgba(255, 255, 255, 0.07);
    --border-subtle: rgba(255, 255, 255, 0.11);
    --border-medium: rgba(255, 255, 255, 0.15);
    --border-strong: rgba(255, 255, 255, 0.24);
    --ink-primary: #F5F4F0;
    --ink-secondary: #B4B3AE;
    --ink-muted: #82817C;
    --ink-subtle: #555450;
    --btn-primary-bg: #F5F4F0;
    --btn-primary-hover: #FFFFFF;
    --btn-primary-ink: #141413;
    --btn-primary-fg: #141413;
    --accent-brand: #D77757;
    --accent-brand-ink: #E58C6F;
    --accent-brand-soft: rgba(215, 119, 87, 0.16);
    --status-danger: #E56B5E;
    --status-danger-soft: rgba(229, 107, 94, 0.14);
    --status-ok: #63BC94;
    --status-ok-soft: rgba(99, 188, 148, 0.15);
    --safe-bot: env(safe-area-inset-bottom, 0px);
  }
  html[data-android="1"] { --safe-bot: 0px; }
  /* Light mode consistency on mobile */
  html.light,
  [data-theme="light"] { --bg-canvas: #FAF9F5; --bg-sheet: #FFFFFF; --bg-btn-circle: #ECEAE2; --safe-bot: env(safe-area-inset-bottom, 0px); }
  html[data-android="1"].light { --safe-bot: 0px; }
  /* Hide scrollbars cleanly like a native app */
  html, body, * { scrollbar-width: none !important; -ms-overflow-style: none !important; }
  html::-webkit-scrollbar, body::-webkit-scrollbar, *::-webkit-scrollbar { display: none !important; width: 0 !important; height: 0 !important; }
  /* Exact viewport fit — ZERO wasted bottom space */
  html, body { height: 100dvh !important; max-height: 100dvh !important; margin: 0 !important; padding: 0 !important; overflow: hidden !important; background: var(--bg-canvas) !important; }
  .app-shell { display: flex !important; flex-direction: column !important; height: 100dvh !important; max-height: 100dvh !important; width: 100% !important; overflow: hidden !important; background: var(--bg-canvas) !important; }
  .app-main { display: flex !important; flex-direction: column !important; flex: 1 1 auto !important; min-height: 0 !important; width: 100% !important; overflow: hidden !important; background: var(--bg-canvas) !important; }
  /* Claude-style rounded main sheet under header bar (matte, no GPU blur) */
  .app-sheet { display: block !important; flex: 1 1 auto !important; min-height: 0 !important; overflow-y: auto !important; overflow-x: hidden !important; -webkit-overflow-scrolling: touch; background: var(--bg-sheet) !important; border-top-left-radius: 24px !important; border-top-right-radius: 24px !important; padding: 0 0 calc(68px + var(--safe-bot)) !important; }
  body[data-page="settings"] .app-sheet { background: var(--bg-canvas) !important; border-radius: 0 !important; }
  .page, .ws-shell, .page.wide { min-width: 0 !important; max-width: 100% !important; height: auto !important; overflow: visible !important; padding: 14px 14px 18px !important; margin: 0 !important; }
  /* Page headers — crisp Claude hierarchy & full-width action pills */
  .page-head { display: flex !important; flex-direction: column !important; align-items: stretch !important; gap: 12px !important; margin-bottom: 14px !important; }
  .page-title { font-family: var(--font-serif) !important; font-size: 28px !important; font-weight: 500 !important; letter-spacing: -0.02em !important; line-height: 1.15 !important; color: var(--ink-primary) !important; margin: 0 !important; }
  .page-sub { font-size: 13.5px !important; line-height: 1.4 !important; color: var(--ink-secondary) !important; margin: 4px 0 0 !important; }
  .page-actions { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)) !important; gap: 8px !important; width: 100% !important; }
  .page-actions .btn { width: 100% !important; height: 44px !important; min-height: 44px !important; }
  .page-actions .icon-btn:not(.hidden) { width: 100% !important; height: 44px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-subtle) !important; }
  /* Empty state — clean centered editorial look like Claude home */
  .empty, .ws-empty { padding: 36px 20px !important; min-height: 180px !important; display: flex !important; flex-direction: column !important; align-items: center !important; justify-content: center !important; text-align: center !important; gap: 10px !important; }
  .empty h3, .ws-empty h3 { font-family: var(--font-serif) !important; font-size: 21px !important; font-weight: 500 !important; color: var(--ink-primary) !important; letter-spacing: -0.015em !important; margin: 0 !important; }
  .empty p, .ws-empty p { font-size: 13.5px !important; color: var(--ink-muted) !important; max-width: 280px !important; margin: 0 !important; }
  /* Claude-style Top Bar: flat solid #0B0B0B, circular 42px buttons, pill-paired right group */
  .mobile-bar { flex: 0 0 auto !important; position: relative !important; top: auto !important; z-index: 40 !important; height: 58px !important; padding: 8px 14px !important; display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 10px !important; background: var(--bg-canvas) !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; border-bottom: 0 !important; }
  .mb-circle-btn { width: 42px !important; height: 42px !important; min-width: 42px !important; min-height: 42px !important; border-radius: 999px !important; background: var(--bg-btn-circle) !important; border: 1px solid var(--border-hairline) !important; color: var(--ink-primary) !important; display: inline-flex !important; align-items: center !important; justify-content: center !important; padding: 0 !important; flex: 0 0 42px !important; }
  .mb-pill-group { display: inline-flex !important; align-items: center !important; height: 42px !important; padding: 2px !important; gap: 2px !important; border-radius: 999px !important; background: var(--bg-btn-circle) !important; border: 1px solid var(--border-hairline) !important; flex: 0 0 auto !important; }
  .mb-pill-btn { width: 38px !important; height: 38px !important; min-width: 38px !important; min-height: 38px !important; border-radius: 999px !important; background: transparent !important; border: 0 !important; color: var(--ink-primary) !important; display: inline-flex !important; align-items: center !important; justify-content: center !important; padding: 0 !important; }
  .mb-spacer { width: 42px; height: 42px; flex: 0 0 42px; }
  .mb-page-title { font-size: 17px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary); }
  .mobile-bar .sb-brand { display: inline-flex !important; align-items: center !important; gap: 9px !important; text-decoration: none !important; }
  .mobile-bar .sb-brand .brand-avatar { width: 28px !important; height: 28px !important; border-radius: 999px !important; object-fit: cover !important; }
  .mobile-bar .sb-brand .sb-wordmark { font-family: var(--font-serif) !important; font-size: 20px !important; font-weight: 500 !important; letter-spacing: -0.02em !important; color: var(--ink-primary) !important; }
  /* Claude-style Bottom Navigation Dock — flush bottom, matte solid, 4 equal full-width items */
  .mobile-dock { position: fixed !important; left: 0 !important; right: 0 !important; bottom: 0 !important; z-index: 45 !important; display: grid !important; grid-template-columns: repeat(4, minmax(0, 1fr)) !important; align-items: center !important; gap: 6px !important; height: calc(64px + var(--safe-bot)) !important; padding: 8px 12px calc(8px + var(--safe-bot)) !important; background: var(--bg-sheet) !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; border-top: 1px solid var(--border-hairline) !important; }
  body[data-page="settings"] .mobile-dock { background: var(--bg-canvas) !important; }
  .mdock-item { display: flex !important; flex-direction: column !important; align-items: center !important; justify-content: center !important; gap: 2px !important; height: 46px !important; width: 100% !important; min-width: 0 !important; border-radius: 999px !important; color: var(--ink-muted) !important; font-size: 11px !important; font-weight: 500 !important; text-decoration: none !important; background: transparent !important; }
  .mdock-item.active { background: var(--bg-surface-2) !important; color: var(--ink-primary) !important; }
  .mdock-item svg { width: 19px !important; height: 19px !important; }
  /* Sidebar Drawer — Pure #111111 Claude drawer */
  .scrim { display: block !important; position: fixed !important; inset: 0 !important; z-index: 200 !important; background: var(--bg-scrim) !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; opacity: 0 !important; visibility: hidden !important; pointer-events: none !important; transition: opacity 220ms ease, visibility 220ms ease !important; }
  .app-shell.mobile-open .scrim,
  .app-shell[data-mobile-sidebar="open"] .scrim,
  body.nav-open .scrim { opacity: 1 !important; visibility: visible !important; pointer-events: auto !important; }
  .sidebar { position: fixed !important; top: 0 !important; bottom: 0 !important; left: 0 !important; z-index: 210 !important; height: 100dvh !important; max-height: 100dvh !important; width: min(84vw, 316px) !important; background: var(--bg-sidebar) !important; border-right: 1px solid var(--border-hairline) !important; box-shadow: none !important; transform: translate3d(-104%, 0, 0) !important; transition: transform 260ms cubic-bezier(0.22, 1, 0.36, 1) !important; will-change: transform; backface-visibility: hidden; display: flex !important; flex-direction: column !important; padding: 14px 12px calc(12px + var(--safe-bot)) !important; visibility: hidden !important; pointer-events: none !important; }
  .app-shell.mobile-open .sidebar,
  .app-shell[data-mobile-sidebar="open"] .sidebar,
  body.nav-open .sidebar { transform: translate3d(0, 0, 0) !important; box-shadow: 18px 0 48px rgba(0, 0, 0, 0.55) !important; visibility: visible !important; pointer-events: auto !important; }
  .sidebar .sb-head { padding: 4px 8px 12px !important; flex: 0 0 auto !important; display: flex !important; align-items: center !important; justify-content: space-between !important; }
  .sidebar .sb-brand .brand-avatar { width: 30px !important; height: 30px !important; border-radius: 999px !important; object-fit: cover !important; }
  .sidebar .sb-wordmark { font-family: var(--font-serif) !important; font-size: 26px !important; font-weight: 500 !important; letter-spacing: -0.025em !important; color: var(--ink-primary) !important; }
  .sidebar .sb-toggle { display: none !important; }
  .sidebar .sb-cta { flex: 0 0 auto !important; margin-bottom: 10px !important; }
  .sidebar .sb-nav { flex: 0 0 auto !important; display: flex !important; flex-direction: column !important; gap: 2px !important; }
  .sidebar .sb-section { flex: 1 1 auto !important; min-height: 0 !important; overflow-y: auto !important; margin-top: 10px !important; margin-bottom: 0 !important; padding-top: 8px !important; border-top: 1px solid var(--border-hairline) !important; }
  .sidebar .sb-item { min-height: 44px !important; height: 44px !important; width: 100% !important; border-radius: 14px !important; padding: 0 12px !important; font-size: 15px !important; gap: 12px !important; }
  .sidebar .sb-item.active { background: var(--bg-surface-2) !important; color: var(--ink-primary) !important; }
  .sidebar .sb-item-primary { border-radius: 999px !important; background: var(--btn-primary-bg) !important; color: var(--btn-primary-ink) !important; font-weight: 600 !important; justify-content: center !important; }
  .sidebar .sb-item-primary .sb-plus { background: transparent !important; color: inherit !important; }
  .sidebar .sb-kbd { display: none !important; }
  .sidebar .sb-section-head { font-size: 12.5px !important; font-weight: 500 !important; color: var(--ink-muted) !important; padding: 4px 10px 6px !important; text-transform: none !important; letter-spacing: 0 !important; }
  .sidebar .sb-foot { flex: 0 0 auto !important; margin-top: 8px !important; padding: 12px 2px 0 !important; border-top: 1px solid var(--border-hairline) !important; display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 10px !important; }
  .sb-mobile-settings-btn,
  .sidebar .sb-foot-actions .icon-btn { display: inline-flex !important; align-items: center !important; justify-content: center !important; width: 44px !important; height: 44px !important; border-radius: 999px !important; background: var(--bg-btn-circle) !important; border: 1px solid var(--border-hairline) !important; color: var(--ink-primary) !important; flex: 0 0 44px !important; }
  .sidebar .sb-status-pill { flex: 1 1 auto !important; min-width: 0 !important; height: 44px !important; padding: 0 14px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; justify-content: center !important; }
  /* Global equal-sized pill buttons — EVERY button aligned & identical height */
  .btn { height: 44px !important; min-height: 44px !important; border-radius: 999px !important; padding: 0 16px !important; font-size: 13.5px !important; font-weight: 500 !important; justify-content: center !important; align-items: center !important; white-space: nowrap !important; }
  .btn.sm { height: 44px !important; min-height: 44px !important; padding: 0 14px !important; font-size: 13px !important; }
  .btn.lg { height: 46px !important; min-height: 46px !important; padding: 0 20px !important; font-size: 14.5px !important; }
  .btn.primary, .btn-primary { background: var(--btn-primary-bg) !important; color: var(--btn-primary-ink) !important; border-color: transparent !important; font-weight: 600 !important; }
  .btn.danger { color: var(--status-danger) !important; border-color: color-mix(in srgb, var(--status-danger) 38%, transparent) !important; }
  /* Claude-style Composer Bar: 3 EQUAL full-width pill buttons on ONE row (no orphan!) */
  .composer { display: flex !important; flex-direction: column !important; align-items: stretch !important; border-radius: 24px !important; padding: 10px 12px 12px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-subtle) !important; gap: 10px !important; box-shadow: none !important; }
  .composer .composer-ico { display: none !important; }
  .composer input { width: 100% !important; height: 44px !important; font-size: 15px !important; padding: 0 12px !important; border-radius: 14px !important; background: var(--bg-sheet) !important; border: 1px solid var(--border-hairline) !important; }
  .composer-actions { display: grid !important; grid-template-columns: repeat(3, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important; }
  .composer-actions .btn { width: 100% !important; height: 44px !important; min-height: 44px !important; padding: 0 10px !important; }
  .composer-hint { font-size: 12px !important; color: var(--ink-muted) !important; margin: 6px 4px 0 !important; text-align: center !important; }
  /* Stats Card — clean divided 2x2 rounded card with hairline crossbars */
  .stats { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 0 !important; margin: 14px 0 16px !important; border-radius: 20px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; overflow: hidden !important; }
  .stat { padding: 14px 16px !important; border: 0 !important; border-right: 1px solid var(--border-hairline) !important; border-bottom: 1px solid var(--border-hairline) !important; border-radius: 0 !important; background: transparent !important; min-width: 0 !important; }
  .stat:nth-child(2n) { border-right: 0 !important; }
  .stat:nth-last-child(-n+2) { border-bottom: 0 !important; }
  /* Toolbar, Filter Tabs & Action Grids — ZERO orphan half-width buttons */
  .toolbar { display: flex !important; flex-direction: column !important; align-items: stretch !important; gap: 10px !important; margin-bottom: 12px !important; }
  .toolbar .tb-group { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important; }
  .toolbar .tb-group .utabs,
  .toolbar .tb-group .sel-count,
  .toolbar .tb-group .search-field { grid-column: 1 / -1 !important; width: 100% !important; }
  .utabs { display: flex !important; align-items: center !important; gap: 4px !important; overflow-x: auto !important; padding: 4px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; }
  .utab { flex: 1 0 auto !important; height: 36px !important; min-height: 36px !important; padding: 0 12px !important; border-radius: 999px !important; font-size: 13px !important; white-space: nowrap !important; justify-content: center !important; }
  .utab.active { background: var(--bg-surface-2) !important; color: var(--ink-primary) !important; }
  .toolbar .tb-group .search-field { height: 44px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-subtle) !important; padding: 0 14px !important; }
  .toolbar .tb-group .sel-wrap,
  .toolbar .tb-group select { width: 100% !important; height: 44px !important; min-height: 44px !important; border-radius: 999px !important; }
  /* Orphan guard: if an odd number of buttons lands in a 2-col grid, last spans full width */
  .toolbar .tb-group[data-when="select"] .btn:last-child:nth-child(odd),
  .row-ctl[style*="display:flex"] > .btn:last-child:nth-child(odd),
  #resultBody .cluster > .btn:last-child:nth-child(odd),
  .modal-actions > .btn:last-child:nth-child(odd),
  .chips > .chip:last-child:nth-child(odd),
  .t-actions > .btn:last-child:nth-child(odd) { grid-column: 1 / -1 !important; }
  .toolbar .tb-group .btn,
  .toolbar .btn,
  .row-ctl .btn,
  .row-ctl a.btn,
  #resultBody .cluster .btn,
  .t-actions .btn,
  .insp-act-grid .btn,
  .up-res-grid .btn { width: 100% !important; height: 44px !important; min-height: 44px !important; justify-content: center !important; }
  .row-ctl { width: 100%; }
  .row-ctl[style*="display:flex"],
  #resultBody .cluster,
  .t-actions,
  .insp-act-grid,
  .up-res-grid { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important; }
  /* Divided list cards (queue, library) matching Claude grouped card rhythm */
  .list-card { border-radius: 20px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; overflow: hidden !important; }
  .list-card .job { padding: 14px 16px !important; border-bottom: 1px solid var(--border-hairline) !important; }
  .list-card .job:last-child { border-bottom: 0 !important; }
  /* Search Drawer & Custom URL Card — crisp 2x2 equal filter grid */
  .drawer { background: var(--bg-sheet) !important; border-left: 0 !important; border-top-left-radius: 24px !important; border-top-right-radius: 24px !important; }
  .sr-top { padding: 14px 14px 10px !important; border-bottom: 1px solid var(--border-hairline) !important; }
  .sr-filters { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important; margin-top: 10px !important; }
  .sr-filters .sel-wrap,
  .sr-filters select,
  .sr-filters .btn { width: 100% !important; min-width: 0 !important; height: 44px !important; min-height: 44px !important; border-radius: 999px !important; justify-content: center !important; }
  .sr-custom-row { display: grid !important; grid-template-columns: 1fr auto !important; gap: 8px !important; align-items: center !important; }
  .sr-custom-row .input { height: 44px !important; border-radius: 999px !important; }
  .sr-custom-row .btn { height: 44px !important; min-height: 44px !important; padding: 0 18px !important; }
  .sr-foot, .pager { display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 10px !important; padding: 10px 14px calc(10px + var(--safe-bot)) !important; border-top: 1px solid var(--border-hairline) !important; }
  .pager-btn { width: 44px !important; height: 44px !important; min-width: 44px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; }
  /* Elevated menus & modals — exact Claude #303030 popover feel */
  .menu-pop, .sel-pop, .spop { background: var(--bg-surface-3) !important; border: 1px solid var(--border-subtle) !important; border-radius: 20px !important; box-shadow: 0 18px 44px rgba(0, 0, 0, 0.55) !important; }
  .modal-dialog, .ck-dialog { border-radius: 24px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-subtle) !important; box-shadow: 0 24px 64px rgba(0, 0, 0, 0.65) !important; }
  /* Cards & Overflow guards across ALL pages */
  .form-card, .panel, .dropzone, .field, .row, .row-main, .t-card, .ws-card { min-width: 0 !important; max-width: 100% !important; }
  .form-card { padding: 16px !important; border-radius: 20px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; overflow: hidden; }
  .form-card-head { align-items: flex-start !important; gap: 12px !important; }
  .form-card-title, .form-card-sub, .dz-title, .dz-sub, .form-hint,
  .row-desc, .mono, .hash, #storage, .t-title { overflow-wrap: anywhere !important; word-break: break-word !important; max-width: 100% !important; }
  .dropzone { padding: 20px 14px !important; border-radius: 18px !important; gap: 10px !important; }
  .dz-actions { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important; }
  .dz-actions .btn { width: 100% !important; }
  .up-chosen { display: flex !important; align-items: center !important; gap: 8px !important; min-width: 0 !important; width: 100% !important; }
  .up-chosen .nm { flex: 1 1 auto !important; min-width: 0 !important; overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important; }
  .form-row-2 { grid-template-columns: 1fr !important; gap: 12px !important; }
  .chips { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important; }
  .chips .chip { width: 100% !important; height: 42px !important; min-height: 42px !important; justify-content: center !important; border-radius: 999px !important; }
  .form-foot { display: flex !important; flex-direction: column !important; align-items: stretch !important; gap: 10px !important; padding-top: 12px !important; }
  .form-foot .btn { width: 100% !important; height: 46px !important; min-height: 46px !important; }
  /* Mobile Settings — EXACT Claude Grouped Cards (#1F1F1F on #0B0B0B) + Smooth Drill-Down */
  body[data-page="settings"] .page-head { margin-bottom: 12px !important; gap: 10px !important; }
  body[data-page="settings"] .page-title { font-family: var(--font-sans) !important; font-size: 30px !important; font-weight: 600 !important; letter-spacing: -0.025em !important; }
  body[data-page="settings"] .page-sub { display: none; }
  body[data-page="settings"] #modeBtn { width: 100%; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 16px !important; height: 46px !important; min-height: 46px !important; }
  body[data-page="settings"] .set-rail { position: static !important; margin: 0 !important; padding: 0 !important; background: transparent !important; border-bottom: 0 !important; -webkit-backdrop-filter: none !important; backdrop-filter: none !important; gap: 14px !important; }
  body[data-page="settings"] .set-search-wrap .search-field { height: 44px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; padding: 0 14px !important; }
  body[data-page="settings"] .set-nav { display: flex !important; flex-direction: column !important; gap: 0 !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 18px !important; padding: 0 !important; overflow: hidden !important; }
  body[data-page="settings"] .set-nav-sep { display: block !important; height: 12px !important; background: var(--bg-canvas) !important; border-top: 1px solid var(--border-hairline); border-bottom: 1px solid var(--border-hairline); }
  body[data-page="settings"] .set-nav-btn { width: 100% !important; height: 54px !important; min-height: 54px !important; padding: 0 16px !important; border-radius: 0 !important; background: transparent !important; border: 0 !important; border-bottom: 1px solid var(--border-hairline) !important; display: flex !important; align-items: center !important; gap: 14px !important; font-size: 15.5px !important; color: var(--ink-primary) !important; }
  body[data-page="settings"] .set-nav-btn:last-child { border-bottom: 0 !important; }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger) !important; }
  body[data-page="settings"] .set-nav-btn.active { background: var(--bg-surface-2) !important; }
  body[data-page="settings"] .set-nav-chev { display: inline-flex !important; align-items: center; opacity: 0.6; }
  body[data-page="settings"].mobile-set-list .set-pane { display: none !important; }
  body[data-page="settings"].mobile-set-detail .page-head,
  body[data-page="settings"].mobile-set-detail .set-rail { display: none !important; }
  body[data-page="settings"].mobile-set-detail .set-pane { display: block !important; animation: kySlideInRight 200ms cubic-bezier(0.22, 1, 0.36, 1); }
  body[data-page="settings"].mobile-set-detail .set-mobile-back { display: flex !important; align-items: center; margin-bottom: 12px; }
  body[data-page="settings"] .set-back-btn { padding: 0 16px 0 10px !important; height: 40px !important; min-height: 40px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 999px !important; }
  body[data-page="settings"] .set-rows { background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 18px !important; padding: 4px 16px !important; }
  body[data-page="settings"] .set-rows .row { padding: 14px 0 !important; border-bottom: 1px solid var(--border-hairline) !important; }
  body[data-page="settings"] .set-rows .row:last-child { border-bottom: 0 !important; }
  body[data-page="settings"] .set-section-title { font-size: 22px !important; font-weight: 600 !important; }
}
@media (prefers-reduced-motion: reduce) {
  .sidebar, .scrim, .sb-recents-search, .btn, .icon-btn, .sw-thumb, .mdock-item, .utab, .pager-btn { animation: none !important; transition: none !important; }
}
"""
