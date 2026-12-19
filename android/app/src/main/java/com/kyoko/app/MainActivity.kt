package com.kyoko.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ContentValues
import android.provider.DocumentsContract
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.util.Base64
import android.view.View
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.MimeTypeMap
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.app.NotificationCompat
import androidx.core.content.ContextCompat
import androidx.core.splashscreen.SplashScreen.Companion.installSplashScreen
import androidx.core.view.ViewCompat
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.io.FileOutputStream
import java.io.OutputStream
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

class MainActivity : AppCompatActivity() {

    private lateinit var rootView: FrameLayout
    private lateinit var webView: WebView
    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private var pendingIntentUri: Uri? = null

    @Volatile
    private var holdSplash = true
    private var loaded = false

    private val handler = Handler(Looper.getMainLooper())
    private val ioExecutor = Executors.newSingleThreadExecutor()

    private val filePickerLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val cb = filePathCallback ?: return@registerForActivityResult
        filePathCallback = null
        val data = result.data
        val uris = WebChromeClient.FileChooserParams.parseResult(result.resultCode, data)
        if (uris != null) {
            cb.onReceiveValue(uris)
        } else if (result.resultCode == RESULT_OK && data?.clipData != null) {
            val count = data.clipData!!.itemCount
            val picked = Array(count) { idx -> data.clipData!!.getItemAt(idx).uri }
            cb.onReceiveValue(picked)
        } else {
            cb.onReceiveValue(null)
        }
    }

    private val folderPickerLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocumentTree()
    ) { treeUri ->
        val resolved = if (treeUri != null) resolveTreeUriToPath(treeUri) else ""
        val quoted = JSONObject.quote(resolved)
        if (::webView.isInitialized) {
            webView.post {
                webView.evaluateJavascript(
                    "if(window.__onNativeFolderPicked)window.__onNativeFolderPicked($quoted);",
                    null
                )
            }
        }
    }

    private fun resolveTreeUriToPath(treeUri: Uri): String {
        try {
            contentResolver.takePersistableUriPermission(
                treeUri,
                Intent.FLAG_GRANT_READ_URI_PERMISSION or Intent.FLAG_GRANT_WRITE_URI_PERMISSION
            )
        } catch (_: Throwable) {
        }
        return try {
            val docId = DocumentsContract.getTreeDocumentId(treeUri) ?: return ""
            val parts = docId.split(":", limit = 2)
            val vol = parts.getOrNull(0) ?: ""
            val rel = parts.getOrNull(1)?.trimStart('/') ?: ""
            val base = if (vol.equals("primary", ignoreCase = true)) {
                Environment.getExternalStorageDirectory().absolutePath
            } else if (vol.isNotBlank()) {
                "/storage/$vol"
            } else {
                Environment.getExternalStorageDirectory().absolutePath
            }
            if (rel.isBlank()) base else "$base/$rel"
        } catch (_: Throwable) {
            ""
        }
    }

    private val notifPermLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { granted ->
        val flag = if (granted) "true" else "false"
        if (::webView.isInitialized) {
            webView.post {
                webView.evaluateJavascript(
                    "if(window.__onNotifPermResult)window.__onNotifPermResult($flag);",
                    null
                )
            }
        }
    }

    private val readyReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            onServerReady()
        }
    }

    private var transferNotifSeq = 7000

    private fun canPostNotifications(): Boolean {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.TIRAMISU ||
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS) ==
            PackageManager.PERMISSION_GRANTED
    }

    private fun postTransferNotification(title: String, body: String, kind: String) {
        if (!canPostNotifications()) return
        val mgr = getSystemService(NotificationManager::class.java) ?: return
        val openIntent = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MainActivity::class.java).apply {
                flags = Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP
            },
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val isErr = kind == "error"
        val accent = when (kind) {
            "error" -> 0xFFE5604F.toInt()
            "upload" -> 0xFFC6613F.toInt()
            else -> 0xFF3FA878.toInt()
        }
        val builder = NotificationCompat.Builder(this, KyokoService.TRANSFERS_CHANNEL_ID)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setColor(accent)
            .setContentTitle(title.ifBlank { "KYOKO" })
            .setContentText(body)
            .setAutoCancel(true)
            .setContentIntent(openIntent)
            .setCategory(if (isErr) NotificationCompat.CATEGORY_ERROR else NotificationCompat.CATEGORY_STATUS)
            .setPriority(if (isErr) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
        if (body.length > 48) {
            builder.setStyle(NotificationCompat.BigTextStyle().bigText(body))
        }
        val nid = ++transferNotifSeq
        mgr.notify(nid, builder.build())
    }

    inner class NativeBridge {
        @JavascriptInterface
        fun saveToDevice(rawUrl: String?, suggestedName: String?, mimeType: String?) {
            exportToDownloads(rawUrl ?: return, suggestedName, mimeType, null)
        }

        @JavascriptInterface
        fun setTheme(mode: String?) {
            val isLight = mode?.lowercase() == "light"
            getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE).edit()
                .putString("theme", if (isLight) "light" else "dark").apply()
            runOnUiThread { applyThemeColors(isLight) }
        }

        @JavascriptInterface
        fun hasNotifyPermission(): Boolean = canPostNotifications()

        @JavascriptInterface
        fun requestNotifyPermission() {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !canPostNotifications()) {
                runOnUiThread { notifPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS) }
            }
        }

        @JavascriptInterface
        fun notify(title: String?, body: String?, kind: String?) {
            val t = (title ?: "KYOKO").trim().take(120)
            val b = (body ?: "").trim().take(280)
            val k = (kind ?: "success").trim().lowercase()
            runOnUiThread { postTransferNotification(t, b, k) }
        }

        @JavascriptInterface
        fun copyText(text: String?): Boolean {
            return try {
                val cm = getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager ?: return false
                cm.setPrimaryClip(ClipData.newPlainText("KYOKO", text ?: ""))
                true
            } catch (_: Throwable) {
                false
            }
        }

        @JavascriptInterface
        fun readClipboard(): String {
            return try {
                val cm = getSystemService(Context.CLIPBOARD_SERVICE) as? ClipboardManager ?: return ""
                val clip = cm.primaryClip ?: return ""
                if (clip.itemCount <= 0) return ""
                (clip.getItemAt(0).coerceToText(this@MainActivity) ?: "").toString()
            } catch (_: Throwable) {
                ""
            }
        }

        @JavascriptInterface
        fun pickFolder() {
            runOnUiThread {
                try {
                    folderPickerLauncher.launch(null)
                } catch (_: Throwable) {
                    if (::webView.isInitialized) {
                        webView.evaluateJavascript("if(window.__onNativeFolderPicked)window.__onNativeFolderPicked('');", null)
                    }
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)

        WindowCompat.setDecorFitsSystemWindows(window, false)

        splash.setKeepOnScreenCondition { holdSplash }
        handler.postDelayed({ holdSplash = false }, MAX_SPLASH_MS)

        val systemIsLight = getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE)
            .getString("theme", "dark") == "light"

        rootView = FrameLayout(this)
        webView = WebView(this).apply {
            overScrollMode = View.OVER_SCROLL_NEVER
            isHapticFeedbackEnabled = true
            isVerticalScrollBarEnabled = false
            isHorizontalScrollBarEnabled = false
        }
        applyThemeColors(systemIsLight)

        ViewCompat.setOnApplyWindowInsetsListener(rootView) { view, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or WindowInsetsCompat.Type.ime()
            )
            view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            insets
        }

        configureWebView(webView)
        rootView.addView(
            webView,
            FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
        )

        setContentView(rootView)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            notifPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
        }

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (webView.canGoBack()) {
                    webView.goBack()
                } else {
                    moveTaskToBack(true)
                }
            }
        })

        captureIncomingIntent(intent)
        startService(Intent(this, KyokoService::class.java).setAction(KyokoService.ACTION_APP_FOREGROUND))
        pollUntilReady()
    }

    private fun applyThemeColors(isLight: Boolean) {
        val bgColor = Color.parseColor(if (isLight) "#FAF9F5" else "#0B0B0B")
        rootView.setBackgroundColor(bgColor)
        webView.setBackgroundColor(bgColor)
        @Suppress("DEPRECATION")
        window.statusBarColor = bgColor
        @Suppress("DEPRECATION")
        window.navigationBarColor = bgColor
        val controller = WindowInsetsControllerCompat(window, window.decorView)
        controller.isAppearanceLightStatusBars = isLight
        controller.isAppearanceLightNavigationBars = isLight
    }

    override fun onStart() {
        super.onStart()
        val filter = IntentFilter(KyokoService.ACTION_READY)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(readyReceiver, filter, RECEIVER_NOT_EXPORTED)
        } else {
            @Suppress("DEPRECATION")
            registerReceiver(readyReceiver, filter)
        }
        try {
            startService(Intent(this, KyokoService::class.java).setAction(KyokoService.ACTION_APP_FOREGROUND))
        } catch (_: Throwable) {
        }
        if (!KyokoService.isReady) {
            pollUntilReady()
        }
    }

    override fun onStop() {
        try {
            unregisterReceiver(readyReceiver)
        } catch (_: Throwable) {
        }
        try {
            startService(Intent(this, KyokoService::class.java).setAction(KyokoService.ACTION_APP_BACKGROUND))
        } catch (_: Throwable) {
        }
        super.onStop()
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        setIntent(intent)
        captureIncomingIntent(intent)
        if (KyokoService.isReady) {
            dispatchPendingIntent()
        }
    }

    private fun captureIncomingIntent(intent: Intent?) {
        val uri = intent?.data ?: return
        if (uri.scheme == "magnet" || uri.scheme == "content" || uri.scheme == "file") {
            pendingIntentUri = uri
        }
    }

    private var pollCount = 0

    private fun pollUntilReady() {
        if (KyokoService.isReady) {
            onServerReady()
            return
        }
        pollCount++
        if (pollCount > 100 && KyokoService.lastError.isNotBlank() && !loaded) {
            showStartError()
            return
        }
        handler.postDelayed({ pollUntilReady() }, 200)
    }

    private fun showStartError() {
        holdSplash = false
        val msg = android.text.Html.escapeHtml(KyokoService.lastError.take(300))
        val html = "<html><head><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\"><style>" +
            "body{margin:0;background:#0B0B0B;color:#F4F4F4;font-family:sans-serif;display:flex;flex-direction:column;" +
            "align-items:center;justify-content:center;min-height:100vh;padding:24px;box-sizing:border-box;text-align:center}" +
            "h1{font-size:22px;font-weight:600;margin:0 0 8px}p{color:#A3A3A3;font-size:14px;line-height:1.5;margin:0 0 22px;word-break:break-word}" +
            "a{display:block;width:100%;max-width:320px;padding:15px;border-radius:999px;background:#EFEFEF;color:#111;" +
            "font-size:16px;font-weight:600;text-decoration:none}</style></head><body><h1>Kyoko couldn't start</h1><p>" +
            msg + "</p><a href=\"kyoko://retry\">Try again</a></body></html>"
        webView.loadDataWithBaseURL("http://127.0.0.1/", html, "text/html", "utf-8", null)
    }

    private fun retryStart() {
        pollCount = 0
        KyokoService.lastError = ""
        startService(Intent(this, KyokoService::class.java).setAction(KyokoService.ACTION_APP_FOREGROUND))
        pollUntilReady()
    }

    private fun onServerReady() {
        if (!loaded) {
            loaded = true
            webView.loadUrl(KyokoService.baseUrl)
            handler.postDelayed({ holdSplash = false }, 220)
        }
        dispatchPendingIntent()
    }

    private fun dispatchPendingIntent() {
        val uri = pendingIntentUri ?: return
        pendingIntentUri = null
        ioExecutor.execute {
            try {
                val payload = JSONObject()
                if (uri.scheme == "magnet") {
                    payload.put("text", uri.toString())
                } else {
                    val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() }
                    if (bytes != null && bytes.isNotEmpty()) {
                        val fileName = uri.lastPathSegment
                            ?.substringAfterLast('/')
                            ?.ifBlank { "shared.torrent" }
                            ?: "shared.torrent"
                        val fileObj = JSONObject().apply {
                            put("name", fileName)
                            put("content_b64", Base64.encodeToString(bytes, Base64.NO_WRAP))
                        }
                        payload.put("files", JSONArray().put(fileObj))
                    } else {
                        return@execute
                    }
                }
                val endpoint = URL("http://127.0.0.1:${KyokoService.DEFAULT_PORT}/api/add")
                val conn = (endpoint.openConnection() as HttpURLConnection).apply {
                    requestMethod = "POST"
                    doOutput = true
                    setRequestProperty("Content-Type", "application/json")
                    if (KyokoService.authToken.isNotBlank()) {
                        setRequestProperty("X-Kyoko-Token", KyokoService.authToken)
                    }
                    connectTimeout = 5000
                    readTimeout = 8000
                }
                OutputStreamWriter(conn.outputStream, Charsets.UTF_8).use {
                    it.write(payload.toString())
                }
                val httpOk = conn.responseCode in 200..299
                val body = try {
                    (if (httpOk) conn.inputStream else conn.errorStream)
                        ?.bufferedReader(Charsets.UTF_8)?.use { it.readText() } ?: ""
                } catch (_: Throwable) {
                    ""
                }
                val apiOk = httpOk && try {
                    JSONObject(body).optBoolean("ok", true)
                } catch (_: Throwable) {
                    true
                }
                conn.disconnect()
                runOnUiThread {
                    Toast.makeText(
                        this,
                        if (apiOk) "Added to Kyoko queue" else "Could not add transfer",
                        Toast.LENGTH_SHORT
                    ).show()
                }
            } catch (_: Throwable) {
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun configureWebView(wv: WebView) {
        wv.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            allowFileAccess = false
            allowContentAccess = true
            @Suppress("DEPRECATION")
            allowFileAccessFromFileURLs = false
            @Suppress("DEPRECATION")
            allowUniversalAccessFromFileURLs = false
            setGeolocationEnabled(false)
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            useWideViewPort = true
            loadWithOverviewMode = true
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            textZoom = 100
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                safeBrowsingEnabled = true
            }
            userAgentString = "$userAgentString KyokoAndroid"
        }
        wv.addJavascriptInterface(NativeBridge(), "KyokoNative")
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(wv, false)

        wv.webViewClient = object : WebViewClient() {
            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                holdSplash = false
                view?.evaluateJavascript(THEME_SYNC_JS, null)
            }

            override fun shouldOverrideUrlLoading(
                view: WebView?,
                request: WebResourceRequest?
            ): Boolean {
                val uri = request?.url ?: return false
                if (uri.scheme == "kyoko") {
                    retryStart()
                    return true
                }
                val host = uri.host ?: ""
                if (host == "127.0.0.1" || host == "localhost") {
                    return false
                }
                if (uri.scheme == "magnet") {
                    pendingIntentUri = uri
                    dispatchPendingIntent()
                    return true
                }
                try {
                    startActivity(Intent(Intent.ACTION_VIEW, uri))
                } catch (_: Throwable) {
                }
                return true
            }
        }

        wv.webChromeClient = object : WebChromeClient() {
            override fun onShowFileChooser(
                webView: WebView?,
                filePathCallback: ValueCallback<Array<Uri>>?,
                fileChooserParams: FileChooserParams?
            ): Boolean {
                this@MainActivity.filePathCallback?.onReceiveValue(null)
                this@MainActivity.filePathCallback = filePathCallback
                return try {
                    val chooser = fileChooserParams?.createIntent()
                        ?: Intent(Intent.ACTION_GET_CONTENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "*/*"
                        }
                    filePickerLauncher.launch(chooser)
                    true
                } catch (_: Throwable) {
                    this@MainActivity.filePathCallback = null
                    false
                }
            }
        }

        wv.setDownloadListener { url, _, contentDisposition, mimeType, _ ->
            exportToDownloads(url, null, mimeType, contentDisposition)
        }
    }

    /* ---------- Save to device: in-process streaming into MediaStore.Downloads (no system download service) ---------- */
    private fun resolveLocalUrl(raw: String): String {
        if (raw.startsWith("http://") || raw.startsWith("https://")) return raw
        val path = if (raw.startsWith("/")) raw else "/$raw"
        return "http://127.0.0.1:${KyokoService.DEFAULT_PORT}$path"
    }

    private fun sanitizeDownloadName(name: String): String {
        val base = name.substringAfterLast('/').substringAfterLast('\\')
            .replace(Regex("[\\\\/:*?\"<>|\\p{Cntrl}]"), "_").trim().trim('.')
        return base.ifBlank { "kyoko_download" }.take(120)
    }

    private fun guessMime(name: String, hinted: String?): String {
        if (!hinted.isNullOrBlank() && hinted != "application/octet-stream") return hinted
        val ext = name.substringAfterLast('.', "").lowercase()
        return MimeTypeMap.getSingleton().getMimeTypeFromExtension(ext) ?: "application/octet-stream"
    }

    private fun exportToDownloads(rawUrl: String, suggested: String?, mimeType: String?, disposition: String?) {
        val full = resolveLocalUrl(rawUrl)
        val name = sanitizeDownloadName(suggested?.takeIf { it.isNotBlank() } ?: URLUtil.guessFileName(full, disposition, mimeType))
        val mime = guessMime(name, mimeType)
        Toast.makeText(this, "Saving to Downloads…", Toast.LENGTH_SHORT).show()
        ioExecutor.execute {
            var ok = false
            var msg = name
            try {
                val conn = (URL(full).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 8000
                    readTimeout = 60000
                    if (full.startsWith("http://127.0.0.1") || full.startsWith("http://localhost")) {
                        CookieManager.getInstance().getCookie(full)?.takeIf { it.isNotBlank() }?.let { setRequestProperty("Cookie", it) }
                        if (KyokoService.authToken.isNotBlank()) setRequestProperty("X-Kyoko-Token", KyokoService.authToken)
                    }
                }
                if (conn.responseCode !in 200..299) throw IllegalStateException("Server returned ${conn.responseCode}")
                conn.inputStream.use { input -> msg = writePublicDownload(name, mime) { out -> input.copyTo(out, 64 * 1024) } }
                ok = true
            } catch (t: Throwable) {
                msg = t.message ?: "unknown error"
            }
            runOnUiThread {
                Toast.makeText(this, if (ok) "Saved to Downloads: $msg" else "Save failed: $msg", Toast.LENGTH_LONG).show()
                webView.evaluateJavascript("window.__onNativeSaveResult&&window.__onNativeSaveResult($ok,${JSONObject.quote(msg)});", null)
            }
        }
    }

    /** Writes via IS_PENDING on API 29+ (no storage permission); legacy public Downloads (or app dir) below that. */
    private fun writePublicDownload(name: String, mime: String, writer: (OutputStream) -> Unit): String {
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val resolver = contentResolver
            val values = ContentValues().apply {
                put(MediaStore.Downloads.DISPLAY_NAME, name)
                put(MediaStore.Downloads.MIME_TYPE, mime)
                put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/Kyoko")
                put(MediaStore.Downloads.IS_PENDING, 1)
            }
            val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: throw IllegalStateException("Could not create file")
            try {
                resolver.openOutputStream(uri)?.use { writer(it) } ?: throw IllegalStateException("Could not open file")
                resolver.update(uri, ContentValues().apply { put(MediaStore.Downloads.IS_PENDING, 0) }, null, null)
            } catch (t: Throwable) {
                resolver.delete(uri, null, null)
                throw t
            }
            return name
        }
        val dir = try {
            File(Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS), "Kyoko").apply { mkdirs() }
                .takeIf { it.canWrite() }
        } catch (_: Throwable) { null } ?: (getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: filesDir)
        var target = File(dir, name)
        var n = 1
        while (target.exists()) { target = File(dir, name.substringBeforeLast('.') + " ($n)" + (if (name.contains('.')) "." + name.substringAfterLast('.') else "")); n++ }
        FileOutputStream(target).use { writer(it) }
        return target.name
    }

    override fun onPause() {
        super.onPause()
        if (::webView.isInitialized) {
            webView.onPause() /* timers stay alive: WebRTC transfers run in-page; JS stops polling on visibilitychange */
        }
    }

    override fun onResume() {
        super.onResume()
        if (::webView.isInitialized) {
            webView.onResume()
        }
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        ioExecutor.shutdownNow()
        super.onDestroy()
    }

    companion object {
        private const val MAX_SPLASH_MS = 12000L
        private const val THEME_SYNC_JS =
            "(function(){try{if(window.__kyokoThemeObs)return;window.__kyokoThemeObs=true;" +
                "var send=function(){var t=document.documentElement.getAttribute('data-theme')||'dark';" +
                "if(window.KyokoNative&&window.KyokoNative.setTheme)window.KyokoNative.setTheme(t);};" +
                "send();new MutationObserver(send).observe(document.documentElement," +
                "{attributes:true,attributeFilter:['data-theme']});}catch(e){}})();"
    }
}
