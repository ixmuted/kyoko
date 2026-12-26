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
    mode_lbl = {"auto": "Auto", "normal": "Normal", "webtorrent": "WebRTC"}.get(mode, "Auto")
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


