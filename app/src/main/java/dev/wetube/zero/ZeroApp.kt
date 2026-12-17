package dev.wetube.zero

import android.app.Application
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.SettingsStore
import dev.wetube.zero.net.ReturnYouTubeDislike
import dev.wetube.zero.net.SponsorBlock
import dev.wetube.zero.net.StreamResolver
import dev.wetube.zero.play.OfflinePlayer
import dev.wetube.zero.web.Bridge
import dev.wetube.zero.web.WebEngine
import okhttp3.OkHttpClient

/**
 * Process-wide singletons.
 *
 * The engine lives here rather than in an Activity on purpose: a foreground
 * playback service can outlive every Activity, and a session that an Activity
 * owned would be torn down with it, taking the audio with it.
 *
 * Everything is lazy and touched only from the main thread, because that is
 * where a Gecko session may legally be used.
 */
object Zero {

    lateinit var app: Application
        private set

    val settings: SettingsStore by lazy { SettingsStore(app) }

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
     * read by media3 straight off storage while the engine, if it is anywhere,
     * is somewhere else entirely.
     */
    val offline: OfflinePlayer by lazy { OfflinePlayer(app) }

    val engine: WebEngine by lazy {
        WebEngine(app, settings, sponsorBlock, dislike, streams, http, downloads)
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
        // Only the default process may build a GeckoRuntime. Application.onCreate
        // runs once per process, and Gecko spawns a content process per tab plus
        // a GPU and a crash helper; a runtime built inside one of those is fatal.
        if (currentProcessName() == packageName) {
            Bridge.start(this)
        }
    }

    /**
     * The name of the process this is running in.
     *
     * Read from the kernel rather than `getProcessName()`, which only exists
     * from API 28 while the app ships down to API 26. The default process is
     * spelled [packageName]; a Gecko content, GPU or crash process is not.
     */
    private fun currentProcessName(): String? =
        runCatching {
            java.io.File("/proc/self/cmdline").readText().substringBefore('\u0000')
        }.getOrNull()?.takeIf { it.isNotEmpty() }
}
