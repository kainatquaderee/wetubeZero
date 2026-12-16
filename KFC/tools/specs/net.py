"""net/ — the request blocker, SponsorBlock and Return YouTube Dislike."""

from gen import edge, node, page

PAGES = {}

PAGES["net_AdBlocker"] = [
    page(
        "AdBlocker.shouldInterceptRequest(view, request)",
        meta="net/AdBlocker.kt — called on a background thread for every request the page makes",
        h=1050,
        nodes=[
            node("s", "start", "shouldInterceptRequest(view, req)", 40, 40, w=330),
            node("d1", "dec", "settings.adBlockEnabled ?", 55, 160, w=280, h=110),
            node("e1", "end", "Return null\n(let the network run)", 470, 170, w=280),
            node(
                "p1",
                "proc",
                "host = req.url.host\nlookup host and its parent domains in the\n"
                "loaded Set<String> from assets/adblock_hosts.txt",
                40,
                330,
                w=400,
                h=100,
            ),
            node("d2", "dec", "host blocked ?", 55, 480, w=250, h=110),
            node(
                "p2",
                "proc",
                "return WebResourceResponse(\n  \"text/plain\", \"utf-8\", 200,\n  \"OK\", headers, emptyStream())\n// an empty 200, never null",
                470,
                470,
                w=390,
                h=120,
            ),
            node(
                "d3",
                "dec",
                "url matches /pagead/, /ptracking,\n"
                "/api/stats/ads, /get_midroll_info ?",
                55,
                660,
                w=360,
                h=120,
            ),
            node("p3", "proc", "same empty 200", 470, 690, w=280, h=60),
            node("e2", "end", "Return null (let it load)", 470, 830, w=300),
            node(
                "n1",
                "note",
                "Returning an empty 200 is what makes the\n"
                "page see a resolved-but-empty ad call and\n"
                "move on. Returning null means 'WebView,\n"
                "do the real request', which is the opposite.",
                900,
                160,
                w=340,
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
        ],
    ),
]

PAGES["net_SponsorBlock"] = [
    page(
        "SponsorBlock.segments(videoId, categories)",
        meta="net/SponsorBlock.kt — OkHttp + a small in-memory cache; shared by every video",
        h=1150,
        nodes=[
            node("s", "start", "segments(videoId, categories)", 40, 40, w=330),
            node("d1", "dec", "cache hit and < 10 min old ?", 55, 160, w=320, h=110),
            node("e1", "end", "Return cached segments", 500, 170, w=290),
            node(
                "p1",
                "proc",
                "GET sponsor.ajay.app/api/skipSegments\n"
                "    ?videoID=<id>\n"
                "    &categories=[\"sponsor\",…]",
                40,
                330,
                w=400,
                h=100,
            ),
            node("d2", "dec", 'HTTP 404 ("Not Found") ?', 55, 480, w=300, h=110),
            node(
                "p2",
                "proc",
                "segments = emptyList()\n// no submissions for this video",
                500,
                470,
                w=330,
                h=80,
            ),
            node("d3", "dec", "HTTP 200 ?", 55, 640, w=200, h=110),
            node(
                "p3",
                "proc",
                "[{segment:[start,end], category, UUID}]\n→ VideoSegments(videoId, list)",
                500,
                620,
                w=370,
                h=90,
            ),
            node(
                "p4",
                "proc",
                "cache it, prune to 64 entries,\n"
                "push __wz.sponsor(json) into the page",
                500,
                740,
                w=370,
                h=80,
            ),
            node("e2", "end", "Return segments", 500, 860, w=230),
            node("e3", "end", "Return last known / empty", 55, 800, w=280),
            node(
                "n1",
                "note",
                "A 404 is the normal answer for a video\n"
                "nobody has submitted segments for, so it\n"
                "must not be logged as an error or cached\n"
                "as a failure.",
                940,
                160,
                w=330,
                h=120,
            ),
            node(
                "n2",
                "note",
                "Categories come from settings, so turning\n"
                "'music_offtopic' off is a request change,\n"
                "not a client-side filter.",
                940,
                330,
                w=330,
                h=100,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES"),
            edge("d2", "d3", "NO"),
            edge("p2", "e2"),
            edge("d3", "p3", "YES"),
            edge("d3", "e3", "NO (network or 5xx)"),
            edge("p3", "p4"),
            edge("p4", "e2"),
        ],
    ),
]

PAGES["net_ReturnYouTubeDislike"] = [
    page(
        "ReturnYouTubeDislike.votes(videoId)",
        meta="net/ReturnYouTubeDislike.kt — estimate, cached per video, rendered by the page",
        h=900,
        nodes=[
            node("s", "start", "votes(videoId)", 40, 40, w=240),
            node("d1", "dec", "cache hit ?", 55, 160, w=200, h=110),
            node("e1", "end", "Return cached", 460, 170, w=200),
            node(
                "p1",
                "proc",
                "GET returnyoutubedislikeapi.com/votes\n    ?videoId=<id>",
                40,
                320,
                w=380,
                h=90,
            ),
            node("d2", "dec", "200 and dislikes present ?", 55, 450, w=310, h=110),
            node(
                "p2",
                "proc",
                "cache {dislikes, likes, rating}\n"
                "command(\"dislikes\", {videoId, dislikes})",
                460,
                450,
                w=360,
                h=90,
            ),
            node("e2", "end", "Count rendered by the page", 460, 580, w=290),
            node("e3", "end", "Leave the widget empty", 55, 610, w=280),
            node(
                "n1",
                "note",
                "The API is community-run and returns an\n"
                "extrapolation, so a timeout is not an\n"
                "error path worth surfacing: the widget\n"
                "simply stays as YouTube shipped it.",
                900,
                160,
                w=340,
                h=120,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "p2", "YES"),
            edge("d2", "e3", "NO"),
            edge("p2", "e2"),
        ],
    ),
]
