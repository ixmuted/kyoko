package com.kyoko.app.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.media.AudioAttributes
import android.media.AudioManager
import android.media.Ringtone
import android.media.RingtoneManager
import android.os.Build
import androidx.core.app.NotificationCompat
import com.kyoko.app.MainActivity
import com.kyoko.app.R
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.PermissionHelper

object NotificationHelper {
    const val CHANNEL_ENGINE_NO_BADGE = "kyoko_engine_quiet"
    const val CHANNEL_ENGINE_BADGE = "kyoko_engine_badge"
    const val CHANNEL_EVENTS_NO_BADGE = "kyoko_events_quiet"
    const val CHANNEL_EVENTS_BADGE = "kyoko_events_badge"
    const val CHANNEL_EVENTS_SOUND = "kyoko_events_sound_v2"
    const val CHANNEL_EVENTS_BADGE_SOUND = "kyoko_events_badge_sound_v2"
    const val CHANNEL_UPDATES_SILENT = "kyoko_updates_quiet"
    const val CHANNEL_UPDATES_SOUND = "kyoko_updates_sound"

    private const val LEGACY_CHANNEL_EVENTS_SOUND = "kyoko_events_sound"
    private const val LEGACY_CHANNEL_EVENTS_BADGE_SOUND = "kyoko_events_badge_sound"

    const val ENGINE_NOTIFICATION_ID = 1001
    private const val UPDATE_NOTIFICATION_ID = 1002
    private const val SEEDING_STATUS_NOTIFICATION_ID = 1003
    private const val EVENT_BASE_ID = 2000

    private fun truncateName(raw: String, maxChars: Int = 56): String {
        val clean = raw.trim().replace(Regex("\\s+"), " ")
        if (clean.length <= maxChars) return clean
        return clean.take((maxChars - 1).coerceAtLeast(1)).trimEnd() + "…"
    }

    private fun defaultNotificationAudioAttributes(): AudioAttributes =
        AudioAttributes.Builder()
            .setUsage(AudioAttributes.USAGE_NOTIFICATION)
            .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
            .build()

    fun ensureChannels(context: Context) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val defaultSound = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)
        val audioAttrs = defaultNotificationAudioAttributes()

        // Remove legacy sound channels that lacked explicit AudioAttributes so Android recreates them cleanly.
        runCatching { nm.deleteNotificationChannel(LEGACY_CHANNEL_EVENTS_SOUND) }
        runCatching { nm.deleteNotificationChannel(LEGACY_CHANNEL_EVENTS_BADGE_SOUND) }

        val quietEngine = NotificationChannel(
            CHANNEL_ENGINE_NO_BADGE,
            "Active transfers",
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = "Live speed and progress while downloading"
            setShowBadge(false)
            setSound(null, null)
            enableVibration(false)
        }

        val badgeEngine = NotificationChannel(
            CHANNEL_ENGINE_BADGE,
            "Active transfers (badge)",
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = "Live progress with launcher badge"
            setShowBadge(true)
            setSound(null, null)
            enableVibration(false)
        }

        val quietEvents = NotificationChannel(
            CHANNEL_EVENTS_NO_BADGE,
            "Transfer alerts (silent)",
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = "Completion and error alerts without sound"
            setShowBadge(false)
            setSound(null, null)
            enableVibration(false)
        }

        val badgeEvents = NotificationChannel(
            CHANNEL_EVENTS_BADGE,
            "Transfer alerts (badge, silent)",
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = "Silent completion and error alerts with badge"
            setShowBadge(true)
            setSound(null, null)
            enableVibration(false)
        }

        val soundEvents = NotificationChannel(
            CHANNEL_EVENTS_SOUND,
            "Transfer alerts (sound)",
            NotificationManager.IMPORTANCE_HIGH,
        ).apply {
            description = "Completion and error alerts with sound"
            setShowBadge(false)
            setSound(defaultSound, audioAttrs)
            enableVibration(true)
        }

        val badgeSoundEvents = NotificationChannel(
            CHANNEL_EVENTS_BADGE_SOUND,
            "Transfer alerts (badge & sound)",
            NotificationManager.IMPORTANCE_HIGH,
        ).apply {
            description = "Completion and error alerts with badge and sound"
            setShowBadge(true)
            setSound(defaultSound, audioAttrs)
            enableVibration(true)
        }

        val silentUpdates = NotificationChannel(
            CHANNEL_UPDATES_SILENT,
            "App updates (silent)",
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = "Software update reminders without sound"
            setShowBadge(true)
            setSound(null, null)
            enableVibration(false)
        }

        val soundUpdates = NotificationChannel(
            CHANNEL_UPDATES_SOUND,
            "App updates (sound)",
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = "Software update reminders with sound"
            setShowBadge(true)
            setSound(defaultSound, audioAttrs)
            enableVibration(true)
        }

        nm.createNotificationChannels(
            listOf(
                quietEngine,
                badgeEngine,
                quietEvents,
                badgeEvents,
                soundEvents,
                badgeSoundEvents,
                silentUpdates,
                soundUpdates,
            ),
        )
    }

    fun buildEngineNotification(
        context: Context,
        snapshot: EngineSnapshotUi,
        useBadgeChannel: Boolean,
    ): Notification {
        val openIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPi = PendingIntent.getActivity(
            context,
            0,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val pausePi = PendingIntent.getService(
            context,
            1,
            Intent(context, KyokoService::class.java).setAction(KyokoService.ACTION_PAUSE_ALL),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val activeJobs = snapshot.jobs.filter { it.status == "downloading" || it.status == "resolving" || it.status == "checking" }
        val seedingJobs = snapshot.jobs.filter { it.status == "seeding" }
        val totalBytes = activeJobs.sumOf { it.totalBytes }
        val doneBytes = activeJobs.sumOf { it.doneBytes }
        val progressPct = if (totalBytes > 0L) ((doneBytes * 100L) / totalBytes).toInt().coerceIn(0, 100) else -1

        val redactNames = snapshot.settings.ephemeralMode
        val seedingOnly = activeJobs.isEmpty() && seedingJobs.isNotEmpty()
        val seedingPeers = seedingJobs.sumOf { it.peers }
        val title = when {
            activeJobs.size == 1 && redactNames -> "Downloading 1 transfer"
            activeJobs.size == 1 -> truncateName(activeJobs.first().name)
            activeJobs.size > 1 -> "Downloading ${activeJobs.size} transfers"
            seedingJobs.size == 1 && !redactNames -> "Seeding: ${truncateName(seedingJobs.first().name, 46)}"
            seedingJobs.isNotEmpty() -> "Seeding ${seedingJobs.size} ${if (seedingJobs.size == 1) "transfer" else "transfers"}"
            else -> "Syncing transfers"
        }

        val subtitle = buildString {
            if (snapshot.aggDl > 0L) {
                append("↓ ${Formatters.formatSpeed(snapshot.aggDl.toDouble())}")
            }
            if (snapshot.aggUl > 0L) {
                if (isNotEmpty()) append("  •  ")
                append("↑ ${Formatters.formatSpeed(snapshot.aggUl.toDouble())}")
            }
            if (totalBytes > 0L) {
                if (isNotEmpty()) append("  •  ")
                append("${Formatters.formatBytes(doneBytes)} / ${Formatters.formatBytes(totalBytes)}")
            } else if (seedingOnly && seedingPeers > 0) {
                if (isNotEmpty()) append("  •  ")
                append("$seedingPeers ${if (seedingPeers == 1) "peer" else "peers"}")
            } else if (isEmpty()) {
                append(if (seedingOnly) "Ready for peers" else "Connecting to peers…")
            }
        }

        val channelId = if (useBadgeChannel) CHANNEL_ENGINE_BADGE else CHANNEL_ENGINE_NO_BADGE
        val publicNotif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle("Kyoko")
            .setContentText("Transfer activity in progress")
            .setOngoing(true)
            .setSilent(true)
            .build()

        return NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle(title)
            .setContentText(subtitle)
            .setContentIntent(openPi)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setPublicVersion(publicNotif)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setSilent(true)
            .setSubText(if (progressPct >= 0) "$progressPct%" else null)
            .apply {
                if (progressPct >= 0) {
                    setProgress(100, progressPct, false)
                } else if (activeJobs.isNotEmpty()) {
                    setProgress(0, 0, true)
                }
            }
            .setNumber(if (useBadgeChannel) (activeJobs.size + seedingJobs.size).coerceAtLeast(0) else 0)
            .addAction(0, if (seedingOnly) "Stop seeding" else "Pause all", pausePi)
            .build()
    }

    fun postCompletionNotification(
        context: Context,
        name: String,
        isError: Boolean,
        detail: String,
        useBadge: Boolean,
        playSound: Boolean,
        notificationKey: String = name,
        redactContent: Boolean = false,
    ) {
        if (!PermissionHelper.hasNotificationPermission(context)) return
        ensureChannels(context)
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val defaultSound = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)
        val openIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPi = PendingIntent.getActivity(
            context,
            10,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val channelId = when {
            useBadge && playSound -> CHANNEL_EVENTS_BADGE_SOUND
            playSound -> CHANNEL_EVENTS_SOUND
            useBadge -> CHANNEL_EVENTS_BADGE
            else -> CHANNEL_EVENTS_NO_BADGE
        }
        val shortName = if (redactContent) "Transfer" else truncateName(name)
        val shortDetail = truncateName(detail, 72)
        val publicTitle = if (isError) "Transfer failed" else "Transfer complete"
        val publicNotif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle(publicTitle)
            .setContentText("Open Kyoko to view details")
            .setAutoCancel(true)
            .apply {
                if (!playSound) setSilent(true) else setSound(defaultSound)
            }
            .build()

        val notif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle(if (isError) "Download failed" else "Download complete")
            .setContentText(if (isError) "$shortName: $shortDetail" else shortName)
            .setContentIntent(openPi)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setPublicVersion(publicNotif)
            .setAutoCancel(true)
            .setPriority(if (playSound) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
            .apply {
                if (!playSound) {
                    setSilent(true)
                } else {
                    setSound(defaultSound)
                    setDefaults(NotificationCompat.DEFAULT_VIBRATE)
                }
            }
            .build()

        val key = notificationKey.ifBlank { name }
        val notifId = EVENT_BASE_ID + ((key.hashCode() and 0x7FFFFFFF) % 60_000)
        nm.notify(notifId, notif)
    }


    fun postSeedingNotification(
        context: Context,
        name: String,
        useBadge: Boolean,
        playSound: Boolean,
        notificationKey: String = name,
        redactContent: Boolean = false,
    ) {
        if (!PermissionHelper.hasNotificationPermission(context)) return
        ensureChannels(context)
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val defaultSound = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)
        val openIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPi = PendingIntent.getActivity(
            context,
            15,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val channelId = when {
            useBadge && playSound -> CHANNEL_EVENTS_BADGE_SOUND
            playSound -> CHANNEL_EVENTS_SOUND
            useBadge -> CHANNEL_EVENTS_BADGE
            else -> CHANNEL_EVENTS_NO_BADGE
        }
        val shortName = if (redactContent) "Transfer" else truncateName(name)
        val publicNotif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle("Seeding started")
            .setContentText("Open Kyoko to view details")
            .setAutoCancel(true)
            .apply {
                if (!playSound) setSilent(true) else setSound(defaultSound)
            }
            .build()

        val notif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle("Seeding started")
            .setContentText(shortName)
            .setContentIntent(openPi)
            .setVisibility(NotificationCompat.VISIBILITY_PRIVATE)
            .setPublicVersion(publicNotif)
            .setAutoCancel(true)
            .setPriority(if (playSound) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
            .apply {
                if (!playSound) {
                    setSilent(true)
                } else {
                    setSound(defaultSound)
                    setDefaults(NotificationCompat.DEFAULT_VIBRATE)
                }
            }
            .build()

        val key = "seed:" + notificationKey.ifBlank { name }
        val notifId = EVENT_BASE_ID + ((key.hashCode() and 0x7FFFFFFF) % 60_000)
        nm.notify(notifId, notif)
    }

    fun updateStandaloneSeedingNotification(
        context: Context,
        snapshot: EngineSnapshotUi,
        enabled: Boolean,
    ) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val seedingJobs = snapshot.jobs.filter { it.status.equals("seeding", ignoreCase = true) }
        if (!enabled || seedingJobs.isEmpty() || !PermissionHelper.hasNotificationPermission(context)) {
            nm.cancel(SEEDING_STATUS_NOTIFICATION_ID)
            return
        }
        ensureChannels(context)
        val notif = buildEngineNotification(
            context = context,
            snapshot = snapshot,
            useBadgeChannel = snapshot.settings.notifyBadge,
        )
        nm.notify(SEEDING_STATUS_NOTIFICATION_ID, notif)
    }

    fun postUpdateNotification(
        context: Context,
        version: String,
        useBadge: Boolean,
        playSound: Boolean,
    ) {
        if (!PermissionHelper.hasNotificationPermission(context)) return
        ensureChannels(context)
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val defaultSound = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION)
        val openIntent = Intent(context, MainActivity::class.java).apply {
            action = MainActivity.ACTION_OPEN_UPDATES
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPi = PendingIntent.getActivity(
            context,
            20,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val channelId = if (playSound) CHANNEL_UPDATES_SOUND else CHANNEL_UPDATES_SILENT
        val cleanVer = version.trim().trimStart('v', 'V')
        val notif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle("Kyoko update available")
            .setContentText("Version $cleanVer is ready to install.")
            .setContentIntent(openPi)
            .setAutoCancel(true)
            .setNumber(if (useBadge) 1 else 0)
            .apply {
                if (!playSound) {
                    setSilent(true)
                } else {
                    setSound(defaultSound)
                    setDefaults(NotificationCompat.DEFAULT_VIBRATE)
                }
            }
            .build()
        nm.notify(UPDATE_NOTIFICATION_ID, notif)
    }

    @Volatile
    private var activePreviewRingtone: Ringtone? = null

    fun playPreviewSound(context: Context) {
        runCatching {
            val am = context.getSystemService(Context.AUDIO_SERVICE) as? AudioManager
            if (am != null) {
                if (am.ringerMode != AudioManager.RINGER_MODE_NORMAL) return
                val curVol = am.getStreamVolume(AudioManager.STREAM_NOTIFICATION)
                if (curVol <= 0) return
            }
            val uri = RingtoneManager.getDefaultUri(RingtoneManager.TYPE_NOTIFICATION) ?: return
            runCatching { activePreviewRingtone?.stop() }
            val ringtone = RingtoneManager.getRingtone(context.applicationContext, uri) ?: return
            ringtone.audioAttributes = AudioAttributes.Builder()
                .setUsage(AudioAttributes.USAGE_NOTIFICATION)
                .setContentType(AudioAttributes.CONTENT_TYPE_SONIFICATION)
                .build()
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                ringtone.isLooping = false
            }
            activePreviewRingtone = ringtone
            ringtone.play()
        }
    }
}
