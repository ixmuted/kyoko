import base64
import os
import tempfile
import types
import unittest
from unittest.mock import patch

from app.core.config import CONFIG
from app.engine.factory import Aria2Engine, create_engine
from app.engine.libtorrent import (
    DHT_BOOTSTRAP_NODES,
    LibtorrentEngine,
    build_speed_settings_pack,
)

class _FakeFileStorage:
    def num_files(self):
        return 1

    def file_path(self, i):
        return "video.mkv"

    def file_size(self, i):
        return 1000

class _FakeTorrentInfo:
    def files(self):
        return _FakeFileStorage()

    def num_files(self):
        return 1

class _FakePeer:
    ip = ("1.2.3.4", 6881)
    down_speed = 50000
    up_speed = 10000
    progress = 1.0

class _FakeStatus:
    state = 3
    paused = False
    error = ""
    total_wanted = 1000
    total_wanted_done = 500
    all_time_upload = 200
    download_rate = 50000
    upload_rate = 10000
    num_peers = 12
    num_seeds = 4
    name = "Sample Release"
    is_finished = False
    is_seeding = False
    save_path = "/tmp/dl"

class _FakeHandle:
    def __init__(self, params):
        self.params = params
        self.paused = False
        self.trackers_added = []
        self.dl_limit = 0
        self.ul_limit = 0
        self.sequential = False
        self.prios = [4]

    def is_valid(self):
        return True

    def info_hash(self):
        return "a" * 40

    def status(self):
        st = _FakeStatus()
        st.paused = self.paused
        return st

    def add_tracker(self, t):
        self.trackers_added.append(t)

    def trackers(self):
        return [{"url": "udp://tracker.example:6969/announce"}]

    def set_download_limit(self, v):
        self.dl_limit = v

    def set_upload_limit(self, v):
        self.ul_limit = v

    def set_sequential_download(self, v):
        self.sequential = bool(v)

    def torrent_file(self):
        return _FakeTorrentInfo()

    def file_progress(self):
        return [500]

    def get_file_priorities(self):
        return self.prios

    def prioritize_files(self, prios):
        self.prios = list(prios)

    def get_peer_info(self):
        return [_FakePeer()]

    def pause(self):
        self.paused = True

    def resume(self):
        self.paused = False

    def need_save_resume_data(self):
        return True

    def write_resume_data_buf(self):
        return b"fastresume-data"

class _FakeSession:
    def __init__(self, pack):
        self.pack = dict(pack)
        self.handles = []
        self.applied = []
        self.removed = []

    def add_torrent(self, params):
        h = _FakeHandle(params)
        self.handles.append(h)
        return h

    def apply_settings(self, patch_d):
        self.applied.append(dict(patch_d))

    def remove_torrent(self, h):
        self.removed.append(h)

    def pause(self):
        for h in self.handles:
            h.pause()

    def resume(self):
        for h in self.handles:
            h.resume()

    def save_state(self):
        return {"dht": True}

    def load_state(self, data):
        self.loaded = data

def _make_fake_lt():
    mod = types.SimpleNamespace()
    mod.__version__ = "2.0.10"
    mod.torrent_status = types.SimpleNamespace(seeding=5, finished=4, queued_for_checking=0)
    mod.session = _FakeSession
    mod.parse_magnet_uri = lambda uri: {"url": uri}
    mod.torrent_info = lambda d: _FakeTorrentInfo()
    mod.bdecode = lambda b: {"raw": b}
    mod.bencode = lambda d: b"state"
    return mod

class TestLibtorrentEngine(unittest.TestCase):
    def test_speed_settings_pack_defaults(self):
        pack = build_speed_settings_pack({"max_parallel": 4, "max_peers": "auto", "disk_cache_mb": 64})
        self.assertGreaterEqual(pack["connections_limit"], 500)
        self.assertTrue(pack["dont_count_slow_torrents"])
        self.assertTrue(pack["close_redundant_connections"])
        self.assertFalse(pack["smooth_connects"])
        self.assertTrue(pack["enable_upnp"])
        self.assertTrue(pack["enable_natpmp"])
        self.assertTrue(pack["announce_to_all_trackers"])
        self.assertTrue(pack["announce_to_all_tiers"])
        self.assertIn("dht.libtorrent.org:25401", pack["dht_bootstrap_nodes"])
        self.assertEqual(pack["dht_bootstrap_nodes"], DHT_BOOTSTRAP_NODES)

    def test_create_engine_fallback(self):
        with patch("app.engine.factory.is_libtorrent_available", return_value=False):
            self.assertIsInstance(create_engine({"engine_backend": "auto"}, auto_install=False), Aria2Engine)
        with patch("app.engine.factory.is_libtorrent_available", return_value=True):
            self.assertIsInstance(create_engine({"engine_backend": "aria2"}, auto_install=False), Aria2Engine)
            self.assertIsInstance(create_engine({"engine_backend": "auto"}, auto_install=False), LibtorrentEngine)

    def test_full_rpc_lifecycle(self):
        orig_state = CONFIG["STATE_DIR"]
        with tempfile.TemporaryDirectory() as tmp:
            CONFIG["STATE_DIR"] = tmp
            try:
                eng = LibtorrentEngine(lt_module=_make_fake_lt())
                eng.start(settings={"max_parallel": 4})

                ver = eng.rpc("aria2.getVersion")
                self.assertIn("libtorrent", ver["version"])

                gid = eng.rpc("aria2.addUri", [["magnet:?xt=urn:btih:" + "a" * 40], {"dir": tmp, "bt-tracker": "udp://t1:6969,udp://t2:6969"}])
                st = eng.rpc("aria2.tellStatus", [gid])
                self.assertEqual(st["status"], "active")
                self.assertEqual(st["totalLength"], "1000")
                self.assertEqual(st["completedLength"], "500")
                self.assertEqual(st["numSeeders"], "4")
                self.assertEqual(st["bittorrent"]["info"]["name"], "Sample Release")

                peers = eng.rpc("aria2.getPeers", [gid])
                self.assertEqual(peers[0]["ip"], "1.2.3.4")

                eng.rpc("aria2.changeOption", [gid, {"max-download-limit": "2M", "bt-prioritize-piece": "head=5M"}])
                eng.rpc("aria2.changeGlobalOption", [{"max-overall-download-limit": "10M", "max-concurrent-downloads": "6"}])
                self.assertEqual(eng.session.applied[-1]["download_rate_limit"], 10 * 1024 * 1024)

                eng.rpc("aria2.forcePause", [gid])
                self.assertEqual(eng.rpc("aria2.tellStatus", [gid])["status"], "paused")
                self.assertTrue(os.path.isfile(os.path.join(tmp, "engine", "fastresume", f"{gid}.fastresume")))

                eng.rpc("aria2.unpause", [gid])
                self.assertEqual(eng.rpc("aria2.tellStatus", [gid])["status"], "active")

                mc = eng.multicall([("aria2.tellStatus", [gid])])
                self.assertEqual(mc[0][0]["gid"], gid)

                b64 = base64.b64encode(b"fake-torrent").decode("ascii")
                gid2 = eng.rpc("aria2.addTorrent", [b64, [], {"dir": tmp}])
                self.assertEqual(eng.rpc("aria2.getFiles", [gid2])[0]["length"], "1000")

                eng.rpc("aria2.forceRemove", [gid])
                eng.stop()
                self.assertTrue(os.path.isfile(os.path.join(tmp, "engine", "sessions", "lt_session.state")))
            finally:
                CONFIG["STATE_DIR"] = orig_state

    def test_fastresume_reload_by_infohash(self):
        orig_state = CONFIG["STATE_DIR"]
        with tempfile.TemporaryDirectory() as tmp:
            CONFIG["STATE_DIR"] = tmp
            try:
                eng = LibtorrentEngine(lt_module=_make_fake_lt())
                eng.start(settings={"max_parallel": 4})
                ih = "a" * 40
                gid = eng.rpc("aria2.addUri", [[f"magnet:?xt=urn:btih:{ih}"], {"dir": tmp}])
                eng.rpc("aria2.forcePause", [gid])
                self.assertTrue(os.path.isfile(os.path.join(tmp, "engine", "fastresume", f"{ih}.fastresume")))

                eng2 = LibtorrentEngine(lt_module=_make_fake_lt())
                eng2.start(settings={"max_parallel": 4})
                eng2.rpc("aria2.addUri", [[f"magnet:?xt=urn:btih:{ih}"], {"dir": tmp}])
                loaded_params = eng2.session.handles[-1].params
                self.assertEqual(loaded_params.get("resume_data"), b"fastresume-data")
            finally:
                CONFIG["STATE_DIR"] = orig_state

    def test_settings_schema_normal_vs_advanced(self):
        from app.ui.pages.settings import SECTIONS as SETTINGS_SCHEMA
        rows = {r[0]: r[4] for sec in SETTINGS_SCHEMA for r in sec["rows"]}
        self.assertIn("engine_backend", rows)
        self.assertFalse(rows["engine_backend"].get("adv", False))
        for k in ("enable_upnp", "enable_natpmp", "announce_to_all_trackers"):
            self.assertIn(k, rows)
            self.assertTrue(rows[k].get("adv", False))

    def test_invalid_and_shared_handles_do_not_crash(self):
        orig_state = CONFIG["STATE_DIR"]
        with tempfile.TemporaryDirectory() as tmp:
            CONFIG["STATE_DIR"] = tmp
            try:
                eng = LibtorrentEngine(lt_module=_make_fake_lt())
                eng.start(settings={"max_parallel": 4})
                ih = "a" * 40
                gid1 = eng.rpc("aria2.addUri", [[f"magnet:?xt=urn:btih:{ih}"], {"dir": tmp}])
                gid2 = eng.rpc("aria2.addUri", [[f"magnet:?xt=urn:btih:{ih}"], {"dir": tmp}])
                # Removing one gid sharing the same infohash must not call session.remove_torrent
                removed_before = len(getattr(eng.session, "removed", []))
                eng.rpc("aria2.forceRemove", [gid1])
                self.assertEqual(len(getattr(eng.session, "removed", [])), removed_before)
                # Simulate an invalidated handle remaining in _handles (libtorrent:20)
                h2 = eng._handles[gid2]
                h2.is_valid = lambda: False
                def _boom(*_a, **_kw):
                    raise RuntimeError("invalid torrent handle used [libtorrent:20]")
                h2.pause = _boom
                h2.resume = _boom
                h2.status = _boom
                self.assertEqual(eng.rpc("aria2.forcePause", [gid2]), gid2)
                self.assertNotIn(gid2, eng._handles)
                eng._handles[gid2] = h2
                with self.assertRaisesRegex(RuntimeError, "not found"):
                    eng.rpc("aria2.unpause", [gid2])
                eng._handles[gid2] = h2
                with self.assertRaisesRegex(RuntimeError, "not found"):
                    eng.rpc("aria2.tellStatus", [gid2])
            finally:
                CONFIG["STATE_DIR"] = orig_state

if __name__ == "__main__":
    unittest.main()
