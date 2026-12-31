package com.kyoko.app.ui.screens.library

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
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
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.HistoryPageUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.BusyOverlay
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.ScrollToTopButton
import com.kyoko.app.ui.components.StatusSkeletonRows
import com.kyoko.app.ui.files.KebabButton
import com.kyoko.app.ui.icons.EmptyStateIllustration
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.screens.workstation.StatusPill
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.FuzzySearch
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private const val LIB_PAGE_SIZE = 25
private const val LIB_MAX_WINDOW = 100
private const val LIB_TOP_BTN_THRESHOLD = 12

/** Finished and seeding transfers first (they carry live state), then everything from history. */
fun mergeLibrary(items: List<HistoryItemUi>, liveJobs: List<JobUi>): List<HistoryItemUi> {
    val doneOrSeedingLive = liveJobs.filter {
        val st = it.status.lowercase()
        st == "seeding" || st == "complete" || st == "completed" || it.pct >= 99.9
    }
    val historyByHash = items
        .filter { !it.status.equals("bookmarked", ignoreCase = true) && it.infoHash.isNotBlank() }
        .associateBy { it.infoHash.lowercase() }
    val seenHashes = mutableSetOf<String>()
    return buildList {
        doneOrSeedingLive.forEach { j ->
            val h = j.infoHash.lowercase()
            if (h.isNotEmpty()) seenHashes.add(h)
            val hist = if (h.isNotEmpty()) historyByHash[h] else null
            add(
                HistoryItemUi(
                    id = j.id,
                    name = j.name,
                    category = j.category.ifBlank { hist?.category?.ifBlank { "Uploads" } ?: "Uploads" },
                    status = if (j.status.lowercase() == "seeding") "seeding" else "complete",
                    totalBytes = if (j.totalBytes > 0L) j.totalBytes else (hist?.totalBytes ?: 0L),
                    doneBytes = if (j.doneBytes > 0L) j.doneBytes else (hist?.doneBytes ?: 0L),
                    infoHash = j.infoHash,
                    magnet = j.magnet.ifBlank { hist?.magnet.orEmpty() },
                    jobDir = j.jobDir.ifBlank { hist?.jobDir.orEmpty() },
                    addedAt = hist?.addedAt?.takeIf { it > 0L } ?: j.createdAt,
                    finishedAt = hist?.finishedAt?.takeIf { it > 0L } ?: j.createdAt,
                    note = if (j.status.lowercase() == "seeding" && j.ulSpeed > 0) "↑ ${Formatters.formatSpeed(j.ulSpeed.toDouble())}" else "",
                    diskName = j.diskName.ifBlank { hist?.diskName.orEmpty() },
                ),
            )
        }
        items.forEach { item ->
            if (item.status.equals("bookmarked", ignoreCase = true)) {
                add(item)
            } else {
                val h = item.infoHash.lowercase()
                if (h.isEmpty() || seenHashes.add(h)) add(item)
            }
        }
    }.distinctBy { "${it.id}_${it.status.lowercase()}_${it.infoHash.lowercase()}" }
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
    onFetchPage: (suspend (query: String, category: String, status: String, sort: String, offset: Int, limit: Int) -> HistoryPageUi)? = null,
    refreshRev: Int = 0,
    onWindowChanged: (List<HistoryItemUi>, Set<String>) -> Unit = { _, _ -> },
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val scope = rememberCoroutineScope()

    var query by remember { mutableStateOf("") }
    var categoryFilter by remember { mutableStateOf("all") }
    var statusFilter by remember { mutableStateOf("all") }
    var sortMode by remember { mutableStateOf("newest") }
    var sortMenuOpen by remember { mutableStateOf(false) }

    // Sliding window state (<= 100 items held in active memory when onFetchPage is provided)
    val pagedMode = onFetchPage != null
    var windowItems by remember { mutableStateOf<List<HistoryItemUi>>(emptyList()) }
    var windowStart by remember { mutableIntStateOf(0) }
    var totalCount by remember { mutableIntStateOf(0) }
    var unfilteredTotal by remember { mutableIntStateOf(0) }
    var hasMoreDown by remember { mutableStateOf(false) }
    var loadingInitial by remember { mutableStateOf(pagedMode) }
    var searching by remember { mutableStateOf(false) }
    var loadingDown by remember { mutableStateOf(false) }
    var loadingUp by remember { mutableStateOf(false) }
    var bookmarkedHashes by remember { mutableStateOf<Set<String>>(emptySet()) }
    var reqSeq by remember { mutableIntStateOf(0) }
    var lastFilterKey by remember { mutableStateOf("") }

    // Fallback local state when used standalone without onFetchPage (e.g., previews/tests)
    var localLimit by remember { mutableIntStateOf(LIB_PAGE_SIZE) }
    val localMerged = remember(items, liveJobs, pagedMode) {
        if (pagedMode) emptyList() else mergeLibrary(items, liveJobs)
    }
    val localFiltered = remember(localMerged, query, categoryFilter, statusFilter, sortMode, pagedMode) {
        if (pagedMode) return@remember emptyList()
        val q = query.trim()
        val scored = localMerged.mapNotNull { it ->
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

    // Reset/search load via Rust backend with debounce & anti-flicker delayed skeleton
    LaunchedEffect(pagedMode, query, categoryFilter, statusFilter, sortMode, refreshRev) {
        if (!pagedMode) {
            localLimit = LIB_PAGE_SIZE
            return@LaunchedEffect
        }
        val filterKey = "$query|$categoryFilter|$statusFilter|$sortMode"
        val filterChanged = filterKey != lastFilterKey
        val isFirstLoad = lastFilterKey.isEmpty()
        if (filterChanged && !isFirstLoad && query.isNotEmpty()) {
            delay(140L)
        }
        val mySeq = ++reqSeq
        if (isFirstLoad) {
            loadingInitial = true
        }
        val skelJob = if (filterChanged && !isFirstLoad) {
            launch {
                delay(90L)
                if (mySeq == reqSeq) searching = true
            }
        } else {
            null
        }
        try {
            val keepWindow = !filterChanged && windowStart > 0
            if (keepWindow) {
                val reFetch = onFetchPage.invoke(query, categoryFilter, statusFilter, sortMode, windowStart, windowItems.size.coerceAtLeast(LIB_PAGE_SIZE))
                if (mySeq != reqSeq) return@LaunchedEffect
                windowItems = reFetch.items
                totalCount = reFetch.total
                unfilteredTotal = reFetch.historyCount + reFetch.bookmarkCount
                hasMoreDown = reFetch.hasMore
                bookmarkedHashes = reFetch.bookmarkedHashes
            } else {
                val pg = onFetchPage.invoke(query, categoryFilter, statusFilter, sortMode, 0, LIB_PAGE_SIZE)
                if (mySeq != reqSeq) return@LaunchedEffect
                windowStart = 0
                windowItems = pg.items
                totalCount = pg.total
                unfilteredTotal = pg.historyCount + pg.bookmarkCount
                hasMoreDown = pg.hasMore
                bookmarkedHashes = pg.bookmarkedHashes
                if (filterChanged && !isFirstLoad && listState.firstVisibleItemIndex > 0) {
                    listState.scrollToItem(0)
                }
            }
            lastFilterKey = filterKey
        } finally {
            skelJob?.cancel()
            if (mySeq == reqSeq) {
                loadingInitial = false
                searching = false
                loadingDown = false
                loadingUp = false
            }
        }
    }

    // Merge live completed/seeding status while preserving the active sort order
    val displayed: List<HistoryItemUi> = remember(pagedMode, windowItems, windowStart, hasMoreDown, liveJobs, query, categoryFilter, statusFilter, sortMode, localFiltered, localLimit) {
        if (!pagedMode) {
            localFiltered.take(localLimit)
        } else if (windowStart == 0 && query.isBlank()) {
            val windowHashes = windowItems
                .filter { !it.status.equals("bookmarked", ignoreCase = true) && it.infoHash.isNotBlank() }
                .mapTo(HashSet()) { it.infoHash.lowercase() }
            val relevantLive = if (!hasMoreDown || sortMode == "newest") {
                liveJobs
            } else {
                liveJobs.filter { it.infoHash.lowercase() in windowHashes }
            }
            val merged = mergeLibrary(windowItems, relevantLive).filter { it ->
                val catOk = categoryFilter == "all" || it.category.equals(categoryFilter, ignoreCase = true)
                val stOk = if (statusFilter == "all") {
                    !it.status.equals("bookmarked", ignoreCase = true)
                } else {
                    it.status.equals(statusFilter, ignoreCase = true)
                }
                catOk && stOk
            }
            when (sortMode) {
                "oldest" -> merged.sortedWith(compareBy<HistoryItemUi> { it.finishedAt }.thenBy { it.addedAt })
                "name" -> merged.sortedWith(compareBy<HistoryItemUi> { it.name.lowercase() }.thenByDescending { it.finishedAt })
                "largest" -> merged.sortedWith(compareByDescending<HistoryItemUi> { it.totalBytes }.thenByDescending { it.finishedAt })
                else -> merged.sortedWith(compareByDescending<HistoryItemUi> { it.finishedAt }.thenByDescending { it.addedAt })
            }
        } else {
            windowItems
        }
    }

    val effectiveTotal = if (pagedMode) maxOf(totalCount, displayed.size + windowStart) else localFiltered.size
    val hasAnySource = if (pagedMode) {
        unfilteredTotal > 0 || effectiveTotal > 0 || liveJobs.isNotEmpty() || windowItems.isNotEmpty() ||
            statusFilter != "all" || categoryFilter != "all" || query.isNotBlank()
    } else {
        localMerged.isNotEmpty() || statusFilter != "all" || categoryFilter != "all" || query.isNotBlank()
    }
    val headerCount = 1 + (if (showSearchBar || query.isNotEmpty()) 1 else 0) + (if (hasAnySource) 1 else 0)

    LaunchedEffect(displayed, bookmarkedHashes, pagedMode) {
        onFilteredIdsChanged(displayed.map { it.id }.toSet())
        if (pagedMode) {
            onWindowChanged(displayed, bookmarkedHashes)
        }
    }

    // Infinite scroll DOWN (loads next 25, unloads oldest upper items past 100 while anchoring scroll)
    val latestPaged by rememberUpdatedState(pagedMode)
    val latestHasMoreDown by rememberUpdatedState(hasMoreDown)
    val latestLoadingDown by rememberUpdatedState(loadingDown)
    val latestLoadingUp by rememberUpdatedState(loadingUp)
    val latestLoadingInitial by rememberUpdatedState(loadingInitial)
    val latestWindowStart by rememberUpdatedState(windowStart)
    val latestWindowItems by rememberUpdatedState(windowItems)
    val latestLocalLimit by rememberUpdatedState(localLimit)
    val latestLocalTotal by rememberUpdatedState(localFiltered.size)
    val latestHeaderCount by rememberUpdatedState(headerCount)

    val shouldLoadDown by remember {
        derivedStateOf {
            if (latestLoadingInitial || latestLoadingDown || latestLoadingUp) return@derivedStateOf false
            val layout = listState.layoutInfo
            val lastVisible = layout.visibleItemsInfo.lastOrNull()?.index ?: 0
            val totalListItems = layout.totalItemsCount
            val nearBottom = totalListItems > 0 && lastVisible >= (totalListItems - 4).coerceAtLeast(0)
            if (!nearBottom) return@derivedStateOf false
            if (latestPaged) latestHasMoreDown else latestLocalLimit < latestLocalTotal
        }
    }

    val shouldLoadUp by remember {
        derivedStateOf {
            if (!latestPaged || latestLoadingInitial || latestLoadingUp || latestLoadingDown) return@derivedStateOf false
            latestWindowStart > 0 && listState.firstVisibleItemIndex <= latestHeaderCount + 2
        }
    }

    LaunchedEffect(shouldLoadDown) {
        if (!shouldLoadDown) return@LaunchedEffect
        if (!pagedMode) {
            delay(120L)
            localLimit = (localLimit + LIB_PAGE_SIZE).coerceAtMost(localFiltered.size)
            return@LaunchedEffect
        }
        val mySeq = reqSeq
        loadingDown = true
        try {
            val fetchOff = windowStart + windowItems.size
            val pg = onFetchPage.invoke(query, categoryFilter, statusFilter, sortMode, fetchOff, LIB_PAGE_SIZE)
            if (mySeq != reqSeq) return@LaunchedEffect
            val existingIds = windowItems.map { it.id }.toHashSet()
            val fresh = pg.items.filter { it.id !in existingIds }
            var next = windowItems + fresh
            val wasAtZero = windowStart == 0
            var nextStart = windowStart
            var dropCount = 0
            if (next.size > LIB_MAX_WINDOW) {
                dropCount = next.size - LIB_MAX_WINDOW
                next = next.drop(dropCount)
                nextStart += dropCount
            }
            val prevIdx = listState.firstVisibleItemIndex
            val prevOff = listState.firstVisibleItemScrollOffset
            windowStart = nextStart
            windowItems = next
            totalCount = pg.total
            hasMoreDown = pg.hasMore
            val windowHashSet = next.map { it.infoHash.lowercase() }.filter { it.isNotEmpty() }.toHashSet()
            bookmarkedHashes = (bookmarkedHashes + pg.bookmarkedHashes).filter { it in windowHashSet }.toSet()
            if (dropCount > 0) {
                val topSkelDelta = if (wasAtZero && nextStart > 0) 1 else 0
                listState.scrollToItem((prevIdx - dropCount + topSkelDelta).coerceAtLeast(headerCount), prevOff)
            }
        } finally {
            if (mySeq == reqSeq) loadingDown = false
        }
    }

    LaunchedEffect(shouldLoadUp) {
        if (!shouldLoadUp || !pagedMode) return@LaunchedEffect
        val mySeq = reqSeq
        loadingUp = true
        try {
            val fetchOff = (windowStart - LIB_PAGE_SIZE).coerceAtLeast(0)
            val fetchLen = (windowStart - fetchOff).coerceAtLeast(1)
            val pg = onFetchPage.invoke(query, categoryFilter, statusFilter, sortMode, fetchOff, fetchLen)
            if (mySeq != reqSeq) return@LaunchedEffect
            val hadTopSkel = windowStart > 0
            val existingIds = windowItems.map { it.id }.toHashSet()
            val fresh = pg.items.filter { it.id !in existingIds }
            if (fresh.isNotEmpty()) {
                var next = fresh + windowItems
                var nextHasMore = hasMoreDown
                if (next.size > LIB_MAX_WINDOW) {
                    next = next.take(LIB_MAX_WINDOW)
                    nextHasMore = true
                }
                val prevIdx = listState.firstVisibleItemIndex
                val prevOff = listState.firstVisibleItemScrollOffset
                val topSkelDelta = if (hadTopSkel && fetchOff == 0) -1 else 0
                windowStart = fetchOff
                windowItems = next
                totalCount = pg.total
                hasMoreDown = nextHasMore
                val windowHashSet = next.map { it.infoHash.lowercase() }.filter { it.isNotEmpty() }.toHashSet()
                bookmarkedHashes = (bookmarkedHashes + pg.bookmarkedHashes).filter { it in windowHashSet }.toSet()
                listState.scrollToItem((prevIdx + fresh.size + topSkelDelta).coerceAtLeast(headerCount), prevOff)
            } else {
                windowStart = fetchOff
            }
        } finally {
            if (mySeq == reqSeq) loadingUp = false
        }
    }

    // Track scroll direction so the back-to-top button appears smoothly when scrolling up from deep in the list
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
        derivedStateOf {
            scrollingUp && (latestWindowStart + listState.firstVisibleItemIndex) >= LIB_TOP_BTN_THRESHOLD
        }
    }

    val selectionMode = selectedIds.isNotEmpty()
    val hasMoreToLoadDown = if (pagedMode) hasMoreDown else displayed.size < localFiltered.size

    Box(modifier = Modifier.fillMaxSize()) {
        LazyColumn(
            state = listState,
            modifier = Modifier.fillMaxSize(),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 92.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item(key = "hero") {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        when {
                            loadingInitial && displayed.isEmpty() -> "Loading library"
                            effectiveTotal == 0 && !hasAnySource -> "No history yet"
                            else -> "$effectiveTotal ${if (effectiveTotal == 1) "item" else "items"}"
                        },
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    if (hasAnySource && !loadingInitial) {
                        Box {
                            val sortLabel = when (sortMode) {
                                "oldest" -> "Oldest"
                                "name" -> "Name"
                                "largest" -> "Largest"
                                else -> "Sort"
                            }
                            Row(
                                modifier = Modifier
                                    .clip(KyokoShapes.Pill)
                                    .background(if (sortMode != "newest") palette.accentTint else palette.bgSurface)
                                    .clickable { sortMenuOpen = true }
                                    .padding(horizontal = 12.dp, vertical = 6.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(5.dp),
                            ) {
                                KyokoIcon(
                                    KyokoIconName.SortLines,
                                    size = 13.dp,
                                    tint = if (sortMode != "newest") palette.accent else palette.inkSecondary,
                                )
                                Text(
                                    text = sortLabel,
                                    style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                    color = if (sortMode != "newest") palette.accent else palette.inkPrimary,
                                )
                            }
                            KyokoPopoverMenu(
                                expanded = sortMenuOpen,
                                onDismissRequest = { sortMenuOpen = false },
                                items = listOf(
                                    KyokoMenuItem("newest", "Recent", selected = sortMode == "newest") { sortMode = "newest" },
                                    KyokoMenuItem("oldest", "Oldest", selected = sortMode == "oldest") { sortMode = "oldest" },
                                    KyokoMenuItem("name", "Name (A-Z)", selected = sortMode == "name") { sortMode = "name" },
                                    KyokoMenuItem("largest", "Largest first", selected = sortMode == "largest") { sortMode = "largest" },
                                ),
                            )
                        }
                    }
                }
            }

            if (showSearchBar || query.isNotEmpty()) {
                item(key = "search_bar") {
                    M3ETextField(
                        value = query,
                        onValueChange = { query = it },
                        placeholder = "Search library",
                        leadingIcon = KyokoIconName.Search,
                        trailingContent = {
                            Box(
                                modifier = Modifier.size(24.dp),
                                contentAlignment = Alignment.Center,
                            ) {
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
                            }
                        },
                    )
                }
            }

            if (hasAnySource) {
                item(key = "chips") {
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

            if ((pagedMode && windowStart > 0) || loadingUp) {
                item(key = "lazy_skeleton_top") {
                    StatusSkeletonRows(count = 2)
                }
            }

            if (loadingInitial || searching) {
                item(key = "search_skeleton") {
                    StatusSkeletonRows(count = 5)
                }
            } else if (displayed.isEmpty()) {
                item(key = "empty") {
                    val emptyTitle = when {
                        statusFilter == "bookmarked" -> "No bookmarked torrents"
                        query.isNotBlank() -> "No matching entries"
                        else -> "No history entries"
                    }
                    val emptySubtitle = when {
                        statusFilter == "bookmarked" -> "Bookmark torrents from Search to save them here without starting a download."
                        !hasAnySource -> "Completed, seeding, and removed transfers appear here."
                        else -> "Clear your search or category filter to view other items."
                    }
                    Column(
                        modifier = Modifier
                            .animateItem()
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(22.dp))
                            .background(palette.bgSurface)
                            .padding(horizontal = 24.dp, vertical = 28.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        EmptyStateIllustration("library")
                        AnimatedContent(
                            targetState = emptyTitle to emptySubtitle,
                            transitionSpec = {
                                fadeIn(tween(180, easing = FastOutSlowInEasing)) togetherWith
                                    fadeOut(tween(120, easing = FastOutSlowInEasing))
                            },
                            label = "libEmptyCopy",
                        ) { (title, subtitle) ->
                            Column(
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.spacedBy(8.dp),
                            ) {
                                Text(
                                    text = title,
                                    style = typo.sheetTitle,
                                    color = palette.inkPrimary,
                                    textAlign = TextAlign.Center,
                                )
                                Text(
                                    text = subtitle,
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                    textAlign = TextAlign.Center,
                                )
                            }
                        }
                    }
                }
            } else {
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
                                val selSlotWidth by animateDpAsState(
                                    targetValue = if (selectionMode) 34.dp else 0.dp,
                                    animationSpec = tween(180, easing = FastOutSlowInEasing),
                                    label = "libSelW_${item.id}",
                                )
                                val selAlpha by animateFloatAsState(
                                    targetValue = if (selectionMode) 1f else 0f,
                                    animationSpec = tween(150, easing = FastOutSlowInEasing),
                                    label = "libSelA_${item.id}",
                                )
                                val selScale by animateFloatAsState(
                                    targetValue = if (selectionMode) 1f else 0.75f,
                                    animationSpec = tween(160, easing = FastOutSlowInEasing),
                                    label = "libSelS_${item.id}",
                                )
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    if (selSlotWidth > 0.dp) {
                                        Box(
                                            modifier = Modifier
                                                .width(selSlotWidth)
                                                .graphicsLayer {
                                                    alpha = selAlpha
                                                    scaleX = selScale
                                                    scaleY = selScale
                                                },
                                            contentAlignment = Alignment.CenterStart,
                                        ) {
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
                                    }

                                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                        Row(
                                            modifier = Modifier.fillMaxWidth(),
                                            horizontalArrangement = Arrangement.SpaceBetween,
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            Text(
                                                text = clampLibraryName(item.name),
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
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                    }
                                    if (!selectionMode) {
                                        Spacer(Modifier.width(12.dp))
                                        KebabButton(items = { itemMenu(item) })
                                    }
                                }
                            }
                        }
                    }
                }
                if (hasMoreToLoadDown || loadingDown) {
                    item(key = "lazy_skeleton") {
                        StatusSkeletonRows(count = 2)
                    }
                }
            }
        }

        ScrollToTopButton(
            visible = showTopButton,
            onClick = {
                scrollingUp = false
                scope.launch {
                    if (pagedMode && windowStart > 0) {
                        val mySeq = ++reqSeq
                        val pg = onFetchPage.invoke(query, categoryFilter, statusFilter, sortMode, 0, LIB_PAGE_SIZE)
                        if (mySeq == reqSeq) {
                            windowStart = 0
                            windowItems = pg.items
                            totalCount = pg.total
                            hasMoreDown = pg.hasMore
                            bookmarkedHashes = pg.bookmarkedHashes
                            val glideFrom = pg.items.size.coerceAtMost(8)
                            if (glideFrom > 0) listState.scrollToItem(glideFrom)
                            listState.animateScrollToItem(0)
                        }
                    } else {
                        if (listState.firstVisibleItemIndex > 12) {
                            listState.scrollToItem(12)
                        }
                        listState.animateScrollToItem(0)
                    }
                }
            },
            modifier = Modifier
                .align(Alignment.BottomEnd)
                .padding(end = 18.dp, bottom = 104.dp),
        )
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
