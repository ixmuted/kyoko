package com.kyoko.app.util

import java.io.File

enum class MediaKind { Video, Audio, Image, Other }

/** Pure file-system rules for "which files belong to this transfer". No Android imports, so it is unit testable. */
object ContentFiles {
    private val videoExt = setOf("mp4", "mkv", "webm", "mov", "avi", "m4v", "3gp", "ts", "m2ts", "flv")
    private val audioExt = setOf("mp3", "flac", "aac", "ogg", "oga", "opus", "wav", "m4a", "mka", "amr")
    private val imageExt = setOf("jpg", "jpeg", "png", "webp", "gif", "heic", "heif", "avif", "bmp")
    val subtitleExt = setOf("srt", "vtt", "ass", "ssa")

    fun kindOf(name: String): MediaKind = when (name.substringAfterLast('.', "").lowercase()) {
        in videoExt -> MediaKind.Video
        in audioExt -> MediaKind.Audio
        in imageExt -> MediaKind.Image
        else -> MediaKind.Other
    }

    /**
     * Resolves the file or folder owned by one transfer.
     *
     * Single-file torrents are written straight into the download root, so the job directory alone
     * is NOT the content: using it would share or delete every other download.
     */
    fun contentRoot(jobDir: String, name: String, downloadRoots: Collection<String>): File? {
        if (jobDir.isBlank()) return null
        val dir = File(jobDir)
        val roots = downloadRoots.filter { it.isNotBlank() }.map { canonical(File(it)) }.toSet()
        val safeName = name.isNotBlank() && name != "." && name != ".." && '/' !in name
        if (safeName) {
            val child = File(dir, name)
            if (child.exists()) return child.takeUnless { canonical(it) in roots }
            if (dir.name == name && dir.isDirectory && canonical(dir) !in roots) return dir
        }
        // No guessing: a wrong answer here could delete files that belong to something else.
        return null
    }

    fun listFiles(root: File?): List<File> = when {
        root == null || !root.exists() -> emptyList()
        root.isFile -> listOf(root)
        else -> root.walkTopDown()
            .filter { it.isFile && !it.name.startsWith(".") }
            .sortedWith(compareBy(String.CASE_INSENSITIVE_ORDER) { it.absolutePath })
            .toList()
    }

    /** Deletes [target] unless it is, or contains, one of the [protectedRoots]. */
    fun safeDelete(target: File?, protectedRoots: Collection<String>): Boolean {
        if (target == null || !target.exists()) return true
        val path = canonical(target)
        val blocked = protectedRoots.filter { it.isNotBlank() }.map { canonical(File(it)) }
            .any { it == path || it.startsWith("$path/") }
        if (blocked || path.count { it == '/' } < 2) return false
        return if (target.isDirectory) target.deleteRecursively() else target.delete()
    }

    private fun canonical(file: File): String =
        runCatching { file.canonicalPath }.getOrDefault(file.absolutePath).trimEnd('/')
}
