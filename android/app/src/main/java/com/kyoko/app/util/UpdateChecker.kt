package com.kyoko.app.util

import android.os.Build
import com.kyoko.app.ui.model.AppSettingsUi
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import org.json.JSONArray
import java.io.ByteArrayOutputStream
import java.net.HttpURLConnection
import java.net.URI
import java.net.URL

data class ReleaseInfo(
    val tag: String,
    val name: String,
    val publishedAt: String,
    val notes: String,
    val htmlUrl: String,
    val apkDownloadUrl: String?,
)

data class ReleasesPage(
    val items: List<ReleaseInfo>,
    val hasMore: Boolean,
    val hasUpdate: Boolean,
)

object UpdateChecker {
    private const val RELEASES_API_BASE = "https://api.github.com/repos/ixmuted/kyoko/releases"
    private const val DEFAULT_PER_PAGE = 6
    private const val ALLOWED_RELEASE_PREFIX = "https://github.com/ixmuted/kyoko/"
    private const val DEFAULT_RELEASES_HTML_URL = "https://github.com/ixmuted/kyoko/releases"
    private const val MAX_BODY_BYTES = 1024 * 1024

    private fun isAllowedRepoUrl(raw: String): Boolean {
        val trimmed = raw.trim()
        if (!trimmed.startsWith(ALLOWED_RELEASE_PREFIX, ignoreCase = true)) return false
        return runCatching {
            val uri = URI(trimmed)
            uri.scheme.equals("https", ignoreCase = true) &&
                uri.host.equals("github.com", ignoreCase = true) &&
                (uri.path ?: "").startsWith("/ixmuted/kyoko/")
        }.getOrDefault(false)
    }

    internal fun pickBestApkUrl(
        apkUrls: List<String>,
        supportedAbis: Array<String> = Build.SUPPORTED_ABIS ?: emptyArray(),
    ): String? {
        if (apkUrls.isEmpty()) return null
        val releaseApks = apkUrls.filterNot { url ->
            val fname = url.substringAfterLast('/').lowercase()
            fname.contains("debug")
        }.ifEmpty { apkUrls }

        for (abi in supportedAbis) {
            val cleanAbi = abi.trim().lowercase()
            if (cleanAbi.isEmpty()) continue
            val matched = releaseApks.firstOrNull { url ->
                val fname = url.substringAfterLast('/').lowercase()
                fname.contains("-$cleanAbi.apk") || fname.contains("_$cleanAbi.apk")
            }
            if (matched != null) return matched
        }

        // Fall back to universal APK (e.g. Kyoko.apk), avoiding mismatched ABI splits.
        val knownAbis = listOf("arm64-v8a", "armeabi-v7a", "x86_64", "x86")
        return releaseApks.firstOrNull { url ->
            val fname = url.substringAfterLast('/').lowercase()
            knownAbis.none { abi -> fname.contains("-$abi.apk") || fname.contains("_$abi.apk") }
        } ?: releaseApks.firstOrNull()
    }

    suspend fun fetchReleases(
        currentVersion: String,
        settings: AppSettingsUi? = null,
    ): Result<Pair<List<ReleaseInfo>, Boolean>> =
        fetchReleasesPage(currentVersion, page = 1, perPage = DEFAULT_PER_PAGE, settings = settings)
            .map { it.items to it.hasUpdate }

    suspend fun fetchReleasesPage(
        currentVersion: String,
        page: Int = 1,
        perPage: Int = DEFAULT_PER_PAGE,
        settings: AppSettingsUi? = null,
    ): Result<ReleasesPage> =
        withContext(Dispatchers.IO) {
            runCatching {
                val resolution = ApiKeyValidator.resolveProxy(
                    settings,
                    blockedReason = "Update check blocked by Privacy Kill-Switch / Anonymous Mode (no proxy configured).",
                )
                if (resolution is ApiKeyValidator.ProxyResolution.Blocked) {
                    error(resolution.reason)
                }
                val safePage = page.coerceAtLeast(1)
                val safePerPage = perPage.coerceIn(1, 20)
                val reqUrl = "$RELEASES_API_BASE?per_page=$safePerPage&page=$safePage"
                var linkHeader: String? = null
                val body = ApiKeyValidator.withProxyAuth(resolution) {
                    val conn = ApiKeyValidator.openConnection(URL(reqUrl), resolution).apply {
                        instanceFollowRedirects = false
                        requestMethod = "GET"
                        connectTimeout = 8000
                        readTimeout = 8000
                        setRequestProperty("Accept", "application/vnd.github+json")
                        setRequestProperty("User-Agent", "Kyoko-Android/$currentVersion")
                    }
                    try {
                    val code = conn.responseCode
                    if (code !in 200..299) {
                        val msg = when (code) {
                            403, 429 -> "Rate limited by GitHub. Try again shortly."
                            404 -> "Releases unavailable right now."
                            else -> "Unable to check updates (HTTP $code)."
                        }
                        error(msg)
                    }
                    linkHeader = conn.getHeaderField("Link")
                    conn.inputStream.use { input ->
                        val out = ByteArrayOutputStream()
                        val buf = ByteArray(16 * 1024)
                        while (true) {
                            val n = input.read(buf)
                            if (n < 0) break
                            if (out.size() + n > MAX_BODY_BYTES) {
                                error("Update response exceeded size limit.")
                            }
                            out.write(buf, 0, n)
                        }
                        out.toString(Charsets.UTF_8.name())
                    }
                    } finally {
                        conn.disconnect()
                    }
                }
                val arr = JSONArray(body)
                val list = buildList {
                    for (i in 0 until arr.length()) {
                        val obj = arr.getJSONObject(i)
                        val tag = obj.optString("tag_name", "")
                        val rawTitle = obj.optString("name", tag).ifBlank { tag }
                        val title = rawTitle.replace(Regex("\\bKYOKO\\b"), "Kyoko")
                        val published = obj.optString("published_at", "").take(10)
                        val notes = stripHtmlAndMarkdown(obj.optString("body", ""))
                        val rawHtmlUrl = obj.optString("html_url", DEFAULT_RELEASES_HTML_URL)
                        val htmlUrl = if (isAllowedRepoUrl(rawHtmlUrl)) rawHtmlUrl else DEFAULT_RELEASES_HTML_URL
                        val apkCandidates = mutableListOf<String>()
                        val assets = obj.optJSONArray("assets")
                        if (assets != null) {
                            for (a in 0 until assets.length()) {
                                val asset = assets.getJSONObject(a)
                                val url = asset.optString("browser_download_url", "")
                                if (url.endsWith(".apk", ignoreCase = true) && isAllowedRepoUrl(url)) {
                                    apkCandidates.add(url)
                                }
                            }
                        }
                        val apkUrl = pickBestApkUrl(apkCandidates)
                        add(ReleaseInfo(tag, title, published, notes, htmlUrl, apkUrl))
                    }
                }
                val hasNextFromLink = linkHeader?.contains("rel=\"next\"", ignoreCase = true)
                val hasMore = hasNextFromLink ?: (list.size >= safePerPage)
                val latestTag = if (safePage == 1) list.firstOrNull()?.tag?.trimStart('v', 'V') ?: "" else ""
                val hasUpdate = latestTag.isNotEmpty() && compareSemVer(latestTag, currentVersion.trimStart('v', 'V')) > 0
                ReleasesPage(items = list, hasMore = hasMore, hasUpdate = hasUpdate)
            }
        }

    fun stripHtmlAndMarkdown(raw: String): String {
        if (raw.isBlank()) return ""
        return raw
            .replace(Regex("<!--.*?-->", setOf(RegexOption.DOT_MATCHES_ALL)), "")
            .replace(Regex("<(script|style)[^>]*>.*?</\\1>", setOf(RegexOption.DOT_MATCHES_ALL, RegexOption.IGNORE_CASE)), "")
            .replace(Regex("<img[^>]*>", RegexOption.IGNORE_CASE), "")
            .replace(Regex("<br\\s*/?>", RegexOption.IGNORE_CASE), "\n")
            .replace(Regex("</(p|div|h[1-6]|li|tr)>", RegexOption.IGNORE_CASE), "\n")
            .replace(Regex("<[^>]+>"), "")
            .replace(Regex("!\\[[^\\]]*\\]\\([^)]*\\)"), "")
            .replace(Regex("\\[([^\\]]+)\\]\\([^)]*\\)"), "$1")
            .replace(Regex("^#{1,6}\\s+", RegexOption.MULTILINE), "")
            .replace("**", "")
            .replace("__", "")
            .replace("`", "")
            .replace("&amp;", "&")
            .replace("&lt;", "<")
            .replace("&gt;", ">")
            .replace("&quot;", "\"")
            .replace("&#39;", "'")
            .replace("&nbsp;", " ")
            .replace(Regex("\\bKYOKO\\b"), "Kyoko")
            .lines()
            .map { it.trim() }
            .filter { it.isNotEmpty() }
            .joinToString("\n")
            .replace(Regex("\n{2,}"), "\n")
            .trim()
    }

    /** The first few points of a release note, with an ellipsis when there is more. */
    fun summarize(notes: String, maxPoints: Int = 3, maxChars: Int = 110): String {
        val lines = notes.lines().map { it.trim() }.filter { it.isNotEmpty() }
        val bullets = lines.filter { it.startsWith("- ") || it.startsWith("* ") || it.startsWith("• ") }
        val source = bullets.ifEmpty { lines }
        val shown = source.take(maxPoints).map { line ->
            val text = line.removePrefix("- ").removePrefix("* ").removePrefix("• ")
            val clipped = if (text.length > maxChars) text.take(maxChars).trimEnd() + "…" else text
            "• $clipped"
        }
        val more = if (source.size > maxPoints) "\n…" else ""
        return shown.joinToString("\n") + more
    }

    fun compareSemVer(a: String, b: String): Int {
        val cleanA = a.trim().trimStart('v', 'V').substringBefore('+')
        val cleanB = b.trim().trimStart('v', 'V').substringBefore('+')
        val coreA = cleanA.substringBefore('-').split(".").map { it.toIntOrNull() ?: 0 }
        val coreB = cleanB.substringBefore('-').split(".").map { it.toIntOrNull() ?: 0 }
        val n = maxOf(coreA.size, coreB.size)
        for (i in 0 until n) {
            val va = coreA.getOrElse(i) { 0 }
            val vb = coreB.getOrElse(i) { 0 }
            if (va != vb) return va.compareTo(vb)
        }
        val preA = cleanA.substringAfter('-', "").takeIf { '-' in cleanA && it.isNotEmpty() }
        val preB = cleanB.substringAfter('-', "").takeIf { '-' in cleanB && it.isNotEmpty() }
        if (preA == null && preB == null) return 0
        if (preA == null) return 1
        if (preB == null) return -1
        val idsA = preA.split('.')
        val idsB = preB.split('.')
        val m = minOf(idsA.size, idsB.size)
        for (i in 0 until m) {
            val ia = idsA[i]
            val ib = idsB[i]
            if (ia == ib) continue
            val na = ia.toLongOrNull()
            val nb = ib.toLongOrNull()
            return when {
                na != null && nb != null -> na.compareTo(nb)
                na != null -> -1
                nb != null -> 1
                else -> ia.compareTo(ib)
            }
        }
        return idsA.size.compareTo(idsB.size)
    }
}
