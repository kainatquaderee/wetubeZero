package dev.wetube.zero.ui.watch

import android.content.res.Configuration
import android.util.Log
import androidx.compose.animation.AnimatedVisibility
import androidx.compose.animation.fadeIn
import androidx.compose.animation.fadeOut
import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.Comment
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material.icons.filled.Fullscreen
import androidx.compose.material.icons.filled.FullscreenExit
import androidx.compose.material.icons.filled.Headphones
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.PictureInPictureAlt
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.ScreenLockLandscape
import androidx.compose.material.icons.filled.ScreenRotation
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.Share
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.SkipPrevious
import androidx.compose.material.icons.filled.ThumbDown
import androidx.compose.material.icons.filled.ThumbUp
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.platform.LocalHapticFeedback
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.ui.hapticfeedback.HapticFeedbackType
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.wetube.zero.data.AppSettings
import dev.wetube.zero.data.DownloadKind
import dev.wetube.zero.ui.Thumb
import dev.wetube.zero.ui.SubscribePill
import dev.wetube.zero.ui.ZeroChip
import dev.wetube.zero.ui.formatCount
import dev.wetube.zero.ui.formatSpeed
import dev.wetube.zero.ui.formatTime
import dev.wetube.zero.ui.holdToTwoX
import dev.wetube.zero.ui.playerGestures
import dev.wetube.zero.ui.theme.ZeroPalette
import dev.wetube.zero.web.PlayerState
import dev.wetube.zero.web.Related
import kotlinx.coroutines.delay

private const val AUTO_HIDE_MS = 3600L

/**
 * Our own player transport, drawn over the real `<video>` the page is playing.
 *
 * The page is put into `.wz-watch`, which strips YouTube's chrome down to the
 * bare video rectangle; everything the user taps in here is either a command on
 * the page bus or a host-side move (minimise, audio mode, download). That is why
 * this screen can look nothing like YouTube and still play YouTube.
 *
 * Inline is a video box with a panel beneath it; fullscreen is that same box
 * grown to fill the device, with the panel replaced by a floating control row.
 */
@Composable
fun WatchOverlay(
    app: AppSettings,
    player: PlayerState,
    dislikes: Long,
    blocked: Int,
    skips: Int,
    related: List<Related>,
    immersive: Boolean,
    onPageCmd: (String, String) -> Unit,
    onSpeed: (Float) -> Unit,
    onQuality: (Int) -> Unit,
    onCaptions: (Boolean) -> Unit,
    onDownload: (DownloadKind) -> Unit,
    onOpenVideo: (String) -> Unit,
    onBack: () -> Unit,
    onMinimise: () -> Unit,
    onFullscreen: () -> Unit,
    onAudioOnly: () -> Unit,
    onDetails: () -> Unit,
    onComments: () -> Unit,
    onChannel: () -> Unit,
    onSubscribe: () -> Unit,
    onLike: () -> Unit,
    onDislike: () -> Unit,
    onShare: () -> Unit,
    onRotate: () -> Unit,
    rotatePortrait: Boolean,
    onReload: () -> Unit,
) {
    var chrome by remember { mutableStateOf(true) }
    var scrub by remember { mutableStateOf<Float?>(null) }
    var holding by remember { mutableStateOf(false) }
    var sheet by remember { mutableStateOf(false) }
    val haptics = LocalHapticFeedback.current

    // Sideways, the panel and the rail cannot fit and the picture is the whole
    // point, so the watch screen takes the same shape as fullscreen — minus the
    // hidden system bars, which stay fullscreen's own doing.
    val sideways =
        LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE
    val pictureFirst = immersive || sideways

    // Nothing floats over the picture while it is playing and untouched.
    LaunchedEffect(chrome, player.playing, player.buffering) {
        if (chrome && player.playing && !player.buffering) {
            delay(AUTO_HIDE_MS)
            chrome = false
        }
    }

    // A new video always re-arms the controls, and never keeps a stale sheet.
    LaunchedEffect(player.videoId) {
        chrome = true
        sheet = false
    }

    val gestures = Modifier
        .holdToTwoX(
            enabled = app.holdToSpeed,
            onHold = {
                holding = true
                haptics.performHapticFeedback(HapticFeedbackType.LongPress)
                onPageCmd("speed", "2")
            },
            onRelease = {
                holding = false
                // The chip value, not 1×: the user's chosen speed was only ever
                // overridden for the duration of the press.
                onPageCmd("speed", app.playbackSpeed.toString())
            },
        )
        .playerGestures(
            enabled = true,
            onTap = { chrome = !chrome },
            onSeekBy = { delta -> seekBy(player, delta, onPageCmd) },
            onCentreTap = { onPageCmd(if (player.playing) "pause" else "play", "null") },
        )

    Box(Modifier.fillMaxSize()) {
        if (pictureFirst) {
            Box(Modifier.fillMaxSize().then(gestures))
            AnimatedVisibility(visible = chrome, enter = fadeIn(), exit = fadeOut()) {
                ImmersiveTransport(
                    app = app,
                    player = player,
                    immersive = immersive,
                    scrub = scrub,
                    holding = holding,
                    onScrub = { scrub = it },
                    onScrubDone = { value ->
                        scrub = null
                        Log.d("wetubeZero", "[gesture] scrubDone value=$value")
                        onPageCmd("seek", value.toString())
                    },
                    onPageCmd = onPageCmd,
                    onBack = onBack,
                    onFullscreen = onFullscreen,
                    onMinimise = onMinimise,
                    onSettings = { sheet = true },
                    onRotate = onRotate,
                    rotatePortrait = rotatePortrait,
                )
            }
        } else {
            Column(Modifier.fillMaxSize()) {
                Box(
                    Modifier
                        .fillMaxWidth()
                        .aspectRatio(16f / 9f)
                        .clickable(enabled = !chrome) { chrome = true }
                        .then(gestures),
                ) {
                    if (chrome) {
                        InlineTransport(
                            app = app,
                            player = player,
                            scrub = scrub,
                            holding = holding,
                            onScrub = { scrub = it },
                            onScrubDone = { value ->
                                scrub = null
                                Log.d("wetubeZero", "[gesture] scrubDone value=$value")
                                onPageCmd("seek", value.toString())
                            },
                            onPageCmd = onPageCmd,
                            onBack = onBack,
                            onFullscreen = onFullscreen,
                            onMinimise = onMinimise,
                            onSettings = { sheet = true; chrome = true },
                        )
                    }
                }
                WatchPanel(
                    app = app,
                    player = player,
                    dislikes = dislikes,
                    blocked = blocked,
                    skips = skips,
                    onAudioOnly = onAudioOnly,
                    onDetails = onDetails,
                    onComments = onComments,
                    onChannel = onChannel,
                    onSubscribe = onSubscribe,
                    onLike = onLike,
                    onDislike = onDislike,
                    onShare = onShare,
                )
                UpNext(related, onOpenVideo, Modifier.weight(1f))
            }
        }

        if (sheet) {
            PlayerSheet(
                app = app,
                player = player,
                onSpeed = onSpeed,
                onQuality = onQuality,
                onCaptions = onCaptions,
                onDownload = onDownload,
                onAudioOnly = { sheet = false; onAudioOnly() },
                onReload = { sheet = false; onReload() },
                onDismiss = { sheet = false },
            )
        }

        // The 2× badge is the only thing that stays on screen during a hold.
        if (holding) {
            Box(
                Modifier
                    .align(Alignment.TopStart)
                    .padding(14.dp)
                    .clip(RoundedCornerShape(999.dp))
                    .background(ZeroPalette.Accent)
                    .padding(horizontal = 12.dp, vertical = 6.dp),
            ) {
                Text(
                    text = "2×",
                    style = MaterialTheme.typography.labelLarge,
                    color = ZeroPalette.OnAccent,
                )
            }
        }

        if (player.loadError != null) {
            Text(
                text = player.loadError,
                style = MaterialTheme.typography.labelMedium,
                color = ZeroPalette.Muted,
                modifier = Modifier.align(Alignment.BottomCenter).padding(18.dp),
            )
        }
    }
}

/**
 * Relative seek, resolved against the page's own live clock.
 *
 * The host state arrives once a second, so an absolute target computed here
 * would jump from wherever the last tick happened to be; the page already has
 * the video element in hand and adds the delta to its current time.
 */
private fun seekBy(player: PlayerState, delta: Double, onPageCmd: (String, String) -> Unit) {
    Log.d("wetubeZero", "[gesture] seekBy delta=$delta hostPos=${player.positionMs / 1000.0}")
    onPageCmd("seekBy", delta.toString())
}

// --------------------------------------------------------------------- inline

/** The scrim, the centre button and the scrubber that sit on top of the video. */
@Composable
private fun InlineTransport(
    app: AppSettings,
    player: PlayerState,
    scrub: Float?,
    holding: Boolean,
    onScrub: (Float) -> Unit,
    onScrubDone: (Float) -> Unit,
    onPageCmd: (String, String) -> Unit,
    onBack: () -> Unit,
    onFullscreen: () -> Unit,
    onMinimise: () -> Unit,
    onSettings: () -> Unit,
) {
    Box(Modifier.fillMaxSize().background(ZeroPalette.ScrimSoft)) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 6.dp, vertical = 2.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(Icons.Filled.ArrowBack, contentDescription = "Back", tint = Color.White)
            }
            Spacer(Modifier.weight(1f))
            IconButton(onClick = onMinimise) {
                Icon(
                    Icons.Filled.PictureInPictureAlt,
                    contentDescription = "Minimise",
                    tint = Color.White,
                )
            }
            IconButton(onClick = onFullscreen) {
                Icon(Icons.Filled.Fullscreen, contentDescription = "Fullscreen", tint = Color.White)
            }
            IconButton(onClick = onSettings) {
                Icon(Icons.Filled.Settings, contentDescription = "Player settings", tint = Color.White)
            }
        }

        // The whole transport lives here, on the picture, and nowhere else:
        // a second play button further down the panel only reads as a duplicate.
        Row(
            Modifier.align(Alignment.Center),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(24.dp),
        ) {
            IconButton(onClick = { onPageCmd("prev", "null") }) {
                Icon(
                    Icons.Filled.SkipPrevious,
                    contentDescription = "Previous",
                    tint = Color.White,
                    modifier = Modifier.size(30.dp),
                )
            }
            Box(
                Modifier
                    .size(64.dp)
                    .clip(RoundedCornerShape(999.dp))
                    .background(ZeroPalette.Scrim)
                    .clickable { onPageCmd(if (player.playing) "pause" else "play", "null") },
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    imageVector = if (player.playing) Icons.Filled.Pause else Icons.Filled.PlayArrow,
                    contentDescription = if (player.playing) "Pause" else "Play",
                    tint = Color.White,
                    modifier = Modifier.size(34.dp),
                )
            }
            IconButton(onClick = { onPageCmd("next", "null") }) {
                Icon(
                    Icons.Filled.SkipNext,
                    contentDescription = "Next",
                    tint = Color.White,
                    modifier = Modifier.size(30.dp),
                )
            }
        }

        SeekBar(
            app = app,
            player = player,
            scrub = scrub,
            holding = holding,
            onScrub = onScrub,
            onScrubDone = onScrubDone,
            onPageCmd = onPageCmd,
            modifier = Modifier.align(Alignment.BottomCenter),
        )
    }
}

/** Fullscreen keeps the same controls but drops the panel and floats the rest. */
@Composable
private fun ImmersiveTransport(
    app: AppSettings,
    player: PlayerState,
    immersive: Boolean,
    scrub: Float?,
    holding: Boolean,
    onScrub: (Float) -> Unit,
    onScrubDone: (Float) -> Unit,
    onPageCmd: (String, String) -> Unit,
    onBack: () -> Unit,
    onFullscreen: () -> Unit,
    onMinimise: () -> Unit,
    onSettings: () -> Unit,
    onRotate: () -> Unit,
    rotatePortrait: Boolean,
) {
    Box(Modifier.fillMaxSize().background(ZeroPalette.ScrimSoft)) {
        Row(
            Modifier.fillMaxWidth().padding(horizontal = 6.dp, vertical = 2.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(Icons.Filled.ArrowBack, contentDescription = "Back", tint = Color.White)
            }
            Spacer(Modifier.weight(1f))
            // The manual way to lie the window the other way. It is here, beside
            // the picture controls, and only in fullscreen — that is the one
            // place the window's shape is ours to choose. The icon points the way
            // the press will send it, so a second press visibly does the reverse.
            IconButton(onClick = onRotate) {
                Icon(
                    if (rotatePortrait) {
                        Icons.Filled.ScreenRotation
                    } else {
                        Icons.Filled.ScreenLockLandscape
                    },
                    contentDescription = if (rotatePortrait) {
                        "Rotate to portrait"
                    } else {
                        "Rotate to landscape"
                    },
                    tint = Color.White,
                )
            }
            IconButton(onClick = onMinimise) {
                Icon(
                    Icons.Filled.PictureInPictureAlt,
                    contentDescription = "Minimise",
                    tint = Color.White,
                )
            }
            IconButton(onClick = onFullscreen) {
                Icon(
                    if (immersive) Icons.Filled.FullscreenExit else Icons.Filled.Fullscreen,
                    contentDescription = if (immersive) "Exit" else "Fullscreen",
                    tint = Color.White,
                )
            }
            IconButton(onClick = onSettings) {
                Icon(Icons.Filled.Settings, contentDescription = "Player settings", tint = Color.White)
            }
        }

        Column(
            Modifier.align(Alignment.BottomCenter).fillMaxWidth().padding(bottom = 10.dp),
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = player.title.ifBlank { "Playing" },
                style = MaterialTheme.typography.titleSmall,
                color = Color.White,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.padding(horizontal = 18.dp),
            )
            SeekBar(
                app = app,
                player = player,
                scrub = scrub,
                holding = holding,
                onScrub = onScrub,
                onScrubDone = onScrubDone,
                onPageCmd = onPageCmd,
                modifier = Modifier.fillMaxWidth(),
            )
            TransportRow(player = player, onPageCmd = onPageCmd)
        }
    }
}

/** Scrubber + elapsed / remaining. The value is a local guess only while dragging. */
@Composable
private fun SeekBar(
    app: AppSettings,
    player: PlayerState,
    scrub: Float?,
    holding: Boolean,
    onScrub: (Float) -> Unit,
    onScrubDone: (Float) -> Unit,
    onPageCmd: (String, String) -> Unit,
    modifier: Modifier = Modifier,
) {
    val duration = player.durationMs.coerceAtLeast(0L)
    val live = player.positionMs.coerceIn(0L, if (duration > 0L) duration else Long.MAX_VALUE)
    val seconds = scrub ?: (live / 1000f)
    val total = duration / 1000f

    Column(modifier.padding(horizontal = 10.dp)) {
        Slider(
            value = seconds.coerceIn(0f, if (total > 0f) total else seconds),
            onValueChange = { onScrub(it) },
            onValueChangeFinished = { scrub?.let(onScrubDone) },
            valueRange = 0f..(if (total > 0f) total else 1f),
            enabled = duration > 0L,
            colors = SliderDefaults.colors(
                thumbColor = ZeroPalette.Accent,
                activeTrackColor = ZeroPalette.Accent,
                inactiveTrackColor = ZeroPalette.Raised,
                disabledThumbColor = ZeroPalette.Dim,
                disabledActiveTrackColor = ZeroPalette.Outline,
                disabledInactiveTrackColor = ZeroPalette.Outline,
            ),
            modifier = Modifier.fillMaxWidth(),
        )
        Row(Modifier.fillMaxWidth().padding(horizontal = 6.dp)) {
            Text(
                text = formatTime((seconds * 1000f).toLong()),
                style = MaterialTheme.typography.labelSmall,
                color = Color.White,
            )
            Spacer(Modifier.weight(1f))
            if (!holding) {
                Text(
                    text = "${formatSpeed(player.speed)} · ${formatTime(duration - live)}",
                    style = MaterialTheme.typography.labelSmall,
                    color = ZeroPalette.Muted,
                )
            }
        }
        if (player.buffering) {
            Text(
                text = "Buffering…",
                style = MaterialTheme.typography.labelSmall,
                color = ZeroPalette.Accent,
                modifier = Modifier.padding(start = 6.dp),
            )
        }
        if (player.adPlaying && app.adAutoSkip) {
            Text(
                text = "Ad — skipping",
                style = MaterialTheme.typography.labelSmall,
                color = ZeroPalette.Good,
                modifier = Modifier.padding(start = 6.dp),
            )
        }
    }
}

// ---------------------------------------------------------------------- panel

/** Everything native about the watch screen: the title, the counts, the actions. */
@Composable
private fun WatchPanel(
    app: AppSettings,
    player: PlayerState,
    dislikes: Long,
    blocked: Int,
    skips: Int,
    onAudioOnly: () -> Unit,
    onDetails: () -> Unit,
    onComments: () -> Unit,
    onChannel: () -> Unit,
    onSubscribe: () -> Unit,
    onLike: () -> Unit,
    onDislike: () -> Unit,
    onShare: () -> Unit,
) {
    Column(
        Modifier
            .fillMaxWidth()
            // Opaque on purpose. The engine fills the whole window on WATCH —
            // shrinking it is what used to pause the page — so the strip under
            // the picture is live YouTube, and this panel is what hides it.
            .background(ZeroPalette.Canvas)
            .padding(horizontal = 18.dp, vertical = 14.dp),
    ) {
        Text(
            text = player.title.ifBlank { "…" },
            style = MaterialTheme.typography.titleMedium,
            color = ZeroPalette.Text,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
        )

        // One quiet line for everything that is not worth a button. Views and
        // upload age lead, the way YouTube's own watch page puts them under the
        // title; the channel's subscriber count already sits in the row below.
        val meta = buildList {
            if (player.views.isNotBlank()) add(player.views)
            if (player.age.isNotBlank()) add(player.age)
            if (app.showDislikes && dislikes > 0L) add("${formatCount(dislikes)} dislikes")
            if (blocked > 0) add("$blocked blocked")
            if (skips > 0) add("$skips skipped")
        }
        if (meta.isNotEmpty()) {
            Text(
                text = meta.joinToString("  ·  "),
                style = MaterialTheme.typography.labelMedium,
                color = ZeroPalette.Dim,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.padding(top = 4.dp),
            )
        }

        // The channel row: who made it on the left, what you can do with it on
        // the right. Every one of these is the page's own control, tapped for
        // real — YouTube refuses a JavaScript click, so the host dispatches the
        // touch (see WebEngine.tap).
        Row(
            Modifier.fillMaxWidth().padding(top = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            val owner = player.owner
            Box(
                Modifier
                    .size(38.dp)
                    .clip(CircleShape)
                    .background(ZeroPalette.Raised)
                    .clickable(onClick = onChannel),
            ) {
                if (owner != null && owner.avatar.isNotEmpty()) {
                    Thumb(owner.avatar, Modifier.fillMaxSize())
                } else {
                    Icon(
                        Icons.Filled.Person,
                        contentDescription = "Channel",
                        tint = ZeroPalette.Muted,
                        modifier = Modifier.align(Alignment.Center).size(20.dp),
                    )
                }
            }
            Column(Modifier.weight(1f).padding(start = 10.dp)) {
                Text(
                    text = owner?.name?.ifBlank { player.channel }.orEmpty().ifBlank { "Channel" },
                    style = MaterialTheme.typography.titleSmall,
                    color = ZeroPalette.Text,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                    modifier = Modifier.clickable(onClick = onChannel),
                )
                if (owner != null && owner.subscribers.isNotEmpty()) {
                    Text(
                        text = "${owner.subscribers} subscribers",
                        style = MaterialTheme.typography.labelSmall,
                        color = ZeroPalette.Muted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            SubscribePill(subscribed = owner?.subscribed == true, onClick = onSubscribe)
        }

        Row(
            Modifier.fillMaxWidth().padding(top = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            MutedAction(
                icon = Icons.Filled.ThumbUp,
                label = if (player.likes.likes > 0L) formatCount(player.likes.likes) else "Like",
                active = player.likes.liked,
                onClick = onLike,
            )
            MutedAction(
                icon = Icons.Filled.ThumbDown,
                label = null,
                active = player.likes.disliked,
                onClick = onDislike,
            )
            MutedAction(
                icon = Icons.Filled.Share,
                label = "Share",
                active = false,
                onClick = onShare,
            )
            Spacer(Modifier.weight(1f))
        }

        Row(
            Modifier
                .fillMaxWidth()
                .padding(top = 10.dp)
                .horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            ZeroChip("Comments", false, onComments, Icons.AutoMirrored.Filled.Comment)
            ZeroChip("Audio only", false, onAudioOnly, Icons.Filled.Headphones)
            ZeroChip("Details", false, onDetails, Icons.Filled.Info)
        }
    }
}

/** One icon-plus-optional-count action, tinted to say whether it is on. */
@Composable
private fun MutedAction(
    icon: androidx.compose.ui.graphics.vector.ImageVector,
    label: String?,
    active: Boolean,
    onClick: () -> Unit,
) {
    Row(
        Modifier
            .clip(RoundedCornerShape(999.dp))
            .clickable(onClick = onClick)
            .padding(horizontal = 10.dp, vertical = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Icon(
            icon,
            contentDescription = label,
            tint = if (active) ZeroPalette.Accent else ZeroPalette.Muted,
            modifier = Modifier.size(20.dp),
        )
        if (!label.isNullOrEmpty()) {
            Text(
                text = label,
                style = MaterialTheme.typography.labelLarge,
                color = if (active) ZeroPalette.Accent else ZeroPalette.Muted,
                modifier = Modifier.padding(start = 6.dp),
            )
        }
    }
}

/**
 * The page's recommendation rail, drawn natively.
 *
 * This is the answer to the dead space under the panel: the page still computes
 * the list (it is the page's own algorithm, not ours), but its copy is hidden in
 * WATCH, so the same rows are re-drawn here where they can be scrolled without
 * fighting the player for the screen.
 */
@Composable
private fun UpNext(
    items: List<Related>,
    onOpen: (String) -> Unit,
    modifier: Modifier = Modifier,
) {
    LazyColumn(
        // Also opaque: this rail covers the rest of the window, and the page's
        // own copy of it is only hidden, not gone.
        modifier.fillMaxWidth().background(ZeroPalette.Canvas),
        contentPadding = PaddingValues(bottom = 24.dp),
    ) {
        item {
            Text(
                text = "Up next",
                style = MaterialTheme.typography.titleMedium,
                color = ZeroPalette.Text,
                modifier = Modifier.padding(start = 16.dp, end = 16.dp, top = 8.dp, bottom = 10.dp),
            )
        }
        items(items, key = { it.videoId }) { item ->
            // Full-width cards, the shape YouTube's own watch page uses: the
            // picture first, then title and channel · views · age underneath.
            Column(
                Modifier
                    .fillMaxWidth()
                    .clickable { onOpen(item.videoId) }
                    .padding(bottom = 14.dp),
            ) {
                Box(
                    Modifier
                        .fillMaxWidth()
                        .aspectRatio(16f / 9f)
                        .background(ZeroPalette.Raised),
                ) {
                    Thumb(item.thumbUrl, Modifier.fillMaxSize())
                    if (item.length.isNotEmpty()) {
                        Text(
                            text = item.length,
                            style = MaterialTheme.typography.labelMedium,
                            color = Color.White,
                            modifier = Modifier
                                .align(Alignment.BottomEnd)
                                .padding(10.dp)
                                .clip(RoundedCornerShape(4.dp))
                                .background(ZeroPalette.Scrim)
                                .padding(horizontal = 6.dp, vertical = 2.dp),
                        )
                    }
                }
                Row(
                    Modifier
                        .fillMaxWidth()
                        .padding(start = 16.dp, end = 16.dp, top = 12.dp),
                    verticalAlignment = Alignment.Top,
                ) {
                    Column(Modifier.weight(1f)) {
                        Text(
                            text = item.title,
                            style = MaterialTheme.typography.titleMedium,
                            color = ZeroPalette.Text,
                            maxLines = 2,
                            overflow = TextOverflow.Ellipsis,
                        )
                        val sub = listOf(item.channel, item.meta)
                            .filter { it.isNotBlank() }
                            .joinToString(" · ")
                        if (sub.isNotEmpty()) {
                            Text(
                                text = sub,
                                style = MaterialTheme.typography.bodyMedium,
                                color = ZeroPalette.Muted,
                                maxLines = 2,
                                overflow = TextOverflow.Ellipsis,
                                modifier = Modifier.padding(top = 4.dp),
                            )
                        }
                    }
                }
            }
        }
    }
}

/**
 * The transport bar itself, for the fullscreen layout where there is no picture
 * box to hang the controls on.
 *
 * Play, previous and next only: speed, quality, captions and downloads live
 * behind the gear in [PlayerSheet], because a row of seven equal buttons reads
 * as a tool-bar rather than a player. In the inline layout the same three
 * controls sit on the video instead, so this row never repeats them.
 */
@Composable
private fun TransportRow(
    player: PlayerState,
    onPageCmd: (String, String) -> Unit,
    modifier: Modifier = Modifier,
) {
    Row(
        modifier.fillMaxWidth().padding(top = 8.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceEvenly,
    ) {
        IconButton(onClick = { onPageCmd("prev", "null") }) {
            Icon(Icons.Filled.SkipPrevious, contentDescription = "Previous", tint = ZeroPalette.Muted)
        }

        // The one thing bigger than the rest: play.
        Box(
            Modifier
                .size(52.dp)
                .clip(RoundedCornerShape(999.dp))
                .background(ZeroPalette.Raised)
                .clickable { onPageCmd(if (player.playing) "pause" else "play", "null") },
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                imageVector = if (player.playing) Icons.Filled.Pause else Icons.Filled.PlayArrow,
                contentDescription = if (player.playing) "Pause" else "Play",
                tint = ZeroPalette.Text,
                modifier = Modifier.size(28.dp),
            )
        }

        IconButton(onClick = { onPageCmd("next", "null") }) {
            Icon(Icons.Filled.SkipNext, contentDescription = "Next", tint = ZeroPalette.Muted)
        }
    }
}
