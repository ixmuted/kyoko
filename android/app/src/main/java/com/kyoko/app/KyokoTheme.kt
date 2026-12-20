package com.kyoko.app

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.ui.graphics.Color

private val KyokoDarkColors = darkColorScheme(
    primary = Color(0xFFD97757),
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFF33201A),
    onPrimaryContainer = Color(0xFFFFD8CC),
    secondary = Color(0xFF4C8DF6),
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFF1A283D),
    onSecondaryContainer = Color(0xFFD6E3FF),
    background = Color(0xFF0B0B0B),
    onBackground = Color(0xFFF3F2EE),
    surface = Color(0xFF161615),
    onSurface = Color(0xFFF3F2EE),
    surfaceVariant = Color(0xFF222220),
    onSurfaceVariant = Color(0xFFA7A59E),
    outline = Color(0xFF2E2E2B),
    error = Color(0xFFEF5350),
    onError = Color(0xFFFFFFFF)
)

private val KyokoLightColors = lightColorScheme(
    primary = Color(0xFFC96442),
    onPrimary = Color(0xFFFFFFFF),
    primaryContainer = Color(0xFFFFE4DB),
    onPrimaryContainer = Color(0xFF3D1407),
    secondary = Color(0xFF1A73E8),
    onSecondary = Color(0xFFFFFFFF),
    secondaryContainer = Color(0xFFDCE9FF),
    onSecondaryContainer = Color(0xFF072B5E),
    background = Color(0xFFFAF9F5),
    onBackground = Color(0xFF141413),
    surface = Color(0xFFFFFFFF),
    onSurface = Color(0xFF141413),
    surfaceVariant = Color(0xFFF0EFEA),
    onSurfaceVariant = Color(0xFF5F5E59),
    outline = Color(0xFFE0DED8),
    error = Color(0xFFD32F2F),
    onError = Color(0xFFFFFFFF)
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
    MaterialTheme(
        colorScheme = if (dark) KyokoDarkColors else KyokoLightColors,
        content = content
    )
}
