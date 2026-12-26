package com.kyoko.app.ui.navigation

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.isImeVisible
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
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

internal fun kyokoErrorCode(msg: String): String {
    val s = msg.lowercase()
    return when {
        // 5xxx Updater & Integrity
        "untrusted update url" in s -> "KY-5001"
        "missing sha-256" in s || "missing sha256" in s -> "KY-5002"
        ("checksum" in s || "sha-256" in s || "sha256" in s) && "fail" in s -> "KY-5003"
        "overlay" in s -> "KY-5004"
        "in-app updates are disabled" in s || "colab" in s -> "KY-5005"
        "battery" in s -> "KY-5006"
        // 1xxx SSRF, Proxy & Network
        "own port" in s -> "KY-1012"
        "cross-host redirect" in s -> "KY-1014"
        "too many redirects" in s || "redirect missing" in s || "invalid redirect" in s -> "KY-1015"
        "only http:// and https://" in s -> "KY-1016"
        "metadata" in s || "internal hostname" in s -> "KY-1013"
        "localhost hostname" in s || "loopback" in s -> "KY-1011"
        "ssrf" in s || "non-public" in s || ".local hostname" in s -> "KY-1010"
        "kill-switch" in s || "kill switch" in s -> "KY-1020"
        "socks" in s || "tor " in s -> "KY-1022"
        "proxy" in s -> "KY-1021"
        "returned http " in s -> "KY-1030"
        "daemon" in s -> "KY-1004"
        "no internet" in s || "offline" in s -> "KY-1001"
        "timed out" in s || "timeout" in s -> "KY-1002"
        "resolve" in s || "dns" in s || "unreachable" in s || "network" in s -> "KY-1003"
        // 2xxx Auth & Limits
        "too many failed" in s || "locked out" in s -> "KY-2002"
        "origin" in s || "csrf" in s -> "KY-2003"
        "handshake" in s || "pairing" in s -> "KY-2004"
        "extension token" in s || "master token" in s -> "KY-2005"
        "unauthor" in s || "invalid token" in s || "forbidden" in s -> "KY-2001"
        "daily search" in s -> "KY-2011"
        "search rate limit" in s -> "KY-2010"
        "active queue limit" in s -> "KY-2013"
        "too many torrent files" in s || "too many items in one batch" in s -> "KY-2014"
        "too large" in s || "exceeds" in s || "safety limit" in s || "64 mb" in s -> "KY-2015"
        "rate limit" in s || "too many requests" in s -> "KY-2012"
        // 3xxx Security Shield, Storage & Validation
        "decryption failed" in s || "passphrase" in s || "vault" in s -> "KY-3024"
        "zip-bomb" in s || "symlink" in s || "traversal" in s -> "KY-3023"
        "blocked opening" in s && "unsafe executable" in s -> "KY-3022"
        "strict protection blocked" in s -> "KY-3021"
        "malware" in s || "disguised" in s || "security shield" in s || "suspicious executable" in s -> "KY-3020"
        "outside allowed" in s || "must be inside" in s -> "KY-3014"
        "storage limit" in s -> "KY-3011"
        "daily data" in s -> "KY-3012"
        "not enough storage" in s || "low storage" in s || "disk" in s || "space" in s -> "KY-3010"
        "not found" in s || "moved or deleted" in s || "no existing files" in s -> "KY-3013"
        "rename" in s || "permission" in s || "cannot write" in s -> "KY-3015"
        "provide at least" in s || "enter a url" in s || "empty url" in s -> "KY-3001"
        "magnet" in s || "infohash" in s -> "KY-3002"
        "invalid torrent" in s || "corrupt" in s -> "KY-3003"
        "invalid value" in s || "invalid url" in s || "invalid theme" in s -> "KY-3004"
        // 4xxx Engine, Search, WebRTC & ZIP
        "too many paths selected for zip" in s || "too many items selected for zip" in s -> "KY-4007"
        "zip" in s -> "KY-4006"
        "webrtc" in s || "webtorrent" in s -> "KY-4008"
        "custom search" in s || "rss" in s -> "KY-4009"
        "no app can open" in s -> "KY-4010"
        "initializing" in s || "not ready" in s -> "KY-4001"
        "handle not found" in s || "job not found" in s -> "KY-4002"
        "pause" in s || "resume" in s || "recheck" in s || "force start" in s -> "KY-4003"
        "torrent creation" in s || "publish" in s -> "KY-4004"
        "tracker" in s || "reannounce" in s -> "KY-4005"
        else -> "KY-9000"
    }
}

@Composable
fun KyokoToastBanner(
    toast: ToastMessage,
    onDismiss: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var expanded by remember(toast.id) { mutableStateOf(false) }
    Box(
        modifier = Modifier
            .fillMaxWidth()
            .padding(horizontal = 16.dp),
        contentAlignment = Alignment.Center,
    ) {
        if (toast.isError) {
            val code = kyokoErrorCode(toast.text)
            val sepIdx = toast.text.indexOf(" — ")
            val headline = if (sepIdx > 0) toast.text.substring(0, sepIdx).trim() else toast.text.trim()
            val detail = if (sepIdx > 0) toast.text.substring(sepIdx + 3).trim() else ""
            val hasDetail = detail.isNotEmpty()
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 420.dp)
                    .animateContentSize(animationSpec = tween(durationMillis = 180))
                    .clip(RoundedCornerShape(18.dp))
                    .background(palette.popoverBg)
                    .border(1.dp, palette.statusDanger.copy(alpha = 0.28f), RoundedCornerShape(18.dp))
                    .clickable(enabled = hasDetail) { expanded = !expanded }
                    .padding(start = 12.dp, end = 6.dp, top = 8.dp, bottom = 8.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(9.dp),
                ) {
                    Row(
                        modifier = Modifier
                            .clip(KyokoShapes.Pill)
                            .background(palette.statusDangerSoft)
                            .border(0.5.dp, palette.statusDanger.copy(alpha = 0.28f), KyokoShapes.Pill)
                            .padding(horizontal = 8.dp, vertical = 3.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(5.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(6.dp)
                                .clip(CircleShape)
                                .background(palette.statusDanger),
                        )
                        Text(
                            text = code,
                            style = typo.monoCode.copy(fontWeight = FontWeight.SemiBold),
                            color = palette.statusDanger,
                            maxLines = 1,
                        )
                    }
                    Text(
                        text = headline,
                        style = typo.caption.copy(fontWeight = FontWeight.Medium),
                        color = palette.inkPrimary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f),
                    )
                    if (hasDetail) {
                        KyokoIcon(
                            icon = if (expanded) KyokoIconName.ChevronUp else KyokoIconName.ChevronDown,
                            size = 13.dp,
                            tint = palette.inkMuted,
                        )
                    }
                    Box(
                        modifier = Modifier
                            .size(28.dp)
                            .clip(CircleShape)
                            .clickable(onClick = onDismiss),
                        contentAlignment = Alignment.Center,
                    ) {
                        KyokoIcon(
                            icon = KyokoIconName.X,
                            size = 13.dp,
                            tint = palette.inkMuted,
                        )
                    }
                }
                if (expanded && hasDetail) {
                    Spacer(Modifier.height(6.dp))
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .padding(end = 6.dp)
                            .clip(RoundedCornerShape(10.dp))
                            .background(palette.bgSurface)
                            .padding(horizontal = 10.dp, vertical = 7.dp),
                    ) {
                        Text(
                            text = detail,
                            style = typo.monoCode,
                            color = palette.inkSecondary,
                            maxLines = 4,
                            overflow = TextOverflow.Ellipsis,
                        )
                    }
                }
            }
        } else {
            Row(
                modifier = Modifier
                    .clip(KyokoShapes.Pill)
                    .background(palette.popoverBg)
                    .clickable(onClick = onDismiss)
                    .padding(horizontal = 16.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp, Alignment.CenterHorizontally),
            ) {
                KyokoIcon(
                    icon = KyokoIconName.CircleCheck,
                    size = 15.dp,
                    tint = palette.statusOk,
                )
                Text(
                    text = toast.text,
                    style = typo.bodyMedium,
                    color = palette.inkPrimary,
                    textAlign = androidx.compose.ui.text.style.TextAlign.Start,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f, fill = false),
                )
            }
        }
    }
}
