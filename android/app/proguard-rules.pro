# Keep Chaquopy Python bridge & runtime classes intact under R8 minification
-keep class com.chaquo.python.** { *; }
-dontwarn com.chaquo.python.**

# Keep AndroidX WebKit & SplashScreen reflective hooks
-keep class androidx.webkit.** { *; }
-keep class androidx.core.splashscreen.** { *; }

# Keep Kyoko app components referenced from AndroidManifest
-keep class com.kyoko.app.MainActivity { *; }
-keep class com.kyoko.app.KyokoService { *; }
