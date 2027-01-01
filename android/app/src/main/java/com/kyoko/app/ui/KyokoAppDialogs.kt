package com.kyoko.app.ui

import android.content.Context
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.engine.FileUi
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.JobDetailsUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.QrMatrixUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.QrCodeDialog
import com.kyoko.app.ui.files.FileActionsState
import com.kyoko.app.ui.files.FilesTarget
import com.kyoko.app.ui.files.SaveRequest
import com.kyoko.app.ui.files.openFile
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.screens.library.ClearRangeDialog
import com.kyoko.app.ui.screens.library.LibraryDetailSheet
import com.kyoko.app.ui.screens.library.LibraryHandlers
import com.kyoko.app.ui.screens.library.RenameHistoryDialog
import com.kyoko.app.ui.screens.settings.UpdatesDialog
import com.kyoko.app.ui.screens.upload.UploadDetailSheet
import com.kyoko.app.ui.sheets.AddTransferDialog
import com.kyoko.app.ui.sheets.EngineStatusDialog
import com.kyoko.app.ui.sheets.InspectorSheet
import com.kyoko.app.ui.sheets.ScanStore
import com.kyoko.app.ui.sheets.SearchTorrentsSheet
import com.kyoko.app.ui.sheets.extractNormalizedTorrentKeys
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.MediaExportHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

internal fun bookmarkKeysFor(infoHash: String, magnet: String): Set<String> = buildSet {
    val ih = infoHash.trim().lowercase()
    val rawMag = magnet.trim().lowercase()
    if (ih.isNotEmpty()) add(ih)
    if (rawMag.isNotEmpty()) add(rawMag)
    addAll(extractNormalizedTorrentKeys(infoHash, magnet))
}

internal fun isHistoryItemBookmarked(
    item: HistoryItemUi,
    bookmarkedKeys: Set<String>,
    libraryBookmarkedHashes: Set<String>,
    historyItems: List<HistoryItemUi>,
): Boolean {
    if (item.status.equals("bookmarked", ignoreCase = true)) return true
    val ih = item.infoHash.trim().lowercase()
    if (ih.isNotEmpty() && ih in libraryBookmarkedHashes) return true
    val rawMag = item.magnet.trim().lowercase()
    if (rawMag.isNotEmpty() && rawMag in bookmarkedKeys) return true
    val itemKeys = extractNormalizedTorrentKeys(item.infoHash, item.magnet)
    if (itemKeys.any { it in bookmarkedKeys || it in libraryBookmarkedHashes }) return true
    return historyItems.any { h ->
        h.status.equals("bookmarked", ignoreCase = true) && (
            (ih.isNotEmpty() && h.infoHash.equals(ih, ignoreCase = true)) ||
                (rawMag.isNotEmpty() && h.magnet.equals(rawMag, ignoreCase = true))
            )
    }
}

@Composable
internal fun KyokoInspectorOverlay(
    context: Context,
    scope: CoroutineScope,
    client: KyokoEngineClient,
    snapshot: EngineSnapshotUi,
    actions: FileActionsState,
    inspectJobId: String?,
    offlineInspect: HistoryItemUi?,
    zipBusy: Boolean,
    onSetZipBusy: (Boolean) -> Unit,
    onDismiss: () -> Unit,
    onRequestHistoryDelete: (HistoryItemUi) -> Unit,
    contentOf: (String, String, String) -> File?,
    liveJobFor: (String) -> JobUi?,
    runWithMalwareConfirm: (List<JobUi>, () -> Unit) -> Unit,
    runWithBatteryConfirm: (() -> Unit) -> Unit,
    onShowQr: (String, String) -> Unit,
    showToast: (String, Boolean) -> Unit,
) {
    val inspectedJob: JobUi? = inspectJobId?.let { id -> snapshot.jobs.find { it.id == id } }
    val offlineEntry = offlineInspect
    val offlineJob = if (inspectedJob == null) offlineEntry?.toOfflineJob() else null
    val shownJob = inspectedJob ?: offlineJob
    val activeQueueJobs = snapshot.jobs.filter {
        it.status.lowercase() !in setOf("complete", "completed", "seeding", "uploaded", "removed")
    }
    val inspectedQueueIdx = shownJob?.let { sj -> activeQueueJobs.indexOfFirst { it.id == sj.id } } ?: -1

    InspectorSheet(
        visible = shownJob != null,
        job = shownJob,
        offline = offlineJob != null,
        zipBusy = zipBusy,
        queueIndex = inspectedQueueIdx,
        queueSize = activeQueueJobs.size,
        onDismiss = onDismiss,
        onLoadDetails = { id ->
            if (offlineJob != null && offlineJob.id == id && offlineEntry != null) {
                val root = contentOf(offlineEntry.jobDir, offlineEntry.lookupName, offlineEntry.infoHash)
                withContext(Dispatchers.IO) { offlineEntry.toOfflineDetails(offlineJob, ContentFiles.listFiles(root)) }
            } else {
                client.getJobDetails(id)
            }
        },
        onRequestRemove = offlineEntry?.takeIf { offlineJob != null }?.let { entry ->
            { onRequestHistoryDelete(entry) }
        },
        fileActionsRevision = actions.revision,
        fileMenu = { file, _ ->
            val target = File(file.full)
            val ready = file.pct >= 99.9 && target.isFile
            val jobInfoHash = shownJob?.infoHash.orEmpty()
            val jobIdAtOpen = inspectedJob?.id
            listOf(
                KyokoMenuItem("open", if (ready) "Open" else "Finish download first", KyokoIconName.FolderOpen, enabled = ready) {
                    scope.launch {
                        val blocked = withContext(Dispatchers.IO) { MediaExportHelper.isBlockedExecutable(target) }
                        if (blocked) {
                            showToast("Blocked opening potentially unsafe executable file", true)
                        } else if (!openFile(context, target)) {
                            showToast("No app can open this file", true)
                        }
                    }
                },
                KyokoMenuItem("save", "Save to…", KyokoIconName.Save, enabled = ready) {
                    actions.requestSave(
                        SaveRequest(target.absolutePath, target.name, target) {
                            val liveId = liveJobFor(jobInfoHash)?.id ?: jobIdAtOpen
                            liveId?.let { client.pauseJob(it) }
                        },
                    )
                },
                KyokoMenuItem("share", "Share", KyokoIconName.UploadDrop, enabled = ready) {
                    if (!MediaExportHelper.shareFileOrFolder(context, target.absolutePath)) {
                        showToast("Cannot share this file", true)
                    }
                },
            )
        },
        onLoadEngineStats = { client.getEngineStats() },
        onScanSecurity = { id ->
            val r = client.scanJobSecurity(id)
            client.refreshSnapshot()
            r
        },
        onTogglePause = { job ->
            val isPaused = job.status.equals("paused", ignoreCase = true)
            if (isPaused) {
                runWithMalwareConfirm(listOf(job)) {
                    runWithBatteryConfirm {
                        scope.launch {
                            val res = client.resumeJob(job.id)
                            if (!res.ok && res.error != null) showToast(res.error, true)
                        }
                    }
                }
            } else {
                scope.launch {
                    val res = client.pauseJob(job.id)
                    if (!res.ok && res.error != null) showToast(res.error, true)
                }
            }
        },
        onRemove = { id, del ->
            actions.runBusy(listOf(id)) {
                delay(350)
                val res = client.removeJob(id, del)
                if (res.ok) ScanStore.clear(id)
                showToast(res.message ?: res.error ?: "Removed", !res.ok)
            }
        },
        onMoveQueue = { id, dir ->
            scope.launch {
                val res = client.moveJob(id, dir)
                showToast(res.message ?: res.error ?: "Queue updated", !res.ok)
            }
        },
        onForceStart = { id ->
            val targetJobs = snapshot.jobs.filter { it.id == id }
            runWithMalwareConfirm(targetJobs) {
                runWithBatteryConfirm {
                    scope.launch {
                        val res = client.forceStart(id)
                        showToast(res.message ?: res.error ?: "Force started", !res.ok)
                    }
                }
            }
        },
        onRecheck = { id ->
            scope.launch {
                val res = client.recheck(id)
                showToast(res.message ?: res.error ?: "Rechecking...", !res.ok)
            }
        },
        onForceReannounce = { id ->
            scope.launch {
                val res = client.forceReannounce(id)
                showToast(res.message ?: res.error ?: "Reannounced", !res.ok)
            }
        },
        onToggleSuperSeeding = { id ->
            scope.launch {
                val res = client.toggleSuperSeeding(id)
                showToast(res.message ?: res.error ?: "Super-seeding updated", !res.ok)
            }
        },
        onSelectFiles = { id, indices ->
            scope.launch {
                val res = client.selectFiles(id, indices)
                showToast(res.message ?: res.error ?: "File filter updated", !res.ok)
            }
        },
        onZipAndExport = { paths, archive ->
            if (zipBusy) {
                showToast("Already creating a ZIP archive…", false)
            } else {
                onSetZipBusy(true)
                scope.launch {
                    try {
                        val z = client.zipPaths(paths, archive)
                        if (z.ok && z.zipPath.isNotBlank()) {
                            actions.requestSaveZip(File(z.zipPath), z.filename)
                        } else {
                            showToast(z.error ?: "ZIP creation failed", true)
                        }
                    } finally {
                        onSetZipBusy(false)
                    }
                }
            }
        },
        onAddTrackers = { id, raw ->
            scope.launch {
                val res = client.addTrackers(id, raw)
                showToast(res.message ?: res.error ?: "Tracker update", !res.ok)
            }
        },
        onShowQr = onShowQr,
        onNotifyToast = { showToast(it, false) },
    )
}

@Composable
internal fun KyokoAppConfirmDialogs(
    context: Context,
    scope: CoroutineScope,
    client: KyokoEngineClient,
    actions: FileActionsState,
    minBatteryPercent: Int,
    protectedRoots: () -> List<String>,
    contentOf: (String, String, String) -> File?,
    liveJobFor: (String) -> JobUi?,
    pendingHistoryDelete: List<HistoryItemUi>?,
    onDismissHistoryDelete: () -> Unit,
    onHistoryDeleted: (List<HistoryItemUi>, List<UploadRecordUi>?) -> Unit,
    pendingTorrentImport: Pair<String, ByteArray>?,
    onDismissPendingTorrent: () -> Unit,
    onConfirmPendingTorrent: (ByteArray) -> Unit,
    pendingUploadDelete: List<UploadRecordUi>?,
    onDismissUploadDelete: () -> Unit,
    onUploadsDeleted: (List<UploadRecordUi>) -> Unit,
    pendingJobRemove: List<String>?,
    onDismissJobRemove: () -> Unit,
    onJobsRemoved: () -> Unit,
    confirmClearFinished: Boolean,
    onDismissClearFinished: () -> Unit,
    pendingBatteryConfirm: Pair<Int, () -> Unit>?,
    onDismissBatteryConfirm: () -> Unit,
    pendingMalwareConfirm: Pair<String, () -> Unit>?,
    onDismissMalwareConfirm: () -> Unit,
    qrModalState: Triple<String, String, QrMatrixUi>?,
    onDismissQr: () -> Unit,
    showToast: (String, Boolean) -> Unit,
) {
    pendingHistoryDelete?.takeIf { it.isNotEmpty() }?.let { doomed ->
        val nonBookmarks = doomed.filterNot { it.status.equals("bookmarked", ignoreCase = true) }
        val anyFiles = nonBookmarks.any { contentOf(it.jobDir, it.lookupName, it.infoHash) != null }
        val allBookmarks = nonBookmarks.isEmpty()
        val anySeeding = nonBookmarks.any {
            liveJobFor(it.infoHash)?.status.equals("seeding", ignoreCase = true) == true ||
                it.status.equals("seeding", ignoreCase = true)
        }
        KyokoConfirmDialog(
            title = when {
                allBookmarks && doomed.size == 1 -> "Delete this bookmark?"
                allBookmarks -> "Delete ${doomed.size} bookmarks?"
                doomed.size == 1 -> "Delete this entry?"
                else -> "Delete ${doomed.size} entries?"
            },
            body = when {
                allBookmarks && doomed.size == 1 ->
                    "\"${Formatters.truncateName(doomed.first().name)}\" will be removed from your bookmarks."
                allBookmarks -> "These bookmarks will be removed from your library."
                doomed.size == 1 && anySeeding ->
                    "\"${Formatters.truncateName(doomed.first().name)}\" leaves your library and stops seeding."
                doomed.size == 1 ->
                    "\"${Formatters.truncateName(doomed.first().name)}\" will be removed from your library."
                anySeeding -> "They leave your library and stop seeding."
                else -> "These entries will be removed from your library."
            },
            confirmLabel = "Delete",
            danger = true,
            checkboxLabel = when {
                !anyFiles -> null
                nonBookmarks.any { it.category == "Uploads" } -> "Also delete the files, including your own originals"
                else -> "Also delete downloaded files"
            },
            onDismiss = onDismissHistoryDelete,
            onConfirm = { deleteFiles ->
                onDismissHistoryDelete()
                actions.runBusy(doomed.map { it.id }) {
                    var failed = 0
                    nonBookmarks.forEach { entry ->
                        val root = contentOf(entry.jobDir, entry.lookupName, entry.infoHash)
                        liveJobFor(entry.infoHash)?.let { client.removeJob(it.id, deleteFiles) }
                        if (deleteFiles && root != null) {
                            val ok = withContext(Dispatchers.IO) {
                                MediaExportHelper.deleteExported(context, root)
                                ContentFiles.safeDelete(root, protectedRoots()).also {
                                    MediaExportHelper.scan(context, listOf(root.absolutePath))
                                }
                            }
                            if (!ok) failed++
                        }
                    }
                    val ids = doomed.map { it.id }.toSet()
                    val nonBmHashes = nonBookmarks
                        .map { it.infoHash.lowercase() }
                        .filter { it.isNotBlank() }
                        .toSet()
                    val matchingSet = ids.toMutableSet()
                    nonBmHashes.forEach { hash ->
                        client.listHistoryPage(query = hash, offset = 0, limit = 100).items
                            .filter { h ->
                                !h.status.equals("bookmarked", ignoreCase = true) &&
                                    h.infoHash.equals(hash, ignoreCase = true)
                            }
                            .forEach { matchingSet.add(it.id) }
                    }
                    if (nonBookmarks.isNotEmpty()) {
                        delay(350)
                    }
                    client.deleteHistoryItems(matchingSet.toList())
                    var updatedUploads: List<UploadRecordUi>? = null
                    if (deleteFiles && nonBmHashes.isNotEmpty()) {
                        val danglingUploadIds = mutableSetOf<String>()
                        nonBmHashes.forEach { hash ->
                            client.listUploadsPage(query = hash, offset = 0, limit = 100).items
                                .filter { it.infoHash.equals(hash, ignoreCase = true) }
                                .forEach { danglingUploadIds.add(it.id) }
                        }
                        if (danglingUploadIds.isNotEmpty()) {
                            client.removeUploads(danglingUploadIds.toList())
                            updatedUploads = client.listUploadsPage(offset = 0, limit = 25).items
                        }
                    }
                    onHistoryDeleted(client.listHistoryPage(offset = 0, limit = 25).items, updatedUploads)
                    showToast(if (failed == 0) "Deleted" else "Some files could not be deleted", failed > 0)
                }
            },
        )
    }

    pendingTorrentImport?.let { (torrentName, torrentBytes) ->
        KyokoConfirmDialog(
            title = "Add torrent file?",
            body = "Import \"${Formatters.truncateName(torrentName)}\" (${Formatters.formatBytes(torrentBytes.size.toLong())}) to your queue?",
            confirmLabel = "Add",
            onDismiss = onDismissPendingTorrent,
            onConfirm = { onConfirmPendingTorrent(torrentBytes) },
        )
    }

    pendingUploadDelete?.takeIf { it.isNotEmpty() }?.let { doomed ->
        val anySeeding = doomed.any {
            liveJobFor(it.infoHash)?.status.equals("seeding", ignoreCase = true) == true
        }
        KyokoConfirmDialog(
            title = if (doomed.size == 1) "Remove published torrent?" else "Remove ${doomed.size} published torrents?",
            body = if (anySeeding) {
                "Seeding stops and the entry is removed. Your source files stay unless you tick the box."
            } else {
                "The entry is removed. Your source files stay unless you tick the box."
            },
            confirmLabel = "Remove",
            danger = true,
            checkboxLabel = "Also delete the original source files",
            onDismiss = onDismissUploadDelete,
            onConfirm = { deleteFiles ->
                onDismissUploadDelete()
                actions.runBusy(doomed.map { it.id }) {
                    doomed.forEach { record ->
                        liveJobFor(record.infoHash)?.let { client.removeJob(it.id, false) }
                        if (deleteFiles) {
                            withContext(Dispatchers.IO) {
                                val target = File(record.targetPath)
                                MediaExportHelper.deleteExported(context, target)
                                ContentFiles.safeDelete(target, protectedRoots())
                            }
                        }
                    }
                    delay(350)
                    val res = client.removeUploads(doomed.map { it.id })
                    onUploadsDeleted(client.listUploadsPage(offset = 0, limit = 25).items)
                    showToast(res.message ?: res.error ?: "Removed", !res.ok)
                }
            },
        )
    }

    pendingJobRemove?.takeIf { it.isNotEmpty() }?.let { ids ->
        KyokoConfirmDialog(
            title = if (ids.size == 1) "Remove transfer?" else "Remove ${ids.size} transfers?",
            body = "They are removed from your queue.",
            confirmLabel = "Remove",
            danger = true,
            checkboxLabel = "Also delete downloaded files from storage",
            onDismiss = onDismissJobRemove,
            onConfirm = { deleteFiles ->
                onDismissJobRemove()
                onJobsRemoved()
                actions.runBusy(ids) {
                    delay(350)
                    val res = client.bulkAction("remove", ids, deleteFiles = deleteFiles)
                    if (res.ok) ids.forEach { ScanStore.clear(it) }
                    showToast(res.message ?: res.error ?: "Removed", !res.ok)
                }
            },
        )
    }

    if (confirmClearFinished) {
        KyokoConfirmDialog(
            title = "Clear finished?",
            body = "Finished transfers leave the queue. Downloaded files are kept.",
            confirmLabel = "Clear",
            onDismiss = onDismissClearFinished,
            onConfirm = {
                onDismissClearFinished()
                scope.launch {
                    val res = client.clearFinished()
                    showToast(res.message ?: "Cleared finished", !res.ok)
                }
            },
        )
    }

    pendingBatteryConfirm?.let { (pct, proceed) ->
        KyokoConfirmDialog(
            title = "Low battery ($pct%)",
            body = "Battery is at or below your ${minBatteryPercent}% limit. Start anyway?",
            confirmLabel = "Start anyway",
            onDismiss = onDismissBatteryConfirm,
            onConfirm = {
                onDismissBatteryConfirm()
                proceed()
            },
        )
    }

    pendingMalwareConfirm?.let { (reason, proceed) ->
        KyokoConfirmDialog(
            title = "Malware detected",
            body = reason,
            confirmLabel = "Resume anyway",
            danger = true,
            onDismiss = onDismissMalwareConfirm,
            onConfirm = {
                onDismissMalwareConfirm()
                proceed()
            },
        )
    }

    qrModalState?.let { (title, magnet, matrix) ->
        QrCodeDialog(
            title = title,
            magnet = magnet,
            qr = matrix,
            onDismiss = onDismissQr,
            onCopied = { showToast("Magnet URI copied", false) },
        )
    }
}

internal fun HistoryItemUi.toOfflineJob() = JobUi(
    id = "offline_$id",
    name = name,
    category = category,
    status = status,
    doneBytes = doneBytes,
    totalBytes = totalBytes,
    pct = if (totalBytes > 0) doneBytes * 100.0 / totalBytes else 0.0,
    dlSpeed = 0L,
    ulSpeed = 0L,
    dlLimit = "0",
    ulLimit = "0",
    sequential = false,
    superSeeding = false,
    peers = 0,
    seeders = 0,
    ratio = 0.0,
    etaSeconds = null,
    infoHash = infoHash,
    magnet = magnet,
    jobDir = jobDir,
    note = note,
    fileCount = 0,
    createdAt = addedAt,
)

internal fun HistoryItemUi.toOfflineDetails(job: JobUi, files: List<File>) = JobDetailsUi(
    ok = true,
    id = job.id,
    name = name,
    status = status,
    category = category,
    infoHash = infoHash,
    magnet = magnet,
    jobDir = jobDir,
    files = files.mapIndexed { index, file ->
        FileUi(
            index = index,
            rel = file.absolutePath.removePrefix(jobDir.trimEnd('/') + "/"),
            full = file.absolutePath,
            size = file.length(),
            done = file.length(),
            pct = 100.0,
            selected = true,
        )
    },
)

@Composable
internal fun KyokoSecondarySheetsOverlay(
    context: Context,
    scope: CoroutineScope,
    client: KyokoEngineClient,
    snapshot: EngineSnapshotUi,
    actions: FileActionsState,
    appVersion: String,
    isOffline: Boolean,
    showSearchSheet: Boolean,
    onDismissSearchSheet: () -> Unit,
    initialSearchResults: List<SearchResultUi>,
    initialSearchQuery: String,
    historyItems: List<HistoryItemUi> = emptyList(),
    bookmarkedKeys: Set<String> = emptySet(),
    libraryBookmarkedHashes: Set<String> = emptySet(),
    onBookmarkToggled: (infoHash: String, magnet: String, saved: Boolean) -> Unit = { _, _, _ -> },
    libraryDetail: HistoryItemUi?,
    onDismissLibraryDetail: () -> Unit,
    libraryHandlers: LibraryHandlers,
    pendingHistoryRename: HistoryItemUi?,
    onDismissHistoryRename: () -> Unit,
    onHistoryRefreshed: (List<HistoryItemUi>) -> Unit,
    onUploadsRefreshed: (List<UploadRecordUi>) -> Unit = {},
    inspectUpload: UploadRecordUi?,
    onDismissInspectUpload: () -> Unit,
    onShareFileOrFolder: (String) -> Unit,
    onOpenFiles: (FilesTarget) -> Unit,
    onRequestUploadDeleteById: (String) -> Unit,
    showAddDialog: Boolean,
    addDialogText: String,
    onDismissAddDialog: () -> Unit,
    onPickTorrentFiles: () -> Unit,
    showEngineStatsDialog: Boolean,
    engineStatsSnapshot: EngineStatsUi?,
    engineStatsRefreshing: Boolean,
    onDismissEngineStats: () -> Unit,
    onRefreshEngineStats: () -> Unit,
    showClearRangeDialog: Boolean,
    onDismissClearRange: () -> Unit,
    showUpdatesDialog: Boolean,
    onDismissUpdates: () -> Unit,
    contentOf: (String, String, String) -> File?,
    liveJobFor: (String) -> JobUi?,
    runWithBatteryConfirm: (() -> Unit) -> Unit = { it() },
    onShowQr: (String, String) -> Unit,
    showToast: (String, Boolean) -> Unit,
) {
    val settings = snapshot.settings
    val activeTransferKeys = remember(snapshot.jobs) {
        buildSet {
            snapshot.jobs.forEach { j ->
                addAll(extractNormalizedTorrentKeys(j.infoHash, j.magnet))
            }
        }
    }
    val activeJobIds = remember(snapshot.jobs) {
        snapshot.jobs.mapTo(HashSet()) { it.id }
    }
    SearchTorrentsSheet(
        visible = showSearchSheet,
        isOffline = isOffline,
        defaultSource = settings.searchSourceDefault,
        defaultMinSeeders = settings.minSeedersDefault,
        customSources = settings.customSearchUrls,
        initialResults = initialSearchResults,
        initialQuery = initialSearchQuery,
        onDismiss = onDismissSearchSheet,
        onExecuteSearch = { q, src, sort, seeds, page ->
            val resp = client.searchTorrents(q, src, sort, seeds, page)
            if (resp.ok) Result.success(resp)
            else Result.failure(IllegalStateException(resp.error ?: "Search error"))
        },
        onRecordSearchHistory = { q ->
            if (!settings.ephemeralMode) {
                scope.launch { client.addSearchHistory(q) }
            }
        },
        onSearchCustomUrl = { url, q, name, save ->
            val resp = client.searchCustomUrl(url, q, name, save)
            if (resp.ok) Result.success(resp.results)
            else Result.failure(IllegalStateException(resp.error ?: "Custom URL error"))
        },
        bookmarkedKeys = bookmarkedKeys + historyItems
            .filter { it.status.equals("bookmarked", ignoreCase = true) }
            .flatMap { h -> extractNormalizedTorrentKeys(h.infoHash, h.magnet) }
            .toSet(),
        activeTransferKeys = activeTransferKeys,
        activeJobIds = activeJobIds,
        currentJobIds = { client.snapshot.value.jobs.mapTo(HashSet()) { it.id } },
        onToggleBookmark = { item ->
            val res = client.toggleBookmark(
                name = item.name,
                magnet = item.magnet,
                infoHash = item.infoHash,
                sizeBytes = item.sizeBytes,
                category = item.category.ifBlank { "Default" },
                source = item.source,
            )
            if (res.ok) {
                val saved = res.count > 0
                onBookmarkToggled(item.infoHash, item.magnet, saved)
                showToast(if (saved) "Saved to Bookmarks" else "Removed from Bookmarks", false)
                saved
            } else {
                showToast(res.error ?: "Could not update bookmark", true)
                null
            }
        },
        onAddResultMagnet = { item ->
            val free = snapshot.vmFree
            if (free > 0L && item.sizeBytes > free) {
                showToast("Not enough storage (${Formatters.formatBytes(free)} free)", true)
                false
            } else {
                if (free in 1L..(512L * 1024L * 1024L)) {
                    showToast("Low storage: ${Formatters.formatBytes(free)} free", true)
                }
                val res = client.addBatch(item.magnet, category = item.category.takeIf { it.isNotBlank() && it != "Default" } ?: "")
                showToast(
                    if (res.ok) "Added to queue" else (res.error ?: "Failed to add"),
                    !res.ok,
                )
                res.ok
            }
        },
        onCopyMagnet = { mag ->
            MediaExportHelper.copyToClipboard(context, "Magnet URI", mag)
            showToast("Magnet URI copied", false)
        },
    )

    val detailEntry = libraryDetail
    val detailLive = detailEntry?.let { liveJobFor(it.infoHash) }
    val _detailRev = actions.revision
    val detailRoot = detailEntry?.let {
        contentOf(it.jobDir, it.lookupName, it.infoHash)
            ?: detailLive?.let { live -> contentOf(live.jobDir, live.diskName.ifBlank { live.name }, live.infoHash) }
    }
    val detailHasFiles = detailEntry != null && ContentFiles.hasAnyFile(detailRoot)
    val detailCanPlay = detailHasFiles && ContentFiles.hasPlayableMedia(detailRoot)
    val detailBookmarked = detailEntry != null && isHistoryItemBookmarked(
        item = detailEntry,
        bookmarkedKeys = bookmarkedKeys,
        libraryBookmarkedHashes = libraryBookmarkedHashes,
        historyItems = historyItems,
    )
    val detailBusy = detailEntry != null && detailEntry.id in actions.busy
    val detailSeedKey = detailEntry?.let { "seed:${it.infoHash.lowercase().ifBlank { it.id }}" }
    val detailSeedingBusy = detailSeedKey != null && detailSeedKey in actions.busy
    LibraryDetailSheet(
        item = detailEntry,
        hasFiles = detailHasFiles,
        isLive = detailLive != null,
        isSeeding = detailLive?.status.equals("seeding", ignoreCase = true) == true,
        handlers = libraryHandlers,
        onDismiss = onDismissLibraryDetail,
        isBookmarkedInLibrary = detailBookmarked,
        canPlay = detailCanPlay,
        isBusy = detailBusy,
        isSeedingBusy = detailSeedingBusy,
    )

    pendingHistoryRename?.let { target ->
        RenameHistoryDialog(
            item = target,
            onDismiss = onDismissHistoryRename,
            onConfirm = { newName ->
                onDismissHistoryRename()
                scope.launch {
                    val res = client.renameHistoryEntry(target.id, newName)
                    if (res.ok) {
                        onHistoryRefreshed(emptyList())
                        onUploadsRefreshed(emptyList())
                        actions.notifyChanged()
                        showToast(res.message ?: "Renamed", false)
                    } else {
                        showToast(res.error ?: "Could not rename entry", true)
                    }
                }
            },
        )
    }

    val uploadSeedingActive = inspectUpload?.let { up ->
        snapshot.jobs.any {
            it.infoHash.equals(up.infoHash, ignoreCase = true) && it.status.equals("seeding", ignoreCase = true)
        }
    } ?: false
    val uploadTargetFile = inspectUpload?.targetPath?.takeIf { it.isNotBlank() }?.let(::File)
    val uploadHasFiles = uploadTargetFile != null && ContentFiles.hasAnyFile(uploadTargetFile)
    val uploadSeedBusyKey = inspectUpload?.infoHash?.takeIf { it.isNotBlank() }?.let { "seed:${it.lowercase()}" }
    val uploadSeedingBusy = uploadSeedBusyKey != null && uploadSeedBusyKey in actions.busy
    UploadDetailSheet(
        record = inspectUpload,
        hasFiles = uploadHasFiles,
        isSeeding = uploadSeedingActive,
        isSeedingBusy = uploadSeedingBusy,
        onToggleSeeding = { hash, enable ->
            val key = "seed:${hash.lowercase()}"
            if (key !in actions.busy) {
                val performToggle = {
                    if (key !in actions.busy) {
                        actions.runBusy(listOf(key)) {
                            val res = client.setSeedingForHash(hash, enable)
                            val finalRes = if (!res.ok && !enable) {
                                val live = liveJobFor(hash)
                                if (live != null) client.pauseJob(live.id) else res
                            } else res
                            showToast(finalRes.message ?: finalRes.error ?: "Updated seeding", !finalRes.ok)
                        }
                    }
                }
                if (enable) runWithBatteryConfirm(performToggle) else performToggle()
            }
        },
        onOpenFiles = { rec ->
            val root = rec.targetPath.takeIf { it.isNotBlank() }?.let(::File)
            if (root == null || !ContentFiles.hasAnyFile(root)) {
                showToast("Source files were moved or deleted", true)
            } else {
                onOpenFiles(
                    FilesTarget(rec.name, root) {
                        val live = liveJobFor(rec.infoHash)
                        if (live != null) {
                            val remaining = ContentFiles.listFiles(root)
                            if (remaining.size <= 1) {
                                client.removeJob(live.id, false)
                            } else {
                                client.pauseJob(live.id)
                            }
                        }
                    },
                )
            }
        },
        onCopyInfoHash = { hash ->
            MediaExportHelper.copyToClipboard(context, "InfoHash", hash)
            showToast("InfoHash copied", false)
        },
        onDismiss = onDismissInspectUpload,
        onShowQr = onShowQr,
        onShareTorrentFile = onShareFileOrFolder,
        onDeleteRecord = onRequestUploadDeleteById,
        onCopied = { showToast("Magnet URI copied", false) },
    )

    AddTransferDialog(
        visible = showAddDialog,
        categories = settings.categories,
        initialText = addDialogText,
        defaultStartPaused = settings.startPaused,
        onDismiss = onDismissAddDialog,
        onPickTorrentFiles = onPickTorrentFiles,
        onSubmit = { raw, cat, paused ->
            scope.launch {
                val free = snapshot.vmFree
                if (free in 1L..(512L * 1024L * 1024L)) {
                    showToast("Low storage: ${Formatters.formatBytes(free)} free", true)
                }
                val res = client.addBatch(raw, emptyList(), cat, paused)
                val toastMsg = if (res.ok && isOffline) {
                    "Added to queue"
                } else {
                    res.message ?: res.error ?: "Processed input"
                }
                showToast(toastMsg, !res.ok)
            }
        },
    )

    EngineStatusDialog(
        visible = showEngineStatsDialog,
        stats = engineStatsSnapshot,
        refreshing = engineStatsRefreshing,
        onDismiss = onDismissEngineStats,
        onRefresh = onRefreshEngineStats,
    )

    ClearRangeDialog(
        visible = showClearRangeDialog,
        onDismiss = onDismissClearRange,
        onClearRange = { hours ->
            scope.launch {
                val res = client.deleteHistoryRange(hours)
                onHistoryRefreshed(emptyList())
                showToast(res.message ?: "Cleared history", !res.ok)
            }
        },
    )

    UpdatesDialog(
        visible = showUpdatesDialog,
        currentVersion = appVersion,
        onDismiss = onDismissUpdates,
        settings = client.snapshot.value.settings,
    )
}

internal fun buildLibraryHandlers(
    context: Context,
    scope: CoroutineScope,
    client: KyokoEngineClient,
    actions: FileActionsState,
    playItem: (HistoryItemUi) -> Unit,
    contentOf: (String, String, String) -> File?,
    liveJobFor: (String) -> JobUi?,
    onOpenFiles: (FilesTarget) -> Unit,
    onOpenQr: (String, String) -> Unit,
    onRename: (HistoryItemUi) -> Unit,
    onInspectLive: (String) -> Unit,
    onInspectOffline: (HistoryItemUi) -> Unit,
    onDelete: (HistoryItemUi) -> Unit,
    onHistoryRefreshed: (List<HistoryItemUi>) -> Unit,
    bookmarkBusyKeys: () -> Set<String> = { emptySet() },
    onBookmarkBusyChanged: (Set<String>, Boolean) -> Unit = { _, _ -> },
    onBookmarkToggled: (infoHash: String, magnet: String, saved: Boolean) -> Unit = { _, _, _ -> },
    runWithBatteryConfirm: (() -> Unit) -> Unit = { it() },
    onSwitchToWorkstation: () -> Unit,
    showToast: (String, Boolean) -> Unit,
): LibraryHandlers = LibraryHandlers(
    play = playItem,
    files = { item ->
        val root = contentOf(item.jobDir, item.lookupName, item.infoHash)
        if (root == null) {
            showToast("Files were moved or deleted", true)
        } else {
            onOpenFiles(
                FilesTarget(item.name, root) {
                    val live = liveJobFor(item.infoHash)
                    if (live != null) {
                        val remaining = ContentFiles.listFiles(root)
                        if (remaining.size <= 1) {
                            client.removeJob(live.id, false)
                        } else {
                            client.pauseJob(live.id)
                        }
                    }
                },
            )
        }
    },
    save = { item ->
        val root = contentOf(item.jobDir, item.lookupName, item.infoHash)
        if (root == null || !ContentFiles.hasAnyFile(root)) {
            showToast("Files were moved or deleted", true)
        } else {
            actions.requestSave(
                SaveRequest(item.id, item.name, root) {
                    liveJobFor(item.infoHash)?.let { client.removeJob(it.id, false) }
                },
            )
        }
    },
    share = { item ->
        val root = contentOf(item.jobDir, item.lookupName, item.infoHash)
        if (root == null || !ContentFiles.hasAnyFile(root) || !MediaExportHelper.shareFileOrFolder(context, root.absolutePath)) {
            showToast("Nothing to share", true)
        }
    },
    seed = { item ->
        val seedKey = "seed:${item.infoHash.lowercase().ifBlank { item.id }}"
        if (seedKey !in actions.busy) {
            val liveAtTap = liveJobFor(item.infoHash)
            val enable = !(liveAtTap?.status?.equals("seeding", ignoreCase = true) == true)
            val performToggle = {
                if (seedKey !in actions.busy) {
                    actions.runBusy(listOf(seedKey)) {
                        val live = liveJobFor(item.infoHash)
                        val r = client.setSeedingForHash(item.infoHash, enable)
                        val res = if (!r.ok && !enable && live != null) client.pauseJob(live.id) else r
                        showToast(res.message ?: res.error ?: "Updated", !res.ok)
                    }
                }
            }
            if (enable) runWithBatteryConfirm(performToggle) else performToggle()
        }
    },
    redownload = { item ->
        if (item.id in actions.busy) {
            // Prevent duplicate submissions on rapid double-tap.
        } else {
            val magnet = item.magnet.ifBlank {
                if (item.infoHash.isNotBlank()) "magnet:?xt=urn:btih:${item.infoHash}" else ""
            }
            if (magnet.isBlank()) {
                showToast("No magnet link saved for this transfer", true)
            } else if (item.status.equals("bookmarked", ignoreCase = true) && liveJobFor(item.infoHash) != null) {
                onSwitchToWorkstation()
                showToast("Already in Workstation", false)
            } else {
                actions.runBusy(listOf(item.id)) {
                    val isBookmark = item.status.equals("bookmarked", ignoreCase = true)
                    if (!isBookmark) {
                        liveJobFor(item.infoHash)?.let { stale ->
                            client.removeJob(stale.id, false)
                        }
                    } else if (liveJobFor(item.infoHash) != null) {
                        onSwitchToWorkstation()
                        showToast("Already in Workstation", false)
                        return@runBusy
                    }
                    val cat = item.category.takeIf { it.isNotBlank() && it != "Default" } ?: ""
                    val res = client.addBatch(magnet, category = cat)
                    if (res.ok) {
                        onSwitchToWorkstation()
                        showToast("Added to Workstation", false)
                    } else {
                        showToast(res.error ?: "Could not add transfer", true)
                    }
                }
            }
        }
    },
    copyMagnet = { item ->
        MediaExportHelper.copyToClipboard(context, "Magnet URI", item.magnet)
        showToast("Magnet URI copied", false)
    },
    bookmark = { item ->
        val keys = bookmarkKeysFor(item.infoHash, item.magnet).ifEmpty { setOf(item.id) }
        if (keys.none { it in bookmarkBusyKeys() }) {
            onBookmarkBusyChanged(keys, true)
            scope.launch {
                try {
                    val res = client.toggleBookmark(
                        name = item.name,
                        magnet = item.magnet,
                        infoHash = item.infoHash,
                        sizeBytes = item.totalBytes,
                        category = item.category.ifBlank { "Default" },
                        source = "Library",
                    )
                    if (res.ok) {
                        val saved = res.count > 0
                        onBookmarkToggled(item.infoHash, item.magnet, saved)
                        showToast(if (saved) "Saved to Bookmarks" else "Removed from Bookmarks", false)
                    } else {
                        showToast(res.error ?: "Could not update bookmark", true)
                    }
                } finally {
                    onBookmarkBusyChanged(keys, false)
                }
            }
        }
    },
    copyInfoHash = { item ->
        MediaExportHelper.copyToClipboard(context, "InfoHash", item.infoHash)
        showToast("InfoHash copied", false)
    },
    shareMagnet = { item -> MediaExportHelper.shareText(context, item.magnet) },
    qr = { item -> onOpenQr(item.name, item.magnet) },
    rename = onRename,
    details = { item ->
        val live = liveJobFor(item.infoHash)
        if (live != null) onInspectLive(live.id) else onInspectOffline(item)
    },
    delete = onDelete,
)
