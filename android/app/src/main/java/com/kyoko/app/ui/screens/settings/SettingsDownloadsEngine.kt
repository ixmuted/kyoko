package com.kyoko.app.ui.screens.settings

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.engine.RssFeedUi
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.M3EToggleRow
import com.kyoko.app.ui.icons.KyokoIconName

@Composable
fun SettingsStorageEnginePage(
    settings: AppSettingsUi,
    hasAllFilesAccess: Boolean,
    advancedMode: Boolean,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
    onPickDownloadFolder: () -> Unit,
    onRequestAllFilesAccess: () -> Unit,
    onPollRssNow: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    var newCategory by remember { mutableStateOf("") }
    var newFeedUrl by remember { mutableStateOf("") }
    var maxParDraft by remember(settings.maxParallel) { mutableStateOf(settings.maxParallel.toString()) }
    var seedRatioDraft by remember(settings.seedRatio) { mutableStateOf(settings.seedRatio.toString()) }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESectionLabel("Storage & Permissions")
        M3ECardGroup {
            M3EActionTile(
                title = "Download directory",
                subtitle = settings.downloadDir.ifBlank { "App external downloads folder" },
                icon = KyokoIconName.FolderOpen,
                index = 0,
                count = 2,
                onClick = onPickDownloadFolder,
            )
            M3EActionTile(
                title = if (hasAllFilesAccess) "All Files Access: Granted" else "All Files Access: Grant permission",
                subtitle = if (hasAllFilesAccess) "Kyoko can save torrents directly to /sdcard/Download" else "Recommended for saving directly into shared public folders",
                icon = if (hasAllFilesAccess) KyokoIconName.ShieldCheck else KyokoIconName.ShieldAlert,
                index = 1,
                count = 2,
                onClick = onRequestAllFilesAccess,
            )
        }

        M3ESectionLabel("Queue & Transfers")
        M3ECardGroup {
            M3EToggleRow(
                title = "Sequential download order",
                subtitle = "Fetch pieces linearly from start to finish",
                checked = settings.sequential,
                onCheckedChange = { onUpdate(settings.copy(sequential = it), false) },
                icon = KyokoIconName.ArrowUpDown,
                index = 0,
                count = if (advancedMode) 6 else 4,
            )
            M3EToggleRow(
                title = "Prioritize first & last pieces",
                subtitle = "Speeds up video seeking & instant header preview",
                checked = settings.firstLastPiece,
                onCheckedChange = { onUpdate(settings.copy(firstLastPiece = it), false) },
                icon = KyokoIconName.Play,
                index = 1,
                count = if (advancedMode) 6 else 4,
            )
            M3EToggleRow(
                title = "Start added torrents paused",
                subtitle = "Inspect files before downloading pieces",
                checked = settings.startPaused,
                onCheckedChange = { onUpdate(settings.copy(startPaused = it), false) },
                icon = KyokoIconName.Pause,
                index = 2,
                count = if (advancedMode) 6 else 4,
            )
            M3ESegmentedItem(
                index = 3,
                count = if (advancedMode) 6 else 4,
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    M3ETextField(
                        value = maxParDraft,
                        onValueChange = { maxParDraft = it },
                        label = "Max active downloads",
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "Apply",
                        compact = true,
                        onClick = {
                            val v = (maxParDraft.trim().toIntOrNull() ?: 4).coerceIn(1, 20)
                            onUpdate(settings.copy(maxParallel = v), false)
                        },
                    )
                }
            }

            if (advancedMode) {
                M3ESegmentedItem(index = 4, count = 6) {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("ZIP export compression", style = typo.cardTitle, color = palette.inkPrimary)
                        val zipModes = listOf("store", "fast", "best")
                        val zIdx = zipModes.indexOf(settings.zipCompressionLevel.lowercase()).coerceAtLeast(0)
                        M3ESegmentedControl(
                            options = listOf("Store", "Fast", "Best"),
                            selectedIndex = zIdx,
                            onSelect = { onUpdate(settings.copy(zipCompressionLevel = zipModes[it]), false) },
                        )
                    }
                }
                M3ESegmentedItem(index = 5, count = 6) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        M3ETextField(
                            value = seedRatioDraft,
                            onValueChange = { seedRatioDraft = it },
                            label = "Auto-stop seed ratio (0 = unlimited)",
                            modifier = Modifier.weight(1f),
                        )
                        M3EPillButton(
                            text = "Save",
                            compact = true,
                            onClick = {
                                val r = (seedRatioDraft.trim().toDoubleOrNull() ?: 0.0).coerceAtLeast(0.0)
                                onUpdate(settings.copy(seedRatio = r), false)
                            },
                        )
                    }
                }
            }
        }

        M3ESectionLabel("Categories (${settings.categories.size})")
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = 2) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    M3ETextField(
                        value = newCategory,
                        onValueChange = { newCategory = it },
                        placeholder = "Add category (e.g. Books)",
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "Add",
                        primary = true,
                        compact = true,
                        enabled = newCategory.isNotBlank(),
                        onClick = {
                            val clean = newCategory.trim()
                            if (clean.isNotEmpty() && clean !in settings.categories) {
                                onUpdate(settings.copy(categories = settings.categories + clean), false)
                                newCategory = ""
                            }
                        },
                    )
                }
            }
            M3ESegmentedItem(index = 1, count = 2) {
                Text(
                    text = settings.categories.joinToString(" • "),
                    style = typo.caption,
                    color = palette.inkSecondary,
                )
            }
        }

        M3ESectionLabel("RSS Auto-Downloader (${settings.rssFeeds.size})")
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = settings.rssFeeds.size + 2) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    M3ETextField(
                        value = newFeedUrl,
                        onValueChange = { newFeedUrl = it },
                        placeholder = "https://example.org/torrents.rss",
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "Add",
                        primary = true,
                        compact = true,
                        enabled = newFeedUrl.startsWith("http"),
                        onClick = {
                            val feed = RssFeedUi(
                                id = "rss_${System.currentTimeMillis() % 100000}",
                                url = newFeedUrl.trim(),
                            )
                            onUpdate(settings.copy(rssFeeds = settings.rssFeeds + feed), false)
                            newFeedUrl = ""
                        },
                    )
                }
            }
            settings.rssFeeds.forEachIndexed { idx, feed ->
                M3EActionTile(
                    title = feed.url,
                    subtitle = "Category: ${feed.category} • Tap to remove",
                    icon = KyokoIconName.Rss,
                    index = idx + 1,
                    count = settings.rssFeeds.size + 2,
                    onClick = {
                        onUpdate(settings.copy(rssFeeds = settings.rssFeeds.filterNot { it.id == feed.id }), false)
                    },
                )
            }
            M3EActionTile(
                title = "Poll RSS feeds now",
                subtitle = "Checks active feeds and queues new releases",
                icon = KyokoIconName.Refresh,
                index = settings.rssFeeds.size + 1,
                count = settings.rssFeeds.size + 2,
                onClick = onPollRssNow,
            )
        }
    }
}
