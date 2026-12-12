"""Backward-compatible facade re-exporting kyoko.core symbols."""

from kyoko.core import Aria2Engine, ParallelTorrentManager, dispatch_api

__all__ = ["Aria2Engine", "ParallelTorrentManager", "dispatch_api"]
