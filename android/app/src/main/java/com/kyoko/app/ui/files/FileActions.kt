package com.kyoko.app.ui.files

import android.content.Intent
import android.net.Uri
import android.webkit.MimeTypeMap
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.FileTransfer
import com.kyoko.app.util.MediaExportHelper
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.delay
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

/** A request to save [root] somewhere else. [releaseSource] stops the torrent before originals are removed. */
data class SaveRequest(
    val key: String,
    val title: String,
    val root: File,
    val releaseSource: suspend () -> Unit = {},
)

class FileActionsState(private val scope: CoroutineScope) {
    /** key -> progress; below zero means indeterminate. Read by the cards to draw their loader. */
    val busy = mutableStateMapOf<String, Float>()
    /** Bumped after every move/delete so open sheets and library cards re-check disk immediately. */
    var revision by mutableIntStateOf(0)
        private set
    var saveRequest by mutableStateOf<SaveRequest?>(null)
        private set

    fun notifyChanged() {
        revision++
    }

    fun requestSave(request: SaveRequest) {
        if (request.key !in busy) saveRequest = request
    }

    fun clearSaveRequest() {
        saveRequest = null
    }

    var pendingZipSave by mutableStateOf<Pair<File, String>?>(null)
        private set

    fun requestSaveZip(tempZip: File, suggestedName: String) {
        val prev = pendingZipSave?.first
        if (prev != null && prev != tempZip) {
            runCatching { prev.delete() }
        }
        pendingZipSave = tempZip to suggestedName
    }

    fun clearZipSave() {
        pendingZipSave = null
    }

    /** Runs [work] with a card loader that stays up long enough to be seen. */
    fun runBusy(keys: Collection<String>, work: suspend () -> Unit) {
        val fresh = keys.filter { it !in busy }
        if (fresh.isEmpty()) return
        fresh.forEach { busy[it] = -1f }
        scope.launch {
            val started = System.currentTimeMillis()
            try {
                work()
            } finally {
                delay((450L - (System.currentTimeMillis() - started)).coerceAtLeast(0L))
                fresh.forEach { busy.remove(it) }
            }
        }
    }
}

@Composable
fun rememberFileActionsState(): FileActionsState {
    val scope = rememberCoroutineScope()
    return remember { FileActionsState(scope) }
}

/**
 * Save / Move flow using the native system picker. Must be composed once at the app root,
 * because the picker result comes back to the composable that launched it.
 */
@Composable
fun FileActionsHost(
    state: FileActionsState,
    protectedRoots: () -> List<String>,
    onToast: (String, Boolean) -> Unit,
) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var moving by remember { mutableStateOf(false) }
    var picking by remember { mutableStateOf<SaveRequest?>(null) }

    /** If [root] is a folder containing exactly one real file, unwrap it so the unrestricted single-file picker can be used. */
    fun effectiveTarget(root: File): File {
        if (root.isFile) return root
        val files = ContentFiles.listFiles(root)
        return if (files.size == 1) files[0] else root
    }

    fun runDirectToDownloads(request: SaveRequest, move: Boolean) {
        state.clearSaveRequest()
        state.busy[request.key] = 0f
        scope.launch {
            try {
                val report: (Float) -> Unit = { state.busy[request.key] = it }
                if (move) {
                    request.releaseSource()
                }
                val removed = withContext(Dispatchers.IO) {
                    FileTransfer.saveToDownloads(
                        context = context,
                        root = request.root,
                        move = move,
                        protectedRoots = protectedRoots(),
                        onProgress = report,
                    )
                }
                if (move) {
                    onToast(
                        if (removed) "Moved ${request.title} to Downloads and freed space"
                        else "Saved to Downloads, but some originals could not be deleted",
                        !removed,
                    )
                } else {
                    onToast("Saved a copy of ${request.title} to Downloads", false)
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                onToast(e.message ?: "Could not save to Downloads", true)
            } finally {
                state.busy.remove(request.key)
                if (move) state.notifyChanged()
            }
        }
    }

    fun finish(target: Uri?) {
        val request = picking
        picking = null
        if (target == null || request == null) return
        val move = moving
        val effective = effectiveTarget(request.root)
        state.busy[request.key] = 0f
        scope.launch {
            try {
                val report: (Float) -> Unit = { state.busy[request.key] = it }
                if (move) {
                    if (effective.isFile) {
                        withContext(Dispatchers.IO) {
                            FileTransfer.copyToDocument(
                                context = context,
                                source = effective,
                                target = target,
                                requireVerifiedIdentity = true,
                                onProgress = report,
                            )
                        }
                        request.releaseSource()
                        val removed = withContext(Dispatchers.IO) {
                            val ok = ContentFiles.safeDelete(effective, protectedRoots())
                            if (ok) {
                                MediaExportHelper.scan(context, listOf(effective.absolutePath))
                                ContentFiles.pruneEmptyParentDir(effective, protectedRoots())
                                if (request.root.isDirectory && request.root.exists() && !ContentFiles.hasAnyFile(request.root)) {
                                    ContentFiles.safeDelete(request.root, protectedRoots())
                                }
                            }
                            ok
                        }
                        onToast(
                            if (removed) "Moved ${request.title} and freed space"
                            else "Saved, but the original could not be deleted",
                            !removed,
                        )
                    } else {
                        withContext(Dispatchers.IO) {
                            val dest = androidx.documentfile.provider.DocumentFile.fromTreeUri(context, target)
                                ?: error("Cannot open that folder.")
                            check(dest.isDirectory && dest.canWrite()) { "Cannot write to that folder." }
                        }
                        request.releaseSource()
                        val removed = withContext(Dispatchers.IO) {
                            FileTransfer.moveToTree(context, request.root, target, protectedRoots(), report)
                        }
                        onToast(
                            if (removed) "Moved ${request.title} and freed space"
                            else "Saved, but some originals could not be deleted",
                            !removed,
                        )
                    }
                } else {
                    withContext(Dispatchers.IO) {
                        if (effective.isFile) {
                            FileTransfer.copyToDocument(
                                context = context,
                                source = effective,
                                target = target,
                                requireVerifiedIdentity = false,
                                onProgress = report,
                            )
                        } else {
                            FileTransfer.copyToTree(context, request.root, target, report)
                        }
                    }
                    onToast("Saved a copy of ${request.title}", false)
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                onToast(e.message ?: "Could not save the file", true)
            } finally {
                state.busy.remove(request.key)
                if (move) state.notifyChanged()
            }
        }
    }

    val pickDocument = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) {
        finish(it.data?.data)
    }
    val pickTree = rememberLauncherForActivityResult(ActivityResultContracts.OpenDocumentTree()) {
        finish(it)
    }

    var activeZip by remember { mutableStateOf<Pair<File, String>?>(null) }
    val pickZipDestination = rememberLauncherForActivityResult(ActivityResultContracts.StartActivityForResult()) { result ->
        val pair = activeZip
        activeZip = null
        val target = result.data?.data
        if (pair == null) return@rememberLauncherForActivityResult
        val (tempZip, suggested) = pair
        if (target == null) {
            runCatching { tempZip.delete() }
            return@rememberLauncherForActivityResult
        }
        scope.launch {
            val saved = withContext(Dispatchers.IO) {
                try {
                    FileTransfer.copyToDocument(context, tempZip, target) {}
                    true
                } catch (_: Exception) {
                    false
                } finally {
                    runCatching { tempZip.delete() }
                }
            }
            onToast(if (saved) "Saved $suggested" else "Could not save $suggested", !saved)
        }
    }

    androidx.compose.runtime.LaunchedEffect(state.pendingZipSave) {
        val pair = state.pendingZipSave ?: return@LaunchedEffect
        state.clearZipSave()
        activeZip = pair
        runCatching {
            pickZipDestination.launch(
                Intent(Intent.ACTION_CREATE_DOCUMENT)
                    .addCategory(Intent.CATEGORY_OPENABLE)
                    .setType("application/zip")
                    .putExtra(Intent.EXTRA_TITLE, pair.second),
            )
        }.onFailure {
            activeZip = null
            runCatching { pair.first.delete() }
            onToast("No file picker available", true)
        }
    }

    fun launch(request: SaveRequest, move: Boolean) {
        moving = move
        picking = request
        state.clearSaveRequest()
        val effective = effectiveTarget(request.root)
        runCatching {
            if (effective.isFile) {
                val mime = MimeTypeMap.getSingleton()
                    .getMimeTypeFromExtension(effective.extension.lowercase()) ?: "application/octet-stream"
                pickDocument.launch(
                    Intent(Intent.ACTION_CREATE_DOCUMENT)
                        .addCategory(Intent.CATEGORY_OPENABLE)
                        .setType(mime)
                        .putExtra(Intent.EXTRA_TITLE, effective.name),
                )
            } else {
                pickTree.launch(null)
            }
        }.onFailure {
            picking = null
            onToast("No file picker is available on this device", true)
        }
    }

    val request = state.saveRequest ?: return
    val isMultiFileFolder = remember(request) { !effectiveTarget(request.root).isFile }
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Dialog(onDismissRequest = { state.clearSaveRequest() }) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Text("Save to…", style = typo.sheetTitle, color = palette.inkPrimary)
            Text(
                "Move saves to your destination and deletes Kyoko's original copy once verified so no duplicate is left behind.",
                style = typo.body,
                color = palette.inkSecondary,
            )
            M3EPillButton(
                text = "Move to Downloads",
                icon = KyokoIconName.Save,
                primary = true,
                onClick = { runDirectToDownloads(request, move = true) },
                modifier = Modifier.fillMaxWidth(),
            )
            M3EPillButton(
                text = "Copy to Downloads",
                icon = KyokoIconName.Copy,
                onClick = { runDirectToDownloads(request, move = false) },
                modifier = Modifier.fillMaxWidth(),
            )
            M3EPillButton(
                text = "Move to custom folder…",
                icon = KyokoIconName.FolderOpen,
                onClick = { launch(request, move = true) },
                modifier = Modifier.fillMaxWidth(),
            )
            M3EPillButton(
                text = "Copy to custom folder…",
                icon = KyokoIconName.FolderOpen,
                onClick = { launch(request, move = false) },
                modifier = Modifier.fillMaxWidth(),
            )
            if (isMultiFileFolder) {
                Text(
                    "Note: Android's custom folder picker requires picking or creating a subfolder instead of the top-level Downloads folder.",
                    style = typo.caption,
                    color = palette.inkMuted,
                )
            }
            M3EPillButton(text = "Cancel", onClick = { state.clearSaveRequest() }, modifier = Modifier.fillMaxWidth())
        }
    }
}
