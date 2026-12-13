# kyoko/tui.py — KYOKO Terminal Workspace with confirmation before delete,
# magnet/infohash clipboard copy (y), and engine mode command (/mode).

import os
import sys
import time
import shutil
import platform
import subprocess
import webbrowser

from .config import CONFIG, fmt_bytes, ensure_rich_installed
from .tui_render import C_ACCENT, FILTER_TABS, build_tui_layout, filter_jobs


def _copy_clipboard(text):
    """Best-effort local clipboard copy across Linux, macOS, and Windows."""
    if not text:
        return False
    sys_name = platform.system().lower()
    cmds = []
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


def _run_plain_repl(manager, api_port, api_token):
    print(f"\n* KYOKO  ·  {CONFIG['WORK_DIR']}")
    if api_port and api_token:
        print(f"  Hub: http://127.0.0.1:{api_port}/dashboard  ·  Token: {api_token}")
    print("  Commands: /add <uri>, /pause <id|all>, /resume <id|all>, /remove <id>, /mode <auto|normal|webtorrent|both>, /alt, /status, /quit")
    while True:
        try:
            cmd = input("❯ ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not cmd:
            continue
        parts = cmd.lstrip("/").split(maxsplit=1)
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
                ih = f"  [{j['info_hash'][:10]}]" if j.get("info_hash") else ""
                print(f"  [{j['id']}] {j['status']:11s} {j['pct']:5.1f}%  {fmt_bytes(j['dl_speed'])}/s{ih}  {j['name']}")
        elif verb == "mode" and arg in ("auto", "normal", "webtorrent", "both"):
            print(manager.update_settings({"torrent_engine_mode": arg}))
        elif verb == "pause":
            print(manager.pause_all() if arg in ("", "all") else manager.pause_job(arg))
        elif verb == "resume":
            print(manager.resume_all() if arg in ("", "all") else manager.resume_job(arg))
        elif verb in ("remove", "rm"):
            print(manager.remove_job(arg))
        elif verb == "alt":
            print(manager.toggle_alt_speed())


def _handle_slash_command(manager, raw, open_prompt, state, web_url, api_port, api_token):
    cleaned = raw.lstrip("/")
    known = ("add ", "pause", "resume", "remove", "rm", "del", "category", "parallel", "limit",
             "alt", "seq", "rss", "search", "mode", "clear", "web", "pair", "info", "quit", "exit", "q")
    if open_prompt == "add " and not cleaned.lower().startswith(known):
        cleaned = "add " + raw

    parts = cleaned.split(maxsplit=1)
    verb = parts[0].lower()
    arg = parts[1].strip() if len(parts) > 1 else ""

    if verb in ("quit", "exit", "q"):
        return True
    elif verb == "add" and arg:
        res = manager.add_batch(raw_text=arg)
        state["notice"] = res.get("warning") or res.get("error") or f"Added {res.get('added', 0)} transfer(s)."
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
    elif verb == "search" and arg:
        res = manager.search_torrents(arg)
        items = res.get("results") or []
        if items:
            top = items[0]
            state["notice"] = f"{len(items)} result(s). Top: {top['name'][:48]} ({top['seeders']}s) — press w for Hub."
        else:
            state["notice"] = f"No results for '{arg}'."
    elif verb == "info":
        state["inspector"] = not state["inspector"]
        state["notice"] = f"Inspector {'opened' if state['inspector'] else 'closed'}."
    elif verb == "pair":
        state["notice"] = f"Extension Pairing · Port {api_port} · Token {api_token}"
    elif verb == "clear":
        res = manager.clear_finished()
        state["notice"] = f"Cleared {res.get('removed', 0)} completed/failed transfer(s)."
    elif verb == "web" and web_url:
        webbrowser.open(web_url)
        state["notice"] = f"Opened KYOKO Hub at {web_url}"
    else:
        state["notice"] = "Commands: /add /mode /pause /resume /remove /category /limit /alt /rss /search /pair /clear /web /quit"
    return False


def run_terminal_tui(manager, web_url=None, api_port=None, api_token=None):
    """Launch the KYOKO Rich terminal workspace."""
    if not ensure_rich_installed(silent=True):
        _run_plain_repl(manager, api_port, api_token)
        return

    from rich.console import Console
    from rich.live import Live

    console = Console()
    state = {
        "idx": 0, "tab": "all", "inspector": False,
        "confirm_del_id": None, "confirm_del_until": 0.0,
        "notice": "Ready. Press a to add, i to inspect, y to copy magnet, or / for commands.",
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
            web_url=web_url,
            api_port=api_port,
            width=console.size.width,
        )
        state["idx"] = clamped
        return layout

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
                with Live(render(), console=console, refresh_per_second=2, screen=True) as live:
                    while True:
                        live.update(render())
                        ev = _poll_key_event()
                        if not ev:
                            continue
                        if ev not in ("d", "x"):
                            state["confirm_del_id"] = None
                        if ev == "prompt":
                            open_prompt = True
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
                        elif ev == "w" and web_url:
                            webbrowser.open(web_url)
                            state["notice"] = f"Opened KYOKO Hub at {web_url}"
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
            finally:
                if old_term is not None:
                    import termios
                    termios.tcsetattr(sys.stdin.fileno(), termios.TCSADRAIN, old_term)

            if should_quit:
                break
            if not open_prompt:
                continue

            console.print(f"\n[bold {C_ACCENT}]* KYOKO[/bold {C_ACCENT}] [dim](/add /mode /pause /resume /remove /category /limit /alt /seq /rss /search /pair /clear /web /quit)[/dim]")
            if open_prompt == "add ":
                console.print("[dim]Paste magnet URI, info hash, or .torrent path:[/dim]")
            try:
                raw = console.input(f"[bold {C_ACCENT}]❯ [/bold {C_ACCENT}]").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if raw and _handle_slash_command(manager, raw, open_prompt, state, web_url, api_port, api_token):
                break
    except KeyboardInterrupt:
        pass
