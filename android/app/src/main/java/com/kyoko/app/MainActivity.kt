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
import java.util.UUID

class MainActivity : ComponentActivity() {
    private var incomingText by mutableStateOf("")
    private var incomingTextNonce by mutableIntStateOf(0)
    private var pendingTorrentImport by mutableStateOf<Pair<String, ByteArray>?>(null)
    private var pickedUploadPath by mutableStateOf("")
    private var hasAllFilesAccess by mutableStateOf(false)
    private var notificationsGranted by mutableStateOf(true)
    private var initialTab by mutableStateOf(KyokoTab.Workstation)
    private var shortcutAction by mutableStateOf<String?>(null)
    private var shortcutNonce by mutableIntStateOf(0)

    companion object {
        const val ACTION_ADD_TORRENT = "com.kyoko.app.ACTION_ADD_TORRENT"
        const val ACTION_SEARCH_TORRENTS = "com.kyoko.app.ACTION_SEARCH_TORRENTS"
        const val ACTION_OPEN_UPDATES = "com.kyoko.app.ACTION_OPEN_UPDATES"
        private val BIDI_CHARS = setOf('\u200E', '\u200F', '\u061C')

        private fun sanitizeUploadFileName(raw: String): String {
            val cleaned = buildString(raw.length) {
                for (ch in raw) {
                    when {
                        ch == '/' || ch == '\\' || ch == '\u0000' -> append('_')
                        ch in '\u202A'..'\u202E' || ch in '\u2066'..'\u2069' || ch in BIDI_CHARS -> Unit
                        ch.code < 32 -> Unit
                        else -> append(ch)
                    }
                }
            }.replace("..", "_").trim().trimStart('.')
            return cleaned.take(180).ifBlank { "shared_file.bin" }
        }
    }

    private val pickTorrentLauncher = registerForActivityResult(
        ActivityResultContracts.OpenMultipleDocuments(),
    ) { uris: List<Uri> ->
        if (uris.isEmpty()) return@registerForActivityResult
        lifecycleScope.launch {
            val app = application as KyokoApplication
            // Process one .torrent at a time so we never hold N × 32 MB arrays in memory simultaneously.
            for (uri in uris) {
                val bytes = withContext(Dispatchers.IO) {
                    MediaExportHelper.readTorrentBytes(this@MainActivity, uri)
                        ?.takeIf { MediaExportHelper.isLikelyTorrentBytes(it) }
                } ?: continue
                app.client.addBatch(rawText = "", torrentBytesList = listOf(bytes))
            }
        }
    }

    private val pickUploadFolderLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocumentTree(),
    ) { uri: Uri? ->
        if (uri != null) {
            lifecycleScope.launch {
                val resolved = withContext(Dispatchers.IO) {
                    PermissionHelper.resolveTreeUriToPath(this@MainActivity, uri)
                }
                pickedUploadPath = resolved
                initialTab = KyokoTab.Upload
            }
        }
    }

    private val pickUploadFileLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocument(),
    ) { uri: Uri? ->
        if (uri != null) {
            // Stream the copy off main thread into a unique UUID subdir with canonical containment.
            lifecycleScope.launch {
                val dest = withContext(Dispatchers.IO) {
                    val stagingRoot = File(filesDir, "upload_staging").apply { mkdirs() }
                    val subDir = File(stagingRoot, UUID.randomUUID().toString()).apply { mkdirs() }
                    val rawName = MediaExportHelper.displayName(this@MainActivity, uri)
                        ?: uri.lastPathSegment?.substringAfterLast('/')
                        ?: "shared_file.bin"
                    val safeName = sanitizeUploadFileName(rawName)
                    val target = File(subDir, safeName)
                    val subCanon = runCatching { subDir.canonicalPath }.getOrDefault(subDir.absolutePath)
                    val targetCanon = runCatching { target.canonicalPath }.getOrNull()
                    if (targetCanon == null || !targetCanon.startsWith(subCanon + File.separator)) {
                        runCatching { subDir.deleteRecursively() }
                        return@withContext null
                    }
                    try {
                        val copied = contentResolver.openInputStream(uri)?.use { input ->
                            target.outputStream().use { input.copyTo(it, 256 * 1024) }
                        } != null
                        if (copied) {
                            target
                        } else {
                            runCatching { target.delete() }
                            runCatching { subDir.deleteRecursively() }
                            null
                        }
                    } catch (_: Throwable) {
                        runCatching { target.delete() }
                        runCatching { subDir.deleteRecursively() }
                        null
                    }
                }
                if (dest != null) {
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
            lifecycleScope.launch {
                val resolved = withContext(Dispatchers.IO) {
                    PermissionHelper.resolveTreeUriToPath(this@MainActivity, uri)
                }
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
        if (savedInstanceState == null) {
            handleIncomingIntent(intent)
        }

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
                initialAddNonce = incomingTextNonce,
                pendingTorrentImport = pendingTorrentImport,
                onConfirmPendingTorrent = { bytes ->
                    pendingTorrentImport = null
                    lifecycleScope.launch {
                        app.client.addBatch(rawText = "", torrentBytesList = listOf(bytes))
                        initialTab = KyokoTab.Workstation
                    }
                },
                onDismissPendingTorrent = { pendingTorrentImport = null },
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
            lifecycleScope.launch(Dispatchers.IO) {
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
                intent.action = null
                return
            }
            ACTION_SEARCH_TORRENTS -> {
                initialTab = KyokoTab.Workstation
                shortcutAction = ACTION_SEARCH_TORRENTS
                shortcutNonce++
                intent.action = null
                return
            }
            ACTION_OPEN_UPDATES -> {
                shortcutAction = ACTION_OPEN_UPDATES
                shortcutNonce++
                intent.action = null
                return
            }
        }
        val data = intent.data ?: return
        val scheme = data.scheme?.lowercase()
        // Consume intent data immediately so rotation or lifecycle replay cannot re-trigger import.
        intent.data = null
        when (scheme) {
            "magnet" -> {
                incomingText = data.toString()
                incomingTextNonce++
                initialTab = KyokoTab.Workstation
            }
            "content" -> {
                lifecycleScope.launch {
                    val pending = withContext(Dispatchers.IO) {
                        val mime = runCatching { contentResolver.getType(data) }.getOrNull()?.lowercase()
                        val bytes = MediaExportHelper.readTorrentBytes(this@MainActivity, data) ?: return@withContext null
                        if (!MediaExportHelper.isLikelyTorrentBytes(bytes)) return@withContext null
                        val mimeOk = mime == null ||
                            mime == "application/x-bittorrent" ||
                            mime == "application/octet-stream" ||
                            mime == "application/force-download"
                        if (!mimeOk) return@withContext null
                        val label = sanitizeUploadFileName(
                            MediaExportHelper.displayName(this@MainActivity, data) ?: "transfer.torrent",
                        )
                        label to bytes
                    }
                    if (pending != null) {
                        pendingTorrentImport = pending
                        initialTab = KyokoTab.Workstation
                    }
                }
            }
            "file" -> Unit // Reject file:// URIs outright.
        }
    }
}
