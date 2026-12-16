"""data/ — settings, downloads and the page-facing stores."""

from gen import edge, node, page

PAGES = {}

PAGES["data_Settings"] = [
    page(
        "SettingsStore.update(block: (AppSettings) -> AppSettings)",
        meta="data/Settings.kt — the only writer; Compose and the page both read the StateFlow",
        h=900,
        nodes=[
            node("s", "start", "update(block)", 40, 40),
            node("p1", "proc", "next = block(_state.value)", 40, 160, w=260, h=60),
            node(
                "p2",
                "proc",
                "write(next): prefs.edit()\n  .putBoolean/putInt/putFloat/putString ×20\n  .apply()",
                40,
                290,
                w=340,
                h=90,
            ),
            node("p3", "proc", "_state.value = next", 40, 430, w=260, h=60),
            node("e", "end", "Return — StateFlow emits", 40, 540, w=230),
            node(
                "n1",
                "note",
                "apply() is asynchronous on disk but the\n"
                "in-memory StateFlow emits immediately,\n"
                "so Compose and the injected page never\n"
                "disagree about a setting.\n\n"
                "Every writer goes through here; nothing\n"
                "else touches the Preferences object.",
                560,
                160,
                w=340,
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
        "SettingsStore.read(): AppSettings",
        meta="data/Settings.kt — called once at construction; every later value comes from the StateFlow",
        h=800,
        nodes=[
            node("s", "start", "read()", 40, 40),
            node(
                "p1",
                "proc",
                "prefs.getBoolean/getInt/getFloat/getString\nfor every key, with the default inline",
                40,
                160,
                w=340,
                h=80,
            ),
            node(
                "p2",
                "proc",
                'sponsorCategories = getString("sponsor_categories","")\n'
                "    .split(',').filter { it.isNotBlank() }.toSet()\n"
                "    .ifEmpty { DEFAULT_CATEGORIES }",
                40,
                300,
                w=380,
                h=90,
            ),
            node("p3", "proc", "AppSettings(…)", 40, 450, w=260, h=60),
            node("e", "end", "Return settings", 40, 560, w=200),
            node(
                "n1",
                "note",
                "Defaults live on AppSettings itself, so a\n"
                "fresh install, a cleared store and a\n"
                "restored backup all produce the same\n"
                "object instead of three dialects.",
                560,
                160,
                w=330,
                h=120,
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
        "AppSettings — the 20 persisted fields",
        meta="data/Settings.kt — SharedPreferences file 'wetubezero'",
        h=900,
        nodes=[
            node("r", "group", "AppSettings", 540, 30, w=260, h=60),
            node(
                "g1",
                "group",
                "Playback\naudioOnly · backgroundPlayback\naudioOnlyInBackground · playbackSpeed\nvideoQuality · captionsEnabled\ncaptionLanguage · captionTranslateTo",
                40,
                180,
                w=380,
                h=150,
            ),
            node(
                "g2",
                "group",
                "Content + privacy\nsponsorBlockEnabled · sponsorCategories\nshowDislikes · adBlockEnabled · adAutoSkip\nhideShorts · showMature",
                500,
                180,
                w=380,
                h=150,
            ),
            node(
                "g3",
                "group",
                "Shell\npremiumChrome · holdToSpeed\nkeepScreenOn · startPage · downloadLimitMb",
                960,
                180,
                w=380,
                h=120,
            ),
            node(
                "n1",
                "note",
                "Host-side fields (background playback,\n"
                "chrome, hold-to-speed, keep-screen-on,\n"
                "start page, download budget) are read\n"
                "directly by Kotlin.\n\n"
                "Page-side fields are serialised and\n"
                "pushed over the bridge as __wz.settings,\n"
                "once at document start and again on\n"
                "every change.",
                40,
                450,
                w=380,
                h=190,
            ),
        ],
        edges=[
            edge("r", "g1", "", dashed=True),
            edge("r", "g2", "", dashed=True),
            edge("r", "g3", "", dashed=True),
        ],
    ),
]
