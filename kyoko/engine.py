# kyoko/engine.py — Composed ParallelTorrentManager, Aria2Engine, and dispatch_api.

import os
import re
import json
import time
import uuid
import shutil
import base64
import hashlib
import zipfile
import threading
import subprocess
import urllib.parse
import urllib.request
import http.client
import urllib.error
import xml.etree.ElementTree as ET
from collections import deque, OrderedDict
from concurrent.futures import ThreadPoolExecutor

from kyoko.security import (
    scan_path_security, create_safe_zip, get_crypto,
    encrypt_e2ee_vault, decrypt_e2ee_vault,
    validate_safe_external_url, panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SETTINGS, DEFAULT_SHORTCUTS, load_shortcuts, save_shortcuts,
    load_search_history, save_search_history, load_uploads, save_uploads,
    IN_COLAB, CONFIG, colab_drive, fmt_bytes, sanitize_filename,
    get_free_space, is_drive_mounted, find_free_port,
    parse_batch_text_inputs, canonical_uri_key, list_job_files,
    ensure_aria2_installed, load_settings, save_settings,
    list_network_interfaces, load_history, save_history,
    reset_settings_to_defaults,
)
from kyoko.engine_parts.aria2 import Aria2Engine
from kyoko.engine_parts.libtorrent_engine import LibtorrentEngine, is_libtorrent_available


def create_engine(settings=None, auto_install=True, log_fn=None):
    """Select LibtorrentEngine (auto-installing if needed), falling back to Aria2Engine."""
    pref = str((settings or {}).get("engine_backend") or "libtorrent").strip().lower()
    if pref in ("auto", "libtorrent"):
        if not is_libtorrent_available() and auto_install:
            from kyoko.config import ensure_libtorrent_installed
            ensure_libtorrent_installed(log_fn=log_fn)
        if is_libtorrent_available():
            return LibtorrentEngine()
    return Aria2Engine()  # noqa: F401
from kyoko.engine_parts.dispatch import dispatch_api  # noqa: F401
from kyoko.engine_parts.helpers import (
    ENGINE_RESTART_KEYS, SERVER_RESTART_KEYS, _regex_or_words, _plain_query,
)
from kyoko.engine_parts.settings_queue import SettingsQueueMixin
from kyoko.engine_parts.jobs_batch import JobsBatchMixin
from kyoko.engine_parts.jobs_control import JobsControlMixin
from kyoko.engine_parts.monitor import MonitorMixin
from kyoko.engine_parts.drive_zip import DriveZipMixin
from kyoko.engine_parts.search_core import SearchCoreMixin
from kyoko.engine_parts.search_custom import SearchCustomMixin
from kyoko.engine_parts.history_uploads import HistoryUploadsMixin
from kyoko.engine_parts.rss_security import RssSecurityMixin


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
    """Coordinates concurrent aria2c downloads with persistent state, search, Drive sync, and safety scans."""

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
        self.stop_event = threading.Event()
        self.io_pool = ThreadPoolExecutor(max_workers=CONFIG["MAX_IO_WORKERS"])
        self._last_queue_save = 0.0
        self._rss_seen = set()
        self._last_rss_poll = 0.0
        self._last_sched_check = 0.0
        self.logs = deque(maxlen=200)
        self.history = load_history()
        self._storage_used = 0
        self._last_storage_scan = 0.0
        self._search_cache = {}
        self._log("info", "KYOKO engine initialized")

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
        self._persist_queue(force=True)
        self.io_pool.shutdown(wait=False)

