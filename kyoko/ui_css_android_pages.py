# kyoko/ui_css_android_pages.py — Android-only page, sheet, settings, docs & low-end CSS.
# Scoped strictly under html.is-android-app so the web app is untouched.

UI_CSS_ANDROID_PAGES = r"""
/* ============================================================================
DRAGGABLE BOTTOM SHEETS (Search Torrents, Create Torrent)
============================================================================ */
html.is-android-app .sheet-scrim { position: fixed; inset: 0; z-index: 1000; background: rgba(0, 0, 0, 0.62); opacity: 0; pointer-events: none; transition: opacity 220ms var(--ease-out); }
html.is-android-app .sheet-scrim.is-open { opacity: 1; pointer-events: auto; }
html.is-android-app .ky-bottom-sheet { position: fixed !important; left: 0 !important; right: 0 !important; bottom: 0 !important; top: auto !important; width: 100% !important; max-width: 100% !important; height: 90dvh !important; max-height: 92dvh !important; z-index: 1010 !important; display: flex; flex-direction: column; background: var(--bg-sheet) !important; border-radius: 28px 28px 0 0 !important; border-top: 1px solid rgba(255, 255, 255, 0.08); transform: translate3d(0, 100%, 0); pointer-events: none; visibility: hidden; contain: layout style paint; backface-visibility: hidden; transition: transform var(--dur-sheet) var(--ease-sheet-in), visibility 0s linear var(--dur-sheet); }
html.is-android-app .ky-bottom-sheet.is-open { transform: translate3d(0, 0, 0); pointer-events: auto; visibility: visible; transition: transform var(--dur-sheet) var(--ease-sheet-in), visibility 0s linear 0s; }
html.is-android-app .ky-bottom-sheet[data-dragging="true"] { transition: none !important; }
html.is-android-app .sheet-drag-zone { display: flex; align-items: center; justify-content: center; height: 28px; flex-shrink: 0; touch-action: none; }
html.is-android-app .sheet-grabber { width: 36px; height: 4px; border-radius: 999px; background: rgba(255, 255, 255, 0.24); }
html.is-android-app[data-theme="light"] .sheet-grabber { background: rgba(20, 20, 19, 0.2); }
html.is-android-app .sheet-head { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 2px 14px 10px; flex-shrink: 0; }
html.is-android-app .sheet-title { margin: 0; font-family: var(--font-display); font-size: 18px; font-weight: 600; color: var(--ink-primary); text-align: center; flex: 1; }
html.is-android-app .sheet-head-spacer { width: 40px; height: 40px; flex-shrink: 0; }
html.is-android-app .sheet-body { flex: 1 1 auto; overflow-y: auto; -webkit-overflow-scrolling: touch; padding: 4px 14px 20px; }
html.is-android-app .sheet-foot { padding: 12px 14px calc(14px + var(--safe-bottom)); border-top: 1px solid var(--border-hairline); background: var(--bg-sheet); flex-shrink: 0; }
html.is-android-app .sheet-filter-row { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-top: 10px; }
html.is-android-app .sheet-filter-row .ky-dd,
html.is-android-app .sheet-filter-row .ky-dd-trigger { width: 100%; justify-content: space-between; }
/* ============================================================================
WORKSTATION TOOLBAR
============================================================================ */
html.is-android-app .ws-toolbar { display: flex; align-items: center; gap: 8px; margin: 12px 0; }
html.is-android-app .ws-search-wrap { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 8px; height: 40px; padding: 0 12px; border-radius: 999px; background: var(--bg-surface); border: 1px solid var(--border-hairline); }
html.is-android-app .ws-search-input { flex: 1 1 auto; min-width: 0; border: none; background: transparent; color: var(--ink-primary); font-family: var(--font-ui); font-size: 14px; outline: none; }
/* ============================================================================
HISTORY / LIBRARY (Disabled Clear + Long-Press Multiselect)
============================================================================ */
html.is-android-app #hClear:disabled,
html.is-android-app #hClear.is-disabled,
html.is-android-app #hClearInline:disabled,
html.is-android-app #hClearInline.is-disabled { opacity: 0.36 !important; color: var(--ink-muted) !important; background: var(--bg-surface) !important; border-color: var(--border-hairline) !important; cursor: not-allowed !important; pointer-events: none !important; }
html.is-android-app #hList .job[data-hid] { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; content-visibility: auto; contain-intrinsic-size: auto 74px; transition: transform 140ms var(--ease-out), background-color 140ms var(--ease-out); }
html.is-android-app #hList .job[data-hid].is-holding { transform: scale(0.985); background: var(--bg-hover); }
html.is-android-app #sResults .s-item { content-visibility: auto; contain-intrinsic-size: auto 74px; }
html.is-android-app .h-sel-bar { position: fixed; left: 12px; right: 12px; bottom: calc(var(--m-dock) + var(--safe-bottom) + 10px); z-index: 950; display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 10px 14px; border-radius: 20px; background: var(--bg-elevated); border: 1px solid var(--border-strong); box-shadow: 0 10px 28px rgba(0, 0, 0, 0.45); }
/* ============================================================================
SETTINGS: DOWNLOAD FOLDER, CUSTOM SOURCES, FONT PICKER, UPDATES, LEGAL
============================================================================ */
html.is-android-app body[data-page="settings"] .set-pane { background: transparent !important; border: none !important; padding: 0 !important; }
html.is-android-app body[data-page="settings"] .set-rows { background: transparent !important; border: none !important; padding: 0 !important; }
html.is-android-app .dl-folder-card { display: flex; flex-direction: column; gap: 12px; }
html.is-android-app .dl-folder-head { display: flex; align-items: flex-start; gap: 12px; }
html.is-android-app .dl-folder-ico { width: 36px; height: 36px; border-radius: 10px; background: var(--bg-elevated); display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; }
html.is-android-app .dl-folder-input { width: 100%; box-sizing: border-box; font-size: 13px; padding: 12px 14px; border-radius: 14px; background: var(--bg-sheet); border: 1px solid var(--border-hairline); overflow: hidden; text-overflow: ellipsis; }
html.is-android-app .dl-folder-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }
html.is-android-app .dl-browse-btn,
html.is-android-app .dl-reset-dir-btn { height: 44px; border-radius: 14px; width: 100%; justify-content: center; font-size: 14px; font-weight: 500; }
html.is-android-app .src-form-grid { display: flex; flex-direction: column; gap: 10px; }
html.is-android-app .src-form-grid .claude-input,
html.is-android-app .src-form-grid .src-add-btn { width: 100%; height: 48px; min-height: 48px; border-radius: 14px; box-sizing: border-box; font-size: 15px; }
html.is-android-app .font-picker-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 8px; margin-top: 10px; }
html.is-android-app .font-choice-card { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; padding: 12px 8px; border-radius: 16px; background: var(--bg-surface-2); border: 1px solid var(--border-hairline); color: var(--ink-primary); cursor: pointer; }
html.is-android-app .font-choice-card.is-active { border-color: var(--accent-toggle); color: var(--accent-toggle); }
html.is-android-app .font-choice-sample { font-size: 20px; font-weight: 500; }
html.is-android-app .font-choice-label { font-size: 12px; color: var(--ink-secondary); }
html.is-android-app .upd-banner { background: linear-gradient(135deg, rgba(217, 119, 87, 0.16), rgba(47, 124, 246, 0.10)); border: 1px solid rgba(217, 119, 87, 0.34); border-radius: 20px; padding: 18px; margin-bottom: 14px; }
html.is-android-app .upd-banner-badge { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; background: rgba(217, 119, 87, 0.22); color: var(--accent-brand); font-size: 12px; font-weight: 600; }
html.is-android-app .upd-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent-brand); margin-left: auto; }
html.is-android-app .upd-actions { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 12px; }
html.is-android-app .upd-actions .btn { height: 44px; border-radius: 14px; width: 100%; justify-content: center; }
@keyframes kyAndroidSpin { to { transform: rotate(360deg); } }
html.is-android-app .is-spinning svg { animation: kyAndroidSpin 0.8s linear infinite; }
/* ============================================================================
DOCS / LEGAL PAGES (Mobile-First Cards & FAQ Accordions)
============================================================================ */
html.is-android-app .doc-util-bar { position: sticky; top: 0; z-index: 400; height: 56px; padding: 6px 14px; display: flex; align-items: center; gap: 12px; background: var(--bg-canvas); border-bottom: none; }
html.is-android-app .doc-topbar-title { flex: 1; font-family: var(--font-display); font-size: 18px; font-weight: 600; color: var(--ink-primary); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
html.is-android-app .doc-hero-card { background: var(--bg-surface); border-radius: 22px; padding: 20px; border: 1px solid var(--border-hairline); margin-bottom: 14px; }
html.is-android-app .doc-section-card { background: var(--bg-surface); border-radius: 20px; padding: 18px 20px; border: 1px solid var(--border-hairline); margin-bottom: 12px; contain: layout style; }
html.is-android-app .doc-toc-card { background: var(--bg-surface); border-radius: 18px; border: 1px solid var(--border-hairline); margin-bottom: 14px; overflow: hidden; }
html.is-android-app .doc-toc-card summary { padding: 14px 18px; font-size: 14.5px; font-weight: 500; cursor: pointer; list-style: none; }
html.is-android-app .doc-toc-card summary::-webkit-details-marker { display: none; }
html.is-android-app .doc-faq-group { display: flex; flex-direction: column; gap: 3px; }
html.is-android-app .doc-faq-item { background: var(--bg-surface); border-radius: 6px; border: 1px solid var(--border-hairline); }
html.is-android-app .doc-faq-group > .doc-faq-item:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
html.is-android-app .doc-faq-group > .doc-faq-item:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
html.is-android-app .doc-faq-item summary { padding: 16px 18px; font-size: 15.5px; font-weight: 500; cursor: pointer; list-style: none; }
html.is-android-app .doc-faq-body { padding: 0 18px 16px; font-size: 14.5px; line-height: 1.6; color: var(--ink-secondary); }
/* ============================================================================
LOW-END DEVICE LIGHTWEIGHT TIER (html.is-low-end)
============================================================================ */
html.is-android-app.is-low-end { --dur-fast: 110ms; --dur-med: 180ms; --dur-sheet: 220ms; }
html.is-android-app.is-low-end .ky-dd-menu,
html.is-android-app.is-low-end .ky-kebab-menu,
html.is-android-app.is-low-end .ky-bottom-sheet { box-shadow: 0 4px 12px rgba(0, 0, 0, 0.38); }
html.is-android-app.is-low-end * { text-rendering: optimizeSpeed; }
@media (prefers-reduced-motion: reduce) { html.is-android-app .ky-bottom-sheet,
html.is-android-app .ky-dd-menu,
html.is-android-app .ky-kebab-menu,
html.is-android-app .mdock-ico,
html.is-android-app .sw-track,
html.is-android-app .sw-thumb { animation: none !important; transition: none !important; } }
"""
