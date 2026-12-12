"""KYOKO core BitTorrent engine package."""

from kyoko.core.api_dispatch import dispatch_api
from kyoko.core.aria2 import Aria2Engine
from kyoko.core.manager import ParallelTorrentManager

__all__ = ["Aria2Engine", "ParallelTorrentManager", "dispatch_api"]
