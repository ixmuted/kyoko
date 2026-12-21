package com.kyoko.app.ui.sheets

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.StatusSkeletonRows
import com.kyoko.app.util.Formatters

@Composable
fun EngineStatusDialog(
    visible: Boolean,
    stats: EngineStatsUi?,
    refreshing: Boolean = false,
    onDismiss: () -> Unit,
    onRefresh: () -> Unit,
) {
    if (!visible) return
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val st = stats ?: EngineStatsUi()

    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text("Network status", style = typo.sheetTitle, color = palette.inkPrimary)
                if (refreshing) {
                    CircularProgressIndicator(
                        color = palette.accent,
                        strokeWidth = 2.dp,
                        modifier = Modifier.size(16.dp),
                    )
                }
            }

            AnimatedContent(
                targetState = refreshing,
                transitionSpec = { fadeIn(tween(150)) togetherWith fadeOut(tween(120)) },
                label = "statsSkeleton",
            ) { isLoading ->
                if (isLoading) {
                    StatusSkeletonRows(count = 5)
                } else {
                    M3ECardGroup {
                        StatLine("DHT nodes (v4 / v6)", "${st.dhtNodes} / ${st.dhtNodesV6}", 0, 5)
                        StatLine("Inbound peers", if (st.hasIncomingConnections) "Connected" else "Waiting", 1, 5)
                        StatLine("Port mapping", "${if (st.upnpEnabled) "UPnP" else "UPnP off"} • ${if (st.natpmpEnabled) "NAT-PMP" else "NAT-PMP off"}", 2, 5)
                        StatLine("Listen port", "${st.listenPort}", 3, 5)
                        StatLine("Session down / up", "${Formatters.formatBytes(st.fetchedBytes)} / ${Formatters.formatBytes(st.uploadedBytes)}", 4, 5)
                    }
                }
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                M3EPillButton(
                    text = if (refreshing) "Refreshing…" else "Refresh",
                    enabled = !refreshing,
                    onClick = onRefresh,
                    modifier = Modifier.weight(1f),
                )
                M3EPillButton(text = "Done", primary = true, onClick = onDismiss, modifier = Modifier.weight(1f))
            }
        }
    }
}

@Composable
private fun StatLine(
    label: String,
    value: String,
    index: Int,
    count: Int,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    M3ESegmentedItem(index = index, count = count, contentPadding = 11.dp) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text(
                text = label,
                style = typo.caption,
                color = palette.inkMuted,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            Spacer(Modifier.width(8.dp))
            Text(
                text = value,
                style = typo.monoMetric,
                color = palette.inkPrimary,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
    }
}
