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
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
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
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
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
    "all" to "All Sources",
    "knaben" to "Knaben",
    "torrentscsv" to "Torrents-CSV",
    "bitsearch" to "BitSearch",
    "nyaa" to "Nyaa",
    "archive" to "Archive.org",
    "eztv" to "EZTV",
    "distrowatch" to "Linux Distros",
)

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
    val focusManager = LocalFocusManager.current
    val keyboardController = LocalSoftwareKeyboardController.current

    var query by remember(initialQuery) { mutableStateOf(initialQuery) }
    var selectedSource by remember(defaultSource) {
        val valid = BuiltinIndexers.any { it.first == defaultSource } || defaultSource.startsWith("custom:")
        mutableStateOf(if (valid) defaultSource else "all")
    }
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
    var hasSearched by remember(initialResults) { mutableStateOf(initialResults.isNotEmpty()) }
    var page by remember { mutableIntStateOf(1) }
    var totalPages by remember { mutableIntStateOf(1) }
    var loading by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }
    var addedKeys by remember { mutableStateOf<Set<String>>(emptySet()) }
    var sourceMenuOpen by remember { mutableStateOf(false) }
    var sortMenuOpen by remember { mutableStateOf(false) }
    var filterMenuOpen by remember { mutableStateOf(false) }
    var showCustomPanel by remember { mutableStateOf(false) }
    var customUrl by remember { mutableStateOf("") }
    var customName by remember { mutableStateOf("") }

    val displayResults = remember(results, sortBy, minSeeders) {
        val filtered = if (minSeeders > 0) results.filter { it.seeders >= minSeeders } else results
        when (sortBy) {
            "size" -> filtered.sortedWith(compareByDescending<SearchResultUi> { it.sizeBytes }.thenByDescending { it.seeders })
            "name" -> filtered.sortedBy { it.name.lowercase() }
            else -> filtered.sortedWith(compareByDescending<SearchResultUi> { it.seeders }.thenByDescending { it.sizeBytes })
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

    fun runSearch(targetPage: Int = 1) {
        val clean = query.trim()
        if (clean.isEmpty() && !showCustomPanel) return
        dismissKeyboard()
        loading = true
        hasSearched = true
        errorMsg = null
        scope.launch {
            if (showCustomPanel && customUrl.isNotBlank()) {
                onSearchCustomUrl(customUrl.trim(), clean, customName.trim(), true)
                    .onSuccess { list ->
                        results = list
                        page = 1
                        totalPages = 1
                        showCustomPanel = false
                    }
                    .onFailure { errorMsg = it.message ?: "Unable to fetch feed." }
            } else {
                onExecuteSearch(clean, selectedSource, sortBy, minSeeders, targetPage)
                    .onSuccess { (list, _, totPg) ->
                        results = list
                        page = targetPage
                        totalPages = totPg.coerceAtLeast(1)
                    }
                    .onFailure { errorMsg = it.message ?: "Search unavailable." }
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
                    onSubmit = { runSearch(1) },
                    trailingPillContent = {
                        if (query.isNotBlank()) {
                            Box(
                                modifier = Modifier
                                    .size(28.dp)
                                    .clip(CircleShape)
                                    .background(palette.btnPrimaryBg)
                                    .clickable { runSearch(1) },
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
                    // Compact, clean filter & sort bar
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(horizontal = 16.dp, vertical = 10.dp),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Box {
                            CompactChip(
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
                                                    if (query.isNotBlank()) runSearch(1)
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
                                                    if (query.isNotBlank()) runSearch(1)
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

                        Box {
                            val sortLabel = when (sortBy) {
                                "size" -> "Size"
                                "name" -> "Name"
                                else -> "Seeders"
                            }
                            CompactChip(
                                label = sortLabel,
                                active = sortBy != "seeders",
                                icon = KyokoIconName.SortLines,
                                onClick = { sortMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = sortMenuOpen,
                                onDismissRequest = { sortMenuOpen = false },
                                items = listOf(
                                    KyokoMenuItem("seeders", "Seeders", selected = sortBy == "seeders") { sortBy = "seeders" },
                                    KyokoMenuItem("size", "Size", selected = sortBy == "size") { sortBy = "size" },
                                    KyokoMenuItem("name", "Name", selected = sortBy == "name") { sortBy = "name" },
                                ),
                            )
                        }

                        Box {
                            CompactChip(
                                label = if (minSeeders > 0) "${minSeeders}+" else "Seeds",
                                active = minSeeders > 0,
                                icon = KyokoIconName.Filter,
                                onClick = { filterMenuOpen = true },
                            )
                            KyokoPopoverMenu(
                                expanded = filterMenuOpen,
                                onDismissRequest = { filterMenuOpen = false },
                                headerContent = {
                                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                        Text("Minimum seeders", style = typo.caption, color = palette.inkMuted)
                                        M3ESegmentedControl(
                                            options = listOf("Any", "5+", "20+", "100+"),
                                            selectedIndex = seedSegIndex,
                                            onSelect = {
                                                seedSegIndex = it
                                                filterMenuOpen = false
                                            },
                                        )
                                    }
                                },
                                items = emptyList(),
                            )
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
                                Text("Searching…", style = typo.body, color = palette.inkMuted)
                            }
                        }

                        errorMsg != null -> {
                            Column(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(horizontal = 28.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.Center,
                            ) {
                                Text(
                                    text = errorMsg!!,
                                    style = typo.body,
                                    color = palette.inkSecondary,
                                    textAlign = TextAlign.Center,
                                )
                                Spacer(Modifier.height(14.dp))
                                M3EPillButton(
                                    text = "Retry",
                                    compact = true,
                                    enabled = query.isNotBlank(),
                                    onClick = { runSearch(1) },
                                )
                            }
                        }

                        displayResults.isEmpty() -> {
                            Column(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(horizontal = 28.dp),
                                horizontalAlignment = Alignment.CenterHorizontally,
                                verticalArrangement = Arrangement.Center,
                            ) {
                                Text(
                                    text = if (hasSearched) "No results found" else "Search torrents",
                                    style = typo.pageTitle,
                                    color = palette.inkPrimary,
                                )
                                Spacer(Modifier.height(6.dp))
                                Text(
                                    text = if (hasSearched) {
                                        "Try a shorter query, another source, or fewer filters."
                                    } else {
                                        "Results are filtered automatically for unsafe entries."
                                    },
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                    textAlign = TextAlign.Center,
                                )
                            }
                        }

                        else -> {
                            LazyColumn(
                                modifier = Modifier.fillMaxSize(),
                                contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 4.dp, bottom = 24.dp),
                                verticalArrangement = Arrangement.spacedBy(2.dp),
                            ) {
                                itemsIndexed(
                                    items = displayResults,
                                    key = { idx, item -> "${item.infoHash}_${item.magnet.hashCode()}_$idx" },
                                ) { _, item ->
                                    val itemKey = item.infoHash.ifBlank { item.magnet }
                                    val isAdded = itemKey in addedKeys
                                    Row(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .clip(RoundedCornerShape(14.dp))
                                            .clickable {
                                                if (!isAdded) {
                                                    addedKeys = addedKeys + itemKey
                                                    onAddResultMagnet(item)
                                                } else {
                                                    onCopyMagnet(item.magnet)
                                                }
                                            }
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
                                            val displaySource = when (item.source.lowercase()) {
                                                "archive" -> "Archive.org"
                                                "torrentscsv" -> "Torrents-CSV"
                                                "distrowatch" -> "Linux Distros"
                                                "knaben" -> "Knaben"
                                                "bitsearch" -> "BitSearch"
                                                "nyaa" -> "Nyaa"
                                                "eztv" -> "EZTV"
                                                else -> item.source
                                            }
                                            Text(
                                                text = displaySource,
                                                style = typo.caption,
                                                color = palette.inkMuted,
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis,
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
}

@Composable
private fun CompactChip(
    label: String,
    active: Boolean,
    icon: KyokoIconName,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Row(
        modifier = Modifier
            .clip(KyokoShapes.Pill)
            .background(if (active) palette.accentTint else palette.bgSurface)
            .clickable(onClick = onClick)
            .padding(horizontal = 12.dp, vertical = 7.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        Text(
            text = label,
            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
            color = if (active) palette.accent else palette.inkPrimary,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
        KyokoIcon(icon, size = 12.dp, tint = if (active) palette.accent else palette.inkSecondary)
    }
}
