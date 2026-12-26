package com.kyoko.app

import com.kyoko.app.engine.extractConciseErrorCause
import com.kyoko.app.engine.friendlyError
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test

class FriendlyErrorTest {
    @Test
    fun friendlyError_preservesDnsAndTlsCausesInsteadOfHidingThem() {
        val dns = friendlyError(
            "BitSearch: error sending request for url (https://bitsearch.eu/api/v1/search?q=ubuntu): client error (Connect): dns error: failed to lookup address information: No address associated with hostname",
            "Search failed.",
        )
        assertTrue("expected source name in '$dns'", dns.startsWith("BitSearch is unreachable — "))
        assertTrue("expected DNS detail in '$dns'", dns.contains("dns error", ignoreCase = true))

        val tls = friendlyError(
            "BitSearch: error sending request for url (https://bitsearch.eu/): client error (Connect): invalid peer certificate: UnknownIssuer",
            "Search failed.",
        )
        assertTrue("expected TLS headline in '$tls'", tls.startsWith("BitSearch network TLS error — "))
        assertTrue("expected TLS detail in '$tls'", tls.contains("UnknownIssuer"))
    }

    @Test
    fun friendlyError_preservesSsrfAndHttpStatusMessages() {
        val ssrf = "Blocked non-public IP (169.254.169.254) by SSRF guard."
        assertEquals(ssrf, friendlyError(ssrf, "Action failed."))

        val http = "BitSearch returned HTTP 503"
        assertEquals(http, friendlyError(http, "Search failed."))
    }

    @Test
    fun friendlyError_fallsBackWhenReqwestHasNoExtraDetail() {
        assertNull(extractConciseErrorCause("BitSearch: error sending request for url (https://bitsearch.eu/)"))
        val msg = friendlyError(
            "BitSearch: error sending request for url (https://bitsearch.eu/)",
            "Search failed.",
        )
        assertEquals(
            "BitSearch is unreachable or blocked on this network — try All sources, DoH, or VPN.",
            msg,
        )
    }
}
