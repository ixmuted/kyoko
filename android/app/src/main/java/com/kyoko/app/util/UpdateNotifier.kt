package com.kyoko.app.util

import android.content.Context
import com.kyoko.app.ui.model.AppSettingsUi
import com.kyoko.app.BuildConfig
import com.kyoko.app.service.NotificationHelper

/**
 * Checks for new Kyoko releases in the background and posts a concise notification when an update
 * arrives, then repeats the reminder every 14 days until the app is updated.
 */
object UpdateNotifier {
    const val REMINDER_INTERVAL_MS: Long = 14L * 24L * 60L * 60L * 1000L
    private const val CHECK_THROTTLE_MS: Long = 12L * 60L * 60L * 1000L

    private const val PREFS_NAME = "kyoko_update_notifier"
    private const val KEY_LAST_CHECK_AT = "last_check_at_ms"
    private const val KEY_LAST_NOTIFIED_VERSION = "last_notified_version"
    private const val KEY_LAST_NOTIFIED_AT = "last_notified_at_ms"
    private const val KEY_AUTO_UPDATE_ENABLED = "auto_update_enabled"

    fun isAutoUpdateEnabled(context: Context): Boolean =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .getBoolean(KEY_AUTO_UPDATE_ENABLED, true)

    fun setAutoUpdateEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .edit()
            .putBoolean(KEY_AUTO_UPDATE_ENABLED, enabled)
            .apply()
    }

    internal fun shouldNotify(
        latestVersion: String,
        currentVersion: String,
        lastNotifiedVersion: String,
        lastNotifiedAtMs: Long,
        nowMs: Long,
    ): Boolean {
        val latest = latestVersion.trim().trimStart('v', 'V')
        val current = currentVersion.trim().trimStart('v', 'V')
        if (latest.isEmpty() || current.isEmpty()) return false
        if (UpdateChecker.compareSemVer(latest, current) <= 0) return false
        val prev = lastNotifiedVersion.trim().trimStart('v', 'V')
        if (prev.isEmpty() || UpdateChecker.compareSemVer(latest, prev) > 0) {
            return true
        }
        if (lastNotifiedAtMs <= 0L) return true
        return (nowMs - lastNotifiedAtMs) >= REMINDER_INTERVAL_MS
    }

    suspend fun checkAndNotifyIfDue(
        context: Context,
        useBadge: Boolean,
        playSound: Boolean,
        enabled: Boolean = true,
        nowMs: Long = System.currentTimeMillis(),
        settings: AppSettingsUi? = null,
    ) {
        if (BuildConfig.PLAY_BUILD) return
        if (!enabled || !isAutoUpdateEnabled(context)) return
        if (!PermissionHelper.hasNotificationPermission(context)) return

        val prefs = context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
        val lastCheck = prefs.getLong(KEY_LAST_CHECK_AT, 0L)
        if (lastCheck > 0L && (nowMs - lastCheck) < CHECK_THROTTLE_MS) return

        val currentVersion = BuildConfig.VERSION_NAME
        val page = UpdateChecker.fetchReleasesPage(currentVersion, page = 1, perPage = 1, settings = settings).getOrNull() ?: return
        prefs.edit().putLong(KEY_LAST_CHECK_AT, nowMs).apply()

        val latest = page.items.firstOrNull() ?: return
        val latestVer = latest.tag.trim().trimStart('v', 'V')
        if (UpdateChecker.compareSemVer(latestVer, currentVersion) <= 0) {
            // User is up to date — reset reminder state so future releases notify immediately.
            prefs.edit()
                .remove(KEY_LAST_NOTIFIED_VERSION)
                .remove(KEY_LAST_NOTIFIED_AT)
                .apply()
            return
        }

        val lastNotifiedVer = prefs.getString(KEY_LAST_NOTIFIED_VERSION, "") ?: ""
        val lastNotifiedAt = prefs.getLong(KEY_LAST_NOTIFIED_AT, 0L)
        if (!shouldNotify(latestVer, currentVersion, lastNotifiedVer, lastNotifiedAt, nowMs)) return

        NotificationHelper.postUpdateNotification(
            context = context,
            version = latestVer,
            useBadge = useBadge,
            playSound = playSound,
        )
        prefs.edit()
            .putString(KEY_LAST_NOTIFIED_VERSION, latestVer)
            .putLong(KEY_LAST_NOTIFIED_AT, nowMs)
            .apply()
    }
}
