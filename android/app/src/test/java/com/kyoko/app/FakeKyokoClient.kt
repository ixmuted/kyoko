package com.kyoko.app

import com.kyoko.app.engine.ActionOutcome
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.engine.EngineEvent
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.engine.FileUi
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.HistoryPageUi
import com.kyoko.app.engine.JobDetailsUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.PeerUi
import com.kyoko.app.engine.QrMatrixUi
import com.kyoko.app.engine.SearchHistoryUi
import com.kyoko.app.engine.SearchResponseUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.engine.SecurityScanUi
import com.kyoko.app.engine.TextOutcome
import com.kyoko.app.engine.TorrentBuildUi
import com.kyoko.app.engine.UploadPageUi
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.engine.ZipBundleUi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

class FakeKyokoClient(
    theme: String = "dark",
    fontPreset: String = "editorial",
    emptyQueue: Boolean = false,
) : KyokoEngineClient {

    private val defaultJobs = if (emptyQueue) emptyList() else listOf(
        JobUi(
            id = "ky_ubuntu",
            name = "Ubuntu 24.04.2 LTS Desktop (amd64)",
            category = "Software",
            status = "downloading",
            doneBytes = 3_420_000_000L,
            totalBytes = 5_850_000_000L,
            pct = 58.5,
            dlSpeed = 14_800_000L,
            ulSpeed = 1_450_000L,
            dlLimit = "0",
            ulLimit = "0",
            sequential = true,
            superSeeding = false,
            peers = 48,
            seeders = 34,
            ratio = 0.24,
            etaSeconds = 164L,
            infoHash = "2c6b6858d61da9543d4231a71db4b1c9264b0685",
            magnet = "magnet:?xt=urn:btih:2c6b6858d61da9543d4231a71db4b1c9264b0685&dn=Ubuntu+24.04.2+LTS",
            jobDir = "/storage/emulated/0/Download/Kyoko/Ubuntu-24.04",
            note = "",
            fileCount = 3,
            createdAt = 1734700000L,
        ),
        JobUi(
            id = "ky_arch",
            name = "Arch Linux 2026.12 Dual ISO",
            category = "Software",
            status = "seeding",
            doneBytes = 1_180_000_000L,
            totalBytes = 1_180_000_000L,
            pct = 100.0,
            dlSpeed = 0L,
            ulSpeed = 2_820_000L,
            dlLimit = "0",
            ulLimit = "0",
            sequential = false,
            superSeeding = true,
            peers = 19,
            seeders = 19,
            ratio = 2.41,
            etaSeconds = null,
            infoHash = "9a4f61cb77f1d980c20fa08b5324e1e2c52b1d70",
            magnet = "magnet:?xt=urn:btih:9a4f61cb77f1d980c20fa08b5324e1e2c52b1d70&dn=Arch+Linux",
            jobDir = "/storage/emulated/0/Download/Kyoko/ArchLinux",
            note = "Verified ISO",
            fileCount = 2,
            createdAt = 1734692000L,
        ),
        JobUi(
            id = "ky_audio",
            name = "Classical Piano Anthology FLAC (24-bit)",
            category = "Audio",
            status = "paused",
            doneBytes = 410_000_000L,
            totalBytes = 1_640_000_000L,
            pct = 25.0,
            dlSpeed = 0L,
            ulSpeed = 0L,
            dlLimit = "0",
            ulLimit = "0",
            sequential = false,
            superSeeding = false,
            peers = 0,
            seeders = 7,
            ratio = 0.05,
            etaSeconds = null,
            infoHash = "f81e2c9b3720abcc74aa21d120a8037a8991ef11",
            magnet = "magnet:?xt=urn:btih:f81e2c9b3720abcc74aa21d120a8037a8991ef11&dn=Piano+FLAC",
            jobDir = "/storage/emulated/0/Download/Kyoko/PianoFLAC",
            note = "",
            fileCount = 14,
            createdAt = 1734680000L,
        ),
    )

    private val initialSnapshot = EngineSnapshotUi(
        workDir = "/storage/emulated/0/Download/Kyoko",
        maxParallel = 4,
        speedLimit = "0",
        ulLimit = "0",
        altSpeedEnabled = false,
        batterySaverActive = false,
        meteredActive = false,
        sequential = false,
        trackerCount = 6,
        vmFree = 42_500_000_000L,
        storageUsed = 5_010_000_000L,
        historyCount = 2,
        aggDl = if (emptyQueue) 0L else 14_800_000L,
        aggUl = if (emptyQueue) 0L else 4_270_000L,
        peakDl = if (emptyQueue) 0L else 21_400_000L,
        sessionBytes = if (emptyQueue) 0L else 3_840_000_000L,
        activeCnt = if (emptyQueue) 0 else 1,
        queuedCnt = 0,
        doneCnt = if (emptyQueue) 0 else 1,
        pausedCnt = if (emptyQueue) 0 else 1,
        errorCnt = 0,
        sparkline = if (emptyQueue) listOf(0L, 0L) else listOf(
            2_100_000L, 4_800_000L, 9_200_000L, 12_400_000L, 11_100_000L,
            15_800_000L, 18_900_000L, 17_200_000L, 21_400_000L, 16_000_000L,
            14_300_000L, 14_800_000L,
        ),
        ulSparkline = if (emptyQueue) listOf(0L, 0L) else listOf(
            900_000L, 1_400_000L, 2_200_000L, 2_800_000L, 3_600_000L,
            3_900_000L, 4_400_000L, 4_100_000L, 4_800_000L, 4_300_000L,
            4_100_000L, 4_270_000L,
        ),
        jobs = defaultJobs,
        settings = AppSettingsUi(
            downloadDir = "/storage/emulated/0/Download/Kyoko",
            theme = theme,
            uiFont = fontPreset,
        ),
    )

    private val _snapshot = MutableStateFlow(initialSnapshot)
    override val snapshot: StateFlow<EngineSnapshotUi> = _snapshot
    private val _events = MutableSharedFlow<EngineEvent>()
    override val events: Flow<EngineEvent> = _events

    fun seedCategories(
        categories: List<String>,
        rules: List<com.kyoko.app.engine.AutoCatRuleUi> = emptyList(),
    ) {
        _snapshot.value = _snapshot.value.copy(
            settings = _snapshot.value.settings.copy(
                categories = categories,
                autoCatRules = rules,
            ),
        )
    }

    override suspend fun refreshSnapshot() {}
    override suspend fun getEngineStats() = EngineStatsUi(
        engine = "Kyoko",
        dhtNodes = 312L,
        dhtNodesV6 = 68L,
        dhtOutstanding = 4L,
        hasIncomingConnections = true,
        upnpEnabled = true,
        natpmpEnabled = true,
        announceAllEnabled = true,
        listenPort = 6881,
        uptimeSeconds = 4120L,
        fetchedBytes = 3_840_000_000L,
        uploadedBytes = 940_000_000L,
    )

    override suspend fun setPowerNetworkState(batterySaver: Boolean, metered: Boolean) {
        _snapshot.value = _snapshot.value.copy(batterySaverActive = batterySaver, meteredActive = metered)
    }

    override suspend fun updateSettings(next: AppSettingsUi, restartEngine: Boolean): ActionOutcome {
        _snapshot.value = _snapshot.value.copy(settings = next)
        return ActionOutcome(ok = true, message = "Updated")
    }

    override suspend fun resetSettings(): AppSettingsUi = AppSettingsUi()
    override suspend fun addBatch(rawText: String, torrentBytesList: List<ByteArray>, category: String, startPaused: Boolean) =
        ActionOutcome(ok = true, message = "Added to queue", count = 1)
    override suspend fun pauseJob(jobId: String) = ActionOutcome(ok = true, message = "Paused")
    override suspend fun resumeJob(jobId: String) = ActionOutcome(ok = true, message = "Resumed")
    override suspend fun pauseAll() = ActionOutcome(ok = true, message = "Paused all")
    override suspend fun resumeAll() = ActionOutcome(ok = true, message = "Resumed all")
    override suspend fun removeJob(jobId: String, deleteFiles: Boolean) = ActionOutcome(ok = true, message = "Removed")
    override suspend fun clearFinished() = ActionOutcome(ok = true, message = "Cleared")
    override suspend fun bulkAction(subAction: String, jobIds: List<String>, deleteFiles: Boolean) = ActionOutcome(ok = true, message = "Done")
    override suspend fun moveJob(jobId: String, direction: String) = ActionOutcome(ok = true, message = "Moved")
    override suspend fun forceStart(jobId: String) = ActionOutcome(ok = true, message = "Force started")
    override suspend fun recheck(jobId: String) = ActionOutcome(ok = true, message = "Rechecking")
    override suspend fun forceReannounce(jobId: String) = ActionOutcome(ok = true, message = "Reannounced")
    override suspend fun toggleSuperSeeding(jobId: String) = ActionOutcome(ok = true, message = "Toggled super-seed")
    override suspend fun setSeedingForHash(infoHash: String, enable: Boolean) = ActionOutcome(
        ok = true,
        message = if (enable) "Seeding started" else "Seeding stopped",
    )
    override suspend fun selectFiles(jobId: String, indices: List<Int>) = ActionOutcome(ok = true, message = "Updated selection")
    override suspend fun addTrackers(jobId: String, trackersRaw: String) = ActionOutcome(ok = true, message = "Trackers appended")

    override suspend fun getJobDetails(jobId: String) = JobDetailsUi(
        ok = true,
        id = jobId,
        name = "Ubuntu 24.04.2 LTS Desktop (amd64)",
        status = "downloading",
        infoHash = "2c6b6858d61da9543d4231a71db4b1c9264b0685",
        magnet = "magnet:?xt=urn:btih:2c6b6858d61da9543d4231a71db4b1c9264b0685",
        jobDir = "/storage/emulated/0/Download/Kyoko/Ubuntu-24.04",
        pieceLength = 1_048_576L,
        numPieces = 5579,
        havePieces = 3260,
        files = listOf(
            FileUi(0, "ubuntu-24.04.2-desktop-amd64.iso", "/storage/.../ubuntu.iso", 5_848_000_000L, 3_418_000_000L, 58.4, true),
            FileUi(1, "SHA256SUMS", "/storage/.../SHA256SUMS", 1024L, 1024L, 100.0, true),
            FileUi(2, "SHA256SUMS.gpg", "/storage/.../SHA256SUMS.gpg", 833L, 833L, 100.0, true),
        ),
        peers = listOf(
            PeerUi("185.125.190.44:51413", "qBittorrent/5.0.1", "live", "uTP", 420_000_000L, 42_000_000L, 400),
            PeerUi("140.211.166.134:6881", "Transmission/4.0.6", "live", "TCP", 310_000_000L, 18_500_000L, 295),
        ),
        trackers = listOf(
            "https://torrent.ubuntu.com/announce",
            "https://ipv6.torrent.ubuntu.com/announce",
            "udp://tracker.opentrackr.org:1337/announce",
        ),
    )

    override suspend fun scanJobSecurity(jobId: String) = SecurityScanUi(
        ok = true,
        name = "Ubuntu 24.04.2 LTS",
        path = "/storage/emulated/0/Download/Kyoko/Ubuntu-24.04",
        filesScanned = 3,
        risk = "low",
        safe = true,
        signatureShort = "9b2a4d8f...e71c03",
    )

    override suspend fun zipPaths(paths: List<String>, archiveName: String) = ZipBundleUi(ok = true, filename = "$archiveName.zip")

    override suspend fun searchTorrents(query: String, source: String, sortBy: String, minSeeders: Int, page: Int, pageSize: Int) =
        SearchResponseUi(
            ok = true,
            total = 2,
            page = 1,
            totalPages = 1,
            results = listOf(
                SearchResultUi("Debian 13.0 NetInst ISO (amd64)", "magnet:?xt=urn:btih:1111111111111111111111111111111111111111", "1111111111111111111111111111111111111111", 672_000_000L, 184, 12, "distrowatch", "Software"),
                SearchResultUi("Blender 4.3 Open Movie Studio Pack", "magnet:?xt=urn:btih:2222222222222222222222222222222222222222", "2222222222222222222222222222222222222222", 1_940_000_000L, 92, 6, "archive", "Video"),
            ),
        )

    override suspend fun searchCustomUrl(url: String, query: String, name: String, saveSource: Boolean) = SearchResponseUi(ok = true)
    override suspend fun getSearchHistory() = listOf(SearchHistoryUi("ubuntu", 1734700000L))
    override suspend fun addSearchHistory(query: String) {}
    override suspend fun removeSearchHistory(query: String) {}
    override suspend fun clearSearchHistory() {}
    override suspend fun createAndSeedTorrent(targetPath: String, name: String, trackers: List<String>, comment: String, pieceLength: Long, privateTorrent: Boolean, webSeeds: List<String>) =
        TorrentBuildUi(ok = true, name = name.ifBlank { "SharedBundle" })

    override suspend fun listUploads() = listOf(
        UploadRecordUi(
            id = "up_demo",
            name = "Kyoko-Sample-Dataset-v2",
            infoHash = "7c8e91ab0023c1f2e3a4b5c6d7e8f9a0b1c2d3e4",
            magnet = "magnet:?xt=urn:btih:7c8e91ab0023c1f2e3a4b5c6d7e8f9a0b1c2d3e4&dn=Kyoko-Sample-Dataset-v2",
            torrentPath = "/tmp/kyoko.torrent",
            targetPath = "/storage/emulated/0/Documents/Dataset-v2",
            totalSize = 842_000_000L,
            pieceLength = 1_048_576L,
            pieceCount = 803L,
            fileCount = 12L,
            files = listOf("README.md", "dataset/part-000.parquet"),
            trackers = listOf("udp://tracker.opentrackr.org:1337/announce"),
            comment = "Created in Kyoko Android",
            privateTorrent = false,
            createdAt = 1734690000L,
            jobId = "ky_arch",
        ),
    )

    override suspend fun removeUploads(ids: List<String>) = ActionOutcome(ok = true, message = "Removed")

    override suspend fun listUploadsPage(query: String, offset: Int, limit: Int): UploadPageUi {
        val q = query.trim().lowercase()
        val matched = listUploads().filter { q.isEmpty() || it.name.lowercase().contains(q) || it.infoHash.lowercase().contains(q) }
        val off = offset.coerceIn(0, matched.size)
        val end = (off + limit.coerceIn(1, 100)).coerceAtMost(matched.size)
        return UploadPageUi(items = matched.subList(off, end), total = matched.size, offset = off, hasMore = end < matched.size)
    }

    override suspend fun listHistoryPage(query: String, category: String, status: String, sort: String, offset: Int, limit: Int): HistoryPageUi {
        val q = query.trim().lowercase()
        val all = listHistory(query, category, status, sort)
        val matched = all.filter { h ->
            val catOk = category == "all" || category.isBlank() || h.category.equals(category, ignoreCase = true)
            val stOk = status == "*" || ((status == "all" || status.isBlank()) && !h.status.equals("bookmarked", ignoreCase = true)) || h.status.equals(status, ignoreCase = true)
            catOk && stOk && (q.isEmpty() || h.name.lowercase().contains(q) || h.infoHash.lowercase().contains(q))
        }
        val off = offset.coerceIn(0, matched.size)
        val end = (off + limit.coerceIn(1, 100)).coerceAtMost(matched.size)
        return HistoryPageUi(
            items = matched.subList(off, end),
            total = matched.size,
            offset = off,
            hasMore = end < matched.size,
            historyCount = all.count { !it.status.equals("bookmarked", ignoreCase = true) },
            bookmarkCount = all.count { it.status.equals("bookmarked", ignoreCase = true) },
        )
    }

    override suspend fun listHistory(query: String, category: String, status: String, sort: String) = listOf(
        HistoryItemUi(
            id = "h_1",
            name = "Fedora 42 Workstation Live x86_64",
            category = "Software",
            status = "complete",
            totalBytes = 2_410_000_000L,
            doneBytes = 2_410_000_000L,
            infoHash = "3b7c8a91e042f1234567890abcdef1234567890a",
            magnet = "magnet:?xt=urn:btih:3b7c8a91e042f1234567890abcdef1234567890a&dn=Fedora+42",
            jobDir = "/storage/emulated/0/Download/Kyoko/Fedora42",
            addedAt = 1734650000L,
            finishedAt = 1734660000L,
            note = "",
        ),
        HistoryItemUi(
            id = "h_2",
            name = "Creative Commons 4K Timelapse Reel",
            category = "Video",
            status = "complete",
            totalBytes = 4_850_000_000L,
            doneBytes = 4_850_000_000L,
            infoHash = "4c8d9b02f15302345678901bcdef2345678901ab",
            magnet = "magnet:?xt=urn:btih:4c8d9b02f15302345678901bcdef2345678901ab&dn=4K+Timelapse",
            jobDir = "/storage/emulated/0/Download/Kyoko/Timelapse4K",
            addedAt = 1734600000L,
            finishedAt = 1734615000L,
            note = "",
        ),
    )

    override suspend fun toggleBookmark(
        name: String,
        magnet: String,
        infoHash: String,
        sizeBytes: Long,
        category: String,
        source: String,
    ) = ActionOutcome(ok = true, message = "Bookmarked")

    override suspend fun renameHistoryEntry(entryId: String, newName: String) = ActionOutcome(ok = true, message = "Renamed")
    override suspend fun deleteHistoryItems(ids: List<String>) = ActionOutcome(ok = true, message = "Deleted")
    override suspend fun deleteHistoryRange(hours: Long) = ActionOutcome(ok = true, message = "Cleared")
    override suspend fun clearHistory() = ActionOutcome(ok = true, message = "Cleared")
    override suspend fun pollRssNow() = ActionOutcome(ok = true, message = "Polled 0 feeds")
    override suspend fun getLogs() = listOf("[info] Kyoko engine initialized")
    override suspend fun exportSettingsJson() = "{\"theme\":\"dark\",\"ui_font\":\"editorial\"}"
    override suspend fun importSettingsJson(raw: String) = ActionOutcome(ok = true, message = "Imported")
    override suspend fun exportE2eeBackup(passphrase: String) = TextOutcome(ok = true, text = "{\"format\":\"KYOKO-E2EE-VAULT-1\"}")
    override suspend fun importE2eeBackup(vaultJson: String, passphrase: String) = ActionOutcome(ok = true, message = "Vault decrypted")
    override suspend fun clearDownloadedFiles() = ActionOutcome(ok = true, message = "Cleared stored files")
    override suspend fun deleteAllUserData() = ActionOutcome(ok = true, message = "Deleted all user data")
    override suspend fun panicWipe() = ActionOutcome(ok = true, message = "Wiped traces")
    override suspend fun verifyThreatApiKey(provider: String, apiKey: String) =
        ActionOutcome(ok = true, message = "Verified")
    override suspend fun generateQr(text: String) = QrMatrixUi(size = 0, modules = emptyList())
    override suspend fun shutdown() {}
}
