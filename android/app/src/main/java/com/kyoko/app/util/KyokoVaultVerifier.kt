package com.kyoko.app.util

import android.util.Base64
import org.json.JSONObject
import java.security.MessageDigest
import javax.crypto.Mac
import javax.crypto.spec.SecretKeySpec

data class VaultVerifyResult(
    val ok: Boolean,
    val badge: String = "",
    val featureCode: String = "",
    val isLegacy: Boolean = false,
    val error: String = "",
)

/**
 * Pre-decryption verifier for Kyoko encrypted backup vaults.
 * Rejects non-JSON files, foreign JSON documents, corrupted parameters, and tampered v2 origin seals
 * before prompting the user for a passphrase.
 */
object KyokoVaultVerifier {
    private const val FORMAT_V1 = "KYOKO-E2EE-VAULT-1"
    private const val FORMAT_V2 = "KYOKO-E2EE-VAULT-2"
    private const val ORIGIN_V2 = "kyoko.vault"
    private val ENVELOPE_SEAL_KEY = "KYOKO::VAULT-ORIGIN-SEAL::V2".toByteArray(Charsets.US_ASCII)
    private val FEATURE_CODE_REGEX = Regex("^KYK-[0-9A-Fa-f]{16}$")
    private val HEX_128_REGEX = Regex("^[0-9a-fA-F]{128}$")

    fun isJsonFileName(name: String?): Boolean {
        val clean = name?.trim()?.lowercase().orEmpty()
        return clean.endsWith(".json")
    }

    fun verify(fileName: String?, rawJson: String): VaultVerifyResult {
        if (!fileName.isNullOrBlank() && !isJsonFileName(fileName)) {
            return VaultVerifyResult(
                ok = false,
                error = "Only .json encrypted backup files are accepted.",
            )
        }
        val trimmed = rawJson.trim()
        if (!trimmed.startsWith("{") || !trimmed.endsWith("}")) {
            return VaultVerifyResult(
                ok = false,
                error = "Selected file is not a valid JSON backup.",
            )
        }
        val obj = try {
            JSONObject(trimmed)
        } catch (_: Throwable) {
            return VaultVerifyResult(ok = false, error = "Selected file is not valid JSON.")
        }

        val format = obj.optString("format", "")
        val isV2 = when (format) {
            FORMAT_V2 -> true
            FORMAT_V1 -> false
            else -> return VaultVerifyResult(
                ok = false,
                error = "Not a genuine Kyoko vault file.",
            )
        }

        val algo = obj.optString("algorithm", "")
        if (algo.isNotEmpty() && algo != "AES-256-GCM+ARGON2ID" && algo != "AES-256-GCM+PBKDF2-SHA512") {
            return VaultVerifyResult(ok = false, error = "Unsupported Kyoko vault algorithm.")
        }

        val salt = decodeB64(obj.optString("salt_b64", ""))
            ?: return VaultVerifyResult(ok = false, error = "Corrupted vault salt.")
        if (salt.size != 16) {
            return VaultVerifyResult(ok = false, error = "Invalid vault salt length.")
        }
        val nonce = decodeB64(obj.optString("nonce_b64", ""))
            ?: return VaultVerifyResult(ok = false, error = "Corrupted vault nonce.")
        if (nonce.size != 12) {
            return VaultVerifyResult(ok = false, error = "Invalid vault nonce length.")
        }
        val ct = decodeB64(obj.optString("ciphertext_b64", ""))
            ?: return VaultVerifyResult(ok = false, error = "Corrupted vault ciphertext.")
        if (ct.size < 16) {
            return VaultVerifyResult(ok = false, error = "Incomplete vault ciphertext.")
        }

        val shaExpected = obj.optString("sha512", "").lowercase()
        if (shaExpected.isNotEmpty()) {
            val actualSha = sha512Hex(ct)
            if (!MessageDigest.isEqual(actualSha.toByteArray(Charsets.US_ASCII), shaExpected.toByteArray(Charsets.US_ASCII))) {
                return VaultVerifyResult(ok = false, error = "Vault verification failed: checksum mismatch.")
            }
        } else if (isV2) {
            return VaultVerifyResult(ok = false, error = "Vault verification failed: missing SHA-512 digest.")
        }

        if (isV2) {
            if (obj.optString("kyoko_origin", "") != ORIGIN_V2) {
                return VaultVerifyResult(ok = false, error = "Vault verification failed: file was not created by Kyoko.")
            }
            val featureCode = obj.optString("feature_code", "")
            if (!FEATURE_CODE_REGEX.matches(featureCode)) {
                return VaultVerifyResult(ok = false, error = "Vault verification failed: invalid Kyoko feature code.")
            }
            val seal = obj.optString("kyoko_seal", "").lowercase()
            if (!HEX_128_REGEX.matches(seal)) {
                return VaultVerifyResult(ok = false, error = "Vault verification failed: missing Kyoko origin seal.")
            }
            val vaultMac = obj.optString("vault_mac", "")
            if (!HEX_128_REGEX.matches(vaultMac)) {
                return VaultVerifyResult(ok = false, error = "Vault verification failed: missing vault MAC.")
            }
            val expectedSeal = computeKyokoSeal(
                algorithm = algo.ifEmpty { "AES-256-GCM+ARGON2ID" },
                featureCode = featureCode,
                salt = salt,
                nonce = nonce,
                ct = ct,
            )
            if (!MessageDigest.isEqual(expectedSeal.toByteArray(Charsets.US_ASCII), seal.toByteArray(Charsets.US_ASCII))) {
                return VaultVerifyResult(ok = false, error = "Vault verification failed: invalid Kyoko authenticity seal.")
            }
            return VaultVerifyResult(
                ok = true,
                badge = "Verified Kyoko Vault • $featureCode",
                featureCode = featureCode,
                isLegacy = false,
            )
        }

        return VaultVerifyResult(
            ok = true,
            badge = "Verified Kyoko Vault (Legacy v1)",
            isLegacy = true,
        )
    }

    private fun decodeB64(raw: String): ByteArray? {
        if (raw.isBlank()) return null
        return try {
            Base64.decode(raw, Base64.DEFAULT)
        } catch (_: Throwable) {
            null
        }
    }

    private fun sha512Hex(bytes: ByteArray): String {
        val digest = MessageDigest.getInstance("SHA-512").digest(bytes)
        return bytesToHex(digest)
    }

    private fun computeKyokoSeal(
        algorithm: String,
        featureCode: String,
        salt: ByteArray,
        nonce: ByteArray,
        ct: ByteArray,
    ): String {
        val mac = Mac.getInstance("HmacSHA512")
        mac.init(SecretKeySpec(ENVELOPE_SEAL_KEY, "HmacSHA512"))
        mac.update(FORMAT_V2.toByteArray(Charsets.US_ASCII))
        mac.update("|".toByteArray(Charsets.US_ASCII))
        mac.update(algorithm.toByteArray(Charsets.US_ASCII))
        mac.update("|".toByteArray(Charsets.US_ASCII))
        mac.update(featureCode.toByteArray(Charsets.US_ASCII))
        mac.update("|".toByteArray(Charsets.US_ASCII))
        mac.update(salt)
        mac.update(nonce)
        mac.update(ct)
        return bytesToHex(mac.doFinal())
    }

    private fun bytesToHex(bytes: ByteArray): String {
        val hexChars = "0123456789abcdef"
        val out = StringBuilder(bytes.size * 2)
        for (b in bytes) {
            val v = b.toInt() and 0xFF
            out.append(hexChars[v ushr 4])
            out.append(hexChars[v and 0x0F])
        }
        return out.toString()
    }
}
