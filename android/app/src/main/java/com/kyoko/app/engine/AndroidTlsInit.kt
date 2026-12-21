package com.kyoko.app.engine

import android.content.Context

object AndroidTlsInit {
    @Volatile
    private var initialized = false

    fun init(context: Context) {
        if (initialized) return
        synchronized(this) {
            if (initialized) return
            runCatching {
                System.loadLibrary("kyoko_core")
                nativeInit(context.applicationContext)
                initialized = true
            }
        }
    }

    @JvmStatic
    private external fun nativeInit(context: Context)
}
