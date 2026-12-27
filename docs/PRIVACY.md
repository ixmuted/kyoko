# Privacy and security

Applies to **Kyoko v1.4.0**.

Kyoko runs locally without accounts, cloud sync, or telemetry. Downloads, settings, bookmarks, search queries, and transfer history stay on your device unless you explicitly send a query or connect to a BitTorrent swarm.

## Data stored locally

State files live under `KYOKO_STATE_DIR` (default `~/.kyoko` on Linux/macOS, `%LOCALAPPDATA%\KYOKO` on Windows, and app-private internal storage on Android). Downloaded files are saved to `download_dir` (`KYOKO_WORK_DIR`).

- `settings.json` stores preferences, speed limits, categories, search sources, RSS feeds, and privacy rules.
- `history.json` stores past transfers and bookmarks (`status: "bookmarked"`).
- `uploads.json` stores metadata for torrents created from local files.
- `search_history.json` stores recent search queries (skipped when Ephemeral mode is enabled).
- `queue.json` stores active and queued transfer state.
- `shortcuts.json` (Web/Desktop only) stores keyboard shortcuts.
- `daily_usage.json` (Web/Desktop only) tracks daily transfer counters.

These JSON files are encrypted at rest with AES-256-GCM using a fresh 96-bit nonce per write, a 256-bit local master key, and file-context associated data (AAD) so ciphertext cannot be swapped across files. Legacy plaintext JSON files migrate automatically on read.

Key storage by platform:

- **Android:** master key is sealed by Android Keystore.
- **Windows:** master key is sealed with DPAPI.
- **Linux/macOS:** master key is stored in a `0600` file inside the state directory (`security/keys/.kyoko_aes256.key`).

## Encrypted backup vaults

Manual backups (`kyoko-backup.enc.json`) are encrypted end-to-end with AES-256-GCM and an Argon2id key derived from your passphrase (minimum 12 characters). Older PBKDF2-HMAC-SHA512 (210,000 iterations) vaults still decrypt.

- Vaults contain `settings`, `history` (including bookmarks, capped at 500 entries), `uploads` metadata, and `shortcuts` (Web/Desktop only). Active queues, search history, `.torrent` files, and downloaded media are not included.
- On Android, backup export and restore use the Storage Access Framework directly without copying vault contents to the clipboard and require no storage permissions. Reads are capped at 1 MB.
- Logs and surfaced errors pass through redaction to strip proxy credentials, proxy URLs, search queries, and API tokens.

## External network traffic

Kyoko only opens outbound connections for features you use or enable:

1. **BitTorrent peers, trackers, and discovery.** Downloading or seeding connects to peers, trackers, and (when enabled) DHT, PEX, and LPD. By design of the BitTorrent protocol, peers and trackers see your IP address unless you route traffic through a VPN or proxy.
2. **Tracker list refresh.** When `auto_refresh_trackers` is enabled, Kyoko fetches public tracker lists.
3. **Search and RSS.** Search queries and RSS polls are sent only to the search endpoints or feed URLs you query or configure. In **Look for it** fallback mode, clicking the button opens your device's default search engine (Android) or Google Search in a new tab with `noopener,noreferrer` (Web).
4. **Update checks.** When `auto_update_check` is enabled, Kyoko queries the GitHub Releases API. Disable it under **Settings → About & Updates** (Desktop/Web) or **Settings → About** (Android).
5. **Google Colab Drive export.** If you run in Colab and turn on `auto_drive`, finished downloads are copied to your mounted Google Drive.

## Security controls

- **Network privacy:** Anonymous mode, kill switch (`privacy_kill_switch`), SOCKS5/Tor routing (`socks5h://` prevents DNS leaks), interface binding (`net_interface`), required peer encryption (`require_crypto`), HTTPS-only trackers, DNS-over-HTTPS, and IP blocklists.
- **Local API hardening:** Binds to `127.0.0.1` by default, requires a session bearer token, enforces `Origin` validation and strict CSP headers, rate-limits search/API endpoints, and optionally signs responses.
- **SSRF protection:** Blocks private LAN, loopback, link-local, and cloud metadata endpoints for search/feed fetches unless explicitly allowed via `allow_lan_indexers` or `allow_loopback_indexers`.
- **File safety:** Flags suspicious executable extensions, inspects file magic bytes, computes SHA-512 checksums on demand/completion, blocks unsafe executables from opening directly on Android, and guards ZIP exports against symlink traversal.

## Browser extension

The Manifest V3 extension talks only to your configured local Kyoko address (`127.0.0.1` / `localhost`) with your API token. It does not send browsing history or magnet links to external servers.

## Deleting data

- Enable **Ephemeral mode** to avoid writing search history and persistent history updates.
- Use **Settings → Danger Zone** to reset settings, clear downloaded files, delete all user data, or run **Panic wipe** (erases history, searches, uploads metadata, temporary archives, and logs).
- Delete `KYOKO_STATE_DIR` and `KYOKO_WORK_DIR` (or uninstall the app on Android) to remove all remaining local files.
