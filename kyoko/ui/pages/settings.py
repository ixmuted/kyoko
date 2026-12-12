"""Workspace Settings page (/settings) renderer."""

import html as _html
import json
from kyoko.ui.components import render_custom_dropdown, render_shell as _shell
from kyoko.ui.icons import icon

def render_settings_page(manager, port, token):
    s = manager.get_settings() if hasattr(manager, "get_settings") else {}
    theme = s.get("theme", "system")
    t_fmt = s.get("time_format", "12h")

    def chk(key, default=False):
        return " checked" if bool(s.get(key, default)) else ""

    def val(key, default=""):
        return _html.escape(str(s.get(key, default)))

    density_dd = render_custom_dropdown(
        "s-density",
        [("compact", "Compact"), ("balanced", "Balanced"), ("detailed", "Detailed")],
        selected_value=s.get("card_detail_level", "balanced"),
        aria_label="Card density",
        class_name="align-right",
        style="min-width:160px",
    )
    time_dd = render_custom_dropdown(
        "s-time-fmt",
        [("12h", "12-hour"), ("24h", "24-hour")],
        selected_value=t_fmt,
        aria_label="Time format",
        class_name="align-right",
        style="min-width:160px",
    )
    save_btn_dd = render_custom_dropdown(
        "s-save-btn",
        [("auto", "Auto"), ("always", "Always show"), ("remote_only", "Remote only")],
        selected_value=s.get("show_save_to_device_btn", "auto"),
        aria_label="Save button visibility",
        class_name="align-right",
        style="min-width:160px",
    )
    sort_dd = render_custom_dropdown(
        "s-default-sort",
        [("added", "Newest first"), ("speed", "Download speed"), ("progress", "Progress"), ("size", "Total size"), ("name", "Name")],
        selected_value=s.get("default_sort", "added"),
        aria_label="Default sort",
        class_name="align-right",
        style="min-width:160px",
    )
    zip_mode_dd = render_custom_dropdown(
        "s-zip-mode",
        [("auto_zip", "Auto (ZIP folders)"), ("always_zip", "Always ZIP"), ("never_zip", "Never ZIP (direct)")],
        selected_value=s.get("save_device_zip_mode", "auto_zip"),
        aria_label="Save-to-device packaging",
        class_name="align-right",
        style="min-width:176px",
    )
    zip_lvl_dd = render_custom_dropdown(
        "s-zip-lvl",
        [("0", "Store (fastest)"), ("1", "Fast (1)"), ("6", "Balanced (6)"), ("9", "Maximum (9)")],
        selected_value=str(s.get("zip_compression_level", 1)),
        aria_label="ZIP compression",
        class_name="align-right",
        style="min-width:176px",
    )
    alloc_dd = render_custom_dropdown(
        "s-alloc",
        [("prealloc", "Preallocate"), ("falloc", "Falloc (fast)"), ("trunc", "Truncate"), ("none", "None")],
        selected_value=s.get("file_allocation", "prealloc"),
        aria_label="File allocation",
        class_name="align-right",
        style="min-width:160px",
    )

    body = f"""
<div class="page-head">
  <div>
    <h1 class="page-title">Settings</h1>
    <p class="page-sub">Appearance, transfer defaults, keyboard shortcuts, and advanced engine controls.</p>
  </div>
  <div class="page-actions">
    <button class="btn" id="btn-mode-toggle" type="button" onclick="toggleSettingsMode()">{icon("sliders", "ico-sm")}<span id="mode-toggle-lbl">Standard</span></button>
    <button class="btn primary" type="button" onclick="saveSettings()">{icon("save", "ico-sm")}<span>Save Changes</span></button>
  </div>
</div>

<div class="search block" style="margin-bottom:16px">
  {icon("search", "ico-sm")}
  <input id="set-search" type="search" placeholder="Filter settings (regex active)..." oninput="filterSettings()">
</div>

<!-- 1. Appearance & Theme -->
<section class="panel" data-sec="appearance">
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Appearance</h2>
      <p class="panel-sub">Color mode, density, and timestamp formatting.</p>
    </div>
  </div>
  <div class="rows">
    <div class="row" data-k="theme light dark system appearance color">
      <div class="row-info">
        <div class="row-title">Theme</div>
        <div class="row-desc">Switch instantly between System, Light, and Dark palettes.</div>
      </div>
      <div class="row-control">
        <div class="theme-mode-control" role="group" aria-label="Theme mode">
          <button class="theme-mode-button" type="button" data-theme-btn="system" onclick="pickTheme('system')">{icon("monitor", "ico-sm")}<span>System</span></button>
          <button class="theme-mode-button" type="button" data-theme-btn="light" onclick="pickTheme('light')">{icon("sun", "ico-sm")}<span>Light</span></button>
          <button class="theme-mode-button" type="button" data-theme-btn="dark" onclick="pickTheme('dark')">{icon("moon", "ico-sm")}<span>Dark</span></button>
        </div>
      </div>
    </div>
    <div class="row" data-k="density compact balanced detailed cards">
      <div class="row-info">
        <div class="row-title">Queue Row Density</div>
        <div class="row-desc">Choose how much metadata is shown on each transfer row.</div>
      </div>
      <div class="row-control">{density_dd}</div>
    </div>
    <div class="row" data-k="time format 12h 24h clock">
      <div class="row-info">
        <div class="row-title">Time Format</div>
        <div class="row-desc">Display timestamps in 12-hour or 24-hour clock format.</div>
      </div>
      <div class="row-control">{time_dd}</div>
    </div>
    <div class="row" data-k="show saved path folder">
      <div class="row-info">
        <div class="row-title">Show Save Path on Queue Rows</div>
        <div class="row-desc">Display the destination path directly beneath each transfer title.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-show-path"{chk("show_saved_path_on_cards", False)}><span class="krix-slider"></span></label></div>
    </div>
    <div class="row" data-k="save to device button browser">
      <div class="row-info">
        <div class="row-title">Save-to-Device Action</div>
        <div class="row-desc">Control when browser download actions appear in transfer menus.</div>
      </div>
      <div class="row-control">{save_btn_dd}</div>
    </div>
  </div>
</section>

<!-- 2. Transfers & Queue -->
<section class="panel" data-sec="transfers">
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Transfers &amp; Queue</h2>
      <p class="panel-sub">Download directory, default queue behavior, and speed limits.</p>
    </div>
  </div>
  <div class="rows">
    <div class="row" data-k="download folder directory path browse">
      <div class="row-info">
        <div class="row-title">Download Folder</div>
        <div class="row-desc">Destination directory on disk for completed transfers.</div>
      </div>
      <div class="row-control" style="flex:1;max-width:360px">
        <input id="s-dl-dir" class="input mono grow" type="text" value="{val('download_dir', '')}">
        <button class="btn" type="button" onclick="openFolderPicker()">{icon("folder_open", "ico-sm")}<span>Browse</span></button>
      </div>
    </div>
    <div class="row" data-k="sequential piece download streaming order">
      <div class="row-info">
        <div class="row-title">Sequential piece download by default</div>
        <div class="row-desc">Fetch pieces in order so media files can be previewed while downloading.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-seq"{chk("sequential", False)}><span class="krix-slider"></span></label></div>
    </div>
    <div class="row" data-k="start paused by default queue">
      <div class="row-info">
        <div class="row-title">Start paused by default</div>
        <div class="row-desc">Add new magnets and .torrent files in a paused state until you resume them.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-start-paused"{chk("start_paused", False)}><span class="krix-slider"></span></label></div>
    </div>
    <div class="row" data-k="max parallel concurrent downloads">
      <div class="row-info">
        <div class="row-title">Max Parallel Downloads</div>
        <div class="row-desc">Maximum number of active transfers running simultaneously.</div>
      </div>
      <div class="row-control"><input id="s-max-par" class="input input-sm mono" type="number" min="1" max="64" value="{val('max_parallel', 4)}"></div>
    </div>
    <div class="row" data-k="download speed limit bandwidth">
      <div class="row-info">
        <div class="row-title">Download Speed Limit</div>
        <div class="row-desc">Global cap (e.g. 10M, 500K, or 0 for unlimited).</div>
      </div>
      <div class="row-control"><input id="s-dl-lim" class="input input-sm mono" type="text" value="{val('dl_limit', '0')}"></div>
    </div>
    <div class="row" data-k="upload speed limit bandwidth">
      <div class="row-info">
        <div class="row-title">Upload Speed Limit</div>
        <div class="row-desc">Global seeding cap (e.g. 2M, 250K, or 0 for unlimited).</div>
      </div>
      <div class="row-control"><input id="s-ul-lim" class="input input-sm mono" type="text" value="{val('ul_limit', '0')}"></div>
    </div>
    <div class="row" data-k="seed ratio limit">
      <div class="row-info">
        <div class="row-title">Seed Ratio Target</div>
        <div class="row-desc">Stop seeding once this ratio is reached (0 to stop immediately).</div>
      </div>
      <div class="row-control"><input id="s-seed-ratio" class="input input-sm mono" type="number" step="0.1" min="0" value="{val('seed_ratio', 1.0)}"></div>
    </div>
    <div class="row" data-k="seed time minutes">
      <div class="row-info">
        <div class="row-title">Seed Time (minutes)</div>
        <div class="row-desc">Maximum minutes to seed after completion (0 disables time cap).</div>
      </div>
      <div class="row-control"><input id="s-seed-time" class="input input-sm mono" type="number" min="0" value="{val('seed_time', 0)}"></div>
    </div>
    <div class="row" data-k="default queue sort">
      <div class="row-info">
        <div class="row-title">Default Queue Sort</div>
        <div class="row-desc">Initial ordering used when opening the Hub.</div>
      </div>
      <div class="row-control">{sort_dd}</div>
    </div>
    <div class="row" data-k="deduplicate skip existing downloads">
      <div class="row-info">
        <div class="row-title">Deduplicate Transfers</div>
        <div class="row-desc">Prevent adding duplicate info-hashes that are already in the queue.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-dedupe"{chk("dedupe_downloads", True)}><span class="krix-slider"></span></label></div>
    </div>
    <div class="row" data-k="check integrity verify hash">
      <div class="row-info">
        <div class="row-title">Verify Piece Integrity</div>
        <div class="row-desc">Verify piece hashes on completion before marking a transfer ready.</div>
      </div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-integrity"{chk("check_integrity", True)}><span class="krix-slider"></span></label></div>
    </div>
  </div>
</section>

<!-- 3. Keyboard Shortcuts -->
<section class="panel flush" data-sec="shortcuts">
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Keyboard Shortcuts</h2>
      <p class="panel-sub">Click Record on any action and press your desired key combination.</p>
    </div>
    <div class="cluster">
      <button class="btn sm" type="button" onclick="resetShortcutsUI()">{icon("rotate_ccw", "ico-sm")}<span>Reset Defaults</span></button>
      <button class="btn sm primary" type="button" onclick="saveShortcutsUI()">{icon("save", "ico-sm")}<span>Save Shortcuts</span></button>
    </div>
  </div>
  <div id="shortcuts-list" class="list"></div>
</section>

<!-- 4. Notifications & Packaging -->
<section class="panel" data-sec="notifications">
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Notifications &amp; Packaging</h2>
      <p class="panel-sub">Browser alerts and Save-to-Device archive preferences.</p>
    </div>
  </div>
  <div class="rows">
    <div class="row" data-k="notify complete download">
      <div class="row-info"><div class="row-title">Notify on Completion</div><div class="row-desc">Alert when a transfer finishes downloading.</div></div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-notify-done"{chk("notify_on_complete", True)}><span class="krix-slider"></span></label></div>
    </div>
    <div class="row" data-k="notify error">
      <div class="row-info"><div class="row-title">Notify on Error</div><div class="row-desc">Alert when a transfer encounters a tracker or disk error.</div></div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-notify-err"{chk("notify_on_error", True)}><span class="krix-slider"></span></label></div>
    </div>
    <div class="row" data-k="browser desktop notifications permission">
      <div class="row-info"><div class="row-title">Desktop Notifications</div><div class="row-desc">Send native OS notifications via your browser.</div></div>
      <div class="row-control">
        <button class="btn sm" type="button" onclick="requestNotifPerm()">Enable</button>
        <label class="krix-switch"><input type="checkbox" id="s-notify-desk"{chk("notify_browser_desktop", False)}><span class="krix-slider"></span></label>
      </div>
    </div>
    <div class="row" data-k="zip mode save device archive">
      <div class="row-info"><div class="row-title">Save-to-Device Packaging</div><div class="row-desc">How multi-file transfers are prepared for browser downloads.</div></div>
      <div class="row-control">{zip_mode_dd}</div>
    </div>
    <div class="row" data-k="zip compression level">
      <div class="row-info"><div class="row-title">ZIP Compression Level</div><div class="row-desc">Store (0) is fastest for already-compressed media files.</div></div>
      <div class="row-control">{zip_lvl_dd}</div>
    </div>
    <div class="row" data-k="auto cleanup temp zips">
      <div class="row-info"><div class="row-title">Auto-Cleanup Temp Archives</div><div class="row-desc">Remove temporary ZIP files after download completes.</div></div>
      <div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-clean-zips"{chk("auto_cleanup_temp_zips", True)}><span class="krix-slider"></span></label></div>
    </div>
  </div>
</section>

<!-- 5. Advanced: Network, Engine & Privacy (Hidden in Standard mode) -->
<section class="panel adv-only" data-sec="network" hidden>
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Network, Peers &amp; Alt Speed</h2>
      <p class="panel-sub">BitTorrent protocol tuning, proxies, and LAN binding.</p>
    </div>
  </div>
  <div class="rows">
    <div class="row" data-k="alt download limit throttle"><div class="row-info"><div class="row-title">Alt Speed Download Limit</div><div class="row-desc">Active when Alt Speed is toggled on Hub.</div></div><div class="row-control"><input id="s-alt-dl" class="input input-sm mono" value="{val('alt_dl_limit', '2M')}"></div></div>
    <div class="row" data-k="alt upload limit throttle"><div class="row-info"><div class="row-title">Alt Speed Upload Limit</div><div class="row-desc">Upload cap during Alt Speed mode.</div></div><div class="row-control"><input id="s-alt-ul" class="input input-sm mono" value="{val('alt_ul_limit', '500K')}"></div></div>
    <div class="row" data-k="bt port listen"><div class="row-info"><div class="row-title">BitTorrent Listen Port</div><div class="row-desc">TCP/UDP port range for peer connections.</div></div><div class="row-control"><input id="s-bt-port" class="input input-sm mono" value="{val('bt_port', '6881-6999')}"></div></div>
    <div class="row" data-k="max peers swarm"><div class="row-info"><div class="row-title">Max Peers per Torrent</div><div class="row-desc">Maximum peer connections per active transfer.</div></div><div class="row-control"><input id="s-max-peers" class="input input-sm mono" type="number" value="{val('max_peers', 100)}"></div></div>
    <div class="row" data-k="file allocation disk"><div class="row-info"><div class="row-title">File Allocation</div><div class="row-desc">How disk space is reserved for incoming files.</div></div><div class="row-control">{alloc_dd}</div></div>
    <div class="row" data-k="dht enable"><div class="row-info"><div class="row-title">Enable DHT</div><div class="row-desc">Distributed Hash Table for trackerless peer discovery.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-dht"{chk("enable_dht", True)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="pex peer exchange"><div class="row-info"><div class="row-title">Enable PEX</div><div class="row-desc">Peer Exchange for faster swarm discovery.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-pex"{chk("enable_pex", True)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="lpd local peer discovery"><div class="row-info"><div class="row-title">Enable LPD</div><div class="row-desc">Local Peer Discovery on your local network.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-lpd"{chk("enable_lpd", True)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="require crypto encryption"><div class="row-info"><div class="row-title">Require Peer Encryption</div><div class="row-desc">Reject unencrypted peer handshakes.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-crypto"{chk("require_crypto", False)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="https trackers only"><div class="row-info"><div class="row-title">HTTPS Trackers Only</div><div class="row-desc">Ignore plain HTTP tracker announce URLs.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-https-tr"{chk("https_trackers_only", False)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="proxy url http socks"><div class="row-info"><div class="row-title">Proxy URL</div><div class="row-desc">Optional HTTP or SOCKS5 proxy for requests.</div></div><div class="row-control"><input id="s-proxy" class="input input-md mono" placeholder="socks5://127.0.0.1:1080" value="{val('proxy_url', '')}"></div></div>
    <div class="row" data-k="tor socks5 proxy"><div class="row-info"><div class="row-title">Tor SOCKS5 Proxy</div><div class="row-desc">Route traffic through a local Tor daemon.</div></div><div class="row-control"><input id="s-tor" class="input input-md mono" placeholder="socks5h://127.0.0.1:9050" value="{val('tor_socks5_proxy', '')}"></div></div>
    <div class="row" data-k="lan access enable"><div class="row-info"><div class="row-title">Allow LAN Access</div><div class="row-desc">Expose web UI to explicitly allowed LAN IPs.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-lan"{chk("lan_enabled", False)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="lan allowed ips"><div class="row-info"><div class="row-title">LAN Allowed IPs</div><div class="row-desc">Comma-separated IPv4/CIDR allowlist.</div></div><div class="row-control"><input id="s-lan-ips" class="input input-md mono" placeholder="192.168.1.0/24" value="{val('lan_allowed_ips', '')}"></div></div>
  </div>
</section>

<!-- 6. Advanced: Security, RSS & Diagnostics -->
<section class="panel adv-only" data-sec="security" hidden>
  <div class="panel-head">
    <div>
      <h2 class="panel-title">Security, RSS &amp; Diagnostics</h2>
      <p class="panel-sub">Malware guard, automated RSS feeds, logs, and encrypted backups.</p>
    </div>
  </div>
  <div class="rows">
    <div class="row" data-k="malware guard scan"><div class="row-info"><div class="row-title">Malware Guard</div><div class="row-desc">Flag suspicious executable payloads and double extensions.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-malware"{chk("malware_guard", True)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="privacy kill switch"><div class="row-info"><div class="row-title">Privacy Kill Switch</div><div class="row-desc">Halt transfers if configured proxy/VPN becomes unreachable.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-killsw"{chk("privacy_kill_switch", False)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="ephemeral mode"><div class="row-info"><div class="row-title">Ephemeral Mode</div><div class="row-desc">Avoid persisting transfer history to disk.</div></div><div class="row-control"><label class="krix-switch"><input type="checkbox" id="s-ephem"{chk("ephemeral_mode", False)}><span class="krix-slider"></span></label></div></div>
    <div class="row" data-k="rss feeds add poll">
      <div class="row-info"><div class="row-title">RSS Feed Auto-Download</div><div class="row-desc">Subscribe to a torrent RSS URL and poll on demand.</div></div>
      <div class="row-control" style="flex:1;max-width:360px">
        <input id="rss-url" class="input mono grow" type="url" placeholder="https://example.com/rss.xml">
        <button class="btn sm" type="button" onclick="addRssFeed()">Add</button>
        <button class="btn sm" type="button" onclick="pollRssFeeds()">Poll</button>
      </div>
    </div>
    <div class="row" data-k="custom search source url">
      <div class="row-info"><div class="row-title">Custom Search Endpoint</div><div class="row-desc">Add a persistent URL template (use <code>{{q}}</code>) for Search Torrents.</div></div>
      <div class="row-control" style="flex:1;max-width:360px">
        <input id="cs-url" class="input mono grow" type="url" placeholder="https://site.org/search?q={{q}}">
        <button class="btn sm" type="button" onclick="addCustomSearch()">Add</button>
      </div>
    </div>
    <div class="row" data-k="logs diagnostics export import vault e2ee">
      <div class="row-info"><div class="row-title">Diagnostics &amp; Backups</div><div class="row-desc">Inspect live engine logs or export/import encrypted settings.</div></div>
      <div class="row-control">
        <button class="btn sm" type="button" onclick="openLogsModal()">{icon("terminal", "ico-sm")}<span>Logs</span></button>
        <button class="btn sm" type="button" onclick="exportSettingsJson()">{icon("download", "ico-sm")}<span>Export JSON</span></button>
        <button class="btn sm" type="button" onclick="openVaultModal()">{icon("lock", "ico-sm")}<span>E2EE Vault</span></button>
      </div>
    </div>
  </div>
</section>

<!-- 7. Danger Zone (Reset Settings lives here, not in top header) -->
<section class="panel danger" data-sec="danger">
  <div class="panel-head">
    <div>
      <h2 class="panel-title" style="color:var(--error)">Danger Zone</h2>
      <p class="panel-sub">Destructive actions require explicit confirmation.</p>
    </div>
  </div>
  <div class="rows">
    <div class="row" data-k="reset settings defaults">
      <div class="row-info">
        <div class="row-title">Reset Settings to Defaults</div>
        <div class="row-desc">Restore all preferences to factory values without deleting downloaded files.</div>
      </div>
      <div class="row-control">
        <button class="btn danger danger-zone-btn" type="button" onclick="openDangerModal('reset')">Reset Settings</button>
      </div>
    </div>
    <div class="row" data-k="panic wipe clear all">
      <div class="row-info">
        <div class="row-title danger">Panic Wipe</div>
        <div class="row-desc">Immediately clear active queue, history, logs, and temporary caches.</div>
      </div>
      <div class="row-control">
        <button class="btn danger danger-zone-btn" type="button" onclick="openDangerModal('wipe')">Panic Wipe</button>
      </div>
    </div>
  </div>
</section>

<!-- Folder Browser Modal -->
<div class="modal-backdrop" id="dir-modal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-card wide">
    <div class="modal-head">
      <h3 class="modal-title">Choose Download Folder</h3>
      <button class="icon-btn sm" type="button" onclick="document.getElementById('dir-modal').classList.remove('open')">{icon("x", "ico")}</button>
    </div>
    <div class="modal-body">
      <div class="cluster">
        <input id="dir-cur" class="input mono grow" type="text" readonly>
        <button class="btn sm" type="button" onclick="browseDirParent()">Up</button>
      </div>
      <div id="dir-list" class="dir-list"></div>
    </div>
    <div class="modal-actions">
      <button class="btn" type="button" onclick="document.getElementById('dir-modal').classList.remove('open')">Cancel</button>
      <button class="btn primary" type="button" onclick="confirmDirPick()">Select This Folder</button>
    </div>
  </div>
</div>

<!-- Logs Modal -->
<div class="modal-backdrop" id="logs-modal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-card wide">
    <div class="modal-head">
      <h3 class="modal-title">Engine Logs</h3>
      <button class="icon-btn sm" type="button" onclick="document.getElementById('logs-modal').classList.remove('open')">{icon("x", "ico")}</button>
    </div>
    <div class="modal-body">
      <pre id="logs-pre" class="log-pre">Loading logs...</pre>
    </div>
    <div class="modal-actions">
      <button class="btn" type="button" onclick="openLogsModal()">Refresh</button>
      <button class="btn primary" type="button" onclick="document.getElementById('logs-modal').classList.remove('open')">Close</button>
    </div>
  </div>
</div>

<!-- E2EE Vault Modal -->
<div class="modal-backdrop" id="vault-modal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-card">
    <div class="modal-head">
      <h3 class="modal-title">Encrypted Settings Vault</h3>
      <button class="icon-btn sm" type="button" onclick="document.getElementById('vault-modal').classList.remove('open')">{icon("x", "ico")}</button>
    </div>
    <p class="modal-text">Export your configuration encrypted with a passphrase, or paste a vault payload to restore.</p>
    <div class="modal-body">
      <div class="field"><label for="vault-pass">Passphrase</label><input id="vault-pass" class="input" type="password" placeholder="Enter passphrase"></div>
      <div class="field"><label for="vault-data">Vault Payload (for import)</label><textarea id="vault-data" class="input" rows="3" placeholder="Paste encrypted vault JSON..."></textarea></div>
    </div>
    <div class="modal-actions">
      <button class="btn" type="button" onclick="importVault()">Import</button>
      <button class="btn primary" type="button" onclick="exportVault()">Export Vault</button>
    </div>
  </div>
</div>

<!-- Type-to-Confirm Danger Modal -->
<div class="modal-backdrop" id="danger-modal" onclick="if(event.target===this)this.classList.remove('open')">
  <div class="modal-card">
    <div class="modal-head">
      <h3 class="modal-title" id="danger-title">Confirm Action</h3>
      <button class="icon-btn sm" type="button" onclick="document.getElementById('danger-modal').classList.remove('open')">{icon("x", "ico")}</button>
    </div>
    <p class="modal-text" id="danger-desc"></p>
    <div class="modal-body">
      <input id="danger-input" class="input mono" type="text" placeholder="Type confirmation word">
    </div>
    <div class="modal-actions">
      <button class="btn" type="button" onclick="document.getElementById('danger-modal').classList.remove('open')">Cancel</button>
      <button class="btn danger" type="button" onclick="executeDanger()">Confirm</button>
    </div>
  </div>
</div>
"""

    script = f"""
const TOKEN = {json.dumps(str(token))};
let advMode = false;
let _curDir = '';
let _curParent = '';
let _dangerKind = '';
let _scDraft = Object.assign({{}}, window.kyokoShortcuts || window.KYOKO_DEFAULT_SHORTCUTS);

const SC_LABELS = {{
  focus_search: 'Focus Search Bar',
  open_torrent_search: 'Open Torrent Search Drawer',
  add_torrent: 'Focus Magnet Composer',
  toggle_alt_speed: 'Toggle Alt Speed Limit',
  toggle_theme: 'Switch Light / Dark Theme',
  go_home: 'Go to Home',
  go_hub: 'Go to Hub',
  go_upload: 'Go to Upload',
  go_history: 'Go to History',
  go_settings: 'Go to Settings',
  go_help: 'Go to Help',
  close_modal: 'Close Modal / Drawer'
}};

function esc(s) {{ return String(s == null ? '' : s).replace(/[&<>"']/g, c => ({{'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}}[c])); }}
async function api(ep, body) {{
  const r = await fetch('/api/' + ep, {{
    method: 'POST', credentials: 'same-origin',
    headers: {{ 'Content-Type': 'application/json', 'X-Kyoko-Token': TOKEN }},
    body: JSON.stringify(body || {{}})
  }});
  return r.json().catch(() => ({{ ok: false, error: 'HTTP ' + r.status }}));
}}

function pickTheme(pref) {{
  window.kyokoSetTheme(pref);
  api('settings', {{ theme: pref }});
  window.showToast('Theme set to ' + pref);
}}

function toggleSettingsMode() {{
  advMode = !advMode;
  document.getElementById('mode-toggle-lbl').textContent = advMode ? 'Advanced' : 'Standard';
  document.getElementById('btn-mode-toggle').classList.toggle('active-alt', advMode);
  document.querySelectorAll('.adv-only').forEach(el => {{ el.hidden = !advMode; }});
  filterSettings();
}}

function filterSettings() {{
  const q = (document.getElementById('set-search').value || '').trim();
  document.querySelectorAll('section.panel .row').forEach(row => {{
    const text = (row.textContent || '') + ' ' + (row.getAttribute('data-k') || '');
    row.style.display = window.kyokoMatch(text, q) ? '' : 'none';
  }});
}}

async function saveSettings() {{
  const payload = {{
    theme: window.kyokoGetThemePref(),
    card_detail_level: document.getElementById('s-density').value,
    time_format: document.getElementById('s-time-fmt').value,
    show_saved_path_on_cards: document.getElementById('s-show-path').checked,
    show_save_to_device_btn: document.getElementById('s-save-btn').value,
    download_dir: document.getElementById('s-dl-dir').value.trim(),
    sequential: document.getElementById('s-seq').checked,
    start_paused: document.getElementById('s-start-paused').checked,
    max_parallel: Number(document.getElementById('s-max-par').value || 4),
    dl_limit: document.getElementById('s-dl-lim').value.trim() || '0',
    ul_limit: document.getElementById('s-ul-lim').value.trim() || '0',
    seed_ratio: Number(document.getElementById('s-seed-ratio').value || 0),
    seed_time: Number(document.getElementById('s-seed-time').value || 0),
    default_sort: document.getElementById('s-default-sort').value,
    dedupe_downloads: document.getElementById('s-dedupe').checked,
    check_integrity: document.getElementById('s-integrity').checked,
    notify_on_complete: document.getElementById('s-notify-done').checked,
    notify_on_error: document.getElementById('s-notify-err').checked,
    notify_browser_desktop: document.getElementById('s-notify-desk').checked,
    save_device_zip_mode: document.getElementById('s-zip-mode').value,
    zip_compression_level: Number(document.getElementById('s-zip-lvl').value || 1),
    auto_cleanup_temp_zips: document.getElementById('s-clean-zips').checked,
    alt_dl_limit: document.getElementById('s-alt-dl').value.trim() || '2M',
    alt_ul_limit: document.getElementById('s-alt-ul').value.trim() || '500K',
    bt_port: document.getElementById('s-bt-port').value.trim() || '6881-6999',
    max_peers: Number(document.getElementById('s-max-peers').value || 100),
    file_allocation: document.getElementById('s-alloc').value,
    enable_dht: document.getElementById('s-dht').checked,
    enable_pex: document.getElementById('s-pex').checked,
    enable_lpd: document.getElementById('s-lpd').checked,
    require_crypto: document.getElementById('s-crypto').checked,
    https_trackers_only: document.getElementById('s-https-tr').checked,
    proxy_url: document.getElementById('s-proxy').value.trim(),
    tor_socks5_proxy: document.getElementById('s-tor').value.trim(),
    lan_enabled: document.getElementById('s-lan').checked,
    lan_allowed_ips: document.getElementById('s-lan-ips').value.trim(),
    malware_guard: document.getElementById('s-malware').checked,
    privacy_kill_switch: document.getElementById('s-killsw').checked,
    ephemeral_mode: document.getElementById('s-ephem').checked
  }};
  const r = await api('settings', payload);
  if (r.ok) {{
    try {{
      localStorage.setItem('kyoko-density', payload.card_detail_level);
      localStorage.setItem('kyoko-show-path', payload.show_saved_path_on_cards ? '1' : '0');
      localStorage.setItem('kyoko-save-btn-mode', payload.show_save_to_device_btn);
    }} catch (e) {{}}
    window.kyokoApplyDisplayPrefs(payload);
    window.showToast('Settings saved');
  }} else {{
    window.showToast(r.error || 'Failed to save settings', true);
  }}
}}

/* Keyboard Shortcuts */
function renderShortcuts() {{
  const box = document.getElementById('shortcuts-list');
  box.innerHTML = Object.keys(SC_LABELS).map(k => `
    <div class="list-item">
      <div class="list-main"><span class="list-name">${{esc(SC_LABELS[k])}}</span></div>
      <div class="cluster">
        <span class="sc-key" id="sck-${{k}}">${{esc(_scDraft[k] || '')}}</span>
        <button class="btn sm" type="button" onclick="recordShortcut('${{k}}')">Record</button>
      </div>
    </div>`).join('');
}}

function recordShortcut(key) {{
  const badge = document.getElementById('sck-' + key);
  if (!badge) return;
  window._kyokoRecordingShortcut = true;
  badge.classList.add('recording');
  badge.textContent = 'Press key...';
  const handler = function(e) {{
    e.preventDefault(); e.stopPropagation();
    if (['Control', 'Shift', 'Alt', 'Meta'].includes(e.key)) return;
    const parts = [];
    if (e.ctrlKey || e.metaKey) parts.push('ctrl');
    if (e.altKey) parts.push('alt');
    if (e.shiftKey && e.key.length > 1) parts.push('shift');
    parts.push(String(e.key || '').toLowerCase());
    _scDraft[key] = parts.join('+');
    window._kyokoRecordingShortcut = false;
    document.removeEventListener('keydown', handler, true);
    renderShortcuts();
  }};
  document.addEventListener('keydown', handler, true);
}}

async function saveShortcutsUI() {{
  window.kyokoShortcuts = Object.assign({{}}, _scDraft);
  try {{ localStorage.setItem('kyoko-shortcuts', JSON.stringify(_scDraft)); }} catch (e) {{}}
  const r = await api('action', {{ action: 'save_shortcuts', shortcuts: _scDraft }});
  window.showToast(r.ok !== false ? 'Shortcuts saved' : (r.error || 'Save failed'), r.ok === false);
}}

async function resetShortcutsUI() {{
  _scDraft = Object.assign({{}}, window.KYOKO_DEFAULT_SHORTCUTS);
  window.kyokoShortcuts = Object.assign({{}}, _scDraft);
  try {{ localStorage.setItem('kyoko-shortcuts', JSON.stringify(_scDraft)); }} catch (e) {{}}
  await api('action', {{ action: 'reset_shortcuts' }});
  renderShortcuts();
  window.showToast('Shortcuts reset to defaults');
}}

async function loadShortcutsUI() {{
  try {{
    const r = await api('action', {{ action: 'get_shortcuts' }});
    if (r && r.shortcuts) Object.assign(_scDraft, r.shortcuts);
  }} catch (e) {{}}
  renderShortcuts();
}}

function requestNotifPerm() {{
  if (!('Notification' in window)) {{ window.showToast('Notifications not supported in this browser', true); return; }}
  Notification.requestPermission().then(p => window.showToast('Notification permission: ' + p));
}}

/* Folder Picker */
async function openFolderPicker(path) {{
  document.getElementById('dir-modal').classList.add('open');
  const start = path || document.getElementById('s-dl-dir').value.trim();
  const r = await api('action', {{ action: 'browse_dir', path: start }});
  if (!r.ok) {{ window.showToast(r.error || 'Cannot read directory', true); return; }}
  _curDir = r.current || start;
  _curParent = r.parent || '';
  document.getElementById('dir-cur').value = _curDir;
  const dirs = r.dirs || r.entries || [];
  document.getElementById('dir-list').innerHTML = dirs.length
    ? dirs.map(d => {{
        const p = typeof d === 'string' ? d : (d.path || d.name);
        const n = typeof d === 'string' ? d.split('/').pop() : (d.name || p);
        return `<button class="dir-item" type="button" onclick="openFolderPicker(${{JSON.stringify(p)}})">${{esc(n)}}</button>`;
      }}).join('')
    : '<div class="empty">No subdirectories</div>';
}}
function browseDirParent() {{ if (_curParent) openFolderPicker(_curParent); }}
function confirmDirPick() {{
  if (_curDir) document.getElementById('s-dl-dir').value = _curDir;
  document.getElementById('dir-modal').classList.remove('open');
}}

/* RSS, Custom Search, Logs, Vault */
async function addRssFeed() {{
  const url = document.getElementById('rss-url').value.trim();
  if (!url) return;
  const r = await api('action', {{ action: 'add_rss', url }});
  window.showToast(r.ok ? 'RSS feed added' : (r.error || 'Failed'), !r.ok);
  if (r.ok) document.getElementById('rss-url').value = '';
}}
async function pollRssFeeds() {{
  const r = await api('action', {{ action: 'poll_rss' }});
  window.showToast(r.ok ? ('Polled feeds · added ' + (r.added || 0)) : (r.error || 'Poll failed'), !r.ok);
}}
async function addCustomSearch() {{
  const url = document.getElementById('cs-url').value.trim();
  if (!url) return;
  const r = await api('action', {{ action: 'add_custom_search', url }});
  window.showToast(r.ok ? 'Custom search source saved' : (r.error || 'Failed'), !r.ok);
  if (r.ok) document.getElementById('cs-url').value = '';
}}
async function openLogsModal() {{
  document.getElementById('logs-modal').classList.add('open');
  const r = await api('action', {{ action: 'get_logs', limit: 200 }});
  const lines = r.logs || r.lines || [];
  document.getElementById('logs-pre').textContent = lines.length ? lines.join('\\n') : 'No log entries.';
}}
async function exportSettingsJson() {{
  const r = await api('action', {{ action: 'export_settings' }});
  const blob = new Blob([JSON.stringify(r.settings || r, null, 2)], {{ type: 'application/json' }});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob); a.download = 'kyoko-settings.json'; a.click();
  window.showToast('Exported settings JSON');
}}
function openVaultModal() {{ document.getElementById('vault-modal').classList.add('open'); }}
async function exportVault() {{
  const pw = document.getElementById('vault-pass').value;
  if (!pw) {{ window.showToast('Enter a passphrase first', true); return; }}
  const r = await api('action', {{ action: 'export_e2ee_backup', passphrase: pw }});
  if (r.ok) {{
    document.getElementById('vault-data').value = typeof r.backup === 'string' ? r.backup : JSON.stringify(r.backup || r);
    window.showToast('Encrypted vault generated');
  }} else window.showToast(r.error || 'Export failed', true);
}}
async function importVault() {{
  const pw = document.getElementById('vault-pass').value;
  const data = document.getElementById('vault-data').value.trim();
  if (!pw || !data) {{ window.showToast('Provide both passphrase and vault data', true); return; }}
  const r = await api('action', {{ action: 'import_e2ee_backup', passphrase: pw, backup: data }});
  window.showToast(r.ok ? 'Vault restored — reload to apply' : (r.error || 'Import failed'), !r.ok);
}}

/* Danger Zone */
function openDangerModal(kind) {{
  _dangerKind = kind;
  document.getElementById('danger-input').value = '';
  if (kind === 'reset') {{
    document.getElementById('danger-title').textContent = 'Reset Settings to Defaults';
    document.getElementById('danger-desc').textContent = 'Type RESET below to restore default preferences.';
  }} else {{
    document.getElementById('danger-title').textContent = 'Panic Wipe';
    document.getElementById('danger-desc').textContent = 'Type WIPE below to clear queues, history, and caches.';
  }}
  document.getElementById('danger-modal').classList.add('open');
  setTimeout(() => document.getElementById('danger-input').focus(), 60);
}}
async function executeDanger() {{
  const typed = document.getElementById('danger-input').value.trim().toUpperCase();
  if (_dangerKind === 'reset') {{
    if (typed !== 'RESET') {{ window.showToast('Type RESET to confirm', true); return; }}
    const r = await api('settings', {{ reset: true }});
    if (r.ok) {{ window.showToast('Settings reset'); location.reload(); }}
    else window.showToast(r.error || 'Reset failed', true);
  }} else {{
    if (typed !== 'WIPE') {{ window.showToast('Type WIPE to confirm', true); return; }}
    const r = await api('action', {{ action: 'panic_wipe' }});
    if (r.ok) {{ window.showToast('Panic wipe complete'); location.reload(); }}
    else window.showToast(r.error || 'Wipe failed', true);
  }}
}}

loadShortcutsUI();
"""
    return _shell("Settings", "settings", body, script, default_theme=theme, time_format=t_fmt, page_cls="", surface_app=True)

