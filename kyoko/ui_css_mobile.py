# kyoko/ui_css_mobile.py — Phone layer (<= 899px) for the app shell, matched to the Claude Android app:
# layered dark surfaces, persistent curved top sheet with inner scroll, 50dp circular & segmented header buttons,
# anchored 32dp kebab/dropdown menus, 4-tab bottom dock with sliding pill + animated SVGs, M3 motion tokens,
# and Claude Capabilities-style Settings cards. Desktop (>= 900px) is strictly untouched.

UI_CSS_MOBILE = r"""
/* ============================================================================
   ALL WIDTHS: shared pieces (phone-only elements start hidden; wrappers are transparent on desktop)
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; }
.m-sheet-shell, .m-sheet-scroll { display: contents; }
.m-collapsing-hero, .mobile-dock, .sb-more, .sb-fab, .sheet-head, .sheet-hint, .sheet-scrim, .mb-back, .mb-only, .set-info-link, .dir-display, .upd-mobile-trigger-card, .upd-modal-scrim { display: none; }
.custom-sources-card, .categories-card, .upd-inline-desktop { display: contents; }
:root { --bg-sheet: var(--bg-canvas); --m-circle: var(--bg-surface-2); }
.set-nav-group { display: contents; }
.set-nav-lbl { flex: 1; text-align: left; }
.set-nav-chev, .set-mobile-back { display: none; }
.set-legal-group { display: none; }
.sb-section-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.sb-recent-filter-btn { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 999px; border: 0; background: transparent; color: var(--ink-muted); cursor: pointer; }
.sb-recent-filter-btn:hover, .sb-recent-filter-btn[aria-expanded="true"] { background: var(--bg-surface-2); color: var(--ink-primary); }
.sb-recents-search { max-height: 0; opacity: 0; overflow: hidden; margin: 0 4px; padding: 0 12px; border: 1px solid transparent; border-radius: 999px; background: var(--bg-surface-2); pointer-events: none; transition: max-height 220ms cubic-bezier(.2, 0, 0, 1), opacity 180ms ease, margin 200ms ease, border-color 160ms ease; }
.sb-recents-search[data-open="true"] { max-height: 40px; height: 36px; opacity: 1; margin: 4px 4px 10px; border-color: var(--border-subtle); pointer-events: auto; }
.sb-recents-search .search-clear-btn { width: 22px; height: 22px; flex: none; margin-right: -4px; }
.mob-only-lbl { display: none; }
.sb-recents-search input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
.sb-view-all { display: flex; align-items: center; justify-content: space-between; padding: 8px 10px; border-radius: 10px; }
.sb-view-all[hidden] { display: none; }
.sb-view-all:hover { background: var(--bg-surface-2); }

/* ============================================================================
   M3 KEYFRAMES (compositor-only: transform, opacity, SVG stroke-dashoffset)
   ============================================================================ */
@keyframes kyPageEnter { from { opacity: 0; transform: translate3d(0, 12px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySlideInRight { from { opacity: 0; transform: translate3d(18px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySlideInLeft { from { opacity: 0; transform: translate3d(-14px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySheetIn { from { opacity: 0; transform: translate3d(0, 16px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kyModalPop { from { opacity: 0; transform: scale(0.94); } to { opacity: 1; transform: scale(1); } }
@keyframes kyEmptyPop { from { opacity: 0; transform: scale(0.86); } to { opacity: 1; transform: scale(1); } }
@keyframes kyBadgePop { 0% { transform: scale(0.6); opacity: 0; } 65% { transform: scale(1.12); opacity: 1; } 100% { transform: scale(1); opacity: 1; } }
@keyframes kyCardIn { from { opacity: 0; transform: translate3d(0, 10px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kyCheckDraw { from { stroke-dashoffset: 24; } to { stroke-dashoffset: 0; } }
@keyframes kyDockPop { 0% { transform: scale(0.86); } 55% { transform: scale(1.08); } 100% { transform: scale(1); } }
@keyframes kyDockWsPop { 0% { transform: scale(0.86) rotate(-4deg); } 60% { transform: scale(1.06) rotate(2deg); } 100% { transform: scale(1) rotate(0); } }
@keyframes kyDockUploadLift { 0% { transform: translate3d(0, 4px, 0); opacity: 0.6; } 55% { transform: translate3d(0, -3px, 0); opacity: 1; } 100% { transform: translate3d(0, 0, 0); opacity: 1; } }
@keyframes kyDockLibSettle { 0% { transform: translate3d(0, -3px, 0) scale(0.92); } 60% { transform: translate3d(0, 2px, 0) scale(1.04); } 100% { transform: translate3d(0, 0, 0) scale(1); } }
@keyframes kyDockGearSpin { 0% { transform: rotate(0deg) scale(0.92); } 100% { transform: rotate(60deg) scale(1); } }
@keyframes kyMenuRowIn { from { opacity: 0; transform: translate3d(0, -4px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }

@media (max-width: 899px) {
  .mobile-bar, .modal-backdrop, .set-rail, .home-nav, .doc-util-bar, .ck-scrim, .pal-scrim {
    backdrop-filter: none !important;
    -webkit-backdrop-filter: none !important;
  }
}

/* ============================================================================
   PHONE LAYER (<= 899px ONLY — desktop untouched)
   ============================================================================ */
@media (max-width: 899px) {
  /* Section 2.1: Exact Claude App dark tokens */
  html.dark, html[data-theme="dark"] {
    --bg-canvas: #0B0B0B;
    --bg-sheet: #1a1a1a;
    --bg-sidebar: #111111;
    --bg-surface: #1f1f1f;
    --bg-surface-1: #1a1a1a;
    --bg-surface-2: #2a2a2a;
    --bg-surface-3: #333333;
    --m-circle: #2a2a2a;
    --m-pop: #2c2c2c;
    --m-control-pressed: #555555;
    --m-border: #2a2a2a;
    --m-divider: #3a3a3a;
    --bg-scrim: rgba(0, 0, 0, 0.32);
    --border-hairline: #2a2a2a;
    --border-subtle: #2a2a2a;
    --border-medium: #3a3a3a;
    --border-strong: #4a4a4a;
    --ink-primary: #f2f2f2;
    --ink-secondary: #b8b8b8;
    --ink-muted: #9b9b9b;
    --ink-subtle: #666666;
    --m-accent: #4c8df6;
    --m-accent-tint: #2a3548;
    --accent-brand: #4c8df6;
    --accent-brand-soft: #2a3548;
    --accent-toggle: #1a73e8;
    --accent-toggle-off: #3a3a3a;
    --status-danger: #e8574d;
    --btn-primary-bg: #f1f1f1;
    --btn-primary-hover: #ffffff;
    --btn-primary-ink: #111111;
    --btn-primary-fg: #111111;
  }
  html.light, html[data-theme="light"] {
    --bg-canvas: #f5f5f5;
    --bg-sheet: #ffffff;
    --bg-surface: #f2f2f2;
    --bg-surface-2: #e6e6e6;
    --m-circle: #e6e6e6;
    --m-pop: #ffffff;
    --m-control-pressed: #cccccc;
    --m-border: #e0e0e0;
    --m-divider: #e0e0e0;
    --bg-scrim: rgba(0, 0, 0, 0.32);
    --m-accent: #1a73e8;
    --m-accent-tint: #e8f0fe;
    --accent-toggle: #1a73e8;
    --status-danger: #d93025;
  }

  /* Section 2.12: Material 3 motion tokens + layout geometry */
  :root {
    --m-ctl: 50px;
    --m-pad: 16px;
    --m-side: 18px;
    --m-gap: 8px;
    --m-cluster-gap: 3px;
    --m-card: 24px;
    --m-sheet-r: 28px;
    --m-bar: 62px;
    --m-dock: 64px;
    --kb: 0px;
    --safe-bottom: env(safe-area-inset-bottom, 0px);
    --m-bar-total: calc(var(--m-bar) + env(safe-area-inset-top, 0px));
    --m-dock-total: calc(var(--m-dock) + var(--safe-bottom));
    /* M3 durations */
    --m-short-1: 50ms; --m-short-2: 100ms; --m-short-3: 150ms; --m-short-4: 200ms;
    --m-med-1: 250ms; --m-med-2: 300ms; --m-med-3: 350ms; --m-med-4: 400ms;
    --m-long-1: 450ms; --m-long-2: 500ms;
    /* M3 easings */
    --m-ease: cubic-bezier(.2, 0, 0, 1);
    --m-ease-std: cubic-bezier(.2, 0, 0, 1);
    --m-ease-std-dec: cubic-bezier(0, 0, 0, 1);
    --m-ease-std-acc: cubic-bezier(.3, 0, 1, 1);
    --m-ease-emp-dec: cubic-bezier(.05, .7, .1, 1);
    --m-ease-emp-acc: cubic-bezier(.3, 0, .8, .15);
    /* Section 3.3: System sans font by default on mobile */
    --font-ui: var(--font-system);
  }
  html.is-android-app { --safe-bottom: 0px; }
  html, body {
    height: 100dvh;
    overflow: hidden;
    overscroll-behavior: none;
    background: var(--bg-canvas);
    font-family: var(--font-system);
    -webkit-font-smoothing: antialiased;
  }
  .mono, code, pre, .stat-val, .job-speed, .job-pct, .job-meta { font-variant-numeric: tabular-nums; }
  .mono, code, pre, kbd, .inline-code { font-family: var(--font-mono); }

  /* Eliminate 300ms tap delay and touch double-tap traps across ALL interactive targets */
  a, button, input, label, .kdd-opt, .fp-item, .ky-kebab-item, .ky-dd-opt, .menu-item, .set-nav-btn, .job, .chip, .utab, .mdock-item {
    touch-action: manipulation;
  }

  /* Hide scrollbars everywhere except long anchored menus (which show a thin scrollbar per 2.4) */
  * { scrollbar-width: none; -ms-overflow-style: none; }
  *::-webkit-scrollbar { display: none; width: 0; height: 0; }

  /* ---------- Section 2.3 & 3.4: Persistent Curved Content Container ---------- */
  .app-shell {
    display: flex;
    flex-direction: column;
    height: 100vh;
    height: 100dvh;
    overflow: hidden;
    background: var(--bg-canvas);
  }
  .app-main {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
    height: 100%;
    overflow: hidden;
    background: var(--bg-canvas);
    padding-bottom: var(--m-dock-total);
  }
  body.kb-open .app-main { padding-bottom: 0; }

  /* The curved sheet NEVER scrolls or leaves the viewport; inner .m-sheet-scroll scrolls inside it */
  .m-sheet-shell {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
    position: relative;
    z-index: 0;
    border-radius: var(--m-sheet-r) var(--m-sheet-r) 0 0;
    border-top: 1px solid var(--m-border);
    background: var(--bg-sheet);
    overflow: hidden;
    isolation: isolate;
    clip-path: border-box;
  }
  .m-sheet-scroll {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
    height: 100%;
    overflow-y: auto;
    overflow-x: hidden;
    overscroll-behavior-y: contain;
    -webkit-overflow-scrolling: touch;
  }

  /* Page inside the curved sheet */
  .app-shell .page, .app-shell .page.wide {
    max-width: none;
    width: 100%;
    margin: 0;
    min-height: auto;
    flex: 1 0 auto;
    padding: 16px max(var(--m-pad), env(safe-area-inset-right, 0px)) 24px max(var(--m-pad), env(safe-area-inset-left, 0px));
    border-radius: 0;
    background: transparent;
    animation: none; transform: none; }
  .app-shell .page, .app-shell .ws-shell, .app-shell .panel, .app-shell .form-card, .app-shell .row, .app-shell .row-main { min-width: 0; }
  .app-shell .page-head { margin-bottom: 12px; }

  /* ---------- Section 2.8: Collapsing Header Large Title ---------- */
  .m-collapsing-hero {
    display: block;
    padding: 16px max(var(--m-side), env(safe-area-inset-left, 0px)) 6px;
    flex: none;
    overflow: hidden;
  }
  .m-large-title {
    display: block;
    font-family: var(--font-system);
    font-size: 38px;
    font-weight: 700;
    line-height: 1.12;
    letter-spacing: -0.025em;
    color: var(--ink-primary);
    transform-origin: left center;
  }
  body[data-page="settings"].mobile-set-detail .m-collapsing-hero { display: none; }
  body[data-page="upload"] .mb-title,
  body[data-page="history"] .mb-title,
  body[data-page="settings"]:not(.mobile-set-detail) .mb-title {
    opacity: 0;
    transform: translate3d(0, 8px, 0);
  }
  body[data-page="settings"].mobile-set-detail .mb-title {
    opacity: 1 !important;
    transform: none !important;
  }

  /* ---------- Section 2.10 & 3.4: Centered Empty State + Scroll Lock ---------- */
  .app-shell .empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 32px 24px;
    min-height: 0;
    flex: 1 1 auto;
  }
  .app-shell .empty .il { display: none; }
  .app-shell .empty-ico-circle {
    width: 56px;
    height: 56px;
    border-radius: 50%;
    background: var(--bg-surface-2);
    color: var(--ink-primary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 16px;
    animation: kyEmptyPop var(--m-med-2) var(--m-ease-emp-dec) both;
  }
  .app-shell .empty h3 {
    font-family: var(--font-system);
    font-size: 19px;
    font-weight: 600;
    line-height: 1.35;
    max-width: 260px;
    color: var(--ink-primary);
    margin: 0;
  }
  .app-shell .empty p {
    font-family: var(--font-system);
    font-size: 14px;
    color: var(--ink-muted);
    margin: 8px 0 0;
    max-width: 260px;
  }
  body.ws-is-empty .m-sheet-scroll {
    overflow: hidden !important;
    overscroll-behavior: none !important;
  }
  body.ws-is-empty .app-shell .page {
    display: flex;
    flex-direction: column;
    height: 100%;
  }
  body.ws-is-empty .ws-shell {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
  }
  body.ws-is-empty #queue {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
    justify-content: center;
  }

  /* ---------- Section 2.2: Header & Circular / Segmented Buttons ---------- */
  .app-shell .mobile-bar {
    display: flex;
    align-items: center;
    gap: 10px;
    flex: none;
    position: relative;
    z-index: 40;
    height: var(--m-bar-total);
    padding: env(safe-area-inset-top, 0px) max(var(--m-side), env(safe-area-inset-right, 0px)) 0 max(var(--m-side), env(safe-area-inset-left, 0px));
    background: var(--bg-canvas);
    border: 0;
  }
  .app-shell .mobile-bar [hidden] { display: none; }
  /* Standalone button: perfect 50dp circle */
  .app-shell .mb-circle-btn {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex: 0 0 var(--m-ctl);
    width: var(--m-ctl);
    height: var(--m-ctl);
    min-width: var(--m-ctl);
    min-height: var(--m-ctl);
    padding: 0;
    border-radius: 50%;
    background: var(--m-circle);
    border: 0;
    color: var(--ink-primary);
    text-decoration: none;
    transition: transform var(--m-short-2) var(--m-ease-std-acc), background-color var(--m-short-3) var(--m-ease-std), border-radius var(--m-short-3) var(--m-ease-std);
  }
  .app-shell .mb-circle-btn svg { width: 22px; height: 22px; stroke-width: 1.75; }
  .app-shell .mb-circle-btn.is-danger { color: var(--status-danger); }
  .app-shell .mb-circle-btn:active { transform: scale(0.92); background: var(--m-control-pressed); }

  .app-shell .mb-actions { display: flex; align-items: center; gap: 8px; flex: none; margin-left: auto; }
  /* Segmented cluster: 3dp gap, fully round outer ends, 16dp inner corners */
  .app-shell .mb-pair { display: inline-flex; align-items: center; gap: var(--m-cluster-gap); }
  .app-shell .mb-pair > .mb-circle-btn,
  .app-shell .mb-pair > .ky-kebab > .mb-circle-btn {
    width: var(--m-ctl);
    height: var(--m-ctl);
    border-radius: 16px;
  }
  .app-shell .mb-pair > .mb-circle-btn:first-child,
  .app-shell .mb-pair > .ky-kebab:first-child > .mb-circle-btn {
    border-radius: 25px 16px 16px 25px;
  }
  .app-shell .mb-pair > .mb-circle-btn:last-child,
  .app-shell .mb-pair > .ky-kebab:last-child > .mb-circle-btn {
    border-radius: 16px 25px 25px 16px;
  }
  /* Pressed trigger state when menu is open */
  .ky-kebab.is-open > .ky-kebab-trigger,
  .ky-dd.is-open > .ky-dd-trigger,
  .kdd.open > .kdd-trigger {
    background: var(--m-control-pressed) !important;
    border-radius: 16px !important;
  }
  .ky-kebab.is-open > .ky-kebab-trigger svg { transform: scale(0.94); }

  .app-shell .mb-search { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 10px; height: var(--m-ctl); padding: 0 10px 0 16px; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); }
  .app-shell .mb-search input { flex: 1 1 auto; min-width: 0; height: 100%; padding: 0; border: 0; outline: none; background: transparent; color: var(--ink-primary); font: inherit; font-size: 16px; }
  .app-shell .mb-search input::placeholder { color: var(--ink-muted); }
  .app-shell .mb-search-ico { display: inline-flex; flex: none; color: var(--ink-muted); }
  .app-shell .mb-search-clear { display: inline-flex; align-items: center; justify-content: center; flex: none; width: 36px; height: 36px; border: 0; border-radius: 50%; background: transparent; color: var(--ink-secondary); transition: transform var(--m-short-3) var(--m-ease-std), opacity var(--m-short-3) var(--m-ease-std); }
  .app-shell .mb-search-clear:active { transform: scale(0.88); }
  .app-shell .mb-actions .ky-kebab { display: inline-flex; position: relative; }
  .app-shell .mb-title { flex: 1 1 auto; min-width: 0; margin: 0 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: var(--font-system); font-size: 20px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary); }
  .app-shell .mb-title.mb-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; }
  .app-shell .mb-brand .brand-avatar { width: 32px; height: 32px; border-radius: 10px; flex: none; }
  .app-shell .mb-brand .sb-wordmark { font-family: var(--font-system); font-size: 22px; font-weight: 600; letter-spacing: -0.02em; }
  .app-shell .mb-back { display: none; animation: kySlideInLeft var(--m-short-4) var(--m-ease-std-dec) both; }
  body[data-page="settings"].mobile-set-detail .app-shell .mb-back { display: inline-flex; }
  body[data-page="settings"].mobile-set-detail #mbSetSearch { display: none; }
  @media (max-width: 360px) { .app-shell .mb-brand .sb-wordmark { display: none; } }

  /* ---------- Section 2.7 & 3.2: Bottom Navigation with Sliding Pill & Animated SVGs ---------- */
  .app-shell .mobile-dock {
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    align-items: center;
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 45;
    height: var(--m-dock-total);
    padding: 6px 14px calc(6px + var(--safe-bottom));
    background: var(--bg-canvas);
    border: 0;
  }
  body.kb-open .app-shell .mobile-dock { display: none; }
  .mdock-pill {
    position: absolute;
    top: 6px;
    left: 0;
    width: 69px;
    height: 51px;
    border-radius: 999px;
    background: var(--bg-surface-2);
    pointer-events: none;
    z-index: 0;
    opacity: 0;
    transform: translate3d(0, 0, 0);
    transition: transform var(--m-med-2) var(--m-ease-std), opacity var(--m-short-3) var(--m-ease-std);
  }
  .mdock-pill.is-ready { opacity: 1; }
  .mdock-item {
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    height: 51px;
    min-width: 0;
    color: var(--ink-muted);
    text-decoration: none;
    transition: color var(--m-short-3) var(--m-ease-std);
  }
  .mdock-ico {
    display: grid;
    place-items: center;
    width: 69px;
    height: 51px;
    border-radius: 999px;
    background: transparent;
    transition: transform var(--m-short-2) var(--m-ease-std-acc);
  }
  .mdock-ico svg { width: 24px; height: 24px; stroke-width: 1.75; }
  .mdock-item:active .mdock-ico { transform: scale(0.92); }
  .mdock-item.active { color: var(--ink-primary); }
  /* Fallback active pill fill before JS positions .mdock-pill */
  .mobile-dock:not(.has-pill) .mdock-item.active .mdock-ico { background: var(--bg-surface-2); }
  .mdock-ico .ico-fill { display: none; }
  .mdock-ico .ico-line { display: inline-flex; }
  .mdock-item.active .ico-fill { display: inline-flex; animation: kyDockPop var(--m-med-1) var(--m-ease-emp-dec); }
  .mdock-item.active .ico-line { display: none; }
  /* Per-page SVG switch animations */
  .mdock-item[data-nav-key="dashboard"].is-animating .ico-fill svg,
  .mdock-item[data-nav-key="dashboard"].active .ico-fill svg { animation: kyDockWsPop var(--m-med-1) var(--m-ease-emp-dec); }
  .mdock-item[data-nav-key="upload"].is-animating .ico-up-arrow,
  .mdock-item[data-nav-key="upload"].active .ico-up-arrow { animation: kyDockUploadLift var(--m-med-2) var(--m-ease-emp-dec); }
  .mdock-item[data-nav-key="history"].is-animating .ico-fill svg,
  .mdock-item[data-nav-key="history"].active .ico-fill svg { animation: kyDockLibSettle var(--m-med-1) var(--m-ease-emp-dec); }
  .mdock-item[data-nav-key="settings"].is-animating .ico-fill svg,
  .mdock-item[data-nav-key="settings"].active .ico-fill svg { animation: kyDockGearSpin var(--m-med-3) var(--m-ease-emp-dec); }
  .mdock-lbl { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  .mdock-badge { position: absolute; top: 5px; left: calc(50% + 10px); min-width: 18px; height: 18px; padding: 0 5px; display: grid; place-items: center; border-radius: 9px; background: var(--m-accent); color: #fff; font-size: 11px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; animation: kyBadgePop var(--m-short-4) var(--m-ease-emp-dec); }
  .mdock-badge[hidden] { display: none; }
}
"""
