package com.kyoko.app.ui.screens.library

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
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.icons.KyokoIconName

@Composable
fun ClearRangeDialog(
    visible: Boolean,
    onDismiss: () -> Unit,
    onClearRange: (hours: Long) -> Unit,
) {
    if (!visible) return
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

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
            Text("Clear Library History", style = typo.sheetTitle, color = palette.inkPrimary)
            Text("Remove recorded transfer entries by timeframe.", style = typo.body, color = palette.inkSecondary)

            M3ECardGroup {
                M3EActionTile(
                    title = "Last hour",
                    icon = KyokoIconName.History,
                    index = 0,
                    count = 4,
                    onClick = {
                        onDismiss()
                        onClearRange(1L)
                    },
                )
                M3EActionTile(
                    title = "Last 24 hours",
                    icon = KyokoIconName.History,
                    index = 1,
                    count = 4,
                    onClick = {
                        onDismiss()
                        onClearRange(24L)
                    },
                )
                M3EActionTile(
                    title = "Last 7 days",
                    icon = KyokoIconName.History,
                    index = 2,
                    count = 4,
                    onClick = {
                        onDismiss()
                        onClearRange(168L)
                    },
                )
                M3EActionTile(
                    title = "All time",
                    subtitle = "Clears entire local history ledger",
                    icon = KyokoIconName.Trash,
                    danger = true,
                    index = 3,
                    count = 4,
                    onClick = {
                        onDismiss()
                        onClearRange(0L)
                    },
                )
            }

            Row(modifier = Modifier.fillMaxWidth()) {
                M3EPillButton(text = "Cancel", onClick = onDismiss, modifier = Modifier.fillMaxWidth())
            }
        }
    }
}
