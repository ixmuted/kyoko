# kyoko/ui_docs.py — Help, Privacy, and Terms pages (clean layout without Documentation/Read-next clutter).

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
  var q = document.getElementById('docQ');
  if (q) {
    var cards = $$('[data-search]'), empty = document.getElementById('docEmpty');
    q.addEventListener('input', function () {
      var m = makeMatcher(q.value), shown = 0;
      secs.forEach(function (s) { var ok = m(s.textContent); s.style.display = ok ? '' : 'none'; if (ok) shown++; });
      links.forEach(function (a) { var s = document.querySelector(a.getAttribute('href')); a.style.display = s && s.style.display === 'none' ? 'none' : ''; });
      cards.forEach(function (c) { c.style.display = m(c.getAttribute('data-search')) ? '' : 'none'; });
      if (empty) empty.classList.toggle('hidden', shown > 0);
    });
  }
})();
"""


def _code(label, text, cid):
    return (
        f'<div class="doc-code"><div class="doc-code-head"><span>{html_lib.escape(label)}</span>'
        f'<button class="btn sm" type="button" data-copy-target="{cid}">{icon("copy", 14)}<span>Copy</span></button></div>'
        f'<pre id="{cid}">{html_lib.escape(text)}</pre></div>'
    )


def _call(tint, ico, title, text):
    return (
        f'<div class="doc-callout" data-tint="{tint}">{icon(ico, 18)}<div><div class="doc-callout-title">{title}</div>'
        f'<div class="doc-callout-text">{text}</div></div></div>'
    )


def _doc_page(sections, extra_top="", tabs=""):
    toc = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    secs = "".join(f'<section id="{sid}"><h2>{html_lib.escape(st)}</h2>{body}</section>' for sid, st, body in sections)
    return f"""
<div class="page docs-page">
  {tabs}
  {extra_top}
  <div class="docs-layout">
    <nav class="toc" aria-label="On this page"><div class="toc-title">On this page</div>{toc}</nav>
    <article class="doc">{secs}<div class="empty hidden" id="docEmpty"><h3>Nothing matches</h3><p>Try fewer words.</p></div></article>
  </div>
</div>"""


def _legal_tabs(active):
    def t(href, label, key):
        return f'<a class="nav-pill{" active" if active == key else ""}" href="{href}">{label}</a>'
    return f'<div class="tabs legal-tabs" style="margin-bottom:24px">{t("/privacy", "Privacy", "privacy")}{t("/terms", "Terms", "terms")}</div>'


def render_help_page(settings=None, port=8080, token=""):
    port = int(port or 8080)
    sections = [
        ("start", "Getting started",
         '<p>Kyoko is a lightweight local Python server that manages downloads and serves this interface.</p>'
         + _code("terminal", f"python3 kyoko.py --daemon --port {port}", "c1")
         + f'<p>Open <code>http://127.0.0.1:{port}</code> once started. In Google Colab, run the notebook cell and open the generated URL.</p>'
         + _call("sky", "info", "Engine unreachable?", "If Hub shows an offline banner, restart the Python process with the command above.")),
        ("adding", "Adding downloads",
         '<p>In <a href="/dashboard">Hub</a>, paste one or more magnet URLs, 40-character info hashes, or .torrent URLs (separated by commas or new lines) and click <strong>Add to queue</strong>. You can also drag and drop .torrent files or click <strong>Import .torrent</strong>.</p>'
         '<ul><li><strong>Sequential</strong> downloads pieces in order for media playback.</li><li><strong>Start paused</strong> queues transfers without starting them immediately.</li><li><strong>WebRTC</strong> enables browser WebTorrent hybrid support.</li></ul>'),
        ("search", "Searching for torrents",
         '<p>Open the search icon in the top bar (or press <kbd>Ctrl+K</kbd>). Kyoko searches APIBay, Internet Archive, and YTS alongside your saved custom sources.</p>'
         '<ul><li><strong>Seeders</strong> filters out low-seeder results.</li><li><strong>Custom URL</strong> searches any site using <code>{query}</code> or scrapes a page listing magnet links.</li></ul>'
         '<h3>Regex patterns</h3><p>Every search input supports regular expressions with automatic plain-word fallback.</p>'
         + _code("examples", "1080p|720p        either quality\n^ubuntu.*24\\.04  starts with ubuntu, mentions 24.04\ns0[1-3]e\\d+      season 1 to 3 episodes", "c2")),
        ("manage", "Managing transfers",
         '<p>Each transfer card includes pause/resume and a <strong>⋮</strong> kebab menu for inspecting files, reordering, saving to device, opening folders, renaming, rechecking, SHA-512 safety scans, and removal.</p>'
         '<p>Use checkboxes for bulk pause, resume, ZIP download, or removal. Toggle alternative speed limits using the gauge button in the top bar.</p>'),
        ("saving", "Saving files to your device",
         '<p><strong>Save to device</strong> sends finished files to your browser. Single files stream directly; multi-file folders are zipped automatically. Configure ZIP behavior in Settings.</p>'
         + _call("olive", "hard-drive-download", "Files stay on disk", "Saving to your device copies files through the browser while keeping originals in your download folder.")),
        ("create", "Creating a torrent",
         '<p>Open <a href="/upload">Upload</a>, drag files (up to 24 MB via browser) or browse a local file/folder path. Kyoko builds a .torrent file and magnet link and can seed it immediately.</p>'),
        ("settings", "Settings & shortcuts",
         '<ul><li><strong>Appearance</strong> — choose Light, Dark, or System theme.</li><li><strong>Keyboard shortcuts</strong> — click any shortcut in Settings to rebind it.</li><li><strong>Notifications</strong> — enable browser notifications, upload custom audio, and test playback.</li><li><strong>Advanced settings</strong> — reveal network, aria2 tuning, RSS, and security controls from the button at the bottom of Settings.</li></ul>'),
        ("drive", "Google Colab and Drive",
         '<p>In Google Colab, click <strong>Mount Drive</strong> to connect Google Drive and optionally sync completed downloads automatically.</p>'),
        ("extension", "Browser extension",
         '<p>Load the <code>extension</code> folder in your browser. When Kyoko is running locally, the extension pairs automatically without manual token entry. The extension workspace hosts the same Hub interface.</p>'),
        ("trouble", "Troubleshooting",
         '<h3>Stuck on “Fetching metadata”</h3><p>The magnet has no reachable peers yet. Check that DHT is enabled in Settings or try another source.</p>'
         '<h3>Slow downloads</h3><p>Increase parallel downloads, clear speed limits, and verify your BitTorrent port is reachable.</p>'
         '<h3>Port already in use</h3><p>Launch Kyoko on another port: <code>python3 kyoko.py --daemon --port 8090</code>.</p>'),
    ]
    cards = [
        ("start", "rocket", "Get started", "Run Kyoko and open Hub.", "clay"),
        ("adding", "plus", "Add downloads", "Magnets, hashes, .torrent files.", "sky"),
        ("search", "search", "Search", "Indexes, filters, and regex.", "olive"),
        ("manage", "sliders-horizontal", "Manage", "Pause, reorder, inspect.", "kraft"),
        ("create", "torrent", "Create torrents", "Package your own files.", "fig"),
        ("trouble", "triangle-alert", "Troubleshoot", "Resolve common issues.", "cactus"),
    ]
    cards_html = "".join(
        f'<a class="docs-card" href="#{sid}" data-tint="{tint}" data-search="{html_lib.escape(t + " " + d)}"><span class="tile">{icon(ic, 20)}</span><h3>{t}</h3><p>{d}</p></a>'
        for sid, ic, t, d, tint in cards
    )
    top = (
        f'<div style="margin-bottom:24px"><div class="search block" id="docSearch">'
        f'<span>{icon("search", 16)}</span>'
        f'<input id="docQ" type="text" placeholder="" aria-label="Search help" autocomplete="off">'
        f'<button type="button" class="clear" aria-label="Clear search">{icon("x", 14)}</button></div></div>'
        f'<div class="docs-cards" style="margin-bottom:32px">{cards_html}</div>'
    )
    body = _doc_page(sections, extra_top=top)
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_privacy_page(settings=None, port=8080, token=""):
    facts = [
        ("clay", "hard-drive", "Stored on your device", "Settings, history, and created torrents stay in your local state folder."),
        ("olive", "shield-check", "No telemetry", "Zero analytics, ads, or external accounts."),
        ("sky", "globe", "Network only on demand", "Searches, public tracker lists, and peers you connect to."),
    ]
    facts_html = '<div class="doc-facts" style="margin-bottom:28px">' + "".join(
        f'<div class="doc-fact" data-tint="{t}"><span class="tile sm">{icon(i, 18)}</span><h3>{h}</h3><p>{p}</p></div>'
        for t, i, h, p in facts
    ) + "</div>"
    sections = [
        ("stores", "What Kyoko stores",
         '<p>All state is stored locally inside your state folder (default <code>~/.kyoko</code>):</p>'
         '<ul><li>Settings, categories, RSS feeds, keyboard shortcuts, and custom search sources.</li><li>Transfer history and published torrents.</li><li>Created .torrent files and temporary ZIP archives.</li><li>Engine log and optional security audit log.</li><li>Search history unless ephemeral mode is enabled.</li></ul>'
         '<p>Downloaded files are saved in your chosen download folder.</p>'),
        ("network", "What leaves your device",
         '<p>Kyoko only makes network requests when you search, refresh trackers, or run transfers:</p>'
         '<ul><li><strong>Searches</strong> query APIBay, Internet Archive, YTS, and any custom sources you added.</li><li><strong>Tracker lists</strong> refresh from public lists on GitHub and jsDelivr.</li><li><strong>BitTorrent peers and trackers</strong> see your IP address and active swarm info. Use a VPN or SOCKS5 proxy if needed.</li><li><strong>RSS feeds</strong> are fetched on your configured interval.</li><li><strong>Google Drive</strong> is used only if you run in Colab and enable Drive sync.</li></ul>'
         + _call("kraft", "triangle-alert", "Public by nature", "BitTorrent is a public peer-to-peer protocol. Peers in a swarm can see participating IP addresses.")),
        ("cookie", "Cookies & local storage",
         '<p>Kyoko sets one HttpOnly, SameSite=Strict cookie (<code>kyoko_session</code>) to authenticate your browser session with the local engine. Local storage holds UI preferences such as pinned history items and cookie consent. There are no third-party cookies.</p>'),
        ("access", "Who can reach Kyoko",
         '<p>By default Kyoko binds to <code>127.0.0.1</code> and checks your access token and request origin on every call. If you enable LAN access in Settings, restrict allowed IP ranges and protect your token.</p>'),
        ("control", "Your controls",
         '<ul><li>Delete individual items or selections in <a href="/history">History</a>.</li><li>Clear transfer history, clear search history, delete all data, or run a panic wipe in <a href="/settings">Settings</a>.</li><li>Export or restore passphrase-encrypted vaults at any time.</li></ul>'),
    ]
    body = _doc_page(sections, extra_top=facts_html, tabs=_legal_tabs("privacy"))
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("use", "Using Kyoko",
         '<p>Kyoko is open-source software that manages BitTorrent and WebRTC transfers on your own device. By using it, you agree to these terms.</p>'),
        ("content", "Your responsibility for content",
         '<p>Kyoko does not host, index, or curate third-party content. Search results come from external sources. You are solely responsible for what you search, download, create, or share, and for complying with applicable laws.</p>'
         + _call("clay", "triangle-alert", "Share responsibly", "Only download and distribute content you have the right to access or share.")),
        ("third", "Third-party services",
         '<p>Search indexes, trackers, peers, and Google Drive are external services outside Kyoko’s control and may change or become unavailable at any time.</p>'),
        ("safety", "Downloaded files",
         '<p>The built-in SHA-512 and header safety scan flags common risks, but it is not a replacement for antivirus software.</p>'),
        ("warranty", "No warranty",
         '<p>Kyoko is provided “as is” without warranty of any kind. The authors are not liable for data loss, damages, or consequences arising from use of the software.</p>'),
        ("license", "Licence",
         '<p>Source code is published at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p>'),
    ]
    body = _doc_page(sections, tabs=_legal_tabs("terms"))
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)
