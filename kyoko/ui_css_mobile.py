# kyoko/ui_css_mobile.py — Phone layer (<= 899px) for the app shell, matched to the Claude Android app:
# black canvas with a rounded content sheet, grey circle buttons (joined pairs for related actions), icon-only
# dock with a pill indicator, Claude-style drawer, stacked Settings cards and an anchored popover menu.
# No blur or will-change (kept off for smooth scrolling on Android WebView). Page layouts: ui_css_mobile_pages.py.

UI_CSS_MOBILE = r"""
/* ============================================================================
   ALL WIDTHS: shared pieces (phone-only elements start hidden)
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; }
html.is-android-app body { font-family: var(--font-ui); }
html.is-android-app body { font-optical-sizing: auto; }
:root { --bg-sheet: var(--bg-canvas); --m-circle: var(--bg-surface-2); }
.mobile-dock, .sb-more, .sb-fab, .sheet-head, .sheet-hint, .sheet-scrim, .mb-back { display: none; }
.set-nav-group { display: contents; }
.set-nav-lbl { flex: 1; text-align: left; }
.set-nav-chev, .set-mobile-back { display: none; }
.set-legal-group { display: none; }
.sb-section-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.sb-recent-filter-btn { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 999px; border: 0; background: transparent; color: var(--ink-muted); cursor: pointer; }
.sb-recent-filter-btn:hover, .sb-recent-filter-btn[aria-expanded="true"] { background: var(--bg-surface-2); color: var(--ink-primary); }
.sb-recents-search { max-height: 0; opacity: 0; overflow: hidden; margin: 0 4px; padding: 0 12px; border: 1px solid transparent; border-radius: 999px; background: var(--bg-surface-2); pointer-events: none; transition: max-height 220ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease, margin 200ms ease, border-color 160ms ease; }
.sb-recents-search[data-open="true"] { max-height: 40px; height: 36px; opacity: 1; margin: 4px 4px 10px; border-color: var(--border-subtle); pointer-events: auto; }
.sb-recents-search .search-clear-btn { width: 22px; height: 22px; flex: none; margin-right: -4px; }
input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
.sb-view-all { display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; border-radius: 10px; }
.sb-view-all[hidden] { display: none; }
.sb-view-all:hover { background: var(--bg-surface-2); }
.modal-actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.modal-actions .btn { width: 100%; min-height: 44px; justify-content: center; border-radius: 999px; }
.sw-thumb { transition: transform 220ms cubic-bezier(0.34, 1.56, 0.64, 1), background-color 180ms ease; }
@keyframes kySlideInRight { from { opacity: 0; transform: translateX(14px); } to { opacity: 1; transform: none; } }
@keyframes kySheetIn { from { opacity: 0; transform: translateY(16px); } to { opacity: 1; transform: none; } }

/* ============================================================================
   PHONE LAYER
   ============================================================================ */
@media (max-width: 899px) {
  /* Colours sampled from the Claude Android app (dark): canvas, sheet, cards, pills, circles, popover */
  html.dark, html[data-theme="dark"] {
    --bg-canvas: #0B0B0B; --bg-sheet: #191919; --bg-sidebar: #111111; --bg-surface: #1F1F1F; --bg-surface-1: #1B1B1B; --bg-surface-2: #2A2A2A; --bg-surface-3: #313131; --m-circle: #2F2F2F; --bg-scrim: rgba(0, 0, 0, 0.62);
    --border-hairline: rgba(255, 255, 255, 0.06); --border-subtle: rgba(255, 255, 255, 0.10); --border-medium: rgba(255, 255, 255, 0.15); --border-strong: rgba(255, 255, 255, 0.24);
    --ink-primary: #F5F5F5; --ink-secondary: #B4B4B4; --ink-muted: #8C8C8C; --ink-subtle: #5A5A5A;
    --btn-primary-bg: #EFEFEF; --btn-primary-hover: #FFFFFF; --btn-primary-ink: #111111; --btn-primary-fg: #111111; --accent-brand: #D97757; --m-pop: #303030;
  }
  :root {
    --m-ctl: 46px; --m-pad: 16px; --m-gap: 8px; --m-card: 20px; --m-sheet-r: 28px; --m-bar: 54px; --m-dock: 58px; --m-pair-w: 54px; --kb: 0px; --safe-bottom: env(safe-area-inset-bottom, 0px);
    --m-bar-total: calc(var(--m-bar) + env(safe-area-inset-top, 0px));
    --m-dock-total: calc(var(--m-dock) + var(--safe-bottom));
    --m-ease: cubic-bezier(0.22, 1, 0.36, 1); --m-pop: var(--bg-surface);
  }
  html.is-android-app { --safe-bottom: 0px; }
  html, body { overscroll-behavior-y: none; background: var(--bg-canvas); }

  /* ---------- Typography: Anthropic Serif by default, switchable in Settings -> Appearance ---------- */
  body { font-family: var(--font-ui); font-optical-sizing: auto; }
  .mono, code, pre, .stat-val, .job-speed, .job-pct, .job-meta { font-variant-numeric: tabular-nums; }
  .mono, code, pre, kbd, .inline-code { font-family: var(--font-mono); }

  /* ---------- Toggle switch: Claude blue track, 50x30 pill, white glide thumb ---------- */
  .sw { display: inline-flex; align-items: center; width: 50px; height: 30px; -webkit-tap-highlight-color: transparent; }
  .sw-track { background: var(--accent-toggle-off); border: 0; transition: background-color 200ms var(--ease-out); }
  .sw-thumb { top: 3px; left: 3px; width: 24px; height: 24px; background: #fff; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.32); transition: transform 240ms var(--ease-spring), width 160ms var(--ease-out); }
  .sw input:checked + .sw-track { background: var(--accent-toggle); border: 0; }
  .sw input:checked ~ .sw-thumb { transform: translate3d(20px, 0, 0); background: #fff; }
  .sw input:active ~ .sw-thumb { width: 27px; }
  .sw input:checked:active ~ .sw-thumb { transform: translate3d(17px, 0, 0); }
  .sw input:focus-visible + .sw-track { outline: 2px solid var(--accent-toggle); outline-offset: 2px; }
  * { scrollbar-width: none; -ms-overflow-style: none; }
  *::-webkit-scrollbar { display: none; width: 0; height: 0; }
  .app-shell { display: block; height: 100vh; height: 100dvh; }
  .app-main { overflow-x: hidden; scroll-behavior: auto; background: var(--bg-canvas); }
  /* The page is a rounded sheet that fills the rest of the screen (no dead space under short content) */
  .app-shell .page, .app-shell .page.wide { max-width: none; margin: 0; min-height: calc(100vh - var(--m-bar-total)); min-height: calc(100dvh - var(--m-bar-total)); padding: 20px max(var(--m-pad), env(safe-area-inset-right, 0px)) calc(var(--m-dock-total) + 24px) max(var(--m-pad), env(safe-area-inset-left, 0px)); border-radius: var(--m-sheet-r) var(--m-sheet-r) 0 0; background: var(--bg-sheet); animation: none; transform: none; }
  .app-shell .page, .app-shell .ws-shell, .app-shell .panel, .app-shell .form-card, .app-shell .row, .app-shell .row-main { min-width: 0; }
  .app-shell .page-head { margin-bottom: 14px; }
  .app-shell .empty { padding: 36px 12px; min-height: 0; }
  .app-shell .empty h3 { font-size: 21px; }

  /* ---------- Top bar: [menu] title ........ [actions]; joined pairs like the Claude app ---------- */
  .app-shell .mobile-bar { display: flex; align-items: center; gap: var(--m-gap); position: sticky; top: 0; z-index: 40; height: var(--m-bar-total); padding: env(safe-area-inset-top, 0px) max(12px, env(safe-area-inset-right, 0px)) 0 max(12px, env(safe-area-inset-left, 0px)); background: var(--bg-canvas); border: 0; }
  .app-shell .mobile-bar [hidden] { display: none; }
  .app-shell .mb-circle-btn { display: inline-flex; align-items: center; justify-content: center; flex: 0 0 var(--m-ctl); width: var(--m-ctl); height: var(--m-ctl); min-width: var(--m-ctl); min-height: var(--m-ctl); padding: 0; border-radius: 50%; background: var(--m-circle); border: 0; color: var(--ink-primary); text-decoration: none; }
  .app-shell .mb-circle-btn.is-danger { color: var(--status-danger); }
  .app-shell .mb-actions { display: flex; align-items: center; gap: 8px; flex: none; margin-left: auto; }
  .app-shell .mb-pair { display: inline-flex; align-items: center; gap: 4px; }
  .app-shell .mb-pair .mb-circle-btn { flex-basis: var(--m-pair-w); width: var(--m-pair-w); }
  .app-shell .mb-pair .mb-circle-btn:first-child { border-radius: 23px 7px 7px 23px; }
  .app-shell .mb-pair .mb-circle-btn:last-child { border-radius: 7px 23px 23px 7px; }
  .app-shell .mb-search { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 10px; height: 44px; padding: 0 8px 0 14px; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); }
  .app-shell .mb-search input { flex: 1 1 auto; min-width: 0; height: 100%; padding: 0; border: 0; outline: none; background: transparent; color: var(--ink-primary); font: inherit; font-size: 16px; }
  .app-shell .mb-search input::placeholder { color: var(--ink-muted); }
  .app-shell .mb-search-ico { display: inline-flex; flex: none; }
  .app-shell .mb-search-clear { display: inline-flex; align-items: center; justify-content: center; flex: none; width: 30px; height: 30px; border: 0; border-radius: 50%; background: transparent; color: var(--ink-secondary); }
  .app-shell .mb-search:focus-within { box-shadow: inset 0 0 0 1px var(--border-strong); }
  .app-shell .mb-actions .ky-kebab { display: inline-flex; }
  .app-shell .mb-title { flex: 1 1 auto; min-width: 0; margin: 0 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 21px; font-weight: 600; letter-spacing: -0.01em; color: var(--ink-primary); }
  .app-shell .mb-title.mb-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; }
  .app-shell .mb-brand .brand-avatar { width: 32px; height: 32px; border-radius: 10px; flex: none; }
  .app-shell .mb-brand .sb-wordmark { font-size: 24px; font-weight: 500; letter-spacing: -0.02em; }
  .app-shell .mb-back { display: none; }
  body[data-page="settings"].mobile-set-detail .app-shell .mb-back { display: inline-flex; }
  body[data-page="settings"].mobile-set-detail #mbSetSearch { display: none; }
  @media (max-width: 380px) { .app-shell .mb-brand .sb-wordmark { display: none; } }

  /* ---------- Dock: flush 58px bar, grey pill + filled icon on the active tab (Claude parity) ---------- */
  .app-shell .mobile-dock { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); align-items: center; position: fixed; left: 0; right: 0; bottom: 0; z-index: 45; height: var(--m-dock-total); padding: 6px 14px calc(6px + var(--safe-bottom)); background: var(--bg-sheet); border: 0; }
  body[data-page="settings"] .app-shell .mobile-dock { background: var(--bg-canvas); }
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

  /* ---------- Equal-height controls: white primary, grey secondary ---------- */
  .app-shell .btn, .app-shell .btn.sm, .app-shell .btn.lg { height: var(--m-ctl); min-height: var(--m-ctl); padding: 0 18px; gap: 8px; border: 0; border-radius: 999px; justify-content: center; background: var(--bg-surface-2); color: var(--ink-primary); font-size: 15px; font-weight: 500; white-space: nowrap; }
  .app-shell .btn.lg { height: 50px; min-height: 50px; font-size: 16px; }
  .app-shell .btn.primary, .app-shell .btn-primary { background: var(--btn-primary-bg); color: var(--btn-primary-ink); }
  .app-shell .btn.danger { color: var(--status-danger); }
  .app-shell .btn:disabled { opacity: 0.42; }
  .app-shell .btn.ghost, .app-shell .btn-ghost { background: transparent; }
  .app-shell .icon-btn { min-width: 40px; min-height: 40px; }
  .app-shell .search-field { height: var(--m-ctl); padding: 0 16px; border-radius: 999px; background: var(--bg-surface); border: 1px solid var(--border-subtle); }
  .app-shell .search-field.block { width: 100%; }
  .app-shell .input, .app-shell .kdd-trigger { height: var(--m-ctl); border-radius: 16px; background: var(--bg-surface); border: 1px solid var(--border-subtle); }
  .app-shell textarea.input { height: auto; padding-top: 12px; }
  .app-shell .kdd { display: block; width: 100%; min-width: 0; }
  .app-shell .kdd-trigger { width: 100%; padding: 0 16px; border-radius: 999px; }
  .app-shell .pill, .app-shell .badge { min-height: 24px; font-size: 12px; }
  .btn:active:not(:disabled), .icon-btn:active:not(:disabled), .mb-circle-btn:active { transform: scale(0.96); }

  /* ---------- Menus: Claude-style rounded popover; dropdown lists slide up as a sheet ---------- */
  .menu-pop { min-width: 236px; max-width: calc(100vw - 24px); padding: 10px; border-radius: 30px; background: var(--m-pop); box-shadow: 0 18px 50px rgba(0, 0, 0, 0.55); }
  .menu-pop .menu-item { height: 54px; padding: 0 14px; gap: 16px; border-radius: 18px; font-size: 17px; color: var(--ink-primary); }
  .menu-pop .menu-item svg { width: 22px; height: 22px; flex: none; }
  .menu-pop .menu-item:active { background: rgba(255, 255, 255, 0.07); }
  .menu-pop .menu-item.danger { color: var(--status-danger); }
  .menu-pop .menu-sep { height: 1px; margin: 6px 14px; background: var(--border-medium); }
  .kdd-pop.active { position: fixed; left: 12px !important; right: 12px !important; top: auto !important; bottom: calc(12px + var(--safe-bottom)); width: auto !important; min-width: 0 !important; max-width: none !important; max-height: 62dvh; padding: 10px; overflow-y: auto; border-radius: 30px; background: var(--m-pop); box-shadow: 0 -10px 50px rgba(0, 0, 0, 0.55); z-index: 420; animation: kySheetIn 240ms var(--m-ease); }
  .kdd-pop .kdd-opt { min-height: 54px; padding: 0 16px; border-radius: 18px; font-size: 17px; }

  /* ---------- Settings: stacked cards (big outer corners, small inner), drill-down with back arrow ---------- */
  body[data-page="settings"] .app-shell .page, body[data-page="settings"] .app-shell .page.wide { min-height: 0; padding-top: 4px; border-radius: 0; background: transparent; }
  body[data-page="settings"] .page-head { margin: 4px 0 14px; }
  body[data-page="settings"] .page-head-text { display: none; }
  body[data-page="settings"] .page-actions { width: 100%; }
  body[data-page="settings"] .set-shell { display: block; }
  body[data-page="settings"] .set-rail { position: static; margin: 0; padding: 0; gap: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-search-wrap { margin-bottom: 14px; }
  body[data-page="settings"] .set-nav { display: flex; flex-direction: column; gap: 14px; padding: 0; overflow: visible; }
  body[data-page="settings"] .set-nav-sep { display: none; }
  body[data-page="settings"] .set-nav-group.set-legal-group { display: flex; }
  body[data-page="settings"] .set-nav-group { display: flex; flex-direction: column; gap: 3px; border: 0; background: transparent; }
  body[data-page="settings"] .set-nav-btn { display: flex; align-items: center; gap: 16px; width: 100%; height: 60px; padding: 0 20px; border: 0; border-radius: 8px; background: var(--bg-surface); color: var(--ink-primary); font-size: 17px; }
  body[data-page="settings"] .set-nav-btn:first-child { border-radius: 22px 22px 8px 8px; }
  body[data-page="settings"] .set-nav-btn:last-child { border-radius: 8px 8px 22px 22px; }
  body[data-page="settings"] .set-nav-btn:only-child { border-radius: 22px; }
  body[data-page="settings"] .set-nav-btn svg { width: 22px; height: 22px; }
  body[data-page="settings"] .set-nav-btn:active { background: var(--bg-surface-2); }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger); }
  body[data-page="settings"] .set-nav-chev { display: inline-flex; color: var(--ink-subtle); }
  body[data-page="settings"].mobile-set-list .set-pane { display: none; }
  body[data-page="settings"].mobile-set-detail .page-head, body[data-page="settings"].mobile-set-detail .set-rail, body[data-page="settings"].mobile-set-detail .set-mobile-back { display: none; }
  body[data-page="settings"].mobile-set-detail .set-pane { display: block; animation: kySlideInRight 240ms var(--m-ease); }
  body[data-page="settings"] .set-section-head { margin: 4px 4px 14px; }
  body[data-page="settings"] .set-section-title { display: none; }
  body[data-page="settings"] .set-section-head .row-desc { margin: 0; font-size: 14.5px; }
  body[data-page="settings"] .set-rows { display: flex; flex-direction: column; gap: 4px; padding: 0; border-radius: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-rows .row { padding: 16px 18px; border: 0; border-radius: 16px; background: var(--bg-surface); }
  body[data-page="settings"] .set-rows .row.adv-only[hidden] { display: none; }
  body[data-page="settings"] #modeBtn { width: 100%; height: 56px; justify-content: flex-start; padding: 0 18px; gap: 14px; border-radius: 16px; background: var(--bg-surface); border: 0; font-size: 16px; }
  body[data-page="settings"] .set-search-wrap { display: none; }
  body[data-page="settings"].set-search-open:not(.mobile-set-detail) .set-search-wrap { display: block; }
  body[data-page="settings"] .set-legal-group { margin-top: 6px; }
  body[data-page="settings"] .set-legal-link { text-decoration: none; color: var(--ink-primary); }
}
@media (prefers-reduced-motion: reduce) {
  .sb-recents-search, .btn, .icon-btn, .sw-thumb, .mdock-ico, .kdd-pop, .menu-pop { animation: none; transition: none; }
}
"""
