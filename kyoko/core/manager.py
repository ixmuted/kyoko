"""ParallelTorrentManager composing all modular engine mixins."""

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
    scan_path_security,
    create_safe_zip,
    get_crypto,
    encrypt_e2ee_vault,
    decrypt_e2ee_vault,
    validate_safe_external_url,
    panic_wipe_traces,
)
from kyoko.config import (
    DEFAULT_SHORTCUTS,
    load_shortcuts,
    save_shortcuts,
    load_search_history,
    save_search_history,
    load_uploads,
    save_uploads,
    IN_COLAB,
    CONFIG,
    colab_drive,
    fmt_bytes,
    sanitize_filename,
    get_free_space,
    is_drive_mounted,
    find_free_port,
    parse_batch_text_inputs,
    canonical_uri_key,
    list_job_files,
    ensure_aria2_installed,
    load_settings,
    save_settings,
    list_network_interfaces,
    load_history,
    save_history,
    reset_settings_to_defaults,
)

from kyoko.core.aria2 import Aria2Engine
from kyoko.core.history_ops import HistoryOpsMixin
from kyoko.core.monitor import MonitorMixin
from kyoko.core.packaging_ops import PackagingOpsMixin
from kyoko.core.queue_ops import QueueOpsMixin
from kyoko.core.search_ops import SearchOpsMixin
from kyoko.core.settings_ops import SettingsOpsMixin
from kyoko.core.upload_ops import UploadOpsMixin


class ParallelTorrentManager(
    QueueOpsMixin,
    SettingsOpsMixin,
    HistoryOpsMixin,
    UploadOpsMixin,
    SearchOpsMixin,
    PackagingOpsMixin,
    MonitorMixin,
):
    """Coordinates aria2c transfers, persistence, search, packaging, and settings."""


    def __init__(self, engine, trackers, settings=None):
        self.engine = engine
        self.trackers = trackers
        self.trackers_csv = ",".join(trackers)
        self.settings = dict(settings or load_settings())

        self.max_parallel = int(self.settings.get("max_parallel", 4))
        self.speed_limit = str(self.settings.get("dl_limit", "0"))
        self.ul_limit = str(self.settings.get("ul_limit", "0"))
        self.alt_speed_enabled = bool(self.settings.get("alt_speed_enabled", False))
        self.sequential = bool(self.settings.get("sequential", False))
        self.auto_drive = bool(self.settings.get("auto_drive", False))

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

    def shutdown(self):
        self.stop_event.set()
        self._persist_queue(force=True)
        self.io_pool.shutdown(wait=False)

