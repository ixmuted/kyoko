# KYOKO Terminal TUI — Warm Editorial Charcoal Palette

import os
import sys
import time
import platform
import webbrowser
from .config import CONFIG, fmt_bytes, fmt_eta, ensure_rich_installed

# Warm charcoal & terracotta palette
C_BG = "#1f1e1d"
C_SURFACE = "#262624"
C_BORDER = "#3a3938"
C_ACCENT = "#d97757"
C_FG = "#faf9f5"
C_FG2 = "#dedcd1"
C_MUTED = "#9c9a92"
C_OK = "#4ade80"
C_WARN = "#d8a64a"
C_ERR = "#f87171"


def _unicode_sparkline(samples, width=22):
    blocks = "▁▂▃▄▅▆▇█"
    if not samples:
        return "▁" * width
    tail = list(samples)[-width:]
    peak = max(tail) or 1
    out = "".join(blocks[min(7, int((v / peak) * 7))] for v in tail)
    return out.rjust(width, "▁")


def _progress_bar_str(pct, width=16):
    filled = int(round((max(0.0, min(100.0, pct)) / 100.0) * width))
    return "━" * filled + "─" * (width - filled)


def _kyoko_mascot():
    """Render the iconic terracotta pixel mascot in 3 compact lines."""
    from rich.text import Text
    t = Text()
    t.append(" ▐▛███▜▌\n", style=f"bold {C_ACCENT}")
    t.append("▝▜█████▛▘\n", style=f"bold {C_ACCENT}")
    t.append("  ▘▘ ▝▝ ", style=f"bold {C_ACCENT}")
    return t


def run_terminal_tui(manager, web_url=None, api_port=None, api_token=None):
    """Launch the KYOKO Rich terminal workspace."""
    has_rich = ensure_rich_installed(silent=False)
    if not has_rich:
        print(f"\n* KYOKO  ·  {CONFIG['WORK_DIR']}")
        if api_port and api_token:
            print(f"  API: http://127.0.0.1:{api_port}  ·  Token: {api_token}")
        print("  Commands: /add <uri>, /pause <id|all>, /resume <id|all>, /remove <id>, /alt, /status, /quit")
        while True:
            try:
                cmd = input("❯ ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if not cmd:
                continue
            cmd = cmd.lstrip("/")
            parts = cmd.split(maxsplit=1)
            verb = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            if verb in ("quit", "exit", "q"):
                break
            elif verb == "add" and arg:
                print(manager.add_batch(raw_text=arg))
            elif verb == "status":
                st = manager.snapshot()
                print(f"DL: {fmt_bytes(st['agg_dl'])}/s | UL: {fmt_bytes(st['agg_ul'])}/s | Active: {st['active_cnt']} | Ready: {st['done_cnt']}")
                for j in st["jobs"]:
                    print(f"  [{j['id']}] {j['status']:11s} {j['pct']:5.1f}%  {fmt_bytes(j['dl_speed'])}/s  {j['name']}")
            elif verb == "pause":
                print(manager.pause_all() if arg in ("", "all") else manager.pause_job(arg))
            elif verb == "resume":
                print(manager.resume_all() if arg in ("", "all") else manager.resume_job(arg))
            elif verb in ("remove", "rm"):
                print(manager.remove_job(arg))
            elif verb == "alt":
                print(manager.toggle_alt_speed())
        return

    from rich.console import Console
    from rich.table import Table
    from rich.panel import Panel
    from rich.layout import Layout
    from rich.live import Live
    from rich.text import Text
    from rich.align import Align
    from rich import box

    console = Console()
    cmd_notice = "Keys: [↑/↓] select · [a] add · [/] command · [p] pause · [t] alt-speed · [i] inspect · [d] remove · [w] web · [q] quit"
    selected_idx = 0
    show_inspector = False

    def build_dashboard():
        nonlocal selected_idx
        st = manager.snapshot()
        jobs = st["jobs"]
        if jobs:
            selected_idx = max(0, min(selected_idx, len(jobs) - 1))
        else:
            selected_idx = 0

        layout = Layout()
        sections = [
            Layout(name="header", size=5),
            Layout(name="telemetry", size=5),
            Layout(name="queue", ratio=1),
        ]
        if show_inspector and jobs:
            sections.append(Layout(name="inspector", size=8))
        sections.append(Layout(name="footer", size=4))
        layout.split_column(*sections)

        # Pixel Mascot Header
        h_grid = Table.grid(expand=True, padding=(0, 2))
        h_grid.add_column(width=11, no_wrap=True)
        h_grid.add_column(ratio=2)
        h_grid.add_column(justify="right", ratio=1)

        alt_str = "ALT-SPEED" if st.get("alt_speed_enabled") else ("Unlimited" if st["speed_limit"] == "0" else f"{st['speed_limit']}/s")
        seq_str = "ON" if st["sequential"] else "OFF"
        api_str = f" · :{api_port}" if api_port else ""

        brand_col = Text.assemble(
            ("KYOKO ", f"bold {C_FG}"),
            ("●", f"bold {C_OK}"),
            ("\n", ""),
            (f"{st['work_dir']}{api_str}\n", C_MUTED),
            (f"{st['tracker_count']} trackers · Session persisted", C_MUTED),
        )
        right_col = Text.assemble(
            (f"Free {fmt_bytes(st['vm_free'])}\n", f"bold {C_FG2}"),
            (f"Slots {st['max_parallel']}x · {alt_str}\n", C_MUTED),
            (f"Sequential {seq_str}", C_MUTED),
        )
        h_grid.add_row(_kyoko_mascot(), brand_col, right_col)
        layout["header"].update(
            Panel(h_grid, box=box.ROUNDED, border_style=C_ACCENT, style=f"on {C_BG}", padding=(0, 1))
        )

        # Telemetry Strip
        t_grid = Table.grid(expand=True, padding=(0, 1))
        for _ in range(4):
            t_grid.add_column(ratio=1)
        t_grid.add_column(ratio=1.35)

        def stat_panel(label, value, sub, accent=C_FG):
            body = Text.assemble(
                (label + "\n", C_MUTED),
                (value + "\n", f"bold {accent}"),
                (sub, C_MUTED),
            )
            return Panel(body, box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_SURFACE}", padding=(0, 1))

        spark = _unicode_sparkline(st["sparkline"], width=22)
        t_grid.add_row(
            stat_panel("Download", f"{fmt_bytes(st['agg_dl'])}/s", f"Peak {fmt_bytes(st['peak_dl'])}/s", C_ACCENT),
            stat_panel("Upload", f"{fmt_bytes(st['agg_ul'])}/s", "Alt-Speed ON" if st.get("alt_speed_enabled") else "Standard", C_FG2),
            stat_panel("Queue", f"{st['active_cnt']} Active", f"{st['queued_cnt']} queued", C_FG),
            stat_panel("Completed", f"{st['done_cnt']} Ready", f"{fmt_bytes(st['session_bytes'])} total", C_OK),
            stat_panel("Throughput", spark, "Live bandwidth", C_ACCENT),
        )
        layout["telemetry"].update(t_grid)

        # Downloads Queue
        if not jobs:
            empty_msg = Align.center(
                Text.assemble(
                    ("Queue is empty\n", f"bold {C_FG}"),
                    ("Press ", C_MUTED),
                    ("a", f"bold {C_ACCENT}"),
                    (" to add a magnet or ", C_MUTED),
                    ("/", f"bold {C_ACCENT}"),
                    (" for commands (/add, /search, /rss, /pair)", C_MUTED),
                ),
                vertical="middle",
            )
            layout["queue"].update(
                Panel(empty_msg, title=f"[{C_MUTED}]Queue[/{C_MUTED}]", box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_BG}")
            )
        else:
            q_table = Table(
                expand=True,
                box=box.SIMPLE,
                header_style=f"bold {C_MUTED}",
                border_style=C_BORDER,
            )
            q_table.add_column("", width=2, no_wrap=True)
            q_table.add_column("ID", style=C_MUTED, width=9, no_wrap=True)
            q_table.add_column("Name", ratio=3, overflow="ellipsis", no_wrap=True)
            q_table.add_column("Category", style=C_MUTED, width=10, no_wrap=True)
            q_table.add_column("Status", width=12, no_wrap=True)
            q_table.add_column("Progress", width=23, no_wrap=True)
            q_table.add_column("Rate", width=11, justify="right", no_wrap=True)
            q_table.add_column("Peers", width=8, justify="right", no_wrap=True)
            q_table.add_column("ETA", width=8, justify="right", no_wrap=True)

            status_styles = {
                "resolving": ("Metadata", C_FG2),
                "downloading": ("Downloading", f"bold {C_ACCENT}"),
                "queued": ("Queued", C_MUTED),
                "paused": ("Paused", C_WARN),
                "packaging": ("Archiving", C_OK),
                "complete": ("Completed", f"bold {C_OK}"),
                "error": ("Error", f"bold {C_ERR}"),
            }

            window_start = max(0, selected_idx - 10)
            for idx in range(window_start, len(jobs)):
                j = jobs[idx]
                is_sel = idx == selected_idx
                pointer = f"[bold {C_ACCENT}]❯[/bold {C_ACCENT}]" if is_sel else " "
                row_style = f"on {C_SURFACE}" if is_sel else ""
                label, style = status_styles.get(j["status"], (j["status"], C_FG))
                bar_color = C_OK if j["status"] == "complete" else (C_ERR if j["status"] == "error" else C_ACCENT)
                bar = f"[{bar_color}]{_progress_bar_str(j['pct'], 14)}[/{bar_color}] {j['pct']:5.1f}%"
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
                Panel(
                    q_table,
                    title=f"[{C_FG2}]Queue ({selected_idx + 1}/{len(jobs)})[/{C_FG2}]",
                    box=box.ROUNDED,
                    border_style=C_BORDER,
                    style=f"on {C_BG}",
                )
            )

        # Inspector Panel
        if show_inspector and jobs:
            sj = jobs[selected_idx]
            files = sj.get("files") or []
            file_preview = ", ".join(f["rel"] for f in files[:3])
            if len(files) > 3:
                file_preview += f" (+{len(files) - 3} more)"
            insp_text = Text.assemble(
                ("Name     ", C_MUTED), (f"{sj['name']}\n", f"bold {C_FG}"),
                ("Meta     ", C_MUTED), (f"Category: {sj.get('category','Default')} · Ratio: {sj.get('ratio',0):.2f} · DL Cap: {sj.get('dl_limit','0')} · UL Cap: {sj.get('ul_limit','0')}\n", C_FG2),
                ("Status   ", C_MUTED), (f"{sj.get('note') or sj['status']}\n", C_MUTED),
                ("Files    ", C_MUTED), (file_preview or "Use /files <id> or Web UI Inspect to pick files", C_ACCENT),
            )
            layout["inspector"].update(
                Panel(insp_text, title=f"[{C_ACCENT}]Inspector · {sj['id']}[/{C_ACCENT}]", box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_SURFACE}")
            )

        # Command Prompt Footer
        web_hint = f" · {web_url}" if web_url else ""
        footer_text = Text.assemble(
            ("❯ ", f"bold {C_ACCENT}"),
            ("/add  /pause  /resume  /remove  /category  /limit  /alt  /rss  /search  /pair  /web  /quit", C_FG2),
            (web_hint + "\n", C_MUTED),
            (cmd_notice, C_MUTED),
        )
        layout["footer"].update(Panel(footer_text, box=box.ROUNDED, border_style=C_BORDER, style=f"on {C_SURFACE}", padding=(0, 1)))
        return layout

    def poll_key_event():
        if platform.system().lower() != "windows":
            import select
            r, _, _ = select.select([sys.stdin], [], [], 0.4)
            if not r:
                return None
            ch = os.read(sys.stdin.fileno(), 1)
            if ch in (b"\r", b"\n", b":", b"/"):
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
                return None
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
                    if ch in ("\r", "\n", ":", "/"):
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

    is_posix_tty = platform.system().lower() != "windows" and sys.stdin.isatty()

    try:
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
                with Live(build_dashboard(), console=console, refresh_per_second=2, screen=True) as live:
                    while True:
                        live.update(build_dashboard())
                        ev = poll_key_event()
                        if not ev:
                            continue
                        if ev == "prompt":
                            open_prompt = True
                            break
                        elif ev == "up":
                            selected_idx = max(0, selected_idx - 1)
                        elif ev == "down":
                            selected_idx += 1
                        elif ev == "q":
                            should_quit = True
                            break
                        elif ev == "a":
                            open_prompt = "add "
                            break
                        elif ev == "i":
                            show_inspector = not show_inspector
                        elif ev == "t":
                            res = manager.toggle_alt_speed()
                            cmd_notice = f"Alt-Speed (Turtle Mode): {'ON' if res['settings']['alt_speed_enabled'] else 'OFF'}."
                        elif ev == "s":
                            res = manager.set_sequential(not manager.sequential)
                            cmd_notice = f"Sequential piece order: {'ON' if res['settings']['sequential'] else 'OFF'}."
                        elif ev == "c":
                            res = manager.clear_finished()
                            cmd_notice = f"Cleared {res.get('removed', 0)} completed/failed job(s)."
                        elif ev == "w" and web_url:
                            webbrowser.open(web_url)
                            cmd_notice = f"Opened KYOKO Web UI at {web_url}"
                        elif ev == "P":
                            manager.pause_all()
                            cmd_notice = "Paused all active downloads."
                        elif ev == "R":
                            manager.resume_all()
                            cmd_notice = "Resumed all paused downloads."
                        elif ev == "p":
                            jobs = manager.snapshot()["jobs"]
                            if jobs and selected_idx < len(jobs):
                                sj = jobs[selected_idx]
                                if sj["status"] == "paused":
                                    manager.resume_job(sj["id"])
                                    cmd_notice = f"Resumed {sj['id']}."
                                elif sj["status"] in ("resolving", "downloading", "queued"):
                                    manager.pause_job(sj["id"])
                                    cmd_notice = f"Paused {sj['id']}."
                        elif ev in ("d", "x"):
                            jobs = manager.snapshot()["jobs"]
                            if jobs and selected_idx < len(jobs):
                                sj = jobs[selected_idx]
                                manager.remove_job(sj["id"])
                                cmd_notice = f"Removed {sj['id']}."
            finally:
                if old_term is not None:
                    import termios
                    termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_term)

            if should_quit:
                break
            if not open_prompt:
                continue

            console.print(f"\n[bold {C_ACCENT}]* KYOKO[/bold {C_ACCENT}] [dim](/add /pause /resume /remove /category /limit /alt /seq /rss /search /pair /clear /web /quit)[/dim]")
            if open_prompt == "add ":
                console.print("[dim]Paste magnet URI, info hash, or .torrent path:[/dim]")
            try:
                raw = console.input(f"[bold {C_ACCENT}]❯ [/bold {C_ACCENT}]").strip()
            except (EOFError, KeyboardInterrupt):
                break

            if not raw:
                continue
            cleaned = raw.lstrip("/")
            if open_prompt == "add " and not cleaned.lower().startswith(("add ", "pause", "resume", "remove", "category", "parallel", "limit", "alt", "seq", "rss", "search", "clear", "web", "pair", "info", "quit", "exit", "q")):
                cleaned = "add " + raw

            parts = cleaned.split(maxsplit=1)
            verb = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""

            if verb in ("quit", "exit", "q"):
                break
            elif verb == "add" and arg:
                res = manager.add_batch(raw_text=arg)
                cmd_notice = res.get("warning") or res.get("error") or f"Added {res.get('added', 0)} item(s)."
            elif verb == "pause":
                res = manager.pause_all() if arg in ("", "all") else manager.pause_job(arg)
                cmd_notice = "Paused." if res.get("ok") else (res.get("error") or "Pause failed.")
            elif verb == "resume":
                res = manager.resume_all() if arg in ("", "all") else manager.resume_job(arg)
                cmd_notice = "Resumed." if res.get("ok") else (res.get("error") or "Resume failed.")
            elif verb in ("remove", "rm", "del") and arg:
                res = manager.remove_job(arg)
                cmd_notice = f"Removed {arg}." if res.get("ok") else f"Job '{arg}' not found."
            elif verb == "category" and arg:
                sp = arg.split(maxsplit=1)
                if len(sp) == 2:
                    res = manager.set_job_meta(sp[0], category=sp[1])
                    cmd_notice = f"Set category of {sp[0]} to {sp[1]}." if res.get("ok") else res.get("error", "Failed.")
                else:
                    cmd_notice = "Usage: /category <job_id> <CategoryName>"
            elif verb == "parallel" and arg.isdigit():
                res = manager.set_max_parallel(int(arg))
                cmd_notice = f"Concurrent slots set to {res['settings']['max_parallel']}."
            elif verb == "limit" and arg:
                res = manager.set_speed_limit(arg)
                cmd_notice = f"Global DL limit set to {arg}." if res.get("ok") else res.get("error", "Invalid limit.")
            elif verb == "alt":
                res = manager.toggle_alt_speed()
                cmd_notice = f"Alt-Speed: {'ON' if res['settings']['alt_speed_enabled'] else 'OFF'}."
            elif verb == "seq":
                next_seq = not manager.sequential if not arg else arg.lower() in ("on", "true", "1", "yes")
                res = manager.set_sequential(next_seq)
                cmd_notice = f"Sequential order: {'ON' if res['settings']['sequential'] else 'OFF'}."
            elif verb == "rss":
                res = manager.poll_rss_feeds()
                cmd_notice = f"Polled RSS feeds — queued {res.get('added', 0)} item(s)."
            elif verb == "search" and arg:
                res = manager.search_torrents(arg)
                items = res.get("results") or []
                if items:
                    top = items[0]
                    cmd_notice = f"Found {len(items)} result(s). Top: {top['name'][:50]} ({top['seeders']}s) — open Web UI to pick."
                else:
                    cmd_notice = f"No results found for '{arg}'."
            elif verb == "info":
                show_inspector = not show_inspector
                cmd_notice = f"Inspector {'opened' if show_inspector else 'closed'}."
            elif verb == "pair":
                cmd_notice = f"Extension Pairing · Port: {api_port} · Token: {api_token}"
            elif verb == "clear":
                res = manager.clear_finished()
                cmd_notice = f"Cleared {res.get('removed', 0)} completed/failed job(s)."
            elif verb == "web" and web_url:
                webbrowser.open(web_url)
                cmd_notice = f"Opened KYOKO Web UI at {web_url}"
            else:
                cmd_notice = "Commands: /add <uri> · /pause · /resume · /remove <id> · /category <id> <cat> · /limit <0|5M> · /alt · /rss · /search <q> · /pair · /web · /quit"
    except KeyboardInterrupt:
        pass
