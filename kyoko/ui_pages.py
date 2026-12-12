# kyoko/ui_pages.py — KYOKO Multi-Page Web UI (Krix-matched design system, all buttons & endpoints live)

import html as _h
import json
from kyoko.assets import KYOKO_LOGO_DATA_URI
from kyoko.config import CONFIG, IN_COLAB
from kyoko.ui_tokens import (
    FONT_LINKS,
    FAVICON_TAG,
    BASE_CSS,
    THEME_INIT_SCRIPT,
    THEME_TOGGLE_SCRIPT,
    render_topbar,
    render_footer,
    render_home_footer,
    render_custom_dropdown,
    icon,
)

PAGES_CSS = """
/* ---------- Krix-matched Home (/) ---------- */
.hm { display: flex; flex-direction: column; gap: 76px; }
.hm-hero { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(0, .9fr); gap: 44px; align-items: center; padding-top: 20px; }
.hm-hero > * { min-width: 0; max-width: 100%; }
.hm-title { margin-top: 0; font-family: var(--font-serif); font-size: clamp(30px, 5vw, 54px); line-height: 1.08; letter-spacing: -0.025em; font-weight: 400; overflow-wrap: break-word; }
.hm-title strong { font-family: var(--font-sans); font-weight: 600; letter-spacing: -0.03em; }
.hm-lead { margin-top: 16px; max-width: 54ch; font-size: 16.5px; line-height: 1.6; color: var(--fg-3); }
.hm-endpoint { display: flex; align-items: center; gap: 10px; margin-top: 22px; width: 100%; max-width: 540px; min-width: 0; padding: 8px 8px 8px 16px; background: var(--surface-0); border: 1px solid var(--border-medium); border-radius: var(--radius-xl); }
.hm-endpoint code { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; font-size: 13.5px; font-family: var(--font-mono); color: var(--fg); }
.hm-cta { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 18px; }
.hm-art { position: relative; }
.hm-art::before { content: ""; position: absolute; inset: 0; background: radial-gradient(60% 60% at 60% 40%, var(--accent-soft), transparent 70%); z-index: 0; pointer-events: none; }
.hm-term { position: relative; z-index: 1; background: #1b1b1a; color: #e8e6dc; border-radius: 20px; overflow: hidden; box-shadow: var(--shadow-lg); border: 1px solid rgba(255,255,255,0.08); }
.hm-term-head { display: flex; align-items: center; gap: 12px; padding: 12px 16px; font: 500 12px var(--font-mono); color: #9c9a92; border-bottom: 1px solid rgba(255,255,255,0.08); }
.hm-dots { display: inline-flex; gap: 6px; }
.hm-dots span { width: 10px; height: 10px; border-radius: 50%; background: #454443; }
.hm-dots span:nth-child(1) { background: #ff5f56; }
.hm-dots span:nth-child(2) { background: #ffbd2e; }
.hm-dots span:nth-child(3) { background: #27c93f; }
.hm-term-body { padding: 20px 20px 24px; min-height: 205px; font: 13px/1.7 var(--font-mono); overflow-wrap: anywhere; }
.hm-dim { color: #8a8880; }
.hm-line { margin-top: 10px; }
.hm-prompt { color: #d97757; margin-right: 10px; }
.hm-cur { display: inline-block; width: 8px; height: 15px; margin-left: 4px; vertical-align: -3px; background: #d97757; animation: hm-blink 1s steps(2) infinite; }
.hm-out { margin-top: 6px; color: #9fd8a8; }
@keyframes hm-blink { 50% { opacity: 0; } }

.hm-stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); border-top: 1px solid var(--border-subtle); border-bottom: 1px solid var(--border-subtle); }
.hm-stat { padding: 24px 20px; border-left: 1px solid var(--border-subtle); }
.hm-stat:first-child { border-left: 0; padding-left: 0; }
.hm-stat-n { font-family: var(--font-serif); font-size: clamp(32px, 4vw, 44px); letter-spacing: -0.02em; line-height: 1; color: var(--fg); }
.hm-stat-l { margin-top: 8px; font-size: 13.5px; color: var(--fg-3); }

.hm-sec-head { max-width: 64ch; margin-bottom: 24px; }
.hm-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--accent); }
.hm-h2 { margin-top: 8px; font-family: var(--font-serif); font-size: clamp(26px, 3.6vw, 38px); font-weight: 400; line-height: 1.15; letter-spacing: -0.02em; }
.hm-sub { margin-top: 10px; font-size: 15.5px; line-height: 1.6; color: var(--fg-3); }

.hm-steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; }
.hm-step { padding: 24px; background: var(--surface-1); border: 1px solid var(--border-subtle); border-radius: 18px; }
.hm-step-n { font-family: var(--font-serif); font-size: 36px; line-height: 1; color: var(--accent); }
.hm-step h3 { margin-top: 16px; font-size: 17px; }
.hm-step p { margin-top: 8px; font-size: 14px; line-height: 1.6; color: var(--fg-3); }

.hm-caps { display: flex; flex-direction: column; gap: 16px; }
.hm-cap { display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr); gap: 32px; align-items: center; padding: 32px; background: var(--surface-1); border: 1px solid var(--border-subtle); border-radius: 22px; }
.hm-cap > * { min-width: 0; }
.hm-cap:nth-child(even) .hm-cap-text { order: 2; }
.hm-cap h3 { margin: 12px 0 0; font-family: var(--font-serif); font-size: clamp(22px, 2.8vw, 30px); font-weight: 400; letter-spacing: -0.015em; }
.hm-cap p { margin: 10px 0 18px; font-size: 15px; line-height: 1.65; color: var(--fg-3); }
.hm-specs { background: var(--surface-0); border: 1px solid var(--border-subtle); border-radius: 16px; overflow: hidden; }
.hm-spec { display: flex; flex-direction: column; gap: 3px; padding: 15px 18px; border-top: 1px solid var(--border-subtle); }
.hm-spec:first-child { border-top: 0; }
.hm-spec span { font-size: 11.5px; letter-spacing: 0.04em; text-transform: uppercase; color: var(--fg-3); }
.hm-spec strong { font-size: 14px; font-weight: 500; }

.hm-secure { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.3fr); gap: 44px; padding: 48px; background: var(--fg); color: var(--bg); border-radius: 26px; }
.hm-secure > * { min-width: 0; }
.hm-secure .hm-h2 { color: var(--bg); }
.hm-secure .hm-sub { color: var(--bg); opacity: 0.72; }
.hm-secure-list { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 26px 30px; align-content: start; }
.hm-secure-list > div { padding-top: 14px; border-top: 1px solid color-mix(in srgb, var(--bg) 22%, transparent); }
.hm-secure-list h3 { font-size: 15.5px; }
.hm-secure-list p { margin-top: 6px; font-size: 13.5px; line-height: 1.6; opacity: 0.74; }

.hm-faq { border-top: 1px solid var(--border-subtle); }
.hm-faq-item { border-bottom: 1px solid var(--border-subtle); }
.hm-faq-item summary { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 18px 0; font-size: 16.5px; font-weight: 500; cursor: pointer; list-style: none; }
.hm-faq-item summary::-webkit-details-marker { display: none; }
.hm-faq-item summary::after { content: "+"; font-size: 22px; color: var(--fg-3); transition: transform .2s ease, color .15s ease; }
.hm-faq-item[open] summary::after { transform: rotate(45deg); color: var(--accent); }
.hm-faq-item p { margin: 0; padding: 0 36px 20px 0; max-width: 70ch; font-size: 14.5px; line-height: 1.65; color: var(--fg-3); }

.hm-final { text-align: center; padding: 56px 24px; background: var(--surface-2); border-radius: 24px; }
.hm-final .hm-sub { margin-left: auto; margin-right: auto; }

/* ---------- Krix-matched Upload (/upload) ---------- */
.upload-grid { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); gap: 18px; align-items: start; }
.drop-zone {
  border: 1.5px dashed var(--border-medium);
  border-radius: 14px;
  padding: 28px 20px;
  text-align: center;
  background: var(--surface-1);
  cursor: pointer;
  transition: border-color 150ms ease, background-color 150ms ease;
}
.drop-zone:hover, .drop-zone.dragover {
  border-color: var(--accent);
  background: var(--accent-soft);
}
.drop-zone-ico {
  width: 52px; height: 52px; border-radius: 14px;
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  color: var(--accent);
  display: inline-flex; align-items: center; justify-content: center;
  margin-bottom: 12px;
}
.drop-zone-ico svg { width: 26px; height: 26px; }
.up-list { list-style: none; display: flex; flex-direction: column; gap: 10px; padding: 0; margin: 0; }
.up-item {
  background: var(--surface-1);
  border: 1px solid var(--border-subtle);
  border-radius: 12px;
  padding: 13px 15px;
  display: flex; flex-direction: column; gap: 8px;
}
.up-item:hover { border-color: var(--border-medium); }
.up-item-top { display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
.up-item-title { font-size: 14px; font-weight: 600; color: var(--fg); overflow-wrap: anywhere; }
.up-item-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 12px; color: var(--fg-3); }

/* ---------- Krix-matched History (/history) ---------- */
.h-toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-bottom: 14px; }
.h-toolbar-l { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; flex: 1; min-width: 240px; }
.h-list { display: flex; flex-direction: column; gap: 10px; }
.h-card {
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  border-radius: 12px; padding: 15px 18px;
  display: flex; align-items: flex-start; justify-content: space-between; gap: 14px;
  transition: border-color 150ms ease;
}
.h-card:hover { border-color: var(--border-medium); }
.h-card.selected { border-color: var(--accent-border); background: color-mix(in srgb, var(--surface-0) 93%, var(--accent)); }
.h-left { display: flex; align-items: flex-start; gap: 11px; min-width: 0; flex: 1; }
.h-title { font-size: 14.5px; font-weight: 600; color: var(--fg); overflow-wrap: anywhere; line-height: 1.38; }
.h-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 6px; font-size: 12px; color: var(--fg-3); }
.h-actions { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }

/* ---------- Krix-matched Settings (/settings) ---------- */
.set-toolbar {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin-bottom: 18px;
}
.set-grid { display: flex; flex-direction: column; gap: 18px; }
.set-section.adv-only { display: none; }
body.set-advanced .set-section.adv-only { display: block; }
.set-row-2 { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; }
.set-row-3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.set-switch-row {
  display: flex; align-items: center; justify-content: space-between; gap: 14px;
  padding: 12px 0; border-top: 1px solid var(--border-subtle);
}
.set-switch-row:first-child { border-top: 0; padding-top: 0; }
.set-switch-row:last-child { padding-bottom: 0; }
.set-switch-info { min-width: 0; flex: 1; }
.set-switch-title { font-size: 14px; font-weight: 500; color: var(--fg); }
.set-switch-desc { font-size: 12.5px; color: var(--fg-3); margin-top: 2px; line-height: 1.45; }
.dirty-pill {
  display: none; align-items: center; gap: 6px;
  padding: 4px 10px; border-radius: 999px;
  background: var(--warn-tint); color: var(--warn);
  font-size: 12px; font-weight: 500;
}
.dirty-pill.show { display: inline-flex; }
.sublist { display: flex; flex-direction: column; gap: 8px; margin-top: 10px; }
.subitem {
  display: flex; align-items: center; justify-content: space-between; gap: 10px;
  padding: 10px 12px; border-radius: 10px;
  background: var(--surface-1); border: 1px solid var(--border-subtle);
  font-size: 13px;
}
.danger-zone {
  border-color: rgba(153, 27, 27, 0.35);
}

/* ---------- Krix-matched Help & Docs (/help) ---------- */
.help-hero {
  display: grid; grid-template-columns: minmax(0, 1.2fr) minmax(0, .8fr);
  gap: 28px; align-items: center; margin-bottom: 28px;
}
.help-hero h1 { font-family: var(--font-serif); font-size: clamp(28px, 4vw, 40px); font-weight: 400; letter-spacing: -0.02em; }
.help-hero p { margin-top: 8px; font-size: 15.5px; color: var(--fg-3); line-height: 1.6; max-width: 56ch; }
.guide-feature {
  display: grid; grid-template-columns: minmax(0, 1.15fr) minmax(0, 1fr);
  gap: 24px 36px; padding: 28px; border-radius: 20px;
  background: var(--tb, var(--surface-1)); border: 1px solid var(--border-subtle);
  margin-bottom: 18px;
  transition: border-color .16s ease, transform .18s ease;
}
.guide-feature:hover { border-color: var(--border-medium); transform: translateY(-2px); }
.guide-feature h3 { margin-top: 14px; font-family: var(--font-serif); font-weight: 400; font-size: clamp(22px, 2.8vw, 30px); line-height: 1.15; }
.guide-feature p { margin-top: 10px; font-size: 15px; line-height: 1.6; color: var(--fg-2); }
.guide-feature ul { list-style: none; display: flex; flex-direction: column; gap: 10px; align-self: center; padding: 0; margin: 0; }
.guide-feature li { display: flex; gap: 10px; align-items: flex-start; padding: 11px 14px; border-radius: 12px; background: var(--surface-0); border: 1px solid var(--border-subtle); font-size: 14px; line-height: 1.45; }
.guide-feature li svg { color: var(--t, var(--accent)); flex-shrink: 0; margin-top: 2px; }
.guide-list { list-style: none; display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); column-gap: 36px; padding: 0; margin: 12px 0 28px; }
.guide-row {
  display: grid; grid-template-columns: auto minmax(0, 1fr) auto; gap: 14px; align-items: start;
  padding: 20px 12px; border-top: 1px solid var(--border-subtle); border-radius: 12px;
  transition: background .14s ease, transform .16s ease;
}
.guide-row:hover { background: var(--hover); transform: translateX(2px); }
.guide-num {
  width: 30px; height: 30px; border-radius: 9px;
  background: var(--tb, var(--surface-2)); color: var(--t, var(--fg));
  display: inline-flex; align-items: center; justify-content: center;
  font-family: var(--font-mono); font-size: 12.5px; font-weight: 600;
}
.guide-row h3 { font-family: var(--font-serif); font-size: 18.5px; font-weight: 500; line-height: 1.25; }
.guide-row p { margin-top: 5px; font-size: 13.5px; line-height: 1.55; color: var(--fg-3); }
.docs-faq { border-top: 1px solid var(--border-subtle); margin-top: 10px; }
.docs-faq details { border-bottom: 1px solid var(--border-subtle); }
.docs-faq summary { display: flex; align-items: center; justify-content: space-between; gap: 14px; padding: 16px 0; font-size: 15.5px; font-weight: 500; cursor: pointer; list-style: none; }
.docs-faq summary::-webkit-details-marker { display: none; }
.docs-faq summary::after { content: "+"; font-size: 20px; color: var(--fg-3); }
.docs-faq details[open] summary::after { content: "×"; color: var(--accent); }
.docs-faq p { margin: 0; padding: 0 28px 18px 0; font-size: 14px; line-height: 1.62; color: var(--fg-3); }
.doc-pager { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 14px; margin-top: 28px; }
.doc-pager-card {
  display: flex; align-items: center; justify-content: space-between; gap: 12px;
  padding: 16px 18px; border-radius: 14px;
  background: var(--surface-0); border: 1px solid var(--border-subtle);
  transition: border-color .15s ease, transform .15s ease;
}
.doc-pager-card:hover { border-color: var(--border-medium); transform: translateY(-1px); }
.doc-pager-card span { font-size: 12px; color: var(--fg-3); display: block; }
.doc-pager-card strong { font-size: 14.5px; font-weight: 600; color: var(--fg); }

@media (max-width: 900px) {
  .hm { gap: 52px; }
  .hm-hero, .hm-cap, .hm-secure, .hm-steps, .upload-grid, .help-hero, .guide-feature, .guide-list, .set-row-2, .set-row-3, .doc-pager {
    grid-template-columns: minmax(0, 1fr);
  }
  .hm-cap:nth-child(even) .hm-cap-text { order: 0; }
  .hm-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .hm-stat:nth-child(3) { border-left: 0; padding-left: 0; }
  .hm-stat:nth-child(n+3) { border-top: 1px solid var(--border-subtle); }
  .hm-secure { padding: 28px 22px; }
  .hm-secure-list { grid-template-columns: minmax(0, 1fr); }
}
"""


def _shell(title, active, body_html, extra_script="", default_theme="dark", time_format="12h"):
    return f"""<!doctype html>
<html lang="en" data-theme="{_h.escape(str(default_theme or 'dark'))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{_h.escape(title)} — KYOKO</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}{PAGES_CSS}</style>
<script>{THEME_INIT_SCRIPT}</script>
</head>
<body id="top">
{render_topbar(active=active, standalone=True)}
<main class="page">
{body_html}
</main>
{render_footer(standalone=True)}
<div class="toast" id="toast"></div>
<script>
{THEME_TOGGLE_SCRIPT}
window.KYOKO_TIME_FORMAT = {json.dumps(str(time_format or '12h'))};
function esc(s) {{
  return String(s == null ? '' : s).replace(/[&<>"']/g, function(c) {{
    return ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}})[c];
  }});
}}
function fmtBytes(n) {{
  n = Number(n || 0);
  var u = ['B', 'KB', 'MB', 'GB', 'TB'];
  var i = 0;
  while (n >= 1024 && i < u.length - 1) {{ n /= 1024; i++; }}
  return n.toFixed(i === 0 ? 0 : (n < 10 ? 2 : 1)) + ' ' + u[i];
}}
function toast(msg, isErr) {{
  var el = document.getElementById('toast');
  if (!el) return;
  el.innerHTML = (isErr ? {json.dumps(icon("alert", "ico-sm"))} : {json.dumps(icon("check", "ico-sm"))}) + '<span>' + esc(msg) + '</span>';
  el.classList.toggle('err', !!isErr);
  el.classList.add('show');
  clearTimeout(window._tt);
  window._tt = setTimeout(function() {{ el.classList.remove('show'); }}, 3200);
}}
function toggleKebab(btn, e) {{
  if (e) e.stopPropagation();
  var wrap = btn ? btn.closest('.kebab-wrap') : null;
  var menu = wrap ? wrap.querySelector('.kebab-menu') : null;
  if (!menu) return;
  var wasOpen = menu.classList.contains('open');
  if (window.closeAllPopovers) window.closeAllPopovers(null);
  if (!wasOpen) menu.classList.add('open');
}}
{extra_script}
</script>
</body>
</html>"""


def render_home_page(manager, port, token):
    s = manager.settings or {}
    theme = s.get("theme", "dark")
    tf = s.get("time_format", "12h")
    endpoint = f"http://127.0.0.1:{int(port)}/dashboard"
    dl_dir = str(s.get("download_dir") or CONFIG.get("DOWNLOAD_DIR") or "~/Downloads")
    max_par = int(s.get("max_parallel", 4))
    bt_port = int(s.get("bt_port", 6881))

    features = [
        ("Runtime", "Transfers engineered for speed and control",
         "Queue magnet URIs, info-hashes, or .torrent files with sequential piece streaming, custom speed limits, and per-file selection.",
         [("Transport", "BitTorrent · DHT · PEX · LPD · WebTorrent"), ("Piece control", "Sequential & first/last piece priority"), ("Inspector", "Live file picker, trackers & SHA-512 scan")],
         ("Open Dashboard", "/dashboard")),
        ("Publishing", "Package and seed your own torrents",
         "Drop files or browse local directories to generate standard .torrent files and Magnet URIs with custom piece sizes and trackers.",
         [("Input", "Browser file upload or local path"), ("Piece sizes", "Auto, 256 KB up to 16 MB"), ("Seeding", "Instant local seeding & history archive")],
         ("Open Upload Studio", "/upload")),
        ("Security", "Strict loopback binding and malware checks",
         "Protected by an HttpOnly SameSite=Strict session cookie, strict origin checks, extension filtering, and encrypted vault backups.",
         [("Binding", f"127.0.0.1:{int(port)} loopback"), ("Integrity", "SHA-512 + RSA-2048 signatures"), ("Backups", "E2EE encrypted vault export")],
         ("Configure Settings", "/settings")),
    ]

    caps_html = []
    for idx, (tag, h3, desc, specs, cta) in enumerate(features):
        specs_html = "".join(f'<div class="hm-spec"><span>{_h.escape(k)}</span><strong>{_h.escape(v)}</strong></div>' for k, v in specs)
        caps_html.append(f"""
        <div class="hm-cap">
          <div class="hm-cap-text">
            <span class="docs-pill" data-tint="clay">{_h.escape(tag)}</span>
            <h3>{_h.escape(h3)}</h3>
            <p>{_h.escape(desc)}</p>
            <a href="{cta[1]}" class="btn primary sm"><span>{_h.escape(cta[0])}</span>{icon("chevron_right", "ico-sm")}</a>
          </div>
          <div class="hm-specs">{specs_html}</div>
        </div>""")

    body = f"""
  <div class="hm">
    <section class="hm-hero">
      <div class="hm-hero-text">
        <h1 class="hm-title"><strong>One workspace for your torrents.</strong> Fast transfers, creation, and control on your own machine.</h1>
        <p class="hm-lead">KYOKO gives you a clean web dashboard to queue magnets, inspect files, search indexes with regex, and publish new torrents without background bloat.</p>
        <div class="hm-endpoint">
          <code id="homeEndpointValue">{_h.escape(endpoint)}</code>
          <button type="button" class="btn primary sm" onclick="copyEndpoint(this)">{icon("copy", "ico-sm")}<span>Copy</span></button>
        </div>
        <div class="hm-cta">
          <a href="/dashboard" class="btn primary">{icon("activity", "ico-sm")}<span>Open Dashboard</span></a>
          <a href="/upload" class="btn">{icon("upload_cloud", "ico-sm")}<span>Upload &amp; Create</span></a>
          <a href="/help" class="btn ghost">{icon("help", "ico-sm")}<span>Setup guide</span></a>
        </div>
      </div>
      <div class="hm-art" aria-label="Live engine preview">
        <div class="hm-term">
          <div class="hm-term-head"><span class="hm-dots"><span></span><span></span><span></span></span><span>kyoko-engine · live</span></div>
          <div class="hm-term-body">
            <div class="hm-dim">$ kyoko status --port {int(port)}</div>
            <div class="hm-dim" id="hm-term-dir">dir: {_h.escape(dl_dir)}</div>
            <div class="hm-line"><span class="hm-prompt">$</span><span id="hm-term-cmd">poll /api/poll</span><span class="hm-cur" aria-hidden="true"></span></div>
            <div id="hm-term-out" class="hm-out">✓ Engine online · 0 active · DL 0 B/s · UL 0 B/s</div>
          </div>
        </div>
      </div>
    </section>

    <section class="hm-stats" aria-label="Workspace telemetry">
      <div class="hm-stat"><div class="hm-stat-n" id="hm-st-act">0</div><div class="hm-stat-l">Active transfers right now</div></div>
      <div class="hm-stat"><div class="hm-stat-n" id="hm-st-dl">0 B/s</div><div class="hm-stat-l">Live download throughput</div></div>
      <div class="hm-stat"><div class="hm-stat-n">{max_par}</div><div class="hm-stat-l">Max parallel transfers</div></div>
      <div class="hm-stat"><div class="hm-stat-n">{bt_port}</div><div class="hm-stat-l">BitTorrent listen port</div></div>
    </section>

    <section>
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Workflow</div>
        <h2 class="hm-h2">From magnet link to verified files in three steps</h2>
      </div>
      <div class="hm-steps">
        <div class="hm-step">
          <div class="hm-step-n">01</div>
          <h3>Queue or Search</h3>
          <p>Paste magnet URIs, drop .torrent files on the Dashboard, or search indexes with always-on regex and seeder filters.</p>
        </div>
        <div class="hm-step">
          <div class="hm-step-n">02</div>
          <h3>Inspect &amp; Prioritize</h3>
          <p>Select individual files inside multi-file torrents, inspect trackers, and stream pieces sequentially.</p>
        </div>
        <div class="hm-step">
          <div class="hm-step-n">03</div>
          <h3>Scan &amp; Archive</h3>
          <p>Run SHA-512 malware scans, package multi-file downloads as ZIPs, or review your complete transfer history.</p>
        </div>
      </div>
    </section>

    <section>
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Capabilities</div>
        <h2 class="hm-h2">Everything built into one local server</h2>
        <p class="hm-sub">No external accounts, no telemetry beacons, and no browser popups.</p>
      </div>
      <div class="hm-caps">{"".join(caps_html)}</div>
    </section>

    <section class="hm-secure">
      <div>
        <div class="hm-eyebrow" style="color:var(--accent)">Security</div>
        <h2 class="hm-h2">Private by architecture</h2>
        <p class="hm-sub">Designed to run strictly on your own machine or isolated notebook runtime.</p>
      </div>
      <div class="hm-secure-list">
        <div><h3>Loopback-only server</h3><p>Binds to 127.0.0.1 by default with SameSite=Strict session cookies and API token verification.</p></div>
        <div><h3>Malware &amp; path guard</h3><p>Blocks dangerous executable extensions and prevents directory traversal across every upload and extract path.</p></div>
        <div><h3>Optional Tor / SOCKS5</h3><p>Route tracker and peer traffic through a SOCKS5 proxy with kill-switch protection in Settings.</p></div>
        <div><h3>Encrypted vault backups</h3><p>Export or restore settings, custom search sources, and RSS feeds in an encrypted E2EE JSON bundle.</p></div>
      </div>
    </section>

    <section>
      <div class="hm-sec-head">
        <div class="hm-eyebrow">Questions</div>
        <h2 class="hm-h2">Common questions</h2>
      </div>
      <div class="hm-faq">
        <details class="hm-faq-item">
          <summary>How does regex search work across KYOKO?</summary>
          <p>Regex matching is always enabled in Queue, Upload, History, Settings, and Torrent Search. If you type special characters like <code>*</code> or <code>[</code>, KYOKO automatically falls back to safe literal matching so searching never errors out.</p>
        </details>
        <details class="hm-faq-item">
          <summary>Where are downloaded files stored?</summary>
          <p>Files are saved to your configured Download Folder (currently <code>{_h.escape(dl_dir)}</code>). You can change it anytime from <a href="/settings">Settings</a>.</p>
        </details>
        <details class="hm-faq-item">
          <summary>Can I start new torrents paused or sequential by default?</summary>
          <p>Yes. Enable <strong>Sequential piece download by default</strong> or <strong>Start paused by default</strong> in <a href="/settings">Settings</a>.</p>
        </details>
      </div>
    </section>

    <section class="hm-final">
      <h2 class="hm-h2">Ready to manage your transfers?</h2>
      <p class="hm-sub">Jump into the live queue, create a torrent, or tune your engine settings.</p>
      <div class="hm-cta" style="justify-content:center; margin-top:22px;">
        <a href="/dashboard" class="btn primary">{icon("activity", "ico-sm")}<span>Open Dashboard</span></a>
        <a href="/settings" class="btn">{icon("settings", "ico-sm")}<span>Settings</span></a>
      </div>
    </section>
  </div>"""

    script = f"""
const API_TOKEN = {json.dumps(str(token))};
function copyEndpoint(btn) {{
  var txt = document.getElementById('homeEndpointValue')?.textContent || '';
  if (!txt) return;
  navigator.clipboard?.writeText(txt).then(function() {{
    toast('Endpoint copied');
  }}).catch(function() {{
    toast('Copy failed', true);
  }});
}}
async function pollHome() {{
  try {{
    const res = await fetch('/api/poll', {{
      method: 'POST', credentials: 'same-origin',
      headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
      body: '{{}}'
    }});
    const st = await res.json();
    if (!st || !Array.isArray(st.jobs)) return;
    const act = st.jobs.filter(j => ['downloading','metadata','seeding','queued','checking'].includes(j.status)).length;
    const elAct = document.getElementById('hm-st-act');
    const elDl = document.getElementById('hm-st-dl');
    const elOut = document.getElementById('hm-term-out');
    if (elAct) elAct.textContent = String(act);
    if (elDl) elDl.textContent = fmtBytes(st.agg_dl || 0) + '/s';
    if (elOut) elOut.textContent = '✓ Engine online · ' + act + ' active · DL ' + fmtBytes(st.agg_dl || 0) + '/s · UL ' + fmtBytes(st.agg_ul || 0) + '/s';
  }} catch (e) {{}}
}}
pollHome();
setInterval(pollHome, 3500);
"""
    return f"""<!doctype html>
<html lang="en" data-theme="{_h.escape(str(theme))}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KYOKO — BitTorrent Workspace</title>
{FAVICON_TAG}
{FONT_LINKS}
<style>{BASE_CSS}{PAGES_CSS}</style>
<script>{THEME_INIT_SCRIPT}</script>
</head>
<body id="top">
{render_topbar(active="home", standalone=True)}
<main class="page">{body}</main>
{render_home_footer()}
<div class="toast" id="toast"></div>
<script>
{THEME_TOGGLE_SCRIPT}
window.KYOKO_TIME_FORMAT = {json.dumps(str(tf))};
function esc(s){{return String(s==null?'':s).replace(/[&<>"']/g,c=>({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c]));}}
function fmtBytes(n){{n=Number(n||0);var u=['B','KB','MB','GB','TB'],i=0;while(n>=1024&&i<u.length-1){{n/=1024;i++;}}return n.toFixed(i===0?0:(n<10?2:1))+' '+u[i];}}
function toast(msg,isErr){{var el=document.getElementById('toast');if(!el)return;el.innerHTML=(isErr?{json.dumps(icon("alert","ico-sm"))}:{json.dumps(icon("check","ico-sm"))})+'<span>'+esc(msg)+'</span>';el.classList.toggle('err',!!isErr);el.classList.add('show');clearTimeout(window._tt);window._tt=setTimeout(()=>el.classList.remove('show'),3000);}}
{script}
</script>
</body>
</html>"""


def render_upload_page(manager, port, token):
    s = manager.settings or {}
    theme = s.get("theme", "dark")
    tf = s.get("time_format", "12h")
    dl_dir = str(s.get("download_dir") or CONFIG.get("DOWNLOAD_DIR") or "~/Downloads")

    piece_dd = render_custom_dropdown(
        "up-piece",
        [
            ("0", "Auto (Recommended)"),
            ("262144", "256 KB"),
            ("524288", "512 KB"),
            ("1048576", "1 MB"),
            ("2097152", "2 MB"),
            ("4194304", "4 MB"),
            ("8388608", "8 MB"),
            ("16777216", "16 MB"),
        ],
        selected_value="0",
        aria_label="Piece length",
    )

    body = f"""
  <div class="page-head">
    <div>
      <h1 class="page-title">Upload &amp; Create Torrent</h1>
      <p class="page-sub">Package local files or directories into standard .torrent files and Magnet URIs, or seed immediately.</p>
    </div>
    <div class="page-actions">
      <a href="/dashboard" class="btn primary">{icon("activity", "ico-sm")}<span>Dashboard</span></a>
    </div>
  </div>

  <div class="stats" style="margin-bottom:18px;">
    <div class="stat">
      <div class="stat-label">Workspace Folder</div>
      <div class="stat-value sm"><code class="mono" style="font-size:13px">{_h.escape(dl_dir)}</code></div>
      <div class="muted" style="font-size:12px;margin-top:4px;">Active download root</div>
    </div>
    <div class="stat">
      <div class="stat-label">Saved Torrents</div>
      <div class="stat-value sm" id="up-stat-count">0 torrents</div>
      <div class="muted" style="font-size:12px;margin-top:4px;">Published in this workspace</div>
    </div>
    <div class="stat">
      <div class="stat-label">Piece Strategy</div>
      <div class="stat-value sm">Auto / Custom</div>
      <div class="muted" style="font-size:12px;margin-top:4px;">256 KB up to 16 MB</div>
    </div>
    <div class="stat">
      <div class="stat-label">Integrity</div>
      <div class="stat-value sm">SHA-1 + SHA-512</div>
      <div class="muted" style="font-size:12px;margin-top:4px;">Verified before seeding</div>
    </div>
  </div>

  <div class="upload-grid">
    <section class="panel" style="margin:0;">
      <div class="panel-head">
        <h2 class="panel-title">{icon("file_plus", "ico")}<span>Create &amp; Publish Torrent</span></h2>
      </div>

      <div class="drop-zone" id="up-drop" tabindex="0" role="button" aria-label="Drop files to create torrent" onclick="document.getElementById('up-file').click()">
        <div class="drop-zone-ico">{icon("upload_cloud", "ico-lg")}</div>
        <div style="font-weight:600;color:var(--fg);">Drag and drop files here, or click to browse</div>
        <div id="up-file-label" class="muted" style="font-size:12.5px;margin-top:6px;">Select one or more files from your device</div>
        <button type="button" class="btn sm" style="margin-top:14px;" onclick="event.stopPropagation();document.getElementById('up-file').click()">{icon("file_plus", "ico-sm")}<span>Choose Files</span></button>
      </div>
      <input type="file" id="up-file" multiple class="hidden">

      <div class="field" style="margin-top:16px;">
        <label for="up-path">Or select a local file / folder path on this machine</label>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="up-path" class="input mono" type="text" placeholder="/path/to/file_or_folder" style="flex:1;min-width:180px;">
          <button type="button" class="btn" onclick="openUpBrowser()">{icon("folder_open", "ico-sm")}<span>Browse</span></button>
        </div>
      </div>

      <div class="set-row-2" style="margin-top:12px;">
        <div class="field">
          <label for="up-name">Torrent Name (optional)</label>
          <input id="up-name" class="input" type="text" placeholder="Auto-detected from files">
        </div>
        <div class="field">
          <label>Piece Size</label>
          {piece_dd}
        </div>
      </div>

      <div class="field" style="margin-top:12px;">
        <label for="up-trackers">Tracker URLs (one per line, optional)</label>
        <textarea id="up-trackers" class="textarea mono" rows="3" placeholder="udp://tracker.opentrackr.org:1337/announce"></textarea>
      </div>

      <div class="field" style="margin-top:12px;">
        <label for="up-comment">Comment (optional)</label>
        <input id="up-comment" class="input" type="text" placeholder="Created with KYOKO">
      </div>

      <div style="display:flex;flex-direction:column;gap:8px;margin-top:14px;padding-top:14px;border-top:1px solid var(--border-subtle);">
        <label class="switch"><input type="checkbox" id="up-private"><span class="switch-track"></span><span>Private torrent (disable DHT / PEX)</span></label>
        <label class="switch"><input type="checkbox" id="up-seed" checked><span class="switch-track"></span><span>Start seeding immediately after creation</span></label>
      </div>

      <div style="display:flex;align-items:center;gap:10px;margin-top:16px;">
        <button type="button" class="btn primary" onclick="createTorrentSubmit()">{icon("upload_cloud", "ico-sm")}<span>Create Torrent</span></button>
        <span id="up-loading" class="muted hidden" style="font-size:12.5px;">Building torrent...</span>
      </div>

      <div id="up-result-card" class="hidden" style="margin-top:16px;padding:14px;border-radius:12px;background:var(--surface-1);border:1px solid var(--border-medium);">
        <div style="font-weight:600;margin-bottom:8px;">Torrent Created</div>
        <textarea id="up-output" class="textarea mono" rows="3" readonly></textarea>
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:10px;">
          <button type="button" class="btn sm primary" onclick="copyUpMagnet()">{icon("copy", "ico-sm")}<span>Copy Magnet URI</span></button>
          <a id="up-dl-torrent" class="btn sm hidden" href="#" download>{icon("download", "ico-sm")}<span>Download .torrent</span></a>
        </div>
      </div>
    </section>

    <section class="panel" style="margin:0;">
      <div class="panel-head">
        <div style="display:flex;align-items:center;gap:8px;">
          <h2 class="panel-title">{icon("files", "ico")}<span>Published Torrents</span></h2>
          <span class="pill" id="up-total-badge">0</span>
        </div>
      </div>

      <div class="search-field" style="margin-bottom:12px;">
        {icon("search", "ico s-ico")}
        <input id="up-search" class="input" type="search" placeholder="Filter published torrents (regex active)..." aria-label="Search uploads" oninput="onUpSearch()">
      </div>

      <div id="up-bulk-bar" class="hidden" style="display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;padding:9px 12px;border-radius:10px;background:var(--accent-soft);border:1px solid var(--accent-border);margin-bottom:10px;">
        <span id="up-bulk-cnt" style="font-size:12.5px;font-weight:500;">0 selected</span>
        <div style="display:flex;gap:6px;">
          <button type="button" class="btn sm" onclick="bulkZipUploads()">{icon("archive", "ico-sm")}<span>Zip &amp; Save</span></button>
          <button type="button" class="btn sm danger" onclick="bulkDeleteUploads()">{icon("trash", "ico-sm")}<span>Delete</span></button>
        </div>
      </div>

      <ul id="up-saved-list" class="up-list"></ul>
      <div id="up-pager" class="pagination hidden">
        <span id="up-page-info"></span>
        <div class="page-btns">
          <button type="button" class="btn sm" id="up-prev" onclick="loadUploads(upPage-1)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
          <button type="button" class="btn sm" id="up-next" onclick="loadUploads(upPage+1)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
        </div>
      </div>
    </section>
  </div>

  <!-- Local Folder Browser Modal -->
  <div class="modal-backdrop" id="up-modal" onclick="if(event.target===this) closeUpBrowser()">
    <div class="modal-box">
      <div class="modal-head">
        <h3 class="modal-title">{icon("folder_open", "ico")}<span>Select File or Folder</span></h3>
        <button type="button" class="icon-btn sm" onclick="closeUpBrowser()" aria-label="Close">{icon("x", "ico-sm")}</button>
      </div>
      <div class="modal-body">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
          <code id="up-cur" class="mono" style="font-size:12px;overflow-wrap:anywhere;">/</code>
          <button type="button" class="btn sm" id="up-up-btn" onclick="upBrowseParent()">Up</button>
        </div>
        <div id="up-dir-list" style="display:flex;flex-direction:column;gap:6px;max-height:320px;overflow-y:auto;"></div>
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" onclick="closeUpBrowser()">Cancel</button>
        <button type="button" class="btn primary" onclick="selectCurrentUpDir()">Use Current Folder</button>
      </div>
    </div>
  </div>
"""

    script = f"""
const API_TOKEN = {json.dumps(str(token))};
let upFiles = [];
let upPage = 1;
let upDeb = null;
let upSelected = new Set();
let upBrowsePath = '';
let upParentPath = '';

async function api(endpoint, payload) {{
  const res = await fetch('/' + (endpoint.startsWith('api/') ? endpoint : 'api/' + endpoint), {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(payload || {{}})
  }});
  return await res.json().catch(() => ({{ ok: false, error: 'HTTP ' + res.status }}));
}}

function setSelectedFiles(flist) {{
  upFiles = Array.from(flist || []);
  const lbl = document.getElementById('up-file-label');
  if (!upFiles.length) lbl.textContent = 'Select one or more files from your device';
  else if (upFiles.length === 1) lbl.textContent = upFiles[0].name + ' (' + fmtBytes(upFiles[0].size) + ')';
  else lbl.textContent = upFiles.length + ' files selected';
}}

const drop = document.getElementById('up-drop');
drop.addEventListener('dragover', e => {{ e.preventDefault(); drop.classList.add('dragover'); }});
drop.addEventListener('dragleave', () => drop.classList.remove('dragover'));
drop.addEventListener('drop', e => {{ e.preventDefault(); drop.classList.remove('dragover'); setSelectedFiles(e.dataTransfer.files); }});
document.getElementById('up-file').addEventListener('change', e => setSelectedFiles(e.target.files));

async function createTorrentSubmit() {{
  const path = document.getElementById('up-path').value.trim();
  if (!path && !upFiles.length) {{ toast('Choose files or specify a local path first', true); return; }}
  const load = document.getElementById('up-loading');
  load.classList.remove('hidden');
  try {{
    const encoded = [];
    for (const f of upFiles) {{
      const b64 = await new Promise(resolve => {{
        const r = new FileReader();
        r.onload = () => resolve(String(r.result || '').split(',')[1] || '');
        r.readAsDataURL(f);
      }});
      encoded.push({{ name: f.name, content_b64: b64 }});
    }}
    const res = await api('action', {{
      action: 'create_torrent',
      path,
      files: encoded,
      name: document.getElementById('up-name').value.trim(),
      trackers: document.getElementById('up-trackers').value,
      comment: document.getElementById('up-comment').value.trim(),
      piece_length: Number(document.getElementById('up-piece').value || 0),
      private: document.getElementById('up-private').checked,
      auto_seed: document.getElementById('up-seed').checked
    }});
    if (!res.ok) {{ toast(res.error || 'Creation failed', true); return; }}
    document.getElementById('up-result-card').classList.remove('hidden');
    document.getElementById('up-output').value = res.magnet || '';
    const dl = document.getElementById('up-dl-torrent');
    if (res.torrent_path) {{
      dl.href = '/download?path=' + encodeURIComponent(res.torrent_path) + '&token=' + encodeURIComponent(API_TOKEN);
      dl.classList.remove('hidden');
    }} else dl.classList.add('hidden');
    toast('Torrent created' + (res.seeding_queued ? ' and seeding' : ''));
    upFiles = [];
    setSelectedFiles([]);
    loadUploads(1);
  }} finally {{
    load.classList.add('hidden');
  }}
}}

function copyUpMagnet() {{
  const v = document.getElementById('up-output').value;
  if (!v) return;
  navigator.clipboard?.writeText(v).then(() => toast('Magnet URI copied')).catch(() => toast('Copy failed', true));
}}

function onUpSearch() {{
  clearTimeout(upDeb);
  upDeb = setTimeout(() => loadUploads(1), 180);
}}

function updateUpBulkBar() {{
  const bar = document.getElementById('up-bulk-bar');
  bar.classList.toggle('hidden', upSelected.size === 0);
  document.getElementById('up-bulk-cnt').textContent = upSelected.size + ' selected';
}}

function toggleUpSel(id, checked) {{
  if (checked) upSelected.add(id); else upSelected.delete(id);
  updateUpBulkBar();
}}

async function loadUploads(page) {{
  upPage = Math.max(1, page || 1);
  const q = (document.getElementById('up-search').value || '').trim();
  const res = await api('action', {{ action: 'get_uploads', query: q, page: upPage, page_size: 10, regex: true }});
  const items = res.items || [];
  const total = res.total || 0;
  const totalPages = res.total_pages || 1;
  document.getElementById('up-total-badge').textContent = String(total);
  document.getElementById('up-stat-count').textContent = total + ' torrent' + (total === 1 ? '' : 's');

  const ul = document.getElementById('up-saved-list');
  if (!items.length) {{
    ul.innerHTML = '<li class="up-item"><div class="muted" style="text-align:center;padding:18px 0;">No published torrents found.</div></li>';
  }} else {{
    ul.innerHTML = items.map(it => {{
      const sel = upSelected.has(it.id);
      return `<li class="up-item">
        <div class="up-item-top">
          <label style="display:flex;align-items:flex-start;gap:9px;min-width:0;flex:1;cursor:pointer;">
            <input type="checkbox" ${{sel ? 'checked' : ''}} onchange="toggleUpSel('${{esc(it.id)}}', this.checked)" style="margin-top:3px;">
            <span class="up-item-title">${{esc(it.name || 'Torrent')}}</span>
          </label>
          <div style="display:flex;gap:6px;flex-shrink:0;">
            <button type="button" class="btn sm" onclick="copyText(${{JSON.stringify(it.magnet || '')}})">${{icon_copy()}}<span>Magnet</span></button>
            <button type="button" class="btn sm danger" onclick="deleteOneUpload('${{esc(it.id)}}')">${{icon_trash()}}</button>
          </div>
        </div>
        <div class="up-item-meta mono">
          <span>${{fmtBytes(it.size || 0)}}</span>
          <span>&middot;</span>
          <span>${{window.kyokoFmtTime(it.created_at)}}</span>
        </div>
      </li>`;
    }}).join('');
  }}

  const pager = document.getElementById('up-pager');
  if (totalPages > 1) {{
    pager.classList.remove('hidden');
    document.getElementById('up-page-info').textContent = 'Page ' + upPage + ' of ' + totalPages;
    document.getElementById('up-prev').disabled = upPage <= 1;
    document.getElementById('up-next').disabled = upPage >= totalPages;
  }} else pager.classList.add('hidden');
}}

function icon_copy() {{ return {json.dumps(icon("copy", "ico-sm"))}; }}
function icon_trash() {{ return {json.dumps(icon("trash", "ico-sm"))}; }}
function copyText(t) {{
  if (!t) return;
  navigator.clipboard?.writeText(t).then(() => toast('Magnet URI copied')).catch(() => toast('Copy failed', true));
}}

async function deleteOneUpload(id) {{
  const res = await api('action', {{ action: 'delete_upload', upload_id: id, delete_file: true }});
  if (res.ok) {{ upSelected.delete(id); updateUpBulkBar(); loadUploads(upPage); toast('Deleted upload'); }}
  else toast(res.error || 'Delete failed', true);
}}

async function bulkDeleteUploads() {{
  if (!upSelected.size) return;
  const res = await api('action', {{ action: 'bulk_delete_uploads', upload_ids: Array.from(upSelected), delete_files: true }});
  if (res.ok) {{ upSelected.clear(); updateUpBulkBar(); loadUploads(1); toast('Deleted selected uploads'); }}
  else toast(res.error || 'Delete failed', true);
}}

async function bulkZipUploads() {{
  if (!upSelected.size) return;
  const items = Array.from(upSelected);
  const res = await api('action', {{ action: 'zip_items', paths: [], job_ids: [], archive_name: 'kyoko_uploads.zip' }});
  toast(res.error || 'Select files on Dashboard to zip transfer payloads', !res.ok);
}}

async function openUpBrowser() {{
  document.getElementById('up-modal').classList.add('open');
  await browseUpDir(upBrowsePath || '');
}}
function closeUpBrowser() {{ document.getElementById('up-modal').classList.remove('open'); }}
async function browseUpDir(p) {{
  const res = await api('action', {{ action: 'browse_dir', path: p, include_files: true }});
  if (!res.ok) {{ toast(res.error || 'Browse failed', true); return; }}
  upBrowsePath = res.current || '';
  upParentPath = res.parent || '';
  document.getElementById('up-cur').textContent = upBrowsePath;
  document.getElementById('up-up-btn').disabled = !upParentPath || upParentPath === upBrowsePath;
  const list = document.getElementById('up-dir-list');
  const entries = (res.dirs || []).map(d => ({{ name: d.name, path: d.path, isDir: true }}))
    .concat((res.files || []).map(f => ({{ name: f.name, path: f.path, isDir: false }})));
  list.innerHTML = entries.map(en => `<button type="button" class="btn" style="justify-content:flex-start;" onclick="${{en.isDir ? 'browseUpDir' : 'pickUpFile'}}(${{JSON.stringify(en.path)}})"><span>${{en.isDir ? '📁' : '📄'}} ${{esc(en.name)}}</span></button>`).join('') || '<div class="muted">Empty folder</div>';
}}
function upBrowseParent() {{ if (upParentPath) browseUpDir(upParentPath); }}
function pickUpFile(p) {{ document.getElementById('up-path').value = p; closeUpBrowser(); }}
function selectCurrentUpDir() {{ document.getElementById('up-path').value = upBrowsePath; closeUpBrowser(); }}

loadUploads(1);
"""
    return _shell("Upload", "upload", body, script, default_theme=theme, time_format=tf)


def render_history_page(port, token, default_theme="dark", time_format="12h"):
    cats = CONFIG.get("CATEGORIES") or [
        "Default", "Movies", "TV", "Anime", "Music", "Games", "Software", "Books", "Other"
    ]
    cat_dd = render_custom_dropdown(
        "h-cat",
        [("all", "All categories")] + [(c, c) for c in cats],
        selected_value="all",
        onchange="loadHistory(1)",
        aria_label="Filter by category",
    )
    status_dd = render_custom_dropdown(
        "h-status",
        [
            ("all", "All statuses"),
            ("complete", "Completed"),
            ("seeding", "Seeding"),
            ("removed", "Removed"),
            ("error", "Error"),
        ],
        selected_value="all",
        onchange="loadHistory(1)",
        aria_label="Filter by status",
    )

    body = f"""
  <div class="page-head">
    <div>
      <h1 class="page-title">History</h1>
      <p class="page-sub">Search, re-queue, scan, or prune completed and removed transfers.</p>
    </div>
    <div class="page-actions">
      <button type="button" class="btn" onclick="openPruneModal()">{icon("clock", "ico-sm")}<span>Prune Range</span></button>
      <button type="button" class="btn danger" onclick="clearAllHistory()">{icon("trash", "ico-sm")}<span>Clear History</span></button>
    </div>
  </div>

  <div class="h-toolbar">
    <div class="h-toolbar-l">
      {cat_dd}
      {status_dd}
      <div class="search-field" style="flex:1;min-width:220px;">
        {icon("search", "ico s-ico")}
        <input id="h-search" class="input" type="search" placeholder="Search history (regex active)..." aria-label="Search history" oninput="onHistSearch()">
      </div>
    </div>
    <span class="pill" id="h-total">0 items</span>
  </div>

  <div id="h-bulk-bar" class="hidden" style="display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap;padding:10px 14px;border-radius:11px;background:var(--accent-soft);border:1px solid var(--accent-border);margin-bottom:12px;">
    <span id="h-bulk-cnt" style="font-size:13px;font-weight:500;">0 selected</span>
    <div style="display:flex;gap:8px;">
      <button type="button" class="btn sm" onclick="bulkZipHistory()">{icon("archive", "ico-sm")}<span>Zip &amp; Save</span></button>
      <button type="button" class="btn sm danger" onclick="bulkDeleteHistory()">{icon("trash", "ico-sm")}<span>Delete</span></button>
    </div>
  </div>

  <div id="h-list" class="h-list"></div>

  <div id="h-pager" class="pagination hidden">
    <span id="h-page-info"></span>
    <div class="page-btns">
      <button type="button" class="btn sm" id="h-prev" onclick="loadHistory(hPage-1)">{icon("chevron_left", "ico-sm")}<span>Previous</span></button>
      <button type="button" class="btn sm" id="h-next" onclick="loadHistory(hPage+1)"><span>Next</span>{icon("chevron_right", "ico-sm")}</button>
    </div>
  </div>

  <!-- Prune Date Range Modal -->
  <div class="modal-backdrop" id="h-prune-modal" onclick="if(event.target===this) closePruneModal()">
    <div class="modal-box">
      <div class="modal-head">
        <h3 class="modal-title">{icon("clock", "ico")}<span>Prune History by Time Range</span></h3>
        <button type="button" class="icon-btn sm" onclick="closePruneModal()" aria-label="Close">{icon("x", "ico-sm")}</button>
      </div>
      <div class="modal-body">
        <div class="field">
          <label for="h-prune-from">From</label>
          <input id="h-prune-from" class="input" type="datetime-local">
        </div>
        <div class="field">
          <label for="h-prune-to">To</label>
          <input id="h-prune-to" class="input" type="datetime-local">
        </div>
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" onclick="closePruneModal()">Cancel</button>
        <button type="button" class="btn danger" onclick="submitPruneRange()">Delete Range</button>
      </div>
    </div>
  </div>
"""

    script = f"""
const API_TOKEN = {json.dumps(str(token))};
let hPage = 1;
let hDeb = null;
let hSelected = new Set();

async function api(endpoint, payload) {{
  const res = await fetch('/' + (endpoint.startsWith('api/') ? endpoint : 'api/' + endpoint), {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(payload || {{}})
  }});
  return await res.json().catch(() => ({{ ok: false, error: 'HTTP ' + res.status }}));
}}

function onHistSearch() {{
  clearTimeout(hDeb);
  hDeb = setTimeout(() => loadHistory(1), 160);
}}

function updateHBulk() {{
  const bar = document.getElementById('h-bulk-bar');
  bar.classList.toggle('hidden', hSelected.size === 0);
  document.getElementById('h-bulk-cnt').textContent = hSelected.size + ' selected';
}}

function toggleHSel(id, checked) {{
  if (checked) hSelected.add(id); else hSelected.delete(id);
  updateHBulk();
}}

async function loadHistory(page) {{
  hPage = Math.max(1, page || 1);
  const res = await api('action', {{
    action: 'get_history',
    query: (document.getElementById('h-search').value || '').trim(),
    category: document.getElementById('h-cat').value,
    status: document.getElementById('h-status').value,
    page: hPage,
    page_size: 15,
    regex: true
  }});
  const items = res.items || [];
  const total = res.total || 0;
  const totalPages = res.total_pages || 1;
  document.getElementById('h-total').textContent = total + ' item' + (total === 1 ? '' : 's');

  const box = document.getElementById('h-list');
  if (!items.length) {{
    box.innerHTML = '<div class="panel" style="text-align:center;padding:36px 20px;"><p class="muted">No history entries match your filters.</p></div>';
  }} else {{
    box.innerHTML = items.map(it => {{
      const sel = hSelected.has(it.id);
      const mid = 'hm_' + esc(it.id);
      return `<article class="h-card ${{sel ? 'selected' : ''}}">
        <div class="h-left">
          <input type="checkbox" ${{sel ? 'checked' : ''}} onchange="toggleHSel('${{esc(it.id)}}', this.checked)" style="margin-top:4px;">
          <div style="min-width:0;flex:1;">
            <div class="h-title">${{esc(it.name || 'Transfer')}}</div>
            <div class="h-meta mono">
              <span class="pill">${{esc(it.status || 'complete')}}</span>
              <span class="pill">${{esc(it.category || 'Default')}}</span>
              <span>${{fmtBytes(it.size || it.total_bytes || 0)}}</span>
              <span>&middot;</span>
              <span>${{window.kyokoFmtTime(it.finished_at || it.timestamp)}}</span>
            </div>
          </div>
        </div>
        <div class="h-actions">
          ${{it.magnet ? `<button type="button" class="btn sm" onclick="requeueHistory(${{JSON.stringify(it.magnet)}},${{JSON.stringify(it.category || 'Default')}})">${{icon_play()}}<span>Re-queue</span></button>` : ''}}
          <div class="kebab-wrap">
            <button type="button" class="icon-btn sm" onclick="toggleKebab(this, event)" aria-label="More actions">${{icon_kebab()}}</button>
            <div class="kebab-menu" id="${{mid}}" onclick="event.stopPropagation()">
              <button type="button" class="kebab-item" onclick="closeAllPopovers();zipHistoryItem('${{esc(it.id)}}')">${{icon_archive()}}<span>Zip &amp; Save</span></button>
              <button type="button" class="kebab-item" onclick="closeAllPopovers();openHistFolder('${{esc(it.save_path || '')}}')">${{icon_folder()}}<span>Open Folder</span></button>
              <div class="kebab-div"></div>
              <button type="button" class="kebab-item danger" onclick="closeAllPopovers();deleteHistoryItem('${{esc(it.id)}}')">${{icon_trash()}}<span>Delete Entry</span></button>
            </div>
          </div>
        </div>
      </article>`;
    }}).join('');
  }}

  const pager = document.getElementById('h-pager');
  if (totalPages > 1) {{
    pager.classList.remove('hidden');
    document.getElementById('h-page-info').textContent = 'Page ' + hPage + ' of ' + totalPages;
    document.getElementById('h-prev').disabled = hPage <= 1;
    document.getElementById('h-next').disabled = hPage >= totalPages;
  }} else pager.classList.add('hidden');
}}

function icon_play() {{ return {json.dumps(icon("play", "ico-sm"))}; }}
function icon_kebab() {{ return {json.dumps(icon("more_vertical", "ico"))}; }}
function icon_archive() {{ return {json.dumps(icon("archive", "ico-sm"))}; }}
function icon_folder() {{ return {json.dumps(icon("folder_open", "ico-sm"))}; }}
function icon_trash() {{ return {json.dumps(icon("trash", "ico-sm"))}; }}

async function requeueHistory(mag, cat) {{
  const res = await api('add', {{ text: mag, category: cat }});
  toast(res.ok ? 'Added back to queue' : (res.error || 'Could not re-queue'), !res.ok);
}}

async function zipHistoryItem(hid) {{
  const res = await api('action', {{ action: 'zip_items', history_ids: [hid], archive_name: 'kyoko_' + hid + '.zip' }});
  if (res.ok && res.url) window.location.href = res.url + '&token=' + encodeURIComponent(API_TOKEN);
  else toast(res.error || 'Files not available on disk', true);
}}

async function bulkZipHistory() {{
  if (!hSelected.size) return;
  const res = await api('action', {{ action: 'zip_items', history_ids: Array.from(hSelected), archive_name: 'kyoko_history.zip' }});
  if (res.ok && res.url) window.location.href = res.url + '&token=' + encodeURIComponent(API_TOKEN);
  else toast(res.error || 'Could not zip selected history', true);
}}

async function openHistFolder(path) {{
  const res = await api('action', {{ action: 'open_in_folder', path }});
  toast(res.ok ? ('Folder: ' + (res.folder || path)) : (res.error || 'Could not open folder'), !res.ok);
}}

async function deleteHistoryItem(id) {{
  const res = await api('action', {{ action: 'delete_history', entry_id: id }});
  if (res.ok) {{ hSelected.delete(id); updateHBulk(); loadHistory(hPage); toast('Deleted entry'); }}
  else toast(res.error || 'Delete failed', true);
}}

async function bulkDeleteHistory() {{
  if (!hSelected.size) return;
  const res = await api('action', {{ action: 'bulk_delete_history', entry_ids: Array.from(hSelected) }});
  if (res.ok) {{ hSelected.clear(); updateHBulk(); loadHistory(1); toast('Deleted selected entries'); }}
  else toast(res.error || 'Bulk delete failed', true);
}}

async function clearAllHistory() {{
  const res = await api('action', {{ action: 'clear_history' }});
  if (res.ok) {{ hSelected.clear(); updateHBulk(); loadHistory(1); toast('History cleared'); }}
  else toast(res.error || 'Failed', true);
}}

function openPruneModal() {{ document.getElementById('h-prune-modal').classList.add('open'); }}
function closePruneModal() {{ document.getElementById('h-prune-modal').classList.remove('open'); }}
async function submitPruneRange() {{
  const f = document.getElementById('h-prune-from').value;
  const t = document.getElementById('h-prune-to').value;
  const start_ts = f ? Math.floor(new Date(f).getTime() / 1000) : null;
  const end_ts = t ? Math.floor(new Date(t).getTime() / 1000) : null;
  const res = await api('action', {{ action: 'delete_history_range', start_ts, end_ts }});
  if (res.ok) {{ closePruneModal(); loadHistory(1); toast('Pruned ' + (res.deleted || 0) + ' entries'); }}
  else toast(res.error || 'Prune failed', true);
}}

loadHistory(1);
"""
    return _shell("History", "history", body, script, default_theme=default_theme, time_format=time_format)


def render_settings_page(manager, port, token):
    s = manager.settings or {}
    theme = s.get("theme", "dark")
    tf = s.get("time_format", "12h")
    dl_dir = str(s.get("download_dir") or CONFIG.get("DOWNLOAD_DIR") or "~/Downloads")

    theme_dd = render_custom_dropdown(
        "s-theme", [("dark", "Dark"), ("light", "Light")], selected_value=theme, aria_label="Theme"
    )
    tf_dd = render_custom_dropdown(
        "s-tf", [("12h", "12-hour (AM/PM)"), ("24h", "24-hour")], selected_value=tf, aria_label="Time format"
    )
    ext_dd = render_custom_dropdown(
        "s-ext-page",
        [("dashboard", "Dashboard"), ("home", "Home"), ("upload", "Upload"), ("history", "History"), ("settings", "Settings")],
        selected_value=s.get("ext_landing_page", "dashboard"),
        aria_label="Landing page",
    )
    sort_dd = render_custom_dropdown(
        "s-sort",
        [("newest", "Newest first"), ("speed", "Download speed"), ("progress", "Progress"), ("size", "Total size"), ("name", "Name")],
        selected_value=s.get("default_sort", "newest"),
        aria_label="Default queue sort",
    )
    density_dd = render_custom_dropdown(
        "s-card-density",
        [("compact", "Compact"), ("balanced", "Balanced"), ("detailed", "Detailed")],
        selected_value=s.get("card_detail_level", "balanced"),
        aria_label="Card detail density",
    )
    zip_mode_dd = render_custom_dropdown(
        "s-save-zip-mode",
        [("multi_only", "ZIP multi-file only"), ("always", "Always ZIP"), ("never", "Never ZIP (Inspector)")],
        selected_value=s.get("save_device_zip_mode", "multi_only"),
        aria_label="Save to device ZIP mode",
    )
    zip_comp_dd = render_custom_dropdown(
        "s-zip-comp",
        [("store", "Store (fastest)"), ("fast", "Fast"), ("normal", "Balanced"), ("max", "Maximum compression")],
        selected_value=s.get("zip_compression_level", "fast"),
        aria_label="ZIP compression",
    )
    save_btn_dd = render_custom_dropdown(
        "s-save-btn-mode",
        [("auto", "Auto"), ("always", "Always show"), ("remote_only", "Remote browsers only")],
        selected_value=s.get("show_save_to_device_btn", "auto"),
        aria_label="Save button visibility",
    )
    alloc_dd = render_custom_dropdown(
        "s-alloc",
        [("none", "None"), ("prealloc", "Preallocate"), ("falloc", "falloc"), ("trunc", "Truncate")],
        selected_value=s.get("file_allocation", "falloc"),
        aria_label="File allocation",
    )

    autocat_json = json.dumps(s.get("auto_cat_rules") or [], indent=2)

    body = f"""
  <div class="page-head">
    <div>
      <h1 class="page-title">Settings</h1>
      <p class="page-sub">Configure transfers, privacy, notifications, storage, and security.</p>
    </div>
    <div class="page-actions">
      <span class="dirty-pill" id="dirty-pill">Unsaved changes</span>
      <button type="button" class="btn" id="settings-mode-btn" onclick="toggleSettingsMode()">{icon("sliders", "ico-sm")}<span id="settings-mode-lbl">Switch to Advanced</span></button>
      <button type="button" class="btn primary" id="save-settings-btn" onclick="saveSettings()">{icon("save", "ico-sm")}<span>Save Settings</span></button>
    </div>
  </div>

  <div class="set-toolbar">
    <div class="search-field" style="flex:1;max-width:440px;">
      {icon("search", "ico s-ico")}
      <input id="set-search" class="input" type="search" placeholder="Filter settings (regex active)..." aria-label="Filter settings" oninput="filterSettings()">
    </div>
  </div>

  <div class="set-grid" id="set-grid">

    <!-- General & Appearance -->
    <section class="panel set-section" data-keywords="general theme time format landing page sort density path">
      <div class="panel-head"><h2 class="panel-title">{icon("sliders", "ico")}<span>General &amp; Display</span></h2></div>
      <div class="set-row-2">
        <div class="field"><label>Theme</label>{theme_dd}</div>
        <div class="field"><label>Time Format</label>{tf_dd}</div>
      </div>
      <div class="set-row-2" style="margin-top:14px;">
        <div class="field"><label>Default Landing Page</label>{ext_dd}</div>
        <div class="field"><label>Default Queue Sort</label>{sort_dd}</div>
      </div>
      <div class="set-row-2" style="margin-top:14px;">
        <div class="field"><label>Card Detail Density</label>{density_dd}</div>
        <div class="field"><label>Save to Device Button</label>{save_btn_dd}</div>
      </div>
      <div class="set-switch-row" style="margin-top:14px;">
        <div class="set-switch-info">
          <div class="set-switch-title">Show saved path on queue cards</div>
          <div class="set-switch-desc">Displays the target folder path directly below each torrent title.</div>
        </div>
        <label class="switch"><input type="checkbox" id="s-show-path" {"checked" if s.get("show_saved_path_on_cards") else ""}><span class="switch-track"></span></label>
      </div>
    </section>

    <!-- Transfers & Queue -->
    <section class="panel set-section" data-keywords="transfer queue download folder sequential start paused speed limit parallel ratio seed">
      <div class="panel-head"><h2 class="panel-title">{icon("download", "ico")}<span>Transfers &amp; Queue</span></h2></div>
      <div class="field">
        <label for="s-dir">Download Folder</label>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input id="s-dir" class="input mono" type="text" value="{_h.escape(dl_dir)}" style="flex:1;min-width:200px;">
          <button type="button" class="btn" onclick="openDirBrowser()">{icon("folder_open", "ico-sm")}<span>Browse</span></button>
        </div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-parallel">Max Parallel Transfers</label><input id="s-parallel" class="input mono" type="number" min="1" max="32" value="{int(s.get("max_parallel", 4))}"></div>
        <div class="field"><label for="s-dl">Global DL Limit (0 = unlim)</label><input id="s-dl" class="input mono" type="text" value="{_h.escape(str(s.get("dl_limit", "0")))}"></div>
        <div class="field"><label for="s-ul">Global UL Limit (0 = unlim)</label><input id="s-ul" class="input mono" type="text" value="{_h.escape(str(s.get("ul_limit", "0")))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-alt-dl">Alt DL Limit</label><input id="s-alt-dl" class="input mono" type="text" value="{_h.escape(str(s.get("alt_dl_limit", "2M")))}"></div>
        <div class="field"><label for="s-alt-ul">Alt UL Limit</label><input id="s-alt-ul" class="input mono" type="text" value="{_h.escape(str(s.get("alt_ul_limit", "512K")))}"></div>
        <div class="field"><label for="s-ratio">Seed Ratio Target (0 = unlim)</label><input id="s-ratio" class="input mono" type="number" step="0.1" min="0" value="{float(s.get("seed_ratio", 0.0))}"></div>
      </div>
      <div style="margin-top:14px;">
        <div class="set-switch-row">
          <div class="set-switch-info">
            <div class="set-switch-title">Sequential piece download by default</div>
            <div class="set-switch-desc">Downloads pieces in order for faster media previews on new transfers.</div>
          </div>
          <label class="switch"><input type="checkbox" id="s-seq" {"checked" if s.get("sequential") else ""}><span class="switch-track"></span></label>
        </div>
        <div class="set-switch-row">
          <div class="set-switch-info">
            <div class="set-switch-title">Start paused by default</div>
            <div class="set-switch-desc">Adds new magnets and .torrent files in a paused state until you resume them.</div>
          </div>
          <label class="switch"><input type="checkbox" id="s-start-paused" {"checked" if s.get("start_paused") else ""}><span class="switch-track"></span></label>
        </div>
        <div class="set-switch-row">
          <div class="set-switch-info">
            <div class="set-switch-title">Prioritize first &amp; last piece</div>
            <div class="set-switch-desc">Fetches container headers and footers first.</div>
          </div>
          <label class="switch"><input type="checkbox" id="s-flp" {"checked" if s.get("first_last_piece", True) else ""}><span class="switch-track"></span></label>
        </div>
        <div class="set-switch-row">
          <div class="set-switch-info">
            <div class="set-switch-title">Deduplicate identical transfers</div>
            <div class="set-switch-desc">Skips adding magnets whose info-hash is already active in the queue.</div>
          </div>
          <label class="switch"><input type="checkbox" id="s-dedupe-dl" {"checked" if s.get("dedupe_downloads", True) else ""}><span class="switch-track"></span></label>
        </div>
        <div class="set-switch-row">
          <div class="set-switch-info">
            <div class="set-switch-title">Enable alternative speed limit</div>
            <div class="set-switch-desc">Apply the Alt DL/UL limits immediately.</div>
          </div>
          <label class="switch"><input type="checkbox" id="s-alt-enabled" {"checked" if s.get("alt_speed_enabled") else ""}><span class="switch-track"></span></label>
        </div>
        <div class="set-switch-row">
          <div class="set-switch-info">
            <div class="set-switch-title">Schedule alternative speed window</div>
            <div class="set-switch-desc">Automatically throttle transfers during configured off-peak hours.</div>
          </div>
          <label class="switch"><input type="checkbox" id="s-alt-sched" {"checked" if s.get("alt_schedule_enabled") else ""}><span class="switch-track"></span></label>
        </div>
      </div>
    </section>

    <!-- ZIP & Packaging -->
    <section class="panel set-section" data-keywords="zip packaging archive compression cleanup">
      <div class="panel-head"><h2 class="panel-title">{icon("archive", "ico")}<span>ZIP &amp; Device Packaging</span></h2></div>
      <div class="set-row-2">
        <div class="field"><label>ZIP Packaging Mode</label>{zip_mode_dd}</div>
        <div class="field"><label>ZIP Compression Level</label>{zip_comp_dd}</div>
      </div>
      <div class="set-switch-row" style="margin-top:14px;">
        <div class="set-switch-info">
          <div class="set-switch-title">Auto-cleanup temporary ZIP files</div>
          <div class="set-switch-desc">Removes staged ZIP bundles after download finishes.</div>
        </div>
        <label class="switch"><input type="checkbox" id="s-auto-clean-zip" {"checked" if s.get("auto_cleanup_temp_zips", True) else ""}><span class="switch-track"></span></label>
      </div>
    </section>

    <!-- Notifications -->
    <section class="panel set-section" data-keywords="notifications sound chime desktop alerts">
      <div class="panel-head">
        <h2 class="panel-title">{icon("bell", "ico")}<span>Notifications</span></h2>
        <button type="button" class="btn sm" onclick="testNotifyChime()">{icon("volume", "ico-sm")}<span>Test Chime</span></button>
      </div>
      <div class="set-switch-row">
        <div class="set-switch-info"><div class="set-switch-title">Notify on completion</div><div class="set-switch-desc">Show browser alert when a transfer completes.</div></div>
        <label class="switch"><input type="checkbox" id="s-notify" {"checked" if s.get("notify_on_complete", True) else ""}><span class="switch-track"></span></label>
      </div>
      <div class="set-switch-row">
        <div class="set-switch-info"><div class="set-switch-title">Desktop browser notifications</div><div class="set-switch-desc">Request native OS notification permission.</div></div>
        <label class="switch"><input type="checkbox" id="s-notify-desktop" {"checked" if s.get("notify_browser_desktop") else ""} onchange="requestDesktopNotif(this.checked)"><span class="switch-track"></span></label>
      </div>
      <div class="set-switch-row">
        <div class="set-switch-info"><div class="set-switch-title">Play completion sound</div><div class="set-switch-desc">Play a subtle Web Audio chime on completion.</div></div>
        <label class="switch"><input type="checkbox" id="s-notify-sound" {"checked" if s.get("notify_sound") else ""}><span class="switch-track"></span></label>
      </div>
      <div class="set-switch-row">
        <div class="set-switch-info"><div class="set-switch-title">Notify on upload creation</div><div class="set-switch-desc">Alert when a new .torrent finishes building.</div></div>
        <label class="switch"><input type="checkbox" id="s-notify-upload" {"checked" if s.get("notify_on_upload") else ""}><span class="switch-track"></span></label>
      </div>
      <div class="set-switch-row">
        <div class="set-switch-info"><div class="set-switch-title">Notify on transfer errors</div><div class="set-switch-desc">Surface tracker or disk errors immediately.</div></div>
        <label class="switch"><input type="checkbox" id="s-notify-err" {"checked" if s.get("notify_on_error", True) else ""}><span class="switch-track"></span></label>
      </div>
    </section>

    <!-- Custom Search URLs & RSS Feeds -->
    <section class="panel set-section" data-keywords="custom search url rss feeds automation">
      <div class="panel-head"><h2 class="panel-title">{icon("rss", "ico")}<span>Custom Search URLs &amp; RSS Feeds</span></h2></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <input id="cs-name" class="input" type="text" placeholder="Source name" style="width:160px;">
        <input id="cs-url" class="input mono" type="url" placeholder="https://example.org/search?q={{q}}" style="flex:1;min-width:200px;">
        <button type="button" class="btn" onclick="addCustomSearch()">{icon("plus", "ico-sm")}<span>Add Source</span></button>
      </div>
      <div class="sublist" id="cs-list"></div>

      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:18px;padding-top:16px;border-top:1px solid var(--border-subtle);">
        <input id="rss-name" class="input" type="text" placeholder="Feed name" style="width:150px;">
        <input id="rss-url" class="input mono" type="url" placeholder="https://example.org/rss.xml" style="flex:1;min-width:200px;">
        <input id="rss-pat" class="input mono" type="text" placeholder="Regex filter (optional)" style="width:170px;">
        <button type="button" class="btn" onclick="addRssFeed()">{icon("plus", "ico-sm")}<span>Add RSS</span></button>
        <button type="button" class="btn" onclick="pollRssNow()">{icon("refresh", "ico-sm")}<span>Poll Now</span></button>
      </div>
      <div class="sublist" id="rss-list"></div>
    </section>

    <!-- Advanced: BitTorrent Engine, Network & Privacy -->
    <section class="panel set-section adv-only" data-keywords="advanced network port peers dht pex lpd crypto proxy tor doh webtorrent allocation">
      <div class="panel-head"><h2 class="panel-title">{icon("cpu", "ico")}<span>Engine, Network &amp; Anonymity</span></h2></div>
      <div class="set-row-3">
        <div class="field"><label for="s-port">BitTorrent Port</label><input id="s-port" class="input mono" type="number" value="{int(s.get("bt_port", 6881))}"></div>
        <div class="field"><label for="s-peers">Max Peers / Torrent</label><input id="s-peers" class="input mono" type="number" value="{int(s.get("max_peers", 200))}"></div>
        <div class="field"><label for="s-cache">Disk Cache (MB)</label><input id="s-cache" class="input mono" type="number" value="{int(s.get("disk_cache_mb", 64))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label>File Allocation</label>{alloc_dd}</div>
        <div class="field"><label for="s-max-conn">Max Conn / Server</label><input id="s-max-conn" class="input mono" type="number" value="{int(s.get("max_connections_per_server", 16))}"></div>
        <div class="field"><label for="s-split">Split Count</label><input id="s-split" class="input mono" type="number" value="{int(s.get("split_count", 16))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-min-split">Min Split Size</label><input id="s-min-split" class="input mono" type="text" value="{_h.escape(str(s.get("min_split_size", "1M")))}"></div>
        <div class="field"><label for="s-retry">Retry Wait (s)</label><input id="s-retry" class="input mono" type="number" value="{int(s.get("piece_retry_wait", 2))}"></div>
        <div class="field"><label for="s-tries">Max Tries</label><input id="s-tries" class="input mono" type="number" value="{int(s.get("max_tries", 8))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-ctimeout">Connect Timeout (s)</label><input id="s-ctimeout" class="input mono" type="number" value="{int(s.get("connect_timeout", 15))}"></div>
        <div class="field"><label for="s-ttimeout">Tracker Timeout (s)</label><input id="s-ttimeout" class="input mono" type="number" value="{int(s.get("tracker_timeout", 15))}"></div>
        <div class="field"><label for="s-peer-speed">Peer Speed Floor</label><input id="s-peer-speed" class="input mono" type="text" value="{_h.escape(str(s.get("bt_request_peer_speed_limit", "200K")))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-open-files">Max Open Files</label><input id="s-open-files" class="input mono" type="number" value="{int(s.get("bt_max_open_files", 256))}"></div>
        <div class="field"><label for="s-meta-to">Metadata Timeout (s)</label><input id="s-meta-to" class="input mono" type="number" value="{int(s.get("bt_metadata_timeout", 90))}"></div>
        <div class="field"><label for="s-seed-time">Max Seed Time (min)</label><input id="s-seed-time" class="input mono" type="number" value="{int(s.get("seed_time", 0))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-proxy">HTTP/SOCKS Proxy URL</label><input id="s-proxy" class="input mono" type="text" value="{_h.escape(str(s.get("proxy_url", "")))}"></div>
        <div class="field"><label for="s-iface">Bind Interface</label><input id="s-iface" class="input mono" type="text" value="{_h.escape(str(s.get("net_interface", "")))}"></div>
        <div class="field"><label for="s-ua">User Agent</label><input id="s-ua" class="input mono" type="text" value="{_h.escape(str(s.get("user_agent", "KYOKO/2.0")))}"></div>
      </div>
      <div class="set-row-2" style="margin-top:14px;">
        <div class="field"><label for="s-tor-proxy">Tor SOCKS5 Proxy</label><input id="s-tor-proxy" class="input mono" type="text" value="{_h.escape(str(s.get("tor_socks5_proxy", "")))}" placeholder="socks5://127.0.0.1:9050"></div>
        <div class="field"><label for="s-doh">DNS-over-HTTPS URL</label><input id="s-doh" class="input mono" type="text" value="{_h.escape(str(s.get("doh_url", "")))}" placeholder="https://cloudflare-dns.com/dns-query"></div>
      </div>
      <div style="margin-top:14px;">
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Require encrypted peer connections</div></div><label class="switch"><input type="checkbox" id="s-crypto" {"checked" if s.get("require_crypto") else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Enable DHT (IPv4)</div></div><label class="switch"><input type="checkbox" id="s-dht" {"checked" if s.get("enable_dht", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Enable DHT6 (IPv6)</div></div><label class="switch"><input type="checkbox" id="s-dht6" {"checked" if s.get("enable_dht6", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Enable Peer Exchange (PEX)</div></div><label class="switch"><input type="checkbox" id="s-pex" {"checked" if s.get("enable_pex", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Enable Local Peer Discovery (LPD)</div></div><label class="switch"><input type="checkbox" id="s-lpd" {"checked" if s.get("enable_lpd", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Auto-refresh public trackers</div></div><label class="switch"><input type="checkbox" id="s-auto-tr" {"checked" if s.get("auto_refresh_trackers", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Optimize concurrent downloads</div></div><label class="switch"><input type="checkbox" id="s-opt-conc" {"checked" if s.get("optimize_concurrent_downloads", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Save .torrent metadata files</div></div><label class="switch"><input type="checkbox" id="s-save-meta" {"checked" if s.get("save_metadata", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Check piece integrity on resume</div></div><label class="switch"><input type="checkbox" id="s-check-int" {"checked" if s.get("check_integrity", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Mask IP / Anonymous mode</div></div><label class="switch"><input type="checkbox" id="s-mask-ip" {"checked" if s.get("privacy_mask_ip") else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Strict proxy kill-switch</div></div><label class="switch"><input type="checkbox" id="s-kill-switch" {"checked" if s.get("privacy_kill_switch") else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Disable DHT when anonymous mode is active</div></div><label class="switch"><input type="checkbox" id="s-disable-dht-anon" {"checked" if s.get("disable_dht_when_anon", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Ephemeral session mode (no disk history)</div></div><label class="switch"><input type="checkbox" id="s-ephemeral" {"checked" if s.get("ephemeral_mode") else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Enable WebTorrent hybrid peers</div></div><label class="switch"><input type="checkbox" id="s-webtorrent" {"checked" if s.get("webtorrent_enabled") else ""}><span class="switch-track"></span></label></div>
      </div>
    </section>

    <!-- Advanced: Security, LAN & Auto-Categorization -->
    <section class="panel set-section adv-only" data-keywords="security lan malware csp origin rate limit autocat developer">
      <div class="panel-head"><h2 class="panel-title">{icon("shield_check", "ico")}<span>Security, LAN &amp; Automation</span></h2></div>
      <div class="set-row-2">
        <div class="field"><label for="s-lan-ips">LAN Allowed IPs (comma-separated)</label><input id="s-lan-ips" class="input mono" type="text" value="{_h.escape(str(s.get("lan_allowed_ips", "")))}"></div>
        <div class="field"><label for="s-lan-port">LAN Port</label><input id="s-lan-port" class="input mono" type="number" value="{int(s.get("lan_port", 6888))}"></div>
      </div>
      <div class="set-row-3" style="margin-top:14px;">
        <div class="field"><label for="s-blocked-ext">Blocked Extensions</label><input id="s-blocked-ext" class="input mono" type="text" value="{_h.escape(str(s.get("blocked_extensions", "")))}"></div>
        <div class="field"><label for="s-rate-search">Search Rate Limit / min</label><input id="s-rate-search" class="input mono" type="number" value="{int(s.get("search_rate_limit", 60))}"></div>
        <div class="field"><label for="s-rate-api">API Rate Limit / min</label><input id="s-rate-api" class="input mono" type="number" value="{int(s.get("api_rate_limit", 300))}"></div>
      </div>
      <div class="field" style="margin-top:14px;">
        <label for="s-autocat">Auto-Categorization Rules (JSON)</label>
        <textarea id="s-autocat" class="textarea mono" rows="4">{_h.escape(autocat_json)}</textarea>
      </div>
      <div style="margin-top:14px;">
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Enable LAN Web UI access</div></div><label class="switch"><input type="checkbox" id="s-lan" {"checked" if s.get("lan_enabled") else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Malware &amp; suspicious file guard</div></div><label class="switch"><input type="checkbox" id="s-malware" {"checked" if s.get("malware_guard", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Strict Origin / CSRF guard</div></div><label class="switch"><input type="checkbox" id="s-origin" {"checked" if s.get("strict_origin_guard", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Strict Content Security Policy</div></div><label class="switch"><input type="checkbox" id="s-csp" {"checked" if s.get("csp_strict", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Security audit logging</div></div><label class="switch"><input type="checkbox" id="s-audit" {"checked" if s.get("security_audit_enabled", True) else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">HTTPS trackers only</div></div><label class="switch"><input type="checkbox" id="s-https-tr" {"checked" if s.get("https_trackers_only") else ""}><span class="switch-track"></span></label></div>
        <div class="set-switch-row"><div class="set-switch-info"><div class="set-switch-title">Developer mode</div></div><label class="switch"><input type="checkbox" id="s-dev" {"checked" if s.get("developer_mode") else ""}><span class="switch-track"></span></label></div>
      </div>
    </section>

    <!-- Backup, Logs & Data Reset -->
    <section class="panel set-section danger-zone" data-keywords="backup export import e2ee vault logs reset delete panic wipe">
      <div class="panel-head"><h2 class="panel-title">{icon("key", "ico")}<span>Backup, Logs &amp; Data Reset</span></h2></div>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <button type="button" class="btn" onclick="exportSettingsJson()">{icon("download", "ico-sm")}<span>Export Settings JSON</span></button>
        <button type="button" class="btn" onclick="document.getElementById('import-json-file').click()">{icon("upload", "ico-sm")}<span>Import Settings JSON</span></button>
        <input type="file" id="import-json-file" accept=".json" class="hidden" onchange="importSettingsJson(this.files)">
        <button type="button" class="btn" onclick="openLogsModal()">{icon("terminal", "ico-sm")}<span>View Session Logs</span></button>
      </div>

      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;padding-top:14px;border-top:1px solid var(--border-subtle);align-items:center;">
        <input id="e2ee-pass" class="input" type="password" placeholder="Vault passphrase" style="max-width:240px;">
        <button type="button" class="btn" onclick="exportE2eeVault()">{icon("lock", "ico-sm")}<span>Export Encrypted Vault</span></button>
        <button type="button" class="btn" onclick="document.getElementById('import-e2ee-file').click()">{icon("upload", "ico-sm")}<span>Restore Vault</span></button>
        <input type="file" id="import-e2ee-file" accept=".json" class="hidden" onchange="importE2eeVault(this.files)">
      </div>

      <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;padding-top:14px;border-top:1px solid var(--border-subtle);">
        <button type="button" class="btn danger" onclick="openDangerConfirm('reset')">{icon("rotate_ccw", "ico-sm")}<span>Reset Settings to Defaults</span></button>
        <button type="button" class="btn danger" onclick="openDangerConfirm('delete_data')">{icon("trash", "ico-sm")}<span>Delete All User Data</span></button>
        <button type="button" class="btn danger" onclick="panicWipeNow()">{icon("alert", "ico-sm")}<span>Panic Wipe</span></button>
      </div>
    </section>

  </div>

  <!-- Directory Browser Modal -->
  <div class="modal-backdrop" id="dir-modal" onclick="if(event.target===this) closeDirBrowser()">
    <div class="modal-box">
      <div class="modal-head">
        <h3 class="modal-title">{icon("folder_open", "ico")}<span>Select Download Folder</span></h3>
        <button type="button" class="icon-btn sm" onclick="closeDirBrowser()" aria-label="Close">{icon("x", "ico-sm")}</button>
      </div>
      <div class="modal-body">
        <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;">
          <code id="dir-cur" class="mono" style="font-size:12px;overflow-wrap:anywhere;">/</code>
          <button type="button" class="btn sm" id="dir-up-btn" onclick="dirBrowseParent()">Up</button>
        </div>
        <div id="dir-list" style="display:flex;flex-direction:column;gap:6px;max-height:300px;overflow-y:auto;"></div>
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" onclick="closeDirBrowser()">Cancel</button>
        <button type="button" class="btn primary" onclick="selectDirCurrent()">Select This Folder</button>
      </div>
    </div>
  </div>

  <!-- Logs Modal -->
  <div class="modal-backdrop" id="logs-modal" onclick="if(event.target===this) closeLogsModal()">
    <div class="modal-box" style="max-width:720px;">
      <div class="modal-head">
        <h3 class="modal-title">{icon("terminal", "ico")}<span>Session Logs</span></h3>
        <button type="button" class="icon-btn sm" onclick="closeLogsModal()" aria-label="Close">{icon("x", "ico-sm")}</button>
      </div>
      <div class="modal-body">
        <pre id="logs-pre" class="mono" style="font-size:12px;background:var(--surface-1);border:1px solid var(--border-subtle);border-radius:10px;padding:12px;max-height:360px;overflow:auto;white-space:pre-wrap;"></pre>
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" onclick="closeLogsModal()">Close</button>
      </div>
    </div>
  </div>

  <!-- Danger Confirm Modal -->
  <div class="modal-backdrop" id="danger-confirm-modal" onclick="if(event.target===this) closeDangerConfirm()">
    <div class="modal-box">
      <div class="modal-head">
        <h3 class="modal-title" id="dc-title">{icon("alert", "ico")}<span>Confirm Action</span></h3>
        <button type="button" class="icon-btn sm" onclick="closeDangerConfirm()" aria-label="Close">{icon("x", "ico-sm")}</button>
      </div>
      <div class="modal-body">
        <p id="dc-desc" style="font-size:14px;color:var(--fg-2);line-height:1.55;"></p>
        <p style="font-size:13px;color:var(--fg-3);margin-top:10px;">Type <code id="dc-phrase" class="mono">RESET SETTINGS</code> to confirm:</p>
        <input id="dc-input" class="input mono" type="text" oninput="checkDangerInput()" style="margin-top:6px;">
      </div>
      <div class="modal-foot">
        <button type="button" class="btn" onclick="closeDangerConfirm()">Cancel</button>
        <button type="button" class="btn danger" id="dc-confirm-btn" disabled onclick="executeDangerConfirm()"><span id="dc-btn-label">Confirm</span></button>
      </div>
    </div>
  </div>
"""

    script = f"""
const API_TOKEN = {json.dumps(str(token))};
let isAdvMode = false;
let dirCurPath = '';
let dirParPath = '';
let _dangerKind = null;
let _dangerPhrase = '';

const TRACK_IDS = [
  's-theme','s-tf','s-ext-page','s-sort','s-card-density','s-save-btn-mode','s-show-path',
  's-dir','s-parallel','s-dl','s-ul','s-alt-dl','s-alt-ul','s-ratio','s-seq','s-start-paused',
  's-flp','s-dedupe-dl','s-alt-enabled','s-alt-sched','s-save-zip-mode','s-zip-comp','s-auto-clean-zip',
  's-notify','s-notify-desktop','s-notify-sound','s-notify-upload','s-notify-err',
  's-port','s-peers','s-cache','s-alloc','s-max-conn','s-split','s-min-split','s-retry','s-tries',
  's-ctimeout','s-ttimeout','s-peer-speed','s-open-files','s-meta-to','s-seed-time','s-proxy',
  's-iface','s-ua','s-tor-proxy','s-doh','s-crypto','s-dht','s-dht6','s-pex','s-lpd','s-auto-tr',
  's-opt-conc','s-save-meta','s-check-int','s-mask-ip','s-kill-switch','s-disable-dht-anon','s-ephemeral',
  's-webtorrent','s-lan-ips','s-lan-port','s-blocked-ext','s-rate-search','s-rate-api','s-autocat',
  's-lan','s-malware','s-origin','s-csp','s-audit','s-https-tr','s-dev'
];

async function api(endpoint, payload) {{
  const res = await fetch('/' + (endpoint.startsWith('api/') ? endpoint : 'api/' + endpoint), {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': API_TOKEN }},
    body: JSON.stringify(payload || {{}})
  }});
  return await res.json().catch(() => ({{ ok: false, error: 'HTTP ' + res.status }}));
}}

function readForm() {{
  const out = {{}};
  TRACK_IDS.forEach(id => {{
    const el = document.getElementById(id);
    if (!el) return;
    out[id] = el.type === 'checkbox' ? !!el.checked : String(el.value);
  }});
  return out;
}}

let initialSnap = JSON.stringify(readForm());
function checkDirty() {{
  const dirty = JSON.stringify(readForm()) !== initialSnap;
  document.getElementById('dirty-pill')?.classList.toggle('show', dirty);
}}

TRACK_IDS.forEach(id => {{
  const el = document.getElementById(id);
  if (!el) return;
  el.addEventListener('change', checkDirty);
  el.addEventListener('input', checkDirty);
}});

function toggleSettingsMode() {{
  isAdvMode = !isAdvMode;
  document.body.classList.toggle('set-advanced', isAdvMode);
  const lbl = document.getElementById('settings-mode-lbl');
  const btn = document.getElementById('settings-mode-btn');
  if (lbl) lbl.textContent = isAdvMode ? 'Switch to Standard' : 'Switch to Advanced';
  if (btn) btn.classList.toggle('btn-active', isAdvMode);
}}

function filterSettings() {{
  const q = (document.getElementById('set-search').value || '').trim();
  const sections = document.querySelectorAll('.set-section');
  sections.forEach(sec => {{
    const hay = (sec.textContent || '') + ' ' + (sec.dataset.keywords || '');
    const match = !q || window.kyokoMatch(hay, q);
    sec.style.display = match ? '' : 'none';
  }});
}}

async function saveSettings() {{
  let rules = [];
  try {{ rules = JSON.parse(document.getElementById('s-autocat').value || '[]'); }}
  catch (e) {{ toast('Auto-categorization rules must be valid JSON', true); return; }}

  const payload = {{
    download_dir: document.getElementById('s-dir').value.trim(),
    theme: document.getElementById('s-theme').value,
    time_format: document.getElementById('s-tf').value,
    ext_landing_page: document.getElementById('s-ext-page').value,
    default_sort: document.getElementById('s-sort').value,
    card_detail_level: document.getElementById('s-card-density').value,
    show_save_to_device_btn: document.getElementById('s-save-btn-mode').value,
    show_saved_path_on_cards: document.getElementById('s-show-path').checked,
    max_parallel: Number(document.getElementById('s-parallel').value || 4),
    dl_limit: document.getElementById('s-dl').value.trim() || '0',
    ul_limit: document.getElementById('s-ul').value.trim() || '0',
    alt_dl_limit: document.getElementById('s-alt-dl').value.trim() || '2M',
    alt_ul_limit: document.getElementById('s-alt-ul').value.trim() || '512K',
    seed_ratio: Number(document.getElementById('s-ratio').value || 0),
    sequential: document.getElementById('s-seq').checked,
    start_paused: document.getElementById('s-start-paused').checked,
    first_last_piece: document.getElementById('s-flp').checked,
    dedupe_downloads: document.getElementById('s-dedupe-dl').checked,
    alt_speed_enabled: document.getElementById('s-alt-enabled').checked,
    alt_schedule_enabled: document.getElementById('s-alt-sched').checked,
    save_device_zip_mode: document.getElementById('s-save-zip-mode').value,
    zip_compression_level: document.getElementById('s-zip-comp').value,
    auto_cleanup_temp_zips: document.getElementById('s-auto-clean-zip').checked,
    notify_on_complete: document.getElementById('s-notify').checked,
    notify_browser_desktop: document.getElementById('s-notify-desktop').checked,
    notify_sound: document.getElementById('s-notify-sound').checked,
    notify_on_upload: document.getElementById('s-notify-upload').checked,
    notify_on_error: document.getElementById('s-notify-err').checked,
    bt_port: Number(document.getElementById('s-port').value || 6881),
    max_peers: Number(document.getElementById('s-peers').value || 200),
    disk_cache_mb: Number(document.getElementById('s-cache').value || 64),
    file_allocation: document.getElementById('s-alloc').value,
    max_connections_per_server: Number(document.getElementById('s-max-conn').value || 16),
    split_count: Number(document.getElementById('s-split').value || 16),
    min_split_size: document.getElementById('s-min-split').value.trim() || '1M',
    piece_retry_wait: Number(document.getElementById('s-retry').value || 2),
    max_tries: Number(document.getElementById('s-tries').value || 8),
    connect_timeout: Number(document.getElementById('s-ctimeout').value || 15),
    tracker_timeout: Number(document.getElementById('s-ttimeout').value || 15),
    bt_request_peer_speed_limit: document.getElementById('s-peer-speed').value.trim() || '200K',
    bt_max_open_files: Number(document.getElementById('s-open-files').value || 256),
    bt_metadata_timeout: Number(document.getElementById('s-meta-to').value || 90),
    seed_time: Number(document.getElementById('s-seed-time').value || 0),
    proxy_url: document.getElementById('s-proxy').value.trim(),
    net_interface: document.getElementById('s-iface').value.trim(),
    user_agent: document.getElementById('s-ua').value.trim() || 'KYOKO/2.0',
    tor_socks5_proxy: document.getElementById('s-tor-proxy').value.trim(),
    doh_url: document.getElementById('s-doh').value.trim(),
    require_crypto: document.getElementById('s-crypto').checked,
    enable_dht: document.getElementById('s-dht').checked,
    enable_dht6: document.getElementById('s-dht6').checked,
    enable_pex: document.getElementById('s-pex').checked,
    enable_lpd: document.getElementById('s-lpd').checked,
    auto_refresh_trackers: document.getElementById('s-auto-tr').checked,
    optimize_concurrent_downloads: document.getElementById('s-opt-conc').checked,
    save_metadata: document.getElementById('s-save-meta').checked,
    check_integrity: document.getElementById('s-check-int').checked,
    privacy_mask_ip: document.getElementById('s-mask-ip').checked,
    privacy_kill_switch: document.getElementById('s-kill-switch').checked,
    disable_dht_when_anon: document.getElementById('s-disable-dht-anon').checked,
    ephemeral_mode: document.getElementById('s-ephemeral').checked,
    webtorrent_enabled: document.getElementById('s-webtorrent').checked,
    lan_allowed_ips: document.getElementById('s-lan-ips').value.trim(),
    lan_port: Number(document.getElementById('s-lan-port').value || 6888),
    blocked_extensions: document.getElementById('s-blocked-ext').value.trim(),
    search_rate_limit: Number(document.getElementById('s-rate-search').value || 60),
    api_rate_limit: Number(document.getElementById('s-rate-api').value || 300),
    auto_cat_rules: rules,
    lan_enabled: document.getElementById('s-lan').checked,
    malware_guard: document.getElementById('s-malware').checked,
    strict_origin_guard: document.getElementById('s-origin').checked,
    csp_strict: document.getElementById('s-csp').checked,
    security_audit_enabled: document.getElementById('s-audit').checked,
    https_trackers_only: document.getElementById('s-https-tr').checked,
    developer_mode: document.getElementById('s-dev').checked
  }};

  const res = await api('settings', payload);
  if (res.ok) {{
    document.documentElement.setAttribute('data-theme', payload.theme);
    window.KYOKO_TIME_FORMAT = payload.time_format;
    try {{
      localStorage.setItem('kyoko-theme', payload.theme);
      localStorage.setItem('kyoko-time-format', payload.time_format);
      localStorage.setItem('kyoko-density', payload.card_detail_level);
      localStorage.setItem('kyoko-show-path', payload.show_saved_path_on_cards ? '1' : '0');
      localStorage.setItem('kyoko-save-btn-mode', payload.show_save_to_device_btn);
    }} catch (e) {{}}
    if (window.kyokoApplyDisplayPrefs) window.kyokoApplyDisplayPrefs(payload);
    initialSnap = JSON.stringify(readForm());
    checkDirty();
    toast('Settings saved');
  }} else toast(res.error || 'Could not save settings', true);
}}

function testNotifyChime() {{
  try {{
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.type = 'sine';
    osc.frequency.setValueAtTime(660, ctx.currentTime);
    osc.frequency.exponentialRampToValueAtTime(880, ctx.currentTime + 0.14);
    gain.gain.setValueAtTime(0.08, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.35);
    osc.connect(gain); gain.connect(ctx.destination);
    osc.start(); osc.stop(ctx.currentTime + 0.36);
    toast('Played test chime');
  }} catch (e) {{ toast('Audio unavailable in this browser', true); }}
}}

function requestDesktopNotif(enabled) {{
  if (enabled && 'Notification' in window && Notification.permission === 'default') {{
    Notification.requestPermission();
  }}
}}

async function refreshLists() {{
  const res = await api('settings', {{}});
  const st = res.settings || {{}};
  const cs = st.custom_search_urls || [];
  document.getElementById('cs-list').innerHTML = cs.map(c =>
    `<div class="subitem"><span><strong>${{esc(c.name)}}</strong> — <code class="mono">${{esc(c.url)}}</code></span><button type="button" class="btn sm danger" onclick="removeCustomSearch('${{esc(c.id)}}')">Remove</button></div>`
  ).join('') || '<div class="muted" style="font-size:12.5px;">No custom search sources added.</div>';

  const rss = st.rss_feeds || [];
  document.getElementById('rss-list').innerHTML = rss.map(r =>
    `<div class="subitem"><span><strong>${{esc(r.name)}}</strong> — <code class="mono">${{esc(r.url)}}</code></span><button type="button" class="btn sm danger" onclick="removeRssFeed('${{esc(r.id)}}')">Remove</button></div>`
  ).join('') || '<div class="muted" style="font-size:12.5px;">No RSS feeds configured.</div>';
}}

async function addCustomSearch() {{
  const name = document.getElementById('cs-name').value.trim();
  const url = document.getElementById('cs-url').value.trim();
  if (!url) {{ toast('Enter a custom search URL', true); return; }}
  const res = await api('action', {{ action: 'add_custom_search', name: name || 'Custom', url }});
  if (res.ok) {{ document.getElementById('cs-name').value = ''; document.getElementById('cs-url').value = ''; refreshLists(); toast('Custom source added'); }}
  else toast(res.error || 'Failed to add source', true);
}}
async function removeCustomSearch(id) {{
  const res = await api('action', {{ action: 'remove_custom_search', id }});
  if (res.ok) {{ refreshLists(); toast('Removed source'); }}
}}
async function addRssFeed() {{
  const name = document.getElementById('rss-name').value.trim();
  const url = document.getElementById('rss-url').value.trim();
  const pattern = document.getElementById('rss-pat').value.trim();
  if (!url) {{ toast('Enter an RSS feed URL', true); return; }}
  const res = await api('action', {{ action: 'add_rss', name: name || 'RSS Feed', url, pattern }});
  if (res.ok) {{ document.getElementById('rss-name').value = ''; document.getElementById('rss-url').value = ''; document.getElementById('rss-pat').value = ''; refreshLists(); toast('RSS feed added'); }}
  else toast(res.error || 'Failed to add RSS feed', true);
}}
async function removeRssFeed(id) {{
  const res = await api('action', {{ action: 'remove_rss', feed_id: id }});
  if (res.ok) {{ refreshLists(); toast('Removed RSS feed'); }}
}}
async function pollRssNow() {{
  const res = await api('action', {{ action: 'poll_rss' }});
  toast(res.ok ? ('Polled RSS feeds (' + (res.added || 0) + ' added)') : (res.error || 'Poll failed'), !res.ok);
}}

async function openDirBrowser() {{
  document.getElementById('dir-modal').classList.add('open');
  await browseDir(document.getElementById('s-dir').value.trim());
}}
function closeDirBrowser() {{ document.getElementById('dir-modal').classList.remove('open'); }}
async function browseDir(p) {{
  const res = await api('action', {{ action: 'browse_dir', path: p, include_files: false }});
  if (!res.ok) {{ toast(res.error || 'Could not browse directory', true); return; }}
  dirCurPath = res.current || '';
  dirParPath = res.parent || '';
  document.getElementById('dir-cur').textContent = dirCurPath;
  document.getElementById('dir-up-btn').disabled = !dirParPath || dirParPath === dirCurPath;
  document.getElementById('dir-list').innerHTML = (res.dirs || []).map(d =>
    `<button type="button" class="btn" style="justify-content:flex-start;" onclick="browseDir(${{JSON.stringify(d.path)}})">📁 ${{esc(d.name)}}</button>`
  ).join('') || '<div class="muted">No subdirectories</div>';
}}
function dirBrowseParent() {{ if (dirParPath) browseDir(dirParPath); }}
function selectDirCurrent() {{ document.getElementById('s-dir').value = dirCurPath; checkDirty(); closeDirBrowser(); }}

async function openLogsModal() {{
  document.getElementById('logs-modal').classList.add('open');
  document.getElementById('logs-pre').textContent = 'Loading logs...';
  const res = await api('action', {{ action: 'get_logs' }});
  document.getElementById('logs-pre').textContent = (res.logs || []).join('\\n') || 'No log entries.';
}}
function closeLogsModal() {{ document.getElementById('logs-modal').classList.remove('open'); }}

async function exportSettingsJson() {{
  const res = await api('action', {{ action: 'export_settings' }});
  if (!res.ok) {{ toast(res.error || 'Export failed', true); return; }}
  const blob = new Blob([JSON.stringify(res.config || res, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'kyoko-settings.json';
  a.click();
  toast('Exported settings JSON');
}}
async function importSettingsJson(files) {{
  if (!files || !files.length) return;
  try {{
    const txt = await files[0].text();
    const cfg = JSON.parse(txt);
    const res = await api('action', {{ action: 'import_settings', config: cfg }});
    if (res.ok) {{ toast('Imported settings — reloading'); setTimeout(() => location.reload(), 600); }}
    else toast(res.error || 'Import failed', true);
  }} catch (e) {{ toast('Invalid JSON file', true); }}
}}

async function exportE2eeVault() {{
  const passphrase = (document.getElementById('e2ee-pass').value || '').trim();
  if (!passphrase) {{ toast('Enter a vault passphrase first', true); return; }}
  const res = await api('action', {{ action: 'export_e2ee_backup', passphrase }});
  if (!res.ok) {{ toast(res.error || 'Vault export failed', true); return; }}
  const blob = new Blob([JSON.stringify(res.vault || res, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'kyoko-vault.json';
  a.click();
  toast('Encrypted vault exported');
}}
async function importE2eeVault(files) {{
  if (!files || !files.length) return;
  const passphrase = (document.getElementById('e2ee-pass').value || '').trim();
  if (!passphrase) {{ toast('Enter the vault passphrase first', true); return; }}
  try {{
    const vault = JSON.parse(await files[0].text());
    const res = await api('action', {{ action: 'import_e2ee_backup', vault, passphrase }});
    if (res.ok) {{ toast('Vault restored — reloading'); setTimeout(() => location.reload(), 600); }}
    else toast(res.error || 'Vault restore failed', true);
  }} catch (e) {{ toast('Invalid vault file', true); }}
}}

function openDangerConfirm(kind) {{
  _dangerKind = kind;
  const modal = document.getElementById('danger-confirm-modal');
  const titleEl = document.getElementById('dc-title').querySelector('span');
  const descEl = document.getElementById('dc-desc');
  const phraseEl = document.getElementById('dc-phrase');
  const inp = document.getElementById('dc-input');
  const btn = document.getElementById('dc-confirm-btn');
  const btnLbl = document.getElementById('dc-btn-label');
  if (kind === 'delete_data') {{
    _dangerPhrase = 'DELETE USER DATA';
    titleEl.textContent = 'Delete All User Data';
    descEl.textContent = 'Permanently deletes transfer history, search history, saved uploads, temporary ZIPs, and session logs. Completed downloads in your Download Folder are preserved.';
    btnLbl.textContent = 'Delete User Data';
  }} else {{
    _dangerPhrase = 'RESET SETTINGS';
    titleEl.textContent = 'Reset Settings to Defaults';
    descEl.textContent = 'Restores every KYOKO setting back to factory defaults.';
    btnLbl.textContent = 'Reset Settings';
  }}
  phraseEl.textContent = _dangerPhrase;
  inp.value = '';
  btn.disabled = true;
  modal.classList.add('open');
  setTimeout(() => inp.focus(), 40);
}}
function closeDangerConfirm() {{
  document.getElementById('danger-confirm-modal')?.classList.remove('open');
  _dangerKind = null;
}}
function checkDangerInput() {{
  const v = (document.getElementById('dc-input').value || '').trim();
  document.getElementById('dc-confirm-btn').disabled = v !== _dangerPhrase;
}}
async function executeDangerConfirm() {{
  const act = _dangerKind === 'delete_data' ? 'delete_all_user_data' : 'reset_settings';
  const res = await api('action', {{ action: act }});
  closeDangerConfirm();
  if (res.ok) {{ toast('Completed — reloading'); setTimeout(() => location.reload(), 600); }}
  else toast(res.error || 'Action failed', true);
}}
async function panicWipeNow() {{
  const res = await api('action', {{ action: 'panic_wipe' }});
  toast(res.ok ? 'Panic wipe completed' : (res.error || 'Failed'), !res.ok);
}}

refreshLists();
"""
    return _shell("Settings", "settings", body, script, default_theme=theme, time_format=tf)


def render_help_page(default_theme="dark"):
    guides = [
        ("01", "clay", "Getting Started & Queue", "Add magnets, info-hashes, or .torrent URLs, inspect files, and manage parallel transfers.", "/dashboard",
         ["Paste multiple magnet URIs or drop .torrent files directly into the Dashboard", "Use always-on regex search in the queue toolbar and inspector drawers", "Select individual files inside multi-file torrents before downloading"]),
        ("02", "olive", "Upload & Create Torrents", "Package any local file or folder into a .torrent and Magnet URI and seed it immediately.", "/upload",
         ["Drag and drop files or browse local directories on your machine", "Pick Auto or custom piece sizes from 256 KB to 16 MB", "Manage published torrents with regex filtering and instant magnet copy"]),
        ("03", "sky", "Settings, Speeds & Privacy", "Tune global speed limits, sequential defaults, start-paused defaults, and anonymity.", "/settings",
         ["Switch between Standard and Advanced controls with one dynamic toggle", "Enable Sequential or Start Paused by default for new transfers", "Export or restore encrypted E2EE settings vaults anytime"]),
        ("04", "cactus", "History & Security Audits", "Review completed transfers, prune date ranges, and run SHA-512 malware scans.", "/history",
         ["Filter transfer history by category, status, or regex pattern", "Zip and download completed files directly from History or Dashboard", "Inspect SHA-512 checksums and RSA-2048 signatures"]),
    ]

    featured = guides[0]
    feat_lis = "".join(f'<li>{icon("check_circle", "ico-sm")}<span>{_h.escape(t)}</span></li>' for t in featured[5])
    feat_html = f"""
    <a href="{featured[4]}" class="guide-feature" data-tint="{featured[1]}" data-guide>
      <div>
        <span class="docs-pill" data-tint="{featured[1]}">Quick Start</span>
        <h3>{_h.escape(featured[2])}</h3>
        <p>{_h.escape(featured[3])}</p>
        <div style="display:inline-flex;align-items:center;gap:6px;margin-top:16px;font-size:13.5px;font-weight:500;color:var(--fg);">
          <span>Open Dashboard</span>{icon("chevron_right", "ico-sm")}
        </div>
      </div>
      <ul>{feat_lis}</ul>
    </a>"""

    rows_html = []
    for num, tint, title, desc, href, _ in guides:
        rows_html.append(f"""
        <li>
          <a href="{href}" class="guide-row" data-guide>
            <span class="guide-num" data-tint="{tint}">{num}</span>
            <div>
              <h3>{_h.escape(title)}</h3>
              <p>{_h.escape(desc)}</p>
            </div>
            {icon("chevron_right", "ico-sm")}
          </a>
        </li>""")

    faqs = [
        ("How does regex search work across KYOKO?", "Regex matching is always enabled across Queue, Upload, History, Settings, and Search Torrents. Invalid regex characters automatically fall back to literal matching so typing never fails."),
        ("Where do I configure Sequential or Start Paused defaults?", "Open Settings → Transfers & Queue and toggle Sequential piece download by default or Start paused by default."),
        ("How are my local sessions protected?", "KYOKO binds to 127.0.0.1 with an HttpOnly SameSite=Strict session cookie, strict origin verification, and per-session API tokens."),
        ("How do I back up my settings and RSS feeds?", "Open Settings → Backup, Logs & Data Reset to export plain JSON or an encrypted E2EE vault."),
    ]
    faq_html = "".join(
        f'<details><summary>{_h.escape(q)}</summary><p>{_h.escape(a)}</p></details>' for q, a in faqs
    )

    body = f"""
  <div class="help-hero">
    <div>
      <h1>Help &amp; Documentation</h1>
      <p>Guides for queueing transfers, creating torrents, configuring privacy controls, and using regex search.</p>
    </div>
    <div class="search-field">
      {icon("search", "ico s-ico")}
      <input id="help-search" class="input" type="search" placeholder="Filter guides &amp; FAQ (regex active)..." aria-label="Search help" oninput="filterHelp()">
    </div>
  </div>

  {feat_html}

  <ul class="guide-list">{"".join(rows_html)}</ul>

  <section style="margin-top:12px;">
    <h2 style="font-family:var(--font-serif);font-size:24px;font-weight:400;margin-bottom:8px;">Frequently Asked Questions</h2>
    <div class="docs-faq">{faq_html}</div>
  </section>

  <div class="doc-pager">
    <a href="/privacy" class="doc-pager-card">
      <div><span>Legal</span><strong>Privacy Policy</strong></div>
      {icon("chevron_right", "ico-sm")}
    </a>
    <a href="/terms" class="doc-pager-card">
      <div><span>Legal</span><strong>Terms of Service</strong></div>
      {icon("chevron_right", "ico-sm")}
    </a>
  </div>
"""

    script = """
function filterHelp() {
  var q = (document.getElementById('help-search').value || '').trim();
  document.querySelectorAll('[data-guide], .docs-faq details').forEach(function(el) {
    var match = !q || window.kyokoMatch(el.textContent || '', q);
    el.style.display = match ? '' : 'none';
  });
}
"""
    return _shell("Help", "help", body, script, default_theme=default_theme)


def _render_legal_doc(kind, title, lede, tint, facts, sections, other, default_theme="dark"):
    def tab(href, ico, lbl, on):
        aria = ' aria-current="page"' if on else ""
        return f'<a href="{href}"{aria}>{icon(ico, "ico-sm")}<span>{_h.escape(lbl)}</span></a>'

    tabs_html = f"""
    <nav class="legal-tabs" aria-label="Legal documents">
      {tab("/privacy", "shield", "Privacy Policy", kind == "privacy")}
      {tab("/terms", "files", "Terms of Service", kind == "terms")}
      {tab("/help", "help", "Help & Guides", False)}
    </nav>"""

    facts_html = "".join(
        f"""
        <div class="legal-fact" data-tint="{ft}" role="listitem">
          <span class="tile">{icon(fi, "ico")}</span>
          <h3>{_h.escape(fh)}</h3>
          <p>{_h.escape(fp)}</p>
        </div>"""
        for fi, ft, fh, fp in facts
    )

    toc_links = "".join(f'<a href="#{sid}">{i + 1}. {_h.escape(st)}</a>' for i, (sid, st, _) in enumerate(sections))
    toc_bullets = "".join(f'<li><a href="#{sid}">{i + 1}. {_h.escape(st)}</a></li>' for i, (sid, st, _) in enumerate(sections))

    sec_html = "".join(
        f"""
        <section id="{sid}" class="legal-sec">
          <div class="legal-num" aria-hidden="true">{i + 1}</div>
          <div class="legal-text">
            <h2>{_h.escape(st)}</h2>
            {sh}
          </div>
        </section>"""
        for i, (sid, st, sh) in enumerate(sections)
    )

    body = f"""
  <nav class="docs-crumbs" aria-label="Breadcrumb">
    <a href="/help">Help</a>
    {icon("chevron_right", "ico-sm")}
    <span aria-current="page">{_h.escape(title)}</span>
  </nav>

  <header class="docs-head" data-tint="{tint}">
    <span class="docs-logo-badge" aria-hidden="true"><img src="{KYOKO_LOGO_DATA_URI}" alt="" width="30" height="30"></span>
    <div class="docs-head-body">
      <h1>{_h.escape(title)}</h1>
      <p class="docs-head-sub">{_h.escape(lede)}</p>
      <div class="docs-head-meta">
        <span class="docs-pill" data-tint="{tint}">Legal</span>
        <span>Self-hosted &amp; local</span>
      </div>
      {tabs_html}
    </div>
  </header>

  <p class="legal-facts-title">In plain English</p>
  <div class="legal-facts" role="list">{facts_html}</div>

  <div class="docs-grid legal">
    <nav class="docs-toc" aria-label="Contents">
      <div class="docs-toc-label">Contents</div>
      {toc_links}
    </nav>

    <article class="legal-body">
      <details class="docs-toc-m">
        <summary><span>Contents</span>{icon("chevron_down", "ico-sm")}</summary>
        <div style="padding:4px 12px 12px;">
          <ul class="docs-toc-bullets">{toc_bullets}</ul>
        </div>
      </details>
      {sec_html}
    </article>
  </div>

  <div class="doc-pager">
    <a href="/help" class="doc-pager-card">
      <div><span>Documentation</span><strong>Help &amp; Guides</strong></div>
      {icon("chevron_right", "ico-sm")}
    </a>
    <a href="{other[0]}" class="doc-pager-card">
      <div><span>Read next</span><strong>{_h.escape(other[1])}</strong></div>
      {icon("chevron_right", "ico-sm")}
    </a>
  </div>
"""
    return _shell(title, kind, body, default_theme=default_theme)


def render_privacy_page(default_theme="dark"):
    facts = [
        ("lock", "olive", "Local-only storage", "Settings, transfer history, and session logs live only on your machine."),
        ("cookie", "clay", "Zero tracking cookies", "Only a single HttpOnly SameSite=Strict session cookie is used for auth."),
        ("shield_check", "sky", "No telemetry beacons", "KYOKO never phones home or sends analytics to external servers."),
    ]
    sections = [
        ("data-stored", "Data Stored Locally",
         "<p>KYOKO stores your preferences, queue state, transfer history, and custom search URLs locally inside your user configuration directory. Nothing is uploaded to third-party cloud databases unless you explicitly export a backup.</p>"),
        ("cookies-auth", "Cookies &amp; Session Security",
         "<p>The local web server sets one <code class=\"mono\">HttpOnly; SameSite=Strict</code> session cookie (<code class=\"mono\">kyoko_session</code>) when you authenticate. No advertising, analytics, or cross-site cookies are ever created.</p>"),
        ("network-requests", "External Network Requests",
         "<p>External requests happen only when you add torrents, connect to peers/trackers, poll configured RSS feeds, or query torrent search endpoints. You can route traffic through a SOCKS5 proxy or enable anonymous mode in Settings.</p>"),
        ("data-deletion", "Deleting Your Data",
         "<p>You can clear history, remove uploads, or delete all user data anytime from Settings → Backup, Logs &amp; Data Reset.</p>"),
    ]
    return _render_legal_doc(
        "privacy",
        "Privacy Policy",
        "How KYOKO handles local workspace data, session cookies, and peer-to-peer network traffic.",
        "sky",
        facts,
        sections,
        ("/terms", "Terms of Service"),
        default_theme=default_theme,
    )


def render_terms_page(default_theme="dark"):
    facts = [
        ("shield", "clay", "Your responsibility", "You are solely responsible for the content you download, seed, and share."),
        ("cpu", "olive", "Self-hosted software", "KYOKO runs locally on your own hardware without hosted accounts."),
        ("info", "sky", "No warranty", "Provided as-is without guarantees of uptime, tracker availability, or peer speeds."),
    ]
    sections = [
        ("acceptable-use", "Acceptable &amp; Lawful Use",
         "<p>KYOKO is a general-purpose BitTorrent client and torrent creation tool. You agree to use it only for lawful transfers and content you have the right to download, distribute, or seed.</p>"),
        ("local-control", "Local Execution &amp; Security",
         "<p>You are responsible for securing access to the machine running KYOKO, especially if you enable optional LAN access in Settings.</p>"),
        ("malware-scanning", "Safety &amp; Integrity Checks",
         "<p>Built-in SHA-512 scans and extension filters are best-effort safeguards and do not replace OS-level antivirus protection or verifying file provenance.</p>"),
        ("liability", "Disclaimer of Warranty",
         "<p>The software is provided &ldquo;as is&rdquo;, without warranty of any kind, express or implied.</p>"),
    ]
    return _render_legal_doc(
        "terms",
        "Terms of Service",
        "Terms governing your use of the KYOKO BitTorrent client and web workspace.",
        "clay",
        facts,
        sections,
        ("/privacy", "Privacy Policy"),
        default_theme=default_theme,
    )


def render_not_found_page(bad_path, default_theme="dark"):
    body = f"""
  <div class="panel" style="max-width:540px;margin:48px auto;text-align:center;padding:40px 28px;">
    <div style="font-family:var(--font-serif);font-size:48px;color:var(--accent);line-height:1;">404</div>
    <h1 style="font-family:var(--font-serif);font-size:26px;font-weight:400;margin-top:10px;">Page not found</h1>
    <p class="muted" style="margin-top:8px;font-size:14.5px;">No route matches <code class="mono">{_h.escape(str(bad_path or '/'))}</code>.</p>
    <div style="display:flex;gap:10px;justify-content:center;margin-top:22px;">
      <a href="/" class="btn primary">{icon("home", "ico-sm")}<span>Home</span></a>
      <a href="/dashboard" class="btn">{icon("activity", "ico-sm")}<span>Dashboard</span></a>
    </div>
  </div>"""
    return _shell("Not Found", "home", body, default_theme=default_theme)
