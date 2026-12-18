package dev.wetube.zero.ui.watch

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.MusicNote
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Videocam
import androidx.compose.material3.BottomSheetDefaults
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import dev.wetube.zero.data.AppSettings
import dev.wetube.zero.data.DownloadKind
import dev.wetube.zero.ui.ChoiceFlow
import dev.wetube.zero.ui.RowDivider
import dev.wetube.zero.ui.SettingGroup
import dev.wetube.zero.ui.SettingRow
import dev.wetube.zero.ui.ZeroSwitchRow
import dev.wetube.zero.ui.formatSpeed
import dev.wetube.zero.ui.theme.ZeroPalette
import dev.wetube.zero.web.PlayerState

internal val SPEEDS = listOf(0.25f, 0.5f, 0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f)

internal val QUALITIES = listOf(
    0 to "Auto",
    144 to "144p",
    240 to "240p",
    360 to "360p",
    480 to "480p",
    720 to "720p",
    1080 to "1080p",
    1440 to "1440p",
    2160 to "4K",
)

/**
 * The player's settings, behind the one gear on the transport bar.
 *
 * Everything here used to be a button competing with play and pause for the
 * same row: a speed readout, a quality menu, a captions toggle, a download menu.
 * None of them is used on most videos, so they are folded into the one place a
 * viewer looks when they want to change something — which leaves the transport
 * as three controls and a gear, and the video as the loudest thing on the screen.
 *
 * The choices write into the same settings the rest of the app uses, so they are
 * remembered, and they take effect at once on the page behind the sheet.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
internal fun PlayerSheet(
    app: AppSettings,
    player: PlayerState,
    onSpeed: (Float) -> Unit,
    onQuality: (Int) -> Unit,
    onCaptions: (Boolean) -> Unit,
    onDownload: (DownloadKind) -> Unit,
    onAudioOnly: () -> Unit,
    onReload: () -> Unit,
    onDismiss: () -> Unit,
) {
    ModalBottomSheet(
        onDismissRequest = onDismiss,
        containerColor = ZeroPalette.Elevated,
        contentColor = ZeroPalette.Text,
        scrimColor = ZeroPalette.Scrim,
        dragHandle = { BottomSheetDefaults.DragHandle(color = ZeroPalette.Outline) },
    ) {
        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(bottom = 24.dp),
        ) {
            Text(
                text = "Player",
                style = MaterialTheme.typography.titleLarge,
                color = ZeroPalette.Text,
                modifier = Modifier.padding(start = 22.dp, top = 2.dp, bottom = 2.dp),
            )

            SettingGroup(title = "Speed") {
                ChoiceFlow(
                    options = SPEEDS.map { it to formatSpeed(it) },
                    selected = app.playbackSpeed,
                    onSelect = onSpeed,
                )
            }

            SettingGroup(title = "Quality") {
                ChoiceFlow(
                    options = QUALITIES,
                    selected = app.videoQuality,
                    onSelect = onQuality,
                )
            }

            SettingGroup(title = "Track") {
                ZeroSwitchRow(
                    title = "Captions",
                    subtitle = "Show subtitles when the video has them",
                    checked = player.captionsOn,
                    onChange = onCaptions,
                )
                RowDivider()
                ZeroSwitchRow(
                    title = "Audio only",
                    subtitle = "Keep the sound, hand the screen to the track",
                    checked = false,
                    onChange = { if (it) onAudioOnly() },
                )
            }

            SettingGroup(title = "Save offline") {
                SettingRow(
                    title = "Video",
                    subtitle = "MP4 · downloaded, not recorded",
                    onClick = { onDownload(DownloadKind.VIDEO) },
                ) {
                    Icon(
                        Icons.Filled.Videocam,
                        contentDescription = null,
                        tint = ZeroPalette.Muted,
                        modifier = Modifier.size(20.dp),
                    )
                }
                RowDivider()
                SettingRow(
                    title = "Audio",
                    subtitle = "M4A · downloaded, not recorded",
                    onClick = { onDownload(DownloadKind.AUDIO) },
                ) {
                    Icon(
                        Icons.Filled.MusicNote,
                        contentDescription = null,
                        tint = ZeroPalette.Muted,
                        modifier = Modifier.size(20.dp),
                    )
                }
            }

            SettingGroup(title = "Page") {
                SettingRow(
                    title = "Reload page",
                    subtitle = "Recover a blank or stuck player",
                    onClick = onReload,
                ) {
                    Icon(
                        Icons.Filled.Refresh,
                        contentDescription = null,
                        tint = ZeroPalette.Muted,
                        modifier = Modifier.size(20.dp),
                    )
                }
            }
        }
    }
}
