package com.kyoko.app.ui.components

import androidx.compose.animation.animateColorAsState
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateDpAsState
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.foundation.ExperimentalFoundationApi
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.combinedClickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.interaction.collectIsPressedAsState
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxHeight
import androidx.compose.animation.core.spring
import androidx.compose.animation.core.Spring
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.ColumnScope
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.defaultMinSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.offset
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.BasicSecureTextField
import androidx.compose.foundation.text.BasicTextField
import androidx.compose.foundation.text.input.TextFieldLineLimits
import androidx.compose.foundation.text.input.TextObfuscationMode
import androidx.compose.foundation.text.input.rememberTextFieldState
import androidx.compose.foundation.text.input.setTextAndPlaceCursorAtEnd
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.rememberUpdatedState
import androidx.compose.runtime.snapshotFlow
import androidx.compose.runtime.compositionLocalOf
import androidx.compose.runtime.getValue
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.draw.scale
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalDensity
import androidx.compose.ui.platform.LocalView
import androidx.compose.ui.semantics.Role
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.HapticsHelper
import kotlin.math.roundToInt

val LocalKyokoHapticsEnabled = compositionLocalOf { true }

@Composable
fun M3ESectionLabel(
    text: String,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Text(
        text = text.uppercase(),
        style = typo.caption.copy(
            fontWeight = FontWeight.SemiBold,
            letterSpacing = 0.7.sp,
            fontSize = 11.sp,
        ),
        color = palette.inkMuted,
        modifier = modifier.padding(horizontal = 6.dp, vertical = 4.dp),
    )
}

@Composable
fun M3ECardGroup(
    modifier: Modifier = Modifier,
    content: @Composable ColumnScope.() -> Unit,
) {
    Column(
        modifier = modifier.fillMaxWidth(),
        verticalArrangement = Arrangement.spacedBy(KyokoShapes.CardGroupGap),
        content = content,
    )
}

@Composable
fun animatedSegmentedShape(
    index: Int,
    count: Int,
    pressed: Boolean,
): RoundedCornerShape {
    val spec = KyokoMotion.pressMorphSpring<Dp>()
    val topTarget = when {
        pressed -> KyokoShapes.CardPressed
        count <= 1 -> KyokoShapes.CardOuter
        index == 0 -> KyokoShapes.CardOuter
        else -> KyokoShapes.CardInner
    }
    val bottomTarget = when {
        pressed -> KyokoShapes.CardPressed
        count <= 1 -> KyokoShapes.CardOuter
        index == count - 1 -> KyokoShapes.CardOuter
        else -> KyokoShapes.CardInner
    }
    val topCorner by animateDpAsState(targetValue = topTarget, animationSpec = spec, label = "segTop")
    val bottomCorner by animateDpAsState(targetValue = bottomTarget, animationSpec = spec, label = "segBottom")
    return RoundedCornerShape(
        topStart = topCorner,
        topEnd = topCorner,
        bottomStart = bottomCorner,
        bottomEnd = bottomCorner,
    )
}

@OptIn(ExperimentalFoundationApi::class)
@Composable
fun M3ESegmentedItem(
    index: Int,
    count: Int,
    modifier: Modifier = Modifier,
    onClick: (() -> Unit)? = null,
    onLongClick: (() -> Unit)? = null,
    selected: Boolean = false,
    containerColor: Color = KyokoTheme.palette.bgSurface,
    contentPadding: Dp = 15.dp,
    content: @Composable ColumnScope.() -> Unit,
) {
    val palette = KyokoTheme.palette
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed && onClick != null) 0.99f else 1f,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "itemScale",
    )
    val shape = animatedSegmentedShape(index, count, pressed && onClick != null)
    val bgColor by animateColorAsState(
        targetValue = when {
            pressed && onClick != null -> palette.controlPressed
            selected -> palette.accentTint
            else -> containerColor
        },
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "itemBg",
    )
    val borderMod = if (selected) {
        Modifier.border(1.dp, palette.accent.copy(alpha = 0.5f), shape)
    } else {
        Modifier
    }

    val hapticsAllowed = LocalKyokoHapticsEnabled.current
    val context = LocalContext.current
    val view = LocalView.current
    Column(
        modifier = modifier
            .fillMaxWidth()
            .scale(scale)
            .clip(shape)
            .background(bgColor)
            .then(borderMod)
            .then(
                if (onClick != null || onLongClick != null) {
                    Modifier.combinedClickable(
                        interactionSource = interaction,
                        indication = null,
                        hapticFeedbackEnabled = hapticsAllowed,
                        onClick = {
                            if (hapticsAllowed) HapticsHelper.performClick(context, view)
                            onClick?.invoke()
                        },
                        onLongClick = onLongClick,
                    )
                } else {
                    Modifier
                },
            )
            .padding(horizontal = 16.dp, vertical = contentPadding),
        content = content,
    )
}

@Composable
fun M3EActionTile(
    title: String,
    subtitle: String? = null,
    icon: KyokoIconName? = null,
    index: Int = 0,
    count: Int = 1,
    danger: Boolean = false,
    enabled: Boolean = true,
    showChevron: Boolean = true,
    trailing: (@Composable RowScope.() -> Unit)? = null,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val titleColor = if (danger) palette.statusDanger else palette.inkPrimary
    val iconColor = if (danger) palette.statusDanger else palette.inkSecondary

    M3ESegmentedItem(index = index, count = count, onClick = if (enabled) onClick else null) {
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .then(if (enabled) Modifier else Modifier.alpha(0.42f)),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(13.dp),
        ) {
            if (icon != null) {
                Box(
                    modifier = Modifier
                        .size(36.dp)
                        .clip(RoundedCornerShape(12.dp))
                        .background(if (danger) palette.statusDangerSoft else palette.bgSurface2),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(icon = icon, size = 18.dp, tint = iconColor)
                }
            }
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(
                    text = title,
                    style = typo.cardTitle,
                    color = titleColor,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                if (!subtitle.isNullOrBlank()) {
                    Text(
                        text = subtitle,
                        style = typo.caption,
                        color = palette.inkMuted,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            if (trailing != null) {
                trailing()
            } else if (showChevron) {
                KyokoIcon(KyokoIconName.ChevronRight, size = 16.dp, tint = palette.inkSubtle)
            }
        }
    }
}

@Composable
fun KyokoSwitch(
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val hapticsAllowed = LocalKyokoHapticsEnabled.current
    val context = LocalContext.current
    val view = LocalView.current
    val trackColor by animateColorAsState(
        targetValue = if (checked) palette.accent else palette.toggleOff,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "swTrack",
    )
    val thumbColor by animateColorAsState(
        targetValue = if (checked) Color.White else palette.inkSecondary,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "swThumb",
    )
    val fraction by animateFloatAsState(
        targetValue = if (checked) 1f else 0f,
        animationSpec = KyokoMotion.dockPillSpring(),
        label = "swPos",
    )
    val thumbScale by animateFloatAsState(
        targetValue = if (checked) 1f else 0.85f,
        animationSpec = KyokoMotion.dockPillSpring(),
        label = "swScale",
    )
    val density = LocalDensity.current
    val maxOffsetPx = with(density) { 18.dp.toPx() }

    Box(
        modifier = modifier
            .size(width = 46.dp, height = 28.dp)
            .clip(KyokoShapes.Pill)
            .background(trackColor)
            .clickable(role = Role.Switch) {
                if (hapticsAllowed) HapticsHelper.performClick(context, view)
                onCheckedChange(!checked)
            }
            .padding(4.dp),
        contentAlignment = Alignment.CenterStart,
    ) {
        Box(
            modifier = Modifier
                .offset { IntOffset((fraction * maxOffsetPx).roundToInt(), 0) }
                .size(20.dp)
                .scale(thumbScale)
                .clip(CircleShape)
                .background(thumbColor),
        )
    }
}

@Composable
fun M3EToggleRow(
    title: String,
    subtitle: String? = null,
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit,
    icon: KyokoIconName? = null,
    index: Int = 0,
    count: Int = 1,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    M3ESegmentedItem(
        index = index,
        count = count,
        onClick = { onCheckedChange(!checked) },
    ) {
        Row(
            modifier = Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            if (icon != null) {
                Box(
                    modifier = Modifier
                        .size(34.dp)
                        .clip(RoundedCornerShape(11.dp))
                        .background(palette.bgSurface2),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(icon, size = 17.dp, tint = palette.inkSecondary)
                }
            }
            Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(2.dp)) {
                Text(title, style = typo.cardTitle, color = palette.inkPrimary)
                if (!subtitle.isNullOrBlank()) {
                    Text(subtitle, style = typo.caption, color = palette.inkMuted)
                }
            }
            KyokoSwitch(checked = checked, onCheckedChange = onCheckedChange)
        }
    }
}

@Composable
fun M3EPillButton(
    text: String,
    onClick: () -> Unit,
    modifier: Modifier = Modifier,
    icon: KyokoIconName? = null,
    primary: Boolean = false,
    danger: Boolean = false,
    enabled: Boolean = true,
    compact: Boolean = false,
    active: Boolean = false,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val hapticsAllowed = LocalKyokoHapticsEnabled.current
    val context = LocalContext.current
    val view = LocalView.current
    val interaction = remember { MutableInteractionSource() }
    val pressed by interaction.collectIsPressedAsState()
    val scale by animateFloatAsState(
        targetValue = if (pressed && enabled) 0.96f else 1f,
        animationSpec = KyokoMotion.pressMorphSpring(),
        label = "btnScale",
    )
    val targetBg = when {
        !enabled -> palette.bgSurface2.copy(alpha = 0.5f)
        danger -> palette.dangerButtonBg
        primary -> palette.btnPrimaryBg
        active -> palette.accentTint
        else -> palette.bgSurface2
    }
    val targetFg = when {
        !enabled -> palette.inkSubtle
        danger -> palette.dangerButtonInk
        primary -> palette.btnPrimaryInk
        active -> palette.accent
        else -> palette.inkPrimary
    }
    val bg by animateColorAsState(
        targetValue = targetBg,
        animationSpec = tween(160, easing = FastOutSlowInEasing),
        label = "btnBg",
    )
    val fg by animateColorAsState(
        targetValue = targetFg,
        animationSpec = tween(160, easing = FastOutSlowInEasing),
        label = "btnFg",
    )

    Row(
        modifier = modifier
            .scale(scale)
            .defaultMinSize(minHeight = if (compact) 36.dp else 44.dp)
            .clip(KyokoShapes.Pill)
            .background(bg)
            .clickable(
                interactionSource = interaction,
                indication = null,
                enabled = enabled,
                onClick = {
                    if (hapticsAllowed) HapticsHelper.performClick(context, view)
                    onClick()
                },
            )
            .padding(
                horizontal = if (compact) 14.dp else 18.dp,
                vertical = if (compact) 7.dp else 10.dp,
            ),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.Center,
    ) {
        if (icon != null) {
            KyokoIcon(icon, size = if (compact) 14.dp else 16.dp, tint = fg)
            Spacer(Modifier.width(7.dp))
        }
        Text(
            text = text,
            style = if (compact) typo.caption.copy(fontWeight = FontWeight.SemiBold) else typo.bodyMedium.copy(fontWeight = FontWeight.SemiBold),
            color = fg,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
        )
    }
}

@Composable
fun M3ESegmentedControl(
    options: List<String>,
    selectedIndex: Int,
    onSelect: (Int) -> Unit,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val hapticsAllowed = LocalKyokoHapticsEnabled.current
    val context = LocalContext.current
    val view = LocalView.current
    if (options.isEmpty()) return
    val clamped = if (selectedIndex in options.indices) selectedIndex else -1
    val targetIdx = if (clamped >= 0) clamped.toFloat() else 0f
    val animatedIdx by animateFloatAsState(
        targetValue = targetIdx,
        animationSpec = spring(
            dampingRatio = Spring.DampingRatioNoBouncy,
            stiffness = Spring.StiffnessMediumLow,
        ),
        label = "segThumbPos",
    )
    val thumbAlpha by animateFloatAsState(
        targetValue = if (clamped >= 0) 1f else 0f,
        animationSpec = tween(durationMillis = 160, easing = FastOutSlowInEasing),
        label = "segThumbAlpha",
    )

    Row(
        modifier = modifier
            .fillMaxWidth()
            .height(48.dp)
            .clip(KyokoShapes.Pill)
            .background(palette.bgSurface2)
            .padding(4.dp)
            .drawBehind {
                if (thumbAlpha > 0.005f) {
                    val segW = size.width / options.size.toFloat()
                    val left = animatedIdx * segW
                    val r = size.height / 2f
                    drawRoundRect(
                        color = palette.bgSheet.copy(alpha = thumbAlpha),
                        topLeft = Offset(left, 0f),
                        size = Size(segW, size.height),
                        cornerRadius = CornerRadius(r, r),
                    )
                    val strokePx = 1.dp.toPx()
                    drawRoundRect(
                        color = palette.borderSubtle.copy(alpha = thumbAlpha),
                        topLeft = Offset(left + strokePx / 2f, strokePx / 2f),
                        size = Size(segW - strokePx, size.height - strokePx),
                        cornerRadius = CornerRadius(r, r),
                        style = Stroke(width = strokePx),
                    )
                }
            },
        verticalAlignment = Alignment.CenterVertically,
    ) {
        options.forEachIndexed { idx, label ->
            val active = idx == clamped
            val txtColor by animateColorAsState(
                targetValue = if (active) palette.inkPrimary else palette.inkMuted,
                animationSpec = tween(durationMillis = 200, easing = FastOutSlowInEasing),
                label = "segTxt_$idx",
            )
            Box(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxHeight()
                    .clip(KyokoShapes.Pill)
                    .clickable(
                        interactionSource = remember { MutableInteractionSource() },
                        indication = null,
                        role = Role.RadioButton,
                    ) {
                        if (!active) {
                            if (hapticsAllowed) HapticsHelper.performClick(context, view)
                            onSelect(idx)
                        }
                    },
                contentAlignment = Alignment.Center,
            ) {
                val compactFont = options.size >= 5 && options.any { it.length >= 6 }
                Text(
                    text = label,
                    style = typo.caption.copy(
                        fontWeight = FontWeight.Medium,
                        fontSize = if (compactFont) 10.5.sp else typo.caption.fontSize,
                    ),
                    color = txtColor,
                    maxLines = 1,
                    softWrap = false,
                )
            }
        }
    }
}

@Composable
fun M3ETextField(
    value: String,
    onValueChange: (String) -> Unit,
    modifier: Modifier = Modifier,
    placeholder: String = "",
    label: String? = null,
    singleLine: Boolean = true,
    minLines: Int = 1,
    maxLines: Int = if (singleLine) 1 else 4,
    leadingIcon: KyokoIconName? = null,
    trailingContent: (@Composable () -> Unit)? = null,
    keyboardOptions: KeyboardOptions = KeyboardOptions.Default,
    isPassword: Boolean = false,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val textState = rememberTextFieldState(initialText = value)
    val currentValue by rememberUpdatedState(value)
    val currentOnValueChange by rememberUpdatedState(onValueChange)

    LaunchedEffect(value) {
        if (textState.text.toString() != value) {
            textState.setTextAndPlaceCursorAtEnd(value)
        }
    }
    LaunchedEffect(textState) {
        snapshotFlow { textState.text.toString() }.collect { updated ->
            if (updated != currentValue) {
                currentOnValueChange(updated)
            }
        }
    }
    Column(modifier = modifier.fillMaxWidth(), verticalArrangement = Arrangement.spacedBy(6.dp)) {
        if (!label.isNullOrBlank()) {
            Text(label, style = typo.caption, color = palette.inkSecondary, modifier = Modifier.padding(start = 4.dp))
        }
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(16.dp))
                .background(palette.bgSurface2)
                .padding(horizontal = 14.dp, vertical = 12.dp),
            verticalAlignment = if (singleLine) Alignment.CenterVertically else Alignment.Top,
            horizontalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            if (leadingIcon != null) {
                KyokoIcon(
                    leadingIcon,
                    size = 17.dp,
                    tint = palette.inkMuted,
                    modifier = Modifier.padding(top = if (singleLine) 0.dp else 2.dp),
                )
            }
            Box(modifier = Modifier.weight(1f)) {
                if (value.isEmpty()) {
                    Text(
                        text = placeholder,
                        style = typo.body,
                        color = palette.inkSubtle,
                        maxLines = if (singleLine) 1 else maxLines.coerceAtMost(3),
                        overflow = TextOverflow.Ellipsis,
                    )
                }
                if (isPassword) {
                    BasicSecureTextField(
                        state = textState,
                        textStyle = typo.body.copy(color = palette.inkPrimary),
                        cursorBrush = SolidColor(palette.accent),
                        keyboardOptions = keyboardOptions,
                        textObfuscationMode = TextObfuscationMode.Hidden,
                        modifier = Modifier.fillMaxWidth(),
                    )
                } else {
                    BasicTextField(
                        state = textState,
                        textStyle = typo.body.copy(color = palette.inkPrimary),
                        lineLimits = if (singleLine) {
                            TextFieldLineLimits.SingleLine
                        } else {
                            TextFieldLineLimits.MultiLine(
                                minHeightInLines = minLines,
                                maxHeightInLines = maxLines,
                            )
                        },
                        cursorBrush = SolidColor(palette.accent),
                        keyboardOptions = keyboardOptions,
                        modifier = Modifier.fillMaxWidth(),
                    )
                }
            }
            trailingContent?.invoke()
        }
    }
}
