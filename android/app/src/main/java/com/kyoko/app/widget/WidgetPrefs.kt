package com.kyoko.app.widget

import android.content.Context
import android.content.res.Configuration
import com.kyoko.app.R

/**
 * Per-widget appearance settings saved in SharedPreferences.
 * Works identically on Android 8.0+ (API 26+) through pre-rendered rounded XML shapes.
 */
data class WidgetConfig(
    val bgEnabled: Boolean = true,
    val bgMode: String = MODE_SYSTEM,
    /** 0 = solid card, 100 = completely see-through (snapped to steps of 10). */
    val transparency: Int = 0,
) {
    val snappedTransparency: Int
        get() = ((transparency.coerceIn(0, 100) + 5) / 10) * 10

    val effectiveOpacity: Int
        get() = if (!bgEnabled) 0 else (100 - snappedTransparency).coerceIn(0, 100)

    val isMostlyClear: Boolean
        get() = !bgEnabled || snappedTransparency >= 50

    fun resolveIsDark(context: Context): Boolean = when (bgMode.lowercase()) {
        MODE_DARK -> true
        MODE_LIGHT -> false
        else -> (context.resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) ==
            Configuration.UI_MODE_NIGHT_YES
    }

    fun bgDrawableRes(isDark: Boolean): Int {
        val op = effectiveOpacity
        if (op <= 0) return android.R.color.transparent
        return if (isDark) {
            when (op) {
                10 -> R.drawable.widget_bg_dark_a10
                20 -> R.drawable.widget_bg_dark_a20
                30 -> R.drawable.widget_bg_dark_a30
                40 -> R.drawable.widget_bg_dark_a40
                50 -> R.drawable.widget_bg_dark_a50
                60 -> R.drawable.widget_bg_dark_a60
                70 -> R.drawable.widget_bg_dark_a70
                80 -> R.drawable.widget_bg_dark_a80
                90 -> R.drawable.widget_bg_dark_a90
                else -> R.drawable.widget_bg_dark_a100
            }
        } else {
            when (op) {
                10 -> R.drawable.widget_bg_light_a10
                20 -> R.drawable.widget_bg_light_a20
                30 -> R.drawable.widget_bg_light_a30
                40 -> R.drawable.widget_bg_light_a40
                50 -> R.drawable.widget_bg_light_a50
                60 -> R.drawable.widget_bg_light_a60
                70 -> R.drawable.widget_bg_light_a70
                80 -> R.drawable.widget_bg_light_a80
                90 -> R.drawable.widget_bg_light_a90
                else -> R.drawable.widget_bg_light_a100
            }
        }
    }

    fun addCircleRes(isDark: Boolean): Int = when {
        isDark && isMostlyClear -> R.drawable.widget_add_circle_dark_clear
        isDark -> R.drawable.widget_add_circle_dark
        isMostlyClear -> R.drawable.widget_add_circle_light_clear
        else -> R.drawable.widget_add_circle_light
    }

    fun addIconRes(isDark: Boolean): Int =
        if (isDark) R.drawable.ic_widget_add_dark else R.drawable.ic_widget_add_light

    companion object {
        const val MODE_SYSTEM = "system"
        const val MODE_LIGHT = "light"
        const val MODE_DARK = "dark"
    }
}

object WidgetPrefs {
    private const val PREFS_NAME = "kyoko_widget_prefs"

    private fun key(id: Int, field: String): String = "w_${id}_$field"

    fun load(context: Context, appWidgetId: Int): WidgetConfig {
        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val bgEnabled = prefs.getBoolean(key(appWidgetId, "bg_enabled"), true)
        val bgMode = prefs.getString(key(appWidgetId, "bg_mode"), WidgetConfig.MODE_SYSTEM)
            ?: WidgetConfig.MODE_SYSTEM
        val transparency = prefs.getInt(key(appWidgetId, "transparency"), 0)
        return WidgetConfig(
            bgEnabled = bgEnabled,
            bgMode = if (bgMode in setOf(WidgetConfig.MODE_SYSTEM, WidgetConfig.MODE_LIGHT, WidgetConfig.MODE_DARK)) {
                bgMode
            } else {
                WidgetConfig.MODE_SYSTEM
            },
            transparency = transparency.coerceIn(0, 100),
        )
    }

    fun save(context: Context, appWidgetId: Int, cfg: WidgetConfig) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .putBoolean(key(appWidgetId, "bg_enabled"), cfg.bgEnabled)
            .putString(key(appWidgetId, "bg_mode"), cfg.bgMode)
            .putInt(key(appWidgetId, "transparency"), cfg.snappedTransparency)
            .apply()
    }

    fun delete(context: Context, appWidgetId: Int) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit()
            .remove(key(appWidgetId, "bg_enabled"))
            .remove(key(appWidgetId, "bg_mode"))
            .remove(key(appWidgetId, "transparency"))
            .apply()
    }
}
