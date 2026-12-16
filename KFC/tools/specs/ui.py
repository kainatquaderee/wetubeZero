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
                "The WebView already exists — ZeroApp built it\n"
                "at process start. Compose adopts it, so an\n"
                "intent that arrives while audio is playing\n"
                "does not disturb playback.",
                560,
                160,
                w=340,
                h=120,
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
        meta="ui/App.kt — five tabs, one permanently alive WebView behind them",
        h=1100,
        nodes=[
            node("s", "start", "tabSelected(tab)", 40, 40, w=260),
            node("d1", "dec", "tab == current ?", 55, 160, w=240, h=110),
            node("e1", "end", "Ignore", 460, 170, w=140),
            node(
                "d2",
                "dec",
                "tab is a native screen ?\n(Settings, Downloads, About)",
                55,
                320,
                w=300,
                h=120,
            ),
            node(
                "p1",
                "proc",
                "render the native screen and park the\n"
                "WebView offscreen (alpha 0, still attached,\n"
                "still playing)",
                480,
                320,
                w=390,
                h=90,
            ),
            node(
                "p2",
                "proc",
                "engine.navigate(urlOf(tab))\nengine.displayMode(BROWSE)",
                480,
                450,
                w=360,
                h=70,
            ),
            node("p3", "proc", "show the WebView slot in the layout", 480, 570, w=350, h=60),
            node("e2", "end", "Tab content shown", 480, 690, w=240),
            node(
                "n1",
                "note",
                "Hiding is a layout change, not a detach:\n"
                "the <video> element in the page keeps\n"
                "playing while the user reads Settings.",
                900,
                160,
                w=340,
                h=110,
            ),
            node(
                "n2",
                "note",
                "Tabs: Home · Shorts · Subscriptions ·\n"
                "Library · You. Settings and Downloads live\n"
                "behind the top-bar action, not in the bar,\n"
                "which is what stops the chrome looking\n"
                "like a web page.",
                900,
                320,
                w=340,
                h=140,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "p1", "YES"),
            edge("d2", "p2", "NO"),
            edge("p1", "e2"),
            edge("p2", "p3"),
            edge("p3", "e2"),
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
                "MINI\n180x101 card, bottom-right, draggable;\nWebView resized to the card; page .wz-mini",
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
            node("e", "end", "One WebView, four costumes", 470, 700, w=280),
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
                "left edge: command(\"seekRelative\", -10)\nright edge: command(\"seekRelative\", +10)\n"
                "centre: command(\"playPause\")",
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

PAGES["ui_Screens"] = [
    page(
        "SettingsScreen — groups",
        meta="ui/settings/SettingsScreen.kt — native, not a web page",
        h=1000,
        nodes=[
            node("s", "start", "SettingsScreen(settings, onUpdate)", 40, 40, w=380),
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
            node("g1", "group", "Native, fully ours\nTop bar · bottom nav\nWatch overlay · mini player\nSearch · Settings · Downloads · About", 40, 160, w=380, h=130),
            node("g2", "group", "Page, restyled by zero.css\nFeeds (Home/Subs/Library/Shorts)\nChannel · playlist · comments\nAccount menu · sign-in", 40, 340, w=380, h=130),
            node("g3", "group", "Bridge\n__wz.cmd() native → page\nWeTubeZero.post() page → native", 40, 520, w=380, h=110),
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
        meta="ZeroApp.kt — the WebView is created here, not in an Activity",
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
                "adBlocker      AdBlocker(app)\n"
                "sponsorBlock   SponsorBlock()\n"
                "dislike        ReturnYouTubeDislike()\n"
                "http           StreamResolver.defaultClient()\n"
                "streams        StreamResolver(http)\n"
                "downloads      DownloadManager(app, settings)\n"
                "offline        OfflinePlayer(app)\n"
                "engine         WebEngine(app, settings, adBlocker,\n"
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
                "The WebView belongs to the process, not to an\n"
                "Activity: a foreground playback service can\n"
                "outlive every Activity, and a WebView an\n"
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

PAGES["ui_AboutScreen"] = [
    page(
        "AboutScreen — the claims, checked off",
        meta="ui/AboutScreen.kt — the feature list is the point of the screen",
        h=900,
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
                "footer: one WebView, created at process\n"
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
                "file (a download is a recording, WebM, real time) ·\n"
                "studio formats beyond what the page offers\n"
                "footer: the gap is a choice, not a surprise",
                40,
                730,
                w=430,
                h=190,
            ),
            node("e", "end", "Scrolled, static", 40, 960, w=220),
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
            edge("g3", "e"),
        ],
    ),
]

PAGES["ui_DownloadsScreen"] = [
    page(
        "DownloadsScreen — the recorder's progress report",
        meta="ui/DownloadsScreen.kt — a filling row means the video is playing",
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
            node("p5", "io", "RUNNING / QUEUED  →  Close → engine.finishDownload\nends the recording early, keeps what was written", 900, 200, w=470, h=90),
            node("p6", "io", "FAILED / CANCELLED  →  Refresh → engine.startDownload(\nitem.videoId, item.title, item.kind)  — re-record", 900, 320, w=470, h=90),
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
                "    else           → onCentreTap()  // play/pause",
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
                "Settings, Downloads and About park the WebView\n"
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
        "Thumbs — one remote image shape, no image library",
        meta="ui/Thumbs.kt — public i.ytimg.com JPEGs for the native rail",
        h=1000,
        nodes=[
            node("s", "start", "Thumbs.load(url)", 40, 40, w=260),
            node("d0", "dec", "url.isEmpty() ?", 55, 170, w=260, h=110),
            node("p0", "proc", "return null", 55, 320, w=200, h=60),
            node("e0", "end", "plate stays flat", 55, 420, w=230),
            node("d1", "dec", "cache.get(url) != null ?", 470, 170, w=290, h=110),
            node("p1", "proc", "withContext(Dispatchers.IO) {\n  cache.get(url) ?: fetch(url)?.also { cache.put(url, it) }\n}   // cache checked again inside, for the race", 470, 320, w=470, h=110),
            node(
                "g1",
                "group",
                "fetch(url) — OkHttp, 10s connect / 15s read\n"
                "response.isSuccessful ? bytes : null\n"
                "bytes null or empty → null\n"
                "any exception → null (never throws at the UI)",
                470,
                480,
                w=470,
                h=150,
            ),
            node(
                "g2",
                "group",
                "decode(bytes) — BitmapFactory\n"
                "inJustDecodeBounds pass → outWidth\n"
                "outWidth <= 0 → null\n"
                "sample *= 2 while outWidth / (sample*2) >= 480\n"
                "inSampleSize = sample, RGB_565\n"
                "asImageBitmap()",
                470,
                670,
                w=470,
                h=180,
            ),
            node("e1", "end", "ImageBitmap?", 470, 890, w=220),
            node(
                "n1",
                "note",
                "LruCache<String, ImageBitmap>(48), sizeOf = 1:\n"
                "48 thumbnails, not 48 kilobytes.",
                40,
                620,
                w=340,
                h=110,
            ),
            node(
                "n2",
                "note",
                "Thumb() composable: remember(url) bitmap,\n"
                "LaunchedEffect(url) loads once, and a Raised\n"
                "Box stands in until the picture arrives.\n"
                "Keeps the app at two network stacks:\n"
                "Chromium's and this one.",
                40,
                760,
                w=380,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "p0", "YES"),
            edge("p0", "e0"),
            edge("d0", "d1", "NO"),
            edge("d1", "e1", "YES — hit, no network"),
            edge("d1", "p1", "NO"),
            edge("p1", "g1"),
            edge("g1", "g2", "decodable"),
            edge("g2", "e1"),
        ],
    ),
]

PAGES["ui_OfflineScreen"] = [
    page(
        "OfflineScreen — the other half of the recorder",
        meta="ui/OfflineScreen.kt — the page writes the bytes, this screen reads them",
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
            node("e", "end", "File plays natively, WebView uninvolved", 940, 740, w=400),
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
        h=950,
        nodes=[
            node("s", "start", "PlayerSheet(app, player, onSpeed, onQuality, onCaptions,\n onDownload, onAudioOnly, onDismiss)", 40, 40, w=560),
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
                "subtitles: \"WebM · recorded as it plays\" /\n"
                "\"Opus WebM · recorded as it plays\"",
                40,
                770,
                w=480,
                h=160,
            ),
            node("e", "end", "Every choice → app.update + page command", 40, 960, w=440),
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
            edge("g4", "e"),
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
