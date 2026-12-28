package com.kyoko.app

import com.kyoko.app.util.ChartMath
import com.kyoko.app.util.ContentFiles
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

class ContentFilesTest {
    @get:Rule
    val temp = TemporaryFolder()

    private fun root() = temp.newFolder("Kyoko")

    @Test
    fun singleFileTorrentOwnsOnlyItsFile() {
        val root = root()
        val movie = File(root, "movie.mp4").apply { writeText("a") }
        File(root, "other.mp4").writeText("b")
        assertEquals(movie, ContentFiles.contentRoot(root.path, "movie.mp4", listOf(root.path)))
    }

    @Test
    fun missingFileNeverFallsBackToTheDownloadRoot() {
        val root = root()
        File(root, "other.mp4").writeText("b")
        assertNull(ContentFiles.contentRoot(root.path, "gone.mp4", listOf(root.path)))
    }

    @Test
    fun multiFileTorrentOwnsItsFolder() {
        val root = root()
        val album = File(root, "Album").apply { mkdirs() }
        File(album, "1.flac").writeText("a")
        assertEquals(album, ContentFiles.contentRoot(album.path, "Album", listOf(root.path)))
    }

    @Test
    fun renamedTorrentDoesNotClaimTheParentFolder() {
        val root = root()
        val documents = File(root, "Documents").apply { mkdirs() }
        assertNull(ContentFiles.contentRoot(documents.path, "My bundle", listOf(root.path)))
    }

    @Test
    fun traversalNamesAreRejected() {
        val root = root()
        assertNull(ContentFiles.contentRoot(root.path, "..", listOf(root.path)))
    }

    @Test
    fun safeDeleteRefusesProtectedRootsAndTheirParents() {
        val root = root()
        assertFalse(ContentFiles.safeDelete(root, listOf(root.path)))
        assertFalse(ContentFiles.safeDelete(temp.root, listOf(root.path)))
        assertTrue(root.exists())
        val file = File(root, "x.bin").apply { writeText("x") }
        assertTrue(ContentFiles.safeDelete(file, listOf(root.path)))
        assertFalse(file.exists())
    }

    @Test
    fun monotoneCurveNeverOvershootsFlatSections() {
        val slopes = ChartMath.monotoneSlopes(floatArrayOf(0f, 0f, 10f, 10f))
        assertEquals(0f, slopes[1], 0.0001f)
        assertEquals(0f, slopes[2], 0.0001f)
    }

    @Test
    fun hasPlayableMediaDetectsMediaAndExcludesNonPlayableFiles() {
        val root = root()
        val apk = File(root, "Kyoko.apk").apply { writeText("apk") }
        val clip = File(root, "clip.mp4").apply { writeText("mp4") }
        val mixedDir = File(root, "Bundle").apply { mkdirs() }
        File(mixedDir, "readme.txt").writeText("hi")
        assertFalse(ContentFiles.isPlayable("Kyoko.apk"))
        assertFalse(ContentFiles.isPlayable("archive.zip"))
        assertTrue(ContentFiles.isPlayable("clip.mp4"))
        assertTrue(ContentFiles.isPlayable("track.flac"))
        assertTrue(ContentFiles.isPlayable("cover.png"))
        assertFalse(ContentFiles.hasPlayableMedia(apk))
        assertTrue(ContentFiles.hasPlayableMedia(clip))
        assertFalse(ContentFiles.hasPlayableMedia(mixedDir))
        File(mixedDir, "song.mp3").writeText("mp3")
        assertTrue(ContentFiles.hasPlayableMedia(mixedDir))
    }

    @Test
    fun singleFileJobDirResolvesItself() {
        val root = root()
        val staging = File(temp.root, "upload_staging/abc123").apply { mkdirs() }
        val photo = File(staging, "v25tcmx7hi7i1.png").apply { writeText("img") }
        assertEquals(photo, ContentFiles.contentRoot(photo.path, photo.name, listOf(root.path, File(temp.root, "upload_staging").path)))
        assertNull(ContentFiles.contentRoot(photo.path, "other.png", listOf(root.path)))
    }
}
