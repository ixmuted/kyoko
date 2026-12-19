# kyoko/ui_docs.py — Unified Info Hub (/info) plus desktop-compatible Help, Privacy, Terms & Security pages.
# On mobile (<= 899px), all four sections live in one clutter-free segmented Info Hub with zero Back-to-Kyoko or Cookie clutter.

import html as html_lib

from kyoko.ui_icons import icon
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

  /* ---------- Unified Mobile Info Hub tabs & instant search ---------- */
  var hub = document.getElementById('mInfoHub');
  if (hub) {
    var tabs = $$('[data-info-tab]', hub);
    var panels = $$('[data-info-panel]', hub);
    var topTitle = document.querySelector('.doc-topbar-title');
    var titles = { help: 'Help', privacy: 'Privacy', terms: 'Terms', security: 'Security' };
    var routes = { help: '/help', privacy: '/privacy', terms: '/terms', security: '/security' };
    function setTab(key, updateUrl) {
      if (!titles[key]) key = 'help';
      tabs.forEach(function (t) {
        var on = t.getAttribute('data-info-tab') === key;
        t.classList.toggle('is-active', on);
        t.setAttribute('aria-selected', on ? 'true' : 'false');
      });
      panels.forEach(function (p) {
        var on = p.getAttribute('data-info-panel') === key;
        p.hidden = !on;
        p.classList.toggle('is-active', on);
      });
      if (topTitle) topTitle.textContent = titles[key];
      if (updateUrl && history.replaceState && location.pathname !== '/info') {
        try { history.replaceState(null, '', routes[key]); } catch (e) {}
      }
      var main = document.querySelector('.m-info-scroll');
      if (main) main.scrollTop = 0;
    }
    tabs.forEach(function (t) {
      t.addEventListener('click', function () { setTab(t.getAttribute('data-info-tab'), true); });
    });
    var mSearch = document.getElementById('mInfoSearch');
    if (mSearch) {
      mSearch.addEventListener('input', function () {
        var m = makeMatcher(mSearch.value || ''), emptyEl = document.getElementById('mInfoEmpty'), shown = 0;
        $$('.m-info-card', hub).forEach(function (c) {
          var ok = m(c.textContent);
          c.hidden = !ok;
          if (ok) shown++;
        });
        if (emptyEl) emptyEl.hidden = shown > 0;
      });
    }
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


def _info_card(ico, title, body, open_default=False):
    op = " open" if open_default else ""
    return (
        f'<details class="m-info-card" data-smooth{op}>'
        f'<summary class="m-info-sum"><span class="m-info-ico">{icon(ico, 17)}</span>'
        f'<span class="m-info-title">{html_lib.escape(title)}</span>'
        f'<span class="m-info-chev">{icon("chevron-down", 16)}</span></summary>'
        f'<div class="faq-body m-info-body">{body}</div></details>'
    )


def _mobile_info_hub(active, port):
    cur = active if active in ("help", "privacy", "terms", "security") else "help"
    tab_defs = (
        ("help", "Help"),
        ("privacy", "Privacy"),
        ("terms", "Terms"),
        ("security", "Security"),
    )
    tabs_html = "".join(
        f'<button type="button" class="m-info-tab{" is-active" if k == cur else ""}" role="tab" '
        f'aria-selected="{"true" if k == cur else "false"}" data-info-tab="{k}">{lbl}</button>'
        for k, lbl in tab_defs
    )
    help_cards = "".join([
        _info_card("zap", "Getting started",
            "<p>Kyoko runs a local-first BitTorrent engine right on your device. Add magnet links or .torrent files from the Dashboard, or search public indexes directly.</p>", True),
        _info_card("cpu", "Engine & speed",
            "<p>Choose <strong>Auto</strong>, <strong>Normal</strong> (aria2c), or <strong>WebRTC</strong> in Settings &rarr; Engine. Adjust sequential downloads, limits, and active slots in Downloads &amp; Network.</p>"),
        _info_card("upload", "Creating & seeding",
            "<p>Use the Upload tab to package local files or folders into a .torrent and magnet link. Expand Advanced options for custom piece sizes, trackers, and private flags.</p>"),
        _info_card("triangle-alert", "Troubleshooting",
            f"<p><strong>Stuck on metadata?</strong> Check that DHT is enabled or pick a source with active seeders. Local server runs on port <code class=\"inline-code\">{port}</code>.</p>"),
    ])
    privacy_cards = "".join([
        _info_card("hard-drive", "Local-first storage",
            "<p>Settings, transfer history, custom search sources, and created .torrent metadata stay strictly on your device. Kyoko has no cloud accounts and collects zero telemetry or analytics.</p>", True),
        _info_card("globe", "Network activity you initiate",
            "<p>Outbound traffic happens only when you search an index, join a BitTorrent/WebRTC swarm, or explicitly sync Drive. Trackers and peers can see your IP unless you use a VPN or proxy.</p>"),
        _info_card("sliders-horizontal", "Your data controls",
            "<p>Export or import settings, clear history, rotate your local auth token, or wipe local state anytime in Settings &rarr; Privacy &amp; Security.</p>"),
    ])
    terms_cards = "".join([
        _info_card("book", "Scope & acceptance",
            "<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own device. By using Kyoko, you agree to these terms.</p>", True),
        _info_card("file-text", "User responsibility",
            "<p>Kyoko does not host, index, or curate third-party files. You are solely responsible for ensuring you have the legal right to download, create, or share any content.</p>"),
        _info_card("globe", "Third-party services",
            "<p>Public indexes, trackers, WebRTC relays, and external storage providers are independent services outside Kyoko’s control.</p>"),
        _info_card("info", "Open-source disclaimer",
            "<p>Kyoko is provided &ldquo;as is&rdquo;, without warranty of any kind. Source code is maintained at <a href=\"https://github.com/ixmuted/kyoko\" target=\"_blank\" rel=\"noopener noreferrer\">github.com/ixmuted/kyoko</a>.</p>"),
    ])
    security_cards = "".join([
        _info_card("lock", "Loopback & origin isolation",
            "<p>Kyoko binds strictly to <code class=\"inline-code\">127.0.0.1</code> by default, verifies <code class=\"inline-code\">X-Kyoko-Token</code> or the HttpOnly session cookie on every mutating call, and enforces same-origin checks.</p>", True),
        _info_card("shield-check", "Integrity & safety scanning",
            "<p>Safety scans compute a <code class=\"inline-code\">SHA-512</code> digest and inspect file headers for disguised executables alongside configurable blocked extensions.</p>"),
        _info_card("key-round", "Zero remote credentials",
            "<p>No tokens, infohashes, or download lists are ever sent to Kyoko servers. Rotate your local token anytime from Settings.</p>"),
    ])
    panel_data = (
        ("help", "Help & guides", help_cards),
        ("privacy", "Privacy policy", privacy_cards),
        ("terms", "Terms of service", terms_cards),
        ("security", "Security architecture", security_cards),
    )
    panels_html = "".join(
        f'<section class="info-panel{" is-active" if k == cur else ""}" data-info-panel="{k}" role="tabpanel"{"" if k == cur else " hidden"}>'
        f'<div class="m-info-sec-label">{lbl}</div><div class="m-info-group">{cards}</div></section>'
        for k, lbl, cards in panel_data
    )
    return (
        f'<div class="m-info-hub" id="mInfoHub">'
        f'<div class="m-info-tabs" role="tablist" aria-label="Information sections">{tabs_html}</div>'
        f'<div class="m-info-sheet"><div class="m-info-search-wrap">{icon("search", 16)}'
        f'<input id="mInfoSearch" type="search" placeholder="Filter info &amp; guides" aria-label="Filter info and guides" autocomplete="off"></div>'
        f'<div class="m-info-scroll">{panels_html}'
        f'<div class="empty" id="mInfoEmpty" hidden><p>No matching topics.</p></div></div></div></div>'
    )


def _legal_page(page_title, active, effective, doc_type, audience, scope, sections, port=8080):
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
        for href, lbl, key in (("/help", "Help", "help"), ("/privacy", "Privacy", "privacy"), ("/terms", "Terms", "terms"), ("/security", "Security", "security"))
    )
    desktop_html = f"""
<div class="doc-desktop-view"><div class="legal-wrap">
  <div class="legal-top"><div class="legal-nav-links">{nav_links}</div></div>
  <h1 class="legal-h1">{html_lib.escape(page_title)}</h1>
  <div class="legal-meta" aria-label="Document metadata">
    <div><div class="legal-meta-k">Effective</div><div class="legal-meta-v">{html_lib.escape(effective)}</div></div>
    <div><div class="legal-meta-k">Type</div><div class="legal-meta-v">{html_lib.escape(doc_type)}</div></div>
    <div><div class="legal-meta-k">Audience</div><div class="legal-meta-v">{html_lib.escape(audience)}</div></div>
    <div><div class="legal-meta-k">Scope</div><div class="legal-meta-v">{html_lib.escape(scope)}</div></div>
    <div><div class="legal-meta-k">Print / Save</div><div class="legal-meta-v"><button type="button" class="legal-print-btn" data-action="print">Print page</button></div></div>
  </div>
  <div class="legal-sticky-toc">
    <button type="button" class="legal-toc-btn" id="legalTocBtn" aria-expanded="false" aria-controls="legalTocMenu">
      <span id="legalTocLabel">{html_lib.escape(first_lbl)}</span>{icon("chevron-down", 15)}
    </button>
    <div class="legal-toc-menu" id="legalTocMenu" data-open="false"><nav class="toc" aria-label="Section navigation">{toc_links}</nav></div>
  </div>
  <article class="doc legal-prose">{secs_html}</article>
</div></div>"""
    return _mobile_info_hub(active, port) + desktop_html


def render_info_page(active="help", settings=None, port=8080, token=""):
    port = int(port or 8080)
    body = _mobile_info_hub(active, port)
    return page_shell("Info", "info", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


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
    desktop_body = f"""
<div class="doc-desktop-view"><section class="help-hero">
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
      <div class="help-art-head"><span>Help &rsaquo; Documentation</span><button type="button" class="btn btn-ghost" id="btnCopyPage">{icon("copy", 13)}<span>Copy page</span></button></div>
      <article class="doc">{secs_html}<div class="empty" id="docEmpty" hidden><h3>No matching articles</h3><p>Try fewer keywords or clear the search bar.</p></div></article>
    </div>
    <aside class="help-toc-col"><div class="toc-title">On this page</div><nav class="toc" aria-label="On this page">{toc_html}</nav></aside>
  </div>
</div></div>"""
    body = _mobile_info_hub("help", port) + desktop_body
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_privacy_page(settings=None, port=8080, token=""):
    sections = [
        ("local-storage", "Local-first storage", '<p>Kyoko runs entirely on your own hardware or cloud notebook. Settings, transfer history, custom search sources, and created <code class="inline-code">.torrent</code> metadata remain on your disk under <code class="inline-code">~/.kyoko</code>. Kyoko operates no cloud accounts and collects no telemetry.</p>'),
        ("network", "Network activity you initiate", '<p>Outbound requests occur strictly in response to actions you trigger:</p><ul><li><strong>Public index searches</strong> query the index or custom URL you select.</li><li><strong>BitTorrent &amp; WebRTC swarms</strong> connect directly to trackers and peers, who can observe your IP address unless routed through a VPN or SOCKS5 proxy.</li><li><strong>Google Drive</strong> is accessed only when you explicitly mount Drive inside Google Colab.</li></ul>'),
        ("controls", "Your data controls", '<p>You retain complete control over every local file. Export or import JSON settings, remove individual search history chips, rotate your local auth token, or wipe all local state anytime in <a href="/settings">Settings → Privacy &amp; Security</a>.</p>'),
    ]
    body = _legal_page("Privacy Policy", "privacy", "December 2026", "Local Application Policy", "All Users", "Web UI & Extension", sections, port=port)
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("scope", "Scope & acceptance", '<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own machine or notebook. By running Kyoko or its companion browser extension, you agree to these terms.</p>'),
        ("content", "User responsibility for content", '<p>Kyoko does not host, index, or curate third-party files. Search results are fetched directly from external public indexes or custom URLs you supply. You are solely responsible for ensuring you have the legal right to download, create, or share any content.</p>'),
        ("third-party", "Third-party services & swarms", '<p>Public torrent indexes, BitTorrent trackers, WebRTC signaling relays, and Google Drive are independent external services outside Kyoko’s control and may change or become unavailable without notice.</p>'),
        ("warranty", "Open-source license & disclaimer", '<p>Kyoko is provided “as is”, without warranty of any kind, express or implied. The maintainers are not liable for data loss, bandwidth consumption, or damages arising from use of the software. Source code is maintained at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p>'),
    ]
    body = _legal_page("Terms of Service", "terms", "December 2026", "Software Terms", "All Users", "Web UI, TUI & Extension", sections, port=port)
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_security_page(settings=None, port=8080, token=""):
    sections = [
        ("loopback", "Loopback & origin isolation", '<p>By default, Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> and rejects external network traffic unless you explicitly enable LAN access. Every mutating API endpoint validates <code class="inline-code">X-Kyoko-Token</code> or the HttpOnly <code class="inline-code">kyoko_session</code> cookie and enforces same-origin checks to prevent CSRF.</p>'),
        ("pairing", "Browser extension pairing", '<p>The browser extension reads the local session token exclusively from loopback origins (<code class="inline-code">127.0.0.1</code> / <code class="inline-code">localhost</code>) via <code class="inline-code">/api/ext_pair</code>. Rotating your token in <a href="/settings">Settings → Privacy &amp; Security</a> immediately revokes prior credentials.</p>'),
        ("verification", "Integrity & safety scanning", '<p>Running a safety scan from the Inspect Drawer computes a <code class="inline-code">SHA-512</code> digest and inspects file headers for disguised executables alongside configurable blocked extensions.</p>'),
        ("reporting", "Local storage & privacy controls", '<p>No credentials, hashes, or download lists are transmitted to Kyoko servers. Manage your local token and security settings anytime in <a href="/settings">Settings → Privacy &amp; Security</a>.</p>'),
    ]
    body = _legal_page("Security Architecture", "security", "December 2026", "Security Specification", "All Users", "Daemon, Web UI & Extension", sections, port=port)
    return page_shell("Security", "security", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)
