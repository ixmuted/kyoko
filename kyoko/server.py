from pathlib import Path
# kyoko/server.py — Hardened 10-Tier Local/LAN HTTP & JSON API Server

import os
import re
import gzip
import hmac
import json
import time
import base64
import secrets
import threading
import ipaddress
import urllib.parse
from collections import defaultdict, deque
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from kyoko.config import CONFIG
from kyoko.security import load_or_create_api_token, rotate_api_token, get_crypto


class KyokoHttpServer:
    """
    10-Tier hardened local-first HTTP server for KYOKO:
      - Tier 1: Loopback-only binding (127.0.0.1) by default; opt-in LAN binding
      - Tier 2: Strict IP / CIDR allowlist for cross-device LAN sharing
      - Tier 3: HttpOnly; SameSite=Strict session cookie + hmac.compare_digest auth
      - Tier 4: Strict Origin CSRF validation
      - Tier 5: Generous per-IP sliding-window API & search rate limiting (429)
      - Tier 6: CSP, nosniff, SAMEORIGIN, no-referrer, Permissions-Policy, CORP headers
      - Tier 7: os.path.realpath symlink & traversal jail on file downloads
      - Tier 10: Security audit log + live token rotation
      - Routes: /, /upload, /history, /settings, /help, /privacy, /terms (/tos), /health, /download, /api/*
    """

    def __init__(self, work_dir, api_handler=None, page_provider=None, port=None, token=None, settings_provider=None):
        self.work_dir = work_dir
        self.api_handler = api_handler
        self.page_provider = page_provider
        self.preferred_port = port
        self.token = load_or_create_api_token(token)
        self.crypto = get_crypto()
        self.settings_provider = settings_provider
        self.port = None
        self.bind_host = "127.0.0.1"
        self._server = None
        self._thread = None
        self._lock = threading.Lock()
        self._rate_api = defaultdict(deque)
        self._rate_search = defaultdict(deque)
        self._sec_log = deque(maxlen=250)

    def _get_settings(self):
        if callable(self.settings_provider):
            try:
                return self.settings_provider() or {}
            except Exception:
                return {}
        return {}

    def audit(self, event, detail=""):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        line = f"[{ts}] {event}: {detail}" if detail else f"[{ts}] {event}"
        with self._lock:
            self._sec_log.append(line)
        s = self._get_settings()
        if s.get("security_audit_enabled", True):
            try:
                log_path = CONFIG.get("SECURITY_LOG_FILE")
                if log_path:
                    os.makedirs(os.path.dirname(log_path), exist_ok=True)
                    with open(log_path, "a", encoding="utf-8") as f:
                        f.write(line + "\n")
            except Exception:
                pass

    def get_security_logs(self):
        with self._lock:
            return list(self._sec_log)

    def rotate_token(self):
        with self._lock:
            self.token = rotate_api_token()
            tok = self.token
        self.audit("TOKEN_ROTATED", "128-character API token & session cookie rotated")
        return tok

    def rotate_rsa(self):
        info = self.crypto.regenerate_keys()
        self.audit("RSA_KEY_ROTATED", f"New RSA-2048 SHA-512 keypair ({info.get('fingerprint_short','')})")
        return info

    def _is_ip_allowed(self, client_ip):
        if not client_ip:
            return False
        if client_ip in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            return True
        s = self._get_settings()
        if not s.get("lan_enabled", False):
            return False
        raw_list = str(s.get("lan_allowed_ips") or "").strip()
        if not raw_list:
            return False
        try:
            addr = ipaddress.ip_address(client_ip.replace("::ffff:", ""))
        except Exception:
            return False
        for item in re.split(r"[,\s;]+", raw_list):
            item = item.strip()
            if not item:
                continue
            try:
                if "/" in item:
                    if addr in ipaddress.ip_network(item, strict=False):
                        return True
                else:
                    if addr == ipaddress.ip_address(item):
                        return True
            except Exception:
                continue
        return False

    def _check_rate(self, client_ip, is_search=False):
        s = self._get_settings()
        limit = int(s.get("search_rate_limit", 1000) if is_search else s.get("api_rate_limit", 5000))
        if limit <= 0:
            return True, 0
        now = time.time()
        window = 60.0
        bucket = self._rate_search[client_ip] if is_search else self._rate_api[client_ip]
        with self._lock:
            while bucket and (now - bucket[0]) > window:
                bucket.popleft()
            if len(bucket) >= limit:
                retry = max(1, int(window - (now - bucket[0])))
                return False, retry
            bucket.append(now)
        return True, 0

    def start(self):
        server_ref = self
        s = self._get_settings()
        self.bind_host = "0.0.0.0" if s.get("lan_enabled", False) else "127.0.0.1"

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format, *args):
                pass

            def _client_ip(self):
                return (self.client_address[0] if self.client_address else "") or ""

            def _send_security_headers(self):
                st = server_ref._get_settings()
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Frame-Options", "SAMEORIGIN")
                self.send_header("Referrer-Policy", "no-referrer")
                self.send_header("Cross-Origin-Resource-Policy", "same-origin")
                self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=(), usb=()")
                if st.get("csp_strict", True):
                    self.send_header(
                        "Content-Security-Policy",
                        "default-src 'self' data: blob: https://fonts.googleapis.com https://fonts.gstatic.com; "
                        "script-src 'self' 'unsafe-inline'; "
                        "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
                        "img-src 'self' data: blob:; "
                        "connect-src 'self'; "
                        "frame-ancestors 'self';"
                    )

            def _send_cors(self):
                origin = self.headers.get("Origin", "")
                if origin and self._is_valid_origin():
                    self.send_header("Access-Control-Allow-Origin", origin)
                    self.send_header("Access-Control-Allow-Credentials", "true")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Kyoko-Token")
                self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
                self._send_security_headers()

            def _is_valid_origin(self):
                st = server_ref._get_settings()
                if not st.get("strict_origin_guard", True):
                    return True
                origin = self.headers.get("Origin", "").strip()
                if not origin:
                    return True
                if (
                    origin.startswith("http://127.0.0.1")
                    or origin.startswith("http://localhost")
                    or origin.startswith("chrome-extension://")
                    or origin.startswith("moz-extension://")
                ):
                    return True
                if st.get("lan_enabled", False):
                    try:
                        host = urllib.parse.urlparse(origin).hostname or ""
                        return server_ref._is_ip_allowed(host)
                    except Exception:
                        return False
                return False

            def _cookie_token(self):
                raw = self.headers.get("Cookie", "")
                if not raw:
                    return ""
                try:
                    c = SimpleCookie()
                    c.load(raw)
                    morsel = c.get("kyoko_session")
                    return morsel.value if morsel else ""
                except Exception:
                    return ""

            def _is_authorized(self, qs):
                tok = (
                    (qs.get("token") or [""])[0]
                    or self.headers.get("X-Kyoko-Token", "")
                    or self._cookie_token()
                )
                return bool(tok) and hmac.compare_digest(str(tok), str(server_ref.token))

            def _maybe_gzip(self, raw_bytes):
                ae = self.headers.get("Accept-Encoding", "")
                if len(raw_bytes) > 512 and "gzip" in ae.lower():
                    return gzip.compress(raw_bytes, compresslevel=5), True
                return raw_bytes, False

            def _send_json(self, obj, code=200, set_cookie=False):
                raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
                body, gz = self._maybe_gzip(raw)
                self.send_response(code)
                self._send_cors()
                if set_cookie:
                    self.send_header(
                        "Set-Cookie",
                        f"kyoko_session={server_ref.token}; HttpOnly; SameSite=Strict; Path=/",
                    )
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                if server_ref._get_settings().get("rsa_sign_responses", True):
                    try:
                        sig = server_ref.crypto.sign_sha512(raw)
                        self.send_header("X-Kyoko-Signature-SHA512", sig)
                        self.send_header("X-Kyoko-Key-FP", server_ref.crypto.get_public_info().get("fingerprint_short", ""))
                    except Exception:
                        pass
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _send_html(self, html_text, code=200, head_only=False, set_cookie=False):
                raw = html_text.encode("utf-8")
                body, gz = self._maybe_gzip(raw)
                self.send_response(code)
                self._send_cors()
                if set_cookie:
                    self.send_header(
                        "Set-Cookie",
                        f"kyoko_session={server_ref.token}; HttpOnly; SameSite=Strict; Path=/",
                    )
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(body)

            def _enforce_ip(self):
                cip = self._client_ip()
                if not server_ref._is_ip_allowed(cip):
                    server_ref.audit("BLOCKED_IP", f"Denied {cip} on {self.path}")
                    self._send_json({"ok": False, "error": "Access denied: device IP is not allowlisted."}, code=403)
                    return False
                return True

            def do_OPTIONS(self):
                if not self._enforce_ip():
                    return
                self.send_response(204)
                self._send_cors()
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_POST(self):
                if not self._enforce_ip():
                    return
                parsed = urllib.parse.urlparse(self.path)
                qs = urllib.parse.parse_qs(parsed.query)

                if not self._is_valid_origin():
                    server_ref.audit("BLOCKED_ORIGIN", f"Origin={self.headers.get('Origin','')} from {self._client_ip()}")
                    self._send_json({"ok": False, "error": "Forbidden origin."}, code=403)
                    return

                if not self._is_authorized(qs):
                    server_ref.audit("UNAUTHORIZED_API", f"{self._client_ip()} -> {parsed.path}")
                    self._send_json({"ok": False, "error": "Unauthorized. Check your KYOKO API token."}, code=401)
                    return

                clen = int(self.headers.get("Content-Length") or 0)
                if clen > 32 * 1024 * 1024:
                    self._send_json({"ok": False, "error": "Payload too large."}, code=413)
                    return

                raw = self.rfile.read(clen) if clen > 0 else b"{}"
                try:
                    payload = json.loads(raw.decode("utf-8")) if raw else {}
                except Exception:
                    self._send_json({"ok": False, "error": "Invalid JSON payload."}, code=400)
                    return

                endpoint = parsed.path.lstrip("/")
                is_search = endpoint in ("api/action", "action") and (payload or {}).get("action") == "search"
                ok_rate, retry_s = server_ref._check_rate(self._client_ip(), is_search=is_search)
                if not ok_rate:
                    server_ref.audit("RATE_LIMIT", f"{self._client_ip()} ({'search' if is_search else 'api'})")
                    self._send_json(
                        {"ok": False, "error": f"Rate limit reached. Please wait {retry_s}s and try again.", "retry_after": retry_s},
                        code=429,
                    )
                    return

                if endpoint in ("api/rotate_token", "rotate_token"):
                    new_tok = server_ref.rotate_token()
                    self._send_json({"ok": True, "token": new_tok}, code=200, set_cookie=True)
                    return

                if endpoint in ("api/security_logs", "security_logs"):
                    logs = server_ref.get_security_logs()
                    self._send_json({"ok": True, "logs": logs, "entries": logs}, code=200)
                    return

                if endpoint in ("api/security_info", "security_info"):
                    st = server_ref._get_settings()
                    pub = server_ref.crypto.get_public_info()
                    self._send_json({
                        "ok": True,
                        "token_length": len(server_ref.token),
                        "token_preview": server_ref.token[:8] + "..." + server_ref.token[-8:],
                        "token_full": server_ref.token,
                        "bind_host": server_ref.bind_host,
                        "port": server_ref.port,
                        "lan_enabled": bool(st.get("lan_enabled", False)),
                        "search_rate_limit": int(st.get("search_rate_limit", 1000)),
                        "api_rate_limit": int(st.get("api_rate_limit", 5000)),
                        "crypto": pub,
                    }, code=200)
                    return

                if endpoint in ("api/rotate_rsa", "rotate_rsa"):
                    info = server_ref.rotate_rsa()
                    self._send_json({"ok": True, "crypto": info}, code=200)
                    return

                if not server_ref.api_handler:
                    self._send_json({"ok": False, "error": "API disabled."}, code=503)
                    return

                try:
                    res = server_ref.api_handler(endpoint, payload)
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

                # Tier 7: Realpath symlink & traversal jail
                real_target = os.path.realpath(raw_path)
                work_prefix = os.path.realpath(str(server_ref.work_dir or CONFIG["WORK_DIR"])) + os.sep
                state_prefix = os.path.realpath(str(CONFIG["STATE_DIR"])) + os.sep
                if not (real_target.startswith(work_prefix) or real_target.startswith(state_prefix)):
                    server_ref.audit("PATH_TRAVERSAL_BLOCKED", f"{self._client_ip()} tried {raw_path}")
                    return ("forbidden", None)
                if not os.path.isfile(real_target):
                    return ("not_found", None)
                return ("ok", real_target)

            def _serve_get_or_head(self, head_only=False):
                if not self._enforce_ip():
                    return
                parsed = urllib.parse.urlparse(self.path)
                path = parsed.path

                if path == "/health":
                    payload = {"ok": True, "app": "KYOKO", "port": server_ref.port}
                    raw = json.dumps(payload).encode("utf-8")
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    if not head_only:
                        self.wfile.write(raw)
                    return

                valid_routes = ("/", "/home", "/dashboard", "/index.html", "/upload", "/history", "/settings", "/help", "/privacy", "/terms", "/tos")
                if path in valid_routes and server_ref.page_provider:
                    route = "/terms" if path == "/tos" else ("/" if path in ("/index.html", "/home") else path)
                    html_text = server_ref.page_provider(route)
                    self._send_html(html_text, 200, head_only=head_only, set_cookie=True)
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
                        os.path.realpath(os.path.abspath(server_ref._get_settings().get("download_dir", CONFIG["WORK_DIR"]))),
                        os.path.realpath(os.path.abspath(CONFIG["WORK_DIR"])),
                        os.path.realpath(os.path.abspath(CONFIG["STATE_DIR"])),
                    ]
                    if not any(cand == r or cand.startswith(r + os.sep) for r in allowed_roots) or not os.path.isfile(cand):
                        self._send_json({"ok": False, "error": "File not found or outside allowed workspace."}, code=404)
                        return
                    import mimetypes as _mt
                    ctype = _mt.guess_type(cand)[0] or "application/octet-stream"
                    dl_name = re.sub(r'[\r\n"\\]+', '_', os.path.basename(cand)) or "download.bin"
                    fsize = os.path.getsize(cand)
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", ctype)
                    self.send_header("Content-Disposition", f'attachment; filename="{dl_name}"')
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
                            if server_ref._get_settings().get("auto_cleanup_temp_zips", True):
                                try:
                                    os.remove(target_zip)
                                except OSError:
                                    pass
                    return

                if path != "/download":
                    if server_ref.page_provider and not path.startswith("/api/"):
                        try:
                            html_404 = server_ref.page_provider(f"__404__:{path}")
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

        class ReusableThreadingHTTPServer(ThreadingHTTPServer):
            allow_reuse_address = True
            daemon_threads = True

        bind_port = self.preferred_port if self.preferred_port is not None else 0
        try:
            self._server = ReusableThreadingHTTPServer((self.bind_host, bind_port), Handler)
        except OSError:
            self._server = ReusableThreadingHTTPServer((self.bind_host, 0), Handler)

        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.audit("SERVER_STARTED", f"Listening on {self.bind_host}:{self.port}")
        return self.port

    def stop(self):
        if self._server:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
