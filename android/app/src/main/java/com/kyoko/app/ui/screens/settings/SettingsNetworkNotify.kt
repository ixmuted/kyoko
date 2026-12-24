package com.kyoko.app.ui.screens.settings

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.ui.draw.clip
import androidx.compose.ui.unit.sp
import com.kyoko.app.engine.AppSettingsUi
import com.kyoko.app.ui.components.M3EActionTile
import com.kyoko.app.ui.components.M3ECardGroup
import com.kyoko.app.ui.components.M3EPillButton
import com.kyoko.app.ui.components.M3ESectionLabel
import com.kyoko.app.ui.components.M3ESegmentedItem
import com.kyoko.app.ui.components.M3ETextField
import com.kyoko.app.ui.components.M3EToggleRow
import com.kyoko.app.ui.icons.KyokoIconName

@Composable
fun SettingsNetworkPage(
    settings: AppSettingsUi,
    advancedMode: Boolean,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
) {
    var dlDraft by remember(settings.dlLimit) { mutableStateOf(settings.dlLimit) }
    var ulDraft by remember(settings.ulLimit) { mutableStateOf(settings.ulLimit) }
    var dlUlDraft by remember(settings.dlUlLimit) { mutableStateOf(settings.dlUlLimit) }
    var portDraft by remember(settings.btPort) { mutableStateOf(settings.btPort.toString()) }
    var maxPeersDraft by remember(settings.maxPeers) { mutableStateOf(settings.maxPeers) }
    var proxyDraft by remember(settings.proxyUrl) { mutableStateOf(settings.proxyUrl) }

    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESectionLabel("Background & Power")
        M3ECardGroup {
            M3EToggleRow(
                title = "Keep running in background",
                subtitle = "Persistent foreground service prevents OS transfer kills",
                checked = settings.keepRunningInBackground,
                onCheckedChange = { onUpdate(settings.copy(keepRunningInBackground = it), false) },
                icon = KyokoIconName.Cpu,
                index = 0,
                count = 3,
            )
            M3EToggleRow(
                title = "Battery Saver throttling",
                subtitle = "Caps speeds automatically when Android Battery Saver is active",
                checked = settings.batterySaverThrottle,
                onCheckedChange = { onUpdate(settings.copy(batterySaverThrottle = it), false) },
                icon = KyokoIconName.BatteryLow,
                index = 1,
                count = 3,
            )
            M3EToggleRow(
                title = "Metered cellular throttling",
                subtitle = "Avoids saturating cellular or metered hotspots",
                checked = settings.meteredThrottle,
                onCheckedChange = { onUpdate(settings.copy(meteredThrottle = it), false) },
                icon = KyokoIconName.Wifi,
                index = 2,
                count = 3,
            )
        }

        M3ESectionLabel("Bandwidth & Scheduler")
        M3ECardGroup {
            val bwCount = if (advancedMode) 4 else 3
            M3ESegmentedItem(index = 0, count = bwCount) {
                Row(
                    modifier = Modifier.fillMaxWidth(),
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                    verticalAlignment = Alignment.Bottom,
                ) {
                    M3ETextField(
                        value = dlDraft,
                        onValueChange = { dlDraft = it },
                        label = "Download limit (0 or 8M)",
                        modifier = Modifier.weight(1f),
                    )
                    M3ETextField(
                        value = ulDraft,
                        onValueChange = { ulDraft = it },
                        label = "Upload limit",
                        modifier = Modifier.weight(1f),
                    )
                    val bwDirty = dlDraft.trim() != settings.dlLimit.trim() || ulDraft.trim() != settings.ulLimit.trim()
                    M3EPillButton(
                        text = "Save",
                        primary = true,
                        compact = true,
                        enabled = bwDirty,
                        onClick = {
                            val dl = SettingsValidators.normalizeSpeedLimit(dlDraft)
                            val ul = SettingsValidators.normalizeSpeedLimit(ulDraft)
                            if (dl == null || ul == null) {
                                if (dl == null) dlDraft = settings.dlLimit
                                if (ul == null) ulDraft = settings.ulLimit
                                return@M3EPillButton
                            }
                            dlDraft = dl
                            ulDraft = ul
                            onUpdate(settings.copy(dlLimit = dl, ulLimit = ul), false)
                        },
                    )
                }
            }
            M3ESegmentedItem(index = 1, count = bwCount) {
                Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.Bottom,
                    ) {
                        M3ETextField(
                            value = dlUlDraft,
                            onValueChange = { dlUlDraft = it },
                            label = "Upload limit while downloading (0 = unlimited, 1K = min)",
                            modifier = Modifier.weight(1f),
                        )
                        val dlUlDirty = dlUlDraft.trim() != settings.dlUlLimit.trim()
                        M3EPillButton(
                            text = "Save",
                            primary = true,
                            compact = true,
                            enabled = dlUlDirty,
                            onClick = {
                                val v = SettingsValidators.normalizeSpeedLimit(dlUlDraft)
                                if (v == null) {
                                    dlUlDraft = settings.dlUlLimit
                                    return@M3EPillButton
                                }
                                dlUlDraft = v
                                onUpdate(settings.copy(dlUlLimit = v), false)
                            },
                        )
                    }
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(6.dp),
                    ) {
                        val presets = listOf(
                            "32K" to "32K",
                            "64K" to "64K",
                            "128K" to "128K",
                            "256K" to "256K",
                            "0" to "Off",
                        )
                        val cur = settings.dlUlLimit.trim().uppercase()
                        presets.forEach { (presetVal, presetLabel) ->
                            val isSelected = cur == presetVal.uppercase() || (presetVal == "0" && cur.isEmpty())
                            androidx.compose.foundation.layout.Box(
                                modifier = Modifier
                                    .weight(1f)
                                    .clip(com.kyoko.app.theme.KyokoShapes.Pill)
                                    .background(if (isSelected) palette.btnPrimaryBg else palette.bgSurface2)
                                    .clickable {
                                        dlUlDraft = presetVal
                                        onUpdate(settings.copy(dlUlLimit = presetVal), false)
                                    }
                                    .padding(horizontal = 4.dp, vertical = 9.dp),
                                contentAlignment = Alignment.Center,
                            ) {
                                Text(
                                    text = presetLabel,
                                    style = typo.caption.copy(
                                        fontSize = 12.sp,
                                        fontWeight = androidx.compose.ui.text.font.FontWeight.SemiBold,
                                    ),
                                    color = if (isSelected) palette.btnPrimaryInk else palette.inkPrimary,
                                    maxLines = 1,
                                    softWrap = false,
                                )
                            }
                        }
                    }
                }
            }
            M3EToggleRow(
                title = "Alternative speed limits",
                subtitle = "Reduced ${settings.altDlLimit} down / ${settings.altUlLimit} up cap",
                checked = settings.altSpeedEnabled,
                onCheckedChange = { onUpdate(settings.copy(altSpeedEnabled = it), false) },
                icon = KyokoIconName.SlidersHorizontal,
                index = 2,
                count = bwCount,
            )
            if (advancedMode) {
                M3EToggleRow(
                    title = "Scheduled alt speed window",
                    subtitle = "${settings.altScheduleStart} – ${settings.altScheduleEnd}",
                    checked = settings.altScheduleEnabled,
                    onCheckedChange = { onUpdate(settings.copy(altScheduleEnabled = it), false) },
                    icon = KyokoIconName.History,
                    index = 3,
                    count = bwCount,
                )
            }
        }

        M3ESectionLabel("BitTorrent Session & Discovery")
        M3ECardGroup {
            val totalDiscovery = if (advancedMode) 8 else 5
            M3EToggleRow(
                title = "DHT Peer Discovery",
                subtitle = "Distributed hash table (restarts engine)",
                checked = settings.enableDht,
                onCheckedChange = { onUpdate(settings.copy(enableDht = it), true) },
                icon = KyokoIconName.Network,
                index = 0,
                count = totalDiscovery,
            )
            M3EToggleRow(
                title = "UPnP Port Mapping",
                subtitle = "Automatic router port forwarding",
                checked = settings.enableUpnp,
                onCheckedChange = { onUpdate(settings.copy(enableUpnp = it), true) },
                icon = KyokoIconName.Globe,
                index = 1,
                count = totalDiscovery,
            )
            M3EToggleRow(
                title = "NAT-PMP / PCP Port Mapping",
                subtitle = "RFC 6886 gateway traversal",
                checked = settings.enableNatpmp,
                onCheckedChange = { onUpdate(settings.copy(enableNatpmp = it), true) },
                icon = KyokoIconName.PortForward,
                index = 2,
                count = totalDiscovery,
            )
            M3EToggleRow(
                title = "Announce to all trackers",
                subtitle = "Forces tracker list announce simultaneously",
                checked = settings.announceToAllTrackers,
                onCheckedChange = { onUpdate(settings.copy(announceToAllTrackers = it), false) },
                icon = KyokoIconName.Refresh,
                index = 3,
                count = totalDiscovery,
            )
            M3EToggleRow(
                title = "Peer Exchange (PEX) & Local Discovery",
                subtitle = "Share swarm peer lists & LAN discovery",
                checked = settings.enablePex,
                onCheckedChange = { onUpdate(settings.copy(enablePex = it, enableLpd = it), true) },
                icon = KyokoIconName.PeerExchange,
                index = 4,
                count = totalDiscovery,
            )

            if (advancedMode) {
                M3EToggleRow(
                    title = "DHT over IPv6",
                    subtitle = "Enable IPv6 DHT routing table",
                    checked = settings.enableDht6,
                    onCheckedChange = { onUpdate(settings.copy(enableDht6 = it), true) },
                    icon = KyokoIconName.Radio,
                    index = 5,
                    count = totalDiscovery,
                )
                M3ESegmentedItem(index = 6, count = totalDiscovery) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.Bottom,
                    ) {
                        M3ETextField(
                            value = portDraft,
                            onValueChange = { portDraft = it },
                            label = "Listen port",
                            modifier = Modifier.weight(1f),
                        )
                        M3ETextField(
                            value = maxPeersDraft,
                            onValueChange = { maxPeersDraft = it },
                            label = "Max peers",
                            modifier = Modifier.weight(1f),
                        )
                        val portPeersDirty = portDraft.trim() != settings.btPort.toString() || maxPeersDraft.trim() != settings.maxPeers.trim()
                        M3EPillButton(
                            text = "Apply",
                            primary = true,
                            compact = true,
                            enabled = portPeersDirty,
                            onClick = {
                                val port = SettingsValidators.parsePort(portDraft)
                                val peers = SettingsValidators.normalizeMaxPeers(maxPeersDraft)
                                if (port == null || peers == null) {
                                    if (port == null) portDraft = settings.btPort.toString()
                                    if (peers == null) maxPeersDraft = settings.maxPeers
                                    return@M3EPillButton
                                }
                                portDraft = port.toString()
                                maxPeersDraft = peers
                                onUpdate(settings.copy(btPort = port, maxPeers = peers), true)
                            },
                        )
                    }
                }
                M3ESegmentedItem(index = 7, count = totalDiscovery) {
                    Row(
                        modifier = Modifier.fillMaxWidth(),
                        horizontalArrangement = Arrangement.spacedBy(8.dp),
                        verticalAlignment = Alignment.Bottom,
                    ) {
                        M3ETextField(
                            value = proxyDraft,
                            onValueChange = { proxyDraft = it },
                            label = "SOCKS5 proxy URL",
                            placeholder = "socks5://127.0.0.1:9050",
                            modifier = Modifier.weight(1f),
                        )
                        val proxyDirty = proxyDraft.trim() != settings.proxyUrl.trim()
                        M3EPillButton(
                            text = "Save",
                            primary = true,
                            compact = true,
                            enabled = proxyDirty,
                            onClick = {
                                val proxy = SettingsValidators.normalizeProxyUrl(proxyDraft)
                                if (proxy == null) {
                                    proxyDraft = settings.proxyUrl
                                    return@M3EPillButton
                                }
                                proxyDraft = proxy
                                onUpdate(settings.copy(proxyUrl = proxy), true)
                            },
                        )
                    }
                }
            }
        }
    }
}

@Composable
fun SettingsNotificationsPage(
    settings: AppSettingsUi,
    notificationsGranted: Boolean,
    onUpdate: (AppSettingsUi, Boolean) -> Unit,
    onOpenNotificationPermission: () -> Unit,
) {
    Column(verticalArrangement = Arrangement.spacedBy(14.dp)) {
        M3ESectionLabel("Notifications")
        M3ECardGroup {
            M3EActionTile(
                title = if (notificationsGranted) "Notifications allowed" else "Allow notifications",
                subtitle = if (notificationsGranted) "Active only during downloads or alerts" else "Tap to enable download alerts",
                icon = KyokoIconName.Bell,
                index = 0,
                count = 5,
                onClick = onOpenNotificationPermission,
            )
            M3EToggleRow(
                title = "Completed downloads",
                checked = settings.notifyOnComplete,
                onCheckedChange = { onUpdate(settings.copy(notifyOnComplete = it), false) },
                icon = KyokoIconName.CircleCheck,
                index = 1,
                count = 5,
            )
            M3EToggleRow(
                title = "Failed downloads",
                checked = settings.notifyOnError,
                onCheckedChange = { onUpdate(settings.copy(notifyOnError = it), false) },
                icon = KyokoIconName.TriangleAlert,
                index = 2,
                count = 5,
            )
            M3EToggleRow(
                title = "App icon badge",
                checked = settings.notifyBadge,
                onCheckedChange = { onUpdate(settings.copy(notifyBadge = it), false) },
                icon = KyokoIconName.CircleCheck,
                index = 3,
                count = 5,
            )
            M3EToggleRow(
                title = "Sound",
                checked = settings.notifySound,
                onCheckedChange = { onUpdate(settings.copy(notifySound = it), false) },
                icon = KyokoIconName.Bell,
                index = 4,
                count = 5,
            )
        }
    }
}
