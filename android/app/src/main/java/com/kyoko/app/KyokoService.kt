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
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import androidx.core.app.NotificationCompat
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

class KyokoService : Service() {

    companion object {
        const val CHANNEL_ID = "kyoko_engine_channel"
        const val TRANSFERS_CHANNEL_ID = "kyoko_transfers_channel"
        const val NOTIFICATION_ID = 6888
        const val ACTION_STOP = "com.kyoko.app.ACTION_STOP"
        const val ACTION_READY = "com.kyoko.app.ACTION_READY"
        const val DEFAULT_PORT = 6888
        private const val IDLE_CHECK_MS = 30_000L
        private const val IDLE_LIMIT_MS = 120_000L

        @Volatile var isReady: Boolean = false
        @Volatile var isUiForeground: Boolean = true
        @Volatile var baseUrl: String = "http://127.0.0.1:$DEFAULT_PORT/workstation"
        @Volatile var authToken: String = ""
        @Volatile var lastError: String = ""
    }

    private val executor = Executors.newSingleThreadExecutor()
    private val idleHandler = Handler(Looper.getMainLooper())
    private var idleSinceMs: Long = 0L

    private val idleWatchdog = object : Runnable {
        override fun run() {
            if (!isReady) return
            if (isUiForeground) {
                idleSinceMs = 0L
                idleHandler.postDelayed(this, IDLE_CHECK_MS)
                return
            }
            executor.execute {
                val (hasActive, autoClose) = checkEngineActivity()
                if (hasActive || !autoClose) {
                    idleSinceMs = 0L
                } else {
                    val now = System.currentTimeMillis()
                    if (idleSinceMs == 0L) idleSinceMs = now
                    if (now - idleSinceMs >= IDLE_LIMIT_MS) {
                        idleHandler.post {
                            stopKyokoEngine()
                            stopForeground(STOP_FOREGROUND_REMOVE)
                            stopSelf()
                        }
                        return@execute
                    }
                }
                idleHandler.postDelayed(this, IDLE_CHECK_MS)
            }
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == ACTION_STOP) {
            idleHandler.removeCallbacks(idleWatchdog)
            stopKyokoEngine()
            stopForeground(STOP_FOREGROUND_REMOVE)
            stopSelf()
            return START_NOT_STICKY
        }

        createNotificationChannel()
        val notification = buildNotification("Locally working")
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
        }
        idleHandler.removeCallbacks(idleWatchdog)
        idleHandler.postDelayed(idleWatchdog, IDLE_CHECK_MS)
        return START_NOT_STICKY
    }

    private fun checkEngineActivity(): Pair<Boolean, Boolean> {
        var conn: HttpURLConnection? = null
        return try {
            conn = (URL("http://127.0.0.1:$DEFAULT_PORT/api/poll").openConnection() as HttpURLConnection).apply {
                requestMethod = "GET"
                connectTimeout = 2000
                readTimeout = 2000
                if (authToken.isNotBlank()) setRequestProperty("X-Kyoko-Token", authToken)
            }
            if (conn.responseCode !in 200..299) return Pair(false, true)
            val txt = conn.inputStream.bufferedReader(Charsets.UTF_8).use { it.readText() }
            val obj = JSONObject(txt)
            val jobs = obj.optJSONArray("jobs")
            var active = false
            if (jobs != null) {
                for (i in 0 until jobs.length()) {
                    val st = jobs.optJSONObject(i)?.optString("status") ?: ""
                    if (st == "downloading" || st == "seeding" || st == "queued" || st == "metadata" || st == "checking") {
                        active = true
                        break
                    }
                }
            }
            val settings = obj.optJSONObject("settings")
            val autoClose = settings?.optBoolean("auto_close_idle", true) ?: true
            Pair(active, autoClose)
        } catch (_: Throwable) {
            Pair(false, true)
        } finally {
            try { conn?.disconnect() } catch (_: Throwable) {}
        }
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

            val urlVal = result[com.chaquo.python.PyObject.fromJava("url")]?.toString()
                ?: "http://127.0.0.1:$DEFAULT_PORT/workstation"
            val tokVal = result[com.chaquo.python.PyObject.fromJava("token")]?.toString() ?: ""
            val errVal = result[com.chaquo.python.PyObject.fromJava("error")]?.toString() ?: ""

            baseUrl = urlVal
            authToken = tokVal
            lastError = errVal
            isReady = true

            updateNotification("Locally working")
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
        idleHandler.removeCallbacks(idleWatchdog)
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
