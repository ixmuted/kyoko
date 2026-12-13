# kyoko/ui_css_base.py — Warm Anthropic × Vercel design tokens (Krix live parity),
# adaptive light/dark chrome, typography, buttons, inputs, switches, and accessible motion.

CSS_BASE = r"""
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }

:root {
  --font-sans: "Anthropic Sans", ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  --font-serif: "Anthropic Serif", ui-serif, Georgia, "Times New Roman", serif;
  --font-mono: "Anthropic Mono", ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, monospace;

  --bg: #faf9f5;
  --bg-side: #f5f4ed;
  --bg-surface-0: #ffffff;
  --bg-surface-1: #faf9f5;
  --bg-surface-2: #f0eee6;
  --bg-surface-3: #e8e6dc;
  --fg: #141413;
  --fg-2: #3d3d3a;
  --fg-3: #73726c;
  --hover: rgba(31, 30, 29, 0.05);
  --active: rgba(31, 30, 29, 0.085);
  --border-subtle: rgba(31, 30, 29, 0.10);
  --border-medium: rgba(31, 30, 29, 0.18);
  --border-strong: rgba(31, 30, 29, 0.28);
  --scrim: rgba(20, 20, 19, 0.42);

  --accent: #c6613f;
  --accent-hover: #b4553a;
  --accent-fg: #ffffff;
  --accent-soft: rgba(198, 97, 63, 0.10);

  --btn-primary-bg: #141413;
  --btn-primary-fg: #faf9f5;
  --btn-primary-hover: #2c2c2a;

  --ok: #166534;
  --ok-soft: rgba(22, 101, 52, 0.13);
  --warn: #9a6a12;
  --warn-soft: rgba(154, 106, 18, 0.13);
  --bad: #991b1b;
  --bad-soft: rgba(153, 27, 27, 0.13);
  --info: #1d4ed8;
  --info-soft: rgba(29, 78, 216, 0.11);

  --shadow-sm: 0 1px 2px rgba(20, 20, 19, 0.05);
  --shadow-md: 0 4px 20px rgba(20, 20, 19, 0.07), 0 0 0 1px rgba(31, 30, 29, 0.05);
  --shadow-lg: 0 12px 36px rgba(20, 20, 19, 0.14), 0 0 0 1px rgba(31, 30, 29, 0.08);
  --shadow-pop: 0 8px 28px rgba(20, 20, 19, 0.12), 0 0 0 1px rgba(31, 30, 29, 0.09);

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-xl: 16px;
  --radius-full: 9999px;
  --ease: cubic-bezier(0.22, 1, 0.36, 1);
  --topbar-h: 56px;
  --z-topbar: 460;
  --z-nav: 470;
  --z-drawer: 600;
  --z-modal: 900;
  --z-pop: 950;
  --z-toast: 1000;
  color-scheme: light;
}

html.dark {
  --bg: #262624;
  --bg-side: #1f1e1d;
  --bg-surface-0: #30302e;
  --bg-surface-1: #2b2b29;
  --bg-surface-2: #3a3938;
  --bg-surface-3: #454443;
  --fg: #faf9f5;
  --fg-2: #dedcd1;
  --fg-3: #9c9a92;
  --hover: rgba(250, 249, 245, 0.055);
  --active: rgba(250, 249, 245, 0.10);
  --border-subtle: rgba(222, 220, 209, 0.10);
  --border-medium: rgba(222, 220, 209, 0.20);
  --border-strong: rgba(222, 220, 209, 0.30);
  --scrim: rgba(0, 0, 0, 0.58);

  --accent: #d97757;
  --accent-hover: #e58a6b;
  --accent-fg: #1f1e1d;
  --accent-soft: rgba(217, 119, 87, 0.15);

  --btn-primary-bg: #faf9f5;
  --btn-primary-fg: #141413;
  --btn-primary-hover: #e8e6dc;

  --ok: #4ade80;
  --ok-soft: rgba(22, 101, 52, 0.30);
  --warn: #e6a952;
  --warn-soft: rgba(216, 166, 74, 0.16);
  --bad: #f87171;
  --bad-soft: rgba(153, 27, 27, 0.32);
  --info: #6ea8fe;
  --info-soft: rgba(110, 168, 254, 0.16);

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.30);
  --shadow-md: 0 4px 20px rgba(0, 0, 0, 0.28), 0 0 0 1px rgba(250, 249, 245, 0.05);
  --shadow-lg: 0 14px 40px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(250, 249, 245, 0.08);
  --shadow-pop: 0 8px 28px rgba(0, 0, 0, 0.44), 0 0 0 1px rgba(222, 220, 209, 0.12);
  color-scheme: dark;
}

html {
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.55;
  background: var(--bg);
  color: var(--fg);
  -webkit-font-smoothing: antialiased;
  -webkit-text-size-adjust: 100%;
  text-rendering: optimizeLegibility;
  overflow-x: clip;
}
body {
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--bg);
  color: var(--fg);
  overflow-x: clip;
  width: 100%;
}
a { color: inherit; text-decoration: none; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
button:disabled { cursor: not-allowed; opacity: 0.48; }
h1, h2, h3 { font-weight: 500; line-height: 1.25; }
code, kbd, pre, samp { font-family: var(--font-mono); }
.mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
.hidden { display: none !important; }
.grow { flex: 1; min-width: 0; }
.text-muted { color: var(--fg-3); }
.hide-sm { display: inline-flex; }
@media (max-width: 640px) { .hide-sm { display: none !important; } }

::selection { background: var(--accent-soft); }
:focus:not(:focus-visible) { outline: none; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
input:focus-visible, textarea:focus-visible, select:focus-visible { outline: none; }

.skip-link {
  position: absolute; left: -9999px; top: 8px; z-index: 2000;
  padding: 8px 14px; border-radius: var(--radius-md);
  background: var(--btn-primary-bg); color: var(--btn-primary-fg);
  font-size: 13.5px; font-weight: 500;
}
.skip-link:focus { left: 12px; }

* { scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-medium); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--border-strong); }

/* ---------- App Shell & Adaptive Topbar (Krix live parity) ---------- */
.app { min-height: 100vh; min-height: 100dvh; display: flex; flex-direction: column; }
.main { flex: 1; display: flex; flex-direction: column; min-width: 0; padding-top: var(--topbar-h); }
body.colab-embed .main { padding-top: 0; min-height: auto; }

.topbar {
  position: fixed; top: 0; left: 0; right: 0; z-index: var(--z-topbar);
  height: var(--topbar-h); padding: 0 18px;
  background: var(--bg);
  border-bottom: 1px solid var(--border-subtle);
  display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px;
}
.tb-side { display: flex; align-items: center; gap: 6px; min-width: 0; }
.tb-side.right { justify-content: flex-end; }
.sb-brand {
  display: inline-flex; align-items: center; gap: 9px; justify-self: center;
  font-family: var(--font-serif); font-size: 21px; font-weight: 500;
  letter-spacing: -0.01em; color: var(--fg);
  transition: opacity 0.14s var(--ease);
}
.sb-brand:hover { opacity: 0.82; }
.sb-brand .brand-avatar {
  width: 28px; height: 28px; border-radius: 7px; object-fit: cover;
  border: 1px solid var(--border-subtle); flex-shrink: 0; display: block;
}

.topbar-menu-btn .icon-menu { display: inline-flex; }
.topbar-menu-btn .icon-close { display: none; }
body.nav-open .topbar-menu-btn .icon-menu { display: none; }
body.nav-open .topbar-menu-btn .icon-close { display: inline-flex; }

/* Compact Krix-style Popover Sidebar */
.sidebar {
  position: fixed; top: calc(var(--topbar-h) + 8px); left: 14px; z-index: var(--z-nav);
  width: min(268px, calc(100vw - 28px)); max-height: calc(100dvh - 76px);
  background: var(--bg-side); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl); box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column; overflow: hidden;
  opacity: 0; transform: translateY(-6px) scale(0.985); pointer-events: none;
  transition: opacity 0.16s var(--ease), transform 0.18s var(--ease);
}
body.nav-open .sidebar { opacity: 1; transform: none; pointer-events: auto; }
.sb-nav { display: flex; flex-direction: column; gap: 2px; padding: 8px; overflow-y: auto; }
.sb-link {
  display: flex; align-items: center; gap: 10px; height: 38px; padding: 0 11px;
  border-radius: var(--radius-md); font-size: 14px; font-weight: 450; color: var(--fg-2);
  white-space: nowrap; transition: background-color 0.12s var(--ease), color 0.12s var(--ease);
}
.sb-link svg { flex-shrink: 0; color: var(--fg-3); }
.sb-link:hover { background: var(--hover); color: var(--fg); }
.sb-link.active { background: var(--active); color: var(--fg); font-weight: 500; }
.sb-link.active svg { color: var(--accent); }
.sb-foot {
  padding: 8px 10px; border-top: 1px solid var(--border-subtle);
  display: flex; align-items: center; justify-content: space-between; gap: 6px;
}
.sb-foot-links { display: flex; gap: 10px; font-size: 12px; color: var(--fg-3); }
.sb-foot-links a:hover { color: var(--fg); }

.scrim {
  position: fixed; inset: 0; z-index: calc(var(--z-topbar) - 1);
  background: var(--scrim); opacity: 0; pointer-events: none;
  transition: opacity 0.16s var(--ease);
}
body.nav-open .scrim { opacity: 1; pointer-events: auto; }

/* ---------- Page containers & Footers ---------- */
.page { width: 100%; max-width: 780px; margin: 0 auto; padding: 34px 22px 28px; flex: 1; }
.page.wide { max-width: 1120px; }
.page.narrow { max-width: 640px; }
.page-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; flex-wrap: wrap; margin-bottom: 24px; }
.page-title { font-family: var(--font-serif); font-size: 30px; font-weight: 400; letter-spacing: -0.015em; }
.page-sub { margin-top: 5px; color: var(--fg-3); font-size: 14.5px; max-width: 60ch; }
.stack { display: flex; flex-direction: column; gap: 16px; }
.cluster { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.page-foot {
  padding: 20px 22px 28px; margin-top: auto;
  display: flex; flex-wrap: wrap; justify-content: center; gap: 6px 18px;
  font-size: 12.5px; color: var(--fg-3); border-top: 1px solid var(--border-subtle);
}
.page-foot a:hover, .page-foot button:hover { color: var(--fg); text-decoration: underline; }

/* ---------- Buttons (Equal sizing, tactile transitions) ---------- */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 7px;
  height: 36px; padding: 0 14px; border-radius: var(--radius-md);
  font-size: 13.5px; font-weight: 500; white-space: nowrap;
  background: var(--bg-surface-0); color: var(--fg);
  border: 1px solid var(--border-medium);
  transition: background-color 0.14s var(--ease), border-color 0.14s var(--ease), color 0.14s var(--ease), transform 0.12s var(--ease);
}
.btn:hover:not(:disabled) { background: var(--bg-surface-2); border-color: var(--border-strong); }
.btn:active:not(:disabled) { transform: scale(0.985); }
.btn.primary { background: var(--btn-primary-bg); color: var(--btn-primary-fg); border-color: transparent; }
.btn.primary:hover:not(:disabled) { background: var(--btn-primary-hover); }
.btn.accent { background: var(--accent); color: var(--accent-fg); border-color: transparent; }
.btn.accent:hover:not(:disabled) { background: var(--accent-hover); }
.btn.ghost { background: transparent; border-color: transparent; color: var(--fg-2); }
.btn.ghost:hover:not(:disabled) { background: var(--hover); color: var(--fg); }
.btn.danger { color: var(--bad); border-color: rgba(153, 27, 27, 0.30); }
html.dark .btn.danger { border-color: rgba(248, 113, 113, 0.32); }
.btn.danger:hover:not(:disabled) { background: var(--bad-soft); border-color: var(--bad); }
.btn.sm { height: 32px; padding: 0 11px; font-size: 12.5px; border-radius: var(--radius-sm); }
.btn.block { width: 100%; }
.btn.eq { min-width: 148px; }
.btn.active { background: var(--accent-soft); color: var(--accent); border-color: var(--accent); }

.icon-btn {
  width: 36px; height: 36px; border-radius: var(--radius-md);
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--fg-2); flex-shrink: 0;
  transition: background-color 0.14s var(--ease), color 0.14s var(--ease);
}
.icon-btn:hover:not(:disabled) { background: var(--hover); color: var(--fg); }
.icon-btn.active { background: var(--accent-soft); color: var(--accent); }
.icon-btn.sm { width: 32px; height: 32px; }

/* ---------- Inputs, Search, Switches, Checkboxes ---------- */
.field { display: flex; flex-direction: column; gap: 6px; }
.field > label { font-size: 13px; font-weight: 500; color: var(--fg-2); }
.input, textarea.input {
  width: 100%; min-height: 38px; padding: 8px 12px;
  border-radius: var(--radius-md); border: 1px solid var(--border-medium);
  background: var(--bg-surface-0); color: var(--fg); font-size: 14px;
  transition: border-color 0.14s var(--ease), box-shadow 0.14s var(--ease);
}
textarea.input { resize: vertical; line-height: 1.5; }
.input:focus, textarea.input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.input::placeholder, textarea.input::placeholder { color: var(--fg-3); }

select {
  height: 36px; padding: 0 28px 0 11px; border-radius: var(--radius-md);
  border: 1px solid var(--border-medium); background-color: var(--bg-surface-0); color: var(--fg);
  font-size: 13.5px; cursor: pointer;
}
select.sm { height: 32px; font-size: 12.5px; }
select.block { width: 100%; }

.search {
  position: relative; display: flex; align-items: center; gap: 8px;
  height: 36px; padding: 0 11px; border-radius: var(--radius-md);
  border: 1px solid var(--border-medium); background: var(--bg-surface-0);
  transition: border-color 0.14s var(--ease), box-shadow 0.14s var(--ease);
}
.search.block { width: 100%; }
.search:focus-within { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-soft); }
.search > span { display: inline-flex; color: var(--fg-3); flex-shrink: 0; }
.search input { flex: 1; min-width: 0; border: 0; background: transparent; font-size: 14px; color: var(--fg); }
.search input::placeholder { color: var(--fg-3); }
.search .clear {
  width: 24px; height: 24px; border-radius: var(--radius-full);
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--fg-3); opacity: 0; pointer-events: none;
  transition: opacity 0.12s var(--ease), background-color 0.12s var(--ease);
}
.search.has-value .clear { opacity: 1; pointer-events: auto; }
.search .clear:hover { background: var(--hover); color: var(--fg); }

.sw-label { display: inline-flex; align-items: center; gap: 9px; font-size: 13.5px; color: var(--fg-2); cursor: pointer; user-select: none; }
.sw { position: relative; display: inline-flex; width: 38px; height: 22px; flex-shrink: 0; }
.sw input { position: absolute; inset: 0; opacity: 0; margin: 0; cursor: pointer; width: 100%; height: 100%; z-index: 2; }
.sw i {
  position: relative; display: block; width: 38px; height: 22px; border-radius: var(--radius-full);
  background: var(--bg-surface-3); border: 1px solid var(--border-medium);
  transition: background-color 0.16s var(--ease), border-color 0.16s var(--ease);
}
.sw i::after {
  content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px;
  border-radius: 50%; background: var(--bg-surface-0); box-shadow: var(--shadow-sm);
  transition: transform 0.16s var(--ease);
}
.sw input:checked + i { background: var(--accent); border-color: var(--accent); }
.sw input:checked + i::after { transform: translateX(16px); background: #ffffff; }
.sw input:focus-visible + i { outline: 2px solid var(--accent); outline-offset: 2px; }

input[type="checkbox"]:not(.sw-native):not([role="switch"]) {
  appearance: none; -webkit-appearance: none;
  width: 17px; height: 17px; border-radius: 5px;
  border: 1.5px solid var(--border-strong); background: var(--bg-surface-0);
  display: inline-grid; place-content: center; flex-shrink: 0; cursor: pointer;
  transition: background-color 0.12s var(--ease), border-color 0.12s var(--ease);
}
.sw input[type="checkbox"] { appearance: auto; border: 0; background: transparent; }
input[type="checkbox"]:not(.sw input):checked { background: var(--accent); border-color: var(--accent); }
input[type="checkbox"]:not(.sw input):checked::after {
  content: ""; width: 9px; height: 5px; border-left: 2px solid #fff; border-bottom: 2px solid #fff;
  transform: rotate(-45deg) translate(1px, -1px);
}

.inline-code {
  font-family: var(--font-mono); font-size: 0.88em; padding: 1px 6px;
  border-radius: 5px; background: var(--bg-surface-2); border: 1px solid var(--border-subtle);
}
kbd {
  font-family: var(--font-mono); font-size: 11.5px; padding: 2px 6px;
  border-radius: 5px; background: var(--bg-surface-2); border: 1px solid var(--border-medium);
  color: var(--fg-2);
}

@media (max-width: 640px) {
  .topbar { padding: 0 12px; }
  .page { padding: 22px 14px 24px; }
  .input, textarea.input, .search input { font-size: 16px; }
  .icon-btn { width: 40px; height: 40px; }
  .btn.eq { min-width: 0; width: 100%; }
}

@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: 0.01ms !important;
    animation-iteration-count: 1 !important;
    transition-duration: 0.01ms !important;
    scroll-behavior: auto !important;
  }
}
"""
