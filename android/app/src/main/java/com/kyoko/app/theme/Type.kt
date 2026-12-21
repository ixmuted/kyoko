package com.kyoko.app.theme

import androidx.compose.runtime.Immutable
import androidx.compose.runtime.staticCompositionLocalOf
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.sp
import com.kyoko.app.R

val FrauncesFamily = FontFamily(
    Font(R.font.fraunces_regular, FontWeight.Normal),
    Font(R.font.fraunces_semibold, FontWeight.Medium),
    Font(R.font.fraunces_semibold, FontWeight.SemiBold),
    Font(R.font.fraunces_bold, FontWeight.Bold),
)

val DmSansFamily = FontFamily(
    Font(R.font.dm_sans_regular, FontWeight.Normal),
    Font(R.font.dm_sans_medium, FontWeight.Medium),
    Font(R.font.dm_sans_semibold, FontWeight.SemiBold),
    Font(R.font.dm_sans_bold, FontWeight.Bold),
)

val PlusJakartaFamily = FontFamily(
    Font(R.font.plus_jakarta_regular, FontWeight.Normal),
    Font(R.font.plus_jakarta_medium, FontWeight.Medium),
    Font(R.font.plus_jakarta_semibold, FontWeight.SemiBold),
    Font(R.font.plus_jakarta_bold, FontWeight.Bold),
)

val BricolageFamily = FontFamily(
    Font(R.font.bricolage_medium, FontWeight.Normal),
    Font(R.font.bricolage_medium, FontWeight.Medium),
    Font(R.font.bricolage_semibold, FontWeight.SemiBold),
    Font(R.font.bricolage_bold, FontWeight.Bold),
)

val IbmPlexMonoFamily = FontFamily(
    Font(R.font.ibm_plex_mono_regular, FontWeight.Normal),
    Font(R.font.ibm_plex_mono_medium, FontWeight.Medium),
    Font(R.font.ibm_plex_mono_semibold, FontWeight.SemiBold),
)

enum class KyokoFontPreset(val key: String, val label: String, val subtitle: String) {
    EDITORIAL("editorial", "Atelier", "Fraunces display + DM Sans"),
    MODERN("sans", "Modern Sans", "Bricolage + Plus Jakarta Sans"),
    SERIF("serif", "Classic Serif", "Fraunces throughout"),
    SYSTEM("system", "System", "Android system default");

    companion object {
        fun fromKey(raw: String): KyokoFontPreset = when (raw.trim().lowercase()) {
            "sans" -> MODERN
            "serif" -> SERIF
            "system" -> SYSTEM
            else -> EDITORIAL
        }
    }
}

@Immutable
data class KyokoTypography(
    val display: FontFamily,
    val ui: FontFamily,
    val mono: FontFamily,
    val heroTitle: TextStyle,
    val pageTitle: TextStyle,
    val sheetTitle: TextStyle,
    val sectionTitle: TextStyle,
    val cardTitle: TextStyle,
    val body: TextStyle,
    val bodyMedium: TextStyle,
    val caption: TextStyle,
    val statValue: TextStyle,
    val monoMetric: TextStyle,
    val monoCode: TextStyle,
)

fun buildKyokoTypography(preset: KyokoFontPreset): KyokoTypography {
    val (disp, ui, mono) = when (preset) {
        KyokoFontPreset.EDITORIAL -> Triple(FrauncesFamily, DmSansFamily, IbmPlexMonoFamily)
        KyokoFontPreset.MODERN -> Triple(BricolageFamily, PlusJakartaFamily, IbmPlexMonoFamily)
        KyokoFontPreset.SERIF -> Triple(FrauncesFamily, FrauncesFamily, IbmPlexMonoFamily)
        KyokoFontPreset.SYSTEM -> Triple(FontFamily.SansSerif, FontFamily.SansSerif, FontFamily.Monospace)
    }

    return KyokoTypography(
        display = disp,
        ui = ui,
        mono = mono,
        heroTitle = TextStyle(
            fontFamily = disp,
            fontWeight = FontWeight.Medium,
            fontSize = 31.sp,
            lineHeight = 36.sp,
            letterSpacing = (-0.6).sp,
        ),
        pageTitle = TextStyle(
            fontFamily = disp,
            fontWeight = FontWeight.SemiBold,
            fontSize = 20.sp,
            lineHeight = 26.sp,
            letterSpacing = (-0.3).sp,
        ),
        sheetTitle = TextStyle(
            fontFamily = disp,
            fontWeight = FontWeight.SemiBold,
            fontSize = 20.sp,
            lineHeight = 25.sp,
            letterSpacing = (-0.25).sp,
        ),
        sectionTitle = TextStyle(
            fontFamily = ui,
            fontWeight = FontWeight.SemiBold,
            fontSize = 13.sp,
            lineHeight = 18.sp,
            letterSpacing = 0.15.sp,
        ),
        cardTitle = TextStyle(
            fontFamily = ui,
            fontWeight = FontWeight.SemiBold,
            fontSize = 15.sp,
            lineHeight = 20.sp,
        ),
        body = TextStyle(
            fontFamily = ui,
            fontWeight = FontWeight.Normal,
            fontSize = 14.sp,
            lineHeight = 20.sp,
        ),
        bodyMedium = TextStyle(
            fontFamily = ui,
            fontWeight = FontWeight.Medium,
            fontSize = 14.sp,
            lineHeight = 20.sp,
        ),
        caption = TextStyle(
            fontFamily = ui,
            fontWeight = FontWeight.Normal,
            fontSize = 12.5.sp,
            lineHeight = 17.sp,
        ),
        statValue = TextStyle(
            fontFamily = mono,
            fontWeight = FontWeight.SemiBold,
            fontSize = 19.sp,
            lineHeight = 23.sp,
            fontFeatureSettings = "tnum",
        ),
        monoMetric = TextStyle(
            fontFamily = mono,
            fontWeight = FontWeight.Medium,
            fontSize = 12.sp,
            lineHeight = 16.sp,
            fontFeatureSettings = "tnum",
        ),
        monoCode = TextStyle(
            fontFamily = mono,
            fontWeight = FontWeight.Normal,
            fontSize = 12.sp,
            lineHeight = 17.sp,
        ),
    )
}

val LocalKyokoTypography = staticCompositionLocalOf {
    buildKyokoTypography(KyokoFontPreset.EDITORIAL)
}
