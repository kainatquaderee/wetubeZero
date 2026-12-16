package dev.wetube.zero.ui

import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.PaddingValues
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.collectAsState
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Delete
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import dev.wetube.zero.data.DownloadItem
import dev.wetube.zero.data.DownloadKind
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.DownloadStatus
import dev.wetube.zero.ui.theme.ZeroPalette
import dev.wetube.zero.web.WebEngine

/**
 * What has been recorded off YouTube, and what is being recorded right now.
 *
 * Recording is real time and needs the picture running, so this list is as much
 * a progress report as a library: a row that is filling up means the video is
 * playing, and its stop button is how the recording is ended early.
 */
@Composable
fun DownloadsScreen(
    downloads: DownloadManager,
    engine: WebEngine,
    onPlay: (DownloadItem) -> Unit,
) {
    val items by downloads.items.collectAsState()

    // Whatever previous runs left in the folder belongs in the list.
    LaunchedEffect(Unit) { downloads.refreshFromDisk() }

    if (items.isEmpty()) {
        Column(
            Modifier.fillMaxSize().padding(32.dp),
            verticalArrangement = Arrangement.Center,
            horizontalAlignment = Alignment.CenterHorizontally,
        ) {
            Text(
                text = "No downloads yet",
                style = MaterialTheme.typography.titleMedium,
                color = ZeroPalette.Text,
            )
            Text(
                text = "Tap the download button on the watch screen to keep a video or " +
                    "its audio. It records while the video plays, so a long one takes " +
                    "as long as it runs. Progress lives here.",
                style = MaterialTheme.typography.bodyMedium,
                color = ZeroPalette.Muted,
                modifier = Modifier.padding(top = 8.dp),
            )
        }
        return
    }

    LazyColumn(
        Modifier.fillMaxSize(),
        contentPadding = PaddingValues(
            horizontal = 14.dp,
            vertical = 12.dp,
        ),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        items(items, key = { it.videoId + it.path + it.status.name }) { item ->
            DownloadRow(
                item = item,
                onStop = engine::finishDownload,
                onDelete = { downloads.delete(item) },
                onRetry = { engine.startDownload(item.videoId, item.title, item.kind) },
                onPlay = onPlay,
            )
        }
    }
}

@Composable
private fun DownloadRow(
    item: DownloadItem,
    onStop: () -> Unit,
    onDelete: () -> Unit,
    onRetry: () -> Unit,
    onPlay: (DownloadItem) -> Unit,
) {
    val playable = item.status == DownloadStatus.DONE && item.path.isNotEmpty()
    ZeroCard(
        Modifier
            .fillMaxWidth()
            .then(if (playable) Modifier.clickable { onPlay(item) } else Modifier),
    ) {
        Column(Modifier.padding(horizontal = 16.dp, vertical = 12.dp)) {
            Row(verticalAlignment = Alignment.CenterVertically) {
                Column(Modifier.weight(1f)) {
                    Text(
                        text = item.title,
                        style = MaterialTheme.typography.bodyLarge,
                        color = ZeroPalette.Text,
                        maxLines = 2,
                        overflow = TextOverflow.Ellipsis,
                    )
                    Text(
                        text = statusLine(item),
                        style = MaterialTheme.typography.labelMedium,
                        color = when (item.status) {
                            DownloadStatus.FAILED -> ZeroPalette.Accent
                            DownloadStatus.DONE -> ZeroPalette.Good
                            else -> ZeroPalette.Muted
                        },
                    )
                }
                Spacer(Modifier.width(8.dp))
                when (item.status) {
                    // Ends the recording early and keeps what was written.
                    DownloadStatus.RUNNING, DownloadStatus.QUEUED -> IconButton(onClick = onStop) {
                        Icon(Icons.Filled.Close, contentDescription = "Stop", tint = ZeroPalette.Muted)
                    }

                    DownloadStatus.FAILED, DownloadStatus.CANCELLED -> IconButton(onClick = onRetry) {
                        Icon(Icons.Filled.Refresh, contentDescription = "Retry", tint = ZeroPalette.Text)
                    }

                    DownloadStatus.DONE -> {
                        IconButton(onClick = { onPlay(item) }) {
                            Icon(
                                Icons.Filled.PlayArrow,
                                contentDescription = "Play",
                                tint = ZeroPalette.Accent,
                            )
                        }
                        IconButton(onClick = onDelete) {
                            Icon(Icons.Filled.Delete, contentDescription = "Delete", tint = ZeroPalette.Muted)
                        }
                    }
                }
            }

            if (item.status == DownloadStatus.RUNNING || item.status == DownloadStatus.QUEUED) {
                Spacer(Modifier.height(10.dp))
                LinearProgressIndicator(
                    progress = { item.fraction },
                    modifier = Modifier.fillMaxWidth().height(3.dp),
                    color = ZeroPalette.Accent,
                    trackColor = ZeroPalette.Raised,
                )
                if (item.total > 0L) {
                    Spacer(Modifier.height(4.dp))
                    Text(
                        text = "${bytes(item.bytes)} of ${bytes(item.total)}",
                        style = MaterialTheme.typography.labelSmall,
                        color = ZeroPalette.Dim,
                    )
                }
            }

            if (item.status == DownloadStatus.DONE && item.path.isNotEmpty()) {
                Spacer(Modifier.height(4.dp))
                Text(
                    text = item.fileName,
                    style = MaterialTheme.typography.labelSmall,
                    color = ZeroPalette.Dim,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
            }
        }
    }
}

private fun statusLine(item: DownloadItem): String = when (item.status) {
    DownloadStatus.QUEUED -> "Waiting"
    DownloadStatus.RUNNING -> "${(item.fraction * 100).toInt()}%"
    DownloadStatus.DONE -> if (item.kind == DownloadKind.AUDIO) "Saved · audio" else "Saved · video"
    DownloadStatus.FAILED -> item.error.ifBlank { "Failed" }
    DownloadStatus.CANCELLED -> "Cancelled"
}

private fun bytes(value: Long): String = when {
    value >= 1024L * 1024L * 1024L -> "%.2f GB".format(value / (1024.0 * 1024.0 * 1024.0))
    value >= 1024L * 1024L -> "%.1f MB".format(value / (1024.0 * 1024.0))
    value >= 1024L -> "%.0f KB".format(value / 1024.0)
    else -> "$value B"
}
