package com.kyoko.app.ui

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.lazy.rememberLazyListState
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.derivedStateOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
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
import com.kyoko.app.ui.components.QrCodeDialog
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.navigation.HeaderCircleButton
import com.kyoko.app.ui.navigation.HeaderSegmentedPair
import com.kyoko.app.ui.navigation.KyokoShell
import com.kyoko.app.ui.navigation.KyokoTab
import com.kyoko.app.ui.navigation.WorkstationTopActions
import com.kyoko.app.ui.screens.library.ClearRangeDialog
import com.kyoko.app.ui.screens.library.LibraryScreen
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
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch

@Composable
fun KyokoAppRoot(
    client: KyokoEngineClient,
    appVersion: String = "1.2.0",
    pickedUploadPath: String = "",
    initialTab: KyokoTab = KyokoTab.Workstation,
    initialAddText: String = "",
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
    onPickDownloadFolder: () -> Unit = {},
    onRequestAllFilesAccess: () -> Unit = {},
    onRequestNotificationPerm: () -> Unit = {},
    onShareFileOrFolder: (String) -> Unit = {},
    emptyGreetingOverride: String? = null,
) {
    val snapshot by client.snapshot.collectAsState()
    val settings = snapshot.settings
    val scope = rememberCoroutineScope()
    val clipboard = LocalClipboardManager.current

    var selectedTab by remember(initialTab) { mutableStateOf(initialTab) }
    var settingsSubPage by remember(initialSettingsSubPage) { mutableStateOf(initialSettingsSubPage) }
    var advancedSettings by remember { mutableStateOf(false) }
    var settingsSearchOpen by remember { mutableStateOf(false) }
    var librarySearchOpen by remember { mutableStateOf(false) }

    var showSearchSheet by remember(initialShowSearchSheet) { mutableStateOf(initialShowSearchSheet) }
    var showAddDialog by remember(initialShowAddDialog, initialAddText) {
        mutableStateOf(initialShowAddDialog || initialAddText.isNotBlank())
    }
    var addDialogText by remember(initialAddText) { mutableStateOf(initialAddText) }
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

    LaunchedEffect(initialAddText) {
        if (initialAddText.isNotBlank()) {
            addDialogText = initialAddText
            showAddDialog = true
            selectedTab = KyokoTab.Workstation
        }
    }

    LaunchedEffect(selectedTab, snapshot.historyCount) {
        if (selectedTab == KyokoTab.Upload) {
            uploads = client.listUploads()
        } else if (selectedTab == KyokoTab.Library) {
            historyItems = client.listHistory()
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

    BackHandler(enabled = showBack || selectionCount > 0 || showSearchSheet || inspectJobId != null || inspectUpload != null) {
        when {
            inspectJobId != null -> inspectJobId = null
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

    KyokoTheme(themeMode = settings.theme, fontPresetKey = settings.uiFont) {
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
                                        scope.launch {
                                            val action = if (anyActive) "pause" else "resume"
                                            val res = client.bulkAction(action, ids)
                                            selectedJobIds = emptySet()
                                            if (!res.ok) showToast(res.error ?: "Unable to update", true)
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
                                    onClick = {
                                        scope.launch {
                                            val res = client.bulkAction("remove", ids, deleteFiles = false)
                                            selectedJobIds = emptySet()
                                            showToast(res.message ?: res.error ?: "Removed", !res.ok)
                                        }
                                    },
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
                                    onClick = {
                                        scope.launch {
                                            val res = client.removeUploads(ids)
                                            uploads = client.listUploads()
                                            selectedUploadIds = emptySet()
                                            showToast(res.message ?: "Deleted", !res.ok)
                                        }
                                    },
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
                                    onClick = { selectedHistoryIds = historyItems.map { it.id }.toSet() },
                                ),
                                HeaderSegmentedAction(
                                    icon = KyokoIconName.Trash,
                                    contentDescription = "Delete selected",
                                    tintDanger = true,
                                    onClick = {
                                        scope.launch {
                                            val res = client.deleteHistoryItems(ids)
                                            historyItems = client.listHistory()
                                            selectedHistoryIds = emptySet()
                                            showToast(res.message ?: "Deleted", !res.ok)
                                        }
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
                            st == "seeding" || st == "completed" || it.pct >= 99.9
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
                                scope.launch {
                                    val res = client.resumeAll()
                                    if (!res.ok) showToast(res.error ?: "Unable to resume", true)
                                }
                            },
                            onClearFinished = {
                                scope.launch {
                                    val res = client.clearFinished()
                                    showToast(res.message ?: "Cleared finished", !res.ok)
                                }
                            },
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
                    KyokoTab.Settings -> if (settingsSubPage == SettingsSubPage.ROOT) {
                        HeaderCircleButton(
                            icon = KyokoIconName.Search,
                            contentDescription = "Search settings",
                            onClick = { settingsSearchOpen = !settingsSearchOpen },
                        )
                    }
                }
            },
            toast = toast,
            onDismissToast = { toast = null },
            hideDock = showSearchSheet || inspectJobId != null || inspectUpload != null,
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
                        (fadeIn(KyokoMotion.pageEnterTween()) + slideInVertically(KyokoMotion.pageEnterTween()) { it / 28 }) togetherWith
                            fadeOut(KyokoMotion.fastFadeTween())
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
                                scope.launch {
                                    val isPaused = job.status.equals("paused", ignoreCase = true)
                                    val res = if (isPaused) client.resumeJob(job.id) else client.pauseJob(job.id)
                                    if (!res.ok && res.error != null) showToast(res.error, true)
                                }
                            },
                            greetingOverride = emptyGreetingOverride,
                        )

                        KyokoTab.Upload -> UploadScreen(
                            uploads = uploads,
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
                            onCreateAndSeed = { path, name, trackers, comment, pieceLen, priv ->
                                creatingTorrent = true
                                hashProgress = 0f
                                scope.launch {
                                    val res = client.createAndSeedTorrent(path, name, trackers, comment, pieceLen, priv)
                                    creatingTorrent = false
                                    uploads = client.listUploads()
                                    if (res.ok) {
                                        showToast("Created & seeding ${res.name}")
                                    } else {
                                        showToast(res.error ?: "Torrent creation failed", true)
                                    }
                                }
                            },
                            onInspectUpload = { inspectUpload = it },
                        )

                        KyokoTab.Library -> LibraryScreen(
                            items = historyItems,
                            liveJobs = snapshot.jobs,
                            categories = settings.categories,
                            listState = libListState,
                            heroProgress = heroProgress,
                            showSearchBar = librarySearchOpen,
                            selectedIds = selectedHistoryIds,
                            onToggleSelect = { id ->
                                selectedHistoryIds = if (id in selectedHistoryIds) selectedHistoryIds - id else selectedHistoryIds + id
                            },
                            onEnterSelection = { id -> selectedHistoryIds = setOf(id) },
                            onReaddItem = { item ->
                                scope.launch {
                                    val res = client.addBatch(item.magnet, category = item.category)
                                    showToast(res.message ?: res.error ?: "Re-added to workstation", !res.ok)
                                    selectedTab = KyokoTab.Workstation
                                }
                            },
                            onToggleSeeding = { hash, enable ->
                                scope.launch {
                                    val res = client.setSeedingForHash(hash, enable)
                                    showToast(res.message ?: res.error ?: "Updated seeding", !res.ok)
                                }
                            },
                            onDeleteItem = { id ->
                                scope.launch {
                                    client.deleteHistoryItems(listOf(id))
                                    historyItems = client.listHistory()
                                    showToast("Entry removed")
                                }
                            },
                            onShareFolder = onShareFileOrFolder,
                            onShowQr = ::openQr,
                            onNotifyToast = { msg -> showToast(msg) },
                        )

                        KyokoTab.Settings -> SettingsScreen(
                            settings = settings,
                            currentPage = settingsSubPage,
                            onNavigate = { settingsSubPage = it },
                            listState = setListState,
                            heroProgress = heroProgress,
                            advancedMode = advancedSettings,
                            showSearch = settingsSearchOpen,
                            hasAllFilesAccess = hasAllFilesAccess,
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
                            onDeleteAllData = {
                                scope.launch {
                                    val res = client.deleteAllUserData()
                                    historyItems = emptyList()
                                    uploads = emptyList()
                                    showToast(res.message ?: "Data deleted", !res.ok)
                                }
                            },
                            onPanicWipe = {
                                scope.launch {
                                    val res = client.panicWipe()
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
                    defaultSource = settings.searchSourceDefault,
                    defaultMinSeeders = settings.minSeedersDefault,
                    customSources = settings.customSearchUrls,
                    initialResults = initialSearchResults,
                    initialQuery = initialSearchQuery,
                    onDismiss = { showSearchSheet = false },
                    onExecuteSearch = { q, src, sort, seeds, page ->
                        client.addSearchHistory(q)
                        val resp = client.searchTorrents(q, src, sort, seeds, page)
                        if (resp.ok) Result.success(Triple(resp.results, resp.total, resp.totalPages))
                        else Result.failure(IllegalStateException(resp.error ?: "Search error"))
                    },
                    onSearchCustomUrl = { url, q, name, save ->
                        val resp = client.searchCustomUrl(url, q, name, save)
                        if (resp.ok) Result.success(resp.results)
                        else Result.failure(IllegalStateException(resp.error ?: "Custom URL error"))
                    },
                    onAddResultMagnet = { item ->
                        scope.launch {
                            val free = snapshot.vmFree
                            if (free > 0L && item.sizeBytes > free) {
                                showToast("Not enough storage (${com.kyoko.app.util.Formatters.formatBytes(free)} free)", true)
                                return@launch
                            }
                            if (free in 1L..(512L * 1024L * 1024L)) {
                                showToast("Low storage: ${com.kyoko.app.util.Formatters.formatBytes(free)} free", true)
                            }
                            val res = client.addBatch(item.magnet, category = item.category.takeIf { it.isNotBlank() && it != "Default" } ?: "")
                            showToast(
                                if (res.ok) "Added to queue" else (res.error ?: "Failed to add"),
                                !res.ok,
                            )
                        }
                    },
                    onCopyMagnet = { mag ->
                        clipboard.setText(AnnotatedString(mag))
                        showToast("Magnet URI copied")
                    },
                )

                val inspectedJob: JobUi? = inspectJobId?.let { id -> snapshot.jobs.find { it.id == id } }
                InspectorSheet(
                    visible = inspectedJob != null,
                    job = inspectedJob,
                    onDismiss = { inspectJobId = null },
                    onLoadDetails = { id -> client.getJobDetails(id) },
                    onLoadEngineStats = { client.getEngineStats() },
                    onScanSecurity = { id -> client.scanJobSecurity(id) },
                    onTogglePause = { job ->
                        scope.launch {
                            val isPaused = job.status.equals("paused", ignoreCase = true)
                            if (isPaused) client.resumeJob(job.id) else client.pauseJob(job.id)
                        }
                    },
                    onRemove = { id, del ->
                        scope.launch {
                            val res = client.removeJob(id, del)
                            showToast(res.message ?: res.error ?: "Removed", !res.ok)
                        }
                    },
                    onMoveQueue = { id, dir ->
                        scope.launch { client.moveJob(id, dir) }
                    },
                    onForceStart = { id ->
                        scope.launch {
                            val res = client.forceStart(id)
                            showToast(res.message ?: res.error ?: "Force started", !res.ok)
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
                        scope.launch {
                            val z = client.zipPaths(paths, archive)
                            if (z.ok) {
                                onShareFileOrFolder(z.zipPath)
                                showToast("Packed ${z.filesCount} file(s) -> ${z.filename}")
                            } else {
                                showToast(z.error ?: "ZIP creation failed", true)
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
                            showToast(res.message ?: res.error ?: "Updated seeding", !res.ok)
                        }
                    },
                    onDismiss = { inspectUpload = null },
                    onShowQr = ::openQr,
                    onShareTorrentFile = onShareFileOrFolder,
                    onDeleteRecord = { id ->
                        scope.launch {
                            client.removeUploads(listOf(id))
                            uploads = client.listUploads()
                            showToast("Deleted published entry")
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
                            showToast(res.message ?: res.error ?: "Processed input", !res.ok)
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

                qrModalState?.let { (title, magnet, matrix) ->
                    QrCodeDialog(
                        title = title,
                        magnet = magnet,
                        qr = matrix,
                        onDismiss = { qrModalState = null },
                    onCopied = { showToast("Magnet URI copied") },
                )
            }
        }
    }
}
