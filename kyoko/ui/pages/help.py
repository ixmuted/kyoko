"""Help & Documentation page (/help) renderer."""

from kyoko.ui.components import render_shell as _shell
from kyoko.ui.icons import icon

def render_help_page(default_theme="system"):
    body = f"""
<section class="docs-hero-split">
  <div class="docs-eyebrow">{icon("help", "ico-sm")}<span>Documentation</span></div>
  <h1 class="docs-title">How KYOKO works</h1>
  <p class="docs-lede">Quick reference for adding torrents, managing queue settings, searching custom endpoints, and keeping your local instance private.</p>
  <div class="docs-search">
    {icon("search", "ico")}
    <input id="help-search" type="search" placeholder="Search guides and FAQs (regex active)..." oninput="filterHelp()">
    <kbd>/</kbd>
  </div>
</section>

<section class="docs-transport">
  <div>
    <div class="docs-transport-label">Local Loopback Server</div>
    <div class="docs-transport-title">Bound exclusively to your device</div>
  </div>
  <div class="docs-transport-url">
    <code id="help-origin">http://127.0.0.1:8765</code>
    <button class="btn sm" type="button" onclick="kyokoCopyPath(window.location.origin)">Copy</button>
  </div>
</section>

<section class="guide-feature">
  <div class="tile">{icon("zap", "ico")}</div>
  <div>
    <h3 class="panel-title">Always-on Regex Filtering</h3>
    <p class="panel-sub" style="margin-top:4px;line-height:1.55">Every search box across Hub, Upload, History, Settings, and Help evaluates regular expressions live. If you type an incomplete pattern like <code>*</code> or <code>[</code>, KYOKO automatically falls back to safe literal matching.</p>
  </div>
</section>

<section class="guide-list" id="help-guides">
  <div class="guide-card" data-h="hub queue magnet torrent composer add paste">
    <div class="tile">{icon("activity", "ico")}</div>
    <div>
      <h3>Hub &amp; Queue</h3>
      <p>Paste magnet URIs, drop .torrent files into the composer, filter by status or category, and use the kebab menu to inspect files, scan SHA-512 hashes, or save archives.</p>
    </div>
  </div>
  <div class="guide-card" data-h="search torrents drawer custom url seeders">
    <div class="tile sky">{icon("search", "ico")}</div>
    <div>
      <h3>Search Torrents</h3>
      <p>Open Search Torrents from the Hub header or press <kbd>Ctrl+Shift+F</kbd>. Filter by minimum seeders or query any custom URL or RSS endpoint directly.</p>
    </div>
  </div>
  <div class="guide-card" data-h="upload create torrent seed piece size private">
    <div class="tile olive">{icon("upload_cloud", "ico")}</div>
    <div>
      <h3>Upload &amp; Seeding</h3>
      <p>Drop local files on the Upload page to generate a .torrent package and Magnet URI. Enable auto-seed to share immediately through the Hub queue.</p>
    </div>
  </div>
  <div class="guide-card" data-h="settings theme keyboard shortcuts sequential paused">
    <div class="tile fig">{icon("settings", "ico")}</div>
    <div>
      <h3>Settings &amp; Shortcuts</h3>
      <p>Switch themes, configure Sequential Download and Start Paused defaults, remap keyboard shortcuts, or toggle Advanced mode for proxies, RSS, and E2EE backups.</p>
    </div>
  </div>
</section>

<section style="margin-top:32px">
  <h2 class="hm-h2" style="font-size:24px;margin-bottom:14px">Frequently asked questions</h2>
  <div class="hm-faq" id="help-faq">
    <details class="hm-faq-item" data-h="sequential start paused settings">
      <summary>Where did Sequential Download and Start Paused move?</summary>
      <div class="hlp-details-body"><p>Both toggles are configured under Settings → Transfers &amp; Queue so the Hub composer stays uncluttered.</p></div>
    </details>
    <details class="hm-faq-item" data-h="keyboard shortcuts remap">
      <summary>How do I customize keyboard shortcuts?</summary>
      <div class="hlp-details-body"><p>Open Settings → Keyboard Shortcuts, click Record next to any action, press your new key combo, and click Save Shortcuts.</p></div>
    </details>
    <details class="hm-faq-item" data-h="zip save to device direct download">
      <summary>How does Save to Device work for multi-file torrents?</summary>
      <div class="hlp-details-body"><p>By default, single files stream directly and folders are packaged into a temporary ZIP archive. You can change this under Settings → Notifications &amp; Packaging.</p></div>
    </details>
    <details class="hm-faq-item" data-h="security sha512 malware scan">
      <summary>What does the SHA-512 Safety Scan check?</summary>
      <div class="hlp-details-body"><p>It computes a SHA-512 digest of the downloaded payload and inspects filenames and headers for double extensions or risky executable binaries.</p></div>
    </details>
  </div>
</section>

<section class="docs-policies">
  <a class="docs-policy-card" href="/privacy">
    <div class="tile cactus">{icon("shield_check", "ico")}</div>
    <h3>Privacy Policy</h3>
    <p>How local data, session cookies, and zero telemetry work.</p>
  </a>
  <a class="docs-policy-card" href="/terms">
    <div class="tile">{icon("file_text", "ico")}</div>
    <h3>Terms of Service</h3>
    <p>Usage guidelines and software license responsibilities.</p>
  </a>
  <a class="docs-policy-card" href="/settings">
    <div class="tile sky">{icon("sliders", "ico")}</div>
    <h3>Workspace Settings</h3>
    <p>Configure themes, shortcuts, speed limits, and security.</p>
  </a>
</section>
"""

    script = """
(function(){
  var ep = document.getElementById('help-origin');
  if (ep && window.location && window.location.origin) ep.textContent = window.location.origin;
})();
function filterHelp() {
  var q = (document.getElementById('help-search').value || '').trim();
  document.querySelectorAll('#help-guides .guide-card, #help-faq .hm-faq-item').forEach(function(el) {
    var txt = (el.textContent || '') + ' ' + (el.getAttribute('data-h') || '');
    el.style.display = window.kyokoMatch(txt, q) ? '' : 'none';
  });
}
"""
    return _shell("Help", "help", body, script, default_theme=default_theme, page_cls="wide", surface_app=False)

