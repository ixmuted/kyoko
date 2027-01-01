package com.kyoko.app.ui.screens.settings

import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.animateContentSize
import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.LinearEasing
import androidx.compose.animation.core.RepeatMode
import androidx.compose.animation.core.Spring
import androidx.compose.animation.core.animateFloat
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.infiniteRepeatable
import androidx.compose.animation.core.rememberInfiniteTransition
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.tween
import androidx.compose.animation.expandVertically
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.shrinkVertically
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.foundation.Canvas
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
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.graphicsLayer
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
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.PermissionHelper
import com.kyoko.app.util.StorageRoots
import androidx.compose.ui.platform.LocalView
import com.kyoko.app.ui.components.LocalKyokoHapticsEnabled
import com.kyoko.app.util.HapticsHelper
import com.kyoko.app.util.RssFeedVerifier
import kotlinx.coroutines.launch
import java.io.File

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
    onPollRssNow: suspend () -> Unit,
    onNotifyToast: (String, Boolean) -> Unit = { _, _ -> },
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val focusManager = LocalFocusManager.current
    val keyboardController = LocalSoftwareKeyboardController.current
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
    var pollingRss by remember { mutableStateOf(false) }
    var verifyingRss by remember { mutableStateOf(false) }
    var rssError by remember { mutableStateOf<String?>(null) }
    var showRssOptions by remember { mutableStateOf(false) }
    var newFeedFilter by remember { mutableStateOf("") }
    var newFeedCategory by remember { mutableStateOf("Default") }
    val hapticsEnabled = LocalKyokoHapticsEnabled.current
    val hostView = LocalView.current
    val scope = rememberCoroutineScope()
    var maxParDraft by remember(settings.maxParallel) { mutableStateOf(settings.maxParallel.toString()) }
    var seedRatioDraft by remember(settings.seedRatio) { mutableStateOf(settings.seedRatio.toString()) }
    var maxStorageDraft by remember(settings.maxStorageLimit) { mutableStateOf(SettingsValidators.formatSizeDisplay(settings.maxStorageLimit)) }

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
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = storageCardCount) {
                KyokoStorageOverviewCard(
                    downloadDir = settings.downloadDir,
                    maxStorageLimit = settings.maxStorageLimit,
                    storageUsed = storageUsed,
                    vmFree = vmFree,
                    onNotifyToast = onNotifyToast,
                )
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
                            label = "Storage limit (0 = Off, e.g. 10 GB)",
                            modifier = Modifier.weight(1f),
                        )
                        val storDirty = maxStorageDraft.trim().uppercase() != SettingsValidators.formatSizeDisplay(settings.maxStorageLimit).uppercase()
                        val maxAllowedBytes = if (vmFree > 0L) vmFree + storageUsed else 0L
                        M3EPillButton(
                            text = "Save",
                            primary = true,
                            compact = true,
                            enabled = storDirty,
                            onClick = {
                                val v = SettingsValidators.normalizeSizeLimit(maxStorageDraft)
                                if (v == null) {
                                    onNotifyToast("Use 0 (Off) or a valid size like 500 MB, 10 GB, or 1 TB", true)
                                    maxStorageDraft = SettingsValidators.formatSizeDisplay(settings.maxStorageLimit)
                                    return@M3EPillButton
                                }
                                val reqBytes = if (v == "0") 0L else SettingsValidators.parseSizeLimitBytes(v)
                                if (maxAllowedBytes > 0L && reqBytes > maxAllowedBytes) {
                                    onNotifyToast("Limit exceeds available storage (${Formatters.formatBytes(maxAllowedBytes)})", true)
                                    maxStorageDraft = SettingsValidators.formatSizeDisplay(settings.maxStorageLimit)
                                    return@M3EPillButton
                                }
                                val curNorm = settings.maxStorageLimit.trim().uppercase().let { if (it.isEmpty()) "0" else it }
                                if (v.uppercase() == curNorm) {
                                    maxStorageDraft = SettingsValidators.formatSizeDisplay(v)
                                } else {
                                    onUpdate(settings.copy(maxStorageLimit = v), false)
                                }
                            },
                        )
                    }
                    val presets = listOf("10G" to "10 GB", "25G" to "25 GB", "50G" to "50 GB", "100G" to "100 GB", "0" to "Off")
                    val cur = settings.maxStorageLimit.trim().uppercase()
                    val selectedIdx = presets.indexOfFirst { (presetVal, _) ->
                        cur == presetVal || (presetVal == "0" && (cur.isEmpty() || cur == "0"))
                    }
                    val maxAllowedBytes = if (vmFree > 0L) vmFree + storageUsed else 0L
                    M3ESegmentedControl(
                        options = presets.map { it.second },
                        selectedIndex = selectedIdx,
                        onSelect = { idx ->
                            val presetVal = presets[idx].first
                            val reqBytes = if (presetVal == "0") 0L else SettingsValidators.parseSizeLimitBytes(presetVal)
                            if (maxAllowedBytes > 0L && reqBytes > maxAllowedBytes) {
                                onNotifyToast("Limit exceeds available storage (${Formatters.formatBytes(maxAllowedBytes)})", true)
                                return@M3ESegmentedControl
                            }
                            val curNorm = settings.maxStorageLimit.trim().uppercase().let { if (it.isEmpty()) "0" else it }
                            if (presetVal.uppercase() == curNorm) {
                                maxStorageDraft = SettingsValidators.formatSizeDisplay(presetVal)
                            } else {
                                onUpdate(settings.copy(maxStorageLimit = presetVal), false)
                            }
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
                            0 -> "Public: Downloads/Kyoko, visible in Files & Gallery."
                            1 -> "Private: inside Kyoko, hidden from other apps."
                            else -> "Custom download folder."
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
                        val zipModes = listOf("store", "fast", "balanced", "max")
                        val normZip = when (settings.zipCompressionLevel.lowercase()) {
                            "best" -> "max"
                            else -> settings.zipCompressionLevel.lowercase()
                        }
                        val zIdx = zipModes.indexOf(normZip).coerceAtLeast(0)
                        M3ESegmentedControl(
                            options = listOf("Store", "Fast", "Balanced", "Max"),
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
        M3ECardGroup(
            modifier = Modifier.animateContentSize(
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMediumLow,
                ),
            ),
        ) {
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
                            focusManager.clearFocus()
                            keyboardController?.hide()
                        },
                    )
                }
            }
            AnimatedVisibility(
                visible = visibleCategories.isNotEmpty(),
                enter = fadeIn(tween(220)) + expandVertically(
                    animationSpec = spring(
                        dampingRatio = Spring.DampingRatioNoBouncy,
                        stiffness = Spring.StiffnessMediumLow,
                    ),
                ),
                exit = fadeOut(tween(150)) + shrinkVertically(tween(200)),
            ) {
                M3ESegmentedItem(index = 1, count = 2) {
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
        AnimatedVisibility(
            visible = visibleCategories.isNotEmpty(),
            enter = fadeIn(tween(240)) + expandVertically(
                animationSpec = spring(
                    dampingRatio = Spring.DampingRatioNoBouncy,
                    stiffness = Spring.StiffnessMediumLow,
                ),
            ),
            exit = fadeOut(tween(150)) + shrinkVertically(tween(200)),
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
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
        }

        M3ESectionLabel("RSS Feeds")
        val hasFeeds = settings.rssFeeds.isNotEmpty()
        val rssCardCount = settings.rssFeeds.size + if (hasFeeds) 3 else 1
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = rssCardCount) {
                Column {
                    Row(horizontalArrangement = Arrangement.spacedBy(8.dp), verticalAlignment = Alignment.CenterVertically) {
                        M3ETextField(
                            value = newFeedUrl,
                            onValueChange = {
                                newFeedUrl = it
                                if (rssError != null) rssError = null
                            },
                            placeholder = "https://example.org/rss.xml",
                            modifier = Modifier.weight(1f),
                        )
                        M3EPillButton(
                            text = if (verifyingRss) "Checking…" else "Add",
                            primary = true,
                            compact = true,
                            enabled = newFeedUrl.isNotBlank() && !verifyingRss,
                            onClick = {
                                val validUrl = SettingsValidators.normalizeHttpUrl(newFeedUrl)
                                if (validUrl == null) {
                                    rssError = "Enter a valid http:// or https:// RSS feed URL"
                                    onNotifyToast(rssError!!, true)
                                    return@M3EPillButton
                                }
                                if (settings.rssFeeds.any { it.url.equals(validUrl, ignoreCase = true) }) {
                                    rssError = "This RSS feed is already added"
                                    onNotifyToast(rssError!!, true)
                                    return@M3EPillButton
                                }
                                val filterTrim = newFeedFilter.trim()
                                if (filterTrim.isNotEmpty()) {
                                    val regexOk = runCatching { Regex(filterTrim) }.isSuccess
                                    if (!regexOk) {
                                        rssError = "Invalid filter regex syntax"
                                        onNotifyToast(rssError!!, true)
                                        return@M3EPillButton
                                    }
                                }
                                scope.launch {
                                    verifyingRss = true
                                    rssError = null
                                    try {
                                        val check = RssFeedVerifier.verify(validUrl, settings)
                                        if (!check.ok) {
                                            rssError = check.error ?: "Invalid RSS feed"
                                            onNotifyToast(rssError!!, true)
                                            return@launch
                                        }
                                        val feed = RssFeedUi(
                                            id = "rss_${java.util.UUID.randomUUID()}",
                                            url = validUrl,
                                            category = if (newFeedCategory == "Default") "" else newFeedCategory,
                                            filterRegex = filterTrim,
                                            enabled = true,
                                        )
                                        onUpdate(settings.copy(rssFeeds = settings.rssFeeds + feed), false)
                                        newFeedUrl = ""
                                        newFeedFilter = ""
                                        newFeedCategory = "Default"
                                        showRssOptions = false
                                        val summary = buildString {
                                            append(if (!check.title.isNullOrBlank()) "Added ${check.title}" else "RSS feed verified & added")
                                            if (check.itemCount > 0) append(" • ${check.itemCount} items")
                                            if (!check.hasTorrentLinks) append(" (no torrent links yet)")
                                        }
                                        onNotifyToast(summary, false)
                                    } finally {
                                        verifyingRss = false
                                    }
                                }
                            },
                        )
                    }
                    AnimatedVisibility(
                        visible = rssError != null,
                        enter = fadeIn(tween(180, easing = FastOutSlowInEasing)) + expandVertically(tween(220, easing = FastOutSlowInEasing)),
                        exit = fadeOut(tween(140, easing = FastOutSlowInEasing)) + shrinkVertically(tween(180, easing = FastOutSlowInEasing)),
                    ) {
                        Text(
                            text = rssError.orEmpty(),
                            style = typo.caption,
                            color = palette.statusDanger,
                            modifier = Modifier.padding(top = 8.dp),
                        )
                    }
                    val catChoices = remember(settings.categories) {
                        listOf("Default") + settings.categories.filter { it.isNotBlank() && !it.equals("Default", ignoreCase = true) }
                    }
                    val rssChevronRotation by animateFloatAsState(
                        targetValue = if (showRssOptions) 180f else 0f,
                        animationSpec = tween(durationMillis = 200, easing = FastOutSlowInEasing),
                        label = "rssChevronRotation",
                    )
                    Row(
                        modifier = Modifier
                            .padding(top = 10.dp)
                            .clip(RoundedCornerShape(10.dp))
                            .clickable { showRssOptions = !showRssOptions }
                            .padding(vertical = 2.dp),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        KyokoIcon(
                            KyokoIconName.ChevronDown,
                            size = 13.dp,
                            tint = palette.accent,
                            modifier = Modifier.graphicsLayer { rotationZ = rssChevronRotation },
                        )
                        Text(
                            text = if (showRssOptions) "Hide filter & category" else "Filter & auto-category (optional)",
                            style = typo.caption,
                            color = palette.accent,
                        )
                    }
                    AnimatedVisibility(
                        visible = showRssOptions,
                        enter = fadeIn(tween(180, easing = FastOutSlowInEasing)) + expandVertically(tween(220, easing = FastOutSlowInEasing)),
                        exit = fadeOut(tween(140, easing = FastOutSlowInEasing)) + shrinkVertically(tween(180, easing = FastOutSlowInEasing)),
                    ) {
                        Column(
                            modifier = Modifier.padding(top = 10.dp),
                            verticalArrangement = Arrangement.spacedBy(10.dp),
                        ) {
                            M3ETextField(
                                value = newFeedFilter,
                                onValueChange = {
                                    newFeedFilter = it
                                    if (rssError != null) rssError = null
                                },
                                label = "Match keyword or regex (optional)",
                                placeholder = "e.g. 1080p|2160p",
                                modifier = Modifier.fillMaxWidth(),
                            )
                            if (catChoices.size > 1) {
                                Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                    Text("Auto-category", style = typo.caption, color = palette.inkMuted)
                                    Row(
                                        modifier = Modifier
                                            .fillMaxWidth()
                                            .horizontalScroll(rememberScrollState()),
                                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                                    ) {
                                        catChoices.forEach { cat ->
                                            val selected = newFeedCategory.equals(cat, ignoreCase = true)
                                            Box(
                                                modifier = Modifier
                                                    .clip(RoundedCornerShape(999.dp))
                                                    .background(if (selected) palette.accentTint else palette.bgSurface2)
                                                    .clickable { newFeedCategory = cat }
                                                    .padding(horizontal = 12.dp, vertical = 6.dp),
                                            ) {
                                                Text(
                                                    text = cat,
                                                    style = typo.caption,
                                                    color = if (selected) palette.accent else palette.inkSecondary,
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
            settings.rssFeeds.forEachIndexed { idx, feed ->
                M3ESegmentedItem(index = idx + 1, count = rssCardCount) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                    ) {
                        KyokoIcon(
                            KyokoIconName.Rss,
                            size = 16.dp,
                            tint = if (feed.enabled) palette.accent else palette.inkSubtle,
                        )
                        Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                            Text(
                                text = feed.url,
                                style = typo.bodyMedium,
                                color = if (feed.enabled) palette.inkPrimary else palette.inkMuted,
                                maxLines = 1,
                                overflow = TextOverflow.Ellipsis,
                            )
                            val metaParts = buildList {
                                if (!feed.enabled) add("Paused")
                                if (feed.category.isNotBlank() && feed.category != "Default") add(feed.category)
                                if (feed.filterRegex.isNotBlank()) add("Filter: ${feed.filterRegex}")
                            }
                            if (metaParts.isNotEmpty()) {
                                Text(
                                    text = metaParts.joinToString(" • "),
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            }
                        }
                        Box(
                            modifier = Modifier
                                .clip(RoundedCornerShape(999.dp))
                                .background(if (feed.enabled) palette.accentTint else palette.circleButton)
                                .semantics { contentDescription = if (feed.enabled) "Pause RSS feed" else "Enable RSS feed" }
                                .clickable {
                                    if (hapticsEnabled) HapticsHelper.performClick(context, hostView)
                                    val updated = settings.rssFeeds.map {
                                        if (it.id == feed.id) it.copy(enabled = !it.enabled) else it
                                    }
                                    onUpdate(settings.copy(rssFeeds = updated), false)
                                }
                                .padding(horizontal = 10.dp, vertical = 5.dp),
                        ) {
                            Text(
                                text = if (feed.enabled) "Active" else "Paused",
                                style = typo.caption,
                                color = if (feed.enabled) palette.accent else palette.inkSecondary,
                            )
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
            if (hasFeeds) {
                M3ESegmentedItem(index = settings.rssFeeds.size + 1, count = rssCardCount) {
                    val pollPresets = listOf(15 to "15m", 30 to "30m", 60 to "1h", 180 to "3h", 360 to "6h")
                    val selectedPollIdx = pollPresets.indexOfFirst { it.first == settings.rssPollMinutes }
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        Row(
                            modifier = Modifier.fillMaxWidth(),
                            horizontalArrangement = Arrangement.SpaceBetween,
                            verticalAlignment = Alignment.CenterVertically,
                        ) {
                            Text("Auto-check interval", style = typo.cardTitle, color = palette.inkPrimary)
                            Text(
                                text = if (settings.rssPollMinutes >= 60 && settings.rssPollMinutes % 60 == 0) {
                                    "${settings.rssPollMinutes / 60}h"
                                } else {
                                    "${settings.rssPollMinutes}m"
                                },
                                style = typo.caption,
                                color = palette.accent,
                            )
                        }
                        M3ESegmentedControl(
                            options = pollPresets.map { it.second },
                            selectedIndex = selectedPollIdx,
                            onSelect = { idx ->
                                onUpdate(settings.copy(rssPollMinutes = pollPresets[idx].first), false)
                            },
                        )
                    }
                }
                val activeFeedCount = settings.rssFeeds.count { it.enabled }
                RssRefreshActionTile(
                    feedCount = activeFeedCount,
                    polling = pollingRss,
                    index = settings.rssFeeds.size + 2,
                    count = rssCardCount,
                    onClick = {
                        if (!pollingRss) {
                            if (activeFeedCount == 0) {
                                onNotifyToast("All RSS feeds are paused", true)
                                return@RssRefreshActionTile
                            }
                            scope.launch {
                                pollingRss = true
                                try {
                                    onPollRssNow()
                                } finally {
                                    pollingRss = false
                                }
                            }
                        }
                    },
                )
            }
        }
    }
}

@Composable
private fun RssRefreshActionTile(
    feedCount: Int,
    polling: Boolean,
    index: Int,
    count: Int,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val inf = rememberInfiniteTransition(label = "rssPollAnim")
    val spinDeg by inf.animateFloat(
        initialValue = 0f,
        targetValue = 360f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 850, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "rssSpin",
    )
    val sweep by inf.animateFloat(
        initialValue = -0.35f,
        targetValue = 1.35f,
        animationSpec = infiniteRepeatable(
            animation = tween(durationMillis = 1200, easing = LinearEasing),
            repeatMode = RepeatMode.Restart,
        ),
        label = "rssSweep",
    )
    val iconBg by animateColorAsState(
        targetValue = if (polling) palette.accentTint else palette.bgSurface2,
        animationSpec = tween(220, easing = FastOutSlowInEasing),
        label = "rssIconBg",
    )
    val iconTint by animateColorAsState(
        targetValue = if (polling) palette.accent else palette.inkSecondary,
        animationSpec = tween(220, easing = FastOutSlowInEasing),
        label = "rssIconTint",
    )

    M3ESegmentedItem(
        index = index,
        count = count,
        onClick = if (polling) null else onClick,
    ) {
        Column(
            modifier = Modifier.fillMaxWidth(),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(13.dp),
            ) {
                Box(
                    modifier = Modifier
                        .size(36.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(iconBg),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(
                        icon = KyokoIconName.Refresh,
                        size = 18.dp,
                        tint = iconTint,
                        modifier = Modifier.graphicsLayer {
                            rotationZ = if (polling) spinDeg else 0f
                        },
                    )
                }
                Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text(
                        text = if (polling) "Checking RSS feeds…" else "Refresh RSS feeds",
                        style = typo.cardTitle,
                        color = palette.inkPrimary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Text(
                        text = if (polling) {
                            "Fetching & scanning $feedCount active ${if (feedCount == 1) "feed" else "feeds"}"
                        } else {
                            "Check active feeds now"
                        },
                        style = typo.caption,
                        color = if (polling) palette.accent else palette.inkMuted,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
                if (!polling) {
                    KyokoIcon(KyokoIconName.ChevronRight, size = 16.dp, tint = palette.inkSubtle)
                }
            }
            AnimatedVisibility(
                visible = polling,
                enter = fadeIn(tween(180, easing = FastOutSlowInEasing)) + expandVertically(tween(220, easing = FastOutSlowInEasing)),
                exit = fadeOut(tween(140, easing = FastOutSlowInEasing)) + shrinkVertically(tween(180, easing = FastOutSlowInEasing)),
            ) {
                Box(
                    modifier = Modifier
                        .fillMaxWidth()
                        .height(3.dp)
                        .clip(KyokoShapes.Pill)
                        .background(palette.bgSurface2),
                ) {
                    Canvas(modifier = Modifier.fillMaxSize()) {
                        val barW = size.width * 0.34f
                        val startX = (sweep * size.width) - barW * 0.5f
                        drawRoundRect(
                            color = palette.accent,
                            topLeft = Offset(startX, 0f),
                            size = Size(barW, size.height),
                            cornerRadius = CornerRadius(size.height / 2f, size.height / 2f),
                        )
                    }
                }
            }
        }
    }
}
