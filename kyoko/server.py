import os
import re
import gzip
import json
import uuid
import base64
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .config import CONFIG, find_free_port


class KyokoHttpServer:
    """
    Threaded localhost HTTP server powering:
      - Full-page KYOKO web routes (/, /settings, /help, /privacy, /terms, /tos)
      - Direct streaming file downloads with Range/206 & RFC 5987 filenames
      - Token-protected REST endpoints (/api/poll, /api/add, /api/action, /api/settings, /health)
        consumed by both the Web UI and the KYOKO Browser Extension
    """

    def __init__(self, work_dir, api_handler=None, page_provider=None, port=None, token=None):
        self.work_dir = os.path.abspath(work_dir)
        self.api_handler = api_handler
        self.page_provider = page_provider
        self.port = find_free_port(preferred=port)
        self.token = token or uuid.uuid4().hex
        self.httpd = None
        self.thread = None

    def start(self):
        self.stop()
        os.makedirs(self.work_dir, exist_ok=True)
        server_ref = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, format, *args):
                return

            def _send_cors(self):
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Kyoko-Token")

            def _is_authorized(self, qs):
                tok = (qs.get("token") or [""])[0] or self.headers.get("X-Kyoko-Token", "")
                return tok == server_ref.token

            def _maybe_gzip(self, raw_bytes):
                ae = self.headers.get("Accept-Encoding", "")
                if len(raw_bytes) > 512 and "gzip" in ae.lower():
                    return gzip.compress(raw_bytes, compresslevel=5), True
                return raw_bytes, False

            def _send_json(self, obj, code=200):
                raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
                body, gz = self._maybe_gzip(raw)
                self.send_response(code)
                self._send_cors()
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _send_html(self, html_text, code=200, head_only=False):
                raw = html_text.encode("utf-8")
                body, gz = self._maybe_gzip(raw)
                self.send_response(code)
                self._send_cors()
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                if gz:
                    self.send_header("Content-Encoding", "gzip")
                    self.send_header("Vary", "Accept-Encoding")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if not head_only:
                    self.wfile.write(body)

            def do_OPTIONS(self):
                self.send_response(204)
                self._send_cors()
                self.send_header("Content-Length", "0")
                self.end_headers()

            def do_POST(self):
                parsed = urllib.parse.urlparse(self.path)
                if not server_ref.api_handler:
                    self._send_json({"ok": False, "error": "API disabled"}, 404)
                    return

                qs = urllib.parse.parse_qs(parsed.query)
                if not self._is_authorized(qs):
                    self._send_json({"ok": False, "error": "Unauthorized — invalid KYOKO token"}, 403)
                    return

                try:
                    clen = int(self.headers.get("Content-Length", "0"))
                    raw = self.rfile.read(clen) if clen > 0 else b"{}"
                    payload = json.loads(raw.decode("utf-8") or "{}")
                except Exception:
                    payload = {}

                endpoint = parsed.path.lstrip("/")
                res = server_ref.api_handler(endpoint, payload)
                self._send_json(res, 200)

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

                abs_target = os.path.abspath(raw_path)
                work_prefix = os.path.abspath(str(server_ref.work_dir or CONFIG["WORK_DIR"])) + os.sep
                if not abs_target.startswith(work_prefix):
                    return ("forbidden", None)
                if not os.path.isfile(abs_target):
                    return ("not_found", None)
                return ("ok", abs_target)

            def _serve(self, head_only=False):
                parsed = urllib.parse.urlparse(self.path)
                path = parsed.path.rstrip("/") or "/"

                if path == "/health":
                    body = json.dumps({"ok": True, "app": "KYOKO", "port": server_ref.port}).encode("utf-8")
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if not head_only:
                        self.wfile.write(body)
                    return

                if path in ("/", "/index.html", "/settings", "/help", "/privacy", "/terms", "/tos") and server_ref.page_provider:
                    route = "/terms" if path == "/tos" else ("/" if path == "/index.html" else path)
                    html_text = server_ref.page_provider(route)
                    self._send_html(html_text, 200, head_only=head_only)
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
                        if start <= end < file_size:
                            is_partial = True
                        else:
                            self.send_response(416)
                            self._send_cors()
                            self.send_header("Content-Range", f"bytes */{file_size}")
                            self.send_header("Content-Length", "0")
                            self.end_headers()
                            return

                length = max(0, end - start + 1) if file_size > 0 else 0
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

                try:
                    with open(target, "rb") as fh:
                        fh.seek(start)
                        remaining = length
                        while remaining > 0:
                            chunk = fh.read(min(CONFIG["HTTP_CHUNK_BYTES"], remaining))
                            if not chunk:
                                break
                            self.wfile.write(chunk)
                            remaining -= len(chunk)
                except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                    pass

            def do_HEAD(self):
                self._serve(head_only=True)

            def do_GET(self):
                self._serve(head_only=False)

        self.httpd = ThreadingHTTPServer(("127.0.0.1", self.port), Handler)
        self.httpd.daemon_threads = True
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()

    def stop(self):
        if self.httpd:
            try:
                self.httpd.shutdown()
                self.httpd.server_close()
            except Exception:
                pass
        self.httpd = None
