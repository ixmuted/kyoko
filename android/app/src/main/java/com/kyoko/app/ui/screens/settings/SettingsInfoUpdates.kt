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
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.CircularProgressIndicator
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
                "Local client" to "Kyoko runs on your device. There is no account, no cloud proxy and no Kyoko server between you and the network.",
                "Your responsibility" to "Only download and share content you have the right to. Magnet links, torrent files, RSS feeds and search results you use must comply with the laws where you are.",
                "Sharing is uploading" to "BitTorrent uploads pieces to other people while you download and while you seed. Stop seeding or remove a transfer to end this.",
                "Third-party content" to "Search sources, trackers and peers are run by others. Kyoko does not host, check or endorse what they offer.",
                "Your files" to "Delete and Move act on real files and cannot be undone. Read the confirmation before you accept it.",
                "Data and battery" to "Transfers can use a lot of mobile data, storage and battery. Set speed limits or the metered network throttle if that matters.",
                "No warranty" to "The app is provided as is, without any guarantee of availability, speed or fitness for a purpose, to the extent the law allows.",
                "Open source" to "The source code and licence are published in the Kyoko repository on GitHub.",
            )
            1 -> listOf(
                "No tracking" to "Kyoko has no analytics, ads, advertising IDs or crash reporting, and no account.",
                "What peers can see" to "Trackers, DHT nodes and peers can see your IP address and which torrent you are sharing. A torrent client cannot hide this.",
                "Searching" to "A search sends your query to the public sources you search. They receive your IP address and apply their own policies.",
                "Other connections" to "RSS feeds and custom URLs are fetched from the sites you add. GitHub is contacted when you open the update screen.",
                "Proxy and VPN" to "The proxy setting may not carry all traffic, such as DHT and UDP trackers. Use a system VPN if you need everything routed.",
                "Stored on your device" to "Queue, library, published torrents, search history, settings, an engine log that can include torrent names, and playback positions.",
                "Ephemeral mode" to "Search history and playback positions are not saved while it is on. It does not hide you from the network.",
                "Media and gallery" to "Finished media is added to your gallery or music library, where apps you allow to read media can see it.",
                "Permissions" to "Network and foreground service run transfers. Notifications report progress. Storage access, where asked, saves and manages downloads.",
                "Deleting your data" to "Delete all data and Panic wipe clear history and records. They keep active transfers and downloaded files.",
            )
            else -> listOf(
                "Encrypted backups" to "Settings backups use AES-256-GCM with a key derived by PBKDF2-HMAC-SHA512, 200,000 rounds. A lost passphrase cannot be recovered.",
                "Network guards" to "Custom RSS and URL fetches block private network addresses, so a feed cannot probe your router.",
                "Archive safety" to "ZIP export rejects path traversal, so entries cannot escape the archive folder.",
                "File checks" to "Run a scan from Transfer details to flag risky types and see a SHA-512. It is a heuristic, not an antivirus.",
                "Opening downloads" to "Do not install or run programs from sources you do not trust. A torrent name can lie about what is inside.",
                "Sharing files" to "Sharing grants the app you choose temporary read access to the selected files only.",
                "Peer traffic" to "Peer connections are not guaranteed to be encrypted. Treat the swarm as public.",
                "Updates" to "Install releases from the official GitHub page or Google Play only.",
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
) {
    if (!visible) return
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current

    var loading by remember { mutableStateOf(true) }
    var releases by remember { mutableStateOf<List<ReleaseInfo>>(emptyList()) }
    var hasUpdate by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(visible) {
        if (visible) {
            loading = true
            errorMsg = null
            UpdateChecker.fetchReleases(currentVersion)
                .onSuccess { (list, upd) ->
                    releases = list
                    hasUpdate = upd
                }
                .onFailure { errorMsg = it.message ?: "Unable to fetch GitHub releases" }
            loading = false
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
                        repeat(2) { idx ->
                            M3ESegmentedItem(index = idx, count = 2) {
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
                    LazyColumn(
                        modifier = Modifier.fillMaxWidth().heightIn(max = 280.dp),
                        verticalArrangement = Arrangement.spacedBy(KyokoShapes.CardGroupGap),
                    ) {
                        itemsIndexed(releases) { idx, rel ->
                            M3ESegmentedItem(index = idx, count = releases.size) {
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
                                releases.firstOrNull()?.htmlUrl ?: "https://github.com/ixmuted/kyoko/releases"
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
