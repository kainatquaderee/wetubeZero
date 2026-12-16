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
