package com.kyoko.app.util

import android.Manifest
import android.content.ClipData
import android.content.ClipDescription
import android.content.ClipboardManager
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.os.PersistableBundle
import android.provider.MediaStore
import android.provider.OpenableColumns
import android.util.Log
import android.webkit.MimeTypeMap
import androidx.core.content.ContextCompat
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.sync.Mutex
import kotlinx.coroutines.sync.withLock
import kotlinx.coroutines.withContext
import java.io.File

enum class OpenFileResult {
    Opened,
    BlockedExecutable,
    NoHandler,
}

object MediaExportHelper {
    private const val TAG = "MediaExportHelper"
    private const val LEDGER = "kyoko_exports"
    private const val SPARE_BYTES = 100L * 1024L * 1024L
    private const val MAX_SHARE_FILES = 100
    private val publishLock = Mutex()

    fun copyToClipboard(context: Context, label: String, text: String) {
        val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager ?: return
        cm.setPrimaryClip(ClipData.newPlainText(label, text))
    }

    fun copySensitiveToClipboard(context: Context, label: String, text: String) {
        val cm = context.getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager ?: return
        val clip = ClipData.newPlainText(label, text).apply {
            description.extras = PersistableBundle().apply {
                if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true)
                } else {
                    putBoolean("android.content.extra.IS_SENSITIVE", true)
                }
            }
        }
        cm.setPrimaryClip(clip)
    }

    fun isLikelyTorrentBytes(bytes: ByteArray): Boolean =
        bytes.size >= 2 && bytes.first() == 'd'.code.toByte() && bytes.last() == 'e'.code.toByte()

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

    private fun tempZipDirs(context: Context): List<File> = listOfNotNull(
        File(context.filesDir, "kyoko_state/tmp_zips"),
        File(context.filesDir, "state/tmp_zips"),
        File(context.filesDir, "tmp_zips"),
        File(context.cacheDir, "tmp_zips"),
        context.externalCacheDir?.let { File(it, "tmp_zips") },
    )

    /** Deletes Android-side temporary files, staging files, caches, and UI preferences during panic wipe. */
    fun wipeAllLocalCaches(context: Context) {
        forgetPublished(context)
        runCatching {
            context.getSharedPreferences("kyoko_ui_prefs", Context.MODE_PRIVATE).edit().clear().commit()
        }
        val staging = File(context.filesDir, "upload_staging")
        if (staging.exists()) {
            staging.listFiles()?.forEach { child ->
                runCatching { ContentFiles.safeDelete(child, emptyList()) }
            }
        }
        for (dir in tempZipDirs(context)) {
            if (!dir.exists() || !dir.isDirectory) continue
            dir.listFiles()?.forEach { child ->
                runCatching { ContentFiles.safeDelete(child, emptyList()) }
            }
        }
        context.cacheDir.listFiles()?.forEach { child ->
            if (child.isFile && child.name.endsWith(".tmp")) {
                runCatching { child.delete() }
            }
        }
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
        pruneUploadStaging: Boolean = true,
    ) {
        val cutoff = System.currentTimeMillis() - maxAgeMs
        val protectedCanon = protectedPaths.filter { it.isNotBlank() }.map { canonicalPath(File(it)) }.toSet()
        for (dir in tempZipDirs(context)) {
            if (!dir.exists() || !dir.isDirectory) continue
            dir.listFiles()?.forEach { child ->
                if (child.lastModified() < cutoff) {
                    runCatching { ContentFiles.safeDelete(child, emptyList()) }
                }
            }
        }
        val staging = File(context.filesDir, "upload_staging")
        if (pruneUploadStaging && staging.exists() && staging.isDirectory) {
            staging.listFiles()?.forEach { child ->
                val childCanon = canonicalPath(child)
                val keep = childCanon in protectedCanon ||
                    protectedCanon.any { it.startsWith(childCanon + File.separator) }
                if (!keep && child.lastModified() < cutoff) {
                    runCatching { ContentFiles.safeDelete(child, emptyList()) }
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

    private fun canonicalPath(file: File): String =
        runCatching { file.canonicalPath }.getOrDefault(file.absolutePath).trimEnd('/')

    @Suppress("DEPRECATION")
    private fun isShared(context: Context, file: File): Boolean {
        val path = canonicalPath(file)
        val shared = canonicalPath(Environment.getExternalStorageDirectory())
        val filesBase = canonicalPath(context.filesDir)
        val inAndroidDir = path == "$shared/Android" || path.startsWith("$shared/Android/")
        val inAppDir = path == filesBase || path.startsWith("$filesBase/")
        val underShared = path == shared || path.startsWith("$shared/")
        val underStorage = path.startsWith("/storage/")
        return !inAndroidDir && !inAppDir && (underShared || underStorage)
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

    @Suppress("DEPRECATION")
    private fun allowedShareRoots(context: Context): List<String> = listOfNotNull(
        File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: context.filesDir, "Kyoko"),
        File(context.filesDir, "Kyoko"),
        File(context.filesDir, "upload_staging"),
        File(context.filesDir, "kyoko_state/created_torrents"),
        File(context.filesDir, "kyoko_state/tmp_zips"),
        File(context.filesDir, "state/tmp_zips"),
        File(context.filesDir, "tmp_zips"),
        File(context.cacheDir, "tmp_zips"),
        File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Kyoko"),
        File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_MUSIC), "Kyoko"),
        File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_PICTURES), "Kyoko"),
        File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOCUMENTS), "Kyoko"),
    ).map { canonicalPath(it) }

    private fun isWithinAllowedShareRoots(context: Context, file: File): Boolean {
        val targetCanon = canonicalPath(file)
        return allowedShareRoots(context).any { root ->
            targetCanon.startsWith("$root${File.separator}")
        }
    }

    private fun contentUri(context: Context, file: File): Uri? = runCatching {
        if (!isWithinAllowedShareRoots(context, file)) return@runCatching null
        FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", file)
    }.getOrNull()

    private fun mimeForShare(file: File): String {
        val ext = file.name.trimEnd { it.isWhitespace() || it == '.' }
            .substringAfterLast('.', "")
            .lowercase()
        // Never advertise an executable/installer MIME on ACTION_SEND; share as opaque bytes.
        return if (ext in BLOCKED_OPEN_EXTS) "application/octet-stream" else mimeOf(file)
    }

    /**
     * Blocks deceptive/spoofed filenames (Bidi/RLO overrides) and disguised executables
     * (media/subtitle extensions carrying executable/archive magic bytes) from being shared,
     * while allowing legitimate user-owned files (including .apk/.zip) via read-only ACTION_SEND.
     * Direct execution via ACTION_VIEW remains strictly blocked by [isBlockedExecutable].
     */
    fun isDisguisedOrSpoofedForShare(file: File): Boolean {
        val name = file.name
        if (name.any {
                it in '\u202A'..'\u202E' ||
                    it in '\u2066'..'\u2069' ||
                    it == '\u200E' ||
                    it == '\u200F' ||
                    it == '\u061C'
            }
        ) return true
        val cleaned = name.trimEnd { it.isWhitespace() || it == '.' }
        val ext = cleaned.substringAfterLast('.', "").lowercase()
        val isMediaOrSub = ContentFiles.kindOf("file.$ext") != MediaKind.Other || ext in ContentFiles.subtitleExt
        if (isMediaOrSub && hasDangerousMagic(file, ext)) return true
        return false
    }

    /** Shares one file, or every file of a folder. Returns false when there is nothing to share. */
    fun shareFileOrFolder(context: Context, path: String, chooserTitle: String = "Share"): Boolean {
        val allFiles = ContentFiles.listFiles(File(path))
        val safeFiles = allFiles.filterNot { isDisguisedOrSpoofedForShare(it) }
        if (safeFiles.size > MAX_SHARE_FILES) {
            Log.w(TAG, "Truncating share list from ${safeFiles.size} to $MAX_SHARE_FILES files")
        }
        val files = safeFiles.take(MAX_SHARE_FILES)
        val uris = ArrayList(files.mapNotNull { contentUri(context, it) })
        if (uris.isEmpty()) return false
        val types = files.map { mimeForShare(it) }.distinct()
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
        "html", "htm", "xhtml", "svg", "mht", "iso", "img", "dll",
        "py", "rb", "pl", "php", "reg", "chm", "cpl", "scf", "url",
        "desktop", "dmg", "appimage", "deb", "rpm",
    )

    private fun hasDangerousMagic(file: File, trimmedExt: String): Boolean {
        if (!file.isFile) return false
        val header = runCatching {
            file.inputStream().use { input ->
                val buf = ByteArray(8)
                val n = input.read(buf)
                if (n <= 0) ByteArray(0) else buf.copyOf(n)
            }
        }.getOrDefault(ByteArray(0))
        if (header.size >= 4 &&
            header[0] == 0x7F.toByte() &&
            header[1] == 'E'.code.toByte() &&
            header[2] == 'L'.code.toByte() &&
            header[3] == 'F'.code.toByte()
        ) return true
        if (header.size >= 2 &&
            header[0] == 'M'.code.toByte() &&
            header[1] == 'Z'.code.toByte()
        ) return true
        if (header.size >= 4 &&
            header[0] == 'd'.code.toByte() &&
            header[1] == 'e'.code.toByte() &&
            header[2] == 'x'.code.toByte() &&
            header[3] == '\n'.code.toByte()
        ) return true
        if (header.size >= 2 &&
            header[0] == '#'.code.toByte() &&
            header[1] == '!'.code.toByte()
        ) return true
        val isMediaExt = ContentFiles.kindOf("file.$trimmedExt") != MediaKind.Other ||
            trimmedExt in ContentFiles.subtitleExt
        if (isMediaExt && header.size >= 4 &&
            header[0] == 0x50.toByte() &&
            header[1] == 0x4B.toByte() &&
            (
                (header[2] == 0x03.toByte() && header[3] == 0x04.toByte()) ||
                    (header[2] == 0x05.toByte() && header[3] == 0x06.toByte()) ||
                    (header[2] == 0x07.toByte() && header[3] == 0x08.toByte())
                )
        ) return true
        return false
    }

    fun isBlockedExecutable(file: File): Boolean {
        val name = file.name
        if (name.any {
                it in '\u202A'..'\u202E' ||
                    it in '\u2066'..'\u2069' ||
                    it == '\u200E' ||
                    it == '\u200F' ||
                    it == '\u061C'
            }
        ) return true
        val cleaned = name.trimEnd { it.isWhitespace() || it == '.' }
        val ext = cleaned.substringAfterLast('.', "").lowercase()
        if (ext in BLOCKED_OPEN_EXTS) return true
        return hasDangerousMagic(file, ext)
    }

    fun openWithResult(context: Context, file: File): OpenFileResult {
        if (isBlockedExecutable(file)) return OpenFileResult.BlockedExecutable
        val uri = contentUri(context, file) ?: return OpenFileResult.NoHandler
        val intent = Intent(Intent.ACTION_VIEW)
            .setDataAndType(uri, mimeOf(file))
            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        return if (start(context, Intent.createChooser(intent, "Open with"))) {
            OpenFileResult.Opened
        } else {
            OpenFileResult.NoHandler
        }
    }

    fun openWith(context: Context, file: File): Boolean =
        openWithResult(context, file) == OpenFileResult.Opened

    fun shareText(context: Context, text: String): Boolean {
        val intent = Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text)
        return start(context, Intent.createChooser(intent, "Share link"))
    }

    private fun start(context: Context, intent: Intent): Boolean = runCatching {
        context.startActivity(intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        true
    }.getOrDefault(false)
}
