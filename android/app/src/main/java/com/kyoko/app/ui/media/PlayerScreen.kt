package com.kyoko.app.ui.media

import android.app.Activity
import android.content.ComponentName
import android.content.Context
import android.content.pm.ActivityInfo
import android.view.WindowManager
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.awaitEachGesture
import androidx.compose.foundation.gestures.awaitFirstDown
import androidx.compose.foundation.gestures.detectTapGestures
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.lifecycle.Lifecycle
import androidx.lifecycle.LifecycleEventObserver
import androidx.lifecycle.compose.LocalLifecycleOwner
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.PlaybackParameters
import androidx.media3.common.Player
import androidx.media3.common.TrackSelectionOverride
import androidx.media3.session.MediaController
import androidx.media3.session.SessionToken
import androidx.media3.ui.AspectRatioFrameLayout
import androidx.media3.ui.PlayerView
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.MediaKind
import kotlinx.coroutines.delay
import java.io.File

private fun formatTime(ms: Long): String {
    val total = (ms.coerceAtLeast(0L)) / 1000L
    val h = total / 3600
    val m = (total % 3600) / 60
    val s = total % 60
    return if (h > 0) "%d:%02d:%02d".format(h, m, s) else "%d:%02d".format(m, s)
}

/**
 * Connects to [PlaybackService]. With an empty [files] list it just attaches to whatever is already
 * playing, which is how the notification reopens the player.
 */
@Composable
fun PlayerScreen(
    files: List<File>,
    startIndex: Int,
    rememberPosition: Boolean,
    freshOpen: Boolean,
    onClose: () -> Unit,
) {
    val context = LocalContext.current
    var controller by remember { mutableStateOf<MediaController?>(null) }

    DisposableEffect(Unit) {
        val token = SessionToken(context, ComponentName(context, PlaybackService::class.java))
        val future = MediaController.Builder(context, token).buildAsync()
        future.addListener(
            {
                if (!future.isCancelled) {
                    val player = runCatching { future.get() }.getOrNull()
                    if (player != null && load(context, player, files, startIndex, rememberPosition, freshOpen)) {
                        controller = player
                    } else {
                        onClose()
                    }
                }
            },
            ContextCompat.getMainExecutor(context),
        )
        onDispose { MediaController.releaseFuture(future) }
    }

    val player = controller
    if (player == null) {
        Box(Modifier.fillMaxSize().background(Color.Black), contentAlignment = Alignment.Center) {
            CircularProgressIndicator(Modifier.size(44.dp), color = Color.White, strokeWidth = 3.dp)
        }
    } else {
        PlayerContent(player = player, onClose = onClose)
    }
}

/** Puts the requested playlist into the player. False when there is nothing to show. */
private fun load(
    context: Context,
    player: Player,
    files: List<File>,
    startIndex: Int,
    rememberPosition: Boolean,
    freshOpen: Boolean,
): Boolean {
    if (files.isEmpty()) return player.mediaItemCount > 0
    val index = startIndex.coerceIn(files.indices)
    val wanted = files[index].absolutePath
    val queued = (0 until player.mediaItemCount).map { player.getMediaItemAt(it).mediaId }
    val alreadyThere = queued == files.map { it.absolutePath } && player.currentMediaItem?.mediaId == wanted
    // After a recreation the service already holds the right state; do not restart it.
    if (player.mediaItemCount == 0 || (freshOpen && !alreadyThere)) {
        val prefs = context.getSharedPreferences(MediaActivity.PLAYBACK_PREFS, Context.MODE_PRIVATE)
        val resume = if (rememberPosition) prefs.getLong(wanted, 0L) else 0L
        player.setMediaItems(mediaItemsFor(files, rememberPosition), index, resume)
        player.prepare()
        player.play()
    } else if (freshOpen) {
        player.play()
    }
    return true
}

private fun Player.currentFile(): File = File(currentMediaItem?.mediaId.orEmpty())

@androidx.annotation.OptIn(androidx.media3.common.util.UnstableApi::class)
@Composable
private fun PlayerContent(player: Player, onClose: () -> Unit) {
    val context = LocalContext.current
    val activity = context as? Activity

    var index by remember { mutableIntStateOf(player.currentMediaItemIndex) }
    var file by remember { mutableStateOf(player.currentFile()) }
    var playing by remember { mutableStateOf(player.playWhenReady) }
    var buffering by remember { mutableStateOf(player.playbackState == Player.STATE_BUFFERING) }
    var position by remember { mutableLongStateOf(player.currentPosition) }
    var duration by remember { mutableLongStateOf(player.duration.coerceAtLeast(0L)) }
    var buffered by remember { mutableLongStateOf(0L) }
    var error by remember { mutableStateOf<String?>(null) }
    var controls by remember { mutableStateOf(true) }
    var interaction by remember { mutableIntStateOf(0) }
    var speed by remember { mutableStateOf(player.playbackParameters.speed) }
    var zoom by remember { mutableStateOf(false) }
    var scrub by remember { mutableStateOf<Float?>(null) }
    var seekHint by remember { mutableStateOf<String?>(null) }
    var menu by remember { mutableStateOf<String?>(null) }
    var trackVersion by remember { mutableIntStateOf(0) }

    val count = player.mediaItemCount
    val isAudio = ContentFiles.kindOf(file.name) == MediaKind.Audio

    DisposableEffect(player) {
        fun sync(p: Player) {
            index = p.currentMediaItemIndex
            file = p.currentFile()
            playing = p.playWhenReady && p.playbackState != Player.STATE_ENDED
            buffering = p.playbackState == Player.STATE_BUFFERING
            duration = p.duration.coerceAtLeast(0L)
        }
        val listener = object : Player.Listener {
            override fun onEvents(p: Player, events: Player.Events) {
                sync(p)
                if (p.playbackState == Player.STATE_ENDED) controls = true
                if (events.contains(Player.EVENT_TRACKS_CHANGED)) trackVersion++
            }

            override fun onPlayerError(e: PlaybackException) {
                error = "This device cannot decode the file (${e.errorCodeName})."
                controls = true
            }

            override fun onMediaItemTransition(mediaItem: MediaItem?, reason: Int) {
                error = null
            }
        }
        sync(player)
        player.addListener(listener)
        onDispose {
            player.removeListener(listener)
            // Audio that is playing carries on in the background; everything else stops here.
            val keepGoing = ContentFiles.kindOf(player.currentFile().name) == MediaKind.Audio && player.playWhenReady
            if (activity?.isFinishing == true && !keepGoing) {
                player.pause()
                player.stop()
                player.clearMediaItems()
            }
        }
    }

    val owner = LocalLifecycleOwner.current
    DisposableEffect(owner) {
        val observer = LifecycleEventObserver { _, event ->
            val video = ContentFiles.kindOf(player.currentFile().name) != MediaKind.Audio
            if (event == Lifecycle.Event.ON_STOP && video) player.pause()
        }
        owner.lifecycle.addObserver(observer)
        onDispose { owner.lifecycle.removeObserver(observer) }
    }

    DisposableEffect(playing) {
        val window = activity?.window
        if (playing) window?.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        onDispose { window?.clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON) }
    }

    LaunchedEffect(player) {
        while (true) {
            position = player.currentPosition.coerceAtLeast(0L)
            buffered = player.bufferedPosition.coerceAtLeast(0L)
            delay(if (controls) 200L else 700L)
        }
    }
    LaunchedEffect(controls, playing, interaction, menu, isAudio) {
        if (controls && playing && menu == null && !isAudio && scrub == null) {
            delay(3200L)
            controls = false
        }
    }
    LaunchedEffect(seekHint, interaction) {
        if (seekHint != null) {
            delay(550L)
            seekHint = null
        }
    }

    Box(Modifier.fillMaxSize().background(Color.Black)) {
        AndroidView(
            factory = { PlayerView(it).apply { useController = false } },
            update = { view ->
                view.player = player
                view.resizeMode = if (zoom) AspectRatioFrameLayout.RESIZE_MODE_ZOOM else AspectRatioFrameLayout.RESIZE_MODE_FIT
            },
            onRelease = { it.player = null },
            modifier = Modifier.fillMaxSize(),
        )

        if (isAudio) {
            Column(
                Modifier.fillMaxSize().background(KyokoTheme.palette.bgCanvas).padding(32.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.Center,
            ) {
                Box(
                    Modifier.size(180.dp).clip(CircleShape).background(KyokoTheme.palette.bgSurface),
                    contentAlignment = Alignment.Center,
                ) {
                    KyokoIcon(KyokoIconName.FileAudio, size = 72.dp, tint = KyokoTheme.palette.brandPebble)
                }
                Spacer(Modifier.height(24.dp))
                Text(file.nameWithoutExtension, style = KyokoTheme.typo.sheetTitle, color = Color.White, textAlign = TextAlign.Center, maxLines = 3, overflow = TextOverflow.Ellipsis)
                Spacer(Modifier.height(100.dp))
            }
        }

        // Tap toggles controls; double tap on a side skips ten seconds.
        Box(
            Modifier.fillMaxSize().pointerInput(player) {
                detectTapGestures(
                    onTap = { controls = !controls },
                    onDoubleTap = { at ->
                        if (at.x < size.width / 2) {
                            player.seekBack()
                            seekHint = "−10 s"
                        } else {
                            player.seekForward()
                            seekHint = "+10 s"
                        }
                        interaction++
                    },
                )
            },
        )

        if (buffering && error == null) {
            CircularProgressIndicator(Modifier.align(Alignment.Center).size(44.dp), color = Color.White, strokeWidth = 3.dp)
        }
        seekHint?.let {
            Text(
                it,
                style = KyokoTheme.typo.sheetTitle,
                color = Color.White,
                modifier = Modifier
                    .align(Alignment.Center)
                    .padding(bottom = 130.dp)
                    .clip(CircleShape)
                    .background(Color(0x99000000))
                    .padding(horizontal = 16.dp, vertical = 8.dp),
            )
        }

        error?.let { message ->
            Column(
                Modifier.align(Alignment.Center).padding(32.dp),
                horizontalAlignment = Alignment.CenterHorizontally,
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text(message, style = KyokoTheme.typo.body, color = Color.White, textAlign = TextAlign.Center)
                Text(
                    "Open with another app",
                    style = KyokoTheme.typo.bodyMedium,
                    color = Color.Black,
                    modifier = Modifier
                        .clip(CircleShape)
                        .background(Color.White)
                        .clickable { MediaExportHelper.openWith(context, file) }
                        .padding(horizontal = 18.dp, vertical = 10.dp),
                )
            }
        }

        AnimatedVisibility(visible = controls, enter = fadeIn(), exit = fadeOut(), modifier = Modifier.fillMaxSize()) {
            Box(Modifier.fillMaxSize()) {
                Row(
                    Modifier
                        .align(Alignment.TopCenter)
                        .fillMaxWidth()
                        .background(Color(0x8C000000))
                        .statusBarsPadding()
                        .padding(horizontal = 8.dp, vertical = 8.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    RoundControl(KyokoIconName.ArrowLeft, "Back", onClick = onClose)
                    Column(Modifier.weight(1f)) {
                        Text(file.name, style = KyokoTheme.typo.bodyMedium, color = Color.White, maxLines = 1, overflow = TextOverflow.Ellipsis)
                        if (count > 1) Text("${index + 1} of $count", style = KyokoTheme.typo.caption, color = Color(0xB3FFFFFF))
                    }
                    RoundControl(KyokoIconName.UploadDrop, "Share") { MediaExportHelper.shareFileOrFolder(context, file.absolutePath) }
                }

                Column(
                    Modifier
                        .align(Alignment.BottomCenter)
                        .fillMaxWidth()
                        .background(Color(0x8C000000))
                        .navigationBarsPadding()
                        .padding(horizontal = 14.dp, vertical = 8.dp),
                ) {
                    val fraction = scrub ?: if (duration > 0) position.toFloat() / duration else 0f
                    SeekBar(
                        fraction = fraction,
                        buffered = if (duration > 0) buffered.toFloat() / duration else 0f,
                        onScrub = {
                            scrub = it
                            interaction++
                        },
                        onSeek = {
                            if (duration > 0) player.seekTo((it * duration).toLong())
                            position = (it * duration).toLong()
                            scrub = null
                            interaction++
                        },
                    )
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween) {
                        Text(formatTime(scrub?.let { (it * duration).toLong() } ?: position), style = KyokoTheme.typo.monoMetric, color = Color.White)
                        Text(formatTime(duration), style = KyokoTheme.typo.monoMetric, color = Color(0xB3FFFFFF))
                    }
                    Row(
                        Modifier.fillMaxWidth().padding(vertical = 4.dp),
                        horizontalArrangement = Arrangement.SpaceEvenly,
                        verticalAlignment = Alignment.CenterVertically,
                    ) {
                        RoundControl(KyokoIconName.SkipPrev, "Previous") { player.seekToPrevious(); interaction++ }
                        RoundControl(KyokoIconName.Rewind, "Back 10 seconds") { player.seekBack(); interaction++ }
                        RoundControl(if (playing) KyokoIconName.Pause else KyokoIconName.Play, if (playing) "Pause" else "Play", size = 62.dp, filled = true) {
                            if (player.playbackState == Player.STATE_ENDED) {
                                player.seekTo(0L)
                                player.play()
                            } else if (player.playWhenReady) {
                                player.pause()
                            } else {
                                if (error != null) player.prepare()
                                player.play()
                            }
                            interaction++
                        }
                        RoundControl(KyokoIconName.FastForward, "Forward 10 seconds") { player.seekForward(); interaction++ }
                        RoundControl(KyokoIconName.SkipNext, "Next", enabled = player.hasNextMediaItem()) { player.seekToNextMediaItem(); interaction++ }
                    }
                    Row(Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceEvenly) {
                        Box {
                            TextControl("${if (speed % 1f == 0f) speed.toInt().toString() else speed.toString()}×") { menu = "speed" }
                            KyokoPopoverMenu(
                                expanded = menu == "speed",
                                onDismissRequest = { menu = null },
                                items = listOf(0.5f, 0.75f, 1f, 1.25f, 1.5f, 2f).map { value ->
                                    KyokoMenuItem("s$value", "$value×", selected = speed == value) {
                                        speed = value
                                        player.playbackParameters = PlaybackParameters(value)
                                    }
                                },
                            )
                        }
                        Box {
                            TextControl("Audio & subtitles") { menu = "tracks" }
                            if (menu == "tracks") {
                                KyokoPopoverMenu(
                                    expanded = true,
                                    onDismissRequest = { menu = null },
                                    items = remember(trackVersion) { trackItems(player) { trackVersion++ } },
                                )
                            }
                        }
                        if (!isAudio) {
                            TextControl(if (zoom) "Fit" else "Fill") { zoom = !zoom; interaction++ }
                            TextControl("Rotate") {
                                activity?.let { a ->
                                    val landscape = a.resources.configuration.orientation == android.content.res.Configuration.ORIENTATION_LANDSCAPE
                                    a.requestedOrientation = if (landscape) {
                                        ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
                                    } else {
                                        ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                                    }
                                }
                                interaction++
                            }
                        }
                    }
                }
            }
        }
    }
}

private fun trackItems(player: Player, onChanged: () -> Unit): List<KyokoMenuItem> {
    val items = mutableListOf<KyokoMenuItem>()
    var hasText = false
    var textSelected = false
    player.currentTracks.groups.forEachIndexed { g, group ->
        if (group.type != C.TRACK_TYPE_AUDIO && group.type != C.TRACK_TYPE_TEXT) return@forEachIndexed
        for (i in 0 until group.length) {
            if (!group.isTrackSupported(i)) continue
            val format = group.getTrackFormat(i)
            val name = format.label ?: format.language?.uppercase() ?: "Track ${items.size + 1}"
            val isText = group.type == C.TRACK_TYPE_TEXT
            val selected = group.isTrackSelected(i)
            if (isText) {
                hasText = true
                textSelected = textSelected || selected
            }
            items.add(
                KyokoMenuItem("t$g-$i", "${if (isText) "Subtitles" else "Audio"}: $name", selected = selected) {
                    player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
                        .setTrackTypeDisabled(group.type, false)
                        .setOverrideForType(TrackSelectionOverride(group.mediaTrackGroup, i))
                        .build()
                    onChanged()
                },
            )
        }
    }
    if (hasText) {
        items.add(
            KyokoMenuItem("off", "Subtitles off", selected = !textSelected) {
                player.trackSelectionParameters = player.trackSelectionParameters.buildUpon()
                    .setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true)
                    .build()
                onChanged()
            },
        )
    }
    if (items.isEmpty()) items.add(KyokoMenuItem("none", "No other tracks", enabled = false) {})
    return items
}

@Composable
private fun RoundControl(
    icon: KyokoIconName,
    label: String,
    size: Dp = 46.dp,
    filled: Boolean = false,
    enabled: Boolean = true,
    onClick: () -> Unit,
) {
    Box(
        Modifier
            .size(size)
            .clip(CircleShape)
            .background(if (filled) Color.White else Color(0x33FFFFFF))
            .clickable(enabled = enabled, onClick = onClick),
        contentAlignment = Alignment.Center,
    ) {
        val tint = when {
            filled -> Color.Black
            enabled -> Color.White
            else -> Color(0x55FFFFFF)
        }
        KyokoIcon(icon, size = size * 0.45f, tint = tint, contentDescription = label)
    }
}

@Composable
private fun TextControl(text: String, onClick: () -> Unit) {
    Text(
        text,
        style = KyokoTheme.typo.caption,
        color = Color.White,
        modifier = Modifier.clip(CircleShape).clickable(onClick = onClick).padding(horizontal = 12.dp, vertical = 10.dp),
    )
}

@Composable
private fun SeekBar(
    fraction: Float,
    buffered: Float,
    onScrub: (Float) -> Unit,
    onSeek: (Float) -> Unit,
) {
    val accent = KyokoTheme.palette.brandPebble
    Canvas(
        Modifier
            .fillMaxWidth()
            .height(36.dp)
            .pointerInput(Unit) {
                awaitEachGesture {
                    val down = awaitFirstDown()
                    fun at(x: Float) = (x / size.width).coerceIn(0f, 1f)
                    var last = at(down.position.x)
                    onScrub(last)
                    while (true) {
                        val event = awaitPointerEvent()
                        val change = event.changes.firstOrNull { it.id == down.id } ?: break
                        if (!change.pressed) break
                        last = at(change.position.x)
                        onScrub(last)
                        change.consume()
                    }
                    onSeek(last)
                }
            },
    ) {
        val y = size.height / 2f
        val stroke = 4.dp.toPx()
        drawLine(Color(0x40FFFFFF), Offset(0f, y), Offset(size.width, y), stroke, StrokeCap.Round)
        drawLine(Color(0x80FFFFFF), Offset(0f, y), Offset(size.width * buffered.coerceIn(0f, 1f), y), stroke, StrokeCap.Round)
        val x = size.width * fraction.coerceIn(0f, 1f)
        drawLine(accent, Offset(0f, y), Offset(x, y), stroke, StrokeCap.Round)
        drawCircle(accent, 7.dp.toPx(), Offset(x, y))
    }
}
