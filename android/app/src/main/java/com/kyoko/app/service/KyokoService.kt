package com.kyoko.app.service

import android.app.NotificationManager
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.wifi.WifiManager
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import androidx.core.app.ServiceCompat
import com.kyoko.app.KyokoApplication
import com.kyoko.app.engine.EngineEvent
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.util.MediaExportHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch

class KyokoService : Service() {
    companion object {
        const val ACTION_START = "com.kyoko.app.action.START"
        const val ACTION_PAUSE_ALL = "com.kyoko.app.action.PAUSE_ALL"
        const val ACTION_RESUME_ALL = "com.kyoko.app.action.RESUME_ALL"
        const val ACTION_STOP_ENGINE = "com.kyoko.app.action.STOP_ENGINE"

        fun start(context: Context) {
            val intent = Intent(context, KyokoService::class.java).setAction(ACTION_START)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                context.startForegroundService(intent)
            } else {
                context.startService(intent)
            }
        }
    }

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private var collectorJob: Job? = null
    private var eventsJob: Job? = null
    private var wakeLock: PowerManager.WakeLock? = null
    private var wifiLock: WifiManager.WifiLock? = null
    private var powerObserver: PowerNetworkObserver? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        NotificationHelper.ensureChannels(this)

        val app = application as KyokoApplication
        val initialSnap = app.client.snapshot.value
        promoteForeground(initialSnap)

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Kyoko::TransferWakeLock").apply {
            setReferenceCounted(false)
        }
        val wm = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        wifiLock = @Suppress("DEPRECATION") wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "Kyoko::WifiLock").apply {
            setReferenceCounted(false)
        }

        powerObserver = PowerNetworkObserver(this) { batterySaver, metered ->
            serviceScope.launch {
                app.client.setPowerNetworkState(batterySaver, metered)
            }
        }.also { it.start() }

        collectorJob = serviceScope.launch {
            var lastNotifMs = 0L
            var lastActive = -1
            var lastPaused = -1
            var lastBadge = initialSnap.settings.notifyBadge
            app.client.snapshot.collect { snap ->
                val hasActive = snap.activeCnt > 0 || snap.queuedCnt > 0
                updateWakeLocks(hasActive)

                val now = System.currentTimeMillis()
                val badgeChanged = snap.settings.notifyBadge != lastBadge
                val countChanged = snap.activeCnt != lastActive || snap.pausedCnt != lastPaused
                if (countChanged || badgeChanged || now - lastNotifMs >= 1000L) {
                    lastNotifMs = now
                    lastActive = snap.activeCnt
                    lastPaused = snap.pausedCnt
                    lastBadge = snap.settings.notifyBadge
                    val notif = NotificationHelper.buildEngineNotification(
                        context = this@KyokoService,
                        snapshot = snap,
                        useBadgeChannel = snap.settings.notifyBadge,
                    )
                    val nm = getSystemService(Context.NOTIFICATION_SERVICE) as NotificationManager
                    nm.notify(NotificationHelper.ENGINE_NOTIFICATION_ID, notif)
                }
            }
        }

        eventsJob = serviceScope.launch {
            app.client.events.collect { event ->
                val cfg = app.client.snapshot.value.settings
                when (event) {
                    is EngineEvent.Completed -> {
                        launch(Dispatchers.IO) {
                            MediaExportHelper.indexOutputToMediaStore(this@KyokoService, event.outputDir)
                        }
                        if (cfg.notifyOnComplete) {
                            NotificationHelper.postCompletionNotification(
                                context = this@KyokoService,
                                name = event.name,
                                isError = false,
                                detail = "Saved to ${event.outputDir}",
                                useBadge = cfg.notifyBadge,
                                playSound = cfg.notifySound,
                            )
                        }
                    }
                    is EngineEvent.Error -> {
                        if (cfg.notifyOnError) {
                            NotificationHelper.postCompletionNotification(
                                context = this@KyokoService,
                                name = event.name,
                                isError = true,
                                detail = event.message,
                                useBadge = cfg.notifyBadge,
                                playSound = cfg.notifySound,
                            )
                        }
                    }
                    is EngineEvent.TorrentBuildProgress -> Unit
                }
            }
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val app = application as KyokoApplication
        when (intent?.action) {
            ACTION_PAUSE_ALL -> serviceScope.launch { app.client.pauseAll() }
            ACTION_RESUME_ALL -> serviceScope.launch { app.client.resumeAll() }
            ACTION_STOP_ENGINE -> {
                serviceScope.launch {
                    app.client.pauseAll()
                    stopForeground(STOP_FOREGROUND_REMOVE)
                    stopSelf()
                }
                return START_NOT_STICKY
            }
        }
        return START_STICKY
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        val keepRunning = (application as KyokoApplication).client.snapshot.value.settings.keepRunningInBackground
        if (!keepRunning) {
            serviceScope.launch {
                (application as KyokoApplication).client.pauseAll()
                stopForeground(STOP_FOREGROUND_REMOVE)
                stopSelf()
            }
        }
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        powerObserver?.stop()
        releaseLocks()
        collectorJob?.cancel()
        eventsJob?.cancel()
        serviceScope.cancel()
        super.onDestroy()
    }

    private fun promoteForeground(snapshot: EngineSnapshotUi) {
        val notif = NotificationHelper.buildEngineNotification(
            context = this,
            snapshot = snapshot,
            useBadgeChannel = snapshot.settings.notifyBadge,
        )
        ServiceCompat.startForeground(
            this,
            NotificationHelper.ENGINE_NOTIFICATION_ID,
            notif,
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            } else {
                0
            },
        )
    }

    private fun updateWakeLocks(active: Boolean) {
        if (active) {
            if (wakeLock?.isHeld == false) runCatching { wakeLock?.acquire(60 * 60 * 1000L) }
            if (wifiLock?.isHeld == false) runCatching { wifiLock?.acquire() }
        } else {
            releaseLocks()
        }
    }

    private fun releaseLocks() {
        if (wakeLock?.isHeld == true) runCatching { wakeLock?.release() }
        if (wifiLock?.isHeld == true) runCatching { wifiLock?.release() }
    }
}
