package com.kyoko.app.widget

import android.app.Activity
import android.appwidget.AppWidgetManager
import android.content.Intent
import android.content.res.Configuration
import android.graphics.Color as AndroidColor
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.RadioButton
import androidx.compose.material3.RadioButtonDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.rememberSliderState
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.shadow
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Shadow
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.kyoko.app.R
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3EToggleRow
import kotlin.math.roundToInt

/**
 * Widget appearance editor launched when adding a widget (Android 8.0+)
 * or when long-pressing the widget and tapping Settings (Android 9+).
 */
class KyokoWidgetConfigActivity : ComponentActivity() {

    private var appWidgetId: Int = AppWidgetManager.INVALID_APPWIDGET_ID

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        appWidgetId = intent?.extras?.getInt(
            AppWidgetManager.EXTRA_APPWIDGET_ID,
            AppWidgetManager.INVALID_APPWIDGET_ID,
        ) ?: AppWidgetManager.INVALID_APPWIDGET_ID

        val cancelResult = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
        setResult(Activity.RESULT_CANCELED, cancelResult)

        if (appWidgetId == AppWidgetManager.INVALID_APPWIDGET_ID) {
            finish()
            return
        }

        val initialConfig = WidgetPrefs.load(this, appWidgetId)
        val systemDark = (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) ==
            Configuration.UI_MODE_NIGHT_YES

        enableEdgeToEdge(
            statusBarStyle = if (systemDark) {
                SystemBarStyle.dark(AndroidColor.rgb(11, 11, 11))
            } else {
                SystemBarStyle.light(AndroidColor.rgb(243, 241, 236), AndroidColor.rgb(20, 20, 19))
            },
            navigationBarStyle = if (systemDark) {
                SystemBarStyle.dark(AndroidColor.rgb(11, 11, 11))
            } else {
                SystemBarStyle.light(AndroidColor.rgb(243, 241, 236), AndroidColor.rgb(20, 20, 19))
            },
        )

        setContent {
            KyokoTheme(themeMode = if (systemDark) "dark" else "light", fontPresetKey = "sans") {
                WidgetConfigScreen(
                    initialConfig = initialConfig,
                    onCancel = { finish() },
                    onSave = { updated ->
                        WidgetPrefs.save(this, appWidgetId, updated)
                        KyokoDownloadsWidgetProvider.updateWidget(this, appWidgetId)
                        val result = Intent().putExtra(AppWidgetManager.EXTRA_APPWIDGET_ID, appWidgetId)
                        setResult(Activity.RESULT_OK, result)
                        finish()
                    },
                )
            }
        }
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun WidgetConfigScreen(
    initialConfig: WidgetConfig,
    onCancel: () -> Unit,
    onSave: (WidgetConfig) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val systemDark = isSystemInDarkTheme()

    var bgEnabled by remember { mutableStateOf(initialConfig.bgEnabled) }
    var bgMode by remember { mutableStateOf(initialConfig.bgMode) }
    val sliderState = rememberSliderState(
        value = initialConfig.snappedTransparency.toFloat(),
        steps = 9,
        trackRange = 0f..100f,
    )

    val draftConfig = WidgetConfig(
        bgEnabled = bgEnabled,
        bgMode = bgMode,
        transparency = sliderState.value.roundToInt(),
    )
    val previewIsDark = when (bgMode) {
        WidgetConfig.MODE_DARK -> true
        WidgetConfig.MODE_LIGHT -> false
        else -> systemDark
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(palette.bgCanvas)
            .statusBarsPadding()
            .navigationBarsPadding(),
    ) {
        Column(
            modifier = Modifier
                .weight(1f)
                .verticalScroll(rememberScrollState())
                .padding(horizontal = 18.dp),
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Spacer(modifier = Modifier.height(6.dp))
            Text(
                text = "Widget settings",
                style = typo.pageTitle,
                color = palette.inkPrimary,
            )

            WidgetLivePreview(
                config = draftConfig,
                isDark = previewIsDark,
            )

            M3ECardGroup {
                M3EToggleRow(
                    title = "Background",
                    subtitle = "Show a card behind your downloads",
                    checked = bgEnabled,
                    onCheckedChange = { bgEnabled = it },
                )
            }

            Column(verticalArrangement = Arrangement.spacedBy(6.dp)) {
                M3ESectionLabel("Color")
                Text(
                    text = "Sets the card and text colors",
                    style = typo.caption,
                    color = palette.inkMuted,
                    modifier = Modifier.padding(horizontal = 4.dp),
                )
                val modes = listOf(
                    WidgetConfig.MODE_SYSTEM to "Match phone setting",
                    WidgetConfig.MODE_LIGHT to "Light",
                    WidgetConfig.MODE_DARK to "Dark",
                )
                M3ECardGroup {
                    modes.forEachIndexed { idx, (key, label) ->
                        M3ESegmentedItem(
                            index = idx,
                            count = modes.size,
                            onClick = { bgMode = key },
                        ) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(10.dp),
                            ) {
                                RadioButton(
                                    selected = bgMode == key,
                                    onClick = { bgMode = key },
                                    colors = RadioButtonDefaults.colors(
                                        selectedColor = palette.accent,
                                        unselectedColor = palette.inkMuted,
                                    ),
                                )
                                Text(
                                    text = label,
                                    style = typo.cardTitle,
                                    color = palette.inkPrimary,
                                )
                            }
                        }
                    }
                }
            }

            Column(
                modifier = Modifier.alpha(if (bgEnabled) 1f else 0.45f),
                verticalArrangement = Arrangement.spacedBy(6.dp),
            ) {
                M3ESectionLabel("Transparency")
                M3ECardGroup {
                    M3ESegmentedItem(index = 0, count = 1) {
                        Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                                verticalAlignment = Alignment.CenterVertically,
                            ) {
                                Text(
                                    text = "See through the card",
                                    style = typo.caption,
                                    color = palette.inkMuted,
                                )
                                Text(
                                    text = "${draftConfig.snappedTransparency}%",
                                    style = typo.monoMetric,
                                    color = palette.inkPrimary,
                                )
                            }
                            Slider(
                                state = sliderState,
                                onValueChange = { sliderState.value = it },
                                enabled = bgEnabled,
                                colors = SliderDefaults.colors(
                                    thumbColor = palette.accent,
                                    activeTrackColor = palette.accent,
                                    inactiveTrackColor = palette.borderMedium,
                                ),
                            )
                            Row(
                                modifier = Modifier.fillMaxWidth(),
                                horizontalArrangement = Arrangement.SpaceBetween,
                            ) {
                                Text("Solid", style = typo.caption, color = palette.inkSubtle)
                                Text("Clear", style = typo.caption, color = palette.inkSubtle)
                            }
                        }
                    }
                }
            }

            Spacer(modifier = Modifier.height(8.dp))
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .padding(horizontal = 18.dp, vertical = 14.dp),
            horizontalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            M3EPillButton(
                text = "Cancel",
                onClick = onCancel,
                modifier = Modifier.weight(1f),
            )
            M3EPillButton(
                text = "Save",
                primary = true,
                onClick = { onSave(draftConfig) },
                modifier = Modifier.weight(1f),
            )
        }
    }
}

@Composable
private fun WidgetLivePreview(
    config: WidgetConfig,
    isDark: Boolean,
) {
    val headingFont = remember { FontFamily(Font(R.font.plus_jakarta_bold, FontWeight.Bold)) }
    val bodyFont = remember { FontFamily(Font(R.font.plus_jakarta_semibold, FontWeight.SemiBold)) }
    val metaFont = remember { FontFamily(Font(R.font.dm_sans_medium, FontWeight.Medium)) }

    val opacity = config.effectiveOpacity / 100f
    val clearBg = config.isMostlyClear
    val cardColor = (if (isDark) Color.Black else Color.White).copy(alpha = opacity)
    val inkPrimary = if (isDark) Color.White else Color(0xFF141413)
    val statusCoral = if (isDark) Color(0xFFE67E56) else Color(0xFFC95E3C)
    val ringActive = if (isDark) Color(0xFF7B68EE) else Color(0xFF6D5AE6)
    val ringTrack = when {
        isDark && clearBg -> Color(0x55FFFFFF)
        isDark -> Color(0xFF232329)
        clearBg -> Color(0x44000000)
        else -> Color(0x246D5AE6)
    }
    val dividerColor = when {
        isDark && clearBg -> Color(0x40FFFFFF)
        isDark -> Color(0xFF222222)
        clearBg -> Color(0x28000000)
        else -> Color(0xFFECECEC)
    }
    val addBg = when {
        isDark && clearBg -> Color(0x73000000)
        isDark -> Color(0xFF262626)
        clearBg -> Color(0xA6FFFFFF)
        else -> Color(0xFFF0F0F0)
    }
    val textShadow = when {
        clearBg && isDark -> Shadow(color = Color(0x99000000), offset = Offset(0f, 1.5f), blurRadius = 5f)
        clearBg -> Shadow(color = Color(0x66FFFFFF), offset = Offset(0f, 1.5f), blurRadius = 5f)
        else -> null
    }

    val backdropColors = if (isDark) {
        listOf(Color(0xFF1E3A34), Color(0xFF2A2438), Color(0xFF3E2921))
    } else {
        listOf(Color(0xFFC8E1DA), Color(0xFFDCD8F0), Color(0xFFF2DFD3))
    }

    Box(
        modifier = Modifier
            .fillMaxWidth()
            .clip(RoundedCornerShape(24.dp))
            .background(Brush.linearGradient(backdropColors))
            .padding(18.dp),
        contentAlignment = Alignment.Center,
    ) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(RoundedCornerShape(28.dp))
                .background(cardColor)
                .padding(horizontal = 18.dp, vertical = 14.dp),
            verticalArrangement = Arrangement.spacedBy(10.dp),
        ) {
            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Text(
                    text = "Downloads",
                    fontFamily = headingFont,
                    fontSize = 20.sp,
                    color = inkPrimary,
                    style = androidx.compose.ui.text.TextStyle(shadow = textShadow),
                    modifier = Modifier.weight(1f),
                )
                Box(
                    modifier = Modifier
                        .size(34.dp)
                        .clip(CircleShape)
                        .background(addBg),
                    contentAlignment = Alignment.Center,
                ) {
                    Canvas(modifier = Modifier.size(16.dp)) {
                        val stroke = 1.7.dp.toPx()
                        val pad = 1.5.dp.toPx()
                        val mid = size.width / 2f
                        drawLine(
                            color = inkPrimary,
                            start = Offset(mid, pad),
                            end = Offset(mid, size.height - pad),
                            strokeWidth = stroke,
                            cap = StrokeCap.Round,
                        )
                        drawLine(
                            color = inkPrimary,
                            start = Offset(pad, size.height / 2f),
                            end = Offset(size.width - pad, size.height / 2f),
                            strokeWidth = stroke,
                            cap = StrokeCap.Round,
                        )
                    }
                }
            }

            PreviewRow(
                title = "Fedora Workstation 42",
                meta = "1% · Paused",
                pct = 1f,
                fullRing = true,
                ringActive = ringActive,
                ringTrack = ringTrack,
                inkPrimary = inkPrimary,
                statusCoral = statusCoral,
                bodyFont = bodyFont,
                metaFont = metaFont,
                shadow = textShadow,
            )

            HorizontalDivider(
                modifier = Modifier.padding(start = 36.dp),
                thickness = 1.dp,
                color = dividerColor,
            )

            PreviewRow(
                title = "Ubuntu Desktop ISO",
                meta = "64%",
                pct = 64f,
                fullRing = false,
                ringActive = ringActive,
                ringTrack = ringTrack,
                inkPrimary = inkPrimary,
                statusCoral = statusCoral,
                bodyFont = bodyFont,
                metaFont = metaFont,
                shadow = textShadow,
            )
        }
    }
}

@Composable
private fun PreviewRow(
    title: String,
    meta: String,
    pct: Float,
    fullRing: Boolean,
    ringActive: Color,
    ringTrack: Color,
    inkPrimary: Color,
    statusCoral: Color,
    bodyFont: FontFamily,
    metaFont: FontFamily,
    shadow: Shadow?,
) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(vertical = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Canvas(modifier = Modifier.size(22.dp)) {
            val stroke = 2.2.dp.toPx()
            val inset = stroke / 2f
            val arcSize = Size(size.width - stroke, size.height - stroke)
            drawOval(
                color = ringTrack,
                topLeft = Offset(inset, inset),
                size = arcSize,
                style = Stroke(width = stroke),
            )
            drawArc(
                color = ringActive,
                startAngle = -90f,
                sweepAngle = if (fullRing) 360f else (pct / 100f) * 360f,
                useCenter = false,
                topLeft = Offset(inset, inset),
                size = arcSize,
                style = Stroke(width = stroke, cap = StrokeCap.Round),
            )
        }
        Spacer(modifier = Modifier.size(14.dp))
        Text(
            text = title,
            fontFamily = bodyFont,
            fontSize = 16.sp,
            color = inkPrimary,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            style = androidx.compose.ui.text.TextStyle(shadow = shadow),
            modifier = Modifier.weight(1f),
        )
        Spacer(modifier = Modifier.size(10.dp))
        Text(
            text = meta,
            fontFamily = metaFont,
            fontSize = 13.sp,
            color = statusCoral,
            maxLines = 1,
            style = androidx.compose.ui.text.TextStyle(shadow = shadow),
        )
    }
}
