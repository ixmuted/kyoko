"""HTTP request handler factory for the KYOKO local/LAN server."""

from __future__ import annotations

import base64
import gzip
import hmac
import json
import mimetypes
import os
import re
import urllib.parse
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from typing import TYPE_CHECKING, Any

from kyoko.config import CONFIG

if TYPE_CHECKING:
    from kyoko.http.server import KyokoHttpServer

_VALID_PAGE_ROUTES = frozenset(
    {
        "/",
        "/home",
        "/hub",
        "/index.html",
        "/upload",
        "/history",
        "/settings",
        "/help",
        "/privacy",
        "/terms",
        "/tos",
    }
)

_THUMB_MIME_MAP = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def build_request_handler(server_ref: KyokoHttpServer) -> type[BaseHTTPRequestHandler]:
    """Build a ``BaseHTTPRequestHandler`` subclass bound to *server_ref*."""

    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            pass

        def _client_ip(self) -> str:
            return (self.client_address[0] if self.client_address else "") or ""

        def _send_security_headers(self) -> None:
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
                    "frame-ancestors 'self';",
                )

        def _send_cors(self) -> None:
            origin = self.headers.get("Origin", "")
            if origin and self._is_valid_origin():
                self.send_header("Access-Control-Allow-Origin", origin)
                self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Kyoko-Token")
            self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
            self._send_security_headers()

        def _is_valid_origin(self) -> bool:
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

        def _cookie_token(self) -> str:
            raw = self.headers.get("Cookie", "")
            if not raw:
                return ""
            try:
                cookie = SimpleCookie()
                cookie.load(raw)
                morsel = cookie.get("kyoko_session")
                return morsel.value if morsel else ""
            except Exception:
                return ""

        def _is_authorized(self, qs: dict[str, list[str]]) -> bool:
            tok = (
                (qs.get("token") or [""])[0]
                or self.headers.get("X-Kyoko-Token", "")
                or self._cookie_token()
            )
            return bool(tok) and hmac.compare_digest(str(tok), str(server_ref.token))

        def _maybe_gzip(self, raw_bytes: bytes) -> tuple[bytes, bool]:
            ae = self.headers.get("Accept-Encoding", "")
            if len(raw_bytes) > 512 and "gzip" in ae.lower():
                return gzip.compress(raw_bytes, compresslevel=5), True
            return raw_bytes, False

        def _send_json(self, obj: Any, code: int = 200, set_cookie: bool = False) -> None:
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
                    self.send_header(
                        "X-Kyoko-Key-FP",
                        server_ref.crypto.get_public_info().get("fingerprint_short", ""),
                    )
                except Exception:
                    pass
            if gz:
                self.send_header("Content-Encoding", "gzip")
                self.send_header("Vary", "Accept-Encoding")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def _send_html(
            self,
            html_text: str,
            code: int = 200,
            head_only: bool = False,
            set_cookie: bool = False,
        ) -> None:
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

        def _enforce_ip(self) -> bool:
            cip = self._client_ip()
            if not server_ref._is_ip_allowed(cip):
                server_ref.audit("BLOCKED_IP", f"Denied {cip} on {self.path}")
                self._send_json(
                    {"ok": False, "error": "Access denied: device IP is not allowlisted."},
                    code=403,
                )
                return False
            return True

        def do_OPTIONS(self) -> None:
            if not self._enforce_ip():
                return
            self.send_response(204)
            self._send_cors()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_POST(self) -> None:
            if not self._enforce_ip():
                return
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)

            if not self._is_valid_origin():
                server_ref.audit(
                    "BLOCKED_ORIGIN",
                    f"Origin={self.headers.get('Origin', '')} from {self._client_ip()}",
                )
                self._send_json({"ok": False, "error": "Forbidden origin."}, code=403)
                return

            if not self._is_authorized(qs):
                server_ref.audit("UNAUTHORIZED_API", f"{self._client_ip()} -> {parsed.path}")
                self._send_json(
                    {"ok": False, "error": "Unauthorized. Check your KYOKO API token."},
                    code=401,
                )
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
                    {
                        "ok": False,
                        "error": f"Rate limit reached. Please wait {retry_s}s and try again.",
                        "retry_after": retry_s,
                    },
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
                self._send_json(
                    {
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
                    },
                    code=200,
                )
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
            except Exception as exc:
                res = {"ok": False, "error": str(exc)}
            self._send_json(res, code=200)

        def _resolve_download(self) -> tuple[str, str | None]:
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

        def _serve_get_or_head(self, head_only: bool = False) -> None:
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

            if path in _VALID_PAGE_ROUTES and server_ref.page_provider:
                route = "/terms" if path == "/tos" else ("/" if path in ("/index.html", "/home") else path)
                html_text = server_ref.page_provider(route)
                self._send_html(html_text, 200, head_only=head_only, set_cookie=True)
                return

            if path == "/thumb":
                status, target = self._resolve_download()
                ext = os.path.splitext(target or "")[1].lower()
                if status != "ok" or not target or ext not in _THUMB_MIME_MAP or os.path.getsize(target) > 12 * 1024 * 1024:
                    self.send_response(404)
                    self._send_cors()
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                data = Path(target).read_bytes()
                self.send_response(200)
                self._send_cors()
                self.send_header("Content-Type", _THUMB_MIME_MAP[ext])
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
                st = server_ref._get_settings()
                allowed_roots = [
                    os.path.realpath(os.path.abspath(st.get("download_dir", CONFIG["WORK_DIR"]))),
                    os.path.realpath(os.path.abspath(CONFIG["WORK_DIR"])),
                    os.path.realpath(os.path.abspath(CONFIG["STATE_DIR"])),
                ]
                if not any(cand == r or cand.startswith(r + os.sep) for r in allowed_roots) or not os.path.isfile(cand):
                    self._send_json({"ok": False, "error": "File not found or outside allowed workspace."}, code=404)
                    return
                ctype = mimetypes.guess_type(cand)[0] or "application/octet-stream"
                dl_name = re.sub(r'[\r\n"\\]+', "_", os.path.basename(cand)) or "download.bin"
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
            if status != "ok" or not target:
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
            with open(target, "rb") as fh:
                fh.seek(start)
                remaining = length
                while remaining > 0:
                    data = fh.read(min(chunk_size, remaining))
                    if not data:
                        break
                    try:
                        self.wfile.write(data)
                    except (BrokenPipeError, ConnectionResetError):
                        break
                    remaining -= len(data)

        def do_GET(self) -> None:
            self._serve_get_or_head(head_only=False)

        def do_HEAD(self) -> None:
            self._serve_get_or_head(head_only=True)

    return Handler
