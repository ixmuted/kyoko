# kyoko/tui_render.py — Adaptive Rich renderer for KYOKO Terminal Workspace
# (zero hard-coded background slabs, responsive 80-col layout, Engine Mode badge, Infohash Inspector).

from .config import fmt_bytes, fmt_eta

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


def build_tui_layout(st, *, selected_idx=0, active_tab="all", show_inspector=False,
                     cmd_notice="", web_url=None, api_port=None, width=100):
    """Build the adaptive Rich Layout for the KYOKO terminal workspace."""
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.text import Text
    from rich.align import Align
    from rich import box

    all_jobs = st["jobs"]
    jobs = filter_jobs(all_jobs, active_tab)
    selected_idx = max(0, min(selected_idx, len(jobs) - 1)) if jobs else 0
    narrow = width < 96

    layout = Layout()
    sections = [
        Layout(name="header", size=4),
        Layout(name="telemetry", size=5),
        Layout(name="queue", ratio=1),
    ]
    if show_inspector and jobs:
        sections.append(Layout(name="inspector", size=8))
    sections.append(Layout(name="footer", size=4))
    layout.split_column(*sections)

    # 1. Adaptive Header (no hard-coded background slabs, no LIVE tag)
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

    # 2. Clean 4-Card Telemetry Strip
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
        _stat_card("Session", fmt_bytes(st.get("session_bytes", 0)), f"Disk {fmt_bytes(st.get('storage_used', 0))}", "bold"),
    )
    layout["telemetry"].update(t_grid)

    # 3. Responsive Queue Table
    q_title = _queue_title(all_jobs, active_tab, len(jobs), selected_idx)
    if not jobs:
        empty_label = "Queue is empty" if not all_jobs else f"No {active_tab} transfers"
        empty_msg = Align.center(
            Text.assemble(
                (empty_label + "\n", "bold"),
                ("Press ", "dim"), ("a", f"bold {C_ACCENT}"),
                (" to add, ", "dim"), ("/", f"bold {C_ACCENT}"),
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
            label, style = status_styles.get(j.get("status", "queued"), (j.get("status", "queued"), ""))
            bar_color = C_OK if j.get("status", "queued") == "complete" else (C_ERR if j.get("status", "queued") == "error" else (C_WARN if j.get("status", "queued") == "paused" else C_ACCENT))
            bar = f"[{bar_color}]{progress_bar_str(j['pct'], 10 if narrow else 12)}[/{bar_color}] {j['pct']:5.1f}%"
            row = [pointer, j.get("id", ""), j.get("name", "Untitled")]
            if not narrow:
                row.append(j.get("category", "Default"))
            row.extend([f"[{style}]{label}[/{style}]", bar, f"{fmt_bytes(j['dl_speed'])}/s"])
            if not narrow:
                row.append(f"{j['peers']}({j['seeders']})")
            row.append(fmt_eta(j.get("eta")))
            q_table.add_row(*row, style=row_style)
        layout["queue"].update(Panel(q_table, title=q_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER))

    # 4. Inspector Panel with Infohash & Magnet
    if show_inspector and jobs:
        sj = jobs[selected_idx]
        files = sj.get("files") or []
        file_preview = ", ".join(f["rel"] for f in files[:3])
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
            Panel(insp_text, title=f"[{C_ACCENT}]Inspector · {sj['id']}[/{C_ACCENT}]", title_align="left", box=box.ROUNDED, border_style=C_BORDER)
        )

    # 5. Adaptive Shortcut & Status Footer
    keys_row = Text.assemble(
        ("a", f"bold {C_ACCENT}"), (" add  ", "dim"),
        ("p", f"bold {C_ACCENT}"), (" pause  ", "dim"),
        ("i", f"bold {C_ACCENT}"), (" inspect  ", "dim"),
        ("y", f"bold {C_ACCENT}"), (" copy magnet  ", "dim"),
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
