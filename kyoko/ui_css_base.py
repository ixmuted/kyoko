# kyoko/ui_css_base.py — Warm Carbon Dark & Anthropic Parchment Light design tokens,
# Anthropic Sans/Serif/Mono typography, motion choreography, canonical controls, and app shell chrome.

CSS_BASE = r"""
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
[hidden] { display: none !important; }

/* ---------- Anthropic Parchment Light (:root & [data-theme="light"]) ---------- */
:root,
:root:not(.dark),
html[data-theme="light"]:not(.dark) {
  color-scheme: light;
  --font-sans: "Anthropic Sans", ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-serif: "Anthropic Serif", ui-serif, Georgia, "Times New Roman", serif;
  --font-mono: "Anthropic Mono", ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;

  --bg-canvas: #faf9f5;
  --bg-sidebar: #f5f4ed;
  --bg-surface: #ffffff;
  --bg-surface-2: #efece3;
  --bg-surface-3: #e6e2d6;
  --bg-scrim: rgba(20, 20, 19, 0.42);

  --border-hairline: rgba(20, 20, 19, 0.08);
  --border-subtle: rgba(20, 20, 19, 0.14);
  --border-strong: rgba(20, 20, 19, 0.28);

  --ink-primary: #141413;
  --ink-secondary: #5e5d57;
  --ink-muted: #7a7870;
  --ink-subtle: #a3a198;

  --btn-primary-bg: #141413;
  --btn-primary-ink: #faf9f5;
  --btn-primary-fg: #faf9f5;
  --btn-primary-hover: #2a2a27;

  --accent-brand: #c6613f;
  --accent-brand-soft: rgba(198, 97, 63, 0.10);
  --accent-focus: #2563eb;
  --accent-focus-ring: rgba(37, 99, 235, 0.28);

  --status-ok: #1f7a4d;
  --status-ok-soft: rgba(31, 122, 77, 0.10);
  --status-warn: #9a6314;
  --status-warn-soft: rgba(154, 99, 20, 0.10);
  --status-danger: #c53b34;
  --status-danger-soft: rgba(197, 59, 52, 0.10);

  /* Legacy compatibility aliases */
  --bg: var(--bg-canvas);
  --bg-side: var(--bg-sidebar);
  --bg-surface-0: var(--bg-surface);
  --bg-surface-1: #f7f6f0;
  --fg: var(--ink-primary);
  --fg-2: var(--ink-secondary);
  --fg-3: var(--ink-muted);
  --hover: rgba(20, 20, 19, 0.05);
  --active: rgba(20, 20, 19, 0.085);
  --border-medium: var(--border-subtle);
  --scrim: var(--bg-scrim);
  --accent: var(--accent-brand);
  --accent-hover: #b4553a;
  --accent-fg: #ffffff;
  --accent-soft: var(--accent-brand-soft);
  --ok: var(--status-ok);
  --ok-soft: var(--status-ok-soft);
  --warn: var(--status-warn);
  --warn-soft: var(--status-warn-soft);
  --bad: var(--status-danger);
  --bad-soft: var(--status-danger-soft);
  --info: var(--accent-focus);
  --info-soft: rgba(37, 99, 235, 0.11);

  /* Radii & Elevation */
  --rad-xs: 4px; --rad-sm: 6px; --rad-md: 8px; --rad-lg: 12px; --rad-xl: 16px; --rad-pill: 9999px;
  --radius-sm: 6px; --radius-md: 8px; --radius-lg: 12px; --radius-xl: 16px; --radius-full: 9999px;

  --shadow-sm: 0 1px 2px rgba(20, 20, 19, 0.05);
  --shadow-md: 0 4px 20px rgba(20, 20, 19, 0.07), 0 0 0 1px var(--border-hairline);
  --shadow-popover: 0 8px 24px rgba(20, 20, 19, 0.10), 0 0 0 1px var(--border-subtle);
  --shadow-modal: 0 24px 64px rgba(20, 20, 19, 0.16), 0 0 0 1px var(--border-subtle);
  --shadow-toast: 0 10px 30px rgba(20, 20, 19, 0.12), 0 0 0 1px var(--border-subtle);
  --shadow-pop: var(--shadow-popover);
  --shadow-lg: var(--shadow-modal);

  /* Motion Choreography */
  --ease-out: cubic-bezier(0.16, 1, 0.3, 1);
  --ease-in-out: cubic-bezier(0.4, 0, 0.2, 1);
  --ease-exit: cubic-bezier(0.4, 0, 1, 1);
  --ease: var(--ease-out);
  --dur-instant: 90ms;
  --dur-fast: 150ms;
  --dur-med: 220ms;
  --dur-slow: 300ms;

  /* Layout & Z-Index */
  --topbar-h: 60px;
  --z-sticky: 20;
  --z-sidebar: 40;
  --z-popover: 100;
  --z-drawer: 200;
  --z-modal: 300;
  --z-pop: 350;
  --z-toast: 400;
}

/* ---------- Warm Carbon Dark (html.dark & [data-theme="dark"]) ---------- */
html.dark,
html[data-theme="dark"]:not([data-theme="light"]) {
  color-scheme: dark;
  --bg-canvas: #141413;
  --bg-sidebar: #191918;
  --bg-surface: #1f1f1d;
  --bg-surface-2: #262624;
  --bg-surface-3: #2f2f2c;
  --bg-scrim: rgba(10, 10, 9, 0.72);

  --border-hairline: rgba(255, 255, 255, 0.075);
  --border-subtle: rgba(255, 255, 255, 0.12);
  --border-strong: rgba(255, 255, 255, 0.22);

  --ink-primary: #ecebe6;
  --ink-secondary: #a3a198;
  --ink-muted: #74726a;
  --ink-subtle: #55534d;

  --btn-primary-bg: #faf9f5;
  --btn-primary-ink: #141413;
  --btn-primary-fg: #141413;
  --btn-primary-hover: #e6e4dc;

  --accent-brand: #d97757;
  --accent-brand-soft: rgba(217, 119, 87, 0.12);
  --accent-focus: #5b9cf6;
  --accent-focus-ring: rgba(91, 156, 246, 0.35);

  --status-ok: #5cb88a;
  --status-ok-soft: rgba(92, 184, 138, 0.14);
  --status-warn: #e0a653;
  --status-warn-soft: rgba(224, 166, 83, 0.14);
  --status-danger: #e06c65;
  --status-danger-soft: rgba(224, 108, 101, 0.12);

  --bg-surface-1: #1b1b19;
  --hover: rgba(255, 255, 255, 0.05);
  --active: rgba(255, 255, 255, 0.09);
  --accent-hover: #e58a6b;
  --accent-fg: #141413;
  --info-soft: rgba(91, 156, 246, 0.16);

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.32);
  --shadow-md: 0 4px 20px rgba(0, 0, 0, 0.30), 0 0 0 1px var(--border-hairline);
  --shadow-popover: 0 8px 24px rgba(0, 0, 0, 0.38), 0 0 0 1px var(--border-subtle);
  --shadow-modal: 0 24px 64px rgba(0, 0, 0, 0.58), 0 0 0 1px var(--border-subtle);
  --shadow-toast: 0 10px 30px rgba(0, 0, 0, 0.44), 0 0 0 1px var(--border-subtle);
}

/* ---------- Base Typography & Accessibility ---------- */
html {
  font-family: var(--font-sans); font-size: 14px; line-height: 1.5;
  background: var(--bg-canvas); color: var(--ink-primary);
  -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility; overflow-x: clip;
}
body { min-height: 100vh; min-height: 100dvh; background: var(--bg-canvas); color: var(--ink-primary); overflow-x: clip; width: 100%; }
a { color: inherit; text-decoration: none; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
button:disabled { cursor: not-allowed; opacity: 0.42; }
h1, h2, h3 { font-weight: 500; line-height: 1.25; }
code, kbd, pre, samp { font-family: var(--font-mono); }
.mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
.hidden { display: none !important; }
.grow { flex: 1; min-width: 0; }
.text-muted { color: var(--ink-muted); }
.hide-sm { display: inline-flex; }
@media (max-width: 640px) { .hide-sm { display: none !important; } }

::selection { background: var(--accent-brand-soft); }
:focus:not(:focus-visible) { outline: none; }
:focus-visible { outline: 2px solid var(--accent-focus); outline-offset: 2px; }
input:focus-visible, textarea:focus-visible, select:focus-visible { outline: none; }

.skip-link {
  position: absolute; left: -9999px; top: 8px; z-index: 2000;
  padding: 8px 14px; border-radius: var(--rad-md);
  background: var(--btn-primary-bg); color: var(--btn-primary-ink); font-size: 13.5px; font-weight: 500;
}
.skip-link:focus { left: 12px; }

* { scrollbar-width: thin; scrollbar-color: var(--border-subtle) transparent; }
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-subtle); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--border-strong); }

/* ---------- Claude Persistent Collapsible Left Sidebar (.app-shell) ---------- */
.app { min-height: 100vh; min-height: 100dvh; display: flex; flex-direction: column; }
.main { flex: 1; display: flex; flex-direction: column; min-width: 0; }
.app-shell { display: flex; min-height: 100vh; min-height: 100dvh; background: var(--bg-canvas); }
.app-main { flex: 1 1 auto; min-width: 0; display: flex; flex-direction: column; background: var(--bg-canvas); }

.sidebar {
  position: sticky; top: 0; height: 100vh; height: 100dvh; width: 248px; flex: 0 0 auto;
  display: flex; flex-direction: column; gap: 6px; padding: 12px 10px;
  background: var(--bg-sidebar); border-right: 1px solid var(--border-hairline);
  z-index: var(--z-sidebar); overflow: hidden;
  transition: width var(--dur-med) var(--ease-out), transform var(--dur-med) var(--ease-out);
}
.sb-head { display: flex; align-items: center; gap: 6px; height: 36px; margin-bottom: 4px; }
.sb-toggle { flex: 0 0 auto; }
.sb-brand {
  display: inline-flex; align-items: center; gap: 8px; min-width: 0; overflow: hidden;
  font-family: var(--font-serif); font-size: 18px; font-weight: 500; letter-spacing: -0.015em;
  color: var(--ink-primary); transition: opacity var(--dur-fast) var(--ease-in-out);
}
.sb-brand:hover { opacity: 0.82; }
.brand-avatar { width: 24px; height: 24px; border-radius: 6px; object-fit: cover; border: 1px solid var(--border-hairline); flex-shrink: 0; display: block; }
.sb-wordmark { white-space: nowrap; transition: opacity var(--dur-fast) var(--ease-in-out); }

.sb-nav { display: flex; flex-direction: column; gap: 2px; }
.sb-item {
  display: flex; align-items: center; gap: 10px; height: 34px; padding: 0 10px; width: 100%;
  border-radius: var(--rad-md); font-size: 13.5px; font-weight: 450; color: var(--ink-secondary);
  white-space: nowrap; text-align: left;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.sb-item svg { width: 16px; height: 16px; flex-shrink: 0; opacity: 0.72; transition: opacity var(--dur-fast) var(--ease-in-out); }
.sb-item:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.sb-item:hover svg, .sb-item.active svg { opacity: 1; }
.sb-item.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.sb-item-primary { color: var(--ink-primary); font-weight: 500; margin-bottom: 2px; }
.sb-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; transition: opacity var(--dur-fast) var(--ease-in-out); }
.sb-kbd { margin-left: auto; font-size: 10.5px; }
.sb-count {
  margin-left: auto; padding: 1px 6px; border-radius: var(--rad-pill);
  background: var(--bg-surface-3); color: var(--ink-secondary);
  font-family: var(--font-mono); font-size: 11px; font-variant-numeric: tabular-nums;
}

.sb-section { flex: 1 1 0; min-height: 0; display: flex; flex-direction: column; margin-top: 10px; padding-top: 10px; border-top: 1px solid var(--border-hairline); overflow: hidden; }
.sb-section-head { padding: 0 10px 6px; font-size: 11px; font-weight: 500; letter-spacing: 0.03em; color: var(--ink-muted); }
.sb-recents { list-style: none; flex: 1 1 0; min-height: 0; overflow-y: auto; display: flex; flex-direction: column; gap: 1px; }
.sb-recent-row {
  display: flex; align-items: center; gap: 8px; height: 30px; padding: 0 10px; border-radius: var(--rad-md);
  font-size: 12.5px; color: var(--ink-secondary); cursor: pointer; width: 100%; text-align: left;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.sb-recent-row:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.sb-recent-name { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.sb-recent-empty { padding: 6px 10px; font-size: 12px; color: var(--ink-muted); }

.sb-foot {
  margin-top: auto; padding-top: 10px; border-top: 1px solid var(--border-hairline);
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
}
.sb-status-pill {
  display: flex; align-items: center; gap: 8px; min-width: 0; flex: 1; height: 32px; padding: 0 8px;
  border-radius: var(--rad-md); font-size: 12.5px; color: var(--ink-secondary);
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.sb-status-pill:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.status-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; background: var(--status-ok); }
.status-dot[data-state="warn"], .status-dot.warn { background: var(--status-warn); }
.status-dot[data-state="err"], .status-dot.err, .status-dot.off { background: var(--status-danger); }
.status-dot[data-state="brand"], .status-dot.brand { background: var(--accent-brand); }
.sb-foot-actions { display: flex; align-items: center; gap: 2px; flex-shrink: 0; }

.app-shell[data-sidebar="collapsed"] .sidebar { width: 52px; padding: 12px 6px; }
.app-shell[data-sidebar="collapsed"] .sb-brand,
.app-shell[data-sidebar="collapsed"] .sb-label,
.app-shell[data-sidebar="collapsed"] .sb-wordmark,
.app-shell[data-sidebar="collapsed"] .sb-kbd,
.app-shell[data-sidebar="collapsed"] .sb-count,
.app-shell[data-sidebar="collapsed"] .sb-section,
.app-shell[data-sidebar="collapsed"] .sb-foot-actions { opacity: 0; width: 0; overflow: hidden; pointer-events: none; padding: 0; margin: 0; }
.app-shell[data-sidebar="collapsed"] .sb-item,
.app-shell[data-sidebar="collapsed"] .sb-status-pill { justify-content: center; padding: 0; gap: 0; }

.sb-mobile-btn { display: none; position: fixed; top: 12px; left: 12px; z-index: calc(var(--z-sidebar) - 2); width: 40px; height: 40px; background: var(--bg-surface); border: 1px solid var(--border-subtle); }
.scrim {
  position: fixed; inset: 0; z-index: calc(var(--z-sidebar) - 1);
  background: var(--bg-scrim); backdrop-filter: blur(4px);
  opacity: 0; visibility: hidden; pointer-events: none;
  transition: opacity var(--dur-med) var(--ease-out), visibility var(--dur-med);
}
@media (max-width: 900px) {
  .sb-mobile-btn { display: inline-flex; }
  .sidebar { position: fixed; top: 0; left: 0; bottom: 0; width: 260px; transform: translateX(-100%); box-shadow: var(--shadow-modal); }
  .app-shell[data-sidebar="collapsed"] .sidebar { width: 260px; padding: 12px 10px; }
  .app-shell[data-sidebar="collapsed"] .sb-brand,
  .app-shell[data-sidebar="collapsed"] .sb-label,
  .app-shell[data-sidebar="collapsed"] .sb-wordmark,
  .app-shell[data-sidebar="collapsed"] .sb-section,
  .app-shell[data-sidebar="collapsed"] .sb-foot-actions { opacity: 1; width: auto; overflow: visible; pointer-events: auto; }
  .app-shell[data-mobile-open="true"] .sidebar { transform: translateX(0); }
  .app-shell[data-mobile-open="true"] .scrim { opacity: 1; visibility: visible; pointer-events: auto; }
  .app-main { padding-top: 44px; }
}

/* ---------- Page Containers ---------- */
.page { width: 100%; max-width: 900px; margin: 0 auto; padding: 36px 32px 64px; flex: 1; }
.page.wide { max-width: 1080px; }
.page.narrow { max-width: 720px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 20px; }
.page-title { font-family: var(--font-serif); font-size: 26px; font-weight: 500; letter-spacing: -0.015em; color: var(--ink-primary); }
.page-sub { margin-top: 4px; color: var(--ink-secondary); font-size: 13.5px; max-width: 60ch; }
.stack { display: flex; flex-direction: column; gap: 16px; }
.cluster { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

/* ---------- Canonical Buttons (Monochrome Primary) ---------- */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  height: 36px; padding: 0 14px; border-radius: var(--rad-md);
  font-size: 13.5px; font-weight: 500; white-space: nowrap;
  background: transparent; color: var(--ink-primary); border: 1px solid var(--border-subtle);
  transition: background-color var(--dur-fast) var(--ease-in-out), border-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out), opacity var(--dur-fast) var(--ease-in-out);
}
.btn:hover:not(:disabled) { background: var(--bg-surface-2); border-color: var(--border-strong); }
.btn.primary, .btn-primary { background: var(--btn-primary-bg); color: var(--btn-primary-ink); border-color: transparent; }
.btn.primary:hover:not(:disabled), .btn-primary:hover:not(:disabled) { background: var(--btn-primary-hover); border-color: transparent; }
.btn.accent { background: var(--btn-primary-bg); color: var(--btn-primary-ink); border-color: transparent; }
.btn.accent:hover:not(:disabled) { background: var(--btn-primary-hover); }
.btn.ghost, .btn-ghost { background: transparent; border-color: transparent; color: var(--ink-secondary); }
.btn.ghost:hover:not(:disabled), .btn-ghost:hover:not(:disabled) { background: var(--bg-surface-2); border-color: transparent; color: var(--ink-primary); }
.btn.danger, .btn-danger-ghost { color: var(--status-danger); border-color: transparent; }
.btn.danger:hover:not(:disabled), .btn-danger-ghost:hover:not(:disabled) { background: var(--status-danger-soft); border-color: transparent; }
.btn.danger.solid { background: var(--status-danger); color: #ffffff; border-color: transparent; }
.btn.sm { height: 32px; padding: 0 11px; font-size: 12.5px; border-radius: var(--rad-sm); }
.btn.block { width: 100%; }
.btn.eq { min-width: 140px; }
.btn.active { background: var(--bg-surface-3); color: var(--ink-primary); border-color: var(--border-strong); }

.icon-btn {
  width: 32px; height: 32px; border-radius: var(--rad-md);
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--ink-secondary); flex-shrink: 0;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out), opacity var(--dur-fast) var(--ease-in-out);
}
.icon-btn svg { width: 16px; height: 16px; opacity: 0.78; transition: opacity var(--dur-fast) var(--ease-in-out); }
.icon-btn:hover:not(:disabled) { background: var(--bg-surface-2); color: var(--ink-primary); }
.icon-btn:hover svg { opacity: 1; }
.icon-btn.active { background: var(--bg-surface-3); color: var(--ink-primary); }
.icon-btn.sm { width: 28px; height: 28px; }

/* ---------- Canonical Inputs, Search, Switches, Inline Code, Kbd ---------- */
.field { display: flex; flex-direction: column; gap: 6px; }
.field > label { font-size: 13px; font-weight: 500; color: var(--ink-secondary); }
.input, textarea.input {
  width: 100%; min-height: 36px; padding: 7px 11px; border-radius: var(--rad-md);
  border: 1px solid var(--border-subtle); background: var(--bg-surface); color: var(--ink-primary); font-size: 13.5px;
  transition: border-color var(--dur-fast) var(--ease-in-out), box-shadow var(--dur-fast) var(--ease-in-out);
}
textarea.input { resize: vertical; line-height: 1.5; }
.input:focus, textarea.input:focus { border-color: var(--border-strong); box-shadow: 0 0 0 3px var(--accent-focus-ring); }
.input::placeholder, textarea.input::placeholder { color: var(--ink-muted); }

select {
  height: 36px; padding: 0 28px 0 11px; border-radius: var(--rad-md);
  border: 1px solid var(--border-subtle); background-color: var(--bg-surface); color: var(--ink-primary);
  font-size: 13.5px; cursor: pointer;
}
select.sm { height: 32px; font-size: 12.5px; }
select.block { width: 100%; }

.search, .search-field {
  position: relative; display: flex; align-items: center; gap: 8px;
  height: 36px; padding: 0 10px; border-radius: var(--rad-md);
  border: 1px solid var(--border-hairline); background: var(--bg-surface); color: var(--ink-muted);
  transition: border-color var(--dur-fast) var(--ease-in-out), box-shadow var(--dur-fast) var(--ease-in-out);
}
.search.block, .search-field.block { width: 100%; }
.search:focus-within, .search-field:focus-within { border-color: var(--border-strong); color: var(--ink-secondary); box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.03); }
.search > span, .search-field .search-ico { display: inline-flex; color: var(--ink-muted); flex-shrink: 0; }
.search input, .search-field input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; font-size: 13.5px; color: var(--ink-primary); }
.search input::placeholder, .search-field input::placeholder { color: var(--ink-muted); }
.search .clear {
  width: 22px; height: 22px; border-radius: var(--rad-pill);
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--ink-muted); opacity: 0; pointer-events: none;
  transition: opacity var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out);
}
.search.has-value .clear { opacity: 1; pointer-events: auto; }
.search .clear:hover { background: var(--bg-surface-2); color: var(--ink-primary); }

/* Canonical Toggle Switch (.sw): supports both .sw-track/.sw-thumb and legacy <i> */
.sw-label { display: inline-flex; align-items: center; gap: 9px; font-size: 13.5px; color: var(--ink-secondary); cursor: pointer; user-select: none; }
.sw { position: relative; display: inline-flex; align-items: center; width: 38px; height: 22px; flex-shrink: 0; cursor: pointer; }
.sw input { position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; width: 100%; height: 100%; z-index: 2; }
.sw .sw-track, .sw i {
  position: relative; display: block; width: 38px; height: 22px; border-radius: var(--rad-pill);
  background: var(--bg-surface-3); border: 1px solid var(--border-subtle);
  transition: background-color 180ms var(--ease-in-out), border-color 180ms var(--ease-in-out);
}
.sw .sw-thumb {
  position: absolute; top: 3px; left: 3px; width: 16px; height: 16px; border-radius: 50%;
  background: var(--ink-primary); pointer-events: none;
  transition: transform 180ms var(--ease-out), background-color 180ms var(--ease-in-out);
}
.sw i::after {
  content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%;
  background: var(--ink-primary); transition: transform 180ms var(--ease-out), background-color 180ms var(--ease-in-out);
}
.sw input:checked + .sw-track, .sw input:checked + i { background: var(--accent-focus); border-color: transparent; }
.sw input:checked ~ .sw-thumb { transform: translateX(16px); background: #ffffff; }
.sw input:checked + i::after { transform: translateX(16px); background: #ffffff; }
.sw input:focus-visible + .sw-track, .sw input:focus-visible + i { outline: 2px solid var(--accent-focus); outline-offset: 2px; }

input[type="checkbox"]:not(.sw-native):not([role="switch"]) {
  appearance: none; -webkit-appearance: none; width: 16px; height: 16px; border-radius: 4px;
  border: 1.5px solid var(--border-strong); background: var(--bg-surface);
  display: inline-grid; place-content: center; flex-shrink: 0; cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-in-out), border-color var(--dur-fast) var(--ease-in-out);
}
.sw input[type="checkbox"] { appearance: auto; border: 0; background: transparent; }
input[type="checkbox"]:not(.sw input):checked { background: var(--accent-focus); border-color: var(--accent-focus); }
input[type="checkbox"]:not(.sw input):checked::after {
  content: ""; width: 8px; height: 4.5px; border-left: 1.8px solid #fff; border-bottom: 1.8px solid #fff;
  transform: rotate(-45deg) translate(1px, -1px);
}

.inline-code {
  font-family: var(--font-mono); font-size: 12px; padding: 1px 6px;
  border-radius: var(--rad-xs); background: var(--bg-surface-2); border: 1px solid var(--border-hairline); color: var(--ink-secondary);
}
kbd {
  display: inline-flex; align-items: center; justify-content: center; min-width: 20px; height: 20px; padding: 0 5px;
  border-radius: var(--rad-xs); border: 1px solid var(--border-subtle); background: var(--bg-surface-2);
  color: var(--ink-muted); font-family: var(--font-sans); font-size: 11px; font-weight: 500; line-height: 1;
}

@media (max-width: 640px) {
  .page { padding: 24px 16px 40px; }
  .input, textarea.input, .search input { font-size: 16px; }
  .icon-btn { width: 40px; height: 40px; }
  .btn.eq { min-width: 0; width: 100%; }
}

@media (prefers-reduced-motion: reduce) {
  :root { --dur-instant: 0ms; --dur-fast: 0ms; --dur-med: 0ms; --dur-slow: 0ms; }
  *, *::before, *::after {
    animation-duration: 0.01ms !important; animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important; scroll-behavior: auto !important;
  }
}
"""
