package com.kyoko.app.widget

import android.app.PendingIntent
import android.appwidget.AppWidgetManager
import android.appwidget.AppWidgetProvider
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.text.TextUtils
import android.util.TypedValue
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
            val cfg = WidgetPrefs.load(context, id)
            val minWidthDp = runCatching {
                appWidgetManager.getAppWidgetOptions(id).getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0)
            }.getOrDefault(0)
            runCatching { appWidgetManager.updateAppWidget(id, buildViews(context, snap, cfg, minWidthDp)) }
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

    override fun onDeleted(context: Context, appWidgetIds: IntArray) {
        super.onDeleted(context, appWidgetIds)
        synchronized(signatureLock) {
            for (id in appWidgetIds) {
                WidgetPrefs.delete(context, id)
                lastSignatures.remove(id)
            }
        }
    }

    private class RowIds(val root: Int, val ring: Int, val nameImg: Int, val metaImg: Int)

    companion object {
        private const val MAX_ROWS = 3
        private const val MAX_TITLE_WORDS = 5
        private const val MAX_TITLE_CHARS = 28
        private val RELEASE_TAG_RE = Regex("(?i)\\b(S\\d{1,2}E\\d{1,2}|\\d{3,4}p|WEB[-.]?DL|BluRay|HEVC|x264|x265|AAC|FLAC|HDR|10bit|REPACK|PROPER)\\b")
        private val signatureLock = Any()
        private val lastSignatures = mutableMapOf<Int, String>()

        /**
         * Turns long dotted/underscored torrent names into short, readable titles for the widget
         * (e.g. "My.Dress.Up.Darling.S02E01.Wakana.Gojo.mkv" -> "My Dress Up Darling").
         */
        internal fun shortTitle(raw: String): String {
            val cleaned = raw.trim()
                .replace(Regex("\\.[A-Za-z0-9]{2,4}$"), "")
                .replace(Regex("[._]+"), " ")
                .replace(Regex("\\s+"), " ")
                .trim()
            val beforeTag = RELEASE_TAG_RE.split(cleaned).firstOrNull()?.trim().orEmpty()
            val base = if (beforeTag.length >= 3) beforeTag else cleaned
            if (base.isEmpty()) return "Download"
            val words = base.split(" ").filter { it.isNotBlank() }
            val picked = words.take(MAX_TITLE_WORDS).joinToString(" ")
            return if (picked.length <= MAX_TITLE_CHARS) picked else picked.take(MAX_TITLE_CHARS - 1).trimEnd() + "…"
        }

        fun updateWidget(context: Context, appWidgetId: Int) {
            val manager = AppWidgetManager.getInstance(context)
            val app = context.applicationContext as? KyokoApplication
            val snap = if (app?.isClientInitialized == true) app.client.snapshot.value else null
            val cfg = WidgetPrefs.load(context, appWidgetId)
            val minWidthDp = runCatching {
                manager.getAppWidgetOptions(appWidgetId).getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0)
            }.getOrDefault(0)
            val active = activeDownloads(snap)
            val sig = buildSignature(context, snap, active, cfg, minWidthDp)
            synchronized(signatureLock) {
                val ok = runCatching { manager.updateAppWidget(appWidgetId, buildViews(context, snap, cfg, minWidthDp)) }.isSuccess
                if (ok) {
                    lastSignatures[appWidgetId] = sig
                }
            }
        }

        fun updateAll(context: Context, snapshot: EngineSnapshotUi?, force: Boolean = false) {
            val manager = AppWidgetManager.getInstance(context)
            val ids = manager.getAppWidgetIds(ComponentName(context, KyokoDownloadsWidgetProvider::class.java))
            if (ids.isEmpty()) return

            val active = activeDownloads(snapshot)
            synchronized(signatureLock) {
                for (id in ids) {
                    val cfg = WidgetPrefs.load(context, id)
                    val minWidthDp = runCatching {
                        manager.getAppWidgetOptions(id).getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH, 0)
                    }.getOrDefault(0)
                    val sig = buildSignature(context, snapshot, active, cfg, minWidthDp)
                    if (!force && sig == lastSignatures[id]) continue
                    val ok = runCatching { manager.updateAppWidget(id, buildViews(context, snapshot, cfg, minWidthDp)) }.isSuccess
                    if (ok) {
                        lastSignatures[id] = sig
                    }
                }
            }
        }

        private fun buildSignature(
            context: Context,
            snapshot: EngineSnapshotUi?,
            active: List<JobUi>,
            cfg: WidgetConfig,
            minWidthDp: Int = 0,
        ): String {
            val isDark = cfg.resolveIsDark(context)
            val redact = snapshot?.settings?.ephemeralMode == true
            return buildString {
                append(if (isDark) "dark" else "light")
                    .append(':').append(cfg.bgEnabled)
                    .append(':').append(cfg.snappedTransparency)
                    .append(':').append(if (redact) "anon" else "show")
                    .append(':').append(active.size)
                    .append(':').append(isOffline(context))
                    .append(':').append(minWidthDp)
                active.take(MAX_ROWS).forEach { j ->
                    val label = if (redact) "Active download" else shortTitle(j.name.ifBlank { j.infoHash })
                    append('|').append(j.id).append(':').append(label).append(':')
                    append(j.pct.roundToInt()).append(':').append(j.status)
                }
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

        private fun dp(context: Context, value: Float): Int =
            TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, value, context.resources.displayMetrics).toInt()

        private fun buildViews(
            context: Context,
            snapshot: EngineSnapshotUi?,
            cfg: WidgetConfig,
            minWidthDp: Int = 0,
        ): RemoteViews {
            val rv = RemoteViews(context.packageName, R.layout.widget_kyoko_downloads)
            val isDark = cfg.resolveIsDark(context)
            val clearBg = cfg.isMostlyClear
            val redact = snapshot?.settings?.ephemeralMode == true
            val wt = WidgetText(context)

            val inkPrimary = if (isDark) 0xFFFFFFFF.toInt() else 0xFF141413.toInt()
            val inkMuted = when {
                isDark && clearBg -> 0xFFD9D9D9.toInt()
                isDark -> 0xFF8C8C8C.toInt()
                clearBg -> 0xFF3A3A38.toInt()
                else -> 0xFF6E6E6E.toInt()
            }
            val statusCoral = if (isDark) 0xFFE67E56.toInt() else 0xFFC95E3C.toInt()
            val ringActive = if (isDark) 0xFF7B68EE.toInt() else 0xFF6D5AE6.toInt()
            val ringTrack = when {
                isDark && clearBg -> 0x55FFFFFF
                isDark -> 0xFF232329.toInt()
                clearBg -> 0x44000000
                else -> 0x246D5AE6
            }
            val dividerColor = when {
                isDark && clearBg -> 0x40FFFFFF
                isDark -> 0xFF222222.toInt()
                clearBg -> 0x28000000
                else -> 0xFFECECEC.toInt()
            }
            val shadowColor: Int? = when {
                clearBg && isDark -> 0x99000000.toInt()
                clearBg -> 0x66FFFFFF
                else -> null
            }

            rv.setInt(android.R.id.background, "setBackgroundResource", cfg.bgDrawableRes(isDark))
            rv.setInt(R.id.widget_divider_1, "setBackgroundColor", dividerColor)
            rv.setInt(R.id.widget_divider_2, "setBackgroundColor", dividerColor)
            rv.setInt(R.id.widget_add, "setBackgroundResource", cfg.addCircleRes(isDark))
            rv.setImageViewResource(R.id.widget_add, cfg.addIconRes(isDark))

            rv.setOnClickPendingIntent(android.R.id.background, openApp(context, 1001))
            rv.setOnClickPendingIntent(R.id.widget_add, openApp(context, 1002, MainActivity.ACTION_ADD_TORRENT))

            val offline = isOffline(context)
            val active = activeDownloads(snapshot)

            val titleBitmap = wt.draw(
                text = context.getString(R.string.widget_title),
                face = wt.heading,
                sizeSp = 20f,
                color = inkPrimary,
                maxWidthPx = dp(context, 210f),
                shadowColor = shadowColor,
            )
            rv.setImageViewBitmap(R.id.widget_title_img, titleBitmap)

            val hidden = (active.size - MAX_ROWS).coerceAtLeast(0)
            val status = when {
                offline && active.isNotEmpty() -> context.getString(R.string.widget_offline)
                hidden > 0 -> context.getString(R.string.widget_more, hidden)
                else -> null
            }
            if (status == null) {
                rv.setViewVisibility(R.id.widget_status_img, View.GONE)
            } else {
                rv.setViewVisibility(R.id.widget_status_img, View.VISIBLE)
                rv.setImageViewBitmap(
                    R.id.widget_status_img,
                    wt.draw(status, wt.muted, 11.5f, inkMuted, maxWidthPx = dp(context, 90f), shadowColor = shadowColor),
                )
            }

            if (active.isEmpty()) {
                rv.setViewVisibility(R.id.widget_active_container, View.GONE)
                rv.setViewVisibility(R.id.widget_empty_container, View.VISIBLE)
                val emptyTitle = context.getString(if (offline) R.string.widget_offline_title else R.string.widget_empty)
                val emptyHint = context.getString(if (offline) R.string.widget_offline_hint else R.string.widget_empty_hint)
                rv.setImageViewBitmap(
                    R.id.widget_empty_title_img,
                    wt.draw(emptyTitle, wt.body, 15.5f, inkPrimary, maxWidthPx = dp(context, 260f), shadowColor = shadowColor),
                )
                rv.setImageViewBitmap(
                    R.id.widget_empty_hint_img,
                    wt.draw(emptyHint, wt.muted, 12.5f, inkMuted, maxWidthPx = dp(context, 260f), shadowColor = shadowColor),
                )
                return rv
            }

            rv.setViewVisibility(R.id.widget_empty_container, View.GONE)
            rv.setViewVisibility(R.id.widget_active_container, View.VISIBLE)

            val rows = listOf(
                RowIds(R.id.widget_row_1, R.id.widget_row_1_ring, R.id.widget_row_1_name_img, R.id.widget_row_1_meta_img),
                RowIds(R.id.widget_row_2, R.id.widget_row_2_ring, R.id.widget_row_2_name_img, R.id.widget_row_2_meta_img),
                RowIds(R.id.widget_row_3, R.id.widget_row_3_ring, R.id.widget_row_3_name_img, R.id.widget_row_3_meta_img),
            )
            rows.forEachIndexed { i, row ->
                val job = active.getOrNull(i)
                if (job == null) {
                    rv.setViewVisibility(row.root, View.INVISIBLE)
                    return@forEachIndexed
                }
                rv.setViewVisibility(row.root, View.VISIBLE)

                val pctInt = job.pct.roundToInt().coerceIn(0, 100)
                val state = job.status.lowercase()
                val isPaused = state == "paused"

                rv.setImageViewBitmap(
                    row.ring,
                    wt.drawProgressRing(
                        pct = pctInt,
                        sizeDp = 22f,
                        strokeDp = 2.2f,
                        trackColor = ringTrack,
                        activeColor = ringActive,
                        fullRingWhenPaused = isPaused && pctInt <= 2,
                    ),
                )

                val metaText = if (state == "downloading") {
                    "$pctInt%"
                } else {
                    "$pctInt% · ${Formatters.stateBadgeLabel(state)}"
                }
                val metaBitmap = wt.draw(
                    text = metaText,
                    face = wt.muted,
                    sizeSp = 13f,
                    color = statusCoral,
                    maxWidthPx = dp(context, 115f),
                    truncate = TextUtils.TruncateAt.END,
                    shadowColor = shadowColor,
                )
                rv.setImageViewBitmap(row.metaImg, metaBitmap)

                val baseNameDp = if (state == "downloading") 242f else 220f
                val effectiveMaxPx = when {
                    minWidthDp in 1..220 -> (dp(context, minWidthDp.toFloat()) - dp(context, 86f) - metaBitmap.width)
                        .coerceAtLeast(dp(context, 110f))
                    minWidthDp >= 350 -> maxOf(
                        dp(context, baseNameDp),
                        dp(context, minWidthDp.toFloat()) - dp(context, 92f) - metaBitmap.width,
                    ).coerceAtMost(dp(context, 320f))
                    else -> dp(context, baseNameDp)
                }
                val label = if (redact) "Active download" else shortTitle(job.name.ifBlank { job.infoHash })
                rv.setImageViewBitmap(
                    row.nameImg,
                    wt.draw(
                        text = label,
                        face = wt.body,
                        sizeSp = 16.5f,
                        color = inkPrimary,
                        maxWidthPx = effectiveMaxPx,
                        truncate = TextUtils.TruncateAt.END,
                        shadowColor = shadowColor,
                    ),
                )
            }
            rv.setViewVisibility(R.id.widget_divider_1, if (active.size >= 2) View.VISIBLE else View.INVISIBLE)
            rv.setViewVisibility(R.id.widget_divider_2, if (active.size >= 3) View.VISIBLE else View.INVISIBLE)
            return rv
        }
    }
}
