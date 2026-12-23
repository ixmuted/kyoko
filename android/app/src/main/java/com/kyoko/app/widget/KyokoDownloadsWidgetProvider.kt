package com.kyoko.app.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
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
        val snap = (context.applicationContext as? KyokoApplication)?.client?.snapshot?.value
        for (id in appWidgetIds) {
            appWidgetManager.updateAppWidget(id, buildViews(context, snap))
        }
    }

    companion object {
        @Volatile
        private var lastPushMs: Long = 0L

        @Volatile
        private var lastSignature: String = ""

        fun updateAll(context: Context, snapshot: EngineSnapshotUi?, force: Boolean = false) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = manager.getAppWidgetIds(ComponentName(context, KyokoDownloadsWidgetProvider::class.java))
            if (ids.isEmpty()) return

            val active = activeDownloads(snapshot)
            val sig = buildString {
                append(active.size)
                append('|')
                append(snapshot?.totalDlSpeed ?: 0L)
                active.take(3).forEach { j ->
                    append('|').append(j.id).append(':').append(j.pct.roundToInt()).append(':').append(j.dlSpeed)
                }
            }
            val now = System.currentTimeMillis()
            if (!force && sig == lastSignature && (now - lastPushMs) < 5_000L) return
            if (!force && (now - lastPushMs) < 1_500L) return

            lastPushMs = now
            lastSignature = sig
            val views = buildViews(context, snapshot)
            for (id in ids) {
                manager.updateAppWidget(id, views)
            }
        }

        private fun activeDownloads(snapshot: EngineSnapshotUi?): List<JobUi> {
            if (snapshot == null) return emptyList()
            return snapshot.jobs.filter { job ->
                val st = job.status.lowercase()
                st == "downloading" || st == "resolving" || st == "checking" || st == "queued" ||
                    (st == "paused" && job.pct < 99.9)
            }
        }

        private fun buildViews(context: Context, snapshot: EngineSnapshotUi?): RemoteViews {
            val rv = RemoteViews(context.packageName, R.layout.widget_kyoko_downloads)

            val openAppIntent = PendingIntent.getActivity(
                context,
                1001,
                Intent(context, MainActivity::class.java).apply {
                    flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            val addIntent = PendingIntent.getActivity(
                context,
                1002,
                Intent(context, MainActivity::class.java).apply {
                    action = MainActivity.ACTION_ADD_TORRENT
                    flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            val searchIntent = PendingIntent.getActivity(
                context,
                1003,
                Intent(context, MainActivity::class.java).apply {
                    action = MainActivity.ACTION_SEARCH_TORRENTS
                    flags = Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TOP
                },
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )

            rv.setOnClickPendingIntent(R.id.widget_root, openAppIntent)
            rv.setOnClickPendingIntent(R.id.widget_add_icon, addIntent)
            rv.setOnClickPendingIntent(R.id.widget_empty_add_btn, addIntent)
            rv.setOnClickPendingIntent(R.id.widget_empty_search_btn, searchIntent)

            val active = activeDownloads(snapshot)
            if (active.isEmpty()) {
                rv.setTextViewText(R.id.widget_summary, "No active downloads")
                rv.setViewVisibility(R.id.widget_active_container, View.GONE)
                rv.setViewVisibility(R.id.widget_empty_container, View.VISIBLE)
                val done = snapshot?.doneCnt ?: 0
                rv.setTextViewText(
                    R.id.widget_empty_hint,
                    if (done > 0) "$done completed in Library • Queue is clear" else "No downloads in progress",
                )
            } else {
                val totalDl = snapshot?.totalDlSpeed ?: 0L
                val summary = if (totalDl > 0L) {
                    "${active.size} in progress • ↓ ${Formatters.formatSpeed(totalDl.toDouble())}"
                } else {
                    "${active.size} in progress"
                }
                rv.setTextViewText(R.id.widget_summary, summary)
                rv.setViewVisibility(R.id.widget_empty_container, View.GONE)
                rv.setViewVisibility(R.id.widget_active_container, View.VISIBLE)

                val rowIds = listOf(
                    Triple(R.id.widget_row_1, R.id.widget_row_1_name, Pair(R.id.widget_row_1_meta, R.id.widget_row_1_progress)),
                    Triple(R.id.widget_row_2, R.id.widget_row_2_name, Pair(R.id.widget_row_2_meta, R.id.widget_row_2_progress)),
                    Triple(R.id.widget_row_3, R.id.widget_row_3_name, Pair(R.id.widget_row_3_meta, R.id.widget_row_3_progress)),
                )
                for (i in rowIds.indices) {
                    val (rowId, nameId, metaProg) = rowIds[i]
                    val (metaId, progId) = metaProg
                    val job = active.getOrNull(i)
                    if (job != null) {
                        rv.setViewVisibility(rowId, View.VISIBLE)
                        rv.setTextViewText(nameId, Formatters.truncateName(job.name.ifBlank { job.infoHash }, 28))
                        val pct = job.pct.roundToInt().coerceIn(0, 100)
                        val metaText = when {
                            job.status.equals("paused", ignoreCase = true) -> "$pct% • Paused"
                            job.dlSpeed > 0L -> "$pct% • ${Formatters.formatSpeed(job.dlSpeed.toDouble())}"
                            else -> "$pct% • ${Formatters.stateBadgeLabel(job.status)}"
                        }
                        rv.setTextViewText(metaId, metaText)
                        rv.setProgressBar(progId, 100, pct, false)
                    } else {
                        rv.setViewVisibility(rowId, View.GONE)
                    }
                }
                if (active.size > 3) {
                    rv.setViewVisibility(R.id.widget_more_label, View.VISIBLE)
                    rv.setTextViewText(R.id.widget_more_label, "+${active.size - 3} more in Kyoko")
                } else {
                    rv.setViewVisibility(R.id.widget_more_label, View.GONE)
                }
            }
            return rv
        }
    }
}
