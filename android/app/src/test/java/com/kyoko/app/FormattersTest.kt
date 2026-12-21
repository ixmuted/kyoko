package com.kyoko.app

import com.kyoko.app.theme.KyokoFontPreset
import com.kyoko.app.util.Formatters
import com.kyoko.app.util.UpdateChecker
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class FormattersTest {
    @Test
    fun formatBytes_scalesUnitsCleanly() {
        assertEquals("0 B", Formatters.formatBytes(0))
        assertEquals("512 B", Formatters.formatBytes(512))
        assertEquals("1.50 KB", Formatters.formatBytes(1536))
        assertEquals("25.0 MB", Formatters.formatBytes(25L * 1024 * 1024))
        assertEquals("2.50 GB", Formatters.formatBytes((2.5 * 1024 * 1024 * 1024).toLong()))
    }

    @Test
    fun formatSpeed_andEta_behaveDeterministically() {
        assertEquals("0 B/s", Formatters.formatSpeed(0.0))
        assertEquals("4.2 MB/s", Formatters.formatSpeed(4.2 * 1024 * 1024))
        assertEquals("45s", Formatters.formatEta(45))
        assertEquals("3m 12s", Formatters.formatEta(192))
        assertEquals("2h 5m", Formatters.formatEta(2 * 3600 + 300))
        assertEquals("—", Formatters.formatEta(-1))
    }

    @Test
    fun compareSemVer_handlesMultiPartAndVPrefix() {
        assertTrue(UpdateChecker.compareSemVer("1.3.0", "1.2.0") > 0)
        assertTrue(UpdateChecker.compareSemVer("1.2.0", "1.2.0") == 0)
        assertTrue(UpdateChecker.compareSemVer("1.1.9", "1.2.0") < 0)
    }

    @Test
    fun fontPresets_resolveCuratedKeys() {
        assertEquals(KyokoFontPreset.EDITORIAL, KyokoFontPreset.fromKey("editorial"))
        assertEquals(KyokoFontPreset.MODERN, KyokoFontPreset.fromKey("sans"))
        assertEquals(KyokoFontPreset.SERIF, KyokoFontPreset.fromKey("serif"))
        assertEquals(KyokoFontPreset.SYSTEM, KyokoFontPreset.fromKey("system"))
        assertEquals(KyokoFontPreset.EDITORIAL, KyokoFontPreset.fromKey("unknown"))
    }
}
