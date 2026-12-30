package com.kyoko.app.ui.screens.settings

import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.heightIn
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import android.net.Uri
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.runtime.DisposableEffect
import androidx.compose.ui.Alignment
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.text.style.TextOverflow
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
import com.kyoko.app.ui.icons.KyokoIcon
import com.kyoko.app.ui.icons.KyokoIconName
import com.kyoko.app.util.KyokoVaultVerifier
import com.kyoko.app.util.LogHygiene
import com.kyoko.app.util.MediaExportHelper
import com.kyoko.app.util.ApiKeyValidator
import com.kyoko.app.util.VirusTotalHelper
import java.io.ByteArrayOutputStream
import java.io.InputStream
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

internal const val MAX_VAULT_JSON_BYTES = 1_048_576
internal const val DEFAULT_VAULT_FILENAME = "kyoko-backup.enc.json"

internal fun readBoundedVaultJson(input: InputStream, maxBytes: Int = MAX_VAULT_JSON_BYTES): String {
    val out = ByteArrayOutputStream()
    val buffer = ByteArray(8 * 1024)
    var total = 0
    while (true) {
        val n = input.read(buffer)
        if (n < 0) break
        if (n == 0) continue
        if (n > maxBytes - total) {
            throw IllegalArgumentException("Backup file exceeds the 1 MB size limit.")
        }
        total += n
        out.write(buffer, 0, n)
    }
    val text = out.toString(Charsets.UTF_8.name())
    if (text.isBlank()) {
        throw IllegalArgumentException("Selected backup file is empty.")
    }
    return text
}

@Composable
fun SettingsSecurityPage(
    settings: AppSettingsUi,
    advancedMode: Boolean = false,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
    onExportE2ee: suspend (passphrase: String) -> TextOutcome,
    onImportE2ee: suspend (vaultJson: String, passphrase: String) -> ActionOutcome,
    onExportPlainJson: suspend () -> String,
    onLoadLogs: suspend () -> List<String>,
    onResetSettings: () -> Unit,
    onClearDownloadedFiles: () -> Unit,
    onDeleteAllData: () -> Unit,
    onPanicWipe: () -> Unit,
    onVerifyThreatApiKey: suspend (provider: String, apiKey: String) -> ActionOutcome = { provider, apiKey ->
        val res = when (provider.lowercase()) {
            "virustotal" -> ApiKeyValidator.verifyVirusTotal(apiKey, settings)
            else -> ApiKeyValidator.verifyMalwareBazaar(apiKey, settings)
        }
        ActionOutcome(ok = res.ok, message = if (res.ok) res.message else null, error = if (!res.ok) res.message else null)
    },
    onNotifyToast: (String, Boolean) -> Unit,
) {
    val palette = KyokoTheme.palette
    val typo = KyokoTheme.typo
    val context = LocalContext.current
    val scope = rememberCoroutineScope()

    var showE2eeExport by remember { mutableStateOf(false) }
    var showE2eeImport by remember { mutableStateOf(false) }
    var pendingExportVault by remember { mutableStateOf<String?>(null) }
    var exportBusy by remember { mutableStateOf(false) }
    var pendingImportVault by remember { mutableStateOf<String?>(null) }
    var pendingImportName by remember { mutableStateOf("") }
    var pendingImportBadge by remember { mutableStateOf("") }
    var importError by remember { mutableStateOf<String?>(null) }
    var importBusy by remember { mutableStateOf(false) }
    var showPlainJsonConfirm by remember { mutableStateOf(false) }
    var showLogs by remember { mutableStateOf(false) }
    var logsList by remember { mutableStateOf<List<String>>(emptyList()) }
    var showResetConfirm by remember { mutableStateOf(false) }
    var showClearFilesConfirm by remember { mutableStateOf(false) }
    var showDeleteAllConfirm by remember { mutableStateOf(false) }
    var showPanicWipeConfirm by remember { mutableStateOf(false) }
    var showDisableSecurityConfirm by remember { mutableStateOf(false) }
    var virusTotalEnabled by remember { mutableStateOf(VirusTotalHelper.isEnabled(context)) }
    var vtKeyDraft by remember(settings.virustotalApiKey) { mutableStateOf(settings.virustotalApiKey) }
    var mbKeyDraft by remember(settings.malwarebazaarApiKey) { mutableStateOf(settings.malwarebazaarApiKey) }
    var blockedExtsDraft by remember(settings.blockedExtensions) { mutableStateOf(settings.blockedExtensions) }
    var keysVerifying by remember { mutableStateOf(false) }
    var keysError by remember { mutableStateOf<String?>(null) }

    fun clearPendingImport() {
        pendingImportVault = null
        pendingImportName = ""
        pendingImportBadge = ""
        importError = null
        importBusy = false
        showE2eeImport = false
    }

    DisposableEffect(Unit) {
        onDispose {
            pendingExportVault = null
            pendingImportVault = null
            pendingImportName = ""
        }
    }

    val exportLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.CreateDocument("application/json"),
    ) { uri: Uri? ->
        val vaultPayload = pendingExportVault
        pendingExportVault = null
        if (uri == null || vaultPayload == null) return@rememberLauncherForActivityResult
        scope.launch {
            val writeErr = withContext(Dispatchers.IO) {
                runCatching {
                    val stream = context.contentResolver.openOutputStream(uri, "wt")
                        ?: error("Could not open destination file.")
                    stream.use { out ->
                        out.write(vaultPayload.toByteArray(Charsets.UTF_8))
                        out.flush()
                    }
                }.exceptionOrNull()
            }
            if (writeErr == null) {
                onNotifyToast("Encrypted backup saved", false)
            } else {
                onNotifyToast(
                    LogHygiene.sanitize(writeErr.message).ifBlank { "Failed saving backup file" },
                    true,
                )
            }
        }
    }

    val importLauncher = rememberLauncherForActivityResult(
        contract = ActivityResultContracts.OpenDocument(),
    ) { uri: Uri? ->
        if (uri == null) return@rememberLauncherForActivityResult
        scope.launch {
            val loaded = withContext(Dispatchers.IO) {
                runCatching {
                    val name = MediaExportHelper.displayName(context, uri)
                        ?: uri.lastPathSegment?.substringAfterLast('/')
                        ?: DEFAULT_VAULT_FILENAME
                    val stream = context.contentResolver.openInputStream(uri)
                        ?: error("Could not open selected backup file.")
                    val text = stream.use { readBoundedVaultJson(it, MAX_VAULT_JSON_BYTES) }
                    name to text
                }
            }
            loaded.onSuccess { (name, text) ->
                val verified = withContext(Dispatchers.Default) {
                    KyokoVaultVerifier.verify(name, text)
                }
                if (!verified.ok) {
                    clearPendingImport()
                    onNotifyToast(verified.error.ifBlank { "Not a genuine Kyoko backup file" }, true)
                } else {
                    pendingImportName = name
                    pendingImportVault = text
                    pendingImportBadge = verified.badge
                    importError = null
                    showE2eeImport = true
                }
            }.onFailure { err ->
                clearPendingImport()
                onNotifyToast(
                    LogHygiene.sanitize(err.message).ifBlank { "Failed reading backup file" },
                    true,
                )
            }
        }
    }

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
                count = 7,
            )
            M3ESegmentedItem(index = 1, count = 7) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Text("Security protection level", style = typo.cardTitle, color = palette.inkPrimary)
                    Text(
                        text = when (settings.securityProtectionLevel.lowercase()) {
                            "off" -> "Warning: scanning and malware auto-pause are disabled"
                            "strict" -> "Strict (offline): also flags installers, password archives, and lower-entropy anomalies"
                            else -> "Normal (default, offline): catches disguised binaries, APK risks, macros, PDF exploits, scripts, and zip bombs"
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
                                        deepContentScan = true,
                                    ),
                                    false,
                                )
                                else -> {
                                    val fromOff = settings.securityProtectionLevel.equals("off", ignoreCase = true)
                                    onUpdate(
                                        settings.copy(
                                            securityProtectionLevel = "normal",
                                            malwareGuard = true,
                                            malwareMagicScan = if (fromOff) true else settings.malwareMagicScan,
                                            deepContentScan = if (fromOff) true else settings.deepContentScan,
                                        ),
                                        false,
                                    )
                                }
                            }
                        },
                    )
                }
            }
            M3EToggleRow(
                title = "Deep header (magic-byte) inspection",
                subtitle = "Detect disguised executables hidden behind media or document extensions offline",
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
                count = 7,
            )
            M3EToggleRow(
                title = "Deep offline structure scan",
                subtitle = "Inspect PE sections/imports, APK permissions, Office macros, PDFs, scripts, RAR/7z/TAR & nested archives",
                checked = settings.deepContentScan && !settings.securityProtectionLevel.equals("off", ignoreCase = true),
                onCheckedChange = { enabled ->
                    when {
                        enabled && settings.securityProtectionLevel.equals("off", ignoreCase = true) -> {
                            onUpdate(
                                settings.copy(
                                    securityProtectionLevel = "normal",
                                    malwareGuard = true,
                                    deepContentScan = true,
                                ),
                                false,
                            )
                        }
                        !enabled && settings.securityProtectionLevel.equals("strict", ignoreCase = true) -> {
                            onUpdate(settings.copy(securityProtectionLevel = "normal", deepContentScan = false), false)
                        }
                        else -> {
                            onUpdate(settings.copy(deepContentScan = enabled), false)
                        }
                    }
                },
                icon = KyokoIconName.ShieldCheck,
                index = 3,
                count = 7,
            )
            M3EToggleRow(
                title = "VirusTotal hash check",
                subtitle = "1-tap SHA-256 browser link in Actions & Safety and file menus (never uploads files)",
                checked = virusTotalEnabled,
                onCheckedChange = { enabled ->
                    virusTotalEnabled = enabled
                    VirusTotalHelper.setEnabled(context, enabled)
                },
                icon = KyokoIconName.ShieldCheck,
                index = 4,
                count = 7,
            )
            M3EToggleRow(
                title = "Ephemeral mode",
                subtitle = "Keep searches, logs, and session traces in memory only, and redact names in notifications and widgets",
                checked = settings.ephemeralMode,
                onCheckedChange = { onUpdate(settings.copy(ephemeralMode = it), false) },
                icon = KyokoIconName.Lock,
                index = 5,
                count = 7,
            )
            M3EToggleRow(
                title = "Skip duplicates",
                subtitle = "Ignore magnets already in queue",
                checked = settings.dedupeDownloads,
                onCheckedChange = { onUpdate(settings.copy(dedupeDownloads = it), false) },
                icon = KyokoIconName.Filter,
                index = 6,
                count = 7,
            )
        }

        if (advancedMode) {
            M3ESectionLabel("Advanced Online Hash Reputation")
            M3ECardGroup {
                M3EToggleRow(
                    title = "Online hash-only reputation lookup",
                    subtitle = "Off by default. Sends only SHA-256 hashes to CIRCL Hashlookup, and VirusTotal/MalwareBazaar if you add keys. Auto-disabled in Anonymous or Kill Switch mode.",
                    checked = settings.onlineHashReputation,
                    onCheckedChange = { onUpdate(settings.copy(onlineHashReputation = it), false) },
                    icon = KyokoIconName.Globe,
                    index = 0,
                    count = 3,
                )
                M3ESegmentedItem(index = 1, count = 3) {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        M3ETextField(
                            value = vtKeyDraft,
                            onValueChange = {
                                vtKeyDraft = it
                                keysError = null
                            },
                            label = "VirusTotal API key (optional)",
                            placeholder = "Paste virustotal.com API key",
                            visualTransformation = PasswordVisualTransformation(),
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                        )
                        M3ETextField(
                            value = mbKeyDraft,
                            onValueChange = {
                                mbKeyDraft = it
                                keysError = null
                            },
                            label = "MalwareBazaar Auth-Key (optional)",
                            placeholder = "Paste abuse.ch Auth-Key",
                            visualTransformation = PasswordVisualTransformation(),
                            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                        )
                        keysError?.let { err ->
                            Text(
                                text = err,
                                style = typo.caption,
                                color = palette.statusDanger,
                            )
                        }
                        val keysDirty = vtKeyDraft.trim() != settings.virustotalApiKey ||
                            mbKeyDraft.trim() != settings.malwarebazaarApiKey
                        M3EPillButton(
                            text = if (keysVerifying) "Verifying…" else "Verify & Save keys",
                            primary = true,
                            compact = true,
                            enabled = keysDirty && !keysVerifying,
                            onClick = {
                                val vt = vtKeyDraft.trim()
                                val mb = mbKeyDraft.trim()
                                if (vt.length > 256 || mb.length > 256 || vt.any { it.code < 33 || it.code > 126 } || mb.any { it.code < 33 || it.code > 126 }) {
                                    keysError = "API keys cannot contain spaces or control characters (max 256 chars)."
                                    onNotifyToast(keysError!!, true)
                                    return@M3EPillButton
                                }
                                keysError = null
                                keysVerifying = true
                                scope.launch {
                                    val vtChanged = vt != settings.virustotalApiKey
                                    val mbChanged = mb != settings.malwarebazaarApiKey
                                    if (vtChanged && vt.isNotEmpty()) {
                                        val vr = onVerifyThreatApiKey("virustotal", vt)
                                        if (!vr.ok) {
                                            keysVerifying = false
                                            val errMsg = vr.error ?: vr.message ?: "VirusTotal key verification failed."
                                            keysError = errMsg
                                            onNotifyToast(errMsg, true)
                                            return@launch
                                        }
                                    }
                                    if (mbChanged && mb.isNotEmpty()) {
                                        val mr = onVerifyThreatApiKey("malwarebazaar", mb)
                                        if (!mr.ok) {
                                            keysVerifying = false
                                            val errMsg = mr.error ?: mr.message ?: "MalwareBazaar key verification failed."
                                            keysError = errMsg
                                            onNotifyToast(errMsg, true)
                                            return@launch
                                        }
                                    }
                                    keysVerifying = false
                                    onUpdate(
                                        settings.copy(
                                            virustotalApiKey = vt,
                                            malwarebazaarApiKey = mb,
                                        ),
                                        false,
                                    )
                                    val verifiedMsg = if (vt.isNotEmpty() || mb.isNotEmpty()) {
                                        "API keys verified and saved"
                                    } else {
                                        "API keys cleared"
                                    }
                                    onNotifyToast(verifiedMsg, false)
                                }
                            },
                        )
                    }
                }
                M3ESegmentedItem(index = 2, count = 3) {
                    Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                        M3ETextField(
                            value = blockedExtsDraft,
                            onValueChange = { blockedExtsDraft = it },
                            label = "Extra flagged extensions (optional)",
                            placeholder = ".exe,.bat,.ps1,.lnk",
                        )
                        val extsDirty = blockedExtsDraft.trim() != settings.blockedExtensions
                        M3EPillButton(
                            text = "Save extensions",
                            primary = false,
                            compact = true,
                            enabled = extsDirty,
                            onClick = {
                                val cleaned = blockedExtsDraft.trim()
                                onUpdate(settings.copy(blockedExtensions = cleaned), false)
                                onNotifyToast(
                                    if (cleaned.isEmpty()) "Custom flagged extensions cleared" else "Flagged extensions updated",
                                    false,
                                )
                            },
                        )
                    }
                }
            }
        }

        M3ESectionLabel("Backups & Logs")
        M3ECardGroup {
            M3EActionTile(
                title = "Export encrypted backup",
                subtitle = "Save settings, history & uploads to an encrypted file",
                icon = KyokoIconName.KeyRound,
                index = 0,
                count = 4,
                onClick = { showE2eeExport = true },
            )
            M3EActionTile(
                title = "Restore encrypted backup",
                subtitle = "Import an encrypted backup file",
                icon = KyokoIconName.UploadDrop,
                index = 1,
                count = 4,
                onClick = {
                    runCatching {
                        importLauncher.launch(arrayOf("application/json"))
                    }.onFailure { err ->
                        onNotifyToast(
                            LogHygiene.sanitize(err.message).ifBlank { "Unable to open file picker" },
                            true,
                        )
                    }
                },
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
        Dialog(onDismissRequest = { if (!exportBusy) { passphrase = ""; showE2eeExport = false } }) {
            Column(
                modifier = Modifier
                    .fillMaxWidth()
                    .clip(KyokoShapes.ModalCard)
                    .background(palette.bgSheet)
                    .border(1.dp, palette.borderSubtle, KyokoShapes.ModalCard)
                    .padding(20.dp),
                verticalArrangement = Arrangement.spacedBy(12.dp),
            ) {
                Text("Export encrypted backup", style = typo.sheetTitle, color = palette.inkPrimary)
                Text(
                    text = "Includes settings, transfer history, and upload records. Choose where to save the encrypted file.",
                    style = typo.caption,
                    color = palette.inkMuted,
                )
                M3ETextField(
                    value = passphrase,
                    onValueChange = { if (!exportBusy) passphrase = it },
                    label = "Vault passphrase (12+ chars)",
                    placeholder = "Enter strong passphrase",
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    visualTransformation = PasswordVisualTransformation(),
                )
                if (passphrase.isNotEmpty() && passphrase.length < 12) {
                    Text(
                        text = "${passphrase.length} / 12 characters minimum",
                        style = typo.caption,
                        color = palette.inkMuted,
                        modifier = Modifier.padding(start = 4.dp),
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    M3EPillButton(
                        text = "Cancel",
                        enabled = !exportBusy,
                        onClick = {
                            passphrase = ""
                            pendingExportVault = null
                            showE2eeExport = false
                        },
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = if (exportBusy) "Encrypting..." else "Encrypt",
                        primary = true,
                        enabled = !exportBusy && passphrase.length >= 12,
                        onClick = {
                            if (exportBusy) return@M3EPillButton
                            val pass = passphrase
                            exportBusy = true
                            scope.launch {
                                val res = try {
                                    runCatching { onExportE2ee(pass) }
                                        .getOrElse { TextOutcome(ok = false, error = it.message ?: "Encryption failed") }
                                } finally {
                                    passphrase = ""
                                    exportBusy = false
                                }
                                showE2eeExport = false
                                if (res.ok) {
                                    pendingExportVault = res.text
                                    runCatching {
                                        exportLauncher.launch(DEFAULT_VAULT_FILENAME)
                                    }.onFailure { err ->
                                        pendingExportVault = null
                                        onNotifyToast(
                                            LogHygiene.sanitize(err.message).ifBlank { "Unable to open file picker" },
                                            true,
                                        )
                                    }
                                } else {
                                    pendingExportVault = null
                                    onNotifyToast(
                                        LogHygiene.sanitize(res.error).ifBlank { "Encryption failed" },
                                        true,
                                    )
                                }
                            }
                        },
                        modifier = Modifier.weight(1f),
                    )
                }
            }
        }
    }

    if (showE2eeImport && pendingImportVault != null) {
        var passphrase by remember { mutableStateOf("") }
        Dialog(onDismissRequest = { if (!importBusy) { passphrase = ""; clearPendingImport() } }) {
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
                Text(
                    text = "Enter the passphrase used to lock this backup file.",
                    style = typo.caption,
                    color = palette.inkMuted,
                )
                Row(
                    modifier = Modifier
                        .fillMaxWidth()
                        .clip(RoundedCornerShape(14.dp))
                        .background(palette.bgSurface)
                        .border(1.dp, palette.borderSubtle, RoundedCornerShape(14.dp))
                        .padding(horizontal = 12.dp, vertical = 10.dp),
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(10.dp),
                ) {
                    Box(
                        modifier = Modifier
                            .size(34.dp)
                            .clip(RoundedCornerShape(10.dp))
                            .background(palette.bgSurface2),
                        contentAlignment = Alignment.Center,
                    ) {
                        KyokoIcon(KyokoIconName.FileText, size = 17.dp, tint = palette.inkSecondary)
                    }
                    Column(modifier = Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(1.dp)) {
                        Text("Selected file", style = typo.caption, color = palette.inkMuted)
                        Text(
                            text = pendingImportName.ifBlank { DEFAULT_VAULT_FILENAME },
                            style = typo.bodyMedium,
                            color = palette.inkPrimary,
                            maxLines = 1,
                            overflow = TextOverflow.Ellipsis,
                        )
                        if (pendingImportBadge.isNotBlank()) {
                            Row(
                                verticalAlignment = Alignment.CenterVertically,
                                horizontalArrangement = Arrangement.spacedBy(4.dp),
                            ) {
                                KyokoIcon(KyokoIconName.ShieldCheck, size = 12.dp, tint = palette.statusOk)
                                Text(
                                    text = pendingImportBadge,
                                    style = typo.caption,
                                    color = palette.statusOk,
                                    maxLines = 1,
                                    overflow = TextOverflow.Ellipsis,
                                )
                            }
                        }
                    }
                }
                M3ETextField(
                    value = passphrase,
                    onValueChange = { if (!importBusy) passphrase = it },
                    label = "Passphrase",
                    placeholder = "Enter vault passphrase",
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password),
                    visualTransformation = PasswordVisualTransformation(),
                )
                importError?.takeIf { it.isNotBlank() }?.let { errText ->
                    Text(
                        text = errText,
                        style = typo.caption,
                        color = palette.statusDanger,
                    )
                }
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    M3EPillButton(
                        text = "Cancel",
                        enabled = !importBusy,
                        onClick = {
                            passphrase = ""
                            clearPendingImport()
                        },
                        modifier = Modifier.weight(1f),
                    )
                    M3EPillButton(
                        text = if (importBusy) "Restoring..." else "Restore",
                        primary = true,
                        enabled = !importBusy && !pendingImportVault.isNullOrBlank() && passphrase.isNotEmpty(),
                        onClick = {
                            val vaultRaw = pendingImportVault ?: return@M3EPillButton
                            val pass = passphrase
                            importBusy = true
                            importError = null
                            scope.launch {
                                val res = try {
                                    runCatching { onImportE2ee(vaultRaw, pass) }
                                        .getOrElse { ActionOutcome(ok = false, error = it.message ?: "Restore failed") }
                                } finally {
                                    passphrase = ""
                                    importBusy = false
                                }
                                if (res.ok) {
                                    clearPendingImport()
                                    onNotifyToast(
                                        LogHygiene.sanitize(res.message).ifBlank { "Encrypted backup restored" },
                                        false,
                                    )
                                } else {
                                    val msg = LogHygiene.sanitize(res.error)
                                        .ifBlank { "Wrong passphrase or damaged backup file" }
                                    importError = msg
                                    onNotifyToast(msg, true)
                                }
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
                Column(verticalArrangement = Arrangement.spacedBy(2.dp)) {
                    Text("Engine Logs", style = typo.sheetTitle, color = palette.inkPrimary)
                    if (logsList.isNotEmpty()) {
                        Text(
                            "${logsList.size} entries • Newest first",
                            style = typo.caption,
                            color = palette.inkMuted,
                        )
                    }
                }
                val orderedLogs = remember(logsList) { logsList.asReversed() }
                LazyColumn(
                    modifier = Modifier
                        .fillMaxWidth()
                        .heightIn(max = 320.dp)
                        .clip(KyokoShapes.ModalCard)
                        .background(palette.bgSurface),
                    contentPadding = PaddingValues(12.dp),
                    verticalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    if (orderedLogs.isEmpty()) {
                        item { Text("No log messages recorded yet.", style = typo.monoCode, color = palette.inkMuted) }
                    } else {
                        items(orderedLogs) { line ->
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
                        deepContentScan = false,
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
