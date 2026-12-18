# kyoko/ui_css_base.py — Design tokens (warm charcoal dark + parchment light), reset, type scale,
# buttons, inputs, search fields, switches, checkboxes, chips and badges for the Workstation UI.

UI_TOKENS_CSS = r"""
/* ============================================================================
   KYOKO TOKENS — charcoal (dark) and parchment (light), clay accent
   ============================================================================ */
:root,
[data-theme="dark"],
html.dark {
  color-scheme: dark;
  --bg-canvas: #262624;
  --bg-sidebar: #1F1E1D;
  --bg-surface: #30302E;
  --bg-surface-1: #2B2B29;
  --bg-surface-2: #383836;
  --bg-surface-3: #454543;
  --bg-scrim: rgba(14, 13, 12, 0.62);

  --border-hairline: rgba(250, 249, 245, 0.07);
  --border-subtle: rgba(250, 249, 245, 0.12);
  --border-medium: rgba(250, 249, 245, 0.17);
  --border-strong: rgba(250, 249, 245, 0.27);

  --ink-primary: #F0EEE6;
  --ink-secondary: #BEBCB3;
  --ink-muted: #8F8D85;
  --ink-subtle: #625F59;

  --btn-primary-bg: #C6613F;
  --btn-primary-hover: #D06E4C;
  --btn-primary-ink: #FFFFFF;
  --btn-primary-fg: #FFFFFF;

  --bg-sheet: #161616;
  --bg-elevated: #2A2A2A;
  --bg-hover: #333333;
  --accent-toggle: #2F7CF6;
  --accent-toggle-off: #3F3F42;
  --danger: #F0645A;
  --success: #34C759;
  --accent-brand: #D97757;
  --accent-brand-ink: #E58F72;
  --accent-brand-soft: rgba(217, 119, 87, 0.15);
  --accent-focus: #6AA5EC;
  --accent-focus-ring: rgba(106, 165, 236, 0.42);
  --accent-focus-soft: rgba(106, 165, 236, 0.14);

  --status-ok: #63BC94;
  --status-ok-soft: rgba(99, 188, 148, 0.15);
  --status-warn: #E2A84B;
  --status-warn-soft: rgba(226, 168, 75, 0.15);
  --status-danger: #E5736B;
  --status-danger-soft: rgba(229, 115, 107, 0.14);

  --il-line: #77746C;
  --il-fill: #383836;
  --il-accent: #D97757;

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.28);
  --shadow-md: 0 6px 18px rgba(0, 0, 0, 0.28);
  --shadow-popover: 0 12px 32px rgba(0, 0, 0, 0.42), 0 0 0 1px var(--border-subtle);
  --shadow-modal: 0 28px 70px rgba(0, 0, 0, 0.55), 0 0 0 1px var(--border-subtle);
  --shadow-drawer: -18px 0 50px rgba(0, 0, 0, 0.35);
}

html.light,
[data-theme="light"] {
  color-scheme: light;
  --bg-canvas: #FAF9F5;
  --bg-sidebar: #F2F0E8;
  --bg-surface: #FFFFFF;
  --bg-surface-1: #FCFBF8;
  --bg-surface-2: #F3F1EA;
  --bg-surface-3: #E9E6DB;
  --bg-scrim: rgba(31, 30, 29, 0.38);

  --border-hairline: rgba(31, 30, 29, 0.08);
  --border-subtle: rgba(31, 30, 29, 0.13);
  --border-medium: rgba(31, 30, 29, 0.2);
  --border-strong: rgba(31, 30, 29, 0.32);

  --ink-primary: #1F1E1D;
  --ink-secondary: #5E5D59;
  --ink-muted: #85837B;
  --ink-subtle: #B7B4A9;

  --btn-primary-bg: #C6613F;
  --btn-primary-hover: #B5532F;
  --btn-primary-ink: #FFFFFF;
  --btn-primary-fg: #FFFFFF;

  --bg-sheet: #FFFFFF;
  --bg-elevated: #EFECE6;
  --bg-hover: #E6E2DA;
  --accent-toggle: #2563EB;
  --accent-toggle-off: #D1D1D6;
  --danger: #DC2626;
  --success: #16A34A;
  --accent-brand: #C6613F;
  --accent-brand-ink: #B5532F;
  --accent-brand-soft: rgba(198, 97, 63, 0.11);
  --accent-focus: #2F6FB8;
  --accent-focus-ring: rgba(47, 111, 184, 0.35);
  --accent-focus-soft: rgba(47, 111, 184, 0.1);

  --status-ok: #2C8A66;
  --status-ok-soft: rgba(44, 138, 102, 0.12);
  --status-warn: #A86F12;
  --status-warn-soft: rgba(168, 111, 18, 0.12);
  --status-danger: #C0443B;
  --status-danger-soft: rgba(192, 68, 59, 0.1);

  --il-line: #A29F94;
  --il-fill: #F3F1EA;
  --il-accent: #C6613F;

  --shadow-sm: 0 1px 2px rgba(31, 30, 29, 0.08);
  --shadow-md: 0 6px 18px rgba(31, 30, 29, 0.1);
  --shadow-popover: 0 12px 32px rgba(31, 30, 29, 0.16), 0 0 0 1px var(--border-subtle);
  --shadow-modal: 0 28px 70px rgba(31, 30, 29, 0.26), 0 0 0 1px var(--border-subtle);
  --shadow-drawer: -18px 0 50px rgba(31, 30, 29, 0.16);
}

:root {
  /* legacy aliases used across JS-injected styles and older markup */
  --bg: var(--bg-canvas);
  --bg-side: var(--bg-sidebar);
  --bg-surface-0: var(--bg-surface);
  --fg: var(--ink-primary);
  --fg-2: var(--ink-secondary);
  --fg-3: var(--ink-muted);
  --hover: color-mix(in srgb, var(--ink-primary) 6%, transparent);
  --active: color-mix(in srgb, var(--ink-primary) 10%, transparent);
  --scrim: var(--bg-scrim);
  --accent: var(--accent-brand);
  --accent-hover: var(--btn-primary-hover);
  --accent-fg: #fff;
  --accent-soft: var(--accent-brand-soft);
  --ok: var(--status-ok);
  --ok-soft: var(--status-ok-soft);
  --warn: var(--status-warn);
  --warn-soft: var(--status-warn-soft);
  --bad: var(--status-danger);
  --bad-soft: var(--status-danger-soft);
  --info: var(--accent-focus);
  --info-soft: var(--accent-focus-soft);

  --font-serif: 'Newsreader', 'Source Serif 4', 'Iowan Old Style', Georgia, serif;
  --font-sans: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif;
  --font-system: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  --font-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  --font-ui: var(--font-serif);
  --font-display: var(--font-serif);
  --ease-sheet-in: cubic-bezier(0.22, 1, 0.36, 1);
  --ease-sheet-out: cubic-bezier(0.4, 0, 1, 1);
  --ease-spring: cubic-bezier(0.34, 1.32, 0.64, 1);
  --ease-out: cubic-bezier(0.2, 0, 0, 1);
  --dur-fast: 150ms;
  --dur-med: 260ms;
  --dur-sheet: 320ms;

  --rad-xs: 6px;
  --rad-sm: 8px;
  --rad-md: 10px;
  --rad-lg: 14px;
  --rad-xl: 20px;
  --rad-pill: 9999px;
  --radius-sm: var(--rad-sm);
  --radius-md: var(--rad-md);
  --radius-lg: var(--rad-lg);
  --radius-xl: var(--rad-xl);
  --radius-full: var(--rad-pill);

  --ease: cubic-bezier(0.2, 0.8, 0.2, 1);
  --sb-w: 264px;
  --sb-w-collapsed: 64px;
}
"""

UI_CSS_BASE = UI_TOKENS_CSS + r"""
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
html { overflow-x: clip; -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
body { margin: 0; min-height: 100%; overflow-x: clip; overscroll-behavior-y: none; }
a, button, input, select, textarea, label { -webkit-tap-highlight-color: transparent; touch-action: manipulation; }
body {
  background: var(--bg-canvas);
  color: var(--ink-primary);
  font-family: var(--font-ui);
  font-optical-sizing: auto;
  font-size: 14px;
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
  text-rendering: optimizeLegibility;
}
html[data-font="serif"] { --font-ui: var(--font-serif); --font-display: var(--font-serif); }
html[data-font="sans"] { --font-ui: var(--font-sans); --font-display: var(--font-sans); }
html[data-font="system"] { --font-ui: var(--font-system); --font-display: var(--font-system); }
.stat-val, .job-speed, .job-pct, .mono, code, pre { font-variant-numeric: tabular-nums; }
h1, h2, h3, h4, p { margin: 0; }
a { color: inherit; }
button { font: inherit; color: inherit; }
img, svg { display: block; max-width: 100%; }
::selection { background: var(--accent-brand-soft); color: var(--ink-primary); }
:focus-visible { outline: 2px solid var(--accent-focus); outline-offset: 2px; border-radius: 6px; }
.hidden, [hidden] { display: none !important; }
@media (hover: none) and (pointer: coarse), (max-width: 899px) { .desktop-only { display: none !important; } }
.mono { font-family: var(--font-mono); font-size: 0.92em; letter-spacing: -0.01em; }
.text-muted { color: var(--ink-muted); }
.grow { flex: 1; min-width: 0; }
.stack { display: flex; flex-direction: column; gap: 12px; }
.cluster { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; }
.ico { flex: none; }
.skip-link { position: fixed; left: 12px; top: -48px; z-index: 500; padding: 8px 14px; border-radius: 8px; background: var(--ink-primary); color: var(--bg-canvas); font-size: 13px; text-decoration: none; transition: top 150ms; }
.skip-link:focus { top: 12px; }
kbd {
  display: inline-flex; align-items: center; justify-content: center; min-width: 20px; height: 20px; padding: 0 6px;
  border: 1px solid var(--border-subtle); border-bottom-width: 2px; border-radius: 6px; background: var(--bg-surface-2);
  color: var(--ink-secondary); font-family: var(--font-sans); font-size: 11px; font-weight: 500; line-height: 1; white-space: nowrap;
}
.inline-code, code.inline-code {
  padding: 1px 6px; border-radius: 6px; background: var(--bg-surface-2); border: 1px solid var(--border-hairline);
  font-family: var(--font-mono); font-size: 0.86em; color: var(--ink-primary); word-break: break-word;
}
* { scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }
*::-webkit-scrollbar { width: 10px; height: 10px; }
*::-webkit-scrollbar-thumb { background: var(--border-medium); border-radius: 10px; border: 2px solid transparent; background-clip: content-box; }
*::-webkit-scrollbar-track { background: transparent; }

/* ---------- Buttons ---------- */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px; height: 36px; padding: 0 14px;
  border: 1px solid var(--border-medium); border-radius: var(--rad-md); background: var(--bg-surface);
  color: var(--ink-primary); font-size: 13.5px; font-weight: 500; line-height: 1; white-space: nowrap; text-decoration: none;
  cursor: pointer; transition: background-color 140ms var(--ease), border-color 140ms var(--ease), color 140ms var(--ease), transform 90ms var(--ease);
  -webkit-tap-highlight-color: transparent;
}
.btn:hover { background: var(--bg-surface-2); border-color: var(--border-strong); }
.btn:active { transform: translateY(1px); }
.btn:disabled, .btn[aria-disabled="true"] { opacity: 0.45; cursor: not-allowed; pointer-events: none; }
.btn.sm { height: 30px; padding: 0 11px; font-size: 12.5px; gap: 6px; border-radius: var(--rad-sm); }
.btn.lg { height: 44px; padding: 0 20px; font-size: 14.5px; border-radius: var(--rad-lg); }
.btn.block { width: 100%; }
.btn-primary, .btn.primary { background: var(--btn-primary-bg); border-color: transparent; color: var(--btn-primary-ink); }
.btn-primary:hover, .btn.primary:hover { background: var(--btn-primary-hover); border-color: transparent; }
.btn-ghost, .btn.ghost { background: transparent; border-color: transparent; color: var(--ink-secondary); }
.btn-ghost:hover, .btn.ghost:hover { background: var(--hover); border-color: transparent; color: var(--ink-primary); }
.btn.danger { color: var(--status-danger); border-color: color-mix(in srgb, var(--status-danger) 40%, transparent); background: transparent; }
.btn.danger:hover { background: var(--status-danger-soft); border-color: var(--status-danger); }
.btn.danger.solid { background: var(--status-danger); border-color: transparent; color: #fff; }
.btn.danger.solid:hover { filter: brightness(1.08); }
.btn.active { background: var(--bg-surface-2); border-color: var(--border-strong); }
.btn-pill { border-radius: var(--rad-pill); }
.btn .ico { opacity: 0.9; }

.icon-btn {
  display: inline-grid; place-items: center; width: 34px; height: 34px; padding: 0; border: 0; border-radius: var(--rad-sm);
  background: transparent; color: var(--ink-secondary); cursor: pointer; text-decoration: none;
  transition: background-color 130ms var(--ease), color 130ms var(--ease);
}
.icon-btn:hover { background: var(--hover); color: var(--ink-primary); }
.icon-btn:active { background: var(--active); }
.icon-btn.sm { width: 30px; height: 30px; }
.icon-btn[aria-expanded="true"] { background: var(--active); color: var(--ink-primary); }
.icon-btn:disabled { opacity: 0.4; pointer-events: none; }

/* ---------- Inputs ---------- */
.input, textarea.input, input[type="number"].input, input[type="time"].input {
  width: 100%; min-width: 0; height: 38px; padding: 0 12px; border: 1px solid var(--border-medium); border-radius: var(--rad-md);
  background: var(--bg-surface-1); color: var(--ink-primary); font: inherit; font-size: 14px;
  transition: border-color 130ms var(--ease), box-shadow 130ms var(--ease), background-color 130ms var(--ease);
}
textarea.input { width: 100%; height: auto; min-height: 76px; max-height: 220px; padding: 10px 12px; line-height: 1.5; resize: vertical; }
.input::placeholder, textarea::placeholder { color: var(--ink-muted); opacity: 1; }
.input:hover { border-color: var(--border-strong); }
.input:focus, textarea.input:focus { outline: 0; border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-ring); }
.input:disabled { opacity: 0.5; cursor: not-allowed; }
.input.mono { font-family: var(--font-mono); font-size: 13px; }
input[type="number"].input { -moz-appearance: textfield; }
.field { display: flex; flex-direction: column; gap: 6px; min-width: 0; }
.field > label, .field > .cluster > label { font-size: 13px; font-weight: 500; color: var(--ink-secondary); }

.search-field, .search {
  position: relative; display: flex; align-items: center; gap: 8px; height: 36px; padding: 0 10px; min-width: 0;
  border: 1px solid var(--border-medium); border-radius: var(--rad-md); background: var(--bg-surface-1); color: var(--ink-muted);
  transition: border-color 130ms var(--ease), box-shadow 130ms var(--ease);
}
.search-field.block, .search.block { width: 100%; }
.search-field:hover, .search:hover { border-color: var(--border-strong); }
.search-field:focus-within, .search:focus-within { border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-ring); color: var(--ink-secondary); }
.search-field input, .search input { flex: 1; min-width: 0; height: 100%; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font: inherit; font-size: 13.5px; }
.search-field input::placeholder, .search input::placeholder { color: var(--ink-muted); }
.search-field input[type="search"]::-webkit-search-cancel-button { display: none; }
.search-ico { display: inline-flex; color: var(--ink-muted); flex: none; }
.search > span:first-child { display: inline-flex; flex: none; }
.search-field kbd { flex: none; }
.search-clear-btn, .search .clear, .search-field .clear {
  display: none; place-items: center; width: 28px; height: 28px; padding: 0; border: 0; border-radius: 7px; background: transparent; color: var(--ink-muted); cursor: pointer; flex: none;
}
.search-field.has-value .clear, .search.has-value .clear, .search-clear-btn:not(.clear):not([hidden]) { display: inline-grid; }
.search-clear-btn:hover, .search .clear:hover, .search-field .clear:hover { background: var(--hover); color: var(--ink-primary); }

/* ---------- Claude-style tactile toggle switch & checkbox ---------- */
.sw { position: relative; display: inline-flex; align-items: center; flex: none; width: 50px; height: 30px; cursor: pointer; vertical-align: middle; -webkit-tap-highlight-color: transparent; }
.sw input { position: absolute; inset: 0; z-index: 2; width: 100%; height: 100%; margin: 0; opacity: 0; cursor: pointer; }
.sw-track { position: relative; display: block; width: 50px; height: 30px; border-radius: 999px; background: var(--accent-toggle-off); border: none; transition: background-color 200ms var(--ease-out); }
.sw-track::after { content: ""; position: absolute; top: 3px; left: 3px; width: 24px; height: 24px; border-radius: 50%; background: #FFFFFF; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.32); transform: translate3d(0, 0, 0); transition: transform 240ms var(--ease-spring), width 140ms var(--ease-out); }
.sw:has(.sw-thumb) .sw-track::after { display: none; }
.sw-thumb { position: absolute; top: 3px; left: 3px; width: 24px; height: 24px; border-radius: 50%; background: #FFFFFF; box-shadow: 0 1px 3px rgba(0, 0, 0, 0.32); transform: translate3d(0, 0, 0); transition: transform 240ms var(--ease-spring), width 140ms var(--ease-out); pointer-events: none; z-index: 1; }
.sw input:checked + .sw-track { background: var(--accent-toggle); }
.sw input:checked + .sw-track::after, .sw input:checked ~ .sw-thumb { transform: translate3d(20px, 0, 0); background: #FFFFFF; }
.sw input:focus-visible + .sw-track { outline: 2px solid var(--accent-toggle); outline-offset: 2px; }
.sw input:disabled { cursor: not-allowed; }
.sw input:disabled + .sw-track, .sw input:disabled ~ .sw-thumb { opacity: 0.42; }
/* ---------- Claude stacked card & input primitives ---------- */
.claude-group { display: flex; flex-direction: column; gap: 3px; margin-bottom: 18px; }
.claude-group-label { font-size: 13.5px; font-weight: 500; color: var(--ink-secondary); padding: 0 6px 8px; letter-spacing: 0.01em; }
.claude-card { background: var(--bg-surface); border-radius: 6px; padding: 16px 18px; border: 1px solid var(--border-hairline); transition: background-color 140ms var(--ease-out); contain: layout style; }
.claude-group > .claude-card:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
.claude-group > .claude-card:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
.claude-group > .claude-card:only-child { border-radius: 20px; }
.claude-input, .claude-textarea { width: 100%; min-width: 0; min-height: 48px; padding: 12px 16px; border-radius: 16px; background: var(--bg-surface); border: 1px solid var(--border-hairline); color: var(--ink-primary); font-family: var(--font-ui); font-size: 15px; transition: border-color 140ms var(--ease-out), background-color 140ms var(--ease-out); }
.claude-textarea { min-height: 82px; resize: vertical; line-height: 1.5; }
.claude-input:focus, .claude-textarea:focus { outline: none; border-color: var(--accent-toggle); background: var(--bg-surface-2); }
.claude-inline-add { display: flex; align-items: center; gap: 8px; width: 100%; margin-top: 12px; }
.claude-inline-add .claude-input { flex: 1; min-width: 0; height: 46px; min-height: 46px; border-radius: 14px; padding: 0 14px; }
.claude-inline-add .claude-inline-btn { height: 46px; padding: 0 18px; border-radius: 14px; flex-shrink: 0; white-space: nowrap; display: inline-flex; align-items: center; justify-content: center; gap: 6px; }
html.is-low-end { --dur-fast: 110ms; --dur-med: 180ms; --dur-sheet: 220ms; }
html.is-low-end * { text-rendering: optimizeSpeed; }
.sw-label { display: flex; align-items: center; gap: 10px; font-size: 13.5px; color: var(--ink-secondary); cursor: pointer; }

input[type="checkbox"]:not(.sw input):not([role="switch"]) {
  -webkit-appearance: none; appearance: none; flex: none; width: 18px; height: 18px; margin: 0; border: 1.5px solid var(--border-strong); border-radius: 5px;
  background: transparent; cursor: pointer; display: inline-grid; place-items: center; transition: background-color 120ms var(--ease), border-color 120ms var(--ease);
}
input[type="checkbox"]:not(.sw input):not([role="switch"]):hover { border-color: var(--ink-secondary); }
input[type="checkbox"]:not(.sw input):not([role="switch"]):checked {
  background-color: var(--btn-primary-bg); border-color: transparent;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 8.5l3 3 6-6.5'/%3E%3C/svg%3E");
  background-size: 12px; background-position: center; background-repeat: no-repeat;
}
input[type="checkbox"]:not(.sw input):not([role="switch"]):indeterminate {
  background-color: var(--btn-primary-bg); border-color: transparent;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='white' stroke-width='2.2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M4 8h8'/%3E%3C/svg%3E");
  background-size: 12px; background-position: center; background-repeat: no-repeat;
}

/* ---------- Chips, badges, status pills ---------- */
.chips { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; height: 28px; padding: 0 11px; border: 1px solid var(--border-subtle); border-radius: var(--rad-pill);
  background: var(--bg-surface-1); color: var(--ink-secondary); font-size: 12.5px; font-weight: 500; cursor: pointer; transition: background-color 130ms, border-color 130ms, color 130ms;
}
.chip:hover { background: var(--bg-surface-2); color: var(--ink-primary); border-color: var(--border-medium); }
.chip .x { display: inline-grid; place-items: center; width: 18px; height: 18px; margin-right: -6px; border: 0; border-radius: 50%; background: transparent; color: var(--ink-muted); cursor: pointer; }
.chip .x:hover { background: var(--hover); color: var(--ink-primary); }
.badge {
  display: inline-flex; align-items: center; gap: 5px; height: 20px; padding: 0 8px; border-radius: var(--rad-pill); background: var(--bg-surface-2);
  border: 1px solid var(--border-hairline); color: var(--ink-secondary); font-size: 11.5px; font-weight: 500; line-height: 1; white-space: nowrap;
}
.badge.acc { background: var(--accent-brand-soft); color: var(--accent-brand-ink); border-color: transparent; }
.badge.warn { background: var(--status-warn-soft); color: var(--status-warn); border-color: transparent; }
.badge.success { background: var(--status-ok-soft); color: var(--status-ok); border-color: transparent; }
.badge.bad { background: var(--status-danger-soft); color: var(--status-danger); border-color: transparent; }
.badge.info { background: var(--accent-focus-soft); color: var(--accent-focus); border-color: transparent; }

.status-dot { flex: none; width: 8px; height: 8px; border-radius: 50%; background: var(--ink-subtle); }
.status-dot[data-state="ok"] { background: var(--status-ok); }
.status-dot[data-state="active"] { background: var(--accent-brand); box-shadow: 0 0 0 3px var(--accent-brand-soft); }
.status-dot[data-state="warn"] { background: var(--status-warn); }
.status-dot[data-state="err"] { background: var(--status-danger); }

.pill { display: inline-flex; align-items: center; gap: 6px; height: 22px; padding: 0 9px; border-radius: var(--rad-pill); background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 11.5px; font-weight: 500; line-height: 1; white-space: nowrap; }
.pill::before { content: ""; width: 6px; height: 6px; border-radius: 50%; background: currentColor; opacity: 0.9; }
.pill.active { background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.pill.ok { background: var(--status-ok-soft); color: var(--status-ok); }
.pill.warn { background: var(--status-warn-soft); color: var(--status-warn); }
.pill.err { background: var(--status-danger-soft); color: var(--status-danger); }
.pill.plain::before { display: none; }

.hash { padding: 10px 12px; border-radius: var(--rad-md); background: var(--bg-surface-2); border: 1px solid var(--border-hairline); font-family: var(--font-mono); font-size: 12px; line-height: 1.5; color: var(--ink-secondary); word-break: break-all; overflow-wrap: anywhere; }
.hash pre { margin: 0; white-space: pre-wrap; font: inherit; }

.banner { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 12px 14px; margin-bottom: 16px; border-radius: var(--rad-md); background: var(--accent-focus-soft); border: 1px solid color-mix(in srgb, var(--accent-focus) 25%, transparent); font-size: 13.5px; }
.banner .b-l { display: flex; align-items: center; gap: 10px; min-width: 0; }
.banner .b-l svg { color: var(--accent-focus); }

.empty { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 6px; padding: 44px 20px; color: var(--ink-secondary); }
.empty h3 { font-family: var(--font-serif); font-size: 20px; font-weight: 500; color: var(--ink-primary); margin-top: 6px; }
.empty p { font-size: 13.5px; max-width: 360px; color: var(--ink-muted); }
.empty .il { width: 150px; height: auto; margin-bottom: 4px; }
.empty .btn { margin-top: 10px; }

@media (max-width: 640px) {
  .btn { min-height: 40px; }
  .btn.sm { min-height: 36px; }
  .icon-btn { min-width: 40px; min-height: 40px; }
  .input, textarea.input, input[type="number"].input, input[type="time"].input,
  .search-field input, .search input { font-size: 16px; }
  .search-field, .search { min-height: 42px; }
  .chip { min-height: 34px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: 0.01ms !important; animation-iteration-count: 1 !important; transition-duration: 0.01ms !important; scroll-behavior: auto !important; }
}
"""

CSS_BASE = UI_CSS_BASE
