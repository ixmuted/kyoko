package com.kyoko.app.util

import android.content.Context
import android.content.Intent
import android.net.Uri
import java.io.File
import java.security.MessageDigest

/**
 * Local-only SHA-256 hash lookup helper for VirusTotal.
 * Never uploads the user's file; only computes its SHA-256 fingerprint locally
 * and opens the public VirusTotal hash report page in the browser.
 */
object VirusTotalHelper {
    private const val PREFS_NAME = "kyoko_ui_prefs"
    private const val KEY_ENABLED = "virus_total_hash_check"

    fun isEnabled(context: Context): Boolean =
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .getBoolean(KEY_ENABLED, false)

    fun setEnabled(context: Context, enabled: Boolean) {
        context.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .edit()
            .putBoolean(KEY_ENABLED, enabled)
            .apply()
    }

    fun sha256(file: File): String {
        val digest = MessageDigest.getInstance("SHA-256")
        val buf = ByteArray(64 * 1024)
        file.inputStream().use { input ->
            while (true) {
                val n = input.read(buf)
                if (n <= 0) break
                digest.update(buf, 0, n)
            }
        }
        return digest.digest().joinToString("") { "%02x".format(it) }
    }

    fun openHashReport(context: Context, sha256Hex: String): Boolean {
        val url = "https://www.virustotal.com/gui/file/$sha256Hex"
        return runCatching {
            val intent = Intent(Intent.ACTION_VIEW, Uri.parse(url)).apply {
                addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            }
            context.startActivity(intent)
            true
        }.getOrDefault(false)
    }
}
