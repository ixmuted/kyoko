package com.kyoko.app.util

import android.os.Build
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.security.keystore.StrongBoxUnavailableException
import android.util.Log
import java.io.File
import java.io.FileOutputStream
import java.security.KeyStore
import java.security.SecureRandom
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

/**
 * Seals Kyoko's 256-bit at-rest master key inside hardware-backed Android Keystore
 * (preferring StrongBox when available, with TEE fallback).
 *
 * Legacy plaintext `.kyoko_aes256.key` files are transparently migrated into
 * `.kyoko_aes256.key.sealed` and securely wiped from disk.
 */
object AndroidKeystoreSealer {
    private const val TAG = "KyokoKeystore"
    private const val ANDROID_KEYSTORE = "AndroidKeyStore"
    private const val KEY_ALIAS = "kyoko_at_rest_master_wrap_v1"
    private val SEALED_MAGIC = "KYOKO-AKS-V1:".toByteArray(Charsets.US_ASCII)
    private const val GCM_IV_LEN = 12
    private const val GCM_TAG_BITS = 128

    @Synchronized
    fun loadOrCreateMasterKey(stateDir: String): ByteArray? {
        return try {
            val keysDir = File(File(stateDir, "security"), "keys").apply { mkdirs() }
            val sealedFile = File(keysDir, ".kyoko_aes256.key.sealed")
            val legacyFile = File(keysDir, ".kyoko_aes256.key")

            val wrapKey = getOrCreateKeystoreKey() ?: return null

            if (sealedFile.isFile) {
                val blob = sealedFile.readBytes()
                val unsealed = unseal(wrapKey, blob)
                if (unsealed != null && unsealed.size == 32) {
                    if (legacyFile.isFile) wipeAndDelete(legacyFile)
                    return unsealed
                }
            }

            // Migrate legacy raw 32-byte key if present, else generate a fresh 256-bit key.
            val masterKey: ByteArray = if (legacyFile.isFile) {
                val raw = legacyFile.readBytes()
                if (raw.size == 32) raw else generateRandomKey()
            } else {
                generateRandomKey()
            }

            val sealedBlob = seal(wrapKey, masterKey)
            atomicWritePrivate(sealedFile, sealedBlob)
            if (legacyFile.isFile) {
                wipeAndDelete(legacyFile)
            }
            masterKey
        } catch (t: Throwable) {
            Log.w(TAG, "Keystore sealing unavailable (${t.javaClass.simpleName}); falling back to sandbox key file")
            null
        }
    }

    private fun generateRandomKey(): ByteArray = ByteArray(32).also { SecureRandom().nextBytes(it) }

    private fun getOrCreateKeystoreKey(): SecretKey? {
        val ks = KeyStore.getInstance(ANDROID_KEYSTORE).apply { load(null) }
        (ks.getKey(KEY_ALIAS, null) as? SecretKey)?.let { return it }

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            try {
                return generateKeystoreKey(strongBox = true)
            } catch (_: StrongBoxUnavailableException) {
                // Device has no StrongBox secure element; fall back to TEE-backed Keystore.
            } catch (_: Throwable) {
                // Fall back to standard TEE-backed Keystore.
            }
        }
        return generateKeystoreKey(strongBox = false)
    }

    private fun generateKeystoreKey(strongBox: Boolean): SecretKey {
        val kg = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, ANDROID_KEYSTORE)
        val builder = KeyGenParameterSpec.Builder(
            KEY_ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .setRandomizedEncryptionRequired(true)

        if (strongBox && Build.VERSION.SDK_INT >= Build.VERSION_CODES.P) {
            builder.setIsStrongBoxBacked(true)
        }
        kg.init(builder.build())
        return kg.generateKey()
    }

    private fun seal(wrapKey: SecretKey, masterKey: ByteArray): ByteArray {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, wrapKey)
        val iv = cipher.iv
        require(iv.size == GCM_IV_LEN) { "Unexpected GCM IV length: ${iv.size}" }
        val ct = cipher.doFinal(masterKey)
        return ByteArray(SEALED_MAGIC.size + iv.size + ct.size).apply {
            System.arraycopy(SEALED_MAGIC, 0, this, 0, SEALED_MAGIC.size)
            System.arraycopy(iv, 0, this, SEALED_MAGIC.size, iv.size)
            System.arraycopy(ct, 0, this, SEALED_MAGIC.size + iv.size, ct.size)
        }
    }

    private fun unseal(wrapKey: SecretKey, blob: ByteArray): ByteArray? {
        if (blob.size <= SEALED_MAGIC.size + GCM_IV_LEN + 16) return null
        for (i in SEALED_MAGIC.indices) {
            if (blob[i] != SEALED_MAGIC[i]) return null
        }
        val ivStart = SEALED_MAGIC.size
        val ctStart = ivStart + GCM_IV_LEN
        val iv = blob.copyOfRange(ivStart, ctStart)
        val ct = blob.copyOfRange(ctStart, blob.size)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, wrapKey, GCMParameterSpec(GCM_TAG_BITS, iv))
        return cipher.doFinal(ct)
    }

    private fun atomicWritePrivate(target: File, data: ByteArray) {
        val tmp = File(target.parentFile, ".kyoko_aks_${System.nanoTime()}.tmp")
        FileOutputStream(tmp).use { out ->
            out.write(data)
            out.fd.sync()
        }
        tmp.setReadable(false, false)
        tmp.setReadable(true, true)
        tmp.setWritable(false, false)
        tmp.setWritable(true, true)
        if (!tmp.renameTo(target)) {
            tmp.copyTo(target, overwrite = true)
            tmp.delete()
        }
        target.setReadable(false, false)
        target.setReadable(true, true)
        target.setWritable(false, false)
        target.setWritable(true, true)
    }

    private fun wipeAndDelete(file: File) {
        try {
            val len = file.length().coerceIn(0L, 4096L).toInt()
            if (len > 0) {
                FileOutputStream(file).use { out ->
                    out.write(ByteArray(len))
                    out.fd.sync()
                }
            }
        } catch (_: Throwable) {
        } finally {
            file.delete()
        }
    }
}
