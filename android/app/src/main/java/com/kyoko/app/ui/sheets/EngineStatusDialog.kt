package com.kyoko.app.ui.sheets

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.engine.EngineStatsUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.util.Formatters

@Composable
fun EngineStatusDialog(
    visible: Boolean,
    stats: EngineStatsUi?,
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
            Text("Network status", style = typo.sheetTitle, color = palette.inkPrimary)

            M3ECardGroup {
                StatLine("DHT nodes (v4 / v6)", "${st.dhtNodes} / ${st.dhtNodesV6}", 0, 5)
                StatLine("Inbound peers", if (st.hasIncomingConnections) "Connected" else "Waiting", 1, 5)
                StatLine("Port mapping", "${if (st.upnpEnabled) "UPnP" else "UPnP off"} • ${if (st.natpmpEnabled) "NAT-PMP" else "NAT-PMP off"}", 2, 5)
                StatLine("Listen port", "${st.listenPort}", 3, 5)
                StatLine("Session down / up", "${Formatters.formatBytes(st.fetchedBytes)} / ${Formatters.formatBytes(st.uploadedBytes)}", 4, 5)
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                M3EPillButton(text = "Refresh", onClick = onRefresh, modifier = Modifier.weight(1f))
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
        ) {
            Text(label, style = typo.caption, color = palette.inkMuted)
            Text(value, style = typo.monoMetric, color = palette.inkPrimary)
        }
    }
}
