package com.kyoko.app.ui.screens.settings

import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import com.kyoko.app.util.Formatters
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ExperimentalLayoutApi
import androidx.compose.foundation.layout.FlowRow
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.semantics.contentDescription
import androidx.compose.ui.semantics.semantics
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.BuildConfig
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.engine.AutoCatRuleUi
import com.kyoko.app.engine.RssFeedUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.M3EToggleRow
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.PermissionHelper
import com.kyoko.app.util.StorageRoots
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

private fun dirSizeBytes(root: File?, maxFiles: Int = 5_000): Long {
    if (root == null || !root.exists()) return 0L
    if (root.isFile) return root.length()
    var total = 0L
    var seen = 0
    val stack = ArrayDeque<File>()
    stack.addLast(root)
    while (stack.isNotEmpty() && seen < maxFiles) {
        val dir = stack.removeLast()
        val children = dir.listFiles() ?: continue
        for (c in children) {
            if (seen >= maxFiles) break
            seen++
            if (c.isDirectory) stack.addLast(c) else if (c.isFile) total += c.length()
        }
    }
    return total
}

@OptIn(ExperimentalLayoutApi::class)
@Composable
fun SettingsStorageEnginePage(
    settings: AppSettingsUi,
    hasAllFilesAccess: Boolean,
    advancedMode: Boolean,
    storageUsed: Long = 0L,
    vmFree: Long = 0L,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
    onPickDownloadFolder: () -> Unit,
    onRequestAllFilesAccess: () -> Unit,
    onPollRssNow: () -> Unit,
    onNotifyToast: (String, Boolean) -> Unit = { _, _ -> },
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var appDataAndCacheBytes by remember { mutableLongStateOf(0L) }
    var cacheOnlyBytes by remember { mutableLongStateOf(0L) }
    var otherKyokoDownloadsBytes by remember { mutableLongStateOf(0L) }
    var cacheScanRev by remember { mutableIntStateOf(0) }
    var clearingCache by remember { mutableStateOf(false) }

    LaunchedEffect(settings.downloadDir, storageUsed, cacheScanRev) {
        withContext(Dispatchers.IO) {
            val stateDir = File(context.filesDir, "kyoko_state")
            val stagingDir = File(context.filesDir, "upload_staging")
            val cacheDir = context.cacheDir
            val extCacheDir = context.externalCacheDir
            val tmpZipDirs = listOfNotNull(
                File(context.filesDir, "kyoko_state/tmp_zips"),
                File(context.filesDir, "tmp_zips"),
                File(context.cacheDir, "tmp_zips"),
                extCacheDir?.let { File(it, "tmp_zips") },
            )
            val cacheSize = dirSizeBytes(cacheDir) + dirSizeBytes(extCacheDir) +
                tmpZipDirs.filter { !it.absolutePath.startsWith(cacheDir.absolutePath) && (extCacheDir == null || !it.absolutePath.startsWith(extCacheDir.absolutePath)) }
                    .sumOf { dirSizeBytes(it) }
            val dataSize = dirSizeBytes(stateDir) + dirSizeBytes(stagingDir)
            val activeCanon = runCatching { File(settings.downloadDir).canonicalPath }.getOrDefault(settings.downloadDir).trimEnd('/')
            val publicDir = StorageRoots.publicDownloadDir()
            val privateDir = StorageRoots.privateDownloadDir(context)
            val otherDirs = listOf(publicDir, privateDir).filter { d ->
                val c = runCatching { d.canonicalPath }.getOrDefault(d.absolutePath).trimEnd('/')
                c != activeCanon && d.exists()
            }
            val otherSize = otherDirs.sumOf { dirSizeBytes(it) }
            cacheOnlyBytes = cacheSize
            appDataAndCacheBytes = dataSize + dirSizeBytes(cacheDir) + dirSizeBytes(extCacheDir)
            otherKyokoDownloadsBytes = otherSize
        }
    }

    var pendingRemoval by remember { mutableStateOf<Pair<String, () -> Unit>?>(null) }
    pendingRemoval?.let { (label, remove) ->
        KyokoConfirmDialog(
            title = "Remove?",
            body = "Remove $label?",
            confirmLabel = "Remove",
            danger = true,
            onDismiss = { pendingRemoval = null },
            onConfirm = {
                pendingRemoval = null
                remove()
            },
        )
    }
    var newCategory by remember { mutableStateOf("") }
    var newRuleExt by remember { mutableStateOf("") }
    var selectedRuleCat by remember(settings.categories) {
        mutableStateOf(settings.categories.firstOrNull { it.isNotBlank() && it != "Default" } ?: "")
    }
    var newFeedUrl by remember { mutableStateOf("") }
    var maxParDraft by remember(settings.maxParallel) { mutableStateOf(settings.maxParallel.toString()) }
    var seedRatioDraft by remember(settings.seedRatio) { mutableStateOf(settings.seedRatio.toString()) }
    var maxStorageDraft by remember(settings.maxStorageLimit) { mutableStateOf(settings.maxStorageLimit) }

    val visibleCategories = remember(settings.categories) {
        settings.categories.filter { it.isNotBlank() && it != "Default" }
    }
    val visibleRules = remember(settings.autoCatRules, visibleCategories) {
        settings.autoCatRules.filter { it.ext.isNotBlank() && it.category in visibleCategories }
    }

    Column(
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        M3ESectionLabel("Storage")
        val storageCardCount = if (BuildConfig.PLAY_BUILD) 4 else 5
        val maxLimitBytes = remember(settings.maxStorageLimit) {
            SettingsValidators.parseSizeLimitBytes(settings.maxStorageLimit)
        }
        val totalKyokoBytes = storageUsed + otherKyokoDownloadsBytes + appDataAndCacheBytes
        val useLimitRing = maxLimitBytes > 0L
        val ringNumerator = if (useLimitRing) storageUsed else totalKyokoBytes
        val ringDenominator = if (useLimitRing) maxLimitBytes else (totalKyokoBytes + vmFree).coerceAtLeast(1L)
        val rawFraction = if (ringNumerator <= 0L) 0f else (ringNumerator.toFloat() / ringDenominator.toFloat()).coerceIn(0.02f, 1f)
        val animatedSweep by animateFloatAsState(
            targetValue = rawFraction * 360f,
            animationSpec = tween(durationMillis = 520),
            label = "storageRingSweep",
        )
        val pctLabel = if (ringNumerator <= 0L) "0%" else "${((ringNumerator.toDouble() / ringDenominator.toDouble()) * 100.0).toInt().coerceIn(1, 100)}%"
        val pctCaption = if (useLimitRing) {
            "of ${Formatters.formatStorageSize(maxLimitBytes)} limit"
        } else {
            "of available space"
        }
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = storageCardCount) {
                Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(16.dp),
                    ) {
                        Box(
                            modifier = Modifier.size(64.dp),
                            contentAlignment = Alignment.Center,
                        ) {
                            val ringTrack = palette.bgSurface2
                            val ringFill = when {
                                rawFraction >= 0.85f -> palette.statusDanger
                                rawFraction >= 0.65f -> palette.statusWarn
                                else -> palette.accent
                            }
                            Canvas(modifier = Modifier.size(64.dp)) {
                                val strokeW = 7.dp.toPx()
                                val inset = strokeW / 2f
                                val arcSize = Size(size.width - strokeW, size.height - strokeW)
                                drawArc(
                                    color = ringTrack,
                                    startAngle = 0f,
                                    sweepAngle = 360f,
                                    useCenter = false,
                                    topLeft = Offset(inset, inset),
                                    size = arcSize,
                                    style = Stroke(width = strokeW, cap = StrokeCap.Round),
                                )
                                if (animatedSweep > 0.5f) {
                                    drawArc(
                                        color = ringFill,
                                        startAngle = -90f,
                                        sweepAngle = animatedSweep,
                                        useCenter = false,
                                        topLeft = Offset(inset, inset),
                                        size = arcSize,
                                        style = Stroke(width = strokeW, cap = StrokeCap.Round),
                                    )
                                }
                            }
                            Text(
                                text = pctLabel,
                                style = typo.monoMetric.copy(fontWeight = FontWeight.SemiBold),
                                color = palette.inkPrimary,
                            )
                        }
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(3.dp)) {
                            Text(
                                text = "Kyoko Storage",
                                style = typo.cardTitle,
                                color = palette.inkPrimary,
                            )
                            Text(
                                text = "${Formatters.formatStorageSize(storageUsed)} downloads ($pctCaption)",
                                style = typo.bodyMedium,
                                color = palette.accent,
                            )
                            Text(
                                text = "App data & cache: ${Formatters.formatStorageSize(appDataAndCacheBytes)} • Free: ${Formatters.formatBytes(vmFree)}",
                                style = typo.caption,
                                color = palette.inkMuted,
                            )
                            if (otherKyokoDownloadsBytes > 0L) {
                                Text(
                                    text = "+ ${Formatters.formatStorageSize(otherKyokoDownloadsBytes)} in previous Kyoko folder",
                                    style = typo.caption,
                                    color = palette.statusWarn,
                                )
                            }
                        }
                    }
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text(
                            text = "Cache: ${Formatters.formatStorageSize(cacheOnlyBytes)} (safe to clear, keeps downloads)",
                            style = typo.caption,
                            color = palette.inkMuted,
                            modifier = Modifier.weight(1f),
                        )
                        M3EPillButton(
                            text = if (clearingCache) "Clearing…" else "Clear cache",
                            compact = true,
                            enabled = !clearingCache && cacheOnlyBytes > 0L,
                            onClick = {
                                clearingCache = true
                                scope.launch {
                                    withContext(Dispatchers.IO) {
                                        MediaExportHelper.cleanupTempStorage(context, maxAgeMs = 0L)
                                        context.cacheDir.listFiles()?.forEach { runCatching { it.deleteRecursively() } }
                                        context.externalCacheDir?.listFiles()?.forEach { runCatching { it.deleteRecursively() } }
                                    }
                                    clearingCache = false
                                    cacheScanRev++
                                    onNotifyToast("Cleared temporary cache", false)
                                }
                            },
                        )
                    }
                }
            }
            M3ESegmentedItem(index = 1, count = storageCardCount) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.Bottom,
                    ) {
                        M3ETextField(
                            value = maxStorageDraft,
                            onValueChange = { maxStorageDraft = it },
                            label = "Maximum storage limit (0 = Off, e.g. 10G, 50G)",
                            modifier = Modifier.weight(1f),
                        )
                        val storDirty = maxStorageDraft.trim().uppercase() != settings.maxStorageLimit.trim().uppercase()
                        M3EPillButton(
                            text = "Save",
                            primary = true,
                            compact = true,
                            enabled = storDirty,
                            onClick = {
                                val v = SettingsValidators.normalizeSizeLimit(maxStorageDraft)
                                if (v == null) {
                                    onNotifyToast("Use 0 (Off) or a valid size like 500M, 10G, or 1T", true)
                                    maxStorageDraft = settings.maxStorageLimit
                                    return@M3EPillButton
                                }
                                maxStorageDraft = v
                                onUpdate(settings.copy(maxStorageLimit = v), false)
                            },
                        )
                    }
                    val presets = listOf("10G" to "10G", "25G" to "25G", "50G" to "50G", "100G" to "100G", "0" to "Off")
                    val cur = settings.maxStorageLimit.trim().uppercase()
                    val selectedIdx = presets.indexOfFirst { (presetVal, _) ->
                        cur == presetVal || (presetVal == "0" && (cur.isEmpty() || cur == "0"))
                    }
                    M3ESegmentedControl(
                        options = presets.map { it.second },
                        selectedIndex = selectedIdx,
                        onSelect = { idx ->
                            val presetVal = presets[idx].first
                            maxStorageDraft = presetVal
                            onUpdate(settings.copy(maxStorageLimit = presetVal), false)
                        },
                    )
                }
            }
            M3ESegmentedItem(index = 2, count = storageCardCount) {
                val publicDir = remember { StorageRoots.publicDownloadDir().absolutePath }
                val privateDir = remember(context) { StorageRoots.privateDownloadDir(context).absolutePath }
                val curDir = settings.downloadDir.trimEnd('/')
                val folderModeIdx = when {
                    curDir.equals(publicDir.trimEnd('/'), ignoreCase = true) -> 0
                    curDir.equals(privateDir.trimEnd('/'), ignoreCase = true) || curDir.isBlank() -> 1
                    else -> 2
                }
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Download visibility", style = typo.cardTitle, color = palette.inkPrimary)
                    Text(
                        when (folderModeIdx) {
                            0 -> "Public (Downloads/Kyoko) — visible in your Files app and Gallery."
                            1 -> "Private — kept inside Kyoko's app folder, hidden from other apps."
                            else -> "Custom folder selected."
                        },
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    M3ESegmentedControl(
                        options = listOf("Public", "Private", "Custom"),
                        selectedIndex = folderModeIdx,
                        onSelect = { idx ->
                            when (idx) {
                                0 -> {
                                    val resolved = PermissionHelper.defaultPublicDownloadDir(context)
                                    if (resolved.absolutePath.trimEnd('/').equals(publicDir.trimEnd('/'), ignoreCase = true)) {
                                        onUpdate(settings.copy(downloadDir = publicDir), false)
                                        onNotifyToast("Switched to public Downloads/Kyoko", false)
                                    } else {
                                        onNotifyToast("Grant All files access below to download directly into public Downloads/Kyoko", true)
                                        if (!BuildConfig.PLAY_BUILD) onRequestAllFilesAccess()
                                    }
                                }
                                1 -> {
                                    File(privateDir).mkdirs()
                                    onUpdate(settings.copy(downloadDir = privateDir), false)
                                    onNotifyToast("Switched to private app folder", false)
                                }
                                else -> onPickDownloadFolder()
                            }
                        },
                    )
                }
            }
            M3EActionTile(
                title = "Download folder",
                subtitle = settings.downloadDir.ifBlank { "App downloads folder" },
                icon = KyokoIconName.FolderOpen,
                index = 3,
                count = storageCardCount,
                onClick = onPickDownloadFolder,
            )
            if (!BuildConfig.PLAY_BUILD) M3EActionTile(
                title = if (hasAllFilesAccess) "All files access granted" else "Grant all files access",
                subtitle = if (hasAllFilesAccess) "Ready to save directly to public folders" else "Optional for saving to shared Download folders",
                icon = if (hasAllFilesAccess) KyokoIconName.ShieldCheck else KyokoIconName.ShieldAlert,
                index = 4,
                count = storageCardCount,
                onClick = onRequestAllFilesAccess,
            )
        }

        M3ESectionLabel("Queue")
        val queueCardCount = if (advancedMode) 7 else 5
        M3ECardGroup {
            M3EToggleRow(
                title = "Sequential download",
                subtitle = "Download pieces in order",
                checked = settings.sequential,
                onCheckedChange = { onUpdate(settings.copy(sequential = it), false) },
                icon = KyokoIconName.ArrowUpDown,
                index = 0,
                count = queueCardCount,
            )
            M3EToggleRow(
                title = "First & last pieces first",
                subtitle = "Faster video preview",
                checked = settings.firstLastPiece,
                onCheckedChange = { onUpdate(settings.copy(firstLastPiece = it), false) },
                icon = KyokoIconName.Play,
                index = 1,
                count = queueCardCount,
            )
            M3EToggleRow(
                title = "Start paused",
                subtitle = "Review files before downloading",
                checked = settings.startPaused,
                onCheckedChange = { onUpdate(settings.copy(startPaused = it), false) },
                icon = KyokoIconName.Pause,
                index = 2,
                count = queueCardCount,
            )
            M3EToggleRow(
                title = "Auto-recheck missing files",
                subtitle = "Detect deleted or cleared files and re-download missing parts",
                checked = settings.autoRecheckMissing,
                onCheckedChange = { onUpdate(settings.copy(autoRecheckMissing = it), false) },
                icon = KyokoIconName.Refresh,
                index = 3,
                count = queueCardCount,
            )
            M3ESegmentedItem(
                index = 4,
                count = queueCardCount,
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    M3ETextField(
                        value = maxParDraft,
                        onValueChange = { maxParDraft = it },
                        label = "Max active downloads",
                        modifier = Modifier.weight(1f),
                    )
                    val maxParDirty = maxParDraft.trim() != settings.maxParallel.toString()
                    M3EPillButton(
                        text = "Save",
                        primary = true,
                        compact = true,
                        enabled = maxParDirty,
                        onClick = {
                            val v = SettingsValidators.parseParallelDownloads(maxParDraft)
                            if (v == null) {
                                maxParDraft = settings.maxParallel.toString()
                                return@M3EPillButton
                            }
                            maxParDraft = v.toString()
                            onUpdate(settings.copy(maxParallel = v), false)
                        },
                    )
                }
            }

            if (advancedMode) {
                M3ESegmentedItem(index = 5, count = queueCardCount) {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Text("ZIP compression", style = typo.cardTitle, color = palette.inkPrimary)
                        val zipModes = listOf("store", "fast", "best")
                        val zIdx = zipModes.indexOf(settings.zipCompressionLevel.lowercase()).coerceAtLeast(0)
                        M3ESegmentedControl(
                            options = listOf("Store", "Fast", "Best"),
                            selectedIndex = zIdx,
                            onSelect = { onUpdate(settings.copy(zipCompressionLevel = zipModes[it]), false) },
                        )
                    }
                }
                M3ESegmentedItem(index = 6, count = queueCardCount) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        M3ETextField(
                            value = seedRatioDraft,
                            onValueChange = { seedRatioDraft = it },
                            label = "Stop seeding at ratio (0 = unlimited)",
                            modifier = Modifier.weight(1f),
                        )
                        val seedRatioDirty = seedRatioDraft.trim() != settings.seedRatio.toString()
                        M3EPillButton(
                            text = "Save",
                            primary = true,
                            compact = true,
                            enabled = seedRatioDirty,
                            onClick = {
                                val r = SettingsValidators.parseSeedRatio(seedRatioDraft)
                                if (r == null) {
                                    seedRatioDraft = settings.seedRatio.toString()
                                    return@M3EPillButton
                                }
                                seedRatioDraft = r.toString()
                                onUpdate(settings.copy(seedRatio = r), false)
                            },
                        )
                    }
                }
            }
        }

        M3ESectionLabel("Seeding Limit")
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = 1) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    val curLabel = if (settings.seedTime <= 0) "Unlimited" else "${settings.seedTime / 60}h"
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.SpaceBetween,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        Text("Auto-stop seeding", style = typo.cardTitle, color = palette.inkPrimary)
                        Text(curLabel, style = typo.monoMetric, color = palette.accent)
                    }
                    Text(
                        "Downloads do not seed automatically (use Start seeding in Library). Published torrents and manual seeding stop after this limit.",
                        style = typo.caption,
                        color = palette.inkMuted,
                    )
                    val options = listOf(60 to "1h", 180 to "3h", 360 to "6h", 720 to "12h", 1440 to "24h", 0 to "Off")
                    val selectedIdx = options.indexOfFirst { it.first == settings.seedTime }
                    M3ESegmentedControl(
                        options = options.map { it.second },
                        selectedIndex = selectedIdx,
                        onSelect = { idx ->
                            onUpdate(settings.copy(seedTime = options[idx].first), false)
                        },
                    )
                }
            }
        }

        // Categories (empty by default, individual × removal + Clear all)
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            M3ESectionLabel("Categories")
            if (visibleCategories.size > 1) {
                Text(
                    text = "Clear all",
                    style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                    color = palette.statusDanger,
                    modifier = Modifier
                        .clip(KyokoShapes.Pill)
                        .clickable {
                            pendingRemoval = "all categories and their auto-category rules" to {
                                onUpdate(settings.copy(categories = emptyList(), autoCatRules = emptyList()), false)
                            }
                        }
                        .padding(horizontal = 8.dp, vertical = 2.dp),
                )
            }
        }
        val catCardCount = if (visibleCategories.isNotEmpty()) 2 else 1
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = catCardCount) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    M3ETextField(
                        value = newCategory,
                        onValueChange = { newCategory = it },
                        placeholder = "Add category (3–10 chars)",
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "Add",
                        primary = true,
                        compact = true,
                        enabled = newCategory.isNotBlank(),
                        onClick = {
                            val clean = SettingsValidators.normalizeCategoryName(newCategory, visibleCategories)
                            if (clean == null) {
                                newCategory = ""
                                return@M3EPillButton
                            }
                            onUpdate(settings.copy(categories = visibleCategories + clean), false)
                            if (selectedRuleCat.isBlank()) selectedRuleCat = clean
                            newCategory = ""
                        },
                    )
                }
            }
            if (visibleCategories.isNotEmpty()) {
                M3ESegmentedItem(index = 1, count = catCardCount) {
                    FlowRow(
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalArrangement = Arrangement.spacedBy(8.dp),
                    ) {
                        visibleCategories.forEach { cat ->
                            Row(
                                modifier = Modifier
                                    .clip(KyokoShapes.Pill)
                                    .background(palette.bgSurface2)
                                    .border(1.dp, palette.borderHairline, KyokoShapes.Pill)
                                    .padding(start = 12.dp, end = 4.dp, top = 4.dp, bottom = 4.dp),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(6.dp),
                            ) {
                                Text(
                                    text = cat,
                                    style = typo.caption.copy(fontWeight = FontWeight.Medium),
                                    color = palette.inkPrimary,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                                Box(
                                    modifier = Modifier
                                        .size(22.dp)
                                        .clip(CircleShape)
                                        .background(palette.circleButton)
                                        .semantics { contentDescription = "Remove $cat" }
                                        .clickable {
                                            pendingRemoval = "the category \"$cat\" and its rules" to {
                                                val nextCats = visibleCategories.filterNot { it == cat }
                                                val nextRules = settings.autoCatRules.filterNot { it.category == cat }
                                                if (selectedRuleCat == cat) selectedRuleCat = nextCats.firstOrNull() ?: ""
                                                onUpdate(settings.copy(categories = nextCats, autoCatRules = nextRules), false)
                                            }
                                        },
                                    contentAlignment = Alignment.Center,
                                ) {
                                    KyokoIcon(
                                        icon = KyokoIconName.X,
                                        size = 11.dp,
                                        tint = palette.inkSecondary,
                                    )
                                }
                            }
                        }
                    }
                }
            }
        }

        // Real working auto-categorize rules (executes directly inside Rust handle_ops::infer_category)
        if (visibleCategories.isNotEmpty()) {
            M3ESectionLabel("Auto-categorize Rules")
            val ruleCount = visibleRules.size + 1
            M3ECardGroup {
                M3ESegmentedItem(index = 0, count = ruleCount) {
                    Column(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                            M3ETextField(
                                value = newRuleExt,
                                onValueChange = { newRuleExt = it },
                                placeholder = "Extensions (e.g. mkv,mp4)",
                                modifier = Modifier.weight(1f),
                            )
                            M3EPillButton(
                                text = "Add",
                                primary = true,
                                compact = true,
                                enabled = newRuleExt.isNotBlank() && selectedRuleCat.isNotBlank(),
                                onClick = {
                                    val cleanExt = SettingsValidators.normalizeExtensions(newRuleExt)
                                    if (cleanExt == null || selectedRuleCat.isBlank()) {
                                        newRuleExt = ""
                                        return@M3EPillButton
                                    }
                                    onUpdate(
                                        settings.copy(
                                            autoCatRules = settings.autoCatRules + AutoCatRuleUi(ext = cleanExt, category = selectedRuleCat),
                                        ),
                                        false,
                                    )
                                    newRuleExt = ""
                                },
                            )
                        }
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            visibleCategories.forEach { cat ->
                                val active = selectedRuleCat == cat
                                Text(
                                    text = cat,
                                    style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                    color = if (active) palette.accent else palette.inkSecondary,
                                    modifier = Modifier
                                        .clip(KyokoShapes.Pill)
                                        .background(if (active) palette.accentTint else palette.bgSurface2)
                                        .clickable { selectedRuleCat = cat }
                                        .padding(horizontal = 10.dp, vertical = 5.dp),
                                )
                            }
                        }
                    }
                }
                visibleRules.forEachIndexed { idx, rule ->
                    M3ESegmentedItem(index = idx + 1, count = ruleCount) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            Column(modifier = Modifier.weight(1f)) {
                                Text(
                                    text = rule.ext.split(",").joinToString(", ") { ".$it" },
                                    style = typo.monoMetric,
                                    color = palette.inkPrimary,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                                Text(
                                    text = "Assign to ${rule.category}",
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                )
                            }
                            Box(
                                modifier = Modifier
                                    .size(30.dp)
                                    .clip(CircleShape)
                                    .background(palette.circleButton)
                                    .semantics { contentDescription = "Remove rule ${rule.ext}" }
                                    .clickable {
                                        pendingRemoval = "this auto-category rule" to {
                                            val nextRules = settings.autoCatRules.toMutableList().apply {
                                                val matchIdx = indexOf(rule)
                                                if (matchIdx >= 0) removeAt(matchIdx)
                                            }
                                            onUpdate(settings.copy(autoCatRules = nextRules), false)
                                        }
                                    },
                                contentAlignment = Alignment.Center,
                            ) {
                                KyokoIcon(KyokoIconName.X, size = 13.dp, tint = palette.inkSecondary)
                            }
                        }
                    }
                }
            }
        }

        M3ESectionLabel("RSS Feeds")
        val rssCardCount = settings.rssFeeds.size + if (settings.rssFeeds.isNotEmpty()) 2 else 1
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = rssCardCount) {
                Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                    M3ETextField(
                        value = newFeedUrl,
                        onValueChange = { newFeedUrl = it },
                        placeholder = "https://example.org/rss.xml",
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "Add",
                        primary = true,
                        compact = true,
                        enabled = newFeedUrl.isNotBlank(),
                        onClick = {
                            val validUrl = SettingsValidators.normalizeHttpUrl(newFeedUrl)
                            if (validUrl == null) {
                                newFeedUrl = ""
                                return@M3EPillButton
                            }
                            val feed = RssFeedUi(
                                id = "rss_${java.util.UUID.randomUUID()}",
                                url = validUrl,
                            )
                            onUpdate(settings.copy(rssFeeds = settings.rssFeeds + feed), false)
                            newFeedUrl = ""
                        },
                    )
                }
            }
            settings.rssFeeds.forEachIndexed { idx, feed ->
                M3ESegmentedItem(index = idx + 1, count = rssCardCount) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        KyokoIcon(KyokoIconName.Rss, size = 16.dp, tint = palette.inkSecondary)
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = feed.url,
                                style = typo.bodyMedium,
                                color = palette.inkPrimary,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                            if (feed.category.isNotBlank() && feed.category != "Default") {
                                Text(feed.category, style = typo.caption, color = palette.inkMuted)
                            }
                        }
                        Box(
                            modifier = Modifier
                                .size(30.dp)
                                .clip(CircleShape)
                                .background(palette.circleButton)
                                .semantics { contentDescription = "Remove RSS feed" }
                                .clickable {
                                    pendingRemoval = "this RSS feed" to {
                                        onUpdate(settings.copy(rssFeeds = settings.rssFeeds.filterNot { it.id == feed.id }), false)
                                    }
                                },
                            contentAlignment = Alignment.Center,
                        ) {
                            KyokoIcon(KyokoIconName.X, size = 13.dp, tint = palette.inkSecondary)
                        }
                    }
                }
            }
            if (settings.rssFeeds.isNotEmpty()) {
                M3EActionTile(
                    title = "Refresh RSS feeds",
                    subtitle = "Check active feeds now",
                    icon = KyokoIconName.Refresh,
                    index = settings.rssFeeds.size + 1,
                    count = rssCardCount,
                    onClick = onPollRssNow,
                )
            }
        }
    }
}
