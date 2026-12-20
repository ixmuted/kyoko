# Keep Chaquopy Python bridge & runtime classes intact under R8 minification
-keep class com.chaquo.python.** { *; }
-dontwarn com.chaquo.python.**

# Keep AndroidX WebKit & SplashScreen reflective hooks
-keep class androidx.webkit.** { *; }
-keep class androidx.core.splashscreen.** { *; }

# Keep JavascriptInterface annotations and bridge methods for WebView JS <-> Kotlin calls
-keepattributes *Annotation*
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}

# Keep Kyoko app components and inner bridges referenced from AndroidManifest / WebView
-keep class com.kyoko.app.MainActivity { *; }
-keep class com.kyoko.app.MainActivity$NativeBridge { *; }
-keep class com.kyoko.app.KyokoService { *; }
