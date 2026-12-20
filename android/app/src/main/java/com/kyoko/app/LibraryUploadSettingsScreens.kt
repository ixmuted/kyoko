package com.kyoko.app

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import java.io.File

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun LibraryScreen(
    vm: KyokoViewModel,
    onSaveToDownloads: (String, String, String) -> Unit
) {
    val ctx = LocalContext.current
    LaunchedEffect(Unit) { vm.loadHistory() }

    Column(modifier = Modifier.fillMaxSize()) {
        if (vm.isSelectingHistory) {
            TopAppBar(
                navigationIcon = {
                    IconButton(onClick = { vm.exitHistorySelect() }) {
                        Icon(Icons.Default.Close, contentDescription = "Exit selection")
                    }
                },
                title = { Text("${vm.selectedHistoryIds.size} selected") },
                actions = {
                    IconButton(onClick = { vm.toggleSelectAllHistory() }) {
                        Icon(Icons.Default.SelectAll, contentDescription = "Select all")
                    }
                    IconButton(
                        onClick = { vm.bulkDeleteHistory() },
                        enabled = vm.selectedHistoryIds.isNotEmpty()
                    ) {
                        Icon(Icons.Default.Delete, contentDescription = "Delete selected", tint = MaterialTheme.colorScheme.error)
                    }
                }
            )
        } else {
            TopAppBar(
                title = { Text("Library", fontWeight = FontWeight.SemiBold) },
                actions = {
                    IconButton(onClick = { vm.enterHistorySelect() }, enabled = vm.historyItems.isNotEmpty()) {
                        Icon(Icons.Default.CheckBox, contentDescription = "Select items")
                    }
                    IconButton(onClick = { vm.loadHistory() }) {
                        Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                    }
                }
            )
        }

        OutlinedTextField(
            value = vm.historyQuery,
            onValueChange = { vm.loadHistory(it) },
            placeholder = { Text("Filter library...") },
            singleLine = true,
            leadingIcon = { Icon(Icons.Default.Search, contentDescription = null) },
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 12.dp, vertical = 6.dp)
        )

        if (vm.historyLoading && vm.historyItems.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                CircularProgressIndicator()
            }
        } else if (vm.historyItems.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("Library is empty", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        } else {
            LazyColumn(
                contentPadding = PaddingValues(12.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(vm.historyItems, key = { it.id }) { item ->
                    val sel = item.id in vm.selectedHistoryIds
                    val restoreLink = item.source.ifBlank {
                        if (item.infoHash.isNotBlank()) "magnet:?xt=urn:btih:${item.infoHash}" else ""
                    }
                    var menuOpen by remember { mutableStateOf(false) }
                    Card(
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (sel) MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.45f)
                            else MaterialTheme.colorScheme.surface
                        ),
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
                                    modifier = Modifier.padding(end = 8.dp)
                                )
                            }
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    item.name,
                                    style = MaterialTheme.typography.titleSmall,
                                    maxLines = 2,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Spacer(Modifier.height(2.dp))
                                Text(
                                    "${item.status.replaceFirstChar { it.uppercase() }} • ${if (item.size > 0) fmtBytes(item.size) else "--"}",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            if (!vm.isSelectingHistory) {
                                Box {
                                    IconButton(onClick = { menuOpen = true }) {
                                        Icon(Icons.Default.MoreVert, contentDescription = "Options")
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
                                            text = { Text("Delete", color = MaterialTheme.colorScheme.error) },
                                            leadingIcon = { Icon(Icons.Default.Delete, contentDescription = null, tint = MaterialTheme.colorScheme.error) },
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

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun UploadScreen(vm: KyokoViewModel) {
    val ctx = LocalContext.current
    var showCreate by remember { mutableStateOf(false) }
    LaunchedEffect(Unit) { vm.loadUploads() }

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(
            title = { Text("Upload & Seed", fontWeight = FontWeight.SemiBold) },
            actions = {
                IconButton(onClick = { showCreate = true }) {
                    Icon(Icons.Default.Add, contentDescription = "Create torrent")
                }
                IconButton(onClick = { vm.loadUploads() }) {
                    Icon(Icons.Default.Refresh, contentDescription = "Refresh")
                }
            }
        )
        if (vm.uploadsLoading && vm.uploadItems.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) { CircularProgressIndicator() }
        } else if (vm.uploadItems.isEmpty()) {
            Box(Modifier.fillMaxSize(), contentAlignment = Alignment.Center) {
                Text("No created or seeded torrents yet", color = MaterialTheme.colorScheme.onSurfaceVariant)
            }
        } else {
            LazyColumn(
                contentPadding = PaddingValues(12.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(vm.uploadItems, key = { it.id }) { item ->
                    var menuOpen by remember { mutableStateOf(false) }
                    Card(
                        shape = RoundedCornerShape(16.dp),
                        onClick = { vm.openUploadDetails(item.id) },
                        modifier = Modifier
                            .fillMaxWidth()
                            .animateContentSize(tween(200, easing = FastOutSlowInEasing))
                    ) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(item.name, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                Text(
                                    "${if (item.seeding) "Seeding" else "Stopped"} • ${fmtBytes(item.size)}" + if (item.isPrivate) " • Private" else "",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            Switch(checked = item.seeding, onCheckedChange = { vm.toggleUploadSeed(item.id) })
                            Box {
                                IconButton(onClick = { menuOpen = true }) {
                                    Icon(Icons.Default.MoreVert, contentDescription = "Options")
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
                                        text = { Text("Delete", color = MaterialTheme.colorScheme.error) },
                                        leadingIcon = { Icon(Icons.Default.Delete, contentDescription = null, tint = MaterialTheme.colorScheme.error) },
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

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(
    vm: KyokoViewModel,
    onPickDownloadFolder: () -> Unit,
    onInstallApk: (File) -> Unit,
    onOpenExternalUrl: (String) -> Unit
) {
    val s = vm.state.settings
    val dlDir = (s["download_dir"] as? String).orEmpty()
    val theme = (s["theme"] as? String) ?: "system"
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

    Column(modifier = Modifier.fillMaxSize()) {
        TopAppBar(title = { Text("Settings", fontWeight = FontWeight.SemiBold) })
        LazyColumn(
            contentPadding = PaddingValues(16.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp)
        ) {
            item {
                Text("Storage", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
            item {
                Card(shape = RoundedCornerShape(16.dp), onClick = onPickDownloadFolder) {
                    Row(modifier = Modifier.fillMaxWidth().padding(16.dp), verticalAlignment = Alignment.CenterVertically) {
                        Column(modifier = Modifier.weight(1f)) {
                            Text("Download folder", style = MaterialTheme.typography.titleSmall)
                            Text(dlDir.ifBlank { "Default app storage" }, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant, maxLines = 2, overflow = TextOverflow.Ellipsis)
                        }
                        Icon(Icons.Default.FolderOpen, contentDescription = null)
                    }
                }
            }

            item {
                Spacer(Modifier.height(4.dp))
                Text("Appearance", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
            item {
                Card(shape = RoundedCornerShape(16.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth().padding(16.dp),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically
                    ) {
                        Text("Theme", style = MaterialTheme.typography.titleSmall)
                        Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            listOf("system" to "Auto", "dark" to "Dark", "light" to "Light").forEach { (k, lbl) ->
                                FilterChip(
                                    selected = theme == k,
                                    onClick = { vm.updateSetting("theme", k) },
                                    label = { Text(lbl) }
                                )
                            }
                        }
                    }
                }
            }

            item {
                Spacer(Modifier.height(4.dp))
                Text("Engine & Network", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
            item {
                Card(shape = RoundedCornerShape(16.dp)) {
                    Column {
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text("Max peers per transfer", style = MaterialTheme.typography.titleSmall)
                                Text(maxPeers, style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            TextButton(onClick = { showPeersDialog = true }) { Text("Edit") }
                        }
                        HorizontalDivider()
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(Modifier.weight(1f)) {
                                Text("Speed limits (DL / UL)", style = MaterialTheme.typography.titleSmall)
                                Text("$dlLimit / $ulLimit", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            TextButton(onClick = { showLimitsDialog = true }) { Text("Edit") }
                        }
                        HorizontalDivider()
                        SettingSwitchRow("Enable DHT (applies on restart)", enableDht) { vm.updateSetting("enable_dht", it) }
                        HorizontalDivider()
                        SettingSwitchRow("Enable Peer Exchange (PEX, on restart)", enablePex) { vm.updateSetting("enable_pex", it) }
                    }
                }
            }

            item {
                Spacer(Modifier.height(4.dp))
                Text("Android & Updates", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
            item {
                val st = vm.updateStatus
                Card(
                    shape = RoundedCornerShape(16.dp),
                    modifier = Modifier.animateContentSize(tween(220, easing = FastOutSlowInEasing))
                ) {
                    Column {
                        SettingSwitchRow("Keep running in background", keepBg) { vm.updateSetting("keep_running_in_background", it) }
                        HorizontalDivider()
                        SettingSwitchRow("Transfer completion notifications", sysNotif) { vm.updateSetting("notify_browser_desktop", it) }
                        HorizontalDivider()
                        SettingSwitchRow("App icon badge", appBadge) { vm.updateSetting("notify_badge", it) }
                        HorizontalDivider()
                        Column(modifier = Modifier.fillMaxWidth().padding(16.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.SpaceBetween
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text("KYOKO v${st?.current ?: "1.2.0"}", style = MaterialTheme.typography.titleSmall)
                                    val sub = when {
                                        vm.checkingUpdate -> "Checking GitHub Releases…"
                                        st != null && st.hasUpdate -> "New build ready: v${st.latest}" + if (st.assetSize > 0) " (${fmtBytes(st.assetSize)})" else ""
                                        st != null -> "Up to date · Android Compose"
                                        else -> "Native Kotlin Compose UI"
                                    }
                                    Text(
                                        sub,
                                        style = MaterialTheme.typography.bodySmall,
                                        color = if (st?.hasUpdate == true) MaterialTheme.colorScheme.primary else MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                                TextButton(
                                    onClick = { vm.checkUpdates(silent = false) },
                                    enabled = !vm.checkingUpdate && !vm.downloadingUpdate
                                ) {
                                    Text(if (vm.checkingUpdate) "Checking…" else "Check")
                                }
                            }
                            if (st != null && st.hasUpdate) {
                                if (st.notes.isNotBlank()) {
                                    Spacer(Modifier.height(8.dp))
                                    Text(
                                        st.notes.take(280),
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                                        maxLines = 4,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                }
                                if (vm.downloadingUpdate) {
                                    Spacer(Modifier.height(10.dp))
                                    LinearProgressIndicator(
                                        progress = { (vm.updateProgressPct / 100f).coerceIn(0f, 1f) },
                                        modifier = Modifier.fillMaxWidth().height(4.dp)
                                    )
                                    Spacer(Modifier.height(4.dp))
                                    Text(
                                        "Downloading update… ${vm.updateProgressPct}%",
                                        style = MaterialTheme.typography.labelSmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                                Spacer(Modifier.height(10.dp))
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Button(
                                        onClick = { vm.downloadAndInstallUpdate(onInstallApk, onOpenExternalUrl) },
                                        enabled = !vm.downloadingUpdate,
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
                                    OutlinedButton(onClick = { onOpenExternalUrl(st.htmlUrl) }) {
                                        Text("Notes")
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    if (showPeersDialog) {
        var valStr by remember { mutableStateOf(maxPeers) }
        AlertDialog(
            onDismissRequest = { showPeersDialog = false },
            title = { Text("Max peers per transfer") },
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
                }) { Text("Save") }
            },
            dismissButton = { TextButton(onClick = { showPeersDialog = false }) { Text("Cancel") } }
        )
    }

    if (showLimitsDialog) {
        var dl by remember { mutableStateOf(dlLimit) }
        var ul by remember { mutableStateOf(ulLimit) }
        AlertDialog(
            onDismissRequest = { showLimitsDialog = false },
            title = { Text("Speed limits (e.g. 0, 5M, 500K)") },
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
                }) { Text("Save") }
            },
            dismissButton = { TextButton(onClick = { showLimitsDialog = false }) { Text("Cancel") } }
        )
    }
}

@Composable
private fun SettingSwitchRow(title: String, checked: Boolean, onCheckedChange: (Boolean) -> Unit) {
    Row(
        modifier = Modifier.fillMaxWidth().padding(horizontal = 16.dp, vertical = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween
    ) {
        Text(title, style = MaterialTheme.typography.titleSmall, modifier = Modifier.weight(1f))
        Switch(checked = checked, onCheckedChange = onCheckedChange)
    }
}
