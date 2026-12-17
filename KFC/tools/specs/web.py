"""web/ — the GeckoView engine and the native <-> page bridge."""

from gen import edge, node, page

PAGES = {}

# ---------------------------------------------------------------- engine

PAGES["web_PageEngine"] = [
    page(
        "WebEngine.init(activity)",
        meta="web/WebEngine.kt — one GeckoView session for the whole process, created once",
        h=1330,
        nodes=[
            node("s", "start", "WebEngine.init(activity)", 40, 40),
            node(
                "p1",
                "proc",
                "sessionSettings:\n"
                "  USER_AGENT_MODE_MOBILE\n"
                "  userAgentOverride(MOBILE_UA)\n"
                "session = GeckoSession(...)\n"
                "  .open(Bridge.runtime)",
                40,
                150,
                w=400,
                h=130,
            ),
            node(
                "p2",
                "proc",
                "contentDelegate = PageContent()\n"
                "progressDelegate = PageProgress()\n"
                "navigationDelegate = PageNavigation()\n"
                "permissionDelegate = PagePermission()\n"
                "// no evaluateJavascript, no\n// addJavascriptInterface exist here",
                40,
                330,
                w=400,
                h=140,
            ),
            node(
                "p3",
                "proc",
                "webExtensionController.ensureBuiltIn(\n"
                '  "resource://android/assets/\n'
                '   web_extensions/wetubezero/", id)\n'
                "// installs the MAIN-world bridge once",
                40,
                520,
                w=400,
                h=130,
            ),
            node(
                "p4",
                "proc",
                "view = GeckoView(context)\nview.setSession(session)\n// MATCH_PARENT · keepScreenOn",
                40,
                700,
                w=380,
                h=100,
            ),
            node(
                "p5",
                "proc",
                "runtime.settings.contentBlocking\n"
                "  .setCookieBehavior(\n"
                "    guest ? ACCEPT_NONE : ACCEPT_ALL)",
                40,
                840,
                w=400,
                h=100,
            ),
            node("p6", "proc", "load(startPageUrl(settings))", 40, 980, w=300, h=60),
            node("e", "end", "Page running", 40, 1080, w=200),
            node(
                "n1",
                "note",
                "A bundled WebExtension in the MAIN world is\n"
                "what replaces the old document-start hook:\n"
                "its content script runs at document_start,\n"
                "so the visibility spoof and the settings\n"
                "are already installed when the player boots\n"
                "— and the engine has no JS-injection API\n"
                "of its own to do it any other way.",
                540,
                150,
                w=380,
                h=160,
            ),
            node(
                "n2",
                "note",
                "The instance is owned by ZeroApp and lent\n"
                "to Compose, which re-parents it between\n"
                "slots instead of recreating it. That is\n"
                "why rotation never interrupts playback.",
                540,
                470,
                w=340,
                h=110,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e"),
        ],
    ),
    page(
        "WebEngine.cmd(name, argJson)",
        meta="web/WebEngine.kt — every control path in the app funnels through here",
        h=1000,
        nodes=[
            node("s", "start", "cmd(name, argJson)", 40, 40),
            node(
                "d0",
                "dec",
                "play/playpause and\n!player.playing and ready ?",
                55,
                150,
                w=330,
                h=120,
            ),
            node(
                "e0",
                "end",
                "touchPlayer { dispatch(...) }\n// the command rides the touch",
                490,
                160,
                w=330,
                h=80,
            ),
            node("p1", "proc", "dispatch(name, argJson)", 40, 330, w=300, h=60),
            node("d1", "dec", "ready ?", 55, 430, w=200, h=110),
            node(
                "p2",
                "proc",
                "pending queue (MAX_PENDING)\nreplayed when the page says ready",
                470,
                440,
                w=330,
                h=80,
            ),
            node(
                "p3",
                "proc",
                'Bridge.send(JSONObject()\n  .put("cmd", name)\n  .put("argJson", argJson))',
                470,
                570,
                w=370,
                h=110,
            ),
            node("d2", "dec", "send returned true ?", 55, 620, w=300, h=110),
            node(
                "e1",
                "end",
                "log 'bridge not open'\n// the extension still holds it",
                470,
                730,
                w=340,
                h=80,
            ),
            node("e2", "end", "Command delivered", 40, 790, w=260),
            node(
                "n1",
                "note",
                "Two waits live here. The pending queue\n"
                "covers the page not being ready, and\n"
                "Bridge.send covers the extension's port\n"
                "not being open yet. Neither loses a\n"
                "command: the extension's background holds\n"
                "anything sent before the page links.",
                940,
                300,
                w=350,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "e0", "YES"),
            edge("d0", "p1", "NO"),
            edge("p1", "d1"),
            edge("d1", "p2", "NO"),
            edge("d1", "p3", "YES"),
            edge("p2", "p3"),
            edge("p3", "d2"),
            edge("d2", "e2", "YES"),
            edge("d2", "e1", "NO"),
        ],
    ),
    page(
        "WebEngine.request(name, argJson, onResult)",
        meta="web/WebEngine.kt — the two host questions the page must answer: target and player",
        h=760,
        nodes=[
            node("s", "start", "request(name, argJson, onResult)", 40, 40, w=380),
            node("p1", "proc", "id = nextRequestId++\nreplies[id] = onResult", 40, 160, w=340, h=66),
            node(
                "p3",
                "proc",
                'Bridge.send({id, cmd, argJson})',
                40,
                280,
                w=340,
                h=60,
            ),
            node("d1", "dec", "channel open ?", 55, 400, w=260, h=110),
            node("e1", "end", "onResult(\"\") at once\n// no channel to wait on", 470, 410, w=320),
            node(
                "p2",
                "proc",
                "arm REPLY_TIMEOUT_MS (2 s):\nif unanswered, onResult(\"\")",
                40,
                560,
                w=380,
                h=80,
            ),
            node("e2", "end", "handle() resolves it on {type:'reply', id, result}", 40, 690, w=520),
            node(
                "n1",
                "note",
                "Only target and player need an answer:\n"
                "both name a rectangle the host must touch.\n"
                "A page that never answers still yields the\n"
                "empty result, so the caller's fallback runs\n"
                "instead of the tap hanging.",
                660,
                400,
                w=380,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p3"),
            edge("p3", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p2", "YES"),
            edge("p2", "e2"),
        ],
    ),
    page(
        "WebEngine.displayMode(mode)",
        meta="web/WebEngine.kt — one page, four roles; the host decides which",
        h=1000,
        nodes=[
            node("s", "start", "displayMode(mode)", 40, 40),
            node("d1", "dec", "mode ?", 55, 150),
            node(
                "p1",
                "proc",
                "BROWSE\nhtml.classList = [wz-browse]\nour chrome over YouTube's content",
                470,
                120,
                w=330,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "WATCH\nhtml.classList = [wz-watch]\nvideo box only: no masthead, chips,\ncomments or related rail",
                470,
                240,
                w=330,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "MINI\nhtml.classList = [wz-mini]\nonly the video, host sizes the box",
                470,
                370,
                w=330,
                h=80,
            ),
            node(
                "p4",
                "proc",
                "AUDIO\nhtml.classList = [wz-audio]\nvideo opacity 0, layout collapsed,\nsound untouched",
                470,
                490,
                w=330,
                h=80,
            ),
            node(
                "p5",
                "proc",
                "single JS call mutates classList once\nso the page reflows exactly once",
                470,
                610,
                w=330,
                h=66,
            ),
            node("e", "end", "Mode applied", 470, 720, w=200),
            node(
                "n1",
                "note",
                "Resizing the view is what reflows\n"
                "the page, so a 180x101 box plus .wz-mini is\n"
                "a real, still-playing mini player: the same\n"
                "<video> element, not a thumbnail and not a\n"
                "second load.",
                900,
                150,
                w=330,
                h=140,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "BROWSE"),
            edge("d1", "p2", "WATCH"),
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
        "spoofVisibility() — why background audio works",
        meta="web/WebEngine.kt + app/src/main/assets/web_extensions/wetubezero/page.js spoofVisibility() — the non-Premium background-play workaround",
        h=900,
        nodes=[
            node("s", "start", "document start script", 40, 40),
            node(
                "p1",
                "proc",
                "Object.defineProperty(document, 'visibilityState',\n"
                "  { get: () => 'visible' })",
                40,
                160,
                w=400,
                h=66,
            ),
            node(
                "p2",
                "proc",
                "Object.defineProperty(document, 'hidden',\n  { get: () => false })",
                40,
                270,
                w=400,
                h=66,
            ),
            node(
                "p3",
                "proc",
                "window.addEventListener('visibilitychange',\n"
                "  e => e.stopImmediatePropagation(), true)",
                40,
                380,
                w=400,
                h=66,
            ),
            node(
                "p4",
                "proc",
                "host side: never call webView.onPause();\ncall webView.resumeTimers() in onStop\nand pauseTimers() only when audio is off",
                40,
                490,
                w=400,
                h=90,
            ),
            node(
                "e",
                "end",
                "YouTube's 'paused while hidden' path never fires",
                40,
                640,
                w=330,
            ),
            node(
                "n1",
                "note",
                "YouTube pauses non-Premium playback in the\n"
                "background by watching the Page Visibility\n"
                "API. Spoofing these three properties, and\n"
                "never pausing the view, is what makes\n"
                "background audio work without a paid\n"
                "account — it is the whole trick.",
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
            edge("p3", "p4"),
            edge("p4", "e"),
        ],
    ),
    page(
        "WebEngine.onReport(json) — the 1 s tick",
        meta="web/WebEngine.kt ← app/src/main/assets/web_extensions/wetubezero/page.js report()",
        h=1000,
        nodes=[
            node("s", "start", "onReport(json)", 40, 40),
            node(
                "p1",
                "proc",
                "videoId, title, channel, positionMs, durationMs,\n"
                "quality, captions, adPlaying, volume, likes, stalled",
                40,
                160,
                w=400,
                h=80,
            ),
            node("d1", "dec", "videoId changed ?", 55, 300, w=250, h=110),
            node(
                "p2",
                "proc",
                "apply per-video settings, fetch SponsorBlock\n"
                "segments and the dislike count, ask for\n"
                "MediaSession metadata, start PlaybackService",
                490,
                270,
                w=370,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "refresh the scrubber, the notification progress\n"
                "and the ad badge\n"
                "startPendingPlay(page)   // spend an armed autoplay's touch",
                40,
                470,
                w=430,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "healPlayback(page, stalled)\n"
                "// the recovery ladder — the page reports the dead\n"
                "// shape, the host is the only one who can touch it",
                40,
                620,
                w=430,
                h=90,
            ),
            node("e", "end", "UI state current", 40, 780, w=200),
            node(
                "n1",
                "note",
                "One tick drives the native overlay, the media\n"
                "notification and the SponsorBlock skip loop,\n"
                "so there is exactly one source of truth for\n"
                "where playback is.",
                560,
                470,
                w=340,
                h=110,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES"),
            edge("d1", "p3", "NO"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "e"),
        ],
    ),
    page(
        "WebEngine.startDownload(videoId, title, kind)",
        meta="web/WebEngine.kt — a download is a recording, so the picture has to run",
        h=950,
        nodes=[
            node("s", "start", "startDownload(videoId, title, kind)", 40, 40, w=380),
            node("p1", "proc", "val id = videoId.ifBlank { return }", 40, 170, w=380, h=60),
            node("d1", "dec", "recording ?", 55, 280, w=240, h=110),
            node("e0", "end", "downloads.reject(id, title, kind,\n\"Another download is already running\")", 470, 290, w=390, h=80),
            node("d2", "dec", "downloads.begin(id, title, kind) ?", 55, 440, w=330, h=120),
            node("e1", "end", "false → row already exists, return", 470, 460, w=350, h=70),
            node("d3", "dec", "_player.value.playing ?", 55, 620, w=300, h=110),
            node("p2", "proc", "beginRecording(kind)", 470, 630, w=300, h=60),
            node(
                "p3",
                "proc",
                'cmd("play")\n'
                "// the same synthetic tap every other play goes through",
                470,
                740,
                w=380,
                h=80,
            ),
            node(
                "p4",
                "proc",
                "main.postDelayed({ beginRecording(kind) }, DL_PLAY_SETTLE_MS = 1_400L)",
                470,
                860,
                w=440,
                h=70,
            ),
            node("e2", "end", "recorder attached to a running picture", 940, 630, w=390, h=70),
            node(
                "n1",
                "note",
                "There is no URL to fetch: the mobile player is\n"
                "fed through SABR, so it names no address, and\n"
                "the addresses StreamResolver mints are refused\n"
                "by googlevideo without a proof-of-origin token\n"
                "we cannot produce. The only thing that certainly\n"
                "has the media is the element already playing it.",
                940,
                170,
                w=400,
                h=170,
            ),
            node(
                "n2",
                "note",
                "A paused element yields no frames and no samples,\n"
                "so the recorder would write a valid, empty file —\n"
                "worse than an honest error. Hence the play tap and\n"
                "the settle delay before anything is attached.",
                940,
                360,
                w=400,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "e1", "NO"),
            edge("d2", "d3", "YES"),
            edge("d3", "p2", "YES — already running"),
            edge("d3", "p3", "NO — paused"),
            edge("p3", "p4"),
            edge("p4", "p2"),
            edge("p2", "e2"),
        ],
    ),
    page(
        "beginRecording(kind) — the host side of the recorder",
        meta="web/WebEngine.kt — the page records, this coroutine pulls",
        h=1000,
        nodes=[
            node("s", "start", "beginRecording(kind)", 40, 40, w=320),
            node("d0", "dec", "recording || !downloads.isRunning ?", 55, 170, w=330, h=120),
            node("e0", "end", "return — nothing to do", 470, 180, w=270),
            node("p1", "proc", "recording = true", 40, 340, w=260, h=60),
            node(
                "p2",
                "proc",
                "while (recReply.tryReceive().isSuccess) { }\n"
                "// drain — a chunk from an abandoned run is encoded\n"
                "// asynchronously and can outlive its recorder",
                40,
                450,
                w=430,
                h=110,
            ),
            node("p3", "proc", "recJob = scope.launch {\n  var pageStopped = false", 40, 610, w=430, h=70),
            node(
                "p4",
                "proc",
                'val which = if (kind == AUDIO) "audio" else "video"\n'
                'cmdText("recordStart", which)   // cmd() injects raw JS,\n'
                "                               // so the arg arrives quoted",
                40,
                730,
                w=430,
                h=110,
            ),
            node("e1", "end", "→ the pull loop", 40, 890, w=250),
            node(
                "n1",
                "note",
                "One reply per pull: the host asks for the next batch\n"
                "only once it has written the previous one, so a slow\n"
                "disk throttles the page instead of growing a queue\n"
                "in memory.",
                540,
                340,
                w=400,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "e0", "YES"),
            edge("d0", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "e1"),
        ],
    ),
    page(
        "the pull loop — record-chunk / -idle / -done / -error",
        meta="web/WebEngine.kt — the loop starts the page's recorder and writes whatever it hands back",
        h=1250,
        nodes=[
            node("s", "start", "loop: cmd(\"recordPull\")", 40, 40, w=340),
            node(
                "p1",
                "proc",
                "reply = withTimeoutOrNull(REC_PULL_TIMEOUT_MS = 20_000L)\n"
                "          { recReply.receive() }",
                40,
                160,
                w=430,
                h=90,
            ),
            node("d1", "dec", "reply == null ?", 55, 300, w=250, h=110),
            node("d2", "dec", "downloads.bytesWritten > 0L ?", 470, 290, w=310, h=110),
            node("e1", "end", "downloads.complete()\nkeep the real capture", 900, 200, w=330, h=80),
            node("e2", "end", "downloads.fail(\"The page stopped answering\")", 900, 320, w=400, h=80),
            node("d3", "dec", "reply.type ?", 55, 480, w=280, h=200),
            node(
                "p2",
                "proc",
                "record-chunk\n"
                "  writeChunk(reply.b64)",
                470,
                430,
                w=340,
                h=80,
            ),
            node("p3", "proc", "record-idle\n  delay(REC_IDLE_MS = 400L)", 470, 550, w=340, h=80),
            node(
                "p4",
                "proc",
                "record-done\n"
                "  pageStopped = true\n"
                "  downloads.complete()",
                470,
                670,
                w=340,
                h=100,
            ),
            node(
                "p5",
                "proc",
                "anything else (record-error)\n"
                "  downloads.fail(message ?: \"Recording failed\")",
                470,
                810,
                w=400,
                h=100,
            ),
            node(
                "p6",
                "proc",
                "writeChunk(b64) → false stops the loop:\n"
                "Base64.decode(b64) → downloads.append(\n"
                "  bytes, recordFraction())\n"
                "recordFraction() = positionMs / durationMs\n"
                "  coerced to 0..1, or -1 when duration is unknown",
                900,
                430,
                w=430,
                h=170,
            ),
            node(
                "p7",
                "proc",
                "finally {\n"
                "  if (!pageStopped) cmd(\"recordStop\")\n"
                "  recording = false\n"
                "}",
                900,
                640,
                w=430,
                h=110,
            ),
            node("e3", "end", "job ends, row settled", 900, 800, w=280),
            node(
                "n1",
                "note",
                "pageStopped is set only by record-done. Every other\n"
                "exit leaves the page's MediaRecorder running, and\n"
                "its queue only drains when this loop pulls — so the\n"
                "run must tell the page to stop, or the recorder\n"
                "keeps buffering one-second blobs nothing will read.",
                40,
                780,
                w=400,
                h=170,
            ),
            node(
                "n2",
                "note",
                "An empty batch is normal and is also the delay: the\n"
                "page is asked again only to stay back-pressured, so\n"
                "an idle reply costs 400 ms and nothing else.",
                40,
                980,
                w=400,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "d2", "YES — page went quiet"),
            edge("d2", "e1", "YES"),
            edge("d2", "e2", "NO"),
            edge("d1", "d3", "NO"),
            edge("d3", "p2", "record-chunk"),
            edge("d3", "p3", "record-idle"),
            edge("d3", "p4", "record-done"),
            edge("d3", "p5", "else → record-error"),
            edge("p2", "p6"),
            edge("p6", "s", "true — pull the next batch", dashed=True),
            edge("p3", "s", "", dashed=True),
            edge("p4", "p7"),
            edge("p5", "p7"),
            edge("p7", "e3"),
        ],
    ),
    page(
        "finishDownload / cancelDownload / abandonRecording",
        meta="web/WebEngine.kt — three ways to end a recording, three very different outcomes",
        h=1000,
        nodes=[
            node("s", "start", "how did the recording end ?", 40, 40, w=380),
            node(
                "g1",
                "group",
                "finishDownload() — the stop button\n"
                "  if (recording) cmd(\"recordStop\")\n"
                "  the page flushes its last chunk, the file is\n"
                "  closed where it stands, the row becomes\n"
                "  deletable like any other",
                40,
                170,
                w=450,
                h=170,
            ),
            node(
                "g2",
                "group",
                "cancelDownload() — throw the partial file away\n"
                "  cmd(\"recordStop\"); recJob?.cancel(); recJob = null\n"
                "  recording = false; downloads.cancelCurrent()",
                40,
                380,
                w=450,
                h=140,
            ),
            node(
                "g3",
                "group",
                "abandonRecording(reason) — the page half is gone\n"
                "  (onReady again: a reload, or a full load when a\n"
                "  related video was tapped. The recorder died with\n"
                "  that document.)\n"
                "  cancel the job, then: bytesWritten > 0 →\n"
                "  downloads.complete(); else downloads.fail(reason)",
                40,
                560,
                w=450,
                h=200,
            ),
            node("e", "end", "row reflects what actually happened", 40, 810, w=400),
            node(
                "n1",
                "note",
                "deliberately not cancelDownload: the bytes on disk\n"
                "are a real capture of a video that really played,\n"
                "so they are closed as a finished file instead of\n"
                "being deleted.",
                560,
                380,
                w=400,
                h=150,
            ),
            node(
                "n2",
                "note",
                "A recording only ends on its own when the video\n"
                "does, which is what makes finishDownload the stop\n"
                "button as much as the finish button.",
                560,
                560,
                w=400,
                h=150,
            ),
        ],
        edges=[
            edge("s", "g1", "", dashed=True),
            edge("s", "g2", "", dashed=True),
            edge("s", "g3", "", dashed=True),
            edge("g1", "e", "", dashed=True),
            edge("g2", "e", "", dashed=True),
            edge("g3", "e", "", dashed=True),
        ],
    ),
]

PAGES["web_PageEngine"] += [
    page(
        "tap(name) / tapAt(x, y, cssWidth) / tapCss — a real touch on the page's own control",
        meta="web/WebEngine.kt — the page answers with a rect; the touch is dispatched along a finger's path",
        h=1250,
        nodes=[
            node("s", "start", "tap(name)", 40, 40, w=240),
            node("sa", "start", "tapAt(x, y, cssWidth)\n// Google's chooser rows have no name to ask for", 620, 40, w=440),
            node("p1", "proc", 'tapQuery("target", quote(name))', 40, 150, w=360, h=60),
            node(
                "p2",
                "proc",
                'main.post { send("String((window.__wz &&\n'
                "  window.__wz.cmd({cmd:'target',arg:<name>}))||'')\")\n"
                '  { raw -> tapCss(raw.trim(\'"\', \' \')) } }',
                40,
                260,
                w=560,
                h=110,
            ),
            node("d1", "dec", "rect parses as x,y,cssWidth ?", 55, 420, w=330, h=120),
            node("e0", "end", "false — nothing tapped", 500, 440, w=280),
            node(
                "p3",
                "proc",
                "scale = view.width / cssWidth\n"
                "if (cssWidth <= 0f || x < 0f || y < 0f) return false\n"
                "if (view.width <= 0 || view.height <= 0) return false\n"
                "if (x*scale > view.width || y*scale > view.height) return false",
                55,
                590,
                w=620,
                h=100,
            ),
            node(
                "p4",
                "proc",
                "ACTION_DOWN at (x*scale, y*scale)\n"
                "ACTION_UP   at +50 ms\n"
                "view.dispatchTouchEvent(...)",
                55,
                740,
                w=460,
                h=90,
            ),
            node("e1", "end", "true", 55, 880, w=140),
            node(
                "n1",
                "note",
                "A JavaScript .click() carries no user gesture, so\n"
                "YouTube's handlers refuse it: a trusted tap on the\n"
                "subscribe pill opens YouTube's own sheet, while\n"
                ".click() does nothing at all.",
                840,
                150,
                w=440,
                h=140,
            ),
            node(
                "n2",
                "note",
                "The page command 'target' hides nothing with\n"
                "`display` — the rect must stay measurable even while\n"
                "our own layer is the only thing on screen. Names:\n"
                "subscribe, channel, like, dislike, share, more, and\n"
                "the shorts-* variants.",
                840,
                330,
                w=440,
                h=170,
            ),
            node(
                "n3",
                "note",
                "tapAt is the same dispatcher without the naming\n"
                "step, and tapCss is a thin parser in front of it, so\n"
                "every trusted touch in the app funnels through one\n"
                "place. Switching a Google account uses it: the\n"
                "chooser row's centre arrives with the row, because\n"
                "the switch is Google's own POST on Google's own\n"
                "token and cannot be forged from Kotlin.",
                840,
                530,
                w=440,
                h=190,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "e0", "NO"),
            edge("d1", "p3", "YES"),
            edge("p3", "p4"),
            edge("p4", "e1"),
            edge("sa", "p3", "skips the naming step"),
        ],
    ),
    page(
        "touchPlayer(after) / tapCentre() — a touch with no control to aim at",
        meta="web/WebEngine.kt — the activation tap, and the centre touch a parked Short needs",
        h=1150,
        nodes=[
            node("s", "start", "touchPlayer(after)", 40, 40, w=300),
            node(
                "p1",
                "proc",
                "(function(){ tapGuardUntil = now + TAP_GUARD_MS;\n"
                " p = #movie_player || video; if (!p) return null;\n"
                " r = p.getBoundingClientRect(); if (!r.w||!r.h) return null;\n"
                ' return "<cx>,<cy>,<innerWidth>" })()',
                40,
                150,
                w=620,
                h=120,
            ),
            node("d1", "dec", "tapCss(rect) ok ?", 55, 330, w=260, h=110),
            node(
                "p2",
                "proc",
                "main.postDelayed(after, TAP_SETTLE_MS)\n"
                "// the page's own tap lands first, then we assert",
                55,
                480,
                w=470,
                h=80,
            ),
            node("e1", "end", "after() ran", 55, 610, w=200),
            node("p3", "proc", "after()   // no rect: nothing to tap", 540, 340, w=340, h=70),
            node(
                "p4",
                "proc",
                "tapCentre()\n"
                "// a parked Short has no rect: the touch goes to\n"
                "// the middle of the window\n"
                "ACTION_DOWN / ACTION_UP at view centre",
                40,
                760,
                w=470,
                h=140,
            ),
            node("e2", "end", "the carousel finishes its handover", 40, 950, w=340),
            node(
                "n1",
                "note",
                "The tap is spent by the page — YouTube's own player\n"
                "toggles, and its pause landed a moment *after* our\n"
                'play started, which read as "play does nothing".\n'
                "So `after` runs once the page has finished with the\n"
                "tap and asserts the state instead of racing it.",
                720,
                150,
                w=440,
                h=180,
            ),
            node(
                "n2",
                "note",
                "The guard is armed in the same evaluation that reads\n"
                "the rect, so it is already true when the tap lands. It\n"
                'keeps the tap from being read as "expand the mini\n'
                'player" when the player is the small box.',
                720,
                360,
                w=440,
                h=150,
            ),
            node(
                "n3",
                "note",
                "tapCentre is the one touch a parked Short needs: it\n"
                "only has to be real and land on the page, and the item\n"
                "that fills the window is what is under it.",
                720,
                700,
                w=440,
                h=140,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES"),
            edge("d1", "p3", "NO"),
            edge("p2", "e1"),
            edge("s", "p4", "", dashed=True),
            edge("p4", "e2"),
        ],
    ),
    page(
        "unstickShort(videoId) — one centre touch per parked Short",
        meta="web/WebEngine.kt — the host's answer to a shorts-stall report",
        h=860,
        nodes=[
            node("s", "start", "unstickShort(videoId)", 40, 40, w=340),
            node("d1", "dec", "videoId != stallShortId ?", 55, 150, w=300, h=110),
            node("p1", "proc", "stallShortId = videoId\nstallTappedAt = 0", 480, 150, w=320, h=70),
            node(
                "d2",
                "dec",
                "now - stallTappedAt <\nSHORTS_STALL_COOLDOWN_MS (3000) ?",
                55,
                330,
                w=420,
                h=130,
            ),
            node("e0", "end", "return — no second tap", 540, 350, w=300),
            node("p2", "proc", "stallTappedAt = now\ntapCentre()", 55, 500, w=300, h=70),
            node("e1", "end", "the Short's handover completes", 55, 620, w=340),
            node(
                "n1",
                "note",
                "The page goes on reporting while the player is parked,\n"
                'and a second tap that landed after the first one\n'
                'worked would be read as "pause the Short I just\n'
                'started". The cooldown is per Short: the clock resets\n'
                "when the id changes.",
                600,
                500,
                w=440,
                h=180,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "d2", "NO"),
            edge("p1", "d2"),
            edge("d2", "e0", "YES"),
            edge("d2", "p2", "NO"),
            edge("p2", "e1"),
        ],
    ),
    page(
        "applyKind(kind) — the document changed shape",
        meta="web/WebEngine.kt — told once per change, never on a repeat tick",
        h=900,
        nodes=[
            node("s", "start", "applyKind(kind)", 40, 40, w=280),
            node("d1", "dec", "kind empty || kind == lastKind ?", 55, 150, w=360, h=120),
            node("e0", "end", "return — only a change is news", 560, 170, w=340),
            node("p1", "proc", "lastKind = kind", 55, 330, w=260, h=50),
            node("d2", "dec", 'kind != "shorts" ?', 55, 430, w=280, h=110),
            node(
                "p2",
                "proc",
                '_short.value = null\nstallShortId = ""; stallTappedAt = 0',
                520,
                430,
                w=340,
                h=80,
            ),
            node("d3", "dec", 'kind != "channel" ?', 55, 610, w=280, h=110),
            node("p3", "proc", "_channel.value = null", 520, 610, w=280, h=60),
            node(
                "p4",
                "proc",
                "_events.tryEmit(PageEvent.Kind(kind))",
                55,
                780,
                w=380,
                h=60,
            ),
            node("e1", "end", "the host re-costumes", 55, 880, w=250),
            node(
                "n1",
                "note",
                "The state tick repeats the kind every second, and a\n"
                "host that navigated on each one would fight itself.\n"
                "The two page-scoped panels (the Short, the channel)\n"
                "belong to the page that reported them; nothing else\n"
                "may keep drawing them.",
                700,
                150,
                w=440,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES"),
            edge("d2", "d3", "NO"),
            edge("p2", "d3"),
            edge("d3", "p3", "YES"),
            edge("d3", "p4", "NO"),
            edge("p3", "p4"),
            edge("p4", "e1"),
        ],
    ),
    page(
        "openVideo(id) — the rail hop, host side",
        meta="web/WebEngine.kt — the page makes the hop, the host remembers the id to tap play",
        h=1020,
        nodes=[
            node("s", "start", "openVideo(id)", 40, 40, w=260),
            node(
                "p1",
                "proc",
                "pendingPlayId = id\npendingPlayUntil = now + AUTOPLAY_MS",
                40,
                150,
                w=420,
                h=70,
            ),
            node("d1", "dec", "ready ?", 55, 280, w=180, h=110),
            node(
                "p2",
                "proc",
                "load(watchUrl(id))\n"
                "// nothing to hop through yet; the host loads it\n"
                "// directly, which is the old behaviour",
                480,
                280,
                w=420,
                h=90,
            ),
            node(
                "p3",
                "proc",
                'cmdText("open", id)\n'
                "// the page clicks its own rail link and the\n"
                "// document, its router and its <video> survive",
                55,
                460,
                w=480,
                h=90,
            ),
            node("e1", "end", "the rail jumps without a YouTube boot", 55, 610, w=380),
            node("e2", "end", "fresh document loads", 480, 420, w=260),
            node(
                "n1",
                "note",
                "Before the page is up there is nothing to hop through,\n"
                "and queueing the command would make the caller's video\n"
                "wait for a home page it does not want.",
                640,
                610,
                w=440,
                h=150,
            ),
            node(
                "n2",
                "note",
                "pendingPlayId is the handshake: a programmatic\n"
                "anchor.click() is a real SPA nav but does NOT\n"
                "autoplay, so the host taps the player itself once the\n"
                "page reports the new video (requestPlay).",
                640,
                790,
                w=440,
                h=160,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "NO"),
            edge("d1", "p3", "YES"),
            edge("p3", "e1"),
            edge("p2", "e2"),
        ],
    ),
    page(
        "WebEngine.healPlayback(page, stalled) — the recovery ladder",
        meta="web/WebEngine.kt — called from applyState, the one thing that can revive a dead player",
        h=2200,
        nodes=[
            node(
                "s",
                "start",
                "healPlayback(page, stalled)   // every applyState, once a second",
                40,
                40,
                w=500,
            ),
            node("d0", "dec", "page.playing ?", 55, 140, w=260, h=110),
            node(
                "p0",
                "proc",
                "healSince = now\n"
                "healPositionMs = page.positionMs\n"
                "clearHeal()\n"
                "// alive: where it is matters, because a player that has\n"
                "// given up reports zero and a later recovery resumes here",
                460,
                130,
                w=560,
                h=120,
            ),
            node("e0", "end", "nothing to heal", 460, 300, w=260),
            node("p1", "proc", "clearHeal()", 60, 320, w=240, h=56),
            node(
                "d1",
                "dec",
                "!stalled || videoId == \"\" || audio.active ?",
                55,
                430,
                w=420,
                h=130,
            ),
            node(
                "e1",
                "end",
                "not ours — a healthy page, a page with no video,\n"
                "or the fallback owning the sound",
                560,
                450,
                w=420,
                h=64,
            ),
            node(
                "p2",
                "proc",
                "if (id != healId) {\n"
                "  healId = id; healTries = 0; healPositionMs = 0L\n"
                "  healSince = now; healAt = now + HEAL_QUIET_MS\n"
                "}\n"
                "// a new video gets its own budget, and HEAL_QUIET_MS\n"
                "// of grace before the first rung",
                40,
                610,
                w=520,
                h=140,
            ),
            node(
                "p3",
                "proc",
                "if (now - healSince >= HEAL_HEALTHY_MS) healTries = 0\n"
                "// a picture that has moved for 5 s healed itself:\n"
                "// the budget starts again at rung one",
                40,
                790,
                w=520,
                h=110,
            ),
            node("d2", "dec", "healTries >= HEAL_MAX_TRIES ?", 55, 950, w=340, h=116),
            node(
                "p4",
                "proc",
                "setHealing(false)\n"
                "// out of rungs: YouTube's own card goes back up and\n"
                "// stays. A message beats a black rectangle we keep hitting.",
                460,
                930,
                w=560,
                h=100,
            ),
            node("e2", "end", "hand it back", 460, 1080, w=260),
            node(
                "d3",
                "dec",
                "pendingPlayId == id || now < healAt ?",
                560,
                1140,
                w=380,
                h=120,
            ),
            node(
                "e3",
                "end",
                "wait — an armed autoplay already owns this second,\n"
                "and one rung per HEAL_STEP_MS",
                1000,
                1150,
                w=440,
                h=64,
            ),
            node(
                "p5",
                "proc",
                "healTries++\nhealAt = now + HEAL_STEP_MS\nsetHealing(true)   // cmd('healing', true): card out of the way",
                40,
                1300,
                w=560,
                h=100,
            ),
            node("d4", "dec", "healTries ?", 55, 1440, w=280, h=110),
            node(
                "p6",
                "proc",
                "1, 2 -> cmd(\"play\")\n"
                "// the gesture-gated play every press uses —\n"
                "// the rung that actually fixes this",
                460,
                1300,
                w=460,
                h=110,
            ),
            node(
                "p7",
                "proc",
                "3, 4 -> cmd(\"recue\", seconds(healPositionMs))\n"
                "        cmd(\"play\")\n"
                "// rebuild a source that has gone dead at the second\n"
                "// it died on, then spend the touch on it",
                460,
                1450,
                w=520,
                h=120,
            ),
            node(
                "p8",
                "proc",
                "else -> openFresh(id)\n"
                "  pendingPlayId = id\n"
                "  pendingPlayUntil = now + AUTOPLAY_MS\n"
                "  load(watchUrl(id) + (at > 0 ? \"&t=\" + at + \"s\" : \"\"))\n"
                "// the last rung, and the only one that reaches a page\n"
                "// whose player object is the dead part: startPendingPlay\n"
                "// spends the touch the moment the new document reports it",
                40,
                1620,
                w=600,
                h=160,
            ),
            node("e4", "end", "one rung of the ladder", 40, 1830, w=340),
            node(
                "n1",
                "note",
                "The ladder lives on the host because the fix is a real\n"
                "touch, and only the host can dispatch one. The page\n"
                "sees the dead shape and reports it; it cannot revive\n"
                "it. See playbackStalled in the page half.",
                1060,
                140,
                w=460,
                h=170,
            ),
            node(
                "n2",
                "note",
                "healPositionMs is the last second the picture was\n"
                "moving, remembered while it was healthy. A player that\n"
                "has failed reports currentTime 0, so re-cueing from the\n"
                "player directly would restart the video.",
                1060,
                360,
                w=460,
                h=160,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "p0", "YES"),
            edge("p0", "e0"),
            edge("d0", "d1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "e1"),
            edge("d1", "p2", "NO"),
            edge("p2", "p3"),
            edge("p3", "d2"),
            edge("d2", "p4", "YES"),
            edge("p4", "e2"),
            edge("d2", "d3", "NO"),
            edge("d3", "e3", "YES"),
            edge("d3", "p5", "NO"),
            edge("p5", "d4"),
            edge("d4", "p6", "1 or 2"),
            edge("d4", "p7", "3 or 4"),
            edge("d4", "p8", "5"),
            edge("p6", "e4"),
            edge("p7", "e4"),
            edge("p8", "e4"),
        ],
    ),
]
# ----------------------------------------------------------------- bridge

PAGES["web_Bridge"] = [
    page(
        "Bridge — the process runtime and the native port",
        meta="web/Bridge.kt — the only channel between the app and the page",
        h=1150,
        nodes=[
            node("s", "start", "Bridge.start(app)", 40, 40, w=280),
            node(
                "p1",
                "proc",
                "settings = GeckoRuntimeSettings\n"
                "  .javaScriptEnabled(true)\n"
                "  .consoleOutput(true)\n"
                "runtime = GeckoRuntime.create(app, settings)",
                40,
                160,
                w=400,
                h=110,
            ),
            node(
                "p2",
                "proc",
                "webExtensionController.ensureBuiltIn(\n"
                '  "resource://android/assets/\n'
                '   web_extensions/wetubezero/", EXT_ID)',
                40,
                320,
                w=420,
                h=100,
            ),
            node(
                "p3",
                "proc",
                "extension.setMessageDelegate(Native,\n"
                '  NATIVE_APP = "wetubezero.bridge")',
                40,
                470,
                w=420,
                h=80,
            ),
            node("e1", "end", "Runtime live, extension installing", 40, 600, w=380),
            node(
                "p4",
                "proc",
                "onConnect(port):\n"
                "  port.setDelegate(Replies)\n"
                "  this.port = port\n"
                "  main.post { onPortOpen?() }",
                40,
                730,
                w=420,
                h=110,
            ),
            node(
                "p5",
                "proc",
                "onPortMessage(m):\n"
                "  main.post { onMessage?(m) }",
                40,
                890,
                w=420,
                h=80,
            ),
            node("e2", "end", "A page message reaches WebEngine", 40, 1010, w=420),
            node(
                "n1",
                "note",
                "One runtime, one port, both built once.\n"
                "Building the runtime in a Gecko content,\n"
                "GPU or crash process would walk into the\n"
                "engine's own startup, so it is created\n"
                "only in the default process, guarded by\n"
                "the process name ZeroApp reads.",
                540,
                160,
                w=380,
                h=160,
            ),
            node(
                "n2",
                "note",
                "Everything crosses a thread here: onConnect\n"
                "and onPortMessage arrive off the main\n"
                "thread, and Bridge posts to main before\n"
                "calling the engine. send() is the only\n"
                "other direction, and it returns false until\n"
                "the port exists — the engine retries.",
                540,
                390,
                w=380,
                h=160,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e1"),
            edge("e1", "p4"),
            edge("p4", "p5"),
            edge("p5", "e2"),
        ],
    ),
]

# ------------------------------------------------------- the bundled extension
#
# GeckoView has no `evaluateJavascript` and no `addJavascriptInterface`, so the
# app and the page meet through ONE bundled WebExtension at
# app/src/main/assets/web_extensions/wetubezero/.  Its files are their own .kfc
# diagrams here: the manifest that wires the worlds, the isolated relay, the
# background script that owns the native port and the request-layer ad blocker,
# and the MAIN-world page script (the largest one, below).

PAGES["assets_web_extensions_wetubezero_manifest"] = [
    page(
        "manifest.json — which world each script runs in",
        meta="assets/web_extensions/wetubezero/manifest.json — MV3, two worlds at document_start",
        h=900,
        nodes=[
            node("s", "start", "ensureBuiltIn(EXT_URI, EXT_ID)", 40, 40, w=400),
            node(
                "p1",
                "proc",
                'gecko.id = "dev.wetube.zero"\n'
                "permissions: nativeMessaging,\n"
                "  geckoViewAddons, webRequest,\n"
                "  webRequestBlocking\n"
                'host_permissions: "*://*/*"',
                40,
                160,
                w=420,
                h=140,
            ),
            node(
                "p2",
                "proc",
                "background: bg.js\n// owns the native port",
                40,
                340,
                w=380,
                h=80,
            ),
            node(
                "p3",
                "proc",
                "content_scripts:\n"
                "  relay.js  matches *://*/*\n"
                "    run_at document_start\n"
                "  page.js   matches *://*/*\n"
                "    run_at document_start, world MAIN",
                40,
                470,
                w=420,
                h=140,
            ),
            node("e", "end", "Three scripts, two worlds, one channel", 40, 660, w=420),
            node(
                "n1",
                "note",
                "The MAIN world is required, not optional:\n"
                "the page reads ytInitialData / ytcfg, and\n"
                "the visibility spoof must override\n"
                "document.hidden where the page sees it.\n"
                "host_permissions is what lets the blocker\n"
                "see every request.",
                540,
                160,
                w=380,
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
]

PAGES["assets_web_extensions_wetubezero_relay"] = [
    page(
        "relay.js — the isolated world bridges MAIN and the background",
        meta="assets/web_extensions/wetubezero/relay.js — top frame only, document_start",
        h=1060,
        nodes=[
            node("s", "start", "relay.js", 40, 40, w=200),
            node("d0", "dec", "window.top === window ?", 55, 150, w=300, h=110),
            node("e0", "end", "return\n// a subframe must never\ntake the native port", 520, 160, w=320),
            node(
                "p1",
                "proc",
                "install window 'message' listener\n"
                "  accept e.source === window\n"
                '  accept __wz === "up"',
                40,
                320,
                w=420,
                h=110,
            ),
            node(
                "p2",
                "proc",
                "hello() every 150 ms until any up\n"
                "message is heard (either world may\n"
                "be injected first)",
                40,
                480,
                w=420,
                h=100,
            ),
            node(
                "p3",
                "proc",
                'connect = browser.runtime.connect(\n  { name: "wz" })',
                40,
                630,
                w=420,
                h=80,
            ),
            node("d1", "dec", "opened ?", 55, 760, w=200, h=110),
            node(
                "p4",
                "proc",
                "retry in 250 ms while the\nqueue holds the page's messages",
                460,
                750,
                w=400,
                h=90,
            ),
            node(
                "e1",
                "end",
                "flush the queue · relay up\nonMessage -> postMessage({__wz:'down'})",
                40,
                890,
                w=460,
            ),
            node(
                "n1",
                "note",
                "The page deliberately holds its first\n"
                "message until it sees `hello`, because a\n"
                "postMessage that arrives before the other\n"
                "side listens is gone for good.",
                920,
                300,
                w=360,
                h=140,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "e0", "NO"),
            edge("d0", "p1", "YES"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "d1"),
            edge("d1", "p4", "NO"),
            edge("p4", "e1"),
            edge("d1", "e1", "YES"),
        ],
    ),
]

PAGES["assets_web_extensions_wetubezero_bg"] = [
    page(
        "bg.js — the native port and the request-layer ad blocker",
        meta="assets/web_extensions/wetubezero/bg.js — the only script allowed to talk to the app",
        h=1350,
        nodes=[
            node("s", "start", "bg.js loads", 40, 40, w=240),
            node(
                "d0",
                "dec",
                "webRequest.onBeforeRequest\nadBlock && shouldBlock(url) ?",
                55,
                160,
                w=420,
                h=110,
            ),
            node(
                "p1",
                "proc",
                "countBlocked() 500 ms coalesce\nreturn { cancel: true }",
                520,
                170,
                w=380,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "shouldBlock(url):\n"
                "  hostMatches(host) in HOST_SET,\n"
                "  or on youtube / google an\n"
                "  AD_PATHS match",
                40,
                320,
                w=420,
                h=120,
            ),
            node(
                "p3",
                "proc",
                "connectNative('wetubezero.bridge')\n"
                "retry in 250 ms until it opens",
                40,
                490,
                w=420,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "onMessage(m):\n"
                "  m.ctl === 'adblock' -> adBlock = m.enabled\n"
                "  else sendToPage(m)",
                40,
                630,
                w=420,
                h=110,
            ),
            node(
                "p5",
                "proc",
                'runtime.onConnect(name === "wz"):\n'
                "  page = connection\n"
                "  on message -> sendToNative(m)",
                40,
                790,
                w=420,
                h=110,
            ),
            node(
                "p6",
                "proc",
                "sendToNative / sendToPage:\n"
                "queue (200 / 50) while the far\n"
                "end is not open yet",
                40,
                950,
                w=420,
                h=100,
            ),
            node(
                "e",
                "end",
                "Both channels open lazily,\nneither loses a message",
                40,
                1090,
                w=420,
            ),
            node(
                "n1",
                "note",
                "The rules mirror the old Kotlin\n"
                "AdBlocker.kt exactly: host matched\n"
                "exactly or as a parent domain, path\n"
                "rules only on youtube / google, and\n"
                "video hosts (googlevideo, ytimg,\n"
                "ggpht) are never blocked.",
                540,
                620,
                w=360,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "p1", "YES"),
            edge("d0", "p2", "NO"),
            edge("p1", "p3"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e"),
        ],
    ),
]
# --------------------------------------------------- the MAIN-world page script
#
# app/src/main/assets/web_extensions/wetubezero/page.js — the last file of the
# bundle and by far the biggest: the entry guard, the transport, the DOM readers,
# the settings map, the visibility spoof, playback, cosmesis, the display modes,
# the three loops, the command switch, comments, reporting, the recorder and
# boot(). It is installed in the MAIN world at document_start, so the page it
# patches and the page YouTube sees are one and the same.

PAGES["assets_web_extensions_wetubezero_page"] = [
    page(
        "page.js entry — re-injection guard, IS_YT / IS_TOP / IS_GOOGLE, the boot trigger",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the document-start IIFE, the three constants, and the three things that run before DOMContentLoaded",
        h=1350,
        nodes=[
            node("s", "start", "page.js — document-start IIFE", 40, 40, w=340),
            node("d1", "dec", "window.__wz &&\nwindow.__wz.version === 1 ?", 55, 150, w=320, h=116),
            node(
                "pa",
                "proc",
                "try { window.__wz.refresh() } catch (_) {}\n"
                "// the page's own onPageStarted was the fallback:\n"
                "// settings re-read, boot() re-run, nothing reinstalled",
                500,
                150,
                w=440,
                h=90,
            ),
            node("ea", "end", "return — the existing instance is kept", 500, 310, w=340),
            node("pb", "proc", "var IS_YT = hostname is youtube.com,\nyoutube-nocookie.com or youtu.be", 40, 340, w=400, h=80),
            node(
                "pc",
                "proc",
                "var IS_TOP = try { window.top === window }\n"
                "catch { false }   // a cross-origin frame reads as false",
                40,
                450,
                w=440,
                h=80,
            ),
            node(
                "pc2",
                "proc",
                "var IS_GOOGLE = hostname === 'accounts.google.com'\n"
                "// the chooser and the sign-in form live here",
                40,
                555,
                w=440,
                h=72,
            ),
            node(
                "pd",
                "proc",
                "var state = { mode, audioOnly, bgAudioOnly, audioOnlyInBackground,\n"
                "  nativeControls, sponsorBlock, backgroundPlayback, sponsorCategories,\n"
                "  sponsorSegments, lastSegmentIdx, showDislikes, hideShorts, captions,\n"
                "  speed, quality, adSkip, tapGuardUntil, held, recording }\n"
                "// held = the pause the host asked for; a new video clears it",
                40,
                665,
                w=580,
                h=130,
            ),
            node("pe", "proc", "window.__wz = { version: 1, state, cmd, refresh }", 40, 825, w=440, h=60),
            node(
                "pf",
                "proc",
                "if (IS_YT) { spoofVisibility(); applySettings(readSettings()); }\n"
                "// the two things that have to precede YouTube's own first script",
                40,
                915,
                w=560,
                h=80,
            ),
            node("d2", "dec", "document.readyState === 'loading' ?", 55, 1030, w=340, h=116),
            node("pg", "proc", "document.addEventListener('DOMContentLoaded', boot)", 520, 1020, w=440, h=60),
            node("ph", "proc", "boot()   // the document is already parsed", 520, 1130, w=400, h=60),
            node("eb", "end", "boot() has run — the page is live", 40, 1230, w=420),
            node(
                "n1",
                "note",
                "Installed in every frame, but only the top one acts: IS_TOP\n"
                "gates boot() and post(). YouTube keeps a hidden\n"
                "accounts.google.com passive-login frame alive, and its bare\n"
                "Error 401 page has a title and no player — unfiltered it would\n"
                "overwrite the video title once a second.",
                1080,
                150,
                w=460,
                h=170,
            ),
            node(
                "n2",
                "note",
                "The document-start script blocks page load while it executes,\n"
                "so the early part above is deliberately small. Everything\n"
                "else is parsed but idle until DOMContentLoaded.",
                1080,
                370,
                w=460,
                h=130,
            ),
            node(
                "n3",
                "note",
                "The injection is registered for every origin, so the same\n"
                "script lands on accounts.google.com. There IS_GOOGLE keeps\n"
                "YouTube's work out of the way: no style install, no display\n"
                "mode, no 1 s report — a `google` marker and the accounts\n"
                "reporter instead. cmd() answers '' on that page.",
                1080,
                530,
                w=460,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "pa", "YES — already installed"),
            edge("pa", "ea"),
            edge("d1", "pb", "NO"),
            edge("pb", "pc"),
            edge("pc", "pc2"),
            edge("pc2", "pd"),
            edge("pd", "pe"),
            edge("pe", "pf"),
            edge("pf", "d2"),
            edge("d2", "pg", "YES — still parsing"),
            edge("d2", "ph", "NO"),
            edge("pg", "eb"),
            edge("ph", "eb"),
        ],
    ),
    page(
        "video() / currentVideoId() / shortsId() / title() / channel() / player()",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the six DOM readers every other function leans on",
        h=1050,
        nodes=[
            node("s", "start", "the DOM readers", 40, 40, w=280),
            node("p1", "proc", "video()   document.querySelector('video')", 40, 160, w=380, h=60),
            node(
                "p2",
                "proc",
                "currentVideoId()\n"
                "  pathname starts with '/shorts/' -> the third path segment\n"
                "  else -> the URL parameter v\n"
                "  a parse failure -> ''",
                40,
                270,
                w=460,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "shortsId()   pathname matches '/shorts/' + 5 or more word chars\n"
                "  -> the id, or '' — a short is not a video",
                40,
                430,
                w=520,
                h=80,
            ),
            node(
                "p4",
                "proc",
                "title()\n"
                "  h1.ytd-watch-metadata yt-formatted-string, #title h1, .ytp-title-link,\n"
                "  ytm-slim-video-information-renderer h2, h2.slim-video-information-title\n"
                "  -> textContent, else document.title; strip a trailing ' - YouTube'",
                40,
                560,
                w=560,
                h=110,
            ),
            node(
                "p5",
                "proc",
                "channel()\n"
                "  ytm-slim-video-information-renderer a.yt-core-attributed-string-…,\n"
                "  #owner #channel-name a, ytd-channel-name a",
                40,
                720,
                w=520,
                h=100,
            ),
            node("p6", "proc", "player()   document.getElementById('movie_player')", 40, 870, w=420, h=60),
            node("e", "end", "every name the rest of the script uses", 40, 970, w=420),
            node(
                "n1",
                "note",
                "shortsId() and currentVideoId() differ on purpose: a Short has an\n"
                "id but is not a video, so the rail, the per-video re-apply and the\n"
                "recorder all read the two separately.",
                660,
                160,
                w=450,
                h=120,
            ),
            node(
                "n2",
                "note",
                "title() falls back to document.title and then strips ' - YouTube':\n"
                "that suffix is the page's own, and it is what a hidden subframe\n"
                "would otherwise contribute — but post() already refuses subframes.",
                660,
                320,
                w=450,
                h=120,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e"),
        ],
    ),
    page(
        "post() / log() / readSettings() — the page to host channel",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — post() / readSettings(), and why a subframe can never poison the state",
        h=1080,
        nodes=[
            node("s", "start", "post(obj) / log(message) / readSettings()", 40, 40, w=420),
            node("p1", "proc", "post(): if (!IS_TOP) return", 40, 160, w=300, h=60),
            node("p2", "proc", "b = bridge()   window.WeTubeZero || null\nif (!b || typeof b.post !== 'function') return", 40, 260, w=440, h=80),
            node("p3", "proc", "obj.top = 1   // the host rejects anything without it", 40, 380, w=440, h=60),
            node(
                "p4",
                "proc",
                "b.post(JSON.stringify(obj))   // inside try/catch:\n"
                "a value that cannot be stringified must not break the page",
                40,
                480,
                w=460,
                h=80,
            ),
            node("p5", "proc", "log(message)   post({ type: 'log', message: String(message) })", 40, 610, w=480, h=60),
            node(
                "p6",
                "proc",
                "readSettings()\n"
                "  b = bridge(); !b || !b.getSettings -> null\n"
                "  JSON.parse(b.getSettings() || 'null');\n"
                "  a parse failure -> null",
                40,
                710,
                w=460,
                h=120,
            ),
            node("e", "end", "the host owns the state; the page only reports", 40, 880, w=440),
            node(
                "n1",
                "note",
                "The bridge is top-frame only on both sides: the page stamps\n"
                "top = 1 and the host rejects any message without\n"
                "it. YouTube's hidden accounts.google.com frame answers with a\n"
                "bare Error 401 page — a title and no player — and unfiltered\n"
                "it would overwrite the video title and drag the reported\n"
                "position back to zero once a second.",
                600,
                160,
                w=460,
                h=190,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e"),
        ],
    ),
    page(
        "applySettings(s) — the one settings map",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — host keys translated into state, and the player-stateful ones re-applied lazily",
        h=1050,
        nodes=[
            node("s", "start", "applySettings(s)   // entry, refresh(), cmd('settings')", 40, 40, w=440),
            node("d1", "dec", "!s ?", 55, 160, w=200, h=110),
            node("e0", "end", "return — nothing to apply", 440, 170, w=300),
            node(
                "g1",
                "group",
                "audioOnly             state.audioOnly\n"
                "audioOnlyInBackground state.audioOnlyInBackground\n"
                "premiumChrome         state.nativeControls\n"
                "backgroundPlayback    state.backgroundPlayback\n"
                "sponsorBlockEnabled   state.sponsorBlock\n"
                "sponsorCategories     state.sponsorCategories (Array)\n"
                "showDislikes          state.showDislikes\n"
                "adAutoSkip            state.adSkip\n"
                "hideShorts            state.hideShorts + installShortsStyle()\n"
                "captionsEnabled       state.captions\n"
                "playbackSpeed         state.speed\n"
                "videoQuality          state.quality",
                40,
                320,
                w=540,
                h=280,
            ),
            node("p2", "proc", "applyAudioOnly()\napplyDisplayMode()", 40, 640, w=300, h=80),
            node(
                "p3",
                "proc",
                "setSpeed(state.speed)\nsetCaptions(state.captions)\nsetQuality(state.quality)\n"
                "// lazily — the player may not exist yet",
                40,
                760,
                w=420,
                h=100,
            ),
            node("e", "end", "settings live; the next applyPerVideo() re-asserts them", 40, 910, w=460),
            node(
                "n1",
                "note",
                "Every key is optional and type-checked: an unknown or malformed\n"
                "payload leaves the previous value alone instead of resetting the\n"
                "app to defaults.",
                640,
                160,
                w=440,
                h=110,
            ),
            node(
                "n2",
                "note",
                "This is the only place the host's setting names exist. The page\n"
                "never reads SharedPreferences; it asks the bridge and the host\n"
                "answers with JSON.",
                640,
                310,
                w=440,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "g1", "NO"),
            edge("g1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
    page(
        "spoofVisibility() — the document-start lie",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the Page Visibility spoof, plus web/WebEngine.kt never pausing the view",
        h=1150,
        nodes=[
            node("s", "start", "spoofVisibility()   // IS_YT, before YouTube's scripts", 40, 40, w=460),
            node(
                "p1",
                "proc",
                "Object.defineProperty(document, 'visibilityState',\n  { configurable: true, get: () => 'visible' })",
                40,
                160,
                w=460,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "Object.defineProperty(document, 'hidden',\n  { configurable: true, get: () => false })",
                40,
                270,
                w=460,
                h=80,
            ),
            node(
                "p3",
                "proc",
                "the same two lies on 'webkitVisibilityState' and 'webkitHidden'",
                40,
                380,
                w=460,
                h=60,
            ),
            node("p4", "proc", "document.hasFocus = function () { return true; }", 40, 470, w=440, h=60),
            node(
                "p5",
                "proc",
                "window.addEventListener('visibilitychange',\n  e => e.stopImmediatePropagation(), true)",
                40,
                560,
                w=460,
                h=80,
            ),
            node(
                "p6",
                "proc",
                "window.addEventListener('blur',\n  e => e.stopImmediatePropagation(), true)",
                40,
                670,
                w=460,
                h=80,
            ),
            node("e", "end", "the player is told it is visible and focused, always", 40, 790, w=460),
            node(
                "n1",
                "note",
                "All of it inside one try/catch: an engine that refuses\n"
                "defineProperty still boots — it just loses background audio.",
                600,
                160,
                w=440,
                h=100,
            ),
            node(
                "n2",
                "note",
                "Host side: webView.onPause() is never called, and timers are\n"
                "paused only while audio is off.\n\n"
                "YouTube pauses non-Premium playback the moment it believes the\n"
                "tab is hidden, so the properties have to be already lying before\n"
                "the player object is constructed. That timing — not the CSS — is\n"
                "what makes background audio work without a paid account.",
                600,
                300,
                w=440,
                h=210,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e"),
        ],
    ),
    page(
        "startPlay() / stopPlay() — starting playback is not video.play()",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — playVideo() first, the bare element second, both silent on failure",
        h=900,
        nodes=[
            node("s", "start", "startPlay() / stopPlay()", 40, 40, w=360),
            node(
                "p1",
                "proc",
                "player() = #movie_player\n"
                "p.playVideo()   // the player's state machine, not the element",
                40,
                160,
                w=480,
                h=80,
            ),
            node("p2", "proc", "v = video()", 40, 290, w=200, h=60),
            node("d1", "dec", "!v || !v.paused ?", 55, 400, w=260, h=116),
            node("e0", "end", "already playing — return quietly", 520, 410, w=340),
            node(
                "p3",
                "proc",
                "out = v.play()\nif (out && out.catch) out.catch(function () {})",
                40,
                560,
                w=440,
                h=80,
            ),
            node("e1", "end", "return — the host sends the activation tap if it rejects", 40, 690, w=480),

            node("p4", "proc", "p.pauseVideo()\nthen v.pause()\n// both inside try/catch", 900, 160, w=360, h=110),
            node("e2", "end", "paused", 900, 330, w=180),
            node(
                "n1",
                "note",
                "The element is fed by MSE: a bare element play() leaves it sitting\n"
                "at paused with the stream buffered, because the player's own state\n"
                "machine was never told. So the wrapper is asked first, and the\n"
                "element is only the fallback for a page that has a video but no\n"
                "player yet.",
                560,
                570,
                w=470,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p3", "NO"),
            edge("p3", "e1"),
            edge("s", "p4", "", dashed=True),
            edge("p4", "e2"),
        ],
    ),
    page(
        "installStyle() / installShortsStyle() / toast() — the cosmetics",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the wz-style sheet, the hideShorts switch and the floating toast",
        h=1000,
        nodes=[
            node("s", "start", "installStyle() / installShortsStyle() / toast(text)", 40, 40, w=500),
            node(
                "p1",
                "proc",
                "installStyle(): #wz-style already in the document -> return\n"
                "s = document.createElement('style'); s.id = 'wz-style'\n"
                "s.textContent = CSS\n"
                "(document.head || document.documentElement).appendChild(s)",
                40,
                160,
                w=560,
                h=110,
            ),
            node(
                "g1",
                "group",
                "CSS — one sheet, one class per costume\n"
                "  base            html/body/ytm-app background #0B0B0F, .wz-hidden\n"
                "  html.wz-browse  YouTube's header, pivot bar and bottom nav hidden\n"
                "  html.wz-shorts  the short gets the whole screen, chrome out of the way\n"
                "  html.wz-comments  YouTube's own sheet lifted to inset:0, full screen\n"
                "  html.wz-watch   #movie_player fixed at 100vw x 56.25vw; the page's own\n"
                "                  metadata, ad rail and up-next hidden with visibility\n"
                "                  (not display:none — the rail only fills while it has layout)\n"
                "  html.wz-mini    #player-container-id pinned bottom-right at 61vw, its\n"
                "                  own slot hidden, the rail scrolling behind it\n"
                "  html.wz-full    WATCH + the host's fullscreen flag: #movie_player opens\n"
                "                  to 100vw x 100vh, and only the fit inside it is ours\n"
                "                  (object-fit:contain — the box is never sized by us)\n"
                "  html.wz-heal    YouTube's \"Something went wrong. Refresh or try again\n"
                "                  later.\" card hidden while the host's recovery ladder\n"
                "                  works, and back if every rung of it fails\n"
                "  html.wz-audio   the picture goes, the sound never does\n"
                "  html.wz-native  YouTube's bar, gradients and overlays at opacity 0 —\n"
                "                  except the cued thumbnail (the video's own poster) and\n"
                "                  the big play button, which stays tappable",
                40,
                320,
                w=620,
                h=380,
            ),
            node(
                "p2",
                "proc",
                "installShortsStyle()\n"
                "  s = #wz-shorts-style\n"
                "  state.hideShorts -> create and append the reel-shelf, guide-entry,\n"
                "                      Shorts pivot-item rules when absent\n"
                "  else             -> s.remove()",
                40,
                670,
                w=560,
                h=130,
            ),
            node(
                "p3",
                "proc",
                "toast(text)\n"
                "  el = #wz-toast, created on demand\n"
                "  textContent = text; add .wz-show\n"
                "  clearTimeout(el.__wzT)\n"
                "  el.__wzT = setTimeout(remove .wz-show, 1400)",
                40,
                840,
                w=560,
                h=130,
            ),
            node(
                "n1",
                "note",
                "The host never resizes the view to the picture: the watch page\n"
                "pauses under roughly 260 CSS px, which is exactly what a 16:9\n"
                "window would give it. The engine keeps the whole window and the\n"
                "letterboxing happens here.",
                760,
                160,
                w=460,
                h=130,
            ),
            node("e", "end", "the page's look is ours for the rest of the session", 40, 1010, w=500),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "g1"),
            edge("s", "p2", "", dashed=True),
            edge("s", "p3", "", dashed=True),
            edge("p2", "e"),
            edge("p3", "e"),
        ],
    ),
    page(
        "applyDisplayMode() / applyAudioOnly() — one class per mode",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the mode switch and the defensive sibling walk",
        h=1200,
        nodes=[
            node("s", "start", "applyDisplayMode() / applyAudioOnly()", 40, 40, w=440),
            node(
                "p1",
                "proc",
                "applyAudioOnly()\n"
                "root.classList.toggle('wz-audio',\n"
                "  !!(state.audioOnly || state.bgAudioOnly))",
                40,
                160,
                w=440,
                h=110,
            ),
            node(
                "p2",
                "proc",
                "applyDisplayMode()\n"
                "  wz-browse = mode === 'BROWSE'\n"
                "  wz-shorts = !!shortsId()\n"
                "  wz-watch  = mode === 'WATCH'\n"
                "  wz-mini   = mode === 'MINI'\n"
                "  wz-full   = !!state.full && mode === 'WATCH'\n"
                "  wz-audio  = mode === 'AUDIO' || audioOnly || bgAudioOnly\n"
                "  wz-native = (WATCH || MINI) && state.nativeControls",
                40,
                320,
                w=520,
                h=200,
            ),
            node("d1", "dec", "player() exists ?", 55, 570, w=280, h=116),
            node("e0", "end", "the classes alone are the mode", 520, 580, w=340),
            node(
                "p3",
                "proc",
                "host = pl\n"
                "while (host.parentElement &&\n"
                "       host.parentElement.children.length < 2)\n"
                "  host = host.parentElement\n"
                "// walk up to the branch that holds the player",
                40,
                730,
                w=480,
                h=140,
            ),
            node("d2", "dec", "state.mode === 'WATCH' ?", 55, 930, w=320, h=116),
            node(
                "p4",
                "proc",
                "isolate = true\nfor each child of host.parentElement:\n"
                "  the player's branch keeps its class,\n"
                "  every sibling gets .wz-hidden",
                520,
                910,
                w=460,
                h=110,
            ),
            node(
                "p5",
                "proc",
                "isolate = false\nfor each child: c.classList.remove('wz-hidden')\n"
                "// MINI keeps the feed visible — the page's own floating\n"
                "// miniplayer is the thing that gets restyled",
                520,
                1060,
                w=460,
                h=110,
            ),
            node(
                "n1",
                "note",
                "The walk-up is defensive because YouTube reshuffles this tree\n"
                "regularly; the worst case is a sibling that stays visible, never\n"
                "a blank page.",
                1080,
                160,
                w=440,
                h=110,
            ),
            node(
                "n2",
                "note",
                "WATCH is the only mode that hides the page's own furniture. MINI\n"
                "instead pins the page's own #player-container-id, so nothing is\n"
                "navigated and nothing is reloaded — which is why playback\n"
                "survives the tap.",
                1080,
                320,
                w=440,
                h=140,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "e0", "NO — no player yet"),
            edge("d1", "p3", "YES"),
            edge("p3", "d2"),
            edge("d2", "p4", "YES"),
            edge("d2", "p5", "NO"),
        ],
    ),
    page(
        "sponsorTick() — the 250 ms skip loop",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the segments come from the host, the seek happens here",
        h=1150,
        nodes=[
            node("s", "start", "sponsorTick()   // every 250 ms", 40, 40, w=340),
            node("d1", "dec", "!state.sponsorBlock ||\n!state.sponsorSegments.length ?", 55, 160, w=340, h=116),
            node("e0", "end", "nothing to skip", 520, 170, w=260),
            node("p1", "proc", "v = video();  !v -> return", 40, 340, w=300, h=60),
            node(
                "p2",
                "proc",
                "now = v.currentTime\n"
                "scan state.sponsorSegments for\n"
                "  now >= seg.start - 0.35 && now < seg.end - 0.5",
                40,
                440,
                w=480,
                h=100,
            ),
            node("d2", "dec", "a segment matches ?", 55, 600, w=300, h=116),
            node("e1", "end", "wait for the next tick", 520, 610, w=300),
            node("d3", "dec", "i === state.lastSegmentIdx ?", 55, 760, w=340, h=116),
            node("e2", "end", "already skipped this one", 520, 770, w=300),
            node("p3", "proc", "state.lastSegmentIdx = i\nv.currentTime = seg.end", 40, 930, w=380, h=80),
            node(
                "p4",
                "proc",
                "toast('Skipped ' + seg.category with '_' turned into ' ')\n"
                "post({ type: 'sponsor-skip', category: seg.category })",
                40,
                1050,
                w=520,
                h=80,
            ),
            node(
                "n1",
                "note",
                "The 0.35 s pre-roll and 0.5 s tail margin is what keeps the seek\n"
                "from firing a frame early or late; lastSegmentIdx stops it firing\n"
                "twice for the same segment.",
                900,
                440,
                w=440,
                h=120,
            ),
            node(
                "n2",
                "note",
                "The host fetches and caches segments and pushes them in with\n"
                "cmd('sponsor', json). Only the page can seek this precisely, so\n"
                "only the page does the skipping.",
                900,
                600,
                w=440,
                h=120,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "d2"),
            edge("d2", "e1", "NO"),
            edge("d2", "d3", "YES"),
            edge("d3", "e2", "YES"),
            edge("d3", "p3", "NO"),
            edge("p3", "p4"),
        ],
    ),
    page(
        "adAutoSkip() — the 250 ms ad loop",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — click the skip button, or end a short ad outright",
        h=1100,
        nodes=[
            node("s", "start", "adAutoSkip()   // every 250 ms", 40, 40, w=340),
            node("d1", "dec", "!state.adSkip ?", 55, 160, w=260, h=116),
            node("e0", "end", "the user kept the ads", 480, 170, w=300),
            node(
                "p1",
                "proc",
                "p = player()\n"
                "isAd = p has class 'ad-showing' or 'ad-interrupting'",
                40,
                340,
                w=440,
                h=80,
            ),
            node("d2", "dec", "isAd ?", 55, 470, w=220, h=116),
            node("e1", "end", "not an ad — nothing to do", 480, 480, w=320),
            node(
                "d3",
                "dec",
                "a skip button exists ?\n"
                ".ytp-ad-skip-button,\n"
                ".ytp-ad-skip-button-modern,\n"
                ".ytp-skip-ad-button",
                55,
                640,
                w=340,
                h=170,
            ),
            node("p2", "proc", "btn.click()   // the polite way", 520, 650, w=340, h=60),
            node(
                "p3",
                "proc",
                "v = video()\n"
                "if (isFinite(v.duration) && 0 < v.duration < 90)\n"
                "  v.currentTime = v.duration   // an unskippable stub: fast-forward it",
                40,
                870,
                w=540,
                h=110,
            ),
            node(
                "n1",
                "note",
                "Only an ad shorter than 90 s is fast-forwarded; a real ad break is\n"
                "left to click through, so YouTube's own accounting keeps working.",
                900,
                340,
                w=440,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "e1", "NO"),
            edge("d2", "d3", "YES"),
            edge("d3", "p2", "YES"),
            edge("d3", "p3", "NO"),
        ],
    ),
    page(
        "injectDislike(votes) — the Return YouTube Dislike badge",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the count comes from the host, the badge is drawn here",
        h=1100,
        nodes=[
            node("s", "start", "injectDislike(votes)", 40, 40, w=340),
            node("d1", "dec", "!state.showDislikes || !votes ?", 55, 160, w=360, h=116),
            node("e0", "end", "nothing to draw", 520, 170, w=260),
            node(
                "p1",
                "proc",
                "id = currentVideoId()\n"
                "btn = the dislike button\n"
                "  like-button-view-model + dislike-button-view-model button,\n"
                "  dislike-button-view-model button,\n"
                "  button[aria-label*=dislike]",
                40,
                340,
                w=520,
                h=140,
            ),
            node("d2", "dec", "!btn ?", 55, 530, w=220, h=116),
            node("e1", "end", "this page has no dislike button", 480, 540, w=340),
            node("d3", "dec", "btn carries\ndata-wz-dislikes === id ?", 55, 680, w=340, h=130),
            node("e2", "end", "this video's count is already there", 480, 700, w=360),
            node(
                "p2",
                "proc",
                "badge = btn.querySelector('.wz-ryd')\n"
                "or a new span.wz-ryd appended to the button",
                40,
                870,
                w=460,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "badge.textContent = Number(votes.dislikes).toLocaleString()\n"
                "btn.setAttribute('data-wz-dislikes', id)",
                40,
                1000,
                w=520,
                h=80,
            ),
            node(
                "n1",
                "note",
                "The id stamp is the guard against a re-render storm: the count\n"
                "arrives once per video, and only a changed videoId redraws the\n"
                "badge.",
                900,
                340,
                w=440,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "e1", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "e2", "YES"),
            edge("d3", "p2", "NO"),
            edge("p2", "p3"),
        ],
    ),
    page(
        "setCaptions() / setSpeed() / setQuality() / applyPerVideo()",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the player-stateful settings and the pass that re-asserts them",
        h=1100,
        nodes=[
            node("s", "start", "applyPerVideo()", 40, 40, w=280),
            node(
                "p1",
                "proc",
                "state.speed !== 1 -> setSpeed(state.speed)\n"
                "state.captions     -> setCaptions(true)\n"
                "state.quality      -> setQuality(state.quality)\n"
                "applyAudioOnly()\n"
                "installShortsStyle()\n"
                "applyDisplayMode()",
                40,
                160,
                w=460,
                h=170,
            ),
            node("e", "end", "the player matches the settings again", 40, 380, w=440),
            node(
                "p2",
                "proc",
                "setCaptions(on)\n"
                "  b = .ytp-subtitles-button, .ytp-cc-button, button[aria-label*=ubtitle]\n"
                "  state.captions = !!on\n"
                "  read aria-pressed / .ytp-button-active / 'turn off' in the label\n"
                "  pressed !== !!on -> b.click()   // only toggle when it disagrees",
                620,
                160,
                w=560,
                h=150,
            ),
            node("p3", "proc", "toggleCaptions()   setCaptions(!state.captions)", 620, 360, w=460, h=60),
            node(
                "p4",
                "proc",
                "setSpeed(rate)\n  v.playbackRate = rate; state.speed = rate   // inside try/catch",
                620,
                470,
                w=520,
                h=80,
            ),
            node(
                "p5",
                "proc",
                "setQuality(height)\n"
                "  height 0 -> 'auto'   // the user's Auto\n"
                "  else: match height against getAvailableQualityData()'s\n"
                "        qualityLabel, take its quality ('tiny'|'small'|'medium'|\n"
                "        'large'|'hd720' …); no such level -> leave the video alone\n"
                "  setPlaybackQualityRange(level, level)\n"
                "  else setPlaybackQuality(level)   // an engine with only the older API",
                620,
                600,
                w=580,
                h=170,
            ),
            node(
                "n1",
                "note",
                "applyPerVideo() is the idempotent re-assert. It runs on\n"
                "yt-navigate-finish, spfdone and popstate, and four more times over\n"
                "roughly 5 s after report() sees a new videoId, because YouTube\n"
                "navigates internally and the new player object does not exist the\n"
                "instant the URL changes.",
                1180,
                160,
                w=440,
                h=160,
            ),
            node(
                "n2",
                "note",
                "setCaptions() reads the control's current state before clicking it,\n"
                "so re-applying the same setting never toggles captions off.\n"
                "setQuality() has to name a level, not a height: the API accepts\n"
                "'tiny'/'small'/'medium'/'large'/'hd720' and the set depends on the\n"
                "video, so the height is resolved against the levels on offer.",
                1180,
                380,
                w=440,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "e"),
            edge("s", "p2", "", dashed=True),
            edge("p2", "p3"),
            edge("s", "p4", "", dashed=True),
            edge("s", "p5", "", dashed=True),
            edge("p3", "e"),
            edge("p4", "e"),
            edge("p5", "e"),
        ],
    ),
    page(
        "related() / postRelated() — the page's own up-next rail",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — fixed sub-element queries, because WATCH hides the rail",
        h=1050,
        nodes=[
            node("s", "start", "postRelated()", 40, 40, w=260),
            node("d1", "dec", "shortsId() ?", 55, 150, w=220, h=116),
            node("e0", "end", "a short has no rail", 460, 160, w=300),
            node(
                "p1",
                "proc",
                "related():\n"
                "  host = ytm-single-column-watch-next-results-renderer\n"
                "         or ytm-item-section-renderer;  !host -> []\n"
                "  nodes = ytm-video-with-context-renderer, ytm-compact-video-renderer",
                40,
                320,
                w=560,
                h=110,
            ),
            node(
                "p2",
                "proc",
                "per card, at most 20:\n"
                "  a[href*=/watch?v=] -> the v parameter\n"
                "  skip the video already playing\n"
                "  title   = .media-item-headline / yt-formatted-string / h3 / h2\n"
                "  channel = the first .ytmBadgeAndBylineRendererItemByline\n"
                "            or .yt-core-attributed-string\n"
                "  length  = ytm-thumbnail-overlay-time-status-renderer",
                40,
                480,
                w=580,
                h=180,
            ),
            node("p3", "proc", "post({ type: 'related', videoId: currentVideoId(), items })", 40, 710, w=520, h=60),
            node("e", "end", "the native Up next list has something to draw", 40, 820, w=460),
            node(
                "n1",
                "note",
                "Fixed sub-element queries rather than innerText: WATCH hides the\n"
                "rail, and a node that is not being rendered has no line breaks\n"
                "left in its text. Every field is optional — a card with a title\n"
                "and an id is still useful.",
                720,
                150,
                w=460,
                h=140,
            ),
            node(
                "n2",
                "note",
                "report() calls postRelated() once and then twice more at 2 s\n"
                "intervals: the rail renders late and keeps filling in, and three\n"
                "passes catch it without polling the DOM forever.",
                720,
                320,
                w=460,
                h=120,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e"),
        ],
    ),
    page(
        "stepVideo(dir) — prev / next on the page's own queue",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the player element is the real surface; the mobile buttons are only the fallback",
        h=1150,
        nodes=[
            node("s", "start", "stepVideo(dir)", 40, 40, w=260),
            node(
                "d1",
                "dec",
                "p = #movie_player, and it has\nnextVideo / previousVideo ?",
                55,
                150,
                w=340,
                h=150,
            ),
            node(
                "p1",
                "proc",
                "dir > 0 -> p.nextVideo()\ndir < 0 -> p.previousVideo()\nreturn true",
                520,
                170,
                w=340,
                h=90,
            ),
            node(
                "d2",
                "dec",
                ".player-middle-controls-prev-next-button\npresent and without class icon-disable ?",
                55,
                350,
                w=380,
                h=150,
            ),
            node(
                "p2",
                "proc",
                "btns[last] for next, btns[0] for prev\nb.click(); return true",
                520,
                370,
                w=380,
                h=90,
            ),
            node("d3", "dec", "video() exists ?", 55, 560, w=260, h=116),
            node("e0", "end", "return false — nothing to step", 520, 570, w=340),
            node(
                "p3",
                "proc",
                "v.currentTime = 0\n// a lone video: 'previous' restarts the picture,\n// which is what the phone app does",
                40,
                740,
                w=460,
                h=100,
            ),
            node("e", "end", "the page moved to another video", 40, 890, w=400),
            node(
                "n1",
                "note",
                "The desktop selectors (.ytp-next-button / .ytp-prev-button) do not\n"
                "exist on the mobile watch page — the two buttons shipped earlier\n"
                "were dead: a tap returned false and nothing moved. nextVideo()\n"
                "walks the same queue the page is already autoplaying.",
                980,
                170,
                w=460,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "d2", "NO"),
            edge("p1", "e"),
            edge("d2", "p2", "YES"),
            edge("d2", "d3", "NO"),
            edge("p2", "e"),
            edge("d3", "p3", "YES"),
            edge("d3", "e0", "NO"),
            edge("p3", "e"),
        ],
    ),
    page(
        "cmd(message) — the host to page switch",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — one switch, one JSON value back, null when the name is unknown",
        h=1480,
        nodes=[
            node("s", "start", "cmd({ cmd, arg })   // window.__wz.cmd", 40, 40, w=400),
            node("d1", "dec", "IS_YT ?", 55, 160, w=220, h=110),
            node("e0", "end", "'' — Google's page is left alone:\nno class, no player command", 560, 170, w=400),
            node("p1", "proc", "name = message && message.cmd\narg = message ? message.arg : null\nv = video()   // captured once, up front", 40, 320, w=520, h=100),
            node(
                "g1",
                "group",
                "mode      state.mode = upper(arg); applyDisplayMode();\n"
                "          WATCH -> setTimeout(postRelated, 400)      -> true\n"
                "full      state.full = !!arg; applyDisplayMode()     -> true\n"
                "          // the box open to the whole window, host-driven\n"
                "settings  applySettings(arg)                        -> true\n"
                "playpause held = !wasPaused; wasPaused ? startPlay() : stopPlay()\n"
                "play      held = false; startPlay()                 -> true\n"
                "pause     held = true;  stopPlay()                  -> true\n"
                "          // `held` is the pause the host asked for: the host watches\n"
                "          // for a stopped picture it should revive, so it must never\n"
                "          // argue with a pause it asked for itself\n"
                "recue     loadVideoById({ videoId, startSeconds: arg })\n"
                "          // rebuild the dead source in the same document;\n"
                "          // the host's gesture follows in the next breath\n"
                "healing   classList.toggle('wz-heal', !!arg)\n"
                "          // YouTube's own error card, out of the way while the\n"
                "          // host's ladder works and back if it cannot\n"
                "next/prev stepVideo(1) / stepVideo(-1)\n"
                "seek      v.currentTime = max(0, Number(arg) || 0)  -> true\n"
                "seekBy    v.currentTime = max(0, time + Number(arg))\n"
                "speed     setSpeed(Number(arg) || 1)\n"
                "normalSpeed / faster / slower\n"
                "          min(4, rate + 0.25) and max(0.25, rate - 0.25), round2\n"
                "quality   state.quality = Number(arg) || 0; setQuality(it)\n"
                "audioOnly state.audioOnly = !!arg; applyAudioOnly()\n"
                "bgAudio   state.bgAudioOnly = !!arg; applyAudioOnly()\n"
                "captions  a boolean -> setCaptions(arg), else toggleCaptions()\n"
                "          -> the new state.captions\n"
                "theater / rotate   click .ytp-size-button       -> !!sz\n"
                "fullscreen         click .ytp-fullscreen-button -> !!fs\n"
                "pip       togglePip()\n"
                "sponsor   state.sponsorSegments = arg; lastSegmentIdx = -1\n"
                "dislikes  injectDislike(arg)\n"
                "related   postRelated()\n"
                "target    targetRect(arg) -> \"<x>,<y>,<innerWidth>\"\n"
                "          the control's centre, for a real touch\n"
                "open      openVideo(String(arg || ''))    -> 'spa' | 'load' | 'none'\n"
                "comments  comments(String(arg || 'open'))\n"
                "recordStart / recordStop / recordPull   the recorder half (own pages)\n"
                "navigate  location.href = String(arg);  back / forward / reload\n"
                "default   -> null",
                40,
                470,
                w=660,
                h=840,
            ),
            node("e", "end", "the host gets the page's answer", 40, 1350, w=400),
            node(
                "n1",
                "note",
                "The names come from the native side only — those are the messages\n"
                "web/WebEngine.kt sends — so this switch is the app's complete wire\n"
                "format, not a public API.",
                780,
                320,
                w=440,
                h=120,
            ),
            node(
                "n2",
                "note",
                "Almost every case answers synchronously so the host never has to\n"
                "guess: cmd('playpause') returns the new paused state, cmd('captions')\n"
                "the new caption state, cmd('next') whether the page moved at all.",
                780,
                480,
                w=440,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "NO — Google's page"),
            edge("d1", "p1", "YES"),
            edge("p1", "g1"),
            edge("g1", "e"),
        ],
    ),
    page(
        "comments() — YouTube's own sheet, promoted to a screen",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — openComments / closeComments / watchComments, not a rebuild",
        h=1350,
        nodes=[
            node("s", "start", "comments(arg)   // cmd('comments', 'open' | 'close')", 40, 40, w=520),
            node("d1", "dec", "arg is 'close', case-insensitive ?", 55, 160, w=340, h=116),
            node(
                "p1",
                "proc",
                "openComments(tries)\n"
                "  panel = ytm-engagement-panel-section-list-renderer\n"
                "          .engagement-panel-comments-section\n"
                "  panel && panel.style.display === 'none' -> display = ''",
                40,
                340,
                w=520,
                h=130,
            ),
            node("d2", "dec", "panelShown(panel) ?\n(rect wider and taller than 2 px)", 55, 520, w=360, h=140),
            node(
                "p2",
                "proc",
                "documentElement.classList.add('wz-comments')\nwatchComments()\nreturn 'open'",
                520,
                520,
                w=440,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "documentElement.classList.add('wz-comments')\n"
                "ep = commentsEntry()   // the first entry point with a real box\n"
                "if (ep) ep.click()",
                40,
                710,
                w=520,
                h=110,
            ),
            node("d3", "dec", "(tries || 0) >= 10 ?", 55, 880, w=320, h=116),
            node("e0", "end", "return false — the sheet never opened", 520, 890, w=380),
            node(
                "p4",
                "proc",
                "setTimeout(openComments(tries + 1), 350)\nreturn 'opening'",
                40,
                1060,
                w=440,
                h=90,
            ),
            node(
                "p5",
                "proc",
                "closeComments()\n"
                "  documentElement.classList.remove('wz-comments')\n"
                "  clearInterval(commentsWatch)",
                1040,
                160,
                w=480,
                h=110,
            ),
            node(
                "p6",
                "proc",
                "panel = commentsPanel();  !panel -> true\n"
                "pick the biggest visible button[aria-label=Close]\n"
                "(the element carries an off-screen 12 px twin first)",
                1040,
                320,
                w=500,
                h=120,
            ),
            node(
                "p7",
                "proc",
                "best.click()   // YouTube's own X, so its state stays consistent\n"
                "setTimeout(700): still shown -> display = 'none'",
                1040,
                490,
                w=500,
                h=110,
            ),
            node("e2", "end", "back on the watch screen", 1040, 660, w=340),
            node(
                "n1",
                "note",
                "watchComments() is a 500 ms interval that posts\n"
                "{ type: 'comments-closed' } the moment the sheet is gone — its own\n"
                "X, a navigation, anything. That is the host's cue to put the watch\n"
                "screen back and restart playback, which only the host may do.",
                1040,
                810,
                w=500,
                h=160,
            ),
            node(
                "n2",
                "note",
                "The entry point is a custom element whose click handler YouTube\n"
                "may not have bound on the first paint, so it is retried up to 10\n"
                "times at 350 ms rather than trusted once.",
                1040,
                1010,
                w=500,
                h=120,
            ),
            node(
                "n3",
                "note",
                "Everything inside the sheet — posting, liking, replying, sorting —\n"
                "is YouTube's own code, which is the point: it behaves like the app\n"
                "because it is the app's own component. Only the CSS promotes it\n"
                "from a 60 percent bottom sheet to the whole viewport.",
                600,
                1060,
                w=420,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p5", "YES — close"),
            edge("d1", "p1", "NO — open"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES — already in the DOM"),
            edge("d2", "p3", "NO"),
            edge("p3", "d3"),
            edge("d3", "e0", "YES"),
            edge("d3", "p4", "NO"),
            edge("p4", "p1", "retry", dashed=True),
            edge("p5", "p6"),
            edge("p6", "p7"),
            edge("p7", "e2"),
        ],
    ),
    page(
        "report() — the 1 s tick the whole native UI is built on",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — video change, rail retries, per-video re-apply, the orphaned recorder, the state packet",
        h=1560,
        nodes=[
            node("s", "start", "report()   // every 1000 ms, and once at boot", 40, 40, w=440),
            node("p1", "proc", "v = video()\nid = currentVideoId()", 40, 150, w=300, h=60),
            node("d1", "dec", "id && id !== lastVideoId ?", 55, 250, w=320, h=116),
            node(
                "p2",
                "proc",
                "lastVideoId = id; state.lastSegmentIdx = -1\n"
                "isShort = !!shortsId()\n"
                "post({ type: 'video', videoId, title, channel, shorts: isShort })",
                500,
                240,
                w=500,
                h=100,
            ),
            node("d2", "dec", "isShort ?", 555, 400, w=240, h=116),
            node(
                "p3",
                "proc",
                "relTries = 0; postRelated()\n"
                "setInterval(2000): postRelated() until ++relTries >= 3\n"
                "// the rail renders late and keeps filling in",
                500,
                580,
                w=520,
                h=110,
            ),
            node(
                "p4",
                "proc",
                "tries = 0\n"
                "setInterval(1200): applyPerVideo() until ++tries >= 4\n"
                "// YouTube navigated internally and the player object for the\n"
                "// new video does not exist the instant the URL changes",
                500,
                750,
                w=520,
                h=120,
            ),
            node(
                "d4",
                "dec",
                "v && state.speed && state.speed !== 1 && !v.ended &&\n"
                "v.playbackRate !== state.speed &&\n"
                "!(p && p.classList.contains('ad-showing')) ?",
                620,
                960,
                w=420,
                h=150,
            ),
            node(
                "p7",
                "proc",
                "setSpeed(state.speed)\n"
                "// YouTube's player dropped back to 1x under the running video;\n"
                "// the chosen speed is a setting, so it is re-asserted",
                600,
                1150,
                w=460,
                h=110,
            ),
            node(
                "d3",
                "dec",
                "rec && !rec.stopping &&\n(!v || v.ended || rec.videoId !== id) ?",
                55,
                620,
                w=380,
                h=150,
            ),
            node(
                "p5",
                "proc",
                "recordStop()\n"
                "// a recording belongs to the video it was started on:\n"
                "// YouTube's own Next ends it, or the file holds two videos",
                40,
                830,
                w=500,
                h=110,
            ),
            node(
                "p6",
                "proc",
                "post({ type: 'state', kind, videoId, title, channel, owner, likes,\n"
                "       time, duration, paused, buffering, ad, speed, captions,\n"
                "       vw, vh, stalled })\n"
                "// buffering = readyState < 3 && !paused\n"
                "// ad = the player has class ad-showing or ad-interrupting\n"
                "// vw/vh = the viewport, so the host can tell a portrait frame\n"
                "// stalled = playbackStalled(v, player(), kind)",
                40,
                980,
                w=580,
                h=130,
            ),
            node("d5", "dec", "kind ?", 55, 1140, w=240, h=110),
            node(
                "p8",
                "proc",
                "channel  -> channelPageInfo(); post({ type: 'channel', info })",
                440,
                1120,
                w=520,
                h=66,
            ),
            node(
                "p9",
                "proc",
                "shorts   -> shortsInfo(); post({ type: 'short', info })\n"
                "            reportStall()   // a parked Short, if the handover stalled",
                440,
                1210,
                w=520,
                h=76,
            ),
            node(
                "py",
                "proc",
                "isYouPage() (/feed/you) -> youPageInfo();\npost({ type: 'account', info })",
                440,
                1310,
                w=520,
                h=76,
            ),
            node("e", "end", "the host has everything it draws", 40, 1440, w=420),
            node(
                "n1",
                "note",
                "This one packet is the whole native UI's input: title, channel,\n"
                "scrubber position and duration, play state, the buffering spinner,\n"
                "the ad badge, the speed and the caption flags. Every second,\n"
                "unconditionally.",
                1080,
                240,
                w=460,
                h=140,
            ),
            node(
                "n2",
                "note",
                "The video-change half fires once per id: it resets the SponsorBlock\n"
                "index, announces the video, schedules the rail and the per-video\n"
                "re-apply, and stops an orphaned recording.",
                1080,
                420,
                w=460,
                h=120,
            ),
            node(
                "n3",
                "note",
                "YouTube's own player drops back to 1x when it swaps the media source\n"
                "under a running video, and nothing else notices. setSpeed keeps\n"
                "state.speed in step, so this neither fights the hold-for-2x press\n"
                "(which sets both) nor touches 1x and adverts.",
                1080,
                600,
                w=460,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "YES — a new video"),
            edge("d1", "d3", "NO"),
            edge("p2", "d2"),
            edge("d2", "p3", "NO"),
            edge("d2", "p4", "YES — a short"),
            edge("p3", "p4"),
            edge("p4", "d4"),
            edge("d4", "p7", "YES — the speed drifted"),
            edge("d4", "d3", "NO"),
            edge("p7", "d3"),
            edge("d3", "p5", "YES"),
            edge("d3", "p6", "NO"),
            edge("p5", "p6"),
            edge("p6", "d5"),
            edge("d5", "p8", "channel"),
            edge("d5", "p9", "shorts"),
            edge("d5", "py", "a You page"),
            edge("p8", "e"),
            edge("p9", "e"),
            edge("py", "e"),
        ],
    ),
    page(
        "boot() — one-time setup, three listeners, three timers",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — DOMContentLoaded (or immediately, if the document is already parsed), top frame only, once",
        h=1400,
        nodes=[
            node("s", "start", "boot()", 40, 40, w=180),
            node("d1", "dec", "booted || !IS_TOP ?", 55, 140, w=300, h=116),
            node("e0", "end", "return — one boot per top document", 480, 150, w=360),
            node("d0", "dec", "IS_GOOGLE ?", 55, 300, w=260, h=110),
            node(
                "p0",
                "proc",
                "post({ type: 'google' })\n"
                "reportAccounts()\n"
                "setInterval(reportAccounts, 1000)\n"
                "// no style, no display mode, no report(): a sign-in\n"
                "// form is not a feed and has no player",
                440,
                290,
                w=520,
                h=120,
            ),
            node("e0b", "end", "the host knows this page is Google's", 440, 440, w=400),
            node(
                "p1",
                "proc",
                "booted = true\ninstallStyle()\ninstallShortsStyle()\napplyAudioOnly()\napplyDisplayMode()",
                40,
                480,
                w=320,
                h=140,
            ),
            node(
                "p2",
                "proc",
                "window.addEventListener('yt-navigate-finish', applyPerVideo, true)\n"
                "window.addEventListener('spfdone', applyPerVideo, true)\n"
                "window.addEventListener('popstate', applyPerVideo, true)",
                40,
                650,
                w=580,
                h=100,
            ),
            node(
                "p3",
                "proc",
                "document.addEventListener('click', handler, true)\n"
                "  Date.now() < state.tapGuardUntil -> return (this is the host's own tap)\n"
                "  state.mode !== 'MINI' -> return\n"
                "  the click is not inside #player-container-id -> return\n"
                "  preventDefault() + stopImmediatePropagation()\n"
                "  post({ type: 'expand' })",
                40,
                790,
                w=580,
                h=150,
            ),
            node(
                "p4",
                "proc",
                "setInterval(adAutoSkip, 250)\nsetInterval(sponsorTick, 250)\nsetInterval(report, 1000)",
                40,
                980,
                w=400,
                h=100,
            ),
            node("p5", "proc", "report()   // the first packet, immediately\npost({ type: 'ready' })", 40, 1120, w=440, h=90),
            node("e", "end", "the page is live and the host knows it", 40, 1250, w=440),
            node(
                "n1",
                "note",
                "In MINI the box is the affordance: a tap expands it back to the\n"
                "watch screen. Capture phase and stopImmediatePropagation, because\n"
                "the player's own click-to-pause sits on the very element being\n"
                "tapped. tapGuardUntil is the exception — the synthetic tap the host\n"
                "dispatches to buy playback activation has to fall through to the\n"
                "player and must not read as 'the user wants the big screen'.",
                740,
                500,
                w=480,
                h=190,
            ),
            node(
                "n2",
                "note",
                "Everything is installed inside boot(), which runs once: neither a\n"
                "re-injection nor an internal YouTube navigation may stack a second\n"
                "listener or a second timer. The Google branch returns before any\n"
                "of that, so nothing here can ever reach a sign-in form.",
                740,
                720,
                w=480,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "d0", "NO"),
            edge("d0", "p0", "YES — Google's own page"),
            edge("p0", "e0b"),
            edge("d0", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "e"),
        ],
    ),
    page(
        "recordStart(kind) — capture the player that is already playing",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — cmd('recordStart', kind)",
        h=1200,
        nodes=[
            node("s", "start", "recordStart(kind)", 40, 40, w=300),
            node("p1", "proc", "recDispose()\n// stop and forget any previous recorder\nstate.recording = false", 40, 160, w=360, h=90),
            node("p2", "proc", "var v = video()", 40, 300, w=260, h=60),
            node(
                "g1",
                "group",
                "guards — each one trips recFail(message)\n"
                "  !v                      'There is no player on this page'\n"
                "  !v.captureStream        'This engine cannot capture the player'\n"
                "  !window.MediaRecorder   'This engine cannot record'\n"
                "  !v.currentSrc ||\n"
                "  v.readyState < 2        'The player has not loaded anything yet'\n"
                "  !recMime(kind)          'No recorder codec is available here'\n"
                "  captureStream() threw   'Capture failed: ' + e\n"
                "  no tracks               'The player has no tracks to record'\n"
                "  new MediaRecorder threw 'The recorder refused: ' + e\n"
                "  recorder.start threw    'Could not start the recorder: ' + e",
                40,
                410,
                w=500,
                h=250,
            ),
            node("d1", "dec", "any guard tripped ?", 55, 710, w=280, h=110),
            node(
                "e0",
                "end",
                "recFail: rec = null, state.recording = false,\npost { type: 'record-error', message }",
                660,
                700,
                w=450,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "if (kind === 'audio') stream = new MediaStream(stream.getAudioTracks())\n"
                "// video keeps the picture track as well",
                660,
                380,
                w=470,
                h=90,
            ),
            node(
                "g2",
                "group",
                "recMime(kind) — first codec the engine admits to\n"
                "  audio ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']\n"
                "  video ['video/webm;codecs=vp8,opus', 'video/webm', 'video/mp4']\n"
                "  MediaRecorder.isTypeSupported picks; '' → recFail",
                660,
                160,
                w=470,
                h=150,
            ),
            node(
                "p4",
                "proc",
                "session = { recorder, mime, queue: [], queued: 0,\n"
                "            done: false, stopping: false, error: '',\n"
                "            videoId: currentVideoId() }\n"
                "rec = session; state.recording = true",
                660,
                520,
                w=470,
                h=130,
            ),
            node(
                "p5",
                "proc",
                "recorder.ondataavailable → e.data.size && queue.push(e.data), queued += size\n"
                "recorder.onerror       → session.error = the message\n"
                "recorder.onstop        → session.done = true",
                660,
                860,
                w=520,
                h=110,
            ),
            node("p6", "proc", "recorder.start(1000)   // one blob per second", 660, 1010, w=420, h=60),
            node("e1", "end", "true — the host may pull", 660, 1110, w=280),
            node(
                "n1",
                "note",
                "Why capture at all: YouTube's mobile player is fed\n"
                "through SABR and names no address, so the only\n"
                "thing that has the media is the element already\n"
                "playing it. captureStream() + MediaRecorder is\n"
                "real time and WebM out — no stream to fetch.",
                40,
                880,
                w=430,
                h=170,
            ),
            node(
                "n2",
                "note",
                "Everything hangs off `session`, and the handlers\n"
                "never read `rec`: rec is reassigned whenever a\n"
                "new recording starts, so a late event from the\n"
                "old recorder must not be filed under the new one.",
                40,
                1080,
                w=430,
                h=150,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "g1"),
            edge("g1", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p3", "NO"),
            edge("p3", "g2"),
            edge("g2", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "e1"),
        ],
    ),
    page(
        "recordStop() / recordPull() — the host's demand loop, answered",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — one pull, one reply",
        h=1300,
        nodes=[
            node("s", "start", "recordStop() / recordPull()", 40, 40, w=360),
            node(
                "g1",
                "group",
                "recordStop() — end it, keep the tail\n"
                "  !rec           → post { type: 'record-done' }, return true\n"
                "  rec.stopping   → return true (already stopping)\n"
                "  stopping = true; state.recording = false\n"
                "  recorder.state !== 'inactive' → recorder.stop()\n"
                "      stop() flushes one last chunk before onstop, and\n"
                "      `done` is set there, not here, so those final bytes\n"
                "      are still collected\n"
                "  else → rec.done = true",
                40,
                170,
                w=500,
                h=230,
            ),
            node("d1", "dec", "recordPull(): !rec ?", 55, 450, w=280, h=110),
            node("e0", "end", "post { type: 'record-idle' }", 640, 460, w=300),
            node("d2", "dec", "!rec.queue.length ?", 55, 610, w=280, h=110),
            node("d3", "dec", "rec.error ?", 55, 770, w=250, h=110),
            node(
                "e1",
                "end",
                "recFail(rec.error)\npost { type: 'record-error', message }",
                600,
                760,
                w=400,
                h=90,
            ),
            node("d4", "dec", "rec.done ?", 55, 930, w=250, h=110),
            node(
                "e2",
                "end",
                "rec = null; state.recording = false\npost { type: 'record-done' }",
                600,
                920,
                w=400,
                h=90,
            ),
            node("e3", "end", "post { type: 'record-idle' }\n// nothing yet — ask again", 600, 1060, w=400, h=90),
            node(
                "p1",
                "proc",
                "blob = new Blob(rec.queue, { type: rec.mime })\n"
                "rec.queue = []; rec.queued = 0",
                1050,
                380,
                w=400,
                h=90,
            ),
            node(
                "p2",
                "proc",
                "reader = new FileReader()\nreader.readAsArrayBuffer(blob)   // async",
                1050,
                510,
                w=400,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "onload → u8 = new Uint8Array(reader.result)\n"
                "  s = ''\n"
                "  for (i=0; i<u8.length; i += 0x8000)\n"
                "    s += String.fromCharCode.apply(null, u8.subarray(i, i+0x8000))\n"
                "  post { type: 'record-chunk', b64: btoa(s) }\n"
                "onerror / encode threw → post { type: 'record-error', ... }",
                1050,
                640,
                w=520,
                h=180,
            ),
            node("e4", "end", "return true — the chunk follows on its own", 1050, 860, w=420, h=70),
            node(
                "n1",
                "note",
                "The bytes are encoded straight from the buffer, not\n"
                "as a data URL: a video MIME is\n"
                "'video/webm;codecs=vp8,opus', and the comma inside\n"
                "codecs= comes before the one separating the\n"
                "payload — slicing after the first comma would feed\n"
                "the type text into the decoder.",
                40,
                1080,
                w=480,
                h=170,
            ),
            node(
                "n2",
                "note",
                "readAsArrayBuffer is asynchronous, so recordPull\n"
                "returns true and the chunk arrives as its own\n"
                "record-chunk message — one pull, one reply, which\n"
                "is what lets the host throttle the page by asking\n"
                "for the next batch only after writing the last.",
                1080,
                960,
                w=460,
                h=170,
            ),
        ],
        edges=[
            edge("s", "g1", "", dashed=True),
            edge("s", "d1", "", dashed=True),
            edge("d1", "e0", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "d3", "YES — queue empty"),
            edge("d3", "e1", "YES"),
            edge("d3", "d4", "NO"),
            edge("d4", "e2", "YES — stopped, flush done"),
            edge("d4", "e3", "NO"),
            edge("d2", "p1", "NO — a batch is waiting"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "e4"),
        ],
    ),
    page(
        "pageKind() / shortsParked() — what this document is",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the kind the host routes on, and the parked-Short geometry",
        h=980,
        nodes=[
            node("s", "start", "pageKind()", 40, 40, w=240),
            node("d1", "dec", "shortsId() ?", 55, 160, w=240, h=110),
            node("p1", "proc", "'shorts'", 500, 140, w=190, h=50),
            node("d2", "dec", "/^\\/watch/.test(location.pathname) ?", 55, 320, w=300, h=120),
            node("p2", "proc", "'watch'", 500, 300, w=190, h=50),
            node("d3", "dec", "isChannelPage() ?", 55, 480, w=240, h=110),
            node("p3", "proc", "'channel'", 500, 460, w=190, h=50),
            node("p4", "proc", "'browse'", 500, 560, w=190, h=50),
            node("e1", "end", "one of four kinds", 500, 660, w=230),
            node(
                "p5",
                "proc",
                "shortsParked()\n"
                "  not a Short -> false\n"
                "  getPlayerState() == 1 (playing) -> false\n"
                "  no <video> -> false\n"
                "  r = v.getBoundingClientRect()\n"
                "  r.bottom < 120 || r.top > innerHeight - 120",
                40,
                680,
                w=430,
                h=150,
            ),
            node("e2", "end", "parked?", 40, 870, w=160),
            node(
                "n1",
                "note",
                "The host cannot tell from the video id alone: a\n"
                "channel page has no `v=`, and the id is sticky, so a\n"
                "watch screen used to stay on top of a channel the\n"
                "user had navigated to. This is the signal that takes\n"
                "it down.",
                900,
                140,
                w=430,
                h=150,
            ),
            node(
                "n2",
                "note",
                "A swipe slides the Short carousel and moves the URL,\n"
                "but the handover only finishes while the document has\n"
                "a fresh gesture of its own: past that the player is\n"
                "left off the viewport and the item filling the window\n"
                "shows a still frame. There is no element to aim at\n"
                "while parked, which is why the host, not this side,\n"
                "makes the touch.",
                900,
                340,
                w=430,
                h=190,
            ),
            node(
                "n3",
                "note",
                "/feed/you deliberately stays 'browse': the You page's\n"
                "identity is reported under that kind (see report()), so\n"
                "the kind keeps describing the page's shape rather than\n"
                "the native screen in front of it. Google's pages land on\n"
                "'browse' too, and never report at all — boot() returns\n"
                "before the first packet on them.",
                900,
                560,
                w=430,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "p2", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "p3", "YES"),
            edge("d3", "p4", "NO"),
            edge("p1", "e1"),
            edge("p2", "e1"),
            edge("p3", "e1"),
            edge("p4", "e1"),
            edge("s", "p5", "", dashed=True),
            edge("p5", "e2"),
        ],
    ),
    page(
        "shortsInfo() — the native Short screen's model",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — title, channel, avatar and subscribe, out of the reel bar",
        h=700,
        nodes=[
            node("s", "start", "shortsInfo()", 40, 40, w=240),
            node("d1", "dec", "shortsId() ?", 55, 150, w=240, h=110),
            node("e1", "end", "null — not a Short", 480, 160, w=250),
            node(
                "p1",
                "proc",
                "bar   = yt-reel-channel-bar-view-model\n"
                "title = yt-shorts-video-title-view-model\n"
                "label = bar's attributed string / span\n"
                "img   = bar's img[src]",
                55,
                310,
                w=430,
                h=110,
            ),
            node(
                "p2",
                "proc",
                "return { videoId: shortsId(), title,\n"
                "  channel, avatar, subscribed: subscribedState() }",
                55,
                460,
                w=430,
                h=90,
            ),
            node("e2", "end", "The native Short chrome", 55, 590, w=280),
            node(
                "n1",
                "note",
                "The reel channel bar is the Short's whole identity:\n"
                "there is no watch metadata to read and no #owner\n"
                "block on a Short.",
                560,
                310,
                w=420,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "p2"),
            edge("p2", "e2"),
        ],
    ),
    page(
        "reportStall() — the parked-Short signal",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — tells the host when a Short is parked, so it can supply the touch",
        h=780,
        nodes=[
            node("s", "start", "reportStall()   // every 1 s tick, only on a Short", 40, 40, w=460),
            node("d1", "dec", "shortsId() && shortsParked() ?", 55, 150, w=380, h=120),
            node("e1", "end", "nothing to report", 540, 170, w=240),
            node(
                "d2",
                "dec",
                "same id && now - stallAt < STALL_REPORT_MS ?",
                55,
                330,
                w=400,
                h=130,
            ),
            node("e2", "end", "Too soon — stay quiet", 540, 350, w=250),
            node(
                "p1",
                "proc",
                "stallId = id; stallAt = now\n"
                "post({ type: 'shorts-stall', videoId: id })",
                55,
                510,
                w=420,
                h=80,
            ),
            node("e3", "end", "Host sends one centre touch", 55, 640, w=320),
            node(
                "n1",
                "note",
                "Reported again while it lasts, because the first touch\n"
                "may have landed a moment too early. The host is what\n"
                "keeps that from being a tap a second\n"
                "(SHORTS_STALL_COOLDOWN_MS).",
                540,
                520,
                w=420,
                h=140,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "d2", "YES"),
            edge("d2", "e2", "YES"),
            edge("d2", "p1", "NO"),
            edge("p1", "e3"),
        ],
    ),
    page(
        "TARGETS / rectOf / aimedAt / unborrow — a control reached by a real touch",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the page answers with a control's centre; the host dispatches the touch",
        h=1300,
        nodes=[
            node("s", "start", "targetRect(name)", 40, 40, w=300),
            node("d1", "dec", "TARGETS[name] ?", 55, 150, w=260, h=110),
            node("e0", "end", "'' — unknown name", 500, 170, w=260),
            node("p1", "proc", "aimedAt(pick())", 55, 300, w=240, h=60),
            node(
                "d2",
                "dec",
                "elementFromPoint(centre)\n  is el or inside el ?",
                55,
                400,
                w=340,
                h=130,
            ),
            node(
                "p2",
                "proc",
                "rectOf(el)\n'<cx>,<cy>,<innerWidth>'  or ''",
                500,
                410,
                w=330,
                h=80,
            ),
            node(
                "p3",
                "proc",
                "unborrow()          // put any earlier one back\n"
                "host = div#__wz_borrow  fixed, 120px tall,\n"
                "  opacity:0 (invisible but hit-testable),\n"
                "  pointer-events:none, z-index high\n"
                "borrowed = { el, parent, next }\n"
                "el.style.pointerEvents = 'auto'\n"
                "host.appendChild(el); body.appendChild(host)",
                55,
                570,
                w=560,
                h=170,
            ),
            node("d3", "dec", "rectOf(el) empty ?", 55, 780, w=280, h=110),
            node("p4", "proc", "unborrow()  -> ''", 500, 800, w=250, h=60),
            node(
                "p5",
                "proc",
                "borrowTimer = setTimeout(unborrow, 1500)\n"
                "return the rect",
                55,
                930,
                w=400,
                h=70,
            ),
            node("e1", "end", "Host taps the centre for real", 55, 1050, w=320),
            node(
                "g1",
                "group",
                "TARGETS\n"
                "channel          channelBar()\n"
                "subscribe        subscribeButton()\n"
                "like/dislike/share/more   actionButtons()\n"
                "shorts-channel   reel channel bar's <a>\n"
                "shorts-subscribe reel subscribe / subscribeButton\n"
                "shorts-comments  reel action bar's Comments button",
                640,
                570,
                w=470,
                h=190,
            ),
            node(
                "n1",
                "note",
                "A JavaScript .click() is not a user gesture, so\n"
                "YouTube's handlers refuse it. The measured rect\n"
                "travels back and the host dispatches a real touch\n"
                "through the view.",
                640,
                140,
                w=460,
                h=130,
            ),
            node(
                "n2",
                "note",
                "Our layer stands where YouTube's controls live, so a\n"
                "tap at the control's real position lands on what is\n"
                "painted over it. The control is moved into the\n"
                "invisible host for the second it takes to aim and\n"
                "tap, then put back untouched — that is the borrow.\n"
                "Everything is hidden with `visibility`, never\n"
                "`display`, so the rects stay measurable.",
                640,
                300,
                w=460,
                h=210,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES — reachable"),
            edge("d2", "p3", "NO — covered or hidden"),
            edge("p3", "d3"),
            edge("d3", "p4", "YES"),
            edge("d3", "p5", "NO"),
            edge("p5", "e1"),
            edge("p2", "e1"),
            edge("s", "g1", "", dashed=True),
        ],
    ),
    page(
        "pageHeaderInfo() / headerModel() / dig() — the shared header",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the DOM header, then ytInitialData for whatever the DOM hid",
        h=1380,
        nodes=[
            node("s", "start", "pageHeaderInfo()   // the channel page and the You page share it", 40, 40, w=560),
            node(
                "p1",
                "proc",
                "root = yt-page-header-renderer | yt-page-header-portal | document\n"
                "name = h1.dynamicTextViewModelH1 | h1, aria-label or text,\n"
                "  strip a trailing ', verified'\n"
                "leaves = root's span/h2/h3 with no children, deduped;\n"
                "  first '@...' -> handle, '...videos' -> videos,\n"
                "  '...subscribers' -> subscribers\n"
                "no handle -> a[href^=\"/@\"]\n"
                "avatar = yt-avatar-shape img[src] | img[src*=yt3]",
                40,
                160,
                w=600,
                h=210,
            ),
            node(
                "p2",
                "proc",
                "m = headerModel()\n"
                "// ytInitialData.header.pageHeaderRenderer\n"
                "//   .content.pageHeaderViewModel",
                40,
                410,
                w=430,
                h=90,
            ),
            node("d2", "dec", "m present ?", 55, 540, w=240, h=110),
            node(
                "p3",
                "proc",
                "dig(m, ...) for whatever the DOM missed:\n"
                " title.dynamicTextViewModel.text.content\n"
                " metadata.contentMetadataViewModel.metadataRows\n"
                "   -> parts[].text.content  (handle/videos/subs)\n"
                " image.decoratedAvatarViewModel.avatar.\n"
                "   avatarViewModel.image.sources  (last = sharpest)",
                40,
                690,
                w=560,
                h=180,
            ),
            node(
                "p4",
                "proc",
                "return { name, handle, subscribers, videos,\n"
                "  avatar, subscribed: subscribedState() }",
                520,
                590,
                w=460,
                h=90,
            ),
            node("d3", "dec", "which page asked ?", 520, 730, w=280, h=110),
            node(
                "p5",
                "proc",
                "channelPageInfo() -> isChannelPage() ? pageHeaderInfo() : null",
                520,
                900,
                w=520,
                h=60,
            ),
            node(
                "p6",
                "proc",
                "youPageInfo() -> isYouPage() (/feed/you) ? pageHeaderInfo() : null",
                520,
                990,
                w=520,
                h=60,
            ),
            node("e1", "end", "The native channel header", 40, 1130, w=300),
            node("e2", "end", "The native You screen's account card", 520, 1110, w=380),
            node(
                "n1",
                "note",
                "The DOM header is not always complete: the avatar\n"
                "<img> is filled in by the page's lazy loader, and\n"
                "wz-channel hides it, which leaves an empty src\n"
                "forever. The data model has the same URL from the\n"
                "start, so it is the fallback for every field the\n"
                "DOM did not give.",
                960,
                160,
                w=430,
                h=170,
            ),
            node(
                "n2",
                "note",
                "dig(o, ...) walks nested keys without a try/catch at\n"
                "every step — the header model is deep and every\n"
                "level is optional, depending on the shape of the\n"
                "page.",
                960,
                370,
                w=430,
                h=140,
            ),
            node(
                "n3",
                "note",
                "One scrape, two callers: the markup is the same\n"
                "yt-page-header-* on both pages and only the\n"
                "metadata differs — a channel shows '@handle /\n"
                "N videos', /feed/you shows the account name and\n"
                "avatar. Each caller gates the URL shape, so a\n"
                "channel page can never be read as the You page.",
                960,
                550,
                w=430,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d2"),
            edge("d2", "p3", "YES"),
            edge("d2", "p4", "NO"),
            edge("p3", "p4"),
            edge("p4", "d3"),
            edge("d3", "p5", "a channel"),
            edge("d3", "p6", "a You page"),
            edge("p5", "e1"),
            edge("p6", "e2"),
        ],
    ),
    page(
        "accountsInfo() / reportAccounts() — Google's chooser, read in place",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the rows the native Accounts overlay draws, read off Google's own page and polled until they settle",
        h=1050,
        nodes=[
            node("s", "start", "reportAccounts()   // once at boot, then every 1000 ms", 40, 40, w=520),
            node(
                "p1",
                "proc",
                "rows = []\n"
                "for el of document.querySelectorAll('[data-identifier]'):\n"
                "  email = el.data-identifier            // skip if empty\n"
                "  label = [jsname=V1ur5d] | [data-email]\n"
                "  img   = el's first img[src]\n"
                "  r     = el.getBoundingClientRect()",
                40,
                160,
                w=560,
                h=170,
            ),
            node(
                "p2",
                "proc",
                "rows.push({ name: label || email, email, avatar,\n"
                "  x: r.left + r.width / 2,\n"
                "  y: r.top + r.height / 2,\n"
                "  cssWidth: window.innerWidth })",
                40,
                370,
                w=560,
                h=140,
            ),
            node("d1", "dec", "JSON.stringify(rows) ===\nlastAccounts ?", 55, 550, w=360, h=130),
            node("e0", "end", "return — nothing moved, stay quiet", 520, 570, w=440),
            node(
                "p3",
                "proc",
                "lastAccounts = signature\npost({ type: 'accounts', rows: rows })",
                40,
                730,
                w=460,
                h=90,
            ),
            node("e1", "end", "the native Accounts overlay draws the rows", 40, 860, w=520),
            node(
                "n1",
                "note",
                "Read, never copied. Google rotates __Secure-1PSIDTS\n"
                "every twenty-odd minutes and keeps part of the\n"
                "account state outside the cookie jar, so a snapshot\n"
                "would be wrong within the half hour. The chooser is\n"
                "the one page where Google itself lists the accounts,\n"
                "and it is the page that knows which one is current.",
                960,
                160,
                w=450,
                h=190,
            ),
            node(
                "n2",
                "note",
                "Polled because the chooser renders after Google's own\n"
                "bootstrap, so the first look is usually an empty\n"
                "document. The signature check is what keeps the poll\n"
                "silent: it speaks only when a row appears, moves or\n"
                "goes away.",
                960,
                380,
                w=450,
                h=150,
            ),
            node(
                "n3",
                "note",
                "Each row carries the centre of its own rect in CSS\n"
                "pixels — the exact place the host's real touch has to\n"
                "land. \"Use another account\" is deliberately not\n"
                "scraped: adding one is our own row, which opens\n"
                "Google's sign-in form directly.",
                960,
                560,
                w=450,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "p3", "NO"),
            edge("p3", "e1"),
        ],
    ),
    page(
        "openVideo(id) — the rail hop, page side",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — click the rail's own link so the document and its <video> survive",
        h=1000,
        nodes=[
            node("s", "start", "openVideo(id)", 40, 40, w=260),
            node("d1", "dec", "!id ?", 55, 150, w=180, h=110),
            node("e0", "end", "'none'", 420, 170, w=140),
            node("d2", "dec", "!currentVideoId() || shortsId() ?", 55, 320, w=350, h=120),
            node(
                "p1",
                "proc",
                "location.href = '/watch?v=' + encodeURIComponent(id)\n"
                "return 'load'",
                500,
                330,
                w=430,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "host = ytm-single-column-watch-next-results-renderer\n"
                "  | ytm-item-section-renderer\n"
                "links = host's a[href*=\"/watch?v=\"]\n"
                "keep only ?v=<id>; prefer a link with a real box",
                55,
                490,
                w=520,
                h=100,
            ),
            node("d3", "dec", "pick ?", 55, 630, w=200, h=110),
            node("p3", "proc", "pick.click()\nreturn 'spa'", 500, 630, w=260, h=70),
            node(
                "p4",
                "proc",
                "location.href = '/watch?v=' + encodeURIComponent(id)\n"
                "return 'load'",
                500,
                740,
                w=430,
                h=80,
            ),
            node("e1", "end", "the document survived, or a fresh load", 55, 790, w=420),
            node(
                "n1",
                "note",
                "A synthetic click is untrusted, which is exactly right\n"
                "here: Chrome gates *activation* on a real gesture (the\n"
                "POST behind a like or a subscribe), but an anchor's\n"
                "own navigation handler has no such check. Playback is\n"
                "a separate problem — the host remembers the id and\n"
                "taps the player itself once the page reports the new\n"
                "video.",
                640,
                140,
                w=460,
                h=190,
            ),
            node(
                "n2",
                "note",
                "Only a watch document has a player worth keeping and a\n"
                "rail to hop through. Everywhere else — a cold start on\n"
                "Home, a Shorts feed, a channel page — the document is\n"
                "navigated outright.",
                640,
                360,
                w=460,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e0", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "p1", "YES"),
            edge("d2", "p2", "NO"),
            edge("p2", "d3"),
            edge("d3", "p3", "YES"),
            edge("d3", "p4", "NO"),
            edge("p3", "e1"),
            edge("p4", "e1"),
            edge("p1", "e1"),
        ],
    ),
    page(
        "playbackStalled(v, p, kind) — the shape the page cannot fix",
        meta="app/src/main/assets/web_extensions/wetubezero/page.js — the question report() asks, answered for the host's ladder",
        h=1900,
        nodes=[
            node(
                "s",
                "start",
                "playbackStalled(v, p, kind)   // from report(), every second",
                40,
                40,
                w=520,
            ),
            node("d0", "dec", "kind !== 'watch' || !v || state.held || v.ended ?", 55, 150, w=460, h=130),
            node(
                "e0",
                "end",
                "false — a Short, a feed, a channel page, or a pause\n"
                "we asked for ourselves (state.held)",
                600,
                170,
                w=440,
                h=64,
            ),
            node(
                "d1",
                "dec",
                "p.classList contains ad-showing\nor ad-interrupting ?",
                55,
                340,
                w=340,
                h=140,
            ),
            node("e1", "end", "false — an advert's own churn", 480, 380, w=320),
            node(
                "d2",
                "dec",
                "YouTube has given up ?\n"
                "  card = yt-playability-error-supported-renderers\n"
                "  (offsetHeight > 0 || textContent)\n"
                "  || p.getVideoData().errorCode",
                55,
                540,
                w=460,
                h=150,
            ),
            node(
                "e2",
                "end",
                "true — the LOUD stall: the card is in the way",
                600,
                580,
                w=340,
            ),
            node(
                "d3",
                "dec",
                "v.paused && v.duration > 0 && v.readyState >= 2\n"
                "&& st in { -1, 5 }   // unstarted / cued\n"
                "// a real buffer is excluded: that one is on its way",
                55,
                750,
                w=460,
                h=150,
            ),
            node("e3", "end", "false — playing, or buffering normally", 600, 790, w=360),
            node(
                "d4",
                "dec",
                "video rect fully off the window ?\n"
                "  !(bottom > 0 && top < innerHeight &&\n"
                "    right > 0 && left < innerWidth)",
                55,
                960,
                w=460,
                h=150,
            ),
            node("e4", "end", "false — the picture is on screen", 600, 1000, w=340),
            node(
                "e5",
                "end",
                "true — the QUIET stall: media in hand, player unstarted,\n"
                "element parked above the viewport",
                600,
                1140,
                w=480,
                h=64,
            ),
            node(
                "n1",
                "note",
                "The page answers rather than fixes, and deliberately.\n"
                "The reason a stalled player cannot recover on its own\n"
                "is Chrome: a document may not start playback until it\n"
                "has felt a real gesture, and the replacement document a\n"
                "reload builds has felt nothing — so YouTube's own\n"
                "\"Refresh or try again later\" is a button that cannot\n"
                "work. Only the host can make a touch (WebEngine.tap).",
                1120,
                150,
                w=480,
                h=230,
            ),
            node(
                "n2",
                "note",
                "state.held is the pause the host asked for. Without it\n"
                "the ladder would chase a picture the user paused on\n"
                "purpose and toggle the play back on. It clears on a new\n"
                "video and whenever the picture is moving.",
                1120,
                420,
                w=480,
                h=170,
            ),
            node(
                "n3",
                "note",
                "Both answers arrive in the 1 s state packet as\n"
                "`stalled`, and both are what healPlayback runs on:\n"
                "the loud one hides YouTube's card and works under it,\n"
                "the quiet one is a black screen with nothing to read.",
                1120,
                620,
                w=480,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d0"),
            edge("d0", "e0", "YES"),
            edge("d0", "d1", "NO"),
            edge("d1", "e1", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "e2", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "e3", "NO"),
            edge("d3", "d4", "YES"),
            edge("d4", "e4", "NO — it is in view"),
            edge("d4", "e5", "YES — parked off the window"),
        ],
    ),
]
