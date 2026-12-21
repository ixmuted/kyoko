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
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.text.AnnotatedString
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
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.M3EToggleRow
import com.kyoko.app.ui.icons.KyokoIconName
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
    onDeleteAllData: () -> Unit,
    onPanicWipe: () -> Unit,
    onNotifyToast: (String, Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val clipboard = LocalClipboardManager.current
    val scope = rememberCoroutineScope()

    var showE2eeExport by remember { mutableStateOf(false) }
    var showE2eeImport by remember { mutableStateOf(false) }
    var showLogs by remember { mutableStateOf(false) }
    var logsList by remember { mutableStateOf<List<String>>(emptyList()) }
    var showResetConfirm by remember { mutableStateOf(false) }
    var showDeleteAllConfirm by remember { mutableStateOf(false) }
    var showPanicWipeConfirm by remember { mutableStateOf(false) }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESectionLabel("Privacy & Threat Defense")
        M3ECardGroup {
            M3EToggleRow(
                title = "Ephemeral session mode",
                subtitle = "Disables search history persistence",
                checked = settings.ephemeralMode,
                onCheckedChange = { onUpdate(settings.copy(ephemeralMode = it), false) },
                icon = KyokoIconName.Lock,
                index = 0,
                count = 4,
            )
            M3EToggleRow(
                title = "Deduplicate downloads",
                subtitle = "Skips magnets or hashes already active in workstation",
                checked = settings.dedupeDownloads,
                onCheckedChange = { onUpdate(settings.copy(dedupeDownloads = it), false) },
                icon = KyokoIconName.Filter,
                index = 1,
                count = 4,
            )
            M3EToggleRow(
                title = "Malware extension guard",
                subtitle = "Flags risky executables and double extensions",
                checked = settings.malwareGuard,
                onCheckedChange = { onUpdate(settings.copy(malwareGuard = it), false) },
                icon = KyokoIconName.Shield,
                index = 2,
                count = 4,
            )
            M3EToggleRow(
                title = "Binary magic-byte scanner",
                subtitle = "Inspects MZ/ELF/Mach-O headers inside payload inspector",
                checked = settings.malwareMagicScan,
                onCheckedChange = { onUpdate(settings.copy(malwareMagicScan = it), false) },
                icon = KyokoIconName.ShieldCheck,
                index = 3,
                count = 4,
            )
        }

        M3ESectionLabel("Encrypted Backups & Diagnostics")
        M3ECardGroup {
            M3EActionTile(
                title = "Export encrypted vault (AES-256-GCM)",
                subtitle = "PBKDF2-SHA512 passphrase-protected settings backup",
                icon = KyokoIconName.KeyRound,
                index = 0,
                count = 4,
                onClick = { showE2eeExport = true },
            )
            M3EActionTile(
                title = "Restore encrypted vault",
                subtitle = "Decrypt a saved Kyoko E2EE vault backup",
                icon = KyokoIconName.UploadDrop,
                index = 1,
                count = 4,
                onClick = { showE2eeImport = true },
            )
            M3EActionTile(
                title = "Copy JSON settings backup",
                subtitle = "Copies portable settings config to clipboard",
                icon = KyokoIconName.Copy,
                index = 2,
                count = 4,
                onClick = {
                    scope.launch {
                        val raw = onExportPlainJson()
                        clipboard.setText(AnnotatedString(raw))
                        onNotifyToast("Settings JSON copied to clipboard", false)
                    }
                },
            )
            M3EActionTile(
                title = "View engine logs",
                subtitle = "Live ring-buffer diagnostics",
                icon = KyokoIconName.FileText,
                index = 3,
                count = 4,
                onClick = {
                    scope.launch {
                        logsList = onLoadLogs()
                        showLogs = true
                    }
                },
            )
        }

        M3ESectionLabel("Danger Zone")
        M3ECardGroup {
            M3EActionTile(
                title = "Reset settings to defaults",
                subtitle = "Restores theme, typography, limits, and tracker config",
                icon = KyokoIconName.Refresh,
                index = 0,
                count = 3,
                onClick = { showResetConfirm = true },
            )
            M3EActionTile(
                title = "Delete all user data",
                subtitle = "Clears library history, search history, and published records",
                icon = KyokoIconName.Trash,
                danger = true,
                index = 1,
                count = 3,
                onClick = { showDeleteAllConfirm = true },
            )
            M3EActionTile(
                title = "Panic wipe traces",
                subtitle = "Immediately purges history, search queries, and engine logs",
                icon = KyokoIconName.ShieldAlert,
                danger = true,
                index = 2,
                count = 3,
                onClick = { showPanicWipeConfirm = true },
            )
        }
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
                    label = "Vault passphrase (6+ chars)",
                    placeholder = "Enter strong passphrase",
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    M3EPillButton(text = "Cancel", onClick = { showE2eeExport = false }, modifier = Modifier.weight(1f))
                    M3EPillButton(
                        text = "Encrypt & Copy",
                        primary = true,
                        enabled = passphrase.length >= 6,
                        onClick = {
                            scope.launch {
                                val res = onExportE2ee(passphrase)
                                showE2eeExport = false
                                if (res.ok) {
                                    clipboard.setText(AnnotatedString(res.text))
                                    onNotifyToast("Encrypted E2EE vault copied", false)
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
                Text("Restore E2EE Vault", style = typo.sheetTitle, color = palette.inkPrimary)
                M3ETextField(
                    value = vaultRaw,
                    onValueChange = { vaultRaw = it },
                    label = "Vault JSON",
                    singleLine = false,
                    minLines = 3,
                )
                M3ETextField(
                    value = passphrase,
                    onValueChange = { passphrase = it },
                    label = "Passphrase",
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
            body = "Immediately removes local history, searches, uploads metadata, and log files.",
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
