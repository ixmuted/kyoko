package com.kyoko.app.ui.sheets

import com.kyoko.app.engine.SecurityScanUi
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

sealed interface JobScanState {
    data object Idle : JobScanState
    data class Running(val startedAtMs: Long) : JobScanState
    data class Done(val result: SecurityScanUi) : JobScanState
}

/**
 * Process-lifetime security scan store so scans keep running and preserve
 * results even when the user closes the Inspector sheet or changes tabs.
 */
object ScanStore {
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.IO)
    private val _states = MutableStateFlow<Map<String, JobScanState>>(emptyMap())
    val states: StateFlow<Map<String, JobScanState>> = _states.asStateFlow()

    fun startScan(jobId: String, runner: suspend (String) -> SecurityScanUi) {
        val current = _states.value[jobId]
        if (current is JobScanState.Running) return
        _states.update { it + (jobId to JobScanState.Running(System.currentTimeMillis())) }
        scope.launch {
            val result = runCatching { runner(jobId) }.getOrElse { err ->
                SecurityScanUi(
                    ok = false,
                    error = err.message ?: "Security check failed",
                )
            }
            _states.update { it + (jobId to JobScanState.Done(result)) }
        }
    }

    fun clear(jobId: String) {
        _states.update { it - jobId }
    }
}
