import os
import re
import gzip
import hashlib
import hmac
import json
import time
import base64
import secrets
import tempfile
import threading
import ipaddress
import urllib.parse
from collections import defaultdict, deque
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.core.config import CONFIG, IN_COLAB
from app.core.security import load_or_create_api_token, rotate_api_token, get_crypto, _atomic_write_private
from app.server.routes import build_handler_class

_LOG_CTRL_RE = re.compile(r"[\x00-\x1f\x7f]+")
_MAX_TRACKED_IPS = 4096
_EXT_CHALLENGE_TTL = 30.0
_EXT_MAX_CHALLENGES = 64
_EXT_TOKEN_TTL = 86400.0
_EXT_MAX_TOKENS = 32
_EXT_PAIR_RATE_LIMIT = 60

class CryptoUnavailableError(RuntimeError):
    """Raised when optional cryptography dependency is missing for /api/ext_pair."""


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
        self.lan_tls_error = None
        self._server = None
        self._thread = None
        self._lock = threading.Lock()
        self._rate_api = defaultdict(deque)
        self._rate_search = defaultdict(deque)
        self._rate_api_day = {}
        self._rate_search_day = {}
        self._rate_pair = defaultdict(deque)
        self._sec_log = deque(maxlen=250)
        self._auth_fails = defaultdict(deque)
        self._auth_locked_until = {}
        self._ext_handshake_key = secrets.token_bytes(32)
        self._ext_challenges = {}
        self._ext_tokens = {}
        self._last_prune_ts = 0.0

    def _get_settings(self):
        if callable(self.settings_provider):
            try:
                return self.settings_provider() or {}
            except Exception:
                return {}
        return {}

    def _prune_ip_maps_locked(self, now):
        if now - self._last_prune_ts < 30.0 and (
            len(self._rate_api) < _MAX_TRACKED_IPS
            and len(self._rate_search) < _MAX_TRACKED_IPS
            and len(self._auth_fails) < _MAX_TRACKED_IPS
            and len(self._auth_locked_until) < _MAX_TRACKED_IPS
        ):
            return
        self._last_prune_ts = now
        window = 60.0
        for mp in (self._rate_api, self._rate_search, self._auth_fails):
            stale = [ip for ip, q in mp.items() if not q or (now - q[-1]) > window]
            for ip in stale:
                mp.pop(ip, None)
            if len(mp) > _MAX_TRACKED_IPS:
                overflow = len(mp) - _MAX_TRACKED_IPS
                for ip in sorted(mp, key=lambda k: mp[k][-1] if mp[k] else 0.0)[:overflow]:
                    mp.pop(ip, None)
        expired_locks = [ip for ip, until in self._auth_locked_until.items() if until <= now]
        for ip in expired_locks:
            self._auth_locked_until.pop(ip, None)
        if len(self._auth_locked_until) > _MAX_TRACKED_IPS:
            overflow = len(self._auth_locked_until) - _MAX_TRACKED_IPS
            for ip in sorted(self._auth_locked_until, key=lambda k: self._auth_locked_until[k])[:overflow]:
                self._auth_locked_until.pop(ip, None)

    def audit(self, event, detail=""):
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        from app.core.security import sanitize_log_text
        clean_ev = _LOG_CTRL_RE.sub(" ", str(event or "")).strip()[:64]
        clean_dt = _LOG_CTRL_RE.sub(" ", sanitize_log_text(detail)).strip()[:1024]
        line = f"[{ts}] {clean_ev}: {clean_dt}" if clean_dt else f"[{ts}] {clean_ev}"
        with self._lock:
            self._sec_log.append(line)
        s = self._get_settings()
        if s.get("security_audit_enabled", True):
            try:
                log_path = CONFIG.get("SECURITY_LOG_FILE")
                if log_path:
                    log_dir = os.path.dirname(os.path.abspath(log_path)) or "."
                    os.makedirs(log_dir, mode=0o700, exist_ok=True)
                    try:
                        os.chmod(log_dir, 0o700)
                    except OSError:
                        pass
                    with self._lock:
                        fd = os.open(log_path, os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o600)
                        try:
                            os.chmod(log_path, 0o600)
                        except OSError:
                            pass
                        with os.fdopen(fd, "a", encoding="utf-8") as f:
                            f.write(line + "\n")
                        if os.path.getsize(log_path) > 512 * 1024:
                            with open(log_path, "rb") as rf:
                                rf.seek(-128 * 1024, os.SEEK_END)
                                tail = rf.read()
                            nl = tail.find(b"\n")
                            if nl != -1:
                                tail = tail[nl + 1:]
                            tfd, tmp_log = tempfile.mkstemp(prefix=".seclog_", dir=log_dir)
                            try:
                                try:
                                    os.chmod(tmp_log, 0o600)
                                except OSError:
                                    pass
                                with os.fdopen(tfd, "wb") as wf:
                                    wf.write(tail)
                                os.replace(tmp_log, log_path)
                                try:
                                    os.chmod(log_path, 0o600)
                                except OSError:
                                    pass
                            except Exception:
                                try:
                                    os.unlink(tmp_log)
                                except OSError:
                                    pass
            except Exception:
                pass

    def get_security_logs(self):
        with self._lock:
            return list(self._sec_log)

    def rotate_token(self):
        with self._lock:
            self.token = rotate_api_token()
            self._ext_tokens.clear()
            self._ext_challenges.clear()
            tok = self.token
        self.audit("TOKEN_ROTATED", "128-character API token & session cookie rotated")
        return tok

    def _check_pair_rate(self, client_ip):
        now = time.time()
        window = 60.0
        with self._lock:
            self._prune_ip_maps_locked(now)
            q = self._rate_pair[client_ip]
            while q and (now - q[0]) > window:
                q.popleft()
            if len(q) >= _EXT_PAIR_RATE_LIMIT:
                return False, max(1, int(window - (now - q[0])))
            q.append(now)
        return True, 0

    def _prune_ext_state_locked(self, now):
        exp_c = [n for n, info in self._ext_challenges.items() if (now - info[1]) > _EXT_CHALLENGE_TTL]
        for n in exp_c:
            self._ext_challenges.pop(n, None)
        if len(self._ext_challenges) > _EXT_MAX_CHALLENGES:
            oldest = sorted(self._ext_challenges.items(), key=lambda kv: kv[1][1])[: len(self._ext_challenges) - _EXT_MAX_CHALLENGES]
            for n, _ in oldest:
                self._ext_challenges.pop(n, None)
        exp_t = [t for t, info in self._ext_tokens.items() if info["expires"] <= now]
        for t in exp_t:
            self._ext_tokens.pop(t, None)
        if len(self._ext_tokens) > _EXT_MAX_TOKENS:
            oldest_t = sorted(self._ext_tokens.items(), key=lambda kv: kv[1]["created"])[: len(self._ext_tokens) - _EXT_MAX_TOKENS]
            for t, _ in oldest_t:
                self._ext_tokens.pop(t, None)

    def create_ext_challenge(self, origin, client_ip):
        try:
            from cryptography.hazmat.primitives import serialization
            from cryptography.hazmat.primitives.asymmetric import ec
        except ImportError as exc:
            raise CryptoUnavailableError("Extension pairing requires the 'cryptography' package.") from exc

        now = time.time()
        ts = int(now)
        nonce = secrets.token_hex(32)
        msg = f"{origin}|{nonce}|{ts}|{self.port}".encode("utf-8")
        mac = hmac.new(self._ext_handshake_key, msg, hashlib.sha256).hexdigest()
        priv = ec.generate_private_key(ec.SECP256R1())
        pub_raw = priv.public_key().public_bytes(
            encoding=serialization.Encoding.X962,
            format=serialization.PublicFormat.UncompressedPoint,
        )
        server_pub_b64 = base64.b64encode(pub_raw).decode("ascii")
        with self._lock:
            self._prune_ext_state_locked(now)
            self._ext_challenges[nonce] = (origin, now, mac, client_ip, priv)
        return {
            "nonce": nonce,
            "ts": ts,
            "challenge_mac": mac,
            "server_pub": server_pub_b64,
            "ttl": int(_EXT_CHALLENGE_TTL),
        }

    def verify_ext_challenge_and_derive_key(self, origin, nonce, ts, challenge_mac, client_nonce, client_pub_b64, proof, client_ip):
        try:
            from cryptography.hazmat.primitives import hashes, serialization
            from cryptography.hazmat.primitives.asymmetric import ec
            from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        except ImportError as exc:
            raise CryptoUnavailableError("Extension pairing requires the 'cryptography' package.") from exc

        now = time.time()
        if (
            not isinstance(nonce, str) or len(nonce) != 64
            or not isinstance(challenge_mac, str) or len(challenge_mac) != 64
            or not isinstance(client_nonce, str) or not (32 <= len(client_nonce) <= 128)
            or not isinstance(client_pub_b64, str) or not (80 <= len(client_pub_b64) <= 160)
            or not isinstance(proof, str) or len(proof) != 64
        ):
            return None
        with self._lock:
            self._prune_ext_state_locked(now)
            entry = self._ext_challenges.pop(nonce, None)
        if not entry:
            return None
        stored_origin, created_at, stored_mac, stored_ip, server_priv = entry
        if (now - created_at) > _EXT_CHALLENGE_TTL:
            return None
        if not hmac.compare_digest(stored_origin, origin) or not hmac.compare_digest(stored_ip, client_ip):
            return None
        if not hmac.compare_digest(stored_mac, challenge_mac):
            return None
        try:
            if abs(int(ts) - int(created_at)) > 5:
                return None
        except (TypeError, ValueError):
            return None
        expected_proof = hashlib.sha256(
            f"{stored_mac}:{client_nonce}:{origin}:{self.port}:{client_pub_b64}".encode("utf-8")
        ).hexdigest()
        if not hmac.compare_digest(expected_proof, proof.lower()):
            return None
        try:
            client_pub_raw = base64.b64decode(client_pub_b64, validate=True)
            if len(client_pub_raw) != 65 or client_pub_raw[0] != 0x04:
                return None
            client_pub = ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), client_pub_raw)
            shared = server_priv.exchange(ec.ECDH(), client_pub)
            salt = hashlib.sha256(f"{nonce}:{client_nonce}".encode("utf-8")).digest()
            info = f"KYOKO-EXT-HANDSHAKE-V2|{origin}|{self.port}".encode("utf-8")
            aes_key = HKDF(algorithm=hashes.SHA256(), length=32, salt=salt, info=info).derive(shared)
            return aes_key
        except Exception:
            return None

    def encrypt_ext_handshake_bundle(self, aes_key, origin, nonce, client_nonce, payload_dict):
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        except ImportError as exc:
            raise CryptoUnavailableError("Extension pairing requires the 'cryptography' package.") from exc

        iv = secrets.token_bytes(12)
        aad = f"KYOKO-EXT-V2|{origin}|{self.port}|{nonce}|{client_nonce}".encode("utf-8")
        plaintext = json.dumps(payload_dict, separators=(",", ":")).encode("utf-8")
        ct = AESGCM(aes_key).encrypt(iv, plaintext, aad)
        return {
            "iv": base64.b64encode(iv).decode("ascii"),
            "ciphertext": base64.b64encode(ct).decode("ascii"),
        }

    def issue_ext_token(self, origin="", ext_id="", pop_key=None, require_pop=False):
        now = time.time()
        tok = "kye_" + secrets.token_urlsafe(32)
        with self._lock:
            self._prune_ext_state_locked(now)
            self._ext_tokens[tok] = {
                "origin": str(origin or ""),
                "ext_id": str(ext_id or ""),
                "created": now,
                "expires": now + _EXT_TOKEN_TTL,
                "pop_key": pop_key if isinstance(pop_key, (bytes, bytearray)) and len(pop_key) == 32 else None,
                "require_pop": bool(require_pop and pop_key is not None),
                "seen_nonces": {},
            }
        return tok

    def get_ext_token_info(self, tok):
        if not isinstance(tok, str) or not tok.startswith("kye_"):
            return None
        now = time.time()
        matched = None
        with self._lock:
            self._prune_ext_state_locked(now)
            for candidate, info in self._ext_tokens.items():
                if hmac.compare_digest(candidate, tok) and info["expires"] > now:
                    matched = {"token": candidate, "require_pop": bool(info.get("require_pop", False))}
        return matched

    def verify_ext_pop_signature(self, tok, method, path, ts_str, req_nonce, body_bytes, sig_hex):
        if not isinstance(tok, str) or not tok.startswith("kye_"):
            return False
        now = time.time()
        with self._lock:
            self._prune_ext_state_locked(now)
            target_key = None
            target_info = None
            for candidate, info in self._ext_tokens.items():
                if hmac.compare_digest(candidate, tok) and info["expires"] > now:
                    target_key = candidate
                    target_info = info
            if target_info is None:
                return False
            if not target_info.get("require_pop"):
                return True
            pop_key = target_info.get("pop_key")
            if not pop_key or not ts_str or not req_nonce or not sig_hex:
                return False
            if not (16 <= len(req_nonce) <= 128) or len(sig_hex) != 64:
                return False
            try:
                ts_val = int(ts_str)
            except (TypeError, ValueError):
                return False
            if abs(now - ts_val) > 60.0:
                return False
            seen = target_info["seen_nonces"]
            stale_n = [n for n, t0 in seen.items() if (now - t0) > 120.0]
            for n in stale_n:
                seen.pop(n, None)
            if req_nonce in seen or len(seen) > 2048:
                return False
            body_hash = hashlib.sha256(body_bytes or b"").hexdigest()
            canonical = f"{method.upper()}\n{path}\n{ts_val}\n{req_nonce}\n{body_hash}".encode("utf-8")
            expected = hmac.new(pop_key, canonical, hashlib.sha256).hexdigest()
            if not hmac.compare_digest(expected, sig_hex.lower()):
                return False
            seen[req_nonce] = now
            return True

    def is_valid_ext_token(self, tok):
        return self.get_ext_token_info(tok) is not None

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
        from app.core.guards import (
            MAX_API_PER_DAY,
            MAX_API_PER_MIN,
            MAX_SEARCH_PER_DAY,
            MAX_SEARCH_PER_MIN,
        )
        s = self._get_settings()
        soft = int(s.get("search_rate_limit", 1000) if is_search else s.get("api_rate_limit", 5000))
        hard_min = MAX_SEARCH_PER_MIN if is_search else MAX_API_PER_MIN
        hard_day = MAX_SEARCH_PER_DAY if is_search else MAX_API_PER_DAY
        limit = min(soft, hard_min) if soft > 0 else hard_min
        now = time.time()
        window = 60.0
        day_key = int(now // 86400)
        with self._lock:
            self._prune_ip_maps_locked(now)
            bucket = self._rate_search[client_ip] if is_search else self._rate_api[client_ip]
            while bucket and (now - bucket[0]) > window:
                bucket.popleft()
            if len(bucket) >= limit:
                retry = max(1, int(window - (now - bucket[0])))
                return False, retry
            day_map = self._rate_search_day if is_search else self._rate_api_day
            if len(day_map) > _MAX_TRACKED_IPS:
                day_map.clear()
            rec = day_map.get(client_ip)
            if not rec or rec[0] != day_key:
                rec = [day_key, 0]
                day_map[client_ip] = rec
            if rec[1] >= hard_day:
                retry = max(1, int(((day_key + 1) * 86400) - now))
                return False, retry
            bucket.append(now)
            rec[1] += 1
        return True, 0

    def _check_auth_lockout(self, client_ip):
        now = time.time()
        with self._lock:
            self._prune_ip_maps_locked(now)
            until = self._auth_locked_until.get(client_ip, 0.0)
            if until > now:
                return False, max(1, int(until - now))
            if client_ip in self._auth_locked_until:
                del self._auth_locked_until[client_ip]
        return True, 0

    def _record_auth_failure(self, client_ip):
        now = time.time()
        locked = False
        with self._lock:
            self._prune_ip_maps_locked(now)
            q = self._auth_fails[client_ip]
            while q and (now - q[0]) > 60.0:
                q.popleft()
            q.append(now)
            if len(q) >= 10:
                self._auth_locked_until[client_ip] = now + 60.0
                q.clear()
                locked = True
        if locked:
            self.audit("AUTH_LOCKOUT", f"{client_ip} locked out for 60s after repeated auth failures")

    def _clear_auth_failures(self, client_ip):
        with self._lock:
            self._auth_fails.pop(client_ip, None)

    def start(self):
        s = self._get_settings()
        lan_ok = bool(s.get("lan_enabled", False)) and not IN_COLAB
        self.bind_host = "0.0.0.0" if lan_ok else "127.0.0.1"
        Handler = build_handler_class(self)
        Handler.timeout = 30

        class ReusableThreadingHTTPServer(ThreadingHTTPServer):
            allow_reuse_address = True
            daemon_threads = True

        bind_port = self.preferred_port if self.preferred_port is not None else 0
        try:
            self._server = ReusableThreadingHTTPServer((self.bind_host, bind_port), Handler)
        except OSError:
            self._server = ReusableThreadingHTTPServer((self.bind_host, 0), Handler)

        self.port = self._server.server_address[1]
        self.scheme = "http"
        if lan_ok and bool(s.get("lan_tls", False)):
            try:
                import ipaddress as _ipaddr
                import ssl as _ssl
                import datetime as _dt
                from cryptography import x509
                from cryptography.hazmat.primitives import hashes, serialization
                from cryptography.hazmat.primitives.asymmetric import rsa
                from cryptography.x509.oid import NameOID

                sdir = CONFIG["STATE_DIR"]
                os.makedirs(sdir, mode=0o700, exist_ok=True)
                cert_path = os.path.join(sdir, "lan_tls_cert.pem")
                key_path = os.path.join(sdir, "lan_tls_key.pem")
                if not (os.path.isfile(cert_path) and os.path.isfile(key_path)):
                    pkey = rsa.generate_private_key(public_exponent=65537, key_size=2048)
                    subj = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "KYOKO Local LAN")])
                    now_utc = _dt.datetime.now(_dt.timezone.utc)
                    import socket as _sock
                    sans = [
                        x509.DNSName("localhost"),
                        x509.IPAddress(_ipaddr.ip_address("127.0.0.1")),
                    ]
                    seen_ips = {"127.0.0.1"}
                    try:
                        with _sock.socket(_sock.AF_INET, _sock.SOCK_DGRAM) as _ps:
                            _ps.connect(("8.8.8.8", 80))
                            lan_ip = _ps.getsockname()[0]
                            if lan_ip and lan_ip not in seen_ips:
                                sans.append(x509.IPAddress(_ipaddr.ip_address(lan_ip)))
                                seen_ips.add(lan_ip)
                    except OSError:
                        pass
                    cert = (
                        x509.CertificateBuilder()
                        .subject_name(subj)
                        .issuer_name(subj)
                        .public_key(pkey.public_key())
                        .serial_number(x509.random_serial_number())
                        .not_valid_before(now_utc - _dt.timedelta(days=1))
                        .not_valid_after(now_utc + _dt.timedelta(days=365))
                        .add_extension(x509.SubjectAlternativeName(sans), critical=False)
                        .sign(pkey, hashes.SHA256())
                    )
                    key_pem = pkey.private_bytes(
                        serialization.Encoding.PEM,
                        serialization.PrivateFormat.TraditionalOpenSSL,
                        serialization.NoEncryption(),
                    )
                    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
                    _atomic_write_private(key_path, key_pem)
                    _atomic_write_private(cert_path, cert_pem)
                ctx = _ssl.SSLContext(_ssl.PROTOCOL_TLS_SERVER)
                ctx.minimum_version = _ssl.TLSVersion.TLSv1_2
                ctx.load_cert_chain(certfile=cert_path, keyfile=key_path)
                self._server.socket = ctx.wrap_socket(self._server.socket, server_side=True)
                self.scheme = "https"
                self.lan_tls_error = None
            except Exception as tls_exc:
                # Fail closed: never leave an unencrypted 0.0.0.0 listener running when LAN TLS fails.
                self.lan_tls_error = str(tls_exc)
                self.audit("LAN_TLS_ERROR", f"Failed to enable LAN TLS; rebinding loopback-only (127.0.0.1): {tls_exc}")
                try:
                    self._server.server_close()
                except Exception:
                    pass
                self.bind_host = "127.0.0.1"
                self.scheme = "http"
                try:
                    self._server = ReusableThreadingHTTPServer((self.bind_host, bind_port), Handler)
                except OSError:
                    self._server = ReusableThreadingHTTPServer((self.bind_host, 0), Handler)
                self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()
        self.audit("SERVER_STARTED", f"Listening on {self.scheme}://{self.bind_host}:{self.port}")
        return self.port

    def stop(self):
        if self._server:
            try:
                self._server.shutdown()
                self._server.server_close()
            except Exception:
                pass
            self._server = None
