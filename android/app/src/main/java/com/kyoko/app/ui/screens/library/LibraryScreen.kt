package com.kyoko.app.ui.screens.library

import androidx.compose.animation.AnimatedVisibility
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
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.StatusSkeletonRows
import com.kyoko.app.ui.icons.EmptyStateIllustration
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.screens.workstation.StatusPill
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.Formatters

@Composable
fun LibraryScreen(
    items: List<HistoryItemUi>,
    liveJobs: List<JobUi> = emptyList(),
    categories: List<String>,
    listState: LazyListState,
    heroProgress: Float,
    showSearchBar: Boolean,
    selectedIds: Set<String>,
    onToggleSelect: (String) -> Unit,
    onEnterSelection: (String) -> Unit,
    onReaddItem: (HistoryItemUi) -> Unit,
    onToggleSeeding: (infoHash: String, enable: Boolean) -> Unit = { _, _ -> },
    onDeleteItem: (String) -> Unit,
    onShareFolder: (String) -> Unit,
    onShowQr: (title: String, magnet: String) -> Unit,
    onNotifyToast: (String) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val clipboard = LocalClipboardManager.current

    var query by remember { mutableStateOf("") }
    var categoryFilter by remember { mutableStateOf("all") }
    var statusFilter by remember { mutableStateOf("all") }
    var sortMode by remember { mutableStateOf("newest") }
    var detailItem by remember { mutableStateOf<HistoryItemUi?>(null) }
    var visibleLimit by remember { mutableIntStateOf(20) }

    // Map live completed/seeding jobs by lowercase infoHash for live status & seeding controls
    val liveJobByHash = remember(liveJobs) {
        liveJobs.associateBy { it.infoHash.lowercase() }
    }

    val mergedItems = remember(items, liveJobs) {
        val doneOrSeedingLive = liveJobs.filter {
            val st = it.status.lowercase()
            st == "seeding" || st == "complete" || st == "completed" || it.pct >= 99.9
        }
        val seenHashes = mutableSetOf<String>()
        buildList {
            doneOrSeedingLive.forEach { j ->
                val h = j.infoHash.lowercase()
                if (h.isNotEmpty()) seenHashes.add(h)
                add(
                    HistoryItemUi(
                        id = j.id,
                        name = j.name,
                        category = j.category.ifBlank { "Uploads" },
                        status = if (j.status.lowercase() == "paused") "complete" else "seeding",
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
            items.forEach { it ->
                val h = it.infoHash.lowercase()
                if (h.isEmpty() || seenHashes.add(h)) add(it)
            }
        }
    }

    val filtered = remember(mergedItems, query, categoryFilter, statusFilter, sortMode) {
        val q = query.trim().lowercase()
        val list = mergedItems.filter { it ->
            (q.isEmpty() || it.name.lowercase().contains(q) || it.infoHash.lowercase().contains(q)) &&
                (categoryFilter == "all" || it.category.equals(categoryFilter, ignoreCase = true)) &&
                (statusFilter == "all" || it.status.equals(statusFilter, ignoreCase = true))
        }
        when (sortMode) {
            "oldest" -> list.sortedBy { it.finishedAt }
            "name" -> list.sortedBy { it.name.lowercase() }
            "largest" -> list.sortedByDescending { it.totalBytes }
            else -> list.sortedByDescending { it.finishedAt }
        }
    }

    // Infinite lazy loading (no pagination buttons — reveals next batch automatically)
    val shouldLoadMore by remember {
        derivedStateOf {
            val lastVisible = listState.layoutInfo.visibleItemsInfo.lastOrNull()?.index ?: 0
            lastVisible >= visibleLimit - 4 && visibleLimit < filtered.size
        }
    }
    LaunchedEffect(shouldLoadMore, filtered.size) {
        if (shouldLoadMore) {
            kotlinx.coroutines.delay(180L)
            visibleLimit = (visibleLimit + 20).coerceAtMost(filtered.size)
        }
    }

    val displayed = remember(filtered, visibleLimit) { filtered.take(visibleLimit) }
    val hasMoreToLoad = displayed.size < filtered.size

    val selectionMode = selectedIds.isNotEmpty()

    LazyColumn(
        state = listState,
        modifier = Modifier.fillMaxSize(),
        contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 28.dp),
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
                        if (query.isNotEmpty()) {
                            Box(
                                modifier = Modifier
                                    .size(24.dp)
                                    .clip(KyokoShapes.Pill)
                                    .clickable { query = "" },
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
                        listOf("all" to "All", "seeding" to "Seeding", "complete" to "Complete", "error" to "Failed", "removed" to "Removed").forEach { (k, label) ->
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
                    Text("No history entries", style = typo.sheetTitle, color = palette.inkPrimary)
                    Text(
                        text = if (mergedItems.isEmpty()) "Completed, seeding, and removed transfers appear here." else "Clear your search or category filter to view other items.",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                }
            }
        } else {
            itemsIndexed(displayed, key = { idx, item -> "${item.id}_${item.infoHash}_$idx" }) { idx, item ->
                val isSelected = item.id in selectedIds
                M3ECardGroup {
                    M3ESegmentedItem(
                        index = idx,
                        count = displayed.size,
                        selected = isSelected,
                        onClick = {
                            if (selectionMode) onToggleSelect(item.id) else detailItem = item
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

    KyokoSnapBottomSheet(
        visible = detailItem != null,
        initialDetent = SheetSnapDetent.HALF,
        onDismiss = { detailItem = null },
    ) { _, _ ->
        val item = detailItem ?: return@KyokoSnapBottomSheet
        val liveJob = liveJobByHash[item.infoHash.lowercase()]
        val isCurrentlySeeding = liveJob?.status?.lowercase() == "seeding"
        LazyColumn(
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 36.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(item.name, style = typo.sheetTitle, color = palette.inkPrimary)
                    Text(
                        "${Formatters.formatBytes(item.totalBytes)} • ${item.category} • Finished ${Formatters.formatDateTime(item.finishedAt)}",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                }
            }
            item {
                Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    M3EPillButton(
                        text = if (isCurrentlySeeding) "Stop seed" else "Seed",
                        icon = if (isCurrentlySeeding) KyokoIconName.Pause else KyokoIconName.Sprout,
                        primary = true,
                        compact = true,
                        onClick = {
                            if (liveJob != null) {
                                onToggleSeeding(item.infoHash, !isCurrentlySeeding)
                            } else {
                                onReaddItem(item)
                                detailItem = null
                            }
                        },
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "QR",
                        icon = KyokoIconName.QrCode,
                        compact = true,
                        onClick = { onShowQr(item.name, item.magnet) },
                        modifier = Modifier.weight(1f),
                    )
                    if (item.jobDir.isNotBlank()) {
                        M3EPillButton(
                            text = "Share",
                            icon = KyokoIconName.UploadDrop,
                            compact = true,
                            onClick = { onShareFolder(item.jobDir) },
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }
            item {
                M3ESectionLabel("Entry Details")
                M3ECardGroup {
                    M3ESegmentedItem(index = 0, count = 2, onClick = {
                        clipboard.setText(AnnotatedString(item.infoHash))
                        onNotifyToast("InfoHash copied")
                    }) {
                        Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                        Text(item.infoHash, style = typo.monoCode, color = palette.inkPrimary)
                    }
                    M3ESegmentedItem(index = 1, count = 2) {
                        Text("Saved directory", style = typo.caption, color = palette.inkMuted)
                        Text(item.jobDir.ifBlank { "—" }, style = typo.monoCode, color = palette.inkSecondary)
                    }
                }
            }
            item {
                M3EPillButton(
                    text = "Remove from library",
                    icon = KyokoIconName.Trash,
                    danger = true,
                    onClick = {
                        onDeleteItem(item.id)
                        detailItem = null
                    },
                    modifier = Modifier.fillMaxWidth(),
                )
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
