from app.core.config import fmt_bytes, fmt_eta

C_ACCENT = "#d97757"
C_BORDER = "bright_black"
C_MUTED = "bright_black"
C_OK = "green"
C_WARN = "yellow"
C_ERR = "red"

FILTER_TABS = [
    ("all", "1", "All"),
    ("active", "2", "Active"),
    ("paused", "3", "Paused"),
    ("done", "4", "Completed"),
    ("error", "5", "Errors"),
]

def unicode_sparkline(samples, width=16):
    blocks = "▁▂▃▄▅▆▇█"
    if not samples:
        return "▁" * width
    tail = list(samples)[-width:]
    peak = max(tail) or 1
    out = "".join(blocks[min(7, int((v / peak) * 7))] for v in tail)
    return out.rjust(width, "▁")

def progress_bar_str(pct, width=12):
    filled = int(round((max(0.0, min(100.0, pct)) / 100.0) * width))
    return "━" * filled + "─" * (width - filled)

def filter_jobs(jobs, tab):
    if tab == "all":
        return list(jobs)
    if tab == "active":
        return [j for j in jobs if j.get("status", "queued") in ("downloading", "resolving", "queued", "syncing_drive", "packaging")]
    if tab == "paused":
        return [j for j in jobs if j.get("status", "queued") == "paused"]
    if tab == "done":
        return [j for j in jobs if j.get("status", "queued") == "complete"]
    if tab == "error":
        return [j for j in jobs if j.get("status", "queued") == "error"]
    return list(jobs)

def _stat_card(label, value, sub, accent="bold", extra=None):
    from rich.panel import Panel
    from rich.text import Text
    from rich import box
    parts = [(label, "dim"), ("\n", ""), (value, accent)]
    if extra:
        parts.extend([("  ", ""), (extra, C_ACCENT)])
    parts.extend([("\n", ""), (sub, "dim")])
    return Panel(Text.assemble(*parts), box=box.ROUNDED, border_style=C_BORDER, padding=(0, 1), expand=True)

def _queue_title(all_jobs, tab, shown_count, selected_idx):
    counts = {k: len(filter_jobs(all_jobs, k)) for k, _, _ in FILTER_TABS}
    pills = []
    for key, num, label in FILTER_TABS:
        cnt = counts[key]
        if key == tab:
            pills.append(f"[bold {C_ACCENT}][{num} {label} {cnt}][/bold {C_ACCENT}]")
        else:
            pills.append(f"[dim]{num} {label} {cnt}[/dim]")
    pos = f" · {selected_idx + 1}/{shown_count}" if shown_count else ""
    return "  ".join(pills) + f"[dim]{pos}[/dim]"

def _fmt_result_size(item):
    if item.get("size_label"):
        return str(item["size_label"])
    sz = int(item.get("size") or 0)
    return fmt_bytes(sz) if sz > 0 else "--"

def build_tui_layout(st, *, selected_idx=0, active_tab="all", show_inspector=False,
                     cmd_notice="", web_url=None, api_port=None, width=100, search_state=None):
    """Build the adaptive Rich Layout for the KYOKO terminal workspace."""
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.text import Text
    from rich.align import Align
    from rich.markup import escape as rich_escape
    from rich import box

    all_jobs = st["jobs"]
    jobs = filter_jobs(all_jobs, active_tab)
    selected_idx = max(0, min(selected_idx, len(jobs) - 1)) if jobs else 0
    narrow = width < 96
    in_search = bool(search_state and search_state.get("open"))

    layout = Layout()
    sections = [
        Layout(name="header", size=4),
        Layout(name="telemetry", size=5),
        Layout(name="queue", ratio=1),
    ]
    if not in_search and show_inspector and jobs:
        sections.append(Layout(name="inspector", size=8))
    sections.append(Layout(name="footer", size=4))
    layout.split_column(*sections)

    h_grid = Table.grid(expand=True, padding=(0, 2))
    h_grid.add_column(ratio=2)
    h_grid.add_column(justify="right", ratio=1)

    alt_on = bool(st.get("alt_speed_enabled"))
    mode = str((st.get("settings") or {}).get("torrent_engine_mode", "auto")).lower()
    mode_lbl = {"auto": "Auto", "normal": "Normal", "webtorrent": "WebRTC", "both": "Normal + WebRTC"}.get(mode, "Auto")
    speed_str = "Alt-Speed ON" if alt_on else ("Unlimited" if st.get("speed_limit", "0") == "0" else f"Cap {st.get('speed_limit', '0')}/s")
    hub_str = web_url or (f"http://127.0.0.1:{api_port}/dashboard" if api_port else "Terminal mode")

    brand_col = Text.assemble(
        ("KYOKO", f"bold {C_ACCENT}"),
        ("  ·  ", "dim"),
        (f"Engine: {mode_lbl}", "bold"),
        ("\n", ""),
        (f"{hub_str}  ", C_ACCENT),
        (f"({st.get('work_dir', '~')})", "dim"),
    )
    right_col = Text.assemble(
        (f"Free {fmt_bytes(st.get('vm_free', 0))}\n", "bold"),
        (f"{st.get('max_parallel', 4)} slots · {speed_str} · {st.get('tracker_count', 0)} trackers", C_WARN if alt_on else "dim"),
    )
    h_grid.add_row(brand_col, right_col)
    layout["header"].update(Panel(h_grid, box=box.ROUNDED, border_style=C_BORDER, padding=(0, 1)))

    t_grid = Table.grid(expand=True, padding=(0, 1))
    t_grid.add_column(ratio=1.3 if not narrow else 1)
    t_grid.add_column(ratio=1)
    t_grid.add_column(ratio=1)
    t_grid.add_column(ratio=1)

    spark = unicode_sparkline(st.get("sparkline", []), width=10 if narrow else 14)
    t_grid.add_row(
        _stat_card("Download", f"{fmt_bytes(st.get('agg_dl', 0))}/s", f"Peak {fmt_bytes(st.get('peak_dl', 0))}/s", f"bold {C_ACCENT}", extra=spark),
        _stat_card("Upload", f"{fmt_bytes(st.get('agg_ul', 0))}/s", "Alt-Speed" if alt_on else "No limit", "bold"),
        _stat_card("Queue", f"{st.get('active_cnt', 0)} active", f"{st.get('done_cnt', 0)} ready · {st.get('queued_cnt', 0)} queued", f"bold {C_OK}" if st.get("done_cnt", 0) else "bold"),
        _stat_card("Session", fmt_bytes(st.get('session_bytes', 0)), f"Disk {fmt_bytes(st.get('storage_used', 0))}", "bold"),
    )
    layout["telemetry"].update(t_grid)

    if in_search:
        s_items = search_state.get("items") or []
        s_idx = max(0, min(int(search_state.get("idx", 0)), len(s_items) - 1)) if s_items else 0
        search_state["idx"] = s_idx
        sq = rich_escape(str(search_state.get("query") or ""))
        pg = int(search_state.get("page") or 1)
        tot_pg = max(1, int(search_state.get("total_pages") or 1))
        has_more = bool(search_state.get("has_more"))
        tot_cnt = int(search_state.get("total") or len(s_items))
        more_tag = " · [bold]more available (press n)[/bold]" if has_more and s_items else ""
        s_title = f"[bold {C_ACCENT}]Search[/bold {C_ACCENT}] \"{sq}\" · {tot_cnt} result{'s' if tot_cnt != 1 else ''} · Page {pg}/{tot_pg}{more_tag}"
        if search_state.get("error"):
            err_msg = Align.center(
                Text.assemble(
                    ("Search error\n", f"bold {C_ERR}"),
                    (str(search_state["error"]) + "\n", "dim"),
                    ("Press ", "dim"), ("f", f"bold {C_ACCENT}"), (" to search again or ", "dim"), ("esc", f"bold {C_ACCENT}"), (" to return", "dim"),
                ),
                vertical="middle",
            )
            layout["queue"].update(Panel(err_msg, title=s_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER))
        elif not s_items:
            empty_s = Align.center(
                Text.assemble(
                    ("No results found\n", "bold"),
                    ("Press ", "dim"), ("f", f"bold {C_ACCENT}"), (" for another query or ", "dim"), ("esc", f"bold {C_ACCENT}"), (" to return to queue", "dim"),
                ),
                vertical="middle",
            )
            layout["queue"].update(Panel(empty_s, title=s_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER))
        else:
            s_table = Table(expand=True, box=box.SIMPLE, header_style="bold dim", border_style=C_BORDER, pad_edge=False)
            s_table.add_column("", width=2, no_wrap=True)
            s_table.add_column("#", style="dim", width=3, justify="right", no_wrap=True)
            s_table.add_column("Torrent", ratio=4, overflow="ellipsis", no_wrap=True)
            s_table.add_column("Size", width=10, justify="right", no_wrap=True)
            s_table.add_column("Seeds", width=7, justify="right", no_wrap=True)
            if not narrow:
                s_table.add_column("Source", style="dim", width=14, overflow="ellipsis", no_wrap=True)
            w_start = max(0, s_idx - 10)
            for i in range(w_start, len(s_items)):
                it = s_items[i]
                is_sel = i == s_idx
                pointer = f"[bold {C_ACCENT}]❯[/bold {C_ACCENT}]" if is_sel else " "
                seeds = int(it.get("seeders") or 0)
                seed_style = C_OK if seeds >= 10 else (C_WARN if seeds > 0 else "dim")
                row = [
                    pointer,
                    str(i + 1),
                    rich_escape(str(it.get("name") or "Untitled")),
                    rich_escape(_fmt_result_size(it)),
                    f"[{seed_style}]{seeds}[/{seed_style}]",
                ]
                if not narrow:
                    row.append(rich_escape(str(it.get("source") or "Web")))
                s_table.add_row(*row, style="bold" if is_sel else "")
            layout["queue"].update(Panel(s_table, title=s_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER))

        keys_row = Text.assemble(
            ("↑↓", f"bold {C_ACCENT}"), (" select  ", "dim"),
            ("a/Enter", f"bold {C_ACCENT}"), (" add  ", "dim"),
            ("y", f"bold {C_ACCENT}"), (" copy magnet  ", "dim"),
            ("n", f"bold {C_ACCENT}"), (" more/next  ", "dim"),
            ("b", f"bold {C_ACCENT}"), (" prev  ", "dim"),
            ("f", f"bold {C_ACCENT}"), (" new search  ", "dim"),
            ("esc", f"bold {C_ACCENT}"), (" back\n", "dim"),
            ("❯ ", f"bold {C_ACCENT}"),
            (cmd_notice or "Select a torrent and press a/Enter to add to queue.", ""),
        )
        layout["footer"].update(Panel(keys_row, box=box.ROUNDED, border_style=C_BORDER, padding=(0, 1)))
        return layout, selected_idx

    q_title = _queue_title(all_jobs, active_tab, len(jobs), selected_idx)
    if not jobs:
        empty_label = "Queue is empty" if not all_jobs else f"No {active_tab} transfers"
        empty_msg = Align.center(
            Text.assemble(
                (empty_label + "\n", "bold"),
                ("Press ", "dim"), ("a", f"bold {C_ACCENT}"),
                (" to add, ", "dim"), ("f", f"bold {C_ACCENT}"),
                (" to search, ", "dim"), ("/", f"bold {C_ACCENT}"),
                (" for commands, or ", "dim"), ("w", f"bold {C_ACCENT}"),
                (" to open Web Hub", "dim"),
            ),
            vertical="middle",
        )
        layout["queue"].update(Panel(empty_msg, title=q_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER))
    else:
        q_table = Table(expand=True, box=box.SIMPLE, header_style="bold dim", border_style=C_BORDER, pad_edge=False)
        q_table.add_column("", width=2, no_wrap=True)
        q_table.add_column("ID", style="dim", width=8, no_wrap=True)
        q_table.add_column("Transfer", ratio=3, overflow="ellipsis", no_wrap=True)
        if not narrow:
            q_table.add_column("Cat", style="dim", width=9, no_wrap=True)
        q_table.add_column("Status", width=10, no_wrap=True)
        q_table.add_column("Progress", width=19 if narrow else 21, no_wrap=True)
        q_table.add_column("Down", width=10, justify="right", no_wrap=True)
        if not narrow:
            q_table.add_column("Peers", width=7, justify="right", no_wrap=True)
        q_table.add_column("ETA", width=7, justify="right", no_wrap=True)

        status_styles = {
            "resolving": ("Metadata", "dim"),
            "downloading": ("Active", f"bold {C_ACCENT}"),
            "queued": ("Queued", "dim"),
            "paused": ("Paused", C_WARN),
            "packaging": ("Zipping", C_OK),
            "syncing_drive": ("Drive", C_OK),
            "complete": ("Done", f"bold {C_OK}"),
            "error": ("Error", f"bold {C_ERR}"),
        }

        window_start = max(0, selected_idx - 10)
        for idx in range(window_start, len(jobs)):
            j = jobs[idx]
            is_sel = idx == selected_idx
            pointer = f"[bold {C_ACCENT}]❯[/bold {C_ACCENT}]" if is_sel else " "
            row_style = "bold" if is_sel else ""
            label, style = status_styles.get(j.get("status", "queued"), (rich_escape(str(j.get("status", "queued"))), ""))
            bar_color = C_OK if j.get("status", "queued") == "complete" else (C_ERR if j.get("status", "queued") == "error" else (C_WARN if j.get("status", "queued") == "paused" else C_ACCENT))
            bar = f"[{bar_color}]{progress_bar_str(j['pct'], 10 if narrow else 12)}[/{bar_color}] {j['pct']:5.1f}%"
            row = [pointer, rich_escape(str(j.get("id", ""))), rich_escape(str(j.get("name", "Untitled")))]
            if not narrow:
                row.append(rich_escape(str(j.get("category", "Default"))))
            row.extend([f"[{style}]{label}[/{style}]", bar, f"{fmt_bytes(j['dl_speed'])}/s"])
            if not narrow:
                row.append(f"{j['peers']}({j['seeders']})")
            row.append(fmt_eta(j.get("eta")))
            q_table.add_row(*row, style=row_style)
        layout["queue"].update(Panel(q_table, title=q_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER))

    if show_inspector and jobs:
        sj = jobs[selected_idx]
        files = sj.get("files") or []
        file_preview = ", ".join(str(f["rel"]) for f in files[:3])
        if len(files) > 3:
            file_preview += f" (+{len(files) - 3} more)"
        ih = sj.get("info_hash") or "--"
        insp_text = Text.assemble(
            ("Name     ", "dim"), (f"{sj['name']}\n", "bold"),
            ("Infohash ", "dim"), (f"{ih}\n", C_ACCENT),
            ("Details  ", "dim"), (f"{sj.get('category', 'Default')} · {fmt_bytes(sj.get('done_bytes', 0))} / {fmt_bytes(sj.get('total_bytes', 0))} · Ratio {sj.get('ratio', 0):.2f}\n", ""),
            ("Note     ", "dim"), (f"{sj.get('note') or sj['status']}\n", "dim"),
            ("Files    ", "dim"), (file_preview or "Press w to inspect/select individual files in Hub", "dim"),
        )
        layout["inspector"].update(
            Panel(insp_text, title=f"[{C_ACCENT}]Inspector · {rich_escape(str(sj['id']))}[/{C_ACCENT}]", title_align="left", box=box.ROUNDED, border_style=C_BORDER)
        )

    keys_row = Text.assemble(
        ("a", f"bold {C_ACCENT}"), (" add  ", "dim"),
        ("f", f"bold {C_ACCENT}"), (" search  ", "dim"),
        ("p", f"bold {C_ACCENT}"), (" pause  ", "dim"),
        ("i", f"bold {C_ACCENT}"), (" inspect  ", "dim"),
        ("y", f"bold {C_ACCENT}"), (" copy  ", "dim"),
        ("1-5", f"bold {C_ACCENT}"), (" filter  ", "dim"),
        ("t", f"bold {C_ACCENT}"), (" alt  ", "dim"),
        ("d", f"bold {C_ACCENT}"), (" remove  ", "dim"),
        ("w", f"bold {C_ACCENT}"), (" hub  ", "dim"),
        ("/", f"bold {C_ACCENT}"), (" cmd  ", "dim"),
        ("q", f"bold {C_ACCENT}"), (" quit\n", "dim"),
        ("❯ ", f"bold {C_ACCENT}"),
        (cmd_notice or "Ready.", ""),
    )
    layout["footer"].update(Panel(keys_row, box=box.ROUNDED, border_style=C_BORDER, padding=(0, 1)))
    return layout, selected_idx

import os
import sys
import time
import shutil
import platform
import subprocess
import webbrowser

from app.core.config import CONFIG, fmt_bytes, ensure_rich_installed

_CLI_BROWSERS = frozenset({"w3m", "lynx", "links", "links2", "elinks", "browsh"})


def _friendly_search_error(exc):
    msg = str(exc or "").strip()
    low = msg.lower()
    if any(k in low for k in ("timed out", "timeout")):
        return "Search timed out — please try again."
    if any(k in low for k in ("getaddrinfo", "name or service", "nodename", "temporary failure", "network is unreachable", "urlopen error", "connection refused", "dns")):
        return "No internet connection — cannot search right now."
    return msg or "Search unavailable right now."


def _new_search_state():
    return {
        "open": False,
        "query": "",
        "items": [],
        "page": 1,
        "total": 0,
        "total_pages": 1,
        "has_more": False,
        "idx": 0,
        "pages": {},
        "error": "",
    }


def _execute_terminal_search(manager, search_state, query=None, page=1, page_size=12, source="all", sort_by="seeders", seeders_mode="auto", min_seeders=0, max_seeders=0):
    q = str(query if query is not None else search_state.get("query") or "").strip()
    if not q:
        search_state["error"] = "Enter a search query."
        return False, "Enter a search query."

    src = str(source or search_state.get("source") or "all").strip().lower() or "all"
    srt = str(sort_by or search_state.get("sort_by") or "seeders").strip().lower() or "seeders"
    s_mode = str(seeders_mode or search_state.get("seeders_mode") or "auto").strip().lower()
    if s_mode not in ("auto", "min", "max"):
        s_mode = "auto"
    min_s = max(0, int(min_seeders if min_seeders is not None else (search_state.get("min_seeders") or 0)))
    max_s = max(0, int(max_seeders if max_seeders is not None else (search_state.get("max_seeders") or 0)))
    if (
        q != search_state.get("query")
        or src != search_state.get("source", "all")
        or srt != search_state.get("sort_by", "seeders")
        or s_mode != search_state.get("seeders_mode", "auto")
        or min_s != search_state.get("min_seeders", 0)
        or max_s != search_state.get("max_seeders", 0)
    ):
        search_state["pages"] = {}
        search_state["query"] = q
        search_state["source"] = src
        search_state["sort_by"] = srt
        search_state["seeders_mode"] = s_mode
        search_state["min_seeders"] = min_s
        search_state["max_seeders"] = max_s

    cached = search_state["pages"].get(page)
    if cached is not None:
        search_state["open"] = True
        search_state["items"] = cached["items"]
        search_state["page"] = page
        search_state["total"] = cached["total"]
        search_state["total_pages"] = cached["total_pages"]
        search_state["has_more"] = cached["has_more"]
        search_state["idx"] = 0
        search_state["error"] = ""
        return True, f"Showing page {page} for '{q}'."

    try:
        if q.lower().startswith(("http://", "https://")):
            res = manager.search_custom_url(q)
        else:
            res = manager.search_torrents_paged(
                q,
                source=src,
                sort_by=srt,
                page=page,
                page_size=page_size,
                seeders_mode=s_mode,
                min_seeders=min_s,
                max_seeders=max_s,
            )
    except Exception as exc:
        err = _friendly_search_error(exc)
        search_state["open"] = True
        search_state["error"] = err
        search_state["items"] = []
        search_state["has_more"] = False
        return False, err

    if not res or not res.get("ok"):
        err = _friendly_search_error((res or {}).get("error") or "Search unavailable right now.")
        search_state["open"] = True
        search_state["error"] = err
        search_state["items"] = []
        search_state["has_more"] = False
        return False, err

    items = list(res.get("results") or [])
    total = int(res.get("total") or len(items))
    tot_pages = max(1, int(res.get("total_pages") or res.get("loaded_pages") or 1))
    has_more = bool((res.get("has_more") or res.get("more_available")) and items)

    search_state["open"] = True
    search_state["items"] = items
    search_state["page"] = int(res.get("page") or page)
    search_state["total"] = total
    search_state["total_pages"] = tot_pages
    search_state["has_more"] = has_more
    search_state["idx"] = 0
    search_state["error"] = ""
    search_state["pages"][search_state["page"]] = {
        "items": items,
        "total": total,
        "total_pages": tot_pages,
        "has_more": has_more,
    }
    if not items:
        return True, f"No results for '{q}'."
    more_hint = " · press n for more" if has_more else ""
    return True, f"{total} result(s) for '{q}' (page {search_state['page']}/{tot_pages}{more_hint})."


def _print_plain_search_results(search_state):
    items = search_state.get("items") or []
    q = search_state.get("query") or ""
    pg = int(search_state.get("page") or 1)
    tot_pg = max(1, int(search_state.get("total_pages") or 1))
    has_more = bool(search_state.get("has_more"))
    if search_state.get("error"):
        print(f"  Search error: {search_state['error']}", flush=True)
        return
    if not items:
        print(f"  No results found for '{q}'.", flush=True)
        return
    more_lbl = " · more available (/more)" if has_more else ""
    print(f"  Search \"{q}\" — Page {pg}/{tot_pg}{more_lbl}", flush=True)
    for i, it in enumerate(items, 1):
        name = str(it.get("name") or "Untitled")[:68]
        sz = _fmt_result_size(it)
        seeds = int(it.get("seeders") or 0)
        src = str(it.get("source") or "Web")
        print(f"  [{i:2d}] {name:68s}  {sz:>9s}  {seeds:4d}s  {src}", flush=True)
    nav = []
    if pg > 1:
        nav.append("/prev")
    if has_more or pg < tot_pg:
        nav.append("/more")
    nav_str = (" | " + " / ".join(nav)) if nav else ""
    print(f"  Use /pick <#> to add to queue, /copy <#> to copy magnet{nav_str}", flush=True)


def open_web_url_safely(url):
    """Open URL in a graphical browser without blocking or hijacking terminal stdin.

    Returns (opened: bool, message: str).
    """
    import urllib.parse
    target = str(url or "").strip()
    if not target:
        return False, "Web server URL is unavailable."
    try:
        parsed = urllib.parse.urlparse(target)
        if parsed.scheme.lower() not in ("http", "https") or not parsed.hostname or target.startswith("-"):
            return False, "Refused to open non-HTTP(S) URL."
    except Exception:
        return False, "Invalid web server URL."

    sys_name = platform.system().lower()
    env_browser = (os.environ.get("BROWSER") or "").strip().split(":")[0]
    env_browser_base = os.path.basename(env_browser).lower() if env_browser else ""
    if env_browser_base in _CLI_BROWSERS:
        return False, f"No graphical browser available (BROWSER={env_browser_base}); open manually: {target}"

    if sys_name == "linux":
        has_display = bool(
            os.environ.get("DISPLAY")
            or os.environ.get("WAYLAND_DISPLAY")
            or shutil.which("garcon-url-handler")
        )
        if not has_display:
            return False, f"Headless shell detected — open manually: {target}"
        for opener in ("garcon-url-handler", "xdg-open", "sensible-browser", "x-www-browser"):
            bin_path = shutil.which(opener)
            if bin_path:
                try:
                    subprocess.Popen(
                        [bin_path, target],
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        start_new_session=True,
                    )
                    return True, f"Opened KYOKO Web at {target}"
                except OSError:
                    continue

    try:
        ctl = webbrowser.get()
        ctl_name = os.path.basename(str(getattr(ctl, "name", "") or "")).lower()
        if ctl_name in _CLI_BROWSERS:
            return False, f"Skipping text browser ({ctl_name}); open manually: {target}"
        opened = bool(ctl.open_new_tab(target))
        if opened:
            return True, f"Opened KYOKO Web at {target}"
    except Exception as exc:
        return False, f"Could not auto-open browser ({exc}); open manually: {target}"
    return False, f"Could not auto-open browser; open manually: {target}"


def _copy_clipboard(text):
    """Best-effort local clipboard copy across Linux, macOS, and Windows."""
    if not text:
        return False
    sys_name = platform.system().lower()
    if sys_name == "darwin":
        cmds = [["pbcopy"]]
    elif sys_name == "windows":
        cmds = [["clip"]]
    else:
        cmds = [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]
    for cmd in cmds:
        if shutil.which(cmd[0]):
            try:
                subprocess.run(cmd, input=text.encode("utf-8"), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
            except Exception:
                continue
    return False


def _poll_key_event():
    if platform.system().lower() != "windows":
        import select
        r, _, _ = select.select([sys.stdin], [], [], 0.4)
        if not r:
            return None
        ch = os.read(sys.stdin.fileno(), 1)
        if not ch:
            return "eof"
        if ch == b"\x03":
            return "ctrl_c"
        if ch in (b"\r", b"\n"):
            return "enter"
        if ch in (b":", b"/"):
            return "prompt"
        if ch == b"\x1b":
            seq = b""
            while select.select([sys.stdin], [], [], 0.02)[0]:
                nxt = os.read(sys.stdin.fileno(), 1)
                seq += nxt
                if nxt.isalpha() or nxt == b"~":
                    break
            if seq.endswith(b"A"):
                return "up"
            if seq.endswith(b"B"):
                return "down"
            return "esc"
        try:
            return ch.decode("utf-8", errors="ignore")
        except Exception:
            return None
    else:
        import msvcrt
        end_t = time.time() + 0.4
        while time.time() < end_t:
            if msvcrt.kbhit():
                ch = msvcrt.getwch()
                if ch == "\x03":
                    return "ctrl_c"
                if ch == "\x1b":
                    return "esc"
                if ch in ("\r", "\n"):
                    return "enter"
                if ch in (":", "/"):
                    return "prompt"
                if ch in ("\x00", "\xe0"):
                    code = msvcrt.getwch()
                    if code == "H":
                        return "up"
                    if code == "P":
                        return "down"
                    return None
                return ch
            time.sleep(0.05)
        return None


def _run_plain_repl(manager, api_port, api_token, web_url=None):
    effective_url = web_url or (f"http://127.0.0.1:{api_port}/" if api_port else "")
    ws_url = effective_url.rstrip("/") + "/workstation" if effective_url else ""
    print(f"\n* KYOKO  ·  {CONFIG['WORK_DIR']}", flush=True)
    if effective_url:
        print(f"  Home:        {effective_url}", flush=True)
        print(f"  Workstation: {ws_url}", flush=True)
    if api_token:
        tok_s = str(api_token)
        tok_preview = f"{tok_s[:6]}...{tok_s[-6:]}" if len(tok_s) > 12 else "(hidden)"
        print(f"  Token:       {tok_preview}  (run /pair to show full token)", flush=True)
    print(
        "  Commands: /add <uri>, /search <q>, /more, /prev, /pick <#>, /copy <#>, /web (or w), "
        "/status, /pause <id|all>, /resume <id|all>, /remove <id>, /mode <auto|normal|webtorrent|both>, /alt, /clear, /pair, /quit",
        flush=True,
    )

    state = {"idx": 0, "tab": "all", "inspector": False, "notice": "", "search": _new_search_state()}
    ctrl_c_until = 0.0

    while True:
        try:
            cmd = input("❯ ").strip()
            ctrl_c_until = 0.0
        except EOFError:
            break
        except KeyboardInterrupt:
            now = time.time()
            if now <= ctrl_c_until:
                print("\nShutting down KYOKO...", flush=True)
                break
            ctrl_c_until = now + 2.5
            print("\n^C  (Input cleared. Press Ctrl+C again within 2.5s to exit, or type /quit.)", flush=True)
            continue

        if not cmd:
            continue

        low = cmd.lower()
        if low in ("w", "web"):
            cmd = "/web"
        elif low in ("h", "?", "help"):
            cmd = "/help"
        elif low in ("s", "status"):
            cmd = "/status"
        elif low in ("n", "more", "next"):
            cmd = "/more"
        elif low in ("b", "prev"):
            cmd = "/prev"

        parts = cmd.lstrip("/").split(maxsplit=1)
        verb = parts[0].lower()
        arg = parts[1].strip() if len(parts) > 1 else ""

        if verb == "status":
            st = manager.snapshot()
            print(
                f"DL: {fmt_bytes(st['agg_dl'])}/s | UL: {fmt_bytes(st['agg_ul'])}/s | "
                f"Active: {st['active_cnt']} | Ready: {st['done_cnt']}",
                flush=True,
            )
            for j in st["jobs"]:
                ih = f"  [{j['info_hash'][:10]}]" if j.get("info_hash") else ""
                print(
                    f"  [{j['id']}] {j['status']:11s} {j['pct']:5.1f}%  {fmt_bytes(j['dl_speed'])}/s{ih}  {j['name']}",
                    flush=True,
                )
            continue

        should_quit = _handle_slash_command(
            manager, cmd, False, state, effective_url, api_port, api_token
        )
        if should_quit:
            break
        if verb in ("search", "find", "more", "next", "prev") and state["search"].get("open"):
            _print_plain_search_results(state["search"])
        elif state.get("notice"):
            print(f"  {state['notice']}", flush=True)


def _handle_slash_command(manager, raw, open_prompt, state, web_url, api_port, api_token):
    cleaned = raw.lstrip("/")
    known = (
        "add ", "pause", "resume", "remove", "rm", "del", "category", "parallel", "limit",
        "alt", "seq", "rss", "search", "find", "more", "next", "prev", "pick", "get", "copy",
        "mode", "clear", "web", "open", "pair", "info", "help", "?", "quit", "exit", "q",
    )
    if open_prompt == "add " and not cleaned.lower().startswith(known):
        cleaned = "add " + raw
    elif open_prompt == "search " and not cleaned.lower().startswith(known):
        cleaned = "search " + raw

    parts = cleaned.split(maxsplit=1)
    verb = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""
    sstate = state.setdefault("search", _new_search_state())

    if verb in ("quit", "exit", "q"):
        return True
    elif verb == "add" and arg:
        res = manager.add_batch(raw_text=arg)
        state["notice"] = res.get("warning") or res.get("error") or "Added to queue"
    elif verb == "mode":
        if arg in ("auto", "normal", "webtorrent", "both"):
            manager.update_settings({"torrent_engine_mode": arg})
            state["notice"] = f"Engine mode set to {arg}."
        else:
            state["notice"] = "Usage: /mode <auto|normal|webtorrent|both>"
    elif verb == "pause":
        res = manager.pause_all() if arg in ("", "all") else manager.pause_job(arg)
        state["notice"] = "Paused." if res.get("ok") else (res.get("error") or "Pause failed.")
    elif verb == "resume":
        res = manager.resume_all() if arg in ("", "all") else manager.resume_job(arg)
        state["notice"] = "Resumed." if res.get("ok") else (res.get("error") or "Resume failed.")
    elif verb in ("remove", "rm", "del") and arg:
        res = manager.remove_job(arg)
        state["notice"] = f"Removed {arg}." if res.get("ok") else f"Transfer '{arg}' not found."
    elif verb == "category" and arg:
        sp = arg.split(maxsplit=1)
        if len(sp) == 2:
            res = manager.set_job_meta(sp[0], category=sp[1])
            state["notice"] = f"Category for {sp[0]} set to {sp[1]}." if res.get("ok") else res.get("error", "Failed.")
        else:
            state["notice"] = "Usage: /category <id> <Category>"
    elif verb == "parallel" and arg.isdigit():
        res = manager.set_max_parallel(int(arg))
        state["notice"] = f"Concurrent slots set to {res['settings']['max_parallel']}."
    elif verb == "limit" and arg:
        res = manager.set_speed_limit(arg)
        state["notice"] = f"Global DL limit set to {arg}." if res.get("ok") else res.get("error", "Invalid limit.")
    elif verb == "alt":
        res = manager.toggle_alt_speed()
        state["notice"] = f"Alt-Speed: {'ON' if res['settings']['alt_speed_enabled'] else 'OFF'}."
    elif verb == "seq":
        nxt = not manager.sequential if not arg else arg.lower() in ("on", "true", "1", "yes")
        res = manager.set_sequential(nxt)
        state["notice"] = f"Sequential order: {'ON' if res['settings']['sequential'] else 'OFF'}."
    elif verb == "rss":
        res = manager.poll_rss_feeds()
        state["notice"] = f"Polled RSS feeds — queued {res.get('added', 0)} item(s)."
    elif verb in ("search", "find") and arg:
        import shlex
        tokens = shlex.split(arg) if ("--" in arg) else [arg]
        q_parts, s_src, s_sort, s_mode, s_min, s_max = [], "all", "seeders", "auto", 0, 0
        for tok in tokens:
            if tok.startswith("--source="):
                s_src = tok.split("=", 1)[1].strip().lower() or "all"
            elif tok.startswith("--sort="):
                s_sort = tok.split("=", 1)[1].strip().lower() or "seeders"
            elif tok.startswith("--min-seeds=") and tok.split("=", 1)[1].isdigit():
                s_mode, s_min, s_max = "min", int(tok.split("=", 1)[1]), 0
            elif tok.startswith("--max-seeds=") and tok.split("=", 1)[1].isdigit():
                s_mode, s_min, s_max = "max", 0, int(tok.split("=", 1)[1])
            elif tok == "--auto-seeds":
                s_mode, s_min, s_max = "auto", 0, 0
            else:
                q_parts.append(tok)
        _ok, msg = _execute_terminal_search(
            manager, sstate, query=" ".join(q_parts).strip(), page=1,
            source=s_src, sort_by=s_sort, seeders_mode=s_mode, min_seeders=s_min, max_seeders=s_max,
        )
        state["notice"] = msg
    elif verb in ("more", "next"):
        if not sstate.get("query"):
            state["notice"] = "Run /search <query> first."
        elif not sstate.get("has_more") and sstate.get("page", 1) >= sstate.get("total_pages", 1):
            state["notice"] = "No more results available."
        else:
            _ok, msg = _execute_terminal_search(manager, sstate, page=int(sstate.get("page") or 1) + 1)
            state["notice"] = msg
    elif verb == "prev":
        if not sstate.get("query"):
            state["notice"] = "Run /search <query> first."
        elif int(sstate.get("page") or 1) <= 1:
            state["notice"] = "Already on page 1."
        else:
            _ok, msg = _execute_terminal_search(manager, sstate, page=int(sstate.get("page") or 1) - 1)
            state["notice"] = msg
    elif verb in ("pick", "get") and arg.isdigit():
        idx = int(arg) - 1
        items = sstate.get("items") or []
        if 0 <= idx < len(items):
            mag = items[idx].get("magnet") or ""
            if mag:
                res = manager.add_batch(raw_text=mag)
                state["notice"] = res.get("warning") or res.get("error") or "Added to queue"
            else:
                state["notice"] = "Selected result has no magnet link."
        else:
            state["notice"] = f"Pick a result number between 1 and {len(items)}." if items else "Run /search <query> first."
    elif verb == "copy" and arg.isdigit():
        idx = int(arg) - 1
        items = sstate.get("items") or []
        if 0 <= idx < len(items):
            mag = items[idx].get("magnet") or ""
            if mag:
                ok = _copy_clipboard(mag)
                state["notice"] = "Copied magnet link." if ok else f"Magnet: {mag[:64]}"
            else:
                state["notice"] = "Selected result has no magnet link."
        else:
            state["notice"] = f"Pick a result number between 1 and {len(items)}." if items else "Run /search <query> first."
    elif verb == "info":
        state["inspector"] = not state["inspector"]
        state["notice"] = f"Inspector {'opened' if state['inspector'] else 'closed'}."
    elif verb == "pair":
        state["notice"] = f"Extension Pairing · Port {api_port} · Token {api_token}"
    elif verb == "clear":
        res = manager.clear_finished()
        state["notice"] = f"Cleared {res.get('removed', 0)} completed/failed transfer(s)."
    elif verb in ("web", "open"):
        target = web_url or (f"http://127.0.0.1:{api_port}/" if api_port else "")
        _opened, msg = open_web_url_safely(target)
        state["notice"] = msg
    else:
        state["notice"] = "Commands: /add /search /more /prev /pick /copy /web /mode /pause /resume /remove /limit /alt /rss /pair /clear /quit"
    return False


def run_terminal_tui(manager, web_url=None, api_port=None, api_token=None):
    """Launch the KYOKO Rich terminal workspace with graceful plain CLI fallback."""
    effective_url = web_url or (f"http://127.0.0.1:{api_port}/" if api_port else None)
    if not sys.stdin.isatty() or not ensure_rich_installed(silent=True):
        _run_plain_repl(manager, api_port, api_token, web_url=effective_url)
        return

    from rich.console import Console
    from rich.live import Live

    console = Console()
    state = {
        "idx": 0, "tab": "all", "inspector": False,
        "confirm_del_id": None, "confirm_del_until": 0.0,
        "ctrl_c_until": 0.0,
        "search": _new_search_state(),
        "notice": "Ready. Press a to add, f to search torrents, w to launch Web Hub, or / for commands.",
    }
    tab_keys = {num: key for key, num, _ in FILTER_TABS}
    is_posix_tty = platform.system().lower() != "windows" and sys.stdin.isatty()

    def render():
        layout, clamped = build_tui_layout(
            manager.snapshot(),
            selected_idx=state["idx"],
            active_tab=state["tab"],
            show_inspector=state["inspector"],
            cmd_notice=state["notice"],
            web_url=effective_url,
            api_port=api_port,
            width=console.size.width,
            search_state=state["search"],
        )
        state["idx"] = clamped
        return layout

    while True:
        old_term = None
        if is_posix_tty:
            import termios
            import tty
            fd = sys.stdin.fileno()
            old_term = termios.tcgetattr(fd)
            tty.setcbreak(fd)
            new_term = termios.tcgetattr(fd)
            new_term[3] = new_term[3] & ~termios.ECHO
            termios.tcsetattr(fd, termios.TCSADRAIN, new_term)

        open_prompt = False
        should_quit = False
        try:
            with Live(render(), console=console, refresh_per_second=2, screen=True) as live:
                while True:
                    live.update(render())
                    try:
                        ev = _poll_key_event()
                    except KeyboardInterrupt:
                        ev = "ctrl_c"
                    if not ev:
                        continue
                    if ev == "eof":
                        should_quit = True
                        break
                    if ev == "ctrl_c":
                        now = time.time()
                        if now <= state["ctrl_c_until"]:
                            should_quit = True
                            break
                        state["ctrl_c_until"] = now + 2.5
                        state["notice"] = "Press Ctrl+C again within 2.5s to quit Kyoko (y copies magnet, q quits)."
                        continue
                    state["ctrl_c_until"] = 0.0

                    sstate = state["search"]
                    if sstate["open"]:
                        if ev in ("esc", "q"):
                            sstate["open"] = False
                            state["notice"] = "Returned to queue."
                            continue
                        elif ev == "prompt":
                            open_prompt = True
                            break
                        elif ev == "f":
                            open_prompt = "search "
                            break
                        elif ev in ("up", "k"):
                            sstate["idx"] = max(0, int(sstate.get("idx") or 0) - 1)
                            continue
                        elif ev in ("down", "j"):
                            sstate["idx"] = int(sstate.get("idx") or 0) + 1
                            continue
                        elif ev in ("enter", "a"):
                            items = sstate.get("items") or []
                            idx = int(sstate.get("idx") or 0)
                            if items and 0 <= idx < len(items):
                                mag = items[idx].get("magnet") or ""
                                if mag:
                                    res = manager.add_batch(raw_text=mag)
                                    state["notice"] = res.get("warning") or res.get("error") or "Added to queue"
                                else:
                                    state["notice"] = "Selected result has no magnet link."
                            continue
                        elif ev == "y":
                            items = sstate.get("items") or []
                            idx = int(sstate.get("idx") or 0)
                            if items and 0 <= idx < len(items):
                                mag = items[idx].get("magnet") or ""
                                if mag:
                                    ok = _copy_clipboard(mag)
                                    state["notice"] = "Copied magnet link." if ok else f"Magnet: {mag[:56]}"
                            continue
                        elif ev in ("n", "m"):
                            cur_pg = int(sstate.get("page") or 1)
                            if not sstate.get("has_more") and cur_pg >= int(sstate.get("total_pages") or 1):
                                state["notice"] = "No more results available."
                            else:
                                state["notice"] = f"Loading page {cur_pg + 1}..."
                                live.update(render())
                                _ok, msg = _execute_terminal_search(manager, sstate, page=cur_pg + 1)
                                state["notice"] = msg
                            continue
                        elif ev in ("b", "p"):
                            cur_pg = int(sstate.get("page") or 1)
                            if cur_pg <= 1:
                                state["notice"] = "Already on page 1."
                            else:
                                _ok, msg = _execute_terminal_search(manager, sstate, page=cur_pg - 1)
                                state["notice"] = msg
                            continue
                        continue

                    if ev not in ("d", "x"):
                        state["confirm_del_id"] = None
                    if ev in ("prompt", "enter"):
                        open_prompt = True
                        break
                    elif ev == "f":
                        open_prompt = "search "
                        break
                    elif ev in ("up", "k"):
                        state["idx"] = max(0, state["idx"] - 1)
                    elif ev in ("down", "j"):
                        state["idx"] += 1
                    elif ev in tab_keys:
                        state["tab"] = tab_keys[ev]
                        state["idx"] = 0
                        state["notice"] = f"Filter: {state['tab']}"
                    elif ev == "q":
                        should_quit = True
                        break
                    elif ev == "a":
                        open_prompt = "add "
                        break
                    elif ev == "i":
                        state["inspector"] = not state["inspector"]
                    elif ev == "y":
                        jobs = filter_jobs(manager.snapshot()["jobs"], state["tab"])
                        if jobs and state["idx"] < len(jobs):
                            sj = jobs[state["idx"]]
                            payload = sj.get("magnet") or sj.get("info_hash") or ""
                            if payload:
                                ok = _copy_clipboard(payload)
                                state["notice"] = f"Copied magnet/hash for {sj['id']}." if ok else f"Hash: {sj.get('info_hash') or payload[:48]}"
                            else:
                                state["notice"] = "No magnet or infohash available yet."
                    elif ev == "t":
                        res = manager.toggle_alt_speed()
                        state["notice"] = f"Alt-Speed: {'ON' if res['settings']['alt_speed_enabled'] else 'OFF'}."
                    elif ev == "s":
                        res = manager.set_sequential(not manager.sequential)
                        state["notice"] = f"Sequential order: {'ON' if res['settings']['sequential'] else 'OFF'}."
                    elif ev == "c":
                        res = manager.clear_finished()
                        state["notice"] = f"Cleared {res.get('removed', 0)} completed/failed transfer(s)."
                    elif ev == "w" and effective_url:
                        _opened, msg = open_web_url_safely(effective_url)
                        state["notice"] = msg
                    elif ev == "P":
                        manager.pause_all()
                        state["notice"] = "Paused all active transfers."
                    elif ev == "R":
                        manager.resume_all()
                        state["notice"] = "Resumed all paused transfers."
                    elif ev == "p":
                        jobs = filter_jobs(manager.snapshot()["jobs"], state["tab"])
                        if jobs and state["idx"] < len(jobs):
                            sj = jobs[state["idx"]]
                            if sj["status"] == "paused":
                                manager.resume_job(sj["id"])
                                state["notice"] = f"Resumed {sj['id']}."
                            elif sj["status"] in ("resolving", "downloading", "queued"):
                                manager.pause_job(sj["id"])
                                state["notice"] = f"Paused {sj['id']}."
                    elif ev in ("d", "x"):
                        jobs = filter_jobs(manager.snapshot()["jobs"], state["tab"])
                        if jobs and state["idx"] < len(jobs):
                            sj = jobs[state["idx"]]
                            now = time.time()
                            if state["confirm_del_id"] == sj["id"] and now <= state["confirm_del_until"]:
                                manager.remove_job(sj["id"])
                                state["confirm_del_id"] = None
                                state["notice"] = f"Removed {sj['id']}."
                            else:
                                state["confirm_del_id"] = sj["id"]
                                state["confirm_del_until"] = now + 4.0
                                state["notice"] = f"Press d again within 4s to remove {sj['id']} ({sj['name'][:32]})."
        except KeyboardInterrupt:
            now = time.time()
            if now <= state["ctrl_c_until"]:
                should_quit = True
            else:
                state["ctrl_c_until"] = now + 2.5
                state["notice"] = "Press Ctrl+C again within 2.5s to quit Kyoko (y copies magnet, q quits)."
        finally:
            if old_term is not None:
                import termios
                termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_term)

        if should_quit:
            break
        if not open_prompt:
            continue

        console.print(f"\n[bold {C_ACCENT}]* KYOKO[/bold {C_ACCENT}] [dim](/add /search /more /prev /pick /web /mode /pause /resume /remove /limit /alt /seq /rss /pair /clear /quit)[/dim]")
        if open_prompt == "add ":
            console.print("[dim]Paste magnet URI, info hash, or .torrent path (Ctrl+C cancels):[/dim]")
        elif open_prompt == "search ":
            console.print("[dim]Enter torrent search query or feed URL (Ctrl+C cancels):[/dim]")
        try:
            raw = console.input(f"[bold {C_ACCENT}]❯ [/bold {C_ACCENT}]").strip()
        except EOFError:
            break
        except KeyboardInterrupt:
            state["notice"] = "Input cancelled."
            state["ctrl_c_until"] = 0.0
            continue
        if raw and _handle_slash_command(manager, raw, open_prompt, state, effective_url, api_port, api_token):
            break
