package com.kyoko.app.ui.sheets

import android.app.SearchManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.net.Uri
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import com.kyoko.app.util.HapticsHelper
import com.kyoko.app.ui.components.LocalKyokoHapticsEnabled
import androidx.compose.ui.window.Dialog
import androidx.compose.ui.platform.LocalView
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.runtime.snapshotFlow
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.scale
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.CustomSearchSourceUi
import com.kyoko.app.engine.SearchResponseUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.SearchEmptyIllustration
import com.kyoko.app.ui.components.ScrollToTopButton
import com.kyoko.app.ui.components.SearchSkeletonList
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.navigation.ClaudeSearchTopBar
import com.kyoko.app.util.Formatters
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun SearchTorrentsSheet(
    visible: Boolean,
    isOffline: Boolean = false,
    defaultSource: String,
    defaultMinSeeders: Int,
    customSources: List<CustomSearchSourceUi>,
    initialResults: List<SearchResultUi> = emptyList(),
    initialQuery: String = "",
    onDismiss: () -> Unit,
    onExecuteSearch: suspend (query: String, source: String, sortBy: String, minSeeders: Int, page: Int) -> Result<SearchResponseUi>,
    onSearchCustomUrl: suspend (url: String, query: String, name: String, saveSource: Boolean) -> Result<List<SearchResultUi>>,
    bookmarkedKeys: Set<String> = emptySet(),
    activeTransferKeys: Set<String> = emptySet(),
    activeJobIds: Set<String> = emptySet(),
    currentJobIds: () -> Set<String> = { activeJobIds },
    onAddResultMagnet: suspend (SearchResultUi) -> Boolean,
    onToggleBookmark: suspend (SearchResultUi) -> Boolean? = { null },
    onCopyMagnet: (String) -> Unit,
    onRecordSearchHistory: (String) -> Unit = {},
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val scope = rememberCoroutineScope()
    val context = androidx.compose.ui.platform.LocalContext.current
    val view = LocalView.current
    val hapticsEnabled = LocalKyokoHapticsEnabled.current
    var longPressedItem by remember { mutableStateOf<SearchResultUi?>(null) }
    val focusManager = LocalFocusManager.current
    val keyboardController = LocalSoftwareKeyboardController.current

    fun launchWebSearch(rawQ: String) {
        val cleaned = rawQ.trim().replace(Regex("\\s+"), " ")
        if (cleaned.isEmpty()) return
        val webQ = if (cleaned.contains("torrent", ignoreCase = true) || cleaned.contains("magnet", ignoreCase = true)) {
            cleaned
        } else {
            "$cleaned torrent"
        }
        try {
            val webIntent = Intent(Intent.ACTION_WEB_SEARCH).apply {
                putExtra(SearchManager.QUERY, webQ)
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(webIntent)
        } catch (_: ActivityNotFoundException) {
            runCatching {
                val browserIntent = Intent(
                    Intent.ACTION_VIEW,
                    Uri.parse("https://www.google.com/search?q=${Uri.encode(webQ)}"),
                ).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) }
                context.startActivity(browserIntent)
            }
        } catch (_: Throwable) {
            runCatching {
                val browserIntent = Intent(
                    Intent.ACTION_VIEW,
                    Uri.parse("https://www.google.com/search?q=${Uri.encode(webQ)}"),
                ).apply { addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) }
                context.startActivity(browserIntent)
            }
        }
    }

    var query by remember(initialQuery) { mutableStateOf(initialQuery) }
    var activeQuery by remember(initialQuery) { mutableStateOf(initialQuery.trim()) }
    var selectedSource by remember(defaultSource) {
        val valid = BuiltinIndexers.any { it.first == defaultSource } || defaultSource.startsWith("custom:")
        mutableStateOf(if (valid) defaultSource else "all")
    }
    var sortBy by remember { mutableStateOf("default") }
    var typeFilter by remember { mutableStateOf("all") }
    var seedersMode by remember(defaultMinSeeders) { mutableStateOf(if (defaultMinSeeders > 0) "min" else "auto") }
    var seedersValue by remember(defaultMinSeeders) { mutableIntStateOf(if (defaultMinSeeders > 0) defaultMinSeeders else 25) }
    val minSeeders = if (seedersMode == "min") seedersValue else 0
    val maxSeeders = if (seedersMode == "max") seedersValue else 0

    var results by remember(initialResults) { mutableStateOf(initialResults) }
    var hasSearched by remember(initialResults) { mutableStateOf(initialResults.isNotEmpty()) }
    var page by remember { mutableIntStateOf(1) }
    var totalPages by remember { mutableIntStateOf(1) }
    var moreAvailable by remember { mutableStateOf(false) }
    var loading by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }
    var searchGen by remember { mutableIntStateOf(0) }
    var addedFallbackJobs by remember { mutableStateOf<Map<String, Set<String>>>(emptyMap()) }
    var addingKeys by remember { mutableStateOf<Set<String>>(emptySet()) }
    LaunchedEffect(activeJobIds) {
        if (addedFallbackJobs.isNotEmpty()) {
            val next = addedFallbackJobs.filterValues { trackedIds ->
                trackedIds.any { it in activeJobIds }
            }
            if (next.size != addedFallbackJobs.size) {
                addedFallbackJobs = next
            }
        }
    }
    var localBookmarked by remember { mutableStateOf(bookmarkedKeys) }
    var bmOverrides by remember { mutableStateOf<Map<String, Boolean>>(emptyMap()) }
    var bookmarkingKeys by remember { mutableStateOf<Set<String>>(emptySet()) }
    LaunchedEffect(visible) {
        if (!visible && bmOverrides.isNotEmpty()) {
            bmOverrides = emptyMap()
        }
    }
    LaunchedEffect(bookmarkedKeys) {
        val remaining = bmOverrides.filterNot { (k, saved) -> (k in bookmarkedKeys) == saved }
        if (remaining.size != bmOverrides.size) {
            bmOverrides = remaining
        }
        val merged = bookmarkedKeys.toMutableSet()
        remaining.forEach { (k, saved) ->
            if (saved) merged.add(k) else merged.remove(k)
        }
        localBookmarked = merged
    }
    var sourceMenuOpen by remember { mutableStateOf(false) }
    var sortMenuOpen by remember { mutableStateOf(false) }
    var seedsMenuOpen by remember { mutableStateOf(false) }
    var showCustomPanel by remember { mutableStateOf(false) }
    var customUrl by remember { mutableStateOf("") }
    var customName by remember { mutableStateOf("") }

    // Lazy page cache keyed by query/source/sort/seeds/page (previous pages stay cached, never reloaded)
    val pageCache = remember { mutableStateMapOf<String, CachedSearchPage>() }
    val prefetchingKeys = remember { mutableStateMapOf<String, Boolean>() }

    fun cacheKey(q: String, src: String, sort: String, seeds: Int, pg: Int) =
        "${q.lowercase()}|$src|$sort|$seeds|$pg"

    fun matchesTypeFilter(item: SearchResultUi, tf: String): Boolean {
        if (tf == "all") return true
        val txt = "${item.name} ${item.category}".lowercase()
        return when (tf) {
            "video" -> Regex("""\b(mkv|mp4|avi|mov|webm|wmv|flv|1080p|2160p|720p|4k|x264|x265|hevc|bluray|web-dl|hdtv|movie|movies|tv|series|episode|anime|video)\b""").containsMatchIn(txt)
            "audio" -> Regex("""\b(mp3|flac|wav|aac|ogg|m4a|opus|alac|320kbps|album|ost|music|audio|discography|podcast|audiobook)\b""").containsMatchIn(txt)
            "images" -> Regex("""\b(jpg|jpeg|png|webp|gif|bmp|tiff|svg|psd|raw|photo|photos|images|wallpaper|wallpapers|artwork|scan|manga|comic)\b""").containsMatchIn(txt)
            "documents" -> Regex("""\b(pdf|epub|mobi|azw3|djvu|doc|docx|txt|csv|xlsx|pptx|ebook|book|books|docs|manual|paper|guide|document)\b""").containsMatchIn(txt)
            else -> true
        }
    }

    val displayResults = remember(results, sortBy, seedersMode, typeFilter) {
        val typeMatched = results.filter { matchesTypeFilter(it, typeFilter) }
        val filtered = when (seedersMode) {
            "min" -> typeMatched.filter { it.seeders >= 1 }
            "max" -> {
                val seeded = typeMatched.map { it.seeders }.filter { it > 0 }.sortedDescending()
                if (seeded.isEmpty()) typeMatched
                else {
                    val topIdx = (seeded.size / 3).coerceIn(0, seeded.lastIndex)
                    val floor = if (seeded.first() >= 10) maxOf(10, seeded[topIdx]) else seeded[topIdx]
                    val hi = typeMatched.filter { it.seeders >= floor.coerceAtLeast(1) }
                    if (hi.isNotEmpty()) hi else typeMatched
                }
            }
            else -> typeMatched
        }
        when (sortBy) {
            "default", "" -> filtered
            "size" -> filtered.sortedWith(compareByDescending<SearchResultUi> { it.sizeBytes }.thenByDescending { it.seeders })
            "size_asc" -> filtered.sortedWith(compareBy<SearchResultUi> { it.sizeBytes }.thenByDescending { it.seeders })
            "seeders_asc" -> filtered.sortedWith(compareBy<SearchResultUi> { it.seeders }.thenByDescending { it.sizeBytes })
            "leechers" -> filtered.sortedWith(compareByDescending<SearchResultUi> { it.leechers }.thenByDescending { it.seeders })
            "name" -> filtered.sortedBy { it.name.lowercase() }
            "seeders" -> filtered.sortedWith(compareByDescending<SearchResultUi> { it.seeders }.thenByDescending { it.sizeBytes })
            else -> filtered
        }
    }

    val sourceLabel = remember(selectedSource, customSources) {
        BuiltinIndexers.firstOrNull { it.first == selectedSource }?.second
            ?: customSources.firstOrNull { "custom:${it.id}" == selectedSource }?.name
            ?: "All Sources"
    }

    fun dismissKeyboard() {
        focusManager.clearFocus()
        keyboardController?.hide()
    }

    fun prefetchNextPage(
        clean: String,
        src: String,
        sort: String,
        seeds: Int,
        curPage: Int,
        maxPg: Int,
        hasMore: Boolean,
        gen: Int,
    ) {
        val nextPg = curPage + 1
        if (nextPg > maxPg && !hasMore) return
        val key = cacheKey(clean, src, sort, seeds, nextPg)
        if (pageCache.containsKey(key) || prefetchingKeys.containsKey(key)) return
        prefetchingKeys[key] = true
        scope.launch {
            try {
                onExecuteSearch(clean, src, sort, seeds, nextPg).onSuccess { resp ->
                    val safeTotal = resp.totalPages.coerceAtLeast(1)
                    if (resp.page == nextPg && resp.results.isNotEmpty()) {
                        if (pageCache.size >= 60) {
                            pageCache.keys.firstOrNull()?.let { pageCache.remove(it) }
                        }
                        pageCache[key] = CachedSearchPage(
                            items = resp.results,
                            total = resp.total,
                            totalPages = safeTotal,
                            moreAvailable = resp.moreAvailable,
                        )
                    }
                    if (gen == searchGen && page == curPage) {
                        totalPages = maxOf(totalPages, safeTotal)
                        moreAvailable = resp.moreAvailable || curPage < totalPages
                    }
                }
            } finally {
                prefetchingKeys.remove(key)
            }
        }
    }

    var pendingOfflineSearch by remember { mutableStateOf<Triple<Int, Int, String>?>(null) }
    var pendingOfflineCustom by remember { mutableStateOf(false) }

    fun runSearch(
        targetPage: Int = 1,
        forceSeeds: Int = minSeeders,
        forceSource: String = selectedSource,
        forceRefresh: Boolean = false,
        useActiveQuery: Boolean = false,
    ) {
        val clean = if (useActiveQuery) {
            activeQuery.ifBlank { query.trim() }
        } else {
            query.trim()
        }
        if (clean.isEmpty() && !(showCustomPanel && customUrl.isNotBlank())) return
        if (clean.isNotEmpty()) activeQuery = clean
        dismissKeyboard()
        hasSearched = true
        errorMsg = null
        val gen = ++searchGen
        val isGoingBack = !forceRefresh && targetPage < page

        if (!showCustomPanel) {
            if (targetPage == 1) onRecordSearchHistory(clean)
            if (forceRefresh) {
                val prefix = "${clean.lowercase()}|$forceSource|"
                pageCache.keys.filter { it.startsWith(prefix) }.forEach { pageCache.remove(it) }
                prefetchingKeys.keys.filter { it.startsWith(prefix) }.forEach { prefetchingKeys.remove(it) }
            } else {
                val hit = pageCache[cacheKey(clean, forceSource, sortBy, forceSeeds, targetPage)]
                if (hit != null) {
                    pendingOfflineSearch = null
                    pendingOfflineCustom = false
                    results = hit.items
                    page = targetPage
                    totalPages = maxOf(totalPages, hit.totalPages).coerceAtLeast(1)
                    moreAvailable = hit.moreAvailable || targetPage < totalPages
                    loading = false
                    // Only lazy-prefetch forward; never reload previous pages
                    if (!isGoingBack) {
                        prefetchNextPage(clean, forceSource, sortBy, forceSeeds, targetPage, totalPages, moreAvailable, gen)
                    }
                    return
                }
            }
        }

        pendingOfflineSearch = null
        pendingOfflineCustom = false
        loading = true
        scope.launch {
            var keepSkeleton = false
            if (showCustomPanel && customUrl.isNotBlank()) {
                onSearchCustomUrl(customUrl.trim(), clean, customName.trim(), true)
                    .onSuccess { list ->
                        if (gen != searchGen) return@onSuccess
                        results = list
                        page = 1
                        totalPages = 1
                        moreAvailable = false
                        showCustomPanel = false
                    }
                    .onFailure {
                        if (gen != searchGen) return@onFailure
                        errorMsg = if (isOffline) "No internet connection. Tap Retry to try again." else (it.message ?: "Unable to fetch feed.")
                    }
            } else {
                // page = 0 signals Rust to bypass & refresh the query session cache
                val requestPage = if (forceRefresh && targetPage == 1) 0 else targetPage
                onExecuteSearch(clean, forceSource, sortBy, forceSeeds, requestPage)
                    .onSuccess { resp ->
                        val safeTotal = resp.totalPages.coerceAtLeast(1)
                        val actualPage = resp.page.coerceAtLeast(1)
                        val key = cacheKey(clean, forceSource, sortBy, forceSeeds, actualPage)
                        if (pageCache.size >= 60) {
                            pageCache.keys.firstOrNull()?.let { pageCache.remove(it) }
                        }
                        pageCache[key] = CachedSearchPage(
                            items = resp.results,
                            total = resp.total,
                            totalPages = safeTotal,
                            moreAvailable = resp.moreAvailable,
                        )
                        if (gen != searchGen) return@onSuccess
                        results = resp.results
                        page = actualPage
                        totalPages = safeTotal
                        moreAvailable = resp.moreAvailable
                        if (!isGoingBack) {
                            prefetchNextPage(clean, forceSource, sortBy, forceSeeds, actualPage, safeTotal, resp.moreAvailable, gen)
                        }
                    }
                    .onFailure {
                        if (gen != searchGen) return@onFailure
                        errorMsg = it.message ?: if (isOffline) "No internet connection. Tap Retry to try again." else "Search unavailable."
                    }
            }
            if (gen == searchGen && !keepSkeleton) {
                loading = false
            }
        }
    }

    LaunchedEffect(isOffline) {
        if (!isOffline) {
            if (pendingOfflineCustom) {
                pendingOfflineCustom = false
                runSearch(1)
            } else {
                val pending = pendingOfflineSearch
                if (pending != null) {
                    pendingOfflineSearch = null
                    runSearch(pending.first, pending.second, pending.third)
                }
            }
        }
    }

    if (visible) {
        BackHandler(onBack = onDismiss)
    }

    AnimatedVisibility(
        visible = visible,
        enter = fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically(KyokoMotion.intOffsetSlideTween()) { it / 20 },
        exit = fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically(KyokoMotion.intOffsetSlideTween()) { it / 20 },
    ) {
        // Absorb all touches so underlying home header/kebab cannot be clicked through
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(palette.bgCanvas)
                .clickable(
                    interactionSource = remember { MutableInteractionSource() },
                    indication = null,
                    onClick = {},
                )
                .statusBarsPadding(),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Box(modifier = Modifier.fillMaxWidth().widthIn(max = 880.dp)) {
                ClaudeSearchTopBar(
                    query = query,
                    onQueryChange = { query = it },
                    placeholder = "Search torrents",
                    onBack = {
                        dismissKeyboard()
                        onDismiss()
                    },
                    onSubmit = { runSearch(1, forceRefresh = true) },
                    trailingPillContent = {
                        if (query.isNotBlank()) {
                            Box(
                                modifier = Modifier
                                    .size(28.dp)
                                    .clip(CircleShape)
                                    .background(palette.btnPrimaryBg)
                                    .clickable { runSearch(1, forceRefresh = true) },
                                contentAlignment = Alignment.Center,
                            ) {
                                KyokoIcon(KyokoIconName.ArrowRight, size = 14.dp, tint = palette.btnPrimaryInk, contentDescription = "Search")
                            }
                        }
                    },
                )
            }

            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .clip(KyokoShapes.TopSheet)
                    .background(palette.bgSheet)
                    .navigationBarsPadding(),
                contentAlignment = Alignment.TopCenter,
            ) {
                Column(modifier = Modifier.fillMaxSize().widthIn(max = 880.dp)) {
                    // Equal-width, equal-spacing filter & sort chips
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Box(modifier = Modifier.weight(1f)) {
                            EqualChip(
                                label = sourceLabel,
                                active = selectedSource != "all",
                                icon = KyokoIconName.ChevronDown,
                                onClick = { sourceMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = sourceMenuOpen,
                                onDismissRequest = { sourceMenuOpen = false },
                                items = buildList {
                                    BuiltinIndexers.forEach { (id, label) ->
                                        add(
                                            KyokoMenuItem(
                                                id = "src_$id",
                                                label = label,
                                                selected = selectedSource == id,
                                                onClick = {
                                                    selectedSource = id
                                                    if (activeQuery.isNotBlank() || query.isNotBlank()) runSearch(1, forceSource = id, useActiveQuery = true)
                                                },
                                            ),
                                        )
                                    }
                                    customSources.forEachIndexed { idx, cs ->
                                        val key = "custom:${cs.id}"
                                        add(
                                            KyokoMenuItem(
                                                id = key,
                                                label = cs.name,
                                                icon = KyokoIconName.Rss,
                                                selected = selectedSource == key,
                                                dividerBefore = idx == 0,
                                                onClick = {
                                                    selectedSource = key
                                                    if (activeQuery.isNotBlank() || query.isNotBlank()) runSearch(1, forceSource = key, useActiveQuery = true)
                                                },
                                            ),
                                        )
                                    }
                                    add(
                                        KyokoMenuItem(
                                            id = "custom_add",
                                            label = "Custom feed URL",
                                            icon = KyokoIconName.Plus,
                                            dividerBefore = true,
                                            onClick = { showCustomPanel = !showCustomPanel },
                                        ),
                                    )
                                },
                            )
                        }

                        Box(modifier = Modifier.weight(1f)) {
                            val sortLabel = when (sortBy) {
                                "size" -> "Largest"
                                "size_asc" -> "Smallest"
                                "seeders" -> "Seeders"
                                "seeders_asc" -> "Fewest"
                                "leechers" -> "Peers"
                                "name" -> "Name"
                                else -> "Default"
                            }
                            EqualChip(
                                label = sortLabel,
                                active = sortBy != "default",
                                icon = KyokoIconName.SortLines,
                                onClick = { sortMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = sortMenuOpen,
                                onDismissRequest = { sortMenuOpen = false },
                                items = listOf(
                                    KyokoMenuItem("default", "Default", selected = sortBy == "default") { sortBy = "default" },
                                    KyokoMenuItem("seeders", "Most seeders", selected = sortBy == "seeders") { sortBy = "seeders" },
                                    KyokoMenuItem("seeders_asc", "Fewest seeders", selected = sortBy == "seeders_asc") { sortBy = "seeders_asc" },
                                    KyokoMenuItem("leechers", "Most peers", selected = sortBy == "leechers") { sortBy = "leechers" },
                                    KyokoMenuItem("size", "Largest first", selected = sortBy == "size") { sortBy = "size" },
                                    KyokoMenuItem("size_asc", "Smallest first", selected = sortBy == "size_asc") { sortBy = "size_asc" },
                                    KyokoMenuItem("name", "Name (A-Z)", selected = sortBy == "name") { sortBy = "name" },
                                ),
                            )
                        }

                        Box(modifier = Modifier.weight(1f)) {
                            val seedsChipLabel = when (seedersMode) {
                                "min" -> "Min"
                                "max" -> "Max"
                                else -> "Auto"
                            }
                            EqualChip(
                                label = seedsChipLabel,
                                active = seedersMode != "auto",
                                icon = KyokoIconName.Filter,
                                onClick = { seedsMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = seedsMenuOpen,
                                onDismissRequest = { seedsMenuOpen = false },
                                items = buildList {
                                    add(
                                        KyokoMenuItem(
                                            id = "seeds_mode_auto",
                                            label = "Auto (default)",
                                            selected = seedersMode == "auto",
                                            onClick = {
                                                seedersMode = "auto"
                                                if (activeQuery.isNotBlank() || query.isNotBlank()) runSearch(1, forceSeeds = 0, useActiveQuery = true)
                                            },
                                        ),
                                    )
                                    add(
                                        KyokoMenuItem(
                                            id = "seeds_mode_min",
                                            label = "Min seeders",
                                            selected = seedersMode == "min",
                                            onClick = {
                                                seedersMode = "min"
                                                if (activeQuery.isNotBlank() || query.isNotBlank()) runSearch(1, forceSeeds = 1, useActiveQuery = true)
                                            },
                                        ),
                                    )
                                    add(
                                        KyokoMenuItem(
                                            id = "seeds_mode_max",
                                            label = "Max seeders",
                                            selected = seedersMode == "max",
                                            onClick = {
                                                seedersMode = "max"
                                                if (activeQuery.isNotBlank() || query.isNotBlank()) runSearch(1, forceSeeds = 0, useActiveQuery = true)
                                            },
                                        ),
                                    )
                                },
                            )
                        }
                    }

                    // Media type filter row (All, Video, Audio, Images, Documents)
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(start = 16.dp, end = 16.dp, bottom = 10.dp),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        listOf(
                            "all" to "All",
                            "video" to "Video",
                            "audio" to "Audio",
                            "images" to "Images",
                            "documents" to "Docs",
                        ).forEach { (key, label) ->
                            val active = typeFilter == key
                            Box(
                                modifier = Modifier
                                    .weight(1f)
                                    .clip(KyokoShapes.Pill)
                                    .background(if (active) palette.accentTint else palette.bgSurface)
                                    .clickable { typeFilter = key }
                                    .padding(vertical = 7.dp),
                                contentAlignment = Alignment.Center,
                            ) {
                                Text(
                                    text = label,
                                    style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                    color = if (active) palette.accent else palette.inkSecondary,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            }
                        }
                    }

                    AnimatedVisibility(visible = showCustomPanel) {
                        Column(
                            modifier = Modifier
                                .fillMaxWidth()
                                .padding(horizontal = 16.dp, vertical = 6.dp)
                                .clip(RoundedCornerShape(18.dp))
                                .background(palette.bgSurface)
                                .padding(14.dp),
                            verticalArrangement = Arrangement.spacedBy(8.dp),
                        ) {
                            Text("Custom feed URL", style = typo.cardTitle, color = palette.inkPrimary)
                            M3ETextField(
                                value = customUrl,
                                onValueChange = { customUrl = it },
                                placeholder = "https://example.org/rss.xml",
                            )
                            Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                M3ETextField(
                                    value = customName,
                                    onValueChange = { customName = it },
                                    placeholder = "Label (optional)",
                                    modifier = Modifier.weight(1f),
                                )
                                M3EPillButton(
                                    text = "Fetch",
                                    primary = true,
                                    compact = true,
                                    enabled = customUrl.startsWith("http"),
                                    onClick = { runSearch(1) },
                                )
                            }
                        }
                    }

                    val bodyState = when {
                        loading -> "loading"
                        errorMsg != null -> "error"
                        displayResults.isEmpty() -> "empty"
                        else -> "results"
                    }
                    val bodySnapshot = remember(bodyState, typeFilter, page, displayResults, errorMsg) {
                        SearchBodySnapshot(
                            state = bodyState,
                            filter = typeFilter,
                            page = page,
                            items = displayResults,
                            errText = errorMsg.orEmpty(),
                        )
                    }
                    AnimatedContent(
                        targetState = bodySnapshot,
                        contentKey = { snap ->
                            if (snap.state == "results") {
                                "results:${snap.filter}:${snap.page}:${snap.items.size}:${snap.items.firstOrNull()?.magnet?.hashCode() ?: 0}"
                            } else {
                                snap.state
                            }
                        },
                        transitionSpec = { fadeIn(tween(150)) togetherWith fadeOut(tween(100)) },
                        label = "searchBody",
                        modifier = Modifier.fillMaxWidth().weight(1f),
                    ) { snap ->
                        when (snap.state) {
                            "loading" -> SearchSkeletonList(count = 7)

                            "error" -> Box(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(horizontal = 24.dp),
                                contentAlignment = Alignment.Center,
                            ) {
                                val errCode = com.kyoko.app.ui.navigation.kyokoErrorCode(snap.errText)
                                Column(
                                    modifier = Modifier
                                        .widthIn(max = 280.dp)
                                        .clip(RoundedCornerShape(22.dp))
                                        .background(palette.bgSurface)
                                        .border(
                                            0.75.dp,
                                            palette.statusDanger.copy(alpha = 0.24f),
                                            RoundedCornerShape(22.dp),
                                        )
                                        .padding(horizontal = 24.dp, vertical = 22.dp),
                                    horizontalAlignment = Alignment.CenterHorizontally,
                                ) {
                                    Row(
                                        modifier = Modifier
                                            .clip(KyokoShapes.Pill)
                                            .background(palette.statusDangerSoft)
                                            .border(0.5.dp, palette.statusDanger.copy(alpha = 0.28f), KyokoShapes.Pill)
                                            .padding(horizontal = 12.dp, vertical = 5.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(7.dp),
                                    ) {
                                        Box(
                                            modifier = Modifier
                                                .size(7.dp)
                                                .clip(CircleShape)
                                                .background(palette.statusDanger),
                                        )
                                        Text(
                                            text = errCode,
                                            style = typo.monoCode.copy(fontWeight = FontWeight.SemiBold),
                                            color = palette.statusDanger,
                                            maxLines = 1,
                                        )
                                    }
                                    Spacer(Modifier.height(16.dp))
                                    M3EPillButton(
                                        text = "Retry",
                                        primary = true,
                                        compact = true,
                                        enabled = activeQuery.isNotBlank() || query.isNotBlank(),
                                        onClick = { runSearch(page, forceRefresh = page == 1, useActiveQuery = true) },
                                    )
                                }
                            }

                            "empty" -> Column(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(horizontal = 28.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.Center,
                            ) {
                                SearchEmptyIllustration()
                                Spacer(Modifier.height(14.dp))
                                Text(
                                    text = if (hasSearched) "No results found" else "Find what you need",
                                    style = typo.pageTitle,
                                    color = palette.inkPrimary,
                                    textAlign = TextAlign.Center,
                                )
                                Spacer(Modifier.height(6.dp))
                                Text(
                                    text = if (hasSearched) {
                                        "Nothing matched across active indexes. Try broadening your terms or look it up on the web."
                                    } else {
                                        "Search across public indexes with smart keyword matching and safety filtering."
                                    },
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                    textAlign = TextAlign.Center,
                                )
                                val fallbackQ = activeQuery.ifBlank { query }.trim()
                                AnimatedVisibility(
                                    visible = hasSearched && fallbackQ.isNotEmpty(),
                                    enter = fadeIn(tween(200)) + scaleIn(initialScale = 0.94f, animationSpec = tween(200)),
                                    exit = fadeOut(tween(120)),
                                ) {
                                    Column(horizontalAlignment = Alignment.CenterHorizontally) {
                                        Spacer(Modifier.height(18.dp))
                                        M3EPillButton(
                                            text = "Look for it",
                                            primary = true,
                                            icon = KyokoIconName.Globe,
                                            onClick = { launchWebSearch(fallbackQ) },
                                        )
                                    }
                                }
                            }

                            else -> {
                                val resultsListState = rememberLazyListState()
                                val hasMultiplePages = totalPages > 1 || moreAvailable
                                var resultsScrollingUp by remember { mutableStateOf(false) }
                                var pagerScrollVisible by remember { mutableStateOf(true) }
                                LaunchedEffect(page, activeQuery, selectedSource, sortBy) {
                                    pagerScrollVisible = true
                                    resultsScrollingUp = false
                                    if (resultsListState.firstVisibleItemIndex > 0 || resultsListState.firstVisibleItemScrollOffset > 0) {
                                        resultsListState.scrollToItem(0)
                                    }
                                }
                                LaunchedEffect(resultsListState) {
                                    var prevIdx = resultsListState.firstVisibleItemIndex
                                    var prevOff = resultsListState.firstVisibleItemScrollOffset
                                    snapshotFlow {
                                        Triple(
                                            resultsListState.firstVisibleItemIndex,
                                            resultsListState.firstVisibleItemScrollOffset,
                                            !resultsListState.canScrollForward,
                                        )
                                    }.collect { (idx, off, atBottom) ->
                                        if (idx == 0 && off == 0) {
                                            resultsScrollingUp = false
                                            pagerScrollVisible = true
                                        } else if (atBottom) {
                                            pagerScrollVisible = true
                                        } else if (idx < prevIdx || (idx == prevIdx && off < prevOff - 10)) {
                                            resultsScrollingUp = true
                                            pagerScrollVisible = true
                                        } else if (idx > prevIdx || (idx == prevIdx && off > prevOff + 10)) {
                                            resultsScrollingUp = false
                                            pagerScrollVisible = false
                                        }
                                        prevIdx = idx
                                        prevOff = off
                                    }
                                }
                                val showResultsTopBtn by remember {
                                    derivedStateOf { resultsScrollingUp && resultsListState.firstVisibleItemIndex >= 6 }
                                }
                                val showPagerBar = hasMultiplePages && pagerScrollVisible
                                val topBtnBottomPad by animateDpAsState(
                                    targetValue = if (showPagerBar) 82.dp else 24.dp,
                                    animationSpec = spring(
                                        dampingRatio = Spring.DampingRatioNoBouncy,
                                        stiffness = Spring.StiffnessMediumLow,
                                    ),
                                    label = "topBtnPad",
                                )
                                Box(modifier = Modifier.fillMaxSize()) {
                                LazyColumn(
                                    state = resultsListState,
                                    modifier = Modifier.fillMaxSize(),
                                    contentPadding = PaddingValues(
                                        start = 16.dp,
                                        end = 16.dp,
                                        top = 4.dp,
                                        bottom = if (hasMultiplePages) 92.dp else 24.dp,
                                    ),
                                    verticalArrangement = Arrangement.spacedBy(2.dp),
                                ) {
                                itemsIndexed(
                                    items = snap.items,
                                    key = { idx, item -> "${item.infoHash}_${item.magnet.hashCode()}_$idx" },
                                ) { _, item ->
                                    val rawIh = item.infoHash.trim().lowercase()
                                    val rawMag = item.magnet.trim().lowercase()
                                    val itemKeys = remember(rawIh, rawMag) {
                                        extractNormalizedTorrentKeys(rawIh, rawMag)
                                    }
                                    val itemKey = itemKeys.firstOrNull() ?: rawMag
                                    val isAdded = itemKeys.any { it in activeTransferKeys } || (itemKey in addedFallbackJobs)
                                    val isAdding = itemKey in addingKeys
                                    val isBookmarked = itemKeys.any { it in localBookmarked } ||
                                        (rawMag.isNotEmpty() && rawMag in localBookmarked)
                                    val isBookmarking = itemKey in bookmarkingKeys
                                    val btnState = when {
                                        isAdded -> "added"
                                        isAdding -> "adding"
                                        else -> "idle"
                                    }
                                    val risky = isSuspiciousResult(item.name)
                                    Row(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .clip(RoundedCornerShape(14.dp))
                                            .combinedClickable(
                                                enabled = !isAdding,
                                                interactionSource = remember { MutableInteractionSource() },
                                                indication = null,
                                                onClick = {
                                                    if (!isAdded) {
                                                        if (itemKey !in addingKeys) {
                                                            addingKeys = addingKeys + itemKey
                                                            val beforeIds = currentJobIds()
                                                            scope.launch {
                                                                val ok = try {
                                                                    onAddResultMagnet(item)
                                                                } catch (_: Throwable) {
                                                                    false
                                                                }
                                                                addingKeys = addingKeys - itemKey
                                                                if (ok && itemKeys.isEmpty()) {
                                                                    val addedIds = currentJobIds() - beforeIds
                                                                    if (addedIds.isNotEmpty()) {
                                                                        addedFallbackJobs = addedFallbackJobs + (itemKey to addedIds)
                                                                    }
                                                                }
                                                            }
                                                        }
                                                    } else {
                                                        onCopyMagnet(item.magnet)
                                                    }
                                                },
                                                onLongClick = {
                                                    if (hapticsEnabled) {
                                                        HapticsHelper.performClick(context, view)
                                                    }
                                                    longPressedItem = item
                                                },
                                            )
                                            .padding(horizontal = 8.dp, vertical = 12.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                                    ) {
                                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                            Text(
                                                text = item.name,
                                                style = typo.bodyMedium,
                                                color = palette.inkPrimary,
                                                maxLines = 2,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                            Row(
                                                verticalAlignment = Alignment.CenterVertically,
                                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                                            ) {
                                                Text(
                                                    text = formatIndexerLabel(item.source),
                                                    style = typo.caption,
                                                    color = palette.inkMuted,
                                                    maxLines = 1,
                                                    overflow = TextOverflow.Ellipsis,
                                                )
                                                if (risky) {
                                                    KyokoIcon(
                                                        icon = KyokoIconName.ShieldAlert,
                                                        size = 13.dp,
                                                        tint = palette.statusWarn,
                                                        contentDescription = "Potentially unsafe file type",
                                                    )
                                                }
                                            }
                                        }

                                        Row(
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(8.dp),
                                        ) {
                                            Column(horizontalAlignment = Alignment.End) {
                                                if (item.sizeBytes > 0) {
                                                    Text(
                                                        text = Formatters.formatBytes(item.sizeBytes),
                                                        style = typo.monoMetric,
                                                        color = palette.inkSecondary,
                                                        maxLines = 1,
                                                    )
                                                }
                                                Text(
                                                    text = "▲ ${item.seeders}",
                                                    style = typo.caption.copy(fontWeight = FontWeight.Medium),
                                                    color = palette.statusOk,
                                                    maxLines = 1,
                                                )
                                            }

                                            val bmBg by animateColorAsState(
                                                targetValue = if (isBookmarked) palette.accentTint else palette.circleButton,
                                                animationSpec = tween(180),
                                                label = "bmBg",
                                            )
                                            val bmInk by animateColorAsState(
                                                targetValue = if (isBookmarked) palette.accent else palette.inkSecondary,
                                                animationSpec = tween(180),
                                                label = "bmInk",
                                            )
                                            val bmScale by animateFloatAsState(
                                                targetValue = if (isBookmarked) 1.0f else 0.96f,
                                                animationSpec = spring(
                                                    dampingRatio = Spring.DampingRatioMediumBouncy,
                                                    stiffness = Spring.StiffnessMedium,
                                                ),
                                                label = "bmScale",
                                            )
                                            Box(
                                                modifier = Modifier
                                                    .size(32.dp)
                                                    .scale(bmScale)
                                                    .clip(CircleShape)
                                                    .background(bmBg)
                                                    .clickable(enabled = !isBookmarking) {
                                                        bookmarkingKeys = bookmarkingKeys + itemKey
                                                        scope.launch {
                                                            val nextState = try {
                                                                onToggleBookmark(item)
                                                            } catch (_: Throwable) {
                                                                null
                                                            }
                                                            bookmarkingKeys = bookmarkingKeys - itemKey
                                                            val matchKeys = (itemKeys + listOf(itemKey, rawMag)).filter { it.isNotEmpty() }
                                                            if (nextState == true) {
                                                                localBookmarked = localBookmarked + matchKeys
                                                                bmOverrides = bmOverrides + matchKeys.associateWith { true }
                                                            } else if (nextState == false) {
                                                                localBookmarked = localBookmarked - matchKeys.toSet()
                                                                bmOverrides = bmOverrides + matchKeys.associateWith { false }
                                                            }
                                                        }
                                                    },
                                                contentAlignment = Alignment.Center,
                                            ) {
                                                AnimatedContent(
                                                    targetState = isBookmarked,
                                                    transitionSpec = {
                                                        (fadeIn(tween(140)) + scaleIn(tween(180), initialScale = 0.72f)) togetherWith
                                                            (fadeOut(tween(100)) + scaleOut(tween(100), targetScale = 0.72f))
                                                    },
                                                    label = "bmIcon",
                                                ) { saved ->
                                                    KyokoIcon(
                                                        icon = if (saved) KyokoIconName.BookmarkFilled else KyokoIconName.Bookmark,
                                                        size = 15.dp,
                                                        tint = bmInk,
                                                        contentDescription = if (saved) "Remove bookmark" else "Bookmark torrent",
                                                    )
                                                }
                                            }

                                            AnimatedContent(
                                                targetState = btnState,
                                                transitionSpec = {
                                                    (fadeIn(tween(140)) + scaleIn(tween(160), initialScale = 0.78f)) togetherWith
                                                        (fadeOut(tween(100)) + scaleOut(tween(100), targetScale = 0.78f))
                                                },
                                                label = "addGlyph",
                                            ) { state ->
                                                Box(
                                                    modifier = Modifier
                                                        .size(32.dp)
                                                        .clip(CircleShape)
                                                        .background(
                                                            when (state) {
                                                                "added" -> palette.statusOkSoft
                                                                "adding" -> palette.accentTint
                                                                else -> palette.circleButton
                                                            },
                                                        ),
                                                    contentAlignment = Alignment.Center,
                                                ) {
                                                    when (state) {
                                                        "adding" -> CircularProgressIndicator(
                                                            modifier = Modifier.size(15.dp),
                                                            strokeWidth = 2.dp,
                                                            color = palette.accent,
                                                        )
                                                        "added" -> KyokoIcon(
                                                            icon = KyokoIconName.Check,
                                                            size = 15.dp,
                                                            tint = palette.statusOk,
                                                        )
                                                        else -> KyokoIcon(
                                                            icon = KyokoIconName.Plus,
                                                            size = 15.dp,
                                                            tint = palette.inkPrimary,
                                                        )
                                                    }
                                                }
                                            }
                                        }
                                    }
                                }

                                }
                                ScrollToTopButton(
                                    visible = showResultsTopBtn,
                                    onClick = {
                                        resultsScrollingUp = false
                                        scope.launch {
                                            if (resultsListState.firstVisibleItemIndex > 12) {
                                                resultsListState.scrollToItem(12)
                                            }
                                            resultsListState.animateScrollToItem(0)
                                        }
                                    },
                                    modifier = Modifier
                                        .align(Alignment.BottomEnd)
                                        .padding(end = 18.dp, bottom = topBtnBottomPad),
                                )
                                SearchPaginationBar(
                                    visible = showPagerBar,
                                    page = page,
                                    totalPages = totalPages,
                                    moreAvailable = moreAvailable,
                                    loading = loading,
                                    onPrev = { runSearch(page - 1, useActiveQuery = true) },
                                    onNext = { runSearch(page + 1, useActiveQuery = true) },
                                    modifier = Modifier
                                        .align(Alignment.BottomCenter)
                                        .padding(horizontal = 16.dp, vertical = 16.dp),
                                )
                                }
                            }
                        }
                    }
                }
            }
        }

        longPressedItem?.let { target ->
            val rawIh = target.infoHash.trim().lowercase()
            val rawMag = target.magnet.trim().lowercase()
            val itemKeys = remember(rawIh, rawMag) { extractNormalizedTorrentKeys(rawIh, rawMag) }
            val itemKey = itemKeys.firstOrNull() ?: rawMag
            var popupJustAddedKey by remember(target) { mutableStateOf<String?>(null) }
            val isAdded = itemKeys.any { it in activeTransferKeys } ||
                (itemKey in addedFallbackJobs) ||
                (popupJustAddedKey == itemKey)
            val isAdding = itemKey in addingKeys
            val isBookmarked = itemKeys.any { it in localBookmarked } ||
                (rawMag.isNotEmpty() && rawMag in localBookmarked)
            val isBookmarking = itemKey in bookmarkingKeys
            val risky = isSuspiciousResult(target.name)

            Dialog(onDismissRequest = { longPressedItem = null }) {
                Column(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(KyokoShapes.ModalCard)
                        .background(palette.bgSheet)
                        .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                        .padding(20.dp),
                    verticalArrangement = Arrangement.spacedBy(14.dp),
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        Text(
                            text = "Torrent Actions",
                            style = typo.sheetTitle,
                            color = palette.inkPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.weight(1f),
                        )
                        Box(
                            modifier = Modifier
                                .size(32.dp)
                                .clip(CircleShape)
                                .background(palette.circleButton)
                                .clickable { longPressedItem = null },
                            contentAlignment = Alignment.Center,
                        ) {
                            KyokoIcon(
                                icon = KyokoIconName.X,
                                size = 15.dp,
                                tint = palette.inkPrimary,
                                contentDescription = "Close",
                            )
                        }
                    }

                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .heightIn(max = 72.dp)
                            .clip(RoundedCornerShape(12.dp))
                            .background(palette.bgSurface)
                            .border(1.dp, palette.borderHairline, RoundedCornerShape(12.dp))
                            .verticalScroll(rememberScrollState())
                            .padding(horizontal = 12.dp, vertical = 10.dp),
                    ) {
                        Text(
                            text = target.name,
                            style = typo.bodyMedium,
                            color = palette.inkPrimary,
                        )
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Text(
                            text = buildString {
                                append(formatIndexerLabel(target.source))
                                if (target.sizeBytes > 0) {
                                    append(" • ")
                                    append(Formatters.formatBytes(target.sizeBytes))
                                }
                                append(" • ▲ ")
                                append(target.seeders)
                            },
                            style = typo.caption,
                            color = palette.inkMuted,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.weight(1f),
                        )
                        if (risky) {
                            KyokoIcon(
                                icon = KyokoIconName.ShieldAlert,
                                size = 14.dp,
                                tint = palette.statusWarn,
                                contentDescription = "Potentially unsafe file type",
                            )
                        }
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        M3EPillButton(
                            text = if (isBookmarked) "Bookmarked" else "Bookmark",
                            icon = if (isBookmarked) KyokoIconName.BookmarkFilled else KyokoIconName.Bookmark,
                            active = isBookmarked,
                            enabled = !isBookmarking,
                            compact = true,
                            onClick = {
                                if (itemKey !in bookmarkingKeys) {
                                    bookmarkingKeys = bookmarkingKeys + itemKey
                                    scope.launch {
                                        val nextState = try {
                                            onToggleBookmark(target)
                                        } catch (_: Throwable) {
                                            null
                                        }
                                        bookmarkingKeys = bookmarkingKeys - itemKey
                                        val matchKeys = (itemKeys + listOf(itemKey, rawMag)).filter { it.isNotEmpty() }
                                        if (nextState == true) {
                                            localBookmarked = localBookmarked + matchKeys
                                            bmOverrides = bmOverrides + matchKeys.associateWith { true }
                                        } else if (nextState == false) {
                                            localBookmarked = localBookmarked - matchKeys.toSet()
                                            bmOverrides = bmOverrides + matchKeys.associateWith { false }
                                        }
                                    }
                                }
                            },
                            modifier = Modifier.weight(1f),
                        )
                        val popupDownloadState = when {
                            isAdded -> "added"
                            isAdding -> "adding"
                            else -> "idle"
                        }
                        val dlInteraction = remember { MutableInteractionSource() }
                        val dlPressed by dlInteraction.collectIsPressedAsState()
                        val dlScale by animateFloatAsState(
                            targetValue = if (dlPressed && !isAdding && !isAdded) 0.96f else 1f,
                            animationSpec = KyokoMotion.pressMorphSpring(),
                            label = "popupDlScale",
                        )
                        val dlBg by animateColorAsState(
                            targetValue = when (popupDownloadState) {
                                "added" -> palette.statusOkSoft
                                "adding" -> palette.accentTint
                                else -> palette.btnPrimaryBg
                            },
                            animationSpec = tween(200, easing = FastOutSlowInEasing),
                            label = "popupDlBg",
                        )
                        val dlFg by animateColorAsState(
                            targetValue = when (popupDownloadState) {
                                "added" -> palette.statusOk
                                "adding" -> palette.accent
                                else -> palette.btnPrimaryInk
                            },
                            animationSpec = tween(200, easing = FastOutSlowInEasing),
                            label = "popupDlFg",
                        )
                        Row(
                            modifier = Modifier
                                .weight(1f)
                                .scale(dlScale)
                                .defaultMinSize(minHeight = 36.dp)
                                .clip(KyokoShapes.Pill)
                                .background(dlBg)
                                .clickable(
                                    interactionSource = dlInteraction,
                                    indication = null,
                                    enabled = !isAdding && !isAdded,
                                    onClick = {
                                        if (hapticsEnabled) {
                                            HapticsHelper.performClick(view.context, view)
                                        }
                                        if (itemKey !in addingKeys) {
                                            addingKeys = addingKeys + itemKey
                                            val beforeIds = currentJobIds()
                                            scope.launch {
                                                val ok = try {
                                                    onAddResultMagnet(target)
                                                } catch (_: Throwable) {
                                                    false
                                                }
                                                if (ok) {
                                                    popupJustAddedKey = itemKey
                                                    val addedIds = currentJobIds() - beforeIds
                                                    if (itemKeys.isEmpty() && addedIds.isNotEmpty()) {
                                                        addedFallbackJobs = addedFallbackJobs + (itemKey to addedIds)
                                                    }
                                                }
                                                addingKeys = addingKeys - itemKey
                                                if (ok) {
                                                    delay(380L)
                                                    if (longPressedItem == target) {
                                                        longPressedItem = null
                                                    }
                                                }
                                            }
                                        }
                                    },
                                )
                                .padding(horizontal = 14.dp, vertical = 7.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.Center,
                        ) {
                            AnimatedContent(
                                targetState = popupDownloadState,
                                transitionSpec = {
                                    (fadeIn(tween(160)) + scaleIn(tween(180), initialScale = 0.86f)) togetherWith
                                        (fadeOut(tween(110)) + scaleOut(tween(110), targetScale = 0.86f))
                                },
                                label = "popupDlContent",
                            ) { state ->
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.Center,
                                ) {
                                    when (state) {
                                        "adding" -> {
                                            CircularProgressIndicator(
                                                modifier = Modifier.size(14.dp),
                                                strokeWidth = 2.dp,
                                                color = dlFg,
                                            )
                                            Spacer(Modifier.width(7.dp))
                                            Text(
                                                text = "Adding…",
                                                style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                                color = dlFg,
                                                maxLines = 1,
                                                softWrap = false,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                        "added" -> {
                                            KyokoIcon(
                                                icon = KyokoIconName.Check,
                                                size = 14.dp,
                                                tint = dlFg,
                                            )
                                            Spacer(Modifier.width(7.dp))
                                            Text(
                                                text = "Added",
                                                style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                                color = dlFg,
                                                maxLines = 1,
                                                softWrap = false,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                        else -> {
                                            KyokoIcon(
                                                icon = KyokoIconName.Download,
                                                size = 14.dp,
                                                tint = dlFg,
                                            )
                                            Spacer(Modifier.width(7.dp))
                                            Text(
                                                text = "Download",
                                                style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                                color = dlFg,
                                                maxLines = 1,
                                                softWrap = false,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}


@Composable
private fun SearchPaginationBar(
    visible: Boolean,
    page: Int,
    totalPages: Int,
    moreAvailable: Boolean,
    loading: Boolean,
    onPrev: () -> Unit,
    onNext: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = androidx.compose.ui.platform.LocalContext.current
    val view = LocalView.current
    val hapticsEnabled = LocalKyokoHapticsEnabled.current
    val canPrev = page > 1 && !loading
    val canNext = (page < totalPages || moreAvailable) && !loading

    AnimatedVisibility(
        visible = visible,
        modifier = modifier,
        enter = fadeIn(tween(180, easing = FastOutSlowInEasing)) +
            scaleIn(
                initialScale = 0.92f,
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioMediumBouncy,
                    stiffness = Spring.StiffnessMediumLow,
                ),
            ) +
            slideInVertically(
                initialOffsetY = { it },
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMedium,
                ),
            ),
        exit = fadeOut(tween(140, easing = FastOutSlowInEasing)) +
            scaleOut(targetScale = 0.94f, animationSpec = tween(140, easing = FastOutSlowInEasing)) +
            slideOutVertically(
                targetOffsetY = { it },
                animationSpec = tween(160, easing = FastOutSlowInEasing),
            ),
    ) {
        Row(
            modifier = Modifier
                .shadow(elevation = 10.dp, shape = KyokoShapes.Pill, clip = false)
                .clip(KyokoShapes.Pill)
                .background(palette.bgSurface2)
                .border(1.dp, palette.borderMedium, KyokoShapes.Pill)
                .padding(horizontal = 6.dp, vertical = 5.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            PaginationStepPill(
                label = "Prev",
                icon = KyokoIconName.ChevronLeft,
                iconLeading = true,
                enabled = canPrev,
                primary = false,
                onClick = {
                    if (hapticsEnabled) HapticsHelper.performClick(context, view)
                    onPrev()
                },
            )

            Box(
                modifier = Modifier
                    .widthIn(min = 96.dp)
                    .padding(horizontal = 8.dp),
                contentAlignment = Alignment.Center,
            ) {
                AnimatedContent(
                    targetState = page to "${totalPages}${if (moreAvailable) "+" else ""}",
                    transitionSpec = {
                        val forward = targetState.first >= initialState.first
                        val slideIn = slideInHorizontally(tween(180)) { if (forward) it / 3 else -it / 3 }
                        val slideOut = slideOutHorizontally(tween(140)) { if (forward) -it / 3 else it / 3 }
                        (fadeIn(tween(160)) + slideIn) togetherWith (fadeOut(tween(120)) + slideOut)
                    },
                    label = "pageNumber",
                ) { (pg, tot) ->
                    Text(
                        text = "Page $pg of $tot",
                        style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                        color = palette.inkPrimary,
                        maxLines = 1,
                    )
                }
            }

            PaginationStepPill(
                label = "Next",
                icon = KyokoIconName.ChevronRight,
                iconLeading = false,
                enabled = canNext,
                primary = true,
                onClick = {
                    if (hapticsEnabled) HapticsHelper.performClick(context, view)
                    onNext()
                },
            )
        }
    }
}

@Composable
private fun PaginationStepPill(
    label: String,
    icon: KyokoIconName,
    iconLeading: Boolean,
    enabled: Boolean,
    primary: Boolean,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed && enabled) 0.94f else 1f,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "pagerStepScale",
    )
    val bg by animateColorAsState(
        targetValue = when {
            !enabled -> palette.bgSurface.copy(alpha = 0.55f)
            primary -> palette.btnPrimaryBg
            else -> palette.bgSurface
        },
        animationSpec = tween(160),
        label = "pagerStepBg",
    )
    val fg by animateColorAsState(
        targetValue = when {
            !enabled -> palette.inkMuted
            primary -> palette.btnPrimaryInk
            else -> palette.inkPrimary
        },
        animationSpec = tween(160),
        label = "pagerStepFg",
    )

    Row(
        modifier = Modifier
            .scale(scale)
            .alpha(if (enabled) 1f else 0.45f)
            .clip(KyokoShapes.Pill)
            .background(bg)
            .clickable(
                enabled = enabled,
                interactionSource = interaction,
                indication = null,
                onClick = onClick,
            )
            .padding(
                start = if (iconLeading) 10.dp else 14.dp,
                end = if (iconLeading) 14.dp else 10.dp,
                top = 8.dp,
                bottom = 8.dp,
            ),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(4.dp),
    ) {
        if (iconLeading) {
            KyokoIcon(icon = icon, size = 14.dp, tint = fg)
        }
        Text(
            text = label,
            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
            color = fg,
            maxLines = 1,
        )
        if (!iconLeading) {
            KyokoIcon(icon = icon, size = 14.dp, tint = fg)
        }
    }
}
