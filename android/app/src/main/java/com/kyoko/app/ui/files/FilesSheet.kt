package com.kyoko.app.ui.files

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.navigationBarsPadding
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
import com.kyoko.app.ui.media.MediaActivity
import com.kyoko.app.ui.sheets.KyokoSnapBottomSheet
import com.kyoko.app.ui.sheets.SheetSnapDetent
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.MediaKind
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

data class FilesTarget(val title: String, val root: File)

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

/** Opens media in the built-in viewer and hands everything else to the system. */
fun openFile(context: android.content.Context, file: File, siblings: List<File>, remember: Boolean): Boolean {
    val kind = ContentFiles.kindOf(file.name)
    if (kind == MediaKind.Other) return MediaExportHelper.openWith(context, file)
    val playlist = siblings.filter {
        val other = ContentFiles.kindOf(it.name)
        if (kind == MediaKind.Image) other == MediaKind.Image else other == MediaKind.Video || other == MediaKind.Audio
    }
    MediaActivity.start(context, playlist.ifEmpty { listOf(file) }, file, remember)
    return true
}

@Composable
fun FilesSheet(
    target: FilesTarget?,
    actions: FileActionsState,
    rememberPlayback: Boolean,
    protectedRoots: () -> List<String>,
    onDismiss: () -> Unit,
    onToast: (String, Boolean) -> Unit,
) {
    val context = LocalContext.current
    var files by remember(target) { mutableStateOf<List<File>?>(null) }
    var reload by remember { mutableIntStateOf(0) }
    var pendingDelete by remember { mutableStateOf<File?>(null) }

    LaunchedEffect(target, reload, actions.busy.size) {
        val root = target?.root ?: return@LaunchedEffect
        files = withContext(Dispatchers.IO) { ContentFiles.listFiles(root) }
    }

    KyokoSnapBottomSheet(visible = target != null, initialDetent = SheetSnapDetent.LARGE, onDismiss = onDismiss) { _, _ ->
        val current = target ?: return@KyokoSnapBottomSheet
        val palette = KyokoTheme.palette
        val typo = KyokoTheme.typo
        val list = files
        Column(modifier = Modifier.fillMaxSize().navigationBarsPadding()) {
            Column(modifier = Modifier.padding(horizontal = 16.dp, vertical = 8.dp)) {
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
                                onClick = {
                                    if (!openFile(context, file, list, rememberPlayback)) onToast("No app can open this file", true)
                                },
                            ) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(12.dp),
                                ) {
                                    Box(
                                        Modifier.size(36.dp).clip(RoundedCornerShape(12.dp)).background(palette.bgSurface2),
                                        contentAlignment = Alignment.Center,
                                    ) {
                                        KyokoIcon(iconFor(file.name), size = 18.dp, tint = palette.accent)
                                    }
                                    Column(Modifier.weight(1f)) {
                                        Text(file.name, style = typo.bodyMedium, color = palette.inkPrimary, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                        Text(Formatters.formatBytes(file.length()), style = typo.monoMetric, color = palette.inkMuted)
                                    }
                                    KebabButton(items = {
                                        val media = ContentFiles.kindOf(file.name) != MediaKind.Other
                                        listOf(
                                            KyokoMenuItem("open", if (media) "Play / view" else "Open", if (media) KyokoIconName.Play else KyokoIconName.FolderOpen) {
                                                if (!openFile(context, file, list, rememberPlayback)) onToast("No app can open this file", true)
                                            },
                                            KyokoMenuItem("save", "Save to…", KyokoIconName.Save) {
                                                actions.requestSave(SaveRequest(key, file.name, file))
                                            },
                                            KyokoMenuItem("share", "Share", KyokoIconName.UploadDrop) {
                                                if (!MediaExportHelper.shareFileOrFolder(context, key)) onToast("Cannot share this file", true)
                                            },
                                            KyokoMenuItem("with", "Open with…", KyokoIconName.Link) {
                                                if (!MediaExportHelper.openWith(context, file)) onToast("No app can open this file", true)
                                            },
                                            KyokoMenuItem("delete", "Delete", KyokoIconName.Trash, danger = true, dividerBefore = true) {
                                                pendingDelete = file
                                            },
                                        )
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
                    val ok = withContext(Dispatchers.IO) {
                        ContentFiles.safeDelete(file, protectedRoots()).also {
                            MediaExportHelper.scan(context, listOf(file.absolutePath))
                        }
                    }
                    reload++
                    onToast(if (ok) "Deleted ${file.name}" else "Could not delete ${file.name}", !ok)
                }
            },
        )
    }
}
