package dev.wetube.zero.data

import android.content.Context
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow

/**
 * Every user-visible choice, mirrored from the wetube feature set.
 *
 * The page-side script reads most of these; the rest are host-side behaviour
 * (background playback, the chrome, downloads).
 */
data class AppSettings(
    // Playback
    val audioOnly: Boolean = false,
    val backgroundPlayback: Boolean = true,
    val audioOnlyInBackground: Boolean = true,
    val playbackSpeed: Float = 1f,
    /** 0 = Auto, otherwise a height such as 1080. */
    val videoQuality: Int = 0,
    val captionsEnabled: Boolean = false,
    val captionLanguage: String = "",
    val captionTranslateTo: String = "",
    // Content + privacy
    val sponsorBlockEnabled: Boolean = true,
    val sponsorCategories: Set<String> = setOf("sponsor", "selfpromo", "interaction"),
    val showDislikes: Boolean = true,
    val adBlockEnabled: Boolean = true,
    val adAutoSkip: Boolean = true,
    val hideShorts: Boolean = false,
    val showMature: Boolean = false,
    // Shell
    val premiumChrome: Boolean = true,
    val holdToSpeed: Boolean = true,
    val keepScreenOn: Boolean = true,
    val startPage: String = "home",
    val downloadLimitMb: Int = 0,
)

/**
 * SharedPreferences-backed store, exposed as a `StateFlow` so Compose screens
 * and the WebView both follow the same snapshot.
 */
class SettingsStore(context: Context) {

    private val prefs = context.getSharedPreferences("wetubezero", Context.MODE_PRIVATE)
    private val _state = MutableStateFlow(read())
    val state: StateFlow<AppSettings> = _state.asStateFlow()

    val current: AppSettings get() = _state.value

    fun update(block: (AppSettings) -> AppSettings) {
        val next = block(_state.value)
        write(next)
        _state.value = next
    }

    private fun read(): AppSettings = AppSettings(
        audioOnly = prefs.getBoolean("audio_only", false),
        backgroundPlayback = prefs.getBoolean("background_playback", true),
        audioOnlyInBackground = prefs.getBoolean("audio_only_in_background", true),
        playbackSpeed = prefs.getFloat("playback_speed", 1f),
        videoQuality = prefs.getInt("video_quality", 0),
        captionsEnabled = prefs.getBoolean("captions", false),
        captionLanguage = prefs.getString("caption_language", "").orEmpty(),
        captionTranslateTo = prefs.getString("caption_translate", "").orEmpty(),
        sponsorBlockEnabled = prefs.getBoolean("sponsorblock", true),
        sponsorCategories = prefs.getString("sponsor_categories", DEFAULT_CATEGORIES)
            ?.split(',')?.filter { it.isNotBlank() }?.toSet()
            ?: DEFAULT_CATEGORIES.split(',').toSet(),
        showDislikes = prefs.getBoolean("show_dislikes", true),
        adBlockEnabled = prefs.getBoolean("adblock", true),
        adAutoSkip = prefs.getBoolean("ad_auto_skip", true),
        hideShorts = prefs.getBoolean("hide_shorts", false),
        showMature = prefs.getBoolean("show_mature", false),
        premiumChrome = prefs.getBoolean("premium_chrome", true),
        holdToSpeed = prefs.getBoolean("hold_to_speed", true),
        keepScreenOn = prefs.getBoolean("keep_screen_on", true),
        startPage = prefs.getString("start_page", "home").orEmpty(),
        downloadLimitMb = prefs.getInt("download_limit_mb", 0),
    )

    private fun write(s: AppSettings) {
        prefs.edit()
            .putBoolean("audio_only", s.audioOnly)
            .putBoolean("background_playback", s.backgroundPlayback)
            .putBoolean("audio_only_in_background", s.audioOnlyInBackground)
            .putFloat("playback_speed", s.playbackSpeed)
            .putInt("video_quality", s.videoQuality)
            .putBoolean("captions", s.captionsEnabled)
            .putString("caption_language", s.captionLanguage)
            .putString("caption_translate", s.captionTranslateTo)
            .putBoolean("sponsorblock", s.sponsorBlockEnabled)
            .putString("sponsor_categories", s.sponsorCategories.joinToString(","))
            .putBoolean("show_dislikes", s.showDislikes)
            .putBoolean("adblock", s.adBlockEnabled)
            .putBoolean("ad_auto_skip", s.adAutoSkip)
            .putBoolean("hide_shorts", s.hideShorts)
            .putBoolean("show_mature", s.showMature)
            .putBoolean("premium_chrome", s.premiumChrome)
            .putBoolean("hold_to_speed", s.holdToSpeed)
            .putBoolean("keep_screen_on", s.keepScreenOn)
            .putString("start_page", s.startPage)
            .putInt("download_limit_mb", s.downloadLimitMb)
            .apply()
    }

    companion object {
        const val DEFAULT_CATEGORIES = "sponsor,selfpromo,interaction"

        /** The categories SponsorBlock's own clients offer, in display order. */
        val SPONSOR_CATEGORIES = listOf(
            "sponsor" to "Sponsor",
            "selfpromo" to "Self promotion",
            "interaction" to "Interaction reminder",
            "intro" to "Intro / intermission",
            "outro" to "Outro / endcards",
            "preview" to "Preview / recap",
            "music_offtopic" to "Non-music section",
            "filler" to "Filler / tangent",
        )
    }
}
