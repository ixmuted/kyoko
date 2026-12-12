"""Krix design system stylesheets (base tokens, hub, and pages)."""

BASE_CSS = """
/* Krix design system: a warm, quiet interface modelled on the Claude web app.
   One stylesheet, system fonts, flat hairline surfaces, motion limited to state changes. */
:root,
[data-theme="light"] {
  --font-sans: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-serif: ui-serif, "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, Cambria, "Times New Roman", serif;
  --font-mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;

  --bg: #faf9f5;
  --bg-side: #f5f4ed;
  --fg: #141413;
  --fg-2: #3d3d3a;
  --fg-3: #73726c;
  --surface-0: #ffffff;
  --surface-1: #faf9f5;
  --surface-2: #f0eee6;
  --surface-3: #e8e6dc;
  --bg-surface-0: #ffffff;
  --bg-surface-1: #faf9f5;
  --bg-surface-2: #f0eee6;
  --bg-surface-3: #e8e6dc;
  --hover: rgba(31, 30, 29, 0.05);
  --active: rgba(31, 30, 29, 0.08);
  --border-subtle: rgba(31, 30, 29, 0.1);
  --border-medium: rgba(31, 30, 29, 0.18);
  --border-strong: rgba(31, 30, 29, 0.28);
  --border-focus: #c6613f;

  --accent: #c6613f;
  --accent-hover: #b4553a;
  --accent-fg: #ffffff;
  --accent-soft: rgba(198, 97, 63, 0.1);
  --accent-tint: rgba(198, 97, 63, 0.1);
  --accent-border: rgba(198, 97, 63, 0.35);

  --success: #166534;
  --success-subtle: rgba(22, 101, 52, 0.14);
  --success-tint: rgba(22, 101, 52, 0.12);
  --warn: #9a6a12;
  --warning: #9a6a12;
  --warning-subtle: rgba(154, 106, 18, 0.12);
  --warn-tint: rgba(154, 106, 18, 0.12);
  --error: #991b1b;
  --error-subtle: rgba(153, 27, 27, 0.14);
  --error-tint: rgba(153, 27, 27, 0.12);
  --info: #2563eb;
  --info-tint: rgba(37, 99, 235, 0.1);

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

  --t-clay: #b4553a; --t-clay-bg: rgba(198, 97, 63, 0.13);
  --t-olive: #5b6f43; --t-olive-bg: rgba(120, 140, 93, 0.18);
  --t-sky: #3b73a3; --t-sky-bg: rgba(106, 155, 204, 0.18);
  --t-kraft: #8f6234; --t-kraft-bg: rgba(212, 162, 127, 0.26);
  --t-fig: #7a4768; --t-fig-bg: rgba(150, 90, 130, 0.14);
  --t-cactus: #2f7260; --t-cactus-bg: rgba(61, 122, 106, 0.15);
  --t-slate: #4f4e49; --t-slate-bg: rgba(85, 84, 79, 0.12);

  --z-sticky: 100;
  --z-dropdown: 200;
  --z-drawer: 600;
  --z-modal: 620;
  --z-toast: 700;
  color-scheme: light;
}

html.dark,
[data-theme="dark"] {
  --bg: #262624;
  --bg-side: #1f1e1d;
  --fg: #faf9f5;
  --fg-2: #dedcd1;
  --fg-3: #9c9a92;
  --surface-0: #30302e;
  --surface-1: #2b2b29;
  --surface-2: #3a3938;
  --surface-3: #454443;
  --bg-surface-0: #30302e;
  --bg-surface-1: #2b2b29;
  --bg-surface-2: #3a3938;
  --bg-surface-3: #454443;
  --hover: rgba(250, 249, 245, 0.05);
  --active: rgba(250, 249, 245, 0.09);
  --border-subtle: rgba(222, 220, 209, 0.1);
  --border-medium: rgba(222, 220, 209, 0.2);
  --border-strong: rgba(222, 220, 209, 0.3);
  --border-focus: #d97757;

  --accent: #d97757;
  --accent-hover: #e58a6b;
  --accent-fg: #1f1e1d;
  --accent-soft: rgba(217, 119, 87, 0.14);
  --accent-tint: rgba(217, 119, 87, 0.14);
  --accent-border: rgba(217, 119, 87, 0.4);

  --success: #4ade80;
  --success-subtle: rgba(22, 101, 52, 0.3);
  --success-tint: rgba(22, 101, 52, 0.28);
  --warn: #d8a64a;
  --warning: #d8a64a;
  --warning-subtle: rgba(216, 166, 74, 0.14);
  --warn-tint: rgba(216, 166, 74, 0.14);
  --error: #f87171;
  --error-subtle: rgba(153, 27, 27, 0.32);
  --error-tint: rgba(153, 27, 27, 0.3);
  --info: #60a5fa;
  --info-tint: rgba(96, 165, 250, 0.15);

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.3);
  --shadow-md: 0 4px 20px rgba(0, 0, 0, 0.25);
  --shadow-lg: 0 8px 32px rgba(0, 0, 0, 0.4);
  --shadow-popover: 0 4px 24px rgba(0, 0, 0, 0.4), 0 0 0 1px rgba(222, 220, 209, 0.12);
  --scrim: rgba(0, 0, 0, 0.55);

  --t-clay: #e3967a; --t-clay-bg: rgba(217, 119, 87, 0.2);
  --t-olive: #a5b88b; --t-olive-bg: rgba(120, 140, 93, 0.24);
  --t-sky: #8ebae0; --t-sky-bg: rgba(106, 155, 204, 0.24);
  --t-kraft: #e2b898; --t-kraft-bg: rgba(212, 162, 127, 0.22);
  --t-fig: #d09abc; --t-fig-bg: rgba(168, 108, 148, 0.24);
  --t-cactus: #7ac0ac; --t-cactus-bg: rgba(61, 122, 106, 0.26);
  --t-slate: #b5b3aa; --t-slate-bg: rgba(160, 158, 150, 0.2);
  color-scheme: dark;
}

/* App surface (workspace pages: hub, upload, history, settings) — exact Krix split */
body.surface-app { --bg: #fcfbf8; --bg-side: #f4f3ee; }
html.dark body.surface-app {
  --bg: #191919;
  --bg-side: #141414;
  --surface-0: #232323;
  --surface-1: #1d1d1d;
  --surface-2: #2e2e2e;
  --surface-3: #3a3a3a;
  --bg-surface-0: #232323;
  --bg-surface-1: #1d1d1d;
  --bg-surface-2: #2e2e2e;
  --bg-surface-3: #3a3a3a;
  --border-subtle: rgba(255, 255, 255, 0.08);
  --border-medium: rgba(255, 255, 255, 0.16);
  --hover: rgba(255, 255, 255, 0.05);
  --active: rgba(255, 255, 255, 0.09);
}
html.dark:has(body.surface-app) { background: #191919; }
html:has(body.surface-app):not(.dark) { background: #fcfbf8; }

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
html {
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.5;
  background: var(--bg);
  color: var(--fg);
  -webkit-font-smoothing: antialiased;
  -webkit-text-size-adjust: 100%;
  scroll-behavior: smooth;
  overflow-x: clip;
}
body {
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--bg);
  color: var(--fg);
  overflow-x: clip;
  width: 100%;
  display: flex;
  flex-direction: column;
}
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
input:focus-visible, textarea:focus-visible, select:focus-visible { outline: none; }
[hidden] { display: none !important; }
.text-muted, .muted { color: var(--fg-3); }
.mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
* { scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }
html.scroll-locked, html.scroll-locked body { overflow: hidden !important; touch-action: none; overscroll-behavior: none; }

.ico { width: 16px; height: 16px; flex-shrink: 0; display: inline-block; vertical-align: -2px; }
.ico-sm { width: 14px; height: 14px; flex-shrink: 0; display: inline-block; vertical-align: -2px; }
.ico-lg { width: 20px; height: 20px; flex-shrink: 0; display: inline-block; }

/* ---------- Topbar & Floating Sidebar (exact Krix shell) ---------- */
.topbar {
  position: fixed;
  top: 0; left: 0; right: 0;
  z-index: var(--z-sticky);
  height: 56px;
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  align-items: center;
  padding: 0 16px;
  background: var(--bg);
  border-bottom: 1px solid var(--border-subtle);
}
@media (min-width: 1025px) {
  .topbar { height: 64px; padding: 0 20px; }
}
.tb-left { display: flex; align-items: center; gap: 6px; justify-self: start; }
.tb-center { justify-self: center; }
.tb-right { display: flex; align-items: center; gap: 8px; justify-self: end; }
.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-serif);
  font-size: 21px;
  font-weight: 400;
  letter-spacing: -0.015em;
  color: var(--fg);
}
.brand-avatar { width: 25px; height: 25px; border-radius: 7px; object-fit: cover; flex-shrink: 0; }
@media (min-width: 1025px) {
  .brand { font-size: 24px; gap: 11px; }
  .brand-avatar { width: 28px; height: 28px; }
}
.icon-btn {
  width: 36px; height: 36px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: var(--radius-md);
  color: var(--fg-3);
  flex-shrink: 0;
  transition: background-color .12s ease, color .12s ease;
}
.icon-btn:hover { background: var(--hover); color: var(--fg); }
.icon-btn.sm { width: 30px; height: 30px; }
.topbar-menu-btn .icon-menu { display: inline-flex; }
.topbar-menu-btn .icon-close { display: none; }
.nav-open .topbar-menu-btn .icon-menu { display: none; }
.nav-open .topbar-menu-btn .icon-close { display: inline-flex; }

.krix-sidebar {
  position: fixed;
  top: 62px; left: 16px;
  width: min(268px, calc(100vw - 32px));
  max-height: calc(100dvh - 80px);
  background: var(--bg-side);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  box-shadow: var(--shadow-lg);
  display: flex;
  flex-direction: column;
  z-index: calc(var(--z-sticky) + 2);
  opacity: 0;
  transform: translateY(-6px) scale(0.98);
  pointer-events: none;
  transition: opacity .15s ease, transform .15s ease;
  overflow: hidden;
}
@media (min-width: 1025px) { .krix-sidebar { top: 70px; left: 20px; } }
.nav-open .krix-sidebar { opacity: 1; transform: none; pointer-events: auto; }
.krix-scrim {
  position: fixed; inset: 0;
  background: var(--scrim);
  z-index: calc(var(--z-sticky) - 1);
  opacity: 0; pointer-events: none;
  transition: opacity .16s ease;
}
.nav-open .krix-scrim { opacity: 1; pointer-events: auto; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; padding: 8px; overflow-y: auto; }
.sb-link {
  display: flex; align-items: center; justify-content: space-between;
  height: 38px; padding: 0 11px;
  border-radius: var(--radius-md);
  color: var(--fg-2); font-size: 14px; white-space: nowrap;
  transition: background-color .12s ease, color .12s ease;
}
.sb-link-l { display: inline-flex; align-items: center; gap: 10px; }
.sb-link svg { color: var(--fg-3); flex-shrink: 0; }
.sb-link:hover { background: var(--hover); color: var(--fg); }
.sb-link.active { background: var(--active); color: var(--fg); font-weight: 500; }
.sb-link.active svg { color: var(--fg); }

/* ---------- Page containers ---------- */
.main {
  flex: 1;
  min-width: 0;
  padding-top: 56px;
  display: flex;
  flex-direction: column;
}
@media (min-width: 1025px) { .main { padding-top: 64px; } }

.page {
  width: 100%;
  max-width: 780px;
  margin: 0 auto;
  padding: 36px 24px 40px;
  flex: 1;
}
.page.wide { max-width: 1120px; }
.page.narrow { max-width: 640px; }
@media (max-width: 860px) { .page { padding: 24px 16px 32px; } }

.page-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 24px;
}
.page-title {
  font-family: var(--font-serif);
  font-size: 32px;
  font-weight: 400;
  letter-spacing: -0.015em;
  line-height: 1.15;
}
.page-sub {
  margin-top: 6px;
  color: var(--fg-3);
  font-size: 15px;
  max-width: 62ch;
}
.page-actions { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
@media (max-width: 640px) { .page-title { font-size: 26px; } }

.page-foot {
  padding: 22px 24px 28px;
  text-align: center;
  font-size: 12.5px;
  color: var(--fg-3);
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px 20px;
}
.page-foot a:hover { color: var(--fg); text-decoration: underline; text-underline-offset: 3px; }

.stack { display: flex; flex-direction: column; gap: 16px; }
.cluster { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.grow { flex: 1; min-width: 0; }
.section-title { font-size: 13px; font-weight: 600; color: var(--fg-3); text-transform: uppercase; letter-spacing: 0.05em; margin: 28px 0 10px; }

/* ---------- Flat, quiet Krix surfaces ---------- */
.panel, .card {
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  padding: 20px;
}
.panel + .panel { margin-top: 16px; }
.panel.flush { padding: 0; overflow: hidden; }
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 14px;
}
.panel.flush > .panel-head {
  padding: 15px 20px;
  margin: 0;
  border-bottom: 1px solid var(--border-subtle);
}
.panel-title { font-size: 15.5px; font-weight: 500; color: var(--fg); }
.panel-sub { font-size: 13px; color: var(--fg-3); margin-top: 2px; }
.panel.danger { border-color: rgba(153, 27, 27, 0.32); }
html.dark .panel.danger { border-color: rgba(248, 113, 113, 0.3); }

/* Key-value Settings rows */
.rows > .row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 14px 0;
  border-bottom: 1px solid var(--border-subtle);
  flex-wrap: wrap;
}
.rows > .row:first-child { padding-top: 0; }
.rows > .row:last-child { border-bottom: 0; padding-bottom: 0; }
.row-info { flex: 1; min-width: 200px; }
.row-title { font-size: 14px; font-weight: 500; color: var(--fg); }
.row-desc { font-size: 13px; color: var(--fg-3); margin-top: 2px; line-height: 1.45; }
.row-title.danger { color: var(--error); }
.row-control { display: flex; align-items: center; gap: 8px; flex-shrink: 0; flex-wrap: wrap; }

/* Stats strip (flat, quiet) */
.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}
.stat {
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: 14px 16px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}
.stat-label { font-size: 12px; color: var(--fg-3); display: inline-flex; align-items: center; gap: 6px; }
.stat-value {
  font-family: var(--font-serif);
  font-size: 24px;
  line-height: 1.2;
  margin-top: 4px;
  color: var(--fg);
  font-variant-numeric: tabular-nums;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.stat-value.sm { font-family: var(--font-sans); font-size: 15px; font-weight: 500; margin-top: 6px; }
.stat-value.accent { color: var(--accent); }
.stat-value.ok { color: var(--success); }
.stat-value.bad { color: var(--error); }
.stat-sub { font-size: 12px; color: var(--fg-3); margin-top: 4px; font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.panel + .stats, .stats + .panel, .stats + .stats { margin-top: 16px; }
@media (max-width: 820px) { .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }

/* Hairline lists (exact Krix list) */
.list { display: flex; flex-direction: column; }
.list-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 13px 20px;
  border-bottom: 1px solid var(--border-subtle);
  min-width: 0;
  transition: background-color .12s ease;
}
.list-item:last-child { border-bottom: 0; }
.list-item.clickable { cursor: pointer; }
.list-item.clickable:hover { background: var(--hover); }
.list-main { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.list-name { font-size: 14px; font-weight: 500; color: var(--fg); overflow-wrap: anywhere; }
.list-meta { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; }
.empty { text-align: center; padding: 44px 20px; color: var(--fg-3); font-size: 14px; }
.empty-icon { width: 40px; height: 40px; margin: 0 auto 12px; border-radius: 12px; background: var(--bg-surface-2); color: var(--fg-3); display: flex; align-items: center; justify-content: center; }
.empty h3 { font-family: var(--font-serif); font-size: 19px; font-weight: 400; color: var(--fg); margin-bottom: 4px; }

/* ---------- Buttons ---------- */
.btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  height: 36px;
  padding: 0 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface-0);
  color: var(--fg);
  font-size: 14px;
  font-weight: 500;
  white-space: nowrap;
  cursor: pointer;
  transition: background-color .12s ease, border-color .12s ease, color .12s ease;
}
.btn:hover:not(:disabled) { background: var(--hover); }
.btn:active:not(:disabled) { background: var(--active); }
.btn:disabled { opacity: .5; }
.btn.primary { background: var(--fg); color: var(--bg); border-color: var(--fg); }
.btn.primary:hover:not(:disabled) { background: var(--fg-2); border-color: var(--fg-2); }
.btn.accent { background: var(--accent); color: var(--accent-fg); border-color: var(--accent); }
.btn.accent:hover:not(:disabled) { background: var(--accent-hover); border-color: var(--accent-hover); }
.btn.danger { color: var(--error); border-color: rgba(153, 27, 27, 0.35); background: transparent; }
html.dark .btn.danger { border-color: rgba(248, 113, 113, 0.35); }
.btn.danger:hover:not(:disabled) { background: var(--error-subtle); }
.btn.ghost { background: transparent; border-color: transparent; }
.btn.ghost:hover:not(:disabled) { background: var(--hover); }
.btn.secondary { background: transparent; border-color: var(--border-medium); }
.btn.sm { height: 30px; padding: 0 10px; font-size: 13px; }
.btn.icon { width: 32px; height: 32px; padding: 0; }
.btn.block { width: 100%; }
.btn.active-alt { background: var(--accent-soft); border-color: var(--accent-border); color: var(--accent); }
.danger-zone-btn { min-width: 164px; justify-content: center; flex-shrink: 0; }
@media (max-width: 640px) { .danger-zone-btn { width: 100%; } }

/* Badges */
.badge, .pill {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 9px;
  border-radius: var(--radius-full);
  background: var(--bg-surface-2);
  color: var(--fg-2);
  font-size: 12px; font-weight: 500; white-space: nowrap;
}
.badge.success { background: var(--success-subtle); color: var(--success); }
.badge.warn { background: var(--warning-subtle); color: var(--warning); }
.badge.bad { background: var(--error-subtle); color: var(--error); }
.badge.accent { background: var(--accent-soft); color: var(--accent); }

/* ---------- Inputs, Search & Switches ---------- */
.input, textarea.input {
  width: 100%; height: 36px; padding: 0 12px;
  background: var(--bg-surface-0);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  font-size: 14px; color: var(--fg);
  transition: border-color .12s ease, box-shadow .12s ease;
}
textarea.input { height: auto; padding: 10px 12px; line-height: 1.5; resize: vertical; font-family: var(--font-mono); font-size: 13px; }
.input:focus, textarea.input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.input.mono { font-family: var(--font-mono); font-size: 13px; }
.input::placeholder, textarea::placeholder { color: var(--fg-3); }
.input-sm { width: 112px; text-align: right; }
.input-md { width: 220px; }
.field { display: flex; flex-direction: column; gap: 6px; }
.field > label { font-size: 13px; font-weight: 500; color: var(--fg-2); }

.search {
  display: flex; align-items: center; gap: 8px;
  height: 36px; padding: 0 11px;
  background: var(--bg-surface-0);
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  color: var(--fg-3);
  min-width: 0; width: 100%; max-width: 300px;
  transition: border-color .12s ease, box-shadow .12s ease;
}
.search:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.search input { flex: 1; min-width: 0; border: 0; background: transparent; outline: none; font-size: 13.5px; color: var(--fg); height: 100%; }
.search.block { max-width: none; }

.krix-switch { position: relative; display: inline-block; width: 36px; height: 20px; flex-shrink: 0; }
.krix-switch input { position: absolute; opacity: 0; inset: 0; width: 100%; height: 100%; margin: 0; cursor: pointer; z-index: 1; }
.krix-slider { position: absolute; inset: 0; border-radius: 20px; background: var(--bg-surface-3); transition: background-color .15s ease; }
.krix-slider::before { content: ""; position: absolute; width: 16px; height: 16px; left: 2px; top: 2px; border-radius: 50%; background: #fff; box-shadow: 0 1px 2px rgba(0,0,0,.22); transition: transform .15s ease; }
.krix-switch input:checked + .krix-slider { background: var(--accent); }
.krix-switch input:checked + .krix-slider::before { transform: translateX(16px); }
.krix-switch input:focus-visible + .krix-slider { outline: 2px solid var(--accent); outline-offset: 2px; }
.krix-switch input:disabled + .krix-slider { opacity: .5; }

/* ---------- Tabs & Segmented Controls (exact Krix) ---------- */
.tabs, .theme-mode-control {
  display: inline-flex;
  gap: 2px;
  padding: 3px;
  background: var(--bg-surface-2);
  border-radius: var(--radius-lg);
}
.nav-pill, .theme-mode-button {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  height: 30px; padding: 0 12px;
  border-radius: var(--radius-md);
  font-size: 13px; font-weight: 500;
  color: var(--fg-3); white-space: nowrap;
  transition: background-color .12s ease, color .12s ease;
}
.nav-pill:hover, .theme-mode-button:hover { color: var(--fg); }
.nav-pill.active, .theme-mode-button.active {
  background: var(--bg-surface-0);
  color: var(--fg);
  box-shadow: var(--shadow-sm);
}
html.dark .nav-pill.active, html.dark .theme-mode-button.active { background: var(--bg-surface-3); }
.pill-count { font-size: 11px; font-family: var(--font-mono); opacity: 0.7; }

/* ---------- Composer (Krix elevated input surface) ---------- */
.composer {
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: 20px;
  box-shadow: var(--shadow-md);
  padding: 14px 16px;
  transition: border-color .14s ease, box-shadow .14s ease;
}
.composer:focus-within { border-color: var(--border-medium); }
.composer.dragover { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.composer-input {
  width: 100%;
  min-height: 60px;
  border: 0;
  background: transparent;
  resize: vertical;
  font-family: var(--font-mono);
  font-size: 13.5px;
  line-height: 1.55;
  color: var(--fg);
  padding: 2px 2px 6px;
}
.composer-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-top: 8px;
  padding-top: 10px;
  border-top: 1px solid var(--border-subtle);
  flex-wrap: wrap;
}
.composer-left, .composer-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

/* ---------- Custom Dropdowns & Kebab Menus (exact Krix) ---------- */
.krix-custom-dropdown { position: relative; display: inline-block; min-width: 148px; }
.krix-dropdown-trigger {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  width: 100%; height: 36px; padding: 0 10px 0 12px;
  border: 1px solid var(--border-medium);
  border-radius: var(--radius-md);
  background: var(--bg-surface-0); color: var(--fg);
  font-size: 13.5px; font-weight: 450; text-align: left;
  cursor: pointer;
  transition: border-color .14s ease, background-color .14s ease, box-shadow .14s ease;
}
.krix-dropdown-trigger:hover:not(:disabled) { border-color: var(--fg-3); background: var(--bg-surface-1); }
.krix-dropdown-trigger:focus-visible, .krix-custom-dropdown.open .krix-dropdown-trigger {
  outline: none; border-color: var(--border-focus); box-shadow: 0 0 0 3px var(--accent-soft);
}
.krix-dropdown-label { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.krix-dropdown-chevron { display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; color: var(--fg-3); transition: transform .16s ease, color .14s ease; }
.krix-custom-dropdown.open .krix-dropdown-chevron { transform: rotate(180deg); color: var(--fg); }
.krix-dropdown-popover {
  display: none;
  position: absolute; top: calc(100% + 6px); left: 0;
  min-width: 100%; max-width: min(320px, calc(100vw - 32px)); max-height: 280px;
  overflow-y: auto; padding: 5px;
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-popover);
  z-index: var(--z-dropdown);
  flex-direction: column; gap: 2px;
}
.krix-custom-dropdown.open .krix-dropdown-popover { display: flex; animation: pop .12s ease-out; }
.krix-custom-dropdown.align-right .krix-dropdown-popover { left: auto; right: 0; }
.krix-dropdown-option {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 7px 10px; border-radius: var(--radius-md);
  font-size: 13.5px; color: var(--fg-2); cursor: pointer; white-space: nowrap;
  transition: background-color .1s ease, color .1s ease;
}
.krix-dropdown-option:hover { background: var(--hover); color: var(--fg); }
.krix-dropdown-option.selected { background: var(--accent-soft); color: var(--fg); font-weight: 500; }
.krix-dropdown-option-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.krix-dropdown-check { opacity: 0; color: var(--accent); flex-shrink: 0; }
.krix-dropdown-option.selected .krix-dropdown-check { opacity: 1; }
.krix-dropdown-native { position: absolute; width: 1px; height: 1px; opacity: 0; pointer-events: none; }

.krix-dropdown { position: relative; display: inline-block; }
.krix-dropdown-menu {
  display: none; position: absolute; top: calc(100% + 4px); right: 0;
  min-width: 196px; padding: 5px;
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-popover);
  z-index: var(--z-dropdown);
  flex-direction: column; gap: 1px;
}
.krix-dropdown-menu.active { display: flex; animation: pop .12s ease-out; }
.krix-dropdown-item {
  display: flex; align-items: center; gap: 9px; width: 100%;
  padding: 8px 10px; border-radius: var(--radius-md);
  font-size: 13.5px; color: var(--fg); text-align: left; cursor: pointer;
}
.krix-dropdown-item svg { color: var(--fg-3); flex-shrink: 0; }
.krix-dropdown-item:hover { background: var(--hover); }
.krix-dropdown-item.danger, .krix-dropdown-item.danger svg { color: var(--error); }
.krix-dropdown-item.danger:hover { background: var(--error-subtle); }
.krix-dropdown-divider { height: 1px; background: var(--border-subtle); margin: 4px 2px; }

/* ---------- Modal, Drawer, Toast, Progress, Dropzone, Pager ---------- */
.modal-backdrop {
  display: none; position: fixed; inset: 0;
  background: var(--scrim);
  backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
  z-index: var(--z-modal);
  align-items: center; justify-content: center; padding: 16px;
}
.modal-backdrop.open { display: flex; }
.modal-card {
  width: 100%; max-width: 480px; max-height: calc(100dvh - 32px); overflow-y: auto;
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: 20px; padding: 24px;
  box-shadow: var(--shadow-lg);
  animation: pop .14s ease-out;
}
.modal-card.wide { max-width: 640px; }
.modal-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; }
.modal-title { font-family: var(--font-serif); font-size: 20px; font-weight: 400; }
.modal-text { margin-top: 6px; font-size: 14px; color: var(--fg-3); line-height: 1.5; }
.modal-body { margin: 16px 0; display: flex; flex-direction: column; gap: 12px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 18px; }

.drawer-backdrop {
  display: none; position: fixed; inset: 0;
  background: var(--scrim); z-index: calc(var(--z-drawer) - 1);
}
.drawer-backdrop.open { display: block; }
.drawer {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: min(500px, 100vw);
  background: var(--bg-surface-0);
  border-left: 1px solid var(--border-subtle);
  box-shadow: var(--shadow-lg);
  z-index: var(--z-drawer);
  transform: translateX(104%);
  transition: transform .2s ease;
  display: flex; flex-direction: column; padding: 0 20px;
}
.drawer.open { transform: none; }
.drawer-head {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 16px 0; border-bottom: 1px solid var(--border-subtle); flex-shrink: 0;
}
.drawer-body {
  flex: 1; min-height: 0; overflow-y: auto;
  padding: 16px 0 24px;
  display: flex; flex-direction: column; gap: 14px;
}

#krixToastContainer {
  position: fixed; left: 50%; bottom: 20px; transform: translateX(-50%);
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  z-index: var(--z-toast); pointer-events: none; max-width: calc(100vw - 32px);
}
.krix-toast {
  pointer-events: auto; display: flex; align-items: center; gap: 10px;
  min-width: 240px; max-width: min(420px, calc(100vw - 32px));
  padding: 10px 10px 10px 12px;
  background: var(--bg-surface-0); color: var(--fg);
  border: 1px solid var(--border-medium); border-radius: 14px;
  font-size: 13.5px; font-weight: 500; line-height: 1.4;
  box-shadow: var(--shadow-popover);
  animation: toast-in .16s ease-out;
  transition: opacity .15s ease, transform .15s ease;
}
.krix-toast.leaving { opacity: 0; transform: translateY(6px); }
.krix-toast-text { flex: 1; min-width: 0; }
.krix-toast-icon {
  width: 26px; height: 26px; border-radius: 8px;
  display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
  background: var(--accent-soft); color: var(--accent);
}
.krix-toast.success .krix-toast-icon { background: var(--success-subtle); color: var(--success); }
.krix-toast.error .krix-toast-icon { background: var(--error-subtle); color: var(--error); }
.krix-toast-close {
  width: 24px; height: 24px; border-radius: 6px;
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--fg-3); flex-shrink: 0;
}
.krix-toast-close:hover { background: var(--hover); color: var(--fg); }

.progress { width: 100%; height: 4px; border-radius: 999px; background: var(--bg-surface-3); overflow: hidden; }
.progress > span { display: block; height: 100%; background: var(--accent); border-radius: 999px; transition: width .25s ease; }
.progress > span.done { background: var(--success); }
.progress > span.paused { background: var(--fg-3); }
.progress > span.error { background: var(--error); }

.dropzone {
  border: 1.5px dashed var(--border-medium);
  border-radius: var(--radius-xl);
  padding: 36px 20px;
  text-align: center;
  color: var(--fg-3);
  cursor: pointer;
  transition: background-color .14s ease, border-color .14s ease;
}
.dropzone:hover, .dropzone.dragover { background: var(--accent-soft); border-color: var(--accent); }
.dropzone-icon {
  width: 44px; height: 44px; margin: 0 auto 12px;
  border-radius: 12px; background: var(--bg-surface-2); color: var(--accent);
  display: flex; align-items: center; justify-content: center;
}
.dropzone-title { font-size: 15px; font-weight: 500; color: var(--fg); }
.dropzone-sub { font-size: 13px; color: var(--fg-3); margin-top: 4px; }

.pager {
  display: flex; align-items: center; justify-content: space-between;
  gap: 12px; padding: 14px 20px;
  border-top: 1px solid var(--border-subtle);
  font-size: 13px; color: var(--fg-3); flex-wrap: wrap;
}
.pager-btn {
  display: inline-flex; align-items: center; gap: 4px;
  height: 32px; padding: 0 10px;
  border: 1px solid var(--border-medium); border-radius: var(--radius-md);
  font-size: 13px; color: var(--fg); background: var(--bg-surface-0);
}
.pager-btn:hover:not(:disabled) { background: var(--hover); }
.pager-btn:disabled { opacity: .4; }

kbd {
  font-size: 11px; padding: 2px 6px;
  background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-sm);
  color: var(--fg-2);
}

.codeblock { background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
.codeblock-head { display: flex; align-items: center; justify-content: space-between; padding: 8px 12px; font-size: 12px; color: var(--fg-3); border-bottom: 1px solid var(--border-subtle); font-family: var(--font-mono); }
.codeblock pre { padding: 14px; font-size: 12.5px; line-height: 1.6; overflow-x: auto; white-space: pre; }

/* Cookie banner (Anthropic dark card) */
.cookie-banner {
  display: none; position: fixed; right: 20px; bottom: 20px; z-index: var(--z-toast);
  width: min(360px, calc(100vw - 32px)); padding: 18px;
  background: #181715; color: #faf9f5;
  border: 1px solid rgba(250, 249, 245, 0.14); border-radius: var(--radius-xl);
  box-shadow: 0 12px 32px rgba(0, 0, 0, 0.4);
  flex-direction: column; gap: 10px;
}
.cookie-banner.show { display: flex; animation: toast-in .18s ease-out; }
.cookie-head { display: flex; align-items: center; justify-content: space-between; font-size: 14px; font-weight: 500; }
.cookie-icon { width: 24px; height: 24px; border-radius: 7px; background: rgba(217,119,87,0.18); color: #d97757; display: inline-flex; align-items: center; justify-content: center; }
.cookie-body { font-size: 12.5px; line-height: 1.5; color: #a09d96; }
.cookie-body code { color: #faf9f5; }
.cookie-foot { display: flex; justify-content: flex-end; gap: 8px; }
.cookie-foot .btn { background: #262523; color: #faf9f5; border-color: rgba(250,249,245,0.16); }
.cookie-foot .btn.primary { background: #faf9f5; color: #141413; border-color: #faf9f5; }

/* ---------- Krix Home Page ---------- */
.hm { display: flex; flex-direction: column; gap: 76px; padding-top: 8px; width: 100%; }
.hm-hero { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, .9fr); gap: 44px; align-items: center; padding-top: 20px; }
.hm-title { font-family: var(--font-serif); font-size: clamp(32px, 5vw, 54px); line-height: 1.08; letter-spacing: -0.025em; font-weight: 400; }
.hm-title strong { font-family: var(--font-sans); font-weight: 600; letter-spacing: -0.03em; }
.hm-lead { margin-top: 16px; max-width: 52ch; font-size: 16.5px; line-height: 1.6; color: var(--fg-3); }
.hm-endpoint { display: flex; align-items: center; gap: 10px; margin-top: 22px; max-width: 480px; padding: 7px 7px 7px 14px; background: var(--bg-surface-0); border: 1px solid var(--border-medium); border-radius: var(--radius-xl); }
.hm-endpoint code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13.5px; }
.hm-cta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
.hm-term { background: #1b1b1a; color: #e8e6dc; border-radius: 18px; overflow: hidden; box-shadow: var(--shadow-lg); border: 1px solid rgba(255,255,255,0.08); }
.hm-term-head { display: flex; align-items: center; gap: 12px; padding: 11px 16px; font: 500 12px var(--font-mono); color: #9c9a92; border-bottom: 1px solid rgba(255,255,255,0.08); }
.hm-dots { display: inline-flex; gap: 6px; }
.hm-dots span { width: 10px; height: 10px; border-radius: 50%; }
.hm-dots span:nth-child(1) { background: #ff5f56; }
.hm-dots span:nth-child(2) { background: #ffbd2e; }
.hm-dots span:nth-child(3) { background: #27c93f; }
.hm-term-body { padding: 20px; min-height: 200px; font: 13.5px/1.7 var(--font-mono); overflow-wrap: anywhere; }
.hm-dim { color: #8a8880; }
.hm-line { margin-top: 10px; }
.hm-prompt { color: #d97757; margin-right: 8px; }
.hm-cur { display: inline-block; width: 7px; height: 14px; margin-left: 3px; vertical-align: -2px; background: #d97757; animation: hm-blink 1s steps(2) infinite; }
.hm-out { margin-top: 6px; color: #9fd8a8; }
.hm-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 1px solid var(--border-subtle); border-bottom: 1px solid var(--border-subtle); }
.hm-stat { padding: 24px 20px; border-left: 1px solid var(--border-subtle); }
.hm-stat:first-child { border-left: 0; padding-left: 0; }
.hm-stat-n { font-family: var(--font-serif); font-size: clamp(30px, 4vw, 44px); letter-spacing: -0.02em; line-height: 1; }
.hm-stat-l { margin-top: 8px; font-size: 13.5px; color: var(--fg-3); }
.hm-sec-head { max-width: 62ch; margin-bottom: 24px; }
.hm-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); }
.hm-h2 { margin-top: 6px; font-family: var(--font-serif); font-size: clamp(26px, 3.4vw, 38px); font-weight: 400; line-height: 1.15; letter-spacing: -0.02em; }
.hm-sub { margin-top: 8px; font-size: 15.5px; line-height: 1.6; color: var(--fg-3); }
.hm-steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.hm-step { padding: 24px; background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: 18px; }
.hm-step-n { font-family: var(--font-serif); font-size: 34px; line-height: 1; color: var(--accent); }
.hm-step h3 { margin-top: 16px; font-size: 17px; }
.hm-step p { margin-top: 6px; font-size: 14px; line-height: 1.6; color: var(--fg-3); }
.hm-caps { display: flex; flex-direction: column; gap: 14px; }
.hm-cap { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 32px; align-items: center; padding: 30px; background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: 22px; }
.hm-cap:nth-child(even) .hm-cap-text { order: 2; }
.hm-cap h3 { margin: 10px 0 0; font-family: var(--font-serif); font-size: clamp(22px, 2.6vw, 28px); font-weight: 400; }
.hm-cap p { margin: 10px 0 18px; font-size: 14.5px; line-height: 1.65; color: var(--fg-3); }
.hm-specs { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: 14px; overflow: hidden; }
.hm-spec { display: flex; flex-direction: column; gap: 2px; padding: 14px 18px; border-top: 1px solid var(--border-subtle); }
.hm-spec:first-child { border-top: 0; }
.hm-spec span { font-size: 11.5px; letter-spacing: 0.04em; text-transform: uppercase; color: var(--fg-3); }
.hm-spec strong { font-size: 14px; font-weight: 500; }
.features-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.feature-card { display: flex; flex-direction: column; gap: 8px; padding: 18px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); }
.feature-icon { width: 34px; height: 34px; border-radius: 10px; background: var(--accent-soft); color: var(--accent); display: inline-flex; align-items: center; justify-content: center; }
.feature-title { font-size: 14.5px; font-weight: 500; color: var(--fg); }
.feature-desc { font-size: 13.5px; color: var(--fg-3); line-height: 1.5; }
.hm-secure { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr); gap: 44px; padding: 48px; background: var(--fg); color: var(--bg); border-radius: 26px; }
.hm-secure .hm-h2 { color: var(--bg); }
.hm-secure .hm-sub { color: var(--bg); opacity: 0.72; }
.hm-secure-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 24px 28px; align-content: start; }
.hm-secure-list > div { padding-top: 14px; border-top: 1px solid color-mix(in srgb, var(--bg) 20%, transparent); }
.hm-secure-list h3 { font-size: 15.5px; }
.hm-secure-list p { margin-top: 6px; font-size: 13.5px; line-height: 1.6; opacity: 0.74; }
.hm-faq { border-top: 1px solid var(--border-subtle); }
.hm-faq-item { border-bottom: 1px solid var(--border-subtle); }
.hm-faq-item summary { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 18px 0; font-size: 16px; cursor: pointer; list-style: none; }
.hm-faq-item summary::-webkit-details-marker { display: none; }
.hm-faq-item summary::after { content: "+"; font-size: 20px; color: var(--fg-3); transition: transform .2s ease, color .15s ease; }
.hm-faq-item[open] summary::after { transform: rotate(45deg); color: var(--accent); }
.hm-faq-item .hlp-details-body p { margin: 0; padding: 0 36px 18px 0; max-width: 72ch; font-size: 14.5px; line-height: 1.65; color: var(--fg-3); }
.hm-final { text-align: center; padding: 56px 24px; background: var(--bg-surface-2); border-radius: 24px; }
.hm-final .hm-sub { margin-left: auto; margin-right: auto; }
@media (max-width: 900px) {
  .hm { gap: 52px; }
  .hm-hero, .hm-cap, .hm-secure, .hm-steps { grid-template-columns: 1fr; }
  .hm-cap:nth-child(even) .hm-cap-text { order: 0; }
  .hm-cap { padding: 22px; }
  .hm-secure { padding: 28px 22px; }
  .hm-stats { grid-template-columns: repeat(2, 1fr); }
  .hm-stat:nth-child(3) { border-left: 0; padding-left: 0; }
  .hm-stat:nth-child(n+3) { border-top: 1px solid var(--border-subtle); }
  .features-grid { grid-template-columns: repeat(2, 1fr); }
}
@media (max-width: 580px) {
  .hm-secure-list, .features-grid { grid-template-columns: 1fr; }
}

/* ---------- Krix Docs / Help / Legal ---------- */
.docs-hero-split { display: flex; flex-direction: column; gap: 14px; padding: 10px 0 28px; border-bottom: 1px solid var(--border-subtle); }
.docs-eyebrow { display: inline-flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 600; letter-spacing: 0.07em; text-transform: uppercase; color: var(--accent); }
.docs-title { font-family: var(--font-serif); font-size: clamp(30px, 4.4vw, 44px); font-weight: 400; letter-spacing: -0.02em; line-height: 1.12; }
.docs-lede { font-size: 16px; line-height: 1.6; color: var(--fg-3); max-width: 62ch; }
.docs-search {
  display: flex; align-items: center; gap: 10px; height: 50px; padding: 0 14px;
  margin-top: 6px; max-width: 560px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium); border-radius: 14px;
  color: var(--fg-3);
}
.docs-search:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.docs-search input { flex: 1; border: 0; background: transparent; outline: none; font-size: 15px; color: var(--fg); height: 100%; }
.docs-transport {
  margin-top: 24px; padding: 24px;
  background: #1b1b1a; color: #faf9f5;
  border-radius: 20px; border: 1px solid rgba(255,255,255,0.08);
  display: flex; align-items: center; justify-content: space-between; gap: 20px; flex-wrap: wrap;
}
.docs-transport-label { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.08em; color: #d97757; font-weight: 600; }
.docs-transport-title { font-family: var(--font-serif); font-size: 22px; margin-top: 4px; color: #faf9f5; }
.docs-transport-url {
  display: inline-flex; align-items: center; gap: 10px;
  padding: 8px 10px 8px 14px; border-radius: 12px;
  background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12);
  font-family: var(--font-mono); font-size: 13.5px; color: #faf9f5;
}
.docs-transport .btn { background: #faf9f5; color: #141413; border-color: #faf9f5; height: 32px; font-size: 13px; }
.guide-feature {
  margin-top: 20px; padding: 20px 22px;
  background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: 18px;
  display: flex; align-items: flex-start; gap: 14px;
}
.guide-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; margin-top: 16px; }
@media (max-width: 720px) { .guide-list { grid-template-columns: 1fr; } }
.guide-card {
  display: flex; align-items: flex-start; gap: 14px;
  padding: 18px; background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle); border-radius: 16px;
}
.tile {
  width: 38px; height: 38px; flex: 0 0 38px; border-radius: 10px;
  background: var(--accent-soft); color: var(--accent);
  display: inline-flex; align-items: center; justify-content: center;
}
.tile.olive { background: var(--t-olive-bg); color: var(--t-olive); }
.tile.sky { background: var(--t-sky-bg); color: var(--t-sky); }
.tile.fig { background: var(--t-fig-bg); color: var(--t-fig); }
.tile.cactus { background: var(--t-cactus-bg); color: var(--t-cactus); }
.guide-card h3 { font-size: 15px; font-weight: 500; color: var(--fg); }
.guide-card p { font-size: 13.5px; color: var(--fg-3); margin-top: 4px; line-height: 1.55; }
.docs-policies { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-top: 24px; }
@media (max-width: 760px) { .docs-policies { grid-template-columns: 1fr; } }
.docs-policy-card {
  padding: 18px; background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle); border-radius: 16px;
  display: flex; flex-direction: column; gap: 6px;
  transition: border-color .12s ease, background-color .12s ease;
}
.docs-policy-card:hover { border-color: var(--border-medium); background: var(--hover); }
.docs-policy-card h3 { font-size: 15px; font-weight: 500; }
.docs-policy-card p { font-size: 13px; color: var(--fg-3); line-height: 1.5; }

/* Legal layout with sticky TOC */
.docs-layout { display: grid; grid-template-columns: 200px minmax(0, 1fr); gap: 40px; align-items: start; margin-top: 28px; }
@media (max-width: 820px) { .docs-layout { grid-template-columns: 1fr; gap: 20px; } .docs-toc { position: static; } }
.docs-toc { position: sticky; top: 84px; display: flex; flex-direction: column; gap: 4px; }
.docs-toc-label { font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em; color: var(--fg-3); padding: 0 10px 6px; }
.docs-toc a {
  padding: 6px 10px; border-radius: var(--radius-md);
  font-size: 13.5px; color: var(--fg-3);
  border-left: 2px solid transparent;
  transition: color .12s ease, background-color .12s ease, border-color .12s ease;
}
.docs-toc a:hover { color: var(--fg); background: var(--hover); }
.docs-toc a.active { color: var(--fg); font-weight: 500; border-left-color: var(--accent); background: var(--bg-surface-1); }
.legal-facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-top: 22px; }
@media (max-width: 720px) { .legal-facts { grid-template-columns: 1fr; } }
.legal-fact { padding: 14px 16px; background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); }
.legal-fact-k { font-size: 11.5px; text-transform: uppercase; letter-spacing: 0.05em; color: var(--fg-3); }
.legal-fact-v { font-size: 14px; font-weight: 500; color: var(--fg); margin-top: 4px; }
.legal-sec { padding: 24px 0; border-bottom: 1px solid var(--border-subtle); scroll-margin-top: 84px; }
.legal-sec:first-child { padding-top: 0; }
.legal-sec:last-child { border-bottom: 0; }
.legal-sec h2 { font-family: var(--font-serif); font-size: 22px; font-weight: 400; color: var(--fg); margin-bottom: 10px; }
.legal-sec p { font-size: 15px; line-height: 1.7; color: var(--fg-2); }
.legal-sec p + p { margin-top: 10px; }
.legal-sec ul { margin-top: 10px; padding-left: 20px; display: flex; flex-direction: column; gap: 6px; font-size: 14.5px; color: var(--fg-2); line-height: 1.6; }

@keyframes pop { from { opacity: 0; transform: scale(.98) translateY(-2px); } to { opacity: 1; transform: none; } }
@keyframes toast-in { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
@keyframes hm-blink { 50% { opacity: 0; } }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation-duration: .001ms !important; transition-duration: .001ms !important; }
}
"""


HUB_CSS = """
.offline-banner {
  display: none;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  margin-bottom: 16px;
  border-radius: var(--radius-lg);
  background: var(--error-subtle);
  border: 1px solid rgba(153, 27, 27, 0.3);
  color: var(--error);
  font-size: 13.5px;
  font-weight: 500;
}
.offline-banner.show { display: flex; }

/* Sparkline inside Download stat card */
.stat-spark { width: 100%; height: 28px; display: block; margin-top: 6px; }

/* Queue filter bar inside unified .panel.flush */
.queue-subhead {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  flex-wrap: wrap;
  padding: 12px 20px;
  background: var(--bg-surface-1);
  border-bottom: 1px solid var(--border-subtle);
}
.queue-filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; min-width: 240px; }
.queue-filters .search { flex: 1; min-width: 180px; max-width: 320px; }
.queue-global-actions { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }

.bulk-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  padding: 10px 20px;
  background: var(--accent-soft);
  border-bottom: 1px solid var(--accent-border);
  font-size: 13px;
}
.bulk-left, .bulk-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

/* Flat hairline transfer rows inside .panel.flush > .list */
.job-row {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 16px 20px;
  border-bottom: 1px solid var(--border-subtle);
  transition: background-color .12s ease;
}
.job-row:last-child { border-bottom: 0; }
.job-row:hover { background: var(--hover); }
.job-row.selected { background: var(--accent-soft); }
.job-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; }
.job-left { display: flex; align-items: flex-start; gap: 12px; min-width: 0; flex: 1; }
.job-check { width: 16px; height: 16px; margin-top: 3px; accent-color: var(--accent); cursor: pointer; flex-shrink: 0; }
.job-info { min-width: 0; flex: 1; }
.job-name { font-size: 14.5px; font-weight: 500; color: var(--fg); overflow-wrap: anywhere; line-height: 1.38; }
.job-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 5px; font-size: 12px; color: var(--fg-3); }
.save-path-hint { display: none; font-size: 11.5px; color: var(--fg-3); font-family: var(--font-mono); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
body[data-show-path="1"] .save-path-hint { display: block; }
body[data-density="compact"] .meta-extra { display: none; }
.job-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.job-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); font-family: var(--font-mono); }
.job-foot-l { display: flex; align-items: center; gap: 14px; flex-wrap: wrap; }

/* Empty state quick-start cards */
.empty-actions { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-top: 22px; text-align: left; }
@media (max-width: 780px) { .empty-actions { grid-template-columns: 1fr; } }
.quick-card {
  padding: 16px;
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  cursor: pointer;
  transition: border-color .12s ease, background-color .12s ease;
}
.quick-card:hover { border-color: var(--border-medium); background: var(--hover); }
.quick-card-ico { width: 32px; height: 32px; border-radius: 9px; background: var(--accent-soft); color: var(--accent); display: inline-flex; align-items: center; justify-content: center; margin-bottom: 10px; }
.quick-card h4 { font-size: 14px; font-weight: 500; color: var(--fg); }
.quick-card p { font-size: 12.5px; color: var(--fg-3); margin-top: 4px; line-height: 1.5; }

/* Search Torrents Drawer */
.search-drawer-badge {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 5px 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-medium);
  background: var(--bg-surface-1);
  font-family: var(--font-serif);
  font-size: 17px;
  font-weight: 400;
  color: var(--fg);
}
.s-controls { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.s-custom-box {
  display: flex;
  flex-direction: column;
  gap: 8px;
  padding: 12px;
  border-radius: var(--radius-lg);
  background: var(--bg-surface-1);
  border: 1px solid var(--border-subtle);
}
.s-item {
  padding: 12px 14px;
  border-radius: var(--radius-lg);
  border: 1px solid var(--border-subtle);
  background: var(--bg-surface-0);
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.s-title { font-size: 13.5px; font-weight: 500; color: var(--fg); overflow-wrap: anywhere; line-height: 1.4; }
.s-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.s-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); }

/* Inspector rows */
.insp-list { display: flex; flex-direction: column; border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; padding: 9px 12px; border-bottom: 1px solid var(--border-subtle); font-size: 13px; }
.insp-row:last-child { border-bottom: 0; }
.search-loader { display: flex; align-items: center; gap: 8px; padding: 14px; color: var(--fg-3); font-size: 13px; }

@media (max-width: 640px) {
  .job-top { flex-direction: column; }
  .job-actions { width: 100%; justify-content: flex-end; }
  .queue-subhead { padding: 12px 16px; }
  .job-row { padding: 14px 16px; }
}
"""


PAGES_CSS = """
.upload-file-chips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 12px; }
.file-chip {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 4px 10px; border-radius: var(--radius-md);
  background: var(--bg-surface-2); font-size: 12.5px; color: var(--fg-2);
}
.file-chip button { color: var(--fg-3); font-size: 14px; line-height: 1; }
.file-chip button:hover { color: var(--error); }

.hist-subhead {
  display: flex; align-items: center; justify-content: space-between;
  gap: 8px; flex-wrap: wrap; padding: 12px 20px;
  background: var(--bg-surface-1); border-bottom: 1px solid var(--border-subtle);
}
.hist-filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; }
.hist-filters .search { flex: 1; min-width: 180px; max-width: 300px; }

.sc-key {
  min-width: 88px; text-align: center; display: inline-flex; align-items: center; justify-content: center;
  height: 28px; padding: 0 10px; font-family: var(--font-mono); font-size: 12px;
  background: var(--bg-surface-2); border: 1px solid var(--border-subtle); border-radius: var(--radius-md);
  color: var(--fg);
}
.sc-key.recording { border-color: var(--accent); background: var(--accent-soft); color: var(--accent); }

.dir-list {
  display: flex; flex-direction: column; max-height: 290px; overflow-y: auto;
  border: 1px solid var(--border-subtle); border-radius: var(--radius-lg);
}
.dir-item {
  display: flex; align-items: center; gap: 10px; padding: 10px 14px;
  border-bottom: 1px solid var(--border-subtle); font-size: 13.5px; text-align: left;
  color: var(--fg); transition: background-color .1s ease;
}
.dir-item:last-child { border-bottom: 0; }
.dir-item:hover { background: var(--hover); }
.dir-item svg { color: var(--fg-3); }

.log-pre {
  max-height: 360px; overflow: auto; padding: 14px;
  background: var(--bg-surface-1); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); font-family: var(--font-mono); font-size: 12px; line-height: 1.55;
}

.adv-only[hidden] { display: none !important; }
"""

