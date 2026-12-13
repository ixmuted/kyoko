# kyoko/ui_css.py — Stylesheet copied from the Krix website design system (tokens, app frame,
# panels, rows, buttons, custom dropdowns, drawers, modals, toasts) plus Kyoko workspace components.
# Plain (non-f) string: every brace is literal CSS.

CSS = r"""
:root {
  --font-sans: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-serif: ui-serif, "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, Cambria, "Times New Roman", serif;
  --font-mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;

  --bg: #faf9f5;
  --bg-side: #f5f4ed;
  --fg: #141413;
  --fg-2: #3d3d3a;
  --fg-3: #73726c;
  --bg-surface-0: #ffffff;
  --bg-surface-1: #faf9f5;
  --bg-surface-2: #f0eee6;
  --bg-surface-3: #e8e6dc;
  --hover: rgba(31, 30, 29, 0.05);
  --active: rgba(31, 30, 29, 0.08);
  --border-subtle: rgba(31, 30, 29, 0.1);
  --border-medium: rgba(31, 30, 29, 0.18);
  --border-focus: #c6613f;

  --accent: #c6613f;
  --accent-hover: #b4553a;
  --accent-fg: #ffffff;
  --accent-soft: rgba(198, 97, 63, 0.1);
  --success: #166534;
  --success-subtle: rgba(22, 101, 52, 0.14);
  --warning: #9a6a12;
  --warning-subtle: rgba(154, 106, 18, 0.12);
  --error: #991b1b;
  --error-subtle: rgba(153, 27, 27, 0.14);
  --info: #1d5f8f;
  --info-subtle: rgba(29, 95, 143, 0.12);

  --shadow-sm: 0 1px 2px rgba(20, 20, 19, 0.04);
  --shadow-md: 0 4px 20px rgba(20, 20, 19, 0.05);
  --shadow-lg: 0 8px 32px rgba(20, 20, 19, 0.1);
  --shadow-popover: 0 4px 24px rgba(20, 20, 19, 0.1), 0 0 0 1px rgba(31, 30, 29, 0.08);
  --scrim: rgba(20, 20, 19, 0.4);

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-xl: 16px;
  --radius-full: 9999px;

  --z-sticky: 100;
  --z-dropdown: 800;
  --z-drawer: 600;
  --z-modal: 620;
  --z-toast: 900;
  color-scheme: light;
}

html.dark {
  --bg: #262624;
  --bg-side: #1f1e1d;
  --fg: #faf9f5;
  --fg-2: #dedcd1;
  --fg-3: #9c9a92;
  --bg-surface-0: #30302e;
  --bg-surface-1: #2b2b29;
  --bg-surface-2: #3a3938;
  --bg-surface-3: #454443;
  --hover: rgba(250, 249, 245, 0.05);
  --active: rgba(250, 249, 245, 0.09);
  --border-subtle: rgba(222, 220, 209, 0.1);
  --border-medium: rgba(222, 220, 209, 0.2);

  --accent: #d97757;
  --accent-hover: #e58a6b;
  --accent-fg: #1f1e1d;
  --accent-soft: rgba(217, 119, 87, 0.14);
  --success: #4ade80;
  --success-subtle: rgba(22, 101, 52, 0.3);
  --warning: #d8a64a;
  --warning-subtle: rgba(216, 166, 74, 0.14);
  --error: #f87171;
  --error-subtle: rgba(153, 27, 27, 0.32);
  --info: #7fb8e6;
  --info-subtle: rgba(106, 155, 204, 0.2);

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 20px rgba(0, 0, 0, 0.25);
  --shadow-lg: 0 8px 32px rgba(0, 0, 0, 0.4);
  --shadow-popover: 0 4px 24px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(222, 220, 209, 0.12);
  --scrim: rgba(0, 0, 0, 0.55);
  color-scheme: dark;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
html { font-family: var(--font-sans); font-size: 15px; line-height: 1.5; background: var(--bg); color: var(--fg); -webkit-font-smoothing: antialiased; -webkit-text-size-adjust: 100%; overflow-x: clip; }
body { min-height: 100vh; min-height: 100dvh; background: var(--bg); color: var(--fg); overflow-x: clip; width: 100%; }
a { color: inherit; text-decoration: none; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
button:disabled { cursor: not-allowed; }
h1, h2, h3 { font-weight: 500; line-height: 1.25; }
code, kbd, pre, samp { font-family: var(--font-mono); }
pre { white-space: pre-wrap; overflow-wrap: anywhere; }
::selection { background: var(--accent-soft); }
:focus:not(:focus-visible) { outline: none; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
input:focus-visible, textarea:focus-visible { outline: none; }
[hidden], .hidden { display: none !important; }
.text-muted { color: var(--fg-3); }
.mono { font-family: var(--font-mono); }
* { scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }
.sr-only { position: absolute; width: 1px; height: 1px; padding: 0; margin: -1px; overflow: hidden; clip: rect(0, 0, 0, 0); white-space: nowrap; border: 0; }
svg.ico { flex-shrink: 0; display: inline-block; vertical-align: middle; }

body.surface-app { --bg: #fcfbf8; --bg-side: #f4f3ee; }
html.dark body.surface-app {
  --bg: #191919; --bg-side: #141414;
  --bg-surface-0: #232323; --bg-surface-1: #1d1d1d; --bg-surface-2: #2e2e2e; --bg-surface-3: #3a3a3a;
  --border-subtle: rgba(255, 255, 255, 0.08); --border-medium: rgba(255, 255, 255, 0.16);
  --hover: rgba(255, 255, 255, 0.05); --active: rgba(255, 255, 255, 0.09);
}
html.dark:has(body.surface-app) { background: #191919; }
html:has(body.surface-app):not(.dark) { background: #fcfbf8; }

/* ---------- App frame: compact dropdown menu under a fixed top bar ---------- */
.app { display: flex; min-height: 100vh; min-height: 100dvh; }
.main { flex: 1; min-width: 0; padding-top: 56px; display: flex; flex-direction: column; min-height: 100vh; min-height: 100dvh; }
.topbar { display: flex; position: fixed; top: 0; left: 0; right: 0; z-index: var(--z-sticky); height: 56px; align-items: center; justify-content: space-between; padding: 0 20px; background: var(--bg); border-bottom: 1px solid var(--border-subtle); }
.tb-side { display: flex; align-items: center; gap: 4px; min-width: 76px; }
.tb-side.right { justify-content: flex-end; }
.sb-brand { display: flex; align-items: center; gap: 10px; font-family: var(--font-serif); font-size: 20px; letter-spacing: -0.01em; color: var(--fg); min-width: 0; }
.sb-brand svg { width: 26px; height: 26px; border-radius: 7px; flex-shrink: 0; }
.icon-btn { width: 36px; height: 36px; display: inline-flex; align-items: center; justify-content: center; border-radius: var(--radius-md); color: var(--fg-3); flex-shrink: 0; transition: background .12s, color .12s; }
.icon-btn:hover { background: var(--hover); color: var(--fg); }
.icon-btn.active { background: var(--accent-soft); color: var(--accent); }
.topbar-menu-btn .icon-menu { display: inline-flex; }
.topbar-menu-btn .icon-close { display: none; }
.nav-open .topbar-menu-btn .icon-menu { display: none; }
.nav-open .topbar-menu-btn .icon-close { display: inline-flex; }
.sidebar {
  position: fixed; top: 62px; left: 20px; width: min(272px, calc(100vw - 24px)); max-height: calc(100dvh - 78px);
  background: var(--bg-side); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column; z-index: var(--z-sticky); opacity: 0; transform: translateY(-8px) scale(0.98);
  pointer-events: none; transition: opacity .16s ease, transform .16s ease; overflow: hidden;
}
.nav-open .sidebar { opacity: 1; transform: none; pointer-events: auto; }
.nav-open .scrim { opacity: 1; pointer-events: auto; }
.scrim { position: fixed; inset: 0; background: var(--scrim); z-index: calc(var(--z-sticky) - 1); opacity: 0; pointer-events: none; transition: opacity .18s; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; padding: 8px; overflow-y: auto; }
.sb-link { display: flex; align-items: center; gap: 10px; height: 40px; padding: 0 10px; border-radius: var(--radius-md); color: var(--fg-2); font-size: 14px; white-space: nowrap; transition: background .12s; }
.sb-link svg { color: var(--fg-3); }
.sb-link:hover { background: var(--hover); color: var(--fg); }
.sb-link.active { background: var(--active); color: var(--fg); font-weight: 500; }
.sb-link.active svg { color: var(--accent); }
@media (max-width: 640px) { .topbar { padding: 0 12px; height: 52px; } .main { padding-top: 52px; } .sidebar { top: 58px; left: 12px; } }

/* ---------- Page ---------- */
.page { width: 100%; max-width: 980px; margin: 0 auto; padding: 44px 24px 32px; flex: 1; }
.page.wide { max-width: 1120px; }
.page.narrow { max-width: 760px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 26px; }
.page-title { font-family: var(--font-serif); font-size: 32px; font-weight: 400; letter-spacing: -0.015em; }
.page-sub { margin-top: 6px; color: var(--fg-3); font-size: 15px; max-width: 62ch; }
.page-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
.page-foot { padding: 28px 24px 32px; text-align: center; font-size: 13px; color: var(--fg-3); display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 6px 22px; border-top: 1px solid var(--border-subtle); margin-top: 24px; }
.page-foot a:hover { color: var(--fg); text-decoration: underline; text-underline-offset: 3px; }
.section-title { font-size: 14px; font-weight: 500; margin: 28px 0 10px; }
.stack { display: flex; flex-direction: column; gap: 16px; }
.cluster { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.grow { flex: 1; min-width: 0; }
@media (max-width: 860px) { .page { padding: 28px 16px 24px; } .page-title { font-size: 26px; } }

/* ---------- Surfaces ---------- */
.panel { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); padding: 20px; }
.panel + .panel { margin-top: 16px; }
.panel.flush { padding: 0; overflow: hidden; }
.panel-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.panel.flush > .panel-head { padding: 16px 20px; margin: 0; border-bottom: 1px solid var(--border-subtle); }
.panel-title { font-size: 16px; font-weight: 500; display: flex; align-items: center; gap: 10px; }
.panel-title svg { color: var(--accent); }
.panel-sub { font-size: 13px; color: var(--fg-3); margin-top: 2px; }
.panel.danger { border-color: rgba(181, 51, 51, 0.35); }
.rows > .row { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 0; border-bottom: 1px solid var(--border-subtle); flex-wrap: wrap; }
.rows > .row:first-child { padding-top: 0; }
.rows > .row:last-child { border-bottom: 0; padding-bottom: 0; }
.row-main { min-width: 0; flex: 1 1 260px; }
.row-title { font-size: 14px; font-weight: 500; }
.row-desc { font-size: 13px; color: var(--fg-3); margin-top: 2px; }
.row-title.danger { color: var(--error); }
.row-ctl { display: flex; align-items: center; gap: 8px; flex-shrink: 0; flex-wrap: wrap; justify-content: flex-end; }
.row-ctl.fill { flex: 1 1 320px; max-width: 460px; }
.row-ctl .input { width: 130px; }
.row-ctl.fill .input { width: 100%; }
.stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; }
.stat { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 14px 16px; min-width: 0; }
.stat-label { font-size: 12px; color: var(--fg-3); display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.stat-value { font-family: var(--font-serif); font-size: 26px; margin-top: 2px; overflow-wrap: anywhere; line-height: 1.2; }
.stat-value.sm { font-family: var(--font-sans); font-size: 15px; font-weight: 500; margin-top: 4px; }
.stat-value.ok { color: var(--success); }
.stat-value.acc { color: var(--accent); }
.stat-sub { font-size: 12px; color: var(--fg-3); margin-top: 2px; }
.stats + .panel, .panel + .stats, .stats + .stats { margin-top: 16px; }
.empty { text-align: center; padding: 44px 16px; color: var(--fg-3); font-size: 14px; }
.empty .tile { margin: 0 auto 14px; }
.empty h3 { font-family: var(--font-serif); font-size: 20px; font-weight: 400; color: var(--fg); margin-bottom: 6px; }
.empty p { max-width: 52ch; margin: 0 auto; }
.empty .cluster { justify-content: center; margin-top: 16px; }
.banner { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 14px; border-radius: var(--radius-lg); background: var(--warning-subtle); color: var(--fg); border: 1px solid var(--border-subtle); font-size: 13.5px; margin-bottom: 16px; flex-wrap: wrap; }
.banner .b-l { display: flex; align-items: center; gap: 10px; min-width: 0; }
.banner svg { color: var(--warning); }
.banner.err { background: var(--error-subtle); } .banner.err svg { color: var(--error); }
.banner code { font-size: 12.5px; background: var(--bg-surface-2); padding: 2px 6px; border-radius: var(--radius-sm); overflow-wrap: anywhere; }

.tile { width: 40px; height: 40px; border-radius: 12px; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; color: var(--t, var(--accent)); background: var(--tb, var(--accent-soft)); }
.tile.lg { width: 56px; height: 56px; border-radius: 16px; }
.tile.sm { width: 34px; height: 34px; border-radius: 10px; }

/* ---------- Lists & tables ---------- */
.list { display: flex; flex-direction: column; }
.list-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 14px 20px; border-bottom: 1px solid var(--border-subtle); min-width: 0; }
.list-item:last-child { border-bottom: 0; }
.list-item.selected { background: var(--accent-soft); }
.list-main { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.list-name { font-size: 14px; font-weight: 500; overflow-wrap: anywhere; }
.list-meta { font-size: 12px; color: var(--fg-3); }
.logo-tile { width: 38px; height: 38px; flex: 0 0 38px; border-radius: var(--radius-md); background: var(--bg-surface-2); border: 1px solid var(--border-subtle); display: flex; align-items: center; justify-content: center; overflow: hidden; color: var(--fg-3); }
.logo-tile img { width: 100%; height: 100%; object-fit: cover; }
.table-wrap { overflow-x: auto; }
table { width: 100%; border-collapse: collapse; font-size: 14px; text-align: left; }
th { font-weight: 500; font-size: 12px; color: var(--fg-3); padding: 10px 16px; border-bottom: 1px solid var(--border-subtle); white-space: nowrap; }
td { padding: 12px 16px; border-bottom: 1px solid var(--border-subtle); vertical-align: middle; }
tbody tr:last-child td { border-bottom: 0; }

/* ---------- Buttons ---------- */
.btn { display: inline-flex; align-items: center; justify-content: center; gap: 8px; height: 36px; padding: 0 14px; border-radius: var(--radius-md); border: 1px solid var(--border-medium); background: var(--bg-surface-0); color: var(--fg); font-size: 14px; font-weight: 500; white-space: nowrap; cursor: pointer; transition: background .12s, border-color .12s; }
.btn:hover:not(:disabled) { background: var(--hover); }
.btn:active:not(:disabled) { background: var(--active); }
.btn:disabled { opacity: .5; }
.btn.primary { background: var(--fg); color: var(--bg); border-color: var(--fg); }
.btn.primary:hover:not(:disabled) { background: var(--fg-2); border-color: var(--fg-2); }
.btn.accent { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.btn.accent:hover:not(:disabled) { background: var(--accent-hover); border-color: var(--accent-hover); }
.btn.danger { color: var(--error); border-color: rgba(181, 51, 51, 0.35); background: transparent; }
.btn.danger:hover:not(:disabled) { background: var(--error-subtle); }
.btn.danger.solid { background: var(--error); color: var(--bg); border-color: var(--error); }
.btn.ghost { background: transparent; border-color: transparent; }
.btn.ghost:hover:not(:disabled) { background: var(--hover); }
.btn.sm { height: 30px; padding: 0 10px; font-size: 13px; }
.btn.icon { width: 32px; height: 32px; padding: 0; }
.btn.block { width: 100%; }
.btn.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.badge { display: inline-flex; align-items: center; gap: 6px; padding: 2px 10px; border-radius: var(--radius-full); background: var(--bg-surface-2); color: var(--fg-2); font-size: 12px; font-weight: 500; white-space: nowrap; }
.badge.success { background: var(--success-subtle); color: var(--success); }
.badge.warn { background: var(--warning-subtle); color: var(--warning); }
.badge.bad { background: var(--error-subtle); color: var(--error); }
.badge.info { background: var(--info-subtle); color: var(--info); }
.badge.acc { background: var(--accent-soft); color: var(--accent); }

/* ---------- Inputs ---------- */
.input, textarea.input { width: 100%; height: 38px; padding: 0 12px; background: var(--bg-surface-0); border: 1px solid var(--border-medium); border-radius: var(--radius-md); font-size: 14px; color: var(--fg); transition: border-color .12s, box-shadow .12s; }
textarea.input { height: auto; padding: 10px 12px; line-height: 1.5; resize: vertical; font-family: var(--font-mono); font-size: 13px; }
.input:focus, textarea.input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.input.mono { font-family: var(--font-mono); font-size: 13px; }
.input::placeholder { color: var(--fg-3); }
.input[type="number"] { -moz-appearance: textfield; }
.input[type="time"] { min-width: 120px; }
.field { display: flex; flex-direction: column; gap: 6px; }
.field > label { font-size: 13px; font-weight: 500; }
.field-hint { font-size: 12px; color: var(--fg-3); }
.search { display: flex; align-items: center; gap: 8px; height: 38px; padding: 0 12px; background: var(--bg-surface-0); border: 1px solid var(--border-medium); border-radius: var(--radius-lg); color: var(--fg-3); min-width: 0; width: 100%; max-width: 360px; transition: border-color .12s, box-shadow .12s; }
.search:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.search input { flex: 1; min-width: 0; border: 0; background: transparent; outline: none; font-size: 14px; color: var(--fg); height: 100%; }
.search input::placeholder { color: var(--fg-3); }
.search .clear { width: 22px; height: 22px; border-radius: 6px; display: none; align-items: center; justify-content: center; color: var(--fg-3); }
.search .clear:hover { background: var(--hover); color: var(--fg); }
.search.has-value .clear { display: inline-flex; }
.search.block { max-width: none; }
input[type="checkbox"]:not(.sw input) { accent-color: var(--accent); width: 16px; height: 16px; cursor: pointer; }
.sw { position: relative; display: inline-block; width: 36px; height: 20px; flex-shrink: 0; }
.sw input { position: absolute; opacity: 0; inset: 0; width: 100%; height: 100%; margin: 0; cursor: pointer; z-index: 1; }
.sw i { position: absolute; inset: 0; border-radius: 20px; background: var(--bg-surface-3); transition: background .15s; }
.sw i::before { content: ""; position: absolute; width: 16px; height: 16px; left: 2px; top: 2px; border-radius: 50%; background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.25); transition: transform .15s; }
.sw input:checked + i { background: var(--accent); }
.sw input:checked + i::before { transform: translateX(16px); }
.sw input:focus-visible + i { outline: 2px solid var(--accent); outline-offset: 2px; }
.sw input:disabled + i { opacity: .5; }
.sw-label { display: inline-flex; align-items: center; gap: 8px; font-size: 13.5px; color: var(--fg-2); cursor: pointer; user-select: none; }

/* ---------- Tabs and chips ---------- */
.tabs { display: inline-flex; gap: 2px; padding: 3px; background: var(--bg-surface-2); border-radius: var(--radius-lg); max-width: 100%; overflow-x: auto; scrollbar-width: none; }
.tabs::-webkit-scrollbar { display: none; }
.nav-pill { display: inline-flex; align-items: center; justify-content: center; gap: 6px; height: 30px; padding: 0 12px; border-radius: var(--radius-md); font-size: 13px; font-weight: 500; color: var(--fg-3); white-space: nowrap; }
.nav-pill:hover { color: var(--fg); }
.nav-pill.active { background: var(--bg-surface-0); color: var(--fg); box-shadow: var(--shadow-sm); }
html.dark .nav-pill.active { background: var(--bg-surface-3); }
.nav-pill .n { font-family: var(--font-mono); font-size: 11px; opacity: .7; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px; border-radius: var(--radius-full); border: 1px solid var(--border-medium); color: var(--fg-2); font-size: 13px; white-space: nowrap; background: transparent; }
.chip:hover { background: var(--hover); color: var(--fg); }
.chip.active { background: var(--fg); color: var(--bg); border-color: var(--fg); }
.chip .x { opacity: .6; }

/* ---------- Code ---------- */
.codeblock { background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
html.dark .codeblock { background: var(--bg-side); }
.codeblock-head { display: flex; align-items: center; justify-content: space-between; padding: 8px 8px 8px 14px; font-size: 12px; color: var(--fg-3); border-bottom: 1px solid var(--border-subtle); font-family: var(--font-mono); }
.codeblock pre { padding: 14px; font-size: 13px; line-height: 1.6; overflow-x: auto; white-space: pre; }
.inline-code { font-family: var(--font-mono); font-size: 12.5px; background: var(--bg-surface-2); padding: 2px 6px; border-radius: var(--radius-sm); overflow-wrap: anywhere; }
.endpoint-row { display: flex; align-items: center; gap: 8px; padding: 8px 8px 8px 14px; background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); font-family: var(--font-mono); font-size: 13px; min-width: 0; }
.endpoint-row code { flex: 1; min-width: 0; overflow-x: auto; white-space: nowrap; }
kbd { font-size: 11px; padding: 1px 6px; background: var(--bg-surface-2); border: 1px solid var(--border-subtle); border-radius: var(--radius-sm); color: var(--fg-3); }

/* ---------- Composer / hero ---------- */
.hero { text-align: center; padding: 6vh 0 22px; }
.hero-title { font-family: var(--font-serif); font-size: clamp(30px, 5vw, 42px); font-weight: 400; letter-spacing: -0.02em; line-height: 1.15; }
.hero-sub { margin: 10px auto 0; color: var(--fg-3); font-size: 16px; max-width: 54ch; }
.hero-greeting-row { display: inline-flex; align-items: center; justify-content: center; gap: 10px; margin-bottom: 12px; color: var(--accent); }
.hero-spark { animation: spin-slow 18s linear infinite; display: inline-flex; }
@keyframes spin-slow { to { transform: rotate(360deg); } }
.composer { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: 20px; box-shadow: var(--shadow-md); padding: 14px; text-align: left; transition: border-color .12s, box-shadow .12s; }
.composer.dragover { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); }
.composer textarea { width: 100%; border: 0; outline: none; background: transparent; resize: none; font-size: 15px; line-height: 1.55; color: var(--fg); min-height: 76px; padding: 4px 6px; font-family: var(--font-sans); }
.composer textarea::placeholder { color: var(--fg-3); }
.composer-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-top: 10px; flex-wrap: wrap; }
.composer-bar .cluster { gap: 8px; }

/* ---------- Menus & custom dropdown ---------- */
.menu-pop { position: fixed; display: none; min-width: 200px; max-width: min(320px, calc(100vw - 16px)); padding: 6px; background: var(--bg-surface-0); border-radius: var(--radius-lg); box-shadow: var(--shadow-popover); z-index: var(--z-dropdown); flex-direction: column; gap: 1px; max-height: min(420px, calc(100dvh - 24px)); overflow-y: auto; }
.menu-pop.active { display: flex; animation: pop .12s ease-out; }
.menu-item { display: flex; align-items: center; gap: 10px; width: 100%; padding: 8px 10px; border-radius: var(--radius-md); font-size: 14px; color: var(--fg); text-align: left; cursor: pointer; }
.menu-item svg { color: var(--fg-3); }
.menu-item:hover { background: var(--hover); }
.menu-item.danger, .menu-item.danger svg { color: var(--error); }
.menu-item.danger:hover { background: var(--error-subtle); }
.menu-sep { height: 1px; background: var(--border-subtle); margin: 4px 2px; }
.kdd { position: relative; display: inline-block; min-width: 150px; vertical-align: middle; }
.kdd.block, .row-ctl.fill .kdd, .field .kdd { display: block; width: 100%; }
.kdd-trigger { display: flex; align-items: center; justify-content: space-between; gap: 8px; width: 100%; height: 36px; padding: 0 10px 0 12px; border: 1px solid var(--border-medium); border-radius: var(--radius-md); background: var(--bg-surface-0); color: var(--fg); font-size: 13.5px; font-weight: 450; text-align: left; cursor: pointer; transition: border-color .14s, background-color .14s, box-shadow .14s; }
.kdd-trigger:hover:not(:disabled) { border-color: var(--fg-3); background: var(--bg-surface-1); }
.kdd-trigger:focus-visible, .kdd.open .kdd-trigger { outline: none; border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.kdd-trigger:disabled { opacity: .55; }
.kdd-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kdd-label.ph { color: var(--fg-3); }
.kdd-chev { display: inline-flex; color: var(--fg-3); transition: transform .18s cubic-bezier(0.16, 1, 0.3, 1); }
.kdd.open .kdd-chev { transform: rotate(180deg); color: var(--fg); }
.kdd.sm .kdd-trigger { height: 32px; font-size: 13px; }
.kdd-native { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }
.kdd-pop { position: fixed; display: none; padding: 5px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); box-shadow: var(--shadow-popover); z-index: var(--z-dropdown); flex-direction: column; gap: 2px; overflow-y: auto; max-height: 280px; }
.kdd-pop.active { display: flex; animation: pop .12s ease-out; }
.kdd-opt { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 8px 10px; border-radius: var(--radius-md); font-size: 13.5px; color: var(--fg-2); cursor: pointer; white-space: nowrap; }
.kdd-opt:hover, .kdd-opt.kb { background: var(--hover); color: var(--fg); }
.kdd-opt.selected { background: var(--accent-soft); color: var(--fg); font-weight: 500; }
.kdd-opt .ck { opacity: 0; color: var(--accent); }
.kdd-opt.selected .ck { opacity: 1; }
.kdd-opt[aria-disabled="true"] { opacity: .45; cursor: not-allowed; }

/* ---------- Modal, drawer, toast ---------- */
.modal-backdrop { display: none; position: fixed; inset: 0; background: var(--scrim); backdrop-filter: blur(5px); -webkit-backdrop-filter: blur(5px); z-index: var(--z-modal); align-items: center; justify-content: center; padding: 16px; overscroll-behavior: contain; }
.modal-backdrop.open { display: flex; }
.modal-card { width: 100%; max-width: 460px; max-height: calc(100dvh - 32px); overflow-y: auto; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: 20px; padding: 24px; box-shadow: var(--shadow-lg); animation: pop .14s ease-out; }
.modal-card.lg { max-width: 620px; }
.modal-title { font-family: var(--font-serif); font-size: 20px; font-weight: 400; }
.modal-text { margin-top: 6px; font-size: 14px; color: var(--fg-3); }
.modal-body { margin: 18px 0 0; display: flex; flex-direction: column; gap: 14px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 22px; flex-wrap: wrap; }
.drawer-bg { position: fixed; inset: 0; background: var(--scrim); z-index: calc(var(--z-drawer) - 1); opacity: 0; pointer-events: none; transition: opacity .18s; }
.drawer-bg.open { opacity: 1; pointer-events: auto; }
.drawer { position: fixed; top: 0; right: 0; bottom: 0; width: min(520px, 100vw); background: var(--bg-surface-0); border-left: 1px solid var(--border-subtle); z-index: var(--z-drawer); transform: translateX(105%); transition: transform .2s ease; display: flex; flex-direction: column; padding: 0 20px; box-shadow: var(--shadow-lg); }
.drawer.open { transform: none; }
.drawer-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 0; border-bottom: 1px solid var(--border-subtle); flex-shrink: 0; }
.drawer-title { font-family: var(--font-serif); font-size: 20px; font-weight: 400; display: flex; align-items: center; gap: 10px; min-width: 0; }
.drawer-title span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.drawer-title svg { color: var(--accent); }
.drawer-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 0 24px; display: flex; flex-direction: column; gap: 14px; }
@media (max-width: 640px) { .drawer { width: 100vw; } }
.toast-container { position: fixed; left: 50%; bottom: 20px; transform: translateX(-50%); display: flex; flex-direction: column; align-items: center; gap: 8px; z-index: var(--z-toast); pointer-events: none; width: max-content; max-width: calc(100vw - 32px); }
.toast { pointer-events: auto; display: flex; align-items: center; gap: 10px; min-width: 240px; max-width: min(440px, calc(100vw - 32px)); padding: 10px 10px 10px 12px; background: var(--bg-surface-0); color: var(--fg); border: 1px solid var(--border-medium); border-radius: 14px; font-size: 13.5px; font-weight: 500; line-height: 1.4; box-shadow: var(--shadow-popover); animation: toast-in .18s cubic-bezier(0.16, 1, 0.3, 1); transition: opacity .16s, transform .16s; }
.toast.leaving { opacity: 0; transform: translateY(6px) scale(0.98); }
.toast-text { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.toast-icon { width: 26px; height: 26px; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; background: var(--accent-soft); color: var(--accent); }
.toast.success { border-color: rgba(22, 101, 52, 0.35); } .toast.success .toast-icon { background: var(--success-subtle); color: var(--success); }
.toast.error { border-color: rgba(153, 27, 27, 0.4); } .toast.error .toast-icon { background: var(--error-subtle); color: var(--error); }
.toast-close { width: 24px; height: 24px; border-radius: 6px; display: inline-flex; align-items: center; justify-content: center; color: var(--fg-3); flex-shrink: 0; }
.toast-close:hover { background: var(--hover); color: var(--fg); }
@keyframes pop { from { opacity: 0; transform: scale(.98) translateY(-2px); } to { opacity: 1; transform: none; } }
@keyframes toast-in { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

/* ---------- Pager, progress, dropzone, misc ---------- */
.pager { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 16px 2px 0; font-size: 13px; color: var(--fg-3); flex-wrap: wrap; }
.panel.flush > .pager { padding: 12px 20px; border-top: 1px solid var(--border-subtle); }
.pager-btn { display: inline-flex; align-items: center; gap: 4px; height: 32px; padding: 0 10px; border: 1px solid var(--border-medium); border-radius: var(--radius-md); font-size: 13px; color: var(--fg); background: var(--bg-surface-0); }
.pager-btn:hover:not(:disabled) { background: var(--hover); }
.pager-btn:disabled { opacity: .4; }
.progress { height: 6px; border-radius: 6px; background: var(--bg-surface-3); overflow: hidden; }
.progress > span { display: block; height: 100%; background: var(--accent); border-radius: 6px; transition: width .4s ease; }
.progress.ok > span { background: var(--success); }
.progress.warn > span { background: var(--warning); }
.progress.bad > span { background: var(--error); }
.progress.ind > span { width: 35% !important; animation: indet 1.3s ease-in-out infinite; }
@keyframes indet { 0% { margin-left: -35%; } 100% { margin-left: 100%; } }
.dropzone { border: 1.5px dashed var(--border-medium); border-radius: var(--radius-xl); padding: 40px 20px; text-align: center; color: var(--fg-3); cursor: pointer; transition: background .12s, border-color .12s; }
.dropzone:hover, .dropzone.dragover { background: var(--accent-soft); border-color: var(--accent); }
.dropzone .tile { margin: 0 auto 14px; }
.dots { display: inline-flex; gap: 4px; align-items: center; }
.dots i { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); animation: bounce 1s ease-in-out infinite; }
.dots i:nth-child(2) { animation-delay: .15s; } .dots i:nth-child(3) { animation-delay: .3s; }
@keyframes bounce { 0%, 80%, 100% { transform: translateY(0); opacity: .5; } 40% { transform: translateY(-5px); opacity: 1; } }
.loader { display: flex; align-items: center; justify-content: center; gap: 10px; padding: 28px 12px; color: var(--fg-3); font-size: 13.5px; }
.live-dot { position: relative; display: inline-flex; width: 10px; height: 10px; align-items: center; justify-content: center; }
.live-dot::before { content: ""; width: 8px; height: 8px; border-radius: 50%; background: var(--success); }
.live-dot::after { content: ""; position: absolute; inset: -3px; border-radius: 50%; border: 1.5px solid var(--success); animation: pulse 2s cubic-bezier(0.2, 0.8, 0.2, 1) infinite; }
.live-dot.off::before { background: var(--error); } .live-dot.off::after { display: none; }
@keyframes pulse { 0% { transform: scale(0.8); opacity: .9; } 100% { transform: scale(2.1); opacity: 0; } }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: .001ms !important; transition-duration: .001ms !important; } }
@media (max-width: 640px) { .btn, .kdd-trigger, .input { min-height: 40px; } .btn.sm { min-height: 34px; } .modal-card { padding: 20px; } .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } .hide-sm { display: none !important; } }

/* ---------- Dashboard ---------- */
.kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 16px; }
.kpi-spark { width: 100%; height: 34px; display: block; margin-top: 4px; }
.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 22px 0 12px; }
.toolbar .cluster { gap: 10px; }
.toolbar .search { width: 230px; }
@media (max-width: 640px) { .toolbar .search { width: 100%; max-width: none; } .toolbar .cluster { width: 100%; } .toolbar .kdd { flex: 1; } }
.bulk { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 10px 14px; border: 1px solid var(--accent); background: var(--accent-soft); border-radius: var(--radius-lg); margin-bottom: 12px; flex-wrap: wrap; }
.job { padding: 14px 20px; border-bottom: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 10px; }
.job:last-child { border-bottom: 0; }
.job.selected { background: var(--accent-soft); }
.job-top { display: flex; align-items: flex-start; gap: 12px; }
.job-top > input[type="checkbox"] { margin-top: 11px; }
.job-info { flex: 1; min-width: 0; }
.job-name { font-size: 14.5px; font-weight: 500; overflow-wrap: anywhere; line-height: 1.35; }
.job-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 12px; margin-top: 5px; font-size: 12.5px; color: var(--fg-3); }
.job-meta .mono { font-size: 12px; }
.job-note { font-size: 12.5px; color: var(--fg-3); margin-top: 4px; }
.job-note.warn { color: var(--warning); } .job-note.error { color: var(--error); }
.job-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.job-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--fg-3); font-family: var(--font-mono); flex-wrap: wrap; }
.sr-item { padding: 12px 14px; border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); display: flex; flex-direction: column; gap: 8px; background: var(--bg-surface-0); }
.sr-title { font-size: 14px; font-weight: 500; overflow-wrap: anywhere; line-height: 1.35; }
.sr-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.sr-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); }
.sr-field { display: flex; flex-direction: column; gap: 6px; }
.sr-field > label { font-size: 13px; font-weight: 500; }
.sr-filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.sr-custom { padding: 12px; border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); background: var(--bg-surface-1); display: flex; flex-direction: column; gap: 10px; }
.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 9px 0; border-bottom: 1px solid var(--border-subtle); font-size: 13.5px; }
.insp-row:last-child { border-bottom: 0; }
.insp-row > span:first-child { color: var(--fg-3); flex-shrink: 0; }
.insp-row > :last-child { text-align: right; min-width: 0; overflow-wrap: anywhere; }
.insp-file { display: flex; align-items: center; gap: 10px; padding: 8px 0; border-bottom: 1px solid var(--border-subtle); font-size: 13px; }
.insp-file:last-child { border-bottom: 0; }
.insp-file .nm { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.insp-file .sz { color: var(--fg-3); font-family: var(--font-mono); font-size: 12px; flex-shrink: 0; }
.kv { display: grid; grid-template-columns: 1fr; gap: 0; }
.hash { font-family: var(--font-mono); font-size: 11.5px; word-break: break-all; background: var(--bg-surface-1); border: 1px solid var(--border-subtle); padding: 8px 10px; border-radius: var(--radius-md); }

/* ---------- Home ---------- */
.ws-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.ws-card { display: grid; grid-template-columns: 40px minmax(0, 1fr) auto; gap: 14px; align-items: start; padding: 16px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); transition: border-color .12s, background .12s; }
a.ws-card:hover { border-color: var(--border-medium); background: var(--hover); }
.ws-title { font-size: 15px; font-weight: 500; }
.ws-desc { margin-top: 4px; font-size: 13px; color: var(--fg-3); }
.ws-go { color: var(--fg-3); align-self: center; display: inline-flex; }
.features-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.feature-card { display: flex; flex-direction: column; gap: 8px; padding: 16px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); }
.feature-title { font-size: 14px; font-weight: 500; }
.feature-desc { font-size: 13px; color: var(--fg-3); line-height: 1.5; }
.faq { display: flex; flex-direction: column; gap: 8px; }
.faq details { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 0 16px; }
.faq summary { cursor: pointer; padding: 14px 0; font-size: 14.5px; font-weight: 500; list-style: none; display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.faq summary::-webkit-details-marker { display: none; }
.faq summary svg { color: var(--fg-3); transition: transform .15s; }
.faq details[open] summary svg { transform: rotate(180deg); }
.faq p { padding: 0 0 14px; font-size: 14px; color: var(--fg-3); line-height: 1.6; }
.sec-head { margin: 44px 0 16px; }
.sec-title { font-family: var(--font-serif); font-size: clamp(22px, 3vw, 28px); font-weight: 400; letter-spacing: -0.015em; }
.sec-sub { margin-top: 6px; color: var(--fg-3); max-width: 60ch; font-size: 15px; }
@media (max-width: 900px) { .ws-grid, .features-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 580px) { .ws-grid, .features-grid { grid-template-columns: 1fr; } }

/* ---------- Settings ---------- */
.set-bar { position: sticky; bottom: 16px; z-index: 50; display: none; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 14px 12px 18px; margin-top: 20px; background: var(--bg-surface-0); border: 1px solid var(--border-medium); border-radius: var(--radius-xl); box-shadow: var(--shadow-lg); }
.set-bar.show { display: flex; animation: toast-in .18s ease-out; }
body.mode-standard .adv-only { display: none !important; }
.set-match-none { display: none; }
.fp-list { border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; max-height: 300px; overflow-y: auto; }
.fp-item { display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-bottom: 1px solid var(--border-subtle); font-size: 14px; cursor: pointer; }
.fp-item:last-child { border-bottom: 0; }
.fp-item:hover { background: var(--hover); }
.fp-item svg { color: var(--accent); }
.rule-row { display: grid; grid-template-columns: 1fr 180px auto; gap: 8px; align-items: center; }
@media (max-width: 640px) { .rule-row { grid-template-columns: 1fr; } }

/* ---------- Upload ---------- */
.up-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 16px; align-items: start; }
.up-grid > .panel { margin: 0; }
@media (max-width: 900px) { .up-grid { grid-template-columns: 1fr; } }
.up-file { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border: 1px solid var(--border-subtle); border-radius: var(--radius-md); font-size: 13px; background: var(--bg-surface-1); }
.up-file .nm { flex: 1; min-width: 0; overflow-wrap: anywhere; }
.up-file .sz { color: var(--fg-3); font-family: var(--font-mono); font-size: 12px; }
.result-card { border: 1px solid var(--success); background: var(--success-subtle); border-radius: var(--radius-lg); padding: 14px 16px; display: flex; flex-direction: column; gap: 10px; }

/* ---------- Docs kit (help, privacy, terms) ---------- */
:root {
  --t-clay: #b4553a; --t-clay-bg: rgba(198, 97, 63, 0.13);
  --t-olive: #5b6f43; --t-olive-bg: rgba(120, 140, 93, 0.18);
  --t-sky: #3b73a3; --t-sky-bg: rgba(106, 155, 204, 0.18);
  --t-kraft: #8f6234; --t-kraft-bg: rgba(212, 162, 127, 0.26);
  --t-fig: #7a4768; --t-fig-bg: rgba(150, 90, 130, 0.14);
  --t-cactus: #2f7260; --t-cactus-bg: rgba(61, 122, 106, 0.15);
  --t-slate: #4f4e49; --t-slate-bg: rgba(85, 84, 79, 0.12);
}
html.dark {
  --t-clay: #e8957a; --t-clay-bg: rgba(217, 119, 87, 0.18);
  --t-olive: #a9bf8b; --t-olive-bg: rgba(120, 140, 93, 0.24);
  --t-sky: #8fbbe3; --t-sky-bg: rgba(106, 155, 204, 0.22);
  --t-kraft: #e6bc98; --t-kraft-bg: rgba(212, 162, 127, 0.2);
  --t-fig: #cfa3c1; --t-fig-bg: rgba(150, 90, 130, 0.26);
  --t-cactus: #82c9b5; --t-cactus-bg: rgba(61, 122, 106, 0.28);
  --t-slate: #c9c7bd; --t-slate-bg: rgba(222, 220, 209, 0.1);
}
[data-tint="clay"] { --t: var(--t-clay); --tb: var(--t-clay-bg); }
[data-tint="olive"] { --t: var(--t-olive); --tb: var(--t-olive-bg); }
[data-tint="sky"] { --t: var(--t-sky); --tb: var(--t-sky-bg); }
[data-tint="kraft"] { --t: var(--t-kraft); --tb: var(--t-kraft-bg); }
[data-tint="fig"] { --t: var(--t-fig); --tb: var(--t-fig-bg); }
[data-tint="cactus"] { --t: var(--t-cactus); --tb: var(--t-cactus-bg); }
[data-tint="slate"] { --t: var(--t-slate); --tb: var(--t-slate-bg); }
.docs-page { max-width: 1120px; }
.docs-hero { padding: 4px 0 30px; }
.docs-title { font-family: var(--font-serif); font-weight: 400; font-size: clamp(34px, 5vw, 52px); line-height: 1.08; letter-spacing: -0.026em; text-wrap: balance; max-width: 18ch; }
.docs-lede { margin-top: 16px; max-width: 60ch; font-size: clamp(16px, 1.6vw, 18px); line-height: 1.62; color: var(--fg-2); }
.docs-search { position: relative; margin-top: 24px; max-width: 520px; }
.docs-search svg { position: absolute; left: 16px; top: 50%; transform: translateY(-50%); color: var(--fg-3); pointer-events: none; }
.docs-search input { width: 100%; height: 50px; padding: 0 16px 0 46px; font-size: 16px; border-radius: 15px; border: 1px solid var(--border-medium); background: var(--bg-surface-0); color: var(--fg); transition: border-color .15s, box-shadow .15s; }
.docs-search input::placeholder { color: var(--fg-3); }
.docs-search input:focus { border-color: var(--accent); box-shadow: 0 0 0 4px var(--accent-soft); outline: none; }
.docs-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 900px) { .docs-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 580px) { .docs-cards { grid-template-columns: 1fr; } }
.docs-card { display: flex; flex-direction: column; gap: 10px; padding: 18px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); transition: border-color .15s, transform .15s; text-align: left; cursor: pointer; }
.docs-card:hover { border-color: var(--border-medium); transform: translateY(-2px); }
.docs-card h3 { font-size: 15.5px; font-weight: 500; }
.docs-card p { font-size: 13.5px; color: var(--fg-3); line-height: 1.5; }
.docs-layout { display: grid; grid-template-columns: 220px minmax(0, 1fr); gap: 40px; align-items: start; }
@media (max-width: 900px) { .docs-layout { grid-template-columns: 1fr; gap: 20px; } }
.toc { position: sticky; top: 76px; display: flex; flex-direction: column; gap: 2px; font-size: 13.5px; }
.toc-title { font-size: 12px; color: var(--fg-3); padding: 0 10px 8px; }
.toc a { padding: 7px 10px; border-radius: var(--radius-md); color: var(--fg-3); border-left: 2px solid transparent; }
.toc a:hover { color: var(--fg); background: var(--hover); }
.toc a.on { color: var(--fg); background: var(--active); border-left-color: var(--accent); font-weight: 500; }
@media (max-width: 900px) { .toc { position: static; flex-direction: row; flex-wrap: wrap; gap: 6px; } .toc-title { display: none; } .toc a { border: 1px solid var(--border-medium); border-radius: var(--radius-full); padding: 5px 12px; } }
.doc { min-width: 0; max-width: 74ch; }
.doc section { scroll-margin-top: 84px; padding-bottom: 8px; }
.doc section + section { margin-top: 38px; }
.doc h2 { font-family: var(--font-serif); font-size: 26px; font-weight: 400; letter-spacing: -0.015em; margin-bottom: 12px; }
.doc h3 { font-size: 16px; font-weight: 600; margin: 22px 0 6px; }
.doc p { font-size: 15.5px; line-height: 1.72; color: var(--fg-2); }
.doc section > * + * { margin-top: 12px; }
.doc section > h2 + * { margin-top: 0; }
.doc section > h3 { margin-top: 22px; }
.doc section > h3 + * { margin-top: 6px; }
.doc p + p, .doc p + ul, .doc ul + p, .doc p + .doc-code, .doc p + .doc-callout, .doc ul + .doc-callout { margin-top: 12px; }
.doc ul, .doc ol { padding-left: 22px; display: flex; flex-direction: column; gap: 8px; font-size: 15.5px; line-height: 1.65; color: var(--fg-2); }
.doc a { color: var(--fg); text-decoration: underline; text-decoration-color: var(--accent); text-underline-offset: 3px; }
.doc a:hover { color: var(--accent); }
.doc strong { color: var(--fg); font-weight: 600; }
.doc code { font-family: var(--font-mono); font-size: 13.5px; background: var(--bg-surface-2); padding: 2px 6px; border-radius: var(--radius-sm); overflow-wrap: anywhere; }
.doc-meta { display: flex; align-items: center; flex-wrap: wrap; gap: 8px 14px; font-size: 13px; color: var(--fg-3); margin-top: 16px; }
.doc-facts { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 12px; margin: 8px 0 34px; }
.doc-fact { display: flex; flex-direction: column; gap: 8px; padding: 16px; border-radius: var(--radius-xl); background: var(--bg-surface-0); border: 1px solid var(--border-subtle); }
.doc-fact h3 { font-size: 14.5px; font-weight: 600; margin: 0; }
.doc-fact p { font-size: 13.5px; line-height: 1.5; color: var(--fg-3); }
.doc-code { border-radius: var(--radius-lg); background: #141413; border: 1px solid rgba(250,249,245,0.1); overflow: hidden; color: #faf9f5; }
.doc-code-head { display: flex; align-items: center; justify-content: space-between; padding: 6px 8px 6px 14px; border-bottom: 1px solid rgba(250,249,245,0.08); font-family: var(--font-mono); font-size: 12px; color: #9c9a92; }
.doc-code .btn { background: rgba(250,249,245,0.08); border-color: rgba(250,249,245,0.16); color: #faf9f5; }
.doc-code .btn:hover { background: rgba(250,249,245,0.16); }
.doc-code pre { padding: 14px 16px; font-size: 13px; line-height: 1.65; overflow-x: auto; white-space: pre; color: #e9e7de; }
.doc-callout { display: flex; gap: 12px; padding: 14px 16px; border-radius: var(--radius-lg); background: var(--tb, var(--bg-surface-2)); border: 1px solid var(--border-subtle); }
.doc-callout svg { color: var(--t, var(--accent)); margin-top: 2px; }
.doc-callout-title { font-size: 14px; font-weight: 600; color: var(--fg); }
.doc-callout-text { font-size: 14px; line-height: 1.6; color: var(--fg-2); margin-top: 2px; }
.doc table { margin-top: 12px; border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; display: block; overflow-x: auto; }
.doc-steps { counter-reset: st; list-style: none !important; padding-left: 0 !important; gap: 14px !important; }
.doc-steps li { counter-increment: st; position: relative; padding-left: 44px; min-height: 30px; }
.doc-steps li::before { content: counter(st); position: absolute; left: 0; top: 0; width: 30px; height: 30px; border-radius: 10px; background: var(--accent-soft); color: var(--accent); font-weight: 600; font-size: 14px; display: flex; align-items: center; justify-content: center; }
.doc-end { margin-top: 44px; padding: 22px; border-radius: var(--radius-xl); background: var(--bg-surface-0); border: 1px solid var(--border-subtle); display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.doc-end h3 { font-family: var(--font-serif); font-size: 20px; font-weight: 400; margin: 0; }
.doc-end p { font-size: 14px; color: var(--fg-3); margin-top: 4px; }
.legal-tabs { margin-bottom: 22px; }
.nf { min-height: 60vh; display: flex; align-items: center; justify-content: center; text-align: center; flex-direction: column; gap: 14px; }
.nf .code { font-family: var(--font-serif); font-size: 72px; color: var(--accent); line-height: 1; }
"""
