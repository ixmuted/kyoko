package com.kyoko.app

import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.BorderStroke
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.LazyRow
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
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import org.json.JSONObject

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun WorkstationScreen(
    vm: KyokoViewModel,
    onPickTorrentFile: () -> Unit,
    onSaveToDownloads: (String, String, String) -> Unit
) {
    val ctx = LocalContext.current
    val pal = KyokoColors
    val st = vm.state
    var showAddDialog by remember { mutableStateOf(false) }
    var showSearchSheet by remember { mutableStateOf(false) }
    var showTopMenu by remember { mutableStateOf(false) }
    var showSelMenu by remember { mutableStateOf(false) }
    var renameTarget by remember { mutableStateOf<JobItem?>(null) }
    var removeTarget by remember { mutableStateOf<JobItem?>(null) }
    var showBulkRemoveConfirm by remember { mutableStateOf(false) }

    val filteredJobs = remember(st.jobs, vm.statusFilter) {
        when (vm.statusFilter) {
            "active" -> st.jobs.filter { it.status in listOf("resolving", "downloading", "syncing_drive", "packaging") }
            "queued" -> st.jobs.filter { it.status == "queued" }
            "paused" -> st.jobs.filter { it.status == "paused" }
            "complete" -> st.jobs.filter { it.status in listOf("complete", "seeding") }
            "error" -> st.jobs.filter { it.status == "error" }
            else -> st.jobs
        }
    }

    Column(modifier = Modifier.fillMaxSize().background(pal.canvas)) {
        if (vm.isSelectingJobs) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .background(pal.sheet)
                    .padding(horizontal = 8.dp, vertical = 10.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                IconButton(onClick = { vm.exitJobSelect() }) {
                    Icon(Icons.Default.Close, contentDescription = "Exit selection", tint = pal.ink)
                }
                Text(
                    "${vm.selectedJobIds.size} selected",
                    style = MaterialTheme.typography.titleMedium,
                    color = pal.ink,
                    modifier = Modifier.weight(1f)
                )
                IconButton(onClick = { vm.bulkJobAction("pause") }, enabled = vm.selectedJobIds.isNotEmpty()) {
                    Icon(Icons.Default.Pause, contentDescription = "Pause selected", tint = pal.inkSecondary)
                }
                IconButton(onClick = { vm.bulkJobAction("resume") }, enabled = vm.selectedJobIds.isNotEmpty()) {
                    Icon(Icons.Default.PlayArrow, contentDescription = "Resume selected", tint = pal.inkSecondary)
                }
                IconButton(onClick = { showBulkRemoveConfirm = true }, enabled = vm.selectedJobIds.isNotEmpty()) {
                    Icon(Icons.Default.Delete, contentDescription = "Delete selected", tint = pal.err)
                }
                Box {
                    IconButton(onClick = { showSelMenu = true }) {
                        Icon(Icons.Default.MoreVert, contentDescription = "Selection options", tint = pal.inkSecondary)
                    }
                    DropdownMenu(expanded = showSelMenu, onDismissRequest = { showSelMenu = false }) {
                        val allSelected = filteredJobs.isNotEmpty() && vm.selectedJobIds.size >= filteredJobs.size
                        DropdownMenuItem(
                            text = { Text(if (allSelected) "Deselect all" else "Select all") },
                            onClick = {
                                showSelMenu = false
                                vm.toggleSelectAllJobs(filteredJobs.map { it.id })
                            }
                        )
                    }
                }
            }
            Box(Modifier.fillMaxWidth().height(0.5.dp).background(pal.borderHairline))
        } else {
            // Minimal web-parity header with orange Kyoko circle logo
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(start = 16.dp, end = 10.dp, top = 12.dp, bottom = 8.dp),
                verticalAlignment = Alignment.CenterVertically
            ) {
                Image(
                    painter = painterResource(id = R.drawable.kyoko_logo),
                    contentDescription = "KYOKO",
                    modifier = Modifier.size(30.dp).clip(CircleShape)
                )
                Spacer(Modifier.width(10.dp))
                Text(
                    "Workstation",
                    style = MaterialTheme.typography.headlineSmall,
                    color = pal.ink,
                    modifier = Modifier.weight(1f)
                )
                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(pal.surface2)
                        .clickable { showSearchSheet = true },
                    contentAlignment = Alignment.Center
                ) {
                    Icon(Icons.Default.Search, contentDescription = "Search torrents", tint = pal.ink, modifier = Modifier.size(19.dp))
                }
                Spacer(Modifier.width(8.dp))
                Box(
                    modifier = Modifier
                        .size(38.dp)
                        .clip(CircleShape)
                        .background(pal.surface2)
                        .clickable { showAddDialog = true },
                    contentAlignment = Alignment.Center
                ) {
                    Icon(Icons.Default.Add, contentDescription = "Add transfer", tint = pal.ink, modifier = Modifier.size(20.dp))
                }
                Spacer(Modifier.width(2.dp))
                Box {
                    IconButton(onClick = { showTopMenu = true }, modifier = Modifier.size(38.dp)) {
                        Icon(Icons.Default.MoreVert, contentDescription = "Queue options", tint = pal.inkSecondary, modifier = Modifier.size(20.dp))
                    }
                    DropdownMenu(expanded = showTopMenu, onDismissRequest = { showTopMenu = false }) {
                        DropdownMenuItem(
                            text = { Text("Select items") },
                            leadingIcon = { Icon(Icons.Default.CheckBox, contentDescription = null) },
                            enabled = filteredJobs.isNotEmpty(),
                            onClick = { showTopMenu = false; vm.enterJobSelect() }
                        )
                        DropdownMenuItem(
                            text = { Text("Pause all") },
                            leadingIcon = { Icon(Icons.Default.Pause, contentDescription = null) },
                            onClick = { showTopMenu = false; vm.jobAction("pause_all", toastOk = "Paused all") }
                        )
                        DropdownMenuItem(
                            text = { Text("Resume all") },
                            leadingIcon = { Icon(Icons.Default.PlayArrow, contentDescription = null) },
                            onClick = { showTopMenu = false; vm.jobAction("resume_all", toastOk = "Resumed all") }
                        )
                        DropdownMenuItem(
                            text = { Text("Clear completed") },
                            leadingIcon = { Icon(Icons.Default.ClearAll, contentDescription = null) },
                            onClick = { showTopMenu = false; vm.jobAction("clear_finished", toastOk = "Cleared finished") }
                        )
                    }
                }
            }
        }

        // Subtle live speed & free space readout
        if (st.dlSpeed > 0L || st.ulSpeed > 0L || st.freeBytes > 0L) {
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .padding(horizontal = 16.dp, vertical = 2.dp),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically
            ) {
                Text(
                    text = "↓ ${fmtSpeed(st.dlSpeed)}  ·  ↑ ${fmtSpeed(st.ulSpeed)}",
                    fontSize = 11.5.sp,
                    fontFamily = FontFamily.Monospace,
                    color = pal.inkMuted
                )
                if (st.freeBytes > 0L) {
                    Text(
                        text = "${fmtBytes(st.freeBytes)} free",
                        fontSize = 11.5.sp,
                        fontFamily = FontFamily.Monospace,
                        color = pal.inkMuted
                    )
                }
            }
        }

        // Sleek rounded pill filter row matching web UI
        val filters = listOf(
            "all" to "All",
            "active" to "Active",
            "queued" to "Queued",
            "paused" to "Paused",
            "complete" to "Done",
            "error" to "Errors"
        )
        LazyRow(
            contentPadding = PaddingValues(horizontal = 16.dp, vertical = 10.dp),
            horizontalArrangement = Arrangement.spacedBy(8.dp)
        ) {
            items(filters) { (key, label) ->
                val sel = vm.statusFilter == key
                Box(
                    modifier = Modifier
                        .clip(RoundedCornerShape(999.dp))
                        .background(if (sel) pal.accentTint else pal.surface2)
                        .border(
                            width = 1.dp,
                            color = if (sel) pal.accent.copy(alpha = 0.45f) else Color.Transparent,
                            shape = RoundedCornerShape(999.dp)
                        )
                        .clickable { vm.statusFilter = key }
                        .padding(horizontal = 14.dp, vertical = 7.dp)
                ) {
                    Text(
                        text = label,
                        fontSize = 12.5.sp,
                        fontWeight = if (sel) FontWeight.SemiBold else FontWeight.Medium,
                        color = if (sel) pal.accent else pal.inkSecondary
                    )
                }
            }
        }

        if (filteredJobs.isEmpty()) {
            Box(
                modifier = Modifier.fillMaxSize().padding(32.dp),
                contentAlignment = Alignment.Center
            ) {
                Column(horizontalAlignment = Alignment.CenterHorizontally) {
                    Box(
                        modifier = Modifier
                            .size(56.dp)
                            .clip(CircleShape)
                            .background(pal.surface2),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(Icons.Default.Download, contentDescription = null, modifier = Modifier.size(24.dp), tint = pal.inkMuted)
                    }
                    Spacer(Modifier.height(14.dp))
                    Text(
                        if (st.jobs.isEmpty()) "No active transfers" else "No matching transfers",
                        style = MaterialTheme.typography.titleLarge,
                        color = pal.ink
                    )
                    Spacer(Modifier.height(6.dp))
                    Text(
                        "Add a magnet link, .torrent file, or search to start downloading.",
                        style = MaterialTheme.typography.bodySmall,
                        color = pal.inkMuted
                    )
                    Spacer(Modifier.height(18.dp))
                    Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                        Button(
                            onClick = { showAddDialog = true },
                            shape = RoundedCornerShape(999.dp),
                            colors = ButtonDefaults.buttonColors(containerColor = pal.brand, contentColor = Color.White)
                        ) {
                            Icon(Icons.Default.Add, contentDescription = null, modifier = Modifier.size(16.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Add transfer", fontSize = 13.5.sp)
                        }
                        OutlinedButton(
                            onClick = { showSearchSheet = true },
                            shape = RoundedCornerShape(999.dp),
                            border = BorderStroke(1.dp, pal.border)
                        ) {
                            Icon(Icons.Default.Search, contentDescription = null, modifier = Modifier.size(16.dp), tint = pal.ink)
                            Spacer(Modifier.width(6.dp))
                            Text("Search", fontSize = 13.5.sp, color = pal.ink)
                        }
                    }
                }
            }
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(horizontal = 14.dp, vertical = 2.dp),
                verticalArrangement = Arrangement.spacedBy(10.dp)
            ) {
                items(filteredJobs, key = { it.id }) { job ->
                    JobCard(
                        job = job,
                        selecting = vm.isSelectingJobs,
                        selected = job.id in vm.selectedJobIds,
                        onToggleSelect = { vm.toggleJobSelected(job.id) },
                        onLongPress = { vm.enterJobSelect(job.id) },
                        onTogglePause = {
                            val act = if (job.status in listOf("paused", "error")) "resume" else "pause"
                            vm.jobAction(act, job.id)
                        },
                        onInspect = { vm.openInspector(job.id) },
                        onSaveToDevice = {
                            vm.saveToDownloads(jobId = job.id, fallbackName = job.name, onSaveToDevice = onSaveToDownloads)
                        },
                        onCopyMagnet = {
                            val mag = job.magnet.ifBlank { job.source }
                            if (mag.isNotBlank()) {
                                val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                                cm.setPrimaryClip(ClipData.newPlainText("magnet", mag))
                                vm.showMessage("Magnet copied")
                            }
                        },
                        onRename = { renameTarget = job },
                        onToggleSequential = {
                            vm.jobAction(
                                "toggle_job_sequential",
                                job.id,
                                toastOk = if (job.sequential) "Sequential off" else "Sequential on"
                            )
                        },
                        onRemove = { removeTarget = job }
                    )
                }
                item { Spacer(Modifier.height(16.dp)) }
            }
        }
    }

    if (showAddDialog) {
        AddTransferDialog(
            onDismiss = { showAddDialog = false },
            onAddText = { txt, paused ->
                showAddDialog = false
                vm.addMagnetOrUrl(txt, paused)
            },
            onPickFile = {
                showAddDialog = false
                onPickTorrentFile()
            }
        )
    }

    if (showSearchSheet) {
        SearchSheet(
            vm = vm,
            onDismiss = { showSearchSheet = false }
        )
    }

    if (vm.inspectorLoading || vm.inspectedJob != null) {
        InspectorSheet(
            loading = vm.inspectorLoading,
            details = vm.inspectedJob,
            onDismiss = { vm.closeInspector() },
            onSaveFiles = { id, indices -> vm.updateSelectedFiles(id, indices) },
            onSaveToDownloads = { det ->
                vm.saveToDownloads(jobId = det.id, fallbackName = det.name, onSaveToDevice = onSaveToDownloads)
            },
            onCopyMagnet = { mag ->
                val cm = ctx.getSystemService(Context.CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("magnet", mag))
                vm.showMessage("Magnet copied")
            }
        )
    }

    renameTarget?.let { job ->
        var newName by remember(job.id) { mutableStateOf(job.name) }
        AlertDialog(
            onDismissRequest = { renameTarget = null },
            title = { Text("Rename transfer") },
            text = {
                OutlinedTextField(
                    value = newName,
                    onValueChange = { newName = it },
                    singleLine = true,
                    label = { Text("Name") },
                    modifier = Modifier.fillMaxWidth()
                )
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        val n = newName.trim()
                        renameTarget = null
                        if (n.isNotEmpty()) {
                            vm.jobAction("rename", job.id, JSONObject().put("name", n), toastOk = "Renamed")
                        }
                    }
                ) { Text("Save") }
            },
            dismissButton = {
                TextButton(onClick = { renameTarget = null }) { Text("Cancel") }
            }
        )
    }

    removeTarget?.let { job ->
        var deleteFiles by remember(job.id) { mutableStateOf(job.status != "complete") }
        AlertDialog(
            onDismissRequest = { removeTarget = null },
            title = { Text("Remove transfer?") },
            text = {
                Column {
                    Text(job.name, maxLines = 2, overflow = TextOverflow.Ellipsis)
                    Spacer(Modifier.height(12.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        Checkbox(checked = deleteFiles, onCheckedChange = { deleteFiles = it })
                        Text("Delete files from disk")
                    }
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        removeTarget = null
                        vm.jobAction("remove", job.id, JSONObject().put("delete_files", deleteFiles), toastOk = "Removed")
                    }
                ) { Text("Remove", color = MaterialTheme.colorScheme.error) }
            },
            dismissButton = {
                TextButton(onClick = { removeTarget = null }) { Text("Cancel") }
            }
        )
    }

    if (showBulkRemoveConfirm) {
        var deleteFiles by remember { mutableStateOf(false) }
        AlertDialog(
            onDismissRequest = { showBulkRemoveConfirm = false },
            title = { Text("Remove ${vm.selectedJobIds.size} transfer(s)?") },
            text = {
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = deleteFiles, onCheckedChange = { deleteFiles = it })
                    Text("Delete files from disk")
                }
            },
            confirmButton = {
                TextButton(
                    onClick = {
                        showBulkRemoveConfirm = false
                        vm.bulkJobAction("remove", deleteFiles = deleteFiles)
                    }
                ) { Text("Remove", color = MaterialTheme.colorScheme.error) }
            },
            dismissButton = {
                TextButton(onClick = { showBulkRemoveConfirm = false }) { Text("Cancel") }
            }
        )
    }
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
private fun JobCard(
    job: JobItem,
    selecting: Boolean,
    selected: Boolean,
    onToggleSelect: () -> Unit,
    onLongPress: () -> Unit,
    onTogglePause: () -> Unit,
    onInspect: () -> Unit,
    onSaveToDevice: () -> Unit,
    onCopyMagnet: () -> Unit,
    onRename: () -> Unit,
    onToggleSequential: () -> Unit,
    onRemove: () -> Unit
) {
    val pal = KyokoColors
    var menuExpanded by remember { mutableStateOf(false) }
    val paused = job.status in listOf("paused", "error")
    val isDone = job.status in listOf("complete", "seeding")
    val isErr = job.status == "error"
    val animProgress by animateFloatAsState(
        targetValue = (job.pct / 100f).coerceIn(0f, 1f),
        animationSpec = tween(durationMillis = 260, easing = FastOutSlowInEasing),
        label = "job_progress"
    )
    val (pillLabel, pillBg, pillFg) = when (job.status) {
        "downloading", "resolving", "syncing_drive", "packaging" -> Triple(
            job.status.replace("_", " ").replaceFirstChar { it.uppercase() },
            pal.activeSoft, pal.accent
        )
        "paused", "queued" -> Triple(
            job.status.replaceFirstChar { it.uppercase() },
            pal.warnSoft, pal.warn
        )
        "complete", "seeding" -> Triple(
            if (job.status == "seeding") "Seeding" else "Done",
            pal.okSoft, pal.ok
        )
        "error" -> Triple("Error", pal.errSoft, pal.err)
        else -> Triple(job.status.replaceFirstChar { it.uppercase() }, pal.surface2, pal.inkMuted)
    }

    Surface(
        shape = RoundedCornerShape(16.dp),
        color = if (selected) pal.accentTint.copy(alpha = 0.65f) else pal.card,
        border = BorderStroke(1.dp, if (selected) pal.accent else pal.border),
        modifier = Modifier
            .fillMaxWidth()
            .animateContentSize(tween(200, easing = FastOutSlowInEasing))
            .combinedClickable(
                onClick = { if (selecting) onToggleSelect() else onInspect() },
                onLongClick = { if (!selecting) onLongPress() }
            )
    ) {
        Column(modifier = Modifier.padding(14.dp)) {
            Row(
                verticalAlignment = Alignment.Top,
                modifier = Modifier.fillMaxWidth()
            ) {
                if (selecting) {
                    Checkbox(
                        checked = selected,
                        onCheckedChange = { onToggleSelect() },
                        colors = CheckboxDefaults.colors(checkedColor = pal.accent, checkmarkColor = Color.White),
                        modifier = Modifier.padding(end = 6.dp).size(24.dp)
                    )
                    Spacer(Modifier.width(6.dp))
                } else {
                    Box(
                        modifier = Modifier
                            .size(36.dp)
                            .clip(RoundedCornerShape(10.dp))
                            .background(pal.surface2),
                        contentAlignment = Alignment.Center
                    ) {
                        Icon(
                            imageVector = when {
                                isDone -> Icons.Default.CheckCircle
                                isErr -> Icons.Default.Warning
                                paused -> Icons.Default.Pause
                                else -> Icons.Default.Download
                            },
                            contentDescription = null,
                            tint = when {
                                isDone -> pal.ok
                                isErr -> pal.err
                                paused -> pal.warn
                                else -> pal.accent
                            },
                            modifier = Modifier.size(18.dp)
                        )
                    }
                    Spacer(Modifier.width(12.dp))
                }
                Column(modifier = Modifier.weight(1f)) {
                    Text(
                        text = job.name,
                        style = MaterialTheme.typography.titleSmall,
                        color = pal.ink,
                        fontWeight = FontWeight.Medium,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(6.dp))
                    Row(
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(8.dp)
                    ) {
                        KyokoStatusPill(pillLabel, pillBg, pillFg)
                        val sizeText = if (job.totalBytes > 0) "${fmtBytes(job.doneBytes)} / ${fmtBytes(job.totalBytes)}" else if (job.doneBytes > 0) fmtBytes(job.doneBytes) else ""
                        if (sizeText.isNotEmpty()) {
                            Text(
                                text = sizeText,
                                fontSize = 11.5.sp,
                                fontFamily = FontFamily.Monospace,
                                color = pal.inkMuted,
                                maxLines = 1
                            )
                        }
                    }
                    val speedParts = buildList {
                        if (job.dlSpeed > 0) add("↓ ${fmtSpeed(job.dlSpeed)}")
                        else if (job.ulSpeed > 0) add("↑ ${fmtSpeed(job.ulSpeed)}")
                        if (job.eta != null && job.eta > 0) add(fmtEta(job.eta))
                        if (job.peers > 0) add("${job.peers} peers")
                    }
                    if (speedParts.isNotEmpty()) {
                        Spacer(Modifier.height(4.dp))
                        Text(
                            text = speedParts.joinToString(" · "),
                            fontSize = 11.5.sp,
                            fontFamily = FontFamily.Monospace,
                            color = pal.inkSecondary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis
                        )
                    }
                }
                if (!selecting) {
                    Spacer(Modifier.width(8.dp))
                    Row(verticalAlignment = Alignment.CenterVertically) {
                        val btnBg = when {
                            isDone -> pal.surface2
                            paused -> pal.accent
                            else -> pal.accentTint
                        }
                        val btnFg = when {
                            isDone -> pal.ink
                            paused -> Color.White
                            else -> pal.accent
                        }
                        Box(
                            modifier = Modifier
                                .size(38.dp)
                                .clip(RoundedCornerShape(12.dp))
                                .background(btnBg)
                                .border(
                                    width = if (!isDone && !paused) 1.dp else 0.dp,
                                    color = if (!isDone && !paused) pal.accent.copy(alpha = 0.25f) else Color.Transparent,
                                    shape = RoundedCornerShape(12.dp)
                                )
                                .clickable { if (isDone) onSaveToDevice() else onTogglePause() },
                            contentAlignment = Alignment.Center
                        ) {
                            Icon(
                                imageVector = when {
                                    isDone -> Icons.Default.Download
                                    paused -> Icons.Default.PlayArrow
                                    else -> Icons.Default.Pause
                                },
                                contentDescription = if (isDone) "Save to Downloads" else if (paused) "Resume" else "Pause",
                                tint = btnFg,
                                modifier = Modifier.size(19.dp)
                            )
                        }
                        Box {
                            IconButton(onClick = { menuExpanded = true }, modifier = Modifier.size(34.dp)) {
                                Icon(Icons.Default.MoreVert, contentDescription = "More actions", tint = pal.inkMuted, modifier = Modifier.size(19.dp))
                            }
                            DropdownMenu(expanded = menuExpanded, onDismissRequest = { menuExpanded = false }) {
                                DropdownMenuItem(
                                    text = { Text("Transfer details") },
                                    leadingIcon = { Icon(Icons.Default.Info, contentDescription = null) },
                                    onClick = { menuExpanded = false; onInspect() }
                                )
                                if (isDone) {
                                    DropdownMenuItem(
                                        text = { Text("Save to Downloads") },
                                        leadingIcon = { Icon(Icons.Default.Download, contentDescription = null) },
                                        onClick = { menuExpanded = false; onSaveToDevice() }
                                    )
                                }
                                if (job.magnet.isNotBlank() || job.source.isNotBlank()) {
                                    DropdownMenuItem(
                                        text = { Text("Copy magnet") },
                                        leadingIcon = { Icon(Icons.Default.ContentCopy, contentDescription = null) },
                                        onClick = { menuExpanded = false; onCopyMagnet() }
                                    )
                                }
                                DropdownMenuItem(
                                    text = { Text(if (job.sequential) "Sequential: On" else "Sequential: Off") },
                                    leadingIcon = { Icon(Icons.Default.Sort, contentDescription = null) },
                                    onClick = { menuExpanded = false; onToggleSequential() }
                                )
                                DropdownMenuItem(
                                    text = { Text("Rename") },
                                    leadingIcon = { Icon(Icons.Default.Edit, contentDescription = null) },
                                    onClick = { menuExpanded = false; onRename() }
                                )
                                DropdownMenuItem(
                                    text = { Text("Remove", color = pal.err) },
                                    leadingIcon = { Icon(Icons.Default.Delete, contentDescription = null, tint = pal.err) },
                                    onClick = { menuExpanded = false; onRemove() }
                                )
                            }
                        }
                    }
                }
            }
            if (!isDone && !selecting) {
                Spacer(Modifier.height(10.dp))
                val barColor = when {
                    isErr -> pal.err
                    paused -> pal.warn
                    else -> pal.accent
                }
                if (job.status == "resolving" && job.totalBytes == 0L) {
                    LinearProgressIndicator(
                        color = barColor,
                        trackColor = pal.surface2,
                        modifier = Modifier.fillMaxWidth().height(3.dp).clip(RoundedCornerShape(999.dp))
                    )
                } else {
                    LinearProgressIndicator(
                        progress = { animProgress },
                        color = barColor,
                        trackColor = pal.surface2,
                        modifier = Modifier.fillMaxWidth().height(3.dp).clip(RoundedCornerShape(999.dp))
                    )
                }
            }
            if (job.note.isNotBlank() && isErr) {
                Spacer(Modifier.height(6.dp))
                Text(
                    text = job.note,
                    style = MaterialTheme.typography.bodySmall,
                    color = pal.err,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis
                )
            }
        }
    }
}

@Composable
private fun AddTransferDialog(
    onDismiss: () -> Unit,
    onAddText: (String, Boolean) -> Unit,
    onPickFile: () -> Unit
) {
    var input by remember { mutableStateOf("") }
    var startPaused by remember { mutableStateOf(false) }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("Add transfer") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                OutlinedTextField(
                    value = input,
                    onValueChange = { input = it },
                    label = { Text("Magnet link, infohash, or URL") },
                    minLines = 3,
                    maxLines = 5,
                    modifier = Modifier.fillMaxWidth()
                )
                Row(verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked = startPaused, onCheckedChange = { startPaused = it })
                    Text("Add paused")
                }
                OutlinedButton(
                    onClick = onPickFile,
                    modifier = Modifier.fillMaxWidth()
                ) {
                    Icon(Icons.Default.AttachFile, contentDescription = null)
                    Spacer(Modifier.width(8.dp))
                    Text("Pick .torrent file")
                }
            }
        },
        confirmButton = {
            Button(
                onClick = { onAddText(input, startPaused) },
                enabled = input.isNotBlank()
            ) {
                Text("Download")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss) { Text("Cancel") }
        }
    )
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SearchSheet(
    vm: KyokoViewModel,
    onDismiss: () -> Unit
) {
    var query by remember { mutableStateOf("") }
    ModalBottomSheet(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .fillMaxHeight(0.85f)
                .padding(horizontal = 16.dp)
        ) {
            Text("Search torrents", style = MaterialTheme.typography.titleMedium, fontWeight = FontWeight.SemiBold)
            Spacer(Modifier.height(10.dp))
            Row(
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                OutlinedTextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = { Text("Search public torrents...") },
                    singleLine = true,
                    modifier = Modifier.weight(1f)
                )
                Button(
                    onClick = { vm.searchTorrents(query) },
                    enabled = query.isNotBlank() && !vm.searching
                ) {
                    Text("Go")
                }
            }
            Spacer(Modifier.height(12.dp))
            if (vm.searching) {
                Box(Modifier.fillMaxWidth().padding(24.dp), contentAlignment = Alignment.Center) {
                    CircularProgressIndicator()
                }
            } else if (vm.searchError.isNotBlank() && vm.searchResults.isEmpty()) {
                Text(
                    vm.searchError,
                    color = MaterialTheme.colorScheme.onSurfaceVariant,
                    modifier = Modifier.padding(16.dp)
                )
            } else {
                LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    items(vm.searchResults) { item ->
                        Card(
                            shape = RoundedCornerShape(14.dp),
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Row(
                                modifier = Modifier.padding(12.dp),
                                verticalAlignment = Alignment.CenterVertically
                            ) {
                                Column(modifier = Modifier.weight(1f)) {
                                    Text(
                                        item.title,
                                        style = MaterialTheme.typography.bodyMedium,
                                        fontWeight = FontWeight.Medium,
                                        maxLines = 2,
                                        overflow = TextOverflow.Ellipsis
                                    )
                                    Spacer(Modifier.height(2.dp))
                                    Text(
                                        "${item.size} • ${item.seeders} S / ${item.leechers} L" +
                                            (if (item.source.isNotBlank()) " • ${item.source}" else ""),
                                        style = MaterialTheme.typography.bodySmall,
                                        color = MaterialTheme.colorScheme.onSurfaceVariant
                                    )
                                }
                                IconButton(
                                    onClick = { vm.addMagnetOrUrl(item.magnet) },
                                    enabled = item.magnet.isNotBlank()
                                ) {
                                    Icon(Icons.Default.Download, contentDescription = "Download")
                                }
                            }
                        }
                    }
                    item { Spacer(Modifier.height(24.dp)) }
                }
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun InspectorSheet(
    loading: Boolean,
    details: JobDetails?,
    onDismiss: () -> Unit,
    onSaveFiles: (String, List<Int>) -> Unit,
    onSaveToDownloads: (JobDetails) -> Unit,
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
                var selectedIndices by remember(details.id, details.files) {
                    mutableStateOf(details.files.filter { it.selected }.map { it.index }.toSet())
                }
                if (details.status.isNotBlank()) {
                    Text(
                        "Status: ${details.status.replaceFirstChar { it.uppercase() }}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant
                    )
                }
                if (details.infoHash.isNotBlank()) {
                    Text(
                        "Hash: ${details.infoHash}",
                        style = MaterialTheme.typography.labelSmall,
                        fontFamily = FontFamily.Monospace,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis
                    )
                }
                if (details.savePath.isNotBlank()) {
                    Text(
                        "Saved in: ${details.savePath}",
                        style = MaterialTheme.typography.bodySmall,
                        color = MaterialTheme.colorScheme.onSurfaceVariant,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis
                    )
                    Spacer(Modifier.height(8.dp))
                }
                Text(
                    "Files (${details.files.size})",
                    style = MaterialTheme.typography.labelLarge
                )
                Spacer(Modifier.height(6.dp))
                LazyColumn(
                    modifier = Modifier.weight(1f),
                    verticalArrangement = Arrangement.spacedBy(4.dp)
                ) {
                    items(details.files, key = { it.index }) { f ->
                        Row(
                            verticalAlignment = Alignment.CenterVertically,
                            modifier = Modifier.fillMaxWidth()
                        ) {
                            Checkbox(
                                checked = f.index in selectedIndices,
                                onCheckedChange = { chk ->
                                    selectedIndices = if (chk) selectedIndices + f.index else selectedIndices - f.index
                                }
                            )
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    f.name.substringAfterLast('/'),
                                    style = MaterialTheme.typography.bodySmall,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis
                                )
                                Text(
                                    "${fmtBytes(f.done)} / ${fmtBytes(f.size)}",
                                    style = MaterialTheme.typography.labelSmall,
                                    color = MaterialTheme.colorScheme.onSurfaceVariant
                                )
                            }
                        }
                    }
                    if (details.trackers.isNotEmpty()) {
                        item {
                            Spacer(Modifier.height(8.dp))
                            Text(
                                "Trackers (${details.trackers.size})",
                                style = MaterialTheme.typography.labelLarge,
                                color = MaterialTheme.colorScheme.primary
                            )
                            Spacer(Modifier.height(4.dp))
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
                }
                Spacer(Modifier.height(8.dp))
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp)
                ) {
                    if (details.status in listOf("complete", "seeding") || details.files.any { it.size > 0 && it.done >= it.size }) {
                        Button(
                            onClick = { onSaveToDownloads(details) },
                            modifier = Modifier.weight(1f)
                        ) {
                            Icon(Icons.Default.Download, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Save")
                        }
                    }
                    if (details.files.size > 1 && details.status !in listOf("complete", "seeding")) {
                        Button(
                            onClick = { onSaveFiles(details.id, selectedIndices.toList()) },
                            enabled = selectedIndices.isNotEmpty(),
                            modifier = Modifier.weight(1f)
                        ) {
                            Text("Apply selection")
                        }
                    }
                    val mag = details.magnet.ifBlank {
                        if (details.infoHash.isNotBlank()) "magnet:?xt=urn:btih:${details.infoHash}" else ""
                    }
                    if (mag.isNotBlank()) {
                        OutlinedButton(
                            onClick = { onCopyMagnet(mag) },
                            modifier = Modifier.weight(1f)
                        ) {
                            Icon(Icons.Default.ContentCopy, contentDescription = null, modifier = Modifier.size(18.dp))
                            Spacer(Modifier.width(6.dp))
                            Text("Copy magnet")
                        }
                    }
                }
                Spacer(Modifier.height(16.dp))
            }
        }
    }
}
