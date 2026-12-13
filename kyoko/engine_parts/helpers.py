# kyoko/engine_parts/helpers.py — Shared engine constants and query matchers.

import re

# Settings baked into the aria2c command line / HTTP listener at launch.
ENGINE_RESTART_KEYS = {
    "disk_cache_mb", "file_allocation", "max_connections_per_server", "split_count", "min_split_size",
    "bt_max_open_files", "bt_request_peer_speed_limit", "piece_retry_wait", "max_tries", "connect_timeout",
    "tracker_timeout", "user_agent", "optimize_concurrent_downloads", "save_metadata", "check_integrity",
    "allow_overwrite", "reuse_uri", "enable_dht6",
}
SERVER_RESTART_KEYS = {"lan_enabled", "lan_port"}


def _regex_or_words(query):
    """Always-on search matcher: valid regex matches as regex, otherwise (or additionally) every word must appear."""
    q = str(query or "").strip()
    if not q:
        return lambda text: True
    try:
        rx = re.compile(q, re.IGNORECASE)
    except re.error:
        rx = None
    toks = [t for t in re.split(r"[\s._\-/]+", q.lower()) if t]

    def _m(text):
        t = str(text or "")
        if rx is not None and rx.search(t):
            return True
        low = t.lower()
        return all(k in low for k in toks)
    return _m


def _plain_query(q):
    """Strip regex metacharacters so remote indexes get a plain keyword query."""
    return re.sub(r"\s+", " ", re.sub(r"[\\^$.*+?()\[\]{}|]", " ", str(q or ""))).strip() or str(q or "")

