package dev.wetube.zero.ui

import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.pm.ActivityInfo
import androidx.activity.compose.BackHandler
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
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
import androidx.compose.material.icons.filled.Bolt
import androidx.compose.material.icons.filled.Check
import androidx.compose.material.icons.filled.Close
import androidx.compose.material.icons.filled.Download
import androidx.compose.material.icons.filled.GraphicEq
import androidx.compose.material.icons.filled.Home
import androidx.compose.material.icons.filled.Info
import androidx.compose.material.icons.filled.MoreVert
import androidx.compose.material.icons.filled.OpenInFull
import androidx.compose.material.icons.filled.Pause
import androidx.compose.material.icons.filled.Person
import androidx.compose.material.icons.filled.PlayArrow
import androidx.compose.material.icons.filled.Search
import androidx.compose.material.icons.filled.Settings
import androidx.compose.material.icons.filled.SkipNext
import androidx.compose.material.icons.filled.SkipPrevious
import androidx.compose.material.icons.filled.Subscriptions
import androidx.compose.material.icons.filled.VideoLibrary
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.IconButton
import androidx.compose.material3.MaterialTheme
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
import dev.wetube.zero.core.HOME_URL
import dev.wetube.zero.core.IncomingLink
import dev.wetube.zero.core.SHORTS_URL
import dev.wetube.zero.core.SUBS_URL
import dev.wetube.zero.core.LIBRARY_URL
import dev.wetube.zero.core.YOU_URL
import dev.wetube.zero.core.searchUrl
import dev.wetube.zero.core.shortsUrl
import dev.wetube.zero.core.watchUrl
import dev.wetube.zero.data.DownloadManager
import dev.wetube.zero.data.SettingsStore
import dev.wetube.zero.play.OfflinePlayer
import dev.wetube.zero.ui.settings.SettingsScreen
import dev.wetube.zero.ui.theme.ZeroPalette
import dev.wetube.zero.ui.watch.AudioScreen
import dev.wetube.zero.ui.watch.WatchOverlay
import dev.wetube.zero.web.AdBlocker
import dev.wetube.zero.web.ChannelInfo
import dev.wetube.zero.web.PageEvent
import dev.wetube.zero.web.PageMode
import dev.wetube.zero.web.PlayerState
import dev.wetube.zero.web.WebEngine
import kotlinx.coroutines.flow.StateFlow

/** The five things the bottom bar can show. Everything else is an overlay. */
enum class ZeroTab(val label: String, val icon: ImageVector, val url: String) {
    HOME("Home", Icons.Filled.Home, HOME_URL),
    SHORTS("Shorts", Icons.Filled.Bolt, SHORTS_URL),
    SUBS("Subscriptions", Icons.Filled.Subscriptions, SUBS_URL),
    LIBRARY("Library", Icons.Filled.VideoLibrary, LIBRARY_URL),
    YOU("You", Icons.Filled.Person, YOU_URL),
}

/** What the single WebView is currently being asked to be. */
private enum class Surface { BROWSE, CHANNEL, WATCH, FULLSCREEN, MINI, AUDIO }

/**
 * A page the WebView owns end to end, with no native chrome over it.
 *
 * These are the screens where YouTube's own UI is better than anything we would
 * draw — a vertical short, the comment sheet, the full detail page — so the job
 * of the native layer is one chevron and nothing else.
 */
private enum class PageScreen { SHORTS, COMMENTS, DETAILS }

/** A native screen drawn over a parked WebView. */
private enum class Overlay { SETTINGS, DOWNLOADS, ABOUT }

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
 * the `wz-channel` rules in wetubezero.js.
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
    adBlocker: AdBlocker,
    deepLinks: StateFlow<IncomingLink?>,
) {
    val app by settings.state.collectAsStateWithLifecycle()
    val player by engine.player.collectAsStateWithLifecycle()
    val blocked by engine.blocked.collectAsStateWithLifecycle()
    val skips by engine.skips.collectAsStateWithLifecycle()
    val dislikes by engine.dislikes.collectAsStateWithLifecycle()
    val related by engine.related.collectAsStateWithLifecycle()
    val channelPage by engine.channelPage.collectAsStateWithLifecycle()
    val saved by downloads.items.collectAsStateWithLifecycle()

    // The rail's images are known before the rail is: the moment the page
    // reports its list, the head of it is warmed in the background so opening
    // "Up next" paints from cache instead of downloading row by row.
    LaunchedEffect(related) {
        Thumbs.prefetch(related.map { it.thumbUrl })
    }

    val context = LocalContext.current
    val activity = context as? Activity

    var tab by rememberSaveable { mutableStateOf(ZeroTab.HOME) }
    var surface by rememberSaveable { mutableStateOf(Surface.BROWSE) }
    var overlay by rememberSaveable { mutableStateOf<Overlay?>(null) }
    var pageScreen by rememberSaveable { mutableStateOf<PageScreen?>(null) }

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
                if (engine.view.canGoBack()) engine.goBack() else engine.load(HOME_URL)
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
        if (engine.view.canGoBack()) {
            engine.goBack()
        } else {
            engine.setMode(PageMode.BROWSE)
            surface = Surface.BROWSE
            engine.load(HOME_URL)
        }
    }

    // Fullscreen means business: bars gone, and the window held to landscape.
    val immersive = surface == Surface.FULLSCREEN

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
        activity.requestedOrientation = if (immersive) {
            ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
        } else {
            ActivityInfo.SCREEN_ORIENTATION_UNSPECIFIED
        }
    }

    BackHandler {
        when {
            offlinePath != null -> offlinePath = null
            pageScreen != null -> leavePage()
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
            surface == Surface.WATCH -> {
                engine.setMode(PageMode.BROWSE)
                surface = Surface.BROWSE
                engine.goBack()
            }
            engine.view.canGoBack() -> engine.goBack()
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
        // `html.wz-watch #movie_player` in wetubezero.js): only the two
        // chrome-bearing surfaces inset by our bars, since those bars are the
        // only native pixels the feed must not sit under.
        val inset = Modifier.fillMaxSize().padding(top = Bars.Top, bottom = Bars.Bottom)
        val slot = when {
            // Parked, never detached: a saved file is playing and the page must
            // not lose the player it is holding behind us.
            overlay != null || offlinePath != null -> Modifier.fillMaxSize().alpha(0f)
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
            // the one screen the WebView must not be seen behind.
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

            overlay == Overlay.SETTINGS -> NativeScreen("Settings", { overlay = null }) {
                SettingsScreen(app, settings, downloads)
            }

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

            surface == Surface.CHANNEL -> ChannelChrome(
                channel = channelPage,
                tab = tab,
                onTab = { next ->
                    tab = next
                    engine.setMode(PageMode.BROWSE)
                    surface = Surface.BROWSE
                    engine.load(next.url)
                },
                onBack = leaveChannel,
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
                    onBack = {
                        engine.setMode(PageMode.BROWSE)
                        surface = Surface.BROWSE
                        engine.goBack()
                    },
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
                        // The page records its own player: there is no stream
                        // URL to mint for it, and nothing native to fetch.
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
                    onTab = { next ->
                        tab = next
                        overlay = null
                        engine.setMode(PageMode.BROWSE)
                        surface = Surface.BROWSE
                        engine.load(next.url)
                    },
                    onSearch = { query -> engine.load(searchUrl(query)) },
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
        if (overlay != null && offlinePath == null && player.hasVideo) {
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
    onSubscribe: () -> Unit,
) {
    Column(Modifier.fillMaxSize()) {
        Row(
            modifier = Modifier.fillMaxWidth().height(ChannelBars.Top).padding(start = 4.dp, end = 12.dp),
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
            )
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
    onTab: (ZeroTab) -> Unit,
    onSearch: (String) -> Unit,
    onOpen: (Overlay) -> Unit,
) {
    var menu by remember { mutableStateOf(false) }
    var searching by remember { mutableStateOf(false) }
    var query by remember { mutableStateOf("") }
    val focus = remember { FocusRequester() }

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
                    keyboardOptions = KeyboardOptions(imeAction = ImeAction.Search),
                    keyboardActions = KeyboardActions(onSearch = {
                        if (query.isNotBlank()) onSearch(query)
                        searching = false
                    }),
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
                IconButton(onClick = { searching = false; query = "" }) {
                    Icon(Icons.Filled.Close, contentDescription = "Cancel", tint = ZeroPalette.Muted)
                }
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
                IconButton(onClick = { searching = true }) {
                    Icon(Icons.Filled.Search, contentDescription = "Search", tint = ZeroPalette.Text)
                }
                Box {
                    IconButton(onClick = { menu = true }) {
                        Icon(Icons.Filled.MoreVert, contentDescription = "More", tint = ZeroPalette.Text)
                    }
                    // Anchored to the button, not to the bar: a menu that opened
                    // under the app title would be pointing at the wrong thing.
                    DropdownMenu(expanded = menu, onDismissRequest = { menu = false }) {
                        DropdownMenuItem(
                            text = { Text("Settings") },
                            leadingIcon = { Icon(Icons.Filled.Settings, null) },
                            onClick = { menu = false; onOpen(Overlay.SETTINGS) },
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
        }

        Spacer(Modifier.weight(1f))

        ZeroBottomBar(tab = tab, onTab = onTab)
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
