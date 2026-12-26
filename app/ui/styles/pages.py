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
.stat .spark { position: absolute; right: 16px; top: 16px; width: 64px; height: 24px; color: var(--accent-brand); opacity: 0.9; }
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
.job.detail-minimal { padding: 11px 20px; }
.job-path { margin-top: 4px; font-size: 11.5px; font-family: var(--font-mono); color: var(--ink-muted); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.job-note { margin-top: 4px; font-size: 12.5px; color: var(--status-danger); }
.job-note.warn { color: var(--status-warn); }
.job-note.info { color: var(--ink-muted); }
.job-actions { display: flex; align-items: center; justify-content: flex-end; align-self: center; gap: 4px; flex: none; width: 98px; opacity: 0; transition: opacity 180ms var(--ease); }
.job-actions .icon-btn.sm { width: 30px; height: 30px; flex: none; }
.job:hover .job-actions, .job:focus-within .job-actions, .job-actions.open { opacity: 1; }
.job.lib-row { align-items: center; }
.job.lib-row .lib-mob-size { display: none; }
.job-sel-size { flex: none; align-self: center; width: 84px; text-align: right; font-size: 13px; font-weight: 500; color: var(--ink-secondary); font-variant-numeric: tabular-nums; white-space: nowrap; }
.job-time { flex: none; align-self: center; width: 72px; text-align: right; font-size: 12.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; white-space: nowrap; }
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
  .job-actions { opacity: 1; width: auto; }
  .job-time, .job-sel-size { display: none; }
  .job.lib-row .lib-mob-size { display: inline-flex; }
}
.queue-empty { padding: 8px 0; }

/* ============================ Library ============================ */
.lib-hint { margin-top: 14px; font-size: 12.5px; color: var(--ink-muted); text-align: center; }
.lib-det-sheet { display: flex; flex-direction: column; gap: 2px; min-width: 0; max-width: 100%; overflow-x: hidden; }
.lib-det-deep { min-width: 0; max-width: 100%; overflow-x: hidden; }
.lib-det-sheet .hash { min-width: 0; max-width: 100%; overflow-wrap: anywhere; word-break: break-word; }
.lib-det-acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.lib-det-acts .btn { flex: 1 1 auto; min-width: 112px; justify-content: center; }

/* ============================ Upload ============================ */
.dropzone { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 30px 20px; border: 1.5px dashed var(--border-strong); border-radius: var(--rad-xl); background: var(--bg-surface-1); text-align: center; transition: border-color 180ms var(--ease), background-color 180ms var(--ease); }
.dropzone.dragover { border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.dropzone .il { width: 96px; height: auto; margin-bottom: 4px; }
.dz-title { font-size: 15px; font-weight: 500; }
.dz-sub { font-size: 13px; color: var(--ink-muted); }
.dz-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: center; margin-top: 10px; }
.up-chosen { display: flex; align-items: center; gap: 10px; min-width: 0; padding: 10px 12px; margin-top: 12px; border: 1px solid var(--border-subtle); border-radius: var(--rad-md); background: var(--bg-surface); font-size: 13.5px; }
.up-chosen .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.up-inline-name { flex: 1; min-width: 0; border: 0; background: transparent; color: var(--ink-primary); font: inherit; outline: none; overflow: hidden; text-overflow: ellipsis; }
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
.set-section-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 16px; }
.set-section-title { font-family: var(--font-display); font-size: 26px; font-weight: 500; letter-spacing: -0.015em; line-height: 1.2; }
span.set-section-title { font-size: 18px; }
.set-section-head .row-desc { margin-top: 4px; }
.set-rows { padding: 4px 26px 8px; border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); background: var(--bg-surface); }
.set-rows .set-section-head { margin: 0; padding: 20px 0 10px; }
.row { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 18px 0; border-bottom: 1px solid var(--border-hairline); transition: opacity 180ms var(--ease); }
.row-ico { display: inline-grid; place-items: center; width: 34px; height: 34px; flex: none; border-radius: 10px; background: var(--bg-surface-1); border: 1px solid var(--border-hairline); color: var(--ink-muted); }
.row.colab-disabled { opacity: 0.42; filter: grayscale(0.55); cursor: not-allowed; }
.row.colab-disabled .row-ctl, .row.colab-disabled .kdd-trigger, .row.colab-disabled .sw, .row.colab-disabled input, .row.colab-disabled button { pointer-events: none; cursor: not-allowed; }
.row:last-child { border-bottom: 0; }
.row-main { flex: 1; min-width: 0; }
.row-title { display: flex; align-items: center; flex-wrap: wrap; gap: 8px; font-size: 14px; font-weight: 500; line-height: 1.4; }
.row-desc { margin-top: 2px; font-size: 13px; line-height: 1.5; color: var(--ink-muted); }
.row-ctl { display: flex; align-items: center; justify-content: flex-end; gap: 8px; flex: none; }
.row-ctl > .btn { min-width: 148px; justify-content: center; }
.row-ctl > .kdd, .row-ctl > .input:not([type="time"]) { width: 240px !important; min-width: 240px; max-width: 100%; box-sizing: border-box; }
.row-ctl > .input[type="time"] { width: 132px !important; min-width: 120px; max-width: 140px; box-sizing: border-box; }
.row-ctl.fill { flex: 1 1 320px; max-width: 480px; min-width: 240px; }
.dir-path-wrap { display: flex; flex-wrap: nowrap; align-items: center; gap: 8px; width: 100%; min-width: 0; }
.dir-path-input { flex: 1 1 0; min-width: 0; width: 100% !important; overflow: hidden; text-overflow: ellipsis; }
.dir-path-wrap > .btn { flex: none; }
.speed-preset-ctl { display: flex; flex-direction: column; gap: 8px; width: 100%; max-width: 340px; min-width: 0; }
.speed-preset-ctl > .input { width: 100% !important; min-width: 0; box-sizing: border-box; }
.speed-presets { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 6px; width: 100%; min-width: 0; }
.speed-preset-btn { width: 100%; min-width: 0 !important; padding: 0 6px; height: 32px; justify-content: center; font-family: var(--font-mono); font-size: 12px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; transition: background-color 180ms cubic-bezier(.2,.8,.2,1), border-color 180ms cubic-bezier(.2,.8,.2,1), color 180ms cubic-bezier(.2,.8,.2,1), transform 120ms ease; }
.speed-preset-btn:active { transform: scale(0.96); }
.speed-preset-btn.active { border-color: var(--accent-brand); background: var(--accent-brand-soft); color: var(--accent-brand-ink); }
.set-rows > div:last-child:not(.row) { padding-bottom: 22px; }
.custom-sources-card > .row, .categories-card > .row { border-bottom: 0; padding-bottom: 10px; }
.custom-sources-card .src-form { margin-top: 10px; padding-bottom: 20px; gap: 10px; }
.custom-sources-card #srcName { max-width: 200px !important; }
.custom-sources-card #srcUrl { min-width: 220px !important; }
.categories-card .cat-add-row { padding-bottom: 20px; gap: 10px; border-bottom: 1px solid var(--border-hairline); }
.categories-card #catNew { width: 240px !important; max-width: 240px !important; }
[data-setting-row="rss_feeds"] { padding: 12px 0 22px; }
.row.flash, .row-flash { animation: kRowFlash 1.6s ease-out; }
@keyframes kRowFlash { 0%, 40% { background: var(--accent-focus-soft); } 100% { background: transparent; } }
body.mode-standard .adv-only { display: none !important; }
.hl-match { background: var(--accent-focus-soft); color: var(--accent-focus); border-radius: 3px; padding: 0 1px; }
.set-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.set-table.ep-table { table-layout: fixed; }
.set-table.ep-table th, .set-table.ep-table td { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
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
/* Updates panel */
.upd-panel { display: flex; flex-direction: column; gap: 16px; padding: 18px 0 10px; }
.upd-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; flex-wrap: wrap; }
.upd-head-main { flex: 1; min-width: 220px; }
.upd-title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.upd-ver { font-size: 15px; font-weight: 600; color: var(--ink-primary); }
.upd-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: none; }
.upd-actions .btn { min-width: 132px; justify-content: center; }
.upd-prog.is-restarting .progress > span { animation: kyUpdPulse 1.3s ease-in-out infinite; }
.upd-prog.is-indeterminate .progress > span { width: 38% !important; animation: kyUpdSlide 1.3s cubic-bezier(0.4, 0, 0.2, 1) infinite; will-change: transform; }
@keyframes kyUpdPulse { 0%, 100% { opacity: 1; } 50% { opacity: 0.48; } }
@keyframes kyUpdSlide { 0% { transform: translateX(-115%); } 100% { transform: translateX(300%); } }
.upd-meta-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; }
.upd-meta-cell { display: flex; flex-direction: column; gap: 4px; padding: 12px 14px; border: 1px solid var(--border-hairline); border-radius: var(--rad-md); background: var(--bg-surface-1); min-width: 0; }
.upd-meta-k { font-size: 11.5px; font-weight: 500; color: var(--ink-muted); }
.upd-meta-v { font-size: 13.5px; font-weight: 500; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.upd-prog { display: flex; flex-direction: column; gap: 8px; padding: 12px 14px; border: 1px solid var(--border-hairline); border-radius: var(--rad-md); background: var(--bg-surface-1); }
.upd-prog-top { display: flex; align-items: center; justify-content: space-between; font-size: 12.5px; color: var(--ink-secondary); }
.upd-notes { display: flex; flex-direction: column; gap: 8px; }
.upd-notes-head { font-size: 13px; font-weight: 500; color: var(--ink-primary); }
.upd-notes-body { margin: 0; padding: 12px 14px; max-height: 220px; overflow: auto; border: 1px solid var(--border-hairline); border-radius: var(--rad-md); background: var(--bg-surface-1); color: var(--ink-secondary); font-family: var(--font-mono); font-size: 12px; line-height: 1.55; white-space: pre-wrap; overflow-wrap: anywhere; }
@media (max-width: 640px) { .upd-meta-grid { grid-template-columns: 1fr; } .upd-actions { width: 100%; } .upd-actions .btn { flex: 1 1 0; min-width: 0; justify-content: center; } }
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
  .row-ctl, .row-ctl.fill { width: 100%; justify-content: flex-start; max-width: none; min-width: 0; flex-wrap: wrap; }
  .row-ctl > .kdd, .row-ctl > .input:not([type="time"]) { width: 100% !important; min-width: 0; }
  .row-ctl > .input[type="time"] { width: 132px !important; min-width: 120px; max-width: 140px; }
  .row-ctl > .btn { flex: 1 1 0; min-width: 0; height: 42px; }
  .speed-preset-ctl { max-width: none; }
  .speed-preset-btn { height: 36px; }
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
  .row-ctl .input:not([type="time"]), .row-ctl .kdd { flex: 1; width: 100%; }
  .theme-picker { width: 100%; }
  .theme-picker button { flex: 1; justify-content: center; }
  .home-hero { padding: 48px 16px 36px; }
  .home-actions { flex-direction: column; width: 100%; }
  .home-actions .btn { width: 100%; }
}
"""

CSS_PAGES = UI_CSS_PAGES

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
.help-hero h1 { font-family: var(--font-display); font-size: clamp(2.2rem, 4.6vw, 3.2rem); font-weight: 500; line-height: 1.08; letter-spacing: -0.025em; margin-bottom: 14px; }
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
.help-card h3 { font-family: var(--font-display); font-size: 20px; font-weight: 500; }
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
.doc h2 { margin-bottom: 14px; font-family: var(--font-display); font-size: 28px; font-weight: 500; letter-spacing: -0.015em; line-height: 1.2; }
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
.legal-h1 { margin-bottom: 30px; font-family: var(--font-display); font-size: clamp(2.3rem, 5vw, 3.3rem); font-weight: 500; line-height: 1.06; letter-spacing: -0.03em; }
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
.legal-prose.doc p, .legal-prose.doc li { font-family: var(--font-display); font-size: 17.5px; line-height: 1.65; color: var(--ink-primary); opacity: 0.92; }
.legal-prose.doc h2 { font-size: 27px; }
.doc .btn { font-family: var(--font-ui); }
.cookie-tbl { width: 100%; margin: 18px 0 20px; border-collapse: collapse; font-size: 14px; }
.cookie-tbl th, .cookie-tbl td { padding: 12px 10px; text-align: left; vertical-align: top; border-bottom: 1px solid var(--border-hairline); }
.cookie-tbl th { font-size: 12px; font-weight: 600; color: var(--ink-muted); }
.cookie-tbl td:first-child { width: 32%; font-weight: 500; color: var(--ink-primary); }
.cookie-tbl td { font-family: var(--font-ui); font-size: 14px; color: var(--ink-secondary); }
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
  font-family: var(--font-ui);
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
  font-family: var(--font-ui);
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
