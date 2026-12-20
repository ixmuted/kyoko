package com.kyoko.app

import android.Manifest
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.ComponentCallbacks2
import android.content.ContentValues
import android.media.MediaScannerConnection
import android.provider.MediaStore
import android.webkit.MimeTypeMap
import android.content.pm.PackageManager
import android.content.pm.ServiceInfo
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.wifi.WifiManager
import android.os.Build
import android.os.Environment
import android.os.IBinder
import android.os.PowerManager
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import com.chaquo.python.android.AndroidPlatform
import java.io.File
import java.lang.ref.WeakReference
import java.util.Locale
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledFuture
import java.util.concurrent.TimeUnit

class KyokoService : Service() {

    data class DownloadProgress(
        val title: String,
        val progress: Int,
        val indeterminate: Boolean,
        val dlSpeed: Long,
        val ulSpeed: Long = 0L,
        val completed: Long,
        val total: Long,
        val etaSeconds: Long,
        val count: Int,
        val seedingOnly: Boolean = false
    )

    private var wakeLock: PowerManager.WakeLock? = null
    private var wifiLock: WifiManager.WifiLock? = null

    private fun acquireDownloadWakeLock() {
        try {
            if (wakeLock?.isHeld != true) {
                val pm = getSystemService(PowerManager::class.java)
                wakeLock = pm?.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "Kyoko::DownloadWakeLock")?.apply {
                    setReferenceCounted(false)
                    acquire(4L * 60L * 60L * 1000L)
                }
            }
        } catch (_: Throwable) {
        }
        try {
            val cm = getSystemService(ConnectivityManager::class.java)
            val onWifi = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                val caps = cm?.getNetworkCapabilities(cm.activeNetwork)
                caps?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true
            } else {
                true
            }
            if (onWifi && wifiLock?.isHeld != true) {
                val wm = applicationContext.getSystemService(Context.WIFI_SERVICE) as? WifiManager
                @Suppress("DEPRECATION")
                val mode = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    WifiManager.WIFI_MODE_FULL_LOW_LATENCY
                } else {
                    WifiManager.WIFI_MODE_FULL_HIGH_PERF
                }
                wifiLock = wm?.createWifiLock(mode, "Kyoko::WifiLock")?.apply {
                    setReferenceCounted(false)
                    acquire()
                }
            }
        } catch (_: Throwable) {
        }
    }

    private fun releaseDownloadWakeLock() {
        try {
            if (wakeLock?.isHeld == true) wakeLock?.release()
        } catch (_: Throwable) {
        }
        wakeLock = null
        try {
            if (wifiLock?.isHeld == true) wifiLock?.release()
        } catch (_: Throwable) {
        }
        wifiLock = null
    }

    internal fun stopIdleNow() {
        isForegroundActive = false
        lastNotifKey = ""
        releaseDownloadWakeLock()
        try {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } catch (_: Throwable) {
        }
        try {
            getSystemService(NotificationManager::class.java)?.cancel(NOTIFICATION_ID)
        } catch (_: Throwable) {
        }
        stopSelf()
    }

    companion object {
        const val CHANNEL_ID = "kyoko_engine_channel"
        const val TRANSFERS_CHANNEL_ID = "kyoko_transfers_channel"
        const val TRANSFERS_CHANNEL_NO_BADGE_ID = "kyoko_transfers_nobadge_channel"
        const val TRANSFERS_CHANNEL_BADGE_ID = "kyoko_transfers_badge_channel"
        const val NOTIFICATION_ID = 6888
        const val ACTION_STOP = "com.kyoko.app.ACTION_STOP"
        const val ACTION_CANCEL_DOWNLOADS = "com.kyoko.app.ACTION_CANCEL_DOWNLOADS"
        const val ACTION_IDLE_STOP = "com.kyoko.app.ACTION_IDLE_STOP"
        const val ACTION_READY = "com.kyoko.app.ACTION_READY"
        const val DEFAULT_PORT = 6888

        private const val EXTRA_TITLE = "dl_title"
        private const val EXTRA_PROGRESS = "dl_progress"
        private const val EXTRA_INDETERMINATE = "dl_indeterminate"
        private const val EXTRA_SPEED = "dl_speed"
        private const val EXTRA_UL_SPEED = "ul_speed"
        private const val EXTRA_COMPLETED = "dl_completed"
        private const val EXTRA_TOTAL = "dl_total"
        private const val EXTRA_ETA = "dl_eta"
        private const val EXTRA_COUNT = "dl_count"
        private const val EXTRA_SEEDING_ONLY = "seeding_only"

        @Volatile var isReady: Boolean = false
        @Volatile var isForegroundActive: Boolean = false
        @Volatile var appInForeground: Boolean = false
        @Volatile var keepRunningInBackground: Boolean = true
        @Volatile var activePort: Int = DEFAULT_PORT
        @Volatile var baseUrl: String = "http://127.0.0.1:$DEFAULT_PORT/m"
        @Volatile var authToken: String = ""
        @Volatile var lastError: String = ""

        private val engineExecutor = Executors.newSingleThreadExecutor()
        private val watcherExecutor = Executors.newSingleThreadScheduledExecutor()
        private val watcherLock = Any()
        private var watcherFuture: ScheduledFuture<*>? = null
        private var activeServiceRef: WeakReference<KyokoService>? = null
        @Volatile private var booting = false
        @Volatile private var lastNotifKey: String = ""
        @Volatile private var idleTickSkip: Int = 0
        @Volatile private var lastPowerProfileKey: String = ""

        fun trimPythonMemory() {
            engineExecutor.execute {
                try {
                    if (isReady && Python.isStarted()) {
                        Python.getInstance().getModule("kyoko.android_entry").callAttr("trim_memory")
                    }
                } catch (_: Throwable) {
                }
            }
        }

        private val MIME_FALLBACKS = mapOf(
            "mkv" to "video/x-matroska", "webm" to "video/webm", "m4v" to "video/mp4",
            "mp4" to "video/mp4", "mov" to "video/quicktime", "avi" to "video/x-msvideo",
            "3gp" to "video/3gpp", "webp" to "image/webp", "heic" to "image/heic",
            "heif" to "image/heif", "jpg" to "image/jpeg", "jpeg" to "image/jpeg",
            "png" to "image/png", "gif" to "image/gif", "bmp" to "image/bmp",
            "mp3" to "audio/mpeg", "m4a" to "audio/mp4", "flac" to "audio/flac",
            "wav" to "audio/wav", "ogg" to "audio/ogg", "opus" to "audio/ogg", "aac" to "audio/aac"
        )

        private fun publishFileToGallery(ctx: Context, src: File) {
            try {
                if (!src.isFile || src.length() <= 0L) return
                val name = src.name
                val ext = name.substringAfterLast('.', "").lowercase(Locale.US)
                val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext)
                    ?: MIME_FALLBACKS[ext]
                    ?: return
                val isImg = mime.startsWith("image/")
                val isVid = mime.startsWith("video/")
                val isAud = mime.startsWith("audio/")
                if (!isImg && !isVid && !isAud) return
                val extRoot = Environment.getExternalStorageDirectory()?.absolutePath ?: ""
                if (extRoot.isNotEmpty() && !src.absolutePath.contains("/Android/data/") && src.absolutePath.startsWith(extRoot)) {
                    MediaScannerConnection.scanFile(ctx, arrayOf(src.absolutePath), arrayOf(mime), null)
                    return
                }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val resolver = ctx.contentResolver
                    val (collection, relPath) = when {
                        isImg -> MediaStore.Images.Media.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_PICTURES + "/Kyoko")
                        isVid -> MediaStore.Video.Media.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_MOVIES + "/Kyoko")
                        else -> MediaStore.Audio.Media.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_MUSIC + "/Kyoko")
                    }
                    val sel = "${MediaStore.MediaColumns.DISPLAY_NAME}=? AND ${MediaStore.MediaColumns.RELATIVE_PATH}=? AND ${MediaStore.MediaColumns.SIZE}=?"
                    val args = arrayOf(name, "$relPath/", src.length().toString())
                    val exists = resolver.query(collection, arrayOf(MediaStore.MediaColumns._ID), sel, args, null)?.use { it.moveToFirst() } ?: false
                    if (exists) return
                    val values = ContentValues().apply {
                        put(MediaStore.MediaColumns.DISPLAY_NAME, name)
                        put(MediaStore.MediaColumns.MIME_TYPE, mime)
                        put(MediaStore.MediaColumns.RELATIVE_PATH, relPath)
                        put(MediaStore.MediaColumns.IS_PENDING, 1)
                    }
                    val uri = resolver.insert(collection, values) ?: return
                    try {
                        resolver.openOutputStream(uri)?.use { out ->
                            src.inputStream().use { inp -> inp.copyTo(out, 64 * 1024) }
                        }
                        resolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
                    } catch (_: Throwable) {
                        resolver.delete(uri, null, null)
                    }
                } else {
                    val pubType = when {
                        isImg -> Environment.DIRECTORY_PICTURES
                        isVid -> Environment.DIRECTORY_MOVIES
                        else -> Environment.DIRECTORY_MUSIC
                    }
                    @Suppress("DEPRECATION")
                    val dir = File(Environment.getExternalStoragePublicDirectory(pubType), "Kyoko").apply { mkdirs() }
                    if (dir.canWrite()) {
                        val dst = File(dir, name)
                        if (!dst.exists()) src.copyTo(dst, overwrite = false)
                        MediaScannerConnection.scanFile(ctx, arrayOf(dst.absolutePath), arrayOf(mime), null)
                    }
                }
            } catch (_: Throwable) {
            }
        }

        private fun publishCompletedMedia(appCtx: Context, py: Python) {
            try {
                val paths = py.getModule("kyoko.android_entry").callAttr("pop_completed_media_files").asList()
                for (item in paths) {
                    val fp = item?.toString()?.takeIf { it.isNotBlank() } ?: continue
                    publishFileToGallery(appCtx, File(fp))
                }
            } catch (_: Throwable) {
            }
        }

        private fun syncPowerProfile(appCtx: Context) {
            try {
                val pm = appCtx.getSystemService(PowerManager::class.java)
                val cm = appCtx.getSystemService(ConnectivityManager::class.java)
                val powerSave = pm?.isPowerSaveMode == true
                val metered = cm?.isActiveNetworkMetered == true
                val key = "$powerSave|$metered"
                if (key == lastPowerProfileKey) return
                lastPowerProfileKey = key
                if (isReady && Python.isStarted()) {
                    Python.getInstance().getModule("kyoko.android_entry")
                        .callAttr("apply_android_power_profile", powerSave, metered)
                }
            } catch (_: Throwable) {
            }
        }

        fun ensureEngineStarted(context: Context) {
            val appCtx = context.applicationContext
            createNotificationChannels(appCtx)
            if (!isReady && !booting) {
                booting = true
                engineExecutor.execute { bootKyokoEngine(appCtx) }
            }
            startTransferWatcher(appCtx)
        }

        fun wakeWatcher(context: Context) {
            val appCtx = context.applicationContext
            idleTickSkip = 0
            startTransferWatcher(appCtx)
        }

        fun setAppInForeground(inForeground: Boolean, context: Context) {
            appInForeground = inForeground
            val appCtx = context.applicationContext
            if (inForeground) {
                idleTickSkip = 0
                startTransferWatcher(appCtx)
            } else if (!isForegroundActive) {
                // App went to background with no active downloads: stop polling to save battery
                synchronized(watcherLock) {
                    watcherFuture?.cancel(false)
                    watcherFuture = null
                }
            }
        }

        private fun canPostNotif(ctx: Context): Boolean {
            return Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
                ContextCompat.checkSelfPermission(ctx, Manifest.permission.POST_NOTIFICATIONS) ==
                PackageManager.PERMISSION_GRANTED
        }

        private fun startTransferWatcher(appCtx: Context) {
            synchronized(watcherLock) {
                if (watcherFuture != null && watcherFuture?.isCancelled == false) return
                var consecutiveIdlePolls = 0
                watcherFuture = watcherExecutor.scheduleWithFixedDelay({
                    if (!isReady) return@scheduleWithFixedDelay
                    // Adaptive throttle: when idle in foreground, skip intermediate ticks
                    if (!isForegroundActive && idleTickSkip > 0) {
                        idleTickSkip--
                        return@scheduleWithFixedDelay
                    }
                    try {
                        val py = Python.getInstance()
                        val status = py.getModule("kyoko.android_entry")
                            .callAttr("get_active_transfer_status")
                            .asMap()
                        val active = status[PyObject.fromJava("active")]?.toBoolean() ?: false
                        val count = status[PyObject.fromJava("active_cnt")]?.toInt() ?: 0
                        val seedCnt = status[PyObject.fromJava("seeding_cnt")]?.toInt() ?: 0
                        keepRunningInBackground = status[PyObject.fromJava("keep_bg")]?.toBoolean() ?: true
                        if (active && count > 0) {
                            consecutiveIdlePolls = 0
                            syncPowerProfile(appCtx)
                            publishCompletedMedia(appCtx, py)
                            val pm = appCtx.getSystemService(PowerManager::class.java)
                            val powerSave = pm?.isPowerSaveMode == true
                            val dlSpd = status[PyObject.fromJava("dl_speed")]?.toLong() ?: 0L
                            val ulSpd = status[PyObject.fromJava("ul_speed")]?.toLong() ?: 0L
                            val seedingOnly = seedCnt > 0 && dlSpd == 0L && (status[PyObject.fromJava("progress")]?.toInt() ?: 0) >= 100
                            idleTickSkip = when {
                                powerSave -> 6
                                seedingOnly -> 5
                                !appInForeground -> 2
                                else -> 0
                            }
                            val info = DownloadProgress(
                                title = status[PyObject.fromJava("title")]?.toString()
                                    ?.takeIf { it.isNotBlank() } ?: (if (seedingOnly) "Seeding…" else "Downloading…"),
                                progress = (status[PyObject.fromJava("progress")]?.toInt() ?: 0).coerceIn(0, 100),
                                indeterminate = status[PyObject.fromJava("indeterminate")]?.toBoolean() ?: false,
                                dlSpeed = dlSpd,
                                ulSpeed = ulSpd,
                                completed = status[PyObject.fromJava("completed")]?.toLong() ?: 0L,
                                total = status[PyObject.fromJava("total")]?.toLong() ?: 0L,
                                etaSeconds = status[PyObject.fromJava("eta")]?.toLong() ?: -1L,
                                count = count,
                                seedingOnly = seedingOnly
                            )
                            if (!isForegroundActive) {
                                if (appInForeground || Build.VERSION.SDK_INT < Build.VERSION_CODES.S) {
                                    val intent = Intent(appCtx, KyokoService::class.java).apply {
                                        putExtra(EXTRA_TITLE, info.title)
                                        putExtra(EXTRA_PROGRESS, info.progress)
                                        putExtra(EXTRA_INDETERMINATE, info.indeterminate)
                                        putExtra(EXTRA_SPEED, info.dlSpeed)
                                        putExtra(EXTRA_UL_SPEED, info.ulSpeed)
                                        putExtra(EXTRA_COMPLETED, info.completed)
                                        putExtra(EXTRA_TOTAL, info.total)
                                        putExtra(EXTRA_ETA, info.etaSeconds)
                                        putExtra(EXTRA_COUNT, info.count)
                                        putExtra(EXTRA_SEEDING_ONLY, info.seedingOnly)
                                    }
                                    try {
                                        ContextCompat.startForegroundService(appCtx, intent)
                                    } catch (_: Throwable) {
                                        // Guard ForegroundServiceStartNotAllowedException on Android 12+
                                    }
                                }
                            } else {
                                updateForegroundNotification(appCtx, info)
                            }
                        } else {
                            consecutiveIdlePolls++
                            idleTickSkip = 5
                            publishCompletedMedia(appCtx, py)
                            activeServiceRef?.get()?.releaseDownloadWakeLock()
                            if (isForegroundActive) {
                                val svc = activeServiceRef?.get()
                                if (svc != null) {
                                    svc.stopIdleNow()
                                } else {
                                    isForegroundActive = false
                                    lastNotifKey = ""
                                    try {
                                        val stopIdle = Intent(appCtx, KyokoService::class.java).apply {
                                            action = ACTION_IDLE_STOP
                                        }
                                        appCtx.startService(stopIdle)
                                    } catch (_: Throwable) {
                                        appCtx.getSystemService(NotificationManager::class.java)
                                            ?.cancel(NOTIFICATION_ID)
                                    }
                                }
                            } else {
                                appCtx.getSystemService(NotificationManager::class.java)
                                    ?.cancel(NOTIFICATION_ID)
                            }
                            if (!appInForeground || consecutiveIdlePolls >= 2) {
                                synchronized(watcherLock) {
                                    watcherFuture?.cancel(false)
                                    watcherFuture = null
                                }
                            }
                        }
                    } catch (_: Throwable) {
                    }
                }, 1500L, 1500L, TimeUnit.MILLISECONDS)
            }
        }

        private fun formatBytes(bytes: Long): String {
            if (bytes <= 0L) return "0 B"
            return when {
                bytes >= 1024L * 1024L * 1024L -> String.format(Locale.US, "%.1f GB", bytes / (1024.0 * 1024.0 * 1024.0))
                bytes >= 1024L * 1024L -> String.format(Locale.US, "%.1f MB", bytes / (1024.0 * 1024.0))
                bytes >= 1024L -> String.format(Locale.US, "%.0f KB", bytes / 1024.0)
                else -> "$bytes B"
            }
        }

        private fun formatSpeed(bps: Long): String {
            if (bps <= 0L) return ""
            return when {
                bps >= 1024L * 1024L -> String.format(Locale.US, "%.1f MB/s", bps / (1024.0 * 1024.0))
                bps >= 1024L -> String.format(Locale.US, "%.0f KB/s", bps / 1024.0)
                else -> "$bps B/s"
            }
        }

        private fun formatEta(sec: Long): String {
            if (sec <= 0L) return ""
            return when {
                sec < 60L -> "${sec}s left"
                sec < 3600L -> "${sec / 60L}m ${sec % 60L}s left"
                else -> "${sec / 3600L}h ${(sec % 3600L) / 60L}m left"
            }
        }

        private fun buildContentText(info: DownloadProgress): String {
            if (info.seedingOnly) {
                val up = formatSpeed(info.ulSpeed)
                return if (up.isNotEmpty()) "Seeding · ↑ $up" else "Seeding in background"
            }
            if (info.indeterminate) {
                val spd = formatSpeed(info.dlSpeed)
                return if (spd.isNotEmpty()) "Starting · $spd" else "Fetching metadata…"
            }
            val parts = mutableListOf("${info.progress}%")
            val spd = formatSpeed(info.dlSpeed)
            if (spd.isNotEmpty()) parts.add(spd)
            val eta = formatEta(info.etaSeconds)
            if (eta.isNotEmpty()) parts.add(eta)
            return parts.joinToString(" · ")
        }

        private fun buildSubText(info: DownloadProgress): String? {
            if (info.total <= 0L) return null
            return "${formatBytes(info.completed)} / ${formatBytes(info.total)}"
        }

        private fun bootKyokoEngine(appCtx: Context) {
            try {
                if (!Python.isStarted()) {
                    Python.start(AndroidPlatform(appCtx))
                }

                val canUsePublic = Build.VERSION.SDK_INT >= Build.VERSION_CODES.R && Environment.isExternalStorageManager()
                val publicBase = if (canUsePublic) {
                    @Suppress("DEPRECATION")
                    Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS).apply { mkdirs() }
                        .takeIf { it.canWrite() }
                } else null
                val downloadsBase = publicBase ?: (appCtx.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: appCtx.filesDir)
                val workDir = File(downloadsBase, "KYOKO").apply { mkdirs() }
                val stateDir = File(appCtx.filesDir, "kyoko_state").apply { mkdirs() }

                val aria2Candidate = File(appCtx.applicationInfo.nativeLibraryDir, "libaria2c.so")
                if (aria2Candidate.exists() && !aria2Candidate.canExecute()) {
                    try { aria2Candidate.setExecutable(true) } catch (_: Throwable) {}
                }
                val aria2Path = if (aria2Candidate.exists()) aria2Candidate.absolutePath else ""

                val py = Python.getInstance()
                val entry = py.getModule("kyoko.android_entry")
                val result = entry.callAttr(
                    "start_server",
                    workDir.absolutePath,
                    stateDir.absolutePath,
                    aria2Path,
                    DEFAULT_PORT
                ).asMap()

                val portVal = result[PyObject.fromJava("port")]?.toInt() ?: DEFAULT_PORT
                val urlVal = result[PyObject.fromJava("url")]?.toString()
                    ?: "http://127.0.0.1:$portVal/workstation"
                val tokVal = result[PyObject.fromJava("token")]?.toString() ?: ""
                val errVal = result[PyObject.fromJava("error")]?.toString() ?: ""

                activePort = portVal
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

        fun cancelActiveDownloads() {
            engineExecutor.execute {
                try {
                    if (Python.isStarted()) {
                        Python.getInstance().getModule("kyoko.android_entry")
                            .callAttr("cancel_active_downloads")
                    }
                } catch (_: Throwable) {
                }
            }
        }

        fun stopKyokoEngine() {
            isReady = false
            booting = false
            synchronized(watcherLock) {
                watcherFuture?.cancel(false)
                watcherFuture = null
            }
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
                    description = "Shows download progress only while files are actively downloading."
                    setShowBadge(false)
                }
                try { mgr.deleteNotificationChannel(TRANSFERS_CHANNEL_ID) } catch (_: Throwable) {}
                val transferNoBadgeChannel = NotificationChannel(
                    TRANSFERS_CHANNEL_NO_BADGE_ID,
                    "Transfer Alerts",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Alerts when downloads complete, torrents publish, or errors occur."
                    enableVibration(false)
                    setShowBadge(false)
                }
                val transferBadgeChannel = NotificationChannel(
                    TRANSFERS_CHANNEL_BADGE_ID,
                    "Transfer Alerts (Badge)",
                    NotificationManager.IMPORTANCE_DEFAULT
                ).apply {
                    description = "Transfer alerts with the app icon notification badge enabled."
                    enableVibration(false)
                    setShowBadge(true)
                }
                mgr.createNotificationChannel(engineChannel)
                mgr.createNotificationChannel(transferNoBadgeChannel)
                mgr.createNotificationChannel(transferBadgeChannel)
            }
        }

        private fun buildDownloadNotification(context: Context, info: DownloadProgress): Notification {
            val openIntent = Intent(context, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            }
            val piFlags = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE
            } else {
                PendingIntent.FLAG_UPDATE_CURRENT
            }
            val openPending = PendingIntent.getActivity(context, 0, openIntent, piFlags)
            val cancelIntent = Intent(context, KyokoService::class.java).apply {
                action = ACTION_CANCEL_DOWNLOADS
            }
            val cancelPending = PendingIntent.getService(context, 2, cancelIntent, piFlags)

            val builder = NotificationCompat.Builder(context, CHANNEL_ID)
                .setSmallIcon(R.drawable.ic_stat_kyoko)
                .setColor(0xFFD97757.toInt())
                .setContentTitle(info.title)
                .setContentText(buildContentText(info))
                .setProgress(100, info.progress.coerceIn(0, 100), info.indeterminate)
                .setOngoing(true)
                .setOnlyAlertOnce(true)
                .setSilent(true)
                .setShowWhen(false)
                .setBadgeIconType(NotificationCompat.BADGE_ICON_NONE)
                .setNumber(0)
                .setCategory(NotificationCompat.CATEGORY_PROGRESS)
                .setForegroundServiceBehavior(NotificationCompat.FOREGROUND_SERVICE_IMMEDIATE)
                .setContentIntent(openPending)
                .addAction(0, "Cancel", cancelPending)

            buildSubText(info)?.let { builder.setSubText(it) }
            return builder.build()
        }

        private fun updateForegroundNotification(context: Context, info: DownloadProgress) {
            if (!canPostNotif(context)) return
            val key = "${info.title}|${info.progress}|${info.indeterminate}|${buildContentText(info)}|${buildSubText(info)}"
            if (key == lastNotifKey) return
            lastNotifKey = key
            val mgr = context.getSystemService(NotificationManager::class.java) ?: return
            try {
                mgr.notify(NOTIFICATION_ID, buildDownloadNotification(context, info))
            } catch (_: SecurityException) {
            }
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        activeServiceRef = WeakReference(this)
        val nm = getSystemService(NotificationManager::class.java)
        when (intent?.action) {
            ACTION_CANCEL_DOWNLOADS -> {
                isForegroundActive = false
                lastNotifKey = ""
                releaseDownloadWakeLock()
                cancelActiveDownloads()
                stopForeground(STOP_FOREGROUND_REMOVE)
                nm?.cancel(NOTIFICATION_ID)
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_STOP -> {
                isForegroundActive = false
                lastNotifKey = ""
                releaseDownloadWakeLock()
                stopKyokoEngine()
                stopForeground(STOP_FOREGROUND_REMOVE)
                nm?.cancel(NOTIFICATION_ID)
                stopSelf()
                return START_NOT_STICKY
            }
            ACTION_IDLE_STOP -> {
                stopIdleNow()
                return START_NOT_STICKY
            }
        }

        val count = intent?.getIntExtra(EXTRA_COUNT, 0) ?: 0
        if (count <= 0) {
            stopIdleNow()
            return START_NOT_STICKY
        }

        createNotificationChannels(this)
        val info = DownloadProgress(
            title = intent?.getStringExtra(EXTRA_TITLE)?.takeIf { it.isNotBlank() } ?: "Downloading…",
            progress = (intent?.getIntExtra(EXTRA_PROGRESS, 0) ?: 0).coerceIn(0, 100),
            indeterminate = intent?.getBooleanExtra(EXTRA_INDETERMINATE, true) ?: true,
            dlSpeed = intent?.getLongExtra(EXTRA_SPEED, 0L) ?: 0L,
            ulSpeed = intent?.getLongExtra(EXTRA_UL_SPEED, 0L) ?: 0L,
            completed = intent?.getLongExtra(EXTRA_COMPLETED, 0L) ?: 0L,
            total = intent?.getLongExtra(EXTRA_TOTAL, 0L) ?: 0L,
            etaSeconds = intent?.getLongExtra(EXTRA_ETA, -1L) ?: -1L,
            count = count,
            seedingOnly = intent?.getBooleanExtra(EXTRA_SEEDING_ONLY, false) ?: false
        )
        val notification = buildDownloadNotification(this, info)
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
        acquireDownloadWakeLock()
        ensureEngineStarted(applicationContext)
        return START_NOT_STICKY
    }

    override fun onTaskRemoved(rootIntent: Intent?) {
        if (!keepRunningInBackground) {
            cancelActiveDownloads()
            stopKyokoEngine()
            stopIdleNow()
        }
        super.onTaskRemoved(rootIntent)
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW) {
            trimPythonMemory()
        }
    }

    override fun onTimeout(startId: Int, fgsType: Int) {
        stopIdleNow()
    }

    override fun onDestroy() {
        isForegroundActive = false
        lastNotifKey = ""
        releaseDownloadWakeLock()
        if (activeServiceRef?.get() === this) {
            activeServiceRef = null
        }
        super.onDestroy()
    }
}
