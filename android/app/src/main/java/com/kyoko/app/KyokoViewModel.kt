package com.kyoko.app

import android.app.Application
import android.content.Context
import android.webkit.MimeTypeMap
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.AndroidViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.util.Locale

enum class KyokoTab(val label: String) {
    Workstation("Queue"),
    Library("Library"),
    Upload("Upload"),
    Settings("Settings")
}

class KyokoViewModel(application: Application) : AndroidViewModel(application) {

    private val appCtx: Context
        get() = getApplication<Application>().applicationContext

    var engineReady by mutableStateOf(KyokoService.isReady)
        private set
    var engineError by mutableStateOf(KyokoService.lastError)
        private set

    var activeTab by mutableStateOf(KyokoTab.Workstation)
    var state by mutableStateOf(KyokoState())
        private set

    var statusFilter by mutableStateOf("all")
    var selectedJobIds by mutableStateOf(emptySet<String>())
        private set
    var isSelectingJobs by mutableStateOf(false)
        private set

    // Library
    var historyItems by mutableStateOf<List<HistoryItem>>(emptyList())
        private set
    var historyLoading by mutableStateOf(false)
        private set
    var historyQuery by mutableStateOf("")
    var selectedHistoryIds by mutableStateOf(emptySet<String>())
        private set
    var isSelectingHistory by mutableStateOf(false)
        private set

    // Uploads
    var uploadItems by mutableStateOf<List<UploadItem>>(emptyList())
        private set
    var uploadsLoading by mutableStateOf(false)
        private set

    // Search
    var searchResults by mutableStateOf<List<SearchResult>>(emptyList())
        private set
    var searching by mutableStateOf(false)
        private set
    var searchError by mutableStateOf("")
        private set

    // Inspectors & Details sheets
    var inspectedJob by mutableStateOf<JobDetails?>(null)
        private set
    var inspectorLoading by mutableStateOf(false)
        private set

    var inspectedHistory by mutableStateOf<HistoryDetails?>(null)
        private set
    var historyDetailLoading by mutableStateOf(false)
        private set

    var inspectedUpload by mutableStateOf<UploadDetails?>(null)
        private set
    var uploadDetailLoading by mutableStateOf(false)
        private set

    // In-app APK updater
    var updateStatus by mutableStateOf<UpdateStatus?>(null)
        private set
    var checkingUpdate by mutableStateOf(false)
        private set
    var downloadingUpdate by mutableStateOf(false)
        private set
    var updateProgressPct by mutableStateOf(0)
        private set
    var downloadedApkFile by mutableStateOf<File?>(null)
        private set

    // Toast / snackbar message
    var message by mutableStateOf<String?>(null)
        private set

    private var pollJob: Job? = null

    fun clearMessage() {
        message = null
    }

    fun showMessage(msg: String) {
        message = msg
    }

    fun onEngineReady() {
        engineReady = KyokoService.isReady
        engineError = KyokoService.lastError
        if (engineReady) {
            refreshState()
            startPolling()
        }
    }

    fun startPolling() {
        if (pollJob?.isActive == true) return
        pollJob = viewModelScope.launch {
            while (isActive) {
                if (KyokoService.isReady) {
                    engineReady = true
                    engineError = ""
                    val res = KyokoApi.getState()
                    res.onSuccess { st ->
                        state = st
                        val validIds = st.jobs.map { it.id }.toSet()
                        if (selectedJobIds.any { it !in validIds }) {
                            selectedJobIds = selectedJobIds.intersect(validIds)
                        }
                        val activeWork = st.jobs.any {
                            it.status in listOf("resolving", "downloading", "syncing_drive", "packaging", "seeding")
                        }
                        if (activeWork) {
                            KyokoService.wakeWatcher(appCtx)
                        }
                    }
                } else {
                    engineError = KyokoService.lastError
                }
                val hasActive = state.jobs.any {
                    it.status in listOf("resolving", "downloading", "syncing_drive", "packaging")
                }
                delay(if (hasActive) 1500L else 5000L)
            }
        }
    }

    fun stopPolling() {
        pollJob?.cancel()
        pollJob = null
    }

    fun refreshState() {
        viewModelScope.launch {
            KyokoApi.getState().onSuccess { state = it }
        }
    }

    fun addMagnetOrUrl(text: String, startPaused: Boolean = false) {
        val trimmed = text.trim()
        if (trimmed.isEmpty()) return
        viewModelScope.launch {
            val res = KyokoApi.addTransfer(text = trimmed, startPaused = startPaused)
            res.onSuccess { json ->
                if (json.optBoolean("ok", true)) {
                    KyokoService.wakeWatcher(appCtx)
                    val skipped = json.optInt("skipped", 0)
                    val added = json.optInt("added", 0)
                    when {
                        added > 0 && skipped > 0 -> showMessage("Added $added, skipped $skipped duplicate(s)")
                        skipped > 0 && added == 0 -> showMessage("Already in queue with existing files")
                        else -> showMessage("Added to queue")
                    }
                    refreshState()
                } else {
                    showMessage(json.optString("error", "Could not add transfer"))
                }
            }.onFailure {
                showMessage("Failed to add: ${it.message}")
            }
        }
    }

    fun addTorrentFile(name: String, base64Content: String) {
        viewModelScope.launch {
            val res = KyokoApi.addTransfer(files = listOf(name to base64Content))
            res.onSuccess { json ->
                if (json.optBoolean("ok", true)) {
                    KyokoService.wakeWatcher(appCtx)
                    showMessage("Added $name")
                    refreshState()
                } else {
                    showMessage(json.optString("error", "Could not add torrent"))
                }
            }.onFailure {
                showMessage("Failed to add torrent: ${it.message}")
            }
        }
    }

    fun jobAction(action: String, jobId: String? = null, extra: JSONObject = JSONObject(), toastOk: String? = null) {
        viewModelScope.launch {
            val payload = JSONObject(extra.toString())
            if (jobId != null) payload.put("job_id", jobId)
            KyokoApi.action(action, payload).onSuccess { json ->
                if (json.optBoolean("ok", true)) {
                    if (action in listOf("resume", "resume_all", "force_start", "recheck")) {
                        KyokoService.wakeWatcher(appCtx)
                    }
                    if (toastOk != null) showMessage(toastOk)
                    refreshState()
                } else {
                    showMessage(json.optString("error", "Action failed"))
                }
            }.onFailure {
                showMessage(it.message ?: "Request failed")
            }
        }
    }

    fun enterJobSelect(initialId: String? = null) {
        isSelectingJobs = true
        if (initialId != null) {
            selectedJobIds = selectedJobIds + initialId
        }
    }

    fun exitJobSelect() {
        isSelectingJobs = false
        selectedJobIds = emptySet()
    }

    fun toggleJobSelected(id: String) {
        selectedJobIds = if (id in selectedJobIds) selectedJobIds - id else selectedJobIds + id
    }

    fun toggleSelectAllJobs(visibleIds: List<String>) {
        selectedJobIds = if (visibleIds.isNotEmpty() && selectedJobIds.size >= visibleIds.size) {
            emptySet()
        } else {
            visibleIds.toSet()
        }
    }

    fun bulkJobAction(subAction: String, deleteFiles: Boolean = false) {
        val ids = selectedJobIds.toList()
        if (ids.isEmpty()) return
        viewModelScope.launch {
            val payload = JSONObject().apply {
                put("sub_action", subAction)
                put("job_ids", JSONArray(ids))
                put("delete_files", deleteFiles)
            }
            KyokoApi.action("bulk_action", payload).onSuccess { json ->
                if (json.optBoolean("ok", true)) {
                    if (subAction == "resume") KyokoService.wakeWatcher(appCtx)
                    exitJobSelect()
                    refreshState()
                    showMessage("${subAction.replaceFirstChar { it.uppercase() }}d ${ids.size} transfer(s)")
                } else {
                    showMessage(json.optString("error", "Bulk action failed"))
                }
            }
        }
    }

    private fun parseFilesList(filesArr: JSONArray?): List<JobFile> {
        val arr = filesArr ?: return emptyList()
        val files = ArrayList<JobFile>(arr.length())
        for (i in 0 until arr.length()) {
            val f = arr.optJSONObject(i) ?: continue
            files.add(
                JobFile(
                    index = f.optInt("index", i + 1),
                    name = f.optString("rel", f.optString("path", f.optString("name", "File ${i + 1}"))),
                    size = f.optLong("size", f.optLong("length", 0L)),
                    done = f.optLong("done", f.optLong("completedLength", f.optLong("size", 0L))),
                    selected = f.optBoolean("selected", true)
                )
            )
        }
        return files
    }

    fun openInspector(jobId: String) {
        inspectorLoading = true
        inspectedJob = null
        viewModelScope.launch {
            val res = KyokoApi.action("get_details", JSONObject().put("job_id", jobId))
            inspectorLoading = false
            res.onSuccess { json ->
                val j = json.optJSONObject("job") ?: json
                val files = parseFilesList(json.optJSONArray("files"))
                val trackersArr = json.optJSONArray("trackers") ?: JSONArray()
                val rawMag = j.optString("magnet", j.optString("source_uri", ""))
                inspectedJob = JobDetails(
                    id = jobId,
                    name = j.optString("name", json.optString("name", "Transfer")),
                    status = j.optString("status", json.optString("status", "")),
                    infoHash = j.optString("info_hash", ""),
                    magnet = rawMag,
                    savePath = j.optString("save_path", j.optString("job_dir", "")),
                    files = files,
                    trackers = trackersArr.toStringList()
                )
            }.onFailure {
                showMessage("Could not load details")
            }
        }
    }

    fun closeInspector() {
        inspectedJob = null
    }

    fun openHistoryDetails(entryId: String) {
        historyDetailLoading = true
        inspectedHistory = null
        viewModelScope.launch {
            val res = KyokoApi.action("get_history_details", JSONObject().put("entry_id", entryId))
            historyDetailLoading = false
            res.onSuccess { json ->
                if (!json.optBoolean("ok", true)) {
                    showMessage(json.optString("error", "Could not load details"))
                    return@onSuccess
                }
                val entry = json.optJSONObject("entry") ?: JSONObject()
                val trackersArr = json.optJSONArray("trackers") ?: JSONArray()
                inspectedHistory = HistoryDetails(
                    id = entry.optString("id", entryId),
                    name = entry.optString("name", "Transfer"),
                    status = entry.optString("status", "complete"),
                    size = entry.optLong("size", 0L),
                    category = entry.optString("category", "Default"),
                    infoHash = entry.optString("info_hash", ""),
                    magnet = entry.optString("magnet", entry.optString("source_uri", "")),
                    savePath = entry.optString("save_path", ""),
                    pieceLength = json.optLong("piece_length", 0L),
                    comment = json.optString("comment", ""),
                    filesExist = json.optBoolean("files_exist", false),
                    canRestore = json.optBoolean("can_restore", false),
                    files = parseFilesList(json.optJSONArray("files")),
                    trackers = trackersArr.toStringList()
                )
            }.onFailure {
                showMessage("Could not load transfer details")
            }
        }
    }

    fun closeHistoryDetails() {
        inspectedHistory = null
    }

    fun openUploadDetails(uploadId: String) {
        uploadDetailLoading = true
        inspectedUpload = null
        viewModelScope.launch {
            val res = KyokoApi.action("get_upload_details", JSONObject().put("upload_id", uploadId))
            uploadDetailLoading = false
            res.onSuccess { json ->
                if (!json.optBoolean("ok", true)) {
                    showMessage(json.optString("error", "Could not load details"))
                    return@onSuccess
                }
                val u = json.optJSONObject("upload") ?: JSONObject()
                val live = json.optJSONObject("live")
                val trackersArr = json.optJSONArray("trackers") ?: JSONArray()
                inspectedUpload = UploadDetails(
                    id = u.optString("id", uploadId),
                    name = u.optString("name", "Published torrent"),
                    seeding = u.optBoolean("seeding", false),
                    isPrivate = u.optBoolean("private", false),
                    size = u.optLong("size", 0L),
                    infoHash = u.optString("info_hash", ""),
                    magnet = u.optString("magnet", ""),
                    sourcePath = u.optString("source_path", ""),
                    torrentPath = u.optString("torrent_path", ""),
                    pieceLength = json.optLong("piece_length", 0L),
                    comment = json.optString("comment", ""),
                    liveUlSpeed = live?.optLong("ul_speed", 0L) ?: 0L,
                    livePeers = live?.optInt("peers", 0) ?: 0,
                    liveRatio = live?.optDouble("seed_ratio", 0.0) ?: 0.0,
                    files = parseFilesList(json.optJSONArray("files")),
                    trackers = trackersArr.toStringList()
                )
            }.onFailure {
                showMessage("Could not load transfer details")
            }
        }
    }

    fun closeUploadDetails() {
        inspectedUpload = null
    }

    fun saveToDownloads(
        jobId: String? = null,
        historyId: String? = null,
        paths: List<String>? = null,
        fallbackName: String = "kyoko_transfer",
        onSaveToDevice: (url: String, fileName: String, mimeType: String) -> Unit
    ) {
        viewModelScope.launch {
            showMessage("Preparing download…")
            val payload = JSONObject().apply {
                if (!jobId.isNullOrBlank()) put("job_ids", JSONArray(listOf(jobId)))
                if (!historyId.isNullOrBlank()) put("history_ids", JSONArray(listOf(historyId)))
                if (!paths.isNullOrEmpty()) put("paths", JSONArray(paths))
                put("archive_name", "${fallbackName.take(64)}.zip")
                put("force_zip", false)
            }
            val res = KyokoApi.action("zip_items", payload)
            res.onSuccess { json ->
                if (!json.optBoolean("ok", false)) {
                    if (json.optBoolean("open_inspector", false) && !jobId.isNullOrBlank()) {
                        openInspector(jobId)
                    }
                    showMessage(json.optString("error", "Files not available on disk"))
                    return@onSuccess
                }
                val relUrl = json.optString("url", "")
                if (relUrl.isBlank()) {
                    showMessage("Download URL missing")
                    return@onSuccess
                }
                val fname = json.optString("filename", fallbackName).ifBlank { fallbackName }
                val ext = fname.substringAfterLast('.', "").lowercase(Locale.US)
                val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext)
                    ?: if (json.optBoolean("zipped", false)) "application/zip" else "application/octet-stream"
                val fullUrl = "http://127.0.0.1:${KyokoService.activePort}$relUrl"
                onSaveToDevice(fullUrl, fname, mime)
            }.onFailure {
                showMessage("Failed to prepare download: ${it.message ?: "error"}")
            }
        }
    }

    fun updateSelectedFiles(jobId: String, indices: List<Int>) {
        viewModelScope.launch {
            val payload = JSONObject().apply {
                put("job_id", jobId)
                put("indices", JSONArray(indices))
            }
            KyokoApi.action("select_files", payload).onSuccess {
                showMessage("Updated selected files")
                openInspector(jobId)
            }
        }
    }

    fun searchTorrents(query: String, source: String = "all") {
        val q = query.trim()
        if (q.isEmpty()) return
        searching = true
        searchError = ""
        viewModelScope.launch {
            val payload = JSONObject().apply {
                put("query", q)
                put("source", source)
                put("page", 1)
                put("page_size", 25)
            }
            val res = KyokoApi.action("search", payload)
            searching = false
            res.onSuccess { json ->
                val arr = json.optJSONArray("results") ?: JSONArray()
                val out = ArrayList<SearchResult>(arr.length())
                for (i in 0 until arr.length()) {
                    val r = arr.optJSONObject(i) ?: continue
                    out.add(
                        SearchResult(
                            title = r.optString("title", r.optString("name", "Torrent")),
                            size = r.optString("size", r.optString("size_str", "--")),
                            seeders = r.optInt("seeders", 0),
                            leechers = r.optInt("leechers", 0),
                            magnet = r.optString("magnet", r.optString("link", "")),
                            source = r.optString("source", "")
                        )
                    )
                }
                searchResults = out
                if (out.isEmpty()) {
                    searchError = json.optString("error", "No results found")
                }
            }.onFailure {
                searchError = it.message ?: "Search failed"
            }
        }
    }

    fun loadHistory(query: String = historyQuery) {
        historyQuery = query
        historyLoading = true
        viewModelScope.launch {
            val payload = JSONObject().apply {
                put("query", query)
                put("page", 1)
                put("page_size", 100)
                put("sort", "newest")
            }
            val res = KyokoApi.action("get_history", payload)
            historyLoading = false
            res.onSuccess { json ->
                val arr = json.optJSONArray("items") ?: JSONArray()
                val out = ArrayList<HistoryItem>(arr.length())
                for (i in 0 until arr.length()) {
                    val h = arr.optJSONObject(i) ?: continue
                    out.add(
                        HistoryItem(
                            id = h.optString("id", ""),
                            name = h.optString("name", "Untitled"),
                            status = h.optString("status", "complete"),
                            size = h.optLong("size", 0L),
                            category = h.optString("category", "Default"),
                            source = h.optString("source_uri", h.optString("magnet", "")),
                            infoHash = h.optString("info_hash", ""),
                            timestamp = h.optLong("finished_at", h.optLong("completed_at", h.optLong("ts", 0L))),
                            savePath = h.optString("save_path", "")
                        )
                    )
                }
                historyItems = out
            }
        }
    }

    fun enterHistorySelect(id: String? = null) {
        isSelectingHistory = true
        if (id != null) selectedHistoryIds = selectedHistoryIds + id
    }

    fun exitHistorySelect() {
        isSelectingHistory = false
        selectedHistoryIds = emptySet()
    }

    fun toggleHistorySelected(id: String) {
        selectedHistoryIds = if (id in selectedHistoryIds) selectedHistoryIds - id else selectedHistoryIds + id
    }

    fun toggleSelectAllHistory() {
        selectedHistoryIds = if (historyItems.isNotEmpty() && selectedHistoryIds.size >= historyItems.size) {
            emptySet()
        } else {
            historyItems.map { it.id }.toSet()
        }
    }

    fun deleteHistoryEntry(id: String) {
        viewModelScope.launch {
            KyokoApi.action("delete_history", JSONObject().put("entry_id", id)).onSuccess {
                loadHistory()
                showMessage("Deleted entry")
            }
        }
    }

    fun bulkDeleteHistory() {
        val ids = selectedHistoryIds.toList()
        if (ids.isEmpty()) return
        viewModelScope.launch {
            KyokoApi.action("bulk_delete_history", JSONObject().put("entry_ids", JSONArray(ids))).onSuccess {
                exitHistorySelect()
                loadHistory()
                showMessage("Deleted ${ids.size} item(s)")
            }
        }
    }

    fun loadUploads() {
        uploadsLoading = true
        viewModelScope.launch {
            val res = KyokoApi.action("get_uploads")
            uploadsLoading = false
            res.onSuccess { json ->
                val arr = json.optJSONArray("items") ?: json.optJSONArray("uploads") ?: JSONArray()
                val out = ArrayList<UploadItem>(arr.length())
                for (i in 0 until arr.length()) {
                    val u = arr.optJSONObject(i) ?: continue
                    out.add(
                        UploadItem(
                            id = u.optString("id", ""),
                            name = u.optString("name", "Torrent"),
                            size = u.optLong("size", 0L),
                            infoHash = u.optString("info_hash", ""),
                            magnet = u.optString("magnet", ""),
                            seeding = u.optBoolean("seeding", false),
                            status = u.optString("status", ""),
                            isPrivate = u.optBoolean("private", false)
                        )
                    )
                }
                uploadItems = out
            }
        }
    }

    fun toggleUploadSeed(id: String) {
        viewModelScope.launch {
            KyokoApi.action("toggle_upload_seed", JSONObject().put("upload_id", id)).onSuccess {
                KyokoService.wakeWatcher(appCtx)
                loadUploads()
            }
        }
    }

    fun deleteUpload(id: String) {
        viewModelScope.launch {
            KyokoApi.action("delete_upload", JSONObject().put("upload_id", id)).onSuccess {
                loadUploads()
                showMessage("Removed upload")
            }
        }
    }

    fun createTorrent(path: String, name: String, privateFlag: Boolean) {
        viewModelScope.launch {
            val payload = JSONObject().apply {
                put("path", path)
                if (name.isNotBlank()) put("name", name)
                put("private", privateFlag)
            }
            KyokoApi.action("create_torrent", payload).onSuccess { json ->
                if (json.optBoolean("ok", false)) {
                    KyokoService.wakeWatcher(appCtx)
                    showMessage("Torrent created")
                    loadUploads()
                } else {
                    showMessage(json.optString("error", "Could not create torrent"))
                }
            }
        }
    }

    fun updateSetting(key: String, value: Any?) {
        viewModelScope.launch {
            val s = JSONObject().put(key, value ?: JSONObject.NULL)
            KyokoApi.action("update_settings", JSONObject().put("settings", s)).onSuccess { json ->
                if (json.optBoolean("ok", true)) {
                    refreshState()
                } else {
                    showMessage(json.optString("error", "Failed to save setting"))
                }
            }
        }
    }

    fun checkUpdates(silent: Boolean = false) {
        if (checkingUpdate) return
        checkingUpdate = true
        viewModelScope.launch {
            val res = KyokoApi.action("check_update", JSONObject().put("force", !silent))
            checkingUpdate = false
            res.onSuccess { json ->
                if (!json.optBoolean("ok", true)) {
                    if (!silent) showMessage(json.optString("error", "Could not check updates"))
                    return@onSuccess
                }
                val st = UpdateStatus(
                    current = json.optString("current", "1.2.0"),
                    latest = json.optString("latest", "1.2.0"),
                    hasUpdate = json.optBoolean("has_update", false),
                    notes = json.optString("notes", ""),
                    assetName = json.optString("asset_name", ""),
                    assetUrl = json.optString("asset_url", ""),
                    assetSize = json.optLong("asset_size", 0L),
                    htmlUrl = json.optString("html_url", "https://github.com/ixmuted/kyoko/releases")
                )
                updateStatus = st
                if (!silent) {
                    if (st.hasUpdate) {
                        showMessage("Update v${st.latest} available")
                    } else {
                        showMessage("Up to date (v${st.current})")
                    }
                }
            }.onFailure {
                if (!silent) showMessage("Could not check updates")
            }
        }
    }

    fun downloadAndInstallUpdate(
        onInstallApk: (File) -> Unit,
        onOpenExternalUrl: (String) -> Unit
    ) {
        val st = updateStatus ?: return
        val existing = downloadedApkFile
        if (existing != null && existing.isFile) {
            onInstallApk(existing)
            return
        }
        val url = st.assetUrl
        if (!url.endsWith(".apk", ignoreCase = true)) {
            onOpenExternalUrl(url.ifBlank { st.htmlUrl })
            return
        }
        if (downloadingUpdate) return
        downloadingUpdate = true
        updateProgressPct = 0
        val safeName = st.assetName.replace(Regex("""[^A-Za-z0-9._-]"""), "_").ifBlank { "Kyoko-${st.latest}.apk" }
        val targetFile = File(File(appCtx.cacheDir, "updates"), safeName)
        viewModelScope.launch {
            var lastPct = -1
            val res = KyokoApi.downloadBinaryToFile(url, targetFile) { done, total ->
                val pct = if (total > 0L) ((done * 100L) / total).toInt().coerceIn(0, 100) else 0
                if (pct != lastPct) {
                    lastPct = pct
                    updateProgressPct = pct
                }
            }
            downloadingUpdate = false
            res.onSuccess { file ->
                downloadedApkFile = file
                updateProgressPct = 100
                showMessage("APK downloaded — launching installer")
                onInstallApk(file)
            }.onFailure { err ->
                showMessage("APK download failed: ${err.message ?: "error"}")
            }
        }
    }
}
