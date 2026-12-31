package com.kyoko.app.ui.screens.upload

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBars
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.statusBars
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.UploadRecordUi
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.MediaExportHelper

@Composable
fun UploadDetailSheet(
    record: UploadRecordUi?,
    hasFiles: Boolean = true,
    isSeeding: Boolean = false,
    isSeedingBusy: Boolean = false,
    onToggleSeeding: (infoHash: String, enable: Boolean) -> Unit = { _, _ -> },
    onOpenFiles: (UploadRecordUi) -> Unit = {},
    onCopyInfoHash: (String) -> Unit = {},
    onDismiss: () -> Unit,
    onShowQr: (title: String, magnet: String) -> Unit,
    onShareTorrentFile: (String) -> Unit,
    onDeleteRecord: (String) -> Unit,
    onCopied: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val density = LocalDensity.current
    val statusBarPx = WindowInsets.statusBars.getTop(density).toFloat()
    val navBarPx = WindowInsets.navigationBars.getBottom(density).toFloat()
    // Drag handle (22dp) + extra breathing room (22dp) + system bar insets already inside KyokoSnapBottomSheet
    val chromePx = statusBarPx + navBarPx + with(density) { 44.dp.toPx() }
    var contentHeightPx by remember(record?.id, hasFiles) { mutableIntStateOf(0) }
    val targetHeightPx = if (contentHeightPx > 0) contentHeightPx + chromePx else null

    KyokoSnapBottomSheet(
        visible = record != null,
        initialDetent = SheetSnapDetent.LARGE,
        targetHeightPx = targetHeightPx,
        onDismiss = onDismiss,
    ) { _, _ ->
        val rec = record ?: return@KyokoSnapBottomSheet
        val fileLabel = if (rec.fileCount == 1L) "file" else "files"
        val pieceLabel = if (rec.pieceCount == 1L) "piece" else "pieces"
        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState()),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .onSizeChanged { contentHeightPx = it.height }
                    .padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 24.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(rec.name, style = typo.sheetTitle, color = palette.inkPrimary, maxLines = 3, overflow = TextOverflow.Ellipsis)
                    Text(
                        "${Formatters.formatBytes(rec.totalSize)} • ${rec.fileCount} $fileLabel • ${rec.pieceCount} $pieceLabel (${Formatters.formatBytes(rec.pieceLength)})",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    if (!hasFiles) {
                        Text(
                            "Source files were moved or deleted from storage.",
                            style = typo.caption,
                            color = palette.statusWarn,
                        )
                    }
                }

                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        M3EPillButton(
                            text = "Copy",
                            icon = KyokoIconName.Copy,
                            primary = true,
                            compact = true,
                            enabled = rec.magnet.isNotBlank(),
                            onClick = {
                                MediaExportHelper.copyToClipboard(context, "Magnet URI", rec.magnet)
                                onCopied()
                            },
                            modifier = Modifier.weight(1f),
                        )
                        M3EPillButton(
                            text = "Files",
                            icon = KyokoIconName.Files,
                            compact = true,
                            enabled = hasFiles,
                            onClick = { onOpenFiles(rec) },
                            modifier = Modifier.weight(1f),
                        )
                    }

                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        M3EPillButton(
                            text = "QR",
                            icon = KyokoIconName.QrCode,
                            compact = true,
                            enabled = rec.magnet.isNotBlank(),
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

                    M3EPillButton(
                        text = when {
                            isSeedingBusy && isSeeding -> "Stopping…"
                            isSeedingBusy -> "Starting…"
                            isSeeding -> "Stop seeding"
                            else -> "Start seeding"
                        },
                        icon = if (isSeeding) KyokoIconName.Pause else KyokoIconName.Sprout,
                        enabled = !isSeedingBusy && (isSeeding || hasFiles),
                        compact = true,
                        onClick = { onToggleSeeding(rec.infoHash, !isSeeding) },
                        modifier = Modifier.fillMaxWidth(),
                    )
                }

                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    M3ESectionLabel("Metadata")
                    M3ECardGroup {
                        M3ESegmentedItem(
                            index = 0,
                            count = 3,
                            onClick = if (rec.infoHash.isNotBlank()) {
                                { onCopyInfoHash(rec.infoHash) }
                            } else {
                                null
                            },
                        ) {
                            Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                            Text(rec.infoHash, style = typo.monoCode, color = palette.inkPrimary, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        }
                        M3ESegmentedItem(index = 1, count = 3) {
                            Text("Source Path", style = typo.caption, color = palette.inkMuted)
                            Text(
                                text = rec.targetPath.ifBlank { "—" },
                                style = typo.monoCode,
                                color = palette.inkSecondary,
                                maxLines = 3,
                                overflow = TextOverflow.Ellipsis,
                            )
                        }
                        M3ESegmentedItem(index = 2, count = 3) {
                            Text("Created", style = typo.caption, color = palette.inkMuted)
                            Text(Formatters.formatDateTime(rec.createdAt), style = typo.monoMetric, color = palette.inkPrimary)
                        }
                    }
                }

                Spacer(Modifier.height(2.dp))
                M3EPillButton(
                    text = "Remove from Published list",
                    icon = KyokoIconName.Trash,
                    danger = true,
                    onClick = {
                        onDeleteRecord(rec.id)
                        onDismiss()
                    },
                    modifier = Modifier.fillMaxWidth(),
                )
            }
        }
    }
}
