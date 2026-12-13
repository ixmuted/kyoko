# kyoko/ui_docs.py — Help, Privacy and Terms pages (Krix docs-kit layout).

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
    return (f'<div class="doc-code"><div class="doc-code-head"><span>{html_lib.escape(label)}</span>'
            f'<button class="btn sm" type="button" data-copy-target="{cid}">{icon("copy", 14)}<span>Copy</span></button></div>'
            f'<pre id="{cid}">{html_lib.escape(text)}</pre></div>')


def _call(tint, ico, title, text):
    return (f'<div class="doc-callout" data-tint="{tint}">{icon(ico, 18)}<div><div class="doc-callout-title">{title}</div>'
            f'<div class="doc-callout-text">{text}</div></div></div>')


def _doc_page(title, active, sections, hero, extra_top="", tabs="", end=""):
    toc = "".join(f'<a href="#{sid}">{html_lib.escape(st)}</a>' for sid, st, _ in sections)
    secs = "".join(f'<section id="{sid}"><h2>{html_lib.escape(st)}</h2>{body}</section>' for sid, st, body in sections)
    body = f"""
<div class="page docs-page">
  {tabs}
  {hero}
  {extra_top}
  <div class="docs-layout"><nav class="toc" aria-label="On this page"><div class="toc-title">On this page</div>{toc}</nav>
    <article class="doc">{secs}<div class="empty hidden" id="docEmpty"><h3>Nothing matches</h3><p>Try fewer words.</p></div>{end}</article></div>
</div>"""
    return body


def _legal_tabs(active):
    def t(href, label, key):
        return f'<a class="nav-pill{" active" if active == key else ""}" href="{href}">{label}</a>'
    return f'<div class="tabs legal-tabs">{t("/privacy", "Privacy", "privacy")}{t("/terms", "Terms", "terms")}</div>'


def render_help_page(settings=None, port=8080, token=""):
    port = int(port or 8080)
    sections = [
        ("start", "Getting started",
         f'<p>Kyoko is a small Python program that runs on your computer and serves this interface. Start it, open the address it prints, and you are ready.</p>'
         + _code("terminal", f"python3 kyoko.py --daemon --port {port}", "c1")
         + f'<p>Then open <code>http://127.0.0.1:{port}</code>. In Google Colab, run the notebook cell instead and click the link it shows.</p>'
         + _call("sky", "info", "Engine unreachable?", "If the dashboard shows a red banner, the Python process stopped. Start it again with the command above.")),
        ("adding", "Adding downloads",
         '<p>On the <a href="/dashboard">Dashboard</a>, paste one or more magnet links, 40-character info hashes or .torrent URLs into the box and press <strong>Add to queue</strong>. You can also drop .torrent files onto the box or use <strong>Import .torrent</strong>.</p>'
         '<ul><li><strong>Category</strong> decides the sub-folder the files are saved in.</li><li><strong>Sequential</strong> downloads pieces in order, useful for video.</li><li><strong>Start paused</strong> adds the transfer without starting it. Set your defaults in <a href="/settings">Settings</a>.</li></ul>'),
        ("search", "Searching for torrents",
         '<p>Press the search icon in the top bar. Kyoko queries APIBay, Internet Archive and YTS together, plus any custom sources you saved in Settings.</p>'
         '<ul><li><strong>Seeders</strong> hides results with fewer seeders than you choose.</li><li><strong>Custom URL</strong> searches one website or feed. Put <code>{query}</code> where the search words go, or paste a page that lists magnet links.</li></ul>'
         '<h3>Patterns always work</h3><p>Every search box understands regular expressions. If your text is not a valid pattern, Kyoko falls back to matching all the words.</p>'
         + _code("examples", "1080p|720p        either quality\n^ubuntu.*24\\.04  starts with ubuntu, mentions 24.04\ns0[1-3]e\\d+      season 1 to 3 episodes", "c2")),
        ("manage", "Managing transfers",
         '<p>Each card has a pause or resume button and a <strong>⋮</strong> menu with: inspect and choose files, reorder, save to device, open folder, copy path, rename, force start, recheck, safety scan and remove.</p>'
         '<p>Select several cards with their checkboxes to pause, resume, zip or remove them together. The gauge button in the top bar toggles your alternative speed limits.</p>'),
        ("saving", "Saving files to your device",
         '<p><strong>Save to device</strong> sends finished files to your browser. A single file streams directly. Several files are zipped first. Change this in Settings under Display and saving.</p>'
         + _call("olive", "hard-drive-download", "Files stay on disk", "Saving to your device copies the files through the browser. The originals remain in your download folder.")),
        ("create", "Creating a torrent",
         '<p>Open <a href="/upload">Upload</a>, choose files (up to 24 MB through the browser) or enter any local file or folder path. Kyoko builds a real .torrent and magnet link, and can start seeding right away. Torrents you create are listed below the form.</p>'),
        ("settings", "Settings explained",
         '<ul><li><strong>Standard / Advanced</strong> — one button switches how many options are shown.</li><li><strong>Alternative speed</strong> — a second pair of limits, switchable manually or by schedule.</li><li><strong>Network, Engine tuning</strong> — marked <em>restart</em>; they are applied when the engine starts.</li><li><strong>Categories and rules</strong> — sort new transfers by file extension.</li><li><strong>RSS</strong> — queue feed items whose titles match your pattern.</li></ul>'),
        ("drive", "Google Colab and Drive",
         '<p>When Kyoko runs in Colab, <strong>Mount Drive</strong> connects your Google Drive and the Drive setting can copy finished downloads there automatically. Outside Colab these controls are inactive.</p>'),
        ("extension", "Browser extension",
         '<p>The extension in the <code>extension</code> folder sends magnet links to Kyoko. Pair it by copying your access token from Settings, Security and privacy, Access token. Rotating the token signs the extension out until you paste the new one.</p>'),
        ("trouble", "Troubleshooting",
         '<h3>Stuck on “Fetching metadata”</h3><p>The magnet has no reachable peers yet. Wait a few minutes, check that DHT is on in Settings, or try another source.</p>'
         '<h3>Slow downloads</h3><p>Raise the parallel limit, clear speed limits, make sure your router allows the BitTorrent port, and avoid VPN or proxy settings that block peers.</p>'
         '<h3>Port already in use</h3><p>Start Kyoko with a different port: <code>python3 kyoko.py --daemon --port 8090</code>.</p>'
         '<h3>Save to device does nothing</h3><p>Make sure the transfer has finished and the files still exist. The inspector shows what is on disk.</p>'),
    ]
    cards = [
        ("start", "rocket", "Get started", "Run Kyoko and open it.", "clay"),
        ("adding", "plus", "Add downloads", "Magnets, hashes, .torrent files.", "sky"),
        ("search", "search", "Search", "Sources, filters and patterns.", "olive"),
        ("manage", "sliders-horizontal", "Manage", "Pause, reorder, inspect.", "kraft"),
        ("create", "cloud-upload", "Create torrents", "Package your own files.", "fig"),
        ("trouble", "life-buoy" if False else "triangle-alert", "Troubleshoot", "Fix common problems.", "cactus"),
    ]
    cards_html = "".join(
        f'<a class="docs-card" href="#{sid}" data-tint="{tint}" data-search="{html_lib.escape(t + " " + d)}"><span class="tile">{icon(ic, 20)}</span><h3>{t}</h3><p>{d}</p></a>'
        for sid, ic, t, d, tint in cards)
    hero = (f'<header class="docs-hero"><h1 class="docs-title">How can we help?</h1><p class="docs-lede">Short guides for everything Kyoko does, from your first download to tuning the engine.</p>'
            f'<div class="docs-search">{icon("search", 18)}<input id="docQ" type="text" placeholder="Search the help" aria-label="Search the help" autocomplete="off"></div></header>')
    body = _doc_page("Help", "help", sections, hero, extra_top=f'<div class="docs-cards" style="margin-bottom:40px">{cards_html}</div>',
                     end='<div class="doc-end"><div><h3>Still stuck?</h3><p>Open an issue with what you tried and any message you saw.</p></div>'
                         f'<a class="btn primary" href="https://github.com/ixmuted/kyoko/issues" target="_blank" rel="noopener noreferrer">{icon("github", 16)}<span>Open an issue</span></a></div>')
    return page_shell("Help", "help", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_privacy_page(settings=None, port=8080, token=""):
    facts = [("clay", "hard-drive", "Stored on your device", "Settings, history and created torrents live in your own state folder."),
             ("olive", "shield-check", "No telemetry", "Kyoko has no analytics, ads or accounts."),
             ("sky", "globe", "Network only when needed", "Searches, tracker lists and the peers you download from.")]
    facts_html = '<div class="doc-facts">' + "".join(
        f'<div class="doc-fact" data-tint="{t}"><span class="tile sm">{icon(i, 18)}</span><h3>{h}</h3><p>{p}</p></div>' for t, i, h, p in facts) + "</div>"
    sections = [
        ("stores", "What Kyoko stores",
         '<p>Everything is saved as files on the computer running Kyoko, inside its state folder (by default <code>~/.kyoko</code>):</p>'
         '<ul><li>Your settings, including categories, RSS feeds and custom search sources.</li><li>Transfer history and saved uploads.</li><li>Torrents you create, and temporary ZIP files made for “Save to device”.</li><li>An engine log and, if enabled, a security log.</li><li>Your search history, unless “Don’t save search history” is on.</li></ul>'
         '<p>Downloaded files are saved in the download folder you choose.</p>'),
        ("network", "What leaves your device",
         '<p>Kyoko contacts the network only when you ask it to or when BitTorrent requires it:</p>'
         '<ul><li><strong>Searches</strong> go to APIBay, Internet Archive, YTS and any custom sources you added. Those services see your query and IP address.</li><li><strong>Tracker lists</strong> are refreshed from public lists hosted on GitHub and jsDelivr.</li><li><strong>BitTorrent peers and trackers</strong> see your IP address and the files you share or request. Use a proxy or VPN if that matters to you.</li><li><strong>RSS feeds</strong> you add are fetched on your schedule.</li><li><strong>Google Colab and Drive</strong> are used only if you run Kyoko there and turn on Drive copying.</li></ul>'
         + _call("kraft", "triangle-alert", "Public by nature", "BitTorrent is a public protocol. Anyone in a swarm can see which IP addresses are sharing a file.")),
        ("cookie", "Cookie",
         '<p>Kyoko sets one cookie named <code>kyoko_session</code>. It is HttpOnly, SameSite=Strict and only proves that your browser holds the access token. It is not used for tracking, and there are no third-party cookies.</p>'),
        ("access", "Who can reach Kyoko",
         '<p>By default Kyoko listens on <code>127.0.0.1</code>, so only programs on your computer can connect. Every request needs your access token and a matching origin. You can allow devices on your network in Settings; if you do, list their addresses and keep the token private.</p>'),
        ("control", "Your controls",
         '<ul><li>Delete individual history entries, a date range, or everything from <a href="/history">History</a>.</li><li>Clear search history, delete all Kyoko data, or run a panic wipe from <a href="/settings">Settings</a>.</li><li>Export or restore an encrypted backup protected by your passphrase. Kyoko cannot recover a lost passphrase.</li></ul>'),
        ("changes", "Changes and contact",
         '<p>If this policy changes, the updated text ships with the new version of Kyoko. Questions go to the <a href="https://github.com/ixmuted/kyoko/issues" target="_blank" rel="noopener noreferrer">issue tracker</a>.</p>'),
    ]
    hero = ('<header class="docs-hero" style="padding-bottom:20px"><h1 class="docs-title">Privacy</h1><p class="docs-lede">Kyoko runs on your computer and keeps your data there. This page explains exactly what is stored and what is sent.</p>'
            '<div class="doc-meta"><span class="badge">Plain language</span><span>Applies to the Kyoko software</span></div></header>')
    body = _doc_page("Privacy", "privacy", sections, hero, extra_top=facts_html, tabs=_legal_tabs("privacy"))
    return page_shell("Privacy", "privacy", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)


def render_terms_page(settings=None, port=8080, token=""):
    sections = [
        ("use", "Using Kyoko",
         '<p>Kyoko is free software that manages BitTorrent downloads on your own computer. By using it you agree to these terms.</p>'),
        ("content", "Your responsibility for content",
         '<p>Kyoko does not host, index or review any content. Search results come from third-party websites. You are solely responsible for what you search for, download, create and share, and for following the copyright and other laws that apply to you.</p>'
         + _call("clay", "triangle-alert", "Only share what you may share", "Use Kyoko for content you have the right to download or distribute, such as public-domain, openly licensed or your own work.")),
        ("third", "Third-party services",
         '<p>Search sources, trackers, peers and Google services are run by others and may change or disappear at any time. Kyoko has no control over them or the files they offer.</p>'),
        ("safety", "Downloaded files",
         '<p>Files from the internet can be unsafe. The built-in scan checks file names, headers and a SHA-512 hash, but it is not antivirus software and cannot guarantee a file is safe.</p>'),
        ("warranty", "No warranty",
         '<p>Kyoko is provided “as is”, without warranties of any kind. The authors are not liable for lost data, damage or any consequences of using the software, to the extent the law allows.</p>'),
        ("license", "Licence and changes",
         '<p>The source code is published at <a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>. Updated terms ship with new versions of the software.</p>'),
    ]
    hero = ('<header class="docs-hero" style="padding-bottom:20px"><h1 class="docs-title">Terms</h1><p class="docs-lede">The short version: it runs on your machine, you choose what to download, and you are responsible for it.</p></header>')
    body = _doc_page("Terms", "terms", sections, hero, tabs=_legal_tabs("terms"))
    return page_shell("Terms", "terms", body, DOCS_JS, settings=settings or {}, token=token, surface_app=False)
