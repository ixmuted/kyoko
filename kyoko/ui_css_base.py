# kyoko/ui_css_base.py — Claude 2026 design tokens, reset, bigger KYOKO header,
# larger circular hamburger menu, footers, buttons, inputs, switches, and scrollbars.

CSS_BASE = r"""
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

:root {
  --bg: #f6f5f0;
  --bg-chrome: #0a0a0a;
  --bg-surface-0: #ffffff;
  --bg-surface-1: #efede7;
  --bg-surface-2: #e5e2d9;
  --fg: #181817;
  --fg-2: #3f3e3b;
  --fg-3: #6c6a63;
  --border-subtle: rgba(20, 20, 19, 0.09);
  --border-medium: rgba(20, 20, 19, 0.16);
  --hover: rgba(20, 20, 19, 0.045);
  --scrim: rgba(0, 0, 0, 0.56);
  --accent: #d97757;
  --accent-hover: #c96848;
  --accent-soft: rgba(217, 119, 87, 0.14);
  --btn-primary-bg: #181817;
  --btn-primary-fg: #f4f3ef;
  --btn-primary-hover: #2b2b29;
  --ok: #2e8b57;
  --ok-soft: rgba(46, 139, 87, 0.14);
  --warn: #c47d17;
  --warn-soft: rgba(196, 125, 23, 0.14);
  --bad: #cf4638;
  --bad-soft: rgba(207, 70, 56, 0.14);
  --info: #3b82f6;
  --info-soft: rgba(59, 130, 246, 0.14);
  --font-sans: ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  --font-serif: ui-serif, "Iowan Old Style", "Palatino Linotype", Palatino, Georgia, Cambria, "Times New Roman", serif;
  --font-mono: ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
  --radius-sm: 8px;
  --radius-md: 11px;
  --radius-lg: 15px;
  --radius-xl: 20px;
  --radius-full: 999px;
  --shadow-sm: 0 2px 8px rgba(0, 0, 0, 0.12);
  --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.24);
  --shadow-lg: 0 20px 52px rgba(0, 0, 0, 0.44);
  --topbar-h: 66px;
  --z-topbar: 460;
  --z-nav: 470;
  --z-drawer: 600;
  --z-modal: 900;
  --z-pop: 950;
  --z-toast: 1000;
}

html.dark {
  --bg: #141413;
  --bg-chrome: #0a0a0a;
  --bg-surface-0: #1b1b19;
  --bg-surface-1: #20201e;
  --bg-surface-2: #282825;
  --fg: #f4f3ef;
  --fg-2: #cbc9c2;
  --fg-3: #8e8c84;
  --border-subtle: rgba(255, 255, 255, 0.075);
  --border-medium: rgba(255, 255, 255, 0.14);
  --hover: rgba(255, 255, 255, 0.045);
  --scrim: rgba(0, 0, 0, 0.72);
  --btn-primary-bg: #f4f3ef;
  --btn-primary-fg: #141413;
  --btn-primary-hover: #e5e3dc;
  --ok: #5db97e;
  --ok-soft: rgba(93, 185, 126, 0.15);
  --warn: #e6a952;
  --warn-soft: rgba(230, 169, 82, 0.15);
  --bad: #f07668;
  --bad-soft: rgba(240, 118, 104, 0.15);
  --info: #6ea8fe;
  --info-soft: rgba(110, 168, 254, 0.15);
}

html, body {
  min-height: 100%;
  background: var(--bg);
  color: var(--fg);
  font-family: var(--font-sans);
  font-size: 14.5px;
  line-height: 1.55;
  -webkit-font-smoothing: antialiased;
  text-rendering: optimizeLegibility;
}

a { color: inherit; text-decoration: none; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
button:focus-visible, a:focus-visible, input:focus-visible, textarea:focus-visible {
  outline: 2px solid rgba(217, 119, 87, 0.6);
  outline-offset: 2px;
}
code, kbd, pre, samp { font-family: var(--font-mono); }
.mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
.hidden { display: none !important; }
.grow { flex: 1; min-width: 0; }
.text-muted { color: var(--fg-3); }
.hide-sm { display: inline-flex; }
@media (max-width: 640px) { .hide-sm { display: none !important; } }

/* Subtle dark scrollbars */
* { scrollbar-width: thin; scrollbar-color: rgba(255, 255, 255, 0.16) transparent; }
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: rgba(255, 255, 255, 0.16); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: rgba(255, 255, 255, 0.28); }

/* ---------- App Shell & Prominent Claude Black Topbar ---------- */
.app { min-height: 100vh; display: flex; flex-direction: column; }
.main { flex: 1; display: flex; flex-direction: column; min-height: calc(100vh - var(--topbar-h)); }

.topbar {
  position: sticky; top: 0; z-index: var(--z-topbar);
  height: var(--topbar-h); padding: 0 22px;
  background: var(--bg-chrome);
  border-bottom: 1px solid rgba(255, 255, 255, 0.08);
  display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px;
  color: #f4f3ef;
}
.tb-side { display: flex; align-items: center; gap: 8px; }
.tb-side.right { justify-content: flex-end; }
.sb-brand {
  display: inline-flex; align-items: center; gap: 11px; justify-self: center;
  font-family: var(--font-serif); font-size: 22px; font-weight: 600;
  letter-spacing: 0.04em; color: #f4f3ef;
  transition: opacity .15s;
}
.sb-brand:hover { opacity: 0.88; }
.sb-brand .brand-avatar, .sb-brand svg {
  width: 32px; height: 32px; border-radius: 8px; object-fit: cover; flex-shrink: 0; display: block;
}

/* Larger circular Claude hamburger button (higher specificity than .icon-btn) */
.topbar .topbar-menu-btn {
  width: 44px; height: 44px; border-radius: 50%;
  background: #1b1b19; border: 1px solid rgba(255, 255, 255, 0.1);
  color: #f4f3ef;
}
.topbar .topbar-menu-btn:hover { background: #262623; border-color: rgba(255, 255, 255, 0.18); color: #fff; }
.topbar .topbar-menu-btn .icon-menu { display: inline-flex; }
.topbar .topbar-menu-btn .icon-close { display: none; }
body.nav-open .topbar .topbar-menu-btn .icon-menu { display: none; }
body.nav-open .topbar .topbar-menu-btn .icon-close { display: inline-flex; }

.topbar .icon-btn:not(.topbar-menu-btn) {
  width: 38px; height: 38px; border-radius: 50%;
  background: #1b1b19; border: 1px solid rgba(255, 255, 255, 0.09);
  color: #cbc9c2;
}
.topbar .icon-btn:not(.topbar-menu-btn):hover,
.topbar .icon-btn:not(.topbar-menu-btn).active {
  background: #262623; color: #f4f3ef; border-color: rgba(255, 255, 255, 0.18);
}

/* Slide-down Claude Popover Sidebar */
.sidebar {
  position: fixed; top: calc(var(--topbar-h) + 10px); left: 20px; z-index: var(--z-nav);
  width: 248px; padding: 8px;
  background: #181817; border: 1px solid rgba(255, 255, 255, 0.11);
  border-radius: 16px; box-shadow: var(--shadow-lg);
  opacity: 0; transform: translateY(-8px) scale(0.98); pointer-events: none;
  transition: opacity .16s ease, transform .18s cubic-bezier(0.16, 1, 0.3, 1);
}
body.nav-open .sidebar { opacity: 1; transform: none; pointer-events: auto; }
.sb-nav { display: flex; flex-direction: column; gap: 3px; }
.sb-link {
  display: flex; align-items: center; gap: 11px; padding: 10px 12px;
  border-radius: 10px; font-size: 14px; font-weight: 500; color: #cbc9c2;
  transition: background .12s, color .12s;
}
.sb-link:hover { background: rgba(255, 255, 255, 0.06); color: #f4f3ef; }
.sb-link.active { background: rgba(255, 255, 255, 0.1); color: #f4f3ef; }
.sb-link svg { color: #8e8c84; }
.sb-link.active svg { color: var(--accent); }
.scrim {
  position: fixed; inset: 0; z-index: 440;
  background: rgba(0, 0, 0, 0.45); opacity: 0; pointer-events: none; transition: opacity .16s;
}
body.nav-open .scrim { opacity: 1; pointer-events: auto; }

/* ---------- Page Containers & True-Black Footers ---------- */
.page { width: 100%; max-width: 960px; margin: 0 auto; padding: 28px 22px 56px; flex: 1; }
.page.wide { max-width: 1140px; }
.page.narrow { max-width: 680px; }

.page-foot {
  margin-top: auto; background: var(--bg-chrome);
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding: 18px 22px; display: flex; align-items: center; justify-content: center; gap: 24px;
  font-size: 13px; color: #8e8c84;
}
.page-foot a, .page-foot button { font-size: 13px; color: #8e8c84; transition: color .12s; }
.page-foot a:hover, .page-foot button:hover { color: #f4f3ef; text-decoration: underline; text-underline-offset: 3px; }

.home-foot {
  margin-top: auto; background: var(--bg-chrome);
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding: 52px 24px 40px; color: #cbc9c2;
}
.home-foot-inner { max-width: 1020px; margin: 0 auto; display: flex; flex-direction: column; gap: 36px; }
.home-foot-cols { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 28px; }
.home-foot-col h4 { font-size: 12.5px; font-weight: 500; color: #8e8c84; margin-bottom: 14px; letter-spacing: 0.02em; }
.home-foot-col ul { list-style: none; display: flex; flex-direction: column; gap: 10px; }
.home-foot-col a, .home-foot-col button { font-size: 14px; color: #cbc9c2; text-align: left; transition: color .12s; }
.home-foot-col a:hover, .home-foot-col button:hover { color: #f4f3ef; }
.home-foot-bottom {
  display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  padding-top: 24px; border-top: 1px solid rgba(255, 255, 255, 0.08);
}
.home-foot-wordmark { font-size: 20px; font-weight: 700; letter-spacing: 0.16em; color: #f4f3ef; }
.home-foot-copy { font-size: 12.5px; color: #8e8c84; margin-top: 4px; }
.home-foot-icons { display: flex; align-items: center; gap: 8px; }
.home-foot-icons a {
  width: 36px; height: 36px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  background: #181817; border: 1px solid rgba(255, 255, 255, 0.09); color: #8e8c84; transition: color .12s, border-color .12s;
}
.home-foot-icons a:hover { color: #f4f3ef; border-color: rgba(255, 255, 255, 0.22); }
@media (max-width: 720px) { .home-foot-cols { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 480px) { .home-foot-cols { grid-template-columns: 1fr; } }

/* ---------- Layout Utilities ---------- */
.stack { display: flex; flex-direction: column; gap: 14px; }
.cluster { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.rows { display: flex; flex-direction: column; }

/* ---------- Buttons & Inputs ---------- */
.btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  height: 36px; padding: 0 14px; border-radius: var(--radius-md);
  font-size: 13.5px; font-weight: 500; white-space: nowrap;
  background: var(--bg-surface-2); border: 1px solid var(--border-medium); color: var(--fg);
  transition: background .12s, border-color .12s, transform .08s;
}
.btn:hover:not(:disabled) { background: rgba(255, 255, 255, 0.11); border-color: rgba(255, 255, 255, 0.22); }
.btn:active:not(:disabled) { transform: scale(0.985); }
.btn:disabled { opacity: 0.45; cursor: not-allowed; }
.btn.sm { height: 32px; padding: 0 11px; font-size: 12.5px; border-radius: 9px; }
.btn.block { width: 100%; }
.btn.eq { min-width: 162px; justify-content: center; }
.btn.icon { width: 36px; padding: 0; }
.btn.primary { background: var(--btn-primary-bg); color: var(--btn-primary-fg); border-color: transparent; }
.btn.primary:hover:not(:disabled) { background: var(--btn-primary-hover); }
.btn.accent { background: var(--accent); color: #fff; border-color: transparent; }
.btn.accent:hover:not(:disabled) { background: var(--accent-hover); }
.btn.ghost { background: transparent; border-color: transparent; color: var(--fg-2); }
.btn.ghost:hover:not(:disabled) { background: var(--hover); color: var(--fg); }
.btn.danger { color: var(--bad); border-color: rgba(240, 118, 104, 0.32); background: var(--bad-soft); }
.btn.danger:hover:not(:disabled) { background: rgba(240, 118, 104, 0.22); }
.btn.danger.solid { background: var(--bad); color: #fff; border-color: transparent; }
.btn.danger.solid:hover:not(:disabled) { background: #dc5b4d; }
.btn.active { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }

.icon-btn {
  width: 36px; height: 36px; border-radius: var(--radius-md);
  display: inline-flex; align-items: center; justify-content: center;
  color: var(--fg-2); border: 1px solid transparent; transition: background .12s, color .12s;
}
.icon-btn:hover { background: var(--hover); color: var(--fg); }
.icon-btn.sm { width: 30px; height: 30px; border-radius: 8px; }

.input {
  width: 100%; height: 36px; padding: 0 12px;
  background: var(--bg); color: var(--fg);
  border: 1px solid var(--border-medium); border-radius: var(--radius-md);
  font-size: 13.5px; outline: none; transition: border-color .14s;
}
textarea.input { height: auto; padding: 10px 12px; resize: vertical; line-height: 1.5; }
.input:focus { border-color: rgba(217, 119, 87, 0.65); }
.input::placeholder { color: var(--fg-3); }
.input:disabled { opacity: 0.45; cursor: not-allowed; }
.field { display: flex; flex-direction: column; gap: 6px; }
.field label { font-size: 12.5px; font-weight: 500; color: var(--fg-2); }

/* Switch */
.sw-label { display: inline-flex; align-items: center; gap: 8px; font-size: 13px; color: var(--fg-2); cursor: pointer; user-select: none; }
.sw { position: relative; display: inline-flex; width: 38px; height: 22px; flex-shrink: 0; }
.sw input { position: absolute; opacity: 0; width: 0; height: 0; }
.sw i {
  position: absolute; inset: 0; border-radius: 999px;
  background: var(--bg-surface-2); border: 1px solid var(--border-medium); transition: background .15s, border-color .15s;
}
.sw i::after {
  content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px;
  border-radius: 50%; background: var(--fg-2); transition: transform .15s, background .15s;
}
.sw input:checked + i { background: var(--accent); border-color: var(--accent); }
.sw input:checked + i::after { transform: translateX(16px); background: #fff; }
.sw input:disabled + i { opacity: 0.4; cursor: not-allowed; }
.switch { position: relative; display: inline-flex; width: 38px; height: 22px; flex-shrink: 0; }
.switch input { position: absolute; opacity: 0; width: 0; height: 0; }
.switch i { position: absolute; inset: 0; border-radius: 999px; background: var(--bg-surface-2); border: 1px solid var(--border-medium); transition: background .15s; }
.switch i::after { content: ""; position: absolute; top: 2px; left: 2px; width: 16px; height: 16px; border-radius: 50%; background: var(--fg-2); transition: transform .15s; }
.switch input:checked + i { background: var(--accent); border-color: var(--accent); }
.switch input:checked + i::after { transform: translateX(16px); background: #fff; }

/* Custom dark-mode checkboxes (non-switch) */
input[type="checkbox"]:not(.sw input) {
  appearance: none; -webkit-appearance: none; width: 17px; height: 17px; flex-shrink: 0;
  border-radius: 5px; border: 1.5px solid var(--border-strong); background: var(--surface-3);
  cursor: pointer; display: inline-grid; place-items: center; transition: background var(--fast), border-color var(--fast);
}
input[type="checkbox"]:not(.sw input):hover { border-color: var(--fg-muted); }
input[type="checkbox"]:not(.sw input):checked {
  background: var(--accent); border-color: var(--accent);
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16' fill='none' stroke='%23ffffff' stroke-width='2.4' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M3.5 8.5L6.5 11.5L12.5 4.5'/%3E%3C/svg%3E");
  background-size: 12px 12px; background-position: center; background-repeat: no-repeat;
}
"""
