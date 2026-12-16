package dev.wetube.zero

import android.app.Application
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.SettingsStore
import dev.wetube.zero.net.ReturnYouTubeDislike
import dev.wetube.zero.net.SponsorBlock
import dev.wetube.zero.net.StreamResolver
import dev.wetube.zero.play.OfflinePlayer
import dev.wetube.zero.web.AdBlocker
import dev.wetube.zero.web.WebEngine
import okhttp3.OkHttpClient

/**
 * Process-wide singletons.
 *
 * The WebView lives here rather than in an Activity on purpose: a foreground
 * playback service can outlive every Activity, and a WebView that an Activity
 * owned would be torn down with it, taking the audio with it.
 *
 * Everything is lazy and touched only from the main thread, because that is
 * where a WebView may legally be constructed.
 */
object Zero {

    lateinit var app: Application
        private set

    val settings: SettingsStore by lazy { SettingsStore(app) }

    val adBlocker: AdBlocker by lazy { AdBlocker(app) }

    val sponsorBlock: SponsorBlock by lazy { SponsorBlock() }

    val dislike: ReturnYouTubeDislike by lazy { ReturnYouTubeDislike() }

    /**
     * One connection pool for the whole app: the resolver asks YouTube for
     * addresses with it and the fallback player streams the answer with it, so
     * a connection opened while the video was on screen is still there when the
     * notification is tapped.
     */
    val http: OkHttpClient by lazy { StreamResolver.defaultClient() }

    val streams: StreamResolver by lazy { StreamResolver(http) }

    val downloads: DownloadManager by lazy { DownloadManager(app, settings) }

    /**
     * The player for a file already on the device. Separate from [engine] and
     * from the fallback inside it because a saved file is not a stream: it is
     * read by media3 straight off storage while the WebView, if it is anywhere,
     * is somewhere else entirely.
     */
    val offline: OfflinePlayer by lazy { OfflinePlayer(app) }

    val engine: WebEngine by lazy {
        WebEngine(app, settings, adBlocker, sponsorBlock, dislike, streams, http, downloads)
    }

    val started: Boolean get() = ::app.isInitialized

    fun init(application: Application) {
        app = application
    }
}

class ZeroApp : Application() {
    override fun onCreate() {
        super.onCreate()
        Zero.init(this)
    }
}
