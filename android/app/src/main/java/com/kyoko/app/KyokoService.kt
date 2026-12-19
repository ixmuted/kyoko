package com.kyoko.app

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.Environment
import android.os.IBinder
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledFuture
import java.util.concurrent.TimeUnit

class KyokoService : Service() {

    companion object {
        const val CHANNEL_ID = "kyoko_engine_channel"
        const val TRANSFERS_CHANNEL_ID = "kyoko_transfers_channel"
        const val NOTIFICATION_ID = 6888
        const val ACTION_STOP = "com.kyoko.app.ACTION_STOP"
        const val ACTION_READY = "com.kyoko.app.ACTION_READY"
        const val ACTION_APP_FOREGROUND = "com.kyoko.app.ACTION_APP_FOREGROUND"
        const val ACTION_APP_BACKGROUND = "com.kyoko.app.ACTION_APP_BACKGROUND"
        const val DEFAULT_PORT = 6888
        private const val POLL_INTERVAL_SEC = 5L
        private const val IDLE_SHUTDOWN_MS = 45_000L

        @Volatile var isReady: Boolean = false
        @Volatile var baseUrl: String = "http://127.0.0.1:$DEFAULT_PORT/workstation"
        @Volatile var authToken: String = ""
        @Volatile var lastError: String = ""
    }

    private val executor = Executors.newSingleThreadExecutor()
    private val scheduler = Executors.newSingleThreadScheduledExecutor()
    private var monitorTask: ScheduledFuture<*>? = null

    @Volatile private var isForegroundActive: Boolean = false
    @Volatile private var appInForeground: Boolean = true
    @Volatile private var idleSinceMs: Long = 0L

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        createNotificationChannel()
        when (intent?.action) {
            ACTION_STOP -> {
                shutdownService()
                return START_NOT_STICKY
            }
            ACTION_APP_BACKGROUND -> {
                appInForeground = false
                if (idleSinceMs == 0L) idleSinceMs = System.currentTimeMillis()
                executor.execute { checkTransferLifecycle() }
                return START_NOT_STICKY
            }
            ACTION_APP_FOREGROUND, null -> {
                appInForeground = true
                idleSinceMs = 0L
                if (!isReady) {
                    executor.execute { bootKyokoEngine() }
                } else {
                    executor.execute { checkTransferLifecycle() }
                }
                ensureMonitorRunning()
                return START_NOT_STICKY
            }
        }
        return START_NOT_STICKY
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        appInForeground = false
        executor.execute {
            val counts = readTransferCounts()
            if (counts.first + counts.second == 0) {
                shutdownService()
            }
        }
        super.onTaskRemoved(rootIntent)
    }

    private fun ensureMonitorRunning() {
        if (monitorTask != null && !monitorTask!!.isCancelled) return
        monitorTask = scheduler.scheduleAtFixedRate(
            { executor.execute { checkTransferLifecycle() } },
            POLL_INTERVAL_SEC,
            POLL_INTERVAL_SEC,
            TimeUnit.SECONDS
        )
    }

    private fun readTransferCounts(): Pair<Int, Int> {
        if (!isReady || !Python.isStarted()) return Pair(0, 0)
        return try {
            val entry = Python.getInstance().getModule("kyoko.android_entry")
            val res = entry.callAttr("get_transfer_status").asMap()
            val active = res[PyObject.fromJava("active")]?.toInt() ?: 0
            val queued = res[PyObject.fromJava("queued")]?.toInt() ?: 0
            Pair(active, queued)
        } catch (_: Throwable) {
            Pair(0, 0)
        }
    }

    private fun checkTransferLifecycle() {
        if (!isReady) return
        val (active, queued) = readTransferCounts()
        val total = active + queued
        if (total > 0) {
            idleSinceMs = 0L
            val label = if (active > 0) {
                "Locally working · $active active"
            } else {
                "Locally working · $queued queued"
            }
            promoteForeground(label)
            return
        }
        demoteForeground()
        if (!appInForeground) {
            val now = System.currentTimeMillis()
            if (idleSinceMs == 0L) {
                idleSinceMs = now
            } else if (now - idleSinceMs >= IDLE_SHUTDOWN_MS) {
                shutdownService()
            }
        } else {
            idleSinceMs = 0L
        }
    }

    private fun promoteForeground(text: String) {
        val notification = buildNotification(text)
        if (!isForegroundActive) {
            val fgType = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            } else {
                0
            }
            try {
                ServiceCompat.startForeground(this, NOTIFICATION_ID, notification, fgType)
                isForegroundActive = true
            } catch (_: Throwable) {
            }
        } else {
            updateNotification(text)
        }
    }

    private fun demoteForeground() {
        if (!isForegroundActive) return
        isForegroundActive = false
        try {
            ServiceCompat.stopForeground(this, ServiceCompat.STOP_FOREGROUND_REMOVE)
        } catch (_: Throwable) {
        }
        getSystemService(NotificationManager::class.java)?.cancel(NOTIFICATION_ID)
    }

    private fun shutdownService() {
        monitorTask?.cancel(true)
        monitorTask = null
        demoteForeground()
        stopKyokoEngine()
        stopSelf()
    }

    private fun bootKyokoEngine() {
        try {
            if (!Python.isStarted()) {
                Python.start(AndroidPlatform(applicationContext))
            }

            val downloadsBase = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: filesDir
            val workDir = File(downloadsBase, "KYOKO").apply { mkdirs() }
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

            val urlVal = result[PyObject.fromJava("url")]?.toString()
                ?: "http://127.0.0.1:$DEFAULT_PORT/workstation"
            val tokVal = result[PyObject.fromJava("token")]?.toString() ?: ""
            val errVal = result[PyObject.fromJava("error")]?.toString() ?: ""

            baseUrl = urlVal
            authToken = tokVal
            lastError = errVal
            isReady = true

            sendBroadcast(Intent(ACTION_READY).setPackage(packageName))
            checkTransferLifecycle()
        } catch (t: Throwable) {
            lastError = t.message ?: t.toString()
            isReady = false
        }
    }

    private fun stopKyokoEngine() {
        isReady = false
        try {
            if (Python.isStarted()) {
                Python.getInstance().getModule("kyoko.android_entry").callAttr("stop_server")
            }
        } catch (_: Throwable) {
        }
    }

    override fun onDestroy() {
        monitorTask?.cancel(true)
        monitorTask = null
        demoteForeground()
        stopKyokoEngine()
        scheduler.shutdownNow()
        executor.shutdownNow()
        super.onDestroy()
    }

    private fun createNotificationChannel() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
            val mgr = getSystemService(NotificationManager::class.java) ?: return
            val engineChannel = NotificationChannel(
                CHANNEL_ID,
                "Active Transfers",
                NotificationManager.IMPORTANCE_LOW
            ).apply {
                description = "Shown only while KYOKO is actively downloading or seeding in the background."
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
