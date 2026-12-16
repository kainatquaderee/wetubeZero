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

# ---------------------------------------------------------------- downloads


PAGES["data_DownloadManager"] = [
    page(
        "DownloadManager.begin(videoId, title, kind): Boolean",
        meta="data/DownloadManager.kt — the only place a recording file is opened",
        h=1120,
        nodes=[
            node("s", "start", "begin(videoId, title, kind)", 40, 40, w=340),
            node("d1", "dec", "current != null ?", 55, 170, w=280, h=110),
            node(
                "e1",
                "end",
                "Return false — one recorder,\none playing element",
                470,
                185,
                w=340,
            ),
            node(
                "p1",
                "proc",
                'tag = AUDIO ? "audio" : "video"\nsafeTitle = sanitize(title)',
                40,
                340,
                w=400,
                h=70,
            ),
            node(
                "p2",
                "proc",
                'target = downloads/"$videoId — $safeTitle.$tag.webm"\n'
                'temp   = downloads/".$videoId.$tag.part"   ·   temp.delete()',
                40,
                460,
                w=470,
                h=80,
            ),
            node("p3", "proc", "add(DownloadItem(RUNNING, path = target))", 40, 590, w=380, h=60),
            node("d2", "dec", "temp opened for writing ?", 55, 700, w=320, h=110),
            node(
                "p4",
                "proc",
                "out = BufferedOutputStream(temp, 256 KiB)\n"
                "written = 0 · limitBytes = downloadLimitMb × 1 MiB\n"
                "current = item",
                40,
                860,
                w=440,
                h=90,
            ),
            node("e2", "end", "Return true", 40, 1000, w=170),
            node(
                "p5",
                "proc",
                "temp.delete()\nupdate(item) { FAILED, error = message }",
                520,
                860,
                w=360,
                h=80,
            ),
            node("e3", "end", "Return false", 520, 1000, w=170),
            node(
                "n1",
                "note",
                "The row is added before the file is opened,\n"
                "so a failed open still shows up in the list.\n\n"
                "Nothing else may start while current != null:\n"
                "a second recorder would have to share the one\n"
                "playing element in the page.",
                980,
                340,
                w=360,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES — busy"),
            edge("d1", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "d2"),
            edge("d2", "p4", "YES"),
            edge("d2", "p5", "NO — threw"),
            edge("p4", "e2"),
            edge("p5", "e3"),
        ],
    ),
    page(
        "DownloadManager.append(bytes, fraction): Boolean",
        meta="data/DownloadManager.kt — one MediaRecorder batch per call, fed by web/WebEngine.kt",
        h=1060,
        nodes=[
            node("s", "start", "append(bytes, fraction)", 40, 40, w=300),
            node("d1", "dec", "bytes.isEmpty() ?", 55, 160, w=260, h=110),
            node(
                "e1",
                "end",
                "Return current != null\nan empty batch keeps the run alive",
                470,
                175,
                w=340,
            ),
            node("d2", "dec", "current != null && out != null ?", 55, 330, w=340, h=110),
            node("e2", "end", "Return false — the run is over", 500, 345, w=300),
            node("p1", "proc", "out.write(bytes)\nwritten += bytes.size", 40, 500, w=300, h=70),
            node("d3", "dec", "limitBytes > 0 && written > limitBytes ?", 55, 620, w=360, h=110),
            node("p2", "proc", 'fail("Download limit reached")', 520, 780, w=300, h=60),
            node("e3", "end", "Return false", 520, 890, w=170),
            node(
                "p3",
                "proc",
                "update(item) { bytes = written, progress = fraction }",
                40,
                780,
                w=440,
                h=60,
            ),
            node("e4", "end", "Return true", 40, 890, w=170),
            node(
                "n1",
                "note",
                "write(), the limit check and the update sit in\n"
                "one try/catch. A stream that throws calls\n"
                "fail(message) and returns false, which is how\n"
                "a full disk reaches the user.",
                980,
                500,
                w=360,
                h=120,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "e2", "NO"),
            edge("d2", "p1", "YES"),
            edge("p1", "d3"),
            edge("d3", "p2", "YES — over budget"),
            edge("d3", "p3", "NO"),
            edge("p2", "e3"),
            edge("p3", "e4"),
        ],
    ),
    page(
        "DownloadManager.complete() — keep it",
        meta="data/DownloadManager.kt — called when the page's recorder stops on its own",
        h=1020,
        nodes=[
            node("s", "start", "complete()", 40, 40, w=190),
            node("d1", "dec", "current != null ?", 55, 150, w=280, h=110),
            node("e1", "end", "Return — nothing recording", 470, 165, w=290),
            node("p1", "proc", "closeOut(): out.flush() · out.close()", 40, 310, w=340, h=60),
            node("d2", "dec", "written == 0 || temp == null ?", 55, 420, w=340, h=110),
            node(
                "p2",
                "proc",
                'temp.delete()\nFAILED "The recorder captured nothing"',
                520,
                440,
                w=380,
                h=80,
            ),
            node("e2", "end", "current = null — return", 520, 570, w=290),
            node("d3", "dec", "temp.renameTo(target) ?", 55, 590, w=300, h=110),
            node(
                "p3",
                "proc",
                "DONE · bytes = total = written\nprogress = 1   → report 100 %",
                40,
                740,
                w=380,
                h=80,
            ),
            node("e3", "end", "current = null — return", 40, 870, w=290),
            node(
                "p4",
                "proc",
                'temp.delete()\nFAILED "Could not finish the file"',
                520,
                740,
                w=360,
                h=80,
            ),
            node("e4", "end", "current = null — return", 520, 870, w=290),
            node(
                "n1",
                "note",
                "A short recording is a short video, not a\n"
                "failure — only an empty one is.\n\n"
                "The row turns DONE only after the temp file has\n"
                "been renamed into place, so a half-written file\n"
                "never looks finished.",
                980,
                310,
                w=360,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES — empty"),
            edge("d2", "d3", "NO"),
            edge("p2", "e2"),
            edge("d3", "p3", "YES"),
            edge("d3", "p4", "NO"),
            edge("p3", "e3"),
            edge("p4", "e4"),
        ],
    ),
    page(
        "DownloadManager — giving up: fail() · cancelCurrent() · reject()",
        meta="data/DownloadManager.kt — the partial file always goes; reject() never opened one",
        h=940,
        nodes=[
            node("s", "start", "fail(message) · cancelCurrent()", 40, 40, w=340),
            node("d1", "dec", "current != null ?", 55, 160, w=280, h=110),
            node("e1", "end", "Return", 470, 175, w=170),
            node("p1", "proc", "closeOut()", 40, 320, w=200, h=60),
            node("d2", "dec", "which caller ?", 55, 430, w=260, h=110),
            node("p2", "proc", "temp.delete()\nFAILED · error = message", 40, 620, w=330, h=80),
            node("e2", "end", "current = null", 40, 740, w=220),
            node("p3", "proc", "temp.delete()\nCANCELLED", 520, 620, w=280, h=80),
            node("e3", "end", "current = null", 520, 740, w=220),
            node("s2", "start", "reject(videoId, title, kind, message)", 980, 430, w=340),
            node(
                "p4",
                "proc",
                "add(DownloadItem(status = FAILED,\nerror = message))",
                980,
                580,
                w=340,
                h=70,
            ),
            node("e4", "end", "A red row shows the refusal", 980, 700, w=310),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "p2", "fail(message)"),
            edge("d2", "p3", "cancelCurrent()"),
            edge("p2", "e2"),
            edge("p3", "e3"),
            edge("s2", "p4"),
            edge("p4", "e4"),
        ],
    ),
    page(
        "DownloadManager.refreshFromDisk() — read back the folder",
        meta="data/DownloadManager.kt — no index file: the file name is the index",
        h=980,
        nodes=[
            node("s", "start", "refreshFromDisk()", 40, 40, w=290),
            node(
                "p1",
                "proc",
                "found = directory.listFiles()\n"
                "  .filter { isFile && extension in {webm, mp4, m4a} }",
                40,
                160,
                w=470,
                h=70,
            ),
            node(
                "p2",
                "proc",
                'stem = nameWithoutExtension\n'
                'kind = stem.endsWith(".audio") || ext == "m4a" ? AUDIO : VIDEO\n'
                'name = stem minus a trailing .audio / .video',
                40,
                290,
                w=500,
                h=90,
            ),
            node("p3", "proc", '(id, title) = splitName(name)   // on " — "', 40, 430, w=400, h=60),
            node(
                "p4",
                "proc",
                "DownloadItem(DONE, bytes = total = file.length(),\nprogress = 1, path = …)",
                40,
                540,
                w=440,
                h=70,
            ),
            node(
                "p5",
                "proc",
                "sortedBy { title.lowercase() }\n"
                "_items = found + live     // live = rows that are not DONE",
                40,
                660,
                w=470,
                h=80,
            ),
            node("e", "end", "Folder and in-flight rows in one list", 40, 800, w=350),
            node("s2", "start", "delete(item)", 980, 430, w=190),
            node(
                "p6",
                "proc",
                "path.isNotEmpty() → File(path).delete()",
                980,
                540,
                w=370,
                h=60,
            ),
            node(
                "p7",
                "proc",
                "_items = filterNot { same videoId && same path }",
                980,
                650,
                w=420,
                h=60,
            ),
            node("e5", "end", "Row gone", 980, 760, w=160),
            node(
                "n1",
                "note",
                "Titles come back from the file name, so a\n"
                "download survives a restart with no index\n"
                "to keep in sync. Rows still RUNNING are\n"
                "carried across untouched.",
                980,
                160,
                w=380,
                h=110,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "e"),
            edge("s2", "p6"),
            edge("p6", "p7"),
            edge("p7", "e5"),
        ],
    ),
    page(
        "DownloadItem.fraction · sanitize · splitName",
        meta="data/DownloadManager.kt — the small pure helpers",
        h=620,
        nodes=[
            node("r", "group", "data/DownloadManager.kt", 560, 30, w=280, h=60),
            node(
                "g1",
                "group",
                "DownloadItem.fraction\n"
                "progress >= 0 → progress.coerceIn(0, 1)\n"
                "total    > 0 → bytes / total\n"
                "else         → 0f",
                40,
                180,
                w=380,
                h=130,
            ),
            node(
                "g2",
                "group",
                'sanitize(name)\nblank → "video"\n'
                '[\\/:*?"<>|]+ → "_"\n'
                "\\s+ → \" \" · trim · take(120)",
                500,
                180,
                w=380,
                h=130,
            ),
            node(
                "g3",
                "group",
                'splitName(name)\nsplit(" — ", limit = 2)\n'
                '2 parts → id to title\nelse    → "" to name',
                960,
                180,
                w=380,
                h=130,
            ),
            node(
                "n1",
                "note",
                "fraction is what the progress bar reads:\n"
                "the page's own position is preferred, and the\n"
                "byte count is only a fallback for builds that\n"
                "reported no position at all.",
                40,
                380,
                w=420,
                h=120,
            ),
        ],
        edges=[
            edge("r", "g1", "", dashed=True),
            edge("r", "g2", "", dashed=True),
            edge("r", "g3", "", dashed=True),
        ],
    ),
]
