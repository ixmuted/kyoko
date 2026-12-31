package com.kyoko.app.ui.navigation

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.ToastMessage
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun KyokoShell(
    selectedTab: KyokoTab,
    onSelectTab: (KyokoTab) -> Unit,
    activeCount: Int,
    compactTitle: String,
    heroProgress: Float,
    showBack: Boolean,
    onBack: () -> Unit,
    selectionCount: Int,
    onClearSelection: () -> Unit,
    selectionActions: @Composable RowScope.() -> Unit,
    trailingActions: @Composable RowScope.() -> Unit,
    toast: ToastMessage?,
    onDismissToast: () -> Unit,
    hideDock: Boolean = false,
    searchActive: Boolean = false,
    searchQuery: String = "",
    searchPlaceholder: String = "Search",
    onSearchQueryChange: (String) -> Unit = {},
    onCloseSearch: () -> Unit = {},
    leadingBadgeAction: (() -> Unit)? = null,
    renderToastInsideShell: Boolean = true,
    content: @Composable () -> Unit,
) {
    val palette = KyokoTheme.palette
    val imeVisible = WindowInsets.isImeVisible
    val showDock = !imeVisible && !hideDock && selectionCount == 0 && !showBack

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(palette.bgCanvas),
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding(),
        ) {
            Box(
                modifier = Modifier.fillMaxWidth(),
                contentAlignment = Alignment.Center,
            ) {
                Box(modifier = Modifier.fillMaxWidth().widthIn(max = 1040.dp)) {
                    if (searchActive) {
                        ClaudeSearchTopBar(
                            query = searchQuery,
                            onQueryChange = onSearchQueryChange,
                            placeholder = searchPlaceholder,
                            onBack = onCloseSearch,
                        )
                    } else {
                        KyokoTopBar(
                            compactTitle = compactTitle,
                            heroProgress = heroProgress,
                            showBack = showBack,
                            onBack = onBack,
                            selectionCount = selectionCount,
                            onClearSelection = onClearSelection,
                            hideCompactTitle = selectedTab == KyokoTab.Workstation && !showBack,
                            alwaysShowTitle = selectedTab != KyokoTab.Workstation || showBack,
                            leadingBadgeAction = leadingBadgeAction,
                            selectionActions = selectionActions,
                            trailingActions = trailingActions,
                        )
                    }
                }
            }

            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .clip(KyokoShapes.TopSheet)
                    .background(palette.bgSheet),
                contentAlignment = Alignment.TopCenter,
            ) {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .widthIn(max = 1040.dp)
                        .navigationBarsPadding(),
                ) {
                    content()
                }

                KyokoBottomDock(
                    selectedTab = selectedTab,
                    onSelectTab = onSelectTab,
                    activeCount = activeCount,
                    visible = showDock,
                    modifier = Modifier.align(Alignment.BottomCenter),
                )
            }
        }

        val toastBottomPadding by animateDpAsState(
            targetValue = if (!showDock) 16.dp else 72.dp,
            animationSpec = tween(durationMillis = 260, easing = KyokoMotion.EaseSheetIn),
            label = "toastBottomPadding",
        )
        if (renderToastInsideShell) AnimatedVisibility(
            visible = toast != null,
            enter = fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically { it / 2 },
            exit = fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically { it / 2 },
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .navigationBarsPadding()
                .widthIn(max = 520.dp)
                .padding(
                    start = 18.dp,
                    end = 18.dp,
                    bottom = toastBottomPadding,
                ),
        ) {
            toast?.let { msg ->
                KyokoToastBanner(toast = msg, onDismiss = onDismissToast)
            }
        }
    }
}

private val EXPLICIT_ERROR_CODE_RX = Regex("""\berror:\s*(\d{6})\b""", RegexOption.IGNORE_CASE)

private val KYOKO_ERROR_RULES: List<Pair<Regex, String>> = listOf(
    Regex("""daemon""") to "ERROR: 100004",
    Regex("""ssrf|non-public|\.local hostname|private ip|lan address""") to "ERROR: 100010",
    Regex("""localhost hostname|loopback|127\.0\.0\.1|::1""") to "ERROR: 100011",
    Regex("""own port|self-referential port""") to "ERROR: 100012",
    Regex("""cloud metadata|169\.254\.169\.254|link-local|internal hostname|\.internal\b""") to "ERROR: 100013",
    Regex("""cross-host redirect""") to "ERROR: 100014",
    Regex("""too many redirects|redirect missing|invalid redirect""") to "ERROR: 100015",
    Regex("""only http:// and https://|unsupported scheme|unsafe scheme""") to "ERROR: 100016",
    Regex("""kill.?switch""") to "ERROR: 100020",
    Regex("""socks|pysocks|tor proxy|tor """) to "ERROR: 100022",
    Regex("""certificate verify failed|ssl cert|invalid certificate|self-signed""") to "ERROR: 100031",
    Regex("""tls handshake|ssl handshake|handshake failure""") to "ERROR: 100032",
    Regex("""http 404|404 not found""") to "ERROR: 100033",
    Regex("""http 408|request timeout""") to "ERROR: 100034",
    Regex("""http 500|internal server error""") to "ERROR: 100035",
    Regex("""http 502|bad gateway""") to "ERROR: 100036",
    Regex("""http 503|service unavailable""") to "ERROR: 100037",
    Regex("""http 504|gateway timeout""") to "ERROR: 100038",
    Regex("""connection refused|econnrefused""") to "ERROR: 100039",
    Regex("""connection reset|econnreset""") to "ERROR: 100040",
    Regex("""broken pipe|epipe""") to "ERROR: 100041",
    Regex("""ipv6 unavailable|ipv6 not supported|address family not supported""") to "ERROR: 100042",
    Regex("""dual-stack.*fail|ipv4 fallback failed""") to "ERROR: 100043",
    Regex("""utp.*bind|udp.*bind.*fail""") to "ERROR: 100044",
    Regex("""utp.*proxy|utp.*disabled.*anon|utp.*leak""") to "ERROR: 100045",
    Regex("""utp.*timeout|utp.*handshake""") to "ERROR: 100046",
    Regex("""webseed.*https|web seed.*https|insecure webseed""") to "ERROR: 100047",
    Regex("""webseed.*ssrf|webseed.*private|web seed.*blocked""") to "ERROR: 100048",
    Regex("""webseed.*credential|webseed.*username|webseed.*password""") to "ERROR: 100049",
    Regex("""too many webseeds|webseed.*limit""") to "ERROR: 100050",
    Regex("""webseed.*unreachable|webseed.*fail""") to "ERROR: 100051",
    Regex("""webseed.*hash|webseed.*corrupt""") to "ERROR: 100052",
    Regex("""upnp.*discover|no upnp gateway|igd not found""") to "ERROR: 100053",
    Regex("""upnp.*reject|upnp.*mapping.*fail""") to "ERROR: 100054",
    Regex("""nat-?pmp""") to "ERROR: 100055",
    Regex("""dht.*bootstrap|dht.*init""") to "ERROR: 100056",
    Regex("""dht.*anonymous|dht disabled""") to "ERROR: 100057",
    Regex("""lpd.*anonymous|lsd.*disabled""") to "ERROR: 100058",
    Regex("""pex.*private|private torrent.*pex""") to "ERROR: 100059",
    Regex("""doh.*fail|dns-over-https""") to "ERROR: 100060",
    Regex("""dns rebind|rebind""") to "ERROR: 100061",
    Regex("""net_interface|interface.*bind|no such device""") to "ERROR: 100062",
    Regex("""407|proxy auth""") to "ERROR: 100063",
    Regex("""dns leak|remote dns""") to "ERROR: 100064",
    Regex("""address already in use|eaddrinuse|port.*in use""") to "ERROR: 100065",
    Regex("""too many failed|locked out|wait \d+s""") to "ERROR: 200002",
    Regex("""origin|csrf|host header""") to "ERROR: 200003",
    Regex("""handshake|pairing|pair""") to "ERROR: 200004",
    Regex("""extension token|master token|scope""") to "ERROR: 200005",
    Regex("""search rate limit""") to "ERROR: 200010",
    Regex("""daily search""") to "ERROR: 200011",
    Regex("""active queue limit""") to "ERROR: 200013",
    Regex("""too many (files|items|torrent files) in one batch""") to "ERROR: 200014",
    Regex("""session.*expired|token expired""") to "ERROR: 200016",
    Regex("""token revoked|revoked token""") to "ERROR: 200017",
    Regex("""max.*extension tokens|32 active tokens""") to "ERROR: 200018",
    Regex("""missing.*token|x-kyoko-token""") to "ERROR: 200019",
    Regex("""invalid host|disallowed host""") to "ERROR: 200020",
    Regex("""lan.*disabled|lan_enabled""") to "ERROR: 200021",
    Regex("""not in.*allowlist|lan_allowed_ips|ip not allowed""") to "ERROR: 200022",
    Regex("""lan.*tls.*cert|tls certificate.*missing""") to "ERROR: 200023",
    Regex("""tls.*key.*unreadable|private key.*fail""") to "ERROR: 200024",
    Regex("""nonce expired|pairing.*expired""") to "ERROR: 200025",
    Regex("""pairing.*signature|hmac.*mismatch""") to "ERROR: 200026",
    Regex("""daily api|api.*daily.*limit""") to "ERROR: 200027",
    Regex("""burst.*limit|slow down""") to "ERROR: 200028",
    Regex("""concurrent upload|too many uploads""") to "ERROR: 200029",
    Regex("""concurrent search|search already running""") to "ERROR: 200030",
    Regex("""daily data.*cap|daily data.*reached""") to "ERROR: 200031",
    Regex("""storage quota|max_storage_limit.*reached""") to "ERROR: 200032",
    Regex("""invalid.*speed|invalid.*bandwidth|speed limit""") to "ERROR: 200033",
    Regex("""alt.*schedule|schedule.*time""") to "ERROR: 200034",
    Regex("""invalid.*api key|api key.*format""") to "ERROR: 200035",
    Regex("""virustotal.*quota|virustotal.*429""") to "ERROR: 200036",
    Regex("""malwarebazaar.*auth|malwarebazaar.*401""") to "ERROR: 200037",
    Regex("""colab.*auth|colab.*proxy""") to "ERROR: 200038",
    Regex("""webhook.*auth|webhook.*401""") to "ERROR: 200039",
    Regex("""token.*rotat""") to "ERROR: 200040",
    Regex("""read-only scope|write not permitted""") to "ERROR: 200041",
    Regex("""malformed json|invalid json|json decode""") to "ERROR: 200042",
    Regex("""json.*depth|nesting depth""") to "ERROR: 200043",
    Regex("""json.*node|too many json""") to "ERROR: 200044",
    Regex("""header.*too large|431""") to "ERROR: 200045",
    Regex("""405|method not allowed""") to "ERROR: 200046",
    Regex("""provide at least|enter a url|empty url|select a local""") to "ERROR: 300001",
    Regex("""invalid category|category.*name""") to "ERROR: 300005",
    Regex("""max.*storage limit|storage limit""") to "ERROR: 300011",
    Regex("""daily data""") to "ERROR: 300012",
    Regex("""outside allowed|must be inside|outside download workspace""") to "ERROR: 300014",
    Regex("""strict protection blocked""") to "ERROR: 300021",
    Regex("""blocked opening.*unsafe executable""") to "ERROR: 300022",
    Regex("""zip.?bomb|symlink|traversal""") to "ERROR: 300023",
    Regex("""infohash.*length|invalid hash length""") to "ERROR: 300025",
    Regex("""base32.*invalid|invalid base32""") to "ERROR: 300026",
    Regex("""btmh.*invalid|invalid.*multihash""") to "ERROR: 300027",
    Regex("""pure.*v2.*not.*support|btv2.*unsupported|bep 52.*unsupported""") to "ERROR: 300028",
    Regex("""invalid bencode|bencode.*syntax|unterminated (list|dict)""") to "ERROR: 300029",
    Regex("""non-canonical bencode|non-canonical string""") to "ERROR: 300030",
    Regex("""strictly sorted|duplicate.*key|unsorted.*dict""") to "ERROR: 300031",
    Regex("""bencode.*depth""") to "ERROR: 300032",
    Regex("""trailing bytes""") to "ERROR: 300033",
    Regex("""infohash.*mismatch|digest.*mismatch""") to "ERROR: 300034",
    Regex("""null byte|\\x00""") to "ERROR: 300035",
    Regex("""bidi|bidirectional|rtlo""") to "ERROR: 300036",
    Regex("""reserved.*name|reserved filename""") to "ERROR: 300037",
    Regex("""hidden files and folders are blocked|dotfile""") to "ERROR: 300038",
    Regex("""state directory is blocked|state dir""") to "ERROR: 300039",
    Regex("""root escape|escapes.*root""") to "ERROR: 300040",
    Regex("""read-only file system|erofs""") to "ERROR: 300041",
    Regex("""file.*locked|sharing violation|ebusy""") to "ERROR: 300042",
    Regex("""i/o error|read error|eio""") to "ERROR: 300043",
    Regex("""write error|failed writing""") to "ERROR: 300044",
    Regex("""pre-?allocat|fallocate""") to "ERROR: 300045",
    Regex("""partial.*missing|missing.*disk""") to "ERROR: 300046",
    Regex("""magic.?byte|spoofed extension|disguised executable""") to "ERROR: 300047",
    Regex("""disguised archive|polyglot""") to "ERROR: 300048",
    Regex("""double extension""") to "ERROR: 300049",
    Regex("""script payload|shebang""") to "ERROR: 300050",
    Regex("""deep content scan|threat detected""") to "ERROR: 300051",
    Regex("""reputation match|flagged by virustotal|flagged by malwarebazaar""") to "ERROR: 300052",
    Regex("""blocked extension|blocked_extensions""") to "ERROR: 300053",
    Regex("""unsupported vault|unknown vault format""") to "ERROR: 300054",
    Regex("""aad.*mismatch|context mismatch""") to "ERROR: 300055",
    Regex("""kdf.*bound|argon2.*bound|pbkdf2.*bound""") to "ERROR: 300056",
    Regex("""sha-?512.*mismatch|vault.*integrity""") to "ERROR: 300057",
    Regex("""vault.*corrupt|vault.*truncat""") to "ERROR: 300058",
    Regex("""key derivation|argon2.*fail|pbkdf2.*fail""") to "ERROR: 300059",
    Regex("""no valid.*items|batch.*empty""") to "ERROR: 300060",
    Regex("""timed out fetching torrent metadata|metadata.*timed? out|fetching.*metadata.*timeout""") to "ERROR: 400012",
    Regex("""initializing|not ready""") to "ERROR: 400001",
    Regex("""handle not found|job not found|transfer not found""") to "ERROR: 400002",
    Regex("""too many (items|paths) selected for zip|10,?000""") to "ERROR: 400007",
    Regex("""no app can open""") to "ERROR: 400010",
    Regex("""google drive|drive upload|drive is not connected""") to "ERROR: 400011",
    Regex("""no peers|0 peers|no seeders""") to "ERROR: 400013",
    Regex("""tracker.*failure|tracker returned error""") to "ERROR: 400014",
    Regex("""all trackers.*failed|no working tracker""") to "ERROR: 400015",
    Regex("""peer handshake|protocol error""") to "ERROR: 400016",
    Regex("""encryption required|require_crypto""") to "ERROR: 400017",
    Regex("""already in queue""") to "ERROR: 400018",
    Regex("""already on disk|dedupe""") to "ERROR: 400019",
    Regex("""piece.*hash.*fail|hash check fail""") to "ERROR: 400020",
    Regex("""recheck.*fail""") to "ERROR: 400021",
    Regex("""invalid file index|select-file""") to "ERROR: 400022",
    Regex("""select at least one file""") to "ERROR: 400023",
    Regex("""sequential.*unsupported""") to "ERROR: 400024",
    Regex("""super-?seeding.*unsupported""") to "ERROR: 400025",
    Regex("""engine restart failed|session restart""") to "ERROR: 400026",
    Regex("""shutdown.*timeout""") to "ERROR: 400027",
    Regex("""libtorrent.*init|libtorrent.*import""") to "ERROR: 400028",
    Regex("""aria2.*rpc|aria2\.""") to "ERROR: 400029",
    Regex("""aria2.*exit|aria2.*stopped""") to "ERROR: 400030",
    Regex("""rqbit.*init|session::new""") to "ERROR: 400031",
    Regex("""fastresume.*corrupt""") to "ERROR: 400032",
    Regex("""queue.*corrupt|settings\.json\.corrupt""") to "ERROR: 400033",
    Regex("""restore.*partial|could not restore""") to "ERROR: 400034",
    Regex("""archiving cancelled""") to "ERROR: 400035",
    Regex("""decompression.*limit|gzip.*limit|bomb""") to "ERROR: 400036",
    Regex("""zip.*64 gb|zip.*size.*limit""") to "ERROR: 400037",
    Regex("""zip.*write.*fail""") to "ERROR: 400038",
    Regex("""drive.*not mounted|mount.*drive""") to "ERROR: 400039",
    Regex("""drive upload cancelled""") to "ERROR: 400040",
    Regex("""insufficient drive storage""") to "ERROR: 400041",
    Regex("""wss://.*disconnect|webrtc.*tracker""") to "ERROR: 400042",
    Regex("""rtcpeerconnection|ice.*fail""") to "ERROR: 400043",
    Regex("""webrtc mode is enabled""") to "ERROR: 400044",
    Regex("""search query.*empty|search query.*too long""") to "ERROR: 400045",
    Regex("""indexer.*timed? out""") to "ERROR: 400046",
    Regex("""indexer.*parse|malformed.*results""") to "ERROR: 400047",
    Regex("""rss.*parse|invalid.*feed|xml.*error""") to "ERROR: 400048",
    Regex("""too many rss|rss.*limit""") to "ERROR: 400049",
    Regex("""rss.*poll.*fail""") to "ERROR: 400050",
    Regex("""regex.*error|invalid regular expression""") to "ERROR: 400051",
    Regex("""no source uri""") to "ERROR: 400052",
    Regex("""untrusted update url""") to "ERROR: 500001",
    Regex("""missing sha-?256""") to "ERROR: 500002",
    Regex("""checksum.*fail|sha-?256.*fail""") to "ERROR: 500003",
    Regex("""in-app updates are disabled|colab""") to "ERROR: 500005",
    Regex("""apk.*signature|signing.*mismatch""") to "ERROR: 500007",
    Regex("""tamper""") to "ERROR: 500008",
    Regex("""release.*unavailable|no releases found""") to "ERROR: 500009",
    Regex("""github.*rate limit""") to "ERROR: 500010",
    Regex("""update.*interrupt|download.*aborted""") to "ERROR: 500011",
    Regex("""update.*corrupt|bad zip file""") to "ERROR: 500012",
    Regex("""overlay_manifest\.json.*missing""") to "ERROR: 500013",
    Regex("""overlay.*escape|overlay.*traversal""") to "ERROR: 500014",
    Regex("""rollback.*fail""") to "ERROR: 500015",
    Regex("""storage permission|manage_external_storage""") to "ERROR: 500016",
    Regex("""notification permission|post_notifications""") to "ERROR: 500017",
    Regex("""foreground service|background.*restrict""") to "ERROR: 500018",
    Regex("""battery saver""") to "ERROR: 500019",
    Regex("""metered""") to "ERROR: 500020",
    Regex("""thermal""") to "ERROR: 500021",
    Regex("""out of memory|oom|low memory""") to "ERROR: 500022",
    Regex("""uniffi|native library|unsatisfiedlinkerror""") to "ERROR: 500023",
    Regex("""worker cancelled|coroutine.*cancel""") to "ERROR: 500024",
    Regex("""copy failed|clipboard""") to "ERROR: 500025",
    Regex("""qr.*fail|qr.*too long""") to "ERROR: 500026",
    Regex("""share intent|could not read shared""") to "ERROR: 500027",
    Regex("""content://|content uri""") to "ERROR: 500028",
    Regex("""saf.*permission|persisted uri""") to "ERROR: 500029",
    Regex("""file picker.*unavailable|tkinter""") to "ERROR: 500030",
    Regex("""browser.*open.*fail|xdg-open""") to "ERROR: 500031",
    Regex("""reveal.*fail|open folder.*fail""") to "ERROR: 500032",
    Regex("""lock.*timeout|mutex.*poison""") to "ERROR: 500033",
    Regex("""clock skew|system time""") to "ERROR: 500034",
    Regex("""path not found|source.*not found""") to "ERROR: 600001",
    Regex("""refusing to build torrent from a symbolic link""") to "ERROR: 600002",
    Regex("""no files to package|directory is empty|empty folder""") to "ERROR: 600003",
    Regex("""invalid piece|piece_length""") to "ERROR: 600004",
    Regex("""hashing failed|sha1.*read.*fail""") to "ERROR: 600005",
    Regex("""hashing cancelled""") to "ERROR: 600006",
    Regex("""bencode.*write|serialize.*torrent""") to "ERROR: 600007",
    Regex("""write.*\.torrent|save.*\.torrent""") to "ERROR: 600008",
    Regex("""invalid.*torrent name""") to "ERROR: 600009",
    Regex("""no valid trackers""") to "ERROR: 600010",
    Regex("""invalid tracker""") to "ERROR: 600011",
    Regex("""invalid webseed|invalid web seed""") to "ERROR: 600012",
    Regex("""invalid.*batch|batch_id""") to "ERROR: 600013",
    Regex("""batch.*expired|staging.*expired""") to "ERROR: 600014",
    Regex("""batch.*missing|no staged files""") to "ERROR: 600015",
    Regex("""chunk.*write|upload failed \(5""") to "ERROR: 600016",
    Regex("""upload timed out|upload interrupted""") to "ERROR: 600017",
    Regex("""batch exceeds 2 gb""") to "ERROR: 600018",
    Regex("""up to 200 files per batch""") to "ERROR: 600019",
    Regex("""published torrent not found|upload.*not found""") to "ERROR: 600020",
    Regex("""rename failed""") to "ERROR: 600021",
    Regex("""could not remove|delete.*upload.*fail""") to "ERROR: 600022",
    Regex("""start seeding.*fail|could not seed""") to "ERROR: 600023",
    Regex("""stop seeding.*fail""") to "ERROR: 600024",
    Regex("""source.*missing|seed.*source""") to "ERROR: 600025",
    Regex("""seed.*timer|seed_time""") to "ERROR: 600026",
    Regex("""seed ratio.*reached""") to "ERROR: 600027",
    Regex("""private torrent.*tracker""") to "ERROR: 600028",
    Regex("""preview.*unsupported|cannot preview""") to "ERROR: 600029",
    Regex("""416|range not satisfiable""") to "ERROR: 600030",
    Regex("""external file.*delete|failed.*deleting.*files""") to "ERROR: 600031",
    Regex("""no internet|offline|network is unreachable""") to "ERROR: 100001",
    Regex("""timed? out|timeout""") to "ERROR: 100002",
    Regex("""resolve|dns|unreachable|failed to fetch|network error""") to "ERROR: 100003",
    Regex("""proxy""") to "ERROR: 100021",
    Regex("""returned http \d{3}""") to "ERROR: 100030",
    Regex("""unauthor|invalid.*token|401|403|forbidden""") to "ERROR: 200001",
    Regex("""rate limit|too many requests|429""") to "ERROR: 200012",
    Regex("""too large|exceeds|safety limit|64 mb|2 gb|length limit""") to "ERROR: 200015",
    Regex("""unrecognized input|invalid magnet|invalid infohash|magnet|infohash""") to "ERROR: 300002",
    Regex("""invalid.*torrent|corrupt.*torrent|corrupt""") to "ERROR: 300003",
    Regex("""invalid (value|theme|url)|24-hour time""") to "ERROR: 300004",
    Regex("""not enough storage|low storage|insufficient.*storage|disk.*full|no space|space""") to "ERROR: 300010",
    Regex("""not found|moved or deleted|no existing files""") to "ERROR: 300013",
    Regex("""rename|permission denied|read-only|cannot write""") to "ERROR: 300015",
    Regex("""malware|disguised|lure|security shield|suspicious executable""") to "ERROR: 300020",
    Regex("""decryption failed|passphrase|vault""") to "ERROR: 300024",
    Regex("""cannot be paused|cannot be resumed|pause|resume|recheck|force start""") to "ERROR: 400003",
    Regex("""torrent creation|could not create torrent|publish""") to "ERROR: 400004",
    Regex("""tracker|reannounce""") to "ERROR: 400005",
    Regex("""archive error|zip.*error|zip""") to "ERROR: 400006",
    Regex("""webrtc|webtorrent""") to "ERROR: 400008",
    Regex("""custom search|rss|invalid regex""") to "ERROR: 400009",
    Regex("""overlay""") to "ERROR: 500004",
    Regex("""low battery|battery""") to "ERROR: 500006",
)

private val EXPLICIT_ERROR_CODE_RX = Regex("""\berror:\s*(\d{6})\b""", RegexOption.IGNORE_CASE)

private val KYOKO_ERROR_RULES: List<Pair<Regex, String>> = listOf(
    Regex("""daemon""") to "ERROR: 100004",
    Regex("""localhost hostname|loopback|127\.0\.0\.1|::1""") to "ERROR: 100011",
    Regex("""own port|self-referential port""") to "ERROR: 100012",
    Regex("""cloud metadata|169\.254\.169\.254|link-local|internal hostname|\.internal\b""") to "ERROR: 100013",
    Regex("""cross-host redirect""") to "ERROR: 100014",
    Regex("""too many redirects|redirect missing|invalid redirect""") to "ERROR: 100015",
    Regex("""only http:// and https://|unsupported scheme|unsafe scheme""") to "ERROR: 100016",
    Regex("""kill.?switch""") to "ERROR: 100020",
    Regex("""socks|pysocks|tor proxy|tor """) to "ERROR: 100022",
    Regex("""certificate verify failed|ssl cert|invalid certificate|self-signed""") to "ERROR: 100031",
    Regex("""tls handshake|ssl handshake|handshake failure""") to "ERROR: 100032",
    Regex("""http 404|404 not found""") to "ERROR: 100033",
    Regex("""http 408|request timeout""") to "ERROR: 100034",
    Regex("""http 500|internal server error""") to "ERROR: 100035",
    Regex("""http 502|bad gateway""") to "ERROR: 100036",
    Regex("""http 503|service unavailable""") to "ERROR: 100037",
    Regex("""http 504|gateway timeout""") to "ERROR: 100038",
    Regex("""connection refused|econnrefused""") to "ERROR: 100039",
    Regex("""connection reset|econnreset""") to "ERROR: 100040",
    Regex("""broken pipe|epipe""") to "ERROR: 100041",
    Regex("""ipv6 unavailable|ipv6 not supported|address family not supported""") to "ERROR: 100042",
    Regex("""dual-stack.*fail|ipv4 fallback failed""") to "ERROR: 100043",
    Regex("""utp.*bind|udp.*bind.*fail""") to "ERROR: 100044",
    Regex("""utp.*proxy|utp.*disabled.*anon|utp.*leak""") to "ERROR: 100045",
    Regex("""utp.*timeout|utp.*handshake""") to "ERROR: 100046",
    Regex("""webseed.*https|web seed.*https|insecure webseed""") to "ERROR: 100047",
    Regex("""webseed.*ssrf|webseed.*private|web seed.*blocked""") to "ERROR: 100048",
    Regex("""webseed.*credential|webseed.*username|webseed.*password""") to "ERROR: 100049",
    Regex("""too many webseeds|webseed.*limit""") to "ERROR: 100050",
    Regex("""webseed.*unreachable|webseed.*fail""") to "ERROR: 100051",
    Regex("""webseed.*hash|webseed.*corrupt""") to "ERROR: 100052",
    Regex("""upnp.*discover|no upnp gateway|igd not found""") to "ERROR: 100053",
    Regex("""upnp.*reject|upnp.*mapping.*fail""") to "ERROR: 100054",
    Regex("""nat-?pmp""") to "ERROR: 100055",
    Regex("""dht.*bootstrap|dht.*init""") to "ERROR: 100056",
    Regex("""dht.*anonymous|dht disabled""") to "ERROR: 100057",
    Regex("""lpd.*anonymous|lsd.*disabled""") to "ERROR: 100058",
    Regex("""pex.*private|private torrent.*pex""") to "ERROR: 100059",
    Regex("""doh.*fail|dns-over-https""") to "ERROR: 100060",
    Regex("""dns rebind|rebind""") to "ERROR: 100061",
    Regex("""net_interface|interface.*bind|no such device""") to "ERROR: 100062",
    Regex("""407|proxy auth""") to "ERROR: 100063",
    Regex("""dns leak|remote dns""") to "ERROR: 100064",
    Regex("""address already in use|eaddrinuse|port.*in use""") to "ERROR: 100065",
    Regex("""too many failed|locked out|wait \d+s""") to "ERROR: 200002",
    Regex("""origin|csrf|host header""") to "ERROR: 200003",
    Regex("""handshake|pairing|pair""") to "ERROR: 200004",
    Regex("""extension token|master token|scope""") to "ERROR: 200005",
    Regex("""search rate limit""") to "ERROR: 200010",
    Regex("""daily search""") to "ERROR: 200011",
    Regex("""active queue limit""") to "ERROR: 200013",
    Regex("""too many (files|items|torrent files) in one batch""") to "ERROR: 200014",
    Regex("""session.*expired|token expired""") to "ERROR: 200016",
    Regex("""token revoked|revoked token""") to "ERROR: 200017",
    Regex("""max.*extension tokens|32 active tokens""") to "ERROR: 200018",
    Regex("""missing.*token|x-kyoko-token""") to "ERROR: 200019",
    Regex("""invalid host|disallowed host""") to "ERROR: 200020",
    Regex("""lan.*disabled|lan_enabled""") to "ERROR: 200021",
    Regex("""not in.*allowlist|lan_allowed_ips|ip not allowed""") to "ERROR: 200022",
    Regex("""lan.*tls.*cert|tls certificate.*missing""") to "ERROR: 200023",
    Regex("""tls.*key.*unreadable|private key.*fail""") to "ERROR: 200024",
    Regex("""nonce expired|pairing.*expired""") to "ERROR: 200025",
    Regex("""pairing.*signature|hmac.*mismatch""") to "ERROR: 200026",
    Regex("""daily api|api.*daily.*limit""") to "ERROR: 200027",
    Regex("""burst.*limit|slow down""") to "ERROR: 200028",
    Regex("""concurrent upload|too many uploads""") to "ERROR: 200029",
    Regex("""concurrent search|search already running""") to "ERROR: 200030",
    Regex("""daily data.*cap|daily data.*reached""") to "ERROR: 200031",
    Regex("""storage quota|max_storage_limit.*reached""") to "ERROR: 200032",
    Regex("""invalid.*speed|invalid.*bandwidth|speed limit""") to "ERROR: 200033",
    Regex("""alt.*schedule|schedule.*time""") to "ERROR: 200034",
    Regex("""invalid.*api key|api key.*format""") to "ERROR: 200035",
    Regex("""virustotal.*quota|virustotal.*429""") to "ERROR: 200036",
    Regex("""malwarebazaar.*auth|malwarebazaar.*401""") to "ERROR: 200037",
    Regex("""colab.*auth|colab.*proxy""") to "ERROR: 200038",
    Regex("""webhook.*auth|webhook.*401""") to "ERROR: 200039",
    Regex("""token.*rotat""") to "ERROR: 200040",
    Regex("""read-only scope|write not permitted""") to "ERROR: 200041",
    Regex("""malformed json|invalid json|json decode""") to "ERROR: 200042",
    Regex("""json.*depth|nesting depth""") to "ERROR: 200043",
    Regex("""json.*node|too many json""") to "ERROR: 200044",
    Regex("""header.*too large|431""") to "ERROR: 200045",
    Regex("""405|method not allowed""") to "ERROR: 200046",
    Regex("""provide at least|enter a url|empty url|select a local""") to "ERROR: 300001",
    Regex("""invalid category|category.*name""") to "ERROR: 300005",
    Regex("""max.*storage limit|storage limit""") to "ERROR: 300011",
    Regex("""daily data""") to "ERROR: 300012",
    Regex("""outside allowed|must be inside|outside download workspace""") to "ERROR: 300014",
    Regex("""strict protection blocked""") to "ERROR: 300021",
    Regex("""blocked opening.*unsafe executable""") to "ERROR: 300022",
    Regex("""zip.?bomb|symlink|traversal""") to "ERROR: 300023",
    Regex("""infohash.*length|invalid hash length""") to "ERROR: 300025",
    Regex("""base32.*invalid|invalid base32""") to "ERROR: 300026",
    Regex("""btmh.*invalid|invalid.*multihash""") to "ERROR: 300027",
    Regex("""pure.*v2.*not.*support|btv2.*unsupported|bep 52.*unsupported""") to "ERROR: 300028",
    Regex("""invalid bencode|bencode.*syntax|unterminated (list|dict)""") to "ERROR: 300029",
    Regex("""non-canonical bencode|non-canonical string""") to "ERROR: 300030",
    Regex("""strictly sorted|duplicate.*key|unsorted.*dict""") to "ERROR: 300031",
    Regex("""bencode.*depth""") to "ERROR: 300032",
    Regex("""trailing bytes""") to "ERROR: 300033",
    Regex("""infohash.*mismatch|digest.*mismatch""") to "ERROR: 300034",
    Regex("""null byte|\\x00""") to "ERROR: 300035",
    Regex("""bidi|bidirectional|rtlo""") to "ERROR: 300036",
    Regex("""reserved.*name|reserved filename""") to "ERROR: 300037",
    Regex("""hidden files and folders are blocked|dotfile""") to "ERROR: 300038",
    Regex("""state directory is blocked|state dir""") to "ERROR: 300039",
    Regex("""root escape|escapes.*root""") to "ERROR: 300040",
    Regex("""read-only file system|erofs""") to "ERROR: 300041",
    Regex("""file.*locked|sharing violation|ebusy""") to "ERROR: 300042",
    Regex("""i/o error|read error|eio""") to "ERROR: 300043",
    Regex("""write error|failed writing""") to "ERROR: 300044",
    Regex("""pre-?allocat|fallocate""") to "ERROR: 300045",
    Regex("""partial.*missing|missing.*disk""") to "ERROR: 300046",
    Regex("""magic.?byte|spoofed extension|disguised executable""") to "ERROR: 300047",
    Regex("""disguised archive|polyglot""") to "ERROR: 300048",
    Regex("""double extension""") to "ERROR: 300049",
    Regex("""script payload|shebang""") to "ERROR: 300050",
    Regex("""deep content scan|threat detected""") to "ERROR: 300051",
    Regex("""reputation match|flagged by virustotal|flagged by malwarebazaar""") to "ERROR: 300052",
    Regex("""blocked extension|blocked_extensions""") to "ERROR: 300053",
    Regex("""unsupported vault|unknown vault format""") to "ERROR: 300054",
    Regex("""aad.*mismatch|context mismatch""") to "ERROR: 300055",
    Regex("""kdf.*bound|argon2.*bound|pbkdf2.*bound""") to "ERROR: 300056",
    Regex("""sha-?512.*mismatch|vault.*integrity""") to "ERROR: 300057",
    Regex("""vault.*corrupt|vault.*truncat""") to "ERROR: 300058",
    Regex("""key derivation|argon2.*fail|pbkdf2.*fail""") to "ERROR: 300059",
    Regex("""no valid.*items|batch.*empty""") to "ERROR: 300060",
    Regex("""timed out fetching torrent metadata|metadata.*timed? out|fetching.*metadata.*timeout""") to "ERROR: 400012",
    Regex("""initializing|not ready""") to "ERROR: 400001",
    Regex("""handle not found|job not found|transfer not found""") to "ERROR: 400002",
    Regex("""too many (items|paths) selected for zip|10,?000""") to "ERROR: 400007",
    Regex("""no app can open""") to "ERROR: 400010",
    Regex("""google drive|drive upload|drive is not connected""") to "ERROR: 400011",
    Regex("""no peers|0 peers|no seeders""") to "ERROR: 400013",
    Regex("""tracker.*failure|tracker returned error""") to "ERROR: 400014",
    Regex("""all trackers.*failed|no working tracker""") to "ERROR: 400015",
    Regex("""peer handshake|protocol error""") to "ERROR: 400016",
    Regex("""encryption required|require_crypto""") to "ERROR: 400017",
    Regex("""already in queue""") to "ERROR: 400018",
    Regex("""already on disk|dedupe""") to "ERROR: 400019",
    Regex("""piece.*hash.*fail|hash check fail""") to "ERROR: 400020",
    Regex("""recheck.*fail""") to "ERROR: 400021",
    Regex("""invalid file index|select-file""") to "ERROR: 400022",
    Regex("""select at least one file""") to "ERROR: 400023",
    Regex("""sequential.*unsupported""") to "ERROR: 400024",
    Regex("""super-?seeding.*unsupported""") to "ERROR: 400025",
    Regex("""engine restart failed|session restart""") to "ERROR: 400026",
    Regex("""shutdown.*timeout""") to "ERROR: 400027",
    Regex("""libtorrent.*init|libtorrent.*import""") to "ERROR: 400028",
    Regex("""aria2.*rpc|aria2\.""") to "ERROR: 400029",
    Regex("""aria2.*exit|aria2.*stopped""") to "ERROR: 400030",
    Regex("""rqbit.*init|session::new""") to "ERROR: 400031",
    Regex("""fastresume.*corrupt""") to "ERROR: 400032",
    Regex("""queue.*corrupt|settings\.json\.corrupt""") to "ERROR: 400033",
    Regex("""restore.*partial|could not restore""") to "ERROR: 400034",
    Regex("""archiving cancelled""") to "ERROR: 400035",
    Regex("""decompression.*limit|gzip.*limit|bomb""") to "ERROR: 400036",
    Regex("""zip.*64 gb|zip.*size.*limit""") to "ERROR: 400037",
    Regex("""zip.*write.*fail""") to "ERROR: 400038",
    Regex("""drive.*not mounted|mount.*drive""") to "ERROR: 400039",
    Regex("""drive upload cancelled""") to "ERROR: 400040",
    Regex("""insufficient drive storage""") to "ERROR: 400041",
    Regex("""wss://.*disconnect|webrtc.*tracker""") to "ERROR: 400042",
    Regex("""rtcpeerconnection|ice.*fail""") to "ERROR: 400043",
    Regex("""webrtc mode is enabled""") to "ERROR: 400044",
    Regex("""search query.*empty|search query.*too long""") to "ERROR: 400045",
    Regex("""indexer.*timed? out""") to "ERROR: 400046",
    Regex("""indexer.*parse|malformed.*results""") to "ERROR: 400047",
    Regex("""rss.*parse|invalid.*feed|xml.*error""") to "ERROR: 400048",
    Regex("""too many rss|rss.*limit""") to "ERROR: 400049",
    Regex("""rss.*poll.*fail""") to "ERROR: 400050",
    Regex("""regex.*error|invalid regular expression""") to "ERROR: 400051",
    Regex("""no source uri""") to "ERROR: 400052",
    Regex("""untrusted update url""") to "ERROR: 500001",
    Regex("""missing sha-?256""") to "ERROR: 500002",
    Regex("""checksum.*fail|sha-?256.*fail""") to "ERROR: 500003",
    Regex("""in-app updates are disabled|colab""") to "ERROR: 500005",
    Regex("""apk.*signature|signing.*mismatch""") to "ERROR: 500007",
    Regex("""tamper""") to "ERROR: 500008",
    Regex("""release.*unavailable|no releases found""") to "ERROR: 500009",
    Regex("""github.*rate limit""") to "ERROR: 500010",
    Regex("""update.*interrupt|download.*aborted""") to "ERROR: 500011",
    Regex("""update.*corrupt|bad zip file""") to "ERROR: 500012",
    Regex("""overlay_manifest\.json.*missing""") to "ERROR: 500013",
    Regex("""overlay.*escape|overlay.*traversal""") to "ERROR: 500014",
    Regex("""rollback.*fail""") to "ERROR: 500015",
    Regex("""storage permission|manage_external_storage""") to "ERROR: 500016",
    Regex("""notification permission|post_notifications""") to "ERROR: 500017",
    Regex("""foreground service|background.*restrict""") to "ERROR: 500018",
    Regex("""battery saver""") to "ERROR: 500019",
    Regex("""metered""") to "ERROR: 500020",
    Regex("""thermal""") to "ERROR: 500021",
    Regex("""out of memory|oom|low memory""") to "ERROR: 500022",
    Regex("""uniffi|native library|unsatisfiedlinkerror""") to "ERROR: 500023",
    Regex("""worker cancelled|coroutine.*cancel""") to "ERROR: 500024",
    Regex("""copy failed|clipboard""") to "ERROR: 500025",
    Regex("""qr.*fail|qr.*too long""") to "ERROR: 500026",
    Regex("""share intent|could not read shared""") to "ERROR: 500027",
    Regex("""content://|content uri""") to "ERROR: 500028",
    Regex("""saf.*permission|persisted uri""") to "ERROR: 500029",
    Regex("""file picker.*unavailable|tkinter""") to "ERROR: 500030",
    Regex("""browser.*open.*fail|xdg-open""") to "ERROR: 500031",
    Regex("""reveal.*fail|open folder.*fail""") to "ERROR: 500032",
    Regex("""lock.*timeout|mutex.*poison""") to "ERROR: 500033",
    Regex("""clock skew|system time""") to "ERROR: 500034",
    Regex("""path not found|source.*not found""") to "ERROR: 600001",
    Regex("""refusing to build torrent from a symbolic link""") to "ERROR: 600002",
    Regex("""no files to package|directory is empty|empty folder""") to "ERROR: 600003",
    Regex("""invalid piece|piece_length""") to "ERROR: 600004",
    Regex("""hashing failed|sha1.*read.*fail""") to "ERROR: 600005",
    Regex("""hashing cancelled""") to "ERROR: 600006",
    Regex("""bencode.*write|serialize.*torrent""") to "ERROR: 600007",
    Regex("""write.*\.torrent|save.*\.torrent""") to "ERROR: 600008",
    Regex("""invalid.*torrent name""") to "ERROR: 600009",
    Regex("""no valid trackers""") to "ERROR: 600010",
    Regex("""invalid tracker""") to "ERROR: 600011",
    Regex("""invalid webseed|invalid web seed""") to "ERROR: 600012",
    Regex("""invalid.*batch|batch_id""") to "ERROR: 600013",
    Regex("""batch.*expired|staging.*expired""") to "ERROR: 600014",
    Regex("""batch.*missing|no staged files""") to "ERROR: 600015",
    Regex("""chunk.*write|upload failed \(5""") to "ERROR: 600016",
    Regex("""upload timed out|upload interrupted""") to "ERROR: 600017",
    Regex("""batch exceeds 2 gb""") to "ERROR: 600018",
    Regex("""up to 200 files per batch""") to "ERROR: 600019",
    Regex("""published torrent not found|upload.*not found""") to "ERROR: 600020",
    Regex("""rename failed""") to "ERROR: 600021",
    Regex("""could not remove|delete.*upload.*fail""") to "ERROR: 600022",
    Regex("""start seeding.*fail|could not seed""") to "ERROR: 600023",
    Regex("""stop seeding.*fail""") to "ERROR: 600024",
    Regex("""source.*missing|seed.*source""") to "ERROR: 600025",
    Regex("""seed.*timer|seed_time""") to "ERROR: 600026",
    Regex("""seed ratio.*reached""") to "ERROR: 600027",
    Regex("""private torrent.*tracker""") to "ERROR: 600028",
    Regex("""preview.*unsupported|cannot preview""") to "ERROR: 600029",
    Regex("""416|range not satisfiable""") to "ERROR: 600030",
    Regex("""external file.*delete|failed.*deleting.*files""") to "ERROR: 600031",
    Regex("""no internet|offline|network is unreachable""") to "ERROR: 100001",
    Regex("""timed? out|timeout""") to "ERROR: 100002",
    Regex("""resolve|dns|unreachable|failed to fetch|network error""") to "ERROR: 100003",
    Regex("""ssrf|non-public|\.local hostname|private ip|lan address""") to "ERROR: 100010",
    Regex("""proxy""") to "ERROR: 100021",
    Regex("""returned http \d{3}""") to "ERROR: 100030",
    Regex("""unauthor|invalid.*token|401|403|forbidden""") to "ERROR: 200001",
    Regex("""rate limit|too many requests|429""") to "ERROR: 200012",
    Regex("""too large|exceeds|safety limit|64 mb|2 gb|length limit""") to "ERROR: 200015",
    Regex("""unrecognized input|invalid magnet|invalid infohash|magnet|infohash""") to "ERROR: 300002",
    Regex("""invalid.*torrent|corrupt.*torrent|corrupt""") to "ERROR: 300003",
    Regex("""invalid (value|theme|url)|24-hour time""") to "ERROR: 300004",
    Regex("""not enough storage|low storage|insufficient.*storage|disk.*full|no space|space""") to "ERROR: 300010",
    Regex("""not found|moved or deleted|no existing files""") to "ERROR: 300013",
    Regex("""rename|permission denied|read-only|cannot write""") to "ERROR: 300015",
    Regex("""malware|disguised|lure|security shield|suspicious executable""") to "ERROR: 300020",
    Regex("""decryption failed|passphrase|vault""") to "ERROR: 300024",
    Regex("""cannot be paused|cannot be resumed|pause|resume|recheck|force start""") to "ERROR: 400003",
    Regex("""torrent creation|could not create torrent|publish""") to "ERROR: 400004",
    Regex("""tracker|reannounce""") to "ERROR: 400005",
    Regex("""archive error|zip.*error|zip""") to "ERROR: 400006",
    Regex("""webrtc|webtorrent""") to "ERROR: 400008",
    Regex("""custom search|rss|invalid regex""") to "ERROR: 400009",
    Regex("""overlay""") to "ERROR: 500004",
    Regex("""low battery|battery""") to "ERROR: 500006",
)

internal fun kyokoErrorCode(msg: String): String {
    val s = msg.lowercase()
    EXPLICIT_ERROR_CODE_RX.find(s)?.let { m ->
        return "ERROR: ${m.groupValues[1]}"
    }
    for ((rx, code) in KYOKO_ERROR_RULES) {
        if (rx.containsMatchIn(s)) return code
    }
    return "ERROR: 900000"
}

@Composable
fun KyokoToastBanner(
    toast: ToastMessage,
    onDismiss: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp),
        contentAlignment = Alignment.Center,
    ) {
        if (toast.isError) {
            val code = kyokoErrorCode(toast.text)
            Row(
                modifier = Modifier
                    .clip(KyokoShapes.Pill)
                    .background(palette.popoverBg)
                    .border(0.75.dp, palette.statusDanger.copy(alpha = 0.30f), KyokoShapes.Pill)
                    .padding(horizontal = 14.dp, vertical = 9.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(7.dp)
                        .clip(CircleShape)
                        .background(palette.statusDanger),
                )
                Text(
                    text = code,
                    style = typo.monoCode.copy(fontWeight = FontWeight.SemiBold),
                    color = palette.statusDanger,
                    maxLines = 1,
                )
            }
        } else {
            Row(
                modifier = Modifier
                    .clip(KyokoShapes.Pill)
                    .background(palette.popoverBg)
                    .clickable(onClick = onDismiss)
                    .padding(horizontal = 16.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
            ) {
                KyokoIcon(
                    icon = KyokoIconName.CircleCheck,
                    size = 15.dp,
                    tint = palette.statusOk,
                )
                Text(
                    text = toast.text,
                    style = typo.bodyMedium,
                    color = palette.inkPrimary,
                    textAlign = androidx.compose.ui.text.style.TextAlign.Start,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f, fill = false),
                )
            }
        }
    }
}
