package com.kyoko.app.util

import android.content.Context
import android.net.Uri
import android.provider.DocumentsContract
import android.system.Os
import androidx.documentfile.provider.DocumentFile
import kotlinx.coroutines.currentCoroutineContext
import kotlinx.coroutines.ensureActive
import java.io.File
import java.io.InputStream
import java.io.OutputStream

/** Copies downloads to a place the user picked in the system file picker (Storage Access Framework). */
object FileTransfer {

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
}
