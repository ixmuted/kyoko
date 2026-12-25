# Kyoko Error Code Reference (`KY-xxxx`)

Every error popup on Web, Browser Extension, and Android displays a concise `KY-xxxx` code so issues can be traced to the exact subsystem immediately.

## 1xxx — Network, DNS, SSRF & Proxy
- `KY-1001`: No internet connection / device offline
- `KY-1002`: Connection or request timed out
- `KY-1003`: Host unreachable / DNS resolution failed
- `KY-1004`: Local Kyoko daemon unreachable / offline
- `KY-1010`: SSRF blocked — non-public / private LAN IP
- `KY-1011`: SSRF blocked — localhost / loopback hostname or IP
- `KY-1012`: SSRF blocked — loopback request targeting Kyoko's own port
- `KY-1013`: SSRF blocked — cloud metadata or `.internal` hostname
- `KY-1014`: SSRF blocked — cross-host redirect from LAN/local custom indexer
- `KY-1015`: SSRF blocked — too many redirects or invalid redirect
- `KY-1016`: Disallowed URL scheme (only `http://` and `https://` permitted)
- `KY-1020`: Proxy Kill-Switch active (transfers blocked/paused)
- `KY-1021`: Invalid or unsupported proxy configuration
- `KY-1022`: SOCKS5 / Tor proxy dependency or connection error
- `KY-1030`: Remote source returned an HTTP error (4xx/5xx)

## 2xxx — Auth, Pairing & Rate/Safety Limits
- `KY-2001`: Unauthorized — missing or invalid RPC auth token
- `KY-2002`: Auth temporarily locked out (too many failed attempts)
- `KY-2003`: Origin / CSRF / Host header validation failed
- `KY-2004`: Extension ECDH / PoP handshake or pairing failed
- `KY-2005`: Extension token scope restricted (master token required)
- `KY-2010`: Search rate limit reached (per-minute)
- `KY-2011`: Daily search safety limit reached
- `KY-2012`: API rate limit reached (HTTP 429)
- `KY-2013`: Active transfer queue limit reached (max 500)
- `KY-2014`: Batch item count limit exceeded (max 200)
- `KY-2015`: Payload, URI, or `.torrent` file size safety limit exceeded

## 3xxx — Validation, Storage, Paths & Security Shield
- `KY-3001`: Empty or missing magnet, URL, or torrent input
- `KY-3002`: Invalid magnet URI or missing infohash
- `KY-3003`: Invalid or corrupted `.torrent` file
- `KY-3004`: Invalid setting value, theme, or time/speed format
- `KY-3010`: Low disk space / insufficient free storage
- `KY-3011`: Maximum storage limit reached
- `KY-3012`: Daily data transfer quota reached
- `KY-3013`: File or folder not found / moved / deleted
- `KY-3014`: Path outside allowed downloads/uploads workspace
- `KY-3015`: Rename or filesystem write/permission error
- `KY-3020`: Malware guard — disguised executable / double extension blocked
- `KY-3021`: Strict shield — executable or installer blocked
- `KY-3022`: Security shield — blocked opening unsafe executable file
- `KY-3023`: Archive / ZIP-bomb or symlink traversal blocked
- `KY-3024`: Vault decryption failed (wrong passphrase or tampered vault)

## 4xxx — Engine, Search, RSS, WebRTC & ZIP
- `KY-4001`: BitTorrent engine initializing or not ready
- `KY-4002`: Transfer handle / job ID not found
- `KY-4003`: Pause, resume, force-start, or recheck action failed
- `KY-4004`: Torrent creation or publishing failed
- `KY-4005`: Tracker update or reannounce failed
- `KY-4006`: ZIP bundle creation failed
- `KY-4007`: Too many files selected for ZIP (max 10,000)
- `KY-4008`: WebRTC / WebTorrent browser engine error
- `KY-4009`: Custom search source or RSS feed error
- `KY-4010`: No installed app can open this file (Android)

## 5xxx — Updater, Integrity & Power
- `KY-5001`: Update refused — untrusted update URL
- `KY-5002`: Update refused — missing SHA-256 checksum
- `KY-5003`: Update refused — SHA-256 checksum verification failed
- `KY-5004`: Overlay integrity verification failed (`overlay_manifest.json`)
- `KY-5005`: In-app updates disabled on current platform (e.g. Google Colab)
- `KY-5006`: Battery pause threshold active
- `KY-9000`: General / unclassified error
