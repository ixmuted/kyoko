package com.kyoko.app.ui.screens.upload

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.Formatters

@Composable
fun UploadDetailSheet(
    record: UploadRecordUi?,
    isSeeding: Boolean = false,
    onToggleSeeding: (infoHash: String, enable: Boolean) -> Unit = { _, _ -> },
    onDismiss: () -> Unit,
    onShowQr: (title: String, magnet: String) -> Unit,
    onShareTorrentFile: (String) -> Unit,
    onDeleteRecord: (String) -> Unit,
    onCopied: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val clipboard = LocalClipboardManager.current
    val density = LocalDensity.current
    val chromePx = with(density) { 88.dp.toPx() }
    var estHeightPx by remember(record?.id) { mutableIntStateOf(0) }
    val targetHeightPx = if (estHeightPx > 0) estHeightPx + chromePx else null

    KyokoSnapBottomSheet(
        visible = record != null,
        initialDetent = SheetSnapDetent.LARGE,
        targetHeightPx = targetHeightPx,
        onDismiss = onDismiss,
    ) { _, _ ->
        val rec = record ?: return@KyokoSnapBottomSheet
        val computedEst = with(density) {
            val fileRows = rec.files.size.coerceIn(0, 6) * 44
            val trackerRows = rec.trackers.size.coerceIn(0, 4) * 32
            (460 + fileRows + trackerRows).dp.toPx().toInt()
        }
        if (estHeightPx != computedEst) {
            estHeightPx = computedEst
        }
        LazyColumn(
            modifier = Modifier.fillMaxSize().navigationBarsPadding(),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 36.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(rec.name, style = typo.sheetTitle, color = palette.inkPrimary)
                    Text(
                        "${Formatters.formatBytes(rec.totalSize)} • ${rec.fileCount} file(s) • ${rec.pieceCount} pieces (${Formatters.formatBytes(rec.pieceLength)})",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                }
            }

            item {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    M3EPillButton(
                        text = "Copy",
                        icon = KyokoIconName.Copy,
                        primary = true,
                        compact = true,
                        onClick = {
                            clipboard.setText(AnnotatedString(rec.magnet))
                            onCopied()
                        },
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "QR",
                        icon = KyokoIconName.QrCode,
                        compact = true,
                        onClick = { onShowQr(rec.name, rec.magnet) },
                        modifier = Modifier.weight(1f),
                    )
                    if (rec.torrentPath.isNotBlank()) {
                        M3EPillButton(
                            text = ".torrent",
                            icon = KyokoIconName.UploadDrop,
                            compact = true,
                            onClick = { onShareTorrentFile(rec.torrentPath) },
                            modifier = Modifier.weight(1f),
                        )
                    }
                }
            }

            item {
                M3EPillButton(
                    text = if (isSeeding) "Stop seeding" else "Start seeding",
                    icon = if (isSeeding) KyokoIconName.Pause else KyokoIconName.Sprout,
                    onClick = { onToggleSeeding(rec.infoHash, !isSeeding) },
                    modifier = Modifier.fillMaxWidth(),
                )
            }

            item {
                M3ESectionLabel("Metadata")
                M3ECardGroup {
                    M3ESegmentedItem(index = 0, count = 3) {
                        Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                        Text(rec.infoHash, style = typo.monoCode, color = palette.inkPrimary)
                    }
                    M3ESegmentedItem(index = 1, count = 3) {
                        Text("Source Path", style = typo.caption, color = palette.inkMuted)
                        Text(rec.targetPath, style = typo.monoCode, color = palette.inkSecondary)
                    }
                    M3ESegmentedItem(index = 2, count = 3) {
                        Text("Created", style = typo.caption, color = palette.inkMuted)
                        Text(Formatters.formatDateTime(rec.createdAt), style = typo.monoMetric, color = palette.inkPrimary)
                    }
                }
            }

            if (rec.files.isNotEmpty()) {
                item { M3ESectionLabel("Included Files (${rec.files.size})") }
                item {
                    M3ECardGroup {
                        rec.files.forEachIndexed { idx, path ->
                            val cleanName = path.substringAfterLast('/').ifBlank { path }
                            val parentPath = path.substringBeforeLast('/', missingDelimiterValue = "")
                            M3ESegmentedItem(index = idx, count = rec.files.size, contentPadding = 14.dp) {
                                Row(
                                    modifier = Modifier.fillMaxWidth().heightIn(min = 34.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    KyokoIcon(KyokoIconName.File, size = 18.dp, tint = palette.accent)
                                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                                        Text(
                                            text = cleanName,
                                            style = typo.bodyMedium,
                                            color = palette.inkPrimary,
                                            maxLines = 2,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                        if (parentPath.isNotBlank() && parentPath != cleanName) {
                                            Text(
                                                text = parentPath,
                                                style = typo.caption,
                                                color = palette.inkMuted,
                                                maxLines = 1,
                                                overflow = TextOverflow.Ellipsis,
                                            )
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            item {
                M3EPillButton(
                    text = "Remove from Published list",
                    icon = KyokoIconName.Trash,
                    danger = true,
                    onClick = {
                        onDeleteRecord(rec.id)
                        onDismiss()
                    },
                    modifier = Modifier.fillMaxWidth().padding(top = 6.dp),
                )
            }
        }
    }
}
