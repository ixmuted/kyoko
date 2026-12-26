import threading
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from app.core.config import (
    IN_COLAB,
    CONFIG,
    load_settings,
    load_history,
)
from app.engine.aria2 import Aria2Engine
from app.engine.libtorrent import LibtorrentEngine, is_libtorrent_available
from app.engine.dispatch import dispatch_api
from app.engine.helpers import (
    ENGINE_RESTART_KEYS,
    SERVER_RESTART_KEYS,
    DriveZipMixin,
    _regex_or_words,
    _plain_query,
    effective_proxy_url,
)
from app.engine.manager import (
    SettingsQueueMixin,
    JobsBatchMixin,
    JobsControlMixin,
    MonitorMixin,
    HistoryUploadsMixin,
    RssSecurityMixin,
)
from app.engine.search import SearchCoreMixin, SearchCustomMixin


def create_engine(settings=None, auto_install=True, log_fn=None):
    """Select LibtorrentEngine (auto-installing if needed), falling back to Aria2Engine safely."""
    cfg = dict(settings or {})
    pref = str(cfg.get("engine_backend") or "libtorrent").strip().lower()
    if pref in ("auto", "libtorrent"):
        if not is_libtorrent_available() and auto_install:
            from app.core.config import ensure_libtorrent_installed
            ensure_libtorrent_installed(log_fn=log_fn)
        if is_libtorrent_available():
            return LibtorrentEngine()
        eff_proxy = effective_proxy_url(cfg)
        anon_active = bool(cfg.get("anonymous_mode", False)) or bool(cfg.get("privacy_mask_ip", False))
        socks_active = eff_proxy.lower().startswith("socks")
        if anon_active or socks_active:
            msg = (
                "Refusing silent fallback to aria2c while anonymity/privacy mode or SOCKS proxy is active. "
                "Install python-libtorrent or disable anonymous mode / SOCKS proxy explicitly."
            )
            if log_fn:
                try:
                    log_fn(msg)
                except Exception:
                    pass
            raise RuntimeError(msg)
    return Aria2Engine()


class ParallelTorrentManager(
    SettingsQueueMixin,
    JobsBatchMixin,
    JobsControlMixin,
    MonitorMixin,
    DriveZipMixin,
    SearchCoreMixin,
    SearchCustomMixin,
    HistoryUploadsMixin,
    RssSecurityMixin,
):
    """Coordinates concurrent torrent downloads with persistent state, search, Drive sync, and safety scans."""

    def __init__(self, engine, trackers, settings=None):
        self.engine = engine
        self._trackers = list(trackers or [])
        self._trackers_csv_override = None
        self.settings = dict(settings or load_settings())

        self.max_parallel = int(self.settings.get("max_parallel", 4))
        self.speed_limit = str(self.settings.get("dl_limit", "0"))
        self.ul_limit = str(self.settings.get("ul_limit", "0"))
        self.alt_speed_enabled = bool(self.settings.get("alt_speed_enabled", False))
        self.sequential = bool(self.settings.get("sequential", False))
        self.auto_drive = bool(self.settings.get("auto_drive", False)) if IN_COLAB else False

        self.lock = threading.RLock()
        self.jobs = OrderedDict()
        self.speed_history = deque(maxlen=60)
        self.ul_history = deque(maxlen=60)
        self.peak_agg_speed = 0
        self.session_dl_bytes = 0
        self.session_ul_bytes = 0
        self.stop_event = threading.Event()
        self.io_pool = ThreadPoolExecutor(max_workers=CONFIG["MAX_IO_WORKERS"])
        self._last_queue_save = 0.0
        self._rss_seen = OrderedDict()
        self._last_rss_poll = 0.0
        self._last_sched_check = 0.0
        self.logs = deque(maxlen=100)
        self.history = load_history()
        self._storage_used = 0
        self._last_storage_scan = 0.0
        self._search_cache = {}
        self._search_cache_lock = threading.Lock()
        self._log("info", "KYOKO engine initialized")

        # Restore unfinished transfers (resolving/downloading/queued/paused) across restarts; completed transfers stay in Library (/history).
        self._restore_queue()

        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

    @property
    def trackers(self):
        return self._trackers

    @trackers.setter
    def trackers(self, value):
        self._trackers = list(value or [])
        self._trackers_csv_override = None

    @property
    def trackers_csv(self):
        if self._trackers_csv_override is not None:
            return self._trackers_csv_override
        src_list = self._trackers or list(CONFIG.get("FALLBACK_TRACKERS") or [])
        return ",".join(str(t).strip() for t in src_list if str(t).strip())

    @trackers_csv.setter
    def trackers_csv(self, value):
        self._trackers_csv_override = str(value or "")

    def shutdown(self):
        self.stop_event.set()
        wake_ev = getattr(self, "_wake_event", None)
        if wake_ev is not None:
            wake_ev.set()
        mt = getattr(self, "monitor_thread", None)
        if mt is not None and mt.is_alive() and mt is not threading.current_thread():
            try:
                mt.join(timeout=3.0)
            except Exception:
                pass
        self._persist_queue(force=True)
        sp = getattr(self, "_search_pool", None)
        if sp is not None:
            try:
                sp.shutdown(wait=False, cancel_futures=True)
            except TypeError:
                sp.shutdown(wait=False)
            except Exception:
                pass
            self._search_pool = None
        self.io_pool.shutdown(wait=False)
