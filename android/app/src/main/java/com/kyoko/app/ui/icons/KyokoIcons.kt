package com.kyoko.app.ui.icons

import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.material3.Icon
import androidx.compose.material3.LocalContentColor
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.geometry.CornerRadius
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Rect
import androidx.compose.ui.geometry.RoundRect
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.SolidColor
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.StrokeJoin
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.clipRect
import androidx.compose.ui.graphics.drawscope.scale
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.graphics.vector.PathNode
import androidx.compose.ui.graphics.vector.PathParser
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import com.kyoko.app.theme.KyokoTheme

enum class KyokoIconName {
    Workstation,
    WorkstationFilled,
    UploadNav,
    UploadNavFilled,
    Library,
    LibraryFilled,
    Settings,
    SettingsFilled,
    Search,
    SearchX,
    Kebab,
    MoreVertical,
    ChevronDown,
    ChevronLeft,
    ChevronRight,
    ChevronUp,
    ArrowLeft,
    ArrowRight,
    ArrowUp,
    ArrowDown,
    ArrowUpDown,
    Plus,
    Play,
    Pause,
    Trash,
    Check,
    CheckAll,
    CircleCheck,
    CircleX,
    TriangleAlert,
    ListChecks,
    SlidersHorizontal,
    SortLines,
    Filter,
    Link,
    Magnet,
    File,
    FileText,
    FileVideo,
    FileAudio,
    FileImage,
    FileArchive,
    Files,
    Folder,
    FolderOpen,
    FolderPlus,
    Shield,
    ShieldCheck,
    ShieldAlert,
    Lock,
    KeyRound,
    QrCode,
    Copy,
    Refresh,
    Download,
    UploadDrop,
    Globe,
    Network,
    Wifi,
    WifiOff,
    Vibrate,
    BatteryLow,
    ForceStart,
    ForceRestart,
    Edit,
    PortForward,
    PeerExchange,
    Radio,
    Zap,
    Cpu,
    HardDrive,
    History,
    Info,
    Sparkles,
    Palette,
    Bell,
    Rocket,
    Tag,
    Rss,
    Sprout,
    Queue,
    Eraser,
    PackageBox,
    X,
    BitTorrent,
    GitHub,
    Save,
    Help,
    Book,
    Bookmark,
    BookmarkFilled,
    SkipPrev,
    SkipNext,
    Rewind,
    FastForward,
}

private fun parseNodes(d: String): List<PathNode> = PathParser().parsePathString(d).toNodes()

private fun rectPathString(x: Float, y: Float, w: Float, h: Float, rx: Float = 0f): String {
    val r = rx.coerceAtMost(minOf(w, h) / 2f)
    return if (r <= 0.01f) {
        "M$x,$y H${x + w} V${y + h} H$x Z"
    } else {
        "M${x + r},$y H${x + w - r} A$r,$r 0 0 1 ${x + w},${y + r} " +
            "V${y + h - r} A$r,$r 0 0 1 ${x + w - r},${y + h} " +
            "H${x + r} A$r,$r 0 0 1 $x,${y + h - r} " +
            "V${y + r} A$r,$r 0 0 1 ${x + r},$y Z"
    }
}

private fun circlePathString(cx: Float, cy: Float, r: Float): String =
    "M${cx - r},$cy A$r,$r 0 1 0 ${cx + r},$cy A$r,$r 0 1 0 ${cx - r},$cy Z"

private fun buildVector(
    name: String,
    strokeWidth: Float = 1.8f,
    block: ImageVector.Builder.() -> Unit,
): ImageVector = ImageVector.Builder(
    name = name,
    defaultWidth = 24.dp,
    defaultHeight = 24.dp,
    viewportWidth = 24f,
    viewportHeight = 24f,
).apply(block).build()

private fun ImageVector.Builder.stroke(d: String, width: Float = 1.8f) {
    addPath(
        pathData = parseNodes(d),
        stroke = SolidColor(Color.Black),
        strokeLineWidth = width,
        strokeLineCap = StrokeCap.Round,
        strokeLineJoin = StrokeJoin.Round,
    )
}

private fun ImageVector.Builder.fill(d: String) {
    addPath(
        pathData = parseNodes(d),
        fill = SolidColor(Color.Black),
    )
}

private fun ImageVector.Builder.fillAndStroke(d: String, width: Float = 1.8f) {
    addPath(
        pathData = parseNodes(d),
        fill = SolidColor(Color.Black),
        stroke = SolidColor(Color.Black),
        strokeLineWidth = width,
        strokeLineCap = StrokeCap.Round,
        strokeLineJoin = StrokeJoin.Round,
    )
}

private val iconCache = mutableMapOf<KyokoIconName, ImageVector>()

fun KyokoIconName.toImageVector(): ImageVector = iconCache.getOrPut(this) {
    buildVector(name) {
        when (this@toImageVector) {
            KyokoIconName.Workstation -> {
                stroke("M4 11.4a3.2 3.2 0 0 1 1.25-2.55l4.9-3.75a3 3 0 0 1 3.7 0l4.9 3.75A3.2 3.2 0 0 1 20 11.4v5.3A3.8 3.8 0 0 1 16.2 20.5H7.8A3.8 3.8 0 0 1 4 16.7Z", 1.85f)
            }
            KyokoIconName.WorkstationFilled -> {
                stroke("M4 11.4a3.2 3.2 0 0 1 1.25-2.55l4.9-3.75a3 3 0 0 1 3.7 0l4.9 3.75A3.2 3.2 0 0 1 20 11.4v5.3A3.8 3.8 0 0 1 16.2 20.5H7.8A3.8 3.8 0 0 1 4 16.7Z", 2.35f)
            }
            KyokoIconName.UploadNav -> {
                stroke("M4 15.5v2.25A2.75 2.75 0 0 0 6.75 20.5h10.5A2.75 2.75 0 0 0 20 17.75V15.5")
                stroke("M12 14.5V4")
                stroke("m7.5 8.5 4.5-4.5 4.5 4.5")
            }
            KyokoIconName.UploadNavFilled -> {
                stroke("M4 15.5v2.25A2.75 2.75 0 0 0 6.75 20.5h10.5A2.75 2.75 0 0 0 20 17.75V15.5", 2.35f)
                stroke("M12 14.5V4", 2.35f)
                stroke("m7.5 8.5 4.5-4.5 4.5 4.5", 2.35f)
            }
            KyokoIconName.Library -> {
                stroke("M8.5 5h7")
                stroke("M6.5 8.2h11")
                stroke("M4.5 11.5h15l-1.1 7.2a2 2 0 0 1-2 1.7H7.6a2 2 0 0 1-2-1.7l-1.1-7.2z")
            }
            KyokoIconName.LibraryFilled -> {
                stroke("M8.5 5h7", 2.2f)
                stroke("M6.5 8.2h11", 2.2f)
                stroke("M4.5 11.5h15l-1.1 7.2a2 2 0 0 1-2 1.7H7.6a2 2 0 0 1-2-1.7l-1.1-7.2z", 2.35f)
            }
            KyokoIconName.Settings -> {
                stroke("M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915")
                stroke(circlePathString(12f, 12f, 3f))
            }
            KyokoIconName.SettingsFilled -> {
                stroke("M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 2.34 0 0 0 3.319-1.915", 2.3f)
                stroke(circlePathString(12f, 12f, 3.2f), 2.3f)
            }
            KyokoIconName.Search -> {
                stroke(circlePathString(11f, 11f, 6.5f))
                stroke("m20 20-4.1-4.1")
            }
            KyokoIconName.SearchX -> {
                stroke("m13.5 8.5-5 5M8.5 8.5l5 5")
                stroke(circlePathString(11f, 11f, 8f))
                stroke("m21 21-4.3-4.3")
            }
            KyokoIconName.Kebab -> {
                fill(circlePathString(5f, 12f, 1.35f))
                fill(circlePathString(12f, 12f, 1.35f))
                fill(circlePathString(19f, 12f, 1.35f))
            }
            KyokoIconName.MoreVertical -> {
                fill(circlePathString(12f, 5.5f, 1.4f))
                fill(circlePathString(12f, 12f, 1.4f))
                fill(circlePathString(12f, 18.5f, 1.4f))
            }
            KyokoIconName.ChevronDown -> stroke("m6 9 6 6 6-6")
            KyokoIconName.ChevronLeft -> stroke("m15 18-6-6 6-6")
            KyokoIconName.ChevronRight -> stroke("m9 18 6-6-6-6")
            KyokoIconName.ChevronUp -> stroke("m18 15-6-6-6 6")
            KyokoIconName.ArrowLeft -> stroke("M19 12H5m7 7-7-7 7-7")
            KyokoIconName.ArrowRight -> stroke("M5 12h14m-7-7 7 7-7 7")
            KyokoIconName.ArrowUp -> stroke("M12 19V5M6 11l6-6 6 6")
            KyokoIconName.ArrowDown -> stroke("M12 5v14m7-7-7 7-7-7")
            KyokoIconName.ArrowUpDown -> stroke("m21 16-4 4-4-4M17 20V4M3 8l4-4 4 4M7 4v16")
            KyokoIconName.Plus -> stroke("M12 5v14M5 12h14")
            KyokoIconName.Play -> fillAndStroke("M7 5.5v13l11-6.5-11-6.5Z", 1.5f)
            KyokoIconName.Pause -> {
                fillAndStroke(rectPathString(6f, 5f, 4f, 14f, 1f), 1.4f)
                fillAndStroke(rectPathString(14f, 5f, 4f, 14f, 1f), 1.4f)
            }
            KyokoIconName.Trash -> stroke("M4 7h16M10 11v6M14 11v6M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12M9 7V4.5A1.5 1.5 0 0 1 10.5 3h3A1.5 1.5 0 0 1 15 4.5V7")
            KyokoIconName.Check -> stroke("M20 6 9 17l-5-5")
            KyokoIconName.CheckAll -> stroke("M18 6 7 17l-5-5m20-2-7.5 7.5L13 16")
            KyokoIconName.CircleCheck -> {
                stroke(circlePathString(12f, 12f, 10f))
                stroke("m16 9-5.5 5.5L8 12")
            }
            KyokoIconName.CircleX -> {
                stroke(circlePathString(12f, 12f, 10f))
                stroke("m15 9-6 6M9 9l6 6")
            }
            KyokoIconName.TriangleAlert -> stroke("m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3M12 9v4M12 17h.01")
            KyokoIconName.ListChecks -> stroke("m3 17 2 2 4-4M3 7l2 2 4-4M13 6h8M13 12h8M13 18h8")
            KyokoIconName.SlidersHorizontal -> stroke("M10 5H3M12 19H3M14 3v4M16 17v4M21 12h-9M21 19h-5M21 5h-7M8 10v4M8 12H3")
            KyokoIconName.SortLines -> stroke("M4.5 7h15M7.5 12h9M10.5 17h3")
            KyokoIconName.Filter -> stroke("M22 3H2l8 9.46V19l4 2v-8.54z")
            KyokoIconName.Link -> stroke("m11 6 1.5-1.5a5 5 0 0 1 8.415 3.51A5 5 0 0 1 19.5 11.5L18 13m-5 5-1.5 1.5a5 5 0 0 1-8.415-3.51A5 5 0 0 1 4.5 12.5L6 11m3 4 6-6")
            KyokoIconName.Magnet -> stroke("M4 18v-7a8 8 0 0 1 16 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-7a3 3 0 0 0-6 0v7a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2ZM4 15h5M15 15h5")
            KyokoIconName.File -> stroke("M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2zM14 2v5a1 1 0 0 0 1 1h5")
            KyokoIconName.FileText -> stroke("M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2zM14 2v5a1 1 0 0 0 1 1h5M10 9H8M16 13H8M16 17H8")
            KyokoIconName.FileVideo -> stroke("M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2zM14 2v5a1 1 0 0 0 1 1h5M15.033 13.44a.647.647 0 0 1 0 1.12l-4.065 2.352a.645.645 0 0 1-.968-.56v-4.704a.645.645 0 0 1 .967-.56z")
            KyokoIconName.FileAudio -> stroke("M4 6.835V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.706.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2h-.343M14 2v5a1 1 0 0 0 1 1h5M2 19a2 2 0 0 1 4 0v1a2 2 0 0 1-4 0v-4a6 6 0 0 1 12 0v4a2 2 0 0 1-4 0v-1a2 2 0 0 1 4 0")
            KyokoIconName.FileImage -> {
                stroke("M6 22a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h8a2.4 2.4 0 0 1 1.704.706l3.588 3.588A2.4 2.4 0 0 1 20 8v12a2 2 0 0 1-2 2zM14 2v5a1 1 0 0 0 1 1h5m0 9-1.296-1.296a2.41 2.41 0 0 0-3.408 0L9 22")
                stroke(circlePathString(10f, 12f, 2f))
            }
            KyokoIconName.FileArchive -> {
                stroke("M13.659 22H18a2 2 0 0 0 2-2V8a2.4 2.4 0 0 0-.706-1.706l-3.588-3.588A2.4 2.4 0 0 0 14 2H6a2 2 0 0 0-2 2v11.5M14 2v5a1 1 0 0 0 1 1h5M8 12v-1M8 18v-2M8 7V6")
                stroke(circlePathString(8f, 20f, 2f))
            }
            KyokoIconName.Files -> stroke("M15 2h-4a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V8M16.706 2.706A2.4 2.4 0 0 0 15 2v5a1 1 0 0 0 1 1h5a2.4 2.4 0 0 0-.706-1.706zM5 7a2 2 0 0 0-2 2v11a2 2 0 0 0 2 2h8a2 2 0 0 0 1.732-1")
            KyokoIconName.Folder -> stroke("M3 7.5A2.5 2.5 0 0 1 5.5 5h3.8a2 2 0 0 1 1.5.68l1.2 1.32h6.5A2.5 2.5 0 0 1 21 9.5v7A2.5 2.5 0 0 1 18.5 19h-13A2.5 2.5 0 0 1 3 16.5v-9Z")
            KyokoIconName.FolderOpen -> stroke("m6 14 1.5-2.9A2 2 0 0 1 9.24 10H20a2 2 0 0 1 1.94 2.5l-1.54 6a2 2 0 0 1-1.95 1.5H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h3.9a2 2 0 0 1 1.69.9l.81 1.2a2 2 0 0 0 1.67.9H18a2 2 0 0 1 2 2v2")
            KyokoIconName.FolderPlus -> stroke("M12 10v6M9 13h6M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z")
            KyokoIconName.Shield -> stroke("M12 3 5 6v5.5c0 4.5 3 8.2 7 9.5 4-1.3 7-5 7-9.5V6l-7-3Z")
            KyokoIconName.ShieldCheck -> stroke("M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1zm-11-1 2 2 4-4")
            KyokoIconName.ShieldAlert -> stroke("M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1zM12 8v4M12 16h.01")
            KyokoIconName.Lock -> {
                stroke(rectPathString(3f, 11f, 18f, 11f, 2f))
                stroke("M7 11V7a5 5 0 0 1 10 0v4")
            }
            KyokoIconName.KeyRound -> {
                stroke("M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z")
                fill(circlePathString(16.5f, 7.5f, 0.9f))
            }
            KyokoIconName.QrCode -> {
                stroke(rectPathString(3f, 3f, 5f, 5f, 1f))
                stroke(rectPathString(16f, 3f, 5f, 5f, 1f))
                stroke(rectPathString(3f, 16f, 5f, 5f, 1f))
                stroke("M21 16h-3a2 2 0 0 0-2 2v3M21 21v.01M12 7v3a2 2 0 0 1-2 2H7M3 12h.01M12 3h.01M12 16v.01M16 12h1M21 12v.01M12 21v-1")
            }
            KyokoIconName.Copy -> {
                stroke(rectPathString(8f, 8f, 14f, 14f, 2f))
                stroke("M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2")
            }
            KyokoIconName.Refresh -> stroke("M21 12a9 9 0 1 1-2.64-6.36L21 8M21 3v5h-5")
            KyokoIconName.Download -> stroke("M12 15V3M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4m4-5 5 5 5-5")
            KyokoIconName.UploadDrop -> stroke("M12 16V5M7.5 9.5 12 5l4.5 4.5M4 15.5v2A2.5 2.5 0 0 0 6.5 20h11a2.5 2.5 0 0 0 2.5-2.5v-2")
            KyokoIconName.Globe -> {
                stroke(circlePathString(12f, 12f, 10f))
                stroke("M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20M2 12h20")
            }
            KyokoIconName.Network -> {
                stroke(rectPathString(16f, 16f, 6f, 6f, 1f))
                stroke(rectPathString(2f, 16f, 6f, 6f, 1f))
                stroke(rectPathString(9f, 2f, 6f, 6f, 1f))
                stroke("M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3M12 12V8")
            }
            KyokoIconName.Wifi -> stroke("M12 20h.01M2 8.82a15 15 0 0 1 20 0M5 12.859a10 10 0 0 1 14 0M8.5 16.429a5 5 0 0 1 7 0")
            KyokoIconName.WifiOff -> {
                stroke("M12 20h.01M8.5 16.429a5 5 0 0 1 7 0M5 12.859a10 10 0 0 1 5.17-2.69M19 12.859a10 10 0 0 0-2.007-1.523M2 8.82a15 15 0 0 1 4.177-2.643M22 8.82a15 15 0 0 0-11.288-3.764M2 2l20 20")
            }
            KyokoIconName.Vibrate -> {
                stroke("m2 8 2 2-2 2 2 2-2 2")
                stroke("m22 8-2 2 2 2-2 2 2 2")
                stroke(rectPathString(8f, 5f, 8f, 14f, 1.5f))
            }
            KyokoIconName.BatteryLow -> {
                stroke(rectPathString(2f, 6f, 16f, 12f, 2f))
                stroke("M22 10v4")
                stroke("M6 10v4")
            }
            KyokoIconName.ForceStart -> {
                stroke("M4.5 5.5v13l9.5-6.5-9.5-6.5Z")
                stroke("m16.5 6.5 4.5 5.5-4.5 5.5")
            }
            KyokoIconName.Edit -> {
                stroke("M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7")
                stroke("M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z")
            }
            KyokoIconName.ForceRestart -> {
                stroke("M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8")
                stroke("M3 3v5h5")
                stroke("M12 7v5l3 2")
            }
            KyokoIconName.PortForward -> {
                stroke("m17 2 4 4-4 4")
                stroke("M3 11v-1a4 4 0 0 1 4-4h14")
                stroke("m7 22-4-4 4-4")
                stroke("M21 13v1a4 4 0 0 1-4 4H3")
            }
            KyokoIconName.PeerExchange -> {
                stroke("M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2")
                stroke("M9 7m-4 0a4 4 0 1 0 8 0a4 4 0 1 0 -8 0")
                stroke("M22 21v-2a4 4 0 0 0-3-3.87")
                stroke("M16 3.13a4 4 0 0 1 0 7.75")
            }
            KyokoIconName.Radio -> {
                stroke("M4.9 19.1C1 15.2 1 8.8 4.9 4.9")
                stroke("M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5")
                stroke("M12 12m-2 0a2 2 0 1 0 4 0a2 2 0 1 0 -4 0")
                stroke("M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5")
                stroke("M19.1 4.9C23 8.8 23 15.1 19.1 19")
            }
            KyokoIconName.Zap -> stroke("M13 2.5 4.5 13.5h6.5L10 21.5l8.5-11h-6.5L13 2.5Z")
            KyokoIconName.Cpu -> {
                stroke(rectPathString(6f, 6f, 12f, 12f, 2f))
                stroke(rectPathString(9.5f, 9.5f, 5f, 5f, 0.5f))
                stroke("M9 3v3M15 3v3M9 18v3M15 18v3M3 9h3M3 15h3M18 9h3M18 15h3")
            }
            KyokoIconName.HardDrive -> stroke("M10 16h.01M6 16h.01M2.212 11.577a2 2 0 0 0-.212.896V18a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5.527a2 2 0 0 0-.212-.896L18.55 5.11A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11zM21.946 12.013H2.054")
            KyokoIconName.History -> stroke("M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8M3 3v5h5M12 7v5l4 2")
            KyokoIconName.Info -> {
                stroke(circlePathString(12f, 12f, 10f))
                stroke("M12 16v-4M12 8h.01")
            }
            KyokoIconName.Sparkles -> stroke("M12 3l1.7 5.3L19 10l-5.3 1.7L12 17l-1.7-5.3L5 10l5.3-1.7zM19 3v3M20.5 4.5h-3")
            KyokoIconName.Palette -> {
                stroke("M12 2.5a9.5 9.5 0 0 0 0 19c1.38 0 2.25-.98 2.25-2.12 0-.54-.2-1.02-.52-1.38-.32-.37-.52-.85-.52-1.38 0-1.14.92-2.06 2.06-2.06h2.36A3.87 3.87 0 0 0 21.5 10.7C21.5 6.08 17.25 2.5 12 2.5Z")
                fill(circlePathString(7.5f, 11.5f, 1.1f))
                fill(circlePathString(10f, 7.5f, 1.1f))
                fill(circlePathString(14.5f, 7.5f, 1.1f))
                fill(circlePathString(17f, 11f, 1.1f))
            }
            KyokoIconName.Bell -> stroke("M10.268 21a2 2 0 0 0 3.464 0M3.262 15.326A1 1 0 0 0 4 17h16a1 1 0 0 0 .74-1.673C19.41 13.956 18 12.499 18 8A6 6 0 0 0 6 8c0 4.499-1.411 5.956-2.738 7.326")
            KyokoIconName.Rocket -> stroke("M12 15v5s3.03-.55 4-2c1.08-1.62 0-5 0-5M4.5 16.5c-1.5 1.26-2 5-2 5s3.74-.5 5-2c.71-.84.7-2.13-.09-2.91a2.18 2.18 0 0 0-2.91-.09M9 12a22 22 0 0 1 2-3.95A12.88 12.88 0 0 1 22 2c0 2.72-.78 7.5-6 11a22.4 22.4 0 0 1-4 2zM9 12H4s.55-3.03 2-4c1.62-1.08 5 .05 5 .05")
            KyokoIconName.Tag -> {
                stroke("M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z")
                fill(circlePathString(7.5f, 7.5f, 1.0f))
            }
            KyokoIconName.Rss -> {
                stroke("M4 11a9 9 0 0 1 9 9M4 4a16 16 0 0 1 16 16")
                fill(circlePathString(5f, 19f, 1.2f))
            }
            KyokoIconName.Sprout -> stroke("M7 20h10M10 20c5.5-2.5.8-6.4 3-10M9.5 9.4c1.1.8 1.8 2.2 2.3 3.7-2 .4-3.5.4-4.8-.3-1.2-.6-2.3-1.9-3-4.2 2.8-.5 4.4 0 5.5.8zM14.1 6a7 7 0 0 0-1.1 4c1.9-.1 3.3-.6 4.3-1.4 1-1 1.6-2.3 1.7-4.6-2.7.1-4 1-4.9 2z")
            KyokoIconName.Queue -> {
                stroke(rectPathString(3f, 4f, 18f, 5f, 1.8f))
                stroke(rectPathString(3f, 11f, 18f, 5f, 1.8f))
                stroke("M3 20h10M7 6.5h6M7 13.5h4")
            }
            KyokoIconName.Eraser -> stroke("m7 21-4.3-4.3c-1-1-1-2.5 0-3.4l9.6-9.6c1-1 2.5-1 3.4 0l5.6 5.6c1 1 1 2.5 0 3.4L13 21M22 21H7m-2-10 9 9")
            KyokoIconName.PackageBox -> stroke("m7.5 4.27 9 5.15M21 8a2 2 0 0 0-1-1.73l-7-4a2 2 0 0 0-2 0l-7 4A2 2 0 0 0 3 8v8a2 2 0 0 0 1 1.73l7 4a2 2 0 0 0 2 0l7-4A2 2 0 0 0 21 16Zm-17.7-1 8.7 5 8.7-5M12 22V12")
            KyokoIconName.X -> stroke("M18 6 6 18M6 6l12 12")
            KyokoIconName.BitTorrent -> fill("M12.0002.0014C5.3735.0004.001 5.3718 0 11.9984a11.9986 11.9986 0 0 0 1.7006 6.1593.132.132 0 0 0 .1128.0384c.0288 0 .048-.0696.048-.1104a.739.739 0 0 0-.0336-.1296 22.14 22.14 0 0 1-.4224-2.2941 9.8389 9.8389 0 0 1 .4272-3.866c1.1014-3.3956 3.3332-5.6993 6.664-6.9376a10.302 10.302 0 0 1 3.398-.5951.7823.7823 0 0 1 .8567.763c0 .4488-.3431.7368-.8495.7656a12.853 12.853 0 0 0-1.6078.1656 8.6918 8.6918 0 0 0-4.8642 2.6397C3.3468 10.8169 2.55 13.4566 3.03 16.4539a8.6846 8.6846 0 0 0 2.4454 4.785 8.9414 8.9414 0 0 0 6.3688 2.7597h.156a11.9507 11.9507 0 0 0 5.613-1.3918h-5.5938a8.3988 8.3988 0 0 1-1.4086-.1296c-4.1387-.7467-6.915-4.673-6.2393-8.8238.5627-3.5271 3.4722-6.2073 7.0336-6.4793a7.6407 7.6407 0 0 1 2.1597.1368.7487.7487 0 0 1 .6168.876.7847.7847 0 0 1-.96.6023 6.0836 6.0836 0 0 0-.8014-.1152 6.328 6.328 0 0 0-2.899.504c-2.5052 1.0803-4.0095 3.6719-3.705 6.3832.3566 3.1366 3.0056 5.5091 6.1624 5.5194h6.9904c.6791 0 .84.0144 1.1375-.24.382-.3525.742-.7284 1.0775-1.1255h-9.3302a4.3483 4.3483 0 0 1-2.0733-.516c-2.4037-1.1787-3.3968-4.0828-2.218-6.4865s4.0828-3.3968 6.4866-2.218c.1195.0586.2365.122.3508.1903a.7511.7511 0 0 1 .3168 1.044.7655.7655 0 0 1-1.0655.2711c-1.5988-.9125-3.6346-.356-4.547 1.2428a3.3332 3.3332 0 0 0-.3964 2.1792c.2433 1.6186 1.6388 2.8127 3.2756 2.8029 3.3596.0336 6.7193 0 10.0789 0a.4224.4224 0 0 0 .2807-.144c3.3584-5.7126 1.45-13.0661-4.2626-16.4245a11.9986 11.9986 0 0 0-6.0802-1.655z")
            KyokoIconName.Save -> stroke("M15.2 3a2 2 0 0 1 1.4.6l3.8 3.8a2 2 0 0 1 .6 1.4V19a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2zM17 21v-7a1 1 0 0 0-1-1H8a1 1 0 0 0-1 1v7M7 3v4a1 1 0 0 0 1 1h7")
            KyokoIconName.Help -> stroke("M2 12a10 10 0 1 0 20 0a10 10 0 1 0-20 0M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3M12 17h.01")
            KyokoIconName.Book -> stroke("M12 7v14M3 18a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h5a4 4 0 0 1 4 4a4 4 0 0 1 4-4h5a1 1 0 0 1 1 1v13a1 1 0 0 1-1 1h-6a3 3 0 0 0-3 3a3 3 0 0 0-3-3z")
            KyokoIconName.Bookmark -> stroke("m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z")
            KyokoIconName.BookmarkFilled -> fillAndStroke("m19 21-7-4-7 4V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2v16z", 1.8f)
            KyokoIconName.SkipPrev -> fillAndStroke("M18 6v12l-9-6 9-6ZM6 6v12", 1.8f)
            KyokoIconName.SkipNext -> fillAndStroke("M6 6v12l9-6-9-6ZM18 6v12", 1.8f)
            KyokoIconName.Rewind -> fillAndStroke("M11 7l-7 5 7 5V7ZM20 7l-7 5 7 5V7Z", 1.6f)
            KyokoIconName.FastForward -> fillAndStroke("M13 7l7 5-7 5V7ZM4 7l7 5-7 5V7Z", 1.6f)
            KyokoIconName.GitHub -> fill("M12 2C6.48 2 2 6.58 2 12.26c0 4.53 2.87 8.37 6.84 9.73.5.1.68-.22.68-.49 0-.24-.01-.88-.01-1.72-2.78.62-3.37-1.37-3.37-1.37-.45-1.18-1.11-1.5-1.11-1.5-.91-.64.07-.63.07-.63 1 .07 1.53 1.06 1.53 1.06.9 1.57 2.36 1.12 2.94.85.09-.67.35-1.12.63-1.38-2.22-.26-4.55-1.14-4.55-5.08 0-1.12.39-2.04 1.03-2.76-.1-.26-.45-1.3.1-2.71 0 0 .84-.28 2.75 1.05A9.38 9.38 0 0 1 12 6.84c.85 0 1.71.12 2.51.35 1.91-1.33 2.75-1.05 2.75-1.05.55 1.41.2 2.45.1 2.71.64.72 1.03 1.64 1.03 2.76 0 3.95-2.34 4.82-4.57 5.07.36.32.68.94.68 1.9 0 1.37-.01 2.48-.01 2.82 0 .27.18.59.69.49A10.02 10.02 0 0 0 22 12.26C22 6.58 17.52 2 12 2Z")
        }
    }
}

private val KyokoIconVectorCache = java.util.concurrent.ConcurrentHashMap<KyokoIconName, ImageVector>()

private fun cachedImageVector(icon: KyokoIconName): ImageVector =
    KyokoIconVectorCache.getOrPut(icon) { icon.toImageVector() }

@Composable
fun KyokoIcon(
    icon: KyokoIconName,
    modifier: Modifier = Modifier,
    size: Dp = 18.dp,
    tint: Color = LocalContentColor.current,
    contentDescription: String? = null,
) {
    Icon(
        imageVector = cachedImageVector(icon),
        contentDescription = contentDescription,
        tint = tint,
        modifier = modifier.size(size),
    )
}

@Composable
fun KyokoLogoMark(
    modifier: Modifier = Modifier,
    size: Dp = 24.dp,
    tint: Color = KyokoTheme.palette.brandPebble,
) {
    val path = remember {
        PathParser().parsePathString(
            "M118.91,63.19C119.10,65.63 119.10,68.14 118.84,70.60C118.58,73.04 118.09,75.51 117.37,77.87C116.66,80.22 115.69,82.55 114.57,84.71C113.43,86.89 112.08,88.96 110.63,90.92C109.18,92.86 107.55,94.68 105.88,96.40C104.22,98.10 102.44,99.70 100.62,101.20C98.83,102.72 96.96,104.13 95.05,105.47C93.15,106.81 91.22,108.09 89.21,109.26C87.21,110.43 85.18,111.55 83.05,112.52C80.94,113.51 78.76,114.41 76.53,115.13C74.31,115.82 72.00,116.41 69.67,116.78C67.35,117.16 64.97,117.34 62.62,117.34C60.27,117.32 57.89,117.10 55.57,116.72C53.26,116.34 50.97,115.73 48.73,115.00C46.51,114.28 44.35,113.37 42.24,112.38C40.15,111.39 38.12,110.25 36.16,109.04C34.18,107.83 32.29,106.51 30.46,105.10C28.63,103.71 26.85,102.23 25.19,100.63C23.52,99.04 21.90,97.35 20.42,95.57C18.95,93.78 17.56,91.89 16.33,89.91C15.11,87.93 14.01,85.84 13.09,83.72C12.16,81.57 11.39,79.34 10.78,77.08C10.18,74.83 9.76,72.50 9.44,70.20C9.15,67.89 9.00,65.54 8.97,63.19C8.93,60.85 9.02,58.50 9.22,56.16C9.41,53.81 9.70,51.47 10.12,49.12C10.54,46.80 11.06,44.43 11.73,42.12C12.41,39.80 13.20,37.47 14.19,35.23C15.20,33.00 16.33,30.78 17.69,28.71C19.03,26.66 20.58,24.64 22.29,22.86C24.01,21.09 25.94,19.44 27.95,18.03C29.98,16.62 32.20,15.41 34.46,14.42C36.71,13.43 39.09,12.68 41.46,12.09C43.82,11.52 46.24,11.17 48.62,10.93C50.98,10.70 53.37,10.64 55.71,10.66C58.04,10.68 60.35,10.84 62.62,11.06C64.89,11.28 67.15,11.58 69.36,11.98C71.58,12.36 73.80,12.82 75.96,13.41C78.14,13.98 80.30,14.64 82.39,15.44C84.50,16.25 86.59,17.15 88.59,18.21C90.60,19.25 92.56,20.45 94.41,21.76C96.26,23.08 98.06,24.53 99.75,26.07C101.43,27.63 103.02,29.30 104.53,31.04C106.03,32.80 107.44,34.65 108.74,36.57C110.06,38.48 111.29,40.49 112.41,42.56C113.52,44.65 114.57,46.81 115.45,49.03C116.33,51.27 117.12,53.58 117.70,55.94C118.27,58.30 118.71,60.76 118.91,63.19Z",
        ).toPath()
    }
    Canvas(modifier = modifier.size(size)) {
        val sx = this.size.width / 128f
        val sy = this.size.height / 128f
        scale(sx, sy, pivot = Offset.Zero) {
            drawPath(path, color = tint)
        }
    }
}

@Composable
fun ThemePreviewGraphic(
    mode: String,
    modifier: Modifier = Modifier,
) {
    Canvas(modifier = modifier.size(width = 64.dp, height = 44.dp)) {
        val s = this.size.width / 64f
        val cr = CornerRadius(8f * s, 8f * s)
        val rectSize = Size(62f * s, 42f * s)
        val rectTopLeft = Offset(1f * s, 1f * s)
        when (mode) {
            "light" -> {
                drawRoundRect(Color(0xFFFAF9F5), rectTopLeft, rectSize, cr)
                drawRoundRect(Color(0x24141413), rectTopLeft, rectSize, cr, style = Stroke(1.5f * s))
                drawRoundRect(Color(0xFF5E5D57), Offset(9f * s, 10f * s), Size(26f * s, 3.5f * s), CornerRadius(1.75f * s))
                drawRoundRect(Color(0xFFB4B2A9), Offset(9f * s, 17f * s), Size(18f * s, 3f * s), CornerRadius(1.5f * s))
                drawCircle(Color(0xFFC6613F), radius = 4.5f * s, center = Offset(49f * s, 31f * s))
            }
            "dark" -> {
                drawRoundRect(Color(0xFF141413), rectTopLeft, rectSize, cr)
                drawRoundRect(Color(0x1FFFFFFF), rectTopLeft, rectSize, cr, style = Stroke(1.5f * s))
                drawRoundRect(Color(0xFFA3A198), Offset(9f * s, 10f * s), Size(26f * s, 3.5f * s), CornerRadius(1.75f * s))
                drawRoundRect(Color(0xFF55534D), Offset(9f * s, 17f * s), Size(18f * s, 3f * s), CornerRadius(1.5f * s))
                drawCircle(Color(0xFFD97757), radius = 4.5f * s, center = Offset(49f * s, 31f * s))
            }
            else -> {
                drawRoundRect(Color(0xFFFAF9F5), rectTopLeft, rectSize, cr)
                val pathClip = Path().apply {
                    addRoundRect(RoundRect(Rect(rectTopLeft, rectSize), cr))
                }
                clipRect(left = 32f * s, top = 0f, right = 64f * s, bottom = 44f * s) {
                    drawPath(pathClip, color = Color(0xFF141413))
                }
                drawRoundRect(Color(0x24141413), rectTopLeft, rectSize, cr, style = Stroke(1.5f * s))
                drawRoundRect(Color(0xFF5E5D57), Offset(9f * s, 11f * s), Size(18f * s, 3.5f * s), CornerRadius(1.75f * s))
                drawRoundRect(Color(0xFFA3A198), Offset(37f * s, 11f * s), Size(18f * s, 3.5f * s), CornerRadius(1.75f * s))
                drawCircle(Color(0xFFD97757), radius = 4.5f * s, center = Offset(49f * s, 31f * s))
            }
        }
    }
}

@Composable
fun EmptyStateIllustration(
    kind: String,
    modifier: Modifier = Modifier,
) {
    val palette = KyokoTheme.palette
    val lineColor = palette.illustrationLine
    val fillColor = palette.illustrationFill
    val accent = palette.brandPebble
    val strokeSoft = palette.inkSubtle.copy(alpha = 0.45f)
    val tintSoft = palette.inkSubtle.copy(alpha = 0.25f)

    Canvas(modifier = modifier.size(width = 180.dp, height = 126.dp)) {
        val sx = size.width / 200f
        val sy = size.height / 140f
        val strokeW = 2.0f * sx
        val stroke = Stroke(width = strokeW, cap = StrokeCap.Round, join = StrokeJoin.Round)
        when (kind) {
            "library" -> {
                listOf(20f, 54f, 88f).forEachIndexed { idx, top ->
                    drawRoundRect(
                        color = fillColor,
                        topLeft = Offset(36f * sx, top * sy),
                        size = Size(128f * sx, 28f * sy),
                        cornerRadius = CornerRadius(10f * sx),
                    )
                    drawRoundRect(
                        color = lineColor,
                        topLeft = Offset(36f * sx, top * sy),
                        size = Size(128f * sx, 28f * sy),
                        cornerRadius = CornerRadius(10f * sx),
                        style = stroke,
                    )
                    val cy = (top + 14f) * sy
                    drawCircle(
                        color = if (idx == 0) accent else strokeSoft,
                        radius = 7f * sx,
                        center = Offset(53f * sx, cy),
                    )
                    val w1 = when (idx) {
                        0 -> 62f
                        1 -> 74f
                        else -> 52f
                    }
                    val w2 = when (idx) {
                        0 -> 38f
                        1 -> 30f
                        else -> 44f
                    }
                    drawRoundRect(tintSoft, Offset(68f * sx, (top + 8f) * sy), Size(w1 * sx, 4.5f * sy), CornerRadius(2.2f * sx))
                    drawRoundRect(tintSoft.copy(alpha = 0.16f), Offset(68f * sx, (top + 17f) * sy), Size(w2 * sx, 3.5f * sy), CornerRadius(1.8f * sx))
                }
            }
            "upload" -> {
                drawLine(accent, Offset(100f * sx, 38f * sy), Offset(100f * sx, 12f * sy), strokeWidth = 2.6f * sx, cap = StrokeCap.Round)
                val arrow = Path().apply {
                    moveTo(88.5f * sx, 23.5f * sy)
                    lineTo(100f * sx, 12f * sy)
                    lineTo(111.5f * sx, 23.5f * sy)
                }
                drawPath(arrow, accent, style = Stroke(2.6f * sx, cap = StrokeCap.Round, join = StrokeJoin.Round))
                val cube = Path().apply {
                    moveTo(100f * sx, 54f * sy)
                    lineTo(142f * sx, 73f * sy)
                    lineTo(142f * sx, 107f * sy)
                    lineTo(100f * sx, 126f * sy)
                    lineTo(58f * sx, 107f * sy)
                    lineTo(58f * sx, 73f * sy)
                    close()
                }
                drawPath(cube, fillColor)
                drawPath(cube, lineColor, style = stroke)
                drawLine(lineColor, Offset(58f * sx, 73f * sy), Offset(100f * sx, 92f * sy), strokeWidth = strokeW)
                drawLine(lineColor, Offset(142f * sx, 73f * sy), Offset(100f * sx, 92f * sy), strokeWidth = strokeW)
                drawLine(accent, Offset(100f * sx, 92f * sy), Offset(100f * sx, 126f * sy), strokeWidth = 2.2f * sx)
            }
            else -> {
                // Workstation empty desk + monitor + steaming mug
                drawLine(lineColor, Offset(16f * sx, 122f * sy), Offset(184f * sx, 122f * sy), strokeWidth = strokeW, cap = StrokeCap.Round)
                drawRoundRect(fillColor, Offset(46f * sx, 22f * sy), Size(108f * sx, 74f * sy), CornerRadius(10f * sx))
                drawRoundRect(lineColor, Offset(46f * sx, 22f * sy), Size(108f * sx, 74f * sy), CornerRadius(10f * sx), style = stroke)
                drawLine(lineColor, Offset(100f * sx, 96f * sy), Offset(100f * sx, 112f * sy), strokeWidth = strokeW)
                drawLine(lineColor, Offset(80f * sx, 112f * sy), Offset(120f * sx, 112f * sy), strokeWidth = strokeW, cap = StrokeCap.Round)
                drawRoundRect(accent, Offset(60f * sx, 37f * sy), Size(11f * sx, 11f * sy), CornerRadius(3.5f * sx))
                drawRoundRect(tintSoft, Offset(78f * sx, 40f * sy), Size(62f * sx, 4.5f * sy), CornerRadius(2.2f * sx))
                drawRoundRect(accent, Offset(78f * sx, 40f * sy), Size(38f * sx, 4.5f * sy), CornerRadius(2.2f * sx))
                drawRoundRect(tintSoft, Offset(60f * sx, 56f * sy), Size(11f * sx, 11f * sy), CornerRadius(3.5f * sx))
                drawRoundRect(tintSoft, Offset(78f * sx, 59f * sy), Size(62f * sx, 4.5f * sy), CornerRadius(2.2f * sx))
                drawRoundRect(tintSoft, Offset(60f * sx, 75f * sy), Size(11f * sx, 11f * sy), CornerRadius(3.5f * sx))
                drawRoundRect(tintSoft, Offset(78f * sx, 78f * sy), Size(62f * sx, 4.5f * sy), CornerRadius(2.2f * sx))
                drawRoundRect(fillColor, Offset(156f * sx, 100f * sy), Size(16f * sx, 22f * sy), CornerRadius(4.5f * sx))
                drawRoundRect(lineColor, Offset(156f * sx, 100f * sy), Size(16f * sx, 22f * sy), CornerRadius(4.5f * sx), style = stroke)
                drawLine(accent, Offset(160f * sx, 92f * sy), Offset(160f * sx, 84f * sy), strokeWidth = 2f * sx, cap = StrokeCap.Round, pathEffect = PathEffect.cornerPathEffect(4f))
                drawLine(accent, Offset(167f * sx, 92f * sy), Offset(167f * sx, 84f * sy), strokeWidth = 2f * sx, cap = StrokeCap.Round)
            }
        }
    }
}
