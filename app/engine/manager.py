"""Manager mixin barrel module.

Mixins live in dedicated submodules under ``app.engine.manager_*`` for maintainability;
this module re-exports them so existing imports remain stable.
"""

from app.core.config import (  # noqa: F401
    CONFIG,
    load_history,
    save_history,
    save_settings,
)
from app.engine.manager_common import (  # noqa: F401
    _MAX_RSS_FEEDS,
    _MAX_RSS_SEEN,
    _SECRET_FILENAMES,
    _SECRET_SUFFIXES,
    _WIN_RESERVED_NAMES,
    _chmod_private,
    _harden_downloaded_files,
    _is_blocked_system_dir,
    _is_safe_torrent_store_path,
    _is_state_secret_or_dotfile,
    _is_strict_child,
    _is_unsafe_clear_dir,
    _make_torrent_job_dir,
    _parse_batch_inputs_safe,
    _redact_settings_for_view,
    _sanitize_imported_records,
    _validate_category_name,
)
from app.engine.manager_history import HistoryUploadsMixin  # noqa: F401
from app.engine.manager_jobs_batch import JobsBatchMixin  # noqa: F401
from app.engine.manager_jobs_control import JobsControlMixin  # noqa: F401
from app.engine.manager_monitor import MonitorMixin  # noqa: F401
from app.engine.manager_rss import RssSecurityMixin  # noqa: F401
from app.engine.manager_settings import SettingsQueueMixin  # noqa: F401

__all__ = [
    "SettingsQueueMixin",
    "JobsControlMixin",
    "JobsBatchMixin",
    "MonitorMixin",
    "HistoryUploadsMixin",
    "RssSecurityMixin",
]
