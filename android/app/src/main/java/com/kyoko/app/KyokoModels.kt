package com.kyoko.app

import org.json.JSONArray
import org.json.JSONObject
import java.util.Locale

data class JobItem(
    val id: String,
    val name: String,
    val status: String,
    val pct: Float,
    val doneBytes: Long,
    val totalBytes: Long,
    val dlSpeed: Long,
    val ulSpeed: Long,
    val peers: Int,
    val seeders: Int,
    val eta: Long?,
    val ratio: Double,
    val category: String,
    val note: String,
    val sequential: Boolean,
    val infoHash: String,
    val magnet: String,
    val source: String,
    val isWebRtc: Boolean
)

data class KyokoState(
    val jobs: List<JobItem> = emptyList(),
    val dlSpeed: Long = 0L,
    val ulSpeed: Long = 0L,
    val freeBytes: Long = 0L,
    val altSpeed: Boolean = false,
    val maxParallel: Int = 4,
    val settings: Map<String, Any?> = emptyMap()
)

data class JobFile(
    val index: Int,
    val name: String,
    val size: Long,
    val done: Long,
    val selected: Boolean
)

data class JobDetails(
    val id: String,
    val name: String,
    val status: String,
    val infoHash: String,
    val magnet: String,
    val savePath: String,
    val files: List<JobFile>,
    val trackers: List<String>
)

data class HistoryItem(
    val id: String,
    val name: String,
    val status: String,
    val size: Long,
    val category: String,
    val source: String,
    val infoHash: String,
    val timestamp: Long,
    val savePath: String = ""
)

data class HistoryDetails(
    val id: String,
    val name: String,
    val status: String,
    val size: Long,
    val category: String,
    val infoHash: String,
    val magnet: String,
    val savePath: String,
    val pieceLength: Long,
    val comment: String,
    val filesExist: Boolean,
    val canRestore: Boolean,
    val files: List<JobFile>,
    val trackers: List<String>
)

data class SearchResult(
    val title: String,
    val size: String,
    val seeders: Int,
    val leechers: Int,
    val magnet: String,
    val source: String
)

data class UploadItem(
    val id: String,
    val name: String,
    val size: Long,
    val infoHash: String,
    val magnet: String,
    val seeding: Boolean,
    val status: String,
    val isPrivate: Boolean = false
)

data class UploadDetails(
    val id: String,
    val name: String,
    val seeding: Boolean,
    val isPrivate: Boolean,
    val size: Long,
    val infoHash: String,
    val magnet: String,
    val sourcePath: String,
    val torrentPath: String,
    val pieceLength: Long,
    val comment: String,
    val liveUlSpeed: Long,
    val livePeers: Int,
    val liveRatio: Double,
    val files: List<JobFile>,
    val trackers: List<String>
)

data class UpdateStatus(
    val current: String,
    val latest: String,
    val hasUpdate: Boolean,
    val notes: String,
    val assetName: String,
    val assetUrl: String,
    val assetSize: Long,
    val htmlUrl: String
)

fun fmtBytes(bytes: Long): String {
    if (bytes <= 0L) return "0 B"
    val units = arrayOf("B", "KB", "MB", "GB", "TB")
    var v = bytes.toDouble()
    var i = 0
    while (v >= 1024.0 && i < units.lastIndex) {
        v /= 1024.0
        i++
    }
    return if (i == 0) "${bytes} B" else String.format(Locale.US, "%.1f %s", v, units[i])
}

fun fmtSpeed(bytesPerSec: Long): String = if (bytesPerSec <= 0L) "0 B/s" else "${fmtBytes(bytesPerSec)}/s"

fun fmtEta(seconds: Long?): String {
    if (seconds == null || seconds <= 0L) return "--"
    val h = seconds / 3600
    val m = (seconds % 3600) / 60
    val s = seconds % 60
    return when {
        h > 0 -> "${h}h ${m}m"
        m > 0 -> "${m}m ${s}s"
        else -> "${s}s"
    }
}

fun JSONObject.toJobItem(): JobItem {
    return JobItem(
        id = optString("id", ""),
        name = optString("name", "Transfer"),
        status = optString("status", "queued"),
        pct = optDouble("pct", 0.0).toFloat().coerceIn(0f, 100f),
        doneBytes = optLong("done_bytes", 0L),
        totalBytes = optLong("total_bytes", 0L),
        dlSpeed = optLong("dl_speed", 0L),
        ulSpeed = optLong("ul_speed", 0L),
        peers = optInt("peers", 0),
        seeders = optInt("seeders", 0),
        eta = if (isNull("eta")) null else optLong("eta", 0L),
        ratio = optDouble("ratio", 0.0),
        category = optString("category", "Default"),
        note = optString("note", ""),
        sequential = optBoolean("sequential", false),
        infoHash = optString("info_hash", ""),
        magnet = optString("magnet", ""),
        source = optString("source_uri", optString("source", "")),
        isWebRtc = optBoolean("is_webrtc", false)
    )
}

fun JSONObject.toSettingsMap(): Map<String, Any?> {
    val map = LinkedHashMap<String, Any?>()
    val keys = keys()
    while (keys.hasNext()) {
        val k = keys.next()
        val v = opt(k)
        map[k] = if (v == JSONObject.NULL) null else v
    }
    return map
}

fun JSONArray.toStringList(): List<String> {
    val out = ArrayList<String>(length())
    for (i in 0 until length()) {
        val s = optString(i, "")
        if (s.isNotBlank()) out.add(s)
    }
    return out
}
