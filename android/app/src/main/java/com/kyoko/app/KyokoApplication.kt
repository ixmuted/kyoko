package com.kyoko.app

import android.app.Activity
import android.app.Application
import android.os.Bundle
import com.kyoko.app.engine.AndroidTlsInit
import com.kyoko.app.engine.EngineEvent
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.KyokoRepository
import com.kyoko.app.service.KyokoService
import com.kyoko.app.service.NotificationHelper
import com.kyoko.app.service.PowerNetworkObserver
import com.kyoko.app.widget.KyokoDownloadsWidgetProvider
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import com.kyoko.app.util.ContentFiles
import com.kyoko.app.util.StorageRoots
import com.kyoko.app.util.MediaExportHelper
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class KyokoApplication : Application() {
    val client: KyokoEngineClient by lazy {
        AndroidTlsInit.init(this)
        KyokoRepository(this)
    }

    private val appScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    private val _isOffline = MutableStateFlow(false)
    val isOffline: StateFlow<Boolean> = _isOffline.asStateFlow()

    private var netObserver: PowerNetworkObserver? = null

    @Volatile
    private var observing = false

    override fun onCreate() {
        super.onCreate()
        AndroidTlsInit.init(this)
        NotificationHelper.ensureChannels(this)
        val obs = PowerNetworkObserver(
            context = this,
            onStateChange = { state ->
                _isOffline.value = state.offline
                if (observing) {
                    runCatching { client.setBatteryState(state.batteryLevel, state.isCharging) }
                }
            },
        )
        _isOffline.value = obs.currentDetailedState().offline
        obs.start()
        netObserver = obs
        appScope.launch(Dispatchers.IO) {
            MediaExportHelper.cleanupTempStorage(this@KyokoApplication)
        }
        registerActivityLifecycleCallbacks(object : ActivityLifecycleCallbacks {
            private var startedCount = 0
            override fun onActivityStarted(activity: Activity) {
                startedCount++
            }
            override fun onActivityStopped(activity: Activity) {
                startedCount = (startedCount - 1).coerceAtLeast(0)
                if (startedCount == 0 && !activity.isChangingConfigurations) {
                    appScope.launch(Dispatchers.IO) {
                        MediaExportHelper.cleanupTempStorage(this@KyokoApplication)
                    }
                }
            }
            override fun onActivityCreated(a: Activity, s: Bundle?) {}
            override fun onActivityResumed(a: Activity) {}
            override fun onActivityPaused(a: Activity) {}
            override fun onActivitySaveInstanceState(a: Activity, out: Bundle) {}
            override fun onActivityDestroyed(a: Activity) {}
        })
    }

    fun ensureTransferMonitoring() {
        if (observing) return
        synchronized(this) {
            if (observing) return
            observing = true
        }
        netObserver?.currentDetailedState()?.let { st ->
            runCatching { client.setBatteryState(st.batteryLevel, st.isCharging) }
        }
        appScope.launch {
            client.snapshot.collect { snap ->
                val hasActive = snap.activeCnt > 0 || snap.queuedCnt > 0
                if (hasActive && snap.settings.keepRunningInBackground) {
                    runCatching { KyokoService.start(this@KyokoApplication) }
                }
                runCatching { KyokoDownloadsWidgetProvider.updateAll(this@KyokoApplication, snap) }
            }
        }
        appScope.launch {
            var wasOffline = isOffline.value
            isOffline.collect { offlineNow ->
                runCatching { KyokoDownloadsWidgetProvider.updateAll(this@KyokoApplication, client.snapshot.value) }
                if (wasOffline && !offlineNow) {
                    val jobs = client.snapshot.value.jobs
                    for (job in jobs) {
                        val st = job.status.lowercase()
                        if (st == "downloading" || st == "queued" || st == "resolving" || st == "seeding") {
                            runCatching { client.forceReannounce(job.id) }
                        }
                    }
                }
                wasOffline = offlineNow
            }
        }
        appScope.launch {
            client.events.collect { event ->
                val cfg = client.snapshot.value.settings
                when (event) {
                    is EngineEvent.Completed -> {
                        launch(Dispatchers.IO) {
                            val context = this@KyokoApplication
                            val root = ContentFiles.contentRoot(
                                jobDir = event.outputDir,
                                name = event.name,
                                downloadRoots = StorageRoots.all(context, cfg.downloadDir),
                            )
                            MediaExportHelper.publishCompleted(context, root)
                            runCatching { KyokoDownloadsWidgetProvider.updateAll(context, client.snapshot.value, force = true) }
                        }
                        if (cfg.notifyOnComplete) {
                            NotificationHelper.postCompletionNotification(
                                context = this@KyokoApplication,
                                name = event.name,
                                isError = false,
                                detail = "Ready to open",
                                useBadge = cfg.notifyBadge,
                                playSound = cfg.notifySound,
                            )
                        }
                    }
                    is EngineEvent.Error -> {
                        if (cfg.notifyOnError) {
                            NotificationHelper.postCompletionNotification(
                                context = this@KyokoApplication,
                                name = event.name,
                                isError = true,
                                detail = event.message.ifBlank { "Unable to continue transfer" },
                                useBadge = cfg.notifyBadge,
                                playSound = cfg.notifySound,
                            )
                        }
                    }
                    is EngineEvent.TorrentBuildProgress -> Unit
                }
            }
        }
    }
}
