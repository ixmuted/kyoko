package com.kyoko.app.ui.screens.workstation

import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3ECardGroup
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
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    var filterMode by remember { mutableStateOf("all") }
    var sortMode by remember { mutableStateOf("newest") }
    var filterMenuOpen by remember { mutableStateOf(false) }
    var sortMenuOpen by remember { mutableStateOf(false) }

    val filteredJobs = remember(snapshot.jobs, filterMode, sortMode) {
        val base = snapshot.jobs.filter { job ->
            val st = job.status.lowercase()
            when (filterMode) {
                "all" -> true
                "downloading" -> st == "downloading" || st == "resolving" || st == "checking"
                "seeding" -> st == "seeding" || st == "completed"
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

    Box(modifier = Modifier.fillMaxSize()) {
        if (snapshot.jobs.isEmpty()) {
            // Calm, authentic Claude Android empty home composition
            Column(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(horizontal = 28.dp)
                    .padding(bottom = 138.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
            ) {
                KyokoLogoMark(size = 38.dp)
                Spacer(Modifier.height(16.dp))
                Text(
                    text = "Ready for transfers",
                    style = typo.heroTitle,
                    color = palette.inkPrimary,
                    textAlign = TextAlign.Center,
                )
                Spacer(Modifier.height(14.dp))
                Row(
                    modifier = Modifier
                        .clip(KyokoShapes.Pill)
                        .background(palette.circleButton)
                        .clickable(onClick = onOpenSearchSheet)
                        .padding(horizontal = 16.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                ) {
                    Text(
                        text = "Engine ready • ${Formatters.formatBytes(snapshot.vmFree)} free",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    Text("•", style = typo.caption, color = palette.inkSubtle)
                    Text(
                        text = "Search",
                        style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                        color = palette.inkPrimary,
                    )
                }
            }
        } else {
            LazyColumn(
                state = listState,
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 148.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                item(key = "hero") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .alpha(1f - (heroProgress * 0.85f).coerceIn(0f, 0.85f)),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("Workstation", style = typo.heroTitle, color = palette.inkPrimary)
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
                    WorkstationStatsGrid(snapshot = snapshot)
                }

                item(key = "list_header") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(top = 4.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(
                            text = "Transfers (${filteredJobs.size})",
                            style = typo.sectionTitle,
                            color = palette.inkPrimary,
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            Box {
                                val filterLabel = when (filterMode) {
                                    "all" -> "All"
                                    else -> filterMode.replaceFirstChar { it.uppercase() }
                                }
                                SmallFilterPill(
                                    text = filterLabel,
                                    icon = KyokoIconName.Filter,
                                    active = filterMode != "all",
                                    onClick = { filterMenuOpen = true },
                                )
                                val cats = snapshot.settings.categories.filter { it.isNotBlank() }
                                KyokoPopoverMenu(
                                    expanded = filterMenuOpen,
                                    onDismissRequest = { filterMenuOpen = false },
                                    items = buildList {
                                        add(KyokoMenuItem("all", "All transfers", selected = filterMode == "all") { filterMode = "all" })
                                        add(KyokoMenuItem("downloading", "Downloading", selected = filterMode == "downloading") { filterMode = "downloading" })
                                        add(KyokoMenuItem("seeding", "Seeding / Complete", selected = filterMode == "seeding") { filterMode = "seeding" })
                                        add(KyokoMenuItem("paused", "Paused / Queued", selected = filterMode == "paused") { filterMode = "paused" })
                                        add(KyokoMenuItem("error", "Errors", selected = filterMode == "error") { filterMode = "error" })
                                        cats.forEachIndexed { i, cat ->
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
                                    text = sortMode.replaceFirstChar { it.uppercase() },
                                    icon = KyokoIconName.SortLines,
                                    active = sortMode != "newest",
                                    onClick = { sortMenuOpen = true },
                                )
                                KyokoPopoverMenu(
                                    expanded = sortMenuOpen,
                                    onDismissRequest = { sortMenuOpen = false },
                                    items = listOf(
                                        KyokoMenuItem("newest", "Newest first", selected = sortMode == "newest") { sortMode = "newest" },
                                        KyokoMenuItem("speed", "Fastest first", selected = sortMode == "speed") { sortMode = "speed" },
                                        KyokoMenuItem("progress", "Most progress", selected = sortMode == "progress") { sortMode = "progress" },
                                        KyokoMenuItem("name", "Name A–Z", selected = sortMode == "name") { sortMode = "name" },
                                        KyokoMenuItem("size", "Largest size", selected = sortMode == "size") { sortMode = "size" },
                                    ),
                                )
                            }
                        }
                    }
                }

                itemsIndexed(
                    items = filteredJobs,
                    key = { _, job -> job.id },
                ) { idx, job ->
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

        // Anchored Claude-style Composer Bar pinned cleanly above BottomDock
        if (!selectionMode) {
            Row(
                modifier = Modifier
                    .align(Alignment.BottomCenter)
                    .navigationBarsPadding()
                    .padding(start = 14.dp, end = 14.dp, bottom = 70.dp)
                    .fillMaxWidth()
                    .clip(KyokoShapes.Pill)
                    .background(palette.bgSurface)
                    .border(1.dp, palette.borderHairline, KyokoShapes.Pill)
                    .clickable(onClick = onOpenAddModal)
                    .padding(horizontal = 8.dp, vertical = 7.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(palette.circleButton)
                        .clickable(onClick = onOpenAddModal),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(KyokoIconName.Plus, size = 18.dp, tint = palette.inkPrimary, contentDescription = "Add magnet")
                }

                Text(
                    text = "Add magnet or search torrents...",
                    style = typo.body,
                    color = palette.inkMuted,
                    modifier = Modifier.weight(1f),
                )

                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .clickable(onClick = onOpenTorrentPicker),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(KyokoIconName.FolderOpen, size = 17.dp, tint = palette.inkSecondary, contentDescription = "Open .torrent")
                }

                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(palette.btnPrimaryBg)
                        .clickable(onClick = onOpenSearchSheet),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(KyokoIconName.Search, size = 17.dp, tint = palette.btnPrimaryInk, contentDescription = "Search torrents")
                }
            }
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
            .padding(horizontal = 11.dp, vertical = 6.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        KyokoIcon(icon, size = 13.dp, tint = if (active) palette.accent else palette.inkSecondary)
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
