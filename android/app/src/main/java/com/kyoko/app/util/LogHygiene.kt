package com.kyoko.app.util

object LogHygiene {
    private val proxyCredsRe = Regex(
        """\b(https?|socks5h?|socks4a?|ftp)://([^/\s:@"'<>]+):([^/\s@"'<>]+)@""",
        RegexOption.IGNORE_CASE,
    )
    private val proxyUrlRe = Regex(
        """\b(socks5h?|socks4a?)://[^\s"'<>]+""",
        RegexOption.IGNORE_CASE,
    )
    private val proxyFieldRe = Regex(
        """(\b(?:proxy_url|tor_socks5_proxy|http_proxy|https_proxy|all_proxy)\s*[:=]\s*)([^\s,;'"&}]+)""",
        RegexOption.IGNORE_CASE,
    )
    private val tokenFieldRe = Regex(
        """(\b(?:kyoko_session|x-kyoko-token|authorization|bearer|api[_-]?token|ext[_-]?token|passphrase|password|secret(?:_key)?|access_token|refresh_token)\s*[:=]\s*)(?:bearer\s+)?([^\s,;'"&}]+)""",
        RegexOption.IGNORE_CASE,
    )
    private val queryParamRe = Regex(
        """([?&](?:q|query|search|search_query|keyword|token|key|secret|pass|password|auth|dn)=)([^&#\s"']+)""",
        RegexOption.IGNORE_CASE,
    )

    fun sanitize(message: String?): String {
        if (message.isNullOrEmpty()) return ""
        var s = proxyCredsRe.replace(message, "$1://[REDACTED]@")
        s = proxyUrlRe.replace(s, "$1://[REDACTED_PROXY]")
        s = proxyFieldRe.replace(s, "$1[REDACTED_PROXY]")
        s = tokenFieldRe.replace(s, "$1[REDACTED]")
        s = queryParamRe.replace(s, "$1[REDACTED]")
        return s
    }
}
