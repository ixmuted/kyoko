# Privacy and security

Applies to **Kyoko v1.4.0** across Web, Windows, Linux, Google Colab, Android, and the browser extension.

Kyoko is built to run locally on your own devices with no user accounts, no cloud sync backend, and no analytics or crash reporting. Downloads, settings, bookmarks, search queries, and transfer history remain on your device unless you actively query an external source or join a BitTorrent swarm.

---

## Contents

1. [Short summary](#short-summary)
2. [Core privacy principles](#core-privacy-principles)
3. [Complete local data inventory](#complete-local-data-inventory)
4. [At-rest encryption specification](#at-rest-encryption-specification)
5. [Master key storage by platform](#master-key-storage-by-platform)
6. [RSA-2048 signing keypair](#rsa-2048-signing-keypair)
7. [End-to-end encrypted backup vaults](#end-to-end-encrypted-backup-vaults)
8. [Threat model: what Kyoko protects and what it cannot](#threat-model-what-kyoko-protects-and-what-it-cannot)
9. [Complete external network disclosures](#complete-external-network-disclosures)
10. [Network privacy controls](#network-privacy-controls)
11. [Local HTTP API authentication and hardening](#local-http-api-authentication-and-hardening)
12. [HTTP security headers and CSP policy](#http-security-headers-and-csp-policy)
13. [Browser extension security and permissions](#browser-extension-security-and-permissions)
14. [SSRF protection rules](#ssrf-protection-rules)
15. [Malware guard, magic-byte scanning, and file safety](#malware-guard-magic-byte-scanning-and-file-safety)
16. [ZIP export and path traversal defenses](#zip-export-and-path-traversal-defenses)
17. [Log hygiene and panic redaction](#log-hygiene-and-panic-redaction)
18. [Updater integrity verification](#updater-integrity-verification)
19. [Privacy configuration recipes](#privacy-configuration-recipes)
20. [Data retention, deletion, and panic wipe](#data-retention-deletion-and-panic-wipe)
21. [Security and privacy FAQ](#security-and-privacy-faq)

---

## Short summary

- **No accounts or cloud servers.** Kyoko has no sign-up, login, subscription, or developer-operated backend.
- **Zero telemetry.** No analytics, crash reporters, device fingerprints, or usage pings are sent anywhere.
- **Encrypted at rest.** `settings.json`, `history.json` (including bookmarks), `uploads.json`, `search_history.json`, `queue.json`, and `shortcuts.json` are encrypted with AES-256-GCM.
- **Hardware/OS key wrapping.** Android uses Android Keystore (StrongBox/TEE), Windows uses DPAPI, and POSIX systems store the key with `0600` file permissions.
- **Strong backup encryption.** Manual vaults (`kyoko-backup.enc.json`) use AES-256-GCM + Argon2id with a 12-character minimum passphrase. On Android, backups are file-only through the Storage Access Framework (no clipboard copy/paste).
- **Direct BitTorrent reality.** BitTorrent is peer-to-peer: peers and trackers see your IP address unless you use a VPN or proxy (`socks5h://` recommended to prevent DNS leaks).

---

## Core privacy principles

1. **Local by default.** The Web/Desktop HTTP server binds to `127.0.0.1`, not `0.0.0.0`. LAN access is turned off unless you enable `lan_enabled`.
2. **Explicit network actions.** No torrent search, RSS poll, tracker refresh, update check, or external link runs behind the scenes unless that feature is turned on or triggered by you.
3. **Fail-closed security checks.** Unknown vault formats, wrong AAD file contexts, invalid Argon2id/PBKDF2 bounds, tampered SHA-512 digests, missing update checksums, and private-IP SSRF targets fail closed with explicit `ERROR: NNNNNN` errors.
4. **Least-privilege extension access.** The browser extension uses ECDH proof-of-possession pairing to hold scoped `kye_` tokens instead of reusing a full admin token.
5. **Sensitive data kept out of logs and clipboards.** Proxy passwords, tokens, search queries, and passphrases are redacted from logs and error messages; encrypted backups on Android never use the system clipboard.

---

## Complete local data inventory

State files are stored inside `KYOKO_STATE_DIR`:

- **Linux / macOS / ChromeOS Flex:** `~/.kyoko`
- **Windows:** `%LOCALAPPDATA%\KYOKO`
- **Android:** app-private internal storage (`context.filesDir`)

Downloaded files go to `download_dir` (`KYOKO_WORK_DIR`, defaulting to `~/Downloads/KYOKO` on desktop or the folder you select on Android).

### File-by-file inventory

| Path (relative to `STATE_DIR`) | Platform | Encrypted at rest | Included in E2EE vault | Contents |
| --- | --- | --- | --- | --- |
| `settings.json` | All | Yes (`AES-256-GCM`) | Yes (`settings`) | Preferences, limits, categories, proxy/Tor config, custom search URLs, RSS feeds, privacy rules |
| `shortcuts.json` | Web/Desktop | Yes (`AES-256-GCM`) | Yes (`shortcuts`, Web/Desktop) | Custom keyboard shortcut bindings |
| `data/history.json` (Android: `history.json`) | All | Yes (`AES-256-GCM`) | Yes (`history`, capped at `500`) | Completed, failed, removed, uploaded entries and **bookmarks** (`status: "bookmarked"`) |
| `data/uploads.json` (Android: `uploads.json`) | All | Yes (`AES-256-GCM`) | Yes (`uploads`) | Metadata for `.torrent` files you created (names, info hashes, magnets, trackers, sizes, paths) |
| `data/queue.json` (Android: `queue.json`) | All | Yes (`AES-256-GCM`) | No | Active and paused transfer queue state |
| `data/search/search_history.json` (Android: `search_history.json`) | All | Yes (`AES-256-GCM`) | No | Recent search queries (skipped in Ephemeral mode) |
| `data/usage/daily_usage.json` | Web/Desktop | Yes (`AES-256-GCM`) | No | Daily download/upload quota counter |
| `engine/sessions/dht.dat`, `dht6.dat` | Web/Desktop | No (engine binary) | No | Cached DHT routing nodes |
| `engine/sessions/lt_session.state` | Web/Desktop | No (engine binary) | No | Saved `libtorrent` session state |
| `engine/sessions/aria2.session` | Web/Desktop | No (engine text) | No | Fallback `aria2c` session state |
| `engine/fastresume/` (Android: `fastresume/`) | All | No (engine binary) | No | Piece completion maps for resuming active torrents quickly |
| `engine/torrents/` | Web/Desktop | No (torrent metadata) | No | Cached `.torrent` metadata files |
| `engine/created/` (Android: `created_torrents/`) | All | No (torrent metadata) | No | Generated `.torrent` files you published |
| `security/keys/.kyoko_aes256.key` | POSIX / legacy | File mode `0600` | No | Local 256-bit AES master key (or DPAPI-sealed on Windows) |
| `security/keys/.kyoko_aes256.key.sealed` | Android | Sealed by Android Keystore | No | 256-bit AES master key wrapped by StrongBox/TEE AES-256-GCM key |
| `security/keys/auth_token` | Web/Desktop | File mode `0600` | No | Persisted API auth token |
| `security/keys/rsa_2048_private.pem` / `rsa_2048_public.pem` | Web/Desktop | Private mode `0600` | No | Local RSA-2048 keypair for signing responses and backups |
| `security/logs/security.log` | Web/Desktop | Redacted text | No | Blocked origins, auth lockouts, rate-limit events, malware flags |
| `logs/aria2.log` / `engine.log` | Web/Desktop / Android | Redacted text | No | Engine diagnostic messages (rotated/capped on Android) |
| `cache/tmp_zips/` (Android: `tmp_zips/`) | All | No (temporary) | No | Temporary ZIP archives awaiting download/share |
| `cache/uploads/` (Android: `upload_staging/`) | All | No (temporary) | No | Staged files for torrent creation |

### Browser storage and Android UI prefs

- **Android `kyoko_ui_prefs`:** Non-secret UI state such as last seen Library timestamp and VirusTotal opt-in toggle. Cleared during **Panic wipe**.
- **Android `kyoko_exports`:** Tracks MediaStore/shared-storage URIs created when exporting files, cleared on **Delete all data** or **Panic wipe**.
- **Browser extension storage:** Stores the paired local server port, scoped `kye_` token, and popup preferences inside the browser's extension storage API.

---

## At-rest encryption specification

Both Python (`app/core/security_net.py`) and Rust (`android/rust/src/security/at_rest.rs`) wrap sensitive JSON files in the same logical envelope format:

```json
{
  "_kyoko_enc": 1,
  "alg": "AES-256-GCM",
  "nonce": "<base64 12-byte CSPRNG nonce>",
  "ct": "<base64 ciphertext + 16-byte GCM auth tag>"
}
```

### Cryptographic parameters

| Property | Value |
| --- | --- |
| Cipher | AES-256-GCM (authenticated encryption with associated data) |
| Key size | 256 bits (32 random bytes) |
| Nonce size | 96 bits (12 bytes), freshly generated via OS CSPRNG on every write |
| Auth tag | 128 bits (16 bytes), verified before plaintext JSON is returned |
| Associated data (AAD) | Bound to protocol label (`KYOKO-AT-REST-V1`) and file context (filename) in Rust so swapping `history.json` ciphertext into `settings.json` fails decryption |
| File write discipline | Write to unique temp file with mode `0600`, flush/`sync_all`, then atomic rename |
| Memory cleanup (Rust) | Temporary key buffers are cleared with volatile writes and a compiler fence |

### Migration from legacy plaintext JSON

When upgrading from an older version of Kyoko (before v1.4.0) that stored unencrypted JSON files:

1. Kyoko checks for the `_kyoko_enc: 1` envelope marker.
2. If absent, it parses the legacy plaintext JSON normally and preserves every record.
3. On the next write (or automatic migration save), the file is rewritten atomically as an encrypted AES-256-GCM envelope.

If an encrypted file is corrupted or tampered with, decryption fails rather than silently serving partial plaintext. On Android, a corrupt `settings.json` is backed up to `settings.json.corrupt.<timestamp>` before defaults are loaded so you can inspect or recover if needed.

---

## Master key storage by platform

| Platform | Mechanism | Details |
| --- | --- | --- |
| **Android** | Android Keystore (`AndroidKeyStore`) | `AndroidKeystoreSealer` generates or loads a non-exportable 256-bit AES-GCM wrapping key under alias `kyoko_at_rest_master_wrap_v1`. It prefers **StrongBox** hardware security modules on Android 9+ (API 28+) and falls back to TEE-backed Keystore if StrongBox is unavailable. The wrapped blob is stored at `.kyoko_aes256.key.sealed` with prefix `KYOKO-AKS-V1:`. Any legacy raw `.kyoko_aes256.key` is migrated and overwritten/deleted. |
| **Windows** | Windows DPAPI | The 256-bit key is protected with `CryptProtectData` tied to the current Windows user account using entropy `KYOKO-AT-REST-DPAPI-V1`. Another local Windows user cannot unwrap the key without your credentials. |
| **Linux / macOS / ChromeOS Flex** | POSIX filesystem permissions | Stored in `STATE_DIR/security/keys/.kyoko_aes256.key` with permissions `0600` (owner read/write only). On systems with full-disk encryption (LUKS, FileVault, ChromeOS cryptohome), the key is protected at rest by the OS disk encryption as well. |

Important limit: if an attacker already has full code execution as your logged-in user (or root access on an unlocked machine), they can read decrypted data just like any running desktop app can. At-rest encryption primarily protects against accidental file leaks, stale copies in backups, cross-user reads, and offline inspection of raw app data files.

---

## RSA-2048 signing keypair

On Web and Desktop, Kyoko generates a local RSA-2048 keypair (`rsa_2048_private.pem` with mode `0600`, and `rsa_2048_public.pem`):

- Uses `RSA-2048-PSS-SHA512` when `cryptography` is installed (falling back to `openssl` PKCS1v15-SHA512 if needed).
- Signs sensitive API responses when `rsa_sign_responses` is enabled.
- Signs signed backup bundles (`export_signed_backup`) and attaches `rsa_signature_sha512` and `rsa_fingerprint` metadata to E2EE vaults created by Python.
- Android's Rust vault decryptor accepts vaults whether or not optional RSA signature fields are present, relying primarily on AES-256-GCM authentication and SHA-512 ciphertext verification.

---

## End-to-end encrypted backup vaults

Kyoko's portable backup file (`kyoko-backup.enc.json`) uses a shared cross-platform envelope format:

```json
{
  "format": "KYOKO-E2EE-VAULT-1",
  "algorithm": "AES-256-GCM+ARGON2ID",
  "kdf": "argon2id",
  "kdf_iterations": 3,
  "kdf_memory_kib": 65536,
  "kdf_parallelism": 4,
  "salt_b64": "<16-byte random salt>",
  "nonce_b64": "<12-byte random nonce>",
  "ciphertext_b64": "<AES-256-GCM ciphertext + tag>",
  "sha512": "<hex SHA-512 digest of raw ciphertext bytes>"
}
```

### Vault cryptographic bounds

To prevent denial-of-service attacks from maliciously crafted backup files (for example, asking for 100 GB of Argon2 RAM), both Python and Rust enforce strict parameter ceilings before running key derivation:

| Parameter | New exports | Accepted on import |
| --- | --- | --- |
| Minimum passphrase length | `12` characters | Any non-empty (fails GCM if wrong) |
| Format identifier | `KYOKO-E2EE-VAULT-1` | Must match exactly |
| Associated data (AAD) | `KYOKO-E2EE-V1` | Must match exactly |
| Salt length | `16` bytes | Must be `16` bytes |
| Nonce length | `12` bytes | Must be `12` bytes |
| Maximum JSON file size | `1,048,576` bytes (1 MB) on Android | `1,048,576` bytes (1 MB) on Android |
| Argon2id memory (`kdf_memory_kib`) | `65,536` KiB (64 MB) | `16,384`–`262,144` KiB |
| Argon2id time cost (`kdf_iterations`) | `3` | `2`–`10` |
| Argon2id parallelism (`kdf_parallelism`) | `4` | `1`–`8` |
| Legacy PBKDF2-HMAC-SHA512 iterations | Fallback only if Argon2 unavailable | `100,000`–`500,000` (default `210,000`) |

### What happens on Android export and import

- **No clipboard exposure:** Older builds copied vault text to the system clipboard, which clipboard managers, keyboards, or other apps could read. Encrypted export and import are now strictly file-based using Android's Storage Access Framework (`CreateDocument` and `OpenDocument`).
- **No broad storage permissions:** SAF grants scoped access only to the single file you pick, requiring zero new manifest permissions.
- **Transient memory handling:** Passphrases are cleared from Compose state inside `finally` blocks immediately after encryption/decryption finishes. Temporary ciphertext strings are cleared as soon as the SAF write/cancel callback fires, on dialog dismiss, and on `onDispose`.
- **Bounded reading:** Input streams stop reading as soon as total bytes exceed `1,048,576` bytes, avoiding out-of-memory crashes from huge files.
- **Cross-platform path sanitization:** When Web/Desktop imports a vault from any platform, `_sanitize_imported_records` strips `torrent_path` values outside the allowed torrent store, strips symlinked paths, and removes paths pointing into `STATE_DIR` secrets or blocked system directories.

### Plain JSON export warning

Web/Desktop and Android also keep an unencrypted settings export option (**Copy settings JSON** / `export_settings`). Because plain JSON can contain proxy credentials, Tor addresses, custom search URLs, or RSS feed tokens, Kyoko displays a confirmation dialog recommending the encrypted vault instead. On Android, copying plain JSON sets `EXTRA_IS_SENSITIVE` so Android 13+ masks the clipboard preview.

---

## Threat model: what Kyoko protects and what it cannot

### What Kyoko protects against

- **Unauthorized local websites calling your client:** Blocked by bearer token auth, `SameSite=Strict` cookies, `Origin`/`Host` validation, CSRF checks, and CSP.
- **Offline inspection of raw state files:** Mitigated by AES-256-GCM at-rest encryption and Keystore/DPAPI key sealing.
- **Stolen backup files:** Mitigated by Argon2id + AES-256-GCM encryption (strength depends on your passphrase entropy).
- **DNS leaks under Tor/SOCKS5 privacy mode:** Mitigated by coercing proxy URLs to `socks5h://` so DNS queries go through the proxy.
- **Malicious search/RSS URLs targeting local services (SSRF):** Blocked by IP validation, NAT64 unwrapping, redirect checks, and own-port blocking.
- **Disguised executable lures in torrents:** Flagged by extension checks, double-extension detection, magic-byte inspection, and Android open-file blocking.
- **Accidental leakage of secrets in logs:** Mitigated by regex redaction on logs, error messages, and panic messages.
- **Tampered in-app updates:** Rejected by URL origin allowlisting and SHA-256 checksum verification.

### What Kyoko does NOT protect against

- **ISP or swarm IP visibility without a VPN/proxy.** BitTorrent peers and trackers must exchange IP addresses to transfer data. Anonymous mode reduces client fingerprinting, **not** your visible IP address.
- **Weak passphrases on backup vaults.** A 12-character dictionary word is still easier to brute-force than a 4-word random passphrase. Use a unique, high-entropy passphrase.
- **Malware inside files you download or execute.** Malware Guard and automated security scans (offline heuristic/structural checks, local AV, and optional hash lookups) are best-effort checks only and are **not 100% accurate**. They can miss novel or obfuscated payloads or raise false positives, and cannot guarantee that any file or archive is benign.
- **A compromised operating system or rooted device.** Malware running with root or your user account's privileges can inspect runtime memory and unlocked Keystore/DPAPI sessions.
- **Third-party search indexers or RSS hosts.** Queries sent to public indexers or feeds you add are visible to those services (unless routed through your proxy/Tor).

---

## Complete external network disclosures

| Destination / protocol | Trigger | Data sent | Can be disabled or proxied? |
| --- | --- | --- | --- |
| BitTorrent peers (TCP/UDP) | Active download or seed | Piece requests, info hash, client peer ID, IP address (unless VPN/proxy) | Route via `proxy_url` / `tor_socks5_proxy`, `net_interface`, `require_crypto` |
| Trackers (HTTP/HTTPS/UDP) | Active download or seed | Info hash, peer ID, uploaded/downloaded stats, port | Use `https_trackers_only`, proxy, or private torrents |
| DHT / DHT6 (UDP) | Trackerless peer discovery | Info hash lookups, node pings | Turn off `enable_dht`/`enable_dht6` or use `disable_dht_anon` in Anonymous mode |
| PEX / LPD | Peer discovery | Connected peer lists / LAN multicast | Turn off `enable_pex`/`enable_lpd` or use `disable_lpd_pex_anon` |
| UPnP / NAT-PMP (LAN) | Router port mapping | Port-forwarding request for `bt_port` | Turn off `enable_upnp` / `enable_natpmp` |
| Public tracker list refresh | `auto_refresh_trackers` enabled | HTTPS GET to fetch tracker list | Disable `auto_refresh_trackers` |
| Built-in search indexers (`apibay.org`, `api.knaben.org`, `torrents-csv.com`, `archive.org`, `yts.*`, `solidtorrents.to`, `bitsearch.eu`, `nyaa.*`, `eztv*`, `linuxtracker.org`) | Only when you run a search | Search query terms (after smart-search cleanup) | Only runs on manual search; respects proxy and `doh_enabled` |
| Custom search URLs & RSS feeds | Manual search or `rss_poll_minutes` timer | Query terms / HTTP GET to URLs you added | Remove entries or pause polling |
| Default search engine / Google Search | Only when you click **Look for it** on empty search | Your search query in your browser / OS search app | Simply don't click **Look for it** |
| GitHub Releases API (`api.github.com`) | Startup check (if enabled) or manual check | Standard HTTPS request for latest release metadata | Disable `auto_update_check` |
| Google Drive | Only on Colab when `auto_drive` is enabled | Completed files copied to your own Drive mount | Leave `auto_drive` off |
| VirusTotal web page | Only on Android when you opt in AND tap a file's lookup action | SHA-512 hash in the opened browser URL (never uploads file contents) | Off by default (`VirusTotal hash check` toggle) |

---

## Network privacy controls

### Anonymous mode (`anonymous_mode`)

Minimizes identifying metadata sent to peers and trackers:

- Strips client version strings (`strip_peer_agent`).
- When `disable_dht_anon` is on (default `true`), disables DHT/DHT6 to avoid broadcasting interest over UDP outside a proxy.
- When `disable_lpd_pex_anon` is on (default `true`), disables local LAN multicast (LPD) and peer exchange (PEX).
- Disables UDP trackers in Android's filtered default tracker list when proxied or anonymous.

### Proxy and Tor routing (`proxy_url`, `tor_socks5_proxy`)

- Supports HTTP, HTTPS, SOCKS4, and SOCKS5 proxies.
- In privacy mode (`anonymous_mode` or `privacy_mask_ip`), Kyoko automatically coerces `socks5://` to `socks5h://` so DNS lookups happen at the proxy exit rather than your ISP's DNS resolver.
- If `proxy_url` is empty while `anonymous_mode` or `privacy_mask_ip` is enabled, Kyoko falls back to `tor_socks5_proxy` (for example, `socks5h://127.0.0.1:9050`).

### Kill switch (`privacy_kill_switch`)

When privacy mode and the kill switch are both enabled:

- If no proxy URL is configured (or the bound VPN interface drops), Kyoko refuses to transfer over an unproxied connection and pauses active transfers (`ERROR: 100020`).
- Even when battery recovery triggers on Android, the kill switch keeps transfers paused until proxy/privacy conditions are satisfied.

### IP masking (`privacy_mask_ip`)

Masks IP addresses shown in the Peers inspector and diagnostic views so screenshots and logs do not leak peer or local addresses.

### Transport hardening

- `require_crypto`: requires protocol encryption for all incoming and outgoing peer connections.
- `https_trackers_only`: restricts announces to encrypted HTTPS tracker endpoints.
- `doh_enabled`: resolves indexer/search hostnames via DNS-over-HTTPS rather than plaintext system UDP DNS.
- `net_interface`: binds BitTorrent traffic to a single OS interface (for example, `wg0` or `tun0`).
- `ip_blocklist_enabled`: enables filtering of blocked IP ranges.

---

## Local HTTP API authentication and hardening

On Web and Desktop, `app/server/http.py`, `middleware.py`, and `routes.py` apply these controls:

- **Loopback bind by default:** Listens on `127.0.0.1:<port>` (default `6888`). Turning on `lan_enabled` exposes the web UI on your local network; pair it with `lan_allowed_ips` when used.
- **Session bearer token:** Generated per session (or overridden with `--token`) and delivered as:
  - Header `X-Kyoko-Token: <token>`, or
  - Cookie `kyoko_session=<token>; HttpOnly; SameSite=Strict; Path=/` (plus `; Secure` on HTTPS).
- **Brute-force lockout:** Repeated failed auth attempts lock out the offending IP for `60` seconds and log `AUTH_LOCKOUT`.
- **Bounded tracking maps:** Rate-limit and auth failure tables cap tracked IPs at `4,096` to prevent memory exhaustion.
- **Payload limits:** Enforces strict `Content-Length` parsing (`MAX_JSON_BYTES` for RPC calls, `MAX_UPLOAD_BYTES` for `.torrent` uploads, `MAX_BATCH_FILES` per upload batch).
- **Rate limits:** Configurable per-window caps (`search_rate_limit` default `1000`, `api_rate_limit` default `5000`), returning HTTP `429` (`ERROR: 200012`) when exceeded.
- **Extension pairing limits:** Up to `64` pending pairing challenges, `32` active scoped `kye_` tokens, and `60` pairing requests per window.

---

## HTTP security headers and CSP policy

Every response from `app/server/middleware.py` sets:

| Header | Value | Purpose |
| --- | --- | --- |
| `X-Content-Type-Options` | `nosniff` | Prevents MIME sniffing |
| `X-Frame-Options` | `SAMEORIGIN` | Blocks external clickjacking iframes |
| `Referrer-Policy` | `no-referrer` | Stops leaking local URLs/tokens in referrers |
| `Cross-Origin-Resource-Policy` | `same-origin` (`cross-origin` for validated extension origins) | Prevents cross-site reads |
| `Cross-Origin-Opener-Policy` | `same-origin` | Isolates browsing context |
| `X-Permitted-Cross-Domain-Policies` | `none` | Blocks Flash/PDF cross-domain policies |
| `X-DNS-Prefetch-Control` | `off` | Disables speculative DNS lookups |
| `Permissions-Policy` | `geolocation=(), microphone=(), camera=(), usb=()` | Disables unused hardware APIs |
| `Content-Security-Policy` | Enabled when `csp_strict` is `true` | Nonce-based scripts (`script-src 'self' 'nonce-...'`), `object-src 'none'`, `base-uri 'self'`, `form-action 'self'`, `frame-ancestors 'self'`, `connect-src 'self' wss:` |

CORS headers echo `Origin` only after strict validation (`_is_valid_origin`) and allow only the expected headers: `Content-Type`, `X-Kyoko-Token`, `X-Kyoko-Batch`, `X-Kyoko-Filename`, `X-Kyoko-Ext`, `X-Kyoko-Ts`, `X-Kyoko-Nonce`, and `X-Kyoko-Sig`.

---

## Browser extension security and permissions

From `extension/manifest.json`:

### API permissions

| Permission | Why it is requested |
| --- | --- |
| `storage` | Save paired local port, scoped `kye_` token, and popup preferences |
| `contextMenus` | Add right-click menu items for sending magnet and `.torrent` links |
| `notifications` | Show transfer alerts from the extension |
| `alarms` | Schedule background polling without keeping the service worker permanently awake |
| `offscreen` | Run optional isolated browser work (WebTorrent helper) |

### Host permissions

- Local loopback targets: `http://127.0.0.1/*`, `http://localhost/*`.
- Public torrent indexers queried directly from popup search: `apibay.org`, `api.knaben.org`, `torrents-csv.com`, `archive.org`, `yts.lt`, `yts.am`, `yts.bz`, `yts.mx`, `bitsearch.eu`, `solidtorrents.to`, `nyaa.si`, `nyaa.land`, `eztvx.to`, `eztv.re`, `subsplease.org`, `www.tokyotosho.info`, `distrowatch.com`, and `linuxtracker.org`.

### Origin and token scoping

- Server validates Chrome extension origins against `chrome-extension://[a-p]{32}` and Firefox origins against `moz-extension://<uuid>`.
- Optional `KYOKO_ALLOWED_EXTENSIONS` restricts API access to specific extension IDs.
- Scoped `kye_` tokens prevent an extension token from performing master-only actions (`ERROR: 200005`).

---

## SSRF protection rules

Both Python (`app/core/security_net.py`) and Rust (`android/rust/src/security/ssrf.rs`) validate custom search URLs, RSS feeds, and redirects before fetching:

- **Allowed schemes:** Only `http://` and `https://` (`file://`, `ftp://`, `gopher://`, `javascript:`, etc. are rejected with `ERROR: 100016`).
- **Blocked targets by default:**
  - Private RFC 1918 / ULA IP ranges (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `fc00::/7`) → `ERROR: 100010`.
  - Loopback (`127.0.0.0/8`, `::1`, `localhost`) → `ERROR: 100011`.
  - Loopback targeting Kyoko's own listening port → `ERROR: 100012` (never bypassed).
  - Link-local & cloud metadata (`169.254.169.254`, `fe80::/10`, `.internal` hostnames) → `ERROR: 100013`.
- **NAT64 unwrapping:** Unwraps RFC 6052 (`64:ff9b::/96`) and RFC 8215 embedded IPv4 addresses before checking whether an IP is public.
- **Mixed DNS responses:** Filters resolved addresses so only public IPs remain when public policy applies.
- **Redirect validation:** Re-validates every redirect hop, blocks too many redirects (`ERROR: 100015`), and blocks cross-host redirects from LAN/local custom indexers (`ERROR: 100014`).
- **Explicit opt-ins:** `allow_lan_indexers` and `allow_loopback_indexers` default to `false`. Enable them only when connecting to trusted self-hosted indexers (such as a local Jackett or Prowlarr instance).

---

## Malware guard, magic-byte scanning, and file safety

### Protection levels (`security_protection_level`)

| Level | Behavior |
| --- | --- |
| `off` | Disables real-time malware scanning, executable hardening, and auto-pause checks. Android shows a red confirmation dialog before allowing `off`. |
| `normal` (default) | Flags disguised executables, double extensions (for example, `invoice.pdf.exe`), Unicode bidi override spoofing characters, dangerous scripts, and mismatched binary magic bytes. |
| `strict` | Adds auto-pause/blocking for installers, disk images, macro Office documents, APKs, binaries, and encrypted/risky inner ZIP entries. |

### Extensions and headers inspected (`android/rust/src/security/scanner.rs`)

- **Benign mask extensions (used for double-extension checks):** `.pdf`, `.doc`, `.docx`, `.xls`, `.xlsx`, `.ppt`, `.pptx`, `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.mp4`, `.mkv`, `.mp3`, `.txt`, `.csv`, `.zip`, `.rar`, `.7z`.
- **Dangerous extensions:** `.exe`, `.bat`, `.cmd`, `.com`, `.scr`, `.pif`, `.vbs`, `.vbe`, `.js`, `.jse`, `.wsf`, `.wsh`, `.ps1`, `.psm1`, `.msi`, `.msp`, `.hta`, `.cpl`, `.msc`, `.jar`, `.reg`, `.inf`, `.lnk`, `.dll`, `.sys`, `.drv`, `.sh`, `.command`, `.app`, `.apk`, `.apks`, `.xapk`, `.apkm`, `.dex`, `.so`, `.deb`, `.rpm`.
- **High-risk script extensions:** `.scr`, `.pif`, `.hta`, `.vbs`, `.vbe`, `.jse`, `.wsf`, `.wsh`, `.ps1`, `.lnk`, `.bat`, `.cmd`.
- **Strict-blocked extensions:** Adds `.iso`, `.img`, `.dmg`, `.docm`, `.xlsm`, `.pptm`, `.chm`, `.sh`, `.apk`, `.apks`, `.xapk`, `.apkm`, `.jar`, `.dex`, `.so`, `.msi`, `.msp`, `.exe`, and script formats.
- **Archive inspection:** Recursively inspects `.zip`, `.apk`, `.apks`, `.xapk`, `.apkm`, and `.jar` archives for risky inner entries (up to max scan depth `32`).

### Binary magic-byte signatures

| Leading bytes | Identified format | Severity |
| --- | --- | --- |
| `MZ` | Windows PE executable | High |
| `\x4c\x00\x00\x00\x01\x14\x02\x00` | Windows shortcut (`.lnk`) | High |
| `dex\n` | Android Dalvik executable (`.dex`) | High |
| `dey\n` | Android optimized Dalvik executable (`.odex`) | High |
| `\x7fELF` | Linux/Unix ELF binary | Medium |
| `\xfe\xed\xfa\xce` | macOS Mach-O 32-bit binary | Medium |
| `\xfe\xed\xfa\xcf` | macOS Mach-O 64-bit binary | Medium |
| `\xcf\xfa\xed\xfe` | macOS Mach-O 64-bit LE binary | Medium |
| `\xca\xfe\xba\xbe` | Java class / Universal binary | Medium |
| `\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1` | OLE2 compound document (may contain macros) | Low |
| `#!` | Unix executable script (shebang) | Low |

### Android file opening and VirusTotal hash lookup

- `MediaExportHelper.isBlockedExecutable` checks Unicode bidi control characters (`U+202A–202E`, `U+2066–2069`, `U+200E`, `U+200F`, `U+061C`), blocked extensions, and dangerous magic bytes (`ELF`, `MZ`, `dex\n`, `#!`, or ZIP signatures disguised under media/subtitle extensions) before launching `ACTION_VIEW` or sharing files.
- **VirusTotal hash check** is opt-in (off by default). When enabled, file menus offer a 1-tap lookup opening VirusTotal in your browser using only the file's SHA-512 hash. File contents are never uploaded.

---

## ZIP export and path traversal defenses

When zipping files for download or sharing:

- Targets must canonicalize inside allowed download roots (never `/` and never containing `STATE_DIR`).
- Symlinks are skipped so archives cannot pull files from outside the download directory.
- `safe_job_file_path` rejects absolute torrent paths and `..` components.
- File counts above `10,000` are rejected (`ERROR: 400007`).
- Android `FileProvider` shares only files inside explicitly enumerated allowed roots.

---

## Log hygiene and panic redaction

Before writing logs or displaying errors, Python, Rust (`android/rust/src/security/log_hygiene.rs`), and Kotlin (`android/app/src/main/java/com/kyoko/app/util/LogHygiene.kt`) sanitize text with matching rules:

| Pattern matched | Replaced with |
| --- | --- |
| `http(s)/socks4(a)/socks5(h)/ftp://user:pass@` | `<scheme>://[REDACTED]@` |
| `socks5(h)/socks4(a)://...` | `<scheme>://[REDACTED_PROXY]` |
| `proxy_url`, `tor_socks5_proxy`, `http_proxy`, `https_proxy`, `all_proxy` values | `[REDACTED_PROXY]` |
| `kyoko_session`, `x-kyoko-token`, `authorization`, `bearer`, `api_token`, `ext_token`, `passphrase`, `password`, `secret`, `secret_key`, `access_token`, `refresh_token` | `[REDACTED]` |
| URL query parameters `q`, `query`, `search`, `search_query`, `keyword`, `token`, `key`, `secret`, `pass`, `password`, `auth`, `dn` | `[REDACTED]` |

On Android, Rust also installs a sanitized panic hook so unexpected crashes log redacted messages rather than dumping raw secrets.

---

## Updater integrity verification

- Update metadata comes from GitHub Releases (`api.github.com/repos/ixmuted/kyoko`).
- Download URLs from untrusted origins are refused (`ERROR: 500001`).
- Missing SHA-256 checksums are refused (`ERROR: 500002`).
- Checksum mismatches abort installation (`ERROR: 500003`).
- Web/Desktop overlay updates verify `overlay_manifest.json` before replacing files (`ERROR: 500004`).
- In-app updates are disabled automatically inside Google Colab (`ERROR: 500005`).
- Auto-install is off by default (`auto_update_install: false`).

---

## Privacy configuration recipes

### Maximum privacy (Tor or strict VPN)

- `anonymous_mode`: `true`
- `privacy_mask_ip`: `true`
- `privacy_kill_switch`: `true`
- `disable_dht_anon`: `true`
- `disable_lpd_pex_anon`: `true`
- `strip_peer_agent`: `true`
- `require_crypto`: `true`
- `doh_enabled`: `true`
- `https_trackers_only`: `true`
- `tor_socks5_proxy`: `socks5h://127.0.0.1:9050` (or VPN interface in `net_interface` / SOCKS5 proxy in `proxy_url`)
- `ephemeral_mode`: `true` (optional if you do not want history saved)

### Balanced home use

- `security_protection_level`: `normal`
- `malware_guard`: `true`, `malware_magic_scan`: `true`
- `auto_sha512_verify`: `true`
- `strict_origin_guard`: `true`, `csp_strict`: `true`
- `lan_enabled`: `false`
- `auto_update_check`: `true`

### Shared computer or temporary session

- Enable `ephemeral_mode` before searching or downloading.
- Leave `lan_enabled` off.
- Export settings to an encrypted `kyoko-backup.enc.json` if needed, then run **Panic wipe** when done.

### High-risk / untrusted public torrents

- `security_protection_level`: `strict`
- `malware_magic_scan`: `true`
- `start_paused`: `true` (inspect the **Files** tab before starting any download)
- On Android, enable **VirusTotal hash check** to inspect file hashes without uploading files.

---

## Data retention, deletion, and panic wipe

All destructive actions live under **Settings → Danger Zone** (most require typing a confirmation word such as `DELETE` or `WIPE`):

| Action | Keeps downloads on disk? | Keeps settings? | Removes history, bookmarks, searches, uploads metadata? | Removes logs & temp caches? |
| --- | --- | --- | --- | --- |
| **Reset settings** | Yes | Restores factory defaults | Yes (kept) | No |
| **Clear downloaded files** | **No** (deletes contents of `download_dir`) | Yes | Yes (kept) | No |
| **Delete all data** | Yes | Yes | **Yes** | Temp ZIPs and created `.torrent` manifests |
| **Panic wipe** | Yes (files in `download_dir` remain) | Yes (except runtime state cleared) | **Yes** | **Yes** (`engine.log`, `aria2.log`, queue, fastresume, sparklines, UI prefs, staging) |

To remove everything including downloaded media and encryption keys:

- **Linux / macOS / ChromeOS Flex:** delete `KYOKO_STATE_DIR` (`~/.kyoko`) and `KYOKO_WORK_DIR` (`~/Downloads/KYOKO`).
- **Windows:** delete `%LOCALAPPDATA%\KYOKO` and `%USERPROFILE%\Downloads\KYOKO`.
- **Android:** clear app storage or uninstall the app (Android Keystore destroys the wrapping key automatically on uninstall), then delete your chosen download folder if desired.

---

## Security and privacy FAQ

**Does Kyoko hide my IP address from peers automatically?**
No. BitTorrent requires exchanging IP addresses with peers and trackers. Use a VPN or SOCKS5/Tor proxy alongside `privacy_kill_switch` and `anonymous_mode`.

**Are my files encrypted while sitting in my Downloads folder?**
No. Only Kyoko's internal metadata and state files (`settings.json`, `history.json`, `uploads.json`, `search_history.json`, `queue.json`, `shortcuts.json`) are encrypted with AES-256-GCM. Use OS full-disk encryption if you want downloaded media encrypted on disk.

**What happens if I forget my backup vault passphrase?**
There is no recovery key, reset email, or backdoor. Without the passphrase, the AES-256-GCM + Argon2id vault cannot be decrypted.

**Is `kyoko-backup.enc.json` safe to store on Google Drive, Dropbox, or a USB stick?**
It is protected by AES-256-GCM + Argon2id as long as you used a strong, unique passphrase (well above the 12-character minimum, such as 4–6 random words). Never store the passphrase next to the file.

**Why does Android no longer let me copy/paste encrypted backups?**
Clipboard contents on mobile can be read or synced by clipboard managers, keyboards, and background tools. File-only SAF export/import writes directly to the file you choose and clears temporary memory right afterward.

**Why does Kyoko ask for internet access if it is local-first?**
BitTorrent downloads, tracker announces, optional search queries, optional RSS feeds, and optional GitHub update checks all make direct outbound requests when used.

**Does VirusTotal hash check upload my files?**
No. It opens a VirusTotal lookup URL containing only the SHA-512 hash of the file. It is off by default.

**Can I run Kyoko completely offline on a LAN?**
Yes. Turn off `auto_update_check`, `auto_refresh_trackers`, and DHT if desired, keep search unused, and add only trusted local trackers or peer addresses.

**Why are `socks5://` proxies rewritten to `socks5h://` in privacy mode?**
With plain `socks5://`, your device can resolve tracker/indexer hostnames via your ISP's DNS before connecting through the proxy. `socks5h://` sends the hostname through the proxy instead, closing that DNS leak.

**Why does `kyoko-web` fail to reach my self-hosted Jackett/Prowlarr on `192.168.x.x`?**
SSRF protection blocks private LAN and loopback URLs by default (`ERROR: 100010`/`ERROR: 100011`). Turn on `allow_lan_indexers` (or `allow_loopback_indexers`) only for trusted self-hosted services.

**Does deleting a torrent in Kyoko delete my bookmarks?**
No. Bookmarks are separate entries in `history.json` (`status: "bookmarked"`). They are removed only if you unbookmark them, clear/delete them from Bookmarks, run **Delete all data**, or run **Panic wipe**.

**Are logs safe to paste in a GitHub issue?**
Kyoko automatically redacts common secrets, proxy credentials, tokens, and search queries from logs, though you should still skim any snippet for personal folder names or filenames you do not want public before posting.

**Where is the source code for all security checks?**
- Python: `app/core/security.py`, `app/core/security_net.py`, `app/server/middleware.py`, `app/server/http.py`, `app/engine/manager_common.py`.
- Rust: `android/rust/src/security/at_rest.rs`, `vault.rs`, `vault_compat.rs`, `ssrf.rs`, `scanner.rs`, `zip_bundle.rs`, `log_hygiene.rs`.
- Android Kotlin: `android/app/src/main/java/com/kyoko/app/util/AndroidKeystoreSealer.kt`, `LogHygiene.kt`, `MediaExportHelper.kt`, `VirusTotalHelper.kt`.

---

## Reporting a security issue

Please avoid posting sensitive exploits, personal keys, or unredacted logs publicly. Open a report via the repository's GitHub Security advisories or contact the maintainer through [github.com/ixmuted/kyoko](https://github.com/ixmuted/kyoko).

---

## Architecture and data flow diagrams

### At-rest write and read flow

```text
Application struct (settings / history / uploads / queue / searches / shortcuts)
        |
        v  serialize JSON (UTF-8)
Generate fresh 12-byte CSPRNG nonce
        |
        v  load master 256-bit key
  [Android: AndroidKeystoreSealer (.kyoko_aes256.key.sealed)]
  [Windows: DPAPI CryptUnprotectData]
  [POSIX:   security/keys/.kyoko_aes256.key (0600)]
        |
        v  AES-256-GCM encrypt (AAD = protocol label + file context)
Wrap envelope: { "_kyoko_enc": 1, "alg": "AES-256-GCM", "nonce": ..., "ct": ... }
        |
        v  write unique .tmp (0600) -> flush / sync_all -> atomic rename
STATE_DIR/<file>.json
```

On read:
1. If JSON matches `{ "_kyoko_enc": 1, "alg": "AES-256-GCM", ... }`, decrypt and verify the 16-byte GCM tag and AAD context.
2. If AAD or tag verification fails, refuse to load tampered data (back up corrupt `settings.json` on Android before falling back to defaults).
3. If `_kyoko_enc` is absent, treat as legacy plaintext JSON so upgrades from older releases never lose data; subsequent writes automatically migrate the file to AES-256-GCM.

### Android Keystore sealing and migration flow

```text
App startup (KyokoApplication)
        |
        v
AndroidKeystoreSealer.loadOrCreateMasterKey(stateDir)
        |
        +-- Does AndroidKeyStore alias "kyoko_at_rest_master_wrap_v1" exist?
        |     No  -> Try StrongBox AES-256-GCM keygen (API 28+)
        |            Fallback -> TEE / standard AndroidKeyStore AES-256-GCM key
        |     Yes -> Load existing wrapping key
        |
        +-- Does .kyoko_aes256.key.sealed exist?
        |     Yes -> Unseal "KYOKO-AKS-V1:<12-byte IV><ciphertext+tag>"
        |            If valid 32 bytes -> wipe legacy .kyoko_aes256.key if present -> return key
        |
        +-- Otherwise:
              If legacy .kyoko_aes256.key (32 bytes) exists -> migrate it
              Else -> generate 32 random bytes via SecureRandom
              Seal with Keystore wrapping key -> atomic write .kyoko_aes256.key.sealed
              Overwrite and delete legacy .kyoko_aes256.key
              Pass key into Rust core via install_at_rest_key(state_dir, key_bytes)
```

### Cross-platform E2EE backup flow (Android <-> Web/Desktop)

```text
EXPORT (Android)
  Read settings + history (max 500, incl. bookmarks) + uploads
    -> Compact JSON bundle (version "1.4.0", exported_at)
    -> Argon2id (64 MiB, t=3, p=4, random 16-byte salt) -> 32-byte key
    -> AES-256-GCM (random 12-byte nonce, AAD "KYOKO-E2EE-V1")
    -> Wipe key bytes in Rust + clear passphrase in Kotlin finally{}
    -> SHA-512 ciphertext digest stored in vault JSON
    -> Size check (<= 1,048,576 bytes)
    -> SAF CreateDocument ("application/json", "kyoko-backup.enc.json")
    -> Write UTF-8 via openOutputStream(uri, "wt")
    -> Clear temp ciphertext string immediately

IMPORT (Web/Desktop or Android)
  Read file (Android: SAF OpenDocument, bounded <= 1 MB stream)
    -> Verify format == "KYOKO-E2EE-VAULT-1", salt=16B, nonce=12B
    -> Verify SHA-512 ciphertext digest (constant-time compare in Rust)
    -> Validate KDF bounds (Argon2id or legacy PBKDF2-HMAC-SHA512)
    -> AES-256-GCM decrypt with AAD "KYOKO-E2EE-V1"
    -> Clear key bytes + passphrase
    -> Parse bundle:
         - Top-level "settings" object present:
             Android: vault_compat.rs normalizes Web float ts, size, save_path, source_path, tags
             Web:     manager_rss.py normalizes Android total_bytes, job_dir, target_path, note
                      + runs _sanitize_imported_records (strips unsafe/symlink/state paths)
         - No top-level "settings" object:
             Legacy settings-only fallback (updates settings; keeps history & uploads)
```

### Browser extension pairing flow

```text
Extension popup / worker                     Local Kyoko HTTP server (127.0.0.1:6888)
        |                                                |
        |--- 1. Request challenge (/api/ext_pair) ------>|  (max 60 req/window, 64 active challenges)
        |<-- 2. Return nonce + ephemeral public key -----|
        |--- 3. ECDH + Proof-of-Possession signature --->|  (validates chrome-extension:// or moz-extension:// Origin)
        |<-- 4. Issue scoped token "kye_..." ------------|  (max 32 active tokens; master actions rejected with ERROR: 200005)
```

### SSRF validation pipeline

```text
Input URL (custom search indexer, RSS feed, or redirect hop)
   |
   +--> Scheme check: must be http:// or https:// (else ERROR: 100016)
   +--> Host check: block .internal / metadata hostnames (else ERROR: 100013)
   +--> Resolve DNS & unwrap NAT64 (RFC 6052 / RFC 8215) embedded IPv4
   +--> Own-port check: block loopback targeting Kyoko's own listen port (always ERROR: 100012)
   +--> IP policy check:
   |      - Link-local / metadata (169.254.169.254, fe80::/10) -> ERROR: 100013
   |      - Loopback (127.0.0.0/8, ::1) -> allowed only if allow_loopback_indexers=true (else ERROR: 100011)
   |      - Private LAN (10/8, 172.16/12, 192.168/16, fc00::/7) -> allowed only if allow_lan_indexers=true (else ERROR: 100010)
   +--> On HTTP 3xx redirect:
          - Enforce hop limit (else ERROR: 100015)
          - Block cross-host redirect from LAN/local custom indexer (else ERROR: 100014)
          - Re-run full validation on Location URL
```

---

## Side-by-side platform privacy matrix

| Security / privacy property | Web & CLI (Linux/macOS) | Windows Desktop | Linux Desktop | Android | Browser Extension |
| --- | --- | --- | --- | --- | --- |
| Telemetry / analytics | None | None | None | None | None |
| Account required | No | No | No | No | No |
| Encrypted state JSON (`AES-256-GCM`) | Yes | Yes | Yes | Yes | Browser storage |
| Key wrapping mechanism | `0600` file | DPAPI | `0600` file | Android Keystore (StrongBox/TEE) | OS/Browser profile |
| Legacy plaintext auto-migration | Yes | Yes | Yes | Yes | N/A |
| Argon2id E2EE backup vault | Yes | Yes | Yes | Yes | N/A |
| Legacy PBKDF2 vault decrypt | Yes | Yes | Yes | Yes | N/A |
| Backup uses clipboard? | No (file download) | No (file dialog) | No (file dialog) | No (SAF file picker) | N/A |
| Log & panic secret redaction | Yes | Yes | Yes | Yes (Kotlin + Rust) | N/A |
| SSRF guard on indexers/RSS | Yes | Yes | Yes | Yes | Host permission allowlist |
| Malware extension + magic scan | Yes | Yes | Yes | Yes | N/A |
| Executable launch blocking | Warn / flag | Warn / flag | Warn / flag | Hard block before `ACTION_VIEW` | N/A |
| Anonymous mode + kill switch | Yes | Yes | Yes | Yes | N/A |
| `socks5h://` DNS leak coercion | Yes | Yes | Yes | Yes | N/A |
| Scoped token / Origin / CSP | Yes | Yes | Yes | Native FFI (no HTTP server) | Uses `kye_` token |

---

## Self-auditing and verification guide

You can verify Kyoko's encryption and security behavior directly on your own machine.

### 1. Confirm local state files are encrypted at rest

On Linux/macOS:

```bash
head -n 10 ~/.kyoko/settings.json ~/.kyoko/data/history.json
```

Expected output starts with:

```json
{
  "_kyoko_enc": 1,
  "alg": "AES-256-GCM",
  "nonce": "...",
  "ct": "..."
}
```

No torrent names, magnet links, proxy URLs, or bookmark labels should appear in plaintext inside those files.

### 2. Inspect POSIX file permissions on keys

```bash
ls -la ~/.kyoko/security/keys/
```

Verify `.kyoko_aes256.key`, `auth_token`, and `rsa_2048_private.pem` all show `-rw-------` (`0600`).

### 3. Inspect an exported backup vault header

```bash
jq 'del(.ciphertext_b64)' kyoko-backup.enc.json
```

Confirm `"format": "KYOKO-E2EE-VAULT-1"`, `"algorithm": "AES-256-GCM+ARGON2ID"`, `"kdf": "argon2id"`, `"kdf_memory_kib": 65536`, `"kdf_iterations": 3`, and `"kdf_parallelism": 4`, with no plaintext settings or history exposed.

### 4. Verify Android manifest permissions

Inspect the built APK with `aapt2` (from Android Build-Tools):

```bash
aapt2 dump permissions Kyoko.apk
```

Confirm encrypted backup export/restore works without adding new storage permissions.

### 5. Run dependency vulnerability audits

```bash
# Python CVE audit
pip-audit --progress-spinner off

# Rust CVE audit (matches CI)
cargo audit --file android/rust/Cargo.lock --ignore RUSTSEC-2026-0293
```

### 6. Confirm loopback binding on Web/Desktop

```bash
# Linux
ss -tlnp | grep 6888

# macOS
lsof -iTCP:6888 -sTCP:LISTEN
```

When `lan_enabled` is `false`, the listening address should be `127.0.0.1:6888`, not `0.0.0.0:6888`.

### 7. Test SSRF protection

Try adding `http://169.254.169.254/latest/meta-data/` or `file:///etc/passwd` as a custom search source while defaults are active. Kyoko rejects them immediately (`ERROR: 100013` / `ERROR: 100016`).

---

## Security checklist for LAN mode (`lan_enabled`)

Leave `lan_enabled` turned off on public Wi-Fi, university networks, or shared networks. If you intentionally enable LAN mode at home:

1. Set `lan_allowed_ips` to only the devices that need access (avoid leaving it empty on untrusted networks).
2. Enable `lan_tls` (or terminate HTTPS via a trusted local reverse proxy such as Caddy or nginx on the same host) so API tokens and backup uploads are not sent in plaintext HTTP across Wi-Fi.
3. Keep `strict_origin_guard` and `csp_strict` enabled.
4. Set a strong random `--token` if running headless as a service rather than sharing a weak custom token.
5. Never port-forward `lan_port` (`6888`) directly to the public internet without VPN access or proper TLS + reverse proxy authentication.
6. Keep `allow_lan_indexers` and `allow_loopback_indexers` disabled unless you explicitly run a trusted indexer (like Prowlarr or Jackett) on your own network.
7. Review `STATE_DIR/security/logs/security.log` if you see unexpected `AUTH_LOCKOUT` or `RATE_LIMIT` entries.

---

## Incident response playbook

### Suspected malware file in a downloaded torrent

1. Do **not** open or execute the file.
2. Open the transfer's **Files** / details view and check the Malware Guard findings and magic-byte alert.
3. Optionally check the SHA-512 hash (on Android, enable **VirusTotal hash check** for a hash-only lookup).
4. Remove the transfer and choose **Delete files** to remove the payload from disk.
5. Switch `security_protection_level` to `strict` if you download untrusted public torrents frequently.

### Leaked API token (`auth_token` or `kye_` extension token)

1. Stop Kyoko (`Ctrl+C` or close the desktop app).
2. Delete `STATE_DIR/security/keys/auth_token` so a fresh random token is generated on next start (or restart with a new `--token`).
3. Re-pair your browser extension so any previously issued `kye_` token is invalidated.
4. Verify `lan_enabled` is `false` (or `lan_allowed_ips` is locked down).

### Exposed proxy or Tor credentials

1. Rotate the username/password with your proxy provider immediately.
2. Update `proxy_url` in Kyoko settings.
3. Export a fresh encrypted backup vault (`kyoko-backup.enc.json`) and delete any old unencrypted plain-JSON settings exports.

### Lost or stolen phone / laptop

- **Android:** Remote lock/wipe the device via Find My Device. Keystore-sealed keys cannot be extracted from locked hardware without OS authentication. If you stored a backup vault on cloud storage, your settings/history remain encrypted behind your passphrase.
- **Desktop:** Full-disk encryption (BitLocker, FileVault, LUKS) protects `STATE_DIR` and `download_dir` while powered off. Rotate any proxy/feed credentials saved inside `settings.json` as a precaution.

### Tampered or unreadable backup vault (`ERROR: 300024`)

1. Double-check keyboard layout, caps lock, and trailing whitespace when typing your passphrase.
2. Verify the file was fully downloaded/copied (truncated JSON fails parsing or SHA-512 verification).
3. Never try to bypass the checksum or GCM tag check; if the file was genuinely modified in transit or corrupted on storage, locate an earlier clean backup copy.

---

## Cryptographic design rationale

| Decision | Reason |
| --- | --- |
| **AES-256-GCM** for both at-rest state and vaults | Provides confidentiality and integrity in one standardized authenticated cipher, detecting silent corruption or tampering before JSON parsing runs. |
| **Argon2id (64 MiB, t=3, p=4)** for new vaults | Memory-hard key derivation slows down GPU/ASIC offline brute-force attacks far more effectively than PBKDF2 alone, while staying fast on modern phones and laptops. |
| **PBKDF2-HMAC-SHA512 fallback (bounded)** | Preserves backward compatibility with older vaults exported before Argon2id was introduced, while bounding iteration counts (`100k–500k`) to block DoS inputs. |
| **AAD bound to file context** | Prevents an attacker with partial disk write access from copying ciphertext from `history.json` into `settings.json` (ciphertext transplant attack). |
| **Fresh 96-bit random nonce per write** | Guarantees GCM nonce uniqueness across repeated atomic saves without relying on fragile persistent counters that could roll back during crashes. |
| **Atomic write + `fsync` + rename** | Prevents half-written, corrupted encrypted JSON files if the device loses power or the app is killed mid-write. |
| **Volatile memory wiping (Rust)** | Ensures temporary key and decrypted plaintext buffers are cleared before returning rather than waiting passively for memory reuse. |
| **File-only SAF on Android** | Eliminates clipboard exposure to keyboards, clipboard history apps, and background readers while avoiding broad `READ/WRITE_EXTERNAL_STORAGE` permissions. |
| **SHA-512 hash-only VirusTotal links** | Lets users inspect suspicious files without uploading private filenames or file contents to a third party. |

---

## Security audit log events (`security.log`)

Web/Desktop records security-relevant events in `STATE_DIR/security/logs/security.log` when `security_audit_enabled` is `true`:

- `AUTH_LOCKOUT`: Triggered when a client IP exceeds failed authentication attempts (`60s` lockout).
- `RATE_LIMIT`: Triggered when an IP hits the API or search rate ceiling.
- Origin/CSRF blocks, SSRF blocks, and Malware Guard detections (all redacted through log hygiene before writing).

No telemetry leaves your device; `security.log` stays strictly inside `STATE_DIR`.

---

## Additional questions

**Does enabling `ephemeral_mode` wipe previously saved history?**
No. It stops Kyoko from writing new search history and persistent queue/history updates while active. To remove existing history and logs, run **Delete all data** or **Panic wipe** in **Danger Zone**.

**Can someone brute-force my `kyoko-backup.enc.json` if I used a 12-character password like `password1234`?**
Yes, eventually. The 12-character minimum catches trivially short passwords, not common words. Use a passphrase generated from 4–6 random words or 16+ random characters.

**Does Kyoko store my vault passphrase anywhere?**
No. The passphrase is used only in memory during encryption or decryption and is cleared immediately afterward.

**Why does Web/Desktop keep `rsa_2048_private.pem` if vaults already use AES-256-GCM?**
RSA-2048 provides asymmetric response signing (`rsa_sign_responses`) and signed-backup verification (`export_signed_backup` / `import_signed_backup`) on Web/Desktop independently of passphrase-based E2EE vaults.

**Is `kyoko-settings.json` (plain export) safe to share for debugging?**
No. Plain settings JSON can include proxy URLs, credentials, custom search URLs, and private RSS tokens. Use encrypted backups for personal storage and share only redacted log snippets when troubleshooting.

**Can an Android vault overwrite my Web/Desktop `shortcuts.json`?**
No. Android does not store or export `shortcuts`, so Web/Desktop leaves your existing keyboard shortcuts untouched when restoring an Android vault.

**Does `import_e2ee_backup` on Web/Desktop execute anything inside the backup?**
No. It parses JSON data only, updates validated settings, normalizes dictionary fields, and runs `_sanitize_imported_records` to strip unsafe paths.

---

## Key recovery and upgrade matrix

| Scenario | What happens automatically | User action required |
| --- | --- | --- |
| Upgrade from v1.3 plaintext JSON to v1.4 encrypted state | Legacy JSON is parsed intact and rewritten as an AES-256-GCM envelope on save | None |
| Android launch with legacy raw `.kyoko_aes256.key` | `AndroidKeystoreSealer` seals it into `.kyoko_aes256.key.sealed` and overwrites/deletes the raw key | None |
| Android Keystore unavailable on an unusual ROM/emulator | Logs warning and falls back to sandbox-private key file | Keep device lock screen enabled |
| Corrupted `settings.json` on Android | Backs up unreadable file to `settings.json.corrupt.<timestamp>` and loads defaults | Inspect backup or restore from `kyoko-backup.enc.json` |
| Restoring an older PBKDF2-HMAC-SHA512 vault | Decrypts cleanly if iterations are within `100,000`–`500,000` | Optionally re-export to upgrade the file to Argon2id |
| Restoring an older Android settings-only vault | Updates sanitized settings while preserving existing history, bookmarks, and uploads | None |
| Restoring a Web/Desktop vault onto Android | Normalizes float timestamps, `size`, `save_path`, `source_path`, and `tags` | None |
| Restoring an Android vault onto Web/Desktop | Normalizes `total_bytes`, `total_size`, `job_dir`, `target_path`, and `note`; strips unsafe paths | None |
| Uninstall and reinstall Android app | Keystore destroys the old wrapping key automatically | Restore from your saved `kyoko-backup.enc.json` |

---

## Log redaction examples

What the log hygiene filter outputs before a message reaches disk or the UI:

| Raw input pattern | Logged output |
| --- | --- |
| `http://alice:hunter2@proxy.example:8080` | `http://[REDACTED]@proxy.example:8080` |
| `socks5h://127.0.0.1:9050` | `socks5h://[REDACTED_PROXY]` |
| `proxy_url=http://10.0.0.2:3128` | `proxy_url=[REDACTED_PROXY]` |
| `tor_socks5_proxy: socks5://127.0.0.1:9050` | `tor_socks5_proxy: [REDACTED_PROXY]` |
| `Authorization: Bearer eyJhbGciOi...` | `Authorization: [REDACTED]` |
| `x-kyoko-token=abc123def456` | `x-kyoko-token=[REDACTED]` |
| `passphrase=correct-horse-battery` | `passphrase=[REDACTED]` |
| `https://index.example/search?q=private+query&token=xyz` | `https://index.example/search?q=[REDACTED]&token=[REDACTED]` |
| `magnet:?xt=urn:btih:0123...&dn=Private+File` | `magnet:?xt=urn:btih:0123...&dn=[REDACTED]` |

---

## Cross-platform backup safety checklist

Before storing or moving `kyoko-backup.enc.json`:

1. Use a unique passphrase of at least 12 characters — ideally 4–6 random words from a passphrase generator or password manager.
2. Save the passphrase in your password manager, **not** in a text file next to `kyoko-backup.enc.json`.
3. On Android, keep encrypted backups strictly as `.enc.json` files via the file picker rather than pasting contents into notes or messaging apps.
4. Confirm the file size is below `1,048,576` bytes (1 MB) if you plan to restore it on Android.
5. Delete older unencrypted `kyoko-settings.json` exports once you have verified your encrypted vault restores cleanly.
6. Test restoring after major upgrades so you know your passphrase works before you ever need it.

---

## Network isolation modes compared

| Mode | DHT / DHT6 | PEX | LPD | UDP trackers | DNS path | Typical use |
| --- | --- | --- | --- | --- | --- | --- |
| **Standard** (`anonymous_mode: false`) | Enabled | Enabled | Enabled | Enabled | System DNS (or DoH for search) | Home connection or system-wide VPN |
| **Anonymous + no proxy** | Off (`disable_dht_anon`) | Off (`disable_lpd_pex_anon`) | Off | Filtered when anon | System DNS (or DoH for search) | Reducing client metadata (does **not** hide IP) |
| **Anonymous + Tor/SOCKS5 (`socks5h://`)** | Off | Off | Off | Off | Remote proxy DNS (`socks5h://`) | Routing traffic through Tor or SOCKS5 |
| **Anonymous + Kill Switch (no proxy)** | Blocked | Blocked | Blocked | Blocked | Blocked | Fails closed (`ERROR: 100020`) until proxy/VPN is active |
| **Offline / LAN only** | Optional off | Optional off | Optional on | Off | None | Air-gapped or local test swarms |

---

## Security subsystem source map

Review or audit any control directly in the repository:

| Control | Python (Web / Desktop) | Rust / Kotlin (Android) |
| --- | --- | --- |
| At-rest AES-256-GCM encryption | `app/core/security_net.py` | `android/rust/src/security/at_rest.rs` |
| Master key OS sealing | `app/core/security_net.py` (DPAPI / `0600`) | `android/app/src/main/java/com/kyoko/app/util/AndroidKeystoreSealer.kt` |
| E2EE backup vault (Argon2id + PBKDF2) | `app/core/security.py` | `android/rust/src/security/vault.rs` |
| Cross-platform vault normalization | `app/engine/manager_rss.py` | `android/rust/src/security/vault_compat.rs` |
| Imported path sanitization | `app/engine/manager_common.py` | `android/rust/src/uniffi_helpers.rs` |
| RSA-2048 signing/verification | `app/core/security.py` | N/A (Web/Desktop only) |
| SSRF validation & NAT64 unwrapping | `app/core/security_net.py` | `android/rust/src/security/ssrf.rs` |
| Malware & magic-byte scanner | `app/core/security.py` | `android/rust/src/security/scanner.rs` |
| ZIP traversal protection | `app/core/security.py` | `android/rust/src/security/zip_bundle.rs` |
| Log hygiene & panic redaction | `app/core/security.py` | `android/rust/src/security/log_hygiene.rs`, `LogHygiene.kt` |
| Executable open blocking & VirusTotal link | N/A (browser downloads) | `MediaExportHelper.kt`, `VirusTotalHelper.kt` |
| Local API auth, CSP, Origin, rate limits | `app/server/http.py`, `middleware.py`, `routes.py` | Not exposed over network (in-process UniFFI) |
| Updater checksum/origin validation | `app/core/updater.py`, `updater_apply.py` | `UpdateChecker.kt` |
| Browser extension pairing & permissions | `app/server/http.py`, `middleware.py` | `extension/manifest.json`, `extension/background/` |

---

## Android permissions posture

Kyoko Android avoids requesting unnecessary broad permissions:

- **Encrypted vault export/import:** uses `ActivityResultContracts.CreateDocument` and `ActivityResultContracts.OpenDocument` (Storage Access Framework), so zero additional storage permissions are required.
- **Notifications:** runtime `POST_NOTIFICATIONS` permission on Android 13+ only so the foreground transfer service and completion alerts can notify you.
- **Downloads folder:** supports app-private storage out of the box or user-selected folders via SAF / optional All Files Access when choosing shared storage directories directly.
- **Network:** standard `INTERNET` and network state inspection for metered-data throttling.
- **No contacts, camera, microphone, location, SMS, or call-log access.**

---

## Summary of security defaults

Out of the box on a fresh install:

- Local API bound to `127.0.0.1` (`lan_enabled: false`).
- Strict `Origin` validation (`strict_origin_guard: true`) and CSP (`csp_strict: true`).
- Response signing enabled (`rsa_sign_responses: true`).
- At-rest AES-256-GCM encryption enabled automatically for state JSON files.
- Argon2id (`64 MiB`, `t=3`, `p=4`) enabled for new backup vaults.
- Malware Guard (`malware_guard: true`), header magic scanning (`malware_magic_scan: true`), and `security_protection_level: "normal"` enabled.
- SHA-512 integrity verification (`auto_sha512_verify: true`) enabled.
- SSRF blocking enabled (`allow_lan_indexers: false`, `allow_loopback_indexers: false`).
- VirusTotal hash lookup disabled by default until opted in on Android.
- In-app auto-install of updates disabled by default (`auto_update_install: false`).
- Telemetry and cloud accounts: none exist to turn off.

---

## Cryptographic and limit constants quick-reference

| Constant / parameter | Value | Where enforced |
| --- | --- | --- |
| At-rest envelope marker | `_kyoko_enc: 1`, `alg: "AES-256-GCM"` | Python `security_net.py`, Rust `at_rest.rs` |
| At-rest nonce size | `12` bytes (96 bits, OS CSPRNG) | Python & Rust |
| At-rest master key size | `32` bytes (256 bits) | Python, Rust, `AndroidKeystoreSealer` |
| Android Keystore alias | `kyoko_at_rest_master_wrap_v1` | `AndroidKeystoreSealer.kt` |
| Android sealed blob prefix | `KYOKO-AKS-V1:` | `AndroidKeystoreSealer.kt` |
| Windows DPAPI entropy | `KYOKO-AT-REST-DPAPI-V1` | `app/core/security_net.py` |
| Vault format identifier | `KYOKO-E2EE-VAULT-1` | Python `security.py`, Rust `vault.rs` |
| Vault AAD | `KYOKO-E2EE-V1` | Python & Rust |
| Vault bundle version | `"1.4.0"` | Python `manager_rss.py`, Rust `vault.rs` |
| Vault Argon2id defaults | `65,536 KiB`, `t=3`, `p=4` | Python & Rust |
| Vault Argon2id accepted bounds | `16,384–262,144 KiB`, `t=2–10`, `p=1–8` | Python & Rust |
| Vault PBKDF2 accepted bounds | `100,000–500,000` iterations (default `210,000`) | Python & Rust |
| Vault passphrase minimum | `12` characters | Python, Rust, Android UI |
| Vault max JSON size (Android) | `1,048,576` bytes (1 MB) | Rust `vault.rs`, Kotlin `SettingsSecurityDanger.kt` |
| Max archive scan depth | `32` levels | Rust `scanner.rs` |
| Max tracked IPs (rate/auth) | `4,096` entries | `app/server/http.py` |
| Extension pairing limits | `64` challenges, `32` `kye_` tokens, `60` req/window | `app/server/http.py` |
| Auth failure lockout | `60` seconds | `app/server/http.py` |
