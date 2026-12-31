package com.kyoko.app.ui.navigation

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.TextFieldLineLimits
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.foundation.text.input.setTextAndPlaceCursorAtEnd
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.snapshotFlow
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.BuildConfig
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.icons.KyokoLogoMark

enum class KyokoTab(val title: String) {
    Workstation("Workstation"),
    Upload("Upload"),
    Library("Library"),
    Settings("Settings"),
}

@Composable
fun HeaderCircleButton(
    icon: KyokoIconName,
    contentDescription: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    active: Boolean = false,
) {
    val palette = KyokoTheme.palette
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed) 0.92f else 1f,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "hcScale",
    )
    Box(
        modifier = modifier
            .size(44.dp)
            .scale(scale)
            .clip(KyokoShapes.Pill)
            .background(if (active) palette.accentTint else palette.circleButton)
            .clickable(
                interactionSource = interaction,
                indication = null,
                onClick = onClick,
            ),
        contentAlignment = Alignment.Center,
    ) {
        KyokoIcon(
            icon = icon,
            size = 18.dp,
            tint = if (active) palette.accent else palette.inkPrimary,
            contentDescription = contentDescription,
        )
    }
}

@Composable
fun HeaderSegmentedPair(
    startIcon: KyokoIconName,
    startContentDescription: String,
    onStartClick: () -> Unit,
    endIcon: KyokoIconName,
    endContentDescription: String,
    onEndClick: () -> Unit,
    menuOpen: Boolean = false,
    startEnabled: Boolean = true,
    endEnabled: Boolean = true,
    endMenuContent: (@Composable () -> Unit)? = null,
) {
    val palette = KyokoTheme.palette
    val innerCorner by animateDpAsState(
        targetValue = if (menuOpen) 18.dp else 13.dp,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "pairCorner",
    )
    val startShape = RoundedCornerShape(topStart = 22.dp, bottomStart = 22.dp, topEnd = innerCorner, bottomEnd = innerCorner)
    val endShape = RoundedCornerShape(topStart = innerCorner, bottomStart = innerCorner, topEnd = 22.dp, bottomEnd = 22.dp)

    Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) {
        Box(
            modifier = Modifier
                .size(width = 44.dp, height = 44.dp)
                .alpha(if (startEnabled) 1f else 0.38f)
                .clip(startShape)
                .background(palette.circleButton)
                .clickable(enabled = startEnabled, onClick = onStartClick),
            contentAlignment = Alignment.Center,
        ) {
            KyokoIcon(startIcon, size = 18.dp, tint = palette.inkPrimary, contentDescription = startContentDescription)
        }
        Box {
            Box(
                modifier = Modifier
                    .size(width = 44.dp, height = 44.dp)
                    .alpha(if (endEnabled) 1f else 0.38f)
                    .clip(endShape)
                    .background(if (menuOpen) palette.controlPressed else palette.circleButton)
                    .clickable(enabled = endEnabled, onClick = onEndClick),
                contentAlignment = Alignment.Center,
            ) {
                KyokoIcon(endIcon, size = 18.dp, tint = palette.inkPrimary, contentDescription = endContentDescription)
            }
            endMenuContent?.invoke()
        }
    }
}

data class HeaderSegmentedAction(
    val icon: KyokoIconName,
    val contentDescription: String,
    val enabled: Boolean = true,
    val tintDanger: Boolean = false,
    val onClick: () -> Unit,
)

@Composable
fun HeaderSegmentedGroup(
    actions: List<HeaderSegmentedAction>,
) {
    val palette = KyokoTheme.palette
    if (actions.isEmpty()) return
    Row(horizontalArrangement = Arrangement.spacedBy(3.dp)) {
        actions.forEachIndexed { idx, act ->
            val isFirst = idx == 0
            val isLast = idx == actions.lastIndex
            val shape = RoundedCornerShape(
                topStart = if (isFirst) 22.dp else 10.dp,
                bottomStart = if (isFirst) 22.dp else 10.dp,
                topEnd = if (isLast) 22.dp else 10.dp,
                bottomEnd = if (isLast) 22.dp else 10.dp,
            )
            Box(
                modifier = Modifier
                    .size(44.dp)
                    .alpha(if (act.enabled) 1f else 0.38f)
                    .clip(shape)
                    .background(palette.circleButton)
                    .clickable(enabled = act.enabled, onClick = act.onClick),
                contentAlignment = Alignment.Center,
            ) {
                KyokoIcon(
                    icon = act.icon,
                    size = 18.dp,
                    tint = if (act.tintDanger) palette.statusDanger else palette.inkPrimary,
                    contentDescription = act.contentDescription,
                )
            }
        }
    }
}

@Composable
fun ClaudeSearchTopBar(
    query: String,
    onQueryChange: (String) -> Unit,
    placeholder: String,
    onBack: () -> Unit,
    onSubmit: () -> Unit = {},
    trailingPillContent: (@Composable () -> Unit)? = null,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(KyokoShapes.HeaderHeight)
            .padding(horizontal = 16.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        HeaderCircleButton(
            icon = KyokoIconName.ArrowLeft,
            contentDescription = "Back",
            onClick = onBack,
        )

        Row(
            modifier = Modifier
                .weight(1f)
                .height(44.dp)
                .clip(KyokoShapes.Pill)
                .background(palette.circleButton)
                .padding(horizontal = 14.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            KyokoIcon(KyokoIconName.Search, size = 17.dp, tint = palette.inkMuted)
            val textState = rememberTextFieldState(initialText = query)
            val currentQuery by rememberUpdatedState(query)
            val currentOnQueryChange by rememberUpdatedState(onQueryChange)
            LaunchedEffect(query) {
                if (textState.text.toString() != query) {
                    textState.setTextAndPlaceCursorAtEnd(query)
                }
            }
            LaunchedEffect(textState) {
                snapshotFlow { textState.text.toString() }.collect { updated ->
                    if (updated != currentQuery) {
                        currentOnQueryChange(updated)
                    }
                }
            }
            Box(modifier = Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                if (query.isEmpty()) {
                    Text(
                        text = placeholder,
                        style = typo.body,
                        color = palette.inkMuted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
                BasicTextField(
                    state = textState,
                    textStyle = typo.body.copy(color = palette.inkPrimary),
                    lineLimits = TextFieldLineLimits.SingleLine,
                    cursorBrush = SolidColor(palette.brandPebble),
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    onKeyboardAction = { onSubmit() },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
            AnimatedVisibility(
                visible = query.isNotEmpty(),
                enter = fadeIn(tween(150, easing = FastOutSlowInEasing)) + scaleIn(initialScale = 0.78f, animationSpec = tween(160, easing = FastOutSlowInEasing)),
                exit = fadeOut(tween(120, easing = FastOutSlowInEasing)) + scaleOut(targetScale = 0.78f, animationSpec = tween(130, easing = FastOutSlowInEasing)),
            ) {
                Box(
                    modifier = Modifier
                        .size(24.dp)
                        .clip(KyokoShapes.Pill)
                        .clickable(
                            interactionSource = remember { MutableInteractionSource() },
                            indication = null,
                        ) { onQueryChange("") },
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(KyokoIconName.X, size = 14.dp, tint = palette.inkMuted)
                }
            }
            trailingPillContent?.invoke()
        }
    }
}

@Composable
fun KyokoTopBar(
    compactTitle: String,
    heroProgress: Float,
    showBack: Boolean,
    onBack: () -> Unit,
    selectionCount: Int,
    onClearSelection: () -> Unit,
    hideCompactTitle: Boolean = false,
    alwaysShowTitle: Boolean = false,
    leadingBadgeAction: (() -> Unit)? = null,
    selectionActions: @Composable RowScope.() -> Unit,
    trailingActions: @Composable RowScope.() -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val titleAlpha by animateFloatAsState(
        targetValue = when {
            hideCompactTitle -> 0f
            showBack || alwaysShowTitle -> 1f
            heroProgress >= 0.72f -> 1f
            else -> 0f
        },
        animationSpec = KyokoMotion.fastFadeTween(),
        label = "compactTitleAlpha",
    )

    AnimatedContent(
        targetState = selectionCount > 0,
        transitionSpec = {
            (fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically { -it / 4 }) togetherWith
                (fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically { -it / 4 })
        },
        label = "topBarMode",
    ) { inSelection ->
        if (inSelection) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(KyokoShapes.HeaderHeight)
                    .padding(horizontal = 16.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                HeaderCircleButton(
                    icon = KyokoIconName.X,
                    contentDescription = "Exit selection",
                    onClick = onClearSelection,
                )
                Text(
                    text = "$selectionCount selected",
                    style = typo.sectionTitle,
                    color = palette.inkPrimary,
                    modifier = Modifier.weight(1f),
                )
                Row(
                    horizontalArrangement = Arrangement.spacedBy(6.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    content = selectionActions,
                )
            }
        } else {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .height(KyokoShapes.HeaderHeight)
                    .padding(horizontal = 16.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                if (showBack) {
                    HeaderCircleButton(
                        icon = KyokoIconName.ArrowLeft,
                        contentDescription = "Back",
                        onClick = onBack,
                    )
                } else {
                    Box(
                        modifier = Modifier
                            .size(40.dp)
                            .clip(KyokoShapes.Pill)
                            .clickable(enabled = leadingBadgeAction != null) { leadingBadgeAction?.invoke() },
                        contentAlignment = Alignment.Center,
                    ) {
                        KyokoLogoMark(size = 28.dp)
                    }
                }

                Box(modifier = Modifier.weight(1f), contentAlignment = Alignment.CenterStart) {
                    if (!hideCompactTitle) {
                        Text(
                            text = compactTitle,
                            style = typo.pageTitle,
                            color = palette.inkPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                            modifier = Modifier.alpha(titleAlpha),
                        )
                    }
                }

                Row(
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    content = trailingActions,
                )
            }
        }
    }
}

@Composable
fun WorkstationTopActions(
    menuOpen: Boolean,
    onToggleMenu: (Boolean) -> Unit,
    onOpenSearch: () -> Unit,
    onOpenAdd: () -> Unit,
    onPauseAll: () -> Unit,
    onResumeAll: () -> Unit,
    onClearFinished: () -> Unit,
    onSelectMultiple: () -> Unit,
    onPollRss: () -> Unit,
    onOpenEngineStats: () -> Unit,
    hasJobs: Boolean = true,
    hasActive: Boolean = false,
    hasPaused: Boolean = false,
    hasDone: Boolean = false,
    hasRss: Boolean = false,
) {
    Row(
        horizontalArrangement = Arrangement.spacedBy(8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        HeaderCircleButton(
            icon = KyokoIconName.Plus,
            contentDescription = "Add transfer",
            onClick = onOpenAdd,
        )
        HeaderSegmentedPair(
            // Built-in torrent search is a common reason for Play rejection, so that build offers Add instead.
            startIcon = if (BuildConfig.PLAY_BUILD) KyokoIconName.Plus else KyokoIconName.Search,
            startContentDescription = if (BuildConfig.PLAY_BUILD) "Add transfer" else "Search torrents",
            onStartClick = if (BuildConfig.PLAY_BUILD) onOpenAdd else onOpenSearch,
            endIcon = KyokoIconName.MoreVertical,
            endContentDescription = "More actions",
            onEndClick = { onToggleMenu(!menuOpen) },
            menuOpen = menuOpen,
            endMenuContent = {
                KyokoPopoverMenu(
                    expanded = menuOpen,
                    onDismissRequest = { onToggleMenu(false) },
                    items = listOf(
                        KyokoMenuItem("select", "Select", KyokoIconName.ListChecks, enabled = hasJobs, onClick = onSelectMultiple),
                        KyokoMenuItem("pause_all", "Pause all", KyokoIconName.Pause, enabled = hasActive, dividerBefore = true, onClick = onPauseAll),
                        KyokoMenuItem("resume_all", "Resume all", KyokoIconName.Play, enabled = hasPaused, onClick = onResumeAll),
                        KyokoMenuItem("clear_done", "Clear finished", KyokoIconName.Eraser, enabled = hasDone, onClick = onClearFinished),
                        KyokoMenuItem("rss", "Refresh RSS", KyokoIconName.Rss, enabled = hasRss, dividerBefore = true, onClick = onPollRss),
                        KyokoMenuItem("engine", "Network status", KyokoIconName.Network, onClick = onOpenEngineStats),
                    ),
                )
            },
        )
    }
}
