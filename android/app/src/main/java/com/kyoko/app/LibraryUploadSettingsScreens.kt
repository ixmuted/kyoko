package com.kyoko.app

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.io.File

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun LibraryScreen(
    vm: KyokoViewModel,
    onSaveToDownloads: (String, String, String) -> Unit
) {
    val ctx = LocalContext.current
    val pal = KyokoColors
    LaunchedEffect(Unit) { vm.loadHistory() }

    Column(modifier = Modifier.fillMaxSize().background(pal.canvas)) {
        if (vm.isSelectingHistory) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(pal.sheet)
                    .padding(horizontal = 8.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = { vm.exitHistorySelect() }) {
                    Icon(Icons.Default.Close, contentDescription = "Exit selection", tint = pal.ink)
                }
                Text(
                    "${vm.selectedHistoryIds.size} selected",
                    style = MaterialTheme.typography.titleMedium,
                    color = pal.ink,
                    modifier = Modifier.weight(1f)
                )
                IconButton(onClick = { vm.toggleSelectAllHistory() }) {
                    Icon(Icons.Default.SelectAll, contentDescription = "Select all", tint = pal.inkSecondary)
                }
                IconButton(onClick = { vm.bulkDeleteHistory() }, enabled = vm.selectedHistoryIds.isNotEmpty()) {
                    Icon(Icons.Default.Delete, contentDescription = "Delete selected", tint = pal.err)
                }
            }
            Box(Modifier.fillMaxWidth().height(0.5.dp).background(pal.borderHairline))
        } else {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(start = 16.dp, end = 12.dp, top = 12.dp, bottom = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text("Library", style = MaterialTheme.typography.headlineSmall, color = pal.ink, modifier = Modifier.weight(1f))
                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(pal.surface2)
                        .clickable(enabled = vm.historyItems.isNotEmpty()) { vm.enterHistorySelect() },
                    contentAlignment = Alignment.Center
                ) {
                    Icon(
                        Icons.Default.CheckBox,
                        contentDescription = "Select items",
                        tint = if (vm.historyItems.isNotEmpty()) pal.ink else pal.inkMuted,
                        modifier = Modifier.size(18.dp)
                    )
                }
                Spacer(Modifier.width(8.dp))
                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(pal.surface2)
                        .clickable { vm.loadHistory() },
                    contentAlignment = Alignment.Center
                ) {
                    Icon(Icons.Default.Refresh, contentDescription = "Refresh", tint = pal.ink, modifier = Modifier.size(19.dp))
                }
            }
        }

        // Borderless rounded pill search field
        TextField(
            value = vm.historyQuery,
            onValueChange = { vm.loadHistory(it) },
            placeholder = { Text("Search library…", color = pal.inkMuted, fontSize = 14.sp) },
            singleLine = true,
            leadingIcon = { Icon(Icons.Default.Search, contentDescription = null, tint = pal.inkMuted, modifier = Modifier.size(19.dp)) },
            shape = RoundedCornerShape(999.dp),
            colors = TextFieldDefaults.colors(
                focusedContainerColor = pal.surface2,
                unfocusedContainerColor = pal.surface2,
                focusedIndicatorColor = Color.Transparent,
                unfocusedIndicatorColor = Color.Transparent,
                disabledIndicatorColor = Color.Transparent,
                focusedTextColor = pal.ink,
                unfocusedTextColor = pal.ink,
                cursorColor = pal.accent
            ),
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 14.dp, vertical = 6.dp)
                .heightIn(min = 46.dp)
        )

        if (vm.historyLoading && vm.historyItems.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = pal.accent, strokeWidth = 2.5.dp)
            }
        } else if (vm.historyItems.isEmpty()) {
            Box(Modifier.fillMaxSize().padding(32.dp), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(
                        modifier = Modifier.size(56.dp).clip(CircleShape).background(pal.surface2),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Default.History, contentDescription = null, tint = pal.inkMuted, modifier = Modifier.size(24.dp))
                    }
                    Spacer(Modifier.height(14.dp))
                    Text("Library is empty", style = MaterialTheme.typography.titleLarge, color = pal.ink)
                    Spacer(Modifier.height(4.dp))
                    Text("Completed and past transfers appear here.", style = MaterialTheme.typography.bodySmall, color = pal.inkMuted)
                }
            }
        } else {
            LazyColumn(
                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(vm.historyItems, key = { it.id }) { item ->
                    val sel = item.id in vm.selectedHistoryIds
                    val restoreLink = item.source.ifBlank {
                        if (item.infoHash.isNotBlank()) "magnet:?xt=urn:btih:${item.infoHash}" else ""
                    }
                    val (stLabel, stBg, stFg) = when (item.status) {
                        "complete" -> Triple("Done", pal.okSoft, pal.ok)
                        "error" -> Triple("Failed", pal.errSoft, pal.err)
                        "uploaded" -> Triple("Published", pal.activeSoft, pal.accent)
                        "added" -> Triple("Added", pal.activeSoft, pal.accent)
                        else -> Triple(item.status.replaceFirstChar { it.uppercase() }, pal.surface2, pal.inkMuted)
                    }
                    var menuOpen by remember { mutableStateOf(false) }
                    Surface(
                        shape = RoundedCornerShape(16.dp),
                        color = if (sel) pal.accentTint.copy(alpha = 0.65f) else pal.card,
                        border = BorderStroke(1.dp, if (sel) pal.accent else pal.border),
                        modifier = Modifier
                            .fillMaxWidth()
                            .animateContentSize(tween(200, easing = FastOutSlowInEasing))
                            .combinedClickable(
                                onClick = {
                                    if (vm.isSelectingHistory) vm.toggleHistorySelected(item.id)
                                    else vm.openHistoryDetails(item.id)
                                },
                                onLongClick = { if (!vm.isSelectingHistory) vm.enterHistorySelect(item.id) }
                            )
                    ) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            if (vm.isSelectingHistory) {
                                Checkbox(
                                    checked = sel,
                                    onCheckedChange = { vm.toggleHistorySelected(item.id) },
                                    colors = CheckboxDefaults.colors(checkedColor = pal.accent, checkmarkColor = Color.White),
                                    modifier = Modifier.padding(end = 10.dp).size(24.dp)
                                )
                            } else {
                                Box(
                                    modifier = Modifier.size(36.dp).clip(RoundedCornerShape(10.dp)).background(pal.surface2),
                                    contentAlignment = Alignment.Center
                                ) {
                                    Icon(
                                        imageVector = if (item.status == "error") Icons.Default.Warning else Icons.Default.CheckCircle,
                                        contentDescription = null,
                                        tint = if (item.status == "error") pal.err else if (item.status == "complete") pal.ok else pal.inkMuted,
                                        modifier = Modifier.size(18.dp)
                                    )
                                }
                                Spacer(Modifier.width(12.dp))
                            }
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    item.name,
                                    style = MaterialTheme.typography.titleSmall,
                                    color = pal.ink,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Spacer(Modifier.height(5.dp))
                                Row(
                                    verticalAlignment = Alignment.CenterVertically,
                                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                                ) {
                                    KyokoStatusPill(stLabel, stBg, stFg)
                                    Text(
                                        if (item.size > 0) fmtBytes(item.size) else "--",
                                        fontSize = 11.5.sp,
                                        fontFamily = FontFamily.Monospace,
                                        color = pal.inkMuted
                                    )
                                }
                            }
                            if (!vm.isSelectingHistory) {
                                Box {
                                    IconButton(onClick = { menuOpen = true }, modifier = Modifier.size(34.dp)) {
                                        Icon(Icons.Default.MoreVert, contentDescription = "Options", tint = pal.inkMuted, modifier = Modifier.size(19.dp))
                                    }
                                    DropdownMenu(expanded = menuOpen, onDismissRequest = { menuOpen = false }) {
                                        DropdownMenuItem(
                                            text = { Text("Transfer details") },
                                            leadingIcon = { Icon(Icons.Default.Info, contentDescription = null) },
                                            onClick = { menuOpen = false; vm.openHistoryDetails(item.id) }
                                        )
                                        if (item.savePath.isNotBlank()) {
                                            DropdownMenuItem(
                                                text = { Text("Save to Downloads") },
                                                leadingIcon = { Icon(Icons.Default.Download, contentDescription = null) },
                                                onClick = {
                                                    menuOpen = false
                                                    vm.saveToDownloads(historyId = item.id, fallbackName = item.name, onSaveToDevice = onSaveToDownloads)
                                                }
                                            )
                                        }
                                        if (restoreLink.isNotBlank()) {
                                            DropdownMenuItem(
                                                text = { Text("Restore") },
                                                leadingIcon = { Icon(Icons.Default.Refresh, contentDescription = null) },
                                                onClick = { menuOpen = false; vm.addMagnetOrUrl(restoreLink) }
                                            )
                                            DropdownMenuItem(
                                                text = { Text("Copy magnet") },
                                                leadingIcon = { Icon(Icons.Default.ContentCopy, contentDescription = null) },
                                                onClick = {
                                                    menuOpen = false
                                                    val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                                                    cm.setPrimaryClip(ClipData.newPlainText("magnet", restoreLink))
                                                    vm.showMessage("Magnet copied")
                                                }
                                            )
                                        }
                                        DropdownMenuItem(
                                            text = { Text("Delete", color = pal.err) },
                                            leadingIcon = { Icon(Icons.Default.Delete, contentDescription = null, tint = pal.err) },
                                            onClick = { menuOpen = false; vm.deleteHistoryEntry(item.id) }
                                        )
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (vm.historyDetailLoading || vm.inspectedHistory != null) {
        HistoryDetailsSheet(
            loading = vm.historyDetailLoading,
            details = vm.inspectedHistory,
            onDismiss = { vm.closeHistoryDetails() },
            onRestore = { mag ->
                vm.closeHistoryDetails()
                vm.addMagnetOrUrl(mag)
            },
            onSaveToDownloads = { det ->
                vm.saveToDownloads(historyId = det.id, fallbackName = det.name, onSaveToDevice = onSaveToDownloads)
            },
            onCopyMagnet = { mag ->
                val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("magnet", mag))
                vm.showMessage("Magnet copied")
            }
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun HistoryDetailsSheet(
    loading: Boolean,
    details: HistoryDetails?,
    onDismiss: () -> Unit,
    onRestore: (String) -> Unit,
    onSaveToDownloads: (HistoryDetails) -> Unit,
    onCopyMagnet: (String) -> Unit
) {
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .fillMaxHeight(0.82f)
                .padding(horizontal = 16.dp)
        ) {
            Text(
                details?.name ?: "Transfer details",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
            Spacer(Modifier.height(10.dp))
            if (loading || details == null) {
                Box(Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                }
            } else {
                LazyColumn(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    item {
                        DetailRow("Status", details.status.replaceFirstChar { it.uppercase() })
                        DetailRow("Size", if (details.size > 0) fmtBytes(details.size) else "--")
                        DetailRow("Category", details.category)
                        if (details.pieceLength > 0) DetailRow("Piece size", fmtBytes(details.pieceLength))
                        if (details.infoHash.isNotBlank()) DetailRow("Infohash", details.infoHash, mono = true)
                        if (details.savePath.isNotBlank()) DetailRow("Saved in", details.savePath, mono = true)
                        if (details.comment.isNotBlank()) DetailRow("Comment", details.comment)
                    }
                    item {
                        Spacer(Modifier.height(4.dp))
                        Text(
                            "Files (${details.files.size})",
                            style = MaterialTheme.typography.labelLarge,
                            color = MaterialTheme.colorScheme.primary
                        )
                    }
                    if (details.files.isEmpty()) {
                        item {
                            Text(
                                if (details.filesExist) "Payload present on disk" else "No local payload files found",
                                style = MaterialTheme.typography.bodySmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    } else {
                        items(details.files, key = { it.index }) { f ->
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Text(
                                    f.name,
                                    style = MaterialTheme.typography.bodySmall,
                                    modifier = Modifier.weight(1f),
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Spacer(Modifier.width(8.dp))
                                Text(
                                    fmtBytes(f.size),
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                    if (details.trackers.isNotEmpty()) {
                        item {
                            Spacer(Modifier.height(4.dp))
                            Text(
                                "Trackers (${details.trackers.size})",
                                style = MaterialTheme.typography.labelLarge,
                                color = MaterialTheme.colorScheme.primary
                            )
                        }
                        items(details.trackers.take(15)) { tr ->
                            Text(
                                tr,
                                style = MaterialTheme.typography.labelSmall,
                                fontFamily = FontFamily.Monospace,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                    item { Spacer(Modifier.height(12.dp)) }
                }
                Row(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 12.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    if (details.filesExist) {
                        Button(
                            onClick = { onSaveToDownloads(details) },
                            modifier = Modifier.weight(1f)
                        ) {
                            Icon(Icons.Default.Download, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Save")
                        }
                    }
                    val mag = details.magnet.ifBlank {
                        if (details.infoHash.isNotBlank()) "magnet:?xt=urn:btih:${details.infoHash}" else ""
                    }
                    if (mag.isNotBlank()) {
                        OutlinedButton(
                            onClick = { onRestore(mag) },
                            modifier = Modifier.weight(1f)
                        ) {
                            Icon(Icons.Default.Refresh, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Restore")
                        }
                        IconButton(onClick = { onCopyMagnet(mag) }) {
                            Icon(Icons.Default.ContentCopy, contentDescription = "Copy magnet")
                        }
                    }
                }
            }
        }
    }
}

@Composable
fun UploadScreen(vm: KyokoViewModel) {
    val ctx = LocalContext.current
    val pal = KyokoColors
    var showCreate by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { vm.loadUploads() }

    Column(modifier = Modifier.fillMaxSize().background(pal.canvas)) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(start = 16.dp, end = 12.dp, top = 12.dp, bottom = 8.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("Upload", style = MaterialTheme.typography.headlineSmall, color = pal.ink, modifier = Modifier.weight(1f))
            Box(
                modifier = Modifier.size(38.dp).clip(CircleShape).background(pal.surface2).clickable { showCreate = true },
                contentAlignment = Alignment.Center
            ) {
                Icon(Icons.Default.Add, contentDescription = "Create torrent", tint = pal.ink, modifier = Modifier.size(20.dp))
            }
            Spacer(Modifier.width(8.dp))
            Box(
                modifier = Modifier.size(38.dp).clip(CircleShape).background(pal.surface2).clickable { vm.loadUploads() },
                contentAlignment = Alignment.Center
            ) {
                Icon(Icons.Default.Refresh, contentDescription = "Refresh", tint = pal.ink, modifier = Modifier.size(19.dp))
            }
        }
        if (vm.uploadsLoading && vm.uploadItems.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator(color = pal.accent, strokeWidth = 2.5.dp)
            }
        } else if (vm.uploadItems.isEmpty()) {
            Box(Modifier.fillMaxSize().padding(32.dp), contentAlignment = Alignment.Center) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(
                        modifier = Modifier.size(56.dp).clip(CircleShape).background(pal.surface2),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Default.Upload, contentDescription = null, tint = pal.inkMuted, modifier = Modifier.size(24.dp))
                    }
                    Spacer(Modifier.height(14.dp))
                    Text("Nothing published yet", style = MaterialTheme.typography.titleLarge, color = pal.ink)
                    Spacer(Modifier.height(4.dp))
                    Text("Create a torrent from local files to share and seed.", style = MaterialTheme.typography.bodySmall, color = pal.inkMuted)
                    Spacer(Modifier.height(18.dp))
                    Button(
                        onClick = { showCreate = true },
                        shape = RoundedCornerShape(999.dp),
                        colors = ButtonDefaults.buttonColors(containerColor = pal.brand, contentColor = Color.White)
                    ) {
                        Icon(Icons.Default.Add, contentDescription = null, modifier = Modifier.size(16.dp))
                        Spacer(Modifier.width(6.dp))
                        Text("Create torrent", fontSize = 13.5.sp)
                    }
                }
            }
        } else {
            LazyColumn(
                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(vm.uploadItems, key = { it.id }) { item ->
                    var menuOpen by remember { mutableStateOf(false) }
                    Surface(
                        shape = RoundedCornerShape(16.dp),
                        color = pal.card,
                        border = BorderStroke(1.dp, pal.border),
                        modifier = Modifier
                            .fillMaxWidth()
                            .animateContentSize(tween(200, easing = FastOutSlowInEasing))
                            .clickable { vm.openUploadDetails(item.id) }
                    ) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Box(
                                modifier = Modifier.size(36.dp).clip(RoundedCornerShape(10.dp)).background(pal.surface2),
                                contentAlignment = Alignment.Center
                            ) {
                                Icon(
                                    imageVector = if (item.isPrivate) Icons.Default.Lock else Icons.Default.Upload,
                                    contentDescription = null,
                                    tint = if (item.seeding) pal.ok else pal.inkMuted,
                                    modifier = Modifier.size(18.dp)
                                )
                            }
                            Spacer(Modifier.width(12.dp))
                            Column(modifier = Modifier.weight(1f)) {
                                Text(item.name, style = MaterialTheme.typography.titleSmall, color = pal.ink, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                Spacer(Modifier.height(5.dp))
                                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    KyokoStatusPill(
                                        text = if (item.seeding) "Seeding" else "Idle",
                                        bg = if (item.seeding) pal.okSoft else pal.surface2,
                                        fg = if (item.seeding) pal.ok else pal.inkMuted
                                    )
                                    Text(fmtBytes(item.size), fontSize = 11.5.sp, fontFamily = FontFamily.Monospace, color = pal.inkMuted)
                                    if (item.isPrivate) {
                                        KyokoStatusPill("Private", pal.surface2, pal.inkSecondary)
                                    }
                                }
                            }
                            KyokoSwitch(checked = item.seeding, onCheckedChange = { vm.toggleUploadSeed(item.id) })
                            Box {
                                IconButton(onClick = { menuOpen = true }, modifier = Modifier.size(34.dp)) {
                                    Icon(Icons.Default.MoreVert, contentDescription = "Options", tint = pal.inkMuted, modifier = Modifier.size(19.dp))
                                }
                                DropdownMenu(expanded = menuOpen, onDismissRequest = { menuOpen = false }) {
                                    DropdownMenuItem(
                                        text = { Text("Transfer details") },
                                        leadingIcon = { Icon(Icons.Default.Info, contentDescription = null) },
                                        onClick = { menuOpen = false; vm.openUploadDetails(item.id) }
                                    )
                                    if (item.magnet.isNotBlank()) {
                                        DropdownMenuItem(
                                            text = { Text("Copy magnet") },
                                            leadingIcon = { Icon(Icons.Default.ContentCopy, contentDescription = null) },
                                            onClick = {
                                                menuOpen = false
                                                val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                                                cm.setPrimaryClip(ClipData.newPlainText("magnet", item.magnet))
                                                vm.showMessage("Magnet copied")
                                            }
                                        )
                                    }
                                    DropdownMenuItem(
                                        text = { Text(if (item.seeding) "Stop seeding" else "Seed (6h)") },
                                        leadingIcon = { Icon(if (item.seeding) Icons.Default.Pause else Icons.Default.PlayArrow, contentDescription = null) },
                                        onClick = { menuOpen = false; vm.toggleUploadSeed(item.id) }
                                    )
                                    DropdownMenuItem(
                                        text = { Text("Delete", color = pal.err) },
                                        leadingIcon = { Icon(Icons.Default.Delete, contentDescription = null, tint = pal.err) },
                                        onClick = { menuOpen = false; vm.deleteUpload(item.id) }
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (vm.uploadDetailLoading || vm.inspectedUpload != null) {
        UploadDetailsSheet(
            loading = vm.uploadDetailLoading,
            details = vm.inspectedUpload,
            onDismiss = { vm.closeUploadDetails() },
            onToggleSeed = { uid -> vm.toggleUploadSeed(uid); vm.closeUploadDetails() },
            onCopyMagnet = { mag ->
                val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("magnet", mag))
                vm.showMessage("Magnet copied")
            }
        )
    }

    if (showCreate) {
        var path by remember { mutableStateOf("") }
        var name by remember { mutableStateOf("") }
        var priv by remember { mutableStateOf(false) }
        AlertDialog(
            onDismissRequest = { showCreate = false },
            title = { Text("Create torrent") },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(
                        value = path,
                        onValueChange = { path = it },
                        label = { Text("File or folder path") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                    OutlinedTextField(
                        value = name,
                        onValueChange = { name = it },
                        label = { Text("Torrent name (optional)") },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth()
                    )
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = priv, onCheckedChange = { priv = it })
                        Text("Private torrent")
                    }
                }
            },
            confirmButton = {
                Button(
                    onClick = {
                        showCreate = false
                        vm.createTorrent(path.trim(), name.trim(), priv)
                    },
                    enabled = path.isNotBlank()
                ) { Text("Create") }
            },
            dismissButton = {
                TextButton(onClick = { showCreate = false }) { Text("Cancel") }
            }
        )
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun UploadDetailsSheet(
    loading: Boolean,
    details: UploadDetails?,
    onDismiss: () -> Unit,
    onToggleSeed: (String) -> Unit,
    onCopyMagnet: (String) -> Unit
) {
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .fillMaxHeight(0.82f)
                .padding(horizontal = 16.dp)
        ) {
            Text(
                details?.name ?: "Transfer details",
                style = MaterialTheme.typography.titleMedium,
                fontWeight = FontWeight.SemiBold,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis
            )
            Spacer(Modifier.height(10.dp))
            if (loading || details == null) {
                Box(Modifier.fillMaxWidth().padding(32.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                }
            } else {
                LazyColumn(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    item {
                        DetailRow("Status", if (details.seeding) "Seeding" else "Paused")
                        DetailRow("Privacy", if (details.isPrivate) "Private" else "Public")
                        DetailRow("Size", fmtBytes(details.size))
                        if (details.seeding) {
                            DetailRow("Upload rate", "${fmtSpeed(details.liveUlSpeed)} · ${details.livePeers} peer(s)")
                        }
                        if (details.pieceLength > 0) DetailRow("Piece size", fmtBytes(details.pieceLength))
                        if (details.infoHash.isNotBlank()) DetailRow("Infohash", details.infoHash, mono = true)
                        if (details.sourcePath.isNotBlank()) DetailRow("Source path", details.sourcePath, mono = true)
                        if (details.comment.isNotBlank()) DetailRow("Comment", details.comment)
                    }
                    item {
                        Spacer(Modifier.height(4.dp))
                        Text(
                            "Files (${details.files.size})",
                            style = MaterialTheme.typography.labelLarge,
                            color = MaterialTheme.colorScheme.primary
                        )
                    }
                    items(details.files, key = { it.index }) { f ->
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Text(
                                f.name,
                                style = MaterialTheme.typography.bodySmall,
                                modifier = Modifier.weight(1f),
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                            Spacer(Modifier.width(8.dp))
                            Text(
                                fmtBytes(f.size),
                                style = MaterialTheme.typography.labelSmall,
                                color = MaterialTheme.colorScheme.onSurfaceVariant
                            )
                        }
                    }
                    if (details.trackers.isNotEmpty()) {
                        item {
                            Spacer(Modifier.height(4.dp))
                            Text(
                                "Trackers (${details.trackers.size})",
                                style = MaterialTheme.typography.labelLarge,
                                color = MaterialTheme.colorScheme.primary
                            )
                        }
                        items(details.trackers.take(15)) { tr ->
                            Text(
                                tr,
                                style = MaterialTheme.typography.labelSmall,
                                fontFamily = FontFamily.Monospace,
                                color = MaterialTheme.colorScheme.onSurfaceVariant,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                    }
                    item { Spacer(Modifier.height(12.dp)) }
                }
                Row(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 12.dp),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    Button(
                        onClick = { onToggleSeed(details.id) },
                        modifier = Modifier.weight(1f)
                    ) {
                        Text(if (details.seeding) "Stop seeding" else "Seed (6h)")
                    }
                    if (details.magnet.isNotBlank()) {
                        OutlinedButton(
                            onClick = { onCopyMagnet(details.magnet) },
                            modifier = Modifier.weight(1f)
                        ) {
                            Icon(Icons.Default.ContentCopy, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Copy magnet")
                        }
                    }
                }
            }
        }
    }
}

@Composable
private fun DetailRow(label: String, value: String, mono: Boolean = false) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(vertical = 3.dp),
        horizontalArrangement = Arrangement.SpaceBetween,
        verticalAlignment = Alignment.Top
    ) {
        Text(
            label,
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant
        )
        Spacer(Modifier.width(12.dp))
        Text(
            value,
            style = MaterialTheme.typography.bodySmall,
            fontFamily = if (mono) FontFamily.Monospace else FontFamily.Default,
            modifier = Modifier.weight(1f),
            maxLines = 2,
            overflow = TextOverflow.Ellipsis
        )
    }
}

@Composable
fun SettingsScreen(
    vm: KyokoViewModel,
    onPickDownloadFolder: () -> Unit,
    onInstallApk: (File) -> Unit,
    onOpenExternalUrl: (String) -> Unit
) {
    val pal = KyokoColors
    val s = vm.state.settings
    val dlDir = (s["download_dir"] as? String).orEmpty()
    val theme = (s["theme"] as? String) ?: "dark"
    val maxPeers = (s["max_peers"]?.toString()) ?: "auto"
    val dlLimit = (s["dl_limit"] as? String) ?: "0"
    val ulLimit = (s["ul_limit"] as? String) ?: "0"
    val enableDht = (s["enable_dht"] as? Boolean) ?: true
    val enablePex = (s["enable_pex"] as? Boolean) ?: true
    val keepBg = (s["keep_running_in_background"] as? Boolean) ?: true
    val appBadge = (s["notify_badge"] as? Boolean) ?: false
    val sysNotif = (s["notify_browser_desktop"] as? Boolean) ?: true

    var showPeersDialog by remember { mutableStateOf(false) }
    var showLimitsDialog by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        if (vm.updateStatus == null) {
            vm.checkUpdates(silent = true)
        }
    }

    Column(modifier = Modifier.fillMaxSize().background(pal.canvas)) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 6.dp),
            verticalAlignment = Alignment.CenterVertically
        ) {
            Text("Settings", style = MaterialTheme.typography.headlineSmall, color = pal.ink)
        }
        LazyColumn(
            contentPadding = PaddingValues(horizontal = 14.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            item { SettingSectionHeader("STORAGE") }
            item {
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = pal.card,
                    border = BorderStroke(1.dp, pal.border),
                    modifier = Modifier.fillMaxWidth().clickable { onPickDownloadFolder() }
                ) {
                    Row(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("Download folder", style = MaterialTheme.typography.titleSmall, color = pal.ink)
                            Spacer(Modifier.height(2.dp))
                            Text(
                                dlDir.ifBlank { "Default app storage" },
                                fontSize = 12.sp,
                                fontFamily = FontFamily.Monospace,
                                color = pal.inkMuted,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis
                            )
                        }
                        Spacer(Modifier.width(10.dp))
                        Icon(Icons.Default.FolderOpen, contentDescription = null, tint = pal.inkMuted, modifier = Modifier.size(20.dp))
                    }
                }
            }

            item { SettingSectionHeader("APPEARANCE") }
            item {
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = pal.card,
                    border = BorderStroke(1.dp, pal.border),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(16.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Theme", style = MaterialTheme.typography.titleSmall, color = pal.ink)
                        Row(
                            modifier = Modifier
                                .clip(RoundedCornerShape(999.dp))
                                .background(pal.surface2)
                                .padding(3.dp),
                            horizontalArrangement = Arrangement.spacedBy(2.dp)
                        ) {
                            listOf("system" to "Auto", "dark" to "Dark", "light" to "Light").forEach { (k, lbl) ->
                                val sel = theme == k
                                Box(
                                    modifier = Modifier
                                        .clip(RoundedCornerShape(999.dp))
                                        .background(if (sel) pal.card else Color.Transparent)
                                        .clickable { vm.updateSetting("theme", k) }
                                        .padding(horizontal = 12.dp, vertical = 6.dp)
                                ) {
                                    Text(
                                        lbl,
                                        fontSize = 12.sp,
                                        fontWeight = if (sel) FontWeight.SemiBold else FontWeight.Medium,
                                        color = if (sel) pal.ink else pal.inkMuted
                                    )
                                }
                            }
                        }
                    }
                }
            }

            item { SettingSectionHeader("ENGINE & NETWORK") }
            item {
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = pal.card,
                    border = BorderStroke(1.dp, pal.border),
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Column {
                        Row(
                            modifier = Modifier.fillMaxWidth().clickable { showPeersDialog = true }.padding(horizontal = 16.dp, vertical = 14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text("Max peers per transfer", style = MaterialTheme.typography.titleSmall, color = pal.ink)
                                Text(maxPeers, fontSize = 12.sp, fontFamily = FontFamily.Monospace, color = pal.inkMuted)
                            }
                            Text("Edit", fontSize = 13.sp, color = pal.accent, fontWeight = FontWeight.Medium)
                        }
                        SettingDivider()
                        Row(
                            modifier = Modifier.fillMaxWidth().clickable { showLimitsDialog = true }.padding(horizontal = 16.dp, vertical = 14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text("Speed limits (DL / UL)", style = MaterialTheme.typography.titleSmall, color = pal.ink)
                                Text("$dlLimit / $ulLimit", fontSize = 12.sp, fontFamily = FontFamily.Monospace, color = pal.inkMuted)
                            }
                            Text("Edit", fontSize = 13.sp, color = pal.accent, fontWeight = FontWeight.Medium)
                        }
                        SettingDivider()
                        SettingSwitchRow("Enable DHT (on restart)", enableDht) { vm.updateSetting("enable_dht", it) }
                        SettingDivider()
                        SettingSwitchRow("Peer Exchange (PEX, on restart)", enablePex) { vm.updateSetting("enable_pex", it) }
                    }
                }
            }

            item { SettingSectionHeader("ANDROID & UPDATES") }
            item {
                val st = vm.updateStatus
                Surface(
                    shape = RoundedCornerShape(16.dp),
                    color = pal.card,
                    border = BorderStroke(1.dp, pal.border),
                    modifier = Modifier.fillMaxWidth().animateContentSize(tween(220, easing = FastOutSlowInEasing))
                ) {
                    Column {
                        SettingSwitchRow("Keep running in background", keepBg) { vm.updateSetting("keep_running_in_background", it) }
                        SettingDivider()
                        SettingSwitchRow("Transfer completion alerts", sysNotif) { vm.updateSetting("notify_browser_desktop", it) }
                        SettingDivider()
                        SettingSwitchRow("App icon badge", appBadge) { vm.updateSetting("notify_badge", it) }
                        SettingDivider()
                        Column(modifier = Modifier.fillMaxWidth().padding(16.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text("KYOKO v${st?.current ?: "1.2.0"}", style = MaterialTheme.typography.titleSmall, color = pal.ink)
                                    val sub = when {
                                        vm.checkingUpdate -> "Checking GitHub Releases…"
                                        st != null && st.hasUpdate -> "New build ready: v${st.latest}" + if (st.assetSize > 0) " (${fmtBytes(st.assetSize)})" else ""
                                        st != null -> "Up to date · Android"
                                        else -> "Android native"
                                    }
                                    Text(
                                        sub,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = if (st?.hasUpdate == true) pal.accent else pal.inkMuted
                                    )
                                }
                                TextButton(
                                    onClick = { vm.checkUpdates(silent = false) },
                                    enabled = !vm.checkingUpdate && !vm.downloadingUpdate
                                ) {
                                    Text(if (vm.checkingUpdate) "Checking…" else "Check", color = pal.accent)
                                }
                            }
                            if (st != null && st.hasUpdate) {
                                if (st.notes.isNotBlank()) {
                                    Spacer(Modifier.height(8.dp))
                                    Text(
                                        st.notes.take(280),
                                        style = MaterialTheme.typography.bodySmall,
                                        color = pal.inkSecondary,
                                        maxLines = 4,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                }
                                if (vm.downloadingUpdate) {
                                    Spacer(Modifier.height(10.dp))
                                    LinearProgressIndicator(
                                        progress = { (vm.updateProgressPct / 100f).coerceIn(0f, 1f) },
                                        color = pal.accent,
                                        trackColor = pal.surface2,
                                        modifier = Modifier.fillMaxWidth().height(3.dp).clip(RoundedCornerShape(999.dp))
                                    )
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        "Downloading update… ${vm.updateProgressPct}%",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = pal.inkMuted
                                    )
                                }
                                Spacer(Modifier.height(10.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Button(
                                        onClick = { vm.downloadAndInstallUpdate(onInstallApk, onOpenExternalUrl) },
                                        enabled = !vm.downloadingUpdate,
                                        shape = RoundedCornerShape(999.dp),
                                        colors = ButtonDefaults.buttonColors(containerColor = pal.accent, contentColor = Color.White),
                                        modifier = Modifier.weight(1f)
                                    ) {
                                        Text(
                                            when {
                                                vm.downloadingUpdate -> "Downloading ${vm.updateProgressPct}%"
                                                vm.downloadedApkFile?.isFile == true -> "Install v${st.latest}"
                                                st.assetUrl.endsWith(".apk", ignoreCase = true) -> "Download & Install v${st.latest}"
                                                else -> "Open release"
                                            }
                                        )
                                    }
                                    OutlinedButton(
                                        onClick = { onOpenExternalUrl(st.htmlUrl) },
                                        shape = RoundedCornerShape(999.dp),
                                        border = BorderStroke(1.dp, pal.border)
                                    ) {
                                        Text("Notes", color = pal.ink)
                                    }
                                }
                            }
                        }
                    }
                }
            }
            item { Spacer(Modifier.height(12.dp)) }
        }
    }

    if (showPeersDialog) {
        var valStr by remember { mutableStateOf(maxPeers) }
        AlertDialog(
            onDismissRequest = { showPeersDialog = false },
            containerColor = pal.sheet,
            title = { Text("Max peers per transfer", color = pal.ink) },
            text = {
                OutlinedTextField(
                    value = valStr,
                    onValueChange = { valStr = it },
                    label = { Text("auto or 10–140") },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth()
                )
            },
            confirmButton = {
                TextButton(onClick = {
                    showPeersDialog = false
                    vm.updateSetting("max_peers", valStr.trim().ifEmpty { "auto" })
                }) { Text("Save", color = pal.accent) }
            },
            dismissButton = { TextButton(onClick = { showPeersDialog = false }) { Text("Cancel", color = pal.inkMuted) } }
        )
    }

    if (showLimitsDialog) {
        var dl by remember { mutableStateOf(dlLimit) }
        var ul by remember { mutableStateOf(ulLimit) }
        AlertDialog(
            onDismissRequest = { showLimitsDialog = false },
            containerColor = pal.sheet,
            title = { Text("Speed limits (e.g. 0, 5M, 500K)", color = pal.ink) },
            text = {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    OutlinedTextField(value = dl, onValueChange = { dl = it }, label = { Text("Download limit") }, singleLine = true)
                    OutlinedTextField(value = ul, onValueChange = { ul = it }, label = { Text("Upload limit") }, singleLine = true)
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    showLimitsDialog = false
                    vm.updateSetting("dl_limit", dl.trim().ifEmpty { "0" })
                    vm.updateSetting("ul_limit", ul.trim().ifEmpty { "0" })
                }) { Text("Save", color = pal.accent) }
            },
            dismissButton = { TextButton(onClick = { showLimitsDialog = false }) { Text("Cancel", color = pal.inkMuted) } }
        )
    }
}

@Composable
private fun SettingSectionHeader(text: String) {
    Text(
        text = text,
        fontSize = 11.sp,
        fontWeight = FontWeight.SemiBold,
        letterSpacing = 0.8.sp,
        color = KyokoColors.inkMuted,
        modifier = Modifier.padding(start = 4.dp, top = 10.dp, bottom = 2.dp)
    )
}

@Composable
private fun SettingDivider() {
    Box(modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp).height(0.5.dp).background(KyokoColors.borderHairline))
}

@Composable
private fun SettingSwitchRow(title: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(title, style = MaterialTheme.typography.titleSmall, color = KyokoColors.ink, modifier = Modifier.weight(1f))
        KyokoSwitch(checked = checked, onCheckedChange = onCheckedChange)
    }
}
