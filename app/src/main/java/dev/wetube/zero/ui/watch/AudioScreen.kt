package dev.wetube.zero.ui.watch

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.MusicNote
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.PictureInPictureAlt
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.SkipPrevious
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Slider
import androidx.compose.material3.SliderDefaults
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Brush
import androidx.compose.ui.graphics.compositeOver
import androidx.compose.ui.text.style.TextAlign
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.wetube.zero.data.AppSettings
import dev.wetube.zero.ui.Pill
import dev.wetube.zero.ui.ZeroChip
import dev.wetube.zero.ui.formatTime
import dev.wetube.zero.ui.theme.ZeroPalette
import dev.wetube.zero.web.PlayerState

private val AUDIO_SPEEDS = listOf(0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f)

/**
 * Audio-only, done properly rather than as a video with the picture turned off.
 *
 * The page is in `.wz-audio`, which hides the video surface but leaves the
 * element playing; the host then draws a music-player-sized screen of its own,
 * because listening to a talk or a set list should not look like a video with
 * the brightness down.
 */
@Composable
fun AudioScreen(
    app: AppSettings,
    player: PlayerState,
    onPageCmd: (String, String) -> Unit,
    onSpeed: (Float) -> Unit,
    onClose: () -> Unit,
    onMinimise: () -> Unit,
) {
    var scrub by remember { mutableStateOf<Float?>(null) }
    val duration = player.durationMs.coerceAtLeast(0L)
    val position = player.positionMs.coerceIn(0L, if (duration > 0L) duration else Long.MAX_VALUE)
    val seconds = scrub ?: (position / 1000f)
    val total = duration / 1000f

    Column(
        Modifier
            .fillMaxSize()
            .background(
                // The first stop is an accent tint, and a tint alone is
                // translucent — which let the page's own header show straight
                // through the top of the screen. Compositing it over the canvas
                // keeps the wash and makes the whole surface opaque.
                Brush.verticalGradient(
                    listOf(
                        ZeroPalette.Accent.copy(alpha = 0.16f).compositeOver(ZeroPalette.Canvas),
                        ZeroPalette.Canvas,
                        ZeroPalette.Canvas,
                    ),
                ),
            )
            .padding(horizontal = 22.dp),
    ) {
        Row(
            Modifier.fillMaxWidth().height(56.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onMinimise) {
                Icon(
                    Icons.Filled.PictureInPictureAlt,
                    contentDescription = "Minimise",
                    tint = ZeroPalette.Muted,
                )
            }
            Spacer(Modifier.weight(1f))
            IconButton(onClick = onClose) {
                Icon(
                    Icons.Filled.Close,
                    contentDescription = "Close",
                    tint = ZeroPalette.Text,
                )
            }
        }

        Spacer(Modifier.weight(1f))

        Box(
            Modifier
                .align(Alignment.CenterHorizontally)
                .size(180.dp)
                .clip(RoundedCornerShape(28.dp))
                .background(ZeroPalette.Elevated),
            contentAlignment = Alignment.Center,
        ) {
            Icon(
                imageVector = Icons.Filled.MusicNote,
                contentDescription = null,
                tint = ZeroPalette.Accent,
                modifier = Modifier.size(64.dp),
            )
        }

        Spacer(Modifier.height(26.dp))

        Text(
            text = player.title.ifBlank { "Nothing playing" },
            style = MaterialTheme.typography.titleMedium,
            color = ZeroPalette.Text,
            textAlign = TextAlign.Center,
            maxLines = 2,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.fillMaxWidth(),
        )
        Text(
            text = player.channel,
            style = MaterialTheme.typography.bodyMedium,
            color = ZeroPalette.Muted,
            textAlign = TextAlign.Center,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.fillMaxWidth().padding(top = 4.dp),
        )

        Spacer(Modifier.height(22.dp))

        Slider(
            value = seconds.coerceIn(0f, if (total > 0f) total else seconds),
            onValueChange = { scrub = it },
            onValueChangeFinished = {
                scrub?.let { onPageCmd("seek", it.toString()) }
                scrub = null
            },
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
        )
        Row(Modifier.fillMaxWidth()) {
            Text(
                text = formatTime((seconds * 1000f).toLong()),
                style = MaterialTheme.typography.labelSmall,
                color = ZeroPalette.Muted,
            )
            Spacer(Modifier.weight(1f))
            Text(
                text = formatTime(duration),
                style = MaterialTheme.typography.labelSmall,
                color = ZeroPalette.Muted,
            )
        }

        Spacer(Modifier.height(10.dp))

        Row(
            Modifier.fillMaxWidth(),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceEvenly,
        ) {
            IconButton(onClick = { onPageCmd("prev", "null") }) {
                Icon(Icons.Filled.SkipPrevious, contentDescription = "Previous", tint = ZeroPalette.Text)
            }
            Box(
                Modifier
                    .size(68.dp)
                    .clip(RoundedCornerShape(999.dp))
                    .background(ZeroPalette.Accent)
                    .clickable { onPageCmd(if (player.playing) "pause" else "play", "null") },
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    imageVector = if (player.playing) Icons.Filled.Pause else Icons.Filled.PlayArrow,
                    contentDescription = if (player.playing) "Pause" else "Play",
                    tint = ZeroPalette.OnAccent,
                    modifier = Modifier.size(34.dp),
                )
            }
            IconButton(onClick = { onPageCmd("next", "null") }) {
                Icon(Icons.Filled.SkipNext, contentDescription = "Next", tint = ZeroPalette.Text)
            }
        }

        Spacer(Modifier.height(20.dp))

        Row(
            Modifier.fillMaxWidth().horizontalScroll(rememberScrollState()),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            AUDIO_SPEEDS.forEach { value ->
                ZeroChip(
                    label = if (value == value.toInt().toFloat()) "${value.toInt()}×" else "${value}×",
                    selected = player.speed == value,
                    onClick = { onSpeed(value) },
                )
            }
        }

        Spacer(Modifier.weight(1f))

        Row(
            Modifier.fillMaxWidth().padding(bottom = 22.dp),
            horizontalArrangement = Arrangement.Center,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (app.audioOnlyInBackground) Pill(text = "Keeps playing in the background", tint = ZeroPalette.Good)
        }
    }
}
