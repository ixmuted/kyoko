package com.kyoko.app

import android.app.Application
import com.kyoko.app.engine.AndroidTlsInit
import com.kyoko.app.engine.EngineEvent
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.KyokoRepository
import com.kyoko.app.service.KyokoService
import com.kyoko.app.service.NotificationHelper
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

    @Volatile
    private var observing = false

    override fun onCreate() {
        super.onCreate()
        AndroidTlsInit.init(this)
        NotificationHelper.ensureChannels(this)
    }

    fun ensureTransferMonitoring() {
        if (observing) return
        synchronized(this) {
            if (observing) return
            observing = true
        }
        appScope.launch {
            client.snapshot.collect { snap ->
                val hasActive = snap.activeCnt > 0 || snap.queuedCnt > 0
                if (hasActive && snap.settings.keepRunningInBackground) {
                    runCatching { KyokoService.start(this@KyokoApplication) }
                }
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
