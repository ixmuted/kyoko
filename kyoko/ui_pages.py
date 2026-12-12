# KYOKO Dedicated Pages: /settings, /help, /privacy, /terms

import json
from html import escape
from .assets import KYOKO_LOGO_DATA_URI
from .config import list_network_interfaces
from .ui_tokens import (
    get_kyoko_css,
    render_svg,
    render_topbar,
    render_footer,
    render_theme_boot_script,
)


def _page_shell(title, active, body_html, default_theme="dark", extra_head="", extra_script=""):
    return f"""<!DOCTYPE html>
<html lang="en" class="{"dark" if default_theme == "dark" else ""}">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{escape(title)}</title>
  <link rel="icon" href="{KYOKO_LOGO_DATA_URI}">
  <style>{get_kyoko_css()}{extra_head}</style>
  {render_theme_boot_script(default_theme)}
</head>
<body>
  {render_topbar(active=active, is_online=True)}
  {body_html}
  {render_footer()}
  <div id="kyokoToast" class="toast" role="status" aria-live="polite"></div>
  {extra_script}
</body>
</html>"""


def render_settings_page(manager, port, token):
    s = dict(manager.settings)
    sched_checked = " checked" if s.get("alt_schedule_enabled") else ""
    ifaces = list_network_interfaces()
    iface_chips = "".join(f'<button type="button" class="btn sm iface-chip" data-iface="{escape(i)}">{escape(i)}</button>' for i in ifaces)
    cats_str = ", ".join(s.get("categories") or ["Default"])
    feeds_json = json.dumps(s.get("rss_feeds") or [])
    masked_tok = (token[:4] + "••••••••" + token[-4:]) if len(token) > 10 else "••••••••"

    extra_css = """
    .settings-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 14px; }
    .field { display: flex; flex-direction: column; gap: 6px; }
    .field label { font-size: 13px; color: var(--fg-2); font-weight: 500; }
    .field .hint { font-size: 12px; color: var(--fg-3); }
    .rss-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--border-subtle); flex-wrap: wrap; }
    .rss-row:last-child { border-bottom: 0; }
    .secret-box { display: flex; align-items: center; gap: 8px; }
    .secret-box input { flex: 1; }
    """

    body = f"""
    <main class="page">
      <div class="page-head">
        <div>
          <h1 class="page-title">Settings</h1>
          <p class="page-sub">Configure downloads, speed limits, BitTorrent seeding, proxy routing, RSS rules, and browser extension pairing. Changes persist across restarts.</p>
        </div>
        <div style="display:flex;gap:8px;">
          <a href="/" class="btn">Back to Dashboard</a>
          <button type="button" id="saveAllBtn" class="btn primary">Save Changes</button>
          <button type="button" id="exportCfgBtn" class="btn">Export JSON</button>
          <label class="btn" style="cursor:pointer;">Import JSON<input id="importCfgInput" type="file" accept="application/json" style="display:none;"></label>
        </div>
      </div>

      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">General &amp; Storage</div>
            <div class="panel-sub">Default download location, queue concurrency, and categories.</div>
          </div>
        </div>
        <div class="settings-grid">
          <div class="field" style="grid-column: 1 / -1;">
            <label for="s_download_dir">Download Directory</label>
            <input id="s_download_dir" class="input mono" type="text" value="{escape(str(s.get('download_dir', '')))}">
          </div>
          <div class="field">
            <label for="s_max_parallel">Concurrent Downloads (1–16)</label>
            <input id="s_max_parallel" class="input mono" type="number" min="1" max="16" value="{int(s.get('max_parallel', 4))}">
          </div>
          <div class="field">
            <label for="s_max_peers">Max Peers per Torrent</label>
            <input id="s_max_peers" class="input mono" type="number" min="10" max="500" value="{int(s.get('max_peers', 200))}">
          </div>
          <div class="field" style="grid-column: 1 / -1;">
            <label for="s_categories">Categories (comma-separated)</label>
            <input id="s_categories" class="input" type="text" value="{escape(cats_str)}">
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">Speed &amp; Alternative Limits</div>
            <div class="panel-sub">Global rate caps and quick-toggle Alt-Speed (Turtle) mode. Use 0 for unlimited, or values like 512K, 2M, 10M.</div>
          </div>
          <label class="switch">
            <input id="s_alt_speed_enabled" type="checkbox" {"checked" if s.get("alt_speed_enabled") else ""}>
            <span>Alt-Speed Active</span>
          </label>
          <label class="switch"><input id="s_alt_schedule_enabled" type="checkbox"{sched_checked}><span>Enable daily Alt-Speed bandwidth scheduler</span></label>
        </div>
        <div class="settings-grid">
          <div class="field">
            <label for="s_dl_limit">Global Download Limit</label>
            <input id="s_dl_limit" class="input mono" type="text" value="{escape(str(s.get('dl_limit', '0')))}">
          </div>
          <div class="field">
            <label for="s_ul_limit">Global Upload Limit</label>
            <input id="s_ul_limit" class="input mono" type="text" value="{escape(str(s.get('ul_limit', '0')))}">
          </div>
          <div class="field">
            <label for="s_alt_dl_limit">Alt Download Limit</label>
            <input id="s_alt_dl_limit" class="input mono" type="text" value="{escape(str(s.get('alt_dl_limit', '2M')))}">
          </div>
          <div class="field">
            <label for="s_alt_ul_limit">Alt Upload Limit</label>
            <input id="s_alt_ul_limit" class="input mono" type="text" value="{escape(str(s.get('alt_ul_limit', '512K')))}">
          </div>
          <div class="field">
            <label for="s_disk_cache_mb">Disk Cache (MB)</label>
            <input id="s_disk_cache_mb" class="input mono" type="number" min="16" max="256" value="{int(s.get('disk_cache_mb', 64))}">
          </div>
          <div class="field">
            <label for="s_alt_schedule_start">Alt-Speed Schedule Start (HH:MM)</label>
            <input id="s_alt_schedule_start" class="input mono" type="time" value="{escape(str(s.get('alt_schedule_start', '09:00')))}">
          </div>
          <div class="field">
            <label for="s_alt_schedule_end">Alt-Speed Schedule End (HH:MM)</label>
            <input id="s_alt_schedule_end" class="input mono" type="time" value="{escape(str(s.get('alt_schedule_end', '23:00')))}">
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">BitTorrent &amp; Seeding Rules</div>
            <div class="panel-sub">Piece ordering, peer discovery, protocol encryption, and ratio/time limits.</div>
          </div>
        </div>
        <div class="rows">
          <div class="row">
            <div><div class="row-title">Sequential Download</div><div class="row-desc">Prioritize pieces in order for streaming media previews.</div></div>
            <label class="switch"><input id="s_sequential" type="checkbox" {"checked" if s.get("sequential") else ""}></label>
          </div>
          <div class="row">
            <div><div class="row-title">First &amp; Last Piece First</div><div class="row-desc">Download header and footer chunks first for instant metadata inspection.</div></div>
            <label class="switch"><input id="s_first_last_piece" type="checkbox" {"checked" if s.get("first_last_piece") else ""}></label>
          </div>
          <div class="row">
            <div><div class="row-title">DHT / PEX / Local Peer Discovery</div><div class="row-desc">Discover peers without relying solely on central trackers.</div></div>
            <div style="display:flex;gap:14px;flex-wrap:wrap;">
              <label class="switch"><input id="s_enable_dht" type="checkbox" {"checked" if s.get("enable_dht", True) else ""}><span>DHT</span></label>
              <label class="switch"><input id="s_enable_pex" type="checkbox" {"checked" if s.get("enable_pex", True) else ""}><span>PEX</span></label>
              <label class="switch"><input id="s_enable_lpd" type="checkbox" {"checked" if s.get("enable_lpd", True) else ""}><span>LPD</span></label>
            </div>
          </div>
          <div class="row">
            <div><div class="row-title">Require Peer Encryption</div><div class="row-desc">Refuse unencrypted BitTorrent peer connections.</div></div>
            <label class="switch"><input id="s_require_crypto" type="checkbox" {"checked" if s.get("require_crypto") else ""}></label>
          </div>
        </div>
        <div class="settings-grid" style="margin-top:16px;">
          <div class="field">
            <label for="s_seed_ratio">Stop Seeding at Ratio</label>
            <input id="s_seed_ratio" class="input mono" type="number" step="0.1" min="0" value="{float(s.get('seed_ratio', 0.0))}">
            <span class="hint">0.0 disables ratio seeding.</span>
          </div>
          <div class="field">
            <label for="s_seed_time">Stop Seeding After (minutes)</label>
            <input id="s_seed_time" class="input mono" type="number" min="0" value="{int(s.get('seed_time', 0))}">
            <span class="hint">0 detaches immediately upon completion.</span>
          </div>
          <div class="field">
            <label for="s_bt_port">BitTorrent Listen Port</label>
            <input id="s_bt_port" class="input mono" type="number" min="1024" max="65535" value="{int(s.get('bt_port', 6881))}">
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">Proxy &amp; Network Interface Binding</div>
            <div class="panel-sub">Route transfers through a proxy or bind aria2c to a specific VPN interface (e.g., tun0, wg0).</div>
          </div>
        </div>
        <div class="settings-grid">
          <div class="field">
            <label for="s_proxy_url">HTTP / HTTPS Proxy URL</label>
            <input id="s_proxy_url" class="input mono" type="text" placeholder="http://127.0.0.1:8080" value="{escape(str(s.get('proxy_url', '')))}">
          </div>
          <div class="field">
            <label for="s_net_interface">Network Interface (VPN Kill-Switch)</label>
            <input id="s_net_interface" class="input mono" type="text" placeholder="e.g., tun0, wg0, eth0" value="{escape(str(s.get('net_interface', '')))}">
            <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:6px;">{iface_chips}</div>
            <span class="hint">Click a detected interface above or type one manually. Restart to bind.</span>
          </div>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">RSS Auto-Downloader</div>
            <div class="panel-sub">Automatically poll RSS/Atom feeds and queue matching torrents by regex or keyword.</div>
          </div>
          <button type="button" id="pollRssBtn" class="btn sm">{render_svg("rss", 14)}<span>Poll Now</span></button>
        </div>
        <div class="settings-grid" style="margin-bottom:14px;">
          <div class="field">
            <label for="rss_name">Feed Label</label>
            <input id="rss_name" class="input" type="text" placeholder="Linux Distros">
          </div>
          <div class="field">
            <label for="rss_url">Feed URL</label>
            <input id="rss_url" class="input mono" type="url" placeholder="https://example.com/rss">
          </div>
          <div class="field">
            <label for="rss_pattern">Title Filter (Regex)</label>
            <input id="rss_pattern" class="input mono" type="text" placeholder="1080p|Ubuntu">
          </div>
          <div class="field">
            <label for="rss_cat">Category</label>
            <input id="rss_cat" class="input" type="text" value="Default">
          </div>
        </div>
        <button type="button" id="addRssBtn" class="btn sm primary">{render_svg("plus", 14)}<span>Add RSS Rule</span></button>
        <div id="rssList" style="margin-top:14px;"></div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <div>
            <div class="panel-title">Browser Extension Pairing</div>
            <div class="panel-sub">Enter this port and token in the KYOKO browser extension settings.</div>
          </div>
        </div>
        <div class="settings-grid">
          <div class="field">
            <label>Local API Port</label>
            <input class="input mono" type="text" readonly value="{int(port)}">
          </div>
          <div class="field">
            <label>API Token</label>
            <div class="secret-box">
              <input id="pairTokenInput" class="input mono" type="text" readonly value="{escape(masked_tok)}" data-secret="{escape(token)}" data-revealed="false">
              <button type="button" id="revealTokBtn" class="btn sm" aria-label="Reveal token">{render_svg("eye", 14)}</button>
              <button type="button" id="copyTokBtn" class="btn sm" aria-label="Copy token">{render_svg("copy", 14)}<span>Copy</span></button>
            </div>
          </div>
        </div>
        <pre class="code-block">python3 kyoko.py --daemon --port {int(port)} --token {escape(token)}</pre>
      </section>
    </main>
    """

    script = f"""
    <script>
      (function() {{
        const TOKEN = {json.dumps(token)};
        let feeds = {feeds_json};
        const toastEl = document.getElementById("kyokoToast");
        function toast(msg, level) {{
          toastEl.textContent = msg;
          toastEl.className = "toast show " + (level || "");
          clearTimeout(window.__kt);
          window.__kt = setTimeout(() => toastEl.classList.remove("show"), 3200);
        }}
        async function api(ep, payload) {{
          const r = await fetch("/api/" + ep + "?token=" + encodeURIComponent(TOKEN), {{
            method: "POST",
            headers: {{ "Content-Type": "application/json" }},
            body: JSON.stringify(payload || {{}}),
          }});
          return await r.json();
        }}
        function esc(s) {{
          return String(s || "").replace(/[&<>"']/g, m => ({{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}}[m]));
        }}
        function renderFeeds() {{
          const box = document.getElementById("rssList");
          if (!feeds.length) {{
            box.innerHTML = '<div style="font-size:13px;color:var(--fg-3);">No RSS rules configured yet.</div>';
            return;
          }}
          box.innerHTML = feeds.map(f => `
            <div class="rss-row">
              <div>
                <div style="font-weight:500;font-size:13.5px;">${{esc(f.name)}} <span class="docs-pill">${{esc(f.category || "Default")}}</span></div>
                <div class="mono" style="font-size:12px;color:var(--fg-3);">${{esc(f.url)}} ${{f.pattern ? "· /" + esc(f.pattern) + "/i" : ""}}</div>
              </div>
              <button type="button" class="btn sm danger" data-rm-rss="${{esc(f.id)}}">Remove</button>
            </div>
          `).join("");
        }}
        renderFeeds();

        document.getElementById("rssList").addEventListener("click", async (e) => {{
          const btn = e.target.closest("[data-rm-rss]");
          if (!btn) return;
          const res = await api("action", {{ action: "remove_rss", feed_id: btn.dataset.rmRss }});
          if (res.ok) {{
            feeds = (res.state && res.state.settings && res.state.settings.rss_feeds) || [];
            renderFeeds();
            toast("RSS rule removed.", "ok");
          }}
        }});

        document.getElementById("addRssBtn").addEventListener("click", async () => {{
          const res = await api("action", {{
            action: "add_rss",
            name: document.getElementById("rss_name").value,
            url: document.getElementById("rss_url").value,
            pattern: document.getElementById("rss_pattern").value,
            category: document.getElementById("rss_cat").value,
          }});
          if (res.ok) {{
            feeds = (res.state && res.state.settings && res.state.settings.rss_feeds) || [];
            document.getElementById("rss_name").value = "";
            document.getElementById("rss_url").value = "";
            document.getElementById("rss_pattern").value = "";
            renderFeeds();
            toast("RSS rule saved.", "ok");
          }} else {{
            toast(res.error || "Could not add RSS rule.", "err");
          }}
        }});

        document.getElementById("pollRssBtn").addEventListener("click", async () => {{
          const res = await api("action", {{ action: "poll_rss" }});
          toast(res.ok ? ("Polled RSS feeds — queued " + (res.added || 0) + " item(s).") : (res.error || "Poll failed."), res.ok ? "ok" : "err");
        }});

        document.getElementById("saveAllBtn").addEventListener("click", async () => {{
          const cats = document.getElementById("s_categories").value.split(",").map(x => x.trim()).filter(Boolean);
          const patch = {{
            download_dir: document.getElementById("s_download_dir").value.trim(),
            max_parallel: Number(document.getElementById("s_max_parallel").value) || 4,
            max_peers: Number(document.getElementById("s_max_peers").value) || 200,
            categories: cats,
            dl_limit: document.getElementById("s_dl_limit").value.trim() || "0",
            ul_limit: document.getElementById("s_ul_limit").value.trim() || "0",
            alt_dl_limit: document.getElementById("s_alt_dl_limit").value.trim() || "2M",
            alt_ul_limit: document.getElementById("s_alt_ul_limit").value.trim() || "512K",
            disk_cache_mb: Number(document.getElementById("s_disk_cache_mb").value || 64),
            alt_schedule_enabled: document.getElementById("s_alt_schedule_enabled").checked,
            alt_schedule_start: document.getElementById("s_alt_schedule_start").value || "09:00",
            alt_schedule_end: document.getElementById("s_alt_schedule_end").value || "23:00",
            alt_speed_enabled: document.getElementById("s_alt_speed_enabled").checked,
            sequential: document.getElementById("s_sequential").checked,
            first_last_piece: document.getElementById("s_first_last_piece").checked,
            enable_dht: document.getElementById("s_enable_dht").checked,
            enable_pex: document.getElementById("s_enable_pex").checked,
            enable_lpd: document.getElementById("s_enable_lpd").checked,
            require_crypto: document.getElementById("s_require_crypto").checked,
            seed_ratio: Number(document.getElementById("s_seed_ratio").value) || 0,
            seed_time: Number(document.getElementById("s_seed_time").value) || 0,
            bt_port: Number(document.getElementById("s_bt_port").value) || 6881,
            proxy_url: document.getElementById("s_proxy_url").value.trim(),
            net_interface: document.getElementById("s_net_interface").value.trim(),
          }};
          const res = await api("settings", patch);
          if (res.ok) {{
            toast(res.restart_needed ? "Settings saved. Restart kyoko.py to apply port/interface/seeding changes." : "Settings saved and applied.", "ok");
          }} else {{
            toast(res.error || "Failed to save settings.", "err");
          }}
        }});

        document.getElementById("revealTokBtn").addEventListener("click", () => {{
          const inp = document.getElementById("pairTokenInput");
          const rev = inp.dataset.revealed === "true";
          inp.dataset.revealed = rev ? "false" : "true";
          inp.value = rev ? {json.dumps(masked_tok)} : inp.dataset.secret;
        }});
        document.getElementById("copyTokBtn").addEventListener("click", async () => {{
          try {{
            await navigator.clipboard.writeText(TOKEN);
            toast("API token copied.", "ok");
          }} catch (_e) {{
            toast("Copy failed — reveal and copy manually.", "err");
          }}
        }});
      document.querySelectorAll(".iface-chip").forEach(btn => {{
        btn.addEventListener("click", () => {{
          document.getElementById("s_net_interface").value = btn.dataset.iface;
          toast("Selected interface " + btn.dataset.iface + " — save & restart to bind.", "ok");
        }});
      }});
      const expBtn = document.getElementById("exportCfgBtn");
      if (expBtn) expBtn.addEventListener("click", async () => {{
        const r = await post("/api/action", {{ action: "export_settings" }});
        if (!r || !r.config) return toast("Export failed.", "err");
        const blob = new Blob([JSON.stringify(r.config, null, 2)], {{ type: "application/json" }});
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "kyoko-settings.json";
        a.click();
        toast("Exported kyoko-settings.json", "ok");
      }});
      const impIn = document.getElementById("importCfgInput");
      if (impIn) impIn.addEventListener("change", async (e) => {{
        const f = e.target.files && e.target.files[0];
        if (!f) return;
        try {{
          const cfg = JSON.parse(await f.text());
          const r = await post("/api/action", {{ action: "import_settings", config: cfg }});
          toast(r && r.ok ? "Imported settings — reloading..." : (r.error || "Import failed."), r && r.ok ? "ok" : "err");
          if (r && r.ok) setTimeout(() => location.reload(), 600);
        }} catch (_err) {{
          toast("Invalid JSON file.", "err");
        }}
      }});
      }})();
    </script>
    """
    return _page_shell("Settings — KYOKO", "settings", body, default_theme=s.get("theme", "dark"), extra_head=extra_css, extra_script=script)


def render_help_page(default_theme="dark"):
    body = f"""
    <main class="page wide">
      <nav class="docs-crumbs" aria-label="Breadcrumb">
        <a href="/">KYOKO</a>{render_svg("chevron-right", 14)}<span aria-current="page">Help</span>
      </nav>
      <header class="docs-head">
        <img src="{KYOKO_LOGO_DATA_URI}" width="38" height="38" alt="" style="border-radius:10px;border:1px solid var(--border-subtle);">
        <div>
          <h1>KYOKO Documentation</h1>
          <p class="docs-head-sub">Everything you need to run KYOKO in Google Colab, your local terminal, ChromeOS Flex, and the Manifest V3 browser extension.</p>
          <div class="docs-head-meta">
            <span class="docs-pill">Guide</span>
            <span>Local-first BitTorrent workspace</span>
          </div>
        </div>
      </header>

      <div class="legal-facts">
        <div class="legal-fact">
          <span class="tile">{render_svg("terminal", 18)}</span>
          <h3>Terminal TUI</h3>
          <p>Run <code class="inline-code">python3 kyoko.py</code> for the live terminal dashboard with hotkeys and <code class="inline-code">/slash</code> commands.</p>
        </div>
        <div class="legal-fact">
          <span class="tile">{render_svg("globe", 18)}</span>
          <h3>Web Workspace</h3>
          <p>Run <code class="inline-code">python3 kyoko.py --web</code> for full-page queue management, file picking, peers, trackers, RSS, and search.</p>
        </div>
        <div class="legal-fact">
          <span class="tile">{render_svg("cloud", 18)}</span>
          <h3>Google Colab &amp; Drive</h3>
          <p>Stream completed files directly to your device or auto-sync straight into <code class="inline-code">MyDrive/KYOKO</code>.</p>
        </div>
      </div>

      <div class="docs-grid">
        <nav class="docs-toc" aria-label="Contents">
          <div class="docs-toc-label">Contents</div>
          <a href="#quickstart">1. Quick Start</a>
          <a href="#terminal">2. Terminal Commands</a>
          <a href="#qbittorrent">3. Power Features</a>
          <a href="#extension">4. Browser Extension</a>
          <a href="#faq">5. FAQ</a>
        </nav>

        <article>
          <section id="quickstart" class="legal-sec">
            <div class="legal-num">1</div>
            <div class="legal-text">
              <h2>Quick Start</h2>
              <p><strong>Google Colab:</strong></p>
              <pre class="code-block">!git clone -q https://github.com/ixmuted/kyoko.git kyoko &amp;&amp; %run kyoko/kyoko.py</pre>
              <p><strong>Terminal / ChromeOS Flex:</strong></p>
              <pre class="code-block">git clone https://github.com/ixmuted/kyoko.git &amp;&amp; cd kyoko
python3 kyoko.py --web --port 6888 --token kyoko-local</pre>
            </div>
          </section>

          <section id="terminal" class="legal-sec">
            <div class="legal-num">2</div>
            <div class="legal-text">
              <h2>Terminal Hotkeys &amp; Slash Commands</h2>
              <p>Use <code class="inline-code">↑</code> / <code class="inline-code">↓</code> to select a torrent, <code class="inline-code">a</code> to add, <code class="inline-code">p</code> to pause/resume, <code class="inline-code">d</code> to remove, <code class="inline-code">i</code> to inspect files &amp; peers, <code class="inline-code">t</code> to toggle Alt-Speed (Turtle Mode), <code class="inline-code">s</code> for sequential order, <code class="inline-code">w</code> to open Web UI, and <code class="inline-code">q</code> to quit.</p>
              <p>Press <code class="inline-code">Enter</code> or <code class="inline-code">/</code> to open the command bar: <code class="inline-code">/add</code>, <code class="inline-code">/pause</code>, <code class="inline-code">/resume</code>, <code class="inline-code">/remove</code>, <code class="inline-code">/files</code>, <code class="inline-code">/category</code>, <code class="inline-code">/limit</code>, <code class="inline-code">/alt</code>, <code class="inline-code">/rss</code>, <code class="inline-code">/search</code>, <code class="inline-code">/pair</code>, <code class="inline-code">/clear</code>, <code class="inline-code">/web</code>, <code class="inline-code">/quit</code>.</p>
            </div>
          </section>

          <section id="qbittorrent" class="legal-sec">
            <div class="legal-num">3</div>
            <div class="legal-text">
              <h2>qBittorrent-Grade Features</h2>
              <ul>
                <li><strong>Persistent Sessions:</strong> Settings (<code class="inline-code">~/.kyoko/settings.json</code>) and active/completed queue (<code class="inline-code">~/.kyoko/queue.json</code>) survive restarts automatically.</li>
                <li><strong>Selective File Picking:</strong> Open the <strong>Inspect</strong> drawer on any active torrent to check or uncheck individual files inside multi-file torrents.</li>
                <li><strong>Categories, Tags &amp; Priority:</strong> Organize transfers by category, filter instantly, and move queue priority up or down.</li>
                <li><strong>Alt-Speed, Proxy &amp; VPN Binding:</strong> Configure alternative speed caps, seeding ratio/time, HTTP/HTTPS proxy, and network interface binding in <a href="/settings" style="color:var(--accent);text-decoration:underline;">Settings</a>.</li>
                <li><strong>RSS Auto-Downloader &amp; Built-in Search:</strong> Poll RSS feeds with regex filters or search open public indexes from the dashboard.</li>
              </ul>
            </div>
          </section>

          <section id="extension" class="legal-sec">
            <div class="legal-num">4</div>
            <div class="legal-text">
              <h2>Browser Extension Setup</h2>
              <p>Open <code class="inline-code">chrome://extensions</code> (or <code class="inline-code">edge://extensions</code>), enable <strong>Developer mode</strong>, click <strong>Load unpacked</strong>, and select the <code class="inline-code">extension/</code> folder. Pair it with your Port and API Token from <a href="/settings" style="color:var(--accent);text-decoration:underline;">Settings</a>.</p>
            </div>
          </section>

          <section id="faq" class="legal-sec">
            <div class="legal-num">5</div>
            <div class="legal-text">
              <h2>Frequently Asked Questions</h2>
              <details class="faq-item">
                <summary>Where are downloaded files saved? {render_svg("chevron-down", 15)}</summary>
                <p>By default, files save to <code class="inline-code">~/Downloads/KYOKO/job_&lt;id&gt;/</code> (or <code class="inline-code">/content/kyoko_workspace</code> in Colab). You can change the save path anytime in <a href="/settings" style="color:var(--accent);">Settings</a>.</p>
              </details>
              <details class="faq-item">
                <summary>Why does the browser extension need kyoko.py running? {render_svg("chevron-down", 15)}</summary>
                <p>Browsers restrict extensions from opening raw BitTorrent TCP/UDP sockets. The extension talks to your local <code class="inline-code">kyoko.py</code> engine over <code class="inline-code">127.0.0.1</code> using your private API token.</p>
              </details>
              <details class="faq-item">
                <summary>Can I bind KYOKO to my VPN interface? {render_svg("chevron-down", 15)}</summary>
                <p>Yes. Enter your VPN interface name (such as <code class="inline-code">tun0</code> or <code class="inline-code">wg0</code>) under <strong>Proxy &amp; Network Interface Binding</strong> in Settings and restart <code class="inline-code">kyoko.py</code>.</p>
              </details>
            </div>
          </section>
        </article>
      </div>
    </main>
    """
    return _page_shell("Help — KYOKO", "help", body, default_theme=default_theme)


def _render_legal_doc(kind, title, lede, facts, sections, default_theme="dark"):
    priv_cur = ' aria-current="page"' if kind == "privacy" else ""
    terms_cur = ' aria-current="page"' if kind == "terms" else ""
    tabs = f"""
    <nav class="legal-tabs" aria-label="Legal documents">
      <a href="/privacy"{priv_cur}>{render_svg("shield", 14)}<span>Privacy Policy</span></a>
      <a href="/terms"{terms_cur}>{render_svg("file", 14)}<span>Terms of Service</span></a>
      <a href="/help">{render_svg("help", 14)}<span>Help</span></a>
    </nav>
    """
    facts_html = "".join(
        f'<div class="legal-fact"><span class="tile">{render_svg(icon, 18)}</span><h3>{escape(ft)}</h3><p>{escape(fp)}</p></div>'
        for icon, ft, fp in facts
    )
    toc_html = "".join(f'<a href="#{sid}">{i}. {escape(st)}</a>' for i, (sid, st, _) in enumerate(sections, 1))
    secs_html = "".join(
        f'<section id="{sid}" class="legal-sec"><div class="legal-num">{i}</div><div class="legal-text"><h2>{escape(st)}</h2>{sh}</div></section>'
        for i, (sid, st, sh) in enumerate(sections, 1)
    )
    body = f"""
    <main class="page wide">
      <nav class="docs-crumbs" aria-label="Breadcrumb">
        <a href="/help">Help</a>{render_svg("chevron-right", 14)}<span aria-current="page">{escape(title)}</span>
      </nav>
      <header class="docs-head">
        <img src="{KYOKO_LOGO_DATA_URI}" width="38" height="38" alt="" style="border-radius:10px;border:1px solid var(--border-subtle);">
        <div>
          <h1>{escape(title)}</h1>
          <p class="docs-head-sub">{escape(lede)}</p>
          <div class="docs-head-meta">
            <span class="docs-pill">Legal</span>
            <span>Local-first software</span>
          </div>
          {tabs}
        </div>
      </header>
      <div class="legal-facts">{facts_html}</div>
      <div class="docs-grid">
        <nav class="docs-toc" aria-label="Contents">
          <div class="docs-toc-label">Contents</div>
          {toc_html}
        </nav>
        <article>{secs_html}</article>
      </div>
    </main>
    """
    return _page_shell(f"{title} — KYOKO", "help", body, default_theme=default_theme)


def render_privacy_page(default_theme="dark"):
    facts = [
        ("shield", "100% Local Execution", "KYOKO runs on your own machine or Colab runtime. There is no central KYOKO server or telemetry."),
        ("file", "Local State Only", "Settings and queue history are stored solely on your disk in ~/.kyoko/ and browser localStorage."),
        ("globe", "Peer-to-Peer Visibility", "Standard BitTorrent peers and trackers see your IP address unless you route traffic through a VPN or proxy."),
    ]
    sections = [
        ("overview", "What KYOKO Collects", "<p>KYOKO does not collect, sell, or transmit personal analytics, crash reports, or usage telemetry to any developer server. All web UI, terminal, and browser extension requests stay on <code class=\"inline-code\">127.0.0.1</code>.</p>"),
        ("storage", "Local Data & Persistence", "<p>To preserve your preferences and queue across restarts, KYOKO writes JSON configuration files to <code class=\"inline-code\">~/.kyoko/settings.json</code> and <code class=\"inline-code\">~/.kyoko/queue.json</code>. The browser extension stores your port, API token, and auto-intercept toggle locally via <code class=\"inline-code\">chrome.storage.local</code>.</p>"),
        ("network", "External Network Connections", "<p>When you add torrents, poll RSS feeds, or use built-in search, KYOKO connects directly from your machine to public tracker lists, BitTorrent peers/DHT nodes, or the RSS/index URLs you configure. Configure a proxy or VPN interface in <a href=\"/settings\" style=\"color:var(--accent);\">Settings</a> if you require network-level privacy.</p>"),
        ("deletion", "Deleting Your Data", "<p>You can erase all saved KYOKO state at any time by removing the <code class=\"inline-code\">~/.kyoko</code> directory and clearing the extension's storage in your browser settings.</p>"),
    ]
    return _render_legal_doc(
        "privacy",
        "Privacy Policy",
        "How KYOKO handles local settings, browser extension storage, and peer-to-peer network connections.",
        facts,
        sections,
        default_theme=default_theme,
    )


def render_terms_page(default_theme="dark"):
    facts = [
        ("file", "Lawful Use Only", "You are responsible for ensuring every file you download or share complies with applicable copyright and local laws."),
        ("shield", "No Warranty", "KYOKO is provided as-is without guarantees of uptime, transfer speed, or third-party tracker availability."),
        ("terminal", "Your Infrastructure", "You control where KYOKO runs, what storage it writes to, and which network or proxy it uses."),
    ]
    sections = [
        ("acceptance", "Acceptance of Terms", "<p>By running KYOKO or installing the KYOKO browser extension, you agree to use the software solely for lawful purposes and in accordance with these terms.</p>"),
        ("responsibility", "User Responsibility", "<p>KYOKO is a general-purpose BitTorrent client interface built on <code class=\"inline-code\">aria2c</code>. It does not host, index, or distribute copyrighted files. You are solely responsible for all magnet links, torrent files, and RSS feeds you choose to add.</p>"),
        ("security", "Local API Security", "<p>Keep your KYOKO API token private. Do not expose the local HTTP port to untrusted public networks without additional authentication and TLS termination.</p>"),
        ("disclaimer", "Disclaimer of Warranties", "<p>The software is provided \"as is\" without warranty of any kind. The authors are not liable for data loss, bandwidth charges, or network restrictions resulting from its use.</p>"),
    ]
    return _render_legal_doc(
        "terms",
        "Terms of Service",
        "Responsible use guidelines, local API security expectations, and software disclaimers for KYOKO.",
        facts,
        sections,
        default_theme=default_theme,
    )


def render_not_found_page(path="", default_theme="dark"):
    safe_path = escape(str(path or "/"))
    body = f"""
    <main class="page" style="display:flex;align-items:center;justify-content:center;min-height:calc(100vh - 150px);">
      <section class="panel" style="max-width:520px;width:100%;text-align:center;padding:34px 28px;gap:14px;">
        <div class="mono" style="font-size:12px;letter-spacing:0.12em;text-transform:uppercase;color:var(--accent);">Error 404</div>
        <h1 style="font-family:var(--font-serif);font-size:32px;font-weight:500;line-height:1.15;margin:0;">Page not found</h1>
        <p style="font-size:14px;color:var(--fg-2);line-height:1.6;margin:0;">
          The route <code class="inline-code">{safe_path}</code> does not exist in this KYOKO workspace.
        </p>
        <div style="display:flex;flex-wrap:wrap;justify-content:center;gap:8px;margin-top:8px;">
          <a href="/" class="btn primary">{render_svg("home", 14)}<span>Dashboard</span></a>
          <a href="/settings" class="btn">{render_svg("settings", 14)}<span>Settings</span></a>
          <a href="/help" class="btn">{render_svg("help", 14)}<span>Help</span></a>
        </div>
      </section>
    </main>
    """
    return _page_shell("404 — KYOKO", "not_found", body, default_theme=default_theme)
