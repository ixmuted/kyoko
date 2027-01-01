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
import android.util.Log
import com.kyoko.app.util.LogHygiene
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
        private const val TAG = "KyokoService"
        private const val TIMEOUT_COOLDOWN_MS = 60_000L
        private const val STARTUP_GRACE_MS = 8_000L
        private const val FGS_NOT_ALLOWED_CLASS = "android.app.ForegroundServiceStartNotAllowedException"

        internal fun isForegroundStartNotAllowed(e: Throwable): Boolean =
            Build.VERSION.SDK_INT >= Build.VERSION_CODES.S && e.javaClass.name == FGS_NOT_ALLOWED_CLASS

        internal fun hasBackgroundWork(snap: EngineSnapshotUi): Boolean =
            snap.activeCnt > 0 ||
                snap.queuedCnt > 0 ||
                snap.jobs.any { it.status.equals("seeding", ignoreCase = true) }

        private fun activeOrSeedingCount(snap: EngineSnapshotUi): Int =
            snap.activeCnt + snap.jobs.count { it.status.equals("seeding", ignoreCase = true) }

        const val ACTION_START = "com.kyoko.app.action.START"
        const val ACTION_PAUSE_ALL = "com.kyoko.app.action.PAUSE_ALL"
        const val ACTION_RESUME_ALL = "com.kyoko.app.action.RESUME_ALL"
        const val ACTION_STOP_ENGINE = "com.kyoko.app.action.STOP_ENGINE"

        @Volatile
        private var isRunning: Boolean = false

        @Volatile
        private var timedOutUntilMs: Long = 0L

        fun start(context: Context) {
            if (isRunning || System.currentTimeMillis() < timedOutUntilMs) return
            val intent = Intent(context, KyokoService::class.java).setAction(ACTION_START)
            try {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                    context.startForegroundService(intent)
                } else {
                    context.startService(intent)
                }
            } catch (e: Exception) {
                if (isForegroundStartNotAllowed(e)) {
                    timedOutUntilMs = System.currentTimeMillis() + TIMEOUT_COOLDOWN_MS
                }
                Log.w(TAG, "Unable to start foreground service: ${e.javaClass.simpleName}: ${LogHygiene.sanitize(e.message)}")
            }
        }
    }

    private val serviceScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)
    private var collectorJob: Job? = null
    private var cleanupJob: Job? = null
    private var wakeLock: PowerManager.WakeLock? = null
    private var wifiLock: WifiManager.WifiLock? = null
    @Volatile
    private var wakeLockAcquiredAtMs: Long = 0L

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        NotificationHelper.ensureChannels(this)

        val app = application as KyokoApplication
        app.ensureTransferMonitoring()
        val initialSnap = app.client.snapshot.value
        if (!promoteForeground(initialSnap)) {
            isRunning = false
            stopSelf()
            return
        }
        isRunning = true
        val startedAtMs = System.currentTimeMillis()

        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
        wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Kyoko::TransferWakeLock").apply {
            setReferenceCounted(false)
        }
        val wm = applicationContext.getSystemService(Context.WIFI_SERVICE) as WifiManager
        wifiLock = @Suppress("DEPRECATION") wm.createWifiLock(WifiManager.WIFI_MODE_FULL_HIGH_PERF, "Kyoko::WifiLock").apply {
            setReferenceCounted(false)
        }

        cleanupJob = serviceScope.launch(Dispatchers.IO) {
            while (true) {
                delay(30L * 60L * 1000L)
                val protected = app.activeUploadPaths()
                runCatching { MediaExportHelper.cleanupTempStorage(this@KyokoService, protected) }
            }
        }

        collectorJob = serviceScope.launch {
            var lastNotifMs = 0L
            var lastActive = -1
            var lastBadge = initialSnap.settings.notifyBadge
            var idleSinceMs = 0L
            app.client.snapshot.collect { snap ->
                val hasActive = hasBackgroundWork(snap)
                updateWakeLocks(hasActive)
                val now = System.currentTimeMillis()
                if (!hasActive) {
                    // During START_STICKY cold restart, give KyokoCore time to restore persisted jobs.
                    val inStartupGrace = snap.jobs.isEmpty() && (now - startedAtMs) < STARTUP_GRACE_MS
                    if (inStartupGrace) {
                        delay(1000L)
                        val latest = app.client.snapshot.value
                        if (!hasBackgroundWork(latest) && (System.currentTimeMillis() - startedAtMs) >= STARTUP_GRACE_MS) {
                            stopAndClear()
                            collectorJob?.cancel()
                            return@collect
                        }
                        return@collect
                    }
                    if (idleSinceMs == 0L) idleSinceMs = now
                    if (now - idleSinceMs >= 1500L) {
                        stopAndClear()
                        collectorJob?.cancel()
                        return@collect
                    }
                    delay(1600L)
                    val latest = app.client.snapshot.value
                    if (!hasBackgroundWork(latest)) {
                        stopAndClear()
                        collectorJob?.cancel()
                        return@collect
                    }
                } else {
                    idleSinceMs = 0L
                }

                val curCount = activeOrSeedingCount(snap)
                val badgeChanged = snap.settings.notifyBadge != lastBadge
                val countChanged = curCount != lastActive
                if (countChanged || badgeChanged || now - lastNotifMs >= 1000L) {
                    lastNotifMs = now
                    lastActive = curCount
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
        app.ensureTransferMonitoring()
        when (intent?.action) {
            ACTION_PAUSE_ALL -> serviceScope.launch { app.client.pauseAll() }
            ACTION_RESUME_ALL -> serviceScope.launch { app.client.resumeAll() }
            ACTION_STOP_ENGINE -> {
                serviceScope.launch {
                    app.client.pauseAll()
                    stopAndClear()
                }
                return START_NOT_STICKY
            }
        }
        val snap = app.client.snapshot.value
        return if (intent == null || snap.settings.keepRunningInBackground) {
            START_STICKY
        } else {
            START_NOT_STICKY
        }
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        val keepRunning = (application as KyokoApplication).client.snapshot.value.settings.keepRunningInBackground
        if (!keepRunning) {
            serviceScope.launch {
                (application as KyokoApplication).client.pauseAll()
                stopAndClear()
            }
        }
        super.onTaskRemoved(rootIntent)
    }

    /** Android 15+ ends dataSync services after their daily budget; not stopping here crashes the app. */
    override fun onTimeout(startId: Int, fgsType: Int) {
        timedOutUntilMs = System.currentTimeMillis() + TIMEOUT_COOLDOWN_MS
        stopAndClear()
    }

    override fun onDestroy() {
        isRunning = false
        releaseLocks()
        cleanupJob?.cancel()
        collectorJob?.cancel()
        serviceScope.cancel()
        (application as? KyokoApplication)?.scheduleTempCleanup()
        super.onDestroy()
    }

    private fun stopAndClear() {
        isRunning = false
        releaseLocks()
        runCatching { stopForeground(STOP_FOREGROUND_REMOVE) }
        stopSelf()
    }

    private fun promoteForeground(snapshot: EngineSnapshotUi): Boolean {
        val notif = NotificationHelper.buildEngineNotification(
            context = this,
            snapshot = snapshot,
            useBadgeChannel = snapshot.settings.notifyBadge,
        )
        return try {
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
            true
        } catch (e: SecurityException) {
            Log.w(TAG, "Foreground promotion denied: ${LogHygiene.sanitize(e.message)}")
            false
        } catch (e: Exception) {
            if (isForegroundStartNotAllowed(e)) {
                timedOutUntilMs = System.currentTimeMillis() + TIMEOUT_COOLDOWN_MS
            }
            Log.w(TAG, "Foreground promotion failed: ${e.javaClass.simpleName}: ${LogHygiene.sanitize(e.message)}")
            false
        }
    }

    private fun updateWakeLocks(active: Boolean) {
        if (active) {
            val now = System.currentTimeMillis()
            val needsRenew = wakeLock?.isHeld != true || (now - wakeLockAcquiredAtMs) >= 30L * 60L * 1000L
            if (needsRenew) {
                runCatching {
                    wakeLock?.acquire(2L * 60L * 60L * 1000L)
                    wakeLockAcquiredAtMs = now
                }
            }
            if (wifiLock?.isHeld == false) runCatching { wifiLock?.acquire() }
        } else {
            releaseLocks()
        }
    }

    private fun releaseLocks() {
        wakeLockAcquiredAtMs = 0L
        if (wakeLock?.isHeld == true) runCatching { wakeLock?.release() }
        if (wifiLock?.isHeld == true) runCatching { wifiLock?.release() }
    }
}
