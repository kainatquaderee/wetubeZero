package dev.wetube.zero.play

import android.content.Context
import android.view.TextureView
import androidx.media3.common.AudioAttributes
import androidx.media3.common.C
import androidx.media3.common.MediaItem
import androidx.media3.common.PlaybackException
import androidx.media3.common.Player
import androidx.media3.exoplayer.ExoPlayer
import java.io.File

/**
 * The player for a file that is already on the device.
 *
 * A download is only a download if it can be watched, and nothing on the page
 * can open the bytes we wrote: the browser has no file access to our folder and
 * YouTube's player would have to be handed the file it just recorded. So the
 * saved `.webm` is played here instead, by the same engine the fallback audio
 * uses, reading the one address YouTube's SABR player never names — a path on
 * this handset's own storage.
 *
 * One instance for the life of the process, and for the same reason as the
 * shell's other singletons: opening a row while a previous one is still
 * decoding must not build a second decoder. [stop] drops the loaded file but
 * keeps the player warm, so a second tap is a `prepare` and not a `Builder`.
 *
 * A video row is handed a [TextureView] to paint into; an audio row is handed
 * `null` and simply makes a sound. Both are the same player — the kind only
 * decides whether a surface is attached.
 *
 * It is a `TextureView` and not a `SurfaceView` on purpose. A `SurfaceView`
 * lives in its own window layer *behind* the activity and needs the window to
 * punch a hole through to be seen; the Compose window here is opaque and the
 * hole never lands, so the plate stayed black. A `TextureView` draws inside the
 * view hierarchy instead, so it needs no hole and composites with everything
 * else.
 */
class OfflinePlayer(context: Context) {

    val player: ExoPlayer = ExoPlayer.Builder(context)
        .setAudioAttributes(ATTRIBUTES, true)
        .setHandleAudioBecomingNoisy(true)
        .build()

    var onEnded: (() -> Unit)? = null
    var onError: ((String) -> Unit)? = null

    /** The file currently loaded, so re-opening the same one is a seek, not a reload. */
    private var loaded: String? = null

    /** What the *button* should show: the intent, not the buffering state. */
    val wantsPlay: Boolean get() = player.playWhenReady

    val positionMs: Long get() = player.currentPosition.coerceAtLeast(0L)

    val durationMs: Long
        get() = player.duration.takeIf { it != C.TIME_UNSET }?.coerceAtLeast(0L) ?: 0L

    init {
        player.addListener(object : Player.Listener {
            override fun onPlaybackStateChanged(state: Int) {
                if (state == Player.STATE_ENDED) {
                    // The intent is over when the file is. Media3 leaves
                    // playWhenReady true after the end, which would pin the button
                    // on Pause forever and make the first tap a no-op.
                    player.playWhenReady = false
                    onEnded?.invoke()
                }
            }

            override fun onPlayerError(error: PlaybackException) {
                onError?.invoke(error.errorCodeName + ": " + error.message.orEmpty())
            }
        })
    }

    /** A video surface for the screen to attach, or `null` for the audio-only rows. */
    fun surface(view: TextureView?) {
        player.setVideoTextureView(view)
    }

    fun open(path: String, fromMs: Long = 0L) {
        if (path != loaded) {
            loaded = path
            player.stop()
            player.clearMediaItems()
            player.setMediaItem(MediaItem.fromUri(File(path).toURI().toString()))
        }
        if (fromMs > 0L) player.seekTo(fromMs)
        player.playWhenReady = true
        player.prepare()
    }

    /** Play/pause — except at the end, where Play has to mean "from the top". */
    fun toggle() {
        if (!player.playWhenReady && player.playbackState == Player.STATE_ENDED) {
            player.seekTo(0L)
            player.playWhenReady = true
            return
        }
        player.playWhenReady = !player.playWhenReady
    }

    fun seekTo(ms: Long) {
        player.seekTo(ms.coerceAtLeast(0L))
    }

    fun seekBy(deltaMs: Long) {
        seekTo(player.currentPosition + deltaMs)
    }

    fun setSpeed(value: Float) {
        player.setPlaybackSpeed(value.coerceAtLeast(MIN_SPEED))
    }

    /**
     * Drops the loaded file but keeps the decoder, so returning to the list and
     * opening another row does not tear down and rebuild an ExoPlayer.
     */
    fun stop() {
        loaded = null
        player.setVideoTextureView(null)
        player.stop()
        player.clearMediaItems()
    }

    companion object {
        /** Slower than this and the file is not really playing. */
        private const val MIN_SPEED = 0.25f

        private val ATTRIBUTES: AudioAttributes = AudioAttributes.Builder()
            .setUsage(C.USAGE_MEDIA)
            .setContentType(C.AUDIO_CONTENT_TYPE_MUSIC)
            .build()
    }
}
