package com.kyoko.app.util

import android.Manifest
import android.content.ContentValues
import android.content.Context
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.provider.DocumentsContract
import android.provider.MediaStore
import android.system.Os
import androidx.core.content.ContextCompat
import androidx.documentfile.provider.DocumentFile
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import java.io.File
import java.io.InputStream
import java.io.OutputStream

/** Copies downloads to a place the user picked in the system file picker (Storage Access Framework) or MediaStore Downloads. */
object FileTransfer {

    /**
     * Saves or moves [root] (file or folder) directly into the device's public Downloads folder
     * using MediaStore.Downloads on Android 10+ (zero permissions, no protected-folder SAF block),
     * or direct file write on Android 9 and below.
     *
     * When [move] is true, each file is verified by exact byte length and deleted immediately before
     * moving on to the next file, then empty parent folders are pruned.
     * Returns true if all originals were deleted (always true when [move] is false).
     */
    @Suppress("DEPRECATION")
    suspend fun saveToDownloads(
        context: Context,
        root: File,
        move: Boolean,
        protectedRoots: List<String>,
        onProgress: (Float) -> Unit,
    ): Boolean {
        val files = ContentFiles.listFiles(root)
        check(files.isNotEmpty()) { "There are no files to save." }
        val downloadsDir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS)
        val downloadsCanon = runCatching { downloadsDir.canonicalPath }.getOrDefault(downloadsDir.absolutePath).trimEnd('/')

        // Guard against moving/copying a file straight onto itself in the root Downloads folder.
        for (file in files) {
            val subRel = if (root.isDirectory) {
                val relParent = file.parentFile?.absolutePath.orEmpty().removePrefix(root.absolutePath).trimStart('/')
                if (relParent.isEmpty()) root.name else "${root.name}/$relParent"
            } else {
                ""
            }
            val expectedDest = if (subRel.isEmpty()) File(downloadsDir, file.name) else File(File(downloadsDir, subRel), file.name)
            val srcCanon = runCatching { file.canonicalPath }.getOrDefault(file.absolutePath)
            val dstCanon = runCatching { expectedDest.canonicalPath }.getOrDefault(expectedDest.absolutePath)
            if (srcCanon == dstCanon) {
                error("Those files are already in Downloads.")
            }
        }

        val total = files.sumOf { it.length() }.coerceAtLeast(1L)
        var done = 0L
        var allDeleted = true

        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.Q) {
            val granted = ContextCompat.checkSelfPermission(
                context,
                Manifest.permission.WRITE_EXTERNAL_STORAGE,
            ) == PackageManager.PERMISSION_GRANTED
            check(granted) { "Storage permission is required to save to Downloads on Android 9 or older." }
            for (file in files) {
                val subRel = if (root.isDirectory) {
                    val relParent = file.parentFile?.absolutePath.orEmpty().removePrefix(root.absolutePath).trimStart('/')
                    if (relParent.isEmpty()) root.name else "${root.name}/$relParent"
                } else {
                    ""
                }
                val destDir = if (subRel.isEmpty()) downloadsDir else File(downloadsDir, subRel)
                destDir.mkdirs()
                val dest = File(destDir, file.name)
                val expected = file.length()
                val copied = dest.outputStream().use { sink ->
                    file.inputStream().use { input ->
                        pump(input, sink, expected) { p ->
                            onProgress(((done + p * expected) / total).coerceIn(0f, 1f))
                        }
                    }
                }
                check(copied == expected) { "Copy of ${file.name} is incomplete." }
                MediaExportHelper.scan(context, listOf(dest.absolutePath))
                done += copied
                if (move) {
                    val deleted = ContentFiles.safeDelete(file, protectedRoots)
                    if (deleted) {
                        MediaExportHelper.scan(context, listOf(file.absolutePath))
                        ContentFiles.pruneEmptyParentDir(file, protectedRoots)
                    } else {
                        allDeleted = false
                    }
                }
            }
            if (move && root.exists() && root.isDirectory) {
                val cleaned = ContentFiles.safeDelete(root, protectedRoots)
                if (cleaned) MediaExportHelper.scan(context, listOf(root.absolutePath))
            }
            return allDeleted
        }

        val resolver = context.contentResolver
        for (file in files) {
            val subRel = if (root.isDirectory) {
                val relParent = file.parentFile?.absolutePath.orEmpty().removePrefix(root.absolutePath).trimStart('/')
                if (relParent.isEmpty()) root.name else "${root.name}/$relParent"
            } else {
                ""
            }
            val relPath = if (subRel.isEmpty()) {
                Environment.DIRECTORY_DOWNLOADS
            } else {
                "${Environment.DIRECTORY_DOWNLOADS}/$subRel"
            }
            val values = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, file.name)
                put(MediaStore.MediaColumns.MIME_TYPE, MediaExportHelper.mimeOf(file))
                put(MediaStore.MediaColumns.RELATIVE_PATH, relPath)
                put(MediaStore.MediaColumns.IS_PENDING, 1)
            }
            val itemUri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values)
                ?: error("Could not create ${file.name} in Downloads.")
            try {
                val out = resolver.openOutputStream(itemUri) ?: error("Cannot write ${file.name} to Downloads.")
                val expected = file.length()
                val copied = out.use { sink ->
                    file.inputStream().use { input ->
                        pump(input, sink, expected) { p ->
                            onProgress(((done + p * expected) / total).coerceIn(0f, 1f))
                        }
                    }
                }
                check(copied == expected) { "Copy of ${file.name} is incomplete." }
                resolver.update(
                    itemUri,
                    ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) },
                    null,
                    null,
                )
                done += copied
            } catch (t: Throwable) {
                runCatching { resolver.delete(itemUri, null, null) }
                throw t
            }
            if (move) {
                val deleted = ContentFiles.safeDelete(file, protectedRoots)
                if (deleted) {
                    MediaExportHelper.scan(context, listOf(file.absolutePath))
                    ContentFiles.pruneEmptyParentDir(file, protectedRoots)
                } else {
                    allDeleted = false
                }
            }
        }
        if (move && root.exists() && root.isDirectory) {
            val cleaned = ContentFiles.safeDelete(root, protectedRoots)
            if (cleaned) MediaExportHelper.scan(context, listOf(root.absolutePath))
        }
        val _unused = downloadsCanon
        return allDeleted
    }

    /** Call on Dispatchers.IO. Throws on failure; the source is never modified. */
    suspend fun copyToDocument(
        context: Context,
        source: File,
        target: Uri,
        requireVerifiedIdentity: Boolean = false,
        onProgress: (Float) -> Unit,
    ) {
        val same = checkSameFile(context, source, target)
        if (same == true) error("That is the original file. Pick another folder.")
        if (requireVerifiedIdentity && same == null) {
            error("Cannot verify destination is separate from the original file. Pick another folder.")
        }
        val preExistingSize = existingSize(context, target)
        // Guard against Android's ACTION_CREATE_DOCUMENT silently creating "name (1).ext" inside the exact same folder.
        if (requireVerifiedIdentity && preExistingSize == 0L && isSameParentFolder(context, source, target)) {
            runCatching { DocumentsContract.deleteDocument(context.contentResolver, target) }
            error("This file is already in that folder. Pick another folder.")
        }
        try {
            val out = runCatching { context.contentResolver.openOutputStream(target, "wt") }.getOrNull()
                ?: context.contentResolver.openOutputStream(target)
                ?: error("Cannot write to that location.")
            val copied = out.use { sink -> source.inputStream().use { pump(it, sink, source.length(), onProgress) } }
            check(copied == source.length()) { "The copy is incomplete." }
        } catch (t: Throwable) {
            if (preExistingSize == 0L) {
                runCatching { DocumentsContract.deleteDocument(context.contentResolver, target) }
            }
            throw t
        }
    }

    /**
     * Moves [root] (file or folder) into the picked folder with minimal peak storage overhead:
     * each file is streamed, flushed, verified by exact byte length, and its original is deleted
     * immediately before starting the next file. Call on Dispatchers.IO after releasing torrent handles.
     */
    suspend fun moveToTree(
        context: Context,
        root: File,
        tree: Uri,
        protectedRoots: List<String>,
        onProgress: (Float) -> Unit,
    ): Boolean {
        val files = ContentFiles.listFiles(root)
        check(files.isNotEmpty()) { "There are no files to move." }
        val destination = DocumentFile.fromTreeUri(context, tree) ?: error("Cannot open that folder.")
        check(destination.isDirectory && destination.canWrite()) { "Cannot write to that folder." }
        val total = files.sumOf { it.length() }.coerceAtLeast(1L)
        var done = 0L
        var allDeleted = true
        val folders = HashMap<String, DocumentFile>()

        fun folderFor(relative: String): DocumentFile {
            if (relative.isEmpty()) return destination
            return folders.getOrPut(relative) {
                val parent = folderFor(relative.substringBeforeLast('/', ""))
                val name = relative.substringAfterLast('/')
                parent.findFile(name)?.takeIf { it.isDirectory }
                    ?: parent.createDirectory(name)
                    ?: error("Cannot create folder $name.")
            }
        }

        for (file in files) {
            val relative = if (root.isDirectory) {
                "${root.name}${file.parentFile?.absolutePath.orEmpty().removePrefix(root.absolutePath)}"
            } else {
                ""
            }
            val (doc, createdNew) = resolveTarget(context, folderFor(relative), file, requireVerifiedIdentity = true)
            try {
                val out = openTruncatedOutput(context, doc) ?: error("Cannot write ${file.name}.")
                val expected = file.length()
                val copied = out.use { sink ->
                    file.inputStream().use { input ->
                        pump(input, sink, expected) { p ->
                            onProgress(((done + p * expected) / total).coerceIn(0f, 1f))
                        }
                    }
                }
                check(copied == expected) { "Copy of ${file.name} is incomplete." }
                done += copied
            } catch (t: Throwable) {
                if (createdNew) runCatching { doc.delete() }
                throw t
            }
            val deleted = ContentFiles.safeDelete(file, protectedRoots)
            if (deleted) {
                MediaExportHelper.scan(context, listOf(file.absolutePath))
            } else {
                allDeleted = false
            }
        }
        if (root.exists()) {
            val cleaned = ContentFiles.safeDelete(root, protectedRoots)
            if (cleaned) MediaExportHelper.scan(context, listOf(root.absolutePath))
        }
        return allDeleted
    }

    /** Recreates [root] (file or folder) inside the picked folder. Call on Dispatchers.IO. */
    suspend fun copyToTree(context: Context, root: File, tree: Uri, onProgress: (Float) -> Unit) {
        val files = ContentFiles.listFiles(root)
        check(files.isNotEmpty()) { "There are no files to copy." }
        val destination = DocumentFile.fromTreeUri(context, tree) ?: error("Cannot open that folder.")
        val total = files.sumOf { it.length() }.coerceAtLeast(1L)
        var done = 0L
        val folders = HashMap<String, DocumentFile>()
        val created = mutableListOf<DocumentFile>()

        fun folderFor(relative: String): DocumentFile {
            if (relative.isEmpty()) return destination
            return folders.getOrPut(relative) {
                val parent = folderFor(relative.substringBeforeLast('/', ""))
                val name = relative.substringAfterLast('/')
                parent.findFile(name)?.takeIf { it.isDirectory }
                    ?: parent.createDirectory(name)
                    ?: error("Cannot create folder $name.")
            }
        }

        try {
            for (file in files) {
                val relative = if (root.isDirectory) {
                    "${root.name}${file.parentFile?.absolutePath.orEmpty().removePrefix(root.absolutePath)}"
                } else {
                    ""
                }
                val (doc, createdNew) = resolveTarget(context, folderFor(relative), file, requireVerifiedIdentity = false)
                if (createdNew) created.add(doc)
                val out = openTruncatedOutput(context, doc) ?: error("Cannot write ${file.name}.")
                val copied = out.use { sink ->
                    file.inputStream().use { input ->
                        pump(input, sink, file.length()) { p ->
                            onProgress(((done + p * file.length()) / total).coerceIn(0f, 1f))
                        }
                    }
                }
                check(copied == file.length()) { "Copy of ${file.name} is incomplete." }
                done += copied
            }
        } catch (t: Throwable) {
            created.forEach { runCatching { it.delete() } }
            throw t
        }
    }

    private suspend fun pump(input: InputStream, out: OutputStream, size: Long, onProgress: (Float) -> Unit): Long {
        val buffer = ByteArray(256 * 1024)
        var total = 0L
        var lastReport = 0L
        while (true) {
            currentCoroutineContext().ensureActive()
            val n = input.read(buffer)
            if (n < 0) break
            out.write(buffer, 0, n)
            total += n
            val now = System.currentTimeMillis()
            if (now - lastReport > 80L && size > 0L) {
                lastReport = now
                onProgress((total.toFloat() / size).coerceIn(0f, 1f))
            }
        }
        out.flush()
        return total
    }

    /**
     * Finds an existing file with [source.name] in [parent] to overwrite in place (avoiding
     * `name (1).ext` duplicates) and blocks writing onto the exact same inode.
     */
    private fun resolveTarget(
        context: Context,
        parent: DocumentFile,
        source: File,
        requireVerifiedIdentity: Boolean,
    ): Pair<DocumentFile, Boolean> {
        val existing = parent.findFile(source.name)
        if (existing != null) {
            val same = checkSameFile(context, source, existing.uri)
            if (same == true) {
                error("Those files are already in that folder. Pick another folder.")
            }
            if (requireVerifiedIdentity && same == null) {
                error("Cannot verify destination ${source.name} is separate from the original. Pick another folder.")
            }
            if (existing.isFile) {
                return existing to false
            }
        }
        val fresh = parent.createFile(MediaExportHelper.mimeOf(source), source.name)
            ?: error("Cannot create ${source.name}.")
        return fresh to true
    }

    private fun openTruncatedOutput(context: Context, doc: DocumentFile): OutputStream? =
        runCatching { context.contentResolver.openOutputStream(doc.uri, "wt") }.getOrNull()
            ?: context.contentResolver.openOutputStream(doc.uri)

    private fun existingSize(context: Context, target: Uri): Long? = runCatching {
        context.contentResolver.openFileDescriptor(target, "r")?.use {
            Os.fstat(it.fileDescriptor).st_size
        } ?: DocumentFile.fromSingleUri(context, target)?.length()
    }.getOrNull()

    /** Writing onto the source would truncate it, so compare the underlying inodes first. Null if unverifiable. */
    private fun checkSameFile(context: Context, source: File, target: Uri): Boolean? = runCatching {
        context.contentResolver.openFileDescriptor(target, "r")?.use {
            val a = Os.fstat(it.fileDescriptor)
            val b = Os.stat(source.absolutePath)
            a.st_ino == b.st_ino && a.st_dev == b.st_dev
        }
    }.getOrNull()

    /** True if [target]'s document ID resolves to the exact same parent directory as [source]. */
    @Suppress("DEPRECATION")
    private fun isSameParentFolder(context: Context, source: File, target: Uri): Boolean = runCatching {
        val docId = DocumentsContract.getDocumentId(target) ?: return@runCatching false
        val parts = docId.split(":", limit = 2)
        if (parts.size != 2 || !parts[0].equals("primary", ignoreCase = true)) return@runCatching false
        val rel = parts[1].trimStart('/')
        if (rel.isEmpty()) return@runCatching false
        val resolved = File(Environment.getExternalStorageDirectory(), rel)
        val targetParent = runCatching { resolved.parentFile?.canonicalPath }.getOrNull()?.trimEnd('/') ?: return@runCatching false
        val sourceParent = runCatching { source.parentFile?.canonicalPath }.getOrNull()?.trimEnd('/') ?: return@runCatching false
        targetParent == sourceParent
    }.getOrDefault(false)
}
