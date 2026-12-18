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
    /**
     * Whether the session is browsing as a stranger.
     *
     * Shell state rather than a preference, but it is kept here because it has
     * to outlive the process: the cookies it suppresses do. A restart that came
     * back signed in while the You tab still said "guest" would be a lie, and
     * guest mode would be worth nothing to anyone who noticed.
     */
    val guest: Boolean = false,
    /**
     * Google's account index (`authuser`) for the signed-in session.
     *
     * Not an identity or a credential — just which of Google's already-signed-in
     * accounts YouTube should use. Google's chooser returns with it in the URL,
     * and YouTube forgets it on the next navigation, so the chosen index is kept
     * here and put back on every YouTube load by the engine. 0 is the default
     * account slot, which Google addresses by leaving the parameter off.
     */
    val authUser: Int = 0,
    /**
     * Whether the first-run notice has been read.
     *
     * False on a fresh install, and once more after "Reset everything", so the
     * statement of what this app is — and is not — is read before anything else
     * is: a client for somebody else's service owes its user that much up front,
     * not buried in an About screen. It lives in prefs rather than in memory
     * because it is a fact about this installation, not about this process.
     */
    val disclaimerAccepted: Boolean = false,
)

/**
 * SharedPreferences-backed store, exposed as a `StateFlow` so Compose screens
 * and the engine both follow the same snapshot.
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
        guest = prefs.getBoolean("guest", false),
        authUser = prefs.getInt("auth_user", 0),
        disclaimerAccepted = prefs.getBoolean("disclaimer_accepted", false),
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
            .putBoolean("guest", s.guest)
            .putInt("auth_user", s.authUser)
            .putBoolean("disclaimer_accepted", s.disclaimerAccepted)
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
