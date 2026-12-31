package com.kyoko.app.ui.screens.settings

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.runtime.snapshotFlow
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.BuildConfig
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.SkeletonBlock
import com.kyoko.app.ui.components.rememberSkeletonAlpha
import com.kyoko.app.util.ReleaseInfo
import com.kyoko.app.ui.model.AppSettingsUi
import com.kyoko.app.util.UpdateChecker

@Composable
fun SettingsInfoPage() {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var sectionIdx by remember { mutableIntStateOf(0) }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESegmentedControl(
            options = listOf("Terms", "Privacy", "Security"),
            selectedIndex = sectionIdx,
            onSelect = { sectionIdx = it },
        )

        val entries = when (sectionIdx) {
            0 -> listOf(
                "Local-first software" to "Kyoko runs directly on your device with no accounts, cloud relays, or developer-operated backend servers.",
                "Acceptable use" to "You are solely responsible for ensuring that every magnet link, .torrent file, RSS feed, and search query you use complies with applicable law.",
                "Peer-to-peer sharing" to "BitTorrent exchanges pieces with other swarm participants while downloading and when seeding. Pause or remove a transfer to stop sharing.",
                "Third-party sources" to "Public search indexes, trackers, and peers are operated by independent third parties. Kyoko does not host, verify, or endorse external content.",
                "Destructive file actions" to "Delete and Move operate on real files on your device and cannot be undone. Confirm target folders carefully before proceeding.",
                "Data, storage & battery" to "Transfers can consume significant data, storage, and battery. Use speed caps, daily data limits, storage caps, power optimization, and low-battery auto-pause (up to 20%).",
                "Incoming links & files" to "External .torrent files are validated and require your confirmation before downloading; file:// URIs from external apps are rejected.",
                "Security scan disclaimer" to "Malware Guard and automated security scans are heuristic and hash-reputation checks only—they are not 100% accurate, may miss new or disguised threats or flag safe tools, and do not guarantee file safety.",
                "No warranty & license" to "Provided \"as is\" under the MIT License without warranty of availability, speed, or fitness for a particular purpose. Source code is published on GitHub.",
            )
            1 -> listOf(
                "Zero tracking & telemetry" to "Kyoko collects no analytics, usage metrics, crash reports, advertising identifiers, or personal account data.",
                "Swarm visibility" to "Trackers, DHT nodes, and peers can observe your IP address and active torrent infohashes. Use a system VPN or configured proxy if IP privacy is required.",
                "Searches & external feeds" to "Search queries are sent only to the indexers or custom URLs you select. RSS feeds and custom URLs contact only the hosts you configure.",
                "Proxy & kill switch" to "Proxy routing is fail-closed for HTTP/RSS/search fetches and skips local DNS resolution when proxied. The proxy kill switch pauses transfers if your configured proxy becomes unreachable.",
                "Updates & TLS" to "Automatic update checks periodically query GitHub Releases in the background (at most once every 12 hours) to notify you of new versions; you can disable this anytime in Settings → Notifications → Software updates. Manual checks also contact GitHub when you open the Updates dialog. Network connections enforce HTTPS with platform TLS verification and block cleartext HTTP.",
                "Local data on device" to "Queue state, transfer history, created torrents, search history, settings, and diagnostic logs remain strictly inside app storage and download folders. Device-to-device backups exclude app state.",
                "Ephemeral mode" to "Keeps searches, logs, and session traces in memory only without writing them to disk, and redacts transfer names in notifications and widgets. It does not conceal traffic from the swarm.",
                "Offline-first malware scanning" to "Malware checks run 100% offline on Android by default with zero uploads. Optional Advanced-only online hash lookup sends SHA-256 hashes only (never files or filenames) to CIRCL Hashlookup, and VirusTotal or MalwareBazaar if you add API keys. It stops automatically in Anonymous or Kill Switch mode.",
                "Notifications & clipboard" to "Transfer notifications use private lock-screen visibility to redact torrent names. Copied magnets, hashes, and sensitive settings are marked sensitive on supported Android versions.",
                "Permissions" to "Network and foreground service keep transfers running; notifications show progress; storage access saves downloads. File sharing is scoped strictly to Kyoko download and torrent directories.",
                "Panic wipe & deletion" to "Panic wipe clears history, searches, uploads, logs, queue state, resume data, temporary ZIPs, and staging files. Active downloaded files remain unless you explicitly clear them.",
            )
            else -> listOf(
                "Hardened transport & SSRF guards" to "External HTTP(S), RSS, and .torrent fetches enforce HTTPS where applicable, validate every redirect hop, block private/loopback/CGNAT/link-local IPs, pin resolved IPs to prevent DNS rebinding, and cap response sizes.",
                "Fail-closed proxy enforcement" to "Invalid proxy configurations fail closed rather than falling back to direct connections. UDP trackers are excluded when anonymous mode or proxy routing is active.",
                "Encrypted backups (E2EE)" to "Settings vaults (KYOKO-E2EE-VAULT-2) use Argon2id (64 MiB) + AES-256-GCM with feature-bound HMAC-SHA512 subkeys, Kyoko origin & integrity seals, 12+ character passphrases, strict .json verification, random salt and nonce, and in-memory key clearing. Lost passphrases cannot be recovered.",
                "Symlink & path containment" to "ZIP export, torrent creation, file browsing, and deletion reject path traversal, skip symlinks, guard against symlink loops, and keep operations strictly inside permitted directories.",
                "Scoped FileProvider & intent safety" to "Android file sharing is limited to Kyoko download and created-torrent folders. External intents reject file:// URIs and require user confirmation before importing .torrent files.",
                "Offline malware & integrity checks" to "Protection levels (Off, Normal, Strict) inspect up to 10,000 files offline for risky extensions, BiDi spoofing, executable headers, PE entropy/packers/Import Tables, APK permissions, Office/OLE2 macros, PDF active actions, scripts, RAR/7z/compressed-TAR/nested archives, README-password bait, media bait, and zip bombs alongside SHA-256/SHA-512 digests, quarantining high-risk payloads automatically. Scans are automated checks only and not 100% accurate.",
                "Atomic private storage" to "State files use unique temp files, fsync, and owner-only permissions (0600) where supported, with corrupt configuration backed up instead of silently downgraded.",
                "Verified releases" to "Install updates only from the official GitHub Releases page or Google Play. Do not open or execute untrusted downloaded binaries.",
            )
        }

        M3ECardGroup {
            entries.forEachIndexed { idx, (head, body) ->
                M3ESegmentedItem(index = idx, count = entries.size) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(head, style = typo.cardTitle, color = palette.inkPrimary)
                        Text(body, style = typo.body, color = palette.inkSecondary)
                    }
                }
            }
        }
    }
}

@Composable
fun UpdatesDialog(
    visible: Boolean,
    currentVersion: String,
    onDismiss: () -> Unit,
    settings: AppSettingsUi? = null,
) {
    if (!visible) return
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current

    var loading by remember { mutableStateOf(true) }
    var loadingMore by remember { mutableStateOf(false) }
    var page by remember { mutableIntStateOf(1) }
    var hasMore by remember { mutableStateOf(false) }
    var releases by remember { mutableStateOf<List<ReleaseInfo>>(emptyList()) }
    var hasUpdate by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }
    val listState = rememberLazyListState()

    LaunchedEffect(visible) {
        if (visible) {
            loading = true
            loadingMore = false
            page = 1
            hasMore = false
            errorMsg = null
            UpdateChecker.fetchReleasesPage(currentVersion, page = 1, perPage = 6, settings = settings)
                .onSuccess { res ->
                    releases = res.items
                    hasUpdate = res.hasUpdate
                    hasMore = res.hasMore
                }
                .onFailure { errorMsg = it.message ?: "Unable to fetch GitHub releases" }
            loading = false
        }
    }

    LaunchedEffect(listState, visible) {
        if (!visible) return@LaunchedEffect
        snapshotFlow {
            val lastVisible = listState.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: -1
            val canLoadMore = !loading && !loadingMore && hasMore && releases.isNotEmpty()
            canLoadMore && lastVisible >= releases.lastIndex - 1
        }.collect { shouldLoad ->
            if (!shouldLoad || loading || loadingMore || !hasMore) return@collect
            loadingMore = true
            try {
                val nextPage = page + 1
                UpdateChecker.fetchReleasesPage(currentVersion, page = nextPage, perPage = 6, settings = settings)
                    .onSuccess { res ->
                        val existingTags = releases.mapTo(HashSet()) { it.tag }
                        val fresh = res.items.filter { it.tag !in existingTags }
                        releases = releases + fresh
                        page = nextPage
                        hasMore = res.hasMore && fresh.isNotEmpty()
                    }
                    .onFailure { hasMore = false }
            } finally {
                loadingMore = false
            }
        }
    }

    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("Software Updates", style = typo.sheetTitle, color = palette.inkPrimary)
            if (loading) {
                val shimmerAlpha = rememberSkeletonAlpha()
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    SkeletonBlock(alpha = shimmerAlpha, width = 180.dp, height = 14.dp, corner = 7.dp)
                    M3ECardGroup {
                        repeat(3) { idx ->
                            M3ESegmentedItem(index = idx, count = 3) {
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                        verticalAlignment = Alignment.CenterVertically,
                                    ) {
                                        SkeletonBlock(alpha = shimmerAlpha, width = 110.dp, height = 14.dp, corner = 7.dp)
                                        SkeletonBlock(alpha = shimmerAlpha, width = 64.dp, height = 11.dp, corner = 6.dp)
                                    }
                                    SkeletonBlock(alpha = shimmerAlpha, height = 11.dp, corner = 6.dp)
                                    SkeletonBlock(alpha = shimmerAlpha, width = 200.dp, height = 11.dp, corner = 6.dp)
                                }
                            }
                        }
                    }
                    Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        SkeletonBlock(alpha = shimmerAlpha, height = 42.dp, corner = 21.dp, modifier = Modifier.weight(1f))
                        SkeletonBlock(alpha = shimmerAlpha, height = 42.dp, corner = 21.dp, modifier = Modifier.weight(1f))
                    }
                }
            } else {
                Text(
                    text = when {
                        errorMsg != null -> errorMsg.orEmpty()
                        hasUpdate -> "Update available (${releases.firstOrNull()?.tag})"
                        else -> "You're up to date (v$currentVersion)"
                    },
                    style = typo.bodyMedium,
                    color = if (hasUpdate) palette.accent else palette.inkSecondary,
                )

                if (releases.isNotEmpty()) {
                    val shimmerAlpha = rememberSkeletonAlpha()
                    val totalRows = releases.size + if (loadingMore) 2 else 0
                    LazyColumn(
                        state = listState,
                        modifier = Modifier.fillMaxWidth().heightIn(max = 300.dp),
                        verticalArrangement = Arrangement.spacedBy(KyokoShapes.CardGroupGap),
                    ) {
                        itemsIndexed(releases, key = { _, r -> r.tag.ifBlank { r.name } }) { idx, rel ->
                            M3ESegmentedItem(index = idx, count = totalRows) {
                                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.SpaceBetween,
                                    ) {
                                        Text(rel.name, style = typo.cardTitle, color = palette.inkPrimary)
                                        Text(rel.publishedAt, style = typo.monoMetric, color = palette.inkMuted)
                                    }
                                    if (rel.notes.isNotBlank()) {
                                        Text(UpdateChecker.summarize(rel.notes), style = typo.caption, color = palette.inkSecondary)
                                    }
                                }
                            }
                        }
                        if (loadingMore) {
                            items(2, key = { "rel_skel_$it" }) { sIdx ->
                                M3ESegmentedItem(index = releases.size + sIdx, count = totalRows) {
                                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Row(
                                            modifier = Modifier.fillMaxWidth(),
                                            horizontalArrangement = Arrangement.SpaceBetween,
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            SkeletonBlock(alpha = shimmerAlpha, width = 110.dp, height = 14.dp, corner = 7.dp)
                                            SkeletonBlock(alpha = shimmerAlpha, width = 64.dp, height = 11.dp, corner = 6.dp)
                                        }
                                        SkeletonBlock(alpha = shimmerAlpha, height = 11.dp, corner = 6.dp)
                                        SkeletonBlock(alpha = shimmerAlpha, width = 180.dp, height = 11.dp, corner = 6.dp)
                                    }
                                }
                            }
                        }
                    }
                }

                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    M3EPillButton(
                        text = "View",
                        onClick = {
                            // Play builds must update through Play, so they never link to an APK.
                            val target = if (BuildConfig.PLAY_BUILD) {
                                "https://play.google.com/store/apps/details?id=${context.packageName}"
                            } else {
                                "https://github.com/ixmuted/kyoko/releases"
                            }
                            openLink(context, target)
                        },
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(text = "Done", primary = true, onClick = onDismiss, modifier = Modifier.weight(1f))
                }
            }
        }
    }
}

private fun openLink(context: android.content.Context, url: String) {
    runCatching {
        context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }
}

@Composable
fun HelpDialog(onDismiss: () -> Unit) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val links = listOf(
        Triple("GitHub", "Source code and releases", "https://github.com/ixmuted/kyoko"),
        Triple("Documentation", "User guide", "https://github.com/ixmuted/kyoko/blob/main/docs/GUIDE.md"),
        Triple("Report a problem", "Open an issue on GitHub", "https://github.com/ixmuted/kyoko/issues"),
    )
    val icons = listOf(KyokoIconName.GitHub, KyokoIconName.Book, KyokoIconName.TriangleAlert)

    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("Help", style = typo.sheetTitle, color = palette.inkPrimary)
            M3ECardGroup {
                links.forEachIndexed { index, (title, subtitle, url) ->
                    M3EActionTile(
                        title = title,
                        subtitle = subtitle,
                        icon = icons[index],
                        index = index,
                        count = links.size,
                        onClick = { openLink(context, url) },
                    )
                }
            }
            M3EPillButton(text = "Close", onClick = onDismiss, modifier = Modifier.fillMaxWidth())
        }
    }
}
