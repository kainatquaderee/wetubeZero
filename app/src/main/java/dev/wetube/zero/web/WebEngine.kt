package dev.wetube.zero.web

import android.content.Context
import android.content.Intent
import android.net.Uri
import android.os.Handler
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.view.InputDevice
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import dev.wetube.zero.core.HOME_URL
import dev.wetube.zero.core.authUserOf
import dev.wetube.zero.core.isExternalUrl
import dev.wetube.zero.core.searchQueryOf
import dev.wetube.zero.core.withAuthUser
import org.mozilla.geckoview.AllowOrDeny
import org.mozilla.geckoview.ContentBlocking
import org.mozilla.geckoview.GeckoResult
import org.mozilla.geckoview.GeckoRuntime
import org.mozilla.geckoview.GeckoSession
import org.mozilla.geckoview.GeckoSessionSettings
import org.mozilla.geckoview.GeckoView
import org.mozilla.geckoview.WebRequestError
import dev.wetube.zero.core.watchUrl
import dev.wetube.zero.data.DownloadKind
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.SettingsStore
import dev.wetube.zero.net.ReturnYouTubeDislike
import dev.wetube.zero.net.SponsorBlock
import dev.wetube.zero.net.StreamResolver
import dev.wetube.zero.net.StreamSaver
import dev.wetube.zero.play.PlaybackService
import kotlinx.coroutines.CancellationException
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.SupervisorJob
import kotlinx.coroutines.flow.MutableSharedFlow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.SharedFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.launch
import okhttp3.OkHttpClient
import org.json.JSONObject
import java.io.File
import java.net.URL
import java.util.ArrayDeque

/** Which costume the single page is wearing. */
enum class PageMode { BROWSE, WATCH, MINI, AUDIO }

/**
 * Who owns the video, as the watch page's own channel bar describes them.
 *
 * The panel used to show no channel at all: the selectors it looked for
 * (`#owner #channel-name a`) are legacy desktop markup the mobile watch page no
 * longer ships. Everything here now comes from the one control the page still
 * renders — `yt-channel-bar-header-view-model`, whose `aria-label` reads
 * "<channel> <N> subscribers" — plus its avatar image.
 */
data class Owner(
    val name: String = "",
    val subscribers: String = "",
    val avatar: String = "",
    val subscribed: Boolean = false,
)

/** The watch page's own like / dislike state, mirrored into our transport. */
data class LikeState(
    val likes: Long = 0L,
    val liked: Boolean = false,
    val disliked: Boolean = false,
)

data class PlayerState(
    val videoId: String = "",
    val title: String = "",
    val channel: String = "",
    val kind: String = "",
    val owner: Owner? = null,
    val likes: LikeState = LikeState(),
    /** The watch page's byline, e.g. "251K views" and "12d ago". */
    val views: String = "",
    val age: String = "",
    val positionMs: Long = 0L,
    val durationMs: Long = 0L,
    val playing: Boolean = false,
    val buffering: Boolean = false,
    val adPlaying: Boolean = false,
    val speed: Float = 1f,
    val captionsOn: Boolean = false,
    val loadError: String? = null,
    /** The frame's own shape, from the page. 0 until metadata arrives. */
    val videoWidth: Int = 0,
    val videoHeight: Int = 0,
) {
    val hasVideo: Boolean get() = videoId.isNotEmpty()

    /**
     * Whether the picture stands up rather than lies down.
     *
     * Fullscreen asks the window to match this: a portrait video in a landscape
     * window is pillarboxed by our own doing, which is the bug this exists to
     * stop. Unknown dimensions are not portrait — a landscape window is the
     * safer guess while the metadata is still arriving.
     */
    val portraitVideo: Boolean get() = videoWidth > 0 && videoHeight > videoWidth
}

/**
 * The channel page's header, as the page's own `yt-page-header-renderer` holds
 * it.
 *
 * The host draws this instead of the page's header, so everything the native
 * screen needs travels here: who the channel is and what it says about itself.
 * Its tab row is left alone — see `wz-channel` in the page script; it is already
 * a working control, so it is recoloured rather than rebuilt.
 */
data class ChannelInfo(
    val name: String = "",
    val handle: String = "",
    val subscribers: String = "",
    val videos: String = "",
    val avatar: String = "",
    val subscribed: Boolean = false,
)

/**
 * The signed-in account, as the You page's own header holds it.
 *
 * The identity belongs to Google, so nothing here is stored: this is what
 * `/feed/you` was rendering at the moment it last spoke, and it is replaced the
 * next time it speaks. Switching accounts is a real navigation on Google's own
 * chooser — see the accounts overlay in the UI — and only the chosen `authuser`
 * index is remembered so later host loads stay on that account.
 */
data class AccountInfo(
    val name: String = "",
    val handle: String = "",
    val avatar: String = "",
)

/**
 * One account already signed in, as Google's own chooser row describes it.
 *
 * [x], [y] and [cssWidth] are the row's own centre in the page's CSS pixels —
 * everything the host needs to place a *real* touch on that row, which is the
 * only thing Google accepts as "switch to this account": the switch is its own
 * POST with its own token, not something the host can forge.
 */
data class AccountRow(
    val name: String = "",
    val email: String = "",
    val avatar: String = "",
    val x: Float = 0f,
    val y: Float = 0f,
    val cssWidth: Float = 0f,
)

/** The one short on screen, from the page's own reel overlay. */
data class ShortInfo(
    val videoId: String = "",
    val title: String = "",
    val channel: String = "",
    val avatar: String = "",
    val subscribed: Boolean = false,
)

/**
 * One row of the watch page's own recommendation rail, drawn natively below the
 * player because the page's copy of it is hidden in WATCH.
 */
data class Related(
    val videoId: String = "",
    val title: String = "",
    val channel: String = "",
    val meta: String = "",
    val length: String = "",
) {
    /**
     * Always resolvable: no scraping, no signed URL, no expiry. 720p because the
     * rail draws full-width cards; [Thumbs] falls back to hqdefault when an old
     * upload has no hq720 still.
     */
    val thumbUrl: String get() = "https://i.ytimg.com/vi/$videoId/hq720.jpg"
}

/**
 * One option in a search results filter group, straight from YouTube's own
 * `searchSubMenuRenderer`: the selected state and the results URL the page would
 * navigate to. The host picks one and sends its URL back as the `filter` command.
 */
data class FilterOption(
    val label: String = "",
    val selected: Boolean = false,
    val url: String = "",
)

/** One group of search filters (type, upload date, duration, ...). */
data class FilterGroup(
    val title: String = "",
    val options: List<FilterOption> = emptyList(),
)

/** The results page's filter sheet, for the native sheet in `BrowseChrome`. */
data class SearchFilters(
    val title: String = "",
    val groups: List<FilterGroup> = emptyList(),
)

/** Things the page tells us that the UI has to react to. */
sealed interface PageEvent {
    data object Ready : PageEvent
    /** [shorts] is true when the page is showing `/shorts/`: it owns that screen. */
    data class Video(
        val videoId: String,
        val title: String,
        val channel: String,
        val shorts: Boolean = false,
    ) : PageEvent
    data class Skipped(val category: String) : PageEvent
    /**
     * The document is now one of our other screens — a channel, the feed, a
     * search — so the watch screen must come down.
     *
     * The video id cannot say this: it is sticky, so a channel page reports the
     * last video's id and the native watch overlay used to stay on top of the
     * channel the user had opened.
     */
    data class Kind(val kind: String) : PageEvent
    /**
     * The document is Google's, not YouTube's — a sign-in page or the account
     * chooser, both loaded in this same session on purpose.
     *
     * The host needs the distinction to tell a chooser that bounced straight
     * back to YouTube (there was nothing left to choose) from a real return
     * after a sign-in.
     */
    data object Google : PageEvent
    /** The signed-in account, from the You page's own header. */
    data class Account(val info: AccountInfo) : PageEvent
    /** The accounts Google's own chooser lists, with the point to touch each. */
    data class Accounts(val rows: List<AccountRow>) : PageEvent
    /** The page's own comment sheet was dismissed — the host gets its watch screen back. */
    data object CommentsClosed : PageEvent
    /** The mini box was tapped — the host gives the video its screen back. */
    data object Expand : PageEvent
    data class Logged(val message: String) : PageEvent
}

/**
 * The engine: one real GeckoView rendering the real YouTube web app.
 *
 * This is the whole reason wetubeZero exists. YouTube's own JavaScript mints the
 * PO tokens that make `videoplayback` answer with real bytes; the native player
 * in `wetube` could not, which is what produced the SABR/403 wall. Everything
 * else in this app is a frame around this one view.
 *
 * The instance is created once, at process start, and never destroyed: Compose
 * re-parents and resizes it, and the playback service keeps it alive off-screen.
 * Rotation therefore cannot interrupt playback.
 */
class WebEngine(
    private val context: Context,
    private val settings: SettingsStore,
    private val sponsorBlock: SponsorBlock,
    private val dislike: ReturnYouTubeDislike,
    private val streams: StreamResolver,
    private val http: OkHttpClient,
    private val downloads: DownloadManager,
) {

    private val main = Handler(Looper.getMainLooper())
    private val scope = CoroutineScope(SupervisorJob() + Dispatchers.Main.immediate)

    private val _player = MutableStateFlow(PlayerState())
    val player: StateFlow<PlayerState> = _player.asStateFlow()

    private val _mode = MutableStateFlow(PageMode.BROWSE)
    val mode: StateFlow<PageMode> = _mode.asStateFlow()

    /**
     * The address the page is on, taken down as it changes.
     *
     * The host's chrome is a frame around pages it did not draw, so it cannot
     * ask the page what it is: the search screen has to know that it is a search
     * screen — to show the words the user typed rather than the tab's name — and
     * the address is the only thing that says so. See `searchQueryOf`.
     */
    private val _url = MutableStateFlow("")
    val url: StateFlow<String> = _url.asStateFlow()

    /**
     * Guest mode: the page is being loaded as a stranger.
     *
     * Held here rather than in the shell because the thing it describes — a
     * session not sending its cookies — outlives any Composition: a rotation
     * rebuilds the shell, and a shell that kept its own copy of this would say
     * "signed in" over a page that is not.
     */
    private val _guest = MutableStateFlow(settings.current.guest)
    val guest: StateFlow<Boolean> = _guest.asStateFlow()

    /** The host's fullscreen surface, as the page knows it. See [setFullscreen]. */
    @Volatile
    private var fullscreen = false

    private val _blocked = MutableStateFlow(0)
    val blocked: StateFlow<Int> = _blocked.asStateFlow()

    private val _skips = MutableStateFlow(0)
    val skips: StateFlow<Int> = _skips.asStateFlow()

    private val _related = MutableStateFlow<List<Related>>(emptyList())
    val related: StateFlow<List<Related>> = _related.asStateFlow()

    /**
     * The results page's filters, or null when the page is not a results page.
     *
     * YouTube's own filter controls live inside a hidden header and are native
     * `<select>` prompts GeckoView cannot open, so the page hands us the same
     * model and the host draws the choices natively.
     */
    private val _filters = MutableStateFlow<SearchFilters?>(null)
    val filters: StateFlow<SearchFilters?> = _filters.asStateFlow()

    /**
     * The dislike count the page's own badge shows.
     *
     * WATCH isolates the player and hides the page's like bar, so the number has
     * to travel back to the host to be drawn in our own transport.
     */
    private val _dislikes = MutableStateFlow(0L)
    val dislikes: StateFlow<Long> = _dislikes.asStateFlow()

    private val _channel = MutableStateFlow<ChannelInfo?>(null)
    val channelPage: StateFlow<ChannelInfo?> = _channel.asStateFlow()

    private val _short = MutableStateFlow<ShortInfo?>(null)
    val short: StateFlow<ShortInfo?> = _short.asStateFlow()

    private val _events = MutableSharedFlow<PageEvent>(extraBufferCapacity = 32)
    val events: SharedFlow<PageEvent> = _events

    /**
     * Where the session is, as its own navigation events report it.
     *
     * GeckoView has no `canGoBack()` getter; the answer arrives in
     * [NavigationDelegate.onCanGoBack] and would be stale if it were guessed
     * from the address. The shell drives the back button from this.
     */
    @Volatile
    private var backAvailable = false

    private var ready = false
    /** Content process death waiting for the next foreground or manual reload. */
    private var contentLost = false
    private var recoverAt = 0L
    private var autoRecoveries = 0
    private var lastVideoId = ""
    /** The last page kind the document reported, so only a change is an event. */
    private var lastKind = ""
    /** True while the top-level page is one of Google's accounts pages. */
    private var sawGoogleHost = false
    /**
     * The Short the last stall tap was spent on, and when it was spent.
     *
     * YouTube finishes a Shorts handover — the swipe slides the items and moves
     * the viewport onto the next one — only while the document has a *fresh*
     * gesture to its name. The gesture expires after a few seconds, so a swipe
     * made later on leaves the player parked at `x:-9999` with nothing on
     * screen: the first Short plays, the next one is black until it is touched.
     * The page reports each parked Short; this is what stops the answer being a
     * tap a second, since a tap landing after the first one worked would pause
     * the Short it just started.
     */
    private var stallShortId = ""
    private var stallTappedAt = 0L

    /**
     * The video whose picture died, and how far down the recovery ladder we are.
     *
     * See [healPlayback]. [healSince] is the last moment the picture was actually
     * moving, which is what makes the ladder's budget per episode rather than
     * per video, and [healPositionMs] is the last second it was moving at — the
     * player reports zero for the video it has given up on, so the position has
     * to be remembered before it goes.
     */
    private var healId = ""
    private var healTries = 0
    private var healAt = 0L
    private var healSince = 0L
    private var healMarkMs = 0L
    private var healPositionMs = 0L
    private var healing = false

    private var sponsorJob: Job? = null
    private val pending = ArrayDeque<Pair<String, String>>()

    /**
     * Commands whose answer the host is waiting on, by id.
     *
     * Only a rectangle is ever waited for (`target`, `player`), so the page's
     * reply is a string. A reply that never comes is dropped after
     * [REPLY_TIMEOUT_MS] and the caller runs its fallback, which is why this is
     * a map of continuations rather than a suspending call.
     */
    private val replies = HashMap<Int, (String) -> Unit>()
    private var nextRequestId = 1

    /**
     * The download that is running, if any.
     *
     * One at a time: a second row would be a second fetch of the same kind, and
     * the phone is a worse place for that than a desk is. A job rather than a
     * flag because the fetch is asynchronous and cancellable — stopping a row
     * has to stop the transfer, not just hide it.
     */
    private var downloadJob: Job? = null

    /**
     * Set while no Activity is showing the page.
     *
     * The page keeps the clock in that state — it is not paused, and it is only
     * a gesture away from starting playback, which is what [requestPlay] gives
     * it. So this selects the background answer, it does not forbid the page.
     */
    private var hostStopped = false

    /** A video we opened ourselves that has not started yet. See [openVideo]. */
    private var pendingPlayId: String? = null
    private var pendingPlayUntil = 0L

    /**
     * The track a background Next/Previous was pressed on.
     *
     * The page navigates itself, but with no window in front it cannot start
     * what it lands on, and a "playing" notification over silence is a lie. The
     * id is remembered so the new track is given a play the moment the page
     * reports it. See [startResumedTrack].
     */
    private var resumeTrack: String? = null
    private var resumeTrackUntil = 0L

    /** When the page is given its own chance to start the track it landed on. */
    private var resumeSettleAt = 0L

    /** The one Gecko session the app ever draws. Built with the view, never replaced. */
    private lateinit var session: GeckoSession

    val view: GeckoView = createView()

    init {
        // Every message the page sends arrives here, already on the main
        // thread (the bridge posts it there). One engine, one listener.
        Bridge.onMessage = { o -> main.post { handle(o) } }
        // The port opens after the runtime has loaded the extension, which is
        // after this object is built: everything sent before that is refused.
        // Nothing is lost — [dispatch] queues until `ready` — but the guest
        // rule and the first settings push must not wait for a page.
        Bridge.onPortOpen = { main.post { applyCookiePolicy(); pushSettings() } }
        // A restart while in guest must not quietly sign the user back in.
        applyCookiePolicy()
        // Re-push the page-visible settings whenever any of them change.
        scope.launch {
            settings.state.collect { pushSettings() }
        }
    }

    // ------------------------------------------------------------------ setup

    private fun createView(): GeckoView {
        val sessionSettings = GeckoSessionSettings.Builder()
            // A truthful Firefox Android UA (see [MOBILE_UA], which explains why
            // a Chrome UA is not an option here). A desktop UA would ask for
            // markup this shell cannot frame.
            .userAgentMode(GeckoSessionSettings.USER_AGENT_MODE_MOBILE)
            .userAgentOverride(MOBILE_UA)
            .build()
        session = GeckoSession(sessionSettings).apply {
            contentDelegate = PageContent()
            progressDelegate = PageProgress()
            navigationDelegate = PageNavigation()
            permissionDelegate = PagePermission()
            // Opened against the process's one runtime. Opening a session is not
            // the same as showing it; the view below attaches it.
            val runtime = Bridge.runtime
            if (runtime != null) {
                open(runtime)
            } else {
                // Nothing can load without it, and it is built in
                // Application.onCreate before this engine exists. This only
                // fires if the engine failed to start, and it is logged rather
                // than swallowed.
                Log.e(TAG, "GeckoRuntime missing: the page cannot load")
            }
        }
        return GeckoView(context).apply {
            layoutParams = ViewGroup.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT,
            )
            setBackgroundColor(BACKGROUND)
            // The only screen the user watches video on, and the one place the
            // app must not dim the picture.
            keepScreenOn = true
            // Without an explicit YES the framework leaves this view (and its
            // virtual web nodes) out of the AssistStructure, so autofill
            // services receive an empty tree even though GeckoView reports the
            // focused field.
            importantForAutofill = View.IMPORTANT_FOR_AUTOFILL_YES
            setSession(this@WebEngine.session)
        }
    }

    // -------------------------------------------------------------- host side

    fun load(url: String) {
        main.post { session.loadUri(accountUrl(url)) }
    }

    /**
     * The address a host load should actually use: YouTube gets the selected
     * account index back, Google's own pages are left untouched, and guest mode
     * carries no account at all.
     */
    private fun accountUrl(url: String): String =
        withAuthUser(url, if (_guest.value) 0 else settings.current.authUser)

    /**
     * Follows Google's chooser return and remembers which account it picked.
     *
     * A return with `authuser=N` names its row; a return without it came from
     * row 0 after Google's SetSID hop and means the default account. Only the
     * YouTube page after a Google page is read that way — an ordinary in-page
     * URL change without the parameter must not reset the remembered account.
     */
    private fun noteAuthUser(url: String?) {
        val raw = url.orEmpty()
        if (raw.isBlank()) return
        val host = runCatching { URL(raw).host }.getOrNull()?.lowercase()?.removePrefix("www.")
            ?: return
        if (host == "accounts.google.com") {
            sawGoogleHost = true
            return
        }
        if (host != "youtube.com" && host != "m.youtube.com") {
            // `accounts.youtube.com` is Google's SetSID hop in the middle of a
            // switch; any other site means the detour is over without a pick.
            if (host != "accounts.youtube.com") sawGoogleHost = false
            return
        }
        if (_guest.value) {
            sawGoogleHost = false
            return
        }
        val picked = authUserOf(raw)
        if (picked != null) {
            if (picked != settings.current.authUser) {
                settings.update { it.copy(authUser = picked) }
            }
        } else if (sawGoogleHost) {
            if (settings.current.authUser != 0) {
                settings.update { it.copy(authUser = 0) }
            }
        }
        sawGoogleHost = false
    }

    /**
     * Opens [id] and plays it.
     *
     * A video the user picked inside the page carries its own gesture, and
     * YouTube starts it. A video we open — a link from another app, a row of the
     * native rail — is a plain `loadUrl`, which carries nothing, so the page is
     * left sitting on a poster with the engine refusing the play. The request is
     * remembered here and served as soon as the page reports the video, through
     * the same touch-gated [requestPlay] every other press uses.
     *
     * The page is asked to make the hop rather than the host: it holds a link to
     * every row the rail shows, and clicking one is an in-page navigation, so the
     * document and its `<video>` survive and the video opens immediately instead
     * of after a full YouTube boot. The page navigates the document itself when
     * it has no such link — a cold start, a link from another app — which is the
     * behaviour this used to have unconditionally.
     */
    fun openVideo(id: String) {
        pendingPlayId = id
        pendingPlayUntil = SystemClock.elapsedRealtime() + AUTOPLAY_MS
        // Before the page is up there is nothing to hop through, and queueing
        // the command would make the caller's video wait for a home page it does
        // not want. The host loads it directly, which is the old behaviour.
        if (!ready) {
            load(watchUrl(id))
            return
        }
        cmdText("open", id)
    }

    /**
     * Reloads the current document from the engine itself.
     *
     * The page bridge cannot be trusted here: a blank page or a dead content
     * process is exactly when the user reaches for reload, and the script that
     * would have answered `cmd("reload")` lives in the document that is gone.
     * GeckoView can reload the session without it, and replaces a killed content
     * process on the next load. A session that never got an address goes home.
     */
    fun reload() {
        main.post {
            contentLost = false
            recoverAt = 0L
            autoRecoveries = 0
            reloadNative()
        }
    }

    /** The native reload path: the session itself, not the page script. */
    private fun reloadNative() {
        // Every queued command belongs to the document being replaced, so hold
        // them until the new one reports ready (as onPageStart does).
        ready = false
        val target = _url.value
        if (!session.isOpen) {
            Bridge.runtime?.let { session.open(it) }
            session.loadUri(
                accountUrl(target.takeIf { it.isNotBlank() && it != "about:blank" } ?: HOME_URL),
            )
            return
        }
        if (target.isBlank() || target == "about:blank") {
            session.loadUri(accountUrl(HOME_URL))
        } else {
            val wanted = accountUrl(target)
            if (wanted != target) session.loadUri(wanted) else session.reload()
        }
    }

    /**
     * One automatic recovery after the content process dies, rate-limited so a
     * crash loop cannot become a reload loop. A kill while backgrounded waits
     * for [onHostStarted], so memory reclaim is not immediately undone.
     */
    private fun recoverContentProcess() {
        contentLost = true
        if (hostStopped) return
        if (autoRecoveries >= MAX_AUTO_RECOVER) return
        val now = SystemClock.elapsedRealtime()
        if (now - recoverAt < RECOVER_COOLDOWN_MS) return
        recoverAt = now
        autoRecoveries++
        contentLost = false
        reloadNative()
    }

    fun goBack(): Boolean {
        cmd("back")
        return true
    }

    /**
     * Whether there is an earlier page the back button may return to.
     *
     * GeckoView tracks this for us: [PageNavigation.onCanGoBack] is the only
     * honest answer, and the view has no getter of its own.
     */
    fun canGoBack(): Boolean = backAvailable

    fun goHome() {
        setMode(PageMode.BROWSE)
        main.post { session.loadUri(accountUrl(HOME_URL)) }
    }

    /**
     * Incognito, as GeckoView can have it: a closed door, not a second room.
     *
     * There is a private profile to load a second session in, but this app draws
     * exactly one session and guest mode must not throw it away — the switch is a
     * cookie rule instead. `ACCEPT_NONE` stops every request carrying the
     * cookies the profile holds and stops new ones being taken in, so YouTube
     * answers as it does for a stranger and the visit leaves nothing behind. The
     * profile itself is untouched: `ACCEPT_ALL` sends exactly the cookies it
     * always held, so the account comes back the instant the door opens, and
     * nothing here can cost the user their session. That is the whole reason it
     * is a switch and not a wipe.
     *
     * No navigation: the shell decides where guest mode lands. The choice is
     * remembered, because the cookie rule it describes outlives this process: a
     * restart while in guest must not quietly sign the user back in.
     */
    fun setGuest(guest: Boolean) {
        if (_guest.value == guest) return
        _guest.value = guest
        settings.update { it.copy(guest = guest) }
        applyCookiePolicy()
    }

    /** The one place the guest switch becomes a cookie rule. */
    private fun applyCookiePolicy() {
        val behavior = if (_guest.value) {
            ContentBlocking.CookieBehavior.ACCEPT_NONE
        } else {
            ContentBlocking.CookieBehavior.ACCEPT_ALL
        }
        runCatching { Bridge.runtime?.settings?.contentBlocking?.setCookieBehavior(behavior) }
            .onFailure { Log.w(TAG, "guest cookie rule", it) }
    }

    fun setMode(mode: PageMode) {
        if (_mode.value == mode) return
        _mode.value = mode
        cmd("mode", quote(mode.name))
    }

    /**
     * Whether the host's fullscreen surface is showing.
     *
     * Fullscreen is not a page mode: it is the same WATCH page with the player
     * opened out from its inline 16:9 strip to the whole window. The page needs
     * to know which of the two it is drawing, and it cannot tell — the host's
     * surface is not visible to it — so it is told, and told again on every new
     * document (`onReady`), the same way the mode is.
     */
    fun setFullscreen(on: Boolean) {
        if (fullscreen == on) return
        fullscreen = on
        cmd("full", on.toString())
    }

    fun onHostStarted() {
        hostStopped = false
        if (contentLost) recoverContentProcess()
        // The session was never deactivated unless playback was deliberately
        // stopped, but focus is what makes the page accept input again.
        session.setActive(true)
        session.setFocused(true)
        cmd("bgAudio", "false")
    }

    /**
     * The one line that decides whether background audio works.
     *
     * YouTube pauses non-Premium playback when it thinks the tab is hidden, and
     * a Gecko session that is deactivated stops running the page altogether.
     * Neither is allowed while something is playing; the page's visibility is
     * spoofed by the extension, and the session stays active here.
     */
    fun onHostStopped() {
        hostStopped = true
        session.setFocused(false)
        val s = settings.current
        if (s.backgroundPlayback && _player.value.playing) {
            PlaybackService.start(context)
            session.setActive(true)
            // The picture is worth nothing in the background; the sound is.
            cmd("bgAudio", s.audioOnlyInBackground.toString())
        } else {
            session.setActive(false)
        }
    }

    fun onHostDestroyed() {
        if (!_player.value.playing) PlaybackService.stop(context)
    }

    // --------------------------------------------------- background playback

    /**
     * A play request from something that is not the window: the notification,
     * a headset button, the lock screen, a car.
     *
     * The page answers it either way. Off-screen the engine is alive with the
     * host stopped, so a touch dispatched through it still grants activation
     * and YouTube's own player starts the track — there is no second player to
     * fall back to, because it could not carry the stream.
     */
    fun requestPlay() {
        cmd("play")
    }

    fun requestPause() {
        // The user has said stop; a Next still on its way must not undo it.
        resumeTrack = null
        resumeSettleAt = 0L
        cmd("pause")
    }

    fun togglePlayback() {
        if (_player.value.playing) requestPause() else requestPlay()
    }

    fun requestSeek(seconds: Double) {
        cmd("seek", seconds.toString())
    }

    fun requestNext() = skipTo("next")

    fun requestPrevious() = skipTo("prev")

    /** Another track: the page navigates to it and takes playback with it. */
    private fun skipTo(name: String) {
        // Off-screen the page will land on the next track and may not start it;
        // the request is remembered for [startResumedTrack].
        if (hostStopped && settings.current.backgroundPlayback) {
            resumeTrack = _player.value.videoId.ifEmpty { null }
            resumeTrackUntil = SystemClock.elapsedRealtime() + RESUME_TRACK_MS
            resumeSettleAt = 0L
        }
        cmd(name)
    }

    private fun seconds(ms: Long) = (ms / 1000.0).toString()

    /** Mirrors the current player state into the playback notification. */
    private fun publishNow() {
        if (!PlaybackService.running) return
        val s = _player.value
        PlaybackService.publish(
            context = context,
            title = s.title,
            channel = s.channel,
            playing = s.playing,
            videoId = s.videoId,
            positionMs = s.positionMs,
            durationMs = s.durationMs,
            speed = s.speed,
        )
    }

    // -------------------------------------------------------------- commands

    fun cmd(name: String, argJson: String = "null") {
        // The engine will not let the page start playback on its own: the document
        // has to have felt a real touch first, and every control the user taps
        // is ours, not the page's. So a press on play arrives taped to that
        // touch — and it has to be taped *behind* it, because the activation a
        // touch grants lasts only a few seconds and `playVideo()` is a no-op
        // without it. That is the whole trick: the touch goes in, then the
        // command follows inside the activation window.
        //
        // It asks for `play`, never `playpause`, even from a toggle: the page
        // has just spent that touch on its own toggle, so its idea of paused
        // and ours have already parted ways, and only an absolute "play" means
        // what the user pressed.
        if (ready && !_player.value.playing && (name == "play" || name == "playpause")) {
            main.post { touchPlayer { dispatch("play", argJson) } }
            return
        }
        main.post { dispatch(name, argJson) }
    }

    /** [cmd] with a plain-text argument, quoted for the page. */
    fun cmdText(name: String, arg: String) = cmd(name, quote(arg))

    /** Sends one page command, or queues it until the page is ready. */
    private fun dispatch(name: String, argJson: String) {
        if (!ready) {
            Log.d(TAG, "[host->page queued] $name $argJson")
            if (pending.size < MAX_PENDING) pending.addLast(name to argJson)
            return
        }
        Log.d(TAG, "[host->page] $name $argJson")
        send(name, argJson)
    }

    /**
     * One command down the native channel.
     *
     * The argument travels as a raw JSON string (`argJson`) rather than as a
     * parsed value: everything the host sends is already serialised, and keeping
     * it a string means the page parses exactly what was written — an object or
     * `null`, decided by the caller.
     *
     * Returns false when the channel is not open yet, which is the
     * document-start window. Nothing is lost: [ready] gates the queue, and the
     * extension's own background holds anything sent before the page links.
     */
    private fun send(name: String, argJson: String): Boolean =
        Bridge.send(JSONObject().put("cmd", name).put("argJson", argJson))

    /**
     * The same command, but one the host needs an answer from.
     *
     * Only two exist: `target` and `player`, both of which name a rectangle the
     * host must touch. The page replies with `{type:'reply', id, result}` and
     * [handle] resolves it here. A page that never answers gets one retry's worth
     * of patience and then an empty result, so the caller's fallback always runs.
     */
    private fun request(name: String, argJson: String, onResult: (String) -> Unit) {
        val id = nextRequestId++
        replies[id] = onResult
        if (!Bridge.send(JSONObject().put("id", id).put("cmd", name).put("argJson", argJson))) {
            // No channel: answer at once rather than wait out the timeout.
            replies.remove(id)
            main.post { onResult("") }
            return
        }
        main.postDelayed({
            val waiting = replies.remove(id) ?: return@postDelayed
            Log.d(TAG, "no reply to $name")
            waiting("")
        }, REPLY_TIMEOUT_MS)
    }

    /**
     * A real touch, through the engine, onto the middle of the page's player,
     * then [after] once the page has felt it.
     *
     * `view.dispatchTouchEvent` is the same path a finger takes, which is what
     * makes the engine count it as a gesture — a synthetic click from JavaScript is
     * not. [after] runs whether or not the rect could be read, so a command can
     * never be silently dropped.
     *
     * Only the release counts: a cancelled touch grants no activation, so it has
     * to be a real tap. That tap is also spent by the page — YouTube's own
     * player toggles, and its pause landed a moment *after* our `playVideo()`
     * had started the picture, which read as "play does nothing". So [after]
     * runs once the page has finished with the tap, and asserts the state
     * instead of racing it.
     */
    private fun touchPlayer(after: () -> Unit) {
        // The guard is armed by the page in the same command that reads the
        // rect, so it is already true by the time the tap lands. It is what
        // keeps the tap from being read as "expand the mini player" when the
        // player happens to be the small box.
        request("player", "null") { raw ->
            if (!tapCss(raw.trim('"', ' '))) {
                after()
                return@request
            }
            // The page's own tap handler runs after its touch ends, so the
            // command waits it out rather than trading toggles with it.
            main.postDelayed(after, TAP_SETTLE_MS)
        }
    }

    /**
     * A real touch on the middle of the window, for a page with no rect to aim
     * at.
     *
     * A stalled Short is exactly that: YouTube's carousel parks its player off
     * the viewport while the handover is unfinished, so `getBoundingClientRect`
     * answers nothing a tap could land on. The touch only has to be real and
     * land on the page — the carousel does the rest, and the item that fills the
     * window is what is under this point.
     */
    private fun tapCentre() {
        val w = view.width.toFloat()
        val h = view.height.toFloat()
        if (w <= 0f || h <= 0f) return
        dispatchTap(w / 2f, h / 2f)
    }

    /**
     * The same real touch, at a point the page named directly.
     *
     * [tap] asks the page for a *named* control; the rows of Google's account
     * chooser have no name to ask for, only a rectangle, so the page reports the
     * centre of each and the touch is placed there. The scale is the CSS-to-view
     * ratio, exactly as in [tapCss].
     */
    fun tapAt(cssX: Float, cssY: Float, cssWidth: Float): Boolean {
        if (cssWidth <= 0f || cssX < 0f || cssY < 0f) return false
        if (view.width <= 0 || view.height <= 0) return false
        val scale = view.width / cssWidth
        val x = cssX * scale
        val y = cssY * scale
        if (x > view.width || y > view.height) return false
        dispatchTap(x, y)
        return true
    }

    private fun dispatchTap(x: Float, y: Float) {
        val down = SystemClock.uptimeMillis()
        for ((action, at) in listOf(
            MotionEvent.ACTION_DOWN to down,
            MotionEvent.ACTION_UP to down + 50L,
        )) {
            val event = MotionEvent.obtain(down, at, action, x, y, 0)
            view.dispatchTouchEvent(event)
            event.recycle()
        }
    }

    /**
     * A real touch, through the engine, onto one of the page's own controls.
     *
     * A JavaScript `.click()` carries no user gesture, so YouTube's handlers
     * refuse it: a trusted tap on the subscribe pill opens YouTube's own sheet,
     * while `.click()` does nothing at all. The page therefore answers with the
     * control's centre (`target`), and the touch is dispatched here along the
     * exact path a finger takes.
     *
     * `subscribe`, `channel`, `like`, `dislike`, `share`, `more`, and the
     * `shorts-*` variants of those, are the names the page knows.
     */
    fun tap(name: String) {
        tapQuery("target", quote(name))
    }

    private fun tapQuery(name: String, argJson: String) {
        main.post {
            request(name, argJson) { raw ->
                val rect = raw.trim('"', ' ')
                // The one thing that cannot be seen from here: whether the page
                // found the control at all. A page that answers with nothing has
                // no rectangle to aim at, and no touch is sent.
                val touched = tapCss(rect)
                Log.d(TAG, "tap $argJson -> '$rect' ${if (touched) "touched" else "missed"}")
            }
        }
    }

    /** "<x>,<y>,<cssWidth>" in CSS px → a real tap, scaled into view px. */
    private fun tapCss(rect: String): Boolean {
        val parts = rect.split(',')
        val x = parts.getOrNull(0)?.toFloatOrNull() ?: return false
        val y = parts.getOrNull(1)?.toFloatOrNull() ?: return false
        val cssWidth = parts.getOrNull(2)?.toFloatOrNull() ?: return false
        return tapAt(x, y, cssWidth)
    }

    private fun pushSettings() {
        // The ad blocker lives in the extension's background script now, so the
        // switch is a control message it intercepts instead of a page command.
        // `ctl` is the marker: `bg.js` never relays it onward.
        Bridge.send(
            JSONObject().put("ctl", "adblock").put("enabled", settings.current.adBlockEnabled),
        )
        cmd("settings", settingsJson())
    }

    /** Serialised by hand: this string is injected into a JavaScript expression. */
    fun settingsJson(): String {
        val s = settings.current
        return buildString {
            append('{')
            append("\"audioOnly\":").append(s.audioOnly).append(',')
            append("\"backgroundPlayback\":").append(s.backgroundPlayback).append(',')
            append("\"audioOnlyInBackground\":").append(s.audioOnlyInBackground).append(',')
            append("\"playbackSpeed\":").append(s.playbackSpeed).append(',')
            append("\"videoQuality\":").append(s.videoQuality).append(',')
            append("\"captionsEnabled\":").append(s.captionsEnabled).append(',')
            append("\"sponsorBlockEnabled\":").append(s.sponsorBlockEnabled).append(',')
            append("\"sponsorCategories\":[")
            append(s.sponsorCategories.sorted().joinToString(",") { quote(it) })
            append("],")
            append("\"showDislikes\":").append(s.showDislikes).append(',')
            append("\"adAutoSkip\":").append(s.adAutoSkip).append(',')
            append("\"hideShorts\":").append(s.hideShorts).append(',')
            append("\"showMature\":").append(s.showMature).append(',')
            append("\"premiumChrome\":").append(s.premiumChrome).append(',')
            append("\"authUser\":").append(if (_guest.value) 0 else s.authUser)
            append('}')
        }
    }

    // ------------------------------------------------------- page -> host bus

    private fun handle(o: JSONObject) {
        // Only the top frame is the app; the script says so on every message.
        // YouTube's hidden accounts.google.com frame renders a bare
        // "Error 401 (Bad Request)!!1" page, and a state message from it used to
        // replace the real title and reset the position once a second.
        //
        // The extension's own block counter is the exception: it is minted by
        // the background script, which has no frame to name, so a plain `top`
        // gate would drop every one of them and the pill would never move.
        val type = o.optString("type")
        if (type != "blocked" && o.optInt("top", 0) != 1) return
        when (type) {
            "ready" -> onReady()
            "state" -> {
                applyState(o)
                applyKind(o.optString("kind"))
            }
            "video" -> onVideo(
                o.optString("videoId"),
                o.optString("title"),
                o.optString("channel"),
                o.optBoolean("shorts"),
            )
            "related" -> applyRelated(o)
            "filters" -> _filters.value = parseFilters(o)
            "channel" -> _channel.value = parseChannel(o.optJSONObject("info"))
            "short" -> _short.value = parseShort(o.optJSONObject("info"))
            // The You page's header, and Google's own chooser rows. Both are
            // dropped when empty: an identity with nothing in it would blank the
            // account card out from under the user while the header renders.
            "account" -> parseAccount(o.optJSONObject("info"))?.let {
                _events.tryEmit(PageEvent.Account(it))
            }
            "accounts" -> parseAccountRows(o).takeIf { it.isNotEmpty() }?.let {
                _events.tryEmit(PageEvent.Accounts(it))
            }
            "google" -> _events.tryEmit(PageEvent.Google)
            // A Short whose carousel has not handed the player over. It is
            // reported while it lasts, so the answer is throttled inside.
            "shorts-stall" -> unstickShort(o.optString("videoId"))
            "comments-closed" -> _events.tryEmit(PageEvent.CommentsClosed)
            "expand" -> _events.tryEmit(PageEvent.Expand)
            "sponsor-skip" -> {
                _skips.value += 1
                _events.tryEmit(PageEvent.Skipped(o.optString("category")))
            }
            "log" -> {
                val message = o.optString("message")
                Log.d(TAG, message)
                _events.tryEmit(PageEvent.Logged(message))
            }
            // The extension's block counter, coalesced on its side into one
            // message every half second. See `countBlocked` in `bg.js`.
            "blocked" -> _blocked.value += o.optInt("n")
            // The answer to a `request`: the only messages the host waits on.
            "reply" -> {
                val id = o.optInt("id", -1)
                val waiting = replies.remove(id) ?: return
                waiting(o.optString("result"))
            }
            else -> Unit
        }
    }

    /**
     * Gives a parked Short the touch its handover is waiting for.
     *
     * At most one per Short per [SHORTS_STALL_COOLDOWN_MS]: the page goes on
     * reporting while the player is parked, and a second tap that lands after
     * the first one worked would be read as "pause the Short I just started".
     */
    private fun unstickShort(videoId: String) {
        val now = SystemClock.uptimeMillis()
        if (videoId != stallShortId) {
            stallShortId = videoId
            stallTappedAt = 0L
        }
        if (now - stallTappedAt < SHORTS_STALL_COOLDOWN_MS) return
        stallTappedAt = now
        tapCentre()
    }

    private fun onReady() {
        ready = true
        // A document that lived long enough to report ready ends the crash
        // streak; the next crash gets its own automatic recovery.
        autoRecoveries = 0
        // A fresh document has had no stall dealt with yet.
        stallShortId = ""
        stallTappedAt = 0L
        // A reload gets a fresh document with fresh classes, and `setMode` will
        // not re-send an unchanged mode — so the mode is pushed again here or
        // the page falls back to BROWSE behind a watch screen.
        cmd("mode", quote(_mode.value.name))
        cmd("full", fullscreen.toString())
        pushSettings()
        while (pending.isNotEmpty()) {
            val (name, arg) = pending.removeFirst()
            send(name, arg)
        }
        _events.tryEmit(PageEvent.Ready)
    }

    /** The page's recommendation rail, filtered to the video we are actually on. */
    private fun applyRelated(o: JSONObject) {
        if (o.optString("videoId") != lastVideoId) return
        val arr = o.optJSONArray("items") ?: return
        val out = ArrayList<Related>(arr.length())
        for (i in 0 until arr.length()) {
            val item = arr.optJSONObject(i) ?: continue
            val id = item.optString("id")
            if (id.isEmpty()) continue
            out.add(
                Related(
                    videoId = id,
                    title = item.optString("title"),
                    channel = item.optString("channel"),
                    meta = item.optString("meta"),
                    length = item.optString("length"),
                ),
            )
        }
        _related.value = out
    }

    private fun parseFilters(o: JSONObject): SearchFilters? {
        val arr = o.optJSONArray("groups") ?: return null
        val groups = ArrayList<FilterGroup>()
        for (i in 0 until arr.length()) {
            val g = arr.optJSONObject(i) ?: continue
            val rawOptions = g.optJSONArray("options") ?: continue
            val options = ArrayList<FilterOption>()
            for (j in 0 until rawOptions.length()) {
                val opt = rawOptions.optJSONObject(j) ?: continue
                val label = opt.optString("label")
                val url = opt.optString("url")
                if (label.isEmpty() || url.isEmpty()) continue
                options.add(
                    FilterOption(
                        label = label,
                        selected = opt.optBoolean("selected"),
                        url = url,
                    ),
                )
            }
            if (options.isNotEmpty()) {
                groups.add(FilterGroup(title = g.optString("title"), options = options))
            }
        }
        if (groups.isEmpty()) return null
        return SearchFilters(title = o.optString("title"), groups = groups)
    }

    private fun applyState(o: JSONObject) {
        val page = PlayerState(
            videoId = o.optString("videoId"),
            title = o.optString("title"),
            channel = o.optString("channel"),
            kind = o.optString("kind"),
            owner = parseOwner(o.optJSONObject("owner")),
            likes = parseLikes(o.optJSONObject("likes")),
            views = o.optString("views"),
            age = o.optString("age"),
            positionMs = (o.optDouble("time", 0.0) * 1000.0).toLong(),
            durationMs = (o.optDouble("duration", 0.0) * 1000.0).toLong(),
            playing = !o.optBoolean("paused", true),
            buffering = o.optBoolean("buffering", false),
            adPlaying = o.optBoolean("ad", false),
            speed = o.optDouble("speed", 1.0).toFloat(),
            captionsOn = o.optBoolean("captions", false),
            videoWidth = o.optInt("vw", 0),
            videoHeight = o.optInt("vh", 0),
        )
        _player.value = page

        if (_player.value.playing && settings.current.backgroundPlayback) {
            PlaybackService.start(context)
        }
        startResumedTrack(page)
        startPendingPlay(page)
        healPlayback(page, o.optBoolean("stalled", false))
        publishNow()
    }

    /**
     * Revives a picture YouTube has given up on.
     *
     * The page reports the shape it cannot fix (see `playbackStalled` in the
     * page half) — a watch page whose player is unstarted, or one showing
     * YouTube's own error card. Left alone it stays that way, and the reason is
     * not the stream: the engine will not let a document start playback until it has
     * felt a real user gesture, and the *replacement* document a retry builds
     * has felt nothing. YouTube's own "Refresh or try again later" is therefore
     * a button that cannot work, and the reloads this app used to answer a
     * failure with could not either. Only a real touch revives it, only the host
     * can make one, so the ladder is here.
     *
     * One rung per [HEAL_STEP_MS] for as long as the picture stays dead,
     * cheapest first:
     *
     *  1. the gesture and a play behind it — the same touch-gated play every
     *     press uses, which is the rung that fixes this;
     *  2. again, because activation is spent by the tap and a player still
     *     building its source can miss it;
     *  3. re-cue the video at the second it died on, which rebuilds a source
     *     that has gone dead, then tap;
     *  4. the same, for a player that needed the new source before it could take
     *     the gesture;
     *  5. a fresh document, with the play remembered so the new one is touched;
     *     and if that fails too, stop, and hand the screen back to YouTube's card
     *     — a message the user can read beats a black rectangle we keep hitting.
     *
     * Nothing happens while an autoplay we armed ourselves is still pending
     * ([pendingPlayId]): that request is already going to spend a touch on this
     * video, and a second one in the same second would toggle the play it just
     * started. A picture that has moved for [HEAL_HEALTHY_MS] has healed itself,
     * so the budget starts again at rung one — and anything that means playback
     * is fine clears the whole thing: a video the user is holding on pause, a
     * different video.
     */
    private fun healPlayback(page: PlayerState, stalled: Boolean) {
        val now = SystemClock.elapsedRealtime()
        val id = page.videoId
        if (page.playing && !stalled) {
            // Alive. Where it is matters: a player that has given up reports
            // zero, so a recovery after this one has to resume from here.
            healId = id
            if (healSince == 0L) {
                healSince = now
                healMarkMs = page.positionMs
            }
            // Only real movement refills the ladder: a dead player can report
            // "not paused, not stalled" for a few ticks with its clock frozen,
            // and treating that as health would restart the rungs forever.
            if (now - healSince >= HEAL_HEALTHY_MS && page.positionMs > healMarkMs + 300L) {
                healTries = 0
            }
            healPositionMs = page.positionMs
            clearHeal()
            return
        }
        if (!stalled || id.isEmpty()) {
            if (healing) Log.d(TAG, "playback no longer stalled on $id at ${page.positionMs / 1000}s")
            healSince = 0L
            clearHeal()
            return
        }
        if (id != healId) {
            healId = id
            healTries = 0
            healPositionMs = 0L
            healAt = now + HEAL_QUIET_MS
        }
        healSince = 0L
        if (healTries >= HEAL_MAX_TRIES) {
            // Out of rungs. YouTube's own card goes back up, and stays up: there
            // is nothing left here that would not be the same failure again.
            Log.w(TAG, "playback heal exhausted on $id at ${page.positionMs / 1000}s")
            setHealing(false)
            return
        }
        if (pendingPlayId == id || now < healAt) return
        healTries++
        healAt = now + HEAL_STEP_MS
        setHealing(true)
        when (healTries) {
            1, 2 -> {
                Log.w(TAG, "playback stalled on $id — asking for the gesture ($healTries)")
                touchPlay()
            }
            3, 4 -> {
                Log.w(TAG, "playback stalled on $id — re-cueing at ${healPositionMs / 1000}s")
                cmd("recue", seconds(healPositionMs))
                touchPlay()
            }
            else -> {
                Log.w(TAG, "playback stalled on $id — new document at ${healPositionMs / 1000}s")
                openFresh(id)
            }
        }
    }

    /**
     * A new document for a video that is already broken.
     *
     * The last rung of [healPlayback], and the only one that reaches a page
     * whose player object is the dead part. The URL carries the second it died
     * on so the picture comes back where it was, and the play is remembered so
     * [startPendingPlay] spends a real touch the moment the new document reports
     * the video — the path a link from another app already takes.
     */
    private fun openFresh(id: String) {
        val at = healPositionMs / 1000L
        pendingPlayId = id
        pendingPlayUntil = SystemClock.elapsedRealtime() + AUTOPLAY_MS
        load(if (at > 0L) watchUrl(id) + "&t=" + at + "s" else watchUrl(id))
    }

    /**
     * A real touch followed by an unconditional `play`.
     *
     * [cmd] decides whether to touch by asking whether the page thinks it is
     * playing. A dead player that was told to play is not paused even though no
     * frame can come out, so that test says yes and sends `play` with no gesture
     * behind it — the one thing the engine will not accept while healing.
     */
    private fun touchPlay() {
        if (!ready) {
            cmd("play")
            return
        }
        main.post { touchPlayer { dispatch("play", "null") } }
    }

    /** Back to nothing happening, without forgetting the episode's budget. */
    private fun clearHeal() {
        healAt = 0L
        setHealing(false)
    }

    /**
     * Whether our own recovery is holding the screen, so YouTube's error card is
     * out of the way while it works. Sent only when it changes.
     */
    private fun setHealing(on: Boolean) {
        if (healing == on) return
        healing = on
        Log.d(TAG, "healing=$on")
        cmd("healing", on.toString())
    }

    /**
     * The document changed shape, so the host is told once.
     *
     * Only a change is news: the state tick repeats the kind every second, and a
     * host that navigated on each one would fight itself.
     */
    private fun applyKind(kind: String) {
        if (kind.isEmpty() || kind == lastKind) return
        lastKind = kind
        // The two page-scoped panels belong to the page that reported them;
        // nothing else may keep drawing them.
        if (kind != "shorts") {
            _short.value = null
            stallShortId = ""
            stallTappedAt = 0L
        }
        if (kind != "channel") _channel.value = null
        _events.tryEmit(PageEvent.Kind(kind))
    }

    private fun parseOwner(o: JSONObject?): Owner? {
        if (o == null) return null
        val name = o.optString("name")
        if (name.isEmpty() && o.optString("avatar").isEmpty()) return null
        return Owner(
            name = name,
            subscribers = o.optString("subscribers"),
            avatar = o.optString("avatar"),
            subscribed = o.optBoolean("subscribed"),
        )
    }

    private fun parseLikes(o: JSONObject?): LikeState {
        if (o == null) return LikeState()
        return LikeState(
            likes = o.optLong("likes"),
            liked = o.optBoolean("liked"),
            disliked = o.optBoolean("disliked"),
        )
    }

    private fun parseChannel(o: JSONObject?): ChannelInfo? {
        if (o == null) return null
        return ChannelInfo(
            name = o.optString("name"),
            handle = o.optString("handle"),
            subscribers = o.optString("subscribers"),
            videos = o.optString("videos"),
            avatar = o.optString("avatar"),
            subscribed = o.optBoolean("subscribed"),
        )
    }

    private fun parseShort(o: JSONObject?): ShortInfo? {
        if (o == null) return null
        return ShortInfo(
            videoId = o.optString("videoId"),
            title = o.optString("title"),
            channel = o.optString("channel"),
            avatar = o.optString("avatar"),
            subscribed = o.optBoolean("subscribed"),
        )
    }

    /** Null when the page has an identity with nothing in it — see [PageEvent.Account]. */
    private fun parseAccount(o: JSONObject?): AccountInfo? {
        if (o == null) return null
        val info = AccountInfo(
            name = o.optString("name"),
            handle = o.optString("handle"),
            avatar = o.optString("avatar"),
        )
        if (info.name.isEmpty() && info.handle.isEmpty() && info.avatar.isEmpty()) return null
        return info
    }

    private fun parseAccountRows(o: JSONObject): List<AccountRow> {
        val rows = o.optJSONArray("rows") ?: return emptyList()
        return (0 until rows.length()).mapNotNull { i ->
            val row = rows.optJSONObject(i) ?: return@mapNotNull null
            val email = row.optString("email")
            if (email.isEmpty()) return@mapNotNull null
            AccountRow(
                name = row.optString("name").ifEmpty { email },
                email = email,
                avatar = row.optString("avatar"),
                x = row.optDouble("x", -1.0).toFloat(),
                y = row.optDouble("y", -1.0).toFloat(),
                cssWidth = row.optDouble("cssWidth", 0.0).toFloat(),
            )
        }
    }

    /**
     * Answers a background Next/Previous once the page has landed on the new
     * track.
     *
     * The page navigates by itself, and a track it does manage to start is left
     * alone — this only steps in when the new one arrives silent, which is what
     * happens with no window in front to carry the tap's gesture. A pre-roll is
     * waited out rather than mistaken for the track: it plays whether or not
     * anyone is there, and the silence comes after it.
     */
    private fun startResumedTrack(page: PlayerState) {
        val from = resumeTrack ?: return
        if (page.videoId.isEmpty() || page.videoId == from) {
            if (SystemClock.elapsedRealtime() > resumeTrackUntil) resumeTrack = null
            return
        }
        if (page.adPlaying) return
        val now = SystemClock.elapsedRealtime()
        if (now > resumeTrackUntil) {
            resumeTrack = null
            return
        }
        // The page often starts the track it landed on by itself. It is given a
        // moment to do so before the touch goes in, or the two would trade
        // toggles — the tap is spent on the page's own control first.
        if (resumeSettleAt == 0L) {
            resumeSettleAt = now + RESUME_SETTLE_MS
            return
        }
        if (now < resumeSettleAt) return
        resumeSettleAt = 0L
        // Cleared either way: a track the page started needs no help.
        resumeTrack = null
        if (page.playing) return
        requestPlay()
    }

    /** Starts a video [openVideo] asked for, the first time the page has it ready. */
    private fun startPendingPlay(page: PlayerState) {
        val id = pendingPlayId ?: return
        if (page.videoId != id) return
        if (page.playing) {
            pendingPlayId = null
            return
        }
        if (page.adPlaying) return
        if (SystemClock.elapsedRealtime() > pendingPlayUntil) {
            pendingPlayId = null
            return
        }
        requestPlay()
    }

    private fun onVideo(videoId: String, title: String, channel: String, shorts: Boolean = false) {
        if (videoId.isEmpty()) return
        _events.tryEmit(PageEvent.Video(videoId, title, channel, shorts))
        if (videoId == lastVideoId) return
        lastVideoId = videoId
        // The rail on screen belongs to the previous video until the page says
        // otherwise; keeping it would show the wrong list under a new title.
        _related.value = emptyList()

        val s = settings.current
        sponsorJob?.cancel()
        _dislikes.value = 0L
        // A short owns its screen: no rail, no segment list, no dislike chip.
        // None of those native panels exist there, so none of the work is worth
        // doing — and the request budget is better left unspent.
        if (shorts) return
        if (!s.sponsorBlockEnabled) {
            cmd("sponsor", "[]")
        } else {
            sponsorJob = scope.launch {
                val segments = sponsorBlock.segments(videoId, s.sponsorCategories)
                cmd("sponsor", sponsorBlock.segmentsJson(segments))
            }
        }
        if (s.showDislikes) {
            scope.launch {
                val votes = dislike.votes(videoId) ?: return@launch
                _dislikes.value = votes.dislikes
                cmd("dislikes", "{\"videoId\":${quote(videoId)},\"dislikes\":${votes.dislikes}}")
            }
        }
    }

    // --------------------------------------------------------------- downloads

    /**
     * Saves [videoId] by fetching the files YouTube minted for it.
     *
     * Not a recording, and no longer in real time: the addresses
     * [StreamResolver] mints are real media files, so a download is a copy that
     * takes as long as the bytes take. It does not need the picture to be
     * running either, and navigating away from the page does not stop it —
     * nothing about it belongs to the document.
     */
    fun startDownload(videoId: String, title: String, kind: DownloadKind) {
        val id = videoId.ifBlank { return }
        if (downloadJob != null) {
            downloads.reject(id, title, kind, "Another download is already running")
            return
        }
        if (!downloads.begin(id, title, kind)) return
        val job = scope.launch { runDownload(id, kind) }
        downloadJob = job
        // The row has to be free again the moment the work ends, however it
        // ended, or a failure would block every download after it.
        job.invokeOnCompletion { main.post { if (downloadJob === job) downloadJob = null } }
    }

    /** The user stopped the row: the half-fetched files go with it. */
    fun finishDownload() = cancelDownload()

    /** Ends the running download and throws away what it had written. */
    fun cancelDownload() {
        val job = downloadJob ?: return
        downloadJob = null
        job.cancel()
        downloads.cancelCurrent()
    }

    /**
     * Fetches what [plan] asks for and hands the result to the manager.
     *
     * Every file it makes is a part file beside the target and is deleted on the
     * way out, whichever way it goes: a cancelled or failed download leaves
     * nothing behind, and a finished one leaves only the file that was moved
     * into place.
     */
    private suspend fun runDownload(videoId: String, kind: DownloadKind) {
        val parts = mutableListOf<File>()
        try {
            val plan = plan(videoId, kind)
            if (plan == null) {
                downloads.fail("YouTube offered nothing to download")
                return
            }
            val stem = ".$videoId.${System.currentTimeMillis()}"
            var landed = 0L
            val budget = downloads.limitBytes
            val files = plan.parts.mapIndexed { index, part ->
                val file = File(downloads.directory, "$stem.$index.part").also { parts += it }
                val base = landed
                // The setting's budget is spent across the whole download, so
                // each file is only allowed what is left of it. A pair that
                // spends it all on the picture leaves 1 byte for the sound,
                // which is a refusal rather than a second full file.
                val left = if (budget > 0L) (budget - base).coerceAtLeast(1L) else 0L
                StreamSaver.fetch(http, part.track, file, limitBytes = left, renew = part.renew) { bytes, total ->
                    downloads.progress(base + bytes, if (total > 0L) base + total else 0L)
                }
                landed = base + file.length()
                file
            }
            val result = if (plan.join) {
                val out = File(downloads.directory, "$stem.out.mp4").also { parts += it }
                StreamSaver.join(files[0], files[1], out)
                out
            } else {
                files[0]
            }
            downloads.complete(result)
        } catch (c: CancellationException) {
            downloads.cancelCurrent()
            throw c
        } catch (t: Throwable) {
            Log.w(TAG, "download of $videoId failed", t)
            downloads.fail(message(t))
        } finally {
            parts.forEach { runCatching { it.delete() } }
        }
    }

    /**
     * What to tell the user about a download that ended badly.
     *
     * The one failure worth naming is YouTube withholding the rest of a file:
     * it happens per video, it is not the user's fault and retrying will not
     * change it, so the row says what happened and how far it got instead of
     * repeating a status code.
     */
    private fun message(t: Throwable): String = when (t) {
        is StreamSaver.Truncated -> if (t.total > 0L) {
            "YouTube stopped serving this video at ${t.have * 100 / t.total}%"
        } else {
            "YouTube stopped serving this video partway through"
        }
        else -> t.message ?: "The download failed"
    }

    /**
     * One file to fetch, and how to ask for another address for it.
     *
     * [renew] exists because a minted address is only worth so many bytes —
     * measured on the test device, one served a whole 84 MB file and another
     * stopped answering after 8 MB however small the range it was asked for.
     * Asking again is a single player call and costs a few kilobytes, so a file
     * spread over a handful of addresses is the normal case, not a failure.
     */
    private class Part(
        val track: StreamResolver.Track,
        val renew: suspend () -> StreamResolver.Track?,
    )

    /** One download's work: the files to fetch, and whether they need joining. */
    private class Plan(val parts: List<Part>, val join: Boolean)

    /**
     * What to fetch for [videoId], or null when YouTube named nothing.
     *
     * Above 360p YouTube ships the picture and the sound as two files, so the
     * answer is normally a pair that [StreamSaver.join] puts back together. The
     * pair is only taken when the sound is already AAC in MP4, because that
     * join is a sample copy and nothing else; when either half is missing or in
     * a container the muxer would have to convert, the single muxed file
     * YouTube still offers is fetched instead — lower quality, nothing to go
     * wrong.
     */
    private suspend fun plan(videoId: String, kind: DownloadKind): Plan? {
        if (kind == DownloadKind.AUDIO) {
            val sound = streams.sound(videoId) ?: return null
            return Plan(listOf(Part(sound) { streams.sound(videoId) }), join = false)
        }
        val picture = streams.picture(videoId)
        val sound = streams.sound(videoId)
        if (picture != null && sound != null && sound.mime.startsWith("audio/mp4")) {
            return Plan(
                listOf(
                    Part(picture) { streams.picture(videoId) },
                    Part(sound) { streams.sound(videoId) },
                ),
                join = true,
            )
        }
        val muxed = streams.muxed(videoId) ?: return null
        return Plan(listOf(Part(muxed) { streams.muxed(videoId) }), join = false)
    }

    // -------------------------------------------------------------- delegates

    /**
     * The engine's own lifecycle, surfaced.
     *
     * A Gecko content process can die on its own — the OS kills it, or it
     * crashes — and the view is left showing nothing. There is no recovery a
     * delegate can perform, so this records it, which is the difference between a
     * black screen and a diagnosable one.
     */
    private inner class PageContent : GeckoSession.ContentDelegate {
        override fun onCrash(session: GeckoSession) {
            Log.e(TAG, "content process crashed")
            main.post { recoverContentProcess() }
        }

        override fun onKill(session: GeckoSession) {
            Log.e(TAG, "content process was killed")
            main.post { recoverContentProcess() }
        }
    }

    /**
     * Where the page is, and where it may go.
     *
     * [onLocationChange] is the only navigation news that also covers
     * `history.pushState`, which YouTube's phone app uses for every in-page
     * search — a shell that learned the address from page loads alone would keep
     * saying "Home" after a search.
     */
    private inner class PageNavigation : GeckoSession.NavigationDelegate {

        override fun onLocationChange(
            session: GeckoSession,
            url: String?,
            perms: MutableList<GeckoSession.PermissionDelegate.ContentPermission>,
            hasUserGesture: Boolean,
        ) {
            _url.value = url.orEmpty()
            if (searchQueryOf(url) == null) _filters.value = null
            noteAuthUser(url)
        }

        override fun onCanGoBack(session: GeckoSession, canGoBack: Boolean) {
            backAvailable = canGoBack
        }

        /**
         * A link out of YouTube leaves the app rather than the page.
         *
         * The page's own navigations are allowed; anything [isExternalUrl]
         * recognises is handed to the system and the load is refused, so the
         * session keeps playing what it was playing.
         */
        override fun onLoadRequest(
            session: GeckoSession,
            request: GeckoSession.NavigationDelegate.LoadRequest,
        ): GeckoResult<AllowOrDeny> {
            val url = request.uri
            if (isExternalUrl(url)) {
                openExternally(url)
                return GeckoResult.fromValue(AllowOrDeny.DENY)
            }
            // A full navigation the page starts itself has to carry the chosen
            // account too, or YouTube answers it as account 0. Google's own
            // return is left exactly as Google wrote it: that address is what
            // noteAuthUser reads to learn which row was picked.
            if (!sawGoogleHost) {
                val wanted = accountUrl(url)
                if (wanted != url) {
                    main.post { session.loadUri(wanted) }
                    return GeckoResult.fromValue(AllowOrDeny.DENY)
                }
            }
            return GeckoResult.fromValue(AllowOrDeny.ALLOW)
        }

        override fun onLoadError(
            session: GeckoSession,
            uri: String?,
            error: WebRequestError,
        ): GeckoResult<String>? {
            _player.value = _player.value.copy(
                loadError = error.message?.takeIf { it.isNotBlank() } ?: "Page failed to load",
            )
            return null
        }
    }

    /**
     * A fresh document, which is the moment the old one's state is void.
     *
     * [ready] is the flag every queued command waits on, so it has to fall here
     * rather than when the new page answers: a command sent mid-load would land
     * in a document that is about to be replaced.
     */
    private inner class PageProgress : GeckoSession.ProgressDelegate {
        override fun onPageStart(session: GeckoSession, url: String) {
            ready = false
            _url.value = url
            noteAuthUser(url)
        }
    }

    /**
     * Autoplay, without a tap.
     *
     * The user never taps a `<video>`; they tap our own play button. Gecko asks
     * this of the session and the page gets the answer it needs to start a
     * source Spotify-style. Everything else keeps its own default.
     */
    private inner class PagePermission : GeckoSession.PermissionDelegate {
        override fun onContentPermissionRequest(
            session: GeckoSession,
            perm: GeckoSession.PermissionDelegate.ContentPermission,
        ): GeckoResult<Int> {
            val allow = perm.permission == GeckoSession.PermissionDelegate.PERMISSION_AUTOPLAY_AUDIBLE ||
                perm.permission == GeckoSession.PermissionDelegate.PERMISSION_AUTOPLAY_INAUDIBLE
            return GeckoResult.fromValue(
                if (allow) GeckoSession.PermissionDelegate.ContentPermission.VALUE_ALLOW else perm.value,
            )
        }
    }

    private fun openExternally(url: String) {
        runCatching {
            var target = url
            if (url.startsWith("intent:")) {
                target = Uri.parse(url).getQueryParameter("browser_fallback_url") ?: return
            }
            val intent = Intent(Intent.ACTION_VIEW, Uri.parse(target))
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            context.startActivity(intent)
        }.onFailure { Log.w(TAG, "no handler for $url") }
    }

    // ------------------------------------------------------------------ utils

    private fun quote(s: String): String {
        val sb = StringBuilder(s.length + 2).append('"')
        for (c in s) {
            when (c) {
                '"' -> sb.append("\\\"")
                '\\' -> sb.append("\\\\")
                '\n' -> sb.append("\\n")
                '\r' -> sb.append("\\r")
                '\t' -> sb.append("\\t")
                else -> if (c < ' ') sb.append(String.format("\\u%04x", c.code)) else sb.append(c)
            }
        }
        return sb.append('"').toString()
    }

    companion object {
        private const val TAG = "wetubeZero"
        private const val MAX_PENDING = 32
        private const val BACKGROUND = 0xFF0B0B0F.toInt()

        /**
         * How long a `request` waits for the page's answer.
         *
         * The page replies in the same tick it receives the command; this only
         * covers a document that is being replaced. When it expires the caller's
         * fallback runs, so a lost reply costs a fallback, never a hang.
         */
        private const val REPLY_TIMEOUT_MS = 2_000L

        /** Between automatic content-process recoveries; manual reload ignores it. */
        private const val RECOVER_COOLDOWN_MS = 8_000L

        /** Consecutive automatic recoveries before a crash loop waits for the user. */
        private const val MAX_AUTO_RECOVER = 2

        /**
         * How long the page gets to finish with the touch that granted the
         * command its activation, before the command is sent. Its tap handler
         * runs on release and would otherwise toggle back what we just asked
         * for.
         */
        private const val TAP_SETTLE_MS = 320L

        /**
         * How long a host-made activation tap keeps [PageEvent.Expand] from
         * firing. Long enough to outlive the tap and the [TAP_SETTLE_MS] wait
         * that follows it; short enough that the user's next real tap on the
         * mini box still expands it.
         */
        private const val TAP_GUARD_MS = 1_500L

        /**
         * How long one parked Short is left alone after its unstick tap.
         *
         * The page reports a stall on its once-a-second tick and keeps
         * reporting until the touch has taken effect, and the tap itself is
         * what starts the Short — a second one would pause it.
         */
        private const val SHORTS_STALL_COOLDOWN_MS = 3_000L

        /**
         * How long a recovered picture must have been moving before the ladder's
         * budget is treated as spent again.
         *
         * A recovery is per episode, not per video: a stream that comes back for
         * a moment and dies again is still the same failure, and running the
         * ladder six more times for it would be a loop with extra steps. A
         * picture that has been alive this long has plainly been fixed.
         */
        private const val HEAL_HEALTHY_MS = 5_000L

        /** How long a dead picture is left alone before the first rung. */
        private const val HEAL_QUIET_MS = 2_500L

        /** Between rungs. One page report, so the picture has time to answer. */
        private const val HEAL_STEP_MS = 2_000L

        /**
         * Rungs in total. Past these the failure is not one a touch can fix, and
         * YouTube's own message is more use to the user than a black rectangle
         * being hit again.
         */
        private const val HEAL_MAX_TRIES = 5

        /**
         * How long a video we opened ourselves is given to appear and start. The
         * page reports once a second, so this is a count of tries as much as a
         * duration — a slow load must not lose its play, and a broken one must
         * not be asked forever.
         */
        private const val AUTOPLAY_MS = 20_000L

        /**
         * How long a background Next/Previous waits for the track it asked for.
         *
         * Longer than [AUTOPLAY_MS] because a pre-roll comes first and is not
         * ours to shorten; the page is then given the same patience to start the
         * track itself before one is requested for it.
         */
        private const val RESUME_TRACK_MS = 60_000L

        /**
         * How long the page is left alone to start the track a background Next
         * landed on, before the touch goes in for it.
         */
        private const val RESUME_SETTLE_MS = 1_500L

        /**
         * The engine's own truthful Firefox Android UA.
         *
         * A spoofed Chrome-on-Android UA was tried and rejected: YouTube's
         * server accepted it but handed back a SABR/UMP playback session that
         * died around 60 seconds in with `ump.spsrejectfailure`, resetting the
         * video to zero and showing its "Something went wrong" card. A Chrome UA
         * without Chrome's client hints also fares badly on Google's own account
         * hosts. Matching GeckoView's actual engine keeps the stream YouTube
         * expects and lets account sign-in work.
         */
        private const val MOBILE_UA =
            "Mozilla/5.0 (Android 14; Mobile; rv:140.0) Gecko/140.0 Firefox/140.0"
    }
}
