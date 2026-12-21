package com.kyoko.app.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme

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

    Canvas(
        modifier = modifier
            .fillMaxWidth()
            .height(64.dp),
    ) {
        val w = size.width
        val h = size.height
        val padTop = 8f
        val padBottom = 6f
        val usableH = (h - padTop - padBottom).coerceAtLeast(8f)

        // Subtle midline grid
        drawLine(
            color = gridColor,
            start = Offset(0f, padTop + usableH * 0.5f),
            end = Offset(w, padTop + usableH * 0.5f),
            strokeWidth = 1f,
        )

        val points = if (dlPoints.size >= 2) dlPoints else listOf(0L, 0L, 0L, 0L)
        val ulPts = if (ulPoints.size >= 2) ulPoints else emptyList()
        val maxVal = maxOf(
            points.maxOrNull() ?: 0L,
            ulPts.maxOrNull() ?: 0L,
            1024L,
        ).toFloat()

        fun drawSeries(values: List<Long>, color: Color, fillArea: Boolean) {
            if (values.size < 2) return
            val stepX = w / (values.size - 1).coerceAtLeast(1)
            val strokePath = Path()
            val areaPath = Path()

            values.forEachIndexed { idx, v ->
                val x = idx * stepX
                val ratio = (v.toFloat() / maxVal).coerceIn(0f, 1f)
                val y = padTop + usableH * (1f - ratio)
                if (idx == 0) {
                    strokePath.moveTo(x, y)
                    areaPath.moveTo(x, h)
                    areaPath.lineTo(x, y)
                } else {
                    val prevX = (idx - 1) * stepX
                    val prevY = padTop + usableH * (1f - (values[idx - 1].toFloat() / maxVal).coerceIn(0f, 1f))
                    val midX = (prevX + x) * 0.5f
                    strokePath.cubicTo(midX, prevY, midX, y, x, y)
                    areaPath.cubicTo(midX, prevY, midX, y, x, y)
                }
            }
            if (fillArea) {
                areaPath.lineTo(w, h)
                areaPath.close()
                drawPath(
                    path = areaPath,
                    brush = Brush.verticalGradient(
                        colors = listOf(color.copy(alpha = 0.22f), color.copy(alpha = 0.0f)),
                    ),
                )
            }
            drawPath(
                path = strokePath,
                color = color,
                style = Stroke(width = 2.2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round),
            )
        }

        drawSeries(ulPts, ulColor, fillArea = false)
        drawSeries(points, dlColor, fillArea = true)
    }
}
