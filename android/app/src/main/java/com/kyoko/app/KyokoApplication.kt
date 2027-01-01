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
import com.kyoko.app.util.UpdateNotifier
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.launch

class KyokoApplication : Application() {
    @Volatile
    var isClientInitialized: Boolean = false
        private set

    val client: KyokoEngineClient by lazy {
        AndroidTlsInit.init(this)
        KyokoRepository(this).also { isClientInitialized = true }
    }

    private val appScope = CoroutineScope(SupervisorJob() + Dispatchers.Default)

    private val _isOffline = MutableStateFlow(false)
    val isOffline: StateFlow<Boolean> = _isOffline.asStateFlow()

    private var netObserver: PowerNetworkObserver? = null

    @Volatile
    private var observing = false
    private val powerDispatchLock = Any()
    private var lastBatteryLevel: Int = -1
    private var lastCharging: Boolean? = null
    private var lastBatterySaver: Boolean? = null
    private var lastMetered: Boolean? = null

    fun currentBatteryState(): Pair<Int, Boolean> {
        val st = netObserver?.currentDetailedState()
        return if (st != null) st.batteryLevel to st.isCharging else 100 to true
    }

    suspend fun activeUploadPaths(): Set<String> {
        if (!isClientInitialized) return emptySet()
        return runCatching {
            client.listUploads().mapNotNull { it.targetPath.takeIf(String::isNotBlank) }.toSet()
        }.getOrDefault(emptySet())
    }

    fun scheduleTempCleanup() {
        appScope.launch(Dispatchers.IO) {
            val canPruneStaging = isClientInitialized
            val protected = if (canPruneStaging) activeUploadPaths() else emptySet()
            runCatching {
                MediaExportHelper.cleanupTempStorage(
                    context = this@KyokoApplication,
                    protectedPaths = protected,
                    pruneUploadStaging = canPruneStaging,
                )
            }
        }
    }

    private fun dispatchPowerNetworkState(
        batteryLevel: Int,
        isCharging: Boolean,
        batterySaver: Boolean,
        metered: Boolean,
    ) {
        if (!observing) return
        val sendBattery: Boolean
        val sendPowerNet: Boolean
        synchronized(powerDispatchLock) {
            sendBattery = batteryLevel != lastBatteryLevel || isCharging != lastCharging
            if (sendBattery) {
                lastBatteryLevel = batteryLevel
                lastCharging = isCharging
            }
            sendPowerNet = batterySaver != lastBatterySaver || metered != lastMetered
            if (sendPowerNet) {
                lastBatterySaver = batterySaver
                lastMetered = metered
            }
        }
        if (sendBattery || sendPowerNet) {
            appScope.launch(Dispatchers.IO) {
                if (sendBattery) {
                    runCatching { client.setBatteryState(batteryLevel, isCharging) }
                }
                if (sendPowerNet) {
                    runCatching { client.setPowerNetworkState(batterySaver, metered) }
                }
            }
        }
    }

    override fun onCreate() {
        super.onCreate()
        AndroidTlsInit.init(this)
        NotificationHelper.ensureChannels(this)
        val obs = PowerNetworkObserver(
            context = this,
            onStateChange = { state ->
                _isOffline.value = state.offline
                dispatchPowerNetworkState(
                    batteryLevel = state.batteryLevel,
                    isCharging = state.isCharging,
                    batterySaver = state.batterySaver,
                    metered = state.metered,
                )
            },
        )
        _isOffline.value = obs.currentDetailedState().offline
        obs.start()
        netObserver = obs
        scheduleTempCleanup()
        registerActivityLifecycleCallbacks(object : ActivityLifecycleCallbacks {
            private var startedCount = 0
            override fun onActivityStarted(activity: Activity) {
                startedCount++
                if (startedCount == 1 && !_isOffline.value) {
                    appScope.launch(Dispatchers.IO) {
                        val cfg = runCatching { client.snapshot.value.settings }.getOrNull()
                        runCatching {
                            UpdateNotifier.checkAndNotifyIfDue(
                                context = this@KyokoApplication,
                                useBadge = cfg?.notifyBadge ?: true,
                                playSound = cfg?.notifySound ?: false,
                                enabled = cfg?.autoUpdateCheck ?: true,
                                settings = cfg,
                            )
                        }
                    }
                }
            }
            override fun onActivityStopped(activity: Activity) {
                startedCount = (startedCount - 1).coerceAtLeast(0)
                if (startedCount == 0 && !activity.isChangingConfigurations) {
                    scheduleTempCleanup()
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
            dispatchPowerNetworkState(
                batteryLevel = st.batteryLevel,
                isCharging = st.isCharging,
                batterySaver = st.batterySaver,
                metered = st.metered,
            )
        }
        appScope.launch {
            var seededInit = false
            var lastSeedingIds = emptySet<String>()
            var lastStandaloneMs = 0L
            client.snapshot.collect { snap ->
                val hasActive = KyokoService.hasBackgroundWork(snap)
                if (hasActive && snap.settings.keepRunningInBackground) {
                    runCatching { KyokoService.start(this@KyokoApplication) }
                }
                val seedingJobs = snap.jobs.filter { it.status.equals("seeding", ignoreCase = true) }
                val curSeedingIds = seedingJobs.map { it.infoHash.lowercase().ifBlank { it.id } }.toSet()
                if (!seededInit) {
                    if (snap.jobs.isNotEmpty() || snap.workDir.isNotBlank()) {
                        seededInit = true
                        lastSeedingIds = curSeedingIds
                    }
                } else {
                    val newlySeeding = seedingJobs.filter {
                        val key = it.infoHash.lowercase().ifBlank { it.id }
                        key !in lastSeedingIds
                    }
                    if (snap.settings.notifyOnUpload && newlySeeding.isNotEmpty()) {
                        for (job in newlySeeding) {
                            runCatching {
                                NotificationHelper.postSeedingNotification(
                                    context = this@KyokoApplication,
                                    name = job.name,
                                    useBadge = snap.settings.notifyBadge,
                                    playSound = snap.settings.notifySound,
                                    notificationKey = job.infoHash.ifBlank { job.id },
                                    redactContent = snap.settings.ephemeralMode,
                                )
                            }
                        }
                    }
                    lastSeedingIds = curSeedingIds
                }
                val nowMs = System.currentTimeMillis()
                val showStandaloneSeeding = !snap.settings.keepRunningInBackground && snap.settings.notifyOnUpload && seedingJobs.isNotEmpty()
                if (!showStandaloneSeeding || nowMs - lastStandaloneMs >= 1500L) {
                    lastStandaloneMs = nowMs
                    runCatching {
                        NotificationHelper.updateStandaloneSeedingNotification(
                            context = this@KyokoApplication,
                            snapshot = snap,
                            enabled = showStandaloneSeeding,
                        )
                    }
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
                            runCatching {
                                val context = this@KyokoApplication
                                val root = ContentFiles.contentRoot(
                                    jobDir = event.outputDir,
                                    name = event.name,
                                    downloadRoots = StorageRoots.all(context, cfg.downloadDir),
                                )
                                MediaExportHelper.publishCompleted(context, root)
                                KyokoDownloadsWidgetProvider.updateAll(context, client.snapshot.value, force = true)
                            }
                        }
                        if (cfg.notifyOnComplete) {
                            NotificationHelper.postCompletionNotification(
                                context = this@KyokoApplication,
                                name = event.name,
                                isError = false,
                                detail = "Ready to open",
                                useBadge = cfg.notifyBadge,
                                playSound = cfg.notifySound,
                                notificationKey = event.jobId.ifBlank { event.name },
                                redactContent = cfg.ephemeralMode,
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
                                notificationKey = event.jobId.ifBlank { event.name },
                                redactContent = cfg.ephemeralMode,
                            )
                        }
                    }
                    is EngineEvent.TorrentBuildProgress -> Unit
                }
            }
        }
    }
}
