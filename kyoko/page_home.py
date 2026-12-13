# kyoko/page_home.py — Krix-parity editorial homepage with live telemetry, quick-add composer,
# 3-step onboarding, capability rows, security card, quickstart snippets, and smooth WAAPI FAQs.

import html as html_lib

from kyoko.config import CONFIG, IN_COLAB
from kyoko.ui_icons import icon
from kyoko.ui_tokens import BRAND_SVG, page_shell

HOME_JS = r"""
(function () {
  var el = function (id) { return document.getElementById(id); }, fails = 0, K = window.KYOKO;
  async function poll() {
    if (!el('hOffline')) return;
    var r = await api('poll', {});
    if (!r || !Array.isArray(r.jobs)) {
      fails++;
      if (fails >= 2) {
        el('hOffline').classList.remove('hidden');
        ['hDl', 'hUl', 'hCnt', 'hFree'].forEach(function (i) { var x = el(i); if (x) x.textContent = '--'; });
      }
      return;
    }
    fails = 0; el('hOffline').classList.add('hidden');
    if (el('hDl')) el('hDl').textContent = fmtRate(r.agg_dl);
    if (el('hUl')) el('hUl').textContent = fmtRate(r.agg_ul);
    if (el('hCnt')) el('hCnt').textContent = (r.active_cnt || 0) + ' / ' + (r.done_cnt || 0);
    if (el('hFree')) el('hFree').textContent = r.vm_free ? fmtBytes(r.vm_free) : '--';
  }
  var addBtn = el('hAdd'), mag = el('hMagnet'), pasteBtn = el('hPaste');
  if (addBtn && mag) {
    addBtn.addEventListener('click', async function () {
      var t = mag.value.trim();
      if (!t) { toast('Paste a magnet URL, info hash, or .torrent URL first', 'error'); mag.focus(); return; }
      var r = await api('add', { text: t, category: 'Default', start_paused: !!(K.settings || {}).start_paused });
      if (r.ok) { mag.value = ''; toast('Added ' + (r.added || 1) + ' transfer(s) — open Hub to watch', 'success'); poll(); }
      else toast(r.error || 'Could not add transfer', 'error');
    });
    mag.addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) addBtn.click(); });
  }
  if (pasteBtn && mag) {
    pasteBtn.addEventListener('click', async function () {
      try {
        var t = await navigator.clipboard.readText();
        if (!t.trim()) { toast('Clipboard is empty', 'error'); return; }
        mag.value = t.trim(); mag.focus();
      } catch (e) {
        toast('Clipboard blocked — press Ctrl+V in the box instead', 'error'); mag.focus();
      }
    });
  }
  poll(); setInterval(poll, 2500);
})();
"""


def _ws_card(href, ico, title, desc):
    return (
        f'<a class="ws-card" href="{href}"><span class="tile">{icon(ico, 19)}</span>'
        f'<div><div class="ws-title">{title}</div><div class="ws-desc">{desc}</div></div>'
        f'<span class="ws-go">{icon("chevron-right", 17)}</span></a>'
    )


def render_home_page(manager, port, token):
    s = dict(manager.settings)
    dl_dir = html_lib.escape(str(s.get("download_dir", CONFIG["WORK_DIR"])))
    daemon_cmd = f"python3 kyoko.py --daemon --port {port}"
    colab_cmd = "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py"
    mode = str(s.get("torrent_engine_mode", "auto")).lower()
    mode_label = {"auto": "Auto (Normal + WebRTC)", "normal": "Normal BitTorrent", "webtorrent": "WebRTC Only", "both": "Normal + WebRTC"}.get(mode, "Auto")

    feats = [
        ("bittorrent", "Dual-Engine Routing", "Use native aria2c BitTorrent when your terminal is online, WebRTC in the browser when offline, or run both together."),
        ("search", "Multi-Index & Custom Search", "Pick Internet Archive, APIBay, YTS, or your own RSS/JSON/HTML search URLs from one dropdown."),
        ("upload-logo", "Create & Publish Torrents", "Package local files or folders into a .torrent and magnet URI with one-click hash copy and QR sharing."),
        ("scan-search", "SHA-512 Safety Verification", "Hash completed downloads automatically and flag risky extensions or executable headers before opening."),
        ("file-archive", "Smart ZIP & Colab Export", "Stream single files directly to your browser, bundle multi-file transfers into ZIPs, or sync straight to Google Drive."),
        ("keyboard", "Command Palette & Shortcuts", "Press Ctrl+K anywhere to jump pages, switch themes, change engine modes, or inspect custom keybindings."),
    ]
    feats_html = "".join(
        f'<div class="feature-card"><span class="tile sm">{icon(i, 17)}</span>'
        f'<div class="feature-title">{t}</div><div class="feature-desc">{d}</div></div>'
        for i, t, d in feats
    )

    faqs = [
        ("How does Normal BitTorrent vs. WebRTC mode work?",
         "In Auto mode (default), Kyoko uses the local aria2c daemon whenever your terminal is running, and seamlessly routes browser or extension additions through WebRTC when the terminal is offline. You can also lock it to Normal only, WebRTC only, or Both in Settings."),
        ("Where are my downloaded files and state stored?",
         f'Downloads go to <code class="inline-code">{dl_dir}</code> unless changed in Settings. Configuration, history, and created torrents stay locally in <code class="inline-code">~/.kyoko</code>.'),
        ("Does Kyoko collect telemetry or require an account?",
         "No. Kyoko binds to loopback 127.0.0.1 by default, guards every API call with a rotating session token and Origin check, and sends zero analytics or background pings."),
        ("How does the browser extension connect to Kyoko?",
         "Install the unpacked extension from the extension/ folder. Opening your local Hub automatically pairs the session token, syncs your engine mode, and lets you intercept magnets or search torrents from any tab."),
    ]
    faq_html = "".join(
        f'<details data-smooth><summary><span>{q}</span>{icon("chevron-down", 16)}</summary>'
        f'<div class="faq-body">{a}</div></details>'
        for q, a in faqs
    )

    body = f"""
<div class="hm">
  <div class="banner err hidden" id="hOffline" role="alert" style="margin-top:18px">
    <div class="b-l">{icon("triangle-alert", 17)}<span><strong>Local terminal engine offline.</strong> Open <a href="/dashboard" style="text-decoration:underline">Hub</a> for WebRTC mode, or run <code class="inline-code">{html_lib.escape(daemon_cmd)}</code></span></div>
  </div>

  <section class="hm-hero">
    <div>
      <div class="hm-brand-lockup">{BRAND_SVG}<span class="hm-eyebrow">{icon("bittorrent", 13)}<span>Local-First BitTorrent &amp; WebRTC</span></span></div>
      <h1 class="hm-h1">Fast, quiet torrent transfers under your control.</h1>
      <p class="hm-lead">Paste magnets, search public or custom indexes, create torrents, and switch smoothly between native aria2c and browser WebRTC — all from one local workspace.</p>
      <div class="hm-cta">
        <a class="btn primary lg" href="/dashboard">{icon("activity", 16)}<span>Open Transfer Hub</span></a>
        <a class="btn lg" href="/dashboard?search=1">{icon("search", 16)}<span>Search Torrents</span></a>
        <a class="btn ghost lg" href="/help">{icon("book", 16)}<span>Read Docs</span></a>
      </div>
    </div>
    <div class="hm-term" aria-label="Kyoko CLI preview">
      <div class="hm-term-bar"><span class="hm-dots"><i></i><i></i><i></i></span><span>kyoko --daemon --port {port}</span></div>
      <div class="hm-term-body">
        <div><span class="t-acc">$</span> python3 kyoko.py --daemon --port {port}</div>
        <div class="t-dim">Engine: aria2c RPC + WebRTC Bridge ({html_lib.escape(mode_label)})</div>
        <div><span class="t-ok">ready</span>  Hub       http://127.0.0.1:{port}/dashboard</div>
        <div><span class="t-ok">ready</span>  Upload    http://127.0.0.1:{port}/upload</div>
        <div><span class="t-ok">ready</span>  Extension Auto-pair token armed (127.0.0.1)</div>
        <div class="t-dim">Tip: Press Ctrl+K in any view for Command Palette</div>
      </div>
    </div>
  </section>

  <section class="composer" aria-label="Quick add">
    <textarea id="hMagnet" rows="2" maxlength="12000" aria-label="Magnet URLs, info hashes or torrents" placeholder="Paste magnet URLs, info hashes, or .torrent URLs (comma or newline separated)..."></textarea>
    <div class="composer-bar">
      <div class="cluster">
        <button class="btn sm" id="hPaste" type="button">{icon("clipboard-paste", 15)}<span>Paste</span></button>
        <a class="btn sm" href="/dashboard?search=1">{icon("search", 15)}<span>Search indexes</span></a>
        <a class="btn sm" href="/upload">{icon("upload", 15)}<span>Create .torrent</span></a>
      </div>
      <button class="btn primary" id="hAdd" type="button">{icon("plus", 15)}<span>Add to queue</span></button>
    </div>
  </section>

  <section class="hm-stats" aria-label="Live telemetry">
    <div><div class="hm-stat-k" id="hDl">--</div><div class="hm-stat-l">Download speed</div></div>
    <div><div class="hm-stat-k" id="hUl">--</div><div class="hm-stat-l">Upload speed</div></div>
    <div><div class="hm-stat-k" id="hCnt">--</div><div class="hm-stat-l">Active / completed</div></div>
    <div><div class="hm-stat-k" id="hFree">--</div><div class="hm-stat-l">Available disk space</div></div>
  </section>

  <div class="hm-compat">
    <span class="hm-compat-label">Works with:</span>
    <span class="badge">{icon("bittorrent", 13)}BitTorrent v1 &amp; v2</span>
    <span class="badge">{icon("globe", 13)}WebRTC / WebTorrent</span>
    <span class="badge">{icon("colab", 13)}Google Colab</span>
    <span class="badge">{icon("google-drive", 13)}Google Drive Sync</span>
    <span class="badge">{icon("shield-check", 13)}Loopback CSRF Guard</span>
  </div>

  <section class="hm-sec">
    <div class="hm-sec-head">
      <h2 class="hm-sec-title">Jump into your workspace</h2>
      <p class="hm-sec-sub">Every tool is one click or shortcut away.</p>
    </div>
    <div class="ws-grid">
      {_ws_card("/dashboard", "activity", "Transfer Hub", "Live queue, inspector, copy hash/magnet, and engine mode.")}
      {_ws_card("/dashboard?search=1", "bittorrent", "Torrent Search", "Select Internet Archive, APIBay, YTS, or custom URLs.")}
      {_ws_card("/upload", "upload", "Create & Publish", "Build .torrent files and magnets from local files or folders.")}
      {_ws_card("/history", "history", "Transfer History", "Pin frequent items, export CSV/JSON, and re-download.")}
      {_ws_card("/settings", "settings", "Settings", "Engine routing, folders, themes, notifications, and keys.")}
      {_ws_card("/help", "circle-help", "Help & Guides", "Setup for CLI, browser extension, Colab, and WebRTC.")}
    </div>
  </section>

  <section class="hm-sec">
    <div class="hm-sec-head">
      <h2 class="hm-sec-title">How Kyoko works in three steps</h2>
    </div>
    <div class="hm-steps">
      <div class="hm-step"><span class="hm-step-n">01 / CONNECT</span><h3>Start locally or in Colab</h3><p>Launch the Python daemon on your machine, run the terminal TUI, or open a Google Colab cell with Drive sync.</p></div>
      <div class="hm-step"><span class="hm-step-n">02 / DISCOVER</span><h3>Search or paste any magnet</h3><p>Pick a specific index from the source dropdown, query custom RSS/JSON feeds, or copy any infohash or magnet link.</p></div>
      <div class="hm-step"><span class="hm-step-n">03 / TRANSFER</span><h3>Native speed with WebRTC resilience</h3><p>aria2c handles high-speed swarming when online; WebRTC keeps your browser and extension working when offline.</p></div>
    </div>
  </section>

  <section class="hm-sec">
    <div class="hm-sec-head">
      <h2 class="hm-sec-title">Built for clarity and speed</h2>
      <p class="hm-sec-sub">Practical tools without clutter, popups, or cloud lock-in.</p>
    </div>
    <div class="features-grid">{feats_html}</div>
  </section>

  <section class="hm-sec">
    <div class="hm-sec-card">
      <div>
        <h3>Local-first security by design</h3>
        <p>Your downloads, search queries, and torrent metadata never pass through a Kyoko cloud server. Every API endpoint enforces loopback binding, session token verification, and origin checks.</p>
        <div style="margin-top:16px"><a class="btn sm" style="background:#faf9f5;color:#141413;border-color:transparent" href="/security">{icon("shield-check", 14)}<span>Read security architecture</span></a></div>
      </div>
      <ul class="hm-sec-list">
        <li>{icon("check", 16)}<span>Bound to 127.0.0.1:{port} by default</span></li>
        <li>{icon("check", 16)}<span>Rotating X-Kyoko-Token + CSRF Origin validation</span></li>
        <li>{icon("check", 16)}<span>Built-in SHA-512 verification &amp; risky file alerts</span></li>
        <li>{icon("check", 16)}<span>One-click Panic Wipe in Settings</span></li>
      </ul>
    </div>
  </section>

  <section class="hm-sec" id="quickstart">
    <div class="hm-sec-head">
      <h2 class="hm-sec-title">Run it anywhere</h2>
      <p class="hm-sec-sub">Copy a single command to launch on desktop, Linux, or Google Colab.</p>
    </div>
    <div class="stack">
      <div class="codeblock"><div class="codeblock-head"><span>Local terminal daemon</span><button class="btn sm ghost" type="button" data-copy-target="qsTerm">{icon("copy", 14)}<span>Copy</span></button></div><pre id="qsTerm">{html_lib.escape(daemon_cmd)}</pre></div>
      <div class="codeblock"><div class="codeblock-head"><span>Google Colab notebook cell</span><button class="btn sm ghost" type="button" data-copy-target="qsColab">{icon("copy", 14)}<span>Copy</span></button></div><pre id="qsColab">{html_lib.escape(colab_cmd)}</pre></div>
    </div>
  </section>

  <section class="hm-sec" id="faq">
    <div class="hm-sec-head"><h2 class="hm-sec-title">Frequently asked questions</h2></div>
    <div class="faq">{faq_html}</div>
  </section>
</div>"""
    return page_shell("", "home", body, HOME_JS, settings=s, token=token, surface_app=False)
