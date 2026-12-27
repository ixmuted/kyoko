package com.kyoko.app.ui.screens.settings

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import android.content.ClipData
import android.content.ClipDescription
import android.content.ClipboardManager
import android.content.Context
import android.os.Build
import android.os.PersistableBundle
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import androidx.compose.ui.window.Dialog
import com.kyoko.app.engine.ActionOutcome
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.engine.TextOutcome
import com.kyoko.app.theme.KyokoShapes
import com.kyoko.app.theme.KyokoTheme
import com.kyoko.app.ui.components.KyokoConfirmDialog
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedControl
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.M3EToggleRow
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.VirusTotalHelper
import kotlinx.coroutines.launch

@Composable
fun SettingsSecurityPage(
    settings: AppSettingsUi,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
    onExportE2ee: suspend (passphrase: String) -> TextOutcome,
    onImportE2ee: suspend (vaultJson: String, passphrase: String) -> ActionOutcome,
    onExportPlainJson: suspend () -> String,
    onLoadLogs: suspend () -> List<String>,
    onResetSettings: () -> Unit,
    onClearDownloadedFiles: () -> Unit,
    onDeleteAllData: () -> Unit,
    onPanicWipe: () -> Unit,
    onNotifyToast: (String, Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var showE2eeExport by remember { mutableStateOf(false) }
    var showE2eeImport by remember { mutableStateOf(false) }
    var showPlainJsonConfirm by remember { mutableStateOf(false) }
    var showLogs by remember { mutableStateOf(false) }
    var logsList by remember { mutableStateOf<List<String>>(emptyList()) }
    var showResetConfirm by remember { mutableStateOf(false) }
    var showClearFilesConfirm by remember { mutableStateOf(false) }
    var showDeleteAllConfirm by remember { mutableStateOf(false) }
    var showPanicWipeConfirm by remember { mutableStateOf(false) }
    var showDisableSecurityConfirm by remember { mutableStateOf(false) }
    var virusTotalEnabled by remember { mutableStateOf(VirusTotalHelper.isEnabled(context)) }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESectionLabel("Privacy & Safety")
        M3ECardGroup {
            M3EToggleRow(
                title = "Safe Search & unsafe torrent filter",
                subtitle = "Hide inappropriate results and malware-lure torrents in search",
                checked = settings.safeSearch,
                onCheckedChange = { onUpdate(settings.copy(safeSearch = it), false) },
                icon = KyokoIconName.Globe,
                index = 0,
                count = 6,
            )
            M3ESegmentedItem(index = 1, count = 6) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Security protection level", style = typo.cardTitle, color = palette.inkPrimary)
                    Text(
                        text = when (settings.securityProtectionLevel.lowercase()) {
                            "off" -> "Disabled — malware auto-pause and extra download checks are off"
                            "strict" -> "Strict — also auto-pauses .exe/.apk/installers and encrypted ZIPs"
                            else -> "Normal (default) — blocks disguised executables, lures, and spoofing"
                        },
                        style = typo.caption,
                        color = if (settings.securityProtectionLevel.equals("off", ignoreCase = true)) palette.statusDanger else palette.inkMuted,
                    )
                    val levels = listOf("off", "normal", "strict")
                    val curIdx = levels.indexOf(settings.securityProtectionLevel.lowercase()).takeIf { it >= 0 } ?: 1
                    M3ESegmentedControl(
                        options = listOf("Off", "Normal", "Strict"),
                        selectedIndex = curIdx,
                        onSelect = { idx ->
                            when (levels[idx]) {
                                "off" -> {
                                    if (!settings.securityProtectionLevel.equals("off", ignoreCase = true)) {
                                        showDisableSecurityConfirm = true
                                    }
                                }
                                "strict" -> onUpdate(
                                    settings.copy(
                                        securityProtectionLevel = "strict",
                                        malwareGuard = true,
                                        malwareMagicScan = true,
                                    ),
                                    false,
                                )
                                else -> onUpdate(
                                    settings.copy(
                                        securityProtectionLevel = "normal",
                                        malwareGuard = true,
                                    ),
                                    false,
                                )
                            }
                        },
                    )
                }
            }
            M3EToggleRow(
                title = "Deep file check",
                subtitle = "Inspect file headers for hidden executables",
                checked = settings.malwareMagicScan && !settings.securityProtectionLevel.equals("off", ignoreCase = true),
                onCheckedChange = { enabled ->
                    when {
                        enabled && settings.securityProtectionLevel.equals("off", ignoreCase = true) -> {
                            onUpdate(
                                settings.copy(
                                    securityProtectionLevel = "normal",
                                    malwareGuard = true,
                                    malwareMagicScan = true,
                                ),
                                false,
                            )
                        }
                        !enabled && settings.securityProtectionLevel.equals("strict", ignoreCase = true) -> {
                            onUpdate(settings.copy(securityProtectionLevel = "normal", malwareMagicScan = false), false)
                        }
                        else -> {
                            onUpdate(settings.copy(malwareMagicScan = enabled), false)
                        }
                    }
                },
                icon = KyokoIconName.Shield,
                index = 2,
                count = 6,
            )
            M3EToggleRow(
                title = "VirusTotal hash check",
                subtitle = "1-tap hash lookup in file menus (never uploads files)",
                checked = virusTotalEnabled,
                onCheckedChange = { enabled ->
                    virusTotalEnabled = enabled
                    VirusTotalHelper.setEnabled(context, enabled)
                },
                icon = KyokoIconName.ShieldCheck,
                index = 3,
                count = 6,
            )
            M3EToggleRow(
                title = "Ephemeral mode",
                subtitle = "Don't save search history",
                checked = settings.ephemeralMode,
                onCheckedChange = { onUpdate(settings.copy(ephemeralMode = it), false) },
                icon = KyokoIconName.Lock,
                index = 4,
                count = 6,
            )
            M3EToggleRow(
                title = "Skip duplicates",
                subtitle = "Ignore magnets already in queue",
                checked = settings.dedupeDownloads,
                onCheckedChange = { onUpdate(settings.copy(dedupeDownloads = it), false) },
                icon = KyokoIconName.Filter,
                index = 5,
                count = 6,
            )
        }

        M3ESectionLabel("Backups & Logs")
        M3ECardGroup {
            M3EActionTile(
                title = "Export encrypted backup",
                subtitle = "Protect settings with a passphrase",
                icon = KyokoIconName.KeyRound,
                index = 0,
                count = 4,
                onClick = { showE2eeExport = true },
            )
            M3EActionTile(
                title = "Restore encrypted backup",
                subtitle = "Import a saved vault",
                icon = KyokoIconName.UploadDrop,
                index = 1,
                count = 4,
                onClick = { showE2eeImport = true },
            )
            M3EActionTile(
                title = "Copy settings JSON",
                subtitle = "Unencrypted backup (may include proxy credentials)",
                icon = KyokoIconName.Copy,
                index = 2,
                count = 4,
                onClick = { showPlainJsonConfirm = true },
            )
            M3EActionTile(
                title = "View logs",
                subtitle = "Recent diagnostic messages",
                icon = KyokoIconName.FileText,
                index = 3,
                count = 4,
                onClick = {
                    scope.launch {
                        logsList = onLoadLogs().takeLast(100)
                        showLogs = true
                    }
                },
            )
        }

        M3ESectionLabel("Danger Zone")
        M3ECardGroup {
            M3EActionTile(
                title = "Reset settings",
                subtitle = "Restore defaults; keep downloads",
                icon = KyokoIconName.Refresh,
                index = 0,
                count = 4,
                onClick = { showResetConfirm = true },
            )
            M3EActionTile(
                title = "Clear downloaded files",
                subtitle = "Delete stored files on disk; keep settings & history",
                icon = KyokoIconName.FolderOpen,
                danger = true,
                index = 1,
                count = 4,
                onClick = { showClearFilesConfirm = true },
            )
            M3EActionTile(
                title = "Delete all data",
                subtitle = "Clear history, searches, and records",
                icon = KyokoIconName.Trash,
                danger = true,
                index = 2,
                count = 4,
                onClick = { showDeleteAllConfirm = true },
            )
            M3EActionTile(
                title = "Wipe local traces",
                subtitle = "Immediately clear history, searches, and logs",
                icon = KyokoIconName.ShieldAlert,
                danger = true,
                index = 3,
                count = 4,
                onClick = { showPanicWipeConfirm = true },
            )
        }
    }

    if (showPlainJsonConfirm) {
        KyokoConfirmDialog(
            title = "Copy unencrypted backup?",
            body = "Plain settings JSON is not encrypted and may include proxy URLs, credentials, or feed URLs. Consider using \"Export encrypted backup\" instead.",
            confirmLabel = "Copy JSON",
            onDismiss = { showPlainJsonConfirm = false },
            onConfirm = {
                showPlainJsonConfirm = false
                scope.launch {
                    val raw = onExportPlainJson()
                    MediaExportHelper.copySensitiveToClipboard(context, "Kyoko settings backup", raw)
                    onNotifyToast("Settings copied", false)
                }
            },
        )
    }

    if (showE2eeExport) {
        var passphrase by remember { mutableStateOf("") }
        Dialog(onDismissRequest = { showE2eeExport = false }) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(KyokoShapes.ModalCard)
                    .background(palette.bgSheet)
                    .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text("Encrypt Vault Backup", style = typo.sheetTitle, color = palette.inkPrimary)
                M3ETextField(
                    value = passphrase,
                    onValueChange = { passphrase = it },
                    label = "Vault passphrase (12+ chars)",
                    placeholder = "Enter strong passphrase",
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    visualTransformation = PasswordVisualTransformation(),
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    M3EPillButton(text = "Cancel", onClick = { showE2eeExport = false }, modifier = Modifier.weight(1f))
                    M3EPillButton(
                        text = "Encrypt",
                        primary = true,
                        enabled = passphrase.length >= 12,
                        onClick = {
                            scope.launch {
                                val res = onExportE2ee(passphrase)
                                showE2eeExport = false
                                if (res.ok) {
                                    MediaExportHelper.copySensitiveToClipboard(context, "Kyoko encrypted vault", res.text)
                                    onNotifyToast("Encrypted backup copied", false)
                                } else {
                                    onNotifyToast(res.error ?: "Encryption failed", true)
                                }
                            }
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }

    if (showE2eeImport) {
        var vaultRaw by remember { mutableStateOf("") }
        var passphrase by remember { mutableStateOf("") }
        Dialog(onDismissRequest = { showE2eeImport = false }) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(KyokoShapes.ModalCard)
                    .background(palette.bgSheet)
                    .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text("Restore encrypted backup", style = typo.sheetTitle, color = palette.inkPrimary)
                M3ETextField(
                    value = vaultRaw,
                    onValueChange = { vaultRaw = it },
                    label = "Vault JSON",
                    placeholder = "Paste encrypted vault JSON",
                    singleLine = false,
                    minLines = 3,
                    maxLines = 6,
                )
                M3ETextField(
                    value = passphrase,
                    onValueChange = { passphrase = it },
                    label = "Passphrase",
                    placeholder = "Enter vault passphrase",
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    visualTransformation = PasswordVisualTransformation(),
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    M3EPillButton(text = "Cancel", onClick = { showE2eeImport = false }, modifier = Modifier.weight(1f))
                    M3EPillButton(
                        text = "Decrypt",
                        primary = true,
                        enabled = vaultRaw.isNotBlank() && passphrase.isNotEmpty(),
                        onClick = {
                            scope.launch {
                                val res = onImportE2ee(vaultRaw, passphrase)
                                showE2eeImport = false
                                onNotifyToast(
                                    res.message ?: res.error ?: "Vault processed",
                                    !res.ok,
                                )
                            }
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }

    if (showLogs) {
        Dialog(onDismissRequest = { showLogs = false }) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(KyokoShapes.ModalCard)
                    .background(palette.bgSheet)
                    .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text("Engine Logs", style = typo.sheetTitle, color = palette.inkPrimary)
                LazyColumn(
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(max = 320.dp)
                        .clip(KyokoShapes.ModalCard)
                        .background(palette.bgSurface),
                    contentPadding = PaddingValues(12.dp),
                    verticalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    if (logsList.isEmpty()) {
                        item { Text("No log messages recorded yet.", style = typo.monoCode, color = palette.inkMuted) }
                    } else {
                        items(logsList) { line ->
                            Text(line, style = typo.monoCode, color = palette.inkSecondary)
                        }
                    }
                }
                M3EPillButton(text = "Close", primary = true, onClick = { showLogs = false }, modifier = Modifier.fillMaxWidth())
            }
        }
    }

    if (showDisableSecurityConfirm) {
        KyokoConfirmDialog(
            title = "Disable security protection?",
            body = "This turns off real-time malware scanning, executable download hardening, and extra safety checks. Only disable protection if you trust every torrent you download.",
            confirmLabel = "Disable",
            danger = true,
            onDismiss = { showDisableSecurityConfirm = false },
            onConfirm = {
                showDisableSecurityConfirm = false
                onUpdate(
                    settings.copy(
                        securityProtectionLevel = "off",
                        malwareGuard = false,
                        malwareMagicScan = false,
                    ),
                    false,
                )
            },
        )
    }

    if (showResetConfirm) {
        KyokoConfirmDialog(
            title = "Reset Settings",
            body = "Restore Kyoko preferences to factory defaults? Your downloads on disk will remain untouched.",
            confirmLabel = "Reset",
            onDismiss = { showResetConfirm = false },
            onConfirm = {
                showResetConfirm = false
                onResetSettings()
            },
        )
    }
    if (showClearFilesConfirm) {
        KyokoConfirmDialog(
            title = "Clear Downloaded Files",
            body = "Permanently delete all stored files inside your Kyoko downloads folder? Your app settings and library history will remain intact.",
            confirmLabel = "Clear files",
            danger = true,
            requiredTypeWord = "DELETE",
            onDismiss = { showClearFilesConfirm = false },
            onConfirm = {
                showClearFilesConfirm = false
                onClearDownloadedFiles()
            },
        )
    }
    if (showDeleteAllConfirm) {
        KyokoConfirmDialog(
            title = "Delete All User Data",
            body = "This removes library history, search queries, and created torrent metadata.",
            confirmLabel = "Delete all",
            danger = true,
            requiredTypeWord = "DELETE",
            onDismiss = { showDeleteAllConfirm = false },
            onConfirm = {
                showDeleteAllConfirm = false
                onDeleteAllData()
            },
        )
    }
    if (showPanicWipeConfirm) {
        KyokoConfirmDialog(
            title = "Panic Wipe Local Traces",
            body = "Immediately removes local history, searches, uploads metadata, temporary caches, and log files.",
            confirmLabel = "Wipe traces",
            danger = true,
            requiredTypeWord = "WIPE",
            onDismiss = { showPanicWipeConfirm = false },
            onConfirm = {
                showPanicWipeConfirm = false
                onPanicWipe()
            },
        )
    }
}
