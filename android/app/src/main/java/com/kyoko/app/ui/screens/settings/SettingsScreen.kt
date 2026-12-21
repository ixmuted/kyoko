package com.kyoko.app.ui.screens.settings

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInHorizontally
import androidx.compose.animation.slideOutHorizontally
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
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
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyListState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.ActionOutcome
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.engine.TextOutcome
import com.kyoko.app.theme.KyokoFontPreset
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.icons.KyokoLogoMark

enum class SettingsSubPage(val title: String) {
    ROOT("Settings"),
    APPEARANCE("Appearance & Fonts"),
    STORAGE("Storage & Engine"),
    NETWORK("Network & Power"),
    NOTIFICATIONS("Notifications"),
    SECURITY("Security & Backups"),
    INFO("Info & Legal"),
}

@Composable
fun SettingsScreen(
    settings: AppSettingsUi,
    currentPage: SettingsSubPage,
    onNavigate: (SettingsSubPage) -> Unit,
    listState: LazyListState,
    heroProgress: Float,
    advancedMode: Boolean,
    showSearch: Boolean,
    hasAllFilesAccess: Boolean,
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
    onDeleteAllData: () -> Unit,
    onPanicWipe: () -> Unit,
    onOpenUpdates: () -> Unit,
    onNotifyToast: (String, Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var searchQuery by remember { mutableStateOf("") }

    AnimatedContent(
        targetState = currentPage,
        transitionSpec = {
            val forward = targetState != SettingsSubPage.ROOT
            val inSlide = slideInHorizontally(KyokoMotion.intOffsetSlideTween()) { if (forward) it / 3 else -it / 3 }
            val outSlide = slideOutHorizontally(KyokoMotion.intOffsetSlideTween()) { if (forward) -it / 4 else it / 4 }
            (fadeIn(KyokoMotion.fastFadeTween()) + inSlide) togetherWith
                (fadeOut(KyokoMotion.fastFadeTween()) + outSlide)
        },
        label = "settingsDrill",
        modifier = Modifier.fillMaxSize(),
    ) { page ->
        if (page == SettingsSubPage.ROOT) {
            LazyColumn(
                state = listState,
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 104.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                item(key = "hero") {
                    Column(
                        modifier = Modifier
                            .fillMaxWidth()
                            .alpha(1f - (heroProgress * 0.85f).coerceIn(0f, 0.85f)),
                    ) {
                        Text("Settings", style = typo.heroTitle, color = palette.inkPrimary)
                        Text(
                            if (advancedMode) "Advanced BitTorrent & storage preferences" else "Tailor appearance, storage, and background engine",
                            style = typo.caption,
                            color = palette.inkMuted,
                        )
                    }
                }

                if (showSearch || searchQuery.isNotEmpty()) {
                    item(key = "search_settings") {
                        M3ETextField(
                            value = searchQuery,
                            onValueChange = { searchQuery = it },
                            placeholder = "Filter settings...",
                            leadingIcon = KyokoIconName.Search,
                            trailingContent = {
                                if (searchQuery.isNotEmpty()) {
                                    Box(
                                        modifier = Modifier
                                            .size(24.dp)
                                            .clip(KyokoShapes.Pill)
                                            .clickable { searchQuery = "" },
                                        contentAlignment = Alignment.Center,
                                    ) {
                                        KyokoIcon(KyokoIconName.X, size = 14.dp, tint = palette.inkMuted)
                                    }
                                }
                            },
                        )
                    }
                }

                // Engine Identity Hero Card
                item(key = "engine_badge") {
                    Row(
                        modifier = Modifier
                            .fillMaxWidth()
                            .clip(RoundedCornerShape(22.dp))
                            .background(palette.bgSurface)
                            .clickable(onClick = onOpenUpdates)
                            .padding(16.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(14.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .size(44.dp)
                                .clip(RoundedCornerShape(14.dp))
                                .background(palette.bgSurface2),
                            contentAlignment = Alignment.Center,
                        ) {
                            KyokoLogoMark(size = 24.dp)
                        }
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text("Kyoko Native Engine", style = typo.cardTitle, color = palette.inkPrimary)
                            Text(
                                "Rust librqbit 9.1 • Pure Kotlin Compose • Check updates",
                                style = typo.caption,
                                color = palette.inkMuted,
                            )
                        }
                        KyokoIcon(KyokoIconName.ChevronRight, size = 16.dp, tint = palette.inkSubtle)
                    }
                }

                val q = searchQuery.trim().lowercase()
                val menuSections = listOf(
                    MenuEntry(
                        sub = SettingsSubPage.APPEARANCE,
                        title = "Appearance & Fonts",
                        subtitle = "${settings.theme.replaceFirstChar { it.uppercase() }} theme • ${KyokoFontPreset.fromKey(settings.uiFont).label} typography",
                        icon = KyokoIconName.Palette,
                        keywords = "theme dark light font atelier fraunces dm sans bricolage density clock",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.STORAGE,
                        title = "Storage, Queue & RSS",
                        subtitle = "Folder, categories (${settings.categories.size}), RSS feeds (${settings.rssFeeds.size})",
                        icon = KyokoIconName.FolderOpen,
                        keywords = "storage folder sdcard saf all files sequential parallel seed ratio zip categories rss",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.NETWORK,
                        title = "Network & Power",
                        subtitle = "UPnP, DHT, speed limits, Battery Saver & metered throttling",
                        icon = KyokoIconName.Network,
                        keywords = "network background battery metered dht upnp natpmp port proxy speed limit schedule",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.NOTIFICATIONS,
                        title = "Notifications",
                        subtitle = if (settings.notifyBadge) "Badge & transfer alerts enabled" else "Silent engine bar • No badge",
                        icon = KyokoIconName.Bell,
                        keywords = "notifications alerts badge sound complete error",
                    ),
                ).filter { q.isEmpty() || it.title.lowercase().contains(q) || it.keywords.contains(q) }

                if (menuSections.isNotEmpty()) {
                    item(key = "sec_primary") {
                        M3ESectionLabel("Configuration")
                        M3ECardGroup {
                            menuSections.forEachIndexed { idx, item ->
                                M3EActionTile(
                                    title = item.title,
                                    subtitle = item.subtitle,
                                    icon = item.icon,
                                    index = idx,
                                    count = menuSections.size,
                                    onClick = { onNavigate(item.sub) },
                                )
                            }
                        }
                    }
                }

                val secondarySections = listOf(
                    MenuEntry(
                        sub = SettingsSubPage.SECURITY,
                        title = "Security, Vault & Data",
                        subtitle = "Malware guard, AES-256-GCM backups, logs, panic wipe",
                        icon = KyokoIconName.ShieldCheck,
                        keywords = "security privacy ephemeral malware e2ee vault aes backup logs reset delete wipe",
                    ),
                    MenuEntry(
                        sub = SettingsSubPage.INFO,
                        title = "Info & Disclosures",
                        subtitle = "Terms, privacy, security disclosures",
                        icon = KyokoIconName.Info,
                        keywords = "terms privacy security info about legal license",
                    ),
                ).filter { q.isEmpty() || it.title.lowercase().contains(q) || it.keywords.contains(q) }

                if (secondarySections.isNotEmpty()) {
                    item(key = "sec_safety") {
                        M3ESectionLabel("Safety & About")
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
            }
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 16.dp, bottom = 36.dp),
            ) {
                item(key = page.name) {
                    when (page) {
                        SettingsSubPage.APPEARANCE -> SettingsAppearancePage(settings, onUpdate)
                        SettingsSubPage.STORAGE -> SettingsStorageEnginePage(
                            settings = settings,
                            hasAllFilesAccess = hasAllFilesAccess,
                            advancedMode = advancedMode,
                            onUpdate = onUpdate,
                            onPickDownloadFolder = onPickDownloadFolder,
                            onRequestAllFilesAccess = onRequestAllFilesAccess,
                            onPollRssNow = onPollRssNow,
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
                            onUpdate = onUpdate,
                            onExportE2ee = onExportE2ee,
                            onImportE2ee = onImportE2ee,
                            onExportPlainJson = onExportPlainJson,
                            onLoadLogs = onLoadLogs,
                            onResetSettings = onResetSettings,
                            onDeleteAllData = onDeleteAllData,
                            onPanicWipe = onPanicWipe,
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

private data class MenuEntry(
    val sub: SettingsSubPage,
    val title: String,
    val subtitle: String,
    val icon: KyokoIconName,
    val keywords: String,
)
