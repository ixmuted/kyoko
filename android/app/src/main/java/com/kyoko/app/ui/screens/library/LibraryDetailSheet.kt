package com.kyoko.app.ui.screens.library

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.layout.onSizeChanged
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.engine.HistoryItemUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.Formatters

const val RENAME_MAX_CHARS = 120

fun clampLibraryName(raw: String, maxChars: Int = RENAME_MAX_CHARS): String {
    val clean = raw.replace("\r", " ").replace("\n", " ").trim()
    return if (clean.length <= maxChars) clean else clean.take(maxChars - 1).trimEnd() + "…"
}

/** Every action available for one library entry. */
data class LibraryHandlers(
    val play: (HistoryItemUi) -> Unit,
    val files: (HistoryItemUi) -> Unit,
    val save: (HistoryItemUi) -> Unit,
    val share: (HistoryItemUi) -> Unit,
    val seed: (HistoryItemUi) -> Unit,
    val redownload: (HistoryItemUi) -> Unit,
    val bookmark: (HistoryItemUi) -> Unit = {},
    val copyMagnet: (HistoryItemUi) -> Unit,
    val copyInfoHash: (HistoryItemUi) -> Unit = copyMagnet,
    val shareMagnet: (HistoryItemUi) -> Unit,
    val qr: (HistoryItemUi) -> Unit,
    val rename: (HistoryItemUi) -> Unit,
    val details: (HistoryItemUi) -> Unit,
    val delete: (HistoryItemUi) -> Unit,
)

fun seedLabel(isLive: Boolean, isSeeding: Boolean): String =
    if (isSeeding) "Stop seeding" else "Start seeding"

fun libraryMenu(
    item: HistoryItemUi,
    hasFiles: Boolean,
    isLive: Boolean,
    isSeeding: Boolean,
    handlers: LibraryHandlers,
    isBookmarkedInLibrary: Boolean = false,
): List<KyokoMenuItem> = buildList {
    if (item.status.equals("bookmarked", ignoreCase = true)) {
        if (item.magnet.isNotBlank() || item.infoHash.isNotBlank()) {
            add(KyokoMenuItem("redownload", "Add", KyokoIconName.Download) { handlers.redownload(item) })
            add(KyokoMenuItem("magnet", "Copy magnet", KyokoIconName.Copy) { handlers.copyMagnet(item) })
            add(KyokoMenuItem("link", "Share link", KyokoIconName.Link) { handlers.shareMagnet(item) })
            add(KyokoMenuItem("qr", "QR code", KyokoIconName.QrCode) { handlers.qr(item) })
        }
        add(KyokoMenuItem("rename", "Rename", KyokoIconName.Edit) { handlers.rename(item) })
        add(KyokoMenuItem("delete", "Delete", KyokoIconName.Trash, danger = true, dividerBefore = true) { handlers.delete(item) })
        return@buildList
    }
    if (hasFiles) {
        add(KyokoMenuItem("play", "Open", KyokoIconName.FolderOpen) { handlers.play(item) })
        add(KyokoMenuItem("files", "Files", KyokoIconName.Files) { handlers.files(item) })
        add(KyokoMenuItem("save", "Save to…", KyokoIconName.Save) { handlers.save(item) })
        add(KyokoMenuItem("share", "Share file", KyokoIconName.UploadDrop) { handlers.share(item) })
    }
    if (hasFiles || isSeeding) {
        add(
            KyokoMenuItem("seed", seedLabel(isLive, isSeeding), KyokoIconName.Sprout, dividerBefore = hasFiles) {
                handlers.seed(item)
            },
        )
    } else if (item.magnet.isNotBlank() || item.infoHash.isNotBlank()) {
        add(
            KyokoMenuItem("redownload", "Add again", KyokoIconName.Download) {
                handlers.redownload(item)
            },
        )
    }
    if (item.magnet.isNotBlank() || item.infoHash.isNotBlank()) {
        add(
            KyokoMenuItem(
                id = "bookmark",
                label = if (isBookmarkedInLibrary) "Remove bookmark" else "Bookmark",
                icon = if (isBookmarkedInLibrary) KyokoIconName.BookmarkFilled else KyokoIconName.Bookmark,
            ) { handlers.bookmark(item) },
        )
    }
    val hasMagnet = item.magnet.isNotBlank()
    add(KyokoMenuItem("magnet", "Copy magnet", KyokoIconName.Copy, enabled = hasMagnet) { handlers.copyMagnet(item) })
    add(KyokoMenuItem("link", "Share link", KyokoIconName.Link, enabled = hasMagnet) { handlers.shareMagnet(item) })
    add(KyokoMenuItem("qr", "QR code", KyokoIconName.QrCode, enabled = hasMagnet) { handlers.qr(item) })
    add(KyokoMenuItem("rename", "Rename", KyokoIconName.Edit) { handlers.rename(item) })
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
    isBookmarkedInLibrary: Boolean = false,
    canPlay: Boolean = true,
    isBusy: Boolean = false,
    isSeedingBusy: Boolean = false,
) {
    val density = LocalDensity.current
    val chromePx = with(density) { 88.dp.toPx() }
    var contentHeightPx by remember(item?.id) { mutableIntStateOf(0) }
    val targetHeightPx = if (contentHeightPx > 0) contentHeightPx + chromePx else null

    KyokoSnapBottomSheet(
        visible = item != null,
        initialDetent = SheetSnapDetent.LARGE,
        targetHeightPx = targetHeightPx,
        onDismiss = onDismiss,
    ) { _, _ ->
        val entry = item ?: return@KyokoSnapBottomSheet
        val isBookmarked = entry.status.equals("bookmarked", ignoreCase = true)
        val palette = KyokoTheme.palette
        val typo = KyokoTheme.typo
        Column(
            modifier = Modifier
                .fillMaxSize()
                .verticalScroll(rememberScrollState()),
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .onSizeChanged { contentHeightPx = it.height }
                    .padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 20.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp),
            ) {
                Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                    Text(clampLibraryName(entry.name), style = typo.sheetTitle, color = palette.inkPrimary, maxLines = 3, overflow = TextOverflow.Ellipsis)
                    val datePrefix = if (isBookmarked) "Saved" else "Finished"
                    Text(
                        "${Formatters.formatBytes(entry.totalBytes)} • ${entry.category} • $datePrefix ${Formatters.formatDateTime(entry.finishedAt)}",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    if (isBookmarked) {
                        Text("Saved bookmark. Add it anytime to start downloading.", style = typo.caption, color = palette.inkMuted)
                    } else if (!hasFiles) {
                        Text("Files were moved or deleted from the download folder.", style = typo.caption, color = palette.statusWarn)
                    }
                }
                if (!isBookmarked && hasFiles) {
                    ButtonRow {
                        M3EPillButton("Play", { handlers.play(entry) }, Modifier.weight(1f), KyokoIconName.Play, primary = canPlay, enabled = canPlay, compact = true)
                        M3EPillButton("Files", { handlers.files(entry) }, Modifier.weight(1f), KyokoIconName.Files, compact = true)
                    }
                    ButtonRow {
                        M3EPillButton("Save to…", { handlers.save(entry) }, Modifier.weight(1f), KyokoIconName.Save, compact = true)
                        M3EPillButton("Share", { handlers.share(entry) }, Modifier.weight(1f), KyokoIconName.UploadDrop, compact = true)
                    }
                }
                ButtonRow {
                    if (!isBookmarked && (hasFiles || isSeeding)) {
                        M3EPillButton(
                            when {
                                isSeedingBusy && isSeeding -> "Stopping…"
                                isSeedingBusy -> "Starting…"
                                else -> seedLabel(isLive, isSeeding)
                            },
                            { handlers.seed(entry) },
                            Modifier.weight(1f),
                            if (isSeeding) KyokoIconName.Pause else KyokoIconName.Sprout,
                            enabled = !isSeedingBusy,
                            compact = true,
                        )
                    } else if (entry.magnet.isNotBlank() || entry.infoHash.isNotBlank()) {
                        M3EPillButton(
                            if (isBusy) "Adding…" else if (isBookmarked) "Add" else "Add again",
                            { handlers.redownload(entry) },
                            Modifier.weight(1f),
                            KyokoIconName.Download,
                            primary = true,
                            enabled = !isBusy,
                            compact = true,
                        )
                    }
                    val hasMagnet = entry.magnet.isNotBlank()
                    M3EPillButton("Copy magnet", { handlers.copyMagnet(entry) }, Modifier.weight(1f), KyokoIconName.Copy, enabled = hasMagnet, compact = true)
                }
                ButtonRow {
                    val hasMagnet = entry.magnet.isNotBlank()
                    M3EPillButton("QR code", { handlers.qr(entry) }, Modifier.weight(1f), KyokoIconName.QrCode, enabled = hasMagnet, compact = true)
                    M3EPillButton("Share link", { handlers.shareMagnet(entry) }, Modifier.weight(1f), KyokoIconName.Link, enabled = hasMagnet, compact = true)
                }
                if (isBookmarked) {
                    M3EPillButton("Rename", { handlers.rename(entry) }, Modifier.fillMaxWidth(), KyokoIconName.Edit, compact = true)
                } else if (entry.magnet.isNotBlank() || entry.infoHash.isNotBlank()) {
                    ButtonRow {
                        M3EPillButton(
                            text = if (isBookmarkedInLibrary) "Remove bookmark" else "Bookmark",
                            onClick = { handlers.bookmark(entry) },
                            modifier = Modifier.weight(1f),
                            icon = if (isBookmarkedInLibrary) KyokoIconName.BookmarkFilled else KyokoIconName.Bookmark,
                            active = isBookmarkedInLibrary,
                            compact = true,
                        )
                        M3EPillButton("Transfer details", { handlers.details(entry) }, Modifier.weight(1f), KyokoIconName.Info, compact = true)
                    }
                } else {
                    M3EPillButton("Transfer details", { handlers.details(entry) }, Modifier.fillMaxWidth(), KyokoIconName.Info, compact = true)
                }
                if (isBookmarked) {
                    if (entry.infoHash.isNotBlank()) {
                        M3ECardGroup {
                            M3ESegmentedItem(index = 0, count = 1, onClick = { handlers.copyInfoHash(entry) }) {
                                Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                                Text(entry.infoHash, style = typo.monoCode, color = palette.inkPrimary, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            }
                        }
                    }
                } else {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        M3ESectionLabel("Entry Details")
                        M3ECardGroup {
                            M3ESegmentedItem(index = 0, count = 2, onClick = { handlers.copyInfoHash(entry) }) {
                                Text("InfoHash", style = typo.caption, color = palette.inkMuted)
                                Text(entry.infoHash, style = typo.monoCode, color = palette.inkPrimary, maxLines = 2, overflow = TextOverflow.Ellipsis)
                            }
                            M3ESegmentedItem(index = 1, count = 2) {
                                Text("Saved directory", style = typo.caption, color = palette.inkMuted)
                                Text(entry.jobDir.ifBlank { "—" }, style = typo.monoCode, color = palette.inkSecondary, maxLines = 3, overflow = TextOverflow.Ellipsis)
                            }
                        }
                    }
                }
                Spacer(Modifier.height(2.dp))
                M3EPillButton("Delete", { handlers.delete(entry) }, Modifier.fillMaxWidth(), KyokoIconName.Trash, danger = true)
            }
        }
    }
}

@Composable
fun RenameHistoryDialog(
    item: HistoryItemUi,
    onDismiss: () -> Unit,
    onConfirm: (String) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var draft by remember(item.id, item.name) { mutableStateOf(item.name) }
    val cleaned = draft.trim()
    val hasSlashes = cleaned.contains('/') || cleaned.contains('\\')
    val overLimit = cleaned.length > RENAME_MAX_CHARS
    val unchanged = cleaned == item.name.trim()
    val validationError = when {
        cleaned.isEmpty() -> "Display name cannot be empty."
        hasSlashes -> "Slashes (/ or \\) are not allowed."
        overLimit -> "Keep the name within $RENAME_MAX_CHARS characters."
        else -> null
    }
    val canSave = validationError == null && !unchanged

    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            val isBm = item.status.equals("bookmarked", ignoreCase = true)
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text(if (isBm) "Rename bookmark" else "Rename entry", style = typo.sheetTitle, color = palette.inkPrimary)
                Text(
                    if (isBm) {
                        "Updates the display name of this saved bookmark."
                    } else {
                        "Updates the display name in your library. Downloaded files on disk are not renamed."
                    },
                    style = typo.caption,
                    color = palette.inkMuted,
                )
            }
            M3ETextField(
                value = draft,
                onValueChange = { next ->
                    if (next.length <= RENAME_MAX_CHARS + 20) {
                        draft = next.replace("\n", "").replace("\r", "")
                    }
                },
                label = "Display name",
                placeholder = "Enter a display name",
                singleLine = true,
            )
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = validationError ?: if (unchanged) "No changes yet" else "Ready to save",
                    style = typo.caption,
                    color = if (validationError != null) palette.statusDanger else palette.inkMuted,
                    modifier = Modifier.weight(1f),
                )
                Text(
                    text = "${cleaned.length} / $RENAME_MAX_CHARS",
                    style = typo.monoMetric,
                    color = if (overLimit) palette.statusDanger else palette.inkMuted,
                )
            }
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                M3EPillButton(
                    text = "Cancel",
                    onClick = onDismiss,
                    modifier = Modifier.weight(1f),
                )
                M3EPillButton(
                    text = "Save",
                    primary = true,
                    enabled = canSave,
                    onClick = { onConfirm(cleaned) },
                    modifier = Modifier.weight(1f),
                )
            }
        }
    }
}

@Composable
private fun ButtonRow(content: @Composable androidx.compose.foundation.layout.RowScope.() -> Unit) {
    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(8.dp), content = content)
}
