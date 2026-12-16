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

# ----------------------------------------------------------- stream urls


PAGES["net_StreamResolver"] = [
    page(
        "StreamResolver.resolve(videoId, pick) — the client ladder",
        meta="net/StreamResolver.kt — one ladder, one requested kind, no cache",
        h=1240,
        nodes=[
            node("s", "start", "resolve(videoId, pick)", 40, 40, w=330),
            node("d1", "dec", "isPlausibleId(videoId) ?", 55, 150, w=320, h=110),
            node(
                "e1",
                "end",
                "Return null — not an 11-char id",
                470,
                165,
                w=310,
            ),
            node(
                "p1",
                "proc",
                "for profile in [IOS, ANDROID]:\n"
                "  attempt(profile, videoId, visitorCache, pick)",
                40,
                310,
                w=440,
                h=80,
            ),
            node("d2", "dec", "any profile returned a URL ?", 55, 430, w=340, h=110),
            node("e2", "end", "Return that URL", 520, 445, w=250),
            node("p2", "proc", "visitor = visitor()   // homepage, mutex-guarded", 40, 590, w=440, h=60),
            node("d3", "dec", "visitor.isNotBlank() ?", 55, 680, w=300, h=110),
            node("e3", "end", "Return null", 520, 695, w=200),
            node(
                "p3",
                "proc",
                "for profile in [IOS, ANDROID]:\n"
                "  attempt(profile, videoId, visitor, pick)",
                40,
                840,
                w=440,
                h=80,
            ),
            node("d4", "dec", "any profile returned a URL ?", 55, 960, w=340, h=110),
            node("e4", "end", "Return that URL", 520, 975, w=250),
            node("e5", "end", "Return null", 520, 1100, w=200),
            node(
                "n1",
                "note",
                "IOS leads: it hands back un-ciphered\n"
                "adaptive audio — and, unusually, no muxed\n"
                "track at all. ANDROID is the backup that\n"
                "still mints one playable 360p file with\n"
                "picture and sound.\n\n"
                "The homepage is a whole 360 KB document,\n"
                "so it is fetched only when both clients come\n"
                "back empty — which is what a missing id\n"
                "is supposed to look like.",
                980,
                310,
                w=380,
                h=220,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "NO"),
            edge("d1", "p1", "YES"),
            edge("p1", "d2"),
            edge("d2", "e2", "YES"),
            edge("d2", "p2", "NO"),
            edge("p2", "d3"),
            edge("d3", "e3", "NO"),
            edge("d3", "p3", "YES"),
            edge("p3", "d4"),
            edge("d4", "e4", "YES"),
            edge("d4", "e5", "NO"),
        ],
    ),
    page(
        "StreamResolver.player(profile, videoId, visitor) — the InnerTube call",
        meta="net/StreamResolver.kt — POST youtubei/v1/player; the answer carries the next visitor id",
        h=1080,
        nodes=[
            node("s", "start", "player(profile, videoId, visitor)", 40, 40, w=360),
            node(
                "p1",
                "proc",
                'context = profile.context.copy()\nvisitor != "" → context.client.visitorData = visitor',
                40,
                150,
                w=440,
                h=80,
            ),
            node(
                "p2",
                "proc",
                "body = {context, videoId,\n         contentCheckOk: true, racyCheckOk: true}",
                40,
                270,
                w=440,
                h=70,
            ),
            node(
                "p3",
                "proc",
                "POST youtubei/v1/player?prettyPrint=false\n"
                "User-Agent · X-Goog-Api-Format-Version: 2\n"
                "X-Youtube-Client-Name / -Version · Origin\n"
                "X-Goog-Visitor-Id when known",
                40,
                380,
                w=440,
                h=100,
            ),
            node("d1", "dec", "response.isSuccessful ?", 55, 520, w=310, h=110),
            node("p4", "proc", "Log the code · body = \"\"", 520, 535, w=280, h=60),
            node("p5", "proc", "body = response.body.string()", 40, 680, w=330, h=60),
            node("d2", "dec", "Body parses as JSON ?", 55, 780, w=310, h=110),
            node("p6", "proc", "Log non-JSON · return JSONObject()", 520, 795, w=330, h=60),
            node(
                "p7",
                "proc",
                "responseContext.visitorData\n→ visitorCache = it",
                40,
                940,
                w=330,
                h=60,
            ),
            node("e", "end", "Return the answer", 40, 1030, w=250),
            node(
                "n1",
                "note",
                "Which identity answered is not a detail:\n"
                "the CDN refuses a URL fetched under a\n"
                "different one, so the profile name and the\n"
                "host it produced go to the log.\n\n"
                "A failed call is caught by attempt() and\n"
                "treated as 'this profile had nothing', never\n"
                "as a hard failure of the ladder.",
                980,
                150,
                w=380,
                h=170,
            ),
        ],
        edges=[
            edge("s", "p1"),
            edge("p1", "p2"),
            edge("p2", "p3"),
            edge("p3", "d1"),
            edge("d1", "p4", "NO"),
            edge("d1", "p5", "YES"),
            edge("p4", "d2"),
            edge("p5", "d2"),
            edge("d2", "p6", "NO"),
            edge("d2", "p7", "YES"),
            edge("p6", "e"),
            edge("p7", "e"),
        ],
    ),
    page(
        "StreamResolver.visitor() — the homepage fallback",
        meta="net/StreamResolver.kt — normally free: every player answer already renews the id",
        h=1020,
        nodes=[
            node("s", "start", "visitor()", 40, 40, w=190),
            node("d1", "dec", "visitorCache not blank ?", 55, 150, w=320, h=110),
            node("e1", "end", "Return the cache", 500, 165, w=250),
            node("p1", "proc", "visitorLock.withLock { … }\n// one fetch at a time", 40, 310, w=340, h=70),
            node("d2", "dec", "still blank after re-check ?", 55, 430, w=340, h=110),
            node("e2", "end", "Return the cache", 520, 445, w=250),
            node(
                "p2",
                "proc",
                "GET https://www.youtube.com/\nweb UA · Accept-Language: en-US",
                40,
                590,
                w=380,
                h=70,
            ),
            node("d3", "dec", "response.isSuccessful ?", 55, 710, w=310, h=110),
            node(
                "p3",
                "proc",
                'regex "visitorData":"([^"]+)"\n→ URLDecoder.decode → visitorCache',
                40,
                870,
                w=420,
                h=70,
            ),
            node("e3", "end", "Return visitorCache", 40, 980, w=260),
            node("p4", "proc", 'visitorCache = ""', 520, 870, w=230, h=60),
            node("e4", "end", 'Return ""', 520, 980, w=200),
            node(
                "n1",
                "note",
                "The double check inside the lock is what\n"
                "keeps two concurrent resumes from fetching\n"
                "the same homepage twice — the mutex makes\n"
                "them queue, the re-read makes the second\n"
                "one a no-op.",
                980,
                310,
                w=360,
                h=130,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "e2", "NO"),
            edge("d2", "p2", "YES"),
            edge("p2", "d3"),
            edge("d3", "p3", "YES"),
            edge("d3", "p4", "NO"),
            edge("p3", "e3"),
            edge("p4", "e4"),
        ],
    ),
    page(
        "StreamResolver — picking the track: video() · audio() · muxed() · bestAudio() · beats()",
        meta="net/StreamResolver.kt — the pick lambda the ladder is handed",
        h=700,
        nodes=[
            node("r", "group", "One ladder, two questions", 560, 30, w=300, h=60),
            node(
                "g1",
                "group",
                "video(videoId)\n"
                "resolve { muxed(answer) }\n"
                "→ tallest streamingData.formats entry\n"
                "with a non-blank url (one file: picture + sound)",
                40,
                180,
                w=420,
                h=140,
            ),
            node(
                "g2",
                "group",
                "audio(videoId)\n"
                "resolve { bestAudio(answer) }\n"
                "→ best adaptiveFormats entry whose\n"
                "mimeType starts with audio/ and has a url",
                500,
                180,
                w=420,
                h=140,
            ),
            node(
                "g3",
                "group",
                "beats(candidate, kept)\n"
                "audio/mp4 preferred over webm;\n"
                "inside one container the higher\n"
                "bitrate wins",
                960,
                180,
                w=380,
                h=140,
            ),
            node(
                "n1",
                "note",
                "muxed skips every ciphered entry — one with a\n"
                "blank url — rather than trusting the list order,\n"
                "because that is exactly what the page's own\n"
                "streamingData is full of.\n\n"
                "AAC-in-MP4 first is not a preference: it is the\n"
                "only container every hardware decoder plays.",
                40,
                390,
                w=440,
                h=150,
            ),
        ],
        edges=[
            edge("r", "g1", "", dashed=True),
            edge("r", "g2", "", dashed=True),
            edge("r", "g3", "", dashed=True),
        ],
    ),
    page(
        "StreamResolver.fresh(url) · isPlausibleId(id) · defaultClient()",
        meta="net/StreamResolver.kt — the rules that decide whether an address is worth opening",
        h=920,
        nodes=[
            node("s", "start", "fresh(url)", 40, 40, w=200),
            node("d1", "dec", "url null or blank ?", 55, 150, w=280, h=110),
            node("e1", "end", "Return false — dead address", 490, 165, w=300),
            node("p1", "proc", 'expire = query param "expire" as Long?', 40, 310, w=360, h=60),
            node("d2", "dec", "has an expire parameter ?", 55, 410, w=310, h=110),
            node("e2", "end", "Return true\n(nothing to expire)", 500, 425, w=270),
            node("d3", "dec", "expire × 1000 − now > 60 s ?", 55, 560, w=340, h=110),
            node("e3", "end", "Return true — still useful", 500, 575, w=290),
            node("e4", "end", "Return false — refused", 500, 700, w=270),
            node(
                "g1",
                "group",
                "isPlausibleId(id)\nlength == 11 && every char is\nA-Z a-z 0-9 - _",
                980,
                150,
                w=340,
                h=110,
            ),
            node(
                "g2",
                "group",
                "defaultClient()\nconnect 6 s · read 8 s\nDNS sorted so IPv4 comes first:\nthis device advertises global IPv6\naddresses over an interface with no\nIPv6 route, and OkHttp takes the first\naddress, not the fastest. That cost a\nwhole connect timeout (6 s, measured\ntwice) on every first connection.",
                980,
                330,
                w=380,
                h=200,
            ),
            node(
                "n1",
                "note",
                "Nothing is cached: each call mints fresh\n"
                "URLs, so a URL read a while ago is refused,\n"
                "not merely stale. fresh() is only asked\n"
                "before opening a kept address for a resume\n"
                "that is already waiting.",
                40,
                700,
                w=400,
                h=140,
            ),
        ],
        edges=[
            edge("s", "d1"),
            edge("d1", "e1", "YES"),
            edge("d1", "p1", "NO"),
            edge("p1", "d2"),
            edge("d2", "e2", "NO"),
            edge("d2", "d3", "YES"),
            edge("d3", "e3", "YES"),
            edge("d3", "e4", "NO"),
        ],
    ),
]
