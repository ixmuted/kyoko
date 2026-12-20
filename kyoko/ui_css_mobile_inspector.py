# kyoko/ui_css_mobile_inspector.py — Complete mobile redesign (<= 899px) of the
# Inspect Transfer / Files drawer (#insp): curved M3E sheet, horizontal pill tabs,
# segmented overview rows, clean monochrome file list with rounded checkboxes, and
# sticky action bar. Desktop (>= 900px) is strictly untouched.

UI_CSS_MOBILE_INSPECTOR = r"""
@media (max-width: 899px) {
  #insp.drawer {
    position: fixed !important;
    left: 0 !important;
    right: 0 !important;
    top: auto !important;
    bottom: 0 !important;
    width: 100% !important;
    max-width: 100% !important;
    height: auto !important;
    max-height: 52dvh !important;
    border: 0 !important;
    border-top: 1px solid var(--m-border) !important;
    border-radius: 28px 28px 0 0 !important;
    background: var(--bg-sheet) !important;
    display: flex !important;
    flex-direction: column !important;
    overflow: hidden !important;
    box-shadow: 0 -14px 44px rgba(0, 0, 0, 0.52);
    transform: translate3d(0, 104%, 0);
    visibility: hidden;
    opacity: 0;
    pointer-events: none;
    transition: transform 240ms cubic-bezier(0.3, 0, 0.8, 0.15), max-height 280ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s linear 240ms;
  }
  #insp.drawer.open {
    transform: translate3d(0, 0, 0);
    visibility: visible;
    opacity: 1;
    pointer-events: auto;
    transition: transform 300ms cubic-bezier(0.22, 1, 0.36, 1), max-height 280ms cubic-bezier(0.22, 1, 0.36, 1), visibility 0s;
  }
  #insp.drawer[data-insp-mode="detail"] { max-height: 86dvh !important; }
  #insp.drawer[data-dragging="true"] { transition: none !important; }
  #insp .insp-drag-zone {
    flex: none; height: 28px; min-height: 28px; display: flex; align-items: center; justify-content: center; touch-action: none;
  }
  #insp .insp-drag-zone .sheet-grabber {
    width: 34px; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.22);
  }
  html[data-theme="light"] #insp .insp-drag-zone .sheet-grabber { background: rgba(0, 0, 0, 0.22); }
  #insp .drawer-head {
    flex: none;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    padding: 4px 16px 12px;
    border-bottom: 1px solid var(--m-border);
    background: var(--bg-sheet);
    touch-action: none;
  }
  @keyframes kyScanFade { from { opacity: 0; transform: translate3d(0, 6px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  .insp-scan-fade { display: flex; flex-direction: column; gap: 8px; animation: kyScanFade 200ms cubic-bezier(0.22, 1, 0.36, 1); }
  #insp .drawer-title {
    min-width: 0;
    flex: 1 1 auto;
    display: flex;
    align-items: center;
    gap: 8px;
    font-family: var(--m-font-display);
    font-size: 16.5px;
    font-weight: 500;
    letter-spacing: -0.015em;
    color: var(--ink-primary);
  }
  #insp .drawer-title > span {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  #insp .drawer-head .icon-btn {
    width: 38px;
    height: 38px;
    min-width: 38px;
    min-height: 38px;
    border-radius: 50%;
    background: var(--bg-surface-2);
    border: 0;
    flex: none;
  }
  #insp .drawer-body {
    flex: 1 1 auto;
    min-height: 0;
    overflow-y: auto;
    overflow-x: clip;
    -webkit-overflow-scrolling: touch;
    padding: 12px 16px calc(24px + var(--safe-bottom));
    display: flex;
    flex-direction: column;
    gap: 12px;
  }

  /* Horizontal pill tabs */
  #insp .insp-tabs {
    display: flex;
    align-items: center;
    gap: 6px;
    overflow-x: auto;
    scrollbar-width: none;
    padding: 2px 0 4px;
    margin: 0;
    border: 0;
    flex: none;
  }
  #insp .insp-tabs::-webkit-scrollbar { display: none; }
  #insp .insp-tab {
    flex: none;
    height: 36px;
    padding: 0 14px;
    border-radius: 999px;
    border: 1px solid var(--m-border);
    background: var(--bg-surface);
    color: var(--ink-secondary);
    font-family: var(--font-ui);
    font-size: 13.5px;
    font-weight: 500;
    white-space: nowrap;
    transition: background-color 140ms ease, color 140ms ease, border-color 140ms ease;
  }
  #insp .insp-tab.active {
    background: var(--btn-primary-bg);
    color: var(--btn-primary-ink);
    border-color: transparent;
  }

  /* Settings-style 4-tile main menu */
  #insp .insp-menu-list {
    display: flex;
    flex-direction: column;
    gap: 2px;
    animation: kySlideInLeft 180ms var(--m-ease-std) both;
  }
  #insp .insp-menu-row {
    display: flex;
    align-items: center;
    gap: 14px;
    width: 100%;
    min-height: 48px;
    padding: 0 14px;
    border: 0;
    background: var(--bg-surface);
    color: var(--ink-primary);
    font-family: var(--font-ui);
    font-size: 14.5px;
    font-weight: 500;
    text-align: left;
    border-radius: var(--m-inner-r);
    transition: background-color 140ms var(--m-ease-std), transform 120ms var(--m-ease-std-acc);
  }
  #insp .insp-menu-row:first-child { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  #insp .insp-menu-row:last-child { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  #insp .insp-menu-row:active { background: var(--bg-surface-2); transform: scale(0.99); }
  #insp .insp-menu-ico { display: inline-flex; color: var(--ink-secondary); flex: none; }
  #insp .insp-menu-lbl { flex: 1 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  #insp .insp-menu-chev { display: inline-flex; color: var(--ink-muted); flex: none; }

  /* 2x2 Overview stat cards (matching Workstation) */
  #insp .insp-stats-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    animation: kySlideInRight 180ms var(--m-ease-std) both;
  }
  #insp .insp-stat {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 11px 12px;
    border-radius: var(--m-card);
    background: var(--bg-surface);
    border: 1px solid var(--m-border);
    min-width: 0;
  }
  #insp .insp-stat-k { font-size: 11.5px; color: var(--ink-muted); }
  #insp .insp-stat-v { font-size: 15px; font-weight: 600; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  #insp .insp-stat-s { font-size: 11px; color: var(--ink-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

  /* Overview & sub-page segmented M3E cards */
  #insp .insp-pane {
    display: flex;
    flex-direction: column;
    gap: 2px;
    min-width: 0;
    animation: kySlideInRight 180ms var(--m-ease-std) both;
  }
  /* Connect Swarm tile cleanly into tracker list below */
  #insp .insp-tr-stack.has-tr .insp-swarm-row {
    border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r) !important;
  }
  #insp .insp-tr-stack.has-tr #iTr .insp-file:first-child {
    border-radius: var(--m-inner-r) !important;
  }
  #insp .insp-tr-stack.has-tr #iTr .insp-file:only-child {
    border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card) !important;
  }
  #insp .insp-row {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    min-height: 42px;
    padding: 9px 12px;
    background: var(--bg-surface);
    border: 0;
    border-radius: var(--m-inner-r);
    font-size: 13px;
  }
  #insp .insp-row:first-child { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  #insp .insp-row:last-child { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  #insp .insp-row:only-child { border-radius: var(--m-card); }
  #insp .insp-row > span:first-child {
    flex: none;
    color: var(--ink-muted);
    font-size: 12.5px;
  }
  #insp .insp-row > span:last-child,
  #insp .insp-val-wrap {
    min-width: 0;
    display: inline-flex;
    align-items: center;
    justify-content: flex-end;
    gap: 6px;
    color: var(--ink-primary);
    text-align: right;
  }
  #insp .insp-val-trunc {
    max-width: 52vw;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 12.5px;
  }
  #insp .insp-val-wrap .icon-btn {
    width: 32px;
    height: 32px;
    min-width: 32px;
    min-height: 32px;
    border-radius: 50%;
    background: var(--bg-surface-2);
  }
  #insp .insp-btn-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
  }
  #insp .insp-btn-grid .btn {
    width: 100%;
    height: 44px;
    min-height: 44px;
    padding: 0 12px;
    border-radius: 999px;
    font-size: 13.5px;
  }

  /* Files tab: clean card list + sticky bottom bar */
  #insp #iFSearch {
    margin-bottom: 10px;
  }
  #insp #iFiles,
  #insp #iTr {
    max-height: none !important;
    display: flex;
    flex-direction: column;
    gap: 2px;
  }
  #insp .insp-file {
    display: flex;
    align-items: center;
    gap: 10px;
    min-height: 44px;
    padding: 9px 12px;
    background: var(--bg-surface);
    border: 0;
    border-radius: var(--m-inner-r);
  }
  #insp .insp-file:first-child { border-radius: var(--m-card) var(--m-card) var(--m-inner-r) var(--m-inner-r); }
  #insp .insp-file:last-child { border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card); }
  #insp .insp-file:only-child { border-radius: var(--m-card); }
  #insp .insp-file .fsel {
    appearance: none;
    -webkit-appearance: none;
    flex: none;
    width: 20px;
    height: 20px;
    margin: 0;
    border-radius: 6px;
    border: 1.75px solid var(--border-strong);
    background: transparent;
  }
  #insp .insp-file .fsel:checked {
    background: var(--m-accent) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%23ffffff' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 8.5L6.5 11.5L12.5 4.8'/%3E%3C/svg%3E") center/13px 13px no-repeat;
    border-color: var(--m-accent);
  }
  #insp .insp-file .nm {
    flex: 1 1 auto;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    font-size: 13px;
    color: var(--ink-primary);
  }
  #insp .insp-file .sz {
    flex: none;
    font-size: 12px;
    color: var(--ink-muted);
    font-variant-numeric: tabular-nums;
  }
  #insp .insp-files-bar {
    position: sticky;
    bottom: 0;
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 10px;
    padding: 10px 0 2px;
    background: var(--bg-sheet);
    border-top: 1px solid var(--m-border);
  }
  #insp .insp-files-bar .btn {
    width: 100%;
    height: 44px;
    min-height: 44px;
    padding: 0 12px;
    font-size: 13.5px;
  }

  /* Actions & Safety cards */
  #insp .insp-act-card {
    padding: 15px 16px;
    border-radius: var(--m-card);
    background: var(--bg-surface);
    border: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  #insp .insp-act-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 8px;
    margin-top: 4px;
  }
  #insp .insp-act-grid.single {
    grid-template-columns: minmax(0, 1fr);
  }
  #insp .insp-act-grid .btn {
    width: 100%;
    height: 44px;
    min-height: 44px;
    font-size: 13.5px;
  }
  html[data-theme="light"] #insp.drawer {
    box-shadow: 0 -12px 36px rgba(20, 20, 19, 0.16);
  }

  /* ---------- 7. Static Flicker-Free Header & Keyboard Footer Hide ---------- */
  .mobile-bar .mb-title {
    opacity: 1 !important;
    transform: none !important;
    font-family: var(--m-font-display);
    font-size: 21px;
    font-weight: 500;
    letter-spacing: -0.02em;
  }
  body.kb-open .mobile-dock {
    display: none !important;
  }
  body.kb-open .app-shell .page,
  body.kb-open .app-shell .page.wide {
    padding-bottom: 24px !important;
  }
  /* No MPA @view-transition on mobile: prevents Android WebView snapshot lag and ghost frames */

  /* ---------- 8. Updates Tile Merged Corners & Proper Labels/Lines ---------- */
  body[data-page="settings"] .set-rows > .upd-mobile-trigger-card {
    border-radius: var(--m-inner-r);
  }
  body[data-page="settings"] .set-rows > .upd-mobile-trigger-card.is-last,
  body[data-page="settings"] .set-rows > .upd-mobile-trigger-card:last-of-type {
    border-radius: var(--m-inner-r) var(--m-inner-r) var(--m-card) var(--m-card);
  }
  body[data-page="settings"] .set-rows > .upd-mobile-trigger-card.is-only {
    border-radius: var(--m-card);
  }
  body[data-page="settings"] .upd-meta-lines {
    display: flex;
    flex-direction: column;
    gap: 5px;
    margin-top: 8px;
    width: 100%;
  }
  body[data-page="settings"] .upd-meta-line {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    font-size: 13px;
    line-height: 1.35;
  }
  body[data-page="settings"] .upd-meta-line > span:first-child {
    color: var(--ink-muted);
  }
  body[data-page="settings"] .upd-meta-line > span:last-child {
    color: var(--ink-primary);
    font-weight: 500;
  }

  /* ---------- 9. Sleek Compact Multi-Select Floating Bar (Pause / Resume / Zip / Remove) ---------- */
  .app-shell .toolbar.is-select {
    left: 12px;
    right: 12px;
    bottom: calc(var(--m-dock-total) + 8px);
    padding: 10px 10px 10px;
    gap: 8px;
    border-radius: 22px;
    background: var(--m-pop);
    border: 1px solid var(--m-border);
    box-shadow: 0 12px 32px rgba(0, 0, 0, 0.45);
  }
  .app-shell .toolbar.is-select .sel-count {
    order: 1;
    flex: 1 1 auto;
    padding-left: 6px;
    font-size: 14px;
    font-weight: 600;
  }
  .app-shell .toolbar.is-select .btn.ghost {
    order: 1;
    height: 32px;
    min-height: 32px;
    padding: 0 10px;
    font-size: 12.5px;
    border-radius: 999px;
  }
  .app-shell .toolbar.is-select .btn.primary {
    order: 1;
    flex: 0 0 auto;
    height: 32px;
    min-height: 32px;
    padding: 0 14px;
    font-size: 12.5px;
    border-radius: 999px;
  }
  .app-shell .toolbar.is-select::after {
    content: "";
    order: 2;
    flex: 0 0 100%;
    height: 0;
    margin-top: -6px;
  }
  .app-shell .toolbar.is-select .btn.sm:not(.ghost):not(.primary) {
    order: 3;
    flex: 1 1 0;
    min-width: 0;
    flex-direction: column;
    gap: 4px;
    height: 48px;
    min-height: 48px;
    padding: 0 4px;
    border-radius: 14px;
    background: var(--bg-surface-2);
    font-size: 11px;
    line-height: 1.1;
  }
  .app-shell .toolbar.is-select .btn.sm:not(.ghost):not(.primary) svg {
    width: 16px;
    height: 16px;
  }
  .app-shell:has(.toolbar.is-select) .page {
    padding-bottom: 140px;
  }
  /* Smooth non-flickering micro-animations for mobile */
  #sCustom:not(.hidden) {
    animation: kySheetIn 200ms var(--m-ease-std-dec);
  }
  .mdock-item:active .mdock-ico {
    transform: scale(0.9);
    transition: transform 120ms var(--m-ease-std);
  }
  .app-shell .stat {
    transition: background-color 150ms var(--m-ease-std), transform 120ms var(--m-ease-std-acc);
  }
  .app-shell .stat:active {
    transform: scale(0.985);
  }
}
"""
