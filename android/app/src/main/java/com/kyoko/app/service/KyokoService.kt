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
import com.kyoko.app.engine.EngineSnapshotUi
import com.kyoko.app.util.MediaExportHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.cancel
import kotlinx.coroutines.delay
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
    private var cleanupJob: Job? = null
    private var wakeLock: PowerManager.WakeLock? = null
    private var wifiLock: WifiManager.WifiLock? = null
    private var powerObserver: PowerNetworkObserver? = null

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        NotificationHelper.ensureChannels(this)

        val app = application as KyokoApplication
        val initialSnap = app.client.snapshot.value
        val hasInitialActive = initialSnap.activeCnt > 0 || initialSnap.queuedCnt > 0
        promoteForeground(initialSnap)
        if (!hasInitialActive) {
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            return
        }

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Kyoko::TransferWakeLock").apply {
            setReferenceCounted(false)
        }
        val wm = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        wifiLock = @Suppress("DEPRECATION") wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "Kyoko::WifiLock").apply {
            setReferenceCounted(false)
        }

        powerObserver = PowerNetworkObserver(
            context = this,
            onChange = { batterySaver, metered ->
                serviceScope.launch {
                    app.client.setPowerNetworkState(batterySaver, metered)
                }
            },
        ).also { it.start() }

        cleanupJob = serviceScope.launch(Dispatchers.IO) {
            while (true) {
                delay(30L * 60L * 1000L)
                runCatching { MediaExportHelper.cleanupTempStorage(this@KyokoService) }
            }
        }

        collectorJob = serviceScope.launch {
            var lastNotifMs = 0L
            var lastActive = -1
            var lastBadge = initialSnap.settings.notifyBadge
            var idleSinceMs = 0L
            app.client.snapshot.collect { snap ->
                val hasActive = snap.activeCnt > 0 || snap.queuedCnt > 0
                updateWakeLocks(hasActive)
                val now = System.currentTimeMillis()
                if (!hasActive) {
                    if (idleSinceMs == 0L) idleSinceMs = now
                    if (now - idleSinceMs >= 1500L) {
                        releaseLocks()
                        stopForeground(STOP_FOREGROUND_REMOVE)
                        stopSelf()
                        return@collect
                    }
                    delay(1600L)
                    val latest = app.client.snapshot.value
                    if (latest.activeCnt == 0 && latest.queuedCnt == 0) {
                        releaseLocks()
                        stopForeground(STOP_FOREGROUND_REMOVE)
                        stopSelf()
                        return@collect
                    }
                } else {
                    idleSinceMs = 0L
                }

                val badgeChanged = snap.settings.notifyBadge != lastBadge
                val countChanged = snap.activeCnt != lastActive
                if (countChanged || badgeChanged || now - lastNotifMs >= 1000L) {
                    lastNotifMs = now
                    lastActive = snap.activeCnt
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
        return START_NOT_STICKY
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

    /** Android 15+ ends dataSync services after their daily budget; not stopping here crashes the app. */
    override fun onTimeout(startId: Int, fgsType: Int) {
        releaseLocks()
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    override fun onDestroy() {
        powerObserver?.stop()
        releaseLocks()
        cleanupJob?.cancel()
        collectorJob?.cancel()
        serviceScope.cancel()
        val appCtx = applicationContext
        CoroutineScope(SupervisorJob() + Dispatchers.IO).launch {
            runCatching { MediaExportHelper.cleanupTempStorage(appCtx) }
        }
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
