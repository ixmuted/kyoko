package com.kyoko.app.ui.sheets

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandHorizontally
import androidx.compose.animation.expandVertically
import androidx.compose.animation.shrinkHorizontally
import androidx.compose.animation.shrinkVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.engine.FileUi
import com.kyoko.app.engine.JobDetailsUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.engine.SecurityScanUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.files.KebabButton
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.screens.workstation.StatusPill
import com.kyoko.app.util.Formatters
import androidx.activity.compose.BackHandler
import androidx.compose.ui.platform.LocalContext
import com.kyoko.app.util.MediaExportHelper
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

enum class InspectorPage {
    MENU,
    OVERVIEW,
    FILES,
    PEERS,
    ACTIONS,
}

@Composable
fun InspectorSheet(
    visible: Boolean,
    job: JobUi?,
    onDismiss: () -> Unit,
    onLoadDetails: suspend (String) -> JobDetailsUi,
    onLoadEngineStats: suspend () -> EngineStatsUi,
    onScanSecurity: suspend (String) -> SecurityScanUi,
    onTogglePause: (JobUi) -> Unit,
    onRemove: (jobId: String, deleteFiles: Boolean) -> Unit,
    onMoveQueue: (jobId: String, direction: String) -> Unit,
    onForceStart: (jobId: String) -> Unit,
    onRecheck: (jobId: String) -> Unit,
    onForceReannounce: (jobId: String) -> Unit,
    onToggleSuperSeeding: (jobId: String) -> Unit,
    onSelectFiles: (jobId: String, indices: List<Int>) -> Unit,
    onZipAndExport: (paths: List<String>, archiveName: String) -> Unit,
    onAddTrackers: (jobId: String, raw: String) -> Unit,
    onShowQr: (title: String, magnet: String) -> Unit,
    onNotifyToast: (String) -> Unit,
    offline: Boolean = false,
    queueIndex: Int = -1,
    queueSize: Int = 0,
    onRequestRemove: (() -> Unit)? = null,
    fileActionsRevision: Int = 0,
    fileMenu: ((FileUi, List<FileUi>) -> List<KyokoMenuItem>)? = null,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val density = LocalDensity.current
    val screenHeightPx = with(density) { LocalConfiguration.current.screenHeightDp.dp.toPx() }.coerceAtLeast(1f)
    val chromePx = with(density) { 84.dp.toPx() }

    val scanStates by ScanStore.states.collectAsState()
    val scanState = job?.let { scanStates[it.id] } ?: JobScanState.Idle
    val scanning = scanState is JobScanState.Running
    val scanResult = (scanState as? JobScanState.Done)?.result

    var currentPage by remember(job?.id, visible) { mutableStateOf(InspectorPage.MENU) }
    var details by remember(job?.id) { mutableStateOf<JobDetailsUi?>(null) }
    var engineStats by remember(visible) { mutableStateOf<EngineStatsUi?>(null) }
    var analysisExpanded by remember(job?.id) { mutableStateOf(false) }
    var recheckPending by remember(job?.id) { mutableStateOf(false) }
    var selectedIndices by remember(job?.id) { mutableStateOf<Set<Int>>(emptySet()) }
    var trackerDraft by remember(job?.id) { mutableStateOf("") }
    var showRemoveConfirm by remember { mutableStateOf(false) }

    var headerHeightPx by remember { mutableIntStateOf(0) }
    var menuContentPx by remember(job?.id, offline) { mutableIntStateOf(0) }
    var overviewContentPx by remember(job?.id) { mutableIntStateOf(0) }
    var actionsContentPx by remember(job?.id) { mutableIntStateOf(0) }

    BackHandler(enabled = visible && currentPage != InspectorPage.MENU) {
        currentPage = InspectorPage.MENU
    }

    LaunchedEffect(visible, job?.id, fileActionsRevision) {
        if (visible && job != null) {
            val loaded = onLoadDetails(job.id)
            details = loaded
            selectedIndices = loaded.files.filter { it.selected }.map { it.index }.toSet()
            engineStats = onLoadEngineStats()
        }
    }

    val desiredSheetHeightPx = when (currentPage) {
        InspectorPage.MENU -> {
            if (menuContentPx > 0) headerHeightPx + menuContentPx + chromePx
            else screenHeightPx * (if (offline) 0.48f else 0.74f)
        }
        InspectorPage.OVERVIEW -> {
            if (overviewContentPx > 0) headerHeightPx + overviewContentPx + chromePx
            else screenHeightPx * 0.78f
        }
        InspectorPage.ACTIONS -> {
            if (actionsContentPx > 0) headerHeightPx + actionsContentPx + chromePx
            else screenHeightPx * 0.84f
        }
        InspectorPage.FILES -> {
            val count = details?.files?.size ?: (job?.fileCount ?: 1)
            val estRowsPx = with(density) { (92 + (count.coerceIn(1, 10) * 68) + 40).dp.toPx() }
            (headerHeightPx + estRowsPx + chromePx).coerceAtMost(screenHeightPx * 0.90f)
        }
        InspectorPage.PEERS -> {
            val totalRows = (details?.trackers?.size ?: 0) + (details?.peers?.size ?: 0)
            val estRowsPx = with(density) { (180 + (totalRows.coerceIn(1, 8) * 58) + 40).dp.toPx() }
            (headerHeightPx + estRowsPx + chromePx).coerceAtMost(screenHeightPx * 0.88f)
        }
    }

    KyokoSnapBottomSheet(
        visible = visible && job != null,
        initialDetent = SheetSnapDetent.LARGE,
        minDetent = SheetSnapDetent.HALF,
        maxDetent = SheetSnapDetent.FULL,
        targetHeightPx = desiredSheetHeightPx,
        onDismiss = onDismiss,
    ) { _, _ ->
        val j = job ?: return@KyokoSnapBottomSheet
        val det = details
        val isPaused = j.status.lowercase() == "paused"

        Column(modifier = Modifier.fillMaxSize()) {
            // Sheet Header (Back when drilled in, Share/Pause/Close)
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .onSizeChanged { headerHeightPx = it.height }
                    .padding(horizontal = 16.dp, vertical = 4.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                if (currentPage != InspectorPage.MENU) {
                    Box(
                        modifier = Modifier
                            .size(40.dp)
                            .clip(KyokoShapes.Pill)
                            .background(palette.circleButton)
                            .clickable {
                                currentPage = InspectorPage.MENU
                            },
                        contentAlignment = Alignment.Center,
                    ) {
                        KyokoIcon(KyokoIconName.ArrowLeft, size = 18.dp, tint = palette.inkPrimary)
                    }
                }
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    val pageTitle = when (currentPage) {
                        InspectorPage.MENU -> "Transfer Inspector"
                        InspectorPage.OVERVIEW -> "Overview"
                        InspectorPage.FILES -> "Files & Archive"
                        InspectorPage.PEERS -> "Peers & Trackers"
                        InspectorPage.ACTIONS -> "Actions & Safety"
                    }
                    Text(pageTitle, style = typo.sheetTitle, color = palette.inkPrimary)
                    Text(
                        text = j.name.ifBlank { j.infoHash },
                        style = typo.caption,
                        color = palette.inkMuted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
                StatusPill(status = j.status)
            }

            // Drill-down animated pages
            AnimatedContent(
                targetState = currentPage,
                transitionSpec = {
                    val forward = targetState != InspectorPage.MENU
                    val slideSpec = androidx.compose.animation.core.tween<androidx.compose.ui.unit.IntOffset>(durationMillis = 190)
                    val inSlide = slideInHorizontally(slideSpec) { if (forward) it / 4 else -it / 4 }
                    val outSlide = slideOutHorizontally(slideSpec) { if (forward) -it / 4 else it / 4 }
                    (fadeIn(KyokoMotion.fastFadeTween()) + inSlide) togetherWith
                        (fadeOut(KyokoMotion.fastFadeTween()) + outSlide)
                },
                label = "inspectorDrill",
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f),
            ) { page ->
                when (page) {
                    InspectorPage.MENU -> {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .verticalScroll(rememberScrollState()),
                        ) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .onSizeChanged { menuContentPx = it.height }
                                    .padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 16.dp),
                                verticalArrangement = Arrangement.spacedBy(12.dp),
                            ) {
                                M3ECardGroup {
                                    M3EActionTile(
                                        title = "Overview",
                                        subtitle = "${Formatters.formatPercent(j.pct / 100.0)} • ${Formatters.formatBytes(j.doneBytes)} / ${Formatters.formatBytes(j.totalBytes)}",
                                        icon = KyokoIconName.Info,
                                        index = 0,
                                        count = if (offline) 2 else 4,
                                        onClick = {
                                            currentPage = InspectorPage.OVERVIEW
                                        },
                                    )
                                    M3EActionTile(
                                        title = "Files",
                                        subtitle = "${det?.files?.size ?: j.fileCount} item(s) • Open, save or zip",
                                        icon = KyokoIconName.Files,
                                        index = 1,
                                        count = if (offline) 2 else 4,
                                        onClick = {
                                            currentPage = InspectorPage.FILES
                                        },
                                    )
                                    if (!offline) {
                                    M3EActionTile(
                                        title = "Peers & Trackers",
                                        subtitle = "${det?.peers?.size ?: j.peers} peers • ${det?.trackers?.size ?: 0} trackers",
                                        icon = KyokoIconName.Network,
                                        index = 2,
                                        count = 4,
                                        onClick = {
                                            currentPage = InspectorPage.PEERS
                                        },
                                    )
                                    M3EActionTile(
                                        title = "Actions & Safety",
                                        subtitle = "Queue, force reannounce, security check",
                                        icon = KyokoIconName.ShieldCheck,
                                        index = 3,
                                        count = 4,
                                        onClick = {
                                            currentPage = InspectorPage.ACTIONS
                                        },
                                    )
                                    }
                                }

                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    if (!offline) {
                                        val isSeedingNow = j.status.equals("seeding", ignoreCase = true)
                                        M3EPillButton(
                                            text = when {
                                                isPaused -> "Resume"
                                                isSeedingNow -> "Stop seeding"
                                                else -> "Pause"
                                            },
                                            icon = if (isPaused) KyokoIconName.Play else KyokoIconName.Pause,
                                            primary = true,
                                            onClick = { onTogglePause(j) },
                                            modifier = Modifier.weight(1f),
                                        )
                                    }
                                    M3EPillButton(
                                        text = "Share QR",
                                        icon = KyokoIconName.QrCode,
                                        onClick = { onShowQr(j.name, det?.magnet ?: j.magnet) },
                                        modifier = Modifier.weight(1f),
                                    )
                                }

                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    M3EPillButton(
                                        text = "Copy magnet",
                                        icon = KyokoIconName.Copy,
                                        onClick = {
                                            MediaExportHelper.copyToClipboard(context, "Magnet URI", det?.magnet ?: j.magnet)
                                            onNotifyToast("Magnet URI copied")
                                        },
                                        modifier = Modifier.weight(1f),
                                    )
                                    M3EPillButton(
                                        text = "Remove",
                                        icon = KyokoIconName.Trash,
                                        danger = true,
                                        onClick = { if (onRequestRemove != null) onRequestRemove() else showRemoveConfirm = true },
                                        modifier = Modifier.weight(1f),
                                    )
                                }
                            }
                        }
                    }

                    InspectorPage.OVERVIEW -> {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .verticalScroll(rememberScrollState()),
                        ) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .onSizeChanged { overviewContentPx = it.height }
                                    .padding(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 24.dp),
                                verticalArrangement = Arrangement.spacedBy(8.dp),
                            ) {
                                M3ECardGroup {
                                    InfoPairRow("Status", Formatters.stateBadgeLabel(j.status), 0, 7)
                                    InfoPairRow("Downloaded", "${Formatters.formatBytes(j.doneBytes)} / ${Formatters.formatBytes(j.totalBytes)}", 1, 7)
                                    InfoPairRow("Download speed", Formatters.formatSpeed(j.dlSpeed.toDouble()), 2, 7)
                                    InfoPairRow("Upload speed", Formatters.formatSpeed(j.ulSpeed.toDouble()), 3, 7)
                                    InfoPairRow("Share ratio", Formatters.formatRatio(j.ratio), 4, 7)
                                    InfoPairRow("Pieces", "${det?.havePieces ?: 0} / ${det?.numPieces ?: 0} (${Formatters.formatBytes(det?.pieceLength ?: 0)})", 5, 7)
                                    InfoPairRow("Added", Formatters.formatDateTime(j.createdAt), 6, 7)
                                }
                                Spacer(Modifier.height(6.dp))
                                M3ESectionLabel("Metadata & Storage")
                                M3ECardGroup {
                                    M3ESegmentedItem(index = 0, count = 2, onClick = {
                                        MediaExportHelper.copyToClipboard(context, "InfoHash", j.infoHash)
                                        onNotifyToast("InfoHash copied")
                                    }) {
                                        Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                                        Text(j.infoHash, style = typo.monoCode, color = palette.inkPrimary)
                                    }
                                    M3ESegmentedItem(index = 1, count = 2) {
                                        Text("Output directory", style = typo.caption, color = palette.inkMuted)
                                        Text(j.jobDir.ifBlank { "—" }, style = typo.monoCode, color = palette.inkSecondary)
                                    }
                                }
                            }
                        }
                    }

                    InspectorPage.FILES -> {
                        val files = det?.files ?: emptyList()
                        if (det != null && files.isEmpty()) {
                            Box(
                                modifier = Modifier
                                    .fillMaxSize()
                                    .padding(horizontal = 28.dp, vertical = 32.dp),
                                contentAlignment = Alignment.Center,
                            ) {
                                Column(
                                    horizontalAlignment = Alignment.CenterHorizontally,
                                    verticalArrangement = Arrangement.spacedBy(8.dp),
                                ) {
                                    KyokoIcon(KyokoIconName.Files, size = 28.dp, tint = palette.inkMuted)
                                    Text(
                                        text = "No files available",
                                        style = typo.cardTitle,
                                        color = palette.inkPrimary,
                                        textAlign = TextAlign.Center,
                                    )
                                    Text(
                                        text = "These files may have been moved or deleted from storage.",
                                        style = typo.caption,
                                        color = palette.inkMuted,
                                        textAlign = TextAlign.Center,
                                    )
                                }
                            }
                        } else {
                        Column(modifier = Modifier.fillMaxSize()) {
                            if (files.isNotEmpty()) {
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .padding(horizontal = 16.dp, vertical = 8.dp),
                                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                ) {
                                    M3EPillButton(
                                        text = if (selectedIndices.size == files.size) "Unselect" else "Select all",
                                        compact = true,
                                        onClick = {
                                            selectedIndices = if (selectedIndices.size == files.size) emptySet() else files.map { it.index }.toSet()
                                        },
                                        modifier = Modifier.weight(1f),
                                    )
                                    if (!offline) {
                                        M3EPillButton(
                                            text = "Apply (${selectedIndices.size})",
                                            compact = true,
                                            primary = true,
                                            enabled = selectedIndices.isNotEmpty(),
                                            onClick = { onSelectFiles(j.id, selectedIndices.sorted()) },
                                            modifier = Modifier.weight(1f),
                                        )
                                    }
                                    var readyFiles by remember(files, fileActionsRevision) { mutableStateOf<List<FileUi>>(emptyList()) }
                                    LaunchedEffect(files, fileActionsRevision) {
                                        readyFiles = withContext(Dispatchers.IO) {
                                            files.filter { it.full.isNotBlank() && it.pct >= 100.0 && java.io.File(it.full).isFile }
                                        }
                                    }
                                    M3EPillButton(
                                        text = "Zip & Save",
                                        compact = true,
                                        enabled = readyFiles.isNotEmpty(),
                                        onClick = {
                                            val chosen = readyFiles.filter { it.index in selectedIndices }.map { it.full }
                                                .ifEmpty { readyFiles.map { it.full } }
                                            onZipAndExport(chosen, j.name)
                                        },
                                        modifier = Modifier.weight(1f),
                                    )
                                }
                            }

                            LazyColumn(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .weight(1f),
                                contentPadding = PaddingValues(16.dp),
                                verticalArrangement = Arrangement.spacedBy(KyokoShapes.CardGroupGap),
                            ) {
                                itemsIndexed(files, key = { _, f -> f.index }) { idx, f ->
                                    val checked = f.index in selectedIndices
                                    M3ESegmentedItem(
                                        index = idx,
                                        count = files.size,
                                        selected = checked,
                                        onClick = {
                                            selectedIndices = if (checked) selectedIndices - f.index else selectedIndices + f.index
                                        },
                                    ) {
                                        Row(
                                            modifier = Modifier.fillMaxWidth(),
                                            verticalAlignment = Alignment.CenterVertically,
                                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                                        ) {
                                            Box(
                                                modifier = Modifier
                                                    .size(20.dp)
                                                    .clip(RoundedCornerShape(6.dp))
                                                    .background(if (checked) palette.accent else palette.bgSurface2)
                                                    .border(
                                                        1.5.dp,
                                                        if (checked) palette.accent else palette.borderStrong,
                                                        RoundedCornerShape(6.dp),
                                                    ),
                                                contentAlignment = Alignment.Center,
                                            ) {
                                                if (checked) {
                                                    KyokoIcon(KyokoIconName.Check, size = 12.dp, tint = palette.btnPrimaryInk)
                                                }
                                            }
                                            Column(modifier = Modifier.weight(1f)) {
                                                Text(
                                                    text = f.rel,
                                                    style = typo.bodyMedium,
                                                    color = palette.inkPrimary,
                                                    maxLines = 3,
                                                    overflow = TextOverflow.Ellipsis,
                                                )
                                                Text(
                                                    text = "${Formatters.formatPercent(f.pct / 100.0)} • ${Formatters.formatBytes(f.size)}",
                                                    style = typo.monoMetric,
                                                    color = palette.inkMuted,
                                                )
                                            }
                                            if (fileMenu != null) {
                                                KebabButton(items = { fileMenu(f, files) })
                                            }
                                        }
                                    }
                                }
                            }
                        }
                        }
                    }

                    InspectorPage.PEERS -> {
                        val peers = det?.peers ?: emptyList()
                        val trackers = det?.trackers ?: emptyList()
                        LazyColumn(
                            modifier = Modifier.fillMaxSize(),
                            contentPadding = PaddingValues(16.dp),
                            verticalArrangement = Arrangement.spacedBy(12.dp),
                        ) {
                            item {
                                M3ESectionLabel("Trackers (${trackers.size})")
                                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                                        M3ETextField(
                                            value = trackerDraft,
                                            onValueChange = { trackerDraft = it },
                                            placeholder = "udp://tracker.opentrackr.org:1337/announce",
                                            modifier = Modifier.weight(1f),
                                        )
                                        M3EPillButton(
                                            text = "Add",
                                            primary = true,
                                            compact = true,
                                            enabled = trackerDraft.isNotBlank(),
                                            onClick = {
                                                onAddTrackers(j.id, trackerDraft)
                                                trackerDraft = ""
                                                scope.launch { details = onLoadDetails(j.id) }
                                            },
                                        )
                                    }
                                    M3ECardGroup {
                                        trackers.forEachIndexed { idx, tr ->
                                            M3ESegmentedItem(index = idx, count = trackers.size) {
                                                Text(tr, style = typo.monoCode, color = palette.inkSecondary, maxLines = 1, overflow = TextOverflow.Ellipsis)
                                            }
                                        }
                                    }
                                }
                            }

                            item {
                                M3ESectionLabel("Connected Peers (${peers.size})")
                            }
                            if (peers.isEmpty()) {
                                item {
                                    Text("No live peers reported right now.", style = typo.body, color = palette.inkMuted)
                                }
                            } else {
                                itemsIndexed(peers, key = { i, p -> "${p.ip}_$i" }) { idx, p ->
                                    M3ESegmentedItem(index = idx, count = peers.size) {
                                        Row(
                                            modifier = Modifier.fillMaxWidth(),
                                            horizontalArrangement = Arrangement.SpaceBetween,
                                            verticalAlignment = Alignment.CenterVertically,
                                        ) {
                                            Column(modifier = Modifier.weight(1f)) {
                                                Text(p.ip, style = typo.monoMetric, color = palette.inkPrimary)
                                                Text("${p.client} • ${p.connKind} • ${p.state}", style = typo.caption, color = palette.inkMuted)
                                            }
                                            Column(horizontalAlignment = Alignment.End) {
                                                Text("↓ ${Formatters.formatBytes(p.fetchedBytes)}", style = typo.monoMetric, color = palette.accent)
                                                Text("↑ ${Formatters.formatBytes(p.uploadedBytes)}", style = typo.monoMetric, color = palette.statusOk)
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }

                    InspectorPage.ACTIONS -> {
                        Column(
                            modifier = Modifier
                                .fillMaxSize()
                                .verticalScroll(rememberScrollState()),
                        ) {
                            Column(
                                modifier = Modifier
                                    .fillMaxWidth()
                                    .onSizeChanged { actionsContentPx = it.height }
                                    .padding(16.dp),
                                verticalArrangement = Arrangement.spacedBy(12.dp),
                            ) {
                                M3ESectionLabel("Engine & Swarm Controls")
                                M3ECardGroup {
                                    val refreshInspector: () -> Unit = {
                                        scope.launch {
                                            details = onLoadDetails(j.id)
                                            engineStats = onLoadEngineStats()
                                        }
                                    }
                                    val stLow = j.status.lowercase()
                                    val noteLow = j.note.lowercase()
                                    val isFinished = offline || stLow in setOf("complete", "completed", "uploaded", "removed")
                                    val isSeeding = !offline && stLow == "seeding"
                                    val isSeedJob = j.id.startsWith("seed:")
                                    val engineChecking = stLow in setOf("checking", "verifying", "resolving") ||
                                        noteLow.startsWith("verifying") ||
                                        noteLow.startsWith("rechecking")
                                    val isChecking = recheckPending || engineChecking
                                    val canReannounce = !offline && !isChecking && (isSeeding || stLow in setOf("downloading", "active", "metadata"))
                                    val canForceStart = !offline && !isFinished && !isSeeding && !isChecking && !isSeedJob
                                    val canRecheck = !offline && !isChecking
                                    val canMoveUp = !offline && !isFinished && !isSeeding && !isChecking && !isSeedJob && queueIndex > 0
                                    val canMoveDown = !offline && !isFinished && !isSeeding && !isChecking && !isSeedJob && queueIndex >= 0 && queueIndex < queueSize - 1
                                    M3EActionTile(
                                        title = "Force reannounce",
                                        subtitle = if (canReannounce) "Broadcast immediate announce to active trackers & DHT" else "Available while downloading or seeding",
                                        icon = KyokoIconName.ForceRestart,
                                        index = 0,
                                        count = 5,
                                        enabled = canReannounce,
                                        onClick = { onForceReannounce(j.id); refreshInspector() },
                                    )
                                    M3EActionTile(
                                        title = "Force start",
                                        subtitle = when {
                                            isChecking -> "Unavailable while verifying piece hashes"
                                            canForceStart -> "Bypass parallel queue limit and activate immediately"
                                            else -> "Available for active or queued downloads"
                                        },
                                        icon = KyokoIconName.ForceStart,
                                        index = 1,
                                        count = 5,
                                        enabled = canForceStart,
                                        onClick = { onForceStart(j.id); refreshInspector() },
                                    )
                                    M3EActionTile(
                                        title = if (isChecking) "Rechecking piece hashes…" else "Recheck piece hashes",
                                        subtitle = when {
                                            isChecking -> "Verifying files on disk against piece hashes"
                                            canRecheck -> "Verify downloaded files against SHA-1/v2 piece hashes"
                                            else -> "Available for active transfers only"
                                        },
                                        icon = KyokoIconName.Shield,
                                        index = 2,
                                        count = 5,
                                        enabled = canRecheck,
                                        onClick = {
                                            recheckPending = true
                                            onRecheck(j.id)
                                            scope.launch {
                                                kotlinx.coroutines.delay(1800L)
                                                recheckPending = false
                                                refreshInspector()
                                            }
                                        },
                                    )
                                    M3EActionTile(
                                        title = "Move higher in queue",
                                        subtitle = if (canMoveUp) "Prioritize above preceding queued transfers" else "Already at top or not in queue",
                                        icon = KyokoIconName.ArrowUp,
                                        index = 3,
                                        count = 5,
                                        enabled = canMoveUp,
                                        onClick = { onMoveQueue(j.id, "up"); refreshInspector() },
                                    )
                                    M3EActionTile(
                                        title = "Move lower in queue",
                                        subtitle = if (canMoveDown) "Deprioritize below other queued transfers" else "Already at bottom or not in queue",
                                        icon = KyokoIconName.ArrowDown,
                                        index = 4,
                                        count = 5,
                                        enabled = canMoveDown,
                                        onClick = { onMoveQueue(j.id, "down"); refreshInspector() },
                                    )
                                }

                                engineStats?.let { st ->
                                    M3ESectionLabel("Engine & Network Diagnostics")
                                    M3ECardGroup {
                                        InfoPairRow("Engine", st.engine, 0, 5)
                                        InfoPairRow("DHT nodes", "${st.dhtNodes} v4 • ${st.dhtNodesV6} v6", 1, 5)
                                        InfoPairRow("Inbound", if (st.hasIncomingConnections) "Connected" else "Waiting…", 2, 5)
                                        InfoPairRow("Port map", "UPnP ${if (st.upnpEnabled) "On" else "Off"} • NAT-PMP ${if (st.natpmpEnabled) "On" else "Off"}", 3, 5)
                                        InfoPairRow("Port", "${st.listenPort}", 4, 5)
                                    }
                                }

                                M3ESectionLabel("Payload Malware & Integrity Guard")
                                M3ECardGroup {
                                    val canScan = !offline
                                    M3EActionTile(
                                        title = if (scanning) "Scanning in background…" else "Run Security Check",
                                        subtitle = scanResult?.let {
                                            if (!it.ok) it.error ?: "Security check failed"
                                            else "Score ${it.riskScore}/100 • ${it.filesScanned} file(s) scanned"
                                        } ?: "Deep offline scan (up to 10,000 files, zero uploads)",
                                        icon = KyokoIconName.ShieldAlert,
                                        index = 0,
                                        count = 1,
                                        enabled = canScan && !scanning,
                                        onClick = {
                                            analysisExpanded = false
                                            ScanStore.startScan(j.id, onScanSecurity)
                                        },
                                    )
                                }
                                AnimatedVisibility(
                                    visible = scanning,
                                    enter = fadeIn(tween(200)) + expandVertically(),
                                    exit = fadeOut(tween(180)) + shrinkVertically(),
                                ) {
                                    val pulse = rememberInfiniteTransition(label = "scanPulse")
                                    val dotAlpha by pulse.animateFloat(
                                        initialValue = 0.35f,
                                        targetValue = 1f,
                                        animationSpec = infiniteRepeatable(tween(700), RepeatMode.Reverse),
                                        label = "dotAlpha",
                                    )
                                    Row(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .clip(RoundedCornerShape(18.dp))
                                            .background(palette.bgSurface)
                                            .border(1.dp, palette.borderSubtle, RoundedCornerShape(18.dp))
                                            .padding(14.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                                    ) {
                                        Box(
                                            modifier = Modifier
                                                .size(10.dp)
                                                .alpha(dotAlpha)
                                                .clip(CircleShape)
                                                .background(palette.accent),
                                        )
                                        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                            Text("Scanning files offline…", style = typo.cardTitle, color = palette.inkPrimary)
                                            Text(
                                                "You can close this sheet and come back anytime.",
                                                style = typo.caption,
                                                color = palette.inkMuted,
                                            )
                                        }
                                    }
                                }
                                scanResult?.let { scan ->
                                    SecurityScanResultCard(
                                        scan = scan,
                                        expanded = analysisExpanded,
                                        onToggleExpanded = { analysisExpanded = !analysisExpanded },
                                        onCopyHash = { label, value ->
                                            MediaExportHelper.copyToClipboard(context, label, value)
                                            onNotifyToast("$label copied")
                                        },
                                    )
                                }

                                M3EPillButton(
                                    text = "Remove transfer",
                                    icon = KyokoIconName.Trash,
                                    danger = true,
                                    onClick = { if (onRequestRemove != null) onRequestRemove() else showRemoveConfirm = true },
                                    modifier = Modifier.fillMaxWidth(),
                                )
                            }
                        }
                    }
                }
            }
        }
    }

    if (showRemoveConfirm && job != null) {
        KyokoConfirmDialog(
            title = "Remove Transfer",
            body = "Remove \"${Formatters.truncateName(job.name)}\" from your workstation queue?",
            confirmLabel = "Remove",
            danger = true,
            checkboxLabel = "Also delete downloaded files from storage",
            onDismiss = { showRemoveConfirm = false },
            onConfirm = { deleteFiles ->
                showRemoveConfirm = false
                onRemove(job.id, deleteFiles)
                onDismiss()
            },
        )
    }
}

@Composable
private fun InfoPairRow(
    label: String,
    value: String,
    index: Int,
    count: Int,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    M3ESegmentedItem(index = index, count = count, contentPadding = 12.dp) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = label,
                style = typo.caption,
                color = palette.inkMuted,
                maxLines = 1,
            )
            Text(
                text = value,
                style = typo.monoMetric.copy(fontWeight = FontWeight.Medium),
                color = palette.inkPrimary,
                textAlign = TextAlign.End,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
        }
    }
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
private fun SecurityScanResultCard(
    scan: SecurityScanUi,
    expanded: Boolean,
    onToggleExpanded: () -> Unit,
    onCopyHash: (label: String, value: String) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    val riskLow = scan.risk.lowercase()
    val badgeBg = when {
        !scan.ok || riskLow == "high" -> palette.statusDangerSoft
        riskLow == "medium" || riskLow == "low" -> palette.statusWarnSoft
        else -> palette.statusOkSoft
    }
    val accentColor = when {
        !scan.ok || riskLow == "high" -> palette.statusDanger
        riskLow == "medium" || riskLow == "low" -> palette.statusWarn
        else -> palette.statusOk
    }
    val badgeLabel = when {
        !scan.ok -> "Scan failed"
        riskLow == "high" -> "High risk"
        riskLow == "medium" -> "Caution"
        riskLow == "low" -> "Minor notes"
        else -> "Clean"
    }
    val levelLabel = when (scan.protectionLevel.lowercase()) {
        "off" -> "Off"
        "strict" -> "Strict"
        else -> "Normal"
    }
    val score = scan.riskScore.coerceIn(0, 100)
    val animatedFill by animateFloatAsState(
        targetValue = score / 100f,
        animationSpec = tween(durationMillis = 480),
        label = "riskMeterFill",
    )
    val chevAngle by animateFloatAsState(
        targetValue = if (expanded) 180f else 0f,
        animationSpec = tween(durationMillis = 220),
        label = "analysisChev",
    )
    val durText = if (scan.durationMs >= 1000L) {
        String.format(java.util.Locale.US, "%.1fs", scan.durationMs / 1000.0)
    } else if (scan.durationMs > 0L) {
        "${scan.durationMs}ms"
    } else {
        ""
    }
    val totalFindings = if (scan.totalFindings > 0) scan.totalFindings else scan.findings.size
    val enginesText = if (scan.enginesUsed.isNotEmpty()) scan.enginesUsed.joinToString(", ") else "Offline analyzer"
    val summaryText = when {
        !scan.ok -> scan.error ?: "Could not complete security scan."
        scan.summary.isNotBlank() -> scan.summary
        scan.safe -> "No threats found across ${scan.filesScanned} file(s)."
        else -> "$totalFindings item(s) need review across ${scan.filesScanned} file(s)."
    }

    Column(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(18.dp))
            .background(palette.bgSurface)
            .border(1.dp, accentColor.copy(alpha = 0.35f), RoundedCornerShape(18.dp))
            .padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Box(
                modifier = Modifier
                    .clip(KyokoShapes.Pill)
                    .background(badgeBg)
                    .padding(horizontal = 10.dp, vertical = 4.dp),
            ) {
                Text(badgeLabel, style = typo.caption.copy(fontWeight = FontWeight.SemiBold), color = accentColor)
            }
            if (scan.ok) {
                Text(
                    "Score $score/100 • $levelLabel",
                    style = typo.monoMetric,
                    color = palette.inkMuted,
                )
            }
        }
        Text(summaryText, style = typo.body, color = palette.inkPrimary)
        if (scan.ok) {
            Text(
                listOfNotNull(
                    "${scan.filesScanned} file(s)",
                    enginesText,
                    durText.ifBlank { null },
                ).joinToString(" • "),
                style = typo.caption,
                color = palette.inkMuted,
            )

            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(12.dp))
                    .background(palette.bgSurface1)
                    .border(1.dp, palette.borderSubtle, RoundedCornerShape(12.dp))
                    .clickable(onClick = onToggleExpanded)
                    .padding(horizontal = 12.dp, vertical = 10.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    "View analysis ($totalFindings)",
                    style = typo.bodyMedium,
                    color = palette.inkPrimary,
                )
                KyokoIcon(
                    KyokoIconName.ChevronDown,
                    size = 16.dp,
                    tint = palette.inkSecondary,
                    modifier = Modifier.rotate(chevAngle),
                )
            }

            AnimatedVisibility(
                visible = expanded,
                enter = fadeIn(tween(180)) + expandVertically(tween(240)),
                exit = fadeOut(tween(140)) + shrinkVertically(tween(200)),
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                        ) {
                            Text("Risk score", style = typo.caption, color = palette.inkMuted)
                            Text("$score / 100", style = typo.monoMetric, color = palette.inkSecondary)
                        }
                        Box(
                            modifier = Modifier
                                .fillMaxWidth()
                                .height(7.dp)
                                .clip(KyokoShapes.Pill)
                                .background(palette.bgSurface2),
                        ) {
                            Box(
                                modifier = Modifier
                                    .fillMaxWidth(animatedFill.coerceIn(0f, 1f))
                                    .height(7.dp)
                                    .clip(KyokoShapes.Pill)
                                    .background(accentColor),
                            )
                        }
                    }

                    if (scan.truncated) {
                        Text(
                            "Stopped at safety limit (10,000 files or 45s budget). Showing ${scan.findings.size} of $totalFindings finding(s).",
                            style = typo.caption,
                            color = palette.statusWarn,
                            modifier = Modifier
                                .fillMaxWidth()
                                .clip(RoundedCornerShape(10.dp))
                                .background(palette.statusWarnSoft)
                                .padding(10.dp),
                        )
                    }

                    if (scan.checksRun.isNotEmpty()) {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            Text("Checks run", style = typo.caption, color = palette.inkMuted)
                            FlowRow(
                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                                verticalArrangement = Arrangement.spacedBy(6.dp),
                            ) {
                                scan.checksRun.forEach { chk ->
                                    Text(
                                        chk,
                                        style = typo.caption,
                                        color = palette.inkSecondary,
                                        modifier = Modifier
                                            .clip(KyokoShapes.Pill)
                                            .background(palette.bgSurface2)
                                            .padding(horizontal = 8.dp, vertical = 3.dp),
                                    )
                                }
                            }
                        }
                    }

                    if (scan.findings.isEmpty()) {
                        Text(
                            "No suspicious indicators detected.",
                            style = typo.caption,
                            color = palette.inkMuted,
                        )
                    } else {
                        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                            scan.findings.forEach { f ->
                                val fSev = f.severity.lowercase()
                                val fTint = when (fSev) {
                                    "high" -> palette.statusDanger
                                    "medium" -> palette.statusWarn
                                    else -> palette.inkSecondary
                                }
                                Column(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .clip(RoundedCornerShape(12.dp))
                                        .background(palette.bgSurface1)
                                        .border(1.dp, palette.borderSubtle, RoundedCornerShape(12.dp))
                                        .padding(10.dp),
                                    verticalArrangement = Arrangement.spacedBy(4.dp),
                                ) {
                                    Row(
                                        modifier = Modifier.fillMaxWidth(),
                                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                                        verticalAlignment = Alignment.CenterVertically,
                                    ) {
                                        Text(
                                            f.file,
                                            style = typo.monoCode,
                                            color = palette.inkPrimary,
                                            maxLines = 2,
                                            overflow = TextOverflow.Ellipsis,
                                            modifier = Modifier.weight(1f),
                                        )
                                        Text(
                                            fSev.uppercase(),
                                            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                            color = fTint,
                                        )
                                    }
                                    if (f.category.isNotBlank()) {
                                        Text(f.category, style = typo.caption, color = palette.inkMuted)
                                    }
                                    Text(f.reason, style = typo.caption, color = palette.inkSecondary)
                                }
                            }
                        }
                    }

                    if (scan.sha256.isNotBlank() || scan.sha512.isNotBlank()) {
                        Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                            if (scan.sha256.isNotBlank()) {
                                Text("SHA-256: ${scan.sha256}", style = typo.monoCode, color = palette.inkSecondary)
                            }
                            if (scan.sha512.isNotBlank()) {
                                Text("SHA-512: ${scan.sha512}", style = typo.monoCode, color = palette.inkSecondary)
                            }
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.spacedBy(8.dp),
                            ) {
                                if (scan.sha256.isNotBlank()) {
                                    M3EPillButton(
                                        text = "Copy SHA-256",
                                        icon = KyokoIconName.Copy,
                                        compact = true,
                                        onClick = { onCopyHash("SHA-256", scan.sha256) },
                                        modifier = Modifier.weight(1f),
                                    )
                                }
                                if (scan.sha512.isNotBlank()) {
                                    M3EPillButton(
                                        text = "Copy SHA-512",
                                        icon = KyokoIconName.Copy,
                                        compact = true,
                                        onClick = { onCopyHash("SHA-512", scan.sha512) },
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
