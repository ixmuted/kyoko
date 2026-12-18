# kyoko/ui_docs.py — Modernized Help (/help), Privacy (/privacy), Terms (/terms), and Security (/security).
# Zero "← Back to Kyoko" or "Open Workstation" clutter; uses #docTopbar (#docBackBtn + #docSwitchBtn),
# hero cards, collapsible TOC, FAQ accordions, and CSP-safe event listeners.

import html as html_lib

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

E = html_lib.escape

DOCS_JS = r"""
(function () {
  var printBtn = document.getElementById('btnPrintPage');
  if (printBtn) printBtn.addEventListener('click', function () { window.print(); });

  var copyPageBtn = document.getElementById('btnCopyPage');
  if (copyPageBtn) copyPageBtn.addEventListener('click', function () {
    var art = document.querySelector('.doc-sheet');
    if (art && window.copyText) window.copyText(art.innerText).then(function (ok) { if (window.toast) toast(ok ? 'Page text copied' : 'Copy failed', ok ? 'success' : 'error'); });
  });

  var wrap = document.getElementById('docSearch');
  if (wrap) {
    var inp = wrap.querySelector('input'), clr = wrap.querySelector('.clear');
    var cards = $$('[data-doc-item]'), empty = document.getElementById('docEmpty');
    function filter(val) {
      wrap.classList.toggle('has-value', !!val);
      var m = makeMatcher(val), shown = 0;
      cards.forEach(function (c) {
        var ok = m(c.textContent || '');
        c.style.display = ok ? '' : 'none';
        if (ok) shown++;
      });
      if (empty) empty.hidden = shown > 0;
    }
    if (inp) inp.addEventListener('input', function () { filter(inp.value); });
    if (clr) clr.addEventListener('click', function () { inp.value = ''; filter(''); if (window.safeFocus) safeFocus(inp); });
  }
})();
"""


def _code(label, text, cid):
    return (
        f'<div class="doc-code"><div class="doc-code-head"><span>{E(label)}</span>'
        f'<button class="btn sm ghost" type="button" data-copy-target="{cid}">'
        f'{icon("copy", 13)}<span>Copy</span></button></div><pre id="{cid}">{E(text)}</pre></div>'
    )


def _call(ico, title, text):
    return (
        f'<div class="doc-callout">{icon(ico, 17)}<div><div class="doc-callout-title">{E(title)}</div>'
        f'<div class="doc-callout-text">{E(text)}</div></div></div>'
    )


def _legal_page(page_title, active, effective, doc_type, audience, scope, sections):
    numbered = [(f"{i:02d}", sid, st, body) for i, (sid, st, body) in enumerate(sections, 1)]
    toc_links = "".join(
        f'<a href="#{sid}"><span class="doc-toc-num">{num}</span><span>{E(st)}</span></a>'
        for num, sid, st, _ in numbered
    )
    secs_html = "".join(
        f'<section class="doc-section-card" id="{sid}" data-doc-item>'
        f'<h2><span class="doc-sec-num">{num}</span>{E(st)}</h2>{body}</section>'
        for num, sid, st, body in numbered
    )
    return f"""
<div class="doc-sheet">
  <section class="doc-hero-card">
    <div class="doc-hero-badge">{E(doc_type)}</div>
    <h1 class="doc-hero-title">{E(page_title)}</h1>
    <div class="doc-meta-grid" aria-label="Document metadata">
      <div><div class="doc-meta-k">Effective</div><div class="doc-meta-v">{E(effective)}</div></div>
      <div><div class="doc-meta-k">Audience</div><div class="doc-meta-v">{E(audience)}</div></div>
      <div><div class="doc-meta-k">Scope</div><div class="doc-meta-v">{E(scope)}</div></div>
      <div><div class="doc-meta-k">Actions</div><div class="doc-meta-v"><button type="button" class="doc-link-btn" id="btnPrintPage">Print page</button></div></div>
    </div>
  </section>

  <details class="doc-toc-card">
    <summary class="doc-toc-summary"><span>Contents ({len(numbered)} sections)</span>{icon("chevron-down", 16)}</summary>
    <nav class="doc-toc-list" aria-label="Section navigation">{toc_links}</nav>
  </details>

  <article class="doc doc-sections">{secs_html}</article>
</div>"""


def render_help_page(settings=None, port=8080, token=""):
    port = int(port or 8080)
    sections = [
        ("quickstart", "Getting started",
         '<p>Kyoko is a local-first Python server that orchestrates native <code class="inline-code">aria2c</code> BitTorrent transfers alongside an optional browser WebRTC swarm. The web workspace runs on Python\u2019s standard library with zero pip dependencies.</p>'
         + _code("Launch Web Workspace", f"python3 kyoko.py --web --port {port}", "c1")
         + _code("Headless Extension Daemon", f"python3 kyoko.py --daemon --port {port}", "c1b")
         + f'<p>Open <code class="inline-code">http://127.0.0.1:{port}/workstation</code> to start transferring. Press <kbd>Ctrl</kbd> <kbd>K</kbd> on desktop to open the command palette, or visit <a href="/settings">Settings</a>.</p>'),
        ("engine", "Engine & speed",
         '<p>Configure how Kyoko routes transfers under <a href="/settings#sec-engine">Settings &rarr; Engine</a>:</p>'
         '<ul><li><strong>Auto (Default)</strong> \u2014 uses native <code class="inline-code">aria2c</code> whenever your local engine is running, falling back to browser WebRTC when offline.</li>'
         '<li><strong>Normal</strong> \u2014 routes transfers strictly to the local <code class="inline-code">aria2c</code> daemon.</li>'
         '<li><strong>WebRTC</strong> \u2014 runs browser WebRTC swarming without a local daemon.</li>'
         '<li><strong>Both</strong> \u2014 enables native BitTorrent and WebRTC simultaneously.</li></ul>'),
        ("upload", "Creating & seeding",
         '<p>Open <a href="/upload">Upload</a> and tap the <strong>+</strong> button in the top-right corner to package files into a <code class="inline-code">.torrent</code> file and magnet URI. Expand <strong>Advanced options</strong> to set custom piece sizes, private flags, and tracker URLs.</p>'),
        ("privacy-sec", "Privacy & security",
         '<p>Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> by default, verifies <code class="inline-code">X-Kyoko-Token</code> on every mutating request, and stores all state locally under <code class="inline-code">~/.kyoko</code>. Manage storage choices anytime in <a href="/settings#sec-cookies">Settings &rarr; Cookie Choices</a>.</p>'),
    ]
    faqs = [
        ("Stuck on \u201cFetching metadata\u201d?", "No peers have responded yet. Confirm DHT is enabled in Settings or choose a higher-seeder source in Search Torrents."),
        ("How do I save files to Android Downloads?", "Tap Save on any completed transfer in Workstation. Kyoko streams files directly into your device\u2019s public Downloads/Kyoko folder using Android MediaStore."),
        ("Port already in use?", f"Start Kyoko on another port with python3 kyoko.py --web --port {port + 1} and update the port in the browser extension popup."),
        ("Using Google Colab & Drive?", "Run the repository in a Colab cell and enable Google Drive sync in Settings to copy finished transfers automatically."),
    ]
    toc_links = "".join(
        f'<a href="#{sid}"><span class="doc-toc-num">{i:02d}</span><span>{E(st)}</span></a>'
        for i, (sid, st, _) in enumerate(sections, 1)
    )
    secs_html = "".join(
        f'<section class="doc-section-card" id="{sid}" data-doc-item><h2>{E(st)}</h2>{body}</section>'
        for sid, st, body in sections
    )
    faq_html = "".join(
        f'<details class="doc-faq-item" data-doc-item><summary><span>{E(q)}</span>{icon("chevron-down", 16)}</summary>'
        f'<div class="doc-faq-ans">{E(a)}</div></details>'
        for q, a in faqs
    )
    body = f"""
<div class="doc-sheet">
  <section class="doc-hero-card">
    <div class="doc-hero-badge">Help &amp; Documentation</div>
    <h1 class="doc-hero-title">How can we help?</h1>
    <p class="doc-hero-sub">Guides for Workstation transfers, uploads, privacy controls, and troubleshooting.</p>
    <div class="help-search" id="docSearch">
      {icon("search", 16)}<input id="docQ" type="text" placeholder="Search documentation" aria-label="Search documentation" autocomplete="off">
      <button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button>
    </div>
  </section>

  <details class="doc-toc-card">
    <summary class="doc-toc-summary"><span>Topics ({len(sections)})</span>{icon("chevron-down", 16)}</summary>
    <nav class="doc-toc-list" aria-label="Documentation topics">{toc_links}</nav>
  </details>

  <article class="doc doc-sections">
    {secs_html}
    <section class="doc-section-card" id="faq">
      <h2>Frequently asked questions</h2>
      <div class="doc-faq-group">{faq_html}</div>
    </section>
    <div class="empty" id="docEmpty" hidden><h3>No matching articles</h3><p>Try fewer keywords or clear the search bar.</p></div>
  </article>
</div>"""
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_privacy_page(settings=None, port=8080, token=""):
    cookie_table = (
        '<table class="cookie-tbl" aria-label="Cookie and local storage purposes"><thead><tr><th>Purpose</th><th>Description</th></tr></thead><tbody>'
        '<tr><td>Strictly Necessary</td><td>HttpOnly <code class="inline-code">SameSite=Strict</code> session cookie (<code class="inline-code">kyoko_session</code>) and local engine token for loopback authentication and CSRF protection.</td></tr>'
        '<tr><td>Interface Preferences</td><td>Local browser storage for your selected theme, typography, sort order, and layout preferences.</td></tr>'
        '<tr><td>Search Cache &amp; History</td><td>Optional local storage (<code class="inline-code">kyoko_search_hist_v1</code>, <code class="inline-code">kyoko_search_cache_v1</code>) for recent searches and instant results on this device.</td></tr>'
        '<tr><td>Analytics &amp; Marketing</td><td>None. Kyoko collects zero telemetry, analytics, or third-party tracking identifiers.</td></tr>'
        '</tbody></table><p><a class="btn sm" href="/settings#sec-cookies">Manage Cookie Choices</a></p>'
    )
    sections = [
        ("local-storage", "Local-first storage", '<p>Kyoko runs entirely on your own hardware or cloud notebook. Settings, transfer history, custom search sources, and created <code class="inline-code">.torrent</code> metadata remain on your disk under <code class="inline-code">~/.kyoko</code>. Kyoko operates no cloud accounts and collects no telemetry.</p>'),
        ("network", "Network activity you initiate", '<p>Outbound requests occur strictly in response to actions you trigger:</p><ul><li><strong>Public index searches</strong> query the index or custom URL you select.</li><li><strong>BitTorrent &amp; WebRTC swarms</strong> connect directly to trackers and peers, who can observe your IP address unless routed through a VPN or SOCKS5 proxy.</li><li><strong>Google Drive</strong> is accessed only when you explicitly mount Drive inside Google Colab.</li></ul>'),
        ("cookies", "Cookies & browser storage", '<p>Kyoko uses minimal local storage strictly to operate the workspace on your device. No third-party cookies are ever set.</p>' + cookie_table),
        ("controls", "Your data controls", '<p>You retain complete control over every local file. Export or import JSON settings, rotate your local auth token, or wipe all local state anytime in <a href="/settings#sec-privacy">Settings &rarr; Privacy &amp; Security</a>.</p>'),
    ]
    body = _legal_page("Privacy Policy", "privacy", "December 2026", "Local Application Policy", "All Users", "Web UI, Android & Extension", sections)
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("scope", "Scope & acceptance", '<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own machine or mobile device. By running Kyoko or its companion browser extension, you agree to these terms.</p>'),
        ("content", "User responsibility for content", '<p>Kyoko does not host, index, or curate third-party files. Search results are fetched directly from external public indexes or custom URLs you supply. You are solely responsible for ensuring you have the legal right to download, create, or share any content.</p>'),
        ("third-party", "Third-party services & swarms", '<p>Public torrent indexes, BitTorrent trackers, WebRTC signaling relays, and Google Drive are independent external services outside Kyoko\u2019s control and may change or become unavailable without notice.</p>'),
        ("warranty", "Open-source license & disclaimer", '<p>Kyoko is provided \u201cas is\u201d, without warranty of any kind, express or implied. Source code is maintained at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p><p>Review storage details in our <a href="/privacy#cookies">Privacy Policy</a> or <a href="/settings#sec-cookies">Manage Cookie Choices</a>.</p>'),
    ]
    body = _legal_page("Terms of Service", "terms", "December 2026", "Software Terms", "All Users", "Web UI, Android & Extension", sections)
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_security_page(settings=None, port=8080, token=""):
    sections = [
        ("loopback", "Loopback & origin isolation", '<p>By default, Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> and rejects external network traffic unless you explicitly enable LAN access. Every mutating API endpoint validates <code class="inline-code">X-Kyoko-Token</code> or the HttpOnly <code class="inline-code">kyoko_session</code> cookie and enforces same-origin checks to prevent CSRF.</p>'),
        ("pairing", "Browser extension & Android bridge", '<p>The browser extension reads the local session token exclusively from loopback origins (<code class="inline-code">127.0.0.1</code> / <code class="inline-code">localhost</code>). On Android, native JavaScript bridge calls validate loopback origin and network security policy restricts cleartext traffic strictly to loopback.</p>'),
        ("verification", "Integrity & safety scanning", '<p>Running a safety scan from the Inspect Drawer computes a <code class="inline-code">SHA-512</code> digest and inspects file headers for disguised executables alongside configurable blocked extensions.</p>'),
        ("reporting", "Local storage & privacy controls", '<p>No credentials, hashes, or download lists are transmitted to Kyoko servers. Manage storage preferences anytime in <a href="/settings#sec-cookies">Cookie Choices</a>.</p>'),
    ]
    body = _legal_page("Security Architecture", "security", "December 2026", "Security Specification", "All Users", "Daemon, Web UI & Android", sections)
    return page_shell("Security", "security", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)
