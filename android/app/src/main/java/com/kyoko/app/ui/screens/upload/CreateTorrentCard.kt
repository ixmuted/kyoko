package com.kyoko.app.ui.screens.upload

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.produceState
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoSwitch
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName

import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

private val PieceOptions = listOf(
    0L to "Auto",
    262_144L to "256K",
    1_048_576L to "1M",
    4_194_304L to "4M",
)

@Composable
fun CreateTorrentCard(
    pickedPath: String,
    creating: Boolean,
    hashProgress: Float,
    advancedMode: Boolean = false,
    onPickFolder: () -> Unit,
    onPickFile: () -> Unit,
    onClearPath: () -> Unit = {},
    onCreateAndSeed: (
        path: String,
        name: String,
        trackers: List<String>,
        comment: String,
        pieceLength: Long,
        privateTorrent: Boolean,
        webSeeds: List<String>,
    ) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    var customName by remember { mutableStateOf("") }
    var trackersRaw by remember {
        mutableStateOf(
            listOf(
                "udp://tracker.opentrackr.org:1337/announce",
                "udp://open.stealth.si:80/announce",
                "udp://tracker.torrent.eu.org:451/announce",
                "udp://open.demonii.com:1337/announce",
                "udp://open.tracker.cl:1337/announce",
                "udp://exodus.desync.com:6969/announce",
                "udp://tracker.qu.ax:6969/announce",
                "udp://tracker.dler.org:6969/announce",
                "udp://explodie.org:6969/announce",
                "udp://tracker.tiny-vps.com:6969/announce",
                "udp://tracker.fnix.net:6969/announce",
                "udp://public.popcorn-tracker.org:6969/announce",
                "http://tracker.opentrackr.org:1337/announce",
                "http://tracker2.dler.org:80/announce",
                "http://bt1.archive.org:6969/announce",
                "https://tracker.aburaya.live:443/announce",
                "https://tracker.tamersunion.org:443/announce",
                "https://1.tracker.eu.org:443/announce",
            ).joinToString("\n"),
        )
    }
    var comment by remember { mutableStateOf("") }
    var webSeedsRaw by remember { mutableStateOf("") }
    var pieceIdx by remember { mutableIntStateOf(0) }
    var privateTorrent by remember { mutableStateOf(false) }
    val isPickedFolder by produceState(initialValue = false, key1 = pickedPath) {
        value = if (pickedPath.isBlank()) {
            false
        } else {
            withContext(Dispatchers.IO) {
                runCatching { File(pickedPath).isDirectory }.getOrDefault(false)
            }
        }
    }
    var cachedPath by remember { mutableStateOf(pickedPath) }
    var cachedIsFolder by remember { mutableStateOf(false) }
    if (pickedPath.isNotBlank()) {
        cachedPath = pickedPath
        cachedIsFolder = isPickedFolder
    }

    LaunchedEffect(pickedPath) {
        if (pickedPath.isBlank()) {
            customName = ""
            comment = ""
            webSeedsRaw = ""
        }
    }
    LaunchedEffect(isPickedFolder) {
        if (!isPickedFolder) {
            customName = ""
        }
    }

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(22.dp))
            .background(palette.bgSurface)
            .padding(16.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("Create & Seed Torrent", style = typo.sectionTitle, color = palette.inkPrimary)

        Column(modifier = Modifier.fillMaxWidth()) {
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                M3EPillButton(
                    text = "Pick folder",
                    icon = KyokoIconName.FolderOpen,
                    compact = true,
                    onClick = onPickFolder,
                    modifier = Modifier.weight(1f),
                )
                M3EPillButton(
                    text = "Pick file",
                    icon = KyokoIconName.File,
                    compact = true,
                    onClick = onPickFile,
                    modifier = Modifier.weight(1f),
                )
            }

            AnimatedVisibility(
                visible = pickedPath.isNotBlank(),
                enter = fadeIn(tween(220, easing = FastOutSlowInEasing)) +
                    expandVertically(
                        animationSpec = spring(stiffness = Spring.StiffnessMediumLow, dampingRatio = Spring.DampingRatioNoBouncy),
                        clip = true,
                    ),
                exit = fadeOut(tween(180, easing = FastOutSlowInEasing)) +
                    shrinkVertically(
                        animationSpec = tween(220, easing = FastOutSlowInEasing),
                        clip = true,
                    ),
            ) {
                val clearInteraction = remember { MutableInteractionSource() }
                val clearPressed by clearInteraction.collectIsPressedAsState()
                val clearScale by animateFloatAsState(
                    targetValue = if (clearPressed) 0.86f else 1f,
                    animationSpec = spring(stiffness = Spring.StiffnessMedium, dampingRatio = Spring.DampingRatioMediumBouncy),
                    label = "clearPathScale",
                )
                val clearAlpha by animateFloatAsState(
                    targetValue = if (clearPressed) 0.65f else 1f,
                    animationSpec = tween(durationMillis = 100),
                    label = "clearPathAlpha",
                )
                Box(modifier = Modifier.padding(top = 12.dp)) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(14.dp))
                            .background(palette.bgSurface2)
                            .padding(horizontal = 12.dp, vertical = 10.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        KyokoIcon(if (cachedIsFolder) KyokoIconName.Folder else KyokoIconName.File, size = 16.dp, tint = palette.brandPebble)
                        Text(
                            cachedPath,
                            style = typo.monoCode,
                            color = palette.inkPrimary,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.weight(1f),
                        )
                        if (!creating) {
                            Box(
                                modifier = Modifier
                                    .size(32.dp)
                                    .graphicsLayer {
                                        scaleX = clearScale
                                        scaleY = clearScale
                                        alpha = clearAlpha
                                    }
                                    .clip(KyokoShapes.Pill)
                                    .semantics { contentDescription = "Clear selected path" }
                                    .clickable(
                                        interactionSource = clearInteraction,
                                        indication = null,
                                        role = Role.Button,
                                        onClick = onClearPath,
                                    ),
                                contentAlignment = Alignment.Center,
                            ) {
                                KyokoIcon(KyokoIconName.X, size = 15.dp, tint = palette.inkMuted)
                            }
                        }
                    }
                }
            }

            AnimatedVisibility(
                visible = isPickedFolder,
                enter = fadeIn(tween(220, easing = FastOutSlowInEasing)) +
                    expandVertically(
                        animationSpec = spring(
                            stiffness = Spring.StiffnessMediumLow,
                            dampingRatio = Spring.DampingRatioNoBouncy,
                        ),
                        expandFrom = Alignment.Top,
                        clip = true,
                    ),
                exit = fadeOut(tween(180, easing = FastOutSlowInEasing)) +
                    shrinkVertically(
                        animationSpec = tween(220, easing = FastOutSlowInEasing),
                        shrinkTowards = Alignment.Top,
                        clip = true,
                    ),
            ) {
                Box(modifier = Modifier.padding(top = 12.dp)) {
                    M3ETextField(
                        value = customName,
                        onValueChange = { raw ->
                            customName = raw
                                .filter { ch -> ch != '/' && ch != '\\' && !ch.isISOControl() }
                                .take(120)
                        },
                        label = "Torrent name (optional)",
                        placeholder = "Defaults to folder name",
                    )
                }
            }
        }

        M3ETextField(
            value = comment,
            onValueChange = { comment = it },
            label = "Comment (optional)",
            placeholder = "Shared via Kyoko Android",
        )

        AnimatedVisibility(visible = advancedMode) {
            Column(verticalArrangement = Arrangement.spacedBy(12.dp)) {
                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Text("Piece size", style = typo.caption, color = palette.inkSecondary, modifier = Modifier.padding(start = 4.dp))
                    M3ESegmentedControl(
                        options = PieceOptions.map { it.second },
                        selectedIndex = pieceIdx,
                        onSelect = { pieceIdx = it },
                    )
                }

                M3ETextField(
                    value = trackersRaw,
                    onValueChange = { trackersRaw = it },
                    label = "Trackers",
                    singleLine = false,
                    minLines = 2,
                )

                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    M3ETextField(
                        value = webSeedsRaw,
                        onValueChange = { webSeedsRaw = it },
                        label = "WebSeed URLs (HTTPS only, optional)",
                        placeholder = "https://cdn.example.com/files/",
                        singleLine = false,
                        minLines = 2,
                    )
                    Text(
                        "Public HTTPS URLs only (max 8). HTTP, credentials, and private/LAN targets are blocked.",
                        style = typo.caption,
                        color = palette.inkMuted,
                        modifier = Modifier.padding(start = 4.dp),
                    )
                }

                M3ECardGroup {
                    M3ESegmentedItem(index = 0, count = 1, onClick = { privateTorrent = !privateTorrent }) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text("Private tracker mode", style = typo.cardTitle, color = palette.inkPrimary)
                                Text("Disables DHT & PEX inside .torrent info dict", style = typo.caption, color = palette.inkMuted)
                            }
                            KyokoSwitch(checked = privateTorrent, onCheckedChange = { privateTorrent = it })
                        }
                    }
                }
            }
        }

        AnimatedVisibility(visible = creating) {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("Hashing pieces ${(hashProgress * 100).toInt()}%", style = typo.caption, color = palette.accent)
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(5.dp)
                        .clip(KyokoShapes.Pill)
                        .background(palette.bgSurface2),
                ) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(hashProgress.coerceIn(0.05f, 1f))
                            .height(5.dp)
                            .clip(KyokoShapes.Pill)
                            .background(palette.accent),
                    )
                }
            }
        }

        M3EPillButton(
            text = if (creating) "Building .torrent..." else "Create & Start Seeding",
            icon = KyokoIconName.UploadDrop,
            primary = true,
            enabled = pickedPath.isNotBlank() && !creating,
            onClick = {
                val trackerList = trackersRaw.lines().map { it.trim() }.filter { it.isNotEmpty() }
                val webSeedList = webSeedsRaw.lines()
                    .flatMap { it.split(',') }
                    .map { it.trim() }
                    .filter { it.startsWith("https://", ignoreCase = true) }
                    .distinct()
                    .take(8)
                onCreateAndSeed(
                    pickedPath,
                    if (isPickedFolder) customName.trim() else "",
                    trackerList,
                    comment.trim(),
                    PieceOptions[pieceIdx].first,
                    privateTorrent,
                    webSeedList,
                )
            },
            modifier = Modifier.fillMaxWidth(),
        )
    }
}
