package com.kyoko.app.ui.sheets

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectVerticalDragGestures
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.ui.layout.layout
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import kotlinx.coroutines.launch
import kotlin.math.abs
import kotlin.math.roundToInt

enum class SheetSnapDetent(val fraction: Float) {
    HALF(0.57f),
    LARGE(0.76f),
    FULL(0.95f),
}

/**
 * Smooth 3-mode draggable bottom sheet matching `ui_mobile_gestures_js.py`:
 * supports Half (~50%), Large (~76%), Full (~95%), velocity snap + swipe down dismiss.
 */
@Composable
fun KyokoSnapBottomSheet(
    visible: Boolean,
    initialDetent: SheetSnapDetent = SheetSnapDetent.LARGE,
    minDetent: SheetSnapDetent = SheetSnapDetent.HALF,
    maxDetent: SheetSnapDetent = SheetSnapDetent.FULL,
    targetHeightPx: Float? = null,
    onDismiss: () -> Unit,
    onDetentChange: ((SheetSnapDetent) -> Unit)? = null,
    content: @Composable ColumnScope.(detent: SheetSnapDetent, setDetent: (SheetSnapDetent) -> Unit) -> Unit,
) {
    val palette = KyokoTheme.palette
    val scope = rememberCoroutineScope()

    AnimatedVisibility(
        visible = visible,
        enter = fadeIn(KyokoMotion.fastFadeTween()),
        exit = fadeOut(KyokoMotion.fastFadeTween()),
    ) {
        BoxWithConstraints(modifier = Modifier.fillMaxSize()) {
            val density = LocalDensity.current
            val screenHeightPx = with(density) { maxHeight.toPx() }.coerceAtLeast(1f)
            val topTargetFor: (SheetSnapDetent) -> Float = { d ->
                (screenHeightPx * (1f - d.fraction)).coerceAtLeast(0f)
            }
            val dynamicTopFor: (Float) -> Float = { hPx ->
                val minPx = screenHeightPx * 0.20f
                val maxPx = screenHeightPx * maxDetent.fraction
                val clampedH = hPx.coerceIn(minPx, maxPx)
                (screenHeightPx - clampedH).coerceAtLeast(topTargetFor(maxDetent))
            }

            val allowedDetents = remember(minDetent, maxDetent) {
                SheetSnapDetent.entries.filter { it.fraction in minDetent.fraction..maxDetent.fraction }
                    .ifEmpty { listOf(minDetent) }
            }
            fun clampDetent(d: SheetSnapDetent): SheetSnapDetent = when {
                d.fraction < minDetent.fraction -> minDetent
                d.fraction > maxDetent.fraction -> maxDetent
                else -> d
            }

            val clampedInitial = clampDetent(initialDetent)
            val sheetTopPx = remember { Animatable(screenHeightPx) }
            val currentDetent = remember { androidx.compose.runtime.mutableStateOf(clampedInitial) }
            val isDismissing = remember { androidx.compose.runtime.mutableStateOf(false) }
            val hasOpened = remember { androidx.compose.runtime.mutableStateOf(false) }

            LaunchedEffect(visible, screenHeightPx) {
                if (visible) {
                    isDismissing.value = false
                    val target = clampDetent(initialDetent)
                    currentDetent.value = target
                    val openTop = targetHeightPx?.let(dynamicTopFor) ?: topTargetFor(target)
                    sheetTopPx.snapTo(screenHeightPx)
                    hasOpened.value = true
                    sheetTopPx.animateTo(
                        targetValue = openTop,
                        animationSpec = KyokoMotion.sheetSnapSpring(),
                    )
                } else {
                    hasOpened.value = false
                }
            }

            LaunchedEffect(targetHeightPx, visible, screenHeightPx) {
                val hPx = targetHeightPx ?: return@LaunchedEffect
                if (visible && hasOpened.value && !isDismissing.value) {
                    val dest = dynamicTopFor(hPx)
                    if (abs(sheetTopPx.targetValue - dest) > 1f) {
                        sheetTopPx.animateTo(
                            targetValue = dest,
                            animationSpec = KyokoMotion.sheetSnapSpring(),
                        )
                    }
                }
            }

            fun snapTo(detent: SheetSnapDetent) {
                if (isDismissing.value) return
                val clamped = clampDetent(detent)
                currentDetent.value = clamped
                onDetentChange?.invoke(clamped)
                scope.launch {
                    sheetTopPx.animateTo(
                        targetValue = topTargetFor(clamped),
                        animationSpec = KyokoMotion.sheetSnapSpring(),
                    )
                }
            }

            fun dismissAnimated() {
                if (isDismissing.value) return
                isDismissing.value = true
                scope.launch {
                    try {
                        sheetTopPx.animateTo(
                            screenHeightPx,
                            animationSpec = tween(durationMillis = 160, easing = KyokoMotion.EaseSheetOut),
                        )
                        isDismissing.value = false
                        onDismiss()
                    } catch (ce: kotlinx.coroutines.CancellationException) {
                        isDismissing.value = false
                        throw ce
                    }
                }
            }

            // Scrim
            val scrimAlpha = ((screenHeightPx - sheetTopPx.value) / screenHeightPx).coerceIn(0f, 1f) * 0.56f
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(palette.scrim.copy(alpha = scrimAlpha))
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = { dismissAnimated() },
                    ),
            )

            // Sheet surface
            val topRadius = if (currentDetent.value == SheetSnapDetent.FULL) 20.dp else 28.dp
            val sheetShape = RoundedCornerShape(topStart = topRadius, topEnd = topRadius)

            Column(
                modifier = Modifier
                    .align(Alignment.TopCenter)
                    .widthIn(max = 640.dp)
                    .fillMaxWidth()
                    .offset { IntOffset(0, sheetTopPx.value.roundToInt()) }
                    // Size the sheet to what is on screen, so the end of its list is always reachable.
                    .layout { measurable, constraints ->
                        val full = constraints.maxHeight
                        val minVisible = if (targetHeightPx != null) {
                            (full * 0.18f).roundToInt()
                        } else {
                            (full * SheetSnapDetent.HALF.fraction).roundToInt()
                        }
                        val height = (full - sheetTopPx.value.roundToInt()).coerceIn(minVisible, full)
                        val placeable = measurable.measure(constraints.copy(minHeight = height, maxHeight = height))
                        layout(placeable.width, height) { placeable.place(0, 0) }
                    }
                    .statusBarsPadding()
                    .clip(sheetShape)
                    .background(palette.bgSheet)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = {},
                    )
                    .navigationBarsPadding(),
            ) {
                // Drag handle
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .pointerInput(screenHeightPx, minDetent, maxDetent, targetHeightPx) {
                            var velocity = 0f
                            detectVerticalDragGestures(
                                onDragStart = { velocity = 0f },
                                onVerticalDrag = { _, dragAmount ->
                                    velocity = dragAmount
                                    val minTopBound = targetHeightPx?.let(dynamicTopFor) ?: topTargetFor(maxDetent)
                                    val next = (sheetTopPx.value + dragAmount).coerceIn(
                                        minTopBound,
                                        screenHeightPx,
                                    )
                                    scope.launch { sheetTopPx.snapTo(next) }
                                },
                                onDragEnd = {
                                    val pos = sheetTopPx.value
                                    if (targetHeightPx != null) {
                                        val restTop = dynamicTopFor(targetHeightPx)
                                        when {
                                            velocity > 24f || pos > restTop + screenHeightPx * 0.14f -> dismissAnimated()
                                            else -> {
                                                currentDetent.value = clampDetent(initialDetent)
                                                scope.launch {
                                                    sheetTopPx.animateTo(
                                                        targetValue = restTop,
                                                        animationSpec = KyokoMotion.sheetSnapSpring(),
                                                    )
                                                }
                                            }
                                        }
                                    } else {
                                        val minTop = topTargetFor(minDetent)
                                        val largeTop = topTargetFor(SheetSnapDetent.LARGE)

                                        when {
                                            velocity > 24f || pos > minTop + screenHeightPx * 0.16f -> dismissAnimated()
                                            velocity < -20f -> {
                                                if (pos < largeTop && maxDetent == SheetSnapDetent.FULL) snapTo(SheetSnapDetent.FULL)
                                                else snapTo(clampDetent(SheetSnapDetent.LARGE))
                                            }
                                            else -> {
                                                val nearest = allowedDetents
                                                    .map { it to abs(pos - topTargetFor(it)) }
                                                    .minBy { it.second }.first
                                                snapTo(nearest)
                                            }
                                        }
                                    }
                                },
                            )
                        }
                        .padding(top = 10.dp, bottom = 8.dp),
                    contentAlignment = Alignment.Center,
                ) {
                    Box(
                        modifier = Modifier
                            .width(40.dp)
                            .height(4.dp)
                            .clip(KyokoShapes.Pill)
                            .background(palette.borderStrong),
                    )
                }

                content(currentDetent.value) { nextDetent -> snapTo(nextDetent) }
            }
        }
    }
}
