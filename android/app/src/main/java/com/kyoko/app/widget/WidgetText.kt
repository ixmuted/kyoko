package com.kyoko.app.widget

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.text.TextPaint
import android.text.TextUtils
import android.util.TypedValue
import androidx.core.content.res.ResourcesCompat
import com.kyoko.app.R
import kotlin.math.ceil

/**
 * Launchers can't be relied on to load an app's bundled fonts into RemoteViews, and older Android
 * launchers don't reliably apply ImageView android:tint to bitmap RemoteViews. Drawing each line
 * and progress ring directly in its resolved color keeps typography, contrast, and rings identical
 * across all supported Android versions (API 26+).
 */
internal class WidgetText(private val context: Context, @Suppress("UNUSED_PARAMETER") fontKey: String = "geometric") {
    val heading: Typeface = font(R.font.plus_jakarta_bold, Typeface.SANS_SERIF)
    val body: Typeface = font(R.font.plus_jakarta_semibold, Typeface.SANS_SERIF)
    val muted: Typeface = font(R.font.dm_sans_medium, Typeface.SANS_SERIF)
    val mono: Typeface = font(R.font.dm_sans_medium, Typeface.SANS_SERIF)

    private fun font(id: Int, fallback: Typeface): Typeface =
        runCatching { ResourcesCompat.getFont(context, id) }.getOrNull() ?: fallback

    /** Draws one line of text with crisp geometric typeface and configurable ellipsis. */
    fun draw(
        text: String,
        face: Typeface,
        sizeSp: Float,
        color: Int,
        maxWidthPx: Int = MAX_BITMAP_WIDTH_PX,
        truncate: TextUtils.TruncateAt = TextUtils.TruncateAt.END,
    ): Bitmap {
        val metrics = context.resources.displayMetrics
        val paint = TextPaint(Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG).apply {
            typeface = face
            textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sizeSp, metrics)
            this.color = color
        }
        val limitPx = maxWidthPx.coerceIn(1, MAX_BITMAP_WIDTH_PX)
        val line = TextUtils.ellipsize(text, paint, limitPx.toFloat(), truncate).toString()
        val fm = paint.fontMetricsInt
        val width = ceil(paint.measureText(line).toDouble()).toInt().coerceIn(1, MAX_BITMAP_WIDTH_PX)
        val height = (fm.descent - fm.ascent).coerceAtLeast(1)
        val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        bitmap.density = metrics.densityDpi
        Canvas(bitmap).drawText(line, 0f, -fm.ascent.toFloat(), paint)
        return bitmap
    }

    /** Draws a crisp thin hollow circular progress ring suitable for RemoteViews on API 26+. */
    fun drawProgressRing(
        pct: Int,
        sizeDp: Float,
        strokeDp: Float,
        trackColor: Int,
        activeColor: Int,
        fullRingWhenPaused: Boolean = false,
    ): Bitmap {
        val metrics = context.resources.displayMetrics
        val sizePx = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, sizeDp, metrics).toInt().coerceAtLeast(16)
        val strokePx = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, strokeDp, metrics).coerceAtLeast(2f)
        val pad = strokePx / 2f + 1f
        val rect = RectF(pad, pad, sizePx - pad, sizePx - pad)

        val bitmap = Bitmap.createBitmap(sizePx, sizePx, Bitmap.Config.ARGB_8888)
        bitmap.density = metrics.densityDpi
        val canvas = Canvas(bitmap)

        val trackPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeWidth = strokePx
            color = trackColor
        }
        canvas.drawOval(rect, trackPaint)

        val activePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            style = Paint.Style.STROKE
            strokeWidth = strokePx
            strokeCap = Paint.Cap.ROUND
            color = activeColor
        }
        val sweep = if (fullRingWhenPaused) {
            360f
        } else {
            (pct.coerceIn(0, 100) / 100f) * 360f
        }
        if (sweep > 0.5f) {
            canvas.drawArc(rect, -90f, sweep, false, activePaint)
        }
        return bitmap
    }

    companion object {
        private const val MAX_BITMAP_WIDTH_PX = 1600
    }
}
