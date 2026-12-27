package com.kyoko.app

import com.kyoko.app.ui.screens.settings.MAX_VAULT_JSON_BYTES
import com.kyoko.app.ui.screens.settings.readBoundedVaultJson
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Test
import java.io.ByteArrayInputStream

class VaultFileIoTest {
    @Test
    fun readsValidUtf8VaultWithinLimit() {
        val sample = "{\"format\":\"KYOKO-E2EE-VAULT-1\"}"
        val out = readBoundedVaultJson(ByteArrayInputStream(sample.toByteArray(Charsets.UTF_8)))
        assertEquals(sample, out)
    }

    @Test
    fun allowsExactMaxByteLimit() {
        val exact = "a".repeat(MAX_VAULT_JSON_BYTES)
        val out = readBoundedVaultJson(ByteArrayInputStream(exact.toByteArray(Charsets.UTF_8)))
        assertEquals(MAX_VAULT_JSON_BYTES, out.length)
    }

    @Test
    fun rejectsOversizedVaultFile() {
        val oversized = ByteArray(MAX_VAULT_JSON_BYTES + 1) { 'x'.code.toByte() }
        assertThrows(IllegalArgumentException::class.java) {
            readBoundedVaultJson(ByteArrayInputStream(oversized))
        }
    }

    @Test
    fun rejectsBlankVaultFile() {
        assertThrows(IllegalArgumentException::class.java) {
            readBoundedVaultJson(ByteArrayInputStream("   \n\t ".toByteArray(Charsets.UTF_8)))
        }
    }
}
