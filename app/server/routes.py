import os
import re
import json
import time
import base64
import tempfile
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

def _in_allowed_roots(real_target, roots):
    for r in roots:
        if not r:
            continue
        real_r = os.path.realpath(os.path.abspath(str(r)))
        try:
            if os.path.commonpath([real_r, real_target]) == real_r:
                return True
        except ValueError:
            continue
    return False

_EXT_ALLOWED_ENDPOINTS = frozenset({
    "api/add", "add",
    "api/poll", "poll",
    "api/action", "action",
    "api/settings", "settings",
})
_EXT_ALLOWED_ACTIONS = frozenset({
    "pause", "resume", "remove", "search", "search_custom_url",
})
_EXT_SAFE_POLL_SETTINGS = frozenset({
    "theme", "notify_on_complete", "notify_on_error", "torrent_engine_mode",
})

def _sanitize_ext_poll(res):
    if not isinstance(res, dict):
        return res
    out = dict(res)
    if isinstance(res.get("settings"), dict):
        s_raw = res["settings"]
        safe_s = {k: v for k, v in s_raw.items() if k in _EXT_SAFE_POLL_SETTINGS}
        safe_s["privacy_no_webrtc"] = bool(
            s_raw.get("privacy_kill_switch")
            or s_raw.get("anonymous_mode")
            or s_raw.get("privacy_mask_ip")
            or str(s_raw.get("proxy_url") or "").strip()
            or str(s_raw.get("tor_socks5_proxy") or "").strip()
        )
        out["settings"] = safe_s
    return out

def build_handler_class(server_ref_obj):
    class Handler(KyokoHandlerBase):
        server_ref = server_ref_obj

        def _require_auth_with_lockout(self, qs, allow_query=True):
            cip = self._client_ip()
            ok_lock, lock_s = self.server_ref._check_auth_lockout(cip)
            if not ok_lock:
                return ("locked", lock_s)
            if self._is_authorized(qs, allow_query=allow_query):
                self.server_ref._clear_auth_failures(cip)
                return ("master", 0)
            if self._is_ext_authorized():
                self.server_ref._clear_auth_failures(cip)
                return ("ext", 0)
            self.server_ref._record_auth_failure(cip)
            return ("unauthorized", 0)

        def _handle_ext_pair_verify(self, st):
            cip = self._client_ip()
            origin = self.headers.get("Origin", "").strip()
            sec_site = self.headers.get("Sec-Fetch-Site", "").strip().lower()
            is_loop = cip in ("127.0.0.1", "::1", "::ffff:127.0.0.1")
            ok_rate, retry_s = self.server_ref._check_pair_rate(cip)
            if not ok_rate:
                self._send_json({"ok": False, "error": f"Rate limit reached. Wait {retry_s}s.", "retry_after": retry_s}, code=429)
                return
            if not (is_loop and self._is_extension_origin(origin, st) and self.headers.get("X-Kyoko-Ext", "") == "1"):
                self.server_ref.audit("EXT_PAIR_BLOCKED", f"Unauthorized ext_pair POST from {cip} origin={origin or 'none'} sfs={sec_site or 'none'}")
                self._send_json({"ok": False, "error": "Forbidden"}, code=403)
                return
            ok_len, clen, code, err = parse_content_length(self.headers.get("Content-Length"), 4096)
            if not ok_len:
                self._send_json({"ok": False, "error": err}, code=code)
                return
            raw = self.rfile.read(clen) if clen > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                self._send_json({"ok": False, "error": "Invalid handshake payload."}, code=400)
                return
            step = str(body.get("step") or "").strip().lower() if isinstance(body, dict) else ""
            if step == "challenge":
                try:
                    ch = self.server_ref.create_ext_challenge(origin=origin, client_ip=cip)
                except RuntimeError as crypto_exc:
                    self._send_json({"ok": False, "error": str(crypto_exc)}, code=503)
                    return
                self._send_json({
                    "ok": True,
                    "step": "challenge",
                    "app": "KYOKO",
                    "port": self.server_ref.port,
                    "alg": "ECDH-P256+HKDF-SHA256+AES-256-GCM",
                    **ch,
                }, code=200)
                return
            if step != "verify":
                self._send_json({"ok": False, "error": "Invalid handshake step."}, code=400)
                return
            try:
                aes_key = self.server_ref.verify_ext_challenge_and_derive_key(
                    origin=origin,
                    nonce=body.get("nonce"),
                    ts=body.get("ts"),
                    challenge_mac=body.get("challenge_mac"),
                    client_nonce=body.get("client_nonce"),
                    client_pub_b64=body.get("client_pub"),
                    proof=body.get("proof"),
                    client_ip=cip,
                )
            except RuntimeError as crypto_exc:
                self._send_json({"ok": False, "error": str(crypto_exc)}, code=503)
                return
            if not aes_key:
                self.server_ref.audit("EXT_PAIR_FAILED", f"Invalid or replayed ECDH challenge from {cip} origin={origin}")
                self._send_json({"ok": False, "error": "Handshake verification failed."}, code=403)
                return
            ext_id = (urllib.parse.urlparse(origin).hostname or "").strip().lower()
            pop_key = os.urandom(32)
            ext_tok = self.server_ref.issue_ext_token(origin=origin, ext_id=ext_id, pop_key=pop_key, require_pop=True)
            try:
                envelope = self.server_ref.encrypt_ext_handshake_bundle(
                    aes_key=aes_key,
                    origin=origin,
                    nonce=body.get("nonce"),
                    client_nonce=body.get("client_nonce"),
                    payload_dict={
                        "token": ext_tok,
                        "pop_key": base64.b64encode(pop_key).decode("ascii"),
                        "scope": "extension",
                        "expires_in": 86400,
                        "torrent_engine_mode": st.get("torrent_engine_mode", "auto"),
                    },
                )
            except RuntimeError as crypto_exc:
                self._send_json({"ok": False, "error": str(crypto_exc)}, code=503)
                return
            self.server_ref.audit("EXT_PAIRED", f"Issued AES-256-GCM wrapped PoP token for ext={ext_id}")
            self._send_json({
                "ok": True,
                "app": "KYOKO",
                "port": self.server_ref.port,
                "alg": "ECDH-P256+HKDF-SHA256+AES-256-GCM",
                **envelope,
            }, code=200)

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
            os.makedirs(batch_dir, mode=0o700, exist_ok=True)
            existing = [n for n in os.listdir(batch_dir) if not n.endswith(".part") and not n.startswith(".part_")]
            if fname not in existing and len(existing) >= MAX_BATCH_FILES:
                self._send_json({"ok": False, "error": f"Batch exceeds {MAX_BATCH_FILES} files limit."}, code=400)
                return
            dest = os.path.join(batch_dir, fname)
            if not is_within_dir(dest, batch_dir):
                self._send_json({"ok": False, "error": "Invalid filename."}, code=400)
                return
            fd, part = tempfile.mkstemp(prefix=".part_", dir=batch_dir)
            written = 0
            try:
                try:
                    os.chmod(part, 0o600)
                except OSError:
                    pass
                with os.fdopen(fd, "wb") as f:
                    while written < clen:
                        chunk = self.rfile.read(min(UPLOAD_CHUNK_BYTES, clen - written))
                        if not chunk:
                            raise IOError("Upload stream interrupted before completion.")
                        f.write(chunk)
                        written += len(chunk)
                    f.flush()
                    try:
                        os.fsync(f.fileno())
                    except OSError:
                        pass
                os.replace(part, dest)
                try:
                    os.chmod(dest, 0o600)
                except OSError:
                    pass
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
            endpoint = parsed.path.lstrip("/")

            if endpoint in ("api/ext_pair", "ext_pair"):
                self._handle_ext_pair_verify(st)
                return

            if not self._is_valid_origin():
                self.server_ref.audit("BLOCKED_ORIGIN", f"Origin={self.headers.get('Origin','')} from {self._client_ip()}")
                self._send_json({"ok": False, "error": "Forbidden origin."}, code=403)
                return

            auth_st, lock_s = self._require_auth_with_lockout(qs, allow_query=False)
            if auth_st == "locked":
                self._send_json({"ok": False, "error": f"Too many failed attempts. Wait {lock_s}s.", "retry_after": lock_s}, code=429)
                return
            if auth_st not in ("master", "ext"):
                self.server_ref.audit("UNAUTHORIZED_API", f"{self._client_ip()} -> {parsed.path}")
                self._send_json({"ok": False, "error": "Unauthorized. Check your KYOKO API token."}, code=401)
                return
            is_ext_scope = auth_st == "ext"

            if is_ext_scope and endpoint not in _EXT_ALLOWED_ENDPOINTS:
                self.server_ref.audit("EXT_SCOPE_DENIED", f"Extension token denied on {endpoint}")
                self._send_json({"ok": False, "error": "Forbidden for extension scope."}, code=403)
                return

            if endpoint in ("api/upload_file", "upload_file"):
                self._handle_stream_upload()
                return

            # Rate-limit BEFORE reading/parsing up to 32 MB JSON bodies
            ok_rate, retry_s = self.server_ref._check_rate(self._client_ip(), is_search=False)
            if not ok_rate:
                self.server_ref.audit("RATE_LIMIT", f"{self._client_ip()} (api)")
                self._send_json(
                    {"ok": False, "error": f"Rate limit reached. Please wait {retry_s}s and try again.", "retry_after": retry_s},
                    code=429,
                )
                return

            ok_len, clen, code, err = parse_content_length(self.headers.get("Content-Length"), MAX_JSON_BYTES)
            if not ok_len:
                self._send_json({"ok": False, "error": err}, code=code)
                return

            raw = self.rfile.read(clen) if clen > 0 else b"{}"
            if is_ext_scope:
                ext_tok = (self.headers.get("X-Kyoko-Token", "") or "").strip()
                pop_ok = self.server_ref.verify_ext_pop_signature(
                    tok=ext_tok,
                    method="POST",
                    path=parsed.path,
                    ts_str=(self.headers.get("X-Kyoko-Ts", "") or "").strip(),
                    req_nonce=(self.headers.get("X-Kyoko-Nonce", "") or "").strip(),
                    body_bytes=raw,
                    sig_hex=(self.headers.get("X-Kyoko-Sig", "") or "").strip(),
                )
                if not pop_ok:
                    self.server_ref.audit("EXT_POP_FAILED", f"Missing, invalid, or replayed PoP signature on {parsed.path}")
                    self._send_json({"ok": False, "error": "Extension proof-of-possession signature failed."}, code=401)
                    return
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except Exception:
                self._send_json({"ok": False, "error": "Invalid JSON payload."}, code=400)
                return
            if not check_json_depth(payload):
                self._send_json({"ok": False, "error": "JSON payload too deeply nested or large."}, code=400)
                return

            if is_ext_scope:
                if endpoint in ("api/action", "action"):
                    act = str((payload or {}).get("action") or "").strip() if isinstance(payload, dict) else ""
                    if act not in _EXT_ALLOWED_ACTIONS:
                        self.server_ref.audit("EXT_SCOPE_DENIED", f"Extension token denied action={act}")
                        self._send_json({"ok": False, "error": "Action forbidden for extension scope."}, code=403)
                        return
                    if act == "remove":
                        payload["delete_files"] = False
                elif endpoint in ("api/settings", "settings"):
                    if not isinstance(payload, dict) or not payload or any(k != "theme" for k in payload.keys()):
                        self.server_ref.audit("EXT_SCOPE_DENIED", "Extension token attempted non-theme settings update")
                        self._send_json({"ok": False, "error": "Only theme setting may be changed from extension."}, code=403)
                        return

            is_search = endpoint in ("api/action", "action") and isinstance(payload, dict) and payload.get("action") == "search"
            if is_search:
                ok_rate, retry_s = self.server_ref._check_rate(self._client_ip(), is_search=True)
                if not ok_rate:
                    self.server_ref.audit("RATE_LIMIT", f"{self._client_ip()} (search)")
                    self._send_json(
                        {"ok": False, "error": f"Rate limit reached. Please wait {retry_s}s and try again.", "retry_after": retry_s},
                        code=429,
                    )
                    return

            if endpoint in ("api/ext_token", "ext_token"):
                if not self._is_loopback_client():
                    self._send_json({"ok": False, "error": "Forbidden"}, code=403)
                    return
                ext_tok = self.server_ref.issue_ext_token(origin=self.headers.get("Origin", ""), ext_id="web_bridge")
                self._send_json({"ok": True, "token": ext_tok, "scope": "extension", "port": self.server_ref.port}, code=200)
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
                if is_ext_scope and endpoint in ("api/poll", "poll"):
                    res = _sanitize_ext_poll(res)
            except Exception as e:
                res = {"ok": False, "error": str(e)}
            self._send_json(res, code=200)

        def _resolve_download(self):
            parsed = urllib.parse.urlparse(self.path)
            qs = urllib.parse.parse_qs(parsed.query)
            auth_st, lock_s = self._require_auth_with_lockout(qs)
            if auth_st == "locked":
                return ("locked", lock_s)
            if auth_st != "master":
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
            allowed_roots = [self.server_ref.work_dir or CONFIG["WORK_DIR"]]
            for cfg_key in ("TMP_ZIPS_DIR", "UPLOADS_DIR"):
                d = CONFIG.get(cfg_key)
                if d:
                    allowed_roots.append(d)
            from app.core.security import _STATE_SECRET_NAMES
            _state_real = os.path.realpath(CONFIG["STATE_DIR"])
            if (
                real_target == _state_real
                or real_target.startswith(_state_real + os.sep)
                or os.path.basename(real_target) in _STATE_SECRET_NAMES
                or not _in_allowed_roots(real_target, allowed_roots)
            ):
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
                ok_rate, retry_s = self.server_ref._check_pair_rate(cip)
                if not ok_rate:
                    self._send_json({"ok": False, "error": f"Rate limit reached. Wait {retry_s}s.", "retry_after": retry_s}, code=429)
                    return
                step = (qs_pair.get("step") or [""])[0].strip().lower()
                ext_allowed = self._is_extension_origin(origin, st) and self.headers.get("X-Kyoko-Ext", "") == "1"
                if is_loop and step == "challenge" and ext_allowed:
                    try:
                        ch = self.server_ref.create_ext_challenge(origin=origin, client_ip=cip)
                    except RuntimeError as crypto_exc:
                        self._send_json({"ok": False, "error": str(crypto_exc)}, code=503)
                        return
                    self._send_json({
                        "ok": True,
                        "step": "challenge",
                        "app": "KYOKO",
                        "port": self.server_ref.port,
                        "alg": "ECDH-P256+HKDF-SHA256+AES-256-GCM",
                        **ch,
                    }, code=200)
                elif is_loop and sec_site != "cross-site" and self._is_authorized(qs_pair, allow_query=False):
                    ext_id = (urllib.parse.urlparse(origin).hostname or "authorized").strip().lower() if origin else "authorized"
                    ext_tok = self.server_ref.issue_ext_token(origin=origin, ext_id=ext_id)
                    self._send_json({
                        "ok": True,
                        "app": "KYOKO",
                        "port": self.server_ref.port,
                        "token": ext_tok,
                        "scope": "extension",
                        "expires_in": 86400,
                        "torrent_engine_mode": st.get("torrent_engine_mode", "auto"),
                    }, code=200)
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

            if path == "/static/webtorrent.min.js":
                wt_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "static", "webtorrent.min.js")
                if os.path.isfile(wt_path):
                    with open(wt_path, "rb") as _wf:
                        raw = _wf.read()
                    body, gz = self._maybe_gzip(raw)
                    self.send_response(200)
                    self._send_cors()
                    self.send_header("Content-Type", "text/javascript; charset=utf-8")
                    self.send_header("Cache-Control", "public, max-age=86400")
                    if gz:
                        self.send_header("Content-Encoding", "gzip")
                        self.send_header("Vary", "Accept-Encoding")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if not head_only:
                        self.wfile.write(body)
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
                qs_route = urllib.parse.parse_qs(parsed.query)
                if "token" in qs_route and self._is_authorized(qs_route):
                    clean_qs = [(k, v) for k, vals in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True) if k != "token" for v in (vals if isinstance(vals, list) else [vals])]
                    clean_url = path + (("?" + urllib.parse.urlencode(clean_qs)) if clean_qs else "")
                    self.send_response(302)
                    self.send_header("Set-Cookie", self._session_cookie_header())
                    self.send_header("Location", clean_url)
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                route = "/terms" if path == "/tos" else ("/dashboard" if path in ("/hub", "/workstation") else ("/" if path in ("/index.html", "/home") else path))
                html_text = self.server_ref.page_provider(route)
                can_mint_cookie = self._is_loopback_client() or self._is_authorized(qs_route)
                self._send_html(html_text, 200, head_only=head_only, set_cookie=can_mint_cookie)
                return

            if path == "/thumb":
                status, target = self._resolve_download()
                if status == "locked":
                    self._send_json({"ok": False, "error": f"Too many failed attempts. Wait {target}s.", "retry_after": target}, code=429)
                    return
                ext = os.path.splitext(target or "")[1].lower()
                mime_map = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}
                max_thumb = 12 * 1024 * 1024
                if status != "ok" or ext not in mime_map:
                    self.send_response(404)
                    self._send_cors()
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                try:
                    with open(target, "rb") as tfh:
                        data = tfh.read(max_thumb + 1)
                except OSError:
                    data = None
                if data is None or len(data) > max_thumb:
                    self.send_response(404)
                    self._send_cors()
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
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
                auth_st, lock_s = self._require_auth_with_lockout(qs)
                if auth_st == "locked":
                    self._send_json({"ok": False, "error": f"Too many failed attempts. Wait {lock_s}s.", "retry_after": lock_s}, code=429)
                    return
                if auth_st != "master":
                    self._send_json({"ok": False, "error": "Unauthorized"}, code=401)
                    return
                raw_path = (qs.get("path") or [""])[0]
                if not raw_path:
                    self._send_json({"ok": False, "error": "Missing file path."}, code=400)
                    return
                cand = os.path.realpath(os.path.abspath(raw_path))
                allowed_roots = [
                    self.server_ref._get_settings().get("download_dir", CONFIG["WORK_DIR"]),
                    self.server_ref.work_dir,
                    CONFIG["WORK_DIR"],
                ]
                for cfg_key in ("TMP_ZIPS_DIR", "UPLOADS_DIR"):
                    d = CONFIG.get(cfg_key)
                    if d:
                        allowed_roots.append(d)
                from app.core.security import _STATE_SECRET_NAMES
                _state_real = os.path.realpath(CONFIG["STATE_DIR"])
                if (
                    cand == _state_real
                    or cand.startswith(_state_real + os.sep)
                    or os.path.basename(cand) in _STATE_SECRET_NAMES
                    or not _in_allowed_roots(cand, allowed_roots)
                    or not os.path.isfile(cand)
                ):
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
                auth_st, lock_s = self._require_auth_with_lockout(qs)
                if auth_st == "locked":
                    self._send_json({"ok": False, "error": f"Too many failed attempts. Wait {lock_s}s.", "retry_after": lock_s}, code=429)
                    return
                if auth_st != "master":
                    self._send_json({"ok": False, "error": "Unauthorized"}, code=401)
                    return
                zid = re.sub(r"[^a-fA-F0-9]", "", (qs.get("id") or [""])[0])
                zip_dir = CONFIG["TMP_ZIPS_DIR"]
                target_zip = None
                if zid and os.path.isdir(zip_dir):
                    for fn in os.listdir(zip_dir):
                        if fn.startswith(zid + "__") and fn.endswith(".zip"):
                            cand = os.path.realpath(os.path.join(zip_dir, fn))
                            if _in_allowed_roots(cand, [zip_dir]) and os.path.isfile(cand):
                                target_zip = cand
                                break
                if not target_zip:
                    self._send_json({"ok": False, "error": "Zip archive expired or not found."}, code=404)
                    return
                raw_dl_name = os.path.basename(target_zip).split("__", 1)[-1]
                dl_name = re.sub(r'[\r\n"\\]+', '_', raw_dl_name) or "kyoko_bundle.zip"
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
            if status == "locked":
                self._send_json({"ok": False, "error": f"Too many failed attempts. Wait {target}s.", "retry_after": target}, code=429)
                return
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
                m = re.match(r"bytes=(\d*)-(\d*)$", range_hdr.strip())
                s_str, e_str = (m.group(1), m.group(2)) if m else ("", "")
                if not m or (not s_str and not e_str) or file_size == 0:
                    self.send_response(416)
                    self._send_cors()
                    self.send_header("Content-Range", f"bytes */{file_size}")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                if s_str and e_str:
                    start = int(s_str)
                    end = min(int(e_str), file_size - 1)
                elif s_str:
                    start = int(s_str)
                elif e_str:
                    suffix_len = int(e_str)
                    if suffix_len <= 0:
                        self.send_response(416)
                        self._send_cors()
                        self.send_header("Content-Range", f"bytes */{file_size}")
                        self.send_header("Content-Length", "0")
                        self.end_headers()
                        return
                    start = max(0, file_size - suffix_len)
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
