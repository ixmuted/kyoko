package com.kyoko.app.util

import android.Manifest
import android.content.ClipData
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.webkit.MimeTypeMap
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.File

object MediaExportHelper {
    private const val LEDGER = "kyoko_exports"
    private const val SPARE_BYTES = 100L * 1024L * 1024L
    private val publishLock = Mutex()

    fun mimeOf(file: File): String =
        MimeTypeMap.getSingleton().getMimeTypeFromExtension(file.extension.lowercase()) ?: "application/octet-stream"

    /**
     * Makes a finished download visible to the gallery, music and file apps.
     * Files already in shared storage are only indexed; files in the app's private
     * folder are copied into Movies, Pictures, Music or Download (once each).
     * Returns the number of files that could not be published.
     */
    suspend fun publishCompleted(context: Context, root: File?): Int = withContext(Dispatchers.IO) {
        publishLock.withLock {
            val files = ContentFiles.listFiles(root)
            if (root == null || files.isEmpty()) return@withLock 0
            val toScan = mutableListOf<String>()
            val ledger = context.getSharedPreferences(LEDGER, Context.MODE_PRIVATE)
            var failed = 0
            for (file in files) {
                if (isShared(context, file)) {
                    toScan.add(file.absolutePath)
                    continue
                }
                val key = "${file.absolutePath}|${file.length()}"
                if (ledger.contains(key)) continue
                val subDir = if (root.isDirectory) {
                    val parent = file.parentFile?.absolutePath.orEmpty()
                    "/${root.name}${parent.removePrefix(root.absolutePath)}"
                } else {
                    ""
                }
                if (copyToShared(context, file, subDir)) ledger.edit().putBoolean(key, true).apply() else failed++
            }
            if (toScan.isNotEmpty()) scan(context, toScan)
            failed
        }
    }

    fun scan(context: Context, paths: List<String>) {
        if (paths.isEmpty()) return
        val mimes = paths.map { mimeOf(File(it)) }.toTypedArray()
        runCatching { MediaScannerConnection.scanFile(context, paths.toTypedArray(), mimes, null) }
    }

    fun forgetPublished(context: Context) {
        context.getSharedPreferences(LEDGER, Context.MODE_PRIVATE).edit().clear().apply()
    }

    /** Prunes stale temp zip archives, orphan caches, and unreferenced upload staging files so storage never bloats. */
    fun cleanupTempStorage(
        context: Context,
        protectedPaths: Set<String> = emptySet(),
        maxAgeMs: Long = 3_600_000L,
    ) {
        val cutoff = System.currentTimeMillis() - maxAgeMs
        val tempDirs = listOfNotNull(
            File(context.filesDir, "kyoko_state/tmp_zips"),
            File(context.filesDir, "state/tmp_zips"),
            File(context.filesDir, "tmp_zips"),
            File(context.cacheDir, "tmp_zips"),
            context.externalCacheDir?.let { File(it, "tmp_zips") },
        )
        for (dir in tempDirs) {
            if (!dir.exists() || !dir.isDirectory) continue
            dir.listFiles()?.forEach { child ->
                if (child.lastModified() < cutoff) {
                    runCatching { child.deleteRecursively() }
                }
            }
        }
        val staging = File(context.filesDir, "upload_staging")
        if (staging.exists() && staging.isDirectory) {
            staging.listFiles()?.forEach { child ->
                val keep = child.absolutePath in protectedPaths
                if (!keep && child.lastModified() < cutoff) {
                    runCatching { child.deleteRecursively() }
                }
            }
        }
    }

    @Suppress("DEPRECATION")
    private fun isShared(context: Context, file: File): Boolean {
        val path = file.absolutePath
        val shared = Environment.getExternalStorageDirectory().absolutePath
        val inAndroidDir = path.startsWith("$shared/Android/")
        val inAppDir = path.startsWith(context.filesDir.absolutePath)
        return !inAndroidDir && !inAppDir && (path.startsWith(shared) || path.startsWith("/storage/"))
    }

    @Suppress("DEPRECATION")
    private fun copyToShared(context: Context, file: File, subDir: String): Boolean {
        val kind = ContentFiles.kindOf(file.name)
        val baseDir = when (kind) {
            MediaKind.Video -> Environment.DIRECTORY_MOVIES
            MediaKind.Audio -> Environment.DIRECTORY_MUSIC
            MediaKind.Image -> Environment.DIRECTORY_PICTURES
            MediaKind.Other -> Environment.DIRECTORY_DOWNLOADS
        }
        val usable = Environment.getExternalStorageDirectory().usableSpace
        if (usable < file.length() + SPARE_BYTES) return false
        val relative = "$baseDir/Kyoko$subDir"

        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.WRITE_EXTERNAL_STORAGE) ==
                PackageManager.PERMISSION_GRANTED
            if (!granted) return false
            return runCatching {
                val dest = File(Environment.getExternalStorageDirectory(), "$relative/${file.name}")
                dest.parentFile?.mkdirs()
                if (!dest.exists() || dest.length() != file.length()) file.copyTo(dest, overwrite = true)
                scan(context, listOf(dest.absolutePath))
                true
            }.getOrDefault(false)
        }

        val collection = when (kind) {
            MediaKind.Video -> MediaStore.Video.Media.EXTERNAL_CONTENT_URI
            MediaKind.Audio -> MediaStore.Audio.Media.EXTERNAL_CONTENT_URI
            MediaKind.Image -> MediaStore.Images.Media.EXTERNAL_CONTENT_URI
            MediaKind.Other -> MediaStore.Downloads.EXTERNAL_CONTENT_URI
        }
        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, file.name)
            put(MediaStore.MediaColumns.MIME_TYPE, mimeOf(file))
            put(MediaStore.MediaColumns.RELATIVE_PATH, relative)
            put(MediaStore.MediaColumns.IS_PENDING, 1)
        }
        val resolver = context.contentResolver
        // Avoid duplicate MediaStore entries (e.g. file (1).mkv) if already exported
        val alreadyExists = runCatching {
            val sel = "${MediaStore.MediaColumns.DISPLAY_NAME}=? AND ${MediaStore.MediaColumns.SIZE}=?"
            resolver.query(
                collection,
                arrayOf(MediaStore.MediaColumns._ID),
                sel,
                arrayOf(file.name, file.length().toString()),
                null,
            )?.use { it.moveToFirst() } ?: false
        }.getOrDefault(false)
        if (alreadyExists) return true
        val item = runCatching { resolver.insert(collection, values) }.getOrNull() ?: return false
        return runCatching {
            val out = resolver.openOutputStream(item) ?: error("No output stream")
            out.use { sink -> file.inputStream().use { it.copyTo(sink, 256 * 1024) } }
            resolver.update(item, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
            true
        }.getOrElse {
            runCatching { resolver.delete(item, null, null) }
            false
        }
    }

    fun readTorrentBytes(context: Context, uri: Uri): ByteArray? = runCatching {
        context.contentResolver.openInputStream(uri)?.use { input ->
            val out = java.io.ByteArrayOutputStream()
            val buffer = ByteArray(64 * 1024)
            while (true) {
                val n = input.read(buffer)
                if (n < 0) break
                out.write(buffer, 0, n)
                // A .torrent file is small; refuse to load something huge into memory.
                if (out.size() > 32 * 1024 * 1024) return@use null
            }
            out.toByteArray()
        }
    }.getOrNull()

    fun displayName(context: Context, uri: Uri): String? = runCatching {
        context.contentResolver.query(uri, arrayOf(OpenableColumns.DISPLAY_NAME), null, null, null)?.use {
            if (it.moveToFirst()) it.getString(0) else null
        }
    }.getOrNull()

    private fun contentUri(context: Context, file: File): Uri? = runCatching {
        FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
    }.getOrNull()

    /** Shares one file, or every file of a folder. Returns false when there is nothing to share. */
    fun shareFileOrFolder(context: Context, path: String, chooserTitle: String = "Share"): Boolean {
        val files = ContentFiles.listFiles(File(path)).take(100)
        val uris = ArrayList(files.mapNotNull { contentUri(context, it) })
        if (uris.isEmpty()) return false
        val types = files.map { mimeOf(it) }.distinct()
        val intent = if (uris.size == 1) {
            Intent(Intent.ACTION_SEND).putExtra(Intent.EXTRA_STREAM, uris[0])
        } else {
            Intent(Intent.ACTION_SEND_MULTIPLE).putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris)
        }
        intent.type = types.singleOrNull() ?: "*/*"
        intent.clipData = ClipData.newRawUri("", uris[0]).apply {
            uris.drop(1).forEach { addItem(ClipData.Item(it)) }
        }
        intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        return start(context, Intent.createChooser(intent, chooserTitle))
    }

    fun openWith(context: Context, file: File): Boolean {
        val uri = contentUri(context, file) ?: return false
        val intent = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, mimeOf(file))
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        return start(context, Intent.createChooser(intent, "Open with"))
    }

    fun shareText(context: Context, text: String): Boolean {
        val intent = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
        return start(context, Intent.createChooser(intent, "Share link"))
    }

    private fun start(context: Context, intent: Intent): Boolean = runCatching {
        context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        true
    }.getOrDefault(false)
}
