package com.kyoko.app.ui.sheets

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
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
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.CustomSearchSourceUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.navigation.ClaudeSearchTopBar
import com.kyoko.app.util.Formatters
import kotlinx.coroutines.launch

private val BuiltinIndexers = listOf(
    "all" to "All Public Indexers",
    "apibay" to "ThePirateBay API",
    "torrentscsv" to "Torrents-CSV",
    "yts" to "YTS Movies",
    "nyaa" to "Nyaa Anime",
    "solidtorrents" to "SolidTorrents",
    "archive" to "Internet Archive",
    "knaben" to "Knaben Database",
    "eztv" to "EZTV Series",
    "subsplease" to "SubsPlease",
    "distrowatch" to "Linux Distros",
)

/**
 * Full-screen clutter-free Claude Search surface matching `Screenshot_20261221_193124_Claude.png`:
 * Top dark canvas header `[ <- | Search torrents  ... ]` + seamless curved `#141413` sheet with crisp spacious rows.
 */
@Composable
fun SearchTorrentsSheet(
    visible: Boolean,
    defaultSource: String,
    defaultMinSeeders: Int,
    customSources: List<CustomSearchSourceUi>,
    initialResults: List<SearchResultUi> = emptyList(),
    initialQuery: String = "",
    onDismiss: () -> Unit,
    onExecuteSearch: suspend (query: String, source: String, sortBy: String, minSeeders: Int, page: Int) -> Result<Triple<List<SearchResultUi>, Int, Int>>,
    onSearchCustomUrl: suspend (url: String, query: String, name: String, saveSource: Boolean) -> Result<List<SearchResultUi>>,
    onAddResultMagnet: (SearchResultUi) -> Unit,
    onCopyMagnet: (String) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val scope = rememberCoroutineScope()

    var query by remember(initialQuery) { mutableStateOf(initialQuery) }
    var selectedSource by remember(defaultSource) { mutableStateOf(defaultSource.ifBlank { "all" }) }
    var sortBy by remember { mutableStateOf("seeders") }
    var seedSegIndex by remember(defaultMinSeeders) {
        mutableIntStateOf(
            when {
                defaultMinSeeders >= 100 -> 3
                defaultMinSeeders >= 20 -> 2
                defaultMinSeeders >= 5 -> 1
                else -> 0
            },
        )
    }
    val minSeeders = when (seedSegIndex) {
        1 -> 5
        2 -> 20
        3 -> 100
        else -> 0
    }

    var results by remember(initialResults) { mutableStateOf(initialResults) }
    var totalResults by remember(initialResults) { mutableIntStateOf(initialResults.size) }
    var page by remember { mutableIntStateOf(1) }
    var totalPages by remember { mutableIntStateOf(1) }
    var loading by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }
    var addedHashes by remember { mutableStateOf<Set<String>>(emptySet()) }
    var kebabOpen by remember { mutableStateOf(false) }
    var showCustomPanel by remember { mutableStateOf(false) }
    var customUrl by remember { mutableStateOf("") }
    var customName by remember { mutableStateOf("") }

    fun runSearch(targetPage: Int = 1) {
        val clean = query.trim()
        if (clean.isEmpty() && !showCustomPanel) return
        loading = true
        errorMsg = null
        scope.launch {
            if (showCustomPanel && customUrl.isNotBlank()) {
                onSearchCustomUrl(customUrl.trim(), clean, customName.trim(), true)
                    .onSuccess { list ->
                        results = list
                        totalResults = list.size
                        page = 1
                        totalPages = 1
                        showCustomPanel = false
                    }
                    .onFailure { errorMsg = it.message ?: "Custom indexer request failed" }
            } else {
                onExecuteSearch(clean, selectedSource, sortBy, minSeeders, targetPage)
                    .onSuccess { (list, tot, totPg) ->
                        results = list
                        totalResults = tot
                        page = targetPage
                        totalPages = totPg.coerceAtLeast(1)
                    }
                    .onFailure { errorMsg = it.message ?: "Search failed" }
            }
            loading = false
        }
    }

    if (visible) {
        BackHandler(onBack = onDismiss)
    }

    AnimatedVisibility(
        visible = visible,
        enter = fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically(KyokoMotion.intOffsetSlideTween()) { it / 18 },
        exit = fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically(KyokoMotion.intOffsetSlideTween()) { it / 18 },
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .background(palette.bgCanvas)
                .statusBarsPadding(),
        ) {
            ClaudeSearchTopBar(
                query = query,
                onQueryChange = { query = it },
                placeholder = "Search torrents",
                onBack = onDismiss,
                onSubmit = { runSearch(1) },
                trailingPillContent = {
                    Box {
                        Box(
                            modifier = Modifier
                                .size(30.dp)
                                .clip(CircleShape)
                                .clickable { kebabOpen = true },
                            contentAlignment = Alignment.Center,
                        ) {
                            KyokoIcon(KyokoIconName.SlidersHorizontal, size = 16.dp, tint = palette.inkSecondary)
                        }
                        KyokoPopoverMenu(
                            expanded = kebabOpen,
                            onDismissRequest = { kebabOpen = false },
                            headerContent = {
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Text("Min Seeders", style = typo.caption, color = palette.inkMuted)
                                    M3ESegmentedControl(
                                        options = listOf("Any", "5+", "20+", "100+"),
                                        selectedIndex = seedSegIndex,
                                        onSelect = {
                                            seedSegIndex = it
                                            if (query.isNotBlank()) runSearch(1)
                                        },
                                    )
                                }
                            },
                            items = buildList {
                                add(KyokoMenuItem("run", "Run search", KyokoIconName.Search) { runSearch(1) })
                                add(KyokoMenuItem("custom", "Custom RSS / JSON feed URL", KyokoIconName.Rss) { showCustomPanel = !showCustomPanel })
                                add(KyokoMenuItem("sort_seeds", "Sort by seeders", KyokoIconName.SortLines, selected = sortBy == "seeders", dividerBefore = true) {
                                    sortBy = "seeders"
                                    if (query.isNotBlank()) runSearch(1)
                                })
                                add(KyokoMenuItem("sort_size", "Sort by size", KyokoIconName.SortLines, selected = sortBy == "size") {
                                    sortBy = "size"
                                    if (query.isNotBlank()) runSearch(1)
                                })
                                BuiltinIndexers.forEachIndexed { i, (id, label) ->
                                    add(
                                        KyokoMenuItem(
                                            id = "src_$id",
                                            label = label,
                                            selected = selectedSource == id,
                                            dividerBefore = i == 0,
                                            onClick = {
                                                selectedSource = id
                                                if (query.isNotBlank()) runSearch(1)
                                            },
                                        ),
                                    )
                                }
                                customSources.forEach { cs ->
                                    val key = "custom:${cs.id}"
                                    add(
                                        KyokoMenuItem(
                                            id = key,
                                            label = cs.name,
                                            icon = KyokoIconName.Rss,
                                            selected = selectedSource == key,
                                            onClick = {
                                                selectedSource = key
                                                if (query.isNotBlank()) runSearch(1)
                                            },
                                        ),
                                    )
                                }
                            },
                        )
                    }
                },
            )

            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .clip(KyokoShapes.TopSheet)
                    .background(palette.bgSheet)
                    .navigationBarsPadding(),
            ) {
                AnimatedVisibility(visible = showCustomPanel) {
                    Column(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 12.dp)
                            .clip(RoundedCornerShape(18.dp))
                            .background(palette.bgSurface)
                            .padding(14.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        Text("Custom Feed / HTML / JSON", style = typo.cardTitle, color = palette.inkPrimary)
                        M3ETextField(
                            value = customUrl,
                            onValueChange = { customUrl = it },
                            placeholder = "https://example.org/rss.xml or search?q={query}",
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                            M3ETextField(
                                value = customName,
                                onValueChange = { customName = it },
                                placeholder = "Feed label (optional)",
                                modifier = Modifier.weight(1f),
                            )
                            M3EPillButton(text = "Fetch", primary = true, compact = true, onClick = { runSearch(1) })
                        }
                    }
                }

                if (errorMsg != null) {
                    Text(
                        text = errorMsg!!,
                        style = typo.caption,
                        color = palette.statusDanger,
                        modifier = Modifier.padding(horizontal = 20.dp, vertical = 8.dp),
                    )
                }

                when {
                    loading -> {
                        Column(
                            modifier = Modifier.fillMaxSize(),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center,
                        ) {
                            CircularProgressIndicator(
                                color = palette.brandPebble,
                                strokeWidth = 2.5.dp,
                                modifier = Modifier.size(28.dp),
                            )
                            Spacer(Modifier.height(10.dp))
                            Text("Searching indexers...", style = typo.body, color = palette.inkMuted)
                        }
                    }

                    results.isEmpty() -> {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .padding(horizontal = 28.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center,
                        ) {
                            Text(
                                text = "Search across 11 public indexers",
                                style = typo.pageTitle,
                                color = palette.inkPrimary,
                            )
                            Spacer(Modifier.height(6.dp))
                            Text(
                                text = "Type above and press search, or open filters for seeders and feeds.",
                                style = typo.caption,
                                color = palette.inkMuted,
                            )
                        }
                    }

                    else -> {
                        LazyColumn(
                            modifier = Modifier.fillMaxSize(),
                            contentPadding = PaddingValues(horizontal = 20.dp, vertical = 14.dp),
                            verticalArrangement = Arrangement.spacedBy(2.dp),
                        ) {
                            items(results, key = { "${it.infoHash}_${it.source}" }) { item ->
                                val isAdded = item.infoHash in addedHashes
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .clip(RoundedCornerShape(14.dp))
                                        .clickable {
                                            if (!isAdded) {
                                                addedHashes = addedHashes + item.infoHash
                                                onAddResultMagnet(item)
                                            } else {
                                                onCopyMagnet(item.magnet)
                                            }
                                        }
                                        .padding(horizontal = 6.dp, vertical = 13.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                                        Text(
                                            text = item.name,
                                            style = typo.bodyMedium,
                                            color = palette.inkPrimary,
                                            maxLines = 1,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                        Text(
                                            text = "${item.source} • ${item.category.ifBlank { "General" }}",
                                            style = typo.caption,
                                            color = palette.inkMuted,
                                        )
                                    }

                                    Row(
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                                    ) {
                                        Column(horizontalAlignment = Alignment.End) {
                                            if (item.sizeBytes > 0) {
                                                Text(
                                                    text = Formatters.formatBytes(item.sizeBytes),
                                                    style = typo.monoMetric,
                                                    color = palette.inkSecondary,
                                                )
                                            }
                                            Text(
                                                text = "▲ ${item.seeders}",
                                                style = typo.caption.copy(fontWeight = FontWeight.Medium),
                                                color = palette.statusOk,
                                            )
                                        }

                                        AnimatedContent(targetState = isAdded, label = "addGlyph") { added ->
                                            Box(
                                                modifier = Modifier
                                                    .size(32.dp)
                                                    .clip(CircleShape)
                                                    .background(if (added) palette.statusOkSoft else palette.circleButton),
                                                contentAlignment = Alignment.Center,
                                            ) {
                                                KyokoIcon(
                                                    icon = if (added) KyokoIconName.Check else KyokoIconName.Plus,
                                                    size = 15.dp,
                                                    tint = if (added) palette.statusOk else palette.inkPrimary,
                                                )
                                            }
                                        }
                                    }
                                }
                            }

                            if (totalPages > 1) {
                                item(key = "pager") {
                                    Row(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .padding(top = 12.dp),
                                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                                    ) {
                                        M3EPillButton(
                                            text = "Previous",
                                            enabled = page > 1 && !loading,
                                            compact = true,
                                            onClick = { runSearch(page - 1) },
                                            modifier = Modifier.weight(1f),
                                        )
                                        M3EPillButton(
                                            text = "Next",
                                            enabled = page < totalPages && !loading,
                                            compact = true,
                                            onClick = { runSearch(page + 1) },
                                            modifier = Modifier.weight(1f),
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
