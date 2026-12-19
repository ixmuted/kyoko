# kyoko/ui_css_android.py — Android-only shell, tokens, dock, cards, toggles & menus CSS.
# Scoped strictly under html.is-android-app so the web app is untouched.

from kyoko.ui_css_android_pages import UI_CSS_ANDROID_PAGES

_UI_CSS_ANDROID_CORE = r"""
/* ============================================================================
ANDROID APP LAYER (html.is-android-app ONLY — zero effect on web app)
============================================================================ */
html.is-android-app { --bg-canvas: #0B0B0B; --bg-sheet: #161616; --bg-surface: #1F1F1F; --bg-surface-1: #161616; --bg-surface-2: #242424; --bg-surface-3: #2E2E2E; --bg-elevated: #2A2A2A; --bg-hover: #333333; --border-hairline: rgba(255, 255, 255, 0.07); --border-subtle: rgba(255, 255, 255, 0.10); --border-strong: rgba(255, 255, 255, 0.14); --ink-primary: #F4F4F2; --ink-secondary: #A1A19E; --ink-muted: #6E6E6B; --accent-toggle: #2F7CF6; --accent-toggle-off: #3F3F42; --accent-brand: #D97757; --danger: #F0645A; --success: #34C759; --font-serif: "Newsreader", "Source Serif 4", Georgia, "Times New Roman", serif; --font-sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; --font-system: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif; --font-mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace; --font-ui: var(--font-serif); --font-display: var(--font-serif); --ease-sheet-in: cubic-bezier(0.22, 1, 0.36, 1); --ease-sheet-out: cubic-bezier(0.4, 0, 1, 1); --ease-spring: cubic-bezier(0.34, 1.32, 0.64, 1); --ease-out: cubic-bezier(0.2, 0, 0, 1); --dur-fast: 150ms; --dur-med: 260ms; --dur-sheet: 320ms; --m-bar: 54px; --m-dock: 58px; --safe-bottom: 0px; }
html.is-android-app[data-theme="light"] { --bg-canvas: #F5F4F0; --bg-sheet: #FFFFFF; --bg-surface: #FFFFFF; --bg-surface-1: #FFFFFF; --bg-surface-2: #F0EDE7; --bg-surface-3: #E6E2DA; --bg-elevated: #EFECE6; --bg-hover: #E6E2DA; --border-hairline: rgba(20, 20, 19, 0.08); --border-subtle: rgba(20, 20, 19, 0.11); --border-strong: rgba(20, 20, 19, 0.16); --ink-primary: #141413; --ink-secondary: #5C5B57; --ink-muted: #8A8882; --accent-toggle: #2563EB; --accent-toggle-off: #D1D1D6; --accent-brand: #C96442; --danger: #DC2626; --success: #16A34A; }
html.is-android-app[data-font="serif"] { --font-ui: var(--font-serif); --font-display: var(--font-serif); }
html.is-android-app[data-font="sans"] { --font-ui: var(--font-sans); --font-display: var(--font-sans); }
html.is-android-app[data-font="system"] { --font-ui: var(--font-system); --font-display: var(--font-system); }
/* Hide scrollbars cleanly on Android WebView */
html.is-android-app,
html.is-android-app body,
html.is-android-app * { scrollbar-width: none !important; -ms-overflow-style: none !important; }
html.is-android-app::-webkit-scrollbar,
html.is-android-app body::-webkit-scrollbar,
html.is-android-app *::-webkit-scrollbar { display: none !important; width: 0 !important; height: 0 !important; }
html.is-android-app body { background: var(--bg-canvas); color: var(--ink-primary); font-family: var(--font-ui); font-optical-sizing: auto; -webkit-font-smoothing: antialiased; text-rendering: optimizeLegibility; overscroll-behavior-y: contain; }
/* Keep mobile page wrappers transform-free so fixed sheets & dock anchor properly */
html.is-android-app .app-main,
html.is-android-app .page-body,
html.is-android-app .page { animation: none !important; transform: none !important; }
/* Single-column shell with no sidebar */
html.is-android-app .app-shell { display: flex !important; flex-direction: column !important; grid-template-columns: none !important; min-height: 100dvh !important; background: var(--bg-canvas); }
html.is-android-app .app-main { flex: 1 1 auto; margin-left: 0 !important; padding-bottom: calc(var(--m-dock) + var(--safe-bottom) + 12px) !important; min-height: 100dvh !important; }
/* Completely remove Colab/Drive UI on Android */
html.is-android-app #colabBar,
html.is-android-app .colab-only,
html.is-android-app .drive-only,
html.is-android-app [data-setting-key="auto_drive"],
html.is-android-app [data-setting-kind="drive_status"] { display: none !important; }
/* Numeric telemetry stays crisp and aligned */
html.is-android-app .stat-val,
html.is-android-app .job-speed,
html.is-android-app .job-pct,
html.is-android-app .mono,
html.is-android-app code,
html.is-android-app pre { font-variant-numeric: tabular-nums; }
/* ============================================================================
TOP BAR (54px solid canvas, zero blur)
============================================================================ */
html.is-android-app .mobile-bar { position: sticky; top: 0; z-index: 400; display: flex !important; align-items: center; justify-content: space-between; gap: 10px; height: var(--m-bar) !important; padding: 6px 14px !important; background: var(--bg-canvas) !important; border-bottom: none !important; }
html.is-android-app .mb-circle-btn { width: 40px !important; height: 40px !important; min-width: 40px !important; min-height: 40px !important; border-radius: 999px !important; background: var(--bg-elevated) !important; border: 1px solid var(--border-hairline) !important; color: var(--ink-primary) !important; display: inline-flex !important; align-items: center; justify-content: center; padding: 0 !important; }
html.is-android-app .mb-left-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; color: var(--ink-primary); }
html.is-android-app .mb-left-brand .brand-avatar { width: 32px; height: 32px; border-radius: 50%; object-fit: cover; }
html.is-android-app .mb-left-brand .sb-wordmark { font-family: var(--font-display); font-size: 20px; font-weight: 600; letter-spacing: -0.02em; }
html.is-android-app .mb-right-group { display: inline-flex; align-items: center; gap: 8px; }
html.is-android-app .mb-joined-pill { display: inline-flex; align-items: center; height: 40px; border-radius: 999px; background: var(--bg-elevated); border: 1px solid var(--border-hairline); padding: 0 2px; }
html.is-android-app .mb-joined-pill .mb-pill-btn { width: 38px; height: 36px; border-radius: 999px; border: none; background: transparent; color: var(--ink-primary); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; }
html.is-android-app .mb-joined-pill .mb-pill-btn:active { background: var(--bg-hover); }
html.is-android-app .mb-joined-sep { width: 1px; height: 18px; background: var(--border-strong); }
html.is-android-app .mb-search-pill { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 8px; height: 42px; padding: 0 14px; border-radius: 999px; background: var(--bg-elevated); border: 1px solid var(--border-hairline); color: var(--ink-secondary); }
html.is-android-app .mb-search-pill input { flex: 1 1 auto; min-width: 0; border: none; background: transparent; color: var(--ink-primary); font-family: var(--font-ui); font-size: 15px; outline: none; }
html.is-android-app .mb-page-title { font-family: var(--font-display); font-size: 22px; font-weight: 600; letter-spacing: -0.02em; color: var(--ink-primary); }
/* ============================================================================
FLUSH 4-TAB BOTTOM DOCK (ZERO FLOATING GAP)
============================================================================ */
html.is-android-app .mobile-dock { position: fixed !important; left: 0 !important; right: 0 !important; bottom: 0 !important; z-index: 900 !important; display: grid !important; grid-template-columns: repeat(4, 1fr) !important; align-items: center !important; height: calc(var(--m-dock) + var(--safe-bottom)) !important; padding: 6px 14px calc(6px + var(--safe-bottom)) !important; background: var(--bg-canvas) !important; border-top: none !important; }
html.is-android-app .mdock-item { display: flex !important; align-items: center !important; justify-content: center !important; height: 46px !important; border-radius: 999px !important; background: transparent !important; color: var(--ink-secondary) !important; text-decoration: none !important; transition: color var(--dur-fast) var(--ease-out); }
html.is-android-app .mdock-ico { display: inline-flex; align-items: center; justify-content: center; width: 62px; height: 38px; border-radius: 999px; background: transparent; transition: background-color 200ms var(--ease-sheet-in), transform 140ms var(--ease-out); }
html.is-android-app .mdock-ico svg { width: 22px; height: 22px; }
html.is-android-app .mdock-item:active .mdock-ico { transform: scale(0.92); }
html.is-android-app .mdock-item.active { color: var(--ink-primary) !important; }
html.is-android-app .mdock-item.active .mdock-ico { background: var(--bg-elevated); color: #FFFFFF; }
html.is-android-app[data-theme="light"] .mdock-item.active .mdock-ico { background: #E8E5DF; color: #141413; }
html.is-android-app .mdock-item .ico-fill { display: none; }
html.is-android-app .mdock-item .ico-line { display: inline-flex; }
html.is-android-app .mdock-item.active .ico-fill { display: inline-flex; }
html.is-android-app .mdock-item.active .ico-line { display: none; }
/* ============================================================================
CLAUDE STACKED CARDS, CURVED SHEET & INPUTS
============================================================================ */
html.is-android-app .android-sheet { position: relative; background: var(--bg-sheet); border-radius: 26px 26px 0 0; min-height: calc(100dvh - var(--m-bar) - var(--m-dock)); padding: 16px 14px calc(24px + var(--safe-bottom)); overflow-x: hidden; }
html.is-android-app .claude-group { display: flex; flex-direction: column; gap: 3px; margin-bottom: 18px; }
html.is-android-app .claude-group-label { font-size: 13px; font-weight: 500; color: var(--ink-secondary); padding: 0 6px 8px; letter-spacing: 0.01em; }
html.is-android-app .claude-card { background: var(--bg-surface); border-radius: 6px; padding: 16px 18px; color: var(--ink-primary); text-decoration: none; contain: layout style; transition: background-color 140ms var(--ease-out); }
html.is-android-app .claude-group > .claude-card:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
html.is-android-app .claude-group > .claude-card:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
html.is-android-app .claude-group > .claude-card:only-child { border-radius: 20px; }
html.is-android-app .claude-card:active { background: var(--bg-hover); }
html.is-android-app .claude-input,
html.is-android-app .claude-textarea { width: 100%; box-sizing: border-box; min-height: 48px; padding: 12px 15px; border-radius: 16px; background: var(--bg-surface); border: 1px solid var(--border-hairline); color: var(--ink-primary); font-family: var(--font-ui); font-size: 15px; outline: none; transition: border-color 140ms var(--ease-out), background-color 140ms var(--ease-out); }
html.is-android-app .claude-input:focus,
html.is-android-app .claude-textarea:focus { border-color: var(--accent-toggle); background: var(--bg-surface-2); }
html.is-android-app .claude-inline-add { display: flex; align-items: center; gap: 8px; width: 100%; margin-top: 10px; }
html.is-android-app .claude-inline-add .claude-input { flex: 1 1 auto; min-width: 0; height: 46px; min-height: 46px; border-radius: 14px; }
html.is-android-app .claude-inline-add .claude-inline-btn { height: 46px; padding: 0 18px; border-radius: 14px; flex-shrink: 0; white-space: nowrap; }
/* ============================================================================
CLAUDE BLUE TOGGLE SWITCH (50x30px, #2F7CF6)
============================================================================ */
html.is-android-app .sw { position: relative; display: inline-flex; align-items: center; width: 50px; height: 30px; flex-shrink: 0; cursor: pointer; }
html.is-android-app .sw input { position: absolute; opacity: 0; width: 100%; height: 100%; margin: 0; z-index: 2; cursor: pointer; }
html.is-android-app .sw-track { position: relative; display: block; width: 50px; height: 30px; border-radius: 999px; background: var(--accent-toggle-off); transition: background-color 200ms var(--ease-out); }
html.is-android-app .sw-thumb { position: absolute; top: 3px; left: 3px; width: 24px; height: 24px; border-radius: 50%; background: #FFFFFF; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.32); transform: translate3d(0, 0, 0); transition: transform 240ms var(--ease-spring) !important; }
html.is-android-app .sw input:checked + .sw-track { background: var(--accent-toggle); }
html.is-android-app .sw input:checked ~ .sw-thumb { transform: translate3d(20px, 0, 0); }
html.is-android-app .sw input:checked + .sw-track .sw-thumb { transform: translate3d(20px, 0, 0); }
html.is-android-app .sw input:disabled + .sw-track { opacity: 0.42; }
/* ============================================================================
CUSTOM DROPDOWNS & CLAUDE KEBAB POPOVERS (1000351733.png)
============================================================================ */
html.is-android-app .ky-dd,
html.is-android-app .ky-kebab { position: relative; display: inline-flex; }
html.is-android-app .ky-dd-trigger { display: inline-flex; align-items: center; gap: 8px; height: 40px; padding: 0 14px; border-radius: 999px; background: var(--bg-surface); border: 1px solid var(--border-hairline); color: var(--ink-primary); font-family: var(--font-ui); font-size: 14px; font-weight: 500; cursor: pointer; }
html.is-android-app .ky-dd-trigger:active { background: var(--bg-elevated); }
html.is-android-app .ky-dd-chev svg { transition: transform 200ms var(--ease-sheet-in); }
html.is-android-app .ky-dd.is-open .ky-dd-chev svg { transform: rotate(180deg); }
html.is-android-app .ky-dd-badge { display: inline-flex; align-items: center; justify-content: center; min-width: 20px; height: 20px; padding: 0 6px; border-radius: 999px; background: var(--bg-elevated); color: var(--ink-secondary); font-size: 12px; }
html.is-android-app .ky-dd-menu,
html.is-android-app .ky-kebab-menu { position: absolute; top: calc(100% + 8px); right: 0; min-width: 224px; max-width: min(290px, calc(100vw - 24px)); padding: 8px; border-radius: 22px; background: #2B2B2B; border: 1px solid rgba(255, 255, 255, 0.08); box-shadow: 0 14px 36px rgba(0, 0, 0, 0.52); z-index: 1200; transform-origin: top right; opacity: 0; transform: scale(0.92) translate3d(0, -6px, 0); pointer-events: none; visibility: hidden; contain: layout style paint; backface-visibility: hidden; transition: transform 200ms var(--ease-sheet-in), opacity 160ms var(--ease-out), visibility 0s linear 200ms; }
html.is-android-app[data-theme="light"] .ky-dd-menu,
html.is-android-app[data-theme="light"] .ky-kebab-menu { background: #FFFFFF; border-color: rgba(20, 20, 19, 0.1); box-shadow: 0 14px 32px rgba(0, 0, 0, 0.14); }
html.is-android-app .ky-dd.is-left .ky-dd-menu { right: auto; left: 0; transform-origin: top left; }
html.is-android-app .ky-dd.is-open .ky-dd-menu,
html.is-android-app .ky-kebab.is-open .ky-kebab-menu { opacity: 1; transform: scale(1) translate3d(0, 0, 0); pointer-events: auto; visibility: visible; transition: transform 200ms var(--ease-sheet-in), opacity 160ms var(--ease-out), visibility 0s linear 0s; }
html.is-android-app .ky-menu-header { padding: 9px 14px 6px; font-size: 12.5px; color: var(--ink-secondary); }
html.is-android-app .ky-menu-sep { height: 1px; background: rgba(255, 255, 255, 0.09); margin: 6px 8px; }
html.is-android-app .ky-dd-opt,
html.is-android-app .ky-kebab-item { width: 100%; display: flex; align-items: center; gap: 10px; padding: 11px 14px; border: none; border-radius: 14px; background: transparent; color: var(--ink-primary); font-family: var(--font-ui); font-size: 14.5px; text-align: left; cursor: pointer; }
html.is-android-app .ky-dd-opt:active,
html.is-android-app .ky-kebab-item:active { background: rgba(255, 255, 255, 0.09); }
html.is-android-app .ky-dd-opt.is-active { background: rgba(255, 255, 255, 0.08); font-weight: 600; }
html.is-android-app .ky-dd-opt-count { margin-left: auto; font-size: 12.5px; color: var(--ink-secondary); }
html.is-android-app .ky-dd-check { margin-left: auto; opacity: 0; color: var(--accent-toggle); }
html.is-android-app .ky-dd-opt.is-active .ky-dd-check { opacity: 1; }
html.is-android-app .ky-kebab-item.is-danger { color: var(--danger); }
"""

UI_CSS_ANDROID = _UI_CSS_ANDROID_CORE + "\n" + UI_CSS_ANDROID_PAGES
