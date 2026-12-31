package com.kyoko.app.ui.screens.workstation

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.JobUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.Formatters

@Composable
fun TransferRow(
    job: JobUi,
    index: Int,
    count: Int,
    selectionMode: Boolean,
    selected: Boolean,
    showSavedPath: Boolean,
    cardDetailLevel: String,
    onClick: () -> Unit,
    onLongClick: () -> Unit,
    onTogglePause: () -> Unit,
    onQuickInspect: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val normStatus = job.status.lowercase()
    val isPaused = normStatus == "paused"
    val isError = normStatus == "error" || normStatus == "failed"
    val isDone = normStatus == "seeding" || normStatus == "completed" || job.pct >= 99.99
    val detailLevel = cardDetailLevel.lowercase()
    val isMinimal = detailLevel == "minimal" || detailLevel == "compact"
    val isDetailed = detailLevel == "detailed"

    val progressFraction by animateFloatAsState(
        targetValue = (job.pct / 100.0).toFloat().coerceIn(0f, 1f),
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "jobPct_${job.id}",
    )
    val barColor by animateColorAsState(
        targetValue = when {
            job.malwareDetected || isError -> palette.statusDanger
            isDone -> palette.statusOk
            isPaused -> palette.inkSubtle
            else -> palette.accent
        },
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "jobBarColor_${job.id}",
    )

    M3ESegmentedItem(
        index = index,
        count = count,
        selected = selected,
        onClick = onClick,
        onLongClick = onLongClick,
        contentPadding = if (isMinimal) 10.dp else 14.dp,
    ) {
        val selSlotWidth by animateDpAsState(
            targetValue = if (selectionMode) 34.dp else 0.dp,
            animationSpec = tween(180, easing = FastOutSlowInEasing),
            label = "selSlotW_${job.id}",
        )
        val selAlpha by animateFloatAsState(
            targetValue = if (selectionMode) 1f else 0f,
            animationSpec = tween(150, easing = FastOutSlowInEasing),
            label = "selAlpha_${job.id}",
        )
        val selScale by animateFloatAsState(
            targetValue = if (selectionMode) 1f else 0.75f,
            animationSpec = tween(160, easing = FastOutSlowInEasing),
            label = "selScale_${job.id}",
        )
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (selSlotWidth > 0.dp) {
                Box(
                    modifier = Modifier
                        .width(selSlotWidth)
                        .graphicsLayer {
                            alpha = selAlpha
                            scaleX = selScale
                            scaleY = selScale
                        },
                    contentAlignment = Alignment.CenterStart,
                ) {
                    Box(
                        modifier = Modifier
                            .size(22.dp)
                            .clip(CircleShape)
                            .background(if (selected) palette.accent else palette.bgSurface2)
                            .border(
                                1.5.dp,
                                if (selected) palette.accent else palette.borderStrong,
                                CircleShape,
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        if (selected) {
                            KyokoIcon(KyokoIconName.Check, size = 13.dp, tint = palette.btnPrimaryInk)
                        }
                    }
                }
            }

            Column(
                modifier = Modifier.weight(1f),
                verticalArrangement = Arrangement.spacedBy(if (isMinimal) 3.dp else 6.dp),
            ) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = job.name.ifBlank { job.infoHash },
                        style = typo.cardTitle,
                        color = palette.inkPrimary,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f),
                    )
                    Spacer(Modifier.width(8.dp))
                    StatusPill(status = job.status)
                }

                val animatedProgress by androidx.compose.animation.core.animateFloatAsState(
                    targetValue = progressFraction,
                    animationSpec = com.kyoko.app.theme.KyokoMotion.dockPillSpring(),
                    label = "rowProgress_${job.id}",
                )
                if (!isMinimal) {
                    Box(
                        modifier = Modifier
                            .fillMaxWidth()
                            .height(3.5.dp)
                            .clip(KyokoShapes.Pill)
                            .background(palette.bgSurface2),
                    ) {
                        Box(
                            modifier = Modifier
                                .fillMaxWidth(animatedProgress)
                                .fillMaxHeight()
                                .clip(KyokoShapes.Pill)
                                .background(barColor),
                        )
                    }
                }

                val leftMetric = buildString {
                    append("${job.pct.toInt().coerceIn(0, 100)}%")
                    if (!isMinimal && job.totalBytes > 0) {
                        val doneStr = Formatters.formatBytes(job.doneBytes)
                        val totalStr = Formatters.formatBytes(job.totalBytes)
                        val doneUnit = doneStr.substringAfterLast(' ', "")
                        val totalUnit = totalStr.substringAfterLast(' ', "")
                        val compactDone = if (doneUnit.isNotEmpty() && doneUnit == totalUnit) {
                            doneStr.substringBeforeLast(' ')
                        } else {
                            doneStr
                        }
                        append(" • $compactDone/$totalStr")
                    }
                }
                val speedMetric = when {
                    job.malwareDetected -> "Malware detected"
                    job.dlSpeed > 0 -> "↓ ${Formatters.formatSpeed(job.dlSpeed.toDouble())}"
                    job.ulSpeed > 0 -> "↑ ${Formatters.formatSpeed(job.ulSpeed.toDouble())}"
                    else -> ""
                }
                val etaText = if (!isMinimal && !job.malwareDetected && job.etaSeconds != null && job.etaSeconds > 0 && !isDone && !isPaused) {
                    "ETA ${Formatters.formatEta(job.etaSeconds)}"
                } else ""

                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.SpaceBetween,
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Text(
                        text = leftMetric,
                        style = typo.monoMetric,
                        color = palette.inkMuted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f, fill = false),
                    )
                    if (speedMetric.isNotEmpty()) {
                        Spacer(Modifier.width(8.dp))
                        Text(
                            text = speedMetric,
                            style = if (job.malwareDetected) typo.monoMetric.copy(fontWeight = FontWeight.SemiBold) else typo.monoMetric,
                            color = if (job.malwareDetected) palette.statusDanger else palette.inkSecondary,
                            maxLines = 1,
                            softWrap = false,
                        )
                    }
                }

                if (etaText.isNotEmpty()) {
                    Text(
                        text = etaText,
                        style = typo.caption,
                        color = palette.inkSubtle,
                        maxLines = 1,
                    )
                }

                val cleanNote = job.note.trim()
                val noteLower = cleanNote.lowercase()
                val showNote = cleanNote.isNotEmpty() && (
                    isError ||
                    noteLower.startsWith("verifying") ||
                    noteLower.startsWith("resuming") ||
                    noteLower.startsWith("missing file") ||
                    noteLower.startsWith("files missing") ||
                    noteLower.startsWith("rechecking") ||
                    noteLower.startsWith("paused:") ||
                    noteLower.startsWith("queued (paused):") ||
                    noteLower.startsWith("proxy kill-switch")
                )
                if (showNote) {
                    val noteColor = when {
                        isError -> palette.statusDanger
                        noteLower.startsWith("missing file") ||
                            noteLower.startsWith("files missing") ||
                            noteLower.startsWith("paused:") ||
                            noteLower.startsWith("queued (paused):") ||
                            noteLower.startsWith("proxy kill-switch") -> palette.statusWarn
                        else -> palette.inkMuted
                    }
                    Text(
                        text = cleanNote,
                        style = typo.caption,
                        color = noteColor,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                if (isDetailed) {
                    val secondaryLine = buildString {
                        append("${job.peers} peers (${job.seeders} seeds)")
                        if (job.category.isNotBlank() && job.category != "Default") append(" • ${job.category}")
                    }
                    Text(
                        text = secondaryLine,
                        style = typo.caption,
                        color = palette.inkSubtle,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }

                if ((showSavedPath || isDetailed) && job.jobDir.isNotBlank() && !isMinimal) {
                    Text(
                        text = job.jobDir,
                        style = typo.monoCode,
                        color = palette.inkSubtle,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }

            if (!selectionMode) {
                Spacer(Modifier.width(12.dp))
                Box(
                    modifier = Modifier
                        .size(36.dp)
                        .clip(CircleShape)
                        .background(palette.bgSurface2)
                        .clickable(
                            interactionSource = androidx.compose.runtime.remember { androidx.compose.foundation.interaction.MutableInteractionSource() },
                            indication = null,
                            onClick = onTogglePause,
                        ),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(
                        icon = if (isPaused) KyokoIconName.Play else KyokoIconName.Pause,
                        size = 14.dp,
                        tint = palette.inkPrimary,
                        contentDescription = if (isPaused) "Resume" else "Pause",
                    )
                }
            }
        }
    }
}

@Composable
fun StatusPill(status: String) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val norm = status.lowercase()
    val (bg, fg) = when (norm) {
        "seeding", "complete", "completed" -> palette.statusOkSoft to palette.statusOk
        "downloading", "bookmarked" -> palette.accentTint to palette.accent
        "error", "failed" -> palette.statusDangerSoft to palette.statusDanger
        "resolving", "checking", "queued" -> palette.statusWarnSoft to palette.statusWarn
        else -> palette.bgSurface2 to palette.inkMuted
    }
    Box(
        modifier = Modifier
            .clip(KyokoShapes.Pill)
            .background(bg)
            .padding(horizontal = 8.dp, vertical = 2.dp),
    ) {
        Text(
            text = Formatters.stateBadgeLabel(status),
            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
            color = fg,
            maxLines = 1,
        )
    }
}
