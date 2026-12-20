package com.kyoko.app

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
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
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp

@OptIn(ExperimentalMaterial3Api::class, ExperimentalFoundationApi::class)
@Composable
fun LibraryScreen(vm: KyokoViewModel) {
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
                    var menuOpen by remember { mutableStateOf(false) }
                    Card(
                        shape = RoundedCornerShape(16.dp),
                        colors = CardDefaults.cardColors(
                            containerColor = if (sel) MaterialTheme.colorScheme.secondaryContainer.copy(alpha = 0.45f)
                            else MaterialTheme.colorScheme.surface
                        ),
                        modifier = Modifier
                            .fillMaxWidth()
                            .combinedClickable(
                                onClick = { if (vm.isSelectingHistory) vm.toggleHistorySelected(item.id) },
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
                                    "${item.status} • ${if (item.size > 0) fmtBytes(item.size) else "--"}",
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
                                        if (item.source.isNotBlank()) {
                                            DropdownMenuItem(
                                                text = { Text("Restore") },
                                                leadingIcon = { Icon(Icons.Default.Refresh, contentDescription = null) },
                                                onClick = { menuOpen = false; vm.addMagnetOrUrl(item.source) }
                                            )
                                            DropdownMenuItem(
                                                text = { Text("Copy magnet") },
                                                leadingIcon = { Icon(Icons.Default.ContentCopy, contentDescription = null) },
                                                onClick = {
                                                    menuOpen = false
                                                    val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                                                    cm.setPrimaryClip(ClipData.newPlainText("magnet", item.source))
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
                    Card(shape = RoundedCornerShape(16.dp), modifier = Modifier.fillMaxWidth()) {
                        Row(
                            modifier = Modifier.padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(item.name, style = MaterialTheme.typography.titleSmall, maxLines = 2, overflow = TextOverflow.Ellipsis)
                                Text(
                                    "${if (item.seeding) "Seeding" else "Stopped"} • ${fmtBytes(item.size)}",
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                            Switch(checked = item.seeding, onCheckedChange = { vm.toggleUploadSeed(item.id) })
                            if (item.magnet.isNotBlank()) {
                                IconButton(onClick = {
                                    val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                                    cm.setPrimaryClip(ClipData.newPlainText("magnet", item.magnet))
                                    vm.showMessage("Magnet copied")
                                }) {
                                    Icon(Icons.Default.ContentCopy, contentDescription = "Copy magnet")
                                }
                            }
                            IconButton(onClick = { vm.deleteUpload(item.id) }) {
                                Icon(Icons.Default.Delete, contentDescription = "Delete", tint = MaterialTheme.colorScheme.error)
                            }
                        }
                    }
                }
            }
        }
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
fun SettingsScreen(
    vm: KyokoViewModel,
    onPickDownloadFolder: () -> Unit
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
    val appBadge = (s["app_icon_badge"] as? Boolean) ?: false

    var showPeersDialog by remember { mutableStateOf(false) }
    var showLimitsDialog by remember { mutableStateOf(false) }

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
                        SettingSwitchRow("Enable DHT", enableDht) { vm.updateSetting("enable_dht", it) }
                        HorizontalDivider()
                        SettingSwitchRow("Enable Peer Exchange (PEX)", enablePex) { vm.updateSetting("enable_pex", it) }
                    }
                }
            }

            item {
                Spacer(Modifier.height(4.dp))
                Text("Android & Updates", style = MaterialTheme.typography.labelLarge, color = MaterialTheme.colorScheme.primary)
            }
            item {
                Card(shape = RoundedCornerShape(16.dp)) {
                    Column {
                        SettingSwitchRow("Keep running in background", keepBg) { vm.updateSetting("keep_running_in_background", it) }
                        HorizontalDivider()
                        SettingSwitchRow("App icon badge", appBadge) { vm.updateSetting("app_icon_badge", it) }
                        HorizontalDivider()
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(16.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.SpaceBetween
                        ) {
                            Column {
                                Text("KYOKO v1.2.0", style = MaterialTheme.typography.titleSmall)
                                Text("Native Kotlin Compose UI", style = MaterialTheme.typography.bodySmall, color = MaterialTheme.colorScheme.onSurfaceVariant)
                            }
                            Button(onClick = { vm.checkUpdates() }) { Text("Check updates") }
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
                    label = { Text("auto or 10–500") },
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
