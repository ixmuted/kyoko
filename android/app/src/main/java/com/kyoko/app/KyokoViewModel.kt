package com.kyoko.app

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.Job
import kotlinx.coroutines.delay
import kotlinx.coroutines.isActive
import kotlinx.coroutines.launch
import org.json.JSONArray
import org.json.JSONObject

enum class KyokoTab(val label: String) {
    Workstation("Queue"),
    Library("Library"),
    Upload("Upload"),
    Settings("Settings")
}

class KyokoViewModel : ViewModel() {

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

    // Inspector
    var inspectedJob by mutableStateOf<JobDetails?>(null)
        private set
    var inspectorLoading by mutableStateOf(false)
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
                    showMessage("Added to queue")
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
                    exitJobSelect()
                    refreshState()
                    showMessage("${subAction.replaceFirstChar { it.uppercase() }}d ${ids.size} transfer(s)")
                } else {
                    showMessage(json.optString("error", "Bulk action failed"))
                }
            }
        }
    }

    fun openInspector(jobId: String) {
        inspectorLoading = true
        inspectedJob = null
        viewModelScope.launch {
            val res = KyokoApi.action("get_details", JSONObject().put("job_id", jobId))
            inspectorLoading = false
            res.onSuccess { json ->
                val filesArr = json.optJSONArray("files") ?: JSONArray()
                val files = ArrayList<JobFile>(filesArr.length())
                for (i in 0 until filesArr.length()) {
                    val f = filesArr.optJSONObject(i) ?: continue
                    files.add(
                        JobFile(
                            index = f.optInt("index", i + 1),
                            name = f.optString("path", f.optString("name", "File ${i + 1}")),
                            size = f.optLong("length", f.optLong("size", 0L)),
                            done = f.optLong("completedLength", f.optLong("done", 0L)),
                            selected = f.optBoolean("selected", true)
                        )
                    )
                }
                val trackersArr = json.optJSONArray("trackers") ?: JSONArray()
                inspectedJob = JobDetails(
                    id = jobId,
                    name = json.optString("name", "Transfer"),
                    status = json.optString("status", ""),
                    infoHash = json.optString("info_hash", ""),
                    magnet = json.optString("magnet", ""),
                    savePath = json.optString("save_path", json.optString("job_dir", "")),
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
                            timestamp = h.optLong("completed_at", h.optLong("ts", 0L))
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
                            status = u.optString("status", "")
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

    fun checkUpdates() {
        viewModelScope.launch {
            KyokoApi.action("check_update", JSONObject().put("force", true)).onSuccess { json ->
                val hasUpdate = json.optBoolean("has_update", false)
                val latest = json.optString("latest", "1.2.0")
                val current = json.optString("current", "1.2.0")
                if (hasUpdate) {
                    showMessage("Update available: v$latest (current v$current)")
                } else {
                    showMessage("Up to date (v$current)")
                }
            }.onFailure {
                showMessage("Could not check updates")
            }
        }
    }
}
