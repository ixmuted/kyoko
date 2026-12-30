package com.kyoko.app.util

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.net.URLEncoder

data class ApiKeyCheckResult(
    val ok: Boolean,
    val message: String,
)

/**
 * Live validator for VirusTotal v3 and MalwareBazaar v1 API keys.
 * Uses only standard HttpURLConnection (API 26+ compatible) and runs on Dispatchers.IO.
 */
object ApiKeyValidator {
    private const val PROBE_SHA256 =
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    private const val TIMEOUT_MS = 10_000
    private const val USER_AGENT = "Kyoko-Android/1.4"

    suspend fun verifyVirusTotal(apiKey: String): ApiKeyCheckResult = withContext(Dispatchers.IO) {
        val key = apiKey.trim()
        if (key.isEmpty()) return@withContext ApiKeyCheckResult(true, "Cleared")
        if (key.length < 32 || key.length > 128 || key.any { it.code < 33 || it.code > 126 }) {
            return@withContext ApiKeyCheckResult(
                false,
                "VirusTotal API key format looks invalid (expected 64-char hex key).",
            )
        }
        var conn: HttpURLConnection? = null
        try {
            val url = URL("https://www.virustotal.com/api/v3/files/$PROBE_SHA256")
            conn = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = TIMEOUT_MS
                readTimeout = TIMEOUT_MS
                setRequestProperty("x-apikey", key)
                setRequestProperty("Accept", "application/json")
                setRequestProperty("User-Agent", USER_AGENT)
            }
            val code = conn.responseCode
            when (code) {
                200, 404 -> ApiKeyCheckResult(true, "VirusTotal API key verified")
                429 -> ApiKeyCheckResult(true, "VirusTotal API key verified (rate-limited)")
                401, 403 -> ApiKeyCheckResult(
                    false,
                    "VirusTotal rejected this API key (HTTP $code). Check your key at virustotal.com.",
                )
                else -> ApiKeyCheckResult(
                    false,
                    "VirusTotal verification failed (HTTP $code). Please try again.",
                )
            }
        } catch (e: Throwable) {
            ApiKeyCheckResult(
                false,
                "Could not reach VirusTotal to verify key: ${e.message ?: "network error"}",
            )
        } finally {
            runCatching { conn?.disconnect() }
        }
    }

    suspend fun verifyMalwareBazaar(authKey: String): ApiKeyCheckResult = withContext(Dispatchers.IO) {
        val key = authKey.trim()
        if (key.isEmpty()) return@withContext ApiKeyCheckResult(true, "Cleared")
        if (key.length < 16 || key.length > 128 || key.any { it.code < 33 || it.code > 126 }) {
            return@withContext ApiKeyCheckResult(
                false,
                "MalwareBazaar Auth-Key format looks invalid.",
            )
        }
        var conn: HttpURLConnection? = null
        try {
            val url = URL("https://mb-api.abuse.ch/api/v1/")
            conn = (url.openConnection() as HttpURLConnection).apply {
                requestMethod = "POST"
                connectTimeout = TIMEOUT_MS
                readTimeout = TIMEOUT_MS
                doOutput = true
                setRequestProperty("Auth-Key", key)
                setRequestProperty("Content-Type", "application/x-www-form-urlencoded")
                setRequestProperty("Accept", "application/json")
                setRequestProperty("User-Agent", USER_AGENT)
            }
            val body = "query=get_info&hash=${URLEncoder.encode(PROBE_SHA256, "UTF-8")}"
            OutputStreamWriter(conn.outputStream, Charsets.UTF_8).use { writer ->
                writer.write(body)
                writer.flush()
            }
            val code = conn.responseCode
            val stream = if (code in 200..299) conn.inputStream else conn.errorStream
            val raw = stream?.let { s ->
                BufferedReader(InputStreamReader(s, Charsets.UTF_8)).use { it.readText() }
            }.orEmpty()
            if (code == 401 || code == 403) {
                return@withContext ApiKeyCheckResult(
                    false,
                    "MalwareBazaar rejected this Auth-Key (HTTP $code). Check your key at auth.abuse.ch.",
                )
            }
            val status = runCatching {
                JSONObject(raw).optString("query_status", "").trim().lowercase()
            }.getOrDefault("")
            when (status) {
                "ok", "hash_not_found", "no_results" ->
                    ApiKeyCheckResult(true, "MalwareBazaar Auth-Key verified")
                "unknown_auth_key", "invalid_auth_key", "no_auth_key", "user_blacklisted" ->
                    ApiKeyCheckResult(
                        false,
                        "MalwareBazaar rejected this Auth-Key ($status). Check your key at auth.abuse.ch.",
                    )
                else -> if (code in 200..299 && status.isNotEmpty()) {
                    ApiKeyCheckResult(true, "MalwareBazaar Auth-Key verified")
                } else {
                    ApiKeyCheckResult(
                        false,
                        "MalwareBazaar verification failed (HTTP $code). Please try again.",
                    )
                }
            }
        } catch (e: Throwable) {
            ApiKeyCheckResult(
                false,
                "Could not reach MalwareBazaar to verify Auth-Key: ${e.message ?: "network error"}",
            )
        } finally {
            runCatching { conn?.disconnect() }
        }
    }
}
