package com.kyoko.app.ui.components

import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.util.ChartMath

@Composable
fun SparklineChart(
    dlPoints: List<Long>,
    ulPoints: List<Long>,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val dlColor = palette.accent
    val ulColor = palette.statusOk
    val gridColor = palette.borderHairline

    val dl = remember(dlPoints) { ChartMath.smooth(if (dlPoints.size >= 2) dlPoints else listOf(0L, 0L, 0L, 0L)) }
    val ul = remember(ulPoints) { ChartMath.smooth(ulPoints) }
    val dlSlopes = remember(dl) { ChartMath.monotoneSlopes(dl) }
    val ulSlopes = remember(ul) { ChartMath.monotoneSlopes(ul) }

    // Slides one sample to the left over each engine tick, so the line flows instead of jumping.
    val phase = remember { Animatable(1f) }
    LaunchedEffect(dlPoints, ulPoints) {
        phase.snapTo(0f)
        phase.animateTo(1f, tween(1000, easing = LinearEasing))
    }
    val peak = maxOf(dl.maxOrNull() ?: 0f, ul.maxOrNull() ?: 0f, 1024f)
    val scaleMax by animateFloatAsState(peak * 1.12f, tween(600), label = "chartScale")

    // The path objects are reused, which keeps older phones from collecting garbage every frame.
    val linePath = remember { Path() }
    val areaPath = remember { Path() }

    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(64.dp),
    ) {
        val w = size.width
        val h = size.height
        val padTop = 8f
        val usableH = (h - padTop - 6f).coerceAtLeast(8f)

        drawLine(
            color = gridColor,
            start = Offset(0f, padTop + usableH * 0.5f),
            end = Offset(w, padTop + usableH * 0.5f),
            strokeWidth = 1f,
        )

        fun drawSeries(values: FloatArray, slopes: FloatArray, color: Color, fillArea: Boolean) {
            if (values.size < 3) return
            // The newest sample waits just past the right edge and scrolls in.
            val step = w / (values.size - 2)
            val shift = (1f - phase.value) * step
            fun x(i: Int) = (i - 1) * step + shift
            fun y(v: Float) = padTop + usableH * (1f - (v / scaleMax).coerceIn(0f, 1f))

            linePath.rewind()
            linePath.moveTo(x(0), y(values[0]))
            for (i in 1 until values.size) {
                linePath.cubicTo(
                    x(i - 1) + step / 3f, y(values[i - 1] + slopes[i - 1] / 3f),
                    x(i) - step / 3f, y(values[i] - slopes[i] / 3f),
                    x(i), y(values[i]),
                )
            }
            if (fillArea) {
                areaPath.rewind()
                areaPath.addPath(linePath)
                areaPath.lineTo(x(values.size - 1), h)
                areaPath.lineTo(x(0), h)
                areaPath.close()
                drawPath(areaPath, Brush.verticalGradient(listOf(color.copy(alpha = 0.22f), color.copy(alpha = 0f))))
            }
            drawPath(linePath, color, style = Stroke(width = 2.2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round))
        }

        clipRect {
            drawSeries(ul, ulSlopes, ulColor, fillArea = false)
            drawSeries(dl, dlSlopes, dlColor, fillArea = true)
        }
    }
}
