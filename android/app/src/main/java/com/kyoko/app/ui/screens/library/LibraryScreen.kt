package com.kyoko.app.ui.screens.library

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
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
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.BusyOverlay
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.StatusSkeletonRows
import com.kyoko.app.ui.icons.EmptyStateIllustration
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.files.KebabButton
import com.kyoko.app.ui.screens.workstation.StatusPill
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.FuzzySearch

/** Finished and seeding transfers first (they carry live state), then everything from history. */
fun mergeLibrary(items: List<HistoryItemUi>, liveJobs: List<JobUi>): List<HistoryItemUi> {
    val doneOrSeedingLive = liveJobs.filter {
        val st = it.status.lowercase()
        st == "seeding" || st == "complete" || st == "completed" || it.pct >= 99.9
    }
    val seenHashes = mutableSetOf<String>()
    return buildList {
        doneOrSeedingLive.forEach { j ->
            val h = j.infoHash.lowercase()
            if (h.isNotEmpty()) seenHashes.add(h)
            add(
                HistoryItemUi(
                    id = j.id,
                    name = j.name,
                    category = j.category.ifBlank { "Uploads" },
                    status = if (j.status.lowercase() == "seeding") "seeding" else "complete",
                    totalBytes = j.totalBytes,
                    doneBytes = j.doneBytes,
                    infoHash = j.infoHash,
                    magnet = j.magnet,
                    jobDir = j.jobDir,
                    addedAt = j.createdAt,
                    finishedAt = j.createdAt,
                    note = if (j.status.lowercase() == "seeding" && j.ulSpeed > 0) "↑ ${Formatters.formatSpeed(j.ulSpeed.toDouble())}" else "",
                ),
            )
        }
        items.forEach { item ->
            val h = item.infoHash.lowercase()
            if (h.isEmpty() || seenHashes.add(h)) add(item)
        }
    }.distinctBy { "${it.id}_${it.infoHash}" }
}

@Composable
fun LibraryScreen(
    items: List<HistoryItemUi>,
    liveJobs: List<JobUi> = emptyList(),
    categories: List<String>,
    listState: LazyListState,
    heroProgress: Float,
    showSearchBar: Boolean,
    selectedIds: Set<String>,
    busy: Map<String, Float>,
    onToggleSelect: (String) -> Unit,
    onEnterSelection: (String) -> Unit,
    onOpenItem: (HistoryItemUi) -> Unit,
    itemMenu: (HistoryItemUi) -> List<KyokoMenuItem>,
    onFilteredIdsChanged: (Set<String>) -> Unit = {},
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    var query by remember { mutableStateOf("") }
    var categoryFilter by remember { mutableStateOf("all") }
    var statusFilter by remember { mutableStateOf("all") }
    var sortMode by remember { mutableStateOf("newest") }
    var visibleLimit by remember { mutableIntStateOf(20) }

    val mergedItems = remember(items, liveJobs) { mergeLibrary(items, liveJobs) }

    val filtered = remember(mergedItems, query, categoryFilter, statusFilter, sortMode) {
        val q = query.trim()
        val scored = mergedItems.mapNotNull { it ->
            val catOk = categoryFilter == "all" || it.category.equals(categoryFilter, ignoreCase = true)
            val stOk = if (statusFilter == "all") {
                !it.status.equals("bookmarked", ignoreCase = true)
            } else {
                it.status.equals(statusFilter, ignoreCase = true)
            }
            if (!catOk || !stOk) return@mapNotNull null
            val sc = if (q.isEmpty()) 0 else FuzzySearch.score(q, it.name, it.infoHash, it.category)
            if (q.isNotEmpty() && sc <= 0) return@mapNotNull null
            it to sc
        }
        val sorted = when (sortMode) {
            "oldest" -> scored.sortedWith(compareByDescending<Pair<HistoryItemUi, Int>> { if (q.isNotEmpty()) it.second else 0 }.thenBy { it.first.finishedAt })
            "name" -> scored.sortedWith(compareByDescending<Pair<HistoryItemUi, Int>> { if (q.isNotEmpty()) it.second else 0 }.thenBy { it.first.name.lowercase() })
            "largest" -> scored.sortedWith(compareByDescending<Pair<HistoryItemUi, Int>> { if (q.isNotEmpty()) it.second else 0 }.thenByDescending { it.first.totalBytes })
            else -> scored.sortedWith(compareByDescending<Pair<HistoryItemUi, Int>> { if (q.isNotEmpty()) it.second else 0 }.thenByDescending { it.first.finishedAt })
        }
        sorted.map { it.first }
    }

    LaunchedEffect(filtered) {
        onFilteredIdsChanged(filtered.map { it.id }.toSet())
    }

    LaunchedEffect(query, categoryFilter, statusFilter, sortMode) {
        visibleLimit = 20
    }

    // Infinite lazy loading (uses latest filtered.size & visibleLimit so it never stalls at 20 items)
    val latestFilteredSize by rememberUpdatedState(filtered.size)
    val latestVisibleLimit by rememberUpdatedState(visibleLimit)
    val shouldLoadMore by remember {
        derivedStateOf {
            val total = latestFilteredSize
            val limit = latestVisibleLimit
            if (limit >= total) return@derivedStateOf false
            val layout = listState.layoutInfo
            val lastVisible = layout.visibleItemsInfo.lastOrNull()?.index ?: 0
            val totalListItems = layout.totalItemsCount
            totalListItems > 0 && lastVisible >= (totalListItems - 4).coerceAtLeast(0)
        }
    }
    LaunchedEffect(shouldLoadMore, visibleLimit, filtered.size) {
        if (shouldLoadMore) {
            kotlinx.coroutines.delay(140L)
            visibleLimit = (visibleLimit + 20).coerceAtMost(filtered.size)
        }
    }

    val displayed = remember(filtered, visibleLimit) { filtered.take(visibleLimit) }
    val hasMoreToLoad = displayed.size < filtered.size

    val selectionMode = selectedIds.isNotEmpty()

    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 92.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        item(key = "hero") {
            Text(
                if (filtered.isEmpty()) "No history yet" else "${filtered.size} ${if (filtered.size == 1) "item" else "items"}",
                style = typo.caption,
                color = palette.inkMuted,
            )
        }

        if (showSearchBar || query.isNotEmpty()) {
            item(key = "search_bar") {
                M3ETextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = "Search library…",
                    leadingIcon = KyokoIconName.Search,
                    trailingContent = {
                        AnimatedVisibility(
                            visible = query.isNotEmpty(),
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
                                    ) { query = "" },
                                contentAlignment = Alignment.Center,
                            ) {
                                KyokoIcon(KyokoIconName.X, size = 14.dp, tint = palette.inkMuted)
                            }
                        }
                    },
                )
            }
        }

        if (mergedItems.isNotEmpty()) {
            item(key = "chips") {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .horizontalScroll(rememberScrollState()),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        listOf("all" to "All", "bookmarked" to "Bookmarks", "seeding" to "Seeding", "complete" to "Complete", "error" to "Failed", "removed" to "Removed").forEach { (k, label) ->
                            FilterChipPill(
                                text = label,
                                active = statusFilter == k,
                                onClick = { statusFilter = k },
                            )
                        }
                        categories.filter { it.isNotBlank() && it != "Default" }.forEach { cat ->
                            FilterChipPill(
                                text = cat,
                                active = categoryFilter == cat,
                                onClick = { categoryFilter = if (categoryFilter == cat) "all" else cat },
                            )
                        }
                    }
                }
            }
        }

        if (filtered.isEmpty()) {
            item(key = "empty") {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(22.dp))
                        .background(palette.bgSurface)
                        .padding(horizontal = 24.dp, vertical = 28.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    EmptyStateIllustration("library")
                    Text(
                        text = if (statusFilter == "bookmarked") "No bookmarked torrents" else "No history entries",
                        style = typo.sheetTitle,
                        color = palette.inkPrimary,
                    )
                    Text(
                        text = when {
                            statusFilter == "bookmarked" -> "Bookmark torrents from Search to save them here without starting a download."
                            mergedItems.isEmpty() -> "Completed, seeding, and removed transfers appear here."
                            else -> "Clear your search or category filter to view other items."
                        },
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                }
            }
        } else {
            if (statusFilter == "bookmarked") {
                item(key = "bookmarks_container_header") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(18.dp))
                            .background(palette.bgSurface)
                            .border(1.dp, palette.borderSubtle, RoundedCornerShape(18.dp))
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Box(
                                modifier = Modifier
                                    .size(30.dp)
                                    .clip(RoundedCornerShape(10.dp))
                                    .background(palette.accentTint),
                                contentAlignment = Alignment.Center,
                            ) {
                                KyokoIcon(KyokoIconName.Bookmark, size = 16.dp, tint = palette.accent)
                            }
                            Text(
                                text = "Bookmarks",
                                style = typo.cardTitle,
                                color = palette.inkPrimary,
                            )
                        }
                        Text(
                            text = "${filtered.size} saved",
                            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                            color = palette.inkMuted,
                            modifier = Modifier
                                .clip(KyokoShapes.Pill)
                                .background(palette.bgSurface2)
                                .padding(horizontal = 10.dp, vertical = 4.dp),
                        )
                    }
                }
            }
            itemsIndexed(displayed, key = { _, item -> "${item.id}_${item.infoHash}" }) { idx, item ->
                val isSelected = item.id in selectedIds
                BusyOverlay(progress = busy[item.id], modifier = Modifier.animateItem()) {
                M3ECardGroup {
                    M3ESegmentedItem(
                        index = idx,
                        count = displayed.size,
                        selected = isSelected,
                        onClick = {
                            if (selectionMode) onToggleSelect(item.id) else onOpenItem(item)
                        },
                        onLongClick = {
                            if (selectionMode) onToggleSelect(item.id) else onEnterSelection(item.id)
                        },
                    ) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            AnimatedVisibility(visible = selectionMode) {
                                Box(
                                    modifier = Modifier
                                        .size(22.dp)
                                        .clip(CircleShape)
                                        .background(if (isSelected) palette.accent else palette.bgSurface2)
                                        .border(
                                            1.5.dp,
                                            if (isSelected) palette.accent else palette.borderStrong,
                                            CircleShape,
                                        ),
                                    contentAlignment = Alignment.Center,
                                ) {
                                    if (isSelected) {
                                        KyokoIcon(KyokoIconName.Check, size = 13.dp, tint = palette.btnPrimaryInk)
                                    }
                                }
                            }

                            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    Text(
                                        text = item.name,
                                        style = typo.cardTitle,
                                        color = palette.inkPrimary,
                                        maxLines = 1,
                                        overflow = TextOverflow.Ellipsis,
                                        modifier = Modifier.weight(1f).padding(end = 8.dp),
                                    )
                                    StatusPill(status = item.status)
                                }
                                Text(
                                    text = "${Formatters.formatBytes(item.totalBytes)} • ${item.category} • ${Formatters.formatRelativeTime(item.finishedAt)}",
                                    style = typo.monoMetric,
                                    color = palette.inkMuted,
                                )
                            }
                            if (!selectionMode) {
                                KebabButton(items = { itemMenu(item) })
                            }
                        }
                    }
                }
                }
            }
            if (hasMoreToLoad) {
                item(key = "lazy_skeleton") {
                    StatusSkeletonRows(count = 2)
                }
            }
        }
    }
}

@Composable
private fun FilterChipPill(
    text: String,
    active: Boolean,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Text(
        text = text,
        style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
        color = if (active) palette.accent else palette.inkSecondary,
        modifier = Modifier
            .clip(KyokoShapes.Pill)
            .background(if (active) palette.accentTint else palette.bgSurface)
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 6.dp),
    )
}
