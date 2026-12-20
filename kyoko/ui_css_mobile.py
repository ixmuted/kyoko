# kyoko/ui_css_mobile.py — Phone layer (<= 899px) for the KYOKO Mobile UI Rethink:
# Warm Claude Android dark/light surface ladder, persistent curved top sheet with inner scroll,
# 46dp circular & segmented header buttons, M3E warm serif collapsing titles, 4-tab bottom dock
# with 64x36dp sliding pill + animated SVGs, and compositor-only 60fps motion tokens.
# Desktop (>= 900px) is strictly untouched.

UI_CSS_MOBILE = r"""
/* ============================================================================
   ALL WIDTHS: shared pieces (phone-only elements start hidden; wrappers transparent on desktop)
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; }
.m-sheet-shell, .m-sheet-scroll { display: contents; }
.m-collapsing-hero, .mobile-dock, .sb-more, .sb-fab, .sheet-head, .sheet-hint, .sheet-scrim, .mb-back, .mb-only, .set-info-link, .dir-display, .upd-mobile-trigger-card, .upd-modal-scrim, .empty-cta-row, .hist-mobile-search-wrap { display: none; }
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
   M3E KEYFRAMES (compositor-only: transform, opacity, SVG stroke-dashoffset)
   ============================================================================ */
@keyframes kyPageEnter { from { opacity: 0; transform: translate3d(0, 12px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySlideInRight { from { opacity: 0; transform: translate3d(18px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySlideInLeft { from { opacity: 0; transform: translate3d(-14px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kySheetIn { from { opacity: 0; transform: translate3d(0, 16px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kyModalPop { from { opacity: 0; transform: scale(0.94); } to { opacity: 1; transform: scale(1); } }
@keyframes kyEmptyPop { from { opacity: 0; transform: scale(0.88); } to { opacity: 1; transform: scale(1); } }
@keyframes kyBadgePop { 0% { transform: scale(0.6); opacity: 0; } 65% { transform: scale(1.12); opacity: 1; } 100% { transform: scale(1); opacity: 1; } }
@keyframes kyCardIn { from { opacity: 0; transform: translate3d(0, 8px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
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
  /* Warm Claude Android dark surface ladder */
  html.dark, html[data-theme="dark"] {
    --bg-canvas: #0B0B0B;
    --bg-sheet: #141413;
    --bg-sidebar: #111110;
    --bg-surface: #1D1D1B;
    --bg-surface-1: #141413;
    --bg-surface-2: #262624;
    --bg-surface-3: #2F2F2C;
    --m-circle: #242422;
    --m-pop: #242422;
    --m-control-pressed: #3A3A36;
    --m-border: rgba(255, 255, 255, 0.06);
    --m-divider: rgba(255, 255, 255, 0.08);
    --bg-scrim: rgba(0, 0, 0, 0.42);
    --border-hairline: rgba(255, 255, 255, 0.05);
    --border-subtle: rgba(255, 255, 255, 0.07);
    --border-medium: rgba(255, 255, 255, 0.11);
    --border-strong: rgba(255, 255, 255, 0.16);
    --ink-primary: #F2F1EC;
    --ink-secondary: #B4B2AA;
    --ink-muted: #8C8A82;
    --ink-subtle: #66645E;
    --m-accent: #4C8DF6;
    --m-accent-tint: #22324A;
    --accent-brand: #4C8DF6;
    --accent-brand-soft: #22324A;
    --accent-toggle: #4C8DF6;
    --accent-toggle-off: #3A3A37;
    --status-ok: #59C173;
    --status-warn: #E5A94C;
    --status-danger: #E8574D;
    --btn-primary-bg: #F2F1EC;
    --btn-primary-hover: #FFFFFF;
    --btn-primary-ink: #121211;
    --btn-primary-fg: #121211;
  }
  /* Warm Claude Android light surface ladder */
  html.light, html[data-theme="light"] {
    --bg-canvas: #F5F4F0;
    --bg-sheet: #FFFFFF;
    --bg-surface: #F4F3EF;
    --bg-surface-1: #FFFFFF;
    --bg-surface-2: #EAE8E1;
    --bg-surface-3: #DFDDD5;
    --m-circle: #EAE8E1;
    --m-pop: #FFFFFF;
    --m-control-pressed: #D9D6CD;
    --m-border: rgba(0, 0, 0, 0.06);
    --m-divider: rgba(0, 0, 0, 0.08);
    --bg-scrim: rgba(0, 0, 0, 0.30);
    --ink-primary: #181816;
    --ink-secondary: #52514C;
    --ink-muted: #76746D;
    --ink-subtle: #9E9C94;
    --m-accent: #1A73E8;
    --m-accent-tint: #E8F0FE;
    --accent-toggle: #1A73E8;
    --accent-toggle-off: #CFCBC2;
    --status-ok: #1E8E3E;
    --status-warn: #D97706;
    --status-danger: #D93025;
    --btn-primary-bg: #181816;
    --btn-primary-ink: #FFFFFF;
    --btn-primary-fg: #FFFFFF;
  }

  /* M3E motion & layout geometry tokens */
  :root {
    --m-ctl: 46px;
    --m-pad: 16px;
    --m-side: 16px;
    --m-gap: 8px;
    --m-cluster-gap: 3px;
    --m-card: 20px;
    --m-inner-r: 4px;
    --m-sheet-r: 28px;
    --m-bar: 58px;
    --m-dock: 62px;
    --kb: 0px;
    --safe-bottom: env(safe-area-inset-bottom, 0px);
    --m-bar-total: calc(var(--m-bar) + env(safe-area-inset-top, 0px));
    --m-dock-total: calc(var(--m-dock) + var(--safe-bottom));
    --m-short-1: 50ms; --m-short-2: 100ms; --m-short-3: 150ms; --m-short-4: 200ms;
    --m-med-1: 250ms; --m-med-2: 300ms; --m-med-3: 350ms; --m-med-4: 400ms;
    --m-long-1: 450ms; --m-long-2: 500ms;
    --m-ease: cubic-bezier(.2, 0, 0, 1);
    --m-ease-std: cubic-bezier(.2, 0, 0, 1);
    --m-ease-std-dec: cubic-bezier(0, 0, 0, 1);
    --m-ease-std-acc: cubic-bezier(.3, 0, 1, 1);
    --m-ease-emp-dec: cubic-bezier(.05, .7, .1, 1);
    --m-ease-emp-acc: cubic-bezier(.3, 0, .8, .15);
    --font-ui: var(--font-sans);
    --m-font-display: var(--font-serif);
  }
  /* Mobile-only 2-font system: App (Anthropic Serif display + Humanist Sans UI) & System */
  html[data-font="serif"],
  html[data-font="app"],
  html[data-font="sans"] { --font-ui: var(--font-sans); --m-font-display: var(--font-serif); }
  html[data-font="system"] { --font-ui: var(--font-system); --m-font-display: var(--font-system); }
  html.is-android-app { --safe-bottom: 0px; }
  html, body {
    height: 100dvh;
    overflow: hidden;
    overscroll-behavior: none;
    background: var(--bg-canvas);
    font-family: var(--font-ui);
    color: var(--ink-primary);
    -webkit-font-smoothing: antialiased;
    -webkit-user-select: none; user-select: none; -webkit-touch-callout: none;
  }
  .app-shell, .app-shell * { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; }
  input, textarea, [contenteditable="true"], .selectable { -webkit-user-select: text !important; user-select: text !important; -webkit-touch-callout: default !important; }
  .mono, code, pre, .stat-val, .job-speed, .job-pct, .job-meta { font-variant-numeric: tabular-nums; }
  .mono, code, pre, kbd, .inline-code { font-family: var(--font-mono); }

  /* Eliminate 300ms tap delay across all interactive targets */
  a, button, input, label, .kdd-opt, .fp-item, .ky-kebab-item, .ky-dd-opt, .menu-item, .set-nav-btn, .job, .chip, .utab, .mdock-item {
    touch-action: manipulation;
  }

  /* Hide scrollbars everywhere on mobile (including anchored menus & sheets) */
  *, *::before, *::after { scrollbar-width: none !important; -ms-overflow-style: none !important; }
  *::-webkit-scrollbar { display: none !important; width: 0 !important; height: 0 !important; }

  /* ---------- Persistent Curved Content Sheet ---------- */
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

  /* Curved top sheet NEVER scrolls out of view; inner .m-sheet-scroll scrolls inside it */
  .m-sheet-shell {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
    position: relative;
    border-radius: var(--m-sheet-r) var(--m-sheet-r) 0 0;
    border-top: 1px solid rgba(255, 255, 255, 0.05);
    background: var(--bg-sheet);
    overflow: hidden;
  }
  html.light .m-sheet-shell, html[data-theme="light"] .m-sheet-shell {
    border-top: 1px solid rgba(0, 0, 0, 0.05);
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

  /* Page inside the curved sheet (disable desktop .page transform animation) */
  .app-shell .page, .app-shell .page.wide {
    max-width: none;
    width: 100%;
    margin: 0;
    min-height: auto;
    flex: 1 0 auto;
    padding: 12px max(var(--m-pad), env(safe-area-inset-right, 0px)) 24px max(var(--m-pad), env(safe-area-inset-left, 0px));
    border-radius: 0;
    background: transparent;
    animation: none; transform: none; }
  .app-shell .page, .app-shell .ws-shell, .app-shell .panel, .app-shell .form-card, .app-shell .row, .app-shell .row-main { min-width: 0; }
  .app-shell .page-head { margin-bottom: 10px; }

  /* ---------- Static Flicker-Free Mobile Header (no MPA view-transition lag) ---------- */
  .m-collapsing-hero { display: none !important; }

  /* ---------- Breathing Empty States + CTA Pills ---------- */
  .app-shell .empty {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    padding: 40px 24px;
    min-height: 0;
    flex: 1 1 auto;
  }
  .app-shell .empty .il { display: none; }
  .app-shell .empty-ico-circle {
    width: 56px;
    height: 56px;
    border-radius: 50%;
    background: var(--bg-surface);
    color: var(--ink-secondary);
    display: inline-flex;
    align-items: center;
    justify-content: center;
    margin-bottom: 16px;
    animation: kyEmptyPop var(--m-med-2) var(--m-ease-emp-dec) both;
  }
  .app-shell .empty h3 {
    font-family: var(--m-font-display);
    font-size: 23px;
    font-weight: 400;
    line-height: 1.28;
    max-width: 280px;
    color: var(--ink-primary);
    margin: 0;
  }
  .app-shell .empty p {
    font-family: var(--font-ui);
    font-size: 14px;
    line-height: 1.45;
    color: var(--ink-muted);
    margin: 8px 0 0;
    max-width: 270px;
  }
  .app-shell .empty-cta-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: center;
    gap: 10px;
    margin-top: 22px;
  }
  .app-shell .empty-cta-row .btn {
    height: 44px;
    min-height: 44px;
    padding: 0 20px;
    font-size: 14.5px;
  }

  /* Empty state layout: keep Workstation stat cards always visible */
  body.ws-is-empty .app-shell .toolbar:not(.is-select) { display: none !important; }
  body.ws-is-empty .app-shell .empty { padding: 24px 20px; }
  body.ws-is-empty .m-sheet-scroll,
  body.up-is-empty .m-sheet-scroll,
  body.lib-is-empty .m-sheet-scroll {
    overflow: hidden !important;
    overscroll-behavior: none !important;
  }
  body.ws-is-empty .app-shell .page,
  body.up-is-empty .app-shell .page,
  body.lib-is-empty .app-shell .page {
    display: flex;
    flex-direction: column;
    min-height: 100%;
  }
  body.ws-is-empty .ws-shell,
  body.ws-is-empty #queue,
  body.up-is-empty .app-shell .page > section[aria-label="Published torrents"],
  body.up-is-empty #list,
  body.lib-is-empty #libList {
    display: flex;
    flex-direction: column;
    flex: 1 1 auto;
    min-height: 0;
    justify-content: center;
  }
  body.up-is-empty .app-shell .sec-head,
  body.up-is-empty #upToolbar:not(.is-select) { display: none !important; }
  body.lib-is-empty #hToolbar:not(.is-select) { display: none !important; }

  /* ---------- Top Header Bar & 46dp Circular / Segmented Buttons ---------- */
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
  .app-shell .mb-circle-btn {
    display: inline-flex; align-items: center; justify-content: center; flex: 0 0 var(--m-ctl);
    width: var(--m-ctl); height: var(--m-ctl); min-width: var(--m-ctl); min-height: var(--m-ctl);
    padding: 0; border-radius: 50%; background: var(--m-circle); border: 0; color: var(--ink-primary);
    text-decoration: none; -webkit-tap-highlight-color: transparent;
    transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1), background-color 180ms ease, border-radius 220ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  .app-shell .mb-circle-btn svg { width: 20px; height: 20px; stroke-width: 1.75; transition: transform 180ms cubic-bezier(0.22, 1, 0.36, 1); }
  .app-shell .mb-circle-btn.is-danger { color: var(--status-danger); }
  .app-shell .mb-circle-btn:active { transform: scale(0.93); background: var(--m-control-pressed); }
  .app-shell .mb-circle-btn:active svg { transform: scale(0.92); }

  .app-shell .mb-actions { display: flex; align-items: center; gap: 8px; flex: none; margin-left: auto; }
  /* M3E segmented header cluster: 3dp gap, 23dp outer / 14dp inner corners */
  .app-shell .mb-pair { display: inline-flex; align-items: center; gap: var(--m-cluster-gap); }
  .app-shell .mb-pair > .mb-circle-btn,
  .app-shell .mb-pair > .ky-kebab > .mb-circle-btn {
    width: var(--m-ctl);
    height: var(--m-ctl);
    border-radius: 14px;
  }
  .app-shell .mb-pair > .mb-circle-btn:first-child,
  .app-shell .mb-pair > .ky-kebab:first-child > .mb-circle-btn {
    border-radius: 23px 14px 14px 23px;
  }
  .app-shell .mb-pair > .mb-circle-btn:last-child,
  .app-shell .mb-pair > .ky-kebab:last-child > .mb-circle-btn {
    border-radius: 14px 23px 23px 14px;
  }
  /* Pressed trigger shape-morph when menu is open */
  .ky-kebab.is-open > .ky-kebab-trigger,
  .ky-dd.is-open > .ky-dd-trigger,
  .kdd.open > .kdd-trigger {
    background: var(--m-control-pressed) !important;
    border-radius: 14px !important;
  }
  .ky-kebab.is-open > .ky-kebab-trigger svg { transform: scale(0.94); }

  .app-shell .mb-search { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 10px; height: var(--m-ctl); padding: 0 10px 0 16px; border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); }
  .app-shell .mb-search input { flex: 1 1 auto; min-width: 0; height: 100%; padding: 0; border: 0; outline: none; background: transparent; color: var(--ink-primary); font: inherit; font-size: 15.5px; }
  .app-shell .mb-search input::placeholder { color: var(--ink-muted); }
  .app-shell .mb-search-ico { display: inline-flex; flex: none; color: var(--ink-muted); }
  .app-shell .mb-search-clear { display: inline-flex; align-items: center; justify-content: center; flex: none; width: 36px; height: 36px; border: 0; border-radius: 50%; background: transparent; color: var(--ink-secondary); transition: transform var(--m-short-3) var(--m-ease-std), opacity var(--m-short-3) var(--m-ease-std); }
  .app-shell .mb-search-clear:active { transform: scale(0.88); }
  .app-shell .mb-actions .ky-kebab { display: inline-flex; position: relative; }
  .app-shell .mb-title { flex: 1 1 auto; min-width: 0; margin: 0 4px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-family: var(--font-ui); font-size: 19px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary); }
  .app-shell .mb-title.mb-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; }
  .app-shell .mb-brand .brand-avatar { width: 30px; height: 30px; border-radius: 9px; flex: none; }
  .app-shell .mb-brand .sb-wordmark { display: inline-block; flex: none; font-family: var(--m-font-display); font-size: 22px; font-weight: 500; letter-spacing: -0.02em; }
  .app-shell .mb-back { display: none; }
  body[data-page="settings"].mobile-set-detail .app-shell .mb-back { display: inline-flex; }
  body[data-page="settings"].mobile-set-detail #mbSetSearch,
  body[data-page="settings"].mobile-set-detail .mb-actions { display: none !important; }

  /* ---------- Claude-Style Bottom Dock with Gliding Pill & Spring Icon Motion ---------- */
  .app-shell .mobile-dock {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); align-items: center;
    position: fixed; left: 0; right: 0; bottom: 0; z-index: 45; height: var(--m-dock-total);
    padding: 6px 14px calc(6px + var(--safe-bottom)); background: var(--bg-sheet); border: 0;
    transition: opacity 150ms ease;
    view-transition-name: ky-dock;
  }
  html.is-embed .app-shell .mobile-dock { display: none !important; }
  body.kb-open .app-shell .mobile-dock, body.add-sheet-open .app-shell .mobile-dock, body.sheet-open .app-shell .mobile-dock, body.dock-hidden .app-shell .mobile-dock { opacity: 0; pointer-events: none; }
  @keyframes kyDockBounce { 0% { transform: scale(1); } 35% { transform: scale(0.84); } 72% { transform: scale(1.1); } 100% { transform: scale(1); } }
  @keyframes kyDockSpin { 0% { transform: rotate(0deg) scale(0.9); } 65% { transform: rotate(72deg) scale(1.08); } 100% { transform: rotate(60deg) scale(1); } }
  @keyframes kyDockLift { 0% { transform: translate3d(0, 0, 0); } 45% { transform: translate3d(0, -3.5px, 0) scale(1.08); } 100% { transform: translate3d(0, 0, 0); } }
  @keyframes kyPillMorph { 0% { border-radius: 13px; transform: translate3d(-50%, -50%, 0) scale(0.91); } 55% { border-radius: 17px; transform: translate3d(-50%, -50%, 0) scale(1.04); } 100% { border-radius: 22px; transform: translate3d(-50%, -50%, 0) scale(1); } }
  .mdock-item.is-tap-pop .mdock-ico { animation: kyDockBounce 340ms cubic-bezier(0.22, 1, 0.36, 1); }
  .mdock-item.is-tap-pop .mdock-pill { animation: kyPillMorph 340ms cubic-bezier(0.22, 1, 0.36, 1); }
  .mdock-item.is-tap-pop[href="/settings"] .mdock-ico svg { animation: kyDockSpin 360ms cubic-bezier(0.22, 1, 0.36, 1); }
  .mdock-item.is-tap-pop[href="/upload"] .mdock-ico svg { animation: kyDockLift 340ms cubic-bezier(0.22, 1, 0.36, 1); }
  .mdock-item {
    position: relative;
    z-index: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    height: 50px;
    min-width: 0;
    color: var(--ink-muted);
    text-decoration: none;
    transition: color 180ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  .mdock-pill {
    position: absolute; top: 50%; left: 50%; width: 52px; height: 42px; border-radius: 22px;
    background: rgba(255, 255, 255, 0.12); transform: translate3d(-50%, -50%, 0);
    pointer-events: none; z-index: 0; view-transition-name: ky-dock-pill;
    animation: kyPillMorph 300ms cubic-bezier(0.22, 1, 0.36, 1);
    transition: border-radius 220ms cubic-bezier(0.22, 1, 0.36, 1), transform 180ms cubic-bezier(0.22, 1, 0.36, 1), background-color 180ms ease;
  }
  html.light .mdock-pill, html[data-theme="light"] .mdock-pill { background: rgba(0, 0, 0, 0.08); }
  .mdock-ico {
    position: relative; z-index: 2; display: grid; place-items: center;
    width: 52px; height: 42px; border-radius: 22px; background: transparent;
    transition: border-radius 200ms cubic-bezier(0.22, 1, 0.36, 1), transform 160ms cubic-bezier(0.22, 1, 0.36, 1), background-color 140ms ease;
  }
  .mdock-ico svg { width: 22px; height: 22px; stroke-width: 1.75; }
  .mdock-item:not(.active):active .mdock-ico, .mdock-item:not(.active).is-tapping .mdock-ico { border-radius: 13px; transform: scale(0.92); }
  .mdock-item:not(.active):active .mdock-ico, .mdock-item:not(.active).is-tapping .mdock-ico { background: rgba(255, 255, 255, 0.08); }
  html.light .mdock-item:not(.active):active .mdock-ico, html[data-theme="light"] .mdock-item:not(.active):active .mdock-ico { background: rgba(0, 0, 0, 0.06); }
  .mdock-item.active { color: var(--ink-primary); }
  .mdock-ico .ico-fill { display: none; }
  .mdock-ico .ico-line { display: inline-flex; }
  .mdock-item.active .ico-fill { display: inline-flex; }
  .mdock-item.active .ico-line { display: none; }
  .mdock-lbl { position: absolute; width: 1px; height: 1px; margin: -1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  .mdock-badge { position: absolute; top: 5px; left: calc(50% + 10px); min-width: 18px; height: 18px; padding: 0 5px; display: grid; place-items: center; border-radius: 9px; background: var(--m-accent); color: #fff; font-size: 11px; font-weight: 600; line-height: 1; font-variant-numeric: tabular-nums; animation: kyBadgePop var(--m-short-4) var(--m-ease-emp-dec); }
  .mdock-badge[hidden] { display: none; }
  @media (min-width: 600px) and (max-width: 899px) {
    :root { --m-bar-h: 68px; --m-dock-h: 70px; --m-pad: 24px; }
    body { font-size: 16.5px; }
    .app-shell .page, .app-shell .page.wide { max-width: 760px; margin: 0 auto; padding-left: 24px; padding-right: 24px; }
    .app-shell .mobile-bar, .app-shell .mobile-dock { padding-left: max(24px, calc((100vw - 760px) / 2)); padding-right: max(24px, calc((100vw - 760px) / 2)); }
    .app-shell .mb-brand .brand-avatar { width: 38px; height: 38px; border-radius: 11px; }
    .app-shell .mb-brand .sb-wordmark, .app-shell .mb-title { font-size: 26px; }
    .app-shell .mobile-bar .mb-circle, .app-shell .mobile-bar .mb-icon-btn { width: 48px; height: 48px; }
    .app-shell .mobile-bar svg { width: 23px; height: 23px; }
    .mdock-ico svg { width: 26px; height: 26px; }
    .mdock-item { min-height: 56px; }
    .app-shell .ws-stats { gap: 14px; }
    .app-shell .ws-stat { padding: 18px 20px; border-radius: 22px; }
    .app-shell .ws-stat-v { font-size: 28px; }
    .app-shell .ws-stat-l, .app-shell .ws-stat-s { font-size: 14.5px; }
    .app-shell .job, .app-shell .h-row { padding: 18px 20px; border-radius: 22px; }
    .app-shell .job-name, .app-shell .h-name { font-size: 17px; }
    .app-shell .job-meta, .app-shell .h-meta { font-size: 14px; }
    .app-shell .btn, .app-shell .search-field, .app-shell .kdd-trigger { min-height: 48px; font-size: 15.5px; }
    .app-shell .ky-sheet, .app-shell #addForm, .app-shell #searchDrawer { max-width: 620px; margin-left: auto; margin-right: auto; }
    .toast { font-size: 15px; padding: 12px 20px; max-width: 420px; }
  }
}
"""
