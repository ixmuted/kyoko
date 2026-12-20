# Privacy Policy

**Effective Version:** KYOKO v1.2.0

KYOKO is a local-first, self-hosted BitTorrent workstation. It is designed so that your downloads, settings, search queries, and transfer history remain on your own machine.

---

## 1. Zero Telemetry & Zero Cloud Accounts

- KYOKO does **not** require an account, login, or registration.
- KYOKO does **not** collect, log, sell, or transmit analytics, crash telemetry, usage metrics, or personal identifiers to any developer-operated server.
- All configuration, transfer queues, and history are stored locally in your state directory (`KYOKO_STATE_DIR`, defaulting to `~/.kyoko` or `%LOCALAPPDATA%\KYOKO`).

---

## 2. Local Data Stored on Your Device

Depending on the features you enable, KYOKO stores the following files locally:

- **Settings (`settings.json`)**: Your preferences, speed limits, categories, and privacy configuration.
- **Transfer State & History**: Active queue metadata and completed download records (disabled on exit when **Ephemeral Mode** is enabled).
- **Security Audit Log**: Local log of blocked cross-origin requests or Malware Guard warnings when **Security Audit** is enabled.
- **Downloaded Files**: Saved exclusively to your configured `download_dir` (`KYOKO_WORK_DIR`).

---

## 3. External Network Connections

Because KYOKO is a BitTorrent client, your device makes direct network connections only when performing actions you initiate or enable:

1. **BitTorrent Swarm & Discovery**: Downloading or seeding connects directly to peers, trackers, and (if enabled) DHT, PEX, and LPD networks. By design of the BitTorrent protocol, your public IP address is visible to peers and trackers in the same swarm unless you route traffic through a VPN or SOCKS5/Tor proxy.
2. **Optional Live Tracker Refresh**: When `auto_refresh_trackers` is enabled, KYOKO fetches public tracker lists to improve peer discovery.
3. **Optional Torrent Search & RSS Feeds**: Search queries and RSS polls are sent only to the search endpoints or RSS feeds you explicitly query or configure.
4. **Optional Update Checks**: When `auto_update_check` is enabled, KYOKO queries the GitHub Releases API to check whether a newer version is available. This can be disabled at any time in **Settings → Updates & Version**.
5. **Google Colab Export**: If you run KYOKO inside Google Colab and explicitly enable `auto_drive`, completed files are copied to your own mounted Google Drive.

---

## 4. Built-In Privacy & Security Controls

KYOKO includes dedicated controls under **Settings → Privacy & Security**:

- **Anonymous Mode & Kill Switch**: Reduces identifying client metadata, optionally disables DHT/PEX/LPD, and halts transfers if your bound network interface (`net_interface`) or proxy drops.
- **Proxy & Tor Routing**: Route tracker and peer traffic through a custom HTTP/SOCKS5 proxy (`proxy_url`) or Tor (`tor_socks5_proxy`).
- **Transport Hardening**: Supports required peer protocol encryption (`require_crypto`), HTTPS-only trackers (`https_trackers_only`), DNS-over-HTTPS (`doh_enabled`), and IP blocklists.
- **Local API Protection**: Binds to `127.0.0.1` by default, requires a per-session bearer token, enforces strict `Origin` validation (`strict_origin_guard`) and strict Content Security Policy (`csp_strict`), and signs sensitive responses (`rsa_sign_responses`).
- **Malware & Integrity Protection**: Flags dangerous executable extensions (`malware_guard`), scans file headers (`malware_magic_scan`), and verifies completed downloads with SHA-512 (`auto_sha512_verify`).
- **Encrypted Backups**: Settings exports can be protected with passphrase-based end-to-end encryption (`e2ee_backup_enabled`).

---

## 5. Browser Extension Permissions

The companion browser extension communicates exclusively with your local KYOKO server (`127.0.0.1` / `localhost`) using the port and API token you configure. It does not transmit browsing history or magnet links to any third-party service.

---

## 6. Data Deletion & Control

You have complete control over all local data at any time:

- Enable **Ephemeral Mode** to avoid persisting transfer history across restarts.
- Use **Settings → Danger Zone** to clear history or reset configuration.
- Delete `KYOKO_STATE_DIR` and `KYOKO_WORK_DIR` from your filesystem to remove all local state permanently.
