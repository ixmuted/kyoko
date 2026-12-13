# kyoko/ui_docs.py — Krix-grade Help hub, Privacy, Terms, and Security pages
# with clearable search, sticky desktop TOC + mobile collapsible TOC,
# 4-card plain-English summary strips, and print-friendly layout.

import html as html_lib

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

DOCS_JS = r"""
(function () {
  var secs = $$('.doc section'), links = $$('.toc a');
  function spy() {
    var y = window.scrollY + 120, cur = secs[0];
    secs.forEach(function (s) { if (s.offsetTop <= y) cur = s; });
    links.forEach(function (a) { a.classList.toggle('on', cur && a.getAttribute('href') === '#' + cur.id); });
  }
  if (secs.length) { window.addEventListener('scroll', spy, { passive: true }); spy(); }
  var wrap = document.getElementById('docSearch');
  if (wrap) {
    var cards = $$('[data-search]'), empty = document.getElementById('docEmpty');
    bindSearch(wrap, function (val) {
      var m = makeMatcher(val), shown = 0;
      secs.forEach(function (s) { var ok = m(s.textContent); s.style.display = ok ? '' : 'none'; if (ok) shown++; });
      links.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); a.style.display = s && s.style.display === 'none' ? 'none' : ''; });
      cards.forEach(function (c) { c.style.display = m(c.getAttribute('data-search')) ? '' : 'none'; });
      if (empty) empty.classList.toggle('hidden', shown > 0);
    }, 100);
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


def _doc_page(sections, extra_top="", tabs="", lead_title="", lead_sub=""):
    toc = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    mobile_toc = (
        '<div class="toc-mobile"><div class="faq"><details data-smooth>'
        f'<summary><span>On this page</span>{icon("chevron-down", 16)}</summary>'
        f'<div class="faq-body"><div class="stack" style="gap:6px">{toc}</div></div>'
        '</details></div></div>'
    )
    secs = "".join(f'<section id="{sid}"><h2>{html_lib.escape(st)}</h2>{body}</section>' for sid, st, body in sections)
    hdr = (
        f'<div style="margin-bottom:22px"><h1 style="font-family:var(--font-serif);font-size:clamp(28px,3.8vw,36px);font-weight:400;letter-spacing:-0.02em">{html_lib.escape(lead_title)}</h1>'
        f'<p style="font-size:14.5px;color:var(--fg-3);margin-top:6px">{html_lib.escape(lead_sub)}</p></div>'
        if lead_title else ""
    )
    return f"""
<div class="page docs-page">
  {tabs}
  {hdr}
  {extra_top}
  {mobile_toc}
  <div class="docs-layout">
    <nav class="toc" aria-label="On this page"><div class="toc-title">On this page</div>{toc}</nav>
    <article class="doc">{secs}<div class="empty hidden" id="docEmpty"><h3>Nothing matches</h3><p>Try fewer keywords or clear the search bar.</p></div></article>
  </div>
</div>"""


def _legal_tabs(active):
    def t(href, label, key):
        return f'<a class="nav-pill{" active" if active == key else ""}" href="{href}">{label}</a>'
    return (
        '<div class="tabs legal-tabs" style="margin-bottom:24px">'
        + t("/privacy", "Privacy", "privacy")
        + t("/terms", "Terms", "terms")
        + t("/security", "Security", "security")
        + '</div>'
    )


def render_help_page(settings=None, port=8080, token=""):
    port = int(port or 8080)
    sections = [
        ("quickstart", "Quickstart",
         '<p>Kyoko is a local-first Python server that orchestrates native <code class="inline-code">aria2c</code> BitTorrent transfers alongside a browser WebRTC swarm.</p>'
         + _code("Local web workspace", f"python3 kyoko.py --daemon --port {port}", "c1")
         + _code("Interactive Terminal TUI", "python3 kyoko.py", "c1b")
         + f'<p>Once running, open <code class="inline-code">http://127.0.0.1:{port}</code>. Press <kbd>Ctrl+K</kbd> on any page to open the Command Palette or <kbd>?</kbd> to view all keyboard shortcuts.</p>'),
        ("webrtc", "Normal BitTorrent vs. WebRTC mode",
         '<p>You can choose how Kyoko and the browser extension route transfers in <a href="/settings#sec-transfers">Settings → Transfers &amp; Engine Mode</a> (or by clicking the engine pill in the Hub topbar):</p>'
         '<ul>'
         '<li><strong>Auto (Default)</strong> — uses Normal BitTorrent (<code class="inline-code">aria2c</code>) whenever your local terminal is connected, and seamlessly falls back to WebRTC in the browser/extension when the terminal is offline.</li>'
         '<li><strong>Normal only</strong> — routes transfers strictly to the local <code class="inline-code">aria2c</code> daemon.</li>'
         '<li><strong>WebRTC only</strong> — runs browser/extension WebRTC swarming without requiring the local daemon.</li>'
         '<li><strong>Both</strong> — enables Normal BitTorrent and WebRTC simultaneously.</li>'
         '</ul>'),
        ("search", "Searching torrents & custom URLs",
         '<p>Open the Search drawer in <a href="/dashboard?search=1">Hub</a> or the Extension popup. Use the <strong>Source dropdown</strong> to query <em>All Indexes</em>, <em>Internet Archive</em>, <em>APIBay</em>, <em>YTS Movies</em>, or any saved custom source.</p>'
         '<ul>'
         '<li><strong>Sort &amp; Filter</strong> — sort by seeders, size, or name, and set a minimum seeder floor.</li>'
         '<li><strong>Custom URL</strong> — paste any JSON API, RSS/Atom feed, or HTML page listing magnets. Use <code class="inline-code">{query}</code> or <code class="inline-code">{q}</code> where search terms should be inserted.</li>'
         '<li><strong>Copy Hash, Magnet &amp; QR</strong> — every result card, queue row, history entry, and upload result supports one-click Infohash (<code class="inline-code">BTIH</code>), Magnet URI copy, and QR sharing.</li>'
         '</ul>'),
        ("upload", "Creating & publishing torrents",
         '<p>Open <a href="/upload">Upload</a> to package local files or entire folders into a standard <code class="inline-code">.torrent</code> and magnet URI. Browser uploads support up to 24 MB per batch; use the local path browser for arbitrarily large files.</p>'
         '<p>Pick a tracker preset (<em>Public</em>, <em>WebRTC WSS</em>, or <em>Hybrid</em>), optionally mark as Private, and enable immediate seeding.</p>'),
        ("extension", "Browser extension & auto-sync",
         '<p>Load the <code class="inline-code">extension/</code> folder as an unpacked extension in Chrome, Edge, or Brave. Clicking <strong>Open Hub</strong> always opens your normal locally hosted Kyoko Hub (<code class="inline-code">http://127.0.0.1:' + str(port) + '/dashboard</code>) — there is no separate extension web page.</p>'
         '<ul>'
         '<li><strong>Auto-Sync</strong> — automatically discovers your local daemon on localhost and pairs your session token and engine mode.</li>'
         '<li><strong>Magnet Interception</strong> — optionally intercept clicked <code class="inline-code">magnet:</code> links on any page and send them straight to Kyoko.</li>'
         '<li><strong>Offline WebRTC</strong> — when the terminal is offline (and mode is Auto or WebRTC), the extension keeps WebRTC peer signaling active in the background.</li>'
         '</ul>'),
        ("colab", "Google Colab & Google Drive",
         '<p>Run Kyoko inside Google Colab to download directly into the cloud VM and sync completed files to Google Drive:</p>'
         + _code("Google Colab cell", "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py", "c2")
         + '<p>Desktop-only controls (LAN binding, OS folder opening, IPv6 DHT, desktop notifications) are automatically disabled in Colab. Use the inline <strong>Mount Drive</strong>, <strong>Auto-sync Drive</strong>, and <strong>Save</strong> buttons instead.</p>'),
        ("troubleshooting", "Troubleshooting",
         '<h3>Stuck on “Fetching metadata”</h3><p>The magnet has no reachable peers yet. Verify DHT is enabled in Settings or switch to a higher-seeder source.</p>'
         '<h3>Extension shows “Terminal offline”</h3><p>Ensure <code class="inline-code">python3 kyoko.py --daemon --port ' + str(port) + '</code> is running, verify the port in the extension popup, and click <strong>Auto-Sync</strong>.</p>'
         '<h3>PEP 668 externally-managed-environment on Debian/Ubuntu</h3><p>Kyoko automatically skips system-wide pip installs outside virtual environments and falls back cleanly if <code class="inline-code">rich</code> is not installed.</p>'
         + _call("info", "Port already in use?", f"Start Kyoko on another port with python3 kyoko.py --daemon --port {port + 1} and update the port in the extension popup.")),
    ]
    cards = [
        ("quickstart", "zap", "Quickstart", "Launch daemon, TUI, or Colab."),
        ("webrtc", "globe", "Engine modes", "Auto, Normal, WebRTC, and Both."),
        ("search", "search", "Search & URLs", "Indexes, custom feeds, copy hash."),
        ("upload", "upload", "Create torrents", "Package files, presets, and QR."),
        ("extension", "bittorrent", "Extension", "Auto-sync, popup search, offline WebRTC."),
        ("troubleshooting", "triangle-alert", "Troubleshoot", "Fix common connection issues."),
    ]
    cards_html = "".join(
        f'<a class="docs-card" href="#{sid}" data-search="{html_lib.escape(t + " " + d)}"><span class="tile sm">{icon(ic, 18)}</span><h3>{t}</h3><p>{d}</p></a>'
        for sid, ic, t, d in cards
    )
    top = (
        f'<div style="margin-bottom:20px"><div class="search block" id="docSearch">'
        f'<span>{icon("search", 16)}</span>'
        f'<input id="docQ" type="text" placeholder="Search documentation..." aria-label="Search help" autocomplete="off">'
        f'<button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button></div></div>'
        f'<div class="docs-cards" style="margin-bottom:28px">{cards_html}</div>'
    )
    body = _doc_page(sections, extra_top=top, lead_title="Help & Documentation",
                     lead_sub="Everything you need to run Kyoko locally, in Google Colab, or from your browser extension.")
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_privacy_page(settings=None, port=8080, token=""):
    facts = [
        ("hard-drive", "100% local state", "Settings, history, and created torrents stay in ~/.kyoko on your device."),
        ("shield-check", "Zero telemetry", "No analytics, no tracking pixels, and no Kyoko cloud accounts."),
        ("globe", "On-demand network", "Outbound requests happen only when you search, sync trackers, or transfer."),
        ("trash-2", "Instant wipe", "Clear history, rotate tokens, or run Panic Wipe anytime in Settings."),
    ]
    facts_html = '<div class="doc-facts">' + "".join(
        f'<div class="doc-fact"><span class="tile sm">{icon(i, 17)}</span><h3>{h}</h3><p>{p}</p></div>'
        for i, h, p in facts
    ) + "</div>"
    sections = [
        ("stores", "What Kyoko stores locally",
         '<p>All application state is kept on your own disk under <code class="inline-code">~/.kyoko</code>:</p>'
         '<ul><li>Settings, engine mode, categories, RSS rules, custom search sources, and keyboard shortcuts.</li>'
         '<li>Transfer history, published torrent metadata, and temporary ZIP archives.</li>'
         '<li>Local engine log and optional security audit log.</li></ul>'),
        ("network", "What leaves your device",
         '<p>Kyoko never phones home. Network traffic occurs strictly for actions you initiate:</p>'
         '<ul><li><strong>Torrent searches</strong> query your selected index (Internet Archive, APIBay, YTS, or your custom URL).</li>'
         '<li><strong>BitTorrent &amp; WebRTC swarms</strong> connect directly to trackers and peers, who can see your IP address unless you use a VPN or SOCKS5 proxy.</li>'
         '<li><strong>Google Drive</strong> is accessed only when you explicitly mount Drive inside Google Colab.</li></ul>'
         + _call("triangle-alert", "Peer-to-peer visibility", "BitTorrent and WebRTC are public peer-to-peer protocols. Use a VPN or SOCKS5 proxy in Settings if you want to mask your IP.")),
        ("storage", "Cookies & browser storage",
         '<p>Kyoko uses one HttpOnly, <code class="inline-code">SameSite=Strict</code> session cookie (<code class="inline-code">kyoko_session</code>) for local authentication. Browser <code class="inline-code">localStorage</code> stores pinned history items, recent search chips, WebRTC queue state, and cookie preferences. Zero third-party cookies are set.</p>'),
        ("control", "Your data controls",
         '<p>You have full ownership of your data: export/import JSON settings, create passphrase-encrypted backups, clear individual history rows, or erase all local traces with Panic Wipe in <a href="/settings#sec-danger">Settings</a>.</p>'),
    ]
    body = _doc_page(sections, extra_top=facts_html, tabs=_legal_tabs("privacy"),
                     lead_title="Privacy Policy", lead_sub="In plain English: Kyoko runs locally on your hardware and collects nothing.")
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_terms_page(settings=None, port=8080, token=""):
    facts = [
        ("book", "Open source", "Published on GitHub under ixmuted/kyoko for inspection and local execution."),
        ("shield-check", "User-controlled", "You choose every magnet, torrent, search source, and destination folder."),
        ("scan-search", "Best-effort scan", "Built-in SHA-512 & header checks assist safety but don't replace antivirus."),
        ("info", "Provided as-is", "No warranty or liability for third-party indexes, trackers, or content."),
    ]
    facts_html = '<div class="doc-facts">' + "".join(
        f'<div class="doc-fact"><span class="tile sm">{icon(i, 17)}</span><h3>{h}</h3><p>{p}</p></div>'
        for i, h, p in facts
    ) + "</div>"
    sections = [
        ("use", "Using Kyoko",
         '<p>Kyoko is local, open-source software for managing BitTorrent and WebRTC transfers on your own machine or cloud notebook. By running Kyoko, you agree to these terms.</p>'),
        ("content", "Responsibility for content",
         '<p>Kyoko does not host, store, or curate third-party files. Search results come directly from external indexes or custom URLs you configure. You are solely responsible for ensuring you have the legal right to download, create, or share any content.</p>'
         + _call("triangle-alert", "Share responsibly", "Only download and distribute files you are authorized to access.")),
        ("third", "Third-party services",
         '<p>Public indexes, BitTorrent trackers, WebRTC signaling relays, and Google Drive are independent external services outside Kyoko’s control and may change or become unavailable without notice.</p>'),
        ("warranty", "No warranty & licence",
         '<p>Kyoko is provided “as is”, without warranty of any kind. The authors are not liable for data loss, bandwidth usage, or damages arising from use of the software. Source code is maintained at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p>'),
    ]
    body = _doc_page(sections, extra_top=facts_html, tabs=_legal_tabs("terms"),
                     lead_title="Terms of Service", lead_sub="Clear, straightforward terms for local open-source software.")
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_security_page(settings=None, port=8080, token=""):
    facts = [
        ("shield-check", "Loopback default", "Binds strictly to 127.0.0.1 unless you explicitly opt in to LAN access."),
        ("key-round", "Rotating token", "Every API request verifies X-Kyoko-Token and same-origin headers."),
        ("fingerprint", "RSA signatures", "Optional RSA-signed API responses and security audit logging."),
        ("scan-search", "SHA-512 checks", "Flags disguised executable headers and risky extensions on completion."),
    ]
    facts_html = '<div class="doc-facts">' + "".join(
        f'<div class="doc-fact"><span class="tile sm">{icon(i, 17)}</span><h3>{h}</h3><p>{p}</p></div>'
        for i, h, p in facts
    ) + "</div>"
    sections = [
        ("loopback", "Loopback & origin isolation",
         '<p>By default, Kyoko listens only on <code class="inline-code">127.0.0.1</code>. All mutating endpoints validate the session token (<code class="inline-code">X-Kyoko-Token</code> or <code class="inline-code">kyoko_session</code>) and reject cross-site <code class="inline-code">Origin</code> headers to prevent browser CSRF attacks.</p>'),
        ("extension-pair", "Extension pairing model",
         '<p>The browser extension only reads the local token from loopback origins (<code class="inline-code">127.0.0.1</code> / <code class="inline-code">localhost</code>) or <code class="inline-code">/api/ext_pair</code> on localhost. Rotating your token in Settings immediately invalidates older credentials.</p>'),
        ("scans", "Post-download safety checks",
         '<p>Running <strong>Safety scan</strong> on any transfer computes a SHA-512 digest and inspects file magic bytes for disguised binaries alongside configurable blocked extensions.</p>'),
    ]
    body = _doc_page(sections, extra_top=facts_html, tabs=_legal_tabs("security"),
                     lead_title="Security Architecture", lead_sub="How Kyoko protects your local daemon, browser session, and downloaded files.")
    return page_shell("Security", "security", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)
