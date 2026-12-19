# kyoko/ui_info.py — Mobile-only combined Info page (/info: Help, Terms, Privacy, Security).
import html as html_lib
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

INFO_JS = r"""
(function () {
  var tabs = $$('[data-info-tab]');
  var panels = $$('[data-info-panel]');
  var pill = document.getElementById('infoTabPill');
  var tabBar = document.getElementById('infoTabBar');
  var scrollEl = document.getElementById('infoScroll');
  var hero = document.getElementById('infoHero');
  var barTitle = document.getElementById('infoBarTitle');
  var VALID = { help: true, terms: true, privacy: true, security: true };

  function movePill(btn, instant) {
    if (!pill || !tabBar || !btn) return;
    var br = tabBar.getBoundingClientRect();
    var r = btn.getBoundingClientRect();
    if (!r.width) return;
    if (instant) pill.style.transition = 'none';
    pill.style.width = r.width + 'px';
    pill.style.transform = 'translate3d(' + (r.left - br.left) + 'px, 0, 0)';
    if (instant) {
      requestAnimationFrame(function () { pill.style.transition = ''; });
    }
  }

  function activateTab(key, pushHash, instant) {
    var id = VALID[key] ? key : 'help';
    var activeBtn = null;
    tabs.forEach(function (b) {
      var on = b.getAttribute('data-info-tab') === id;
      b.classList.toggle('is-active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
      if (on) activeBtn = b;
    });
    panels.forEach(function (p) {
      var on = p.getAttribute('data-info-panel') === id;
      p.hidden = !on;
      if (on) {
        p.classList.remove('is-entering');
        requestAnimationFrame(function () { p.classList.add('is-entering'); });
      }
    });
    if (activeBtn) movePill(activeBtn, instant);
    if (scrollEl) scrollEl.scrollTop = 0;
    if (pushHash && history.replaceState) {
      history.replaceState(null, '', '#' + id);
    }
  }

  tabs.forEach(function (b) {
    b.addEventListener('click', function () {
      activateTab(b.getAttribute('data-info-tab'), true, false);
    });
  });

  window.addEventListener('resize', function () {
    var cur = document.querySelector('[data-info-tab].is-active');
    if (cur) movePill(cur, true);
  });

  window.addEventListener('hashchange', function () {
    var h = (location.hash || '').replace(/^#/, '').toLowerCase();
    if (VALID[h]) activateTab(h, false, false);
  });

  /* Help live search (empty by default, no auto-focus) */
  var hInput = document.getElementById('infoHelpQ');
  var hClear = document.getElementById('infoHelpClear');
  var hEmpty = document.getElementById('infoHelpEmpty');
  var hCards = $$('[data-info-help-card]');
  function filterHelp(val) {
    var q = String(val || '').trim().toLowerCase();
    if (hClear) hClear.hidden = !q.length;
    var shown = 0;
    hCards.forEach(function (card) {
      var hay = (card.getAttribute('data-hay') || card.textContent || '').toLowerCase();
      var ok = !q || hay.indexOf(q) >= 0;
      card.hidden = !ok;
      if (ok) shown++;
    });
    if (hEmpty) hEmpty.hidden = shown > 0;
  }
  if (hInput) {
    hInput.value = '';
    hInput.addEventListener('input', function () { filterHelp(hInput.value); });
  }
  if (hClear) {
    hClear.addEventListener('click', function () {
      if (hInput) hInput.value = '';
      filterHelp('');
    });
  }

  /* Scroll-linked collapsing header (transform/opacity only) */
  if (scrollEl && hero && barTitle) {
    var raf = 0;
    function syncHeader() {
      raf = 0;
      var y = scrollEl.scrollTop || 0;
      var t = Math.max(0, Math.min(1, y / 56));
      hero.style.opacity = String(1 - t);
      hero.style.transform = 'translate3d(0,' + (-14 * t) + 'px,0) scale(' + (1 - 0.06 * t) + ')';
      barTitle.style.opacity = String(t);
      barTitle.style.transform = 'translate3d(0,' + (6 * (1 - t)) + 'px,0)';
    }
    scrollEl.addEventListener('scroll', function () {
      if (!raf) raf = requestAnimationFrame(syncHeader);
    }, { passive: true });
    syncHeader();
  }

  var initial = (location.hash || '').replace(/^#/, '').toLowerCase();
  activateTab(VALID[initial] ? initial : 'help', false, true);
  if (window.initAccordions) window.initAccordions(document);
})();
"""


def _info_card(ico, title, sub, body_html, open_default=False, help_card=False):
    esc = html_lib.escape
    hay = esc((title + " " + sub).lower())
    op = " open" if open_default else ""
    hc = f' data-info-help-card="1" data-hay="{hay}"' if help_card else ""
    return (
        f'<details class="info-card" data-smooth{op}{hc}>'
        f'<summary class="info-card-head">'
        f'<span class="info-card-ico" aria-hidden="true">{icon(ico, 18)}</span>'
        f'<span class="info-card-titles">'
        f'<span class="info-card-title">{esc(title)}</span>'
        f'<span class="info-card-sub">{esc(sub)}</span>'
        f'</span>'
        f'<span class="info-card-chev" aria-hidden="true">{icon("chevron-down", 18)}</span>'
        f'</summary>'
        f'<div class="faq-body info-card-body">{body_html}</div>'
        f'</details>'
    )


def render_info_page(settings=None, port=8080, token=""):
    """Unified mobile-first Info page combining Help, Terms, Privacy, and Security."""
    port = int(port or 8080)
    help_cards = "".join([
        _info_card(
            "zap", "Getting started", "Start downloads, add magnets, and browse public indexes.",
            '<p>Paste a magnet link or tap the search button on the Workstation to find torrents across configured indexes. '
            'Transfers run locally through the embedded <code class="inline-code">aria2c</code> engine with optional WebRTC fallback.</p>',
            open_default=True, help_card=True,
        ),
        _info_card(
            "cpu", "Engine & speed", "Auto, Normal, WebRTC modes and bandwidth caps.",
            '<p>Configure transfer routing in <a href="/settings#sec-engine">Settings → Engine</a>:</p>'
            '<ul><li><strong>Auto</strong> — uses native <code class="inline-code">aria2c</code> when available, falling back to WebRTC offline.</li>'
            '<li><strong>Normal</strong> — native BitTorrent daemon only.</li>'
            '<li><strong>WebRTC</strong> — browser-based WebRTC swarming.</li></ul>'
            '<p>Set sequential downloads, parallel caps, and speed schedules in <a href="/settings#sec-downloads">Downloads</a> and <a href="/settings#sec-network">Network</a>.</p>',
            help_card=True,
        ),
        _info_card(
            "upload", "Creating & seeding", "Package local files into a .torrent and magnet link.",
            '<p>Open <a href="/upload">Upload</a> to create a standard <code class="inline-code">.torrent</code> file and magnet URI from files on your device. '
            'Expand <strong>Advanced</strong> to adjust piece size, private flag, trackers, or comments. '
            'Tap <strong>Publish</strong> to open the publish sheet.</p>',
            help_card=True,
        ),
        _info_card(
            "shield-check", "Privacy & local storage", "Loopback isolation and zero cloud accounts.",
            '<p>Kyoko binds to <code class="inline-code">127.0.0.1</code> by default, verifies <code class="inline-code">X-Kyoko-Token</code> on mutating requests, '
            'and stores all state locally on your device. No telemetry or analytics are collected.</p>',
            help_card=True,
        ),
        _info_card(
            "triangle-alert", "Troubleshooting", "Fix metadata stalls, storage access, or port conflicts.",
            '<ul><li><strong>Stuck on “Fetching metadata”</strong> — ensure DHT is enabled in Network settings or try a source with more seeders.</li>'
            '<li><strong>Download folder</strong> — pick a writable folder in <a href="/settings#sec-general">Settings → General</a>.</li>'
            f'<li><strong>Desktop port conflict</strong> — start Kyoko with <code class="inline-code">python3 kyoko.py --web --port {port + 1}</code>.</li></ul>',
            help_card=True,
        ),
    ])

    terms_cards = "".join([
        _info_card(
            "file-text", "Scope & acceptance", "Open-source, local-first software terms.",
            '<p>Kyoko is open-source, local-first software for managing BitTorrent and WebRTC transfers on your own hardware. '
            'By using Kyoko or its companion extension, you agree to these terms.</p>',
            open_default=True,
        ),
        _info_card(
            "user", "User responsibility", "You are responsible for the content you transfer.",
            '<p>Kyoko does not host, index, or curate third-party files. Search results are fetched directly from external public indexes '
            'or custom URLs you supply. Ensure you have the legal right to download, create, or share any content.</p>',
        ),
        _info_card(
            "globe", "Third-party services & swarms", "External trackers, indexes, and relays.",
            '<p>Public torrent indexes, BitTorrent trackers, and WebRTC signaling relays are independent external services outside Kyoko’s control '
            'and may change or become unavailable without notice.</p>',
        ),
        _info_card(
            "code", "Open-source license & disclaimer", "Provided as-is without warranty.",
            '<p>Kyoko is provided “as is”, without warranty of any kind, express or implied. The maintainers are not liable for data loss, '
            'bandwidth usage, or damages arising from use of the software. Source code is maintained at '
            '<a href="https://github.com/ixmuted/kyoko" target="_blank" rel="noopener noreferrer">github.com/ixmuted/kyoko</a>.</p>',
        ),
    ])

    privacy_cards = "".join([
        _info_card(
            "folder", "Local-first storage", "Everything stays on your device.",
            '<p>Kyoko runs entirely on your own device. Settings, transfer history, custom search sources, and created '
            '<code class="inline-code">.torrent</code> metadata remain in local storage. Kyoko operates no cloud accounts and collects zero telemetry.</p>',
            open_default=True,
        ),
        _info_card(
            "network", "Network activity you initiate", "Outbound traffic happens only on your actions.",
            '<ul><li><strong>Index searches</strong> query only the public index or custom URL you choose.</li>'
            '<li><strong>BitTorrent &amp; WebRTC swarms</strong> connect directly to trackers and peers, who can see your IP unless routed through a VPN or SOCKS5 proxy.</li></ul>',
        ),
        _info_card(
            "sliders", "Your data controls", "Export, clear, or wipe anytime.",
            '<p>You retain full control over local data. Export or import JSON settings, clear search history, or wipe local state anytime under '
            '<a href="/settings#sec-privacy">Settings → Privacy &amp; Security</a>.</p>',
        ),
    ])

    security_cards = "".join([
        _info_card(
            "lock", "Loopback & origin isolation", "Strict localhost binding and token checks.",
            '<p>By default, Kyoko binds strictly to <code class="inline-code">127.0.0.1</code> and rejects external traffic unless LAN access is enabled. '
            'Mutating API calls require <code class="inline-code">X-Kyoko-Token</code> or the HttpOnly <code class="inline-code">kyoko_session</code> cookie with same-origin checks.</p>',
            open_default=True,
        ),
        _info_card(
            "shield-check", "Integrity & safety scanning", "SHA-512 verification and header checks.",
            '<p>Running a safety scan inspects file headers for disguised executables, flags configurable blocked extensions, '
            'and computes a <code class="inline-code">SHA-512</code> digest locally on your device.</p>',
        ),
        _info_card(
            "key-round", "Zero external transmission", "Credentials and lists never leave your device.",
            '<p>No auth tokens, infohashes, or transfer lists are ever transmitted to Kyoko servers. '
            'You can wipe local auth keys and logs anytime in <a href="/settings#sec-danger">Advanced settings</a>.</p>',
        ),
    ])

    body = f"""
<div class="info-page">
  <header class="info-topbar">
    <a class="info-back-btn" href="/settings" aria-label="Back to Settings">{icon("chevron-left", 22)}</a>
    <span class="info-bar-title" id="infoBarTitle">Info</span>
    <span class="info-bar-spacer" aria-hidden="true"></span>
  </header>
  <div class="info-hero" id="infoHero">
    <h1 class="info-large-title">Info</h1>
    <p class="info-hero-sub">Help, Terms, Privacy &amp; Security</p>
  </div>
  <div class="info-sheet">
    <div class="info-tabs-wrap">
      <div class="info-tabs" id="infoTabBar" role="tablist" aria-label="Info sections">
        <span class="info-tab-pill" id="infoTabPill" aria-hidden="true"></span>
        <button type="button" class="info-tab is-active" role="tab" aria-selected="true" data-info-tab="help">Help</button>
        <button type="button" class="info-tab" role="tab" aria-selected="false" data-info-tab="terms">Terms</button>
        <button type="button" class="info-tab" role="tab" aria-selected="false" data-info-tab="privacy">Privacy</button>
        <button type="button" class="info-tab" role="tab" aria-selected="false" data-info-tab="security">Security</button>
      </div>
    </div>
    <div class="info-scroll" id="infoScroll">
      <section class="info-panel" data-info-panel="help" role="tabpanel">
        <div class="info-search-pill">
          {icon("search", 18)}
          <input id="infoHelpQ" type="search" placeholder="Search help topics" aria-label="Search help topics" autocomplete="off">
          <button type="button" class="info-search-clear" id="infoHelpClear" aria-label="Clear search" hidden>{icon("x", 16)}</button>
        </div>
        <div class="info-sec-label">Guides &amp; FAQ</div>
        <div class="info-card-group">{help_cards}</div>
        <div class="info-empty" id="infoHelpEmpty" hidden>
          <div class="info-empty-ico">{icon("search", 24)}</div>
          <p>No matching help topics</p>
        </div>
      </section>
      <section class="info-panel" data-info-panel="terms" role="tabpanel" hidden>
        <div class="info-meta-strip"><span>Effective Dec 2026</span><span>·</span><span>Software Terms</span></div>
        <div class="info-sec-label">Terms of Service</div>
        <div class="info-card-group">{terms_cards}</div>
      </section>
      <section class="info-panel" data-info-panel="privacy" role="tabpanel" hidden>
        <div class="info-meta-strip"><span>Local-first</span><span>·</span><span>Zero telemetry</span></div>
        <div class="info-sec-label">Privacy Policy</div>
        <div class="info-card-group">{privacy_cards}</div>
      </section>
      <section class="info-panel" data-info-panel="security" role="tabpanel" hidden>
        <div class="info-meta-strip"><span>127.0.0.1 default</span><span>·</span><span>Token auth</span></div>
        <div class="info-sec-label">Security Architecture</div>
        <div class="info-card-group">{security_cards}</div>
      </section>
    </div>
  </div>
</div>"""
    return page_shell("Info", "info", body, INFO_JS, settings=settings or {}, token=token, surface_app=False)
