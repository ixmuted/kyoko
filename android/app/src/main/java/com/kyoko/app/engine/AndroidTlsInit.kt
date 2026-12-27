package com.kyoko.app.engine

import android.content.Context
import android.util.Log
import com.kyoko.app.util.LogHygiene

object AndroidTlsInit {
    private const val TAG = "AndroidTlsInit"

    @Volatile
    private var initialized = false

    fun init(context: Context) {
        if (initialized) return
        synchronized(this) {
            if (initialized) return
            try {
                System.loadLibrary("kyoko_core")
                nativeInit(context.applicationContext)
                initialized = true
            } catch (t: Throwable) {
                Log.e(TAG, "TLS init failed: ${t.javaClass.simpleName}: ${LogHygiene.sanitize(t.message)}")
            }
        }
    }

    @JvmStatic
    private external fun nativeInit(context: Context)
}
