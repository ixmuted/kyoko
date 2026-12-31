package com.kyoko.app.engine

import androidx.compose.runtime.Immutable
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.StateFlow

@Immutable
data class CustomSearchSourceUi(
    val id: String = "",
    val name: String = "",
    val url: String = "",
)

@Immutable
data class RssFeedUi(
    val id: String = "",
    val url: String = "",
    val category: String = "",
    val filterRegex: String = "",
    val enabled: Boolean = true,
)

@Immutable
data class AutoCatRuleUi(
    val ext: String = "",
    val category: String = "",
)

@Immutable
data class AppSettingsUi(
    val downloadDir: String = "",
    val theme: String = "system",
    val uiFont: String = "editorial",
    val timeFormat: String = "12h",
    val cardDetailLevel: String = "balanced",
    val showSavedPathOnCards: Boolean = false,
    val showSaveToDeviceBtn: String = "auto",
    val searchSourceDefault: String = "all",
    val minSeedersDefault: Int = 0,
    val keepRunningInBackground: Boolean = true,
    val batterySaverThrottle: Boolean = true,
    val meteredThrottle: Boolean = true,
    val sequential: Boolean = false,
    val startPaused: Boolean = false,
    val firstLastPiece: Boolean = false,
    val autoRecheckMissing: Boolean = true,
    val maxParallel: Int = 4,
    val saveDeviceZipMode: String = "multi_only",
    val zipCompressionLevel: String = "store",
    val autoCleanupTempZips: Boolean = true,
    val seedRatio: Double = 0.0,
    val seedTime: Int = 360,
    val rssPollMinutes: Int = 15,
    val dlLimit: String = "0",
    val ulLimit: String = "0",
    val dlUlLimit: String = "64K",
    val maxStorageLimit: String = "0",
    val dailyDataLimit: String = "0",
    val minBatteryPercent: Int = 5,
    val altSpeedEnabled: Boolean = false,
    val altDlLimit: String = "2M",
    val altUlLimit: String = "512K",
    val altScheduleEnabled: Boolean = false,
    val altScheduleStart: String = "09:00",
    val altScheduleEnd: String = "23:00",
    val btPort: Int = 6881,
    val maxPeers: String = "auto",
    val enableDht: Boolean = true,
    val enableDht6: Boolean = true,
    val enablePex: Boolean = true,
    val enableLpd: Boolean = true,
    val enableUpnp: Boolean = true,
    val enableNatpmp: Boolean = true,
    val enableUtp: Boolean = true,
    val announceToAllTrackers: Boolean = true,
    val requireCrypto: Boolean = false,
    val proxyUrl: String = "",
    val anonymousMode: Boolean = false,
    val privacyMaskIp: Boolean = false,
    val privacyKillSwitch: Boolean = false,
    val torSocks5Proxy: String = "",
    val disableDhtAnon: Boolean = true,
    val disableLpdPexAnon: Boolean = true,
    val dohEnabled: Boolean = false,
    val allowLanIndexers: Boolean = false,
    val allowLoopbackIndexers: Boolean = false,
    val ipBlocklistEnabled: Boolean = false,
    val diskCacheMb: Int = 64,
    val fileAllocation: String = "trunc",
    val saveMetadata: Boolean = true,
    val checkIntegrity: Boolean = false,
    val allowOverwrite: Boolean = true,
    val connectTimeout: Int = 15,
    val trackerTimeout: Int = 15,
    val notifyOnComplete: Boolean = true,
    val notifyOnError: Boolean = true,
    val notifyOnUpload: Boolean = true,
    val notifyToasts: Boolean = true,
    val notifyBrowserDesktop: Boolean = true,
    val notifyBadge: Boolean = false,
    val notifySound: Boolean = false,
    val hapticsEnabled: Boolean = false,
    val ephemeralMode: Boolean = false,
    val dedupeDownloads: Boolean = true,
    val safeSearch: Boolean = false,
    val securityProtectionLevel: String = "normal",
    val malwareGuard: Boolean = true,
    val malwareMagicScan: Boolean = true,
    val deepContentScan: Boolean = true,
    val blockedExtensions: String = "",
    val onlineHashReputation: Boolean = false,
    val virustotalApiKey: String = "",
    val malwarebazaarApiKey: String = "",
    val autoUpdateCheck: Boolean = true,
    val categories: List<String> = emptyList(),
    val autoCatRules: List<AutoCatRuleUi> = emptyList(),
    val customSearchUrls: List<CustomSearchSourceUi> = emptyList(),
    val rssFeeds: List<RssFeedUi> = emptyList(),
)

@Immutable
data class JobUi(
    val id: String,
    val name: String,
    val category: String,
    val status: String,
    val doneBytes: Long,
    val totalBytes: Long,
    val pct: Double,
    val dlSpeed: Long,
    val ulSpeed: Long,
    val dlLimit: String,
    val ulLimit: String,
    val sequential: Boolean,
    val superSeeding: Boolean,
    val peers: Int,
    val seeders: Int,
    val ratio: Double,
    val etaSeconds: Long?,
    val infoHash: String,
    val magnet: String,
    val jobDir: String,
    val note: String,
    val fileCount: Int,
    val createdAt: Long,
    val malwareDetected: Boolean = false,
    val malwareReason: String = "",
    val diskName: String = "",
)

@Immutable
data class FileUi(
    val index: Int,
    val rel: String,
    val full: String,
    val size: Long,
    val done: Long,
    val pct: Double,
    val selected: Boolean,
)

@Immutable
data class PeerUi(
    val ip: String,
    val client: String,
    val state: String,
    val connKind: String,
    val fetchedBytes: Long,
    val uploadedBytes: Long,
    val pieces: Int,
)

@Immutable
data class JobDetailsUi(
    val ok: Boolean,
    val error: String? = null,
    val id: String = "",
    val name: String = "",
    val status: String = "",
    val category: String = "",
    val dlLimit: String = "0",
    val ulLimit: String = "0",
    val sequential: Boolean = false,
    val superSeeding: Boolean = false,
    val infoHash: String = "",
    val magnet: String = "",
    val jobDir: String = "",
    val pieceLength: Long = 0L,
    val numPieces: Int = 0,
    val havePieces: Int = 0,
    val files: List<FileUi> = emptyList(),
    val peers: List<PeerUi> = emptyList(),
    val trackers: List<String> = emptyList(),
)

@Immutable
data class EngineStatsUi(
    val engine: String = "Kyoko",
    val dhtNodes: Long = 0L,
    val dhtNodesV6: Long = 0L,
    val dhtOutstanding: Long = 0L,
    val hasIncomingConnections: Boolean = false,
    val upnpEnabled: Boolean = true,
    val natpmpEnabled: Boolean = true,
    val announceAllEnabled: Boolean = true,
    val listenPort: Int = 6881,
    val uptimeSeconds: Long = 0L,
    val fetchedBytes: Long = 0L,
    val uploadedBytes: Long = 0L,
)

@Immutable
data class EngineSnapshotUi(
    val workDir: String = "",
    val maxParallel: Int = 4,
    val speedLimit: String = "0",
    val ulLimit: String = "0",
    val altSpeedEnabled: Boolean = false,
    val batterySaverActive: Boolean = false,
    val meteredActive: Boolean = false,
    val sequential: Boolean = false,
    val trackerCount: Int = 0,
    val vmFree: Long = 0L,
    val storageUsed: Long = 0L,
    val storageLimitBytes: Long = 0L,
    val dailyDataUsed: Long = 0L,
    val dailyDataLimitBytes: Long = 0L,
    val lowBatteryPaused: Boolean = false,
    val historyCount: Int = 0,
    val aggDl: Long = 0L,
    val aggUl: Long = 0L,
    val peakDl: Long = 0L,
    val sessionBytes: Long = 0L,
    val sessionDlBytes: Long = 0L,
    val sessionUlBytes: Long = 0L,
    val activeCnt: Int = 0,
    val queuedCnt: Int = 0,
    val doneCnt: Int = 0,
    val pausedCnt: Int = 0,
    val errorCnt: Int = 0,
    val sparkline: List<Long> = emptyList(),
    val ulSparkline: List<Long> = emptyList(),
    val jobs: List<JobUi> = emptyList(),
    val settings: AppSettingsUi = AppSettingsUi(),
)

@Immutable
data class ActionOutcome(
    val ok: Boolean,
    val error: String? = null,
    val message: String? = null,
    val count: Int = 0,
    val valueFlag: Boolean = false,
)

@Immutable
data class HistoryPageUi(
    val items: List<HistoryItemUi> = emptyList(),
    val total: Int = 0,
    val offset: Int = 0,
    val hasMore: Boolean = false,
    val historyCount: Int = 0,
    val bookmarkCount: Int = 0,
    val bookmarkedHashes: Set<String> = emptySet(),
)

@Immutable
data class UploadPageUi(
    val items: List<UploadRecordUi> = emptyList(),
    val total: Int = 0,
    val offset: Int = 0,
    val hasMore: Boolean = false,
)

@Immutable
data class TextOutcome(
    val ok: Boolean,
    val text: String = "",
    val error: String? = null,
)

@Immutable
data class SearchResultUi(
    val name: String,
    val magnet: String,
    val infoHash: String,
    val sizeBytes: Long,
    val seeders: Int,
    val leechers: Int,
    val source: String,
    val category: String,
)

@Immutable
data class SearchResponseUi(
    val ok: Boolean,
    val error: String? = null,
    val results: List<SearchResultUi> = emptyList(),
    val total: Int = 0,
    val page: Int = 1,
    val totalPages: Int = 1,
    val moreAvailable: Boolean = false,
)

@Immutable
data class SearchHistoryUi(
    val query: String,
    val ts: Long,
)

@Immutable
data class SecurityFindingUi(
    val file: String,
    val severity: String,
    val category: String = "",
    val reason: String,
)

@Immutable
data class SecurityScanUi(
    val ok: Boolean,
    val error: String? = null,
    val name: String = "",
    val path: String = "",
    val filesScanned: Int = 0,
    val risk: String = "low",
    val riskScore: Int = 0,
    val safe: Boolean = true,
    val protectionLevel: String = "normal",
    val summary: String = "",
    val enginesUsed: List<String> = emptyList(),
    val checksRun: List<String> = emptyList(),
    val durationMs: Long = 0L,
    val truncated: Boolean = false,
    val totalFindings: Int = 0,
    val findings: List<SecurityFindingUi> = emptyList(),
    val sha256: String = "",
    val sha512: String = "",
    val signatureShort: String = "",
)

@Immutable
data class ZipBundleUi(
    val ok: Boolean,
    val error: String? = null,
    val zipPath: String = "",
    val filename: String = "",
    val filesCount: Int = 0,
    val size: Long = 0L,
)

@Immutable
data class TorrentBuildUi(
    val ok: Boolean,
    val error: String? = null,
    val name: String = "",
    val infoHash: String = "",
    val magnet: String = "",
    val torrentPath: String = "",
    val totalSize: Long = 0L,
    val pieceLength: Long = 0L,
    val pieceCount: Long = 0L,
    val fileCount: Long = 0L,
    val files: List<String> = emptyList(),
    val trackers: List<String> = emptyList(),
    val comment: String = "",
    val privateTorrent: Boolean = false,
)

@Immutable
data class UploadRecordUi(
    val id: String,
    val name: String,
    val infoHash: String,
    val magnet: String,
    val torrentPath: String,
    val targetPath: String,
    val totalSize: Long,
    val pieceLength: Long,
    val pieceCount: Long,
    val fileCount: Long,
    val files: List<String>,
    val trackers: List<String>,
    val comment: String,
    val privateTorrent: Boolean,
    val createdAt: Long,
    val jobId: String,
)

@Immutable
data class HistoryItemUi(
    val id: String,
    val name: String,
    val category: String,
    val status: String,
    val totalBytes: Long,
    val doneBytes: Long,
    val infoHash: String,
    val magnet: String,
    val jobDir: String,
    val addedAt: Long,
    val finishedAt: Long,
    val note: String,
    val diskName: String = "",
) {
    /** Real on-disk filename/folder name (falls back to [name] for entries created before cosmetic rename). */
    val lookupName: String
        get() = diskName.ifBlank { name }
}

@Immutable
data class QrMatrixUi(
    val size: Int,
    val modules: List<Boolean>,
)

@Immutable
data class ToastMessage(
    val id: Long = System.nanoTime(),
    val text: String,
    val isError: Boolean = false,
)

sealed interface EngineEvent {
    data class Completed(val jobId: String, val name: String, val outputDir: String) : EngineEvent
    data class Error(val jobId: String, val name: String, val message: String) : EngineEvent
    data class TorrentBuildProgress(val hashedBytes: Long, val totalBytes: Long) : EngineEvent
}

interface KyokoEngineClient {
    val snapshot: StateFlow<EngineSnapshotUi>
    val events: Flow<EngineEvent>

    suspend fun refreshSnapshot()
    suspend fun getEngineStats(): EngineStatsUi
    suspend fun setPowerNetworkState(batterySaver: Boolean, metered: Boolean)
    fun setBatteryState(level: Int, charging: Boolean) {}
    suspend fun updateSettings(next: AppSettingsUi, restartEngine: Boolean): ActionOutcome
    suspend fun resetSettings(): AppSettingsUi
    suspend fun addBatch(
        rawText: String,
        torrentBytesList: List<ByteArray> = emptyList(),
        category: String = "",
        startPaused: Boolean = false,
    ): ActionOutcome

    suspend fun pauseJob(jobId: String): ActionOutcome
    suspend fun resumeJob(jobId: String): ActionOutcome
    suspend fun pauseAll(): ActionOutcome
    suspend fun resumeAll(): ActionOutcome
    suspend fun removeJob(jobId: String, deleteFiles: Boolean): ActionOutcome
    suspend fun clearFinished(): ActionOutcome
    suspend fun bulkAction(subAction: String, jobIds: List<String>, deleteFiles: Boolean = false): ActionOutcome
    suspend fun moveJob(jobId: String, direction: String): ActionOutcome
    suspend fun forceStart(jobId: String): ActionOutcome
    suspend fun recheck(jobId: String): ActionOutcome
    suspend fun forceReannounce(jobId: String): ActionOutcome
    suspend fun toggleSuperSeeding(jobId: String): ActionOutcome
    suspend fun setSeedingForHash(infoHash: String, enable: Boolean): ActionOutcome
    suspend fun selectFiles(jobId: String, indices: List<Int>): ActionOutcome
    suspend fun addTrackers(jobId: String, trackersRaw: String): ActionOutcome
    suspend fun getJobDetails(jobId: String): JobDetailsUi
    suspend fun scanJobSecurity(jobId: String): SecurityScanUi
    suspend fun verifyThreatApiKey(provider: String, apiKey: String): ActionOutcome =
        ActionOutcome(ok = false, error = "Verification unavailable.")
    suspend fun zipPaths(paths: List<String>, archiveName: String): ZipBundleUi

    suspend fun searchTorrents(
        query: String,
        source: String,
        sortBy: String,
        minSeeders: Int,
        page: Int,
        pageSize: Int = 25,
    ): SearchResponseUi

    suspend fun searchCustomUrl(
        url: String,
        query: String,
        name: String,
        saveSource: Boolean,
    ): SearchResponseUi

    suspend fun getSearchHistory(): List<SearchHistoryUi>
    suspend fun addSearchHistory(query: String)
    suspend fun removeSearchHistory(query: String)
    suspend fun clearSearchHistory()

    suspend fun createAndSeedTorrent(
        targetPath: String,
        name: String,
        trackers: List<String>,
        comment: String,
        pieceLength: Long,
        privateTorrent: Boolean,
        webSeeds: List<String> = emptyList(),
    ): TorrentBuildUi

    suspend fun listUploads(): List<UploadRecordUi>
    suspend fun listUploadsPage(
        query: String = "",
        offset: Int = 0,
        limit: Int = 25,
    ): UploadPageUi
    suspend fun removeUploads(ids: List<String>): ActionOutcome

    suspend fun listHistory(
        query: String = "",
        category: String = "all",
        status: String = "*",
        sort: String = "newest",
    ): List<HistoryItemUi>

    suspend fun listHistoryPage(
        query: String = "",
        category: String = "all",
        status: String = "all",
        sort: String = "newest",
        offset: Int = 0,
        limit: Int = 25,
    ): HistoryPageUi

    suspend fun toggleBookmark(
        name: String,
        magnet: String,
        infoHash: String,
        sizeBytes: Long,
        category: String = "Default",
        source: String = "",
    ): ActionOutcome

    suspend fun renameHistoryEntry(entryId: String, newName: String): ActionOutcome
    suspend fun deleteHistoryItems(ids: List<String>): ActionOutcome
    suspend fun deleteHistoryRange(hours: Long): ActionOutcome
    suspend fun clearHistory(): ActionOutcome

    suspend fun pollRssNow(): ActionOutcome
    suspend fun getLogs(): List<String>
    suspend fun exportSettingsJson(): String
    suspend fun importSettingsJson(raw: String): ActionOutcome
    suspend fun exportE2eeBackup(passphrase: String): TextOutcome
    suspend fun importE2eeBackup(vaultJson: String, passphrase: String): ActionOutcome
    suspend fun clearDownloadedFiles(): ActionOutcome
    suspend fun deleteAllUserData(): ActionOutcome
    suspend fun panicWipe(): ActionOutcome
    suspend fun generateQr(text: String): QrMatrixUi
    suspend fun shutdown()
}
