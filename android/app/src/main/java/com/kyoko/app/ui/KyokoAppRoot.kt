package com.kyoko.app.ui

import android.content.Context
import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.ContentTransform
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.animation.AnimatedVisibility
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
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.AnnotatedString
import com.kyoko.app.engine.EngineEvent
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.QrMatrixUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.engine.ToastMessage
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.files.FileActionsHost
import com.kyoko.app.ui.files.FilesSheet
import com.kyoko.app.ui.files.FilesTarget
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
import com.kyoko.app.ui.screens.library.LibraryScreen
import com.kyoko.app.ui.screens.library.libraryMenu
import com.kyoko.app.ui.screens.library.mergeLibrary
import com.kyoko.app.ui.screens.settings.SettingsScreen
import com.kyoko.app.ui.screens.settings.SettingsSubPage
import com.kyoko.app.ui.screens.upload.UploadScreen
import com.kyoko.app.ui.screens.workstation.WorkstationScreen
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
    appVersion: String = "1.4.0",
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
    var showUpdatesDialog by remember(initialShowUpdatesDialog) { mutableStateOf(initialShowUpdatesDialog) }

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
                MainActivity.ACTION_OPEN_UPDATES -> {
                    showUpdatesDialog = true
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

    var selectedJobIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var filteredLibraryIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var filteredUploadIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var selectedUploadIds by remember { mutableStateOf<Set<String>>(emptySet()) }
    var selectedHistoryIds by remember { mutableStateOf<Set<String>>(emptySet()) }

    var uploads by remember { mutableStateOf<List<UploadRecordUi>>(emptyList()) }
    var historyItems by remember { mutableStateOf<List<HistoryItemUi>>(emptyList()) }
    var libraryBookmarkedHashes by remember { mutableStateOf<Set<String>>(emptySet()) }
    var allBookmarkedKeys by remember { mutableStateOf<Set<String>>(emptySet()) }
    var bookmarkBusyKeys by remember { mutableStateOf<Set<String>>(emptySet()) }
    var libraryRefreshRev by remember { mutableIntStateOf(0) }
    fun handleBookmarkToggled(infoHash: String, magnet: String, saved: Boolean) {
        val keys = bookmarkKeysFor(infoHash, magnet)
        val ih = infoHash.trim().lowercase()
        if (saved) {
            allBookmarkedKeys = allBookmarkedKeys + keys
            if (ih.isNotEmpty()) libraryBookmarkedHashes = libraryBookmarkedHashes + ih
        } else {
            allBookmarkedKeys = allBookmarkedKeys - keys
            libraryBookmarkedHashes = libraryBookmarkedHashes - keys
        }
        libraryRefreshRev++
    }
    LaunchedEffect(libraryRefreshRev, showSearchSheet) {
        val bmPage = runCatching {
            client.listHistoryPage(status = "bookmarked", offset = 0, limit = 100)
        }.getOrNull()
        if (bmPage != null) {
            val keys = buildSet {
                bmPage.items.forEach { h ->
                    addAll(bookmarkKeysFor(h.infoHash, h.magnet))
                }
            }
            allBookmarkedKeys = keys
        }
    }
    var uploadRefreshRev by remember { mutableIntStateOf(0) }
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

    fun runWithMalwareConfirm(jobsToResume: List<JobUi>, action: () -> Unit) {
        val flagged = jobsToResume.filter { it.malwareDetected }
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
                historyItems = client.listHistoryPage(limit = 50).items
            }
            KyokoTab.Upload -> Unit
            KyokoTab.Library -> {
                val nowSec = System.currentTimeMillis() / 1000L
                val seenAt = maxOf(nowSec, historyItems.maxOfOrNull { it.finishedAt } ?: 0L)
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

    fun contentOf(jobDir: String, name: String, infoHash: String = ""): File? {
        val roots = protectedRoots()
        val rootCanons = roots.filter { it.isNotBlank() }.map { canonicalStr(File(it)) }.toSet()
        return ContentFiles.contentRoot(jobDir, name, roots)
            // A shared folder or file can carry a custom/renamed display name; its upload record knows the real path.
            ?: uploads.firstOrNull { up ->
                if (up.targetPath.isBlank()) return@firstOrNull false
                val hashMatches = infoHash.isNotBlank() && up.infoHash.equals(infoHash, ignoreCase = true)
                val nameMatches = infoHash.isBlank() && up.name == name
                if (!hashMatches && !nameMatches) return@firstOrNull false
                if (hashMatches) return@firstOrNull true
                val targetCanon = canonicalStr(File(up.targetPath))
                val jobCanon = if (jobDir.isBlank()) "" else canonicalStr(File(jobDir))
                targetCanon == jobCanon || (File(up.targetPath).isFile && canonicalStr(File(up.targetPath).parentFile ?: File(jobDir)) == jobCanon)
            }
                ?.let { File(it.targetPath) }
                ?.takeIf { it.exists() && canonicalStr(it) !in rootCanons }
            // Published entries store their exact file or folder in jobDir; allow direct resolution
            // even before the paged Upload tab refreshes or when a folder has a custom torrent name.
            ?: jobDir.takeIf { it.isNotBlank() && '\u0000' !in it && '\\' !in it }
                ?.let(::File)
                ?.takeIf { candidate ->
                    candidate.exists() &&
                        !runCatching { java.nio.file.Files.isSymbolicLink(candidate.toPath()) }.getOrDefault(false) &&
                        canonicalStr(candidate) !in rootCanons &&
                        (candidate.isFile || (candidate.isDirectory && ContentFiles.hasAnyFile(candidate)))
                }
    }

    fun liveJobFor(infoHash: String): JobUi? =
        client.snapshot.value.jobs.find { infoHash.isNotBlank() && it.infoHash.equals(infoHash, ignoreCase = true) }

    fun playItem(item: HistoryItemUi) {
        val root = contentOf(item.jobDir, item.lookupName, item.infoHash) ?: return showToast("Files were moved or deleted", true)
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

    val libraryHandlers = buildLibraryHandlers(
        context = context,
        scope = scope,
        client = client,
        actions = actions,
        playItem = ::playItem,
        contentOf = ::contentOf,
        liveJobFor = ::liveJobFor,
        onOpenFiles = { filesTarget = it },
        onOpenQr = ::openQr,
        onRename = { item ->
            libraryDetail = null
            pendingHistoryRename = item
        },
        onInspectLive = { inspectJobId = it },
        onInspectOffline = { offlineInspect = it },
        onDelete = { pendingHistoryDelete = listOf(it) },
        onHistoryRefreshed = {
            if (it.isNotEmpty() && selectedTab != KyokoTab.Library) {
                historyItems = it
            }
            libraryRefreshRev++
        },
        bookmarkBusyKeys = { bookmarkBusyKeys },
        onBookmarkBusyChanged = { keys, busy ->
            bookmarkBusyKeys = if (busy) bookmarkBusyKeys + keys else bookmarkBusyKeys - keys
        },
        onBookmarkToggled = ::handleBookmarkToggled,
        runWithBatteryConfirm = ::runWithBatteryConfirm,
        onSwitchToWorkstation = {
            libraryDetail = null
            selectedTab = KyokoTab.Workstation
        },
        showToast = ::showToast,
    )

    Formatters.use24HourTime = settings.timeFormat == "24h"
    val systemHaptics = LocalHapticFeedback.current
    val effectiveHaptics = if (settings.hapticsEnabled) systemHaptics else NoOpHapticFeedback
    KyokoTheme(themeMode = settings.theme, fontPresetKey = settings.uiFont) {
        CompositionLocalProvider(
            LocalHapticFeedback provides effectiveHaptics,
            LocalKyokoHapticsEnabled provides settings.hapticsEnabled,
        ) {
        val focusManager = LocalFocusManager.current
        val keyboardController = LocalSoftwareKeyboardController.current
        Box(
            modifier = Modifier
                .fillMaxSize()
                .pointerInput(Unit) {
                    detectTapGestures(onTap = {
                        focusManager.clearFocus(force = true)
                        keyboardController?.hide()
                    })
                },
        ) {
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
                                        val allActive = snapshot.jobs.filter {
                                            val st = it.status.lowercase()
                                            st != "seeding" && st != "complete" && st != "completed" && it.pct < 99.9
                                        }.map { it.id }.toSet()
                                        selectedJobIds = if (allActive.isNotEmpty() && selectedJobIds.containsAll(allActive)) {
                                            emptySet()
                                        } else {
                                            allActive
                                        }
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
                                    onClick = {
                                        val targetIds = filteredUploadIds.ifEmpty { uploads.map { it.id }.toSet() }
                                        selectedUploadIds = if (targetIds.isNotEmpty() && selectedUploadIds.containsAll(targetIds)) {
                                            emptySet()
                                        } else {
                                            targetIds
                                        }
                                    },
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
                                    contentDescription = "Select all",
                                    onClick = {
                                        val targetIds = filteredLibraryIds.ifEmpty {
                                            mergeLibrary(historyItems, snapshot.jobs).map { it.id }.toSet()
                                        }
                                        selectedHistoryIds = if (targetIds.isNotEmpty() && selectedHistoryIds.containsAll(targetIds)) {
                                            emptySet()
                                        } else {
                                            targetIds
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
                        val wsQueueJobs = snapshot.jobs.filter { job ->
                            val st = job.status.lowercase()
                            val isUpload = job.category.equals("Uploads", ignoreCase = true)
                            val isDoneOrSeeding = st == "seeding" || st == "complete" || st == "completed" || job.pct >= 99.9
                            !isUpload && !isDoneOrSeeding
                        }
                        val hasJobs = wsQueueJobs.isNotEmpty()
                        val hasActive = wsQueueJobs.any {
                            val st = it.status.lowercase()
                            st == "downloading" || st == "resolving" || st == "checking"
                        }
                        val hasPaused = wsQueueJobs.any {
                            val st = it.status.lowercase()
                            st == "paused" || st == "queued" || st == "error" || st == "failed"
                        }
                        val hasDone = wsQueueJobs.any {
                            val st = it.status.lowercase()
                            st == "error" || st == "failed"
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
                                val pausedJobs = wsQueueJobs.filter { it.status.equals("paused", ignoreCase = true) }
                                val flaggedIds = pausedJobs.filter { it.malwareDetected }.map { it.id }
                                runWithMalwareConfirm(pausedJobs) {
                                    runWithBatteryConfirm {
                                        scope.launch {
                                            val res = client.resumeAll()
                                            var lastErr = if (!res.ok) res.error else null
                                            flaggedIds.forEach { fid ->
                                                val r2 = client.resumeJob(fid)
                                                if (!r2.ok && r2.error != null) lastErr = r2.error
                                            }
                                            if (lastErr != null) showToast(lastErr, true)
                                        }
                                    }
                                }
                            },
                            onClearFinished = { confirmClearFinished = true },
                            onSelectMultiple = {
                                wsQueueJobs.firstOrNull()?.let { selectedJobIds = setOf(it.id) }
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
                        startEnabled = snapshot.historyCount > 0 || snapshot.jobs.isNotEmpty(),
                        endEnabled = snapshot.historyCount > 0,
                    )
                    KyokoTab.Settings -> Unit
                }
            },
            toast = toast,
            onDismissToast = { toast = null },
            renderToastInsideShell = false,
            hideDock = showSearchSheet || inspectJobId != null || inspectUpload != null ||
                libraryDetail != null || offlineInspect != null || filesTarget != null,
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
                            onCreateAndSeed = { path, name, trackers, comment, pieceLen, priv, webSeeds ->
                                creatingTorrent = true
                                hashProgress = 0f
                                scope.launch {
                                    val res = client.createAndSeedTorrent(path, name, trackers, comment, pieceLen, priv, webSeeds)
                                    creatingTorrent = false
                                    if (res.ok) {
                                        uploads = runCatching { client.listUploads() }.getOrDefault(uploads)
                                        uploadRefreshRev++
                                        libraryRefreshRev++
                                        onClearUploadPath()
                                        val threshold = settings.minBatteryPercent
                                        val (pct, charging) = (context.applicationContext as? com.kyoko.app.KyokoApplication)
                                            ?.currentBatteryState() ?: (100 to true)
                                        val lowBat = threshold > 0 && !charging && pct <= threshold
                                        showToast(
                                            if (lowBat) "Published ${res.name} (paused: low battery)"
                                            else "Created & seeding ${res.name}",
                                        )
                                    } else {
                                        showToast(res.error ?: "Torrent creation failed", true)
                                    }
                                }
                            },
                            onInspectUpload = { inspectUpload = it },
                            busy = actions.busy,
                            advancedMode = advancedSettings,
                            onFilteredIdsChanged = { filteredUploadIds = it },
                            onFetchPage = { q, off, lim -> client.listUploadsPage(query = q, offset = off, limit = lim) },
                            refreshRev = uploadRefreshRev,
                            onWindowChanged = { window -> uploads = window },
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
                            onFilteredIdsChanged = { filteredLibraryIds = it },
                            onFetchPage = { q, cat, st, sort, off, lim ->
                                client.listHistoryPage(query = q, category = cat, status = st, sort = sort, offset = off, limit = lim)
                            },
                            refreshRev = libraryRefreshRev,
                            onWindowChanged = { window, bmHashes ->
                                historyItems = window
                                libraryBookmarkedHashes = bmHashes
                            },
                            itemMenu = { item ->
                                val live = liveJobFor(item.infoHash)
                                val _rev = actions.revision
                                val hasRealFiles = ContentFiles.hasAnyFile(contentOf(item.jobDir, item.lookupName, item.infoHash))
                                val isBmInLib = isHistoryItemBookmarked(
                                    item = item,
                                    bookmarkedKeys = allBookmarkedKeys,
                                    libraryBookmarkedHashes = libraryBookmarkedHashes,
                                    historyItems = historyItems,
                                )
                                libraryMenu(
                                    item = item,
                                    hasFiles = hasRealFiles,
                                    isLive = live != null,
                                    isSeeding = live?.status.equals("seeding", ignoreCase = true) && hasRealFiles,
                                    handlers = libraryHandlers,
                                    isBookmarkedInLibrary = isBmInLib,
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
                                val res = client.pollRssNow()
                                showToast(res.message ?: res.error ?: "Polled RSS feeds", !res.ok)
                            },
                            onExportE2ee = { pass -> client.exportE2eeBackup(pass) },
                            onImportE2ee = { raw, pass ->
                                client.importE2eeBackup(raw, pass).also {
                                    if (it.ok) {
                                        libraryRefreshRev++
                                        uploadRefreshRev++
                                    }
                                }
                            },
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
                                    libraryBookmarkedHashes = emptySet()
                                    allBookmarkedKeys = emptySet()
                                    libraryRefreshRev++
                                    uploadRefreshRev++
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
                                    libraryBookmarkedHashes = emptySet()
                                    allBookmarkedKeys = emptySet()
                                    libraryRefreshRev++
                                    uploadRefreshRev++
                                    showToast(res.message ?: "Local traces wiped", !res.ok)
                                }
                            },
                            onOpenUpdates = { showUpdatesDialog = true },
                            onVerifyThreatApiKey = { provider, key -> client.verifyThreatApiKey(provider, key) },
                            onNotifyToast = ::showToast,
                            onToggleAdvancedMode = { advancedSettings = it },
                        )
                    }
                }
            }
        }

            // Sheets & Modals overlay above KyokoShell & BottomDock
            KyokoSecondarySheetsOverlay(
                context = context,
                scope = scope,
                client = client,
                snapshot = snapshot,
                actions = actions,
                appVersion = appVersion,
                isOffline = isOffline,
                showSearchSheet = showSearchSheet,
                onDismissSearchSheet = { showSearchSheet = false },
                initialSearchResults = initialSearchResults,
                initialSearchQuery = initialSearchQuery,
                historyItems = historyItems,
                bookmarkedKeys = allBookmarkedKeys,
                libraryBookmarkedHashes = libraryBookmarkedHashes,
                onBookmarkToggled = ::handleBookmarkToggled,
                libraryDetail = libraryDetail,
                onDismissLibraryDetail = { libraryDetail = null },
                libraryHandlers = libraryHandlers,
                pendingHistoryRename = pendingHistoryRename,
                onDismissHistoryRename = { pendingHistoryRename = null },
                onHistoryRefreshed = {
                    if (it.isNotEmpty() && selectedTab != KyokoTab.Library) {
                        historyItems = it
                    }
                    libraryRefreshRev++
                },
                onUploadsRefreshed = {
                    if (it.isNotEmpty()) {
                        uploads = it
                    }
                    uploadRefreshRev++
                },
                inspectUpload = inspectUpload,
                onDismissInspectUpload = { inspectUpload = null },
                onShareFileOrFolder = onShareFileOrFolder,
                onOpenFiles = { filesTarget = it },
                onRequestUploadDeleteById = { id ->
                    val target = inspectUpload?.takeIf { it.id == id } ?: uploads.firstOrNull { it.id == id }
                    if (target != null) pendingUploadDelete = listOf(target)
                },
                showAddDialog = showAddDialog,
                addDialogText = addDialogText,
                onDismissAddDialog = {
                    showAddDialog = false
                    addDialogText = ""
                },
                onPickTorrentFiles = onPickTorrentFiles,
                showEngineStatsDialog = showEngineStatsDialog,
                engineStatsSnapshot = engineStatsSnapshot,
                engineStatsRefreshing = engineStatsRefreshing,
                onDismissEngineStats = { showEngineStatsDialog = false },
                onRefreshEngineStats = {
                    scope.launch {
                        engineStatsRefreshing = true
                        kotlinx.coroutines.delay(260L)
                        engineStatsSnapshot = client.getEngineStats()
                        engineStatsRefreshing = false
                    }
                },
                showClearRangeDialog = showClearRangeDialog,
                onDismissClearRange = { showClearRangeDialog = false },
                showUpdatesDialog = showUpdatesDialog,
                onDismissUpdates = { showUpdatesDialog = false },
                contentOf = ::contentOf,
                liveJobFor = ::liveJobFor,
                runWithBatteryConfirm = ::runWithBatteryConfirm,
                onShowQr = ::openQr,
                showToast = ::showToast,
            )

                KyokoInspectorOverlay(
                    context = context,
                    scope = scope,
                    client = client,
                    snapshot = snapshot,
                    actions = actions,
                    inspectJobId = inspectJobId,
                    offlineInspect = offlineInspect,
                    zipBusy = zipBusy,
                    onSetZipBusy = { zipBusy = it },
                    onDismiss = {
                        inspectJobId = null
                        offlineInspect = null
                    },
                    onRequestHistoryDelete = { entry -> pendingHistoryDelete = listOf(entry) },
                    contentOf = ::contentOf,
                    liveJobFor = ::liveJobFor,
                    runWithMalwareConfirm = ::runWithMalwareConfirm,
                    runWithBatteryConfirm = ::runWithBatteryConfirm,
                    onShowQr = ::openQr,
                    showToast = ::showToast,
                )

                FilesSheet(
                    target = filesTarget,
                    actions = actions,
                    protectedRoots = ::protectedRoots,
                    onDismiss = { filesTarget = null },
                    onToast = ::showToast,
                )

                FileActionsHost(state = actions, protectedRoots = ::protectedRoots, onToast = ::showToast)

                KyokoAppConfirmDialogs(
                    context = context,
                    scope = scope,
                    client = client,
                    actions = actions,
                    minBatteryPercent = settings.minBatteryPercent,
                    protectedRoots = ::protectedRoots,
                    contentOf = ::contentOf,
                    liveJobFor = ::liveJobFor,
                    pendingHistoryDelete = pendingHistoryDelete,
                    onDismissHistoryDelete = { pendingHistoryDelete = null },
                    onHistoryDeleted = { newHist, newUps ->
                        libraryDetail = null
                        offlineInspect = null
                        selectedHistoryIds = emptySet()
                        historyItems = newHist
                        libraryRefreshRev++
                        if (newUps != null) {
                            uploads = newUps
                            uploadRefreshRev++
                        }
                    },
                    pendingTorrentImport = pendingTorrentImport,
                    onDismissPendingTorrent = onDismissPendingTorrent,
                    onConfirmPendingTorrent = onConfirmPendingTorrent,
                    pendingUploadDelete = pendingUploadDelete,
                    onDismissUploadDelete = { pendingUploadDelete = null },
                    onUploadsDeleted = { newUps ->
                        selectedUploadIds = emptySet()
                        uploads = newUps
                        uploadRefreshRev++
                        libraryRefreshRev++
                    },
                    pendingJobRemove = pendingJobRemove,
                    onDismissJobRemove = { pendingJobRemove = null },
                    onJobsRemoved = { selectedJobIds = emptySet() },
                    confirmClearFinished = confirmClearFinished,
                    onDismissClearFinished = { confirmClearFinished = false },
                    pendingBatteryConfirm = pendingBatteryConfirm,
                    onDismissBatteryConfirm = { pendingBatteryConfirm = null },
                    pendingMalwareConfirm = pendingMalwareConfirm,
                    onDismissMalwareConfirm = { pendingMalwareConfirm = null },
                    qrModalState = qrModalState,
                    onDismissQr = { qrModalState = null },
                    showToast = ::showToast,
                )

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
