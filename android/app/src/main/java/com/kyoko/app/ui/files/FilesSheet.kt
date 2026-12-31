package com.kyoko.app.ui.files

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.BusyOverlay
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.MediaKind
import com.kyoko.app.util.VirusTotalHelper
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

data class FilesTarget(
    val title: String,
    val root: File,
    val releaseSource: suspend () -> Unit = {},
)

@Composable
fun KebabButton(items: () -> List<KyokoMenuItem>, modifier: Modifier = Modifier) {
    var open by remember { mutableStateOf(false) }
    val palette = KyokoTheme.palette
    Box(modifier = modifier) {
        Box(
            modifier = Modifier
                .size(36.dp)
                .clip(KyokoShapes.Pill)
                .background(palette.bgSurface2)
                .clickable { open = true },
            contentAlignment = Alignment.Center,
        ) {
            KyokoIcon(KyokoIconName.MoreVertical, size = 18.dp, tint = palette.inkPrimary, contentDescription = "More actions")
        }
        if (open) {
            KyokoPopoverMenu(expanded = true, onDismissRequest = { open = false }, items = items())
        }
    }
}

fun iconFor(name: String): KyokoIconName = when (ContentFiles.kindOf(name)) {
    MediaKind.Video -> KyokoIconName.FileVideo
    MediaKind.Audio -> KyokoIconName.FileAudio
    MediaKind.Image -> KyokoIconName.FileImage
    MediaKind.Other -> KyokoIconName.File
}

/** Hands the file to Android's system app chooser / default handler. */
fun openFile(context: android.content.Context, file: File): Boolean =
    MediaExportHelper.openWith(context, file)

@Composable
fun FilesSheet(
    target: FilesTarget?,
    actions: FileActionsState,
    protectedRoots: () -> List<String>,
    onDismiss: () -> Unit,
    onToast: (String, Boolean) -> Unit,
) {
    val context = LocalContext.current
    val density = LocalDensity.current
    val scope = androidx.compose.runtime.rememberCoroutineScope()
    var files by remember(target) { mutableStateOf<List<File>?>(null) }
    var reload by remember { mutableIntStateOf(0) }
    var pendingDelete by remember { mutableStateOf<File?>(null) }
    // Lock to compact (< half) height ONLY when the sheet was opened already empty;
    // if files existed at open time and were deleted inside this sheet, keep current height until next open.
    val openedEmpty = remember(target) {
        target != null && !ContentFiles.hasAnyFile(target.root)
    }

    fun openSafely(file: File) {
        scope.launch {
            val blocked = withContext(Dispatchers.IO) { MediaExportHelper.isBlockedExecutable(file) }
            if (blocked) {
                onToast("Blocked opening potentially unsafe executable file", true)
            } else if (!openFile(context, file)) {
                onToast("No app can open this file", true)
            }
        }
    }

    LaunchedEffect(target, reload, actions.busy.size, actions.revision) {
        val root = target?.root ?: return@LaunchedEffect
        files = withContext(Dispatchers.IO) { ContentFiles.listFiles(root) }
    }

    val emptyCompactHeightPx = with(density) { 210.dp.toPx() }
    KyokoSnapBottomSheet(
        visible = target != null,
        initialDetent = if (openedEmpty) SheetSnapDetent.HALF else SheetSnapDetent.LARGE,
        minDetent = SheetSnapDetent.HALF,
        maxDetent = if (openedEmpty) SheetSnapDetent.HALF else SheetSnapDetent.FULL,
        targetHeightPx = if (openedEmpty) emptyCompactHeightPx else null,
        onDismiss = onDismiss,
    ) { _, _ ->
        val current = target ?: return@KyokoSnapBottomSheet
        val palette = KyokoTheme.palette
        val typo = KyokoTheme.typo
        val list = files
        Column(modifier = Modifier.fillMaxSize()) {
            Column(
                modifier = Modifier.padding(horizontal = 16.dp, vertical = 10.dp),
                verticalArrangement = Arrangement.spacedBy(4.dp),
            ) {
                Text("Files", style = typo.sheetTitle, color = palette.inkPrimary)
                Text(current.title, style = typo.caption, color = palette.inkMuted, maxLines = 1, overflow = TextOverflow.Ellipsis)
            }
            when {
                list == null -> Box(Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator(Modifier.size(26.dp), color = palette.brandPebble, strokeWidth = 2.4.dp)
                }
                list.isEmpty() -> Text(
                    "These files were moved or deleted.",
                    style = typo.body,
                    color = palette.inkMuted,
                    modifier = Modifier.padding(16.dp),
                )
                else -> LazyColumn(
                    modifier = Modifier.fillMaxSize(),
                    contentPadding = PaddingValues(start = 16.dp, end = 16.dp, top = 4.dp, bottom = 32.dp),
                    verticalArrangement = Arrangement.spacedBy(KyokoShapes.CardGroupGap),
                ) {
                    itemsIndexed(list, key = { _, f -> f.absolutePath }) { idx, file ->
                        val key = file.absolutePath
                        BusyOverlay(progress = actions.busy[key], modifier = Modifier.animateItem()) {
                            M3ESegmentedItem(
                                index = idx,
                                count = list.size,
                                contentPadding = 12.dp,
                                onClick = { openSafely(file) },
                            ) {
                                Row(
                                    modifier = Modifier
                                        .fillMaxWidth()
                                        .defaultMinSize(minHeight = 44.dp),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    Box(
                                        Modifier.size(36.dp).clip(RoundedCornerShape(12.dp)).background(palette.bgSurface2),
                                        contentAlignment = Alignment.Center,
                                    ) {
                                        KyokoIcon(iconFor(file.name), size = 18.dp, tint = palette.accent)
                                    }
                                    Column(
                                        modifier = Modifier.weight(1f),
                                        verticalArrangement = Arrangement.spacedBy(2.dp),
                                    ) {
                                        Text(
                                            text = file.name,
                                            style = typo.bodyMedium,
                                            color = palette.inkPrimary,
                                            maxLines = 1,
                                            softWrap = false,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                        Text(
                                            text = Formatters.formatBytes(file.length()),
                                            style = typo.monoMetric,
                                            color = palette.inkMuted,
                                            maxLines = 1,
                                            softWrap = false,
                                            overflow = TextOverflow.Ellipsis,
                                        )
                                    }
                                    KebabButton(items = {
                                        buildList {
                                            add(KyokoMenuItem("open", "Open", KyokoIconName.FolderOpen) {
                                                openSafely(file)
                                            })
                                            add(KyokoMenuItem("save", "Save to…", KyokoIconName.Save) {
                                                actions.requestSave(SaveRequest(key, file.name, file, current.releaseSource))
                                            })
                                            add(KyokoMenuItem("share", "Share", KyokoIconName.UploadDrop) {
                                                if (!MediaExportHelper.shareFileOrFolder(context, key)) onToast("Cannot share this file", true)
                                            })
                                            if (VirusTotalHelper.isEnabled(context)) {
                                                add(KyokoMenuItem("virustotal", "Check on VirusTotal", KyokoIconName.ShieldCheck) {
                                                    actions.runBusy(listOf(key)) {
                                                        val hash = withContext(Dispatchers.IO) {
                                                            runCatching { VirusTotalHelper.sha256(file) }.getOrNull()
                                                        }
                                                        if (hash == null) {
                                                            onToast("Could not read file for hash check", true)
                                                        } else if (!VirusTotalHelper.openHashReport(context, hash)) {
                                                            onToast("No browser available to open VirusTotal", true)
                                                        }
                                                    }
                                                })
                                            }
                                            add(KyokoMenuItem("delete", "Delete", KyokoIconName.Trash, danger = true, dividerBefore = true) {
                                                pendingDelete = file
                                            })
                                        }
                                    })
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    pendingDelete?.let { file ->
        KyokoConfirmDialog(
            title = "Delete file?",
            body = "\"${Formatters.truncateName(file.name)}\" will be deleted from storage. This cannot be undone.",
            confirmLabel = "Delete",
            danger = true,
            onDismiss = { pendingDelete = null },
            onConfirm = {
                pendingDelete = null
                actions.runBusy(listOf(file.absolutePath)) {
                    target?.releaseSource?.invoke()
                    val ok = withContext(Dispatchers.IO) {
                        ContentFiles.safeDelete(file, protectedRoots()).also { deleted ->
                            if (deleted) {
                                MediaExportHelper.scan(context, listOf(file.absolutePath))
                                ContentFiles.pruneEmptyParentDir(file, protectedRoots())
                            }
                        }
                    }
                    reload++
                    actions.notifyChanged()
                    onToast(if (ok) "Deleted ${file.name}" else "Could not delete ${file.name}", !ok)
                }
            },
        )
    }
}
