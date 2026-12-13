# kyoko/ui_css_components.py — Panels, badges, chips, search history chips, custom selects,
# animated popovers/kebab menus, modals, Command Palette, drawers, accordions, toasts, and cookie notice.

CSS_COMPONENTS = r"""
/* ---------- Hairline Panels, Badges, Tiles ---------- */
.panel {
  background: var(--bg-surface); border: 1px solid var(--border-hairline);
  border-radius: var(--rad-lg); padding: 20px;
}
.panel.flush { padding: 0; overflow: hidden; }
.panel.danger { border-color: rgba(224, 108, 101, 0.28); }
.panel-head { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; margin-bottom: 14px; }
.panel.flush > .panel-head { padding: 14px 18px; margin: 0; border-bottom: 1px solid var(--border-hairline); }
.panel-title { font-size: 15px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px; letter-spacing: -0.01em; color: var(--ink-primary); }
.panel-title svg { color: var(--ink-secondary); flex-shrink: 0; }
.panel-sub { font-size: 12.5px; color: var(--ink-secondary); margin-top: 3px; }

.badge {
  display: inline-flex; align-items: center; gap: 5px; padding: 2px 8px;
  border-radius: var(--rad-pill); font-size: 11.5px; font-weight: 500;
  background: var(--bg-surface-2); border: 1px solid var(--border-hairline); color: var(--ink-secondary);
  white-space: nowrap; font-variant-numeric: tabular-nums;
}
.badge.acc { background: var(--accent-brand-soft); color: var(--accent-brand); border-color: transparent; }
.badge.success { background: var(--status-ok-soft); color: var(--status-ok); border-color: transparent; }
.badge.warn { background: var(--status-warn-soft); color: var(--status-warn); border-color: transparent; }
.badge.bad { background: var(--status-danger-soft); color: var(--status-danger); border-color: transparent; }
.badge.info { background: var(--info-soft); color: var(--accent-focus); border-color: transparent; }

.live-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--status-ok); display: inline-block; flex-shrink: 0; }
.live-dot.off { background: var(--status-danger); }
.live-dot.webrtc { background: var(--accent-brand); }
.live-dot.both { background: var(--accent-focus); }

.tile, .logo-tile {
  width: 36px; height: 36px; border-radius: var(--rad-md); flex-shrink: 0;
  background: var(--bg-surface-2); border: 1px solid var(--border-hairline); color: var(--ink-secondary);
  display: inline-flex; align-items: center; justify-content: center;
}
.tile.sm { width: 30px; height: 30px; border-radius: var(--rad-sm); }
.tile.lg { width: 44px; height: 44px; border-radius: var(--rad-lg); }

/* ---------- Chips & Search History Chips ---------- */
.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
  border-radius: var(--rad-pill); background: var(--bg-surface-2);
  border: 1px solid var(--border-hairline); font-size: 12.5px; color: var(--ink-secondary); cursor: pointer;
  transition: background-color var(--dur-fast) var(--ease-in-out), border-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.chip:hover { background: var(--bg-surface-3); color: var(--ink-primary); }
.chip.active { background: var(--bg-surface-3); border-color: var(--border-strong); color: var(--ink-primary); }
.chip .x { display: inline-flex; color: var(--ink-muted); margin-left: 2px; }
.chip .x:hover { color: var(--ink-primary); }

.shist-wrap { display: flex; flex-direction: column; gap: 8px; }
.shist-head { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.shist-label { font-size: 11px; font-weight: 500; letter-spacing: 0.04em; text-transform: uppercase; color: var(--ink-muted); }
.shist-clear-all { font-size: 12px; color: var(--ink-muted); transition: color var(--dur-fast) var(--ease-in-out); }
.shist-clear-all:hover { color: var(--ink-primary); }
.shist-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.shist-chip {
  display: inline-flex; align-items: center; gap: 4px; height: 28px; padding: 0 5px 0 10px;
  border-radius: var(--rad-pill); background: var(--bg-surface); border: 1px solid var(--border-hairline);
  font-size: 12.5px; color: var(--ink-secondary);
  transition: background-color var(--dur-fast) var(--ease-in-out), border-color var(--dur-fast) var(--ease-in-out), opacity 110ms var(--ease-exit), transform 110ms var(--ease-exit);
}
.shist-chip:hover { background: var(--bg-surface-2); border-color: var(--border-subtle); color: var(--ink-primary); }
.shist-query { font-size: 12.5px; color: inherit; max-width: 180px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.shist-del {
  width: 18px; height: 18px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center;
  color: var(--ink-muted); opacity: 0.6;
  transition: opacity var(--dur-instant) var(--ease-in-out), background-color var(--dur-instant) var(--ease-in-out), color var(--dur-instant) var(--ease-in-out);
}
.shist-del:hover { opacity: 1; background: var(--bg-surface-3); color: var(--ink-primary); }

/* ---------- Segmented Controls & Hash ---------- */
.seg-group {
  display: inline-grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 3px;
  padding: 3px; background: var(--bg-surface-2); border: 1px solid var(--border-hairline); border-radius: var(--rad-md);
}
.seg-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  height: 30px; padding: 0 12px; border-radius: var(--rad-sm); font-size: 12.5px; font-weight: 500;
  color: var(--ink-muted); white-space: nowrap;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.seg-btn:hover { color: var(--ink-primary); }
.seg-btn.active { background: var(--bg-surface); color: var(--ink-primary); box-shadow: var(--shadow-sm); }

.hash {
  font-family: var(--font-mono); font-size: 12px; padding: 10px 12px;
  background: var(--bg-surface-1); border: 1px solid var(--border-hairline); border-radius: var(--rad-md);
  overflow-wrap: anywhere; color: var(--ink-secondary); user-select: all;
}

/* ---------- Custom Select Dropdown (.kdd) ---------- */
.kdd { position: relative; display: inline-block; }
.kdd.block { display: block; width: 100%; }
.kdd-native { position: absolute; opacity: 0; pointer-events: none; width: 1px; height: 1px; }
.kdd-trigger {
  width: 100%; height: 36px; padding: 0 11px; border-radius: var(--rad-md);
  background: var(--bg-surface); border: 1px solid var(--border-subtle); color: var(--ink-primary);
  display: flex; align-items: center; justify-content: space-between; gap: 8px; font-size: 13.5px;
  transition: border-color var(--dur-fast) var(--ease-in-out), background-color var(--dur-fast) var(--ease-in-out);
}
.kdd.sm .kdd-trigger { height: 32px; font-size: 12.5px; border-radius: var(--rad-sm); padding: 0 10px; }
.kdd-trigger:hover:not(:disabled) { border-color: var(--border-strong); background: var(--bg-surface-2); }
.kdd.open .kdd-trigger { border-color: var(--border-strong); }
.kdd-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kdd-label.ph { color: var(--ink-muted); }
.kdd-chev { display: inline-flex; color: var(--ink-muted); transition: transform var(--dur-fast) var(--ease-out); flex-shrink: 0; }
.kdd.open .kdd-chev { transform: rotate(180deg); }
.kdd-pop {
  position: fixed; z-index: var(--z-pop); max-height: 260px; overflow-y: auto; padding: 5px;
  background: var(--bg-surface); border: 1px solid var(--border-subtle);
  border-radius: var(--rad-lg); box-shadow: var(--shadow-popover);
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px) scale(0.98);
  transition: opacity var(--dur-fast) var(--ease-out), transform var(--dur-fast) var(--ease-out), visibility var(--dur-fast);
}
.kdd-pop.active { opacity: 1; visibility: visible; pointer-events: auto; transform: translateY(0) scale(1); }
.kdd-opt {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 7px 10px; border-radius: var(--rad-sm); font-size: 13px; color: var(--ink-secondary); cursor: pointer;
  transition: background-color var(--dur-instant) var(--ease-in-out), color var(--dur-instant) var(--ease-in-out);
}
.kdd-opt:hover, .kdd-opt.kb { background: var(--bg-surface-2); color: var(--ink-primary); }
.kdd-opt.selected { color: var(--ink-primary); font-weight: 500; }
.kdd-opt .ck { opacity: 0; color: var(--ink-primary); display: inline-flex; }
.kdd-opt.selected .ck { opacity: 1; }

/* ---------- Smooth Popover & Simplified Kebab Menu ---------- */
.popover-surface, .menu-pop, .kebab-menu {
  position: fixed; z-index: var(--z-pop); min-width: 196px; padding: 6px;
  background: var(--bg-surface); border: 1px solid var(--border-subtle);
  border-radius: var(--rad-lg); box-shadow: var(--shadow-popover);
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px) scale(0.98);
  transition: opacity var(--dur-fast) var(--ease-out), transform var(--dur-fast) var(--ease-out), visibility var(--dur-fast);
}
.popover-surface[data-open="true"], .menu-pop.active, .kebab-menu[data-open="true"] {
  opacity: 1; visibility: visible; pointer-events: auto; transform: translateY(0) scale(1);
}
.menu-item {
  width: 100%; display: flex; align-items: center; gap: 9px; padding: 7px 10px;
  border-radius: var(--rad-md); font-size: 13px; color: var(--ink-secondary); text-align: left;
  transition: background-color var(--dur-instant) var(--ease-in-out), color var(--dur-instant) var(--ease-in-out);
}
.menu-item svg { width: 15px; height: 15px; opacity: 0.78; flex-shrink: 0; }
.menu-item:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.menu-item:hover svg { opacity: 1; }
.menu-item.danger { color: var(--status-danger); }
.menu-item.danger:hover { background: var(--status-danger-soft); color: var(--status-danger); }
.menu-sep { height: 1px; background: var(--border-hairline); margin: 4px 6px; }

/* ---------- Animated Modals (.modal-backdrop / .modal-scrim) ---------- */
.modal-backdrop, .modal-scrim {
  position: fixed; inset: 0; z-index: var(--z-modal); padding: 20px;
  background: var(--bg-scrim); backdrop-filter: blur(6px);
  display: flex; align-items: center; justify-content: center;
  opacity: 0; visibility: hidden; pointer-events: none;
  transition: opacity var(--dur-med) var(--ease-out), visibility var(--dur-med);
}
.modal-backdrop.open, .modal-backdrop[data-open="true"], .modal-scrim[data-open="true"] {
  opacity: 1; visibility: visible; pointer-events: auto;
}
.modal-card, .modal-dialog {
  width: min(460px, 100%); background: var(--bg-surface);
  border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); padding: 20px;
  box-shadow: var(--shadow-modal); display: flex; flex-direction: column; gap: 12px;
  transform: translateY(8px) scale(0.985); transition: transform var(--dur-med) var(--ease-out);
}
.modal-backdrop.open .modal-card, .modal-backdrop[data-open="true"] .modal-card, .modal-scrim[data-open="true"] .modal-dialog {
  transform: translateY(0) scale(1);
}
.modal-card.lg { width: min(560px, 100%); }
.modal-card.flush-head { padding: 0; overflow: hidden; gap: 0; }
.modal-head-bar {
  background: var(--bg-surface); border-bottom: 1px solid var(--border-hairline);
  padding: 14px 18px; display: flex; align-items: center; justify-content: space-between; gap: 10px;
}
.modal-inner { padding: 18px; display: flex; flex-direction: column; gap: 14px; }
.modal-title { font-size: 16px; font-weight: 600; letter-spacing: -0.015em; color: var(--ink-primary); }
.modal-text { font-size: 13.5px; color: var(--ink-secondary); line-height: 1.5; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 4px; }

/* ---------- Command Palette (Claude Style, Ctrl+K) ---------- */
.palette-bg {
  position: fixed; inset: 0; z-index: calc(var(--z-modal) + 10); padding: 13vh 16px 16px;
  background: var(--bg-scrim); backdrop-filter: blur(6px);
  display: flex; align-items: flex-start; justify-content: center;
  opacity: 0; visibility: hidden; pointer-events: none;
  transition: opacity var(--dur-med) var(--ease-out), visibility var(--dur-med);
}
.palette-bg.open, .palette-bg[data-open="true"] { opacity: 1; visibility: visible; pointer-events: auto; }
.palette-card {
  width: min(620px, 100%); background: var(--bg-surface);
  border: 1px solid var(--border-subtle); border-radius: var(--rad-xl); box-shadow: var(--shadow-modal);
  overflow: hidden; transform: translateY(6px) scale(0.985);
  transition: transform var(--dur-med) var(--ease-out);
}
.palette-bg.open .palette-card, .palette-bg[data-open="true"] .palette-card { transform: translateY(0) scale(1); }
.palette-head {
  display: flex; align-items: center; gap: 10px; height: 52px; padding: 0 16px;
  border-bottom: 1px solid var(--border-hairline); color: var(--ink-muted);
}
.palette-head input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; color: var(--ink-primary); font-size: 15px; }
.palette-head input::placeholder { color: var(--ink-muted); }
.palette-pills {
  display: flex; align-items: center; gap: 4px; padding: 8px 14px;
  border-bottom: 1px solid var(--border-hairline); overflow-x: auto;
}
.palette-pill {
  height: 28px; padding: 0 10px; border-radius: var(--rad-md); font-size: 12.5px; font-weight: 500;
  color: var(--ink-secondary); white-space: nowrap;
  transition: background-color var(--dur-fast) var(--ease-in-out), color var(--dur-fast) var(--ease-in-out);
}
.palette-pill:hover { background: var(--bg-surface-2); color: var(--ink-primary); }
.palette-pill.active { background: var(--bg-surface-3); color: var(--ink-primary); }
.palette-list { max-height: 360px; overflow-y: auto; padding: 6px; display: flex; flex-direction: column; gap: 2px; }
.palette-item {
  width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 12px; border-radius: var(--rad-md); color: var(--ink-secondary); font-size: 13.5px; text-align: left;
  transition: background-color var(--dur-instant) var(--ease-in-out), color var(--dur-instant) var(--ease-in-out);
}
.palette-item:hover, .palette-item.on { background: var(--bg-surface-2); color: var(--ink-primary); }
.palette-item-l { display: inline-flex; align-items: center; gap: 10px; min-width: 0; flex: 1; }
.palette-item-l span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.palette-item-l svg { color: var(--ink-muted); flex-shrink: 0; }
.palette-item.on .palette-item-l svg { color: var(--ink-primary); }
.palette-item-r { display: inline-flex; align-items: center; gap: 8px; flex-shrink: 0; font-size: 12px; color: var(--ink-muted); }
.palette-foot {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  min-height: 40px; padding: 8px 16px; background: var(--bg-sidebar);
  border-top: 1px solid var(--border-hairline); font-size: 12px; color: var(--ink-muted);
}
.palette-hints { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.palette-hints span { display: inline-flex; align-items: center; gap: 5px; }

/* ---------- QR Share Modal, Drawers, CSS Grid Accordion ---------- */
.qr-wrap { display: flex; flex-direction: column; align-items: center; gap: 12px; text-align: center; }
.qr-box { padding: 14px; background: #ffffff; border-radius: var(--rad-lg); border: 1px solid var(--border-subtle); display: inline-flex; }
.qr-box svg { display: block; width: 196px; height: 196px; }

.drawer-bg {
  position: fixed; inset: 0; background: var(--bg-scrim); backdrop-filter: blur(4px);
  z-index: calc(var(--z-drawer) - 1); opacity: 0; visibility: hidden; pointer-events: none;
  transition: opacity var(--dur-med) var(--ease-out), visibility var(--dur-med);
}
.drawer-bg.open, .drawer-bg[data-open="true"] { opacity: 1; visibility: visible; pointer-events: auto; }
.drawer {
  position: fixed; top: 0; right: 0; bottom: 0; width: min(560px, 100vw);
  background: var(--bg-canvas); border-left: 1px solid var(--border-hairline); z-index: var(--z-drawer);
  display: flex; flex-direction: column; transform: translateX(100%);
  transition: transform 280ms var(--ease-out);
}
.drawer.open, .drawer[data-open="true"] { transform: translateX(0); }
.drawer-head {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 16px 20px; background: var(--bg-canvas); border-bottom: 1px solid var(--border-hairline);
}
.drawer-title { font-family: var(--font-serif); font-size: 20px; font-weight: 500; display: flex; align-items: center; gap: 9px; min-width: 0; }
.drawer-title span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.drawer-title svg { color: var(--ink-secondary); flex-shrink: 0; }
.drawer-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 20px 28px; display: flex; flex-direction: column; gap: 14px; }

.accordion-body {
  display: grid; grid-template-rows: 0fr; opacity: 0;
  transition: grid-template-rows 240ms var(--ease-out), opacity 200ms var(--ease-out);
}
.accordion-body[data-open="true"] { grid-template-rows: 1fr; opacity: 1; }
.accordion-inner { overflow: hidden; }

/* ---------- Shimmer, Pager, Colab Bar, Banners, Empty, Toasts, Cookie Notice ---------- */
.sr-progress { position: absolute; left: 0; right: 0; bottom: 0; height: 2px; overflow: hidden; opacity: 0; transition: opacity var(--dur-fast) var(--ease-in-out); }
.sr-progress.active { opacity: 1; }
.sr-progress::after { content: ""; position: absolute; inset: 0; width: 42%; background: linear-gradient(90deg, transparent, var(--accent-brand), transparent); animation: srSlide 1.05s ease-in-out infinite; }
@keyframes srSlide { 0% { transform: translateX(-110%); } 100% { transform: translateX(260%); } }
.sr-skel { display: flex; flex-direction: column; gap: 10px; }
.sr-skel-card { padding: 14px; border-radius: var(--rad-md); background: var(--bg-surface); border: 1px solid var(--border-hairline); display: flex; flex-direction: column; gap: 10px; }
.sr-skel-bar { height: 11px; border-radius: 99px; background: linear-gradient(90deg, var(--bg-surface-1) 25%, var(--bg-surface-2) 50%, var(--bg-surface-1) 75%); background-size: 200% 100%; animation: skelShimmer 1.3s linear infinite; }
@keyframes skelShimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

.pager { display: flex; align-items: center; justify-content: center; gap: 12px; padding: 12px 16px; border-top: 1px solid var(--border-hairline); }
.pager-btn { width: 32px; height: 32px; border-radius: var(--rad-md); display: inline-flex; align-items: center; justify-content: center; background: var(--bg-surface); border: 1px solid var(--border-subtle); color: var(--ink-primary); transition: background-color var(--dur-fast) var(--ease-in-out); }
.pager-btn:hover:not(:disabled) { background: var(--bg-surface-2); }
.pager-info { font-size: 12.5px; color: var(--ink-muted); font-variant-numeric: tabular-nums; }

.colab-bar { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 12px 16px; margin-bottom: 16px; border-radius: var(--rad-lg); background: var(--bg-surface); border: 1px solid var(--border-hairline); }
.colab-bar-l { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px; color: var(--ink-secondary); }
.colab-bar-r { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

.banner { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; padding: 10px 14px; border-radius: var(--rad-md); margin-bottom: 16px; background: var(--bg-surface); border: 1px solid var(--border-hairline); font-size: 13px; color: var(--ink-secondary); }
.banner.err { border-color: rgba(224, 108, 101, 0.32); background: var(--status-danger-soft); color: var(--ink-primary); }
.banner.info { border-color: var(--border-subtle); }
.b-l { display: flex; align-items: center; gap: 10px; }

.empty { padding: 48px 20px; text-align: center; color: var(--ink-muted); display: flex; flex-direction: column; align-items: center; gap: 8px; }
.empty svg { opacity: 0.45; }
.empty h3 { font-size: 14.5px; font-weight: 500; color: var(--ink-primary); }
.empty p { font-size: 13px; max-width: 44ch; color: var(--ink-secondary); }

.toast-container { position: fixed; right: 18px; bottom: 18px; z-index: var(--z-toast); display: flex; flex-direction: column; gap: 8px; pointer-events: none; }
.toast { pointer-events: auto; display: flex; align-items: center; gap: 9px; max-width: 360px; padding: 10px 14px; border-radius: var(--rad-lg); background: var(--bg-surface); border: 1px solid var(--border-subtle); color: var(--ink-primary); box-shadow: var(--shadow-toast); font-size: 13px; transition: opacity var(--dur-fast) var(--ease-out), transform var(--dur-fast) var(--ease-out); }
.toast.leaving { opacity: 0; transform: translateY(6px); }
.toast.success .toast-icon { color: var(--status-ok); }
.toast.error .toast-icon { color: var(--status-danger); }
.toast.info .toast-icon { color: var(--ink-secondary); }
.toast-close { margin-left: auto; color: var(--ink-muted); display: inline-flex; }
.toast-close:hover { color: var(--ink-primary); }

.cookie-notice {
  position: fixed; left: 0; right: 0; bottom: 0; z-index: var(--z-modal);
  background: var(--bg-surface); border-top: 1px solid var(--border-hairline);
  padding: 12px 24px; display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
  font-size: 13px; color: var(--ink-secondary);
  transition: opacity var(--dur-med) var(--ease-out), transform var(--dur-med) var(--ease-out);
}
.cookie-notice-acts { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
"""
