# kyoko/ui_css_mobile_polish.py — Extreme mobile micro-detail polish (<= 899px),
# light/dark surface parity, silky long-press multi-select animations, zero-overclipping
# ellipsis discipline, Workstation count-tag removal, and Categories chip SVG alignment.
# Desktop (>= 900px) is strictly untouched except the universal .chip-lbl flex fix.

UI_CSS_MOBILE_POLISH = r"""
/* ============================================================================
   UNIVERSAL FIX: Categories chip icon + label side-by-side (zero overlap)
   ============================================================================ */
.chip-lbl {
  display: inline-flex !important;
  flex-direction: row !important;
  flex-wrap: nowrap !important;
  align-items: center !important;
  gap: 8px;
  min-width: 0;
  flex: 1 1 auto;
  line-height: 1.25;
}
.chip-lbl svg {
  flex: none;
  display: block;
  color: var(--ink-muted);
}
.chip-lbl > span {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* ============================================================================
   MULTI-SELECT & MICRO-MOTION KEYFRAMES (compositor-only)
   ============================================================================ */
@keyframes kyCheckSlideIn {
  0% { opacity: 0; transform: translate3d(-10px, 0, 0) scale(0.7); }
  70% { opacity: 1; transform: translate3d(1px, 0, 0) scale(1.06); }
  100% { opacity: 1; transform: translate3d(0, 0, 0) scale(1); }
}
@keyframes kyLongPressPop {
  0% { transform: scale(0.975); }
  55% { transform: scale(1.016); }
  100% { transform: scale(1); }
}
@keyframes kySelectBarIn {
  0% { opacity: 0; transform: translate3d(0, 22px, 0) scale(0.96); }
  100% { opacity: 1; transform: translate3d(0, 0, 0) scale(1); }
}
@keyframes kyIndetSlide {
  0% { transform: translate3d(-100%, 0, 0); }
  100% { transform: translate3d(260%, 0, 0); }
}

@media (max-width: 899px) {
  /* ---------- 1. Remove Workstation 1/2/3 number tags ---------- */
  .mdock-badge,
  #mdockActive,
  .ws-filter .ky-dd-badge,
  #wsFilterCount,
  body[data-page="dashboard"] .group-head .n {
    display: none !important;
  }

  /* ---------- 2. Zero Overclipping & Proper Ellipsis (...) Discipline ---------- */
  .app-shell .page,
  body[data-page="settings"] .set-pane {
    overflow-x: hidden;
  }
  .app-shell .page,
  .app-shell .page.wide {
    padding-bottom: 20px;
  }
  .mb-title,
  .m-large-title,
  .set-nav-lbl,
  .kdd-trigger > span:first-child,
  .ky-dd-trigger > span:first-child,
  .ky-kebab-item > span,
  .ky-dd-opt > span,
  .menu-pop .menu-item > span,
  .kdd-pop .kdd-opt > span,
  .upd-modal-title-wrap > span {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .app-shell .kdd-trigger,
  .app-shell .ky-dd-trigger {
    gap: 10px;
    min-width: 0;
  }
  .app-shell .kdd-trigger > span:first-child {
    flex: 1 1 auto;
    text-align: left;
  }
  .app-shell .row-main,
  .app-shell .job-info,
  .app-shell .job-line,
  .app-shell .sr-main,
  .app-shell .insp-file,
  .app-shell .stat {
    min-width: 0;
  }
  .app-shell .job-info {
    overflow: hidden;
  }
  .app-shell .input,
  .app-shell input[type="text"],
  .app-shell input[type="number"],
  .app-shell input[type="search"],
  .app-shell input[type="url"] {
    text-overflow: ellipsis;
    font-size: 15px;
    transition: border-color var(--m-short-3) var(--m-ease-std),
                box-shadow var(--m-short-3) var(--m-ease-std),
                background-color var(--m-short-3) var(--m-ease-std);
  }
  .app-shell .input:focus,
  .app-shell .search-field:focus-within {
    box-shadow: 0 0 0 2px var(--m-accent-tint);
  }
  .app-shell .pill,
  .app-shell .badge {
    max-width: 100%;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .app-shell .insp-file .nm {
    min-width: 0;
    flex: 1 1 auto;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .app-shell .toast {
    max-width: calc(100vw - 32px);
    overflow-wrap: break-word;
  }

  /* Download folder path: clean single-line ellipsis with tap-to-expand */
  body[data-page="settings"] [data-setting-row="download_dir"] .dir-display {
    display: block;
    width: 100%;
    min-width: 0;
    padding: 12px 14px;
    border-radius: 12px;
    border: 1px solid var(--m-border);
    background: var(--bg-surface-2);
    color: var(--ink-secondary);
    font-family: var(--font-mono);
    font-size: 12.5px;
    line-height: 1.4;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
    cursor: pointer;
    transition: background-color var(--m-short-3) var(--m-ease-std);
  }
  body[data-page="settings"] [data-setting-row="download_dir"] .dir-display.is-expanded {
    white-space: normal;
    overflow-wrap: anywhere;
    text-overflow: clip;
  }
  body[data-page="settings"] [data-setting-row="download_dir"] .dir-display:active {
    background: var(--bg-surface-3);
  }

  /* Custom search sources: clean URL ellipsis */
  body[data-page="settings"] .custom-sources-card #srcList .row-title,
  body[data-page="settings"] .custom-sources-card #srcList .row-desc {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  /* ---------- 3. Categories Chip Polish (zero SVG/text overlap) ---------- */
  body[data-page="settings"] .categories-card #catChips .chip {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    width: 100%;
    min-height: 46px;
    padding: 0 6px 0 14px;
    border: 1px solid var(--m-border);
    border-radius: 14px;
    background: var(--bg-surface-2);
    color: var(--ink-primary);
    font-size: 14.5px;
    font-weight: 500;
    animation: kyCardIn var(--m-short-4) var(--m-ease-std-dec);
    transition: background-color var(--m-short-2) var(--m-ease-std), transform var(--m-short-2) var(--m-ease-std-acc);
  }
  body[data-page="settings"] .categories-card #catChips .chip-lbl {
    display: inline-flex;
    align-items: center;
    gap: 10px;
    min-width: 0;
    flex: 1 1 auto;
  }
  body[data-page="settings"] .categories-card #catChips .chip-lbl svg {
    width: 15px;
    height: 15px;
    flex: none;
    color: var(--ink-muted);
  }
  body[data-page="settings"] .categories-card #catChips .chip:active {
    background: var(--bg-surface-3);
    transform: scale(0.99);
  }
  body[data-page="settings"] .categories-card #catAdd {
    border-radius: 12px;
    padding: 0 16px;
  }

  /* ---------- 4. Silky Press-and-Hold Multi-Select & Card Micro-Craft ---------- */
  .app-shell .job {
    padding: 14px 15px;
    border: 1px solid var(--m-border);
    user-select: none;
    -webkit-user-select: none;
    -webkit-touch-callout: none;
    transition: transform var(--m-short-3) var(--m-ease-std),
                background-color var(--m-short-3) var(--m-ease-std),
                border-color var(--m-short-3) var(--m-ease-std),
                box-shadow var(--m-short-3) var(--m-ease-std);
  }
  .app-shell .job:last-child {
    border-bottom: 1px solid var(--m-border);
  }
  .app-shell .job.is-pressing {
    transform: scale(0.982);
    background: var(--bg-surface-2);
    border-color: var(--m-accent);
    box-shadow: 0 0 0 2px var(--m-accent-tint);
  }
  .app-shell .job.is-lp-pop {
    animation: kyLongPressPop 280ms cubic-bezier(0.34, 1.56, 0.64, 1);
  }
  body.is-selecting .app-shell .stats, body.is-selecting .app-shell #queueToolbar, body.is-selecting .app-shell #hToolbar, body.is-selecting .app-shell .mb-search, body.is-selecting .app-shell .lib-search-row { display: none !important; }
  body.is-selecting .app-shell .selecting::before { content: attr(data-sel-heading); display: block; padding: 4px 12px 10px; font-family: var(--m-font-display); font-size: 24px; font-weight: 600; letter-spacing: -0.02em; color: var(--ink-primary); }
  .app-shell .selecting .job { grid-template-columns: 22px minmax(0, 1fr) auto; align-items: center; column-gap: 14px; min-height: 54px; padding: 14px 12px; border: 0; border-bottom: 1px solid rgba(255, 255, 255, 0.05); border-radius: 14px; background: transparent; box-shadow: none; transition: background-color 140ms ease; }
  .app-shell .selecting .job:last-child { border-bottom-color: transparent; }
  html.light .app-shell .selecting .job, html[data-theme="light"] .app-shell .selecting .job { border-bottom-color: rgba(0, 0, 0, 0.05); }
  .app-shell .selecting .job.selected, .app-shell .selecting .job.selected:hover { border-color: transparent; background: rgba(76, 141, 246, 0.09); box-shadow: none; }
  html.light .app-shell .selecting .job.selected, html[data-theme="light"] .app-shell .selecting .job.selected { background: rgba(26, 115, 232, 0.08); }
  .app-shell .selecting .job-check { display: flex; align-items: center; justify-content: center; align-self: center; }
  .app-shell .job-check input[type="checkbox"]:not(.sw input):not([role="switch"]) {
    appearance: none;
    -webkit-appearance: none;
    position: relative;
    width: 22px;
    height: 22px;
    margin: 0;
    border-radius: 7px;
    border: 1.75px solid var(--border-strong);
    background: transparent;
    cursor: pointer;
    transition: background-color var(--m-short-3) var(--m-ease-std),
                border-color var(--m-short-3) var(--m-ease-std),
                transform var(--m-short-2) cubic-bezier(0.34, 1.56, 0.64, 1);
  }
  .app-shell .job-check input[type="checkbox"]:not(.sw input):not([role="switch"]):checked {
    background: var(--m-accent) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%23ffffff' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 8.5L6.5 11.5L12.5 4.8'/%3E%3C/svg%3E") center/14px 14px no-repeat;
    border-color: var(--m-accent);
    transform: scale(1.04);
  }
  body.add-sheet-open .app-shell .toolbar.is-select,
  body.sheet-open .app-shell .toolbar.is-select {
    opacity: 0;
    pointer-events: none;
    transform: translate3d(0, 16px, 0);
  }
  .app-shell .toolbar.is-select {
    border: 1px solid var(--m-border);
    animation: kySelectBarIn 260ms var(--m-ease-emp-dec) both;
  }
  .app-shell .toolbar.is-select .sel-count {
    font-variant-numeric: tabular-nums;
  }

  /* Transfer & Library filename clean 2-line clamp + status-tinted icon tiles */
  .app-shell .job-name {
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    overflow: hidden;
    text-overflow: ellipsis;
    overflow-wrap: break-word;
    word-break: normal;
    font-size: 14.75px;
    font-weight: 500;
    line-height: 1.34;
    letter-spacing: -0.006em;
  }
  .app-shell .job-ico {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    border: 1px solid var(--m-border);
  }
  .app-shell .job.st-ok .job-ico,
  .app-shell .job.st-warn .job-ico,
  .app-shell .job.st-bad .job-ico,
  .app-shell .job.st-acc .job-ico,
  .app-shell .job.st-info .job-ico,
  .app-shell .job .job-ico {
    background: var(--bg-surface-2);
    color: var(--ink-secondary);
    border-color: var(--m-border);
  }
  .app-shell .job-actions .icon-btn {
    border: 1px solid var(--m-border);
  }
  .app-shell .job .progress {
    height: 4px;
    margin-top: 10px;
  }
  .app-shell .job .progress > span {
    transition: width 420ms var(--m-ease-std);
    border-radius: 999px;
  }
  .app-shell .job .progress.indet > span {
    width: 38% !important;
    animation: kyIndetSlide 1.35s var(--m-ease-std) infinite;
  }

  /* ---------- 5. Settings Sub-Pages Micro-Craft ---------- */
  /* Zero-reflow top bar & silky dropdown-curve Settings transitions */
  body[data-page="settings"].mobile-set-detail .set-pane {
    animation: kySlideInRight 180ms var(--m-ease-std) both;
  }
  body[data-page="settings"].mobile-set-list.is-back-nav .set-rail {
    animation: kySlideInLeft 180ms var(--m-ease-std) both;
  }

  /* Engine loopback table: never clip off-screen on 360dp phones */
  body[data-page="settings"] .set-table {
    display: table !important;
    width: 100%;
    table-layout: fixed;
    border-collapse: separate;
    border-spacing: 0;
    margin-top: 10px;
    background: var(--bg-surface);
    border: 1px solid var(--m-border);
    border-radius: var(--m-card);
    overflow: hidden;
  }
  body[data-page="settings"] .set-table thead,
  body[data-page="settings"] .set-table tbody {
    min-width: 0 !important;
  }
  body[data-page="settings"] .set-table th,
  body[data-page="settings"] .set-table td {
    padding: 10px 6px;
    font-size: 11.5px;
    text-align: left;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  body[data-page="settings"] .set-table th {
    font-size: 11px;
    font-weight: 500;
    color: var(--ink-muted);
    border-bottom: 1px solid var(--m-divider);
  }
  body[data-page="settings"] .set-table th:first-child,
  body[data-page="settings"] .set-table td:first-child { width: 38%; padding-left: 12px; }
  body[data-page="settings"] .set-table th:nth-child(2),
  body[data-page="settings"] .set-table td:nth-child(2) { width: 20%; }
  body[data-page="settings"] .set-table th:nth-child(3),
  body[data-page="settings"] .set-table td:nth-child(3) { width: 24%; }
  body[data-page="settings"] .set-table th:last-child,
  body[data-page="settings"] .set-table td:last-child {
    width: 18%; text-align: right; padding-right: 12px; font-variant-numeric: tabular-nums;
  }
  body[data-page="settings"] .set-table .badge { padding: 2px 7px; font-size: 10.5px; }

  /* Theme picker cards micro-polish */
  body[data-page="settings"] .theme-picker {
    gap: 8px;
  }
  body[data-page="settings"] .theme-opt {
    padding: 6px;
    border-radius: 16px;
    background: var(--bg-surface-2);
    border: 1.5px solid transparent;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 6px;
    font-size: 12.5px;
    font-weight: 500;
    color: var(--ink-secondary);
    transition: border-color var(--m-short-3) var(--m-ease-std),
                box-shadow var(--m-short-3) var(--m-ease-std),
                transform var(--m-short-2) var(--m-ease-std-acc);
  }
  body[data-page="settings"] .theme-opt:active {
    transform: scale(0.96);
  }
  body[data-page="settings"] .theme-opt.active {
    border-color: var(--m-accent);
    color: var(--ink-primary);
    box-shadow: 0 0 0 3px var(--m-accent-tint);
  }

  /* Danger Zone: uniform fixed-width pill column */
  body[data-page="settings"] [data-cat-pane="danger"] .btn.danger {
    width: 136px !important;
    min-width: 136px !important;
    max-width: 136px !important;
    padding: 0 12px !important;
    justify-content: center;
    text-align: center;
    white-space: nowrap;
    flex-shrink: 0;
  }

  /* Notifications badge optical alignment */
  body[data-page="settings"] .row-title .badge {
    margin-left: 6px;
    vertical-align: middle;
  }

  /* Create Torrent sheet bottom breathing room */
  #createTorrentSheet .ky-sheet-body {
    padding-bottom: 12px;
  }

  /* ---------- 6. Light Mode Full Mobile Parity ---------- */
  html[data-theme="light"] .ky-kebab-menu,
  html[data-theme="light"] .ky-dd-menu,
  html[data-theme="light"] .menu-pop,
  html[data-theme="light"] .kdd-pop {
    box-shadow: 0 12px 32px rgba(20, 20, 19, 0.14);
    scrollbar-color: rgba(0, 0, 0, 0.18) transparent;
  }
  html[data-theme="light"] .ky-kebab-menu::-webkit-scrollbar-thumb,
  html[data-theme="light"] .ky-dd-menu::-webkit-scrollbar-thumb,
  html[data-theme="light"] .kdd-pop::-webkit-scrollbar-thumb,
  html[data-theme="light"] .menu-pop::-webkit-scrollbar-thumb {
    background: rgba(0, 0, 0, 0.18);
  }
  html[data-theme="light"] .ky-kebab-item:active:not(:disabled),
  html[data-theme="light"] .ky-dd-opt:active,
  html[data-theme="light"] .menu-pop .menu-item:active,
  html[data-theme="light"] .kdd-pop .kdd-opt:active,
  html[data-theme="light"] body[data-page="settings"] .categories-card #catChips .chip .x:active {
    background: rgba(0, 0, 0, 0.05);
  }
  html[data-theme="light"] #searchDrawer .sheet-grabber,
  html[data-theme="light"] #createTorrentSheet .sheet-grabber,
  html[data-theme="light"] .app-shell .composer::before {
    background: rgba(0, 0, 0, 0.22);
  }
  html[data-theme="light"] .app-shell .composer,
  html[data-theme="light"] .app-shell .toolbar.is-select {
    box-shadow: 0 12px 36px rgba(20, 20, 19, 0.16);
  }
  html[data-theme="light"] .app-shell .toolbar.is-select .btn.sm:not(.ghost):not(.primary) {
    background: rgba(0, 0, 0, 0.05);
  }
  html[data-theme="light"] body[data-page="settings"] [data-cat-pane="danger"] .btn.danger {
    background: rgba(217, 48, 37, 0.10);
    color: #C5221F;
  }
  html[data-theme="light"] .sw input:disabled:checked + .sw-track {
    background: #C5D9F8;
  }
  html[data-theme="light"] .sw input:disabled:checked ~ .sw-thumb {
    background: #FFFFFF;
  }

}
"""
