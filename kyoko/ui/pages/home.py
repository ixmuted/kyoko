"""Home landing page (/) renderer."""

import html as _html
import json
from kyoko.ui.components import render_shell as _shell
from kyoko.ui.icons import icon

def render_home_page(manager, port, token):
    s = manager.get_settings() if hasattr(manager, "get_settings") else {}
    theme = s.get("theme", "system")
    t_fmt = s.get("time_format", "12h")
    endpoint = f"http://127.0.0.1:{port}"

    body = f"""
<div class="hm">
  <section class="hm-hero">
    <div>
      <h1 class="hm-title"><strong>KYOKO</strong><br>Fast, private BitTorrent on your own machine.</h1>
      <p class="hm-lead">Download, inspect, and seed torrents through a calm web interface bound to localhost. Zero telemetry, real-time file selection, built-in SHA-512 scanning, and encrypted settings backups.</p>
      <div class="hm-endpoint">
        <code id="hm-ep">{_html.escape(endpoint)}</code>
        <button class="btn sm" type="button" onclick="kyokoCopyPath('{_html.escape(endpoint)}')">{icon("copy", "ico-sm")}<span>Copy</span></button>
      </div>
      <div class="hm-cta">
        <a class="btn primary" href="/hub">{icon("activity", "ico-sm")}<span>Open Hub</span></a>
        <a class="btn" href="/upload">{icon("upload_cloud", "ico-sm")}<span>Upload &amp; Seed</span></a>
        <a class="btn ghost" href="/help">{icon("help", "ico-sm")}<span>Documentation</span></a>
      </div>
    </div>
    <div class="hm-term" aria-label="Live command preview">
      <div class="hm-term-head">
        <span class="hm-dots"><span></span><span></span><span></span></span>
        <span>kyoko — 127.0.0.1:{port}</span>
      </div>
      <div class="hm-term-body">
        <div class="hm-dim"># Local BitTorrent daemon active</div>
        <div class="hm-line"><span class="hm-prompt">$</span><span id="hm-cmd">kyoko add "magnet:?xt=urn:btih:..."</span><span class="hm-cur"></span></div>
        <div class="hm-out" id="hm-out">Queued · DHT + PEX connected · 48 peers</div>
      </div>
    </div>
  </section>

  <section class="hm-stats" aria-label="Live instance stats">
    <div class="hm-stat"><div class="hm-stat-n" id="hs-act">0</div><div class="hm-stat-l">Active transfers</div></div>
    <div class="hm-stat"><div class="hm-stat-n" id="hs-done">0</div><div class="hm-stat-l">Completed ready</div></div>
    <div class="hm-stat"><div class="hm-stat-n" id="hs-up">0</div><div class="hm-stat-l">Published torrents</div></div>
    <div class="hm-stat"><div class="hm-stat-n" id="hs-tr">0</div><div class="hm-stat-l">Active trackers</div></div>
  </section>

  <section>
    <div class="hm-sec-head">
      <div class="hm-eyebrow">Workflow</div>
      <h2 class="hm-h2">Three steps from link to verified files</h2>
      <p class="hm-sub">No bloated desktop windows or hidden background daemons. Everything runs transparently in your browser.</p>
    </div>
    <div class="hm-steps">
      <div class="hm-step">
        <div class="hm-step-n">01</div>
        <h3>Add magnets or .torrent files</h3>
        <p>Paste a magnet URI, drop .torrent files into the composer, or query public indexes and custom endpoints directly from the Search drawer.</p>
      </div>
      <div class="hm-step">
        <div class="hm-step-n">02</div>
        <h3>Select files &amp; control bandwidth</h3>
        <p>Pick individual files inside a torrent, toggle alternative speed limits, reorder queue priority, and stream pieces sequentially when needed.</p>
      </div>
      <div class="hm-step">
        <div class="hm-step-n">03</div>
        <h3>Verify, save, or seed back</h3>
        <p>Run SHA-512 checksum and extension safety scans, download zipped archives to any device, or create new .torrent packages on the Upload page.</p>
      </div>
    </div>
  </section>

  <section>
    <div class="hm-sec-head">
      <div class="hm-eyebrow">Capabilities</div>
      <h2 class="hm-h2">Built for everyday reliability</h2>
    </div>
    <div class="hm-caps">
      <div class="hm-cap">
        <div class="hm-cap-text">
          <div class="hm-eyebrow">Transfer Engine</div>
          <h3>Responsive queue with selective file downloads</h3>
          <p>Filter transfers with always-on regex matching, inspect live tracker health, switch categories, and batch-pause, resume, or archive multiple jobs at once.</p>
          <a class="btn" href="/hub">Go to Hub</a>
        </div>
        <div class="hm-specs">
          <div class="hm-spec"><span>Search Engine</span><strong>Always-on regex with safe literal fallback</strong></div>
          <div class="hm-spec"><span>Packaging</span><strong>Direct file stream or multi-item ZIP download</strong></div>
          <div class="hm-spec"><span>Automation</span><strong>RSS feed polling &amp; custom search URLs</strong></div>
        </div>
      </div>
      <div class="hm-cap">
        <div class="hm-cap-text">
          <div class="hm-eyebrow">Creation &amp; Sharing</div>
          <h3>Package local files into shareable torrents</h3>
          <p>Turn any set of local files into a standard .torrent file and Magnet URI with configurable piece sizes, custom trackers, and optional private flags.</p>
          <a class="btn" href="/upload">Open Upload</a>
        </div>
        <div class="hm-specs">
          <div class="hm-spec"><span>Piece Sizes</span><strong>Auto, 256 KB, 512 KB, 1 MB, 2 MB, 4 MB</strong></div>
          <div class="hm-spec"><span>Seeding</span><strong>Immediate local seeding after creation</strong></div>
          <div class="hm-spec"><span>History</span><strong>Full searchable ledger with date-range pruning</strong></div>
        </div>
      </div>
    </div>
  </section>

  <section>
    <div class="hm-sec-head">
      <div class="hm-eyebrow">Highlights</div>
      <h2 class="hm-h2">Everything included, nothing bolted on</h2>
    </div>
    <div class="features-grid">
      <div class="feature-card">
        <div class="feature-icon">{icon("search", "ico")}</div>
        <div class="feature-title">Always-On Regex Search</div>
        <div class="feature-desc">Filter queues, history, uploads, settings, and live torrent searches with instant regex and safe literal fallback.</div>
      </div>
      <div class="feature-card">
        <div class="feature-icon">{icon("scan_shield", "ico")}</div>
        <div class="feature-title">SHA-512 Safety Scanner</div>
        <div class="feature-desc">Inspect completed transfers for suspicious executable headers, double extensions, and verify cryptographic hashes.</div>
      </div>
      <div class="feature-card">
        <div class="feature-icon">{icon("keyboard", "ico")}</div>
        <div class="feature-title">Custom Keyboard Shortcuts</div>
        <div class="feature-desc">Navigate pages, focus search, toggle alt-speed, and switch themes from the keyboard with remappable bindings in Settings.</div>
      </div>
      <div class="feature-card">
        <div class="feature-icon">{icon("rss", "ico")}</div>
        <div class="feature-title">RSS &amp; Custom Endpoints</div>
        <div class="feature-desc">Subscribe to torrent RSS feeds or point Search Torrents at any custom URL template or JSON/HTML index.</div>
      </div>
      <div class="feature-card">
        <div class="feature-icon">{icon("lock", "ico")}</div>
        <div class="feature-title">Encrypted Vault Backups</div>
        <div class="feature-desc">Export and restore your configuration, trackers, and rules inside a passphrase-protected encrypted vault file.</div>
      </div>
      <div class="feature-card">
        <div class="feature-icon">{icon("gauge", "ico")}</div>
        <div class="feature-title">Precision Bandwidth Control</div>
        <div class="feature-desc">Set global limits, one-click alternative speed throttling, sequential piece order, and start-paused defaults.</div>
      </div>
    </div>
  </section>

  <section class="hm-secure">
    <div>
      <div class="hm-eyebrow" style="color:var(--accent)">Privacy &amp; Security</div>
      <h2 class="hm-h2">Local by design</h2>
      <p class="hm-sub">KYOKO runs directly on your machine with strict loopback isolation and zero third-party analytics.</p>
    </div>
    <div class="hm-secure-list">
      <div><h3>Loopback Binding</h3><p>Listens on 127.0.0.1 by default. LAN access is strictly opt-in with explicit IP allowlists.</p></div>
      <div><h3>Session Isolation</h3><p>Protected by a per-run API token and an HttpOnly, SameSite=Strict session cookie.</p></div>
      <div><h3>Proxy &amp; Tor Ready</h3><p>Route peer and tracker traffic through HTTP/SOCKS5 proxies or Tor with optional DHT kill-switch.</p></div>
      <div><h3>Panic Wipe</h3><p>Clear history, queues, and temporary caches immediately via type-to-confirm controls in Settings.</p></div>
    </div>
  </section>

  <section>
    <div class="hm-sec-head">
      <div class="hm-eyebrow">FAQ</div>
      <h2 class="hm-h2">Common questions</h2>
    </div>
    <div class="hm-faq">
      <details class="hm-faq-item">
        <summary>Where are downloaded files saved?</summary>
        <div class="hlp-details-body"><p>Files are stored in your configured Download Folder on disk. You can change the path anytime in Settings using the built-in folder browser, or download archives directly to another device from the Hub.</p></div>
      </details>
      <details class="hm-faq-item">
        <summary>How do I enable sequential downloads or start transfers paused?</summary>
        <div class="hlp-details-body"><p>Both options live under Settings → Transfers &amp; Queue. Enabling them applies automatically to every magnet link or .torrent file you add.</p></div>
      </details>
      <details class="hm-faq-item">
        <summary>Does regex search break if I type special characters like * or [?</summary>
        <div class="hlp-details-body"><p>No. Regex matching is always active, and any incomplete or invalid regex pattern automatically falls back to safe literal matching without errors.</p></div>
      </details>
      <details class="hm-faq-item">
        <summary>Can I customize themes and keyboard shortcuts?</summary>
        <div class="hlp-details-body"><p>Yes. Open Settings to switch between System, Light, and Dark themes or record custom keybindings for navigation, search, and transfer controls.</p></div>
      </details>
    </div>
  </section>

  <section class="hm-final">
    <h2 class="hm-h2">Ready to start downloading?</h2>
    <p class="hm-sub">Jump into the Hub to add a magnet link, or configure your download directory and speed limits first.</p>
    <div class="hm-cta" style="justify-content:center;margin-top:22px">
      <a class="btn primary" href="/hub">Open Hub</a>
      <a class="btn" href="/settings">Configure Settings</a>
    </div>
  </section>
</div>
"""

    script = f"""
(function() {{
  const TOKEN = {json.dumps(str(token))};
  const demos = [
    ['kyoko add "magnet:?xt=urn:btih:9f2a..."', 'Queued · DHT + PEX active · 48 peers'],
    ['kyoko scan --sha512 job_01', 'Clean · 0 threats · SHA-512 verified'],
    ['kyoko create ./release-v2 --seed', 'Created release-v2.torrent · Seeding'],
    ['kyoko alt-speed --enable', 'Alt speed limit active (2.0 MB/s)']
  ];
  let idx = 0;
  setInterval(() => {{
    idx = (idx + 1) % demos.length;
    const c = document.getElementById('hm-cmd');
    const o = document.getElementById('hm-out');
    if (c) c.textContent = demos[idx][0];
    if (o) o.textContent = demos[idx][1];
  }}, 3600);

  async function loadHomeStats() {{
    try {{
      const r = await fetch('/api/poll', {{
        method: 'POST', credentials: 'same-origin',
        headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': TOKEN }},
        body: '{{}}'
      }});
      const st = await r.json();
      if (!st || !Array.isArray(st.jobs)) return;
      const act = st.jobs.filter(j => ['downloading','metadata','seeding','queued','checking'].includes(j.status)).length;
      const done = st.jobs.filter(j => j.status === 'complete' || j.status === 'seeding').length;
      document.getElementById('hs-act').textContent = act;
      document.getElementById('hs-done').textContent = done;
      document.getElementById('hs-up').textContent = st.upload_count || 0;
      document.getElementById('hs-tr').textContent = st.tracker_count || 0;
    }} catch (e) {{}}
  }}
  loadHomeStats();
}})();
"""
    return _shell("Home", "home", body, script, default_theme=theme, time_format=t_fmt, page_cls="wide", surface_app=False)

