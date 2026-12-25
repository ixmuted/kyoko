package com.kyoko.app.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.res.Configuration
import android.os.Bundle
import android.view.View
import android.widget.RemoteViews
import com.kyoko.app.KyokoApplication
import com.kyoko.app.MainActivity
import com.kyoko.app.R
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.engine.JobUi
import com.kyoko.app.util.Formatters
import kotlin.math.roundToInt

class KyokoDownloadsWidgetProvider : AppWidgetProvider() {

    override fun onUpdate(
        context: Context,
        appWidgetManager: AppWidgetManager,
        appWidgetIds: IntArray,
    ) {
        val app = context.applicationContext as? KyokoApplication
        val snap = if (app?.isClientInitialized == true) app.client.snapshot.value else null
        for (id in appWidgetIds) {
            runCatching { appWidgetManager.updateAppWidget(id, buildViews(context, snap)) }
        }
    }

    override fun onAppWidgetOptionsChanged(
        context: Context,
        appWidgetManager: AppWidgetManager,
        appWidgetId: Int,
        newOptions: Bundle,
    ) {
        onUpdate(context, appWidgetManager, intArrayOf(appWidgetId))
    }

    private class RowIds(val root: Int, val name: Int, val state: Int, val pct: Int)

    companion object {
        private const val MAX_ROWS = 3
        private const val MAX_WIDGET_NAME_CHARS = 80
        private val signatureLock = Any()

        @Volatile
        private var lastSignature: String = ""

        private fun truncateName(raw: String): String {
            val clean = raw.trim().replace(Regex("\\s+"), " ")
            if (clean.length <= MAX_WIDGET_NAME_CHARS) return clean
            return clean.take(MAX_WIDGET_NAME_CHARS - 1).trimEnd() + "…"
        }

        fun updateAll(context: Context, snapshot: EngineSnapshotUi?, force: Boolean = false) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = manager.getAppWidgetIds(ComponentName(context, KyokoDownloadsWidgetProvider::class.java))
            if (ids.isEmpty()) return

            // Everything the widget shows is in the signature, so unchanged content is never redrawn.
            val active = activeDownloads(snapshot)
            val isDark = resolveAppDarkTheme(context, snapshot)
            val redact = snapshot?.settings?.ephemeralMode == true
            val sig = buildString {
                append(if (isDark) "dark" else "light")
                    .append(':')
                    .append(if (redact) "anon" else "show")
                    .append(':')
                    .append(active.size)
                    .append(':')
                    .append(isOffline(context))
                active.take(MAX_ROWS).forEach { j ->
                    val label = if (redact) "Active download" else truncateName(j.name)
                    append('|').append(j.id).append(':').append(label).append(':')
                    append(j.pct.roundToInt()).append(':').append(j.status)
                }
            }
            synchronized(signatureLock) {
                if (!force && sig == lastSignature) return
                val views = buildViews(context, snapshot)
                var anyUpdated = false
                for (id in ids) {
                    val ok = runCatching { manager.updateAppWidget(id, views) }.isSuccess
                    if (ok) anyUpdated = true
                }
                if (anyUpdated) {
                    lastSignature = sig
                }
            }
        }

        private fun resolveAppDarkTheme(context: Context, snapshot: EngineSnapshotUi?): Boolean {
            val fromSnap = snapshot?.settings?.theme?.lowercase()
            val themeMode = if (!fromSnap.isNullOrBlank()) {
                fromSnap
            } else {
                // Fallback to persisted settings.json if process just started for a widget refresh
                runCatching {
                    val f = java.io.File(context.filesDir, "kyoko_state/settings.json")
                    if (f.isFile) {
                        val txt = f.readText()
                        Regex("\"theme\"\\s*:\\s*\"([a-zA-Z]+)\"").find(txt)?.groupValues?.getOrNull(1)?.lowercase()
                    } else null
                }.getOrNull() ?: "system"
            }
            return when (themeMode) {
                "dark" -> true
                "light" -> false
                else -> (context.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES
            }
        }

        private fun isOffline(context: Context): Boolean =
            (context.applicationContext as? KyokoApplication)?.isOffline?.value == true

        private fun activeDownloads(snapshot: EngineSnapshotUi?): List<JobUi> {
            if (snapshot == null) return emptyList()
            return snapshot.jobs.filter { job ->
                val st = job.status.lowercase()
                st == "downloading" || st == "resolving" || st == "checking" || st == "queued" ||
                    (st == "paused" && job.pct < 99.9)
            }
        }

        private fun openApp(context: Context, requestCode: Int, intentAction: String? = null): PendingIntent =
            PendingIntent.getActivity(
                context,
                requestCode,
                Intent(context, MainActivity::class.java).apply {
                    action = intentAction
                    flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )

        private fun buildViews(context: Context, snapshot: EngineSnapshotUi?): RemoteViews {
            val rv = RemoteViews(context.packageName, R.layout.widget_kyoko_downloads)
            val isDark = resolveAppDarkTheme(context, snapshot)
            val redact = snapshot?.settings?.ephemeralMode == true
            val inkPrimary = if (isDark) 0xFFF3F0EA.toInt() else 0xFF1C1B19.toInt()
            val inkMuted = if (isDark) 0xFFA09C94.toInt() else 0xFF66625B.toInt()
            val accent = if (isDark) 0xFFD46B47.toInt() else 0xFFC95E3C.toInt()
            val divider = if (isDark) 0x24FFFFFF else 0x1F1C1B19

            rv.setInt(android.R.id.background, "setBackgroundResource", if (isDark) R.drawable.widget_bg_dark else R.drawable.widget_bg_light)
            rv.setTextColor(R.id.widget_title, inkPrimary)
            rv.setTextColor(R.id.widget_status, inkMuted)
            rv.setTextColor(R.id.widget_empty_title, inkPrimary)
            rv.setTextColor(R.id.widget_empty_hint, inkMuted)
            rv.setInt(R.id.widget_divider_top, "setBackgroundColor", divider)
            rv.setInt(R.id.widget_divider_1, "setBackgroundColor", divider)
            rv.setInt(R.id.widget_divider_2, "setBackgroundColor", divider)
            rv.setInt(R.id.widget_add, "setColorFilter", inkPrimary)
            rv.setInt(R.id.widget_mark, "setColorFilter", accent)
            listOf(R.id.widget_row_1_name, R.id.widget_row_2_name, R.id.widget_row_3_name).forEach { rv.setTextColor(it, inkPrimary) }
            listOf(R.id.widget_row_1_state, R.id.widget_row_2_state, R.id.widget_row_3_state).forEach { rv.setTextColor(it, inkMuted) }
            listOf(R.id.widget_row_1_pct, R.id.widget_row_2_pct, R.id.widget_row_3_pct).forEach { rv.setTextColor(it, accent) }

            rv.setOnClickPendingIntent(android.R.id.background, openApp(context, 1001))
            rv.setOnClickPendingIntent(R.id.widget_add, openApp(context, 1002, MainActivity.ACTION_ADD_TORRENT))

            val offline = isOffline(context)
            val active = activeDownloads(snapshot)

            rv.setTextViewText(R.id.widget_title, context.getString(R.string.widget_title))

            val hidden = (active.size - MAX_ROWS).coerceAtLeast(0)
            val status = when {
                offline && active.isNotEmpty() -> context.getString(R.string.widget_offline)
                hidden > 0 -> context.getString(R.string.widget_more, hidden)
                else -> null
            }
            rv.setViewVisibility(R.id.widget_status, if (status == null) View.GONE else View.VISIBLE)
            if (status != null) rv.setTextViewText(R.id.widget_status, status)

            if (active.isEmpty()) {
                rv.setViewVisibility(R.id.widget_active_container, View.GONE)
                rv.setViewVisibility(R.id.widget_empty_container, View.VISIBLE)
                val emptyTitle = context.getString(if (offline) R.string.widget_offline_title else R.string.widget_empty)
                val emptyHint = context.getString(if (offline) R.string.widget_offline_hint else R.string.widget_empty_hint)
                rv.setTextViewText(R.id.widget_empty_title, emptyTitle)
                rv.setTextViewText(R.id.widget_empty_hint, emptyHint)
                return rv
            }

            rv.setViewVisibility(R.id.widget_empty_container, View.GONE)
            rv.setViewVisibility(R.id.widget_active_container, View.VISIBLE)

            val rows = listOf(
                RowIds(R.id.widget_row_1, R.id.widget_row_1_name, R.id.widget_row_1_state, R.id.widget_row_1_pct),
                RowIds(R.id.widget_row_2, R.id.widget_row_2_name, R.id.widget_row_2_state, R.id.widget_row_2_pct),
                RowIds(R.id.widget_row_3, R.id.widget_row_3_name, R.id.widget_row_3_state, R.id.widget_row_3_pct),
            )
            rows.forEachIndexed { i, row ->
                val job = active.getOrNull(i)
                if (job == null) {
                    // Invisible rather than gone, so the remaining rows keep their height.
                    rv.setViewVisibility(row.root, View.INVISIBLE)
                    return@forEachIndexed
                }
                rv.setViewVisibility(row.root, View.VISIBLE)

                val pct = "${job.pct.roundToInt().coerceIn(0, 100)}%"
                rv.setTextViewText(row.pct, pct)

                val state = job.status.lowercase()
                if (state == "downloading") {
                    rv.setViewVisibility(row.state, View.GONE)
                } else {
                    rv.setViewVisibility(row.state, View.VISIBLE)
                    rv.setTextViewText(row.state, Formatters.stateBadgeLabel(state))
                }

                val name = if (redact) "Active download" else truncateName(job.name.ifBlank { job.infoHash })
                rv.setTextViewText(row.name, name)
            }
            rv.setViewVisibility(R.id.widget_divider_1, if (active.size >= 2) View.VISIBLE else View.INVISIBLE)
            rv.setViewVisibility(R.id.widget_divider_2, if (active.size >= 3) View.VISIBLE else View.INVISIBLE)
            return rv
        }
    }
}
