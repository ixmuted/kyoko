package com.kyoko.app.service

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Context
import android.content.Intent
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

    const val ENGINE_NOTIFICATION_ID = 1001
    private const val EVENT_BASE_ID = 2000

    fun ensureChannels(context: Context) {
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager

        val quietEngine = NotificationChannel(
            CHANNEL_ENGINE_NO_BADGE,
            "Kyoko Engine (Silent)",
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = "Persistent background transfer engine status without launcher badge"
            setShowBadge(false)
            setSound(null, null)
            enableVibration(false)
        }

        val badgeEngine = NotificationChannel(
            CHANNEL_ENGINE_BADGE,
            "Kyoko Engine (With Badge)",
            NotificationManager.IMPORTANCE_LOW,
        ).apply {
            description = "Persistent background transfer engine status with launcher badge"
            setShowBadge(true)
            setSound(null, null)
            enableVibration(false)
        }

        val quietEvents = NotificationChannel(
            CHANNEL_EVENTS_NO_BADGE,
            "Transfer Alerts (Silent)",
            NotificationManager.IMPORTANCE_DEFAULT,
        ).apply {
            description = "Completion and error notifications without launcher badge"
            setShowBadge(false)
            setSound(null, null)
        }

        val badgeEvents = NotificationChannel(
            CHANNEL_EVENTS_BADGE,
            "Transfer Alerts",
            NotificationManager.IMPORTANCE_HIGH,
        ).apply {
            description = "Completion and error notifications with sound/badge"
            setShowBadge(true)
        }

        nm.createNotificationChannels(listOf(quietEngine, badgeEngine, quietEvents, badgeEvents))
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

        val hasRunning = snapshot.activeCnt > 0 || snapshot.queuedCnt > 0
        val toggleAction = if (hasRunning) {
            val pi = PendingIntent.getService(
                context,
                1,
                Intent(context, KyokoService::class.java).setAction(KyokoService.ACTION_PAUSE_ALL),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            NotificationCompat.Action(0, "Pause all", pi)
        } else {
            val pi = PendingIntent.getService(
                context,
                2,
                Intent(context, KyokoService::class.java).setAction(KyokoService.ACTION_RESUME_ALL),
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
            )
            NotificationCompat.Action(0, "Resume all", pi)
        }

        val stopPi = PendingIntent.getService(
            context,
            3,
            Intent(context, KyokoService::class.java).setAction(KyokoService.ACTION_STOP_ENGINE),
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )

        val title = when {
            snapshot.activeCnt > 0 ->
                "${snapshot.activeCnt} active • ↓ ${Formatters.formatSpeed(snapshot.aggDl.toDouble())}  ↑ ${Formatters.formatSpeed(snapshot.aggUl.toDouble())}"
            snapshot.pausedCnt > 0 ->
                "${snapshot.pausedCnt} paused transfer(s) ready"
            else ->
                "Kyoko Engine running"
        }

        val subtitle = buildString {
            append("${snapshot.jobs.size} queue • ${snapshot.doneCnt} seeding/done")
            if (snapshot.batterySaverActive) append(" • Battery Saver throttle")
            if (snapshot.meteredActive) append(" • Metered limit")
        }

        val channelId = if (useBadgeChannel) CHANNEL_ENGINE_BADGE else CHANNEL_ENGINE_NO_BADGE
        return NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle(title)
            .setContentText(subtitle)
            .setContentIntent(openPi)
            .setOngoing(true)
            .setOnlyAlertOnce(true)
            .setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
            .setNumber(if (useBadgeChannel) snapshot.activeCnt.coerceAtLeast(0) else 0)
            .addAction(toggleAction)
            .addAction(0, "Stop", stopPi)
            .build()
    }

    fun postCompletionNotification(
        context: Context,
        name: String,
        isError: Boolean,
        detail: String,
        useBadge: Boolean,
        playSound: Boolean,
    ) {
        if (!PermissionHelper.hasNotificationPermission(context)) return
        ensureChannels(context)
        val nm = context.getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
        val openIntent = Intent(context, MainActivity::class.java).apply {
            flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
        }
        val openPi = PendingIntent.getActivity(
            context,
            10,
            openIntent,
            PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE,
        )
        val channelId = if (useBadge || playSound) CHANNEL_EVENTS_BADGE else CHANNEL_EVENTS_NO_BADGE
        val notif = NotificationCompat.Builder(context, channelId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setContentTitle(if (isError) "Transfer failed: $name" else "Completed: $name")
            .setContentText(detail)
            .setContentIntent(openPi)
            .setAutoCancel(true)
            .apply {
                if (!playSound) setSilent(true)
            }
            .build()

        val notifId = EVENT_BASE_ID + (name.hashCode() and 0x0FFF)
        nm.notify(notifId, notif)
    }
}
