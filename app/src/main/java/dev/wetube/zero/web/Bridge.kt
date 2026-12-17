package dev.wetube.zero.web

import android.app.Application
import android.os.Handler
import android.os.Looper
import android.util.Log
import org.json.JSONObject
import org.mozilla.geckoview.GeckoRuntime
import org.mozilla.geckoview.GeckoRuntimeSettings
import org.mozilla.geckoview.WebExtension

/**
 * The native end of the bridge between the app and the page.
 *
 * GeckoView offers an app neither `evaluateJavascript` nor a Java object visible
 * from the page, so the two sides meet through the bundled WebExtension instead:
 *
 *   page.js (MAIN) -> relay.js (isolated) -> bg.js -> native port -> here
 *
 * This object owns the process's single [GeckoRuntime] and the native port the
 * extension's background script opens with `connectNative`, and it is the only
 * way a message travels in either direction. The bridge is deliberately dumb:
 * the encoding of a message is [WebEngine]'s business, not its own.
 */
object Bridge {

    private const val TAG = "wetubeZero"

    /** Where the packaged extension lives inside the APK. */
    const val EXT_URI = "resource://android/assets/web_extensions/wetubezero/"

    /**
     * The extension's stable id. It has to be one of our own and it must not
     * collide with anything else in the process, so it is the app's id.
     */
    const val EXT_ID = "[EMAIL_REDACTED]"

    /** The name `bg.js` passes to `connectNative`, matched against on this side. */
    const val NATIVE_APP = "wetubezero.bridge"

    /**
     * The runtime, once [start] has built it.
     *
     * A session cannot open before the runtime exists, and the runtime can only
     * be built in `Application.onCreate`, so every reader waits on this.
     */
    @Volatile
    var runtime: GeckoRuntime? = null
        private set

    /**
     * Called on the main thread for every message that arrives from the page.
     *
     * One listener, set once, by [WebEngine]: a page message is the page's own
     * state and only the engine knows what to do with it.
     */
    @Volatile
    var onMessage: ((JSONObject) -> Unit)? = null

    /**
     * Called on the main thread once the extension has opened the native port.
     *
     * Everything the app sends before this is refused, so the listener exists to
     * let the engine push the state that must not wait for a page: the guest
     * cookie rule and the page-visible settings.
     */
    @Volatile
    var onPortOpen: (() -> Unit)? = null

    private val main = Handler(Looper.getMainLooper())
    private var port: WebExtension.Port? = null

    /**
     * Sends one message down the native channel.
     *
     * Returns false when the channel is not open, which happens for the first
     * moments of the app's life: the extension has to load and open the port.
     * The engine treats a false as "retry", never as lost.
     */
    @Synchronized
    fun send(payload: JSONObject): Boolean {
        val channel = port ?: return false
        return runCatching { channel.postMessage(payload) }.isSuccess
    }

    /** True once the extension's background script has opened the native port. */
    val connected: Boolean get() = port != null

    /**
     * Builds the runtime and installs the extension.
     *
     * Must be called from `Application.onCreate`, and only in the process that
     * hosts the UI: building a runtime inside one of Gecko's own content, GPU or
     * crash processes walks into the engine's own startup and takes the process
     * down with it. The caller is the one that knows which process it is.
     */
    fun start(app: Application) {
        if (runtime != null) return
        try {
            val settings = GeckoRuntimeSettings.Builder()
                .javaScriptEnabled(true)
                // Every `console.log` from the extension and the page becomes a
                // logcat line. With no devtools able to attach to a GeckoView,
                // this is the only view of what the page is doing.
                .consoleOutput(true)
                .build()
            val created = GeckoRuntime.create(app, settings)
            runtime = created
            created.webExtensionController.ensureBuiltIn(EXT_URI, EXT_ID).accept(
                { extension -> main.post { extension?.setMessageDelegate(Native, NATIVE_APP) } },
                { error -> Log.e(TAG, "extension install failed", error) },
            )
        } catch (t: Throwable) {
            Log.e(TAG, "GeckoRuntime creation failed", t)
        }
    }

    private object Native : WebExtension.MessageDelegate {
        override fun onConnect(connection: WebExtension.Port) {
            connection.setDelegate(Replies)
            port = connection
            main.post { onPortOpen?.invoke() }
        }
    }

    private object Replies : WebExtension.PortDelegate {
        override fun onPortMessage(message: Any, connection: WebExtension.Port) {
            val json = message as? JSONObject ?: return
            main.post { onMessage?.invoke(json) }
        }

        override fun onDisconnect(connection: WebExtension.Port) {
            if (port === connection) port = null
        }
    }
}
