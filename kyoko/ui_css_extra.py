# kyoko/ui_css_extra.py — Editorial Homepage nav/hero/bento/dark footer, Help Center 3-column docs,
# and Anthropic-style Legal pages (720px serif prose, 5-column metadata strip, sticky TOC bar).

CSS_EXTRA = r"""
/* ---------- Homepage-Only Borderless Editorial Nav ---------- */
.home-nav {
  position: sticky; top: 0; z-index: var(--z-sticky); height: 72px;
  background: transparent; border-bottom: 1px solid transparent;
  transition: background-color var(--dur-med) var(--ease-in-out), border-color var(--dur-med) var(--ease-in-out), backdrop-filter var(--dur-med);
}
.home-nav.scrolled {
  background: rgba(20, 20, 19, 0.86); backdrop-filter: blur(12px);
  border-bottom-color: var(--border-hairline);
}
html:not(.dark) .home-nav.scrolled { background: rgba(250, 249, 245, 0.88); }
.home-nav-inner {
  max-width: 1160px; height: 100%; margin: 0 auto; padding: 0 24px;
  display: flex; align-items: center; justify-content: space-between; gap: 20px;
}
.home-nav-brand {
  display: inline-flex; align-items: center; gap: 9px;
  font-family: var(--font-display); font-size: 20px; font-weight: 500; letter-spacing: -0.015em; color: var(--ink-primary);
}
.home-nav-links { display: flex; align-items: center; gap: 22px; font-size: 14px; color: var(--ink-secondary); }
.home-nav-links a { transition: color var(--dur-fast) var(--ease-in-out); }
.home-nav-links a:hover { color: var(--ink-primary); }
.home-nav-cta { border-radius: var(--rad-pill); padding: 0 18px; height: 36px; }
@media (max-width: 640px) { .home-nav-links { display: none; } }

/* ---------- Editorial Homepage Hero & Bento ---------- */
.hm { max-width: 1120px; margin: 0 auto; padding: 0 24px 80px; }
.home-hero, .hm-hero { max-width: 960px; margin: 0 auto; padding: 84px 0 56px; }
.home-hero h1, .hm-h1 {
  font-family: var(--font-display); font-size: clamp(2.15rem, 4.4vw, 3.35rem); font-weight: 400;
  line-height: 1.1; letter-spacing: -0.025em; color: var(--ink-primary); margin-bottom: 18px;
}
.hm-lead { font-size: 17px; line-height: 1.6; color: var(--ink-secondary); max-width: 54ch; margin-bottom: 28px; }
.hm-cta { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.home-bento { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px; margin: 28px 0 48px; }
@media (max-width: 820px) { .home-bento { grid-template-columns: 1fr; } .home-hero, .hm-hero { padding: 48px 0 36px; } }
.home-bento-card {
  background: var(--bg-surface); border: 1px solid var(--border-hairline);
  border-radius: var(--rad-xl); padding: 26px; display: flex; flex-direction: column; gap: 10px;
  transition: border-color var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out);
}
.home-bento-card:hover { border-color: var(--border-subtle); }
.home-bento-card h3 { font-family: var(--font-display); font-size: 20px; font-weight: 400; color: var(--ink-primary); }
.home-bento-card p { font-size: 13.5px; line-height: 1.58; color: var(--ink-secondary); }

.hm-sec { padding: 40px 0 8px; }
.hm-sec-title { font-family: var(--font-display); font-size: clamp(24px, 3vw, 32px); font-weight: 400; letter-spacing: -0.02em; }
.hm-sec-sub { font-size: 14.5px; color: var(--ink-secondary); margin-top: 6px; max-width: 58ch; }
.faq { display: flex; flex-direction: column; gap: 8px; }
.faq details { background: var(--bg-surface); border: 1px solid var(--border-hairline); border-radius: var(--rad-lg); overflow: hidden; }
.faq summary { cursor: pointer; padding: 14px 16px; font-size: 14px; font-weight: 500; list-style: none; display: flex; align-items: center; justify-content: space-between; gap: 12px; color: var(--ink-primary); }
.faq summary::-webkit-details-marker { display: none; }
.faq summary svg { color: var(--ink-muted); flex-shrink: 0; transition: transform var(--dur-med) var(--ease-out); }
.faq details[open] summary svg { transform: rotate(180deg); }
.faq .faq-body { padding: 0 16px 14px; font-size: 13.5px; color: var(--ink-secondary); line-height: 1.6; }

/* ---------- Homepage-Only Dark #141413 4-Column Anthropic Footer ---------- */
.home-foot {
  margin-top: auto; background: #141413; color: #ecebe6;
  border-top: 1px solid rgba(255, 255, 255, 0.08); padding: 56px 24px 44px;
}
.home-foot-inner { max-width: 1120px; margin: 0 auto; }
.home-foot-cols { display: grid; grid-template-columns: 1.4fr repeat(3, minmax(0, 1fr)); gap: 32px; }
@media (max-width: 820px) { .home-foot-cols { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 520px) { .home-foot-cols { grid-template-columns: 1fr; } }
.home-foot-wordmark { display: inline-flex; align-items: center; gap: 9px; font-family: var(--font-display); font-size: 19px; color: #ecebe6; margin-bottom: 10px; }
.home-foot-copy { font-size: 13px; color: #a3a198; line-height: 1.55; max-width: 30ch; margin-bottom: 14px; }
.home-foot-legal-copy { font-size: 12px; color: #74726a; }
.home-foot-col h4 { font-size: 12px; font-weight: 600; letter-spacing: 0.03em; color: #ecebe6; margin-bottom: 12px; }
.home-foot-col ul { list-style: none; display: flex; flex-direction: column; gap: 8px; }
.home-foot-col a, .home-foot-col button { font-size: 13px; color: #a3a198; transition: color var(--dur-fast) var(--ease-in-out); text-align: left; }
.home-foot-col a:hover, .home-foot-col button:hover { color: #ecebe6; }

/* ---------- Docs & Legal Utility Bar + Subtle Docs Footer ---------- */
.docs-topbar {
  position: sticky; top: 0; z-index: var(--z-sticky); height: 60px;
  background: var(--bg-canvas); border-bottom: 1px solid var(--border-hairline);
}
.docs-topbar-inner {
  max-width: 1160px; height: 100%; margin: 0 auto; padding: 0 24px;
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
}
.docs-topbar-l, .docs-topbar-r { display: flex; align-items: center; gap: 10px; }
.docs-back { display: inline-flex; align-items: center; gap: 5px; font-size: 13px; color: var(--ink-secondary); transition: color var(--dur-fast) var(--ease-in-out); }
.docs-back:hover { color: var(--ink-primary); }
.docs-sep { color: var(--ink-muted); font-size: 12px; }
.docs-brand-tag { font-family: var(--font-display); font-size: 15px; color: var(--ink-primary); }
.docs-search-btn { gap: 8px; color: var(--ink-secondary); }
.docs-foot { margin-top: auto; border-top: 1px solid var(--border-hairline); padding: 18px 24px; }
.docs-foot-inner { max-width: 1160px; margin: 0 auto; display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap; font-size: 12.5px; color: var(--ink-muted); }
.docs-foot-brand { font-family: var(--font-display); font-size: 14px; color: var(--ink-secondary); }
.docs-foot-links { display: flex; align-items: center; gap: 16px; flex-wrap: wrap; }
.docs-foot-links a:hover, .docs-foot-links button:hover { color: var(--ink-primary); }

/* ---------- Help Center & Legal Pages (Anthropic Legal + Support.claude) ---------- */
.docs-shell { max-width: 1120px; margin: 0 auto; padding: 40px 24px 80px; }
.docs-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
@media (max-width: 820px) { .docs-cards { grid-template-columns: 1fr; } }
.docs-card {
  padding: 22px; border-radius: var(--rad-lg); background: var(--bg-surface);
  border: 1px solid var(--border-hairline); display: flex; flex-direction: column; gap: 8px;
  transition: border-color var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out);
}
.docs-card:hover { border-color: var(--border-subtle); background: var(--bg-surface-2); }
.docs-card h3 { font-family: var(--font-display); font-size: 18px; font-weight: 400; color: var(--ink-primary); }
.docs-card p { font-size: 13px; color: var(--ink-secondary); line-height: 1.55; }

.docs-layout { display: grid; grid-template-columns: 200px minmax(0, 1fr); gap: 40px; align-items: start; }
.toc-mobile { display: none; margin-bottom: 18px; }
@media (max-width: 860px) { .docs-layout { grid-template-columns: 1fr; gap: 20px; } .toc { display: none; } .toc-mobile { display: block; } }
.toc { position: sticky; top: 82px; display: flex; flex-direction: column; gap: 2px; border-left: 1px solid var(--border-hairline); padding-left: 12px; }
.toc-title { font-size: 11px; font-weight: 600; color: var(--ink-muted); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 6px; }
.toc a { font-size: 13px; color: var(--ink-secondary); padding: 5px 8px; border-radius: var(--rad-sm); transition: color var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out); }
.toc a:hover { color: var(--ink-primary); }
.toc a.on { color: var(--ink-primary); font-weight: 500; background: var(--bg-surface-2); }

.legal-shell { max-width: 720px; margin: 0 auto; padding: 48px 24px 96px; }
.legal-meta {
  display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px;
  padding: 14px 0; border-top: 1px solid var(--border-hairline); margin: 24px 0 28px;
}
@media (max-width: 760px) { .legal-meta { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 520px) { .legal-meta { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.legal-meta-k { font-size: 11px; color: var(--ink-muted); text-transform: uppercase; letter-spacing: 0.04em; }
.legal-meta-v { font-size: 13px; color: var(--ink-primary); margin-top: 3px; }
.legal-toc-bar {
  position: sticky; top: 60px; z-index: var(--z-sticky); height: 48px;
  background: var(--bg-canvas); border-top: 1px solid var(--border-hairline); border-bottom: 1px solid var(--border-hairline);
  display: flex; align-items: center; justify-content: space-between; margin-bottom: 32px;
}

.doc section { margin-bottom: 36px; scroll-margin-top: 116px; }
.doc h2 { font-size: 20px; font-weight: 600; letter-spacing: -0.015em; margin-bottom: 10px; color: var(--ink-primary); }
.doc h3 { font-size: 15px; font-weight: 600; margin: 16px 0 6px; color: var(--ink-primary); }
.doc p, .doc li { font-family: var(--font-display); font-size: 16px; color: var(--ink-primary); opacity: 0.92; line-height: 1.65; margin-bottom: 10px; }
.doc ul { padding-left: 20px; margin-bottom: 12px; }
.doc-code { margin: 14px 0; background: var(--bg-surface); border: 1px solid var(--border-hairline); border-radius: var(--rad-md); overflow: hidden; }
.doc-code-head { display: flex; align-items: center; justify-content: space-between; padding: 7px 12px; background: var(--bg-sidebar); border-bottom: 1px solid var(--border-hairline); font-size: 12px; color: var(--ink-muted); }
.doc-code pre { padding: 12px; font-size: 12.5px; overflow-x: auto; color: var(--ink-secondary); }
.doc-callout { display: flex; gap: 12px; padding: 14px 16px; border-radius: var(--rad-md); background: var(--bg-surface); border: 1px solid var(--border-subtle); margin: 14px 0; }
.doc-callout svg { color: var(--ink-secondary); flex-shrink: 0; margin-top: 2px; }
.doc-callout-title { font-size: 13.5px; font-weight: 600; color: var(--ink-primary); }
.doc-callout-text { font-size: 13px; color: var(--ink-secondary); margin-top: 2px; }

.nf { text-align: center; padding: 72px 0; display: flex; flex-direction: column; align-items: center; gap: 12px; }
.nf .code { font-family: var(--font-display); font-size: 64px; color: var(--accent-brand); line-height: 1; }

@media print {
  .sidebar, .scrim, .sb-mobile-btn, .home-nav, .docs-topbar, .toc, .toc-mobile, .legal-toc-bar, .home-foot, .docs-foot, .cookie-notice, .toast-container, .palette-bg { display: none !important; }
  body { background: #fff !important; color: #111 !important; }
  .docs-layout { display: block !important; }
}
"""
