# kyoko/ui_mobile_shell.py — Persistent Android Mobile ViewPager Shell (/m).
# Keeps all 4 top-level pages alive in a single GPU-composited horizontal pager with
# a persistent Claude-style bottom bar (gliding pill + subtle squircle morph, zero
# white flicker, 1:1 live horizontal swipe, and zero link-preview on long press).
# Desktop and Web never visit /m and remain strictly untouched.

import json
from kyoko.ui_icons import icon
from kyoko.ui_tokens import NAV_ITEMS


def render_mobile_shell(settings=None):
    st = settings or {}
    theme = str(st.get("theme", "system") or "system").strip().lower()
    if theme not in ("dark", "light", "system"):
        theme = "system"
    resolved = "light" if theme == "light" else "dark"

    tabs_html = []
    for idx, (k, href, lbl, ico, _kbd) in enumerate(NAV_ITEMS):
        dock_ico = "upload-nav" if k == "upload" else ico
        fill = dock_ico + "-filled"
        act = " active" if idx == 0 else ""
        sel = "true" if idx == 0 else "false"
        tabs_html.append(
            f'<button type="button" class="md-btn{act}" data-idx="{idx}" data-route="{href}" '
            f'aria-label="{lbl}" aria-selected="{sel}">'
            f'<span class="md-ico">'
            f'<span class="ico-line">{icon(dock_ico, 22)}</span>'
            f'<span class="ico-fill">{icon(fill, 22)}</span>'
            f'</span></button>'
        )

    init_theme = (
        "(function(){var t=%s,r=t;if(t==='system'&&window.matchMedia){"
        "r=matchMedia('(prefers-color-scheme: light)').matches?'light':'dark';}"
        "var d=document.documentElement;d.setAttribute('data-theme',r);"
        "d.classList.toggle('dark',r==='dark');d.classList.toggle('light',r==='light');"
        "})();" % json.dumps(theme)
    )

    return f"""<!doctype html>
<html lang="en" data-theme="{resolved}" class="{resolved}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>Kyoko</title>
<script>{init_theme}</script>
<style>
*::-webkit-scrollbar {{ display: none !important; width: 0 !important; height: 0 !important; }}
* {{ scrollbar-width: none !important; -ms-overflow-style: none !important; }}
:root {{
  --bg-canvas: #0B0B0B;
  --bg-sheet: #141413;
  --ink-primary: #F2F1EC;
  --ink-muted: #8C8A82;
  --pill-bg: rgba(255, 255, 255, 0.13);
  --pill-press: rgba(255, 255, 255, 0.08);
  --dock-h: 62px;
}}
html.light, html[data-theme="light"] {{
  --bg-canvas: #F5F4F0;
  --bg-sheet: #FFFFFF;
  --ink-primary: #181816;
  --ink-muted: #76746D;
  --pill-bg: rgba(0, 0, 0, 0.08);
  --pill-press: rgba(0, 0, 0, 0.05);
}}
*, *::before, *::after {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
html, body {{
  margin: 0; padding: 0; width: 100%; height: 100%; height: 100dvh;
  overflow: hidden; overscroll-behavior: none; background: var(--bg-canvas);
  user-select: none; -webkit-user-select: none; -webkit-touch-callout: none;
}}
.m-pager {{
  position: fixed; inset: 0; width: 100%; height: 100%; overflow: hidden;
  background: var(--bg-canvas);
}}
.m-track {{
  display: flex; flex-direction: row; width: 400%; height: 100%;
  transform: translate3d(0%, 0, 0);
  transition: transform 280ms cubic-bezier(0.22, 1, 0.36, 1);
}}
.m-track.is-dragging {{ transition: none !important; }}
.m-pane {{
  position: relative; width: 25%; height: 100%; flex: 0 0 25%;
  background: var(--bg-canvas); overflow: hidden;
}}
.m-pane.is-offscreen {{ visibility: hidden; }}
@keyframes mPaneFade {{ from {{ opacity: 0.72; }} to {{ opacity: 1; }} }}
.m-pane.is-jump-in {{ animation: mPaneFade 150ms cubic-bezier(0.22, 1, 0.36, 1); }}
.m-pane iframe {{
  display: block; width: 100%; height: 100%; border: 0;
  background: var(--bg-canvas);
}}
.m-dock {{
  position: fixed; left: 0; right: 0; bottom: 0; z-index: 60;
  height: var(--dock-h); padding: 6px 14px;
  background: var(--bg-sheet);
  transition: opacity 150ms ease, transform 180ms cubic-bezier(0.22, 1, 0.36, 1);
}}
.m-dock.is-hidden {{
  opacity: 0; pointer-events: none; transform: translate3d(0, 10px, 0);
}}
.m-dock-inner {{
  position: relative; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr));
  align-items: center; width: 100%; height: 100%;
}}
.m-pill-slot {{
  position: absolute; top: 0; bottom: 0; left: 0; width: 25%;
  display: grid; place-items: center; pointer-events: none; z-index: 0;
  transform: translate3d(0%, 0, 0);
  transition: transform 280ms cubic-bezier(0.22, 1, 0.36, 1);
}}
.m-pill-slot.is-dragging {{ transition: none !important; }}
.m-pill {{
  width: 52px; height: 40px; border-radius: 20px;
  background: var(--pill-bg);
  transition: border-radius 220ms cubic-bezier(0.22, 1, 0.36, 1),
              transform 220ms cubic-bezier(0.22, 1, 0.36, 1),
              background-color 180ms ease;
}}
.m-pill.is-morph {{
  border-radius: 14px;
  transform: scale(0.93);
}}
.md-btn {{
  position: relative; z-index: 2; appearance: none; -webkit-appearance: none;
  border: 0; background: transparent; padding: 0; margin: 0;
  display: flex; align-items: center; justify-content: center;
  height: 50px; width: 100%; color: var(--ink-muted); cursor: pointer;
  touch-action: manipulation;
  transition: color 180ms cubic-bezier(0.22, 1, 0.36, 1);
}}
.md-ico {{
  display: grid; place-items: center; width: 52px; height: 40px; border-radius: 20px;
  transition: transform 160ms cubic-bezier(0.22, 1, 0.36, 1),
              border-radius 180ms cubic-bezier(0.22, 1, 0.36, 1),
              background-color 140ms ease;
}}
.md-ico svg {{ width: 22px; height: 22px; stroke-width: 1.75; display: block; }}
.md-ico .ico-fill {{ display: none; }}
.md-ico .ico-line {{ display: inline-flex; }}
.md-btn.active {{ color: var(--ink-primary); }}
.md-btn.active .ico-fill {{ display: inline-flex; }}
.md-btn.active .ico-line {{ display: none; }}
.md-btn:not(.active):active .md-ico {{
  transform: scale(0.92);
  border-radius: 14px;
  background: var(--pill-press);
}}
</style>
</head>
<body>
<div class="m-pager" id="mPager">
  <div class="m-track" id="mTrack">
    <div class="m-pane"><iframe id="pane0" src="/workstation?embed=1" data-src="/workstation?embed=1"></iframe></div>
    <div class="m-pane"><iframe id="pane1" data-src="/upload?embed=1"></iframe></div>
    <div class="m-pane"><iframe id="pane2" data-src="/history?embed=1"></iframe></div>
    <div class="m-pane"><iframe id="pane3" data-src="/settings?embed=1"></iframe></div>
  </div>
</div>
<nav class="m-dock" id="mDock" aria-label="Mobile navigation">
  <div class="m-dock-inner">
    <div class="m-pill-slot" id="mPillSlot" aria-hidden="true"><div class="m-pill" id="mPill"></div></div>
    {"".join(tabs_html)}
  </div>
</nav>
<script>
(function () {{
  var ROUTES = ['/workstation', '/upload', '/history', '/settings'];
  var track = document.getElementById('mTrack');
  var dock = document.getElementById('mDock');
  var pillSlot = document.getElementById('mPillSlot');
  var pill = document.getElementById('mPill');
  var btns = Array.prototype.slice.call(dock.querySelectorAll('.md-btn'));
  var frames = [0, 1, 2, 3].map(function (i) {{ return document.getElementById('pane' + i); }});
  var panes = frames.map(function (f) {{ return f ? f.parentNode : null; }});
  var cur = 0, morphTimer = null, hideTimer = null;
  var paneHidden = [false, false, false, false];

  document.addEventListener('contextmenu', function (e) {{ e.preventDefault(); }});

  function syncPaneVisibility(activeIdx, prevIdx) {{
    panes.forEach(function (p, i) {{
      if (!p) return;
      var keep = (i === activeIdx) || (prevIdx != null && i === prevIdx);
      p.classList.toggle('is-offscreen', !keep);
    }});
  }}
  syncPaneVisibility(0, null);

  function ensureLoaded(idx) {{
    var f = frames[idx];
    if (f && !f.getAttribute('src')) {{
      var u = f.getAttribute('data-src');
      if (u) f.setAttribute('src', u);
    }}
  }}

  /* Warm-load sibling panes right after Workstation paints so tab taps are instant */
  window.addEventListener('load', function () {{
    setTimeout(function () {{ ensureLoaded(1); }}, 220);
    setTimeout(function () {{ ensureLoaded(2); }}, 420);
    setTimeout(function () {{ ensureLoaded(3); }}, 620);
  }});

  function triggerPillMorph() {{
    if (!pill) return;
    clearTimeout(morphTimer);
    pill.classList.add('is-morph');
    morphTimer = setTimeout(function () {{ pill.classList.remove('is-morph'); }}, 140);
  }}

  function setTab(idx, animate) {{
    idx = Math.max(0, Math.min(3, idx));
    ensureLoaded(idx);
    var prev = cur;
    var changed = idx !== prev;
    var dist = Math.abs(idx - prev);
    var slideTrack = (animate !== false) && dist === 1;
    cur = idx;
    clearTimeout(hideTimer);
    if (slideTrack) {{
      syncPaneVisibility(idx, prev);
      track.classList.remove('is-dragging');
      hideTimer = setTimeout(function () {{ syncPaneVisibility(cur, null); }}, 300);
    }} else {{
      syncPaneVisibility(idx, null);
      track.classList.add('is-dragging');
      if (changed && animate !== false && panes[idx]) {{
        panes[idx].classList.remove('is-jump-in');
        void panes[idx].offsetWidth;
        panes[idx].classList.add('is-jump-in');
      }}
    }}
    pillSlot.classList.toggle('is-dragging', animate === false);
    track.style.transform = 'translate3d(' + (-idx * 25) + '%, 0, 0)';
    pillSlot.style.transform = 'translate3d(' + (idx * 100) + '%, 0, 0)';
    dock.classList.toggle('is-hidden', !!paneHidden[cur]);
    btns.forEach(function (b, i) {{
      var on = i === idx;
      b.classList.toggle('active', on);
      b.setAttribute('aria-selected', on ? 'true' : 'false');
    }});
    if (changed && animate !== false) triggerPillMorph();
    if (changed) {{
      try {{
        var w = frames[idx] && frames[idx].contentWindow;
        if (w && w.dispatchEvent) w.dispatchEvent(new Event('kyoko-tab-active'));
      }} catch (e) {{}}
    }}
  }}

  function scrollActiveTop() {{
    try {{
      var doc = frames[cur] && frames[cur].contentDocument;
      if (!doc) return;
      var sc = doc.getElementById('mSheetScroll');
      if (sc && sc.scrollTop > 4) sc.scrollTo({{ top: 0, behavior: 'smooth' }});
      else if (frames[cur].contentWindow) frames[cur].contentWindow.scrollTo({{ top: 0, behavior: 'smooth' }});
    }} catch (e) {{}}
  }}

  btns.forEach(function (b, i) {{
    b.addEventListener('click', function () {{
      if (i === cur) {{ scrollActiveTop(); return; }}
      setTab(i, true);
    }});
  }});

  window.__kyShell = {{
    getIndex: function () {{ return cur; }},
    goRoute: function (href) {{
      var path = String(href || '').split('?')[0].split('#')[0];
      var idx = ROUTES.indexOf(path);
      if (idx >= 0) {{
        setTab(idx, true);
        if (String(href).indexOf('new=1') >= 0 && idx === 0) {{
          setTimeout(function () {{
            try {{ var w = frames[0].contentWindow; if (w && w.openAddSheet) w.openAddSheet(); }} catch (e) {{}}
          }}, 260);
        }}
        return true;
      }}
      return false;
    }},
    setDockHidden: function (hide, fromIdx) {{
      var target = (typeof fromIdx === 'number' && fromIdx >= 0 && fromIdx < 4) ? fromIdx : cur;
      paneHidden[target] = !!hide;
      if (target === cur) dock.classList.toggle('is-hidden', !!paneHidden[cur]);
    }},
    syncAppearance: function (theme, font) {{
      var r = theme === 'light' ? 'light' : 'dark';
      var d = document.documentElement;
      d.setAttribute('data-theme', r);
      d.classList.toggle('dark', r === 'dark');
      d.classList.toggle('light', r === 'light');
      frames.forEach(function (f) {{
        try {{
          var fd = f.contentDocument && f.contentDocument.documentElement;
          if (!fd) return;
          fd.setAttribute('data-theme', r);
          fd.classList.toggle('dark', r === 'dark');
          fd.classList.toggle('light', r === 'light');
          if (font) fd.setAttribute('data-font', font);
        }} catch (e) {{}}
      }});
      try {{ if (window.KyokoNative && window.KyokoNative.setTheme) window.KyokoNative.setTheme(r); }} catch (e) {{}}
    }},
    dragStart: function () {{}},
    dragMove: function () {{}},
    dragEnd: function () {{}}
  }};

  window.__kyHandleBack = function () {{
    try {{
      var w = frames[cur] && frames[cur].contentWindow;
      if (w && typeof w.__kyHandleBack === 'function' && w.__kyHandleBack()) return true;
    }} catch (e) {{}}
    if (cur !== 0) {{ setTab(0, true); return true; }}
    return false;
  }};
}})();
</script>
</body>
</html>"""
