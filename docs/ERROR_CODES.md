# Error code reference (`KY-xxxx`)

Every error toast, dialog, or status banner across Kyoko Web, Windows Desktop, Linux Desktop, the browser extension, and Android includes a `KY-xxxx` code. Each code points directly to the subsystem that raised the error and tells you what to check first.

---

## Contents

1. [How to read error codes](#how-to-read-error-codes)
2. [Collecting safe diagnostic logs](#collecting-safe-diagnostic-logs)
3. [Quick lookup table](#quick-lookup-table)
4. [1xxx — Network, DNS, SSRF, and proxy](#1xxx--network-dns-ssrf-and-proxy)
5. [2xxx — Authentication, pairing, and limits](#2xxx--authentication-pairing-and-limits)
6. [3xxx — Validation, storage, paths, and security shield](#3xxx--validation-storage-paths-and-security-shield)
7. [4xxx — Engine, search, RSS, WebRTC, and ZIP](#4xxx--engine-search-rss-webrtc-and-zip)
8. [5xxx — Updater, integrity, and power](#5xxx--updater-integrity-and-power)
9. [9xxx — General fallback](#9xxx--general-fallback)
10. [Escalation checklist](#escalation-checklist)

---

## How to read error codes

| Range | Subsystem | Typical scope |
| --- | --- | --- |
| `KY-1xxx` | Network, DNS, SSRF validation, proxy/Tor, remote HTTP status | Search, RSS, trackers, `.torrent` URL fetch, kill switch |
| `KY-2xxx` | Local API auth, extension pairing, rate limits, queue/batch caps | Web/Desktop HTTP server, browser extension, search rate limits |
| `KY-3xxx` | Input validation, disk space, paths, Malware Guard, backup vaults | Adding torrents, file operations, security scanner, E2EE restore |
| `KY-4xxx` | BitTorrent engine, torrent creation, trackers, ZIP, WebRTC, file intents | Transfers, Upload tab, Transfer Inspector, Android open-with |
| `KY-5xxx` | Updater checksums/manifests, platform update restrictions, battery pause | Software Updates, Android power management |
| `KY-9xxx` | Unclassified / general error | Catch-all wrapper when no narrower code matched |

---

## Collecting safe diagnostic logs

Before reporting a bug or digging into a recurring code:

1. **Web / Desktop:** Open **Settings → View logs** (or inspect `STATE_DIR/security/logs/security.log` and `STATE_DIR/logs/aria2.log`).
2. **Android:** Open **Settings → Security & Backups → View logs** (shows the most recent 100 entries).
3. Kyoko runs log redaction automatically (`proxy_url`, `tor_socks5_proxy`, credentials in URLs, bearer/extension tokens, passphrases, and search query parameters are replaced with `[REDACTED]` / `[REDACTED_PROXY]`).
4. Even with automatic redaction, skim any snippet before sharing publicly to make sure it does not contain local filenames or personal paths you prefer to keep private.

---

## Quick lookup table

| Code | Short label | Category |
| --- | --- | --- |
| `KY-1001` | No internet connection / offline | Network |
| `KY-1002` | Connection or request timed out | Network |
| `KY-1003` | Host unreachable / DNS failed | Network |
| `KY-1004` | Local Kyoko daemon unreachable | Network |
| `KY-1010` | SSRF blocked: private LAN IP | SSRF |
| `KY-1011` | SSRF blocked: loopback / localhost | SSRF |
| `KY-1012` | SSRF blocked: own listen port | SSRF |
| `KY-1013` | SSRF blocked: cloud metadata / `.internal` | SSRF |
| `KY-1014` | SSRF blocked: cross-host redirect from local indexer | SSRF |
| `KY-1015` | SSRF blocked: redirect limit or invalid redirect | SSRF |
| `KY-1016` | Disallowed URL scheme | SSRF |
| `KY-1020` | Proxy kill switch active | Proxy |
| `KY-1021` | Invalid or unsupported proxy configuration | Proxy |
| `KY-1022` | SOCKS5 / Tor proxy connection error | Proxy |
| `KY-1030` | Remote source returned HTTP `4xx`/`5xx` | HTTP |
| `KY-2001` | Unauthorized: missing or invalid token | Auth |
| `KY-2002` | Auth temporarily locked out | Auth |
| `KY-2003` | Origin / CSRF / Host validation failed | Auth |
| `KY-2004` | Extension ECDH / PoP pairing failed | Auth |
| `KY-2005` | Extension token scope restricted | Auth |
| `KY-2010` | Per-minute search rate limit reached | Limits |
| `KY-2011` | Daily search safety limit reached | Limits |
| `KY-2012` | API rate limit reached (HTTP 429) | Limits |
| `KY-2013` | Active queue limit reached (max 500) | Limits |
| `KY-2014` | Batch item limit exceeded (max 200) | Limits |
| `KY-2015` | Payload, URI, or `.torrent` size exceeded | Limits |
| `KY-3001` | Empty or missing input | Validation |
| `KY-3002` | Invalid magnet URI or info hash | Validation |
| `KY-3003` | Invalid or corrupted `.torrent` file | Validation |
| `KY-3004` | Invalid setting, theme, or format | Validation |
| `KY-3010` | Low disk space | Storage |
| `KY-3011` | Maximum storage limit reached | Storage |
| `KY-3012` | Daily data quota reached | Storage |
| `KY-3013` | File or folder not found | Storage |
| `KY-3014` | Path outside allowed workspace | Storage |
| `KY-3015` | Rename or filesystem write error | Storage |
| `KY-3020` | Malware guard: disguised executable | Shield |
| `KY-3021` | Strict shield: executable or installer blocked | Shield |
| `KY-3022` | Blocked opening unsafe executable | Shield |
| `KY-3023` | Archive / ZIP-bomb or symlink traversal blocked | Shield |
| `KY-3024` | Vault decryption failed | Security |
| `KY-4001` | Engine initializing or not ready | Engine |
| `KY-4002` | Transfer handle / job ID not found | Engine |
| `KY-4003` | Transfer control action failed | Engine |
| `KY-4004` | Torrent creation or publishing failed | Engine |
| `KY-4005` | Tracker update or reannounce failed | Engine |
| `KY-4006` | ZIP bundle creation failed | Files |
| `KY-4007` | Too many files selected for ZIP (max 10,000) | Files |
| `KY-4008` | WebRTC / WebTorrent bridge error | Engine |
| `KY-4009` | Custom search source or RSS feed error | Search/RSS |
| `KY-4010` | No app can open this file (Android) | Android |
| `KY-5001` | Update refused: untrusted URL | Updater |
| `KY-5002` | Update refused: missing SHA-256 checksum | Updater |
| `KY-5003` | Update refused: SHA-256 mismatch | Updater |
| `KY-5004` | Overlay manifest integrity failed | Updater |
| `KY-5005` | In-app updates disabled on platform | Updater |
| `KY-5006` | Battery pause threshold active | Power |
| `KY-9000` | General / unclassified error | General |

---

## 1xxx — Network, DNS, SSRF, and proxy

### `KY-1001` — No internet connection / device offline
- **Platforms:** Web, Desktop, Extension, Android.
- **Meaning:** The OS reported no active network route or the outbound socket failed immediately because the device is offline.
- **Common causes:** Airplane mode, disconnected Wi-Fi, captive portal, disabled cellular data, or VPN stuck reconnecting.
- **How to fix:**
  1. Confirm other websites load in a browser.
  2. Disable Airplane mode or reconnect Wi-Fi/Ethernet.
  3. On Android, check whether data saver or firewall apps are blocking Kyoko.
  4. Retry the search, RSS poll, or resume the transfer.
- **Related settings:** `metered_throttle`, `privacy_kill_switch`.

### `KY-1002` — Connection or request timed out
- **Platforms:** All.
- **Meaning:** A remote indexer, RSS feed, tracker, or `.torrent` URL did not answer within the configured timeout.
- **Common causes:** Slow or overloaded public indexer, firewall silently dropping packets, congested Tor exit node, or short timeout settings.
- **How to fix:**
  1. Retry after a few seconds; Android automatically cools down failing search hosts via a circuit breaker.
  2. Switch the search source filter from one indexer to `all`.
  3. Increase `connect_timeout` or `tracker_timeout` (defaults: `15` seconds) under **Settings → Engine** (Advanced mode).
  4. If using Tor/SOCKS5, try a different circuit or verify proxy responsiveness.
- **Related settings:** `connect_timeout`, `tracker_timeout`, `bt_metadata_timeout`.

### `KY-1003` — Host unreachable / DNS resolution failed
- **Platforms:** All.
- **Meaning:** The hostname could not be resolved to an IP address or the host rejected routing.
- **Common causes:** ISP DNS blocking, typos in a custom search/RSS URL, offline DNS-over-HTTPS resolver, or dead domain mirror.
- **How to fix:**
  1. Verify the domain spelling in custom search sources or RSS feeds.
  2. Enable `doh_enabled` (DNS-over-HTTPS) if your ISP filters DNS responses.
  3. If using a SOCKS5 proxy, use `socks5h://` so the proxy resolves DNS remotely.
  4. Try an alternate built-in indexer mirror.
- **Related settings:** `doh_enabled`, `proxy_url`, `tor_socks5_proxy`.

### `KY-1004` — Local Kyoko daemon unreachable / offline
- **Platforms:** Web UI, Browser Extension.
- **Meaning:** The browser page or extension could not connect to `http://127.0.0.1:<port>/`.
- **Common causes:** Kyoko process exited, started on a different port, or extension port setting does not match.
- **How to fix:**
  1. Check the terminal running `main.py` or relaunch Kyoko (`python3 main.py --web` or `--daemon --port 6888`).
  2. Verify the port printed at startup matches the URL in your browser and extension popup settings.
  3. Check `curl -s http://127.0.0.1:6888/health` to confirm the server responds.
- **Related flags:** `--port`, `--daemon`, `lan_port`.

### `KY-1010` — SSRF blocked: non-public / private LAN IP
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A custom search URL, RSS feed, or redirect resolved to a private LAN address (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`) while LAN indexers are disallowed.
- **Common causes:** Connecting to a self-hosted indexer (Jackett, Prowlarr) on a home IP without opting in, or a malicious external redirect pointing into your home network.
- **How to fix:**
  1. If the host is your own trusted LAN service, enable `allow_lan_indexers` under **Settings → Privacy & Security** (Advanced mode).
  2. If it came from an untrusted third-party URL, remove that source immediately.
- **Related settings:** `allow_lan_indexers`.

### `KY-1011` — SSRF blocked: localhost / loopback hostname or IP
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A custom URL resolved to `127.0.0.0/8`, `::1`, or `localhost` while loopback indexers are blocked.
- **Common causes:** Local Jackett/Prowlarr running on the same computer or phone without enabling the loopback opt-in.
- **How to fix:**
  1. Enable `allow_loopback_indexers` only if you intentionally run a trusted local indexer on the same machine.
  2. Never point a custom search source at Kyoko's own port (blocked unconditionally by `KY-1012`).
- **Related settings:** `allow_loopback_indexers`.

### `KY-1012` — SSRF blocked: loopback request targeting Kyoko's own port
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A custom URL or redirect tried to reach Kyoko's own HTTP server port.
- **Common causes:** Misconfigured custom indexer URL set to `http://127.0.0.1:6888/...` or a malicious redirect loop.
- **How to fix:** Change the URL to point at the external indexer or its dedicated port (for example, Prowlarr on `9696`). This guard cannot be disabled.

### `KY-1013` — SSRF blocked: cloud metadata or `.internal` hostname
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A target URL resolved to a link-local address (`169.254.169.254`, `fe80::/10`) or an `.internal` cloud metadata hostname.
- **Common causes:** Untrusted external URL or redirect attempting to probe cloud VM instance metadata.
- **How to fix:** Remove the URL immediately. This protection cannot be bypassed.

### `KY-1014` — SSRF blocked: cross-host redirect from LAN/local custom indexer
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A custom indexer running on a LAN or loopback address returned an HTTP redirect to a different hostname.
- **Common causes:** Misconfigured reverse proxy or compromised local feed redirecting elsewhere.
- **How to fix:** Enter the final direct endpoint URL in your custom search source or RSS feed settings, or fix the proxy's redirect headers.

### `KY-1015` — SSRF blocked: too many redirects or invalid redirect
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A remote server exceeded the safe redirect hop cap or returned a malformed `Location` header.
- **Common causes:** Broken web server redirect loop or auth/login wall redirecting endlessly.
- **How to fix:** Open the URL in a browser to check where it actually lands, then use the final working RSS/API URL.

### `KY-1016` — Disallowed URL scheme
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A fetch request used a scheme other than `http://` or `https://` (such as `file://`, `ftp://`, `gopher://`, or `javascript:`).
- **Common causes:** Pasting a local file path into the URL field or a malformed RSS feed link.
- **How to fix:** Use `http://` or `https://` URLs for remote indexers, feeds, and `.torrent` URLs; use the local file picker for `.torrent` files on disk.

### `KY-1020` — Proxy kill switch active
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Transfers are intentionally paused or blocked because `privacy_kill_switch` is on alongside privacy mode, and no valid proxy or VPN interface is available.
- **Common causes:** Enabled kill switch without setting `proxy_url` / `tor_socks5_proxy`, or VPN tunnel (`net_interface`) disconnected.
- **How to fix:**
  1. Start your VPN or Tor/SOCKS5 proxy and confirm the address in `proxy_url` / `tor_socks5_proxy`.
  2. Check that `net_interface` (if set) is up and matches the active OS interface name (`wg0`, `tun0`, etc.).
  3. Only disable `privacy_kill_switch` if you are willing to transfer over your regular connection.
- **Related settings:** `privacy_kill_switch`, `proxy_url`, `tor_socks5_proxy`, `net_interface`, `anonymous_mode`.

### `KY-1021` — Invalid or unsupported proxy configuration
- **Platforms:** Web, Desktop, Android.
- **Meaning:** The URL stored in `proxy_url` or `tor_socks5_proxy` failed validation (bad scheme, missing host, invalid port, or malformed syntax).
- **Common causes:** Missing scheme (`127.0.0.1:9050` instead of `socks5h://127.0.0.1:9050`), stray spaces, or unsupported scheme.
- **How to fix:** Enter a complete proxy URL such as `socks5h://127.0.0.1:9050` or `http://proxy.example:8080`, save, and restart the engine.
- **Related settings:** `proxy_url`, `tor_socks5_proxy`.

### `KY-1022` — SOCKS5 / Tor proxy dependency or connection error
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Kyoko could not connect through the configured SOCKS5/Tor proxy, or `PySocks` is missing on Python.
- **Common causes:** Tor daemon is not running on port `9050` (or Tor Browser on `9150`), wrong proxy credentials, or missing `PySocks` package.
- **How to fix:**
  1. Confirm Tor or your SOCKS5 service is running and listening on the configured port.
  2. On Python, install dependencies (`pip install -r requirements.txt`) to ensure `PySocks>=1.7.1` is present.
  3. Verify proxy username/password without committing them to shared logs.
- **Related settings:** `proxy_url`, `tor_socks5_proxy`.

### `KY-1030` — Remote source returned an HTTP error (`4xx`/`5xx`)
- **Platforms:** All.
- **Meaning:** An indexer, RSS feed, or `.torrent` host answered with an HTTP failure status (for example, `403`, `404`, `429`, `500`, `502`, `503`).
- **Common causes:** Site rate limiting, bot protection, expired `.torrent` URL, removed feed, or temporary server outage.
- **How to fix:** Wait and retry for `429`/`5xx` responses; check the URL in a browser for `403`/`404`; switch to another search source if a single indexer is down.

---

## 2xxx — Authentication, pairing, and limits

### `KY-2001` — Unauthorized: missing or invalid RPC auth token
- **Platforms:** Web, Desktop, Browser Extension.
- **Meaning:** An HTTP request reached Kyoko's API without a valid `X-Kyoko-Token` header or `kyoko_session` cookie.
- **Common causes:** Server restarted with a new random session token, stale browser tab, or wrong token pasted into the browser extension.
- **How to fix:**
  1. Reload the web page from the fresh URL printed in the terminal (or run with `--show-token` to view the token).
  2. Re-pair the browser extension in its popup settings.
  3. Pass `--token <value>` if you want a stable token for headless scripting.

### `KY-2002` — Auth temporarily locked out
- **Platforms:** Web, Desktop, Browser Extension.
- **Meaning:** Repeated failed authentication attempts triggered a 60-second cooldown for the client IP (`AUTH_LOCKOUT`).
- **Common causes:** Misconfigured extension/script sending an old token repeatedly.
- **How to fix:** Stop the misconfigured client, wait 60 seconds, update the token, and retry.

### `KY-2003` — Origin / CSRF / Host header validation failed
- **Platforms:** Web, Desktop, Browser Extension.
- **Meaning:** The request's `Origin`, `Host`, or CSRF check did not match localhost, an allowed LAN host, or a valid extension origin.
- **Common causes:** Accessing the UI via a custom reverse proxy hostname, mismatched extension ID when `KYOKO_ALLOWED_EXTENSIONS` is set, or a third-party website attempting a cross-site request.
- **How to fix:**
  1. Access Web UI via `http://127.0.0.1:<port>/` directly.
  2. Check `KYOKO_ALLOWED_EXTENSIONS` if using a custom unpacked extension build.
  3. Keep `strict_origin_guard` enabled in normal use.

### `KY-2004` — Extension ECDH / PoP pairing failed
- **Platforms:** Browser Extension, Web/Desktop server.
- **Meaning:** The `/api/ext_pair` challenge-response handshake failed or expired.
- **Common causes:** Clock skew, expired challenge (more than `64` concurrent challenges), server restart mid-pairing, or hitting the pairing rate limit (`60` per window).
- **How to fix:** Retry pairing from the extension popup after verifying your local Kyoko server is reachable (`/health`).

### `KY-2005` — Extension token scope restricted
- **Platforms:** Browser Extension.
- **Meaning:** A scoped `kye_` extension token attempted an action reserved for the master session token.
- **Common causes:** Calling administrative settings, backup, or wipe endpoints from an extension context.
- **How to fix:** Perform destructive, backup, or global configuration actions inside the main Kyoko Web/Desktop UI rather than through the extension token.

### `KY-2010` — Per-minute search rate limit reached
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Too many searches ran within the last 60 seconds (cap `1,000`/min on Android and configurable via `search_rate_limit` on Web/Desktop).
- **Common causes:** Rapid automated queries or stuck auto-search script.
- **How to fix:** Pause for up to one minute before searching again. Turn off `auto_search_as_you_type` if you type very fast on a flaky connection.

### `KY-2011` — Daily search safety limit reached
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Total search calls crossed the daily safety threshold (`50,000`/day on Android) to prevent runaway loops from hammering indexers.
- **Common causes:** Scripted loop or infinite retry bug.
- **How to fix:** Wait for the UTC day rollover or stop the script triggering repeated queries.

### `KY-2012` — API rate limit reached (HTTP 429)
- **Platforms:** Web, Desktop, Extension.
- **Meaning:** Client exceeded `api_rate_limit` (default `5,000` requests per window).
- **Common causes:** Multiple tabs or external script polling `/api` aggressively.
- **How to fix:** Reduce polling frequency in external scripts and close duplicate tabs.

### `KY-2013` — Active transfer queue limit reached (max 500)
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Queue reached the safety ceiling of `500` active/queued transfers.
- **Common causes:** Adding large batches without clearing completed entries.
- **How to fix:** Use **Clear finished** or remove old completed/failed entries from the Workstation (records remain in Library if already saved).

### `KY-2014` — Batch item count limit exceeded (max 200)
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A single batch add request contained more than `200` magnets, URLs, or `.torrent` files.
- **Common causes:** Pasting a very large text list in one submission.
- **How to fix:** Split the list into chunks of `200` items or fewer.

### `KY-2015` — Payload, URI, or `.torrent` file size safety limit exceeded
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A JSON request, magnet URI, `.torrent` file, or encrypted backup file exceeded the allowed byte cap (for example, `1 MB` for encrypted backup vaults on Android, `32 MB` for Android `.torrent` reads).
- **Common causes:** Picking a non-backup or media file in the backup picker, or uploading a malformed giant `.torrent` file.
- **How to fix:** Confirm you selected the right file (`kyoko-backup.enc.json` or a real `.torrent` file) and check its size.

---

## 3xxx — Validation, storage, paths, and security shield

### `KY-3001` — Empty or missing magnet, URL, or torrent input
- **Platforms:** All.
- **Meaning:** Submission occurred with blank text and no attached `.torrent` file.
- **How to fix:** Paste at least one magnet URI, 40-char info hash, `.torrent` URL, or choose a `.torrent` file before submitting.

### `KY-3002` — Invalid magnet URI or missing info hash
- **Platforms:** All.
- **Meaning:** The pasted string is not a valid `magnet:?xt=urn:btih:...` (or v2 `btmh:1220...`) URI or 40-character hexadecimal hash.
- **Common causes:** Truncated copy/paste, HTML link text instead of the `href`, or typo in base32/hex hash.
- **How to fix:** Copy the full magnet link again and check that no extra text broke the `xt=` parameter.

### `KY-3003` — Invalid or corrupted `.torrent` file
- **Platforms:** All.
- **Meaning:** The file failed bencode parsing or does not start with `d` and end with `e`.
- **Common causes:** Downloaded an HTML error page saved with a `.torrent` extension, partial download, or wrong file type.
- **How to fix:** Re-download the `.torrent` file from the source (check that its size looks reasonable, not a 2 KB error page), or use the magnet link instead.

### `KY-3004` — Invalid setting value, theme, or time/speed format
- **Platforms:** All.
- **Meaning:** A setting failed validation (for example, speed limit syntax other than `0`/`K`/`M`, port out of `1`–`65535`, malformed `HH:MM` schedule time, or unsupported theme/font name).
- **How to fix:** Use integer KB/MB rates (`512K`, `5M`, `0`), 24-hour times (`09:00`, `23:00`), and supported enum values from [docs/GUIDE.md](GUIDE.md).

### `KY-3010` — Low disk space / insufficient free storage
- **Platforms:** All.
- **Meaning:** Free space in `download_dir` is too low for the requested transfer or export copy.
- **How to fix:** Free disk space, skip unneeded files inside multi-file torrents via the **Files** tab, or point `download_dir` to a larger drive.

### `KY-3011` — Maximum storage limit reached
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Stored downloads reached the user-configured `max_storage_limit` ceiling.
- **How to fix:** Remove old downloads or raise/clear `max_storage_limit` (`0` = unlimited) in **Settings → Downloads**.

### `KY-3012` — Daily data transfer quota reached
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Transfer volume for the current day reached `daily_data_limit`.
- **How to fix:** Wait until the next day's reset or adjust `daily_data_limit` (`0` = unlimited).

### `KY-3013` — File or folder not found / moved / deleted
- **Platforms:** All.
- **Meaning:** A downloaded file, upload source, or folder path no longer exists at the recorded location.
- **Common causes:** Moved, renamed, or deleted outside Kyoko; unmounted SD card or external USB drive.
- **How to fix:** Reconnect external storage, move files back, run **Recheck**, or remove the stale record from Library.

### `KY-3014` — Path outside allowed downloads/uploads workspace
- **Platforms:** All.
- **Meaning:** A scan, zip, rename, move, or open action targeted a path outside `download_dir` / allowed roots (or crossed a symlink).
- **Common causes:** Symlink pointing outside downloads, manual path traversal attempt, or changed `download_dir`.
- **How to fix:** Keep target files inside your configured download folder and avoid symlinks pointing outside it.

### `KY-3015` — Rename or filesystem write/permission error
- **Platforms:** All.
- **Meaning:** OS denied write permission, the name contained disallowed characters (`/` or `\`), exceeded 120 characters (Android), or storage is read-only.
- **How to fix:** Remove slashes/control characters from names, check folder ownership/permissions, and on Android verify folder access via SAF or All Files Access.

### `KY-3020` — Malware guard: disguised executable / double extension blocked
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A file uses a deceptive double extension (like `movie.mp4.exe`), Unicode bidi spoofing characters, or binary executable magic bytes that do not match its extension.
- **How to fix:** Treat the torrent as suspicious. Inspect the **Files** tab, delete the transfer and files if unexpected, and avoid running the payload.

### `KY-3021` — Strict shield: executable or installer blocked
- **Platforms:** Web, Desktop, Android.
- **Meaning:** With `security_protection_level` set to `strict`, Kyoko paused/flagged an installer, executable, script, disk image, macro Office doc, or encrypted/risky ZIP archive.
- **How to fix:** If you completely trust the publisher and verified checksums, lower protection to `normal` (or explicitly confirm resume after inspecting the file list). Otherwise delete the transfer.

### `KY-3022` — Security shield: blocked opening unsafe executable file
- **Platforms:** Android.
- **Meaning:** Android refused to launch `ACTION_VIEW` for an executable, script, APK, installer, SVG/HTML, or disguised binary file.
- **How to fix:** This safeguard prevents accidental execution inside Kyoko. Use a file manager only if you have independently verified the file's hash and origin.

### `KY-3023` — Archive / ZIP-bomb or symlink traversal blocked
- **Platforms:** Web, Desktop, Android.
- **Meaning:** A scanned archive or zip target showed unsafe compression ratios, deep nesting (`>32`), or symlink/path-traversal entries.
- **How to fix:** Do not extract the archive indiscriminately. Delete untrusted files or inspect inside an isolated sandbox.

### `KY-3024` — Vault decryption failed
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Decrypting `kyoko-backup.enc.json` failed because the passphrase is wrong, the SHA-512 ciphertext checksum mismatched, the file is truncated/tampered, or KDF parameters are out of allowed bounds.
- **How to fix:**
  1. Re-enter the exact passphrase (check caps lock, spaces, keyboard layout).
  2. Confirm the file is valid JSON and under `1 MB` on Android.
  3. Confirm it was exported by Kyoko (`format: "KYOKO-E2EE-VAULT-1"`).
  4. If corrupted during transfer, re-copy the file from the source device.

---

## 4xxx — Engine, search, RSS, WebRTC, and ZIP

### `KY-4001` — BitTorrent engine initializing or not ready
- **Platforms:** All.
- **Meaning:** An action arrived before `libtorrent`, `aria2c`, or `librqbit` finished starting or restarting after a settings change.
- **How to fix:** Wait a few seconds and retry. Check logs if the engine stays unready (commonly caused by a port conflict or bad `download_dir`).

### `KY-4002` — Transfer handle / job ID not found
- **Platforms:** All.
- **Meaning:** The UI referenced a transfer ID that was already removed or completed/cleared.
- **How to fix:** Refresh the page or pull to update the queue list.

### `KY-4003` — Pause, resume, force-start, or recheck action failed
- **Platforms:** All.
- **Meaning:** The underlying engine rejected the state transition (for example, missing files during recheck or kill switch blocking resume).
- **How to fix:** Inspect the transfer's **General** note and logs; confirm files exist on disk and privacy kill switch conditions are met.

### `KY-4004` — Torrent creation or publishing failed
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Building a `.torrent` manifest or starting initial seeding failed (empty target folder, unreadable file, disk full, or invalid tracker URL).
- **How to fix:** Confirm the selected file/folder is non-empty and readable, tracker URLs use valid `http://`, `https://`, or `udp://` syntax, and free disk space exists for the manifest.

### `KY-4005` — Tracker update or reannounce failed
- **Platforms:** All.
- **Meaning:** Added tracker URLs were invalid, duplicates, or failed to announce.
- **How to fix:** Ensure each tracker line starts with `http://`, `https://`, or `udp://` and is not already attached to the transfer.

### `KY-4006` — ZIP bundle creation failed
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Creating a temporary ZIP archive failed due to disk space, missing files, or write permissions.
- **How to fix:** Free space in your state/temp directory, confirm the target files exist, and try selecting fewer files or `zip_compression_level: "store"`.

### `KY-4007` — Too many files selected for ZIP (max 10,000)
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Selected paths expand to more than `10,000` files, exceeding the safety cap.
- **How to fix:** Select individual subfolders and export them in smaller bundles, or open/copy the folder directly on disk.

### `KY-4008` — WebRTC / WebTorrent browser engine error
- **Platforms:** Web, Browser Extension.
- **Meaning:** Optional WebTorrent bridge encountered a browser/WebRTC error.
- **How to fix:** Confirm WebRTC is not blocked by browser privacy extensions, or leave `webtorrent_enabled: false` and use the primary `libtorrent` / `aria2c` backend.

### `KY-4009` — Custom search source or RSS feed error
- **Platforms:** All.
- **Meaning:** A custom search URL or RSS feed returned unreadable XML/JSON/HTML or an invalid regex filter.
- **How to fix:** Verify the URL returns RSS/Atom XML, JSON API results, or HTML magnet links, and test any regex filter syntax.

### `KY-4010` — No installed app can open this file (Android)
- **Platforms:** Android.
- **Meaning:** No installed app registered an `ACTION_VIEW` handler for that file's MIME type.
- **How to fix:** Install a compatible viewer/player (for example, VLC for `.mkv` videos) or use **Share** / save the file to Downloads.

---

## 5xxx — Updater, integrity, and power

### `KY-5001` — Update refused: untrusted update URL
- **Platforms:** Web, Desktop, Android.
- **Meaning:** Update metadata contained a download URL outside the trusted GitHub release origins.
- **How to fix:** Do not download from untrusted mirrors. Fetch releases directly from `https://github.com/ixmuted/kyoko/releases/latest`.

### `KY-5002` — Update refused: missing SHA-256 checksum
- **Platforms:** Web, Desktop.
- **Meaning:** The update manifest lacked the required SHA-256 digest needed to verify the archive before applying it.
- **How to fix:** Retry after a few minutes or update manually from GitHub Releases or `git pull --ff-only`.

### `KY-5003` — Update refused: SHA-256 checksum verification failed
- **Platforms:** Web, Desktop.
- **Meaning:** Downloaded update bytes did not match the expected SHA-256 checksum (corruption, partial download, or tampering).
- **How to fix:** Abort, check network stability, and retry once. If it repeats, inspect the release assets on GitHub and do not bypass verification.

### `KY-5004` — Overlay integrity verification failed (`overlay_manifest.json`)
- **Platforms:** Web, Desktop.
- **Meaning:** One or more files inside the downloaded update overlay failed manifest verification.
- **How to fix:** Re-run the update or reinstall from `Kyoko-Web-Terminal.zip` / `git pull --ff-only`.

### `KY-5005` — In-app updates disabled on current platform
- **Platforms:** Google Colab (and managed installs).
- **Meaning:** Self-updating is disabled because the runtime manages files ephemerally (such as a Colab notebook VM).
- **How to fix:** Re-run the `!git clone` / install cell in a fresh notebook session to get the latest version.

### `KY-5006` — Battery pause threshold active
- **Platforms:** Android (and battery-aware setups).
- **Meaning:** Device is unplugged and battery percentage is at or below `min_battery_percent`, so Kyoko paused active transfers automatically.
- **How to fix:** Plug in a charger, wait until battery rises above the threshold, or lower/disable `min_battery_percent` (`0` = disabled) in **Settings → Network & Power**.

---

## 9xxx — General fallback

### `KY-9000` — General / unclassified error
- **Platforms:** All.
- **Meaning:** An unexpected error occurred that did not map to a more specific `KY-xxxx` code.
- **How to fix:**
  1. Check the accompanying sanitized message and **View logs**.
  2. Restart Kyoko and try reproducing the step once.
  3. If it persists, open a GitHub issue with the version (`v1.4.0`), platform, steps to reproduce, and redacted log excerpt.

---

## Escalation checklist

When opening a bug report at `https://github.com/ixmuted/kyoko/issues`, include:

1. **Kyoko version** (`v1.4.0`) and **platform** (Web, Windows, Linux, Android version, or Extension browser/version).
2. **Exact `KY-xxxx` code** and sanitized message shown in the UI.
3. **Engine backend** (`libtorrent`, `aria2c`, or Android `librqbit`).
4. **Minimal reproduction steps** (for example: "Export backup on Android, import on Web with `bookmarks`").
5. **Relevant redacted logs** — never paste unredacted proxy credentials, passphrases, API tokens, or personal paths.

---

## Symptom-to-code diagnostic matrix

Use this table when you know what went wrong on screen and want to jump straight to the matching error codes:

| What you see | Likely codes | First check |
| --- | --- | --- |
| Search returns an error immediately | `KY-1001`, `KY-1002`, `KY-1003`, `KY-1030`, `KY-2010`, `KY-2011` | Check connectivity, retry after 60s if rate-limited, or switch search source to `all` |
| Custom indexer rejected on add/search | `KY-1010`, `KY-1011`, `KY-1012`, `KY-1013`, `KY-1014`, `KY-1015`, `KY-1016`, `KY-4009` | Confirm `http://`/`https://` URL, check SSRF LAN/loopback opt-ins, never point to Kyoko's own port |
| Transfers refuse to start or stay paused | `KY-1020`, `KY-3010`, `KY-3011`, `KY-3012`, `KY-3020`, `KY-3021`, `KY-4001`, `KY-5006` | Inspect the transfer card note for kill switch, battery pause, disk space, or Malware Guard |
| Browser extension cannot reach Kyoko | `KY-1004`, `KY-2001`, `KY-2002`, `KY-2003`, `KY-2004`, `KY-2005` | Verify local daemon is running on the configured port, wait 60s if locked out, and re-pair |
| Backup vault will not restore | `KY-2015`, `KY-3024` | Verify passphrase, check file size (`<= 1 MB` on Android), and confirm valid `KYOKO-E2EE-VAULT-1` JSON |
| Magnet or `.torrent` will not add | `KY-2013`, `KY-2014`, `KY-2015`, `KY-3001`, `KY-3002`, `KY-3003` | Check URI format, batch count (`<= 200`), queue cap (`<= 500`), and `.torrent` file integrity |
| Cannot open, rename, or ZIP files | `KY-3013`, `KY-3014`, `KY-3015`, `KY-3022`, `KY-3023`, `KY-4006`, `KY-4007`, `KY-4010` | Confirm files are inside `download_dir`, not symlinks, not blocked executables, and `<= 10,000` files |
| Update check or install blocked | `KY-5001`, `KY-5002`, `KY-5003`, `KY-5004`, `KY-5005` | Download directly from GitHub Releases or update via `git pull --ff-only` |
| Torrent creation fails on Upload tab | `KY-3010`, `KY-3013`, `KY-3014`, `KY-3015`, `KY-4004` | Verify source folder is readable and non-empty, disk has space, and tracker URLs are valid |

---

## Multi-step recovery playbooks

### Playbook A: Recovering from `KY-1020` (proxy kill switch)

1. Confirm whether you intended to use a proxy or Tor:
   - **If yes:**
     1. Start your proxy/Tor client (for Tor daemon: verify port `9050` is listening; for Tor Browser: port `9150`).
     2. Open **Settings → Privacy & Security** (Advanced mode).
     3. Set `tor_socks5_proxy` to `socks5h://127.0.0.1:9050` (or set `proxy_url` to your provider's SOCKS5/HTTP endpoint).
     4. Wait for engine restart, then resume paused transfers.
   - **If you use a system-wide VPN instead of a proxy URL:**
     1. Check your active interface name (`ip addr` on Linux, `ifconfig` on macOS, `Get-NetAdapter` on Windows PowerShell).
     2. Set `net_interface` only if you want strict interface binding.
     3. Leave `privacy_kill_switch` off if you rely on your VPN client's own kill switch instead.

### Playbook B: Fixing `KY-2001` / `KY-2002` / `KY-2004` (extension pairing)

1. Check if the local server responds:
   ```bash
   curl -s http://127.0.0.1:6888/health
   ```
2. If you triggered a 60-second lockout (`KY-2002`), pause the extension and wait a full minute before retrying.
3. Confirm the port in the extension popup matches the port printed by `main.py`.
4. If you restarted `main.py` without `--token`, re-pair the extension so it receives a fresh `kye_` token.
5. Check `KYOKO_ALLOWED_EXTENSIONS` if you previously set an allowlist environment variable; confirm your extension ID matches exactly (`chrome://extensions` or `about:debugging`).

### Playbook C: Fixing `KY-3024` (encrypted backup restore failure)

1. Confirm the file is actually a Kyoko encrypted vault (not a plain `kyoko-settings.json` export):
   ```bash
   jq '{format, algorithm, kdf, kdf_iterations, kdf_memory_kib, kdf_parallelism}' kyoko-backup.enc.json
   ```
   Expected `format`: `"KYOKO-E2EE-VAULT-1"`.
2. Check file size:
   ```bash
   wc -c kyoko-backup.enc.json
   ```
   Android enforces a strict `1,048,576`-byte (1 MB) limit.
3. Verify the file was not corrupted when copied (compare `sha256sum` on source and destination devices).
4. Re-enter the passphrase carefully (watch for Android auto-capitalization or trailing spaces added by paste).
5. On Android, note that you do not need to re-pick the file after a wrong passphrase — fix the passphrase and tap **Restore** again.

### Playbook D: Fixing `KY-1010` / `KY-1011` / `KY-1014` (self-hosted indexer)

1. Confirm the self-hosted service (for example, Jackett or Prowlarr) is running on its own port (not Kyoko's `6888` port).
2. Enable `allow_lan_indexers` (for `192.168.x.x`, `10.x.x.x`, `172.16.x.x`) or `allow_loopback_indexers` (for `127.0.0.1` / `localhost`).
3. If the service redirects HTTP → HTTPS or adds a trailing slash redirecting to a different hostname, enter the final canonical URL directly to avoid `KY-1014`.
4. Test the URL with `curl -I "<url>"` to confirm it returns HTTP `200` with XML/JSON/HTML rather than a login redirect.

### Playbook E: Fixing `KY-3020` / `KY-3021` / `KY-3022` (Malware Guard alerts)

1. Open the transfer's **Files** tab before resuming or opening anything.
2. Look for:
   - Double extensions (`Document.pdf.exe`, `Movie.mp4.scr`).
   - Unexpected script/executable files (`.bat`, `.ps1`, `.vbs`, `.hta`, `.lnk`, `.apk`, `.sh`).
   - Mismatched file headers (`MZ`, `ELF`, `dex\n`, or ZIP headers disguised as media).
   - Bidirectional Unicode control characters reversing filenames.
3. If unexpected, remove the transfer and select **Delete files**.
4. If the file is a legitimate software installer you intended to download, compare its SHA-512 hash against the publisher's official checksum page (or use Android's optional VirusTotal hash check).

### Playbook F: Fixing `KY-3013` / `KY-3015` (missing files or write permission errors)

- **Linux / macOS:** Verify ownership and free space:
  ```bash
  df -h ~/Downloads/KYOKO
  ls -ld ~/Downloads/KYOKO
  ```
- **Windows:** Check if Windows Defender Controlled Folder Access blocked writing to `Downloads`, or if an external drive changed drive letters.
- **Android:**
  1. Re-select your download folder inside **Settings → Downloads & Queue**.
  2. Confirm the SD card / USB storage is still mounted.
  3. On Android 11+, grant **All files access** if you selected a shared folder directly rather than app-private storage.
  4. Remember that SAF encrypted backups never need **All files access** or storage permissions.

### Playbook G: Fixing `KY-4001` / `KY-4003` (engine startup or port conflict)

1. Check if another process already holds BitTorrent port `6881` or HTTP port `6888`:
   - Linux: `ss -tulnp | grep -E '6881|6888'`
   - macOS: `lsof -i :6881 -i :6888`
   - Windows PowerShell: `Get-NetTCPConnection -LocalPort 6881,6888 -ErrorAction SilentlyContinue`
2. Stop duplicate Kyoko instances (`pkill -f "main.py"` on Linux/macOS) or pick another port (`--port 6890` / change `bt_port`).
3. Confirm `download_dir` exists and is writable.
4. Check recent log entries in **View logs** for the exact underlying engine message.

### Playbook H: Fixing `KY-5001` / `KY-5002` / `KY-5003` / `KY-5004` (update verification)

1. Do not disable checksum validation or download binaries from unofficial mirrors.
2. Verify the release directly at `https://github.com/ixmuted/kyoko/releases/latest`.
3. For Git checkouts, update cleanly with `git pull --ff-only`.
4. For Android, install the verified `Kyoko.apk` from GitHub Releases (note that sideload builds and debug builds use different signatures — do not install `Kyoko.Debug.apk` over `Kyoko.apk`).

---

## HTTP status code mapping (Web/Desktop API)

When interacting with the local HTTP API directly, HTTP statuses map alongside `KY-xxxx` codes:

| HTTP status | Typical meaning | Common `KY-xxxx` codes |
| --- | --- | --- |
| `200 OK` | Request processed (check JSON `"ok": true/false` for action-level outcomes) | — |
| `400 Bad Request` | Malformed JSON, missing input, invalid path, or batch count exceeded | `KY-2014`, `KY-2015`, `KY-3001`–`KY-3004`, `KY-3014` |
| `401 Unauthorized` | Missing or invalid bearer token / cookie | `KY-2001` |
| `403 Forbidden` | Origin/CSRF mismatch, restricted extension token scope, or SSRF block | `KY-1010`–`KY-1016`, `KY-2003`, `KY-2005` |
| `404 Not Found` | Unknown route, missing job ID, or missing file | `KY-3013`, `KY-4002` |
| `413 Payload Too Large` | Request body or `.torrent` upload exceeded size ceiling | `KY-2015` |
| `429 Too Many Requests` | Auth lockout or API/search rate limit hit | `KY-2002`, `KY-2010`, `KY-2011`, `KY-2012` |
| `500 Internal Server Error` | Unhandled server error or filesystem/engine failure | `KY-3015`, `KY-4001`, `KY-4003`, `KY-9000` |

---

## Android-specific error behavior

- **Foreground service stopped by OEM battery killer:** May surface as delayed restarts or missed completion alerts rather than a `KY-xxxx` code. Disable aggressive battery optimization for Kyoko in Android Settings.
- **No file manager / SAF handler:** When `CreateDocument` or `OpenDocument` cannot launch on a stripped-down ROM, Kyoko catches the activity exception, clears any temporary vault data from memory, and displays a sanitized error toast.
- **Corrupted `settings.json` on startup:** Android preserves the unreadable file as `settings.json.corrupt.<timestamp>` inside internal state before loading safe defaults.
- **Blocked executable open (`KY-3022`):** Triggered before Android even opens the chooser dialog for dangerous extensions, bidi-spoofed names, or disguised binary magic bytes.
- **No viewer app (`KY-4010`):** Triggered when `ACTION_VIEW` has no matching app; install a player such as VLC or mpv or export/share the file.

---

## Where error handling lives in source code

| Layer | Files |
| --- | --- |
| Error code formatting (Android) | `android/app/src/main/java/com/kyoko/app/util/Formatters.kt` (`friendlyError`), tested by `FriendlyErrorTest.kt` |
| SSRF validation | `app/core/security_net.py`, `android/rust/src/security/ssrf.rs` |
| Vault encryption & parsing | `app/core/security.py`, `android/rust/src/security/vault.rs`, `android/rust/src/security/vault_compat.rs` |
| Malware & archive scanning | `app/core/security.py`, `android/rust/src/security/scanner.rs`, `android/rust/src/security/zip_bundle.rs` |
| Local API auth, CORS, rate limits | `app/server/http.py`, `app/server/middleware.py`, `app/server/routes.py` |
| Transfer queue & limits | `app/engine/dispatch.py`, `app/engine/manager_common.py`, `android/rust/src/uniffi_api.rs` |
| Updater verification | `app/core/updater.py`, `app/core/updater_apply.py`, `android/app/src/main/java/com/kyoko/app/util/UpdateChecker.kt` |
| Log hygiene & redaction | `app/core/security.py`, `android/rust/src/security/log_hygiene.rs`, `android/app/src/main/java/com/kyoko/app/util/LogHygiene.kt` |

---

## Safe issue reporting template

Copy and fill this out when opening an issue on GitHub (remove any personal names, local paths, or secrets):

```text
Version: Kyoko v1.4.0
Platform: (Web / Windows / Linux / ChromeOS Flex / Colab / Android <version> / Extension <browser>)
Backend: (libtorrent / aria2c / librqbit)
Error code: KY-xxxx
Action performed: (e.g., Restoring cross-platform vault from Android to Web)
Expected behavior:
Actual behavior:
Redacted log snippet:
```

---

## Frequently asked error questions

**Why do I see `KY-1020` right after turning on Anonymous mode?**
Because `privacy_kill_switch` is also enabled and no proxy URL (`proxy_url` or `tor_socks5_proxy`) is configured yet. Add a `socks5h://` proxy or disable `privacy_kill_switch` if using a system VPN instead.

**Why did my search trigger `KY-1030` on one source while other sources work?**
Public torrent indexers occasionally rate-limit shared IPs, sit behind bot checks, or go down temporarily. Keep the search source filter set to `all` so Kyoko merges results from remaining healthy indexers.

**Why does `KY-3024` say wrong passphrase or tampered vault when I am sure my file is fine?**
AES-256-GCM cannot distinguish between a wrong passphrase and a single flipped bit in the ciphertext — both fail authenticated decryption intentionally so corrupted data is never silently imported. Double-check the passphrase and confirm the file was not altered or truncated.

**Why did `KY-2001` happen after my PC rebooted?**
Without `--token`, Kyoko generates a fresh session token on launch (or reloads `auth_token` if persisted). Refresh the browser tab from the terminal URL or re-pair the extension.

**Why does `KY-3014` trigger on a symlink I put inside my Downloads folder?**
Kyoko rejects symlinks during scanning, zipping, and file actions so a torrent or archive cannot escape your download directory and read sensitive files such as `~/.kyoko` or `/etc/`.

**Why did `KY-5005` appear on Google Colab?**
Colab notebooks run in ephemeral cloud VMs where in-app binary/ZIP self-updates do not persist cleanly. Re-run the install cell to update to the latest commit.

**Can I force Kyoko to skip `KY-3020` / `KY-3021` malware flags?**
You can switch `security_protection_level` to `off` (after confirming the warning dialog) or explicitly confirm resuming a flagged transfer, though you should verify file hashes independently before running any executable downloaded from public swarms.

---

## Backend-specific error differences (`libtorrent` vs `aria2c` vs `librqbit`)

Because Kyoko supports three underlying BitTorrent engines, the same user problem can surface slightly differently depending on which backend is active:

| Problem | `libtorrent` (Web/Desktop primary) | `aria2c` (Web/Desktop fallback) | `librqbit` (Android) |
| --- | --- | --- | --- |
| Metadata stuck on magnet link | Waits up to `bt_metadata_timeout` (`90s`); check DHT/trackers | Logs timeout in `aria2.log`; relies on trackers/DHT flags | Resolves via trackers + DHT; check kill switch & `KY-1020` |
| Missing files on disk | Reports error / rechecks when triggered | May restart downloading or error in `aria2.log` | `auto_recheck_missing` scans every ~6s and triggers recheck |
| Port `6881` already in use | Fails bind or picks fallback interface port | `aria2c` exits or logs bind conflict | Engine restart fails and surfaces error toast (`KY-4001`) |
| Proxy misconfiguration | Rejects or stalls announces (`KY-1021`/`KY-1022`) | Limited SOCKS support compared with `libtorrent` | Coerced to `socks5h://` in privacy mode; pauses under kill switch |
| Single-file torrent rename | Updates display name in Kyoko metadata | Updates display name in queue/history | Preserves filename on disk for seeding; updates display name |
| Malware detection | Extension + magic-byte scan via Python | Extension + magic-byte scan via Python | Rust `scanner.rs` + Android `isBlockedExecutable` hard open block |

---

## Quick diagnostic command checklist

Run these one-liners when triaging errors from a terminal (Linux/macOS/ChromeOS Flex):

```bash
# 1. Check whether Kyoko's HTTP API is responding
curl -sS -w '\nHTTP %{http_code}\n' http://127.0.0.1:6888/health

# 2. Confirm listening ports (6888 = Web UI/API, 6881 = BitTorrent)
ss -tulnp | grep -E '6881|6888'

# 3. Check available disk space in downloads and state directories
df -h ~/Downloads/KYOKO ~/.kyoko

# 4. Inspect encrypted vault header without decrypting (no passphrase needed)
jq 'del(.ciphertext_b64)' kyoko-backup.enc.json

# 5. Check encrypted vault byte size against Android's 1 MB limit
wc -c kyoko-backup.enc.json

# 6. Verify state JSON files are valid encrypted envelopes
for f in ~/.kyoko/settings.json ~/.kyoko/data/history.json ~/.kyoko/data/uploads.json; do
  echo "=== $f ==="
  head -n 6 "$f" 2>/dev/null || echo "(not created yet)"
done

# 7. Check Python & libtorrent versions
python3 --version
python3 -c "import libtorrent; print('libtorrent', libtorrent.__version__)"

# 8. Check fallback aria2c binary
command -v aria2c && aria2c --version | head -n 1

# 9. View recent redacted security audit events
tail -n 30 ~/.kyoko/security/logs/security.log 2>/dev/null || echo "(no security log yet)"

# 10. Test whether Tor SOCKS5 daemon is listening locally
ss -tln | grep -E ':9050|:9150' || echo "(no local Tor SOCKS5 port listening)"
```

On Windows PowerShell:

```powershell
# Health check
Invoke-RestMethod http://127.0.0.1:6888/health

# Check listening ports
Get-NetTCPConnection -LocalPort 6881,6888 -ErrorAction SilentlyContinue

# Check vault header & size
(Get-Item .\kyoko-backup.enc.json).Length
Get-Content .\kyoko-backup.enc.json | ConvertFrom-Json | Select-Object format,algorithm,kdf,kdf_iterations,kdf_memory_kib,kdf_parallelism

# Check disk space
Get-PSDrive -PSProvider FileSystem
```

---

## Error codes by subsystem summary

| Subsystem | Range / Codes | Documentation cross-link |
| --- | --- | --- |
| Offline / DNS / Timeout / Remote HTTP | `KY-1001`–`KY-1004`, `KY-1030` | [SETUP.md §9 Troubleshooting](SETUP.md#9-troubleshooting) |
| SSRF / Local indexer access | `KY-1010`–`KY-1016` | [PRIVACY.md — SSRF protection rules](PRIVACY.md#ssrf-protection-rules) |
| Proxy / Tor / Kill switch | `KY-1020`–`KY-1022` | [PRIVACY.md — Network privacy controls](PRIVACY.md#network-privacy-controls) |
| API auth / Pairing / Rate & queue caps | `KY-2001`–`KY-2015` | [PRIVACY.md — Local HTTP API](PRIVACY.md#local-http-api-authentication-and-hardening) |
| Input / Storage / Permissions | `KY-3001`–`KY-3015` | [GUIDE.md — Downloads and queue](GUIDE.md#downloads-and-queue) |
| Malware Guard / Archive safety | `KY-3020`–`KY-3023` | [PRIVACY.md — Malware guard](PRIVACY.md#malware-guard-magic-byte-scanning-and-file-safety) |
| Vault decryption | `KY-3024` | [PRIVACY.md — E2EE backup vaults](PRIVACY.md#end-to-end-encrypted-backup-vaults) |
| Engine / Tracker / ZIP / RSS / Intents | `KY-4001`–`KY-4010` | [GUIDE.md — Transfer inspector](GUIDE.md#transfer-inspector) |
| Updater / Checksums / Colab / Battery | `KY-5001`–`KY-5006` | [GUIDE.md — Software updates](GUIDE.md#software-updates) |
| Fallback | `KY-9000` | Escalation checklist above |

---

## Interpreting common UI error wordings

Sometimes the UI appends a human-readable detail after the `KY-xxxx` code. Here is how to read the most common phrases:

- **"Backup file exceeds the 1 MB size limit" (`KY-2015`):** On Android, the SAF reader stopped reading at `1,048,576` bytes to prevent out-of-memory errors. Check you picked `kyoko-backup.enc.json` and not an exported plain folder or `.torrent`.
- **"Selected backup file is empty" (`KY-3001`/`KY-3024`):** The file contained only whitespace or 0 bytes (often caused by an interrupted cloud download or zero-byte save).
- **"Decryption failed: vault checksum mismatch" (`KY-3024`):** The SHA-512 digest recorded in the vault header does not match `ciphertext_b64`. The file was edited, truncated, or corrupted in transit.
- **"Decryption failed: wrong passphrase or tampered vault" (`KY-3024`):** AES-256-GCM tag verification failed. Check the passphrase first; if certain it is right, test with a fresh copy of the vault file.
- **"Invalid E2EE vault Argon2id parameters" / "Invalid E2EE vault KDF iteration count" (`KY-3024`):** The vault header specifies KDF parameters outside Kyoko's DoS-protection bounds (`16 MiB–256 MiB`, `t=2–10`, `p=1–8` for Argon2id; `100k–500k` for PBKDF2).
- **"Transfer path is outside the allowed download directory" (`KY-3014`):** Security scan or ZIP export rejected a path outside `download_dir` or pointing through a symlink.
- **"Too many paths selected for zip (max 10,000)" (`KY-4007`):** Split the selection into smaller folders before zipping.
- **"Search rate limit reached. Wait a moment and try again." (`KY-2010`):** Wait up to 60 seconds before running more searches.
- **"Battery at X% (<= Y%) — pausing active transfers." (`KY-5006`):** Plug in a charger or adjust **Low battery pause threshold** (`min_battery_percent`).

---

## Exact JSON error causes by source module

Every validation check inside Kyoko produces a direct message. This table maps exact rejection messages to the component that raised them:

| Exact error message | Source file | What triggered it | Fix |
| --- | --- | --- | --- |
| `Passphrase must be at least 12 characters.` | `vault.rs`, `security.py` | Attempted to export an encrypted vault with a short passphrase | Choose a passphrase with 12 or more characters |
| `Vault file exceeds maximum allowed size.` | `vault.rs` | Input vault JSON exceeded `1,048,576` bytes (1 MB) | Use a normal Kyoko backup file (`kyoko-backup.enc.json`) |
| `Invalid E2EE vault file.` | `vault.rs` | File could not be parsed as the `E2eeVault` JSON structure | Verify the file is complete JSON exported by Kyoko |
| `Unsupported E2EE vault format.` | `vault.rs`, `security.py` | `format` field is not `"KYOKO-E2EE-VAULT-1"` | Export a fresh vault from Kyoko |
| `Invalid E2EE vault object.` | `vault.rs`, `security.py` | `ciphertext_b64` missing or empty | Re-export or re-copy the backup file |
| `Corrupted vault salt.` / `Invalid vault salt length.` | `vault.rs`, `security.py` | `salt_b64` is not valid base64 or does not decode to 16 bytes | File is corrupted; restore from an intact copy |
| `Corrupted vault nonce.` / `Invalid nonce length.` | `vault.rs`, `security.py` | `nonce_b64` is not valid base64 or does not decode to 12 bytes | File is corrupted; restore from an intact copy |
| `Corrupted ciphertext.` | `vault.rs`, `security.py` | `ciphertext_b64` is not valid base64 | File is corrupted or truncated |
| `Decryption failed: vault checksum mismatch.` | `vault.rs` | Computed SHA-512 of ciphertext differs from header `sha512` | File was altered or truncated in transit |
| `Invalid E2EE vault Argon2id parameters.` | `vault.rs`, `security.py` | Memory/time/parallelism outside allowed DoS bounds | Reject untrusted file; re-export from Kyoko |
| `Invalid E2EE vault KDF iteration count.` | `vault.rs`, `security.py` | PBKDF2 iterations outside `100,000`–`500,000` | Reject untrusted file; re-export from Kyoko |
| `Unsupported E2EE vault algorithm.` | `vault.rs`, `security.py` | `algorithm` is not Argon2id or PBKDF2-SHA512 | Upgrade Kyoko or verify the vault came from Kyoko |
| `Decryption failed: wrong passphrase or tampered vault.` | `vault.rs`, `security.py` | AES-256-GCM authentication tag verification failed | Check passphrase spelling first; verify file integrity |
| `Vault payload is not valid UTF-8 JSON.` | `vault.rs` | Decrypted bytes are not valid UTF-8 | File was corrupted or created by an incompatible tool |
| `Invalid history in backup bundle: expected array.` | `vault.rs` | Top-level `history` key exists but is neither `null` nor an array | Re-export backup cleanly |
| `Invalid uploads in backup bundle: expected array.` | `vault.rs` | Top-level `uploads` key exists but is neither `null` nor an array | Re-export backup cleanly |
| `Invalid history entry in backup bundle: expected object.` | `vault_compat.rs` | An element inside `history` is not a JSON object | Clean or re-export the vault from Kyoko |
| `Invalid upload record in backup bundle: expected object.` | `vault_compat.rs` | An element inside `uploads` is not a JSON object | Clean or re-export the vault from Kyoko |
| `Backup file exceeds the 1 MB size limit.` | `SettingsSecurityDanger.kt` | Android SAF reader hit `1,048,576` bytes before EOF | Pick the genuine `kyoko-backup.enc.json` file |
| `Selected backup file is empty.` | `SettingsSecurityDanger.kt` | Picked file had 0 bytes or whitespace only | Re-download or re-copy the backup file |
| `Could not open destination file.` | `SettingsSecurityDanger.kt` | Android `openOutputStream(uri, "wt")` returned `null` | Pick another writable folder in the system file picker |
| `Could not open selected backup file.` | `SettingsSecurityDanger.kt` | Android `openInputStream(uri)` returned `null` | Copy the file locally and retry picking it |
| `Search rate limit reached. Wait a moment and try again.` | `uniffi_helpers.rs` | Exceeded 1,000 searches in the rolling 60-second window | Wait up to one minute before searching again |
| `Daily search safety limit reached.` | `uniffi_helpers.rs` | Exceeded 50,000 searches in the current UTC day | Stop automated loops and wait for UTC rollover |
| `Name cannot be empty.` / `Name must be 120 characters or fewer.` / `Name cannot contain slashes.` | `uniffi_api.rs` | Invalid rename string submitted on Android | Enter a short plain display name without `/` or `\` |
| `Missing magnet link or infohash.` | `uniffi_api.rs` | Bookmark request lacked both `magnet` and `info_hash` | Bookmark from a valid search result |

---

## Safe retry vs. stop-and-check guide

| Category | Safe to retry immediately? | Notes |
| --- | --- | --- |
| `KY-1001`, `KY-1002`, `KY-1003` | Yes, after checking network | Often transient connectivity, DNS, or indexer slowness |
| `KY-1030` (`429`, `502`, `503`) | Yes, after short pause | Back off before retrying rate-limited public indexers |
| `KY-2002` | Wait 60 seconds first | Retrying early extends frustration until lockout clears |
| `KY-2010`, `KY-2012` | Wait 60 seconds first | Reduce polling or search frequency |
| `KY-1010`–`KY-1016` | **No** (fix URL first) | Inspect whether the URL is trusted before toggling LAN/loopback opt-ins |
| `KY-1020` | **No** (fix proxy/VPN first) | Keep kill switch active until your proxy or VPN is confirmed up |
| `KY-3020`–`KY-3023` | **No** (inspect files first) | Malware Guard flagged an executable, spoofing, or unsafe archive |
| `KY-3024` | Only to re-type passphrase | Do not overwrite valid backups or bypass integrity verification |
| `KY-5001`–`KY-5004` | **No** (check official release) | Never bypass checksum or origin checks for software updates |

---

## Example API error JSON responses

When calling the Web/Desktop HTTP API directly (`POST /api`), failures return `"ok": false` alongside a human-readable message:

```json
{
  "ok": false,
  "error": "Unauthorized: missing or invalid RPC auth token"
}
```

When decrypting a vault fails on Web/Desktop:

```json
{
  "ok": false,
  "error": "Decryption failed: wrong passphrase or tampered vault."
}
```

When importing an oversized or malformed batch upload:

```json
{
  "ok": false,
  "error": "Batch exceeds 200 files limit."
}
```

When Android returns a `TextResult` from `export_e2ee_backup` with a short passphrase:

```json
{
  "ok": false,
  "text": "",
  "error": "Passphrase must be at least 12 characters."
}
```

---

## Built-in search indexer error patterns

| HTTP / error pattern | Typical cause on public indexers | Recommended action |
| --- | --- | --- |
| `403 Forbidden` | Bot challenge, region block, or blocked user-agent | Switch source to `all` or try another mirror |
| `429 Too Many Requests` | Too many queries from your IP or VPN exit node | Wait a minute, narrow query, or switch VPN server |
| `500` / `502` / `503` / `504` | Temporary indexer backend outage | Retry later; Kyoko's circuit breaker skips slow hosts on Android |
| Timeout (`KY-1002`) | Tor exit latency or filtered ISP route | Use `doh_enabled` or increase `connect_timeout` |
| Empty `0` results (no error) | Overly specific query or niche release | Shorten keywords or click **Look for it** to search the web |

---

## Quick code lookup by platform

| Platform | Where error codes appear | Primary log location |
| --- | --- | --- |
| **Web workstation** | Red toast banner + modal dialog text | `STATE_DIR/security/logs/security.log`, `STATE_DIR/logs/aria2.log`, **Settings → View logs** |
| **Windows desktop** | Same Web UI inside WebView2 window | `%LOCALAPPDATA%\KYOKO\security\logs\security.log` |
| **Linux desktop** | Same Web UI inside WebKitGTK window | `~/.kyoko/security/logs/security.log` |
| **Browser extension** | Popup status banner | Extension service worker console (`chrome://extensions` → Inspect views) |
| **Android** | Toast banner + inline dialog text (red `statusDanger` text) | **Settings → Security & Backups → View logs** (plus redacted `logcat` tag `KyokoRust`) |
| **Terminal TUI / CLI** | Printed stderr/log line in Rich console | `STATE_DIR/logs/aria2.log` |

---

## Verifying error recovery after a fix

1. **After fixing `KY-1020` / `KY-1021` / `KY-1022`:** Resume one paused transfer and verify peers connect in the **Peers** tab.
2. **After fixing `KY-2001` / `KY-2004`:** Send a test `magnet:` link from the extension and confirm it appears in the Workstation queue.
3. **After fixing `KY-3013` / `KY-3015`:** Run **Recheck** on the affected transfer and confirm piece progress verifies cleanly.
4. **After fixing `KY-3024`:** Confirm settings, **Library → Bookmarks**, history, and uploads all populated as expected.
5. **After fixing `KY-5001`–`KY-5004`:** Confirm the installed version under **Settings → About** shows the target release tag (`v1.4.0`).

---

## Notes on custom error messages from third-party feeds

- Invalid XML returned by an RSS feed (for example, an HTML login page instead of RSS XML) triggers `KY-4009`. Check the feed URL directly in a browser first.
- A custom indexer that returns `200 OK` with zero matching magnet links does not raise an error; it simply contributes `0` results to the merged search list.
- When `privacy_mask_ip` is enabled, peer/tracker IP addresses inside error details are masked before display.

---

## Summary of hard limits referenced by error codes

| Limit | Value | Related code |
| --- | --- | --- |
| Active/queued transfers | `500` | `KY-2013` |
| Batch add items | `200` | `KY-2014` |
| Encrypted vault file size (Android) | `1,048,576` bytes (1 MB) | `KY-2015` |
| Android `.torrent` file read size | `33,554,432` bytes (32 MB) | `KY-2015` |
| ZIP bundle file count | `10,000` files | `KY-4007` |
| Search rate limit (Android) | `1,000` / min, `50,000` / day | `KY-2010`, `KY-2011` |
| Auth failure lockout | `60` seconds | `KY-2002` |
| Extension pairing challenges / tokens | `64` challenges, `32` `kye_` tokens, `60` req / window | `KY-2004` |
| Backup history cap | `500` entries (incl. bookmarks) | — |
| Web upload backup import cap | `300` entries | — |
| Android upload backup cap | `500` entries | — |
| Android rename length | `120` chars, no `/` or `\` | `KY-3015` |
| Max archive scan depth | `32` | `KY-3023` |

---

## Pre-report quick verification

Before filing a bug report for any `KY-xxxx` code, walk through these five checks:

1. **Reproduce on the latest release (`v1.4.0`):** Confirm you are not running a cached older binary or stale browser tab.
2. **Check `kyoko` status:** Confirm `/health` returns OK (Web/Desktop) or Android notifications are active.
3. **Rule out temporary outages:** For `KY-1002`/`KY-1003`/`KY-1030`, verify the remote host is reachable in a normal browser.
4. **Check disk and permissions:** For `KY-3010`–`KY-3015`, confirm free space and folder ownership.
5. **Test with defaults if unsure:** For custom proxies, LAN access, or custom indexers, temporarily confirm whether the issue disappears with the standard configuration — and never disable checksum/vault/SSRF protections permanently.

---

## Error code ranges reserved for future use

| Range | Purpose |
| --- | --- |
| `KY-1040`–`KY-1999` | Future network, transport, and proxy diagnostics |
| `KY-2020`–`KY-2999` | Future authentication, scoping, and rate-limiting diagnostics |
| `KY-3030`–`KY-3999` | Future validation, storage, scanner, and vault diagnostics |
| `KY-4020`–`KY-4999` | Future engine, search, RSS, and export diagnostics |
| `KY-5010`–`KY-5999` | Future updater, integrity, and power-management diagnostics |

---

## Inspecting Android Rust logs via `adb`

When debugging an Android-only error (`KY-3015`, `KY-4001`, `KY-3024`, etc.) over USB debugging, filter strictly to Kyoko's redacted Rust logger tag:

```bash
adb logcat -s KyokoRust:* KyokoKeystore:*
```

Messages emitted through `KyokoRust` pass through `log_hygiene.rs` (including the sanitized panic hook), redacting proxy credentials, proxy URLs, bearer tokens, passphrases, and query strings.

---

## Related documentation

- [SETUP.md](SETUP.md) — installation, dependencies, builds, and environment variables.
- [GUIDE.md](GUIDE.md) — feature walkthroughs, settings defaults, and UI reference.
- [PRIVACY.md](PRIVACY.md) — encryption details, SSRF policy, Malware Guard, and log hygiene rules.
