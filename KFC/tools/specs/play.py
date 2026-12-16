"""play/ — the foreground service that keeps audio alive off-screen."""

from gen import edge, node, page

PAGES = {}

PAGES["play_PlaybackService"] = [
    page(
        "PlaybackService — start and stop",
        meta="play/PlaybackService.kt — foregroundServiceType=mediaPlayback",
        h=1150,
        nodes=[
            node("s", "start", "onStartCommand(intent)", 40, 40),
            node("d1", "dec", "action == ACTION_STOP ?", 55, 160, w=300, h=110),
            node("e1", "end", "stopForeground(STOP_FOREGROUND_REMOVE)\nmediaSession.release() · stopSelf()", 55, 320, w=380),
            node(
                "p1",
                "proc",
                "createChannel(\"playback\", IMPORTANCE_LOW,\n"
                "  \"Playback\")   // API 26+",
                55,
                470,
                w=380,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "notification = MediaStyle builder\n  title / artist / artwork from the last report\n"
                "  actions: prev, play-pause, next\n"
                "  setMediaSession(session.sessionToken)",
                55,
                590,
                w=400,
                h=110,
            ),
            node(
                "p3",
                "proc",
                "startForeground(PLAYBACK_ID, notification,\n"
                "  FOREGROUND_SERVICE_TYPE_MEDIA_PLAYBACK)",
                55,
                740,
                w=400,
                h=80,
            ),
            node("p4", "proc", "mediaSession.isActive = true", 55, 860, w=300, h=60),
            node("e2", "end", "Service running, audio protected", 55, 960, w=320),
            node(
                "n1",
                "note",
                "Android kills a backgrounded process freely;\n"
                "a foreground service is the only sanctioned\n"
                "way to keep the WebView's audio alive while\n"
                "the app is not visible.",
                540,
                160,
                w=340,
                h=120,
            ),
            node(
                "n2",
                "note",
                "POST_NOTIFICATIONS is requested on first\n"
                "launch; if the user denies it the service\n"
                "still runs, the notification is just not\n"
                "shown.",
                540,
                330,
                w=340,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "p4"),
            edge("p4", "e2"),
        ],
    ),
    page(
        "MediaSessionCompat.Callback → WebEngine",
        meta="play/PlaybackService.kt — lockscreen, headset, notification and overlay share one path",
        h=950,
        nodes=[
            node("s", "start", "onPlay/onPause/onSkipToNext/…", 40, 40, w=380),
            node("d1", "dec", "which callback ?", 55, 180, w=250, h=110),
            node("p1", "proc", 'command("playPause")', 470, 120, w=280, h=60),
            node("p2", "proc", 'command("next")', 470, 210, w=280, h=60),
            node("p3", "proc", 'command("prev")', 470, 300, w=280, h=60),
            node("p4", "proc", 'command("seekTo", ms)', 470, 390, w=280, h=60),
            node("p5", "proc", 'command("speed", v)\nfrom setPlaybackSpeed', 470, 480, w=280, h=70),
            node(
                "p6",
                "proc",
                "update the notification's MediaMetadataCompat\nfrom the returned report",
                470,
                590,
                w=340,
                h=80,
            ),
            node("e", "end", "State reaches the page", 470, 720, w=260),
            node(
                "n1",
                "note",
                "Nothing in this file talks to the player\n"
                "directly. Every control is a command on\n"
                "the one bus, so the page has a single\n"
                "entry point and a single set of retries.",
                860,
                180,
                w=340,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "play / pause"),
            edge("d1", "p2", "skipToNext"),
            edge("d1", "p3", "skipToPrevious"),
            edge("d1", "p4", "seekTo"),
            edge("d1", "p5", "setPlaybackSpeed"),
            edge("p1", "p6"),
            edge("p2", "p6"),
            edge("p3", "p6"),
            edge("p4", "p6"),
            edge("p5", "p6"),
            edge("p6", "e"),
        ],
    ),
    page(
        "PlaybackService lifecycle edges",
        meta="play/PlaybackService.kt — when the service is allowed to die",
        h=900,
        nodes=[
            node("s", "start", "activity onStop(background)", 40, 40, w=330),
            node(
                "d1",
                "dec",
                "settings.backgroundPlayback\n&& something is playing ?",
                55,
                180,
                w=330,
                h=120,
            ),
            node("p1", "proc", "startPlaybackService()\nengine: keep the page alive, resumeTimers()", 460, 190, w=390, h=80),
            node("p2", "proc", "no service; onStop pauses timers", 460, 300, w=390, h=70),
            node("e1", "end", "audio continues", 460, 420, w=240),
            node("e2", "end", "audio stops, state kept", 460, 500, w=280),
            node("s2", "start", "onTaskRemoved (swipe from recents)", 40, 640, w=360),
            node(
                "d2",
                "dec",
                "settings.backgroundPlayback ?",
                75,
                760,
                w=310,
                h=110,
            ),
            node("p3", "proc", "keep the service and the media session", 460, 770, w=340, h=60),
            node("p4", "proc", "stopPlaybackService()", 460, 860, w=300, h=60),
            node(
                "n1",
                "note",
                "Swiping the app away is not a stop signal\n"
                "when background playback is on: the user\n"
                "is closing the window, not the music.",
                860,
                180,
                w=340,
                h=110,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES"),
            edge("d1", "p2", "NO"),
            edge("p1", "e1"),
            edge("p2", "e2"),
            edge("s2", "d2"),
            edge("d2", "p3", "YES"),
            edge("d2", "p4", "NO"),
        ],
    ),
]

# --------------------------------------------------------- native fallback


PAGES["play_NativeAudio"] = [
    page(
        "NativeAudio.prime(url) · start(url, fromMs, headers, speed)",
        meta="play/NativeAudio.kt — sound without the page, for the gesture Chrome withholds",
        h=1140,
        nodes=[
            node(
                "s",
                "start",
                "prime(url, headers) · start(url, fromMs, headers, speed)",
                40,
                40,
                w=470,
            ),
            node("d1", "dec", "on the main thread ?", 55, 170, w=300, h=110),
            node(
                "p1",
                "proc",
                "main.post { call again on the main looper }\n"
                "// ExoPlayer is built on the main thread",
                470,
                185,
                w=400,
                h=70,
            ),
            node("d2", "dec", "prime or start ?", 55, 350, w=260, h=110),
            node(
                "p2",
                "proc",
                "load(url, headers)\nplayer.prepare()   // silent buffer warm-up",
                40,
                520,
                w=400,
                h=70,
            ),
            node(
                "e2",
                "end",
                "Return — the page keeps the audio",
                40,
                660,
                w=340,
            ),
            node(
                "p3",
                "proc",
                "load(url, headers)\n"
                "setPlaybackSpeed(coerceAtLeast(0.25f))\n"
                "fromMs > 0 → seekTo(fromMs)\n"
                "playWhenReady = true · prepare() · active = true",
                470,
                500,
                w=440,
                h=120,
            ),
            node("d3", "dec", "anything threw ?", 480, 680, w=280, h=110),
            node("e3", "end", "Return true", 470, 850, w=200),
            node(
                "p4",
                "proc",
                "refuse(t): log · active = false\nonError(t.message)",
                900,
                850,
                w=360,
                h=80,
            ),
            node("e4", "end", "Return false", 900, 1000, w=200),
            node(
                "n1",
                "note",
                "Blink withholds user activation from input while\n"
                "the page is not visible, so a play pressed on the\n"
                "notification can never start the WebView's audio.\n"
                "The page cannot supply the sound either — it only\n"
                "ever sees a SABR blob: — so the stream is asked of\n"
                "YouTube by net/StreamResolver.kt and played live\n"
                "here over the app's own IPv4-first OkHttpClient.",
                900,
                350,
                w=420,
                h=190,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "NO"),
            edge("p1", "d1", "back on main"),
            edge("d1", "d2", "YES"),
            edge("d2", "p2", "prime"),
            edge("d2", "p3", "start"),
            edge("p2", "e2"),
            edge("p3", "d3"),
            edge("d3", "e3", "NO"),
            edge("d3", "p4", "YES"),
            edge("p4", "e4"),
        ],
    ),
    page(
        "NativeAudio.load(url, headers) · stop()",
        meta="play/NativeAudio.kt — one player for the life of the process, loaded afresh per video",
        h=760,
        nodes=[
            node("s", "start", "load(url, headers)", 40, 40, w=240),
            node("d1", "dec", "url == loaded ?", 55, 150, w=260, h=110),
            node("e1", "end", "Return — the same stream is already in", 470, 165, w=350),
            node(
                "p1",
                "proc",
                "http.setDefaultRequestProperties(headers)\n"
                "ready = false · loaded = url\n"
                "player.stop() · clearMediaItems()\n"
                "setMediaItem(MediaItem.fromUri(url))",
                40,
                320,
                w=440,
                h=110,
            ),
            node("e2", "end", "The next prepare()/play() acts on it", 40, 470, w=330),
            node("s2", "start", "stop()", 620, 40, w=160),
            node(
                "p2",
                "proc",
                "active = false · ready = false · loaded = null\n"
                "playWhenReady = false · stop() · clearMediaItems()",
                620,
                320,
                w=460,
                h=90,
            ),
            node(
                "e3",
                "end",
                "The host drops the native stream;\nthe page has the audio again",
                620,
                470,
                w=340,
            ),
            node(
                "n1",
                "note",
                "positionMs and durationMs are clamped rather\n"
                "than trusted: ExoPlayer answers in any state —\n"
                "unlike MediaPlayer, which threw onError(-38, 0)\n"
                "before PREPARED — but reports C.TIME_UNSET, a\n"
                "large negative, for a duration it does not know.\n"
                "That must never reach a progress bar.",
                1140,
                150,
                w=420,
                h=170,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "e2"),
            edge("s2", "p2"),
            edge("p2", "e3"),
        ],
    ),
    page(
        "NativeAudio — the ExoPlayer listener",
        meta="play/NativeAudio.kt — what the host hears back",
        h=920,
        nodes=[
            node("s", "io", "ExoPlayer reports a state or an error", 40, 40, w=420),
            node("d1", "dec", "which event ?", 55, 180, w=260, h=110),
            node("p1", "proc", "STATE_READY → ready = true", 470, 130, w=340, h=60),
            node("p2", "proc", "STATE_ENDED → onEnded?.invoke()", 470, 220, w=340, h=60),
            node(
                "p3",
                "proc",
                "playWhenReady false with\nPLAY_WHEN_READY_CHANGE_REASON_AUDIO_FOCUS_LOSS\n→ onFocusLost?.invoke()",
                470,
                310,
                w=420,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "onPlayerError:\nerrorCodeName + message\n"
                "+ [HTTP <code>] from InvalidResponseCodeException\n"
                "+ first 300 B of the response body\n"
                "+ the cause's simple name\n→ onError(…)",
                470,
                430,
                w=420,
                h=140,
            ),
            node("e", "end", "Host reacts: notification, resume, fallback", 470, 610, w=400),
            node(
                "n1",
                "note",
                "The cause is where the HTTP code lives; without\n"
                "it a 403 and a dead connection read the same in\n"
                "the log. The focus listener only reports the\n"
                "giving back — setAudioAttributes(…, true) is\n"
                "what both takes focus and returns it.",
                980,
                180,
                w=400,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "READY"),
            edge("d1", "p2", "ENDED"),
            edge("d1", "p3", "focus lost"),
            edge("d1", "p4", "onPlayerError"),
            edge("p1", "e"),
            edge("p2", "e"),
            edge("p3", "e"),
            edge("p4", "e"),
        ],
    ),
]

# ----------------------------------------------------------- offline files


PAGES["play_OfflinePlayer"] = [
    page(
        "OfflinePlayer.open(path, fromMs) · toggle()",
        meta="play/OfflinePlayer.kt — the only thing that can open the bytes we wrote",
        h=980,
        nodes=[
            node("s", "start", "open(path, fromMs)", 40, 40, w=240),
            node("d1", "dec", "path == loaded ?", 55, 160, w=260, h=110),
            node("p1", "proc", "fromMs > 0 → seekTo(fromMs)", 470, 130, w=310, h=60),
            node(
                "p2",
                "proc",
                "loaded = path · player.stop()\nclearMediaItems()\nsetMediaItem(file URI)",
                470,
                230,
                w=340,
                h=90,
            ),
            node("p3", "proc", "playWhenReady = true · prepare()", 55, 460, w=340, h=60),
            node(
                "e1",
                "end",
                "Row plays — video paints into the TextureView,\nan audio row has none",
                55,
                580,
                w=400,
            ),
            node("s2", "start", "toggle()", 720, 40, w=170),
            node(
                "d2",
                "dec",
                'not playWhenReady &&\nstate == STATE_ENDED ?',
                735,
                160,
                w=320,
                h=120,
            ),
            node(
                "p4",
                "proc",
                'seekTo(0) · playWhenReady = true\n// Play at the end means "from the top"',
                1130,
                175,
                w=380,
                h=80,
            ),
            node("e2", "end", "Replay from the beginning", 1130, 310, w=300),
            node("p5", "proc", "playWhenReady = !playWhenReady", 735, 330, w=320, h=60),
            node("e3", "end", "Normal pause / resume", 735, 450, w=280),
            node(
                "n1",
                "note",
                "Media3 leaves playWhenReady true after the end,\n"
                "which would pin the button on Pause forever and\n"
                "make the first tap a no-op. So the STATE_ENDED\n"
                "listener clears it and toggle() treats Play at\n"
                "the end as a restart.",
                55,
                760,
                w=420,
                h=150,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "p1", "YES — same file"),
            edge("d1", "p2", "NO"),
            edge("p1", "p3"),
            edge("p2", "p3"),
            edge("p3", "e1"),
            edge("s2", "d2"),
            edge("d2", "p4", "YES"),
            edge("d2", "p5", "NO"),
            edge("p4", "e2"),
            edge("p5", "e3"),
        ],
    ),
    page(
        "OfflinePlayer — surface, stop and the small controls",
        meta="play/OfflinePlayer.kt — TextureView, never SurfaceView",
        h=900,
        nodes=[
            node("s", "start", "surface(view: TextureView?)", 40, 40, w=330),
            node(
                "p1",
                "proc",
                "player.setVideoTextureView(view)\nnull for an audio-only row",
                40,
                160,
                w=380,
                h=70,
            ),
            node("e1", "end", "Video composites inside the view hierarchy", 40, 290, w=400),
            node(
                "n1",
                "note",
                "A TextureView, not a SurfaceView, on purpose: a\n"
                "SurfaceView lives in its own window layer behind\n"
                "the activity and needs the window to punch a hole\n"
                "through it to be seen. The Compose window here is\n"
                "opaque, the hole never lands, and the plate stayed\n"
                "black. A TextureView draws inside the hierarchy.",
                560,
                40,
                w=420,
                h=170,
            ),
            node("s2", "start", "stop()", 40, 440, w=170),
            node(
                "p2",
                "proc",
                "loaded = null · setVideoTextureView(null)\nplayer.stop() · clearMediaItems()\n// the ExoPlayer itself stays warm",
                40,
                560,
                w=460,
                h=90,
            ),
            node(
                "e2",
                "end",
                "Back to the list — and the next row rebuilds nothing",
                40,
                710,
                w=440,
            ),
            node("s3", "start", "the small controls", 620, 300, w=280),
            node(
                "p3",
                "proc",
                "seekTo(ms) · seekBy(delta)\n→ coerceAtLeast(0)",
                620,
                430,
                w=340,
                h=70,
            ),
            node("p4", "proc", "setSpeed(v) → coerceAtLeast(0.25f)", 620, 550, w=340, h=60),
            node(
                "e3",
                "end",
                "One instance for the life of the process,\nlike NativeAudio: a second decoder is never built",
                620,
                680,
                w=440,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "e1"),
            edge("s2", "p2"),
            edge("p2", "e2"),
            edge("s3", "p3"),
            edge("p3", "p4"),
            edge("p4", "e3"),
        ],
    ),
]
