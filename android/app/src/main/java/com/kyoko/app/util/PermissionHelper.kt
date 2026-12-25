package com.kyoko.app.util

import android.Manifest
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.DocumentsContract
import android.provider.Settings
import androidx.core.content.ContextCompat
import androidx.documentfile.provider.DocumentFile
import com.kyoko.app.BuildConfig
import java.io.File

object PermissionHelper {
    fun hasNotificationPermission(context: Context): Boolean {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU) return true
        return ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.POST_NOTIFICATIONS,
        ) == PackageManager.PERMISSION_GRANTED
    }

    fun hasAllFilesAccess(context: Context): Boolean {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Environment.isExternalStorageManager()
        } else {
            ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.WRITE_EXTERNAL_STORAGE,
            ) == PackageManager.PERMISSION_GRANTED
        }
    }

    /** Android 10 and older need the classic storage permission before anything reaches shared folders. */
    fun needsLegacyStoragePermission(context: Context): Boolean =
        Build.VERSION.SDK_INT <= Build.VERSION_CODES.Q && ContextCompat.checkSelfPermission(
            context,
            Manifest.permission.WRITE_EXTERNAL_STORAGE,
        ) != PackageManager.PERMISSION_GRANTED

    /** The Google Play build does not declare all-files access. */
    val supportsAllFilesAccess: Boolean
        get() = !BuildConfig.PLAY_BUILD && Build.VERSION.SDK_INT >= Build.VERSION_CODES.R

    fun createAllFilesAccessIntent(context: Context): Intent {
        return if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
            Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION).apply {
                data = Uri.parse("package:${context.packageName}")
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
        } else {
            createAppDetailsIntent(context)
        }
    }

    fun createAppNotificationSettingsIntent(context: Context): Intent {
        return Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS).apply {
            putExtra(Settings.EXTRA_APP_PACKAGE, context.packageName)
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
    }

    fun createAppDetailsIntent(context: Context): Intent {
        return Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS).apply {
            data = Uri.parse("package:${context.packageName}")
            addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
        }
    }

    /**
     * Public Download/Kyoko whenever it is really writable (Android 11+ allows that without any
     * permission), otherwise the app's own folder. Probes instead of trusting permission flags.
     */
    fun defaultPublicDownloadDir(context: Context): File {
        val public = StorageRoots.publicDownloadDir()
        if (isWritable(public)) return public
        return StorageRoots.privateDownloadDir(context).apply { mkdirs() }
    }

    private fun isWritable(dir: File): Boolean = runCatching {
        dir.mkdirs()
        val probe = File.createTempFile(".kyoko", ".probe", dir)
        probe.writeText("ok")
        probe.delete()
        true
    }.getOrDefault(false)

    /**
     * Best-effort conversion of a SAF OpenDocumentTree URI into a real POSIX path on Android.
     * Falls back cleanly to a readable path under primary external storage when possible.
     */
    fun resolveTreeUriToPath(context: Context, treeUri: Uri): String {
        val docId = runCatching { DocumentsContract.getTreeDocumentId(treeUri) }.getOrNull()
        if (!docId.isNullOrBlank()) {
            val parts = docId.split(":", limit = 2)
            val volume = parts[0]
            val rel = parts.getOrElse(1) { "" }.trimStart('/')
            val validVolume = volume.isNotBlank() &&
                '/' !in volume &&
                '\\' !in volume &&
                '\u0000' !in volume &&
                volume != "." &&
                volume != ".."
            val relSegments = if (rel.isEmpty()) emptyList() else rel.split('/')
            val validRel = '\\' !in rel &&
                '\u0000' !in rel &&
                relSegments.none { it == ".." || it == "." }

            if (validVolume && validRel) {
                val baseDir: File? = when {
                    volume.equals("primary", ignoreCase = true) -> Environment.getExternalStorageDirectory()
                    volume.equals("home", ignoreCase = true) ->
                        Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOCUMENTS)
                    else -> File("/storage", volume).takeIf { it.exists() || it.parentFile?.exists() == true }
                }
                if (baseDir != null) {
                    val baseCanon = runCatching { baseDir.canonicalFile }.getOrDefault(baseDir.absoluteFile)
                    val candidate = if (rel.isEmpty()) baseDir else File(baseDir, rel)
                    val candCanon = runCatching { candidate.canonicalFile }.getOrNull()
                    if (candCanon != null && (
                            candCanon.path == baseCanon.path ||
                                candCanon.path.startsWith(baseCanon.path + File.separator)
                            )
                    ) {
                        if (volume.equals("primary", ignoreCase = true) ||
                            volume.equals("home", ignoreCase = true) ||
                            candCanon.exists() ||
                            candCanon.parentFile?.exists() == true
                        ) {
                            return candCanon.path
                        }
                    }
                }
            }
        }
        val docName = DocumentFile.fromTreeUri(context, treeUri)?.name
        if (!docName.isNullOrBlank() &&
            docName != "." &&
            docName != ".." &&
            '/' !in docName &&
            '\\' !in docName &&
            '\u0000' !in docName
        ) {
            val downloads = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
            val baseCanon = runCatching { downloads.canonicalFile }.getOrDefault(downloads.absoluteFile)
            val cand = runCatching { File(downloads, docName).canonicalFile }.getOrNull()
            if (cand != null && cand.path.startsWith(baseCanon.path + File.separator)) {
                return cand.path
            }
        }
        return defaultPublicDownloadDir(context).absolutePath
    }
}
