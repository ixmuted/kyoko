package com.kyoko.app.engine

import android.content.Context
import com.kyoko.app.util.PermissionHelper
import com.kyoko.app.util.StorageRoots
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.channels.BufferOverflow
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.runBlocking
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import uniffi.kyoko_core.ActionResult
import uniffi.kyoko_core.AppSettings
import uniffi.kyoko_core.AutoCatRule
import uniffi.kyoko_core.CustomSearchSource
import uniffi.kyoko_core.EngineSnapshot
import uniffi.kyoko_core.EngineStatsInfo
import uniffi.kyoko_core.FileEntry
import uniffi.kyoko_core.HistoryItem
import uniffi.kyoko_core.JobDetails
import uniffi.kyoko_core.JobSummary
import uniffi.kyoko_core.KyokoCore
import uniffi.kyoko_core.KyokoEventListener
import uniffi.kyoko_core.PeerEntry
import uniffi.kyoko_core.QrMatrix
import uniffi.kyoko_core.RssFeed
import uniffi.kyoko_core.SearchHistoryEntry
import uniffi.kyoko_core.SearchResponse
import uniffi.kyoko_core.SearchResultItem
import uniffi.kyoko_core.SecurityFinding
import uniffi.kyoko_core.SecurityScanResult
import uniffi.kyoko_core.TextResult
import uniffi.kyoko_core.TorrentBuildResult
import uniffi.kyoko_core.UploadRecord
import uniffi.kyoko_core.ZipBundleResult
import java.io.File
import kotlin.concurrent.thread

class KyokoRepository(context: Context) : KyokoEngineClient {
    private val appContext = context.applicationContext
    private val stateDir: String = File(appContext.filesDir, "kyoko_state").apply { mkdirs() }.absolutePath
    private val defaultDownloadDir: String = PermissionHelper.defaultPublicDownloadDir(appContext).absolutePath

    private val core: KyokoCore = KyokoCore(stateDir, defaultDownloadDir)

    private val _snapshot = MutableStateFlow(core.snapshot().toUi())
    override val snapshot: StateFlow<EngineSnapshotUi> = _snapshot
    private val settingsMutex = Mutex()
    private val settingsMutationDepth = java.util.concurrent.atomic.AtomicInteger(0)
    @Volatile private var pendingSettings: AppSettingsUi? = null

    private val _events = MutableSharedFlow<EngineEvent>(
        replay = 0,
        extraBufferCapacity = 32,
        onBufferOverflow = BufferOverflow.DROP_OLDEST,
    )
    override val events: Flow<EngineEvent> = _events

    private fun applySnapshotOverlays(raw: EngineSnapshotUi): EngineSnapshotUi {
        val exactFree = accurateAndroidFreeBytes(raw.settings.downloadDir.ifBlank { raw.workDir }, raw.vmFree)
        val stats = runCatching { core.engineStats() }.getOrNull()
        val sessDl = stats?.fetchedBytes?.toLong() ?: raw.sessionDlBytes
        val sessUl = stats?.uploadedBytes?.toLong() ?: raw.sessionUlBytes
        val updated = raw.copy(
            vmFree = exactFree,
            sessionDlBytes = sessDl,
            sessionUlBytes = sessUl,
        )
        val pinned = if (settingsMutationDepth.get() > 0) pendingSettings else null
        return if (pinned != null) updated.copy(settings = pinned) else updated
    }

    private val listener = object : KyokoEventListener {
        override fun onSnapshot(snapshot: EngineSnapshot) {
            _snapshot.value = applySnapshotOverlays(snapshot.toUi())
        }

        override fun onTransferCompleted(jobId: String, name: String, outputDir: String) {
            _events.tryEmit(EngineEvent.Completed(jobId, name, outputDir))
        }

        override fun onTransferError(jobId: String, name: String, message: String) {
            _events.tryEmit(EngineEvent.Error(jobId, name, message))
        }

        override fun onTorrentBuildProgress(hashedBytes: ULong, totalBytes: ULong) {
            _events.tryEmit(EngineEvent.TorrentBuildProgress(hashedBytes.toLong(), totalBytes.toLong()))
        }
    }

    init {
        core.setListener(listener)
        moveOffPrivateFolder()
    }

    /** Older installs saved into Android/data, which galleries cannot see. New downloads go public. */
    private fun moveOffPrivateFolder() {
        val privateDir = StorageRoots.privateDownloadDir(appContext).absolutePath
        val current = _snapshot.value.settings
        if (current.downloadDir.trimEnd('/') != privateDir || defaultDownloadDir == privateDir) return
        thread(name = "kyoko-storage-migration") {
            runCatching {
                runBlocking {
                    settingsMutex.withLock {
                        val latest = core.snapshot().toUi().settings
                        if (latest.downloadDir.trimEnd('/') != privateDir) return@withLock
                        core.updateSettings(latest.copy(downloadDir = defaultDownloadDir).toNative(), true)
                        _snapshot.value = applySnapshotOverlays(core.snapshot().toUi())
                    }
                }
            }
        }
    }

    private fun accurateAndroidFreeBytes(path: String, fallback: Long): Long {
        var cur: File? = File(path.ifBlank { defaultDownloadDir })
        while (cur != null && !cur.exists()) {
            cur = cur.parentFile
        }
        val target = cur ?: appContext.filesDir
        return runCatching {
            android.os.StatFs(target.absolutePath).availableBytes
        }.getOrDefault(fallback).let { if (it > 0L) it else fallback }
    }

    private fun readSnapshot(): EngineSnapshotUi = applySnapshotOverlays(core.snapshot().toUi())

    override suspend fun refreshSnapshot() = withContext(Dispatchers.IO) {
        _snapshot.value = readSnapshot()
    }

    override suspend fun getEngineStats(): EngineStatsUi = withContext(Dispatchers.IO) {
        core.engineStats().toUi()
    }

    override suspend fun setPowerNetworkState(batterySaver: Boolean, metered: Boolean) = withContext(Dispatchers.IO) {
        core.setPowerNetworkState(batterySaver, metered)
        _snapshot.value = readSnapshot()
    }

    override fun setBatteryState(level: Int, charging: Boolean) {
        runCatching { core.setBatteryState(level.coerceAtLeast(0).toUInt(), charging) }
    }

    override suspend fun updateSettings(next: AppSettingsUi, restartEngine: Boolean): ActionOutcome = withContext(Dispatchers.IO) {
        settingsMutex.withLock {
            settingsMutationDepth.incrementAndGet()
            pendingSettings = next
            _snapshot.value = _snapshot.value.copy(settings = next)
            try {
                val res = core.updateSettings(next.toNative(), restartEngine)
                pendingSettings = null
                val fresh = applySnapshotOverlays(core.snapshot().toUi())
                _snapshot.value = fresh
                runCatching { com.kyoko.app.widget.KyokoDownloadsWidgetProvider.updateAll(appContext, _snapshot.value, force = true) }
                res.toUi()
            } finally {
                if (settingsMutationDepth.decrementAndGet() <= 0) {
                    pendingSettings = null
                }
            }
        }
    }

    override suspend fun resetSettings(): AppSettingsUi = withContext(Dispatchers.IO) {
        settingsMutex.withLock {
            settingsMutationDepth.incrementAndGet()
            pendingSettings = null
            try {
                val next = core.resetSettings().toUi()
                _snapshot.value = applySnapshotOverlays(core.snapshot().toUi())
                next
            } finally {
                settingsMutationDepth.decrementAndGet()
            }
        }
    }

    override suspend fun addBatch(
        rawText: String,
        torrentBytesList: List<ByteArray>,
        category: String,
        startPaused: Boolean,
    ): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.addBatch(rawText, torrentBytesList, category, startPaused)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { err ->
            ActionOutcome(
                ok = false,
                error = friendlyError(err.message, "Unable to add transfer."),
            )
        }
    }

    override suspend fun pauseJob(jobId: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.pauseJob(jobId)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to pause.") }
    }

    override suspend fun resumeJob(jobId: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.resumeJob(jobId)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to resume.") }
    }

    override suspend fun pauseAll(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.pauseAll()
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to pause all.") }
    }

    override suspend fun resumeAll(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.resumeAll()
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to resume all.") }
    }

    override suspend fun removeJob(jobId: String, deleteFiles: Boolean): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.removeJob(jobId, deleteFiles)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to remove.") }
    }

    override suspend fun clearFinished(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.clearFinished()
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to clear finished.") }
    }

    override suspend fun bulkAction(subAction: String, jobIds: List<String>, deleteFiles: Boolean): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.bulkAction(subAction, jobIds, deleteFiles)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Action failed.") }
    }

    override suspend fun moveJob(jobId: String, direction: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.moveJob(jobId, direction)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to reorder.") }
    }

    override suspend fun forceStart(jobId: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.forceStart(jobId)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to force start.") }
    }

    override suspend fun recheck(jobId: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.recheck(jobId)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to recheck.") }
    }

    override suspend fun forceReannounce(jobId: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching { core.forceReannounce(jobId).toUi() }
            .getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to reannounce.") }
    }

    override suspend fun toggleSuperSeeding(jobId: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.toggleSuperSeeding(jobId)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to update seeding mode.") }
    }

    override suspend fun setSeedingForHash(infoHash: String, enable: Boolean): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.setSeedingForHash(infoHash, enable)
            _snapshot.value = core.snapshot().toUi()
            res.toUi()
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to update seeding state.") }
    }

    override suspend fun selectFiles(jobId: String, indices: List<Int>): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching { core.selectFiles(jobId, indices.map { it.coerceAtLeast(0).toUInt() }).toUi() }
            .getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to update files.") }
    }

    override suspend fun addTrackers(jobId: String, trackersRaw: String): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching { core.addTrackers(jobId, trackersRaw).toUi() }
            .getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to add trackers.") }
    }

    override suspend fun getJobDetails(jobId: String): JobDetailsUi = withContext(Dispatchers.IO) {
        runCatching { core.getJobDetails(jobId).toUi() }
            .getOrElse {
                JobDetailsUi(
                    ok = false,
                    error = it.message ?: "Unable to load details.",
                    id = jobId,
                    name = "",
                    status = "",
                    category = "",
                    dlLimit = "0",
                    ulLimit = "0",
                    sequential = false,
                    superSeeding = false,
                    infoHash = "",
                    magnet = "",
                    jobDir = "",
                    pieceLength = 0L,
                    numPieces = 0,
                    havePieces = 0,
                    files = emptyList(),
                    peers = emptyList(),
                    trackers = emptyList(),
                )
            }
    }

    override suspend fun scanJobSecurity(jobId: String): SecurityScanUi = withContext(Dispatchers.IO) {
        runCatching { core.scanJobSecurity(jobId).toUi() }
            .getOrElse {
                SecurityScanUi(
                    ok = false,
                    safe = true,
                    risk = "unknown",
                    filesScanned = 0,
                    signatureShort = "",
                    findings = emptyList(),
                )
            }
    }

    override suspend fun zipPaths(paths: List<String>, archiveName: String): ZipBundleUi = withContext(Dispatchers.IO) {
        runCatching { core.zipPaths(paths, archiveName).toUi() }
            .getOrElse {
                ZipBundleUi(
                    ok = false,
                    error = it.message ?: "ZIP creation failed.",
                    zipPath = "",
                    filename = "",
                    filesCount = 0,
                    size = 0L,
                )
            }
    }

    override suspend fun searchTorrents(
        query: String,
        source: String,
        sortBy: String,
        minSeeders: Int,
        page: Int,
        pageSize: Int,
    ): SearchResponseUi = withContext(Dispatchers.IO) {
        runCatching {
            core.searchTorrents(
                query = query,
                source = source,
                sortBy = sortBy,
                minSeeders = minSeeders,
                page = page.coerceAtLeast(0).toUInt(),
                pageSize = pageSize.coerceAtLeast(1).toUInt(),
            ).toUi()
        }.getOrElse { err ->
            SearchResponseUi(
                ok = false,
                error = friendlyError(err.message, "Search failed."),
                results = emptyList(),
                total = 0,
                page = 1,
                totalPages = 1,
                moreAvailable = false,
            )
        }
    }

    override suspend fun searchCustomUrl(
        url: String,
        query: String,
        name: String,
        saveSource: Boolean,
    ): SearchResponseUi = withContext(Dispatchers.IO) {
        runCatching {
            val resp = core.searchCustomUrl(url, query, name, saveSource).toUi()
            if (saveSource) _snapshot.value = core.snapshot().toUi()
            resp
        }.getOrElse { err ->
            SearchResponseUi(
                ok = false,
                error = friendlyError(err.message, "Unable to fetch feed."),
                results = emptyList(),
                total = 0,
                page = 1,
                totalPages = 1,
                moreAvailable = false,
            )
        }
    }

    override suspend fun getSearchHistory(): List<SearchHistoryUi> = withContext(Dispatchers.IO) {
        runCatching { core.getSearchHistory().map { it.toUi() } }.getOrDefault(emptyList())
    }

    override suspend fun addSearchHistory(query: String) = withContext(Dispatchers.IO) {
        runCatching { core.addSearchHistory(query) }
        Unit
    }

    override suspend fun removeSearchHistory(query: String) = withContext(Dispatchers.IO) {
        runCatching { core.removeSearchHistory(query) }
        Unit
    }

    override suspend fun clearSearchHistory() = withContext(Dispatchers.IO) {
        runCatching { core.clearSearchHistory() }
        Unit
    }

    override suspend fun createAndSeedTorrent(
        targetPath: String,
        name: String,
        trackers: List<String>,
        comment: String,
        pieceLength: Long,
        privateTorrent: Boolean,
        webSeeds: List<String>,
    ): TorrentBuildUi = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.createAndSeedTorrent(
                targetPath = targetPath,
                name = name,
                trackers = trackers,
                comment = comment,
                pieceLength = pieceLength.coerceAtLeast(0L).toULong(),
                `private` = privateTorrent,
                webSeeds = webSeeds,
            ).toUi()
            _snapshot.value = core.snapshot().toUi()
            res
        }.getOrElse {
            TorrentBuildUi(
                ok = false,
                error = it.message ?: "Unable to create torrent.",
                name = name,
                infoHash = "",
                magnet = "",
                torrentPath = "",
                totalSize = 0L,
                pieceLength = 0L,
                pieceCount = 0,
                fileCount = 0,
                files = emptyList(),
                trackers = trackers,
                comment = comment,
                privateTorrent = privateTorrent,
            )
        }
    }

    override suspend fun listUploads(): List<UploadRecordUi> = withContext(Dispatchers.IO) {
        runCatching { core.listUploads().map { it.toUi() } }.getOrDefault(emptyList())
    }

    override suspend fun removeUploads(ids: List<String>): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching { core.removeUploads(ids).toUi() }
            .getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to delete.") }
    }

    override suspend fun listHistory(
        query: String,
        category: String,
        status: String,
        sort: String,
    ): List<HistoryItemUi> = withContext(Dispatchers.IO) {
        runCatching { core.listHistory(query, category, status, sort).map { it.toUi() } }.getOrDefault(emptyList())
    }

    override suspend fun renameHistoryEntry(entryId: String, newName: String): ActionOutcome = withContext(Dispatchers.IO) {
        try {
            val res = core.renameHistoryEntry(entryId, newName).toUi()
            _snapshot.value = core.snapshot().toUi()
            res
        } catch (e: Exception) {
            ActionOutcome(ok = false, error = friendlyError(e.message, "Could not rename entry"))
        }
    }

    override suspend fun deleteHistoryItems(ids: List<String>): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.deleteHistoryItems(ids).toUi()
            _snapshot.value = core.snapshot().toUi()
            res
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to delete history.") }
    }

    override suspend fun deleteHistoryRange(hours: Long): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.deleteHistoryRange(hours).toUi()
            _snapshot.value = core.snapshot().toUi()
            res
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to clear history.") }
    }

    override suspend fun clearHistory(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.clearHistory().toUi()
            _snapshot.value = core.snapshot().toUi()
            res
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Unable to clear history.") }
    }

    override suspend fun pollRssNow(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.pollRssNow().toUi()
            _snapshot.value = core.snapshot().toUi()
            res
        }.getOrElse { ActionOutcome(ok = false, error = friendlyError(it.message, "Unable to refresh RSS.")) }
    }

    override suspend fun getLogs(): List<String> = withContext(Dispatchers.IO) {
        runCatching { core.getLogs().takeLast(100) }.getOrDefault(emptyList())
    }

    override suspend fun exportSettingsJson(): String = withContext(Dispatchers.IO) {
        runCatching { core.exportSettingsJson() }.getOrDefault("{}")
    }

    override suspend fun importSettingsJson(raw: String): ActionOutcome = withContext(Dispatchers.IO) {
        settingsMutex.withLock {
            runCatching {
                val res = core.importSettingsJson(raw).toUi()
                _snapshot.value = applySnapshotOverlays(core.snapshot().toUi())
                res
            }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Invalid backup data.") }
        }
    }

    override suspend fun exportE2eeBackup(passphrase: String): TextOutcome = withContext(Dispatchers.IO) {
        runCatching { core.exportE2eeBackup(passphrase).toUi() }
            .getOrElse { TextOutcome(ok = false, error = it.message ?: "Export failed.") }
    }

    override suspend fun importE2eeBackup(vaultJson: String, passphrase: String): ActionOutcome = withContext(Dispatchers.IO) {
        settingsMutex.withLock {
            runCatching {
                val res = core.importE2eeBackup(vaultJson, passphrase).toUi()
                _snapshot.value = applySnapshotOverlays(core.snapshot().toUi())
                res
            }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Restore failed.") }
        }
    }

    @Suppress("DEPRECATION")
    override suspend fun clearDownloadedFiles(): ActionOutcome = withContext(Dispatchers.IO) {
        try {
            val stateCanonical = File(stateDir).canonicalFile
            val dlPath = _snapshot.value.settings.downloadDir.ifBlank { defaultDownloadDir }
            val dlDir = File(dlPath).canonicalFile
            if (!dlDir.exists() || !dlDir.isDirectory) {
                return@withContext ActionOutcome(ok = true, message = "Download folder is already empty")
            }
            if (dlDir == stateCanonical ||
                stateCanonical.path.startsWith(dlDir.path + File.separator) ||
                dlDir.path.startsWith(stateCanonical.path + File.separator)
            ) {
                return@withContext ActionOutcome(ok = false, error = "Refused to clear app state directory")
            }
            val forbiddenTopLevel = listOfNotNull(
                android.os.Environment.getExternalStorageDirectory(),
                android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_DOWNLOADS),
                android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_DOCUMENTS),
                android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_DCIM),
                android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_MOVIES),
                android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_MUSIC),
                android.os.Environment.getExternalStoragePublicDirectory(android.os.Environment.DIRECTORY_PICTURES),
                appContext.filesDir,
                appContext.cacheDir,
                appContext.externalCacheDir,
            ).map { runCatching { it.canonicalPath.trimEnd('/') }.getOrDefault(it.absolutePath.trimEnd('/')) }.toSet()
            if (dlDir.path.trimEnd('/') in forbiddenTopLevel) {
                return@withContext ActionOutcome(ok = false, error = "Refused to clear a top-level shared storage folder")
            }
            val stateRoots = StorageRoots.stateRoots(appContext)
            var removed = 0
            val children = dlDir.listFiles().orEmpty()
            for (child in children) {
                if (child.name.startsWith(".kyoko")) continue
                val ok = com.kyoko.app.util.ContentFiles.safeDelete(
                    target = child,
                    protectedRoots = stateRoots,
                    forbiddenParents = stateRoots,
                )
                if (ok) removed++
            }
            _snapshot.value = readSnapshot()
            val msg = if (removed == 0) "No stored files to delete" else "Deleted $removed stored item${if (removed == 1) "" else "s"}"
            ActionOutcome(ok = true, message = msg, count = removed)
        } catch (e: Exception) {
            ActionOutcome(ok = false, error = friendlyError(e.message, "Could not clear downloaded files"))
        }
    }

    override suspend fun deleteAllUserData(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.deleteAllUserData().toUi()
            _snapshot.value = readSnapshot()
            res
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Delete failed.") }
    }

    override suspend fun panicWipe(): ActionOutcome = withContext(Dispatchers.IO) {
        runCatching {
            val res = core.panicWipe().toUi()
            com.kyoko.app.util.MediaExportHelper.wipeAllLocalCaches(appContext)
            _snapshot.value = readSnapshot()
            res
        }.getOrElse { ActionOutcome(ok = false, error = it.message ?: "Wipe failed.") }
    }

    override suspend fun generateQr(text: String): QrMatrixUi = withContext(Dispatchers.IO) {
        runCatching { core.generateQr(text).toUi() }
            .getOrElse { QrMatrixUi(size = 0, modules = emptyList()) }
    }

    override suspend fun shutdown() = withContext(Dispatchers.IO) {
        runCatching { core.clearListener() }
        runCatching { core.shutdown() }
        Unit
    }
}

internal fun extractConciseErrorCause(raw: String): String? {
    var detail = raw.trim()
    val colonIdx = detail.indexOf(':')
    if (colonIdx in 1..28) {
        val prefix = detail.substring(0, colonIdx).trim()
        if (!prefix.contains(' ') ||
            prefix.equals("Fetch failed", ignoreCase = true) ||
            prefix.equals("Read failed", ignoreCase = true)
        ) {
            detail = detail.substring(colonIdx + 1).trim()
        }
    }
    detail = detail.replace(
        Regex("""(?i)error sending request for url \([^)]*\)\s*:?\s*"""),
        "",
    ).trim()
    val wrapperPrefix = Regex("""(?i)^(client error \([^)]*\)|error trying to connect|tcp connect error)\s*:\s*""")
    while (true) {
        val next = detail.replace(wrapperPrefix, "").trim()
        if (next == detail) break
        detail = next
    }
    detail = detail.trim(':', ' ', '\n', '\r', '\t')
    if (detail.isEmpty()) return null
    return if (detail.length > 140) detail.take(137).trimEnd() + "..." else detail
}

internal fun friendlyError(raw: String?, fallback: String): String {
    val msg = raw?.trim().orEmpty()
    if (msg.isEmpty()) return fallback
    val low = msg.lowercase()
    val sourcePrefix = msg.substringBefore(":", "").trim().takeIf {
        it.isNotEmpty() && it.length <= 28 && !it.contains(' ') && msg.contains(':')
    }
    if ("ssrf" in low ||
        "blocked non-public" in low ||
        "blocked internal" in low ||
        "blocked localhost" in low ||
        "returned http " in low
    ) {
        return msg
    }
    val cause = extractConciseErrorCause(msg)
    return when {
        "timed out" in low || "timeout" in low ->
            if (sourcePrefix != null) {
                if (cause != null && !cause.equals("operation timed out", ignoreCase = true)) {
                    "$sourcePrefix timed out — $cause"
                } else {
                    "$sourcePrefix timed out — try switching to All or retry."
                }
            } else {
                if (cause != null && !cause.equals("operation timed out", ignoreCase = true)) {
                    "Request timed out — $cause"
                } else {
                    "Request timed out — please try again."
                }
            }
        "network is unreachable" in low ||
            "no route to host" in low ||
            ("no address associated" in low && sourcePrefix == null) ->
            "No internet connection — will work automatically when online."
        "invalid peer certificate" in low ||
            "unknownissuer" in low ||
            "certificate" in low ||
            "tls" in low ||
            "ssl" in low ->
            if (sourcePrefix != null) {
                if (cause != null) "$sourcePrefix network TLS error — $cause"
                else "$sourcePrefix network TLS error."
            } else {
                if (cause != null) "Network TLS error — $cause"
                else "Network TLS error."
            }
        "connection reset" in low ||
            "connection refused" in low ||
            "error sending request" in low ||
            "unknownhost" in low ||
            "failed to resolve" in low ||
            "dns error" in low ||
            "name or service not known" in low ||
            "nodename nor servname" in low ||
            "no address associated" in low ->
            if (sourcePrefix != null) {
                if (cause != null) "$sourcePrefix is unreachable — $cause"
                else "$sourcePrefix is unreachable or blocked on this network — try All sources, DoH, or VPN."
            } else {
                if (cause != null) "Source unreachable — $cause"
                else "Source unreachable or blocked on this network — try All sources, DoH, or VPN."
            }
        else -> msg
    }
}

private fun ActionResult.toUi() = ActionOutcome(
    ok = ok,
    error = if (ok) error else friendlyError(error, "Action failed."),
    message = message,
    count = count.toInt(),
    valueFlag = valueFlag,
)

private fun TextResult.toUi() = TextOutcome(ok = ok, text = text, error = error)

private fun EngineStatsInfo.toUi() = EngineStatsUi(
    engine = engine,
    dhtNodes = dhtNodes.toLong(),
    dhtNodesV6 = dhtNodesV6.toLong(),
    dhtOutstanding = dhtOutstanding.toLong(),
    hasIncomingConnections = hasIncomingConnections,
    upnpEnabled = upnpEnabled,
    natpmpEnabled = natpmpEnabled,
    announceAllEnabled = announceAllEnabled,
    listenPort = listenPort.toInt(),
    uptimeSeconds = uptimeSeconds.toLong(),
    fetchedBytes = fetchedBytes.toLong(),
    uploadedBytes = uploadedBytes.toLong(),
)

private fun JobSummary.toUi() = JobUi(
    id = id,
    name = name,
    category = category,
    status = status,
    doneBytes = doneBytes.toLong(),
    totalBytes = totalBytes.toLong(),
    pct = pct,
    dlSpeed = dlSpeed.toLong(),
    ulSpeed = ulSpeed.toLong(),
    dlLimit = dlLimit,
    ulLimit = ulLimit,
    sequential = sequential,
    superSeeding = superSeeding,
    peers = peers.toInt(),
    seeders = seeders.toInt(),
    ratio = ratio,
    etaSeconds = etaSeconds?.toLong(),
    infoHash = infoHash,
    magnet = magnet,
    jobDir = jobDir,
    note = note,
    fileCount = fileCount.toInt(),
    createdAt = createdAt,
    malwareDetected = malwareDetected,
    malwareReason = malwareReason,
)

private fun FileEntry.toUi() = FileUi(
    index = index.toInt(),
    rel = rel,
    full = full,
    size = size.toLong(),
    done = done.toLong(),
    pct = pct,
    selected = selected,
)

private fun PeerEntry.toUi() = PeerUi(
    ip = ip,
    client = client,
    state = state,
    connKind = connKind,
    fetchedBytes = fetchedBytes.toLong(),
    uploadedBytes = uploadedBytes.toLong(),
    pieces = pieces.toInt(),
)

private fun JobDetails.toUi() = JobDetailsUi(
    ok = ok,
    error = error,
    id = id,
    name = name,
    status = status,
    category = category,
    dlLimit = dlLimit,
    ulLimit = ulLimit,
    sequential = sequential,
    superSeeding = superSeeding,
    infoHash = infoHash,
    magnet = magnet,
    jobDir = jobDir,
    pieceLength = pieceLength.toLong(),
    numPieces = numPieces.toInt(),
    havePieces = havePieces.toInt(),
    files = files.map { it.toUi() },
    peers = peers.map { it.toUi() },
    trackers = trackers,
)

private fun SearchResultItem.toUi() = SearchResultUi(
    name = name,
    magnet = magnet,
    infoHash = infoHash,
    sizeBytes = sizeBytes.toLong(),
    seeders = seeders.toInt(),
    leechers = leechers.toInt(),
    source = source,
    category = category,
)

private fun SearchResponse.toUi() = SearchResponseUi(
    ok = ok,
    error = if (ok) error else friendlyError(error, "Search failed."),
    results = results.map { it.toUi() },
    total = total.toInt(),
    page = page.toInt(),
    totalPages = totalPages.toInt(),
    moreAvailable = moreAvailable,
)

private fun SearchHistoryEntry.toUi() = SearchHistoryUi(query = query, ts = ts)

private fun SecurityFinding.toUi() = SecurityFindingUi(file = file, severity = severity, reason = reason)

private fun SecurityScanResult.toUi() = SecurityScanUi(
    ok = ok,
    error = error,
    name = name,
    path = path,
    filesScanned = filesScanned.toInt(),
    risk = risk,
    safe = safe,
    findings = findings.map { it.toUi() },
    sha512 = sha512,
    signatureShort = signatureShort,
)

private fun ZipBundleResult.toUi() = ZipBundleUi(
    ok = ok,
    error = error,
    zipPath = zipPath,
    filename = filename,
    filesCount = filesCount.toInt(),
    size = size.toLong(),
)

private fun TorrentBuildResult.toUi() = TorrentBuildUi(
    ok = ok,
    error = error,
    name = name,
    infoHash = infoHash,
    magnet = magnet,
    torrentPath = torrentPath,
    totalSize = totalSize.toLong(),
    pieceLength = pieceLength.toLong(),
    pieceCount = pieceCount.toLong(),
    fileCount = fileCount.toLong(),
    files = files,
    trackers = trackers,
    comment = comment,
    privateTorrent = `private`,
)

private fun UploadRecord.toUi() = UploadRecordUi(
    id = id,
    name = name,
    infoHash = infoHash,
    magnet = magnet,
    torrentPath = torrentPath,
    targetPath = targetPath,
    totalSize = totalSize.toLong(),
    pieceLength = pieceLength.toLong(),
    pieceCount = pieceCount.toLong(),
    fileCount = fileCount.toLong(),
    files = files,
    trackers = trackers,
    comment = comment,
    privateTorrent = `private`,
    createdAt = createdAt,
    jobId = jobId,
)

private fun HistoryItem.toUi() = HistoryItemUi(
    id = id,
    name = name,
    category = category,
    status = status,
    totalBytes = totalBytes.toLong(),
    doneBytes = doneBytes.toLong(),
    infoHash = infoHash,
    magnet = magnet,
    jobDir = jobDir,
    addedAt = addedAt,
    finishedAt = finishedAt,
    note = note,
)

private fun QrMatrix.toUi() = QrMatrixUi(size = size.toInt(), modules = modules)

private fun AppSettings.toUi() = AppSettingsUi(
    downloadDir = downloadDir,
    theme = theme,
    uiFont = uiFont,
    timeFormat = timeFormat,
    cardDetailLevel = cardDetailLevel,
    showSavedPathOnCards = showSavedPathOnCards,
    showSaveToDeviceBtn = showSaveToDeviceBtn,
    searchSourceDefault = searchSourceDefault,
    minSeedersDefault = minSeedersDefault,
    keepRunningInBackground = keepRunningInBackground,
    batterySaverThrottle = batterySaverThrottle,
    meteredThrottle = meteredThrottle,
    sequential = sequential,
    startPaused = startPaused,
    firstLastPiece = firstLastPiece,
    autoRecheckMissing = autoRecheckMissing,
    maxParallel = maxParallel.toInt(),
    saveDeviceZipMode = saveDeviceZipMode,
    zipCompressionLevel = zipCompressionLevel,
    autoCleanupTempZips = autoCleanupTempZips,
    seedRatio = seedRatio,
    seedTime = seedTime.toInt(),
    rssPollMinutes = rssPollMinutes.toInt(),
    dlLimit = dlLimit,
    ulLimit = ulLimit,
    dlUlLimit = dlUlLimit,
    maxStorageLimit = maxStorageLimit,
    dailyDataLimit = dailyDataLimit,
    minBatteryPercent = minBatteryPercent.toInt(),
    altSpeedEnabled = altSpeedEnabled,
    altDlLimit = altDlLimit,
    altUlLimit = altUlLimit,
    altScheduleEnabled = altScheduleEnabled,
    altScheduleStart = altScheduleStart,
    altScheduleEnd = altScheduleEnd,
    btPort = btPort.toInt(),
    maxPeers = maxPeers,
    enableDht = enableDht,
    enableDht6 = enableDht6,
    enablePex = enablePex,
    enableLpd = enableLpd,
    enableUpnp = enableUpnp,
    enableNatpmp = enableNatpmp,
    announceToAllTrackers = announceToAllTrackers,
    requireCrypto = requireCrypto,
    proxyUrl = proxyUrl,
    anonymousMode = anonymousMode,
    privacyMaskIp = privacyMaskIp,
    privacyKillSwitch = privacyKillSwitch,
    torSocks5Proxy = torSocks5Proxy,
    disableDhtAnon = disableDhtAnon,
    disableLpdPexAnon = disableLpdPexAnon,
    dohEnabled = dohEnabled,
    allowLanIndexers = allowLanIndexers,
    allowLoopbackIndexers = allowLoopbackIndexers,
    ipBlocklistEnabled = ipBlocklistEnabled,
    diskCacheMb = diskCacheMb.toInt(),
    fileAllocation = fileAllocation,
    saveMetadata = saveMetadata,
    checkIntegrity = checkIntegrity,
    allowOverwrite = allowOverwrite,
    connectTimeout = connectTimeout.toInt(),
    trackerTimeout = trackerTimeout.toInt(),
    notifyOnComplete = notifyOnComplete,
    notifyOnError = notifyOnError,
    notifyOnUpload = notifyOnUpload,
    notifyToasts = notifyToasts,
    notifyBrowserDesktop = notifyBrowserDesktop,
    notifyBadge = notifyBadge,
    notifySound = notifySound,
    hapticsEnabled = hapticsEnabled,
    ephemeralMode = ephemeralMode,
    dedupeDownloads = dedupeDownloads,
    safeSearch = safeSearch,
    securityProtectionLevel = securityProtectionLevel,
    malwareGuard = malwareGuard,
    malwareMagicScan = malwareMagicScan,
    autoUpdateCheck = autoUpdateCheck,
    categories = categories,
    autoCatRules = autoCatRules.map { AutoCatRuleUi(it.ext, it.category) },
    customSearchUrls = customSearchUrls.map { CustomSearchSourceUi(it.id, it.name, it.url) },
    rssFeeds = rssFeeds.map { RssFeedUi(it.id, it.url, it.category, it.filterRegex, it.enabled) },
)

private fun EngineSnapshot.toUi() = EngineSnapshotUi(
    workDir = workDir,
    maxParallel = maxParallel.toInt(),
    speedLimit = speedLimit,
    ulLimit = ulLimit,
    altSpeedEnabled = altSpeedEnabled,
    batterySaverActive = batterySaverActive,
    meteredActive = meteredActive,
    sequential = sequential,
    trackerCount = trackerCount.toInt(),
    vmFree = vmFree.toLong(),
    storageUsed = storageUsed.toLong(),
    storageLimitBytes = storageLimitBytes.toLong(),
    dailyDataUsed = dailyDataUsed.toLong(),
    dailyDataLimitBytes = dailyDataLimitBytes.toLong(),
    lowBatteryPaused = lowBatteryPaused,
    historyCount = historyCount.toInt(),
    aggDl = aggDl.toLong(),
    aggUl = aggUl.toLong(),
    peakDl = peakDl.toLong(),
    sessionBytes = sessionBytes.toLong(),
    activeCnt = activeCnt.toInt(),
    queuedCnt = queuedCnt.toInt(),
    doneCnt = doneCnt.toInt(),
    pausedCnt = pausedCnt.toInt(),
    errorCnt = errorCnt.toInt(),
    sparkline = sparkline.map { it.toLong() },
    ulSparkline = ulSparkline.map { it.toLong() },
    jobs = jobs.map { it.toUi() },
    settings = settings.toUi(),
)

private fun AppSettingsUi.toNative() = AppSettings(
    downloadDir = downloadDir,
    theme = theme,
    uiFont = uiFont,
    timeFormat = timeFormat,
    cardDetailLevel = cardDetailLevel,
    showSavedPathOnCards = showSavedPathOnCards,
    showSaveToDeviceBtn = showSaveToDeviceBtn,
    searchSourceDefault = searchSourceDefault,
    minSeedersDefault = minSeedersDefault,
    keepRunningInBackground = keepRunningInBackground,
    batterySaverThrottle = batterySaverThrottle,
    meteredThrottle = meteredThrottle,
    sequential = sequential,
    startPaused = startPaused,
    firstLastPiece = firstLastPiece,
    autoRecheckMissing = autoRecheckMissing,
    maxParallel = maxParallel.coerceIn(1, 32).toUInt(),
    saveDeviceZipMode = saveDeviceZipMode,
    zipCompressionLevel = zipCompressionLevel,
    autoCleanupTempZips = autoCleanupTempZips,
    seedRatio = seedRatio,
    seedTime = seedTime.coerceAtLeast(0).toUInt(),
    rssPollMinutes = rssPollMinutes.coerceIn(1, 1440).toUInt(),
    dlLimit = dlLimit,
    ulLimit = ulLimit,
    dlUlLimit = dlUlLimit,
    maxStorageLimit = maxStorageLimit,
    dailyDataLimit = dailyDataLimit,
    minBatteryPercent = minBatteryPercent.coerceIn(0, 20).toUInt(),
    altSpeedEnabled = altSpeedEnabled,
    altDlLimit = altDlLimit,
    altUlLimit = altUlLimit,
    altScheduleEnabled = altScheduleEnabled,
    altScheduleStart = altScheduleStart,
    altScheduleEnd = altScheduleEnd,
    btPort = btPort.coerceIn(1024, 65535).toUShort(),
    maxPeers = maxPeers,
    enableDht = enableDht,
    enableDht6 = enableDht6,
    enablePex = enablePex,
    enableLpd = enableLpd,
    enableUpnp = enableUpnp,
    enableNatpmp = enableNatpmp,
    announceToAllTrackers = announceToAllTrackers,
    requireCrypto = requireCrypto,
    proxyUrl = proxyUrl,
    anonymousMode = anonymousMode,
    privacyMaskIp = privacyMaskIp,
    privacyKillSwitch = privacyKillSwitch,
    torSocks5Proxy = torSocks5Proxy,
    disableDhtAnon = disableDhtAnon,
    disableLpdPexAnon = disableLpdPexAnon,
    dohEnabled = dohEnabled,
    allowLanIndexers = allowLanIndexers,
    allowLoopbackIndexers = allowLoopbackIndexers,
    ipBlocklistEnabled = ipBlocklistEnabled,
    diskCacheMb = diskCacheMb.coerceAtLeast(8).toUInt(),
    fileAllocation = fileAllocation,
    saveMetadata = saveMetadata,
    checkIntegrity = checkIntegrity,
    allowOverwrite = allowOverwrite,
    connectTimeout = connectTimeout.coerceIn(3, 120).toUInt(),
    trackerTimeout = trackerTimeout.coerceIn(3, 120).toUInt(),
    notifyOnComplete = notifyOnComplete,
    notifyOnError = notifyOnError,
    notifyOnUpload = notifyOnUpload,
    notifyToasts = notifyToasts,
    notifyBrowserDesktop = notifyBrowserDesktop,
    notifyBadge = notifyBadge,
    notifySound = notifySound,
    hapticsEnabled = hapticsEnabled,
    ephemeralMode = ephemeralMode,
    dedupeDownloads = dedupeDownloads,
    safeSearch = safeSearch,
    securityProtectionLevel = securityProtectionLevel,
    malwareGuard = malwareGuard,
    malwareMagicScan = malwareMagicScan,
    autoUpdateCheck = autoUpdateCheck,
    categories = categories,
    autoCatRules = autoCatRules.map { AutoCatRule(it.ext, it.category) },
    customSearchUrls = customSearchUrls.map { CustomSearchSource(it.id, it.name, it.url) },
    rssFeeds = rssFeeds.map { RssFeed(it.id, it.url, it.category, it.filterRegex, it.enabled) },
)
