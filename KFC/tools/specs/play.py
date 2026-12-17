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
                "way to keep the engine's audio alive while\n"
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
                "One instance for the life of the process:\na second decoder is never built",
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
