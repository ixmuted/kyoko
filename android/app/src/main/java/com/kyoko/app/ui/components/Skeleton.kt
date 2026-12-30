package com.kyoko.app.ui.components

import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.State
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme

@Composable
fun rememberSkeletonAlpha(): Float {
    val transition = rememberInfiniteTransition(label = "skeletonPulse")
    val alpha by transition.animateFloat(
        initialValue = 0.40f,
        targetValue = 0.88f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 850, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "skeletonAlpha",
    )
    return alpha
}

@Composable
fun rememberSkeletonPulseState(): State<Float> {
    val transition = rememberInfiniteTransition(label = "skeletonPulseState")
    return transition.animateFloat(
        initialValue = 0.42f,
        targetValue = 0.88f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 850, easing = FastOutSlowInEasing),
            repeatMode = RepeatMode.Reverse,
        ),
        label = "skeletonAlphaState",
    )
}

@Composable
fun rememberShimmerSweepState(durationMillis: Int = 1250): State<Float> {
    val transition = rememberInfiniteTransition(label = "shimmerSweep")
    return transition.animateFloat(
        initialValue = -0.45f,
        targetValue = 1.45f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = durationMillis, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "shimmerSweepProgress",
    )
}

fun Modifier.skeletonShimmer(
    progress: State<Float>,
    baseColor: Color,
    highlightColor: Color,
    cornerRadius: Dp = 6.dp,
): Modifier = drawBehind {
    val cr = cornerRadius.toPx()
    val w = size.width
    val h = size.height
    if (w <= 0f || h <= 0f) return@drawBehind
    val band = (w * 0.65f).coerceAtLeast(h * 2f)
    val startX = progress.value * (w + band) - band
    val brush = Brush.linearGradient(
        colors = listOf(baseColor, highlightColor, baseColor),
        start = Offset(startX, 0f),
        end = Offset(startX + band, h * 0.6f),
    )
    drawRoundRect(
        brush = brush,
        cornerRadius = CornerRadius(cr, cr),
    )
}

fun Modifier.graphicsAlpha(alphaState: State<Float>): Modifier =
    graphicsLayer { alpha = alphaState.value }

@Composable
fun SearchSkeletonList(
    count: Int = 6,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val pulse = rememberSkeletonPulseState()
    Column(
        modifier = modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp, vertical = 8.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        repeat(count) { idx ->
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(RoundedCornerShape(14.dp))
                    .padding(horizontal = 8.dp, vertical = 10.dp)
                    .graphicsAlpha(pulse),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(7.dp)) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(if (idx % 2 == 0) 0.82f else 0.66f)
                            .height(14.dp)
                            .clip(RoundedCornerShape(6.dp))
                            .background(palette.bgSurface2),
                    )
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(0.36f)
                            .height(10.dp)
                            .clip(RoundedCornerShape(5.dp))
                            .background(palette.bgSurface2),
                    )
                }
                Column(horizontalAlignment = Alignment.End, verticalArrangement = Arrangement.spacedBy(6.dp)) {
                    Box(
                        modifier = Modifier
                            .width(48.dp)
                            .height(11.dp)
                            .clip(RoundedCornerShape(5.dp))
                            .background(palette.bgSurface2),
                    )
                    Box(
                        modifier = Modifier
                            .width(34.dp)
                            .height(10.dp)
                            .clip(RoundedCornerShape(5.dp))
                            .background(palette.bgSurface2),
                    )
                }
                Box(
                    modifier = Modifier
                        .size(32.dp)
                        .clip(CircleShape)
                        .background(palette.bgSurface2),
                )
            }
        }
    }
}

@Composable
fun StatusSkeletonRows(
    count: Int = 5,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val pulse = rememberSkeletonPulseState()
    M3ECardGroup(modifier = modifier) {
        repeat(count) { idx ->
            M3ESegmentedItem(index = idx, count = count, contentPadding = 11.dp) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .graphicsAlpha(pulse),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth(0.38f)
                            .height(11.dp)
                            .clip(RoundedCornerShape(5.dp))
                            .background(palette.bgSurface2),
                    )
                    Box(
                        modifier = Modifier
                            .width(64.dp)
                            .height(11.dp)
                            .clip(RoundedCornerShape(5.dp))
                            .background(palette.bgSurface2),
                    )
                }
            }
        }
    }
}

@Composable
fun SearchEmptyIllustration(modifier: Modifier = Modifier) {
    val palette = KyokoTheme.palette
    Canvas(modifier = modifier.size(width = 148.dp, height = 110.dp)) {
        val w = size.width
        val h = size.height
        val stroke = 2.6.dp.toPx()
        val ink = palette.inkSecondary
        val subtle = palette.borderStrong
        val surface = palette.bgSurface
        val accent = palette.brandPebble

        // Soft ambient glow behind monitor
        drawCircle(
            color = accent.copy(alpha = 0.08f),
            radius = h * 0.44f,
            center = Offset(w * 0.48f, h * 0.48f),
        )

        // Monitor body
        val monW = w * 0.64f
        val monH = h * 0.56f
        val monX = w * 0.14f
        val monY = h * 0.14f
        drawRoundRect(
            color = surface,
            topLeft = Offset(monX, monY),
            size = Size(monW, monH),
            cornerRadius = CornerRadius(12.dp.toPx(), 12.dp.toPx()),
        )
        drawRoundRect(
            color = ink.copy(alpha = 0.65f),
            topLeft = Offset(monX, monY),
            size = Size(monW, monH),
            cornerRadius = CornerRadius(12.dp.toPx(), 12.dp.toPx()),
            style = Stroke(width = stroke),
        )

        // Window dots
        val dotY = monY + 12.dp.toPx()
        drawCircle(accent, radius = 2.4.dp.toPx(), center = Offset(monX + 12.dp.toPx(), dotY))
        drawCircle(subtle, radius = 2.4.dp.toPx(), center = Offset(monX + 20.dp.toPx(), dotY))
        drawCircle(subtle, radius = 2.4.dp.toPx(), center = Offset(monX + 28.dp.toPx(), dotY))

        // Subtle search result lines inside monitor
        val lineX = monX + 12.dp.toPx()
        drawLine(subtle, Offset(lineX, monY + 26.dp.toPx()), Offset(monX + monW * 0.62f, monY + 26.dp.toPx()), strokeWidth = 3.dp.toPx(), cap = StrokeCap.Round)
        drawLine(subtle.copy(alpha = 0.65f), Offset(lineX, monY + 37.dp.toPx()), Offset(monX + monW * 0.46f, monY + 37.dp.toPx()), strokeWidth = 3.dp.toPx(), cap = StrokeCap.Round)
        drawLine(subtle.copy(alpha = 0.45f), Offset(lineX, monY + 48.dp.toPx()), Offset(monX + monW * 0.54f, monY + 48.dp.toPx()), strokeWidth = 3.dp.toPx(), cap = StrokeCap.Round)

        // Monitor stand + base
        drawLine(
            ink.copy(alpha = 0.65f),
            Offset(monX + monW / 2f, monY + monH),
            Offset(monX + monW / 2f, monY + monH + 14.dp.toPx()),
            strokeWidth = stroke,
            cap = StrokeCap.Round,
        )
        drawLine(
            ink.copy(alpha = 0.65f),
            Offset(monX + monW * 0.28f, monY + monH + 14.dp.toPx()),
            Offset(monX + monW * 0.72f, monY + monH + 14.dp.toPx()),
            strokeWidth = stroke,
            cap = StrokeCap.Round,
        )

        // Floating magnifying glass
        val lensCenter = Offset(monX + monW * 0.88f, monY + monH * 0.72f)
        val lensR = 17.dp.toPx()
        drawCircle(color = palette.bgSheet, radius = lensR, center = lensCenter)
        drawCircle(color = accent, radius = lensR, center = lensCenter, style = Stroke(width = 3.2.dp.toPx()))
        drawLine(
            color = accent,
            start = Offset(lensCenter.x + lensR * 0.72f, lensCenter.y + lensR * 0.72f),
            end = Offset(lensCenter.x + lensR * 1.38f, lensCenter.y + lensR * 1.38f),
            strokeWidth = 3.6.dp.toPx(),
            cap = StrokeCap.Round,
        )
    }
}

@Composable
fun SkeletonBlock(
    alpha: Float,
    height: Dp,
    modifier: Modifier = Modifier,
    width: Dp? = null,
    corner: Dp = 8.dp,
) {
    val palette = KyokoTheme.palette
    val sized = if (width != null) modifier.width(width).height(height) else modifier.fillMaxWidth().height(height)
    Box(
        modifier = sized
            .clip(RoundedCornerShape(corner))
            .background(palette.bgSurface2)
            .alpha(alpha),
    )
}
