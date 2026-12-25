package com.kyoko.app.ui.navigation

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.ToastMessage
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun KyokoShell(
    selectedTab: KyokoTab,
    onSelectTab: (KyokoTab) -> Unit,
    activeCount: Int,
    compactTitle: String,
    heroProgress: Float,
    showBack: Boolean,
    onBack: () -> Unit,
    selectionCount: Int,
    onClearSelection: () -> Unit,
    selectionActions: @Composable RowScope.() -> Unit,
    trailingActions: @Composable RowScope.() -> Unit,
    toast: ToastMessage?,
    onDismissToast: () -> Unit,
    hideDock: Boolean = false,
    searchActive: Boolean = false,
    searchQuery: String = "",
    searchPlaceholder: String = "Search",
    onSearchQueryChange: (String) -> Unit = {},
    onCloseSearch: () -> Unit = {},
    leadingBadgeAction: (() -> Unit)? = null,
    renderToastInsideShell: Boolean = true,
    content: @Composable () -> Unit,
) {
    val palette = KyokoTheme.palette
    val imeVisible = WindowInsets.isImeVisible
    val showDock = !imeVisible && !hideDock && selectionCount == 0 && !showBack

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(palette.bgCanvas),
    ) {
        Column(
            modifier = Modifier
                .fillMaxSize()
                .statusBarsPadding(),
        ) {
            Box(
                modifier = Modifier.fillMaxWidth(),
                contentAlignment = Alignment.Center,
            ) {
                Box(modifier = Modifier.fillMaxWidth().widthIn(max = 1040.dp)) {
                    if (searchActive) {
                        ClaudeSearchTopBar(
                            query = searchQuery,
                            onQueryChange = onSearchQueryChange,
                            placeholder = searchPlaceholder,
                            onBack = onCloseSearch,
                        )
                    } else {
                        KyokoTopBar(
                            compactTitle = compactTitle,
                            heroProgress = heroProgress,
                            showBack = showBack,
                            onBack = onBack,
                            selectionCount = selectionCount,
                            onClearSelection = onClearSelection,
                            hideCompactTitle = selectedTab == KyokoTab.Workstation && !showBack,
                            alwaysShowTitle = selectedTab != KyokoTab.Workstation || showBack,
                            leadingBadgeAction = leadingBadgeAction,
                            selectionActions = selectionActions,
                            trailingActions = trailingActions,
                        )
                    }
                }
            }

            Box(
                modifier = Modifier
                    .fillMaxWidth()
                    .weight(1f)
                    .clip(KyokoShapes.TopSheet)
                    .background(palette.bgSheet),
                contentAlignment = Alignment.TopCenter,
            ) {
                Box(
                    modifier = Modifier
                        .fillMaxSize()
                        .widthIn(max = 1040.dp)
                        .navigationBarsPadding(),
                ) {
                    content()
                }

                KyokoBottomDock(
                    selectedTab = selectedTab,
                    onSelectTab = onSelectTab,
                    activeCount = activeCount,
                    visible = showDock,
                    modifier = Modifier.align(Alignment.BottomCenter),
                )
            }
        }

        val toastBottomPadding by animateDpAsState(
            targetValue = if (!showDock) 16.dp else 72.dp,
            animationSpec = tween(durationMillis = 260, easing = KyokoMotion.EaseSheetIn),
            label = "toastBottomPadding",
        )
        if (renderToastInsideShell) AnimatedVisibility(
            visible = toast != null,
            enter = fadeIn(KyokoMotion.fastFadeTween()) + slideInVertically { it / 2 },
            exit = fadeOut(KyokoMotion.fastFadeTween()) + slideOutVertically { it / 2 },
            modifier = Modifier
                .align(Alignment.BottomCenter)
                .navigationBarsPadding()
                .widthIn(max = 520.dp)
                .padding(
                    start = 18.dp,
                    end = 18.dp,
                    bottom = toastBottomPadding,
                ),
        ) {
            toast?.let { msg ->
                KyokoToastBanner(toast = msg, onDismiss = onDismissToast)
            }
        }
    }
}

@Composable
fun KyokoToastBanner(
    toast: ToastMessage,
    onDismiss: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Box(
        modifier = Modifier.fillMaxWidth(),
        contentAlignment = Alignment.Center,
    ) {
        Row(
            modifier = Modifier
                .clip(KyokoShapes.Pill)
                .background(if (toast.isError) palette.statusDangerSoft else palette.popoverBg)
                .clickable(onClick = onDismiss)
                .padding(horizontal = 18.dp, vertical = 11.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
        ) {
            KyokoIcon(
                icon = if (toast.isError) KyokoIconName.CircleX else KyokoIconName.CircleCheck,
                size = 15.dp,
                tint = if (toast.isError) palette.statusDanger else palette.statusOk,
            )
            Text(
                text = toast.text,
                style = typo.bodyMedium,
                color = if (toast.isError) palette.statusDanger else palette.inkPrimary,
                textAlign = androidx.compose.ui.text.style.TextAlign.Center,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}
