package com.kyoko.app.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.res.Configuration
import android.graphics.Bitmap
import android.os.Bundle
import android.view.View
import android.widget.RemoteViews
import androidx.core.content.ContextCompat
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
        val snap = app?.client?.snapshot?.value
        for (id in appWidgetIds) {
            appWidgetManager.updateAppWidget(id, buildViews(context, snap, widthDp(appWidgetManager, id)))
        }
    }

    // Names are shortened to the widget's width, so redraw when the launcher changes it.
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
        private const val DEFAULT_WIDTH_DP = 320
        private const val SIDE_PADDING_DP = 32
        private const val GAP_DP = 12
        private const val STATE_GAP_DP = 8

        @Volatile
        private var lastSignature: String = ""

        fun updateAll(context: Context, snapshot: EngineSnapshotUi?, force: Boolean = false) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = manager.getAppWidgetIds(ComponentName(context, KyokoDownloadsWidgetProvider::class.java))
            if (ids.isEmpty()) return

            // Everything the widget shows is in the signature, so unchanged content is never redrawn.
            val active = activeDownloads(snapshot)
            val nightMode = context.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK
            val sig = buildString {
                append(nightMode).append(':').append(active.size).append(':').append(isOffline(context))
                    .append(':').append(snapshot?.settings?.uiFont)
                active.take(MAX_ROWS).forEach { j ->
                    append('|').append(j.id).append(':').append(j.name).append(':')
                    append(j.pct.roundToInt()).append(':').append(j.status)
                }
            }
            if (!force && sig == lastSignature) return

            lastSignature = sig
            for (id in ids) {
                manager.updateAppWidget(id, buildViews(context, snapshot, widthDp(manager, id)))
            }
        }

        private fun widthDp(manager: AppWidgetManager, id: Int): Int =
            manager.getAppWidgetOptions(id)
                .getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH)
                .takeIf { it > 0 } ?: DEFAULT_WIDTH_DP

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

        private fun RemoteViews.setText(viewId: Int, bitmap: Bitmap, spoken: String) {
            setImageViewBitmap(viewId, bitmap)
            setContentDescription(viewId, spoken)
        }

        private fun buildViews(context: Context, snapshot: EngineSnapshotUi?, widthDp: Int): RemoteViews {
            val rv = RemoteViews(context.packageName, R.layout.widget_kyoko_downloads)
            rv.setOnClickPendingIntent(android.R.id.background, openApp(context, 1001))
            rv.setOnClickPendingIntent(R.id.widget_add, openApp(context, 1002, MainActivity.ACTION_ADD_TORRENT))

            val text = WidgetText(context, snapshot?.settings?.uiFont ?: "editorial")
            val primaryColor = ContextCompat.getColor(context, R.color.widget_ink_primary)
            val mutedColor = ContextCompat.getColor(context, R.color.widget_ink_muted)
            val accentColor = ContextCompat.getColor(context, R.color.widget_accent)
            val density = context.resources.displayMetrics.density
            val offline = isOffline(context)
            val active = activeDownloads(snapshot)

            val title = context.getString(R.string.widget_title)
            rv.setText(R.id.widget_title, text.draw(title, text.heading, 16f, primaryColor), title)

            val hidden = (active.size - MAX_ROWS).coerceAtLeast(0)
            val status = when {
                offline && active.isNotEmpty() -> context.getString(R.string.widget_offline)
                hidden > 0 -> context.getString(R.string.widget_more, hidden)
                else -> null
            }
            rv.setViewVisibility(R.id.widget_status, if (status == null) View.GONE else View.VISIBLE)
            if (status != null) rv.setText(R.id.widget_status, text.draw(status, text.muted, 11.5f, mutedColor), status)

            if (active.isEmpty()) {
                rv.setViewVisibility(R.id.widget_active_container, View.GONE)
                rv.setViewVisibility(R.id.widget_empty_container, View.VISIBLE)
                val emptyTitle = context.getString(if (offline) R.string.widget_offline_title else R.string.widget_empty)
                val emptyHint = context.getString(if (offline) R.string.widget_offline_hint else R.string.widget_empty_hint)
                val maxPx = ((widthDp - SIDE_PADDING_DP) * density).toInt().coerceAtLeast(1)
                rv.setText(R.id.widget_empty_title, text.draw(emptyTitle, text.heading, 15f, primaryColor, maxPx), emptyTitle)
                rv.setText(R.id.widget_empty_hint, text.draw(emptyHint, text.muted, 12f, mutedColor, maxPx), emptyHint)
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
                var nameWidth = (widthDp - SIDE_PADDING_DP - GAP_DP) * density

                val pct = "${job.pct.roundToInt().coerceIn(0, 100)}%"
                val pctBitmap = text.draw(pct, text.mono, 12.5f, accentColor)
                rv.setText(row.pct, pctBitmap, pct)
                nameWidth -= pctBitmap.width

                val state = job.status.lowercase()
                if (state == "downloading") {
                    rv.setViewVisibility(row.state, View.GONE)
                } else {
                    val label = Formatters.stateBadgeLabel(state)
                    val labelBitmap = text.draw(label, text.muted, 11.5f, mutedColor)
                    rv.setViewVisibility(row.state, View.VISIBLE)
                    rv.setText(row.state, labelBitmap, label)
                    nameWidth -= labelBitmap.width + STATE_GAP_DP * density
                }

                val name = job.name.ifBlank { job.infoHash }
                rv.setText(row.name, text.draw(name, text.body, 13f, primaryColor, nameWidth.toInt().coerceAtLeast(1)), name)
            }
            rv.setViewVisibility(R.id.widget_divider_1, if (active.size >= 2) View.VISIBLE else View.INVISIBLE)
            rv.setViewVisibility(R.id.widget_divider_2, if (active.size >= 3) View.VISIBLE else View.INVISIBLE)
            return rv
        }
    }
}
