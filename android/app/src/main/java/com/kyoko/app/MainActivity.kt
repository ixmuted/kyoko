package com.kyoko.app

import android.Manifest
import android.annotation.SuppressLint
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ClipData
import android.content.ClipboardManager
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageManager
import android.content.res.Configuration
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.drawable.GradientDrawable
import android.media.MediaScannerConnection
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.DocumentsContract
import android.provider.MediaStore
import android.provider.Settings
import android.util.Base64
import android.view.Gravity
import android.view.HapticFeedbackConstants
import android.view.View
import android.webkit.CookieManager
import android.webkit.JavascriptInterface
import android.webkit.MimeTypeMap
import android.webkit.RenderProcessGoneDetail
import android.webkit.URLUtil
import android.webkit.ValueCallback
import android.webkit.WebChromeClient
import android.webkit.WebResourceError
import android.webkit.WebResourceRequest
import android.webkit.WebSettings
import android.webkit.WebView
import android.webkit.WebViewClient
import android.widget.Button
import android.widget.FrameLayout
import android.widget.LinearLayout
import android.widget.TextView
import android.widget.Toast
import androidx.activity.OnBackPressedCallback
import androidx.activity.result.contract.ActivityResultContracts
import androidx.appcompat.app.AlertDialog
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
import java.io.ByteArrayOutputStream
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
    private var usingWebViewFallback = false
    private var fallbackStatusView: TextView? = null
    private var fallbackOpenButton: Button? = null
    private var filePathCallback: ValueCallback<Array<Uri>>? = null
    private var pendingIntentUri: Uri? = null

    @Volatile
    private var holdSplash = true
    private var loaded = false
    private var lastInsets = IntArray(4) { -1 }

    private val handler = Handler(Looper.getMainLooper())
    private val ioExecutor = Executors.newFixedThreadPool(2)
    private var pendingSave: Triple<String, String, String>? = null

    private val saveDocLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val req = pendingSave ?: return@registerForActivityResult
        pendingSave = null
        val uri = result.data?.data
        if (result.resultCode != RESULT_OK || uri == null) {
            evalJsSafe("window.__onNativeSaveResult&&window.__onNativeSaveResult(false,\"cancelled\");")
            return@registerForActivityResult
        }
        streamToDocumentUri(req.first, req.second, req.third, uri)
    }

    private val filePickerLauncher = registerForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        val cb = filePathCallback ?: return@registerForActivityResult
        filePathCallback = null
        val data = result.data
        val uris = WebChromeClient.FileChooserParams.parseResult(result.resultCode, data)
        if (uris != null && uris.isNotEmpty()) {
            cb.onReceiveValue(uris)
        } else if (result.resultCode == RESULT_OK && data?.clipData != null) {
            val clip = data.clipData!!
            val picked = Array(clip.itemCount) { idx -> clip.getItemAt(idx).uri }
            cb.onReceiveValue(picked)
        } else if (result.resultCode == RESULT_OK && data?.data != null) {
            cb.onReceiveValue(arrayOf(data.data!!))
        } else {
            cb.onReceiveValue(null)
        }
    }

    private val folderPickerLauncher = registerForActivityResult(
        ActivityResultContracts.OpenDocumentTree()
    ) { treeUri ->
        val resolved = if (treeUri != null) resolveTreeUriToPath(treeUri) else ""
        val quoted = JSONObject.quote(resolved)
        evalJsSafe("if(window.__onNativeFolderPicked)window.__onNativeFolderPicked($quoted);")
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
            if (docId.startsWith("raw:", ignoreCase = true)) {
                return docId.substring(4)
            }
            val parts = docId.split(":", limit = 2)
            val vol = parts.getOrNull(0) ?: ""
            val rel = parts.getOrNull(1)?.trimStart('/') ?: ""
            val extRoot = Environment.getExternalStorageDirectory().absolutePath
            val base = when {
                vol.equals("primary", ignoreCase = true) -> extRoot
                vol.equals("home", ignoreCase = true) -> "$extRoot/Documents"
                vol.isNotBlank() -> "/storage/$vol"
                else -> extRoot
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
        evalJsSafe("if(window.__onNotifPermResult)window.__onNotifPermResult($flag);")
    }

    private val readyReceiver = object : BroadcastReceiver() {
        override fun onReceive(context: Context?, intent: Intent?) {
            onServerReady()
        }
    }

    private var transferNotifSeq = 0

    private fun evalJsSafe(js: String) {
        if (isFinishing || isDestroyed || !::webView.isInitialized) return
        webView.post {
            if (!isFinishing && !isDestroyed && ::webView.isInitialized) {
                try {
                    webView.evaluateJavascript(js, null)
                } catch (_: Throwable) {
                }
            }
        }
    }

    private fun showToastSafe(message: String, duration: Int = Toast.LENGTH_SHORT) {
        if (isFinishing || isDestroyed) return
        runOnUiThread {
            if (!isFinishing && !isDestroyed) {
                try {
                    Toast.makeText(this, message, duration).show()
                } catch (_: Throwable) {
                }
            }
        }
    }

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
        val showBadge = getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE)
            .getBoolean("notify_badge", false)
        val chanId = if (showBadge) KyokoService.TRANSFERS_CHANNEL_BADGE_ID else KyokoService.TRANSFERS_CHANNEL_NO_BADGE_ID
        val builder = NotificationCompat.Builder(this, chanId)
            .setSmallIcon(R.drawable.ic_stat_kyoko)
            .setColor(accent)
            .setContentTitle(title.ifBlank { "KYOKO" })
            .setContentText(body)
            .setAutoCancel(true)
            .setBadgeIconType(if (showBadge) NotificationCompat.BADGE_ICON_LARGE else NotificationCompat.BADGE_ICON_NONE)
            .setNumber(if (showBadge) 1 else 0)
            .setContentIntent(openIntent)
            .setCategory(if (isErr) NotificationCompat.CATEGORY_ERROR else NotificationCompat.CATEGORY_STATUS)
            .setPriority(if (isErr) NotificationCompat.PRIORITY_HIGH else NotificationCompat.PRIORITY_DEFAULT)
        if (body.length > 48) {
            builder.setStyle(NotificationCompat.BigTextStyle().bigText(body))
        }
        transferNotifSeq = (transferNotifSeq + 1) % 20
        try {
            mgr.notify(7000 + transferNotifSeq, builder.build())
        } catch (_: SecurityException) {
        }
    }

    inner class NativeBridge {
        @JavascriptInterface
        fun saveToDevice(rawUrl: String?, suggestedName: String?, mimeType: String?) {
            exportToDownloads(rawUrl ?: return, suggestedName, mimeType, null)
        }

        @JavascriptInterface
        fun setTheme(mode: String?) {
            val norm = when (mode?.lowercase()) {
                "light" -> "light"
                "dark" -> "dark"
                else -> "system"
            }
            getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE).edit()
                .putString("theme", norm).apply()
            val isLight = resolveIsLightTheme()
            runOnUiThread {
                if (!isFinishing && !isDestroyed) applyThemeColors(isLight)
            }
        }

        @JavascriptInterface
        fun hasNotifyPermission(): Boolean = canPostNotifications()

        @JavascriptInterface
        fun requestNotifyPermission() {
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU && !canPostNotifications()) {
                runOnUiThread {
                    if (!isFinishing && !isDestroyed) {
                        notifPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
                    }
                }
            }
        }

        @JavascriptInterface
        fun setNotifBadge(enabled: Boolean) {
            getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE).edit()
                .putBoolean("notify_badge", enabled).apply()
        }

        @JavascriptInterface
        fun notify(title: String?, body: String?, kind: String?) {
            val t = (title ?: "KYOKO").trim().take(120)
            val b = (body ?: "").trim().take(280)
            val k = (kind ?: "success").trim().lowercase()
            runOnUiThread {
                if (!isFinishing && !isDestroyed) postTransferNotification(t, b, k)
            }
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
        fun haptic(kind: String?) {
            runOnUiThread {
                if (!isFinishing && !isDestroyed && ::rootView.isInitialized) {
                    val code = when (kind?.lowercase()) {
                        "heavy", "confirm" -> HapticFeedbackConstants.CONTEXT_CLICK
                        else -> HapticFeedbackConstants.CLOCK_TICK
                    }
                    rootView.performHapticFeedback(code)
                }
            }
        }

        @JavascriptInterface
        fun pickFolder() {
            runOnUiThread {
                if (isFinishing || isDestroyed) return@runOnUiThread
                try {
                    folderPickerLauncher.launch(null)
                } catch (_: Throwable) {
                    evalJsSafe("if(window.__onNativeFolderPicked)window.__onNativeFolderPicked('');")
                }
            }
        }
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        val splash = installSplashScreen()
        super.onCreate(savedInstanceState)

        WindowCompat.setDecorFitsSystemWindows(window, false)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            window.isNavigationBarContrastEnforced = false
        }

        splash.setKeepOnScreenCondition { holdSplash }
        handler.postDelayed({ holdSplash = false }, MAX_SPLASH_MS)

        val systemIsLight = resolveIsLightTheme()

        rootView = FrameLayout(this)
        val createdWebView = try {
            createConfiguredWebView()
        } catch (_: Throwable) {
            null
        }
        if (createdWebView != null) {
            webView = createdWebView
        } else {
            usingWebViewFallback = true
        }
        applyThemeColors(systemIsLight)

        ViewCompat.setOnApplyWindowInsetsListener(rootView) { view, insets ->
            val bars = insets.getInsets(
                WindowInsetsCompat.Type.systemBars() or
                    WindowInsetsCompat.Type.displayCutout() or
                    WindowInsetsCompat.Type.ime()
            )
            if (lastInsets[0] != bars.left || lastInsets[1] != bars.top ||
                lastInsets[2] != bars.right || lastInsets[3] != bars.bottom
            ) {
                lastInsets[0] = bars.left
                lastInsets[1] = bars.top
                lastInsets[2] = bars.right
                lastInsets[3] = bars.bottom
                view.setPadding(bars.left, bars.top, bars.right, bars.bottom)
            }
            insets
        }

        if (::webView.isInitialized) {
            rootView.addView(
                webView,
                FrameLayout.LayoutParams(
                    FrameLayout.LayoutParams.MATCH_PARENT,
                    FrameLayout.LayoutParams.MATCH_PARENT
                )
            )
        } else {
            rootView.addView(
                buildWebViewFallbackView(systemIsLight),
                FrameLayout.LayoutParams(
                    FrameLayout.LayoutParams.MATCH_PARENT,
                    FrameLayout.LayoutParams.MATCH_PARENT
                )
            )
            holdSplash = false
        }

        setContentView(rootView)

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU &&
            ContextCompat.checkSelfPermission(this, Manifest.permission.POST_NOTIFICATIONS)
            != PackageManager.PERMISSION_GRANTED
        ) {
            notifPermLauncher.launch(Manifest.permission.POST_NOTIFICATIONS)
        }
        handler.postDelayed({ maybePromptAllFilesAccess() }, 1400L)

        onBackPressedDispatcher.addCallback(this, object : OnBackPressedCallback(true) {
            override fun handleOnBackPressed() {
                if (::webView.isInitialized) {
                    webView.evaluateJavascript(
                        "(function(){return window.__kyHandleBack?Boolean(window.__kyHandleBack()):false;})();"
                    ) { res ->
                        if (res == "true") return@evaluateJavascript
                        if (::webView.isInitialized && webView.canGoBack()) {
                            webView.goBack()
                        } else {
                            moveTaskToBack(true)
                        }
                    }
                } else {
                    moveTaskToBack(true)
                }
            }
        })

        captureIncomingIntent(intent)
        KyokoService.ensureEngineStarted(applicationContext)
        pollUntilReady()
    }

    private fun createConfiguredWebView(): WebView {
        return WebView(this).apply {
            overScrollMode = View.OVER_SCROLL_NEVER
            isHapticFeedbackEnabled = false
            isVerticalScrollBarEnabled = false
            isHorizontalScrollBarEnabled = false
            configureWebView(this)
        }
    }

    private fun dp(value: Int): Int {
        return (value * resources.displayMetrics.density).toInt()
    }

    private fun createBrowserVectorIcon(iconColor: Int, bgColor: Int, borderColor: Int): View {
        val badgeSize = dp(64)
        return object : View(this) {
            private val bgPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                style = Paint.Style.FILL
                color = bgColor
            }
            private val borderPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                style = Paint.Style.STROKE
                strokeWidth = dp(1).toFloat()
                color = borderColor
            }
            private val strokePaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
                style = Paint.Style.STROKE
                strokeWidth = resources.displayMetrics.density * 1.9f
                strokeCap = Paint.Cap.ROUND
                strokeJoin = Paint.Join.ROUND
                color = iconColor
            }
            private val oval = RectF()
            private val path = Path()

            override fun onDraw(canvas: Canvas) {
                super.onDraw(canvas)
                val w = width.toFloat()
                val h = height.toFloat()
                val half = borderPaint.strokeWidth / 2f
                val r = dp(18).toFloat()
                oval.set(half, half, w - half, h - half)
                canvas.drawRoundRect(oval, r, r, bgPaint)
                canvas.drawRoundRect(oval, r, r, borderPaint)

                // Clean globe SVG-style vector icon matching Kyoko stroke weight
                val cx = w / 2f
                val cy = h / 2f
                val rad = resources.displayMetrics.density * 12.5f
                canvas.drawCircle(cx, cy, rad, strokePaint)
                oval.set(cx - rad * 0.45f, cy - rad, cx + rad * 0.45f, cy + rad)
                canvas.drawOval(oval, strokePaint)
                path.reset()
                path.moveTo(cx - rad * 0.94f, cy - rad * 0.34f)
                path.lineTo(cx + rad * 0.94f, cy - rad * 0.34f)
                path.moveTo(cx - rad * 0.94f, cy + rad * 0.34f)
                path.lineTo(cx + rad * 0.94f, cy + rad * 0.34f)
                canvas.drawPath(path, strokePaint)
            }
        }.apply {
            layoutParams = LinearLayout.LayoutParams(badgeSize, badgeSize).apply {
                bottomMargin = dp(20)
            }
        }
    }

    private fun buildWebViewFallbackView(isLight: Boolean): View {
        // Exact Kyoko mobile theme tokens from ui_mobile_shell.py / web UI
        val bgColor = Color.parseColor(if (isLight) "#F5F4F0" else "#0B0B0B")
        val surfaceColor = Color.parseColor(if (isLight) "#FFFFFF" else "#141413")
        val fgColor = Color.parseColor(if (isLight) "#181816" else "#F2F1EC")
        val mutedColor = Color.parseColor(if (isLight) "#76746D" else "#8C8A82")
        val borderColor = Color.parseColor(if (isLight) "#E4E1DA" else "#262624")
        val primaryBg = Color.parseColor(if (isLight) "#181816" else "#F2F1EC")
        val primaryFg = Color.parseColor(if (isLight) "#F5F4F0" else "#0B0B0B")
        val btnHeight = dp(48)
        val btnRadius = dp(14).toFloat()

        val outer = FrameLayout(this).apply {
            setBackgroundColor(bgColor)
        }

        val card = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER_HORIZONTAL
            setPadding(dp(24), dp(30), dp(24), dp(24))
            background = GradientDrawable().apply {
                shape = GradientDrawable.RECTANGLE
                cornerRadius = dp(22).toFloat()
                setColor(surfaceColor)
                setStroke(dp(1), borderColor)
            }
        }

        val iconView = createBrowserVectorIcon(fgColor, bgColor, borderColor)

        val title = TextView(this).apply {
            text = "WebView unavailable"
            textSize = 20f
            typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
            setTextColor(fgColor)
            gravity = Gravity.CENTER
            letterSpacing = -0.02f
        }

        val body = TextView(this).apply {
            text = "Android System WebView is missing or disabled on this device. Preparing the local engine so you can open Kyoko in your browser."
            textSize = 14f
            setTextColor(mutedColor)
            gravity = Gravity.CENTER
            setLineSpacing(dp(4).toFloat(), 1f)
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                LinearLayout.LayoutParams.WRAP_CONTENT
            ).apply {
                topMargin = dp(8)
                bottomMargin = dp(24)
            }
        }
        fallbackStatusView = body

        val openBtn = Button(this).apply {
            text = if (KyokoService.isReady) "Open in Browser" else "Preparing engine…"
            isEnabled = KyokoService.isReady
            isAllCaps = false
            textSize = 14.5f
            typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
            setTextColor(primaryFg)
            stateListAnimator = null
            elevation = 0f
            alpha = if (KyokoService.isReady) 1f else 0.55f
            background = GradientDrawable().apply {
                shape = GradientDrawable.RECTANGLE
                cornerRadius = btnRadius
                setColor(primaryBg)
            }
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                btnHeight
            ).apply {
                bottomMargin = dp(10)
            }
            setOnClickListener { openInExternalBrowser() }
        }
        fallbackOpenButton = openBtn

        val installBtn = Button(this).apply {
            text = "Install / Enable WebView"
            isAllCaps = false
            textSize = 14.5f
            typeface = Typeface.create("sans-serif-medium", Typeface.NORMAL)
            setTextColor(fgColor)
            stateListAnimator = null
            elevation = 0f
            background = GradientDrawable().apply {
                shape = GradientDrawable.RECTANGLE
                cornerRadius = btnRadius
                setColor(bgColor)
                setStroke(dp(1), borderColor)
            }
            layoutParams = LinearLayout.LayoutParams(
                LinearLayout.LayoutParams.MATCH_PARENT,
                btnHeight
            )
            setOnClickListener { openWebViewStorePage() }
        }

        card.addView(iconView)
        card.addView(title)
        card.addView(body)
        card.addView(openBtn)
        card.addView(installBtn)

        val maxCardWidth = minOf(resources.displayMetrics.widthPixels - dp(40), dp(360))
        outer.addView(
            card,
            FrameLayout.LayoutParams(
                maxCardWidth,
                FrameLayout.LayoutParams.WRAP_CONTENT,
                Gravity.CENTER
            )
        )
        return outer
    }

    private fun openInExternalBrowser() {
        val url = KyokoService.baseUrl
        if (url.isBlank()) {
            showToastSafe("Kyoko is still starting…")
            return
        }
        try {
            startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url)))
        } catch (_: Throwable) {
            showToastSafe("No browser app found to open Kyoko")
        }
    }

    private fun openWebViewStorePage() {
        val targets = listOf(
            Intent(Intent.ACTION_VIEW, Uri.parse("market://details?id=com.google.android.webview")),
            Intent(
                Intent.ACTION_VIEW,
                Uri.parse("https://play.google.com/store/apps/details?id=com.google.android.webview")
            ),
            Intent(
                android.provider.Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
                Uri.parse("package:com.google.android.webview")
            )
        )
        for (intent in targets) {
            try {
                startActivity(intent)
                return
            } catch (_: Throwable) {
            }
        }
        showToastSafe("Install Android System WebView from your app store")
    }

    private fun maybePromptAllFilesAccess() {
        if (isFinishing || isDestroyed) return
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return
        if (Environment.isExternalStorageManager()) return
        val prefs = getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE)
        if (prefs.getBoolean("asked_all_files_v1", false)) return
        prefs.edit().putBoolean("asked_all_files_v1", true).apply()
        try {
            AlertDialog.Builder(this)
                .setTitle("Allow All files access?")
                .setMessage("Saves downloads straight to Download/KYOKO with zero duplicate copies and lets Gallery index media in place. Android puts this under Special app access rather than regular Permissions.")
                .setPositiveButton("Allow") { _, _ -> openAllFilesAccessSettings() }
                .setNegativeButton("Not now", null)
                .show()
        } catch (_: Throwable) {
        }
    }

    private fun openAllFilesAccessSettings() {
        if (Build.VERSION.SDK_INT < Build.VERSION_CODES.R) return
        try {
            startActivity(Intent(Settings.ACTION_MANAGE_APP_ALL_FILES_ACCESS_PERMISSION, Uri.parse("package:$packageName")))
        } catch (_: Throwable) {
            try {
                startActivity(Intent(Settings.ACTION_MANAGE_ALL_FILES_ACCESS_PERMISSION))
            } catch (_: Throwable) {
                showToastSafe("Open Settings > Apps > Special app access > All files access")
            }
        }
    }

    private fun resolveIsLightTheme(): Boolean {
        val pref = getSharedPreferences("kyoko_ui", Context.MODE_PRIVATE)
            .getString("theme", "system") ?: "system"
        return when (pref) {
            "light" -> true
            "dark" -> false
            else -> (resources.configuration.uiMode and Configuration.UI_MODE_NIGHT_MASK) != Configuration.UI_MODE_NIGHT_YES
        }
    }

    private fun applyThemeColors(isLight: Boolean) {
        val bgColor = Color.parseColor(if (isLight) "#F5F4F0" else "#0B0B0B")
        val sheetColor = Color.parseColor(if (isLight) "#FFFFFF" else "#141413")
        window.decorView.setBackgroundColor(bgColor)
        rootView.setBackgroundColor(bgColor)
        if (::webView.isInitialized) {
            webView.setBackgroundColor(bgColor)
        }
        @Suppress("DEPRECATION")
        window.statusBarColor = bgColor
        @Suppress("DEPRECATION")
        window.navigationBarColor = sheetColor
        val controller = WindowInsetsControllerCompat(window, window.decorView)
        controller.isAppearanceLightStatusBars = isLight
        controller.isAppearanceLightNavigationBars = isLight
    }

    override fun onStart() {
        super.onStart()
        KyokoService.setAppInForeground(true, applicationContext)
        val filter = IntentFilter(KyokoService.ACTION_READY)
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.TIRAMISU) {
            registerReceiver(readyReceiver, filter, RECEIVER_NOT_EXPORTED)
        } else {
            @Suppress("DEPRECATION")
            registerReceiver(readyReceiver, filter)
        }
        if (KyokoService.isReady && !loaded) {
            onServerReady()
        }
    }

    override fun onResume() {
        super.onResume()
        if (::webView.isInitialized) {
            try {
                webView.onResume()
                webView.resumeTimers()
            } catch (_: Throwable) {
            }
        }
    }

    override fun onPause() {
        if (::webView.isInitialized) {
            try {
                webView.onPause()
                webView.pauseTimers()
            } catch (_: Throwable) {
            }
        }
        super.onPause()
    }

    override fun onTrimMemory(level: Int) {
        super.onTrimMemory(level)
        if (level >= android.content.ComponentCallbacks2.TRIM_MEMORY_UI_HIDDEN) {
            if (::webView.isInitialized) {
                try {
                    webView.clearCache(false)
                } catch (_: Throwable) {
                }
            }
            KyokoService.trimPythonMemory()
        }
    }

    override fun onStop() {
        KyokoService.setAppInForeground(false, applicationContext)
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

    private var pollCount = 0

    private fun pollUntilReady() {
        if (isFinishing || isDestroyed) return
        if (KyokoService.isReady) {
            onServerReady()
            return
        }
        pollCount++
        if (pollCount > 60 && KyokoService.lastError.isNotBlank() && !loaded) {
            showStartError()
            return
        }
        handler.postDelayed({ pollUntilReady() }, 180)
    }

    private fun showStartError() {
        holdSplash = false
        if (!::webView.isInitialized) {
            fallbackStatusView?.text = "Kyoko couldn't start: ${KyokoService.lastError.take(300)}"
            fallbackOpenButton?.apply {
                text = "Try again"
                isEnabled = true
                alpha = 1f
                setOnClickListener { retryStart() }
            }
            return
        }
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
        loaded = false
        KyokoService.lastError = ""
        if (usingWebViewFallback && !::webView.isInitialized) {
            fallbackStatusView?.text = "Restarting Kyoko engine…"
            fallbackOpenButton?.apply {
                text = "Preparing engine…"
                isEnabled = false
                alpha = 0.6f
            }
        }
        KyokoService.ensureEngineStarted(applicationContext)
        pollUntilReady()
    }

    private fun onServerReady() {
        if (!loaded) {
            if (::webView.isInitialized) {
                loaded = true
                webView.loadUrl(KyokoService.baseUrl)
                handler.postDelayed({ holdSplash = false }, 220)
            } else if (usingWebViewFallback) {
                loaded = true
                holdSplash = false
                fallbackStatusView?.text =
                    "Android System WebView is missing or disabled on this device. Kyoko's engine is running — open it in your browser."
                fallbackOpenButton?.apply {
                    text = "Open in Browser"
                    isEnabled = true
                    alpha = 1f
                    setOnClickListener { openInExternalBrowser() }
                }
            }
        }
        dispatchPendingIntent()
    }

    private fun readUriBytesBounded(uri: Uri, maxBytes: Int): ByteArray? {
        return contentResolver.openInputStream(uri)?.use { input ->
            val out = ByteArrayOutputStream()
            val buf = ByteArray(16 * 1024)
            var total = 0
            while (true) {
                val n = input.read(buf)
                if (n <= 0) break
                total += n
                if (total > maxBytes) return null
                out.write(buf, 0, n)
            }
            out.toByteArray()
        }
    }

    private fun dispatchPendingIntent() {
        val uri = pendingIntentUri ?: return
        pendingIntentUri = null
        ioExecutor.execute {
            var conn: HttpURLConnection? = null
            try {
                val payload = JSONObject()
                if (uri.scheme == "magnet") {
                    payload.put("text", uri.toString())
                } else {
                    val bytes = readUriBytesBounded(uri, MAX_TORRENT_INTENT_BYTES)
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
                        showToastSafe("Torrent file is empty or too large")
                        return@execute
                    }
                }
                val endpoint = URL("http://127.0.0.1:${KyokoService.activePort}/api/add")
                conn = (endpoint.openConnection() as HttpURLConnection).apply {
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
                showToastSafe(if (apiOk) "Added to Kyoko queue" else "Could not add transfer")
            } catch (_: Throwable) {
                showToastSafe("Could not add transfer")
            } finally {
                try {
                    conn?.disconnect()
                } catch (_: Throwable) {
                }
            }
        }
    }

    @SuppressLint("SetJavaScriptEnabled")
    private fun configureWebView(wv: WebView) {
        wv.settings.apply {
            javaScriptEnabled = true
            domStorageEnabled = true
            databaseEnabled = true
            cacheMode = WebSettings.LOAD_DEFAULT
            allowFileAccess = false
            allowContentAccess = true
            @Suppress("DEPRECATION")
            allowFileAccessFromFileURLs = false
            @Suppress("DEPRECATION")
            allowUniversalAccessFromFileURLs = false
            @Suppress("DEPRECATION")
            saveFormData = false
            setGeolocationEnabled(false)
            mediaPlaybackRequiresUserGesture = false
            mixedContentMode = WebSettings.MIXED_CONTENT_NEVER_ALLOW
            useWideViewPort = true
            loadWithOverviewMode = true
            setSupportZoom(false)
            builtInZoomControls = false
            displayZoomControls = false
            textZoom = 100
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.M) {
                offscreenPreRaster = true
            }
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                safeBrowsingEnabled = true
            }
            userAgentString = "$userAgentString KyokoAndroid"
        }
        wv.overScrollMode = View.OVER_SCROLL_NEVER
        wv.isVerticalScrollBarEnabled = false
        wv.isHorizontalScrollBarEnabled = false
        // Default hardware-accelerated pipeline without extra offscreen FBO layer (avoids GPU RAM spike & black resize flashes)
        wv.setLayerType(View.LAYER_TYPE_NONE, null)
        wv.addJavascriptInterface(NativeBridge(), "KyokoNative")
        CookieManager.getInstance().setAcceptCookie(true)
        CookieManager.getInstance().setAcceptThirdPartyCookies(wv, false)

        wv.webViewClient = object : WebViewClient() {
            override fun onPageCommitVisible(view: WebView?, url: String?) {
                super.onPageCommitVisible(view, url)
                holdSplash = false
            }

            override fun onPageFinished(view: WebView?, url: String?) {
                super.onPageFinished(view, url)
                holdSplash = false
                view?.evaluateJavascript(THEME_SYNC_JS, null)
            }

            override fun onReceivedError(
                view: WebView?,
                request: WebResourceRequest?,
                error: WebResourceError?
            ) {
                super.onReceivedError(view, request, error)
                if (request?.isForMainFrame == true) {
                    val host = request.url?.host ?: ""
                    if ((host == "127.0.0.1" || host == "localhost") && !isFinishing) {
                        handler.postDelayed({
                            if (!isFinishing && !isDestroyed && ::webView.isInitialized && KyokoService.isReady) {
                                webView.loadUrl(KyokoService.baseUrl)
                            }
                        }, 600)
                    }
                }
            }

            override fun onRenderProcessGone(
                view: WebView?,
                detail: RenderProcessGoneDetail?
            ): Boolean {
                if (isFinishing || isDestroyed) return true
                try {
                    val currentUrl = view?.url?.takeIf { it.startsWith("http://127.0.0.1") } ?: KyokoService.baseUrl
                    rootView.removeView(webView)
                    webView.destroy()
                    webView = createConfiguredWebView()
                    val isLight = resolveIsLightTheme()
                    webView.setBackgroundColor(Color.parseColor(if (isLight) "#F5F4F0" else "#0B0B0B"))
                    rootView.addView(
                        webView,
                        FrameLayout.LayoutParams(
                            FrameLayout.LayoutParams.MATCH_PARENT,
                            FrameLayout.LayoutParams.MATCH_PARENT
                        )
                    )
                    webView.loadUrl(currentUrl)
                } catch (_: Throwable) {
                }
                return true
            }

            override fun shouldOverrideUrlLoading(
                view: WebView?,
                request: WebResourceRequest?
            ): Boolean {
                val uri = request?.url ?: return false
                val scheme = uri.scheme?.lowercase() ?: ""
                if (scheme == "kyoko") {
                    retryStart()
                    return true
                }
                val host = uri.host ?: ""
                if ((scheme == "http" || scheme == "https") && (host == "127.0.0.1" || host == "localhost")) {
                    return false
                }
                if (scheme == "magnet") {
                    pendingIntentUri = uri
                    dispatchPendingIntent()
                    return true
                }
                if (scheme == "http" || scheme == "https" || scheme == "mailto" || scheme == "tel") {
                    try {
                        startActivity(Intent(Intent.ACTION_VIEW, uri))
                    } catch (_: Throwable) {
                    }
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
                    if (fileChooserParams?.mode == FileChooserParams.MODE_OPEN_MULTIPLE) {
                        chooser.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true)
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
        return "http://127.0.0.1:${KyokoService.activePort}$path"
    }

    private fun isLoopbackUrl(raw: String): Boolean {
        return try {
            val h = URL(raw).host?.lowercase() ?: ""
            h == "127.0.0.1" || h == "localhost"
        } catch (_: Throwable) {
            false
        }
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
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.KITKAT) {
            try {
                pendingSave = Triple(full, name, mime)
                val intent = Intent(Intent.ACTION_CREATE_DOCUMENT).apply {
                    addCategory(Intent.CATEGORY_OPENABLE)
                    type = mime
                    putExtra(Intent.EXTRA_TITLE, name)
                }
                saveDocLauncher.launch(intent)
                return
            } catch (_: Throwable) {
                pendingSave = null
            }
        }
        streamDirectToPublic(full, name, mime)
    }

    private fun streamToDocumentUri(full: String, name: String, mime: String, targetUri: Uri) {
        showToastSafe("Saving $name…")
        ioExecutor.execute {
            var ok = false
            var msg = name
            var conn: HttpURLConnection? = null
            try {
                conn = (URL(full).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 8000
                    readTimeout = 60000
                    if (isLoopbackUrl(full)) {
                        CookieManager.getInstance().getCookie(full)?.takeIf { it.isNotBlank() }?.let { setRequestProperty("Cookie", it) }
                        if (KyokoService.authToken.isNotBlank()) setRequestProperty("X-Kyoko-Token", KyokoService.authToken)
                    }
                }
                if (conn.responseCode !in 200..299) throw IllegalStateException("Server returned ${conn.responseCode}")
                val out = contentResolver.openOutputStream(targetUri) ?: throw IllegalStateException("Could not open target")
                conn.inputStream.use { input -> out.use { input.copyTo(it, 64 * 1024) } }
                ok = true
            } catch (t: Throwable) {
                msg = t.message ?: "unknown error"
            } finally {
                try { conn?.disconnect() } catch (_: Throwable) {}
            }
            showToastSafe(if (ok) "Saved: $msg" else "Save failed: $msg", Toast.LENGTH_LONG)
            evalJsSafe("window.__onNativeSaveResult&&window.__onNativeSaveResult($ok,${JSONObject.quote(msg)});")
        }
    }

    private fun streamDirectToPublic(full: String, name: String, mime: String) {
        val folderLabel = when {
            mime.lowercase().startsWith("image/") -> "Pictures/Kyoko"
            mime.lowercase().startsWith("video/") -> "Movies/Kyoko"
            mime.lowercase().startsWith("audio/") -> "Music/Kyoko"
            else -> "Downloads/Kyoko"
        }
        showToastSafe("Saving to $folderLabel…")
        ioExecutor.execute {
            var ok = false
            var msg = name
            var conn: HttpURLConnection? = null
            try {
                conn = (URL(full).openConnection() as HttpURLConnection).apply {
                    connectTimeout = 8000
                    readTimeout = 60000
                    if (isLoopbackUrl(full)) {
                        CookieManager.getInstance().getCookie(full)?.takeIf { it.isNotBlank() }?.let { setRequestProperty("Cookie", it) }
                        if (KyokoService.authToken.isNotBlank()) setRequestProperty("X-Kyoko-Token", KyokoService.authToken)
                    }
                }
                if (conn.responseCode !in 200..299) throw IllegalStateException("Server returned ${conn.responseCode}")
                conn.inputStream.use { input -> msg = writePublicDownload(name, mime) { out -> input.copyTo(out, 64 * 1024) } }
                ok = true
            } catch (t: Throwable) {
                msg = t.message ?: "unknown error"
            } finally {
                try { conn?.disconnect() } catch (_: Throwable) {}
            }
            showToastSafe(if (ok) "Saved to $folderLabel: $msg" else "Save failed: $msg", Toast.LENGTH_LONG)
            evalJsSafe("window.__onNativeSaveResult&&window.__onNativeSaveResult($ok,${JSONObject.quote(msg)});")
        }
    }

    /** Writes media to Gallery (Pictures/Movies/Music) and other files to Downloads so Android Gallery indexes them. */
    private fun writePublicDownload(name: String, mime: String, writer: (OutputStream) -> Unit): String {
        val lowerMime = mime.lowercase()
        val isImg = lowerMime.startsWith("image/")
        val isVid = lowerMime.startsWith("video/")
        val isAud = lowerMime.startsWith("audio/")
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val resolver = contentResolver
            val (collection, relPath) = when {
                isImg -> MediaStore.Images.Media.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_PICTURES + "/Kyoko")
                isVid -> MediaStore.Video.Media.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_MOVIES + "/Kyoko")
                isAud -> MediaStore.Audio.Media.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_MUSIC + "/Kyoko")
                else -> MediaStore.Downloads.EXTERNAL_CONTENT_URI to (Environment.DIRECTORY_DOWNLOADS + "/Kyoko")
            }
            val values = ContentValues().apply {
                put(MediaStore.MediaColumns.DISPLAY_NAME, name)
                put(MediaStore.MediaColumns.MIME_TYPE, mime)
                put(MediaStore.MediaColumns.RELATIVE_PATH, relPath)
                put(MediaStore.MediaColumns.IS_PENDING, 1)
            }
            val uri = resolver.insert(collection, values) ?: throw IllegalStateException("Could not create file")
            try {
                resolver.openOutputStream(uri)?.use { writer(it) } ?: throw IllegalStateException("Could not open file")
                resolver.update(uri, ContentValues().apply { put(MediaStore.MediaColumns.IS_PENDING, 0) }, null, null)
            } catch (t: Throwable) {
                resolver.delete(uri, null, null)
                throw t
            }
            return name
        }
        val pubType = when {
            isImg -> Environment.DIRECTORY_PICTURES
            isVid -> Environment.DIRECTORY_MOVIES
            isAud -> Environment.DIRECTORY_MUSIC
            else -> Environment.DIRECTORY_DOWNLOADS
        }
        val dir = try {
            @Suppress("DEPRECATION")
            File(Environment.getExternalStoragePublicDirectory(pubType), "Kyoko").apply { mkdirs() }
                .takeIf { it.canWrite() }
        } catch (_: Throwable) { null } ?: (getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: filesDir)
        var target = File(dir, name)
        var n = 1
        while (target.exists()) {
            target = File(dir, name.substringBeforeLast('.') + " ($n)" + (if (name.contains('.')) "." + name.substringAfterLast('.') else ""))
            n++
        }
        FileOutputStream(target).use { writer(it) }
        try {
            MediaScannerConnection.scanFile(this, arrayOf(target.absolutePath), arrayOf(mime), null)
        } catch (_: Throwable) {
        }
        return target.name
    }

    override fun onDestroy() {
        handler.removeCallbacksAndMessages(null)
        filePathCallback?.onReceiveValue(null)
        filePathCallback = null
        if (::webView.isInitialized) {
            try {
                rootView.removeView(webView)
                webView.stopLoading()
                webView.removeJavascriptInterface("KyokoNative")
                webView.webChromeClient = null
                webView.webViewClient = WebViewClient()
                webView.destroy()
            } catch (_: Throwable) {
            }
        }
        ioExecutor.shutdownNow()
        super.onDestroy()
    }

    companion object {
        private const val MAX_SPLASH_MS = 6500L
        private const val MAX_TORRENT_INTENT_BYTES = 20 * 1024 * 1024
        private const val THEME_SYNC_JS =
            "(function(){try{if(window.__kyokoThemeObs)return;window.__kyokoThemeObs=true;" +
                "var send=function(){var t=document.documentElement.getAttribute('data-theme')||'dark';" +
                "if(window.KyokoNative&&window.KyokoNative.setTheme)window.KyokoNative.setTheme(t);};" +
                "send();new MutationObserver(send).observe(document.documentElement," +
                "{attributes:true,attributeFilter:['data-theme']});}catch(e){}})();"
    }
}
