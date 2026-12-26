package com.kyoko.app.ui.screens.workstation

import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.SparklineChart
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.Formatters

@Composable
fun WorkstationStatsGrid(
    snapshot: EngineSnapshotUi,
    isOffline: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    Column(
        modifier = modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(22.dp))
            .background(palette.bgSurface)
            .padding(horizontal = 16.dp, vertical = 14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            MetricColumn(
                label = "Download",
                value = Formatters.formatSpeed(snapshot.aggDl.toDouble()),
                subtitle = "Session ${Formatters.formatBytes(snapshot.sessionDlBytes)}",
                icon = KyokoIconName.ArrowDown,
                tint = palette.accent,
                modifier = Modifier.weight(1f),
            )
            MetricColumn(
                label = "Upload",
                value = Formatters.formatSpeed(snapshot.aggUl.toDouble()),
                subtitle = "Session ${Formatters.formatBytes(snapshot.sessionUlBytes)}",
                icon = KyokoIconName.ArrowUp,
                tint = palette.statusOk,
                trailingIcon = if (isOffline) KyokoIconName.WifiOff else null,
                trailingTint = palette.statusWarn,
                modifier = Modifier.weight(1f),
            )
            MetricColumn(
                label = "Free",
                value = Formatters.formatBytes(snapshot.vmFree),
                subtitle = if (snapshot.storageUsed > 0L) "${Formatters.formatBytes(snapshot.storageUsed)} used" else null,
                icon = KyokoIconName.HardDrive,
                tint = palette.inkMuted,
                alignEnd = true,
                modifier = Modifier.weight(1f),
            )
        }

        SparklineChart(
            dlPoints = snapshot.sparkline,
            ulPoints = snapshot.ulSparkline,
            isOffline = isOffline,
        )

        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = "${snapshot.activeCnt} active • ${snapshot.doneCnt} seeding • ${snapshot.pausedCnt} paused",
                style = typo.caption,
                color = palette.inkMuted,
                maxLines = 1,
                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            Text(
                text = "Peak ${Formatters.formatSpeed(snapshot.peakDl.toDouble())}",
                style = typo.monoMetric,
                color = palette.inkSubtle,
                maxLines = 1,
                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
            )
        }
    }
}

@Composable
private fun MetricColumn(
    label: String,
    value: String,
    icon: KyokoIconName,
    tint: androidx.compose.ui.graphics.Color,
    subtitle: String? = null,
    trailingIcon: KyokoIconName? = null,
    trailingTint: androidx.compose.ui.graphics.Color = tint,
    alignEnd: Boolean = false,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Column(
        modifier = modifier,
        horizontalAlignment = if (alignEnd) Alignment.End else Alignment.Start,
        verticalArrangement = Arrangement.spacedBy(2.dp),
    ) {
        Row(
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            KyokoIcon(icon, size = 12.dp, tint = tint)
            Text(
                text = label,
                style = typo.caption,
                color = palette.inkMuted,
                maxLines = 1,
                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
            )
            if (trailingIcon != null) {
                KyokoIcon(trailingIcon, size = 13.dp, tint = trailingTint, contentDescription = "No internet")
            }
        }
        Text(
            text = value,
            style = typo.monoMetric,
            color = palette.inkPrimary,
            maxLines = 1,
            overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
        )
        if (!subtitle.isNullOrBlank()) {
            Text(
                text = subtitle,
                style = typo.caption,
                color = palette.inkSubtle,
                maxLines = 1,
                overflow = androidx.compose.ui.text.style.TextOverflow.Ellipsis,
            )
        }
    }
}
