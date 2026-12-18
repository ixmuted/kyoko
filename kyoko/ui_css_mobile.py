# kyoko/ui_css_mobile.py — Phone layer (<= 899px) for the app shell, matched to the Claude Android app:
# black canvas with a curved rounded content sheet, grey circle buttons, flush 4-tab bottom dock with active pill
# and filled-icon swap, stacked Settings cards, and zero sidebar. No blur or will-change: transform on phone layer.

UI_CSS_MOBILE = r"""
/* ============================================================================
   ALL WIDTHS: shared helpers (phone-only elements start hidden)
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; }
.mobile-dock, .mb-back { display: none; }
.set-nav-group { display: contents; }
.set-nav-lbl { flex: 1; text-align: left; }
.set-nav-chev, .set-mobile-back { display: none; }
input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
.modal-actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
.modal-actions .btn { width: 100%; min-height: 44px; justify-content: center; border-radius: 999px; }
@keyframes kySlideInRight { from { opacity: 0; transform: translate3d(16px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySheetIn { from { opacity: 0; transform: translate3d(0, 14px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }

/* Hide Colab & Google Drive chrome on mobile viewports, touch devices, and Android WebView */
@media (max-width: 899px), (pointer: coarse) {
  #colabBar, .colab-only, .drive-only,
  [data-setting-key="auto_drive"], [data-setting-kind="drive_status"] { display: none !important; }
}
html.is-android-app #colabBar,
html.is-android-app .colab-only,
html.is-android-app .drive-only,
html.is-android-app [data-setting-key="auto_drive"],
html.is-android-app [data-setting-kind="drive_status"] { display: none !important; }

/* ============================================================================
   PHONE LAYER
   ============================================================================ */
@media (max-width: 899px) {
  html.dark, html[data-theme="dark"] {
    --bg-canvas: #0B0B0B; --bg-sheet: #161616; --bg-surface: #1F1F1F; --bg-surface-1: #1B1B1B;
    --bg-surface-2: #2A2A2A; --bg-surface-3: #333333; --bg-elevated: #2A2A2A; --bg-hover: #333333;
    --m-circle: #2A2A2A; --bg-scrim: rgba(0, 0, 0, 0.62);
    --border-hairline: rgba(255, 255, 255, 0.07); --border-subtle: rgba(255, 255, 255, 0.10);
    --border-medium: rgba(255, 255, 255, 0.14); --border-strong: rgba(255, 255, 255, 0.22);
    --ink-primary: #F4F4F2; --ink-secondary: #A1A19E; --ink-muted: #6E6E6B; --ink-subtle: #555552;
    --btn-primary-bg: #EFEFEF; --btn-primary-hover: #FFFFFF; --btn-primary-ink: #111111; --btn-primary-fg: #111111;
    --accent-brand: #D97757; --m-pop: #2B2B2B;
  }
  :root {
    --m-ctl: 42px; --m-pad: 16px; --m-gap: 8px; --m-card: 20px; --m-sheet-r: 26px;
    --m-bar: 54px; --m-dock: 58px; --m-pair-w: 48px; --kb: 0px;
    --safe-bottom: env(safe-area-inset-bottom, 0px);
    --m-bar-total: calc(var(--m-bar) + env(safe-area-inset-top, 0px));
    --m-dock-total: calc(var(--m-dock) + var(--safe-bottom));
    --m-ease: cubic-bezier(0.22, 1, 0.36, 1); --m-pop: var(--bg-surface);
  }
  html.is-android-app { --safe-bottom: 0px; }
  html, body { overscroll-behavior-y: none; background: var(--bg-canvas); }
  * { scrollbar-width: none; -ms-overflow-style: none; }
  *::-webkit-scrollbar { display: none; width: 0; height: 0; }
  .app-shell { display: block; height: 100vh; height: 100dvh; }
  .app-main { overflow-x: hidden; scroll-behavior: auto; background: var(--bg-canvas); padding-bottom: calc(var(--m-dock-total) + 8px); }
  /* Curved rounded content sheet below top bar; animation & transform kept off so fixed sheets anchor cleanly */
  .app-shell .page, .app-shell .page.wide {
    position: relative; max-width: none; margin: 0;
    min-height: calc(100dvh - var(--m-bar-total) - var(--m-dock-total));
    padding: 18px max(var(--m-pad), env(safe-area-inset-right, 0px)) 24px max(var(--m-pad), env(safe-area-inset-left, 0px));
    border-radius: var(--m-sheet-r) var(--m-sheet-r) 0 0; background: var(--bg-sheet);
    animation: none; transform: none; overflow-x: clip;
  }
  .app-shell .page, .app-shell .ws-shell, .app-shell .panel, .app-shell .form-card, .app-shell .row, .app-shell .row-main { min-width: 0; }
  .app-shell .page-head { margin-bottom: 14px; }
  .app-shell .empty { padding: 36px 12px; min-height: 0; }
  .app-shell .empty h3 { font-size: 21px; }

  /* ---------- Top bar: purpose-built per route, zero hamburger ---------- */
  .app-shell .mobile-bar {
    display: flex; align-items: center; gap: var(--m-gap); position: sticky; top: 0; z-index: 40;
    height: var(--m-bar-total); padding: env(safe-area-inset-top, 0px) max(14px, env(safe-area-inset-right, 0px)) 0 max(14px, env(safe-area-inset-left, 0px));
    background: var(--bg-canvas); border: 0;
  }
  .app-shell .mobile-bar [hidden] { display: none; }
  .app-shell .mb-circle-btn {
    display: inline-flex; align-items: center; justify-content: center; flex: 0 0 var(--m-ctl);
    width: var(--m-ctl); height: var(--m-ctl); min-width: var(--m-ctl); min-height: var(--m-ctl);
    padding: 0; border-radius: 50%; background: var(--m-circle); border: 0; color: var(--ink-primary); text-decoration: none;
  }
  .app-shell .mb-circle-btn.is-danger { color: var(--status-danger); }
  .app-shell .mb-actions { display: flex; align-items: center; gap: 8px; flex: none; margin-left: auto; }
  .app-shell .mb-pair { display: inline-flex; align-items: center; gap: 3px; }
  .app-shell .mb-pair .mb-circle-btn:first-child { flex-basis: var(--m-pair-w); width: var(--m-pair-w); border-radius: 21px 7px 7px 21px; }
  .app-shell .mb-pair .mb-circle-btn:last-child { flex-basis: var(--m-pair-w); width: var(--m-pair-w); border-radius: 7px 21px 21px 7px; }
  .app-shell .mb-title { flex: 1 1 auto; min-width: 0; margin: 0 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: var(--font-display); font-size: 22px; font-weight: 600; letter-spacing: -0.01em; color: var(--ink-primary); }
  .app-shell .mb-title.mb-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; }
  .app-shell .mb-brand .brand-avatar { width: 32px; height: 32px; border-radius: 10px; flex: none; }
  .app-shell .mb-brand .sb-wordmark { font-size: 23px; font-weight: 500; letter-spacing: -0.02em; }
  .app-shell .mb-back { display: none; }
  body[data-page="settings"].mobile-set-detail .app-shell .mb-back { display: inline-flex; }
  body[data-page="settings"].mobile-set-detail #mbSetSearch { display: none; }
  /* Claude Chats search pill inside Library top bar */
  .mb-search-pill { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 8px; height: var(--m-ctl); padding: 0 12px 0 14px; border-radius: 999px; background: var(--bg-elevated); }
  .mb-search-ico { display: inline-flex; color: var(--ink-secondary); flex: none; }
  .mb-search-pill input { flex: 1; min-width: 0; height: 100%; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font-family: var(--font-ui); font-size: 15px; }
  .mb-search-pill input::placeholder { color: var(--ink-secondary); }

  /* ---------- Flush Claude Bottom Dock (58px, zero dead gap above Android nav bar) ---------- */
  .app-shell .mobile-dock {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); align-items: center;
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 900;
    height: var(--m-dock-total); padding: 6px 14px calc(6px + var(--safe-bottom));
    background: var(--bg-canvas); border-top: none;
  }
  body.kb-open .app-shell .mobile-dock { display: none; }
  .mdock-item { position: relative; display: flex; align-items: center; justify-content: center; height: 46px; min-width: 0; color: var(--ink-secondary); text-decoration: none; -webkit-tap-highlight-color: transparent; transition: color 160ms var(--ease-out); }
  .mdock-ico { display: inline-flex; align-items: center; justify-content: center; width: 62px; height: 38px; border-radius: 999px; background: transparent; transition: background-color 200ms var(--m-ease), transform 140ms var(--ease-out); }
  .mdock-ico svg { width: 22px; height: 22px; }
  .mdock-item:active .mdock-ico { transform: scale(0.92); }
  .mdock-item.active { color: var(--ink-primary); }
  .mdock-item.active .mdock-ico { background: var(--bg-elevated); color: #FFFFFF; }
  [data-theme="light"] .mdock-item.active .mdock-ico { background: #E8E5DF; color: #141413; }
  .mdock-item .ico-fill { display: none; }
  .mdock-item .ico-line { display: inline-flex; }
  .mdock-item.active .ico-fill { display: inline-flex; }
  .mdock-item.active .ico-line { display: none; }
  .mdock-lbl { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  .mdock-badge { position: absolute; top: 4px; left: calc(50% + 10px); min-width: 17px; height: 17px; padding: 0 5px; display: grid; place-items: center; border-radius: 9px; background: var(--accent-brand); color: #fff; font-size: 10.5px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; box-sizing: border-box; }
  .mdock-badge[hidden] { display: none; }

  /* ---------- Equal-height controls ---------- */
  .app-shell .btn, .app-shell .btn.sm, .app-shell .btn.lg { height: var(--m-ctl); min-height: var(--m-ctl); padding: 0 18px; gap: 8px; border: 0; border-radius: 999px; justify-content: center; background: var(--bg-surface-2); color: var(--ink-primary); font-size: 15px; font-weight: 500; white-space: nowrap; }
  .app-shell .btn.lg { height: 48px; min-height: 48px; font-size: 15.5px; }
  .app-shell .btn.primary, .app-shell .btn-primary { background: var(--btn-primary-bg); color: var(--btn-primary-ink); }
  .app-shell .btn.danger { color: var(--status-danger); }
  .app-shell .btn:disabled { opacity: 0.38; }
  .app-shell .btn.ghost, .app-shell .btn-ghost { background: transparent; }
  .app-shell .icon-btn { min-width: 40px; min-height: 40px; }
  .app-shell .search-field { height: var(--m-ctl); padding: 0 14px; border-radius: 999px; background: var(--bg-surface); border: 1px solid var(--border-hairline); }
  .app-shell .search-field.block { width: 100%; }
  .app-shell .input, .app-shell .kdd-trigger { height: 48px; border-radius: 16px; background: var(--bg-surface); border: 1px solid var(--border-hairline); }
  .app-shell textarea.input { height: auto; padding-top: 12px; }
  .app-shell .kdd { display: block; width: 100%; min-width: 0; }
  .app-shell .kdd-trigger { width: 100%; padding: 0 16px; border-radius: 16px; }
  .app-shell .pill, .app-shell .badge { min-height: 24px; font-size: 12px; }
  .btn:active:not(:disabled), .icon-btn:active:not(:disabled), .mb-circle-btn:active { transform: scale(0.95); }

  /* ---------- Menus & popovers ---------- */
  .menu-pop { min-width: 236px; max-width: calc(100vw - 24px); padding: 8px; border-radius: 22px; background: var(--m-pop); box-shadow: 0 18px 42px rgba(0, 0, 0, 0.55); }
  .menu-pop .menu-item { height: 48px; padding: 0 14px; gap: 14px; border-radius: 14px; font-size: 15.5px; color: var(--ink-primary); }
  .menu-pop .menu-item svg { width: 20px; height: 20px; flex: none; }
  .menu-pop .menu-item:active { background: rgba(255, 255, 255, 0.08); }
  .menu-pop .menu-item.danger { color: var(--status-danger); }
  .menu-pop .menu-sep { height: 1px; margin: 6px 10px; background: var(--border-hairline); }
  .kdd-pop.active { position: fixed; left: 12px !important; right: 12px !important; top: auto !important; bottom: calc(12px + var(--safe-bottom)); width: auto !important; min-width: 0 !important; max-width: none !important; max-height: 62dvh; padding: 8px; overflow-y: auto; border-radius: 24px; background: var(--m-pop); box-shadow: 0 -10px 42px rgba(0, 0, 0, 0.55); z-index: 980; animation: kySheetIn 220ms var(--m-ease); }
  .kdd-pop .kdd-opt { min-height: 48px; padding: 0 16px; border-radius: 14px; font-size: 15.5px; }

  /* ---------- Settings: Claude stacked cards on #0B0B0B canvas, seamless curved inner detail ---------- */
  body[data-page="settings"] .app-shell .page, body[data-page="settings"] .app-shell .page.wide { min-height: 0; padding-top: 6px; border-radius: 0; background: transparent; }
  body[data-page="settings"] .page-head { display: none; }
  body[data-page="settings"] .set-shell { display: block; }
  body[data-page="settings"] .set-rail { position: static; margin: 0; padding: 0; gap: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-search-wrap { margin-bottom: 14px; }
  body[data-page="settings"] .set-nav { display: flex; flex-direction: column; gap: 14px; padding: 0; overflow: visible; }
  body[data-page="settings"] .set-nav-sep { display: none; }
  body[data-page="settings"] .set-nav-group { display: flex; flex-direction: column; gap: 3px; border: 0; background: transparent; }
  body[data-page="settings"] .set-nav-btn,
  body[data-page="settings"] .set-nav-link { display: flex; align-items: center; gap: 16px; width: 100%; height: 58px; padding: 0 18px; border: 0; border-radius: 6px; background: var(--bg-surface); color: var(--ink-primary); font-size: 16.5px; text-decoration: none; cursor: pointer; }
  body[data-page="settings"] .set-nav-group > :first-child { border-radius: 20px 20px 6px 6px; }
  body[data-page="settings"] .set-nav-group > :last-child { border-radius: 6px 6px 20px 20px; }
  body[data-page="settings"] .set-nav-group > :only-child { border-radius: 20px; }
  body[data-page="settings"] .set-nav-btn svg, body[data-page="settings"] .set-nav-link svg { width: 21px; height: 21px; flex: none; }
  body[data-page="settings"] .set-nav-btn:active, body[data-page="settings"] .set-nav-link:active { background: var(--bg-surface-2); }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] { color: var(--danger); }
  body[data-page="settings"] .set-nav-chev { display: none; }
  body[data-page="settings"].mobile-set-list .set-pane { display: none; }
  body[data-page="settings"].mobile-set-detail .set-rail, body[data-page="settings"].mobile-set-detail .set-mobile-back { display: none; }
  body[data-page="settings"].mobile-set-detail .set-pane { display: block; background: transparent; border: 0; padding: 0; animation: kySlideInRight 220ms var(--m-ease); }
  body[data-page="settings"] .set-section-head { margin: 4px 4px 12px; }
  body[data-page="settings"] .set-section-title { display: none; }
  body[data-page="settings"] .set-section-head .row-desc { margin: 0; font-size: 14px; color: var(--ink-secondary); }
  /* Individual Claude stacked cards inside Settings sub-pages (matching Claude Notifications & Your Claude) */
  body[data-page="settings"] .set-rows { display: flex; flex-direction: column; gap: 3px; padding: 0; border-radius: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-rows .row { padding: 16px 18px; border: 0; border-radius: 6px; background: var(--bg-surface); }
  body[data-page="settings"] .set-rows .row:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
  body[data-page="settings"] .set-rows .row:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
  body[data-page="settings"] .set-rows .row:only-child { border-radius: 20px; }
}
@media (prefers-reduced-motion: reduce) {
  .btn, .icon-btn, .sw-thumb, .sw-track::after, .mdock-ico, .kdd-pop, .menu-pop, .ky-bottom-sheet, .ky-dd-menu, .ky-kebab-menu { animation: none !important; transition: none !important; }
}
"""
