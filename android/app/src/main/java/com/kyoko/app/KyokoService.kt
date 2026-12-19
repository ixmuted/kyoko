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
import android.os.IBinder
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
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
        const val ACTION_IDLE_STOP = "com.kyoko.app.ACTION_IDLE_STOP"
        const val ACTION_READY = "com.kyoko.app.ACTION_READY"
        const val DEFAULT_PORT = 6888

        @Volatile var isReady: Boolean = false
        @Volatile var isForegroundActive: Boolean = false
        @Volatile var appInForeground: Boolean = false
        @Volatile var baseUrl: String = "http://127.0.0.1:$DEFAULT_PORT/workstation"
        @Volatile var authToken: String = ""
        @Volatile var lastError: String = ""

        private val engineExecutor = Executors.newSingleThreadExecutor()
        private val watcherExecutor = Executors.newSingleThreadScheduledExecutor()
        private var watcherFuture: ScheduledFuture<*>? = null
        @Volatile private var booting = false

        fun ensureEngineStarted(context: Context) {
            val appCtx = context.applicationContext
            createNotificationChannels(appCtx)
            if (!isReady && !booting) {
                booting = true
                engineExecutor.execute { bootKyokoEngine(appCtx) }
            }
            startTransferWatcher(appCtx)
        }

        fun setAppInForeground(inForeground: Boolean, context: Context) {
            appInForeground = inForeground
            val appCtx = context.applicationContext
            if (inForeground) {
                startTransferWatcher(appCtx)
            } else if (!isForegroundActive) {
                // App went to background with no active downloads: stop polling to save battery
                watcherFuture?.cancel(false)
                watcherFuture = null
            }
        }

        private fun startTransferWatcher(appCtx: Context) {
            if (watcherFuture != null && watcherFuture?.isCancelled == false) return
            watcherFuture = watcherExecutor.scheduleWithFixedDelay({
                if (!isReady) return@scheduleWithFixedDelay
                try {
                    val py = Python.getInstance()
                    val status = py.getModule("kyoko.android_entry")
                        .callAttr("get_active_transfer_status")
                        .asMap()
                    val active = status[PyObject.fromJava("active")]?.toBoolean() ?: false
                    val count = status[PyObject.fromJava("active_cnt")]?.toInt() ?: 0
                    val dlSpeed = status[PyObject.fromJava("dl_speed")]?.toLong() ?: 0L

                    if (active && count > 0) {
                        val label = buildDownloadLabel(count, dlSpeed)
                        if (!isForegroundActive) {
                            if (appInForeground || Build.VERSION.SDK_INT < Build.VERSION_CODES.S) {
                                val intent = Intent(appCtx, KyokoService::class.java)
                                    .putExtra("status_text", label)
                                ContextCompat.startForegroundService(appCtx, intent)
                            }
                        } else {
                            updateForegroundNotification(appCtx, label)
                        }
                    } else if (isForegroundActive) {
                        // All downloads finished: stop background service & remove notification
                        val stopIdle = Intent(appCtx, KyokoService::class.java).apply {
                            action = ACTION_IDLE_STOP
                        }
                        appCtx.startService(stopIdle)
                        if (!appInForeground) {
                            watcherFuture?.cancel(false)
                            watcherFuture = null
                        }
                    }
                } catch (_: Throwable) {
                }
            }, 2500L, 3000L, TimeUnit.MILLISECONDS)
        }

        private fun buildDownloadLabel(count: Int, dlSpeed: Long): String {
            val plural = if (count == 1) "transfer" else "transfers"
            if (dlSpeed <= 0L) return "Downloading $count $plural"
            val speedStr = when {
                dlSpeed >= 1024L * 1024L -> String.format("%.1f MB/s", dlSpeed / (1024.0 * 1024.0))
                dlSpeed >= 1024L -> String.format("%.0f KB/s", dlSpeed / 1024.0)
                else -> "$dlSpeed B/s"
            }
            return "Downloading $count $plural · ↓ $speedStr"
        }

        private fun bootKyokoEngine(appCtx: Context) {
            try {
                if (!Python.isStarted()) {
                    Python.start(AndroidPlatform(appCtx))
                }

                val downloadsBase = appCtx.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: appCtx.filesDir
                val workDir = File(downloadsBase, "KYOKO").apply { mkdirs() }
                val stateDir = File(appCtx.filesDir, "kyoko_state").apply { mkdirs() }

                val aria2Candidate = File(appCtx.applicationInfo.nativeLibraryDir, "libaria2c.so")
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
                booting = false

                appCtx.sendBroadcast(Intent(ACTION_READY).setPackage(appCtx.packageName))
            } catch (t: Throwable) {
                lastError = t.message ?: t.toString()
                isReady = false
                booting = false
            }
        }

        fun stopKyokoEngine() {
            isReady = false
            booting = false
            watcherFuture?.cancel(false)
            watcherFuture = null
            engineExecutor.execute {
                try {
                    if (Python.isStarted()) {
                        Python.getInstance().getModule("kyoko.android_entry").callAttr("stop_server")
                    }
                } catch (_: Throwable) {
                }
            }
        }

        fun createNotificationChannels(context: Context) {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                val mgr = context.getSystemService(NotificationManager::class.java) ?: return
                val engineChannel = NotificationChannel(
                    CHANNEL_ID,
                    "Active Downloads",
                    NotificationManager.IMPORTANCE_LOW
                ).apply {
                    description = "Shows progress only while KYOKO is actively downloading in the background."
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

        private fun buildServiceNotification(context: Context, statusText: String): Notification {
            val openIntent = Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            }
            val openPending = PendingIntent.getActivity(
                context, 0, openIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )
            val stopIntent = Intent(context, KyokoService::class.java).apply {
                action = ACTION_STOP
            }
            val stopPending = PendingIntent.getService(
                context, 1, stopIntent,
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            )

            return NotificationCompat.Builder(context, CHANNEL_ID)
                .setContentTitle("KYOKO")
                .setContentText(statusText)
                .setSmallIcon(R.drawable.ic_stat_kyoko)
                .setOngoing(true)
                .setSilent(true)
                .setContentIntent(openPending)
                .addAction(0, "Stop", stopPending)
                .build()
        }

        private fun updateForegroundNotification(context: Context, text: String) {
            val mgr = context.getSystemService(NotificationManager::class.java) ?: return
            mgr.notify(NOTIFICATION_ID, buildServiceNotification(context, text))
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            ACTION_STOP -> {
                isForegroundActive = false
                stopKyokoEngine()
                stopForeground(STOP_FOREGROUND_REMOVE)
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_IDLE_STOP -> {
                // Downloads finished: shut off background service without killing in-app Python server
                isForegroundActive = false
                stopForeground(STOP_FOREGROUND_REMOVE)
                stopSelf()
                return START_NOT_STICKY
            }
        }

        createNotificationChannels(this)
        val statusText = intent?.getStringExtra("status_text") ?: "Downloading…"
        val notification = buildServiceNotification(this, statusText)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            startForeground(
                NOTIFICATION_ID,
                notification,
                ServiceInfo.FOREGROUND_SERVICE_TYPE_DATA_SYNC
            )
        } else {
            startForeground(NOTIFICATION_ID, notification)
        }
        isForegroundActive = true
        ensureEngineStarted(applicationContext)
        return START_NOT_STICKY
    }

    override fun onDestroy() {
        isForegroundActive = false
        super.onDestroy()
    }
}
