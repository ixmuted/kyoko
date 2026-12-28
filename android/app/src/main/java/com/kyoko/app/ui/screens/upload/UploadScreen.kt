package com.kyoko.app.ui.screens.upload

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.BusyOverlay
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.icons.EmptyStateIllustration
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.screens.workstation.StatusPill
import com.kyoko.app.util.Formatters
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.runtime.LaunchedEffect
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.util.FuzzySearch


@Composable
fun UploadScreen(
    uploads: List<UploadRecordUi>,
    listState: LazyListState,
    heroProgress: Float,
    pickedPath: String,
    creating: Boolean,
    hashProgress: Float,
    selectedUploadIds: Set<String>,
    onToggleSelectUpload: (String) -> Unit,
    onEnterSelection: (String) -> Unit,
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
    ) -> Unit,
    onInspectUpload: (UploadRecordUi) -> Unit,
    seedingHashes: Set<String> = emptySet(),
    busy: Map<String, Float> = emptyMap(),
    advancedMode: Boolean = false,
    onFilteredIdsChanged: (Set<String>) -> Unit = {},
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val selectionMode = selectedUploadIds.isNotEmpty()
    var searchQuery by remember { mutableStateOf("") }
    val filteredUploads = remember(uploads, searchQuery) {
        val q = searchQuery.trim()
        if (q.isEmpty()) {
            uploads
        } else {
            uploads.mapIndexedNotNull { idx, u ->
                val sc = FuzzySearch.score(q, u.name, u.infoHash, u.targetPath)
                if (sc > 0) Triple(sc, -idx, u) else null
            }.sortedWith(compareByDescending<Triple<Int, Int, UploadRecordUi>> { it.first }.thenByDescending { it.second })
                .map { it.third }
        }
    }
    LaunchedEffect(filteredUploads) {
        onFilteredIdsChanged(filteredUploads.map { it.id }.toSet())
    }

    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 92.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        item(key = "hero") {
            Text(
                "Create and seed .torrent files",
                style = typo.caption,
                color = palette.inkMuted,
            )
        }

        item(key = "creator") {
            CreateTorrentCard(
                pickedPath = pickedPath,
                creating = creating,
                hashProgress = hashProgress,
                advancedMode = advancedMode,
                onPickFolder = onPickFolder,
                onPickFile = onPickFile,
                onClearPath = onClearPath,
                onCreateAndSeed = onCreateAndSeed,
            )
        }

        item(key = "pub_header") {
            M3ESectionLabel("Published Torrents (${filteredUploads.size})")
        }

        if (uploads.isNotEmpty() || searchQuery.isNotEmpty()) {
            item(key = "pub_search") {
                M3ETextField(
                    value = searchQuery,
                    onValueChange = { searchQuery = it },
                    placeholder = "Search published torrents…",
                    leadingIcon = KyokoIconName.Search,
                    trailingContent = {
                        AnimatedVisibility(
                            visible = searchQuery.isNotEmpty(),
                            enter = fadeIn(tween(150, easing = FastOutSlowInEasing)) + scaleIn(initialScale = 0.78f, animationSpec = tween(160, easing = FastOutSlowInEasing)),
                            exit = fadeOut(tween(120, easing = FastOutSlowInEasing)) + scaleOut(targetScale = 0.78f, animationSpec = tween(130, easing = FastOutSlowInEasing)),
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(24.dp)
                                    .clip(KyokoShapes.Pill)
                                    .clickable(
                                        interactionSource = remember { MutableInteractionSource() },
                                        indication = null,
                                    ) { searchQuery = "" },
                                contentAlignment = Alignment.Center,
                            ) {
                                KyokoIcon(KyokoIconName.X, size = 14.dp, tint = palette.inkMuted)
                            }
                        }
                    },
                )
            }
        }

        if (filteredUploads.isEmpty()) {
            item(key = "empty") {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(22.dp))
                        .background(palette.bgSurface)
                        .padding(horizontal = 24.dp, vertical = 26.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    EmptyStateIllustration("upload")
                    Text(
                        if (searchQuery.isNotBlank()) "No matching torrents" else "No published torrents yet",
                        style = typo.sheetTitle,
                        color = palette.inkPrimary,
                    )
                    Text(
                        if (searchQuery.isNotBlank()) {
                            "Try a different search term."
                        } else {
                            "Pick a folder or media file above to generate a BitTorrent manifest and magnet URI."
                        },
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                }
            }
        } else {
            itemsIndexed(filteredUploads, key = { _, u -> u.id }) { idx, u ->
                val isSelected = u.id in selectedUploadIds
                BusyOverlay(progress = busy[u.id], modifier = Modifier.animateItem()) {
                M3ECardGroup {
                    M3ESegmentedItem(
                        index = idx,
                        count = filteredUploads.size,
                        selected = isSelected,
                        onClick = {
                            if (selectionMode) onToggleSelectUpload(u.id) else onInspectUpload(u)
                        },
                        onLongClick = {
                            if (selectionMode) onToggleSelectUpload(u.id) else onEnterSelection(u.id)
                        },
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            // Morph the 38dp leading badge in-place for zero horizontal text reflow or jank.
                            val badgeCorner by animateDpAsState(
                                targetValue = if (selectionMode) 19.dp else 12.dp,
                                animationSpec = spring(
                                    dampingRatio = Spring.DampingRatioNoBouncy,
                                    stiffness = Spring.StiffnessMedium,
                                ),
                                label = "upBadgeCorner_${u.id}",
                            )
                            val badgeBg by animateColorAsState(
                                targetValue = when {
                                    selectionMode && isSelected -> palette.accent
                                    else -> palette.bgSurface2
                                },
                                animationSpec = tween(160, easing = FastOutSlowInEasing),
                                label = "upBadgeBg_${u.id}",
                            )
                            val badgeBorder by animateColorAsState(
                                targetValue = when {
                                    selectionMode && isSelected -> palette.accent
                                    selectionMode -> palette.borderStrong
                                    else -> palette.bgSurface2
                                },
                                animationSpec = tween(160, easing = FastOutSlowInEasing),
                                label = "upBadgeBorder_${u.id}",
                            )
                            val badgeScale by animateFloatAsState(
                                targetValue = if (selectionMode && isSelected) 1.0f else if (selectionMode) 0.92f else 1.0f,
                                animationSpec = spring(
                                    dampingRatio = Spring.DampingRatioMediumBouncy,
                                    stiffness = Spring.StiffnessMediumLow,
                                ),
                                label = "upBadgeScale_${u.id}",
                            )
                            val chevronAlpha by animateFloatAsState(
                                targetValue = if (selectionMode) 0f else 1f,
                                animationSpec = tween(140, easing = FastOutSlowInEasing),
                                label = "upChevronAlpha_${u.id}",
                            )
                            Box(
                                modifier = Modifier
                                    .size(38.dp)
                                    .graphicsLayer {
                                        scaleX = badgeScale
                                        scaleY = badgeScale
                                    }
                                    .clip(RoundedCornerShape(badgeCorner))
                                    .background(badgeBg)
                                    .border(1.5.dp, badgeBorder, RoundedCornerShape(badgeCorner)),
                                contentAlignment = Alignment.Center,
                            ) {
                                AnimatedContent(
                                    targetState = if (!selectionMode) 0 else if (isSelected) 2 else 1,
                                    transitionSpec = {
                                        (fadeIn(tween(140, easing = FastOutSlowInEasing)) +
                                            scaleIn(initialScale = 0.72f, animationSpec = tween(150, easing = FastOutSlowInEasing))) togetherWith
                                            (fadeOut(tween(100, easing = FastOutSlowInEasing)) +
                                                scaleOut(targetScale = 0.72f, animationSpec = tween(110, easing = FastOutSlowInEasing)))
                                    },
                                    label = "upBadgeIcon_${u.id}",
                                ) { state ->
                                    when (state) {
                                        0 -> KyokoIcon(KyokoIconName.UploadDrop, size = 18.dp, tint = palette.brandPebble)
                                        2 -> KyokoIcon(KyokoIconName.Check, size = 16.dp, tint = palette.btnPrimaryInk)
                                        else -> Box(modifier = Modifier.size(16.dp))
                                    }
                                }
                            }
                            val isRowSeeding = u.infoHash.lowercase() in seedingHashes
                            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Text(
                                        u.name,
                                        style = typo.cardTitle,
                                        color = palette.inkPrimary,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.weight(1f),
                                    )
                                    if (isRowSeeding) {
                                        StatusPill(status = "seeding")
                                    }
                                }
                                Text(
                                    "${Formatters.formatBytes(u.totalSize)} • ${u.fileCount} files • ${Formatters.formatRelativeTime(u.createdAt)}",
                                    style = typo.monoMetric,
                                    color = palette.inkMuted,
                                )
                            }
                            Box(modifier = Modifier.graphicsLayer { alpha = chevronAlpha }) {
                                KyokoIcon(KyokoIconName.ChevronRight, size = 16.dp, tint = palette.inkSubtle)
                            }
                        }
                    }
                }
                }
            }
        }
    }
}
