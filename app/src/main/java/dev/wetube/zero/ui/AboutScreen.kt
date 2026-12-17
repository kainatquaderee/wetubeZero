package dev.wetube.zero.ui

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.platform.LocalContext
import android.content.Context
import android.content.Intent
import android.net.Uri
import dev.wetube.zero.BuildConfig
import dev.wetube.zero.core.Credits
import dev.wetube.zero.ui.theme.ZeroPalette

private val FEATURES = listOf(
    "Ad blocking" to "Every request is checked inside the app's own browser extension " +
        "against a host list and YouTube's own ad paths, and cancelled before it leaves " +
        "the device.",
    "SponsorBlock" to "Segments for the current video are fetched in Kotlin and handed " +
        "to the page, which skips them itself.",
    "Return YouTube Dislike" to "The count is drawn by our own transport bar, because " +
        "the watch layout hides YouTube's.",
    "Background playback" to "The page's Page Visibility API is spoofed, the browsing " +
        "session is never paused, and a mediaPlayback foreground service holds the " +
        "process open.",
    "Audio only" to "The page hides the picture and the host draws its own music screen.",
    "Mini player" to "The page's own player is pinned into a corner with our transport " +
        "strip underneath — the same element that was playing full-screen, so it never " +
        "restarts or buffers.",
    "Playback speed" to "From the transport bar, and 2× for as long as you hold the " +
        "picture down.",
    "Quality + captions" to "Set through the page's own player, so the choice sticks " +
        "across videos.",
    "Downloads" to "The page records the player it is already running — YouTube's " +
        "streams cannot be fetched off the device any other way — and the bytes are " +
        "saved as WebM: video with sound, or audio on its own.",
    "Offline playback" to "A saved file plays in a native media3 player, so it works with " +
        "no network and does not touch the browser.",
    "Deep links" to "A tapped YouTube link offers wetubeZero in the chooser — set it " +
        "as the default to skip the chooser — and Share from any app always lands here.",
)

private val GAPS = listOf(
    "Casting / DLNA — no remote playback target yet.",
    "Invidious / Piped backends — the phone app's alternate sources are not wired in.",
    "Watch-history and playlist sync — nothing leaves the device.",
    "Subscription import — you sign in to YouTube inside the app's own browser instead.",
    "YouTube serves no downloadable file. A download here is a recording of the video as " +
        "it plays, so it takes as long as the video runs and lands as WebM; YouTube's " +
        "freshly signed stream URLs answer 403 to anything but its own player.",
    "Studio-quality formats beyond what the page offers — the recorder catches the " +
        "picture the page is actually showing.",
)

/**
 * What this is, what it does, and what it deliberately does not.
 *
 * The feature list is not decoration: the whole point of this app is that every
 * capability of the phone client survived the move to a web engine, and a reader
 * of this screen should be able to check that claim without opening the source.
 */
@Composable
fun AboutScreen() {
    val context = LocalContext.current
    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(bottom = 36.dp),
    ) {
        Text(
            text = "wetubeZero",
            style = MaterialTheme.typography.headlineMedium,
            color = ZeroPalette.Text,
            modifier = Modifier.padding(start = 22.dp, top = 20.dp),
        )
        Text(
            text = "Version ${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE})",
            style = MaterialTheme.typography.labelMedium,
            color = ZeroPalette.Dim,
            modifier = Modifier.padding(start = 22.dp, top = 2.dp),
        )

        SettingGroup(
            title = "How it plays",
            footer = "One GeckoView, created at process start and never destroyed. Compose " +
                "only moves and resizes it, so rotating the device, opening Settings or " +
                "minimising to the floating player cannot interrupt playback.",
        ) {
            SettingRow(
                title = "The real YouTube web app",
                subtitle = "YouTube's own JavaScript negotiates the streams, so the player " +
                    "signed off on the same quality and tokens a browser gets.",
            )
        }

        SettingGroup(
            title = "Features",
            footer = "Ported from the wetube phone client.",
        ) {
            FEATURES.forEachIndexed { index, (name, detail) ->
                if (index > 0) RowDivider()
                SettingRow(title = name, subtitle = detail)
            }
        }

        SettingGroup(
            title = "Not here yet",
            footer = "Listed so the gap is a choice, not a surprise.",
        ) {
            GAPS.forEachIndexed { index, gap ->
                if (index > 0) RowDivider()
                SettingRow(title = gap)
            }
        }

        SettingGroup(
            title = "Credits",
            // The license and the disclaimer in one line, because this is the
            // one screen a user scrolls to looking for exactly that.
            footer = "wetubeZero is free software, and unaffiliated with YouTube or " +
                "Google — not endorsed by them, and not connected to them.",
        ) {
            SettingRow(
                title = Credits.AUTHOR,
                subtitle = "Made wetubeZero",
            )
            RowDivider()
            SettingRow(
                title = "@${Credits.USERNAME}",
                subtitle = "GitHub — profile, issues and everything else",
                onClick = { open(context, Credits.PROFILE) },
            )
            RowDivider()
            SettingRow(
                title = "Source code",
                subtitle = Credits.REPO,
                onClick = { open(context, Credits.REPO) },
            )
        }
    }
}

/** Opens one of the credit links in whatever the device uses for the web. */
private fun open(context: Context, url: String) {
    runCatching { context.startActivity(Intent(Intent.ACTION_VIEW, Uri.parse(url))) }
}
