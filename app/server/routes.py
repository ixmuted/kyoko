import os
import re
import json
import time
import base64
import urllib.parse
from pathlib import Path

from app.core.config import CONFIG
from app.core.guards import (
    MAX_BATCH_FILES,
    MAX_JSON_BYTES,
    MAX_UPLOAD_BYTES,
    UPLOAD_CHUNK_BYTES,
    check_json_depth,
    cleanup_stale_staging,
    has_disk_headroom,
    has_symlink_component,
    is_valid_host,
    is_within_dir,
    parse_content_length,
    sanitize_batch_id,
    sanitize_upload_name,
)
from app.server.middleware import KyokoHandlerBase

def build_handler_class(server_ref_obj):
    class Handler(KyokoHandlerBase):
        server_ref = server_ref_obj

        def _handle_stream_upload(self):
            ok_rate, retry_s = self.server_ref._check_rate(self._client_ip(), is_search=False)
            if not ok_rate:
                self._send_json({"ok": False, "error": f"Rate limit reached. Wait {retry_s}s.", "retry_after": retry_s}, code=429)
                return
            ok_len, clen, code, err = parse_content_length(self.headers.get("Content-Length"), MAX_UPLOAD_BYTES)
            if not ok_len or clen <= 0:
                self._send_json({"ok": False, "error": err or "Empty or missing Content-Length."}, code=code if not ok_len else 400)
                return
            batch_id = sanitize_batch_id(self.headers.get("X-Kyoko-Batch"))
            if not batch_id:
                self._send_json({"ok": False, "error": "Invalid upload batch ID."}, code=400)
                return
            fname = sanitize_upload_name(self.headers.get("X-Kyoko-Filename"))
            up_base = CONFIG.get("UPLOADS_DIR") or os.path.join(CONFIG["STATE_DIR"], "uploads")
            staging_root = os.path.join(up_base, ".staging")
            cleanup_stale_staging(staging_root)
            batch_dir = os.path.join(staging_root, batch_id)
            if not is_within_dir(batch_dir, staging_root) or has_symlink_component(batch_dir, up_base):
                self._send_json({"ok": False, "error": "Invalid upload path."}, code=400)
                return
            if not has_disk_headroom(staging_root, clen):
                self._send_json({"ok": False, "error": "Not enough free disk space for this upload."}, code=507)
                return
            os.makedirs(batch_dir, exist_ok=True)
            existing = [n for n in os.listdir(batch_dir) if not n.endswith(".part")]
            if len(existing) >= MAX_BATCH_FILES:
                self._send_json({"ok": False, "error": f"Batch exceeds {MAX_BATCH_FILES} files limit."}, code=400)
                return
            dest = os.path.join(batch_dir, fname)
            if not is_within_dir(dest, batch_dir):
                self._send_json({"ok": False, "error": "Invalid filename."}, code=400)
                return
            part = dest + ".part"
            written = 0
            try:
                with open(part, "wb") as f:
                    while written < clen:
                        chunk = self.rfile.read(min(UPLOAD_CHUNK_BYTES, clen - written))
                        if not chunk:
                            raise IOError("Upload stream interrupted before completion.")
                        f.write(chunk)
                        written += len(chunk)
                os.replace(part, dest)
            except Exception as e:
                try:
                    if os.path.exists(part):
                        os.unlink(part)
                except OSError:
                    pass
                self._send_json({"ok": False, "error": str(e)}, code=400)
                return
            self._send_json({"ok": True, "batch_id": batch_id, "name": fname, "size": written}, code=200)

        def do_POST(self):
            if not self._enforce_ip():
                return
            st = self.server_ref._get_settings()
            if not is_valid_host(self.headers.get("Host", ""), lan_enabled=bool(st.get("lan_enabled", False)), ip_checker=self.server_ref._is_ip_allowed):
                self.server_ref.audit("BLOCKED_HOST", f"Host={self.headers.get('Host','')} from {self._client_ip()}")
                self._send_json({"ok": False, "error": "Forbidden host header."}, code=403)
                return
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)

            if not self._is_valid_origin():
                self.server_ref.audit("BLOCKED_ORIGIN", f"Origin={self.headers.get('Origin','')} from {self._client_ip()}")
                self._send_json({"ok": False, "error": "Forbidden origin."}, code=403)
                return

            ok_lock, lock_s = self.server_ref._check_auth_lockout(self._client_ip())
            if not ok_lock:
                self._send_json({"ok": False, "error": f"Too many failed attempts. Wait {lock_s}s.", "retry_after": lock_s}, code=429)
                return
            if not self._is_authorized(qs):
                self.server_ref._record_auth_failure(self._client_ip())
                self.server_ref.audit("UNAUTHORIZED_API", f"{self._client_ip()} -> {parsed.path}")
                self._send_json({"ok": False, "error": "Unauthorized. Check your KYOKO API token."}, code=401)
                return
            self.server_ref._clear_auth_failures(self._client_ip())

            endpoint = parsed.path.lstrip("/")
            if endpoint in ("api/upload_file", "upload_file"):
                self._handle_stream_upload()
                return

            ok_len, clen, code, err = parse_content_length(self.headers.get("Content-Length"), MAX_JSON_BYTES)
            if not ok_len:
                self._send_json({"ok": False, "error": err}, code=code)
                return

            raw = self.rfile.read(clen) if clen > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                self._send_json({"ok": False, "error": "Invalid JSON payload."}, code=400)
                return
            if not check_json_depth(payload):
                self._send_json({"ok": False, "error": "JSON payload too deeply nested or large."}, code=400)
                return
            is_search = endpoint in ("api/action", "action") and (payload or {}).get("action") == "search"
            ok_rate, retry_s = self.server_ref._check_rate(self._client_ip(), is_search=is_search)
            if not ok_rate:
                self.server_ref.audit("RATE_LIMIT", f"{self._client_ip()} ({'search' if is_search else 'api'})")
                self._send_json(
                    {"ok": False, "error": f"Rate limit reached. Please wait {retry_s}s and try again.", "retry_after": retry_s},
                    code=429,
                )
                return

            if endpoint in ("api/rotate_token", "rotate_token"):
                new_tok = self.server_ref.rotate_token()
                self._send_json({"ok": True, "token": new_tok}, code=200, set_cookie=True)
                return

            if endpoint in ("api/security_logs", "security_logs"):
                logs = self.server_ref.get_security_logs()
                self._send_json({"ok": True, "logs": logs, "entries": logs}, code=200)
                return

            if endpoint in ("api/security_info", "security_info"):
                st = self.server_ref._get_settings()
                pub = self.server_ref.crypto.get_public_info()
                self._send_json({
                    "ok": True,
                    "token_length": len(self.server_ref.token),
                    "token_preview": self.server_ref.token[:8] + "..." + self.server_ref.token[-8:],
                    "token_full": self.server_ref.token,
                    "bind_host": self.server_ref.bind_host,
                    "port": self.server_ref.port,
                    "lan_enabled": bool(st.get("lan_enabled", False)),
                    "search_rate_limit": int(st.get("search_rate_limit", 1000)),
                    "api_rate_limit": int(st.get("api_rate_limit", 5000)),
                    "crypto": pub,
                }, code=200)
                return

            if endpoint in ("api/rotate_rsa", "rotate_rsa"):
                info = self.server_ref.rotate_rsa()
                self._send_json({"ok": True, "crypto": info}, code=200)
                return

            if not self.server_ref.api_handler:
                self._send_json({"ok": False, "error": "API disabled."}, code=503)
                return

            try:
                res = self.server_ref.api_handler(endpoint, payload)
            except Exception as e:
                res = {"ok": False, "error": str(e)}
            self._send_json(res, code=200)

        def _resolve_download(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            if not self._is_authorized(qs):
                return ("forbidden", None)
            b64_path = (qs.get("p") or [""])[0]
            if not b64_path:
                return ("bad_request", None)
            try:
                pad = "=" * (-len(b64_path) % 4)
                raw_path = base64.urlsafe_b64decode(b64_path + pad).decode("utf-8")
            except Exception:
                return ("bad_request", None)

            real_target = os.path.realpath(raw_path)
            allowed_prefixes = [
                os.path.realpath(str(self.server_ref.work_dir or CONFIG["WORK_DIR"])) + os.sep,
            ]
            for cfg_key in ("TMP_ZIPS_DIR", "UPLOADS_DIR"):
                d = CONFIG.get(cfg_key)
                if d:
                    allowed_prefixes.append(os.path.realpath(str(d)) + os.sep)
            if not any(real_target.startswith(pref) for pref in allowed_prefixes):
                self.server_ref.audit("PATH_TRAVERSAL_BLOCKED", f"{self._client_ip()} tried {raw_path}")
                return ("forbidden", None)
            if not os.path.isfile(real_target):
                return ("not_found", None)
            return ("ok", real_target)

        def _serve_get_or_head(self, head_only=False):
            if not self._enforce_ip():
                return
            st_get = self.server_ref._get_settings()
            if not is_valid_host(self.headers.get("Host", ""), lan_enabled=bool(st_get.get("lan_enabled", False)), ip_checker=self.server_ref._is_ip_allowed):
                self.server_ref.audit("BLOCKED_HOST", f"GET Host={self.headers.get('Host','')} from {self._client_ip()}")
                self._send_json({"ok": False, "error": "Forbidden host header."}, code=403)
                return
            parsed = urllib.parse.urlparse(self.path)
            path = parsed.path

            if path == "/api/ext_pair":
                cip = self._client_ip()
                origin = self.headers.get("Origin", "").strip()
                sec_site = self.headers.get("Sec-Fetch-Site", "").strip().lower()
                is_loop = cip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")
                qs_pair = urllib.parse.parse_qs(parsed.query)
                st = self.server_ref._get_settings()
                ext_allowed = self._is_extension_origin(origin, st) or (not origin and sec_site in ("", "none"))
                if is_loop and sec_site != "cross-site" and (self._is_authorized(qs_pair) or ext_allowed):
                    self._send_json({"ok": True, "app": "KYOKO", "port": self.server_ref.port, "token": self.server_ref.token, "torrent_engine_mode": st.get("torrent_engine_mode", "auto")}, code=200)
                else:
                    self.server_ref.audit("EXT_PAIR_BLOCKED", f"Unauthorized ext_pair from {cip} origin={origin or 'none'}")
                    self._send_json({"ok": False, "error": "Forbidden"}, code=403)
                return

            if path in ("/static/app.svg", "/static/logo.svg"):
                svg_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "app.svg")
                if os.path.isfile(svg_path):
                    with open(svg_path, "rb") as _sf:
                        raw = _sf.read()
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "image/svg+xml; charset=utf-8")
                    self.send_header("Cache-Control", "public, max-age=86400")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    if not head_only:
                        self.wfile.write(raw)
                    return

            if path.startswith("/static/fonts/"):
                fname = path[len("/static/fonts/"):]
                if re.fullmatch(r"[a-z0-9_]+\.ttf", fname):
                    fpath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "fonts", fname)
                    if os.path.isfile(fpath):
                        with open(fpath, "rb") as _ff:
                            raw = _ff.read()
                        self.send_response(200)
                        self._send_cors()
                        self.send_header("Content-Type", "font/ttf")
                        self.send_header("Cache-Control", "public, max-age=604800")
                        self.send_header("Content-Length", str(len(raw)))
                        self.end_headers()
                        if not head_only:
                            self.wfile.write(raw)
                        return

            if path == "/health":
                payload = {"ok": True, "app": "KYOKO", "port": self.server_ref.port}
                raw = json.dumps(payload).encode("utf-8")
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(raw)
                return

            valid_routes = ("/", "/home", "/dashboard", "/workstation", "/hub", "/index.html", "/upload", "/history", "/settings", "/help", "/privacy", "/terms", "/tos", "/security", "/cookies", "/info")
            if path in valid_routes and self.server_ref.page_provider:
                route = "/terms" if path == "/tos" else ("/dashboard" if path in ("/hub", "/workstation") else ("/" if path in ("/index.html", "/home") else path))
                html_text = self.server_ref.page_provider(route)
                qs_route = urllib.parse.parse_qs(parsed.query)
                can_mint_cookie = self._is_loopback_client() or self._is_authorized(qs_route)
                self._send_html(html_text, 200, head_only=head_only, set_cookie=can_mint_cookie)
                return

            if path == "/thumb":
                status, target = self._resolve_download()
                ext = os.path.splitext(target or "")[1].lower()
                mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
                if status != "ok" or ext not in mime_map or os.path.getsize(target) > 12 * 1024 * 1024:
                    self.send_response(404)
                    self._send_cors()
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                data = Path(target).read_bytes()
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", mime_map[ext])
                self.send_header("Cache-Control", "private, max-age=300")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(data)
                return

            if path == "/download_file":
                qs = urllib.parse.parse_qs(parsed.query)
                if not self._is_authorized(qs):
                    self._send_json({"ok": False, "error": "Unauthorized"}, code=401)
                    return
                raw_path = (qs.get("path") or [""])[0]
                if not raw_path:
                    self._send_json({"ok": False, "error": "Missing file path."}, code=400)
                    return
                cand = os.path.realpath(os.path.abspath(raw_path))
                allowed_roots = [
                    os.path.realpath(os.path.abspath(self.server_ref._get_settings().get("download_dir", CONFIG["WORK_DIR"]))),
                    os.path.realpath(os.path.abspath(CONFIG["WORK_DIR"])),
                ]
                for cfg_key in ("TMP_ZIPS_DIR", "UPLOADS_DIR"):
                    d = CONFIG.get(cfg_key)
                    if d:
                        allowed_roots.append(os.path.realpath(os.path.abspath(d)))
                if not any(cand == r or cand.startswith(r + os.sep) for r in allowed_roots) or not os.path.isfile(cand):
                    self._send_json({"ok": False, "error": "File not found or outside allowed workspace."}, code=404)
                    return
                import mimetypes as _mt
                _ext_low = os.path.splitext(cand)[1].lower()
                if _ext_low in (".html", ".htm", ".svg", ".xhtml", ".xml", ".js", ".mjs", ".swf", ".hta"):
                    ctype = "application/octet-stream"
                else:
                    ctype = _mt.guess_type(cand)[0] or "application/octet-stream"
                dl_name = re.sub(r'[\r\n"\\]+', '_', os.path.basename(cand)) or "download.bin"
                fsize = os.path.getsize(cand)
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Disposition", f'attachment; filename="{dl_name}"')
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
                self.send_header("Content-Length", str(fsize))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not head_only:
                    with open(cand, "rb") as fh:
                        while True:
                            chunk = fh.read(CONFIG["HTTP_CHUNK_BYTES"])
                            if not chunk:
                                break
                            try:
                                self.wfile.write(chunk)
                            except (BrokenPipeError, ConnectionResetError):
                                break
                return

            if path == "/download_zip":
                qs = urllib.parse.parse_qs(parsed.query)
                if not self._is_authorized(qs):
                    self._send_json({"ok": False, "error": "Unauthorized"}, code=401)
                    return
                zid = re.sub(r"[^a-fA-F0-9]", "", (qs.get("id") or [""])[0])
                zip_dir = CONFIG["TMP_ZIPS_DIR"]
                target_zip = None
                if zid and os.path.isdir(zip_dir):
                    for fn in os.listdir(zip_dir):
                        if fn.startswith(zid + "__") and fn.endswith(".zip"):
                            cand = os.path.realpath(os.path.join(zip_dir, fn))
                            if cand.startswith(os.path.realpath(zip_dir) + os.sep) and os.path.isfile(cand):
                                target_zip = cand
                                break
                if not target_zip:
                    self._send_json({"ok": False, "error": "Zip archive expired or not found."}, code=404)
                    return
                dl_name = os.path.basename(target_zip).split("__", 1)[-1]
                fsize = os.path.getsize(target_zip)
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Disposition", f'attachment; filename="{dl_name}"')
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
                self.send_header("Content-Length", str(fsize))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                if not head_only:
                    try:
                        with open(target_zip, "rb") as fh:
                            while True:
                                chunk = fh.read(CONFIG["HTTP_CHUNK_BYTES"])
                                if not chunk:
                                    break
                                try:
                                    self.wfile.write(chunk)
                                except (BrokenPipeError, ConnectionResetError):
                                    break
                    finally:
                        if self.server_ref._get_settings().get("auto_cleanup_temp_zips", True):
                            try:
                                os.remove(target_zip)
                            except OSError:
                                pass
                return

            if path != "/download":
                if self.server_ref.page_provider and not path.startswith("/api/"):
                    try:
                        html_404 = self.server_ref.page_provider(f"__404__:{path}")
                        if html_404:
                            self._send_html(html_404, 404, head_only=head_only)
                            return
                    except Exception:
                        pass
                msg = b"Not Found"
                self.send_response(404)
                self._send_cors()
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(msg)
                return

            status, target = self._resolve_download()
            if status != "ok":
                code = {"forbidden": 403, "bad_request": 400, "not_found": 404}.get(status, 404)
                msg = status.encode("utf-8")
                self.send_response(code)
                self._send_cors()
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(msg)
                return

            file_size = os.path.getsize(target)
            filename = os.path.basename(target)
            ascii_name = re.sub(r"[^\x20-\x7e]", "_", filename).replace('"', "'")
            utf8_name = urllib.parse.quote(filename, safe="")

            start = 0
            end = file_size - 1
            is_partial = False
            range_hdr = self.headers.get("Range")
            if range_hdr and range_hdr.startswith("bytes="):
                m = re.match(r"bytes=(\d*)-(\d*)", range_hdr.strip())
                if m:
                    s_str, e_str = m.group(1), m.group(2)
                    if s_str and e_str:
                        start = int(s_str)
                        end = min(int(e_str), file_size - 1)
                    elif s_str:
                        start = int(s_str)
                    elif e_str:
                        start = max(0, file_size - int(e_str))
                    if start > end or start >= file_size:
                        self.send_response(416)
                        self._send_cors()
                        self.send_header("Content-Range", f"bytes */{file_size}")
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    is_partial = True

            length = (end - start + 1) if file_size > 0 else 0
            self.send_response(206 if is_partial else 200)
            self._send_cors()
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header(
                "Content-Disposition",
                f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{utf8_name}',
            )
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'none'; sandbox")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("Cache-Control", "no-store")
            if is_partial:
                self.send_header("Content-Range", f"bytes {start}-{end}/{file_size}")
            self.send_header("Content-Length", str(length))
            self.end_headers()

            if head_only or length == 0:
                return

            chunk_size = CONFIG["HTTP_CHUNK_BYTES"]
            with open(target, "rb") as f:
                f.seek(start)
                remaining = length
                while remaining > 0:
                    data = f.read(min(chunk_size, remaining))
                    if not data:
                        break
                    try:
                        self.wfile.write(data)
                    except (BrokenPipeError, ConnectionResetError):
                        break
                    remaining -= len(data)

        def do_GET(self):
            self._serve_get_or_head(head_only=False)

        def do_HEAD(self):
            self._serve_get_or_head(head_only=True)

    return Handler
