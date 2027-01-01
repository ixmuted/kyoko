import gzip
import hmac
import json
import os
import re
import secrets
import ssl
import urllib.parse
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler

from app.core.guards import is_valid_host, safe_header_value

_SCRIPT_BLOCK_RE = re.compile(r"(<script\b[^>]*>)(.*?)(</script>)", re.DOTALL | re.IGNORECASE)
_NONCE_ATTR_RE = re.compile(r"\bnonce\s*=", re.IGNORECASE)

class KyokoHandlerBase(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True
    server_ref = None

    def log_message(self, format, *args):
        pass

    def _client_ip(self):
        return (self.client_address[0] if self.client_address else "") or ""

    def _is_loopback_client(self):
        return self._client_ip() in ("127.0.0.1", "::1", "::ffff:127.0.0.1")

    def _is_https(self):
        return isinstance(getattr(self, "connection", None), ssl.SSLSocket)

    def _session_cookie_header(self):
        sec = "; Secure" if self._is_https() else ""
        return f"kyoko_session={self.server_ref.token}; HttpOnly; SameSite=Strict; Path=/{sec}"

    def _send_security_headers(self):
        st = self.server_ref._get_settings()
        origin = self.headers.get("Origin", "").strip()
        is_ext = self._is_extension_origin(origin, st)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "SAMEORIGIN")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cross-Origin-Resource-Policy", "cross-origin" if is_ext else "same-origin")
        self.send_header("Cross-Origin-Opener-Policy", "same-origin")
        self.send_header("X-Permitted-Cross-Domain-Policies", "none")
        self.send_header("X-DNS-Prefetch-Control", "off")
        self.send_header("Permissions-Policy", "geolocation=(), microphone=(), camera=(), usb=()")
        if st.get("csp_strict", True):
            nonce = getattr(self, "_csp_nonce", "")
            script_src = f"script-src 'self' 'nonce-{nonce}'; " if nonce else "script-src 'self'; "
            self.send_header(
                "Content-Security-Policy",
                "default-src 'self' data: blob: https://cdn.jsdelivr.net; "
                + script_src
                + "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
                "font-src 'self' data: https://cdn.jsdelivr.net https://fonts.gstatic.com; "
                "img-src 'self' data: blob:; media-src 'self' data: blob:; "
                "connect-src 'self' wss:; "
                "base-uri 'self'; form-action 'self'; object-src 'none'; "
                "frame-ancestors 'self';"
            )

    def _send_cors(self):
        origin = self.headers.get("Origin", "")
        if origin and self._is_valid_origin():
            self.send_header("Access-Control-Allow-Origin", safe_header_value(origin, 256))
            self.send_header("Access-Control-Allow-Credentials", "true")
            self.send_header("Vary", "Origin")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Kyoko-Token, X-Kyoko-Batch, X-Kyoko-Filename, X-Kyoko-Ext, X-Kyoko-Ts, X-Kyoko-Nonce, X-Kyoko-Sig")
        self.send_header("Access-Control-Allow-Methods", "GET, HEAD, POST, OPTIONS")
        self._send_security_headers()

    def _allowed_extension_ids(self, st):
        raw = st.get("allowed_extension_ids") or os.environ.get("KYOKO_ALLOWED_EXTENSIONS", "")
        if isinstance(raw, (list, tuple, set)):
            return {str(x).strip().lower() for x in raw if str(x).strip()}
        return {x.strip().lower() for x in str(raw).split(",") if x.strip()}

    def _is_pinned_extension_origin(self, origin, st):
        if not (origin.startswith("chrome-extension://") or origin.startswith("moz-extension://")):
            return False
        allowed = self._allowed_extension_ids(st)
        if not allowed:
            return False
        ext_id = (urllib.parse.urlparse(origin).hostname or "").strip().lower()
        return bool(ext_id) and ext_id in allowed

    def _is_extension_origin(self, origin, st):
        if not (origin.startswith("chrome-extension://") or origin.startswith("moz-extension://")):
            return False
        parsed = urllib.parse.urlparse(origin)
        ext_id = (parsed.hostname or "").strip().lower()
        if not ext_id:
            return False
        if origin.startswith("chrome-extension://") and not re.fullmatch(r"[a-p]{32}", ext_id):
            return False
        if origin.startswith("moz-extension://") and not re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", ext_id):
            return False
        allowed = self._allowed_extension_ids(st)
        if allowed:
            return ext_id in allowed
        return self._is_loopback_client() and (
            self._is_authorized({}, allow_query=False) or self._is_ext_authorized()
        )

    def _is_valid_origin(self):
        st = self.server_ref._get_settings()
        if not st.get("strict_origin_guard", True):
            return True
        origin = self.headers.get("Origin", "").strip()
        if not origin:
            return True
        if self._is_extension_origin(origin, st):
            return True
        try:
            parsed = urllib.parse.urlparse(origin)
            scheme = (parsed.scheme or "").lower()
            host = (parsed.hostname or "").strip().lower()
            origin_port = parsed.port if parsed.port is not None else (443 if scheme == "https" else 80)
        except Exception:
            return False
        if scheme not in ("http", "https") or not host:
            return False
        if host in ("127.0.0.1", "localhost", "::1"):
            srv_port = getattr(self.server_ref, "port", None)
            if srv_port and int(srv_port) > 0:
                return int(origin_port) == int(srv_port)
            return True
        if st.get("lan_enabled", False):
            srv_port = getattr(self.server_ref, "port", None)
            if srv_port and int(srv_port) > 0 and int(origin_port) != int(srv_port):
                return False
            return self.server_ref._is_ip_allowed(host)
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

    def _is_authorized(self, qs, allow_query=True):
        tok = (
            ((qs.get("token") or [""])[0] if allow_query else "")
            or self.headers.get("X-Kyoko-Token", "")
            or self._cookie_token()
        )
        return bool(tok) and hmac.compare_digest(str(tok), str(self.server_ref.token))

    def _is_ext_authorized(self):
        tok = (self.headers.get("X-Kyoko-Token", "") or "").strip()
        if not tok or not tok.startswith("kye_"):
            return False
        checker = getattr(self.server_ref, "is_valid_ext_token", None)
        return bool(checker and checker(tok))

    def _maybe_gzip(self, raw_bytes):
        cip = self._client_ip()
        if cip in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
            return raw_bytes, False
        ae = self.headers.get("Accept-Encoding", "")
        if len(raw_bytes) > 512 and "gzip" in ae.lower():
            return gzip.compress(raw_bytes, compresslevel=1), True
        return raw_bytes, False

    def _send_json(self, obj, code=200, set_cookie=False):
        raw = json.dumps(obj, separators=(",", ":")).encode("utf-8")
        body, gz = self._maybe_gzip(raw)
        self.send_response(code)
        self._send_cors()
        if set_cookie:
            self.send_header("Set-Cookie", self._session_cookie_header())
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        if self.server_ref._get_settings().get("rsa_sign_responses", True):
            try:
                sig = self.server_ref.crypto.sign_sha512(raw)
                self.send_header("X-Kyoko-Signature-SHA512", sig)
                self.send_header("X-Kyoko-Key-FP", self.server_ref.crypto.get_public_info().get("fingerprint_short", ""))
            except Exception:
                pass
        if gz:
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _stamp_script_nonces(self, html_text, nonce):
        text = html_text.replace("__CSP_NONCE__", nonce) if "__CSP_NONCE__" in html_text else html_text

        def _repl(match):
            open_tag, body, close_tag = match.group(1), match.group(2), match.group(3)
            if not _NONCE_ATTR_RE.search(open_tag):
                open_tag = re.sub(r"^<script", f'<script nonce="{nonce}"', open_tag, count=1, flags=re.IGNORECASE)
            return open_tag + body + close_tag

        return _SCRIPT_BLOCK_RE.sub(_repl, text)

    def _send_html(self, html_text, code=200, head_only=False, set_cookie=False):
        nonce = secrets.token_urlsafe(16)
        self._csp_nonce = nonce
        stamped = self._stamp_script_nonces(html_text, nonce)
        raw = stamped.encode("utf-8")
        body, gz = self._maybe_gzip(raw)
        self.send_response(code)
        self._send_cors()
        if set_cookie:
            self.send_header("Set-Cookie", self._session_cookie_header())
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
        if not self.server_ref._is_ip_allowed(cip):
            self.server_ref.audit("BLOCKED_IP", f"Denied {cip} on {self.path}")
            self._send_json({"ok": False, "error": "Access denied: device IP is not allowlisted."}, code=403)
            return False
        return True

    def do_OPTIONS(self):
        if not self._enforce_ip():
            return
        st = self.server_ref._get_settings()
        if not is_valid_host(self.headers.get("Host", ""), lan_enabled=bool(st.get("lan_enabled", False)), ip_checker=self.server_ref._is_ip_allowed):
            self.server_ref.audit("BLOCKED_HOST", f"OPTIONS Host={self.headers.get('Host','')} from {self._client_ip()}")
            self._send_json({"ok": False, "error": "Forbidden host header."}, code=403)
            return
        self.send_response(204)
        self._send_cors()
        self.send_header("Content-Length", "0")
        self.end_headers()
