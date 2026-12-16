package dev.wetube.zero.web

import android.webkit.JavascriptInterface

/**
 * The page → host half of the bridge.
 *
 * `@JavascriptInterface` methods are called on a WebView-owned background
 * thread, so nothing in here may touch a view. Everything is handed to
 * [WebEngine], which hops to the main thread itself.
 *
 * The page reaches us as `WeTubeZero.post(json)`, matching the Electron
 * prototype's `ipcRenderer.send('wz:event', …)` call sites one for one.
 */
class WebBridge(private val engine: WebEngine) {

    @JavascriptInterface
    fun post(json: String) = engine.onPageMessage(json)

    /**
     * Synchronous, and therefore the only call the page can make at document
     * start: every feature loop asks for its state before the first frame.
     */
    @JavascriptInterface
    fun getSettings(): String = engine.settingsJson()

    /** Lets the page detect a bridge from an older build and degrade. */
    @JavascriptInterface
    fun bridgeVersion(): Int = BRIDGE_VERSION

    companion object {
        const val NAME = "WeTubeZero"
        const val BRIDGE_VERSION = 1
    }
}
