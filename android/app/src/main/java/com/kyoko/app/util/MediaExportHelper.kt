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
     * Indexes finished downloads already in shared storage so they appear in gallery/file apps
     * without duplicating private-storage downloads (preventing 2x storage usage).
     * Users can explicitly move files out of private storage via Save / Move.
     */
    suspend fun publishCompleted(context: Context, root: File?): Int = withContext(Dispatchers.IO) {
        publishLock.withLock {
            val files = ContentFiles.listFiles(root)
            if (root == null || files.isEmpty()) return@withLock 0
            val toScan = files.filter { isShared(context, it) }.map { it.absolutePath }
            if (toScan.isNotEmpty()) scan(context, toScan)
            0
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

    /** Deletes any MediaStore / shared-storage copies recorded in the export ledger for [root]. */
    fun deleteExported(context: Context, root: File?) {
        if (root == null) return
        val rootPath = root.absolutePath
        val prefix = "$rootPath${File.separator}"
        val ledger = context.getSharedPreferences(LEDGER, Context.MODE_PRIVATE)
        val matched = ledger.all.entries.filter { (key, _) ->
            val src = key.substringBefore('|')
            src == rootPath || src.startsWith(prefix)
        }
        if (matched.isEmpty()) return
        val resolver = context.contentResolver
        val editor = ledger.edit()
        for ((key, value) in matched) {
            val target = value as? String
            if (!target.isNullOrBlank()) {
                runCatching {
                    if (target.startsWith("content://")) {
                        resolver.delete(Uri.parse(target), null, null)
                    } else {
                        File(target).delete()
                    }
                }
            }
            editor.remove(key)
        }
        editor.apply()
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
        context.cacheDir.listFiles()?.forEach { child ->
            if (child.isFile && child.name.endsWith(".tmp") && child.lastModified() < cutoff) {
                runCatching { child.delete() }
            }
        }
        runCatching {
            val ledger = context.getSharedPreferences(LEDGER, Context.MODE_PRIVATE)
            val stale = ledger.all.keys.filter { key ->
                val srcPath = key.substringBefore('|')
                srcPath.isNotEmpty() && !File(srcPath).exists()
            }
            if (stale.isNotEmpty()) {
                ledger.edit().apply { stale.forEach { remove(it) } }.apply()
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
    private fun copyToShared(context: Context, file: File, subDir: String): String? {
        val kind = ContentFiles.kindOf(file.name)
        val relative = when (kind) {
            MediaKind.Video -> "${Environment.DIRECTORY_DOWNLOADS}/Kyoko/Videos$subDir"
            MediaKind.Audio -> "${Environment.DIRECTORY_MUSIC}/Kyoko$subDir"
            MediaKind.Image -> "${Environment.DIRECTORY_PICTURES}/Kyoko$subDir"
            MediaKind.Other -> "${Environment.DIRECTORY_DOWNLOADS}/Kyoko$subDir"
        }
        val usable = Environment.getExternalStorageDirectory().usableSpace
        if (usable < file.length() + SPARE_BYTES) return null

        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            val granted = ContextCompat.checkSelfPermission(context, Manifest.permission.WRITE_EXTERNAL_STORAGE) ==
                PackageManager.PERMISSION_GRANTED
            if (!granted) return null
            return runCatching {
                val dest = File(Environment.getExternalStorageDirectory(), "$relative/${file.name}")
                dest.parentFile?.mkdirs()
                if (!dest.exists() || dest.length() != file.length()) file.copyTo(dest, overwrite = true)
                scan(context, listOf(dest.absolutePath))
                dest.absolutePath
            }.getOrNull()
        }

        val collection = when (kind) {
            MediaKind.Video -> MediaStore.Downloads.EXTERNAL_CONTENT_URI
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
        val existingUri = runCatching {
            val sel = "${MediaStore.MediaColumns.DISPLAY_NAME}=? AND ${MediaStore.MediaColumns.SIZE}=?"
            resolver.query(
                collection,
                arrayOf(MediaStore.MediaColumns._ID),
                sel,
                arrayOf(file.name, file.length().toString()),
                null,
            )?.use { if (it.moveToFirst()) Uri.withAppendedPath(collection, it.getLong(0).toString()).toString() else null }
        }.getOrNull()
        if (existingUri != null) return existingUri
        val item = runCatching { resolver.insert(collection, values) }.getOrNull() ?: return null
        return runCatching {
            val out = resolver.openOutputStream(item) ?: error("No output stream")
            out.use { sink -> file.inputStream().use { it.copyTo(sink, 256 * 1024) } }
            resolver.update(item, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
            item.toString()
        }.getOrElse {
            runCatching { resolver.delete(item, null, null) }
            null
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

    private val BLOCKED_OPEN_EXTS = setOf(
        "apk", "apks", "xapk", "apkm", "dex", "so", "sh", "elf",
        "exe", "bat", "cmd", "com", "msi", "msp", "vbs", "vbe",
        "ps1", "psm1", "scr", "pif", "lnk", "hta", "jar", "js", "jse", "wsf", "wsh",
    )

    fun isBlockedExecutable(file: File): Boolean {
        val name = file.name
        if (name.any { it in '\u202A'..'\u202E' || it in '\u2066'..'\u2069' }) return true
        val ext = file.extension.lowercase()
        return ext in BLOCKED_OPEN_EXTS
    }

    fun openWith(context: Context, file: File): Boolean {
        if (isBlockedExecutable(file)) return false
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
