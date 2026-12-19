# kyoko/ui_css_docs.py — Help center and legal pages: top bar, hero search, topic cards,
# three-column article layout, serif legal prose, metadata strip, sticky contents menu and print rules.

CSS_DOCS = r"""
.doc-util-bar { position: sticky; top: 0; z-index: 50; display: flex; align-items: center; justify-content: space-between; gap: 16px; height: 62px; padding: 0 28px; background: color-mix(in srgb, var(--bg-canvas) 88%, transparent); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); border-bottom: 1px solid var(--border-hairline); }
.doc-util-left, .doc-util-right { display: flex; align-items: center; gap: 10px; }
.doc-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; color: var(--ink-primary); }
.doc-brand .sb-wordmark { font-size: 23px; }
.doc-brand-sub { padding-left: 12px; margin-left: 2px; border-left: 1px solid var(--border-subtle); font-size: 13.5px; color: var(--ink-muted); }
.doc-nav { display: flex; align-items: center; gap: 2px; }
.doc-back-btn, .doc-switch, .doc-topbar-title { display: none; }
.doc-util-bar { justify-content: space-between; }
.doc-nav a { display: inline-flex; align-items: center; height: 34px; padding: 0 12px; border-radius: var(--rad-sm); color: var(--ink-secondary); font-size: 14px; text-decoration: none; transition: background-color 120ms, color 120ms; }
.doc-nav a:hover { background: var(--hover); color: var(--ink-primary); }
.doc-nav a.active { color: var(--ink-primary); font-weight: 500; background: var(--bg-surface-2); }
@media (max-width: 899px) {
  /* Claude-style utility bar: circular back | centred page title | circular page-switch kebab */
  .doc-util-bar { display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px; align-items: center; height: auto; min-height: 56px; gap: 8px; padding: calc(8px + env(safe-area-inset-top, 0px)) 12px 8px; background: var(--bg-canvas); border: 0; }
  .doc-util-left, .doc-nav, .doc-brand-sub { display: none; }
  .doc-back-btn, .doc-switch-btn { display: inline-grid; place-items: center; width: 44px; height: 44px; border-radius: 50%; background: var(--bg-surface-2); border: 0; color: var(--ink-primary); }
  .doc-topbar-title { display: block; min-width: 0; text-align: center; font-size: 17px; font-weight: 600; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .doc-switch { display: inline-flex; justify-self: end; }
  .legal-wrap { padding: 28px 16px 64px; }
  .legal-sticky-toc { top: 0; }
  .cookie-tbl { display: block; overflow-x: auto; -webkit-overflow-scrolling: touch; }
}

.help-hero { max-width: 760px; margin: 0 auto; padding: 64px 24px 40px; text-align: center; }
.help-hero h1 { font-family: var(--font-serif); font-size: clamp(2.2rem, 4.6vw, 3.2rem); font-weight: 500; line-height: 1.08; letter-spacing: -0.025em; margin-bottom: 14px; }
.help-hero p { font-size: 16.5px; color: var(--ink-secondary); margin-bottom: 26px; }
.help-search { display: flex; align-items: center; gap: 10px; height: 52px; max-width: 580px; margin: 0 auto; padding: 0 16px; border: 1px solid var(--border-medium); border-radius: var(--rad-xl); background: var(--bg-surface); color: var(--ink-muted); box-shadow: var(--shadow-sm); transition: border-color 140ms, box-shadow 140ms; }
.help-search:focus-within { border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-ring); }
.help-search input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font: inherit; font-size: 15px; }
.help-search input::placeholder { color: var(--ink-muted); }
.help-search .clear { display: none; place-items: center; width: 26px; height: 26px; border: 0; border-radius: 7px; background: none; color: var(--ink-muted); cursor: pointer; }
.help-search.has-value .clear { display: inline-grid; }
.help-search .clear:hover { background: var(--hover); color: var(--ink-primary); }
.help-wrap { max-width: 1180px; margin: 0 auto; padding: 0 28px 80px; }
.help-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin-bottom: 56px; }
.help-card { display: flex; flex-direction: column; gap: 6px; padding: 22px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); color: inherit; text-decoration: none; transition: border-color 140ms, background-color 140ms, transform 140ms var(--ease); }
.help-card:hover { border-color: var(--border-strong); background: var(--bg-surface-1); transform: translateY(-1px); }
.help-card-ico { display: grid; place-items: center; width: 40px; height: 40px; margin-bottom: 8px; border-radius: 12px; background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.help-card h3 { font-family: var(--font-serif); font-size: 20px; font-weight: 500; }
.help-card p { font-size: 13.5px; line-height: 1.55; color: var(--ink-secondary); }
.help-grid { display: grid; grid-template-columns: 210px minmax(0, 700px) 200px; gap: 40px; align-items: start; justify-content: space-between; }
.help-tree { position: sticky; top: 86px; display: flex; flex-direction: column; gap: 2px; }
.help-tree-head { padding: 0 10px 8px; font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.help-tree a { display: block; padding: 7px 10px; border-radius: var(--rad-sm); color: var(--ink-secondary); font-size: 13.5px; text-decoration: none; transition: background-color 120ms, color 120ms; }
.help-tree a:hover, .help-tree a.on { background: var(--bg-surface-2); color: var(--ink-primary); }
.help-art-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding-bottom: 14px; margin-bottom: 28px; border-bottom: 1px solid var(--border-hairline); font-size: 12.5px; color: var(--ink-muted); }
.help-toc-col { position: sticky; top: 86px; }
.toc-title { margin-bottom: 8px; font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.help-toc-col .toc { display: flex; flex-direction: column; gap: 7px; padding-left: 14px; border-left: 1px solid var(--border-subtle); }
.help-toc-col .toc a { font-size: 13px; line-height: 1.4; color: var(--ink-muted); text-decoration: none; transition: color 120ms; }
.help-toc-col .toc a:hover, .help-toc-col .toc a.on { color: var(--ink-primary); }
.help-toc-col .toc a.on { font-weight: 500; }
@media (max-width: 1080px) { .help-grid { grid-template-columns: 200px minmax(0, 1fr); } .help-toc-col { display: none; } }
@media (max-width: 820px) { .help-grid { grid-template-columns: minmax(0, 1fr); } .help-tree { display: none; } .help-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } .help-wrap { padding: 0 16px 56px; } }
@media (max-width: 560px) { .help-cards { grid-template-columns: minmax(0, 1fr); } .help-hero { padding-top: 40px; } }

.doc section { margin-bottom: 48px; scroll-margin-top: 86px; }
.doc h2 { margin-bottom: 14px; font-family: var(--font-serif); font-size: 28px; font-weight: 500; letter-spacing: -0.015em; line-height: 1.2; }
.doc h3 { margin: 24px 0 8px; font-size: 16px; font-weight: 600; }
.doc p, .doc li { font-size: 15.5px; line-height: 1.7; color: var(--ink-secondary); }
.doc p { margin-bottom: 14px; }
.doc strong { color: var(--ink-primary); font-weight: 600; }
.doc ul { display: flex; flex-direction: column; gap: 8px; margin: 0 0 16px; padding-left: 22px; }
.doc a { color: var(--accent-brand-ink); text-decoration: underline; text-underline-offset: 3px; }
.doc a:hover { color: var(--ink-primary); }
.doc-code { margin: 16px 0 20px; border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-sidebar); overflow: hidden; }
.doc-code-head { display: flex; align-items: center; justify-content: space-between; padding: 6px 8px 6px 14px; border-bottom: 1px solid var(--border-hairline); font-size: 12px; color: var(--ink-muted); }
.doc-code pre { margin: 0; padding: 14px 16px; overflow-x: auto; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.6; color: var(--ink-primary); }
.doc-callout { display: flex; gap: 12px; margin: 18px 0; padding: 14px 16px; border: 1px solid color-mix(in srgb, var(--accent-focus) 28%, transparent); border-radius: var(--rad-lg); background: var(--accent-focus-soft); }
.doc-callout svg { flex: none; margin-top: 2px; color: var(--accent-focus); }
.doc-callout-title { margin-bottom: 2px; font-size: 14px; font-weight: 600; }
.doc-callout-text { font-size: 13.5px; line-height: 1.55; color: var(--ink-secondary); }

.legal-wrap { max-width: 740px; margin: 0 auto; padding: 48px 24px 88px; }
.legal-top { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 12px; margin-bottom: 26px; }
.legal-back { display: inline-flex; align-items: center; gap: 6px; font-size: 13.5px; color: var(--ink-secondary); text-decoration: none; }
.legal-back:hover { color: var(--ink-primary); }
.legal-nav-links { display: inline-flex; align-items: center; gap: 4px; }
.legal-nav-links a { padding: 5px 11px; border-radius: var(--rad-pill); font-size: 13px; color: var(--ink-muted); text-decoration: none; }
.legal-nav-links a:hover { color: var(--ink-primary); }
.legal-nav-links a.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.legal-h1 { margin-bottom: 30px; font-family: var(--font-serif); font-size: clamp(2.3rem, 5vw, 3.3rem); font-weight: 500; line-height: 1.06; letter-spacing: -0.03em; }
.legal-meta { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 16px; padding: 18px 0 24px; border-top: 1px solid var(--border-hairline); }
.legal-meta-k { margin-bottom: 4px; font-size: 12px; color: var(--ink-muted); }
.legal-meta-v { font-size: 13.5px; font-weight: 500; }
.legal-print-btn { padding: 0; border: 0; background: none; color: var(--accent-brand-ink); font-size: 13.5px; font-weight: 500; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }
@media (max-width: 760px) { .legal-meta { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.legal-sticky-toc { position: sticky; top: 62px; z-index: 25; margin-bottom: 40px; background: var(--bg-canvas); border-top: 1px solid var(--border-hairline); border-bottom: 1px solid var(--border-hairline); }
.legal-toc-btn { display: flex; align-items: center; justify-content: space-between; gap: 12px; width: 100%; height: 48px; padding: 0; border: 0; background: transparent; color: var(--ink-primary); font-size: 13.5px; font-weight: 500; cursor: pointer; }
.legal-toc-menu { position: absolute; left: 0; right: 0; top: calc(100% + 4px); padding: 6px; border-radius: var(--rad-lg); background: var(--bg-surface); box-shadow: var(--shadow-popover); opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px); transition: opacity 140ms, transform 140ms, visibility 140ms; }
.legal-toc-menu[data-open="true"] { opacity: 1; visibility: visible; pointer-events: auto; transform: none; }
.legal-toc-menu .toc { display: flex; flex-direction: column; gap: 2px; }
.legal-toc-menu .toc a { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: var(--rad-sm); font-size: 13.5px; color: var(--ink-secondary); text-decoration: none; }
.legal-toc-menu .toc a:hover, .legal-toc-menu .toc a.on { background: var(--hover); color: var(--ink-primary); }
.legal-prose.doc p, .legal-prose.doc li { font-family: var(--font-serif); font-size: 17.5px; line-height: 1.65; color: var(--ink-primary); opacity: 0.92; }
.legal-prose.doc h2 { font-size: 27px; }
.doc .btn { font-family: var(--font-sans); }
.cookie-tbl { width: 100%; margin: 18px 0 20px; border-collapse: collapse; font-size: 14px; }
.cookie-tbl th, .cookie-tbl td { padding: 12px 10px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--border-hairline); }
.cookie-tbl th { font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.cookie-tbl td:first-child { width: 32%; font-weight: 500; color: var(--ink-primary); }
.cookie-tbl td { font-family: var(--font-sans); font-size: 14px; color: var(--ink-secondary); }
@media print { .doc-util-bar, .legal-sticky-toc, .page-foot, .legal-top { display: none !important; } body { background: #fff; color: #000; } }
/* Section 10: Mobile cleanup for standalone Help, Privacy, Terms, Security pages */
@media (max-width: 899px) {
  .legal-back,
  .legal-nav-links,
  [data-open-cookies],
  .cookie-tbl,
  .cookie-notice,
  #cookieBanner { display: none !important; }
}

/* Section 11: Unified Info Page (Claude dark tokens, curved sheet, collapsing header, Capabilities cards) */
.info-page {
  --info-bg: #0b0b0b;
  --info-surface: #1a1a1a;
  --info-card: #1f1f1f;
  --info-control: #2a2a2a;
  --info-border: #2a2a2a;
  --info-text: #f2f2f2;
  --info-muted: #9b9b9b;
  --info-accent: #4c8df6;
  --info-accent-tint: #2a3548;
  display: flex;
  flex-direction: column;
  height: 100dvh;
  max-width: 680px;
  margin: 0 auto;
  background: var(--info-bg);
  color: var(--info-text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  overflow: hidden;
}
html[data-theme="light"] .info-page {
  --info-bg: var(--bg-canvas);
  --info-surface: var(--bg-surface);
  --info-card: var(--bg-surface-1);
  --info-control: var(--bg-surface-2);
  --info-border: var(--border-subtle);
  --info-text: var(--ink-primary);
  --info-muted: var(--ink-muted);
}
body[data-page="info"] {
  background: #0b0b0b;
  overflow: hidden;
}
html[data-theme="light"] body[data-page="info"] {
  background: var(--bg-canvas);
}
.info-topbar {
  display: grid;
  grid-template-columns: 50px minmax(0, 1fr) 50px;
  align-items: center;
  padding: calc(10px + env(safe-area-inset-top, 0px)) 18px 6px;
  flex: none;
}
.info-back-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 50px;
  height: 50px;
  border-radius: 50%;
  background: var(--info-control);
  color: var(--info-text);
  text-decoration: none;
  touch-action: manipulation;
  transition: transform 150ms cubic-bezier(.2, 0, 0, 1), background-color 150ms;
}
.info-back-btn:active { transform: scale(0.94); background: #555555; }
.info-bar-title {
  text-align: center;
  font-size: 19px;
  font-weight: 600;
  color: var(--info-text);
  opacity: 0;
  will-change: transform, opacity;
}
.info-hero {
  padding: 6px 22px 16px;
  flex: none;
  transform-origin: left top;
  will-change: transform, opacity;
}
.info-large-title {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  font-size: 40px;
  font-weight: 700;
  letter-spacing: -0.025em;
  line-height: 1.08;
  color: var(--info-text);
}
.info-hero-sub {
  margin: 4px 0 0;
  font-size: 14px;
  color: var(--info-muted);
}
.info-sheet {
  flex: 1 1 auto;
  min-height: 0;
  display: flex;
  flex-direction: column;
  background: var(--info-surface);
  border-top: 1px solid var(--info-border);
  border-radius: 28px 28px 0 0;
  overflow: hidden;
  isolation: isolate;
  clip-path: border-box;
}
.info-tabs-wrap {
  padding: 14px 16px 10px;
  flex: none;
}
.info-tabs {
  position: relative;
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  padding: 4px;
  border-radius: 999px;
  background: var(--info-card);
  border: 1px solid var(--info-border);
}
.info-tab-pill {
  position: absolute;
  top: 4px;
  bottom: 4px;
  left: 0;
  border-radius: 999px;
  background: var(--info-accent-tint);
  transition: transform 220ms cubic-bezier(.2, 0, 0, 1), width 220ms cubic-bezier(.2, 0, 0, 1);
  pointer-events: none;
  will-change: transform;
}
.info-tab {
  position: relative;
  z-index: 1;
  height: 40px;
  border: 0;
  border-radius: 999px;
  background: transparent;
  color: var(--info-muted);
  font-size: 13.5px;
  font-weight: 600;
  cursor: pointer;
  touch-action: manipulation;
  transition: color 180ms cubic-bezier(.2, 0, 0, 1);
}
.info-tab.is-active { color: var(--info-accent); }
.info-scroll {
  flex: 1 1 auto;
  min-height: 0;
  overflow-y: auto;
  overscroll-behavior-y: contain;
  -webkit-overflow-scrolling: touch;
  padding: 4px 16px calc(28px + env(safe-area-inset-bottom, 0px));
  scrollbar-width: none;
}
.info-scroll::-webkit-scrollbar { display: none; }
.info-panel {
  opacity: 0;
  transform: translate3d(0, 6px, 0);
  transition: opacity 220ms cubic-bezier(0, 0, 0, 1), transform 220ms cubic-bezier(0, 0, 0, 1);
}
.info-panel.is-entering {
  opacity: 1;
  transform: translate3d(0, 0, 0);
}
.info-search-pill {
  display: flex;
  align-items: center;
  gap: 10px;
  height: 50px;
  padding: 0 16px;
  margin-bottom: 14px;
  border-radius: 999px;
  background: var(--info-control);
  color: var(--info-muted);
}
.info-search-pill input {
  flex: 1;
  min-width: 0;
  border: 0;
  outline: 0;
  background: transparent;
  color: var(--info-text);
  font-size: 15px;
}
.info-search-pill input::placeholder { color: var(--info-muted); }
.info-search-clear {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 32px;
  height: 32px;
  border: 0;
  border-radius: 50%;
  background: transparent;
  color: var(--info-muted);
}
.info-meta-strip {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px 10px;
  font-size: 12.5px;
  color: var(--info-muted);
}
.info-sec-label {
  padding: 6px 12px 8px;
  font-size: 13px;
  font-weight: 600;
  color: var(--info-muted);
}
.info-card-group {
  display: flex;
  flex-direction: column;
  gap: 3px;
}
.info-card {
  background: var(--info-card);
  border-radius: 24px;
  overflow: hidden;
  transition: background-color 150ms;
}
.info-card-head {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px;
  list-style: none;
  cursor: pointer;
  touch-action: manipulation;
  user-select: none;
}
.info-card-head::-webkit-details-marker { display: none; }
.info-card-ico {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--info-control);
  color: var(--info-text);
  flex: none;
}
.info-card-titles {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.info-card-title {
  font-size: 16.5px;
  font-weight: 600;
  color: var(--info-text);
  line-height: 1.25;
}
.info-card-sub {
  font-size: 13px;
  color: var(--info-muted);
  line-height: 1.35;
}
.info-card-chev {
  color: var(--info-muted);
  flex: none;
  transition: transform 200ms cubic-bezier(.2, 0, 0, 1);
}
.info-card[open] .info-card-chev { transform: rotate(180deg); color: var(--info-accent); }
.info-card-body {
  padding: 0 18px 18px 70px;
  font-size: 14.5px;
  line-height: 1.6;
  color: #d0d0d0;
}
html[data-theme="light"] .info-card-body { color: var(--ink-secondary); }
.info-card-body p { margin: 0 0 10px; }
.info-card-body p:last-child { margin-bottom: 0; }
.info-card-body ul { margin: 0 0 10px; padding-left: 18px; display: flex; flex-direction: column; gap: 6px; }
.info-card-body a { color: var(--info-accent); text-decoration: none; font-weight: 500; }
.info-empty {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  padding: 48px 16px;
  text-align: center;
  color: var(--info-muted);
}
.info-empty-ico {
  width: 56px;
  height: 56px;
  border-radius: 50%;
  background: var(--info-control);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--info-text);
}
@media (prefers-reduced-motion: reduce) {
  .info-tab-pill, .info-panel, .info-card-chev, .info-back-btn { transition: none !important; }
}

"""

UI_CSS_DOCS = CSS_DOCS
