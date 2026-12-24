package com.kyoko.app.ui.components

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme

/**
 * Circular loader over a single card while it is being deleted or copied.
 * [progress] null = idle, below zero = indeterminate, 0..1 = determinate.
 */
@Composable
fun BusyOverlay(
    progress: Float?,
    modifier: Modifier = Modifier,
    content: @Composable () -> Unit,
) {
    val palette = KyokoTheme.palette
    Box(modifier = modifier) {
        content()
        AnimatedVisibility(
            visible = progress != null,
            enter = fadeIn(tween(160)),
            exit = fadeOut(tween(200)),
            modifier = Modifier.matchParentSize(),
        ) {
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .clip(RoundedCornerShape(20.dp))
                    .background(palette.bgCanvas.copy(alpha = 0.72f))
                    // Swallow touches so a busy card cannot be opened or deleted twice.
                    .pointerInput(Unit) { awaitPointerEventScope { while (true) awaitPointerEvent().changes.forEach { it.consume() } } },
                contentAlignment = Alignment.Center,
            ) {
                val value = progress ?: -1f
                if (value < 0f) {
                    CircularProgressIndicator(
                        modifier = Modifier.size(28.dp),
                        color = palette.brandPebble,
                        strokeWidth = 2.6.dp,
                        strokeCap = StrokeCap.Round,
                    )
                } else {
                    val smooth by animateFloatAsState(value, tween(220), label = "busyProgress")
                    CircularProgressIndicator(
                        progress = { smooth },
                        modifier = Modifier.size(28.dp),
                        color = palette.brandPebble,
                        trackColor = palette.borderSubtle,
                        strokeWidth = 2.6.dp,
                        strokeCap = StrokeCap.Round,
                    )
                }
            }
        }
    }
}
