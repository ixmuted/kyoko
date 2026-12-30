package com.kyoko.app

import com.kyoko.app.ui.sheets.base32BtihToHex
import com.kyoko.app.ui.sheets.extractNormalizedTorrentKeys
import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class SearchTorrentKeysTest {
    @Test
    fun base32BtihConvertsToLowercaseHex() {
        // 32 'A's in Base32 = 20 zero bytes = 40 '0's in hex
        assertEquals("0".repeat(40), base32BtihToHex("AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"))
        // Invalid lengths or characters return empty string
        assertEquals("", base32BtihToHex("ABC"))
        assertEquals("", base32BtihToHex("1".repeat(32)))
    }

    @Test
    fun extractNormalizedTorrentKeysMatchesHexAndBase32() {
        val hexHash = "2c6b6858d61da9543d4231a71db4b1c9264b0685"
        val b32 = "FRVWQWGWDWUVIPKCGGTR3NFRZETEWBUF"
        val keysFromHex = extractNormalizedTorrentKeys(hexHash, "")
        val keysFromB32 = extractNormalizedTorrentKeys("", "magnet:?xt=urn:btih:$b32&dn=Ubuntu")

        assertTrue(hexHash in keysFromHex)
        assertTrue(hexHash in keysFromB32)
        assertTrue(keysFromHex.any { it in keysFromB32 })
    }

    @Test
    fun extractNormalizedTorrentKeysHandlesV2AndHttpTorrentUrls() {
        val v2 = "1220" + "ab".repeat(32)
        val v2Keys = extractNormalizedTorrentKeys("", "magnet:?xt=urn:btmh:$v2")
        assertTrue(v2 in v2Keys)

        val urlKeys = extractNormalizedTorrentKeys("", "https://archive.org/download/item/item_archive.torrent")
        assertTrue(urlKeys.isEmpty())
    }

    @Test
    fun widgetShortTitleShowsExtraLettersCleanly() {
        val shortened = com.kyoko.app.widget.KyokoDownloadsWidgetProvider.shortTitle(
            "[SubsPlease] Jujutsu Kaisen - S02E01 1080p",
        )
        assertTrue("Expected >= 25 chars in '$shortened'", shortened.length >= 25)
    }

    @Test
    fun apiKeyValidatorEnforcesKillSwitchAndProxy() {
        val blocked = kotlinx.coroutines.runBlocking {
            com.kyoko.app.util.ApiKeyValidator.verifyVirusTotal(
                "a".repeat(64),
                com.kyoko.app.engine.AppSettingsUi(privacyKillSwitch = true, proxyUrl = ""),
            )
        }
        assertTrue(!blocked.ok)
    }
}
