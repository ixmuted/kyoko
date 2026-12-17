# kyoko/ui_css_mobile.py — Complete Android/Mobile OLED dark redesign: bottom navigation dock,
# spring sidebar drawer, collapsible Recents filter, mobile Settings drill-down, zero text overflow,
# zero wasted bottom space, and strictly equalized buttons.
UI_CSS_MOBILE = r"""
/* ============================================================================
   GLOBAL POLISH: MOTION, COLLAPSIBLE RECENTS, EQUAL MODALS & OVERFLOW GUARDS
   ============================================================================ */
html, body { -webkit-tap-highlight-color: transparent; overscroll-behavior-y: contain;
}
.mobile-dock,
.sb-mobile-settings-btn { display: none;
}
.btn, .icon-btn, .sb-item, .set-nav-btn, .mb-circle-btn, .sb-recent-filter-btn, .mdock-item, .chip { transition: transform 140ms cubic-bezier(0.22, 1, 0.36, 1), background-color 160ms ease, border-color 160ms ease, color 160ms ease, opacity 160ms ease;
}
.btn:active:not(:disabled), .icon-btn:active:not(:disabled), .mb-circle-btn:active:not(:disabled),
.mdock-item:active { transform: scale(0.96);
}
.sw-thumb { transition: transform 220ms cubic-bezier(0.34, 1.56, 0.64, 1), background-color 180ms ease !important;
}
/* Modern Recents header + collapsible pill filter */
.sb-section-head { display: flex; align-items: center; justify-content: space-between; gap: 8px;
}
.sb-recent-filter-btn { display: inline-flex; align-items: center; justify-content: center; width: 28px; height: 28px; border-radius: 999px; border: 0; background: transparent; color: var(--ink-muted); cursor: pointer;
}
.sb-recent-filter-btn:hover,
.sb-recent-filter-btn[aria-expanded="true"] { background: var(--bg-surface-2); color: var(--ink-primary);
}
.sb-recents-search { max-height: 0; opacity: 0; overflow: hidden; margin: 0 4px; padding: 0 12px; border: 1px solid transparent; border-radius: 999px; background: var(--bg-surface-2); pointer-events: none; transition: max-height 220ms cubic-bezier(0.22, 1, 0.36, 1), opacity 180ms ease, margin 200ms ease, border-color 160ms ease;
}
.sb-recents-search[data-open="true"] { max-height: 40px; height: 36px; opacity: 1; margin: 4px 4px 10px; border-color: var(--border-subtle); pointer-events: auto;
}
.sb-recents-search .search-clear-btn { width: 22px; height: 22px; flex: none; margin-right: -4px; }
input[type="search"]::-webkit-search-cancel-button { -webkit-appearance: none; appearance: none; }
.sb-view-all { display: flex !important; align-items: center; justify-content: space-between; padding: 8px 10px !important; border-radius: 10px;
}
.sb-view-all:hover { background: var(--bg-surface-2); }
.set-nav-lbl { flex: 1; text-align: left; }
.set-nav-chev { display: none; color: var(--ink-muted); }
.set-mobile-back { display: none; }
/* Equalized modal action buttons everywhere */
.modal-actions { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(120px, 1fr)); gap: 10px !important;
}
.modal-actions .btn { width: 100%; min-height: 42px; justify-content: center; border-radius: 999px;
}
@keyframes kySlideInRight {
from { opacity: 0; transform: translateX(14px); }
  to { opacity: 1; transform: translateX(0); }
}
/* ============================================================================
   MOBILE & ANDROID COMPLETE REDESIGN (<= 820px) — CLAUDE OLED DARK SYSTEM
   ============================================================================ */
@media (max-width: 820px) {
  :root,
  [data-theme="dark"],
  html.dark { --bg-canvas: #0D0D0D; --bg-sidebar: #141414; --bg-surface: #1A1A1A; --bg-surface-1: #161616; --bg-surface-2: #242424; --bg-surface-3: #2E2E2E; --bg-scrim: rgba(0, 0, 0, 0.72); --border-hairline: rgba(255, 255, 255, 0.07); --border-subtle: rgba(255, 255, 255, 0.11); --border-medium: rgba(255, 255, 255, 0.16); --border-strong: rgba(255, 255, 255, 0.26); --ink-primary: #F4F4F4; --ink-secondary: #A3A3A3; --ink-muted: #7C7C7C; --ink-subtle: #525252; --btn-primary-bg: #EDEDED; --btn-primary-hover: #FFFFFF; --btn-primary-ink: #121212; --btn-primary-fg: #121212; --accent-brand: #D97757;
  }
  /* Hide all scrollbars on Android / mobile like native apps */
  html, body, * { scrollbar-width: none !important; -ms-overflow-style: none !important; }
  html::-webkit-scrollbar, body::-webkit-scrollbar, *::-webkit-scrollbar { display: none !important; width: 0 !important; height: 0 !important; }
  /* Tight viewport fit — eliminate excess bottom gaps */
  body, .app-shell, .app-main { min-height: 100dvh !important; overflow-x: hidden;
  }
  .page, .ws-shell, .page.wide { min-width: 0 !important; max-width: 100% !important; padding: 8px 14px calc(78px + env(safe-area-inset-bottom)) !important; overflow-x: hidden;
  }
  .empty, .ws-empty { padding: 36px 16px !important; min-height: 0 !important;
  }
  /* Equal-sized circular mobile top bar */
  .mobile-bar { height: 58px !important; padding: 6px 14px !important; background: color-mix(in srgb, var(--bg-canvas) 90%, transparent) !important; -webkit-backdrop-filter: blur(20px) saturate(140%) !important; backdrop-filter: blur(20px) saturate(140%) !important; border-bottom: 0 !important;
  }
  .mb-circle-btn { width: 42px !important; height: 42px !important; min-width: 42px !important; min-height: 42px !important; border-radius: 999px !important; background: var(--bg-surface-2) !important; border: 1px solid var(--border-hairline) !important; color: var(--ink-primary) !important; display: inline-flex !important; align-items: center; justify-content: center; padding: 0 !important;
  }
  .mb-spacer { width: 42px; height: 42px; flex: 0 0 42px;
  }
  .mb-page-title { font-size: 17px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary);
  }
  .mobile-bar .sb-brand .sb-wordmark { font-family: var(--font-serif); font-size: 20px; font-weight: 500; letter-spacing: -0.02em;
  }
  /* Claude-style Bottom Navigation Dock (Workstation / Library / Upload) */
  .mobile-dock { position: fixed; left: 0; right: 0; bottom: 0; z-index: 45; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 6px; padding: 8px 14px max(10px, env(safe-area-inset-bottom)); background: color-mix(in srgb, var(--bg-canvas) 94%, transparent); -webkit-backdrop-filter: blur(22px) saturate(150%); backdrop-filter: blur(22px) saturate(150%); border-top: 1px solid var(--border-hairline);
  }
  .mdock-item { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 3px; height: 46px; border-radius: 999px; color: var(--ink-muted); font-size: 11px; font-weight: 500; text-decoration: none;
  }
  .mdock-item.active { background: var(--bg-surface-2); color: var(--ink-primary);
  }
  /* Smooth GPU-accelerated Sidebar Drawer — zero wasted bottom space */
  .sidebar { position: fixed !important; top: 0 !important; bottom: 0 !important; left: 0 !important; height: 100dvh !important; max-height: 100dvh !important; width: min(84vw, 316px) !important; background: var(--bg-sidebar) !important; border-right: 1px solid var(--border-hairline) !important; transform: translate3d(-104%, 0, 0) !important; transition: transform 300ms cubic-bezier(0.22, 1, 0.36, 1) !important; will-change: transform; display: flex !important; flex-direction: column !important; padding: 12px 12px max(12px, env(safe-area-inset-bottom)) !important;
  }
  .app-shell.mobile-open .sidebar { transform: translate3d(0, 0, 0) !important;
  }
  .scrim { background: var(--bg-scrim) !important; -webkit-backdrop-filter: blur(4px); backdrop-filter: blur(4px); transition: opacity 260ms cubic-bezier(0.22, 1, 0.36, 1), visibility 260ms !important;
  }
.sidebar .sb-head { padding: 4px 8px 10px !important; flex: 0 0 auto; }
  .sidebar .sb-wordmark { font-family: var(--font-serif) !important; font-size: 24px !important; font-weight: 500 !important; letter-spacing: -0.02em;
  }
.sidebar .sb-nav { flex: 0 0 auto; }
  .sidebar .sb-cta { flex: 0 0 auto; margin-bottom: 6px; }
  .sidebar .sb-section { flex: 1 1 auto !important; min-height: 0 !important; overflow-y: auto !important; margin-bottom: 0 !important; padding-bottom: 4px !important;
  }
  .sidebar .sb-item { min-height: 44px !important; border-radius: 14px !important; padding: 0 12px !important; font-size: 15px !important; gap: 12px !important;
  }
  .sidebar .sb-item-primary { border-radius: 999px !important; background: var(--btn-primary-bg) !important; color: var(--btn-primary-ink) !important; font-weight: 500 !important;
  }
.sidebar .sb-item-primary .sb-plus { background: transparent !important; color: inherit !important; }
  .sidebar .sb-section-head { font-size: 13px !important; font-weight: 500 !important; color: var(--ink-muted) !important; padding: 8px 10px 2px !important; text-transform: none !important; letter-spacing: 0 !important;
  }
  .sidebar .sb-foot { flex: 0 0 auto !important; margin-top: 6px !important; padding: 10px 2px 0 !important; border-top: 1px solid var(--border-hairline); display: flex !important; align-items: center !important; justify-content: space-between !important; gap: 8px !important;
  }
  .sb-mobile-settings-btn { display: inline-flex !important; align-items: center; justify-content: center; width: 42px !important; height: 42px !important; border-radius: 999px !important; background: var(--bg-surface-2) !important; border: 1px solid var(--border-hairline) !important; color: var(--ink-primary) !important; flex: 0 0 42px;
  }
  .sidebar .sb-status-pill { flex: 1 1 auto; min-width: 0; height: 42px; padding: 0 12px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important;
  }
  .sidebar .sb-foot-actions .icon-btn { width: 42px !important; height: 42px !important; border-radius: 999px !important; background: var(--bg-surface-2) !important; border: 1px solid var(--border-hairline) !important;
  }
  /* Equal-sized buttons & strict overflow protection across ALL pages */
  .btn { min-height: 42px !important; border-radius: 999px !important; padding: 0 14px !important; font-size: 13.5px !important; justify-content: center; white-space: nowrap;
  }
.btn.sm { min-height: 38px !important; padding: 0 12px !important; font-size: 13px !important; }
  .btn.primary, .btn-primary { background: var(--btn-primary-bg) !important; color: var(--btn-primary-ink) !important; border-color: transparent !important; font-weight: 500 !important;
  }
  .form-card, .panel, .dropzone, .field, .row, .row-main, .t-card, .ws-card { min-width: 0 !important; max-width: 100% !important;
  }
  .form-card { padding: 16px !important; border-radius: 20px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; overflow: hidden;
  }
.form-card-head { align-items: flex-start !important; gap: 12px !important; }
  .form-card-title, .form-card-sub, .dz-title, .dz-sub, .form-hint, .row-desc, .mono, .hash, #storage, .t-title { overflow-wrap: anywhere !important; word-break: break-word !important; max-width: 100% !important;
  }
  .dropzone { padding: 20px 14px !important; border-radius: 16px !important; gap: 10px !important;
  }
  .dz-actions { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important;
  }
.dz-actions .btn { width: 100% !important; }
  .up-chosen { display: flex !important; align-items: center !important; gap: 8px !important; min-width: 0 !important; width: 100% !important;
  }
  .up-chosen .nm { flex: 1 1 auto !important; min-width: 0 !important; overflow: hidden !important; text-overflow: ellipsis !important; white-space: nowrap !important;
  }
.form-row-2 { grid-template-columns: 1fr !important; gap: 12px !important; }
  .chips { display: grid !important; grid-template-columns: repeat(2, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important;
  }
  .chips .chip { width: 100% !important; min-height: 38px !important; justify-content: center !important; border-radius: 999px !important;
  }
  .form-foot { display: flex !important; flex-direction: column !important; align-items: stretch !important; gap: 10px !important; padding-top: 12px !important;
  }
.form-foot .btn { width: 100% !important; min-height: 46px !important; }
  .toolbar { display: flex !important; flex-direction: column !important; align-items: stretch !important; gap: 8px !important;
  }
  .toolbar .tb-group { display: grid !important; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)) !important; gap: 8px !important; width: 100% !important;
  }
.toolbar .tb-group .search-field { grid-column: 1 / -1; width: 100% !important; }
  .toolbar .tb-group .btn,
  .row-ctl .btn,
  .row-ctl a.btn,
  #resultBody .cluster .btn,
  .t-actions .btn { width: 100% !important; min-height: 42px !important; justify-content: center !important;
  }
.row-ctl { width: 100%; }
  .row-ctl[style*="display:flex"],
  #resultBody .cluster {
    display: grid !important;
    grid-template-columns: repeat(auto-fit, minmax(0, 1fr)) !important;
    gap: 8px !important;
    width: 100% !important;
  }
  .modal-dialog, .ck-dialog { border-radius: 22px !important; background: var(--bg-surface) !important;
  }
  /* Mobile Settings — Claude Grouped Cards + Smooth Drill-Down */
body[data-page="settings"] .page-head { margin-bottom: 12px !important; gap: 10px !important; }
  body[data-page="settings"] .page-title { font-size: 28px !important; font-weight: 600 !important; letter-spacing: -0.025em !important; }
  body[data-page="settings"] .page-sub { display: none; }
  body[data-page="settings"] .page-actions { width: 100%; }
  body[data-page="settings"] #modeBtn { width: 100%; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 14px !important; min-height: 44px !important;
  }
  body[data-page="settings"] .set-rail { position: static !important; margin: 0 !important; padding: 0 !important; background: transparent !important; border-bottom: 0 !important; backdrop-filter: none !important; gap: 14px !important;
  }
  body[data-page="settings"] .set-search-wrap .search-field { height: 44px !important; border-radius: 999px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; padding: 0 14px !important;
  }
  body[data-page="settings"] .set-nav { display: flex !important; flex-direction: column !important; gap: 0 !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 18px !important; padding: 0 !important; overflow: hidden !important;
  }
  body[data-page="settings"] .set-nav-sep { display: block !important; height: 12px !important; background: var(--bg-canvas) !important; border-top: 1px solid var(--border-hairline); border-bottom: 1px solid var(--border-hairline);
  }
  body[data-page="settings"] .set-nav-btn { width: 100% !important; min-height: 54px !important; padding: 0 16px !important; border-radius: 0 !important; background: transparent !important; border: 0 !important; border-bottom: 1px solid var(--border-hairline) !important; display: flex !important; align-items: center !important; gap: 14px !important; font-size: 15.5px !important; color: var(--ink-primary) !important;
  }
body[data-page="settings"] .set-nav-btn:last-child { border-bottom: 0 !important; }
  body[data-page="settings"] .set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger) !important; }
  body[data-page="settings"] .set-nav-btn.active { background: var(--bg-surface-2) !important; }
  body[data-page="settings"] .set-nav-chev { display: inline-flex !important; align-items: center; opacity: 0.6; }
  body[data-page="settings"].mobile-set-list .set-pane { display: none !important; }
  body[data-page="settings"].mobile-set-detail .page-head,
  body[data-page="settings"].mobile-set-detail .set-rail { display: none !important; }
  body[data-page="settings"].mobile-set-detail .set-pane { display: block !important; animation: kySlideInRight 220ms cubic-bezier(0.22, 1, 0.36, 1);
  }
  body[data-page="settings"].mobile-set-detail .set-mobile-back { display: flex !important; align-items: center; margin-bottom: 12px;
  }
  body[data-page="settings"] .set-back-btn { padding: 0 14px 0 8px !important; min-height: 38px !important; background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 999px !important;
  }
  body[data-page="settings"] .set-rows { background: var(--bg-surface) !important; border: 1px solid var(--border-hairline) !important; border-radius: 18px !important; padding: 4px 16px !important;
  }
  body[data-page="settings"] .set-rows .row { padding: 14px 0 !important; border-bottom: 1px solid var(--border-hairline) !important;
  }
body[data-page="settings"] .set-rows .row:last-child { border-bottom: 0 !important; }
  body[data-page="settings"] .set-section-title { font-size: 22px !important; font-weight: 600 !important; }
}
@media (prefers-reduced-motion: reduce) {
  .sidebar, .scrim, .sb-recents-search, .btn, .icon-btn, .sw-thumb, .mdock-item { animation: none !important; transition: none !important;
  }
}
"""
