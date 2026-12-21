package com.kyoko.app.util

import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.MediaStore
import android.webkit.MimeTypeMap
import androidx.core.content.FileProvider
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.withContext
import java.io.File

object MediaExportHelper {
    private val imageExt = setOf("jpg", "jpeg", "png", "webp", "gif", "heic", "heif", "avif")
    private val videoExt = setOf("mp4", "mkv", "webm", "mov", "avi", "m4v", "3gp")
    private val audioExt = setOf("mp3", "flac", "aac", "ogg", "opus", "wav", "m4a", "wav")

    suspend fun indexOutputToMediaStore(context: Context, outputPath: String): Int = withContext(Dispatchers.IO) {
        val root = File(outputPath)
        if (!root.exists()) return@withContext 0
        val files = if (root.isDirectory) {
            root.walkTopDown().filter { it.isFile && !it.name.startsWith(".") }.toList()
        } else {
            listOf(root)
        }
        var count = 0
        val pathsToScan = mutableListOf<String>()
        for (file in files) {
            val ext = file.extension.lowercase()
            if (ext in imageExt || ext in videoExt || ext in audioExt) {
                if (file.absolutePath.startsWith(Environment.getExternalStorageDirectory().absolutePath)) {
                    pathsToScan.add(file.absolutePath)
                    count++
                } else {
                    if (exportSingleMediaToGallery(context, file)) count++
                }
            }
        }
        if (pathsToScan.isNotEmpty()) {
            runCatching {
                MediaScannerConnection.scanFile(context, pathsToScan.toTypedArray(), null, null)
            }
        }
        count
    }

    private fun exportSingleMediaToGallery(context: Context, file: File): Boolean {
        val ext = file.extension.lowercase()
        val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "application/octet-stream"
        val (collection, relativeDir) = when (ext) {
            in imageExt -> MediaStore.Images.Media.EXTERNAL_CONTENT_URI to "${Environment.DIRECTORY_PICTURES}/Kyoko"
            in videoExt -> MediaStore.Video.Media.EXTERNAL_CONTENT_URI to "${Environment.DIRECTORY_MOVIES}/Kyoko"
            in audioExt -> MediaStore.Audio.Media.EXTERNAL_CONTENT_URI to "${Environment.DIRECTORY_MUSIC}/Kyoko"
            else -> return false
        }
        val values = ContentValues().apply {
            put(MediaStore.MediaColumns.DISPLAY_NAME, file.name)
            put(MediaStore.MediaColumns.MIME_TYPE, mime)
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                put(MediaStore.MediaColumns.RELATIVE_PATH, relativeDir)
                put(MediaStore.MediaColumns.IS_PENDING, 1)
            }
        }
        val resolver = context.contentResolver
        val itemUri = runCatching { resolver.insert(collection, values) }.getOrNull() ?: return false
        return runCatching {
            resolver.openOutputStream(itemUri)?.use { out ->
                file.inputStream().use { input -> input.copyTo(out) }
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                values.clear()
                values.put(MediaStore.MediaColumns.IS_PENDING, 0)
                resolver.update(itemUri, values, null, null)
            }
            true
        }.getOrElse {
            runCatching { resolver.delete(itemUri, null, null) }
            false
        }
    }

    fun readTorrentBytes(context: Context, uri: Uri): ByteArray? = runCatching {
        context.contentResolver.openInputStream(uri)?.use { it.readBytes() }
    }.getOrNull()

    fun shareFileOrFolder(context: Context, path: String, chooserTitle: String = "Open / Share") {
        val target = File(path)
        if (!target.exists()) return
        val fileToShare = if (target.isDirectory) {
            target.walkTopDown().firstOrNull { it.isFile } ?: return
        } else {
            target
        }
        val ext = fileToShare.extension.lowercase()
        val mime = MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "*/*"
        val contentUri = runCatching {
            FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", fileToShare)
        }.getOrNull() ?: return
        val shareIntent = Intent(Intent.ACTION_SEND).apply {
            type = mime
            putExtra(Intent.EXTRA_STREAM, contentUri)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        context.startActivity(
            Intent.createChooser(shareIntent, chooserTitle).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            },
        )
    }
}
