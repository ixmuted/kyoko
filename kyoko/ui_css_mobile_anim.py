# kyoko/ui_css_mobile_anim.py — 44 GPU-composited (transform/opacity) 60fps mobile animations,
# per-page bottom-dock SVG click animations, and reduced-motion fallbacks. Zero backdrop-filter, zero static will-change.

UI_CSS_MOBILE_ANIM = r"""
@media (max-width: 899px) {
  /* 1-2: Page & sheet entrance */
  @keyframes mPageEnter { from { opacity: 0; transform: translate3d(0, 10px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mSheetFrameIn { from { opacity: 0.92; transform: translate3d(0, 8px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }

  /* 3-10: Bottom-dock active pill & per-page SVG icon click animations */
  @keyframes mDockNavPop { 0% { transform: scale(0.86); } 60% { transform: scale(1.06); } 100% { transform: scale(1); } }
  @keyframes mDockWsTile1 { 0% { transform: scale(1); } 40% { transform: translate3d(-1px, -1.5px, 0) scale(1.08); } 100% { transform: scale(1); } }
  @keyframes mDockWsTile2 { 0% { transform: scale(1); } 45% { transform: translate3d(1px, 1.5px, 0) scale(1.08); } 100% { transform: scale(1); } }
  @keyframes mDockUploadArrow { 0% { transform: translate3d(0, 2px, 0); opacity: 0.65; } 55% { transform: translate3d(0, -3px, 0); opacity: 1; } 100% { transform: translate3d(0, 0, 0); opacity: 1; } }
  @keyframes mDockUploadTray { 0% { transform: scaleX(1); } 45% { transform: scaleX(1.08) translate3d(0, 1px, 0); } 100% { transform: scaleX(1); } }
  @keyframes mDockLibLid1 { 0% { transform: translate3d(0, 0, 0); } 45% { transform: translate3d(0, -2.5px, 0); } 100% { transform: translate3d(0, 0, 0); } }
  @keyframes mDockLibLid2 { 0% { transform: translate3d(0, 0, 0); } 50% { transform: translate3d(0, -1.5px, 0); } 100% { transform: translate3d(0, 0, 0); } }
  @keyframes mDockGearSpin { 0% { transform: rotate(0deg) scale(0.92); } 65% { transform: rotate(98deg) scale(1.04); } 100% { transform: rotate(90deg) scale(1); } }

  /* 11-12: Scroll-collapse title transitions */
  @keyframes mTitleCollapseIn { from { opacity: 0; transform: translate3d(0, 6px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mLargeTitleOut { from { opacity: 1; transform: translate3d(0, 0, 0); } to { opacity: 0; transform: translate3d(0, -8px, 0); } }

  /* 13-17: Compact kebab popovers, menus, checkmarks, radios, switches */
  @keyframes mMenuPopIn { from { opacity: 0; transform: scale(0.92) translate3d(0, -6px, 0); } to { opacity: 1; transform: scale(1) translate3d(0, 0, 0); } }
  @keyframes mMenuItemStagger { from { opacity: 0; transform: translate3d(0, -4px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mCheckPop { 0% { opacity: 0; transform: scale(0.5); } 65% { opacity: 1; transform: scale(1.14); } 100% { opacity: 1; transform: scale(1); } }
  @keyframes mRadioSelect { 0% { transform: scale(0.985); } 55% { transform: scale(1.006); } 100% { transform: scale(1); } }
  @keyframes mSwitchThumbOn { 0% { transform: translate3d(16px, 0, 0) scale(0.9); } 60% { transform: translate3d(21px, 0, 0) scale(1.06); } 100% { transform: translate3d(20px, 0, 0) scale(1); } }

  /* 18-23: Buttons, capsules, badges, cards & stats */
  @keyframes mBtnTap { 0% { transform: scale(1); } 50% { transform: scale(0.94); } 100% { transform: scale(1); } }
  @keyframes mCapsuleTap { 0% { transform: scale(1); } 50% { transform: scale(0.96); } 100% { transform: scale(1); } }
  @keyframes mBadgeBounce { 0% { transform: scale(0.6); opacity: 0; } 70% { transform: scale(1.12); opacity: 1; } 100% { transform: scale(1); opacity: 1; } }
  @keyframes mCardEnter { from { opacity: 0; transform: translate3d(0, 12px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mCardPress { 0% { transform: scale(1); } 50% { transform: scale(0.985); } 100% { transform: scale(1); } }
  @keyframes mStatPop { from { opacity: 0; transform: translate3d(0, 8px, 0) scale(0.97); } to { opacity: 1; transform: translate3d(0, 0, 0) scale(1); } }

  /* 24-31: Bottom sheets, search pill, search results, chips, pagination */
  @keyframes mSheetSnapUp { from { opacity: 0.9; transform: translate3d(0, 14px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mSheetSnapHalf { from { opacity: 0.94; } to { opacity: 1; } }
  @keyframes mGrabberPulse { 0% { transform: scaleX(1); } 50% { transform: scaleX(1.25); } 100% { transform: scaleX(1); } }
  @keyframes mSearchPillExpand { from { opacity: 0; transform: translate3d(14px, 0, 0) scaleX(0.92); } to { opacity: 1; transform: translate3d(0, 0, 0) scaleX(1); } }
  @keyframes mSearchResultIn { from { opacity: 0; transform: translate3d(0, 8px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mChipPop { 0% { opacity: 0; transform: scale(0.84); } 70% { opacity: 1; transform: scale(1.04); } 100% { opacity: 1; transform: scale(1); } }
  @keyframes mChipRemove { from { opacity: 1; transform: scale(1); } to { opacity: 0; transform: scale(0.75); } }
  @keyframes mPagerTap { 0% { transform: scale(1); } 50% { transform: scale(0.9); } 100% { transform: scale(1); } }

  /* 32-34: Upload accordion, dropzone, counter */
  @keyframes mAdvExpand { from { opacity: 0; transform: translate3d(0, -6px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mDropzonePulse { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.015); } }
  @keyframes mCounterBump { 0% { transform: scale(1); } 50% { transform: scale(1.12); } 100% { transform: scale(1); } }

  /* 35-39: Settings drill-down & updates popup */
  @keyframes mSetDetailIn { from { opacity: 0; transform: translate3d(20px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mSetListIn { from { opacity: 0; transform: translate3d(-16px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mSetRowEnter { from { opacity: 0; transform: translate3d(0, 8px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mUpdatePopupIn { from { opacity: 0; transform: translate3d(0, 18px, 0) scale(0.95); } to { opacity: 1; transform: translate3d(0, 0, 0) scale(1); } }
  @keyframes mUpdateIconSpin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }

  /* 40-44: Info hub tabs, FAQ chevron, toast, empty state, progress glow */
  @keyframes mInfoTabSlide { from { opacity: 0; transform: translate3d(10px, 0, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
  @keyframes mFaqChevron { from { transform: rotate(0deg); } to { transform: rotate(180deg); } }
  @keyframes mToastSlideUp { from { opacity: 0; transform: translate3d(0, 16px, 0) scale(0.96); } to { opacity: 1; transform: translate3d(0, 0, 0) scale(1); } }
  @keyframes mEmptyFloat { 0%, 100% { transform: translate3d(0, 0, 0); } 50% { transform: translate3d(0, -4px, 0); } }
  @keyframes mProgressGlow { 0%, 100% { opacity: 1; } 50% { opacity: 0.72; } }

  /* ---------- Apply animations across mobile surfaces ---------- */
  .m-sheet-frame { animation: mSheetFrameIn 240ms var(--ease-sheet-in) both; }
  .page { animation: mPageEnter 240ms var(--ease-sheet-in) both; }
  .app-shell.is-scrolled .mb-collapse-title { animation: mTitleCollapseIn 180ms var(--ease-out) both; }
  .app-shell.is-scrolled .m-large-title { animation: mLargeTitleOut 160ms var(--ease-out) forwards; }

  /* Bottom dock per-page SVG icon click & entry animations */
  .mdock-item.active::before { animation: mDockNavPop 280ms var(--ease-sheet-in) both; }
  .mdock-item[data-dock="workstation"].is-tapped .ico-ws-t1,
  .mdock-item[data-dock="workstation"].is-entering .ico-ws-t1,
  .mdock-item[data-dock="workstation"].is-tapped .ico-ws-t4,
  .mdock-item[data-dock="workstation"].is-entering .ico-ws-t4 { transform-box: fill-box; transform-origin: center; animation: mDockWsTile1 340ms var(--ease-sheet-in) both; }
  .mdock-item[data-dock="workstation"].is-tapped .ico-ws-t2,
  .mdock-item[data-dock="workstation"].is-entering .ico-ws-t2,
  .mdock-item[data-dock="workstation"].is-tapped .ico-ws-t3,
  .mdock-item[data-dock="workstation"].is-entering .ico-ws-t3 { transform-box: fill-box; transform-origin: center; animation: mDockWsTile2 340ms var(--ease-sheet-in) 40ms both; }
  .mdock-item[data-dock="upload"].is-tapped .ico-up-arrow,
  .mdock-item[data-dock="upload"].is-entering .ico-up-arrow { transform-box: fill-box; transform-origin: center; animation: mDockUploadArrow 360ms var(--ease-sheet-in) both; }
  .mdock-item[data-dock="upload"].is-tapped .ico-up-tray,
  .mdock-item[data-dock="upload"].is-entering .ico-up-tray { transform-box: fill-box; transform-origin: center; animation: mDockUploadTray 320ms var(--ease-sheet-in) 30ms both; }
  .mdock-item[data-dock="history"].is-tapped .ico-lib-lid1,
  .mdock-item[data-dock="history"].is-entering .ico-lib-lid1 { transform-box: fill-box; transform-origin: center; animation: mDockLibLid1 340ms var(--ease-sheet-in) both; }
  .mdock-item[data-dock="history"].is-tapped .ico-lib-lid2,
  .mdock-item[data-dock="history"].is-entering .ico-lib-lid2 { transform-box: fill-box; transform-origin: center; animation: mDockLibLid2 340ms var(--ease-sheet-in) 40ms both; }
  .mdock-item[data-dock="settings"].is-tapped svg,
  .mdock-item[data-dock="settings"].is-entering svg { transform-origin: center; animation: mDockGearSpin 380ms var(--ease-sheet-in) both; }

  /* Popovers, menus, radios, switches */
  .ky-dd.is-open .ky-dd-menu, .ky-kebab.is-open .ky-kebab-menu, .kdd-pop.active, .menu-pop.active { animation: mMenuPopIn 190ms var(--ease-sheet-in) both; }
  .ky-dd.is-open .ky-dd-opt, .ky-kebab.is-open .ky-kebab-item, .kdd-pop.active .kdd-opt { animation: mMenuItemStagger 180ms var(--ease-out) both; }
  .ky-dd-opt.is-active .ky-dd-check, .ky-kebab-item.is-active .ky-dd-check, .kdd-opt.selected .ck, .m-radio-opt.is-selected .m-radio-ck { animation: mCheckPop 220ms var(--ease-sheet-in) both; }
  .m-radio-opt.is-selected { animation: mRadioSelect 200ms var(--ease-out); }
  .sw input:checked ~ .sw-thumb { animation: mSwitchThumbOn 220ms var(--ease-sheet-in); }

  /* Cards, stats, badges, search, chips, pager, upload, settings, updates, info */
  .stat-card { animation: mStatPop 260ms var(--ease-sheet-in) both; }
  .stat-card:nth-child(2) { animation-delay: 40ms; }
  .job, .h-item { animation: mCardEnter 240ms var(--ease-sheet-in) both; }
  .mdock-badge:not([hidden]) { animation: mBadgeBounce 260ms var(--ease-sheet-in) both; }
  body.hist-search-open .mb-hist-search { animation: mSearchPillExpand 220ms var(--ease-sheet-in) both; }
  .sr-item { animation: mSearchResultIn 220ms var(--ease-out) both; }
  .cat-chip, .shist-chip { animation: mChipPop 220ms var(--ease-sheet-in) both; }
  .cat-chip.is-removing { animation: mChipRemove 160ms var(--ease-out) forwards; }
  .pager-btn:active:not(:disabled) { animation: mPagerTap 160ms var(--ease-out); }
  .mb-capsule > .mb-btn:active { animation: mCapsuleTap 150ms var(--ease-out); }
  .adv-acc.is-open .acc-inner > * { animation: mAdvExpand 220ms var(--ease-sheet-in) both; }
  .dropzone.dragover { animation: mDropzonePulse 800ms ease-in-out infinite; }
  .tname-count.is-bumping { animation: mCounterBump 180ms var(--ease-out); }
  body[data-page="settings"].mobile-set-detail .set-section:not([hidden]) { animation: mSetDetailIn 240ms var(--ease-sheet-in) both; }
  body[data-page="settings"].mobile-set-list .set-nav { animation: mSetListIn 220ms var(--ease-sheet-in) both; }
  body[data-page="settings"].mobile-set-detail .row { animation: mSetRowEnter 220ms var(--ease-out) both; }
  .m-upd-card { animation: mUpdatePopupIn 260ms var(--ease-sheet-in) both; }
  #updateCheckBtn.is-checking .ico { animation: mUpdateIconSpin 0.85s linear infinite; }
  .info-panel.is-active { animation: mInfoTabSlide 220ms var(--ease-sheet-in) both; }
  .toast { animation: mToastSlideUp 240ms var(--ease-sheet-in) both; }
  .empty-state .il, .m-empty-icon { animation: mEmptyFloat 3.4s ease-in-out infinite; }
  .progress.indet > span { animation: kIndet 1.4s ease-in-out infinite, mProgressGlow 1.6s ease-in-out infinite; }
  .sheet-drag-zone:active .sheet-grabber { animation: mGrabberPulse 220ms var(--ease-out); }
}

@media (prefers-reduced-motion: reduce) {
  .m-sheet-frame, .page, .mdock-item::before, .mdock-item svg, .mdock-item svg *,
  .stat-card, .job, .h-item, .sr-item, .cat-chip, .m-upd-card, .info-panel,
  .toast, .empty-state .il, .m-empty-icon { animation: none !important; transition-duration: 1ms !important; }
}
"""
