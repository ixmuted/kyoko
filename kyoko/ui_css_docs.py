# kyoko/ui_css_docs.py — Modern Claude-style Help center and Legal pages:
# sticky #docTopbar, hero card, collapsible TOC card, FAQ accordions, and section cards.

CSS_DOCS = r"""
.doc-topbar { position: sticky; top: 0; z-index: 60; display: flex; align-items: center; justify-content: space-between; gap: 12px; height: 56px; padding: calc(env(safe-area-inset-top, 0px)) 16px 0; background: var(--bg-canvas); border-bottom: 1px solid var(--border-hairline); }
.doc-topbar-title { flex: 1; min-width: 0; text-align: center; font-family: var(--font-display); font-size: 17px; font-weight: 600; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.doc-back-btn { width: 38px; height: 38px; border-radius: 50%; background: var(--bg-surface-2); }

.doc-sheet { max-width: 780px; margin: 0 auto; padding: 20px 16px 72px; display: flex; flex-direction: column; gap: 14px; }
.doc-hero-card { padding: 24px 22px; border: 1px solid var(--border-subtle); border-radius: 22px; background: var(--bg-surface); display: flex; flex-direction: column; gap: 12px; }
.doc-hero-badge { align-self: flex-start; padding: 4px 10px; border-radius: 999px; background: var(--accent-brand-soft); color: var(--accent-brand-ink); font-size: 12px; font-weight: 600; }
.doc-hero-title { margin: 0; font-family: var(--font-display); font-size: clamp(26px, 5vw, 38px); font-weight: 500; line-height: 1.1; letter-spacing: -0.025em; }
.doc-hero-sub { margin: 0; font-size: 15px; line-height: 1.55; color: var(--ink-secondary); }
.doc-meta-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; padding-top: 14px; border-top: 1px solid var(--border-hairline); }
.doc-meta-k { font-size: 11.5px; color: var(--ink-muted); margin-bottom: 2px; }
.doc-meta-v { font-size: 13px; font-weight: 500; color: var(--ink-primary); }
.doc-link-btn { padding: 0; border: 0; background: none; color: var(--accent-brand-ink); font: inherit; font-weight: 500; text-decoration: underline; text-underline-offset: 3px; cursor: pointer; }

.help-search { display: flex; align-items: center; gap: 10px; height: 48px; width: 100%; padding: 0 14px; border: 1px solid var(--border-medium); border-radius: 14px; background: var(--bg-surface-1); color: var(--ink-muted); }
.help-search:focus-within { border-color: var(--accent-focus); }
.help-search input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font: inherit; font-size: 15px; }
.help-search .clear { display: none; place-items: center; width: 26px; height: 26px; border: 0; border-radius: 50%; background: none; color: var(--ink-muted); cursor: pointer; }
.help-search.has-value .clear { display: inline-grid; }

.doc-toc-card { border: 1px solid var(--border-subtle); border-radius: 18px; background: var(--bg-surface); overflow: hidden; }
.doc-toc-summary { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; font-size: 14px; font-weight: 600; color: var(--ink-primary); cursor: pointer; list-style: none; }
.doc-toc-summary::-webkit-details-marker { display: none; }
.doc-toc-card[open] .doc-toc-summary svg { transform: rotate(180deg); }
.doc-toc-list { display: flex; flex-direction: column; padding: 4px 10px 12px; border-top: 1px solid var(--border-hairline); }
.doc-toc-list a { display: flex; align-items: center; gap: 10px; padding: 9px 10px; border-radius: 10px; color: var(--ink-secondary); text-decoration: none; font-size: 14px; }
.doc-toc-list a:hover { background: var(--hover); color: var(--ink-primary); }
.doc-toc-num { font-family: var(--font-mono); font-size: 12px; color: var(--ink-muted); }

.doc-sections { display: flex; flex-direction: column; gap: 14px; }
.doc-section-card { padding: 20px 20px; border: 1px solid var(--border-subtle); border-radius: 20px; background: var(--bg-surface); scroll-margin-top: 72px; }
.doc-section-card h2 { margin: 0 0 12px; font-family: var(--font-display); font-size: 22px; font-weight: 500; line-height: 1.2; display: flex; align-items: baseline; gap: 8px; }
.doc-sec-num { font-family: var(--font-mono); font-size: 13px; color: var(--ink-muted); }
.doc p, .doc li { font-size: 15px; line-height: 1.65; color: var(--ink-secondary); }
.doc p { margin: 0 0 12px; }
.doc p:last-child { margin-bottom: 0; }
.doc ul { display: flex; flex-direction: column; gap: 8px; margin: 0 0 12px; padding-left: 20px; }
.doc strong { color: var(--ink-primary); font-weight: 600; }
.doc a { color: var(--accent-brand-ink); text-decoration: underline; text-underline-offset: 3px; }
.doc-code { margin: 12px 0; border: 1px solid var(--border-subtle); border-radius: 14px; background: var(--bg-surface-1); overflow: hidden; }
.doc-code-head { display: flex; align-items: center; justify-content: space-between; padding: 6px 8px 6px 14px; border-bottom: 1px solid var(--border-hairline); font-size: 12px; color: var(--ink-muted); }
.doc-code pre { margin: 0; padding: 12px 14px; overflow-x: auto; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.55; color: var(--ink-primary); }
.doc-callout { display: flex; gap: 12px; margin: 14px 0; padding: 14px 16px; border: 1px solid color-mix(in srgb, var(--accent-focus) 28%, transparent); border-radius: 14px; background: var(--accent-focus-soft); }
.doc-callout svg { flex: none; margin-top: 2px; color: var(--accent-focus); }
.doc-callout-title { margin-bottom: 2px; font-size: 14px; font-weight: 600; }
.doc-callout-text { font-size: 13.5px; line-height: 1.55; color: var(--ink-secondary); }

.doc-faq-group { display: flex; flex-direction: column; gap: 8px; }
.doc-faq-item { border: 1px solid var(--border-subtle); border-radius: 14px; background: var(--bg-surface-1); overflow: hidden; }
.doc-faq-item summary { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 16px; font-size: 14.5px; font-weight: 500; color: var(--ink-primary); cursor: pointer; list-style: none; }
.doc-faq-item summary::-webkit-details-marker { display: none; }
.doc-faq-item[open] summary svg { transform: rotate(180deg); }
.doc-faq-ans { padding: 0 16px 14px; font-size: 14px; line-height: 1.6; color: var(--ink-secondary); }

.cookie-tbl { width: 100%; margin: 14px 0; border-collapse: collapse; font-size: 13.5px; }
.cookie-tbl th, .cookie-tbl td { padding: 10px 8px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--border-hairline); }
.cookie-tbl th { font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.cookie-tbl td:first-child { width: 32%; font-weight: 500; color: var(--ink-primary); }
.cookie-tbl td { color: var(--ink-secondary); }

@media (max-width: 640px) {
  .doc-meta-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .doc-hero-card, .doc-section-card { padding: 18px 16px; }
  .cookie-tbl { display: block; overflow-x: auto; -webkit-overflow-scrolling: touch; }
}
@media print { .doc-topbar, .doc-toc-card, .page-foot { display: none !important; } body { background: #fff; color: #000; } }
"""

UI_CSS_DOCS = CSS_DOCS
