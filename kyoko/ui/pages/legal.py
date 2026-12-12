"""Legal (Privacy Policy, Terms of Service) and 404 page renderers."""

import html as _html
from kyoko.ui.components import render_shell as _shell
from kyoko.ui.icons import icon

def _render_legal_doc(kind, title, lede, tint, facts, sections, other, default_theme="system"):
    facts_html = "".join(
        f'<div class="legal-fact"><div class="legal-fact-k">{_html.escape(k)}</div><div class="legal-fact-v">{_html.escape(v)}</div></div>'
        for k, v in facts
    )
    toc_html = "".join(
        f'<a href="#{_html.escape(sec_id)}">{_html.escape(sec_title)}</a>'
        for sec_id, sec_title, _ in sections
    )
    secs_html = "".join(
        f'<section class="legal-sec" id="{_html.escape(sec_id)}"><h2>{_html.escape(sec_title)}</h2>{sec_body}</section>'
        for sec_id, sec_title, sec_body in sections
    )
    other_href, other_lbl = other

    body = f"""
<section class="docs-hero-split">
  <div class="docs-eyebrow">{icon("shield_check" if kind == "privacy" else "file_text", "ico-sm")}<span>Legal</span></div>
  <h1 class="docs-title">{_html.escape(title)}</h1>
  <p class="docs-lede">{_html.escape(lede)}</p>
  <div class="legal-facts">{facts_html}</div>
</section>

<div class="docs-layout">
  <nav class="docs-toc" aria-label="On this page">
    <div class="docs-toc-label">On this page</div>
    {toc_html}
    <div style="margin-top:12px;padding-top:12px;border-top:1px solid var(--border-subtle)">
      <a href="{_html.escape(other_href)}">{_html.escape(other_lbl)} &rarr;</a>
    </div>
  </nav>
  <div>{secs_html}</div>
</div>
"""
    return _shell(title, kind, body, "", default_theme=default_theme, page_cls="wide", surface_app=False)


def render_privacy_page(default_theme="system"):
    return _render_legal_doc(
        kind="privacy",
        title="Privacy Policy",
        lede="KYOKO is self-hosted software that runs locally on your own hardware. No telemetry, analytics, or personal data ever leaves your machine to KYOKO.",
        tint="cactus",
        facts=[
            ("Data Storage", "100% local disk"),
            ("Telemetry", "Zero tracking or analytics"),
            ("Session Cookie", "HttpOnly · SameSite=Strict"),
        ],
        sections=[
            ("local-only", "Local-First Architecture", "<p>All configuration files, transfer queues, upload metadata, and history records are stored exclusively inside your local KYOKO data directory. KYOKO does not operate a cloud backend or collect usage metrics.</p>"),
            ("network", "Peer-to-Peer Network Activity", "<p>When you download or seed torrents, the BitTorrent protocol connects directly to trackers and peers across the internet. Your IP address is visible to peers in the swarm unless you configure a VPN, SOCKS5 proxy, or Tor in Settings.</p>"),
            ("cookies", "Cookies & Local Storage", "<p>KYOKO uses one strictly necessary <code>kyoko_session</code> cookie (<code>HttpOnly; SameSite=Strict</code>) to authenticate local API requests, plus browser <code>localStorage</code> for theme, density, and custom keyboard shortcuts.</p>"),
            ("control", "Data Deletion & Panic Wipe", "<p>You can clear individual history items, prune date ranges, reset settings, or trigger a Panic Wipe at any time from History or Settings.</p>"),
        ],
        other=("/terms", "Terms of Service"),
        default_theme=default_theme,
    )


def render_terms_page(default_theme="system"):
    return _render_legal_doc(
        kind="terms",
        title="Terms of Service",
        lede="Guidelines for using KYOKO responsibly on your own hardware and networks.",
        tint="clay",
        facts=[
            ("Software Model", "Self-hosted local client"),
            ("Responsibility", "User-controlled transfers"),
            ("Warranty", "Provided as-is"),
        ],
        sections=[
            ("lawful-use", "Lawful Use", "<p>You are solely responsible for the magnet links, .torrent files, RSS feeds, and custom search endpoints you choose to use with KYOKO. Only download and share content you have the legal right to access and distribute.</p>"),
            ("security", "Security & Local Access", "<p>KYOKO binds to <code>127.0.0.1</code> by default. If you enable LAN access in Settings, you are responsible for configuring trusted IP allowlists and protecting your network.</p>"),
            ("third-party", "Third-Party Indexes & Trackers", "<p>Search results from public indexes or custom URLs are provided by independent third-party services. KYOKO does not host, moderate, or guarantee the safety of external torrent metadata.</p>"),
            ("warranty", "Disclaimer of Warranty", "<p>This software is provided as-is without warranties of any kind. Always verify downloaded files and maintain backups of important data.</p>"),
        ],
        other=("/privacy", "Privacy Policy"),
        default_theme=default_theme,
    )


def render_not_found_page(bad_path="", default_theme="system"):
    safe_path = _html.escape(str(bad_path or "/"))
    body = f"""
<div style="text-align:center;padding:72px 16px;max-width:480px;margin:0 auto">
  <div class="empty-icon" style="width:48px;height:48px;margin-bottom:16px">{icon("alert", "ico-lg")}</div>
  <h1 class="page-title">Page not found</h1>
  <p class="page-sub" style="margin:10px auto 22px">The path <code class="mono">{safe_path}</code> does not exist on this KYOKO instance.</p>
  <div class="cluster" style="justify-content:center">
    <a class="btn primary" href="/hub">Go to Hub</a>
    <a class="btn" href="/">Back to Home</a>
  </div>
</div>
"""
    return _shell("Not Found", "", body, "", default_theme=default_theme, page_cls="narrow", surface_app=False)

