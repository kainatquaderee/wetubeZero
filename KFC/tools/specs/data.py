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
                "write(next): prefs.edit()\n  .putBoolean/putInt/putFloat/putString ×22\n  .apply()",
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
        "AppSettings — the 22 persisted fields",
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
                "Shell\npremiumChrome · holdToSpeed\nkeepScreenOn · startPage · downloadLimitMb\ndisclaimerAccepted · guest",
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
        h=1180,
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
                "runCatching { WebmIndex.index(target) }\n"
                "the recorder wrote no index: no Duration,\nno Cues, an open-ended Segment",
                40,
                740,
                w=460,
                h=90,
            ),
            node(
                "p4b",
                "proc",
                "DONE · bytes = total = target.length()\nprogress = 1   → report 100 %",
                40,
                900,
                w=460,
                h=80,
            ),
            node("e3", "end", "current = null — return", 40, 1030, w=290),
            node(
                "p4",
                "proc",
                'temp.delete()\nFAILED "Could not finish the file"',
                620,
                900,
                w=360,
                h=80,
            ),
            node("e4", "end", "current = null — return", 620, 1030, w=290),
            node(
                "n1",
                "note",
                "A short recording is a short video, not a\n"
                "failure — only an empty one is.\n\n"
                "The row turns DONE only after the temp file has\n"
                "been renamed into place *and* WebmIndex has\n"
                "given it a seek bar, so a half-written or\n"
                "unseekable file never looks finished.",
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
            edge("p3", "p4b"),
            edge("p4b", "e3"),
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
        "DownloadManager.refreshFromDisk() — index the folder, then read it",
        meta="data/DownloadManager.kt — no index file: the file name is the index",
        h=1180,
        nodes=[
            node("s", "start", "refreshFromDisk()  ·  suspend", 40, 40, w=330),
            node(
                "p0",
                "proc",
                "withContext(Dispatchers.IO) {\n"
                "  every .webm / .mp4 / .m4a → WebmIndex.index(it)\n"
                "}   ← one pass per file, off the caller's frame",
                40,
                160,
                w=500,
                h=90,
            ),
            node(
                "p1",
                "proc",
                "found = directory.listFiles()\n"
                "  .filter { isFile && extension in {webm, mp4, m4a} }",
                40,
                300,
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
                420,
                w=500,
                h=90,
            ),
            node("p3", "proc", '(id, title) = splitName(name)   // on " — "', 40, 560, w=400, h=60),
            node(
                "p4",
                "proc",
                "DownloadItem(DONE, bytes = total = file.length(),\nprogress = 1, path = …)",
                40,
                660,
                w=440,
                h=70,
            ),
            node(
                "p5",
                "proc",
                "sortedBy { title.lowercase() }\n"
                "_items = found + live     // live = rows that are not DONE",
                40,
                780,
                w=470,
                h=80,
            ),
            node("e", "end", "Folder and in-flight rows in one list", 40, 910, w=350),
            node("s2", "start", "delete(item)", 1080, 560, w=190),
            node(
                "p6",
                "proc",
                "path.isNotEmpty() → File(path).delete()",
                1080,
                660,
                w=370,
                h=60,
            ),
            node(
                "p7",
                "proc",
                "_items = filterNot { same videoId && same path }",
                1080,
                770,
                w=420,
                h=60,
            ),
            node("e5", "end", "Row gone", 1080, 880, w=160),
            node(
                "n1",
                "note",
                "Titles come back from the file name, so a\n"
                "download survives a restart with no index\n"
                "to keep in sync. Rows still RUNNING are\n"
                "carried across untouched.\n\n"
                "The indexing pass is what makes an older\n"
                "download seekable: a file written before\n"
                "WebmIndex existed is fixed in place here,\n"
                "and a second pass over it is a no-op.",
                1080,
                160,
                w=380,
                h=190,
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
