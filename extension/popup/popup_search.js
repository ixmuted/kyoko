"use strict";

const $ = (id) => document.getElementById(id);
const Icons = window.KyokoIcons;
const mk = (tag, cls, text) => {
  const el = document.createElement(tag);
  if (cls) el.className = cls;
  if (text != null) el.textContent = text;
  return el;
};

const MAX_TORRENT_FILE_BYTES = 10 * 1024 * 1024;
const MAX_PAIR_BACKOFF_MS = 30000;

function isValidPort(val) {
  const n = Number(val);
  return Number.isInteger(n) && n >= 1024 && n <= 65535;
}

function normalizePort(val) {
  return isValidPort(val) ? Number(val) : 6888;
}

function parseRpcEndpoint(raw) {
  const s = String(raw || "").trim();
  if (!s) return { ok: false, error: "Enter a local port (e.g. 6888) or RPC URL (e.g. http://127.0.0.1:6888)" };
  if (/^\d+$/.test(s)) {
    const p = Number(s);
    if (!isValidPort(p)) return { ok: false, error: "Port must be between 1024 and 65535" };
    return { ok: true, port: p, baseUrl: `http://127.0.0.1:${p}` };
  }
  const withProto = /^https?:\/\//i.test(s) ? s : `http://${s}`;
  try {
    const u = new URL(withProto);
    if (u.protocol !== "http:" && u.protocol !== "https:") {
      return { ok: false, error: "RPC URL must use http:// or https://" };
    }
    const host = (u.hostname || "").toLowerCase();
    if (host !== "127.0.0.1" && host !== "localhost") {
      return { ok: false, error: "Only local loopback RPC endpoints (127.0.0.1 or localhost) are allowed" };
    }
    const p = u.port ? Number(u.port) : 6888;
    if (!isValidPort(p)) return { ok: false, error: "Port must be between 1024 and 65535" };
    return { ok: true, port: p, baseUrl: `${u.protocol}//${host}:${p}` };
  } catch (_e) {
    return { ok: false, error: "Invalid RPC endpoint — use 6888 or http://127.0.0.1:6888" };
  }
}

function formatRpcDisplay(port, rpcBaseUrl) {
  const p = normalizePort(port);
  const base = String(rpcBaseUrl || "").trim().replace(/\/+$/, "");
  if (!base || base === `http://127.0.0.1:${p}`) return String(p);
  return base;
}

function isValidInfoHash(h) {
  const s = String(h || "").trim();
  return /^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64}|[A-Za-z2-7]{32})$/.test(s);
}

function buildMagnetFromHash(h, dn) {
  const clean = String(h || "").trim().toLowerCase();
  if (!isValidInfoHash(clean)) return "";
  const xt = /^[0-9a-f]{64}$/.test(clean) ? `urn:btmh:1220${clean}` : `urn:btih:${clean}`;
  return dn ? `magnet:?xt=${xt}&dn=${encodeURIComponent(dn)}` : `magnet:?xt=${xt}`;
}

function isSafeTorrentUrl(raw) {
  const s = String(raw || "").trim();
  if (!s || s.length > 16384) return false;
  if (/^magnet:\?/i.test(s)) return true;
  if (/^https?:\/\//i.test(s)) {
    try {
      const u = new URL(s);
      return u.protocol === "http:" || u.protocol === "https:";
    } catch (_e) {
      return false;
    }
  }
  return false;
}

function itemDedupeKey(item) {
  if (!item) return "";
  const h = String(item.info_hash || "").trim().toLowerCase();
  if (isValidInfoHash(h)) return h;
  return String(item.magnet || "").trim();
}

const state = {
  port: 6888, rpcBaseUrl: "http://127.0.0.1:6888", token: "", manualToken: false, engineMode: "auto", theme: "system",
  autoIntercept: false, online: false, localItems: [], webrtcQueue: [],
  pollTimer: null, pollInFlight: false, confirmRmId: null, confirmRmTimer: null,
  addedMagnets: new Set(), searchTimer: null,
  pairingInFlight: false, pairFailCount: 0, pairBackoffUntil: 0,
  searchSeq: 0, pendingOfflineSearch: false,
  searchQuery: "", searchPage: 1, searchItems: [], searchHasMore: false, searchUsingHub: false,
  activeTab: "queue", lastMainTab: "queue",
};

let toastTimer = null;
function kyokoErrorCode(msg, explicit) {
  if (explicit != null) {
    var ex = String(explicit).trim().match(/^(?:ERROR:\s*)?(\d{6})$/i);
    if (ex) return 'ERROR: ' + ex[1];
  }
  var s = String(msg || '').toLowerCase();
  var inlineCode = s.match(/\berror:\s*(\d{6})\b/i);
  if (inlineCode) return 'ERROR: ' + inlineCode[1];
  if (/daemon/.test(s)) return 'ERROR: 100004';
  if (/localhost hostname|loopback|127\.0\.0\.1|::1/.test(s)) return 'ERROR: 100011';
  if (/own port|self-referential port/.test(s)) return 'ERROR: 100012';
  if (/cloud metadata|169\.254\.169\.254|link-local|internal hostname|\.internal\b/.test(s)) return 'ERROR: 100013';
  if (/cross-host redirect/.test(s)) return 'ERROR: 100014';
  if (/too many redirects|redirect missing|invalid redirect/.test(s)) return 'ERROR: 100015';
  if (/only http:\/\/ and https:\/\/|unsupported scheme|unsafe scheme/.test(s)) return 'ERROR: 100016';
  if (/kill.?switch/.test(s)) return 'ERROR: 100020';
  if (/socks|pysocks|tor proxy|tor /.test(s)) return 'ERROR: 100022';
  if (/certificate verify failed|ssl cert|invalid certificate|self-signed/.test(s)) return 'ERROR: 100031';
  if (/tls handshake|ssl handshake|handshake failure/.test(s)) return 'ERROR: 100032';
  if (/http 404|404 not found/.test(s)) return 'ERROR: 100033';
  if (/http 408|request timeout/.test(s)) return 'ERROR: 100034';
  if (/http 500|internal server error/.test(s)) return 'ERROR: 100035';
  if (/http 502|bad gateway/.test(s)) return 'ERROR: 100036';
  if (/http 503|service unavailable/.test(s)) return 'ERROR: 100037';
  if (/http 504|gateway timeout/.test(s)) return 'ERROR: 100038';
  if (/connection refused|econnrefused/.test(s)) return 'ERROR: 100039';
  if (/connection reset|econnreset/.test(s)) return 'ERROR: 100040';
  if (/broken pipe|epipe/.test(s)) return 'ERROR: 100041';
  if (/ipv6 unavailable|ipv6 not supported|address family not supported/.test(s)) return 'ERROR: 100042';
  if (/dual-stack.*fail|ipv4 fallback failed/.test(s)) return 'ERROR: 100043';
  if (/utp.*bind|udp.*bind.*fail/.test(s)) return 'ERROR: 100044';
  if (/utp.*proxy|utp.*disabled.*anon|utp.*leak/.test(s)) return 'ERROR: 100045';
  if (/utp.*timeout|utp.*handshake/.test(s)) return 'ERROR: 100046';
  if (/webseed.*https|web seed.*https|insecure webseed/.test(s)) return 'ERROR: 100047';
  if (/webseed.*ssrf|webseed.*private|web seed.*blocked/.test(s)) return 'ERROR: 100048';
  if (/webseed.*credential|webseed.*username|webseed.*password/.test(s)) return 'ERROR: 100049';
  if (/too many webseeds|webseed.*limit/.test(s)) return 'ERROR: 100050';
  if (/webseed.*unreachable|webseed.*fail/.test(s)) return 'ERROR: 100051';
  if (/webseed.*hash|webseed.*corrupt/.test(s)) return 'ERROR: 100052';
  if (/upnp.*discover|no upnp gateway|igd not found/.test(s)) return 'ERROR: 100053';
  if (/upnp.*reject|upnp.*mapping.*fail/.test(s)) return 'ERROR: 100054';
  if (/nat-?pmp/.test(s)) return 'ERROR: 100055';
  if (/dht.*bootstrap|dht.*init/.test(s)) return 'ERROR: 100056';
  if (/dht.*anonymous|dht disabled/.test(s)) return 'ERROR: 100057';
  if (/lpd.*anonymous|lsd.*disabled/.test(s)) return 'ERROR: 100058';
  if (/pex.*private|private torrent.*pex/.test(s)) return 'ERROR: 100059';
  if (/doh.*fail|dns-over-https/.test(s)) return 'ERROR: 100060';
  if (/dns rebind|rebind/.test(s)) return 'ERROR: 100061';
  if (/net_interface|interface.*bind|no such device/.test(s)) return 'ERROR: 100062';
  if (/407|proxy auth/.test(s)) return 'ERROR: 100063';
  if (/dns leak|remote dns/.test(s)) return 'ERROR: 100064';
  if (/address already in use|eaddrinuse|port.*in use/.test(s)) return 'ERROR: 100065';
  if (/too many failed|locked out|wait \d+s/.test(s)) return 'ERROR: 200002';
  if (/origin|csrf|host header/.test(s)) return 'ERROR: 200003';
  if (/handshake|pairing|pair/.test(s)) return 'ERROR: 200004';
  if (/extension token|master token|scope/.test(s)) return 'ERROR: 200005';
  if (/search rate limit/.test(s)) return 'ERROR: 200010';
  if (/daily search/.test(s)) return 'ERROR: 200011';
  if (/active queue limit/.test(s)) return 'ERROR: 200013';
  if (/too many (files|items|torrent files) in one batch/.test(s)) return 'ERROR: 200014';
  if (/session.*expired|token expired/.test(s)) return 'ERROR: 200016';
  if (/token revoked|revoked token/.test(s)) return 'ERROR: 200017';
  if (/max.*extension tokens|32 active tokens/.test(s)) return 'ERROR: 200018';
  if (/missing.*token|x-kyoko-token/.test(s)) return 'ERROR: 200019';
  if (/invalid host|disallowed host/.test(s)) return 'ERROR: 200020';
  if (/lan.*disabled|lan_enabled/.test(s)) return 'ERROR: 200021';
  if (/not in.*allowlist|lan_allowed_ips|ip not allowed/.test(s)) return 'ERROR: 200022';
  if (/lan.*tls.*cert|tls certificate.*missing/.test(s)) return 'ERROR: 200023';
  if (/tls.*key.*unreadable|private key.*fail/.test(s)) return 'ERROR: 200024';
  if (/nonce expired|pairing.*expired/.test(s)) return 'ERROR: 200025';
  if (/pairing.*signature|hmac.*mismatch/.test(s)) return 'ERROR: 200026';
  if (/daily api|api.*daily.*limit/.test(s)) return 'ERROR: 200027';
  if (/burst.*limit|slow down/.test(s)) return 'ERROR: 200028';
  if (/concurrent upload|too many uploads/.test(s)) return 'ERROR: 200029';
  if (/concurrent search|search already running/.test(s)) return 'ERROR: 200030';
  if (/daily data.*cap|daily data.*reached/.test(s)) return 'ERROR: 200031';
  if (/storage quota|max_storage_limit.*reached/.test(s)) return 'ERROR: 200032';
  if (/invalid.*speed|invalid.*bandwidth|speed limit/.test(s)) return 'ERROR: 200033';
  if (/alt.*schedule|schedule.*time/.test(s)) return 'ERROR: 200034';
  if (/invalid.*api key|api key.*format/.test(s)) return 'ERROR: 200035';
  if (/virustotal.*quota|virustotal.*429/.test(s)) return 'ERROR: 200036';
  if (/malwarebazaar.*auth|malwarebazaar.*401/.test(s)) return 'ERROR: 200037';
  if (/colab.*auth|colab.*proxy/.test(s)) return 'ERROR: 200038';
  if (/webhook.*auth|webhook.*401/.test(s)) return 'ERROR: 200039';
  if (/token.*rotat/.test(s)) return 'ERROR: 200040';
  if (/read-only scope|write not permitted/.test(s)) return 'ERROR: 200041';
  if (/malformed json|invalid json|json decode/.test(s)) return 'ERROR: 200042';
  if (/json.*depth|nesting depth/.test(s)) return 'ERROR: 200043';
  if (/json.*node|too many json/.test(s)) return 'ERROR: 200044';
  if (/header.*too large|431/.test(s)) return 'ERROR: 200045';
  if (/405|method not allowed/.test(s)) return 'ERROR: 200046';
  if (/provide at least|enter a url|empty url|select a local/.test(s)) return 'ERROR: 300001';
  if (/invalid category|category.*name/.test(s)) return 'ERROR: 300005';
  if (/max.*storage limit|storage limit/.test(s)) return 'ERROR: 300011';
  if (/daily data/.test(s)) return 'ERROR: 300012';
  if (/outside allowed|must be inside|outside download workspace/.test(s)) return 'ERROR: 300014';
  if (/strict protection blocked/.test(s)) return 'ERROR: 300021';
  if (/blocked opening.*unsafe executable/.test(s)) return 'ERROR: 300022';
  if (/zip.?bomb|symlink|traversal/.test(s)) return 'ERROR: 300023';
  if (/infohash.*length|invalid hash length/.test(s)) return 'ERROR: 300025';
  if (/base32.*invalid|invalid base32/.test(s)) return 'ERROR: 300026';
  if (/btmh.*invalid|invalid.*multihash/.test(s)) return 'ERROR: 300027';
  if (/pure.*v2.*not.*support|btv2.*unsupported|bep 52.*unsupported/.test(s)) return 'ERROR: 300028';
  if (/invalid bencode|bencode.*syntax|unterminated (list|dict)/.test(s)) return 'ERROR: 300029';
  if (/non-canonical bencode|non-canonical string/.test(s)) return 'ERROR: 300030';
  if (/strictly sorted|duplicate.*key|unsorted.*dict/.test(s)) return 'ERROR: 300031';
  if (/bencode.*depth/.test(s)) return 'ERROR: 300032';
  if (/trailing bytes/.test(s)) return 'ERROR: 300033';
  if (/infohash.*mismatch|digest.*mismatch/.test(s)) return 'ERROR: 300034';
  if (/null byte|\\x00/.test(s)) return 'ERROR: 300035';
  if (/bidi|bidirectional|rtlo/.test(s)) return 'ERROR: 300036';
  if (/reserved.*name|reserved filename/.test(s)) return 'ERROR: 300037';
  if (/hidden files and folders are blocked|dotfile/.test(s)) return 'ERROR: 300038';
  if (/state directory is blocked|state dir/.test(s)) return 'ERROR: 300039';
  if (/root escape|escapes.*root/.test(s)) return 'ERROR: 300040';
  if (/read-only file system|erofs/.test(s)) return 'ERROR: 300041';
  if (/file.*locked|sharing violation|ebusy/.test(s)) return 'ERROR: 300042';
  if (/i\/o error|read error|eio/.test(s)) return 'ERROR: 300043';
  if (/write error|failed writing/.test(s)) return 'ERROR: 300044';
  if (/pre-?allocat|fallocate/.test(s)) return 'ERROR: 300045';
  if (/partial.*missing|missing.*disk/.test(s)) return 'ERROR: 300046';
  if (/magic.?byte|spoofed extension|disguised executable/.test(s)) return 'ERROR: 300047';
  if (/disguised archive|polyglot/.test(s)) return 'ERROR: 300048';
  if (/double extension/.test(s)) return 'ERROR: 300049';
  if (/script payload|shebang/.test(s)) return 'ERROR: 300050';
  if (/deep content scan|threat detected/.test(s)) return 'ERROR: 300051';
  if (/reputation match|flagged by virustotal|flagged by malwarebazaar/.test(s)) return 'ERROR: 300052';
  if (/blocked extension|blocked_extensions/.test(s)) return 'ERROR: 300053';
  if (/unsupported vault|unknown vault format/.test(s)) return 'ERROR: 300054';
  if (/aad.*mismatch|context mismatch/.test(s)) return 'ERROR: 300055';
  if (/kdf.*bound|argon2.*bound|pbkdf2.*bound/.test(s)) return 'ERROR: 300056';
  if (/sha-?512.*mismatch|vault.*integrity/.test(s)) return 'ERROR: 300057';
  if (/vault.*corrupt|vault.*truncat/.test(s)) return 'ERROR: 300058';
  if (/key derivation|argon2.*fail|pbkdf2.*fail/.test(s)) return 'ERROR: 300059';
  if (/no valid.*items|batch.*empty/.test(s)) return 'ERROR: 300060';
  if (/timed out fetching torrent metadata|metadata.*timed? out|fetching.*metadata.*timeout/.test(s)) return 'ERROR: 400012';
  if (/initializing|not ready/.test(s)) return 'ERROR: 400001';
  if (/handle not found|job not found|transfer not found/.test(s)) return 'ERROR: 400002';
  if (/too many (items|paths) selected for zip|10,?000/.test(s)) return 'ERROR: 400007';
  if (/no app can open/.test(s)) return 'ERROR: 400010';
  if (/google drive|drive upload|drive is not connected/.test(s)) return 'ERROR: 400011';
  if (/no peers|0 peers|no seeders/.test(s)) return 'ERROR: 400013';
  if (/tracker.*failure|tracker returned error/.test(s)) return 'ERROR: 400014';
  if (/all trackers.*failed|no working tracker/.test(s)) return 'ERROR: 400015';
  if (/peer handshake|protocol error/.test(s)) return 'ERROR: 400016';
  if (/encryption required|require_crypto/.test(s)) return 'ERROR: 400017';
  if (/already in queue/.test(s)) return 'ERROR: 400018';
  if (/already on disk|dedupe/.test(s)) return 'ERROR: 400019';
  if (/piece.*hash.*fail|hash check fail/.test(s)) return 'ERROR: 400020';
  if (/recheck.*fail/.test(s)) return 'ERROR: 400021';
  if (/invalid file index|select-file/.test(s)) return 'ERROR: 400022';
  if (/select at least one file/.test(s)) return 'ERROR: 400023';
  if (/sequential.*unsupported/.test(s)) return 'ERROR: 400024';
  if (/super-?seeding.*unsupported/.test(s)) return 'ERROR: 400025';
  if (/engine restart failed|session restart/.test(s)) return 'ERROR: 400026';
  if (/shutdown.*timeout/.test(s)) return 'ERROR: 400027';
  if (/libtorrent.*init|libtorrent.*import/.test(s)) return 'ERROR: 400028';
  if (/aria2.*rpc|aria2\./.test(s)) return 'ERROR: 400029';
  if (/aria2.*exit|aria2.*stopped/.test(s)) return 'ERROR: 400030';
  if (/rqbit.*init|session::new/.test(s)) return 'ERROR: 400031';
  if (/fastresume.*corrupt/.test(s)) return 'ERROR: 400032';
  if (/queue.*corrupt|settings\.json\.corrupt/.test(s)) return 'ERROR: 400033';
  if (/restore.*partial|could not restore/.test(s)) return 'ERROR: 400034';
  if (/archiving cancelled/.test(s)) return 'ERROR: 400035';
  if (/decompression.*limit|gzip.*limit|bomb/.test(s)) return 'ERROR: 400036';
  if (/zip.*64 gb|zip.*size.*limit/.test(s)) return 'ERROR: 400037';
  if (/zip.*write.*fail/.test(s)) return 'ERROR: 400038';
  if (/drive.*not mounted|mount.*drive/.test(s)) return 'ERROR: 400039';
  if (/drive upload cancelled/.test(s)) return 'ERROR: 400040';
  if (/insufficient drive storage/.test(s)) return 'ERROR: 400041';
  if (/wss:\/\/.*disconnect|webrtc.*tracker/.test(s)) return 'ERROR: 400042';
  if (/rtcpeerconnection|ice.*fail/.test(s)) return 'ERROR: 400043';
  if (/webrtc mode is enabled/.test(s)) return 'ERROR: 400044';
  if (/search query.*empty|search query.*too long/.test(s)) return 'ERROR: 400045';
  if (/indexer.*timed? out/.test(s)) return 'ERROR: 400046';
  if (/indexer.*parse|malformed.*results/.test(s)) return 'ERROR: 400047';
  if (/rss.*parse|invalid.*feed|xml.*error/.test(s)) return 'ERROR: 400048';
  if (/too many rss|rss.*limit/.test(s)) return 'ERROR: 400049';
  if (/rss.*poll.*fail/.test(s)) return 'ERROR: 400050';
  if (/regex.*error|invalid regular expression/.test(s)) return 'ERROR: 400051';
  if (/no source uri/.test(s)) return 'ERROR: 400052';
  if (/untrusted update url/.test(s)) return 'ERROR: 500001';
  if (/missing sha-?256/.test(s)) return 'ERROR: 500002';
  if (/checksum.*fail|sha-?256.*fail/.test(s)) return 'ERROR: 500003';
  if (/in-app updates are disabled|colab/.test(s)) return 'ERROR: 500005';
  if (/apk.*signature|signing.*mismatch/.test(s)) return 'ERROR: 500007';
  if (/tamper/.test(s)) return 'ERROR: 500008';
  if (/release.*unavailable|no releases found/.test(s)) return 'ERROR: 500009';
  if (/github.*rate limit/.test(s)) return 'ERROR: 500010';
  if (/update.*interrupt|download.*aborted/.test(s)) return 'ERROR: 500011';
  if (/update.*corrupt|bad zip file/.test(s)) return 'ERROR: 500012';
  if (/overlay_manifest\.json.*missing/.test(s)) return 'ERROR: 500013';
  if (/overlay.*escape|overlay.*traversal/.test(s)) return 'ERROR: 500014';
  if (/rollback.*fail/.test(s)) return 'ERROR: 500015';
  if (/storage permission|manage_external_storage/.test(s)) return 'ERROR: 500016';
  if (/notification permission|post_notifications/.test(s)) return 'ERROR: 500017';
  if (/foreground service|background.*restrict/.test(s)) return 'ERROR: 500018';
  if (/battery saver/.test(s)) return 'ERROR: 500019';
  if (/metered/.test(s)) return 'ERROR: 500020';
  if (/thermal/.test(s)) return 'ERROR: 500021';
  if (/out of memory|oom|low memory/.test(s)) return 'ERROR: 500022';
  if (/uniffi|native library|unsatisfiedlinkerror/.test(s)) return 'ERROR: 500023';
  if (/worker cancelled|coroutine.*cancel/.test(s)) return 'ERROR: 500024';
  if (/copy failed|clipboard/.test(s)) return 'ERROR: 500025';
  if (/qr.*fail|qr.*too long/.test(s)) return 'ERROR: 500026';
  if (/share intent|could not read shared/.test(s)) return 'ERROR: 500027';
  if (/content:\/\/|content uri/.test(s)) return 'ERROR: 500028';
  if (/saf.*permission|persisted uri/.test(s)) return 'ERROR: 500029';
  if (/file picker.*unavailable|tkinter/.test(s)) return 'ERROR: 500030';
  if (/browser.*open.*fail|xdg-open/.test(s)) return 'ERROR: 500031';
  if (/reveal.*fail|open folder.*fail/.test(s)) return 'ERROR: 500032';
  if (/lock.*timeout|mutex.*poison/.test(s)) return 'ERROR: 500033';
  if (/clock skew|system time/.test(s)) return 'ERROR: 500034';
  if (/path not found|source.*not found/.test(s)) return 'ERROR: 600001';
  if (/refusing to build torrent from a symbolic link/.test(s)) return 'ERROR: 600002';
  if (/no files to package|directory is empty|empty folder/.test(s)) return 'ERROR: 600003';
  if (/invalid piece|piece_length/.test(s)) return 'ERROR: 600004';
  if (/hashing failed|sha1.*read.*fail/.test(s)) return 'ERROR: 600005';
  if (/hashing cancelled/.test(s)) return 'ERROR: 600006';
  if (/bencode.*write|serialize.*torrent/.test(s)) return 'ERROR: 600007';
  if (/write.*\.torrent|save.*\.torrent/.test(s)) return 'ERROR: 600008';
  if (/invalid.*torrent name/.test(s)) return 'ERROR: 600009';
  if (/no valid trackers/.test(s)) return 'ERROR: 600010';
  if (/invalid tracker/.test(s)) return 'ERROR: 600011';
  if (/invalid webseed|invalid web seed/.test(s)) return 'ERROR: 600012';
  if (/invalid.*batch|batch_id/.test(s)) return 'ERROR: 600013';
  if (/batch.*expired|staging.*expired/.test(s)) return 'ERROR: 600014';
  if (/batch.*missing|no staged files/.test(s)) return 'ERROR: 600015';
  if (/chunk.*write|upload failed \(5/.test(s)) return 'ERROR: 600016';
  if (/upload timed out|upload interrupted/.test(s)) return 'ERROR: 600017';
  if (/batch exceeds 2 gb/.test(s)) return 'ERROR: 600018';
  if (/up to 200 files per batch/.test(s)) return 'ERROR: 600019';
  if (/published torrent not found|upload.*not found/.test(s)) return 'ERROR: 600020';
  if (/rename failed/.test(s)) return 'ERROR: 600021';
  if (/could not remove|delete.*upload.*fail/.test(s)) return 'ERROR: 600022';
  if (/start seeding.*fail|could not seed/.test(s)) return 'ERROR: 600023';
  if (/stop seeding.*fail/.test(s)) return 'ERROR: 600024';
  if (/source.*missing|seed.*source/.test(s)) return 'ERROR: 600025';
  if (/seed.*timer|seed_time/.test(s)) return 'ERROR: 600026';
  if (/seed ratio.*reached/.test(s)) return 'ERROR: 600027';
  if (/private torrent.*tracker/.test(s)) return 'ERROR: 600028';
  if (/preview.*unsupported|cannot preview/.test(s)) return 'ERROR: 600029';
  if (/416|range not satisfiable/.test(s)) return 'ERROR: 600030';
  if (/external file.*delete|failed.*deleting.*files/.test(s)) return 'ERROR: 600031';
  if (/no internet|offline|network is unreachable/.test(s)) return 'ERROR: 100001';
  if (/timed? out|timeout/.test(s)) return 'ERROR: 100002';
  if (/resolve|dns|unreachable|failed to fetch|network error/.test(s)) return 'ERROR: 100003';
  if (/ssrf|non-public|\.local hostname|private ip|lan address/.test(s)) return 'ERROR: 100010';
  if (/proxy/.test(s)) return 'ERROR: 100021';
  if (/returned http \d{3}/.test(s)) return 'ERROR: 100030';
  if (/unauthor|invalid.*token|401|403|forbidden/.test(s)) return 'ERROR: 200001';
  if (/rate limit|too many requests|429/.test(s)) return 'ERROR: 200012';
  if (/too large|exceeds|safety limit|64 mb|2 gb|length limit/.test(s)) return 'ERROR: 200015';
  if (/unrecognized input|invalid magnet|invalid infohash|magnet|infohash/.test(s)) return 'ERROR: 300002';
  if (/invalid.*torrent|corrupt.*torrent|corrupt/.test(s)) return 'ERROR: 300003';
  if (/invalid (value|theme|url)|24-hour time/.test(s)) return 'ERROR: 300004';
  if (/not enough storage|low storage|insufficient.*storage|disk.*full|no space|space/.test(s)) return 'ERROR: 300010';
  if (/not found|moved or deleted|no existing files/.test(s)) return 'ERROR: 300013';
  if (/rename|permission denied|read-only|cannot write/.test(s)) return 'ERROR: 300015';
  if (/malware|disguised|lure|security shield|suspicious executable/.test(s)) return 'ERROR: 300020';
  if (/decryption failed|passphrase|vault/.test(s)) return 'ERROR: 300024';
  if (/cannot be paused|cannot be resumed|pause|resume|recheck|force start/.test(s)) return 'ERROR: 400003';
  if (/torrent creation|could not create torrent|publish/.test(s)) return 'ERROR: 400004';
  if (/tracker|reannounce/.test(s)) return 'ERROR: 400005';
  if (/archive error|zip.*error|zip/.test(s)) return 'ERROR: 400006';
  if (/webrtc|webtorrent/.test(s)) return 'ERROR: 400008';
  if (/custom search|rss|invalid regex/.test(s)) return 'ERROR: 400009';
  if (/overlay/.test(s)) return 'ERROR: 500004';
  if (/low battery|battery/.test(s)) return 'ERROR: 500006';
  return 'ERROR: 900000';
}

function showToast(msg, kind) {
  const el = $("toast"), ico = $("toastIco"), codeEl = $("toastCode"), closeBtn = $("toastClose");
  el.classList.remove("is-ok", "is-err");
  el.setAttribute("role", kind === "err" ? "alert" : "status");
  if (kind === "ok") { el.classList.add("is-ok"); Icons.mountIcon(ico, "check-circle", 14); }
  else if (kind === "err") { el.classList.add("is-err"); Icons.mountIcon(ico, "alert-circle", 14); }
  else ico.textContent = "";
  if (codeEl) {
    if (kind === "err") { codeEl.textContent = kyokoErrorCode(msg); codeEl.hidden = false; }
    else { codeEl.textContent = ""; codeEl.hidden = true; }
  }
  if (closeBtn) {
    closeBtn.hidden = kind !== "err";
    closeBtn.onclick = () => { clearTimeout(toastTimer); el.classList.remove("is-show"); };
  }
  $("toastMsg").textContent = msg;
  el.classList.add("is-show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => el.classList.remove("is-show"), kind === "err" ? 6500 : 2400);
}

function friendlyError(err, fallback) {
  const raw = String((err && err.message) || err || "").trim();
  if (navigator.onLine === false) return "No internet connection — will resume automatically when online.";
  if (!raw) return fallback || "Something went wrong.";
  if (/failed to fetch|networkerror|load failed|err_internet|err_name_not_resolved/i.test(raw)) {
    return "Network unavailable — please check your connection.";
  }
  if (/timeout|aborted/i.test(raw)) return "Request timed out — please try again.";
  return raw;
}

function fmtSpeed(bps) {
  const n = Number(bps) || 0;
  if (n < 1024) return `${Math.round(n)} B/s`;
  return n < 1048576 ? `${(n / 1024).toFixed(1)} KB/s` : `${(n / 1048576).toFixed(2)} MB/s`;
}

function fmtSize(sz) {
  if (typeof sz === "string") {
    const trimmed = sz.trim();
    if (trimmed && !/^\d+(?:\.\d+)?$/.test(trimmed)) return trimmed;
  }
  const n = Number(sz) || 0;
  if (n <= 0) return "--";
  const units = ["B", "KB", "MB", "GB", "TB"];
  let v = n, i = 0;
  while (v >= 1024 && i < units.length - 1) { v /= 1024; i += 1; }
  return `${v.toFixed(i >= 3 ? 2 : 1)} ${units[i]}`;
}

async function copyWithFeedback(text, btn, label) {
  if (!text) { showToast(`No ${label} available`, "err"); return; }
  try {
    await navigator.clipboard.writeText(text);
    showToast(`Copied ${label}`, "ok");
    if (btn) {
      btn.classList.add("is-ok");
      Icons.mountIcon(btn, "check", 14);
      setTimeout(() => { btn.classList.remove("is-ok"); Icons.mountIcon(btn, "copy", 14); }, 1400);
    }
  } catch (_e) { showToast("Clipboard blocked", "err"); }
}

async function hubRequest(path, payload, timeoutMs = 5500) {
  if (typeof chrome !== "undefined" && chrome.runtime && chrome.runtime.sendMessage && (!state.token || state.token.startsWith("kye_"))) {
    const resp = await chrome.runtime.sendMessage({ type: "HUB_REQUEST", path, payload: payload || {}, timeoutMs });
    if (resp && resp.ok) return resp.data || {};
    const err = new Error((resp && resp.error) || "Hub unreachable");
    if (resp && resp.status) err.status = resp.status;
    throw err;
  }
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  const base = String(state.rpcBaseUrl || `http://127.0.0.1:${normalizePort(state.port)}`).replace(/\/+$/, "");
  try {
    const res = await fetch(`${base}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...(state.token ? { "X-Kyoko-Token": state.token } : {}) },
      body: JSON.stringify(payload || {}),
      signal: ctrl.signal,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok || data.ok === false) {
      const err = new Error(data.error || `Hub error (${res.status})`);
      err.status = res.status;
      throw err;
    }
    return data;
  } finally {
    clearTimeout(timer);
  }
}

const HubAPI = {
  poll: () => hubRequest("/api/poll", {}),
  add: (payload) => hubRequest("/api/add", payload, 15000),
  controlJob: (jobId, action) => hubRequest("/api/action", { action, job_id: jobId }),
  search: (query, page = 1, opts = {}) => {
    const q = String(query || "").trim();
    if (/^https?:\/\//i.test(q)) {
      return hubRequest("/api/action", { action: "search_custom_url", url: q }, 12000);
    }
    const sMode = ["auto", "min", "max"].includes(opts.seeders_mode) ? opts.seeders_mode : "auto";
    const sVal = Math.max(0, Number(opts.seeders_val) || 0);
    return hubRequest("/api/action", {
      action: "search",
      query: q,
      source: opts.source || "all",
      sort_by: opts.sort_by || "default",
      page,
      page_size: 12,
      seeders_mode: sMode,
      min_seeders: sMode === "min" ? sVal : 0,
      max_seeders: sMode === "max" ? sVal : 0,
    }, 12000);
  },
  updateSettings: (patch) => hubRequest("/api/settings", patch),
};

async function fetchTextWithTimeout(url, opts = {}, ms = 5500) {
  const ctrl = new AbortController();
  const t = setTimeout(() => ctrl.abort(), ms);
  try {
    const res = await fetch(url, { ...opts, signal: ctrl.signal, cache: "no-store" });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.text();
  } finally {
    clearTimeout(t);
  }
}

async function fetchJsonWithTimeout(url, ms = 5500, opts = {}) {
  const raw = (await fetchTextWithTimeout(url, opts, ms)).trimStart();
  if (!raw.startsWith("[") && !raw.startsWith("{")) throw new Error("Non-JSON response");
  return JSON.parse(raw);
}

function tokensMatch(text, query) {
  const toks = String(query || "").toLowerCase().split(/[\s._\-/]+/).filter(Boolean);
  if (!toks.length) return true;
  const hay = String(text || "").toLowerCase();
  return toks.every((t) => hay.includes(t));
}

function parseRssItems(xmlText) {
  try {
    const doc = new DOMParser().parseFromString(xmlText, "text/xml");
    if (doc.querySelector("parsererror")) return [];
    return [...doc.querySelectorAll("item")];
  } catch (_e) {
    return [];
  }
}

function xmlChildText(node, localName) {
  for (const el of node.children) {
    if (el.localName === localName || el.tagName === localName) return String(el.textContent || "").trim();
  }
  return "";
}

async function standaloneSearch(query, opts = {}) {
  const q = String(query || "").trim();
  const enc = encodeURIComponent(q);
  const srcFilter = String(opts.source || "all").toLowerCase();
  const sortBy = String(opts.sort_by || "default").toLowerCase();
  const sMode = ["auto", "min", "max"].includes(opts.seeders_mode) ? opts.seeders_mode : "auto";
  const sVal = Math.max(0, Number(opts.seeders_val) || 0);

  const bySource = {
    apibay: async () => {
      const data = await fetchJsonWithTimeout(`https://apibay.org/q.php?q=${enc}`);
      if (!Array.isArray(data)) return [];
      return data.slice(0, 60).map((row) => {
        const ih = String(row.info_hash || "").trim();
        const name = String(row.name || "").trim();
        if (!isValidInfoHash(ih) || ih === "0".repeat(40) || !name) return null;
        return { name, magnet: buildMagnetFromHash(ih, name), info_hash: ih.toLowerCase(), size: Number(row.size) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.leechers) || 0, source: "APIBay" };
      }).filter(Boolean);
    },
    knaben: async () => {
      const data = await fetchJsonWithTimeout("https://api.knaben.org/v1", 6000, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: q, size: 60, from: 0, order_by: "seeders", order_direction: "desc" }),
      });
      return (Array.isArray(data && data.hits) ? data.hits : []).slice(0, 60).map((row) => {
        const name = String(row.title || "").trim();
        const rawIh = String(row.hash || "").trim();
        const ih = isValidInfoHash(rawIh) ? rawIh.toLowerCase() : "";
        const rawMag = String(row.magnetUrl || "").trim();
        const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
        if (!name || !mag) return null;
        return { name, magnet: mag, info_hash: ih, size: Number(row.bytes) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.peers) || 0, source: "Knaben" };
      }).filter(Boolean);
    },
    torrentscsv: async () => {
      const data = await fetchJsonWithTimeout(`https://torrents-csv.com/service/search?q=${enc}&size=60`);
      const rows = Array.isArray(data && data.torrents) ? data.torrents : (Array.isArray(data) ? data : []);
      return rows.slice(0, 60).map((row) => {
        const ih = String(row.infohash || "").trim();
        const name = String(row.name || "").trim();
        if (!isValidInfoHash(ih) || !name) return null;
        return { name, magnet: buildMagnetFromHash(ih, name), info_hash: ih.toLowerCase(), size: Number(row.size_bytes) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.leechers) || 0, source: "Torrents-CSV" };
      }).filter(Boolean);
    },
    bitsearch: async () => {
      const data = await fetchJsonWithTimeout(`https://bitsearch.eu/api/v1/search?q=${enc}&sort=seeders&limit=60`);
      const rows = Array.isArray(data && data.results) ? data.results : (Array.isArray(data) ? data : []);
      return rows.slice(0, 60).map((row) => {
        const name = String(row.title || row.name || "").trim();
        const rawIh = String(row.infohash || row.info_hash || "").trim();
        const ih = isValidInfoHash(rawIh) ? rawIh.toLowerCase() : "";
        const rawMag = String(row.magnet || "").trim();
        const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
        if (!name || !mag) return null;
        return { name, magnet: mag, info_hash: ih, size: Number(row.size) || 0, seeders: Number(row.seeders) || 0, leechers: Number(row.leechers) || 0, source: "BitSearch" };
      }).filter(Boolean);
    },
    solidtorrents: async () => {
      const data = await fetchJsonWithTimeout(`https://solidtorrents.to/api/v1/search?q=${enc}&sort=seeders&page=1`);
      return (Array.isArray(data && data.results) ? data.results : []).slice(0, 50).map((row) => {
        const name = String(row.title || "").trim();
        const rawIh = String(row.infohash || "").trim();
        const ih = isValidInfoHash(rawIh) ? rawIh.toLowerCase() : "";
        const rawMag = String(row.magnet || "").trim();
        const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
        const sw = row.swarm || {};
        if (!name || !mag) return null;
        return { name, magnet: mag, info_hash: ih, size: Number(row.size) || 0, seeders: Number(sw.seeders) || 0, leechers: Number(sw.leechers) || 0, source: "SolidTorrents" };
      }).filter(Boolean);
    },
    archive: async () => {
      const data = await fetchJsonWithTimeout(
        `https://archive.org/advancedsearch.php?q=${enc}+AND+format%3A%22Archive+BitTorrent%22&fl[]=identifier&fl[]=title&fl[]=item_size&fl[]=downloads&rows=40&page=1&output=json`
      );
      const docs = (data && data.response && Array.isArray(data.response.docs)) ? data.response.docs : [];
      return docs.map((d) => {
        const ident = String(d.identifier || "").trim();
        const title = String(d.title || ident).trim();
        if (!ident || ident.includes("/") || ident.includes("..")) return null;
        return { name: title, magnet: `https://archive.org/download/${encodeURIComponent(ident)}/${encodeURIComponent(ident)}_archive.torrent`, info_hash: "", size: Number(d.item_size) || 0, seeders: Math.max(1, Math.floor((Number(d.downloads) || 1) / 50)), leechers: 0, source: "Internet Archive" };
      }).filter(Boolean);
    },
    yts: async () => {
      for (const host of ["yts.lt", "yts.am", "yts.bz", "yts.mx"]) {
        try {
          const data = await fetchJsonWithTimeout(`https://${host}/api/v2/list_movies.json?query_term=${enc}&limit=30`, 4500);
          const movies = (data && data.data && Array.isArray(data.data.movies)) ? data.data.movies : [];
          const out = [];
          for (const mv of movies) {
            const title = `${mv.title || ""} (${mv.year || ""})`.trim();
            for (const t of (Array.isArray(mv.torrents) ? mv.torrents : []).slice(0, 4)) {
              const h = String(t.hash || "").trim();
              if (!isValidInfoHash(h)) continue;
              const qlabel = `${title} [${t.quality || ""} ${t.type || ""}]`.trim();
              out.push({ name: qlabel, magnet: buildMagnetFromHash(h, qlabel), info_hash: h.toLowerCase(), size: Number(t.size_bytes) || 0, seeders: Number(t.seeds) || 0, leechers: Number(t.peers) || 0, source: "YTS" });
            }
          }
          if (out.length || (data && data.status === "ok")) return out;
        } catch (_e) {}
      }
      throw new Error("YTS unreachable");
    },
    nyaa: async () => {
      for (const base of ["https://nyaa.si", "https://nyaa.land"]) {
        try {
          const xml = await fetchTextWithTimeout(`${base}/?page=rss&q=${enc}&c=0_0&f=0&p=1`, {}, 5000);
          const out = [];
          for (const it of parseRssItems(xml).slice(0, 60)) {
            const name = xmlChildText(it, "title");
            const ih = xmlChildText(it, "infoHash");
            if (!isValidInfoHash(ih) || !name) continue;
            out.push({ name, magnet: buildMagnetFromHash(ih, name), info_hash: ih.toLowerCase(), size: 0, seeders: Number(xmlChildText(it, "seeders")) || 0, leechers: Number(xmlChildText(it, "leechers")) || 0, source: "Nyaa" });
          }
          if (out.length) return out;
        } catch (_e) {}
      }
      throw new Error("Nyaa unreachable");
    },
    eztv: async () => {
      for (const base of ["https://eztvx.to", "https://eztv.re"]) {
        try {
          const data = await fetchJsonWithTimeout(`${base}/api/get-torrents?limit=80&page=1`, 5000);
          const rows = Array.isArray(data && data.torrents) ? data.torrents : [];
          const out = [];
          for (const row of rows) {
            const name = String(row.title || row.filename || "").trim();
            if (!name || !tokensMatch(name, q)) continue;
            const ih = String(row.hash || "").trim();
            const rawMag = String(row.magnet_url || "").trim();
            const mag = isSafeTorrentUrl(rawMag) ? rawMag : buildMagnetFromHash(ih, name);
            if (!mag) continue;
            out.push({ name, magnet: mag, info_hash: isValidInfoHash(ih) ? ih.toLowerCase() : "", size: Number(row.size_bytes) || 0, seeders: Number(row.seeds) || 0, leechers: Number(row.peers) || 0, source: "EZTV" });
          }
          return out.slice(0, 40);
        } catch (_e) {}
      }
      throw new Error("EZTV unreachable");
    },
    subsplease: async () => {
      const data = await fetchJsonWithTimeout(`https://subsplease.org/api/?f=search&tz=UTC&s=${enc}`, 5000);
      const out = [];
      if (data && typeof data === "object" && !Array.isArray(data)) {
        for (const [k, entry] of Object.entries(data).slice(0, 40)) {
          if (!entry || typeof entry !== "object") continue;
          const show = String(entry.show || k).trim();
          const ep = String(entry.episode || "").trim();
          for (const dl of (Array.isArray(entry.downloads) ? entry.downloads : []).slice(0, 3)) {
            const mag = String(dl.magnet || "").trim();
            if (!isSafeTorrentUrl(mag)) continue;
            const name = ep ? `[SubsPlease] ${show} - ${ep} (${dl.res || ""}p)` : `[SubsPlease] ${show} (${dl.res || ""}p)`;
            out.push({ name, magnet: mag, info_hash: "", size: 0, seeders: 1, leechers: 0, source: "SubsPlease" });
          }
        }
      }
      return out;
    },
    tokyotosho: async () => {
      const xml = await fetchTextWithTimeout(`https://www.tokyotosho.info/rss.php?terms=${enc}`, {}, 5000);
      const out = [];
      for (const it of parseRssItems(xml).slice(0, 50)) {
        const name = xmlChildText(it, "title");
        const desc = xmlChildText(it, "description");
        const m = desc.match(/magnet:\?xt=urn:btih:[a-zA-Z0-9]{32,40}[^"'<>\s]*/i);
        const mag = m ? m[0] : xmlChildText(it, "link");
        if (name && isSafeTorrentUrl(mag)) out.push({ name, magnet: mag, info_hash: "", size: 0, seeders: 0, leechers: 0, source: "TokyoTosho" });
      }
      return out;
    },
    distrowatch: async () => {
      const xml = await fetchTextWithTimeout("https://distrowatch.com/news/torrents.xml", {}, 5000);
      return parseRssItems(xml).slice(0, 50).map((it) => {
        const name = xmlChildText(it, "title");
        if (!name || !tokensMatch(name, q)) return null;
        const encEl = it.querySelector("enclosure");
        const link = (encEl && encEl.getAttribute("url")) || xmlChildText(it, "link");
        if (!isSafeTorrentUrl(link)) return null;
        return { name, magnet: link, info_hash: "", size: Number(encEl && encEl.getAttribute("length")) || 0, seeders: 1, leechers: 0, source: "DistroWatch" };
      }).filter(Boolean);
    },
    linuxtracker: async () => {
      const xml = await fetchTextWithTimeout("https://linuxtracker.org/rss_torrents.php?feed=dl", {}, 5000);
      return parseRssItems(xml).slice(0, 50).map((it) => {
        const name = xmlChildText(it, "title");
        if (!name || !tokensMatch(name, q)) return null;
        const encEl = it.querySelector("enclosure");
        const link = (encEl && encEl.getAttribute("url")) || xmlChildText(it, "link");
        if (!isSafeTorrentUrl(link)) return null;
        return { name, magnet: link, info_hash: "", size: Number(encEl && encEl.getAttribute("length")) || 0, seeders: 1, leechers: 0, source: "LinuxTracker" };
      }).filter(Boolean);
    },
  };

  const selectedFns = srcFilter !== "all" && bySource[srcFilter]
    ? [bySource[srcFilter]]
    : Object.values(bySource);

  const settled = await Promise.allSettled(selectedFns.map((fn) => fn()));
  const seen = new Set();
  let merged = [];
  let anySucceeded = false;
  for (const s of settled) {
    if (s.status === "fulfilled") {
      anySucceeded = true;
      for (const item of s.value || []) {
        const key = itemDedupeKey(item);
        if (!key || seen.has(key)) continue;
        seen.add(key);
        merged.push(item);
      }
    }
  }
  if (!anySucceeded) {
    throw new Error(navigator.onLine === false ? "No internet connection." : "Public torrent indexes are unreachable right now.");
  }

  // Offline WebRTC mode: scrape public WebTorrent WSS trackers so we only surface
  // WebRTC-compatible torrents (active WSS peers or Archive.org webseeds).
  const WSS_TRACKERS = [
    "wss://tracker.openwebtorrent.com",
    "wss://tracker.btorrent.xyz",
    "wss://tracker.webtorrent.dev",
  ];
  const hex40ToBin = (hex) => {
    let out = "";
    for (let i = 0; i < 40; i += 2) out += String.fromCharCode(parseInt(hex.slice(i, i + 2), 16));
    return out;
  };
  const scrapeWss = (hashes) => new Promise((resolve) => {
    if (!hashes.length || typeof WebSocket === "undefined") { resolve({}); return; }
    let settled = false;
    const counts = Object.create(null);
    const done = () => { if (!settled) { settled = true; resolve(counts); } };
    const timer = setTimeout(done, 2600);
    let openSockets = 0;
    for (const tr of WSS_TRACKERS.slice(0, 2)) {
      try {
        const ws = new WebSocket(tr);
        openSockets += 1;
        ws.addEventListener("open", () => {
          try {
            ws.send(JSON.stringify({ action: "scrape", info_hash: hashes.slice(0, 50).map(hex40ToBin) }));
          } catch (_e) {}
        });
        ws.addEventListener("message", (ev) => {
          try {
            const msg = JSON.parse(String(ev.data || "{}"));
            const files = msg && msg.files;
            if (files && typeof files === "object") {
              for (const [k, v] of Object.entries(files)) {
                let hex = "";
                for (let i = 0; i < k.length; i += 1) hex += k.charCodeAt(i).toString(16).padStart(2, "0");
                if (hex.length === 40 && v && typeof v === "object") {
                  const prev = counts[hex] || { complete: 0, incomplete: 0 };
                  counts[hex] = {
                    complete: Math.max(prev.complete, Number(v.complete) || 0),
                    incomplete: Math.max(prev.incomplete, Number(v.incomplete) || 0),
                  };
                }
              }
            }
          } catch (_e) {}
          try { ws.close(); } catch (_e) {}
        });
        const finishOne = () => {
          openSockets -= 1;
          if (openSockets <= 0) { clearTimeout(timer); done(); }
        };
        ws.addEventListener("close", finishOne);
        ws.addEventListener("error", finishOne);
      } catch (_e) {}
    }
    if (openSockets <= 0) { clearTimeout(timer); done(); }
  });

  const candidateHashes = merged
    .map((x) => String(x.info_hash || "").toLowerCase())
    .filter((h) => /^[0-9a-f]{40}$/.test(h));
  const wssCounts = await scrapeWss(candidateHashes);
  const trQuery = WSS_TRACKERS.map((t) => `&tr=${encodeURIComponent(t)}`).join("");
  const wrFiltered = [];
  for (const item of merged) {
    const h = String(item.info_hash || "").toLowerCase();
    const stat = h ? wssCounts[h] : null;
    const hasWssPeers = !!(stat && (stat.complete > 0 || stat.incomplete > 0));
    const isWebSeed = String(item.source || "").toLowerCase().includes("archive");
    if (!hasWssPeers && !isWebSeed) continue;
    const copy = { ...item, webrtc_only: true };
    if (hasWssPeers) {
      copy.seeders = stat.complete;
      copy.leechers = stat.incomplete;
      copy.source = `${item.source || "WebRTC"} · WebRTC`;
    } else {
      copy.source = `${item.source || "Archive"} · WebSeed`;
    }
    if (copy.magnet && /^magnet:\?/i.test(copy.magnet) && !/wss%3A/i.test(copy.magnet)) {
      copy.magnet += trQuery;
    }
    wrFiltered.push(copy);
  }
  merged = wrFiltered;

  if (sMode === "min") merged = merged.filter((x) => (x.seeders || 0) >= (sVal > 0 ? sVal : 1));
  else if (sMode === "max" && sVal > 0) merged = merged.filter((x) => (x.seeders || 0) <= sVal);

  const sorters = {
    seeders: (a, b) => (b.seeders || 0) - (a.seeders || 0),
    seeders_asc: (a, b) => (a.seeders || 0) - (b.seeders || 0),
    leechers: (a, b) => (b.leechers || 0) - (a.leechers || 0),
    size: (a, b) => (b.size || 0) - (a.size || 0),
    size_asc: (a, b) => (a.size || 0) - (b.size || 0),
    name: (a, b) => String(a.name || "").localeCompare(String(b.name || "")),
  };
  if (sortBy !== "default" && sortBy !== "" && sorters[sortBy]) merged.sort(sorters[sortBy]);
  return { ok: true, results: merged.slice(0, 60), has_more: false, webrtc_only: true };
}

const sysLightMq = window.matchMedia("(prefers-color-scheme: light)");
