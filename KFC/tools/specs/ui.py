"""ui/ — the Compose chrome, the watch overlay and the native screens."""

from gen import edge, node, page

PAGES = {}

PAGES["ui_App"] = [
    page(
        "MainActivity.onCreate — startup and routing",
        meta="MainActivity.kt + ui/App.kt",
        h=1200,
        nodes=[
            node("s", "start", "MainActivity.onCreate", 40, 40, w=280),
            node(
                "p1",
                "proc",
                "enableEdgeToEdge()\nkeepScreenOn from settings\nrequest POST_NOTIFICATIONS (API 33+)",
                40,
                160,
                w=400,
                h=90,
            ),
            node("d1", "dec", "intent.action == ACTION_VIEW ?", 55, 310, w=340, h=110),
            node(
                "p2",
                "proc",
                "videoIdFromUrl(intent.data) →\nroute Watch(id) and tell the engine to load it",
                55,
                470,
                w=400,
                h=80,
            ),
            node(
                "p3",
                "proc",
                "startUrl = startPage setting:\nhome | subscriptions | library | shorts | you",
                55,
                610,
                w=400,
                h=80,
            ),
            node("p4", "proc", "engine.load(startUrl)", 55, 740, w=300, h=60),
            node(
                "p5",
                "proc",
                "setContent { ZeroTheme { ZeroRoot(engine, settings) } }",
                55,
                850,
                w=420,
                h=66,
            ),
            node("e", "end", "Browsing", 55, 970, w=180),
            node(
                "n1",
                "note",
                "The engine already exists — ZeroApp built it\n"
                "at process start. Compose adopts it, so an\n"
                "intent that arrives while audio is playing\n"
                "does not disturb playback.",
                560,
                160,
                w=340,
                h=120,
            ),
            node(
                "n2",
                "note",
                "getSystemService(\"autofill\") redirects to\n"
                "Zero.app: GeckoView is built on the\n"
                "Application context, so its AutofillManager\n"
                "owns the session. The Activity must share\n"
                "that manager for a provider's authentication\n"
                "result to reach the fill.",
                560,
                340,
                w=340,
                h=140,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES"),
            edge("d1", "p3", "NO"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "e"),
        ],
    ),
    page(
        "ZeroRoot — tabs and native screens",
        meta="ui/App.kt — five tabs, one permanently alive engine behind them",
        h=1200,
        nodes=[
            node("s", "start", "openTab(tab)", 40, 40, w=260),
            node("p0", "proc", "overlay = null\nengine.setMode(BROWSE)", 40, 150, w=320, h=66),
            node("d1", "dec", "tab == YOU ?", 55, 280, w=260, h=110),
            node(
                "p1",
                "proc",
                "surface = YOU\n"
                "engine.load(YOU_URL) only while the\n"
                "account is still unknown",
                520,
                260,
                w=400,
                h=100,
            ),
            node(
                "e1",
                "end",
                "The You screen — native, over the\nparked page",
                520,
                410,
                w=360,
            ),
            node(
                "p2",
                "proc",
                "surface = BROWSE\nengine.load(tab.url)",
                55,
                440,
                w=340,
                h=80,
            ),
            node("p3", "proc", "show the engine slot in the layout", 55, 570, w=350, h=60),
            node("e2", "end", "The web tab, shown", 55, 680, w=240),
            node(
                "n1",
                "note",
                "Hiding is a layout change, not a detach:\n"
                "the <video> element in the page keeps\n"
                "playing while the user reads the You\n"
                "tab — which is why opening it needs no\n"
                "reload once the account is known.",
                960,
                150,
                w=370,
                h=150,
            ),
            node(
                "n2",
                "note",
                "Tabs: Home · Shorts · Subscriptions ·\n"
                "Library · You. Settings lives on the You\n"
                "tab — YouTube's own You tab is the same\n"
                "screen as Library, ours is not. Refresh,\n"
                "Downloads and About stay behind the\n"
                "top-bar ⋮, so the bar never grows a\n"
                "sixth entry.",
                960,
                340,
                w=370,
                h=160,
            ),
            node(
                "n3",
                "note",
                "Overlay.ACCOUNTS is raised by the You\n"
                "screen's account card; the old\n"
                "Overlay.SETTINGS no longer exists.",
                960,
                540,
                w=370,
                h=100,
            ),
        ],
        edges=[
            edge("s", "p0"),
            edge("p0", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p1", "e1"),
            edge("p2", "p3"),
            edge("p3", "e2"),
        ],
    ),
    page(
        "Overlay.ACCOUNTS — Google's own chooser, read and touched",
        meta="ui/App.kt + web/WebEngine.kt — the rows come off the page, the switch is a real touch",
        h=1300,
        nodes=[
            node("s", "start", "the You screen's account card is tapped", 40, 40, w=400),
            node(
                "p1",
                "proc",
                "overlay = ACCOUNTS\naccountsSignIn = false\nengine.load(ACCOUNT_CHOOSER_URL)",
                40,
                160,
                w=440,
                h=100,
            ),
            node(
                "p2",
                "proc",
                "the page reads its own DOM and posts\naccounts(rows): email · name · avatar ·\ncentre · cssWidth",
                40,
                300,
                w=440,
                h=110,
            ),
            node("d1", "dec", "a row is tapped ?", 55, 450, w=270, h=110),
            node(
                "p3",
                "proc",
                "engine.tapAt(x, y, cssWidth)\n"
                "a REAL touch, scaled by\n"
                "view.width / cssWidth",
                600,
                440,
                w=380,
                h=100,
            ),
            node(
                "p4",
                "proc",
                "Google runs its own setosid POST and\nreturns with authuser=N (row 0 returns\nwithout it)",
                600,
                580,
                w=380,
                h=90,
            ),
            node(
                "e1",
                "end",
                "YouTube loads: noteAuthUser() persists the\nchosen index; ready closes the overlay and\nreloads /feed/you?authuser=N",
                600,
                710,
                w=420,
                h=70,
            ),
            node("d2", "dec", "“Add account” is tapped ?", 55, 610, w=300, h=110),
            node(
                "p5",
                "proc",
                "accountsSignIn = true\nengine.load(ADD_ACCOUNT_URL)",
                40,
                770,
                w=420,
                h=90,
            ),
            node(
                "e2",
                "end",
                "Google's own sign-in form,\nunder our top bar",
                40,
                900,
                w=340,
            ),
            node("d3", "dec", "close X / Back ?", 55, 950, w=270, h=110),
            node(
                "p6",
                "proc",
                "closeAccounts()\noverlay = null, accountsSignIn = false\nand leave Google's page when surface == YOU",
                40,
                1100,
                w=460,
                h=100,
            ),
            node("e3", "end", "Back on the You screen", 40, 1230, w=280),
            node("e4", "end", "The list waits", 600, 1230, w=240),
            node("n1", "note", "The chooser is server-rendered, so it is\nthe one thing that knows the accounts for\ncertain. CookieManager could be scraped,\nbut Google rotates __Secure-1PSIDTS every\nfew minutes and the engine keeps part of the\naccount state outside the jar.", 1080, 150, w=440, h=170),
            node("n2", "note", "There is no current-account marker in the\nchooser's DOM. The tick is decided by\nmatching the row's name and email against\nthe identity the /feed/you page reported.", 1080, 360, w=440, h=130),
            node("n3", "note", "Everything stays in the single session:\nno cookie editing, no Profile swap, no\nrebuild — so an account can be switched\nwithout playback being interrupted and\nwithout the one-never-detached-view rule\nbeing broken.", 1080, 530, w=440, h=170),
            node("n4", "note", "Google's form is the only place to type\ncredentials, so sign-in is its page under\nour bar. cmd() answers '' while the page\nis Google's, so no wz-* class and no\nplayer command can land on the form.", 1080, 740, w=440, h=160),
            node("n5", "note", "After the pick, noteAuthUser() reads authuser=N\n(or its absence for row 0) and persists\nAppSettings.authUser. Every later host load restores\nthe index; withAccount(), the History patch and the\nonLoadRequest pin keep it on page-started\nnavigations too.", 1080, 930, w=440, h=180),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "p3", "YES"),
            edge("p3", "p4"),
            edge("p4", "e1"),
            edge("d1", "d2", "NO"),
            edge("d2", "p5", "YES"),
            edge("p5", "e2"),
            edge("d2", "d3", "NO"),
            edge("d3", "p6", "YES"),
            edge("p6", "e3"),
            edge("d3", "e4", "NO"),
            edge("e4", "d1", "", dashed=True),
        ],
    ),
    page(
        "toggleGuest() — guest is a cookie door, not a second session",
        meta="ui/App.kt + web/WebEngine.kt — guest flips the cookie rule; the shell reloads Home",
        h=850,
        nodes=[
            node("s", "start", "guest row tapped in Accounts / You", 40, 40, w=420),
            node(
                "p1",
                "proc",
                "next = !guest\n"
                "engine.setGuest(next)\n"
                "// _guest StateFlow + settings.guest\n"
                "// cookie rule: guest ACCEPT_NONE /\n"
                "// signed in ACCEPT_ALL",
                40,
                160,
                w=480,
                h=130,
            ),
            node(
                "p2",
                "proc",
                "overlay = null\n"
                "accountsSignIn = false\n"
                "tab = ZeroTab.HOME\n"
                "pageScreen = null\n"
                "surface = Surface.BROWSE",
                40,
                330,
                w=440,
                h=130,
            ),
            node(
                "p3",
                "proc",
                "engine.load(HOME_URL)\n"
                "// guest -> no authuser, signed out\n"
                "// signed in -> accountUrl restores authUser",
                40,
                500,
                w=480,
                h=90,
            ),
            node("e", "end", "Home reloaded under the new cookie rule", 40, 650, w=460),
            node(
                "n1",
                "note",
                "The single engine session is kept; setGuest()\n"
                "only flips GeckoView's cookie behavior and does\n"
                "not navigate. The shell reloads Home because the\n"
                "page on screen was fetched under the other one.",
                620,
                150,
                w=460,
                h=160,
            ),
            node(
                "n2",
                "note",
                "No cookies are deleted, no Profile is swapped, and\n"
                "the view is never detached. A restart keeps guest\n"
                "because settings.guest is persisted, and leaving\n"
                "guest restores the personal feed and account.",
                620,
                350,
                w=460,
                h=160,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
]

PAGES["ui_App"] += [
    page(
        "Surface.CHANNEL — a channel is not a video",
        meta="ui/App.kt — the kind event that raises the channel screen, and how it stands down",
        h=1000,
        nodes=[
            node("s", "start", "PageEvent.Kind(kind)", 40, 40, w=320),
            node("d1", "dec", 'kind == "channel" ?', 55, 150, w=280, h=110),
            node(
                "p1",
                "proc",
                "pageScreen = null\nengine.setMode(BROWSE)\nsurface = CHANNEL",
                480,
                150,
                w=330,
                h=90,
            ),
            node("e1", "end", "Native channel chrome", 480, 280, w=280),
            node("d2", "dec", "surface == CHANNEL ?", 55, 350, w=300, h=110),
            node("e2", "end", "not ours to handle", 480, 420, w=240),
            node("d3", "dec", "the kind the page now reports ?", 55, 510, w=340, h=110),
            node(
                "p2",
                "proc",
                '"watch"  -> mode WATCH,   surface WATCH\n'
                '"shorts" -> mode BROWSE,  pageScreen SHORTS,\n'
                '            surface BROWSE\n'
                '"browse" -> mode BROWSE,  surface BROWSE\n'
                "// the page names where the back step landed",
                500,
                500,
                w=470,
                h=140,
            ),
            node("e3", "end", "The screen beneath the channel", 500, 690, w=340),
            node(
                "n1",
                "note",
                "WATCH is left by Video / CommentsClosed / Expand /\n"
                "Back, never by a kind tick: a document mid-load\n"
                "reports `browse` for a moment, and that used to take\n"
                "the watch screen down under a video still playing.",
                1000,
                150,
                w=440,
                h=150,
            ),
            node(
                "n2",
                "note",
                "leaveChannel (Back) is a history step, not a fixed\n"
                "screen: the user may have arrived from the feed, a\n"
                "video or a Short, and the page's next kind tick says\n"
                "which of those it is now on — so it only ever has to\n"
                "go back. No history -> BROWSE + HOME_URL.",
                1000,
                330,
                w=440,
                h=170,
            ),
            node(
                "n3",
                "note",
                "Every control on ChannelChrome (the subscribe pill,\n"
                "the video grid) is the page's own, tapped for real\n"
                "through engine.tap — see WebEngine.tap.",
                1000,
                520,
                w=440,
                h=140,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "d2", "NO"),
            edge("p1", "e1"),
            edge("d2", "e2", "NO"),
            edge("d2", "d3", "YES"),
            edge("d3", "p2", "watch | shorts | browse"),
            edge("p2", "e3"),
        ],
    ),
    page(
        "ChannelChrome / ZeroBottomBar — native chrome over the channel page",
        meta="ui/App.kt — back bar, header, subscribe, and the shared five-way bar",
        h=900,
        nodes=[
            node("s", "start", "ChannelChrome(channel, tab, onTab, onBack, onReload, onSubscribe)", 40, 40, w=760),
            node(
                "p1",
                "proc",
                "Top row (ChannelBars.Top)\n"
                "  Back IconButton -> onBack\n"
                "  channel.name, titleMedium, ellipsis\n"
                "  Refresh IconButton -> onReload\n"
                "  // engine.reload(): native GeckoSession reload",
                40,
                160,
                w=520,
                h=130,
            ),
            node(
                "p2",
                "proc",
                "Head row (ChannelBars.Head)\n"
                "  Thumb(channel.avatar, 40dp circle)\n"
                "  handle, titleSmall\n"
                "  meta = join(subscribers, videos, ' · ')\n"
                "  SubscribePill(subscribed, onClick = onSubscribe)",
                40,
                300,
                w=520,
                h=140,
            ),
            node("p3", "proc", "Spacer(weight 1f)", 40, 480, w=280, h=50),
            node(
                "p4",
                "proc",
                "ZeroBottomBar(tab, onTab)\n"
                "ZeroTab.entries -> five equal cells\n"
                "  icon + label, accent when selected",
                40,
                570,
                w=460,
                h=90,
            ),
            node("e", "end", "Channel and feed share one bar", 40, 710, w=340),
            node(
                "n1",
                "note",
                "The header is filled from the page's own header\n"
                "(channelPageInfo) — the mobile channel page states\n"
                "its size and no subscriber count, so whatever it does\n"
                "give is joined rather than assumed.",
                620,
                300,
                w=450,
                h=140,
            ),
            node(
                "n2",
                "note",
                "onSubscribe and every grid tap go through engine.tap,\n"
                "which dispatches a real touch because YouTube refuses\n"
                "a JavaScript click.",
                620,
                480,
                w=450,
                h=120,
            ),
            node(
                "n3",
                "note",
                "Two screens end in ZeroBottomBar — the feed and a\n"
                "channel — which is why this one bar is shared rather\n"
                "than redrawn per screen.",
                620,
                630,
                w=450,
                h=120,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "e"),
        ],
    ),
    page(
        "PageBackButton — one floating way out of a handed-over page",
        meta="ui/App.kt — the only native affordance over a page that looks like YouTube's own",
        h=900,
        nodes=[
            node("s", "start", "PageBackButton(onClick, topLeft)", 40, 40, w=460),
            node("d1", "dec", "topLeft ?", 55, 160, w=220, h=110),
            node(
                "p1",
                "proc",
                "over a Short\n"
                "fill  = Canvas @ 34% (a dim wash)\n"
                "edge  = Text @ 20% (a hairline)\n"
                "align = TopStart, padding 14dp",
                460,
                140,
                w=440,
                h=110,
            ),
            node(
                "p2",
                "proc",
                "over a handed-over page\n"
                "fill  = Raised @ 92% (solid)\n"
                "edge  = Transparent\n"
                "align = BottomStart, padding 14dp",
                460,
                290,
                w=440,
                h=110,
            ),
            node(
                "p3",
                "proc",
                'Row: ArrowBack (18dp) + "Back"\n'
                "clip 999dp, border, clickable(onClick)",
                40,
                450,
                w=460,
                h=90,
            ),
            node("e", "end", "One pill, two corners", 40, 590, w=280),
            node(
                "n1",
                "note",
                "Over a Short the pill lies on live picture, so the frame\n"
                "keeps showing through: a dim wash reads on a bright\n"
                "frame and the hairline keeps the edge — and so the\n"
                "label — findable on a dark one. The handed-over pages\n"
                "are ours to paint, so they keep the solid fill.",
                620,
                450,
                w=450,
                h=180,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES — Shorts"),
            edge("d1", "p2", "NO — comments / details"),
            edge("p1", "p3"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
    page(
        "shareVideo(context, player) — the native share sheet",
        meta="ui/App.kt — shared as the video's own URL, not through the page",
        h=720,
        nodes=[
            node("s", "start", "shareVideo(context, player)", 40, 40, w=420),
            node("d1", "dec", "player.videoId not empty ?", 55, 160, w=340, h=120),
            node("e0", "end", "nothing to share", 520, 180, w=240),
            node(
                "p1",
                "proc",
                "Intent(ACTION_SEND), type text/plain\n"
                "EXTRA_SUBJECT = player.title\n"
                "EXTRA_TEXT    = watchUrl(player.videoId)",
                40,
                330,
                w=470,
                h=90,
            ),
            node(
                "p2",
                "proc",
                'startActivity(Intent.createChooser(send, "Share"))',
                40,
                470,
                w=430,
                h=60,
            ),
            node("e", "end", "The system sheet", 40, 580, w=220),
            node(
                "n1",
                "note",
                "Sharing is ours, not the page's: the desktop share\n"
                "sheet is not what a phone user expects, and watchUrl\n"
                "gives the canonical URL whatever page we are on.",
                620,
                330,
                w=450,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "p2"),
            edge("p2", "e"),
        ],
    ),
    page(
        "fullscreen orientation — follows the picture, and the rotate button overrules it",
        meta="ui/App.kt — the fullscreen state in ZeroRoot; the button itself is WatchOverlay's",
        h=1000,
        nodes=[
            node(
                "s",
                "start",
                "surface == Surface.FULLSCREEN\nvar rotatePortrait: Boolean? = null   // null = follow the picture",
                40,
                40,
                w=620,
                h=64,
            ),
            node(
                "p1",
                "proc",
                "portraitNow = rotatePortrait ?: player.portraitVideo\n"
                "// the frame's own aspect, until the button says otherwise",
                40,
                170,
                w=520,
                h=76,
            ),
            node(
                "e1",
                "proc",
                "LaunchedEffect(player.videoId, immersive)\n"
                "rotatePortrait = null\n"
                "// another video, or entering/leaving fullscreen,\n"
                "// goes back to following the picture",
                40,
                300,
                w=460,
                h=110,
            ),
            node(
                "e2",
                "proc",
                "LaunchedEffect(immersive)\n"
                "engine.setFullscreen(immersive)\n"
                "// the page opens #movie_player to 100vw x 100vh (wz-full);\n"
                "// only the fit inside is ours, the box is never sized by us\n"
                "LaunchedEffect(player.adPlaying, app.adAutoSkip)\n"
                "engine.tap(\"ad-skip\") every 700 ms while an ad is up",
                40,
                460,
                w=560,
                h=150,
            ),
            node(
                "d1",
                "dec",
                "LaunchedEffect(immersive, portraitNow, activity)\nimmersive ?",
                420,
                630,
                w=420,
                h=130,
            ),
            node(
                "p2",
                "proc",
                "controller.show(systemBars())\n"
                "requestedOrientation = SCREEN_ORIENTATION_UNSPECIFIED\n"
                "// inline: the 16:9 strip, and the phone keeps its own shape",
                880,
                520,
                w=520,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "controller.hide(systemBars())\n"
                "behaviour = SHOW_TRANSIENT_BARS_BY_SWIPE\n"
                "requestedOrientation =\n"
                "  portraitNow ? SENSOR_PORTRAIT : SENSOR_LANDSCAPE\n"
                "// SENSOR_*: the choice is upright or sideways, the hand\n"
                "// still decides which; never SENSOR_LANDSCAPE outright",
                880,
                700,
                w=560,
                h=150,
            ),
            node("e", "end", "the window is the shape of the picture", 40, 660, w=380),
            node(
                "n1",
                "note",
                "A portrait video used to land in the fixed landscape\n"
                "fullscreen and get black pillars down both sides.\n"
                "Following the frame fixes it, and the rotate button\n"
                "is the overrule for a video the aspect does not\n"
                "describe honestly.",
                1490,
                520,
                w=440,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "e1"),
            edge("e1", "e2"),
            edge("e2", "d1"),
            edge("d1", "p2", "NO — inline"),
            edge("d1", "p3", "YES — fullscreen"),
            edge("p2", "e"),
            edge("p3", "e"),
        ],
    ),
]

PAGES["ui_WatchOverlay"] = [
    page(
        "WatchOverlay — the four modes",
        meta="ui/watch/WatchOverlay.kt — our player controls over the real video rect",
        h=1100,
        nodes=[
            node("s", "start", "state.mode", 40, 40, w=200),
            node("d1", "dec", "mode ?", 55, 160, w=200, h=110),
            node(
                "p1",
                "proc",
                "INLINE\ncontrols pinned under the video box;\npage in .wz-watch",
                470,
                120,
                w=330,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "FULLSCREEN\nchrome hidden, keepScreenOn, page\n.wz-watch, orientation unlocked",
                470,
                230,
                w=330,
                h=80,
            ),
            node(
                "p3",
                "proc",
                "MINI\n180x101 card, bottom-right, draggable;\nthe view sized to the card; page .wz-mini",
                470,
                340,
                w=350,
                h=80,
            ),
            node(
                "p4",
                "proc",
                "AUDIO\nno video surface, scrubber + title only;\npage .wz-audio",
                470,
                450,
                w=340,
                h=80,
            ),
            node(
                "p5",
                "proc",
                "all four share one control set:\nplay · seek · speed · quality · captions ·\nchapters · queue · dislike · SponsorBlock",
                470,
                570,
                w=380,
                h=90,
            ),
            node("e", "end", "One engine, four costumes", 470, 700, w=280),
            node(
                "n1",
                "note",
                "Never recreated, only resized and\n"
                "reclassed, so the video playing in MINI is\n"
                "literally the same element that was\n"
                "playing in FULLSCREEN a second earlier.",
                900,
                160,
                w=340,
                h=120,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "INLINE"),
            edge("d1", "p2", "FULLSCREEN"),
            edge("d1", "p3", "MINI"),
            edge("d1", "p4", "AUDIO"),
            edge("p1", "p5"),
            edge("p2", "p5"),
            edge("p3", "p5"),
            edge("p4", "p5"),
            edge("p5", "e"),
        ],
    ),
    page(
        "WatchOverlay — gestures",
        meta="ui/watch/WatchOverlay.kt + ui/Gestures.kt",
        h=1050,
        nodes=[
            node("s", "start", "pointer event", 40, 40, w=200),
            node("d1", "dec", "long-press held ?", 55, 160, w=250, h=110),
            node(
                "p1",
                "proc",
                "command(\"speed\", 2.0)\nhaptic tick; show the 2x badge",
                450,
                130,
                w=330,
                h=80,
            ),
            node("d2", "dec", "finger released ?", 515, 260, w=250, h=110),
            node(
                "p2",
                "proc",
                "command(\"speed\", settings.playbackSpeed)\nhide the badge",
                450,
                410,
                w=340,
                h=80,
            ),
            node("e1", "end", "Speed restored", 450, 530, w=220),
            node("d3", "dec", "double-tap ?", 55, 380, w=220, h=110),
            node(
                "p3",
                "proc",
                "left edge: command(\"seekBy\", \"-10\")\nright edge: command(\"seekBy\", \"10\")\n"
                "centre: command(\"playPause\")\n"
                "// page adds the delta to its own currentTime and clamps",
                450,
                620,
                w=370,
                h=100,
            ),
            node("e2", "end", "No gesture", 55, 560, w=180),
            node(
                "n1",
                "note",
                "Hold-to-2x and double-tap-to-seek are\n"
                "ported from the wetube app so the muscle\n"
                "memory still works; both are settings-\n"
                "gated (holdToSpeed).",
                900,
                130,
                w=340,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "d3", "NO"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES"),
            edge("d2", "p1", "NO — keep 2x"),
            edge("p2", "e1"),
            edge("d3", "p3", "YES"),
            edge("d3", "e2", "NO"),
        ],
    ),
]

PAGES["ui_WatchOverlay"] += [
    page(
        "the channel row — who made it, and the subscribe pill",
        meta="ui/watch/WatchOverlay.kt — every control here is the page's own, tapped for real",
        h=900,
        nodes=[
            node("s", "start", "Row(Modifier.fillMaxWidth().padding(top = 12.dp))", 40, 40, w=560),
            node(
                "p1",
                "proc",
                "avatar  Box 38dp circle, Raised, clickable(onChannel)\n"
                "        Thumb(owner.avatar) or Person icon",
                40,
                160,
                w=480,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "name    owner?.name | player.channel | \"Channel\"\n"
                "        titleSmall, clickable(onChannel)\n"
                "subs    \"<subscribers> subscribers\", labelSmall",
                40,
                290,
                w=480,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "SubscribePill(subscribed = owner?.subscribed == true, onSubscribe)",
                40,
                430,
                w=480,
                h=60,
            ),
            node("e", "end", "onChannel / onSubscribe -> engine.tap", 40, 540, w=400),
            node(
                "n1",
                "note",
                "Nothing here is state we invented: the avatar, the\n"
                "name and the subscribed flag arrive from the page\n"
                "over the video event, and a tap goes back as a real\n"
                "touch (WebEngine.tap) because YouTube refuses a\n"
                "JavaScript click on its own subscribe control.",
                600,
                160,
                w=450,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
    page(
        "MutedAction — one icon action, tinted to say whether it is on",
        meta="ui/watch/WatchOverlay.kt — like / dislike / share, and the count that replaces a label",
        h=800,
        nodes=[
            node("s", "start", "MutedAction(icon, label, active, onClick)", 40, 40, w=520),
            node(
                "p1",
                "proc",
                "Row  clip RoundedCornerShape(999dp)\n"
                "     clickable(onClick)\n"
                "     padding(horizontal = 10dp, vertical = 8dp)\n"
                "  Icon(icon, contentDescription = label)\n"
                "  if (!label.isNullOrEmpty()) Text(label, padding start 6dp)",
                40,
                160,
                w=560,
                h=140,
            ),
            node("d1", "dec", "active ?", 55, 360, w=200, h=110),
            node("p2", "proc", "tint = Accent   (liked / disliked)", 470, 340, w=350, h=60),
            node("p3", "proc", "tint = Muted    (idle)", 470, 440, w=350, h=60),
            node("e", "end", "One shape, three uses", 55, 530, w=310),
            node(
                "n1",
                "note",
                "The count is the label: a like with 4.7K prints it,\n"
                "an idle one prints \"Like\" — the caller decides, and\n"
                "the shape never changes. Dislike carries no label at\n"
                "all (label = null), so only the icon is drawn.",
                600,
                360,
                w=450,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES"),
            edge("d1", "p3", "NO"),
            edge("p2", "e"),
            edge("p3", "e"),
        ],
    ),
    page(
        "the rotate button — ImmersiveTransport's manual overrule",
        meta="ui/watch/WatchOverlay.kt — fullscreen-only, left of the minimise button",
        h=800,
        nodes=[
            node(
                "s",
                "start",
                "ImmersiveTransport(onRotate, rotatePortrait)",
                40,
                40,
                w=460,
            ),
            node(
                "p1",
                "proc",
                "Row: Back | Spacer(weight 1f) | Rotate | Minimise | Fullscreen | Settings\n"
                "// the row's own layout; the gear opens PlayerSheet",
                40,
                160,
                w=620,
                h=90,
            ),
            node("d1", "dec", "rotatePortrait ?", 55, 320, w=280, h=116),
            node(
                "p2",
                "proc",
                "Icons.Filled.ScreenRotation\n"
                'contentDescription = "Rotate to portrait"\n'
                "// the icon points where the press will send it",
                520,
                300,
                w=440,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "Icons.Filled.ScreenLockLandscape\n"
                'contentDescription = "Rotate to landscape"',
                520,
                440,
                w=440,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "onClick -> onRotate()\n"
                "// ZeroRoot: rotatePortrait = !portraitNow\n"
                "// one press flips it, a second press visibly flips it back",
                40,
                480,
                w=440,
                h=110,
            ),
            node("e", "end", "The window lies the other way", 40, 680, w=320),
            node(
                "n1",
                "note",
                "Only drawn in fullscreen: that is the one surface whose\n"
                "shape is ours to choose, and the position — to the left\n"
                "of the minimise button — is where the user asked for it.",
                1000,
                300,
                w=440,
                h=140,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES — portrait now"),
            edge("d1", "p3", "NO — landscape now"),
            edge("p2", "p4"),
            edge("p3", "p4"),
            edge("p4", "e"),
        ],
    ),
    page(
        "Up next — full-width cards",
        meta="ui/watch/WatchOverlay.kt — YouTube mobile's vertical card shape, not compact thumbnail-left rows",
        h=900,
        nodes=[
            node("s", "start", "UpNext(items, onOpen)", 40, 40, w=280),
            node(
                "p1",
                "proc",
                "LazyColumn on Canvas background\n"
                "header: 'Up next' (titleMedium)\n"
                "key = videoId",
                40,
                150,
                w=420,
                h=90,
            ),
            node(
                "p2",
                "proc",
                "per card, clickable -> onOpen(videoId):\n"
                "  Box fillMaxWidth aspectRatio 16:9, Raised\n"
                "  Thumb(hq720, hqdefault fallback)\n"
                "  duration pill bottom-end (Scrim)",
                40,
                290,
                w=500,
                h=120,
            ),
            node(
                "p3",
                "proc",
                "under the picture, padding 16dp:\n"
                "  title   titleMedium, max 2 lines\n"
                "  channel · meta  bodyMedium, Muted, max 2 lines",
                40,
                460,
                w=500,
                h=100,
            ),
            node("e", "end", "a big thumbnail with title and byline below", 40, 610, w=460),
            node(
                "n1",
                "note",
                "Matches the original YouTube phone layout: the\n"
                "picture is full-width and the text sits beneath it.\n"
                "The page's own rail is hidden in WATCH; these cards\n"
                "are the native replacement.",
                640,
                290,
                w=380,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
    page(
        "WatchPanel — title and the views · age line",
        meta="ui/watch/WatchOverlay.kt — YouTube's own watch page puts views and upload age right under the title",
        h=780,
        nodes=[
            node("s", "start", "WatchPanel(title, player, dislikes, blocked, skips)", 40, 40, w=520),
            node(
                "p1",
                "proc",
                "title  player.title.ifBlank { '…' }\n"
                "       titleMedium, max 2 lines",
                40,
                160,
                w=480,
                h=70,
            ),
            node(
                "p2",
                "proc",
                "meta = buildList {\n"
                "  player.views  player.age   // from videoMeta()\n"
                "  showDislikes && dislikes > 0 -> '<n> dislikes'\n"
                "  blocked > 0 -> '<n> blocked'\n"
                "  skips > 0 -> '<n> skipped' }",
                40,
                290,
                w=540,
                h=120,
            ),
            node(
                "d1",
                "dec",
                "meta.isNotEmpty() ?",
                70,
                470,
                w=260,
                h=116,
            ),
            node(
                "p3",
                "proc",
                "Text(meta.joinToString('  ·  '))\n"
                "labelMedium, Dim, max 1 line",
                480,
                460,
                w=380,
                h=80,
            ),
            node("e", "end", "then the channel row, actions and chips", 40, 640, w=440),
            node(
                "n1",
                "note",
                "Subscribers moved off this line: the channel row\n"
                "directly beneath already prints them. Views and\n"
                "age lead, matching the phone app's byline.",
                720,
                250,
                w=380,
                h=110,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "p3", "YES"),
            edge("d1", "e", "NO"),
            edge("p3", "e"),
        ],
    ),
]

PAGES["ui_Screens"] = [
    page(
        "SettingsScreen — groups",
        meta="ui/settings/SettingsScreen.kt — native, not a web page",
        h=1000,
        nodes=[
            node("s", "start", "SettingsScreen(app, settings, downloads)", 40, 40, w=420),
            node("p1", "proc", 'observe settingsStore.state (Compose)', 40, 170, w=340, h=60),
            node(
                "d1",
                "dec",
                "which group ?",
                55,
                280,
                w=240,
                h=110,
            ),
            node(
                "p1g",
                "group",
                "Playback\naudio only · background playback\naudio-only in background\ndefault speed · quality\ncaptions + translate",
                460,
                130,
                w=360,
                h=140,
            ),
            node(
                "p2g",
                "group",
                "Content\nskip sponsor segments (8 categories)\nshow dislike count · hide Shorts\nshow mature content",
                460,
                300,
                w=360,
                h=130,
            ),
            node(
                "p3g",
                "group",
                "Privacy\nblock requests · auto-skip ads\n(no trackers, no analytics)",
                460,
                460,
                w=360,
                h=110,
            ),
            node(
                "p4g",
                "group",
                "Shell\ntheme / premium chrome · hold to 2x\nkeep screen on · start page",
                460,
                600,
                w=360,
                h=110,
            ),
            node(
                "p5g",
                "group",
                "Downloads\ndownload budget · folder · clear cache",
                460,
                740,
                w=360,
                h=100,
            ),
            node(
                "p6",
                "proc",
                "about + credits + backup/restore\n(export the SharedPreferences to JSON)",
                460,
                870,
                w=380,
                h=80,
            ),
            node("e", "end", "Every change → SettingsStore.update", 460, 990, w=330),
            node(
                "n1",
                "note",
                "A group is a SettingGroup with a title, a\n"
                "list of rows and an optional footer; rows\n"
                "are switches, sliders, choice chips or a\n"
                "navigation row. Adding a setting is one\n"
                "line of data, not a new screen.",
                870,
                130,
                w=340,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p1g", "playback"),
            edge("d1", "p2g", "content"),
            edge("d1", "p3g", "privacy"),
            edge("d1", "p4g", "shell"),
            edge("d1", "p5g", "downloads"),
            edge("d1", "p6", "about"),
            edge("p1g", "e"),
            edge("p2g", "e"),
            edge("p3g", "e"),
            edge("p4g", "e"),
            edge("p5g", "e"),
            edge("p6", "e"),
        ],
    ),
    page(
        "Native screen registry",
        meta="ui/ — what is ours and what the page still draws",
        h=900,
        nodes=[
            node("s", "start", "ZeroRoot", 40, 40, w=180),
            node("g1", "group", "Native, fully ours\nTop bar · bottom nav\nWatch overlay · mini player\nYou tab + settings · accounts\nSearch · Downloads · About", 40, 160, w=380, h=150),
            node("g2", "group", "Page, restyled by zero.css\nFeeds (Home/Subs/Library/Shorts)\nChannel · playlist · comments\nGoogle's chooser and sign-in form", 40, 360, w=380, h=150),
            node("g3", "group", "Bridge\n__wz.cmd() native → page\npost() page → native (WebExtension)", 40, 520, w=380, h=110),
            node(
                "n1",
                "note",
                "The split is deliberate: anything that is a\n"
                "decision or a control is native; anything\n"
                "that is a list of rows YouTube already\n"
                "knows how to build stays in the page, just\n"
                "restyled — so a YouTube redesign costs us\n"
                "CSS, not a rewrite.",
                480,
                160,
                w=380,
                h=170,
            ),
        ],
        edges=[
            edge("s", "g1", "", dashed=True),
            edge("s", "g2", "", dashed=True),
            edge("s", "g3", "", dashed=True),
        ],
    ),
]

# --------------------------------------------------------------- application

PAGES["ui_ZeroApp"] = [
    page(
        "Zero — process-wide singletons",
        meta="ZeroApp.kt — the engine is created here, not in an Activity",
        h=900,
        nodes=[
            node("s", "start", "ZeroApp.onCreate()", 40, 40, w=280),
            node("p1", "proc", "super.onCreate()\nZero.init(this)", 40, 160, w=300, h=70),
            node(
                "g1",
                "group",
                "object Zero — all lazy, all main thread\n"
                "app            the Application, set by init()\n"
                "settings       SettingsStore(app)\n"
                "sponsorBlock   SponsorBlock()\n"
                "dislike        ReturnYouTubeDislike()\n"
                "http           StreamResolver.defaultClient()\n"
                "streams        StreamResolver(http)\n"
                "downloads      DownloadManager(app, settings)\n"
                "offline        OfflinePlayer(app)\n"
                "engine         WebEngine(app, settings,\n"
                "                 sponsorBlock, dislike, streams,\n"
                "                 http, downloads)",
                40,
                300,
                w=450,
                h=250,
            ),
            node(
                "p2",
                "proc",
                "val started: Boolean get() = ::app.isInitialized\n// true once init() has run",
                40,
                600,
                w=400,
                h=70,
            ),
            node("e", "end", "Process kept, app usable", 40, 720, w=260),
            node(
                "n1",
                "note",
                "The engine belongs to the process, not to an\n"
                "Activity: a foreground playback service can\n"
                "outlive every Activity, and an engine an\n"
                "Activity owned would be torn down with it,\n"
                "taking the audio along.",
                540,
                300,
                w=380,
                h=150,
            ),
            node(
                "n2",
                "note",
                "One OkHttp client is shared by the resolver\n"
                "and the fallback player, so a connection\n"
                "opened while the video was on screen is\n"
                "still there when the notification is tapped.",
                540,
                490,
                w=380,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "g1", "first touch of each singleton"),
            edge("g1", "p2", "on demand"),
            edge("p2", "e"),
        ],
    ),
]

# ------------------------------------------------------------------ ui/*.kt

PAGES["ui_Common"] = [
    page(
        "ui/Common.kt — the shapes every screen is built from",
        meta="ui/Common.kt — a new preference is a line of data, not a new layout",
        h=1100,
        nodes=[
            node("s", "start", "ui/Common.kt", 40, 40, w=220),
            node(
                "g1",
                "group",
                "Containers\n"
                "ZeroCard          12/16dp plate on the canvas\n"
                "SettingGroup      title + card + optional footer\n"
                "RowDivider        1dp inset rule\n"
                "SpacerHeight      explicit vertical gap",
                40,
                170,
                w=430,
                h=150,
            ),
            node(
                "g2",
                "group",
                "Rows\n"
                "SettingRow        title/subtitle/trailing, clickable\n"
                "ZeroSwitchRow     SettingRow + the accent Switch\n"
                "SliderRow         title + value + Slider\n"
                "Pill              small counter chip",
                40,
                350,
                w=430,
                h=150,
            ),
            node(
                "g3",
                "group",
                "Choices\n"
                "ChoiceRow       one-of-N, scrolling Row\n"
                "ChoiceFlow      one-of-N, wrapping FlowRow\n"
                "MultiChoiceRow  many-of-N (SponsorBlock categories)\n"
                "ZeroChip        the chip all three draw",
                40,
                530,
                w=430,
                h=150,
            ),
            node(
                "g4",
                "group",
                "Constants\n"
                "SPEEDS     0.25 0.5 0.75 1 1.25 1.5 1.75 2\n"
                "QUALITIES  0 Auto, 144, 240, 360, 480,\n"
                "           720, 1080, 1440, 2160 (4K)",
                40,
                710,
                w=430,
                h=130,
            ),
            node(
                "p1",
                "proc",
                "formatTime(ms)   12:04 / 1:02:44, 0:00 below zero\n"
                "formatSpeed(f)   1× / 1.5× — integer drops the dot\n"
                "formatCount(n)   4.7K / 1.2M, YouTube's convention",
                40,
                870,
                w=430,
                h=100,
            ),
            node("e", "end", "Screens compose these", 40, 1000, w=260),
            node(
                "n1",
                "note",
                "Every native screen in the app is a list of\n"
                "SettingGroups, so a new switch is one line of\n"
                "data and never a new layout.",
                540,
                350,
                w=360,
                h=130,
            ),
            node(
                "n2",
                "note",
                "The formatters live here, not next to a screen,\n"
                "because four screens print time and two print\n"
                "a speed — and they must not disagree.",
                540,
                520,
                w=360,
                h=130,
            ),
        ],
        edges=[
            edge("s", "g1", "", dashed=True),
            edge("s", "g2", "", dashed=True),
            edge("s", "g3", "", dashed=True),
            edge("s", "g4", "", dashed=True),
            edge("g3", "p1", "", dashed=True),
            edge("s", "p1", "", dashed=True),
            edge("p1", "e"),
        ],
    ),
]

PAGES["ui_Common"] += [
    page(
        "SubscribePill — the page's own control, mirrored",
        meta="ui/Common.kt — the one pill the watch panel and the channel header share",
        h=740,
        nodes=[
            node("s", "start", "SubscribePill(subscribed, onClick)", 40, 40, w=420),
            node("d1", "dec", "subscribed ?", 55, 160, w=220, h=110),
            node(
                "p1",
                "proc",
                '"Subscribed"\ncontainer = Raised\ncontent   = Muted',
                470,
                140,
                w=300,
                h=80,
            ),
            node(
                "p2",
                "proc",
                '"Subscribe"\ncontainer = Text\ncontent   = Canvas',
                470,
                250,
                w=300,
                h=80,
            ),
            node(
                "p3",
                "proc",
                "Box  clip RoundedCornerShape(999dp), background(container)\n"
                "     clickable(onClick), padding(horizontal 16dp, vertical 8dp)\n"
                "  Text(label, labelLarge, SemiBold, color = content)",
                40,
                370,
                w=580,
                h=110,
            ),
            node("e", "end", "White when unsubscribed, quiet when not", 40, 540, w=430),
            node(
                "n1",
                "note",
                "The pill is ours, the action is not: onClick reaches\n"
                "YouTube's own subscribe through engine.tap. It is\n"
                "white-out-when-unsubscribed to match the page's own\n"
                "button, so the mirror does not read as a second\n"
                "control.",
                640,
                370,
                w=450,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p1", "p3"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
]

PAGES["ui_AboutScreen"] = [
    page(
        "AboutScreen — the claims, checked off",
        meta="ui/AboutScreen.kt — the feature list is the point of the screen",
        h=1250,
        nodes=[
            node("s", "start", "AboutScreen()", 40, 40, w=220),
            node(
                "p1",
                "proc",
                '"wetubeZero"\n"Version ${BuildConfig.VERSION_NAME} (${VERSION_CODE})"',
                40,
                170,
                w=400,
                h=80,
            ),
            node(
                "g1",
                "group",
                "How it plays\n"
                "The real YouTube web app — YouTube's own\n"
                "JavaScript negotiates the streams\n"
                "footer: one engine, created at process\n"
                "start and never destroyed",
                40,
                300,
                w=430,
                h=160,
            ),
            node(
                "g2",
                "group",
                "Features (static FEATURES, 11 rows)\n"
                "Ad blocking · SponsorBlock · Return YouTube Dislike\n"
                "Background playback · Audio only · Mini player\n"
                "Playback speed · Quality + captions · Downloads\n"
                "Offline playback · Deep links\n"
                "footer: Ported from the wetube phone client.",
                40,
                500,
                w=430,
                h=190,
            ),
            node(
                "g3",
                "group",
                "Not here yet (static GAPS, 6 rows)\n"
                "Casting/DLNA · Invidious/Piped · watch-history and\n"
                "playlist sync · subscription import · no downloadable\n"
                "file (a download is a copy of what YouTube mints) ·\n"
                "studio formats beyond what the page offers\n"
                "footer: the gap is a choice, not a surprise",
                40,
                730,
                w=430,
                h=190,
            ),
            node(
                "g4",
                "group",
                "Credits (rendered from Credits.kt)\n"
                "AUTHOR — made wetubeZero\n"
                "@USERNAME — GitHub profile, opens in the browser\n"
                "REPO — the source, opens in the browser\n"
                "footer: free software, unaffiliated with YouTube\n"
                "or Google, not endorsed by them",
                40,
                960,
                w=430,
                h=170,
            ),
            node("e", "end", "Scrolled, static", 40, 1190, w=220),
            node(
                "n1",
                "note",
                "FEATURES and GAPS are top-level lists, not\n"
                "composition state: the screen redraws nothing\n"
                "and reads no settings.",
                540,
                300,
                w=360,
                h=130,
            ),
            node(
                "n3",
                "note",
                "Credits.AUTHOR / USERNAME / PROFILE / REPO are\n"
                "constants rendered from .SECRETS.env into\n"
                "core/Credits.kt at build time — the names are\n"
                "committed, the .SECRETS.env file is not.\n"
                "Two of the three rows are links: SettingRow's\n"
                "onClick fires ACTION_VIEW in a runCatching.",
                540,
                660,
                w=380,
                h=170,
            ),
            node(
                "n2",
                "note",
                "Why a list at all: every capability of the phone\n"
                "client claims to have survived the move to a web\n"
                "engine, and a reader should be able to check that\n"
                "without opening the source.",
                540,
                470,
                w=360,
                h=160,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "g1"),
            edge("g1", "g2"),
            edge("g2", "g3"),
            edge("g3", "g4"),
            edge("g4", "e"),
        ],
    ),
]

PAGES["ui_DownloadsScreen"] = [
    page(
        "DownloadsScreen — one row per file, and what it is doing",
        meta="ui/DownloadsScreen.kt — a filling row means bytes are landing, not that the picture runs",
        h=1000,
        nodes=[
            node("s", "start", "DownloadsScreen(downloads, engine, onPlay)", 40, 40, w=420),
            node("p1", "proc", "val items by downloads.items.collectAsState()", 40, 170, w=400, h=60),
            node(
                "p2",
                "proc",
                "LaunchedEffect(Unit) { downloads.refreshFromDisk() }\n// whatever earlier runs left in the folder",
                40,
                270,
                w=400,
                h=80,
            ),
            node("d1", "dec", "items.isEmpty() ?", 55, 400, w=280, h=110),
            node(
                "p3",
                "proc",
                "empty state\n"
                '"No downloads yet"\n'
                "how a download works: it records while the\n"
                "video plays, so a long one takes as long",
                470,
                380,
                w=400,
                h=130,
            ),
            node("e1", "end", "renders, returns", 940, 400, w=210),
            node(
                "p4",
                "proc",
                "LazyColumn, 14/12dp padding, 10dp between rows\n"
                "key = videoId + path + status.name",
                470,
                570,
                w=400,
                h=80,
            ),
            node(
                "g1",
                "group",
                "DownloadRow\n"
                "title (2 lines), statusLine(item), trailing buttons\n"
                "progress: LinearProgressIndicator, item.fraction\n"
                "…+ \"bytes of total\" while total > 0\n"
                "…filename when DONE",
                470,
                700,
                w=420,
                h=170,
            ),
            node(
                "d2",
                "dec",
                "item.status ?",
                55,
                620,
                w=280,
                h=170,
            ),
            node("p5", "io", "RUNNING / QUEUED  →  Close → engine.finishDownload\nstops it and throws the partial file away", 900, 200, w=470, h=90),
            node("p6", "io", "FAILED / CANCELLED  →  Refresh → engine.startDownload(\nitem.videoId, item.title, item.kind)  — fetch it again", 900, 320, w=470, h=90),
            node("p7", "io", "DONE  →  PlayArrow → onPlay(item)\nDelete → downloads.delete(item)", 900, 440, w=470, h=90),
            node(
                "n1",
                "note",
                "statusLine: Waiting / \"73%\" / Saved · audio or\n"
                "Saved · video / the item's own error text /\n"
                "Cancelled. Colour follows it: accent for\n"
                "FAILED, Good for DONE, Muted otherwise.",
                40,
                860,
                w=400,
                h=150,
            ),
            node(
                "n2",
                "note",
                "bytes() steps B → KB → MB → GB. Nothing here\n"
                "polls: the manager's StateFlow is the only\n"
                "clock this screen has.",
                540,
                890,
                w=400,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "p3", "YES"),
            edge("p3", "e1"),
            edge("d1", "p4", "NO"),
            edge("p4", "g1"),
            edge("d2", "p5", "RUNNING | QUEUED"),
            edge("d2", "p6", "FAILED | CANCELLED"),
            edge("d2", "p7", "DONE"),
        ],
    ),
]

PAGES["ui_Gestures"] = [
    page(
        "Gestures — hold to 2×, double-tap to seek",
        meta="ui/Gestures.kt — ported from the phone app, same muscle memory",
        h=950,
        nodes=[
            node("s", "start", "Modifier.holdToTwoX / Modifier.playerGestures", 40, 40, w=470),
            node("d1", "dec", "enabled ?", 55, 180, w=240, h=110),
            node("p0", "proc", "return this  // modifier untouched", 55, 330, w=320, h=60),
            node("e0", "end", "no pointer node installed", 55, 430, w=270),
            node("p1", "proc", "pointerInput(Unit) { awaitEachGesture { … } }", 470, 180, w=400, h=60),
            node("p2", "proc", "awaitFirstDown(requireUnconsumed = false)", 470, 280, w=400, h=60),
            node("d2", "dec", "still pressed ?", 495, 390, w=260, h=110),
            node("d3", "dec", "!held && uptime - down.uptime >= HOLD_MS (320L) ?", 495, 540, w=380, h=120),
            node("p3", "proc", "held = true\nonHold()   // page → 2×", 495, 700, w=300, h=70),
            node("p4", "proc", "finger up → if (held) onRelease()", 495, 820, w=360, h=60),
            node("e1", "end", "gesture over", 495, 920, w=220),
            node(
                "g1",
                "group",
                "playerGestures — the second, separate node\n"
                "detectTapGestures(\n"
                "  onTap       → onTap()            // show/hide chrome\n"
                "  onDoubleTap → third = size.width / 3f\n"
                "    x < third      → onSeekBy(-10.0)\n"
                "    x > third*2f   → onSeekBy(+10.0)\n"
                "    else           → onCentreTap()  // play/pause\n"
                "callbacks read through rememberUpdatedState so the pointer\n"
                "node never keeps a stale lambda",
                940,
                180,
                w=440,
                h=190,
            ),
            node(
                "n1",
                "note",
                "Two pointer-input nodes on purpose: the hold\n"
                "detector never consumes anything, so the tap\n"
                "detector stays subscribed and a long press does\n"
                "not swallow the taps around it.",
                940,
                420,
                w=400,
                h=150,
            ),
            node(
                "n2",
                "note",
                "Both are opt-in and both no-op when disabled,\n"
                "which is how 'hold to 2×' in Settings takes\n"
                "effect without touching the player.",
                940,
                610,
                w=400,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p0", "NO"),
            edge("p0", "e0"),
            edge("d1", "p1", "YES"),
            edge("p1", "p2"),
            edge("p2", "d2"),
            edge("d2", "d3", "YES"),
            edge("d3", "p3", "YES"),
            edge("p3", "d2", "keep polling"),
            edge("d3", "d2", "NO"),
            edge("d2", "p4", "NO"),
            edge("p4", "e1"),
        ],
    ),
]

PAGES["ui_MiniPlayer"] = [
    page(
        "NowPlayingBar — the strip native screens keep",
        meta="ui/MiniPlayer.kt — never make the user leave a screen to pause",
        h=850,
        nodes=[
            node("s", "start", "NowPlayingBar(player, onToggle, onOpen, onClose)", 40, 40, w=440),
            node(
                "p1",
                "proc",
                "progress = if (durationMs > 0)\n"
                "  (positionMs / durationMs).coerceIn(0f, 1f)\n"
                "else 0f",
                40,
                170,
                w=430,
                h=100,
            ),
            node("p2", "proc", "Column: full width, 12/8dp, 14dp clip, Elevated\nclickable → onOpen", 40, 300, w=430, h=70),
            node(
                "g1",
                "group",
                "Row, 14dp start / 4dp end\n"
                "GraphicEq icon, Accent, 18dp\n"
                "title = player.title.ifBlank { \"Playing\" }, 1 line\n"
                "channel, Muted — only when not blank\n"
                "play/pause, Pause icon while player.playing\n"
                "Close → onClose",
                40,
                400,
                w=440,
                h=190,
            ),
            node(
                "p3",
                "proc",
                "2dp bar: full-width Outline track, then\nfillMaxWidth(progress) in Accent on top",
                40,
                620,
                w=430,
                h=80,
            ),
            node("e", "end", "Strip drawn over the native screen", 40, 750, w=340),
            node(
                "n1",
                "note",
                "Settings, Downloads and About park the engine\n"
                "offscreen; this is what keeps playback reachable\n"
                "from them.",
                540,
                300,
                w=380,
                h=130,
            ),
            node(
                "n2",
                "note",
                "Deliberately not a player: tapping the body hands\n"
                "playback back to the watch screen rather than\n"
                "competing with it, and the 2dp progress bar is\n"
                "cheap enough to redraw as often as the page reports.",
                540,
                470,
                w=380,
                h=160,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "g1"),
            edge("g1", "p3"),
            edge("p3", "e"),
        ],
    ),
]

PAGES["ui_Thumbs"] = [
    page(
        "Thumbs.load(url) — one remote image shape, two cache levels",
        meta="ui/Thumbs.kt — public i.ytimg.com JPEGs for the native rail",
        h=1150,
        nodes=[
            node("s", "start", "Thumbs.load(url)", 40, 40, w=280),
            node("d0", "dec", "url.isEmpty() ?", 55, 160, w=240, h=110),
            node("p0", "proc", "return null", 55, 300, w=200, h=60),
            node("e0", "end", "plate stays flat", 55, 400, w=230),
            node("d1", "dec", "in-memory cache hit ?", 55, 500, w=280, h=110),
            node("e1", "end", "no disk, no network", 55, 650, w=280),
            node(
                "p1",
                "proc",
                "withContext(Dispatchers.IO) {\n"
                "  cache.get(url) ?: fetch(url)   // checked again inside, for the race\n"
                "}",
                470,
                140,
                w=520,
                h=90,
            ),
            node(
                "g1",
                "group",
                "fetch(url) — one download per URL, shared\n"
                "inFlight.computeIfAbsent(url) { scope.async {\n"
                "    try  { fromDisk(key) ?: fromNetwork(key)?.also { cache.put(key, it) } }\n"
                "    finally { inFlight.remove(key) }\n"
                "} }.await()\n"
                "// the rail's rows and the warm-up both want the first few images;\n"
                "// without this they race and fetch each one twice",
                470,
                280,
                w=580,
                h=180,
            ),
            node(
                "g2",
                "group",
                "fromDisk(url)   cacheDir/thumbs/<sha256(url)>.img\n"
                "  not a file, or empty            -> null\n"
                "  decode fails (truncated by a kill, or not a JPEG) -> delete, null\n"
                "  hit -> setLastModified(now)      // prune drops the coldest rows,\n"
                "                                   // not the alphabetically first",
                470,
                500,
                w=580,
                h=170,
            ),
            node(
                "g3",
                "group",
                "fromNetwork(url) — OkHttp, 10s connect / 15s read\n"
                "  !isSuccessful, or empty body    -> null\n"
                "  not decodable                   -> null\n"
                "  else -> decode(bytes), store(url, bytes)\n"
                "any exception -> null (never throws at the UI)",
                470,
                710,
                w=580,
                h=170,
            ),
            node(
                "g4",
                "group",
                "store(url, bytes)\n"
                "  mkdirs, then <name>.part<N> (a unique temp per writer, so two\n"
                "  writers racing on one URL cannot interleave), then renameTo(target)\n"
                "  rename fails -> delete the temp\n"
                "  then prune(parent)",
                470,
                920,
                w=580,
                h=150,
            ),
            node("e2", "end", "ImageBitmap?", 40, 1030, w=220),
            node(
                "n1",
                "note",
                "Deliberately not an image library: the app draws exactly\n"
                "one shape of remote image — a public i.ytimg.com JPEG, no\n"
                "auth, no transforms, no GIF — so two small caches are less\n"
                "code than a dependency, and the app keeps exactly two\n"
                "network stacks: the engine's and this one.",
                1080,
                140,
                w=440,
                h=180,
            ),
            node(
                "n2",
                "note",
                "Two levels because they answer different questions. The\n"
                "LruCache(96, sizeOf = 1) is this screen's own memory and\n"
                "dies with the process; the file cache is what makes the\n"
                "rail paint instantly on the *next* start. Decoded\n"
                "bitmaps are never written: the JPEG on disk is the\n"
                "source of truth, so there is no re-encode loss.",
                1080,
                360,
                w=440,
                h=190,
            ),
            node(
                "n3",
                "note",
                "Thumb() composable: remember(url) bitmap,\n"
                "LaunchedEffect(url) loads once, and a Raised Box\n"
                "stands in until the picture arrives.",
                1080,
                590,
                w=440,
                h=120,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "p0", "YES"),
            edge("p0", "e0"),
            edge("d0", "d1", "NO"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "g1"),
            edge("g1", "g2", "disk first"),
            edge("g2", "e2", "hit"),
            edge("g2", "g3", "miss"),
            edge("g3", "g4", "downloaded"),
            edge("g4", "e2"),
        ],
    ),
    page(
        "prefetch(urls) / decode() / prune() — the warm-up and the size cap",
        meta="ui/Thumbs.kt — warm the head of the rail, cap the cache dir, decode small",
        h=900,
        nodes=[
            node("s", "start", "prefetch(urls)", 40, 40, w=280),
            node(
                "p1",
                "proc",
                "filter { it.isNotEmpty() }\n"
                ".distinct()\n"
                ".take(PREFETCH_ROWS = 12)      // the rest load as they scroll in\n"
                ".filter { cache.get(it) == null }\n"
                ".forEach { scope.launch { load(it) } }",
                40,
                160,
                w=560,
                h=140,
            ),
            node("e1", "end", "fire-and-forget: nothing on screen waits", 40, 340, w=460),
            node(
                "p2",
                "proc",
                "decode(bytes) — BitmapFactory, at most TARGET_WIDTH = 480 px wide\n"
                "  inJustDecodeBounds pass -> outWidth; outWidth <= 0 -> null\n"
                "  sample *= 2 while outWidth / (sample * 2) >= 480\n"
                "  inSampleSize = sample, RGB_565 -> asImageBitmap()",
                40,
                470,
                w=640,
                h=150,
            ),
            node(
                "p3",
                "proc",
                "prune(dir)   // after every store\n"
                "  sum file lengths; ignore files that are not files\n"
                "  *.part older than 60 s -> delete (a writer may be running now)\n"
                "  total <= DISK_MAX_BYTES (16 MB) -> done\n"
                "  else sortBy(lastModified), delete oldest until it fits",
                40,
                660,
                w=640,
                h=150,
            ),
            node("e2", "end", "bounded on disk, warm on the next start", 40, 850, w=440),
            node(
                "n1",
                "note",
                "The directory is the app's own cache dir,\n"
                "which Android may clear at will, so the cap\n"
                "only has to stop it growing without limit\n"
                "between those clears.",
                780,
                470,
                w=430,
                h=150,
            ),
            node(
                "n2",
                "note",
                "A 480 px decode is the whole trick: a full\n"
                "rail is then a few megabytes, not tens,\n"
                "and the rail is drawn at 16:9 cards.",
                780,
                660,
                w=430,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "e1"),
            edge("s", "p2", "", dashed=True),
            edge("p2", "p3", "", dashed=True),
            edge("p3", "e2"),
        ],
    ),
]

PAGES["ui_OfflineScreen"] = [
    page(
        "OfflineScreen — playing a downloaded file",
        meta="ui/OfflineScreen.kt — a downloaded file has its own player; nothing of the page is involved",
        h=1200,
        nodes=[
            node("s", "start", "OfflineScreen(item, player, onClose)", 40, 40, w=360),
            node(
                "p1",
                "proc",
                "state: wantsPlay=true, position, duration, speed=1f,\n"
                "error=null, scrubbing=false, scrub\n"
                "isVideo = item.kind == DownloadKind.VIDEO",
                40,
                170,
                w=430,
                h=100,
            ),
            node(
                "g1",
                "group",
                "DisposableEffect(item.path)\n"
                "player.onEnded = { wantsPlay = false }\n"
                "player.onError = { error = it }\n"
                "player.setSpeed(speed)\n"
                "player.open(item.path)\n"
                "onDispose: onEnded/onError = null, player.stop()",
                40,
                320,
                w=430,
                h=170,
            ),
            node(
                "p2",
                "proc",
                "LaunchedEffect(item.path) { while (true) {\n"
                "  wantsPlay = player.wantsPlay\n"
                "  duration = player.durationMs\n"
                "  if (!scrubbing) position = player.positionMs\n"
                "  delay(250)\n"
                "} }",
                40,
                540,
                w=430,
                h=150,
            ),
            node("d1", "dec", "isVideo ?", 55, 740, w=240, h=110),
            node("p3", "proc", "AndroidView(factory = TextureView)\nupdate = { player.surface(view) }\n16:9, black background", 470, 720, w=400, h=110),
            node("p4", "proc", "Box 16:9, Elevated, 18dp clip\nMusicNote 72dp in Accent", 470, 870, w=400, h=100),
            node(
                "g2",
                "group",
                "Transport\n"
                "Close · title · Pill \"video\"/\"audio\"\n"
                "Slider: shown = (scrubbing ? scrub : position) / duration\n"
                "onValueChangeFinished → player.seekTo(scrub)\n"
                "Replay10 −10s · toggle() · Forward10 +10s\n"
                "Speed chip — one control, one job",
                40,
                960,
                w=470,
                h=190,
            ),
            node("e", "end", "File plays natively, engine uninvolved", 940, 740, w=400),
            node(
                "n1",
                "note",
                "The surface is attached from AndroidView's\n"
                "update, never from the effect: the view is handed\n"
                "to the player during Compose's apply pass, which\n"
                "runs before the effect, so clearing it there would\n"
                "take the picture away the moment it arrived.\n"
                "TextureView, never SurfaceView — a SurfaceView\n"
                "sits behind the opaque Compose window and shows\n"
                "a black plate.",
                540,
                170,
                w=400,
                h=250,
            ),
            node(
                "n2",
                "note",
                "250 ms is below what an eye catches on a scrub\n"
                "bar, and the slider is the only thing here that\n"
                "has to look live. Errors are printed above the\n"
                "slider in Accent rather than thrown.",
                540,
                440,
                w=400,
                h=160,
            ),
            node(
                "n3",
                "note",
                "The chip cycles SPEEDS: (indexOf(speed) + 1) %\n"
                "size, so it starts at 1× like the rest of the app.\n"
                "setSpeed is forwarded to the player on every tap.",
                540,
                620,
                w=400,
                h=140,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "g1"),
            edge("g1", "p2"),
            edge("p2", "d1"),
            edge("d1", "p3", "YES"),
            edge("d1", "p4", "NO"),
            edge("p3", "g2"),
            edge("p4", "g2"),
            edge("g2", "e"),
        ],
    ),
]

PAGES["ui_AudioScreen"] = [
    page(
        "AudioScreen — audio-only, drawn as a music player",
        meta="ui/watch/AudioScreen.kt — the page is in .wz-audio, the host draws the screen",
        h=1000,
        nodes=[
            node("s", "start", "AudioScreen(app, player, onPageCmd, onSpeed, onClose, onMinimise)", 40, 40, w=560),
            node(
                "p1",
                "proc",
                "var scrub by remember { mutableStateOf<Float?>(null) }\n"
                "duration = player.durationMs.coerceAtLeast(0L)\n"
                "position = player.positionMs.coerceIn(0L, duration or MAX)\n"
                "seconds  = scrub ?: position / 1000f      total = duration / 1000f",
                40,
                170,
                w=520,
                h=130,
            ),
            node(
                "p2",
                "proc",
                "Column: Brush.verticalGradient(\n"
                "  Accent.copy(alpha = 0.16f).compositeOver(Canvas),\n"
                "  Canvas, Canvas), 22dp horizontal padding",
                40,
                330,
                w=520,
                h=110,
            ),
            node(
                "g1",
                "group",
                "Chrome\n"
                "GraphicEq → onClose   \"Show video\"\n"
                "Close        → onMinimise\n"
                "180dp Elevated plate, 28dp clip, MusicNote 64dp\n"
                "title (2 lines) + channel, both centred",
                40,
                470,
                w=520,
                h=170,
            ),
            node(
                "g2",
                "group",
                "Transport\n"
                "Slider 0..total, enabled = duration > 0\n"
                "onValueChangeFinished → onPageCmd(\"seek\", seconds)\n"
                "time labels via formatTime, Muted\n"
                "SkipPrevious → onPageCmd(\"prev\", \"null\")\n"
                "68dp Accent circle → \"pause\" if playing else \"play\"\n"
                "SkipNext → onPageCmd(\"next\", \"null\")",
                40,
                670,
                w=520,
                h=190,
            ),
            node(
                "p3",
                "proc",
                "AUDIO_SPEEDS = 0.75 1 1.25 1.5 1.75 2\n"
                "chips, selected = player.speed == value → onSpeed(value)",
                40,
                890,
                w=520,
                h=90,
            ),
            node("e", "end", "Music screen", 40, 1010, w=200),
            node(
                "n1",
                "note",
                "Why compositeOver: an accent tint alone is\n"
                "translucent, and the page's own header was\n"
                "showing straight through the top of the screen.\n"
                "Compositing it over the canvas keeps the wash and\n"
                "makes the whole surface opaque.",
                660,
                170,
                w=400,
                h=170,
            ),
            node(
                "n2",
                "note",
                "This screen lives in ui/watch/ because it is the\n"
                "page-hosted watch screen with the picture hidden:\n"
                "every control is a page command, so the element\n"
                "that keeps playing is the same one that was\n"
                "full-screen.",
                660,
                380,
                w=400,
                h=170,
            ),
            node(
                "n3",
                "note",
                "Its own speed list (6 values, no 0.25/0.5) — the\n"
                "short list is what a talk or a set list wants. The\n"
                "last row prints the Good pill \"Keeps playing in the\n"
                "background\" when app.audioOnlyInBackground.",
                660,
                590,
                w=400,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "g1"),
            edge("g1", "g2"),
            edge("g2", "p3"),
            edge("p3", "e"),
        ],
    ),
]

PAGES["ui_PlayerSheet"] = [
    page(
        "PlayerSheet — one gear instead of five buttons",
        meta="ui/watch/PlayerSheet.kt — ModalBottomSheet over the watch screen",
        h=1240,
        nodes=[
            node("s", "start", "PlayerSheet(app, player, onSpeed, onQuality, onCaptions,\n onDownload, onAudioOnly, onReload, onDismiss)", 40, 40, w=580),
            node(
                "p1",
                "proc",
                "ModalBottomSheet(\n"
                "  containerColor = Elevated, contentColor = Text,\n"
                "  scrimColor = Scrim,\n"
                "  dragHandle = DragHandle(Outline))",
                40,
                190,
                w=480,
                h=110,
            ),
            node(
                "g1",
                "group",
                "Speed — ChoiceFlow, SPEEDS × formatSpeed\n"
                "        selected = app.playbackSpeed",
                40,
                340,
                w=480,
                h=100,
            ),
            node(
                "g2",
                "group",
                "Quality — ChoiceFlow, QUALITIES (0 Auto … 2160 4K)\n"
                "          selected = app.videoQuality",
                40,
                470,
                w=480,
                h=100,
            ),
            node(
                "g3",
                "group",
                "Track\n"
                "Captions   ZeroSwitchRow, checked = player.captionsOn\n"
                "Audio only ZeroSwitchRow, checked = false,\n"
                "           onChange = { if (it) onAudioOnly() }",
                40,
                600,
                w=480,
                h=140,
            ),
            node(
                "g4",
                "group",
                "Save offline\n"
                "Video → onDownload(VIDEO)  Videocam icon\n"
                "Audio → onDownload(AUDIO)  MusicNote icon\n"
                "subtitles: \"MP4 · downloaded, not recorded\" /\n"
                "\"M4A · downloaded, not recorded\"",
                40,
                770,
                w=480,
                h=160,
            ),
            node(
                "g5",
                "group",
                "Page\n"
                "Reload page → onReload  Refresh icon\n"
                "subtitle: \"Recover a blank or stuck player\"",
                40,
                950,
                w=480,
                h=100,
            ),
            node("e", "end", "Every choice → app.update + page command", 40, 1110, w=460),
            node(
                "n1",
                "note",
                "Speed, quality, captions and both downloads used\n"
                "to compete with play/pause for the same row.\n"
                "None is used on most videos, so they fold into the\n"
                "one place a viewer looks when they want to change\n"
                "something — and the transport is left as three\n"
                "controls and a gear.",
                620,
                190,
                w=420,
                h=190,
            ),
            node(
                "n2",
                "note",
                "SPEEDS and QUALITIES are declared again here as\n"
                "internal val in the watch package, so the sheet\n"
                "does not thread the ui-package lists through its\n"
                "signature.",
                620,
                410,
                w=420,
                h=140,
            ),
            node(
                "n3",
                "note",
                "The audio-only switch is intentionally always off:\n"
                "turning it on is a one-way trip to AudioScreen, so\n"
                "the card reports the state of the sheet, not a\n"
                "saved preference.",
                620,
                580,
                w=420,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "g1"),
            edge("g1", "g2"),
            edge("g2", "g3"),
            edge("g3", "g4"),
            edge("g4", "g5"),
            edge("g5", "e"),
        ],
    ),
]

# ------------------------------------------------------- first run + disclaim

PAGES["ui_App"] += [
    page(
        "FirstRunNotice — what this is, before what it shows",
        meta="ui/App.kt — an opaque layer over the shell, gated on app.disclaimerAccepted",
        h=900,
        nodes=[
            node("s", "start", "ZeroRoot — the root Box", 40, 40, w=300),
            node(
                "p1",
                "proc",
                "the shell, drawn first:\n"
                "ChromeBar · the one AndroidView\n"
                "player sheets · mini player",
                40,
                170,
                w=380,
                h=110,
            ),
            node("d1", "dec", "!app.disclaimerAccepted ?", 55, 330, w=340, h=110),
            node("e1", "end", "Home, as usual", 520, 300, w=300),
            node(
                "p2",
                "proc",
                "FirstRunNotice(onAccept)\n"
                "opaque full-screen Column over the shell\n"
                "the engine keeps loading behind it",
                520,
                450,
                w=380,
                h=120,
            ),
            node(
                "e2",
                "end",
                "I understand ->\nsettings.update { it.copy(disclaimerAccepted = true) }\n"
                "prefs keeps the fact; shown once per install",
                520,
                630,
                w=420,
                h=110,
            ),
            node(
                "n1",
                "note",
                "Drawn OVER the tree, never instead of it: replacing\n"
                "the tree would drop the single AndroidView, detach\n"
                "the engine and kill playback.\n\n"
                "The flag survives as a fact about the installation,\n"
                "so a data wipe or \"Reset everything\" brings the\n"
                "notice back on purpose.",
                980,
                330,
                w=400,
                h=200,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "e1", "YES — accepted"),
            edge("d1", "p2", "NO — fresh install"),
            edge("p2", "e2"),
        ],
    ),
]

# ------------------------------------------------------------- theme + tokens

PAGES["ui_Theme"] = [
    page(
        "zeroTheme — tokens",
        meta="ui/theme/Theme.kt — dark-first, one accent, generous radii",
        h=950,
        nodes=[
            node("s", "start", "ZeroTheme", 40, 40, w=200),
            node(
                "g1",
                "group",
                "Colour\ncanvas       #0B0B0F\nelevated      #15151B\naccent        #FF2B4E\non-accent     #FFFFFF\ntext          #F2F2F5\ntext-muted    #9A9AA5\noutline       #26262F",
                40,
                160,
                w=380,
                h=190,
            ),
            node(
                "g2",
                "group",
                "Shape + type\ncards 16dp · sheets 28dp top\nchips 999dp · player 20dp\nDisplay 28/24 · Title 18/16\nBody 15/20 · Label 13/14 · Chip 12",
                460,
                160,
                w=380,
                h=190,
            ),
            node(
                "g3",
                "group",
                "Motion + feedback\nAnimatedContent tab transitions\nthumbnail → player shared-ish fade\nscrubber + chip haptics\nripple on every touch target",
                880,
                160,
                w=380,
                h=190,
            ),
            node(
                "n1",
                "note",
                "Edge-to-edge everywhere: the app draws\n"
                "behind the status and navigation bars and\n"
                "pads with insets, which is most of the\n"
                "difference between 'an app' and 'a browser\n"
                "in a window'.",
                40,
                430,
                w=380,
                h=140,
            ),
        ],
        edges=[
            edge("s", "g1", "", dashed=True),
            edge("s", "g2", "", dashed=True),
            edge("s", "g3", "", dashed=True),
        ],
    ),
]

PAGES["ui_App"] += [
    page(
        "BrowseChrome — search clear ×, filters sheet, active field",
        meta="ui/App.kt — results header with native search filters and a clear button inside the field",
        h=1050,
        nodes=[
            node("s", "start", "BrowseChrome(tab, blocked, url, filters, ...)", 40, 40, w=520),
            node(
                "p1",
                "proc",
                "row: Back / SearchField(weight 1) / Mic / Tune / ChromeMenu\n"
                "filters != null -> Tune IconButton (Accent when a filter is selected)",
                40,
                170,
                w=560,
                h=90,
            ),
            node("d1", "dec", "searching (field active) ?", 55, 300, w=300, h=110),
            node(
                "p2",
                "proc",
                "TextField trailingIcon = Close (\"Clear search text\")\n"
                "onClick: query = \"\"\n"
                "// clear × inside the active field; external Cancel X unchanged",
                500,
                290,
                 w=500,
                h=100,
            ),
            node("e1", "end", "search text cleared in place", 500, 450, w=340),
            node("d2", "dec", "filterSheet && filters != null ?", 55, 480, w=360, h=116),
            node("e2", "end", "results page, no sheet", 55, 660, w=260),
            node(
                "p3",
                "proc",
                "SearchFilterSheet(filters, onPick, onDismiss)\n"
                "ModalBottomSheet(Elevated): title + each group's ChoiceFlow of ZeroChips\n"
                "selected chip = option.selected; onPick(url): close + onFilter(url)",
                500,
                620,
                w=560,
                h=120,
            ),
            node(
                "p4",
                "proc",
                "onFilter(url) -> engine.cmdText(\"filter\", url)\n"
                "// page navigates location.href = withAccount(url)\n"
                "// filters cleared when searchQueryOf(url) == null",
                500,
                790,
                w=560,
                h=100,
            ),
            node("e3", "end", "filtered results, account kept", 500, 940, w=360),
            node(
                "n1",
                "note",
                "LaunchedEffect(filters) closes the sheet when the page leaves\n"
                "results or a fresh report has no filters, so stale rows never\n"
                "linger. The clear × sits inside the TextField so it only shows\n"
                "while typing, next to the text.",
                1080,
                290,
                w=420,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES"),
            edge("p2", "e1"),
            edge("d1", "d2", "NO"),
            edge("d2", "e2", "NO"),
            edge("d2", "p3", "YES"),
            edge("p3", "p4"),
            edge("p4", "e3"),
        ],
    ),
]
