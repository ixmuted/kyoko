package com.kyoko.app.ui

import android.content.Context
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.ContentTransform
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.ui.Alignment
import androidx.compose.ui.hapticfeedback.HapticFeedback
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.unit.dp
import com.kyoko.app.MainActivity
import com.kyoko.app.ui.components.LocalKyokoHapticsEnabled
import com.kyoko.app.ui.navigation.KyokoToastBanner
import com.kyoko.app.util.Formatters
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import com.kyoko.app.engine.EngineEvent
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.engine.FileUi
import com.kyoko.app.engine.JobDetailsUi
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.QrMatrixUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.engine.ToastMessage
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.QrCodeDialog
import com.kyoko.app.ui.files.FileActionsHost
import com.kyoko.app.ui.files.FilesSheet
import com.kyoko.app.ui.files.FilesTarget
import com.kyoko.app.ui.files.SaveRequest
import com.kyoko.app.ui.files.openFile
import com.kyoko.app.ui.files.rememberFileActionsState
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.MediaKind
import com.kyoko.app.util.StorageRoots
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.navigation.HeaderCircleButton
import com.kyoko.app.ui.navigation.HeaderSegmentedAction
import com.kyoko.app.ui.navigation.HeaderSegmentedGroup
import com.kyoko.app.ui.navigation.HeaderSegmentedPair
import com.kyoko.app.ui.navigation.KyokoShell
import com.kyoko.app.ui.navigation.KyokoTab
import com.kyoko.app.ui.navigation.WorkstationTopActions
import com.kyoko.app.ui.screens.library.ClearRangeDialog
import com.kyoko.app.ui.screens.library.LibraryDetailSheet
import com.kyoko.app.ui.screens.library.RenameHistoryDialog
import com.kyoko.app.ui.screens.library.LibraryHandlers
import com.kyoko.app.ui.screens.library.LibraryScreen
import com.kyoko.app.ui.screens.library.libraryMenu
import com.kyoko.app.ui.screens.library.mergeLibrary
import com.kyoko.app.ui.screens.settings.SettingsScreen
import com.kyoko.app.ui.screens.settings.SettingsSubPage
import com.kyoko.app.ui.screens.settings.UpdatesDialog
import com.kyoko.app.ui.screens.upload.UploadDetailSheet
import com.kyoko.app.ui.screens.upload.UploadScreen
import com.kyoko.app.ui.screens.workstation.WorkstationScreen
import com.kyoko.app.ui.sheets.AddTransferDialog
import com.kyoko.app.ui.sheets.EngineStatusDialog
import com.kyoko.app.ui.sheets.InspectorSheet
import com.kyoko.app.ui.sheets.SearchTorrentsSheet
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

private object NoOpHapticFeedback : HapticFeedback {
    override fun performHapticFeedback(hapticFeedbackType: HapticFeedbackType) = Unit
}

@Composable
fun KyokoAppRoot(
    client: KyokoEngineClient,
    appVersion: String = "1.2.0",
    pickedUploadPath: String = "",
    initialTab: KyokoTab = KyokoTab.Workstation,
    initialAddText: String = "",
    initialAddNonce: Int = 0,
    pendingTorrentImport: Pair<String, ByteArray>? = null,
    onConfirmPendingTorrent: (ByteArray) -> Unit = {},
    onDismissPendingTorrent: () -> Unit = {},
    isOffline: Boolean = false,
    shortcutAction: String? = null,
    shortcutNonce: Int = 0,
    initialShowSearchSheet: Boolean = false,
    initialSearchQuery: String = "",
    initialSearchResults: List<SearchResultUi> = emptyList(),
    initialShowAddDialog: Boolean = false,
    initialInspectJobId: String? = null,
    initialSettingsSubPage: SettingsSubPage = SettingsSubPage.ROOT,
    initialShowUpdatesDialog: Boolean = false,
    hasAllFilesAccess: Boolean = false,
    notificationsGranted: Boolean = true,
    onPickTorrentFiles: () -> Unit = {},
    onPickUploadFolder: () -> Unit = {},
    onPickUploadFile: () -> Unit = {},
    onClearUploadPath: () -> Unit = {},
    onPickDownloadFolder: () -> Unit = {},
    onRequestAllFilesAccess: () -> Unit = {},
    onRequestNotificationPerm: () -> Unit = {},
    onShareFileOrFolder: (String) -> Unit = {},
    emptyGreetingOverride: String? = null,
) {
    val snapshot by client.snapshot.collectAsState()
    val settings = snapshot.settings
    val scope = rememberCoroutineScope()

    var selectedTab by remember(initialTab) { mutableStateOf(initialTab) }
    var settingsSubPage by remember(initialSettingsSubPage) { mutableStateOf(initialSettingsSubPage) }
    var advancedSettings by remember { mutableStateOf(false) }
    var librarySearchOpen by remember { mutableStateOf(false) }

    var showSearchSheet by remember(initialShowSearchSheet) { mutableStateOf(initialShowSearchSheet) }
    var showAddDialog by remember(initialShowAddDialog, initialAddText, initialAddNonce) {
        mutableStateOf(initialShowAddDialog || initialAddText.isNotBlank())
    }

    LaunchedEffect(shortcutNonce) {
        if (shortcutNonce > 0) {
            when (shortcutAction) {
                MainActivity.ACTION_ADD_TORRENT -> {
                    selectedTab = KyokoTab.Workstation
                    showAddDialog = true
                }
                MainActivity.ACTION_SEARCH_TORRENTS -> {
                    selectedTab = KyokoTab.Workstation
                    showSearchSheet = true
                }
            }
        }
    }
    var addDialogText by remember(initialAddText, initialAddNonce) { mutableStateOf(initialAddText) }
    var zipBusy by remember { mutableStateOf(false) }
    var inspectJobId by remember(initialInspectJobId) { mutableStateOf(initialInspectJobId) }
    var workstationMenuOpen by remember { mutableStateOf(false) }
    var showEngineStatsDialog by remember { mutableStateOf(false) }
    var engineStatsSnapshot by remember { mutableStateOf<EngineStatsUi?>(null) }
    var engineStatsRefreshing by remember { mutableStateOf(false) }
    var showClearRangeDialog by remember { mutableStateOf(false) }
    var showUpdatesDialog by remember(initialShowUpdatesDialog) { mutableStateOf(initialShowUpdatesDialog) }

    var selectedJobIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var selectedUploadIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var selectedHistoryIds by remember { mutableStateOf<Set<String>>(emptySet()) }

    var uploads by remember { mutableStateOf<List<UploadRecordUi>>(emptyList()) }
    var historyItems by remember { mutableStateOf<List<HistoryItemUi>>(emptyList()) }
    var inspectUpload by remember { mutableStateOf<UploadRecordUi?>(null) }

    var creatingTorrent by remember { mutableStateOf(false) }
    var hashProgress by remember { mutableFloatStateOf(0f) }

    var qrModalState by remember { mutableStateOf<Triple<String, String, QrMatrixUi>?>(null) }
    var toast by remember { mutableStateOf<ToastMessage?>(null) }

    val context = LocalContext.current
    val uiPrefs = remember(context) {
        context.getSharedPreferences("kyoko_ui_prefs", Context.MODE_PRIVATE)
    }
    var lastSeenLibraryAtSec by remember(uiPrefs) {
        val stored = uiPrefs.getLong("last_seen_library_at_sec", -1L)
        val initial = if (stored >= 0L) {
            stored
        } else {
            val now = System.currentTimeMillis() / 1000L
            uiPrefs.edit().putLong("last_seen_library_at_sec", now).apply()
            now
        }
        mutableLongStateOf(initial)
    }
    val actions = rememberFileActionsState()
    var libraryDetail by remember { mutableStateOf<HistoryItemUi?>(null) }
    var pendingHistoryRename by remember { mutableStateOf<HistoryItemUi?>(null) }
    var offlineInspect by remember { mutableStateOf<HistoryItemUi?>(null) }
    var filesTarget by remember { mutableStateOf<FilesTarget?>(null) }
    var pendingHistoryDelete by remember { mutableStateOf<List<HistoryItemUi>?>(null) }
    var pendingUploadDelete by remember { mutableStateOf<List<UploadRecordUi>?>(null) }
    var pendingJobRemove by remember { mutableStateOf<List<String>?>(null) }
    var confirmClearFinished by remember { mutableStateOf(false) }
    var pendingBatteryConfirm by remember { mutableStateOf<Pair<Int, () -> Unit>?>(null) }
    var pendingMalwareConfirm by remember { mutableStateOf<Pair<String, () -> Unit>?>(null) }

    fun runWithMalwareConfirm(jobs: List<JobUi>, action: () -> Unit) {
        val flagged = jobs.filter { it.malwareDetected }
        if (flagged.isEmpty()) {
            action()
            return
        }
        val msg = if (flagged.size == 1) {
            val j = flagged.first()
            val reason = j.malwareReason.ifBlank { "This transfer was flagged as potentially dangerous." }
            "${reason} Resume \"${Formatters.truncateName(j.name)}\" anyway? Only continue if you trust this source."
        } else {
            "${flagged.size} paused transfers were flagged for potential malware. Resume anyway? Only continue if you trust these sources."
        }
        pendingMalwareConfirm = msg to action
    }

    fun runWithBatteryConfirm(action: () -> Unit) {
        val threshold = settings.minBatteryPercent
        val (pct, charging) = (context.applicationContext as? com.kyoko.app.KyokoApplication)
            ?.currentBatteryState() ?: (100 to true)
        val isLow = threshold > 0 && !charging && pct <= threshold
        if (isLow) {
            pendingBatteryConfirm = pct to action
        } else {
            action()
        }
    }

    fun showToast(text: String, isError: Boolean = false) {
        toast = ToastMessage(text = text, isError = isError)
    }

    LaunchedEffect(toast?.id) {
        val current = toast ?: return@LaunchedEffect
        delay(3400)
        if (toast?.id == current.id) {
            toast = null
        }
    }

    LaunchedEffect(initialAddText, initialAddNonce) {
        if (initialAddText.isNotBlank()) {
            addDialogText = initialAddText
            showAddDialog = true
            selectedTab = KyokoTab.Workstation
        }
    }

    LaunchedEffect(selectedTab, snapshot.historyCount) {
        when (selectedTab) {
            KyokoTab.Workstation -> {
                historyItems = client.listHistory()
            }
            KyokoTab.Upload -> {
                uploads = client.listUploads()
            }
            KyokoTab.Library -> {
                val loaded = client.listHistory()
                historyItems = loaded
                uploads = client.listUploads()
                val seenAt = maxOf(
                    System.currentTimeMillis() / 1000L,
                    loaded.maxOfOrNull { it.finishedAt } ?: 0L,
                )
                lastSeenLibraryAtSec = seenAt
                uiPrefs.edit().putLong("last_seen_library_at_sec", seenAt).apply()
            }
            KyokoTab.Settings -> Unit
        }
    }

    LaunchedEffect(Unit) {
        client.events.collect { ev ->
            when (ev) {
                is EngineEvent.TorrentBuildProgress -> {
                    hashProgress = if (ev.totalBytes > 0) {
                        (ev.hashedBytes.toFloat() / ev.totalBytes.toFloat()).coerceIn(0f, 1f)
                    } else 0f
                }
                is EngineEvent.Completed -> {
                    if (settings.notifyToasts) {
                        showToast("Completed: ${ev.name}")
                    }
                }
                is EngineEvent.Error -> {
                    if (settings.notifyToasts) {
                        showToast("${ev.name}: ${ev.message}", isError = true)
                    }
                }
            }
        }
    }

    fun protectedRoots(): List<String> = StorageRoots.all(context, client.snapshot.value.settings.downloadDir)

    fun canonicalStr(file: File): String =
        runCatching { file.canonicalPath }.getOrDefault(file.absolutePath).trimEnd('/')

    fun contentOf(jobDir: String, name: String): File? {
        val roots = protectedRoots()
        val rootCanons = roots.filter { it.isNotBlank() }.map { canonicalStr(File(it)) }.toSet()
        return ContentFiles.contentRoot(jobDir, name, roots)
            // A shared folder or file can carry a custom torrent name; its upload record knows the real path.
            ?: uploads.firstOrNull { up ->
                if (up.name != name || up.targetPath.isBlank()) return@firstOrNull false
                val targetCanon = canonicalStr(File(up.targetPath))
                val jobCanon = if (jobDir.isBlank()) "" else canonicalStr(File(jobDir))
                targetCanon == jobCanon || (File(up.targetPath).isFile && canonicalStr(File(up.targetPath).parentFile ?: File(jobDir)) == jobCanon)
            }
                ?.let { File(it.targetPath) }
                ?.takeIf { it.exists() && canonicalStr(it) !in rootCanons }
    }

    fun liveJobFor(infoHash: String): JobUi? =
        client.snapshot.value.jobs.find { infoHash.isNotBlank() && it.infoHash.equals(infoHash, ignoreCase = true) }

    fun playItem(item: HistoryItemUi) {
        val root = contentOf(item.jobDir, item.name) ?: return showToast("Files were moved or deleted", true)
        scope.launch {
            val files = withContext(Dispatchers.IO) { ContentFiles.listFiles(root) }
            val first = files.firstOrNull { ContentFiles.kindOf(it.name) == MediaKind.Video }
                ?: files.firstOrNull { ContentFiles.kindOf(it.name) == MediaKind.Audio }
                ?: files.firstOrNull { ContentFiles.kindOf(it.name) == MediaKind.Image }
            if (first == null) {
                filesTarget = FilesTarget(item.name, root)
            } else {
                val blocked = withContext(Dispatchers.IO) { MediaExportHelper.isBlockedExecutable(first) }
                if (blocked) {
                    showToast("Blocked opening potentially unsafe executable file", true)
                } else if (!openFile(context, first)) {
                    showToast("No app can open this file", true)
                }
            }
        }
    }

    fun openQr(title: String, magnet: String) {
        scope.launch {
            val matrix = client.generateQr(magnet)
            qrModalState = Triple(title, magnet, matrix)
        }
    }

    val wsListState = rememberLazyListState()
    val upListState = rememberLazyListState()
    val libListState = rememberLazyListState()
    val setListState = rememberLazyListState()

    fun scrollProgressOf(state: LazyListState): Float {
        if (state.firstVisibleItemIndex > 0) return 1f
        return (state.firstVisibleItemScrollOffset / 110f).coerceIn(0f, 1f)
    }

    val heroProgress by remember {
        derivedStateOf {
            when (selectedTab) {
                KyokoTab.Workstation -> scrollProgressOf(wsListState)
                KyokoTab.Upload -> scrollProgressOf(upListState)
                KyokoTab.Library -> scrollProgressOf(libListState)
                KyokoTab.Settings -> if (settingsSubPage == SettingsSubPage.ROOT) scrollProgressOf(setListState) else 1f
            }
        }
    }

    val selectionCount = when (selectedTab) {
        KyokoTab.Workstation -> selectedJobIds.size
        KyokoTab.Upload -> selectedUploadIds.size
        KyokoTab.Library -> selectedHistoryIds.size
        KyokoTab.Settings -> 0
    }

    val showBack = selectedTab == KyokoTab.Settings && settingsSubPage != SettingsSubPage.ROOT

    BackHandler(
        enabled = showBack || selectionCount > 0 || showSearchSheet || inspectJobId != null || inspectUpload != null ||
            libraryDetail != null || offlineInspect != null || filesTarget != null,
    ) {
        when {
            filesTarget != null -> filesTarget = null
            inspectJobId != null -> inspectJobId = null
            offlineInspect != null -> offlineInspect = null
            libraryDetail != null -> libraryDetail = null
            inspectUpload != null -> inspectUpload = null
            showSearchSheet -> showSearchSheet = false
            selectionCount > 0 -> {
                selectedJobIds = emptySet()
                selectedUploadIds = emptySet()
                selectedHistoryIds = emptySet()
            }
            showBack -> settingsSubPage = SettingsSubPage.ROOT
        }
    }

    val libraryHandlers = LibraryHandlers(
        play = ::playItem,
        files = { item ->
            val root = contentOf(item.jobDir, item.name)
            if (root == null) showToast("Files were moved or deleted", true) else filesTarget = FilesTarget(item.name, root)
        },
        save = { item ->
            val root = contentOf(item.jobDir, item.name)
            if (root == null) {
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
            val root = contentOf(item.jobDir, item.name)
            if (root == null || !MediaExportHelper.shareFileOrFolder(context, root.absolutePath)) {
                showToast("Nothing to share", true)
            }
        },
        seed = { item ->
            scope.launch {
                val live = liveJobFor(item.infoHash)
                val enable = !(live?.status?.equals("seeding", ignoreCase = true) == true)
                val r = client.setSeedingForHash(item.infoHash, enable)
                val res = if (!r.ok && !enable && live != null) client.pauseJob(live.id) else r
                showToast(res.message ?: res.error ?: "Updated", !res.ok)
            }
        },
        redownload = { item ->
            scope.launch {
                val magnet = item.magnet.ifBlank {
                    if (item.infoHash.isNotBlank()) "magnet:?xt=urn:btih:${item.infoHash}" else ""
                }
                if (magnet.isBlank()) {
                    showToast("No magnet link saved for this transfer", true)
                    return@launch
                }
                liveJobFor(item.infoHash)?.let { stale ->
                    client.removeJob(stale.id, false)
                }
                val cat = item.category.takeIf { it.isNotBlank() && it != "Default" } ?: ""
                val res = client.addBatch(magnet, category = cat)
                if (res.ok) {
                    libraryDetail = null
                    selectedTab = KyokoTab.Workstation
                    showToast("Added to Workstation")
                } else {
                    showToast(res.error ?: "Could not add transfer", true)
                }
            }
        },
        copyMagnet = { item ->
            MediaExportHelper.copySensitiveToClipboard(context, "Magnet URI", item.magnet)
            showToast("Magnet URI copied")
        },
        copyInfoHash = { item ->
            MediaExportHelper.copySensitiveToClipboard(context, "InfoHash", item.infoHash)
            showToast("InfoHash copied")
        },
        shareMagnet = { item -> MediaExportHelper.shareText(context, item.magnet) },
        qr = { item -> openQr(item.name, item.magnet) },
        rename = { item ->
            libraryDetail = null
            pendingHistoryRename = item
        },
        details = { item ->
            val live = liveJobFor(item.infoHash)
            if (live != null) inspectJobId = live.id else offlineInspect = item
        },
        delete = { pendingHistoryDelete = listOf(it) },
    )

    val systemHaptics = LocalHapticFeedback.current
    val effectiveHaptics = if (settings.hapticsEnabled) systemHaptics else NoOpHapticFeedback
    KyokoTheme(themeMode = settings.theme, fontPresetKey = settings.uiFont) {
        CompositionLocalProvider(
            LocalHapticFeedback provides effectiveHaptics,
            LocalKyokoHapticsEnabled provides settings.hapticsEnabled,
        ) {
        Box(modifier = Modifier.fillMaxSize()) {
            KyokoShell(
            selectedTab = selectedTab,
            onSelectTab = { next ->
                selectedTab = next
                selectedJobIds = emptySet()
                selectedUploadIds = emptySet()
                selectedHistoryIds = emptySet()
            },
            activeCount = snapshot.activeCnt,
            compactTitle = if (showBack) settingsSubPage.title else selectedTab.title,
            heroProgress = heroProgress,
            showBack = showBack,
            onBack = { settingsSubPage = SettingsSubPage.ROOT },
            selectionCount = selectionCount,
            onClearSelection = {
                selectedJobIds = emptySet()
                selectedUploadIds = emptySet()
                selectedHistoryIds = emptySet()
            },
            selectionActions = {
                when (selectedTab) {
                    KyokoTab.Workstation -> {
                        val ids = selectedJobIds.toList()
                        val selectedJobs = snapshot.jobs.filter { it.id in selectedJobIds }
                        val anyActive = selectedJobs.any {
                            val st = it.status.lowercase()
                            st == "downloading" || st == "seeding" || st == "resolving" || st == "checking"
                        }
                        HeaderSegmentedGroup(
                            actions = listOf(
                                HeaderSegmentedAction(
                                    icon = if (anyActive) KyokoIconName.Pause else KyokoIconName.Play,
                                    contentDescription = if (anyActive) "Pause selected" else "Resume selected",
                                    onClick = {
                                        if (anyActive) {
                                            scope.launch {
                                                val res = client.bulkAction("pause", ids)
                                                selectedJobIds = emptySet()
                                                if (!res.ok) showToast(res.error ?: "Unable to update", true)
                                            }
                                        } else {
                                            runWithMalwareConfirm(selectedJobs) {
                                                runWithBatteryConfirm {
                                                    scope.launch {
                                                        val res = client.bulkAction("resume", ids)
                                                        selectedJobIds = emptySet()
                                                        if (!res.ok) showToast(res.error ?: "Unable to update", true)
                                                    }
                                                }
                                            }
                                        }
                                    },
                                ),
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.CheckAll,
                                    contentDescription = "Select all",
                                    onClick = {
                                        selectedJobIds = snapshot.jobs.filter {
                                            val st = it.status.lowercase()
                                            st != "seeding" && st != "complete" && st != "completed" && it.pct < 99.9
                                        }.map { it.id }.toSet()
                                    },
                                ),
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.Trash,
                                    contentDescription = "Remove selected",
                                    tintDanger = true,
                                    onClick = { pendingJobRemove = ids },
                                ),
                            ),
                        )
                    }
                    KyokoTab.Upload -> {
                        val ids = selectedUploadIds.toList()
                        HeaderSegmentedGroup(
                            actions = listOf(
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.CheckAll,
                                    contentDescription = "Select all",
                                    onClick = { selectedUploadIds = uploads.map { it.id }.toSet() },
                                ),
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.Trash,
                                    contentDescription = "Delete selected",
                                    tintDanger = true,
                                    onClick = { pendingUploadDelete = uploads.filter { it.id in ids } },
                                ),
                            ),
                        )
                    }
                    KyokoTab.Library -> {
                        val ids = selectedHistoryIds.toList()
                        HeaderSegmentedGroup(
                            actions = listOf(
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.CheckAll,
                                    contentDescription = "Select visible",
                                    onClick = {
                                        val merged = mergeLibrary(historyItems, snapshot.jobs)
                                        val visibleKeys = libListState.layoutInfo.visibleItemsInfo
                                            .mapNotNull { it.key as? String }
                                            .toSet()
                                        val visibleIds = merged
                                            .filter { "${it.id}_${it.infoHash}" in visibleKeys }
                                            .map { it.id }
                                            .toSet()
                                        val targetIds = if (visibleIds.isNotEmpty()) visibleIds else merged.map { it.id }.toSet()
                                        selectedHistoryIds = if (targetIds.isNotEmpty() && selectedHistoryIds.containsAll(targetIds)) {
                                            selectedHistoryIds - targetIds
                                        } else {
                                            selectedHistoryIds + targetIds
                                        }
                                    },
                                ),
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.Trash,
                                    contentDescription = "Delete selected",
                                    tintDanger = true,
                                    onClick = {
                                        pendingHistoryDelete = mergeLibrary(historyItems, snapshot.jobs).filter { it.id in ids }
                                    },
                                ),
                            ),
                        )
                    }
                    KyokoTab.Settings -> Unit
                }
            },
            trailingActions = {
                when (selectedTab) {
                    KyokoTab.Workstation -> {
                        val hasJobs = snapshot.jobs.isNotEmpty()
                        val hasActive = snapshot.jobs.any {
                            val st = it.status.lowercase()
                            st == "downloading" || st == "seeding" || st == "resolving" || st == "checking"
                        }
                        val hasPaused = snapshot.jobs.any {
                            val st = it.status.lowercase()
                            st == "paused" || st == "queued" || st == "error"
                        }
                        val hasDone = snapshot.jobs.any {
                            val st = it.status.lowercase()
                            st == "complete" || st == "error"
                        }
                        WorkstationTopActions(
                            menuOpen = workstationMenuOpen,
                            onToggleMenu = { workstationMenuOpen = it },
                            onOpenSearch = {
                                workstationMenuOpen = false
                                showSearchSheet = true
                            },
                            onOpenAdd = {
                                workstationMenuOpen = false
                                addDialogText = ""
                                showAddDialog = true
                            },
                            onPauseAll = {
                                scope.launch {
                                    val res = client.pauseAll()
                                    if (!res.ok) showToast(res.error ?: "Unable to pause", true)
                                }
                            },
                            onResumeAll = {
                                val pausedJobs = snapshot.jobs.filter { it.status.equals("paused", ignoreCase = true) }
                                runWithMalwareConfirm(pausedJobs) {
                                    runWithBatteryConfirm {
                                        scope.launch {
                                            val res = client.resumeAll()
                                            if (!res.ok) showToast(res.error ?: "Unable to resume", true)
                                        }
                                    }
                                }
                            },
                            onClearFinished = { confirmClearFinished = true },
                            onSelectMultiple = {
                                snapshot.jobs.firstOrNull()?.let { selectedJobIds = setOf(it.id) }
                            },
                            onPollRss = {
                                scope.launch {
                                    val res = client.pollRssNow()
                                    showToast(res.message ?: res.error ?: "RSS checked", !res.ok)
                                }
                            },
                            onOpenEngineStats = {
                                scope.launch {
                                    engineStatsSnapshot = client.getEngineStats()
                                    showEngineStatsDialog = true
                                }
                            },
                            hasJobs = hasJobs,
                            hasActive = hasActive,
                            hasPaused = hasPaused,
                            hasDone = hasDone,
                            hasRss = settings.rssFeeds.isNotEmpty(),
                        )
                    }
                    KyokoTab.Upload -> HeaderSegmentedPair(
                        startIcon = KyokoIconName.FolderOpen,
                        startContentDescription = "Pick folder",
                        onStartClick = onPickUploadFolder,
                        endIcon = KyokoIconName.File,
                        endContentDescription = "Pick file",
                        onEndClick = onPickUploadFile,
                    )
                    KyokoTab.Library -> HeaderSegmentedPair(
                        startIcon = KyokoIconName.Search,
                        startContentDescription = "Search library",
                        onStartClick = { librarySearchOpen = !librarySearchOpen },
                        endIcon = KyokoIconName.Eraser,
                        endContentDescription = "Clear history range",
                        onEndClick = { showClearRangeDialog = true },
                        startEnabled = historyItems.isNotEmpty(),
                        endEnabled = historyItems.isNotEmpty(),
                    )
                    KyokoTab.Settings -> Unit
                }
            },
            toast = toast,
            onDismissToast = { toast = null },
            renderToastInsideShell = false,
            hideDock = showSearchSheet || inspectJobId != null || inspectUpload != null ||
                libraryDetail != null || offlineInspect != null || filesTarget != null,
            leadingBadgeAction = {
                scope.launch {
                    engineStatsSnapshot = client.getEngineStats()
                    showEngineStatsDialog = true
                }
            },
        ) {
            Box(modifier = Modifier.fillMaxSize()) {
                AnimatedContent(
                    targetState = selectedTab,
                    transitionSpec = {
                        ContentTransform(
                            targetContentEnter = fadeIn(KyokoMotion.pageEnterTween()) + slideInVertically(KyokoMotion.pageEnterTween()) { it / 28 },
                            initialContentExit = fadeOut(KyokoMotion.fastFadeTween()),
                            sizeTransform = null,
                        )
                    },
                    label = "tabSwitch",
                    modifier = Modifier.fillMaxSize(),
                ) { tab ->
                    when (tab) {
                        KyokoTab.Workstation -> WorkstationScreen(
                            snapshot = snapshot,
                            listState = wsListState,
                            heroProgress = heroProgress,
                            selectedJobIds = selectedJobIds,
                            onToggleSelectJob = { id ->
                                selectedJobIds = if (id in selectedJobIds) selectedJobIds - id else selectedJobIds + id
                            },
                            onEnterSelection = { id -> selectedJobIds = setOf(id) },
                            onOpenAddModal = {
                                addDialogText = ""
                                showAddDialog = true
                            },
                            onOpenTorrentPicker = onPickTorrentFiles,
                            onOpenSearchSheet = { showSearchSheet = true },
                            onInspectJob = { inspectJobId = it.id },
                            onTogglePauseJob = { job ->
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
                            greetingOverride = emptyGreetingOverride,
                            busy = actions.busy,
                            isOffline = isOffline,
                            historyItems = historyItems,
                            lastSeenLibraryAtSec = lastSeenLibraryAtSec,
                            onOpenLibrary = { selectedTab = KyokoTab.Library },
                        )

                        KyokoTab.Upload -> UploadScreen(
                            uploads = uploads,
                            seedingHashes = snapshot.jobs
                                .filter { it.status.equals("seeding", ignoreCase = true) }
                                .map { it.infoHash.lowercase() }
                                .toSet(),
                            listState = upListState,
                            heroProgress = heroProgress,
                            pickedPath = pickedUploadPath,
                            creating = creatingTorrent,
                            hashProgress = hashProgress,
                            selectedUploadIds = selectedUploadIds,
                            onToggleSelectUpload = { id ->
                                selectedUploadIds = if (id in selectedUploadIds) selectedUploadIds - id else selectedUploadIds + id
                            },
                            onEnterSelection = { id -> selectedUploadIds = setOf(id) },
                            onPickFolder = onPickUploadFolder,
                            onPickFile = onPickUploadFile,
                            onClearPath = onClearUploadPath,
                            onCreateAndSeed = { path, name, trackers, comment, pieceLen, priv ->
                                creatingTorrent = true
                                hashProgress = 0f
                                scope.launch {
                                    val res = client.createAndSeedTorrent(path, name, trackers, comment, pieceLen, priv)
                                    creatingTorrent = false
                                    uploads = client.listUploads()
                                    if (res.ok) {
                                        onClearUploadPath()
                                        showToast("Created & seeding ${res.name}")
                                    } else {
                                        showToast(res.error ?: "Torrent creation failed", true)
                                    }
                                }
                            },
                            onInspectUpload = { inspectUpload = it },
                            busy = actions.busy,
                            advancedMode = advancedSettings,
                        )

                        KyokoTab.Library -> LibraryScreen(
                            items = historyItems,
                            liveJobs = snapshot.jobs,
                            categories = settings.categories,
                            listState = libListState,
                            heroProgress = heroProgress,
                            showSearchBar = librarySearchOpen,
                            selectedIds = selectedHistoryIds,
                            busy = actions.busy,
                            onToggleSelect = { id ->
                                selectedHistoryIds = if (id in selectedHistoryIds) selectedHistoryIds - id else selectedHistoryIds + id
                            },
                            onEnterSelection = { id -> selectedHistoryIds = setOf(id) },
                            onOpenItem = { libraryDetail = it },
                            itemMenu = { item ->
                                val live = liveJobFor(item.infoHash)
                                libraryMenu(
                                    item = item,
                                    hasFiles = contentOf(item.jobDir, item.name) != null,
                                    isLive = live != null,
                                    isSeeding = live?.status.equals("seeding", ignoreCase = true),
                                    handlers = libraryHandlers,
                                )
                            },
                        )

                        KyokoTab.Settings -> SettingsScreen(
                            settings = settings,
                            currentPage = settingsSubPage,
                            onNavigate = { settingsSubPage = it },
                            listState = setListState,
                            heroProgress = heroProgress,
                            advancedMode = advancedSettings,
                            hasAllFilesAccess = hasAllFilesAccess,
                            storageUsed = snapshot.storageUsed,
                            vmFree = snapshot.vmFree,
                            notificationsGranted = notificationsGranted,
                            onUpdate = { next, restart ->
                                scope.launch {
                                    val res = client.updateSettings(next, restart)
                                    if (!res.ok) showToast(res.error ?: "Failed updating settings", true)
                                    else if (restart) showToast("Engine restarted cleanly")
                                }
                            },
                            onPickDownloadFolder = onPickDownloadFolder,
                            onRequestAllFilesAccess = onRequestAllFilesAccess,
                            onRequestNotificationPerm = onRequestNotificationPerm,
                            onPollRssNow = {
                                scope.launch {
                                    val res = client.pollRssNow()
                                    showToast(res.message ?: res.error ?: "Polled RSS feeds", !res.ok)
                                }
                            },
                            onExportE2ee = { pass -> client.exportE2eeBackup(pass) },
                            onImportE2ee = { raw, pass -> client.importE2eeBackup(raw, pass) },
                            onExportPlainJson = { client.exportSettingsJson() },
                            onLoadLogs = { client.getLogs() },
                            onResetSettings = {
                                scope.launch {
                                    client.resetSettings()
                                    showToast("Settings restored to defaults")
                                }
                            },
                            onClearDownloadedFiles = {
                                scope.launch {
                                    val res = client.clearDownloadedFiles()
                                    showToast(res.message ?: res.error ?: "Cleared stored files", !res.ok)
                                }
                            },
                            onDeleteAllData = {
                                scope.launch {
                                    val res = client.deleteAllUserData()
                                    MediaExportHelper.forgetPublished(context)
                                    historyItems = emptyList()
                                    uploads = emptyList()
                                    showToast(res.message ?: "Data deleted", !res.ok)
                                }
                            },
                            onPanicWipe = {
                                scope.launch {
                                    val res = client.panicWipe()
                                    withContext(Dispatchers.IO) { MediaExportHelper.wipeAllLocalCaches(context) }
                                    lastSeenLibraryAtSec = 0L
                                    historyItems = emptyList()
                                    uploads = emptyList()
                                    showToast(res.message ?: "Local traces wiped", !res.ok)
                                }
                            },
                            onOpenUpdates = { showUpdatesDialog = true },
                            onNotifyToast = ::showToast,
                            onToggleAdvancedMode = { advancedSettings = it },
                        )
                    }
                }
            }
        }

            // Sheets & Modals overlay above KyokoShell & BottomDock
            SearchTorrentsSheet(
                    visible = showSearchSheet,
                    isOffline = isOffline,
                    defaultSource = settings.searchSourceDefault,
                    defaultMinSeeders = settings.minSeedersDefault,
                    customSources = settings.customSearchUrls,
                    initialResults = initialSearchResults,
                    initialQuery = initialSearchQuery,
                    onDismiss = { showSearchSheet = false },
                    onExecuteSearch = { q, src, sort, seeds, page ->
                        val resp = client.searchTorrents(q, src, sort, seeds, page)
                        if (resp.ok) Result.success(Triple(resp.results, resp.total, resp.totalPages))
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
                    onAddResultMagnet = { item ->
                        val free = snapshot.vmFree
                        if (free > 0L && item.sizeBytes > free) {
                            showToast("Not enough storage (${com.kyoko.app.util.Formatters.formatBytes(free)} free)", true)
                            false
                        } else {
                            if (free in 1L..(512L * 1024L * 1024L)) {
                                showToast("Low storage: ${com.kyoko.app.util.Formatters.formatBytes(free)} free", true)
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
                        MediaExportHelper.copySensitiveToClipboard(context, "Magnet URI", mag)
                        showToast("Magnet URI copied")
                    },
                )

                val detailEntry = libraryDetail
                val detailLive = detailEntry?.let { liveJobFor(it.infoHash) }
                LibraryDetailSheet(
                    item = detailEntry,
                    hasFiles = detailEntry != null && contentOf(detailEntry.jobDir, detailEntry.name) != null,
                    isLive = detailLive != null,
                    isSeeding = detailLive?.status.equals("seeding", ignoreCase = true),
                    handlers = libraryHandlers,
                    onDismiss = { libraryDetail = null },
                )

                pendingHistoryRename?.let { target ->
                    RenameHistoryDialog(
                        item = target,
                        onDismiss = { pendingHistoryRename = null },
                        onConfirm = { newName ->
                            pendingHistoryRename = null
                            scope.launch {
                                val res = client.renameHistoryEntry(target.id, newName)
                                if (res.ok) {
                                    historyItems = client.listHistory()
                                    showToast("Renamed")
                                } else {
                                    showToast(res.error ?: "Could not rename entry", true)
                                }
                            }
                        },
                    )
                }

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
                    queueIndex = inspectedQueueIdx,
                    queueSize = activeQueueJobs.size,
                    onDismiss = {
                        inspectJobId = null
                        offlineInspect = null
                    },
                    onLoadDetails = { id ->
                        if (offlineJob != null && offlineJob.id == id && offlineEntry != null) {
                            val root = contentOf(offlineEntry.jobDir, offlineEntry.name)
                            withContext(Dispatchers.IO) { offlineEntry.toOfflineDetails(offlineJob, ContentFiles.listFiles(root)) }
                        } else {
                            client.getJobDetails(id)
                        }
                    },
                    onRequestRemove = offlineEntry?.takeIf { offlineJob != null }?.let { entry ->
                        { pendingHistoryDelete = listOf(entry) }
                    },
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
                                // Pause (not remove) before a move takes one file away; the other files stay queued.
                                actions.requestSave(
                                    SaveRequest(target.absolutePath, target.name, target) {
                                        val liveId = liveJobFor(jobInfoHash)?.id ?: jobIdAtOpen
                                        liveId?.let { client.pauseJob(it) }
                                    },
                                )
                            },
                            KyokoMenuItem("share", "Share", KyokoIconName.UploadDrop, enabled = ready) {
                                MediaExportHelper.shareFileOrFolder(context, target.absolutePath)
                            },
                        )
                    },
                    onLoadEngineStats = { client.getEngineStats() },
                    onScanSecurity = { id -> client.scanJobSecurity(id) },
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
                            showToast("Already creating a ZIP archive…")
                        } else {
                            zipBusy = true
                            scope.launch {
                                try {
                                    val z = client.zipPaths(paths, archive)
                                    if (z.ok && z.zipPath.isNotBlank()) {
                                        actions.requestSaveZip(File(z.zipPath), z.filename)
                                    } else {
                                        showToast(z.error ?: "ZIP creation failed", true)
                                    }
                                } finally {
                                    zipBusy = false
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
                    onShowQr = ::openQr,
                    onNotifyToast = { showToast(it) },
                )

                val uploadSeedingActive = inspectUpload?.let { up ->
                    snapshot.jobs.any {
                        it.infoHash.equals(up.infoHash, ignoreCase = true) && it.status.equals("seeding", ignoreCase = true)
                    }
                } ?: false
                UploadDetailSheet(
                    record = inspectUpload,
                    isSeeding = uploadSeedingActive,
                    onToggleSeeding = { hash, enable ->
                        scope.launch {
                            val res = client.setSeedingForHash(hash, enable)
                            val finalRes = if (!res.ok && !enable) {
                                val live = liveJobFor(hash)
                                if (live != null) client.pauseJob(live.id) else res
                            } else res
                            showToast(finalRes.message ?: finalRes.error ?: "Updated seeding", !finalRes.ok)
                        }
                    },
                    onDismiss = { inspectUpload = null },
                    onShowQr = ::openQr,
                    onShareTorrentFile = onShareFileOrFolder,
                    onDeleteRecord = { id ->
                        scope.launch {
                            pendingUploadDelete = uploads.filter { it.id == id }
                        }
                    },
                    onCopied = { showToast("Magnet URI copied") },
                )

                AddTransferDialog(
                    visible = showAddDialog,
                    categories = settings.categories,
                    initialText = addDialogText,
                    defaultStartPaused = settings.startPaused,
                    onDismiss = {
                        showAddDialog = false
                        addDialogText = ""
                    },
                    onPickTorrentFiles = onPickTorrentFiles,
                    onSubmit = { raw, cat, paused ->
                        scope.launch {
                            val free = snapshot.vmFree
                            if (free in 1L..(512L * 1024L * 1024L)) {
                                showToast("Low storage: ${com.kyoko.app.util.Formatters.formatBytes(free)} free", true)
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
                    onDismiss = { showEngineStatsDialog = false },
                    onRefresh = {
                        scope.launch {
                            engineStatsRefreshing = true
                            kotlinx.coroutines.delay(260L)
                            engineStatsSnapshot = client.getEngineStats()
                            engineStatsRefreshing = false
                        }
                    },
                )

                ClearRangeDialog(
                    visible = showClearRangeDialog,
                    onDismiss = { showClearRangeDialog = false },
                    onClearRange = { hours ->
                        scope.launch {
                            val res = client.deleteHistoryRange(hours)
                            historyItems = client.listHistory()
                            showToast(res.message ?: "Cleared history", !res.ok)
                        }
                    },
                )

                UpdatesDialog(
                    visible = showUpdatesDialog,
                    currentVersion = appVersion,
                    onDismiss = { showUpdatesDialog = false },
                )

                FilesSheet(
                    target = filesTarget,
                    actions = actions,
                    protectedRoots = ::protectedRoots,
                    onDismiss = { filesTarget = null },
                    onToast = ::showToast,
                )

                FileActionsHost(state = actions, protectedRoots = ::protectedRoots, onToast = ::showToast)

                pendingHistoryDelete?.takeIf { it.isNotEmpty() }?.let { doomed ->
                    val anyFiles = doomed.any { contentOf(it.jobDir, it.name) != null }
                    KyokoConfirmDialog(
                        title = if (doomed.size == 1) "Delete this entry?" else "Delete ${doomed.size} entries?",
                        body = if (doomed.size == 1) {
                            "\"${Formatters.truncateName(doomed.first().name)}\" leaves your library and stops seeding."
                        } else {
                            "They leave your library and stop seeding."
                        },
                        confirmLabel = "Delete",
                        danger = true,
                        checkboxLabel = when {
                            !anyFiles -> null
                            doomed.any { it.category == "Uploads" } -> "Also delete the files, including your own originals"
                            else -> "Also delete downloaded files"
                        },
                        onDismiss = { pendingHistoryDelete = null },
                        onConfirm = { deleteFiles ->
                            pendingHistoryDelete = null
                            libraryDetail = null
                            offlineInspect = null
                            selectedHistoryIds = emptySet()
                            actions.runBusy(doomed.map { it.id }) {
                                var failed = 0
                                doomed.forEach { entry ->
                                    val root = contentOf(entry.jobDir, entry.name)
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
                                val hashes = doomed.map { it.infoHash.lowercase() }.filter { it.isNotBlank() }.toSet()
                                val matching = client.listHistory()
                                    .filter { it.id in ids || it.infoHash.lowercase() in hashes }
                                    .map { it.id }
                                delay(350)
                                client.deleteHistoryItems(matching)
                                if (deleteFiles && hashes.isNotEmpty()) {
                                    val danglingUploadIds = client.listUploads()
                                        .filter { it.infoHash.lowercase() in hashes }
                                        .map { it.id }
                                    if (danglingUploadIds.isNotEmpty()) {
                                        client.removeUploads(danglingUploadIds)
                                        uploads = client.listUploads()
                                    }
                                }
                                historyItems = client.listHistory()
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
                        onConfirm = {
                            onConfirmPendingTorrent(torrentBytes)
                        },
                    )
                }

                pendingUploadDelete?.takeIf { it.isNotEmpty() }?.let { doomed ->
                    KyokoConfirmDialog(
                        title = if (doomed.size == 1) "Remove published torrent?" else "Remove ${doomed.size} published torrents?",
                        body = "Seeding stops and the entry is removed. Your source files stay unless you tick the box.",
                        confirmLabel = "Remove",
                        danger = true,
                        checkboxLabel = "Also delete the original source files",
                        onDismiss = { pendingUploadDelete = null },
                        onConfirm = { deleteFiles ->
                            pendingUploadDelete = null
                            selectedUploadIds = emptySet()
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
                                uploads = client.listUploads()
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
                        onDismiss = { pendingJobRemove = null },
                        onConfirm = { deleteFiles ->
                            pendingJobRemove = null
                            selectedJobIds = emptySet()
                            actions.runBusy(ids) {
                                delay(350)
                                val res = client.bulkAction("remove", ids, deleteFiles = deleteFiles)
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
                        onDismiss = { confirmClearFinished = false },
                        onConfirm = {
                            confirmClearFinished = false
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
                        body = "Battery is at or below your ${settings.minBatteryPercent}% limit. Start anyway?",
                        confirmLabel = "Start anyway",
                        onDismiss = { pendingBatteryConfirm = null },
                        onConfirm = {
                            pendingBatteryConfirm = null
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
                        onDismiss = { pendingMalwareConfirm = null },
                        onConfirm = {
                            pendingMalwareConfirm = null
                            proceed()
                        },
                    )
                }

                qrModalState?.let { (title, magnet, matrix) ->
                    QrCodeDialog(
                        title = title,
                        magnet = magnet,
                        qr = matrix,
                        onDismiss = { qrModalState = null },
                        onCopied = { showToast("Magnet URI copied") },
                    )
                }

                // Hoisted toast overlay rendered above all bottom sheets
                AnimatedVisibility(
                    visible = toast != null,
                    enter = fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically { it / 2 },
                    exit = fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically { it / 2 },
                    modifier = Modifier
                        .align(Alignment.BottomCenter)
                        .navigationBarsPadding()
                        .widthIn(max = 520.dp)
                        .padding(start = 18.dp, end = 18.dp, bottom = 76.dp),
                ) {
                    toast?.let { msg ->
                        KyokoToastBanner(toast = msg, onDismiss = { toast = null })
                    }
                }
            }
        }
    }
}

private fun HistoryItemUi.toOfflineJob() = JobUi(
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

private fun HistoryItemUi.toOfflineDetails(job: JobUi, files: List<File>) = JobDetailsUi(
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
