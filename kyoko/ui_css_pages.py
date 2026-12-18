# kyoko/ui_css_pages.py — Page-level styles: Workstation, Library, Upload, Settings, Home, 404.

UI_CSS_PAGES = r"""
/* ============================ Workstation ============================ */
.composer { display: flex; align-items: center; gap: 8px; padding: 8px 8px 8px 14px; border: 1px solid var(--border-medium); border-radius: var(--rad-xl); background: var(--bg-surface); box-shadow: var(--shadow-sm); transition: border-color 140ms, box-shadow 140ms, background-color 140ms; }
.composer:focus-within { border-color: var(--accent-focus); box-shadow: 0 0 0 3px var(--accent-focus-ring); }
.composer.is-dragover { border-style: dashed; border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.composer-ico { display: inline-flex; color: var(--ink-muted); flex: none; }
.composer input { flex: 1; min-width: 0; height: 40px; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font: inherit; font-size: 15px; }
.composer input::placeholder { color: var(--ink-muted); }
.composer-actions { display: flex; align-items: center; gap: 6px; flex: none; }
.composer-hint { margin: 8px 4px 0; font-size: 12.5px; color: var(--ink-muted); }

.ws-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin: 0 0 14px; }
.ws-toolbar-left, .ws-toolbar-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.ws-toolbar-right { flex: 1; justify-content: flex-end; min-width: 200px; }

.sr-controls-bar { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 8px; margin-top: 10px; }
.sr-controls-bar .ky-dd-trigger { width: 100%; justify-content: space-between; }
.s-seed-pills { display: flex; gap: 6px; padding: 6px 10px 8px; flex-wrap: wrap; }
.s-seed-pill { height: 28px; padding: 0 10px; border: 1px solid var(--border-subtle); border-radius: 999px; background: var(--bg-surface-2); color: var(--ink-secondary); font-size: 12px; cursor: pointer; }
.s-seed-pill.is-active { border-color: var(--accent-brand); background: var(--accent-brand-soft); color: var(--accent-brand-ink); font-weight: 600; }
.s-custom-panel { margin-top: 10px; padding: 12px; border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface-1); display: flex; flex-direction: column; gap: 8px; }
.s-custom-row { display: flex; gap: 8px; align-items: center; }
.s-custom-row input { flex: 1; min-width: 0; }
.s-progress { height: 2px; width: 100%; border-radius: 2px; overflow: hidden; opacity: 0; transition: opacity 150ms; margin-top: 8px; background: var(--border-hairline); }
.s-progress.active { opacity: 1; background: linear-gradient(90deg, transparent, var(--accent-brand), transparent); background-size: 50% 100%; animation: kyBarSlide 1s linear infinite; }
@keyframes kyBarSlide { 0% { background-position: -100% 0; } 100% { background-position: 200% 0; } }

.stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 16px 0 24px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); overflow: hidden; }
.stat { position: relative; padding: 14px 18px; min-width: 0; border-right: 1px solid var(--border-hairline); }
.stat:last-child { border-right: 0; }
.stat-label { display: flex; align-items: center; gap: 6px; font-size: 12px; font-weight: 500; color: var(--ink-muted); }
.stat-val { margin-top: 4px; font-size: 21px; font-weight: 600; letter-spacing: -0.02em; font-variant-numeric: tabular-nums; white-space: nowrap; }
.stat-val small { font-size: 12.5px; font-weight: 500; color: var(--ink-muted); letter-spacing: 0; }
.stat-sub { margin-top: 2px; font-size: 12px; color: var(--ink-muted); font-variant-numeric: tabular-nums; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.stat .spark { position: absolute; right: 16px; bottom: 16px; width: 64px; height: 24px; color: var(--accent-brand); opacity: 0.9; }
.stat .spark.up { color: var(--status-ok); }
@media (max-width: 760px) {
  .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .stat .spark { display: none; }
  .stat:nth-child(2) { border-right: 0; }
  .stat:nth-child(-n+2) { border-bottom: 1px solid var(--border-hairline); }
}

.job { position: relative; display: flex; align-items: flex-start; gap: 14px; padding: 14px 16px 14px 18px; border-bottom: 1px solid var(--border-hairline); transition: background-color 120ms; content-visibility: auto; contain-intrinsic-size: auto 74px; }
.job:last-child { border-bottom: 0; }
.job:hover { background: var(--bg-surface-1); }
.job.selected, .job.selected:hover { background: var(--accent-brand-soft); }
.job-check { display: none; align-items: center; align-self: center; flex: none; }
.selecting .job-check { display: flex; }
.selecting .job { cursor: pointer; }
.selecting .job-actions { visibility: hidden; }
.job-ico { display: grid; place-items: center; flex: none; width: 38px; height: 38px; border-radius: 11px; background: var(--bg-surface-2); color: var(--ink-secondary); }
.job.st-active .job-ico { background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.job.st-ok .job-ico { background: var(--status-ok-soft); color: var(--status-ok); }
.job.st-warn .job-ico { background: var(--status-warn-soft); color: var(--status-warn); }
.job.st-err .job-ico { background: var(--status-danger-soft); color: var(--status-danger); }
.job-info { flex: 1; min-width: 0; }
.job-line { display: flex; align-items: center; gap: 10px; min-width: 0; }
.job-name { min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 14.5px; font-weight: 500; line-height: 1.35; }
.job-meta { display: flex; flex-wrap: wrap; gap: 2px 14px; margin-top: 3px; font-size: 12.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }
.job-meta b { font-weight: 500; color: var(--ink-secondary); }
.job-meta .m { display: inline-flex; align-items: center; gap: 5px; }
.job .progress { margin-top: 10px; }
.job-note { margin-top: 4px; font-size: 12.5px; color: var(--status-danger); }
.job-actions { display: flex; align-items: center; align-self: center; gap: 2px; flex: none; opacity: 0; transition: opacity 120ms; }
.job:hover .job-actions, .job:focus-within .job-actions, .job-actions.open { opacity: 1; }
.job-time { flex: none; align-self: center; font-size: 12.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
@media (hover: none) { .job-actions { opacity: 1; } }
.queue-empty { padding: 8px 0; }

/* ============================ Library & Selection Bar ============================ */
.lib-hint { margin-top: 14px; font-size: 12.5px; color: var(--ink-muted); text-align: center; }
.btn.is-disabled, .btn:disabled { opacity: 0.42; pointer-events: none; cursor: not-allowed; }
.float-sel-bar { position: fixed; left: 50%; transform: translateX(-50%); bottom: 20px; z-index: 90; display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-radius: 999px; border: 1px solid var(--border-medium); background: var(--bg-elevated, var(--bg-surface-2)); box-shadow: var(--shadow-lg); }
.float-sel-bar[hidden] { display: none; }
.float-sel-acts { display: flex; align-items: center; gap: 6px; }

/* ============================ Upload ============================ */
.dropzone { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 26px 18px; border: 1.5px dashed var(--border-strong); border-radius: var(--rad-xl); background: var(--bg-surface-1); text-align: center; transition: border-color 140ms, background-color 140ms; }
.dropzone.dragover { border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.dropzone .il { width: 88px; height: auto; margin-bottom: 4px; }
.dz-title { font-size: 15px; font-weight: 500; }
.dz-sub { font-size: 13px; color: var(--ink-muted); }
.dz-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-top: 10px; }
.up-chosen { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border: 1px solid var(--border-subtle); border-radius: var(--rad-md); background: var(--bg-surface); font-size: 13.5px; }
.up-chosen .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.form-hint { font-size: 12.5px; color: var(--ink-muted); }
.form-row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
.form-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-top: 6px; }
.accordion { border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface-1); }
.accordion-head { display: flex; align-items: center; justify-content: space-between; width: 100%; height: 44px; padding: 0 14px; border: 0; background: transparent; font-size: 13.5px; font-weight: 500; color: var(--ink-secondary); cursor: pointer; }
.accordion-head:hover { color: var(--ink-primary); }
.accordion-head .chev { display: inline-flex; transition: transform 160ms var(--ease); }
.accordion.open .accordion-head .chev { transform: rotate(180deg); }
.accordion-body { display: none; padding: 16px 14px 18px; border-top: 1px solid var(--border-hairline); }
.accordion-body[data-open="true"] { display: block; }
.accordion-body .field + .field, .accordion-body .form-row-2 + .field { margin-top: 14px; }
.sec-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 28px 0 12px; }
.sec-title { display: flex; align-items: center; gap: 10px; font-family: var(--font-display); font-size: 22px; font-weight: 500; }

/* ============================ Settings ============================ */
@media (min-width: 900px) {
  .page.settings-page { display: flex; flex-direction: column; height: calc(100dvh - 56px); overflow: hidden; padding-bottom: 0; }
  .page.settings-page > .page-head { flex: none; }
  .page.settings-page .set-shell { flex: 1; min-height: 0; align-items: stretch; overflow: hidden; }
  .page.settings-page .set-rail { position: static; height: 100%; overflow-y: auto; padding-bottom: 24px; scrollbar-width: thin; }
  .page.settings-page .set-pane { height: 100%; overflow-y: auto; padding-right: 6px; padding-bottom: 48px; overscroll-behavior: contain; }
}
.set-shell { display: grid; grid-template-columns: 248px minmax(0, 1fr); gap: 36px; align-items: start; }
.set-rail { position: sticky; top: 24px; display: flex; flex-direction: column; gap: 14px; }
.set-search-wrap { position: relative; }
.set-nav { display: flex; flex-direction: column; gap: 2px; }
.set-nav-sep { height: 1px; margin: 8px 6px; background: var(--border-hairline); }
.set-nav-btn { display: flex; align-items: center; gap: 10px; width: 100%; height: 38px; padding: 0 12px; border: 0; border-radius: var(--rad-md); background: transparent; color: var(--ink-secondary); font-size: 14px; text-align: left; text-decoration: none; cursor: pointer; transition: background-color 120ms, color 120ms; }
.set-nav-btn:hover { background: var(--hover); color: var(--ink-primary); }
.set-nav-btn.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.set-nav-btn.is-danger-nav, .set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger); }
.set-nav-btn[data-cat-btn="danger"].active { background: var(--status-danger-soft); }
.set-nav-lbl { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.set-nav-chev { display: none; color: var(--ink-muted); }
.upd-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent-toggle, #2F7CF6); flex: none; }
.upd-dot[hidden] { display: none; }

.set-pane { min-width: 0; }
.set-section-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.set-section-title { font-family: var(--font-display); font-size: 26px; font-weight: 500; letter-spacing: -0.015em; line-height: 1.2; }
span.set-section-title { font-size: 18px; }
.set-section-head .row-desc { margin-top: 4px; }
.set-rows { padding: 0 22px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.set-rows .set-section-head { margin: 0; padding: 18px 0 8px; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 24px; padding: 16px 0; border-bottom: 1px solid var(--border-hairline); }
.row:last-child { border-bottom: 0; }
.row.claude-stack-row { flex-direction: column; align-items: stretch; gap: 12px; }
.row-main { flex: 1; min-width: 0; }
.row-title { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 14px; font-weight: 500; line-height: 1.4; }
.row-desc { margin-top: 2px; font-size: 13px; line-height: 1.5; color: var(--ink-muted); }
.row-ctl { display: flex; align-items: center; justify-content: flex-end; gap: 8px; flex: none; }
.row-ctl > .btn { min-width: 132px; justify-content: center; }
.row-ctl.fill { flex: 1; max-width: 440px; }
.set-rows > div:last-child:not(.row) { padding-bottom: 18px; }
.row.flash, .row-flash { animation: kRowFlash 1.4s ease-out; }
@keyframes kRowFlash { 0%, 40% { background: var(--accent-focus-soft); } 100% { background: transparent; } }
body.mode-standard .adv-only { display: none !important; }
.hl-match { background: var(--accent-focus-soft); color: var(--accent-focus); border-radius: 3px; padding: 0 1px; }
.set-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.set-table th { padding: 8px 10px; border-bottom: 1px solid var(--border-subtle); font-size: 12px; font-weight: 500; text-align: left; color: var(--ink-muted); }
.set-table td { padding: 10px; border-bottom: 1px solid var(--border-hairline); color: var(--ink-secondary); }
.set-table tr:last-child td { border-bottom: 0; }

/* Theme & Typography Pickers */
.theme-picker, .font-picker { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; width: 100%; }
.theme-opt, .font-opt { display: flex; flex-direction: column; align-items: center; gap: 4px; padding: 10px 8px; border: 1.5px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface-1); color: var(--ink-primary); cursor: pointer; transition: border-color 130ms, background-color 130ms; text-align: center; }
.theme-opt:hover, .font-opt:hover { border-color: var(--border-strong); }
.theme-opt.active, .font-opt.active { border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.theme-opt svg { width: 100%; height: auto; border-radius: 8px; }
.font-sample { font-size: 24px; line-height: 1.2; font-weight: 500; }
.font-sample-serif { font-family: var(--font-serif); }
.font-sample-sans { font-family: var(--font-sans); }
.font-sample-system { font-family: system-ui, -apple-system, sans-serif; }
.font-opt-name { font-size: 12.5px; font-weight: 600; }
.font-opt-sub { font-size: 11px; color: var(--ink-muted); }

/* Stacked Download Folder Card & Custom Search Sources */
.dl-folder-card { display: flex; flex-direction: column; gap: 10px; width: 100%; padding: 12px; border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface-1); }
.dl-folder-path { display: flex; align-items: center; gap: 8px; color: var(--ink-muted); }
.dl-folder-input { flex: 1; min-width: 0; height: 44px; }
.dl-folder-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.src-list { display: flex; flex-direction: column; gap: 8px; }
.src-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 12px; border: 1px solid var(--border-subtle); border-radius: var(--rad-md); background: var(--bg-surface-1); }
.src-form-grid { display: grid; grid-template-columns: 160px minmax(0, 1fr) auto; gap: 8px; align-items: center; width: 100%; }
.src-form-grid .claude-input { height: 48px; }
.src-add-btn { height: 48px; padding: 0 18px; }
.cookie-actions { display: flex; justify-content: flex-end; gap: 10px; padding: 16px 0; }

/* Updates Banner & Hero Card */
.upd-banner { display: flex; align-items: center; gap: 12px; margin: 16px 0 4px; padding: 14px 16px; border-radius: var(--rad-lg); border: 1px solid color-mix(in srgb, var(--accent-toggle, #2F7CF6) 45%, transparent); background: color-mix(in srgb, var(--accent-toggle, #2F7CF6) 12%, var(--bg-surface-1)); }
.upd-banner-ico { display: grid; place-items: center; width: 36px; height: 36px; border-radius: 10px; background: var(--accent-toggle, #2F7CF6); color: #fff; flex: none; }
.upd-banner-text { flex: 1; min-width: 0; }
.upd-banner-title { font-size: 14px; font-weight: 600; color: var(--ink-primary); }
.upd-banner-sub { font-size: 12.5px; color: var(--ink-secondary); margin-top: 2px; }
.upd-hero-card { display: flex; flex-direction: column; gap: 12px; padding: 18px 0; border-bottom: 1px solid var(--border-hairline); }
.upd-hero-top { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.upd-hero-title { font-family: var(--font-display); font-size: 20px; font-weight: 600; }
.upd-badges { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.upd-actions { display: flex; gap: 8px; flex-wrap: wrap; }

.sc-btn { display: inline-flex; align-items: center; gap: 6px; min-width: 110px; height: 32px; padding: 0 10px; border: 1px solid var(--border-medium); border-radius: var(--rad-sm); background: var(--bg-surface-1); color: var(--ink-primary); font-family: var(--font-mono); font-size: 12px; cursor: pointer; }
.sc-btn.recording { border-color: var(--accent-brand); background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.spop { position: absolute; top: calc(100% + 6px); left: 0; right: 0; max-width: none; max-height: 340px; overflow-y: auto; transform-origin: top center; }
.spop-row { display: flex; align-items: center; gap: 12px; width: 100%; padding: 8px 10px; border: 0; border-radius: var(--rad-sm); background: transparent; text-align: left; cursor: pointer; color: var(--ink-secondary); }
.spop-row:hover, .spop-row.on { background: var(--hover); color: var(--ink-primary); }
.spop-ico { display: inline-flex; flex: none; color: var(--ink-muted); }
.spop-text { display: flex; flex-direction: column; min-width: 0; }
.spop-cat { font-size: 12px; color: var(--ink-muted); }
.spop-sub { font-size: 13.5px; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.spop-empty { padding: 14px; font-size: 13px; color: var(--ink-muted); text-align: center; }
.set-pane [data-cat-pane="danger"] .set-rows { border-color: color-mix(in srgb, var(--status-danger) 35%, transparent); }
@media (max-width: 899px), (hover: none) and (pointer: coarse) {
  [data-cat-btn="shortcuts"], [data-cat-pane="shortcuts"], [data-cat="shortcuts"] { display: none !important; }
}

/* ============================ Home ============================ */
.home { min-height: 100vh; background: var(--bg-canvas); }
.home-nav { position: sticky; top: 0; z-index: 60; background: var(--bg-canvas); border-bottom: 1px solid var(--border-hairline); }
.home-nav-in { display: flex; align-items: center; justify-content: center; gap: 12px; max-width: 1180px; height: 74px; margin: 0 auto; padding: 0 28px; }
.home-brand { display: inline-flex; align-items: center; gap: 12px; text-decoration: none; color: var(--ink-primary); }
.home-brand .brand-avatar { width: 34px; height: 34px; border-radius: 10px; }
.home-brand .sb-wordmark { font-size: 27px; }
.hero { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.05fr); gap: 56px; align-items: center; max-width: 1180px; margin: 0 auto; padding: 84px 28px 72px; }
.hero-title { font-family: var(--font-display); font-size: clamp(40px, 5.4vw, 66px); font-weight: 500; line-height: 1.03; letter-spacing: -0.03em; }
.hero-sub { max-width: 520px; margin-top: 22px; font-size: 18px; line-height: 1.6; color: var(--ink-secondary); }
.hero-cta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 32px; }
.hero-cta .btn { min-width: 176px; justify-content: center; }
.hero-meta { display: flex; flex-wrap: wrap; gap: 8px 20px; margin-top: 30px; font-size: 13px; color: var(--ink-muted); }
.hero-meta span { display: inline-flex; align-items: center; gap: 7px; }
.hero-meta svg { color: var(--status-ok); }
.mock { border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-canvas); box-shadow: var(--shadow-md); overflow: hidden; }
.mock-bar { display: flex; align-items: center; gap: 6px; padding: 11px 16px; border-bottom: 1px solid var(--border-hairline); background: var(--bg-sidebar); }
.mock-dot { width: 9px; height: 9px; border-radius: 50%; background: var(--border-strong); }
.mock-dot:nth-child(1) { background: #ff5f56; }
.mock-dot:nth-child(2) { background: #ffbd2e; }
.mock-dot:nth-child(3) { background: #27c93f; }
.mock-title { margin-left: 10px; font-size: 12px; color: var(--ink-muted); }
.mock-body { padding: 18px; display: flex; flex-direction: column; gap: 14px; }
.mock-head { display: flex; align-items: center; justify-content: space-between; }
.mock-head .page-title { font-size: 24px; }
.mock .stats { margin: 0; }
.mock .stat { padding: 10px 14px; }
.mock .stat-val { font-size: 17px; }
.mock .job { pointer-events: none; }
.home-sec { max-width: 1180px; margin: 0 auto; padding: 64px 28px; }
.home-sec-title { font-family: var(--font-display); font-size: clamp(30px, 3.6vw, 42px); font-weight: 500; line-height: 1.1; letter-spacing: -0.02em; max-width: 640px; }
.home-sec-sub { max-width: 560px; margin-top: 14px; font-size: 16.5px; line-height: 1.6; color: var(--ink-secondary); }
.feat-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin-top: 40px; }
.feat { display: flex; flex-direction: column; gap: 10px; padding: 26px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.feat-ico { display: grid; place-items: center; width: 44px; height: 44px; margin-bottom: 6px; border-radius: 13px; background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.feat h3 { font-family: var(--font-display); font-size: 23px; font-weight: 500; letter-spacing: -0.01em; }
.feat p { font-size: 14.5px; line-height: 1.6; color: var(--ink-secondary); }
.feat-link { display: inline-flex; align-items: center; gap: 6px; margin-top: auto; padding-top: 8px; font-size: 14px; font-weight: 500; color: var(--accent-brand-ink); text-decoration: none; }
.feat-link:hover { text-decoration: underline; }
.qs { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 40px; align-items: center; padding: 40px; border: 1px solid var(--border-subtle); border-radius: 28px; background: var(--bg-surface); }
.qs-steps { display: flex; flex-direction: column; gap: 14px; margin: 0; padding: 0; list-style: none; counter-reset: qs; }
.qs-steps li { position: relative; padding-left: 38px; font-size: 14.5px; line-height: 1.55; color: var(--ink-secondary); counter-increment: qs; }
.qs-steps li::before { content: counter(qs); position: absolute; left: 0; top: 0; display: grid; place-items: center; width: 26px; height: 26px; border-radius: 50%; background: var(--bg-surface-2); color: var(--ink-primary); font-size: 12.5px; font-weight: 600; }
.qs-steps strong { color: var(--ink-primary); font-weight: 500; }
.cmd { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 12px 12px 18px; border: 1px solid var(--border-hairline); border-radius: var(--rad-lg); background: var(--bg-sidebar); font-family: var(--font-mono); font-size: 13.5px; overflow-x: auto; }
.cmd code { white-space: nowrap; }
.cta-band { text-align: center; padding: 72px 28px 96px; }
.cta-band .home-sec-title { margin: 0 auto; }
.cta-band .hero-cta { justify-content: center; }
.page-foot { padding: 28px 20px 36px; border-top: 1px solid var(--border-hairline); background: color-mix(in srgb, #000 42%, var(--bg-canvas)); text-align: center; font-size: 13px; color: var(--ink-muted); }
.foot-links { display: flex; justify-content: center; flex-wrap: wrap; gap: 6px 22px; margin-bottom: 10px; }
.foot-links .link-btn, .foot-links a { color: var(--ink-secondary); text-decoration: none; }
.foot-links a:hover { color: var(--ink-primary); text-decoration: underline; }
@media (max-width: 899px) {
  .hero { grid-template-columns: minmax(0, 1fr); gap: 40px; padding: 48px 20px 40px; }
  .home-nav-in { padding: 0 16px; }
  .feat-grid { grid-template-columns: minmax(0, 1fr); }
  .qs { grid-template-columns: minmax(0, 1fr); padding: 24px; gap: 24px; }
  .home-sec { padding: 40px 20px; }
}

/* ============================ 404 & Illustrations ============================ */
.nf { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: calc(100vh - 62px); padding: 32px; text-align: center; background: var(--bg-canvas); }
.nf .il { width: 180px; margin-bottom: 12px; }
.nf h1 { font-family: var(--font-display); font-size: 38px; font-weight: 500; letter-spacing: -0.02em; }
.nf p { max-width: 420px; margin: 10px 0 24px; color: var(--ink-secondary); }
.nf .nf-path { font-family: var(--font-mono); font-size: 12.5px; color: var(--ink-muted); margin-bottom: 20px; word-break: break-all; }
.il { display: block; height: auto; }
.il .l { fill: none; stroke: var(--il-line); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.il .l2 { fill: var(--il-line); }
.il .f { fill: var(--il-fill); stroke: var(--il-line); stroke-width: 2; stroke-linejoin: round; }
.il .a { fill: var(--il-accent); }
.il .as { fill: none; stroke: var(--il-accent); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
.il .t { fill: var(--il-line); opacity: 0.35; }
.il .t2 { fill: var(--il-line); opacity: 0.22; }
.il .w { fill: none; stroke: #fff; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
"""

CSS_PAGES = UI_CSS_PAGES
