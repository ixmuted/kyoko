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

.stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin: 16px 0 28px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); overflow: hidden; }
.stat { position: relative; padding: 14px 18px 14px; min-width: 0; border-right: 1px solid var(--border-hairline); }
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

.job { position: relative; display: flex; align-items: flex-start; gap: 14px; padding: 16px 20px; border-bottom: 1px solid var(--border-hairline); transition: background-color 180ms var(--ease); content-visibility: auto; contain-intrinsic-size: auto 74px; }
.job:last-child { border-bottom: 0; }
.job:hover { background: var(--bg-surface-1); }
.job.selected, .job.selected:hover { background: var(--accent-brand-soft); }
.job-check { display: none; align-items: center; align-self: center; flex: none; }
.selecting .job-check { display: flex; }
.selecting .job { cursor: pointer; }
.selecting .job-actions { visibility: hidden; }
.job-ico { display: grid; place-items: center; flex: none; width: 38px; height: 38px; border-radius: 11px; background: var(--bg-surface-2); color: var(--ink-secondary); transition: background-color 180ms var(--ease), color 180ms var(--ease); }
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
.job-actions { display: flex; align-items: center; align-self: center; gap: 2px; flex: none; opacity: 0; transition: opacity 180ms var(--ease); }
.job:hover .job-actions, .job:focus-within .job-actions, .job-actions.open { opacity: 1; }
.job-time { flex: none; align-self: center; font-size: 12.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
@media (hover: none) { .job-actions { opacity: 1; } }
@media (max-width: 640px) {
  .composer { flex-wrap: wrap; padding: 10px 10px 10px 14px; }
  .composer input { flex: 1 1 70%; }
  .composer-actions { flex: 1 1 100%; }
  .composer-actions .btn { flex: 1; }
  .job-line { flex-wrap: wrap; row-gap: 5px; }
  .job-name { flex: 1 1 100%; }
  .job-actions [data-inspect] { display: none; }
  .job { gap: 12px; padding: 14px; }
  .job-ico { width: 34px; height: 34px; border-radius: 10px; }
  .job-actions { opacity: 1; }
  .job-time { display: none; }
}
.queue-empty { padding: 8px 0; }

/* ============================ Library ============================ */
.lib-hint { margin-top: 14px; font-size: 12.5px; color: var(--ink-muted); text-align: center; }
.lib-det-sheet { display: flex; flex-direction: column; gap: 2px; }
.lib-det-acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.lib-det-acts .btn { flex: 1 1 auto; min-width: 112px; justify-content: center; }

/* ============================ Upload ============================ */
.dropzone { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 30px 20px; border: 1.5px dashed var(--border-strong); border-radius: var(--rad-xl); background: var(--bg-surface-1); text-align: center; transition: border-color 180ms var(--ease), background-color 180ms var(--ease); }
.dropzone.dragover { border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.dropzone .il { width: 96px; height: auto; margin-bottom: 4px; }
.dz-title { font-size: 15px; font-weight: 500; }
.dz-sub { font-size: 13px; color: var(--ink-muted); }
.dz-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-top: 10px; }
.up-chosen { display: flex; align-items: center; gap: 10px; padding: 10px 12px; margin-top: 12px; border: 1px solid var(--border-subtle); border-radius: var(--rad-md); background: var(--bg-surface); font-size: 13.5px; }
.up-chosen .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.up-res-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin-top: 4px; }
.up-res-grid .btn { width: 100%; height: 40px; padding: 0 12px; font-size: 13px; justify-content: center; }
@media (max-width: 640px) { .up-res-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } .up-res-grid .btn { height: 44px; } }
.form-card { display: flex; flex-direction: column; gap: 20px; padding: 26px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.form-card-head { display: flex; align-items: center; gap: 12px; }
.form-card-head .tile { display: grid; place-items: center; width: 40px; height: 40px; border-radius: 12px; background: var(--accent-brand-soft); color: var(--accent-brand-ink); flex: none; }
.form-card-title { font-family: var(--font-display); font-size: 21px; font-weight: 500; line-height: 1.2; }
.form-card-sub { font-size: 13px; color: var(--ink-muted); margin-top: 2px; }
.form-hint { font-size: 12.5px; color: var(--ink-muted); }
.form-row-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.form-foot { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding-top: 4px; }
.accordion { border: 1px solid var(--border-subtle); border-radius: var(--rad-lg); background: var(--bg-surface-1); }
.accordion-head { display: flex; align-items: center; justify-content: space-between; width: 100%; height: 44px; padding: 0 14px; border: 0; background: transparent; font-size: 13.5px; font-weight: 500; color: var(--ink-secondary); cursor: pointer; transition: color 180ms var(--ease); }
.accordion-head:hover { color: var(--ink-primary); }
.accordion-head .chev { display: inline-flex; transition: transform 220ms var(--ease); }
.accordion.open .accordion-head .chev { transform: rotate(180deg); }
.accordion-body { display: none; padding: 16px 14px 18px; border-top: 1px solid var(--border-hairline); }
.accordion-body[data-open="true"] { display: block; animation: kyPageSwap 200ms var(--ease) both; }
.accordion-body .form-row-2 + .form-row-2, .accordion-body .field + .field, .accordion-body .form-row-2 + .field, .accordion-body .field + .form-row-2 { margin-top: 14px; }
.sec-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin: 36px 0 12px; }
.sec-title { display: flex; align-items: center; gap: 10px; font-family: var(--font-display); font-size: 22px; font-weight: 500; }
@media (max-width: 640px) { .form-row-2 { grid-template-columns: 1fr; } .form-card { padding: 18px; } }

/* ============================ Settings ============================ */
@media (min-width: 900px) {
  .page.settings-page { display: flex; flex-direction: column; height: 100vh; height: 100dvh; overflow: hidden; padding-bottom: 0; }
  .page.settings-page > .page-head { flex: none; }
  .page.settings-page .set-shell { flex: 1; min-height: 0; align-items: stretch; overflow: hidden; }
  .page.settings-page .set-rail { position: static; height: 100%; overflow-y: hidden; padding-bottom: 8px; scrollbar-width: none; -ms-overflow-style: none; }
  .page.settings-page .set-rail::-webkit-scrollbar { display: none; }
  .page.settings-page .set-pane { height: 100%; overflow-y: auto; padding-right: 0; padding-bottom: 16px; overscroll-behavior: contain; scrollbar-width: none; -ms-overflow-style: none; }
  .page.settings-page .set-pane::-webkit-scrollbar { display: none; }
  .page.settings-page .set-pane.no-scroll { overflow-y: hidden; }
  .page.settings-page .set-rail.can-scroll { overflow-y: auto; }
}
.set-shell { display: grid; grid-template-columns: 256px minmax(0, 1fr); gap: 40px; align-items: start; }
.set-rail { position: sticky; top: 24px; display: flex; flex-direction: column; gap: 14px; }
.set-rail-title { display: none; }
.set-search-wrap { position: relative; }
.set-nav { display: flex; flex-direction: column; gap: 2px; }
.set-nav-sep { height: 1px; margin: 8px 6px; background: var(--border-hairline); }
.set-nav-btn { display: flex; align-items: center; gap: 10px; width: 100%; height: 36px; padding: 0 10px; border: 0; border-radius: var(--rad-md); background: transparent; color: var(--ink-secondary); font-size: 14px; text-align: left; cursor: pointer; transition: background-color 180ms var(--ease), color 180ms var(--ease); }
.set-nav-btn:hover { background: var(--hover); color: var(--ink-primary); }
.set-nav-btn.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.set-nav-btn[data-cat-btn="danger"] { color: var(--status-danger); }
.set-nav-btn[data-cat-btn="danger"].active { background: var(--status-danger-soft); }
.set-pane { min-width: 0; }
.set-section:not([hidden]) { animation: kyPageSwap 200ms var(--ease) both; }
.set-section-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.set-section-title { font-family: var(--font-display); font-size: 26px; font-weight: 500; letter-spacing: -0.015em; line-height: 1.2; }
span.set-section-title { font-size: 18px; }
.set-section-head .row-desc { margin-top: 4px; }
.set-rows { padding: 4px 26px 8px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.set-rows .set-section-head { margin: 0; padding: 20px 0 10px; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 28px; padding: 18px 0; border-bottom: 1px solid var(--border-hairline); transition: opacity 180ms var(--ease); }
.row.colab-disabled { opacity: 0.56; }
.row:last-child { border-bottom: 0; }
.row-main { flex: 1; min-width: 0; }
.row-title { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 14px; font-weight: 500; line-height: 1.4; }
.row-desc { margin-top: 2px; font-size: 13px; line-height: 1.5; color: var(--ink-muted); }
.row-ctl { display: flex; align-items: center; justify-content: flex-end; gap: 8px; flex: none; }
.row-ctl > .btn { min-width: 148px; justify-content: center; }
.row-ctl.fill { flex: 1; max-width: 480px; }
.set-rows > div:last-child:not(.row) { padding-bottom: 22px; }
.custom-sources-card > .row, .categories-card > .row { border-bottom: 0; padding-bottom: 10px; }
.custom-sources-card .src-form { margin-top: 10px; padding-bottom: 20px; gap: 10px; }
.custom-sources-card #srcName { max-width: 200px !important; }
.custom-sources-card #srcUrl { min-width: 220px !important; }
.categories-card .cat-add-row { padding-bottom: 20px; gap: 10px; border-bottom: 1px solid var(--border-hairline); }
.categories-card #catNew { max-width: 280px !important; }
[data-setting-row="rss_feeds"] { padding: 12px 0 22px; }
.row.flash, .row-flash { animation: kRowFlash 1.6s ease-out; }
@keyframes kRowFlash { 0%, 40% { background: var(--accent-focus-soft); } 100% { background: transparent; } }
body.mode-standard .adv-only { display: none !important; }
.hl-match { background: var(--accent-focus-soft); color: var(--accent-focus); border-radius: 3px; padding: 0 1px; }
.set-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.set-table th { padding: 8px 10px; border-bottom: 1px solid var(--border-subtle); font-size: 12px; font-weight: 500; text-align: left; color: var(--ink-muted); }
.set-table td { padding: 10px; border-bottom: 1px solid var(--border-hairline); color: var(--ink-secondary); }
.set-table tr:last-child td { border-bottom: 0; }
.theme-picker { display: flex; gap: 10px; }
.theme-opt { width: 92px; padding: 4px; border: 1.5px solid var(--border-subtle); border-radius: var(--rad-lg); background: transparent; cursor: pointer; transition: border-color 180ms var(--ease), box-shadow 180ms var(--ease); }
.theme-opt:hover { border-color: var(--border-strong); }
.theme-opt.active { border-color: var(--accent-brand); box-shadow: 0 0 0 3px var(--accent-brand-soft); }
.theme-opt svg { width: 100%; height: auto; border-radius: 8px; }
.sc-btn { display: inline-flex; align-items: center; gap: 6px; min-width: 110px; height: 30px; padding: 0 10px; border: 1px solid var(--border-medium); border-radius: var(--rad-sm); background: var(--bg-surface-1); color: var(--ink-primary); font-family: var(--font-mono); font-size: 12px; cursor: pointer; }
.sc-btn.recording { border-color: var(--accent-brand); background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.spop { position: absolute; top: calc(100% + 6px); left: 0; right: 0; max-width: none; max-height: 340px; overflow-y: auto; transform-origin: top center; }
.spop-row { display: flex; align-items: center; gap: 12px; width: 100%; padding: 8px 10px; border: 0; border-radius: var(--rad-sm); background: transparent; text-align: left; cursor: pointer; color: var(--ink-secondary); transition: background-color 160ms var(--ease), color 160ms var(--ease); }
.spop-row:hover, .spop-row.on { background: var(--hover); color: var(--ink-primary); }
.spop-ico { display: inline-flex; flex: none; color: var(--ink-muted); }
.spop-text { display: flex; flex-direction: column; min-width: 0; }
.spop-cat { font-size: 12px; color: var(--ink-muted); }
.spop-sub { font-size: 13.5px; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.spop-empty { padding: 14px; font-size: 13px; color: var(--ink-muted); text-align: center; }
.spop .menu-item { height: auto; min-height: 40px; padding: 8px 10px; }
.set-pane [data-cat-pane="danger"] .set-rows { border-color: color-mix(in srgb, var(--status-danger) 35%, transparent); }
@media (max-width: 899px), (hover: none) and (pointer: coarse) {
  [data-cat-btn="shortcuts"], [data-cat-pane="shortcuts"], [data-cat="shortcuts"] { display: none !important; }
}
@media (max-width: 899px) {
  .page.settings-page { height: auto; overflow: visible; padding-bottom: 84px; }
  .page.settings-page .set-shell { overflow: visible; grid-template-columns: minmax(0, 1fr); gap: 16px; }
  .page.settings-page .set-rail, .page.settings-page .set-pane { height: auto; overflow: visible; padding-right: 0; }
  .set-rail { position: sticky; top: 54px; z-index: 25; margin: 0 -16px; padding: 10px 16px 8px; background: color-mix(in srgb, var(--bg-canvas) 94%, transparent); -webkit-backdrop-filter: blur(10px); backdrop-filter: blur(10px); border-bottom: 1px solid var(--border-hairline); }
  .set-nav { flex-direction: row; overflow-x: auto; gap: 6px; padding: 2px 0; scrollbar-width: none; -webkit-overflow-scrolling: touch; }
  .set-nav::-webkit-scrollbar { display: none; }
  .set-nav-btn { width: auto; flex: none; height: 36px; padding: 0 14px; border: 1px solid var(--border-subtle); border-radius: var(--rad-pill); background: var(--bg-surface); }
  .set-nav-btn[aria-current="true"] { border-color: var(--accent-brand); background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
  .set-nav-sep { display: none; }
  .set-rows { padding: 0 16px; }
  .row { flex-direction: column; align-items: stretch; gap: 12px; }
  .row-ctl, .row-ctl.fill { width: 100%; justify-content: flex-start; max-width: none; flex-wrap: wrap; }
  .row-ctl > .btn { flex: 1 1 0; min-width: 0; height: 42px; }
  .theme-picker { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); width: 100%; }
  .theme-opt { width: 100%; }
}

/* ============================ Home ============================ */
.home { min-height: 100vh; background: var(--bg-canvas); }
.home-nav { position: sticky; top: 0; z-index: 60; background: color-mix(in srgb, var(--bg-canvas) 86%, transparent); -webkit-backdrop-filter: blur(14px); backdrop-filter: blur(14px); border-bottom: 1px solid var(--border-hairline); }
.home-nav-in { display: flex; align-items: center; justify-content: center; gap: 12px; max-width: 1180px; height: 74px; margin: 0 auto; padding: 0 28px; }
.home-brand { display: inline-flex; align-items: center; gap: 12px; text-decoration: none; color: var(--ink-primary); }
.home-brand .brand-avatar { width: 34px; height: 34px; border-radius: 10px; }
.home-brand .sb-wordmark { font-size: 27px; }
.home-links { display: flex; align-items: center; gap: 4px; margin-left: 24px; flex: 1; }
.home-link { display: inline-flex; align-items: center; height: 36px; padding: 0 13px; border-radius: var(--rad-sm); color: var(--ink-secondary); font-size: 15px; text-decoration: none; transition: background-color 120ms, color 120ms; }
.home-link:hover { background: var(--hover); color: var(--ink-primary); }
.home-link.active { color: var(--ink-primary); font-weight: 500; }
.home-menu-btn { display: none; }
.home-menu { display: none; }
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
  .home-links, .home-nav-in > .btn.primary { display: none; }
  .home-menu-btn { display: inline-grid; margin-left: auto; }
  .home-menu { position: absolute; left: 0; right: 0; top: 100%; flex-direction: column; gap: 2px; padding: 10px 16px 16px; background: var(--bg-canvas); border-bottom: 1px solid var(--border-subtle); }
  .home-menu.open { display: flex; }
  .home-menu a { display: flex; align-items: center; height: 44px; padding: 0 12px; border-radius: var(--rad-md); color: var(--ink-primary); text-decoration: none; font-size: 15px; }
  .home-menu a:hover { background: var(--hover); }
  .feat-grid { grid-template-columns: minmax(0, 1fr); }
  .qs { grid-template-columns: minmax(0, 1fr); padding: 24px; gap: 24px; }
  .home-sec { padding: 40px 20px; }
}

/* ============================ 404 ============================ */
.nf { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: calc(100vh - 62px); padding: 32px; text-align: center; background: var(--bg-canvas); }
.nf .il { width: 180px; margin-bottom: 12px; }
.nf h1 { font-family: var(--font-display); font-size: 38px; font-weight: 500; letter-spacing: -0.02em; }
.nf p { max-width: 420px; margin: 10px 0 24px; color: var(--ink-secondary); }
.nf .nf-path { font-family: var(--font-mono); font-size: 12.5px; color: var(--ink-muted); margin-bottom: 20px; word-break: break-all; }
/* ============================ Illustrations ============================ */
.il { display: block; height: auto; }
.il .l { fill: none; stroke: var(--il-line); stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.il .l2 { fill: var(--il-line); }
.il .f { fill: var(--il-fill); stroke: var(--il-line); stroke-width: 2; stroke-linejoin: round; }
.il .a { fill: var(--il-accent); }
.il .as { fill: none; stroke: var(--il-accent); stroke-width: 2.4; stroke-linecap: round; stroke-linejoin: round; }
.il .t { fill: var(--il-line); opacity: 0.35; }
.il .t2 { fill: var(--il-line); opacity: 0.22; }
.il .w { fill: none; stroke: #fff; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }

@media (max-width: 640px) {
  .stats { gap: 8px; }
  .stat { padding: 12px 14px; }
  .stat-v { font-size: 20px; }
  .composer-actions { width: 100%; justify-content: flex-end; }
  .job-row { padding: 14px; gap: 10px; }
  .job-meta { gap: 6px; font-size: 12px; }
  .dropzone { padding: 28px 16px; }
  .up-card { padding: 16px; }
  .hist-row { flex-wrap: wrap; gap: 10px; padding: 14px; }
  .hist-acts { width: 100%; justify-content: flex-end; opacity: 1; }
  .set-table { display: block; width: 100%; overflow-x: auto; -webkit-overflow-scrolling: touch; }
  .set-table thead, .set-table tbody { min-width: 440px; }
  .row-ctl { width: 100%; justify-content: flex-start; }
  .row-ctl .input, .row-ctl .kdd { flex: 1; width: 100%; }
  .theme-picker { width: 100%; }
  .theme-picker button { flex: 1; justify-content: center; }
  .home-hero { padding: 48px 16px 36px; }
  .home-actions { flex-direction: column; width: 100%; }
  .home-actions .btn { width: 100%; }
}
"""

CSS_PAGES = UI_CSS_PAGES
