package com.kyoko.app.widget

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Typeface
import android.text.TextPaint
import android.text.TextUtils
import android.util.TypedValue
import com.kyoko.app.R
import kotlin.math.ceil

/**
 * Launchers can't be relied on to load an app's bundled fonts into RemoteViews, so widget text is
 * drawn here as white bitmaps and tinted by the layout, which keeps light and dark mode working.
 */
internal class WidgetText(private val context: Context, @Suppress("UNUSED_PARAMETER") fontKey: String = "editorial") {
    val heading: Typeface = font(R.font.fraunces_bold)
    val body: Typeface = font(R.font.dm_sans_medium)
    val muted: Typeface = font(R.font.dm_sans_regular)
    val mono: Typeface = font(R.font.dm_sans_medium)

    private fun font(id: Int): Typeface = context.resources.getFont(id)

    /** Draws one line of text, shortening the middle so that a file extension stays visible. */
    fun draw(text: String, face: Typeface, sizeSp: Float, maxWidthPx: Int = Int.MAX_VALUE): Bitmap {
        val metrics = context.resources.displayMetrics
        val paint = TextPaint(Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG).apply {
            typeface = face
            textSize = TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_SP, sizeSp, metrics)
            color = Color.WHITE
        }
        val line = TextUtils.ellipsize(text, paint, maxWidthPx.toFloat(), TextUtils.TruncateAt.MIDDLE).toString()
        val fm = paint.fontMetricsInt
        val width = ceil(paint.measureText(line).toDouble()).toInt().coerceAtLeast(1)
        val height = (fm.descent - fm.ascent).coerceAtLeast(1)
        val bitmap = Bitmap.createBitmap(width, height, Bitmap.Config.ARGB_8888)
        bitmap.density = metrics.densityDpi
        Canvas(bitmap).drawText(line, 0f, -fm.ascent.toFloat(), paint)
        return bitmap
    }
}
