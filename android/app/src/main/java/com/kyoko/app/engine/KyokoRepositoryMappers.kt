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

internal fun ActionResult.toUi() = ActionOutcome(
    ok = ok,
    error = if (ok) error else friendlyError(error, "Action failed."),
    message = message,
    count = count.toInt(),
    valueFlag = valueFlag,
)

internal fun TextResult.toUi() = TextOutcome(ok = ok, text = text, error = error)

internal fun EngineStatsInfo.toUi() = EngineStatsUi(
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

internal fun JobSummary.toUi() = JobUi(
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
    diskName = diskName,
)

internal fun FileEntry.toUi() = FileUi(
    index = index.toInt(),
    rel = rel,
    full = full,
    size = size.toLong(),
    done = done.toLong(),
    pct = pct,
    selected = selected,
)

internal fun PeerEntry.toUi() = PeerUi(
    ip = ip,
    client = client,
    state = state,
    connKind = connKind,
    fetchedBytes = fetchedBytes.toLong(),
    uploadedBytes = uploadedBytes.toLong(),
    pieces = pieces.toInt(),
)

internal fun JobDetails.toUi() = JobDetailsUi(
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

internal fun SearchResultItem.toUi() = SearchResultUi(
    name = name,
    magnet = magnet,
    infoHash = infoHash,
    sizeBytes = sizeBytes.toLong(),
    seeders = seeders.toInt(),
    leechers = leechers.toInt(),
    source = source,
    category = category,
)

internal fun SearchResponse.toUi() = SearchResponseUi(
    ok = ok,
    error = if (ok) error else friendlyError(error, "Search failed."),
    results = results.map { it.toUi() },
    total = total.toInt(),
    page = page.toInt(),
    totalPages = totalPages.toInt(),
    moreAvailable = moreAvailable,
)

internal fun SearchHistoryEntry.toUi() = SearchHistoryUi(query = query, ts = ts)

internal fun SecurityFinding.toUi() = SecurityFindingUi(
    file = file,
    severity = severity,
    category = category,
    reason = reason,
)

internal fun SecurityScanResult.toUi() = SecurityScanUi(
    ok = ok,
    error = error,
    name = name,
    path = path,
    filesScanned = filesScanned.toInt(),
    risk = risk,
    riskScore = riskScore.toInt(),
    safe = safe,
    protectionLevel = protectionLevel,
    summary = summary,
    enginesUsed = enginesUsed,
    checksRun = checksRun,
    durationMs = durationMs.toLong(),
    truncated = truncated,
    totalFindings = totalFindings.toInt(),
    findings = findings.map { it.toUi() },
    sha256 = sha256,
    sha512 = sha512,
    signatureShort = signatureShort,
)

internal fun ZipBundleResult.toUi() = ZipBundleUi(
    ok = ok,
    error = error,
    zipPath = zipPath,
    filename = filename,
    filesCount = filesCount.toInt(),
    size = size.toLong(),
)

internal fun TorrentBuildResult.toUi() = TorrentBuildUi(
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

internal fun UploadRecord.toUi() = UploadRecordUi(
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

internal fun HistoryItem.toUi() = HistoryItemUi(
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
    diskName = diskName,
)

internal fun QrMatrix.toUi() = QrMatrixUi(size = size.toInt(), modules = modules)

internal fun AppSettings.toUi() = AppSettingsUi(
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
    enableUtp = enableUtp,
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
    deepContentScan = deepContentScan,
    blockedExtensions = blockedExtensions,
    onlineHashReputation = onlineHashReputation,
    virustotalApiKey = virustotalApiKey,
    malwarebazaarApiKey = malwarebazaarApiKey,
    autoUpdateCheck = autoUpdateCheck,
    categories = categories,
    autoCatRules = autoCatRules.map { AutoCatRuleUi(it.ext, it.category) },
    customSearchUrls = customSearchUrls.map { CustomSearchSourceUi(it.id, it.name, it.url) },
    rssFeeds = rssFeeds.map { RssFeedUi(it.id, it.url, it.category, it.filterRegex, it.enabled) },
)

internal fun EngineSnapshot.toUi() = EngineSnapshotUi(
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

internal fun AppSettingsUi.toNative() = AppSettings(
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
    enableUtp = enableUtp,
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
    deepContentScan = deepContentScan,
    blockedExtensions = blockedExtensions,
    onlineHashReputation = onlineHashReputation,
    virustotalApiKey = virustotalApiKey,
    malwarebazaarApiKey = malwarebazaarApiKey,
    autoUpdateCheck = autoUpdateCheck,
    categories = categories,
    autoCatRules = autoCatRules.map { AutoCatRule(it.ext, it.category) },
    customSearchUrls = customSearchUrls.map { CustomSearchSource(it.id, it.name, it.url) },
    rssFeeds = rssFeeds.map { RssFeed(it.id, it.url, it.category, it.filterRegex, it.enabled) },
)
