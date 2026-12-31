import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
import traceback
"""SSRF-safe external URL fetching, panic wipe, and at-rest secret encryption (split from app/core/security.py)."""
from app.core.security import *
from app.core.security import _atomic_write_private, _chmod_private, _ensure_private_dir

def _is_non_public_ip(ip):
    """Return True if an IPv4/IPv6 address (incl. mapped/CGNAT/special ranges) is non-public."""
    from app.core.guards import is_non_public_ip
    return is_non_public_ip(ip)

_LAN_NETS = (
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("fc00::/7"),
)
_ALWAYS_BLOCKED_NETS = (
    ipaddress.ip_network("169.254.0.0/16"),  # link-local & cloud metadata
    ipaddress.ip_network("100.64.0.0/10"),   # CGNAT
    ipaddress.ip_network("0.0.0.0/8"),       # unspecified
    ipaddress.ip_network("198.18.0.0/15"),   # benchmark
    ipaddress.ip_network("224.0.0.0/4"),     # multicast
    ipaddress.ip_network("240.0.0.0/4"),     # reserved / broadcast
    ipaddress.ip_network("fe80::/10"),       # IPv6 link-local
    ipaddress.ip_network("ff00::/8"),        # IPv6 multicast
    ipaddress.ip_network("fd00:ec2::/32"),   # AWS IMDSv2 IPv6
)

def _unwrap_ip(ip):
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return ip.ipv4_mapped
        if ip in ipaddress.ip_network("64:ff9b::/96"):
            return ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
    return ip

def _is_ip_allowed_for_policy(ip, allow_lan=False, allow_loopback=False):
    """Strict per-class SSRF check. Cloud metadata, link-local, CGNAT, and multicast are ALWAYS blocked."""
    uip = _unwrap_ip(ip)
    if uip.is_unspecified or uip.is_multicast or uip.is_link_local:
        return False
    for net in _ALWAYS_BLOCKED_NETS:
        if uip.version == net.version and uip in net:
            return False
    if uip.is_loopback:
        return bool(allow_loopback)
    if any(uip.version == net.version and uip in net for net in _LAN_NETS):
        return bool(allow_lan)
    return not _is_non_public_ip(uip)

def validate_safe_external_url(url, allow_lan=False, allow_loopback=False, blocked_ports=None, skip_dns_resolve=False):
    """Block file://, metadata, and non-public IPs unless explicitly scoped to LAN/loopback custom indexers."""
    raw = str(url or "").strip()
    if raw.lower().startswith("magnet:?"):
        return True, raw, ""
    if "://" not in raw and not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw):
        raw = "https://" + raw
    parsed = urllib.parse.urlparse(raw)
    if parsed.scheme.lower() not in ("http", "https"):
        return False, "", "Only http:// and https:// URLs are allowed."
    host = (parsed.hostname or "").strip().lower().rstrip(".")
    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    if not host or host.endswith(".internal") or host in ("metadata.google.internal", "metadata", "instance-data"):
        return False, "", "Blocked internal/metadata hostname (SSRF protection)."
    is_loopback_host = host in ("localhost", "localhost.localdomain") or host.endswith(".localhost")
    is_mdns_host = host.endswith(".local")
    if is_loopback_host and not allow_loopback:
        return False, "", "Blocked localhost hostname (SSRF protection)."
    if is_mdns_host and not allow_lan:
        return False, "", "Blocked .local hostname (SSRF protection)."
    bports = {int(p) for p in (blocked_ports or ()) if p}
    try:
        packed = socket.inet_aton(host)
        ip = ipaddress.IPv4Address(packed)
        if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
            return False, "", f"Blocked non-public IP address ({ip}) by SSRF guard."
        if _unwrap_ip(ip).is_loopback and port in bports:
            return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
    except OSError:
        pass
    if skip_dns_resolve:
        try:
            ip = ipaddress.ip_address(host)
            if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
                return False, "", f"Blocked non-public IP ({ip}) by SSRF guard."
            if _unwrap_ip(ip).is_loopback and port in bports:
                return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
        except ValueError:
            pass
    else:
        try:
            infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
            if not infos:
                return False, "", "Could not resolve hostname (SSRF protection)."
            for info in infos:
                ip = ipaddress.ip_address(info[4][0])
                if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
                    return False, "", f"Blocked non-public IP address ({ip}) by SSRF guard."
                if _unwrap_ip(ip).is_loopback and port in bports:
                    return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
        except socket.gaierror:
            try:
                ip = ipaddress.ip_address(host)
                if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
                    return False, "", f"Blocked non-public IP ({ip}) by SSRF guard."
                if _unwrap_ip(ip).is_loopback and port in bports:
                    return False, "", "Blocked loopback request targeting Kyoko's own port (SSRF protection)."
            except ValueError:
                return False, "", "Could not resolve hostname (SSRF protection)."
        except Exception as e:
            return False, "", f"Invalid URL: {e}"
    return True, raw, ""

def _resolve_pinned_public_ip(host, port, allow_lan=False, allow_loopback=False):
    """Resolve host and return (ip_str, family) only if ALL returned addresses match the SSRF policy."""
    infos = socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)
    if not infos:
        raise OSError("Could not resolve hostname.")
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if not _is_ip_allowed_for_policy(ip, allow_lan=allow_lan, allow_loopback=allow_loopback):
            raise ValueError(f"Blocked non-public IP address ({ip}) by SSRF guard.")
    return infos[0][4][0], infos[0][0]

def open_safe_external_url(url, headers=None, timeout=10, max_redirects=5, proxy=None, allow_lan=False, allow_loopback=False, blocked_ports=None, method="GET", data=None):
    """Fetch an external HTTP(S) URL with DNS-rebinding IP pinning, per-hop redirect checks, and per-request SOCKS/HTTP proxy support."""
    import http.client
    import ssl
    import urllib.error

    current_url = url
    req_headers = dict(headers or {})
    proxy_str = str(proxy or "").strip()

    proxy_parsed = None
    if proxy_str:
        p = urllib.parse.urlparse(proxy_str if "://" in proxy_str else f"http://{proxy_str}")
        scheme_p = (p.scheme or "").lower()
        if scheme_p not in ("http", "https", "socks4", "socks4a", "socks5", "socks5h"):
            raise urllib.error.URLError("Unsupported proxy scheme (fail-closed).")
        if scheme_p.startswith("socks"):
            try:
                import socks as _socks  # noqa: F401
            except Exception:
                raise urllib.error.URLError("SOCKS proxy requires PySocks (fail-closed).")
        proxy_parsed = p

    use_remote_dns = proxy_parsed is not None and (proxy_parsed.scheme or "").lower() in ("socks5h", "socks4a")
    initial_origin = None
    started_local = False
    for hop in range(max_redirects + 1):
        hop_lan = allow_lan if (hop == 0 or started_local) else False
        hop_loop = allow_loopback if (hop == 0 or started_local) else False
        ok, clean, err = validate_safe_external_url(
            current_url,
            allow_lan=hop_lan,
            allow_loopback=hop_loop,
            blocked_ports=blocked_ports,
            skip_dns_resolve=use_remote_dns,
        )
        if not ok:
            raise urllib.error.URLError(err or "Blocked URL")

        parsed = urllib.parse.urlparse(clean)
        scheme = parsed.scheme.lower()
        host = (parsed.hostname or "").strip().lower().rstrip(".")
        port = parsed.port or (443 if scheme == "https" else 80)
        if hop == 0:
            initial_origin = (host, port)
            if use_remote_dns:
                try:
                    started_local = _is_non_public_ip(ipaddress.ip_address(host))
                except ValueError:
                    started_local = False
            else:
                try:
                    _p_ip, _ = _resolve_pinned_public_ip(host, port, allow_lan=hop_lan, allow_loopback=hop_loop)
                    started_local = _is_non_public_ip(ipaddress.ip_address(_p_ip))
                except Exception:
                    started_local = False
        elif started_local and (host, port) != initial_origin:
            raise urllib.error.URLError("Blocked cross-host redirect from local/LAN custom indexer (SSRF protection).")
        target = (parsed.path or "/") + (f"?{parsed.query}" if parsed.query else "")

        _SENSITIVE_HDRS = {"authorization", "proxy-authorization", "cookie", "x-apikey", "auth-key"}
        if hop > 0 and (host, port) != initial_origin:
            hdrs = {k: v for k, v in req_headers.items() if k.lower() not in _SENSITIVE_HDRS}
        else:
            hdrs = dict(req_headers)
        if not any(k.lower() == "host" for k in hdrs):
            default_port = 443 if scheme == "https" else 80
            hdrs["Host"] = f"[{host}]" if ":" in host else host
            if port != default_port:
                hdrs["Host"] += f":{port}"

        conn = None
        try:
            if proxy_parsed is not None and (proxy_parsed.scheme or "").lower() in ("http", "https"):
                phost = proxy_parsed.hostname or ""
                pport = proxy_parsed.port or (443 if proxy_parsed.scheme.lower() == "https" else 8080)
                if proxy_parsed.scheme.lower() == "https":
                    conn = http.client.HTTPSConnection(phost, pport, timeout=timeout, context=ssl.create_default_context())
                else:
                    conn = http.client.HTTPConnection(phost, pport, timeout=timeout)
                proxy_auth_hdr = None
                if proxy_parsed.username is not None:
                    creds = f"{urllib.parse.unquote(proxy_parsed.username)}:{urllib.parse.unquote(proxy_parsed.password or '')}".encode("utf-8")
                    proxy_auth_hdr = "Basic " + base64.b64encode(creds).decode("ascii")
                if scheme == "https":
                    tunnel_hdrs = {"Proxy-Authorization": proxy_auth_hdr} if proxy_auth_hdr else None
                    conn.set_tunnel(host, port, headers=tunnel_hdrs)
                else:
                    target = clean
                    if proxy_auth_hdr:
                        hdrs["Proxy-Authorization"] = proxy_auth_hdr
            elif proxy_parsed is not None and (proxy_parsed.scheme or "").lower().startswith("socks"):
                import socks as _socks
                pscheme = proxy_parsed.scheme.lower()
                stype = _socks.SOCKS4 if pscheme in ("socks4", "socks4a") else _socks.SOCKS5
                rdns = pscheme in ("socks5h", "socks4a")
                phost = proxy_parsed.hostname or ""
                pport = proxy_parsed.port or 1080
                puser = urllib.parse.unquote(proxy_parsed.username) if proxy_parsed.username else None
                ppass = urllib.parse.unquote(proxy_parsed.password) if proxy_parsed.password else None

                class _SocksMixin:
                    def _make_socks_sock(self):
                        s = _socks.socksocket()
                        s.set_proxy(stype, phost, pport, rdns=rdns, username=puser, password=ppass)
                        s.settimeout(self.timeout)
                        s.connect((host, port))
                        return s

                if scheme == "https":
                    ctx = ssl.create_default_context()

                    class _SocksHTTPSConnection(_SocksMixin, http.client.HTTPSConnection):
                        def connect(self):
                            raw_s = self._make_socks_sock()
                            self.sock = ctx.wrap_socket(raw_s, server_hostname=host)

                    conn = _SocksHTTPSConnection(host, port, timeout=timeout, context=ctx)
                else:
                    class _SocksHTTPConnection(_SocksMixin, http.client.HTTPConnection):
                        def connect(self):
                            self.sock = self._make_socks_sock()

                    conn = _SocksHTTPConnection(host, port, timeout=timeout)
            else:
                try:
                    pinned_ip, _fam = _resolve_pinned_public_ip(host, port, allow_lan=hop_lan, allow_loopback=hop_loop)
                except ValueError as ve:
                    raise urllib.error.URLError(str(ve))
                except Exception as e:
                    raise urllib.error.URLError(f"Could not resolve hostname: {e}")

                if scheme == "https":
                    ctx = ssl.create_default_context()

                    class _PinnedHTTPSConnection(http.client.HTTPSConnection):
                        def connect(self):
                            raw_s = socket.create_connection((pinned_ip, port), self.timeout, self.source_address)
                            if self._tunnel_host:
                                self.sock = raw_s
                                self._tunnel()
                            self.sock = ctx.wrap_socket(raw_s, server_hostname=host)

                    conn = _PinnedHTTPSConnection(host, port, timeout=timeout, context=ctx)
                else:
                    class _PinnedHTTPConnection(http.client.HTTPConnection):
                        def connect(self):
                            self.sock = socket.create_connection((pinned_ip, port), self.timeout, self.source_address)

                    conn = _PinnedHTTPConnection(host, port, timeout=timeout)

            req_method = str(method or "GET").upper()
            req_body = data if (hop == 0 and req_method in ("POST", "PUT", "PATCH")) else None
            if hop > 0 and req_method == "POST":
                req_method = "GET"
            conn.request(req_method, target, body=req_body, headers=hdrs)
            resp = conn.getresponse()

            if resp.status in (301, 302, 303, 307, 308):
                loc = resp.getheader("Location")
                try:
                    resp.read(4096)
                except Exception:
                    pass
                resp.close()
                conn.close()
                if not loc:
                    raise urllib.error.URLError("Redirect missing Location header.")
                if hop >= max_redirects:
                    raise urllib.error.URLError("Too many redirects (SSRF guard).")
                current_url = urllib.parse.urljoin(clean, loc)
                continue

            # Wrap response so closing it also closes the underlying connection
            class _ManagedResponse:
                def __init__(self, r, c, final_url):
                    self._r = r
                    self._c = c
                    self.url = final_url
                    self.status = r.status
                    self.code = r.status
                    self.headers = r.headers
                    self.msg = r.reason

                def read(self, amt=None):
                    return self._r.read(amt)

                def readline(self, limit=-1):
                    return self._r.readline(limit)

                def geturl(self):
                    return self.url

                def close(self):
                    try:
                        self._r.close()
                    finally:
                        try:
                            self._c.close()
                        except Exception:
                            pass

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    self.close()
                    return False

            return _ManagedResponse(resp, conn, clean)
        except urllib.error.URLError:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            raise
        except Exception as e:
            if conn is not None:
                try:
                    conn.close()
                except Exception:
                    pass
            raise urllib.error.URLError(str(e))

    raise urllib.error.URLError("Too many redirects (SSRF guard).")

def panic_wipe_traces():
    """Atomically purge history, search history, session state, cached torrents, temp zips, and logs."""
    removed = []
    state_dir = CONFIG.get("STATE_DIR") or STATE_DIR
    for key in (
        "HISTORY_FILE",
        "SEARCH_HISTORY_FILE",
        "SECURITY_LOG_FILE",
        "QUEUE_FILE",
        "UPLOADS_FILE",
        "DAILY_USAGE_FILE",
        "SESSION_FILE",
        "LT_SESSION_FILE",
        "DHT_FILE",
        "DHT6_FILE",
        "ARIA2_LOG_FILE",
    ):
        fp = CONFIG.get(key)
        if fp and os.path.isfile(fp):
            try:
                os.remove(fp)
                removed.append(os.path.basename(fp))
            except OSError:
                pass
    for rel_file in ("aria2.log", "dht.dat", "dht6.dat", "lt_session.state", "daily_usage.json", "queue.json", "uploads.json"):
        fp = os.path.join(state_dir, rel_file)
        if os.path.isfile(fp):
            try:
                os.remove(fp)
                removed.append(rel_file)
            except OSError:
                pass
    for dkey, label in (
        ("TMP_ZIPS_DIR", "tmp_zips"),
        ("TORRENTS_DIR", "torrents"),
        ("CREATED_DIR", "created"),
        ("FASTRESUME_DIR", "fastresume"),
    ):
        dpath = CONFIG.get(dkey)
        if dpath and os.path.isdir(dpath):
            shutil.rmtree(dpath, ignore_errors=True)
            _ensure_private_dir(dpath)
            removed.append(label)
    return {"ok": True, "wiped": removed}


_AT_REST_KEY_LOCK = threading.Lock()
_DPAPI_MAGIC = b"KYOKO-DPAPI-V1:"
_DPAPI_ENTROPY = b"KYOKO-AT-REST-DPAPI-V1"
_KEYCHAIN_MAGIC = b"KYOKO-KEYCHAIN-V1:"
_SECRET_SERVICE_MAGIC = b"KYOKO-SECRET-SERVICE-V1:"
_AT_REST_KEY_BACKEND = "file-0600"

_LOG_PROXY_CREDS_RE = re.compile(
    r"""\b(https?|socks5h?|socks4a?|ftp)://([^/\s:@"'<>]+):([^/\s@"'<>]+)@""",
    re.IGNORECASE,
)
_LOG_PROXY_URL_RE = re.compile(
    r"""\b(socks5h?|socks4a?)://[^\s"'<>]+""",
    re.IGNORECASE,
)
_LOG_PROXY_FIELD_RE = re.compile(
    r"""(?i)(\b(?:proxy_url|tor_socks5_proxy|http_proxy|https_proxy|all_proxy)\s*[:=]\s*)([^\s,;'"&}]+)"""
)
_LOG_TOKEN_FIELD_RE = re.compile(
    r"""(?i)(\b(?:kyoko_session|x-kyoko-token|authorization|bearer|api[_-]?token|ext[_-]?token|passphrase|password|secret(?:_key)?|access_token|refresh_token)\s*[:=]\s*)(?:bearer\s+)?([^\s,;'"&}]+)"""
)
_LOG_QUERY_PARAM_RE = re.compile(
    r"""(?i)([?&](?:q|query|search|search_query|keyword|token|key|secret|pass|password|auth|dn)=)([^&#\s"']+)"""
)
_LOG_SEARCH_FIELD_RE = re.compile(
    r"""(?i)(\b(?:search_query|search\s+query)\s*[:=]\s*)(?:"[^"]*"|'[^']*'|[^\s,;]+)"""
)


def sanitize_log_text(text) -> str:
    """Redact proxy URLs, search queries, and auth/session tokens before writing to logs."""
    s = str(text or "")
    if not s:
        return ""
    s = _LOG_PROXY_CREDS_RE.sub(r"\1://[REDACTED]@", s)
    s = _LOG_PROXY_URL_RE.sub(r"\1://[REDACTED_PROXY]", s)
    s = _LOG_PROXY_FIELD_RE.sub(r"\1[REDACTED_PROXY]", s)
    s = _LOG_TOKEN_FIELD_RE.sub(r"\1[REDACTED]", s)
    s = _LOG_QUERY_PARAM_RE.sub(r"\1[REDACTED]", s)
    s = _LOG_SEARCH_FIELD_RE.sub(r"\1[REDACTED_QUERY]", s)
    return s


_EXCEPTHOOK_INSTALLED = False


def install_sanitized_excepthook():
    """Install a crash excepthook that redacts sensitive URLs, queries, and tokens from tracebacks."""
    global _EXCEPTHOOK_INSTALLED
    if _EXCEPTHOOK_INSTALLED:
        return
    _EXCEPTHOOK_INSTALLED = True

    def _safe_hook(exc_type, exc_value, exc_tb):
        if issubclass(exc_type, KeyboardInterrupt):
            sys.__excepthook__(exc_type, exc_value, exc_tb)
            return
        formatted = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            sys.stderr.write(sanitize_log_text(formatted))
            sys.stderr.flush()
        except Exception:
            pass

    sys.excepthook = _safe_hook


def _atomic_write_private_bytes(key_path: Path, data: bytes):
    """Atomically write private bytes to key_path with 0600 permissions and fsync."""
    _ensure_private_dir(str(key_path.parent))
    fd, tmp_name = tempfile.mkstemp(prefix=".kyoko_key_", dir=str(key_path.parent))
    try:
        try:
            os.chmod(tmp_name, 0o600)
        except OSError:
            pass
        with os.fdopen(fd, "wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, str(key_path))
        _chmod_private(key_path, 0o600)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _key_account_id(key_path: Path) -> str:
    try:
        resolved = str(key_path.resolve())
    except OSError:
        resolved = str(key_path)
    return "kyoko-" + hashlib.sha256(resolved.encode("utf-8")).hexdigest()[:24]


def _dpapi_protect(raw: bytes):
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        in_buf = ctypes.create_string_buffer(raw, len(raw))
        ent_buf = ctypes.create_string_buffer(_DPAPI_ENTROPY, len(_DPAPI_ENTROPY))
        in_blob = DATA_BLOB(len(raw), in_buf)
        ent_blob = DATA_BLOB(len(_DPAPI_ENTROPY), ent_buf)
        out_blob = DATA_BLOB()
        # CRYPTPROTECT_UI_FORBIDDEN = 0x01
        if not crypt32.CryptProtectData(
            ctypes.byref(in_blob), "Kyoko At-Rest Master Key", ctypes.byref(ent_blob), None, None, 0x01, ctypes.byref(out_blob)
        ):
            return None
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return None


def _dpapi_unprotect(protected: bytes):
    if sys.platform != "win32":
        return None
    try:
        import ctypes
        from ctypes import wintypes

        class DATA_BLOB(ctypes.Structure):
            _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

        crypt32 = ctypes.windll.crypt32
        kernel32 = ctypes.windll.kernel32
        in_buf = ctypes.create_string_buffer(protected, len(protected))
        ent_buf = ctypes.create_string_buffer(_DPAPI_ENTROPY, len(_DPAPI_ENTROPY))
        in_blob = DATA_BLOB(len(protected), in_buf)
        ent_blob = DATA_BLOB(len(_DPAPI_ENTROPY), ent_buf)
        out_blob = DATA_BLOB()
        if not crypt32.CryptUnprotectData(
            ctypes.byref(in_blob), None, ctypes.byref(ent_blob), None, None, 0x01, ctypes.byref(out_blob)
        ):
            return None
        try:
            return ctypes.string_at(out_blob.pbData, out_blob.cbData)
        finally:
            kernel32.LocalFree(out_blob.pbData)
    except Exception:
        return None


def _macos_keychain_store(account: str, raw: bytes) -> bool:
    if sys.platform != "darwin" or not shutil.which("security"):
        return False
    try:
        safe_acct = str(account or "").replace('"', "").replace("\n", "").replace("\r", "")
        cmd_line = f'add-generic-password -U -s "com.kyoko.at_rest" -a "{safe_acct}" -w "{raw.hex()}"\n'
        res = subprocess.run(
            ["security", "-i"],
            input=cmd_line,
            capture_output=True, text=True, timeout=5, check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def _macos_keychain_load(account: str):
    if sys.platform != "darwin" or not shutil.which("security"):
        return None
    try:
        res = subprocess.run(
            ["security", "find-generic-password", "-s", "com.kyoko.at_rest", "-a", account, "-w"],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if res.returncode == 0:
            raw = bytes.fromhex(res.stdout.strip())
            if len(raw) == 32:
                return raw
    except Exception:
        pass
    return None


def _linux_secret_service_store(account: str, raw: bytes) -> bool:
    if not sys.platform.startswith("linux"):
        return False
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS") or not shutil.which("secret-tool"):
        return False
    try:
        res = subprocess.run(
            ["secret-tool", "store", "--label=Kyoko At-Rest Master Key", "service", "kyoko-at-rest", "account", account],
            input=raw.hex(), capture_output=True, text=True, timeout=5, check=False,
        )
        return res.returncode == 0
    except Exception:
        return False


def _linux_secret_service_load(account: str):
    if not sys.platform.startswith("linux"):
        return None
    if not os.environ.get("DBUS_SESSION_BUS_ADDRESS") or not shutil.which("secret-tool"):
        return None
    try:
        res = subprocess.run(
            ["secret-tool", "lookup", "service", "kyoko-at-rest", "account", account],
            capture_output=True, text=True, timeout=5, check=False,
        )
        if res.returncode == 0:
            raw = bytes.fromhex(res.stdout.strip())
            if len(raw) == 32:
                return raw
    except Exception:
        pass
    return None


def _seal_key_to_os_keystore(key_path: Path, raw_key: bytes) -> str:
    """Seal raw_key using the strongest OS keystore available, writing marker/sealed blob atomically."""
    if sys.platform == "win32":
        blob = _dpapi_protect(raw_key)
        if blob:
            _atomic_write_private_bytes(key_path, _DPAPI_MAGIC + blob)
            return "windows-dpapi"
    elif sys.platform == "darwin":
        acct = _key_account_id(key_path)
        if _macos_keychain_store(acct, raw_key):
            _atomic_write_private_bytes(key_path, _KEYCHAIN_MAGIC + acct.encode("ascii"))
            return "macos-keychain"
    elif sys.platform.startswith("linux"):
        acct = _key_account_id(key_path)
        if _linux_secret_service_store(acct, raw_key):
            _atomic_write_private_bytes(key_path, _SECRET_SERVICE_MAGIC + acct.encode("ascii"))
            return "linux-secret-service"
    return "file-0600"


def get_at_rest_key_storage_backend() -> str:
    """Return the active at-rest master key storage backend identifier."""
    return _AT_REST_KEY_BACKEND


def _get_or_create_at_rest_key():
    """Load or generate a machine-local 256-bit AES-GCM key, sealed via OS keystore when available."""
    global _AT_REST_KEY_BACKEND
    key_path = Path(CONFIG.get("AES_KEY_FILE") or (Path(CONFIG["STATE_DIR"]) / "security" / "keys" / ".kyoko_aes256.key"))
    with _AT_REST_KEY_LOCK:
        _ensure_private_dir(str(key_path.parent))
        if key_path.is_symlink():
            raise OSError(f"Refusing to use symlinked at-rest key file: {key_path}")
        if key_path.is_file():
            raw = key_path.read_bytes()
            if raw.startswith(_DPAPI_MAGIC):
                unsealed = _dpapi_unprotect(raw[len(_DPAPI_MAGIC):])
                if unsealed and len(unsealed) == 32:
                    _AT_REST_KEY_BACKEND = "windows-dpapi"
                    _chmod_private(key_path, 0o600)
                    return unsealed
                raise OSError(f"Failed to unseal DPAPI at-rest key file: {key_path}")
            if raw.startswith(_KEYCHAIN_MAGIC):
                acct = raw[len(_KEYCHAIN_MAGIC):].decode("ascii", errors="ignore").strip()
                unsealed = _macos_keychain_load(acct)
                if unsealed and len(unsealed) == 32:
                    _AT_REST_KEY_BACKEND = "macos-keychain"
                    return unsealed
                raise OSError(f"Failed to load at-rest key from macOS Keychain: {acct}")
            if raw.startswith(_SECRET_SERVICE_MAGIC):
                acct = raw[len(_SECRET_SERVICE_MAGIC):].decode("ascii", errors="ignore").strip()
                unsealed = _linux_secret_service_load(acct)
                if unsealed and len(unsealed) == 32:
                    _AT_REST_KEY_BACKEND = "linux-secret-service"
                    return unsealed
                raise OSError(f"Failed to load at-rest key from Linux Secret Service: {acct}")
            if len(raw) == 32:
                _chmod_private(key_path, 0o600)
                # Transparently upgrade legacy plaintext 0600 key into OS keystore when available.
                try:
                    _AT_REST_KEY_BACKEND = _seal_key_to_os_keystore(key_path, raw)
                except Exception:
                    _AT_REST_KEY_BACKEND = "file-0600"
                return raw
        key = os.urandom(32)
        sealed_backend = "file-0600"
        try:
            sealed_backend = _seal_key_to_os_keystore(key_path, key)
        except Exception:
            sealed_backend = "file-0600"
        if sealed_backend != "file-0600":
            _AT_REST_KEY_BACKEND = sealed_backend
            return key
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY
        try:
            fd = os.open(str(key_path), flags, 0o600)
        except FileExistsError:
            if key_path.is_symlink():
                raise OSError(f"Refusing to use symlinked at-rest key file: {key_path}")
            raw = key_path.read_bytes()
            if len(raw) == 32:
                _chmod_private(key_path, 0o600)
                _AT_REST_KEY_BACKEND = "file-0600"
                return raw
            raise OSError(f"Existing at-rest key file has invalid length ({len(raw)} bytes): {key_path}")
        try:
            with os.fdopen(fd, "wb") as fh:
                fh.write(key)
                fh.flush()
                os.fsync(fh.fileno())
            _chmod_private(key_path, 0o600)
        except Exception:
            try:
                os.unlink(str(key_path))
            except OSError:
                pass
            raise
        _AT_REST_KEY_BACKEND = "file-0600"
        return key


def encrypt_secret_at_rest(plaintext: str) -> str:
    """Encrypt a sensitive string using AES-256-GCM with a local 256-bit key."""
    if not plaintext:
        return ""
    if plaintext.startswith("aes256gcm:"):
        return plaintext
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    key = _get_or_create_at_rest_key()
    nonce = os.urandom(12)
    ct = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), b"KYOKO-AT-REST-V1")
    return "aes256gcm:" + base64.b64encode(nonce + ct).decode("ascii")


def decrypt_secret_at_rest(value: str) -> str:
    """Decrypt an AES-256-GCM at-rest value (passes through legacy plaintext safely)."""
    if not value or not value.startswith("aes256gcm:"):
        return value or ""
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        blob = base64.b64decode(value[len("aes256gcm:"):], validate=True)
        if len(blob) < 28:
            return ""
        nonce, ct = blob[:12], blob[12:]
        key = _get_or_create_at_rest_key()
        return AESGCM(key).decrypt(nonce, ct, b"KYOKO-AT-REST-V1").decode("utf-8")
    except Exception:
        return ""


_DATA_ENVELOPE_KEY = "_kyoko_enc"
_DATA_ENVELOPE_ALG = "AES-256-GCM"


def _data_aad(context: str) -> bytes:
    ctx = str(context or "state").strip() or "state"
    return f"KYOKO-DATA-V1:{ctx}".encode("utf-8")


def encrypt_json_at_rest(data_obj, context: str = "state"):
    """Wrap any JSON-serializable user state in an authenticated AES-256-GCM envelope.

    Binds ciphertext to `context` via GCM AAD so encrypted files cannot be swapped
    or tampered with without detection. Falls back to plaintext only if `cryptography`
    is unavailable on the host.
    """
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError:
        return data_obj
    raw = json.dumps(data_obj, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    key = _get_or_create_at_rest_key()
    nonce = os.urandom(12)
    ctx = str(context or "state").strip() or "state"
    ct = AESGCM(key).encrypt(nonce, raw, _data_aad(ctx))
    return {
        _DATA_ENVELOPE_KEY: 1,
        "alg": _DATA_ENVELOPE_ALG,
        "ctx": ctx,
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ct_b64": base64.b64encode(ct).decode("ascii"),
    }


def decrypt_json_at_rest(parsed_obj, context: str = "state"):
    """Decrypt an AES-256-GCM user state envelope, or pass through legacy plaintext JSON."""
    if not isinstance(parsed_obj, dict) or parsed_obj.get(_DATA_ENVELOPE_KEY) != 1:
        return parsed_obj
    if parsed_obj.get("alg") != _DATA_ENVELOPE_ALG:
        return None
    ctx = str(context or "state").strip() or "state"
    if str(parsed_obj.get("ctx") or "") != ctx:
        return None
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        nonce = base64.b64decode(str(parsed_obj.get("nonce_b64") or ""), validate=True)
        ct = base64.b64decode(str(parsed_obj.get("ct_b64") or ""), validate=True)
        if len(nonce) != 12 or len(ct) < 16:
            return None
        key = _get_or_create_at_rest_key()
        pt = AESGCM(key).decrypt(nonce, ct, _data_aad(ctx))
        return json.loads(pt.decode("utf-8"))
    except Exception:
        return None
