# kyoko/ui_css_pages.py — Page styles for Krix-grade editorial Home, Hub, Search drawer,
# History, 4-card Upload, equal-button Settings, Folder Picker, and Krix-style Help/Legal docs.

CSS_PAGES = r"""
/* ---------- Krix-Parity Editorial Homepage (.hm) — Zero Staggered Reveal ---------- */
.hm { max-width: 1120px; margin: 0 auto; padding: 0 24px 72px; }
@media (max-width: 640px) { .hm { padding: 0 16px 56px; } }
.hm-hero {
  display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 0.85fr); gap: 40px;
  align-items: center; padding: 54px 0 40px;
}
@media (max-width: 920px) { .hm-hero { grid-template-columns: 1fr; padding: 34px 0 28px; gap: 28px; } }
.hm-eyebrow {
  display: inline-flex; align-items: center; gap: 8px; padding: 4px 11px;
  border-radius: var(--radius-full); background: var(--accent-soft); color: var(--accent);
  font-size: 12px; font-weight: 600; letter-spacing: 0.01em; margin-bottom: 16px;
}
.hm-brand-lockup { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; }
.hm-brand-lockup img {
  width: 42px; height: 42px; border-radius: 11px; object-fit: cover;
  border: 1px solid var(--border-medium); box-shadow: var(--shadow-sm);
}
.hm-h1 {
  font-family: var(--font-serif); font-size: clamp(34px, 4.8vw, 52px); font-weight: 400;
  line-height: 1.09; letter-spacing: -0.025em; color: var(--fg); margin-bottom: 16px;
}
.hm-lead { font-size: 16px; line-height: 1.62; color: var(--fg-2); max-width: 50ch; margin-bottom: 24px; }
.hm-cta { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.hm-term {
  background: #1a1918; color: #eceae3; border-radius: 14px;
  border: 1px solid rgba(250, 249, 245, 0.12); box-shadow: var(--shadow-lg); overflow: hidden;
}
.hm-term-bar {
  display: flex; align-items: center; justify-content: space-between; padding: 10px 14px;
  background: #141413; border-bottom: 1px solid rgba(250, 249, 245, 0.08);
  font-family: var(--font-mono); font-size: 11.5px; color: #9c9a92;
}
.hm-dots { display: inline-flex; gap: 6px; }
.hm-dots i { width: 9px; height: 9px; border-radius: 50%; background: rgba(250, 249, 245, 0.22); display: block; }
.hm-term-body {
  padding: 16px 18px; font-family: var(--font-mono); font-size: 12.5px; line-height: 1.65;
  overflow-x: auto;
}
.hm-term-body .t-acc { color: #d97757; }
.hm-term-body .t-ok { color: #4ade80; }
.hm-term-body .t-dim { color: #9c9a92; }

.hm-stats {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px;
  padding: 20px 0; border-top: 1px solid var(--border-subtle); border-bottom: 1px solid var(--border-subtle);
}
@media (max-width: 780px) { .hm-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.hm-stat-k { font-family: var(--font-serif); font-size: 26px; font-weight: 500; color: var(--fg); line-height: 1.15; }
.hm-stat-l { font-size: 12.5px; color: var(--fg-3); margin-top: 3px; }

.hm-compat { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; padding: 18px 0 8px; }
.hm-compat-label { font-size: 12px; color: var(--fg-3); font-weight: 500; margin-right: 4px; }
.hm-sec { padding: 44px 0 8px; }
.hm-sec-head { margin-bottom: 20px; }
.hm-sec-title { font-family: var(--font-serif); font-size: clamp(24px, 3vw, 32px); font-weight: 400; letter-spacing: -0.02em; }
.hm-sec-sub { font-size: 14.5px; color: var(--fg-3); margin-top: 6px; max-width: 58ch; }

.hm-steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
@media (max-width: 820px) { .hm-steps { grid-template-columns: 1fr; } }
.hm-step {
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); padding: 18px; display: flex; flex-direction: column; gap: 8px;
}
.hm-step-n { font-family: var(--font-mono); font-size: 11.5px; font-weight: 600; color: var(--accent); }
.hm-step h3 { font-size: 15px; font-weight: 600; }
.hm-step p { font-size: 13.5px; color: var(--fg-3); line-height: 1.55; }

.hm-caps { display: flex; flex-direction: column; gap: 12px; }
.hm-cap {
  display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 20px; align-items: center;
  padding: 20px 22px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
}
@media (max-width: 780px) { .hm-cap { grid-template-columns: 1fr; } }
.hm-cap h3 { font-family: var(--font-serif); font-size: 21px; font-weight: 400; margin-bottom: 6px; }
.hm-cap p { font-size: 13.5px; color: var(--fg-3); line-height: 1.58; }

.hm-sec-card {
  background: #1a1918; color: #faf9f5; border-radius: var(--radius-xl); padding: 28px;
  border: 1px solid rgba(250, 249, 245, 0.12);
  display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, 0.8fr); gap: 24px; align-items: center;
}
@media (max-width: 820px) { .hm-sec-card { grid-template-columns: 1fr; padding: 22px; } }
.hm-sec-card h3 { font-family: var(--font-serif); font-size: 26px; font-weight: 400; margin-bottom: 8px; }
.hm-sec-card p { font-size: 14px; color: #c7c5bc; line-height: 1.6; }
.hm-sec-list { list-style: none; display: flex; flex-direction: column; gap: 9px; font-size: 13.5px; color: #dedcd1; }
.hm-sec-list li { display: flex; align-items: center; gap: 9px; }
.hm-sec-list svg { color: #d97757; flex-shrink: 0; }

.ws-grid, .features-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
@media (max-width: 900px) { .ws-grid, .features-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 580px) { .ws-grid, .features-grid { grid-template-columns: 1fr; } }
.ws-card {
  display: flex; align-items: center; gap: 13px; padding: 15px 16px;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg);
  transition: border-color .14s ease, background .14s ease;
}
.ws-card:hover { border-color: var(--border-medium); background: var(--bg-surface-1); }
.ws-title { font-size: 14px; font-weight: 600; }
.ws-desc { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; }
.ws-go { margin-left: auto; color: var(--fg-3); }
.feature-card {
  padding: 16px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); display: flex; flex-direction: column; gap: 8px;
}
.feature-title { font-size: 14.5px; font-weight: 600; }
.feature-desc { font-size: 13px; color: var(--fg-3); line-height: 1.52; }

.codeblock { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
.codeblock-head {
  display: flex; align-items: center; justify-content: space-between; padding: 8px 14px;
  background: var(--bg-side); border-bottom: 1px solid var(--border-subtle); font-size: 12px; color: var(--fg-3);
}
.codeblock pre { padding: 14px; font-size: 12.5px; overflow-x: auto; color: var(--fg-2); line-height: 1.55; }

/* Smooth WAAPI FAQ Accordion */
.faq { display: flex; flex-direction: column; gap: 8px; }
.faq details {
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); overflow: hidden;
}
.faq summary {
  cursor: pointer; padding: 14px 16px; font-size: 14px; font-weight: 500; list-style: none;
  display: flex; align-items: center; justify-content: space-between; gap: 12px; color: var(--fg);
}
.faq summary::-webkit-details-marker { display: none; }
.faq summary svg { color: var(--fg-3); flex-shrink: 0; transition: transform .22s var(--ease); }
.faq details[open] summary svg { transform: rotate(180deg); color: var(--accent); }
.faq .faq-body { padding: 0 16px 14px; font-size: 13.5px; color: var(--fg-3); line-height: 1.6; }

/* ---------- Stats & KPIs (4 Even Boxes on Desktop, 2x2 on Mobile) ---------- */
.stats, .kpis, .upload-stats {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 18px;
}
@media (max-width: 900px) { .stats, .kpis, .upload-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.stat {
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg); padding: 14px 16px; display: flex; flex-direction: column; gap: 5px;
  min-width: 0;
}
.stat-label { display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 12px; color: var(--fg-3); }
.stat-label svg { color: var(--accent); flex-shrink: 0; }
.stat-value { font-size: 20px; font-weight: 600; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.stat-value.sm { font-size: 14.5px; font-weight: 500; }
.stat-value.acc { color: var(--accent); }
.stat-value.ok { color: var(--ok); }
.stat-sub { font-size: 11.5px; color: var(--fg-3); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kpi-spark { width: 100%; height: 34px; margin-top: 2px; }

/* ---------- Hub Composer & Queue ---------- */
.composer {
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 16px; padding: 14px 16px; display: flex; flex-direction: column; gap: 11px;
  margin-bottom: 18px; transition: border-color .14s ease;
}
.composer:focus-within { border-color: var(--accent); }
.composer.dragover { border-color: var(--accent); background: var(--accent-soft); }
.composer textarea {
  width: 100%; border: 0; outline: 0; background: transparent; color: var(--fg);
  resize: none; min-height: 50px; max-height: 96px; overflow-y: auto; line-height: 1.5; font-size: 14px;
}
.composer textarea::placeholder { color: var(--fg-3); }
.composer-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  padding-top: 10px; border-top: 1px solid var(--border-subtle);
}

.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 12px; }
.tabs { display: inline-flex; align-items: center; gap: 3px; padding: 3px; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: 10px; flex-wrap: wrap; }
.nav-pill { padding: 5px 11px; border-radius: 7px; font-size: 12.5px; font-weight: 500; color: var(--fg-3); display: inline-flex; align-items: center; gap: 6px; transition: background .12s ease, color .12s ease; }
.nav-pill:hover { color: var(--fg); }
.nav-pill.active { background: var(--bg-surface-2); color: var(--fg); }
.nav-pill .n { font-size: 11px; color: var(--fg-3); font-variant-numeric: tabular-nums; }

.bulk {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  padding: 10px 14px; margin-bottom: 12px; border-radius: var(--radius-md);
  background: var(--accent-soft); border: 1px solid rgba(198, 97, 63, 0.35);
}
.job { padding: 14px 18px; border-bottom: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 8px; transition: background .12s ease; }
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
.job-actions { display: flex; align-items: center; gap: 5px; flex-shrink: 0; }
.progress { height: 4px; border-radius: 99px; background: var(--bg-surface-2); overflow: hidden; }
.progress > span { display: block; height: 100%; background: var(--accent); border-radius: 99px; transition: width .25s ease; }
.progress.ok > span { background: var(--ok); }
.progress.warn > span { background: var(--warn); }
.progress.bad > span { background: var(--bad); }
.job-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--fg-3); font-variant-numeric: tabular-nums; flex-wrap: wrap; }

/* Search Torrents Drawer & Tabbed Inspector */
.sr-top {
  position: relative; background: var(--bg-side); padding: 14px 18px;
  border-bottom: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 10px;
}
.sr-split { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.sr-custom { display: flex; flex-direction: column; gap: 9px; padding-top: 8px; border-top: 1px solid var(--border-subtle); }
.sr-item {
  padding: 13px 14px; border-radius: var(--radius-md);
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  display: flex; flex-direction: column; gap: 8px;
}
.sr-title { font-size: 13.5px; font-weight: 500; line-height: 1.4; overflow-wrap: anywhere; }
.sr-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.sr-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); }
.sr-acts { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.sr-foot {
  background: var(--bg-side); border-top: 1px solid var(--border-subtle);
  padding: 11px 16px; display: flex; align-items: center; justify-content: center; gap: 14px;
}
.insp-tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--border-subtle); margin-bottom: 10px; }
.insp-tab {
  padding: 7px 11px; font-size: 12.5px; font-weight: 500; color: var(--fg-3);
  border-bottom: 2px solid transparent; transition: color .12s ease, border-color .12s ease;
}
.insp-tab:hover { color: var(--fg); }
.insp-tab.active { color: var(--fg); border-bottom-color: var(--accent); }
.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--border-subtle); font-size: 13px; }
.insp-row:last-child { border-bottom: 0; }
.insp-file { display: flex; align-items: center; gap: 9px; padding: 8px 0; border-bottom: 1px solid var(--border-subtle); font-size: 13px; }
.insp-file .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.insp-file .sz { font-family: var(--font-mono); font-size: 12px; color: var(--fg-3); }

/* ---------- History ---------- */
.hist-shell { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-xl); overflow: hidden; }
.hist-head { background: var(--bg-side); border-bottom: 1px solid var(--border-subtle); padding: 15px 18px; display: flex; flex-direction: column; gap: 11px; }
.hist-bar-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.hist-filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.hist-body { padding: 18px; display: flex; flex-direction: column; gap: 20px; background: var(--bg); }
.proj-sec-label { font-size: 12.5px; font-weight: 600; color: var(--fg-3); margin-bottom: 9px; }
.proj-pin-empty {
  padding: 24px 18px; text-align: center; font-size: 13.5px; color: var(--fg-3);
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg);
}
.proj-list { background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-lg); overflow: hidden; }
.proj-row {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 13px 16px; border-bottom: 1px solid var(--border-subtle); transition: background .12s ease;
}
.proj-row:last-child { border-bottom: 0; }
.proj-row:hover { background: var(--hover); }
.proj-row-left { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.proj-row-right { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.proj-date { font-size: 12px; color: var(--fg-3); white-space: nowrap; }

/* ---------- Upload ---------- */
.up-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 16px; align-items: stretch; }
.up-grid > .panel, .up-grid > .up-col { margin: 0; display: flex; flex-direction: column; height: 100%; }
.up-col > .panel.flush { flex: 1; display: flex; flex-direction: column; }
.up-col > .panel.flush > .list { flex: 1; }
@media (max-width: 900px) { .up-grid { grid-template-columns: 1fr; } }
.dropzone {
  padding: 26px 16px; border: 1.5px dashed var(--border-medium); border-radius: var(--radius-lg);
  background: var(--bg-surface-1); text-align: center; cursor: pointer;
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  transition: border-color .14s ease, background .14s ease;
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

/* ---------- Settings (Equal Theme Buttons & Responsive Controls) ---------- */
.row { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 13px 0; border-bottom: 1px solid var(--border-subtle); flex-wrap: wrap; }
.row:last-child { border-bottom: 0; }
.row-main { flex: 1; min-width: 200px; }
.row-title { font-size: 14px; font-weight: 500; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.row-title.danger { color: var(--bad); }
.row-desc { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; }
.row-ctl { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.row-ctl.fill { flex: 1; min-width: 220px; max-width: 440px; }
@media (max-width: 640px) { .row-ctl.fill { min-width: 0; width: 100%; max-width: none; } }
.row.colab-disabled { opacity: 0.48; }

.set-bar {
  position: fixed; left: 50%; bottom: 22px; transform: translateX(-50%) translateY(16px);
  z-index: 840; display: flex; align-items: center; gap: 14px;
  padding: 9px 12px 9px 18px; width: max-content; max-width: calc(100vw - 28px);
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: var(--radius-full); box-shadow: var(--shadow-lg);
  opacity: 0; pointer-events: none; transition: opacity .18s ease, transform .18s var(--ease);
}
.set-bar.show { opacity: 1; pointer-events: auto; transform: translateX(-50%) translateY(0); }
body.mode-standard .adv-only { display: none !important; }

.theme-picker {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; width: min(336px, 100%);
}
.theme-opt {
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 6px;
  padding: 7px 6px; border-radius: 12px; border: 2px solid var(--border-subtle);
  background: var(--bg-surface-1); width: 100%; min-width: 0;
  transition: border-color .14s ease, background .14s ease;
}
.theme-opt:hover { border-color: var(--border-medium); }
.theme-opt.active { border-color: var(--accent); background: var(--accent-soft); }
.theme-opt svg { width: 100%; height: auto; max-width: 96px; display: block; border-radius: 7px; }
.theme-opt span { font-size: 12px; color: var(--fg-3); font-weight: 500; }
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

/* ---------- Krix-Style Help & Legal Docs ---------- */
.docs-cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px; }
.doc-facts { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin-bottom: 24px; }
@media (max-width: 900px) { .doc-facts { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 780px) { .docs-cards { grid-template-columns: 1fr; } }
.docs-card, .doc-fact {
  padding: 16px; border-radius: var(--radius-lg); background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle); display: flex; flex-direction: column; gap: 6px;
  transition: border-color .14s ease;
}
.docs-card:hover { border-color: var(--border-medium); }
.docs-card h3, .doc-fact h3 { font-size: 14px; font-weight: 600; color: var(--fg); }
.docs-card p, .doc-fact p { font-size: 13px; color: var(--fg-3); line-height: 1.5; }
.docs-layout { display: grid; grid-template-columns: 210px minmax(0, 1fr); gap: 36px; align-items: start; }
.toc-mobile { display: none; margin-bottom: 18px; }
@media (max-width: 840px) {
  .docs-layout { grid-template-columns: 1fr; gap: 18px; }
  .toc { display: none; }
  .toc-mobile { display: block; }
}
.toc { position: sticky; top: calc(var(--topbar-h) + 22px); display: flex; flex-direction: column; gap: 3px; }
.toc-title { font-size: 11px; font-weight: 600; color: var(--fg-3); text-transform: uppercase; letter-spacing: 0.06em; margin-bottom: 6px; }
.toc a { font-size: 13px; color: var(--fg-3); padding: 6px 10px; border-radius: 7px; border-left: 2px solid transparent; transition: color .12s ease, background .12s ease; }
.toc a:hover { color: var(--fg); }
.toc a.on { color: var(--fg); font-weight: 500; border-left-color: var(--accent); background: var(--hover); }
.doc section { margin-bottom: 34px; scroll-margin-top: calc(var(--topbar-h) + 20px); }
.doc h2 { font-family: var(--font-serif); font-size: 23px; font-weight: 400; margin-bottom: 10px; color: var(--fg); }
.doc h3 { font-size: 15px; font-weight: 600; margin: 16px 0 6px; color: var(--fg); }
.doc p, .doc li { font-size: 14px; color: var(--fg-2); line-height: 1.66; margin-bottom: 8px; }
.doc ul { padding-left: 20px; margin-bottom: 10px; }
.doc-code { margin: 12px 0; background: var(--bg-surface-0); border: 1px solid var(--border-subtle); border-radius: var(--radius-md); overflow: hidden; }
.doc-code-head { display: flex; align-items: center; justify-content: space-between; padding: 7px 12px; background: var(--bg-side); border-bottom: 1px solid var(--border-subtle); font-size: 12px; color: var(--fg-3); }
.doc-code pre { padding: 12px; font-size: 12.5px; overflow-x: auto; color: var(--fg-2); }
.doc-callout { display: flex; gap: 12px; padding: 14px 16px; border-radius: var(--radius-md); background: var(--bg-surface-0); border: 1px solid var(--border-medium); margin: 12px 0; }
.doc-callout svg { color: var(--accent); flex-shrink: 0; margin-top: 2px; }
.doc-callout-title { font-size: 13.5px; font-weight: 600; }
.doc-callout-text { font-size: 13px; color: var(--fg-3); margin-top: 2px; }
.nf { text-align: center; padding: 64px 0; display: flex; flex-direction: column; align-items: center; gap: 12px; }
.nf .code { font-family: var(--font-serif); font-size: 64px; color: var(--accent); line-height: 1; }

@media print {
  .topbar, .sidebar, .scrim, .toc, .toc-mobile, .home-foot, .page-foot, .cookie-bar, .toast-container, .palette-bg { display: none !important; }
  body { background: #fff !important; color: #111 !important; }
  .docs-layout { display: block !important; }
}
"""
