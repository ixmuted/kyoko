package com.kyoko.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.DownloadManager
import android.content.BroadcastReceiver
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
import android.util.Base64
import android.view.Gravity
import android.view.View
import android.webkit.CookieManager
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AppCompatActivity
import androidx.core.content.ContextCompat
import org.json.JSONObject
import java.io.OutputStreamWriter
import java.net.HttpURLConnection
import java.net.URL
import java.util.concurrent.Executors

class MainActivity : AppCompatActivity() {

    private lateinit var webView: WebView
    private lateinit var splashView: LinearLayout
    private lateinit var statusLabel: TextView
    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private var pendingIntentUri: Uri? = null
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

    private val notifPermLauncher = registerForActivityResult(
        ActivityResultContracts.RequestPermission()
    ) { /* optional notification permission */ }

    private val readyReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            onServerReady()
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        window.statusBarColor = Color.parseColor("#262624")
        window.navigationBarColor = Color.parseColor("#262624")

        val root = FrameLayout(this).apply {
            setBackgroundColor(Color.parseColor("#262624"))
        }

        webView = WebView(this).apply {
            setBackgroundColor(Color.parseColor("#262624"))
            visibility = View.INVISIBLE
        }
        configureWebView(webView)
        root.addView(
            webView,
            FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
        )

        statusLabel = TextView(this).apply {
            text = "Starting Kyoko…"
            setTextColor(Color.parseColor("#BEBCB3"))
            textSize = 14f
            setPadding(0, 28, 0, 0)
            gravity = Gravity.CENTER
        }
        splashView = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(Color.parseColor("#262624"))
            addView(ProgressBar(this@MainActivity))
            addView(statusLabel)
        }
        root.addView(
            splashView,
            FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.MATCH_PARENT,
                FrameLayout.LayoutParams.MATCH_PARENT
            )
        )

        setContentView(root)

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
        ContextCompat.startForegroundService(this, Intent(this, KyokoService::class.java))
        pollUntilReady()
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
        if (KyokoService.lastError.isNotBlank() && !KyokoService.isReady) {
            statusLabel.text = "Startup warning: ${KyokoService.lastError}"
        }
        handler.postDelayed({ pollUntilReady() }, 250)
    }

    private fun onServerReady() {
        if (!loaded) {
            loaded = true
            webView.loadUrl(KyokoService.baseUrl)
            webView.visibility = View.VISIBLE
            splashView.visibility = View.GONE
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
                    payload.put("raw_text", uri.toString())
                } else {
                    val bytes = contentResolver.openInputStream(uri)?.use { it.readBytes() }
                    if (bytes != null && bytes.isNotEmpty()) {
                        payload.put("torrent_b64", Base64.encodeToString(bytes, Base64.NO_WRAP))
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
                val ok = conn.responseCode in 200..299
                conn.disconnect()
                runOnUiThread {
                    Toast.makeText(
                        this,
                        if (ok) "Added to Kyoko queue" else "Could not add transfer",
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
            allowFileAccess = true
            allowContentAccess = true
            mixedContentMode = WebSettings.MIXED_CONTENT_COMPATIBILITY_MODE
            useWideViewPort = true
            loadWithOverviewMode = true
            builtInZoomControls = false
            displayZoomControls = false
        }
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(wv, true)

        wv.webViewClient = object : WebViewClient() {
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
}
