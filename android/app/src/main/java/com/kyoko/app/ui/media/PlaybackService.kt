package com.kyoko.app.ui.media

import android.app.PendingIntent
import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Bundle
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.MediaMetadata
import androidx.media3.common.MimeTypes
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.session.MediaSession
import androidx.media3.session.MediaSessionService
import com.kyoko.app.util.ContentFiles
import java.io.File

private const val EXTRA_REMEMBER_POSITION = "remember_position"

/** Playlist entries for [files], with side-car subtitles that share a video's name. */
internal fun mediaItemsFor(files: List<File>, rememberPosition: Boolean): List<MediaItem> {
    val folders = HashMap<File, List<File>>()
    return files.map { file ->
        val siblings = file.parentFile?.let { dir ->
            folders.getOrPut(dir) {
                dir.listFiles().orEmpty().filter { it.extension.lowercase() in ContentFiles.subtitleExt }
            }
        }.orEmpty()
        val subtitles = siblings.filter { it.name.startsWith(file.nameWithoutExtension) }.map { sub ->
            val mime = when (sub.extension.lowercase()) {
                "vtt" -> MimeTypes.TEXT_VTT
                "ass", "ssa" -> MimeTypes.TEXT_SSA
                else -> MimeTypes.APPLICATION_SUBRIP
            }
            val label = sub.nameWithoutExtension.removePrefix(file.nameWithoutExtension).trim('.', ' ', '_', '-')
            MediaItem.SubtitleConfiguration.Builder(Uri.fromFile(sub))
                .setMimeType(mime)
                .setLabel(label.ifBlank { "External" })
                .build()
        }
        MediaItem.Builder()
            .setMediaId(file.absolutePath)
            .setUri(Uri.fromFile(file))
            .setSubtitleConfigurations(subtitles)
            .setMediaMetadata(
                MediaMetadata.Builder()
                    .setTitle(file.nameWithoutExtension)
                    .setExtras(Bundle().apply { putBoolean(EXTRA_REMEMBER_POSITION, rememberPosition) })
                    .build(),
            )
            .build()
    }
}

/** Owns the player, so audio keeps going with notification controls after the screen is closed. */
@androidx.annotation.OptIn(androidx.media3.common.util.UnstableApi::class)
class PlaybackService : MediaSessionService() {
    private var session: MediaSession? = null

    private val prefs by lazy { getSharedPreferences(MediaActivity.PLAYBACK_PREFS, Context.MODE_PRIVATE) }

    override fun onCreate() {
        super.onCreate()
        val player = ExoPlayer.Builder(this)
            .setSeekBackIncrementMs(10_000L)
            .setSeekForwardIncrementMs(10_000L)
            .setHandleAudioBecomingNoisy(true)
            .setWakeMode(C.WAKE_MODE_LOCAL)
            .build()
        player.setAudioAttributes(
            AudioAttributes.Builder()
                .setUsage(C.USAGE_MEDIA)
                .setContentType(C.AUDIO_CONTENT_TYPE_MOVIE)
                .build(),
            true,
        )
        player.addListener(object : Player.Listener {
            override fun onPlayWhenReadyChanged(playWhenReady: Boolean, reason: Int) {
                if (!playWhenReady) save(player.currentMediaItem, player.currentPosition, player.duration)
            }

            override fun onPositionDiscontinuity(
                oldPosition: Player.PositionInfo,
                newPosition: Player.PositionInfo,
                reason: Int,
            ) {
                if (oldPosition.mediaItemIndex == newPosition.mediaItemIndex) return
                val finished = reason == Player.DISCONTINUITY_REASON_AUTO_TRANSITION
                save(oldPosition.mediaItem, if (finished) 0L else oldPosition.positionMs, C.TIME_UNSET)
            }

            override fun onPlaybackStateChanged(playbackState: Int) {
                if (playbackState == Player.STATE_ENDED) save(player.currentMediaItem, 0L, C.TIME_UNSET)
            }
        })
        val open = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MediaActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_SINGLE_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )
        session = MediaSession.Builder(this, player).setSessionActivity(open).build()
        running = this
    }

    override fun onGetSession(controllerInfo: MediaSession.ControllerInfo): MediaSession? = session

    override fun onDestroy() {
        session?.let {
            val player = it.player
            save(player.currentMediaItem, player.currentPosition, player.duration)
            player.release()
            it.release()
        }
        session = null
        running = null
        super.onDestroy()
    }

    private fun save(item: MediaItem?, position: Long, duration: Long) {
        if (item == null || item.mediaMetadata.extras?.getBoolean(EXTRA_REMEMBER_POSITION) != true) return
        // Near the start or the end there is nothing worth resuming.
        val worthIt = position > 10_000L && (duration <= 0L || position < duration - 15_000L)
        if (worthIt) {
            prefs.edit().putLong(item.mediaId, position).apply()
        } else {
            prefs.edit().remove(item.mediaId).apply()
        }
    }

    companion object {
        private var running: PlaybackService? = null

        /** For data wipes: stop playback without writing a resume position afterwards. */
        fun stopAndForget() {
            running?.let {
                it.session?.player?.clearMediaItems()
                it.stopSelf()
            }
        }
    }
}
