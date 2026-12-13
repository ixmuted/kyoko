# kyoko/ui_docs.py — Support Center (support.claude.com style) and Editorial Legal/Security
# pages (anthropic.com/legal style) with live search, sticky TOC, and 5-column metadata strip.

import html as html_lib

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

DOCS_CSS = """<style>
.help-wrap { max-width: 1120px; margin: 0 auto; padding: 0 24px 80px; }
@media (max-width: 640px) { .help-wrap { padding: 0 16px 64px; } }
.help-hero { max-width: 680px; margin: 0 auto; padding: 56px 0 40px; text-align: center; }
.help-hero h1 {
  font-family: var(--font-serif); font-size: clamp(2rem, 4vw, 2.75rem); font-weight: 500;
  letter-spacing: -0.02em; color: var(--ink-primary, var(--fg)); margin: 0 0 22px;
}
.help-search {
  display: flex; align-items: center; gap: 10px; height: 48px; padding: 0 14px;
  max-width: 560px; margin: 0 auto; border-radius: var(--rad-lg, 12px);
  background: var(--bg-surface, var(--bg-surface-0));
  border: 1px solid var(--border-subtle, rgba(255, 255, 255, 0.12));
  transition: border-color 150ms ease, box-shadow 150ms ease;
}
.help-search:focus-within {
  border-color: var(--border-strong, var(--border-medium));
  box-shadow: 0 0 0 3px rgba(255, 255, 255, 0.04);
}
.help-search .hs-ico { color: var(--ink-muted, var(--fg-3)); display: inline-flex; flex-shrink: 0; }
.help-search input {
  flex: 1 1 auto; min-width: 0; border: 0; outline: 0; background: transparent;
  color: var(--ink-primary, var(--fg)); font-size: 14.5px;
}
.help-search .hs-clear {
  display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px;
  border-radius: 50%; color: var(--ink-muted, var(--fg-3)); opacity: 0.8;
}
.help-search .hs-clear:hover { background: var(--bg-surface-2, var(--hover)); color: var(--ink-primary, var(--fg)); }
.help-search .hs-kbd {
  font-size: 11px; color: var(--ink-muted, var(--fg-3)); padding: 3px 7px; border-radius: 5px;
  border: 1px solid var(--border-hairline, var(--border-subtle)); background: var(--bg-surface-2, var(--bg-surface-1));
}
.help-cards {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin: 0 0 48px;
}
@media (max-width: 860px) { .help-cards { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 580px) { .help-cards { grid-template-columns: 1fr; } }
.help-card {
  display: flex; flex-direction: column; gap: 10px; padding: 22px; text-decoration: none;
  background: var(--bg-surface, var(--bg-surface-0));
  border: 1px solid var(--border-hairline, var(--border-subtle));
  border-radius: var(--rad-lg, 12px);
  transition: background-color 150ms ease, border-color 150ms ease;
}
.help-card:hover { background: var(--bg-surface-2, var(--bg-surface-1)); border-color: var(--border-strong, var(--border-medium)); }
.help-card-ico { color: var(--ink-secondary, var(--fg-2)); display: inline-flex; }
.help-card h2 {
  font-family: var(--font-serif); font-size: 17.5px; font-weight: 500;
  color: var(--ink-primary, var(--fg)); margin: 0;
}
.help-card p { font-size: 13px; line-height: 1.52; color: var(--ink-secondary, var(--fg-3)); margin: 0; }
.help-body {
  display: grid; grid-template-columns: 200px minmax(0, 1fr) 190px; gap: 36px; align-items: start;
  padding-top: 28px; border-top: 1px solid var(--border-hairline, var(--border-subtle));
}
@media (max-width: 1040px) { .help-body { grid-template-columns: minmax(0, 1fr) 190px; } .help-left { display: none; } }
@media (max-width: 840px) { .help-body { grid-template-columns: 1fr; } .help-right { display: none; } }
.help-left, .help-right .toc { position: sticky; top: calc(var(--topbar-h, 56px) + 20px); }
.help-nav-title {
  font-size: 11px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.06em;
  color: var(--ink-muted, var(--fg-3)); margin-bottom: 10px;
}
.help-left nav { display: flex; flex-direction: column; gap: 2px; }
.help-left a {
  font-size: 13.5px; color: var(--ink-secondary, var(--fg-3)); padding: 7px 10px;
  border-radius: var(--rad-md, 8px); text-decoration: none;
  transition: background-color 140ms ease, color 140ms ease;
}
.help-left a:hover, .help-left a.on { background: var(--bg-surface-2, var(--hover)); color: var(--ink-primary, var(--fg)); }
.help-right .toc { border-left: 1px solid var(--border-hairline, var(--border-subtle)); padding-left: 12px; }
.help-right .toc a { border-left: 0; padding: 5px 8px; }
.help-right .toc a.on { color: var(--ink-primary, var(--fg)); font-weight: 500; background: var(--bg-surface-2, var(--hover)); }

/* ---------- Editorial Legal & Security Pages (anthropic.com/legal) ---------- */
.legal-wrap { max-width: 720px; margin: 0 auto; padding: 44px 24px 96px; }
@media (max-width: 640px) { .legal-wrap { padding: 28px 16px 72px; } }
.legal-top {
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
  margin-bottom: 18px;
}
.legal-back {
  font-size: 13px; color: var(--ink-secondary, var(--fg-3)); text-decoration: none;
  transition: color 140ms ease;
}
.legal-back:hover { color: var(--ink-primary, var(--fg)); }
.legal-switch { display: inline-flex; gap: 14px; font-size: 13px; color: var(--ink-muted, var(--fg-3)); }
.legal-switch a { text-decoration: none; transition: color 140ms ease; }
.legal-switch a:hover, .legal-switch a.active { color: var(--ink-primary, var(--fg)); font-weight: 500; }
.legal-title {
  font-family: var(--font-sans); font-size: clamp(2rem, 4vw, 2.75rem); font-weight: 700;
  letter-spacing: -0.025em; line-height: 1.12; color: var(--ink-primary, var(--fg)); margin: 0 0 28px;
}
.legal-meta {
  display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 14px;
  padding: 14px 0 22px; border-top: 1px solid var(--border-hairline, var(--border-subtle));
}
@media (max-width: 760px) { .legal-meta { grid-template-columns: repeat(3, minmax(0, 1fr)); } }
@media (max-width: 480px) { .legal-meta { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
.legal-meta-k { font-size: 11px; color: var(--ink-muted, var(--fg-3)); text-transform: uppercase; letter-spacing: 0.04em; margin-bottom: 4px; }
.legal-meta-v { font-size: 13px; color: var(--ink-primary, var(--fg)); font-weight: 500; }
.legal-print {
  font-size: 13px; font-weight: 500; color: var(--ink-primary, var(--fg));
  text-decoration: underline; text-underline-offset: 3px; cursor: pointer; padding: 0;
}
.legal-toc-bar {
  position: sticky; top: var(--topbar-h, 0px); z-index: 25;
  background: var(--bg-canvas, var(--bg));
  border-top: 1px solid var(--border-hairline, var(--border-subtle));
  border-bottom: 1px solid var(--border-hairline, var(--border-subtle));
  margin: 0 0 36px;
}
.legal-toc-btn {
  width: 100%; height: 48px; display: flex; align-items: center; justify-content: space-between;
  font-size: 13.5px; font-weight: 500; color: var(--ink-primary, var(--fg)); text-align: left;
}
.legal-toc-btn svg { color: var(--ink-muted, var(--fg-3)); transition: transform 160ms ease; }
.legal-toc-bar[data-open="true"] .legal-toc-btn svg { transform: rotate(180deg); }
.legal-toc-bar .toc {
  position: absolute; top: calc(100% + 4px); left: 0; right: 0; display: flex; flex-direction: column; gap: 2px;
  padding: 6px; background: var(--bg-surface, var(--bg-surface-0));
  border: 1px solid var(--border-subtle, rgba(255, 255, 255, 0.12));
  border-radius: var(--rad-lg, 12px); box-shadow: var(--shadow-popover, var(--shadow-lg));
  opacity: 0; visibility: hidden; pointer-events: none; transform: translateY(-4px);
  transition: opacity 150ms ease, transform 150ms ease, visibility 150ms;
}
.legal-toc-bar[data-open="true"] .toc { opacity: 1; visibility: visible; pointer-events: auto; transform: translateY(0); }
.legal-toc-bar .toc a {
  display: flex; align-items: center; gap: 10px; padding: 8px 10px; border-radius: var(--rad-md, 8px);
  border-left: 0; font-size: 13.5px; color: var(--ink-secondary, var(--fg-2)); text-decoration: none;
}
.legal-toc-bar .toc a:hover, .legal-toc-bar .toc a.on {
  background: var(--bg-surface-2, var(--hover)); color: var(--ink-primary, var(--fg));
}
.toc-num { font-family: var(--font-mono); font-size: 11.5px; color: var(--ink-muted, var(--fg-3)); }
.legal-prose section { margin-bottom: 38px; scroll-margin-top: calc(var(--topbar-h, 56px) + 64px); }
.legal-prose h2 {
  font-family: var(--font-sans); font-size: 19px; font-weight: 600; letter-spacing: -0.015em;
  color: var(--ink-primary, var(--fg)); margin: 0 0 12px; display: flex; align-items: baseline; gap: 10px;
}
.legal-prose p, .legal-prose li {
  font-family: var(--font-serif); font-size: 16.5px; line-height: 1.62;
  color: var(--ink-primary, var(--fg)); opacity: 0.92; margin-bottom: 12px;
}
.legal-prose ul { padding-left: 20px; margin-bottom: 14px; }
.legal-table {
  width: 100%; border-collapse: collapse; margin: 16px 0 20px; font-family: var(--font-sans);
}
.legal-table th, .legal-table td {
  text-align: left; padding: 12px 14px; vertical-align: top;
  border-bottom: 1px solid var(--border-hairline, var(--border-subtle));
}
.legal-table th {
  font-size: 11.5px; font-weight: 600; text-transform: uppercase; letter-spacing: 0.04em;
  color: var(--ink-muted, var(--fg-3));
}
.legal-table td { font-size: 13.5px; line-height: 1.52; color: var(--ink-secondary, var(--fg-2)); }
.legal-table td:first-child { font-weight: 500; color: var(--ink-primary, var(--fg)); width: 34%; }
.legal-cookie-btn {
  display: inline-flex; align-items: center; gap: 8px; height: 36px; padding: 0 16px;
  border-radius: var(--rad-pill, 9999px); font-family: var(--font-sans); font-size: 13.5px; font-weight: 500;
  background: var(--btn-primary-bg, #faf9f5); color: var(--btn-primary-ink, var(--btn-primary-fg, #141413));
  cursor: pointer; transition: background-color 150ms ease;
}
.legal-cookie-btn:hover { background: var(--btn-primary-hover, #e6e4dc); }
@media print {
  .legal-toc-bar, .legal-switch, .legal-back, .legal-cookie-btn { display: none !important; }
}
</style>"""

DOCS_JS = r"""
(function () {
  var secs = $$('.doc section, .legal-prose section');
  var tocLinks = $$('.toc a');
  var navLinks = $$('.help-left a');
  var curLabel = document.getElementById('legalTocCur');
  function spy() {
    if (!secs.length) return;
    var y = window.scrollY + 140, cur = secs[0];
    secs.forEach(function (s) { if (s.style.display !== 'none' && s.offsetTop <= y) cur = s; });
    var href = cur ? '#' + cur.id : '';
    tocLinks.forEach(function (a) { a.classList.toggle('on', a.getAttribute('href') === href); });
    navLinks.forEach(function (a) { a.classList.toggle('on', a.getAttribute('href') === href); });
    if (curLabel && cur) {
      var activeLink = document.querySelector('.legal-toc-bar .toc a[href="' + href + '"]');
      if (activeLink) curLabel.textContent = activeLink.textContent.trim();
    }
  }
  if (secs.length) { window.addEventListener('scroll', spy, { passive: true }); spy(); }

  var bar = document.getElementById('legalTocBar');
  var btn = document.getElementById('legalTocBtn');
  if (bar && btn) {
    function setOpen(v) {
      bar.setAttribute('data-open', v ? 'true' : 'false');
      btn.setAttribute('aria-expanded', v ? 'true' : 'false');
    }
    btn.addEventListener('click', function (e) { e.stopPropagation(); setOpen(bar.getAttribute('data-open') !== 'true'); });
    tocLinks.forEach(function (a) { a.addEventListener('click', function () { setOpen(false); }); });
    document.addEventListener('click', function (e) { if (!bar.contains(e.target)) setOpen(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setOpen(false); });
  }

  var qInput = document.getElementById('docQ');
  var qClear = document.getElementById('docQClear');
  var qKbd = document.getElementById('docQKbd');
  if (qInput) {
    var cards = $$('[data-search]'), empty = document.getElementById('docEmpty');
    function filterDocs() {
      var val = qInput.value.trim();
      if (qClear) qClear.hidden = !val;
      if (qKbd) qKbd.hidden = !!val;
      var m = typeof makeMatcher === 'function'
        ? makeMatcher(val)
        : function (t) { return !val || String(t || '').toLowerCase().indexOf(val.toLowerCase()) !== -1; };
      var shown = 0;
      secs.forEach(function (s) { var ok = m(s.textContent); s.style.display = ok ? '' : 'none'; if (ok) shown++; });
      tocLinks.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); a.style.display = s && s.style.display === 'none' ? 'none' : ''; });
      navLinks.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); a.style.display = s && s.style.display === 'none' ? 'none' : ''; });
      cards.forEach(function (c) { c.style.display = m(c.getAttribute('data-search')) ? '' : 'none'; });
      if (empty) empty.classList.toggle('hidden', shown > 0);
    }
    qInput.addEventListener('input', filterDocs);
    if (qClear) qClear.addEventListener('click', function () { qInput.value = ''; filterDocs(); qInput.focus(); });
  }
})();
"""


def _code(label, text, cid):
    return (
        f'<div class="doc-code"><div class="doc-code-head"><span>{html_lib.escape(label)}</span>'
        f'<button class="btn sm ghost" type="button" data-copy-target="{cid}">{icon("copy", 14)}<span>Copy</span></button></div>'
        f'<pre id="{cid}">{html_lib.escape(text)}</pre></div>'
    )


def _call(ico, title, text):
    return (
        f'<div class="doc-callout">{icon(ico, 18)}<div><div class="doc-callout-title">{title}</div>'
        f'<div class="doc-callout-text">{text}</div></div></div>'
    )


def _legal_page(active, title, sections):
    links_html = "".join(
        f'<a href="#{sid}"><span class="toc-num">{idx:02d}</span><span>{html_lib.escape(st)}</span></a>'
        for idx, (sid, st, _) in enumerate(sections, 1)
    )
    first_label = f"01 {sections[0][1]}" if sections else "Contents"
    secs_html = "".join(
        f'<section id="{sid}"><h2><span class="toc-num">{idx:02d}</span><span>{html_lib.escape(st)}</span></h2>{body}</section>'
        for idx, (sid, st, body) in enumerate(sections, 1)
    )
    nav_links = "".join(
        f'<a href="{href}" class="{"active" if active == key else ""}">{label}</a>'
        for href, label, key in (("/privacy", "Privacy", "privacy"), ("/terms", "Terms", "terms"), ("/security", "Security", "security"))
    )
    return f"""
<div class="legal-wrap">
  <div class="legal-top">
    <a class="legal-back" href="/">&larr; Back to Kyoko</a>
    <nav class="legal-switch" aria-label="Legal documents">{nav_links}</nav>
  </div>
  <h1 class="legal-title">{html_lib.escape(title)}</h1>
  <div class="legal-meta" aria-label="Document metadata">
    <div><div class="legal-meta-k">Effective</div><div class="legal-meta-v">December 2026</div></div>
    <div><div class="legal-meta-k">Type</div><div class="legal-meta-v">Local Application Policy</div></div>
    <div><div class="legal-meta-k">Audience</div><div class="legal-meta-v">All Users</div></div>
    <div><div class="legal-meta-k">Scope</div><div class="legal-meta-v">Web UI &amp; Extension</div></div>
    <div><div class="legal-meta-k">Print / Save</div><div class="legal-meta-v"><button type="button" class="legal-print" onclick="window.print()">Print page</button></div></div>
  </div>
  <div class="legal-toc-bar" id="legalTocBar" data-open="false">
    <button type="button" class="legal-toc-btn" id="legalTocBtn" aria-expanded="false" aria-controls="legalTocMenu">
      <span id="legalTocCur">{html_lib.escape(first_label)}</span>
      {icon("chevron-down", 16)}
    </button>
    <nav class="toc" id="legalTocMenu" aria-label="On this page">{links_html}</nav>
  </div>
  <article class="legal-prose">{secs_html}</article>
</div>"""


def render_help_page(settings=None, port=8080, token=""):
    port = int(port or 8080)
    sections = [
        ("quickstart", "Getting Started",
         '<p>Kyoko is a local-first Python server that orchestrates native <code class="inline-code">aria2c</code> BitTorrent transfers alongside a browser WebRTC swarm.</p>'
         + _code("Local web workspace", f"python3 kyoko.py --daemon --port {port}", "c1")
         + _code("Interactive Terminal TUI", "python3 kyoko.py", "c1b")
         + f'<p>Open <code class="inline-code">http://127.0.0.1:{port}/dashboard</code> once running. Press <kbd>Ctrl+K</kbd> anywhere to open the Command Palette.</p>'),
        ("webrtc", "Engine & Speed",
         '<p>Configure how Kyoko and the browser extension route transfers in <a href="/settings">Settings &rarr; Engine</a>:</p>'
         '<ul>'
         '<li><strong>Auto (Default)</strong> &mdash; uses native <code class="inline-code">aria2c</code> when your local daemon is reachable, falling back to browser WebRTC when offline.</li>'
         '<li><strong>Normal</strong> &mdash; routes transfers strictly through the local <code class="inline-code">aria2c</code> daemon.</li>'
         '<li><strong>WebRTC</strong> &mdash; runs peer signaling directly in the browser without requiring a terminal daemon.</li>'
         '<li><strong>Both</strong> &mdash; keeps native BitTorrent and WebRTC active simultaneously.</li>'
         '</ul>'),
        ("extension", "Browser Extension",
         '<p>Load the <code class="inline-code">extension/</code> directory as an unpacked extension in Chrome, Edge, or Brave. Opening your local Hub automatically pairs the loopback token and syncs your engine mode.</p>'
         '<ul>'
         '<li><strong>Magnet Interception</strong> &mdash; capture clicked <code class="inline-code">magnet:</code> links on any tab and send them directly to Kyoko.</li>'
         '<li><strong>Unified Popup Search</strong> &mdash; query public indexes or paste a custom index URL directly into the popup search bar and press <kbd>Enter</kbd>.</li>'
         '</ul>'),
        ("upload", "Creating & Seeding",
         '<p>Open <a href="/upload">Upload</a> to package local files or folders into a standard <code class="inline-code">.torrent</code> file and magnet URI. Expand <strong>Advanced options</strong> to configure piece size, private flags, or custom tracker lists.</p>'),
        ("colab", "Google Colab & Drive",
         '<p>Run Kyoko inside Google Colab to download into the cloud VM and sync completed transfers to Google Drive:</p>'
         + _code("Google Colab cell", "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py", "c2")
         + '<p>Desktop-only controls are disabled automatically in Colab; use the inline Drive sync and browser download actions instead.</p>'),
        ("privacy-security", "Privacy & Security",
         '<p>Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> by default, guards every API call with <code class="inline-code">X-Kyoko-Token</code> and same-origin checks, and offers post-download SHA-512 verification. Read the full <a href="/privacy">Privacy Policy</a> and <a href="/security">Security Architecture</a>.</p>'),
        ("troubleshooting", "Troubleshooting",
         '<h3>Stuck on &ldquo;Fetching metadata&rdquo;</h3><p>The magnet has no reachable peers yet. Confirm DHT is enabled in Settings or try a source with more seeders.</p>'
         '<h3>Extension shows local hub offline</h3><p>Verify <code class="inline-code">python3 kyoko.py --daemon --port ' + str(port) + '</code> is running, check the port in the extension Settings tab, and save connection.</p>'
         + _call("info", "Port already in use?", f"Start Kyoko on an alternate port with python3 kyoko.py --daemon --port {port + 1} and update the extension port.")),
    ]
    cards = [
        ("quickstart", "zap", "Getting Started", "Launch the local daemon, add your first magnet, or run in Colab."),
        ("webrtc", "cpu", "Engine & Speed", "Tune aria2c limits and switch between Normal, WebRTC, or Auto."),
        ("extension", "globe", "Browser Extension", "Auto-pair the local token, intercept magnets, and search from any tab."),
        ("upload", "upload", "Creating & Seeding", "Package files or folders into .torrent files with custom trackers."),
        ("privacy-security", "shield-check", "Privacy & Security", "Loopback isolation, rotating session tokens, and SHA-512 checks."),
        ("troubleshooting", "info", "Troubleshooting", "Resolve metadata stalls, offline daemon states, and port conflicts."),
    ]
    cards_html = "".join(
        f'<a class="help-card" href="#{sid}" data-search="{html_lib.escape(t + " " + d)}">'
        f'<span class="help-card-ico">{icon(ic, 18)}</span>'
        f'<h2>{t}</h2><p>{d}</p></a>'
        for sid, ic, t, d in cards
    )
    left_nav = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    toc_links = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    secs_html = "".join(f'<section id="{sid}"><h2>{html_lib.escape(st)}</h2>{body}</section>' for sid, st, body in sections)
    body = f"""
<div class="help-wrap">
  <section class="help-hero">
    <h1>How can we help?</h1>
    <div class="help-search" role="search">
      <span class="hs-ico" aria-hidden="true">{icon("search", 16)}</span>
      <input id="docQ" type="search" placeholder="" aria-label="Search documentation" autocomplete="off">
      <button type="button" class="hs-clear" id="docQClear" aria-label="Clear search" hidden>{icon("x", 14)}</button>
      <kbd class="hs-kbd" id="docQKbd">Ctrl K</kbd>
    </div>
  </section>
  <section class="help-cards" aria-label="Help collections">{cards_html}</section>
  <div class="help-body">
    <aside class="help-left" aria-label="Collections">
      <div class="help-nav-title">Collections</div>
      <nav>{left_nav}</nav>
    </aside>
    <article class="doc">
      {secs_html}
      <div class="empty hidden" id="docEmpty"><h3>No matching articles</h3><p>Try a different keyword or clear the search bar.</p></div>
    </article>
    <aside class="help-right">
      <nav class="toc" aria-label="On this page"><div class="toc-title">On this page</div>{toc_links}</nav>
    </aside>
  </div>
</div>"""
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False, head_extra=DOCS_CSS)


def render_privacy_page(settings=None, port=8080, token=""):
    cookie_table = (
        '<table class="legal-table" aria-label="Cookie and local storage purposes">'
        '<thead><tr><th>Category</th><th>Purpose &amp; Local Behavior</th></tr></thead>'
        '<tbody>'
        '<tr><td>Strictly Necessary</td><td>HttpOnly, <code class="inline-code">SameSite=Strict</code> session cookie (<code class="inline-code">kyoko_session</code>) and loopback auth state required for local API security.</td></tr>'
        '<tr><td>Interface Preferences</td><td>Stores your selected theme, sidebar collapse state, and view density locally in <code class="inline-code">localStorage</code>.</td></tr>'
        '<tr><td>Search History</td><td>Optionally retains recent torrent queries on this device so you can re-run or clear individual chips.</td></tr>'
        '<tr><td>Analytics &mdash; None</td><td>Kyoko collects zero usage telemetry, crash beacons, or behavioral analytics.</td></tr>'
        '<tr><td>Marketing &mdash; None</td><td>Zero advertising identifiers, third-party pixels, or cross-site tracking cookies.</td></tr>'
        '</tbody></table>'
        '<p><button type="button" class="legal-cookie-btn" data-open-cookies>Manage cookie preferences</button></p>'
    )
    sections = [
        ("local-state", "What Kyoko stores locally",
         '<p>Kyoko operates entirely on your own hardware. Configuration, transfer history, custom search URLs, and created <code class="inline-code">.torrent</code> metadata reside on disk under <code class="inline-code">~/.kyoko</code> and are never uploaded to a Kyoko cloud service.</p>'),
        ("network", "On-demand network activity",
         '<p>Outbound requests occur only when you explicitly initiate an action:</p>'
         '<ul><li><strong>Index searches</strong> query the public or custom search endpoint you choose.</li>'
         '<li><strong>BitTorrent and WebRTC swarms</strong> connect directly to trackers and peers, who can observe your IP address unless you route traffic through a VPN or SOCKS5 proxy.</li>'
         '<li><strong>Google Drive</strong> is accessed only when you explicitly mount Drive inside Google Colab.</li></ul>'),
        ("cookies", "Cookies & local storage",
         '<p>Kyoko uses strictly local browser storage to keep your workspace responsive without external accounts or third-party trackers.</p>' + cookie_table),
        ("controls", "Your data controls",
         '<p>You retain complete ownership of local state. Export or import JSON settings, remove individual history entries, rotate your session token, or clear all local traces anytime in <a href="/settings">Settings</a>.</p>'),
    ]
    body = _legal_page("privacy", "Privacy Policy", sections)
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False, head_extra=DOCS_CSS)


def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("use", "Using Kyoko",
         '<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own device or notebook environment. By running Kyoko, you agree to use it in accordance with applicable laws.</p>'),
        ("responsibility", "Responsibility for content",
         '<p>Kyoko does not host, index, or distribute third-party files. Search results originate directly from external indexes or custom endpoints you configure. You are solely responsible for verifying that you hold the right to download, package, or share any content.</p>'),
        ("external", "Third-party services & swarms",
         '<p>Public torrent indexes, BitTorrent trackers, WebRTC signaling relays, and cloud storage providers operate independently of Kyoko and may change availability or terms without notice.</p>'),
        ("warranty", "No warranty & open-source licence",
         '<p>Kyoko is provided &ldquo;as is&rdquo;, without warranty of any kind. The authors are not liable for data loss, bandwidth consumption, or damages resulting from use of the software. Source code is maintained at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p>'),
    ]
    body = _legal_page("terms", "Terms of Service", sections)
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False, head_extra=DOCS_CSS)


def render_security_page(settings=None, port=8080, token=""):
    sections = [
        ("loopback", "Loopback & origin isolation",
         '<p>By default, Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> so the workspace is unreachable from external networks unless you explicitly opt in to LAN access. Every mutating API route verifies <code class="inline-code">X-Kyoko-Token</code> or the <code class="inline-code">kyoko_session</code> cookie alongside strict same-origin checks to block cross-site request forgery.</p>'),
        ("extension-pair", "Extension pairing & token rotation",
         '<p>The companion Chrome extension reads the local session token exclusively from loopback origins (<code class="inline-code">127.0.0.1</code> / <code class="inline-code">localhost</code>) via <code class="inline-code">/api/ext_pair</code>. Rotating your token in Settings immediately invalidates prior credentials.</p>'),
        ("verification", "Post-download SHA-512 verification",
         '<p>Built-in safety checks compute SHA-512 digests and inspect file magic bytes to flag disguised executable headers or risky file extensions before you open downloaded items.</p>'),
        ("wiping", "Encrypted backups & panic wipe",
         '<p>Settings backups can be passphrase-encrypted locally, and Panic Wipe in <a href="/settings">Settings</a> allows immediate, typed-confirmation removal of local history and session credentials.</p>'),
    ]
    body = _legal_page("security", "Security Architecture", sections)
    return page_shell("Security", "security", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False, head_extra=DOCS_CSS)
