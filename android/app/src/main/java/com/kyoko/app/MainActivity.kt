package com.kyoko.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.DownloadManager
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ClipData
import android.content.ClipboardManager
import android.provider.DocumentsContract
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.graphics.Color
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.util.Base64
import android.view.View
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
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
            "error" -> 0xFFE56B5E.toInt()
            "upload" -> 0xFFD77757.toInt()
            else -> 0xFF63BC94.toInt()
        }
        val smallIcon = R.drawable.ic_stat_kyoko
        val largeIcon = try {
            BitmapFactory.decodeResource(resources, R.mipmap.ic_launcher_round)
        } catch (_: Throwable) {
            null
        }
        val builder = NotificationCompat.Builder(this, KyokoService.TRANSFERS_CHANNEL_ID)
            .setSmallIcon(smallIcon)
            .setColor(accent)
            .setContentTitle(title.ifBlank { "KYOKO" })
            .setContentText(body)
            .setAutoCancel(true)
            .setContentIntent(openIntent)
            .setCategory(if (isErr) NotificationCompat.CATEGORY_ERROR else NotificationCompat.CATEGORY_STATUS)
            .setPriority(if (isErr) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
        if (largeIcon != null) {
            builder.setLargeIcon(largeIcon)
        }
        if (body.length > 48) {
            builder.setStyle(NotificationCompat.BigTextStyle().bigText(body))
        }
        val nid = ++transferNotifSeq
        mgr.notify(nid, builder.build())
    }

    inner class NativeBridge {
        @JavascriptInterface
        fun setTheme(mode: String?) {
            val isLight = mode?.lowercase() == "light"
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

        val systemIsLight = (resources.configuration.uiMode and
            android.content.res.Configuration.UI_MODE_NIGHT_MASK) !=
            android.content.res.Configuration.UI_MODE_NIGHT_YES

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
                if (!::webView.isInitialized) {
                    moveTaskToBack(true)
                    return
                }
                val js = "(function(){try{" +
                    "var sh=document.getElementById('appShell');" +
                    "if(sh&&(sh.classList.contains('mobile-open')||sh.getAttribute('data-mobile-sidebar')==='open')){" +
                    "var b=document.getElementById('mobileSidebarBackdrop');if(b){b.click();return 'handled';}}" +
                    "var st=document.getElementById('view-settings');" +
                    "if(st&&st.classList.contains('active')&&st.getAttribute('data-mset')==='detail'){" +
                    "var sb=document.getElementById('msetBack');if(sb){sb.click();return 'handled';}}" +
                    "if(window.__escStack&&window.__escStack.length){var fn=window.__escStack.pop();if(typeof fn==='function'){fn();return 'handled';}}" +
                    "return 'none';}catch(e){return 'none';}})();"
                webView.evaluateJavascript(js) { res ->
                    if (res != null && res.contains("handled")) return@evaluateJavascript
                    if (webView.canGoBack()) {
                        webView.goBack()
                    } else {
                        moveTaskToBack(true)
                    }
                }
            }
        })

        captureIncomingIntent(intent)
        ContextCompat.startForegroundService(this, Intent(this, KyokoService::class.java))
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
    }

    override fun onStop() {
        try {
            unregisterReceiver(readyReceiver)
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

    private fun pollUntilReady() {
        if (KyokoService.isReady) {
            onServerReady()
            return
        }
        handler.postDelayed({ pollUntilReady() }, 200)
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

        wv.setDownloadListener { url, userAgent, contentDisposition, mimeType, _ ->
            try {
                val req = DownloadManager.Request(Uri.parse(url)).apply {
                    setMimeType(mimeType)
                    addRequestHeader("User-Agent", userAgent)
                    val fileName = URLUtil.guessFileName(url, contentDisposition, mimeType)
                    setTitle(fileName)
                    setDescription("Downloaded via Kyoko")
                    setNotificationVisibility(
                        DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED
                    )
                    setDestinationInExternalPublicDir(Environment.DIRECTORY_DOWNLOADS, fileName)
                }
                val dm = getSystemService(DOWNLOAD_SERVICE) as DownloadManager
                dm.enqueue(req)
                Toast.makeText(this, "Saving to Downloads…", Toast.LENGTH_SHORT).show()
            } catch (_: Throwable) {
                Toast.makeText(this, "Download failed to start", Toast.LENGTH_SHORT).show()
            }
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
            "(function(){try{document.documentElement.setAttribute('data-android','1');" +
                "if(window.__kyokoThemeObs)return;window.__kyokoThemeObs=true;" +
                "var send=function(){var t=document.documentElement.getAttribute('data-theme')||'dark';" +
                "if(window.KyokoNative&&window.KyokoNative.setTheme)window.KyokoNative.setTheme(t);};" +
                "send();new MutationObserver(send).observe(document.documentElement," +
                "{attributes:true,attributeFilter:['data-theme']});}catch(e){}})();"
    }
}
