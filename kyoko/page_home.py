# kyoko/page_home.py — Editorial Anthropic + Claude Explore homepage for KYOKO.
# Uses page_shell(..., surface_app=False) so homepage nav & dark multi-column footer render cleanly.

import html as html_lib

from kyoko.ui_icons import icon
from kyoko.ui_tokens import page_shell

HOME_CSS = """<style>
.hm-wrap { max-width: 1080px; margin: 0 auto; padding: 0 24px 72px; }
@media (max-width: 640px) { .hm-wrap { padding: 0 16px 56px; } }
.hm-hero-ed {
  max-width: 960px; margin: 0 auto; padding: 84px 0 60px; text-align: center;
}
@media (max-width: 640px) { .hm-hero-ed { padding: 52px 0 40px; } }
.hm-h1-ed {
  font-size: clamp(2.15rem, 4.5vw, 3.45rem); line-height: 1.1; letter-spacing: -0.025em;
  color: var(--ink-primary, var(--fg)); font-weight: 400; margin: 0 auto 20px; max-width: 19ch;
}
.hm-h1-brand { font-family: var(--font-sans); font-weight: 600; letter-spacing: -0.03em; }
.hm-h1-serif { font-family: var(--font-serif); font-weight: 400; font-style: italic; }
.hm-sub-ed {
  font-size: 16.5px; line-height: 1.58; color: var(--ink-secondary, var(--fg-2));
  max-width: 560px; margin: 0 auto 30px;
}
.hm-actions {
  display: inline-flex; align-items: center; justify-content: center; gap: 12px; flex-wrap: wrap;
}
.hm-pill-primary, .hm-pill-ghost {
  display: inline-flex; align-items: center; justify-content: center; gap: 8px;
  height: 42px; padding: 0 22px; border-radius: var(--rad-pill, var(--radius-full, 9999px));
  font-size: 14px; font-weight: 500; text-decoration: none;
  transition: background-color 150ms ease, border-color 150ms ease, color 150ms ease, opacity 150ms ease;
}
.hm-pill-primary {
  background: var(--btn-primary-bg, #faf9f5); color: var(--btn-primary-ink, var(--btn-primary-fg, #141413));
  border: 1px solid transparent;
}
.hm-pill-primary:hover { background: var(--btn-primary-hover, #e6e4dc); }
.hm-pill-ghost {
  background: transparent; color: var(--ink-primary, var(--fg));
  border: 1px solid var(--border-subtle, rgba(255, 255, 255, 0.14));
}
.hm-pill-ghost:hover {
  background: var(--bg-surface-2, var(--hover)); border-color: var(--border-strong, var(--border-medium));
}
.hm-bento {
  display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 20px;
  max-width: 1020px; margin: 12px auto 0;
}
@media (max-width: 820px) { .hm-bento { grid-template-columns: 1fr; gap: 14px; } }
.hm-card {
  background: var(--bg-surface, var(--bg-surface-0));
  border: 1px solid var(--border-hairline, var(--border-subtle));
  border-radius: var(--rad-xl, var(--radius-xl, 16px));
  padding: 28px; display: flex; flex-direction: column; gap: 12px;
  transition: border-color 160ms ease, background-color 160ms ease;
}
.hm-card:hover { border-color: var(--border-strong, var(--border-medium)); }
.hm-card-ico {
  width: 34px; height: 34px; border-radius: var(--rad-md, 8px);
  display: inline-flex; align-items: center; justify-content: center;
  background: var(--bg-surface-2, var(--bg-surface-1));
  border: 1px solid var(--border-hairline, var(--border-subtle));
  color: var(--ink-secondary, var(--fg-2));
}
.hm-card h2 {
  font-family: var(--font-serif); font-size: 20px; font-weight: 500;
  letter-spacing: -0.015em; color: var(--ink-primary, var(--fg)); margin: 2px 0 0;
}
.hm-card p {
  font-size: 14px; line-height: 1.6; color: var(--ink-secondary, var(--fg-2)); margin: 0;
}
.hm-strip {
  max-width: 1020px; margin: 48px auto 0; padding-top: 22px;
  border-top: 1px solid var(--border-hairline, var(--border-subtle));
  display: flex; align-items: center; justify-content: space-between; gap: 16px; flex-wrap: wrap;
}
.hm-status {
  display: inline-flex; align-items: center; gap: 9px;
  font-family: var(--font-mono); font-size: 12.5px; color: var(--ink-secondary, var(--fg-2));
  font-variant-numeric: tabular-nums;
}
.hm-dot {
  width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0;
  background: var(--status-ok, var(--ok, #5cb88a));
  transition: background-color 180ms ease;
}
.hm-dot[data-state="warn"] { background: var(--status-warn, var(--warn, #e0a653)); }
.hm-links {
  display: inline-flex; align-items: center; gap: 20px; flex-wrap: wrap;
  font-size: 13.5px; color: var(--ink-secondary, var(--fg-2));
}
.hm-links a { text-decoration: none; transition: color 140ms ease; }
.hm-links a:hover { color: var(--ink-primary, var(--fg)); }
</style>"""

HOME_JS = r"""
(function () {
  var dot = document.getElementById('hmStatusDot');
  var txt = document.getElementById('hmStatusText');
  if (!dot || !txt || typeof api !== 'function') return;
  var base = txt.getAttribute('data-base') || 'Local Hub';
  var fails = 0;
  async function poll() {
    var r = await api('poll', {});
    if (!r || !Array.isArray(r.jobs)) {
      fails++;
      if (fails >= 2) {
        dot.setAttribute('data-state', 'warn');
        txt.textContent = base + ' · Offline (WebRTC fallback ready)';
      }
      return;
    }
    fails = 0;
    dot.setAttribute('data-state', 'ok');
    var active = Number(r.active_cnt || 0);
    var rate = (Number(r.agg_dl || 0) > 0 && typeof fmtRate === 'function')
      ? ' · ' + fmtRate(r.agg_dl) : '';
    txt.textContent = base + ' · ' + active + ' active' + rate;
  }
  poll();
  setInterval(poll, 4000);
})();
"""


def render_home_page(manager, port, token):
    s = dict(manager.settings)
    mode = str(s.get("torrent_engine_mode", "auto")).lower()
    mode_label = {
        "auto": "Auto",
        "normal": "Normal",
        "webtorrent": "WebRTC",
        "both": "Normal + WebRTC",
    }.get(mode, "Auto")
    status_base = f"127.0.0.1:{int(port)} · {mode_label}"

    cards = [
        (
            "cpu",
            "Parallel Local Engine",
            "Loopback-bound aria2c orchestration with real-time telemetry, selective file downloads, and predictable queue control.",
        ),
        (
            "globe",
            "Browser Extension &amp; WebRTC",
            "Seamless magnet interception from any tab with automatic offline browser fallback whenever your local daemon is paused.",
        ),
        (
            "shield-check",
            "Zero Telemetry, Local Control",
            "Token-authenticated localhost API, SHA-512 safety verification, and open-source transparency with zero cloud accounts.",
        ),
    ]
    bento_html = "".join(
        f'<article class="hm-card">'
        f'<span class="hm-card-ico">{icon(ico, 18)}</span>'
        f'<h2>{title}</h2>'
        f'<p>{desc}</p>'
        f'</article>'
        for ico, title, desc in cards
    )

    body = f"""
<div class="hm-wrap">
  <section class="hm-hero-ed" aria-labelledby="hmTitle">
    <h1 class="hm-h1-ed" id="hmTitle">
      <span class="hm-h1-brand">KYOKO</span>
      <span class="hm-h1-serif"> &mdash; A quiet, local-first BitTorrent workspace.</span>
    </h1>
    <p class="hm-sub-ed">Manage native aria2c transfers, create torrents, and bridge seamlessly to browser WebRTC from one calm, private interface on your own machine.</p>
    <div class="hm-actions">
      <a class="hm-pill-primary" href="/dashboard">Launch Hub</a>
      <a class="hm-pill-ghost" href="/help">Read documentation</a>
    </div>
  </section>

  <section class="hm-bento" aria-label="Core capabilities">
    {bento_html}
  </section>

  <section class="hm-strip" aria-label="Local hub status and quick links">
    <div class="hm-status">
      <span class="hm-dot" id="hmStatusDot" data-state="ok" aria-hidden="true"></span>
      <span id="hmStatusText" data-base="{html_lib.escape(status_base)}">{html_lib.escape(status_base)} · Ready</span>
    </div>
    <nav class="hm-links" aria-label="Workspace quick links">
      <a href="/dashboard">Transfer Hub</a>
      <a href="/upload">Upload</a>
      <a href="/history">Library</a>
      <a href="/settings">Settings</a>
      <a href="/security">Security</a>
    </nav>
  </section>
</div>"""

    return page_shell(
        "Home",
        "home",
        body,
        HOME_JS,
        settings=s,
        token=token,
        surface_app=False,
        head_extra=HOME_CSS,
    )
