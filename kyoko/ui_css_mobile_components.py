# kyoko/ui_css_mobile_components.py — Mobile M3E component, menu, settings & modal CSS (<= 899px).
# Strictly scoped under @media (max-width: 899px) so desktop UI is 100% untouched.

UI_CSS_MOBILE_COMPONENTS = r"""
@media (max-width: 899px) {
  .desk-only-lbl { display: none; }
  .mob-only-lbl { display: inline; }
  input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
  .modal-actions { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; }
  .modal-actions .btn { width: 100%; min-height: 44px; justify-content: center; border-radius: 999px; }

  /* ---------- Animated Toggles (48x28, overshoot spring) ---------- */
  .sw { display: inline-flex; align-items: center; width: 48px; height: 28px; flex: none; }
  .sw-track { background: var(--accent-toggle-off); border: 0; border-radius: 999px; transition: background-color var(--m-short-4) var(--m-ease-std); }
  .sw-thumb { top: 3px; left: 3px; width: 22px; height: 22px; background: #ffffff; border-radius: 50%; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.35); transition: transform var(--m-short-4) cubic-bezier(0.34, 1.56, 0.64, 1), background-color var(--m-short-3) var(--m-ease-std); }
  .sw input:checked + .sw-track { background: var(--accent-toggle); border: 0; }
  .sw input:checked ~ .sw-thumb { transform: translate3d(20px, 0, 0); background: #ffffff; }
  .sw input:disabled:checked + .sw-track { background: #243b55; opacity: 1; }
  .sw input:disabled:checked ~ .sw-thumb { background: #9b9b9b; }
  .sw input:active ~ .sw-thumb { transform: scaleX(1.12); }
  .sw input:checked:active ~ .sw-thumb { transform: translate3d(18px, 0, 0) scaleX(1.12); }
  .sw input:focus-visible + .sw-track { outline: 2px solid var(--m-accent); outline-offset: 2px; }

  /* ---------- Equal-height Pill Controls & Borderless Inputs ---------- */
  .app-shell .btn, .app-shell .btn.sm, .app-shell .btn.lg {
    height: 46px; min-height: 46px; padding: 0 18px; gap: 8px; border: 0; border-radius: 999px;
    justify-content: center; background: var(--bg-surface-2); color: var(--ink-primary);
    font-family: var(--font-ui); font-size: 14.5px; font-weight: 500; white-space: nowrap;
    transition: transform var(--m-short-2) var(--m-ease-std-acc), background-color var(--m-short-3) var(--m-ease-std), opacity var(--m-short-3) var(--m-ease-std);
  }
  .app-shell .btn.lg { height: 50px; min-height: 50px; font-size: 15.5px; }
  .app-shell .btn.primary, .app-shell .btn-primary { background: var(--btn-primary-bg); color: var(--btn-primary-ink); }
  .app-shell .btn.danger { color: var(--status-danger); }
  .app-shell .btn:disabled { opacity: 0.38; pointer-events: none; }
  .app-shell .btn.ghost, .app-shell .btn-ghost { background: transparent; }
  .app-shell .icon-btn { min-width: 44px; min-height: 44px; transition: transform var(--m-short-2) var(--m-ease-std-acc), background-color var(--m-short-3) var(--m-ease-std); }
  .app-shell .search-field { height: var(--m-ctl); padding: 0 16px; border-radius: 999px; background: var(--bg-surface-2); border: 0; }
  .app-shell .search-field.block { width: 100%; }
  .app-shell .input, .app-shell .kdd-trigger { height: 46px; border-radius: 12px; background: var(--bg-surface-2); border: 1px solid transparent; color: var(--ink-primary); font-family: var(--font-ui); font-size: 15px; }
  .app-shell .input:focus { border-color: var(--m-accent); }
  .app-shell textarea.input { height: auto; padding-top: 12px; }
  .app-shell .kdd { display: block; width: 100%; min-width: 0; }
  .app-shell .kdd-trigger { width: 100%; padding: 0 14px; border-radius: 12px; transition: background-color var(--m-short-3) var(--m-ease-std), border-radius var(--m-short-3) var(--m-ease-std), transform var(--m-short-2) var(--m-ease-std-acc); }
  .app-shell .kdd-chev svg { transition: transform var(--m-short-4) var(--m-ease-std); }
  .app-shell .kdd.open .kdd-chev svg { transform: rotate(180deg); }
  .app-shell .pill, .app-shell .badge { min-height: 22px; font-size: 11.5px; }
  .btn:active:not(:disabled), .icon-btn:active:not(:disabled) { transform: scale(0.95); }

  /* ---------- Anchored Kebab & Custom Dropdown Menus (24dp M3E radius, zero backdrop dim) ---------- */
  .ky-kebab-menu, .ky-dd-menu {
    width: clamp(220px, 58vw, calc(100vw - 32px)) !important;
    min-width: 220px !important;
    max-width: calc(100vw - 32px) !important;
    max-height: min(60dvh, 400px);
    overflow-y: auto;
    padding: 8px;
    border-radius: 24px;
    background: var(--m-pop);
    border: 1px solid var(--m-border);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.48);
    transform-origin: top right;
    opacity: 0;
    transform: scale(0.92);
    pointer-events: none;
    visibility: hidden;
    transition: transform 120ms var(--m-ease-std-acc), opacity 120ms var(--m-ease-std-acc), visibility 0s linear 120ms;
    scrollbar-width: thin;
    scrollbar-color: rgba(255, 255, 255, 0.22) transparent;
  }
  .ky-kebab-menu::-webkit-scrollbar, .ky-dd-menu::-webkit-scrollbar, .kdd-pop::-webkit-scrollbar, .menu-pop::-webkit-scrollbar {
    display: block; width: 4px;
  }
  .ky-kebab-menu::-webkit-scrollbar-thumb, .ky-dd-menu::-webkit-scrollbar-thumb, .kdd-pop::-webkit-scrollbar-thumb, .menu-pop::-webkit-scrollbar-thumb {
    background: rgba(255, 255, 255, 0.22); border-radius: 4px;
  }
  .ky-kebab.is-open > .ky-kebab-menu, .ky-dd.is-open > .ky-dd-menu {
    opacity: 1;
    transform: scale(1);
    pointer-events: auto;
    visibility: visible;
    transition: transform var(--m-short-4) var(--m-ease-std), opacity var(--m-short-4) var(--m-ease-std), visibility 0s;
  }
  .ky-menu-header {
    padding: 8px 14px 4px;
    font-family: var(--font-ui);
    font-size: 12px;
    font-weight: 500;
    color: var(--ink-muted);
    letter-spacing: 0.01em;
    text-transform: none;
  }
  .ky-menu-sep, .menu-pop .menu-sep {
    height: 1px;
    margin: 6px 14px;
    background: var(--m-divider);
  }
  .ky-kebab-item, .ky-dd-opt {
    min-height: 48px;
    padding: 0 14px;
    gap: 12px;
    border-radius: 16px;
    font-family: var(--font-ui);
    font-size: 15.5px;
    font-weight: 400;
    color: var(--ink-primary);
    background: transparent;
    transition: background-color var(--m-short-2) var(--m-ease-std), transform var(--m-short-2) var(--m-ease-std-acc);
  }
  .ky-kebab-item svg, .ky-dd-opt svg { width: 20px; height: 20px; flex: none; stroke-width: 1.75; }
  .ky-kebab-item:disabled, .ky-kebab-item.is-disabled { opacity: 0.36; pointer-events: none; }
  .m-sheet-scroll.no-scroll { overflow-y: hidden !important; overscroll-behavior: none !important; }
  .ky-kebab-item:active:not(:disabled), .ky-dd-opt:active { transform: scale(0.98); background: rgba(255, 255, 255, 0.06); }
  .ky-kebab-item.is-active, .ky-dd-opt.is-active {
    background: var(--m-accent-tint);
    color: var(--m-accent);
    font-weight: 500;
  }
  .ky-kebab-item.is-active .ky-dd-check, .ky-dd-opt.is-active .ky-dd-check {
    color: var(--m-accent);
    opacity: 1;
  }
  .ky-kebab-item.is-active .ky-dd-check path, .ky-dd-opt.is-active .ky-dd-check path {
    stroke-dasharray: 24;
    animation: kyCheckDraw var(--m-short-4) var(--m-ease-std-dec) both;
  }
  .ky-kebab-item.is-danger { color: var(--status-danger); }
  .ky-kebab-item:disabled, .ky-kebab-item.is-disabled { opacity: 0.36; pointer-events: none; }

  /* Anchored KMenu & upgraded <select> (.kdd-pop) */
  .menu-pop, .kdd-pop {
    position: fixed;
    z-index: 480;
    width: clamp(220px, 58vw, calc(100vw - 32px)) !important;
    min-width: 220px !important;
    max-width: calc(100vw - 32px) !important;
    max-height: min(60dvh, 400px);
    overflow-y: auto;
    padding: 8px;
    border-radius: 24px;
    background: var(--m-pop);
    border: 1px solid var(--m-border);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.48);
    transform-origin: top right;
    opacity: 0;
    transform: scale(0.92);
    pointer-events: none;
    visibility: hidden;
    transition: transform 120ms var(--m-ease-std-acc), opacity 120ms var(--m-ease-std-acc), visibility 0s linear 120ms;
    scrollbar-width: thin;
    scrollbar-color: rgba(255, 255, 255, 0.22) transparent;
  }
  .menu-pop.active, .kdd-pop.active {
    display: block !important;
    opacity: 1;
    transform: scale(1);
    pointer-events: auto;
    visibility: visible;
    animation: none;
    transition: transform var(--m-short-4) var(--m-ease-std), opacity var(--m-short-4) var(--m-ease-std), visibility 0s;
  }
  .menu-pop .menu-item, .kdd-pop .kdd-opt {
    display: flex;
    align-items: center;
    justify-content: space-between;
    min-height: 48px;
    padding: 0 14px;
    gap: 12px;
    border-radius: 16px;
    font-family: var(--font-ui);
    font-size: 15.5px;
    color: var(--ink-primary);
    background: transparent;
    transition: background-color var(--m-short-2) var(--m-ease-std), transform var(--m-short-2) var(--m-ease-std-acc);
  }
  .menu-pop .menu-item { justify-content: flex-start; }
  .menu-pop .menu-item svg { width: 20px; height: 20px; flex: none; stroke-width: 1.75; }
  .menu-pop .menu-item:active, .kdd-pop .kdd-opt:active { transform: scale(0.98); background: rgba(255, 255, 255, 0.06); }
  .menu-pop .menu-item.danger { color: var(--status-danger); }
  .kdd-pop .kdd-opt.selected {
    background: var(--m-accent-tint);
    color: var(--m-accent);
    font-weight: 500;
  }
  .kdd-pop .kdd-opt .ck { opacity: 0; display: inline-flex; color: var(--m-accent); }
  .kdd-pop .kdd-opt.selected .ck { opacity: 1; }
  .kdd-pop .kdd-opt.selected .ck path { stroke-dasharray: 24; animation: kyCheckDraw var(--m-short-4) var(--m-ease-std-dec) both; }

  /* ---------- M3E Segmented Settings Cards (20dp outer / 4dp inner / 2dp gap + 16dp press morph) ---------- */
  body[data-page="settings"] .app-shell .page,
  body[data-page="settings"] .app-shell .page.wide {
    padding-top: 6px;
  }
  body[data-page="settings"] .page-head { margin: 2px 0 12px; }
  body[data-page="settings"] .page-head-text { display: none; }
  body[data-page="settings"] .page-actions { width: 100%; }
  body[data-page="settings"] .set-shell { display: block; }
  body[data-page="settings"] .set-rail { position: static; margin: 0; padding: 0; gap: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-search-wrap { margin-bottom: 12px; }
  body[data-page="settings"] .set-nav { display: flex; flex-direction: column; gap: 14px; padding: 0; overflow: visible; }
  body[data-page="settings"] .set-nav-sep { display: none; }
  body[data-page="settings"] .set-nav-group { display: flex; flex-direction: column; gap: 2px; border: 0; background: transparent; }
  body[data-page="settings"] .set-nav-btn {
    display: flex; align-items: center; gap: 14px; width: 100%; min-height: 58px; padding: 0 18px;
    border: 0; border-radius: var(--m-inner-r); background: var(--bg-surface); color: var(--ink-primary);
    font-family: var(--font-ui); font-size: 16px; font-weight: 500;
    transition: background-color var(--m-short-2) var(--m-ease-std), transform var(--m-short-2) var(--m-ease-std-acc), border-radius var(--m-short-3) var(--m-ease-std);
  }
  body[data-page="settings"] .set-nav-btn:first-child,
  body[data-page="settings"] .set-nav-btn.is-first { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  body[data-page="settings"] .set-nav-btn:last-child,
  body[data-page="settings"] .set-nav-btn.is-last { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  body[data-page="settings"] .set-nav-btn:only-child,
  body[data-page="settings"] .set-nav-btn.is-only { border-radius: var(--m-card); }
  body[data-page="settings"] .set-nav-btn svg { width: 20px; height: 20px; stroke-width: 1.75; flex: none; color: var(--ink-secondary); }
  body[data-page="settings"] .set-nav-btn:active { background: var(--bg-surface-2); border-radius: 16px; transform: scale(0.99); }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger); }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] svg { color: var(--status-danger); }
  body[data-page="settings"] .set-nav-chev { display: inline-flex; color: var(--ink-subtle); }

  /* COMPLETE MOBILE REMOVAL: Help, Privacy, Terms of Service, Security, Info, Cookie, Shortcuts, RPC */
  body[data-page="settings"] .set-nav-group.set-legal-group,
  body[data-page="settings"] .set-legal-link,
  body[data-page="settings"] .set-info-link,
  body[data-page="settings"] [data-open-cookies],
  body[data-page="settings"] [data-setting-row="rpc_token"],
  body[data-page="settings"] [data-setting-row="shortcuts"],
  body[data-page="settings"] [data-setting-row="privacy_prefs"],
  body[data-page="settings"] [data-setting-row="auto_update_install"] { display: none !important; }

  /* Danger zone always visible; hosts Switch to Advanced / Standard settings */

  body[data-page="settings"].mobile-set-list .set-pane { display: none; }
  body[data-page="settings"].mobile-set-detail .page-head,
  body[data-page="settings"].mobile-set-detail .set-rail,
  body[data-page="settings"].mobile-set-detail .set-mobile-back { display: none; }
  body[data-page="settings"].mobile-set-detail .set-pane { display: block; }
  body[data-page="settings"] .set-section-head { margin: 2px 8px 10px; }
  body[data-page="settings"] .set-section-title { display: none; }
  body[data-page="settings"] .set-section-head .row-desc { margin: 0; font-family: var(--font-ui); font-size: 12.5px; font-weight: 500; letter-spacing: 0.015em; line-height: 1.3; color: var(--ink-muted); }

  /* M3E Segmented Detail Rows (20dp outer / 4dp inner, driven by syncGroupCorners classes) */
  body[data-page="settings"] .set-rows { display: flex; flex-direction: column; gap: 2px; padding: 0; border-radius: 0; background: transparent; border: 0; }
  body[data-page="settings"] .set-rows .row {
    padding: 15px 16px; border: 0; border-radius: var(--m-inner-r); background: var(--bg-surface);
    transition: background-color var(--m-short-2) var(--m-ease-std), border-radius var(--m-short-3) var(--m-ease-std);
  }
  body[data-page="settings"] .set-rows > .row.is-first,
  body[data-page="settings"] .set-rows > .row:first-child:not(.is-mid):not(.is-last) { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  body[data-page="settings"] .set-rows > .row.is-last,
  body[data-page="settings"] .set-rows > .row:last-child:not(.is-mid):not(.is-first) { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  body[data-page="settings"] .set-rows > .row.is-only,
  body[data-page="settings"] .set-rows > .row:only-child { border-radius: var(--m-card); }
  body[data-page="settings"] .set-rows > .row.is-mid { border-radius: var(--m-inner-r); }
  body[data-page="settings"] .set-rows .input,
  body[data-page="settings"] .set-rows .kdd-trigger {
    background: var(--bg-surface-2); border: 0; border-radius: 12px; height: 44px; min-height: 44px; padding: 0 14px;
  }
  body[data-page="settings"] [data-cat-pane="danger"] .set-rows .row {
    flex-direction: row; align-items: center; justify-content: space-between; gap: 12px;
  }
  body[data-page="settings"] [data-cat-pane="danger"] .set-rows .row-ctl {
    width: auto; flex: none; margin-top: 0;
  }
  body[data-page="settings"] [data-cat-pane="danger"] .btn.danger {
    height: 38px; min-height: 38px; padding: 0 14px; font-size: 13.5px; font-weight: 500;
    background: rgba(232, 87, 77, 0.14); color: #F2746B; border-radius: 999px;
  }
  body[data-page="settings"] .set-rows .row:has(> .row-ctl .sw) {
    flex-direction: row; align-items: center; justify-content: space-between; gap: 14px;
  }
  body[data-page="settings"] .set-rows .row:has(> .row-ctl .sw) .row-ctl {
    width: auto; flex: none; margin-top: 0; justify-content: flex-end;
  }
  body[data-page="settings"] .set-rows .row-title { font-family: var(--font-ui); font-size: 15.5px; font-weight: 500; color: var(--ink-primary); }
  body[data-page="settings"] .set-rows .row-desc { font-family: var(--font-ui); font-size: 13px; line-height: 1.4; color: var(--ink-muted); }
  body[data-page="settings"] .set-rows .row.adv-only[hidden] { display: none; }
  body[data-page="settings"] [data-setting-row="settings_mode"] { flex-direction: column !important; align-items: stretch !important; gap: 10px; }
  body[data-page="settings"] [data-setting-row="settings_mode"] .row-ctl { width: 100% !important; }
  body[data-page="settings"] #modeBtn { width: 100%; height: 46px; min-height: 46px; justify-content: center; padding: 0 16px; gap: 10px; border-radius: 999px; background: var(--bg-surface-2); border: 0; font-size: 14.5px; color: var(--ink-primary); }
  body[data-page="settings"] #modeBtn.active { background: var(--m-accent-tint); color: var(--m-accent); }
  body[data-page="settings"] .set-search-wrap { display: none; }
  body[data-page="settings"].set-search-open:not(.mobile-set-detail) .set-search-wrap { display: block; position: relative; animation: kySheetIn 200ms cubic-bezier(0.22, 1, 0.36, 1); }
  /* Compact, smooth top-5 Settings search suggestions container */
  body[data-page="settings"] #settingsSearchPopover.spop {
    position: absolute; top: calc(100% + 8px); left: 0; right: 0; z-index: 90;
    max-height: 276px; overflow-y: auto; padding: 6px; border-radius: 20px;
    background: var(--m-pop); border: 1px solid var(--m-border);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.42);
    opacity: 0; transform: translate3d(0, -6px, 0) scale(0.98);
    pointer-events: none; visibility: hidden;
    transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), transform 200ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 180ms;
  }
  body[data-page="settings"] #settingsSearchPopover.spop[data-open="true"] {
    opacity: 1; transform: translate3d(0, 0, 0) scale(1);
    pointer-events: auto; visibility: visible;
    transition: opacity 180ms cubic-bezier(0.22, 1, 0.36, 1), transform 200ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s;
  }
  body[data-page="settings"] #settingsSearchPopover .spop-row {
    min-height: 44px; padding: 8px 12px; border-radius: 14px; gap: 10px;
    transition: background-color 140ms ease;
  }
  /* Centered Filter transfers search bar text on mobile */
  .app-shell .toolbar .search-field input,
  #qSearchWrap input { text-align: center; }
  /* Smooth pagination content swap (zero flicker) */
  @keyframes kyPageSwap { from { opacity: 0.35; transform: translate3d(0, 5px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  .ky-page-swap { animation: kyPageSwap 190ms cubic-bezier(0.22, 1, 0.36, 1); }
  /* Mobile QR modal: zero over-clipping, clean square canvas & stacked pill actions */
  .qr-wrap { display: flex; flex-direction: column; align-items: center; gap: 14px; width: 100%; max-width: 100%; overflow: hidden; padding: 4px 0 8px; }
  .qr-box { display: grid; place-items: center; width: min(228px, calc(100vw - 88px)); height: min(228px, calc(100vw - 88px)); padding: 12px; border-radius: 20px; background: #ffffff; box-sizing: border-box; overflow: hidden; }
  .qr-box svg { width: 100% !important; height: 100% !important; max-width: 100%; max-height: 100%; display: block; }
  .qr-actions { display: flex; flex-wrap: wrap; justify-content: center; gap: 10px; width: 100%; }
  .qr-actions .btn { flex: 1 1 130px; min-height: 44px; border-radius: 999px; justify-content: center; }
  /* Mobile Library transfer details sheet */
  .lib-det-sheet { display: flex; flex-direction: column; gap: 8px; padding: 4px 0 6px; }
  .lib-det-acts { display: grid; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px; margin-top: 8px; }
  .lib-det-acts .btn { width: 100%; min-height: 44px; border-radius: 999px; justify-content: center; }
}

@media (prefers-reduced-motion: reduce) {
  :root {
    --m-short-1: 0ms; --m-short-2: 0ms; --m-short-3: 0ms; --m-short-4: 0ms;
    --m-med-1: 0ms; --m-med-2: 0ms; --m-med-3: 0ms; --m-med-4: 0ms;
    --m-long-1: 0ms; --m-long-2: 0ms;
  }
  *, *::before, *::after {
    animation-duration: 0.001ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.001ms !important;
  }
}
/* ============================================================================
   NATIVE CROSS-DOCUMENT VIEW TRANSITIONS (Mobile <= 899px ONLY; Desktop untouched)
   ============================================================================ */
@view-transition { navigation: auto; }
@media (min-width: 900px) {
  ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; }
}
@media (max-width: 899px) {
  /* Prevent initial-load flash of toolbars before first API paint */
  body[data-page="dashboard"]:not(.ws-has-items) #queueToolbar:not(.is-select),
  body[data-page="upload"]:not(.up-has-items) #upToolbar:not(.is-select),
  body[data-page="upload"]:not(.up-has-items) .app-shell .sec-head,
  body[data-page="history"]:not(.lib-has-items) #hMobSearchWrap,
  body[data-page="history"]:not(.lib-has-items) #hToolbar:not(.is-select) { display: none !important; }
  .app-shell .mobile-bar { view-transition-name: ky-bar; }
  .app-shell .m-sheet-shell { view-transition-name: ky-sheet; }
  .mdock-item[data-nav-key="dashboard"] .mdock-ico { view-transition-name: ky-ico-0; }
  .mdock-item[data-nav-key="upload"] .mdock-ico { view-transition-name: ky-ico-1; }
  .mdock-item[data-nav-key="history"] .mdock-ico { view-transition-name: ky-ico-2; }
  .mdock-item[data-nav-key="settings"] .mdock-ico { view-transition-name: ky-ico-3; }
}
@keyframes kyVtOutLeft { from { opacity: 1; transform: translate3d(0, 0, 0); } to { opacity: 0; transform: translate3d(-18%, 0, 0); } }
@keyframes kyVtInRight { from { opacity: 0.25; transform: translate3d(24%, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kyVtOutRight { from { opacity: 1; transform: translate3d(0, 0, 0); } to { opacity: 0; transform: translate3d(18%, 0, 0); } }
@keyframes kyVtInLeft { from { opacity: 0.25; transform: translate3d(-24%, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
@keyframes kyVtFadeOut { from { opacity: 1; } to { opacity: 0; } }
@keyframes kyVtFadeIn { from { opacity: 0; } to { opacity: 1; } }
@keyframes kyVtIcoPop { 0% { opacity: 0.3; transform: scale(0.86); } 65% { opacity: 1; transform: scale(1.06); } 100% { opacity: 1; transform: scale(1); } }
::view-transition-old(root), ::view-transition-new(root) { animation: none; }
::view-transition-group(ky-dock) { z-index: 50; animation: none; }
::view-transition-old(ky-dock), ::view-transition-new(ky-dock) { animation: none; }
::view-transition-group(ky-dock-pill) {
  z-index: 51;
  animation-duration: 280ms;
  animation-timing-function: cubic-bezier(0.22, 1, 0.36, 1);
}
::view-transition-old(ky-dock-pill), ::view-transition-new(ky-dock-pill) { animation: none; height: 100%; }
::view-transition-group(ky-ico-0), ::view-transition-group(ky-ico-1),
::view-transition-group(ky-ico-2), ::view-transition-group(ky-ico-3) { z-index: 52; animation: none; }
::view-transition-old(ky-ico-0), ::view-transition-old(ky-ico-1),
::view-transition-old(ky-ico-2), ::view-transition-old(ky-ico-3) { animation: kyVtFadeOut 130ms ease both; }
::view-transition-new(ky-ico-0), ::view-transition-new(ky-ico-1),
::view-transition-new(ky-ico-2), ::view-transition-new(ky-ico-3) { animation: kyVtIcoPop 240ms cubic-bezier(0.22, 1, 0.36, 1) both; }
::view-transition-group(ky-bar) { z-index: 48; animation-duration: 180ms; }
::view-transition-old(ky-bar) { animation: kyVtFadeOut 130ms ease both; }
::view-transition-new(ky-bar) { animation: kyVtFadeIn 180ms ease both; }
::view-transition-group(ky-sheet) { z-index: 10; overflow: hidden; }
::view-transition-old(ky-sheet) { animation: kyVtFadeOut 160ms ease both; }
::view-transition-new(ky-sheet) { animation: kyVtFadeIn 200ms cubic-bezier(0.22, 1, 0.36, 1) both; }
html[data-vt="forward"]::view-transition-old(ky-sheet) { animation: kyVtOutLeft 230ms cubic-bezier(0.22, 1, 0.36, 1) both; }
html[data-vt="forward"]::view-transition-new(ky-sheet) { animation: kyVtInRight 260ms cubic-bezier(0.22, 1, 0.36, 1) both; }
html[data-vt="back"]::view-transition-old(ky-sheet) { animation: kyVtOutRight 230ms cubic-bezier(0.22, 1, 0.36, 1) both; }
html[data-vt="back"]::view-transition-new(ky-sheet) { animation: kyVtInLeft 260ms cubic-bezier(0.22, 1, 0.36, 1) both; }
@media (prefers-reduced-motion: reduce) {
  ::view-transition-group(*), ::view-transition-old(*), ::view-transition-new(*) { animation: none !important; }
}

"""
