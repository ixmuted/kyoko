package com.kyoko.app

import android.Manifest
import android.content.Intent
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.widget.Toast
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color as ComposeColor
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.lifecycle.lifecycleScope
import com.kyoko.app.ui.KyokoAppRoot
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.navigation.KyokoTab
import com.kyoko.app.util.ApkIntegrityVerifier
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.PermissionHelper
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.util.UUID

class MainActivity : ComponentActivity() {
    private var integrityTampered by mutableStateOf(false)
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
            var rejected = 0
            var added = 0
            var lastOkMsg: String? = null
            var lastError: String? = null
            for (uri in uris) {
                val bytes = withContext(Dispatchers.IO) {
                    val displayName = MediaExportHelper.displayName(this@MainActivity, uri)
                    if (!displayName.isNullOrBlank() && !displayName.endsWith(".torrent", ignoreCase = true)) {
                        return@withContext null
                    }
                    MediaExportHelper.readTorrentBytes(this@MainActivity, uri)
                        ?.takeIf { MediaExportHelper.isLikelyTorrentBytes(it) }
                }
                if (bytes == null) {
                    rejected++
                    continue
                }
                val res = app.client.addBatch(rawText = "", torrentBytesList = listOf(bytes))
                if (res.ok) {
                    added += res.count
                    if (!res.message.isNullOrBlank()) lastOkMsg = res.message
                } else {
                    lastError = res.error ?: "Unable to add .torrent file"
                }
            }
            val feedback = when {
                rejected > 0 && added == 0 && lastOkMsg == null -> "Only valid .torrent files are supported"
                lastError != null && added == 0 && lastOkMsg == null -> lastError
                added > 0 && rejected > 0 -> "Added $added transfer(s) ($rejected invalid skipped)"
                added > 0 -> "Added $added transfer(s)"
                lastOkMsg != null -> lastOkMsg
                else -> null
            }
            if (feedback != null) {
                Toast.makeText(this@MainActivity, feedback, Toast.LENGTH_SHORT).show()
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

        // Verify APK signing certificate before initializing the engine or handling intents.
        if (ApkIntegrityVerifier.verify(this) is ApkIntegrityVerifier.Result.Tampered) {
            integrityTampered = true
            enableEdgeToEdge(
                statusBarStyle = SystemBarStyle.dark(Color.rgb(11, 11, 11)),
                navigationBarStyle = SystemBarStyle.dark(Color.rgb(11, 11, 11)),
            )
            setContent {
                ApkTamperBlockedScreen(
                    onClose = { finishAndRemoveTask() },
                )
            }
            return
        }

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
                        val res = app.client.addBatch(rawText = "", torrentBytesList = listOf(bytes))
                        initialTab = KyokoTab.Workstation
                        val msg = if (res.ok) {
                            res.message ?: "Added transfer"
                        } else {
                            res.error ?: "Unable to add .torrent file"
                        }
                        Toast.makeText(this@MainActivity, msg, Toast.LENGTH_SHORT).show()
                    }
                },
                onDismissPendingTorrent = { pendingTorrentImport = null },
                isOffline = isOffline,
                shortcutAction = shortcutAction,
                shortcutNonce = shortcutNonce,
                hasAllFilesAccess = hasAllFilesAccess,
                notificationsGranted = notificationsGranted,
                onPickTorrentFiles = {
                    pickTorrentLauncher.launch(
                        arrayOf("application/x-bittorrent", "application/octet-stream"),
                    )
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
        if (integrityTampered) return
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
        if (integrityTampered) return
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
        if (intent.action == Intent.ACTION_SEND) {
            intent.action = null
            val sharedText = intent.getStringExtra(Intent.EXTRA_TEXT)?.trim().orEmpty()
            intent.removeExtra(Intent.EXTRA_TEXT)
            if (sharedText.isNotBlank()) {
                incomingText = sharedText
                incomingTextNonce++
                initialTab = KyokoTab.Workstation
                return
            }
            val sharedStream: Uri? = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                intent.getParcelableExtra(Intent.EXTRA_STREAM, Uri::class.java)
            } else {
                @Suppress("DEPRECATION")
                intent.getParcelableExtra(Intent.EXTRA_STREAM)
            }
            intent.removeExtra(Intent.EXTRA_STREAM)
            if (sharedStream != null && sharedStream.scheme?.lowercase() == "content") {
                importContentTorrentUri(sharedStream)
            }
            return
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
            "content" -> importContentTorrentUri(data)
            "file" -> Unit // Reject file:// URIs outright.
        }
    }

    private fun importContentTorrentUri(data: Uri) {
        lifecycleScope.launch {
            val pending = withContext(Dispatchers.IO) {
                val mime = runCatching { contentResolver.getType(data) }.getOrNull()?.lowercase()
                val bytes = MediaExportHelper.readTorrentBytes(this@MainActivity, data) ?: return@withContext null
                if (!MediaExportHelper.isLikelyTorrentBytes(bytes)) return@withContext null
                val mimeOk = mime == null ||
                    mime == "application/x-bittorrent" ||
                    mime == "application/x-torrent" ||
                    mime == "application/bittorrent" ||
                    mime == "application/octet-stream" ||
                    mime == "application/force-download" ||
                    mime == "application/download"
                if (!mimeOk) return@withContext null
                val label = sanitizeUploadFileName(
                    MediaExportHelper.displayName(this@MainActivity, data) ?: "transfer.torrent",
                )
                label to bytes
            }
            if (pending != null) {
                pendingTorrentImport = pending
                initialTab = KyokoTab.Workstation
            } else {
                Toast.makeText(
                    this@MainActivity,
                    "Only valid .torrent files are supported",
                    Toast.LENGTH_SHORT,
                ).show()
            }
        }
    }
}

@Composable
private fun ApkTamperBlockedScreen(onClose: () -> Unit) {
    val bg = ComposeColor(0xFF0B0B0B)
    val surface = ComposeColor(0xFF161615)
    val border = ComposeColor(0xFF2B2A28)
    val danger = ComposeColor(0xFFE05252)
    val dangerBg = ComposeColor(0x22E05252)
    val textPrimary = ComposeColor(0xFFF3F1EC)
    val textSecondary = ComposeColor(0xFFA8A49B)

    Box(
        modifier = Modifier
            .fillMaxSize()
            .background(bg)
            .statusBarsPadding()
            .navigationBarsPadding()
            .padding(24.dp),
        contentAlignment = Alignment.Center,
    ) {
        Column(
            modifier = Modifier
                .widthIn(max = 400.dp)
                .fillMaxWidth()
                .clip(RoundedCornerShape(24.dp))
                .background(surface)
                .border(1.dp, border, RoundedCornerShape(24.dp))
                .padding(horizontal = 24.dp, vertical = 28.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
            verticalArrangement = Arrangement.spacedBy(14.dp),
        ) {
            Box(
                modifier = Modifier
                    .size(56.dp)
                    .clip(CircleShape)
                    .background(dangerBg),
                contentAlignment = Alignment.Center,
            ) {
                KyokoIcon(
                    icon = KyokoIconName.ShieldAlert,
                    size = 28.dp,
                    tint = danger,
                )
            }
            Text(
                text = "App Signature Invalid",
                color = textPrimary,
                fontSize = 20.sp,
                fontWeight = FontWeight.SemiBold,
                textAlign = TextAlign.Center,
            )
            Text(
                text = "This Kyoko package does not match the official release signing certificate and may have been modified or repacked. For your security, Kyoko will not run.",
                color = textSecondary,
                fontSize = 14.sp,
                lineHeight = 20.sp,
                textAlign = TextAlign.Center,
            )
            Text(
                text = "Please reinstall Kyoko from the official GitHub Releases page.",
                color = textSecondary,
                fontSize = 13.sp,
                lineHeight = 18.sp,
                textAlign = TextAlign.Center,
            )
            Spacer(modifier = Modifier.height(6.dp))
            Button(
                onClick = onClose,
                modifier = Modifier
                    .fillMaxWidth()
                    .height(48.dp),
                shape = RoundedCornerShape(14.dp),
                colors = ButtonDefaults.buttonColors(
                    containerColor = danger,
                    contentColor = ComposeColor.White,
                ),
            ) {
                Text(
                    text = "Close Kyoko",
                    fontSize = 15.sp,
                    fontWeight = FontWeight.Medium,
                )
            }
        }
    }
}
