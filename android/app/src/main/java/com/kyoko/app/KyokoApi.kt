package com.kyoko.app

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import org.json.JSONObject
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL

object KyokoApi {

    private fun openConn(path: String, method: String): HttpURLConnection {
        val port = KyokoService.activePort
        val token = KyokoService.authToken
        val url = URL("http://127.0.0.1:$port$path")
        return (url.openConnection() as HttpURLConnection).apply {
            requestMethod = method
            connectTimeout = 4000
            readTimeout = 20000
            setRequestProperty("Accept", "application/json")
            if (token.isNotBlank()) {
                setRequestProperty("X-Kyoko-Token", token)
            }
            if (method == "POST") {
                doOutput = true
                setRequestProperty("Content-Type", "application/json; charset=utf-8")
            }
        }
    }

    suspend fun getState(): Result<KyokoState> = withContext(Dispatchers.IO) {
        runCatching {
            val conn = openConn("/api/state", "GET")
            try {
                val code = conn.responseCode
                val body = (if (code in 200..299) conn.inputStream else conn.errorStream)
                    ?.bufferedReader()?.readText() ?: "{}"
                if (code !in 200..299) error("HTTP $code")
                val json = JSONObject(body)
                val jobsArr = json.optJSONArray("jobs") ?: JSONArray()
                val jobs = ArrayList<JobItem>(jobsArr.length())
                for (i in 0 until jobsArr.length()) {
                    jobsArr.optJSONObject(i)?.let { jobs.add(it.toJobItem()) }
                }
                val settingsObj = json.optJSONObject("settings") ?: JSONObject()
                KyokoState(
                    jobs = jobs,
                    dlSpeed = json.optLong("agg_dl", json.optLong("dl_speed", 0L)),
                    ulSpeed = json.optLong("agg_ul", json.optLong("ul_speed", 0L)),
                    freeBytes = json.optLong("vm_free", json.optLong("free_bytes", 0L)),
                    altSpeed = json.optBoolean("alt_speed_enabled", json.optBoolean("alt_speed", false)),
                    maxParallel = json.optInt("max_parallel", 4),
                    settings = settingsObj.toSettingsMap()
                )
            } finally {
                conn.disconnect()
            }
        }
    }

    suspend fun action(action: String, payload: JSONObject = JSONObject()): Result<JSONObject> =
        withContext(Dispatchers.IO) {
            runCatching {
                val bodyJson = JSONObject(payload.toString()).apply {
                    put("action", action)
                }
                val conn = openConn("/api/action", "POST")
                try {
                    OutputStreamWriter(conn.outputStream, Charsets.UTF_8).use {
                        it.write(bodyJson.toString())
                    }
                    val code = conn.responseCode
                    val text = (if (code in 200..299) conn.inputStream else conn.errorStream)
                        ?.bufferedReader()?.readText() ?: "{}"
                    val parsed = runCatching { JSONObject(text) }.getOrElse { JSONObject().put("ok", false).put("error", text) }
                    if (code !in 200..299 && !parsed.has("ok")) {
                        parsed.put("ok", false)
                    }
                    parsed
                } finally {
                    conn.disconnect()
                }
            }
        }

    suspend fun addTransfer(
        text: String = "",
        files: List<Pair<String, String>> = emptyList(),
        category: String = "Default",
        startPaused: Boolean = false
    ): Result<JSONObject> = withContext(Dispatchers.IO) {
        runCatching {
            val bodyJson = JSONObject().apply {
                put("text", text)
                put("category", category)
                put("start_paused", startPaused)
                if (files.isNotEmpty()) {
                    val arr = JSONArray()
                    files.forEach { (name, b64) ->
                        arr.put(JSONObject().put("name", name).put("b64", b64))
                    }
                    put("files", arr)
                }
            }
            val conn = openConn("/api/add", "POST")
            try {
                OutputStreamWriter(conn.outputStream, Charsets.UTF_8).use {
                    it.write(bodyJson.toString())
                }
                val code = conn.responseCode
                val textResp = (if (code in 200..299) conn.inputStream else conn.errorStream)
                    ?.bufferedReader()?.readText() ?: "{}"
                runCatching { JSONObject(textResp) }.getOrElse { JSONObject().put("ok", false).put("error", textResp) }
            } finally {
                conn.disconnect()
            }
        }
    }

    suspend fun downloadBinaryToFile(
        remoteUrl: String,
        destFile: java.io.File,
        onProgress: (Long, Long) -> Unit
    ): Result<java.io.File> = withContext(Dispatchers.IO) {
        runCatching {
            destFile.parentFile?.mkdirs()
            val conn = (URL(remoteUrl).openConnection() as HttpURLConnection).apply {
                instanceFollowRedirects = true
                connectTimeout = 15000
                readTimeout = 30000
                setRequestProperty("User-Agent", "KYOKO/1.2.0")
            }
            try {
                val code = conn.responseCode
                if (code !in 200..299) error("HTTP $code")
                val total = conn.contentLengthLong
                var done = 0L
                val buf = ByteArray(16384)
                val tmp = java.io.File(destFile.parentFile, destFile.name + ".part")
                conn.inputStream.use { inp ->
                    tmp.outputStream().use { out ->
                        while (true) {
                            val n = inp.read(buf)
                            if (n <= 0) break
                            out.write(buf, 0, n)
                            done += n
                            onProgress(done, total)
                        }
                    }
                }
                if (destFile.exists()) destFile.delete()
                if (!tmp.renameTo(destFile)) {
                    tmp.copyTo(destFile, overwrite = true)
                    tmp.delete()
                }
                destFile
            } finally {
                conn.disconnect()
            }
        }
    }
}
