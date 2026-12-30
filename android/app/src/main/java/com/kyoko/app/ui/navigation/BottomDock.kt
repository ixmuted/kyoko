package com.kyoko.app.ui.navigation

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName

@Composable
fun KyokoBottomDock(
    selectedTab: KyokoTab,
    onSelectTab: (KyokoTab) -> Unit,
    activeCount: Int = 0,
    visible: Boolean,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val tabs = remember { KyokoTab.entries }

    AnimatedVisibility(
        visible = visible,
        enter = slideInVertically(
            animationSpec = tween(durationMillis = 280, easing = KyokoMotion.EaseSheetIn),
            initialOffsetY = { it },
        ) + fadeIn(
            animationSpec = tween(durationMillis = 220, easing = KyokoMotion.EaseSheetIn),
        ),
        exit = slideOutVertically(
            animationSpec = tween(durationMillis = 220, easing = KyokoMotion.EaseSheetOut),
            targetOffsetY = { it },
        ) + fadeOut(
            animationSpec = tween(durationMillis = 160, easing = KyokoMotion.EaseSheetOut),
        ),
        label = "kyokoBottomDock",
        modifier = modifier.fillMaxWidth(),
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .background(
                    Brush.verticalGradient(
                        0.0f to palette.bgSheet.copy(alpha = 0f),
                        0.28f to palette.bgSheet.copy(alpha = 0.78f),
                        0.55f to palette.bgSheet.copy(alpha = 0.96f),
                        1.0f to palette.bgSheet,
                    ),
                )
                .navigationBarsPadding()
                .padding(start = 24.dp, end = 24.dp, top = 24.dp, bottom = 8.dp),
            contentAlignment = Alignment.Center,
        ) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 520.dp)
                    .height(48.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                tabs.forEach { tab ->
                    val isSelected = tab == selectedTab
                    // Use same RGB with alpha=0 instead of Color.Transparent (black) to eliminate dark-gray flash in light mode.
                    val pillColor by animateColorAsState(
                        targetValue = if (isSelected) palette.circleButton else palette.circleButton.copy(alpha = 0f),
                        animationSpec = tween(durationMillis = 150),
                        label = "tabPill_${tab.name}",
                    )
                    val tint by animateColorAsState(
                        targetValue = if (isSelected) palette.inkPrimary else palette.inkMuted,
                        animationSpec = tween(durationMillis = 160),
                        label = "tabTint_${tab.name}",
                    )
                    val icon = when (tab) {
                        KyokoTab.Workstation -> if (isSelected) KyokoIconName.WorkstationFilled else KyokoIconName.Workstation
                        KyokoTab.Upload -> if (isSelected) KyokoIconName.UploadNavFilled else KyokoIconName.UploadNav
                        KyokoTab.Library -> if (isSelected) KyokoIconName.LibraryFilled else KyokoIconName.Library
                        KyokoTab.Settings -> if (isSelected) KyokoIconName.SettingsFilled else KyokoIconName.Settings
                    }
                    val interaction = remember { MutableInteractionSource() }

                    Box(
                        modifier = Modifier
                            .weight(1f)
                            .height(44.dp)
                            .semantics { contentDescription = tab.title }
                            .clickable(
                                interactionSource = interaction,
                                indication = null,
                                role = Role.Tab,
                                onClick = { onSelectTab(tab) },
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        Box(
                            modifier = Modifier
                                .width(60.dp)
                                .height(38.dp)
                                .drawBehind {
                                    if (pillColor.alpha > 0.001f) {
                                        val r = size.height / 2f
                                        drawRoundRect(
                                            color = pillColor,
                                            cornerRadius = CornerRadius(r, r),
                                        )
                                    }
                                },
                            contentAlignment = Alignment.Center,
                        ) {
                            KyokoIcon(
                                icon = icon,
                                size = 22.dp,
                                tint = tint,
                            )
                        }
                    }
                }
            }
        }
    }
}
