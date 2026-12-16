"""web/ — the WebView engine, the bridge, and the injected page scripts."""

from gen import edge, node, page

PAGES = {}

# ---------------------------------------------------------------- engine

PAGES["web_PageEngine"] = [
    page(
        "WebEngine.init(activity)",
        meta="web/WebEngine.kt — one WebView for the whole process, created once",
        h=1260,
        nodes=[
            node("s", "start", "WebEngine.init(activity)", 40, 40),
            node(
                "p1",
                "proc",
                "settings: javaScriptEnabled = true\n"
                "domStorageEnabled = true\n"
                "mediaPlaybackRequiresUserGesture = false\n"
                "mixedContentMode = COMPATIBILITY\n"
                "setSupportMultipleWindows(false)\n"
                "cacheMode = LOAD_DEFAULT",
                40,
                150,
                w=360,
                h=150,
            ),
            node("p2", "proc", 'addJavascriptInterface(WebBridge(), "WeTubeZero")', 40, 340, w=380, h=60),
            node(
                "p3",
                "proc",
                "WebViewCompat.addDocumentStartJavaScript(\n"
                '    view, injectJs, setOf("*"))\n'
                'WebViewCompat.addDocumentStartJavaScript(\n'
                '    view, featuresJs, setOf("*"))\n'
                "// runs before any page script",
                40,
                440,
                w=400,
                h=130,
            ),
            node(
                "p4",
                "proc",
                "webViewClient = ZeroClient(adBlocker)\nwebChromeClient = ZeroChrome(onFullscreen)",
                40,
                610,
                w=380,
                h=66,
            ),
            node(
                "p5",
                "proc",
                "CookieManager: setAcceptThirdPartyCookies(true)\nflush() on onStop",
                40,
                710,
                w=380,
                h=66,
            ),
            node("p6", "proc", "load(startPageUrl(settings))", 40, 810, w=300, h=60),
            node("e", "end", "Page running", 40, 920, w=200),
            node(
                "n1",
                "note",
                "The document-start hook is the only way to\n"
                "beat YouTube's own early checks: it runs\n"
                "before the first page script, so the\n"
                "visibility spoof and the feature state are\n"
                "already installed when the player boots.",
                540,
                150,
                w=340,
                h=140,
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
        "WebEngine.command(name, argJson)",
        meta="web/WebEngine.kt — every control path in the app funnels through here",
        h=1050,
        nodes=[
            node("s", "start", "command(name, argJson)", 40, 40),
            node(
                "p1",
                "proc",
                'payload = jsQuote("""{"cmd":"$name","arg":$argJson}""")',
                40,
                160,
                w=380,
                h=66,
            ),
            node(
                "p2",
                "proc",
                'view.evaluateJavascript("window.__wz.cmd($payload)", result)',
                40,
                280,
                w=400,
                h=66,
            ),
            node("d1", "dec", 'result == null || result == "null" ?', 55, 410, w=300, h=120),
            node(
                "p3",
                "proc",
                "retry queue: re-send after 350 ms\n(attempts += 1)",
                490,
                410,
                w=320,
                h=66,
            ),
            node("d2", "dec", "attempts >= 6 ?", 555, 540, w=250, h=110),
            node("e1", "end", "log dropped command", 490, 700, w=240),
            node(
                "p4",
                "proc",
                "parse the returned JSON:\n"
                "playing, positionMs, durationMs, quality,\n"
                "captions, volume, videoId",
                40,
                570,
                w=360,
                h=110,
            ),
            node(
                "p5",
                "proc",
                "apply to Compose state + MediaSession\nmetadata + notification progress",
                40,
                720,
                w=380,
                h=66,
            ),
            node("e2", "end", "Return result", 40, 840, w=180),
            node(
                "n1",
                "note",
                "The retry queue covers the window between\n"
                "a tap and the page's player object\n"
                "existing, which is the single most common\n"
                "cause of 'the button did nothing'.",
                540,
                700,
                w=330,
                h=120,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "d1"),
            edge("d1", "p3", "YES (page not ready)"),
            edge("d1", "p4", "NO"),
            edge("p3", "d2"),
            edge("d2", "p2", "NO — retry"),
            edge("d2", "e1", "YES"),
            edge("p4", "p5"),
            edge("p5", "e2"),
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
                "Resizing the WebView view is what reflows\n"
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
        "visibilitySpoof() — why background audio works",
        meta="assets/inject.js + web/WebEngine.kt — the non-Premium background-play workaround",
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
        meta="web/WebEngine.kt ← assets/features.js report()",
        h=900,
        nodes=[
            node("s", "start", "onReport(json)", 40, 40),
            node(
                "p1",
                "proc",
                "videoId, title, channel, positionMs, durationMs,\n"
                "quality, captions, adPlaying, volume, likes",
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
                "and the ad badge",
                40,
                470,
                w=370,
                h=80,
            ),
            node("e", "end", "UI state current", 40, 620, w=200),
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
            edge("p3", "e"),
        ],
    ),
]

# ----------------------------------------------------------------- bridge

PAGES["web_WebBridge"] = [
    page(
        "WeTubeZero.post(json) — page to host",
        meta='web/WebBridge.kt — @JavascriptInterface, called on the page thread',
        h=1150,
        nodes=[
            node("s", "start", "post(json)", 40, 40),
            node("p1", "proc", "parse with try/catch; drop malformed", 40, 150, w=330, h=60),
            node("d1", "dec", "type ?", 55, 260, w=200, h=110),
            node(
                "p2",
                "proc",
                'OPEN\n'
                "  openTarget(kind, id, title)",
                450,
                110,
                w=330,
                h=70,
            ),
            node(
                "p3",
                "proc",
                'REPORT\n'
                "  engine.onReport(payload)",
                450,
                210,
                w=330,
                h=70,
            ),
            node(
                "p4",
                "proc",
                'READY\n'
                "  flush the pending command queue,\n"
                "  push __wz.settings",
                450,
                310,
                w=330,
                h=80,
            ),
            node(
                "p5",
                "proc",
                'SCRAPE\n'
                "  feed native surfaces\n"
                "  (search rows, channel, comments)",
                450,
                420,
                w=330,
                h=80,
            ),
            node("p6", "proc", "LOG\n  Log.d(\"wetubeZero\", msg)", 450, 530, w=330, h=60),
            node("p7", "proc", "else — ignore", 450, 620, w=330, h=50),
            node(
                "p8",
                "proc",
                "all handlers hop to the main thread\n(Handler or Dispatchers.Main) before\n"
                "touching Compose state",
                450,
                700,
                w=330,
                h=80,
            ),
            node("e", "end", "Return", 450, 820, w=140),
            node(
                "n1",
                "note",
                "@JavascriptInterface methods run on a\n"
                "background thread, so nothing here may\n"
                "touch the view hierarchy directly; the\n"
                "hop to main is mandatory, not stylistic.",
                850,
                110,
                w=320,
                h=110,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "p2", "open"),
            edge("d1", "p3", "report"),
            edge("d1", "p4", "ready"),
            edge("d1", "p5", "scrape"),
            edge("d1", "p6", "log"),
            edge("d1", "p7", "other"),
            edge("p2", "p8"),
            edge("p3", "p8"),
            edge("p4", "p8"),
            edge("p5", "p8"),
            edge("p6", "p8"),
            edge("p7", "p8"),
            edge("p8", "e"),
        ],
    ),
    page(
        "WeTubeZero.getSettings() — host to page",
        meta="web/WebBridge.kt — the page never reads a setting any other way",
        h=700,
        nodes=[
            node("s", "start", "getSettings()", 40, 40),
            node(
                "p1",
                "proc",
                "serialise the page-visible subset:\n"
                "audioOnly, backgroundPlayback,\n"
                "playbackSpeed, videoQuality,\n"
                "captionsEnabled, captionLanguage,\n"
                "captionTranslateTo, sponsorCategories,\n"
                "showDislikes, adAutoSkip, hideShorts",
                40,
                160,
                w=380,
                h=150,
            ),
            node("e", "end", "Return JSON string", 40, 370, w=230),
            node(
                "n1",
                "note",
                "Serialisation is hand-rolled string\n"
                "building, not reflection: this value is\n"
                "injected straight into a JavaScript\n"
                "expression, so every quote and backslash\n"
                "must be escaped deliberately.",
                560,
                160,
                w=330,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "e"),
        ],
    ),
    page(
        "openTarget(kind, id, title)",
        meta="web/WebBridge.kt — a tap in the page is intercepted and turned into a native route",
        h=900,
        nodes=[
            node("s", "start", "openTarget(kind, id, title)", 40, 40),
            node("d1", "dec", "kind ?", 55, 160, w=200, h=110),
            node(
                "p2",
                "proc",
                "watch\nvalidate with isValidVideoId(id)\n"
                "→ push Watch(id)\n"
                "→ displayMode(WATCH)",
                450,
                110,
                w=330,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "shorts\nvalidate id → push Watch(id) with the\n"
                "Shorts flag so the overlay hides the rail",
                450,
                220,
                w=330,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "channel / playlist / search\nroute to the native screen that owns\n"
                "that shape (scraped rows)",
                450,
                330,
                w=330,
                h=90,
            ),
            node("p5", "proc", "unknown — let the page navigate itself", 450, 440, w=330, h=60),
            node("d2", "dec", "id missing or invalid ?", 555, 560, w=260, h=110),
            node(
                "p6",
                "proc",
                "fall back to the raw URL in the WebView\n(graceful degrade, never a dead tap)",
                450,
                720,
                w=340,
                h=80,
            ),
            node("e", "end", "Route pushed", 450, 840, w=180),
            node(
                "n1",
                "note",
                "Selectors and DOM shapes are the fragile\n"
                "part of this app. Every scraper and every\n"
                "tap hook is try/catch'd, and the fallback\n"
                "is always 'let YouTube's own page do it'.",
                860,
                160,
                w=330,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p2", "watch / live / embed"),
            edge("d1", "p3", "shorts"),
            edge("d1", "p4", "channel / playlist"),
            edge("d1", "p5", "other"),
            edge("p2", "d2"),
            edge("p3", "d2"),
            edge("p4", "d2"),
            edge("p5", "d2"),
            edge("d2", "p6", "YES"),
            edge("d2", "e", "NO"),
            edge("p6", "e"),
        ],
    ),
]

# --------------------------------------------------------- injected scripts

PAGES["assets_inject"] = [
    page(
        "bootstrap()",
        meta="assets/inject.js — runs at document start, before YouTube's own scripts",
        h=1200,
        nodes=[
            node("s", "start", "bootstrap()", 40, 40),
            node(
                "p1",
                "proc",
                "state = JSON.parse(WeTubeZero.getSettings())\n// or the __wz.settings payload on re-entry",
                40,
                160,
                w=400,
                h=70,
            ),
            node("p2", "proc", "visibilitySpoof()", 40, 280, w=260, h=60),
            node("p3", "proc", "installStyle()   // zero.css", 40, 390, w=260, h=60),
            node("p4", "proc", "hookNavigations()  // yt-navigate-finish", 40, 500, w=300, h=60),
            node("p5", "proc", "interceptTaps()", 40, 610, w=260, h=60),
            node("p6", "proc", "startFeatureLoops()  // 250 ms + 1 s timers", 40, 720, w=330, h=60),
            node(
                "p7",
                "proc",
                "WeTubeZero.post('{\"type\":\"ready\"}')",
                40,
                830,
                w=330,
                h=60,
            ),
            node("e", "end", "Features live", 40, 940, w=180),
            node(
                "n1",
                "note",
                "Every hook is installed inside try/catch,\n"
                "and each one is idempotent: re-injection\n"
                "after a YouTube internal navigation must\n"
                "not stack a second listener or a second\n"
                "timer.",
                540,
                160,
                w=340,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "p5"),
            edge("p5", "p6"),
            edge("p6", "p7"),
            edge("p7", "e"),
        ],
    ),
    page(
        "interceptTaps() — a page tap becomes a native route",
        meta="assets/inject.js — capture phase, so we see the tap before YouTube does",
        h=950,
        nodes=[
            node("s", "start", "document capture-phase 'click'", 40, 40),
            node(
                "p1",
                "proc",
                "el = e.target.closest('a[href], ytd-thumbnail,\n"
                "ytd-video-renderer, .ytp-next-button')",
                40,
                160,
                w=400,
                h=80,
            ),
            node("d1", "dec", "el == null ?", 55, 300, w=200, h=110),
            node("e1", "end", "let YouTube handle it", 450, 310, w=260),
            node(
                "p2",
                "proc",
                "href = el.href || el.querySelector('a')?.href\n"
                "id = videoIdFromHref(href)",
                450,
                430,
                w=400,
                h=80,
            ),
            node("d2", "dec", "id == null ?", 555, 560, w=200, h=110),
            node("e2", "end", "let YouTube handle it", 450, 570, w=260),
            node(
                "p3",
                "proc",
                "e.preventDefault(); e.stopPropagation()\n"
                "WeTubeZero.post(open event)",
                450,
                700,
                w=400,
                h=80,
            ),
            node("e3", "end", "Native route owns the tap", 450, 820, w=280),
            node(
                "n1",
                "note",
                "Links we do not understand are never\n"
                "swallowed, so a YouTube DOM change\n"
                "degrades into the old behaviour instead\n"
                "of a dead page.",
                900,
                160,
                w=330,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p2", "d2"),
            edge("d2", "e2", "YES"),
            edge("d2", "p3", "NO"),
            edge("p3", "e3"),
        ],
    ),
]

PAGES["assets_features"] = [
    page(
        "adAutoSkip()",
        meta="assets/features.js — 250 ms loop; the cosmetic half of the blocker",
        h=1000,
        nodes=[
            node("s", "start", "adAutoSkip() — every 250 ms", 40, 40),
            node(
                "d1",
                "dec",
                "player has .ad-showing or\n.ytp-ad-player-overlay ?",
                55,
                160,
                w=300,
                h=130,
            ),
            node("e1", "end", "return — no ad", 470, 170, w=200),
            node(
                "p1",
                "proc",
                "btn = query('.ytp-ad-skip-button,\n"
                ".ytp-ad-skip-button-modern,\n"
                ".ytp-skip-ad-button')",
                470,
                320,
                w=360,
                h=90,
            ),
            node("d2", "dec", "btn visible ?", 555, 460, w=220, h=110),
            node("p2", "proc", "btn.click()", 470, 470, w=200, h=60),
            node(
                "d3",
                "dec",
                "duration < 90 s ?",
                900,
                470,
                w=220,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "video.currentTime = video.duration\n// unskippable bumper ad, 5-20 s",
                470,
                620,
                w=360,
                h=80,
            ),
            node("p4", "proc", "count it: state.adSkipped += 1", 470, 740, w=280, h=60),
            node("e2", "end", "next tick", 470, 850, w=180),
            node(
                "n1",
                "note",
                "Only for ads the request blocker could\n"
                "not prevent. Seeking past a long ad\n"
                "would lose real video, so the duration\n"
                "guard exists.",
                940,
                160,
                w=330,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "p3", "YES"),
            edge("d3", "e2", "NO"),
            edge("p2", "p4"),
            edge("p3", "p4"),
            edge("p4", "e2"),
        ],
    ),
    page(
        "sponsorTick()",
        meta="assets/features.js — 250 ms; segments come from the host, the seek happens here",
        h=1050,
        nodes=[
            node("s", "start", "sponsorTick() — every 250 ms", 40, 40),
            node("d1", "dec", "segments.length == 0 ?", 55, 160, w=270, h=110),
            node("e1", "end", "return", 470, 170, w=140),
            node(
                "p1",
                "proc",
                "pos = video.currentTime\nseg = first { s <= pos && pos < e - 0.2 }\nwith an enabled category",
                470,
                320,
                w=400,
                h=90,
            ),
            node("d2", "dec", "seg == null ?", 555, 460, w=220, h=110),
            node("e2", "end", "return", 470, 470, w=140),
            node("d3", "dec", "seg.idx == lastSkippedIdx ?", 900, 460, w=280, h=110),
            node("e3", "end", "return", 900, 630, w=140),
            node(
                "p2",
                "proc",
                "video.currentTime = seg.end\nlastSkippedIdx = seg.idx\nflash('Skipped <category>')",
                470,
                620,
                w=380,
                h=90,
            ),
            node("e4", "end", "playback continues past the segment", 470, 760, w=310),
            node(
                "n1",
                "note",
                "The host fetches and caches segments\n"
                "(Kotlin + OkHttp) and pushes them in with\n"
                "__wz.sponsor(json); only the page can\n"
                "seek this precisely, so only the page\n"
                "does the skipping.",
                960,
                160,
                w=340,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "e2", "YES"),
            edge("d2", "d3", "NO"),
            edge("d3", "e3", "YES"),
            edge("d3", "p2", "NO"),
            edge("p2", "e4"),
        ],
    ),
    page(
        "applyPerVideo()",
        meta="assets/features.js — on yt-navigate-finish, with four retries",
        h=1150,
        nodes=[
            node("s", "start", "yt-navigate-finish", 40, 40),
            node("p1", "proc", "lastVideoId = currentVideoId()\nlastSkippedIdx = -1", 40, 160, w=340, h=66),
            node(
                "p2",
                "proc",
                "attempt = 0",
                40,
                270,
                w=200,
                h=50,
            ),
            node(
                "p3",
                "proc",
                "wait 1200 ms → attempt += 1\napply: setSpeed, setQuality, setCaptions,\napplyAudioOnly, applyHideShorts,\nrequestDislike",
                40,
                380,
                w=390,
                h=110,
            ),
            node("d1", "dec", "player object present ?", 55, 540, w=280, h=110),
            node("e1", "end", "settings applied", 470, 550, w=230),
            node("d2", "dec", "attempt >= 4 ?", 470, 690, w=240, h=110),
            node("e2", "end", "give up, keep defaults", 470, 850, w=280),
            node(
                "n1",
                "note",
                "The retry window exists because YouTube\n"
                "navigates internally without a reload:\n"
                "the URL changes before the player object\n"
                "for the new video exists.",
                900,
                160,
                w=340,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "d2", "NO"),
            edge("d2", "p3", "NO — retry"),
            edge("d2", "e2", "YES"),
        ],
    ),
    page(
        "applyAudioOnly() / applyHideShorts()",
        meta="assets/features.js — the two content-shaping switches",
        h=900,
        nodes=[
            node("s", "start", "applyAudioOnly()", 40, 40),
            node("d1", "dec", "state.audioOnly ?", 55, 160, w=250, h=110),
            node("p1", "proc", "html.classList.add('wz-audio')\nvideo.style.opacity = '0'", 450, 170, w=330, h=70),
            node("p2", "proc", "html.classList.remove('wz-audio')\nvideo.style.opacity = ''", 450, 280, w=330, h=70),
            node("e1", "end", "return", 450, 390, w=140),
            node("s2", "start", "applyHideShorts()", 40, 500, w=210),
            node("d2", "dec", "state.hideShorts ?", 55, 620, w=250, h=110),
            node(
                "p3",
                "proc",
                "css: hide ytd-reel-shelf-renderer,\n"
                "ytd-rich-shelf-renderer[is-shorts],\n"
                "the Shorts pivot, reel item sections",
                450,
                620,
                w=380,
                h=100,
            ),
            node("p4", "proc", "remove the injected style node", 450, 750, w=300, h=60),
            node("e2", "end", "return", 450, 860, w=140),
            node(
                "n1",
                "note",
                "Audio-only keeps the page alive rather\n"
                "than switching to a native audio element:\n"
                "the same media element keeps its buffer,\n"
                "its position and its PO token.",
                880,
                170,
                w=330,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p1", "e1"),
            edge("p2", "e1"),
            edge("s2", "d2"),
            edge("d2", "p3", "YES"),
            edge("d2", "p4", "NO"),
            edge("p3", "e2"),
            edge("p4", "e2"),
        ],
    ),
    page(
        "injectDislike(n)",
        meta="assets/features.js — the host fetches the count, the page only renders it",
        h=800,
        nodes=[
            node("s", "start", "__wz.dislikes({videoId, dislikes})", 40, 40, w=330),
            node("p1", "proc", "btn = query('dislike-button-view-model button')", 40, 160, w=380, h=66),
            node("d1", "dec", "btn == null ?", 55, 290, w=220, h=110),
            node("e1", "end", "return — count will retry next tick", 450, 300, w=330),
            node(
                "p2",
                "proc",
                "label = btn.querySelector('.yt-spec-button-shape-\nnext__button-text') ?? btn\nset its textContent to the compact count",
                450,
                440,
                w=400,
                h=90,
            ),
            node(
                "p3",
                "proc",
                "mark data-wz-dislikes = videoId so a re-render\nis not double-applied",
                450,
                580,
                w=400,
                h=70,
            ),
            node("e2", "end", "count visible", 450, 700, w=200),
            node(
                "n1",
                "note",
                "Return YouTube Dislike is an estimate\n"
                "extrapolated from extension users; the\n"
                "app shows it as a count, never as an\n"
                "authoritative figure.",
                900,
                160,
                w=330,
                h=130,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p2", "p3"),
            edge("p3", "e2"),
        ],
    ),
]
