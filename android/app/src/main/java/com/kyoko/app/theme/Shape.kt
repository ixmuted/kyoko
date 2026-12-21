package com.kyoko.app.theme

import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.runtime.Immutable
import androidx.compose.ui.graphics.Shape
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp

/**
 * Material 3 Expressive segmented card geometry & press-morph helpers ported
 * directly from ui_css_mobile.py & ui_mobile_gestures_js.py.
 */
object KyokoShapes {
    val TopSheet = RoundedCornerShape(topStart = 28.dp, topEnd = 28.dp)
    val CardOuter: Dp = 20.dp
    val CardInner: Dp = 4.dp
    val CardPressed: Dp = 16.dp
    val CardGroupGap: Dp = 2.dp

    val Pill = RoundedCornerShape(999.dp)
    val Popover = RoundedCornerShape(22.dp)
    val ModalCard = RoundedCornerShape(24.dp)
    val CircleBtnSize: Dp = 46.dp
    val HeaderHeight: Dp = 58.dp
    val DockHeight: Dp = 62.dp

    fun segmentedItemShape(
        index: Int,
        count: Int,
        pressed: Boolean = false,
    ): Shape {
        if (pressed) {
            return RoundedCornerShape(CardPressed)
        }
        val outer = CardOuter
        val inner = CardInner
        return when {
            count <= 1 -> RoundedCornerShape(outer)
            index == 0 -> RoundedCornerShape(topStart = outer, topEnd = outer, bottomStart = inner, bottomEnd = inner)
            index == count - 1 -> RoundedCornerShape(topStart = inner, topEnd = inner, bottomStart = outer, bottomEnd = outer)
            else -> RoundedCornerShape(inner)
        }
    }

    fun segmentedHeaderButtonShape(
        isStart: Boolean,
        menuOpen: Boolean = false,
    ): Shape {
        val outer = 23.dp
        val inner = if (menuOpen) 14.dp else 14.dp
        val radiusOpen = 14.dp
        return if (menuOpen) {
            RoundedCornerShape(radiusOpen)
        } else if (isStart) {
            RoundedCornerShape(topStart = outer, bottomStart = outer, topEnd = inner, bottomEnd = inner)
        } else {
            RoundedCornerShape(topStart = inner, bottomStart = inner, topEnd = outer, bottomEnd = outer)
        }
    }
}
