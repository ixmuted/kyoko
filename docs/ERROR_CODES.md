# Kyoko Error Code Reference

Kyoko uses a standardized **6-digit numeric error code** format across Android, Web/Desktop, and the Browser Extension:

```text
ERROR: NNNNNN
```

This reference documents all **262** standardized error codes organized by domain range.

## Domain Ranges

| Range | Domain | Count |
| :--- | :--- | ---: |
| `ERROR: 100000` – `ERROR: 100099` | Network, DNS, TLS, SSRF, Proxy, uTP (BEP 29), WebSeed (BEP 19) & Trackers | 50 |
| `ERROR: 200000` – `ERROR: 200099` | Authentication, Pairing, Sessions, CORS/CSRF, LAN Access & Rate Limits | 42 |
| `ERROR: 300000` – `ERROR: 300099` | Input Validation, Bencode, Storage, Path Sandbox, Security Shield & E2EE Vault | 52 |
| `ERROR: 400000` – `ERROR: 400099` | Engine, Transfers, Magnets/Metadata, Trackers, ZIP, Cloud, WebRTC, Search & RSS | 52 |
| `ERROR: 500000` – `ERROR: 500099` | Updater, Checksum/Signature Integrity, Platform Permissions & Power Management | 34 |
| `ERROR: 600000` – `ERROR: 600099` | Publish, Torrent Creation, Seeding, Streamed Uploads & Media | 31 |
| `ERROR: 900000` – `ERROR: 900099` | General & Unclassified Fallback | 1 |

## 100000–100099: Network, DNS, TLS, SSRF, Proxy, uTP & WebSeed

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 100001` | Network & Transport | **No Internet Connection** | Device or host has no active internet connectivity. | Check Wi-Fi, Ethernet, or mobile data and retry. |
| `ERROR: 100002` | Network & Transport | **Network Request Timed Out** | A remote tracker, indexer, or server did not respond within the timeout window. | Check your connection or proxy latency, increase connect/tracker timeout in Settings, and retry. |
| `ERROR: 100003` | Network & Transport | **DNS Resolution or Network Unreachable** | Hostname resolution failed or the remote endpoint is unreachable. | Verify DNS/DoH settings, proxy availability, or ISP blocking. |
| `ERROR: 100004` | Network & Transport | **Engine Daemon Unreachable** | The local torrent engine backend is not responding on its control socket. | Restart Kyoko or check Settings -> Engine to verify the local daemon is running. |
| `ERROR: 100010` | SSRF & URL Security | **SSRF Blocked Private or LAN Address** | SSRF protection blocked a request to an RFC 1918 / ULA private IP or .local hostname. | Only enable allow_lan_indexers for trusted self-hosted indexers; never expose private networks. |
| `ERROR: 100011` | SSRF & URL Security | **SSRF Blocked Loopback Address** | SSRF protection blocked a request targeting localhost/loopback. | Enable allow_loopback_indexers only if connecting to a trusted local indexer service. |
| `ERROR: 100012` | SSRF & URL Security | **SSRF Blocked Own Listening Port** | Request targeted Kyoko's own local HTTP/RPC listening port (always blocked). | Use a different port for external services; this guard cannot be disabled. |
| `ERROR: 100013` | SSRF & URL Security | **SSRF Blocked Cloud Metadata or Internal Host** | SSRF protection blocked a link-local, cloud metadata, or .internal endpoint. | Remove cloud metadata or internal infrastructure URLs; this guard cannot be bypassed. |
| `ERROR: 100014` | SSRF & URL Security | **SSRF Blocked Cross-Host Redirect** | A LAN or local custom indexer attempted to redirect to a different host. | Point the custom indexer directly to its canonical host URL. |
| `ERROR: 100015` | SSRF & URL Security | **SSRF Blocked Redirect Loop or Invalid Redirect** | The remote server returned an invalid redirect or exceeded the maximum redirect hop limit. | Verify the target URL does not loop and points directly to the final resource. |
| `ERROR: 100016` | SSRF & URL Security | **Unsupported or Unsafe URL Scheme** | URL used a disallowed scheme (such as file://, ftp://, gopher://, or javascript:). | Use only standard https:// (or http:// where permitted) URLs. |
| `ERROR: 100020` | Proxy & Privacy | **Proxy Kill-Switch Active** | Proxy kill-switch is enabled, but no working proxy URL is configured or active. | Configure a valid proxy_url or tor_socks5_proxy, or disable the kill-switch. |
| `ERROR: 100021` | Proxy & Privacy | **Proxy Connection or Configuration Error** | The configured HTTP/HTTPS proxy rejected the connection or has an invalid URL. | Verify proxy host, port, scheme, and credentials in Settings -> Privacy & Proxy. |
| `ERROR: 100022` | Proxy & Privacy | **SOCKS or Tor Proxy Error** | SOCKS4/SOCKS5 or Tor daemon connection failed or PySocks is missing. | Confirm Tor/Orbot or your SOCKS5 daemon is running on the configured port. |
| `ERROR: 100030` | HTTP & Upstream | **Upstream HTTP Error Response** | An upstream server, indexer, or tracker returned a non-2xx HTTP status code. | Retry later or verify the remote service status. |
| `ERROR: 100031` | TLS & Certificates | **TLS Certificate Verification Failed** | The remote server presented an untrusted, expired, or mismatched TLS certificate. | Check system clock accuracy and avoid untrusted or MITM-intercepted endpoints. |
| `ERROR: 100032` | TLS & Certificates | **TLS Handshake Failed** | Could not negotiate a secure TLS session with the remote server. | Check network middleboxes, firewall rules, or server TLS support. |
| `ERROR: 100033` | HTTP & Upstream | **HTTP 404 Resource Not Found** | The requested remote torrent, feed, or release asset no longer exists. | Verify the URL or refresh your search results. |
| `ERROR: 100034` | HTTP & Upstream | **HTTP 408 Request Timeout** | The remote HTTP server closed the connection before receiving the full request. | Retry on a steadier connection. |
| `ERROR: 100035` | HTTP & Upstream | **HTTP 500 Internal Server Error** | The remote server encountered an internal error. | Retry later or try an alternative indexer/tracker. |
| `ERROR: 100036` | HTTP & Upstream | **HTTP 502 Bad Gateway** | An upstream gateway or reverse proxy returned an invalid response. | Retry in a few moments. |
| `ERROR: 100037` | HTTP & Upstream | **HTTP 503 Service Unavailable** | The remote server is temporarily overloaded or under maintenance. | Wait a short period and retry. |
| `ERROR: 100038` | HTTP & Upstream | **HTTP 504 Gateway Timeout** | An upstream gateway timed out waiting for the origin server. | Retry later or switch to another mirror/indexer. |
| `ERROR: 100039` | Network & Transport | **Connection Refused** | The target host actively refused the TCP connection. | Verify the service is running and the port is open. |
| `ERROR: 100040` | Network & Transport | **Connection Reset by Peer** | The remote peer or a firewall abruptly reset the connection. | Retry the transfer or enable peer encryption. |
| `ERROR: 100041` | Network & Transport | **Broken Pipe on Socket** | The network socket closed unexpectedly while writing data. | Retry the operation. |
| `ERROR: 100042` | Network & Transport | **IPv6 Stack Unavailable** | IPv6 binding failed because the device or network lacks IPv6 routing. | Kyoko falls back to IPv4 automatically, or disable DHT over IPv6 in Settings. |
| `ERROR: 100043` | Network & Transport | **Dual-Stack Socket Bind Failed** | Neither IPv6 dual-stack nor IPv4 listener socket could bind on the configured port. | Choose another BitTorrent port in Settings -> Network. |
| `ERROR: 100044` | uTP Transport (BEP 29) | **uTP Socket Bind Failed** | Could not bind the UDP socket required for uTP (BEP 29) transport. | Change the BitTorrent port or disable uTP in Settings -> Network. |
| `ERROR: 100045` | uTP Transport (BEP 29) | **uTP Blocked by Proxy or Anonymous Guard** | uTP (UDP) is automatically forced off while proxy, Tor, anonymous mode, or kill-switch is active. | This is an intentional leak guard; transfers continue over proxied TCP. |
| `ERROR: 100046` | uTP Transport (BEP 29) | **uTP Handshake Timeout** | UDP-based uTP peer handshake timed out (often due to symmetric NAT or UDP blocking). | Kyoko will fall back to TCP peers automatically. |
| `ERROR: 100047` | WebSeed (BEP 19) | **WebSeed Non-HTTPS URL Rejected** | WebSeed URLs must use https:// only; plaintext http:// WebSeeds are rejected. | Provide an https:// WebSeed URL. |
| `ERROR: 100048` | WebSeed (BEP 19) | **WebSeed SSRF or Private IP Rejected** | WebSeed URL targeted a private, loopback, link-local, or internal host. | Use only public internet HTTPS URLs for WebSeeds. |
| `ERROR: 100049` | WebSeed (BEP 19) | **WebSeed Embedded Credentials Rejected** | WebSeed URL contained embedded username/password credentials, which are stripped/blocked. | Remove user:pass@ from the WebSeed URL. |
| `ERROR: 100050` | WebSeed (BEP 19) | **WebSeed Count or Length Limit Exceeded** | More than 8 WebSeed URLs or a URL longer than 1024 characters was supplied. | Keep at most 8 HTTPS WebSeed URLs under 1024 characters each. |
| `ERROR: 100051` | WebSeed (BEP 19) | **WebSeed Server Unreachable** | The HTTPS WebSeed server could not be reached or returned an error. | Verify the WebSeed URL is publicly accessible and supports HTTP Range requests. |
| `ERROR: 100052` | WebSeed (BEP 19) | **WebSeed Piece Hash Mismatch** | Data returned by a WebSeed failed SHA-1/SHA-256 piece verification and was discarded. | Verify the hosted file matches the exact torrent content. |
| `ERROR: 100053` | NAT & Discovery | **UPnP Gateway Discovery Failed** | No UPnP Internet Gateway Device responded on the local network. | Enable UPnP on your router or manually forward your BitTorrent port. |
| `ERROR: 100054` | NAT & Discovery | **UPnP Port Mapping Rejected** | The router refused the UPnP port forwarding lease request. | Try a different port (1024-65535) or configure manual port forwarding. |
| `ERROR: 100055` | NAT & Discovery | **NAT-PMP Gateway Mapping Error** | NAT-PMP/PCP port mapping failed on the local router. | Disable NAT-PMP if unsupported by your router or use UPnP/manual forwarding. |
| `ERROR: 100056` | NAT & Discovery | **DHT Bootstrap Failed** | Could not contact DHT bootstrap routers to populate the routing table. | Check UDP egress firewall rules or add trackers to your torrents. |
| `ERROR: 100057` | NAT & Discovery | **DHT Disabled by Anonymous Mode** | DHT is disabled because Anonymous Mode with disable_dht_anon is active. | Expected in anonymous mode; rely on proxied trackers. |
| `ERROR: 100058` | NAT & Discovery | **LPD Disabled by Anonymous Mode** | Local Peer Discovery is disabled while Anonymous Mode is active. | Expected in anonymous mode to prevent LAN broadcasts. |
| `ERROR: 100059` | NAT & Discovery | **PEX Disabled on Private Torrent** | Peer Exchange (PEX) is disabled for torrents with the private flag set. | Expected per BEP 27; peers are discovered solely via the private tracker. |
| `ERROR: 100060` | DNS & Privacy | **DNS-over-HTTPS (DoH) Resolver Failed** | The configured DNS-over-HTTPS resolver did not return a valid answer. | Check internet connectivity or temporarily toggle DoH in Settings. |
| `ERROR: 100061` | SSRF & URL Security | **DNS Rebinding Attack Blocked** | A public hostname resolved to a private or loopback IP during connection verification. | Blocked automatically to protect local services. |
| `ERROR: 100062` | Network & Transport | **Network Interface Bind Failed** | Could not bind transfers to the configured network interface (e.g., wg0/tun0). | Verify the VPN/network interface is up or clear net_interface for automatic selection. |
| `ERROR: 100063` | Proxy & Privacy | **Proxy Authentication Required (HTTP 407)** | The configured proxy server requires authentication credentials. | Supply valid proxy credentials in Settings -> Privacy & Proxy. |
| `ERROR: 100064` | Proxy & Privacy | **Proxy Remote-DNS Leak Guard Triggered** | Blocked a local DNS lookup while anonymous/proxy mode requires remote DNS (socks5h). | Use socks5h:// or socks4a:// so DNS resolves through the proxy. |
| `ERROR: 100065` | Network & Transport | **Listening Port Already in Use** | Another process is already bound to the configured BitTorrent or Web UI port. | Stop the conflicting process or pick a different port in Settings. |

## 200000–200099: Authentication, Pairing, LAN Access & Rate Limits

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 200001` | Authentication & Access | **Unauthorized or Invalid Token** | The request lacked a valid session, master, or extension token. | Reload the Web UI or re-pair the browser extension. |
| `ERROR: 200002` | Authentication & Access | **Brute-Force Lockout Active** | Repeated failed authentication attempts triggered a temporary lockout. | Wait for the cooldown timer to expire before retrying. |
| `ERROR: 200003` | Authentication & Access | **Origin, CSRF, or Host Header Rejected** | Request Origin, Host, or CSRF header did not match Kyoko's allowed local/extension origins. | Access Kyoko via its official URL or add your extension ID to KYOKO_ALLOWED_EXTENSIONS. |
| `ERROR: 200004` | Authentication & Access | **Extension Pairing or Handshake Failed** | The browser extension could not complete the cryptographic pairing handshake. | Confirm Kyoko is running locally and click Re-pair in the extension popup. |
| `ERROR: 200005` | Authentication & Access | **Token Scope Violation (Master Required)** | A scoped extension token (kye_) attempted a master-only action (backup, reset, or wipe). | Perform administrative actions directly from the main Kyoko UI. |
| `ERROR: 200010` | Rate Limits & Quotas | **Search Rate Limit Exceeded** | Too many search queries were issued within the per-minute rate window. | Wait briefly or adjust search_rate_limit in Settings. |
| `ERROR: 200011` | Rate Limits & Quotas | **Daily Search Quota Exceeded** | The configured daily search request limit was reached. | Wait until midnight reset or raise the daily search quota in Settings. |
| `ERROR: 200012` | Rate Limits & Quotas | **API Rate Limit Exceeded (HTTP 429)** | Too many API requests were sent within the active rate window. | Slow down automated polling or wait for the rate window to reset. |
| `ERROR: 200013` | Rate Limits & Quotas | **Active Queue Limit Reached** | The maximum number of active/queued transfers (500) has been reached. | Remove completed or unneeded transfers before adding new ones. |
| `ERROR: 200014` | Rate Limits & Quotas | **Batch Item Count Limit Exceeded** | A single batch exceeded the maximum of 200 items/files. | Split the batch into smaller groups of 200 or fewer. |
| `ERROR: 200015` | Rate Limits & Quotas | **Payload or File Size Safety Limit Exceeded** | Input text, .torrent file (>64 MB), or upload batch (>2 GB) exceeded safety caps. | Use a local path for large files or reduce the payload size. |
| `ERROR: 200016` | Authentication & Access | **Session Token Expired** | The current Web UI session token expired after server restart or rotation. | Refresh the page to obtain a fresh session token. |
| `ERROR: 200017` | Authentication & Access | **Extension Token Revoked** | This browser extension token was revoked from Settings. | Re-pair the extension with the running Kyoko instance. |
| `ERROR: 200018` | Authentication & Access | **Maximum Extension Tokens Reached** | The cap of 32 simultaneous paired extension tokens has been reached. | Revoke unused extension tokens in Settings before pairing a new browser. |
| `ERROR: 200019` | Authentication & Access | **Missing X-Kyoko-Token Header** | An API request omitted the required authentication header. | Reload the page or ensure your client sends the X-Kyoko-Token header. |
| `ERROR: 200020` | Authentication & Access | **Invalid Host Header Rejected** | HTTP Host header failed DNS-rebinding protection checks. | Connect using localhost, 127.0.0.1, or an explicitly configured LAN host. |
| `ERROR: 200021` | LAN & Remote Access | **LAN Access Mode Disabled** | A non-loopback client attempted to connect while LAN access is disabled. | Enable LAN access in Settings -> Network if remote LAN control is desired. |
| `ERROR: 200022` | LAN & Remote Access | **LAN Client IP Not in Allowlist** | The connecting LAN IP address is not permitted by lan_allowed_ips. | Add the client IP or CIDR range to lan_allowed_ips in Settings. |
| `ERROR: 200023` | LAN & Remote Access | **LAN TLS Certificate Invalid or Missing** | LAN HTTPS mode could not load or validate its TLS certificate. | Regenerate the LAN TLS certificate or check file permissions. |
| `ERROR: 200024` | LAN & Remote Access | **LAN TLS Private Key Unreadable** | The LAN HTTPS private key file could not be read or does not match the certificate. | Verify private key permissions (0600) and certificate pairing. |
| `ERROR: 200025` | Authentication & Access | **Pairing Nonce Expired** | The one-time pairing challenge expired before confirmation. | Start a new pairing handshake. |
| `ERROR: 200026` | Authentication & Access | **Pairing Signature Mismatch** | The pairing response did not match the expected challenge signature. | Retry pairing and ensure no third-party proxy modified headers. |
| `ERROR: 200027` | Rate Limits & Quotas | **Daily API Request Quota Exceeded** | Total API requests for the current day reached the configured daily ceiling. | Wait for midnight reset or increase api_rate_limit. |
| `ERROR: 200028` | Rate Limits & Quotas | **Burst Rate Limit Exceeded** | Short-interval burst traffic exceeded server protection thresholds. | Pause briefly and retry. |
| `ERROR: 200029` | Rate Limits & Quotas | **Concurrent Upload Limit Exceeded** | Too many simultaneous file upload streams are active. | Wait for current uploads to finish before starting more. |
| `ERROR: 200030` | Rate Limits & Quotas | **Concurrent Search Limit Exceeded** | Too many overlapping search queries are in flight. | Wait for the active search to complete. |
| `ERROR: 200031` | Rate Limits & Quotas | **Daily Data Transfer Cap Reached** | Transfers paused automatically because daily_data_limit was reached. | Wait until midnight reset or raise/disable daily_data_limit in Settings. |
| `ERROR: 200032` | Rate Limits & Quotas | **Maximum Storage Quota Reached** | Downloads paused because the configured max_storage_limit was reached. | Delete finished downloads or increase max_storage_limit in Settings. |
| `ERROR: 200033` | Rate Limits & Quotas | **Invalid Bandwidth Limit Syntax** | A speed cap value could not be parsed (expected e.g. 0, 512K, 2M, 10MB/s). | Enter a valid speed limit or 0 for unlimited. |
| `ERROR: 200034` | Rate Limits & Quotas | **Invalid Alt-Speed Schedule Window** | The alternative speed schedule start or end time is invalid. | Use valid 24-hour HH:MM times (e.g. 09:00 to 23:00). |
| `ERROR: 200035` | External API Keys | **Invalid External API Key Format** | A configured third-party API key contained invalid characters or length. | Re-copy the API key without extra spaces or newlines. |
| `ERROR: 200036` | External API Keys | **VirusTotal API Quota Exceeded** | The configured VirusTotal API key hit its lookup rate or daily quota. | Wait for quota reset or disable online hash reputation lookups. |
| `ERROR: 200037` | External API Keys | **MalwareBazaar Authentication Failed** | MalwareBazaar rejected the configured API key. | Verify your MalwareBazaar Auth-Key in Settings -> Security. |
| `ERROR: 200038` | Authentication & Access | **Colab Proxy Authentication Error** | Google Colab's proxy bridge rejected or dropped the authenticated session. | Re-open the Kyoko URL from your active Colab cell. |
| `ERROR: 200039` | Authentication & Access | **Webhook Authentication Failed** | An outbound notification webhook rejected the configured secret/token. | Verify the webhook URL and secret token. |
| `ERROR: 200040` | Authentication & Access | **Token Rotation Failed** | Could not persist newly rotated authentication tokens to disk. | Check write permissions in Kyoko's state directory. |
| `ERROR: 200041` | Authentication & Access | **Read-Only Scope Violation** | A read-only token attempted a state-modifying endpoint. | Use an authenticated write-capable session. |
| `ERROR: 200042` | Authentication & Access | **Malformed JSON Request Body** | The API request body was not valid UTF-8 JSON. | Verify client serialization and retry. |
| `ERROR: 200043` | Rate Limits & Quotas | **JSON Nesting Depth Limit Exceeded** | Incoming JSON exceeded the maximum nesting depth of 20 levels. | Send a flat, well-formed JSON payload. |
| `ERROR: 200044` | Rate Limits & Quotas | **JSON Node Count Limit Exceeded** | Incoming JSON exceeded the maximum node/container safety limit. | Split large requests into smaller paginated batches. |
| `ERROR: 200045` | Rate Limits & Quotas | **HTTP Request Header Oversized** | HTTP request headers exceeded server size limits. | Clear stale cookies or shorten custom headers. |
| `ERROR: 200046` | Authentication & Access | **HTTP Method Not Allowed (405)** | The endpoint does not accept this HTTP verb. | Use the documented HTTP method (GET/POST) for the endpoint. |

## 300000–300099: Validation, Bencode, Storage, Security Shield & E2EE Vault

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 300001` | Input Validation | **Missing Required Input or Target** | A required magnet URI, infohash, URL, or source path was empty. | Provide a valid magnet link, infohash, .torrent file, or path. |
| `ERROR: 300002` | Input Validation | **Invalid Magnet URI or Infohash** | The provided magnet link or infohash is malformed or unsupported. | Verify it is a valid magnet:?xt=urn:btih:... URI, 40-char hex, 32-char Base32, or 64-char v2 hash. |
| `ERROR: 300003` | Input Validation | **Invalid or Corrupt .torrent File** | The .torrent file could not be parsed or failed structural validation. | Re-download the .torrent file from a trusted source. |
| `ERROR: 300004` | Input Validation | **Invalid Setting Value or Format** | A settings field contained an out-of-range or unrecognized value. | Enter a value within the documented range and save again. |
| `ERROR: 300005` | Input Validation | **Invalid Category or Tag Name** | Category or tag name contained forbidden characters or exceeded length limits. | Use plain alphanumeric category names without path separators. |
| `ERROR: 300010` | Storage & Filesystem | **Insufficient Disk Storage Space** | Free space on the target drive is below the torrent size plus safety reserve. | Free up disk space or choose another download directory. |
| `ERROR: 300011` | Storage & Filesystem | **Configured Storage Limit Reached** | Transfers paused because downloads reached your configured storage limit. | Clear old transfers or raise max_storage_limit in Settings. |
| `ERROR: 300012` | Storage & Filesystem | **Configured Daily Data Limit Reached** | Transfers paused because your daily data cap was reached. | Wait for the daily reset or adjust daily_data_limit in Settings. |
| `ERROR: 300013` | Storage & Filesystem | **File or Directory Not Found** | The requested file, folder, or transfer payload no longer exists on disk. | Verify the file was not moved/deleted externally, or re-download it. |
| `ERROR: 300014` | Storage & Filesystem | **Path Outside Allowed Workspace** | Path sandbox guard blocked access outside Kyoko's allowed download/upload roots. | Move or select files inside your configured download directory. |
| `ERROR: 300015` | Storage & Filesystem | **File Rename or Write Permission Denied** | The OS denied write, rename, or delete permission on the target path. | Check folder permissions or grant storage access on Android. |
| `ERROR: 300020` | Security Shield | **Malware or Suspicious File Flagged** | Kyoko Security Shield detected a dangerous executable, disguised file, or malware lure. | Inspect the flagged files carefully; delete the transfer unless you fully trust the source. |
| `ERROR: 300021` | Security Shield | **Strict Protection Auto-Blocked Transfer** | Strict Security Shield mode automatically paused/blocked a transfer with risky files. | Review the file list or lower Security Shield to Normal only for trusted torrents. |
| `ERROR: 300022` | Security Shield | **Blocked Opening Unsafe Executable** | Kyoko refused to directly launch an executable (.apk, .exe, .sh, .js, .html, .svg, etc.). | Open the file manually from your system file manager only if you have verified its safety. |
| `ERROR: 300023` | Security Shield | **Path Traversal, Symlink, or Zip-Bomb Blocked** | A torrent, archive, or path contained a symlink, ../ traversal, or decompression bomb. | Blocked automatically to protect your filesystem; discard the untrusted file. |
| `ERROR: 300024` | E2EE Vault | **Vault Decryption or Passphrase Failed** | The backup vault could not be decrypted (wrong passphrase, modified file, or bad header). | Double-check your passphrase and confirm the .enc.json file was not edited or truncated. |
| `ERROR: 300025` | Input Validation | **Invalid Infohash Length** | Infohash was not 40 hex chars (v1), 32 Base32 chars (v1), or 64 hex chars (v2). | Copy the full infohash without truncation. |
| `ERROR: 300026` | Input Validation | **Invalid Base32 Infohash Encoding** | A 32-character Base32 infohash contained characters outside A-Z and 2-7. | Verify the magnet link or Base32 hash characters. |
| `ERROR: 300027` | Input Validation | **Invalid BitTorrent v2 Multihash** | A BitTorrent v2 magnet xt=urn:btmh: value did not start with 1220 + 64 hex chars. | Check the full v2 magnet link. |
| `ERROR: 300028` | Input Validation | **Pure BitTorrent v2 Unsupported on Android Engine** | Android's embedded librqbit 9.x engine supports v1 and hybrid v1+v2 torrents, not pure v2-only torrents. | Use a v1 or hybrid torrent on Android, or download pure v2 torrents via Kyoko Web/Desktop (libtorrent 2.x). |
| `ERROR: 300029` | Bencode & Integrity | **Invalid Torrent Bencode Syntax** | The .torrent file contains malformed bencode syntax. | Obtain an uncorrupted copy of the .torrent file. |
| `ERROR: 300030` | Bencode & Integrity | **Non-Canonical Bencode Integer** | Strict bencode parser rejected leading zeros or -0 in torrent metadata. | Re-create or obtain a spec-compliant .torrent file. |
| `ERROR: 300031` | Bencode & Integrity | **Unsorted or Duplicate Bencode Dictionary Keys** | The .torrent dictionary keys were not strictly sorted and unique (possible hash-smuggling attempt). | Reject untrusted .torrent files with malformed dictionaries. |
| `ERROR: 300032` | Bencode & Integrity | **Bencode Nesting Depth Exceeded** | Torrent metadata exceeded maximum bencode recursion depth (64). | Discard the malformed or malicious .torrent file. |
| `ERROR: 300033` | Bencode & Integrity | **Unexpected Trailing Bytes in Torrent File** | The .torrent file contained unparsed trailing data after the root dictionary. | Obtain a clean .torrent file. |
| `ERROR: 300034` | Bencode & Integrity | **Metadata Cache Infohash Mismatch** | A cached .torrent fetched for a magnet link did not match the expected SHA-1 infohash. | Discarded automatically; Kyoko will fetch verified metadata from peers. |
| `ERROR: 300035` | Path Security | **Null Byte in Path Rejected** | A filename or path contained an embedded null byte. | Sanitize the filename and retry. |
| `ERROR: 300036` | Path Security | **Bidirectional Unicode Override Character Blocked** | A filename contained Unicode bidirectional override characters (extension spoofing risk). | Inspect the file carefully; Kyoko strips/blocks RTLO spoofing. |
| `ERROR: 300037` | Path Security | **Windows Reserved Device Name Blocked** | A filename used a reserved OS device name (CON, PRN, AUX, NUL, COM1-9, LPT1-9). | Rename the target to a standard filename. |
| `ERROR: 300038` | Path Security | **Hidden Dotfile Access Blocked** | Kyoko blocks browsing or exposing hidden dotfiles inside workspace folders. | Select a non-hidden file or directory. |
| `ERROR: 300039` | Path Security | **App State Directory Access Blocked** | Direct file operations on Kyoko's internal state/secrets directory are forbidden. | Choose a path inside your downloads or uploads folder. |
| `ERROR: 300040` | Path Security | **Download Root Escape Attempt Blocked** | A resolved path pointed outside the configured download workspace. | Blocked automatically to prevent arbitrary file read/write. |
| `ERROR: 300041` | Storage & Filesystem | **Read-Only Filesystem** | The target drive or SD card is mounted read-only. | Select a writable storage location in Settings. |
| `ERROR: 300042` | Storage & Filesystem | **File Locked by Another Process** | Another application currently holds an exclusive lock on the file. | Close the other app using the file and retry. |
| `ERROR: 300043` | Storage & Filesystem | **Disk I/O Read Error** | The storage medium returned a hardware or filesystem read error. | Check disk health (SMART) or SD card integrity. |
| `ERROR: 300044` | Storage & Filesystem | **Disk I/O Write Error** | Writing downloaded piece data to disk failed. | Check free space, permissions, and drive health. |
| `ERROR: 300045` | Storage & Filesystem | **File Pre-Allocation Failed** | The filesystem could not pre-allocate space for the torrent payload. | Switch file_allocation to trunc/sparse in Settings. |
| `ERROR: 300046` | Storage & Filesystem | **Partial Payload File Missing on Disk** | Expected downloaded files were removed externally while the transfer was tracked. | Run Force Recheck or remove and re-add the transfer. |
| `ERROR: 300047` | Security Shield | **Magic-Byte File Spoofing Detected** | File header magic bytes (e.g. MZ/ELF/DEX) did not match its benign-looking extension. | Do not open the file; delete the transfer. |
| `ERROR: 300048` | Security Shield | **Disguised Nested Archive Detected** | Security Shield detected a polyglot or archive masquerading as a media/document file. | Inspect or delete the suspicious file. |
| `ERROR: 300049` | Security Shield | **Double Extension Lure Blocked** | A filename used a deceptive double extension (e.g. movie.mp4.exe). | Delete the suspicious transfer. |
| `ERROR: 300050` | Security Shield | **Script Payload Blocked** | Security Shield flagged an executable script file (.sh, .ps1, .bat, .vbs, .js). | Only allow if you explicitly expect and trust scripts in this torrent. |
| `ERROR: 300051` | Security Shield | **Deep Content Scan Threat Detected** | Deep payload inspection detected high-risk executable or macro signatures. | Delete the transfer unless independently verified. |
| `ERROR: 300052` | Security Shield | **Online Hash Reputation Match** | A file's SHA-256 matched a known malicious sample in online threat intelligence. | Remove the transfer and delete files immediately. |
| `ERROR: 300053` | Security Shield | **Custom Blocked Extension Matched** | A file matched an extension listed in your custom blocked_extensions setting. | Remove the extension from Settings -> Security if you want to allow it. |
| `ERROR: 300054` | E2EE Vault | **Unsupported Vault Format Version** | The backup file's format header is not a supported KYOKO-E2EE-VAULT version. | Use a matching Kyoko version to import this backup. |
| `ERROR: 300055` | E2EE Vault | **Vault AAD File Context Mismatch** | Authenticated encryption AAD did not match the expected state file context (possible file swap). | Restore from an untampered backup. |
| `ERROR: 300056` | E2EE Vault | **Vault KDF Parameters Out of Bounds** | Key derivation parameters in the vault header fell outside safe memory/iteration bounds. | Reject untrusted or hand-modified vault files. |
| `ERROR: 300057` | E2EE Vault | **Vault SHA-512 Integrity Check Failed** | The vault's integrity digest did not match its contents. | The backup file is corrupted or tampered; restore an earlier copy. |
| `ERROR: 300058` | E2EE Vault | **Vault File Truncated or Corrupt** | The encrypted vault file ended unexpectedly or is invalid JSON. | Re-export the backup or restore a complete copy. |
| `ERROR: 300059` | E2EE Vault | **Vault Key Derivation Failed** | Could not derive the vault encryption key (low memory or crypto backend error). | Close memory-heavy apps and retry. |
| `ERROR: 300060` | Input Validation | **Empty Batch After Filtering** | All submitted tokens were invalid or duplicates. | Check your input format and try again. |

## 400000–400099: Engine, Transfers, Magnets, Trackers, ZIP, WebRTC, Search & RSS

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 400001` | Engine & Queue | **Engine Initializing or Not Ready** | The torrent engine is still starting up or restarting after a settings change. | Wait a few seconds and retry. |
| `ERROR: 400002` | Engine & Queue | **Transfer or Handle Not Found** | The referenced transfer ID no longer exists in the active engine session. | Refresh the queue list. |
| `ERROR: 400003` | Engine & Queue | **Transfer State Transition Failed** | The requested pause, resume, recheck, or force-start action is invalid for the current transfer state. | Check whether the transfer is already completed, paused, or blocked by battery/malware guards. |
| `ERROR: 400004` | Engine & Queue | **Torrent Creation or Publish Failed** | Building or registering a new .torrent package failed. | Verify the source path exists, is readable, and contains at least one file. |
| `ERROR: 400005` | Trackers & Swarms | **Tracker Announce or Reannounce Error** | Communicating with one or more BitTorrent trackers failed. | Check tracker URLs, internet connectivity, or add additional healthy trackers. |
| `ERROR: 400006` | Archives & ZIP | **ZIP Packaging Error** | Creating a downloadable ZIP archive of transfer files failed. | Check available temporary disk space and file readability. |
| `ERROR: 400007` | Archives & ZIP | **ZIP File Count Limit Exceeded** | More than 10,000 files were selected for a single ZIP archive. | Select fewer files or copy the folder directly. |
| `ERROR: 400008` | WebRTC & Hybrid | **WebRTC / WebTorrent Engine Error** | The browser WebRTC engine encountered an error or is blocking local-only operations. | Switch Engine Mode to Auto or Normal in Settings for full TCP/UDP BitTorrent support. |
| `ERROR: 400009` | Search & RSS | **Custom Search Indexer or RSS Error** | A custom search indexer or RSS feed URL/regex filter failed validation or parsing. | Check the indexer/RSS URL and regex syntax in Settings. |
| `ERROR: 400010` | Platform & Intents | **No App Available to Open File** | No installed Android/desktop application is registered for this file MIME type. | Install a compatible viewer/player or open the file from your file manager. |
| `ERROR: 400011` | Engine & Queue | **Google Drive Sync Error** | Uploading completed files to Google Drive failed or Drive is not mounted. | Mount Google Drive in Colab and verify available Drive quota. |
| `ERROR: 400012` | Magnets & Metadata | **Magnet Metadata Fetch Timed Out** | No reachable seeder or peer delivered the torrent's .torrent metadata within 45 seconds. | Verify the seeder is online and reachable (public IP/UPnP/uTP/WebSeed), or share the .torrent file directly. |
| `ERROR: 400013` | Magnets & Metadata | **No Peers Found for Swarm** | Neither DHT nor configured trackers returned active peers for this infohash. | Wait for peers to come online, add public trackers, or use a WebSeed. |
| `ERROR: 400014` | Trackers & Swarms | **Tracker Returned Failure Reason** | The tracker explicitly rejected the announce (e.g. unregistered torrent or invalid passkey). | Check private tracker credentials or torrent registration status. |
| `ERROR: 400015` | Trackers & Swarms | **All Trackers Unreachable** | Every tracker tier in the torrent failed to respond. | Verify internet/proxy connectivity or enable DHT for public torrents. |
| `ERROR: 400016` | Trackers & Swarms | **Peer Protocol Handshake Failed** | Connected peer sent an invalid BitTorrent handshake or mismatched infohash. | Normal for stale peer entries; Kyoko disconnects and tries other peers. |
| `ERROR: 400017` | Trackers & Swarms | **Peer Encryption Requirement Mismatch** | Peer was dropped because require_crypto is enabled and the peer refused encrypted handshake. | Disable require_crypto only if connecting to legacy peers that do not support MSE/PE. |
| `ERROR: 400018` | Engine & Queue | **Duplicate Transfer Already in Queue** | A transfer with the same infohash is already active or queued. | Check your existing queue instead of adding a duplicate. |
| `ERROR: 400019` | Engine & Queue | **Duplicate Transfer Already on Disk** | Smart deduplication skipped this item because its files already exist on disk. | Disable dedupe_downloads in Settings if you intentionally want a second copy. |
| `ERROR: 400020` | Engine & Queue | **Piece Hash Verification Failed** | One or more downloaded pieces failed cryptographic hash verification. | Kyoko automatically re-downloads corrupted pieces; run Force Recheck if persistent. |
| `ERROR: 400021` | Engine & Queue | **Force Recheck Failed** | Could not verify existing files on disk against piece hashes. | Verify the download folder is mounted and readable. |
| `ERROR: 400022` | Engine & Queue | **Invalid File Selection Index** | One or more requested 1-based file indices are out of range for this torrent. | Refresh the torrent details drawer and re-select files. |
| `ERROR: 400023` | Engine & Queue | **Empty File Selection Rejected** | At least one file must remain selected in a torrent. | Select one or more files or pause/remove the transfer instead. |
| `ERROR: 400024` | Engine & Queue | **Sequential Mode Unsupported by Backend** | The active backend does not support dynamic sequential toggle on this transfer. | Use libtorrent or librqbit for sequential streaming. |
| `ERROR: 400025` | Engine & Queue | **Super-Seeding Unsupported by Backend** | Super-seeding is only available on the libtorrent backend. | Switch Engine Backend to libtorrent in Settings. |
| `ERROR: 400026` | Engine & Queue | **Engine Session Restart Failed** | Restarting the BitTorrent session after a settings change failed. | Check port conflicts and proxy syntax in Settings. |
| `ERROR: 400027` | Engine & Queue | **Engine Shutdown Timed Out** | The engine did not finish flushing state within the shutdown grace window. | Verify disk responsiveness; fastresume will re-verify on next launch. |
| `ERROR: 400028` | Engine & Queue | **libtorrent Session Initialization Failed** | python-libtorrent failed to initialize or is not installed. | Install python-libtorrent or switch Engine Backend to aria2. |
| `ERROR: 400029` | Engine & Queue | **aria2 RPC Call Error** | The aria2 JSON-RPC server returned an error response. | Check aria2 logs or restart the engine. |
| `ERROR: 400030` | Engine & Queue | **aria2 Process Exited Unexpectedly** | The background aria2c daemon terminated unexpectedly. | Restart Kyoko or inspect disk/memory limits. |
| `ERROR: 400031` | Engine & Queue | **librqbit Session Initialization Failed** | Android's embedded librqbit session failed to start. | Check download directory permissions and BitTorrent port settings. |
| `ERROR: 400032` | Engine & Queue | **Fastresume State Corrupt** | Saved fastresume metadata could not be loaded. | Kyoko will re-verify existing files automatically. |
| `ERROR: 400033` | Engine & Queue | **Queue State File Corrupt** | Persisted queue or settings JSON was corrupted and backed up. | Kyoko reset to safe defaults and saved a .corrupt backup file. |
| `ERROR: 400034` | Engine & Queue | **Queue Restore Partial Failure** | One or more persisted transfers could not be restored on startup. | Check Library to re-add any missing items. |
| `ERROR: 400035` | Archives & ZIP | **ZIP Archiving Cancelled** | ZIP creation was cancelled by the user before completion. | Start archiving again if you still need the ZIP file. |
| `ERROR: 400036` | Archives & ZIP | **ZIP Decompression Bomb Blocked** | A compressed payload exceeded safe decompressed size ratios. | Blocked automatically to prevent memory/disk exhaustion. |
| `ERROR: 400037` | Archives & ZIP | **ZIP Total Size Cap Exceeded** | Selected files exceeded the 64 GB single-ZIP archive limit. | Download files individually or split into smaller selections. |
| `ERROR: 400038` | Archives & ZIP | **ZIP Archive Write Failed** | Could not write the temporary ZIP archive to disk. | Verify free disk space in Kyoko's working directory. |
| `ERROR: 400039` | Cloud & Colab | **Google Drive Not Mounted** | Google Drive sync was requested, but /content/drive is not mounted. | Mount Google Drive in your Colab notebook first. |
| `ERROR: 400040` | Cloud & Colab | **Google Drive Upload Cancelled** | The in-progress Google Drive copy was cancelled by the user. | Restart Drive sync from the transfer menu if needed. |
| `ERROR: 400041` | Cloud & Colab | **Google Drive Storage Quota Exceeded** | Google Drive does not have enough free space for the selected files. | Free space in Google Drive or sync individual smaller files. |
| `ERROR: 400042` | WebRTC & Hybrid | **WebRTC Tracker Disconnected** | Could not connect to a WSS WebTorrent tracker. | Check internet access or switch to Auto/Normal engine mode. |
| `ERROR: 400043` | WebRTC & Hybrid | **WebRTC Peer Connection Failed** | Browser WebRTC ICE negotiation failed (often strict corporate NAT/firewall). | Use the Normal local engine for standard TCP/uTP peers. |
| `ERROR: 400044` | WebRTC & Hybrid | **WebRTC Mode Blocks Local-Only Setting** | This action or setting requires the local engine and is paused in WebRTC-only mode. | Switch Engine Mode to Auto or Normal. |
| `ERROR: 400045` | Search & RSS | **Search Query Empty or Too Long** | Search query was blank or exceeded the 200-character safety cap. | Enter a concise search term under 200 characters. |
| `ERROR: 400046` | Search & RSS | **Search Indexer Timed Out** | One or more torrent search indexers timed out. | Retry or select a faster indexer source. |
| `ERROR: 400047` | Search & RSS | **Search Indexer Parse Error** | An indexer returned HTML/JSON that could not be parsed. | The remote indexer may have changed format or presented a CAPTCHA. |
| `ERROR: 400048` | Search & RSS | **RSS Feed Parse Error** | The RSS/Atom feed XML was malformed or unreadable. | Verify the feed URL returns valid RSS/Atom XML. |
| `ERROR: 400049` | Search & RSS | **RSS Feed Count Limit Exceeded** | Maximum configured RSS feed limit (200) was reached. | Remove unused RSS feeds before adding new ones. |
| `ERROR: 400050` | Search & RSS | **RSS Feed Poll Failed** | Scheduled polling of an RSS feed failed. | Check network/proxy access and feed availability. |
| `ERROR: 400051` | Search & RSS | **Invalid Search Regular Expression** | A regex search or RSS filter pattern failed to compile or exceeded length limits. | Fix the regex syntax or disable regex mode. |
| `ERROR: 400052` | Engine & Queue | **No Source URI Available to Resume** | The transfer has neither an active handle nor a saved magnet/torrent source. | Re-add the original magnet link or .torrent file. |

## 500000–500099: Updater, Integrity, Signatures, Platform & Power

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 500001` | Updater & Integrity | **Untrusted Update URL Blocked** | Update downloader refused a URL outside the official GitHub Releases origin. | Only install updates from the official ixmuted/kyoko repository. |
| `ERROR: 500002` | Updater & Integrity | **Missing SHA-256 Update Checksum** | Release metadata did not include a verifiable SHA-256 checksum. | Wait for the release checksums asset to finish publishing, then retry. |
| `ERROR: 500003` | Updater & Integrity | **Update SHA-256 Checksum Mismatch** | Downloaded update artifact failed SHA-256 integrity verification. | Aborted automatically; retry download or verify manually on GitHub. |
| `ERROR: 500004` | Updater & Integrity | **Overlay Manifest Verification Failed** | Web/Desktop overlay update manifest was missing, invalid, or failed verification. | Re-download the full release package from GitHub Releases. |
| `ERROR: 500005` | Updater & Integrity | **In-App Updates Disabled in Environment** | Self-updates are disabled automatically in ephemeral environments like Google Colab. | Re-run the setup cell in a fresh notebook to pull the latest release. |
| `ERROR: 500006` | Power & Battery | **Low-Battery Auto-Pause Active** | Transfers paused automatically because unplugged battery fell below min_battery_percent. | Plug in a charger, confirm override, or adjust min_battery_percent in Settings. |
| `ERROR: 500007` | Updater & Integrity | **APK Signature Verification Failed** | Downloaded APK signing certificate did not match the installed Kyoko release key. | Installation refused; download only official signed releases. |
| `ERROR: 500008` | Updater & Integrity | **APK Tamper Guard Alert** | Runtime integrity check detected unexpected APK modification. | Reinstall Kyoko from the official GitHub Releases page. |
| `ERROR: 500009` | Updater & Integrity | **Release Metadata Unavailable** | Could not fetch the latest release metadata from GitHub. | Check internet connection and retry later. |
| `ERROR: 500010` | Updater & Integrity | **GitHub API Rate Limit Reached** | Unauthenticated GitHub API requests hit the hourly rate limit. | Wait up to 60 minutes before checking for updates again. |
| `ERROR: 500011` | Updater & Integrity | **Update Download Interrupted** | The update file download was interrupted before completion. | Retry the update on a stable connection. |
| `ERROR: 500012` | Updater & Integrity | **Update Archive Corrupt** | The downloaded update ZIP archive could not be extracted. | Retry the update download. |
| `ERROR: 500013` | Updater & Integrity | **Overlay Manifest Missing** | The update package did not include overlay_manifest.json. | Download a complete official release package. |
| `ERROR: 500014` | Updater & Integrity | **Overlay Path Escape Blocked** | An entry in the update archive attempted to write outside the install directory. | Aborted automatically; report the compromised package. |
| `ERROR: 500015` | Updater & Integrity | **Update Rollback Failed** | Could not restore previous files after an interrupted update. | Re-extract the latest official Kyoko release over your install folder. |
| `ERROR: 500016` | Android Platform | **Android Storage Permission Denied** | Kyoko does not have Android storage permission for the selected directory. | Grant storage permission in Android App Settings or pick a SAF folder. |
| `ERROR: 500017` | Android Platform | **Android Notification Permission Denied** | Android notification permission was denied. | Enable notifications in Android Settings for background transfer alerts. |
| `ERROR: 500018` | Android Platform | **Foreground Service Restricted by OS** | Android prevented starting the background transfer foreground service. | Exempt Kyoko from strict battery restrictions in Android Settings. |
| `ERROR: 500019` | Power & Battery | **Battery Saver Throttle Active** | Transfer speeds and peer caps are throttled while Battery Saver is enabled. | Disable battery_saver_throttle in Settings if full speed is needed. |
| `ERROR: 500020` | Power & Battery | **Metered Network Throttle Active** | Transfers are throttled on metered cellular/hotspot connections. | Connect to Wi-Fi or disable metered_throttle in Settings. |
| `ERROR: 500021` | Power & Battery | **Thermal Throttling Active** | Device temperature triggered automatic transfer throttling. | Let the device cool down; speeds will recover automatically. |
| `ERROR: 500022` | System & Runtime | **Low Memory Condition** | Available system RAM is critically low. | Reduce max_parallel or disk_cache_mb in Settings. |
| `ERROR: 500023` | Android Platform | **UniFFI Native Bridge Error** | The Android Kotlin-to-Rust native engine bridge encountered an error. | Reinstall the APK matching your device CPU ABI (arm64-v8a/armeabi-v7a/x86_64). |
| `ERROR: 500024` | System & Runtime | **Background Worker Cancelled** | A background I/O or hashing task was cancelled. | Retry the operation if it was not cancelled intentionally. |
| `ERROR: 500025` | UI & Platform | **Clipboard Access Unavailable** | Browser or OS blocked clipboard write access (often non-HTTPS context). | Copy the text manually from the details view. |
| `ERROR: 500026` | UI & Platform | **QR Code Generation Failed** | The magnet URI was too long to encode into a scannable QR code. | Copy the magnet URI or infohash instead. |
| `ERROR: 500027` | Android Platform | **Share Intent Unreadable** | Android Share sheet passed a URI or text that Kyoko could not read. | Save the .torrent file locally and import it via the + button. |
| `ERROR: 500028` | Android Platform | **Content URI Unreadable** | Could not open the Android content:// stream for the selected file. | Re-select the file using the system document picker. |
| `ERROR: 500029` | Android Platform | **SAF Directory Permission Lost** | Android revoked persisted Storage Access Framework permission for the folder. | Re-select your download folder in Settings -> Storage. |
| `ERROR: 500030` | Desktop Platform | **Desktop File Picker Unavailable** | No native OS file picker is available in this headless/server environment. | Enter the path manually or drop files into the browser. |
| `ERROR: 500031` | Desktop Platform | **System Browser Open Failed** | Could not launch the system web browser automatically. | Open the printed local URL manually in your browser. |
| `ERROR: 500032` | Desktop Platform | **Reveal in Folder Failed** | Could not launch the OS file manager for the target directory. | Navigate to the shown download path manually. |
| `ERROR: 500033` | System & Runtime | **State Lock Acquisition Timeout** | Internal state lock timed out under heavy concurrent load. | Retry the action or restart Kyoko. |
| `ERROR: 500034` | System & Runtime | **System Clock Skew Detected** | Device clock appears severely skewed, affecting TLS and token expiry checks. | Enable automatic date & time sync in OS settings. |

## 600000–600099: Publish, Torrent Creation, Seeding, Uploads & Media

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 600001` | Publish & Create | **Publish Source Path Not Found** | The selected source file or folder for torrent creation no longer exists. | Re-select the file or folder and try again. |
| `ERROR: 600002` | Publish & Create | **Publish Refused Symbolic Link** | Kyoko refuses to package symbolic links into torrents for security. | Select the real target file or folder instead of a symlink. |
| `ERROR: 600003` | Publish & Create | **Publish Source Directory Is Empty** | The selected folder contains zero readable files. | Add at least one non-empty file to the folder before creating a torrent. |
| `ERROR: 600004` | Publish & Create | **Invalid Piece Size Selected** | Piece length must be 0 (Auto) or a power of two between 16 KiB and 64 MiB. | Select Automatic or a standard piece size preset. |
| `ERROR: 600005` | Publish & Create | **Piece Hashing Failed** | Reading file bytes while computing SHA-1 piece hashes failed. | Ensure the source files are not modified or unplugged during hashing. |
| `ERROR: 600006` | Publish & Create | **Piece Hashing Cancelled** | Torrent creation was cancelled while hashing pieces. | Start torrent creation again when ready. |
| `ERROR: 600007` | Publish & Create | **Torrent Bencode Serialization Failed** | Failed to encode the generated torrent dictionary. | Check custom metadata fields for invalid characters. |
| `ERROR: 600008` | Publish & Create | **Writing Output .torrent File Failed** | Could not write the generated .torrent file to the created-torrents directory. | Verify free disk space and write permissions. |
| `ERROR: 600009` | Publish & Create | **Invalid Custom Torrent Name** | Custom torrent name contained forbidden path separators or control characters. | Use a plain folder name without /, \, or control characters. |
| `ERROR: 600010` | Publish & Create | **No Valid Trackers Supplied** | All supplied tracker URLs were invalid or blocked by SSRF rules. | Select a tracker preset (Public/WSS/Hybrid) or enter valid tracker URLs. |
| `ERROR: 600011` | Publish & Create | **Invalid Tracker URL Filtered** | A tracker URL used an unsupported scheme or targeted a private/local IP. | Use public http://, https://, udp://, ws://, or wss:// tracker URLs. |
| `ERROR: 600012` | Publish & Create | **Invalid WebSeed URL Filtered** | A WebSeed URL was not a valid public HTTPS URL. | Use public https:// WebSeed URLs without embedded credentials. |
| `ERROR: 600013` | Publish & Upload | **Invalid Upload Batch ID** | The streamed upload batch identifier failed format validation. | Retry the upload from the Publish page. |
| `ERROR: 600014` | Publish & Upload | **Upload Staging Batch Expired** | The staged upload batch exceeded the 6-hour staging TTL. | Re-select and upload the files again. |
| `ERROR: 600015` | Publish & Upload | **Upload Batch Missing Files** | No staged files were found for the submitted upload batch ID. | Re-select files and wait for upload to complete before clicking Create. |
| `ERROR: 600016` | Publish & Upload | **Upload Chunk Write Failed** | Server failed to write an uploaded file chunk to staging storage. | Check available disk space on the server host. |
| `ERROR: 600017` | Publish & Upload | **Upload Stream Interrupted or Timed Out** | The browser-to-server file upload stream timed out or disconnected. | Retry on a steadier connection, or use a local machine path for very large files. |
| `ERROR: 600018` | Publish & Upload | **Upload Batch Exceeds 2 GB Limit** | Browser streamed uploads are capped at 2 GB per batch. | Use the 'Or use a path on this machine' option for files larger than 2 GB. |
| `ERROR: 600019` | Publish & Upload | **Upload Batch Exceeds 200 Files Limit** | Browser streamed uploads are capped at 200 files per batch. | Use a local folder path for directories with more than 200 files. |
| `ERROR: 600020` | Publish & Seeding | **Published Torrent Record Not Found** | The referenced published torrent entry no longer exists. | Refresh the Published list. |
| `ERROR: 600021` | Publish & Seeding | **Rename Published Torrent Failed** | Could not rename the published torrent record. | Ensure the new name is non-empty and under 180 characters. |
| `ERROR: 600022` | Publish & Seeding | **Delete Published Torrent Failed** | Could not remove the published torrent entry or its .torrent file. | Stop active seeding first and verify file permissions. |
| `ERROR: 600023` | Publish & Seeding | **Start Seeding Failed** | Could not attach the published torrent to the engine for seeding. | Verify the original source files still exist at their saved path. |
| `ERROR: 600024` | Publish & Seeding | **Stop Seeding Failed** | Could not stop the active seeding handle. | Refresh the queue and try stopping again. |
| `ERROR: 600025` | Publish & Seeding | **Seed Source Files Missing on Disk** | The original files used to publish this torrent were moved or deleted. | Restore the files to their original path to resume seeding. |
| `ERROR: 600026` | Publish & Seeding | **Seed Auto-Stop Timer Expired** | Seeding stopped automatically because the configured seed_time duration elapsed. | Restart seeding manually or raise seed_time in Settings. |
| `ERROR: 600027` | Publish & Seeding | **Seed Ratio Target Reached** | Seeding stopped automatically after reaching the configured seed_ratio. | Raise or disable seed_ratio in Settings to seed longer. |
| `ERROR: 600028` | Publish & Seeding | **Private Torrent Requires Tracker URL** | A private torrent (BEP 27) disables DHT/PEX and needs at least one tracker. | Add a private tracker announce URL before publishing. |
| `ERROR: 600029` | Media & Files | **Media Preview Format Unsupported** | The browser or device cannot natively preview this media codec/container. | Download or open the file in an external media player. |
| `ERROR: 600030` | Media & Files | **Invalid Media Stream Byte Range** | The media player requested a byte range beyond the file size. | Reload the media player or wait for the file to finish downloading. |
| `ERROR: 600031` | Media & Files | **External File Deletion Failed** | Deleting downloaded payload files from external storage failed. | Check OS permissions and remove any leftover files via your file manager. |

## 900000–900099: General Fallback

| Code | Category | Title | Cause | Recommended Action |
| :--- | :--- | :--- | :--- | :--- |
| `ERROR: 900000` | General | **Unclassified or Unexpected Error** | An unexpected error occurred that did not match a specific diagnostic rule. | Inspect the accompanying message and sanitized logs, then report the issue with ERROR: 900000. |

## Reporting an Issue

When reporting an issue on GitHub, include:

1. The exact `ERROR: NNNNNN` code displayed in the toast banner.
2. Your platform (Android, Web/Desktop, or Browser Extension) and Kyoko version.
3. Sanitized diagnostic logs (never include unredacted proxy credentials, passphrases, or API tokens).
