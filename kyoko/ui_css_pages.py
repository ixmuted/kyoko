# kyoko/ui_css_pages.py — Page styles for Transfer Hub, Search Drawer, Inspect Drawer,
# single-column stacked Upload, Claude Library/History, and Claude 2-pane Settings.

CSS_PAGES = r"""
/* ---------- Transfer Hub: Telemetry Strip, One-Liner Composer, Tabs & Quiet Rows ---------- */
.telemetry-strip {
  display: inline-flex; align-items: center; gap: 12px; flex-wrap: wrap;
  font-family: var(--font-mono); font-size: 12.5px; font-variant-numeric: tabular-nums;
  color: var(--ink-secondary);
}
.telemetry-item { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
.telemetry-sep { width: 1px; height: 14px; background: var(--border-hairline); flex-shrink: 0; }
.telemetry-spark { width: 48px; height: 14px; display: block; color: var(--accent-brand); }

.hub-composer {
  display: flex; align-items: center; gap: 8px; height: 48px; padding: 0 8px 0 10px;
  background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: var(--rad-lg);
  margin: 18px 0 22px;
  transition: border-color var(--dur-fast) var(--ease-in-out), box-shadow var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out);
}
.hub-composer:focus-within { border-color: var(--border-strong); box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.035); }
.hub-composer.is-dragover, .hub-composer.dragover { border-style: dashed; border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.composer-icon-btn {
  width: 32px; height: 32px; border-radius: var(--rad-md); display: inline-flex; align-items: center; justify-content: center;
  color: var(--ink-muted); flex-shrink: 0;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.composer-icon-btn:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.composer-input { flex: 1 1 auto; min-width: 0; height: 100%; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font-size: 14px; }
.composer-input::placeholder { color: var(--ink-muted); }
.composer-submit {
  width: 32px; height: 32px; border-radius: 50%; border: 0; flex: 0 0 auto;
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--btn-primary-bg); color: var(--btn-primary-ink); cursor: pointer;
  transition: opacity var(--dur-fast) var(--ease-out), transform var(--dur-fast) var(--ease-out), background-color var(--dur-fast) var(--ease-in-out);
}
.composer-submit:disabled { opacity: 0.32; cursor: default; }
.composer-submit:hover:not(:disabled) { background: var(--btn-primary-hover); transform: translateY(-1px); }

/* Underlined Tab Bar (Hub & Library) */
.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.tab-bar, .tabs {
  display: inline-flex; align-items: center; gap: 4px; border-bottom: 1px solid var(--border-hairline); flex-wrap: wrap;
}
.tab-btn, .nav-pill {
  position: relative; padding: 8px 12px; font-size: 13.5px; font-weight: 500; color: var(--ink-secondary);
  display: inline-flex; align-items: center; gap: 6px; border-bottom: 2px solid transparent; margin-bottom: -1px;
  transition: color var(--dur-fast) var(--ease-in-out), border-color var(--dur-fast) var(--ease-in-out);
}
.tab-btn:hover, .nav-pill:hover { color: var(--ink-primary); }
.tab-btn.active, .nav-pill.active { color: var(--ink-primary); border-bottom-color: var(--ink-primary); }
.tab-btn .n, .nav-pill .n { font-size: 11.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }

.bulk {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  padding: 10px 14px; margin-bottom: 12px; border-radius: var(--rad-md);
  background: var(--bg-surface); border: 1px solid var(--border-subtle);
}

/* Quiet Hover Queue Rows (.q-row / .job) */
.q-list { display: flex; flex-direction: column; }
.q-row, .job {
  position: relative; padding: 14px 12px; border-bottom: 1px solid var(--border-hairline);
  border-radius: var(--rad-md); display: flex; flex-direction: column; gap: 6px;
  transition: background-color var(--dur-fast) var(--ease-in-out);
}
.q-row:last-child, .job:last-child { border-bottom-color: transparent; }
.q-row:hover, .job:hover { background: var(--bg-surface); }
.q-row.selected, .job.selected, .lib-row.selected, .proj-row.selected { background: var(--bg-surface-2); }
#queue input[data-sel], .hist-shell input[data-hsel] { display: none; }
#queue.selecting input[data-sel], .hist-shell.selecting input[data-hsel] { display: inline-grid; }
.q-row-top, .job-top { display: flex; align-items: center; gap: 10px; }
.q-row-info, .job-info { flex: 1; min-width: 0; }
.q-row-name, .job-name { font-size: 14px; font-weight: 500; color: var(--ink-primary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.q-row-meta, .job-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-family: var(--font-mono); font-size: 12px; font-variant-numeric: tabular-nums; color: var(--ink-secondary); margin-top: 2px; }
.job-note { font-size: 12px; color: var(--ink-muted); margin-top: 2px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.q-row-acts, .job-actions {
  display: flex; align-items: center; gap: 4px; flex-shrink: 0;
  opacity: 0; transform: translateX(4px);
  transition: opacity 140ms var(--ease-out), transform 140ms var(--ease-out);
}
.q-row:hover .q-row-acts, .q-row:focus-within .q-row-acts,
.job:hover .job-actions, .job:focus-within .job-actions { opacity: 1; transform: translateX(0); }
@media (hover: none) { .q-row-acts, .job-actions { opacity: 1; transform: none; } }

.progress { height: 2px; border-radius: 99px; background: var(--border-hairline); overflow: hidden; margin-top: 4px; }
.progress > span { display: block; height: 100%; background: var(--accent-brand); border-radius: 99px; transition: width 300ms linear; }
.progress.ok > span { background: var(--status-ok); }
.progress.warn > span { background: var(--status-warn); }
.progress.bad > span { background: var(--status-danger); }
.job-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; font-size: 12px; color: var(--ink-muted); font-variant-numeric: tabular-nums; flex-wrap: wrap; }

/* ---------- Search Drawer & Inspector Drawer ---------- */
.sr-top { position: relative; background: var(--bg-canvas); padding: 14px 20px; border-bottom: 1px solid var(--border-hairline); display: flex; flex-direction: column; gap: 10px; }
.sr-split { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.sr-custom { display: flex; flex-direction: column; gap: 9px; padding-top: 8px; border-top: 1px solid var(--border-hairline); }
.sr-item { padding: 13px 4px; border-bottom: 1px solid var(--border-hairline); display: flex; flex-direction: column; gap: 6px; }
.sr-item:last-child { border-bottom: 0; }
.sr-title { font-size: 14px; font-weight: 500; line-height: 1.4; color: var(--ink-primary); overflow-wrap: anywhere; }
.sr-row { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.sr-meta { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; font-family: var(--font-mono); font-size: 12px; color: var(--ink-secondary); }
.sr-acts { display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.sr-foot { background: var(--bg-canvas); border-top: 1px solid var(--border-hairline); padding: 11px 16px; display: flex; align-items: center; justify-content: center; gap: 14px; }

.insp-tabs { display: flex; gap: 4px; border-bottom: 1px solid var(--border-hairline); margin-bottom: 12px; }
.insp-tab { padding: 8px 12px; font-size: 13px; font-weight: 500; color: var(--ink-secondary); border-bottom: 2px solid transparent; margin-bottom: -1px; transition: color var(--dur-fast) var(--ease-in-out), border-color var(--dur-fast) var(--ease-in-out); }
.insp-tab:hover { color: var(--ink-primary); }
.insp-tab.active { color: var(--ink-primary); border-bottom-color: var(--ink-primary); }
.insp-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 9px 0; border-bottom: 1px solid var(--border-hairline); font-size: 13px; }
.insp-row:last-child { border-bottom: 0; }
.insp-file { display: flex; align-items: center; gap: 9px; padding: 8px 0; border-bottom: 1px solid var(--border-hairline); font-size: 13px; }
.insp-file .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.insp-file .sz { font-family: var(--font-mono); font-size: 12px; color: var(--ink-muted); }

/* ---------- Single-Column Stacked Upload Page ---------- */
.upload-stack { width: 100%; max-width: 720px; margin: 0 auto; display: flex; flex-direction: column; gap: 28px; }
.upload-stats { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 12.5px; color: var(--ink-secondary); }
.upload-divider { border: 0; border-top: 1px solid var(--border-hairline); margin: 12px 0; }
.dropzone {
  padding: 36px 24px; border: 1px dashed var(--border-subtle); border-radius: var(--rad-lg);
  background: var(--bg-surface); text-align: center; cursor: pointer;
  display: flex; flex-direction: column; align-items: center; gap: 8px;
  transition: border-color var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out);
}
.dropzone:hover, .dropzone.dragover { border-color: var(--accent-brand); background: var(--accent-brand-soft); }
.dropzone svg { color: var(--ink-secondary); opacity: 0.6; }
.up-file { display: flex; align-items: center; gap: 10px; padding: 8px 10px; border: 1px solid var(--border-hairline); border-radius: var(--rad-md); font-size: 13px; background: var(--bg-surface); }
.up-file .nm { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.up-file .sz { font-family: var(--font-mono); font-size: 12px; color: var(--ink-muted); }
.list-item { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 13px 10px; border-bottom: 1px solid var(--border-hairline); border-radius: var(--rad-md); transition: background-color var(--dur-fast) var(--ease-in-out); }
.list-item:hover { background: var(--bg-surface); }
.list-item:last-child { border-bottom-color: transparent; }
.list-main { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.list-name { font-size: 14px; font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.list-meta { font-family: var(--font-mono); font-size: 12px; color: var(--ink-secondary); display: flex; align-items: center; gap: 7px; flex-wrap: wrap; margin-top: 2px; }

/* ---------- Library / History (Claude "Your library" Flat Date-Grouped List) ---------- */
.lib-group { margin-top: 26px; }
.lib-group-title, .proj-sec-label { font-size: 12px; font-weight: 500; color: var(--ink-muted); margin-bottom: 8px; padding: 0 12px; }
.lib-row, .proj-row {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 12px 14px; border-radius: var(--rad-lg);
  transition: background-color var(--dur-fast) var(--ease-in-out);
}
.lib-row:hover, .proj-row:hover { background: var(--bg-surface); }
.lib-row-main, .proj-row-left { display: flex; align-items: center; gap: 12px; min-width: 0; flex: 1; }
.lib-row-acts, .proj-row-right {
  display: flex; align-items: center; gap: 6px; flex-shrink: 0;
  opacity: 0; transform: translateX(4px);
  transition: opacity 140ms var(--ease-out), transform 140ms var(--ease-out);
}
.lib-row:hover .lib-row-acts, .lib-row:focus-within .lib-row-acts,
.proj-row:hover .proj-row-right, .proj-row:focus-within .proj-row-right { opacity: 1; transform: translateX(0); }
@media (hover: none) { .lib-row-acts, .proj-row-right { opacity: 1; transform: none; } }
.proj-date { font-size: 12px; color: var(--ink-muted); white-space: nowrap; }
.hist-shell { display: flex; flex-direction: column; gap: 14px; }
.hist-head { display: flex; flex-direction: column; gap: 12px; }
.hist-bar-top { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.hist-filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.hist-body { display: flex; flex-direction: column; gap: 16px; }
.proj-list { display: flex; flex-direction: column; gap: 2px; }

/* ---------- Claude 2-Pane Settings + Live Search Popover ---------- */
.settings-grid { display: grid; grid-template-columns: 224px minmax(0, 1fr); gap: 40px; align-items: start; max-width: 960px; margin: 0 auto; padding: 32px 24px 72px; }
.settings-rail { position: sticky; top: 32px; display: flex; flex-direction: column; gap: 14px; }
.settings-rail-title { font-size: 20px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary); }
.settings-search-wrap { position: relative; }
.settings-nav { display: flex; flex-direction: column; gap: 2px; }
.settings-nav-sep { height: 1px; background: var(--border-hairline); margin: 6px 0; }
.settings-nav-item {
  display: flex; align-items: center; gap: 9px; height: 34px; padding: 0 10px; border-radius: var(--rad-md);
  font-size: 13.5px; color: var(--ink-secondary); width: 100%; text-align: left;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.settings-nav-item svg { width: 15px; height: 15px; opacity: 0.72; flex-shrink: 0; }
.settings-nav-item:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.settings-nav-item.active { background: var(--bg-surface-2); color: var(--ink-primary); font-weight: 500; }
.settings-nav-item.active svg { opacity: 1; }
@media (max-width: 768px) {
  .settings-grid { grid-template-columns: 1fr; gap: 20px; padding: 20px 16px 56px; }
  .settings-rail { position: static; }
  .settings-nav { flex-direction: row; overflow-x: auto; padding-bottom: 4px; }
  .settings-nav-sep { display: none; }
  .settings-nav-item { width: auto; flex-shrink: 0; }
}

.spop, #settingsSearchPopover {
  position: absolute; top: calc(100% + 6px); left: 0; width: min(300px, calc(100vw - 32px));
  max-height: 360px; overflow-y: auto; padding: 6px;
  background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: var(--rad-lg);
  box-shadow: var(--shadow-popover); z-index: var(--z-popover);
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px) scale(0.98);
  transition: opacity var(--dur-fast) var(--ease-out), transform var(--dur-fast) var(--ease-out), visibility var(--dur-fast);
}
.spop[data-open="true"], #settingsSearchPopover[data-open="true"] {
  opacity: 1; visibility: visible; pointer-events: auto; transform: translateY(0) scale(1);
}
.spop-row {
  width: 100%; display: flex; align-items: flex-start; gap: 10px; padding: 8px 10px; border-radius: var(--rad-md);
  text-align: left; color: var(--ink-primary);
  transition: background-color var(--dur-instant) var(--ease-in-out);
}
.spop-row:hover, .spop-row.active { background: var(--bg-surface-2); }
.spop-ico { color: var(--ink-muted); margin-top: 2px; flex-shrink: 0; }
.spop-text { display: flex; flex-direction: column; gap: 1px; min-width: 0; }
.spop-cat { font-size: 13px; font-weight: 500; color: var(--ink-primary); }
.spop-sub { font-size: 12px; color: var(--ink-secondary); }
.spop-empty { padding: 14px 10px; font-size: 12.5px; color: var(--ink-muted); text-align: center; }
.hl-match { background: transparent; color: var(--accent-focus); font-weight: 600; }

.row {
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  padding: 14px 0; border-bottom: 1px solid var(--border-hairline); flex-wrap: wrap;
  border-radius: var(--rad-sm); transition: box-shadow 260ms var(--ease-out), background-color 260ms var(--ease-out);
}
.row:last-child { border-bottom: 0; }
.row-flash { box-shadow: inset 0 0 0 1px var(--accent-focus); background: var(--info-soft); padding-left: 10px; padding-right: 10px; }
.row-main { flex: 1; min-width: 200px; }
.row-title { font-size: 14px; font-weight: 500; color: var(--ink-primary); display: flex; align-items: center; gap: 6px; flex-wrap: wrap; }
.row-title.danger { color: var(--status-danger); }
.row-desc { font-size: 12.5px; color: var(--ink-secondary); margin-top: 2px; }
.row-ctl { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.row-ctl.fill { flex: 1; min-width: 220px; max-width: 360px; }
@media (max-width: 640px) { .row-ctl.fill { min-width: 0; width: 100%; max-width: none; } }
.row.colab-disabled { opacity: 0.45; }

.theme-picker { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 10px; width: min(336px, 100%); }
.theme-opt { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 7px 6px; border-radius: var(--rad-lg); border: 1.5px solid var(--border-hairline); background: var(--bg-surface); transition: border-color var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out); }
.theme-opt:hover { border-color: var(--border-subtle); }
.theme-opt.active { border-color: var(--accent-focus); background: var(--bg-surface-2); }
.theme-opt svg { width: 100%; height: auto; max-width: 96px; display: block; border-radius: 7px; }
.theme-opt span { font-size: 12px; color: var(--ink-secondary); font-weight: 500; }
.theme-opt.active span { color: var(--ink-primary); }
.set-bar {
  position: fixed; left: 50%; bottom: 22px; transform: translateX(-50%) translateY(16px); z-index: var(--z-modal);
  display: flex; align-items: center; gap: 14px; padding: 9px 12px 9px 18px; width: max-content; max-width: calc(100vw - 28px);
  background: var(--bg-surface); border: 1px solid var(--border-subtle); border-radius: var(--rad-pill); box-shadow: var(--shadow-modal);
  opacity: 0; pointer-events: none; transition: opacity var(--dur-med) var(--ease-out), transform var(--dur-med) var(--ease-out);
}
.set-bar.show { opacity: 1; pointer-events: auto; transform: translateX(-50%) translateY(0); }
body.mode-standard .adv-only { display: none !important; }
.set-adv-footer { display: flex; justify-content: center; margin-top: 24px; padding-top: 8px; }
.sc-btn { min-width: 112px; font-family: var(--font-mono); font-size: 12.5px; }
.sc-btn.recording { border-color: var(--accent-focus); color: var(--accent-focus); background: var(--info-soft); }
.fp-path-pill { flex: 1; min-width: 0; padding: 7px 12px; border-radius: var(--rad-md); background: var(--bg-surface-2); border: 1px solid var(--border-hairline); font-family: var(--font-mono); font-size: 12.5px; color: var(--ink-secondary); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.fp-list { border: 1px solid var(--border-hairline); border-radius: var(--rad-lg); overflow: hidden; max-height: 290px; overflow-y: auto; background: var(--bg-surface); }
.fp-item { display: flex; align-items: center; gap: 10px; padding: 10px 14px; border-bottom: 1px solid var(--border-hairline); font-size: 13.5px; cursor: pointer; }
.fp-item:last-child { border-bottom: 0; }
.fp-item:hover { background: var(--bg-surface-2); }
.fp-item.picked { background: var(--info-soft); }
.rule-row { display: grid; grid-template-columns: 1fr 180px auto; gap: 8px; align-items: center; }
@media (max-width: 640px) { .rule-row { grid-template-columns: 1fr; } }
"""
