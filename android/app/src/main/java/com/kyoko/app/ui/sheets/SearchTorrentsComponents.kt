package com.kyoko.app.ui.sheets

import androidx.activity.compose.BackHandler
import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.scaleIn
import androidx.compose.animation.scaleOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.navigationBarsPadding
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.statusBarsPadding
import androidx.compose.foundation.layout.widthIn
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateMapOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalFocusManager
import androidx.compose.ui.platform.LocalSoftwareKeyboardController
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.kyoko.app.engine.CustomSearchSourceUi
import com.kyoko.app.engine.SearchResponseUi
import com.kyoko.app.engine.SearchResultUi
import com.kyoko.app.theme.KyokoMotion
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoMenuItem
import com.kyoko.app.ui.components.KyokoPopoverMenu
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.SearchEmptyIllustration
import com.kyoko.app.ui.components.SearchSkeletonList
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.ui.navigation.ClaudeSearchTopBar
import com.kyoko.app.util.Formatters
import kotlinx.coroutines.launch

internal val BuiltinIndexers = listOf(
    "all" to "All Sources",
    "apibay" to "APIBay",
    "knaben" to "Knaben",
    "torrentscsv" to "Torrents-CSV",
    "bitsearch" to "BitSearch",
    "solidtorrents" to "SolidTorrents",
    "yts" to "YTS Movies",
    "nyaa" to "Nyaa",
    "archive" to "Archive.org",
    "eztv" to "EZTV",
    "subsplease" to "SubsPlease",
    "tokyotosho" to "TokyoTosho",
    "distrowatch" to "DistroWatch",
    "linuxtracker" to "LinuxTracker",
)

internal val SeedersRangePresets = listOf(5, 10, 25, 50, 100, 250, 500, 1000)

internal val SuspiciousPatterns = Regex(
    """\.(exe|scr|bat|cmd|ps1|psm1|vbs|vbe|msi|msp|com|pif|hta|apk|apks|xapk|apkm|jar|js|jse|wsf|wsh|dll|reg|chm|cpl|scf|lnk|url|desktop|iso|img|dmg|appimage|deb|rpm|sh|elf|dex|py|rb|pl|php)$|\.(mp4|mkv|avi|pdf|jpg|jpeg|png|zip|mp3|flac|doc|docx)\.(exe|apk|scr|bat|cmd|ps1|vbs|msi|hta|jar|js|sh|lnk|iso)$""",
    RegexOption.IGNORE_CASE,
)

internal fun isSuspiciousResult(name: String): Boolean =
    SuspiciousPatterns.containsMatchIn(name.trim().trimEnd { it.isWhitespace() || it == '.' })

internal fun formatIndexerLabel(raw: String): String = when (raw.lowercase()) {
    "apibay" -> "APIBay"
    "archive" -> "Archive.org"
    "torrentscsv" -> "Torrents-CSV"
    "solidtorrents" -> "SolidTorrents"
    "yts" -> "YTS Movies"
    "subsplease" -> "SubsPlease"
    "tokyotosho" -> "TokyoTosho"
    "distrowatch" -> "DistroWatch"
    "linuxtracker" -> "LinuxTracker"
    "knaben" -> "Knaben"
    "bitsearch" -> "BitSearch"
    "nyaa" -> "Nyaa"
    "eztv" -> "EZTV"
    else -> raw
}

internal data class CachedSearchPage(
    val items: List<SearchResultUi>,
    val total: Int,
    val totalPages: Int,
    val moreAvailable: Boolean,
)

internal data class SearchBodySnapshot(
    val state: String,
    val filter: String,
    val page: Int,
    val items: List<SearchResultUi>,
    val errText: String,
)


internal fun base32BtihToHex(b32: String): String {
    val clean = b32.trim().uppercase()
    if (clean.length != 32) return ""
    val out = StringBuilder(40)
    var buffer = 0
    var bitsLeft = 0
    for (ch in clean) {
        val v = when (ch) {
            in 'A'..'Z' -> ch - 'A'
            in '2'..'7' -> 26 + (ch - '2')
            else -> return ""
        }
        buffer = (buffer shl 5) or v
        bitsLeft += 5
        while (bitsLeft >= 4) {
            bitsLeft -= 4
            val nibble = (buffer ushr bitsLeft) and 0xF
            out.append("0123456789abcdef"[nibble])
        }
    }
    return if (out.length == 40) out.toString() else ""
}

private val BtihExtractRegex = Regex("btih:([a-f0-9]{32,40}|[a-z2-7]{32})", RegexOption.IGNORE_CASE)
private val BtmhExtractRegex = Regex("btmh:(1220[a-f0-9]{64})", RegexOption.IGNORE_CASE)

internal fun extractNormalizedTorrentKeys(infoHash: String, magnet: String): Set<String> = buildSet {
    val rawIh = infoHash.trim().lowercase()
    if (rawIh.isNotEmpty()) {
        add(rawIh)
        if (rawIh.length == 32 && rawIh.all { it in 'a'..'z' || it in '2'..'7' }) {
            val hex = base32BtihToHex(rawIh)
            if (hex.isNotEmpty()) add(hex)
        }
    }
    val rawMag = magnet.trim().lowercase()
    if (rawMag.isNotEmpty()) {
        BtihExtractRegex.find(rawMag)?.groupValues?.getOrNull(1)?.let { btih ->
            val low = btih.lowercase()
            add(low)
            if (low.length == 32 && low.all { it in 'a'..'z' || it in '2'..'7' }) {
                val hex = base32BtihToHex(low)
                if (hex.isNotEmpty()) add(hex)
            }
        }
        BtmhExtractRegex.find(rawMag)?.groupValues?.getOrNull(1)?.let { btmh ->
            add(btmh.lowercase())
        }
        if (isEmpty() && rawMag.startsWith("magnet:")) {
            add(rawMag)
        }
    }
}

@Composable
internal fun EqualChip(
    label: String,
    active: Boolean,
    icon: KyokoIconName,
    onClick: () -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(36.dp)
            .clip(KyokoShapes.Pill)
            .background(if (active) palette.accentTint else palette.bgSurface)
            .clickable(
                interactionSource = remember { MutableInteractionSource() },
                indication = null,
                onClick = onClick,
            )
            .padding(horizontal = 10.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp, Alignment.CenterHorizontally),
    ) {
        Text(
            text = label,
            style = typo.caption.copy(fontWeight = FontWeight.SemiBold),
            color = if (active) palette.accent else palette.inkPrimary,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f, fill = false),
        )
        KyokoIcon(icon, size = 12.dp, tint = if (active) palette.accent else palette.inkSecondary)
    }
}
