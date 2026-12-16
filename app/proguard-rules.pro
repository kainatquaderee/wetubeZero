# The page script is injected as a string asset and the WebView bridge is
# reflection-based, so keep the annotated members.
-keepclassmembers class dev.wetube.zero.web.** {
    @android.webkit.JavascriptInterface <methods>;
}
-keep class dev.wetube.zero.web.WebBridge { *; }
