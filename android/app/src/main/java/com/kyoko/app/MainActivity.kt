package com.kyoko.app

import android.Manifest
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.lifecycle.lifecycleScope
import com.kyoko.app.ui.KyokoAppRoot
import com.kyoko.app.ui.navigation.KyokoTab
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.PermissionHelper
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File

class MainActivity : ComponentActivity() {
    private var incomingText by mutableStateOf("")
    private var pickedUploadPath by mutableStateOf("")
    private var hasAllFilesAccess by mutableStateOf(false)
    private var notificationsGranted by mutableStateOf(true)
    private var initialTab by mutableStateOf(KyokoTab.Workstation)
    private var shortcutAction by mutableStateOf<String?>(null)
    private var shortcutNonce by mutableIntStateOf(0)

    companion object {
        const val ACTION_ADD_TORRENT = "com.kyoko.app.ACTION_ADD_TORRENT"
        const val ACTION_SEARCH_TORRENTS = "com.kyoko.app.ACTION_SEARCH_TORRENTS"
    }

    private val pickTorrentLauncher = registerForActivityResult(
        ActivityResultContracts.OpenMultipleDocuments(),
    ) { uris: List<Uri> ->
        if (uris.isEmpty()) return@registerForActivityResult
        lifecycleScope.launch {
            val bytesList = uris.mapNotNull { MediaExportHelper.readTorrentBytes(this@MainActivity, it) }
            if (bytesList.isNotEmpty()) {
                val app = application as KyokoApplication
                app.client.addBatch(rawText = "", torrentBytesList = bytesList)
            }
        }
    }

    private val pickUploadFolderLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocumentTree(),
    ) { uri: Uri? ->
        if (uri != null) {
            pickedUploadPath = PermissionHelper.resolveTreeUriToPath(this, uri)
            initialTab = KyokoTab.Upload
        }
    }

    private val pickUploadFileLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocument(),
    ) { uri: Uri? ->
        if (uri != null) {
            val app = application as KyokoApplication
            val tmpDir = File(filesDir, "upload_staging").apply { mkdirs() }
            val name = MediaExportHelper.displayName(this, uri)
                ?: uri.lastPathSegment?.substringAfterLast('/')
                ?: "shared_file.bin"
            val dest = File(tmpDir, name.replace('/', '_').trimStart('.').ifBlank { "shared_file.bin" })
            // Stream the copy: reading a multi-gigabyte pick into memory crashes the app.
            lifecycleScope.launch {
                val copied = withContext(Dispatchers.IO) {
                    runCatching {
                        contentResolver.openInputStream(uri)?.use { input ->
                            dest.outputStream().use { input.copyTo(it, 256 * 1024) }
                        } != null
                    }.getOrDefault(false)
                }
                if (copied) {
                    pickedUploadPath = dest.absolutePath
                    initialTab = KyokoTab.Upload
                }
            }
        }
    }

    private val pickDownloadFolderLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocumentTree(),
    ) { uri: Uri? ->
        if (uri != null) {
            val resolved = PermissionHelper.resolveTreeUriToPath(this, uri)
            lifecycleScope.launch {
                val app = application as KyokoApplication
                val cur = app.client.snapshot.value.settings
                app.client.updateSettings(cur.copy(downloadDir = resolved), restartEngine = true)
            }
        }
    }

    private val notifPermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { granted ->
        notificationsGranted = granted
    }

    private val storagePermissionLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission(),
    ) { refreshPermissionFlags() }

    override fun onCreate(savedInstanceState: Bundle?) {
        installSplashScreen()
        super.onCreate(savedInstanceState)

        val app = application as KyokoApplication
        refreshPermissionFlags()
        app.ensureTransferMonitoring()
        handleIncomingIntent(intent)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !PermissionHelper.hasNotificationPermission(this)) {
            notifPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
        if (savedInstanceState == null && PermissionHelper.needsLegacyStoragePermission(this)) {
            storagePermissionLauncher.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE)
        }

        setContent {
            val snapshot by app.client.snapshot.collectAsState()
            val isOffline by app.isOffline.collectAsState()
            val sysDark = isSystemInDarkTheme()
            val useDark = when (snapshot.settings.theme.lowercase()) {
                "light" -> false
                "dark" -> true
                else -> sysDark
            }

            LaunchedEffect(useDark) {
                val statusStyle = if (useDark) {
                    SystemBarStyle.dark(Color.rgb(11, 11, 11))
                } else {
                    SystemBarStyle.light(Color.rgb(243, 241, 236), Color.rgb(20, 20, 19))
                }
                val navStyle = if (useDark) {
                    SystemBarStyle.dark(Color.rgb(20, 20, 19))
                } else {
                    SystemBarStyle.light(Color.rgb(255, 255, 255), Color.rgb(20, 20, 19))
                }
                enableEdgeToEdge(statusBarStyle = statusStyle, navigationBarStyle = navStyle)
            }

            KyokoAppRoot(
                client = app.client,
                appVersion = BuildConfig.VERSION_NAME,
                pickedUploadPath = pickedUploadPath,
                initialTab = initialTab,
                initialAddText = incomingText,
                isOffline = isOffline,
                shortcutAction = shortcutAction,
                shortcutNonce = shortcutNonce,
                hasAllFilesAccess = hasAllFilesAccess,
                notificationsGranted = notificationsGranted,
                onPickTorrentFiles = {
                    pickTorrentLauncher.launch(arrayOf("application/x-bittorrent", "*/*"))
                },
                onPickUploadFolder = { pickUploadFolderLauncher.launch(null) },
                onPickUploadFile = { pickUploadFileLauncher.launch(arrayOf("*/*")) },
                onClearUploadPath = { pickedUploadPath = "" },
                onPickDownloadFolder = { pickDownloadFolderLauncher.launch(null) },
                onRequestAllFilesAccess = {
                    if (PermissionHelper.needsLegacyStoragePermission(this)) {
                        storagePermissionLauncher.launch(Manifest.permission.WRITE_EXTERNAL_STORAGE)
                    } else {
                        runCatching { startActivity(PermissionHelper.createAllFilesAccessIntent(this)) }
                    }
                },
                onRequestNotificationPerm = {
                    if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !PermissionHelper.hasNotificationPermission(this)) {
                        notifPermissionLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                    } else {
                        runCatching { startActivity(PermissionHelper.createAppNotificationSettingsIntent(this)) }
                    }
                },
                onShareFileOrFolder = { path ->
                    MediaExportHelper.shareFileOrFolder(this, path)
                },
            )
        }
    }

    override fun onResume() {
        super.onResume()
        val prevAllFiles = hasAllFilesAccess
        refreshPermissionFlags()
        // If user just granted All Files Access, switch off hidden Android/data/ folder to public Download/Kyoko
        if (hasAllFilesAccess && !prevAllFiles) {
            lifecycleScope.launch {
                val app = application as KyokoApplication
                val cur = app.client.snapshot.value.settings
                val dir = cur.downloadDir
                if (dir.isBlank() || dir.contains("/Android/data/")) {
                    @Suppress("DEPRECATION")
                    val pub = File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Kyoko")
                    runCatching { pub.mkdirs() }
                    if (pub.exists() && pub.canWrite()) {
                        app.client.updateSettings(cur.copy(downloadDir = pub.absolutePath), restartEngine = false)
                    }
                }
            }
        }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        handleIncomingIntent(intent)
    }

    private fun refreshPermissionFlags() {
        hasAllFilesAccess = PermissionHelper.hasAllFilesAccess(this)
        notificationsGranted = PermissionHelper.hasNotificationPermission(this)
    }

    private fun handleIncomingIntent(intent: Intent?) {
        if (intent == null) return
        when (intent.action) {
            ACTION_ADD_TORRENT -> {
                initialTab = KyokoTab.Workstation
                shortcutAction = ACTION_ADD_TORRENT
                shortcutNonce++
                return
            }
            ACTION_SEARCH_TORRENTS -> {
                initialTab = KyokoTab.Workstation
                shortcutAction = ACTION_SEARCH_TORRENTS
                shortcutNonce++
                return
            }
        }
        val data = intent.data ?: return
        when (data.scheme?.lowercase()) {
            "magnet" -> {
                incomingText = data.toString()
                initialTab = KyokoTab.Workstation
            }
            "content", "file" -> {
                lifecycleScope.launch {
                    val bytes = MediaExportHelper.readTorrentBytes(this@MainActivity, data)
                    if (bytes != null && bytes.isNotEmpty()) {
                        (application as KyokoApplication).client.addBatch(rawText = "", torrentBytesList = listOf(bytes))
                        initialTab = KyokoTab.Workstation
                    }
                }
            }
        }
    }
}
