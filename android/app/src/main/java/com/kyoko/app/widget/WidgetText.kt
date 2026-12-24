package com.kyoko.app.widget

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Paint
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
 * directly in its resolved theme color keeps typography and light/dark contrast working across
 * all supported Android versions (API 26+).
 */
internal class WidgetText(private val context: Context, @Suppress("UNUSED_PARAMETER") fontKey: String = "editorial") {
    val heading: Typeface = font(R.font.fraunces_bold, Typeface.SERIF)
    val body: Typeface = font(R.font.dm_sans_medium, Typeface.SANS_SERIF)
    val muted: Typeface = font(R.font.dm_sans_regular, Typeface.SANS_SERIF)
    val mono: Typeface = font(R.font.dm_sans_medium, Typeface.SANS_SERIF)

    private fun font(id: Int, fallback: Typeface): Typeface =
        runCatching { ResourcesCompat.getFont(context, id) }.getOrNull() ?: fallback

    /** Draws one line of text, shortening the middle so that a file extension stays visible. */
    fun draw(
        text: String,
        face: Typeface,
        sizeSp: Float,
        color: Int,
        maxWidthPx: Int = MAX_BITMAP_WIDTH_PX,
    ): Bitmap {
        val metrics = context.resources.displayMetrics
        val paint = TextPaint(Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG).apply {
            typeface = face
            textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sizeSp, metrics)
            this.color = color
        }
        val limitPx = maxWidthPx.coerceIn(1, MAX_BITMAP_WIDTH_PX)
        val line = TextUtils.ellipsize(text, paint, limitPx.toFloat(), TextUtils.TruncateAt.MIDDLE).toString()
        val fm = paint.fontMetricsInt
        val width = ceil(paint.measureText(line).toDouble()).toInt().coerceIn(1, MAX_BITMAP_WIDTH_PX)
        val height = (fm.descent - fm.ascent).coerceAtLeast(1)
        val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        bitmap.density = metrics.densityDpi
        Canvas(bitmap).drawText(line, 0f, -fm.ascent.toFloat(), paint)
        return bitmap
    }

    companion object {
        private const val MAX_BITMAP_WIDTH_PX = 1600
    }
}
