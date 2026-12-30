package com.kyoko.app.ui.components

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName

@Composable
fun KyokoConfirmDialog(
    title: String,
    body: String,
    confirmLabel: String = "Confirm",
    danger: Boolean = false,
    requiredTypeWord: String? = null,
    checkboxLabel: String? = null,
    initialChecked: Boolean = false,
    onDismiss: () -> Unit,
    onConfirm: (checked: Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var checked by remember(checkboxLabel) { mutableStateOf(initialChecked) }
    var typed by remember(requiredTypeWord) { mutableStateOf("") }
    val wordOk = requiredTypeWord.isNullOrBlank() || typed.trim().equals(requiredTypeWord, ignoreCase = true)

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
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                if (danger) {
                    Box(
                        modifier = Modifier
                            .size(34.dp)
                            .clip(KyokoShapes.Pill)
                            .background(palette.statusDangerSoft),
                        contentAlignment = Alignment.Center,
                    ) {
                        KyokoIcon(KyokoIconName.TriangleAlert, size = 17.dp, tint = palette.statusDanger)
                    }
                }
                Text(
                    text = title,
                    style = typo.sheetTitle,
                    color = palette.inkPrimary,
                    maxLines = 2,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.weight(1f),
                )
            }

            Text(
                text = body,
                style = typo.body,
                color = palette.inkSecondary,
                maxLines = 3,
                overflow = TextOverflow.Ellipsis,
            )

            if (!checkboxLabel.isNullOrBlank()) {
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(14.dp))
                        .background(palette.bgSurface)
                        .border(1.dp, palette.borderHairline, RoundedCornerShape(14.dp))
                        .clickable { checked = !checked }
                        .padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .size(20.dp)
                            .clip(RoundedCornerShape(6.dp))
                            .background(if (checked) palette.accent else palette.bgSurface2)
                            .border(
                                1.5.dp,
                                if (checked) palette.accent else palette.borderStrong,
                                RoundedCornerShape(6.dp),
                            ),
                        contentAlignment = Alignment.Center,
                    ) {
                        if (checked) {
                            KyokoIcon(KyokoIconName.Check, size = 13.dp, tint = palette.btnPrimaryInk)
                        }
                    }
                    Text(checkboxLabel, style = typo.body, color = palette.inkPrimary, maxLines = 2, overflow = TextOverflow.Ellipsis)
                }
            }

            if (!requiredTypeWord.isNullOrBlank()) {
                M3ETextField(
                    value = typed,
                    onValueChange = { typed = it },
                    label = "Type $requiredTypeWord to confirm",
                    placeholder = requiredTypeWord,
                )
            }

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                M3EPillButton(
                    text = "Cancel",
                    onClick = onDismiss,
                    modifier = Modifier.weight(1f),
                )
                M3EPillButton(
                    text = confirmLabel,
                    primary = !danger,
                    danger = danger,
                    enabled = wordOk,
                    onClick = { onConfirm(checked) },
                    modifier = Modifier.weight(1f),
                )
            }
        }
    }
}
