# kyoko/engine_parts/libtorrent_features.py — Extended BitTorrent feature helpers for LibtorrentEngine.


class LibtorrentFeaturesMixin:
    """Force recheck/reannounce, super-seeding, sequential, trackers, magnet export, and session stats."""

    def force_recheck(self, gid):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "force_recheck"):
            h.force_recheck()
            return True
        return False

    def force_reannounce(self, gid, seconds=0, tracker_index=-1):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "force_reannounce"):
            h.force_reannounce(seconds, tracker_index)
            return True
        return False

    def set_super_seeding(self, gid, enabled=True):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "super_seeding"):
            h.super_seeding(bool(enabled))
            return True
        return False

    def set_sequential(self, gid, enabled=True):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "set_sequential_download"):
            h.set_sequential_download(bool(enabled))
            return True
        return False

    def set_file_priorities(self, gid, priorities):
        with self._lock:
            h = self._handles.get(gid)
        if h is not None and hasattr(h, "prioritize_files"):
            h.prioritize_files(list(priorities))
            return True
        return False

    def get_trackers(self, gid):
        with self._lock:
            h = self._handles.get(gid)
        if h is None or not hasattr(h, "trackers"):
            return []
        try:
            return list(h.trackers() or [])
        except Exception:
            return []

    def add_trackers(self, gid, urls):
        with self._lock:
            h = self._handles.get(gid)
        if h is None or not hasattr(h, "add_tracker"):
            return 0
        added = 0
        for idx, url in enumerate(urls or []):
            u = str(url or "").strip()
            if not u:
                continue
            try:
                h.add_tracker({"url": u, "tier": idx})
                added += 1
            except Exception:
                pass
        return added

    def export_magnet(self, gid):
        with self._lock:
            h = self._handles.get(gid)
        if h is None or self._lt is None:
            return ""
        if hasattr(self._lt, "make_magnet_uri"):
            try:
                return str(self._lt.make_magnet_uri(h))
            except Exception:
                pass
        try:
            ih = str(h.info_hash()).lower()
            return f"magnet:?xt=urn:btih:{ih}" if ih else ""
        except Exception:
            return ""

    def save_all_resume_data(self):
        saved = 0
        with self._lock:
            items = list(self._handles.items())
        for gid, h in items:
            self._save_resume(gid, h)
            saved += 1
        self._save_session_state()
        return saved

    def get_session_stats(self):
        with self._lock:
            count = len(self._handles)
        stats = {"engine": "libtorrent", "handles": count, "http_fallback_active": self._http_fallback is not None}
        if self.session is not None and hasattr(self.session, "status"):
            try:
                ss = self.session.status()
                stats["dht_nodes"] = int(getattr(ss, "dht_nodes", 0) or 0)
                stats["download_rate"] = int(getattr(ss, "download_rate", 0) or 0)
                stats["upload_rate"] = int(getattr(ss, "upload_rate", 0) or 0)
                stats["num_peers"] = int(getattr(ss, "num_peers", 0) or 0)
                stats["has_incoming_connections"] = bool(getattr(ss, "has_incoming_connections", False))
            except Exception:
                pass
        return stats

    def _fastresume_key(self, gid, handle=None, info_hash=""):
        ih = str(info_hash or "").strip().lower()
        if not ih and handle is not None:
            try: ih = str(handle.info_hash()).lower()
            except Exception: ih = ""
        return ih or gid

    def _load_resume_into_params(self, params, info_hash):
        import os
        ih = str(info_hash or "").strip().lower()
        if not ih or not self._resume_dir:
            return params
        rp = os.path.join(self._resume_dir, f"{ih}.fastresume")
        if not os.path.isfile(rp):
            return params
        try:
            with open(rp, "rb") as fh:
                raw = fh.read()
            if not raw:
                return params
            if hasattr(self._lt, "read_resume_data"):
                rp_obj = self._lt.read_resume_data(raw)
                sp = params["save_path"] if isinstance(params, dict) else getattr(params, "save_path", "")
                if sp:
                    if isinstance(rp_obj, dict): rp_obj["save_path"] = sp
                    else: rp_obj.save_path = sp
                return rp_obj
            if isinstance(params, dict):
                params["resume_data"] = raw
            elif hasattr(params, "resume_data"):
                params.resume_data = raw
        except Exception:
            pass
        return params
