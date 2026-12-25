package com.kyoko.app.ui.components

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.engine.QrMatrixUi
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.MediaExportHelper

@Composable
fun QrCodeDialog(
    title: String,
    magnet: String,
    qr: QrMatrixUi,
    onDismiss: () -> Unit,
    onCopied: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current

    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.SpaceBetween,
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "Share Magnet",
                    style = typo.sheetTitle,
                    color = palette.inkPrimary,
                )
                Box(
                    modifier = Modifier
                        .size(36.dp)
                        .clip(KyokoShapes.Pill)
                        .background(palette.circleButton)
                        .clickable(onClick = onDismiss),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(KyokoIconName.X, size = 16.dp, tint = palette.inkPrimary)
                }
            }

            Text(
                text = title,
                style = typo.bodyMedium,
                color = palette.inkSecondary,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.fillMaxWidth(),
            )

            Box(
                modifier = Modifier
                    .clip(KyokoShapes.ModalCard)
                    .background(Color.White)
                    .padding(14.dp),
                contentAlignment = Alignment.Center,
            ) {
                if (qr.size > 0 && qr.modules.size >= qr.size * qr.size) {
                    Canvas(modifier = Modifier.size(196.dp)) {
                        val cell = size.width / qr.size.toFloat()
                        for (y in 0 until qr.size) {
                            for (x in 0 until qr.size) {
                                if (qr.modules[y * qr.size + x]) {
                                    drawRect(
                                        color = Color(0xFF141413),
                                        topLeft = Offset(x * cell, y * cell),
                                        size = Size(cell + 0.5f, cell + 0.5f),
                                    )
                                }
                            }
                        }
                    }
                } else {
                    Text("Generating QR...", style = typo.caption, color = Color(0xFF555550))
                }
            }

            Text(
                text = magnet,
                style = typo.monoCode,
                color = palette.inkMuted,
                maxLines = 2,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(KyokoShapes.ModalCard)
                    .background(palette.bgSurface)
                    .padding(12.dp),
            )

            Row(
                modifier = Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.spacedBy(10.dp),
            ) {
                M3EPillButton(
                    text = "Copy link",
                    icon = KyokoIconName.Copy,
                    primary = true,
                    onClick = {
                        MediaExportHelper.copySensitiveToClipboard(context, "Magnet URI", magnet)
                        onCopied()
                    },
                    modifier = Modifier.weight(1f),
                )
            }
            Spacer(Modifier.height(2.dp))
        }
    }
}
