package com.kyoko.app

import android.app.Application
import com.kyoko.app.engine.KyokoEngineClient
import com.kyoko.app.engine.KyokoRepository
import com.kyoko.app.service.KyokoService
import com.kyoko.app.service.NotificationHelper

class KyokoApplication : Application() {
    val client: KyokoEngineClient by lazy {
        KyokoRepository(this)
    }

    override fun onCreate() {
        super.onCreate()
        NotificationHelper.ensureChannels(this)
    }

    fun startEngineService() {
        runCatching {
            KyokoService.start(this)
        }
    }
}
