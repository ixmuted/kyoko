package com.kyoko.app.ui.screens.settings

import android.content.Intent
import android.net.Uri
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.itemsIndexed
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.util.ReleaseInfo
import com.kyoko.app.util.UpdateChecker

@Composable
fun SettingsInfoPage() {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    var sectionIdx by remember { mutableIntStateOf(0) }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESegmentedControl(
            options = listOf("Terms", "Privacy", "Security"),
            selectedIndex = sectionIdx,
            onSelect = { sectionIdx = it },
        )

        val entries = when (sectionIdx) {
            0 -> listOf(
                "Local P2P Client" to "Kyoko Native runs an embedded Rust BitTorrent session locally on your device. No central tracker proxy, account, or telemetry is required.",
                "Permitted Content" to "You are solely responsible for ensuring every magnet, .torrent file, or RSS feed you transfer complies with applicable laws.",
                "Open Source" to "Powered by Rust librqbit, UniFFI, and Jetpack Compose Material 3 Expressive.",
            )
            1 -> listOf(
                "Zero Analytics" to "Kyoko never collects device identifiers, crash analytics, or transfer histories.",
                "Optional Ephemeral Mode" to "Enable Ephemeral mode under Security to keep search queries out of local storage.",
                "Local Storage Only" to "Queue state, fastresume metadata, and encrypted vault exports remain inside your app sandbox or chosen download folder.",
            )
            else -> listOf(
                "AES-256-GCM Backups" to "Encrypted backup vaults use PBKDF2-HMAC-SHA512 (200,000 iterations) with authenticated AAD verification.",
                "SSRF & Safe Extraction" to "Custom RSS/JSON indexers validate target hosts against private network ranges and zip bundles enforce path-jail boundaries.",
                "Payload Guard" to "Inspector Security runs header magic-byte checks (PE/ELF/Mach-O/scripts) and computes verifiable SHA-512 checksums.",
            )
        }

        M3ECardGroup {
            entries.forEachIndexed { idx, (head, body) ->
                M3ESegmentedItem(index = idx, count = entries.size) {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(head, style = typo.cardTitle, color = palette.inkPrimary)
                        Text(body, style = typo.body, color = palette.inkSecondary)
                    }
                }
            }
        }
    }
}

@Composable
fun UpdatesDialog(
    visible: Boolean,
    currentVersion: String,
    onDismiss: () -> Unit,
) {
    if (!visible) return
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current

    var loading by remember { mutableStateOf(true) }
    var releases by remember { mutableStateOf<List<ReleaseInfo>>(emptyList()) }
    var hasUpdate by remember { mutableStateOf(false) }
    var errorMsg by remember { mutableStateOf<String?>(null) }

    LaunchedEffect(visible) {
        if (visible) {
            loading = true
            errorMsg = null
            UpdateChecker.fetchReleases(currentVersion)
                .onSuccess { (list, upd) ->
                    releases = list
                    hasUpdate = upd
                }
                .onFailure { errorMsg = it.message ?: "Unable to fetch GitHub releases" }
            loading = false
        }
    }

    Dialog(onDismissRequest = onDismiss) {
        Column(
            modifier = Modifier
                .fillMaxWidth()
                .clip(KyokoShapes.ModalCard)
                .background(palette.bgSheet)
                .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                .padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp),
        ) {
            Text("Software Updates", style = typo.sheetTitle, color = palette.inkPrimary)
            Text(
                text = when {
                    loading -> "Checking GitHub releases..."
                    errorMsg != null -> errorMsg!!
                    hasUpdate -> "Update available (${releases.firstOrNull()?.tag})"
                    else -> "You're up to date (v$currentVersion)"
                },
                style = typo.bodyMedium,
                color = if (hasUpdate) palette.brandPebble else palette.inkSecondary,
            )

            if (loading) {
                Row(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 18.dp),
                    horizontalArrangement = Arrangement.Center,
                ) {
                    CircularProgressIndicator(color = palette.brandPebble, modifier = Modifier.size(26.dp), strokeWidth = 2.dp)
                }
            } else if (releases.isNotEmpty()) {
                LazyColumn(
                    modifier = Modifier.fillMaxWidth().heightIn(max = 280.dp),
                    verticalArrangement = Arrangement.spacedBy(KyokoShapes.CardGroupGap),
                ) {
                    itemsIndexed(releases) { idx, rel ->
                        M3ESegmentedItem(index = idx, count = releases.size) {
                            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Row(
                                    modifier = Modifier.fillMaxWidth(),
                                    horizontalArrangement = Arrangement.SpaceBetween,
                                ) {
                                    Text(rel.name, style = typo.cardTitle, color = palette.inkPrimary)
                                    Text(rel.publishedAt, style = typo.monoMetric, color = palette.inkMuted)
                                }
                                if (rel.notes.isNotBlank()) {
                                    Text(rel.notes.take(180), style = typo.caption, color = palette.inkSecondary)
                                }
                            }
                        }
                    }
                }
            }

            Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                val topRelease = releases.firstOrNull()
                if (topRelease != null) {
                    M3EPillButton(
                        text = if (topRelease.apkDownloadUrl != null) "Download APK" else "Open Releases",
                        onClick = {
                            val target = topRelease.apkDownloadUrl ?: topRelease.htmlUrl
                            runCatching {
                                context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(target)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
                            }
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
                M3EPillButton(text = "Done", primary = true, onClick = onDismiss, modifier = Modifier.weight(1f))
            }
        }
    }
}
