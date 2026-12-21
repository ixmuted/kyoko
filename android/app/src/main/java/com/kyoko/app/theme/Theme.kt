package com.kyoko.app.theme

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Typography
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.CompositionLocalProvider
import androidx.compose.runtime.ReadOnlyComposable

object KyokoTheme {
    val palette: KyokoPalette
        @Composable
        @ReadOnlyComposable
        get() = LocalKyokoPalette.current

    val typo: KyokoTypography
        @Composable
        @ReadOnlyComposable
        get() = LocalKyokoTypography.current
}

@Composable
fun KyokoTheme(
    themeMode: String = "dark",
    fontPresetKey: String = "editorial",
    content: @Composable () -> Unit,
) {
    val sysDark = isSystemInDarkTheme()
    val useDark = when (themeMode.lowercase()) {
        "light" -> false
        "dark" -> true
        else -> sysDark
    }
    val palette = if (useDark) DarkKyokoPalette else LightKyokoPalette
    val preset = KyokoFontPreset.fromKey(fontPresetKey)
    val typo = buildKyokoTypography(preset)

    val m3Colors = if (useDark) {
        darkColorScheme(
            primary = palette.btnPrimaryBg,
            onPrimary = palette.btnPrimaryInk,
            secondary = palette.accent,
            background = palette.bgCanvas,
            surface = palette.bgSheet,
            surfaceVariant = palette.bgSurface,
            onBackground = palette.inkPrimary,
            onSurface = palette.inkPrimary,
            onSurfaceVariant = palette.inkSecondary,
            outline = palette.borderMedium,
            error = palette.statusDanger,
        )
    } else {
        lightColorScheme(
            primary = palette.btnPrimaryBg,
            onPrimary = palette.btnPrimaryInk,
            secondary = palette.accent,
            background = palette.bgCanvas,
            surface = palette.bgSheet,
            surfaceVariant = palette.bgSurface,
            onBackground = palette.inkPrimary,
            onSurface = palette.inkPrimary,
            onSurfaceVariant = palette.inkSecondary,
            outline = palette.borderMedium,
            error = palette.statusDanger,
        )
    }

    val m3Typo = Typography(
        headlineLarge = typo.heroTitle,
        headlineMedium = typo.pageTitle,
        titleLarge = typo.sheetTitle,
        titleMedium = typo.cardTitle,
        bodyLarge = typo.body,
        bodyMedium = typo.body,
        labelMedium = typo.caption,
    )

    CompositionLocalProvider(
        LocalKyokoPalette provides palette,
        LocalKyokoTypography provides typo,
    ) {
        MaterialTheme(
            colorScheme = m3Colors,
            typography = m3Typo,
            content = content,
        )
    }
}
