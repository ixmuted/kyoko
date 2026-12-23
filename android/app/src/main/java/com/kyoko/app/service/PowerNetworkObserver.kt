package com.kyoko.app.service

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.net.ConnectivityManager
import android.net.Network
import android.net.NetworkCapabilities
import android.os.PowerManager

data class PowerNetworkState(
    val batterySaver: Boolean = false,
    val metered: Boolean = false,
    val offline: Boolean = false,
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
        override fun onLost(network: Network) = emitCurrent()
        override fun onCapabilitiesChanged(network: Network, networkCapabilities: NetworkCapabilities) = emitCurrent()
    }

    fun start() {
        if (registered) return
        registered = true
        runCatching {
            val filter = IntentFilter(PowerManager.ACTION_POWER_SAVE_MODE_CHANGED)
            context.registerReceiver(powerReceiver, filter)
        }
        runCatching {
            connectivityManager.registerDefaultNetworkCallback(networkCallback)
        }
        emitCurrent()
    }

    fun stop() {
        if (!registered) return
        registered = false
        runCatching { context.unregisterReceiver(powerReceiver) }
        runCatching { connectivityManager.unregisterNetworkCallback(networkCallback) }
    }

    fun currentDetailedState(): PowerNetworkState {
        val batterySaver = runCatching { powerManager.isPowerSaveMode }.getOrDefault(false)
        val (metered, offline) = runCatching {
            val net = connectivityManager.activeNetwork
            val caps = net?.let { connectivityManager.getNetworkCapabilities(it) }
            if (caps == null) {
                false to true
            } else {
                val hasInternet = caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_INTERNET)
                val isMetered = !caps.hasCapability(NetworkCapabilities.NET_CAPABILITY_NOT_METERED)
                isMetered to !hasInternet
            }
        }.getOrDefault(false to false)
        return PowerNetworkState(batterySaver = batterySaver, metered = metered, offline = offline)
    }

    fun currentState(): Pair<Boolean, Boolean> {
        val st = currentDetailedState()
        return st.batterySaver to st.metered
    }

    private fun emitCurrent() {
        val st = currentDetailedState()
        onChange(st.batterySaver, st.metered)
        onStateChange(st)
    }
}
