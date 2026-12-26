package com.kyoko.app.ui.screens.settings

import java.net.URI

internal object SettingsValidators {
    private val SPEED_RE = Regex("^(0|[1-9]\\d*[KM])$")
    private val SIZE_LIMIT_RE = Regex("^(0|[1-9]\\d*[MGT])$")
    private val EXT_TOKEN_RE = Regex("^[a-z0-9]{1,15}$")
    private val PROXY_SCHEMES = setOf("http", "https", "socks4", "socks4a", "socks5", "socks5h")

    fun normalizeSizeLimit(raw: String): String? {
        val cleaned = raw.trim().uppercase()
        if (cleaned.isEmpty() || cleaned == "0" || cleaned == "OFF" || cleaned == "NONE" || cleaned == "UNLIMITED" || cleaned == "NO LIMIT") {
            return "0"
        }
        if (!SIZE_LIMIT_RE.matches(cleaned)) return null
        val num = cleaned.dropLast(1).toLongOrNull() ?: return null
        val mult = when (cleaned.last()) {
            'M' -> 1024L * 1024L
            'G' -> 1024L * 1024L * 1024L
            else -> 1024L * 1024L * 1024L * 1024L
        }
        val total = try { Math.multiplyExact(num, mult) } catch (_: ArithmeticException) { return null }
        val minBytes = 10L * 1024L * 1024L
        val maxBytes = 100L * 1024L * 1024L * 1024L * 1024L
        return if (total in minBytes..maxBytes) cleaned else null
    }

    fun parseSizeLimitBytes(raw: String): Long {
        val norm = normalizeSizeLimit(raw) ?: return 0L
        if (norm == "0") return 0L
        val num = norm.dropLast(1).toLongOrNull() ?: return 0L
        val mult = when (norm.last()) {
            'M' -> 1024L * 1024L
            'G' -> 1024L * 1024L * 1024L
            else -> 1024L * 1024L * 1024L * 1024L
        }
        return try { Math.multiplyExact(num, mult) } catch (_: ArithmeticException) { 0L }
    }

    fun parseBatteryThreshold(raw: String): Int? {
        val cleaned = raw.trim().trimEnd('%').trim()
        if (cleaned.equals("off", ignoreCase = true) || cleaned == "0") return 0
        val v = cleaned.toIntOrNull() ?: return null
        return if (v in 0..20) v else null
    }

    fun normalizeSpeedLimit(raw: String): String? {
        val cleaned = raw.trim().uppercase()
        return if (SPEED_RE.matches(cleaned)) cleaned else null
    }

    fun parseParallelDownloads(raw: String): Int? {
        val v = raw.trim().toIntOrNull() ?: return null
        return if (v in 1..16) v else null
    }

    fun parseSeedRatio(raw: String): Double? {
        val v = raw.trim().toDoubleOrNull() ?: return null
        return if (v.isFinite() && v in 0.0..100.0) v else null
    }

    fun parsePort(raw: String): Int? {
        val v = raw.trim().toIntOrNull() ?: return null
        return if (v in 1024..65535) v else null
    }

    fun normalizeMaxPeers(raw: String): String? {
        val cleaned = raw.trim().lowercase()
        if (cleaned == "auto") return "auto"
        val v = cleaned.toIntOrNull() ?: return null
        return if (v in 10..500) v.toString() else null
    }

    fun normalizeProxyUrl(raw: String): String? {
        val cleaned = raw.trim()
        if (cleaned.isEmpty()) return ""
        if (cleaned.any { it.isWhitespace() }) return null
        return try {
            val uri = URI(cleaned)
            val scheme = uri.scheme?.lowercase() ?: return null
            if (scheme !in PROXY_SCHEMES) return null
            val host = uri.host ?: return null
            if (host.isBlank()) return null
            val port = uri.port
            if (port != -1 && port !in 1..65535) return null
            cleaned
        } catch (_: Exception) {
            null
        }
    }

    private fun hasControlOrBidi(s: String): Boolean = s.any {
        it.code < 32 ||
            it.code == 127 ||
            it in '\u202A'..'\u202E' ||
            it in '\u2066'..'\u2069' ||
            it == '\u200E' ||
            it == '\u200F' ||
            it == '\u061C'
    }

    fun normalizeCategoryName(raw: String, existing: List<String>): String? {
        val cleaned = raw.trim()
        if (cleaned.length !in 3..10) return null
        if (cleaned.equals("Default", ignoreCase = true)) return null
        if (cleaned.contains('/') || cleaned.contains('\\') || cleaned.contains("..") || hasControlOrBidi(cleaned)) {
            return null
        }
        if (existing.any { it.equals(cleaned, ignoreCase = true) }) return null
        return cleaned
    }

    fun normalizeExtensions(raw: String): String? {
        val trimmed = raw.trim()
        if (trimmed.isEmpty()) return null
        val tokens = trimmed.split(',').map { it.trim().trimStart('.').lowercase() }
        if (tokens.isEmpty() || tokens.any { !EXT_TOKEN_RE.matches(it) }) return null
        return tokens.distinct().joinToString(",")
    }

    fun normalizeHttpUrl(raw: String): String? {
        val cleaned = raw.trim()
        if (cleaned.isEmpty() || cleaned.any { it.isWhitespace() } || hasControlOrBidi(cleaned)) return null
        return try {
            val uri = URI(cleaned)
            val scheme = uri.scheme?.lowercase() ?: return null
            if (scheme != "http" && scheme != "https") return null
            if (uri.rawUserInfo != null) return null
            val host = uri.host ?: return null
            if (host.isBlank() || (!host.contains('.') && !host.equals("localhost", ignoreCase = true))) return null
            val port = uri.port
            if (port != -1 && port !in 1..65535) return null
            cleaned
        } catch (_: Exception) {
            null
        }
    }
}
