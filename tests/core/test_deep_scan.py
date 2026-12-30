import io
import os
import struct
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from app.core import config as cfg_mod
from app.core import deep_scan as ds
from app.core import guards
from app.core import security
from app.engine.helpers import normalize_speed_limit
from app.engine.manager_common import _redact_settings_for_view
from app.ui.pages import docs as docs_page
from app.ui.pages import settings as settings_page


class DeepScanTests(unittest.TestCase):
    def test_limits_and_ceilings(self):
        self.assertEqual(ds.MAX_SCAN_FILES, 10_000)
        self.assertEqual(guards.MAX_SPEED_BPS, 10 * 1024 * 1024 * 1024)
        self.assertEqual(guards.MAX_LIBTORRENT_RATE_BPS, 2_000_000_000)
        self.assertEqual(guards.MAX_SEARCH_PER_DAY, 100_000)
        self.assertEqual(guards.MAX_SEARCH_PER_MIN, 5_000)
        self.assertEqual(guards.MAX_API_PER_DAY, 1_000_000)
        self.assertEqual(normalize_speed_limit("1 GB/s"), "1G")
        self.assertEqual(normalize_speed_limit("10GB"), "10G")
        with self.assertRaises(ValueError):
            normalize_speed_limit("11 GB/s")

    def test_pe_entropy_packer_and_imports(self):
        # Craft a minimal valid PE header with a UPX0 section and suspicious API strings.
        pe = bytearray(0x400)
        pe[0:2] = b"MZ"
        struct.pack_into("<I", pe, 0x3C, 0x80)
        pe[0x80:0x84] = b"PE\x00\x00"
        struct.pack_into("<H", pe, 0x84 + 2, 1)  # 1 section
        struct.pack_into("<H", pe, 0x84 + 16, 0xE0)  # Optional header size (PE32)
        struct.pack_into("<H", pe, 0x84 + 20, 0x10B)  # PE32 magic
        sec_off = 0x84 + 20 + 0xE0
        pe[sec_off:sec_off + 4] = b"UPX0"
        struct.pack_into("<I", pe, sec_off + 16, 0x100)  # SizeOfRawData
        struct.pack_into("<I", pe, sec_off + 20, 0x200)  # PointerToRawData
        struct.pack_into("<I", pe, sec_off + 36, 0xE0000020)  # RWX
        raw = bytes((i * 73 + 41) & 0xFF for i in range(0x100))
        pe[0x200:0x300] = raw
        pe[0x300:0x360] = b"VirtualAllocEx\x00WriteProcessMemory\x00CreateRemoteThread\x00"
        findings = ds.inspect_pe_bytes(bytes(pe), "evil.exe", level="normal")
        reasons = " ".join(f["reason"] for f in findings).lower()
        self.assertIn("upx", reasons)
        self.assertIn("injection", reasons)
        self.assertIn("unsigned", reasons)

        # Also test a non-packer 4096-byte executable section with high entropy
        pe2 = bytearray(0x1400)
        pe2[0:2] = b"MZ"
        struct.pack_into("<I", pe2, 0x3C, 0x80)
        pe2[0x80:0x84] = b"PE\x00\x00"
        struct.pack_into("<H", pe2, 0x84 + 2, 1)
        struct.pack_into("<H", pe2, 0x84 + 16, 0xE0)
        struct.pack_into("<H", pe2, 0x84 + 20, 0x10B)
        pe2[sec_off:sec_off + 5] = b".text"
        struct.pack_into("<I", pe2, sec_off + 16, 4096)
        struct.pack_into("<I", pe2, sec_off + 20, 0x200)
        struct.pack_into("<I", pe2, sec_off + 36, 0x60000020)
        pe2[0x200:0x1200] = os.urandom(4096)
        f2 = ds.inspect_pe_bytes(bytes(pe2), "packed.exe", level="strict")
        self.assertTrue(any("entropy" in x["reason"].lower() for x in f2))

    def test_apk_manifest_permission_combo(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr(
                "AndroidManifest.xml",
                "android.permission.RECEIVE_SMS android.permission.READ_SMS "
                "android.permission.BIND_ACCESSIBILITY_SERVICE android.permission.REQUEST_INSTALL_PACKAGES",
            )
            zf.writestr("classes.dex", b"dex\n035\x00DexClassLoader")
        buf.seek(0)
        with zipfile.ZipFile(buf, "r") as zf:
            findings = ds.inspect_apk_zip(zf, "app.apk", level="normal")
        joined = " ".join(f["reason"] for f in findings).lower()
        self.assertTrue("sms" in joined or "accessibility" in joined or "install" in joined)

    def test_office_ooxml_and_legacy_ole2_macros(self):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as zf:
            zf.writestr("word/vbaProject.bin", b"AutoOpen Shell")
            zf.writestr("word/embeddings/payload.exe", b"MZ")
        buf.seek(0)
        with zipfile.ZipFile(buf, "r") as zf:
            findings = ds.inspect_office_zip(zf, "invoice.docx", ".docx")
        self.assertTrue(any("macro" in f["reason"].lower() for f in findings))

        ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 32 + b"_VBA_PROJECT_CUR AutoOpen Shell"
        ole_findings = ds.inspect_ole2_bytes(ole, "legacy.doc")
        self.assertTrue(any("macro" in f["reason"].lower() for f in ole_findings))

    def test_pdf_and_script_inspection(self):
        pdf = b"%PDF-1.7\n1 0 obj\n<< /OpenAction << /S /Launch /F (cmd.exe) >> /JavaScript (app.alert) >>\nendobj"
        p_findings = ds.inspect_pdf_bytes(pdf, b"", "doc.pdf", level="normal")
        self.assertTrue(any("launch" in f["reason"].lower() or "javascript" in f["reason"].lower() for f in p_findings))

        ps = b"powershell -enc SQBFAFgAIAAoAE4AZQB3AC0ATwBiAGoAZQBjAHQAIABOAGUAdAAuAFcAZQBiAEMAbABpAGUAbgB0ACkALgBEAG8AdwBuAGwAbwBhAGQAUwB0AHIAaQBuAGcA"
        s_findings = ds.inspect_script_bytes(ps, "dropper.ps1")
        self.assertTrue(any(f["category"] == "script" for f in s_findings))

    def test_tar_traversal_and_zip_bomb_and_bait(self):
        with tempfile.TemporaryDirectory() as td:
            tp = Path(td) / "bad.tar"
            with tarfile.open(tp, "w") as tf:
                info = tarfile.TarInfo(name="../escape.exe")
                data = b"hello"
                info.size = len(data)
                tf.addfile(info, io.BytesIO(data))
            t_findings = ds.inspect_tar_archive(
                tp, "bad.tar", security._check_filename_indicators, set(), False
            )
            self.assertTrue(any("traversal" in f["reason"].lower() or "path" in f["reason"].lower() for f in t_findings))

            # Zip bomb ratio check (>50MB uncompressed with >100:1 ratio)
            class _FakeInfo:
                filename = "huge.bin"
                file_size = 120 * 1024 * 1024
                compress_size = 200 * 1024
                flag_bits = 0
            class _FakeZip:
                def infolist(self):
                    return [_FakeInfo()]
            zb = ds.check_zip_bomb(_FakeZip(), "bomb.zip")
            self.assertTrue(any("bomb" in f["reason"].lower() or "ratio" in f["reason"].lower() for f in zb))

            readme = Path(td) / "README.txt"
            readme.write_text("Password: 1234 to extract archive", encoding="utf-8")
            enc_zip = Path(td) / "pack.zip"
            enc_zip.write_bytes(b"PK\x03\x04")
            bait = ds.check_readme_password_bait([readme, enc_zip], has_encrypted_archive=True)
            self.assertTrue(bait)

            fake_movie = Path(td) / "Movie.2026.1080p.exe"
            fake_movie.write_bytes(b"MZ" + b"\x00" * 100)
            mbait = ds.check_media_bait_mismatch("Movie 2026 1080p BluRay", [fake_movie])
            self.assertTrue(mbait)

    def test_protection_levels_and_defender_clamav_mocks(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "setup.exe"
            p.write_bytes(b"MZ" + b"\x00" * 200)
            res_normal = security.scan_path_security(str(p), level="normal", include_hash=True)
            res_strict = security.scan_path_security(str(p), level="strict", include_hash=True)
            self.assertEqual(res_normal["protection_level"], "normal")
            self.assertEqual(res_strict["protection_level"], "strict")
            self.assertTrue(len(res_normal["sha256"]) == 64)
            self.assertTrue(len(res_normal["sha512"]) == 128)
            self.assertTrue(res_strict["risk_score"] <= res_normal["risk_score"])

            fake_proc = mock.Mock(returncode=2, stdout="Threat : Trojan:Win32/Test\n", stderr="")
            with mock.patch.object(ds, "_find_windows_defender", return_value="MpCmdRun.exe"), \
                 mock.patch.object(ds.subprocess, "run", return_value=fake_proc):
                ran, findings = ds.scan_with_windows_defender(p)
                self.assertTrue(ran)
                self.assertTrue(findings and findings[0]["category"] == "antivirus")

            fake_clam = mock.Mock(returncode=1, stdout=f"{p}: Eicar-Test-Signature FOUND\n", stderr="")
            with mock.patch.object(ds.shutil, "which", return_value="/usr/bin/clamscan"), \
                 mock.patch.object(ds.subprocess, "run", return_value=fake_clam):
                ran, findings = ds.scan_with_clamav(p)
                self.assertTrue(ran)
                self.assertTrue(findings and "Eicar" in findings[0]["reason"])

    def test_hash_reputation_disabled_by_default_and_under_anon(self):
        digest = "a" * 64
        with mock.patch("app.core.security.open_safe_external_url") as m_open:
            self.assertEqual(ds.lookup_hash_reputation(digest, {}), ([], []))
            self.assertEqual(
                ds.lookup_hash_reputation(digest, {"online_hash_reputation": True, "anonymous_mode": True}),
                ([], []),
            )
            self.assertEqual(
                ds.lookup_hash_reputation(digest, {"online_hash_reputation": True, "privacy_kill_switch": True}),
                ([], []),
            )
            m_open.assert_not_called()

    def test_api_keys_encrypted_list_and_redacted_and_docs_disclosures(self):
        self.assertIn("virustotal_api_key", cfg_mod._SENSITIVE_SETTINGS_KEYS)
        self.assertIn("malwarebazaar_api_key", cfg_mod._SENSITIVE_SETTINGS_KEYS)
        redacted = _redact_settings_for_view({"virustotal_api_key": "secret123", "malwarebazaar_api_key": "mbsecret"})
        self.assertEqual(redacted["virustotal_api_key"], "********")
        self.assertEqual(redacted["malwarebazaar_api_key"], "********")

        priv_html = docs_page.render_privacy_page()
        sec_html = docs_page.render_security_page()
        self.assertIn("CIRCL Hashlookup", priv_html)
        self.assertIn("VirusTotal", priv_html)
        self.assertIn("MalwareBazaar", priv_html)
        self.assertIn("offline by default", priv_html.lower())
        self.assertIn("Windows Defender", sec_html)
        self.assertIn("10,000 files", sec_html)

        privacy_sec = next(s for s in settings_page.SECTIONS if s["id"] == "privacy")
        rows = {r[0]: r for r in privacy_sec["rows"]}
        self.assertTrue(rows["online_hash_reputation"][4].get("adv"))
        self.assertTrue(rows["virustotal_api_key"][4].get("adv"))
        self.assertTrue(rows["malwarebazaar_api_key"][4].get("adv"))
        self.assertFalse(rows["deep_content_scan"][4].get("adv", False))
        # Exact protection level option keys preserved
        opts = [k for k, _ in rows["security_protection_level"][4]["options"]]
        self.assertEqual(opts, ["off", "normal", "strict"])

    def test_malware_flagging_and_confirm_wiring(self):
        # Verify Web complete/error rows show malware-flag and bulk resume handles cancel
        wq_js = Path("app/ui/scripts/assets/workstation_queue.js").read_text(encoding="utf-8")
        self.assertGreaterEqual(wq_js.count("malware-flag"), 3)
        wd_js = Path("app/ui/scripts/assets/workstation_drawers.js").read_text(encoding="utf-8")
        self.assertIn("if (r && r.cancelled) return;", wd_js)
        # Verify Python completion scan runs unconditionally (not gated on native AV availability)
        mon_py = Path("app/engine/manager_monitor.py").read_text(encoding="utf-8")
        self.assertIn("kyoko-scan-end-", mon_py)
        # Verify Python manual scan flags high-risk transfers
        rss_py = Path("app/engine/manager_rss.py").read_text(encoding="utf-8")
        self.assertIn("Manual scan flagged transfer:", rss_py)
        # Verify Android confirmed Resume All resumes flagged IDs and refreshes after manual scan
        root_kt = Path("android/app/src/main/java/com/kyoko/app/ui/KyokoAppRoot.kt").read_text(encoding="utf-8")
        self.assertIn("flaggedIds.forEach", root_kt)
        dlg_kt = Path("android/app/src/main/java/com/kyoko/app/ui/KyokoAppDialogs.kt").read_text(encoding="utf-8")
        self.assertIn("client.refreshSnapshot()", dlg_kt)


    def test_safety_score_direction_and_directory_hash(self):
        with tempfile.TemporaryDirectory() as td:
            clean_file = Path(td) / "readme.txt"
            clean_file.write_text("Hello world", encoding="utf-8")
            clean_res = security.scan_path_security(str(clean_file), level="normal", include_hash=True)
            self.assertEqual(clean_res["risk_score"], 100)
            self.assertEqual(clean_res["risk"], "clean")

            # Directory scan should populate sha256 from representative file
            dir_res = security.scan_path_security(td, level="normal", include_hash=True)
            self.assertEqual(len(dir_res["sha256"]), 64)
            self.assertEqual(dir_res["risk_score"], 100)

    def test_create_safe_zip_rejects_empty_and_supports_best(self):
        with tempfile.TemporaryDirectory() as td:
            empty_res = security.create_safe_zip([], [td], archive_name="out.zip", compression_level="balanced")
            self.assertFalse(empty_res["ok"])
            self.assertIn("no files", empty_res["error"].lower())

            sample = Path(td) / "a.txt"
            sample.write_text("test data " * 50, encoding="utf-8")
            res = security.create_safe_zip([str(sample)], [td], archive_name="out.zip", compression_level="best")
            self.assertTrue(res["ok"])
            self.assertTrue(Path(res["path"]).exists())
            with zipfile.ZipFile(res["path"], "r") as zf:
                info = zf.getinfo("a.txt")
                self.assertEqual(info.compress_type, zipfile.ZIP_DEFLATED)

    def test_verify_threat_api_key_validation(self):
        # Empty clears key (ok=True); invalid whitespace/control chars rejected
        self.assertTrue(ds.verify_threat_api_key("virustotal", "")["ok"])
        self.assertFalse(ds.verify_threat_api_key("malwarebazaar", "bad key with spaces")["ok"])

        import urllib.error
        err_401 = urllib.error.HTTPError("https://example.com", 401, "Unauthorized", {}, None)
        with mock.patch("app.core.security.open_safe_external_url", side_effect=err_401):
            res_vt = ds.verify_threat_api_key("virustotal", "a" * 32)
            self.assertFalse(res_vt["ok"])
            self.assertIn("invalid", res_vt["error"].lower())

        err_404 = urllib.error.HTTPError("https://example.com", 404, "Not Found", {}, None)
        with mock.patch("app.core.security.open_safe_external_url", side_effect=err_404):
            res_vt2 = ds.verify_threat_api_key("virustotal", "b" * 32)
            self.assertTrue(res_vt2["ok"])

        class _FakeResp:
            def __init__(self, body):
                self._body = body
            def __enter__(self): return self
            def __exit__(self, *a): return False
            def read(self, n=-1): return self._body

        class _FakeOpener:
            def __init__(self, body):
                self._body = body
            def open(self, req, timeout=8):
                return _FakeResp(self._body)

        with mock.patch("app.core.security.validate_safe_external_url", return_value=(True, "https://mb-api.abuse.ch/api/v1/", "")),              mock.patch("urllib.request.build_opener", return_value=_FakeOpener(b'{"query_status":"invalid_auth_key"}')):
            res_mb = ds.verify_threat_api_key("malwarebazaar", "c" * 32)
            self.assertFalse(res_mb["ok"])
            self.assertIn("invalid", res_mb["error"].lower())

        with mock.patch("app.core.security.validate_safe_external_url", return_value=(True, "https://mb-api.abuse.ch/api/v1/", "")),              mock.patch("urllib.request.build_opener", return_value=_FakeOpener(b'{"query_status":"hash_not_found"}')):
            res_mb2 = ds.verify_threat_api_key("malwarebazaar", "d" * 32)
            self.assertTrue(res_mb2["ok"])

if __name__ == "__main__":
    unittest.main()
