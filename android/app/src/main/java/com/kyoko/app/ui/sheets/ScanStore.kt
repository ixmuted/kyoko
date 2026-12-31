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
    private const val MAX_CACHED_SCANS = 40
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
            _states.update { cur ->
                val next = LinkedHashMap<String, JobScanState>(cur.size + 1)
                next.putAll(cur)
                next[jobId] = JobScanState.Done(result)
                while (next.size > MAX_CACHED_SCANS) {
                    val evictKey = next.entries.firstOrNull { it.value is JobScanState.Done }?.key ?: break
                    next.remove(evictKey)
                }
                next
            }
        }
    }

    fun clear(jobId: String) {
        _states.update { it - jobId }
    }
}
