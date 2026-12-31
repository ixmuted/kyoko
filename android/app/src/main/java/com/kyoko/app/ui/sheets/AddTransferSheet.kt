package com.kyoko.app.ui.sheets

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.rememberScrollState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.ui.platform.LocalClipboard
import kotlinx.coroutines.launch
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoSwitch
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.icons.KyokoIconName

@Composable
fun AddTransferDialog(
    visible: Boolean,
    categories: List<String>,
    initialText: String = "",
    defaultStartPaused: Boolean = false,
    onDismiss: () -> Unit,
    onPickTorrentFiles: () -> Unit,
    onSubmit: (rawText: String, category: String, startPaused: Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val clipboard = LocalClipboard.current
    val scope = rememberCoroutineScope()
    val visibleCategories = remember(categories) {
        categories.filter { it.isNotBlank() && it != "Default" }
    }

    var rawText by remember(visible, initialText) { mutableStateOf(initialText) }
    var selectedCategory by remember(visible, visibleCategories) { mutableStateOf("") }
    var startPaused by remember(visible, defaultStartPaused) { mutableStateOf(defaultStartPaused) }

    if (visible) {
        BackHandler(onBack = onDismiss)
    }

    AnimatedVisibility(
        visible = visible,
        enter = fadeIn(KyokoMotion.fastFadeTween()),
        exit = fadeOut(KyokoMotion.fastFadeTween()),
    ) {
        Box(
            modifier = Modifier
                .fillMaxSize()
                .background(palette.scrim.copy(alpha = 0.62f))
                .clickable(
                    interactionSource = remember { MutableInteractionSource() },
                    indication = null,
                    onClick = onDismiss,
                )
                .padding(horizontal = 20.dp),
            contentAlignment = Alignment.Center,
        ) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .widthIn(max = 420.dp)
                    .animateEnterExit(
                        enter = scaleIn(KyokoMotion.sheetSnapSpring(), initialScale = 0.94f),
                        exit = scaleOut(KyokoMotion.fastFadeTween(), targetScale = 0.94f),
                    )
                    .clip(KyokoShapes.ModalCard)
                    .background(palette.bgSheet)
                    .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        onClick = {},
                    )
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(14.dp),
            ) {
                Text("Add transfer", style = typo.sheetTitle, color = palette.inkPrimary)

                Column(verticalArrangement = Arrangement.spacedBy(5.dp)) {
                    M3ETextField(
                        value = rawText,
                        onValueChange = { rawText = it },
                        label = "Magnet link, info-hash, or URL",
                        placeholder = "magnet:?xt=urn:btih:…",
                        singleLine = false,
                        minLines = 3,
                        maxLines = 4,
                    )
                    Text(
                        text = "Separate multiple links with a comma or new line.",
                        style = typo.caption,
                        color = palette.inkMuted,
                        modifier = Modifier.padding(start = 4.dp),
                    )
                }

                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                    M3EPillButton(
                        text = "Paste",
                        icon = KyokoIconName.Copy,
                        compact = true,
                        onClick = {
                            scope.launch {
                                val clip = clipboard.getClipEntry()?.clipData
                                    ?.takeIf { it.itemCount > 0 }
                                    ?.getItemAt(0)
                                    ?.text
                                    ?.toString()
                                    ?.trim()
                                    .orEmpty()
                                if (clip.isNotEmpty()) {
                                    rawText = if (rawText.isBlank()) clip else "$rawText\n$clip"
                                }
                            }
                        },
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = "Open file",
                        icon = KyokoIconName.FolderOpen,
                        compact = true,
                        onClick = {
                            onDismiss()
                            onPickTorrentFiles()
                        },
                        modifier = Modifier.weight(1f),
                    )
                }

                if (visibleCategories.isNotEmpty()) {
                    Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                        Text("Category", style = typo.caption, color = palette.inkSecondary)
                        Row(
                            modifier = Modifier
                                .fillMaxWidth()
                                .horizontalScroll(rememberScrollState()),
                            horizontalArrangement = Arrangement.spacedBy(6.dp),
                        ) {
                            visibleCategories.forEach { cat ->
                                val active = cat == selectedCategory
                                Text(
                                    text = cat,
                                    style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                                    color = if (active) palette.accent else palette.inkSecondary,
                                    modifier = Modifier
                                        .clip(KyokoShapes.Pill)
                                        .background(if (active) palette.accentTint else palette.bgSurface)
                                        .border(
                                            1.dp,
                                            if (active) palette.accent.copy(alpha = 0.5f) else palette.borderHairline,
                                            KyokoShapes.Pill,
                                        )
                                        .clickable { selectedCategory = if (active) "" else cat }
                                        .padding(horizontal = 12.dp, vertical = 6.dp),
                                )
                            }
                        }
                    }
                }

                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clickable { startPaused = !startPaused },
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.SpaceBetween,
                ) {
                    Text("Start paused", style = typo.body, color = palette.inkPrimary)
                    KyokoSwitch(checked = startPaused, onCheckedChange = { startPaused = it })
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
                        text = "Add",
                        primary = true,
                        enabled = rawText.isNotBlank(),
                        onClick = {
                            onSubmit(rawText, selectedCategory, startPaused)
                            onDismiss()
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }
}
