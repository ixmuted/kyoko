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
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.widthIn
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.DpOffset
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName

data class KyokoMenuItem(
    val id: String,
    val label: String,
    val icon: KyokoIconName? = null,
    val selected: Boolean = false,
    val danger: Boolean = false,
    val enabled: Boolean = true,
    val dividerBefore: Boolean = false,
    val onClick: () -> Unit,
)

@Composable
fun KyokoPopoverMenu(
    expanded: Boolean,
    onDismissRequest: () -> Unit,
    items: List<KyokoMenuItem>,
    offset: DpOffset = DpOffset(0.dp, 6.dp),
    headerContent: (@Composable () -> Unit)? = null,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo

    DropdownMenu(
        expanded = expanded,
        onDismissRequest = onDismissRequest,
        offset = offset,
        containerColor = palette.popoverBg,
        shape = KyokoShapes.Popover,
        modifier = Modifier
            .widthIn(min = 148.dp, max = 248.dp)
            .heightIn(max = 320.dp)
            .border(1.dp, palette.borderSubtle, KyokoShapes.Popover)
            .padding(vertical = 4.dp),
    ) {
        if (headerContent != null) {
            Box(modifier = Modifier.padding(horizontal = 12.dp, vertical = 6.dp)) {
                headerContent()
            }
            if (items.isNotEmpty()) {
                HorizontalDivider(color = palette.borderHairline)
            }
        }
        Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
            items.forEach { item ->
                if (item.dividerBefore) {
                    HorizontalDivider(
                        color = palette.borderHairline,
                        modifier = Modifier.padding(vertical = 4.dp),
                    )
                }
                val fg = when {
                    !item.enabled -> palette.inkMuted
                    item.danger -> palette.statusDanger
                    item.selected -> palette.accent
                    else -> palette.inkPrimary
                }
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .padding(horizontal = 6.dp)
                        .alpha(if (item.enabled) 1f else 0.45f)
                        .clip(KyokoShapes.Pill)
                        .background(if (item.selected && item.enabled) palette.accentTint else palette.popoverBg)
                        .clickable(enabled = item.enabled) {
                            onDismissRequest()
                            item.onClick()
                        }
                        .padding(horizontal = 12.dp, vertical = 9.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    if (item.icon != null) {
                        KyokoIcon(item.icon, size = 16.dp, tint = fg)
                    }
                    Text(
                        text = item.label,
                        style = typo.body.copy(
                            fontWeight = if (item.selected) FontWeight.SemiBold else FontWeight.Medium,
                        ),
                        color = fg,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                        modifier = Modifier.weight(1f, fill = false),
                    )
                    if (item.selected) {
                        KyokoIcon(KyokoIconName.Check, size = 15.dp, tint = palette.accent)
                    }
                }
            }
        }
    }
}
