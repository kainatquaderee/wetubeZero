package dev.wetube.zero.ui

import android.view.TextureView
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.aspectRatio
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.systemBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Forward10
import androidx.compose.material.icons.filled.MusicNote
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Replay10
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableLongStateOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import dev.wetube.zero.data.DownloadItem
import dev.wetube.zero.data.DownloadKind
import dev.wetube.zero.play.OfflinePlayer
import dev.wetube.zero.ui.theme.ZeroPalette
import kotlinx.coroutines.delay

/**
 * A saved file, played natively.
 *
 * This is the other half of the recorder: the page writes the bytes, and this
 * screen — and nothing on the page — reads them back. It is deliberately the
 * plainest screen in the app, because it only ever exists to answer one
 * question: does the file we saved actually play? A video row gets a real
 * surface, an audio row gets a plate, and both share one ExoPlayer in
 * [OfflinePlayer].
 */
@Composable
fun OfflineScreen(
    item: DownloadItem,
    player: OfflinePlayer,
    onClose: () -> Unit,
) {
    var wantsPlay by remember { mutableStateOf(true) }
    var position by remember { mutableLongStateOf(0L) }
    var duration by remember { mutableLongStateOf(0L) }
    var speed by remember { mutableFloatStateOf(1f) }
    var error by remember { mutableStateOf<String?>(null) }
    var scrubbing by remember { mutableStateOf(false) }
    var scrub by remember { mutableLongStateOf(0L) }

    val isVideo = item.kind == DownloadKind.VIDEO

    // A fresh file: load it. The surface is attached from the view side (see the
    // `update` of the AndroidView below) and must not be touched here — the view
    // is handed to the player during Compose's apply pass, which runs *before*
    // this effect, so clearing it here would take the picture away the moment it
    // arrived.
    DisposableEffect(item.path) {
        player.onEnded = { wantsPlay = false }
        player.onError = { error = it }
        player.setSpeed(speed)
        player.open(item.path)
        onDispose {
            player.onEnded = null
            player.onError = null
            player.stop()
        }
    }

    // The clock, read four times a second. The slider is the only thing that
    // has to look live, and 250 ms is below what an eye catches on a scrub bar.
    LaunchedEffect(item.path) {
        while (true) {
            wantsPlay = player.wantsPlay
            duration = player.durationMs
            if (!scrubbing) position = player.positionMs
            delay(250)
        }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(ZeroPalette.Canvas)
            .windowInsetsPadding(WindowInsets.systemBars),
    ) {
        Row(
            modifier = Modifier.fillMaxWidth().height(56.dp).padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onClose) {
                Icon(Icons.Filled.Close, contentDescription = "Close", tint = ZeroPalette.Text)
            }
            Text(
                text = item.title,
                style = MaterialTheme.typography.titleMedium,
                color = ZeroPalette.Text,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            Spacer(Modifier.width(10.dp))
            Pill(
                text = if (isVideo) "video" else "audio",
                tint = if (isVideo) ZeroPalette.Accent else ZeroPalette.Good,
            )
        }

        if (isVideo) {
            AndroidView(
                factory = { context -> TextureView(context) },
                // Attached here rather than in the effect above so it can never
                // race the load: `update` always runs after the view exists.
                update = { view -> player.surface(view) },
                modifier = Modifier.fillMaxWidth().aspectRatio(16f / 9f).background(Color.Black),
            )
        } else {
            Box(
                Modifier
                    .fillMaxWidth()
                    .aspectRatio(16f / 9f)
                    .padding(horizontal = 16.dp)
                    .clip(RoundedCornerShape(18.dp))
                    .background(ZeroPalette.Elevated),
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    Icons.Filled.MusicNote,
                    contentDescription = null,
                    tint = ZeroPalette.Accent,
                    modifier = Modifier.size(72.dp),
                )
            }
        }

        Spacer(Modifier.weight(1f))

        Column(Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 8.dp)) {
            if (error != null) {
                Text(
                    text = error.orEmpty(),
                    style = MaterialTheme.typography.bodyMedium,
                    color = ZeroPalette.Accent,
                    modifier = Modifier.padding(bottom = 10.dp),
                )
            }

            val shown = if (duration > 0L) {
                ((if (scrubbing) scrub else position).toFloat() / duration.toFloat())
                    .coerceIn(0f, 1f)
            } else {
                0f
            }
            Slider(
                value = shown,
                onValueChange = {
                    scrubbing = true
                    scrub = (it * duration).toLong()
                },
                onValueChangeFinished = {
                    player.seekTo(scrub)
                    position = scrub
                    scrubbing = false
                },
                colors = SliderDefaults.colors(
                    thumbColor = ZeroPalette.Accent,
                    activeTrackColor = ZeroPalette.Accent,
                    inactiveTrackColor = ZeroPalette.Raised,
                ),
            )
            Row(Modifier.fillMaxWidth(), verticalAlignment = Alignment.CenterVertically) {
                Text(
                    text = formatTime(if (scrubbing) scrub else position),
                    style = MaterialTheme.typography.labelMedium,
                    color = ZeroPalette.Muted,
                )
                Spacer(Modifier.weight(1f))
                Text(
                    text = formatTime(duration),
                    style = MaterialTheme.typography.labelMedium,
                    color = ZeroPalette.Muted,
                )
            }

            Spacer(Modifier.height(6.dp))

            Row(
                modifier = Modifier.fillMaxWidth(),
                verticalAlignment = Alignment.CenterVertically,
                horizontalArrangement = Arrangement.Center,
            ) {
                IconButton(onClick = { player.seekBy(-10_000L) }) {
                    Icon(
                        Icons.Filled.Replay10,
                        contentDescription = "Back 10 seconds",
                        tint = ZeroPalette.Text,
                        modifier = Modifier.size(30.dp),
                    )
                }
                Spacer(Modifier.width(20.dp))
                Box(
                    Modifier
                        .size(68.dp)
                        .clip(RoundedCornerShape(999.dp))
                        .background(ZeroPalette.Accent),
                    contentAlignment = Alignment.Center,
                ) {
                    IconButton(onClick = { player.toggle() }) {
                        Icon(
                            imageVector = if (wantsPlay) Icons.Filled.Pause else Icons.Filled.PlayArrow,
                            contentDescription = if (wantsPlay) "Pause" else "Play",
                            tint = ZeroPalette.OnAccent,
                            modifier = Modifier.size(34.dp),
                        )
                    }
                }
                Spacer(Modifier.width(20.dp))
                IconButton(onClick = { player.seekBy(10_000L) }) {
                    Icon(
                        Icons.Filled.Forward10,
                        contentDescription = "Forward 10 seconds",
                        tint = ZeroPalette.Text,
                        modifier = Modifier.size(30.dp),
                    )
                }
            }

            Spacer(Modifier.height(6.dp))

            Row(
                Modifier.fillMaxWidth(),
                horizontalArrangement = Arrangement.Center,
            ) {
                // One control, one job: cycle the speeds the rest of the app
                // offers, starting always from 1×.
                val next = SPEEDS.let { list ->
                    val at = list.indexOf(speed)
                    list[(at + 1) % list.size]
                }
                ZeroChip(
                    label = "Speed ${formatSpeed(speed)}",
                    selected = speed != 1f,
                    onClick = {
                        speed = next
                        player.setSpeed(next)
                    },
                )
            }
        }

        Spacer(Modifier.height(12.dp))
    }
}
