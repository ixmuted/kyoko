package com.kyoko.app.ui.screens.workstation

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.BusyOverlay
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.ScrollToTopButton
import kotlinx.coroutines.launch
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.icons.KyokoLogoMark
import com.kyoko.app.util.Formatters

@Composable
fun WorkstationScreen(
    snapshot: EngineSnapshotUi,
    listState: LazyListState,
    heroProgress: Float,
    selectedJobIds: Set<String>,
    onToggleSelectJob: (String) -> Unit,
    onEnterSelection: (String) -> Unit,
    onOpenAddModal: () -> Unit,
    onOpenTorrentPicker: () -> Unit,
    onOpenSearchSheet: () -> Unit,
    onInspectJob: (JobUi) -> Unit,
    onTogglePauseJob: (JobUi) -> Unit,
    greetingOverride: String? = null,
    busy: Map<String, Float> = emptyMap(),
    isOffline: Boolean = false,
    historyItems: List<HistoryItemUi> = emptyList(),
    lastSeenLibraryAtSec: Long = 0L,
    onOpenLibrary: () -> Unit = {},
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val scope = rememberCoroutineScope()

    var filterMode by remember { mutableStateOf("all") }
    var sortMode by remember { mutableStateOf("newest") }
    var filterMenuOpen by remember { mutableStateOf(false) }
    var sortMenuOpen by remember { mutableStateOf(false) }

    val activeQueueJobs = remember(snapshot.jobs) {
        snapshot.jobs.filter { job ->
            val st = job.status.lowercase()
            val isUpload = job.category.equals("Uploads", ignoreCase = true)
            val isDoneOrSeeding = st == "seeding" || st == "complete" || st == "completed" || job.pct >= 99.9
            !isUpload && !isDoneOrSeeding
        }
    }

    val filteredJobs = remember(activeQueueJobs, filterMode, sortMode) {
        val base = activeQueueJobs.filter { job ->
            val st = job.status.lowercase()
            when (filterMode) {
                "all" -> true
                "downloading" -> st == "downloading" || st == "resolving" || st == "checking"
                "seeding" -> st == "seeding" || st == "completed" || st == "complete"
                "paused" -> st == "paused" || st == "queued"
                "error" -> st == "error" || st == "failed"
                else -> job.category.equals(filterMode, ignoreCase = true)
            }
        }
        when (sortMode) {
            "speed" -> base.sortedByDescending { it.dlSpeed + it.ulSpeed }
            "progress" -> base.sortedByDescending { it.pct }
            "name" -> base.sortedBy { it.name.lowercase() }
            "size" -> base.sortedByDescending { it.totalBytes }
            else -> base
        }
    }

    val selectionMode = selectedJobIds.isNotEmpty()
    val visibleCategories = remember(snapshot.settings.categories) {
        snapshot.settings.categories.filter { it.isNotBlank() && it != "Default" }
    }

    if (activeQueueJobs.isEmpty()) {
        val greeting = remember(greetingOverride) { greetingOverride ?: HomeGreetings.pickGreeting() }
        val isLowStorage = snapshot.vmFree in 1L..(512L * 1024L * 1024L)
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(horizontal = 32.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.Center,
        ) {
            KyokoLogoMark(size = 44.dp)
            Spacer(Modifier.height(18.dp))
            Text(
                text = greeting,
                style = typo.heroTitle,
                color = palette.inkPrimary,
                textAlign = TextAlign.Center,
            )
            if (snapshot.vmFree > 0L) {
                Spacer(Modifier.height(8.dp))
                Text(
                    text = if (isLowStorage) {
                        "Low storage • ${Formatters.formatBytes(snapshot.vmFree)} free"
                    } else {
                        "${Formatters.formatBytes(snapshot.vmFree)} available"
                    },
                    style = typo.body,
                    color = if (isLowStorage) palette.statusWarn else palette.inkMuted,
                    textAlign = TextAlign.Center,
                )
            }
            val seedingCount = remember(snapshot.jobs) {
                snapshot.jobs.count { it.status.equals("seeding", ignoreCase = true) }
            }
            val seedingHashes = remember(snapshot.jobs) {
                snapshot.jobs
                    .filter { it.status.equals("seeding", ignoreCase = true) && it.infoHash.isNotBlank() }
                    .map { it.infoHash.lowercase() }
                    .toSet()
            }
            val unseenCompletedCount = remember(historyItems, lastSeenLibraryAtSec, seedingHashes) {
                historyItems.count { item ->
                    item.status.equals("complete", ignoreCase = true) &&
                        item.finishedAt > lastSeenLibraryAtSec &&
                        (item.infoHash.isBlank() || item.infoHash.lowercase() !in seedingHashes)
                }
            }
            // Hold the last non-zero count during exit animations so fading text never flashes "0".
            var displaySeedingCount by remember { mutableIntStateOf(seedingCount) }
            androidx.compose.runtime.LaunchedEffect(seedingCount) {
                if (seedingCount > 0) displaySeedingCount = seedingCount
            }
            var displayCompletedCount by remember { mutableIntStateOf(unseenCompletedCount) }
            androidx.compose.runtime.LaunchedEffect(unseenCompletedCount) {
                if (unseenCompletedCount > 0) displayCompletedCount = unseenCompletedCount
            }

            val statusEnter = fadeIn(
                animationSpec = tween(durationMillis = 280, easing = KyokoMotion.EaseSheetIn),
            ) + expandVertically(
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMediumLow,
                ),
                expandFrom = Alignment.Top,
            ) + slideInVertically(
                animationSpec = tween(durationMillis = 280, easing = KyokoMotion.EaseSheetIn),
                initialOffsetY = { it / 3 },
            )
            val statusExit = fadeOut(
                animationSpec = tween(durationMillis = 240, easing = KyokoMotion.EaseSheetOut),
            ) + shrinkVertically(
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMediumLow,
                ),
                shrinkTowards = Alignment.Top,
            ) + slideOutVertically(
                animationSpec = tween(durationMillis = 240, easing = KyokoMotion.EaseSheetOut),
                targetOffsetY = { -it / 4 },
            )

            AnimatedVisibility(
                visible = seedingCount > 0,
                enter = statusEnter,
                exit = statusExit,
                label = "seedingStatusVisibility",
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Spacer(Modifier.height(10.dp))
                    AnimatedContent(
                        targetState = displaySeedingCount,
                        transitionSpec = {
                            fadeIn(tween(200, easing = KyokoMotion.EaseSheetIn)) togetherWith
                                fadeOut(tween(140, easing = KyokoMotion.EaseSheetOut))
                        },
                        label = "seedingStatusCount",
                    ) { count ->
                        Text(
                            text = "$count seeding in Library",
                            style = typo.caption,
                            color = palette.inkMuted,
                            textAlign = TextAlign.Center,
                            modifier = Modifier
                                .clip(KyokoShapes.Pill)
                                .clickable(onClick = onOpenLibrary)
                                .padding(horizontal = 10.dp, vertical = 3.dp),
                        )
                    }
                }
            }
            AnimatedVisibility(
                visible = unseenCompletedCount > 0,
                enter = statusEnter,
                exit = statusExit,
                label = "completedStatusVisibility",
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Spacer(Modifier.height(if (seedingCount > 0) 2.dp else 10.dp))
                    AnimatedContent(
                        targetState = displayCompletedCount,
                        transitionSpec = {
                            fadeIn(tween(200, easing = KyokoMotion.EaseSheetIn)) togetherWith
                                fadeOut(tween(140, easing = KyokoMotion.EaseSheetOut))
                        },
                        label = "completedStatusCount",
                    ) { count ->
                        Text(
                            text = "$count completed in Library",
                            style = typo.caption,
                            color = palette.inkMuted,
                            textAlign = TextAlign.Center,
                            modifier = Modifier
                                .clip(KyokoShapes.Pill)
                                .clickable(onClick = onOpenLibrary)
                                .padding(horizontal = 10.dp, vertical = 3.dp),
                        )
                    }
                }
            }
        }
    } else {
        var scrollingUp by remember { mutableStateOf(false) }
        LaunchedEffect(listState) {
            var prevIdx = listState.firstVisibleItemIndex
            var prevOff = listState.firstVisibleItemScrollOffset
            snapshotFlow { listState.firstVisibleItemIndex to listState.firstVisibleItemScrollOffset }
                .collect { (idx, off) ->
                    if (idx == 0 && off == 0) {
                        scrollingUp = false
                    } else if (idx < prevIdx || (idx == prevIdx && off < prevOff - 8)) {
                        scrollingUp = true
                    } else if (idx > prevIdx || (idx == prevIdx && off > prevOff + 8)) {
                        scrollingUp = false
                    }
                    prevIdx = idx
                    prevOff = off
                }
        }
        val showTopButton by remember {
            derivedStateOf { scrollingUp && listState.firstVisibleItemIndex >= 12 }
        }
        Box(modifier = Modifier.fillMaxSize()) {
        LazyColumn(
            state = listState,
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 92.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item(key = "hero") {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text("Transfers", style = typo.heroTitle, color = palette.inkPrimary)
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        if (snapshot.batterySaverActive) {
                            StateBadgePill("Battery Saver", palette.statusWarnSoft, palette.statusWarn)
                        }
                        if (snapshot.meteredActive) {
                            StateBadgePill("Metered", palette.accentTint, palette.accent)
                        }
                    }
                }
            }

            item(key = "stats") {
                WorkstationStatsGrid(snapshot = snapshot, isOffline = isOffline)
            }

            item(key = "list_header") {
                val filterDisplayLabel = when (filterMode) {
                    "downloading" -> "Downloading"
                    "seeding" -> "Seeding"
                    "paused" -> "Paused"
                    "error" -> "Failed"
                    else -> filterMode.replaceFirstChar { it.titlecase() }
                }
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(top = 4.dp),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = if (filterMode == "all") {
                            "${filteredJobs.size} ${if (filteredJobs.size == 1) "item" else "items"}"
                        } else {
                            "$filterDisplayLabel (${filteredJobs.size})"
                        },
                        style = typo.sectionTitle,
                        color = palette.inkPrimary,
                    )
                    Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                        Box {
                            val filterLabel = if (filterMode == "all") "Filter" else filterDisplayLabel
                            SmallFilterPill(
                                text = filterLabel,
                                icon = KyokoIconName.Filter,
                                active = filterMode != "all",
                                onClick = { filterMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = filterMenuOpen,
                                onDismissRequest = { filterMenuOpen = false },
                                items = buildList {
                                    add(KyokoMenuItem("all", "All", selected = filterMode == "all") { filterMode = "all" })
                                    add(KyokoMenuItem("downloading", "Downloading", selected = filterMode == "downloading") { filterMode = "downloading" })
                                    add(KyokoMenuItem("seeding", "Seeding", selected = filterMode == "seeding") { filterMode = "seeding" })
                                    add(KyokoMenuItem("paused", "Paused", selected = filterMode == "paused") { filterMode = "paused" })
                                    add(KyokoMenuItem("error", "Failed", selected = filterMode == "error") { filterMode = "error" })
                                    visibleCategories.forEachIndexed { i, cat ->
                                        add(
                                            KyokoMenuItem(
                                                id = "cat_$cat",
                                                label = cat,
                                                icon = KyokoIconName.Tag,
                                                selected = filterMode.equals(cat, ignoreCase = true),
                                                dividerBefore = i == 0,
                                                onClick = { filterMode = cat },
                                            ),
                                        )
                                    }
                                },
                            )
                        }

                        Box {
                            SmallFilterPill(
                                text = when (sortMode) {
                                    "newest" -> "Sort"
                                    else -> sortMode.replaceFirstChar { it.uppercase() }
                                },
                                icon = KyokoIconName.SortLines,
                                active = sortMode != "newest",
                                onClick = { sortMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = sortMenuOpen,
                                onDismissRequest = { sortMenuOpen = false },
                                items = listOf(
                                    KyokoMenuItem("newest", "Recent", selected = sortMode == "newest") { sortMode = "newest" },
                                    KyokoMenuItem("speed", "Speed", selected = sortMode == "speed") { sortMode = "speed" },
                                    KyokoMenuItem("progress", "Progress", selected = sortMode == "progress") { sortMode = "progress" },
                                    KyokoMenuItem("name", "Name", selected = sortMode == "name") { sortMode = "name" },
                                    KyokoMenuItem("size", "Size", selected = sortMode == "size") { sortMode = "size" },
                                ),
                            )
                        }
                    }
                }
            }

            if (filteredJobs.isEmpty()) {
                item(key = "filtered_empty") {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(vertical = 32.dp),
                        contentAlignment = Alignment.Center,
                    ) {
                        Text(
                            text = "No matching transfers",
                            style = typo.body,
                            color = palette.inkMuted,
                        )
                    }
                }
            } else {
                itemsIndexed(
                    items = filteredJobs,
                    key = { _, job -> job.id },
                ) { idx, job ->
                    BusyOverlay(progress = busy[job.id], modifier = Modifier.animateItem()) {
                        M3ECardGroup {
                            TransferRow(
                                job = job,
                                index = idx,
                                count = filteredJobs.size,
                                selectionMode = selectionMode,
                                selected = job.id in selectedJobIds,
                                showSavedPath = snapshot.settings.showSavedPathOnCards,
                                cardDetailLevel = snapshot.settings.cardDetailLevel,
                                onClick = {
                                    if (selectionMode) onToggleSelectJob(job.id) else onInspectJob(job)
                                },
                                onLongClick = {
                                    if (selectionMode) onToggleSelectJob(job.id) else onEnterSelection(job.id)
                                },
                                onTogglePause = { onTogglePauseJob(job) },
                                onQuickInspect = { onInspectJob(job) },
                            )
                        }
                    }
                }
            }
        }
        ScrollToTopButton(
            visible = showTopButton,
            onClick = {
                scrollingUp = false
                scope.launch {
                    if (listState.firstVisibleItemIndex > 12) {
                        listState.scrollToItem(12)
                    }
                    listState.animateScrollToItem(0)
                }
            },
            modifier = Modifier
                .align(Alignment.BottomEnd)
                .padding(end = 18.dp, bottom = 104.dp),
        )
        }
    }
}

@Composable
private fun SmallFilterPill(
    text: String,
    icon: KyokoIconName,
    active: Boolean,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Row(
        modifier = Modifier
            .clip(KyokoShapes.Pill)
            .background(if (active) palette.accentTint else palette.bgSurface)
            .clickable(onClick = onClick)
            .padding(horizontal = 14.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(6.dp),
    ) {
        KyokoIcon(icon, size = 14.dp, tint = if (active) palette.accent else palette.inkSecondary)
        Text(
            text = text,
            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
            color = if (active) palette.accent else palette.inkPrimary,
        )
    }
}

@Composable
private fun StateBadgePill(
    text: String,
    bg: androidx.compose.ui.graphics.Color,
    fg: androidx.compose.ui.graphics.Color,
) {
    val typo = KyokoTheme.typo
    Box(
        modifier = Modifier
            .clip(KyokoShapes.Pill)
            .background(bg)
            .padding(horizontal = 9.dp, vertical = 4.dp),
    ) {
        Text(text, style = typo.caption.copy(fontWeight = FontWeight.SemiBold), color = fg)
    }
}
