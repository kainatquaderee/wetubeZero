package dev.wetube.zero.ui.settings

import android.widget.Toast
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalClipboardManager
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.AnnotatedString
import androidx.compose.ui.unit.dp
import dev.wetube.zero.BuildConfig
import dev.wetube.zero.data.AppSettings
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.DownloadStatus
import dev.wetube.zero.data.SettingsStore
import dev.wetube.zero.ui.ChoiceRow
import dev.wetube.zero.ui.MultiChoiceRow
import dev.wetube.zero.ui.RowDivider
import dev.wetube.zero.ui.SettingGroup
import dev.wetube.zero.ui.SettingRow
import dev.wetube.zero.ui.ZeroSwitchRow
import dev.wetube.zero.ui.theme.ZeroPalette
import org.json.JSONObject

private val START_PAGES = listOf(
    "home" to "Home",
    "shorts" to "Shorts",
    "subscriptions" to "Subscriptions",
    "library" to "Library",
    "you" to "You",
)

private val SPEEDS = listOf(0.25f, 0.5f, 0.75f, 1f, 1.25f, 1.5f, 1.75f, 2f)

private val QUALITIES = listOf(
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

private val BUDGETS = listOf(
    0 to "Unlimited",
    100 to "100 MB",
    500 to "500 MB",
    1024 to "1 GB",
    2048 to "2 GB",
)

/**
 * Every preference, in one scroll, on one screen.
 *
 * It is intentionally a plain list of [SettingGroup]s: a setting is a row of
 * data, not a screen, which is the difference between this and the phone app's
 * nested navigation.
 */
@Composable
fun SettingsScreen(
    app: AppSettings,
    settings: SettingsStore,
    downloads: DownloadManager,
) {
    val context = LocalContext.current
    val clipboard = LocalClipboardManager.current
    var transferred by remember { mutableStateOf("") }

    fun say(message: String) {
        transferred = message
        Toast.makeText(context, message, Toast.LENGTH_SHORT).show()
    }

    Column(
        Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(bottom = 32.dp),
    ) {
        SettingGroup("Playback") {
            ZeroSwitchRow(
                title = "Audio only",
                subtitle = "Keep the sound, drop the picture",
                checked = app.audioOnly,
                onChange = { on -> settings.update { it.copy(audioOnly = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Background playback",
                subtitle = "Keep the sound when you leave the app",
                checked = app.backgroundPlayback,
                onChange = { on -> settings.update { it.copy(backgroundPlayback = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Audio only in background",
                subtitle = "Switch to a music layout behind other apps",
                checked = app.audioOnlyInBackground,
                onChange = { on -> settings.update { it.copy(audioOnlyInBackground = on) } },
            )
            RowDivider()
            SettingRow(
                title = "Default speed",
                subtitle = "${app.playbackSpeed}× for every video",
            )
            ChoiceRow(
                options = SPEEDS.map { it to "${it}×" },
                selected = app.playbackSpeed,
                onSelect = { v ->
                    settings.update { it.copy(playbackSpeed = v) }
                },
            )
            RowDivider()
            SettingRow(
                title = "Preferred quality",
                subtitle = "The embedded player keeps the last word",
            )
            ChoiceRow(
                options = QUALITIES,
                selected = app.videoQuality,
                onSelect = { q -> settings.update { it.copy(videoQuality = q) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Captions",
                subtitle = "Show captions on the watch screen",
                checked = app.captionsEnabled,
                onChange = { on -> settings.update { it.copy(captionsEnabled = on) } },
            )
        }

        SettingGroup(
            title = "SponsorBlock",
            footer = "Segments are fetched from sponsor.ajay.app for the video you are " +
                "watching. Nothing about you is sent with the request.",
        ) {
            ZeroSwitchRow(
                title = "Skip sponsor segments",
                subtitle = "Uses the SponsorBlock community database",
                checked = app.sponsorBlockEnabled,
                onChange = { on -> settings.update { it.copy(sponsorBlockEnabled = on) } },
            )
            RowDivider()
            SettingRow(title = "Categories to skip")
            MultiChoiceRow(
                options = SettingsStore.SPONSOR_CATEGORIES,
                selected = app.sponsorCategories,
                onToggle = { key ->
                    val next = if (key in app.sponsorCategories) {
                        app.sponsorCategories - key
                    } else {
                        app.sponsorCategories + key
                    }
                    settings.update { it.copy(sponsorCategories = next) }
                },
            )
        }

        SettingGroup("Content") {
            ZeroSwitchRow(
                title = "Show dislike count",
                subtitle = "Return YouTube Dislike, drawn by us in the watch screen",
                checked = app.showDislikes,
                onChange = { on -> settings.update { it.copy(showDislikes = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Hide Shorts",
                subtitle = "Removes Shorts shelves and the Shorts tab",
                checked = app.hideShorts,
                onChange = { on -> settings.update { it.copy(hideShorts = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Show mature content",
                subtitle = "Stops the age gate hiding videos",
                checked = app.showMature,
                onChange = { on -> settings.update { it.copy(showMature = on) } },
            )
        }

        SettingGroup(
            title = "Privacy",
            footer = "wetubeZero has no analytics, no accounts of its own and no network " +
                "calls except the ad blocklist, SponsorBlock and the dislike count.",
        ) {
            ZeroSwitchRow(
                title = "Block ad requests",
                subtitle = "Refused inside the browser, before the page sees them",
                checked = app.adBlockEnabled,
                onChange = { on -> settings.update { it.copy(adBlockEnabled = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Skip ads automatically",
                subtitle = "Presses YouTube's own skip button the moment it appears",
                checked = app.adAutoSkip,
                onChange = { on -> settings.update { it.copy(adAutoSkip = on) } },
            )
        }

        SettingGroup("Shell") {
            ZeroSwitchRow(
                title = "Native watch screen",
                subtitle = "Hide YouTube's own control bar and use ours",
                checked = app.premiumChrome,
                onChange = { on -> settings.update { it.copy(premiumChrome = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Hold to 2×",
                subtitle = "Press and hold the picture for double speed",
                checked = app.holdToSpeed,
                onChange = { on -> settings.update { it.copy(holdToSpeed = on) } },
            )
            RowDivider()
            ZeroSwitchRow(
                title = "Keep the screen on",
                subtitle = "While wetubeZero is in front",
                checked = app.keepScreenOn,
                onChange = { on -> settings.update { it.copy(keepScreenOn = on) } },
            )
            RowDivider()
            SettingRow(
                title = "Start page",
                subtitle = "Where the next launch opens",
            )
            ChoiceRow(
                options = START_PAGES,
                selected = app.startPage,
                onSelect = { page -> settings.update { it.copy(startPage = page) } },
            )
        }

        SettingGroup(
            title = "Downloads",
            footer = downloads.directory.absolutePath,
        ) {
            SettingRow(
                title = "Budget per file",
                subtitle = if (app.downloadLimitMb == 0) {
                    "No limit"
                } else {
                    "${app.downloadLimitMb} MB, then the download stops"
                },
            )
            ChoiceRow(
                options = BUDGETS,
                selected = app.downloadLimitMb,
                onSelect = { mb -> settings.update { it.copy(downloadLimitMb = mb) } },
            )
            RowDivider()
            SettingRow(
                title = "Remove finished downloads",
                subtitle = "Leaves anything still running alone",
                onClick = {
                    val finished = downloads.items.value.filter { it.status == DownloadStatus.DONE }
                    finished.forEach(downloads::delete)
                    say("Removed ${finished.size} file(s)")
                },
            )
        }

        SettingGroup(
            title = "About",
            footer = "wetubeZero $VERSION. The player is YouTube's own web player; " +
                "everything around it is ours.",
        ) {
            SettingRow(
                title = "Back up settings",
                subtitle = "Copies them to the clipboard as JSON",
                onClick = {
                    clipboard.setText(AnnotatedString(export(app)))
                    say("Settings copied")
                },
            )
            RowDivider()
            SettingRow(
                title = "Restore settings",
                subtitle = "Pastes back a backup from the clipboard",
                onClick = {
                    val json = clipboard.getText()?.text.orEmpty()
                    val restored = readBackup(json)
                    if (restored == null) {
                        say("Clipboard does not hold a backup")
                    } else {
                        settings.update { restored }
                        say("Settings restored")
                    }
                },
            )
            RowDivider()
            SettingRow(
                title = "Reset everything",
                subtitle = "Back to the defaults, downloads untouched",
                onClick = {
                    settings.update { AppSettings() }
                    say("Settings reset")
                },
            )
            if (transferred.isNotEmpty()) {
                Text(
                    text = transferred,
                    style = MaterialTheme.typography.labelSmall,
                    color = ZeroPalette.Dim,
                    modifier = Modifier.padding(start = 16.dp, top = 8.dp, bottom = 8.dp),
                )
            }
        }
    }
}

private val VERSION: String = BuildConfig.VERSION_NAME

/** The whole settings object as JSON — the same shape the page is fed. */
private fun export(app: AppSettings): String = JSONObject().apply {
    put("audioOnly", app.audioOnly)
    put("backgroundPlayback", app.backgroundPlayback)
    put("audioOnlyInBackground", app.audioOnlyInBackground)
    put("playbackSpeed", app.playbackSpeed.toDouble())
    put("videoQuality", app.videoQuality)
    put("captionsEnabled", app.captionsEnabled)
    put("captionLanguage", app.captionLanguage)
    put("captionTranslateTo", app.captionTranslateTo)
    put("sponsorBlockEnabled", app.sponsorBlockEnabled)
    put("sponsorCategories", app.sponsorCategories.sorted())
    put("showDislikes", app.showDislikes)
    put("adBlockEnabled", app.adBlockEnabled)
    put("adAutoSkip", app.adAutoSkip)
    put("hideShorts", app.hideShorts)
    put("showMature", app.showMature)
    put("premiumChrome", app.premiumChrome)
    put("holdToSpeed", app.holdToSpeed)
    put("keepScreenOn", app.keepScreenOn)
    put("startPage", app.startPage)
    put("downloadLimitMb", app.downloadLimitMb)
}.toString()

/**
 * A read of [export] that refuses anything it did not write.
 *
 * Every field falls back to the current default, so a backup taken by an older
 * version cannot restore a setting into a state that no longer exists.
 */
private fun readBackup(json: String): AppSettings? {
    if (json.isBlank()) return null
    val o = runCatching { JSONObject(json) }.getOrNull() ?: return null
    val known = o.has("sponsorBlockEnabled") && o.has("startPage")
    if (!known) return null
    val d = AppSettings()
    val categories = o.optJSONArray("sponsorCategories")
        ?.let { array -> (0 until array.length()).mapNotNull { array.optString(it) }.toSet() }
    return AppSettings(
        audioOnly = o.optBoolean("audioOnly", d.audioOnly),
        backgroundPlayback = o.optBoolean("backgroundPlayback", d.backgroundPlayback),
        audioOnlyInBackground = o.optBoolean("audioOnlyInBackground", d.audioOnlyInBackground),
        playbackSpeed = o.optDouble("playbackSpeed", d.playbackSpeed.toDouble()).toFloat(),
        videoQuality = o.optInt("videoQuality", d.videoQuality),
        captionsEnabled = o.optBoolean("captionsEnabled", d.captionsEnabled),
        captionLanguage = o.optString("captionLanguage", d.captionLanguage),
        captionTranslateTo = o.optString("captionTranslateTo", d.captionTranslateTo),
        sponsorBlockEnabled = o.optBoolean("sponsorBlockEnabled", d.sponsorBlockEnabled),
        sponsorCategories = categories ?: d.sponsorCategories,
        showDislikes = o.optBoolean("showDislikes", d.showDislikes),
        adBlockEnabled = o.optBoolean("adBlockEnabled", d.adBlockEnabled),
        adAutoSkip = o.optBoolean("adAutoSkip", d.adAutoSkip),
        hideShorts = o.optBoolean("hideShorts", d.hideShorts),
        showMature = o.optBoolean("showMature", d.showMature),
        premiumChrome = o.optBoolean("premiumChrome", d.premiumChrome),
        holdToSpeed = o.optBoolean("holdToSpeed", d.holdToSpeed),
        keepScreenOn = o.optBoolean("keepScreenOn", d.keepScreenOn),
        startPage = o.optString("startPage", d.startPage),
        downloadLimitMb = o.optInt("downloadLimitMb", d.downloadLimitMb),
    )
}
