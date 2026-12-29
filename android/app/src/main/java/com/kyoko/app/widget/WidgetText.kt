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

    /** Draws one line of text with crisp geometric typeface, optional wallpaper shadow, and ellipsis. */
    fun draw(
        text: String,
        face: Typeface,
        sizeSp: Float,
        color: Int,
        maxWidthPx: Int = MAX_BITMAP_WIDTH_PX,
        truncate: TextUtils.TruncateAt = TextUtils.TruncateAt.END,
        shadowColor: Int? = null,
    ): Bitmap {
        val metrics = context.resources.displayMetrics
        val shadowPad = if (shadowColor != null) {
            TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, 2f, metrics).toInt().coerceAtLeast(2)
        } else {
            0
        }
        val paint = TextPaint(Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG).apply {
            typeface = face
            textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sizeSp, metrics)
            this.color = color
            if (shadowColor != null) {
                val radius = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, 2.5f, metrics)
                val dy = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, 0.8f, metrics)
                setShadowLayer(radius, 0f, dy, shadowColor)
            }
        }
        val limitPx = (maxWidthPx - shadowPad * 2).coerceIn(1, MAX_BITMAP_WIDTH_PX)
        val line = TextUtils.ellipsize(text, paint, limitPx.toFloat(), truncate).toString()
        val fm = paint.fontMetricsInt
        val width = (ceil(paint.measureText(line).toDouble()).toInt() + shadowPad * 2)
            .coerceIn(1, MAX_BITMAP_WIDTH_PX)
        val height = ((fm.descent - fm.ascent) + shadowPad * 2).coerceAtLeast(1)
        val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        bitmap.density = metrics.densityDpi
        Canvas(bitmap).drawText(line, shadowPad.toFloat(), (shadowPad - fm.ascent).toFloat(), paint)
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
        val strokePx = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, strokeDp, metrics).toInt().coerceAtLeast(2).toFloat()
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
