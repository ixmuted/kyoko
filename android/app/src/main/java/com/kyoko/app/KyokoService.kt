package com.kyoko.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.PowerManager
import androidx.core.app.NotificationCompat
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File
import java.util.concurrent.Executors

class KyokoService : Service() {

    companion object {
        const val CHANNEL_ID = "kyoko_engine_channel"
        const val TRANSFERS_CHANNEL_ID = "kyoko_transfers_channel"
        const val NOTIFICATION_ID = 6888
        const val ACTION_STOP = "com.kyoko.app.ACTION_STOP"
        const val ACTION_READY = "com.kyoko.app.ACTION_READY"
        const val DEFAULT_PORT = 6888

        @Volatile var isReady: Boolean = false
        @Volatile var baseUrl: String = "http://127.0.0.1:$DEFAULT_PORT/workstation"
        @Volatile var authToken: String = ""
        private const val IDLE_SHUTDOWN_MS = 120_000L
        private const val DONE_SHUTDOWN_MS = 30_000L
        private const val MONITOR_INTERVAL_MS = 15_000L
        private const val WAKELOCK_TIMEOUT_MS = 15 * 60 * 1000L

        @Volatile var lastError: String = ""
        @Volatile var activeTransferCount: Int = 0
        @Volatile var isAppForeground: Boolean = false
        @Volatile var autoCloseIdle: Boolean = true
    }

    private val executor = Executors.newSingleThreadExecutor()
    private val mainHandler = Handler(Looper.getMainLooper())
    private var wakeLock: PowerManager.WakeLock? = null
    private var idleSinceMs: Long = 0L
    private var hadActiveTransfer: Boolean = false
    private var monitorRunning: Boolean = false

    private val idleMonitor = object : Runnable {
        override fun run() {
            if (!isReady) {
                monitorRunning = false
                releaseWakeLock()
                return
            }
            executor.execute {
                val count = queryActiveTransfers()
                activeTransferCount = count
                if (count > 0) {
                    hadActiveTransfer = true
                    idleSinceMs = 0L
                    acquireWakeLock()
                } else {
                    releaseWakeLock()
                    val now = System.currentTimeMillis()
                    if (!isAppForeground && autoCloseIdle) {
                        if (idleSinceMs == 0L) {
                            idleSinceMs = now
                        }
                        val threshold = if (hadActiveTransfer) DONE_SHUTDOWN_MS else IDLE_SHUTDOWN_MS
                        if (now - idleSinceMs >= threshold) {
                            mainHandler.post { shutdownSelf() }
                            return@execute
                        }
                    } else {
                        idleSinceMs = 0L
                    }
                }
            }
            if (isReady) {
                mainHandler.postDelayed(this, MONITOR_INTERVAL_MS)
            } else {
                monitorRunning = false
            }
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            shutdownSelf()
            return START_NOT_STICKY
        }

        createNotificationChannel()
        val notification = buildNotification("Starting locally…")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }

        if (!isReady) {
            executor.execute { bootKyokoEngine() }
        } else {
            startIdleMonitor()
        }
        return START_NOT_STICKY
    }

    private fun shutdownSelf() {
        monitorRunning = false
        mainHandler.removeCallbacks(idleMonitor)
        releaseWakeLock()
        stopKyokoEngine()
        stopForeground(STOP_FOREGROUND_REMOVE)
        stopSelf()
    }

    private fun startIdleMonitor() {
        if (monitorRunning) return
        monitorRunning = true
        mainHandler.removeCallbacks(idleMonitor)
        mainHandler.postDelayed(idleMonitor, MONITOR_INTERVAL_MS)
    }

    private fun queryActiveTransfers(): Int {
        return try {
            if (!Python.isStarted()) return 0
            val py = Python.getInstance()
            val entry = py.getModule("kyoko.android_entry")
            entry.callAttr("get_active_transfer_count").toInt()
        } catch (_: Throwable) {
            activeTransferCount
        }
    }

    private fun acquireWakeLock() {
        try {
            val pm = getSystemService(Context.POWER_SERVICE) as? PowerManager ?: return
            val wl = wakeLock ?: pm.newWakeLock(
                PowerManager.PARTIAL_WAKE_LOCK,
                "Kyoko::TransferWakeLock"
            ).apply {
                setReferenceCounted(false)
                wakeLock = this
            }
            if (!wl.isHeld) {
                wl.acquire(WAKELOCK_TIMEOUT_MS)
            }
        } catch (_: Throwable) {
        }
    }

    private fun releaseWakeLock() {
        try {
            wakeLock?.let { if (it.isHeld) it.release() }
        } catch (_: Throwable) {
        }
    }

    private fun bootKyokoEngine() {
        try {
            if (!Python.isStarted()) {
                Python.start(AndroidPlatform(applicationContext))
            }

            val downloadsBase = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: filesDir
            val workDir = File(downloadsBase, "KYOKO").apply { mkdirs() }
            // Sandboxed staging quarantine directory hidden from media scanners
            val sandboxDir = File(workDir, ".sandbox").apply { mkdirs() }
            val noMedia = File(sandboxDir, ".nomedia")
            if (!noMedia.exists()) {
                try { noMedia.createNewFile() } catch (_: Throwable) {}
            }
            val stateDir = File(filesDir, "kyoko_state").apply { mkdirs() }

            val aria2Candidate = File(applicationInfo.nativeLibraryDir, "libaria2c.so")
            val aria2Path = if (aria2Candidate.exists() && aria2Candidate.canExecute()) {
                aria2Candidate.absolutePath
            } else {
                ""
            }

            val py = Python.getInstance()
            val entry = py.getModule("kyoko.android_entry")
            val result = entry.callAttr(
                "start_server",
                workDir.absolutePath,
                stateDir.absolutePath,
                aria2Path,
                DEFAULT_PORT
            ).asMap()

            val urlVal = result[com.chaquo.python.PyObject.fromJava("url")]?.toString()
                ?: "http://127.0.0.1:$DEFAULT_PORT/workstation"
            val tokVal = result[com.chaquo.python.PyObject.fromJava("token")]?.toString() ?: ""
            val errVal = result[com.chaquo.python.PyObject.fromJava("error")]?.toString() ?: ""

            baseUrl = urlVal
            authToken = tokVal
            lastError = errVal
            isReady = true

            idleSinceMs = 0L
            val statusText = if (errVal.isBlank()) {
                "Locally working"
            } else {
                "Locally working (WebRTC)"
            }
            updateNotification(statusText)
            mainHandler.post { startIdleMonitor() }

            sendBroadcast(Intent(ACTION_READY).setPackage(packageName))
        } catch (t: Throwable) {
            lastError = t.message ?: t.toString()
            isReady = false
            updateNotification("Failed to start: ${lastError.take(60)}")
        }
    }

    private fun stopKyokoEngine() {
        isReady = false
        executor.execute {
            try {
                if (Python.isStarted()) {
                    Python.getInstance().getModule("kyoko.android_entry").callAttr("stop_server")
                }
            } catch (_: Throwable) {
            }
        }
    }

    override fun onDestroy() {
        monitorRunning = false
        mainHandler.removeCallbacksAndMessages(null)
        releaseWakeLock()
        stopKyokoEngine()
        executor.shutdownNow()
        super.onDestroy()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val mgr = getSystemService(NotificationManager::class.java) ?: return
            val engineChannel = NotificationChannel(
                CHANNEL_ID,
                "Background Engine",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Keeps the local KYOKO BitTorrent engine active in the background."
                setShowBadge(false)
            }
            val transferChannel = NotificationChannel(
                TRANSFERS_CHANNEL_ID,
                "Transfer Alerts",
                NotificationManager.IMPORTANCE_DEFAULT
            ).apply {
                description = "Alerts when downloads complete, torrents publish, or errors occur."
                enableVibration(true)
            }
            mgr.createNotificationChannel(engineChannel)
            mgr.createNotificationChannel(transferChannel)
        }
    }

    private fun updateNotification(text: String) {
        val mgr = getSystemService(NotificationManager::class.java) ?: return
        mgr.notify(NOTIFICATION_ID, buildNotification(text))
    }

    private fun buildNotification(text: String): Notification {
        val openIntent = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val stopIntent = PendingIntent.getService(
            this,
            1,
            Intent(this, KyokoService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        return NotificationCompat.Builder(this, CHANNEL_ID)
            .setContentTitle("KYOKO")
            .setContentText(text)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setColor(0xFFC6613F.toInt())
            .setCategory(NotificationCompat.CATEGORY_SERVICE)
            .setOngoing(true)
            .setSilent(true)
            .setOnlyAlertOnce(true)
            .setShowWhen(false)
            .setContentIntent(openIntent)
            .addAction(android.R.drawable.ic_menu_close_clear_cancel, "Stop", stopIntent)
            .build()
    }
}
