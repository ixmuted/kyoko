package com.kyoko.app.ui.navigation

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.BoxWithConstraints
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.HorizontalDivider
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import kotlin.math.roundToInt

@Composable
fun KyokoBottomDock(
    selectedTab: KyokoTab,
    onSelectTab: (KyokoTab) -> Unit,
    activeCount: Int,
    visible: Boolean,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val tabs = remember { KyokoTab.entries }

    AnimatedVisibility(
        visible = visible,
        enter = fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically { it / 2 },
        exit = fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically { it / 2 },
        modifier = modifier
            .fillMaxWidth()
            .background(palette.bgSheet)
            .navigationBarsPadding(),
    ) {
        Column(modifier = Modifier.fillMaxWidth()) {
            HorizontalDivider(color = palette.borderHairline)
            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 24.dp, vertical = 6.dp),
                contentAlignment = Alignment.Center,
            ) {
                BoxWithConstraints(
                    modifier = Modifier
                        .fillMaxWidth()
                        .widthIn(max = 520.dp)
                        .height(48.dp),
                ) {
                    val density = LocalDensity.current
                    val slotWidth = maxWidth / tabs.size
                    val slotWidthPx = with(density) { slotWidth.toPx() }
                    val activeIdx = tabs.indexOf(selectedTab).coerceAtLeast(0)
                    val pillWidth = 64.dp
                    val centerOffsetPx = with(density) { ((slotWidth - pillWidth) / 2f).toPx() }
                    val pillOffsetPx by animateFloatAsState(
                        targetValue = activeIdx * slotWidthPx + centerOffsetPx,
                        animationSpec = KyokoMotion.dockPillSpring(),
                        label = "dockPillX",
                    )

                    Box(
                        modifier = Modifier
                            .align(Alignment.CenterStart)
                            .offset { IntOffset(pillOffsetPx.roundToInt(), 0) }
                            .width(pillWidth)
                            .height(40.dp)
                            .clip(KyokoShapes.Pill)
                            .background(palette.circleButton),
                    )

                    Row(
                        modifier = Modifier.fillMaxSize(),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        tabs.forEach { tab ->
                            val isSelected = tab == selectedTab
                            val iconScale by animateFloatAsState(
                                targetValue = if (isSelected) 1.06f else 1.0f,
                                animationSpec = KyokoMotion.dockPillSpring(),
                                label = "tabScale_${tab.name}",
                            )
                            val tint by animateColorAsState(
                                targetValue = if (isSelected) palette.inkPrimary else palette.inkMuted,
                                animationSpec = KyokoMotion.pressMorphSpring(),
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
                                    .clip(KyokoShapes.Pill)
                                    .semantics { contentDescription = tab.title }
                                    .clickable(
                                        interactionSource = interaction,
                                        indication = null,
                                        role = Role.Tab,
                                        onClick = { onSelectTab(tab) },
                                    ),
                                contentAlignment = Alignment.Center,
                            ) {
                                Box {
                                    KyokoIcon(
                                        icon = icon,
                                        size = 21.dp,
                                        tint = tint,
                                        modifier = Modifier.scale(iconScale),
                                    )
                                    if (tab == KyokoTab.Workstation && activeCount > 0) {
                                        Box(
                                            modifier = Modifier
                                                .align(Alignment.TopEnd)
                                                .offset(x = 4.dp, y = (-2).dp)
                                                .size(6.dp)
                                                .clip(CircleShape)
                                                .background(palette.brandPebble),
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }
}
