# kyoko/ui_css_docs.py — Help center, legal pages, and unified mobile Info Hub styling.

CSS_DOCS = r"""
.doc-util-bar { position: sticky; top: 0; z-index: 50; display: flex; align-items: center; justify-content: space-between; gap: 16px; height: 62px; padding: 0 28px; background: color-mix(in srgb, var(--bg-canvas) 88%, transparent); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); border-bottom: 1px solid var(--border-hairline); }
.doc-util-left, .doc-util-right { display: flex; align-items: center; gap: 10px; }
.doc-brand { display: inline-flex; align-items: center; gap: 10px; text-decoration: none; color: var(--ink-primary); }
.doc-brand .sb-wordmark { font-size: 23px; }
.doc-brand-sub { padding-left: 12px; margin-left: 2px; border-left: 1px solid var(--border-subtle); font-size: 13.5px; color: var(--ink-muted); }
.doc-nav { display: flex; align-items: center; gap: 2px; }
.doc-back-btn, .doc-switch, .doc-topbar-title { display: none; }
.doc-nav a { display: inline-flex; align-items: center; height: 34px; padding: 0 12px; border-radius: var(--rad-sm); color: var(--ink-secondary); font-size: 14px; text-decoration: none; transition: background-color 120ms, color 120ms; }
.doc-nav a:hover { background: var(--hover); color: var(--ink-primary); }
.doc-nav a.active { color: var(--ink-primary); font-weight: 500; background: var(--bg-surface-2); }

/* Unified Info Hub (hidden on desktop except /info, primary view on mobile) */
.m-info-hub { display: none; }
body[data-page="info"] .m-info-hub { display: flex; flex-direction: column; max-width: 740px; margin: 24px auto 64px; padding: 0 20px; gap: 14px; }
.m-info-tabs { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 4px; padding: 4px; border-radius: 999px; background: var(--bg-surface-1, #1C1C1C); border: 1px solid var(--border-hairline); }
.m-info-tab { height: 38px; border: 0; border-radius: 999px; background: transparent; color: var(--ink-secondary); font: inherit; font-size: 13.5px; font-weight: 500; cursor: pointer; transition: background-color 160ms var(--ease-out), color 160ms var(--ease-out), transform 120ms var(--ease-out); }
.m-info-tab.is-active { background: #2D2D2D; color: #F5F5F5; font-weight: 600; }
html[data-theme="light"] .m-info-tab.is-active { background: #FFFFFF; color: #141413; box-shadow: 0 1px 4px rgba(0, 0, 0, 0.08); }
.m-info-tab:active { transform: scale(0.96); }
.m-info-sheet { display: flex; flex-direction: column; gap: 14px; padding: 18px 16px 28px; border-radius: 24px; background: var(--bg-surface, #161616); border: 1px solid var(--border-hairline); }
.m-info-search-wrap { display: flex; align-items: center; gap: 10px; height: 44px; padding: 0 14px; border-radius: 999px; background: var(--bg-surface-2, #222222); color: var(--ink-muted); }
.m-info-search-wrap input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font: inherit; font-size: 15px; }
.m-info-search-wrap input::placeholder { color: var(--ink-muted); }
.m-info-sec-label { padding: 4px 4px 8px; font-size: 13px; font-weight: 600; color: var(--ink-muted); }
.m-info-group { display: flex; flex-direction: column; gap: 2px; }
.m-info-card { background: var(--bg-surface-1, #1C1C1C); border-radius: 4px; overflow: hidden; transition: background-color 140ms var(--ease-out); }
.m-info-card:first-child { border-top-left-radius: 20px; border-top-right-radius: 20px; }
.m-info-card:last-child { border-bottom-left-radius: 20px; border-bottom-right-radius: 20px; }
.m-info-sum { list-style: none; display: flex; align-items: center; gap: 12px; min-height: 54px; padding: 14px 16px; cursor: pointer; -webkit-user-select: none; user-select: none; }
.m-info-sum::-webkit-details-marker { display: none; }
.m-info-ico { display: inline-grid; place-items: center; width: 32px; height: 32px; border-radius: 50%; background: rgba(255, 255, 255, 0.06); color: var(--ink-primary); flex: none; }
html[data-theme="light"] .m-info-ico { background: rgba(20, 20, 19, 0.06); }
.m-info-title { flex: 1; min-width: 0; font-size: 15.5px; font-weight: 500; color: var(--ink-primary); }
.m-info-chev { display: inline-flex; color: var(--ink-muted); transition: transform 200ms var(--ease-sheet-in); }
.m-info-card[open] .m-info-chev { transform: rotate(180deg); }
.m-info-body { padding: 0 16px 16px 60px; font-size: 14px; line-height: 1.6; color: var(--ink-secondary); }
.m-info-body p { margin: 0 0 8px; }
.m-info-body p:last-child { margin-bottom: 0; }
.m-info-body a { color: #6EA8FE; text-decoration: underline; text-underline-offset: 3px; }

@media (max-width: 899px) {
  /* Claude-style utility bar: circular back | centred page title | circular page-switch kebab */
  .doc-util-bar { display: grid; grid-template-columns: 44px minmax(0, 1fr) 44px; align-items: center; height: auto; min-height: 56px; gap: 8px; padding: calc(8px + env(safe-area-inset-top, 0px)) 12px 8px; background: var(--bg-canvas); border: 0; -webkit-backdrop-filter: none; backdrop-filter: none; }
  .doc-util-left, .doc-nav, .doc-brand-sub, .doc-desktop-view, .legal-back { display: none !important; }
  .doc-back-btn, .doc-switch-btn { display: inline-grid; place-items: center; width: 44px; height: 44px; border-radius: 50%; background: var(--bg-surface-2); border: 0; color: var(--ink-primary); }
  .doc-topbar-title { display: block; min-width: 0; text-align: center; font-size: 17px; font-weight: 600; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .doc-switch { display: inline-flex; justify-self: end; }
  .m-info-hub { display: flex; flex-direction: column; flex: 1; gap: 12px; padding: 6px 0 0; min-height: calc(100dvh - 64px); }
  .m-info-tabs { margin: 0 14px; }
  .m-info-sheet { flex: 1; border-radius: 24px 24px 0 0; border-bottom: 0; border-left: 0; border-right: 0; padding: 18px 16px calc(32px + env(safe-area-inset-bottom, 0px)); }
  .legal-wrap { padding: 28px 16px 64px; }
  .legal-sticky-toc { top: 60px; }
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
@media print { .doc-util-bar, .legal-sticky-toc, .page-foot, .legal-top { display: none !important; } body { background: #fff; color: #000; } }
"""

UI_CSS_DOCS = CSS_DOCS
