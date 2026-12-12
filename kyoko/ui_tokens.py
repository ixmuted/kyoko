# KYOKO Design System — Warm, quiet editorial interface.
# Single shared stylesheet, zero external font fetches, crisp typography, smooth motion.

from html import escape
from .assets import KYOKO_LOGO_DATA_URI

SVG_ICONS = {
    "menu": '<path d="M4 7h16M4 12h16M4 17h16"/>',
    "x": '<path d="M18 6 6 18M6 6l12 12"/>',
    "home": '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z"/>',
    "settings": '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/>',
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "file": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/>',
    "search": '<circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
    "sun": '<circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/>',
    "moon": '<path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    "pause": '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>',
    "play": '<polygon points="5 3 19 12 5 21 5 3"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6M14 11v6"/><path d="M9 6V4a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2"/>',
    "sliders": '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/><line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/><line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/><line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/><line x1="17" y1="16" x2="23" y2="16"/>',
    "gauge": '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "rss": '<path d="M4 11a9 9 0 0 1 9 9"/><path d="M4 4a16 16 0 0 1 16 16"/><circle cx="5" cy="19" r="1"/>',
    "plus": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    "chevron-right": '<polyline points="9 18 15 12 9 6"/>',
    "chevron-left": '<polyline points="15 18 9 12 15 6"/>',
    "chevron-down": '<polyline points="6 9 12 15 18 9"/>',
    "chevron-up": '<polyline points="18 15 12 9 6 15"/>',
    "github": '<path d="M9 19c-5 1.5-5-2.5-7-3m14 6v-3.87a3.37 3.37 0 0 0-.94-2.61c3.14-.35 6.44-1.54 6.44-7A5.44 5.44 0 0 0 20 4.77 5.07 5.07 0 0 0 19.91 1S18.73.65 16 2.48a13.38 13.38 0 0 0-7 0C6.27.65 5.09 1 5.09 1A5.07 5.07 0 0 0 5 4.77a5.44 5.44 0 0 0-1.5 3.78c0 5.42 3.3 6.61 6.44 7A3.37 3.37 0 0 0 9 18.13V22"/>',
    "terminal": '<polyline points="4 17 10 11 4 5"/><line x1="12" y1="19" x2="20" y2="19"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "cloud": '<path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"/>',
    "eye": '<path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z"/><circle cx="12" cy="12" r="3"/>',
}


def render_svg(name, size=16):
    inner = SVG_ICONS.get(name, SVG_ICONS["file"])
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="currentColor" stroke-width="1.75" stroke-linecap="round" '
        f'stroke-linejoin="round" aria-hidden="true">{inner}</svg>'
    )


def get_kyoko_css():
    return """
:root {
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
  --hover: rgba(31, 30, 29, 0.05);
  --active: rgba(31, 30, 29, 0.08);
  --border-subtle: rgba(31, 30, 29, 0.1);
  --border-medium: rgba(31, 30, 29, 0.18);

  --accent: #c6613f;
  --accent-hover: #b4553a;
  --accent-fg: #ffffff;
  --accent-soft: rgba(198, 97, 63, 0.11);
  --success: #166534;
  --success-dot: #22c55e;
  --success-soft: rgba(22, 101, 52, 0.12);
  --warning: #9a6a12;
  --warning-soft: rgba(154, 106, 18, 0.12);
  --error: #991b1b;
  --error-dot: #ef4444;
  --error-soft: rgba(153, 27, 27, 0.12);

  --shadow-sm: 0 1px 2px rgba(20, 20, 19, 0.04);
  --shadow-md: 0 4px 20px rgba(20, 20, 19, 0.06);
  --shadow-lg: 0 12px 36px rgba(20, 20, 19, 0.12);
  --scrim: rgba(20, 20, 19, 0.42);

  --radius-sm: 6px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-xl: 16px;
  --radius-full: 9999px;
  color-scheme: light;
}

html.dark {
  --bg: #262624;
  --bg-side: #1f1e1d;
  --fg: #faf9f5;
  --fg-2: #dedcd1;
  --fg-3: #9c9a92;
  --surface-0: #30302e;
  --surface-1: #2b2b29;
  --surface-2: #3a3938;
  --surface-3: #454443;
  --hover: rgba(250, 249, 245, 0.05);
  --active: rgba(250, 249, 245, 0.09);
  --border-subtle: rgba(222, 220, 209, 0.1);
  --border-medium: rgba(222, 220, 209, 0.2);

  --accent: #d97757;
  --accent-hover: #e58a6b;
  --accent-fg: #1f1e1d;
  --accent-soft: rgba(217, 119, 87, 0.14);
  --success: #4ade80;
  --success-dot: #4ade80;
  --success-soft: rgba(74, 222, 128, 0.14);
  --warning: #d8a64a;
  --warning-soft: rgba(216, 166, 74, 0.14);
  --error: #f87171;
  --error-dot: #f87171;
  --error-soft: rgba(248, 113, 113, 0.16);

  --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.28);
  --shadow-md: 0 4px 20px rgba(0, 0, 0, 0.26);
  --shadow-lg: 0 12px 36px rgba(0, 0, 0, 0.45);
  --scrim: rgba(0, 0, 0, 0.56);
  color-scheme: dark;
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
html {
  font-family: var(--font-sans);
  font-size: 15px;
  line-height: 1.5;
  background: var(--bg);
  color: var(--fg);
  -webkit-font-smoothing: antialiased;
  overflow-x: clip;
}
body {
  min-height: 100vh;
  min-height: 100dvh;
  background: var(--bg);
  color: var(--fg);
  display: flex;
  flex-direction: column;
}
a { color: inherit; text-decoration: none; }
button, input, select, textarea { font: inherit; color: inherit; }
button { background: none; border: 0; cursor: pointer; }
button:disabled { opacity: 0.48; cursor: not-allowed; }
code, pre, .mono { font-family: var(--font-mono); font-variant-numeric: tabular-nums; }
::selection { background: var(--accent-soft); }
:focus:not(:focus-visible) { outline: none; }
:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
[hidden] { display: none !important; }
* { scrollbar-width: thin; scrollbar-color: var(--border-medium) transparent; }

/* ---------- Topbar & Navigation ---------- */
.topbar {
  position: sticky;
  top: 0;
  z-index: 100;
  height: 54px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 0 20px;
  background: var(--bg);
  border-bottom: 1px solid var(--border-subtle);
}
.brand-link {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  font-family: var(--font-serif);
  font-size: 20px;
  letter-spacing: -0.01em;
  color: var(--fg);
}
.brand-link img {
  width: 26px;
  height: 26px;
  border-radius: 7px;
  object-fit: cover;
  border: 1px solid var(--border-subtle);
}
.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--success-dot);
  display: inline-block;
  flex-shrink: 0;
  transition: background-color 0.2s ease, transform 0.2s ease;
}
.status-dot.offline { background: var(--error-dot); }

.top-nav {
  display: flex;
  align-items: center;
  gap: 4px;
}
.top-nav a {
  height: 34px;
  padding: 0 12px;
  border-radius: var(--radius-md);
  display: inline-flex;
  align-items: center;
  gap: 7px;
  font-size: 13.5px;
  color: var(--fg-3);
  transition: background-color 0.14s ease, color 0.14s ease;
}
.top-nav a:hover { background: var(--hover); color: var(--fg); }
.top-nav a.active { background: var(--active); color: var(--fg); font-weight: 500; }

.top-right {
  display: flex;
  align-items: center;
  gap: 6px;
}

/* ---------- Buttons & Inputs ---------- */
.icon-btn {
  width: 34px;
  height: 34px;
  border-radius: var(--radius-md);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--fg-3);
  transition: background-color 0.14s ease, color 0.14s ease;
}
.icon-btn:hover { background: var(--hover); color: var(--fg); }
.icon-btn.active { background: var(--accent-soft); color: var(--accent); }

.btn {
  height: 36px;
  padding: 0 14px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  background: var(--surface-0);
  color: var(--fg);
  font-size: 13.5px;
  font-weight: 500;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  white-space: nowrap;
  transition: background-color 0.14s ease, border-color 0.14s ease, transform 0.12s ease;
}
.btn:hover:not(:disabled) { background: var(--surface-2); border-color: var(--border-medium); }
.btn:active:not(:disabled) { transform: scale(0.985); }
.btn.sm { height: 30px; padding: 0 10px; font-size: 12.5px; }
.btn.primary {
  background: var(--accent);
  border-color: var(--accent);
  color: var(--accent-fg);
}
.btn.primary:hover:not(:disabled) { background: var(--accent-hover); border-color: var(--accent-hover); }
.btn.ghost { background: transparent; border-color: transparent; color: var(--fg-2); }
.btn.ghost:hover:not(:disabled) { background: var(--hover); color: var(--fg); }
.btn.danger { color: var(--error); border-color: var(--error-soft); background: var(--error-soft); }
.btn.danger:hover:not(:disabled) { border-color: var(--error); }

.input, .select, .textarea {
  background: var(--surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 8px 12px;
  color: var(--fg);
  font-size: 14px;
  transition: border-color 0.14s ease, background-color 0.14s ease;
}
.input:focus, .select:focus, .textarea:focus {
  border-color: var(--accent);
  background: var(--surface-0);
  outline: none;
}
.input::placeholder, .textarea::placeholder { color: var(--fg-3); }

/* ---------- Full-Page Dashboard & Page Shells ---------- */
.workspace {
  flex: 1;
  width: 100%;
  padding: 20px 24px 32px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}
.page {
  flex: 1;
  width: 100%;
  max-width: 860px;
  margin: 0 auto;
  padding: 40px 24px 48px;
}
.page.wide { max-width: 1080px; }
.page-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 28px;
}
.page-title {
  font-family: var(--font-serif);
  font-size: 32px;
  font-weight: 400;
  letter-spacing: -0.015em;
  line-height: 1.2;
}
.page-sub {
  margin-top: 6px;
  color: var(--fg-3);
  font-size: 14.5px;
  max-width: 64ch;
}

/* ---------- Surfaces & Cards ---------- */
.panel {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-xl);
  padding: 20px;
}
.panel + .panel { margin-top: 16px; }
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.panel-title { font-size: 15.5px; font-weight: 500; }
.panel-sub { font-size: 13px; color: var(--fg-3); margin-top: 2px; }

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
.row-title { font-size: 14px; font-weight: 500; }
.row-desc { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; }

/* ---------- Toggle Switch ---------- */
.switch {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-size: 13.5px;
  color: var(--fg-2);
}
.switch input {
  appearance: none;
  width: 38px;
  height: 22px;
  border-radius: 999px;
  background: var(--surface-3);
  border: 1px solid var(--border-medium);
  position: relative;
  cursor: pointer;
  transition: background-color 0.16s ease, border-color 0.16s ease;
}
.switch input::after {
  content: "";
  position: absolute;
  top: 2px;
  left: 2px;
  width: 16px;
  height: 16px;
  border-radius: 50%;
  background: var(--fg-3);
  transition: transform 0.16s ease, background-color 0.16s ease;
}
.switch input:checked {
  background: var(--accent);
  border-color: var(--accent);
}
.switch input:checked::after {
  transform: translateX(16px);
  background: var(--accent-fg);
}

/* ---------- Docs & Legal (Krix-style) ---------- */
.docs-crumbs {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--fg-3);
  margin-bottom: 20px;
}
.docs-crumbs a:hover { color: var(--fg); }
.docs-head {
  display: flex;
  align-items: flex-start;
  gap: 16px;
  padding-bottom: 24px;
  border-bottom: 1px solid var(--border-subtle);
  margin-bottom: 28px;
}
.docs-head h1 {
  font-family: var(--font-serif);
  font-size: 34px;
  font-weight: 400;
  letter-spacing: -0.02em;
  line-height: 1.15;
}
.docs-head-sub {
  margin-top: 8px;
  color: var(--fg-2);
  font-size: 15px;
  max-width: 62ch;
}
.docs-head-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-top: 12px;
  font-size: 12.5px;
  color: var(--fg-3);
  flex-wrap: wrap;
}
.docs-pill {
  padding: 2px 9px;
  border-radius: var(--radius-full);
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 11.5px;
  font-weight: 500;
}
.legal-tabs {
  display: flex;
  gap: 6px;
  margin-top: 16px;
  flex-wrap: wrap;
}
.legal-tabs a {
  height: 32px;
  padding: 0 12px;
  border-radius: var(--radius-md);
  border: 1px solid var(--border-subtle);
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--fg-2);
  transition: background-color 0.14s ease, border-color 0.14s ease;
}
.legal-tabs a:hover { background: var(--hover); }
.legal-tabs a[aria-current="page"] {
  background: var(--surface-0);
  border-color: var(--accent);
  color: var(--fg);
  font-weight: 500;
}
.legal-facts {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 12px;
  margin-bottom: 32px;
}
.legal-fact {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: 16px;
}
.legal-fact h3 { font-size: 14px; font-weight: 600; margin: 10px 0 4px; }
.legal-fact p { font-size: 13px; color: var(--fg-3); line-height: 1.5; }
.legal-fact .tile {
  width: 34px;
  height: 34px;
  border-radius: var(--radius-md);
  background: var(--accent-soft);
  color: var(--accent);
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.docs-grid {
  display: grid;
  grid-template-columns: 200px 1fr;
  gap: 32px;
  align-items: start;
}
.docs-toc {
  position: sticky;
  top: 74px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.docs-toc-label {
  font-size: 11.5px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--fg-3);
  margin-bottom: 6px;
}
.docs-toc a {
  font-size: 13px;
  color: var(--fg-3);
  padding: 5px 8px;
  border-radius: var(--radius-sm);
  transition: background-color 0.12s ease, color 0.12s ease;
}
.docs-toc a:hover { background: var(--hover); color: var(--fg); }
.legal-sec {
  display: grid;
  grid-template-columns: 32px 1fr;
  gap: 14px;
  padding: 20px 0;
  border-bottom: 1px solid var(--border-subtle);
}
.legal-sec:last-of-type { border-bottom: 0; }
.legal-num {
  width: 28px;
  height: 28px;
  border-radius: var(--radius-full);
  background: var(--surface-2);
  color: var(--fg-3);
  font-family: var(--font-mono);
  font-size: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-top: 2px;
}
.legal-text h2 {
  font-family: var(--font-serif);
  font-size: 20px;
  font-weight: 400;
  margin-bottom: 8px;
}
.legal-text p, .legal-text li {
  font-size: 14px;
  color: var(--fg-2);
  line-height: 1.65;
  margin-bottom: 8px;
}
.legal-text ul { padding-left: 18px; margin-bottom: 8px; }
.inline-code {
  font-family: var(--font-mono);
  font-size: 12.5px;
  padding: 2px 6px;
  border-radius: 5px;
  background: var(--surface-2);
  color: var(--fg);
}
.code-block {
  font-family: var(--font-mono);
  font-size: 12.5px;
  background: var(--bg-side);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-md);
  padding: 12px 14px;
  overflow-x: auto;
  margin: 10px 0;
  color: var(--fg);
}
.faq-item {
  background: var(--surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: 14px 16px;
  margin-bottom: 10px;
}
.faq-item summary {
  cursor: pointer;
  font-weight: 500;
  font-size: 14.5px;
  list-style: none;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.faq-item summary::-webkit-details-marker { display: none; }
.faq-item p { margin-top: 10px; font-size: 13.5px; color: var(--fg-2); line-height: 1.6; }

/* ---------- Footer ---------- */
.page-foot {
  padding: 18px 24px 24px;
  border-top: 1px solid var(--border-subtle);
  font-size: 12.5px;
  color: var(--fg-3);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-wrap: wrap;
  gap: 8px 18px;
}
.page-foot a:hover { color: var(--fg); text-decoration: underline; }

/* ---------- Toast ---------- */
.toast {
  position: fixed;
  bottom: 20px;
  right: 20px;
  z-index: 700;
  padding: 10px 16px;
  border-radius: var(--radius-lg);
  background: var(--surface-0);
  border: 1px solid var(--border-medium);
  box-shadow: var(--shadow-lg);
  font-size: 13.5px;
  color: var(--fg);
  opacity: 0;
  transform: translateY(10px);
  pointer-events: none;
  transition: opacity 0.18s ease, transform 0.18s ease;
}
.toast.show { opacity: 1; transform: translateY(0); }
.toast.ok { border-color: var(--success-dot); }
.toast.err { border-color: var(--error-dot); }

@media (max-width: 820px) {
  .docs-grid { grid-template-columns: 1fr; }
  .docs-toc { position: static; }
  .workspace { padding: 14px 12px 24px; }
  .topbar { padding: 0 12px; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { transition-duration: 0.01ms !important; animation-duration: 0.01ms !important; }
}
"""


def render_topbar(active="dashboard", is_online=True, extra_right_html=""):
    dot_cls = "status-dot" if is_online else "status-dot offline"
    links = [
        ("dashboard", "/", "Dashboard", "home"),
        ("settings", "/settings", "Settings", "settings"),
        ("help", "/help", "Help", "help"),
    ]
    nav_parts = []
    for key, href, label, icon in links:
        cls_attr = ' class="active" aria-current="page"' if active == key else ""
        nav_parts.append(f'<a href="{href}"{cls_attr}>{render_svg(icon, 15)}<span>{label}</span></a>')
    nav_html = "".join(nav_parts)
    return f"""
    <header class="topbar">
      <div style="display:flex;align-items:center;gap:14px;">
        <a href="/" class="brand-link" aria-label="KYOKO Home">
          <img src="{KYOKO_LOGO_DATA_URI}" width="26" height="26" alt="KYOKO">
          <span>KYOKO</span>
          <span id="kyokoStatusDot" class="{dot_cls}" title="Engine status" aria-label="Engine status"></span>
        </a>
        <nav class="top-nav" aria-label="Primary navigation">{nav_html}</nav>
      </div>
      <div class="top-right">
        {extra_right_html}
        <button type="button" id="themeToggleBtn" class="icon-btn" title="Toggle light or dark theme" aria-label="Toggle theme">
          {render_svg("sun", 16)}
        </button>
      </div>
    </header>
    """


def render_footer():
    return """
    <footer class="page-foot">
      <a href="/">Dashboard</a>
      <a href="/settings">Settings</a>
      <a href="/help">Help</a>
      <a href="/privacy">Privacy</a>
      <a href="/terms">Terms</a>
      <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">GitHub</a>
    </footer>
    """


def render_theme_boot_script(default_theme="dark"):
    return f"""
    <script>
      (function() {{
        const saved = localStorage.getItem("kyoko_theme") || "{escape(default_theme)}";
        if (saved === "dark") document.documentElement.classList.add("dark");
        else document.documentElement.classList.remove("dark");
        window.__kyokoBindTheme = function() {{
          const btn = document.getElementById("themeToggleBtn");
          if (!btn) return;
          btn.addEventListener("click", function() {{
            const isDark = document.documentElement.classList.toggle("dark");
            localStorage.setItem("kyoko_theme", isDark ? "dark" : "light");
          }});
        }};
        if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", window.__kyokoBindTheme);
        else window.__kyokoBindTheme();
      }})();
    </script>
    """
