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
import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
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

    val themeMode = (vm.state.settings["theme"] as? String) ?: "system"

    KyokoTheme(themeMode = themeMode) {
        Scaffold(
            snackbarHost = { SnackbarHost(snackbarHostState) },
            bottomBar = {
                AnimatedVisibility(
                    visible = !vm.isSelectingJobs && !vm.isSelectingHistory,
                    enter = fadeIn(tween(180)) + slideInVertically(tween(220, easing = FastOutSlowInEasing)) { it },
                    exit = fadeOut(tween(140)) + slideOutVertically(tween(180, easing = FastOutSlowInEasing)) { it }
                ) {
                    NavigationBar {
                        KyokoTab.entries.forEach { tab ->
                            val icon = when (tab) {
                                KyokoTab.Workstation -> Icons.Default.Download
                                KyokoTab.Library -> Icons.Default.History
                                KyokoTab.Upload -> Icons.Default.Upload
                                KyokoTab.Settings -> Icons.Default.Settings
                            }
                            NavigationBarItem(
                                selected = vm.activeTab == tab,
                                onClick = { vm.activeTab = tab },
                                icon = { Icon(icon, contentDescription = tab.label) },
                                label = { Text(tab.label) }
                            )
                        }
                    }
                }
            }
        ) { innerPadding ->
            Box(
                modifier = Modifier
                    .fillMaxSize()
                    .padding(innerPadding)
            ) {
                AnimatedContent(
                    targetState = if (!vm.engineReady) null else vm.activeTab,
                    transitionSpec = {
                        fadeIn(tween(200, easing = FastOutSlowInEasing)) togetherWith
                            fadeOut(tween(140, easing = FastOutSlowInEasing))
                    },
                    label = "kyoko_main_content"
                ) { targetTab ->
                    when (targetTab) {
                        null -> Column(
                            modifier = Modifier.fillMaxSize().padding(24.dp),
                            horizontalAlignment = Alignment.CenterHorizontally,
                            verticalArrangement = Arrangement.Center
                        ) {
                            CircularProgressIndicator()
                            Spacer(Modifier.height(14.dp))
                            Text("Starting KYOKO engine...", style = MaterialTheme.typography.titleMedium)
                            if (vm.engineError.isNotBlank()) {
                                Spacer(Modifier.height(8.dp))
                                Text(
                                    vm.engineError,
                                    style = MaterialTheme.typography.bodySmall,
                                    color = MaterialTheme.colorScheme.error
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
