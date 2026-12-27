package com.kyoko.app.ui.screens.settings

import android.content.Context
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.StorageRoots
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

internal data class AppStorageBreakdown(
    val appAndDataBytes: Long = 0L,
    val cacheBytes: Long = 0L,
    val otherDownloadsBytes: Long = 0L,
)

private fun dirSizeBytes(
    root: File?,
    excludedCanonPaths: Set<String> = emptySet(),
    maxFiles: Int = 5_000,
): Long {
    if (root == null || !root.exists()) return 0L
    val rootCanon = runCatching { root.canonicalPath }.getOrDefault(root.absolutePath).trimEnd('/')
    if (rootCanon in excludedCanonPaths) return 0L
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
            val canon = runCatching { c.canonicalPath }.getOrDefault(c.absolutePath).trimEnd('/')
            if (canon in excludedCanonPaths) continue
            if (c.isDirectory) stack.addLast(c) else if (c.isFile) total += c.length()
        }
    }
    return total
}

internal fun computeAppStorageBreakdown(
    context: Context,
    activeDownloadDir: String,
): AppStorageBreakdown {
    val activeCanon = runCatching { File(activeDownloadDir).canonicalPath }
        .getOrDefault(activeDownloadDir).trimEnd('/')
    val publicDir = StorageRoots.publicDownloadDir()
    val privateDir = StorageRoots.privateDownloadDir(context)
    val privateCanon = runCatching { privateDir.canonicalPath }.getOrDefault(privateDir.absolutePath).trimEnd('/')

    val cacheDir = context.cacheDir
    val extCacheDir = context.externalCacheDir
    val cacheCanon = runCatching { cacheDir.canonicalPath }.getOrDefault(cacheDir.absolutePath).trimEnd('/')
    val extCacheCanon = extCacheDir?.let { runCatching { it.canonicalPath }.getOrDefault(it.absolutePath).trimEnd('/') }
    val tmpZipDirs = listOf(
        File(context.filesDir, "kyoko_state/tmp_zips"),
        File(context.filesDir, "tmp_zips"),
    )
    val tmpZipCanons = tmpZipDirs.map { runCatching { it.canonicalPath }.getOrDefault(it.absolutePath).trimEnd('/') }.toSet()

    val cacheSize = dirSizeBytes(cacheDir) +
        dirSizeBytes(extCacheDir) +
        tmpZipDirs.sumOf { dirSizeBytes(it) }

    // Installed app binary (base APK + split APKs + native libs + ART oat files)
    val appInfo = context.applicationInfo
    val seenBinaryPaths = HashSet<String>()
    var appBinarySize = 0L
    fun addUniquePath(path: String?) {
        if (path.isNullOrBlank()) return
        val f = File(path)
        if (!f.exists()) return
        val canon = runCatching { f.canonicalPath }.getOrDefault(f.absolutePath).trimEnd('/')
        if (seenBinaryPaths.add(canon)) {
            appBinarySize += dirSizeBytes(f)
        }
    }
    addUniquePath(appInfo.publicSourceDir ?: appInfo.sourceDir)
    (appInfo.splitPublicSourceDirs ?: appInfo.splitSourceDirs)?.forEach { addUniquePath(it) }
    addUniquePath(appInfo.nativeLibraryDir)
    appInfo.sourceDir?.let { srcPath ->
        File(srcPath).parentFile?.let { apkDir ->
            addUniquePath(File(apkDir, "oat").absolutePath)
        }
    }

    // Internal app data (state, prefs, databases, code_cache) excluding clearable cache & downloads
    val excludedFromData = buildSet {
        add(cacheCanon)
        if (extCacheCanon != null) add(extCacheCanon)
        addAll(tmpZipCanons)
        add(privateCanon)
        if (activeCanon.isNotBlank()) add(activeCanon)
    }
    val dataRoot = context.dataDir ?: context.filesDir.parentFile ?: context.filesDir
    val appDataSize = dirSizeBytes(dataRoot, excludedCanonPaths = excludedFromData)

    val otherDirs = listOf(publicDir, privateDir).filter { d ->
        val c = runCatching { d.canonicalPath }.getOrDefault(d.absolutePath).trimEnd('/')
        c != activeCanon && d.exists()
    }
    val otherSize = otherDirs.sumOf { dirSizeBytes(it) }

    return AppStorageBreakdown(
        appAndDataBytes = appBinarySize + appDataSize,
        cacheBytes = cacheSize,
        otherDownloadsBytes = otherSize,
    )
}

@Composable
internal fun KyokoStorageOverviewCard(
    downloadDir: String,
    maxStorageLimit: String,
    storageUsed: Long,
    vmFree: Long,
    onNotifyToast: (String, Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var breakdown by remember { mutableStateOf(AppStorageBreakdown()) }
    var cacheScanRev by remember { mutableIntStateOf(0) }
    var clearingCache by remember { mutableStateOf(false) }
    var confirmClearCache by remember { mutableStateOf(false) }

    LaunchedEffect(downloadDir, storageUsed, cacheScanRev) {
        breakdown = withContext(Dispatchers.IO) {
            computeAppStorageBreakdown(context, downloadDir)
        }
    }

    if (confirmClearCache) {
        KyokoConfirmDialog(
            title = "Clear cache?",
            body = "Removes ${Formatters.formatStorageSize(breakdown.cacheBytes)} of temporary files. Your downloads and settings stay untouched.",
            confirmLabel = "Clear",
            onDismiss = { confirmClearCache = false },
            onConfirm = {
                confirmClearCache = false
                clearingCache = true
                scope.launch {
                    withContext(Dispatchers.IO) {
                        MediaExportHelper.cleanupTempStorage(context, maxAgeMs = 0L)
                        context.cacheDir.listFiles()?.forEach { runCatching { it.deleteRecursively() } }
                        context.externalCacheDir?.listFiles()?.forEach { runCatching { it.deleteRecursively() } }
                    }
                    clearingCache = false
                    cacheScanRev++
                    onNotifyToast("Cache cleared", false)
                }
            },
        )
    }

    val maxLimitBytes = remember(maxStorageLimit) {
        SettingsValidators.parseSizeLimitBytes(maxStorageLimit)
    }
    val appAndDataBytes = breakdown.appAndDataBytes
    val cacheOnlyBytes = breakdown.cacheBytes
    val otherDownloadsBytes = breakdown.otherDownloadsBytes
    val totalKyokoBytes = storageUsed + otherDownloadsBytes + appAndDataBytes + cacheOnlyBytes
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
    val headerSubtitle = if (useLimitRing) {
        "${Formatters.formatStorageSize(storageUsed)} of ${Formatters.formatStorageSize(maxLimitBytes)} limit"
    } else {
        "${Formatters.formatBytes(vmFree)} free on device"
    }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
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
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    text = "Kyoko Storage",
                    style = typo.caption,
                    color = palette.inkMuted,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                Text(
                    text = Formatters.formatStorageSize(totalKyokoBytes),
                    style = typo.statValue,
                    color = palette.inkPrimary,
                    maxLines = 1,
                )
                Text(
                    text = headerSubtitle,
                    style = typo.caption,
                    color = palette.accent,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }

        val barTotal = totalKyokoBytes.coerceAtLeast(1L).toFloat()
        val dlWeight = (storageUsed.toFloat() / barTotal).coerceIn(0f, 1f)
        val appWeight = (appAndDataBytes.toFloat() / barTotal).coerceIn(0f, 1f)
        val cacheWeight = (cacheOnlyBytes.toFloat() / barTotal).coerceIn(0f, 1f)
        val otherWeight = (otherDownloadsBytes.toFloat() / barTotal).coerceIn(0f, 1f)
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(6.dp)
                .clip(CircleShape)
                .background(palette.bgSurface2),
            horizontalArrangement = Arrangement.spacedBy(2.dp),
        ) {
            if (dlWeight > 0.01f) {
                Box(Modifier.weight(dlWeight).height(6.dp).background(palette.accent))
            }
            if (appWeight > 0.01f) {
                Box(Modifier.weight(appWeight).height(6.dp).background(palette.inkSecondary))
            }
            if (cacheWeight > 0.01f) {
                Box(Modifier.weight(cacheWeight).height(6.dp).background(palette.statusWarn))
            }
            if (otherWeight > 0.01f) {
                Box(Modifier.weight(otherWeight).height(6.dp).background(palette.statusDanger))
            }
        }

        Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            StorageMetricRow(
                dotColor = palette.accent,
                label = "Downloads",
                value = Formatters.formatStorageSize(storageUsed),
            )
            StorageMetricRow(
                dotColor = palette.inkSecondary,
                label = "App & data",
                value = Formatters.formatStorageSize(appAndDataBytes),
            )
            StorageMetricRow(
                dotColor = palette.statusWarn,
                label = "Cache",
                value = Formatters.formatStorageSize(cacheOnlyBytes),
            )
            if (otherDownloadsBytes > 0L) {
                StorageMetricRow(
                    dotColor = palette.statusDanger,
                    label = "Previous folder",
                    value = Formatters.formatStorageSize(otherDownloadsBytes),
                )
            }
        }

        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(1.dp)
                .background(palette.borderHairline),
        )

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = if (cacheOnlyBytes > 0L) "Keeps downloads & settings" else "Cache is clear",
                style = typo.caption,
                color = palette.inkMuted,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            M3EPillButton(
                text = if (clearingCache) "Clearing…" else "Clear cache",
                compact = true,
                enabled = !clearingCache && cacheOnlyBytes > 0L,
                onClick = { confirmClearCache = true },
            )
        }
    }
}

@Composable
private fun StorageMetricRow(
    dotColor: Color,
    label: String,
    value: String,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Row(
        modifier = Modifier.fillMaxWidth(),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceBetween,
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            modifier = Modifier.weight(1f),
        ) {
            Box(
                modifier = Modifier
                    .size(8.dp)
                    .clip(CircleShape)
                    .background(dotColor),
            )
            Text(
                text = label,
                style = typo.bodyMedium,
                color = palette.inkSecondary,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Text(
            text = value,
            style = typo.monoMetric,
            color = palette.inkPrimary,
            maxLines = 1,
        )
    }
}
