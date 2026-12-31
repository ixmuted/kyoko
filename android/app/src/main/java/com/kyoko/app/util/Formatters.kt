package com.kyoko.app.util

import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import kotlin.math.abs

object Formatters {
    @Volatile
    var use24HourTime: Boolean = false

    private val units = arrayOf("B", "KB", "MB", "GB", "TB", "PB")

    fun formatStorageSize(bytes: Long): String {
        val safe = bytes.coerceAtLeast(0L)
        if (safe < 1024L) return if (safe == 1L) "1 Byte" else "$safe Bytes"
        return formatBytes(safe)
    }

    fun formatBytes(bytes: Long): String {
        val safe = bytes.coerceAtLeast(0L)
        if (safe < 1024L) return "$safe B"
        var value = safe.toDouble()
        var idx = 0
        while (value >= 1024.0 && idx < units.lastIndex) {
            value /= 1024.0
            idx++
        }
        return if (value >= 100.0 || idx == 0) {
            String.format(Locale.US, "%.0f %s", value, units[idx])
        } else if (value >= 10.0) {
            String.format(Locale.US, "%.1f %s", value, units[idx])
        } else {
            String.format(Locale.US, "%.2f %s", value, units[idx])
        }
    }

    fun formatSpeed(bytesPerSec: Double): String {
        val safe = bytesPerSec.coerceAtLeast(0.0)
        if (safe < 1024.0) return "${safe.toInt()} B/s"
        var value = safe
        var idx = 0
        while (value >= 1024.0 && idx < units.lastIndex) {
            value /= 1024.0
            idx++
        }
        val fmt = if (value >= 100.0) "%.0f %s/s" else "%.1f %s/s"
        return String.format(Locale.US, fmt, value, units[idx])
    }

    fun formatEta(seconds: Long): String {
        if (seconds < 0) return "—"
        if (seconds == 0L) return "0s"
        val d = seconds / 86400
        val h = (seconds % 86400) / 3600
        val m = (seconds % 3600) / 60
        val s = seconds % 60
        return when {
            d > 0 -> "${d}d ${h}h"
            h > 0 -> "${h}h ${m}m"
            m > 0 -> "${m}m ${s}s"
            else -> "${s}s"
        }
    }

    fun formatPercent(progress: Double): String {
        val pct = (progress.coerceIn(0.0, 1.0) * 100.0)
        return if (pct >= 99.95 && progress < 1.0) {
            "99.9%"
        } else if (pct == 0.0 || pct >= 100.0) {
            String.format(Locale.US, "%.0f%%", pct)
        } else {
            String.format(Locale.US, "%.1f%%", pct)
        }
    }

    fun formatRatio(ratio: Double): String =
        String.format(Locale.US, "%.2f", ratio.coerceAtLeast(0.0))

    fun formatRelativeTime(epochSeconds: Long, nowSeconds: Long = System.currentTimeMillis() / 1000L): String {
        if (epochSeconds <= 0L) return "Just now"
        val diff = abs(nowSeconds - epochSeconds)
        return when {
            diff < 60L -> "Just now"
            diff < 3600L -> "${diff / 60L}m ago"
            diff < 86400L -> "${diff / 3600L}h ago"
            diff < 604800L -> "${diff / 86400L}d ago"
            else -> {
                val fmt = SimpleDateFormat("MMM d, yyyy", Locale.US)
                fmt.format(Date(epochSeconds * 1000L))
            }
        }
    }

    fun formatDateTime(epochSeconds: Long, use24Hour: Boolean = use24HourTime): String {
        if (epochSeconds <= 0L) return "—"
        val pattern = if (use24Hour) "MMM d, yyyy, HH:mm" else "MMM d, yyyy, h:mm a"
        val fmt = SimpleDateFormat(pattern, Locale.US)
        return fmt.format(Date(epochSeconds * 1000L))
    }

    /** Truncates long filenames cleanly while preserving short file extensions (e.g. ".mkv"). */
    fun truncateName(name: String, maxChars: Int = 34): String {
        val clean = name.trim()
        if (clean.length <= maxChars || maxChars < 8) return clean
        val dot = clean.lastIndexOf('.')
        val ext = if (dot > 0 && clean.length - dot in 2..6) clean.substring(dot) else ""
        val keep = (maxChars - ext.length - 1).coerceAtLeast(4)
        return clean.take(keep).trimEnd('.', ' ', '-', '_') + "…" + ext
    }

    fun stateBadgeLabel(state: String): String = when (state.trim().lowercase()) {
        "downloading" -> "Downloading"
        "seeding" -> "Seeding"
        "paused" -> "Paused"
        "queued" -> "Queued"
        "checking" -> "Checking"
        "metadata" -> "Fetching metadata"
        "completed" -> "Completed"
        "bookmarked" -> "Bookmarked"
        "error", "failed" -> "Error"
        else -> state.replaceFirstChar { if (it.isLowerCase()) it.titlecase(Locale.US) else it.toString() }
    }
}
