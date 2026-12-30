package com.kyoko.app.service

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.os.BatteryManager
import android.os.PowerManager
import androidx.core.content.ContextCompat

data class PowerNetworkState(
    val batterySaver: Boolean = false,
    val metered: Boolean = false,
    val offline: Boolean = false,
    val batteryLevel: Int = 100,
    val isCharging: Boolean = true,
)

class PowerNetworkObserver(
    private val context: Context,
    private val onChange: (batterySaver: Boolean, metered: Boolean) -> Unit = { _, _ -> },
    private val onStateChange: (PowerNetworkState) -> Unit = {},
) {
    private val powerManager = context.getSystemService(Context.POWER_SERVICE) as PowerManager
    private val connectivityManager =
        context.getSystemService(Context.CONNECTIVITY_SERVICE) as ConnectivityManager

    @Volatile
    private var registered = false

    private val powerReceiver = object : BroadcastReceiver() {
        override fun onReceive(ctx: Context?, intent: Intent?) {
            emitCurrent()
        }
    }

    private val networkCallback = object : ConnectivityManager.NetworkCallback() {
        override fun onAvailable(network: Network) = emitCurrent()
        override fun onLost(network: Network) = emitCurrent(excludeNetwork = network)
        override fun onCapabilitiesChanged(network: Network, networkCapabilities: NetworkCapabilities) {
            emitCurrent(overrideNetwork = network, overrideCaps = networkCapabilities)
        }
    }

    fun start() {
        synchronized(this) {
            if (registered) return
            registered = true
            runCatching {
                val filter = IntentFilter().apply {
                    addAction(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
                    addAction(Intent.ACTION_BATTERY_CHANGED)
                }
                ContextCompat.registerReceiver(context, powerReceiver, filter, ContextCompat.RECEIVER_NOT_EXPORTED)
            }
            runCatching {
                connectivityManager.registerDefaultNetworkCallback(networkCallback)
            }
        }
        emitCurrent()
    }

    fun stop() {
        synchronized(this) {
            if (!registered) return
            registered = false
            runCatching { context.unregisterReceiver(powerReceiver) }
            runCatching { connectivityManager.unregisterNetworkCallback(networkCallback) }
        }
    }

    private fun hasLiveTransport(caps: NetworkCapabilities): Boolean {
        return caps.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) ||
            caps.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR) ||
            caps.hasTransport(NetworkCapabilities.TRANSPORT_ETHERNET) ||
            caps.hasTransport(NetworkCapabilities.TRANSPORT_VPN)
    }

    private fun isOnlineCaps(caps: NetworkCapabilities): Boolean {
        return caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET) &&
            hasLiveTransport(caps)
    }

    fun currentDetailedState(
        excludeNetwork: Network? = null,
        overrideNetwork: Network? = null,
        overrideCaps: NetworkCapabilities? = null,
    ): PowerNetworkState {
        val batterySaver = runCatching { powerManager.isPowerSaveMode }.getOrDefault(false)
        val (metered, offline) = runCatching {
            val active = connectivityManager.activeNetwork
            val activeCaps = when {
                active != null && active == excludeNetwork -> null
                active != null && active == overrideNetwork && overrideCaps != null -> overrideCaps
                active != null -> connectivityManager.getNetworkCapabilities(active)
                else -> null
            }

            if (activeCaps != null && isOnlineCaps(activeCaps)) {
                val isMetered = !activeCaps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
                isMetered to false
            } else if (overrideCaps != null && overrideNetwork != excludeNetwork && isOnlineCaps(overrideCaps)) {
                val isMetered = !overrideCaps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
                isMetered to false
            } else {
                @Suppress("DEPRECATION")
                val liveCaps = connectivityManager.allNetworks
                    .asSequence()
                    .filter { it != excludeNetwork }
                    .mapNotNull { net ->
                        if (net == overrideNetwork && overrideCaps != null) overrideCaps
                        else connectivityManager.getNetworkCapabilities(net)
                    }
                    .filter { isOnlineCaps(it) }
                    .toList()

                if (liveCaps.isNotEmpty()) {
                    val hasUnmetered = liveCaps.any { it.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED) }
                    (!hasUnmetered) to false
                } else {
                    false to true
                }
            }
        }.getOrDefault(false to false)
        val (batLevel, charging) = runCatching {
            val bi = context.registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED))
            if (bi != null) {
                val lvl = bi.getIntExtra(BatteryManager.EXTRA_LEVEL, -1)
                val scale = bi.getIntExtra(BatteryManager.EXTRA_SCALE, 100).coerceAtLeast(1)
                val st = bi.getIntExtra(BatteryManager.EXTRA_STATUS, -1)
                val plugged = bi.getIntExtra(BatteryManager.EXTRA_PLUGGED, 0)
                val pct = if (lvl >= 0) ((lvl * 100) / scale).coerceIn(0, 100) else 100
                val chg = st == BatteryManager.BATTERY_STATUS_CHARGING ||
                    st == BatteryManager.BATTERY_STATUS_FULL ||
                    plugged != 0
                pct to chg
            } else {
                100 to true
            }
        }.getOrDefault(100 to true)
        return PowerNetworkState(
            batterySaver = batterySaver,
            metered = metered,
            offline = offline,
            batteryLevel = batLevel,
            isCharging = charging,
        )
    }

    fun currentState(): Pair<Boolean, Boolean> {
        val st = currentDetailedState()
        return st.batterySaver to st.metered
    }

    private fun emitCurrent(
        excludeNetwork: Network? = null,
        overrideNetwork: Network? = null,
        overrideCaps: NetworkCapabilities? = null,
    ) {
        val st = currentDetailedState(
            excludeNetwork = excludeNetwork,
            overrideNetwork = overrideNetwork,
            overrideCaps = overrideCaps,
        )
        onChange(st.batterySaver, st.metered)
        onStateChange(st)
    }
}
