package com.kyoko.app.util

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.ByteArrayOutputStream
import java.net.HttpURLConnection
import java.net.URL

data class RssVerifyResult(
    val ok: Boolean,
    val title: String? = null,
    val itemCount: Int = 0,
    val hasTorrentLinks: Boolean = false,
    val error: String? = null,
)

/**
 * Verifies that a user-supplied URL is reachable over HTTP(S) and returns a valid RSS 2.0,
 * Atom, or RDF/RSS 1.0 XML feed before adding it to Kyoko's RSS poller.
 */
object RssFeedVerifier {
    private const val CONNECT_TIMEOUT_MS = 8_000
    private const val READ_TIMEOUT_MS = 8_000
    private const val MAX_BYTES = 64 * 1024
    private const val MAX_REDIRECTS = 3

    private val ITEM_TAG_RE = Regex("<(?:item|entry)(?:\\s|>)", RegexOption.IGNORE_CASE)
    private val TITLE_TAG_RE = Regex("<title[^>]*>(.*?)</title>", setOf(RegexOption.IGNORE_CASE, RegexOption.DOT_MATCHES_ALL))
    private val CDATA_RE = Regex("^<!\\[CDATA\\[(.*)\\]\\]>$", RegexOption.DOT_MATCHES_ALL)

    suspend fun verify(rawUrl: String): RssVerifyResult = withContext(Dispatchers.IO) {
        var currentUrl = rawUrl.trim()
        var conn: HttpURLConnection? = null
        try {
            var redirects = 0
            while (true) {
                val parsed = URL(currentUrl)
                val scheme = parsed.protocol.lowercase()
                if (scheme != "http" && scheme != "https") {
                    return@withContext RssVerifyResult(ok = false, error = "Only http:// and https:// feed URLs are supported")
                }
                conn?.disconnect()
                conn = (parsed.openConnection() as HttpURLConnection).apply {
                    instanceFollowRedirects = false
                    requestMethod = "GET"
                    connectTimeout = CONNECT_TIMEOUT_MS
                    readTimeout = READ_TIMEOUT_MS
                    setRequestProperty(
                        "Accept",
                        "application/rss+xml, application/atom+xml, application/xml, text/xml;q=0.9, */*;q=0.1",
                    )
                    setRequestProperty("User-Agent", "Kyoko-RSS/1.4")
                }
                val code = conn.responseCode
                if (code in 301..308 && redirects < MAX_REDIRECTS) {
                    val loc = conn.getHeaderField("Location")?.trim()
                    if (loc.isNullOrEmpty()) {
                        return@withContext RssVerifyResult(ok = false, error = "Redirect missing Location header (HTTP $code)")
                    }
                    currentUrl = URL(parsed, loc).toString()
                    redirects++
                    continue
                }
                if (code !in 200..299) {
                    return@withContext RssVerifyResult(ok = false, error = "Server returned HTTP $code")
                }
                break
            }

            val c = conn ?: return@withContext RssVerifyResult(ok = false, error = "Unable to open connection")
            val contentType = (c.contentType ?: "").lowercase()
            val bodyBytes = c.inputStream.use { input ->
                val out = ByteArrayOutputStream()
                val buf = ByteArray(4096)
                var total = 0
                while (total < MAX_BYTES) {
                    val read = input.read(buf, 0, minOf(buf.size, MAX_BYTES - total))
                    if (read <= 0) break
                    out.write(buf, 0, read)
                    total += read
                }
                out.toByteArray()
            }

            if (bodyBytes.isEmpty()) {
                return@withContext RssVerifyResult(ok = false, error = "Feed returned an empty response")
            }

            val text = bodyBytes.toString(Charsets.UTF_8)
            val headLower = text.take(4096).lowercase()

            val looksLikeRssOrAtom =
                headLower.contains("<rss") ||
                    headLower.contains("<feed") ||
                    headLower.contains("<rdf:rdf") ||
                    headLower.contains("<channel>") ||
                    headLower.contains("<channel ")

            if (!looksLikeRssOrAtom) {
                val isHtml = headLower.contains("<!doctype html") || headLower.contains("<html") || contentType.contains("text/html")
                val reason = if (isHtml) {
                    "Not a valid RSS/Atom feed (received an HTML webpage)"
                } else {
                    "URL does not return a valid RSS or Atom XML feed"
                }
                return@withContext RssVerifyResult(ok = false, error = reason)
            }

            val itemCount = ITEM_TAG_RE.findAll(text).count()
            val lowerAll = text.lowercase()
            val hasTorrentLinks =
                lowerAll.contains("magnet:?") ||
                    lowerAll.contains(".torrent") ||
                    lowerAll.contains("application/x-bittorrent") ||
                    lowerAll.contains("<enclosure")

            val title = TITLE_TAG_RE.find(text)?.groupValues?.getOrNull(1)?.trim()?.let { raw ->
                val unwrapped = CDATA_RE.find(raw)?.groupValues?.getOrNull(1) ?: raw
                unwrapped
                    .replace("&amp;", "&")
                    .replace("&lt;", "<")
                    .replace("&gt;", ">")
                    .replace("&quot;", "\"")
                    .replace("&#39;", "'")
                    .replace(Regex("\\s+"), " ")
                    .trim()
                    .take(60)
                    .ifBlank { null }
            }

            RssVerifyResult(
                ok = true,
                title = title,
                itemCount = itemCount,
                hasTorrentLinks = hasTorrentLinks,
            )
        } catch (e: Exception) {
            val msg = when (e) {
                is java.net.UnknownHostException -> "Host could not be resolved"
                is java.net.SocketTimeoutException -> "Connection timed out"
                is javax.net.ssl.SSLException -> "TLS/SSL verification failed"
                else -> e.message?.take(80)?.takeIf { it.isNotBlank() } ?: "Could not reach feed URL"
            }
            RssVerifyResult(ok = false, error = msg)
        } finally {
            conn?.disconnect()
        }
    }
}
