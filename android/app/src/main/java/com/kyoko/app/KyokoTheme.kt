package com.kyoko.app

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp

@Immutable
data class KyokoPalette(
    val isDark: Boolean,
    val canvas: Color,
    val sheet: Color,
    val card: Color,
    val surface2: Color,
    val surface3: Color,
    val border: Color,
    val borderHairline: Color,
    val ink: Color,
    val inkSecondary: Color,
    val inkMuted: Color,
    val brand: Color,
    val accent: Color,
    val accentTint: Color,
    val toggleOn: Color,
    val toggleOff: Color,
    val ok: Color,
    val okSoft: Color,
    val warn: Color,
    val warnSoft: Color,
    val err: Color,
    val errSoft: Color,
    val activeSoft: Color,
)

private val DarkPalette = KyokoPalette(
    isDark = true,
    canvas = Color(0xFF0B0B0B),
    sheet = Color(0xFF141413),
    card = Color(0xFF141413),
    surface2 = Color(0xFF1F1F21),
    surface3 = Color(0xFF2B2B2E),
    border = Color(0xFF27272A),
    borderHairline = Color(0x14FAF9F5),
    ink = Color(0xFFF3F2EE),
    inkSecondary = Color(0xFFBEBCB3),
    inkMuted = Color(0xFF8F8D85),
    brand = Color(0xFFD97757),
    accent = Color(0xFF4C8DF6),
    accentTint = Color(0xFF22324A),
    toggleOn = Color(0xFF2F7CF6),
    toggleOff = Color(0xFF3F3F42),
    ok = Color(0xFF63BC94),
    okSoft = Color(0x2663BC94),
    warn = Color(0xFFE2A84B),
    warnSoft = Color(0x26E2A84B),
    err = Color(0xFFF28B82),
    errSoft = Color(0x29E8574D),
    activeSoft = Color(0x294C8DF6),
)

private val LightPalette = KyokoPalette(
    isDark = false,
    canvas = Color(0xFFFAF9F5),
    sheet = Color(0xFFFFFFFF),
    card = Color(0xFFFFFFFF),
    surface2 = Color(0xFFF2F0E8),
    surface3 = Color(0xFFE6E3DA),
    border = Color(0xFFE4E2DC),
    borderHairline = Color(0x141F1E1D),
    ink = Color(0xFF1F1E1D),
    inkSecondary = Color(0xFF5E5D59),
    inkMuted = Color(0xFF85837B),
    brand = Color(0xFFC6613F),
    accent = Color(0xFF1A73E8),
    accentTint = Color(0xFFE8F0FE),
    toggleOn = Color(0xFF2563EB),
    toggleOff = Color(0xFFD1D1D6),
    ok = Color(0xFF15803D),
    okSoft = Color(0x1F16803D),
    warn = Color(0xFF9A4A06),
    warnSoft = Color(0x1FB45309),
    err = Color(0xFFC5221F),
    errSoft = Color(0x1FD93025),
    activeSoft = Color(0x1F1A73E8),
)

val LocalKyokoPalette = staticCompositionLocalOf { DarkPalette }

val KyokoColors: KyokoPalette
    @Composable get() = LocalKyokoPalette.current

private val KyokoDarkScheme = darkColorScheme(
    primary = DarkPalette.accent,
    onPrimary = Color.White,
    primaryContainer = DarkPalette.accentTint,
    onPrimaryContainer = Color(0xFFD6E3FF),
    secondary = DarkPalette.brand,
    onSecondary = Color.White,
    secondaryContainer = Color(0xFF33201A),
    onSecondaryContainer = Color(0xFFFFD8CC),
    background = DarkPalette.canvas,
    onBackground = DarkPalette.ink,
    surface = DarkPalette.sheet,
    onSurface = DarkPalette.ink,
    surfaceVariant = DarkPalette.surface2,
    onSurfaceVariant = DarkPalette.inkMuted,
    outline = DarkPalette.border,
    error = DarkPalette.err,
    onError = Color.White
)

private val KyokoLightScheme = lightColorScheme(
    primary = LightPalette.accent,
    onPrimary = Color.White,
    primaryContainer = LightPalette.accentTint,
    onPrimaryContainer = Color(0xFF072B5E),
    secondary = LightPalette.brand,
    onSecondary = Color.White,
    secondaryContainer = Color(0xFFFFE4DB),
    onSecondaryContainer = Color(0xFF3D1407),
    background = LightPalette.canvas,
    onBackground = LightPalette.ink,
    surface = LightPalette.sheet,
    onSurface = LightPalette.ink,
    surfaceVariant = LightPalette.surface2,
    onSurfaceVariant = LightPalette.inkMuted,
    outline = LightPalette.border,
    error = LightPalette.err,
    onError = Color.White
)

private val KyokoTypography = Typography(
    headlineSmall = TextStyle(
        fontFamily = FontFamily.Serif,
        fontWeight = FontWeight.Medium,
        fontSize = 24.sp,
        lineHeight = 30.sp,
        letterSpacing = (-0.3).sp
    ),
    titleLarge = TextStyle(
        fontFamily = FontFamily.Serif,
        fontWeight = FontWeight.Medium,
        fontSize = 22.sp,
        lineHeight = 28.sp,
        letterSpacing = (-0.2).sp
    ),
    titleMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.SemiBold,
        fontSize = 16.sp,
        lineHeight = 22.sp
    ),
    titleSmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 14.5.sp,
        lineHeight = 20.sp
    ),
    bodyMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 14.sp,
        lineHeight = 20.sp
    ),
    bodySmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Normal,
        fontSize = 12.5.sp,
        lineHeight = 17.sp
    ),
    labelMedium = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 11.5.sp,
        lineHeight = 15.sp
    ),
    labelSmall = TextStyle(
        fontFamily = FontFamily.SansSerif,
        fontWeight = FontWeight.Medium,
        fontSize = 11.sp,
        lineHeight = 14.sp
    )
)

@Composable
fun KyokoTheme(
    themeMode: String = "system",
    content: @Composable () -> Unit
) {
    val dark = when (themeMode.lowercase()) {
        "dark" -> true
        "light" -> false
        else -> isSystemInDarkTheme()
    }
    val palette = if (dark) DarkPalette else LightPalette
    CompositionLocalProvider(LocalKyokoPalette provides palette) {
        MaterialTheme(
            colorScheme = if (dark) KyokoDarkScheme else KyokoLightScheme,
            typography = KyokoTypography,
            content = content
        )
    }
}
