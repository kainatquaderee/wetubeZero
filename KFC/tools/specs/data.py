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
                "write(next): prefs.edit()\n  .putBoolean/putInt/putFloat/putString ×23\n  .apply()",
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
        "AppSettings — the 23 persisted fields",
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
                "Shell\npremiumChrome · holdToSpeed\nkeepScreenOn · startPage · downloadLimitMb\ndisclaimerAccepted · guest · authUser",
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
        meta="data/DownloadManager.kt — the file is named before a single byte is asked for",
        h=880,
        nodes=[
            node("s", "start", "begin(videoId, title, kind): Boolean", 40, 40, w=420),
            node("d1", "dec", "isRunning ?", 60, 180, w=280, h=110),
            node("e1", "end", "Return false — one download at a time", 480, 195, w=390),
            node(
                "p1",
                "proc",
                'safeTitle = sanitize(title)\nfile = downloads/"$videoId — $safeTitle.mp4|.m4a"',
                40,
                340,
                w=470,
                h=80,
            ),
            node("p2", "proc", "add(DownloadItem(RUNNING, path = file))", 40, 460, w=390, h=60),
            node(
                "p3",
                "proc",
                "current = item  ·  target = file  ·  isRunning = true",
                40,
                560,
                w=440,
                h=60,
            ),
            node("e2", "end", "Return true", 40, 670, w=170),
            node(
                "n1",
                "note",
                "The name is the whole index: the folder is read\n"
                "back from the file names on the next launch, so\n"
                "nothing else is kept in sync.\n\n"
                "The row is added before any byte is asked for,\n"
                "so a refusal has somewhere to appear.",
                600,
                340,
                w=420,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES — busy"),
            edge("d1", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e2"),
        ],
    ),
    page(
        "DownloadManager.progress(bytes, total) · limitBytes",
        meta="data/DownloadManager.kt — the row's bookkeeping, and the size the setting allows",
        h=760,
        nodes=[
            node("s", "start", "progress(bytes, total)", 40, 40, w=340),
            node("d1", "dec", "current != null ?", 60, 170, w=280, h=110),
            node("e1", "end", "Return — no run to update", 480, 185, w=360),
            node(
                "p1",
                "proc",
                "update { bytes = bytes, total = maxOf(total, bytes) }",
                40,
                340,
                w=440,
                h=60,
            ),
            node("e2", "end", "The bar moved", 40, 450, w=240),
            node("s2", "start", "limitBytes  (a property)", 640, 170, w=340),
            node(
                "p2",
                "proc",
                "downloadLimitMb × 1 MiB\n0  ⇒  no limit",
                640,
                300,
                w=340,
                h=90,
            ),
            node("e3", "end", "A number the caller spends", 640, 440, w=350),
            node(
                "n1",
                "note",
                "The bytes are counted as they land, and the row\n"
                "is where the count lives.\n\n"
                "The budget itself is not enforced here: it is\n"
                "handed to the transfer per file, which stops the\n"
                "download the moment the allowance is used up.\n"
                "A limit that only reddened the row while the\n"
                "rest of the file kept arriving would not be one.",
                1080,
                170,
                w=430,
                h=190,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "e2"),
            edge("s2", "p2"),
            edge("p2", "e3"),
        ],
    ),
    page(
        "DownloadManager.complete(file: File) — put it in place",
        meta="data/DownloadManager.kt — the row turns DONE only once the file is where the name says",
        h=1200,
        nodes=[
            node("s", "start", "complete(file: File)", 40, 40, w=300),
            node("d1", "dec", "current != null ?", 60, 170, w=280, h=110),
            node("e1", "end", "Return — nothing running", 480, 185, w=320),
            node("p1", "proc", "destination = target", 40, 330, w=290, h=60),
            node("d2", "dec", "destination == null ?", 60, 430, w=320, h=110),
            node("p2", "proc", 'error("no destination")', 520, 450, w=300, h=60),
            node("p3", "proc", "destination.delete()\nmove(file, destination)", 40, 600, w=360, h=80),
            node("d3", "dec", "destination.length() <= 0 ?", 60, 720, w=360, h=110),
            node("p4", "proc", 'error("The download came back empty")', 520, 745, w=380, h=60),
            node("p5", "proc", "update { DONE, bytes = total = size }", 40, 890, w=400, h=60),
            node("p6", "proc", "current = null · target = null · isRunning = false", 40, 990, w=450, h=60),
            node("e2", "end", "Row DONE — a full bar", 40, 1080, w=290),
            node(
                "p7",
                "proc",
                "destination?.delete()\nupdate { FAILED, error = message }",
                960,
                600,
                w=420,
                h=80,
            ),
            node(
                "p8",
                "proc",
                "current = null · target = null · isRunning = false",
                960,
                740,
                w=450,
                h=60,
            ),
            node("e3", "end", "Row FAILED — the target is gone", 960, 840, w=390),
            node(
                "n1",
                "note",
                "The file handed in is the whole download, so an\n"
                "empty one is a failure rather than a very short\n"
                "video — that is the check, not a size policy.\n\n"
                "A rename when the two paths share a filesystem,\n"
                "a copy when they do not; either way the target\n"
                "only ever holds a finished file.",
                520,
                170,
                w=430,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES — no path"),
            edge("d2", "p3", "NO"),
            edge("p3", "d3"),
            edge("d3", "p4", "YES — empty"),
            edge("d3", "p5", "NO"),
            edge("p5", "p6"),
            edge("p6", "e2"),
            edge("p2", "p7"),
            edge("p4", "p7"),
            edge("p7", "p8"),
            edge("p8", "e3"),
        ],
    ),
    page(
        "DownloadManager — giving up: fail() · cancelCurrent() · reject()",
        meta="data/DownloadManager.kt — the parts belong to the caller; only the target is this class's",
        h=980,
        nodes=[
            node("s", "start", "fail(message) · cancelCurrent()", 40, 40, w=400),
            node("d1", "dec", "current != null ?", 60, 180, w=280, h=110),
            node("e1", "end", "Return", 480, 195, w=170),
            node("d2", "dec", "which caller ?", 60, 340, w=280, h=110),
            node("p1", "proc", "update { FAILED, error = message }", 40, 520, w=370, h=60),
            node(
                "e2",
                "end",
                "current = null · target = null\nisRunning = false",
                40,
                630,
                w=340,
                h=80,
            ),
            node("p2", "proc", "target?.delete()\nupdate { CANCELLED }", 520, 520, w=310, h=80),
            node(
                "e3",
                "end",
                "current = null · target = null\nisRunning = false",
                520,
                660,
                w=340,
                h=80,
            ),
            node("s2", "start", "reject(videoId, title, kind, message)", 1020, 340, w=420),
            node(
                "p3",
                "proc",
                "add(DownloadItem(FAILED, error = message))",
                1020,
                490,
                w=410,
                h=70,
            ),
            node("e4", "end", "A red row says why, though nothing\nwas ever opened", 1020, 620, w=410, h=80),
            node(
                "n1",
                "note",
                "Neither of these deletes a part file: the fetch\n"
                "that wrote them cleans up its own, whichever\n"
                "way it ends. The one path this class owns is the\n"
                "target named by begin().",
                1020,
                40,
                w=420,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "d2", "YES"),
            edge("d2", "p1", "fail(message)"),
            edge("d2", "p2", "cancelCurrent()"),
            edge("p1", "e2"),
            edge("p2", "e3"),
            edge("s2", "p3"),
            edge("p3", "e4"),
        ],
    ),
    page(
        "DownloadManager.refreshFromDisk() — read the folder, then delete()",
        meta="data/DownloadManager.kt — no index file: the file name is the index",
        h=1180,
        nodes=[
            node("s", "start", "refreshFromDisk()  ·  suspend", 40, 40, w=350),
            node(
                "p0",
                "proc",
                "withContext(Dispatchers.IO) {\n"
                "  every .webm → WebmIndex.index(it)\n"
                "}   ← one pass per file, off the caller's frame",
                40,
                160,
                w=470,
                h=90,
            ),
            node(
                "p1",
                "proc",
                "found = directory.listFiles()\n"
                "  .filter { isFile && extension in {webm, mp4, m4a} }",
                40,
                300,
                w=480,
                h=70,
            ),
            node(
                "p2",
                "proc",
                'stem = nameWithoutExtension\n'
                'kind = stem.endsWith(".audio") || ext == "m4a" ? AUDIO : VIDEO\n'
                'name = stem minus a trailing .audio / .video',
                40,
                420,
                w=520,
                h=90,
            ),
            node("p3", "proc", '(id, title) = splitName(name)   // on " — "', 40, 560, w=400, h=60),
            node(
                "p4",
                "proc",
                "DownloadItem(DONE, bytes = total = file.length(), path = …)",
                40,
                660,
                w=460,
                h=60,
            ),
            node(
                "p5",
                "proc",
                "sortedBy { title.lowercase() }\n"
                "_items = found + live     // live = rows that are not DONE",
                40,
                770,
                w=490,
                h=80,
            ),
            node("e", "end", "The folder and the in-flight rows in one list", 40, 900, w=430),
            node("s2", "start", "delete(item)", 1080, 560, w=200),
            node("p6", "proc", "path.isNotEmpty() → File(path).delete()", 1080, 660, w=390, h=60),
            node(
                "p7",
                "proc",
                "_items = filterNot { same videoId && same path }",
                1080,
                770,
                w=440,
                h=60,
            ),
            node("e5", "end", "Row gone", 1080, 880, w=180),
            node(
                "n1",
                "note",
                "Titles come back from the file name, so a\n"
                "download survives a restart with nothing to\n"
                "keep in sync. Rows that are not DONE are\n"
                "carried across untouched.\n\n"
                "Only the .webm files are indexed: those were\n"
                "recorded by an older build and carry no\n"
                "seek bar. An MP4 or an M4A written by the\n"
                "muxer is already seekable, so the pass over it\n"
                "would be work with no effect.",
                1080,
                160,
                w=430,
                h=250,
            ),
        ],
        edges=[
            edge("s", "p0"),
            edge("p0", "p1"),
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
        "DownloadItem.fraction · sanitize · splitName · move · extension",
        meta="data/DownloadManager.kt — the small pure helpers",
        h=760,
        nodes=[
            node("r", "group", "data/DownloadManager.kt", 560, 30, w=280, h=60),
            node(
                "g1",
                "group",
                "DownloadItem.fraction\n"
                "total > 0 → bytes / total, clamped to 0…1\n"
                "else      → 0f",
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
                "g4",
                "group",
                "move(from, to)\nrenameTo, else copy then delete",
                40,
                380,
                w=380,
                h=90,
            ),
            node(
                "g5",
                "group",
                'extension(kind)\nAUDIO → "m4a"\nelse  → "mp4"',
                500,
                380,
                w=380,
                h=90,
            ),
            node(
                "n1",
                "note",
                "fraction is what the bar in the Downloads list\n"
                "reads, and it is only ever the byte count: a\n"
                "row whose total is still unknown shows an\n"
                "empty bar rather than a guess.",
                960,
                380,
                w=420,
                h=120,
            ),
        ],
        edges=[
            edge("r", "g1", "", dashed=True),
            edge("r", "g2", "", dashed=True),
            edge("r", "g3", "", dashed=True),
            edge("r", "g4", "", dashed=True),
            edge("r", "g5", "", dashed=True),
        ],
    ),
]



# ------------------------------------------------------------- webm indexing


PAGES["data_WebmIndex"] = [
    page(
        "WebmIndex.needsIndex(file): Boolean",
        meta="data/WebmIndex.kt — four reads and two seeks decide everything",
        w=1500,
        h=1080,
        nodes=[
            node("s", "start", "needsIndex(file)", 40, 40, w=300),
            node("d1", "dec", "isFile &&\nlength >= 1024 ?", 55, 160, w=320, h=110),
            node("e1", "end", "Return false — nothing to look at", 520, 175, w=390),
            node(
                "p1",
                "proc",
                "Src(file) — a 256 KiB sliding window,\na file handle and no more",
                40,
                320,
                w=440,
                h=70,
            ),
            node("d2", "dec", "the first id is EBML\nand its size is known ?", 55, 430, w=380, h=110),
            node("e2", "end", "Return false — not a recording", 600, 445, w=340),
            node("d3", "dec", "the next id is Segment ?", 55, 590, w=340, h=110),
            node("e3", "end", "Return false — no Segment to index", 540, 605, w=380),
            node(
                "p2",
                "proc",
                "read the Segment's declared size:\nall-one bits mean “I do not know how long I am”",
                40,
                740,
                w=500,
                h=70,
            ),
            node("d4", "dec", "that size is unknown ?", 55, 850, w=340, h=110),
            node("e4", "end", "Return true — it needs an index", 520, 865, w=380),
            node("e5", "end", "Return false — already indexed", 960, 880, w=340),
            node(
                "n1",
                "note",
                "Every failure — a missing file, junk bytes, a\n"
                "read that runs off the end — comes back as\n"
                "false through one catch (Throwable):\n"
                "the caller runs this over a whole folder.",
                1000,
                160,
                w=440,
                h=130,
            ),
            node(
                "n2",
                "note",
                "A recorder file always says “unknown”, because\n"
                "the recorder never learns the total. Anything\n"
                "that knew it — ffmpeg, or this object on an\n"
                "earlier run — wrote a real number there, and\n"
                "that single number is the whole test.",
                1000,
                360,
                w=440,
                h=160,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "e2", "NO"),
            edge("d2", "d3", "YES"),
            edge("d3", "e3", "NO"),
            edge("d3", "p2", "YES"),
            edge("p2", "d4"),
            edge("d4", "e4", "YES"),
            edge("d4", "e5", "NO"),
        ],
    ),
    page(
        "WebmIndex.index(file): Boolean",
        meta="data/WebmIndex.kt — the original is replaced only after the whole rewrite lands",
        w=1560,
        h=1120,
        nodes=[
            node("s", "start", "index(file)", 40, 40, w=260),
            node("d1", "dec", "needsIndex(file) ?", 55, 160, w=320, h=110),
            node("e1", "end", "Return false — nothing to do", 520, 175, w=340),
            node(
                "p1",
                "proc",
                'temp = File(parent, ".<name>.index")\ntemp.delete()   // an older attempt',
                40,
                320,
                w=470,
                h=70,
            ),
            node(
                "p2",
                "proc",
                "Src(file).use { src -> rewrite(src, temp) }",
                40,
                430,
                w=440,
                h=60,
            ),
            node("d2", "dec", "wrote && temp.isFile()\n&& temp.length() > 0 ?", 55, 540, w=400, h=110),
            node("p3", "proc", "temp.delete()", 620, 565, w=220, h=60),
            node("e2", "end", "Return false — the original is intact", 600, 670, w=410),
            node(
                "p4",
                "proc",
                "temp.renameTo(file) — the same folder,\nso the filesystem swaps it atomically",
                40,
                700,
                w=470,
                h=70,
            ),
            node("d3", "dec", "the rename took ?", 55, 820, w=320, h=110),
            node("e3", "end", "Return true — the file can be seeked now", 40, 960, w=430),
            node("e4", "end", "Return false — temp cleaned up", 660, 960, w=380),
            node(
                "n1",
                "note",
                "There is no window where the file does not\n"
                "exist: the new bytes are complete on disk\n"
                "before the name moves to them.",
                1080,
                160,
                w=440,
                h=110,
            ),
            node(
                "n2",
                "note",
                "The whole body is one try/catch — a full disk,\n"
                "a truncated file or a bug deletes the temp\n"
                "and returns false, so a failure never leaves\n"
                "a half-written index in place of a recording\n"
                "that still played.",
                1080,
                320,
                w=440,
                h=160,
            ),
            node(
                "n3",
                "note",
                "A second run is free: the moment the Segment\n"
                "has a size, needsIndex is false, so a folder\n"
                "pass costs four reads per file after the\n"
                "first time.",
                1080,
                540,
                w=440,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "p2"),
            edge("p2", "d2"),
            edge("d2", "p3", "NO"),
            edge("d2", "p4", "YES"),
            edge("p4", "d3"),
            edge("d3", "e4", "NO"),
            edge("d3", "e3", "YES"),
            edge("p3", "e2"),
        ],
    ),
    page(
        "WebmIndex.scan(src): Front",
        meta="data/WebmIndex.kt — one pass, honouring the sizes the file declares",
        w=2060,
        h=1260,
        nodes=[
            node("s", "start", "scan(src)", 40, 40, w=220),
            node(
                "p1",
                "proc",
                "read the EBML header → ebmlLength; the id there must be Segment",
                40,
                150,
                w=500,
                h=60,
            ),
            node("d1", "dec", "an element header reads\nat this offset ?", 55, 270, w=380, h=110),
            node(
                "e1",
                "end",
                "Stop — a header stub: the recorder was cut off,\nkeep every element already walked",
                560,
                285,
                w=490,
            ),
            node(
                "d2",
                "dec",
                "size known &&\ndataStart + size > length ?",
                55,
                420,
                w=400,
                h=110,
            ),
            node("e3", "end", "Stop — the element cannot fit", 580, 435, w=380),
            node("d3", "dec", "which element ?", 55, 570, w=320, h=150),
            node(
                "p2",
                "proc",
                "ID_CLUSTER → walkCluster(dataStart, bound)\n"
                "Cluster(dataStart, len, timecode, lastRelative)\n"
                "seek(end)",
                40,
                790,
                w=490,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "ID_INFO → walkInfo\ncopy every child but Duration",
                560,
                790,
                w=440,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "ID_TRACKS\ntracks = Piece(…)\nvideoTrack = readVideoTrack(…)",
                1050,
                790,
                w=440,
                h=90,
            ),
            node(
                "p5",
                "proc",
                "anything else\nothers += Piece(…)",
                1540,
                790,
                w=380,
                h=90,
            ),
            node("d4", "dec", "another element\nbefore the end ?", 780, 990, w=380, h=110),
            node("e2", "end", "Return Front(…)", 780, 1140, w=280),
            node(
                "n1",
                "note",
                "The map this builds has to be the map a player\n"
                "would build, or the offsets written into the\n"
                "Cues would point at nothing. It copies\n"
                "nothing it could not read.",
                1140,
                270,
                w=440,
                h=130,
            ),
            node(
                "n2",
                "note",
                "A Cluster is open-ended: it ends where the\n"
                "next top-level element begins. That is why a\n"
                "Cluster id at an element boundary starts the\n"
                "next one instead of ending the walk.",
                1080,
                1030,
                w=440,
                h=130,
            ),
            node(
                "n3",
                "note",
                "A cluster's Timecode and the largest block\n"
                "time inside it are between them the\n"
                "recording's local length — Duration is the\n"
                "largest of the two over all the clusters.",
                560,
                1030,
                w=440,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "e1", "NO — the file stops here"),
            edge("d1", "d2", "YES"),
            edge("d2", "e3", "YES — too big to be real"),
            edge("d2", "d3", "NO"),
            edge("d3", "p2", "ID_CLUSTER"),
            edge("d3", "p3", "ID_INFO"),
            edge("d3", "p4", "ID_TRACKS"),
            edge("d3", "p5", "other"),
            edge("p2", "d4"),
            edge("p3", "d4"),
            edge("p4", "d4"),
            edge("p5", "d4"),
            edge("d4", "d1", "YES — next element"),
            edge("d4", "e2", "NO — the file ends"),
        ],
    ),
    page(
        "WebmIndex.rewrite(src, target): Boolean",
        meta="data/WebmIndex.kt — the same media, in the shape ffmpeg would have written",
        w=1700,
        h=1580,
        nodes=[
            node("s", "start", "rewrite(src, target)", 40, 40, w=340),
            node(
                "p0",
                "proc",
                "front = scan(src)\nclusters.isEmpty() → return false",
                40,
                150,
                w=460,
                h=70,
            ),
            node(
                "p1",
                "proc",
                "duration = max over clusters of\ntimecode + lastRelative",
                40,
                260,
                w=460,
                h=70,
            ),
            node(
                "p2",
                "proc",
                "measure a SeekHead with placeholder positions\n— every position is 8 bytes, so the size is final",
                40,
                370,
                w=520,
                h=70,
            ),
            node(
                "p3",
                "proc",
                "infoAt · tracksAt · cuesAt from the measured\nhead plus the lengths of the pieces",
                40,
                480,
                w=520,
                h=70,
            ),
            node(
                "d1",
                "dec",
                "the real SeekHead measures\nthe same as the placeholder ?",
                55,
                600,
                w=460,
                h=110,
            ),
            node(
                "e1",
                "end",
                "throw IOException — never write an index\nwhose offsets might be a byte out",
                640,
                615,
                w=480,
            ),
            node(
                "p4",
                "proc",
                "cues = buildCues(front, firstClusterAt)\n"
                "one CuePoint per Cluster — CueTime = its Timecode,\n"
                "CueTrack = the video track",
                40,
                760,
                w=520,
                h=90,
            ),
            node(
                "p5",
                "proc",
                "segmentLength = head + info + tracks + others\n+ clusters + cues   → a size the header can hold",
                40,
                890,
                w=520,
                h=70,
            ),
            node(
                "p6",
                "proc",
                "write the front matter:\n"
                "EBML header verbatim · Segment id + a real size\n"
                "SeekHead → Info Tracks Cues\n"
                "Info = its old children + a float64 Duration\n"
                "Tracks verbatim · every other top-level element",
                40,
                1000,
                w=560,
                h=140,
            ),
            node(
                "p7",
                "proc",
                "each Cluster: id + an 8-byte size,\nthen its payload copied byte for byte",
                40,
                1180,
                w=490,
                h=80,
            ),
            node("p8", "proc", "the Cues table last", 40, 1300, w=300, h=60),
            node("e2", "end", "Return true — no media byte was touched", 40, 1400, w=450),
            node(
                "n1",
                "note",
                "Nothing is re-encoded or re-timed: every block\n"
                "keeps its own timestamps and the payload is\n"
                "copied straight out of the file. The rewrite\n"
                "only adds headers and a Cues table, so the\n"
                "recording is exactly as long as it was.",
                640,
                150,
                w=460,
                h=140,
            ),
            node(
                "n2",
                "note",
                "A Cluster header is 12 bytes here, always: one\n"
                "that changed width would move every Cue\n"
                "position computed above it. The offsets are\n"
                "computed, never measured afterwards.",
                1140,
                150,
                w=460,
                h=120,
            ),
            node(
                "n3",
                "note",
                "The placeholder pass exists because the\n"
                "SeekHead has to contain its own length:\n"
                "measure the structure first, then fill in.",
                640,
                480,
                w=460,
                h=110,
            ),
            node(
                "n4",
                "note",
                "Duration is written in the file's own timecode\n"
                "units (TimecodeScale = 1 ms per tick), which is\n"
                "how a player reads it back — 24.861 s for the\n"
                "first recording that needed all of this.",
                640,
                780,
                w=460,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p0"),
            edge("p0", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p4", "YES"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "p7"),
            edge("p7", "p8"),
            edge("p8", "e2"),
        ],
    ),
]
