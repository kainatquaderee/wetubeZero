package dev.wetube.zero.play

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.os.Build
import android.os.IBinder
import android.support.v4.media.MediaMetadataCompat
import android.support.v4.media.session.MediaSessionCompat
import android.support.v4.media.session.PlaybackStateCompat
import androidx.core.app.NotificationCompat
import androidx.core.app.ServiceCompat
import androidx.core.content.ContextCompat
import androidx.media.app.NotificationCompat.MediaStyle
import dev.wetube.zero.MainActivity
import dev.wetube.zero.R
import dev.wetube.zero.Zero

/**
 * Keeps the process — and therefore the WebView's audio — alive off-screen.
 *
 * Android is free to kill a backgrounded process at any moment; a foreground
 * service with `mediaPlayback` type is the only sanctioned way to say "this is
 * still doing something the user asked for". The notification it posts is where
 * the lock-screen, headset and Bluetooth controls land, and every one of them
 * is forwarded to the page as a command on the same bus the UI uses.
 */
class PlaybackService : Service() {

    private lateinit var session: MediaSessionCompat
    private var title: String = ""
    private var channel: String = ""
    private var playing: Boolean = false
    private var videoId: String = ""
    private var positionMs: Long = 0L
    private var durationMs: Long = 0L
    private var speed: Float = 1f

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        instance = this
        running = true
        createChannel()
        session = MediaSessionCompat(this, "wetubeZero").apply {
            setCallback(Callbacks())
            isActive = true
        }
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        when (intent?.action) {
            // The same routes the media session takes: the notification is often
            // the only thing the user can reach, and it is never in front.
            ACTION_TOGGLE -> Zero.engine.togglePlayback()
            ACTION_NEXT -> Zero.engine.requestNext()
            ACTION_PREV -> Zero.engine.requestPrevious()
            ACTION_STOP -> {
                stopSelf()
                return START_NOT_STICKY
            }
        }
        startForegroundCompat(buildNotification())
        return START_STICKY
    }

    /**
     * Swiping the app out of recents is not a stop signal when background
     * playback is on: the user is closing the window, not the music.
     */
    override fun onTaskRemoved(rootIntent: Intent?) {
        if (!Zero.settings.current.backgroundPlayback) stopSelf()
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        instance = null
        running = false
        runCatching {
            session.isActive = false
            session.release()
        }
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            stopForeground(STOP_FOREGROUND_REMOVE)
        }
        super.onDestroy()
    }

    // ------------------------------------------------------------ notification

    private fun createChannel() {
        val manager = getSystemService(NotificationManager::class.java) ?: return
        if (manager.getNotificationChannel(CHANNEL) != null) return
        manager.createNotificationChannel(
            NotificationChannel(
                CHANNEL,
                getString(R.string.playback_channel),
                NotificationManager.IMPORTANCE_LOW,
            ).apply {
                description = getString(R.string.playback_channel_desc)
                setShowBadge(false)
            },
        )
    }

    private fun startForegroundCompat(notification: Notification) {
        ServiceCompat.startForeground(
            this,
            NOTIFICATION_ID,
            notification,
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK
            } else {
                0
            },
        )
    }

    private fun buildNotification(): Notification {
        val open = PendingIntent.getActivity(
            this,
            0,
            Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP or Intent.FLAG_ACTIVITY_CLEAR_TOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )

        val label = title.ifBlank { getString(R.string.app_name) }
        val builder = NotificationCompat.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(label)
            .setContentText(channel)
            .setContentIntent(open)
            .setVisibility(NotificationCompat.VISIBILITY_PUBLIC)
            .setOnlyAlertOnce(true)
            .setShowWhen(false)
            .setOngoing(playing)
            .addAction(
                NotificationCompat.Action(
                    android.R.drawable.ic_media_previous,
                    "Previous",
                    serviceIntent(ACTION_PREV, 1),
                ),
            )
            .addAction(
                NotificationCompat.Action(
                    if (playing) android.R.drawable.ic_media_pause else android.R.drawable.ic_media_play,
                    if (playing) "Pause" else "Play",
                    serviceIntent(ACTION_TOGGLE, 2),
                ),
            )
            .addAction(
                NotificationCompat.Action(
                    android.R.drawable.ic_media_next,
                    "Next",
                    serviceIntent(ACTION_NEXT, 3),
                ),
            )
            .addAction(
                NotificationCompat.Action(
                    android.R.drawable.ic_menu_close_clear_cancel,
                    "Stop",
                    serviceIntent(ACTION_STOP, 4),
                ),
            )
            .setStyle(
                MediaStyle()
                    .setMediaSession(session.sessionToken)
                    .setShowActionsInCompactView(0, 1, 2),
            )

        if (durationMs > 0L) {
            builder.setProgress(1000, ((positionMs * 1000L) / durationMs).toInt().coerceIn(0, 1000), false)
        }
        return builder.build()
    }

    private fun serviceIntent(action: String, requestCode: Int): PendingIntent =
        PendingIntent.getService(
            this,
            requestCode,
            Intent(this, PlaybackService::class.java).setAction(action),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
        )

    private fun notifyUpdate() {
        val manager = getSystemService(NotificationManager::class.java) ?: return
        runCatching { manager.notify(NOTIFICATION_ID, buildNotification()) }
        session.setMetadata(
            MediaMetadataCompat.Builder()
                .putString(MediaMetadataCompat.METADATA_KEY_TITLE, title)
                .putString(MediaMetadataCompat.METADATA_KEY_ARTIST, channel)
                .putLong(MediaMetadataCompat.METADATA_KEY_DURATION, durationMs)
                .build(),
        )
        session.setPlaybackState(
            PlaybackStateCompat.Builder()
                .setActions(
                    PlaybackStateCompat.ACTION_PLAY_PAUSE or
                        PlaybackStateCompat.ACTION_PLAY or
                        PlaybackStateCompat.ACTION_PAUSE or
                        PlaybackStateCompat.ACTION_SKIP_TO_NEXT or
                        PlaybackStateCompat.ACTION_SKIP_TO_PREVIOUS or
                        PlaybackStateCompat.ACTION_SEEK_TO or
                        PlaybackStateCompat.ACTION_STOP,
                )
                .setState(
                    if (playing) PlaybackStateCompat.STATE_PLAYING else PlaybackStateCompat.STATE_PAUSED,
                    positionMs,
                    speed,
                )
                .build(),
        )
    }

    private fun publish(
        title: String,
        channel: String,
        playing: Boolean,
        videoId: String,
        positionMs: Long,
        durationMs: Long,
        speed: Float,
    ) {
        val changed = this.title != title ||
            this.playing != playing ||
            this.videoId != videoId ||
            this.channel != channel
        this.title = title
        this.channel = channel
        this.playing = playing
        this.videoId = videoId
        this.positionMs = positionMs
        this.durationMs = durationMs
        this.speed = speed
        startForegroundCompat(buildNotification())
        // Metadata is only worth rewriting on a real change; progress alone
        // would spam the system a few times a second.
        if (changed) notifyUpdate()
    }

    /**
     * Nothing here talks to the player directly — every control is a request.
     *
     * These arrive with no Activity in front, which is exactly the state the
     * page is not allowed to start playback in, so the engine answers a play
     * from its own audio if it has to. See `WebEngine.requestPlay`.
     */
    private inner class Callbacks : MediaSessionCompat.Callback() {
        override fun onPlay() = Zero.engine.requestPlay()
        override fun onPause() = Zero.engine.requestPause()
        override fun onSkipToNext() = Zero.engine.requestNext()
        override fun onSkipToPrevious() = Zero.engine.requestPrevious()
        override fun onSeekTo(pos: Long) = Zero.engine.requestSeek(pos / 1000.0)
        override fun onSetPlaybackSpeed(speed: Float) =
            Zero.engine.cmd("speed", speed.toString())
    }

    companion object {
        private const val CHANNEL = "playback"
        private const val NOTIFICATION_ID = 0x2E01

        const val ACTION_TOGGLE = "dev.wetube.zero.TOGGLE"
        const val ACTION_NEXT = "dev.wetube.zero.NEXT"
        const val ACTION_PREV = "dev.wetube.zero.PREV"
        const val ACTION_STOP = "dev.wetube.zero.STOP"

        @Volatile
        private var instance: PlaybackService? = null

        @Volatile
        var running: Boolean = false
            private set

        fun start(context: Context) {
            if (running) return
            runCatching {
                ContextCompat.startForegroundService(
                    context,
                    Intent(context, PlaybackService::class.java),
                )
            }
        }

        fun stop(context: Context) {
            runCatching { context.stopService(Intent(context, PlaybackService::class.java)) }
        }

        fun publish(
            context: Context,
            title: String,
            channel: String,
            playing: Boolean,
            videoId: String,
            positionMs: Long = 0L,
            durationMs: Long = 0L,
            speed: Float = 1f,
        ) {
            instance?.publish(title, channel, playing, videoId, positionMs, durationMs, speed)
        }
    }
}
