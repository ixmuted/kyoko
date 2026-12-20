package com.kyoko.app

import androidx.compose.foundation.layout.*
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp

@Composable
fun KyokoApp(
    vm: KyokoViewModel,
    onPickTorrentFile: () -> Unit,
    onPickDownloadFolder: () -> Unit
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
                if (!vm.isSelectingJobs && !vm.isSelectingHistory) {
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
                if (!vm.engineReady) {
                    Column(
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
                } else {
                    when (vm.activeTab) {
                        KyokoTab.Workstation -> WorkstationScreen(
                            vm = vm,
                            onPickTorrentFile = onPickTorrentFile
                        )
                        KyokoTab.Library -> LibraryScreen(vm = vm)
                        KyokoTab.Upload -> UploadScreen(vm = vm)
                        KyokoTab.Settings -> SettingsScreen(
                            vm = vm,
                            onPickDownloadFolder = onPickDownloadFolder
                        )
                    }
                }
            }
        }
    }
}
