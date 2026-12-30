import html as html_lib

from app.ui.assets import icon
from app.ui.tokens import page_shell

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
  document.addEventListener('click', function (e) {
    var pb = e.target.closest && e.target.closest('[data-action="print"]');
    if (pb) window.print();
  });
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
    return f"""
<div class="legal-wrap">
  <div class="legal-top"><a class="legal-back" href="/">&larr; Back to Kyoko</a><div class="legal-nav-links">{nav_links}</div></div>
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
        ("bookmarks", "Search & bookmarks",
         '<p>Use the <strong>Bookmark</strong> button on any result inside <strong>Search torrents</strong> to save it for later without starting a transfer immediately.</p>'
         '<ul><li><strong>Dedicated Bookmarks view</strong> — saved torrents live exclusively under <a href="/history">Library → Bookmarks</a> and stay separate from your normal <strong>All</strong> transfer history.</li>'
         '<li><strong>Cross-platform parity</strong> — works identically on Web and Android with instant toggle feedback.</li>'
         '<li><strong>Quick actions</strong> — re-add a bookmarked torrent straight to your Workstation queue, copy its magnet link, or remove the bookmark anytime.</li></ul>'),
        ("upload", "Creating & seeding",
         '<p>Open <a href="/upload">Upload</a> to package local files or folders into a standard <code class="inline-code">.torrent</code> file and magnet URI. Browser batches support up to 2 GB; select a local path for arbitrarily large files.</p>'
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
        ("bookmarks", "bookmark", "Search & bookmarks", "Save torrents from Search into Library → Bookmarks without cluttering history."),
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
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token="", surface_app=False)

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
        ("local-storage", "Local-first storage", '<p>Kyoko runs entirely on your own hardware or cloud notebook. Settings, queue state, transfer history, custom search sources, and created <code class="inline-code">.torrent</code> metadata remain in your private local state directory (<code class="inline-code">~/.kyoko</code>, owner-only permissions). Kyoko operates no cloud accounts, sets no third-party cookies, loads bundled fonts locally with zero Google Fonts requests, and collects zero telemetry.</p>'),
        ("network", "Network activity you initiate", '<p>Outbound connections occur strictly in response to features you enable or actions you trigger:</p><ul><li><strong>Malware scanning is offline by default.</strong> Deep header, PE section/entropy, APK permission, Office/OLE2 macro, PDF active content, script, and archive bomb inspection all run locally on your device, and desktop builds can invoke local Windows Defender (read-only) or ClamAV without uploading files.</li><li><strong>Optional online hash reputation (Advanced only)</strong> is off by default and hidden from standard settings. If you explicitly turn it on outside Anonymous/Kill Switch mode, Kyoko sends only the file’s SHA-256 hash (never files or filenames) to <a href="https://hashlookup.circl.lu/" target="_blank" rel="noopener noreferrer">CIRCL Hashlookup</a>, and to <a href="https://www.virustotal.com/" target="_blank" rel="noopener noreferrer">VirusTotal</a> or <a href="https://bazaar.abuse.ch/" target="_blank" rel="noopener noreferrer">MalwareBazaar</a> only when you supply your own API key. MalwareBazaar POST requests are skipped whenever a proxy or Tor route is configured.</li><li><strong>Public index searches</strong> query only the index or custom URL you select (never leaking pasted feed URLs to public keyword indexes).</li><li><strong>BitTorrent &amp; WebRTC swarms</strong> connect directly to trackers and peers, who can observe your IP address unless routed through a VPN or SOCKS5/Tor proxy with kill-switch protection.</li><li><strong>Update checks</strong> contact GitHub Releases/Commits only when enabled or requested.</li><li><strong>Google Drive</strong> is accessed only when you explicitly mount Drive inside Google Colab.</li></ul>'),
        ("cookies", "Cookies & browser storage", '<p>Kyoko uses minimal local storage strictly to operate the workspace on your device. No third-party cookies or tracking scripts are ever loaded.</p>' + cookie_table),
        ("controls", "Your data controls & ephemeral mode", '<p>You retain complete control over every local file. Export passphrase-encrypted E2EE backups, remove search history chips, enable ephemeral mode to avoid persisting queue/history/search traces on disk, rotate your local API token, or run Panic Wipe to clear history, logs, queue state, fastresume data, temporary archives, and cached browser data anytime in <a href="/settings">Settings → Privacy &amp; Security</a>.</p>'),
    ]
    body = _legal_page("Privacy Policy", "privacy", "December 2026", "Local Application Policy", "All Users", "Web UI, Desktop & Extension", sections)
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token="", surface_app=False)

def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("scope", "Scope & acceptance", '<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own machine, mobile device, or notebook. By running Kyoko or its companion browser extension, you agree to these terms.</p>'),
        ("content", "User responsibility for content", '<p>Kyoko does not host, index, or curate third-party files. Search results are fetched directly from external public indexes or custom URLs you supply. You are solely responsible for ensuring you have the legal right to download, create, or share any content.</p>'),
        ("resources", "Data, storage & power management", '<p>Peer-to-peer transfers can consume significant bandwidth, disk space, and battery. Kyoko provides configurable download/upload speed caps (up to 10 GB/s), daily data caps, storage limits, power optimization, and low-battery auto-pause (up to 20%) to help you stay within device limits.</p>'),
        ("third-party", "Third-party services & swarms", '<p>Public torrent indexes, BitTorrent trackers, WebRTC signaling relays, and Google Drive are independent external services outside Kyoko’s control and may change or become unavailable without notice. Always verify checksums before running downloaded software.</p>'),
        ("warranty", "Open-source license & disclaimer", '<p>Kyoko is provided “as is” under the MIT License, without warranty of any kind, express or implied. The maintainers are not liable for data loss, bandwidth consumption, or damages arising from use of the software. Source code is maintained at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p><p>For storage details, review our <a href="/privacy#cookies">Cookie Policy</a> or <button type="button" class="legal-print-btn" data-open-cookies>Manage Cookie Preferences</button>.</p>'),
    ]
    body = _legal_page("Terms of Service", "terms", "December 2026", "Software Terms", "All Users", "Web UI, Desktop, TUI & Extension", sections)
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token="", surface_app=False)

def render_security_page(settings=None, port=8080, token=""):
    sections = [
        ("loopback", "Loopback, origin & CSP hardening", '<p>By default, Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> and rejects external network traffic unless you explicitly enable LAN access. Every mutating API call validates the HttpOnly <code class="inline-code">SameSite=Strict</code> <code class="inline-code">kyoko_session</code> cookie or <code class="inline-code">X-Kyoko-Token</code> header with exact host, scheme, and port origin checks, rate limiting (up to 100,000 searches/day), auth lockout across GET and POST routes, and strict CSP with safely stamped nonces. Static documentation pages never embed API tokens.</p>'),
        ("pairing", "Browser extension isolation", '<p>Extension pairing requires explicit loopback extension headers (<code class="inline-code">X-Kyoko-Ext</code>), verified same-origin messaging, strict port validation (1024–65535), and optional extension ID pinning. Magnet interception enforces trusted user clicks only (<code class="inline-code">isTrusted</code>). Rotating your token in <a href="/settings">Settings → Privacy &amp; Security</a> immediately revokes prior credentials and re-pairs cleanly.</p>'),
        ("network-ssrf", "SSRF, proxy & anonymity protections", '<p>Outbound HTTP(S), RSS, and remote <code class="inline-code">.torrent</code> fetches validate every redirect hop, block private/loopback/CGNAT/link-local/metadata IP ranges, pin resolved public IPs to prevent DNS rebinding, and cap response and decompression sizes. Proxy routing isolates per-request SOCKS sockets, enforces <code class="inline-code">force_proxy</code> and PEX/DHT/LPD restrictions in anonymous mode, and trips the kill switch when a configured proxy becomes unreachable.</p>'),
        ("storage", "Storage, crypto & backup hardening", '<p>State files, logs, and keys are written atomically with <code class="inline-code">fsync</code> and owner-only (<code class="inline-code">0600</code>) permissions. Sensitive settings (such as proxy URLs and optional threat-feed API keys) are encrypted at rest with AES-256-GCM sealed via hardware/OS keystores (Android Keystore/StrongBox, Windows DPAPI, macOS Keychain, Linux Secret Service) with strict log hygiene redacting queries, proxy URLs, API keys, and tokens. E2EE backup vaults use AES-256-GCM + Argon2id (64 MiB, 3 iterations, 4 lanes; backward-compatible with PBKDF2-HMAC-SHA512) with strict parameter validation. <code class="inline-code">zip_items</code>, <code class="inline-code">create_torrent</code>, and file operations strictly exclude <code class="inline-code">STATE_DIR</code> secrets, enforce canonical path containment, skip symlinks, and never delete shared parent directories.</p>'),
        ("verification", "Offline-first malware analysis & update safety", '<p>Protection levels keep their standard names (<code class="inline-code">off</code>, <code class="inline-code">normal</code>, <code class="inline-code">strict</code>). Scans inspect up to 10,000 files per job (45-second safety budget) completely offline by default: Unicode BiDi spoofing, risky extensions, executable magic bytes, PE section entropy/packers/Authenticode/Import Table, APK binary manifest permissions, OOXML/OLE2 Office macros, PDF active actions, obfuscated scripts, TAR/compressed-TAR traversal, RAR/7z/ZIP encrypted archives, nested archives (up to 2 levels), README-password bait, media executable bait, and zip-bomb compression ratios, paired with <code class="inline-code">SHA-256</code> and <code class="inline-code">SHA-512</code> digests. Desktop builds also invoke Windows Defender or local ClamAV when installed, quarantine flagged payloads on high-risk detection, apply Mark-of-the-Web (<code class="inline-code">Zone.Identifier</code>) on Windows, and strip executable bits on Unix. Optional Advanced-only online hash lookups query CIRCL Hashlookup, VirusTotal, or MalwareBazaar using SHA-256 hashes only (never files or filenames), and stop automatically under Anonymous mode or Kill Switch. Security scans are automated checks only and are not 100% accurate—always verify checksums and exercise caution before opening downloads. Self-updates verify trusted GitHub hosts and archive safety before applying.</p>'),
        ("reporting", "Local controls & transparency", '<p>No credentials, hashes, or download lists are transmitted to Kyoko servers. Manage browser storage preferences anytime via <button type="button" class="legal-print-btn" data-open-cookies>Manage Cookie Preferences</button>.</p>'),
    ]
    body = _legal_page("Security Architecture", "security", "December 2026", "Security Specification", "All Users", "Daemon, Web UI, Desktop & Extension", sections)
    return page_shell("Security", "security", body, DOCS_JS, settings=settings or {}, token="", surface_app=False)

import html as html_lib
from app.ui.assets import icon
from app.ui.tokens import page_shell

INFO_JS = r"""
(function () {
  var tabs = $$('.info-tab'), panels = $$('.info-panel'), pill = document.getElementById('infoTabPill');
  var activeTab = 'terms';

  function movePill(btn) {
    if (!pill || !btn) return;
    pill.style.width = btn.offsetWidth + 'px';
    pill.style.transform = 'translate3d(' + btn.offsetLeft + 'px, 0, 0)';
    pill.classList.add('is-ready');
  }

  function setTab(id, pushHash) {
    var target = panels.find(function (p) { return p.getAttribute('data-info-panel') === id; });
    if (!target) id = 'terms';
    activeTab = id;
    tabs.forEach(function (t) {
      var on = t.getAttribute('data-info-tab') === id;
      t.classList.toggle('is-active', on);
      t.setAttribute('aria-selected', on ? 'true' : 'false');
      if (on) movePill(t);
    });
    panels.forEach(function (p) {
      var on = p.getAttribute('data-info-panel') === id;
      p.hidden = !on;
      p.classList.toggle('is-active', on);
    });
    var sc = document.getElementById('mSheetScroll');
    if (sc) sc.scrollTop = 0;
    if (pushHash && history.replaceState) {
      try { history.replaceState(null, '', '/info#' + id); } catch (e) {}
    }
  }

  tabs.forEach(function (t) {
    t.addEventListener('click', function () { setTab(t.getAttribute('data-info-tab'), true); });
  });

  /* Smooth accordion open/close */
  $$('details.info-card').forEach(function (d) {
    var sum = d.querySelector('summary'), body = d.querySelector('.info-card-body');
    if (!sum || !body) return;
    sum.addEventListener('click', function (e) {
      e.preventDefault();
      if (d.dataset.anim === '1') return;
      d.dataset.anim = '1';
      if (d.open) {
        body.style.maxHeight = body.scrollHeight + 'px';
        body.style.opacity = '1';
        requestAnimationFrame(function () {
          body.style.maxHeight = '0px';
          body.style.opacity = '0';
        });
        setTimeout(function () { d.open = false; body.style.maxHeight = ''; body.style.opacity = ''; d.dataset.anim = ''; }, 240);
      } else {
        d.open = true;
        var h = body.scrollHeight;
        body.style.maxHeight = '0px';
        body.style.opacity = '0';
        requestAnimationFrame(function () {
          body.style.maxHeight = h + 'px';
          body.style.opacity = '1';
        });
        setTimeout(function () { body.style.maxHeight = ''; body.style.opacity = ''; d.dataset.anim = ''; }, 260);
      }
    });
  });

  var backBtn = document.getElementById('infoBackBtn');
  if (backBtn) {
    backBtn.addEventListener('click', function () {
      if (window.history.length > 1) window.history.back();
      else window.location.href = '/settings';
    });
  }

  function syncFromHash() {
    var h = (location.hash || '').replace(/^#/, '').toLowerCase();
    if (h === 'tos') h = 'terms';
    if (h !== 'terms' && h !== 'privacy' && h !== 'security') h = 'terms';
    setTab(h, false);
  }
  window.addEventListener('hashchange', syncFromHash);
  window.addEventListener('resize', function () {
    var cur = document.querySelector('.info-tab.is-active');
    if (cur) movePill(cur);
  });
  requestAnimationFrame(syncFromHash);
})();
"""

def _info_card(ico, title, sub, body_html, open_default=False):
    esc = html_lib.escape
    open_attr = " open" if open_default else ""
    return (
        f'<details class="info-card"{open_attr}>'
        '<summary class="info-card-sum">'
        f'<span class="info-card-ico" aria-hidden="true">{icon(ico, 18)}</span>'
        '<span class="info-card-meta">'
        f'<span class="info-card-title">{esc(title)}</span>'
        f'<span class="info-card-sub">{esc(sub)}</span>'
        '</span>'
        f'<span class="info-card-chev" aria-hidden="true">{icon("chevron-down", 16)}</span>'
        '</summary>'
        f'<div class="info-card-body"><div class="info-card-inner">{body_html}</div></div>'
        '</details>'
    )

def render_info_page(settings=None, port=8080, token=""):
    terms_cards = "".join([
        _info_card(
            "file-text", "Local software license", "Runs entirely on your device under the MIT License.",
            "<p>KYOKO is free, open-source software executed locally on your device. You are responsible for ensuring you have the right to download, share, or seed any content you add to the queue.</p>",
            open_default=True,
        ),
        _info_card(
            "globe", "Third-party indexes & peers", "KYOKO does not host or moderate torrents.",
            "<p>Public search sources and peer swarms are independent third-party networks. Availability, accuracy, and legality of external content remain outside KYOKO&rsquo;s control.</p>",
        ),
        _info_card(
            "zap", "Data, storage & power controls", "Configurable caps to protect bandwidth and battery.",
            "<p>BitTorrent transfers use bandwidth, storage, and battery. Configure speed limits, daily data caps, storage limits, power optimization, and low-battery auto-pause (up to 20%) in Settings.</p>",
        ),
        _info_card(
            "shield-alert", "Security & malware check limits", "Automated scan results are not 100% accurate.",
            "<p>Malware Guard and security scans are best-effort heuristic and hash-reputation checks only—they are not 100% accurate, may miss new or obfuscated threats or flag legitimate software, and do not guarantee file safety.</p>",
        ),
        _info_card(
            "triangle-alert", "Warranty & liability", "Provided as-is without implied warranties.",
            "<p>KYOKO is provided &ldquo;as is&rdquo; without warranty of any kind. Always verify checksums for executables and keep backups of important files.</p>",
        ),
    ])

    privacy_cards = "".join([
        _info_card(
            "shield", "Zero accounts, zero telemetry", "No sign-up, no analytics, no Google Fonts requests.",
            "<p>KYOKO does not collect personal information, usage telemetry, crash analytics, or device identifiers. Fonts are bundled locally, and no third-party tracking scripts are loaded.</p>",
            open_default=True,
        ),
        _info_card(
            "hard-drive", "Local state & ephemeral mode", "Stored privately on your device only.",
            "<p>Settings, queue state, transfer history, and downloads stay on your device under owner-only permissions. Ephemeral mode avoids persisting queue/history/search traces on disk, and Panic wipe clears local traces and cached browser storage.</p>",
        ),
        _info_card(
            "radio", "Swarm visibility & proxies", "How BitTorrent, WebRTC, and proxy routing work.",
            "<p>Your IP address is visible to peers and trackers unless routed through a VPN or SOCKS5/Tor proxy. Proxy routing enforces fail-closed checks, disables local DNS leaks where supported, and pauses transfers if your proxy drops.</p>",
        ),
        _info_card(
            "scan-search", "Offline-first malware scanning", "Zero uploads by default; optional Advanced hash check.",
            "<p>Deep inspection of headers, PE sections, APK manifests, Office/OLE2 macros, PDFs, scripts, and archive bombs runs locally on your device, and desktop builds can call local Windows Defender or ClamAV. Optional Advanced-only online lookup sends SHA-256 hashes only (never files or filenames) to CIRCL Hashlookup, and VirusTotal or MalwareBazaar if you add API keys.</p>",
        ),
    ])

    security_cards = "".join([
        _info_card(
            "lock", "Loopback, origin & CSP hardening", "127.0.0.1 binding with strict session auth and nonces.",
            "<p>The embedded server binds strictly to loopback by default and protects API routes with HttpOnly SameSite=Strict cookies, exact host/scheme/port origin checks, auth lockout on GET and POST, rate limiting (up to 100,000 searches/day), and strict CSP nonces. Static docs pages never embed API tokens.</p>",
            open_default=True,
        ),
        _info_card(
            "shield-check", "SSRF, symlink & path containment", "Hardened network fetches and file isolation.",
            "<p>Outbound HTTP(S), RSS, and remote .torrent fetches validate redirects, block private/CGNAT/loopback/link-local IPs, pin resolved IPs against DNS rebinding, and cap response sizes. ZIP export, torrent creation, and deletions exclude state secrets and skip symlinks.</p>",
        ),
        _info_card(
            "key-round", "Encrypted backups & deep offline scans", "AES-256-GCM vaults, Defender/ClamAV, SHA-256/512.",
            "<p>Settings backups use AES-256-GCM + Argon2id (64 MiB, 3 iterations, 4 lanes; backward-compatible with PBKDF2-HMAC-SHA512), and sensitive settings and API keys are encrypted at rest. Scans inspect up to 10,000 files offline (Off/Normal/Strict levels) for PE packers, APK permissions, Office macros, PDF exploits, scripts, zip bombs, and bait lures with SHA-256/SHA-512 digests.</p>",
        ),
    ])

    body = (
        '<div class="info-page">'
        '<div class="info-top">'
        f'<button type="button" class="mb-circle-btn" id="infoBackBtn" aria-label="Back">{icon("chevron-left", 20)}</button>'
        '<span class="info-top-title" id="mbTitle">Info</span>'
        '</div>'
        '<div class="info-hero" id="mLargeTitle">'
        '<h1>Info</h1>'
        '<p class="info-hero-sub">Terms, Privacy &amp; Security</p>'
        '</div>'
        '<div class="info-sheet">'
        '<div class="info-tabs" role="tablist" aria-label="Info sections">'
        '<span class="info-tab-pill" id="infoTabPill" aria-hidden="true"></span>'
        '<button type="button" class="info-tab is-active" role="tab" aria-selected="true" data-info-tab="terms">Terms</button>'
        '<button type="button" class="info-tab" role="tab" aria-selected="false" data-info-tab="privacy">Privacy</button>'
        '<button type="button" class="info-tab" role="tab" aria-selected="false" data-info-tab="security">Security</button>'
        '</div>'
        '<div class="info-scroll" id="mSheetScroll">'
        '<section class="info-panel is-active" data-info-panel="terms">'
        '<div class="info-sec-lbl">Terms of Service</div>'
        f'<div class="info-card-group">{terms_cards}</div>'
        '</section>'
        '<section class="info-panel" data-info-panel="privacy" hidden>'
        '<div class="info-sec-lbl">Privacy Policy</div>'
        f'<div class="info-card-group">{privacy_cards}</div>'
        '</section>'
        '<section class="info-panel" data-info-panel="security" hidden>'
        '<div class="info-sec-lbl">Security Architecture</div>'
        f'<div class="info-card-group">{security_cards}</div>'
        '</section>'
        '</div></div></div>'
    )
    return page_shell("Info", "info", body, INFO_JS, settings=settings or {}, token="", surface_app=False)
