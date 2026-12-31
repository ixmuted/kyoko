package com.kyoko.app.util

import com.kyoko.app.engine.AppSettingsUi
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONObject
import java.io.BufferedReader
import java.io.InputStreamReader
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URLDecoder
import java.net.PasswordAuthentication
import java.net.Authenticator
import android.util.Base64
import java.net.InetSocketAddress
import java.net.Proxy
import java.net.URI
import java.net.URL
import java.net.URLEncoder

data class ApiKeyCheckResult(
    val ok: Boolean,
    val message: String,
)

/**
 * Live validator for VirusTotal v3 and MalwareBazaar v1 API keys.
 * Enforces configured proxy, Tor SOCKS5, anonymous mode, and privacy kill switch (fail-closed).
 */
object ApiKeyValidator {
    private const val PROBE_SHA256 =
        "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    private const val TIMEOUT_MS = 10_000
    private const val USER_AGENT = "Kyoko-Android/1.4"

    internal sealed class ProxyResolution {
        data object Direct : ProxyResolution()
        data class UseProxy(
            val proxy: Proxy,
            val username: String? = null,
            val password: String? = null,
        ) : ProxyResolution()
        data class Blocked(val reason: String) : ProxyResolution()
    }

    @PublishedApi
    internal val threadProxyAuth = ThreadLocal<PasswordAuthentication?>()
    @Volatile
    private var proxyAuthInstalled = false

    @PublishedApi
    internal fun ensureProxyAuthenticatorInstalled() {
        if (proxyAuthInstalled) return
        synchronized(this) {
            if (proxyAuthInstalled) return
            Authenticator.setDefault(object : Authenticator() {
                override fun getPasswordAuthentication(): PasswordAuthentication? {
                    if (requestorType == RequestorType.PROXY) {
                        return threadProxyAuth.get()
                    }
                    return null
                }
            })
            proxyAuthInstalled = true
        }
    }

    internal inline fun <T> withProxyAuth(resolution: ProxyResolution, block: () -> T): T {
        val creds = (resolution as? ProxyResolution.UseProxy)?.let { up ->
            if (!up.username.isNullOrEmpty()) {
                PasswordAuthentication(up.username, (up.password ?: "").toCharArray())
            } else {
                null
            }
        }
        if (creds == null) return block()
        ensureProxyAuthenticatorInstalled()
        threadProxyAuth.set(creds)
        return try {
            block()
        } finally {
            threadProxyAuth.remove()
        }
    }

    internal fun resolveProxy(
        settings: AppSettingsUi?,
        blockedReason: String = "Proxy/Tor or Kill Switch requires a configured proxy before verifying API keys.",
    ): ProxyResolution {
        if (settings == null) return ProxyResolution.Direct
        val px = settings.proxyUrl.trim().ifEmpty {
            if (settings.privacyMaskIp || settings.anonymousMode) settings.torSocks5Proxy.trim() else ""
        }
        val mustProxy = settings.privacyKillSwitch || settings.anonymousMode || settings.privacyMaskIp
        if (px.isEmpty()) {
            return if (mustProxy) ProxyResolution.Blocked(blockedReason) else ProxyResolution.Direct
        }
        val uri = runCatching { URI(px) }.getOrNull()
            ?: return ProxyResolution.Blocked("Invalid configured proxy URL — request blocked.")
        val scheme = uri.scheme?.lowercase().orEmpty()
        val host = uri.host?.takeIf { it.isNotBlank() }
            ?: return ProxyResolution.Blocked("Invalid configured proxy host — request blocked.")
        val port = uri.port.takeIf { it in 1..65535 }
            ?: when (scheme) {
                "http", "https" -> 8080
                "socks4", "socks4a", "socks5", "socks5h" -> 1080
                else -> return ProxyResolution.Blocked("Unsupported proxy scheme ($scheme) — request blocked.")
            }
        var user: String? = null
        var pass: String? = null
        val rawUserInfo = uri.rawUserInfo
        if (!rawUserInfo.isNullOrEmpty()) {
            val idx = rawUserInfo.indexOf(':')
            if (idx >= 0) {
                user = runCatching { URLDecoder.decode(rawUserInfo.substring(0, idx), "UTF-8") }.getOrDefault(rawUserInfo.substring(0, idx))
                pass = runCatching { URLDecoder.decode(rawUserInfo.substring(idx + 1), "UTF-8") }.getOrDefault(rawUserInfo.substring(idx + 1))
            } else {
                user = runCatching { URLDecoder.decode(rawUserInfo, "UTF-8") }.getOrDefault(rawUserInfo)
                pass = ""
            }
        }
        val addr = InetSocketAddress.createUnresolved(host, port)
        val javaProxy = when (scheme) {
            "http", "https" -> Proxy(Proxy.Type.HTTP, addr)
            "socks4", "socks4a", "socks5", "socks5h" -> Proxy(Proxy.Type.SOCKS, addr)
            else -> return ProxyResolution.Blocked("Unsupported proxy scheme ($scheme) — request blocked.")
        }
        return ProxyResolution.UseProxy(javaProxy, user, pass)
    }

    internal fun openConnection(url: URL, resolution: ProxyResolution): HttpURLConnection =
        when (resolution) {
            ProxyResolution.Direct -> url.openConnection() as HttpURLConnection
            is ProxyResolution.UseProxy -> {
                val conn = url.openConnection(resolution.proxy) as HttpURLConnection
                if (resolution.proxy.type() == Proxy.Type.HTTP && !resolution.username.isNullOrEmpty() && url.protocol.equals("http", ignoreCase = true)) {
                    val token = Base64.encodeToString(
                        "${resolution.username}:${resolution.password ?: ""}".toByteArray(Charsets.UTF_8),
                        Base64.NO_WRAP,
                    )
                    conn.setRequestProperty("Proxy-Authorization", "Basic $token")
                }
                conn
            }
            is ProxyResolution.Blocked -> error(resolution.reason)
        }

    suspend fun verifyVirusTotal(apiKey: String, settings: AppSettingsUi? = null): ApiKeyCheckResult = withContext(Dispatchers.IO) {
        val key = apiKey.trim()
        if (key.isEmpty()) return@withContext ApiKeyCheckResult(true, "Cleared")
        if (key.length < 32 || key.length > 128 || key.any { it.code < 33 || it.code > 126 }) {
            return@withContext ApiKeyCheckResult(
                false,
                "VirusTotal API key format looks invalid (expected 64-char hex key).",
            )
        }
        val resolution = resolveProxy(settings)
        if (resolution is ProxyResolution.Blocked) {
            return@withContext ApiKeyCheckResult(false, resolution.reason)
        }
        withProxyAuth(resolution) {
        var conn: HttpURLConnection? = null
        try {
            val url = URL("https://www.virustotal.com/api/v3/files/$PROBE_SHA256")
            conn = openConnection(url, resolution).apply {
                instanceFollowRedirects = false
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
    }

    suspend fun verifyMalwareBazaar(authKey: String, settings: AppSettingsUi? = null): ApiKeyCheckResult = withContext(Dispatchers.IO) {
        val key = authKey.trim()
        if (key.isEmpty()) return@withContext ApiKeyCheckResult(true, "Cleared")
        if (key.length < 16 || key.length > 128 || key.any { it.code < 33 || it.code > 126 }) {
            return@withContext ApiKeyCheckResult(
                false,
                "MalwareBazaar Auth-Key format looks invalid.",
            )
        }
        val resolution = resolveProxy(settings)
        if (resolution is ProxyResolution.Blocked) {
            return@withContext ApiKeyCheckResult(false, resolution.reason)
        }
        withProxyAuth(resolution) {
        var conn: HttpURLConnection? = null
        try {
            val url = URL("https://mb-api.abuse.ch/api/v1/")
            conn = openConnection(url, resolution).apply {
                instanceFollowRedirects = false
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
}
