package com.kyoko.app.ui.screens.library

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.Formatters

/** Every action available for one library entry. */
data class LibraryHandlers(
    val play: (HistoryItemUi) -> Unit,
    val files: (HistoryItemUi) -> Unit,
    val save: (HistoryItemUi) -> Unit,
    val share: (HistoryItemUi) -> Unit,
    val seed: (HistoryItemUi) -> Unit,
    val copyMagnet: (HistoryItemUi) -> Unit,
    val shareMagnet: (HistoryItemUi) -> Unit,
    val qr: (HistoryItemUi) -> Unit,
    val details: (HistoryItemUi) -> Unit,
    val delete: (HistoryItemUi) -> Unit,
)

fun seedLabel(isLive: Boolean, isSeeding: Boolean): String = when {
    isSeeding -> "Stop seeding"
    isLive -> "Seed"
    else -> "Re-add to seed"
}

fun libraryMenu(
    item: HistoryItemUi,
    hasFiles: Boolean,
    isLive: Boolean,
    isSeeding: Boolean,
    handlers: LibraryHandlers,
): List<KyokoMenuItem> = buildList {
    if (hasFiles) {
        add(KyokoMenuItem("play", "Play / view", KyokoIconName.Play) { handlers.play(item) })
        add(KyokoMenuItem("files", "Files", KyokoIconName.Files) { handlers.files(item) })
        add(KyokoMenuItem("save", "Save to…", KyokoIconName.Save) { handlers.save(item) })
        add(KyokoMenuItem("share", "Share file", KyokoIconName.UploadDrop) { handlers.share(item) })
    }
    add(
        KyokoMenuItem("seed", seedLabel(isLive, isSeeding), KyokoIconName.Sprout, dividerBefore = hasFiles) {
            handlers.seed(item)
        },
    )
    add(KyokoMenuItem("magnet", "Copy magnet", KyokoIconName.Copy) { handlers.copyMagnet(item) })
    add(KyokoMenuItem("link", "Share link", KyokoIconName.Link) { handlers.shareMagnet(item) })
    add(KyokoMenuItem("qr", "QR code", KyokoIconName.QrCode) { handlers.qr(item) })
    add(KyokoMenuItem("details", "Transfer details", KyokoIconName.Info) { handlers.details(item) })
    add(KyokoMenuItem("delete", "Delete", KyokoIconName.Trash, danger = true, dividerBefore = true) { handlers.delete(item) })
}

@Composable
fun LibraryDetailSheet(
    item: HistoryItemUi?,
    hasFiles: Boolean,
    isLive: Boolean,
    isSeeding: Boolean,
    handlers: LibraryHandlers,
    onDismiss: () -> Unit,
) {
    KyokoSnapBottomSheet(visible = item != null, initialDetent = SheetSnapDetent.LARGE, onDismiss = onDismiss) { _, _ ->
        val entry = item ?: return@KyokoSnapBottomSheet
        val palette = KyokoTheme.palette
        val typo = KyokoTheme.typo
        LazyColumn(
            modifier = Modifier.fillMaxSize().navigationBarsPadding(),
            contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 36.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            item {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(entry.name, style = typo.sheetTitle, color = palette.inkPrimary)
                    Text(
                        "${Formatters.formatBytes(entry.totalBytes)} • ${entry.category} • Finished ${Formatters.formatDateTime(entry.finishedAt)}",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    if (!hasFiles) {
                        Text("Files were moved or deleted from the download folder.", style = typo.caption, color = palette.statusWarn)
                    }
                }
            }
            if (hasFiles) {
                item {
                    ButtonRow {
                        M3EPillButton("Play", { handlers.play(entry) }, Modifier.weight(1f), KyokoIconName.Play, primary = true, compact = true)
                        M3EPillButton("Files", { handlers.files(entry) }, Modifier.weight(1f), KyokoIconName.Files, compact = true)
                    }
                }
                item {
                    ButtonRow {
                        M3EPillButton("Save to…", { handlers.save(entry) }, Modifier.weight(1f), KyokoIconName.Save, compact = true)
                        M3EPillButton("Share", { handlers.share(entry) }, Modifier.weight(1f), KyokoIconName.UploadDrop, compact = true)
                    }
                }
            }
            item {
                ButtonRow {
                    M3EPillButton(
                        seedLabel(isLive, isSeeding),
                        { handlers.seed(entry) },
                        Modifier.weight(1f),
                        if (isSeeding) KyokoIconName.Pause else KyokoIconName.Sprout,
                        compact = true,
                    )
                    M3EPillButton("Copy magnet", { handlers.copyMagnet(entry) }, Modifier.weight(1f), KyokoIconName.Copy, compact = true)
                }
            }
            item {
                ButtonRow {
                    M3EPillButton("QR code", { handlers.qr(entry) }, Modifier.weight(1f), KyokoIconName.QrCode, compact = true)
                    M3EPillButton("Share link", { handlers.shareMagnet(entry) }, Modifier.weight(1f), KyokoIconName.Link, compact = true)
                }
            }
            item {
                M3EPillButton("Transfer details", { handlers.details(entry) }, Modifier.fillMaxWidth(), KyokoIconName.Info)
            }
            item {
                M3ESectionLabel("Entry Details")
                M3ECardGroup {
                    M3ESegmentedItem(index = 0, count = 2, onClick = { handlers.copyMagnet(entry) }) {
                        Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                        Text(entry.infoHash, style = typo.monoCode, color = palette.inkPrimary)
                    }
                    M3ESegmentedItem(index = 1, count = 2) {
                        Text("Saved directory", style = typo.caption, color = palette.inkMuted)
                        Text(entry.jobDir.ifBlank { "—" }, style = typo.monoCode, color = palette.inkSecondary)
                    }
                }
            }
            item {
                M3EPillButton("Delete", { handlers.delete(entry) }, Modifier.fillMaxWidth(), KyokoIconName.Trash, danger = true)
            }
        }
    }
}

@Composable
private fun ButtonRow(content: @Composable androidx.compose.foundation.layout.RowScope.() -> Unit) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp), content = content)
}
