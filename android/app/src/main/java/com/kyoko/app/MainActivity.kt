package com.kyoko.app

import android.Manifest
import android.content.BroadcastReceiver
import android.content.ComponentCallbacks2
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.MediaStore
import android.provider.Settings
import android.util.Base64
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import java.io.File
import java.net.HttpURLConnection
import java.net.URL
import kotlin.concurrent.thread

class MainActivity : ComponentActivity() {

    private val vm: KyokoViewModel by viewModels()
    private val handler = Handler(Looper.getMainLooper())

    @Volatile
    private var holdSplash = true
    private var pendingIntentUri: Uri? = null

    private val torrentPickerLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocument()
    ) { uri ->
        if (uri != null) importTorrentUri(uri)
    }

    private val folderPickerLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocumentTree()
    ) { treeUri ->
        if (treeUri != null) {
            val resolved = resolveTreeUriToPath(treeUri)
            if (resolved.isNotBlank()) {
                vm.updateSetting("download_dir", resolved)
                vm.showMessage("Download folder updated")
            }
        }
    }

    private val notifPermLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { _ -> }

    private val readyReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            holdSplash = false
            vm.onEngineReady()
            flushPendingIntentUri()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        splash.setKeepOnScreenCondition { holdSplash }
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()

        if (savedInstanceState == null) {
            captureIntentUri(intent)
        }

        requestNotificationsIfNeeded()
        KyokoService.ensureEngineStarted(this)

        handler.postDelayed({ holdSplash = false }, 3500L)

        setContent {
            KyokoApp(
                vm = vm,
                onPickTorrentFile = {
                    torrentPickerLauncher.launch(arrayOf("application/x-bittorrent", "*/*"))
                },
                onPickDownloadFolder = {
                    folderPickerLauncher.launch(null)
                },
                onSaveToDownloads = { sourceUrl, fileName, mimeType ->
                    saveToDevice(sourceUrl, fileName, mimeType) { _, msg ->
                        handler.post { vm.showMessage(msg) }
                    }
                },
                onInstallApk = { apkFile ->
                    installApkUpdate(apkFile)
                },
                onOpenExternalUrl = { url ->
                    runCatching {
                        startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
                    }
                }
            )
        }
    }

    override fun onStart() {
        super.onStart()
        KyokoService.setAppInForeground(true, this)
        val filter = IntentFilter(KyokoService.ACTION_READY)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(readyReceiver, filter, RECEIVER_NOT_EXPORTED)
        } else {
            @Suppress("UnspecifiedRegisterReceiverFlag")
            registerReceiver(readyReceiver, filter)
        }
        if (KyokoService.isReady) {
            holdSplash = false
            vm.onEngineReady()
            flushPendingIntentUri()
        } else {
            vm.startPolling()
        }
    }

    override fun onStop() {
        super.onStop()
        try {
            unregisterReceiver(readyReceiver)
        } catch (_: Throwable) {
        }
        vm.stopPolling()
        KyokoService.setAppInForeground(false, this)
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= ComponentCallbacks2.TRIM_MEMORY_RUNNING_LOW) {
            KyokoService.trimPythonMemory()
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        captureIntentUri(intent)
        if (KyokoService.isReady) {
            flushPendingIntentUri()
        }
    }

    fun saveToDevice(
        sourceUrl: String,
        fileName: String,
        mimeType: String,
        onDone: (Boolean, String) -> Unit
    ) {
        val cleanName = fileName.replace(Regex("""[/\\:*?"<>|]+"""), "_").ifBlank { "kyoko_download.bin" }
        val cleanMime = mimeType.ifBlank { "application/octet-stream" }
        thread(name = "kyoko-save-device") {
            var conn: HttpURLConnection? = null
            try {
                val url = URL(sourceUrl)
                conn = (url.openConnection() as HttpURLConnection).apply {
                    connectTimeout = 8000
                    readTimeout = 30000
                    if (KyokoService.authToken.isNotBlank()) {
                        setRequestProperty("X-Kyoko-Token", KyokoService.authToken)
                    }
                }
                val code = conn.responseCode
                if (code !in 200..299) {
                    onDone(false, "Save failed (HTTP $code)")
                    return@thread
                }
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                    val values = ContentValues().apply {
                        put(MediaStore.Downloads.DISPLAY_NAME, cleanName)
                        put(MediaStore.Downloads.MIME_TYPE, cleanMime)
                        put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/Kyoko")
                        put(MediaStore.Downloads.IS_PENDING, 1)
                    }
                    val resolver = contentResolver
                    val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                        ?: error("Could not allocate Downloads entry")
                    try {
                        resolver.openOutputStream(uri)?.use { out ->
                            conn.inputStream.use { inp -> inp.copyTo(out, 32768) }
                        } ?: error("Cannot write to Downloads")
                        val doneVals = ContentValues().apply {
                            put(MediaStore.Downloads.IS_PENDING, 0)
                        }
                        resolver.update(uri, doneVals, null, null)
                        onDone(true, "Saved $cleanName to Downloads/Kyoko")
                    } catch (t: Throwable) {
                        runCatching { resolver.delete(uri, null, null) }
                        throw t
                    }
                } else {
                    @Suppress("DEPRECATION")
                    val dir = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Kyoko")
                    dir.mkdirs()
                    var outFile = File(dir, cleanName)
                    if (outFile.exists()) {
                        val stem = cleanName.substringBeforeLast('.')
                        val ext = cleanName.substringAfterLast('.', "")
                        outFile = File(dir, if (ext.isNotEmpty() && cleanName.contains('.')) "${stem}_${System.currentTimeMillis()}.$ext" else "${cleanName}_${System.currentTimeMillis()}")
                    }
                    outFile.outputStream().use { out ->
                        conn.inputStream.use { inp -> inp.copyTo(out, 32768) }
                    }
                    onDone(true, "Saved ${outFile.name} to Downloads/Kyoko")
                }
            } catch (t: Throwable) {
                onDone(false, "Save failed: ${t.message ?: "error"}")
            } finally {
                conn?.disconnect()
            }
        }
    }

    private fun installApkUpdate(apkFile: File) {
        try {
            if (!apkFile.isFile) {
                vm.showMessage("Update APK missing")
                return
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && !packageManager.canRequestPackageInstalls()) {
                vm.showMessage("Allow installing unknown apps for KYOKO, then tap Install")
                val permIntent = Intent(
                    Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                    Uri.parse("package:$packageName")
                ).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                startActivity(permIntent)
                return
            }
            val uri = FileProvider.getUriForFile(this, "$packageName.fileprovider", apkFile)
            val intent = Intent(Intent.ACTION_VIEW).apply {
                setDataAndType(uri, "application/vnd.android.package-archive")
                addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            startActivity(intent)
        } catch (t: Throwable) {
            vm.showMessage("Unable to launch APK installer: ${t.message ?: "error"}")
        }
    }

    private fun requestNotificationsIfNeeded() {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            val granted = ContextCompat.checkSelfPermission(
                this,
                Manifest.permission.POST_NOTIFICATIONS
            ) == PackageManager.PERMISSION_GRANTED
            if (!granted) {
                notifPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
            }
        }
    }

    private fun captureIntentUri(intent: Intent?) {
        val data = intent?.data ?: return
        pendingIntentUri = data
    }

    private fun flushPendingIntentUri() {
        val uri = pendingIntentUri ?: return
        pendingIntentUri = null
        val scheme = uri.scheme?.lowercase() ?: ""
        if (scheme == "magnet" || scheme == "http" || scheme == "https") {
            vm.addMagnetOrUrl(uri.toString())
        } else {
            importTorrentUri(uri)
        }
    }

    private fun importTorrentUri(uri: Uri) {
        try {
            val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() } ?: return
            if (bytes.isEmpty()) return
            val name = uri.lastPathSegment?.substringAfterLast('/')?.ifBlank { "transfer.torrent" } ?: "transfer.torrent"
            val b64 = Base64.encodeToString(bytes, Base64.NO_WRAP)
            vm.addTorrentFile(name, b64)
        } catch (t: Throwable) {
            vm.showMessage("Could not read torrent file")
        }
    }

    private fun resolveTreeUriToPath(treeUri: Uri): String {
        try {
            contentResolver.takePersistableUriPermission(
                treeUri,
                Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
            )
        } catch (_: Throwable) {
        }
        return try {
            val docId = DocumentsContract.getTreeDocumentId(treeUri) ?: return ""
            if (docId.startsWith("raw:", ignoreCase = true)) {
                return docId.substring(4)
            }
            val parts = docId.split(":", limit = 2)
            val vol = parts.getOrNull(0) ?: ""
            val rel = parts.getOrNull(1)?.trimStart('/') ?: ""
            val extRoot = Environment.getExternalStorageDirectory().absolutePath
            val base = when {
                vol.equals("primary", ignoreCase = true) -> extRoot
                vol.equals("home", ignoreCase = true) -> "$extRoot/Documents"
                vol.isNotBlank() -> "/storage/$vol"
                else -> extRoot
            }
            if (rel.isBlank()) base else "$base/$rel"
        } catch (_: Throwable) {
            ""
        }
    }
}
