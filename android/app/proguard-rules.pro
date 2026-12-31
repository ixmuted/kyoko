-keep class com.sun.jna.** { *; }
-keep class * implements com.sun.jna.** { *; }
-keep class uniffi.kyoko_core.** { *; }
-keep, includedescriptorclasses class org.rustls.platformverifier.** { *; }
-keep class com.kyoko.app.engine.AndroidTlsInit { *; }
-dontwarn java.awt.**

-renamesourcefileattribute SourceFile
-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
    public static int i(...);
}
