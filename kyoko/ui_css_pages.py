# kyoko/ui_css_pages.py — Page-specific styles for Home, Hub, Search drawer,
# Projects-style History, equal-column Upload, Settings, Folder Picker, and Docs.

CSS_PAGES = r"""
/* ---------- Hero & Home ---------- */
.hero { text-align: center; padding: 48px 0 28px; display: flex; flex-direction: column; align-items: center; gap: 12px; }
.hero-greeting-row { display: flex; align-items: center; justify-content: center; }
.hero-brand-display {
  display: inline-flex; align-items: center; gap: 14px;
  font-family: var(--font-serif); font-size: clamp(32px, 5vw, 44px); font-weight: 600;
  letter-spacing: 0.04em; color: var(--fg);
}
.hero-brand-icon img, .hero-brand-icon svg {
  width: 46px; height: 46px; border-radius: 12px; object-fit: cover; display: block;
}
.hero-title { font-family: var(--font-serif); font-size: clamp(28px, 4.2vw, 40px); font-weight: 400; letter-spacing: -0.02em; line-height: 1.18; }
.hero-sub { font-size: 15px; color: var(--fg-3); max-width: 52ch; }

.stats, .kpis { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; }
.kpis { margin-bottom: 18px; }
.upload-stats { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; margin-bottom: 18px; }
@media (max-width: 900px) { .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } .upload-stats { grid-template-columns: 1fr; } }
@media (max-width: 640px) { .stats, .kpis { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.stat {
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); padding: 14px 16px; display: flex; flex-direction: column; gap: 5px;
}
.stat-label { display: flex; align-items: center; justify-content: space-between; font-size: 12px; color: var(--fg-3); }
.stat-value { font-size: 20px; font-weight: 600; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; }
.stat-value.sm { font-size: 14.5px; font-weight: 500; }
.stat-value.acc { color: var(--accent); }
.stat-value.ok { color: var(--ok); }
.stat-sub { font-size: 11.5px; color: var(--fg-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kpi-spark { width: 100%; height: 34px; margin-top: 2px; }

.ws-grid, .features-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 900px) { .ws-grid, .features-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 580px) { .ws-grid, .features-grid { grid-template-columns: 1fr; } }
.ws-card {
  display: flex; align-items: center; gap: 13px; padding: 16px;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg);
  transition: border-color .14s, background .14s;
}
.ws-card:hover { border-color: var(--border-medium); background: var(--bg-surface-1); }
.ws-title { font-size: 14.5px; font-weight: 600; }
.ws-desc { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; }
.ws-go { margin-left: auto; color: var(--fg-3); }
.feature-card {
  padding: 16px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); display: flex; flex-direction: column; gap: 8px;
}
.feature-title { font-size: 14.5px; font-weight: 600; }
.feature-desc { font-size: 13px; color: var(--fg-3); line-height: 1.5; }
.sec-head { margin: 38px 0 14px; }
.sec-title { font-family: var(--font-serif); font-size: clamp(22px, 3vw, 27px); font-weight: 400; letter-spacing: -0.015em; }
.sec-sub { margin-top: 4px; color: var(--fg-3); font-size: 14px; }

.codeblock { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
.codeblock-head { display: flex; align-items: center; justify-content: space-between; padding: 8px 14px; background: var(--bg-surface-1); border-bottom: 1px solid var(--border-subtle); font-size: 12px; color: var(--fg-3); }
.codeblock pre { padding: 14px; font-size: 12.5px; overflow-x: auto; color: var(--fg-2); line-height: 1.55; }
.faq { display: flex; flex-direction: column; gap: 8px; }
.faq details { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); padding: 0 16px; }
.faq summary { cursor: pointer; padding: 14px 0; font-size: 14px; font-weight: 500; list-style: none; display: flex; align-items: center; justify-content: space-between; }
.faq summary::-webkit-details-marker { display: none; }
.faq details[open] summary svg { transform: rotate(180deg); }
.faq p { padding: 0 0 14px; font-size: 13.5px; color: var(--fg-3); }

/* ---------- Compact Composer & Hub Queue ---------- */
.composer {
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 18px; padding: 14px 16px; display: flex; flex-direction: column; gap: 12px;
  margin-bottom: 18px; transition: border-color .14s;
}
.composer.dragover { border-color: var(--accent); background: var(--accent-soft); }
.composer textarea {
  width: 100%; border: 0; outline: 0; background: transparent; color: var(--fg);
  resize: none; min-height: 52px; max-height: 92px; overflow-y: auto; line-height: 1.5; font-size: 14px;
}
.composer textarea::placeholder { color: var(--fg-3); }
.composer-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  padding-top: 10px; border-top: 1px solid var(--border-subtle);
}

.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.tabs { display: inline-flex; align-items: center; gap: 3px; padding: 3px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: 11px; flex-wrap: wrap; }
.nav-pill { padding: 5px 11px; border-radius: 8px; font-size: 12.5px; font-weight: 500; color: var(--fg-3); display: inline-flex; align-items: center; gap: 6px; transition: background .12s, color .12s; }
.nav-pill:hover { color: var(--fg); }
.nav-pill.active { background: var(--bg-surface-2); color: var(--fg); }
.nav-pill .n { font-size: 11px; color: var(--fg-3); font-variant-numeric: tabular-nums; }

.bulk {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  padding: 10px 14px; margin-bottom: 12px; border-radius: var(--radius-md);
  background: var(--accent-soft); border: 1px solid rgba(217, 119, 87, 0.35);
}

.job { padding: 14px 18px; border-bottom: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 8px; transition: background .12s; }
.job:last-child { border-bottom: 0; }
.job:hover { background: var(--hover); }
.job.selected, .proj-row.selected { background: var(--accent-soft); }
#queue input[data-sel], .hist-shell input[data-hsel] { display: none; }
#queue.selecting input[data-sel], .hist-shell.selecting input[data-hsel] { display: inline-grid; }
#queue.selecting .job, .hist-shell.selecting .proj-row { cursor: pointer; user-select: none; }
.job-top { display: flex; align-items: center; gap: 12px; }
.job-info { flex: 1; min-width: 0; }
.job-name { font-size: 14px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.job-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); margin-top: 3px; }
.job-note { font-size: 12px; color: var(--fg-3); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.job-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.progress { height: 4px; border-radius: 99px; background: var(--bg-surface-2); overflow: hidden; }
.progress > span { display: block; height: 100%; background: var(--accent); border-radius: 99px; transition: width .25s; }
.progress.ok > span { background: var(--ok); }
.progress.warn > span { background: var(--warn); }
.progress.bad > span { background: var(--bad); }
.job-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--fg-3); font-variant-numeric: tabular-nums; flex-wrap: wrap; }

/* Search Torrents Drawer Chrome */
.sr-top {
  position: relative; background: var(--bg-chrome); padding: 16px 18px 14px;
  border-bottom: 1px solid rgba(255, 255, 255, 0.08); display: flex; flex-direction: column; gap: 11px;
}
.sr-split { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.sr-custom { display: flex; flex-direction: column; gap: 9px; padding-top: 6px; border-top: 1px solid rgba(255, 255, 255, 0.08); }
.sr-item {
  padding: 13px 14px; border-radius: var(--radius-md);
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  display: flex; flex-direction: column; gap: 8px;
}
.sr-title { font-size: 13.5px; font-weight: 500; line-height: 1.4; overflow-wrap: anywhere; }
.sr-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; }
.sr-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); }
.sr-foot {
  background: var(--bg-chrome); border-top: 1px solid rgba(255, 255, 255, 0.08);
  padding: 12px 16px; display: flex; align-items: center; justify-content: center; gap: 14px;
}

.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--border-subtle); font-size: 13px; }
.insp-row:last-child { border-bottom: 0; }
.insp-file { display: flex; align-items: center; gap: 9px; padding: 8px 0; border-bottom: 1px solid var(--border-subtle); font-size: 13px; }
.insp-file .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.insp-file .sz { font-family: var(--font-mono); font-size: 12px; color: var(--fg-3); }

/* ---------- Claude Projects-Style History ---------- */
.hist-shell { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); overflow: hidden; }
.hist-head { background: var(--bg-chrome); border-bottom: 1px solid rgba(255, 255, 255, 0.08); padding: 16px 20px; display: flex; flex-direction: column; gap: 12px; }
.hist-bar-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.hist-filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.hist-body { padding: 20px; display: flex; flex-direction: column; gap: 22px; background: var(--bg); }
.proj-sec-label { font-size: 12.5px; font-weight: 500; color: var(--fg-3); margin-bottom: 10px; }
.proj-pin-empty {
  padding: 28px 20px; text-align: center; font-size: 13.5px; color: var(--fg-3);
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg);
}
.proj-list { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
.proj-row {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 13px 16px; border-bottom: 1px solid var(--border-subtle); transition: background .12s;
}
.proj-row:last-child { border-bottom: 0; }
.proj-row:hover { background: var(--hover); }
.proj-row-left { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.proj-row-right { display: flex; align-items: center; gap: 12px; flex-shrink: 0; }
.proj-date { font-size: 12.5px; color: var(--fg-3); white-space: nowrap; }

/* ---------- Upload Equal Columns ---------- */
.up-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 16px; align-items: stretch; }
.up-grid > .panel, .up-grid > .up-col { margin: 0; display: flex; flex-direction: column; height: 100%; }
.up-col > .panel.flush { flex: 1; display: flex; flex-direction: column; }
.up-col > .panel.flush > .list { flex: 1; }
@media (max-width: 900px) { .up-grid { grid-template-columns: 1fr; } }
.dropzone {
  padding: 24px 16px; border: 1.5px dashed var(--border-medium); border-radius: var(--radius-lg);
  background: var(--bg-surface-1); text-align: center; cursor: pointer;
  display: flex; flex-direction: column; align-items: center; gap: 8px; transition: border-color .14s;
}
.dropzone:hover, .dropzone.dragover { border-color: var(--accent); background: var(--accent-soft); }
.up-file { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border: 1px solid var(--border-subtle); border-radius: var(--radius-md); font-size: 13px; background: var(--bg-surface-1); }
.up-file .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.up-file .sz { font-family: var(--font-mono); font-size: 12px; color: var(--fg-3); }
.list-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 18px; border-bottom: 1px solid var(--border-subtle); }
.list-item:last-child { border-bottom: 0; }
.list-main { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.list-name { font-size: 14px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.list-meta { font-size: 12px; color: var(--fg-3); display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-top: 2px; }

/* ---------- Settings, Folder Picker, Docs ---------- */
.row { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 13px 0; border-bottom: 1px solid var(--border-subtle); flex-wrap: wrap; }
.row:last-child { border-bottom: 0; }
.row-main { flex: 1; min-width: 200px; }
.row-title { font-size: 14px; font-weight: 500; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.row-title.danger { color: var(--bad); }
.row-desc { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; }
.row-ctl { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.row-ctl.fill { flex: 1; min-width: 240px; max-width: 440px; }
.row.colab-disabled { opacity: 0.48; }

.set-bar {
  position: fixed; left: 50%; bottom: 22px; transform: translateX(-50%) translateY(16px);
  z-index: 840; display: flex; align-items: center; gap: 16px;
  padding: 10px 12px 10px 18px; width: max-content; max-width: calc(100vw - 32px);
  background: var(--bg-chrome); border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: var(--radius-full); box-shadow: var(--shadow-lg);
  opacity: 0; pointer-events: none; transition: opacity .18s ease, transform .18s cubic-bezier(0.16, 1, 0.3, 1);
}
.set-bar.show { opacity: 1; pointer-events: auto; transform: translateX(-50%) translateY(0); }
body.mode-standard .adv-only { display: none !important; }

.theme-picker { display: inline-flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.theme-opt { display: flex; flex-direction: column; align-items: center; gap: 5px; padding: 4px; border-radius: 12px; border: 2px solid transparent; transition: border-color .14s; }
.theme-opt:hover { border-color: var(--border-medium); }
.theme-opt.active { border-color: #3b82f6; }
.theme-opt span { font-size: 11.5px; color: var(--fg-3); font-weight: 500; }
.theme-opt.active span { color: var(--fg); }
.set-adv-footer { display: flex; justify-content: center; margin-top: 24px; padding-top: 8px; }
.sc-btn { min-width: 112px; font-family: var(--font-mono); font-size: 12.5px; }
.sc-btn.recording { border-color: var(--accent); color: var(--accent); background: var(--accent-soft); }

.fp-path-pill {
  flex: 1; min-width: 0; padding: 7px 12px; border-radius: var(--radius-md);
  background: var(--bg-surface-2); border: 1px solid var(--border-subtle);
  font-family: var(--font-mono); font-size: 12.5px; color: var(--fg-2);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.fp-list { border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; max-height: 290px; overflow-y: auto; background: var(--bg-surface-1); }
.fp-item { display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-bottom: 1px solid var(--border-subtle); font-size: 13.5px; cursor: pointer; }
.fp-item:last-child { border-bottom: 0; }
.fp-item:hover { background: var(--hover); }
.fp-item.picked { background: var(--accent-soft); }
.fp-item svg { color: var(--accent); flex-shrink: 0; }
.rule-row { display: grid; grid-template-columns: 1fr 180px auto; gap: 8px; align-items: center; }
@media (max-width: 640px) { .rule-row { grid-template-columns: 1fr; } }

/* Docs */
.docs-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.doc-facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 780px) { .docs-cards, .doc-facts { grid-template-columns: 1fr; } }
.docs-card, .doc-fact { padding: 16px; border-radius: var(--radius-lg); background: var(--bg-surface-0); border: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 6px; transition: border-color .14s; }
.docs-card:hover { border-color: var(--border-medium); }
.docs-card h3, .doc-fact h3 { font-size: 14.5px; font-weight: 600; }
.docs-card p, .doc-fact p { font-size: 13px; color: var(--fg-3); }
.docs-layout { display: grid; grid-template-columns: 200px minmax(0, 1fr); gap: 32px; align-items: start; }
@media (max-width: 820px) { .docs-layout { grid-template-columns: 1fr; } .toc { display: none; } }
.toc { position: sticky; top: calc(var(--topbar-h) + 20px); display: flex; flex-direction: column; gap: 4px; }
.toc-title { font-size: 11.5px; font-weight: 600; color: var(--fg-3); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px; }
.toc a { font-size: 13px; color: var(--fg-3); padding: 5px 10px; border-radius: 8px; border-left: 2px solid transparent; }
.toc a:hover { color: var(--fg); }
.toc a.on { color: var(--fg); border-left-color: var(--accent); background: var(--hover); }
.doc section { margin-bottom: 34px; scroll-margin-top: calc(var(--topbar-h) + 18px); }
.doc h2 { font-family: var(--font-serif); font-size: 22px; font-weight: 400; margin-bottom: 10px; }
.doc h3 { font-size: 15px; font-weight: 600; margin: 16px 0 6px; }
.doc p, .doc li { font-size: 14px; color: var(--fg-2); line-height: 1.65; margin-bottom: 8px; }
.doc ul { padding-left: 20px; margin-bottom: 10px; }
.doc-code { margin: 12px 0; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-md); overflow: hidden; }
.doc-code-head { display: flex; align-items: center; justify-content: space-between; padding: 7px 12px; background: var(--bg-surface-1); border-bottom: 1px solid var(--border-subtle); font-size: 12px; color: var(--fg-3); }
.doc-code pre { padding: 12px; font-size: 12.5px; overflow-x: auto; color: var(--fg-2); }
.doc-callout { display: flex; gap: 12px; padding: 14px 16px; border-radius: var(--radius-md); background: var(--bg-surface-0); border: 1px solid var(--border-medium); margin: 12px 0; }
.doc-callout svg { color: var(--accent); flex-shrink: 0; margin-top: 2px; }
.doc-callout-title { font-size: 13.5px; font-weight: 600; }
.doc-callout-text { font-size: 13px; color: var(--fg-3); margin-top: 2px; }
.nf { text-align: center; padding: 64px 0; display: flex; flex-direction: column; align-items: center; gap: 12px; }
.nf .code { font-family: var(--font-serif); font-size: 64px; color: var(--accent); line-height: 1; }
"""
