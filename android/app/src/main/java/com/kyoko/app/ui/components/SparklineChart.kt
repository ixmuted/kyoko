package com.kyoko.app.ui.components

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.ChartMath

@Composable
fun SparklineChart(
    dlPoints: List<Long>,
    ulPoints: List<Long>,
    isOffline: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val dlColor = if (isOffline) palette.inkSubtle else palette.accent
    val ulColor = if (isOffline) palette.inkSubtle.copy(alpha = 0.6f) else palette.statusOk
    val gridColor = palette.borderHairline

    val dl = remember(dlPoints) { ChartMath.smooth(if (dlPoints.size >= 2) dlPoints else listOf(0L, 0L, 0L, 0L)) }
    val ul = remember(ulPoints) { ChartMath.smooth(ulPoints) }
    val dlSlopes = remember(dl) { ChartMath.monotoneSlopes(dl) }
    val ulSlopes = remember(ul) { ChartMath.monotoneSlopes(ul) }

    val peak = maxOf(dl.maxOrNull() ?: 0f, ul.maxOrNull() ?: 0f, 1024f)
    val scaleMax by animateFloatAsState(
        targetValue = peak * 1.12f,
        animationSpec = tween(durationMillis = 480, easing = FastOutSlowInEasing),
        label = "chartScale",
    )

    val linePath = remember { Path() }
    val areaPath = remember { Path() }

    Box(
        modifier = modifier
            .fillMaxWidth()
            .height(64.dp),
        contentAlignment = Alignment.Center,
    ) {
        Canvas(modifier = Modifier.fillMaxSize()) {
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
                if (values.size < 2) return
                val step = w / (values.size - 1).coerceAtLeast(1)
                fun x(i: Int) = i * step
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
                    drawPath(
                        areaPath,
                        Brush.verticalGradient(listOf(color.copy(alpha = 0.22f), color.copy(alpha = 0f))),
                    )
                }
                drawPath(
                    linePath,
                    color,
                    style = Stroke(width = 2.2.dp.toPx(), cap = StrokeCap.Round, join = StrokeJoin.Round),
                )
            }

            clipRect {
                drawSeries(ul, ulSlopes, ulColor, fillArea = false)
                drawSeries(dl, dlSlopes, dlColor, fillArea = true)
            }
        }

        AnimatedVisibility(
            visible = isOffline,
            enter = fadeIn(tween(220)),
            exit = fadeOut(tween(180)),
        ) {
            val pulseTransition = rememberInfiniteTransition(label = "offlinePulse")
            val iconAlpha by pulseTransition.animateFloat(
                initialValue = 0.55f,
                targetValue = 1f,
                animationSpec = infiniteRepeatable(
                    animation = tween(1100, easing = FastOutSlowInEasing),
                    repeatMode = RepeatMode.Reverse,
                ),
                label = "offlineIconAlpha",
            )
            Row(
                modifier = Modifier
                    .clip(KyokoShapes.Pill)
                    .background(palette.bgSurface2.copy(alpha = 0.92f))
                    .padding(horizontal = 12.dp, vertical = 5.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(7.dp),
            ) {
                KyokoIcon(
                    icon = KyokoIconName.WifiOff,
                    size = 15.dp,
                    tint = palette.statusWarn,
                    modifier = Modifier.alpha(iconAlpha),
                )
                Text(
                    text = "No internet connection",
                    style = typo.caption,
                    color = palette.inkSecondary,
                )
            }
        }
    }
}
