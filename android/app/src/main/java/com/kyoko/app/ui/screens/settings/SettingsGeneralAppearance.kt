package com.kyoko.app.ui.screens.settings

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import android.os.Build
import android.view.HapticFeedbackConstants
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.theme.BricolageFamily
import com.kyoko.app.theme.DmSansFamily
import com.kyoko.app.theme.FrauncesFamily
import com.kyoko.app.theme.KyokoFontPreset
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3EToggleRow
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.icons.ThemePreviewGraphic

@Composable
fun SettingsAppearancePage(
    settings: AppSettingsUi,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val view = LocalView.current

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESectionLabel("Color Theme")
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            listOf("light" to "Light", "dark" to "Dark", "system" to "Auto").forEach { (mode, label) ->
                val active = settings.theme.equals(mode, ignoreCase = true)
                Column(
                    modifier = Modifier
                        .weight(1f)
                        .clip(RoundedCornerShape(18.dp))
                        .background(if (active) palette.accentTint else palette.bgSurface)
                        .border(
                            1.5.dp,
                            if (active) palette.accent else palette.borderHairline,
                            RoundedCornerShape(18.dp),
                        )
                        .clickable { onUpdate(settings.copy(theme = mode), false) }
                        .padding(10.dp),
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    ThemePreviewGraphic(mode = mode)
                    Text(
                        text = label,
                        style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
                        color = if (active) palette.accent else palette.inkPrimary,
                    )
                }
            }
        }

        M3ESectionLabel("Curated Typography")
        M3ECardGroup {
            val presets = KyokoFontPreset.entries
            presets.forEachIndexed { idx, preset ->
                val active = settings.uiFont.equals(preset.key, ignoreCase = true)
                val previewFamily = when (preset) {
                    KyokoFontPreset.EDITORIAL -> FrauncesFamily
                    KyokoFontPreset.MODERN -> BricolageFamily
                    KyokoFontPreset.SERIF -> FrauncesFamily
                    KyokoFontPreset.SYSTEM -> androidx.compose.ui.text.font.FontFamily.SansSerif
                }
                val bodyPreviewFamily = when (preset) {
                    KyokoFontPreset.EDITORIAL -> DmSansFamily
                    KyokoFontPreset.MODERN -> com.kyoko.app.theme.PlusJakartaFamily
                    KyokoFontPreset.SERIF -> FrauncesFamily
                    KyokoFontPreset.SYSTEM -> androidx.compose.ui.text.font.FontFamily.SansSerif
                }
                M3ESegmentedItem(
                    index = idx,
                    count = presets.size,
                    selected = active,
                    onClick = { onUpdate(settings.copy(uiFont = preset.key), false) },
                ) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        verticalAlignment = Alignment.CenterVertically,
                        horizontalArrangement = Arrangement.spacedBy(12.dp),
                    ) {
                        Box(
                            modifier = Modifier
                                .clip(RoundedCornerShape(12.dp))
                                .background(palette.bgSurface2)
                                .padding(horizontal = 12.dp, vertical = 8.dp),
                        ) {
                            Text(
                                text = "Aa",
                                fontFamily = previewFamily,
                                fontWeight = FontWeight.SemiBold,
                                fontSize = 19.sp,
                                color = palette.inkPrimary,
                            )
                        }
                        Column(modifier = Modifier.weight(1f)) {
                            Text(
                                text = preset.label,
                                fontFamily = previewFamily,
                                fontWeight = FontWeight.SemiBold,
                                fontSize = 15.sp,
                                color = palette.inkPrimary,
                            )
                            Text(
                                text = preset.subtitle,
                                fontFamily = bodyPreviewFamily,
                                fontSize = 12.sp,
                                color = palette.inkMuted,
                            )
                        }
                        if (active) {
                            KyokoIcon(KyokoIconName.Check, size = 18.dp, tint = palette.accent)
                        }
                    }
                }
            }
        }

        M3ESectionLabel("Interface Density & Clock")
        M3ECardGroup {
            M3ESegmentedItem(index = 0, count = 4) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Transfer card density", style = typo.cardTitle, color = palette.inkPrimary)
                    val levels = listOf("minimal", "balanced", "detailed")
                    val cur = levels.indexOf(settings.cardDetailLevel.lowercase()).takeIf { it >= 0 } ?: 1
                    M3ESegmentedControl(
                        options = listOf("Compact", "Balanced", "Detailed"),
                        selectedIndex = cur,
                        onSelect = { onUpdate(settings.copy(cardDetailLevel = levels[it]), false) },
                    )
                }
            }
            M3EToggleRow(
                title = "Show saved path on transfer rows",
                subtitle = "Displays storage directory inside queue cards",
                checked = settings.showSavedPathOnCards,
                onCheckedChange = { onUpdate(settings.copy(showSavedPathOnCards = it), false) },
                icon = KyokoIconName.Folder,
                index = 1,
                count = 4,
            )
            M3ESegmentedItem(index = 2, count = 4) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Time format", style = typo.cardTitle, color = palette.inkPrimary)
                    val tfIdx = if (settings.timeFormat == "24h") 1 else 0
                    M3ESegmentedControl(
                        options = listOf("12-hour", "24-hour"),
                        selectedIndex = tfIdx,
                        onSelect = { onUpdate(settings.copy(timeFormat = if (it == 1) "24h" else "12h"), false) },
                    )
                }
            }
            M3EToggleRow(
                title = "Haptic feedback",
                subtitle = "Subtle vibrations on taps and actions",
                checked = settings.hapticsEnabled,
                onCheckedChange = { enabled ->
                    if (enabled) {
                        val hapticConst = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                            HapticFeedbackConstants.CONFIRM
                        } else {
                            HapticFeedbackConstants.CONTEXT_CLICK
                        }
                        view.performHapticFeedback(hapticConst)
                    }
                    onUpdate(settings.copy(hapticsEnabled = enabled), false)
                },
                icon = KyokoIconName.Vibrate,
                index = 3,
                count = 4,
            )
        }
    }
}
