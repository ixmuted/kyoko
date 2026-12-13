# kyoko/ui_css_components.py — Adaptive panels, cards, badges, search inputs, custom selects,
# floating menus, drawers, command palette, QR modal, toasts, cookie bar, and shimmer loaders.

CSS_COMPONENTS = r"""
/* ---------- Panels, Cards, Badges, Tiles ---------- */
.panel {
  background: var(--bg-surface-0);
  border: 1px solid var(--border-subtle);
  border-radius: var(--radius-lg);
  padding: 20px;
}
.panel.flush { padding: 0; overflow: hidden; }
.panel.danger { border-color: rgba(185, 28, 28, 0.28); }
html.dark .panel.danger { border-color: rgba(248, 113, 113, 0.30); }
.panel-head {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin-bottom: 14px;
}
.panel.flush > .panel-head { padding: 14px 18px; margin: 0; border-bottom: 1px solid var(--border-subtle); }
.panel-title {
  font-size: 15px; font-weight: 600; display: inline-flex; align-items: center; gap: 8px;
  letter-spacing: -0.012em; color: var(--fg);
}
.panel-title svg { color: var(--accent); flex-shrink: 0; }
.panel-sub { font-size: 13px; color: var(--fg-3); margin-top: 3px; }

.badge {
  display: inline-flex; align-items: center; gap: 5px; padding: 3px 9px;
  border-radius: var(--radius-full); font-size: 11.5px; font-weight: 500;
  background: var(--bg-surface-2); border: 1px solid var(--border-subtle); color: var(--fg-2);
  white-space: nowrap; font-variant-numeric: tabular-nums;
}
.badge.acc { background: var(--accent-soft); color: var(--accent); border-color: transparent; }
.badge.success { background: var(--ok-soft); color: var(--ok); border-color: transparent; }
.badge.warn { background: var(--warn-soft); color: var(--warn); border-color: transparent; }
.badge.bad { background: var(--bad-soft); color: var(--bad); border-color: transparent; }
.badge.info { background: var(--info-soft); color: var(--info); border-color: transparent; }

.engine-pill {
  display: inline-flex; align-items: center; gap: 6px; height: 30px; padding: 0 11px;
  border-radius: var(--radius-full); font-size: 12px; font-weight: 500;
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle); color: var(--fg-2);
  white-space: nowrap; transition: border-color .14s ease, background .14s ease, color .14s ease;
}
.engine-pill:hover { border-color: var(--border-medium); color: var(--fg); }
.live-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--ok); display: inline-block; flex-shrink: 0; }
.live-dot.off { background: var(--bad); }
.live-dot.webrtc { background: var(--accent); }
.live-dot.both { background: var(--info); }

.tile, .logo-tile {
  width: 38px; height: 38px; border-radius: var(--radius-md); flex-shrink: 0;
  background: var(--bg-surface-2); border: 1px solid var(--border-subtle); color: var(--accent);
  display: inline-flex; align-items: center; justify-content: center;
}
.tile.sm { width: 32px; height: 32px; border-radius: 8px; }
.tile.lg { width: 48px; height: 48px; border-radius: 12px; }

.chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px;
  border-radius: var(--radius-full); background: var(--bg-surface-2);
  border: 1px solid var(--border-subtle); font-size: 12.5px; color: var(--fg-2); cursor: pointer;
  transition: background .12s ease, border-color .12s ease, color .12s ease;
}
.chip:hover { background: var(--bg-surface-3); color: var(--fg); }
.chip.active { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
.chip .x { display: inline-flex; color: var(--fg-3); margin-left: 2px; }
.chip .x:hover { color: var(--fg); }

.seg-group {
  display: inline-grid; grid-auto-flow: column; grid-auto-columns: 1fr; gap: 3px;
  padding: 3px; background: var(--bg-surface-2); border: 1px solid var(--border-subtle);
  border-radius: 10px;
}
.seg-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  height: 30px; padding: 0 12px; border-radius: 7px; font-size: 12.5px; font-weight: 500;
  color: var(--fg-3); white-space: nowrap;
  transition: background .14s ease, color .14s ease, box-shadow .14s ease;
}
.seg-btn:hover { color: var(--fg); }
.seg-btn.active { background: var(--bg-surface-0); color: var(--fg); box-shadow: var(--shadow-sm); }

.inline-code {
  font-family: var(--font-mono); font-size: 12px; padding: 2px 6px; border-radius: 5px;
  background: var(--bg-surface-2); border: 1px solid var(--border-subtle); color: var(--fg-2);
}
kbd {
  font-family: var(--font-mono); font-size: 11px; padding: 2px 6px; border-radius: 5px;
  background: var(--bg-surface-2); border: 1px solid var(--border-medium); color: var(--fg-2);
}
.hash {
  font-family: var(--font-mono); font-size: 12px; padding: 10px 12px;
  background: var(--bg-surface-1); border: 1px solid var(--border-subtle); border-radius: var(--radius-md);
  overflow-wrap: anywhere; color: var(--fg-2); user-select: all;
}

/* ---------- Search Bars ---------- */
.search {
  display: inline-flex; align-items: center; gap: 8px; height: 36px; padding: 0 11px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: var(--radius-md); color: var(--fg-3); transition: border-color .14s ease;
}
.search.block { display: flex; width: 100%; }
.search:focus-within { border-color: var(--accent); color: var(--fg-2); }
.search input { flex: 1; min-width: 0; border: 0; outline: 0; background: transparent; color: var(--fg); font-size: 13.5px; }
.search .clear { display: none; color: var(--fg-3); padding: 2px; border-radius: 6px; }
.search.has-value .clear { display: inline-flex; }
.search .clear:hover { color: var(--fg); background: var(--hover); }

/* ---------- Custom Select Dropdown (.kdd) ---------- */
.kdd { position: relative; display: inline-block; }
.kdd.block { display: block; width: 100%; }
.kdd-native { position: absolute; opacity: 0; pointer-events: none; width: 1px; height: 1px; }
.kdd-trigger {
  width: 100%; height: 36px; padding: 0 11px; border-radius: var(--radius-md);
  background: var(--bg-surface-0); border: 1px solid var(--border-medium); color: var(--fg);
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  font-size: 13.5px; transition: border-color .12s ease, background .12s ease;
}
.kdd.sm .kdd-trigger { height: 32px; font-size: 12.5px; border-radius: 8px; padding: 0 10px; }
.kdd-trigger:hover:not(:disabled) { border-color: var(--border-strong); }
.kdd.open .kdd-trigger { border-color: var(--accent); }
.kdd-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.kdd-label.ph { color: var(--fg-3); }
.kdd-chev { display: inline-flex; color: var(--fg-3); transition: transform .15s var(--ease); flex-shrink: 0; }
.kdd.open .kdd-chev { transform: rotate(180deg); }
.kdd-pop {
  position: fixed; z-index: var(--z-pop); max-height: 260px; overflow-y: auto; padding: 5px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 11px; box-shadow: var(--shadow-pop);
  opacity: 0; pointer-events: none; transform: translateY(-4px);
  transition: opacity .12s ease, transform .12s var(--ease);
}
.kdd-pop.active { opacity: 1; pointer-events: auto; transform: none; }
.kdd-opt {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8px 10px; border-radius: 7px; font-size: 13px; color: var(--fg-2); cursor: pointer;
}
.kdd-opt:hover, .kdd-opt.kb { background: var(--hover); color: var(--fg); }
.kdd-opt.selected { color: var(--fg); font-weight: 500; }
.kdd-opt .ck { opacity: 0; color: var(--accent); display: inline-flex; }
.kdd-opt.selected .ck { opacity: 1; }

/* ---------- Floating Kebab Menu ---------- */
.menu-pop {
  position: fixed; z-index: var(--z-pop); min-width: 196px; padding: 5px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 11px; box-shadow: var(--shadow-pop);
  opacity: 0; pointer-events: none; transform: translateY(-4px) scale(0.98);
  transition: opacity .12s ease, transform .12s var(--ease);
}
.menu-pop.active { opacity: 1; pointer-events: auto; transform: none; }
.menu-item {
  width: 100%; display: flex; align-items: center; gap: 9px; padding: 8px 10px;
  border-radius: 7px; font-size: 13px; color: var(--fg-2); text-align: left;
  transition: background .1s ease, color .1s ease;
}
.menu-item:hover { background: var(--hover); color: var(--fg); }
.menu-item.danger { color: var(--bad); }
.menu-item.danger:hover { background: var(--bad-soft); }
.menu-sep { height: 1px; background: var(--border-subtle); margin: 4px 6px; }

/* ---------- Adaptive Modals ---------- */
.modal-backdrop {
  position: fixed; inset: 0; z-index: var(--z-modal); padding: 16px;
  background: var(--scrim); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
}
.modal-card {
  width: min(400px, 100%); background: var(--bg-surface-0);
  border: 1px solid var(--border-medium); border-radius: 14px; padding: 20px;
  box-shadow: var(--shadow-lg); display: flex; flex-direction: column; gap: 12px;
}
.modal-card.lg { width: min(560px, 100%); }
.modal-card.flush-head { padding: 0; overflow: hidden; gap: 0; }
.modal-head-bar {
  background: var(--bg-side); border-bottom: 1px solid var(--border-subtle);
  padding: 13px 18px; display: flex; align-items: center; justify-content: space-between; gap: 10px;
  color: var(--fg);
}
.modal-inner { padding: 18px; display: flex; flex-direction: column; gap: 12px; }
.modal-title { font-size: 15.5px; font-weight: 600; letter-spacing: -0.015em; color: var(--fg); }
.modal-text { font-size: 13.5px; color: var(--fg-3); line-height: 1.5; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 4px; }

/* ---------- Command Palette (Ctrl+K) ---------- */
.palette-bg {
  position: fixed; inset: 0; z-index: calc(var(--z-modal) + 10); padding: 12vh 16px 16px;
  background: var(--scrim); backdrop-filter: blur(4px);
  display: flex; align-items: flex-start; justify-content: center;
  opacity: 0; pointer-events: none; transition: opacity .14s ease;
}
.palette-bg.open { opacity: 1; pointer-events: auto; }
.palette-card {
  width: min(540px, 100%); background: var(--bg-surface-0);
  border: 1px solid var(--border-medium); border-radius: 14px; box-shadow: var(--shadow-lg);
  overflow: hidden; transform: translateY(-6px) scale(0.985);
  transition: transform .16s var(--ease);
}
.palette-bg.open .palette-card { transform: none; }
.palette-head {
  display: flex; align-items: center; gap: 10px; padding: 12px 15px;
  border-bottom: 1px solid var(--border-subtle); color: var(--fg-3);
}
.palette-head input {
  flex: 1; min-width: 0; border: 0; outline: 0; background: transparent;
  color: var(--fg); font-size: 14.5px;
}
.palette-list { max-height: 320px; overflow-y: auto; padding: 6px; display: flex; flex-direction: column; gap: 2px; }
.palette-item {
  width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 9px 11px; border-radius: 8px; color: var(--fg-2); font-size: 13.5px; text-align: left;
  transition: background .1s ease, color .1s ease;
}
.palette-item:hover, .palette-item.on { background: var(--hover); color: var(--fg); }
.palette-item-l { display: inline-flex; align-items: center; gap: 10px; min-width: 0; }
.palette-item-l svg { color: var(--fg-3); flex-shrink: 0; }
.palette-item.on .palette-item-l svg { color: var(--accent); }
.palette-foot {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 8px 14px; background: var(--bg-side); border-top: 1px solid var(--border-subtle);
  font-size: 11.5px; color: var(--fg-3);
}

/* ---------- QR Share Modal ---------- */
.qr-wrap { display: flex; flex-direction: column; align-items: center; gap: 12px; text-align: center; }
.qr-box {
  padding: 14px; background: #ffffff; border-radius: 12px; border: 1px solid var(--border-subtle);
  display: inline-flex; align-items: center; justify-content: center;
}
.qr-box svg { display: block; width: 196px; height: 196px; }

/* ---------- Drawers (Adaptive) ---------- */
.drawer-bg {
  position: fixed; inset: 0; background: var(--scrim); z-index: calc(var(--z-drawer) - 1);
  opacity: 0; pointer-events: none; transition: opacity .18s ease;
}
.drawer-bg.open { opacity: 1; pointer-events: auto; }
.drawer {
  position: fixed; top: 0; right: 0; bottom: 0; width: min(520px, 100vw);
  background: var(--bg); border-left: 1px solid var(--border-subtle); z-index: var(--z-drawer);
  display: flex; flex-direction: column; transform: translateX(100%);
  transition: transform .22s var(--ease);
}
.drawer.open { transform: none; }
.drawer-head {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 14px 18px; background: var(--bg-side); border-bottom: 1px solid var(--border-subtle); color: var(--fg);
}
.drawer-title {
  font-family: var(--font-serif); font-size: 19px; font-weight: 400;
  display: flex; align-items: center; gap: 9px; min-width: 0; color: var(--fg);
}
.drawer-title span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.drawer-title svg { color: var(--accent); flex-shrink: 0; }
.drawer-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 18px 24px; display: flex; flex-direction: column; gap: 12px; }

/* ---------- Shimmer Loader & Progress ---------- */
.sr-progress {
  position: absolute; left: 0; right: 0; bottom: 0; height: 2px; overflow: hidden; opacity: 0; transition: opacity .15s ease;
}
.sr-progress.active { opacity: 1; }
.sr-progress::after {
  content: ""; position: absolute; inset: 0; width: 42%;
  background: linear-gradient(90deg, transparent, var(--accent), transparent);
  animation: srSlide 1.05s ease-in-out infinite;
}
@keyframes srSlide { 0% { transform: translateX(-110%); } 100% { transform: translateX(260%); } }
.sr-skel { display: flex; flex-direction: column; gap: 10px; }
.sr-skel-card {
  padding: 14px; border-radius: var(--radius-md);
  background: var(--bg-surface-0); border: 1px solid var(--border-subtle);
  display: flex; flex-direction: column; gap: 10px;
}
.sr-skel-bar {
  height: 12px; border-radius: 99px;
  background: linear-gradient(90deg, var(--bg-surface-1) 25%, var(--bg-surface-2) 50%, var(--bg-surface-1) 75%);
  background-size: 200% 100%; animation: skelShimmer 1.3s linear infinite;
}
@keyframes skelShimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

/* ---------- Compact Pager & Colab Bar ---------- */
.pager {
  display: flex; align-items: center; justify-content: center; gap: 12px;
  padding: 12px 16px; border-top: 1px solid var(--border-subtle);
}
.pager-btn {
  width: 32px; height: 32px; border-radius: 8px;
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium); color: var(--fg);
  transition: background .12s ease;
}
.pager-btn:hover:not(:disabled) { background: var(--bg-surface-2); }
.pager-btn:disabled { opacity: 0.35; cursor: not-allowed; }
.pager-info { font-size: 12.5px; color: var(--fg-3); font-variant-numeric: tabular-nums; }

.colab-bar {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 12px 16px; margin-bottom: 16px; border-radius: var(--radius-lg);
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
}
.colab-bar-l { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px; color: var(--fg-2); }
.colab-bar-r { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

/* ---------- Banners, Empty States, Toasts, Cookie Bar ---------- */
.banner {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  padding: 11px 15px; border-radius: var(--radius-md); margin-bottom: 16px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium); font-size: 13.5px;
}
.banner.err { border-color: rgba(153, 27, 27, 0.35); background: var(--bad-soft); }
.banner.info { border-color: rgba(198, 97, 63, 0.35); background: var(--accent-soft); }
.b-l { display: flex; align-items: center; gap: 10px; }

.empty {
  padding: 40px 20px; text-align: center; color: var(--fg-3);
  display: flex; flex-direction: column; align-items: center; gap: 8px;
}
.empty h3 { font-family: var(--font-serif); font-size: 18px; font-weight: 400; color: var(--fg); }
.empty p { font-size: 13.5px; max-width: 42ch; }

.toast-container {
  position: fixed; right: 18px; bottom: 18px; z-index: var(--z-toast);
  display: flex; flex-direction: column; gap: 8px; pointer-events: none;
}
.toast {
  pointer-events: auto; display: flex; align-items: center; gap: 9px; max-width: 360px;
  padding: 10px 13px; border-radius: 11px; background: var(--bg-surface-0);
  border: 1px solid var(--border-medium); color: var(--fg); box-shadow: var(--shadow-pop);
  font-size: 13px; transition: opacity .16s ease, transform .16s ease;
}
.toast.leaving { opacity: 0; transform: translateY(6px); }
.toast.success .toast-icon { color: var(--ok); }
.toast.error .toast-icon { color: var(--bad); }
.toast.info .toast-icon { color: var(--accent); }
.toast-close { margin-left: auto; color: var(--fg-3); display: inline-flex; }
.toast-close:hover { color: var(--fg); }

.cookie-bar {
  position: fixed; right: 20px; bottom: 20px; z-index: 820;
  width: min(370px, calc(100vw - 28px)); padding: 14px 16px;
  background: var(--bg-surface-0); border: 1px solid var(--border-medium);
  border-radius: 14px; box-shadow: var(--shadow-lg);
  display: flex; flex-direction: column; gap: 10px;
}
.cookie-bar-main { display: flex; align-items: center; gap: 10px; font-size: 13px; color: var(--fg-2); flex: 1; min-width: 220px; }
.cookie-bar-main svg { color: var(--accent); flex-shrink: 0; }
.cookie-bar-acts { display: flex; align-items: center; justify-content: flex-end; gap: 8px; flex-shrink: 0; }
"""
