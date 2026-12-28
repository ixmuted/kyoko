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
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoConfirmDialog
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
    var pendingChoice by remember(visible) { mutableStateOf<Pair<Long, String>?>(null) }

    pendingChoice?.let { (hours, label) ->
        KyokoConfirmDialog(
            title = "Clear $label?",
            body = if (hours <= 0L) {
                "All library entries and bookmarks will be permanently removed. Downloaded files stay on disk."
            } else {
                "Entries (including bookmarks) from the ${label.lowercase()} will be permanently removed. Downloaded files stay on disk."
            },
            confirmLabel = "Clear",
            danger = true,
            requiredTypeWord = "CLEAR",
            onDismiss = { pendingChoice = null },
            onConfirm = {
                pendingChoice = null
                onDismiss()
                onClearRange(hours)
            },
        )
        return
    }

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
            Text("Remove recorded transfer entries and bookmarks by timeframe.", style = typo.body, color = palette.inkSecondary)

            M3ECardGroup {
                M3EActionTile(
                    title = "Last hour",
                    icon = KyokoIconName.History,
                    index = 0,
                    count = 4,
                    onClick = { pendingChoice = 1L to "Last hour" },
                )
                M3EActionTile(
                    title = "Last 24 hours",
                    icon = KyokoIconName.History,
                    index = 1,
                    count = 4,
                    onClick = { pendingChoice = 24L to "Last 24 hours" },
                )
                M3EActionTile(
                    title = "Last 7 days",
                    icon = KyokoIconName.History,
                    index = 2,
                    count = 4,
                    onClick = { pendingChoice = 168L to "Last 7 days" },
                )
                M3EActionTile(
                    title = "All time",
                    subtitle = "Clears entire local history ledger & bookmarks",
                    icon = KyokoIconName.Trash,
                    danger = true,
                    index = 3,
                    count = 4,
                    onClick = { pendingChoice = 0L to "All time" },
                )
            }

            Row(modifier = Modifier.fillMaxWidth()) {
                M3EPillButton(text = "Cancel", onClick = onDismiss, modifier = Modifier.fillMaxWidth())
            }
        }
    }
}
