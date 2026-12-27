package com.kyoko.app

import com.kyoko.app.util.UpdateNotifier
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class UpdateNotifierTest {
    private val dayMs = 24L * 60L * 60L * 1000L

    @Test
    fun notifiesImmediatelyWhenNewUpdateArrives() {
        assertTrue(
            UpdateNotifier.shouldNotify(
                latestVersion = "1.5.0",
                currentVersion = "1.4.0",
                lastNotifiedVersion = "",
                lastNotifiedAtMs = 0L,
                nowMs = 1_000_000L,
            ),
        )
    }

    @Test
    fun suppressesSameVersionWithin14Days() {
        val t0 = 100L * dayMs
        assertFalse(
            UpdateNotifier.shouldNotify(
                latestVersion = "1.5.0",
                currentVersion = "1.4.0",
                lastNotifiedVersion = "1.5.0",
                lastNotifiedAtMs = t0,
                nowMs = t0 + 13L * dayMs,
            ),
        )
    }

    @Test
    fun repeatsSameVersionAfter14Days() {
        val t0 = 100L * dayMs
        assertTrue(
            UpdateNotifier.shouldNotify(
                latestVersion = "1.5.0",
                currentVersion = "1.4.0",
                lastNotifiedVersion = "1.5.0",
                lastNotifiedAtMs = t0,
                nowMs = t0 + 14L * dayMs,
            ),
        )
    }

    @Test
    fun notifiesImmediatelyWhenEvenNewerVersionArrives() {
        val t0 = 100L * dayMs
        assertTrue(
            UpdateNotifier.shouldNotify(
                latestVersion = "1.6.0",
                currentVersion = "1.4.0",
                lastNotifiedVersion = "1.5.0",
                lastNotifiedAtMs = t0,
                nowMs = t0 + 2L * dayMs,
            ),
        )
    }

    @Test
    fun doesNotNotifyWhenAlreadyUpdated() {
        assertFalse(
            UpdateNotifier.shouldNotify(
                latestVersion = "1.4.0",
                currentVersion = "1.4.0",
                lastNotifiedVersion = "",
                lastNotifiedAtMs = 0L,
                nowMs = 100L * dayMs,
            ),
        )
    }
}
