package com.kyoko.app.ui.screens.upload

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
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
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.UploadPageUi
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.BusyOverlay
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.ScrollToTopButton
import com.kyoko.app.ui.components.StatusSkeletonRows
import com.kyoko.app.ui.icons.EmptyStateIllustration
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.screens.workstation.StatusPill
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.FuzzySearch
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

private const val UP_PAGE_SIZE = 25
private const val UP_MAX_WINDOW = 100
private const val UP_TOP_BTN_THRESHOLD = 12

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
        webSeeds: List<String>,
    ) -> Unit,
    onInspectUpload: (UploadRecordUi) -> Unit,
    seedingHashes: Set<String> = emptySet(),
    busy: Map<String, Float> = emptyMap(),
    advancedMode: Boolean = false,
    onFilteredIdsChanged: (Set<String>) -> Unit = {},
    onFetchPage: (suspend (query: String, offset: Int, limit: Int) -> UploadPageUi)? = null,
    refreshRev: Int = 0,
    onWindowChanged: (List<UploadRecordUi>) -> Unit = {},
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val scope = rememberCoroutineScope()
    val selectionMode = selectedUploadIds.isNotEmpty()
    var searchQuery by remember { mutableStateOf("") }

    // Sliding window state (<= 100 items held in active memory when onFetchPage is provided)
    val pagedMode = onFetchPage != null
    var windowItems by remember { mutableStateOf<List<UploadRecordUi>>(emptyList()) }
    var windowStart by remember { mutableIntStateOf(0) }
    var totalCount by remember { mutableIntStateOf(0) }
    var unfilteredTotal by remember { mutableIntStateOf(0) }
    var hasMoreDown by remember { mutableStateOf(false) }
    var loadingInitial by remember { mutableStateOf(pagedMode) }
    var searching by remember { mutableStateOf(false) }
    var loadingDown by remember { mutableStateOf(false) }
    var loadingUp by remember { mutableStateOf(false) }
    var reqSeq by remember { mutableIntStateOf(0) }
    var lastQueryKey by remember { mutableStateOf<String?>(null) }

    // Local fallback when used standalone without onFetchPage
    var localLimit by remember { mutableIntStateOf(UP_PAGE_SIZE) }
    val localFiltered = remember(uploads, searchQuery, pagedMode) {
        if (pagedMode) return@remember emptyList()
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

    LaunchedEffect(pagedMode, searchQuery, refreshRev) {
        if (!pagedMode) {
            localLimit = UP_PAGE_SIZE
            return@LaunchedEffect
        }
        val isFirstLoad = lastQueryKey == null
        val queryChanged = searchQuery != lastQueryKey
        if (queryChanged && !isFirstLoad && searchQuery.isNotEmpty()) {
            delay(140L)
        }
        val mySeq = ++reqSeq
        if (isFirstLoad) {
            loadingInitial = true
        }
        val skelJob = if (queryChanged && !isFirstLoad) {
            launch {
                delay(90L)
                if (mySeq == reqSeq) searching = true
            }
        } else {
            null
        }
        try {
            if (!queryChanged && windowStart > 0) {
                val pg = onFetchPage.invoke(searchQuery, windowStart, windowItems.size.coerceAtLeast(UP_PAGE_SIZE))
                if (mySeq != reqSeq) return@LaunchedEffect
                windowItems = pg.items
                totalCount = pg.total
                if (searchQuery.isBlank()) unfilteredTotal = pg.total
                hasMoreDown = pg.hasMore
            } else {
                val pg = onFetchPage.invoke(searchQuery, 0, UP_PAGE_SIZE)
                if (mySeq != reqSeq) return@LaunchedEffect
                windowStart = 0
                windowItems = pg.items
                totalCount = pg.total
                if (searchQuery.isBlank()) unfilteredTotal = pg.total
                hasMoreDown = pg.hasMore
            }
            lastQueryKey = searchQuery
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

    val displayed = remember(pagedMode, windowItems, localFiltered, localLimit) {
        if (pagedMode) windowItems else localFiltered.take(localLimit)
    }
    val effectiveTotal = if (pagedMode) maxOf(totalCount, displayed.size + windowStart) else localFiltered.size
    val showSearchBar = unfilteredTotal > 0 || effectiveTotal > 0 || searchQuery.isNotEmpty() || uploads.isNotEmpty()
    val headerCount = 3 + (if (showSearchBar) 1 else 0)

    LaunchedEffect(displayed, pagedMode) {
        onFilteredIdsChanged(displayed.map { it.id }.toSet())
        if (pagedMode) {
            onWindowChanged(displayed)
        }
    }

    val latestPaged by rememberUpdatedState(pagedMode)
    val latestHasMoreDown by rememberUpdatedState(hasMoreDown)
    val latestLoadingDown by rememberUpdatedState(loadingDown)
    val latestLoadingUp by rememberUpdatedState(loadingUp)
    val latestLoadingInitial by rememberUpdatedState(loadingInitial)
    val latestWindowStart by rememberUpdatedState(windowStart)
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
            localLimit = (localLimit + UP_PAGE_SIZE).coerceAtMost(localFiltered.size)
            return@LaunchedEffect
        }
        val mySeq = reqSeq
        loadingDown = true
        try {
            val fetchOff = windowStart + windowItems.size
            val pg = onFetchPage.invoke(searchQuery, fetchOff, UP_PAGE_SIZE)
            if (mySeq != reqSeq) return@LaunchedEffect
            val existingIds = windowItems.map { it.id }.toHashSet()
            val fresh = pg.items.filter { it.id !in existingIds }
            var next = windowItems + fresh
            val wasAtZero = windowStart == 0
            var nextStart = windowStart
            var dropCount = 0
            if (next.size > UP_MAX_WINDOW) {
                dropCount = next.size - UP_MAX_WINDOW
                next = next.drop(dropCount)
                nextStart += dropCount
            }
            val prevIdx = listState.firstVisibleItemIndex
            val prevOff = listState.firstVisibleItemScrollOffset
            windowStart = nextStart
            windowItems = next
            totalCount = pg.total
            hasMoreDown = pg.hasMore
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
            val fetchOff = (windowStart - UP_PAGE_SIZE).coerceAtLeast(0)
            val fetchLen = (windowStart - fetchOff).coerceAtLeast(1)
            val pg = onFetchPage.invoke(searchQuery, fetchOff, fetchLen)
            if (mySeq != reqSeq) return@LaunchedEffect
            val hadTopSkel = windowStart > 0
            val existingIds = windowItems.map { it.id }.toHashSet()
            val fresh = pg.items.filter { it.id !in existingIds }
            if (fresh.isNotEmpty()) {
                var next = fresh + windowItems
                var nextHasMore = hasMoreDown
                if (next.size > UP_MAX_WINDOW) {
                    next = next.take(UP_MAX_WINDOW)
                    nextHasMore = true
                }
                val prevIdx = listState.firstVisibleItemIndex
                val prevOff = listState.firstVisibleItemScrollOffset
                val topSkelDelta = if (hadTopSkel && fetchOff == 0) -1 else 0
                windowStart = fetchOff
                windowItems = next
                totalCount = pg.total
                hasMoreDown = nextHasMore
                listState.scrollToItem((prevIdx + fresh.size + topSkelDelta).coerceAtLeast(headerCount), prevOff)
            } else {
                windowStart = fetchOff
            }
        } finally {
            if (mySeq == reqSeq) loadingUp = false
        }
    }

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
            scrollingUp && (latestWindowStart + listState.firstVisibleItemIndex) >= UP_TOP_BTN_THRESHOLD
        }
    }

    val hasMoreToLoadDown = if (pagedMode) hasMoreDown else displayed.size < localFiltered.size

    Box(modifier = Modifier.fillMaxSize()) {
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
                M3ESectionLabel("Published Torrents ($effectiveTotal)")
            }

            if (showSearchBar) {
                item(key = "pub_search") {
                    M3ETextField(
                        value = searchQuery,
                        onValueChange = { searchQuery = it },
                        placeholder = "Search published torrents",
                        leadingIcon = KyokoIconName.Search,
                        trailingContent = {
                            Box(
                                modifier = Modifier.size(24.dp),
                                contentAlignment = Alignment.Center,
                            ) {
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
                            }
                        },
                    )
                }
            }

            if ((pagedMode && windowStart > 0) || loadingUp) {
                item(key = "lazy_skeleton_top") {
                    StatusSkeletonRows(count = 2)
                }
            }

            if (loadingInitial || searching) {
                item(key = "pub_skeleton") {
                    StatusSkeletonRows(count = 5)
                }
            } else if (displayed.isEmpty()) {
                item(key = "empty") {
                    Column(
                        modifier = Modifier
                            .animateItem()
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(22.dp))
                            .background(palette.bgSurface)
                            .padding(horizontal = 24.dp, vertical = 26.dp),
                        horizontalAlignment = Alignment.CenterHorizontally,
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        EmptyStateIllustration("upload")
                        AnimatedContent(
                            targetState = searchQuery.isNotBlank(),
                            transitionSpec = {
                                fadeIn(tween(180, easing = FastOutSlowInEasing)) togetherWith fadeOut(tween(120, easing = FastOutSlowInEasing))
                            },
                            label = "upEmptyCopy",
                        ) { hasQ ->
                            Column(
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.spacedBy(8.dp),
                            ) {
                                Text(
                                    if (hasQ) "No matching torrents" else "No published torrents yet",
                                    style = typo.sheetTitle,
                                    color = palette.inkPrimary,
                                    textAlign = TextAlign.Center,
                                )
                                Text(
                                    if (hasQ) {
                                        "Try a different search term."
                                    } else {
                                        "Pick a folder or media file above to generate a BitTorrent manifest and magnet URI."
                                    },
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                    textAlign = TextAlign.Center,
                                )
                            }
                        }
                    }
                }
            } else {
                itemsIndexed(displayed, key = { _, u -> u.id }) { idx, u ->
                    val isSelected = u.id in selectedUploadIds
                    BusyOverlay(progress = busy[u.id], modifier = Modifier.animateItem()) {
                        M3ECardGroup {
                            M3ESegmentedItem(
                                index = idx,
                                count = displayed.size,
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
                        val pg = onFetchPage.invoke(searchQuery, 0, UP_PAGE_SIZE)
                        if (mySeq == reqSeq) {
                            windowStart = 0
                            windowItems = pg.items
                            totalCount = pg.total
                            hasMoreDown = pg.hasMore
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
