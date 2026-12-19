# kyoko/ui_docs.py — Help center (/help) and legal pages (/privacy, /terms, /security).
# Styling lives in ui_css_docs.py; the top bar and footer come from the shared page shell.

import html as html_lib

from kyoko.ui_icons import icon
from kyoko.android_mode import is_android_mode
from kyoko.ui_tokens import page_shell

DOCS_JS = r"""
(function () {
  var secs = $$('.doc section'), links = $$('.toc a'), treeLinks = $$('.help-tree a');
  var activeLbl = document.getElementById('legalTocLabel');
  function spy() {
    var y = window.scrollY + 110, cur = secs[0];
    secs.forEach(function (s) { if (s.offsetTop <= y) cur = s; });
    if (!cur) return;
    links.forEach(function (a) {
      var on = a.getAttribute('href') === '#' + cur.id;
      a.classList.toggle('on', on);
      if (on && activeLbl) activeLbl.textContent = Array.prototype.map.call(a.children, function (c) { return c.textContent.trim(); }).join(' ');
    });
    treeLinks.forEach(function (a) { a.classList.toggle('on', a.getAttribute('href') === '#' + cur.id); });
  }
  if (secs.length) { window.addEventListener('scroll', spy, { passive: true }); spy(); }
  var tocBtn = document.getElementById('legalTocBtn'), tocMenu = document.getElementById('legalTocMenu');
  if (tocBtn && tocMenu) {
    function setTocOpen(open) {
      tocMenu.setAttribute('data-open', open ? 'true' : 'false');
      tocBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    }
    tocBtn.addEventListener('click', function (e) { e.stopPropagation(); setTocOpen(tocMenu.getAttribute('data-open') !== 'true'); });
    tocMenu.addEventListener('click', function (e) { if (e.target.closest('a')) setTocOpen(false); });
    document.addEventListener('click', function (e) { if (!e.target.closest('.legal-sticky-toc')) setTocOpen(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setTocOpen(false); });
  }
  var copyPageBtn = document.getElementById('btnCopyPage');
  if (copyPageBtn) copyPageBtn.addEventListener('click', function () {
    var art = document.querySelector('.doc');
    if (art && window.copyText) window.copyText(art.innerText, 'Page text copied');
  });
  var wrap = document.getElementById('docSearch');
  if (wrap) {
    var inp = wrap.querySelector('input'), clr = wrap.querySelector('.clear');
    var cards = $$('[data-search]'), empty = document.getElementById('docEmpty');
    function filter(val) {
      wrap.classList.toggle('has-value', !!val);
      var m = makeMatcher(val), shown = 0;
      secs.forEach(function (s) { var ok = m(s.textContent); s.style.display = ok ? '' : 'none'; if (ok) shown++; });
      links.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); a.style.display = s && s.style.display === 'none' ? 'none' : ''; });
      cards.forEach(function (c) { c.style.display = m(c.getAttribute('data-search')) ? '' : 'none'; });
      if (empty) empty.hidden = shown > 0;
    }
    if (inp) inp.addEventListener('input', function () { filter(inp.value); });
    if (clr) clr.addEventListener('click', function () { inp.value = ''; filter(''); inp.focus(); });
  }
})();
"""


def _code(label, text, cid):
    return (
        f'<div class="doc-code"><div class="doc-code-head"><span>{html_lib.escape(label)}</span>'
        f'<button class="btn sm ghost" type="button" data-copy-target="{cid}">'
        f'{icon("copy", 13)}<span>Copy</span></button></div><pre id="{cid}">{html_lib.escape(text)}</pre></div>'
    )


def _call(ico, title, text):
    return (
        f'<div class="doc-callout">{icon(ico, 17)}<div><div class="doc-callout-title">{html_lib.escape(title)}</div>'
        f'<div class="doc-callout-text">{html_lib.escape(text)}</div></div></div>'
    )


def _doc_footer():
    return ""


def _legal_page(page_title, active, effective, doc_type, audience, scope, sections):
    numbered = [(f"{i:02d}", sid, st, body) for i, (sid, st, body) in enumerate(sections, 1)]
    toc_links = "".join(
        f'<a href="#{sid}"><span style="font-family:var(--font-mono);font-size:11.5px;opacity:.65">{num}</span>'
        f'<span>{html_lib.escape(st)}</span></a>'
        for num, sid, st, _ in numbered
    )
    first_lbl = f"{numbered[0][0]} {numbered[0][2]}" if numbered else "Sections"
    secs_html = "".join(
        f'<section id="{sid}"><h2><span style="font-family:var(--font-mono);font-size:13px;opacity:.55;margin-right:8px">{num}</span>'
        f'{html_lib.escape(st)}</h2>{body}</section>'
        for num, sid, st, body in numbered
    )
    nav_links = "".join(
        '<a href="' + href + ('" class="active">' if active == key else '">') + lbl + "</a>"
        for href, lbl, key in (("/privacy", "Privacy", "privacy"), ("/terms", "Terms", "terms"), ("/security", "Security", "security"))
    )
    if is_android_mode():
        ico_map = {"privacy": "shield", "terms": "file-text", "security": "shield-check"}
        hero_ico = ico_map.get(active, "file-text")
        and_secs = "".join(
            f'<section class="doc-section-card" id="{sid}"><h2>{html_lib.escape(st)}</h2>{body}</section>'
            for num, sid, st, body in numbered
        )
        and_toc = "".join(
            f'<a href="#{sid}">{html_lib.escape(st)}</a>'
            for num, sid, st, _ in numbered
        )
        return f"""
<div class="doc-container" style="padding:14px 14px 28px">
  <div class="doc-hero-card">
    <div class="doc-hero-icon">{icon(hero_ico, 20)}</div>
    <h1>{html_lib.escape(page_title)}</h1>
    <p>{html_lib.escape(doc_type)} &middot; Effective {html_lib.escape(effective)}</p>
  </div>
  <details class="doc-toc-card">
    <summary>Contents</summary>
    <div class="doc-toc-list">{and_toc}</div>
  </details>
  <article>{and_secs}</article>
  <div class="claude-group" style="margin-top:14px">
    <a class="claude-card" href="/help">Help &amp; Documentation</a>
    <a class="claude-card" href="/terms">Terms of Service</a>
    <a class="claude-card" href="/privacy">Privacy Policy</a>
    <a class="claude-card" href="/security">Security</a>
  </div>
</div>"""
    return f"""
<div class="legal-wrap">
  <div class="legal-top"><a class="legal-back" href="/">&larr; Back to Kyoko</a><div class="legal-nav-links">{nav_links}</div></div>
  <h1 class="legal-h1">{html_lib.escape(page_title)}</h1>
  <div class="legal-meta" aria-label="Document metadata">
    <div><div class="legal-meta-k">Effective</div><div class="legal-meta-v">{html_lib.escape(effective)}</div></div>
    <div><div class="legal-meta-k">Type</div><div class="legal-meta-v">{html_lib.escape(doc_type)}</div></div>
    <div><div class="legal-meta-k">Audience</div><div class="legal-meta-v">{html_lib.escape(audience)}</div></div>
    <div><div class="legal-meta-k">Scope</div><div class="legal-meta-v">{html_lib.escape(scope)}</div></div>
    <div><div class="legal-meta-k">Print / Save</div><div class="legal-meta-v"><button type="button" class="legal-print-btn" onclick="window.print()">Print page</button></div></div>
  </div>
  <div class="legal-sticky-toc">
    <button type="button" class="legal-toc-btn" id="legalTocBtn" aria-expanded="false" aria-controls="legalTocMenu">
      <span id="legalTocLabel">{html_lib.escape(first_lbl)}</span>{icon("chevron-down", 15)}
    </button>
    <div class="legal-toc-menu" id="legalTocMenu" data-open="false"><nav class="toc" aria-label="Section navigation">{toc_links}</nav></div>
  </div>
  <article class="doc legal-prose">{secs_html}</article>
</div>{_doc_footer()}"""


def render_help_page(settings=None, port=8080, token=""):
    port = int(port or 8080)
    sections = [
        ("quickstart", "Getting started",
         '<p>Kyoko is a local-first Python server that orchestrates native <code class="inline-code">aria2c</code> BitTorrent transfers alongside an optional browser WebRTC swarm. The web workspace runs on Python’s standard library with zero pip dependencies.</p>'
         + _code("Launch Web Workspace", f"python3 kyoko.py --web --port {port}", "c1")
         + _code("Headless Extension Daemon", f"python3 kyoko.py --daemon --port {port}", "c1b")
         + f'<p>Open <code class="inline-code">http://127.0.0.1:{port}/workstation</code> to start transferring. Press <kbd>Ctrl</kbd> <kbd>K</kbd> anywhere to open the command palette, or visit <a href="/settings">Settings → Shortcuts</a>.</p>'),
        ("engine", "Engine & speed",
         '<p>Configure how Kyoko and the browser extension route transfers under <a href="/settings">Settings → Engine</a>:</p>'
         '<ul><li><strong>Auto (Default)</strong> — uses native <code class="inline-code">aria2c</code> whenever your local terminal is running, falling back to browser WebRTC when offline.</li>'
         '<li><strong>Normal</strong> — routes transfers strictly to the local <code class="inline-code">aria2c</code> daemon.</li>'
         '<li><strong>WebRTC</strong> — runs browser and extension WebRTC swarming without a local daemon.</li>'
         '<li><strong>Both</strong> — enables native BitTorrent and WebRTC simultaneously.</li></ul>'
         '<p>Set default sequential downloads, start-paused behavior, speed limits, and port forwarding in <a href="/settings">Settings → Downloads</a> and <a href="/settings">Network</a>.</p>'),
        ("extension", "Browser extension",
         f'<p>Load the <code class="inline-code">extension/</code> folder as an unpacked extension in Chrome, Edge, or Brave. Clicking <strong>Open Workstation</strong> opens your local Workstation at <code class="inline-code">http://127.0.0.1:{port}/workstation</code>.</p>'
         '<ul><li><strong>Auto-Sync</strong> — discovers your local daemon on localhost and pairs the session token and engine mode automatically.</li>'
         '<li><strong>Unified search</strong> — enter keywords to search public indexes or paste an <code class="inline-code">https://</code> custom feed URL directly, then press <kbd>Enter</kbd>.</li>'
         '<li><strong>Magnet interception</strong> — optionally capture clicked <code class="inline-code">magnet:</code> links and send them straight to your queue.</li></ul>'),
        ("upload", "Creating & seeding",
         '<p>Open <a href="/upload">Upload</a> to package local files or folders into a standard <code class="inline-code">.torrent</code> file and magnet URI. Browser batches support up to 24 MB; select a local path for arbitrarily large files.</p>'
         '<p>Expand <strong>Advanced options</strong> to set custom piece sizes, private torrent flags, tracker announce URLs, and comments.</p>'),
        ("privacy-sec", "Privacy & security",
         '<p>Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> by default, verifies <code class="inline-code">X-Kyoko-Token</code> on every mutating request, and stores all state locally under <code class="inline-code">~/.kyoko</code>. Review full details in our <a href="/privacy">Privacy Policy</a> and <a href="/security">Security Architecture</a>.</p>'),
        ("troubleshooting", "Troubleshooting",
         '<h3>Stuck on “Fetching metadata”</h3><p>No peers have responded yet. Confirm DHT is enabled in Settings or choose a higher-seeder source.</p>'
         '<h3>PEP 668 externally-managed-environment</h3><p>You do not need <code class="inline-code">pip install</code> to run the Web UI. For the optional Terminal TUI, install <code class="inline-code">sudo apt install -y python3-rich</code> or use a <code class="inline-code">.venv</code> virtual environment.</p>'
         '<h3>Google Colab &amp; Drive</h3>'
         + _code("Google Colab cell", "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py", "c2")
         + _call("info", "Port already in use?", f"Start Kyoko on another port with python3 kyoko.py --web --port {port + 1} and update the port in the extension popup.")),
    ]
    cards = [
        ("quickstart", "zap", "Getting started", "Launch the web workspace, headless daemon, or Colab runtime."),
        ("engine", "cpu", "Engine & speed", "Normal BitTorrent, WebRTC fallback, sequential mode, and limits."),
        ("extension", "globe", "Browser extension", "Auto-sync local hub pairing, unified search, and magnet capture."),
        ("upload", "upload", "Creating & seeding", "Package local files or folders into .torrent files and magnets."),
        ("privacy-sec", "shield-check", "Privacy & security", "Loopback isolation, token auth, SHA-512 checks, and local storage."),
        ("troubleshooting", "triangle-alert", "Troubleshooting", "Fix metadata stalls, port conflicts, and PEP 668 terminals."),
    ]
    cards_html = "".join(
        f'<a class="help-card" href="#{sid}" data-search="{html_lib.escape(t + " " + d)}">'
        f'<span class="help-card-ico">{icon(ic, 18)}</span><h3>{html_lib.escape(t)}</h3><p>{html_lib.escape(d)}</p></a>'
        for sid, ic, t, d in cards
    )
    tree_html = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    toc_html = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    secs_html = "".join(f'<section id="{sid}"><h2>{html_lib.escape(st)}</h2>{body}</section>' for sid, st, body in sections)
    body = f"""
<section class="help-hero">
  <h1>How can we help?</h1>
  <p>Guides for the Workstation, uploads, the browser extension and privacy.</p>
  <div class="help-search" id="docSearch">
    {icon("search", 16)}<input id="docQ" type="text" placeholder="Search documentation" aria-label="Search documentation" autocomplete="off">
    <button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button>
  </div>
</section>
<div class="help-wrap">
  <div class="help-cards">{cards_html}</div>
  <div class="help-grid">
    <aside class="help-tree" id="helpTree" aria-label="Documentation topics"><div class="help-tree-head">Collections</div>{tree_html}</aside>
    <div>
      <div class="help-art-head"><span>Help &rsaquo; Documentation</span><button type="button" class="btn btn-ghost" id="btnCopyPage" >{icon("copy", 13)}<span>Copy page</span></button></div>
      <article class="doc">{secs_html}<div class="empty" id="docEmpty" hidden><h3>No matching articles</h3><p>Try fewer keywords or clear the search bar.</p></div></article>
    </div>
    <aside class="help-toc-col"><div class="toc-title">On this page</div><nav class="toc" aria-label="On this page">{toc_html}</nav></aside>
  </div>
</div>{_doc_footer()}"""
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_privacy_page(settings=None, port=8080, token=""):
    cookie_table = (
        '<table class="cookie-tbl" aria-label="Cookie and local storage purposes"><thead><tr><th>Purpose</th><th>Description</th></tr></thead><tbody>'
        '<tr><td>Strictly Necessary</td><td>HttpOnly <code class="inline-code">SameSite=Strict</code> session cookie (<code class="inline-code">kyoko_session</code>) and local engine token for loopback authentication and CSRF protection.</td></tr>'
        '<tr><td>Interface Preferences</td><td>Local browser storage for your selected theme, sidebar collapse state, sort order, and pinned items.</td></tr>'
        '<tr><td>Search History</td><td>Optional local storage (<code class="inline-code">kyoko_search_hist_v1</code>) for submitted torrent search queries on this device.</td></tr>'
        '<tr><td>Analytics</td><td>None. Kyoko collects zero usage analytics or telemetry.</td></tr>'
        '<tr><td>Marketing</td><td>None. Zero advertising identifiers or third-party tracking scripts.</td></tr>'
        '</tbody></table><p><button type="button" class="btn" data-open-cookies>Manage Cookie Preferences</button></p>'
    )
    sections = [
        ("local-storage", "Local-first storage", '<p>Kyoko runs entirely on your own hardware or cloud notebook. Settings, transfer history, custom search sources, and created <code class="inline-code">.torrent</code> metadata remain on your disk under <code class="inline-code">~/.kyoko</code>. Kyoko operates no cloud accounts and collects no telemetry.</p>'),
        ("network", "Network activity you initiate", '<p>Outbound requests occur strictly in response to actions you trigger:</p><ul><li><strong>Public index searches</strong> query the index or custom URL you select.</li><li><strong>BitTorrent &amp; WebRTC swarms</strong> connect directly to trackers and peers, who can observe your IP address unless routed through a VPN or SOCKS5 proxy.</li><li><strong>Google Drive</strong> is accessed only when you explicitly mount Drive inside Google Colab.</li></ul>'),
        ("cookies", "Cookies & browser storage", '<p>Kyoko uses minimal local storage strictly to operate the workspace on your device. No third-party cookies are ever set.</p>' + cookie_table),
        ("controls", "Your data controls", '<p>You retain complete control over every local file. Export or import JSON settings, remove individual search history chips, rotate your local auth token, or wipe all local state anytime in <a href="/settings">Settings → Privacy &amp; Security</a>.</p>'),
    ]
    body = _legal_page("Privacy Policy", "privacy", "December 2026", "Local Application Policy", "All Users", "Web UI & Extension", sections)
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("scope", "Scope & acceptance", '<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own machine or notebook. By running Kyoko or its companion browser extension, you agree to these terms.</p>'),
        ("content", "User responsibility for content", '<p>Kyoko does not host, index, or curate third-party files. Search results are fetched directly from external public indexes or custom URLs you supply. You are solely responsible for ensuring you have the legal right to download, create, or share any content.</p>'),
        ("third-party", "Third-party services & swarms", '<p>Public torrent indexes, BitTorrent trackers, WebRTC signaling relays, and Google Drive are independent external services outside Kyoko’s control and may change or become unavailable without notice.</p>'),
        ("warranty", "Open-source license & disclaimer", '<p>Kyoko is provided “as is”, without warranty of any kind, express or implied. The maintainers are not liable for data loss, bandwidth consumption, or damages arising from use of the software. Source code is maintained at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p><p>For storage details, review our <a href="/privacy#cookies">Cookie Policy</a> or <button type="button" class="legal-print-btn" data-open-cookies>Manage Cookie Preferences</button>.</p>'),
    ]
    body = _legal_page("Terms of Service", "terms", "December 2026", "Software Terms", "All Users", "Web UI, TUI & Extension", sections)
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_security_page(settings=None, port=8080, token=""):
    sections = [
        ("loopback", "Loopback & origin isolation", '<p>By default, Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> and rejects external network traffic unless you explicitly enable LAN access. Every mutating API endpoint validates <code class="inline-code">X-Kyoko-Token</code> or the HttpOnly <code class="inline-code">kyoko_session</code> cookie and enforces same-origin checks to prevent CSRF.</p>'),
        ("pairing", "Browser extension pairing", '<p>The browser extension reads the local session token exclusively from loopback origins (<code class="inline-code">127.0.0.1</code> / <code class="inline-code">localhost</code>) via <code class="inline-code">/api/ext_pair</code>. Rotating your token in <a href="/settings">Settings → Privacy &amp; Security</a> immediately revokes prior credentials.</p>'),
        ("verification", "Integrity & safety scanning", '<p>Running a safety scan from the Inspect Drawer computes a <code class="inline-code">SHA-512</code> digest and inspects file headers for disguised executables alongside configurable blocked extensions.</p>'),
        ("reporting", "Local storage & privacy controls", '<p>No credentials, hashes, or download lists are transmitted to Kyoko servers. Manage browser storage preferences anytime via <button type="button" class="legal-print-btn" data-open-cookies>Manage Cookie Preferences</button>.</p>'),
    ]
    body = _legal_page("Security Architecture", "security", "December 2026", "Security Specification", "All Users", "Daemon, Web UI & Extension", sections)
    return page_shell("Security", "security", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)
