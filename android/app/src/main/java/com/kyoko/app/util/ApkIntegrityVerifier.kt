package com.kyoko.app.util

import android.content.Context
import android.content.pm.PackageManager
import android.os.Build
import com.kyoko.app.BuildConfig
import java.security.MessageDigest

/**
 * Verifies the installed APK's signing certificate SHA-256 fingerprint against the
 * build-time secret `KYOKO_RELEASE_CERT_SHA256` (injected into `BuildConfig.EXPECTED_SIGNING_CERT_SHA256`).
 *
 * - Debug builds and builds where `KYOKO_RELEASE_CERT_SHA256` is not configured are allowed.
 * - Release builds with a configured fingerprint refuse to run if repacked / re-signed
 *   with a different certificate.
 * - Supports comma-separated fingerprints (e.g., sideload release key + Google Play App Signing key).
 */
object ApkIntegrityVerifier {
    sealed class Result {
        data object Verified : Result()
        data class Tampered(val installedFingerprints: List<String>) : Result()
    }

    fun verify(context: Context): Result {
        if (BuildConfig.DEBUG) return Result.Verified
        val expectedRaw = BuildConfig.EXPECTED_SIGNING_CERT_SHA256.trim()
        if (expectedRaw.isEmpty()) return Result.Verified

        val expectedSet = parseFingerprints(expectedRaw)
        if (expectedSet.isEmpty()) return Result.Tampered(emptyList())

        val installed = getInstalledSignerSha256List(context)
        if (installed.isEmpty()) {
            return Result.Tampered(emptyList())
        }

        val matched = installed.any { actual ->
            val actualBytes = actual.toByteArray(Charsets.US_ASCII)
            expectedSet.any { exp ->
                MessageDigest.isEqual(actualBytes, exp.toByteArray(Charsets.US_ASCII))
            }
        }
        return if (matched) Result.Verified else Result.Tampered(installed)
    }

    internal fun parseFingerprints(raw: String): List<String> =
        raw.split(',', ';', '\n', ' ')
            .map { token ->
                token.trim()
                    .replace(":", "")
                    .uppercase()
            }
            .filter { it.length == 64 && it.all { ch -> ch in '0'..'9' || ch in 'A'..'F' } }
            .distinct()

    private fun getInstalledSignerSha256List(context: Context): List<String> {
        val pm = context.packageManager ?: return emptyList()
        val pkg = context.packageName
        val certBytesList: List<ByteArray> = runCatching {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
                val flags = PackageManager.GET_SIGNING_CERTIFICATES
                val info = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
                    pm.getPackageInfo(pkg, PackageManager.PackageInfoFlags.of(flags.toLong()))
                } else {
                    @Suppress("DEPRECATION")
                    pm.getPackageInfo(pkg, flags)
                }
                val signingInfo = info.signingInfo ?: return@runCatching emptyList()
                val signers = if (signingInfo.hasMultipleSigners()) {
                    signingInfo.apkContentsSigners
                } else {
                    signingInfo.signingCertificateHistory
                }
                signers?.map { it.toByteArray() } ?: emptyList()
            } else {
                @Suppress("DEPRECATION")
                val info = pm.getPackageInfo(pkg, PackageManager.GET_SIGNATURES)
                @Suppress("DEPRECATION")
                info.signatures?.map { it.toByteArray() } ?: emptyList()
            }
        }.getOrDefault(emptyList())

        val sha256 = MessageDigest.getInstance("SHA-256")
        return certBytesList.mapNotNull { bytes ->
            runCatching {
                val digest = sha256.digest(bytes)
                digest.joinToString("") { b -> "%02X".format(b) }
            }.getOrNull()
        }.distinct()
    }
}
