package com.kyoko.app

import android.Manifest
import android.content.BroadcastReceiver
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
import android.util.Base64
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.activity.viewModels
import androidx.core.content.ContextCompat
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen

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

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        captureIntentUri(intent)
        if (KyokoService.isReady) {
            flushPendingIntentUri()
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
