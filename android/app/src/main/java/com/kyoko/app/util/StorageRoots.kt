package com.kyoko.app.util

import android.content.Context
import android.os.Environment
import java.io.File

/** Directories that hold many transfers and therefore must never be treated as one transfer's content. */
object StorageRoots {
    fun privateDownloadDir(context: Context): File =
        File(context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: context.filesDir, "Kyoko")

    @Suppress("DEPRECATION")
    fun publicDownloadDir(): File =
        File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Kyoko")

    fun stateRoots(context: Context): List<String> = listOfNotNull(
        File(context.filesDir, "kyoko_state").absolutePath,
        File(context.filesDir, "state").absolutePath,
        context.cacheDir.absolutePath,
        context.externalCacheDir?.absolutePath,
    )

    @Suppress("DEPRECATION")
    fun all(context: Context, configuredDir: String): List<String> = listOfNotNull(
        configuredDir,
        privateDownloadDir(context).absolutePath,
        publicDownloadDir().absolutePath,
        publicDownloadDir().parent,
        Environment.getExternalStorageDirectory().absolutePath,
        context.filesDir.absolutePath,
        File(context.filesDir, "kyoko_state").absolutePath,
        File(context.filesDir, "upload_staging").absolutePath,
        context.cacheDir.absolutePath,
        context.externalCacheDir?.absolutePath,
    ) + listOf(
        Environment.DIRECTORY_DOCUMENTS,
        Environment.DIRECTORY_DCIM,
        Environment.DIRECTORY_MOVIES,
        Environment.DIRECTORY_MUSIC,
        Environment.DIRECTORY_PICTURES,
    ).map { Environment.getExternalStoragePublicDirectory(it).absolutePath }
}
