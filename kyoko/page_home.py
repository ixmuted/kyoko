# kyoko/page_home.py — Home (/): editorial top nav, serif hero with a live-looking Workstation preview,
# six-card feature grid, quick start, closing call to action and the shared minimal footer.

import html as html_lib

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

HOME_JS = r"""
(function () {
  var btn = document.getElementById('homeMenuBtn'), menu = document.getElementById('homeMenu');
  if (!btn || !menu) return;
  function set(open) {
    menu.classList.toggle('open', open);
    btn.setAttribute('aria-expanded', open ? 'true' : 'false');
    btn.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  }
  btn.addEventListener('click', function (e) { e.stopPropagation(); set(!menu.classList.contains('open')); });
  document.addEventListener('click', function (e) { if (!e.target.closest('#homeNav')) set(false); });
  window.__escStack.push(function () { if (menu.classList.contains('open')) { set(false); return true; } return false; });
  window.addEventListener('resize', function () { if (window.innerWidth >= 900) set(false); });
})();
"""


def _preview():
    """Static Workstation preview built from the same classes as the real page."""
    def row(ico, state, label, name, meta, pct):
        prog = f'<div class="progress"><span style="width:{pct}%"></span></div>' if pct is not None else ""
        return (
            f'<div class="job st-{state}"><span class="job-ico">{icon(ico, 18)}</span><div class="job-info">'
            f'<div class="job-line"><span class="job-name">{name}</span><span class="pill {state}">{label}</span></div>'
            f'<div class="job-meta">{meta}</div>{prog}</div></div>'
        )

    rows = "".join((
        row("disc", "active", "Downloading", "ubuntu-24.04-desktop-amd64.iso",
            '<span class="m"><b>62.4%</b></span><span class="m">3.68 GB / 5.90 GB</span><span class="m"><b>&darr; 8.0 MB/s</b></span><span class="m">ETA 3m</span>', 62),
        row("file-video", "active", "Downloading", "Big Buck Bunny 1080p",
            '<span class="m"><b>12.1%</b></span><span class="m">285 MB / 2.3 GB</span><span class="m"><b>&darr; 3.1 MB/s</b></span><span class="m">ETA 10m</span>', 12),
        row("folder", "ok", "Completed", "Open movies collection",
            '<span class="m"><b>14.8 GB</b></span><span class="m">&uarr; 0.3 MB/s</span>', None),
    ))
    stats = (
        f'<div class="stats"><div class="stat"><div class="stat-label">{icon("arrow-down", 13)}Download</div><div class="stat-val">11.5 <small>MB/s</small></div></div>'
        f'<div class="stat"><div class="stat-label">{icon("arrow-up", 13)}Upload</div><div class="stat-val">0.4 <small>MB/s</small></div></div>'
        f'<div class="stat"><div class="stat-label">{icon("workstation", 13)}Active</div><div class="stat-val">2 <small>of 3</small></div></div>'
        f'<div class="stat"><div class="stat-label">{icon("hard-drive", 13)}Disk free</div><div class="stat-val">212 <small>GB</small></div></div></div>'
    )
    return (
        '<div class="mock" aria-hidden="true"><div class="mock-bar"><span class="mock-dot"></span><span class="mock-dot"></span>'
        '<span class="mock-dot"></span><span class="mock-title">Workstation</span></div><div class="mock-body">'
        f'<div class="mock-head"><div class="page-title">Workstation</div><span class="btn sm">{icon("search", 14)}<span>Search torrents</span></span></div>'
        f'{stats}<div class="list-card">{rows}</div></div></div>'
    )


def render_home_page(manager, port, token):
    s = dict(manager.settings)
    port = int(port or 8080)
    cmd = f"python3 kyoko.py --web --port {port}"

    features = [
        ("workstation", "Workstation", "Add magnets or .torrent files, sort and filter the queue, select several transfers at once and inspect files, trackers and peers.", "Open Workstation", "/workstation"),
        ("package", "Create and seed", "Package any file or folder into a .torrent and magnet link, with custom piece sizes, trackers and private flags.", "Open Upload", "/upload"),
        ("library", "Library", "Search every finished, failed or removed transfer, select many at once, re-add them, or clear a chosen time range.", "Open Library", "/history"),
        ("globe", "Browser companion", "Pair the Manifest V3 extension automatically, capture magnet links from any tab and fall back to WebRTC when the engine is offline.", "Read the extension guide", "/help#extension"),
        ("shield-check", "Private by design", "A loopback-only, token-authenticated API, a realpath download jail and SHA-512 safety scans, with zero telemetry.", "Security architecture", "/security"),
        ("sliders-horizontal", "Settings that stay out of the way", "Engine modes, speed limits, notifications and shortcuts, with a simple Standard view and a deeper Advanced view.", "Open Settings", "/settings"),
    ]
    feat_html = "".join(
        f'<article class="feat"><span class="feat-ico">{icon(ico, 22)}</span><h3>{html_lib.escape(t)}</h3><p>{html_lib.escape(d)}</p>'
        f'<a class="feat-link" href="{href}"><span>{html_lib.escape(cta)}</span>{icon("arrow-right", 15)}</a></article>'
        for ico, t, d, cta, href in features
    )

    body = f"""
<div class="home">
  <section class="hero">
    <div class="hero-copy">
      <h1 class="hero-title">A calm workstation for every transfer.</h1>
      <p class="hero-sub">Kyoko runs on your own machine and brings native BitTorrent, browser pairing and a WebRTC fallback into one quiet workspace. No accounts, no telemetry.</p>
      <div class="hero-cta">
        <a class="btn primary lg" href="/workstation">Open Workstation</a>
        <a class="btn lg" href="/help">Read the docs</a>
      </div>
      <div class="hero-meta">
        <span>{icon("check", 15)}No accounts</span>
        <span>{icon("check", 15)}No telemetry</span>
        <span>{icon("check", 15)}Loopback only</span>
      </div>
    </div>
    <div class="hero-visual">{_preview()}</div>
  </section>

  <section class="home-sec" id="features">
    <h2 class="home-sec-title">Everything you need to move files, in one place.</h2>
    <p class="home-sec-sub">Each page has one job and keeps its controls where you expect them.</p>
    <div class="feat-grid">{feat_html}</div>
  </section>

  <section class="home-sec" id="start">
    <div class="qs">
      <div>
        <h2 class="home-sec-title">Run it with one command.</h2>
        <p class="home-sec-sub">The web workspace needs only Python&rsquo;s standard library. No build step, no frameworks and no pip packages.</p>
      </div>
      <div class="stack" style="gap:18px">
        <div class="cmd"><code id="homeCmd">{html_lib.escape(cmd)}</code>
          <button type="button" class="btn sm" data-copy-target="homeCmd">{icon("copy", 14)}<span>Copy</span></button></div>
        <ol class="qs-steps">
          <li><strong>Start Kyoko</strong> by running the command in a terminal.</li>
          <li><strong>Open the Workstation</strong> at <span class="inline-code">http://127.0.0.1:{port}/workstation</span>.</li>
          <li><strong>Paste a magnet link</strong> or drop a .torrent file to begin.</li>
        </ol>
      </div>
    </div>
  </section>

  <section class="cta-band">
    <h2 class="home-sec-title">Ready when you are.</h2>
    <div class="hero-cta"><a class="btn primary lg" href="/workstation">Open Workstation</a><a class="btn lg" href="/upload">Create a torrent</a></div>
  </section>
</div>"""
    return page_shell("", "home", body, HOME_JS, settings=s, token=token, surface_app=False)
