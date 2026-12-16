package dev.wetube.zero.play

import android.content.Context
import android.os.Handler
import android.os.Looper
import android.util.Log
import androidx.annotation.OptIn
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.common.util.UnstableApi
import androidx.media3.datasource.okhttp.OkHttpDataSource
import androidx.media3.exoplayer.ExoPlayer
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory
import okhttp3.OkHttpClient

/**
 * Sound without the page, for the one gesture Chrome will not allow.
 *
 * Blink withholds *user activation* from input while the page is not visible —
 * measured, not guessed: the same synthetic tap reports `isActive` true in the
 * foreground and false once the app is behind HOME, and a hidden page's
 * `video.play()` is rejected even when it is muted. So a play pressed on the
 * notification or a headset while the app is off-screen can never start the
 * WebView's audio, however the touch is delivered.
 *
 * The page cannot supply the sound either — it never sees an address, only a
 * SABR-fetched `blob:` — so the stream is asked of YouTube directly by
 * [dev.wetube.zero.net.StreamResolver] and played here instead: live, straight
 * from YouTube's CDN.
 *
 * The bytes are fetched by Media3 over the app's own [OkHttpClient], and that
 * is not a detail. This handset advertises a global IPv6 address on an
 * interface with no IPv6 route, so an HTTP stack that resolves on its own —
 * the framework's, or the WebView's — sits on a dead address until it times
 * out. The shared client asks for IPv4 first, and keeps its connections.
 *
 * The framework's `MediaPlayer` was tried first and cannot carry this stream:
 * it reads one file from two cursors at once, and a lone `MediaDataSource`
 * thrashed between them reopened the connection for nearly every read — five
 * seconds to prepare, then starvation. ExoPlayer gives each reader its own
 * connection, buffers ahead, and seeks properly, which is what a stream from
 * the far side of the network needs.
 *
 * One player for the life of the process, loaded afresh per video, so there is
 * no queue to police and nothing to leak.
 */
@OptIn(UnstableApi::class)
class NativeAudio(context: Context, client: OkHttpClient) {

    private val http = OkHttpDataSource.Factory(client).setUserAgent(null)

    private val player: ExoPlayer = ExoPlayer.Builder(context)
        .setMediaSourceFactory(DefaultMediaSourceFactory(http))
        .build()

    /** The address currently loaded, so a resume does not reload it. */
    private var loaded: String? = null

    /** Set once the decoder has actually buffered something. */
    var ready: Boolean = false
        private set

    /**
     * A stream of ours owns playback. True from [start] until [stop], which is
     * what the notification must show while the decoder is warming up.
     */
    var active: Boolean = false
        private set

    var onEnded: (() -> Unit)? = null
    var onError: ((String) -> Unit)? = null

    /** A call, or another player taking over. The host drops ours. */
    var onFocusLost: (() -> Unit)? = null

    /**
     * Asked every tick. ExoPlayer answers both in any state — it does not throw
     * the way `MediaPlayer` does before PREPARED (`onError(-38, 0)`, which is
     * how the first background resume failed) — but it reports [C.TIME_UNSET]
     * for a duration it does not know yet, a large negative, which must never
     * reach a progress bar.
     */
    val positionMs: Long get() = player.currentPosition.coerceAtLeast(0L)

    val durationMs: Long
        get() = player.duration.takeIf { it != C.TIME_UNSET }?.coerceAtLeast(0L) ?: 0L

    init {
        // `true` hands audio focus to ExoPlayer, which both takes it and gives
        // it back; the listener below only reports the giving back.
        player.setAudioAttributes(ATTRIBUTES, true)
        // The screen is normally off in the state this exists for, and an audio
        // stream alone does not keep the CPU awake.
        player.setWakeMode(C.WAKE_MODE_NETWORK)
        player.addListener(object : Player.Listener {
            override fun onPlaybackStateChanged(state: Int) {
                if (state == Player.STATE_READY) ready = true
                if (state == Player.STATE_ENDED) onEnded?.invoke()
            }

            override fun onPlayerError(error: PlaybackException) {
                // The cause is where the HTTP code lives; without it a 403 and a
                // dead connection read the same in the log.
                val cause = error.cause
                val http = cause as? androidx.media3.datasource.HttpDataSource.InvalidResponseCodeException
                val body = http?.responseBody?.let { String(it, Charsets.UTF_8).take(300) }
                onError?.invoke(
                    error.errorCodeName + ": " + error.message.orEmpty() +
                        (http?.let { " [HTTP ${it.responseCode}]" } ?: "") +
                        (body?.takeIf { it.isNotBlank() }?.let { " body=$it" } ?: "") +
                        (cause?.let { " (" + it.javaClass.simpleName + ")" } ?: ""),
                )
            }

            override fun onPlayWhenReadyChanged(playWhenReady: Boolean, reason: Int) {
                if (!playWhenReady &&
                    reason == Player.PLAY_WHEN_READY_CHANGE_REASON_AUDIO_FOCUS_LOSS
                ) {
                    onFocusLost?.invoke()
                }
            }
        })
    }

    /**
     * Load [url] and buffer it while the video is still on screen, without
     * making a sound: the page is playing its own audio at that moment, and the
     * resume is only allowed to become the second one to start.
     *
     * This is half of what a background resume costs. The other half is the
     * connection, and it is built here too — while there is time to spare, and
     * where a failure is invisible.
     */
    fun prime(url: String, headers: Map<String, String>) {
        if (!onMainThread()) {
            main.post { prime(url, headers) }
            return
        }
        load(url, headers)
        // Nothing is audible yet, so the page keeps the audio focus and the
        // speakers; this only fills the buffer behind it.
        player.prepare()
    }

    /**
     * Make a sound. [url] is normally the one [prime] has already buffered, in
     * which case this is a seek and a play, and the sound is immediate.
     */
    fun start(url: String, fromMs: Long, headers: Map<String, String>, speed: Float): Boolean {
        if (!onMainThread()) {
            main.post { start(url, fromMs, headers, speed) }
            return true
        }
        return try {
            load(url, headers)
            player.setPlaybackSpeed(speed.coerceAtLeast(MIN_SPEED))
            if (fromMs > 0L) player.seekTo(fromMs)
            player.playWhenReady = true
            player.prepare()
            active = true
            true
        } catch (t: Throwable) {
            refuse(t)
            false
        }
    }

    fun seekTo(positionMs: Long) {
        onMain { player.seekTo(positionMs.coerceAtLeast(0L)) }
    }

    fun stop() {
        active = false
        ready = false
        loaded = null
        onMain {
            player.playWhenReady = false
            player.stop()
            player.clearMediaItems()
        }
    }

    // ------------------------------------------------------------- internals

    /** A new address: whatever is loaded belongs to a video that is gone. */
    private fun load(url: String, headers: Map<String, String>) {
        if (url == loaded) return
        http.setDefaultRequestProperties(headers)
        ready = false
        loaded = url
        player.stop()
        player.clearMediaItems()
        player.setMediaItem(MediaItem.fromUri(url))
    }

    private fun refuse(t: Throwable) {
        Log.w(TAG, "native audio refused the stream", t)
        active = false
        onError?.invoke(t.message ?: t::class.java.simpleName)
    }

    /**
     * Every ExoPlayer call has to happen on the thread that built it, and this
     * player is built on the main thread. Everything else in the app is already
     * there; this only matters for the buffer warm-up, which runs off the main
     * thread so a slow network cannot hold up a frame.
     */
    private fun onMain(block: () -> Unit) {
        if (onMainThread()) block() else main.post(block)
    }

    private fun onMainThread() = Looper.myLooper() === Looper.getMainLooper()

    companion object {
        private const val TAG = "wetubeZero"

        /** Slower than this and the stream is not really playing. */
        private const val MIN_SPEED = 0.25f

        private val ATTRIBUTES: AudioAttributes = AudioAttributes.Builder()
            .setUsage(C.USAGE_MEDIA)
            .setContentType(C.AUDIO_CONTENT_TYPE_MUSIC)
            .build()

        private val main = Handler(Looper.getMainLooper())
    }
}
