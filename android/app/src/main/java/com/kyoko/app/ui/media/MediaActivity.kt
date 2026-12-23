package com.kyoko.app.ui.media

import android.content.Context
import android.content.Intent
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.SystemBarStyle
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.MediaKind
import java.io.File

/** Full-screen, offline viewer for downloaded video, audio and images. */
class MediaActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val bars = SystemBarStyle.dark(android.graphics.Color.TRANSPARENT)
        enableEdgeToEdge(statusBarStyle = bars, navigationBarStyle = bars)

        // No paths means the playback notification brought us here: attach to what is playing.
        val files = intent.getStringArrayExtra(EXTRA_PATHS).orEmpty().map(::File).filter { it.isFile }
        val startPath = intent.getStringExtra(EXTRA_START)
        val start = savedInstanceState?.getInt(STATE_INDEX)
            ?: files.indexOfFirst { it.absolutePath == startPath }.coerceAtLeast(0)
        val remember = intent.getBooleanExtra(EXTRA_REMEMBER, true)
        val image = files.getOrNull(start)?.let { ContentFiles.kindOf(it.name) == MediaKind.Image } == true

        setContent {
            KyokoTheme(themeMode = "dark") {
                if (image) {
                    ImageViewer(files = files, startIndex = start, onClose = ::finish)
                } else {
                    PlayerScreen(
                        files = files,
                        startIndex = start,
                        rememberPosition = remember,
                        freshOpen = savedInstanceState == null,
                        onClose = ::finish,
                    )
                }
            }
        }
    }

    companion object {
        private const val EXTRA_PATHS = "paths"
        private const val EXTRA_START = "start"
        private const val EXTRA_REMEMBER = "remember"
        private const val STATE_INDEX = "index"
        private const val MAX_ITEMS = 400
        const val PLAYBACK_PREFS = "kyoko_playback"

        fun start(context: Context, playlist: List<File>, current: File, remember: Boolean) {
            val index = playlist.indexOfFirst { it.absolutePath == current.absolutePath }.coerceAtLeast(0)
            // Intent extras are size limited, so pass a window around the chosen file.
            val from = (index - MAX_ITEMS / 2).coerceAtLeast(0)
            val window = playlist.subList(from, (from + MAX_ITEMS).coerceAtMost(playlist.size))
            context.startActivity(
                Intent(context, MediaActivity::class.java)
                    .putExtra(EXTRA_PATHS, window.map { it.absolutePath }.toTypedArray())
                    .putExtra(EXTRA_START, current.absolutePath)
                    .putExtra(EXTRA_REMEMBER, remember)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
            )
        }

        fun clearPlaybackHistory(context: Context) {
            context.getSharedPreferences(PLAYBACK_PREFS, Context.MODE_PRIVATE).edit().clear().apply()
        }
    }
}
