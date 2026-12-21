package com.kyoko.app.theme

import androidx.compose.animation.core.CubicBezierEasing
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.ui.unit.IntOffset

/**
 * Shared compositor-grade springs & easing curves matching the CSS physics in
 * ui_css_mobile.py (sheet-in, spring dock pill, card press morph, slide transitions).
 */
object KyokoMotion {
    val EaseSheetIn = CubicBezierEasing(0.16f, 1.0f, 0.30f, 1.0f)
    val EaseSheetOut = CubicBezierEasing(0.40f, 0.0f, 1.0f, 1.0f)
    val EaseSpring = CubicBezierEasing(0.22f, 1.0f, 0.36f, 1.0f)

    fun <T> dockPillSpring() = spring<T>(
        dampingRatio = 0.78f,
        stiffness = 480f,
    )

    fun <T> pressMorphSpring() = spring<T>(
        dampingRatio = 0.72f,
        stiffness = Spring.StiffnessMedium,
    )

    fun <T> sheetSnapSpring() = spring<T>(
        dampingRatio = 0.84f,
        stiffness = 420f,
    )

    fun <T> pageEnterTween(durationMs: Int = 240) = tween<T>(
        durationMillis = durationMs,
        easing = EaseSheetIn,
    )

    fun <T> slideDrillTween(durationMs: Int = 250) = tween<T>(
        durationMillis = durationMs,
        easing = EaseSpring,
    )

    fun intOffsetSlideTween(durationMs: Int = 250) = tween<IntOffset>(
        durationMillis = durationMs,
        easing = EaseSpring,
    )

    fun fastFadeTween(durationMs: Int = 160) = tween<Float>(
        durationMillis = durationMs,
        easing = FastOutSlowInEasing,
    )
}
