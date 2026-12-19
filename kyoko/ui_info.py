# kyoko/ui_info.py — Mobile-only Info page (/info: Terms, Privacy, Security; Help removed on mobile).
import html as html_lib
from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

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
            "alert-circle", "Warranty & liability", "Provided as-is without implied warranties.",
            "<p>KYOKO is provided &ldquo;as is&rdquo; without warranty of any kind. Always verify checksums for executables and keep backups of important files.</p>",
        ),
    ])

    privacy_cards = "".join([
        _info_card(
            "shield", "Zero accounts, zero telemetry", "No sign-up, no analytics, no ad trackers.",
            "<p>KYOKO does not collect personal information, usage telemetry, crash analytics, or device identifiers. Everything stays in your local app storage.</p>",
            open_default=True,
        ),
        _info_card(
            "hard-drive", "Local state & downloads", "Stored only on your device.",
            "<p>Settings, transfer history, and downloaded files live on your device. Use <strong>Danger zone</strong> inside Advanced settings to clear history or wipe local traces anytime.</p>",
        ),
        _info_card(
            "radio", "Peer-to-peer visibility", "How BitTorrent and WebRTC networking works.",
            "<p>When downloading or seeding, your IP address is visible to peers in the swarm and trackers you connect to, as inherent to BitTorrent. Use a VPN or proxy in Network settings if you want IP privacy.</p>",
        ),
    ])

    security_cards = "".join([
        _info_card(
            "lock", "Loopback & token isolation", "Local API bound to 127.0.0.1 with per-session auth.",
            "<p>The embedded server binds strictly to loopback by default and protects every write endpoint with a random per-session token, host-header DNS-rebinding guards, and rate limiting.</p>",
            open_default=True,
        ),
        _info_card(
            "shield-check", "Path & input hardening", "Symlink containment, XXE guards, and SSRF filtering.",
            "<p>File paths are strictly contained within your chosen download directory, XML/RSS feeds are parsed safely, and archive extraction rejects path-traversal entries.</p>",
        ),
        _info_card(
            "key", "Encrypted backups & panic wipe", "Export AES-protected vaults or erase local traces.",
            "<p>Settings supports passphrase-encrypted configuration backups and an instant Panic wipe in Advanced settings to clear history, logs, and local auth keys.</p>",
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
    return page_shell("Info", "info", body, INFO_JS, settings=settings or {}, token=token, surface_app=False)
