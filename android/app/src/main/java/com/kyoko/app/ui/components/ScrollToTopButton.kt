package com.kyoko.app.ui.components

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.HapticsHelper

/**
 * Floating circular back-to-top button shown smoothly once a user scrolls 100+ items down
 * an infinite-scroll Library or Published list.
 */
@Composable
fun ScrollToTopButton(
    visible: Boolean,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    AnimatedVisibility(
        visible = visible,
        modifier = modifier,
        enter = fadeIn(tween(180, easing = FastOutSlowInEasing)) +
            scaleIn(
                initialScale = 0.78f,
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioMediumBouncy,
                    stiffness = Spring.StiffnessMediumLow,
                ),
            ) +
            slideInVertically(
                initialOffsetY = { it / 2 },
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMedium,
                ),
            ),
        exit = fadeOut(tween(140, easing = FastOutSlowInEasing)) +
            scaleOut(targetScale = 0.8f, animationSpec = tween(140, easing = FastOutSlowInEasing)) +
            slideOutVertically(
                targetOffsetY = { it / 2 },
                animationSpec = tween(150, easing = FastOutSlowInEasing),
            ),
    ) {
        val interaction = remember { MutableInteractionSource() }
        val hapticsAllowed = LocalKyokoHapticsEnabled.current
        val context = LocalContext.current
        val view = LocalView.current
        Box(
            modifier = Modifier
                .size(46.dp)
                .shadow(elevation = 8.dp, shape = CircleShape, clip = false)
                .clip(CircleShape)
                .background(palette.bgSurface2)
                .border(1.dp, palette.borderMedium, CircleShape)
                .semantics { contentDescription = "Back to top" }
                .clickable(
                    interactionSource = interaction,
                    indication = null,
                    role = Role.Button,
                    onClick = {
                        if (hapticsAllowed) HapticsHelper.performClick(context, view)
                        onClick()
                    },
                ),
            contentAlignment = Alignment.Center,
        ) {
            KyokoIcon(
                icon = KyokoIconName.ArrowUp,
                size = 20.dp,
                tint = palette.inkPrimary,
            )
        }
    }
}
