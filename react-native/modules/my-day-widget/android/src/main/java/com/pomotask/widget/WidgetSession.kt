package com.pomotask.widget

import android.content.Context
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.AtomicFile
import org.json.JSONObject
import java.io.File
import java.io.FileNotFoundException
import java.security.GeneralSecurityException
import java.security.KeyStore
import java.util.UUID
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

internal object WidgetSession {
    private const val KEY_ALIAS = "com.pomotask.widget.session"
    private const val IV_BYTES = 12

    @Synchronized
    fun read(context: Context): JSONObject? {
        val encrypted = try {
            file(context).readFully()
        } catch (_: FileNotFoundException) {
            return null
        }
        if (encrypted.size <= IV_BYTES) return null
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        val key = keyStore().getKey(KEY_ALIAS, null) as? SecretKey ?: return null
        val session = try {
            cipher.init(Cipher.DECRYPT_MODE, key, GCMParameterSpec(128, encrypted, 0, IV_BYTES))
            cipher.updateAAD(BuildConfig.API_BASE_URL.toByteArray(Charsets.UTF_8))
            JSONObject(cipher.doFinal(encrypted, IV_BYTES, encrypted.size - IV_BYTES).toString(Charsets.UTF_8))
        } catch (_: GeneralSecurityException) {
            return null
        }
        return session
    }

    @Synchronized
    fun start(context: Context, access: String, refresh: String?) {
        write(context, JSONObject().put("id", UUID.randomUUID().toString())
            .put("access", access).put("refresh", refresh.orEmpty()))
    }

    @Synchronized
    fun update(context: Context, id: String, apply: (JSONObject) -> Unit): Boolean {
        val current = read(context)?.takeIf { it.optString("id") == id } ?: return false
        apply(current)
        write(context, current)
        return true
    }

    @Synchronized
    fun clear(context: Context, id: String? = null) {
        if (id == null || read(context)?.optString("id") == id) file(context).delete()
    }

    private fun write(context: Context, session: JSONObject) {
        val key = keyStore().getKey(KEY_ALIAS, null) as? SecretKey ?: KeyGenerator.getInstance(
            KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore"
        ).run {
            init(KeyGenParameterSpec.Builder(
                KEY_ALIAS, KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT
            ).setBlockModes(KeyProperties.BLOCK_MODE_GCM)
                .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE).build())
            generateKey()
        }
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, key)
        cipher.updateAAD(BuildConfig.API_BASE_URL.toByteArray(Charsets.UTF_8))
        val encrypted = cipher.iv + cipher.doFinal(session.toString().toByteArray(Charsets.UTF_8))
        val file = file(context)
        val stream = file.startWrite()
        try {
            stream.write(encrypted)
            file.finishWrite(stream)
        } catch (error: Exception) {
            file.failWrite(stream)
            throw error
        }
    }

    private fun file(context: Context) = AtomicFile(File(context.noBackupFilesDir, "my-day-widget.session"))

    private fun keyStore() = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
}
