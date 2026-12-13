# kyoko/page_home.py — Home page renderer and quick-add client runtime.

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
        ['hDl', 'hUl', 'hCnt', 'hFree'].forEach(function (i) { el(i).textContent = '--'; });
      }
      return;
    }
    fails = 0; el('hOffline').classList.add('hidden');
    el('hDl').textContent = fmtRate(r.agg_dl); el('hUl').textContent = fmtRate(r.agg_ul);
    el('hCnt').textContent = (r.active_cnt || 0) + ' / ' + (r.done_cnt || 0);
    el('hFree').textContent = r.vm_free ? fmtBytes(r.vm_free) : '--';
  }
  el('hAdd').onclick = async function () {
    var t = el('hMagnet').value.trim();
    if (!t) { toast('Paste a magnet URL, info hash or .torrent URL first', 'error'); el('hMagnet').focus(); return; }
    var r = await api('add', { text: t, category: 'Default', start_paused: !!(K.settings || {}).start_paused });
    if (r.ok) { el('hMagnet').value = ''; toast('Added ' + (r.added || 1) + ' transfer(s) — open Hub to watch', 'success'); poll(); }
    else toast(r.error || 'Could not add transfer', 'error');
  };
  el('hMagnet').addEventListener('keydown', function (e) { if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) el('hAdd').click(); });
  el('hPaste').onclick = async function () {
    try {
      var t = await navigator.clipboard.readText();
      if (!t.trim()) { toast('Clipboard is empty', 'error'); return; }
      el('hMagnet').value = t.trim(); el('hMagnet').focus();
    } catch (e) {
      toast('Clipboard blocked — press Ctrl+V in the box instead', 'error'); el('hMagnet').focus();
    }
  };
  poll(); setInterval(poll, 2500);
})();
"""


def _ws_card(href, ico, title, desc):
    return (
        f'<a class="ws-card" href="{href}"><span class="tile">{icon(ico, 20)}</span>'
        f'<div><div class="ws-title">{title}</div><div class="ws-desc">{desc}</div></div>'
        f'<span class="ws-go">{icon("chevron-right", 18)}</span></a>'
    )


def render_home_page(manager, port, token):
    s = dict(manager.settings)
    dl_dir = html_lib.escape(str(s.get("download_dir", CONFIG["WORK_DIR"])))
    daemon_cmd = f"python3 kyoko.py --daemon --port {port}"
    colab_cmd = "!rm -rf kyoko && git clone -q https://github.com/ixmuted/kyoko.git kyoko\n%run kyoko/kyoko.py"
    lan = "Google Colab sandbox" if IN_COLAB else ("LAN allowlist on" if s.get("lan_enabled") else "Loopback only (127.0.0.1)")

    feats = [
        ("zap", "Parallel engine", "Runs multiple magnet and torrent transfers on aria2 with speed limits, alt-speed mode, and WebRTC hybrid support."),
        ("search", "Multi-source search", "Searches APIBay, Internet Archive, and YTS together, plus any custom site or RSS feed you save."),
        ("torrent", "Torrent creator", "Packages a local file or folder into a .torrent file and magnet link, then seeds it straight from your Hub."),
        ("scan-search", "SHA-512 safety scan", "Hashes finished downloads and flags risky extensions, double extensions, and executable headers."),
        ("file-archive", "Smart ZIP saving", "Streams single files directly to your browser or zips multi-file folders on demand."),
        ("history", "Projects-style history", "Pin frequent transfers, filter by category or status, sort by size or date, and re-download in one click."),
        ("rss", "RSS auto-download", "Follow feeds and automatically queue matching releases on your schedule."),
        ("shield-check", "Local by default", "Binds to 127.0.0.1, checks a session token and origin header on every request, with zero telemetry."),
        ("google-drive", "Google Drive & Colab", "Runs inside Google Colab and syncs completed downloads directly to Google Drive."),
    ]
    feats_html = "".join(
        f'<div class="feature-card"><span class="tile sm">{icon(i, 18)}</span><div class="feature-title">{t}</div><div class="feature-desc">{d}</div></div>'
        for i, t, d in feats
    )
    faqs = [
        ("Where are my downloads saved?", f'In <code class="inline-code">{dl_dir}</code> unless changed in Settings. App state lives in <code class="inline-code">~/.kyoko</code>.'),
        ("What happens if the local engine is stopped?", "Hub automatically switches to browser WebRTC Hub mode so you can still queue magnets and .torrent files until you reconnect."),
        ("Does Kyoko send my data anywhere?", "No telemetry or analytics. Outbound requests happen only when you search, add a transfer, or refresh public trackers."),
        ("Can I customize keyboard shortcuts?", "Yes. Open Settings and scroll to Keyboard shortcuts to click-to-record any shortcut or reset to defaults."),
    ]
    faq_html = "".join(f'<details><summary>{q}{icon("chevron-down", 16)}</summary><p>{a}</p></details>' for q, a in faqs)

    body = f"""
<div class="page">
  <div class="banner err hidden" id="hOffline" role="alert"><div class="b-l">{icon("triangle-alert", 18)}<span><strong>Local engine offline.</strong> Open <a href="/dashboard" style="text-decoration:underline">Hub</a> for WebRTC mode, or run <code>{html_lib.escape(daemon_cmd)}</code></span></div></div>
  <section class="hero">
    <div class="hero-greeting-row">
      <div class="hero-brand-display">
        <span class="hero-brand-icon">{BRAND_SVG}</span>
        <span>KYOKO</span>
      </div>
    </div>
    <h1 class="hero-title">What would you like to download?</h1>
    <p class="hero-sub">Paste magnet URLs, search public indexes, or package your own files into a torrent.</p>
  </section>
  <section class="composer" aria-label="Quick add">
    <textarea id="hMagnet" rows="2" maxlength="12000" aria-label="Magnet URLs, info hashes or torrents" placeholder="Paste magnet urls or info hashes or drop torrents (comma separated for multiple)"></textarea>
    <div class="composer-bar">
      <div class="cluster">
        <button class="btn" id="hPaste" type="button">{icon("clipboard-paste", 16)}<span>Paste</span></button>
        <a class="btn" href="/dashboard?search=1">{icon("search", 16)}<span>Search torrents</span></a>
      </div>
      <button class="btn primary" id="hAdd" type="button">{icon("plus", 16)}<span>Add to queue</span></button>
    </div>
  </section>

  <div class="stats" style="margin-top:22px" aria-label="Live telemetry">
    <div class="stat"><div class="stat-label"><span>Download</span>{icon("download", 15)}</div><div class="stat-value acc" id="hDl">--</div></div>
    <div class="stat"><div class="stat-label"><span>Upload</span>{icon("upload", 15)}</div><div class="stat-value" id="hUl">--</div></div>
    <div class="stat"><div class="stat-label"><span>Active / completed</span>{icon("layers", 15)}</div><div class="stat-value" id="hCnt">--</div></div>
    <div class="stat"><div class="stat-label"><span>Free space</span>{icon("hard-drive", 15)}</div><div class="stat-value ok" id="hFree">--</div></div>
  </div>

  <div class="sec-head"><h2 class="sec-title">Jump in</h2></div>
  <div class="ws-grid">
    {_ws_card("/dashboard", "activity", "Hub", "Live queue, speeds, WebRTC mode, and file control.")}
    {_ws_card("/upload", "cloud-upload", "Upload", "Create a .torrent and magnet link from your files.")}
    {_ws_card("/history", "history", "History", "Pin frequent transfers, filter, and re-download.")}
    {_ws_card("/settings", "settings", "Settings", "Folders, theme, notifications, shortcuts, and security.")}
    {_ws_card("/help", "circle-help", "Help", "Setup guides, search tips, and troubleshooting.")}
    {_ws_card("/dashboard?search=1", "torrent", "Search", "Find torrents across public and custom indexes.")}
  </div>

  <section id="platform"><div class="sec-head"><h2 class="sec-title">What's inside</h2><p class="sec-sub">Built-in tools ready out of the box.</p></div>
    <div class="features-grid">{feats_html}</div></section>

  <section id="security"><div class="sec-head"><h2 class="sec-title">Access</h2></div>
    <div class="stats">
      <div class="stat"><div class="stat-label">Runtime</div><div class="stat-value sm">{lan}</div></div>
      <div class="stat"><div class="stat-label">Save folder</div><div class="stat-value sm mono" style="font-size:12.5px">{dl_dir}</div></div>
      <div class="stat"><div class="stat-label">Address</div><div class="stat-value sm mono">127.0.0.1:{port}</div></div>
    </div></section>

  <section id="quickstart"><div class="sec-head"><h2 class="sec-title">Run it anywhere</h2><p class="sec-sub">Start the local engine in a terminal, or launch it in Google Colab.</p></div>
    <div class="stack">
      <div class="codeblock"><div class="codeblock-head"><span>terminal</span><button class="btn sm ghost" type="button" data-copy-target="qsTerm">{icon("copy", 14)}<span>Copy</span></button></div><pre id="qsTerm">{html_lib.escape(daemon_cmd)}</pre></div>
      <div class="codeblock"><div class="codeblock-head"><span>google colab</span><button class="btn sm ghost" type="button" data-copy-target="qsColab">{icon("copy", 14)}<span>Copy</span></button></div><pre id="qsColab">{html_lib.escape(colab_cmd)}</pre></div>
    </div></section>

  <section id="faq"><div class="sec-head"><h2 class="sec-title">Questions</h2></div><div class="faq">{faq_html}</div></section>
</div>"""
    return page_shell("", "home", body, HOME_JS, settings=s, token=token, surface_app=False)
