package com.kyoko.app

import androidx.compose.animation.AnimatedContent
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.tween
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.animation.slideInVertically
import androidx.compose.animation.slideOutVertically
import androidx.compose.animation.togetherWith
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.interaction.MutableInteractionSource
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import java.io.File

@Composable
fun KyokoApp(
    vm: KyokoViewModel,
    onPickTorrentFile: () -> Unit,
    onPickDownloadFolder: () -> Unit,
    onSaveToDownloads: (url: String, fileName: String, mimeType: String) -> Unit,
    onInstallApk: (File) -> Unit,
    onOpenExternalUrl: (String) -> Unit
) {
    val snackbarHostState = remember { SnackbarHostState() }
    val msg = vm.message

    LaunchedEffect(msg) {
        if (!msg.isNullOrBlank()) {
            snackbarHostState.showSnackbar(msg)
            vm.clearMessage()
        }
    }

    val themeMode = (vm.state.settings["theme"] as? String) ?: "dark"

    KyokoTheme(themeMode = themeMode) {
        val pal = KyokoColors
        Scaffold(
            containerColor = pal.canvas,
            contentColor = pal.ink,
            snackbarHost = {
                SnackbarHost(snackbarHostState) { data ->
                    Snackbar(
                        snackbarData = data,
                        containerColor = pal.ink,
                        contentColor = pal.canvas
                    )
                }
            },
            bottomBar = {
                AnimatedVisibility(
                    visible = !vm.isSelectingJobs && !vm.isSelectingHistory,
                    enter = fadeIn(tween(180)) + slideInVertically(tween(220, easing = FastOutSlowInEasing)) { it },
                    exit = fadeOut(tween(140)) + slideOutVertically(tween(180, easing = FastOutSlowInEasing)) { it }
                ) {
                    KyokoBottomDock(
                        activeTab = vm.activeTab,
                        onSelect = { vm.activeTab = it }
                    )
                }
            }
        ) { innerPadding ->
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .background(pal.canvas)
                    .padding(innerPadding)
            ) {
                AnimatedContent(
                    targetState = if (!vm.engineReady) null else vm.activeTab,
                    transitionSpec = {
                        fadeIn(tween(180, easing = FastOutSlowInEasing)) togetherWith
                            fadeOut(tween(120, easing = FastOutSlowInEasing))
                    },
                    label = "kyoko_main_content"
                ) { targetTab ->
                    when (targetTab) {
                        null -> Column(
                            modifier = Modifier.fillMaxSize().padding(28.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center
                        ) {
                            Image(
                                painter = painterResource(id = R.drawable.kyoko_logo),
                                contentDescription = "KYOKO",
                                modifier = Modifier
                                    .size(56.dp)
                                    .clip(CircleShape)
                            )
                            Spacer(Modifier.height(18.dp))
                            CircularProgressIndicator(
                                color = pal.accent,
                                strokeWidth = 2.5.dp,
                                modifier = Modifier.size(26.dp)
                            )
                            Spacer(Modifier.height(14.dp))
                            Text(
                                "Starting KYOKO engine…",
                                style = MaterialTheme.typography.bodyMedium,
                                color = pal.inkSecondary
                            )
                            if (vm.engineError.isNotBlank()) {
                                Spacer(Modifier.height(8.dp))
                                Text(
                                    vm.engineError,
                                    style = MaterialTheme.typography.bodySmall,
                                    color = pal.err
                                )
                            }
                        }
                        KyokoTab.Workstation -> WorkstationScreen(
                            vm = vm,
                            onPickTorrentFile = onPickTorrentFile,
                            onSaveToDownloads = onSaveToDownloads
                        )
                        KyokoTab.Library -> LibraryScreen(
                            vm = vm,
                            onSaveToDownloads = onSaveToDownloads
                        )
                        KyokoTab.Upload -> UploadScreen(vm = vm)
                        KyokoTab.Settings -> SettingsScreen(
                            vm = vm,
                            onPickDownloadFolder = onPickDownloadFolder,
                            onInstallApk = onInstallApk,
                            onOpenExternalUrl = onOpenExternalUrl
                        )
                    }
                }
            }
        }
    }
}

@Composable
private fun KyokoBottomDock(
    activeTab: KyokoTab,
    onSelect: (KyokoTab) -> Unit
) {
    val pal = KyokoColors
    Column(
        modifier = Modifier
            .fillMaxWidth()
            .background(pal.sheet)
            .navigationBarsPadding()
    ) {
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(0.5.dp)
                .background(pal.borderHairline)
        )
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(62.dp)
                .padding(horizontal = 8.dp),
            horizontalArrangement = Arrangement.SpaceEvenly,
            verticalAlignment = Alignment.CenterVertically
        ) {
            KyokoTab.entries.forEach { tab ->
                val selected = activeTab == tab
                val icon: ImageVector = when (tab) {
                    KyokoTab.Workstation -> Icons.Default.Download
                    KyokoTab.Library -> Icons.Default.History
                    KyokoTab.Upload -> Icons.Default.Upload
                    KyokoTab.Settings -> Icons.Default.Settings
                }
                val tint = if (selected) pal.accent else pal.inkMuted
                Column(
                    horizontalAlignment = Alignment.CenterHorizontally,
                    verticalArrangement = Arrangement.Center,
                    modifier = Modifier
                        .weight(1f)
                        .fillMaxHeight()
                        .clickable(
                            interactionSource = remember { MutableInteractionSource() },
                            indication = null
                        ) { onSelect(tab) }
                ) {
                    Icon(
                        imageVector = icon,
                        contentDescription = tab.label,
                        tint = tint,
                        modifier = Modifier.size(22.dp)
                    )
                    Spacer(Modifier.height(3.dp))
                    Text(
                        text = tab.label,
                        fontSize = 11.sp,
                        fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
                        color = tint,
                        maxLines = 1
                    )
                }
            }
        }
    }
}

@Composable
fun KyokoStatusPill(text: String, bg: Color, fg: Color) {
    Box(
        modifier = Modifier
            .background(bg, shape = androidx.compose.foundation.shape.RoundedCornerShape(999.dp))
            .padding(horizontal = 8.dp, vertical = 2.dp)
    ) {
        Text(
            text = text,
            fontSize = 11.sp,
            fontWeight = FontWeight.Medium,
            color = fg,
            maxLines = 1
        )
    }
}

@Composable
fun KyokoSwitch(
    checked: Boolean,
    onCheckedChange: (Boolean) -> Unit
) {
    val pal = KyokoColors
    Switch(
        checked = checked,
        onCheckedChange = onCheckedChange,
        colors = SwitchDefaults.colors(
            checkedThumbColor = Color.White,
            checkedTrackColor = pal.toggleOn,
            checkedBorderColor = Color.Transparent,
            uncheckedThumbColor = Color.White,
            uncheckedTrackColor = pal.toggleOff,
            uncheckedBorderColor = Color.Transparent
        )
    )
}
