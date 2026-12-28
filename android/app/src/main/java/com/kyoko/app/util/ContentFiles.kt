package com.kyoko.app.util

import java.io.File
import java.nio.file.Files

enum class MediaKind { Video, Audio, Image, Other }

/** Pure file-system rules for "which files belong to this transfer". No Android imports, so it is unit testable. */
object ContentFiles {
    private const val MAX_WALK_DEPTH = 32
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

    /** True when [name] has a playable video, audio, or image extension. */
    fun isPlayable(name: String): Boolean = kindOf(name) != MediaKind.Other

    /** True when [root] contains at least one playable media file (video, audio, or image). */
    fun hasPlayableMedia(root: File?): Boolean = listFiles(root).any { isPlayable(it.name) }

    /**
     * Resolves the file or folder owned by one transfer.
     *
     * Single-file torrents are written straight into the download root, so the job directory alone
     * is NOT the content: using it would share or delete every other download.
     */
    fun contentRoot(jobDir: String, name: String, downloadRoots: Collection<String>): File? {
        if (jobDir.isBlank() || '\u0000' in jobDir || '\\' in jobDir) return null
        val dir = File(jobDir)
        val dirCanon = canonical(dir)
        val roots = downloadRoots.filter { it.isNotBlank() }.map { canonical(File(it)) }.toSet()
        val safeName = name.isNotBlank() &&
            name != "." &&
            name != ".." &&
            '/' !in name &&
            '\\' !in name &&
            '\u0000' !in name
        if (safeName) {
            val child = File(dir, name)
            val childCanon = canonical(child)
            if (childCanon.startsWith(dirCanon + File.separator) && child.exists()) {
                return child.takeUnless { childCanon in roots || isSymlink(it) }
            }
            if (dir.name == name && (dir.isDirectory || dir.isFile) && !isSymlink(dir) && dirCanon !in roots) return dir
        }
        // No guessing: a wrong answer here could delete files that belong to something else.
        return null
    }

    fun listFiles(root: File?): List<File> {
        if (root == null || isSymlink(root) || !root.exists()) return emptyList()
        if (root.isFile) return listOf(root)
        if (!root.isDirectory) return emptyList()
        val results = mutableListOf<File>()
        val visited = mutableSetOf<String>()
        val stack = ArrayDeque<Pair<File, Int>>()
        stack.addLast(root to 0)
        while (stack.isNotEmpty()) {
            val (dir, depth) = stack.removeLast()
            if (depth > MAX_WALK_DEPTH) continue
            val canonDir = canonical(dir)
            if (!visited.add(canonDir)) continue
            val children = dir.listFiles() ?: continue
            for (child in children) {
                if (isSymlink(child)) continue
                if (child.isDirectory) {
                    if (depth < MAX_WALK_DEPTH) {
                        stack.addLast(child to (depth + 1))
                    }
                } else if (child.isFile && !child.name.startsWith(".")) {
                    results.add(child)
                }
            }
        }
        results.sortWith(compareBy(String.CASE_INSENSITIVE_ORDER) { it.absolutePath })
        return results
    }

    /** True only when [root] contains at least one real non-hidden file (not an empty directory). */
    fun hasAnyFile(root: File?): Boolean = listFiles(root).isNotEmpty()

    /**
     * Walks up from [deletedFile]'s parent and deletes any strictly empty directories.
     * Stops before any directory in [protectedRoots], EXCEPT that an empty default
     * `Download/Kyoko` (or `Downloads/Kyoko`) folder itself is also removed once 100% empty
     * (never if any other file or subfolder remains, and never removing `Download` itself).
     */
    fun pruneEmptyParentDir(deletedFile: File, protectedRoots: Collection<String>) {
        val stopSet = protectedRoots.filter { it.isNotBlank() }.map { canonical(File(it)) }.toSet()
        var parent = deletedFile.parentFile
        var depth = 0
        while (parent != null && depth < 10) {
            depth++
            if (isSymlink(parent) || !parent.exists() || !parent.isDirectory) break
            val canon = canonical(parent)
            if (canon.count { it == '/' } < 2) break
            val isProtected = canon in stopSet || stopSet.any { it.startsWith("$canon/") }
            if (isProtected) {
                if (isEmptyPrunableKyokoDownloadDir(parent)) {
                    val remaining = parent.listFiles()
                    if (remaining != null && remaining.isEmpty()) {
                        runCatching { parent.delete() }
                    }
                }
                break
            }
            val remaining = parent.listFiles()
            if (remaining != null && remaining.isEmpty()) {
                val nextParent = parent.parentFile
                if (!runCatching { parent.delete() }.getOrDefault(false)) break
                parent = nextParent
            } else {
                break
            }
        }
    }

    /** True only for a Kyoko-owned `.../Download/Kyoko` or `.../Downloads/Kyoko` folder. */
    private fun isEmptyPrunableKyokoDownloadDir(dir: File): Boolean {
        val name = dir.name
        val parentName = dir.parentFile?.name ?: return false
        return name.equals("Kyoko", ignoreCase = true) &&
            (parentName.equals("Download", ignoreCase = true) || parentName.equals("Downloads", ignoreCase = true))
    }

    /**
     * Deletes [target] unless it is, or contains, one of the [protectedRoots],
     * or is inside any of [forbiddenParents]. Never recurses through symlinks.
     * After a successful delete, prunes any strictly empty parent folders (including
     * an empty `Download/Kyoko` folder if no other files remain).
     */
    fun safeDelete(
        target: File?,
        protectedRoots: Collection<String>,
        forbiddenParents: Collection<String> = emptyList(),
    ): Boolean {
        if (target == null) return true
        val targetIsLink = isSymlink(target)
        if (!targetIsLink && !target.exists()) return true
        val path = if (targetIsLink) {
            val parentCanon = target.parentFile?.let { canonical(it) } ?: ""
            "$parentCanon${File.separator}${target.name}"
        } else {
            canonical(target)
        }
        val blockedProtected = protectedRoots.filter { it.isNotBlank() }.map { canonical(File(it)) }
            .any { it == path || it.startsWith("$path/") }
        val blockedParent = forbiddenParents.filter { it.isNotBlank() }.map { canonical(File(it)) }
            .any { it == path || path.startsWith("$it/") || it.startsWith("$path/") }
        if (blockedProtected || blockedParent || path.count { it == '/' } < 2) return false
        val deleted = if (targetIsLink) {
            runCatching { target.delete() }.getOrDefault(false)
        } else {
            deleteNoFollow(target)
        }
        if (deleted) {
            pruneEmptyParentDir(target, protectedRoots)
        }
        return deleted
    }

    private fun deleteNoFollow(file: File): Boolean {
        if (isSymlink(file)) return runCatching { file.delete() }.getOrDefault(false)
        if (file.isDirectory) {
            var ok = true
            val children = file.listFiles().orEmpty()
            for (child in children) {
                if (!deleteNoFollow(child)) ok = false
            }
            if (!runCatching { file.delete() }.getOrDefault(false)) ok = false
            return ok
        }
        return runCatching { file.delete() }.getOrDefault(false)
    }

    private fun isSymlink(file: File): Boolean =
        runCatching { Files.isSymbolicLink(file.toPath()) }.getOrDefault(false)

    private fun canonical(file: File): String =
        runCatching { file.canonicalPath }.getOrDefault(file.absolutePath).trimEnd('/')
}
