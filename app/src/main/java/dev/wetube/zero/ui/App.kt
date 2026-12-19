package dev.wetube.zero.ui

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.ActivityInfo
import android.content.res.Configuration
import android.speech.RecognizerIntent
import androidx.activity.compose.BackHandler
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.RowScope
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.WindowInsets
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.layout.systemBars
import androidx.compose.foundation.layout.width
import androidx.compose.foundation.layout.windowInsetsPadding
import androidx.compose.foundation.shape.CircleShape
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.text.KeyboardActions
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.automirrored.filled.ArrowBack
import androidx.compose.material.icons.filled.Add
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Download
import androidx.compose.material.icons.filled.GraphicEq
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.Mic
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.OpenInFull
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Refresh
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.SkipPrevious
import androidx.compose.material.icons.filled.Subscriptions
import androidx.compose.material.icons.filled.SwitchAccount
import androidx.compose.material.icons.filled.Tune
import androidx.compose.material.icons.filled.VideoLibrary
import androidx.compose.material.icons.filled.VisibilityOff
import androidx.compose.material3.BottomSheetDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.Icon
import androidx.compose.ui.platform.LocalConfiguration
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.ModalBottomSheet
import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.material3.TextFieldDefaults
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.alpha
import androidx.compose.ui.draw.clip
import androidx.compose.ui.focus.FocusRequester
import androidx.compose.ui.focus.focusRequester
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.vector.ImageVector
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.view.WindowCompat
import androidx.core.view.WindowInsetsCompat
import androidx.core.view.WindowInsetsControllerCompat
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import dev.wetube.zero.core.ACCOUNT_CHOOSER_URL
import dev.wetube.zero.core.ADD_ACCOUNT_URL
import dev.wetube.zero.core.HOME_URL
import dev.wetube.zero.core.IncomingLink
import dev.wetube.zero.core.LIBRARY_URL
import dev.wetube.zero.core.SHORTS_URL
import dev.wetube.zero.core.SUBS_URL
import dev.wetube.zero.core.YOU_URL
import dev.wetube.zero.core.searchQueryOf
import dev.wetube.zero.core.searchUrl
import dev.wetube.zero.core.startPageUrl
import dev.wetube.zero.core.shortsUrl
import dev.wetube.zero.core.watchUrl
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.SettingsStore
import dev.wetube.zero.play.OfflinePlayer
import dev.wetube.zero.ui.settings.SettingsScreen
import dev.wetube.zero.ui.theme.ZeroPalette
import dev.wetube.zero.ui.watch.AudioScreen
import dev.wetube.zero.ui.watch.WatchOverlay
import dev.wetube.zero.web.AccountInfo
import dev.wetube.zero.web.AccountRow
import dev.wetube.zero.web.ChannelInfo
import dev.wetube.zero.web.PageEvent
import dev.wetube.zero.web.PageMode
import dev.wetube.zero.web.PlayerState
import dev.wetube.zero.web.SearchFilters
import dev.wetube.zero.web.WebEngine
import kotlinx.coroutines.delay
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.isActive

/** The five things the bottom bar can show. Everything else is an overlay. */
enum class ZeroTab(val label: String, val icon: ImageVector, val url: String) {
    HOME("Home", Icons.Filled.Home, HOME_URL),
    SHORTS("Shorts", Icons.Filled.Bolt, SHORTS_URL),
    SUBS("Subscriptions", Icons.Filled.Subscriptions, SUBS_URL),
    LIBRARY("Library", Icons.Filled.VideoLibrary, LIBRARY_URL),
    YOU("You", Icons.Filled.Person, YOU_URL),
}

/** What the single engine is currently being asked to be. */
private enum class Surface { BROWSE, CHANNEL, WATCH, FULLSCREEN, MINI, AUDIO, YOU }

/**
 * A page the engine owns end to end, with no native chrome over it.
 *
 * These are the screens where YouTube's own UI is better than anything we would
 * draw — a vertical short, the comment sheet, the full detail page — so the job
 * of the native layer is one chevron and nothing else.
 */
private enum class PageScreen { SHORTS, COMMENTS, DETAILS }

/** A native screen drawn over a parked engine. */
private enum class Overlay { ACCOUNTS, DOWNLOADS, ABOUT }

private object Bars {
    val Top = 56.dp
    val Bottom = 64.dp
}

/**
 * The channel screen is the feed's layout with a different head.
 *
 * The page's own header row is hidden (`wz-channel`), so these two rows are what
 * stands in its place: a bar with the way out, then the channel itself. The tab
 * row that follows is YouTube's own, which is why nothing here draws tabs — see
 * the `wz-channel` rules in page.js.
 */
private object ChannelBars {
    val Top = 52.dp
    val Head = 72.dp
}

/**
 * The whole app.
 *
 * There is exactly one [AndroidView] in this file and it is never added, removed
 * or replaced — only resized and re-padded. That is what makes the video in the
 * miniplayer the same element that was playing a second earlier, and it is why
 * opening Settings cannot interrupt playback: hiding the engine is an alpha, not
 * a detach.
 */
@Composable
fun ZeroRoot(
    engine: WebEngine,
    settings: SettingsStore,
    downloads: DownloadManager,
    offline: OfflinePlayer,
    deepLinks: StateFlow<IncomingLink?>,
) {
    val app by settings.state.collectAsStateWithLifecycle()
    val player by engine.player.collectAsStateWithLifecycle()
    val blocked by engine.blocked.collectAsStateWithLifecycle()
    val skips by engine.skips.collectAsStateWithLifecycle()
    val dislikes by engine.dislikes.collectAsStateWithLifecycle()
    val related by engine.related.collectAsStateWithLifecycle()
    val channelPage by engine.channelPage.collectAsStateWithLifecycle()
    val pageUrl by engine.url.collectAsStateWithLifecycle()
    val guest by engine.guest.collectAsStateWithLifecycle()
    val filters by engine.filters.collectAsStateWithLifecycle()
    val saved by downloads.items.collectAsStateWithLifecycle()

    // The rail's images are known before the rail is: the moment the page
    // reports its list, the head of it is warmed in the background so opening
    // "Up next" paints from cache instead of downloading row by row.
    LaunchedEffect(related) {
        Thumbs.prefetch(related.map { it.thumbUrl })
    }

    val context = LocalContext.current
    val activity = context as? Activity

    // The shell opens on whatever page [MainActivity] already loaded, rather
    // than always on Home: a start page of "You" would otherwise load the You
    // page into the engine and draw the Home bar over it.
    val initialTab = remember {
        ZeroTab.entries.firstOrNull { it.url == startPageUrl(app.startPage) } ?: ZeroTab.HOME
    }
    var tab by rememberSaveable { mutableStateOf(initialTab) }
    var surface by rememberSaveable {
        mutableStateOf(if (initialTab == ZeroTab.YOU) Surface.YOU else Surface.BROWSE)
    }
    var overlay by rememberSaveable { mutableStateOf<Overlay?>(null) }
    var pageScreen by rememberSaveable { mutableStateOf<PageScreen?>(null) }

    // The signed-in account, and the rows Google's own chooser last listed.
    //
    // Both are events the page sends, not flows the engine holds: identity
    // belongs to Google, this side only draws it, and it is rebuilt from the
    // page's next tick if the shell is recreated. The account is null until the
    // You page says who is signed in.
    var account by remember { mutableStateOf<AccountInfo?>(null) }
    var accounts by remember { mutableStateOf<List<AccountRow>>(emptyList()) }
    // The accounts overlay has two modes: the list read off Google's chooser,
    // and Google's own sign-in form shown as-is so a password can be typed.
    var accountsSignIn by rememberSaveable { mutableStateOf(false) }
    // True while the page is Google's. The YouTube `ready` that follows one of
    // these is the end of a sign-in or a switch, and the shell has to come back.
    var sawGoogle by rememberSaveable { mutableStateOf(false) }

    // A saved file being played natively. Held as a path so it survives a
    // configuration change, and resolved back to its row for the title and kind.
    var offlinePath by rememberSaveable { mutableStateOf<String?>(null) }
    val offlineItem = offlinePath?.let { path -> saved.firstOrNull { it.path == path } }

    // A YouTube link from anywhere on the device. A Short keeps its vertical
    // player: it is not a video, and WATCH would letterbox it.
    val link by deepLinks.collectAsStateWithLifecycle()
    LaunchedEffect(link) {
        val incoming = link ?: return@LaunchedEffect
        overlay = null
        if (incoming.shorts) {
            engine.load(shortsUrl(incoming.videoId))
            engine.setMode(PageMode.BROWSE)
            surface = Surface.BROWSE
            pageScreen = PageScreen.SHORTS
        } else {
            // A video is not a page we handed over: clearing the page screen is
            // what stops a Short (or a comment sheet) that was open a moment ago
            // from staying on screen and letterboxing the video we just opened.
            pageScreen = null
            engine.openVideo(incoming.videoId)
            engine.setMode(PageMode.WATCH)
            surface = Surface.WATCH
        }
    }

    // A video the user picked inside the page.
    LaunchedEffect(engine) {
        engine.events.collect { event ->
            when {
                // A short is not a video. Re-hosting it in WATCH would letterbox
                // it into 16:9 and hide the action rail, the comments and the
                // swipe feed — the page's own vertical player is the feature.
                event is PageEvent.Video && event.shorts -> {
                    engine.setMode(PageMode.BROWSE)
                    pageScreen = PageScreen.SHORTS
                }
                event is PageEvent.Video &&
                    (surface == Surface.BROWSE || surface == Surface.MINI ||
                        surface == Surface.CHANNEL) -> {
                    // Leaving a handed-over page (a Short, a comment sheet) for a
                    // video: the page screen has to come down with it.
                    pageScreen = null
                    engine.setMode(PageMode.WATCH)
                    surface = Surface.WATCH
                }
                // The page closed its comment sheet by itself. Hand the watch
                // screen back instead of stranding the user on a browse page.
                event is PageEvent.CommentsClosed -> {
                    if (pageScreen == PageScreen.COMMENTS) {
                        pageScreen = null
                        engine.setMode(PageMode.WATCH)
                        surface = Surface.WATCH
                    }
                }
                // The mini box was tapped: the video gets its screen back.
                event is PageEvent.Expand -> {
                    engine.setMode(PageMode.WATCH)
                    surface = Surface.WATCH
                }
                // The document changed shape. Only a channel screen is told to
                // stand down by this: WATCH is left by Video / CommentsClosed /
                // Expand / Back, never by a kind tick, because a document mid-load
                // reports `browse` for a moment and that used to take the watch
                // screen down under a video that was still playing.
                event is PageEvent.Kind && event.kind == "channel" -> {
                    pageScreen = null
                    engine.setMode(PageMode.BROWSE)
                    surface = Surface.CHANNEL
                }
                event is PageEvent.Kind && surface == Surface.CHANNEL -> {
                    // Back out of a channel lands on whatever the user came from,
                    // which the page now names in its kind.
                    when (event.kind) {
                        "watch" -> {
                            engine.setMode(PageMode.WATCH)
                            surface = Surface.WATCH
                        }
                        "shorts" -> {
                            engine.setMode(PageMode.BROWSE)
                            pageScreen = PageScreen.SHORTS
                            surface = Surface.BROWSE
                        }
                        "browse" -> {
                            engine.setMode(PageMode.BROWSE)
                            surface = Surface.BROWSE
                        }
                    }
                }
                // Google's own page is up: its chooser, or a sign-in form. The
                // shell remembers it so the YouTube `ready` that ends it can be
                // told apart from any other load.
                event is PageEvent.Google -> sawGoogle = true
                // The You page's header, and the chooser's rows.
                event is PageEvent.Account -> account = event.info
                event is PageEvent.Accounts -> accounts = event.rows
                // A sign-in or a switch finished and YouTube is back. Coming
                // home lands on `/`, which does not re-read the identity, so the
                // You page is asked for it again — it is the only page that
                // knows which account is signed in now.
                event is PageEvent.Ready && sawGoogle -> {
                    sawGoogle = false
                    if (overlay == Overlay.ACCOUNTS) {
                        overlay = null
                        accountsSignIn = false
                    }
                    if (surface == Surface.YOU) engine.load(YOU_URL)
                }
            }
        }
    }

    /**
     * The way out of a [PageScreen].
     *
     * The page's chrome is hidden on those screens, so this chevron is the only
     * native affordance — it has to know what it is standing on, which is why
     * it switches on the screen it is leaving rather than on the surface.
     */
    val leavePage: () -> Unit = {
        when (pageScreen) {
            PageScreen.COMMENTS -> {
                engine.cmdText("comments", "close")
                engine.setMode(PageMode.WATCH)
                surface = Surface.WATCH
            }
            PageScreen.DETAILS -> {
                engine.setMode(PageMode.WATCH)
                surface = Surface.WATCH
            }
            else -> {
                engine.setMode(PageMode.BROWSE)
                surface = Surface.BROWSE
                // Out of the shorts feed, back the way the user came in.
                if (engine.canGoBack()) engine.goBack() else engine.load(HOME_URL)
            }
        }
        pageScreen = null
    }

    /**
     * The way out of the channel screen.
     *
     * A history step, not a fixed screen: the user may have arrived from the
     * feed, a video or a Short, and the page's next kind tick says which of those
     * it is now on — so this only ever has to go back.
     */
    val leaveChannel: () -> Unit = {
        if (engine.canGoBack()) {
            engine.goBack()
        } else {
            engine.setMode(PageMode.BROWSE)
            surface = Surface.BROWSE
            engine.load(HOME_URL)
        }
    }

    /**
     * A tab was picked.
     *
     * The You tab is native, which is the one difference: its page is there only
     * to say who is signed in, so once that is known the tab opens the native
     * screen and nothing is loaded — the page stays parked behind it.
     */
    val openTab: (ZeroTab) -> Unit = { next ->
        tab = next
        overlay = null
        engine.setMode(PageMode.BROWSE)
        if (next == ZeroTab.YOU) {
            surface = Surface.YOU
            if (account == null) engine.load(next.url)
        } else {
            surface = Surface.BROWSE
            engine.load(next.url)
        }
    }

    /**
     * The way out of the You tab.
     *
     * You is a native cover over a parked page, so there is no page to go back
     * to. The way out is a tab out, and Home is the one that is always there.
     */
    val leaveYou: () -> Unit = {
        tab = ZeroTab.HOME
        surface = Surface.BROWSE
        engine.setMode(PageMode.BROWSE)
        engine.load(HOME_URL)
    }

    /**
     * Google's own chooser, opened for the rows it draws.
     *
     * The list is read off the page rather than out of the cookie jar: Google
     * rotates its session tokens every few minutes and keeps a good part of the
     * account state outside the cookies, so a list built from them would be
     * wrong within the half hour. The page is server-rendered, so it is the one
     * place that knows the accounts for certain.
     */
    val openAccounts: () -> Unit = {
        overlay = Overlay.ACCOUNTS
        accountsSignIn = false
        engine.setMode(PageMode.BROWSE)
        engine.load(ACCOUNT_CHOOSER_URL)
    }

    /** Leaves the accounts overlay, and leaves Google's page with it. */
    val closeAccounts: () -> Unit = {
        overlay = null
        accountsSignIn = false
        if (surface == Surface.YOU) {
            // Deliberately walking off Google's page rather than waiting for it
            // to walk off itself, so the flag is cleared here too: the reload
            // below is the only return that is coming, and the flag must not
            // make it happen twice.
            sawGoogle = false
            engine.load(YOU_URL)
        }
    }

    /**
     * Guest, the way a browser's incognito window is: the same app with the
     * door shut.
     *
     * Nothing is signed out and nothing is deleted — the engine simply stops
     * sending the cookies it holds, so YouTube answers as it does for a
     * stranger, and going back is flipping the same switch. It is a toggle
     * because that is all it is: the account never left, so there is nothing to
     * warn about and no way back to ask for. Home is loaded on the way in and on
     * the way out because both are new sessions — the page on screen was fetched
     * under the other one.
     */
    val toggleGuest: () -> Unit = {
        val next = !guest
        engine.setGuest(next)
        overlay = null
        accountsSignIn = false
        tab = ZeroTab.HOME
        pageScreen = null
        surface = Surface.BROWSE
        engine.load(HOME_URL)
    }

    // Fullscreen means business: bars gone, and the window laid the way the
    // picture is. A portrait video in a landscape window is pillarboxed by our
    // own doing — the two black pillars this is here to remove — so the window
    // follows the frame's aspect instead of a fixed landscape.
    //
    // Turning the phone on its side over a video is the oldest way to ask for
    // that, and a 16:9 strip with our panel under it does not fit a landscape
    // window anyway, so a sideways WATCH is fullscreen too. Only the shell's own
    // fullscreen surface is allowed to *ask* for an orientation: deriving it
    // from the rotation must never force the rotation, or the phone could not
    // be turned back.
    val landscape = LocalConfiguration.current.orientation == Configuration.ORIENTATION_LANDSCAPE
    val userFullscreen = surface == Surface.FULLSCREEN
    val immersive = userFullscreen || (surface == Surface.WATCH && landscape)

    // null follows the picture; true/false force it. The rotate button is the
    // manual overrule, for the rare video the aspect does not describe — a
    // portrait frame inside a landscape letterbox, or the reverse. A new video,
    // and leaving fullscreen, both put it back to following the picture.
    var rotatePortrait by remember { mutableStateOf<Boolean?>(null) }
    val portraitNow = rotatePortrait ?: player.portraitVideo

    LaunchedEffect(player.videoId, immersive) { rotatePortrait = null }

    // The same WATCH page draws two different things, and only the host knows
    // which: inline it is a 16:9 strip, fullscreen the whole window. `wz-full`
    // is how the page hears about it.
    LaunchedEffect(immersive) { engine.setFullscreen(immersive) }

    // An advert's skip button ignores a script click, so while an advert is up
    // the host presses it with a real touch. The page answers with a rectangle
    // only when a skip button is actually on screen, and the answer is empty
    // otherwise, so nothing is pressed before the button appears.
    LaunchedEffect(player.adPlaying, app.adAutoSkip) {
        if (!player.adPlaying || !app.adAutoSkip) return@LaunchedEffect
        while (isActive) {
            engine.tap("ad-skip")
            delay(700)
        }
    }

    // The bars follow the picture, which includes a phone simply turned on its
    // side. Keyed separately from the orientation request: a rotation must not
    // re-ask for an orientation, or the window would be pinned by the very
    // rotation that asked.
    LaunchedEffect(immersive, activity) {
        val window = activity?.window ?: return@LaunchedEffect
        val controller = WindowCompat.getInsetsController(window, window.decorView)
        controller.systemBarsBehavior =
            WindowInsetsControllerCompat.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE
        if (immersive) {
            controller.hide(WindowInsetsCompat.Type.systemBars())
        } else {
            controller.show(WindowInsetsCompat.Type.systemBars())
        }
    }

    LaunchedEffect(userFullscreen, portraitNow, activity) {
        activity?.requestedOrientation = when {
            !userFullscreen -> ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
            // SENSOR_* rather than a locked value: it is still the user's
            // device, so both upright and both sideways stay available within
            // the choice the picture asked for.
            portraitNow -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_PORTRAIT
            else -> ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        }
    }

    // Out of a video, back to the feed the user came from. A video opened from
    // a link (or a shortcut) is often the first document the session ever
    // loaded, so there is nothing behind it to step back to; stepping back
    // anyway would leave YouTube's own watch page standing under our browse
    // chrome. The feed is where the user came from in that case.
    fun leaveWatch() {
        surface = Surface.BROWSE
        if (engine.canGoBack()) {
            engine.setMode(PageMode.BROWSE)
            engine.goBack()
        } else {
            engine.goHome()
        }
    }

    BackHandler {
        when {
            offlinePath != null -> offlinePath = null
            pageScreen != null -> leavePage()
            // Signing in steps back to the account list rather than out of the
            // overlay: Google's form is a detour, not a screen of its own.
            overlay == Overlay.ACCOUNTS && accountsSignIn -> {
                accountsSignIn = false
                engine.load(ACCOUNT_CHOOSER_URL)
            }
            overlay == Overlay.ACCOUNTS -> closeAccounts()
            overlay != null -> overlay = null
            surface == Surface.FULLSCREEN || surface == Surface.AUDIO -> {
                engine.setMode(PageMode.WATCH)
                surface = Surface.WATCH
            }
            surface == Surface.MINI -> {
                // Back out of the corner: the video is still playing, so the
                // screen it expands to is where the user left it.
                engine.setMode(PageMode.WATCH)
                surface = Surface.WATCH
            }
            surface == Surface.CHANNEL -> leaveChannel()
            surface == Surface.YOU -> leaveYou()
            surface == Surface.WATCH -> leaveWatch()
            engine.canGoBack() -> engine.goBack()
            else -> activity?.finish()
        }
    }

    Box(
        Modifier
            .fillMaxSize()
            .background(ZeroPalette.Canvas)
            .windowInsetsPadding(WindowInsets.systemBars),
    ) {
        // --- the engine, always attached, only ever re-shaped ---------------
        //
        // The engine is never letterboxed to the picture. YouTube's watch page
        // pauses playback whenever its viewport collapses under ~260 CSS px,
        // which is precisely what a 16:9 slot for the whole window does — the
        // video would be the entire viewport. So the engine keeps the window on
        // every screen and the page letterboxes the picture itself (see
        // `html.wz-watch #movie_player` in page.js): only the two
        // chrome-bearing surfaces inset by our bars, since those bars are the
        // only native pixels the feed must not sit under.
        val inset = Modifier.fillMaxSize().padding(top = Bars.Top, bottom = Bars.Bottom)
        val slot = when {
            // Google's sign-in form is the one page that has to be seen and
            // typed into, so it keeps the window — under our bar and nothing
            // else, because the form scrolls the whole height.
            overlay == Overlay.ACCOUNTS && accountsSignIn ->
                Modifier.fillMaxSize().padding(top = Bars.Top)
            // Parked, never detached: a saved file is playing, or a native
            // screen is drawn over the page and has to keep it alive behind —
            // the You screen is exactly that, and it is why opening it cannot
            // interrupt playback the way a reload would.
            overlay != null || offlinePath != null || surface == Surface.YOU ->
                Modifier.fillMaxSize().alpha(0f)
            pageScreen != null -> Modifier.fillMaxSize()
            // The channel screen draws its own head, so the page starts under it;
            // the page's own tab row is the first thing in that slot.
            surface == Surface.CHANNEL -> Modifier.fillMaxSize()
                .padding(top = ChannelBars.Top + ChannelBars.Head, bottom = Bars.Bottom)
            surface == Surface.BROWSE || surface == Surface.MINI -> inset
            else -> Modifier.fillMaxSize()
        }
        AndroidView(factory = { engine.view }, modifier = slot)

        // --- the native layer on top ----------------------------------------
        when {
            // A file we recorded, playing off storage. Covers everything: it is
            // the one screen the engine must not be seen behind.
            offlineItem != null -> OfflineScreen(
                item = offlineItem,
                player = offline,
                onClose = { offlinePath = null },
            )

            // A page we handed over: one chevron, everything else is YouTube's.
            pageScreen != null -> PageBackButton(
                onClick = leavePage,
                // A Short owns the whole window and watches the bottom for its
                // own channel row, so the way back moves out of the thumb's
                // lane; the handed-over pages keep it bottom-left.
                topLeft = pageScreen == PageScreen.SHORTS,
            )

            overlay == Overlay.ACCOUNTS -> AccountsScreen(
                rows = accounts,
                current = account,
                signIn = accountsSignIn,
                guest = guest,
                onClose = closeAccounts,
                onBack = {
                    accountsSignIn = false
                    engine.load(ACCOUNT_CHOOSER_URL)
                },
                // Switching is a *real touch* on Google's own row: the switch is
                // Google's POST with Google's token, and only a trusted touch
                // carries the gesture it checks for.
                onPick = { row -> engine.tapAt(row.x, row.y, row.cssWidth) },
                onAdd = {
                    accountsSignIn = true
                    engine.load(ADD_ACCOUNT_URL)
                },
                onToggleGuest = toggleGuest,
            )

            overlay == Overlay.DOWNLOADS -> NativeScreen("Downloads", { overlay = null }) {
                DownloadsScreen(
                    downloads = downloads,
                    engine = engine,
                    onPlay = { item ->
                        // A page still playing under a file that is about to
                        // play is two soundtracks at once.
                        engine.cmd("pause")
                        offlinePath = item.path
                    },
                )
            }

            overlay == Overlay.ABOUT -> NativeScreen("About", { overlay = null }) {
                AboutScreen()
            }

            // The You tab, drawn natively over a parked page. It is the phone
            // app's You tab: the account at the top, and every preference the
            // app has underneath, instead of YouTube's web copy of the same
            // thing — which is also what the Library tab already is.
            surface == Surface.YOU -> YouScreen(
                account = account,
                guest = guest,
                onAccounts = openAccounts,
                tab = tab,
                onTab = openTab,
            ) {
                SettingsScreen(app, settings, downloads)
            }

            surface == Surface.CHANNEL -> ChannelChrome(
                channel = channelPage,
                tab = tab,
                onTab = openTab,
                onBack = leaveChannel,
                onReload = { engine.reload() },
                onSubscribe = { engine.tap("subscribe") },
            )

            surface == Surface.WATCH || surface == Surface.FULLSCREEN -> {
                WatchOverlay(
                    app = app,
                    player = player,
                    dislikes = dislikes,
                    blocked = blocked,
                    skips = skips,
                    related = related,
                    immersive = immersive,
                    onPageCmd = { name, arg -> engine.cmd(name, arg) },
                    onSpeed = { v -> settings.update { it.copy(playbackSpeed = v) } },
                    onQuality = { q -> settings.update { it.copy(videoQuality = q) } },
                    onCaptions = { on -> settings.update { it.copy(captionsEnabled = on) } },
                    onBack = { leaveWatch() },
                    onMinimise = {
                        // No navigation here on purpose. Leaving the watch page
                        // is a history load, and a history load is a new
                        // document — a new <video> — so the player would be gone
                        // by the time the mini box needed it. MINI is a costume
                        // change instead: the page pins its own player.
                        engine.setMode(PageMode.MINI)
                        surface = Surface.MINI
                    },
                    onFullscreen = {
                        engine.setMode(PageMode.WATCH)
                        surface = if (immersive) Surface.WATCH else Surface.FULLSCREEN
                    },
                    // The manual overrule of the automatic choice: press it and
                    // the window lies the other way, right now.
                    onRotate = { rotatePortrait = !portraitNow },
                    rotatePortrait = portraitNow,
                    onAudioOnly = {
                        engine.setMode(PageMode.AUDIO)
                        surface = Surface.AUDIO
                    },
                    onDetails = {
                        // The page's own description, comments and chapters live
                        // in the browse layout; WATCH only had the player. The
                        // page stays full-screen with nothing of ours on it but
                        // the chevron back to here.
                        pageScreen = PageScreen.DETAILS
                        engine.setMode(PageMode.BROWSE)
                    },
                    onComments = {
                        // Not a rebuild of the comment UI: it is YouTube's own
                        // sheet, promoted to a screen, so posting, liking and
                        // replying all behave exactly as in the app.
                        pageScreen = PageScreen.COMMENTS
                        engine.setMode(PageMode.BROWSE)
                        engine.cmdText("comments", "open")
                    },
                    onDownload = { kind ->
                        // The engine fetches the file YouTube minted for the
                        // video and muxes it into an MP4 (or copies the sound
                        // alone for AUDIO). Not a recording: it does not need
                        // the picture to be playing, and leaving the page does
                        // not stop it.
                        engine.startDownload(player.videoId, player.title, kind)
                    },
                    onOpenVideo = { id ->
                        // Not a reload: the page hops to its own link for this
                        // video, so the document (and its <video>) survives and
                        // the video opens at once. The engine falls back to a
                        // clean load only when the page has no link to hop
                        // through. See WebEngine.openVideo.
                        engine.openVideo(id)
                        engine.setMode(PageMode.WATCH)
                        surface = Surface.WATCH
                    },
                    // The panel's own controls drive the page's own ones. A
                    // JavaScript `.click()` is not a user gesture and YouTube
                    // refuses it, so each of these asks the page for the control's
                    // centre and the engine taps it for real.
                    onChannel = { engine.tap("channel") },
                    onSubscribe = { engine.tap("subscribe") },
                    onLike = { engine.tap("like") },
                    onDislike = { engine.tap("dislike") },
                    onShare = {
                        // Sharing is ours, not the page's: YouTube's own sheet is a
                        // dialog we would have to scrape, and the system sheet is
                        // what the user actually wants.
                        if (player.videoId.isNotEmpty()) shareVideo(context, player)
                    },
                    onReload = { engine.reload() },
                )
            }

            surface == Surface.AUDIO -> {
                AudioScreen(
                    app = app,
                    player = player,
                    onPageCmd = { name, arg -> engine.cmd(name, arg) },
                    onSpeed = { v -> settings.update { it.copy(playbackSpeed = v) } },
                    onClose = {
                        engine.setMode(PageMode.WATCH)
                        surface = Surface.WATCH
                    },
                    onMinimise = {
                        engine.setMode(PageMode.MINI)
                        surface = Surface.MINI
                    },
                )
            }

            // The mini box is the page's own player pinned into a corner, so
            // this strip is the only thing standing between the user and a
            // navigation that would throw it away. It therefore carries no tab
            // and no search: only the video that is actually playing.
            surface == Surface.MINI -> MiniChrome(
                player = player,
                onExpand = {
                    engine.setMode(PageMode.WATCH)
                    surface = Surface.WATCH
                },
                onPrevious = { engine.cmd("prev") },
                onToggle = { engine.cmd(if (player.playing) "pause" else "play") },
                onNext = { engine.cmd("next") },
                onClose = {
                    engine.setMode(PageMode.BROWSE)
                    surface = Surface.BROWSE
                    engine.goBack()
                },
            )

            else -> {
                BrowseChrome(
                    tab = tab,
                    blocked = blocked,
                    url = pageUrl,
                    filters = filters,
                    onTab = openTab,
                    onSearch = { query -> engine.load(searchUrl(query)) },
                    onBack = { engine.goBack() },
                    onClearSearch = { openTab(tab) },
                    onReload = { engine.reload() },
                    onFilter = { url -> engine.cmdText("filter", url) },
                    onOpen = { which ->
                        overlay = which
                        engine.setMode(PageMode.BROWSE)
                        surface = Surface.BROWSE
                    },
                )
            }
        }

        // The one place a native transport earns its keep: the page is parked
        // behind a native screen, and the user should not have to leave it to
        // pause or go back to the video.
        // Not over the offline screen: that screen has its own transport, and the
        // page behind it is parked precisely so the two never sound at once.
        // Not over the accounts overlay either: Google's pages never report a
        // state, so the title it would show is the last video's, not this page's.
        val showTransport = offlinePath == null && player.hasVideo &&
            overlay != Overlay.ACCOUNTS && (overlay != null || surface == Surface.YOU)
        if (showTransport) {
            Box(Modifier.align(Alignment.BottomCenter).padding(bottom = Bars.Bottom)) {
                NowPlayingBar(
                    player = player,
                    onToggle = { engine.cmd(if (player.playing) "pause" else "play") },
                    onOpen = {
                        overlay = null
                        engine.setMode(PageMode.WATCH)
                        surface = Surface.WATCH
                    },
                    onClose = {
                        engine.cmd("pause")
                        engine.setMode(PageMode.BROWSE)
                    },
                )
            }
        }

        // What this is, before what it shows. Drawn over the shell rather than
        // instead of it, so the one engine stays attached and the page keeps
        // loading behind a fresh install's first screen. It is read once: the
        // flag lives in prefs, and only a data wipe or "Reset everything"
        // brings it back.
        if (!app.disclaimerAccepted) {
            FirstRunNotice { settings.update { it.copy(disclaimerAccepted = true) } }
        }
    }
}

/**
 * The notice a fresh install reads before anything else.
 *
 * A client for somebody else's service owes its user this up front, in plain
 * words, rather than buried in an About screen: it is not YouTube, it is not
 * affiliated with YouTube, and what it displays is YouTube's own website. The
 * only way off it is the one button, because there is nothing here to decide —
 * it is a statement, not a preference.
 */
@Composable
private fun FirstRunNotice(onAccept: () -> Unit) {
    // Scrolls because a first launch can happen in landscape, where this text
    // is taller than the window; the leading spacer is what keeps it off the
    // very top of a portrait screen.
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(ZeroPalette.Canvas)
            .verticalScroll(rememberScrollState())
            .padding(horizontal = 28.dp),
    ) {
        SpacerHeight(72)
        Text(
            text = "wetubeZero",
            style = MaterialTheme.typography.headlineMedium,
            color = ZeroPalette.Text,
        )
        Text(
            text = "An unofficial, open-source YouTube client",
            style = MaterialTheme.typography.labelLarge,
            color = ZeroPalette.Accent,
            modifier = Modifier.padding(top = 4.dp),
        )

        Text(
            text = "This app is not made by YouTube or Google, and is not connected to " +
                "them in any way. Everything you see in it — the videos, the account, " +
                "the recommendations — is YouTube's own website, drawn by the browser " +
                "built into this app. We own none of it.",
            style = MaterialTheme.typography.bodyMedium,
            color = ZeroPalette.Muted,
            modifier = Modifier.padding(top = 26.dp),
        )
        Text(
            text = "wetubeZero is free, open-source software. It has no servers and no " +
                "account of its own: the browser talks to YouTube exactly as your " +
                "usual one would, with ad blocking, SponsorBlock and downloads " +
                "layered on top of it.",
            style = MaterialTheme.typography.bodyMedium,
            color = ZeroPalette.Muted,
            modifier = Modifier.padding(top = 14.dp),
        )
        Text(
            text = "YouTube is a trademark of Google LLC, named here only to say what " +
                "this app displays.",
            style = MaterialTheme.typography.labelSmall,
            color = ZeroPalette.Dim,
            modifier = Modifier.padding(top = 14.dp),
        )

        SpacerHeight(36)
        Box(
            modifier = Modifier
                .fillMaxWidth()
                .height(50.dp)
                .background(ZeroPalette.Text, RoundedCornerShape(999.dp))
                .clickable(onClick = onAccept),
            contentAlignment = Alignment.Center,
        ) {
            Text(
                text = "I understand",
                style = MaterialTheme.typography.titleSmall,
                color = ZeroPalette.Canvas,
                fontWeight = FontWeight.SemiBold,
            )
        }
        SpacerHeight(8)
    }
}

@Composable
private fun MiniChrome(
    player: PlayerState,
    onExpand: () -> Unit,
    onPrevious: () -> Unit,
    onToggle: () -> Unit,
    onNext: () -> Unit,
    onClose: () -> Unit,
) {
    Column(Modifier.fillMaxSize()) {
        Row(
            modifier = Modifier.fillMaxWidth().height(Bars.Top).padding(start = 4.dp, end = 4.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onExpand) {
                Icon(Icons.Filled.OpenInFull, contentDescription = "Expand", tint = ZeroPalette.Text)
            }
            Column(Modifier.weight(1f)) {
                Text(
                    text = player.title.ifBlank { "Playing" },
                    style = MaterialTheme.typography.titleSmall,
                    color = ZeroPalette.Text,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                if (player.channel.isNotBlank()) {
                    Text(
                        text = player.channel,
                        style = MaterialTheme.typography.labelMedium,
                        color = ZeroPalette.Muted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            IconButton(onClick = onClose) {
                Icon(Icons.Filled.Close, contentDescription = "Close", tint = ZeroPalette.Muted)
            }
        }

        Spacer(Modifier.weight(1f))

        // Transport, not navigation. Every one of these talks to the player the
        // page already has; none of them loads a document.
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(Bars.Bottom)
                .background(ZeroPalette.Elevated)
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.SpaceEvenly,
        ) {
            IconButton(onClick = onPrevious) {
                Icon(Icons.Filled.SkipPrevious, contentDescription = "Previous", tint = ZeroPalette.Text)
            }
            IconButton(onClick = onToggle) {
                Icon(
                    imageVector = if (player.playing) Icons.Filled.Pause else Icons.Filled.PlayArrow,
                    contentDescription = if (player.playing) "Pause" else "Play",
                    tint = ZeroPalette.Accent,
                )
            }
            IconButton(onClick = onNext) {
                Icon(Icons.Filled.SkipNext, contentDescription = "Next", tint = ZeroPalette.Text)
            }
        }
    }
}

@Composable
private fun ChannelChrome(
    channel: ChannelInfo?,
    tab: ZeroTab,
    onTab: (ZeroTab) -> Unit,
    onBack: () -> Unit,
    onReload: () -> Unit,
    onSubscribe: () -> Unit,
) {
    Column(Modifier.fillMaxSize()) {
        Row(
            modifier = Modifier.fillMaxWidth().height(ChannelBars.Top).padding(start = 4.dp, end = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(
                    Icons.AutoMirrored.Filled.ArrowBack,
                    contentDescription = "Back",
                    tint = ZeroPalette.Text,
                )
            }
            Text(
                text = channel?.name.orEmpty(),
                style = MaterialTheme.typography.titleMedium,
                color = ZeroPalette.Text,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
                modifier = Modifier.weight(1f),
            )
            IconButton(onClick = onReload) {
                Icon(
                    Icons.Filled.Refresh,
                    contentDescription = "Refresh",
                    tint = ZeroPalette.Text,
                )
            }
        }

        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(ChannelBars.Head)
                .padding(start = 16.dp, end = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Thumb(
                url = channel?.avatar.orEmpty(),
                modifier = Modifier.size(40.dp).clip(CircleShape),
                contentDescription = null,
            )
            Spacer(Modifier.width(12.dp))
            Column(Modifier.weight(1f)) {
                Text(
                    text = channel?.handle.orEmpty(),
                    style = MaterialTheme.typography.titleSmall,
                    color = ZeroPalette.Text,
                    maxLines = 1,
                    overflow = TextOverflow.Ellipsis,
                )
                // The mobile channel page states its size and no subscriber count,
                // so whatever it does give is joined rather than assumed.
                val meta = listOfNotNull(
                    channel?.subscribers?.takeIf { it.isNotBlank() },
                    channel?.videos?.takeIf { it.isNotBlank() },
                ).joinToString(" · ")
                if (meta.isNotEmpty()) {
                    Text(
                        text = meta,
                        style = MaterialTheme.typography.labelMedium,
                        color = ZeroPalette.Muted,
                        maxLines = 1,
                        overflow = TextOverflow.Ellipsis,
                    )
                }
            }
            Spacer(Modifier.width(8.dp))
            SubscribePill(subscribed = channel?.subscribed == true, onClick = onSubscribe)
        }

        Spacer(Modifier.weight(1f))

        ZeroBottomBar(tab = tab, onTab = onTab)
    }
}

/**
 * YouTube's search filters, drawn natively.
 *
 * On the mobile results page the real controls are a hidden sub-menu of
 * `<select>` rows, and GeckoView has no PromptDelegate to open a native
 * dropdown, so they are unusable in the web view. The page lifts the same model
 * from `ytInitialData` ([SearchFilters]) and selecting a chip sends its results
 * URL back through the `filter` command.
 */
@OptIn(ExperimentalMaterial3Api::class)
@Composable
private fun SearchFilterSheet(
    filters: SearchFilters,
    onPick: (String) -> Unit,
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
                text = filters.title.ifBlank { "Filters" },
                style = MaterialTheme.typography.titleLarge,
                color = ZeroPalette.Text,
                modifier = Modifier.padding(start = 22.dp, top = 2.dp, bottom = 2.dp),
            )
            filters.groups.forEach { group ->
                if (group.title.isNotBlank()) {
                    Text(
                        text = group.title.uppercase(),
                        style = MaterialTheme.typography.labelMedium,
                        color = ZeroPalette.Dim,
                        modifier = Modifier.padding(start = 22.dp, top = 18.dp),
                    )
                }
                ChoiceFlow(
                    options = group.options.map { it.url to it.label },
                    selected = group.options.firstOrNull { it.selected }?.url ?: "",
                    onSelect = onPick,
                )
            }
        }
    }
}

@Composable
private fun NativeScreen(
    title: String,
    onClose: () -> Unit,
    content: @Composable () -> Unit,
) {
    Column(Modifier.fillMaxSize().background(ZeroPalette.Canvas)) {
        Row(
            modifier = Modifier.fillMaxWidth().height(Bars.Top).padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onClose) {
                Icon(Icons.Filled.Close, contentDescription = "Close", tint = ZeroPalette.Text)
            }
            Text(
                text = title,
                style = MaterialTheme.typography.titleLarge,
                color = ZeroPalette.Text,
            )
        }
        content()
    }
}

/**
 * The You tab.
 *
 * YouTube's own You tab is the settings page, and its Library tab is the same
 * screen twice. Here the You tab is ours: the account is the first thing on it,
 * everything the app can be configured to do is under that, and Library keeps
 * the library.
 *
 * The page is still loaded behind this — parked, never detached — because the
 * account is Google's and the only thing that knows which one is signed in is
 * the You page itself. Nothing here is stored.
 */
@Composable
private fun YouScreen(
    account: AccountInfo?,
    guest: Boolean,
    onAccounts: () -> Unit,
    tab: ZeroTab,
    onTab: (ZeroTab) -> Unit,
    settings: @Composable () -> Unit,
) {
    Column(Modifier.fillMaxSize().background(ZeroPalette.Canvas)) {
        AccountCard(account = account, guest = guest, onClick = onAccounts)
        // The settings list owns its own scroll, so it gets the rest of the
        // window and the card stays where the thumb can find it.
        Box(Modifier.weight(1f)) { settings() }
        ZeroBottomBar(tab = tab, onTab = onTab)
    }
}

/**
 * Who is signed in, and the way to the accounts overlay.
 *
 * In guest the page is signed out, so the name it last reported is not who is
 * on screen any more: the card says so plainly rather than wearing the account
 * like a costume. Tapping it is still the way to the switch — that is where
 * guest is left from too.
 */
@Composable
private fun AccountCard(account: AccountInfo?, guest: Boolean, onClick: () -> Unit) {
    val avatar = account?.avatar.orEmpty()
    val name = when {
        guest -> "Guest"
        else -> account?.name?.takeIf { it.isNotBlank() } ?: "Not signed in"
    }
    val subtitle = when {
        guest -> "Watching without an account"
        else -> account?.handle?.takeIf { it.isNotBlank() } ?: "Tap to add an account"
    }
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .padding(start = 16.dp, end = 16.dp, top = 12.dp, bottom = 4.dp)
            .clip(RoundedCornerShape(16.dp))
            .background(ZeroPalette.Elevated)
            .clickable(onClick = onClick)
            .padding(14.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        if (guest || avatar.isEmpty()) {
            Box(
                modifier = Modifier
                    .size(44.dp)
                    .clip(CircleShape)
                    .background(ZeroPalette.Raised),
                contentAlignment = Alignment.Center,
            ) {
                Icon(
                    imageVector = if (guest) Icons.Filled.VisibilityOff else Icons.Filled.Person,
                    contentDescription = null,
                    tint = ZeroPalette.Muted,
                )
            }
        } else {
            Thumb(
                url = avatar,
                modifier = Modifier.size(44.dp).clip(CircleShape),
                contentDescription = null,
            )
        }
        Spacer(Modifier.width(12.dp))
        Column(Modifier.weight(1f)) {
            Text(
                text = name,
                style = MaterialTheme.typography.titleMedium,
                color = ZeroPalette.Text,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                text = subtitle,
                style = MaterialTheme.typography.labelMedium,
                color = ZeroPalette.Muted,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        Spacer(Modifier.width(8.dp))
        Icon(
            Icons.Filled.SwitchAccount,
            contentDescription = "Accounts",
            tint = ZeroPalette.Muted,
        )
    }
}

/**
 * The accounts overlay.
 *
 * Two modes, one screen. The list is ours — Google's chooser draws the rows but
 * its own chrome is not worth keeping — and adding an account is Google's own
 * sign-in page shown as it is, because a password belongs to Google's form and
 * nowhere else. Nothing about the accounts is copied: the switch is a real touch
 * on Google's own row, so the session is Google's own throughout.
 *
 * Guest is the last row and it is always there. It is not an account, which is
 * why it is not with them: it is the way to be nobody in particular, and the
 * way back, depending on which side of it you are on. It asks nothing, because
 * it takes nothing away — see [WebEngine.setGuest]. While it is on, Google's
 * own chooser is signed out and has no rows to offer, so the list gives way to
 * the one row that matters.
 */
@Composable
private fun AccountsScreen(
    rows: List<AccountRow>,
    current: AccountInfo?,
    signIn: Boolean,
    guest: Boolean,
    onClose: () -> Unit,
    onBack: () -> Unit,
    onPick: (AccountRow) -> Unit,
    onAdd: () -> Unit,
    onToggleGuest: () -> Unit,
) {

    if (signIn) {
        // Only the bar is drawn: everything under it is Google's page, left
        // exactly as Google renders it.
        Row(
            modifier = Modifier
                .fillMaxWidth()
                .height(Bars.Top)
                .background(ZeroPalette.Canvas)
                .padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onBack) {
                Icon(
                    Icons.AutoMirrored.Filled.ArrowBack,
                    contentDescription = "Back",
                    tint = ZeroPalette.Text,
                )
            }
            Text(
                text = "Add account",
                style = MaterialTheme.typography.titleMedium,
                color = ZeroPalette.Text,
            )
        }
        return
    }

    Column(Modifier.fillMaxSize().background(ZeroPalette.Canvas)) {
        Row(
            modifier = Modifier.fillMaxWidth().height(Bars.Top).padding(horizontal = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            IconButton(onClick = onClose) {
                Icon(Icons.Filled.Close, contentDescription = "Close", tint = ZeroPalette.Text)
            }
            Text(
                text = "Accounts",
                style = MaterialTheme.typography.titleLarge,
                color = ZeroPalette.Text,
            )
        }

        Column(
            Modifier
                .fillMaxWidth()
                .verticalScroll(rememberScrollState())
                .padding(bottom = 32.dp),
        ) {
            // While signed in, the chooser renders a beat after its own
            // bootstrap, so an empty list is a "not yet", not a "none". While a
            // guest, it is neither: the page is signed out on purpose, so the
            // list is left out and the note says why.
            if (guest) {
                Text(
                    text = "You're browsing as a guest. Nothing is saved to this " +
                        "device, and your account is still signed in — leave guest " +
                        "to go back to it.",
                    style = MaterialTheme.typography.bodyMedium,
                    color = ZeroPalette.Muted,
                    modifier = Modifier.padding(start = 16.dp, end = 16.dp, top = 10.dp, bottom = 10.dp),
                )
            } else {
                if (rows.isEmpty()) {
                    Text(
                        text = "Looking for accounts…",
                        style = MaterialTheme.typography.bodyMedium,
                        color = ZeroPalette.Dim,
                        modifier = Modifier.padding(start = 16.dp, top = 8.dp, bottom = 8.dp),
                    )
                }
                rows.forEach { row ->
                    AccountListRow(
                        row = row,
                        current = isCurrentAccount(row, current),
                        onClick = { onPick(row) },
                    )
                }
                if (rows.isNotEmpty()) RowDivider()
                Row(
                    modifier = Modifier.fillMaxWidth().clickable(onClick = onAdd).padding(16.dp),
                    verticalAlignment = Alignment.CenterVertically,
                ) {
                    Icon(Icons.Filled.Add, contentDescription = null, tint = ZeroPalette.Accent)
                    Spacer(Modifier.width(14.dp))
                    Text(
                        text = "Add account",
                        style = MaterialTheme.typography.bodyLarge,
                        color = ZeroPalette.Text,
                    )
                }
            }
            // Not an account at all, which is why it is not with them: it is the
            // way to be nobody in particular, and the way back. It is always
            // here — signed in or not, the state it leaves you in is the state
            // it starts from.
            RowDivider()
            Row(
                modifier = Modifier
                    .fillMaxWidth()
                    .clickable(onClick = onToggleGuest)
                    .padding(16.dp),
                verticalAlignment = Alignment.CenterVertically,
            ) {
                Icon(
                    imageVector = if (guest) Icons.Filled.Person else Icons.Filled.VisibilityOff,
                    contentDescription = null,
                    tint = ZeroPalette.Muted,
                )
                Spacer(Modifier.width(14.dp))
                Column(Modifier.weight(1f)) {
                    Text(
                        text = if (guest) "Leave guest" else "Guest",
                        style = MaterialTheme.typography.bodyLarge,
                        color = ZeroPalette.Text,
                    )
                    Text(
                        text = if (guest) "Return to your account"
                        else "Watch without an account, saving nothing to this device",
                        style = MaterialTheme.typography.labelMedium,
                        color = ZeroPalette.Dim,
                    )
                }
            }
        }
    }
}

@Composable
private fun AccountListRow(row: AccountRow, current: Boolean, onClick: () -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .clickable(onClick = onClick)
            .padding(horizontal = 16.dp, vertical = 12.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Thumb(
            url = row.avatar,
            modifier = Modifier.size(40.dp).clip(CircleShape),
            contentDescription = null,
        )
        Spacer(Modifier.width(14.dp))
        Column(Modifier.weight(1f)) {
            Text(
                text = row.name,
                style = MaterialTheme.typography.bodyLarge,
                color = ZeroPalette.Text,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
            Text(
                text = row.email,
                style = MaterialTheme.typography.labelMedium,
                color = ZeroPalette.Muted,
                maxLines = 1,
                overflow = TextOverflow.Ellipsis,
            )
        }
        if (current) {
            Icon(Icons.Filled.Check, contentDescription = "Signed in", tint = ZeroPalette.Accent)
        }
    }
}

/**
 * Which row is the signed-in one.
 *
 * Google's chooser does not mark it in any way the DOM shows, so the row is
 * matched by the display name against the You page's own header — the only
 * place the current account is stated. The name is what both pages draw, so it
 * is the one field the two have in common.
 */
private fun isCurrentAccount(row: AccountRow, current: AccountInfo?): Boolean {
    val name = current?.name.orEmpty()
    return name.isNotBlank() && row.name.equals(name, ignoreCase = true)
}

@Composable
private fun PageBackButton(onClick: () -> Unit, topLeft: Boolean = false) {
    // One floating affordance over a page that otherwise looks and behaves
    // exactly like YouTube's own screen. It sits where thumbs are on the
    // handed-over pages, and in the top-left corner on Shorts, which uses its
    // bottom edge for the channel row and Subscribe pill.
    //
    // Over a Short the pill lies on live picture, so the frame keeps showing
    // through: a dim wash reads on a bright frame, and the hairline keeps the
    // edge — and so the label — findable on a dark one. The handed-over pages
    // are ours to paint, so they keep the solid fill.
    val fill =
        if (topLeft) ZeroPalette.Canvas.copy(alpha = 0.34f)
        else ZeroPalette.Raised.copy(alpha = 0.92f)
    val edge =
        if (topLeft) ZeroPalette.Text.copy(alpha = 0.20f)
        else Color.Transparent
    Box(Modifier.fillMaxSize()) {
        Row(
            modifier = Modifier
                .align(if (topLeft) Alignment.TopStart else Alignment.BottomStart)
                .padding(
                    start = 14.dp,
                    top = if (topLeft) 14.dp else 0.dp,
                    bottom = if (topLeft) 0.dp else 14.dp,
                )
                .clip(RoundedCornerShape(999.dp))
                .background(fill)
                .border(1.dp, edge, RoundedCornerShape(999.dp))
                .clickable(onClick = onClick)
                .padding(horizontal = 14.dp, vertical = 10.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(6.dp),
        ) {
            Icon(
                Icons.AutoMirrored.Filled.ArrowBack,
                contentDescription = "Back",
                tint = ZeroPalette.Text,
                modifier = Modifier.size(18.dp),
            )
            Text(
                text = "Back",
                style = MaterialTheme.typography.labelLarge,
                color = ZeroPalette.Text,
            )
        }
    }
}

@Composable
private fun BrowseChrome(
    tab: ZeroTab,
    blocked: Int,
    url: String,
    filters: SearchFilters?,
    onTab: (ZeroTab) -> Unit,
    onSearch: (String) -> Unit,
    onBack: () -> Unit,
    onClearSearch: () -> Unit,
    onReload: () -> Unit,
    onFilter: (String) -> Unit,
    onOpen: (Overlay) -> Unit,
) {
    // Which search the page under this bar is answering, if any. That is the
    // whole point of the bar: a results page is not the Home tab, and a header
    // that keeps saying "Home" is wrong. See `searchQueryOf`.
    val results = remember(url) { searchQueryOf(url) }

    var searching by remember { mutableStateOf(false) }
    var submitted by remember { mutableStateOf(false) }
    var query by remember { mutableStateOf("") }
    var filterSheet by remember { mutableStateOf(false) }
    val focus = remember { FocusRequester() }

    // Filters belong to the results page that reported them; leaving it or a
    // fresh report without them closes the sheet rather than showing stale rows.
    LaunchedEffect(filters) {
        if (filters == null) filterSheet = false
    }

    // A search that has been sent off owns the bar until the page answers it, so
    // the user's words stay put across the navigation instead of the header
    // falling back to the tab's name and looking as though nothing happened.
    LaunchedEffect(url) {
        if (submitted && searchQueryOf(url) != null) {
            submitted = false
            searching = false
            query = ""
        }
    }

    val send: (String) -> Unit = { words ->
        val wanted = words.trim()
        if (wanted.isNotEmpty()) {
            if (wanted == results) {
                // Already showing this search: there is no navigation to wait for.
                searching = false
                query = ""
            } else {
                submitted = true
                onSearch(wanted)
            }
        }
    }

    // Voice search, through the phone's own recogniser. It is a separate app that
    // owns the microphone, so nothing here records and no permission is asked
    // for — and a device with no recogniser simply does nothing.
    val voice = rememberLauncherForActivityResult(
        ActivityResultContracts.StartActivityForResult()
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK) {
            result.data?.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS)
                ?.firstOrNull()
                ?.takeIf { it.isNotBlank() }
                ?.let(send)
        }
    }
    val listen: () -> Unit = {
        runCatching {
            voice.launch(
                Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                    .putExtra(
                        RecognizerIntent.EXTRA_LANGUAGE_MODEL,
                        RecognizerIntent.LANGUAGE_MODEL_FREE_FORM,
                    )
                    .putExtra(RecognizerIntent.EXTRA_PROMPT, "Search YouTube")
            )
        }
        Unit
    }

    Column(Modifier.fillMaxSize()) {
        Row(
            modifier = Modifier.fillMaxWidth().height(Bars.Top).padding(start = 16.dp, end = 6.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            if (searching) {
                TextField(
                    value = query,
                    onValueChange = { query = it },
                    placeholder = { Text("Search YouTube", color = ZeroPalette.Dim) },
                    singleLine = true,
                    trailingIcon = if (query.isNotEmpty()) {
                        {
                            IconButton(
                                onClick = { query = "" },
                                modifier = Modifier.size(32.dp),
                            ) {
                                Icon(
                                    Icons.Filled.Close,
                                    contentDescription = "Clear search text",
                                    tint = ZeroPalette.Muted,
                                    modifier = Modifier.size(18.dp),
                                )
                            }
                        }
                    } else {
                        null
                    },
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    keyboardActions = KeyboardActions(onSearch = { send(query) }),
                    colors = TextFieldDefaults.colors(
                        focusedContainerColor = Color.Transparent,
                        unfocusedContainerColor = Color.Transparent,
                        focusedIndicatorColor = ZeroPalette.Accent,
                        unfocusedIndicatorColor = Color.Transparent,
                        focusedTextColor = ZeroPalette.Text,
                        unfocusedTextColor = ZeroPalette.Text,
                        cursorColor = ZeroPalette.Accent,
                    ),
                    modifier = Modifier.weight(1f).focusRequester(focus),
                )
                LaunchedEffect(Unit) { focus.requestFocus() }
                IconButton(onClick = { searching = false; submitted = false; query = "" }) {
                    Icon(Icons.Filled.Close, contentDescription = "Cancel", tint = ZeroPalette.Muted)
                }
            } else if (results != null) {
                // A results page carries the search back: the way out, the words
                // the page is answering, a way to say them aloud, and the menu.
                IconButton(onClick = onBack) {
                    Icon(
                        Icons.AutoMirrored.Filled.ArrowBack,
                        contentDescription = "Back",
                        tint = ZeroPalette.Text,
                    )
                }
                SearchField(
                    text = results,
                    onEdit = { query = results; searching = true },
                    onClear = onClearSearch,
                )
                IconButton(onClick = listen) {
                    Icon(
                        Icons.Filled.Mic,
                        contentDescription = "Voice search",
                        tint = ZeroPalette.Text,
                    )
                }
                if (filters != null) {
                    IconButton(onClick = { filterSheet = true }) {
                        Icon(
                            Icons.Filled.Tune,
                            contentDescription = "Search filters",
                            tint = if (filters.groups.any { g -> g.options.any { it.selected } }) {
                                ZeroPalette.Accent
                            } else {
                                ZeroPalette.Text
                            },
                        )
                    }
                }
                ChromeMenu(onOpen, onReload)
            } else {
                Text(
                    text = tab.label,
                    style = MaterialTheme.typography.headlineMedium,
                    color = ZeroPalette.Text,
                    modifier = Modifier.weight(1f),
                )
                if (blocked > 0) {
                    Pill(text = "$blocked blocked", tint = ZeroPalette.Good)
                    Spacer(Modifier.width(6.dp))
                }
                IconButton(onClick = onReload) {
                    Icon(Icons.Filled.Refresh, contentDescription = "Refresh", tint = ZeroPalette.Text)
                }
                IconButton(onClick = { searching = true }) {
                    Icon(Icons.Filled.Search, contentDescription = "Search", tint = ZeroPalette.Text)
                }
                ChromeMenu(onOpen, onReload)
            }
        }

        Spacer(Modifier.weight(1f))

        ZeroBottomBar(tab = tab, onTab = onTab)
    }

    if (filterSheet && filters != null) {
        SearchFilterSheet(
            filters = filters,
            onPick = { url ->
                filterSheet = false
                onFilter(url)
            },
            onDismiss = { filterSheet = false },
        )
    }
}

/**
 * The words a results page is answering, in the rounded field YouTube's own bar
 * draws: the text on the left, a clear X on the right.
 *
 * Tapping the words reopens the search with them in place; the X drops the
 * search altogether — the words, and the results they fetched.
 */
@Composable
private fun RowScope.SearchField(text: String, onEdit: () -> Unit, onClear: () -> Unit) {
    Row(
        modifier = Modifier
            .weight(1f)
            .height(40.dp)
            .clip(RoundedCornerShape(20.dp))
            .background(ZeroPalette.Raised)
            .clickable(onClick = onEdit)
            .padding(start = 16.dp, end = 2.dp),
        verticalAlignment = Alignment.CenterVertically,
    ) {
        Text(
            text = text,
            style = MaterialTheme.typography.bodyLarge,
            color = ZeroPalette.Text,
            maxLines = 1,
            overflow = TextOverflow.Ellipsis,
            modifier = Modifier.weight(1f),
        )
        IconButton(onClick = onClear, modifier = Modifier.size(32.dp)) {
            Icon(
                Icons.Filled.Close,
                contentDescription = "Clear search",
                tint = ZeroPalette.Muted,
                modifier = Modifier.size(18.dp),
            )
        }
    }
}

/** The overflow button, worn by both headers: it belongs to the shell, not the page. */
@Composable
private fun ChromeMenu(onOpen: (Overlay) -> Unit, onReload: () -> Unit) {
    var menu by remember { mutableStateOf(false) }
    Box {
        IconButton(onClick = { menu = true }) {
            Icon(Icons.Filled.MoreVert, contentDescription = "More", tint = ZeroPalette.Text)
        }
        // Anchored to the button, not to the bar: a menu that opened under the
        // app title would be pointing at the wrong thing.
        DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
            DropdownMenuItem(
                text = { Text("Refresh") },
                leadingIcon = { Icon(Icons.Filled.Refresh, null) },
                onClick = { menu = false; onReload() },
            )
            DropdownMenuItem(
                text = { Text("Downloads") },
                leadingIcon = { Icon(Icons.Filled.Download, null) },
                onClick = { menu = false; onOpen(Overlay.DOWNLOADS) },
            )
            DropdownMenuItem(
                text = { Text("About") },
                leadingIcon = { Icon(Icons.Filled.Info, null) },
                onClick = { menu = false; onOpen(Overlay.ABOUT) },
            )
        }
    }
}

/** The five-way bar. Two screens end in this: the feed and a channel. */
@Composable
private fun ZeroBottomBar(tab: ZeroTab, onTab: (ZeroTab) -> Unit) {
    Row(
        modifier = Modifier
            .fillMaxWidth()
            .height(Bars.Bottom)
            .background(ZeroPalette.Elevated)
            .padding(horizontal = 4.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.SpaceEvenly,
    ) {
        ZeroTab.entries.forEach { entry ->
            val selected = entry == tab
            Column(
                modifier = Modifier
                    .weight(1f)
                    .fillMaxSize()
                    .clickable { onTab(entry) },
                verticalArrangement = Arrangement.Center,
                horizontalAlignment = Alignment.CenterHorizontally,
            ) {
                Icon(
                    imageVector = entry.icon,
                    contentDescription = entry.label,
                    tint = if (selected) ZeroPalette.Accent else ZeroPalette.Dim,
                    modifier = Modifier.size(22.dp),
                )
                Spacer(Modifier.height(3.dp))
                Text(
                    text = entry.label,
                    style = MaterialTheme.typography.labelSmall,
                    color = if (selected) ZeroPalette.Accent else ZeroPalette.Dim,
                    fontWeight = if (selected) FontWeight.SemiBold else FontWeight.Medium,
                )
            }
        }
    }
}

/** The system share sheet, over the video's own URL. */
private fun shareVideo(context: Context, player: PlayerState) {
    val send = Intent(Intent.ACTION_SEND).apply {
        type = "text/plain"
        putExtra(Intent.EXTRA_SUBJECT, player.title)
        putExtra(Intent.EXTRA_TEXT, watchUrl(player.videoId))
    }
    context.startActivity(Intent.createChooser(send, "Share"))
}
