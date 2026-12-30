package com.kyoko.app.ui.screens.settings

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.ContentTransform
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.key
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import com.kyoko.app.BuildConfig
import com.kyoko.app.engine.ActionOutcome
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.engine.TextOutcome
import com.kyoko.app.theme.KyokoFontPreset
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.util.FuzzySearch
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.icons.KyokoLogoMark

enum class SettingsSubPage(val title: String) {
    ROOT("Settings"),
    APPEARANCE("Appearance"),
    STORAGE("Downloads & Queue"),
    NETWORK("Network & Power"),
    NOTIFICATIONS("Notifications"),
    SECURITY("Security & Backups"),
    INFO("About"),
}

@Composable
fun SettingsScreen(
    settings: AppSettingsUi,
    currentPage: SettingsSubPage,
    onNavigate: (SettingsSubPage) -> Unit,
    listState: LazyListState,
    heroProgress: Float,
    advancedMode: Boolean,
    showSearch: Boolean = false,
    hasAllFilesAccess: Boolean,
    storageUsed: Long = 0L,
    vmFree: Long = 0L,
    notificationsGranted: Boolean,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
    onPickDownloadFolder: () -> Unit,
    onRequestAllFilesAccess: () -> Unit,
    onRequestNotificationPerm: () -> Unit,
    onPollRssNow: () -> Unit,
    onExportE2ee: suspend (String) -> TextOutcome,
    onImportE2ee: suspend (String, String) -> ActionOutcome,
    onExportPlainJson: suspend () -> String,
    onLoadLogs: suspend () -> List<String>,
    onResetSettings: () -> Unit,
    onClearDownloadedFiles: () -> Unit,
    onDeleteAllData: () -> Unit,
    onPanicWipe: () -> Unit,
    onOpenUpdates: () -> Unit,
    onVerifyThreatApiKey: suspend (String, String) -> ActionOutcome = { _, _ -> ActionOutcome(ok = false, error = "Verification unavailable.") },
    onNotifyToast: (String, Boolean) -> Unit,
    onToggleAdvancedMode: (Boolean) -> Unit = {},
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var searchQuery by remember { mutableStateOf("") }
    var showHelp by remember { mutableStateOf(false) }
    if (showHelp) HelpDialog(onDismiss = { showHelp = false })
    var showAdvancedConfirm by remember { mutableStateOf(false) }
    if (showAdvancedConfirm) {
        KyokoConfirmDialog(
            title = "Enable Advanced Options?",
            body = "Unlocks extra queue limits, proxy and port controls, and torrent creation options (piece size, custom trackers, and private tracker mode).",
            confirmLabel = "Enable",
            onDismiss = { showAdvancedConfirm = false },
            onConfirm = {
                showAdvancedConfirm = false
                onToggleAdvancedMode(true)
            },
        )
    }

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(palette.bgSheet),
    ) {
        AnimatedContent(
            targetState = currentPage,
            transitionSpec = {
                val goingForward = initialState == SettingsSubPage.ROOT && targetState != SettingsSubPage.ROOT
                val goingBack = initialState != SettingsSubPage.ROOT && targetState == SettingsSubPage.ROOT
                when {
                    goingForward -> ContentTransform(
                        targetContentEnter = slideInHorizontally(
                            animationSpec = tween(durationMillis = 280, easing = KyokoMotion.EaseSheetIn),
                            initialOffsetX = { it / 6 },
                        ) + fadeIn(
                            animationSpec = tween(durationMillis = 220, easing = KyokoMotion.EaseSheetIn),
                        ),
                        initialContentExit = slideOutHorizontally(
                            animationSpec = tween(durationMillis = 220, easing = KyokoMotion.EaseSheetOut),
                            targetOffsetX = { -it / 10 },
                        ) + fadeOut(
                            animationSpec = tween(durationMillis = 150, easing = KyokoMotion.EaseSheetOut),
                        ),
                        sizeTransform = null,
                    )
                    goingBack -> ContentTransform(
                        targetContentEnter = slideInHorizontally(
                            animationSpec = tween(durationMillis = 280, easing = KyokoMotion.EaseSheetIn),
                            initialOffsetX = { -it / 10 },
                        ) + fadeIn(
                            animationSpec = tween(durationMillis = 220, easing = KyokoMotion.EaseSheetIn),
                        ),
                        initialContentExit = slideOutHorizontally(
                            animationSpec = tween(durationMillis = 220, easing = KyokoMotion.EaseSheetOut),
                            targetOffsetX = { it / 6 },
                        ) + fadeOut(
                            animationSpec = tween(durationMillis = 150, easing = KyokoMotion.EaseSheetOut),
                        ),
                        sizeTransform = null,
                    )
                    else -> ContentTransform(
                        targetContentEnter = fadeIn(KyokoMotion.pageEnterTween()),
                        initialContentExit = fadeOut(KyokoMotion.fastFadeTween()),
                        sizeTransform = null,
                    )
                }
            },
            label = "settingsSubPage",
            modifier = Modifier.fillMaxSize(),
        ) { page ->
        if (page == SettingsSubPage.ROOT) {
            LazyColumn(
                state = listState,
                modifier = Modifier
                    .fillMaxSize()
                    .background(palette.bgSheet),
                contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 92.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {

                // Clean unboxed brand card
                item(key = "app_identity") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(22.dp))
                            .background(palette.bgSurface)
                            .clickable(onClick = onOpenUpdates)
                            .padding(horizontal = 18.dp, vertical = 16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) {
                        KyokoLogoMark(size = 36.dp)
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("Kyoko", style = typo.cardTitle, color = palette.inkPrimary)
                            Text(
                                "Version ${BuildConfig.VERSION_NAME}",
                                style = typo.caption,
                                color = palette.inkMuted,
                            )
                        }
                        KyokoIcon(KyokoIconName.ChevronRight, size = 16.dp, tint = palette.inkSubtle)
                    }
                }

                val q = searchQuery.trim().lowercase()
                val feedSuffix = if (settings.rssFeeds.isNotEmpty()) " • ${settings.rssFeeds.size} RSS" else ""
                val themeLabel = when (settings.theme.lowercase()) {
                    "light" -> "Light"
                    "dark" -> "Dark"
                    else -> "Auto"
                }
                val menuSections = listOf(
                    MenuEntry(
                        sub = SettingsSubPage.APPEARANCE,
                        title = "Appearance",
                        subtitle = "$themeLabel • ${KyokoFontPreset.fromKey(settings.uiFont).label}",
                        icon = KyokoIconName.Palette,
                        keywords = "theme dark light auto system font typography density clock",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.STORAGE,
                        title = "Downloads & Queue",
                        subtitle = "Folder, queue limits, RSS$feedSuffix",
                        icon = KyokoIconName.FolderOpen,
                        keywords = "storage folder sdcard all files sequential parallel seed ratio zip categories rss",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.NETWORK,
                        title = "Network & Power",
                        subtitle = "Speed limits, DHT, battery saver",
                        icon = KyokoIconName.Network,
                        keywords = "network background battery metered dht upnp natpmp port proxy speed limit schedule",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.NOTIFICATIONS,
                        title = "Notifications",
                        subtitle = if (settings.notifyOnComplete || settings.notifyOnError) "Alerts enabled" else "Muted",
                        icon = KyokoIconName.Bell,
                        keywords = "notifications alerts badge sound complete error",
                    ),
                ).filter { q.isEmpty() || FuzzySearch.matches(q, it.title, it.subtitle, it.keywords) }

                val showAdvToggle = q.isEmpty() || FuzzySearch.matches(q, "Advanced options", "queue proxy port torrent controls")
                if (menuSections.isNotEmpty() || showAdvToggle) {
                    item(key = "sec_primary") {
                        M3ESectionLabel("General")
                        M3ECardGroup {
                            val totalCount = menuSections.size + if (showAdvToggle) 1 else 0
                            menuSections.forEachIndexed { idx, item ->
                                M3EActionTile(
                                    title = item.title,
                                    subtitle = item.subtitle,
                                    icon = item.icon,
                                    index = idx,
                                    count = totalCount,
                                    onClick = { onNavigate(item.sub) },
                                )
                            }
                            if (showAdvToggle) {
                                com.kyoko.app.ui.components.M3EToggleRow(
                                    title = "Advanced options",
                                    subtitle = "Extra queue, proxy, port, and torrent controls",
                                    checked = advancedMode,
                                    onCheckedChange = { wantOn ->
                                        if (wantOn && !advancedMode) {
                                            showAdvancedConfirm = true
                                        } else {
                                            onToggleAdvancedMode(false)
                                        }
                                    },
                                    icon = KyokoIconName.SlidersHorizontal,
                                    index = menuSections.size,
                                    count = totalCount,
                                )
                            }
                        }
                    }
                }

                val secondarySections = listOf(
                    MenuEntry(
                        sub = SettingsSubPage.SECURITY,
                        title = "Security & Backups",
                        subtitle = "Malware guard, encrypted vault, logs",
                        icon = KyokoIconName.ShieldCheck,
                        keywords = "security privacy ephemeral malware e2ee vault aes backup logs reset delete wipe",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.INFO,
                        title = "About",
                        subtitle = "Privacy, terms, security notes",
                        icon = KyokoIconName.Info,
                        keywords = "terms privacy security info about legal license",
                    ),
                ).filter { q.isEmpty() || FuzzySearch.matches(q, it.title, it.subtitle, it.keywords) }

                if (secondarySections.isNotEmpty()) {
                    item(key = "sec_safety") {
                        M3ESectionLabel("Privacy & About")
                        M3ECardGroup {
                            secondarySections.forEachIndexed { idx, item ->
                                M3EActionTile(
                                    title = item.title,
                                    subtitle = item.subtitle,
                                    icon = item.icon,
                                    index = idx,
                                    count = secondarySections.size,
                                    onClick = { onNavigate(item.sub) },
                                )
                            }
                        }
                    }
                }

                if (q.isEmpty() || FuzzySearch.matches(q, "Help", "docs github support documentation issues")) {
                    item(key = "sec_help") {
                        M3ECardGroup {
                            M3EActionTile(
                                title = "Help",
                                subtitle = "GitHub, documentation and issues",
                                icon = KyokoIconName.Help,
                                onClick = { showHelp = true },
                            )
                        }
                    }
                }
            }
        } else {
            key(page) {
                val scrollState = rememberScrollState()
                Column(
                    modifier = Modifier
                        .fillMaxSize()
                        .background(palette.bgSheet)
                        .verticalScroll(scrollState)
                        .padding(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 56.dp),
                ) {
                when (page) {
                    SettingsSubPage.APPEARANCE -> SettingsAppearancePage(settings, onUpdate)
                    SettingsSubPage.STORAGE -> SettingsStorageEnginePage(
                        settings = settings,
                        hasAllFilesAccess = hasAllFilesAccess,
                        advancedMode = advancedMode,
                        storageUsed = storageUsed,
                        vmFree = vmFree,
                        onUpdate = onUpdate,
                        onPickDownloadFolder = onPickDownloadFolder,
                        onRequestAllFilesAccess = onRequestAllFilesAccess,
                        onPollRssNow = onPollRssNow,
                        onNotifyToast = onNotifyToast,
                    )
                    SettingsSubPage.NETWORK -> SettingsNetworkPage(settings, advancedMode, onUpdate)
                    SettingsSubPage.NOTIFICATIONS -> SettingsNotificationsPage(
                        settings = settings,
                        notificationsGranted = notificationsGranted,
                        onUpdate = onUpdate,
                        onOpenNotificationPermission = onRequestNotificationPerm,
                    )
                    SettingsSubPage.SECURITY -> SettingsSecurityPage(
                        settings = settings,
                        advancedMode = advancedMode,
                        onUpdate = onUpdate,
                        onExportE2ee = onExportE2ee,
                        onImportE2ee = onImportE2ee,
                        onExportPlainJson = onExportPlainJson,
                        onLoadLogs = onLoadLogs,
                        onResetSettings = onResetSettings,
                        onClearDownloadedFiles = onClearDownloadedFiles,
                        onDeleteAllData = onDeleteAllData,
                        onPanicWipe = onPanicWipe,
                        onVerifyThreatApiKey = onVerifyThreatApiKey,
                        onNotifyToast = onNotifyToast,
                    )
                        SettingsSubPage.INFO -> SettingsInfoPage()
                        SettingsSubPage.ROOT -> Unit
                    }
                }
            }
        }
        }
    }
}

private data class MenuEntry(
    val sub: SettingsSubPage,
    val title: String,
    val subtitle: String,
    val icon: KyokoIconName,
    val keywords: String,
)
