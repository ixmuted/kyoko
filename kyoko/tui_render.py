# kyoko/tui_render.py — Claude 2026 dark charcoal + true-black Rich renderer for KYOKO TUI.

from .config import fmt_bytes, fmt_eta

# Claude 2026 true-black chrome & deep charcoal canvas
C_CHROME = "#0a0a0a"
C_BG = "#141413"
C_SURFACE = "#1c1c1b"
C_SURFACE_HI = "#252522"
C_BORDER = "#2a2a27"
C_ACCENT = "#d97757"
C_FG = "#f4f3ef"
C_FG2 = "#c9c7c0"
C_MUTED = "#8c8a82"
C_OK = "#5db97e"
C_WARN = "#e6a952"
C_ERR = "#f07668"

FILTER_TABS = [
    ("all", "1", "All"),
    ("active", "2", "Active"),
    ("paused", "3", "Paused"),
    ("done", "4", "Completed"),
    ("error", "5", "Errors"),
]


def unicode_sparkline(samples, width=18):
    blocks = "▁▂▃▄▅▆▇█"
    if not samples:
        return "▁" * width
    tail = list(samples)[-width:]
    peak = max(tail) or 1
    out = "".join(blocks[min(7, int((v / peak) * 7))] for v in tail)
    return out.rjust(width, "▁")


def progress_bar_str(pct, width=14):
    filled = int(round((max(0.0, min(100.0, pct)) / 100.0) * width))
    return "━" * filled + "─" * (width - filled)


def kyoko_mascot():
    """Render the iconic terracotta pixel mascot in 3 compact lines."""
    from rich.text import Text
    t = Text()
    t.append(" ▐▛███▜▌\n", style=f"bold {C_ACCENT}")
    t.append("▝▜█████▛▘\n", style=f"bold {C_ACCENT}")
    t.append("  ▘▘ ▝▝ ", style=f"bold {C_ACCENT}")
    return t


def filter_jobs(jobs, tab):
    if tab == "all":
        return list(jobs)
    if tab == "active":
        return [j for j in jobs if j["status"] in ("downloading", "resolving", "queued", "syncing_drive", "packaging")]
    if tab == "paused":
        return [j for j in jobs if j["status"] == "paused"]
    if tab == "done":
        return [j for j in jobs if j["status"] == "complete"]
    if tab == "error":
        return [j for j in jobs if j["status"] == "error"]
    return list(jobs)


def _stat_card(label, value, sub, accent=C_FG, extra=None):
    from rich.panel import Panel
    from rich.text import Text
    from rich import box
    parts = [
        (label, C_MUTED),
        ("\n", ""),
        (value, f"bold {accent}"),
    ]
    if extra:
        parts.extend([("  ", ""), (extra, C_ACCENT)])
    parts.extend([("\n", ""), (sub, C_MUTED)])
    return Panel(
        Text.assemble(*parts),
        box=box.ROUNDED,
        border_style=C_BORDER,
        style=f"on {C_SURFACE}",
        padding=(0, 1),
        expand=True,
    )


def _queue_title(all_jobs, tab, shown_count, selected_idx):
    counts = {k: len(filter_jobs(all_jobs, k)) for k, _, _ in FILTER_TABS}
    pills = []
    for key, num, label in FILTER_TABS:
        cnt = counts[key]
        if key == tab:
            pills.append(f"[bold {C_FG} on {C_SURFACE_HI}] {num} {label} {cnt} [/bold {C_FG} on {C_SURFACE_HI}]")
        else:
            pills.append(f"[{C_MUTED}]{num} {label} {cnt}[/{C_MUTED}]")
    pos = f" · {selected_idx + 1}/{shown_count}" if shown_count else ""
    return "  ".join(pills) + f"[{C_MUTED}]{pos}[/{C_MUTED}]"


def build_tui_layout(st, *, selected_idx=0, active_tab="all", show_inspector=False,
                     cmd_notice="", web_url=None, api_port=None):
    """Build the full Rich Layout for the KYOKO terminal workspace."""
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.text import Text
    from rich.align import Align
    from rich import box

    all_jobs = st["jobs"]
    jobs = filter_jobs(all_jobs, active_tab)
    selected_idx = max(0, min(selected_idx, len(jobs) - 1)) if jobs else 0

    layout = Layout()
    sections = [
        Layout(name="header", size=5),
        Layout(name="telemetry", size=5),
        Layout(name="queue", ratio=1),
    ]
    if show_inspector and jobs:
        sections.append(Layout(name="inspector", size=7))
    sections.append(Layout(name="footer", size=4))
    layout.split_column(*sections)

    # 1. True-black Header with Mascot
    h_grid = Table.grid(expand=True, padding=(0, 2))
    h_grid.add_column(width=11, no_wrap=True)
    h_grid.add_column(ratio=2)
    h_grid.add_column(justify="right", ratio=1)

    alt_on = bool(st.get("alt_speed_enabled"))
    speed_str = "Alt-Speed ON" if alt_on else ("Unlimited" if st["speed_limit"] == "0" else f"Cap {st['speed_limit']}/s")
    seq_str = "Seq ON" if st["sequential"] else "Seq OFF"
    hub_str = web_url or (f"http://127.0.0.1:{api_port}/dashboard" if api_port else "Local terminal mode")

    brand_col = Text.assemble(
        ("KYOKO", f"bold {C_FG}"),
        ("  ·  ", C_MUTED),
        ("Hub ", C_FG2),
        ("● live\n", f"bold {C_OK}"),
        (f"{st['work_dir']}\n", C_MUTED),
        (hub_str, C_ACCENT),
    )
    right_col = Text.assemble(
        (f"Free {fmt_bytes(st['vm_free'])}\n", f"bold {C_FG}"),
        (f"{st['max_parallel']} slots · {speed_str}\n", C_WARN if alt_on else C_MUTED),
        (f"{seq_str} · {st['tracker_count']} trackers", C_MUTED),
    )
    h_grid.add_row(kyoko_mascot(), brand_col, right_col)
    layout["header"].update(
        Panel(h_grid, box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_CHROME}", padding=(0, 1))
    )

    # 2. Clean 4-Card Telemetry Strip (matches Web Hub)
    t_grid = Table.grid(expand=True, padding=(0, 1))
    t_grid.add_column(ratio=1.35)
    t_grid.add_column(ratio=1)
    t_grid.add_column(ratio=1)
    t_grid.add_column(ratio=1)

    spark = unicode_sparkline(st["sparkline"], width=14)
    t_grid.add_row(
        _stat_card("Download", f"{fmt_bytes(st['agg_dl'])}/s", f"Peak {fmt_bytes(st['peak_dl'])}/s", C_ACCENT, extra=spark),
        _stat_card("Upload", f"{fmt_bytes(st['agg_ul'])}/s", "Alt-Speed active" if alt_on else "No limit", C_FG),
        _stat_card("Queue", f"{st['active_cnt']} active", f"{st['done_cnt']} ready · {st['queued_cnt']} queued", C_OK if st["done_cnt"] else C_FG),
        _stat_card("Session", fmt_bytes(st["session_bytes"]), f"Storage {fmt_bytes(st.get('storage_used', 0))} used", C_FG2),
    )
    layout["telemetry"].update(t_grid)

    # 3. Filterable Queue Table
    q_title = _queue_title(all_jobs, active_tab, len(jobs), selected_idx)
    if not jobs:
        empty_label = "Queue is empty" if not all_jobs else f"No {active_tab} transfers"
        empty_msg = Align.center(
            Text.assemble(
                (empty_label + "\n", f"bold {C_FG}"),
                ("Press ", C_MUTED),
                ("a", f"bold {C_ACCENT}"),
                (" to add a magnet, ", C_MUTED),
                ("/", f"bold {C_ACCENT}"),
                (" for commands, or ", C_MUTED),
                ("w", f"bold {C_ACCENT}"),
                (" to open Web Hub", C_MUTED),
            ),
            vertical="middle",
        )
        layout["queue"].update(
            Panel(empty_msg, title=q_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_BG}")
        )
    else:
        q_table = Table(
            expand=True,
            box=box.SIMPLE,
            header_style=f"bold {C_MUTED}",
            border_style=C_BORDER,
            pad_edge=False,
        )
        q_table.add_column("", width=2, no_wrap=True)
        q_table.add_column("ID", style=C_MUTED, width=8, no_wrap=True)
        q_table.add_column("Transfer", ratio=3, overflow="ellipsis", no_wrap=True)
        q_table.add_column("Category", style=C_MUTED, width=10, no_wrap=True)
        q_table.add_column("Status", width=11, no_wrap=True)
        q_table.add_column("Progress", width=22, no_wrap=True)
        q_table.add_column("Down", width=10, justify="right", no_wrap=True)
        q_table.add_column("Peers", width=8, justify="right", no_wrap=True)
        q_table.add_column("ETA", width=8, justify="right", no_wrap=True)

        status_styles = {
            "resolving": ("Metadata", C_FG2),
            "downloading": ("Active", f"bold {C_ACCENT}"),
            "queued": ("Queued", C_MUTED),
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
            row_style = f"on {C_SURFACE_HI}" if is_sel else ""
            label, style = status_styles.get(j["status"], (j["status"], C_FG))
            bar_color = C_OK if j["status"] == "complete" else (C_ERR if j["status"] == "error" else (C_WARN if j["status"] == "paused" else C_ACCENT))
            bar = f"[{bar_color}]{progress_bar_str(j['pct'], 13)}[/{bar_color}] {j['pct']:5.1f}%"
            q_table.add_row(
                pointer,
                j["id"],
                j["name"],
                j.get("category", "Default"),
                f"[{style}]{label}[/{style}]",
                bar,
                f"{fmt_bytes(j['dl_speed'])}/s",
                f"{j['peers']}({j['seeders']})",
                fmt_eta(j["eta"]),
                style=row_style,
            )
        layout["queue"].update(
            Panel(q_table, title=q_title, title_align="left", box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_BG}")
        )

    # 4. Optional Inspector Drawer
    if show_inspector and jobs:
        sj = jobs[selected_idx]
        files = sj.get("files") or []
        file_preview = ", ".join(f["rel"] for f in files[:3])
        if len(files) > 3:
            file_preview += f" (+{len(files) - 3} more)"
        insp_text = Text.assemble(
            ("Name    ", C_MUTED), (f"{sj['name']}\n", f"bold {C_FG}"),
            ("Details ", C_MUTED), (f"{sj.get('category', 'Default')} · {fmt_bytes(sj.get('done_bytes', 0))} / {fmt_bytes(sj.get('total_bytes', 0))} · Ratio {sj.get('ratio', 0):.2f} · DL {sj.get('dl_limit', '0')} · UL {sj.get('ul_limit', '0')}\n", C_FG2),
            ("Note    ", C_MUTED), (f"{sj.get('note') or sj['status']}\n", C_MUTED),
            ("Files   ", C_MUTED), (file_preview or "Inspect in Web Hub to pick individual files", C_ACCENT),
        )
        layout["inspector"].update(
            Panel(insp_text, title=f"[{C_ACCENT}]Inspector · {sj['id']}[/{C_ACCENT}]", title_align="left", box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_SURFACE}")
        )

    # 5. True-black Command & Shortcut Footer
    keys_row = Text.assemble(
        ("a", f"bold {C_ACCENT}"), (" add  ", C_MUTED),
        ("p", f"bold {C_ACCENT}"), (" pause  ", C_MUTED),
        ("i", f"bold {C_ACCENT}"), (" inspect  ", C_MUTED),
        ("1-5", f"bold {C_ACCENT}"), (" filter  ", C_MUTED),
        ("t", f"bold {C_ACCENT}"), (" alt-speed  ", C_MUTED),
        ("d", f"bold {C_ACCENT}"), (" remove  ", C_MUTED),
        ("w", f"bold {C_ACCENT}"), (" hub  ", C_MUTED),
        ("/", f"bold {C_ACCENT}"), (" cmd  ", C_MUTED),
        ("q", f"bold {C_ACCENT}"), (" quit\n", C_MUTED),
        ("❯ ", f"bold {C_ACCENT}"),
        (cmd_notice or "Ready.", C_FG2),
    )
    layout["footer"].update(
        Panel(keys_row, box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_CHROME}", padding=(0, 1))
    )
    return layout, selected_idx
